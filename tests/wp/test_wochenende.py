"""/wochenende/ (Theme, inc/wochenende.php): Freitag bis Sonntag aus Terminen und Kinolisten."""

import json

import requests


def _json(wp_cli, code: str):
    return json.loads(wp_cli(code))


def test_tage(wp_cli):
    r = _json(wp_cli, "echo wp_json_encode( array_map( 'tamil_wochenende_tage', array( '2026-12-28', '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03' ) ) );")
    ganz = ["2027-01-01", "2027-01-02", "2027-01-03"]
    assert r == [ganz, ganz, ganz, ganz[1:], ganz[2:]], "über den Jahreswechsel; am Samstag kein Freitag mehr"


def test_programm_je_tag(wp_cli):
    """Ein Termin über zwei Tage steht an beiden; Abgesagtes fehlt; ein Kino zeigt nur die Zeiten des Tages."""
    r = _json(wp_cli, """$tage = tamil_wochenende_tage( wp_date( 'Y-m-d', time() + 7 * DAY_IN_SECONDS ) ); if ( count( $tage ) < 3 ) { $tage = tamil_wochenende_tage( wp_date( 'Y-m-d', time() + 10 * DAY_IN_SECONDS ) ); }
        $n = static fn( $t, $m ) => wp_insert_post( array( 'post_title' => $t, 'post_status' => 'publish', 'meta_input' => $m ) );
        $fest = $n( 'Qw Fest', array( 'event_datum' => $tage[0] . ' 18:00', 'event_ende' => $tage[1] . ' 22:00', 'event_ort' => 'Hamm' ) );
        $ab = $n( 'Qw Abgesagt', array( 'event_datum' => $tage[1] . ' 18:00', 'event_stand' => 'abgesagt' ) );
        $k = $n( 'Qw Film', array( 'kino_fakten' => wp_slash( wp_json_encode( array( 'film' => 'Qw Film', 'kinos' => array( array( 'kino' => 'A', 'stadt' => 'Bonn', 'land' => 'DE', 'termine' => array( $tage[1] . ' 19:00', $tage[2] . ' 20:00' ) ), array( 'kino' => 'B', 'stadt' => 'Wien', 'land' => 'AT', 'termine' => array( $tage[2] . ' 17:00' ) ) ) ) ) ) ) );
        do_action( 'clean_post_cache', $k, get_post( $k ) ); $p = tamil_wochenende_programm( $tage ); $r = array();
        foreach ( $tage as $t ) { $f = array_values( array_filter( $p[ $t ]['filme'] ?? array(), static fn( $x ) => 'Qw Film' === $x['film'] ) ); $r[] = array( in_array( $fest, $p[ $t ]['termine'] ?? array(), true ), in_array( $ab, $p[ $t ]['termine'] ?? array(), true ), $f ? array_map( static fn( $x ) => array( $x['kino'], count( $x['termine'] ) ), $f[0]['fakten']['kinos'] ) : array() ); }
        foreach ( array( $fest, $ab, $k ) as $i ) { wp_delete_post( $i, true ); } echo wp_json_encode( $r );""")
    assert r == [[True, False, []], [True, False, [["A", 1]]], [False, False, [["A", 1], ["B", 1]]]]


def test_seite_ist_nie_leer(wp):
    r = requests.get(wp.url + "/wochenende/", timeout=60)
    assert r.status_code == 200 and "<title>Dieses Wochenende" in r.text
    assert 'id="tag-' in r.text or 'id="t-danach"' in r.text or 'id="neu-titel"' in r.text
    assert ("noindex" in r.text.split("</head>")[0]) is ('id="tag-' not in r.text) or "noindex" in requests.get(wp.url + "/", timeout=60).text.split("</head>")[0]
    assert "Dieses Wochenende" not in requests.get(wp.url + "/?tamil_eigene=wochenende", timeout=60).text.split("</title>")[0]
    assert requests.get(wp.url + "/wochenende/x/", timeout=60).status_code == 404
