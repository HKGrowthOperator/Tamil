"""Beitragsbild: lizenzfreies Stockfoto (Unsplash/Pexels) oder Tamil.de-Bildkarte.

Bilder der Nachrichtenquelle werden bewusst NICHT übernommen (Urheberrecht).
"""

from __future__ import annotations

import io
import logging
import os
import re
import tempfile
import textwrap
from dataclasses import dataclass
from pathlib import Path

import requests
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

from .config import Settings

log = logging.getLogger(__name__)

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

SIZE = (1200, 675)
_FONT_DIR = Path(__file__).with_name("fonts")
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


@dataclass
class FeaturedImage:
    data: bytes
    filename: str
    mime: str
    credit: str
    origin: str  # unsplash | pexels | karte | ki | pool | upload | archiv | quelle
    # Angaben für den Lizenz-Datensatz (lizenz.datensatz); leer, wenn die Quelle sie nicht liefert
    urheber: str = ""
    quelle_url: str = ""   # Seite, auf der das Bild steht (Fotoseite bei Stock)
    bild_url: str = ""     # Adresse der abgerufenen Bilddatei
    prompt: str = ""       # KI: endgültiger Prompt (nur als Hash im Datensatz)
    modell: str = ""       # KI: Modell-ID
    breite: int = 0        # Originalmaße in Pixeln vor dem Zuschnitt (nach EXIF-Drehung); 0 = unbekannt
    hoehe: int = 0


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


def branded_card(title: str, category_label: str, slug: str, rubrik: str = "") -> FeaturedImage:
    """Tamil.de-Bildkarte für Beiträge ohne Foto: Sand, Rubrikpunkt, Titel, Kolam in der Rubrikfarbe, Wortmarke."""
    schluessel = rubrik or {"nachrichten": "news", "küche": "kueche"}.get(category_label.lower(), category_label.lower())
    farbe = RUBRIK_FARBEN.get(schluessel, ROT)
    img = Image.new("RGB", SIZE, SAND)
    draw = ImageDraw.Draw(img)
    hell = tuple(int(c + (s - c) * 0.72) for c, s in zip(farbe, SAND))
    _kolam(draw, SIZE[0] - 120, SIZE[1] - 80, 290, hell, 14)

    draw.ellipse([72, 92, 72 + 22, 92 + 22], fill=farbe)
    draw.text((108, 80), category_label, font=_font(36, "Bold"), fill=TINTE)

    font = _font(66)
    lines = _wrap(draw, title, font, SIZE[0] - 340)[:4]
    y = 168
    for line in lines:
        draw.text((72, y), line, font=font, fill=TINTE)
        y += 76

    logo = _font(42)
    draw.text((72, SIZE[1] - 104), "tamil", font=logo, fill=TINTE)
    draw.text((72 + draw.textlength("tamil", font=logo), SIZE[1] - 104), ".de", font=logo, fill=ROT)

    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88, optimize=True, progressive=True)
    return FeaturedImage(buf.getvalue(), f"{slug}.jpg", "image/jpeg", "Grafik: Tamil.de", "karte", breite=SIZE[0],
                         hoehe=SIZE[1])


def _zahl(wert) -> int:
    try:
        return max(0, int(wert))
    except (TypeError, ValueError):
        return 0


