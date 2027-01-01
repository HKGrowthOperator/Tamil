"""Die Quelle ändert einen Termin unter derselben Adresse, über den es schon einen Beitrag gibt."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import autopilot, filtering, sources, waechter
from news_radar.config import Source, load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo

JETZT = datetime.now(timezone.utc)
URL = "https://kalender.example/events/pongal-hamm"


def tag(n):
    return (JETZT + timedelta(days=n)).date().isoformat()


@pytest.fixture
def env(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY", "GEMINI_API_KEY",
                "BILD_POOL_DIR", "NOTIFY_WEBHOOK_URL", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    with Store(s.db_path) as store:
        yield s, store


def termin(datum, **facts):
    return sources.NewsItem(title="Pongal in Hamm", url=URL, summary="", source="Kalender", published=JETZT, kind="event",
                            ort="Hamm", facts={"event_datum": datum, **facts})


def geschrieben(s, store, datum, status):
    """Story aus dem ersten Scan, Entwurf fertig."""
    item = termin(datum)
    sid = repo.story_anlegen(store, typ="event", titel=item.title, ort="Hamm", status="fertig")
    from news_radar.agents import research

    research.dokumente_aus_meldung(orchestrator.kontext(s, store), sid, item, "Kalender")
    store.mark(item.uid, item.title, item.url, item.source, "story")
    did = store.insert_draft(dict(uid=item.uid, typ="event", story_id=sid, titel=item.title, teaser="", inhalt_html="",
                                  kategorie="events", event_datum=datum))
    store._write("UPDATE drafts SET status = ?, created_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (status, did))
    return did


def scan(s, store, *items):
    return orchestrator.scan(orchestrator.kontext(s, store), list(items))


@pytest.mark.parametrize("neu, wort", [(termin(tag(20)), "verschoben"), (termin(tag(10), abgesagt="abgesagt"), "abgesagt")])
def test_aenderung_wird_gemeldet_und_haelt_den_autopilot_an(env, neu, wort):
    s, store = env
    online, offen = geschrieben(s, store, tag(10), "veroeffentlicht"), None
    scan(s, store, neu)
    scan(s, store, neu)  # zweiter Scan: keine zweite Meldung
    p = [x for x in waechter.pruefen(store, s) if x.id == f"absage_{online}"]
    assert len(p) == 1 and wort in p[0].text
    assert store.db.execute("SELECT COUNT(*) FROM source_documents WHERE quelle = 'Termin-Abgleich'").fetchone()[0] == 1
    assert store.db.execute("SELECT COUNT(*) FROM stories").fetchone()[0] == 1  # keine eigene Story daraus
    store._write("UPDATE drafts SET status = 'neu' WHERE id = ?", (online,))
    d = store.get_draft(online)
    assert not autopilot.pruefen(store, s, d, autopilot.Konfig(an=True, weit=True), JETZT)["A5"]["ok"]


def test_offener_entwurf_bekommt_einen_hinweis(env):
    s, store = env
    did = geschrieben(s, store, tag(10), "neu")
    scan(s, store, termin(tag(20)))
    assert any("verschoben" in h for h in store.get_draft(did)["hinweise"])


@pytest.mark.parametrize("alt, items", [
    (10, [termin(tag(10))]),                       # unverändert
    (10, [termin(tag(10)), termin(tag(17))]),      # Seite mit mehreren Tagen, der alte ist dabei
    (0, [termin(tag(7))]),                         # wöchentlicher Termin zeigt schon den nächsten
])
def test_keine_falsche_meldung(env, alt, items):
    s, store = env
    geschrieben(s, store, tag(alt), "veroeffentlicht")
    scan(s, store, *items)
    assert not store.db.execute("SELECT 1 FROM source_documents WHERE quelle = 'Termin-Abgleich'").fetchone()


def test_jsonld_absage_wird_gelesen_aber_nie_zur_story(env):
    s, store = env
    seite = ('<script type="application/ld+json">{"@type":"Event","name":"Pongal","startDate":"%sT17:00","eventStatus":'
             '"https://schema.org/%s"}</script>')
    q = Source(name="Kalender", type="jsonld_events", url="https://kalender.example", kind="event")
    item = sources.jsonld_absage(seite % (tag(10), "EventCancelled"), URL, q, JETZT)
    assert item.facts["abgesagt"] == "abgesagt"
    assert sources.jsonld_absage(seite % (tag(10), "EventScheduled"), URL, q, JETZT) is None
    assert filtering.select([item], s, set(), []) == []
    scan(s, store, item)
    assert store.db.execute("SELECT COUNT(*) FROM stories").fetchone()[0] == 0


def test_andere_uhrzeit_am_selben_tag(env):
    s, store = env
    item = termin(tag(10), event_zeit="19:30")
    sid = repo.story_anlegen(store, typ="event", titel=item.title, ort="Hamm", status="fertig")
    from news_radar.agents import research

    research.dokumente_aus_meldung(orchestrator.kontext(s, store), sid, item, "Kalender")
    store.mark(item.uid, item.title, item.url, item.source, "story")
    did = store.insert_draft(dict(uid=item.uid, typ="event", story_id=sid, titel=item.title, teaser="", inhalt_html="",
                                  kategorie="events", event_datum=tag(10)))
    scan(s, store, termin(tag(10), event_zeit="19:30"))
    scan(s, store, termin(tag(10), event_zeit="19:30"), termin(tag(10), event_zeit="21:00"))  # zweite Vorstellung
    scan(s, store, termin(tag(10)))  # Quelle nennt gerade keine Uhrzeit
    assert store.get_draft(did)["hinweise"] == []
    for _ in range(2):
        scan(s, store, termin(tag(10), event_zeit="18:00"))
    hinweise = store.get_draft(did)["hinweise"]
    assert len(hinweise) == 1 and "jetzt 18:00 Uhr, vorher 19:30 Uhr" in hinweise[0] and waechter.ist_absage(hinweise[0])


def test_alter_letzter_tag_einer_spanne_ist_keine_verschiebung(env):
    """Früher gespeichert: 18. (letzter Tag), heute gelesen: 16. bis 18."""
    s, store = env
    geschrieben(s, store, tag(12), "veroeffentlicht")
    scan(s, store, termin(tag(10), event_ende=tag(12)))
    assert not store.db.execute("SELECT 1 FROM source_documents WHERE quelle = 'Termin-Abgleich'").fetchone()
