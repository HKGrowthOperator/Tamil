"""Social-Bilder nach dem Kartensystem `design/social/` (Vorlage `vorlagen/karte.html`, Maße aus `README.md`), in
Pillow nachgebaut, mit den Farben seit 8.12.2026: Tamil-Rot #B52224 statt Titan und Impact, dazu Schwarz und Weiß.

Formate (Bildpunkte der Zielgröße):
  feed         Instagram Einzelbild 1080 × 1350: Foto oben (760), rotes Feld mit Dachzeile und Überschrift (74 px)
  karussell    Titel wie Feed (Fußzeile „1/n  Wischen für mehr“), 2–3 Inhaltsfolien auf Weiß, Schlussfolie
  story        1080 × 1920: roter Grund, Wortmarke unter der oberen Zone, Foto in der Mitte (y 420, 720 hoch)
  whatsapp     Kanalbild 1080 × 1080: wie Feed, Foto 590 hoch, Überschrift 64 px
  facebook     Querbild 1200 × 630 (1,91 : 1): Foto links 720 × 630, rotes Feld rechts (480) mit weißer Wortmarke,
               Dachzeile, Überschrift 40 px bis 4 Zeilen und Fußzeile; Bildnachweis rechts unten im Foto. Die Vorlage
               legt das Foto rechts; links folgt es der Lesefolge der übrigen Formate (erst Foto, dann Überschrift),
               Wunsch von Luis vom 14.12. („Foto links/oben“). Automatisch nur mit `facebook_bild = "quer"`.

Entscheidungen (Abweichungen von `design/social/` wegen der Farbe, Übergabe Abschnitt 0b):
- **Wortmarke statt Logo mit Unterzeilen.** Die Muster zeigen das Logo vom 20.11. auf weißer Platte. Seit 8.12. gibt
  es die Wortmarke in Rot und in Weiß (`news_radar/marke/`, Dateien des Themes, nicht nachgezeichnet). Fassung je
  Grund: auf dem Foto die **weiße Wortmarke auf einer Platte in Tamil-Rot** (Radius 6, Innenabstand wie die weiße Platte
  der Vorlage) – so steht oben links „tamil.de in weißer Schrift“ (Wunsch von Luis, 17.11.) und bleibt auf jedem Foto
  lesbar, wie der rote Kopf der Website. Auf Rot (Story, Bildkarte) die weiße Wortmarke ohne Platte, auf Weiß
  (Inhalts- und Schlussfolien) die rote Wortmarke ohne Platte.
- **Überschriftfeld in Tamil-Rot** statt Titan; der Dachzeilen-Strich (vorher Impact auf Titan) ist weiß, weil Rot auf
  Rot verschwindet. Folientitel, Strich und Folienzahl auf Weiß in Tamil-Rot (6,6 : 1), Fließtext schwarz.
- **Ohne Signet:** `design/social/README.md` sagt „keine Einbindung in die Social-Automatik, bevor Luis zustimmt“.
  Die Platzierung ist vorbereitet (`SIGNET`, Geometrie aus `news_radar/marke/signet.json`), aber aus. Die
  Schlussfolie trägt statt des großen Master-Signets ein rotes Feld mit der weißen Wortmarke.
- Der Bildnachweis steht auf jeder Karte mit Foto rechts unten im Foto auf dem einzigen Verlauf (wie die Vorlage);
  ein Bild aus der KI trägt davor den Hinweis wie auf der Website (R8). Ist er zu lang, bricht er auf zwei Zeilen um,
  erst danach wird gekürzt.
- Laufweite −0,012 em kann Pillow nicht setzen; sonst gelten Schrift (Libre Franklin; Texte mit Tamil ganz in
  Catamaran, `gestaltung.schrift`), Gewichte, Zeilenhöhen und die Schriftstufen der Vorlage. Passt eine Überschrift auch in der kleineren Stufe nicht, gibt es weitere Stufen statt
  eines Fehlers (die Automatik soll nicht hängen); gekürzt wird nie, der Überlauf steht im Log.

Ohne Foto mit Social-Recht (R4) entsteht die Bildkarte „Grafik: Tamil.de“ im selben Format. Fremde Bilder lädt dieses
Modul nie: das Foto kommt aus der lokalen Datei des Radars.
"""

from __future__ import annotations

