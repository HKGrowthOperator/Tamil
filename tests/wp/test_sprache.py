"""Die Website ist deutsch, auch ohne Sprachpaket und mit englisch eingestelltem WordPress (includes/sprache.php)."""

import json


def test_englische_einstellung_wird_deutsch_deutsche_varianten_bleiben(wp_cli):
    r = json.loads(wp_cli("""$aus = array_map( 'tamil_site_sprache', array( 'en_US', '', 'de_DE', 'de_AT', 'de_DE_formal' ) );
        switch_to_locale( 'en_US' ); $aus[] = get_locale(); restore_previous_locale(); echo wp_json_encode( $aus );"""))
    assert r == ["de_DE", "de_DE", "de_DE", "de_AT", "de_DE_formal", "en_US"]


def test_ohne_sprachpaket_deutsche_daten_zahlen_und_adressen(wp_cli):
    r = json.loads(wp_cli("""add_filter( 'locale', static fn() => 'de_XX', 2 ); // gibt es nicht: wie ein fehlendes Sprachpaket
        global $wp_locale; $wp_locale = new WP_Locale(); tamil_site_sprache_ersatz();
        echo wp_json_encode( array( wp_date( 'l, j. F Y', 1804338000 ), number_format_i18n( 1234.5, 1 ), sanitize_title( 'Läuft in Köln', '', 'save' ),
          translate( 'Page not found' ), translate( 'Settings' ) ) );"""))
    assert r[0].split(", ")[0] in {"Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"} and "März" in r[0], r
    assert r[1] == "1.234,5" and r[2] == "laeuft-in-koeln" and r[3] == "Seite nicht gefunden"


def test_seite_meldet_sich_als_deutsch(wp):
    seite = wp.get("/").text
    assert '<html lang="de' in seite and 'og:locale" content="de_' in seite
