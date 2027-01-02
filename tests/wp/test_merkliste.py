"""„Merken“ und /gemerkt/ (Theme, inc/merkliste.php, assets/js/merken.js): die Liste bleibt im Browser."""

import html
import json
import re

import pytest


def test_seite_und_knopf(wp, wp_cli, wp_sitzung):
    r = wp_sitzung.get(wp.url + "/gemerkt/", timeout=60)
    assert r.status_code == 200 and "<h1" in r.text and "merken.js" in r.text
    assert re.search(r"<meta name=.robots. content=.[^>]*noindex", r.text)
    assert "<title>Gemerkt" in r.text and "Zuletzt auf Tamil.de" in r.text
    assert "merken.js" not in wp_sitzung.get(wp.url + "/?tamil_eigene=gemerkt", timeout=60).text, "von außen wirkungslos"
    url = wp_cli("echo get_permalink( get_posts( array( 'numberposts' => 1 ) )[0] );").strip()
    seite = wp_sitzung.get(url, timeout=60).text
    daten = json.loads(html.unescape(re.search(r'data-merken="([^"]+)"', seite).group(1)))
    assert daten["u"] == url and daten["t"] and re.fullmatch(r"\d{4}-\d\d-\d\d", daten["d"])


def test_merken_zeigen_entfernen(wp, wp_cli):
    pw = pytest.importorskip("playwright.sync_api")
    urls = wp_cli("foreach ( get_posts( array( 'numberposts' => 2 ) ) as $p ) { echo get_permalink( $p ), ' '; }").split()
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        s = b.new_page(viewport={"width": 390, "height": 844})
        anfragen: list[str] = []
        s.goto(urls[0])
        # Fremde Adressen in der Liste werden nie gezeigt
        s.evaluate("localStorage.setItem('tamil_gemerkt', JSON.stringify([{u:'https://example.org/x',t:'Fremd'},{u:'javascript:alert(1)',t:'Boese'},{u:location.origin+'/a/',t:'<img src=x onerror=window.boese=1>'},7]))")
        for u in urls:
            s.goto(u)
            s.on("request", lambda r: anfragen.append(r.url))
            s.click("[data-merken]")
            assert s.get_attribute("[data-merken]", "aria-pressed") == "true"
        assert not [a for a in anfragen if "gemerkt" in a]
        s.click(".artikel__gemerkt a")
        s.wait_for_selector("[data-gemerkt] .karte")
        assert s.locator("[data-gemerkt] .titel").count() == 3 and not s.evaluate("window.boese")
        assert s.locator("[data-gemerkt] a").first.get_attribute("href") == urls[1], "das zuletzt Gemerkte zuerst"
        s.locator(".gemerkt__weg").first.click()
        assert s.text_content("[data-gemerkt-zeile]") == "2 Artikel für später."
        s.locator(".gemerkt__weg").first.click()
        assert s.text_content("[data-gemerkt-zeile]") == "3 Artikel für später."
        s.locator(".gemerkt__weg").first.click()
        s.goto(urls[1])
        assert s.text_content("[data-merken]") == "Merken"
        b.close()
