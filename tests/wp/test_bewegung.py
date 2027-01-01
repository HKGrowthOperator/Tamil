"""Mehr Bewegung (Theme 4.2.0; Luis, 12.12.2026: „generell muss auf die Seite mehr Animation rein“).

Baut auf Bewegung D auf (assets/js/app.js, theme.css). Geprüft wird, was dabei nie kaputtgehen darf:
- Ohne JavaScript und mit „Bewegung reduzieren“ ist alles sofort sichtbar, nichts wartet auf ein Skript.
- Mit Bewegung erscheint beim Scrollen alles (jede Einheit bekommt .da), die rote Linie der Blocktitel zieht auf.
- Überfahren einer Karte: Bild auf 1,04, Punktbogen wächst mit. Hero: das aktive Bild zoomt langsam.
- Antippen am Handy zeigt an Rubrik, „Mehr“ und Social-Icon denselben Zustand wie Überfahren (.gedrueckt).
"""

import pytest

# Läuft im Browser: sichtbare Elemente in <main>, die (noch) versteckt oder verschoben sind
VERSTECKT = """() => {
  const aus = [];
  for (const e of document.querySelectorAll('main *')) {
    if (e.closest('[hidden], [inert], .nur-vorlesen, .screen-reader-text, .hero__text:not(.ist-aktiv), svg, noscript, [aria-hidden="true"]')) continue;
    const s = getComputedStyle(e);
    if (s.display === 'none') continue;
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (parseFloat(s.opacity) < 0.99 || s.visibility === 'hidden' || (s.clipPath || '').includes('100%') || !['none', '0px'].includes(s.translate || 'none'))
      aus.push(e.tagName + '.' + String(e.className).split(' ')[0]);
  }
  return aus;
}"""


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


@pytest.mark.parametrize("name,optionen", [("ohne JavaScript", {"java_script_enabled": False}), ("Bewegung reduziert", {"reduced_motion": "reduce"})])
def test_ohne_skript_und_mit_reduzierter_bewegung_ist_alles_sofort_sichtbar(wp, browser, name, optionen):
    for pfad in ("/", "/category/kino/"):
        kontext = browser.new_context(viewport={"width": 1280, "height": 900}, **optionen)
        seite = kontext.new_page()
        seite.goto(wp.url + pfad, wait_until="load")
        seite.wait_for_timeout(500)
        versteckt = seite.evaluate(VERSTECKT)
        zustand = seite.evaluate("[document.documentElement.classList.contains('bewegt'), document.querySelectorAll('[data-art]').length]")
        kontext.close()
        assert not versteckt, f"{name} {pfad}: {versteckt[:8]}"
        assert zustand == [False, 0], f"{name} {pfad}: {zustand}"


def test_beim_scrollen_erscheint_alles_und_die_linie_zieht_auf(wp, browser):
    seite = browser.new_page(viewport={"width": 1280, "height": 900})
    fehler = []
    seite.on("pageerror", lambda e: fehler.append(str(e)))
    seite.goto(wp.url + "/", wait_until="load")
    seite.wait_for_timeout(1500)
    arten = seite.evaluate("""() => { const z = {}; for (const e of document.querySelectorAll('[data-art]'))
      for (const a of e.dataset.art.split(' ')) z[a] = (z[a] || 0) + 1; return z; }""")
    assert arten.get("linie", 0) >= 3 and arten.get("steigen", 0) >= 10, arten
    # die Liste „Neueste“ und die kleinen Kacheln der Rubrikblöcke gehören seit 4.2.0 dazu
    assert seite.evaluate("document.querySelectorAll('.top__liste li[data-art~=steigen]').length") >= 3
    # unter dem ersten Bildschirm wartet die Linie noch (scale 0), der Rand bleibt als Platz stehen
    offen = seite.evaluate("""() => { const e = document.querySelector('[data-art~="linie"]:not(.da)');
      if (!e) return null; const s = getComputedStyle(e, '::before'); return [s.scale, getComputedStyle(e).borderTopWidth, s.height]; }""")
    assert offen == ["0 1", "2px", "2px"], offen
    seite.evaluate("""async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 100)); } }""")
    seite.wait_for_timeout(2600)
    assert seite.evaluate("document.querySelectorAll('[data-art]:not(.da)').length") == 0
    # Der Aufmacher blättert von selbst; mitten im Wechsel ist sein Text kurz unsichtbar. Darum bis zu drei Versuche.
    for _ in range(3):
        rest = seite.evaluate(VERSTECKT)
        if not rest:
            break
        seite.wait_for_timeout(1200)
    assert not rest
    assert seite.evaluate("getComputedStyle(document.querySelector('[data-art~=linie]'), '::before').scale") in ("none", "1")
    assert seite.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0 and not fehler, fehler
    seite.close()


