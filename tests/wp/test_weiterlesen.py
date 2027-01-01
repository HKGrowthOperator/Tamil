"""„Weiterlesen“ unter dem Artikel (Theme inc/queries.php, tamil_related)."""

import json


def test_gleiches_schlagwort_vor_rubrik_ohne_vergangene_termine(wp_cli):
    r = json.loads(wp_cli("""$neu = static function ( $titel, $tag, $datum, $termin = '' ) {
            $id = wp_insert_post( array( 'post_title' => $titel, 'post_content' => 'x', 'post_status' => 'publish', 'post_date' => $datum ) );
            wp_set_post_tags( $id, $tag );
            if ( $termin ) { update_post_meta( $id, 'event_datum', $termin ); }
            return $id;
        };
        $a = $neu( 'Testfall A', 'Testmarke-W,Testmarke-V', '2026-12-01 10:00:00' );
        $b = $neu( 'Testfall B', 'Testmarke-W', '2024-01-01 10:00:00' );
        $c = $neu( 'Testfall C', 'Testmarke-W', '2026-12-02 10:00:00', '2026-12-03' );
        $d = $neu( 'Testfall D', 'Testmarke-V', '2023-01-01 10:00:00' );
        $r = tamil_related( $a, 4 );
        foreach ( array( $a, $b, $c, $d ) as $id ) { wp_delete_post( $id, true ); }
        foreach ( array( 'Testmarke-W', 'Testmarke-V' ) as $t ) { wp_delete_term( get_term_by( 'name', $t, 'post_tag' )->term_id, 'post_tag' ); }
        echo wp_json_encode( array( 'r' => $r, 'a' => $a, 'b' => $b, 'c' => $c, 'd' => $d ) );"""))
    assert r["r"][:2] == [r["d"], r["b"]]  # seltenere gemeinsame Marke zuerst
    assert len(r["r"]) == 4 == len(set(r["r"]))
    assert r["a"] not in r["r"] and r["c"] not in r["r"]


def test_themenseite_ohne_vorsatz_und_mit_zahl(wp, wp_cli):
    pid = wp_cli("$id = wp_insert_post( array( 'post_title' => 'Testfall Thema', 'post_content' => 'x', 'post_status' => 'publish' ) );"
                 " wp_set_post_tags( $id, 'Qxthema' ); echo $id;")
    try:
        html = wp.get("/tag/qxthema/").text
        assert '<h1 class="seitenkopf__titel">Qxthema</h1>' in html and "1 Beitrag zum Thema Qxthema" in html
    finally:
        wp_cli(f"wp_delete_post( {pid}, true ); wp_delete_term( get_term_by( 'slug', 'qxthema', 'post_tag' )->term_id, 'post_tag' );")


def test_vergangener_termin_sagt_es_im_kopf(wp, wp_cli):
    """Wer über die Suche auf einen alten Termin kommt, sieht es sofort und findet die kommenden."""
    ids = json.loads(wp_cli("""$neu = static function ( $titel, $tage ) {
            $id = wp_insert_post( array( 'post_title' => $titel, 'post_content' => 'x', 'post_status' => 'publish' ) );
            update_post_meta( $id, 'event_datum', gmdate( 'Y-m-d', time() + $tage * DAY_IN_SECONDS ) );
            return $id;
        };
        echo wp_json_encode( array( $neu( 'Testfall alter Termin', -9 ), $neu( 'Testfall neuer Termin', 9 ) ) );"""))
    try:
        alt, neu = (wp.get(f"/?p={i}").text for i in ids)
        assert "Dieser Termin ist vorbei." in alt.split("</header>")[1] and "Was als Nächstes ansteht" in alt
        assert "artikel__vorbei" not in neu
    finally:
        wp_cli(f"foreach ( array( {ids[0]}, {ids[1]} ) as $id ) {{ wp_delete_post( $id, true ); }}")


def test_film_mit_vergangener_spielzeit_verweist_auf_laufende(wp, wp_cli):
    url = wp_cli("foreach ( get_posts( array( 'category_name' => 'kino', 'numberposts' => 50 ) ) as $p ) {"
                 " $f = tamil_kino_film( $p->ID );"
                 " if ( $f && $f['bis'] < current_time( 'Y-m-d' ) ) { echo wp_make_link_relative( get_permalink( $p ) ); break; } }").strip()
    assert url, "Testdaten: kein Film mit vergangener Spielzeit"
    html = wp.get(url).text
    assert "Diese Spielzeit ist vorbei." in html and "Was jetzt im Kino läuft" in html
