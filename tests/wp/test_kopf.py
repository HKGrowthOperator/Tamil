"""Kopf A „Groß und ruhig“ mit der Wortmarke „tamil.de“ (Theme 3.18.0, Luis 3.12.2026).

- Logo ist überall die Wortmarke (design/inhalte/logo-wortmarke.png, 1920 × 519): Kopf, stehende Leiste, Fuß, Schema.
  Die alte Logodatei (mit den Zeilen unter der Wortmarke) kommt im HTML nicht mehr vor.
- Im Browser bei 390, 820, 1024, 1100, 1280 und 1440 px (wordpress/dev/kopfmasse.mjs): Logo groß genug, nichts im Kopf
  überschneidet sich („Nichts überlappt“), nichts ist abgeschnitten, die stehende Leiste zeigt die Wortmarke, die
  Rubriken reagieren auf die Maus, und beim Laden und Scrollen springt nichts (CLS 0).
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

WURZEL = pathlib.Path(__file__).resolve().parents[2]
BILDER = WURZEL / "wordpress" / "themes" / "tamil" / "assets" / "img"
SKRIPT = WURZEL / "wordpress" / "dev" / "kopfmasse.mjs"
VERHAELTNIS = 1920 / 519
ALT = ("img/logo.webp", "img/logo-2x.webp", "img/logo.png")


@pytest.fixture(scope="module")
def pfade():
    """Startseite, ein Artikel und eine Rubrik des lokalen WordPress (Pfad ab der Wurzel)."""
    from wp_umgebung import URL, WP_CLI
    import shlex
    if not (URL and WP_CLI):
        pytest.skip("WP_TEST_URL/WP_TEST_WP_CLI fehlen")
    aus = subprocess.run([*shlex.split(WP_CLI), "eval",
                          "$p = get_posts( array( 'numberposts' => 1, 'category_name' => 'news' ) );"
                          " echo wp_json_encode( array( get_permalink( $p[0] ), get_category_link( get_category_by_slug( 'kino' ) ) ) );"],
                         capture_output=True, text=True, check=True).stdout
    artikel, rubrik = (u.replace(URL, "") for u in json.loads(aus))
    return ["/", artikel, rubrik]


def test_wortmarke_dateien_im_theme():
    from PIL import Image
    for name, hoehe in (("wortmarke.webp", 68), ("wortmarke-2x.webp", 136), ("wortmarke.png", 144)):
        with Image.open(BILDER / name) as bild:
            assert bild.height == hoehe and abs(bild.width / bild.height - VERHAELTNIS) < 0.02, (name, bild.size)
            assert bild.mode == "RGBA" and bild.getpixel((0, 0))[3] == 0, f"{name}: durchsichtiger Grund"
    with Image.open(WURZEL / "design" / "inhalte" / "logo-wortmarke.png") as quelle:
        assert quelle.size == (1920, 519)
    for name in ("logo.webp", "logo-2x.webp", "logo.png"):
        assert not (BILDER / name).exists(), f"alte Logodatei {name} liegt noch im Theme"


def test_html_zeigt_die_wortmarke_und_nie_die_alte_logodatei(wp, pfade):
    for pfad in pfade:
        seite = wp.get(pfad).text
        for alt in ALT:
            assert alt not in seite, f"{pfad}: alte Logodatei {alt} im HTML"
        logos = re.findall(r'<a class="(kopf__logo|band__logo|fuss__logo)"[^>]*>\s*(<img[^>]*>)', seite)
        assert [k for k, _ in logos] == ["kopf__logo", "band__logo", "fuss__logo"], f"{pfad}: {logos}"
        for klasse, img in logos:
            assert "/assets/img/wortmarke.webp" in img and "/assets/img/wortmarke-2x.webp 2x" in img and 'alt="tamil.de"' in img, (pfad, klasse, img)
            breite, hoehe = (int(re.search(rf'{a}="(\d+)"', img).group(1)) for a in ("width", "height"))
            assert abs(breite / hoehe - VERHAELTNIS) < 0.02, f"{pfad} {klasse}: {breite} × {hoehe} ist nicht 1920 : 519"


def test_kopf_aufbau_neu_datum_und_suche(wp, pfade):
    seite = wp.get("/").text
    kopf = seite[seite.index('<header class="kopf">'):seite.index("</header>")]
    assert 'class="kopfzeile' not in kopf, "die eigene schmale Zeile über dem Logo gibt es nicht mehr"
    assert kopf.index("kopf__logo") < kopf.index("kopf__neu") < kopf.index("kopf__dienst")
    neu = kopf[kopf.index("kopf__neu"):kopf.index("kopf__dienst")]
    links = re.findall(r"<a href=[^>]*>(.*?)</a>", neu, re.S)
    assert 1 <= len(links) <= 2 and all(all(f"neu__{f}" in a for f in ("kurz", "lang", "voll")) for a in links), links
    for a in links:  # jede Fassung endet am Wortende: höchstens 26 / 44 / 72 Zeichen plus Auslassung
        for fassung, grenze in (("kurz", 26), ("lang", 44), ("voll", 72)):
            text = re.search(rf'neu__{fassung}">(.*?)</span>', a, re.S).group(1)
            assert len(re.sub(r"&[a-z#0-9]+;", "x", text)) <= grenze + 2, (fassung, text)
    assert re.search(r'<time class="kopf__datum" datetime="\d{4}-\d\d-\d\d">', kopf)
    form = re.search(r'<form class="kopf__suchfeld" role="search" method="get" action="([^"]+)">(.*?)</form>', kopf, re.S)
    assert form and form.group(1).rstrip("/") == wp.url and 'type="search" name="s"' in form.group(2) and 'for="kopf-suche"' in form.group(2)
    assert seite.count('id="kopf-suche"') == 1 and seite.count('id="mehr-suche"') == 1
    treffer = wp.get("/", params={"s": "Kino"})
    assert treffer.status_code == 200 and 'value="Kino"' in treffer.text


def test_kopf_im_browser_gross_ohne_ueberschneidung(wp, pfade):
    if not shutil.which("node"):
        pytest.skip("node fehlt")
    lauf = subprocess.run(["node", str(SKRIPT), wp.url, "--json", *pfade], capture_output=True, text=True, timeout=600, cwd=WURZEL)
    if lauf.returncode == 2 and "Cannot find module" in lauf.stderr:
        pytest.skip("Playwright für Node fehlt")
    werte = json.loads(lauf.stdout)
    assert {w["breite"] for w in werte} == {390, 820, 1024, 1100, 1280, 1440} and len(werte) == 18
    verstoesse = [f'{w["breite"]} {w["pfad"]}: {v}' for w in werte for v in w["verstoesse"]]
    assert not verstoesse and lauf.returncode == 0, "\n".join(verstoesse) + lauf.stderr[-300:]
    for w in werte:
        desktop, handy = w["breite"] >= 1024, w["breite"] < 600
        assert w["logo"] >= (60 if desktop else 38), w
        assert w["cls"] <= 0.001, w
        if desktop:  # Maße der Vorschau design/richtungen/klar2/kopf/: 100 + 54 = 154 px, stehend 48 px mit Logo 26 px
            assert (w["logo"], w["weiss"], w["band"], w["gesamt"], w["leiste"], w["leisteLogo"]) == (68, 100, 54, 154, 48, 26), w
            assert w["hover"] == {"farbe": "rgb(102, 0, 0)", "punkt": "1"}, w
        if handy:  # 45 + 56 + 48 = 149 px, stehend 46 px mit Logo 20 px
            assert (w["logo"], w["weiss"], w["band"], w["gesamt"], w["leiste"], w["leisteLogo"]) == (40, 101, 48, 149, 46, 20), w


def test_rubriken_in_ruhe_ohne_punktrest_bei_doppelter_pixeldichte(wp):
    """Die Punkte der Rubriken (Tamil Dots beim Überfahren) hinterlassen in Ruhe nichts: Das Band ist neben der Schrift
    reines Titan, auch bei deviceScaleFactor 2."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    import io

    from PIL import Image
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as fehler:  # noqa: BLE001
            pytest.skip(f"Chromium fehlt: {fehler}")
        seite = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
        seite.goto(wp.url + "/", wait_until="load")
        seite.mouse.move(5, 500)
        seite.wait_for_timeout(700)
        # Streifen unter der Schrift der ersten Rubrik: dort stünden die Punktreste (Raster 8 px, von unten)
        k = seite.evaluate("(() => { const b = document.querySelector('.band__liste a').getBoundingClientRect(); return [b.left, b.bottom - 10, b.width, 8]; })()")
        bild = Image.open(io.BytesIO(seite.screenshot(clip={"x": k[0], "y": k[1], "width": k[2], "height": k[3]}))).convert("RGB")
        browser.close()
    farben = {f for _, f in bild.getcolors(maxcolors=100000)}
    assert farben == {(102, 0, 0)}, f"Punktreste im Band: {sorted(farben)[:8]}"
