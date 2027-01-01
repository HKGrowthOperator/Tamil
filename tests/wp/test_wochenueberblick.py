"""Beiträge → Wochenüberblick (includes/wochenueberblick.php): nur, was in den nächsten sieben Tagen wirklich läuft."""

import json

import pytest


@pytest.fixture
def woche(wp_cli):
    ids = wp_cli("""$d = static fn( $v ) => current_datetime()->modify( $v )->format( 'Y-m-d' ); $n = static function ( $t, $meta = array() ) {
            return wp_insert_post( array( 'post_title' => $t, 'post_content' => 'x', 'post_status' => 'publish', 'meta_input' => $meta ) ); };
        $kino = static fn( $film, $tag ) => array( 'kino_fakten' => wp_slash( wp_json_encode( array( 'film' => $film, 'kinos' => array(
            array( 'kino' => 'A', 'stadt' => 'Qxstadt', 'land' => 'DE', 'termine' => array( $tag . ' 20:00' ) ),
            array( 'kino' => 'B', 'stadt' => 'Qxspäter', 'land' => 'DE', 'termine' => array( $d( '+20 days' ) . ' 20:00' ) ) ) ) ) ) );
        echo implode( ' ', array( $n( 'Qx Kino', $kino( 'Qx*film', $d( '+1 day' ) ) ), $n( 'Qx Spaet', $kino( 'Qxspaetfilm', $d( '+20 days' ) ) ),
            $n( 'Qx Fest', array( 'event_datum' => $d( '+2 days' ) . ' 18:30', 'event_ort' => 'Halle, Qxstadt' ) ),
            $n( 'Qx Abgesagt', array( 'event_datum' => $d( '+2 days' ), 'event_stand' => 'abgesagt' ) ),
            $n( 'Qx Fern', array( 'event_datum' => $d( '+9 days' ) ) ), $n( 'Qx Neuigkeit &amp; mehr' ) ) );""").split()
    yield ids
    wp_cli(f"foreach ( array( {','.join(ids)} ) as $i ) {{ wp_delete_post( $i, true ); }}")


def test_nur_was_in_dieser_woche_laeuft(wp_cli, woche):
    r = json.loads(wp_cli("$w = tamil_site_woche(); echo wp_json_encode( array( 'w' => $w, 'wa' => tamil_site_woche_text( $w ), 'ig' => tamil_site_woche_text( $w, false, false ) ) );"))
    filme = [z["text"] for z in r["w"]["filme"]]
    assert "Qxfilm: Qxstadt" in filme and not any("Qxspaet" in f for f in filme)
    termine = [z["text"] for z in r["w"]["termine"]]
    assert any(t.endswith("18:30 Uhr: Qx Fest, Halle, Qxstadt") for t in termine) and not any("Abgesagt" in t or "Fern" in t for t in termine)
    assert "Qx Neuigkeit & mehr" in [z["text"] for z in r["w"]["neu"]]
    assert r["wa"].startswith("*Die Woche auf Tamil.de: ") and "*Im Kino*\n• " in r["wa"] and "http" in r["wa"]
    assert "*" not in r["ig"] and "http" not in r["ig"]


def test_seite_nur_fuer_die_redaktion(wp, wp_sitzung):
    r = wp_sitzung.get(wp.url + "/wp-admin/edit.php?page=tamil-woche", timeout=60)
    assert r.status_code == 200 and 'id="tamil-wo-whatsapp"' in r.text and "tamilWeitersagen" in r.text
    assert 'id="tamil-wo-whatsapp"' not in wp.get("/wp-admin/edit.php?page=tamil-woche").text
