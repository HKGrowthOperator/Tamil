"""Bildausschnitt (includes/bildausschnitt.php): gewählter Punkt am Bild, in den Karten und beim Weitersagen."""

import json

import requests


def test_punkt_steht_am_bild_und_nur_gueltig(wp, wp_cli, wp_admin):
    pid, bild = json.loads(wp_cli("""foreach ( get_posts( array( 'numberposts' => 40 ) ) as $p ) { $b = (int) get_post_thumbnail_id( $p );
        if ( $b && wp_attachment_is_image( $b ) && 'eigen' === tamil_bildwahl( $p->ID )['art'] ) { echo wp_json_encode( array( $p->ID, $b ) ); break; } }"""))
    try:
        assert requests.post(f"{wp.url}/?rest_route=/wp/v2/media/{bild}", json={"meta": {"tamil_fokus": "10 90"}}).status_code == 401
        for wert, soll in (("70 20", "70 20"), ("140 20", "100 20"), ("url(x)", "")):
            r = requests.post(f"{wp.url}/?rest_route=/wp/v2/media/{bild}", auth=wp_admin, json={"meta": {"tamil_fokus": wert}})
            assert r.status_code == 200 and r.json()["meta"]["tamil_fokus"] == soll
        requests.post(f"{wp.url}/?rest_route=/wp/v2/media/{bild}", auth=wp_admin, json={"meta": {"tamil_fokus": "70 20"}})
        assert 'style="object-position: 70% 20%"' in wp.get(f"/?p={pid}").text
        assert wp_cli(f"echo tamil_site_weitersagen( get_post( {pid} ) )['fokus'];") == "70 20"
    finally:
        wp_cli(f"delete_post_meta( {bild}, 'tamil_fokus' );")
