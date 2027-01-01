"""Zwei Häuser melden dasselbe mit eigenen Worten (Fund der Nacht zum 02.01.2027).

Eine Aussage hatte nur eine wörtliche Fundstelle, und jede Quelle zählte nur, wenn genau diese Worte auch in ihr standen.
Zwei Zeitungen schreiben aber nie gleich: „zwei unabhängige Quellen“ war außer bei Agenturtext unerreichbar.
"""

import pytest

from news_radar.agents import factcheck
from news_radar.store import Store
from news_radar.workflow import repo
from news_radar.workflow.models import Claim, Fundstelle, SourceDocument

WA = ("Die Stadt Hamm hat am Dienstag den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt. Platz ist dann für 400 "
      "Menschen. Die Arbeiten beginnen im März.")
WDR = "Grünes Licht für den Hindu-Tempel in Hamm: Der Rat stimmte dem Ausbau zu. Baustart ist im März."


def _doc(key, haus, text, **kw):
    return SourceDocument(doc_key=key, url=f"https://www.{haus}.de/x", publisher=haus.upper(), art="volltext", text=text, **kw)


DOCS = [_doc("Q1", "wa", WA), _doc("Q2", "wdr", WDR)]


def _claim(aussage="Die Stadt Hamm hat den Ausbau des Tempels genehmigt.", stelle="den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt",
           weitere=(("Q2", "Der Rat stimmte dem Ausbau zu"),), quellen=("Q1", "Q2")):
    return Claim(id="C1", aussage=aussage, art="was", kern=True, quellen=list(quellen), fundstelle=stelle, sicherheit=0.9,
                 weitere_fundstellen=[Fundstelle(quelle=q, stelle=s) for q, s in weitere])


def _gate(claim, docs=DOCS):
    return factcheck.gate({"typ": "news", "titel": "Tempel"}, docs, [claim], [])


def test_zwei_haeuser_mit_eigenen_worten_bestaetigen():
    assert _gate(_claim()).ok


@pytest.mark.parametrize("weitere", [
    (),                                                # die zweite Quelle nur behauptet
    (("Q2", "Der Rat lehnte den Ausbau nicht ab"),),   # steht so nicht im Dokument
    (("Q1", "Die Arbeiten beginnen im März"),),        # zweite Stelle aus demselben Haus
    (("Q9", "Der Rat stimmte dem Ausbau zu"),),        # Dokument gibt es nicht
])
def test_ohne_eigene_stelle_zaehlt_die_zweite_quelle_nicht(weitere):
    assert _gate(_claim(weitere=weitere)).claims[0].support == "einzelquelle"


def test_die_zahl_muss_auch_in_der_zweiten_quelle_stehen():
    c = _claim("Der Tempel in Hamm bekommt nach dem Ausbau Platz für 400 Menschen.", "Platz ist dann für 400 Menschen")
    assert _gate(c).claims[0].support == "einzelquelle"


def test_dasselbe_haus_zaehlt_weiter_nur_einmal():
    assert not _gate(_claim(), [DOCS[0], _doc("Q2", "wa", WDR)]).ok


def test_zitat_mit_auslassung_wird_auf_das_laengste_stueck_gekuerzt():
    docs = [_doc("Q1", "wa", WA, primaer=True)]
    c = _gate(_claim(stelle="Die Stadt Hamm hat […] den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt", weitere=(), quellen=("Q1",)), docs).claims[0]
    assert c.support == "bestaetigt" and c.fundstelle == "den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt"
    falsch = _claim(stelle="Die Stadt Köln hat … den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt", weitere=(), quellen=("Q1",))
    assert _gate(falsch, docs).claims[0].support != "bestaetigt"


def test_weitere_fundstellen_bleiben_gespeichert(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    repo.claims_setzen(store, 1, [_claim()])
    assert repo.claims(store, 1)[0].weitere_fundstellen == [Fundstelle(quelle="Q2", stelle="Der Rat stimmte dem Ausbau zu")]
