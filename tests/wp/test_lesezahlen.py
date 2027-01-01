"""Lesezahlen ohne Cookies und ohne IP-Adresse (includes/lesezahlen.php, Schalter „lesezahlen“)."""

import json

import pytest
import requests
from wp_umgebung import URL

AN = {"X-Tamil-Funktionen": "lesezahlen", "User-Agent": "Mozilla/5.0 (Probe)", "Origin": URL}


@pytest.fixture
def beitrag(wp_cli):
    nr = int(wp_cli("echo wp_insert_post( array( 'post_title' => 'Lesezahl Probe qx', 'post_status' => 'publish', 'post_content' => '<p>Text.</p>' ) );"))
    yield nr
    wp_cli(f"wp_delete_post( {nr}, true );")


def _zeilen(wp_cli, nr):
    return json.loads(wp_cli(f"global $wpdb; echo wp_json_encode( $wpdb->get_results( 'SELECT quelle, zahl FROM ' . tamil_site_lesen_tabelle() . ' WHERE post_id = {nr} ORDER BY quelle', ARRAY_N ) );"))


def _melden(nr, daten=None, **kopf):
    return requests.post(f"{URL}/wp-json/tamil-site/v1/gelesen/{nr}", data=daten or {}, headers=AN | kopf, timeout=30)


def test_herkunft(wp_cli):
    faelle = [("", ""), ("www.google.de", ""), ("www.google.co.uk", ""), ("l.instagram.com", ""), ("m.facebook.com", ""), ("", "whatsapp"),
              ("www.bing.com", ""), ("google.de.boese.example", ""), ("tagesschau.de", ""), ("127.0.0.1", "")]
    r = json.loads(wp_cli("echo wp_json_encode( array_map( static fn( $f ) => tamil_site_lesen_quelle( ...$f ), json_decode( '" + json.dumps(faelle) + "', true ) ) );"))
    assert r == ["direkt", "google", "google", "instagram", "facebook", "whatsapp", "suche", "andere", "andere", "intern"]


def test_zaehlt_nur_echte_leser_und_vergisst_mit_dem_beitrag(wp_cli, beitrag):
    assert [_melden(beitrag).status_code, _melden(beitrag).status_code, _melden(beitrag, {"host": "www.google.com"}).status_code] == [204] * 3
    _melden(beitrag, Origin="https://fremd.example")
    _melden(beitrag, **{"User-Agent": "Googlebot/2.1"})
    _melden(beitrag, **{"X-Tamil-Funktionen": "instagram"}) if wp_cli("echo (int) tamil_site_funktion_an( 'lesezahlen' );") == "0" else None
    assert _zeilen(wp_cli, beitrag) in ([["direkt", 2], ["google", 1]], [["direkt", "2"], ["google", "1"]])
    wp_cli(f"wp_update_post( array( 'ID' => {beitrag}, 'post_status' => 'draft' ) );")
    _melden(beitrag)
    assert sum(int(z[1]) for z in _zeilen(wp_cli, beitrag)) == 3
    wp_cli(f"wp_delete_post( {beitrag}, true );")
    assert _zeilen(wp_cli, beitrag) == []


def test_zeitraum_vergleich_und_aufraeumen(wp_cli, beitrag):
    r = json.loads(wp_cli(f"""$vor = static fn( int $n ) => current_datetime()->modify( "-$n days" )->format( 'Y-m-d' );
        $a = array_sum( tamil_site_lesen_herkunft( 7 ) ); $b = array_sum( tamil_site_lesen_herkunft( 7, 7 ) );
        foreach ( array( 0, 6, 7, 13, 14, 500 ) as $n ) {{ tamil_site_lesen_zaehlen( {beitrag}, 'direkt', $vor( $n ) ); }}
        $r = array( array_sum( tamil_site_lesen_herkunft( 7 ) ) - $a, array_sum( tamil_site_lesen_herkunft( 7, 7 ) ) - $b );
        tamil_site_lesen_aufraeumen(); global $wpdb;
        $r[] = (int) $wpdb->get_var( 'SELECT COUNT(*) FROM ' . tamil_site_lesen_tabelle() . ' WHERE post_id = {beitrag}' ); echo wp_json_encode( $r );"""))
    assert r == [2, 2, 5]


def test_skript_nur_im_artikel_und_ohne_speicher(wp_cli, beitrag):
    artikel = requests.get(f"{URL}/?p={beitrag}", headers=AN, timeout=30)
    assert f"gelesen\\/{beitrag}" in artikel.text and "gelesen\\/" not in requests.get(f"{URL}/", headers=AN, timeout=30).text
    assert "Set-Cookie" not in artikel.headers
    skript = artikel.text[artikel.text.index("gelesen\\/") - 200:][:900]
    assert "localStorage" not in skript and "cookie" not in skript


def test_gesucht_und_nicht_gefunden(wp_cli):
    alt = wp_cli("echo base64_encode( serialize( get_option( 'tamil_site_suche_leer', array() ) ) ); delete_option( 'tamil_site_suche_leer' );")
    def suche(q, **kopf):
        assert requests.get(f"{URL}/", params={"s": q}, headers=AN | {"Referer": URL + "/"} | kopf, timeout=30).status_code == 200
    try:
        suche("Xqzypqä  Wörter")
        suche("xqzypqä wörter")
        suche("xqzy anders", Referer="https://fremd.example/")
        suche("xqzy bot", **{"User-Agent": "Googlebot/2.1"})
        suche("xqzy@example.test")
        suche("xqzy 0151 2345678")
        suche("film")  # hat Treffer
        r = json.loads(wp_cli("echo wp_json_encode( tamil_site_suche_leer() );"))
        assert {k: v[0] for k, v in r.items()} == {"xqzypqä wörter": 2}
        html = wp_cli("tamil_site_suche_leer_zeigen();")
        assert "Gesucht und nicht gefunden" in html and "xqzypqä wörter" in html
        assert wp_cli("""update_option( 'tamil_site_suche_leer', array( 'alt' => array( 9, '2020-01-01' ) ), false ); echo count( tamil_site_suche_leer() );""") == "0"
    finally:
        wp_cli(f"update_option( 'tamil_site_suche_leer', unserialize( base64_decode( '{alt}' ) ), false );")
