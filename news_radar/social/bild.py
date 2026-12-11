"""Social-Bild im Hochformat 1080 × 1350 (Instagram 4:5, JPEG): Beitragsbild mit schmaler Logo-Leiste (F4 Frage 2,
Vorschlag zum Start) oder die Bildkarte „Grafik: Tamil.de“, wenn das Recht für soziale Netze fehlt (R4).

Ein Bild aus der KI trägt den Hinweis wie auf der Website in der Leiste (R8). Fremde Bilder lädt dieses Modul nie: das
Foto kommt aus der lokalen Datei des Radars. Gestaltung wie die vorhandene Bildkarte; das neue Design folgt später.
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .. import images

# Übergang: alter Sand-Look, wird im nächsten Schritt durch das Kartensystem ersetzt
# Farben aus DESIGN.md („modernes Community-Magazin“): Sand, Tinte, Rot aus dem Logo, Rubrikpunkte
ROT = (181, 40, 42)
SAND = (248, 239, 228)
SAND_2 = (242, 230, 217)
TINTE = (51, 41, 36)
TINTE_2 = (101, 88, 81)
RUBRIK_FARBEN = {
    "news": ROT, "kino": (138, 87, 174), "events": (218, 138, 17), "community": (61, 142, 83),
    "kueche": (201, 103, 54), "kultur": (52, 106, 172), "sport": (13, 146, 152), "entertainment": (198, 80, 133),
}

_FONT_DIR = Path(__file__).parents[1] / "fonts"
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def _font(size: int, schnitt: str = "ExtraBold") -> ImageFont.ImageFont:
    for path in [str(_FONT_DIR / f"Catamaran-{schnitt}.ttf"), *_FONT_CANDIDATES]:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    for width in range(40, 10, -2):
        lines = textwrap.wrap(text, width=width)
        if all(draw.textlength(line, font=font) <= max_width for line in lines):
            return lines
    return textwrap.wrap(text, width=12)


def _kolam(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, farbe: tuple[int, int, int], breite: int) -> None:
    """Kolam wie im Theme (assets/icons.svg): vier Blätter aus einer Linie, acht Punkte."""
    def p(x: float, y: float) -> tuple[float, float]:
        return cx + (x - 50) / 50 * r, cy + (y - 50) / 50 * r

    def bezier(a, b, c, d, n=24):
        return [
            (
                (1 - t) ** 3 * a[0] + 3 * (1 - t) ** 2 * t * b[0] + 3 * (1 - t) * t * t * c[0] + t**3 * d[0],
                (1 - t) ** 3 * a[1] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t * t * c[1] + t**3 * d[1],
            )
            for t in (i / n for i in range(n + 1))
        ]

    kurven = [
        ((50, 50), (38, 38), (38, 20), (50, 10)), ((50, 10), (62, 20), (62, 38), (50, 50)),
        ((50, 50), (62, 38), (80, 38), (90, 50)), ((90, 50), (80, 62), (62, 62), (50, 50)),
        ((50, 50), (62, 62), (62, 80), (50, 90)), ((50, 90), (38, 80), (38, 62), (50, 50)),
        ((50, 50), (38, 62), (20, 62), (10, 50)), ((10, 50), (20, 38), (38, 38), (50, 50)),
    ]
    for k in kurven:
        draw.line(bezier(*[p(*q) for q in k]), fill=farbe, width=breite, joint="curve")
    for x, y in ((50, 30), (70, 50), (50, 70), (30, 50), (24, 24), (76, 24), (24, 76), (76, 76)):
        px, py = p(x, y)
        d = r * 0.07
        draw.ellipse([px - d, py - d, px + d, py + d], fill=farbe)



GROESSE = (1080, 1350)
LEISTE = 96
RAND = 48
WORTMARKE_BREITE = 190   # „tamil.de“ in 44 px Catamaran ExtraBold (gemessen ~165 px) plus Luft
ABSTAND = 32             # Mindestabstand zwischen Wortmarke und Hinweis
HINWEIS_MAX = GROESSE[0] - 2 * RAND - WORTMARKE_BREITE - ABSTAND


def _jpeg(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=88, optimize=True, progressive=True)
    return buf.getvalue()


def _wortmarke(draw: ImageDraw.ImageDraw, x: int, y: int, groesse: int, farbe=TINTE) -> None:
    font = _font(groesse)
    draw.text((x, y), "tamil", font=font, fill=farbe)
    draw.text((x + draw.textlength("tamil", font=font), y), ".de", font=font, fill=ROT)


def foto(daten: bytes, *, nachweis: str = "", ki_hinweis: str = "") -> bytes:
    """Beitragsbild auf 1080 × 1350 zuschneiden, unten eine schmale Leiste mit Wortmarke und Hinweis."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(daten))).convert("RGB")
    flaeche = ImageOps.fit(img, (GROESSE[0], GROESSE[1] - LEISTE), Image.Resampling.LANCZOS)
    bild = Image.new("RGB", GROESSE, SAND)
    bild.paste(flaeche, (0, 0))
    draw = ImageDraw.Draw(bild)
    y = GROESSE[1] - LEISTE
    _wortmarke(draw, RAND, y + 22, 44)
    hinweis, breite = hinweis_passend(" · ".join(t for t in (ki_hinweis, nachweis) if t))
    if hinweis:
        draw.text((GROESSE[0] - RAND - breite, y + 34), hinweis, font=_hinweis_font(), fill=TINTE_2)
    return _jpeg(bild)


