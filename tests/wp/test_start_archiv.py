"""Startseite: Rubrikblöcke nur aus dem letzten Jahr, Altes unter „Aus dem Archiv“ (inc/queries.php)."""

import json


def test_rubriken_nur_aus_dem_letzten_jahr_und_ab_drei(wp_cli):
    r = json.loads(wp_cli("""delete_transient( tamil_start_schluessel() ); $a = tamil_start_auswahl(); $r = array();
        foreach ( $a['rubriken'] as $s => $ids ) { $r[ $s ] = array_map( static fn( $i ) => get_post_time( 'U', true, $i ) > time() - 367 * DAY_IN_SECONDS, $ids ); } echo wp_json_encode( $r );"""))
    assert all(len(v) >= 3 and all(v) for v in r.values()), r


def test_archiv_ab_vier_alten_mit_haken(wp, wp_cli, wp_sitzung):
    r = json.loads(wp_cli("""$n = static fn( $i, $d ) => wp_insert_post( array( 'post_title' => 'Qar ' . $i, 'post_content' => '<p>x</p>', 'post_status' => 'publish', 'post_date' => $d, 'meta_input' => array( 'archiv' => '1' ) ) );
        $alt = get_posts( array( 'numberposts' => -1, 'fields' => 'ids', 'meta_key' => 'archiv' ) ); foreach ( $alt as $i ) { delete_post_meta( $i, 'archiv' ); }
        $bild = (int) get_post_thumbnail_id( current( array_filter( get_posts( array( 'numberposts' => 30, 'fields' => 'ids', 'meta_key' => '_thumbnail_id' ) ), 'tamil_hero_tauglich' ) ) );
        $ids = array( $n( 1, '2019-01-01 10:00:00' ), $n( 2, '2019-01-02 10:00:00' ), $n( 3, '2019-01-03 10:00:00' ), $n( 4, wp_date( 'Y-m-d H:i:s', time() - DAY_IN_SECONDS ) ) );
        foreach ( $ids as $i ) { set_post_thumbnail( $i, $bild ); }
        $drei = tamil_start_archiv( array() ); $ids[] = $n( 5, '2019-01-05 10:00:00' ); set_post_thumbnail( $ids[4], $bild ); $vier = tamil_start_archiv( array() ); $ohne = tamil_start_archiv( array( $ids[0] ) );
        foreach ( $ids as $i ) { wp_delete_post( $i, true ); } foreach ( $alt as $i ) { update_post_meta( $i, 'archiv', '1' ); } delete_transient( tamil_start_schluessel() );
        echo wp_json_encode( array( $drei, $vier, $ohne, $ids ) );"""))
    ids = r[3]
    assert r[0] == [] and r[2] == [] and sorted(r[1]) == sorted([ids[0], ids[1], ids[2], ids[4]]), "ein neuer Beitrag zählt noch nicht"
    html = wp_sitzung.get(wp.url + "/", timeout=60).text
    if "t-archiv" in html:
        assert html.split('id="t-archiv"')[1].split("</section>")[0].count("<article") == 4


def _mit_neuen(wp_cli, zahl: int) -> dict:
    """Auswahl, wenn nur die ersten `zahl` Beiträge mit Bild neu sind und alles andere von 2019 ist (wie nach dem Umzug)."""
    return json.loads(wp_cli(f"""global $wpdb; delete_transient( tamil_start_schluessel() ); $wpdb->query( 'START TRANSACTION' );
        $jung = tamil_ids_mit_bild( array( 'posts_per_page' => 60 ), array(), {zahl} ); $mods = get_theme_mod( 'tamil_aufmacher_id' ); set_theme_mod( 'tamil_aufmacher_id', 0 );
        $fest = get_option( 'sticky_posts' ); update_option( 'sticky_posts', array() ); add_filter( 'tamil_start_gesetzt', '__return_empty_array', 99 );
        $wpdb->query( "UPDATE $wpdb->posts SET post_date='2019-05-05 10:00:00', post_date_gmt='2019-05-05 08:00:00' WHERE post_type='post' AND post_status='publish'" . ( $jung ? ' AND ID NOT IN (' . implode( ',', $jung ) . ')' : '' ) );
        wp_cache_flush(); $a = tamil_start_auswahl(); $wpdb->query( 'ROLLBACK' ); wp_cache_flush(); set_theme_mod( 'tamil_aufmacher_id', $mods ); update_option( 'sticky_posts', $fest ); delete_transient( tamil_start_schluessel() );
        echo wp_json_encode( array( 'jung' => $jung, 'hero' => $a['hero'], 'top' => tamil_start_top( $a ), 'liste' => $a['liste'], 'rubriken' => $a['rubriken'], 'kritiken' => $a['kritiken'], 'archiv' => array_values( array_filter( array_merge( $a['hero'], tamil_start_top( $a ) ), static fn( $i ) => (bool) get_post_meta( $i, 'archiv', true ) ) ), 'weg' => count( array_filter( $jung, 'tamil_beitrag_vorbei' ) ), 'vorbei' => array_map( 'tamil_beitrag_vorbei', $a['liste'] ) ) );"""))


