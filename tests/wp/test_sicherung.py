"""Tägliche Sicherung der SQLite-Datenbank (includes/sicherung.php)."""

import gzip
import json
import re
import sqlite3

import pytest
import requests


@pytest.fixture
def ordner(wp_cli):
    """Ordner der Kopien; neu angelegte Kopien danach entfernen."""
    weg = wp_cli("echo '' === tamil_site_sicherung_quelle() ? '' : tamil_site_sicherung_ordner();").strip()
    if not weg:
        pytest.skip("nur mit SQLite")
    alt = wp_cli("echo wp_json_encode( array_column( tamil_site_sicherungen(), 'name' ) );")
    yield weg
    wp_cli(f"foreach ( array_diff( array_column( tamil_site_sicherungen(), 'name' ), json_decode( '{alt}', true ) ) as $n ) {{ wp_delete_file( '{weg}' . $n ); }}")


def test_ohne_sqlite_kein_lauf(wp_cli):
    if wp_cli("echo tamil_site_sicherung_quelle();").strip():
        pytest.skip("läuft mit SQLite")
    assert wp_cli("echo wp_json_encode( array( tamil_site_sicherung_erstellen(), tamil_site_sicherungen(), wp_next_scheduled( 'tamil_site_sicherung_tag' ) ) );") == '["",[],false]'


def test_kopie_ist_vollstaendig_und_lesbar(wp_cli, ordner, tmp_path):
    name = wp_cli("echo tamil_site_sicherung_erstellen();").strip()
    assert re.fullmatch(r"tamil-\d{4}-\d\d-\d\d-\d{4}-[a-z0-9]{12}\.sqlite\.gz", name)
    (tmp_path / "k.sqlite").write_bytes(gzip.open(ordner + name).read())
    db = sqlite3.connect(tmp_path / "k.sqlite")
    zahl = int(wp_cli("global $wpdb; echo $wpdb->get_var( \"SELECT COUNT(*) FROM $wpdb->posts\" );"))
    assert db.execute("select count(*) from wp_posts").fetchone()[0] == zahl > 0
    assert json.loads(wp_cli(f"echo wp_json_encode( array_map( 'basename', glob( '{ordner}*.sqlite' ) ) );")) == []


def test_nur_sieben_und_nichts_aelter_als_acht_tage(wp_cli, ordner):
    r = wp_cli(f"""$n = array(); for ( $i = 0; $i < 9; $i++ ) {{ $d = '{ordner}tamil-2020-01-0' . $i . '-0300-qx.sqlite.gz'; touch( $d, time() + 60 - $i ); }}
        tamil_site_sicherung_aufraeumen(); $a = count( tamil_site_sicherungen() );
        foreach ( glob( '{ordner}tamil-2020*' ) as $d ) {{ touch( $d, time() - 9 * DAY_IN_SECONDS ); }}
        tamil_site_sicherung_aufraeumen(); echo $a, ' ', count( glob( '{ordner}tamil-2020*' ) );""")
    assert r == "7 0"


def test_download_nur_fuer_administratoren(wp, wp_cli, ordner):
    name = wp_cli("echo tamil_site_sicherung_erstellen();").strip()
    url = f"{wp.url}/wp-admin/admin-post.php?action=tamil_site_sicherung&datei={name}"
    assert requests.get(url, timeout=20).content[:2] != b"\x1f\x8b"
    # Rechteprüfung im Modul selbst: Redakteurin mit gültigem Nonce
    r = wp_cli(f"""add_filter( 'wp_die_handler', fn() => function ( $t ) {{ echo 'gesperrt: ', $t; exit; }} );
        $u = wp_insert_user( array( 'user_login' => 'qxsich', 'user_pass' => wp_generate_password(), 'role' => 'editor' ) ); wp_set_current_user( $u );
        $_GET['datei'] = '{name}'; $_REQUEST['_wpnonce'] = wp_create_nonce( 'tamil_site_sicherung' );
        require_once ABSPATH . 'wp-admin/includes/user.php';
        register_shutdown_function( fn() => wp_delete_user( $u ) ); tamil_site_sicherung_laden();""")
    assert r.startswith("gesperrt: Dafür fehlt")


def test_vor_dem_ersetzen_wird_gesichert(wp_cli, ordner):
    assert int(wp_cli("""wp_set_current_user( get_users( array( 'role' => 'administrator', 'number' => 1 ) )[0]->ID );
        $_REQUEST['_wpnonce'] = wp_create_nonce( 'tamil_site_umzug' ); $_POST = array( 'schritt' => 'adresse', 'adresse' => 'https://qx-gibt-es-nicht.example' );
        $vor = count( tamil_site_sicherungen() );
        add_filter( 'wp_redirect', function () use ( $vor ) { echo count( tamil_site_sicherungen() ) - $vor; return false; } );
        tamil_site_umzug_ausfuehren();""")) == 1
