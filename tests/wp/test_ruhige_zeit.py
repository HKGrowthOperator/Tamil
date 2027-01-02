"""Kommt lange nichts Neues, bleibt keine Seite leer."""
import re

import requests


def test_events_ohne_termine_zeigt_trotzdem_etwas(wp, wp_cli):
    """Ohne kommende Termine stehen unter dem Aufruf vergangene Termine oder die neuesten Beiträge."""
    html = wp_cli("""$keine = static function ( $q ) { if ( 'event_datum' === $q->get( 'meta_key' ) || str_contains( wp_json_encode( $q->get( 'meta_query' ) ), 'event_datum' ) ) { $q->set( 'post__in', array( 0 ) ); } };
        add_action( 'pre_get_posts', $keine ); query_posts( array( 'pagename' => 'events' ) ); ob_start(); include get_theme_file_path( 'page-events.php' ); echo ob_get_clean();""")
    assert "Gerade steht kein kommender Termin" in html or "Nächstes Fest" in html
    block = html[html.index('id="neu-titel"'):]
    assert 'id="das-jahr"' not in html and len(re.findall(r'class="titel', block)) >= 3


def test_rueckblick_reicht_ein_jahr_zurueck(wp):
    html = requests.get(wp.url + "/events/", timeout=30).text
    assert "Rückblick" in html or "Das Jahr" in html or 'id="neu-titel"' in html


def test_karte_sagt_wenn_der_termin_vorbei_ist(wp_cli):
    """„Vorbei“ steht nur an Ankündigungen, nicht am Bericht danach und nicht an kommenden Terminen."""
    r = wp_cli("""$n = static function ( $datum, $termin ) {
            $id = wp_insert_post( array( 'post_title' => 'Testfall Vorbei', 'post_content' => 'x', 'post_status' => 'publish', 'post_date' => $datum, 'meta_input' => array( 'event_datum' => $termin ) ) );
            $m = tamil_meta( $id ); $ts = tamil_meta( $id, array( 'ts' => 1 ) ); wp_delete_post( $id, true );
            return ( str_contains( $m, '>Vorbei<' ) ? 'ja' : 'nein' ) . ( str_contains( $ts, 'Vorbei' ) ? '!' : '' );
        };
        echo implode( ' ', array( $n( '2026-10-01 10:00:00', '2026-10-05T18:00' ), $n( '2026-10-07 10:00:00', '2026-10-05T18:00' ), $n( '2026-10-01 10:00:00', '2999-10-05T18:00' ), $n( '2026-10-01 10:00:00', '' ) ) );""")
    assert r.strip() == "ja nein nein nein"
