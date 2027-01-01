"""Tote Links und fehlende Bilder in Beiträgen (includes/linkpruefung.php)."""

import json
import re


def test_findet_nur_eigene_tote_ziele_und_vergisst_behobenes(wp_cli):
    r = json.loads(wp_cli(r"""$alt = get_option( 'tamil_site_linkpruefung', null );
        $text = '<p><a class="x" href="/gibt-es-nicht-qx/">a</a> <a href="https://tamil.de/auch-nicht-qx/?utm=1">b</a> <a href="/kontakt/">c</a>'
          . '<a href="/category/kino/#oben">d</a> <a href="https://example.com/weg/">e</a> <a href="mailto:a@b.de">f</a> <a href="#x">g</a>'
          . '<a href="www.beispiel.de">h</a> <a href="/?s=kino">i</a><img alt="" src="' . home_url( '/wp-content/uploads/2020/01/fehlt-qx.jpg' ) . '">'
          . '<img alt="" src="' . content_url( 'themes/tamil/assets/img/icon-32.png?v=2' ) . '"><img alt="" src="https://bilder.example/a.jpg"><img alt="" src="img/a.jpg"></p>';
        $id = wp_insert_post( array( 'post_title' => 'Testfall Links', 'post_content' => $text, 'post_status' => 'publish' ) );
        $meine = static fn() => array_values( wp_list_filter( tamil_site_links_offen(), array( 'id' => $id ) ) );
        tamil_site_links_pruefen(); $vorher = $meine();
        wp_update_post( array( 'ID' => $id, 'post_content' => '<a href="/gibt-es-nicht-qx/">a</a>' ) ); $nachher = $meine();
        wp_delete_post( $id, true ); $weg = $meine();
        null === $alt ? delete_option( 'tamil_site_linkpruefung' ) : update_option( 'tamil_site_linkpruefung', $alt, false );
        echo wp_json_encode( array( $vorher, $nachher, $weg ) );"""))
    vorher, nachher, weg = r
    assert [(f["art"], re.sub(r"^https?://127\.0\.0\.1:\d+", "", f["url"])) for f in vorher] == [
        ("link", "/gibt-es-nicht-qx/"), ("link", "https://tamil.de/auch-nicht-qx/?utm=1"), ("bild", "/wp-content/uploads/2020/01/fehlt-qx.jpg"),
        ("fremdbild", "https://bilder.example/a.jpg"), ("bild", "img/a.jpg")]
    assert [f["url"] for f in nachher] == ["/gibt-es-nicht-qx/"] and weg == []


def test_fremde_bilder_in_die_mediathek(wp_cli):
    # Die „fremde Website“ antwortet aus einer Datei des Themes; eine zweite Adresse liefert kein Bild.
    r = json.loads(wp_cli(r"""$png = (string) file_get_contents( get_theme_file_path( 'assets/img/icon-32.png' ) );
        add_filter( 'pre_http_request', static function ( $x, $args, $url ) use ( $png ) {
            file_put_contents( $args['filename'], str_contains( $url, 'gut' ) ? $png : '<svg xmlns="http://www.w3.org/2000/svg"/>' );
            return array( 'headers' => array(), 'body' => '', 'response' => array( 'code' => 200, 'message' => '' ), 'cookies' => array(), 'filename' => $args['filename'] );
        }, 10, 3 );
        $a = '<img class="alignleft wp-image-7" src="https://bilder.example/gut.php?a=1&amp;b=2" srcset="https://bilder.example/x.jpg 2x" alt="A">';
        $id = wp_insert_post( array( 'post_title' => 'Testfall Bilder', 'post_content' => $a . '<p>C:\\\\Text</p>' . $a . '<img src="//bilder.example/schlecht.svg" alt="">', 'post_status' => 'publish' ) );
        $zahl = tamil_site_fremdbilder_holen( $id ); $html = get_post_field( 'post_content', $id, 'raw' );
        $bilder = get_children( array( 'post_parent' => $id, 'post_type' => 'attachment', 'fields' => 'ids' ) ); $bild = (int) reset( $bilder );
        $aus = array( $zahl, count( $bilder ), substr_count( $html, 'src="' . wp_get_attachment_url( $bild ) ), substr_count( $html, 'wp-image-' . $bild ), str_contains( $html, 'srcset' ), str_contains( $html, 'C:\\Text' ),
            str_contains( $html, '//bilder.example/schlecht.svg' ), get_post_meta( $bild, '_tamil_bild_herkunft', true ) );
        foreach ( $bilder as $b ) { wp_delete_attachment( $b, true ); } wp_delete_post( $id, true );
        echo wp_json_encode( $aus );"""))
    assert r[0] == {"geholt": 1, "nicht": 1}
    assert r[1:] == [1, 2, 2, False, True, True, "https://bilder.example/gut.php?a=1&b=2"]


def test_weiterleitung_zaehlt_als_ziel(wp_cli):
    assert wp_cli("""$alt = get_option( 'tamil_site_redirects', array() );
        update_option( 'tamil_site_redirects', array_merge( (array) $alt, array( '/alt-qx-ziel/' => '/kontakt/' ) ), false );
        $r = tamil_site_link_tot( '/alt-qx-ziel/' ) ? 'tot' : 'gut'; update_option( 'tamil_site_redirects', $alt, false ); echo $r;""") == "gut"


def test_abschnitt_zeigt_knopf_und_plant_wochenlauf(wp_cli):
    html = wp_cli("wp_set_current_user( get_users( array( 'role' => 'administrator', 'number' => 1 ) )[0]->ID ); tamil_site_umzug_seite();")
    assert "Tote Links und fehlende Bilder in Beiträgen" in html and 'name="schritt" value="links"' in html
    assert wp_cli("tamil_site_links_planen(); echo wp_get_schedule( 'tamil_site_links_woche' );") == "weekly"
