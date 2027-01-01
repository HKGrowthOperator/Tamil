"""„Aktualisiert am …“ (includes/aktualisiert.php): Anzeige im Artikel und dasselbe Datum im Schema."""

import json
import re

import pytest

FUELLUNG = " ".join(f"wort{i}" for i in range(20))


@pytest.fixture
def beitrag(wp_cli):
    pid = int(wp_cli(
        "echo wp_insert_post( array( 'post_title' => 'Testfall Aktualisiert', 'post_content' => '<p>Erster Stand.</p>',"
        " 'post_status' => 'publish', 'post_date' => '2026-11-02 10:00:00' ) );"))
    yield pid
    wp_cli(f"wp_delete_post( {pid}, true );")


def _stand(wp, wp_cli, pid):
    text = wp.get(f"/?p={pid}").text
    daten = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)]
    artikel = next(d for d in daten if d["@type"] == "NewsArticle")
    sichtbar = re.search(r'class="meta__neu"[^>]*>([^<]+)<', text)
    return artikel, sichtbar[1] if sichtbar else ""


def test_kleine_aenderung_und_schlagwort_zaehlen_nicht(wp, wp_cli, beitrag):
    wp_cli(f"wp_update_post( array( 'ID' => {beitrag}, 'post_content' => '<p>Erster  guter <b>Stand</b>.</p>' ) );"
           f" wp_set_post_tags( {beitrag}, 'Testmarke' ); wp_delete_term( get_term_by( 'name', 'Testmarke', 'post_tag' )->term_id, 'post_tag' );")
    artikel, sichtbar = _stand(wp, wp_cli, beitrag)
    assert sichtbar == ""
    assert artikel["dateModified"] == artikel["datePublished"]


def test_groessere_ergaenzung_zeigt_datum_und_schema(wp, wp_cli, beitrag):
    wp_cli(f"wp_update_post( array( 'ID' => {beitrag}, 'post_content' => '<p>Erster Stand.</p><p>{FUELLUNG}</p>' ) );")
    artikel, sichtbar = _stand(wp, wp_cli, beitrag)
    assert sichtbar.startswith("Aktualisiert am ")
    assert artikel["dateModified"] > artikel["datePublished"]
    wp_cli(f"tamil_site_aktualisiert_speichern( {beitrag}, 'weg' );")
    assert _stand(wp, wp_cli, beitrag)[1] == ""
    wp_cli(f"tamil_site_aktualisiert_speichern( {beitrag}, 'jetzt' );")
    assert _stand(wp, wp_cli, beitrag)[1] != ""


def test_entwurf_und_erste_stunde(wp_cli):
    r = wp_cli(f"""$a = wp_insert_post( array( 'post_title' => 'Testfall frisch', 'post_content' => 'x', 'post_status' => 'publish' ) );
        wp_update_post( array( 'ID' => $a, 'post_content' => '{FUELLUNG}' ) );
        $b = wp_insert_post( array( 'post_title' => 'Testfall Entwurf', 'post_content' => 'x', 'post_status' => 'draft' ) );
        wp_update_post( array( 'ID' => $b, 'post_content' => '{FUELLUNG}' ) );
        echo tamil_site_aktualisiert( $a ) + tamil_site_aktualisiert( $b ); wp_delete_post( $a, true ); wp_delete_post( $b, true );""")
    assert r == "0"