def test_altes_steht_oben_nie_als_neu(wp_cli):
    """Nach dem Umzug ist fast alles alt: Hero, Top-Meldungen und Liste zeigen nur Neues, die Reihe darunter nur, wenn sie voll ist."""
    for zahl in (3, 6, 9, 16):
        r = _mit_neuen(wp_cli, zahl)
        oben = r["hero"] + r["top"] + r["liste"]
        alt = set(oben) - set(r["jung"])
        # Ein Text fürs Archiv springt nur für einen Beitrag ein, dessen Tag vorbei ist
        assert oben and alt <= set(r["archiv"]) and len(alt) <= r["weg"], (zahl, r)
        assert len(oben) == len(set(oben)) and 1 <= len(r["hero"]) <= 5 and len(r["top"]) in (0, 1, 2, 3, 7), (zahl, r)


def test_ganz_ohne_neues_bleibt_die_startseite_gefuellt(wp_cli):
    r = _mit_neuen(wp_cli, 0)
    assert len(r["hero"]) >= 3 and len(r["top"]) == 7


def test_frisches_ohne_foto_steht_vor_altem_mit_foto(wp_cli):
    """Radar-Beiträge ohne Foto (Gesamtprobe 1.1.2027: oben stand der Oktober): frische gehen vor, im Hero höchstens zwei."""
    r = json.loads(wp_cli("""$fotos = array_slice( array_values( array_filter( tamil_ids( array( 'posts_per_page' => 60 ) ), 'tamil_hero_tauglich' ) ), 0, 9 ); $tag = static fn( $t ) => array( 'post_date' => wp_date( 'Y-m-d H:i:s', time() - $t * DAY_IN_SECONDS ), 'post_date_gmt' => gmdate( 'Y-m-d H:i:s', time() - $t * DAY_IN_SECONDS ) );
        $n = static fn( $t, $d, $b = 0 ) => wp_insert_post( array( 'post_title' => $t, 'post_status' => 'publish', 'meta_input' => $b ? array( '_thumbnail_id' => $b ) : array() ) + $tag( $d ) );
        $neu = array( $n( 'Qs A', 1 ), $n( 'Qs B', 2 ), $n( 'Qs C', 3 ) ); $alt = array( $n( 'Qs D', 40, get_post_thumbnail_id( $fotos[0] ) ), $n( 'Qs E', 50, get_post_thumbnail_id( $fotos[1] ) ) ); $f = $n( 'Qs F', 5, get_post_thumbnail_id( $fotos[2] ) );
        $name = static fn( $l ) => implode( '', array_map( static fn( $i ) => substr( get_the_title( $i ), -1 ), $l ) ); $aus = array( $name( tamil_hero_folge( array_merge( $neu, $alt ) ) ), $name( tamil_hero_folge( array_merge( $neu, array( $f ), $alt ) ) ), $name( tamil_grosses_foto_vorn( array_merge( $neu, $alt ) ) ), $name( tamil_grosses_foto_vorn( $alt ) ), $name( tamil_oben_zeigbar( array_merge( $neu, $alt ) ) ) );
        $viele = array(); for ( $i = 0; $i < 8; $i++ ) { $viele[] = $n( 'Qs G', 4, get_post_thumbnail_id( $fotos[ $i ] ) ); } $aus[] = $name( tamil_oben_zeigbar( array_merge( $neu, $viele ) ) );
        foreach ( array_merge( $neu, $alt, $viele, array( $f ) ) as $i ) { wp_delete_post( $i, true ); } echo wp_json_encode( $aus );"""))
    assert r == ["ABD", "FAB", "ABCDE", "DE", "ABCDE", "G" * 8]


def test_sammelkategorie_ist_keine_rubrik(wp_cli):
    """„Uncategorized“ steht nirgends; ein Beitrag ohne Rubrik zeigt nur sein Datum."""
    r = json.loads(wp_cli("""$p = wp_insert_post( array( 'post_title' => 'Qr ohne Rubrik', 'post_status' => 'publish', 'post_content' => 'x' ) ); $t = get_term_by( 'slug', 'uncategorized', 'category' );
        $t = $t ? $t->term_id : wp_insert_term( 'Uncategorized', 'category', array( 'slug' => 'uncategorized' ) )['term_id']; wp_set_post_categories( $p, array( $t ) ); $k = tamil_hauptkategorie( $p ); $h = tamil_anr_imbild( $p ); wp_delete_post( $p, true );
        echo wp_json_encode( array( $k, str_contains( $h, 'ncategorized' ), str_contains( $h, 'Qr ohne Rubrik' ) ) );"""))
    assert r == [None, False, True]


def test_kritiken_solange_rubrikbloecke_fehlen(wp_cli):
    """Nach dem Umzug gibt es kaum Rubrikblöcke: dort stehen die Kritiken. Mit genug Neuem verschwinden sie wieder."""
    r = _mit_neuen(wp_cli, 9)
    if len(r["rubriken"]) < 2:
        assert len(r["kritiken"]) in (3, 4) and not set(r["kritiken"]) & set(r["hero"] + r["top"] + r["liste"])
    voll = json.loads(wp_cli("delete_transient( tamil_start_schluessel() ); $a = tamil_start_auswahl(); echo wp_json_encode( array( count( $a['rubriken'] ), $a['kritiken'] ) );"))
    assert voll[0] < 2 or voll[1] == []


def test_liste_neueste_stellt_vergangenes_ans_ende(wp_cli):
    v = _mit_neuen(wp_cli, 40)["vorbei"]
    assert v == sorted(v), "erst Aktuelles, dann vorbei gegangene Ankündigungen"
