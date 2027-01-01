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
