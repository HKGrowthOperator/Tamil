"""Ein Fehlalarm der festen Textregeln hält einen fertigen Artikel für einen Menschen an."""

import pytest

from news_radar.agents.copydesk import pruefen


def _hinweise(satz: str) -> str:
    html = f'<p>{satz}</p><p class="quelle">Quelle: X</p>'
    return " ".join(pruefen({"titel": "Fest", "inhalt_html": html, "kategorie": "news"}, [], [], "kurz", ["news"]))


@pytest.mark.parametrize("satz", ["Karten gibt es online oder bestellt sie per Mail.", "Der Verein, der wieder besteht, feiert."])
def test_kein_fehlalarm(satz):
    assert "Superlativ" not in _hinweise(satz)


@pytest.mark.parametrize("satz,wort", [("Er ist der beste Tänzer.", "der beste"), ("Ein unglaublicher Abend.", "unglaublich"),
                                        ("Sensationelle Show.", "sensationell"), ("Mehr unter #tamil.", "#")])
def test_tabu_bleibt_tabu(satz, wort):
    assert f"„{wort}“" in _hinweise(satz)
