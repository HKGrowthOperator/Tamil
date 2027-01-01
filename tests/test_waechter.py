"""Wächter: Stillstand erkennen, einmal melden, erinnern, Entwarnung (news_radar/waechter.py)."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import dienst, notify, schalter, waechter
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import jobs, repo, stoerung, zustand
from news_radar.workflow.providers import usage_protokollieren

JETZT = datetime.now(timezone.utc).replace(microsecond=0)


def iso(**kw):
    return (JETZT - timedelta(**kw)).isoformat(timespec="seconds")


@pytest.fixture
def env(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "NOTIFY_WEBHOOK_URL"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir, s.workflow, s.modell_aktiv, s.web_url = tmp_path, "v2", True, "https://radar.test"
    with Store(s.db_path) as store:
        store._write("INSERT INTO runs (started_at, finished_at) VALUES (?,?)", (iso(minutes=4), iso(minutes=3)))
        yield s, store


def ids(s, store, jetzt=JETZT):
    return [p.id for p in waechter.pruefen(store, s, jetzt)]


def _job(store, **alter):
    sid = repo.story_anlegen(store, typ="news", titel="x")
    jid = jobs.einreihen(store, sid, "recherche")
    store._write("UPDATE workflow_jobs SET naechster_versuch = ?, erstellt = ? WHERE id = ?", (iso(**alter), iso(**alter), jid))
    return sid, jid


def _wp(s):
    s.wp_url, s.wp_user, s.wp_app_password = "https://x.test", "u", "p"


def test_alles_in_ordnung(env):
    assert ids(*env) == []


def test_fehlender_schluessel_faellt_sofort_auf(env):
    s, store = env
    s.modell_aktiv = False
    _job(store, minutes=1)
    p = waechter.pruefen(store, s, JETZT)
    assert [x.id for x in p] == ["kein_schluessel"] and p[0].stufe == "stillstand" and "1 Aufgaben warten" in p[0].text
    assert "ANTHROPIC_API_KEY" in p[0].handgriff


def test_suche_steht_und_vergessener_schalter(env):
    s, store = env
    store._write("UPDATE runs SET finished_at = ?", (iso(hours=3),))
    assert ids(s, store) == ["scan_steht"]
    schalter.setzen(store, "redaktion", True, wer="luis", grund="Test")
    assert ids(s, store) == []  # gewollt angehalten
    store._write("UPDATE schalter SET seit = ?", (iso(hours=30),))
    assert ids(s, store) == ["stopp_vergessen"]


def test_worker_haengt_an_lebenszeichen_oder_liegenden_jobs(env):
    s, store = env
    zustand.puls(store, 0)
    assert ids(s, store) == []
    zustand.setzen(store, "worker_puls:1", iso(minutes=50))  # ein hängender Thread genügt
    assert ids(s, store) == ["worker_steht"]
    zustand.puls_loeschen(store)
    _job(store, hours=5)
    assert ids(s, store) == ["worker_steht"]
    _, anderer = _job(store, minutes=1)
    jobs.erledigt(store, anderer)  # Rückstau, aber es geht voran
    assert ids(s, store) == []


def test_api_stoerung(env):
    s, store = env
    stoerung.melden(store, "ueberlast", "529", JETZT)
    assert ids(s, store) == []  # löst sich meist von selbst
    assert ids(s, store, JETZT + timedelta(minutes=20)) == []
    store._write("UPDATE runs SET finished_at = ?", ((JETZT + timedelta(minutes=40)).isoformat(),))
    assert ids(s, store, JETZT + timedelta(minutes=40)) == ["api_ueberlast"]
    stoerung.behoben(store)
    stoerung.melden(store, "zugang", "credit balance too low", JETZT)
    p = waechter.pruefen(store, s, JETZT)
    assert [x.id for x in p] == ["api_zugang"] and "credit balance" in p[0].text


def test_funde_ohne_beitrag_nennt_gruende(env):
    s, store = env
    for i in range(3):
        sid = repo.story_anlegen(store, typ="news", titel=f"t{i}")
        repo.story_setzen(store, sid, status="verworfen", notiz="Zweite KI: verworfen – x")
        store._write("UPDATE stories SET erstellt = ? WHERE id = ?", (iso(hours=5), sid))
    assert ids(s, store) == []  # der Schlüssel ist gerade erst da: noch kein Alarm
    usage_protokollieren(store, rolle="recherche")
    store._write("UPDATE agent_usage SET ts = ?", (iso(hours=30),))
    p = waechter.pruefen(store, s, JETZT)
    assert [x.id for x in p] == ["kein_entwurf"] and "Zweite KI (3×)" in p[0].text
    store.insert_draft(dict(uid="u", titel="Da", inhalt_html="<p>x</p>", kategorie="news"))
    assert ids(s, store) == []


def test_quellen_einzeln_und_ueberwiegend(env):
    s, store = env
    namen = [q.name for q in s.sources]
    store.source_failed(namen[0], "404")
    store._write("UPDATE source_status SET last_ok = ?", (iso(hours=60),))
    assert ids(s, store) == ["quellen_gestoert"]
    store.source_failed("abgeschaltete Quelle", "404")  # zählt nicht
    for n in namen[1:]:
        store.source_failed(n, "Netz")
    assert ids(s, store) == ["quellen_aus"]


def test_verstummte_quelle_faellt_auf(env):
    """Abruf gelingt, aber seit Wochen kommt nichts: früher sah die Quelle gesund aus."""
    s, store = env
    news = next(q.name for q in s.sources if q.kind == "news")
    termin = next(q.name for q in s.sources if q.kind == "event")
    for n in (news, termin):
        store.source_ok(n, 5)
        store.source_ok(n, 0)
    store._write("UPDATE source_status SET last_treffer = ?", (iso(days=20),))
    p = waechter.pruefen(store, s, JETZT)
    assert [x.id for x in p] == ["quellen_stumm"] and news in p[0].text and termin not in p[0].text
    store.source_ok(news, 3)
    assert ids(s, store) == []


def test_unveraenderte_seite_ist_nicht_verstummt_und_teilausfall_nicht_gestoert(env):
    s, store = env
    news = next(q.name for q in s.sources if q.kind == "news")
    store.source_ok(news, 5)
    store._write("UPDATE source_status SET last_treffer = ?", (iso(days=20),))
    store.source_ok(news, None)  # 304
    zeile = store.source_status_all()[0]
    assert zeile["last_count"] == 5 and ids(s, store) == []
    store.source_failed(news, "429 Teilausfall")
    store._write("UPDATE source_status SET last_ok = ?", (iso(hours=60),))
    store.source_treffer(news)
    assert ids(s, store) == []


def test_website_budget_sicherung_und_tote_jobs(env):
    s, store = env
    _wp(s)
    d = store.insert_draft(dict(uid="u", titel="Da", inhalt_html="<p>x</p>", kategorie="news"))
    store._write("UPDATE drafts SET status = 'freigegeben', freigegeben_at = ? WHERE id = ?", (iso(hours=1), d))
    assert ids(s, store) == ["website_steht"]
    store.mark_publish_failed(d, "403")
    assert ids(s, store) == ["website_fehler"]
    store._write("DELETE FROM drafts")
    for _ in range(3):
        _, j = _job(store, minutes=1)
        store._write("UPDATE workflow_jobs SET status = 'tot', fehler = 'ValueError: x', aktualisiert = ? WHERE id = ?",
                     (iso(hours=1), j))
    assert ids(s, store) == ["tote_jobs"]
    store._write("DELETE FROM workflow_jobs")
    _, j = _job(store, minutes=1)
    jobs.wartet_budget(store, j, "x")
    assert ids(s, store) == ["budget_tag"]
    s.budget_monat_usd = 0.5  # der Rest reicht für keinen Aufruf mehr, obwohl das Limit formal nicht erreicht ist
    assert ids(s, store) == ["budget_monat"]
    store._write("DELETE FROM workflow_jobs")
    s.budget_monat_usd = 50
    for h in (70, 46, 22):
        store._write("INSERT INTO dienst_laeufe (aufgabe, start, ende, ergebnis) VALUES ('sicherung', ?, ?, 'fehler (Code 1)')",
                     (iso(hours=h), iso(hours=h)))
    assert ids(s, store) == ["aufgabe_sicherung", "keine_sicherung"]


def test_meldet_einmal_erinnert_taeglich_und_gibt_entwarnung(env, monkeypatch):
    s, store = env
    post, ok = [], [False]
    monkeypatch.setattr(notify, "_post", lambda _s, t: post.append(t) or ok[0])
    s.modell_aktiv = False
    assert waechter.lauf(store, s, JETZT)["neu"] == 1
    ok[0] = True
    assert waechter.lauf(store, s, JETZT + timedelta(minutes=10))["zugestellt"]  # Zustellung nachgeholt
    assert not waechter.lauf(store, s, JETZT + timedelta(minutes=20))["zugestellt"] and len(post) == 2
    store._write("UPDATE runs SET finished_at = ?", ((JETZT + timedelta(hours=25)).isoformat(),))
    waechter.lauf(store, s, JETZT + timedelta(hours=25))
    assert len(post) == 3 and "Weiterhin" in post[2]
    assert [p["id"] for p in waechter.offene(store)] == ["kein_schluessel"]
    s.modell_aktiv = True
    waechter.lauf(store, s, JETZT + timedelta(hours=25, minutes=10))
    assert "✅ Wieder in Ordnung" in post[3] and waechter.offene(store) == []
    s.modell_aktiv = False  # dasselbe Problem später noch einmal: wieder eine Meldung mit neuem Beginn
    waechter.lauf(store, s, JETZT + timedelta(hours=25, minutes=20))
    assert len(post) == 5 and waechter.offene(store)[0]["seit"] == (JETZT + timedelta(hours=25, minutes=20)).isoformat()


def test_webhook_mit_fehlerstatus_gilt_nicht_als_zugestellt(env, monkeypatch):
    s, _ = env
    s.notify_webhook = "https://hook.test"
    monkeypatch.setattr(notify.requests, "post", lambda *a, **k: type("R", (), {"status_code": 404})())
    assert notify._post(s, "x") is False


def test_dienst_startet_haengenden_worker_neu(env):
    import sys
    import time

    _, store = env
    l = dienst.Langlaeufer("worker", [sys.executable, "-c", "import time; time.sleep(60)"])
    d = dienst.Dienst([l], [], store=store)
    d.schritt()
    erster = l.proc
    try:
        zustand.setzen(store, "worker_puls:0", iso(hours=2))
        d.schritt()
        assert l.proc is erster  # gerade erst gestartet: das alte Lebenszeichen zählt noch nicht
        l.gestartet = time.monotonic() - dienst.WORKER_STILL - 1
        d.schritt()
        assert erster.poll() is not None and l.proc is None
        assert store.db.execute("SELECT COUNT(*) FROM log WHERE event = 'worker_neustart'").fetchone()[0] == 1
    finally:
        d.beenden()


def test_cockpit_und_gesund_zeigen_den_stillstand(env):
    from news_radar.web import create_app
    from test_web_redaktion import login

    s, store = env
    s.web_user, s.web_password, s.web_secret = "luis", "geheim", "s3cret"
    s.modell_aktiv = False
    client = create_app(s, testing=True).test_client()
    assert client.get("/gesund").get_json()["stillstand"] is False
    waechter.lauf(store, s)
    g = client.get("/gesund").get_json()
    assert g["stillstand"] is True and g["probleme"] == 1 and "ANTHROPIC" not in str(g)  # öffentlich nur die Zahl
    login(client)
    assert "der Schlüssel fehlt" in client.get("/").get_data(as_text=True)
    assert "Stillstand" in client.get("/bereit").get_data(as_text=True)


def test_absage_eines_veroeffentlichten_termins(env):
    s, store = env
    sid = repo.story_anlegen(store, typ="event", titel="Pongal in Hamm", status="fertig")
    did = store.insert_draft(dict(uid="u", typ="event", story_id=sid, titel="Pongal in Hamm", teaser="", inhalt_html="",
                                  kategorie="events", event_datum=(JETZT + timedelta(days=5)).date().isoformat()))
    store._write("UPDATE drafts SET status = 'veroeffentlicht', created_at = ? WHERE id = ?", (iso(days=1), did))
    repo.dokument_hinzufuegen(store, sid, url="https://q.de/1", titel="Pongal in Hamm: Programm steht")
    assert ids(s, store) == []
    repo.dokument_hinzufuegen(store, sid, url="https://q.de/2", publisher="WA", titel="Pongal-Fest in Hamm abgesagt")
    p = waechter.pruefen(store, s, JETZT)
    assert [x.id for x in p] == [f"absage_{did}"] and "WA" in p[0].text
    store._write("UPDATE drafts SET updated_at = ? WHERE id = ?",  # der Radar selbst (veröffentlicht): Warnung bleibt
                 ((JETZT + timedelta(minutes=5)).isoformat(timespec="seconds"), did))
    assert ids(s, store) == [f"absage_{did}"]
    repo.aktion(store, wer="luis", aktion="gespeichert", draft_id=did)  # ein Mensch hat den Beitrag danach geändert
    assert ids(s, store) == []