def test_karte_zoomt_beim_ueberfahren_und_der_punktbogen_geht_mit(wp, browser):
    seite = browser.new_page(viewport={"width": 1280, "height": 900})
    seite.goto(wp.url + "/", wait_until="load")
    seite.locator(".top__gross .rahmen").scroll_into_view_if_needed()
    seite.wait_for_timeout(1200)
    seite.locator(".top__gross .rahmen").hover()
    seite.wait_for_timeout(900)
    werte = seite.evaluate("""() => [getComputedStyle(document.querySelector('.top__gross .rahmen img')).transform,
      getComputedStyle(document.querySelector('.top__gross .signatur-ecke'), '::after').transform]""")
    seite.close()
    assert werte == ["matrix(1.04, 0, 0, 1.04, 0, 0)", "matrix(1.12, 0, 0, 1.12, 0, 0)"], werte


def test_hero_zoomt_langsam_und_der_text_kommt_beim_wechsel_gestaffelt(wp, browser):
    seite = browser.new_page(viewport={"width": 1280, "height": 900})
    seite.goto(wp.url + "/", wait_until="load")
    seite.mouse.move(700, 20)
    seite.wait_for_timeout(1500)
    lesen = "(() => { const b = document.querySelectorAll('.hero__bild.ist-aktiv'); return [b.length, b[0] ? new DOMMatrix(getComputedStyle(b[0].querySelector('img')).transform).a : 0]; })()"
    zahl, massstab = seite.evaluate(lesen)
    assert zahl == 1 and 1.0 < massstab < 1.06, (zahl, massstab)
    assert seite.evaluate("document.querySelector('.hero').classList.contains('hero--gewechselt')") is False, "beim Laden steht der Text sofort"
    seite.locator("[data-hero-strich]").nth(1).click()
    seite.mouse.move(700, 20)
    namen = seite.evaluate("[...document.querySelectorAll('.hero__text.ist-aktiv > *')].map((e) => [getComputedStyle(e).animationName, getComputedStyle(e).animationDelay])")
    assert [n for n, _ in namen] == ["hero-rein"] * len(namen) and len({v for _, v in namen}) == len(namen), namen
    seite.wait_for_timeout(1300)
    assert seite.evaluate("[...document.querySelectorAll('.hero__text.ist-aktiv > *')].every((e) => getComputedStyle(e).opacity === '1')")
    assert seite.evaluate("[...document.querySelectorAll('.hero__bild')].findIndex((b) => b.classList.contains('ist-aktiv'))") == 1
    seite.close()


def test_antippen_am_handy_zeigt_den_zustand_wie_beim_ueberfahren(wp, browser):
    kontext = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    seite = kontext.new_page()
    seite.goto(wp.url + "/", wait_until="load")
    seite.wait_for_timeout(600)
    cdp = kontext.new_cdp_session(seite)
    lesen = """(e) => [e.classList.contains('gedrueckt'), getComputedStyle(e).color, getComputedStyle(e, '::before').getPropertyValue('--punkt').trim(),
      getComputedStyle(e, '::before').backgroundColor]"""
    soll = {".band__liste li:nth-child(2) a": [True, "rgb(181, 34, 36)", "1"], ".mehr summary": [True, "rgb(181, 34, 36)", "1"]}
    for wahl in (*soll, ".folgen--kopf a"):
        ziel = seite.locator(wahl).first
        kasten = ziel.bounding_box()
        punkt = {"x": round(kasten["x"] + kasten["width"] / 2), "y": round(kasten["y"] + kasten["height"] / 2), "id": 1}
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [punkt]})
        seite.wait_for_timeout(200)
        werte = ziel.evaluate(lesen)
        if wahl in soll:  # weiß mit Tamil Dots, Schrift Tamil-Rot
            assert werte[:3] == soll[wahl], (wahl, werte)
        else:  # Social-Icon: weiß gefüllt, Icon Tamil-Rot
            assert werte[:2] == [True, "rgb(181, 34, 36)"] and werte[3] == "rgb(255, 255, 255)", (wahl, werte)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        seite.wait_for_timeout(500)  # 0,22 s nach dem Loslassen ist der Zustand wieder weg
        assert ziel.evaluate("(e) => e.classList.contains('gedrueckt')") is False, wahl
    # die Navigation wartet nicht: ein Tippen auf eine Rubrik führt sofort dorthin
    with seite.expect_navigation():
        seite.locator(".band__liste li:nth-child(2) a").tap()
    kontext.close()