def _hinweis_font():
    return _font(26, "Bold")


def hinweis_passend(text: str) -> tuple[str, float]:
    """Hinweis und Bildnachweis in der Leiste: erst kürzen (mit „…“), dann messen – nie über die Wortmarke.
    Gibt den Text und seine Breite zurück; der KI-Hinweis steht vorn und bleibt damit sichtbar."""
    text = " ".join((text or "").split())
    if not text:
        return "", 0.0
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    font = _hinweis_font()
    if draw.textlength(text, font=font) <= HINWEIS_MAX:
        return text, draw.textlength(text, font=font)
    while text and draw.textlength(text + "…", font=font) > HINWEIS_MAX:
        text = text[:-1]
    text = text.rstrip(" ·/,") + "…"
    return text, draw.textlength(text, font=font)


def karte(titel: str, rubrik_label: str, rubrik: str = "") -> bytes:
    """Bildkarte ohne Foto: Sand, Rubrikpunkt, Schlagzeile, Kolam in der Rubrikfarbe, Wortmarke, „Grafik: Tamil.de“."""
    farbe = RUBRIK_FARBEN.get(rubrik, ROT)
    bild = Image.new("RGB", GROESSE, SAND)
    draw = ImageDraw.Draw(bild)
    hell = tuple(int(c + (s - c) * 0.72) for c, s in zip(farbe, SAND))
    _kolam(draw, GROESSE[0] - 150, GROESSE[1] - 330, 380, hell, 16)
    draw.ellipse([80, 112, 80 + 26, 112 + 26], fill=farbe)
    draw.text((124, 98), rubrik_label or "Tamil.de", font=_font(42, "Bold"), fill=TINTE)
    font = _font(78)
    y = 220
    for zeile in _wrap(draw, titel or "", font, GROESSE[0] - 160)[:6]:
        draw.text((80, y), zeile, font=font, fill=TINTE)
        y += 92
    _wortmarke(draw, 80, GROESSE[1] - 150, 52)
    draw.text((80, GROESSE[1] - 84), "Grafik: Tamil.de", font=_font(26, "Bold"), fill=TINTE_2)
    return _jpeg(bild)


def ablegen(daten: bytes, ordner: Path) -> str:
    """Unter data/social/social-<sha256[:32]>.jpg speichern (nie in place überschreiben); gibt den Dateinamen."""
    ordner.mkdir(parents=True, exist_ok=True)
    name = f"social-{hashlib.sha256(daten).hexdigest()[:32]}.jpg"
    images._schreiben(ordner / name, daten)
    return name
