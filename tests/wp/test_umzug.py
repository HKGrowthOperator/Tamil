"""Werkzeuge → Umzug und alte Adressen (includes/umzug.php, includes/alte-adressen.php)."""

import json
import re

import pytest


@pytest.fixture
def sicher(wp_cli):
    """Optionen, die die Tests anfassen, danach zurückschreiben."""
    namen = "array( 'tamil_site_tote_adressen', 'tamil_site_redirects', 'tamil_site_redirects_csv', 'tamil_site_adressen' )"
    alt = wp_cli(f"$r = array(); foreach ( {namen} as $n ) {{ $r[ $n ] = get_option( $n, null ); }} echo base64_encode( serialize( $r ) );")
    wp_cli("delete_option( 'tamil_site_tote_adressen' );")
    yield
    wp_cli(f"foreach ( unserialize( base64_decode( '{alt}' ) ) as $n => $w ) {{ null === $w ? delete_option( $n ) : update_option( $n, $w, false ); }}")


def _tote(wp_cli) -> dict:
    return json.loads(wp_cli("echo wp_json_encode( (object) tamil_site_tote_adressen() );"))


def test_tote_adresse_wird_gezaehlt_ohne_angriffe_und_parameter(wp, wp_cli, sicher):
    for pfad in ["/alte-seite-xy/?utm=geheim", "/Alte-Seite-XY", "/wp-login2.php", "/.env", "/shell.php", "/bild.jpg", "/kontakt/"]:
        wp.get(pfad)
    r = _tote(wp_cli)
    assert list(r) == ["/alte-seite-xy/"] and r["/alte-seite-xy/"][0] == 2


def test_liste_ist_begrenzt(wp_cli, sicher):
    zahl, da = wp_cli("""$l = array( '/oft/' => array( 9, '2020-01-01' ) );
        for ( $i = 0; $i < 299; $i++ ) { $l[ "/x$i/" ] = array( 1, '2026-01-01' ); }
        update_option( 'tamil_site_tote_adressen', $l, false ); tamil_site_tote_merken( '/neu/' ); $l = tamil_site_tote_adressen();
        echo count( $l ), ' ', isset( $l['/oft/'], $l['/neu/'] ) ? 'ja' : 'nein';""").split()
    assert (zahl, da) == ("300", "ja")


def test_vorschlag_und_weiterleitung(wp, wp_cli, sicher):
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Qxumzug Konzert', 'post_name' => 'testfall-qxumzug-konzert', 'post_content' => 'x', 'post_status' => 'publish' ) );")
    try:
        assert wp_cli("echo tamil_site_tote_vorschlag( '/2019/05/testfall-qxumzug-konzert/' );") == "/testfall-qxumzug-konzert/"
        assert wp_cli("echo tamil_site_tote_vorschlag( '/aktuelles/qxumzug-konzerte.html/' );") == "/testfall-qxumzug-konzert/"
        assert wp_cli("echo tamil_site_tote_vorschlag( '/alt/kino/' );") == "/category/kino/"
        assert wp_cli("echo tamil_site_tote_vorschlag( '/gibtesnichtqq/' );") == ""
        vorher = int(wp_cli("echo count( tamil_site_redirects() );"))
        assert wp_cli("echo tamil_site_weiterleitung_ergaenzen( '/alt-qx/', '/testfall-qxumzug-konzert/' );") == ""
        assert int(wp_cli("echo count( tamil_site_redirects() );")) == vorher + 1  # Bestand bleibt
        r = wp.get("/alt-qx/", allow_redirects=False)
        assert r.status_code == 301 and r.headers["Location"].endswith("/testfall-qxumzug-konzert/")
        assert "gibt es" in wp_cli("echo tamil_site_weiterleitung_ergaenzen( '/alt-qy/', '/gibtesnicht-qq/' );")
        assert "außerhalb" in wp_cli("echo tamil_site_weiterleitung_ergaenzen( '/alt-qy/', 'https://example.com/' );")
        assert wp_cli("echo tamil_site_weiterleitung_ergaenzen( '/wp-admin/', '/kontakt/' );") != ""
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")