import hashlib
import html as htmllib
import io
import json
import logging
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .. import gestaltung as g
from .. import images

log = logging.getLogger(__name__)

GROESSE = (1080, 1350)
SIGNET = False            # Signet Tamil Dots: erst nach Zustimmung von Luis einschalten (design/social/README.md)
LANG_AB = 2500            # Zeichen: ab hier und mit mindestens zwei Abschnitten ein Karussell (README, Einzelbild oder
MIN_FOLIEN = 2            # Karussell); Termine/Kinos mit Listenfolie sind nicht gebaut (keine verlässlichen Orte)
MAX_FOLIEN = 3
SATZ_MAX = 240           # „je Inhaltsfolie eine Aussage, höchstens 2 kurze Absätze“: längere Sätze entfallen
FOLIE_ZEICHEN = 300      # zweiter Satz nur, solange beide zusammen kurz bleiben

FORMATE = {
    "feed": {"b": 1080, "h": 1350, "foto_h": 760, "rand": 56, "logo_b": 216, "titel": (74, 66, 60, 54), "dach": 28,
             "text_oben": 50, "fuss": "Link in der Bio"},
    "whatsapp": {"b": 1080, "h": 1080, "foto_h": 590, "rand": 56, "logo_b": 200, "titel": (64, 58, 52, 48),
                 "dach": 26, "text_oben": 44, "fuss": "Mehr auf tamil.de"},
    "story": {"b": 1080, "h": 1920, "foto_h": 720, "foto_oben": 420, "rand": 64, "logo_b": 256, "logo_oben": 262,
              "titel": (78, 70, 64, 58), "dach": 30, "text_oben": 1190, "fuss_oben": 1518,
              "fuss": "Den ganzen Beitrag lest ihr über den Link"},
    "facebook": {"b": 1200, "h": 630, "foto_b": 720, "rand": 40, "logo_b": 168, "titel": (40, 36, 32, 30),
                 "dach": 22, "fuss": "Link im Beitrag"},
}
QUER = (1200, 630)
PLATTE = (16, 20, 14)     # Innenabstand der Logo-Platte oben / seitlich / unten (Vorlage: padding 16px 20px 14px)
NACHWEIS_PX = 20
NACHWEIS_ANTEIL = 0.70    # höchstens 70 % der Kartenbreite (Vorlage: max-width 70%)
HINWEIS_MAX = int(GROESSE[0] * NACHWEIS_ANTEIL)

WEISS_90 = g.mischen(g.WEISS, g.ROT, 0.90)
WEISS_82 = g.mischen(g.WEISS, g.ROT, 0.82)
LINIE_ROT = g.mischen(g.ROT, g.WEISS, 0.18)


@dataclass
class Karte:
    """Daten je Karte (wie `window.KARTE` der Vorlage)."""
    titel: str
    rubrik: str                       # Anzeigename der Rubrik, z. B. „Events“
    foto: bytes | None = None         # Beitragsbild (nur mit Umfang „social“), sonst Bildkarte
    nachweis: str = ""
    ki_hinweis: str = ""
    fokus: tuple[float, float] = (0.5, 0.45)
    kurztitel: str = ""               # Story: höchstens 60 Zeichen, sonst der Titel
    link_text: str = "tamil.de"
    folien: list[dict] = field(default_factory=list)   # Karussell: {titel, text[]} aus dem Beitrag
    ueberlauf: set[str] = field(default_factory=set)    # Formate, in denen die Überschrift in keine Stufe passte


# ---- Hilfen ---------------------------------------------------------------------------------------

def _jpeg(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90, optimize=True, progressive=True)
    return buf.getvalue()


def _foto_einsetzen(bild: Image.Image, daten: bytes, links: int, oben: int, breite: int, hoehe: int,
                    fokus: tuple[float, float]) -> None:
    roh = ImageOps.exif_transpose(Image.open(io.BytesIO(daten))).convert("RGB")
    bild.paste(ImageOps.fit(roh, (breite, hoehe), Image.Resampling.LANCZOS, centering=fokus), (links, oben))


def hinweis_passend(text: str, breite: int = HINWEIS_MAX) -> tuple[str, float]:
    """Eine Zeile Nachweis: passt sie nicht, wird mit „…“ gekürzt (nur für die zweite Zeile von `nachweis_zeilen`)."""
    text = " ".join((text or "").split())
    if not text:
        return "", 0.0
    font = _nachweis_font(text)
    if g._messen(text, font) <= breite:
        return text, g._messen(text, font)
    while text and g._messen(text + "…", font) > breite:
        text = text[:-1]
    text = text.rstrip(" ·/,") + "…"
    return text, g._messen(text, font)


