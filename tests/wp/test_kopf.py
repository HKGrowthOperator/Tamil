"""Roter Kopf mit weißer Wortmarke „tamil.de“ (Theme 4.1.0, Luis 8.12.2026; ersetzt den weißen Kopf A vom 3.12.2026).

- Logo ist überall die Wortmarke (design/inhalte/logo-wortmarke.png, 1920 × 519): im roten Kopf und in der stehenden
  Rubrikzeile die weiße Fassung, im weißen Fuß die Fassung in Tamil-Rot. Die alte Logodatei (mit den Zeilen unter der
  Wortmarke) kommt im HTML nicht mehr vor.
- Aufbau: eine rote Zeile (Wortmarke, Rubriken, Datum/Suche), direkt darunter die schwarze Zeile „Neu“.
- Im Browser bei 390, 820, 1024, 1100, 1280 und 1440 px (wordpress/dev/kopfmasse.mjs): Kopf Tamil-Rot, Zeile „Neu“
  schwarz, Logo groß genug, nichts überschneidet sich („Nichts überlappt“), nichts ist abgeschnitten, der stehende
  Kopf zeigt die Wortmarke, die Rubriken reagieren auf die Maus, und beim Laden und Scrollen springt nichts (CLS 0).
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
    for name, hoehe in (("wortmarke.webp", 68), ("wortmarke-2x.webp", 136), ("wortmarke.png", 144),
                        ("wortmarke-weiss.webp", 68), ("wortmarke-weiss-2x.webp", 136), ("wortmarke-weiss.png", 144)):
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
            datei = "wortmarke" if klasse == "fuss__logo" else "wortmarke-weiss"  # weiß auf Rot, Rot auf dem weißen Fuß
            assert f"/assets/img/{datei}.webp" in img and f"/assets/img/{datei}-2x.webp 2x" in img and 'alt="tamil.de"' in img, (pfad, klasse, img)
            breite, hoehe = (int(re.search(rf'{a}="(\d+)"', img).group(1)) for a in ("width", "height"))
            assert abs(breite / hoehe - VERHAELTNIS) < 0.02, f"{pfad} {klasse}: {breite} × {hoehe} ist nicht 1920 : 519"


def test_kopf_aufbau_neu_datum_und_suche(wp, pfade):
    seite = wp.get("/").text
    kopf = seite[seite.index('<header class="kopf">'):seite.index("</header>")]
    assert 'class="kopfzeile' not in kopf, "die eigene schmale Zeile über dem Logo gibt es nicht mehr"
    # eine Zeile: Wortmarke, Rubriken, Datum/Suche; die Zeile „Neu“ folgt direkt nach dem Kopf und vor dem Inhalt
    assert kopf.index("kopf__logo") < kopf.index('class="band"') < kopf.index("kopf__dienst") and "kopf__neu" not in kopf
    nach = seite[seite.index("</header>") + len("</header>"):]
    assert re.match(r'\s*<nav class="kopf__neu kopf__neu--ueber-bild"', nach), nach[:120]  # Startseite: über dem Hero
    neu = nach[:nach.index("</nav>")]
    assert ">Neu</strong>" in neu and re.search(r'<time class="kopf__neu-datum" datetime="\d{4}-\d\d-\d\d">', neu)
    neu = neu[:neu.index("kopf__neu-rechts")]  # rechts folgen Datum und Social-Icons (4.2.0)
    links = re.findall(r"<a href=[^>]*>(.*?)</a>", neu, re.S)
    assert 1 <= len(links) <= 2 and all(all(f"neu__{f}" in a for f in ("kurz", "lang", "voll")) for a in links), links
    for a in links:  # jede Fassung endet am Wortende: höchstens 26 / 44 / 72 Zeichen plus Auslassung
        for fassung, grenze in (("kurz", 26), ("lang", 44), ("voll", 72)):
            text = re.search(rf'neu__{fassung}">(.*?)</span>', a, re.S).group(1)
            assert len(re.sub(r"&[a-z#0-9]+;", "x", text)) <= grenze + 2, (fassung, text)
    assert re.search(r'<time class="kopf__datum" datetime="\d{4}-\d\d-\d\d">', kopf)
    form = re.search(r'<form class="kopf__suchfeld" role="search" aria-label="[^"]+" method="get" action="([^"]+)">(.*?)</form>', kopf, re.S)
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
        assert w["logo"] >= (38 if desktop else 34), w
        assert w["cls"] <= 0.001, w
        # 4.3.1: oben und stehend fest Tamil-Rot, ohne Filter
        assert w["farbeKopf"] == "rgb(181, 34, 36)" and w["farbeSteht"] == "rgb(181, 34, 36)" and w["glas"] == "none", w
        assert w["farbeNeu"] == ("rgba(0, 0, 0, 0.66)" if w["pfad"] == "/" else "rgb(0, 0, 0)"), w
        # Social-Icons: Handy und Tablet in der Kopfzeile, Desktop in der Zeile „Neu“; Facebook hat keine Adresse
        assert w["folgen"] == [{"ort": "neu" if desktop else "kopf", "netze": ["instagram", "whatsapp"]}], w
        if desktop:  # eine rote Zeile von 64 px mit Wortmarke 38 px, darunter „Neu“ 44 px = 108 px; stehend die ganze rote Zeile
            assert (w["logo"], w["kopf"], w["band"], w["neu"], w["gesamt"], w["leiste"], w["leisteLogo"]) == (38, 64, 64, 44, 108, 64, 38), w
            assert w["hover"] == {"farbe": "rgb(181, 34, 36)", "punkt": "1"}, w
        if handy:  # 56 (Wortmarke 34) + 49 (Rubriken mit Linie) = 105 px rot, „Neu“ 44 px = 149 px; stehend 49 px mit Logo 20 px
            assert (w["logo"], w["kopf"], w["band"], w["neu"], w["gesamt"], w["leiste"], w["leisteLogo"]) == (34, 105, 49, 44, 149, 49, 20), w


def test_rubriken_in_ruhe_ohne_punktrest_bei_doppelter_pixeldichte(wp):
    """Die Punkte der Rubriken (Tamil Dots beim Überfahren) hinterlassen in Ruhe nichts: Das Band ist neben der Schrift
    reines Tamil-Rot, auch bei deviceScaleFactor 2. """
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
        seite.mouse.move(5, 700)
        seite.wait_for_timeout(700)
        # Streifen unter der Schrift der ersten Rubrik: dort stünden die Punktreste (Raster 8 px, von unten)
        k = seite.evaluate("(() => { const b = document.querySelector('.band__liste a').getBoundingClientRect(); return [b.left, b.bottom - 10, b.width, 8]; })()")
        bild = Image.open(io.BytesIO(seite.screenshot(clip={"x": k[0], "y": k[1], "width": k[2], "height": k[3]}))).convert("RGB")
        browser.close()
    farben = {f for _, f in bild.getcolors(maxcolors=100000)}
    assert farben == {(181, 34, 36)}, f"Punktreste im Band: {sorted(farben)[:8]}"


def test_geoeffnete_rubrik_bleibt_rot_und_wird_nur_beim_ueberfahren_weiss(wp):
    """Luis, 12.12.2026: Der Kopf ist durchgehend rot. Die geöffnete Rubrik hat kein weißes Feld (rot, Schrift weiß);
    weiß mit roter Schrift wird eine Rubrik nur beim Überfahren (Tamil Dots)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as fehler:  # noqa: BLE001
            pytest.skip(f"Chromium fehlt: {fehler}")
        seite = browser.new_page(viewport={"width": 1280, "height": 800})
        seite.goto(wp.url + "/category/kino/", wait_until="load")
        seite.mouse.move(5, 700)
        lesen = "(() => { const a = document.querySelector('.band__liste a[aria-current]'); const s = getComputedStyle(a); return [s.backgroundColor, s.color]; })()"
        ruhe = seite.evaluate(lesen)
        seite.locator(".band__liste a[aria-current]").hover()
        seite.wait_for_timeout(800)
        drauf = seite.evaluate(lesen)
        browser.close()
    assert ruhe == ["rgba(0, 0, 0, 0)", "rgb(255, 255, 255)"], ruhe
    assert drauf[1] == "rgb(181, 34, 36)", drauf


