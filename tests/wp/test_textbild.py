"""Schrift und Bilder überlappen sich nie (Luis, 3.12.2026: „dass man alles sieht, Schrift und Fotos, und dass es sich
nicht überlappt. Das darf auf gar keinen Fall so sein.“).

wordpress/dev/textbild.mjs schneidet auf Startseite, Rubrik, Kino, Terminen, einem Artikel, Suche, Verzeichnis, Werben
und Kontakt bei 390, 820, 1024, 1100, 1280 und 1440 px jede sichtbare Textzeile mit jedem Bild und sucht abgeschnittene
oder auslaufende Schrift. Schrift steht nie auf einem Bild („Die Schrift muss einzeln sein“): Auf Bildern stehen nur
das Rubrik-Schild, das Schild „Symbolbild“ und der Punktbogen; Werbemittel nach F3 weist das Skript getrennt aus. Der Test verlangt null Funde und prüft, dass wirklich gemessen wurde.
"""

import json
import pathlib
import shutil
import subprocess

import pytest

BREITEN = (390, 820, 1024, 1100, 1280, 1440)


def test_keine_ueberlappung_von_schrift_und_bild_und_keine_abgeschnittene_schrift(wp, tmp_path):
    skript = pathlib.Path(__file__).resolve().parents[2] / "wordpress" / "dev" / "textbild.mjs"
    if not shutil.which("node"):
        pytest.skip("node fehlt")
    bericht = tmp_path / "textbild.json"
    lauf = subprocess.run(["node", str(skript), wp.url, "--json", str(bericht)], capture_output=True, text=True, timeout=900, cwd=skript.parents[2])
    if lauf.returncode == 2 and "Cannot find module" in lauf.stderr:
        pytest.skip("Playwright für Node fehlt")
    zeilen = lauf.stdout.splitlines()
    assert lauf.returncode == 0, "Schrift und Bild überlappen oder Schrift ist abgeschnitten:\n" + "\n".join(z for z in zeilen if not z.startswith("ok"))[-3000:] + lauf.stderr[-500:]
    daten = json.loads(bericht.read_text(encoding="utf-8"))
    # jede der neun Seiten bei allen sechs Breiten, und es gab wirklich Text und Bilder zu vergleichen
    seiten = {d["pfad"] for d in daten}
    assert len(seiten) >= 9 and {"/", "/category/kino/", "/events/", "/verzeichnis/", "/werben/", "/kontakt/"} <= seiten, seiten
    for pfad in seiten:
        assert {d["breite"] for d in daten if d["pfad"] == pfad} == set(BREITEN), pfad
    assert all(d["funde"] == [] for d in daten)
    quelle = skript.read_text(encoding="utf-8")
    assert ".imbild" not in quelle.split("const AUSNAHME_TEXT")[1].split("\n")[0], "keine Ausnahme mehr für Titel im Bild"
    start = [d for d in daten if d["pfad"] == "/"]
    assert all(d["texte"] > 100 and d["bilder"] > 20 and d["paare"] > 2000 for d in start), "die Startseite ist gemessen"
    assert sum(d["paare"] for d in daten) > 50000