def _nachweis_font(text: str = ""):
    return g.schrift(NACHWEIS_PX, 450, text)


def nachweis_zeilen(text: str, breite: int = HINWEIS_MAX) -> list[str]:
    """Nachweis rechtsbündig in höchstens zwei Zeilen; erst die zweite Zeile wird notfalls gekürzt."""
    text = " ".join((text or "").split())
    if not text:
        return []
    zeilen = g.umbrechen(text, _nachweis_font(text), breite, ausgleichen=False)
    if len(zeilen) <= 2:
        return zeilen
    return [zeilen[0], hinweis_passend(" ".join(zeilen[1:]), breite)[0]]


def _nachweis(bild: Image.Image, draw: ImageDraw.ImageDraw, k: Karte, rechts: int, unten: int,
              breite: int = HINWEIS_MAX) -> None:
    text = " · ".join(t for t in (k.ki_hinweis, k.nachweis) if t)
    zeilen = nachweis_zeilen(text, breite)
    font = _nachweis_font(text)
    zh = NACHWEIS_PX * 1.25
    farbe = (235, 235, 235)   # Weiß 92 % auf dem dunklen Verlauf
    for i, zeile in enumerate(reversed(zeilen)):
        draw.text((rechts, unten - i * zh), zeile, font=font, fill=farbe, anchor="rd")


def _logo_platte(bild: Image.Image, links: int, oben: int, breite: int) -> None:
    """Weiße Wortmarke auf einer Platte in Tamil-Rot (Radius 6) – oben links auf dem Foto."""
    marke = g.wortmarke("weiss", breite)
    o, s, u = PLATTE
    draw = ImageDraw.Draw(bild)
    draw.rounded_rectangle([links, oben, links + breite + 2 * s - 1, oben + marke.height + o + u - 1],
                           radius=g.RADIUS_KLEIN, fill=g.ROT)
    bild.paste(marke, (links + s, oben + o), marke)


def _dachzeile(draw: ImageDraw.ImageDraw, x: int, y: float, rubrik: str, groesse: int, strich, schrift) -> float:
    """Strich 56 × 8 und Rubrik (Gewicht 600); gibt die Oberkante der Überschrift zurück (Abstand 22 px)."""
    mitte = y + groesse / 2
    draw.rectangle([x, mitte - 4, x + 55, mitte + 3], fill=strich)
    rubrik = rubrik or "Tamil.de"
    draw.text((x + 56 + 16, mitte), rubrik, font=g.schrift(groesse, 600, rubrik), fill=schrift, anchor="lm")
    return y + groesse + 22


LUFT_FUSS = 48            # Mindestabstand der Überschrift zur Fußzeile (Notstufen)
LUFT_MARKE = 48           # Bildkarte: Mindestabstand der Dachzeile zur Wortmarke


def _melden(k: Karte, f: dict, ueberlauf: bool, groesse: int, text: str) -> None:
    """Überlauf an der Karte vermerken (der Ablauf setzt die Zeile dann auf „von Hand“) und ins Log schreiben."""
    if ueberlauf:
        name = next(n for n, v in FORMATE.items() if v is f)
        k.ueberlauf.add(name)
        log.warning("Social-Bild %s: Überschrift passt in keine Stufe, Notstufe %s px: %s", name, groesse, text[:80])


def _ueberschrift(draw, k: Karte, text: str, f: dict, x: int, y: float, breite: int, unten: float,
                  max_zeilen: int = 3) -> float:
    font, zeilen, groesse, ueberlauf = g.passend(text, f["titel"], 760, breite, max_zeilen, hoehe=unten - y)
    _melden(k, f, ueberlauf, groesse, text)
    return g.zeilen_setzen(draw, zeilen, font, x, y, groesse * 1.07, g.WEISS)


