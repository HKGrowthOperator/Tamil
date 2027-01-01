"""Ladezeit: gekürztes Stylesheet, kleinere WebP-Fassungen, zweifache statt dreifacher Auflösung am Handy."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import requests

WURZEL = Path(__file__).resolve().parents[2]


def test_gekuerztes_stylesheet_ist_aktuell_und_wird_geladen(wp):
    assert subprocess.run([sys.executable, str(WURZEL / "wordpress/dev/css_klein.py"), "--pruefen"]).returncode == 0
    url = re.search(r"/assets/css/theme\.[a-z.]*css\?ver=[\d.]+", wp.get("/").text)[0]
    kurz = (WURZEL / "wordpress/themes/tamil/assets/css/theme.min.css").stat().st_mtime
    lang = (WURZEL / "wordpress/themes/tamil/assets/css/theme.css").stat().st_mtime
    assert ("theme.min.css" in url) == (kurz >= lang)


def test_kuerzen_laesst_zeichenketten_und_rechnungen_stehen():
    sys.path.insert(0, str(WURZEL / "wordpress/dev"))
    from css_klein import kuerzen

    css = """/* weg */ a :hover , b > c { content: "a ; /* bleibt */  b" ; width: calc( 100% - 2px + 1px ) ; }
    @media (min-width: 600px) { a:not(.x) { background: url(a;b.svg) ; } }"""
    assert kuerzen(css) == (
        'a :hover,b > c{content:"a ; /* bleibt */  b";width:calc( 100% - 2px + 1px )}'
        "@media (min-width: 600px){a:not(.x){background:url(a;b.svg)}}\n")


def test_webp_guete_und_sizes(wp_cli):
    r = json.loads(wp_cli("""$f = fn( $s ) => tamil_bild_sizes_handy( array( 'sizes' => $s ) )['sizes'] ?? '';
        echo wp_json_encode( array( apply_filters( 'wp_editor_set_quality', 86, 'image/webp' ), apply_filters( 'wp_editor_set_quality', 82, 'image/jpeg' ),
        $f( '(min-width: 1024px) 780px, calc(100vw - 32px)' ), $f( '100vw' ), $f( '(max-width: 300px) 100vw' ), $f( '' ) ) );"""))
    assert r[:2] == [78, 82]
    assert r[2] == "(min-width: 1024px) 780px, (min-resolution: 2.5dppx) calc(calc(100vw - 32px) * 0.67), calc(100vw - 32px)"
    assert r[3:] == ["(min-resolution: 2.5dppx) calc(100vw * 0.67), 100vw", "(max-width: 300px) 100vw", ""]


def test_lazy_bilder_ohne_auto_sizes(wp):
    """„sizes=auto“ hebelt die Regel für dreifache Pixeldichte in Chrome aus (ein Viertel mehr Bilddaten am Handy)."""
    html = wp.get("/").text
    assert "2.5dppx" in html and 'sizes="auto' not in html


@pytest.mark.parametrize(("pfad", "ziel"), [("/favicon.ico", "/assets/img/icon-32.png"), ("/apple-touch-icon.png", "/assets/img/apple-touch-icon.png")])
def test_zeichen_der_website_statt_wordpress_logo(wp, pfad, ziel):
    r = requests.get(wp.url + pfad, allow_redirects=False, timeout=30)
    assert r.status_code == 301 and r.headers["Location"].endswith("/themes/tamil" + ziel)


def test_vorschau_auf_fremden_websites_und_feed(wp, wp_cli):
    nr = wp_cli("echo get_posts( array( 'numberposts' => 1, 'fields' => 'ids' ) )[0];")
    html = requests.get(wp_cli(f"echo get_post_embed_url( {nr} );"), timeout=30).text
    assert "/assets/img/icon-192.png" in html and "w-logo" not in html and "wp-embed-comments" not in html.split("</style>")[-1]
    assert "<generator>" not in requests.get(wp.url + "/feed/", timeout=30).text


def test_langsames_netz_nichts_springt(wp):
    """Kommt das HTML stückweise an, darf Sichtbares nicht wandern (gemessen am 1.1.2027: Kino 0,24, Einreichen 0,30):
    Die Kuppel hängt an der Unterkante ihres Bereichs und steht darum am Ende; Auswahl und Filter sind nicht erst mit
    Skript da."""
    for pfad in ("/", "/category/kino/", "/events/"):
        html = requests.get(wp.url + pfad, timeout=30).text
        for bereich in re.findall(r'<section class="woche.*?</section>\s', html, re.S):
            kuppel = bereich.find("signatur--flaeche")
            assert kuppel > bereich.rfind('class="titel'), pfad
        assert '<div class="filter" hidden' not in html
    kontakt = requests.get(wp.url + "/kontakt/", timeout=30).text
    assert not re.search(r'<ul class="formular-wahl"[^>]* hidden', kontakt)
    einreichen = requests.get(wp.url + "/einreichen/", timeout=30).text
    if 'href="#tf-' in einreichen:
        assert re.search(r'<ul class="formular-wahl">\s*<li>\s*<a class="chip" href="#tf-', einreichen)
