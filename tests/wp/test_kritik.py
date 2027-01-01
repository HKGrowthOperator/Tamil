"""Filmkritiken (includes/kritik.php): Wertung aus Feld oder alter Schlusszeile, Listen, Karte, Kinoseite, Google."""

import json

ALT = ('<p><strong>Pluspunkte:</strong><br>+ gute Dialoge<br>\n+ Musik &amp; Bild</p><div><b>Minuspunkte:</b></div><div>– zu lang</div><div>–</div>'
       '<p>Ein + steht auch hier. Der Rest bleibt.</p><h2><strong>FINAL RATING: <span>6.9</span> von 10.0 MITTELMÄßIG</strong></h2>')


def test_alte_kritik_wird_gelesen_und_gezeigt(wp, wp_cli, wp_sitzung):
    pid, url = wp_cli(f"""$p = wp_insert_post( array( 'post_title' => 'Qk Film – Kritik', 'post_content' => '{ALT}', 'post_status' => 'publish' ) );
        wp_set_object_terms( $p, 'kino', 'category' ); echo $p, ' ', get_permalink( $p );""").split()
    try:
        r = json.loads(wp_cli(f"echo wp_json_encode( array( tamil_site_kritik( {pid} ), in_array( {pid}, tamil_site_kritiken( 50 ), true ), get_post( {pid} )->post_content, tamil_meta( {pid} ) ) );"))
        assert (r[0]["note"], r[0]["wort"]) == ("6,9", "") and r[1] is True
        assert "FINAL RATING" in r[2], "der gespeicherte Text bleibt"
        assert ">6,9 von 10<" in r[3], "„Kritik“ steht schon in der Überschrift"
        html = wp_sitzung.get(url, timeout=60).text
        inhalt = html.split('<div class="inhalt">')[1].split("schlagworte")[0]
        assert "FINAL RATING" not in inhalt and "<li>Musik &amp; Bild</li>" in inhalt and "<li>zu lang</li></ul>" in inhalt
        assert "Ein + steht auch hier. Der Rest bleibt." in inhalt and "<div>–</div>" not in inhalt
        assert "Unsere Wertung" in html and '"@type":"Review"' in html and '"ratingValue":6.9' in html and '"name":"Qk Film"' in html
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")


def test_ohne_wertung_gibt_es_keine(wp_cli):
    r = json.loads(wp_cli("""$n = static fn( $t, $c, $m = array() ) => wp_insert_post( array( 'post_title' => $t, 'post_content' => $c, 'post_status' => 'publish', 'meta_input' => $m ) );
        $a = $n( 'Qk A – Kritik', '<p>Ein guter Film, final rating folgt.</p>' ); $b = $n( 'Qk B', '<p>x</p>', array( 'kritik_note' => '7,5' ) ); $c = $n( 'Qk C', '<p>FINAL RATING 9.0 von 10</p>', array( 'kritik_note' => '4' ) );
        $r = array( tamil_site_kritik( $a ), tamil_site_kritik( $b )['satz'], tamil_site_kritik_schema( get_post( $b ) ), tamil_site_kritik( $c )['note'], tamil_site_kritik_note( '11' ), tamil_site_kritik_note( 'acht' ), tamil_site_kritik_note( '10,0' ) );
        foreach ( array( $a, $b, $c ) as $i ) { wp_delete_post( $i, true ); } echo wp_json_encode( $r );"""))
    assert r == [None, "7,5 von 10", [], "4", "", "", "10.0"], "ohne „Kritik“ in der Überschrift kein Review, das Feld geht vor"


def test_kinoseite_zeigt_volle_reihen(wp, wp_cli, wp_sitzung):
    zahl = int(wp_cli("echo count( tamil_site_kritiken( 12 ) );"))
    html = wp_sitzung.get(wp.url + "/category/kino/", timeout=60).text
    if zahl >= 3 and 'id="t-kritiken"' in html:
        block = html.split('id="t-kritiken"')[1].split("</section>")[0]
        assert block.count("karten__eintrag") % 3 == 0 and "von 10" in block
