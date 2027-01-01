"""Erinnerung an Feste in der Übersicht (includes/feste.php)."""

import json


def test_drei_wochen_vorher_und_nur_ohne_beitrag(wp_cli):
    r = json.loads(wp_cli("""$vor = tamil_site_feste_offen( '2027-01-01' ); $frueh = tamil_site_feste_offen( '2026-12-20' );
        $p = wp_insert_post( array( 'post_title' => 'Qf Pongal in Hamm', 'post_status' => 'draft', 'post_date' => wp_date( 'Y-m-d H:i:s' ) ) ); $mit = tamil_site_feste_offen( '2027-01-01' ); wp_delete_post( $p, true );
        echo wp_json_encode( array( array_keys( $vor ), array_keys( $frueh ), array_keys( $mit ), array_keys( tamil_site_feste_offen( '2027-10-28' ) ), tamil_site_feste_offen( '2027-10-29' ) ) );"""))
    assert r == [["2027-01-15", "2027-01-22"], [], ["2027-01-22"], ["2027-10-28"], []]
