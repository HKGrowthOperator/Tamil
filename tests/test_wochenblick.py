"""Wochenblick: Terminübersicht aus veröffentlichten Beiträgen, ohne Modell, höchstens einmal je Woche."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from news_radar import autopilot, dienst, render, schalter, wochenblick
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo

DO = datetime(2027, 1, 7, 8, 0, tzinfo=ZoneInfo("Europe/Berlin"))  # Donnerstag


@pytest.fixture
def env(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY", "GEMINI_API_KEY",
                "BILD_POOL_DIR", "NOTIFY_WEBHOOK_URL", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    with Store(s.db_path) as store:
        yield s, store


def beitrag(store, titel, datum="", *, typ="event", ort="Hamm", status="veroeffentlicht", fakten=None, link=None):
    sid = repo.story_anlegen(store, typ="event", titel=titel, status="fertig")
    did = store.insert_draft(dict(uid=f"u{sid}", typ=typ, story_id=sid, titel=titel, teaser="", inhalt_html="<p>x</p>",
                                  kategorie="events", event_datum=datum, event_ort=ort, ort=ort, fakten=fakten or {}))
    store._write("UPDATE drafts SET status = ?, wp_link = ? WHERE id = ?",
                 (status, f"https://t.example/{sid}/" if link is None else link, did))
    return did


def fuellen(store):
    beitrag(store, "Pongal <Hamm>", "2027-01-16T17:00", fakten={"event_preis": "frei"})
    beitrag(store, "Konzert Zürich", "2027-01-09T19:30", ort="Zürich")
    beitrag(store, "Ausstellung Köln", "2027-01-02", ort="Köln", fakten={"event_ende": "2027-01-10"})
    beitrag(store, "Coolie im Kino", typ="kino_termine", ort="", fakten={"film": "Coolie", "kinos": [
        {"kino": "C", "stadt": "Essen", "termine": ["2027-01-08T20:00"]}, {"kino": "D", "stadt": "Bonn", "termine": ["2026-12-20"]}]})


def test_sammelt_nur_was_online_ist_und_stattfindet(env):
    _, store = env
    fuellen(store)
    beitrag(store, "Nur Entwurf", "2027-01-09", status="neu")
    beitrag(store, "Ohne Adresse", "2027-01-09", link="")
    beitrag(store, "Zu spät", "2027-02-09")
    beitrag(store, "Vorbei", "2027-01-05")
    beitrag(store, "Konzert abgesagt", "2027-01-09")
    beitrag(store, "konzert zürich", "2027-01-09T19:30", ort="Zürich")  # doppelt
    weg = beitrag(store, "Lesung Bern", "2027-01-09", ort="Bern")
    repo.dokument_hinzufuegen(store, store.get_draft(weg)["story_id"], url="https://q.de/2", titel="Lesung in Bern fällt aus")
    events, filme = wochenblick.sammeln(store, date(2027, 1, 7), date(2027, 1, 17))
    assert [e["titel"].casefold() for e in events] == ["ausstellung köln", "konzert zürich", "pongal <hamm>"]
    assert filme == [{"film": "Coolie", "staedte": ["Essen"], "url": filme[0]["url"]}]


def test_entwurf_einmal_je_woche_mit_freigabe_von_hand(env):
    s, store = env
    ctx = orchestrator.kontext(s, store)
    assert wochenblick.lauf(ctx, DO)["ergebnis"] == "zu wenige Termine"
    fuellen(store)
    e = wochenblick.lauf(ctx, DO)
    d = store.get_draft(e["entwurf"])
    assert d["status"] == "neu" and d["titel"] == "Tamilische Termine vom 7. bis 17. Januar" and d["bild_datei"]
    html = render.render_content(d)
    assert "Samstag, 9. Januar" in html and "19:30 Uhr · Zürich" in html and "Eintritt: frei" in html
    assert "läuft seit 2. Januar, bis 10. Januar" in html and "Pongal &lt;Hamm&gt;" in html and "Essen" in html
    assert wochenblick.lauf(ctx, DO)["ergebnis"] == "schon da"
    assert repo.bezahlte_storys_heute(store, "2000-01-01") == 4  # zählt nicht zum Tageslimit
    assert not autopilot.pruefen(store, s, d, autopilot.Konfig(an=True, weit=True), DO)["A1"]["ok"]


def test_schalter_und_plan(env):
    s, store = env
    assert "wochenblick" not in [e.name for e in dienst.plan(s, {})]
    assert "wochenblick" in [e.name for e in dienst.plan(s, {"RADAR_WOCHENBLICK": "an"})]
    schalter.setzen(store, "redaktion", True, wer="luis", grund="x")
    with pytest.raises(schalter.Gestoppt):
        wochenblick.lauf(orchestrator.kontext(s, store), DO)


def test_abbruch_vor_dem_entwurf_wird_nachgeholt(env, monkeypatch):
    s, store = env
    ctx = orchestrator.kontext(s, store)
    fuellen(store)
    with monkeypatch.context() as m:
        m.setattr(orchestrator, "entwurf_anlegen", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Neustart")))
        with pytest.raises(RuntimeError):
            wochenblick.lauf(ctx, DO)
    n = store.db.execute("SELECT COUNT(*) FROM stories").fetchone()[0]
    assert wochenblick.lauf(ctx, DO).get("entwurf")
    assert store.db.execute("SELECT COUNT(*) FROM stories").fetchone()[0] == n
