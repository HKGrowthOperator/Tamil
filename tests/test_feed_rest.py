"""Nichts geht verloren: Was ein Scan nicht verarbeitet, liefert der Feed beim nächsten Mal wieder (kein 304)."""

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pytest

from news_radar import net, publisher, sources
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic
from test_schalter import FakeWP, entwurf

JETZT = datetime.now(timezone.utc)
TITEL = ("Tamilischer Chor singt in Zürich", "Tamilen eröffnen Bibliothek in Bern", "Tamilische Ärztin leitet Klinik in Basel",
         "Pongal: Tamilen laden nach Luzern ein", "Tamilisches Theaterstück feiert Premiere in Genf")
FEED = "<rss version='2.0'><channel>" + "".join(
    f"<item><title>{t}</title><link>https://feed.test/{n}</link><pubDate>{format_datetime(JETZT - timedelta(hours=n + 1))}"
    "</pubDate></item>" for n, t in enumerate(TITEL)) + "</channel></rss>"


@pytest.fixture
def umgebung(tmp_path, monkeypatch):
    s = load_settings()
    s.data_dir = tmp_path
    quelle = next(q for q in s.sources if q.name == "SwissTamilMedia · Community")
    s.sources = [quelle]
    s.entwuerfe_tag = 50

    def abruf(url, *, etag="", **kw):
        kopf = dict(url=url, content_type="application/rss+xml", etag='"v1"', last_modified="")
        if etag == '"v1"':
            return net.Fetched(status=304, content=b"", **kopf)
        return net.Fetched(status=200, content=FEED.encode(), **kopf)

    monkeypatch.setattr(net, "safe_get", abruf)
    return s, quelle


def _ctx(s, store):
    return orchestrator.kontext(s, store, client=FakeAnthropic(), fetch_text=lambda u: "", suche=lambda q: [])


def test_mehr_neues_als_max_items_kommt_in_den_naechsten_scans(umgebung):
    s, quelle = umgebung
    with Store(s.db_path) as store:
        zahl = []
        for _ in range(4):
            orchestrator.scan(_ctx(s, store))
            zahl.append(len(repo.stories(store)))
        assert quelle.max_items == 2 and zahl == [2, 4, 5, 5]
        assert store.http_cache_load()  # alles verarbeitet: ab jetzt wieder bedingte Abrufe


def test_abgebrochener_scan_liest_den_feed_noch_einmal(umgebung, monkeypatch):
    s, _ = umgebung
    with Store(s.db_path) as store:
        with monkeypatch.context() as m:
            m.setattr(orchestrator.filtering, "select", lambda *a, **k: 1 / 0)
            with pytest.raises(ZeroDivisionError):
                orchestrator.scan(_ctx(s, store))
        orchestrator.scan(_ctx(s, store))
        assert len(repo.stories(store)) == 2


def test_fehler_im_scan_haelt_freigegebenes_nicht_auf(umgebung, monkeypatch):
    s, _ = umgebung
    wp = FakeWP()
    monkeypatch.setattr(publisher, "make_wordpress", lambda _: wp)
    monkeypatch.setattr(orchestrator, "scan", lambda *a: 1 / 0)
    s.wp_url, s.wp_user, s.wp_app_password = "https://test.example", "u", "p"
    with Store(s.db_path) as store:
        entwurf(store)
    with pytest.raises(ZeroDivisionError):
        orchestrator.lauf(s, items=[])
    with Store(s.db_path) as store:
        lauf = store.recent_runs(1)[0]
    assert len(wp.posts) == 1 and lauf["fehler"] == 1 and lauf["veroeffentlicht"] == 1
