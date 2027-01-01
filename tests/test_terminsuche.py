"""Unscharfe Suche einer Terminseite (Eventfrog) und Programmseiten mit Jahreszahl in der Adresse. Kein Netz."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from news_radar import filtering, kino_providers, net, quellencheck, sources
from news_radar.agents import fundstelle
from news_radar.config import Source, load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator
from news_radar.workflow.fake import FakeAnthropic

NOW = datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
TEXTE = {"https://e.ch/jana": "Jana Nayagan mit Thalapathy, tamilische Originalfassung mit Untertiteln.",
         "https://e.ch/stadtmusik": "Das Neujahrskonzert der Stadtmusik im Casino."}


def termin(titel, url):
    return sources.NewsItem(title=titel, url=url, summary="Sa 16.01.2027 · Burgdorf", source="Eventfrog CH",
                            published=NOW, kind="event", ort="Burgdorf", facts={"event_datum": "2027-01-16"})


@pytest.fixture
def ctx(tmp_path):
    s = load_settings()
    s.data_dir = tmp_path
    gelesen = []

    def text(url):
        gelesen.append(url)
        if url not in TEXTE:
            raise net.HTTPError(503, url)
        return TEXTE[url]

    with Store(s.db_path) as store:
        c = orchestrator.kontext(s, store, client=FakeAnthropic(), fetch_text=text, suche=lambda q: [], uhr=lambda: NOW)
        c.gelesen = gelesen
        yield c


def test_treffer_ohne_tamilisches_wort_wird_nachgelesen(ctx):
    alle = [termin("Jana Nayagan – Kino Rex", "https://e.ch/jana"), termin("Konzert Stadtmusik", "https://e.ch/stadtmusik"),
            termin("Tamil Pongal Fest", "https://e.ch/pongal"), termin("Galaabend", "https://e.ch/kaputt")]
    items, n = fundstelle.ergaenzen(ctx, alle, set(), NOW)
    assert n == 3 and {i.url for i in items} == {"https://e.ch/jana", "https://e.ch/pongal"}
    jana = next(i for i in items if "jana" in i.url)
    assert jana.summary.startswith("Sa 16.01.2027 · Burgdorf") and "tamilische Originalfassung" in jana.summary
    picked = {i.url: filtering.eindeutig(i, ctx.settings) for i in filtering.select(items, ctx.settings, set(), [], now=NOW)}
    assert picked == {"https://e.ch/jana": False, "https://e.ch/pongal": True}  # den ersten beurteilt noch das kleine Modell
    ctx.gelesen.clear()
    fundstelle.ergaenzen(ctx, [termin(i.title, i.url) for i in alle], set(), NOW)
    assert ctx.gelesen == []  # der Ausfall wartet ein paar Stunden
    spaeter = NOW + timedelta(hours=fundstelle.NOCH_EINMAL_H, minutes=1)
    ctx.uhr = lambda: spaeter
    fundstelle.ergaenzen(ctx, [termin(i.title, i.url) for i in alle], set(), spaeter)
    assert ctx.gelesen == ["https://e.ch/kaputt"]  # nur er wird noch einmal versucht


def test_kalender_der_community_bleiben_eindeutig(ctx):
    item = termin("Jahresfest", "https://x.de/1")
    item.source = "Haus der Religionen Bern"
    assert fundstelle.ergaenzen(ctx, [item], set(), NOW) == ([item], 0) and filtering.eindeutig(item, ctx.settings)


def test_zusatzwort_reihum_und_ausfall_kostet_die_hauptsuche_nicht(monkeypatch):
    src = Source(name="E", type="html", url="https://e.ch/?q=tamil", kind="event", interval_minutes=120, selectors={"item": "a", "title": "b"},
                 params={"such_url": "https://e.ch/?q={wort}", "suchworte": ["pongal", "sri lanka"], "pause": 0})
    a, b = (sources._weiteres_suchwort(src, datetime(2027, 1, 5, h, tzinfo=timezone.utc)) for h in (8, 10))
    assert {a, b} == {"https://e.ch/?q=pongal", "https://e.ch/?q=sri+lanka"}

    def get(url, **kw):
        if url != src.url:
            raise net.HTTPError(500, url)
        return SimpleNamespace(text='<a href="/1"><b>Tamil Fest</b></a>')
    monkeypatch.setattr(sources, "_get", get)
    assert [i.title for i in sources.fetch_html(src, load_settings())] == ["Tamil Fest"]
    monkeypatch.setattr(sources, "_get", lambda url, **kw: SimpleNamespace(text='<a href="/1"><b>Tamil Fest</b></a>'))
    assert len(sources.fetch_html(src, load_settings())) == 1  # derselbe Termin aus beiden Suchen zählt einmal


def test_kinoreihe_nimmt_die_seite_des_laufenden_jahres(monkeypatch):
    src = Source(name="Reihe", type="kino", provider="html", url="https://k.de/reihe-2026/", params={"jahr_in_adresse": True})
    seiten = {"https://k.de/reihe-2026/": "alt"}

    def get(url, **kw):
        if url not in seiten:
            raise net.HTTPError(404, url)
        return SimpleNamespace(text=seiten[url])
    monkeypatch.setattr(sources, "_get", get)
    assert kino_providers._seite_des_jahres(src, 2027) == "alt"
    seiten["https://k.de/reihe-2027/"] = "neu"
    assert kino_providers._seite_des_jahres(src, 2027) == "neu" and kino_providers._seite_des_jahres(src, 2026) == "alt"
    monkeypatch.setattr(sources, "fetch_source", lambda s, st: [])
    monkeypatch.setattr(quellencheck, "robots_status", lambda url: "erlaubt")
    assert not quellencheck.pruefe_quelle(src, load_settings(), None, NOW).warnung
