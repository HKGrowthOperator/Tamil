"""Altbestand (includes/altbestand.php): Vorspänne, Überschriften, Gliederung. Und das Alter im Artikel (Theme)."""

import json

import pytest
import requests


def _json(wp_cli, code: str):
    return json.loads(wp_cli(code))


def test_vorspann_nur_wo_er_den_textanfang_wiederholt(wp_cli):
    r = _json(wp_cli, """
        $a = array_keys( array_filter( tamil_site_altbestand_texte(), static fn( $t ) => isset( $t['vorspann'] ) ) );
        $p = array_slice( array_values( array_filter( array_map( static fn( $s ) => get_page_by_path( $s, OBJECT, 'post' ), $a ) ) ), 0, 3 );
        $vor = array_map( static fn( $x ) => get_post_meta( $x->ID, 'standfirst', true ), $p );
        update_post_meta( $p[0]->ID, 'standfirst', 'Von der Redaktion geschrieben.' );
        update_post_meta( $p[1]->ID, 'standfirst', mb_substr( wp_strip_all_tags( $p[1]->post_content ), 0, 90 ) . ' …' );
        delete_post_meta( $p[2]->ID, 'standfirst' );
        tamil_site_altbestand_einspielen();
        $t = tamil_site_altbestand_texte(); $r = array();
        foreach ( $p as $i => $x ) { $r[] = array( get_post_meta( $x->ID, 'standfirst', true ), $t[ $x->post_name ]['vorspann'], get_post( $x->ID )->post_modified === $x->post_modified ); update_post_meta( $x->ID, 'standfirst', $vor[ $i ] ); }
        echo wp_json_encode( $r );""")
    assert r[0][0] == "Von der Redaktion geschrieben."
    assert r[1][0] == r[1][1] and r[2][0] == r[2][1]
    assert all(x[2] for x in r)


def test_gliedern_und_doppelten_absatz_streichen(wp_cli):
    r = _json(wp_cli, """$t = '<p>Eins ist da.</p><p class="x">Zwei&nbsp;ist <b>da</b>.</p><p>Drei.</p>';
        $lang = 'Arabisch ist eine der am häufigsten gesprochenen Sprachen der Welt und wird weit verstanden.';
        echo wp_json_encode( array(
            tamil_site_altbestand_gliedern( $t, array( array( 'Zwei ist da', 'A & B' ) ) ),
            tamil_site_altbestand_gliedern( $t, array( array( 'Zwei ist da', 'X' ), array( 'Vier', 'Y' ) ) ) === $t,
            tamil_site_altbestand_gliedern( '<h2>Da</h2>' . $t, array( array( 'Zwei ist da', 'X' ) ) ) === '<h2>Da</h2>' . $t,
            tamil_site_altbestand_doppelt_weg( "<p>Was ist Arwi?<br>$lang</p>\\n<p>$lang</p>", 'Was ist Arwi?' ),
            tamil_site_altbestand_doppelt_weg( "<p>Was ist Arwi?<br>$lang</p><p>Etwas ganz anderes steht hier.</p>", 'Was ist Arwi?' ) ) );""")
    assert r[0] == '<p>Eins ist da.</p><h2>A &amp; B</h2>\n\n<p class="x">Zwei&nbsp;ist <b>da</b>.</p><p>Drei.</p>'
    assert r[1] is True and r[2] is True
    assert r[3].startswith("<p>Arabisch") and r[4].startswith("<p>Was ist Arwi")


def test_kein_vorspann_wiederholt_den_text(wp_cli):
    """Die Theme-Prüfung blendet einen Vorspann aus, der den Textanfang wiederholt; die neuen dürfen das nie tun."""
    assert _json(wp_cli, """$r = array(); foreach ( tamil_site_altbestand_texte() as $a => $t ) { $p = get_page_by_path( $a, OBJECT, 'post' );
        if ( $p && isset( $t['vorspann'] ) && ( tamil_vorspann_wiederholt_text( $t['vorspann'], $p->post_content ) || mb_strlen( $t['vorspann'] ) > 200 ) ) { $r[] = $a; } } echo wp_json_encode( $r );""") == []


