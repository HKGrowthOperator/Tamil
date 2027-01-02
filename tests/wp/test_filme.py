"""Beiträge zum selben Film (Theme inc/filme.php): wo er läuft, unsere Kritik, „Weiterlesen“."""

import json

import pytest
import requests


@pytest.fixture
def film(wp_cli):
    ids = json.loads(wp_cli("""$neu = static function ( $titel, $meta = array(), $rubrik = 'kino', $vor = 1 ) { $p = wp_insert_post( array( 'post_title' => $titel, 'post_content' => '<p>x</p>', 'post_status' => 'publish', 'post_date' => wp_date( 'Y-m-d H:i:s', time() - $vor * DAY_IN_SECONDS ) ) );
            wp_set_post_categories( $p, array( get_category_by_slug( $rubrik )->term_id ) ); foreach ( $meta as $k => $v ) { update_post_meta( $p, $k, $v ); } return $p; };
        $liste = static fn( $tage ) => wp_json_encode( array( 'film' => 'Qwfilm 7', 'kinos' => array( array( 'kino' => 'A', 'stadt' => 'Hamm', 'land' => 'DE', 'termine' => array( wp_date( 'Y-m-d', time() + $tage * DAY_IN_SECONDS ) . ' 20:00' ) ) ) ) );
        $r = array( 'liste' => $neu( '„Qwfilm 7“ im Kino', array( 'kino_fakten' => $liste( 3 ) ) ), 'alt' => $neu( 'Qwfilm 7: Kinos im Herbst', array( 'kino_fakten' => $liste( -30 ) ), 'kino', 40 ),
            'kritik' => $neu( '„Qwfilm 7“ – Kritik', array( 'kritik_note' => '8.5' ), 'kino', 2 ), 'news' => $neu( 'Qwfilm 7 bricht Rekorde', array(), 'entertainment', 3 ),
            'fremd' => $neu( '„Qwfilm 70“ startet', array(), 'kino', 1 ), 'politik' => $neu( 'Streit um „Qwfilm 7“', array(), 'news', 1 ) );
        tamil_flush_auswahl(); echo wp_json_encode( $r );"""))
    yield ids
    wp_cli(f"foreach ( {list(ids.values())} as $p ) {{ wp_delete_post( $p, true ); }} tamil_flush_auswahl();")


def test_hinweis_je_art(wp_cli, film):
    r = json.loads(wp_cli("$a = array(); foreach ( json_decode( '" + json.dumps(film) + "', true ) as $k => $p ) { $a[ $k ] = array( wp_strip_all_tags( tamil_film_hinweis( $p ) ), tamil_film_beitraege( $p ) ); } echo wp_json_encode( $a );"))
    assert "„Qwfilm 7“ läuft ab" in r["news"][0] and "in 1 Kino." in r["news"][0] and "Spielorte und Zeiten" in r["kritik"][0]
    assert "Unsere Wertung: 8,5 von 10." in r["liste"][0] and "läuft" not in r["liste"][0]
    assert "Wertung" not in r["kritik"][0], "die Kritik verweist nicht auf sich"
    assert r["fremd"] == ["", []] and r["politik"] == ["", []], "anderer Film, andere Rubrik"
    assert r["kritik"][1] == [film["liste"], film["news"]], "neueste zuerst, abgelaufene Liste fehlt"
    assert r["news"][1] == [film["liste"], film["kritik"]], "ohne Anführungszeichen hilft die laufende Liste"


def test_steht_im_artikel_und_vorn_in_weiterlesen(wp, wp_cli, film):
    html = wp.get(f"/?p={film['kritik']}").text
    assert "Spielorte und Zeiten" in html.split("</header>")[1]
    assert json.loads(wp_cli(f"echo wp_json_encode( tamil_related( {film['kritik']}, 4 ) );"))[:2] == [film["liste"], film["news"]]


def test_wertung_auf_der_karte_im_kinoprogramm(wp_cli, film):
    html = wp_cli(f"echo tamil_grafik_kino( tamil_kino_film( {film['liste']} ) );")
    assert '<span class="meta__rubrik">Kritik: 8,5 von 10</span>' in html


def test_schlagwort_und_suche_zeigen_spielorte_und_wertung(wp, wp_cli, film):
    tag = json.loads(wp_cli(f"wp_set_post_tags( {film['news']}, array( 'Qwfilm 7' ) ); $t = get_term_by( 'name', 'Qwfilm 7', 'post_tag' ); echo wp_json_encode( array( $t->term_id, get_term_link( $t ) ) );"))
    try:
        for html in (requests.get(tag[1], timeout=30).text, wp.get("/?s=qwfilm+7").text):
            kopf = html.split("seitenkopf__titel")[1].split("</header>")[0]
            assert "läuft ab" in kopf and "Unsere Wertung: 8,5 von 10." in kopf
        assert "Spielorte" not in wp.get("/?s=qwfilm").text, "nur der ganze Filmtitel zählt"
    finally:
        wp_cli(f"wp_delete_term( {tag[0]}, 'post_tag' );")
