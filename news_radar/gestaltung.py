"""Gemeinsame Bausteine für die Grafiken des Radars (Titelkarte `images.branded_card`, Social-Bilder `social/bild.py`).

Farben seit 8.12.2026 (Luis, `docs/entscheidungen.md`, Übergabe Abschnitt 0b): einzige Markenfarbe Tamil-Rot
#B52224, dazu Schwarz und Weiß (`design/tokens.css`). Rot auf Schwarz nur als Fläche, nie als kleine Schrift.
Schrift: Libre Franklin (variabel, OFL, `fonts/`, dieselbe Datei wie `design/social/schriften/`). Die Datei deckt nur
Latin ab; Texte mit anderen Zeichen (Tamil) setzt `schrift(..., text=…)` ganz in Catamaran (OFL, `fonts/`, die frühere
Schrift der Karte, wie `catamaran-tamil` im Theme) – sonst stünden dort Kästchen.
Wortmarke: die Dateien des Themes (`marke/wortmarke.png` rot für weißen Grund, `marke/wortmarke-weiss.png` für Rot,
Schwarz und Foto-Platten), nur skaliert, nie nachgezeichnet oder umgefärbt.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROT = (181, 34, 36)          # Tamil-Rot #B52224 (Weiß darauf 6,6 : 1)
SCHWARZ = (0, 0, 0)
WEISS = (255, 255, 255)
LEISE = (85, 85, 85)         # --neutral-leise #555555: Nachweise auf Weiß (7,5 : 1)
LINIE = (217, 217, 217)      # --neutral-linie #D9D9D9
RADIUS = 10                  # --radius (Karten und Bilder)
RADIUS_KLEIN = 6             # --radius-klein (Etiketten, Bedienelemente)

log = logging.getLogger(__name__)

_ORDNER = Path(__file__).parent
SCHRIFT = _ORDNER / "fonts" / "libre-franklin-latin-wght-normal.woff2"
TAMIL_SCHRIFT = {"Bold": _ORDNER / "fonts" / "Catamaran-Bold.ttf",
                 "ExtraBold": _ORDNER / "fonts" / "Catamaran-ExtraBold.ttf"}
DEJAVU = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
_NOTDEF = "\U0010fffd"     # sicher ohne Glyphe: zeigt das Kästchen der Schrift
WORTMARKE = {"rot": _ORDNER / "marke" / "wortmarke.png", "weiss": _ORDNER / "marke" / "wortmarke-weiss.png"}


def schrift(groesse: int, gewicht: int = 400, text: str = "") -> ImageFont.FreeTypeFont:
    """Libre Franklin in Größe und Gewicht (Achse wght 100–900). Jede Kombination ist ein eigenes Objekt. Mit `text`:
    enthält er Zeichen außerhalb von Libre Franklin (Tamil), gilt für den ganzen Text Catamaran."""
    if text and not abgedeckt(text):
        return _catamaran(groesse, gewicht)
    return _franklin(groesse, gewicht)


@lru_cache(maxsize=64)
def _franklin(groesse: int, gewicht: int) -> ImageFont.FreeTypeFont:
    """Libre Franklin; lädt die Datei nicht (fehlt, Pillow/FreeType ohne WOFF2), kein Abbruch: Rückfall mit Log."""
    try:
        font = ImageFont.truetype(str(SCHRIFT), groesse)
        font.set_variation_by_axes([max(100, min(900, gewicht))])
        return font
    except OSError as exc:
        log.warning("Schrift Libre Franklin (%s) lädt nicht (%s) – Rückfall auf Catamaran/DejaVu", SCHRIFT, exc)
        return _catamaran(groesse, gewicht)


@lru_cache(maxsize=32)
def _catamaran(groesse: int, gewicht: int) -> ImageFont.FreeTypeFont:
    """Catamaran hat nur die Schnitte Bold und ExtraBold: ab Gewicht 750 ExtraBold. Fehlt die Datei: DejaVu, zuletzt
    die eingebaute Schrift von Pillow."""
    pfade = [str(TAMIL_SCHRIFT["ExtraBold" if gewicht >= 750 else "Bold"]), *map(str, TAMIL_SCHRIFT.values()), *DEJAVU]
    for pfad in pfade:
        try:
            return ImageFont.truetype(pfad, groesse)
        except OSError:
            continue
    log.warning("Keine Schriftdatei lädt (%s) – eingebaute Schrift von Pillow", ", ".join(pfade))
    return ImageFont.load_default(groesse)


def _maske(font, zeichen: str) -> tuple:
    m = font.getmask(zeichen)
    return m.size, bytes(m)


@lru_cache(maxsize=4096)
def _hat_glyphe(zeichen: str) -> bool:
    """Ob Libre Franklin das Zeichen hat: ohne Glyphe zeichnet FreeType das Notdef-Kästchen."""
    if zeichen.isspace():
        return True
    font = _franklin(40, 400)
    return _maske(font, zeichen) != _maske(font, _NOTDEF)


def abgedeckt(text: str) -> bool:
    """Alle Zeichen des Texts stehen in Libre Franklin (latin)."""
    return all(_hat_glyphe(z) for z in set(text or ""))


@lru_cache(maxsize=4)
def _wortmarke_roh(fassung: str) -> Image.Image:
    with Image.open(WORTMARKE[fassung]) as im:
        return im.convert("RGBA")


def wortmarke(fassung: str, breite: int) -> Image.Image:
    """Wortmarke „tamil.de“ in der gewünschten Breite (Seitenverhältnis bleibt): `rot` oder `weiss`."""
    roh = _wortmarke_roh(fassung)
    hoehe = round(roh.height * breite / roh.width)
    return roh.resize((breite, hoehe), Image.Resampling.LANCZOS)


def wortmarke_setzen(bild: Image.Image, fassung: str, x: int, y: int, breite: int) -> tuple[int, int]:
    """Wortmarke an (x, y) einsetzen; gibt Breite und Höhe zurück."""
    marke = wortmarke(fassung, breite)
    bild.paste(marke, (x, y), marke)
    return marke.size


def _messen(text: str, font) -> float:
    return ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=font)


def _gierig(woerter: list[str], font, breite: float) -> list[str]:
    zeilen: list[str] = []
    zeile = ""
    for wort in woerter:
        probe = f"{zeile} {wort}".strip()
        if zeile and _messen(probe, font) > breite:
            zeilen.append(zeile)
            zeile = wort
        else:
            zeile = probe
    if zeile:
        zeilen.append(zeile)
    return zeilen


def umbrechen(text: str, font, breite: int, *, ausgleichen: bool = True) -> list[str]:
    """Zeilen umbrechen wie CSS `text-wrap: balance`: so viele Zeilen wie nötig, dabei möglichst gleich lang."""
    woerter = " ".join((text or "").split()).split(" ")
    if woerter == [""]:
        return []
    zeilen = _gierig(woerter, font, breite)
    if not ausgleichen or len(zeilen) < 2:
        return zeilen
    unten, oben = breite * 0.4, float(breite)
    for _ in range(14):
        mitte = (unten + oben) / 2
        if len(_gierig(woerter, font, mitte)) == len(zeilen):
            oben = mitte
        else:
            unten = mitte
    return _gierig(woerter, font, oben)


def _passt(zeilen: list[str], font, breite: int) -> bool:
    return all(_messen(z, font) <= breite for z in zeilen)


def passend(text: str, groessen: tuple[int, ...], gewicht: int, breite: int, max_zeilen: int, *,
            hoehe: float | None = None, zeilenhoehe: float = 1.07, mindest: int = 28):
    """Erste Schriftstufe, in der der Text in höchstens `max_zeilen` Zeilen und in die Breite passt. Der Text wird nie
    gekürzt. Passt keine Stufe, ist `ueberlauf` True (der Aufrufer meldet es); mit `hoehe` (verfügbarer Platz in
    Bildpunkten) wird dann in Notstufen bis `mindest` verkleinert, bis die Zeilen in die Höhe passen – sonst gilt die
    kleinste Stufe."""
    for groesse in groessen:
        font = schrift(groesse, gewicht, text)
        zeilen = umbrechen(text, font, breite)
        if len(zeilen) <= max_zeilen and _passt(zeilen, font, breite):
            return font, zeilen, groesse, False
    if hoehe is not None:
        for not_groesse in range(groessen[-1] - 2, mindest - 1, -2):
            not_font = schrift(not_groesse, gewicht, text)
            not_zeilen = umbrechen(text, not_font, breite)
            font, zeilen, groesse = not_font, not_zeilen, not_groesse
            if len(zeilen) * groesse * zeilenhoehe <= hoehe and _passt(zeilen, font, breite):
                break
    return font, zeilen, groesse, True


def zeilen_setzen(draw: ImageDraw.ImageDraw, zeilen: list[str], font, x: int, oben: float, zeilenhoehe: float,
                  farbe) -> float:
    """Zeilen wie im Browser setzen (halber Durchschuss über und unter der Schrift); gibt die Unterkante zurück."""
    aufstieg, abstieg = font.getmetrics()
    durchschuss = (zeilenhoehe - (aufstieg + abstieg)) / 2
    for i, zeile in enumerate(zeilen):
        draw.text((x, oben + i * zeilenhoehe + durchschuss + aufstieg), zeile, font=font, fill=farbe, anchor="ls")
    return oben + len(zeilen) * zeilenhoehe


def verlauf_unten(bild: Image.Image, links: int, oben: int, breite: int, hoehe: int, deckung: float = 0.55) -> None:
    """Der einzige Verlauf: unten im Foto nach Schwarz (0 → `deckung`), nur unter dem Bildnachweis."""
    maske = Image.new("L", (1, hoehe))
    for y in range(hoehe):
        maske.putpixel((0, y), round(255 * deckung * y / max(1, hoehe - 1)))
    maske = maske.resize((breite, hoehe))
    bild.paste(Image.new("RGB", (breite, hoehe), SCHWARZ), (links, oben), maske)


def mischen(farbe, grund, deckung: float) -> tuple[int, int, int]:
    """Farbe mit Deckung auf einem Grund (für „90 % Weiß“ auf Rot u. ä.)."""
    return tuple(round(g + (f - g) * deckung) for f, g in zip(farbe, grund))
