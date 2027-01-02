"""Vergangenes steht nie als neu oder groß da: Zeile „Neu“, Aufmacher, Termine ohne Datum; dazu „Zum Rezept“ und Feste."""

import json

import pytest


def test_ohne_neues_steht_archiv_vor_vergangenem(wp_cli):
    """Ruhige Woche: Nur Beiträge, deren Tag vorbei ist. Oben stehen Texte fürs Archiv, auch in der Zeile „Neu“ kein Vergangenes."""
    r = json.loads(wp_cli("""global $wpdb; $wpdb->query( 'START TRANSACTION' );
        $alle = tamil_ids_mit_bild( array( 'posts_per_page' => 30 ) ); $foto = array_values( array_filter( $alle, 'tamil_hero_tauglich' ) ); $archiv = array_slice( $foto, 0, 6 ); $rest = array_slice( array_values( array_diff( $alle, $archiv ) ), 0, 4 );
        $wpdb->query( "UPDATE {$wpdb->posts} SET post_status = 'draft' WHERE post_type = 'post'" );
        foreach ( $archiv as $i ) { $wpdb->update( $wpdb->posts, array( 'post_status' => 'publish', 'post_date' => '2023-05-01 10:00:00', 'post_date_gmt' => '2023-05-01 08:00:00' ), array( 'ID' => $i ) ); update_post_meta( $i, 'archiv', '1' ); delete_post_meta( $i, 'event_datum' ); }
        $tag = gmdate( 'Y-m-d H:i:s', time() - 5 * DAY_IN_SECONDS );
        foreach ( $rest as $i ) { $wpdb->update( $wpdb->posts, array( 'post_status' => 'publish', 'post_date' => $tag, 'post_date_gmt' => $tag ), array( 'ID' => $i ) ); update_post_meta( $i, 'event_datum', gmdate( 'Y-m-d', time() - 2 * DAY_IN_SECONDS ) . 'T19:00' ); delete_post_meta( $i, 'event_ende' ); delete_post_meta( $i, 'archiv' ); }
        $mods = get_theme_mod( 'tamil_aufmacher_id' ); set_theme_mod( 'tamil_aufmacher_id', 0 ); update_option( 'sticky_posts', array() ); add_filter( 'tamil_start_gesetzt', '__return_empty_array', 99 );
        wp_cache_flush(); delete_transient( tamil_start_schluessel() ); delete_transient( 'tamil_kopf_neu' );
        $a = tamil_start_auswahl(); $neu = tamil_kopf_neu(); $wpdb->query( 'ROLLBACK' ); wp_cache_flush(); tamil_flush_auswahl();
        echo wp_json_encode( array( 'archiv' => $archiv, 'vorbei' => $rest, 'lead' => $a['lead'], 'hero' => $a['hero'], 'neben' => $a['neben'], 'neu' => $neu ) );"""))
    assert r["lead"] in r["archiv"]
    assert not set(r["hero"]) & set(r["vorbei"]), r
    assert r["neben"][0] in r["archiv"], r
    assert not set(r["neu"]) & set(r["vorbei"]), r


@pytest.mark.parametrize(
    ("rubrik", "tage", "meta", "titel", "vorbei"),
    [
        ("kino", 70, {"ticket_url": "https://example.com/k"}, "Qv Spätvorstellung in Uzwil", True),
        ("kino", 50, {"ticket_url": "https://example.com/k"}, "Qv Spätvorstellung in Uzwil", False),
        ("kino", 70, {}, "Qv Regisseur im Gespräch", False),
        ("events", 70, {"event_ort": "Halle, Köln"}, "Qv Abend der Trommeln", True),
        ("events", 70, {}, "Qv Rückblick auf das Fest", False),
        ("news", 70, {"ticket_url": "https://example.com/k"}, "Qv Meldung", False),
    ],
)
def test_termin_ohne_tag_gilt_nach_60_tagen_als_vorbei(wp_cli, rubrik, tage, meta, titel, vorbei):
    aus = wp_cli(f"""$id = wp_insert_post( array( 'post_title' => '{titel}', 'post_content' => '<p>x</p>', 'post_status' => 'publish', 'post_date' => wp_date( 'Y-m-d H:i:s', time() - {tage} * DAY_IN_SECONDS ), 'post_category' => array( (int) get_category_by_slug( '{rubrik}' )->term_id ) ) );
        foreach ( json_decode( '{json.dumps(meta)}', true ) as $k => $v ) {{ update_post_meta( $id, $k, $v ); }} echo tamil_beitrag_vorbei( $id ) ? 'ja' : 'nein'; wp_delete_post( $id, true );""")
    assert aus.strip().endswith("ja" if vorbei else "nein")