def _fuss(draw, x: int, oben: float, link_text: str, rechts_text: str, abstand: int = 40, auf=g.ROT) -> None:
    fett = g.schrift(24, 700)
    zh = 24 * 1.2
    grund = (oben + zh / 2)
    draw.text((x, grund), link_text, font=fett, fill=g.WEISS, anchor="lm")
    x2 = x + draw.textlength(link_text, font=fett) + abstand
    draw.text((x2, grund), rechts_text, font=g.schrift(24, 500), fill=g.mischen(g.WEISS, auf, 0.82), anchor="lm")


# ---- Signet (vorbereitet, aus) ------------------------------------------------------------------

@lru_cache(maxsize=1)
def _signet_daten() -> dict:
    return json.loads((Path(__file__).parents[1] / "marke" / "signet.json").read_text(encoding="utf-8"))


def signet(bild: Image.Image, links: int, oben: int, breite: int, grund, punkt) -> None:
    """Signet Tamil Dots 04A (Form freigegeben 19.11.) als Ellipsen; Tonstufen laufen von `grund` nach `punkt`.
    Nur aufrufen, wenn `SIGNET` an ist – die Einbindung in Social braucht die Zustimmung von Luis."""
    d = _signet_daten()
    m = breite / d["breite"]
    ebene = Image.new("RGBA", bild.size, (0, 0, 0, 0))
    for cx, cy, rx, ry, drehung, stufe in d["punkte"]:
        farbe = g.mischen(punkt, grund, 0.35 + 0.65 * stufe / max(1, d["stufen"] - 1))
        w, h = max(2, round(2 * rx * m)), max(2, round(2 * ry * m))
        e = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(e).ellipse([0, 0, w - 1, h - 1], fill=(*farbe, 255))
        e = e.rotate(-drehung, expand=True, resample=Image.Resampling.BICUBIC)
        _einsetzen_beschnitten(ebene, e, round(links + cx * m - e.width / 2), round(oben + cy * m - e.height / 2))
    bild.paste(ebene, (0, 0), ebene)


def _einsetzen_beschnitten(ebene: Image.Image, e: Image.Image, x: int, y: int) -> None:
    """Ellipse einsetzen und an den Kanten beschneiden (das Signet läuft angeschnitten aus der Karte)."""
    rechts, unten = min(e.width, ebene.width - x), min(e.height, ebene.height - y)
    links, oben = max(0, -x), max(0, -y)
    if rechts > links and unten > oben:
        ebene.alpha_composite(e.crop((links, oben, rechts, unten)), (max(0, x), max(0, y)))


# ---- Formate --------------------------------------------------------------------------------------

