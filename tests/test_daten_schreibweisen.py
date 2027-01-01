"""Datums- und Zeitangaben, wie sie auf Vereins-, Tempel- und Kinoseiten wirklich stehen."""

from datetime import date, datetime
from types import SimpleNamespace

import pytest

from news_radar import termine
from news_radar.dates import TZ, alle_daten, letzter_tag, parse_de_termin

JETZT = datetime(2027, 1, 1, 15, tzinfo=TZ)


@pytest.mark.parametrize("text,erwartet,zeit", [
    ("Sonntag, 17. Januar 2027, ab 11 Uhr", "2027-01-17T11:00", True),
    ("16.01.2027 um 18 Uhr", "2027-01-16T18:00", True),
    ("16. Januar 18h30", "2027-01-16T18:30", True),
    ("Samedi 16 janvier 2027 à 18h", "2027-01-16T18:00", True),
    ("16 gennaio 2027", "2027-01-16T00:00", False),
    ("Samstag, 16. Jänner 2027, 18 Uhr", "2027-01-16T18:00", True),
    ("15/01/2027 18:00", "2027-01-15T18:00", True),
    ("16.01.2027 um 7 Uhr abends", "2027-01-16T19:00", True),
    # Mehrtägig: der Beginn ist der erste Tag
    ("16./17. Januar 2027", "2027-01-16T00:00", False),
    ("16.–18. April 2027, 19 Uhr", "2027-04-16T19:00", True),
    ("16. bis 18. April", "2027-04-16T00:00", False),
    ("16.-18.04.2027", "2027-04-16T00:00", False),
    ("31.12.2026 – 02.01.2027", "2026-12-31T00:00", False),
    # Einlass ist nicht der Beginn
    ("16.01.2027 Einlass 17:00 Uhr, Beginn 18:30 Uhr", "2027-01-16T18:30", True),
    ("16.01.2027, Einlass: 17 Uhr | Beginn: 18 Uhr", "2027-01-16T18:00", True),
    ("16.01.2027, 18:30 Uhr (Einlass 17:00 Uhr)", "2027-01-16T18:30", True),
    # „Morgen“ als Tageszeit oder Gruß ist kein Datum, ein genanntes Datum geht immer vor
    ("Guten Morgen! Am 20.02.2027", "2027-02-20T00:00", False),
    ("Morgens um 9 Uhr am 20.02.2027", "2027-02-20T00:00", False),
    ("morgen um 19 Uhr", "2027-01-02T19:00", True),
    ("übermorgen, 10:30 Uhr", "2027-01-03T10:30", True),
    # Zeit mit Versatz wird Ortszeit
    ("2027-01-16T18:00:00Z", "2027-01-16T19:00", True),
    ("2027-07-16T18:00:00+00:00", "2027-07-16T20:00", True),
    ("2027-07-16T18:00:00+02:00", "2027-07-16T18:00", True),
    ("2027-07-16T18:00", "2027-07-16T18:00", True),
])
def test_schreibweisen(text, erwartet, zeit):
    wert, hat_zeit = parse_de_termin(text, JETZT)
    assert wert is not None and (wert.strftime("%Y-%m-%dT%H:%M"), hat_zeit) == (erwartet, zeit)


@pytest.mark.parametrize("text", ["Mai 2027", "Guten Morgen zusammen", "Das Programm erscheint am Morgen",
                                  "24/7/365", "https://x.de/2027/01/16/1234", "2 Augen", "5 Marokkaner", "3 Maier"])
def test_kein_datum(text):
    assert parse_de_termin(text, JETZT) == (None, False)
    assert alle_daten(text, JETZT) == []


def test_alle_daten_nennt_bei_spannen_beide_tage_und_keine_uhrzeit():
    assert alle_daten("16./17. Januar 2027", JETZT) == [date(2027, 1, 16), date(2027, 1, 17)]
    assert alle_daten("16.-18.04.2027", JETZT) == [date(2027, 4, 16), date(2027, 4, 18)]
    assert alle_daten("16. Januar 18h30", JETZT) == [date(2027, 1, 16)]


@pytest.mark.parametrize("text", ["am 16./17. Januar 2027", "Samstag, 16. Jänner", "January 16, 2027", "16/01/2027",
                                  "16 janvier 2027"])
def test_beleg_fuer_ein_datum_in_anderer_schreibweise(text):
    docs = [SimpleNamespace(text=text, titel="")]
    assert termine.datum_belegt("2027-01-16", docs)
    assert not termine.datum_belegt("2027-01-19", docs)


@pytest.mark.parametrize("text,ende", [
    ("16.–18. April 2027, 19 Uhr", date(2027, 4, 18)), ("16./17. Januar", date(2027, 1, 17)),
    ("30. April bis 2. Mai 2027", date(2027, 5, 2)), ("31.12.2026 – 02.01.2027", date(2027, 1, 2)),
    ("Fr 16.04.2027 - So 18.04.2027", date(2027, 4, 18)),
    ("16.04.2027, 19:00 - 22:00 Uhr", None), ("16. April 2027", None), ("", None),
    ("1. Januar bis 31. Dezember 2027", None),
])
def test_letzter_tag_einer_spanne(text, ende):
    assert letzter_tag(text, JETZT) == ende


def test_laufendes_tempelfest_ist_nicht_vorbei(tmp_path):
    from news_radar.config import load_settings
    from news_radar.pipeline import stale_event_date
    from news_radar.sources import NewsItem

    item = NewsItem(title="Tempelfest", url="https://t.example/1", summary="", source="T", published=JETZT, language="de",
                    kind="event", facts={"event_datum": "2026-12-22", "event_ende": "2027-01-03"})
    assert stale_event_date(item, "", load_settings(), now=JETZT) == ""
    item.facts["event_ende"] = ""
    assert stale_event_date(item, "", load_settings(), now=JETZT) == "2026-12-22"


