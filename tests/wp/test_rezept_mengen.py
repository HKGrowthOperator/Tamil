"""Mengenrechner (assets/js/rezept.js): Schreibweisen deutscher Rezepte, 4 auf 8 und zurück. Braucht nur den Browser."""

from pathlib import Path

import pytest

SKRIPT = Path(__file__).resolve().parents[2] / "wordpress/themes/tamil/assets/js/rezept.js"
DOPPELT = {
    "1 1/2 Tassen Reis": "3 Tassen Reis", "1½ TL Kurkuma": "3 TL Kurkuma", "0,5 l Wasser": "1 l Wasser", "200g Linsen": "400g Linsen",
    "1.000 g Kartoffeln": "2.000 g Kartoffeln", "2–3 Chilis": "4–6 Chilis", "500 ml bis 600 ml Brühe": "1.000 ml bis 1.200 ml Brühe",
    "1 Dose Kokosmilch (400 ml)": "2 Dose Kokosmilch (400 ml)", "3,5 % Milch, 200 ml": "3,5 % Milch, 400 ml", "Reis (200 g)": "Reis (400 g)",
    "200 g Reis und 100 ml Wasser": "400 g Reis und 200 ml Wasser", "Eine Prise Salz": "2 × Prise Salz", "ca. 20 Curryblätter": "ca. 40 Curryblätter",
    "7-Gewürz-Mischung": "7-Gewürz-Mischung", "Ein paar Curryblätter": "Ein paar Curryblätter", "Salz nach Geschmack": "Salz nach Geschmack",
}


def test_mengen_umrechnen():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        b = p.chromium.launch()
        seite = b.new_page()
        seite.set_content('<ul class="rezept-zutaten" data-menge="4" data-einheit="Personen">' + "".join(f"<li>{z}</li>" for z in DOPPELT) + "</ul>")
        seite.add_script_tag(content=SKRIPT.read_text(encoding="utf-8"))
        zutaten = "e => e.map( x => x.textContent.trim() )"
        for _ in range(4):
            seite.click("[aria-label^=Mehr]")
        assert seite.eval_on_selector_all("li", zutaten) == list(DOPPELT.values())
        assert seite.eval_on_selector_all("li.ist-fest", zutaten) == ["7-Gewürz-Mischung"]
        assert seite.is_visible(".rezept-hinweis")
        for _ in range(4):
            seite.click("[aria-label^=Weniger]")
        assert seite.eval_on_selector_all("li", zutaten) == list(DOPPELT)
        b.close()
