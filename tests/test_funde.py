"""Altersgrenze für wartende Storys und Fundspeicher am Tageslimit (Auftrag 28.12.2026: 165 Jobs vom November)."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import sources
from news_radar.agents import cluster
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import funde, jobs, orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic


@pytest.fixture
def settings(monkeypatch, tmp_path):
    monkeypatch.setenv("NOTIFY_WEBHOOK_URL", "")
    s = load_settings()
    s.data_dir = tmp_path
    return s


@pytest.fixture
def store(settings):
    with Store(settings.db_path) as st:
        yield st


def jetzt():
    return datetime.now(timezone.utc)


def meldung(titel, stunden=1, **kw):
    return sources.NewsItem(title=titel, url=f"https://www.ruhrnachrichten.de/{abs(hash(titel))}", summary="Tamilen in Hamm",
                            source=kw.pop("source", "Testblatt"), published=jetzt() - timedelta(hours=stunden), **kw)


def kontext(settings, store, client=None):
    return orchestrator.kontext(settings, store, client=client or FakeAnthropic(), fetch_text=lambda u: "", suche=lambda q: [])


def wartende(store, titel, tage, typ="news", quelle="Ruhr Nachrichten", **kw):
    sid = repo.story_anlegen(store, typ=typ, titel=titel, **kw)
    repo.dokument_hinzufuegen(store, sid, url=f"https://x.example/{sid}", quelle=quelle, titel=titel, text="Text",
                              published_at=(jetzt() - timedelta(days=tage)).isoformat(timespec="minutes"))
    jobs.einreihen(store, sid, "recherche", prio=jobs.PRIO_NEWS)
    return sid


def test_scan_raeumt_alte_nachrichten_aus_der_warteschlange(settings, store):
    alt, neu = wartende(store, "Bericht vom November", 45), wartende(store, "Bericht von gestern", 1)
    ctx = kontext(settings, store)
    assert orchestrator.scan(ctx, [])["veraltet_wartend"] == 1
    assert repo.story(store, alt)["status"] == "verworfen" and "Veraltet" in repo.story(store, alt)["notiz"]
    assert not jobs.offen_fuer_story(store, alt) and len(jobs.offen_fuer_story(store, neu)) == 1
    assert repo.story(store, neu)["status"] == "neu"
    assert any(e.get("story") == alt or e.get("data", {}).get("story") == alt for e in store.iter_log("verworfen"))
    assert orchestrator.scan(ctx, [])["veraltet_wartend"] == 0  # idempotent


def test_worker_schreibt_nichts_veraltetes_auch_ohne_vorherigen_scan(settings, store):
    sid = wartende(store, "Bericht vom November", 45)
    client = FakeAnthropic()
    assert dict(orchestrator.abarbeiten(kontext(settings, store, client))) == {"veraltet": 1}
    assert client.requests == [] and repo.story(store, sid)["status"] == "verworfen"


def test_altersgrenze_laesst_ausnahmen_stehen(settings, store):
    frisch = wartende(store, "Alte Story, neue Quelle", 45)
    repo.dokument_hinzufuegen(store, frisch, url="https://y.example/neu", quelle="WDR", titel="Neu", text="Text",
                              published_at=jetzt().isoformat())
    hand = wartende(store, "Von Hand ergänzt", 45, quelle="Redaktion")
    dossier = wartende(store, "Dossier", 45, typ="dossier")
    laeuft = wartende(store, "Läuft gerade", 45)
    store._write("UPDATE workflow_jobs SET status = 'laeuft' WHERE story_id = ?", (laeuft,))
    nachtrag = wartende(store, "Nachtrag", 45)
    store._write("UPDATE stories SET herkunft = 'nachtrag' WHERE id = ?", (nachtrag,))
    entwurf = wartende(store, "Weiter als die Recherche", 45, status="geschrieben")
    orchestrator.scan(kontext(settings, store), [])
    for sid in (frisch, hand, dossier, laeuft, nachtrag, entwurf):
        assert repo.story(store, sid)["status"] != "verworfen", repo.story(store, sid)["titel"]


def test_termine_zaehlen_nach_termindatum_nicht_nach_alter_der_meldung(settings, store):
    def termin(titel, tage):
        sid = wartende(store, titel, 45, typ="event")
        repo.dokument_hinzufuegen(store, sid, url=f"https://x.example/{sid}#daten", art="daten",
                                  text='{"event_datum": "%s"}' % (jetzt() + timedelta(days=tage)).date())
        return sid

    vorbei, kommt = termin("Lichterfest", -20), termin("Pongal", 18)
    orchestrator.scan(kontext(settings, store), [])
    assert repo.story(store, vorbei)["status"] == "verworfen" and repo.story(store, kommt)["status"] == "neu"


def test_altersgrenze_abschaltbar(settings, store):
    settings.story_max_alter_stunden = 0
    sid = wartende(store, "Bericht vom November", 45)
    orchestrator.scan(kontext(settings, store), [])
    assert repo.story(store, sid)["status"] == "neu"


TITEL = ["Tamilische Schule in Hamm feiert Jubiläum", "Tamilen eröffnen Restaurant in Dortmund",
         "Cricket: Tamilisches Team gewinnt Pokal in Köln"]


def test_tageslimit_speichert_funde_und_holt_sie_spaeter_zurueck(settings, store):
    settings.entwuerfe_tag = 1
    ctx = kontext(settings, store)
    items = [meldung(t) for t in TITEL]
    assert orchestrator.scan(ctx, items)["storys"] == 1
    assert funde.zaehlen(store)["offen"] == 2
    zweiter = orchestrator.scan(ctx, items)
    assert zweiter.get("tageslimit", 0) == 0 and funde.zaehlen(store)["offen"] == 2  # nicht doppelt
    # nächster Tag: die Quelle liefert nichts mehr, der Fund kommt trotzdem dran
    store._write("UPDATE stories SET erstellt = ?", ((jetzt() - timedelta(days=2)).isoformat(timespec="seconds"),))
    assert orchestrator.scan(ctx, [])["storys"] == 1
    orchestrator.scan(ctx, [])
    assert funde.zaehlen(store) == {"offen": 1, "erledigt": 1, "abgelaufen": 0}
    assert store.db.execute("SELECT COUNT(*) FROM stories").fetchone()[0] == 2


def test_alter_fund_laeuft_ab_bleibt_aber_gespeichert(settings, store):
    funde.merken(store, meldung(TITEL[0], stunden=100))
    assert orchestrator.scan(kontext(settings, store), []).get("storys", 0) == 0
    assert funde.zaehlen(store) == {"offen": 0, "erledigt": 0, "abgelaufen": 1}


def test_fund_uebersteht_speichern_und_laden(store):
    m = meldung("Pongal", kind="event", facts={"event_datum": "2027-01-15"}, related=[meldung("Zweite Quelle")])
    m.source_published, m.signal = m.published, {"relevanz": 7}
    assert funde.merken(store, m) and not funde.merken(store, m)
    art, zurueck = funde.offene(store)[m.uid]
    assert art == "tageslimit" and zurueck == m and zurueck.signal == {"relevanz": 7}
    assert not funde.merken(store, meldung("Film", kind="kino"))


def test_gespeicherte_funde_belegen_keinen_platz_je_quelle(settings, store):
    """Eine Quelle mit mehr Treffern als max_items: jeder Scan speichert die nächsten, keiner geht verloren."""
    settings.entwuerfe_tag = 0
    ctx = kontext(settings, store)
    quelle = next(q for q in settings.sources if q.name == "Ruhr Nachrichten")
    quelle.max_items = 1
    items = [meldung(t, source=quelle.name) for t in TITEL]
    for n in (1, 2, 3):
        orchestrator.scan(ctx, items)
        assert funde.zaehlen(store)["offen"] == n


def test_bestand_vom_vortag_laesst_platz_fuer_frische_meldungen(settings, store):
    settings.entwuerfe_tag = 3
    titel = [*TITEL, "Bharatanatyam-Abend in Köln begeistert", "Tamilin aus Hamm wird Ärztin des Jahres"]
    for t in titel:
        funde.merken(store, meldung(t, stunden=20))
    ctx = kontext(settings, store)
    morgen = jetzt().astimezone(orchestrator.costs.ZONE).replace(hour=0, minute=3)
    ctx.uhr = lambda: morgen
    assert [orchestrator.scan(ctx, []).get("storys", 0) for _ in range(2)] == [1, 0]
    frisch = meldung("Tamilischer Chor aus Essen singt in der Philharmonie")
    frisch.published = morgen - timedelta(hours=1)
    assert orchestrator.scan(ctx, [frisch])["storys"] == 1
    assert store.db.execute("SELECT COUNT(*) FROM stories WHERE titel = ?", (frisch.title,)).fetchone()[0] == 1
    assert [orchestrator.plaetze_fuer_bestand(5, morgen.replace(hour=h)) for h in (0, 11, 12, 17, 18, 23)] == [2, 2, 4, 4, 5, 5]


@pytest.mark.parametrize("stunde,musik", [(9, 2), (18, 4)])
def test_film_und_musik_belegen_tagsueber_hoechstens_die_haelfte(settings, store, monkeypatch, stunde, musik):
    monkeypatch.setattr(cluster.dubletten, "entscheiden", lambda ctx, paare: [])  # lauter verschiedene Konzerte
    settings.entwuerfe_tag = 4
    ctx = kontext(settings, store)
    now = jetzt().astimezone(orchestrator.costs.ZONE).replace(hour=stunde, minute=3)
    ctx.uhr = lambda: now

    def frisch(titel):
        m = meldung(titel)
        m.published = now - timedelta(hours=1)
        return m
    lieder = [frisch(f"Tamilisches Konzert {t} in Hamm") for t in (
        "Anirudh Abend", "Chor der Kirche", "Geigen Quartett", "Nadaswaram Trio", "Veena Meisterin")]
    stats = orchestrator.scan(ctx, lieder)
    assert stats["storys"] == musik
    if stunde == 9:
        assert stats["mischung"] == 3 and len(funde.offene(store)) == 3  # gemerkt, nicht verloren
        assert orchestrator.scan(ctx, [frisch("Tamilische Schule in Hamm feiert Jubiläum")])["storys"] == 1
        ctx.uhr = lambda: now.replace(hour=18)
        assert orchestrator.scan(ctx, [])["storys"] == 1  # abends füllt der Rest den letzten Platz
