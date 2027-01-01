"""Was ein Mensch sofort als Thema erkennt, darf der Filter nicht still weglegen (Probe vom 01.01.2027)."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import filtering
from news_radar.config import load_settings
from news_radar.sources import NewsItem


def _auswahl(titel: str):
    now = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    item = NewsItem(title=titel, url="https://verlag.de/a", summary="", source="Google News DACH",
                    published=now - timedelta(hours=1))
    return filtering.select([item], load_settings(), set(), [], now)


@pytest.mark.parametrize("titel", [
    "Hindu-Tempel: Ein Stück Indien in Erlangen", "Sid Sriram kommt nach Düsseldorf",
    "Yuvan Shankar Raja live in Oberhausen", "Dhanush-Film startet in München",
    "Secondos aus Sri Lanka: Die zweite Generation ist oben angekommen",
    "Asylstatistik November 2026: Gesuche aus Sri Lanka steigen", "Ganesha-Prozession durch Berlin-Britz",
    "LTTE-Prozess in Bellinzona: Freisprüche für Finanzsammler",
    "Neue Studie zeigt die erfolgreiche Integration der Bevölkerung sri-lankischer Herkunft auf",
])
def test_bleibt(titel):
    assert _auswahl(titel)


@pytest.mark.parametrize("titel", [
    "Sid Sriram performs in Los Angeles", "Dhanush starts shooting next film in Mumbai",
    "Tee aus Sri Lanka: Das sind die besten Sorten", "Hindu-Nationalisten in Indien greifen Kirche an", "LTTE-era mines cleared in Sri Lanka",
])
def test_ausland_bleibt_draussen(titel):
    assert not _auswahl(titel)
