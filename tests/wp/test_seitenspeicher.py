"""Seitenspeicher (includes/seitenspeicher.php): fertige Seiten für Gäste, sofort leer bei Änderungen, nichts Persönliches."""

import json
import os
import time
from pathlib import Path

import pytest
import requests

AN = {"X-Tamil-Seitenspeicher": "1"}


def _ordner(wp_cli) -> Path:
    return Path(wp_cli("echo tamil_site_seiten_ordner()[0];").strip())


@pytest.fixture(autouse=True)
def leer(wp_cli):
    # „geleert“ sperrt das Speichern für dieselbe Sekunde (während des Aufbaus veröffentlicht); hier nicht warten
    wp_cli("tamil_site_seiten_loeschen(); foreach ( tamil_site_seiten_ordner() as $o ) { if ( is_file( $o . 'geleert' ) ) { touch( $o . 'geleert', time() - 60 ); } }")
    yield
    wp_cli("tamil_site_seiten_loeschen();")


def _treffer(r: requests.Response) -> bool:
    return r.headers.get("X-Tamil-Seitenspeicher") == "treffer"


def test_zweiter_aufruf_aus_dem_speicher_gleich_und_mit_kopfzeilen(wp):
    erste, zweite = (requests.get(wp.url + "/", headers=AN, timeout=30) for _ in range(2))
    assert not _treffer(erste) and _treffer(zweite)
    assert erste.text == zweite.text
    for name in ("Cache-Control", "Vary", "X-Content-Type-Options", "X-Frame-Options", "Content-Type"):
        assert erste.headers[name] == zweite.headers[name], name
    unveraendert = requests.get(wp.url + "/", headers=AN | {"If-None-Match": zweite.headers["ETag"]}, timeout=30)
    assert unveraendert.status_code == 304 and not unveraendert.content
    # Link aus dem WhatsApp-Kanal: dieselbe Seite; jede andere Angabe geht vorbei
    assert _treffer(requests.get(wp.url + "/?utm_source=whatsapp&fbclid=x", headers=AN, timeout=30))
    assert not _treffer(requests.get(wp.url + "/?s=pongal", headers=AN, timeout=30))


@pytest.mark.parametrize("pfad", ["/einreichen/", "/werben/", "/?s=pongal", "/gibt-es-nicht/", "/feed/", "/wp-login.php", "/wp-json/"])
def test_nie_gespeichert(wp, wp_cli, pfad):
    for _ in range(2):
        assert not _treffer(requests.get(wp.url + pfad, headers=AN, timeout=30))
    assert not list(_ordner(wp_cli).glob("*.html"))


def test_cookies_und_fremder_host_gehen_vorbei(wp, wp_cli):
    requests.get(wp.url + "/", headers=AN, timeout=30)
    for name in ("wordpress_logged_in_x", "wp-postpass_x", "comment_author_x", "tamil_wb_kunde"):
        assert not _treffer(requests.get(wp.url + "/", headers=AN, cookies={name: "1"}, timeout=30)), name
    assert wp_cli("echo tamil_site_seiten_datei( array( 'REQUEST_METHOD' => 'GET', 'HTTP_HOST' => 'boese.example', 'REQUEST_URI' => '/', 'HTTP_X_TAMIL_SEITENSPEICHER' => '1' ), array() );").strip() == ""


def test_aenderung_leert_sofort(wp, wp_cli):
    """Veröffentlichen, Feld ändern, Einstellung ändern: leer. Entwurf und Zähler: bleibt."""
    r = json.loads(wp_cli("""$o = tamil_site_seiten_ordner()[0]; wp_mkdir_p( $o );
        $da = static function ( $tun ) use ( $o ) { file_put_contents( $o . 'probe.html', 'x' );
            remove_all_actions( 'shutdown', 1 );
            $tun(); clearstatcache();
            return has_action( 'shutdown', 'tamil_site_seiten_loeschen' ) !== false; };
        $a = array(); $id = 0;
        $a['entwurf'] = $da( static function () use ( &$id ) { $id = wp_insert_post( array( 'post_title' => 'Testfall Speicher', 'post_content' => 'x', 'post_status' => 'draft' ) ); } );
        $a['zaehler'] = $da( static function () { update_option( 'tamil_site_tote_adressen', get_option( 'tamil_site_tote_adressen' ) ); } );
        $a['live'] = $da( static function () use ( &$id ) { wp_publish_post( $id ); } );
        wp_delete_post( $id, true );
        echo wp_json_encode( $a );"""))
    assert r == {"entwurf": False, "zaehler": False, "live": True}
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Speicher zwei', 'post_content' => 'x', 'post_status' => 'publish' ) );").strip()
    try:
        adresse = wp_cli(f"echo get_permalink( {pid} );").strip()
        time.sleep(1.1)
        for _ in range(2):
            vorher = requests.get(adresse, headers=AN, timeout=30)
        assert _treffer(vorher)
        wp_cli(f"wp_update_post( array( 'ID' => {pid}, 'post_title' => 'Testfall Speicher neu' ) );")
        nachher = requests.get(adresse, headers=AN, timeout=30)
        assert not _treffer(nachher) and "Testfall Speicher neu" in nachher.text
        requests.get(adresse, headers=AN, timeout=30)
        wp_cli(f"update_post_meta( {pid}, 'standfirst', 'Neuer Vorspann aus dem Radar' );")
        assert "Neuer Vorspann aus dem Radar" in requests.get(adresse, headers=AN, timeout=30).text
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")
    assert requests.get(adresse, headers=AN, timeout=30).status_code == 404


def test_abgelaufen_erneuert_einer_die_anderen_warten_nicht(wp, wp_cli):
    requests.get(wp.url + "/", headers=AN, timeout=30)
    datei = next(_ordner(wp_cli).glob("*.html"))
    os.utime(datei, (time.time() - 400,) * 2)
    assert not _treffer(requests.get(wp.url + "/", headers=AN, timeout=30))  # erneuert
    assert _treffer(requests.get(wp.url + "/", headers=AN, timeout=30))
    assert time.time() - datei.stat().st_mtime < 30
    assert not list(_ordner(wp_cli).glob("*.tmp"))