def masse(data: bytes) -> tuple[int, int]:
    """Breite und Höhe einer Bilddatei nach EXIF-Drehung (ohne zu dekodieren); (0, 0), wenn unlesbar."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            breite, hoehe = img.size
            if img.getexif().get(0x0112) in (5, 6, 7, 8):
                breite, hoehe = hoehe, breite
            return breite, hoehe
    except (OSError, ValueError, Image.DecompressionBombError):
        return 0, 0


# ---- Logos und Markenbilder (Befund 6c: „KINOPOLIS – Mehr Kino geht nicht“ als Beitragsbild) ----------------------
# Logos, Banner und Standard-Teilbilder einer Website sind kein Beitragsbild (Spezifikation Bilder 2.8). Erkannt am
# Text (Dateiname, alt, og:image:alt) und an den Pixeln: Grafiken bestehen aus wenigen Flächenfarben, Fotos nicht.
# Wortgrenze = kein Buchstabe davor/danach (auch kein Umlaut oder ß); Ziffern und „_“ trennen wie im Dateinamen
LOGO_WOERTER = re.compile(r"(?<![^\W\d_])(logos?|branding|default|placeholder|platzhalter|fallback|signet|"
                          r"wortmarke|favicon)(?![^\W\d_])", re.I)
# „brand“ (deutsch: Feuer – „Großbrand“, „Brand in Lagerhalle“) und „icon“ („ein Icon des Kinos“) treffen Bildtexte
# echter Fotos; sie zählen nur als eigenes Token im Dateinamen („brand.jpg“, „kinopolis_brand_2026.png“, „icon-192“)
DATEI_WOERTER = re.compile(r"(?<![^\W\d_])(brand|icon)(?![^\W\d_])", re.I)
_TRENNER = re.compile(r"\s*[–—|:·•-]\s*")
LOGO_FARBANTEIL = 0.95  # so viel Fläche decken die häufigsten Farben bei einer Grafik mindestens
LOGO_FARBEN = 4
_FARBSTUFE = 32  # Farben je Kanal in 8 Stufen: JPEG-Rauschen und Kantenglättung bleiben in derselben Stufe
# Grobe Stufen allein lassen Schwarzweiß- und Low-Key-Fotos (Konzert, Bühne) wie Logos aussehen: Graurauschen oder
# dunkle Schatten fallen in wenige Stufen. Logos sind zusätzlich flächig – Nachbarpunkte sind (fast) gleich, bei Fotos
# unterscheiden sie sich durch Korn, Rauschen und Struktur.
LOGO_FLAECHE = 0.85  # so viel der Fläche ist bei einer Grafik ohne Kante (Nachbarn unterscheiden sich kaum)
_KANTE = 4  # größter Unterschied je Kanal zwischen Nachbarpunkten, der noch als „gleiche Fläche“ zählt
_RASTER = 128  # Prüfraster: Nachbarpunkte liegen im Original einige Pixel auseinander


def _norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def markenclaim(text: str, marken) -> bool:
    """Text ist nur der Markenname oder „Marke – Claim“ (z. B. „KINOPOLIS – Mehr Kino geht nicht“). Nur ein Hinweis:
    „WDR - Tamilen feiern Pongal in Köln“ hat dieselbe Form; als Logo zählt das Bild erst mit Pixelbefund."""
    t = _norm(text)
    for marke in {_norm(m) for m in marken if m and len(_norm(m)) >= 3}:
        if t == marke:
            return True
        if t.startswith(marke):
            rest = t[len(marke):]
            m = _TRENNER.match(rest)
            if m and m.end() > 0 and 0 < len(rest[m.end():].split()) <= 8:
                return True
    return False


def logo_grund(texte, marken=(), datei: str = "") -> str:
    """Grund, warum Dateiname oder Bildtext auf ein Logo oder Markenbild deuten; leer, wenn nichts dafür spricht."""
    if datei:
        treffer = LOGO_WOERTER.search(datei) or DATEI_WOERTER.search(datei)
        if treffer:
            return f"„{treffer.group(1)}“ im Dateinamen"
    for text in texte:
        treffer = LOGO_WOERTER.search(text or "")
        if treffer:
            return f"„{treffer.group(1)}“ im Namen oder Bildtext"
        if marken and _norm(text) in {_norm(m) for m in marken if m and len(_norm(m)) >= 3}:
            return "Bildtext ist nur der Markenname"
    return ""


def farbanteil(img: Image.Image) -> float:
    """Anteil der Fläche, den die LOGO_FARBEN häufigsten (grob gestuften) Farben decken."""
    klein = img.convert("RGB").resize((96, 96), Image.Resampling.NEAREST)
    stufen = klein.point(lambda v: v // _FARBSTUFE)
    farben = sorted((n for n, _ in stufen.getcolors(96 * 96) or []), reverse=True)
    return sum(farben[:LOGO_FARBEN]) / (96 * 96)


def flaechenanteil(img: Image.Image) -> float:
    """Anteil der Rasterpunkte, die sich von rechtem und unterem Nachbarn je Kanal um höchstens _KANTE unterscheiden."""
    n = _RASTER
    klein = img.convert("RGB").resize((n, n), Image.Resampling.NEAREST)
    basis = klein.crop((0, 0, n - 1, n - 1))
    diff = ImageChops.lighter(ImageChops.difference(basis, klein.crop((1, 0, n, n - 1))),
                              ImageChops.difference(basis, klein.crop((0, 1, n - 1, n))))
    r, g, b = diff.split()
    groesste = ImageChops.lighter(ImageChops.lighter(r, g), b)
    return sum(groesste.histogram()[:_KANTE + 1]) / ((n - 1) * (n - 1))


def wenige_farben(img: Image.Image) -> bool:
    """Pixelprüfung: wenige Farben decken ≥ 95 % der Fläche und die Fläche ist glatt (≥ 85 % ohne Kante) – Logo,
    Schriftgrafik oder Banner, kein Foto. Schwarzweiß- und Low-Key-Fotos haben Korn und gehen durch."""
    return farbanteil(img) >= LOGO_FARBANTEIL and flaechenanteil(img) >= LOGO_FLAECHE


def _download(url: str) -> bytes:
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.content


def from_unsplash(query: str, key: str, slug: str) -> FeaturedImage | None:
    resp = requests.get(
        "https://api.unsplash.com/search/photos",
        params={"query": query, "orientation": "landscape", "per_page": 1, "content_filter": "high"},
        headers={"Authorization": f"Client-ID {key}", "Accept-Version": "v1"},
        timeout=10,
    )
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if not results:
        return None
    photo = results[0]
    # Unsplash-Richtlinie: Download-Endpoint aufrufen
    requests.get(photo["links"]["download_location"], headers={"Authorization": f"Client-ID {key}"}, timeout=10)
    data = _download(photo["urls"]["regular"])
    credit = f"Foto: {photo['user']['name']} / Unsplash"
    return FeaturedImage(data, f"{slug}.jpg", "image/jpeg", credit, "unsplash", urheber=photo["user"]["name"],
                         quelle_url=(photo.get("links") or {}).get("html", ""), bild_url=photo["urls"]["regular"],
                         breite=_zahl(photo.get("width")), hoehe=_zahl(photo.get("height")))


def from_pexels(query: str, key: str, slug: str) -> FeaturedImage | None:
    resp = requests.get(
        "https://api.pexels.com/v1/search",
        params={"query": query, "orientation": "landscape", "per_page": 1},
        headers={"Authorization": key},
        timeout=10,
    )
    resp.raise_for_status()
    photos = resp.json().get("photos", [])
    if not photos:
        return None
    photo = photos[0]
    data = _download(photo["src"]["large2x"])
    return FeaturedImage(data, f"{slug}.jpg", "image/jpeg", f"Foto: {photo['photographer']} / Pexels", "pexels",
                         urheber=photo["photographer"], quelle_url=photo.get("url") or "",
                         bild_url=photo["src"]["large2x"], breite=_zahl(photo.get("width")),
                         hoehe=_zahl(photo.get("height")))


def featured_image(settings: Settings, query: str, title: str, category_label: str, slug: str) -> FeaturedImage:
    for provider, key in ((from_unsplash, settings.unsplash_key), (from_pexels, settings.pexels_key)):
        if not key:
            continue
        try:
            image = provider(query, key, slug)
            if image:
                return image
        except requests.RequestException as exc:
            log.warning("Bildsuche fehlgeschlagen (%s): %s", provider.__name__, exc)
    return branded_card(title, category_label, slug)


# KI-Kennzeichnung in der Datei (Spezifikation Bilder 4.8, L17): IPTC Digital Source Type als XMP, Credit Tamil.de
KI_XMP = (
    '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
    '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
    '<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" '
    'xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/" '
    'Iptc4xmpExt:DigitalSourceType="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia" '
    'photoshop:Credit="Tamil.de (KI-generiert)"/></rdf:RDF></x:xmpmeta><?xpacket end="w"?>'
).encode("utf-8")


def _encode(img: Image.Image, quality: int = 86, ki: bool = False) -> bytes:
    """JPEG ohne übernommene Metadaten (EXIF und Ortsdaten fallen weg); KI-Bilder mit Kennzeichnung als XMP."""
    buf = io.BytesIO()
    extra = {"xmp": KI_XMP} if ki else {}
    img.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, progressive=True, **extra)
    return buf.getvalue()


def from_upload(data: bytes, slug: str, credit: str = "") -> FeaturedImage:
    """Eigenes Bild der Redaktion: auf 1200×675 zuschneiden, neu kodieren (EXIF weg). Kein Standardnachweis: Rechte
    und Nachweis trägt die Redaktion im Formular „Lizenz eintragen“ ein (Spezifikation Bilder 3.4)."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    fitted = ImageOps.fit(img, SIZE, Image.Resampling.LANCZOS)
    return FeaturedImage(_encode(fitted), f"{slug}.jpg", "image/jpeg", credit, "upload", breite=img.size[0],
                         hoehe=img.size[1])


