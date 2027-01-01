"""Die Fundstelle muss im Dokument stehen – gleich, welchen Strich oder welches Leerzeichen die Seite benutzt."""

import pytest

from news_radar.agents.factcheck import fundstelle_belegt
from news_radar.workflow.models import Claim, SourceDocument


def _belegt(stelle: str, text: str) -> bool:
    return fundstelle_belegt(Claim(id="C1", aussage="x", art="wo", kern=True, quellen=["Q1"], fundstelle=stelle, sicherheit=0.9),
                             SourceDocument(doc_key="Q1", quelle="V", url="https://v.example", titel="Fest", text=text, art="volltext"))


@pytest.mark.parametrize("stelle,text", [
    ("Samstag, 18:30 - 22:00 Uhr", "Samstag,\u00a018:30 – 22:00 Uhr"),
    ("Kulturverein Hamm lädt ein", "Der Kultur\u00adverein Hamm lädt ein."),
    ("ஹம் நகரில் பொங்கல் விழா", "ஹம்\u200c நகரில் பொங்கல் விழா நடைபெறும்"),
    ("für die Kinder gibt es Kolam", "fu\u0308r die Kinder gibt es Kolam"),
    ("Ort: Hamm", "Beginn: 18:30 Uhr\nOrt: Hamm\nEintritt frei"),
])
def test_gleiche_stelle_andere_zeichen(stelle, text):
    assert _belegt(stelle, text)


@pytest.mark.parametrize("stelle,text", [
    ("Ort: Hamm", "Der Ort: Hamm-Uentrop ist bekannt"), ("Hamm", "Hamm\nEssen"), ("Ort: Essen", "Ort: Hamm"),
    ("Samstag, 18:30 - 23:00 Uhr", "Samstag, 18:30 – 22:00 Uhr"), ("", "x"),
])
def test_erfunden_bleibt_erfunden(stelle, text):
    assert not _belegt(stelle, text)
