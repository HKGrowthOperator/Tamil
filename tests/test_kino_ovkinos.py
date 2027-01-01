"""ovkinos.de: tamilische Vorstellungen in ganz Deutschland (Aufbau und Angaben der Seite vom 01.01.2027)."""
from datetime import datetime

import pytest

from news_radar import kino_providers as kp
from news_radar import sources
from news_radar.config import load_settings

JETZT = datetime(2027, 1, 1, 12, tzinfo=kp.TZ)
NAME = "OV Kinos · Tamil (DE)"


def _zeit(text, ziel="https://www.cinemaxx.de/buchen/1"):
    from urllib.parse import quote
    return f'<a href="/api/go?url={quote(ziel, safe="")}&cinema=x&movieId=3">{text}</a>'


def _kino(name, stadt, *zeiten):
    return f'<div><a href="/kino/{name.lower().replace(" ", "-")}">{name}</a> <span>{stadt}</span><div>{"".join(zeiten)}</div></div>'


SEITE = ('<html><head><title>Tamil movies in Germany</title></head><body><h1>Tamil films</h1>'
         '<a href="/berlin/film/irandu-vaanam-9"><img src="p.jpg"></a>'
         '<h3><a href="/berlin/film/irandu-vaanam-9">Irandu Vaanam</a></h3><p>27 screenings</p>'
         + _kino("Babylon Mitte", "Berlin", _zeit("Fri 1 Jan, 19:00 OmeU", "https://babylonberlin.eu/film/1"))
         + _kino("CinemaxX München", "Munich", _zeit("Sat 2 Jan, 09:40 OmeU"), _zeit("Sun 3 Jan, 20:15 OmeU"))
         + _kino("CinemaxX Hannover", "Hanover", _zeit("Sat 2 Jan, 17:00 OmeU"), _zeit("Mon 4 Jan, 17:00 · Audio unconfirmed"))
         + "</body></html>")


class _Seite:
    def __init__(self, text):
        self.text = text


def _quelle():
    return next(q for q in load_settings().sources if q.name == NAME)


def _holen(monkeypatch, text=SEITE):
    geladen = []
    monkeypatch.setattr(sources, "_get", lambda url, **kw: geladen.append(url) or _Seite(text))
    shows = kp.fetch_ovkinos(_quelle(), load_settings(), now=JETZT)
    assert geladen == ["https://ovkinos.de/sprache/ta"]  # nie /api/
    return shows


def test_kinos_staedte_und_uhrzeiten(monkeypatch):
    shows = _holen(monkeypatch)
    assert [(s.film, s.kino, s.stadt, s.start.strftime("%d.%m.%Y %H:%M"), s.url) for s in shows] == [
        ("Irandu Vaanam", "Babylon Mitte", "Berlin", "01.01.2027 19:00", "https://babylonberlin.eu/"),
        ("Irandu Vaanam", "CinemaxX München", "München", "02.01.2027 09:40", "https://www.cinemaxx.de/"),
        ("Irandu Vaanam", "CinemaxX München", "München", "03.01.2027 20:15", "https://www.cinemaxx.de/"),
        ("Irandu Vaanam", "CinemaxX Hannover", "Hannover", "02.01.2027 17:00", "https://www.cinemaxx.de/")]


def test_fremde_oder_umgebaute_seite_ist_ein_fehler(monkeypatch):
    for text in ("<html><title>Just a moment</title><body></body></html>", SEITE.replace(":", ".")):
        with pytest.raises(ValueError):
            _holen(monkeypatch, text)
    assert _holen(monkeypatch, "<html><title>Tamil movies</title><body><a href='/kino/x'>X</a></body></html>") == []


def _item(quelle, *haeuser, stunde=20):
    shows = [kp.Show("Irandu Vaanam", n, s, "DE", start=datetime(2027, 1, 2, stunde, tzinfo=kp.TZ)) for n, s in haeuser]
    return kp.aggregate_shows(shows, JETZT, quelle=quelle)[0]


@pytest.mark.parametrize("direkt, sammel, einmal", [
    (("Babylon", "Berlin"), ("Babylon Mitte", "Berlin"), True),
    (("CinemaxX Berlin", "Berlin"), ("CinemaxX Potsdamer Platz", "Berlin"), True),
    (("CineStar Mainz", "Mainz"), ("Kino Mainz", "Mainz"), False),
    (("CinemaxX Wandsbek", "Hamburg"), ("CinemaxX Hamburg-Dammtor", "Hamburg"), False),
    (("CinemaxX", "Bremen"), ("CinemaxX", "Essen"), False),
])
def test_dasselbe_haus_zaehlt_einmal_und_das_kino_selbst_geht_vor(direkt, sammel, einmal):
    for umgekehrt in (False, True):
        items = [_item("Kinoheld", direkt, stunde=18), _item(NAME, sammel)]
        kinos = kp.merge_kino_items(items[::-1] if umgekehrt else items)[0].facts["kinos"]
        assert len(kinos) == (1 if einmal else 2)
        if einmal:
            assert kinos[0]["quelle"] == "Kinoheld"


def test_zwei_haeuser_derselben_quelle_bleiben(monkeypatch):
    kinos = kp.merge_kino_items([_item(NAME, ("CineStar", "Berlin"), ("CineStar Treptow", "Berlin"))])[0].facts["kinos"]
    assert len(kinos) == 2


def test_wechselnde_laeufe_aendern_die_liste_nicht():
    """Die Quellen laufen verschieden oft: Der Fingerabdruck darf dabei nicht hin und her springen."""
    direkt, sammel = _item("Kinoheld", ("Babylon", "Berlin")), _item(NAME, ("Babylon Mitte", "Berlin"), ("CinemaxX", "Essen"))
    stand = kp.merge_kino_items([direkt, sammel])[0]
    fakten, abdruck = stand.facts, stand.fingerprint
    for quelle, haeuser in ((NAME, [("Babylon Mitte", "Berlin"), ("CinemaxX", "Essen")]), ("Kinoheld", [("Babylon", "Berlin")])):
        neu = _item(quelle, *haeuser)
        neu.quellen_gelaufen, neu.quellen_aktiv = {quelle}, {NAME, "Kinoheld"}
        fakten, jetzt = kp.vereinige_fakten(fakten, neu, JETZT)
        assert jetzt == abdruck
