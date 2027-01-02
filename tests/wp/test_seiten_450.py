"""Seiten und Raster (Theme 4.5.0, 1.1.2027): keine Lücken, keine verdeckten Gesichter, keine leeren Bereiche.

- Rubrik: zwölf Beiträge je Seite, davon ein Aufmacher und zwei daneben, neun im Raster; Bildkanten auf einer Linie.
- Große Bilder tragen kein Milchglas unter dem Titel, im Hero nur einen Saum unter den Strichen.
- Einreichen: mit Skript steht nur das gewählte Formular da, ohne Skript alle; eine Adresse mit #tf-… wählt aus.
- Keine Seite ist am Handy breiter als der Bildschirm.
"""

import json
import re

import pytest

SEITEN = ["/", "/category/news/", "/category/kino/", "/events/", "/production/", "/einreichen/", "/verzeichnis/", "/werben/", "/?s=tamil"]
FORMULARE = ["tf-event", "tf-beitrag", "tf-kooperation", "tf-werbung"]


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


def test_rubrik_geht_im_raster_auf(wp, browser):
    html = wp.get("/category/news/").text
    raster = re.search(r'<ul class="karten karten--raster">(.*?)</ul>', html, re.S)
    if "Seite 1 von" not in html or not raster:
        pytest.skip("zu wenige Beiträge in der Rubrik")
    assert raster.group(1).count("<li") == 9
    s = browser.new_page(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    s.goto(wp.url + "/category/news/", wait_until="load")
    gross = s.locator(".buehne .aufmacher .rahmen").bounding_box()
    klein = [k.bounding_box() for k in s.locator(".buehne__seite .rahmen").all()]
    s.close()
    assert len(klein) == 2
    assert abs(gross["y"] - klein[0]["y"]) <= 1
    assert abs(gross["y"] + gross["height"] - klein[1]["y"] - klein[1]["height"]) <= 1


def test_kein_milchglas_ueber_gesichtern(wp, browser):
    s = browser.new_page(viewport={"width": 390, "height": 844})
    s.goto(wp.url + "/category/news/", wait_until="load")
    assert s.evaluate("getComputedStyle(document.querySelector('.aufmacher .imbild'), '::before').backdropFilter") in ("none", "")
    s.goto(wp.url + "/", wait_until="load")
    saum, bild = s.evaluate("[parseFloat(getComputedStyle(document.querySelector('.hero'), '::before').height), document.querySelector('.hero').offsetHeight]")
    s.close()
    assert saum < 0.25 * bild


def test_einreichen_zeigt_ein_formular(wp, browser):
    s = browser.new_page(viewport={"width": 390, "height": 844})

    def offen():
        return [f for f in FORMULARE if s.locator(f"#{f}").is_visible()]

    s.goto(wp.url + "/einreichen/", wait_until="load")
    assert offen() == ["tf-event"]
    s.locator(".formular-wahl a[href='#tf-kooperation']").click()
    assert offen() == ["tf-kooperation"]
    assert s.locator(".formular-wahl a[aria-current]").count() == 1
    s.goto(wp.url + "/kontakt/", wait_until="load")
    s.goto(wp.url + "/einreichen/#tf-beitrag", wait_until="load")
    assert offen() == ["tf-beitrag"]
    s.close()
    ohne = browser.new_context(java_script_enabled=False)
    s = ohne.new_page()
    s.goto(wp.url + "/einreichen/", wait_until="load")
    assert offen() == FORMULARE
    ohne.close()


def test_kontakt_zeigt_ein_formular(wp, browser):
    s = browser.new_page(viewport={"width": 390, "height": 844})
    s.goto(wp.url + "/kontakt/#tf-event", wait_until="load")
    if not s.locator(".formular-wahl").count():
        pytest.skip("Einreichungen ausgeschaltet")
    sichtbar = [f.get_attribute("id") for f in s.locator(".kontakt__formular").all() if f.is_visible()]
    assert sichtbar == ["event-einreichen"]
    s.locator(".formular-wahl a").first.click()
    assert s.locator("#kontaktformular").is_visible() and not s.locator("#event-einreichen").is_visible()
    s.close()


def test_keine_seite_breiter_als_der_bildschirm(wp, browser):
    handy = browser.new_context(viewport={"width": 360, "height": 800}, is_mobile=True, has_touch=True)
    s = handy.new_page()
    zu_breit = []
    for pfad in SEITEN:
        s.goto(wp.url + pfad, wait_until="load")
        if s.evaluate("document.documentElement.scrollWidth") > 360:
            zu_breit.append(pfad)
    handy.close()
    assert not zu_breit


def test_ticketknopf_verschwindet_nach_dem_konzert(wp, wp_cli):
    """Customizer „Ticket-Knopf: letzter Tag“: am Tag selbst steht der Knopf noch da, danach nicht mehr."""
    alt = json.loads(wp_cli("echo wp_json_encode( array( get_theme_mod( 'tamil_production_ticket_url', null ), get_theme_mod( 'tamil_production_ticket_bis', null ) ) );"))
    try:
        wp_cli("set_theme_mod( 'tamil_production_ticket_url', 'https://example.com/karten' ); set_theme_mod( 'tamil_production_ticket_bis', current_time( 'Y-m-d' ) );")
        assert "https://example.com/karten" in wp.get("/production/").text
        wp_cli("set_theme_mod( 'tamil_production_ticket_bis', '2026-12-30' );")
        assert "https://example.com/karten" not in wp.get("/production/").text
        # ohne letzten Tag weiß niemand, ob das Konzert schon war: kein Knopf, dafür ein Punkt in der Übersicht
        wp_cli("remove_theme_mod( 'tamil_production_ticket_bis' );")
        assert "https://example.com/karten" not in wp.get("/production/").text
        punkte = wp_cli("wp_set_current_user( 1 ); echo wp_json_encode( array_column( tamil_ticket_uebersicht( array() ), 'url' ) );")
        assert "production_ticket_bis" in punkte
    finally:
        for name, wert in zip(("tamil_production_ticket_url", "tamil_production_ticket_bis"), alt):
            wp_cli(f"set_theme_mod( '{name}', {json.dumps(wert)} );" if wert else f"remove_theme_mod( '{name}' );")
