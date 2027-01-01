"""Suche nach Tamilen im DACH-Raum: Lokalpresse aus kleinen Orten, Romandie, Tessin (01.01.2027)."""

from datetime import datetime, timezone

import pytest

from news_radar.config import load_settings
from news_radar.filtering import select
from news_radar.sources import NewsItem


@pytest.fixture
def settings():
    return load_settings()


def _kommt_durch(titel: str, settings) -> bool:
    meldung = NewsItem(title=titel, url=f"https://beispiel.test/{abs(hash(titel))}", summary="", language="de", kind="news",
                       source="Google News DACH · Lokalblatt", published=datetime.now(timezone.utc))
    return bool(select([meldung], settings, set(), []))


@pytest.mark.parametrize("titel", [
    "15 Jahre tamilische Schule in Konz: Jubiläums-Bildband für Bürgermeister Weber",
    "Tamilischer Kultur- und Sportverein stellt sich vor",
    "So hält „Thamilalayam Bremervörde“ Wissen um Kultur und Heimat wach",
    "Tamilinnen gründen Frauenverein in Burgdorf",
    "Neuer Hindutempel öffnet in Trossingen",
    "Sri-lankisches Restaurant eröffnet in Detmold",
    "Tamile nach Sri Lanka abgeschoben",
    "La solitude des épouses tamoules",
    "La communauté tamoule fête Pongal à Renens",
    "La comunità tamil in festa a Giubiasco",
])
def test_meldung_aus_dach_kommt_durch(titel, settings):
    assert _kommt_durch(titel, settings)


@pytest.mark.parametrize("titel", [
    "Tamil Nadu: Zugunglück mit vielen Toten",
    "Sri-lankische Regierung erhöht die Steuern",
    "Un Tamoul arrêté à Paris",
    "Tamil Nadu, strage in fabbrica",
])
def test_meldung_aus_dem_ausland_faellt_heraus(titel, settings):
    assert not _kommt_durch(titel, settings)
