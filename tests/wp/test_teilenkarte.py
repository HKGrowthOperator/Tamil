"""Vorschaubild beim Teilen: Beiträge ohne eigenes Foto bekommen eine Karte mit ihrer Überschrift."""

import re
from io import BytesIO

import pytest
import requests
from PIL import Image

LANG = "Vijay, Rajinikanth und Kamal Haasan treffen sich in Chennai: Was über das gemeinsame Abendessen der drei größten Stars des tamilischen Kinos bisher bekannt ist und was nicht stimmt"


def _bild(seite: str) -> str:
    return re.search(r'property="og:image" content="([^"]+)"', seite).group(1)


@pytest.fixture
def beitrag(wp_cli):
    ids = []

    def anlegen(titel: str) -> str:
        ids.append(wp_cli("echo wp_insert_post( array( 'post_title' => '" + titel + "', 'post_status' => 'publish',"
                          " 'post_content' => '<p>Ein Satz zum Testen.</p>' ) );").strip())
        return ids[-1]

    yield anlegen
    for i in ids:
        wp_cli(f"wp_delete_post( {i}, true );")


def _farbe(url: str) -> tuple:
    antwort = requests.get(url, timeout=30)
    assert antwort.status_code == 200
    bild = Image.open(BytesIO(antwort.content)).convert("RGB")
    assert bild.size == (1200, 630) and len(antwort.content) < 300_000
    return bild.getpixel((1150, 20))


def test_karte_rot_neu_bei_neuer_ueberschrift_und_weg_beim_loeschen(wp, wp_cli, beitrag):
    i = beitrag("Neuer Sportverein in Musterstadt")
    erste = _bild(wp.get(f"/?p={i}").text)
    assert f"/teilenkarten/{i}-" in erste
    r, g, b = _farbe(erste)
    assert r > 150 and g < 60 and b < 60
    wp_cli(f"wp_update_post( array( 'ID' => {i}, 'post_title' => 'Der Sportverein hat jetzt einen Platz' ) );")
    seite = wp.get(f"/?p={i}").text
    zweite = _bild(seite)
    assert zweite != erste and f'"image":["{zweite}"]' in seite
    assert requests.get(zweite, timeout=30).status_code == 200 and requests.get(erste, timeout=30).status_code == 404
    wp_cli(f"wp_delete_post( {i}, true );")
    assert requests.get(zweite, timeout=30).status_code == 404


def test_ernste_meldung_schwarz(wp, beitrag):
    assert max(_farbe(_bild(wp.get(f"/?p={beitrag('Drei Tote nach Unfall bei Jaffna')}").text))) < 20


def test_lange_ueberschrift_passt(wp_cli):
    aus = wp_cli(f"$u = tamil_teilenkarte_umbruch( '{LANG}', TAMIL_THEME_DIR . '/assets/fonts/libre-franklin-teilen.ttf' );"
                 "echo $u['groesse'] . '|' . implode( '|', $u['zeilen'] );").strip().split("|")
    assert len(aus) - 1 <= 5 and int(aus[0]) >= 36


def test_tamilische_schrift_ohne_karte(wp, beitrag):
    assert "/teilenkarten/" not in _bild(wp.get(f"/?p={beitrag('பொங்கல் வாழ்த்துகள்')}").text)
