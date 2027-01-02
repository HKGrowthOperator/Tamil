"""Hero der Startseite (Theme 4.1.0, Luis 8.12.2026): Bild über die ganze Breite, das von selbst zur Seite
weiterwischt, ohne Pfeile; weiße Schrift unten auf dem Bild, ohne Pause-Knopf (4.1.2, Luis 12.12.2026); der Wow-Aufmacher ist entfernt.

- HTML: der Hero steht als Erstes im Inhalt, höchstens fünf Beiträge, mindestens zwei, wenn die Daten es hergeben;
  keine Pfeile; Striche und Pausenknopf sind Knöpfe mit Namen; erstes Bild mit Vorrang, die übrigen „lazy“;
  nichts vom Text liegt im Bild; kein Hero-Beitrag steht darunter in den Top-Meldungen oder der Liste „Neueste“.
- Browser: wechselt nach rund sechs Sekunden, hält beim Überfahren und über den Knopf, wechselt nicht bei
  „Bewegung reduzieren“, die Bandhöhe bleibt beim Wechsel gleich.
"""

import pathlib
import re
import shlex

import pytest
from wp_umgebung import WP_CLI

WURZEL = pathlib.Path(__file__).resolve().parents[2]
THEME = WURZEL / "wordpress" / "themes" / "tamil"
PFEILE = re.compile(r"pfeil|arrow|prev|next|vorher|zurueck|weiter-knopf", re.I)


def _hero(seite):
    start = seite.index('<section class="hero')
    return seite[start:seite.index("</section>", start)]


def _links(html):
    return re.findall(r'href="([^"]+)"', html)


def test_hero_steht_oben_mit_mehreren_bildern_und_ohne_pfeile(wp):
    seite = wp.get("/").text
    assert seite.count('<section class="hero') == 1 and 'aria-roledescription="Karussell"' in seite
    hero = _hero(seite)
    inhalt = seite[seite.index("<main"):]
    assert inhalt.index('<section class="hero') < inhalt.index("<h2"), "der Hero steht vor allen Blöcken der Startseite"
    bilder = re.findall(r"<a class=\"hero__bild[^>]*>\s*(?:<span[^>]*></span>\s*)?(<img[^>]*>)", hero)
    texte = re.findall(r'<div class="hero__text[ "][^>]*>', hero)
    assert 2 <= len(bilder) <= 5 and len(texte) == len(bilder), (len(bilder), len(texte))
    assert 'fetchpriority="high"' in bilder[0] and 'loading="lazy"' not in bilder[0]
    assert all('loading="lazy"' in b and "fetchpriority" not in b for b in bilder[1:])
    # keine Pfeile: weder Klassen noch Namen, die nach Vor/Zurück klingen; die einzigen Knöpfe sind die Striche
    knoepfe = re.findall(r"<button[^>]*>", hero)
    assert len(knoepfe) == len(bilder), knoepfe
    for knopf in knoepfe:
        assert "hero__strich" in knopf, knopf
        assert not PFEILE.search(re.sub(r'aria-label="[^"]*"', "", knopf)), knopf
    assert not re.search(r'class="[^"]*(pfeil|arrow|prev|next)', hero, re.I)
    striche = [k for k in knoepfe if "hero__strich" in k]
    assert all(re.search(rf'aria-label="Beitrag {i} von {len(bilder)}: [^"]+"', k) for i, k in enumerate(striche, 1)), striche
    assert "hero__pause" not in hero and "data-hero-pause" not in hero, "kein Knopf zum Anhalten (Luis, 11.12.2026)"
    # ohne Skript steht der erste Beitrag; die Bedienung erscheint erst mit Skript
    assert re.search(r'class="hero__bedienung"[^>]*hidden', hero)
    assert "ist-aktiv" in texte[0] and all("inert" in t and 'aria-hidden="true"' in t for t in texte[1:])
    # Aufbau: im Bildteil stehen nur Bilder; Titel und Dachzeile stehen im Band, das seit 4.1.2 unten auf dem Foto liegt
    buehne = hero[hero.index("hero__buehne"):hero.index("hero__band")]
    assert "hero__titel" not in buehne and "imbild" not in buehne and "<h2" not in buehne
    band = hero[hero.index("hero__band"):]
    assert band.count('class="hero__titel') == len(bilder) and band.count("hero__dach") == len(bilder) and "hero__bogen" in band


