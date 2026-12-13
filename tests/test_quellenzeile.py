"""Quellenzeile ohne Doppelte (Befund 6c): „Eventfrog CH, Eventfrog CH“ mit verschiedenen Zielen. Gleiche Adressen nur
einmal, gleiche Namen unterscheidbar – im Scan-Weg wie im Agent-Modus (agent_v2 → orchestrator.entwurf_anlegen)."""

from news_radar import render
from news_radar.workflow import orchestrator
from news_radar.workflow.models import SourceDocument

A = "https://eventfrog.ch/de/p/feste/pongal-fest-zuerich-123.html"
B = "https://eventfrog.ch/de/p/konzerte/tamil-konzert-bern-456.html"


def _row(**extra):
    return {"inhalt_html": "<p>Text</p>", "quelle_name": "Eventfrog CH", "quelle_url": A, **extra}


def test_gleicher_name_verschiedene_ziele_mit_titel():
    html = render.render_content(_row(weitere_quellen=[{"name": "Eventfrog CH", "url": B, "titel": "Tamil-Konzert in Bern"}]))
    zeile = html.split('<p class="quelle">')[1]
    assert ">Eventfrog CH</a>" in zeile and ">Eventfrog CH: Tamil-Konzert in Bern</a>" in zeile
    assert zeile.count("Eventfrog CH, Eventfrog CH") == 0


def test_gleicher_name_ohne_titel_gezaehlt_und_gleiche_adresse_einmal():
    links = render.quellen_links(_row(weitere_quellen=[
        {"name": "Eventfrog CH", "url": A + "#tickets"}, {"name": "Eventfrog CH", "url": "https://www.eventfrog.ch/de/p/konzerte/tamil-konzert-bern-456.html/"},
        {"name": "Eventfrog CH", "url": B}, {"name": "SRF", "url": "https://www.srf.ch/x"}]))
    assert [n for _, n in links] == ["Eventfrog CH", "Eventfrog CH (2)", "SRF"]


def test_langer_titel_an_wortgrenze_gekuerzt():
    titel = "Großes Pongal-Fest der tamilischen Gemeinde mit Tanz, Musik und Essen im Gemeinschaftszentrum Zürich-Oerlikon"
    (_, erster), (_, zweiter) = render.quellen_links(_row(weitere_quellen=[{"name": "Eventfrog CH", "url": B, "titel": titel}]))
    assert erster == "Eventfrog CH" and zweiter.startswith("Eventfrog CH: Großes Pongal-Fest") and zweiter.endswith(" …")
    assert len(zweiter) < 80


def test_agent_modus_weitere_quellen_mit_titel_ohne_doppelte_adresse():
    docs = [SourceDocument(doc_key="Q1", url=A, publisher="Eventfrog CH", titel="Pongal-Fest Zürich", primaer=True),
            SourceDocument(doc_key="Q2", url=A + "/", publisher="Eventfrog CH", titel="Pongal-Fest Zürich"),
            SourceDocument(doc_key="Q3", url=B, publisher="Eventfrog CH", titel="Tamil-Konzert in Bern"),
            SourceDocument(doc_key="Q4", url="https://x.ch/#daten", publisher="Daten")]
    weitere = orchestrator.weitere_quellen(docs)
    assert weitere == [{"name": "Eventfrog CH", "url": B, "titel": "Tamil-Konzert in Bern"}]
    zeile = render.render_content(_row(weitere_quellen=weitere)).split('<p class="quelle">')[1]
    assert "Eventfrog CH: Tamil-Konzert in Bern" in zeile
