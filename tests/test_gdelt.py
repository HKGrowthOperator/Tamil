"""GDELT als Quelle: direkte Adressen der Verlage, Fundstelle aus dem Artikel (01.01.2027). Kein Netz."""

import json
from datetime import datetime, timezone

import pytest

from news_radar import filtering, net, sources
from news_radar.config import load_settings
from news_radar.pipeline import quelle_name


def antwort(inhalt):
    roh = inhalt if isinstance(inhalt, bytes) else json.dumps({"articles": inhalt}).encode()
    return net.Fetched(url="https://api.gdeltproject.org/", status=200, content=roh, content_type="application/json")


def artikel(titel, url="https://www.lokal.de/a", domain="lokal.de"):
    return {"url": url, "url_mobile": "", "title": titel, "seendate": "20270101T101500Z", "socialimage": "",
            "domain": domain, "language": "German", "sourcecountry": "Germany"}


@pytest.fixture
def quelle(monkeypatch):
    sources._GDELT_GELESEN.clear()
    s = load_settings()
    return s, next(q for q in s.sources if q.type == "gdelt")


def test_treffer_im_titel_und_im_text(quelle, monkeypatch):
    s, q = quelle
    monkeypatch.setattr(sources, "_get", lambda url, **kw: antwort([
        artikel("Tamilischer Verein feiert , sagt der Chef", "https://a.de/1"),
        artikel("Fest der Kulturen in Konz", "https://b.de/2", "b.de"), artikel("", "https://c.de/3"),
        artikel("Böse", "javascript:alert(1)")]))
    gelesen = []
    monkeypatch.setattr(sources, "fetch_article_text", lambda u: gelesen.append(u) or (
        "Hunderte kamen auf den Marktplatz. " * 12 + "Die tamilische Tanzgruppe aus Trier eröffnete das Programm."))
    items = sources.fetch_gdelt(q, s)
    assert [i.title for i in items] == ["Tamilischer Verein feiert, sagt der Chef", "Fest der Kulturen in Konz"]
    assert quelle_name(items[1]) == "b.de"
    assert items[0].published == datetime(2027, 1, 1, 10, 15, tzinfo=timezone.utc) and items[0].url == "https://a.de/1"
    assert "tamilische Tanzgruppe aus Trier" in items[1].summary and items[1].source == "GDELT · b.de"
    sources.fetch_gdelt(q, s)
    assert gelesen == ["https://b.de/2"]  # nur ohne Stichwort im Titel, nur einmal
    assert filtering.eindeutig(items[0], s) and not filtering.eindeutig(items[1], s)  # Nebenbemerkung: erst Haiku


def test_hoechstens_so_viele_artikel_wie_eingestellt(quelle, monkeypatch):
    s, q = quelle
    monkeypatch.setattr(sources, "_get", lambda url, **kw: antwort([artikel("Stadtfest", f"https://b.de/{n}") for n in range(9)]))
    monkeypatch.setattr(sources, "fetch_article_text", lambda u: "")
    assert len(sources.fetch_gdelt(q, s)) == 6 and len(sources.fetch_gdelt(q, s)) == 9


def test_klartext_statt_json(quelle, monkeypatch):
    s, q = quelle
    monkeypatch.setattr(sources, "_get", lambda url, **kw: antwort(b"Please limit requests to one every 5 seconds."))
    with pytest.raises(sources.RateLimited):
        sources.fetch_gdelt(q, s)
    monkeypatch.setattr(sources, "_get", lambda url, **kw: antwort(b"Your query was too short"))
    with pytest.raises(ValueError, match="too short"):
        sources.fetch_gdelt(q, s)
    monkeypatch.setattr(sources, "_get", lambda url, **kw: antwort(b"{}"))
    assert sources.fetch_gdelt(q, s) == []


def test_unbekannte_seite_aus_gdelt_ist_allein_kein_beleg(quelle, tmp_path):
    from news_radar.agents import research
    from news_radar.store import Store
    from news_radar.workflow import orchestrator, repo
    from news_radar.workflow.fake import FakeAnthropic

    s, _ = quelle
    s.data_dir = tmp_path
    with Store(s.db_path) as store:
        ctx = orchestrator.kontext(s, store, client=FakeAnthropic(), suche=lambda q: [],
                                   fetch_text=lambda u: "Die tamilische Schule in Konz feiert. " * 60)
        primaer = {}
        for name, url in (("unbekannt", "https://irgendwer.example/a"), ("register", "https://hindutempleberlin.de/a")):
            sid = repo.story_anlegen(store, typ="news", titel=f"Tamilische Schule {name}")
            repo.dokument_hinzufuegen(store, sid, url=url, quelle="GDELT · x.example", publisher=name, art="zusammenfassung", text="x")
            primaer[name] = research.belege_sammeln(ctx, repo.story(store, sid))[0].primaer
        assert primaer == {"unbekannt": False, "register": True}
