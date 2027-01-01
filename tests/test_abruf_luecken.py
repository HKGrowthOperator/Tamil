"""Abruf ohne stille Lücken: jede Suchabfrage kommt dran, Teilergebnisse gehen nicht verloren (01.01.2027)."""

import threading
from types import SimpleNamespace

import pytest

from news_radar import net, sources
from news_radar.config import load_settings
from news_radar.store import Store


@pytest.fixture()
def google(monkeypatch):
    s = load_settings()
    quelle = next(q for q in s.sources if q.type == "gnews_region")
    monkeypatch.setattr(sources, "_RUNDE", {})
    monkeypatch.setattr(sources.time, "sleep", lambda _: None)
    monkeypatch.setattr(sources, "_feed_items", lambda inhalt, q, now=None: [
        SimpleNamespace(uid=inhalt, title=inhalt, url=inhalt, kind="news")])
    return s, quelle


def test_jede_suchabfrage_kommt_in_einer_runde_dran(google, monkeypatch, tmp_path):
    """Die Runde zählt Abrufe, nicht die Uhr: Dauert ein Takt sechs Minuten, fehlten sonst manche Orte für immer. Der
    Zähler steht in der Datenbank, weil jeder Scan ein eigener Prozess ist."""
    s, quelle = google
    s = s.__class__(**{**s.__dict__, "sources": [quelle]})
    gefragt = []
    monkeypatch.setattr(sources, "_get", lambda url, **kw: gefragt.append(url) or SimpleNamespace(content=url))
    alle = sources.region_queries(quelle, s)
    with Store(tmp_path / "r.sqlite") as store:
        for _ in range(-(-len(alle) // 3) + 1):
            sources._RUNDE.clear()  # neuer Prozess
            sources.fetch_all(s, store, stand_merken=False)
    assert set(gefragt) == set(alle)


@pytest.mark.parametrize("fehler, pause", [(net.HTTPError(503, "x"), 0), (sources.RateLimited("x"), 30)])
def test_fehler_bei_einer_abfrage_behaelt_die_treffer_der_anderen(google, monkeypatch, fehler, pause):
    s, quelle = google
    zahl = []

    def abruf(url, **kw):
        zahl.append(url)
        if len(zahl) == 3:
            raise fehler
        return SimpleNamespace(content=url)

    monkeypatch.setattr(sources, "_get", abruf)
    with pytest.raises(sources.Teilausfall) as teil:
        sources.fetch_gnews_region(quelle, s)
    assert len(teil.value.items) == (2 if pause else 5) and teil.value.pause_minuten == pause


def test_gar_keine_antwort_bleibt_ein_ausfall(google, monkeypatch):
    s, quelle = google

    def abruf(url, **kw):
        raise net.HTTPError(503, "x")

    monkeypatch.setattr(sources, "_get", abruf)
    with pytest.raises(net.HTTPError):
        sources.fetch_gnews_region(quelle, s)


def test_zu_spaete_quelle_gilt_nicht_als_gelaufen(tmp_path, monkeypatch):
    """Nach dem Zeitbudget verworfene Meldungen müssen beim nächsten Lauf wiederkommen: kein „ok“, kein ETag."""
    s = load_settings()
    quelle = next(q for q in s.sources if q.type == "rss")
    s = s.__class__(**{**s.__dict__, "sources": [quelle], "fetch_seconds": 0.05})
    store = Store(tmp_path / "r.sqlite")
    weiter = threading.Event()

    def spaet(source, settings):
        weiter.wait(5)
        sources.CONDITIONAL.put(source.url, "etag", "")
        return []

    monkeypatch.setattr(sources, "fetch_source", spaet)
    assert sources.fetch_all(s, store, stand_merken=False) == []
    stand = sources.CONDITIONAL
    faeden = [t for t in threading.enumerate() if "ThreadPool" in t.name]
    weiter.set()
    for t in faeden:
        t.join(5)
    zeile = next(z for z in store.source_status_all() if z["name"] == quelle.name)
    assert zeile["last_ok"] is None and "Zeitbudget" in zeile["error_msg"]
    assert stand.changed == {}


def test_seite_ohne_feed_ist_ein_fehler_und_kein_leerer_erfolg(monkeypatch):
    """Zustimmungs- oder Sperrseite mit Status 200: Der Stand darf nicht gemerkt werden, sonst folgt „unverändert“."""
    s = load_settings()
    quelle = next(q for q in s.sources if q.type == "rss")
    monkeypatch.setattr(sources, "CONDITIONAL", sources.Conditional())

    def abruf(url, **kw):
        sources.CONDITIONAL.put(url, "etag", "")
        return SimpleNamespace(content=b"<html><body>Bitte zustimmen</body></html>", not_modified=False)

    monkeypatch.setattr(sources, "_get", abruf)
    with pytest.raises(ValueError, match="kein Feed"):
        sources.fetch_rss(quelle, s)
    assert sources.CONDITIONAL.changed == {}
    leer = b'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title></channel></rss>'
    monkeypatch.setattr(sources, "_get", lambda url, **kw: SimpleNamespace(content=leer, not_modified=False))
    assert sources.fetch_rss(quelle, s) == []
