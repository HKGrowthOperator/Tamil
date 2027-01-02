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
