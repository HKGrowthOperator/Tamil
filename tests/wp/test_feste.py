"""Tamilische Feste: Seite /feste/ und Erinnerung in der Übersicht (plugin includes/feste.php, theme inc/feste.php)."""

import json

import requests


def test_erinnerung_drei_wochen_vorher_und_nur_ohne_beitrag(wp_cli):
    r = json.loads(wp_cli("""$vor = tamil_site_feste_offen( '2027-01-01' ); $frueh = tamil_site_feste_offen( '2026-12-20' );
        $p = wp_insert_post( array( 'post_title' => 'Qf Pongal in Hamm', 'post_status' => 'draft', 'post_date' => wp_date( 'Y-m-d H:i:s' ) ) ); $mit = tamil_site_feste_offen( '2027-01-01' ); wp_delete_post( $p, true );
        echo wp_json_encode( array( array_keys( $vor ), array_keys( $frueh ), array_keys( $mit ), array_keys( tamil_site_feste_offen( '2027-10-28' ) ), tamil_site_feste_offen( '2027-10-29' ) ) );"""))
    assert r == [["2027-01-15", "2027-01-22"], [], ["2027-01-22"], ["2027-10-28"], []]


def test_redaktion_ergaenzt_tage(wp_cli):
    """Zeilen aus dem Customizer kommen dazu; Unlesbares fällt weg; ein bekannter Name bringt seinen Satz mit."""
    r = json.loads(wp_cli("""add_filter( 'theme_mod_tamil_feste', static fn() => "2028-01-15 | Thai Pongal\n2028-13-40 | Falsch\nohne Tag\n 2028-03-01 | Eigenes Fest " );
        echo wp_json_encode( tamil_site_feste( '2027-10-29' ) );"""))
    assert list(r) == ["2028-01-15", "2028-03-01"]
    assert "Erntefest" in r["2028-01-15"]["text"] and r["2028-03-01"] == {"name": "Eigenes Fest", "worte": ["Eigenes Fest"], "text": ""}


def test_redaktion_berichtigt_einen_tag(wp_cli):
    """Derselbe Name im selben Jahr ersetzt den Tag ab Werk, sonst stünde das Fest zweimal da."""
    r = json.loads(wp_cli("""add_filter( 'theme_mod_tamil_feste', static fn() => "2027-10-29 | Deepavali\n2028-10-17 | Deepavali" );
        echo wp_json_encode( array_keys( array_filter( tamil_site_feste( '2027-01-01' ), static fn( $f ) => 'Deepavali' === $f['name'] ) ) );"""))
    assert r == ["2027-10-29", "2028-10-17"]


def test_seite(wp, wp_cli):
    da = json.loads(wp_cli("echo wp_json_encode( array_column( tamil_feste(), 'name' ) );"))
    r = requests.get(wp.url + "/feste/", timeout=60)
    assert r.status_code == 200 and "<title>Tamilische Feste" in r.text
    assert r.text.count('<li class="fest">') == len(da) and all(n in r.text for n in da)
    assert r.text.count("<ul") == r.text.count("</ul>") and r.text.count("<section") == r.text.count("</section>")
    assert (">Tamilische Feste</a>" in requests.get(wp.url + "/events/", timeout=60).text) is bool(da)


def test_suche_fuehrt_zu_den_festen(wp_cli):
    r = json.loads(wp_cli("""$z = static fn( $w ) => array_column( apply_filters( 'tamil_site_suche_ziele', array(), tamil_site_suche_norm( $w ) ), 'url' ); echo wp_json_encode( array( $z( 'Pongal' ), $z( 'diwa' ), $z( 'Po' ), $z( 'Visum' ) ) );"""))
    assert [any(u.endswith("/feste/") for u in x) for x in r] == [True, True, False, False]


def test_feste_im_eigenen_kalender(wp, wp_cli):
    da = json.loads(wp_cli("echo wp_json_encode( tamil_feste() );"))
    r = requests.get(wp.url + "/feste.ics", timeout=60)
    assert r.status_code == 200 and r.headers["Content-Type"].startswith("text/calendar")
    assert r.text.count("BEGIN:VEVENT") == len(da) == r.text.count("TRANSP:TRANSPARENT")
    assert all("DTSTART;VALUE=DATE:" + t.replace("-", "") in r.text and "SUMMARY:" + f["name"] in r.text for t, f in da.items())
    assert all(len(z.encode()) <= 75 for z in r.text.split("\r\n"))
    assert 'href="webcal:' in requests.get(wp.url + "/feste/", timeout=60).text


def test_fest_steht_im_kalender_der_redaktion(wp_cli):
    html = wp_cli("""wp_set_current_user( 1 ); $_GET['monat'] = '2027-10'; ob_start(); tamil_site_kalender_seite(); echo ob_get_clean();""")
    assert '<p class="tk-fest">Deepavali</p>' in html and html.count('class="tk-fest"') == 3


def test_ohne_termin_steht_das_naechste_fest_da(wp_cli):
    r = json.loads(wp_cli("""$vor = static fn( $tage ) => static fn() => wp_date( 'Y-m-d', time() + $tage * DAY_IN_SECONDS ) . ' | Qf Fest';
        $nah = $vor( 3 ); add_filter( 'theme_mod_tamil_feste', $nah ); $a = tamil_termin_leer(); $erst = array_key_first( tamil_feste() ); echo wp_json_encode( array( $a, tamil_feste()[ $erst ]['name'] ) );"""))
    assert f"Nächstes Fest: {r[1]}" in r[0] and "/feste/" in r[0]


def test_nahes_fest_im_wochenueberblick_und_als_verweis(wp_cli):
    r = json.loads(wp_cli("""$t = wp_date( 'Y-m-d', time() + 2 * DAY_IN_SECONDS ); add_filter( 'theme_mod_tamil_feste', static fn() => $t . ' | Qf Nahfest' );
        echo wp_json_encode( array( tamil_site_woche_text( tamil_site_woche() ), tamil_fest_verweis() ) );"""))
    assert "*Tamilische Feste*" in r[0] and ": Qf Nahfest" in r[0] and "/feste/" in r[0]
    assert "in 2 Tagen" in r[1] and "/feste/" in r[1]


def test_suche_nach_einem_fest_nennt_den_tag(wp_cli):
    r = json.loads(wp_cli("$a = array(); foreach ( array( 'pongal', 'Wann ist Deepavali 2027?', 'Ganesha Tempel', 'Fest', 'ist' ) as $n ) { $a[] = wp_strip_all_tags( tamil_fest_hinweis_zu( $n ) ); } echo wp_json_encode( $a );"))
    assert r[0].startswith("Thai Pongal: ") and r[1].startswith("Deepavali: ") and r[2:] == ["", "", ""]
