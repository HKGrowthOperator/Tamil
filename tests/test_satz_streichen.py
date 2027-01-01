"""Nicht belegte Nebensätze streichen, auch wenn im HTML Auszeichnung oder „&amp;“ steht."""
import pytest

from news_radar.agents import pruefer
from news_radar.agents.factcheck import SatzUrteil

REST = "Der Verein lädt am Samstag nach Hamm ein. " * 6


@pytest.mark.parametrize("satz, html", [
    ("Müller & Söhne spendeten das Essen für alle.", "Müller &amp; Söhne spendeten das Essen für alle."),
    ("Die Sängerin Kumar tritt danach noch auf.", "Die Sängerin <strong>Kumar</strong> tritt danach noch auf."),
    ("Karten gibt es beim Verein an der Kasse.", 'Karten gibt es <a href="https://v.de">beim Verein</a> an der Kasse.'),
    ("Ganz fetter Satz ohne jeden Beleg hier.", "<strong>Ganz fetter Satz ohne jeden Beleg hier.</strong>"),
])
def test_satz_mit_auszeichnung_wird_gestrichen(satz, html):
    felder = {"titel": "T", "teaser": "", "inhalt_html": f"<p>{REST}{html} Ende gut.</p>"}
    [s] = [s for s in pruefer.saetze_des_entwurfs(felder) if "".join(satz.split()) == "".join(s.split())]
    u = SatzUrteil(nr=1, satz=s, urteil="ungedeckt", claim_ids=[], fundstelle="", kern=False)
    neu, gestrichen, probleme = pruefer.pruefung_anwenden(felder, [u])
    assert gestrichen and not probleme and neu["inhalt_html"] == f"<p>{REST}Ende gut.</p>"


@pytest.mark.parametrize("html, satz", [
    ("<p>Das ist <strong>ein Satz. Noch einer</strong> dazu.</p>", "Das ist ein Satz."),  # Auszeichnung ginge nicht auf
    ("<p>Das ist ein</p><p>Satz.</p>", "Das ist ein Satz."),  # nie über Absätze
    ("<p>Oder das ist ein Satzbau.</p>", "das ist ein Satz"),  # nur ganze Wörter
])
def test_sonst_bleibt_alles_stehen(html, satz):
    assert pruefer.satz_streichen(html, satz) is None
