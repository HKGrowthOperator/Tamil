#!/usr/bin/env python3
"""Wortmarke „tamil.de“ für das Theme bauen.

Quelle: `design/inhalte/logo-wortmarke.png` (1920 × 519, durchsichtiger Grund): das freigestellte Logo vom 20.11.2026
(`logo.png`, siehe `logo_freistellen.py`), oben auf die Wortmarke beschnitten (Luis, 3.12.2026).

Seit Theme 4.1.0 wird die Wortmarke umgefärbt, auf ausdrückliche Anweisung von Luis vom 8.12.2026 („das Weinrot muss
raus, auch aus dem Logo“, docs/abnahme/2026-12-08-neustart-frontend.md). Geändert wird nur die Farbe: Form und
Deckkraft (Alpha) jedes Pixels bleiben, nichts wird nachgezeichnet oder verzerrt. Zwei Fassungen:

    rot    „tamil“ in Tamil-Rot #B52224, „.de“ bleibt dunkelgrau (für weiße Flächen: Fuß, Schema, Teilenbild)
    weiß   alles weiß (für den roten Kopf und die stehende Leiste)

Rot und Grau werden am Farbton unterschieden (Rot deutlich über Grün). Verkleinert wird mit vormultipliziertem Alpha
(keine dunklen Säume).

    python3 design/inhalte/wortmarke_bauen.py

Schreibt nach wordpress/themes/tamil/assets/img/:
    wortmarke.webp, wortmarke-weiss.webp          252 × 68   1x
    wortmarke-2x.webp, wortmarke-weiss-2x.webp    503 × 136  2x
    wortmarke.png, wortmarke-weiss.png            533 × 144  Schema (Herausgeber-Logo, mindestens 112 px hoch), Rückfall
"""

from __future__ import annotations

import os

import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
WURZEL = os.path.abspath(os.path.join(HIER, "..", ".."))
QUELLE = os.path.join(HIER, "logo-wortmarke.png")
THEME = os.path.join(WURZEL, "wordpress", "themes", "tamil", "assets", "img")
KOPF = 68  # Höhe der 1x-Datei
ROT = (0xB5, 0x22, 0x24)  # Tamil-Rot
WEISS = (255, 255, 255)


def gefaerbt(bild: Image.Image, fassung: str) -> Image.Image:
    """Nur die Farbkanäle ersetzen; der Alphakanal bleibt Pixel für Pixel, wie er ist."""
    a = np.asarray(bild.convert("RGBA")).copy()
    r, g = a[..., 0].astype(int), a[..., 1].astype(int)
    if fassung == "weiss":
        a[..., :3] = WEISS
    else:
        rot = (r - g) > 40  # „tamil“ (weinrot); „.de“ ist grau, dort sind Rot und Grün fast gleich
        a[..., :3][rot] = ROT
    return Image.fromarray(a, "RGBA")


def verkleinert(bild: Image.Image, hoehe: int) -> Image.Image:
    breite = round(bild.width * hoehe / bild.height)
    return bild.convert("RGBa").resize((breite, hoehe), Image.LANCZOS).convert("RGBA")


def main() -> None:
    gross = Image.open(QUELLE).convert("RGBA")
    assert gross.size == (1920, 519), gross.size
    for fassung, zusatz in (("rot", ""), ("weiss", "-weiss")):
        farbig = gefaerbt(gross, fassung)
        assert farbig.getchannel("A").tobytes() == gross.getchannel("A").tobytes(), "Alpha muss unverändert bleiben"
        ziele = (
            (f"wortmarke{zusatz}.webp", verkleinert(farbig, KOPF), {"lossless": True, "method": 6}),
            (f"wortmarke{zusatz}-2x.webp", verkleinert(farbig, 2 * KOPF), {"lossless": True, "method": 6}),
            (f"wortmarke{zusatz}.png", verkleinert(farbig, 144), {"optimize": True}),
        )
        for name, bild, opts in ziele:
            pfad = os.path.join(THEME, name)
            bild.save(pfad, **opts)
            print(f"{name:26} {bild.width} × {bild.height}  {os.path.getsize(pfad) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
