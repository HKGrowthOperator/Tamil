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