def save_pair(image: FeaturedImage, folder: Path, stem: str) -> tuple[str, str]:
    """Speichert Bild + Vorschaubild (400 px breit) unter data/bilder; gibt beide Dateinamen zurück.

    Der Name wird auf die Zeichen beschränkt, die das Cockpit unter /bild/ ausliefert
    (Kino-UIDs beginnen z. B. mit „kino:“)."""
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-.") or "bild"
    folder.mkdir(parents=True, exist_ok=True)
    name, thumb = f"{stem}.jpg", f"{stem}-thumb.jpg"
    _schreiben(folder / name, image.data)
    img = Image.open(io.BytesIO(image.data))
    img.thumbnail((400, 400))
    _schreiben(folder / thumb, _encode(img, quality=80))
    return name, thumb


def datei_sicherstellen(image: FeaturedImage, folder: Path, name: str) -> None:
    """Nach dem Festschreiben am Entwurf: Fehlt die Datei (ein anderer Lauf hat die gleich benannte, als vorhanden
    übersprungene Datei inzwischen aufgeräumt), wird sie neu geschrieben."""
    if not (folder / name).is_file() or not (folder / name.replace(".jpg", "-thumb.jpg")).is_file():
        save_pair(image, folder, name.removesuffix(".jpg"))


def _schreiben(pfad: Path, daten: bytes) -> None:
    """Nie in place überschreiben (sonst ist die Datei eines freigegebenen Entwurfs kurz leer): gleicher Inhalt →
    nichts tun, sonst über eine temporäre Datei im selben Ordner und os.replace."""
    if pfad.is_file() and pfad.read_bytes() == daten:
        return
    # eindeutiger Temp-Name je Aufruf (nicht nur je Prozess): zwei Threads kollidieren sonst
    fd, tmp_name = tempfile.mkstemp(dir=pfad.parent, prefix=f".{pfad.name}.", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        os.fchmod(fd, 0o644)  # mkstemp legt 0600 an; Cockpit und Publisher lesen als anderer Nutzer als ein root-Befehl
        with os.fdopen(fd, "wb") as f:
            f.write(daten)
        os.replace(tmp, pfad)
    finally:
        tmp.unlink(missing_ok=True)


def load_image(path: Path, credit: str = "", origin: str = "datei") -> FeaturedImage:
    return FeaturedImage(path.read_bytes(), path.name, "image/jpeg", credit, origin)
