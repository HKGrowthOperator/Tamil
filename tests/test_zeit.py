"""Relative Zeitangaben der Quelle werden zu Daten, und das Gate erkennt genau diese an."""

import pytest

from news_radar.agents import factcheck, research, zeit
from news_radar.workflow.models import Claim, SourceDocument

ERSCHIENEN = "2026-12-31T08:00+00:00"  # ein Donnerstag


def _z(text, sprache="de", am=ERSCHIENEN):
    return zeit.zeitangaben("", text, am, sprache)


@pytest.mark.parametrize("text,sprache,wort,datum", [
    ("Der Tempel wurde gestern eröffnet.", "de", "gestern", "30. Dezember 2026"),
    ("Das Fest beginnt morgen um zehn.", "de", "morgen", "1. Januar 2027"),
    ("The festival opened yesterday.", "en", "yesterday", "30. Dezember 2026"),
    ("Le temple a ouvert hier.", "fr", "hier", "30. Dezember 2026"),
    ("கோவில் நேற்று திறக்கப்பட்டது", "ta", "நேற்று", "30. Dezember 2026")])
def test_tage(text, sprache, wort, datum):
    assert _z(text, sprache) == {wort: datum}


def test_wochentag_nennt_beide_und_kennt_den_erscheinungstag():
    assert _z("Am Samstag feierten Tamilen.") == {"samstag": "26. Dezember 2026 (davor) oder 2. Januar 2027 (danach)"}
    assert _z("Wie die Polizei am Donnerstag mitteilte")["donnerstag"].startswith("31. Dezember 2026 (Erscheinungstag)")


@pytest.mark.parametrize("text", [
    "Am Samstag, 2. Januar, ist Fest.", "Samstag, den 2.1., ab 18 Uhr", "On Saturday, January 2, 2027", "samedi 2 janvier",
    "Am Morgen kamen viele.", "Morgens früh", "Sie lebt hier in Hamm.", "Die Samstagsschule in Köln"])
def test_nichts_zu_rechnen(text):
    sprache = "en" if text.startswith("On") else "fr" if text.startswith("samedi") else "de"
    assert _z(text, sprache) == {}


def test_ohne_erscheinungsdatum_keine_rechnung():
    assert _z("gestern", am="") == {} and _z("gestern", am="unbekannt") == {}


def test_spaetabends_zaehlt_die_deutsche_zeit():
    assert _z("heute", am="2026-12-31T23:30+00:00") == {"heute": "1. Januar 2027"}


def test_gate_kennt_das_umgerechnete_datum_aber_kein_anderes():
    doc = SourceDocument(story_id=1, doc_key="Q1", art="volltext", primaer=True, titel="Tempel eröffnet", language="de",
                         text="Der Tempel in Hamm wurde gestern nach zehn Jahren Bauzeit eröffnet.", published_at=ERSCHIENEN)
    assert research.dokumente_fuer_prompt([doc])[0]["zeitangaben"] == {"gestern": "30. Dezember 2026"}

    def claim(tag):
        return Claim(id="C1", aussage=f"Der Tempel in Hamm wurde am {tag}. Dezember 2026 eröffnet.", quellen=["Q1"],
                     fundstelle="wurde gestern nach zehn Jahren", art="wann", kern=True, sicherheit=0.9)

    assert factcheck.support(claim(30), {"Q1": doc}, set()) == "bestaetigt"
    assert factcheck.support(claim(29), {"Q1": doc}, set()) == "unbestaetigt"
