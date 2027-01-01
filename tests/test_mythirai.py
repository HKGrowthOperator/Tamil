"""Terminkalender ohne JSON-LD (myThirai): Termine aus Sitemap und sichtbarem Text. Der Aufbau der echten Seite ist nur
als Text bekannt; die Muster hier decken die gängigen Schreibweisen ab."""
from datetime import datetime, timezone

import pytest

from news_radar import net, sources
from news_radar.config import load_settings

JETZT = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
URL = "https://www.mythirai.com"


def _seite(titel, zeilen, kopf=""):
    return (f"<html><head><meta property='og:title' content='{titel} – Event in Germany | myThirai'>{kopf}</head><body>"
            f"<nav>Home 02.02.2029</nav><h1>{titel}</h1>" + "".join(f"<div>{z}</div>" for z in zeilen)
            + "<h2>More events</h2><div>Anderes Fest</div><div>05.03.2027</div><div>10115 Berlin</div></body></html>")


SEITEN = {
    "/event/tssc-heilbronn-indoor-cup": _seite("TSSC Heilbronn Indoor Cup", [
        "Saturday, 20 February 2027", "Glück-Auf-Halle, Fahräcker 1", "74177 Bad Friedrichshall, Germany"]),
    "/event/6th-indoor-cup": _seite("6th Indoor Cup", ["30.01.2027 - 31.01.2027", "Halle 1, 44139 Dortmund, Germany"]),
    "/event/vanakkam-europa-2027": _seite("Vanakkam Europa 2027", ["Friday, January 1, 2027, 6:00 PM",
                                                                  "Strobelallee 50, 44139 Dortmund, Deutschland"]),
    "/ch/event/pongal-bern": _seite("Pongal Bern", ["16. Januar 2027, 15:00 Uhr", "Dorfstrasse 2, 3007 Bern"]),
    "/event/ohne-ort": _seite("Ohne Anschrift", ["20.02.2027"]).replace("10115 Berlin", ""),
    "/event/alt": _seite("Altes Fest", ["20.02.2026", "44139 Dortmund"]),
}


@pytest.fixture
def quelle(monkeypatch):
    settings = load_settings()
    source = next(s for s in settings.alle_quellen if s.name == "myThirai · Termine DACH")
    sitemap = "<urlset>" + "".join(f"<url><loc>{URL}{p}</loc></url>" for p in
                                   ["/videos", "/no/event/konzert-oslo", "/movie/tamil/king", *SEITEN]) + "</urlset>"
    geholt = []

    def get(url, **_kw):
        geholt.append(url)
        pfad = url.removeprefix(URL)
        return net.Fetched(url=url, status=200, content_type="text/html", content=(sitemap if pfad == "/sitemap.xml" else SEITEN[pfad]).encode())

    monkeypatch.setattr(sources, "_get", get)
    return settings, source, geholt


def test_termine_aus_sitemap_und_sichtbarem_text(quelle):
    settings, source, geholt = quelle
    items = {i.title: i for i in sources.fetch_jsonld_events(source, settings, now=JETZT)}
    assert not any("/no/" in u or "/movie/" in u for u in geholt)
    assert set(items) == {"TSSC Heilbronn Indoor Cup", "6th Indoor Cup", "Vanakkam Europa 2027", "Pongal Bern"}
    a = items["TSSC Heilbronn Indoor Cup"]
    assert a.facts["event_datum"] == a.facts["event_ende"] == "2027-02-20" and a.ort == "Bad Friedrichshall"
    assert "event_zeit" not in a.facts and a.facts["event_ort"].endswith("Bad Friedrichshall, Deutschland")
    b = items["6th Indoor Cup"]
    assert (b.facts["event_datum"], b.facts["event_ende"]) == ("2027-01-30", "2027-01-31")
    assert items["Vanakkam Europa 2027"].facts["event_zeit"] == "18:00"
    assert items["Pongal Bern"].ort == "Bern" and items["Pongal Bern"].facts["event_ort"].endswith("Schweiz")


def test_gedenkturnier_bleibt_gesperrt(quelle, monkeypatch):
    settings, source, _ = quelle
    monkeypatch.setitem(SEITEN, "/event/alt", _seite("Br.S.P. Thamilselvan Memorial Cup", ["20.02.2027", "41539 Dormagen"]))
    assert not any("Memorial" in i.title for i in sources.fetch_jsonld_events(source, settings, now=JETZT))


def test_nur_mit_schalter(quelle):
    settings, source, _ = quelle
    source.params = {k: v for k, v in source.params.items() if k != "ohne_jsonld"}
    assert sources.fetch_jsonld_events(source, settings, now=JETZT) == []


def test_tamilswiss_schweizer_anschrift_und_gesperrter_veranstalter(monkeypatch):
    settings = load_settings()
    source = next(s for s in settings.alle_quellen if s.name == "TamilSwiss · Termine")
    basis = "https://tamilswiss.com"
    seiten = {
        "/event/2027-ag-6a06": _seite("கெட்டி மேளம் 2027", ["Wedding", "AG", "Saturday, January 30, 2027", "11:00",
                                      "Zentrum Bärenmatte, Turnhalleweg 1, 5034 Suhr, AG, Switzerland", "kettimelam"]),
        "/event/fest-zh-4586": _seite("Puthandum Puthunimirvum 2027", [
            "Saturday, January 9, 2027", "15:00", "Stadthalle Dietikon, Fondlistrasse 15, 8953 Dietikon, ZH, Switzerland",
            "சுவிஸ் தமிழர் ஒருங்கிணைப்புக் குழு"])}
    sitemap = "".join(f"<loc>{basis}{p}</loc>" for p in ["/directory/5", *seiten])

    def get(url, **_kw):
        pfad = url.removeprefix(basis)
        return net.Fetched(url=url, status=200, content_type="text/html",
                           content=(sitemap if pfad == "/sitemap.xml" else seiten[pfad]).encode())

    monkeypatch.setattr(sources, "_get", get)
    items = sources.fetch_jsonld_events(source, settings, now=JETZT)
    assert [i.title for i in items] == ["கெட்டி மேளம் 2027"]
    assert items[0].ort == "Suhr" and items[0].facts["event_datum"] == "2027-01-30" and items[0].facts["event_zeit"] == "11:00"
