"""Plakate und Flyer bekommen unter dem Titel einen dunkleren Verlauf (Theme, inc/bildunruhe.php), ruhige Fotos nicht."""

import json


def test_flyer_ist_unruhig_portraet_nicht(wp_cli):
    flyer, ruhig, kaputt = json.loads(wp_cli("""
        $ordner = get_temp_dir();
        $flyer  = imagecreatetruecolor( 480, 270 );
        $ruhig  = imagecreatetruecolor( 480, 270 );
        for ( $x = 0; $x < 480; $x += 12 ) { imagefilledrectangle( $flyer, $x, 0, $x + 5, 269, 0xFFFFFF ); }
        for ( $x = 0; $x < 480; $x++ ) { $g = intdiv( $x, 4 ); imagefilledrectangle( $ruhig, $x, 0, $x, 269, $g << 16 | $g << 8 | $g ); }
        imagepng( $flyer, $ordner . 'unruhe-a.png' ); imagepng( $ruhig, $ordner . 'unruhe-b.png' ); file_put_contents( $ordner . 'unruhe-c.png', 'kein Bild' );
        $aus = array_map( static fn( $d ) => tamil_bild_kanten( $ordner . 'unruhe-' . $d . '.png' ), array( 'a', 'b', 'c' ) );
        array_map( static fn( $d ) => unlink( $ordner . 'unruhe-' . $d . '.png' ), array( 'a', 'b', 'c' ) );
        echo wp_json_encode( array( $aus[0] >= TAMIL_UNRUHIG_AB, $aus[1], $aus[2] ) );"""))
    assert flyer is True and ruhig < 1 and kaputt is None


def test_klasse_am_bild_und_neu_gemessen(wp, wp_cli):
    pid, bild = json.loads(wp_cli("""foreach ( get_posts( array( 'numberposts' => 40 ) ) as $p ) { $w = tamil_bildwahl( $p->ID );
        if ( 'eigen' === $w['art'] && $w['id'] && in_category( 'news', $p ) ) { echo wp_json_encode( array( $p->ID, (int) $w['id'] ) ); break; } }"""))
    try:
        for wert, da in (("25", True), ("3.1", False)):
            wp_cli(f"update_post_meta( {bild}, '_tamil_unruhe', '{wert}' );")
            assert ("bild--unruhig" in wp_cli(f"echo tamil_bild( {pid} );")) is da
        assert wp_cli(f"""wp_update_attachment_metadata( {bild}, wp_get_attachment_metadata( {bild} ) );
            echo (int) metadata_exists( 'post', {bild}, '_tamil_unruhe' );""") == "0"
    finally:
        wp_cli(f"delete_post_meta( {bild}, '_tamil_unruhe' );")