def _titelkarte(k: Karte, f: dict, fuss_rechts: str) -> bytes:
    """Feed, Karussell-Titel, WhatsApp: Foto oben, rotes Feld mit Dachzeile und Überschrift, Fußzeile."""
    if k.foto is None:
        return _bildkarte(k, f, fuss_rechts)
    b, h, foto_h, rand = f["b"], f["h"], f["foto_h"], f["rand"]
    bild = Image.new("RGB", (b, h), g.ROT)
    _foto_einsetzen(bild, k.foto, 0, 0, b, foto_h, k.fokus)
    g.verlauf_unten(bild, 0, foto_h - 120, b, 120)
    draw = ImageDraw.Draw(bild)
    _nachweis(bild, draw, k, b - round(rand * 0.6), foto_h - 18)
    if SIGNET:
        signet(bild, 448 * b // 1080, foto_h + 326, 840 * b // 1080, g.ROT, g.WEISS)
    y = _dachzeile(draw, rand, foto_h + f["text_oben"], k.rubrik, f["dach"], g.WEISS, WEISS_90)
    fuss_oben = h - 40 - 24 * 1.2
    _ueberschrift(draw, k, k.titel, f, rand, y, b - 2 * rand, fuss_oben - LUFT_FUSS)
    _logo_platte(bild, rand, rand, f["logo_b"])
    _fuss(draw, rand, fuss_oben, k.link_text, fuss_rechts)
    return _jpeg(bild)


def _bildkarte(k: Karte, f: dict, fuss_rechts: str) -> bytes:
    """Ohne Foto mit Social-Recht (R4): ganz in Tamil-Rot, weiße Wortmarke, Überschrift groß, „Grafik: Tamil.de“."""
    b, h, rand = f["b"], f["h"], f["rand"]
    bild = Image.new("RGB", (b, h), g.ROT)
    draw = ImageDraw.Draw(bild)
    oben = f.get("logo_oben", rand)
    _, marke_h = g.wortmarke_setzen(bild, "weiss", rand, oben, f["logo_b"] + 40)
    stufen = tuple(round(s * 1.15) for s in f["titel"])
    fuss_oben = f.get("fuss_oben", h - 40 - 24 * 1.2)
    unten = fuss_oben - 72
    platz = unten - (oben + marke_h + LUFT_MARKE + f["dach"] + 22)
    text = (k.kurztitel or k.titel) if f is FORMATE["story"] else k.titel
    font, zeilen, groesse, ueberlauf = g.passend(text, stufen, 760, b - 2 * rand, 5, hoehe=platz)
    _melden(k, f, ueberlauf, groesse, text)
    zh = groesse * 1.07
    y_titel = unten - len(zeilen) * zh
    y = y_titel - f["dach"] - 22
    _dachzeile(draw, rand, y, k.rubrik, f["dach"], g.WEISS, WEISS_90)
    g.zeilen_setzen(draw, zeilen, font, rand, y_titel, zh, g.WEISS)
    _fuss(draw, rand, fuss_oben, k.link_text, fuss_rechts)
    draw.text((b - rand, fuss_oben + 24 * 0.6), "Grafik: Tamil.de", font=_nachweis_font(), fill=WEISS_90, anchor="rm")
    return _jpeg(bild)


def feed(k: Karte) -> bytes:
    """Instagram Einzelbild 1080 × 1350."""
    return _titelkarte(k, FORMATE["feed"], FORMATE["feed"]["fuss"])


def whatsapp(k: Karte) -> bytes:
    """Bild für den WhatsApp-Kanal 1080 × 1080 (Text mit Link kommt aus dem Entwurf)."""
    return _titelkarte(k, FORMATE["whatsapp"], FORMATE["whatsapp"]["fuss"])


def facebook(k: Karte) -> bytes:
    """Querbild für Facebook 1200 × 630: Foto links, rotes Feld rechts mit Wortmarke, Überschrift und Fußzeile. Das
    ganze Bild ist im Feed sichtbar; Text bleibt im Feld, der Nachweis im Foto (höchstens 70 % der Fotobreite)."""
    f = FORMATE["facebook"]
    if k.foto is None:
        return _bildkarte(k, f, f["fuss"])
    b, h, foto_b, rand = f["b"], f["h"], f["foto_b"], f["rand"]
    bild = Image.new("RGB", (b, h), g.ROT)
    _foto_einsetzen(bild, k.foto, 0, 0, foto_b, h, k.fokus)
    g.verlauf_unten(bild, 0, h - 120, foto_b, 120)
    draw = ImageDraw.Draw(bild)
    _nachweis(bild, draw, k, foto_b - 24, h - 18, int(foto_b * NACHWEIS_ANTEIL))
    if SIGNET:
        signet(bild, b - 410, 452, 560, g.ROT, g.WEISS)
    x, breite = foto_b + rand, b - foto_b - 2 * rand
    _, marke_h = g.wortmarke_setzen(bild, "weiss", x, rand, f["logo_b"])
    y = _dachzeile(draw, x, rand + marke_h + LUFT_MARKE, k.rubrik, f["dach"], g.WEISS, WEISS_90)
    fuss_oben = h - rand - 24 * 1.2
    _ueberschrift(draw, k, k.kurztitel or k.titel, f, x, y, breite, fuss_oben - 32, max_zeilen=4)
    _fuss(draw, x, fuss_oben, k.link_text, f["fuss"], abstand=24)
    return _jpeg(bild)


def story(k: Karte) -> bytes:
    """Story 1080 × 1920: oben und unten 250 px frei, Platz für den Link-Sticker bei y 1572–1664."""
    f = FORMATE["story"]
    if k.foto is None:
        return _bildkarte(k, f, f["fuss"])
    b, h, rand = f["b"], f["h"], f["rand"]
    bild = Image.new("RGB", (b, h), g.ROT)
    if SIGNET:
        signet(bild, 330, -96, 900, g.ROT, g.WEISS)
    _foto_einsetzen(bild, k.foto, 0, f["foto_oben"], b, f["foto_h"], k.fokus)
    unten_foto = f["foto_oben"] + f["foto_h"]
    g.verlauf_unten(bild, 0, unten_foto - 120, b, 120)
    draw = ImageDraw.Draw(bild)
    _nachweis(bild, draw, k, b - round(rand * 0.6), unten_foto - 18)
    g.wortmarke_setzen(bild, "weiss", rand, f["logo_oben"], f["logo_b"])
    y = _dachzeile(draw, rand, f["text_oben"], k.rubrik, f["dach"], g.WEISS, WEISS_90)
    _ueberschrift(draw, k, k.kurztitel or k.titel, f, rand, y, b - 2 * rand, f["fuss_oben"] - LUFT_FUSS)
    _fuss(draw, rand, f["fuss_oben"], k.link_text, f["fuss"], abstand=28)
    return _jpeg(bild)


def _helle_folie(n: int, gesamt: int, marke: bool = True) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    bild = Image.new("RGB", GROESSE, g.WEISS)
    if marke:
        g.wortmarke_setzen(bild, "rot", 56, 56, 200)
    draw = ImageDraw.Draw(bild)
    draw.text((GROESSE[0] - 56, 64), f"{n}/{gesamt}", font=g.schrift(26, 600), fill=g.ROT, anchor="ra")
    draw.rectangle([56, 236, 56 + 55, 236 + 7], fill=g.ROT)
    return bild, draw


def inhaltsfolie(folie: dict, n: int, gesamt: int) -> bytes:
    """Weiße Folie: rote Wortmarke, Folienzahl, Folientitel 66 px in Tamil-Rot, Text 42 px schwarz (Aussagen aus dem
    Beitrag, nichts erfunden)."""
    bild, draw = _helle_folie(n, gesamt)
    breite = 940
    font, zeilen, groesse, _ = g.passend(folie.get("titel", ""), (66, 60, 54), 760, breite, 3)
    y = g.zeilen_setzen(draw, zeilen, font, 56, 236 + 8 + 30, groesse * 1.06, g.ROT)
    for absatz in folie.get("text") or []:
        text_font = g.schrift(42, 420, absatz)
        y = g.zeilen_setzen(draw, g.umbrechen(absatz, text_font, breite, ausgleichen=False), text_font, 56, y + 34,
                            42 * 1.32, g.SCHWARZ)
    if folie.get("liste"):
        y += 34
        for ort, zeile in folie["liste"]:
            draw.line([56, y, GROESSE[0] - 56, y], fill=LINIE_ROT, width=2)
            draw.text((56, y + 26), ort, font=g.schrift(32, 720, ort), fill=g.ROT, anchor="la")
            text_font = g.schrift(42, 420, zeile)
            y = g.zeilen_setzen(draw, g.umbrechen(zeile, text_font, breite, ausgleichen=False), text_font, 56,
                                y + 26 + 40, 40 * 1.28, g.SCHWARZ) + 26
        draw.line([56, y, GROESSE[0] - 56, y], fill=LINIE_ROT, width=2)
    if SIGNET:
        signet(bild, 470, 1040, 860, g.WEISS, g.ROT)
    return _jpeg(bild)


def schlussfolie(gesamt: int, link_text: str = "tamil.de") -> bytes:
    """Schluss: Verweis auf den Link; unten ein rotes Feld mit der weißen Wortmarke (statt des Master-Signets)."""
    bild, draw = _helle_folie(gesamt, gesamt, marke=False)  # die Wortmarke steht groß im roten Feld
    font = g.schrift(66, 760)
    zeilen = g.umbrechen("Den ganzen Beitrag lest ihr auf tamil.de", font, 940)
    y = g.zeilen_setzen(draw, zeilen, font, 56, 236 + 8 + 30, 66 * 1.06, g.ROT)
    g.zeilen_setzen(draw, ["Link in der Bio"], g.schrift(42, 420), 56, y + 34, 42 * 1.32, g.SCHWARZ)
    draw.rectangle([0, 960, GROESSE[0], GROESSE[1]], fill=g.ROT)
    g.wortmarke_setzen(bild, "weiss", 56, 1110, 420)
    return _jpeg(bild)


def karussell(k: Karte) -> list[bytes]:
    """Titel + Inhaltsfolien + Schluss (4–5 Folien). Geht nach Regelwerk Fassung 1 nie automatisch hinaus."""
    gesamt = len(k.folien) + 2
    folien = [_titelkarte(k, FORMATE["feed"], f"1/{gesamt}  Wischen für mehr")]
    folien += [inhaltsfolie(f, i + 2, gesamt) for i, f in enumerate(k.folien)]
    folien.append(schlussfolie(gesamt, k.link_text))
    return folien


# ---- Einzelbild oder Karussell ------------------------------------------------------------------

_H2 = re.compile(r"<h2[^>]*>(.*?)</h2>", re.I | re.S)
_P = re.compile(r"<p[^>]*>(.*?)</p>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_ABK = {"v", "n", "chr", "dr", "nr", "st", "bzw", "ca", "z", "b", "u", "a", "s", "vgl", "prof", "hl", "e", "jh",
        "mio", "mrd", "usw", "etc", "inkl", "ggf"}


def _klartext(teil: str) -> str:
    return " ".join(htmllib.unescape(_TAG.sub(" ", teil or "")).replace("\xa0", " ").split())


def saetze(text: str) -> list[str]:
    """Sätze trennen; Abkürzungen („v. Chr.“, „Dr.“) und Ordnungszahlen („8. November“) trennen nicht."""
    teile = re.split(r"(?<=[.!?])\s+", text)
    saetze_: list[str] = []
    for teil in teile:
        if saetze_:
            letztes = saetze_[-1].rstrip(".").split(" ")[-1].lower().strip("(„\"")
            if letztes in _ABK or letztes.isdigit() or not teil[:1].isupper() and not teil[:1] in "„\"":
                saetze_[-1] += " " + teil
                continue
        saetze_.append(teil)
    return [s for s in saetze_ if s]


def zeichen(inhalt_html: str) -> int:
    return len(_klartext(inhalt_html))


def folien_aus_html(inhalt_html: str, max_folien: int = MAX_FOLIEN) -> list[dict]:
    """Inhaltsfolien aus den Abschnitten des Beitrags: Zwischenüberschrift als Folientitel, der erste Satz (und, wenn
    Platz ist, der zweite) wörtlich als Text. Nur was im Beitrag steht; passt ein Satz nicht auf die Folie, entfällt
    der Abschnitt."""
    teile = _H2.split(inhalt_html or "")
    folien: list[dict] = []
    for i in range(1, len(teile) - 1, 2):
        titel = _klartext(teile[i])
        absaetze = [_klartext(p) for p in _P.findall(teile[i + 1])]
        absaetze = [a for a in absaetze if a]
        if not titel or not absaetze:
            continue
        ss = saetze(absaetze[0])
        text: list[str] = []
        for satz in ss[:2]:
            if len(" ".join([*text, satz])) > FOLIE_ZEICHEN or not text and len(satz) > SATZ_MAX:
                break
            if _passt_auf_folie(titel, [*text, satz]):
                text.append(satz)
            else:
                break
        if text:
            folien.append({"titel": titel, "text": text})
        if len(folien) >= max_folien:
            break
    return folien


def _passt_auf_folie(titel: str, text: list[str]) -> bool:
    font, zeilen, groesse, ueberlauf = g.passend(titel, (66, 60, 54), 760, 940, 3)
    if ueberlauf:
        return False
    hoehe = 236 + 38 + len(zeilen) * groesse * 1.06
    for absatz in text:
        text_font = g.schrift(42, 420, absatz)
        hoehe += 34 + len(g.umbrechen(absatz, text_font, 940, ausgleichen=False)) * 42 * 1.32
    return hoehe <= GROESSE[1] - 96


def form(inhalt_html: str) -> tuple[str, list[dict]]:
    """„karussell“ mit Folien für lange Beiträge (ab ~2 500 Zeichen und mindestens zwei Abschnitten), sonst
    „einzelbild“ (README: Einzelbild oder Karussell)."""
    if zeichen(inhalt_html) < LANG_AB:
        return "einzelbild", []
    folien = folien_aus_html(inhalt_html)
    if len(folien) < MIN_FOLIEN:
        return "einzelbild", []
    return "karussell", folien


# ---- Ablage ---------------------------------------------------------------------------------------

def ablegen(daten: bytes, ordner: Path) -> str:
    """Unter data/social/social-<sha256[:32]>.jpg speichern (nie in place überschreiben); gibt den Dateinamen."""
    ordner.mkdir(parents=True, exist_ok=True)
    name = f"social-{hashlib.sha256(daten).hexdigest()[:32]}.jpg"
    images._schreiben(ordner / name, daten)
    return name