def test_hero_beitraege_stehen_nicht_noch_einmal_darunter(wp):
    seite = wp.get("/").text
    hero = _hero(seite)
    oben = set(_links(hero))
    assert len(oben) >= 2
    start = seite.index('<section class="top"')
    top = seite[start:seite.index("</section>", start)]
    assert 'class="top__liste"' in top and re.search(r"<ol[^>]*>", top), "Liste „Neueste“ fehlt"
    darunter = _links(top)
    assert darunter and not oben & set(darunter), sorted(oben & set(darunter))
    assert len(darunter) == len(set(darunter)), "ein Beitrag steht doppelt in den Top-Meldungen"
    liste = top[top.index("top__liste"):]
    assert 1 <= liste.count("<li>") <= 6 and "<img" not in liste, "die Liste „Neueste“ hat keine Bilder"
    # Bilderpflicht im Raster: jedes Feld vor der Liste hat ein Bild und den Punktbogen
    felder = top[:top.index("top__liste")]
    assert felder.count("top__gross") == 1 and felder.count("<img") == felder.count("<article") == len(re.findall(r'class="signatur-ecke[ "]', felder)) >= 1


def test_wow_ist_entfernt(wp):
    seite = wp.get("/").text
    assert "wow.js" not in seite and 'class="wow' not in seite and "wow-decke" not in seite
    assert "hero.js" in seite
    assert not (THEME / "assets" / "js" / "wow.js").exists() and not (THEME / "inc" / "wow.php").exists()
    assert "hero.js" not in wp.get("/", params={"s": "Kino"}).text, "hero.js lädt nur auf der Startseite"


@pytest.fixture(scope="module")
def browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception as fehler:  # noqa: BLE001
            pytest.skip(f"Chromium fehlt: {fehler}")
        yield b
        b.close()


AKTIV = "[...document.querySelectorAll('[data-hero-text]')].findIndex((e) => e.classList.contains('ist-aktiv'))"


def test_hero_wechselt_von_selbst_und_haelt_an(wp, browser):
    seite = browser.new_page(viewport={"width": 1280, "height": 900})
    fehler = []
    seite.on("pageerror", lambda e: fehler.append(str(e)))
    seite.goto(wp.url + "/", wait_until="load")
    seite.mouse.move(700, 20)  # Maus im Kopf, nicht im Hero
    assert seite.evaluate(AKTIV) == 0
    hoehe = seite.evaluate("document.querySelector('.hero__band').getBoundingClientRect().height")
    seite.wait_for_timeout(6900)
    assert seite.evaluate(AKTIV) == 1, "nach rund sechs Sekunden steht der zweite Beitrag"
    assert seite.evaluate("document.querySelector('.hero__spur').style.transform").startswith("translate3d(-100%")
    assert seite.evaluate("document.querySelector('.hero__band').getBoundingClientRect().height") == hoehe, "das Band springt beim Wechsel nicht"
    assert seite.evaluate("[...document.querySelectorAll('[data-hero-text]')].map((e) => e.inert)") [:3] == [True, False, True]
    seite.locator(".hero__buehne").hover()
    seite.wait_for_timeout(7000)
    assert seite.evaluate(AKTIV) == 1, "beim Überfahren steht der Wechsel"
    # Schrift auf dem Bild: keine Farbfläche, Titel, Dachzeile und Balken weiß
    farben = seite.evaluate("""() => { const f = (q, e) => getComputedStyle(document.querySelector(q), e || null);
      return [f('.hero__band').backgroundColor, f('.hero').backgroundColor, f('.hero__text.ist-aktiv .hero__titel a').color,
              f('.hero__text.ist-aktiv .hero__dach').color, f('.hero__strich[aria-current] > span').backgroundColor]; }""")
    assert farben[0] == farben[1] == "rgba(0, 0, 0, 0)", farben  # keine Farbfläche, nur der Verlauf
    assert farben[2] == farben[3] == farben[4] == "rgb(255, 255, 255)", farben
    # Schrift auf dem Bild (Luis, 12.12.2026): der Textblock liegt ganz im Foto
    lage = seite.evaluate("""() => { const b = document.querySelector('.hero__buehne').getBoundingClientRect(),
      t = document.querySelector('.hero__band').getBoundingClientRect(); return [b.top, b.bottom, t.top, t.bottom]; }""")
    assert lage[2] >= lage[0] and abs(lage[3] - lage[1]) <= 1, lage
    seite.locator("[data-hero-strich]").nth(2).click()
    assert seite.evaluate(AKTIV) == 2, "ein Strich schaltet direkt"
    assert seite.evaluate("document.querySelectorAll('.hero button:not(.hero__strich)').length") == 0, "keine Pfeile und kein Pause-Knopf im DOM"
    assert seite.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    assert not fehler, fehler
    seite.close()


