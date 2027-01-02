"""Kürzere Titel, Teaser ohne Wiederholung, einheitliche Schlagworte: Befunde ans Lektorat, nie eine Sperre."""

from news_radar.agents import copydesk, seo
from news_radar.workflow.models import LektoratHinweis
from test_wochenblick import beitrag, env  # noqa: F401

LANG = "„Ramayana: Rise of a Legend“ in 3D auf Tamil: Sondervorstellung in Aalen am 5. November"
E = {"titel": LANG, "teaser": "Der Film Ramayana läuft am 5. November in Aalen als Sondervorstellung in 3D auf Tamil.",
     "inhalt_html": "<p>In Aalen läuft am 5. November der Film Ramayana auf Tamil als Sondervorstellung.</p>"
                    "<p>Die Musik stammt von zwei Komponisten, der Saal hat 120 Plätze.</p>"}


def _ersetzen(stelle, ersatz):
    return LektoratHinweis(art="stil", stelle=stelle, vorschlag="kürzer", aktion="ersetzen", ersatz=ersatz)


def test_befunde_nennen_langen_titel_und_wiederholung():
    titel, teaser = copydesk.stilbefunde(E)
    assert titel.startswith("Titel zu lang") and teaser.startswith("Teaser wiederholt")
    gut = {**E, "titel": "„Ramayana“ in 3D auf Tamil in Aalen",
           "teaser": "Zwei Komponisten schrieben die Musik, 120 Menschen finden im kleinen Saal Platz."}
    assert copydesk.stilbefunde(gut) == [] and copydesk.stilbefunde({}) == []


def test_titel_darf_zahlen_verlieren_aber_keine_erfinden():
    neu, erledigt, _ = copydesk.einarbeiten(E, [_ersetzen(LANG, "„Ramayana“ auf Tamil: Sondervorstellung in Aalen")])
    assert neu["titel"] == "„Ramayana“ auf Tamil: Sondervorstellung in Aalen" and erledigt
    neu, _, _ = copydesk.einarbeiten(E, [_ersetzen(E["teaser"], "Zwei Komponisten, 120 Plätze: ein Abend für Kinofans.")])
    assert "120" in neu["teaser"]
    neu, erledigt, offen = copydesk.einarbeiten(E, [_ersetzen(LANG, "„Ramayana“ auf Tamil: 300 Karten in Aalen")])
    assert neu["titel"] == LANG and offen and not erledigt
    satz = "Die Musik stammt von zwei Komponisten, der Saal hat 120 Plätze."
    assert not copydesk.einarbeiten(E, [_ersetzen(satz, "Die Musik stammt von zwei Komponisten, der Saal ist klein.")])[1]


def test_schlagworte_nehmen_vorhandene_schreibweise(env):  # noqa: F811
    _, store = env
    did = beitrag(store, "Fest in Hamm", "2027-01-16")
    store.update_draft(did, schlagworte=["Deepavali-Fest", "A. R. Rahman"])
    assert seo.schlagworte(store, ["deepavali fest", "#AR Rahman", "Kino", "Schweiz", "Zürich", "zürich"]) == [
        "Deepavali-Fest", "A. R. Rahman", "Zürich"]
    assert seo.schlagworte(store, ["Kino", "Europa", "Hamm"]) == ["Kino", "Europa", "Hamm"]
    assert seo.schlagworte(store, None) == []
