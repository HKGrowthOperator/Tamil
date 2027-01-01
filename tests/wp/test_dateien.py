"""Nachrichten-Sitemap und Kalenderdateien (includes/dateien.php)."""

import json
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import pytest

NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "n": "http://www.google.com/schemas/sitemap-news/0.9"}


@pytest.fixture
def termine(wp_cli):
    """Ganztägig über drei Tage (läuft seit gestern), mit Uhrzeit, vorbei."""
    t = lambda n: (date.today() + timedelta(days=n)).isoformat()  # noqa: E731
    ids = json.loads(wp_cli(f"""$neu = static function ( $titel, $meta ) {{
            return wp_insert_post( array( 'post_title' => $titel, 'post_content' => 'x', 'post_status' => 'publish', 'meta_input' => $meta ) );
        }};
        echo wp_json_encode( array(
            $neu( 'Testtermin; lang, mit Ümlauten und einem sehr langen Titel, der über die Zeile reicht', array( 'event_datum' => '{t(-1)}', 'event_ende' => '{t(1)}', 'event_ort' => 'Halle, Köln' ) ),
            $neu( 'Testtermin Uhrzeit', array( 'event_datum' => '2027-07-10 18:30' ) ),
            $neu( 'Testtermin vorbei', array( 'event_datum' => '{t(-9)}' ) ) ) );"""))
    yield ids
    wp_cli("foreach ( array( %s ) as $id ) { wp_delete_post( $id, true ); }" % ",".join(map(str, ids)))


def _entfalten(text: str) -> str:
    assert all(len(z.encode()) <= 75 for z in text.split("\r\n"))
    return text.replace("\r\n ", "")


def test_termine_ics(wp, termine):
    r = wp.get("/termine.ics")
    assert r.status_code == 200 and r.headers["Content-Type"].startswith("text/calendar")
    text = _entfalten(r.content.decode())
    lang, zeit, vorbei = termine
    assert f"UID:termin-{vorbei}@" not in text
    block = next(b for b in text.split("BEGIN:VEVENT") if f"UID:termin-{lang}@" in b)
    assert f"DTSTART;VALUE=DATE:{date.today() - timedelta(days=1):%Y%m%d}" in block
    assert f"DTEND;VALUE=DATE:{date.today() + timedelta(days=2):%Y%m%d}" in block  # Ende zählt nicht mit
    assert r"SUMMARY:Testtermin\; lang\, mit Ümlauten" in block and r"LOCATION:Halle\, Köln" in block
    block = next(b for b in text.split("BEGIN:VEVENT") if f"UID:termin-{zeit}@" in b)
    assert "DTSTART:20270710T163000Z" in block and "DTEND" not in block  # Sommerzeit, kein erfundenes Ende


def test_einzelner_termin_und_link_im_artikel(wp, termine):
    seite = wp.get(f"/?p={termine[1]}").text
    link = re.search(r'href="([^"]+kalender=1)"[^>]*>In den Kalender<', seite)
    assert link
    r = wp.get(link[1].removeprefix(wp.url))
    assert r.headers["Content-Type"].startswith("text/calendar") and r.text.count("BEGIN:VEVENT") == 1
    assert "In den Kalender" not in wp.get(f"/?p={termine[2]}").text


def test_kalender_bei_beitrag_ohne_termin_fuehrt_zum_beitrag(wp, wp_cli):
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall ohne Termin', 'post_content' => 'x', 'post_status' => 'publish' ) );")
    r = wp.get("/testfall-ohne-termin/?kalender=1", allow_redirects=False)
    wp_cli(f"wp_delete_post( {pid}, true );")
    assert r.status_code == 302 and r.headers["Location"].endswith("/testfall-ohne-termin/")


def test_news_sitemap_nur_48_stunden(wp, wp_cli):
    r = wp_cli("""$neu = static fn( $t, $d ) => wp_insert_post( array( 'post_title' => $t, 'post_content' => 'x', 'post_status' => 'publish', 'post_date' => $d ) );
        $a = $neu( 'Testnews & <neu>', wp_date( 'Y-m-d H:i:s', time() - 47 * HOUR_IN_SECONDS ) );
        $b = $neu( 'Testnews alt', wp_date( 'Y-m-d H:i:s', time() - 49 * HOUR_IN_SECONDS ) );
        echo tamil_site_news_sitemap(); wp_delete_post( $a, true ); wp_delete_post( $b, true );""")
    wurzel = ET.fromstring(r)
    titel = [t.text for t in wurzel.findall("s:url/n:news/n:title", NS)]
    assert "Testnews &" in " ".join(titel) and "Testnews alt" not in titel
    assert {s.text for s in wurzel.iterfind(".//n:language", NS)} == {"de"}
    assert wp.get("/news-sitemap.xml").status_code == 404  # Testsystem: gesperrt wie die übrige Sitemap


def test_news_sitemap_in_robots_nur_im_echtbetrieb(wp, wp_cli):
    assert "news-sitemap" not in wp.get("/robots.txt").text
    code = ("add_filter( 'tamil_site_indexierbar', '__return_true' );"
            "echo tamil_site_news_sitemap_robots( \"User-agent: *\\n\", true ) . '|' . tamil_site_news_sitemap_robots( 'x', false );")
    an, aus = wp_cli(code).split("|")
    assert an.endswith("/news-sitemap.xml\n") and aus == "x"


def test_feed_mit_bild(wp):
    import xml.etree.ElementTree as ET

    wurzel = ET.fromstring(wp.get("/feed/").content)
    bilder = wurzel.findall(".//item/{http://search.yahoo.com/mrss/}content")
    assert bilder and all(b.get("url").startswith("http") for b in bilder)
    assert "/comments/feed/" not in wp.get("/").text
