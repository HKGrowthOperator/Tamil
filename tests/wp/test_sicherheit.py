"""Anmeldung und Kopfzeilen (includes/sicherheit.php)."""

import json

import requests


def test_kopfzeilen_und_kein_xmlrpc(wp):
    r = wp.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff" and r.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert "Strict-Transport-Security" not in r.headers and "X-Pingback" not in r.headers  # nur https und production
    assert "xmlrpc" not in r.text


def test_sperre_nach_zehn_versuchen_nur_fuer_diesen_anschluss(wp_cli):
    r = json.loads(wp_cli("""
        $id = wp_insert_user( array( 'user_login' => 'qxsperre', 'user_pass' => 'richtig-qx-1', 'role' => 'author' ) );
        $_SERVER['REMOTE_ADDR'] = '93.184.216.34'; tamil_site_login_geschafft();
        $art = fn( $u ) => is_wp_error( $u ) ? $u->get_error_code() : 'ok'; $r = array();
        for ( $i = 0; $i < 9; $i++ ) { wp_authenticate( 'qxsperre', 'falsch' ); }
        $r[] = $art( wp_authenticate( 'qxsperre', 'richtig-qx-1' ) );
        $r[] = $art( wp_authenticate( 'qxsperre', 'falsch' ) );
        $r[] = $art( wp_authenticate( 'qxsperre', 'richtig-qx-1' ) );
        $_SERVER['REMOTE_ADDR'] = '93.184.217.34'; $r[] = $art( wp_authenticate( 'qxsperre', 'richtig-qx-1' ) );
        $_SERVER['REMOTE_ADDR'] = '10.0.1.5'; for ( $i = 0; $i < 12; $i++ ) { wp_authenticate( 'qxsperre', 'falsch' ); }
        $r[] = $art( wp_authenticate( 'qxsperre', 'richtig-qx-1' ) ); // hinter einem Proxy ohne Besucheradresse: keine Sperre für alle
        $_SERVER['REMOTE_ADDR'] = '93.184.216.34'; tamil_site_login_geschafft();
        require_once ABSPATH . 'wp-admin/includes/user.php'; wp_delete_user( $id ); echo wp_json_encode( $r );"""))
    assert r == ["ok", "incorrect_password", "tamil_zu_viele_versuche", "ok", "ok"]


def test_neue_wordpress_version_steht_in_der_uebersicht(wp_cli):
    r = wp_cli("""wp_set_current_user( get_users( array( 'role' => 'administrator', 'number' => 1 ) )[0]->ID );
        $mit = static function ( string $v ): string { add_filter( 'pre_site_transient_update_core', $f = static fn() => (object) array( 'updates' => array( (object) array( 'response' => 'upgrade', 'current' => $v ) ) ) );
            $t = implode( '|', array_column( tamil_site_wordpress_veraltet( array() ), 'text' ) ); remove_filter( 'pre_site_transient_update_core', $f ); return $t; };
        echo $mit( '99.1' ), '#', $mit( '1.0' );""")
    assert "WordPress 99.1 ist erschienen" in r and r.endswith("#")


def test_kein_gravatar(wp_cli):
    assert wp_cli("echo (int) get_option( 'show_avatars' ), strlen( (string) get_avatar( 1 ) );") == "00"


def test_keine_kommentare_ueber_die_hintertuer(wp, wp_cli):
    """Die Website zeigt keine Kommentare, also darf WordPress auch keine annehmen (Spam, fremde E-Mail-Adressen)."""
    nr, adresse = wp_cli("$p = get_posts( array( 'numberposts' => 1 ) )[0]; echo $p->ID, ' ', wp_make_link_relative( get_permalink( $p ) );").split()
    r = requests.post(wp.url + "/wp-comments-post.php", data={"comment_post_ID": nr, "comment": "qx Spamprobe", "author": "qx", "email": "qx@example.org"}, allow_redirects=False, timeout=30)
    assert r.status_code in (403, 302) and "#comment-" not in r.headers.get("location", "")
    assert wp_cli("echo count( get_comments( array( 'search' => 'qx Spamprobe', 'status' => 'any' ) ) );") == "0"
    assert wp.get(adresse + "feed/", allow_redirects=False).status_code == 301 and wp.get("/comments/feed/", allow_redirects=False).headers["location"].rstrip("/").count("/") == 2
    assert "comments/feed" not in wp.get(adresse).text