def test_weiterleitung_bei_liste_mit_mehr_spalten(wp_cli, sicher):
    r = json.loads(wp_cli("""$p = tamil_site_prepare_redirects( "typ,alt,neu\\nseite,/a-qx/,/kontakt/" );
        update_option( 'tamil_site_redirects_csv', $p['csv'], false ); update_option( 'tamil_site_redirects', $p['table'], false );
        tamil_site_weiterleitung_ergaenzen( '/b-qx/', '/events/' ); echo wp_json_encode( tamil_site_redirects() );"""))
    assert r == {"/a-qx/": "/kontakt/", "/b-qx/": "/events/"}


def test_adresse_ersetzen_in_text_feld_und_json(wp_cli):
    r = json.loads(wp_cli(r"""$alt = 'https://alt-qx.example'; $h = home_url();
        $id = wp_insert_post( wp_slash( array( 'post_title' => 'Testfall Umzug', 'post_status' => 'draft',
            'post_content' => '<a href="https://alt-qx.example/x/">a</a> https://alt-qx.example.org/ <!-- wp:x {"u":"https:\/\/alt-qx.example\/y"} -->' ) ) );
        add_post_meta( $id, 'qx', array( 'tief' => array( $alt . '/z', 5 ) ) );
        $n = tamil_site_adresse_ersetzen( $alt, true ); $vorher = get_post( $id )->post_content;
        $m = tamil_site_adresse_ersetzen( $alt, false ); clean_post_cache( $id );
        $r = array( $n, $m, str_contains( $vorher, $alt . '/x' ), str_replace( array( $h, str_replace( '/', '\/', $h ) ), 'NEU', get_post( $id )->post_content ),
            str_replace( $h, 'NEU', get_post_meta( $id, 'qx', true )['tief'][0] ), get_post_meta( $id, 'qx', true )['tief'][1], tamil_site_adresse_ersetzen( $alt ) );
        wp_delete_post( $id, true ); echo wp_json_encode( $r );"""))
    assert r == [2, 2, True, '<a href="NEU/x/">a</a> https://alt-qx.example.org/ <!-- wp:x {"u":"NEU\\/y"} -->', "NEU/z", 5, 0]


def test_einrichten_legt_fehlendes_an_und_aendert_nichts(wp_cli):
    r = json.loads(wp_cli("""$vorher = array( wp_count_terms( array( 'taxonomy' => 'category', 'hide_empty' => false ) ), get_option( 'permalink_structure' ), get_option( 'date_format' ) );
        $a = tamil_site_einrichten();
        $b = get_page_by_path( 'events' ); wp_update_post( array( 'ID' => $b->ID, 'post_name' => 'events-weg' ) );
        $c = tamil_site_einrichten(); $neu = get_page_by_path( 'events' );
        wp_delete_post( $neu->ID, true ); wp_update_post( array( 'ID' => $b->ID, 'post_name' => 'events' ) );
        echo wp_json_encode( array( $a, $c, $neu->ID !== $b->ID, $vorher === array( wp_count_terms( array( 'taxonomy' => 'category', 'hide_empty' => false ) ), get_option( 'permalink_structure' ), get_option( 'date_format' ) ) ) );"""))
    assert "Seite „Events“ angelegt" in r[1]
    assert r[2] is True and r[3] is True
    assert not [x for x in r[0] if "Seite" in x or "Rubrik „" in x]


def test_seite_und_knopf(wp, wp_cli, wp_sitzung, sicher):
    wp_cli("tamil_site_tote_merken( '/alt-qz/' );")
    seite = wp_sitzung.get(wp.url + "/wp-admin/tools.php?page=tamil-umzug", timeout=60)
    assert seite.status_code == 200 and "Bereit für den Start?" in seite.text and "/alt-qz/" in seite.text
    assert "Google ist ausgesperrt" in seite.text
    nonce = re.search(r'name="_wpnonce" value="(\w+)"', seite.text)[1]
    daten = {"action": "tamil_site_umzug", "schritt": "weiterleiten", "alt": "/alt-qz/", "neu": "/kontakt/"}
    assert wp_sitzung.post(wp.url + "/wp-admin/admin-post.php", data=daten, timeout=60).status_code == 403
    r = wp_sitzung.post(wp.url + "/wp-admin/admin-post.php", data={**daten, "_wpnonce": nonce}, timeout=60)
    assert "/alt-qz/ wird jetzt weitergeleitet" in r.text
    assert wp.get("/alt-qz/", allow_redirects=False).status_code == 301