@pytest.mark.parametrize("quelle,zahl", [("16 janvier", "1"), ("16. Jänner", "1"), ("16 maggio", "5"),
                                          ("தை 16 ஜனவரி", "1"), ("um 7 Uhr abends", "19"), ("7 pm", "19"),
                                          ("November 21", "11"), ("zehn Jahre", "10"), ("for twenty years", "20"),
                                          ("165 min", "2"), ("165 min", "45")])
def test_zahl_der_deutschen_aussage_gilt_als_belegt(quelle, zahl):
    from news_radar.agents.factcheck import monate_und_pm

    assert zahl in monate_und_pm(quelle)


@pytest.mark.parametrize("text, tag", [
    ("Halle 4 – 17. Januar 2027", 17), ("Saal 2 - 16.01.2027", 16), ("Fest vom 15. – 17. Januar 2027", 15)])
def test_hallennummer_ist_kein_erster_tag(text, tag):
    assert min(alle_daten(text, JETZT)) == date(2027, 1, tag)


def _zahl_gedeckt(aussage: str, quelle: str) -> tuple[bool, bool]:
    """(Faktencheck, Lektorat): trägt die Quelle jede Zahl der deutschen Aussage?"""
    from news_radar.agents.copydesk import _zahlen
    from news_radar.agents.factcheck import zahlen_belegt
    from news_radar.workflow.models import SourceDocument

    doc = SourceDocument(doc_key="Q1", url="https://q.example", publisher="Q", text=quelle)
    return (zahlen_belegt(SimpleNamespace(aussage=aussage), [doc]), set(_zahlen(aussage)) <= set(_zahlen(quelle, quelle=True)))


@pytest.mark.parametrize("aussage,quelle", [
    ("4.500 Menschen", "4500 Menschen"), ("4500 Menschen", "4.500 Menschen"), ("4500 Menschen", "4'500 Menschen"),
    ("4.500 Menschen", "4’500 Menschen"), ("10.000 Gäste", "10 000 personnes"), ("10.000 Gäste", "10\u202f000 personnes"),
    ("10.000 Gäste", "ten thousand guests"), ("35.000 Tamilen", "35 Tausend Tamilen"), ("5.000 Gäste", "fünftausend Gäste"),
    ("100.000 Gäste", "1 lakh guests"), ("100.000 Gäste", "1,00,000 guests"), ("1,2 Millionen", "1.200.000 Menschen"),
    ("3.000 Gäste", "3000-4000 Gäste"), ("vor 14 Jahren", "fourteen years ago"), ("24 Kinder", "vierundzwanzig Kinder"),
    ("42 Jahre", "forty-two years"), ("60.000 Tamilen", "60,000 Tamils")])
def test_gleiche_zahl_in_anderer_schreibweise(aussage, quelle):
    assert _zahl_gedeckt(aussage, quelle) == (True, True)


@pytest.mark.parametrize("aussage,quelle", [
    ("4.500 Menschen", "4 Redner und 500 Menschen"), ("4.500 Menschen", "45.000 Menschen"), ("35.000 Gäste", "35 Gäste"),
    ("10.000 Gäste", "zehn Gäste"), ("5.000 Gäste", "am 5. Mai kamen 300 Gäste"), ("14 Kinder", "vier Kinder"),
    ("1.200 Gäste", "Saal 1, 200 Gäste")])
def test_andere_zahl_bleibt_unbelegt(aussage, quelle):
    assert _zahl_gedeckt(aussage, quelle) == (False, False)


@pytest.mark.parametrize("text, beginn, ende", [
    ("16th January 2027 6:30pm", "2027-01-16T18:30", None), ("16th of January 2028", "2028-01-16T00:00", None),
    ("January 16th, 2028", "2028-01-16T00:00", None), ("2nd May 2027, 5 pm", "2027-05-02T17:00", None),
    ("May 2, 2027", "2027-05-02T00:00", None), ("1er mai 2027", "2027-05-01T00:00", None),
    # Jahr nur am Ende der Spanne: gilt auch für den Anfang
    ("16.01. - 17.01.2027", "2027-01-16T00:00", "2027-01-17"), ("Fr 16.04. - So 18.04.2027", "2027-04-16T00:00", "2027-04-18"),
    ("30.12. – 02.01.2028", "2027-12-30T00:00", "2028-01-02"), ("30. April bis 2. Mai 2028", "2028-04-30T00:00", "2028-05-02"),
    ("January 16 - 18, 2028", "2028-01-16T00:00", "2028-01-18"), ("January 30 - February 2, 2028", "2028-01-30T00:00", "2028-02-02"),
    # Anfang Januar: der Bericht vom Vortag meint das alte Jahr
    ("Das Fest am 30. Dezember war gut besucht", "2026-12-30T00:00", None), ("am 20. Februar", "2027-02-20T00:00", None)])
def test_ordnungszahl_spanne_und_jahreswechsel(text, beginn, ende):
    from news_radar.dates import TZ, parse_de_datetime

    jetzt = datetime(2027, 1, 1, 17, tzinfo=TZ)
    assert parse_de_datetime(text, jetzt).isoformat()[:16] == beginn
    letzter = letzter_tag(text, jetzt)
    assert (letzter.isoformat() if letzter else None) == ende


def test_englisches_may_nur_als_monat():
    from news_radar.dates import parse_de_datetime

    assert parse_de_datetime("up to 20 may attend", JETZT) is None and parse_de_datetime("You may 10 times", JETZT) is None
