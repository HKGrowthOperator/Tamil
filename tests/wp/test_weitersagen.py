"""Seite „Weitersagen“ (includes/weitersagen.php): Texte aus dem Beitrag, nichts erfunden, nur mit Recht am Beitrag."""

import json


def test_hashtags(wp_cli):
    r = json.loads(wp_cli("echo wp_json_encode( array_map( 'tamil_site_hashtag', array( 'Tamil Nadu', 'sri-lanka', 'A. R. Rahman', '2026', 'Köln &amp; Bonn', 'தமிழ்' ) ) );"))
    assert r == ["#TamilNadu", "#SriLanka", "#ARRahman", "", "#KölnBonn", "#தமிழ்"]


def test_texte_aus_dem_beitrag(wp_cli):
    w = json.loads(wp_cli("""$id = wp_insert_post( array( 'post_title' => 'Testfall *Fest* & mehr', 'post_content' => 'x', 'post_status' => 'draft', 'tags_input' => array( 'Basel', 'Live Musik' ),
            'meta_input' => array( 'standfirst' => 'Ein Satz.', 'event_datum' => '2027-10-24 18:00', 'event_ort' => 'Basel' ) ) );
        $w = tamil_site_weitersagen( get_post( $id ) ); wp_delete_post( $id, true ); echo wp_json_encode( $w );"""))
    teile = w["whatsapp"].split("\n\n")
    assert teile[0] == "*Testfall Fest & mehr*" and "24. Oktober 2027" in teile[1] and teile[1].endswith("Basel")
    assert teile[2] == "Ein Satz." and teile[3].startswith("http") and len(teile) == 4
    assert w["instagram"].endswith("#Tamil #Basel #LiveMusik") and "http" not in w["instagram"]
    assert w["bild"] == "" and w["nachweis"] == "" and "noch nicht veröffentlicht" in w["hinweis"]


def test_seite_zeigt_texte_und_bildflaechen(wp, wp_cli, wp_sitzung):
    pid = wp_cli("echo get_posts( array( 'numberposts' => 1, 'fields' => 'ids', 'meta_key' => '_thumbnail_id' ) )[0];")
    r = wp_sitzung.get(wp.url + f"/wp-admin/edit.php?page=tamil-weitersagen&beitrag={pid}", timeout=60)
    assert r.status_code == 200 and 'id="tamil-ws-whatsapp"' in r.text and r.text.count("<canvas") == 2
    assert "tamilWeitersagen" in r.text
    assert 'id="tamil-ws-whatsapp"' not in wp.get(f"/wp-admin/edit.php?page=tamil-weitersagen&beitrag={pid}").text


def test_ohne_foto_trotzdem_bilder(wp, wp_cli, wp_sitzung):
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Drei Tote nach Unfall bei Jaffna', 'post_content' => 'x', 'post_status' => 'draft' ) );").strip()
    try:
        r = wp_sitzung.get(wp.url + f"/wp-admin/edit.php?page=tamil-weitersagen&beitrag={pid}", timeout=60)
        assert r.text.count("<canvas") == 2 and '"bild":""' in r.text and '"farbe":"#000000"' in r.text
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")
