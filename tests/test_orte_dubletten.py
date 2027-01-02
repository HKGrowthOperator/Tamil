"""Ort als Beiwort oder Stadtteil und Wörter in zwei Sprachen bei der Suche nach Doppelten (echte Titel, 02.01.2027)."""
from datetime import datetime, timezone

import pytest

from news_radar import filtering, sources
from news_radar.agents import dubletten
from news_radar.config import load_settings

S = load_settings()
NOW = datetime(2027, 1, 2, 9, 0, tzinfo=timezone.utc)


def _m(titel, text=""):
    return sources.NewsItem(title=titel, url="https://x.example/" + titel[:9], summary=text, source="X", published=NOW, kind="news")


@pytest.mark.parametrize("text,ort", [
    ("Hindu-Tempel in Neukölln", "Berlin"), ("Mitten in St.Gallen", "St. Gallen"), ("Tempelfest in Uentrop", "Hamm"),
    ("Frauenkollektiv aus Bümpliz", "Bern"), ("Die Gemeinschaft im Zürcher Kreis 5", "Zürich"),
])
def test_stadtteil_und_schreibweise_nennen_die_stadt(text, ort):
    assert filtering.dach_score(_m(text), S.regions)[1] == ort
    assert dubletten.merkmale(text, S).orte == {ort}


def test_zeitungsname_ist_kein_ort():
    assert not dubletten.merkmale("Das berichtet die Berner Zeitung", S).orte


@pytest.mark.parametrize("a,b", [
    ("Leerkündigungen in Zürich: Zahlreiche Mieter müssen raus", "Die tamilische Gemeinschaft im Zürcher Kreis 5 soll von Neubauten bedroht sein"),
    ("Hindu-Tempel in Neukölln", "Hindu temple opens: A slice of India in Berlin"),
    ("Hindu-Tempel eröffnet nach langer Bauzeit", "New Hindu temple opens its doors"),
])
def test_gleiche_geschichte_wird_dem_modell_vorgelegt(a, b):
    _, neue = dubletten.kandidaten(_m(b), [], [(0, dubletten.merkmale(a, S))], S)
    assert neue == [0]


def test_verschiedene_orte_bleiben_getrennt():
    assert dubletten.punkte(dubletten.merkmale("Hindu-Tempel in Neukölln eröffnet", S), dubletten.merkmale("Hindu-Tempel in Uentrop eröffnet", S)) == 0
