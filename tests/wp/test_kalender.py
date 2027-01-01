"""Beiträge → Kalender (includes/kalender.php): Beiträge und Termine je Tag, Entwurf für einen Tag."""

import json
import re

import pytest


@pytest.fixture
def maerz(wp_cli):
    ids = wp_cli("""$n = static fn( $t, $s, $d, $m = array() ) => wp_insert_post( array( 'post_title' => $t, 'post_content' => 'x', 'post_status' => $s, 'post_date' => $d, 'post_date_gmt' => $d, 'meta_input' => $m ) );
        echo implode( ' ', array( $n( 'Qk Geplant', 'future', '2031-03-31 23:30:00' ), $n( 'Qk Wunschtag', 'draft', '2031-03-01 00:00:00' ),
            wp_insert_post( array( 'post_title' => 'Qk Ohne Tag', 'post_content' => 'x', 'post_status' => 'draft' ) ),
            $n( 'Qk Fest', 'publish', '2026-12-01 10:00:00', array( 'event_datum' => '2031-03-31 18:00', 'event_stand' => 'abgesagt' ) ) ) );""").split()
    yield ids
    wp_cli(f"foreach ( array( {','.join(ids)} ) as $i ) {{ wp_delete_post( $i, true ); }}")


def test_monat_zeigt_rand_tage_und_keine_entwuerfe_ohne_tag(wp, wp_cli, wp_sitzung, maerz):
    r = json.loads(wp_cli("echo wp_json_encode( tamil_site_kalender_monat( '2031-03' ) );"))
    assert sorted(r) == ["2031-03-01", "2031-03-31"]
    assert [b["titel"] for b in r["2031-03-31"]["beitraege"]] == ["Qk Geplant"] and r["2031-03-31"]["termine"][0]["stand"] == "Abgesagt"
    html = wp_sitzung.get(wp.url + "/wp-admin/edit.php?page=tamil-kalender&monat=2031-03", timeout=60).text
    assert "März 2031" in html
    assert "Qk Wunschtag" in html and html.count('<div class="tk-wt">') == 7
    raster = html.split('<div class="tk-raster">')[1]
    assert (raster.count('<div class="tk-wt">') + raster.count('<div class="tk-tag')) % 7 == 0


def test_entwurf_fuer_einen_tag(wp, wp_cli, wp_sitzung, maerz):
    html = wp_sitzung.get(wp.url + "/wp-admin/edit.php?page=tamil-kalender&monat=2031-03", timeout=60).text
    url = re.search(r'href="([^"]*tag=2031-03-12[^"]*)"', html).group(1).replace("&#038;", "&").replace("&amp;", "&")
    assert wp_sitzung.get(re.sub(r"_wpnonce=\w+", "_wpnonce=falsch", url), timeout=60).status_code == 403
    r = wp_sitzung.get(url, timeout=60, allow_redirects=False)
    pid = re.search(r"post=(\d+)", r.headers["Location"]).group(1)
    try:
        assert wp_cli(f"$p = get_post( {pid} ); echo $p->post_status, ' ', $p->post_date;").strip() == "draft 2031-03-12 10:00:00"
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")
    assert wp_cli("echo is_wp_error( tamil_site_kalender_entwurf( '2020-01-01' ) ) && is_wp_error( tamil_site_kalender_entwurf( '2031-02-30' ) ) ? 'ja' : 'nein';").strip() == "ja"
