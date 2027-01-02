"""Beiträge → Startseite (includes/startseite.php): Die Redaktion setzt Aufmacher und Top-Meldungen."""

import json
import re

import pytest


@pytest.fixture
def stand(wp_cli):
    """Vier alte Beiträge mit Bild, die von selbst nie oben stehen; danach ist die Auswahl wieder leer."""
    wp_cli("delete_option( 'tamil_site_startseite' );")
    a = json.loads(wp_cli(
        "$a = tamil_start_auswahl(); $bild = 0; foreach ( $a['hero'] as $h ) { $bild = $bild ? $bild : (int) get_post_thumbnail_id( $h ); } $frei = array();"
        " for ( $i = 0; $i < 4; $i++ ) { $p = wp_insert_post( array( 'post_title' => 'Qs Alt ' . $i, 'post_content' => 'x', 'post_status' => 'publish', 'post_date' => '2020-01-0' . ( $i + 1 ) . ' 10:00:00' ) ); set_post_thumbnail( $p, $bild ); $frei[] = $p; }"
        " echo wp_json_encode( array( 'hero' => $a['hero'], 'top' => array_slice( tamil_start_top( $a ), 0, 3 ), 'frei' => $frei ) );"))
    yield a
    wp_cli(f"delete_option( 'tamil_site_startseite' ); foreach ( {a['frei']} as $i ) {{ wp_delete_post( $i, true ); }}")


def _setzen(wp_cli, hero: dict, top: dict, bis: str = "") -> dict:
    roh = {"hero": {str(k): {"id": v, "bis": bis} for k, v in hero.items()}, "top": {str(k): {"id": v, "bis": bis} for k, v in top.items()}}
    return json.loads(wp_cli(
        f"update_option( 'tamil_site_startseite', tamil_site_start_saeubern( json_decode( '{json.dumps(roh)}', true ) ), false );"
        " $a = tamil_start_auswahl(); echo wp_json_encode( array( 'hero' => $a['hero'], 'top' => array_slice( tamil_start_top( $a ), 0, 3 ), 'frist' => $a['frist'], 'alle' => $a ) );"))


def test_gesetzte_plaetze_bleiben_und_der_rest_fuellt_sich(wp_cli, stand):
    f = stand["frei"]
    r = _setzen(wp_cli, {0: f[0], 2: f[1]}, {0: f[2], 2: f[3]})
    assert (r["hero"][0], r["hero"][2], r["top"][0], r["top"][2]) == tuple(f)
    assert 3 <= len(r["hero"]) <= 5 and len(r["top"]) == 3
    oben = r["hero"] + r["alle"]["neben"] + r["alle"]["meldungen"] + r["alle"]["liste"]
    assert len(oben) == len(set(oben)), "kein Beitrag steht doppelt"
    assert r["frist"] > 0
    # nur Platz 3 gesetzt: der Aufmacher wird wie immer gewählt
    r = _setzen(wp_cli, {2: f[1]}, {})
    assert r["hero"][0] == stand["hero"][0] and r["hero"][2] == f[1]


def test_automatischer_aufmacher_steht_nicht_doppelt(wp_cli, stand):
    f = stand["frei"]
    r = json.loads(wp_cli(
        f"add_filter( 'tamil_start_gesetzt', static fn() => array( 'hero' => array( 2 => {stand['hero'][0]} ), 'top' => array( 0 => {stand['hero'][0]}, 1 => {f[0]} ), 'frist' => 0 ), 99 );"
        " tamil_flush_auswahl(); $a = tamil_start_auswahl(); tamil_flush_auswahl(); echo wp_json_encode( array( $a['hero'], $a['neben'] ) );"))
    assert len(r[0]) == len(set(r[0])) and not set(r[0]) & set(r[1]) and r[1][1] == f[0]


def test_ablauf_und_eingaben(wp_cli, stand):
    f = stand["frei"]
    r = json.loads(wp_cli(f"""
        $heute = current_time( 'Y-m-d' );
        update_option( 'tamil_site_startseite', array( 'hero' => array( array( 'id' => {f[0]}, 'bis' => wp_date( 'Y-m-d', time() - DAY_IN_SECONDS ) ), array( 'id' => {f[1]}, 'bis' => $heute ) ) ), false );
        $g = tamil_site_start_gesetzt();
        $s = tamil_site_start_saeubern( array( 'hero' => array( array( 'id' => {f[0]}, 'bis' => '2020-01-01' ), array( 'id' => {f[0]} ), array( 'id' => 99999999 ), array( 'id' => get_option( 'page_on_front' ) ? get_option( 'page_on_front' ) : 2 ), 'quatsch' ), 'top' => 'quatsch', 'x' => 1 ) );
        echo wp_json_encode( array( $g, $s, wp_date( 'Y-m-d', time() + 7 * DAY_IN_SECONDS ), $g['frist'] - time() ) );"""))
    assert r[0]["hero"] == {"1": f[1]}, "gestern abgelaufen: weg; heute: steht noch"
    assert 0 < r[3] <= 90000
    assert list(r[1]) == ["hero"] and [p["id"] for p in r[1]["hero"]] == [f[0]] and r[1]["hero"][0]["bis"] == r[2]


