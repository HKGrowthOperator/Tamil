"""Anmeldung und Kopfzeilen (includes/sicherheit.php)."""

import json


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
