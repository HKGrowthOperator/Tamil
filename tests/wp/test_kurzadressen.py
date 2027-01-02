"""Kurze Adressen (includes/kurzadressen.php): /kino/ führt zur Rubrik, nicht zum erstbesten Beitrag mit „kino“ vorn."""

import json

import pytest


def _ziel(wp, pfad):
    r = wp.get(pfad, allow_redirects=False)
    return r.status_code, r.headers.get("Location", "").split("://")[-1].partition("/")[2]


@pytest.mark.parametrize("pfad,ziel", [
    ("/kino/", "category/kino/"), ("/nachrichten/", "category/news/"), ("/K%C3%BCche/", "category/kueche/"), ("/rezepte", "category/kueche/"),
    ("/festkalender/", "feste/"), ("/merkliste/", "gemerkt/")])
def test_rubrik_und_dienst(wp, pfad, ziel):
    assert _ziel(wp, pfad) == (302, ziel)


@pytest.mark.parametrize("pfad", ["/quatschmitsosse/", "/kino/gibtesnicht/", "/impressum-alt-xy/"])
def test_unbekanntes_bleibt_404(wp, pfad):
    assert wp.get(pfad).status_code == 404


def test_schlagwort_stadt_und_vorhandenes(wp_cli):
    r = json.loads(wp_cli("""$t = get_terms( array( 'taxonomy' => 'post_tag', 'orderby' => 'count', 'order' => 'DESC', 'number' => 1 ) )[0]; $s = array_key_first( tamil_staedte_aktuell() );
        echo wp_json_encode( array( tamil_site_kurzadresse( '/' . $t->slug . '/' ) === get_tag_link( $t ), null === $s || str_ends_with( tamil_site_kurzadresse( "/$s/" ), "/stadt/$s/" ),
            tamil_site_kurzadresse( '/' ), tamil_site_kurzadresse( '/a/b/' ), tamil_site_ziel_gibt_es( '/feste/' ), tamil_site_ziel_gibt_es( '/stadt/' ), tamil_site_ziel_gibt_es( '/stadt/atlantis/' ), tamil_site_ziel_gibt_es( '/quatsch/' ) ) );"""))
    assert r == [True, True, "", "", True, True, False, False]


def test_echte_seite_geht_vor(wp, wp_cli):
    i = wp_cli("echo wp_insert_post( array( 'post_type' => 'page', 'post_status' => 'publish', 'post_title' => 'Rezepte', 'post_name' => 'rezepte' ) );").strip()
    try:
        assert wp.get("/rezepte/", allow_redirects=False).status_code == 200
    finally:
        wp_cli(f"wp_delete_post( {i}, true );")
