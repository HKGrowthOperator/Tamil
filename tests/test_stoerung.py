"""Störung der Modell-API (workflow/stoerung.py): Konto- und Anbieterfehler kosten keine Story."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import jobs, orchestrator, repo, stoerung
from news_radar.workflow.fake import FakeAnthropic
from test_redaktion import ARTIKEL, SCHULE, meldung


class ApiFehler(Exception):
    def __init__(self, text, status=None):
        super().__init__(text)
        self.status_code = status


class APIConnectionError(Exception):
    pass


class APITimeoutError(APIConnectionError):
    pass


GUTHABEN = ApiFehler("Your credit balance is too low to access the Anthropic API.", 400)


@pytest.fixture
def settings(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "NOTIFY_WEBHOOK_URL", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY",
                "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    return s


def _ctx(settings, store, client):
    return orchestrator.kontext(settings, store, client=client, fetch_text=lambda u: SCHULE if "schule" in u else ARTIKEL,
                               suche=lambda q: [])


def _weiter(store):
    """Pause abgelaufen."""
    alt = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(timespec="seconds")
    store._write("UPDATE workflow_jobs SET naechster_versuch = ? WHERE status = 'offen'", (alt,))
    s = stoerung.stand(store)
    if s:
        import json

        store._write("UPDATE zustand SET wert = ? WHERE schluessel = ?", (json.dumps({**s, "bis": alt}), stoerung.SCHLUESSEL))


@pytest.mark.parametrize("exc,art", [
    (ApiFehler("invalid x-api-key", 401), "zugang"), (ApiFehler("billing", 402), "zugang"), (GUTHABEN, "zugang"),
    (ApiFehler("You have reached your specified API usage limits", 400), "zugang"), (ApiFehler("model: x", 404), "zugang"),
    (ApiFehler("rate", 429), "ueberlast"), (ApiFehler("overloaded", 529), "ueberlast"), (APIConnectionError("weg"), "ueberlast"),
    (APITimeoutError("zu langsam"), ""), (ApiFehler("max_tokens: zu groß", 400), ""), (ValueError("x"), "")])
def test_einordnen(exc, art):
    assert stoerung.einordnen(exc) == art


def test_leeres_guthaben_verliert_keine_story_und_geht_danach_weiter(settings):
    items = [meldung(t, "Tamilen feiern", source=f"Blatt {i}", url=f"https://www.ruhrnachrichten.de/{['fest', 'schule'][i]}")
             for i, t in enumerate(["Tamilisches Lichterfest im Tempel Hamm", "Tamilische Schule in Köln feiert Jubiläum"])]
    with Store(settings.db_path) as store:
        kaputt = FakeAnthropic(fehler={"recherche": GUTHABEN})
        ctx = _ctx(settings, store, kaputt)
        orchestrator.scan(ctx, items)
        for _ in range(5):  # weit mehr als die drei Versuche eines Jobs
            orchestrator.abarbeiten(ctx)
            _weiter(store)
        assert len(kaputt.requests) == 5  # je Pause genau ein Versuch, nicht einer je Story
        assert jobs.zaehlen(store)["tot"] == 0 and jobs.zaehlen(store)["offen"] == 2
        assert stoerung.stand(store)["art"] == "zugang" and stoerung.stand(store)["zahl"] == 5
        stats = orchestrator.abarbeiten(_ctx(settings, store, FakeAnthropic()))
        assert stats["fertig"] == 16 and stoerung.stand(store) is None
        assert len(store.list_drafts("neu")) == 2


def test_waehrend_der_pause_geht_kein_aufruf_hinaus_kino_laeuft_weiter(settings):
    with Store(settings.db_path) as store:
        stoerung.melden(store, "ueberlast", "529")
        fake = FakeAnthropic()
        ctx = _ctx(settings, store, fake)
        kino = meldung("„Jailer 2“ (Tamil) läuft in 1 Kino", "CineStar", source="CineStar", kind="kino",
                       url="https://cinestar.de/jailer", uid_override="kino:jailer2-w46", facts={
                           "film": "Jailer 2", "woche": "2026-W46", "kinos": [
                               {"kino": "CineStar Mainz", "stadt": "Mainz", "land": "DE", "termine": [], "url": "u"}]})
        orchestrator.scan(ctx, [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern"), kino])
        orchestrator.abarbeiten(ctx)
        assert fake.requests == [] and [d["typ"] for d in store.list_drafts("neu")] == ["kino_termine"]
        with pytest.raises(stoerung.ApiStoerung):
            ctx.claude.call("seo", "s", "u", orchestrator.seo.SeoErgebnis)


def test_pausen_werden_laenger_und_zwei_worker_zaehlen_einmal(settings):
    with Store(settings.db_path) as store:
        t = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
        a = stoerung.melden(store, "ueberlast", "529", t)
        assert stoerung.melden(store, "ueberlast", "529", t + timedelta(seconds=5)) == a
        b = stoerung.melden(store, "ueberlast", "529", t + timedelta(seconds=61))
        assert b["zahl"] == 2 and b["seit"] == a["seit"] and b["bis"].endswith("12:03:01+00:00")


def _fremder_erfolg(store):
    store._write("INSERT INTO agent_usage (ts, job_id, rolle, provider, modell_angefragt, status) "
                 "VALUES ('2027-01-01T00:00:00+00:00', 999, 'text', 'anthropic', 'x', 'ok')")


def test_langer_ausfall_kostet_keine_story(settings):
    """Anbieter vier Stunden weg (24 Pausen zu zehn Minuten): Niemand kommt durch, also liegt es nicht am Job."""
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, FakeAnthropic(fehler={"recherche": ApiFehler("overloaded", 529)}))
        orchestrator.scan(ctx, [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern")])
        for _ in range(24):
            orchestrator.abarbeiten(ctx)
            _weiter(store)
        assert jobs.zaehlen(store)["tot"] == 0 and jobs.zaehlen(store)["offen"] == 1
        orchestrator.abarbeiten(_ctx(settings, store, FakeAnthropic()))
        assert len(store.list_drafts("neu")) == 1


def test_nach_der_pause_probiert_es_zuerst_ein_anderer_job(settings):
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, FakeAnthropic(fehler={"recherche": ApiFehler("overloaded", 529)}))
        orchestrator.scan(ctx, [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern")])
        orchestrator.abarbeiten(ctx)
        job = store.db.execute("SELECT naechster_versuch FROM workflow_jobs").fetchone()[0]
        assert (datetime.fromisoformat(job) - datetime.fromisoformat(stoerung.stand(store)["bis"])).seconds == stoerung.VORTRITT


def test_anfrage_die_immer_scheitert_endet_trotzdem(settings):
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, FakeAnthropic(fehler={"recherche": ApiFehler("internal", 500)}))
        orchestrator.scan(ctx, [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern")])
        for _ in range(stoerung.MAX_UEBERLAST_JE_JOB + 3):
            orchestrator.abarbeiten(ctx)
            _fremder_erfolg(store)
            _weiter(store)
        assert jobs.zaehlen(store)["tot"] == 1


def test_angefangenes_vor_neuem_und_neues_vor_altem(settings):
    with Store(settings.db_path) as store:
        a, b = (repo.story_anlegen(store, typ="news", titel=t) for t in ("alt", "neu"))
        alt = jobs.einreihen(store, a, "recherche", prio=20)
        neu = jobs.einreihen(store, b, "recherche", prio=20)
        assert jobs.naechster(store)["id"] == neu
        text = jobs.einreihen(store, b, "schreiben", prio=20)
        eilig = jobs.einreihen(store, b, "recherche", prio=30, key="x")
        assert [jobs.naechster(store)["id"] for _ in range(3)] == [eilig, text, alt]


def _eine_story(settings, store, client):
    ctx = _ctx(settings, store, client)
    orchestrator.scan(ctx, [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern")])
    for _ in range(4):
        orchestrator.abarbeiten(ctx)
        _weiter(store)
    return store.db.execute("SELECT id FROM stories").fetchone()[0]


def test_ablehnung_wird_nicht_dreimal_bezahlt(settings):
    client = FakeAnthropic(ablehnen=("text",))
    with Store(settings.db_path) as store:
        sid = _eine_story(settings, store, client)
        story = repo.story(store, sid)
    assert client.rollen().count("text") == 1
    assert story["status"] == "verworfen" and "lehnt das Thema ab" in story["notiz"]


def test_abgeschnittene_antwort_bekommt_beim_zweiten_versuch_mehr_platz(settings):
    client = FakeAnthropic(abschneiden=("text",))
    with Store(settings.db_path) as store:
        _eine_story(settings, store, client)
    grenzen = [r["kwargs"]["max_tokens"] for r in client.requests if r["rolle"] == "text"]
    assert grenzen == [16000, 32000, 32000]


def test_worker_ueberlebt_eine_gesperrte_datenbank(settings, monkeypatch):
    import sqlite3
    import threading

    with Store(settings.db_path) as store:
        orchestrator.scan(_ctx(settings, store, FakeAnthropic()),
                          [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern")])
    echt, aufrufe, stop = orchestrator.abarbeiten, [], threading.Event()

    def abarbeiten(ctx, **kw):
        aufrufe.append(1)
        if len(aufrufe) == 1:
            raise sqlite3.OperationalError("database is locked")
        stats = echt(ctx, **kw)
        stop.set()
        return stats

    monkeypatch.setattr(orchestrator, "abarbeiten", abarbeiten)
    stats = orchestrator.worker(settings, parallel=1, pause=0.01, stop=stop, client_factory=FakeAnthropic,
                                kontext_kw={"fetch_text": lambda u: ARTIKEL, "suche": lambda q: []})
    assert len(aufrufe) == 2 and stats["fertig"] >= 5


@pytest.mark.parametrize("abbruch", ["dokumente", "aufgabe"])
def test_abbruch_zwischen_story_und_aufgabe_wird_beim_naechsten_scan_nachgeholt(settings, monkeypatch, abbruch):
    class Abgeschossen(BaseException):
        pass

    def weg(*a, **k):
        raise Abgeschossen
    m = [meldung("Tamilisches Lichterfest im Tempel Hamm", "Tamilen feiern")]
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, FakeAnthropic())
        with monkeypatch.context() as mp:
            mp.setattr(*((orchestrator.research, "dokumente_aus_meldung") if abbruch == "dokumente"
                         else (orchestrator.jobs, "einreihen")), weg)
            with pytest.raises(Abgeschossen):
                orchestrator.scan(ctx, m)
        assert orchestrator.scan(ctx, m)["nachgeholt"] == 1
        assert not orchestrator.scan(ctx, m).get("nachgeholt")
        orchestrator.abarbeiten(ctx)
        assert len(store.list_drafts("neu")) == 1