def test_altes_aus_dem_kino_steht_nicht_mehr_oben(wp_cli):
    """„läuft auch in der neuen Woche“ ohne Tag, Ort und Karten: nach 60 Tagen nicht mehr groß, Kritiken und Archivtexte schon."""
    aus = wp_cli("""$k = (int) get_category_by_slug( 'kino' )->term_id; $n = static fn( $t, $m = array() ) => wp_insert_post( array( 'post_title' => 'Qv Film', 'post_content' => '<p>x</p>', 'post_status' => 'publish', 'post_date' => wp_date( 'Y-m-d H:i:s', time() - $t * DAY_IN_SECONDS ), 'post_category' => array( $k ), 'meta_input' => $m ) );
        foreach ( array( $n( 50 ), $n( 70 ), $n( 70, array( 'archiv' => '1' ) ) ) as $i ) { echo tamil_ueberholt( $i ) ? 'j' : 'n'; wp_delete_post( $i, true ); }""")
    assert aus.strip().endswith("njn")


def test_artikel_sagt_dass_der_termin_vorbei_ist(wp, wp_cli):
    """Die Karte zeigt „Vorbei“, dann sagt es auch der Artikel (Uzwil, Gegenlesen 5)."""
    r = json.loads(wp_cli("""$id = wp_insert_post( array( 'post_title' => 'Qv Spätvorstellung', 'post_content' => '<p>x</p>', 'post_status' => 'publish', 'post_date' => wp_date( 'Y-m-d H:i:s', time() - 70 * DAY_IN_SECONDS ), 'post_category' => array( (int) get_category_by_slug( 'kino' )->term_id ), 'meta_input' => array( 'ticket_url' => 'https://example.com/k' ) ) ); echo wp_json_encode( array( $id, get_permalink( $id ) ) );"""))
    try:
        assert "Diese Spielzeit ist vorbei." in wp.get(r[1].replace(wp.url, "")).text
    finally:
        wp_cli(f"wp_delete_post( {r[0]}, true );")


def test_pruefliste_meldet_ticketlink_ohne_tag(wp_cli):
    r = json.loads(wp_cli("""$id = wp_insert_post( array( 'post_title' => 'Qv Film', 'post_content' => '<p>x</p>', 'post_status' => 'draft', 'post_category' => array( (int) get_category_by_slug( 'kino' )->term_id ), 'meta_input' => array( 'ticket_url' => 'https://example.com/k' ) ) );
        echo wp_json_encode( array_column( tamil_site_pruefung( tamil_site_pruefung_angaben( get_post( $id ) ) ), 'kurz' ) ); wp_delete_post( $id, true );"""))
    assert "Termin" in r


def test_zum_rezept_springt_zu_den_zutaten(wp, wp_cli):
    r = json.loads(wp_cli("""$k = (int) get_category_by_slug( 'kueche' )->term_id; $t = '<p>Geschichte.</p><h2>Zutaten</h2><ul><li>200 g Reis</li><li>1 TL Salz</li></ul><h2>Zubereitung</h2><p>Kochen.</p>';
        $n = static fn( $c ) => wp_insert_post( array( 'post_title' => 'Qv Reis', 'post_content' => $c, 'post_status' => 'publish', 'post_category' => array( $k ) ) ); $a = $n( $t ); $b = $n( '<p>Nur eine Geschichte.</p>' );
        echo wp_json_encode( array( $a, $b, get_permalink( $a ), get_permalink( $b ) ) );"""))
    try:
        mit, ohne = (wp.get(u.replace(wp.url, "")).text for u in r[2:])
        assert 'href="#rezept"' in mit and mit.count('id="rezept"') == 1
        assert "#rezept" not in ohne.split("<main")[1]
    finally:
        wp_cli(f"wp_delete_post( {r[0]}, true ); wp_delete_post( {r[1]}, true );")


def test_fest_verlinkt_den_eigenen_beitrag_einmal(wp, wp_cli):
    r = json.loads(wp_cli("$id = wp_insert_post( array( 'post_title' => 'Qv Thaipusam in Hamm', 'post_content' => '<p>x</p>', 'post_status' => 'publish' ) ); echo wp_json_encode( array( $id, get_permalink( $id ) ) );"))
    try:
        html = wp.get("/feste/").text.split("<main")[1]
        assert html.split('class="feste"')[1].split("feste-dazu")[0].count(r[1]) == 1
        assert html.count(r[1]) == 1
    finally:
        wp_cli(f"wp_delete_post( {r[0]}, true );")