@pytest.mark.parametrize("tage,rubrik,alt", [(400, "nachrichten", True), (300, "nachrichten", False), (400, "kueche", False)])
def test_alter_im_artikel(wp, wp_cli, wp_sitzung, tage, rubrik, alt):
    pid, url = wp_cli(f"""$p = wp_insert_post( array( 'post_title' => 'Qa Alt', 'post_content' => '<p>Text dazu.</p>', 'post_status' => 'publish', 'post_date' => wp_date( 'Y-m-d H:i:s', time() - {tage} * DAY_IN_SECONDS ) ) );
        wp_set_object_terms( $p, '{rubrik}', 'category' ); echo $p, ' ', get_permalink( $p );""").split()
    try:
        assert ("Dieser Beitrag ist von" in wp_sitzung.get(url, timeout=60).text) is alt
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")


def test_zeitlos_ohne_alter(wp_cli):
    assert _json(wp_cli, """$p = wp_insert_post( array( 'post_title' => 'Qa Alt', 'post_status' => 'publish', 'post_date' => '2019-01-01 10:00:00' ) );
        $r = array( tamil_beitrag_alt( $p ) ); update_post_meta( $p, 'zeitlos', '1' ); $r[] = tamil_beitrag_alt( $p ); wp_delete_post( $p, true ); echo wp_json_encode( $r );""") == [True, False]


def test_lange_absaetze_teilen(wp_cli):
    r = _json(wp_cli, """$t = '<div>Eins <b>da</b>. Zwei ist da. <i>Drei hier. Vier</i></div><p>Fünf.</p>';
        echo wp_json_encode( array( tamil_site_altbestand_absaetze( $t, array( 'Zwei ist' ) ), tamil_site_altbestand_absaetze( $t, array( 'Vier', 'Fünf.', 'Eins ', 'fehlt' ) ) === $t ) );""")
    assert r == ["<div>Eins <b>da</b>.</div>\n<div>Zwei ist da. <i>Drei hier. Vier</i></div><p>Fünf.</p>", True]


def test_name_und_reihe(wp, wp_cli, wp_sitzung):
    a, b, c, url = wp_cli("""$n = static fn( $t, $d, $m ) => wp_insert_post( array( 'post_title' => $t, 'post_content' => '<p>Text dazu.</p>', 'post_status' => 'publish', 'post_date' => $d, 'meta_input' => $m ) );
        $a = $n( 'Qv Teil eins', '2026-01-01 10:00:00', array( 'reihe' => 'Qv Reihe' ) ); $b = $n( 'Qv Teil zwei', '2026-01-02 10:00:00', array( 'reihe' => 'Qv Reihe', 'text_von' => 'Qv Person' ) );
        $c = $n( 'Qv Anderes', '2026-01-03 10:00:00', array( 'text_von' => 'Qv Person' ) ); echo $a, ' ', $b, ' ', $c, ' ', get_permalink( $b );""").split()
    try:
        r = _json(wp_cli, f"echo wp_json_encode( array( tamil_related( {b}, 4 ), tamil_site_reihe( {c} ), tamil_site_autor_schema( {a} )['@type'] ) );")
        assert r[0][:2] == [int(a), int(c)] and r[1] is None and r[2] == "Organization"
        html = wp_sitzung.get(url, timeout=60).text
        assert "Von Qv Person, " in html and "Reihe: Qv Reihe" in html and '<span aria-current="page">Qv Teil zwei</span>' in html
        assert '{"@type":"Person","name":"Qv Person"}' in html
    finally:
        wp_cli(f"foreach ( array( {a}, {b}, {c} ) as $i ) {{ wp_delete_post( $i, true ); }}")


