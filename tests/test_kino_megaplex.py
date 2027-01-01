"""Hollywood Megaplex: tamilische Filme in Österreich, erkannt an „(Tamil)“ im Titel (Angaben der Seite vom 01.01.2027)."""
import re
from datetime import date, datetime

import pytest

from news_radar import kino_providers as kp
from news_radar import sources
from news_radar.config import load_settings

JETZT = datetime(2027, 1, 7, 10, tzinfo=kp.TZ)


class _Seite:
    def __init__(self, text):
        self.text = f"<html><head><title>Kinoprogramm 01.01.2027</title></head><body>{text}</body></html>"


def _film(haus, slug, titel, zusatz=""):
    return (f'<div class="f"><a href="/film/{haus}/{slug}"><img src="x.jpg"></a>'
            f'<h3><a href="/film/{haus}/{slug}">{titel}</a></h3><p>{zusatz}</p></div>')


def _netz(laeuft_am, highlight=""):
    def holen(url, **kw):
        if m := re.search(r"/filmvorschau/(\w+)$", url):
            haus = m.group(1)
            filme = _film(haus, "golmaal-5", "Golmaal 5 (Hindi)", "ab Fr, 08.01.2027")
            if haus == "gasometer":
                filme += _film(haus, "irandu-vaanam", "Irandu Vaanam (Tamil)", "ab Fr, 08.01.2027")
            return _Seite(f"<div>{filme}</div>")
        haus, tag = re.search(r"/kinoprogramm/(\w+)/([\d-]+)$", url).groups()
        d = date.fromisoformat(tag)
        oben = f"<section><h2>Highlights</h2>{highlight}</section>"
        filme = _film(haus, "irandu-vaanam", "Irandu Vaanam (Tamil)") if haus == "gasometer" and d in laeuft_am else ""
        return _Seite(f"{oben}<section><h1>Dein Kinoprogramm <span>{haus}</span> <span>Fr, {d:%d.%m.%Y}</span></h1>"
                      f"{filme}{_film(haus, 'king', 'King (Hindi)')}</section>")
    return holen


def _quelle():
    q = next(q for q in load_settings().sources if q.name == "Hollywood Megaplex AT")
    q.params = {**q.params, "pause": 0}
    return q


def test_vorschau_dann_tage_aus_dem_programm(monkeypatch):
    monkeypatch.setattr(sources, "_get", _netz(set()))
    items = kp.aggregate_shows(kp.fetch_megaplex(_quelle(), load_settings(), now=JETZT), JETZT, quelle="Hollywood Megaplex AT")
    assert [(i.facts["film"], i.facts["kinos"]) for i in items][0] == ("Irandu Vaanam", [{
        "kino": "Hollywood Megaplex Gasometer", "stadt": "Wien", "land": "AT", "termine": [], "von": "2027-01-08",
        "url": "https://www.megaplex.at/film/gasometer/irandu-vaanam", "quelle": "Hollywood Megaplex AT"}])
    assert len({i.facts["film"] for i in items}) == 1  # Hindi und Urdu bleiben draußen
    monkeypatch.setattr(sources, "_get", _netz({date(2027, 1, 8), date(2027, 1, 10)}))
    kino = kp.aggregate_shows(kp.fetch_megaplex(_quelle(), load_settings(), now=JETZT), JETZT)[0].facts["kinos"][0]
    assert (kino["von"], kino["bis"]) == ("2027-01-08", "2027-01-10")


def test_highlight_zaehlt_nicht_als_vorstellung(monkeypatch):
    oben = _film("gasometer", "jailer-2", "Jailer 2 (Tamil)")
    monkeypatch.setattr(sources, "_get", _netz(set(), highlight=oben))
    assert {s.film for s in kp.fetch_megaplex(_quelle(), load_settings(), now=JETZT)} == {"Irandu Vaanam"}


def test_umgebaute_seite_ist_ein_fehler_kein_leeres_programm(monkeypatch):
    netz = _netz(set())
    monkeypatch.setattr(sources, "_get", lambda url, **kw: netz(url) if "vorschau" in url else _Seite("<p>neu</p>"))
    with pytest.raises(kp.Teilausfall) as teil:
        kp.fetch_megaplex(_quelle(), load_settings(), now=JETZT)
    assert {s.film for s in teil.value.shows} == {"Irandu Vaanam"}