def test_hero_ohne_wechsel_bei_reduzierter_bewegung(wp, browser):
    kontext = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    seite = kontext.new_page()
    seite.goto(wp.url + "/", wait_until="load")
    seite.mouse.move(700, 20)
    seite.wait_for_timeout(7500)
    assert seite.evaluate(AKTIV) == 0, "mit „Bewegung reduzieren“ bleibt der erste Beitrag stehen"
    assert seite.locator("[data-hero-pause]").count() == 0
    seite.locator("[data-hero-strich]").nth(2).click()
    assert seite.evaluate(AKTIV) == 2
    kontext.close()


def test_quadratisches_bild_steht_im_aufmacher_ganz(wp, browser):
    """Theme 4.4.1: Quadratische Bilder (Instagram) werden ab Tablet nicht beschnitten, das Bild steht ganz rechts."""
    import subprocess
    if not WP_CLI:
        pytest.skip("WP_TEST_WP_CLI fehlt")
    php = lambda c: subprocess.run([*shlex.split(WP_CLI), "eval", c], capture_output=True, text=True, check=True).stdout  # noqa: E731
    neu = php("$b = imagecreatetruecolor( 1200, 1200 ); imagefill( $b, 0, 0, imagecolorallocate( $b, 30, 120, 90 ) ); ob_start(); imagejpeg( $b );"
              " $f = wp_upload_bits( 'quadrat.jpg', null, ob_get_clean() ); require_once ABSPATH . 'wp-admin/includes/image.php';"
              " $p = wp_insert_post( array( 'post_title' => 'Quadratischer Test', 'post_status' => 'publish', 'post_content' => 'Text' ) );"
              " $a = wp_insert_attachment( array( 'post_mime_type' => 'image/jpeg', 'post_title' => 'q' ), $f['file'], $p );"
              " wp_update_attachment_metadata( $a, wp_generate_attachment_metadata( $a, $f['file'] ) ); set_post_thumbnail( $p, $a ); echo $p . ' ' . $a;").split()
    try:
        for breite in (820, 1280):
            s = browser.new_page(viewport={"width": breite, "height": 850})
            s.goto(wp.url + "/", wait_until="load")
            m = s.evaluate("""(() => { const r = document.querySelector('.hero__bild--hoch'), i = r.querySelector('img');
                return { b: i.offsetWidth, h: i.offsetHeight, rahmen: r.clientHeight, rechts: i.offsetLeft + i.offsetWidth - r.clientWidth, quer: document.documentElement.scrollWidth - innerWidth }; })()""")
            s.close()
            assert abs(m["b"] - m["h"]) <= 1 and abs(m["h"] - m["rahmen"]) <= 1 and abs(m["rechts"]) <= 1 and m["quer"] <= 0, m
    finally:
        php(f"wp_delete_attachment( {int(neu[1])}, true ); wp_delete_post( {int(neu[0])}, true );")
