"""Termin aus dem Text erkennen (includes/termin-erkennen.php): Vorschlag in der Prüfliste, „Weiterlesen“ ohne Vergangenes."""

import json

FAELLE = [
    ("Basel lädt am 24. Oktober zum Fest", ["2026-10-24", ""]),
    ("Am Samstag, 24. Oktober, um 15 Uhr öffnet die Schule", ["2026-10-24T15:00", ""]),
    ("Am 24. Oktober um 15 Uhr", ["2026-10-24T15:00", ""]),
    ("Beginn: 24.10.2026, 19:30 Uhr", ["2026-10-24T19:30", ""]),
    ("vom 9. bis 11. Mai 2027 in Hamm", ["2027-05-09", "2027-05-11"]),
    ("am 5. Jänner in Wien", ["2027-01-05", ""]),
    ("Pongal am 14.1. in Köln", ["2027-01-14", ""]),
    ("<p>Schon am 3. Mai 2024 war es so weit, wieder am&nbsp;7. November.</p>", ["2026-11-07", ""]),
    ("Der 31. Februar, 12.000 Gäste, Version 3.16.0, Platz 1. Maibaum", None),
    ("Anirudh kommt nach Deutschland", None),
]


def test_schreibweisen(wp_cli):
    texte = json.dumps([f[0] for f in FAELLE]).replace("\\", "\\\\").replace("'", "\\'")
    r = json.loads(wp_cli(f"echo wp_json_encode( array_map( static fn( $t ) => tamil_site_termin_erkennen( $t, '2026-10-18' ), json_decode( '{texte}', true ) ) );"))
    assert [[x["beginn"], x["ende"]] if x else None for x in r] == [f[1] for f in FAELLE]


def test_pruefliste_schlaegt_vor_und_weiterlesen_laesst_vergangenes_weg(wp_cli):
    r = json.loads(wp_cli("""$events = (int) get_term_by( 'slug', 'events', 'category' )->term_id; $ids = array();
        $gestern = current_datetime()->modify( '-2 days' ); $morgen = current_datetime()->modify( '+2 days' );
        foreach ( array( 'alt' => $gestern, 'neu' => $morgen ) as $n => $d ) {
          $ids[ $n ] = wp_insert_post( array( 'post_title' => "Erkennen qx $n am " . $d->format( 'j.n.Y' ) . ' in Hamm', 'post_status' => 'publish', 'post_content' => 'x',
            'post_date' => current_datetime()->modify( '-5 days' )->format( 'Y-m-d H:i:s' ), 'post_category' => array( $events ), 'tags_input' => array( 'Erkennprobe qx' ) ) ); }
        $mitte = wp_insert_post( array( 'post_title' => 'Erkennen qx', 'post_status' => 'publish', 'post_content' => 'x', 'tags_input' => array( 'Erkennprobe qx' ) ) );
        $weiter = tamil_related( $mitte ); $p = array_column( tamil_site_pruefung( tamil_site_pruefung_angaben( get_post( $ids['neu'] ) ) ), 'termin' );
        $aus = array( in_array( $ids['alt'], $weiter, true ), in_array( $ids['neu'], $weiter, true ), $p[0]['event_datum'] ?? '', $morgen->format( 'Y-m-d' ) . 'T00:00' );
        foreach ( array( $mitte, ...array_values( $ids ) ) as $id ) { wp_delete_post( $id, true ); } wp_delete_term( get_term_by( 'name', 'Erkennprobe qx', 'post_tag' )->term_id, 'post_tag' );
        echo wp_json_encode( $aus );"""))
    assert r[:2] == [False, True] and r[2] == r[3]


def test_startseite_stellt_vergangenes_nach_hinten(wp_cli):
    r = json.loads(wp_cli("""$ids = array(); $tage = array( array( 'kino', 20 ), array( 'kino', 3 ), array( 'events', 3 ), array( 'news', 20 ) );
        foreach ( $tage as $i => $t ) { $ids[] = wp_insert_post( array( 'post_title' => "Hinten qx $i am " . current_datetime()->modify( "-{$t[1]} days" )->format( 'j.n.Y' ), 'post_status' => 'publish', 'post_content' => 'x',
          'post_date' => current_datetime()->modify( '-30 days' )->format( 'Y-m-d H:i:s' ), 'post_category' => array( (int) get_term_by( 'slug', $t[0], 'category' )->term_id ) ) ); }
        $sortiert = array_map( static fn( $id ) => array_search( $id, $ids, true ), tamil_vorbei_ans_ende( $ids ) );
        foreach ( $ids as $id ) { wp_delete_post( $id, true ); } echo wp_json_encode( $sortiert );"""))
    assert r == [1, 3, 0, 2]
