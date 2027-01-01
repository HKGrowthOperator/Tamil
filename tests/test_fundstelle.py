"""Treffer der Volltextsuche ohne Stichwort in der Überschrift: Artikel lesen statt still verwerfen. Kein Netz."""
from datetime import datetime, timedelta, timezone

import pytest

from news_radar import filtering, net, sources
from news_radar.agents import fundstelle
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic

NOW = datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
TEXT = "Die Lesung ist ausverkauft. " * 30 + "Die Autorin kam als Kind tamilischer Eltern aus Jaffna nach Berlin. " + "Ende. " * 40
SEITEN = {"https://www.lokal.de/robots.txt": "User-agent: *\nAllow: /\nSitemap: https://www.lokal.de/news-sitemap.xml",
          "https://www.lokal.de/news-sitemap.xml":
          "<urlset><url><loc>https://www.lokal.de/a/lesung</loc><news:title>Autorin liest in Berlin-Kreuzberg vor vollem Haus"
          "</news:title></url></urlset>"}


def google(titel="Autorin liest in Berlin-Kreuzberg vor vollem Haus - Lokalblatt", n=1, **kw):
    return sources.NewsItem(**{**dict(title=titel, url=f"https://news.google.com/rss/articles/{n}", summary=titel,
                                      source="Google News DACH · Lokalblatt", published=NOW - timedelta(hours=2),
                                      verlag_url="https://www.lokal.de"), **kw})


@pytest.fixture
def umgebung(tmp_path):
    s = load_settings()
    s.data_dir = tmp_path
    gelesen = []

    def seite(url):
        if url not in SEITEN:
            raise net.HTTPError(404, url)
        return SEITEN[url]

    def text(url):
        gelesen.append(url)
        return TEXT if "lesung" in url else "Nichts davon."

    with Store(s.db_path) as store:
        ctx = orchestrator.kontext(s, store, client=FakeAnthropic(), fetch_text=text, suche=lambda q: [], uhr=lambda: NOW)
        ctx.fetch_seite = seite
        yield ctx, gelesen


def test_google_treffer_wird_gelesen_und_kommt_in_die_auswahl(umgebung):
    ctx, gelesen = umgebung
    assert not filtering.select([google()], ctx.settings, set(), [], now=NOW)  # so fiel er bisher heraus
    items, n = fundstelle.ergaenzen(ctx, [google()], set(), NOW)
    assert n == 1 and "tamilischer Eltern aus Jaffna" in items[0].summary
    picked = filtering.select(items, ctx.settings, set(), [], now=NOW)
    assert len(picked) == 1 and not filtering.eindeutig(picked[0], ctx.settings)  # Nebenbemerkung? Das prüft erst Haiku
    items, n = fundstelle.ergaenzen(ctx, [google()], set(), NOW)
    assert n == 0 and "tamilischer" in items[0].summary and gelesen == ["https://www.lokal.de/a/lesung"]


def test_ganzer_scan_macht_daraus_eine_story(umgebung):
    ctx, _ = umgebung
    stats = orchestrator.scan(ctx, [google()])
    assert stats["artikel_gelesen"] == 1 and stats["storys"] == 1
    assert repo.stories(ctx.store)[0]["titel"].startswith("Autorin liest")


def test_nur_stumme_frische_ungesehene_treffer_der_suchdienste(umgebung):
    ctx, gelesen = umgebung
    andere = [google("Tamilischer Verein feiert - Lokalblatt", 2), google(n=3, source="Tamil Guardian"),
              google(n=4, published=NOW - timedelta(days=30)), google("Jana Nayagan: Vijay im Kino - Lokalblatt", 5),
              google(n=6)]
    items, n = fundstelle.ergaenzen(ctx, andere, {andere[-1].uid}, NOW)
    assert n == 0 and gelesen == [] and len(items) == 5


def test_grenze_je_scan_und_je_seite_rest_folgt(umgebung, monkeypatch):
    ctx, _ = umgebung
    monkeypatch.setattr(fundstelle, "JE_SCAN", 3)
    viele = [google(f"Stadtfest Nummer {n} lockt viele Besucher an - Blatt", n, verlag_url=f"https://blatt{n // 4}.de")
             for n in range(8)]
    items, n = fundstelle.ergaenzen(ctx, viele, set(), NOW)
    assert n == 3 and len(items) == 3
    items, n = fundstelle.ergaenzen(ctx, viele, set(), NOW)
    assert n == 3 and len(items) == 6


def test_gdelt_adresse_wird_direkt_gelesen(umgebung):
    ctx, gelesen = umgebung
    item = google("Fest der Kulturen", url="https://b.de/lesung", source="GDELT · b.de", verlag_url="")
    items, _ = fundstelle.ergaenzen(ctx, [item], set(), NOW)
    assert "tamilischer" in items[0].summary and gelesen == ["https://b.de/lesung"]


def test_ausfall_einer_seite_haelt_nichts_auf(umgebung):
    ctx, _ = umgebung
    ctx.fetch_text = lambda u: (_ for _ in ()).throw(net.HTTPError(500, u))
    items, n = fundstelle.ergaenzen(ctx, [google()], set(), NOW)
    assert n == 1 and items == []  # kein Urteil: die Meldung wartet


@pytest.mark.parametrize("fehler", ["leer", "ausnahme"])
def test_nicht_lesbare_seite_ist_kein_urteil(umgebung, fehler):
    """Ausfall oder 429: nicht 14 Tage lang als „nennt nichts Tamilisches“ merken, sondern nach Stunden neu lesen."""
    ctx, gelesen = umgebung
    lesbar = ctx.fetch_text

    def weg(url):
        gelesen.append(url)
        if fehler == "ausnahme":
            raise net.HTTPError(429, url)
        return ""

    ctx.fetch_text = weg
    for _ in range(2):  # der zweite Scan gleich danach fragt die Seite nicht noch einmal
        assert fundstelle.ergaenzen(ctx, [google()], set(), NOW)[0] == []
    assert len(gelesen) == 1
    ctx.fetch_text = lesbar
    spaeter = NOW + timedelta(hours=fundstelle.NOCH_EINMAL_H, minutes=1)
    assert "tamilischer" in fundstelle.ergaenzen(ctx, [google()], set(), spaeter)[0][0].summary