def test_geplanter_beitrag_rueckt_mit_dem_erscheinen_auf(wp_cli, stand):
    r = json.loads(wp_cli(f"""
        $p = wp_insert_post( array( 'post_title' => 'Qs Geplant', 'post_content' => 'x', 'post_status' => 'future', 'post_date' => wp_date( 'Y-m-d H:i:s', time() + 2 * DAY_IN_SECONDS ) ) );
        set_post_thumbnail( $p, get_post_thumbnail_id( {stand['frei'][0]} ) );
        update_option( 'tamil_site_startseite', tamil_site_start_saeubern( array( 'hero' => array( array( 'id' => $p ) ) ) ), false );
        $vor = tamil_start_auswahl()['lead']; $bis = get_option( 'tamil_site_startseite' )['hero'][0]['bis'];
        wp_update_post( array( 'ID' => $p, 'post_status' => 'publish', 'post_date' => current_time( 'mysql' ), 'post_date_gmt' => current_time( 'mysql', true ) ) );
        $nach = tamil_start_auswahl()['lead']; $weg = wp_delete_post( $p, true ) ? tamil_start_auswahl()['lead'] : 0;
        echo wp_json_encode( array( $p, $vor, $nach, $weg, $bis === wp_date( 'Y-m-d', time() + 9 * DAY_IN_SECONDS ) ) );"""))
    assert r[1] == stand["hero"][0] and r[2] == r[0] and r[3] == stand["hero"][0] and r[4]


def test_ablauf_vor_dem_erscheinen_zaehlt_nicht(wp_cli, stand):
    """Sonst wäre der Platz eines geplanten Beitrags schon frei, bevor er erscheint."""
    r = json.loads(wp_cli("""$d = static fn( $t ) => wp_date( 'Y-m-d', time() + $t * DAY_IN_SECONDS );
        $p = wp_insert_post( array( 'post_title' => 'Qs Spaeter', 'post_content' => 'x', 'post_status' => 'future', 'post_date' => $d( 5 ) . ' 08:00:00' ) );
        $bis = static fn( $t ) => tamil_site_start_saeubern( array( 'hero' => array( array( 'id' => $p, 'bis' => $d( $t ) ) ) ) )['hero'][0]['bis'];
        $r = array( $bis( 2 ) > $d( 5 ), $bis( 6 ) === $d( 6 ) ); wp_delete_post( $p, true ); echo wp_json_encode( $r );"""))
    assert r == [True, True]


def test_seite_in_der_verwaltung(wp, wp_cli, wp_sitzung, stand):
    f = stand["frei"]
    url = wp.url + "/wp-admin/edit.php?page=tamil-startseite"
    html = wp_sitzung.get(f"{url}&beitrag={f[0]}", timeout=60).text
    assert html.count("<select name=\"platz[") == 8 and "vorgemerkt" in html
    assert re.search(rf'<option value="{f[0]}"[^>]*selected', html)
    assert wp_cli("echo get_option( 'tamil_site_startseite' ) ? 'ja' : 'nein';").strip() == "nein", "Vorauswahl speichert nichts"
    nonce = re.search(r'name="_wpnonce" value="(\w+)"', html).group(1)
    ziel = wp.url + "/wp-admin/admin-post.php"
    daten = {"action": "tamil_site_start", "platz[hero][0][id]": f[0], "platz[top][1][id]": f[1]}
    assert wp_sitzung.post(ziel, data={**daten, "_wpnonce": "falsch"}, timeout=60).status_code == 403
    r = wp_sitzung.post(ziel, data={**daten, "_wpnonce": nonce}, timeout=60)
    assert "Gespeichert" in r.text
    titel = wp_cli(f"echo get_permalink( {f[0]} );").strip()
    start = wp_sitzung.get(wp.url + "/", timeout=60).text
    assert titel in start.split('data-hero-bild="0"')[0].rsplit("<a", 1)[1]
    wp_sitzung.post(ziel, data={**daten, "automatisch": "1", "_wpnonce": nonce}, timeout=60)
    assert wp_cli("echo count( (array) get_option( 'tamil_site_startseite' ) );").strip() == "0"


def test_nur_mit_recht(wp_cli, stand):
    assert wp_cli("""$u = wp_insert_user( array( 'user_login' => 'qs_autor', 'user_pass' => wp_generate_password(), 'role' => 'author' ) ); wp_set_current_user( $u );
        $p = get_posts( array( 'numberposts' => 1 ) )[0]; $a = tamil_site_start_aktion( array(), $p );
        require_once ABSPATH . 'wp-admin/includes/user.php'; wp_delete_user( $u ); echo count( $a );""").strip() == "0"
