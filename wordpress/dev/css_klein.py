#!/usr/bin/env python3
"""Kürzt assets/css/theme.css zu theme.min.css (ohne Kommentare und überflüssige Leerzeichen; halbiert die Übertragung).

Aufruf nach jeder Änderung an theme.css: python3 wordpress/dev/css_klein.py
Mit --pruefen nur vergleichen (lint.sh): Fehler, wenn die gekürzte Datei nicht zum Original passt.
"""

import re
import sys
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "themes/tamil/assets/css"


def kuerzen(css: str) -> str:
    fest: list[str] = []

    def merken(m: re.Match) -> str:
        if m[0].startswith("/*"):
            return " "
        fest.append(m[0])
        return f"\x00{len(fest) - 1}\x00"

    # Zeichenketten und url(…) bleiben unangetastet, Kommentare fallen weg
    css = re.sub(r"/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|url\(\s*[^\"')\s][^)]*\)", merken, css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r" ?([{};,]) ?", r"\1", css)
    css = re.sub(r"(?<=[{;])([\w-]+) ?: ?(?=[^{}]*[;}])", r"\1:", css)
    css = css.replace(";}", "}").strip()
    return re.sub(r"\x00(\d+)\x00", lambda m: fest[int(m[1])], css) + "\n"


if __name__ == "__main__":
    neu = kuerzen((CSS / "theme.css").read_text(encoding="utf-8"))
    ziel = CSS / "theme.min.css"
    if "--pruefen" in sys.argv:
        if not ziel.exists() or ziel.read_text(encoding="utf-8") != neu:
            sys.exit("theme.min.css ist nicht aktuell: python3 wordpress/dev/css_klein.py")
    else:
        ziel.write_text(neu, encoding="utf-8")
        print(f"theme.min.css: {len(neu.encode()) // 1024} KB")