def test_kopf_ist_rot_auch_ohne_zusatzebenen_und_in_ruhe_ohne_weiss(wp):
    """Luis, 25.12.2026: Der Kopf soll rot sein und sich beim Draufgehen weiß färben. Die Farbe steht am Kopf selbst:
    Ohne Skript und ohne jede ::before/::after-Ebene bleibt er rot, oben und gescrollt. Die weiße Punktebene wird in
    Ruhe nicht gezeichnet und erscheint nur beim Überfahren."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    farben = """(() => ['.kopf', '.band', '.mehr summary'].map(q => getComputedStyle(document.querySelector(q)).backgroundColor))()"""
    ebene = "(() => [...document.querySelectorAll('.band__liste a, .mehr summary')].map(a => getComputedStyle(a, '::before').visibility))()"
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as fehler:  # noqa: BLE001
            pytest.skip(f"Chromium fehlt: {fehler}")
        for breite in (390, 1280):
            ohne = browser.new_context(viewport={"width": breite, "height": 800}, java_script_enabled=True).new_page()
            ohne.route("**/assets/js/app.js*", lambda r: r.abort())
            ohne.goto(wp.url + "/", wait_until="load")
            ohne.add_style_tag(content=".kopf *::before, .kopf *::after, .kopf::before, .kopf::after { display: none !important; }")
            for y in (0, 900):
                ohne.evaluate(f"window.scrollTo(0, {y})")
                assert ohne.evaluate(farben) == ["rgb(181, 34, 36)"] * 3, (breite, y)
            ohne.close()
        seite = browser.new_page(viewport={"width": 1280, "height": 800})
        seite.goto(wp.url + "/", wait_until="load")
        seite.mouse.move(5, 700)
        seite.wait_for_timeout(700)
        assert set(seite.evaluate(ebene)) == {"hidden"}
        seite.locator(".band__liste a").first.hover()
        seite.wait_for_timeout(700)
        drauf = seite.evaluate(ebene)
        browser.close()
    assert drauf[0] == "visible" and set(drauf[1:]) == {"hidden"}, drauf


def _folgen(html: str, klasse: str) -> list[tuple[str, str, str]]:
    """(Netz, Adresse, aria-label) der Social-Icons einer Reihe, in der Reihenfolge im HTML."""
    reihe = re.search(rf'<ul class="folgen {klasse}"[^>]*>(.*?)</ul>', html, re.S)
    if not reihe:
        return []
    return [(m.group(3), m.group(1), m.group(2)) for m in re.finditer(
        r'<a href="([^"]+)" target="_blank" rel="noopener" aria-label="([^"]+)" title="[^"]+" data-netz="([a-z]+)"><svg class="ico" aria-hidden="true"><use href="#i-[a-z]+"/></svg></a>', reihe.group(1))]


def test_social_icons_im_kopf_reihenfolge_namen_und_nur_mit_adresse(wp):
    """Luis, 12.12.2026: „Oben sollen die Icons sein von Instagram, Facebook und WhatsApp.“ Reihenfolge Instagram,
    Facebook, WhatsApp; jedes Icon erscheint nur mit hinterlegter Adresse. Für Facebook ist keine hinterlegt (auf
    tamil.de nicht verlinkt, nichts erfunden): Es erscheint erst, wenn die Adresse im Customizer steht."""
    import shlex

    from wp_umgebung import WP_CLI
    if not WP_CLI:
        pytest.skip("WP_TEST_WP_CLI fehlt")

    def wp_cli(*teile):
        subprocess.run([*shlex.split(WP_CLI), *teile], capture_output=True, text=True, check=True)

    seite = wp.get("/").text
    kopf = seite[seite.index('<header class="kopf">'):seite.index("</header>")]
    neu = seite[seite.index('<nav class="kopf__neu'):]
    neu = neu[:neu.index("</nav>")]
    soll = [("instagram", "https://www.instagram.com/tamil_de/", "Tamil.de auf Instagram"),
            ("whatsapp", "https://whatsapp.com/channel/0029VaFIN43KWEKo3BGoE13t", "Tamil.de auf WhatsApp")]
    assert _folgen(kopf, "folgen--kopf") == soll, _folgen(kopf, "folgen--kopf")
    assert _folgen(neu, "folgen--neu") == soll, _folgen(neu, "folgen--neu")
    assert "facebook" not in kopf.split('class="mehr__paneel"')[0] and 'data-netz="facebook"' not in seite
    # die Icons stehen in der Kopfzeile links neben der Lupe
    assert kopf.index("folgen--kopf") < kopf.index('class="kopf__suche"')
    # mit Adresse erscheint Facebook zwischen Instagram und WhatsApp
    wp_cli("theme", "mod", "set", "tamil_social_facebook", "https://www.facebook.com/beispiel-nur-im-test")
    try:
        mit = wp.get("/").text
        netze = [n for n, _, _ in _folgen(mit[mit.index('<header class="kopf">'):mit.index("</header>")], "folgen--kopf")]
        assert netze == ["instagram", "facebook", "whatsapp"], netze
        assert 'aria-label="Tamil.de auf Facebook"' in mit
    finally:
        wp_cli("theme", "mod", "remove", "tamil_social_facebook")
    assert 'data-netz="facebook"' not in wp.get("/").text
