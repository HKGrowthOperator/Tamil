"""Entwurf per Link zeigen (includes/vorschau-link.php)."""

import pytest
import requests


@pytest.fixture
def entwurf(wp_cli):
    pid = int(wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Qxentwurf', 'post_content' => '<p>Geheimer Text.</p>', 'post_status' => 'draft' ) );"))
    yield pid
    wp_cli(f"wp_delete_post( {pid}, true );")


def _ruf(wp, wp_admin, pid, methode="post"):
    return getattr(requests, methode)(f"{wp.url}/?rest_route=/tamil-site/v1/vorschau/{pid}", auth=wp_admin, timeout=20)


def _holen(url):
    return requests.get(url, timeout=20, allow_redirects=False)


def test_link_zeigt_den_entwurf_und_laesst_sich_sperren(wp, wp_cli, wp_admin, entwurf):
    assert _holen(f"{wp.url}/?p={entwurf}&preview=true").status_code == 404
    url = _ruf(wp, wp_admin, entwurf).json()["url"]
    r = _holen(url)
    assert r.status_code == 200 and "Geheimer Text." in r.text and "Entwurf, noch nicht erschienen" in r.text
    assert "noindex" in r.headers["X-Robots-Tag"] and "no-store" in r.headers["Cache-Control"] and r.headers["Referrer-Policy"] == "no-referrer"
    assert wp_cli(f"echo get_post_status( {entwurf} );") == "draft"
    for falsch in (url[:-1], url[:-1] + "!", url.split("&entwurf=")[0] + "&entwurf=", url.replace("&preview=true", "")):
        assert "Geheimer Text." not in _holen(falsch).text
    assert _ruf(wp, wp_admin, entwurf).json()["url"] == url
    assert _ruf(wp, wp_admin, entwurf, "delete").json()["url"] == ""
    assert _holen(url).status_code == 404


def test_schluessel_gilt_nur_fuer_diesen_beitrag_und_laeuft_ab(wp, wp_cli, wp_admin, entwurf):
    url = _ruf(wp, wp_admin, entwurf).json()["url"]
    zwei = int(wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Qxzwei', 'post_content' => 'Andere Sache.', 'post_status' => 'draft' ) );"))
    try:
        assert _holen(url.replace(f"p={entwurf}", f"p={zwei}")).status_code == 404
    finally:
        wp_cli(f"wp_delete_post( {zwei}, true );")
    wp_cli(f"$t = explode( '|', get_post_meta( {entwurf}, '_tamil_vorschau', true ) ); update_post_meta( {entwurf}, '_tamil_vorschau', $t[0] . '|' . ( time() - 1 ) );")
    assert _holen(url).status_code == 404


def test_nach_dem_erscheinen_fuehrt_der_link_zum_artikel(wp, wp_cli, wp_admin, entwurf):
    url = _ruf(wp, wp_admin, entwurf).json()["url"]
    wp_cli(f"wp_update_post( array( 'ID' => {entwurf}, 'post_status' => 'private' ) );")
    assert "Geheimer Text." not in _holen(url).text
    wp_cli(f"wp_update_post( array( 'ID' => {entwurf}, 'post_status' => 'publish' ) );")
    r = _holen(url)
    assert r.status_code == 302 and "qxentwurf" in r.headers["Location"] and "entwurf=" not in r.headers["Location"]


def test_ohne_anmeldung_kein_link(wp, entwurf):
    assert requests.post(f"{wp.url}/?rest_route=/tamil-site/v1/vorschau/{entwurf}", timeout=20).status_code == 401
