"""Werbeplätze auf Beiträgen wie in Festlegung F3 (docs/vertrag/festlegung-werbung.md): „Im Artikel“ nach dem zweiten
Absatz ohne Mindestlänge, „Fuß“ über dem Fuß jeder Seite – auch bei kurzen Artikeln. Die Seite „Werben“ nennt die
Plätze mit dem Wortlaut der Festlegung. (Der Vorschlag N-06, kurze Artikel mit weniger Flächen, ist nicht umgesetzt.)

Gegen ein lokales WordPress (wordpress/dev/setup.sh + serve.sh).
"""

import json
import re

import pytest
import requests
from wp_umgebung import URL


@pytest.fixture
def beitraege(wp_cli, seite_production):
    """Beiträge mit 1, 2 und 6 Absätzen, danach entfernt."""
    ids = {}
    for slug, zahl in (("f3-ein-absatz", 1), ("f3-zwei-absaetze", 2), ("f3-sechs-absaetze", 6)):
        text = "".join(f"<p>Absatz {i} " + "Wort " * 30 + "</p>" for i in range(1, zahl + 1))
        ids[slug] = int(wp_cli("echo (int) wp_insert_post( array( 'post_status' => 'publish', 'post_title' => 'F3-Probe',"
                               f" 'post_name' => '{slug}', 'post_content' => '{text}' ) );").strip())
    yield ids
    for pid in ids.values():
        wp_cli(f"wp_delete_post( {pid}, true );")


def _html(slug: str) -> str:
    return requests.get(f"{URL}/{slug}/", timeout=30).text


def _nach_dem_zweiten_absatz(html: str) -> bool:
    vor = html[: html.index('class="ad ad-inarticle')]
    return "Absatz 2 " in vor and "Absatz 3 " not in vor


@pytest.mark.parametrize("slug", ["f3-zwei-absaetze", "f3-sechs-absaetze"])
def test_im_artikel_nach_dem_zweiten_absatz_ohne_mindestlaenge(wp, beitraege, slug):
    html = _html(slug)
    assert html.count('class="ad ad-inarticle') == 1, slug
    assert _nach_dem_zweiten_absatz(html), slug


def test_ohne_zweiten_absatz_kein_platz_im_text(wp, beitraege):
    assert 'class="ad ad-inarticle' not in _html("f3-ein-absatz")


@pytest.mark.parametrize("slug", ["f3-ein-absatz", "f3-zwei-absaetze", "f3-sechs-absaetze"])
def test_fuss_auf_jeder_seite_auch_bei_kurzen_artikeln(wp, beitraege, slug):
    assert re.search(r'<aside class="ad ad-footer', _html(slug)), slug


def test_werben_nennt_die_plaetze_wie_die_festlegung(wp_cli):
    wo = {k: v["wo"] for k, v in json.loads(wp_cli("echo wp_json_encode( tamil_site_werbung_formate() );")).items()}
    assert wo["inarticle"] == "im Artikel nach dem zweiten Absatz"
    assert wo["footer"] == "über dem Fuß jeder Seite"


@pytest.mark.parametrize("html", [
    "<p>1</p><p>2</p>|<p>3</p>",
    '<div class="wp-block-columns"><div class="wp-block-column"><p>1</p><p>2</p>|</div><div class="wp-block-column"><p>x</p></div></div>#<p>3</p>',
    "<p>1</p><blockquote><p>2</p>|<p>x</p></blockquote>#<p>3</p>",
    '<div class="huelle"><p>1</p><p>2</p>|<p>3</p></div>',
    '<div class="wp-block-group"><p>1</p><p>2</p>|<p>3</p></div>',  # umschließt den ganzen Artikel
])
def test_nie_mitten_in_spalten_oder_zitat(wp_cli, html):
    rein = html.replace("#", "")
    vor = rein.index("|")
    ziel = html.index("#") - 1 if "#" in html else vor
    text = rein.replace("|", "")
    assert wp_cli(f"echo tamil_hinter_kasten( '{text}', {vor} );") == str(ziel)


@pytest.mark.parametrize("html", [
    "<p>eins</p><p>zwei</p>|<p>drei</p>",
    '<div class="video-embed"><button>Video laden</button></p><p class="video-hint">Hinweis</p></div><p>eins</p>',  # nie ins Video
    '<p>eins</p><p> </p><p><img src="x.jpg" alt=""></p>|<p>drei</p>',
    "<p><strong>Pluspunkte:</strong></p><p>+ Musik</p><p>+ Bilder</p><p><strong>Minuspunkte:</strong></p><p>– zu lang</p>|<p>Der Film erzählt.</p><p>x</p>",
    "<p>eins</p><p>So könnt ihr bezahlen:</p><ul><li>bar</li><li>Karte<ul><li>Visa</li></ul></li></ul><ul><li>Rechnung</li></ul>|<p>drei</p>",
    "<p>eins</p><p>So könnt ihr bezahlen:</p><ul><li>bar</li></ul>|",
    "<p>eins</p><p><strong>Worum geht es?</strong></p><p>Um zwei Brüder.</p>|<p>x</p>",
    "<p>eins</p><p>Mehr dazu:</p>|",
])
def test_stelle_zerreisst_nichts(wp_cli, html):
    """1.1.2027: Auf drei Seiten der Konzertreihe lag die Anzeige im Platzhalter des Videos und verdeckte den Knopf."""
    text = html.replace("|", "")
    stelle = int(wp_cli(f"echo tamil_inarticle_stelle( '{text}' );"))
    assert stelle == (len(html[: html.index("|")].encode()) if "|" in html else 0)