def test_vorschlag_ohne_zaehler_und_ohne_zufallstreffer(wp_cli):
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Qxzaehler Fest', 'post_name' => 'testfall-qxzaehler-fest', 'post_content' => 'Hier war etwas qxkaputtes.', 'post_status' => 'publish' ) );")
    try:
        assert wp_cli("echo tamil_site_tote_vorschlag( '/testfall-qxzaehler-fest-2/' );") == "/testfall-qxzaehler-fest/"
        assert wp_cli("echo tamil_site_tote_vorschlag( '/qxkaputtes-17/' );") == ""
        assert wp_cli("echo tamil_site_tote_vorschlag( '/qxzaehler/' );") == "/testfall-qxzaehler-fest/"
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")


def test_nur_ganze_ordner_gelten_als_angriff(wp_cli):
    r = wp_cli("foreach ( array( '/oldenburg-pongal/', '/administration/', '/old/', '/admin/login/', '/wp-login/', '/api/' ) as $p ) { echo (int) tamil_site_tote_zaehlt( $p ); }")
    assert r == "110000"


def test_404_zeigt_passende_beitraege(wp, wp_cli, sicher):
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Qxharfe und Qxtrommel in Köln', 'post_content' => 'x', 'post_status' => 'publish' ) );")
    try:
        r = wp.get("/2023/04/qxharfe-qxtrommel-alt/")
        assert r.status_code == 404 and "Vielleicht ist das gemeint" in r.text and "Qxharfe und Qxtrommel" in r.text
        for pfad in ("/qxharfe-anderes-thema-und-mehr/", "/qxfremd/", "/tamil-2023/"):
            assert "nah-titel" not in wp.get(pfad).text
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")


def test_pruefung_nennt_vorlaeufige_texte_und_beispielangaben(wp, wp_cli, wp_sitzung):
    r = json.loads(wp_cli("""$texte = static fn() => implode( ' | ', array_column( array_filter( tamil_site_umzug_pruefung(), static fn( $p ) => 'offen' === $p['stand'] ), 'text' ) );
        $alt = array( get_option( 'tamil_site_vz_einwilligung', '' ), get_option( 'tamil_site_vz_fassungen', array() ) );
        $nr = static fn() => '+49 170 123 4567'; add_filter( 'theme_mod_tamil_whatsapp', $nr ); $a = $texte(); $b = tamil_site_vz_einwilligung()['fassung'];
        remove_filter( 'theme_mod_tamil_whatsapp', $nr );
        update_option( 'tamil_site_vz_einwilligung', "  Ich willige <b>ein</b>. " ); $c = tamil_site_vz_einwilligung(); $d = $texte();
        $archiv = get_option( 'tamil_site_vz_fassungen' )[ $c['fassung'] ]['text'] ?? '';
        update_option( 'tamil_site_vz_einwilligung', $alt[0] ); update_option( 'tamil_site_vz_fassungen', $alt[1] );
        echo wp_json_encode( array( $a, $b, $c, $d, $archiv ) );"""))
    assert "WhatsApp-Nummer" in r[0] and "Einwilligung: Formulare, Verzeichnis, Cookies" in r[0]
    assert r[1] == "2026-11-vorlaeufig" and r[2]["text"] == "Ich willige ein." == r[4] and r[2]["fassung"].startswith("text-")
    assert "Einwilligung: Formulare, Cookies" in r[3]
    assert 'name="tamil_site_vz_einwilligung"' in wp_sitzung.get(wp.url + "/wp-admin/tools.php?page=tamil-einsendungen", timeout=60).text
