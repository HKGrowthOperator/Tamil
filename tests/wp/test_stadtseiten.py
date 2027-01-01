"""Seiten je Stadt (Theme, inc/stadtseiten.php): Programm, Beiträge, 404, Index und Sitemap."""

import json
import re

import pytest


@pytest.fixture
def stadt(wp_cli):
    """Erfundene Stadt „Qxübingen“ mit Film, Termin und Bericht; „Qxaltdorf“ nur mit einem vergangenen Termin."""
    ids = wp_cli("""$d = static fn( $v, $f = 'Y-m-d' ) => current_datetime()->modify( $v )->format( $f ); $n = static function ( $t, $meta ) {
            return wp_insert_post( array( 'post_title' => $t, 'post_content' => '<p>Text.</p>', 'post_status' => 'publish', 'meta_input' => $meta ) ); };
        echo implode( ' ', array(
            $n( 'Qx Kinowoche', array( 'kino_fakten' => wp_slash( wp_json_encode( array( 'film' => 'Qxfilm', 'kinos' => array(
                array( 'kino' => 'Apollo', 'stadt' => 'Qxübingen', 'land' => 'DE', 'termine' => array( $d( '-1 day' ) . ' 20:00', $d( '+1 day' ) . ' 20:15' ), 'url' => 'https://tickets.example/qx' ),
                array( 'kino' => 'Vorbei', 'stadt' => 'Qxaltdorf', 'land' => 'DE', 'termine' => array( $d( '-1 day' ) . ' 20:00' ) ) ) ) ) ) ) ),
            $n( 'Qx Tempelfest', array( 'event_datum' => $d( '+2 days' ) . ' 18:00', 'event_ort' => 'Festhalle, 72070 Qxübingen', 'event_land' => 'DE' ) ),
            $n( 'Qx Bericht', array( 'ort' => 'Qxübingen, Deutschland' ) ) ) );""").split()
    yield [int(i) for i in ids]
    wp_cli(f"foreach ( array( {','.join(ids)} ) as $i ) {{ wp_delete_post( $i, true ); }}")


def test_seite_zeigt_programm_termine_und_berichte(wp, stadt):
    r = wp.get("/stadt/qxuebingen/")
    html = r.text
    assert r.status_code == 200 and "<h1" in html and "Tamilisches Kino und Events in Qxübingen</h1>" in html
    assert "<title>Tamilisches Kino und Events in Qxübingen" in html
    assert "Ab heute: 1\u00a0Film im Kino, 1\u00a0Termin." in html
    tafel = re.search(r'<table class="tafel orte.*?</table>', html, re.S).group(0)
    assert "20:15" in tafel and "20:00" not in tafel and "Vorbei" not in tafel and "tickets.example" in tafel
    assert "Qx Tempelfest" in html and "Berichte aus Qxübingen" in html and "Qx Bericht" in html
    assert re.search(r'name="description" content="Im Kino in Qxübingen: „Qxfilm“', html)
    assert f'<link rel="canonical" href="{wp.url}/stadt/qxuebingen/">' in html
    assert [e["name"] for e in json.loads(re.search(r'<script type="application/ld\+json">(\{[^<]*BreadcrumbList[^<]*)</script>', html).group(1))["itemListElement"]] == ["Start", "Städte", "Qxübingen"]


def test_uebersicht_und_links_dorthin(wp, stadt):
    html = wp.get("/stadt/").text
    assert "/stadt/qxuebingen/" in html and "Qxaltdorf" not in html
    start = wp.get("/").text  # Menü „Mehr“ und Fuß
    assert len(re.findall(r'<a [^>]*href="[^"]*/stadt/"[^>]*>\s*Programm je Stadt', start)) == 2
    artikel = wp.get(f"/?p={stadt[0]}").text
    assert re.search(r'<a class="stadt-link" href="[^"]*/stadt/qxuebingen/">Qxübingen</a>', artikel)
    assert "Qxaltdorf</th>" in artikel  # dort läuft nichts mehr: kein Link

    termin = re.search(r'<section class="termin-box".*?</section>', wp.get(f"/?p={stadt[1]}").text, re.S).group(0)
    assert "/stadt/qxuebingen/" in termin and ">Mehr in Qxübingen<" in termin and "query=Festhalle%2C%2072070%20Qx" in termin


def test_unbekannte_stadt_404_und_kein_zugang_ueber_parameter(wp, stadt):
    assert wp.get("/stadt/gibtesnicht/").status_code == 404
    assert "stadtseite" not in re.search(r"<body[^>]*>", wp.get("/?tamil_stadt=qxuebingen").text).group(0)
    alt = wp.get("/stadt/qxaltdorf/")
    assert alt.status_code == 200 and "läuft gerade kein tamilischer Film" in alt.text


def test_index_und_sitemap_nur_mit_programm(wp_cli, stadt):
    def noindex(slug: str) -> str:
        return wp_cli(f"$_SERVER['REQUEST_URI'] = '/stadt/{slug}/'; $GLOBALS['wp']->main(); echo apply_filters( 'tamil_site_nicht_indexieren', false ) ? 'noindex' : 'index';").strip()
    assert noindex("qxuebingen") == "index" and noindex("qxaltdorf") == "noindex"
    urls = json.loads(wp_cli("do_action( 'wp_sitemaps_init', wp_sitemaps_get_server() ); echo wp_json_encode( wp_sitemaps_get_server()->registry->get_provider( 'staedte' )->get_url_list( 1 ) );"))
    pfade = [u["loc"].split("/stadt/")[1] for u in urls]
    assert pfade[0] == "" and "qxuebingen/" in pfade and "qxaltdorf/" not in pfade


def test_suche_fuehrt_zur_stadt(wp, stadt):
    for anfrage in ("Qxübingen", "kino qxuebingen", "qxüb"):
        t = wp.get("/wp-json/tamil-site/v1/suche", params={"s": anfrage}).json()["treffer"]
        assert {"titel": "Kino und Events in Qxübingen", "url": f"{wp.url}/stadt/qxuebingen/", "art": "Stadt"} in t
    assert "/stadt/qxuebingen/" in wp.get("/", params={"s": "qxuebingen"}).text
    assert "/stadt/" not in wp.get("/wp-json/tamil-site/v1/suche", params={"s": "film"}).text
