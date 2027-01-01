"""Tamilische Titel bekommen eine lesbare Adresse; vorhandene tamilische Adressen bleiben erreichbar (includes/sprache.php)."""

import json

import requests

WOERTER = {"தமிழ் பொங்கல் விழா": "tamil-pongal-vizha", "தீபாவளி": "deepavali", "வெற்றி": "vetri", "முத்து": "muthu", "அம்மா": "amma",
           "பஞ்சாங்கம்": "panjangam", "கோவில் திருவிழா": "kovil-thiruvizha", "விஜய் in Zürich": "vijay-in-zuerich"}


def test_umschrift(wp_cli):
    r = json.loads(wp_cli("echo wp_json_encode( array_map( static fn( $t ) => sanitize_title( tamil_site_tamil_latein( $t ) ), json_decode( '"
                          + json.dumps(list(WOERTER)) + "', true ) ) );"))
    assert r == list(WOERTER.values())


def test_neuer_beitrag_lesbar_alte_adresse_bleibt(wp, wp_cli):
    nr, name, tag, neu, alt = wp_cli("""$a = wp_insert_post( array( 'post_title' => 'qx பொங்கல் விழா', 'post_status' => 'publish', 'post_content' => 'Text.' ) );
        $t = wp_insert_term( 'qx திருவிழா', 'post_tag' ); $u = wp_insert_term( 'qxalt', 'post_tag', array( 'slug' => rawurlencode( 'வெற்றி' ) ) );
        wp_set_object_terms( $a, array( $t['term_id'], $u['term_id'] ), 'post_tag' );
        echo implode( ' ', array( $a, get_post( $a )->post_name, get_term( $t['term_id'] )->slug, $t['term_id'], $u['term_id'] ) );""").split()
    try:
        assert name == "qx-pongal-vizha" and tag == "qx-thiruvizha"
        assert requests.get(f"{wp.url}/tag/%e0%ae%b5%e0%af%86%e0%ae%b1%e0%af%8d%e0%ae%b1%e0%ae%bf/", timeout=30).status_code == 200
        assert requests.get(f"{wp.url}/tag/{tag}/", timeout=30).status_code == 200
    finally:
        wp_cli(f"wp_delete_post( {nr}, true ); wp_delete_term( {neu}, 'post_tag' ); wp_delete_term( {alt}, 'post_tag' );")