def test_alte_konzerte_gelten_als_vorbei_und_seite_einreichen_heisst_wie_das_formular(wp_cli):
    r = _json(wp_cli, """$p = get_page_by_path( 'wir-holen-1a-musiklegende-ilaiyaraja-nach-deutschland', OBJECT, 'post' ); $s = get_page_by_path( 'einreichen' ); $alt = $s->post_content;
        $v = get_page_by_path( 'anirudh-live-mit-dir', OBJECT, 'post' ); wp_set_object_terms( $v->ID, 'kino', 'category' );
        $GLOBALS['wpdb']->update( $GLOBALS['wpdb']->posts, array( 'post_content' => '<h2>Event einreichen</h2>[tamil_einsendung art="event"]<h2>Mein Event einreichen</h2>' ), array( 'ID' => $s->ID ) ); clean_post_cache( $s->ID );
        tamil_site_altbestand_einspielen(); $r = array( tamil_beitrag_vorbei( $p->ID ), get_post( $s->ID )->post_content, wp_get_post_categories( $v->ID, array( 'fields' => 'slugs' ) ) );
        $GLOBALS['wpdb']->update( $GLOBALS['wpdb']->posts, array( 'post_content' => $alt ), array( 'ID' => $s->ID ) ); clean_post_cache( $s->ID ); echo wp_json_encode( $r );""")
    assert r == [True, '<h2>Termin einreichen</h2>[tamil_einsendung art="event"]<h2>Mein Event einreichen</h2>', ["entertainment"]]


def test_rubrik_nur_solange_die_alte_steht(wp_cli):
    """Filme gehören ins Kino: Die Zuordnung der alten Seite wird ersetzt, eine der Redaktion bleibt."""
    r = _json(wp_cli, """$t = tamil_site_altbestand_texte(); $a = '9209-2'; $p = get_page_by_path( $a, OBJECT, 'post' )->ID; $vor = wp_get_post_categories( $p ); $r = array();
        foreach ( array( array( 'kultur', 'events' ), array( 'kultur', 'sport' ) ) as $slugs ) { wp_set_post_categories( $p, array_map( static fn( $s ) => get_category_by_slug( $s )->term_id, $slugs ) );
            tamil_site_altbestand_einspielen(); $r[] = tamil_site_altbestand_rubriken( $p ); }
        wp_set_post_categories( $p, $vor );
        foreach ( $t as $x ) { if ( isset( $x['rubrik'] ) && ! get_category_by_slug( $x['rubrik'][1] ) ) { $r[] = $x['rubrik'][1]; } } echo wp_json_encode( $r );""")
    assert r == ["events", "kultur,sport"]


def test_spaeter_uebernommene_artikel_bekommen_die_texte(wp, wp_admin, wp_cli):
    """Auf einer neuen Website lief der Schritt vor der Übernahme: Jeder neue alte Artikel merkt ihn noch einmal vor."""
    frage = "echo (int) wp_next_scheduled( 'tamil_site_altbestand_nachholen' );"
    wp_cli("wp_clear_scheduled_hook( 'tamil_site_altbestand_nachholen' );")
    ids = []

    def anlegen(uid):
        r = requests.post(f"{wp.url}/wp-json/tamil-radar/v1/beitrag", auth=wp_admin, timeout=30, json={
            "titel": "Qa Übernahme", "inhalt": "<p>Text.</p>", "status": "draft", "kategorie": "news", "meta": {"radar_uid": uid}})
        if r.status_code == 404:
            pytest.skip("Plugin tamil-radar fehlt")
        ids.append(r.json()["id"])

    try:
        anlegen("qa-neu-1")
        assert wp_cli(frage).strip() == "0"
        anlegen("alt-999999")
        assert int(wp_cli(frage)) > 0
        assert wp_cli("echo (int) has_action( 'tamil_site_altbestand_nachholen', 'tamil_site_altbestand_einspielen' );").strip() == "10"
    finally:
        wp_cli("wp_clear_scheduled_hook( 'tamil_site_altbestand_nachholen' );" + "".join(f"wp_delete_post( {i}, true );" for i in ids))
