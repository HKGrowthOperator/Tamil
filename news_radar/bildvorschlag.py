"""Bild mit Nachweis: ein Agent schlägt für einen wartenden Entwurf ein echtes Bild vor; der Radar prüft Herkunft und
Rechte selbst, holt das Bild, legt den Lizenz-Datensatz an und setzt Bild, Nachweis und Herkunft am Entwurf.

  POST /api/agent/bild?von=<name>  (Bearer RADAR_AGENT_TOKEN)   ·   python -m news_radar agent bild --datei b.json

Eingabe: {"bilder": [{story_id, weg: "commons" | "quelle", seite_url, bild_url?, alt?}
                     | {story_id, weg: "symbolbild", bild_base64, alt, prompt, werkzeug}]} (Web höchstens 5, CLI 100).

- commons: seite_url ist eine Dateiseite auf commons.wikimedia.org. Lizenz, Urheber, Dateityp und Größe liest der
  Radar selbst aus der Commons-API; erlaubt sind nur gemeinfrei/CC0, CC BY und CC BY-SA (feste Positivliste).
- quelle: seite_url ist ein Dokument genau dieser Story auf einem Host aus dem Bildquellen-Register
  ([[bildquellen]] in sources.toml). Das Bild muss auf der abgerufenen Seite stehen und unter dem eingetragenen Host
  (oder einem Host aus `bild_hosts` des Eintrags) liegen; der Nachweis kommt aus dem
  Register, nie aus dem Vorschlag. Soziale Netzwerke und Bildagenturen sind fest gesperrt, Agenturbilder werden am
  Umfeld erkannt und abgelehnt.
- symbolbild: ein KI-Symbolbild, das die Agent-Sitzung selbst erzeugt hat (Bildwerkzeug der Sitzung). Es gelten
  dieselben Regeln wie für die eingebaute KI-Stufe (bilder.symbolbild_sperre): nur mit BILD_KI_FREIGABE, nie bei
  heiklen Themen (Titel, Prompt und Alt-Text werden geprüft), höchstens RADAR_KI_BILDER_JE_ARTIKEL je Story.
  Nachweis immer „Symbolbild: KI-generiert · Tamil.de“, Lizenz-Datensatz wie lizenz.datensatz für Herkunft `ki`
  (Kürzel ki-symbolbild, Umfang website,social); Prompt und Werkzeug stehen im Protokoll, der Hash im Datensatz.
  Ein Bild mit Lizenz am Entwurf wird nie ersetzt (nur Bildkarte, KI- oder Poolbild). Offen: Spezifikation 4.2
  Punkt 3 (kein KI-Bild bei Berichten über eine bestimmte Person) und Punkt 5 (Tagesgrenze RADAR_KI_BILDER_TAG).

Entscheidung vom 11.11.2026 (docs/entscheidungen.md): keine Agenturfotos, keine KI-Bilder, nichts aus sozialen
Netzwerken. Die Freigabe bleibt beim Menschen im Cockpit; dort stehen Bild, Nachweis und Lizenz vor der Freigabe.
Ergebnis je Eintrag: gesetzt · abgelehnt · nicht_bearbeitet (Zeitlimit oder Stopp).
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import io
import logging
import math
import re
import sqlite3
import time
import unicodedata
import warnings
from html import unescape
from typing import Callable
from urllib.parse import unquote, urlencode, urljoin, urlsplit

from PIL import Image, ImageOps

from . import bilder, images, net, schalter
from . import lizenz as lizenz_mod
from .config import BILD_GESPERRT, BILD_GESPERRT_MARKEN, Bildquelle, Settings, bild_host_gesperrt
from .images import SIZE, FeaturedImage
from .store import OPEN_STATES, Store, now_iso
from .workflow import repo

MAX_BILDER = 100  # CLI je Aufruf
WEB_MAX_BILDER = 5
WEB_FRIST_GESAMT = 90.0
WEB_KOERPER_MAX = 12 * 1024 * 1024  # Aufruf über das Netz: ein Symbolbild bis MAX_BYTES passt als base64 hinein
FRIST_ABRUF = 20.0
MAX_BYTES = 8_000_000
MAX_PIXEL = 40_000_000  # JPEG (wird per draft() verkleinert dekodiert)
MAX_PIXEL_VERLUSTFREI = 25_000_000  # PNG und WebP werden voll dekodiert
URHEBER_MAX = 80
MIN_BREITE = 800
MIN_KANTE = 400
VERHAELTNIS = (0.5, 2.4)
ALT_MAX = 160
WEGE = ("commons", "quelle", "symbolbild")
SYMBOL_ALT = "Symbolbild: "
# Bilder, die ein Symbolbild ersetzen darf: keins, Bildkarte, KI- oder Poolbild. Ein Bild mit Lizenz (Commons,
# Quelle, Archiv, Upload, Stock …) geht vor (Spezifikation Bilder 4.2, Punkt 2).
ERSETZBAR = ("", "karte", "ki", "pool")
PROMPT_MAX = 2000  # Zeichen; der Prompt steht im Protokoll, sein Hash im Lizenz-Datensatz
WERKZEUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._:/+-]{0,59}")
UMFANG = "website,social,print"  # höchster Umfang bei CC und gemeinfrei (Spezifikation Bilder 3.2); Menge, kein Freitext
FORMATE = {"JPEG", "PNG", "WEBP"}
COMMONS_MIME = ("image/jpeg", "image/png", "image/webp")
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia liefert Originale über upload., Vorschaubilder seit 2026 auch über thumb.wikimedia.org
COMMONS_BILDHOSTS = frozenset({"upload.wikimedia.org", "thumb.wikimedia.org"})

# Fest gesperrt (soziale Netzwerke, Bildagenturen): Liste und Prüfung in config, damit schon das Register sie ablehnt
GESPERRT = BILD_GESPERRT
GESPERRT_MARKEN = BILD_GESPERRT_MARKEN

AGENTUR = re.compile(
    r"(?<![a-z0-9])(dpa|keystone|sda|getty|gettyimages|reuters|afp|ap[ _-]?photo|imago|picture[ _-]?alliance|"
    r"shutterstock|adobe[ _-]?stock|istock|istockphoto|epa|ddp|freshfocus|alamy|unsplash|pexels|"
    r"pti|ani|ians|apa|xinhua|aap|anadolu|efe|kyodo|sipa|abaca|laif|westend61|action[ _-]?press|eibner|"
    r"sven[ _-]?simon)(?![a-z0-9])", re.I)
# „AP“ allein ist zu kurz für ein freies Wort: nur in Nachweis-Mustern („Foto: AP“, „© AP“, „AP/…“)
AGENTUR_AP = re.compile(r"(?:(?<![a-z0-9])(?:foto|photo|bild|quelle)|©)\s*:?\s*ap(?![a-z0-9])|(?<![a-z0-9])ap\s*/",
                        re.I)


def agentur(text: str) -> str:
    """Erster Agenturbegriff im Text (leer, wenn keiner)."""
    m = AGENTUR.search(text or "") or AGENTUR_AP.search(text or "")
    return m.group(1) if m and m.re is AGENTUR else ("AP" if m else "")

# Lizenzprüfung Commons: maßgeblich ist die Lizenz-Adresse (exakte Pfade bei creativecommons.org); der Kurzname muss
# dazu passen und darf kein „nc“, „nd“ oder „fair“ enthalten. Ohne Lizenz-Adresse wird alles abgelehnt.
_LIZENZ_PFADE = (
    (re.compile(r"/licenses/by/(\d\.\d)(?:/[a-z]{2})?"), "cc-by"),
    (re.compile(r"/licenses/by-sa/(\d\.\d)(?:/[a-z]{2})?"), "cc-by-sa"),
    (re.compile(r"/publicdomain/zero/(1\.0)"), "cc0"),
    (re.compile(r"/publicdomain/mark/(1\.0)"), "pdm"),
)
_KURZ = {  # normalisierter Kurzname (klein, „-“/„_“ → „ “) je Lizenzart; Version und Land optional
    "cc-by": re.compile(r"cc by(?: (\d\.\d))?(?: [a-z]{2})?"),
    "cc-by-sa": re.compile(r"cc by sa(?: (\d\.\d))?(?: [a-z]{2})?"),
    "cc0": re.compile(r"cc0(?: (1\.0))?|cc zero"),
    "pdm": re.compile(r"public domain(?: mark)?(?: (1\.0))?"),
}
# Gemeinfrei nur mit Lizenz-Adresse (publicdomain/zero/1.0 oder publicdomain/mark/1.0): Commons liefert bei fast
# allen PD-Vorlagen (PD-old, PD-US-expired, PD-textlogo …) nur den Kurznamen „Public domain“ ohne Adresse; ob die
# Gemeinfreiheit für eine Nutzung in DACH gilt, lässt sich daraus nicht unterscheiden. Deshalb ohne Adresse: abgelehnt.
_VERBOTEN = re.compile(r"(?<![a-z])(?:nc|nd)(?![a-z])|fair")


def _lizenz_norm(kurzname: str) -> str:
    return " ".join(_text(kurzname).lower().replace("_", " ").replace("-", " ").split())


class Abgelehnt(ValueError):
    pass


class LogoPixel(Abgelehnt):
    """Pixelprüfung: das Bild ist ein Logo oder eine Grafik (wenige, flächige Farben)."""


class Zeitlimit(Exception):
    """Die Gesamtfrist des Aufrufs ist abgelaufen."""


class NichtBearbeitet(Exception):
    """Der Eintrag konnte gerade nicht gesetzt werden (z. B. Datenbank belegt); er kann erneut gesendet werden."""


def standard_abruf(url: str, *, frist: float | None = None, bild: bool = False) -> net.Fetched:
    """Abruf über net.safe_get (SSRF-Schutz, Umleitungen geprüft, Größenlimit)."""
    if bild:
        return net.safe_get(url, accept=net.IMAGE_TYPES, timeout=10, max_bytes=MAX_BYTES, frist=frist)
    return net.safe_get(url, accept=net.TEXT_TYPES, timeout=8, max_bytes=3_000_000, frist=frist)


# ---- Hilfen -------------------------------------------------------------------------------------------

def _host(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def adress_hash(url: str) -> str:
    """Kurzer Hash einer Adresse fürs Protokoll (Dateinamen enthalten oft Personennamen)."""
    return hashlib.sha256((url or "").encode("utf-8")).hexdigest()[:10]


def _unter(host: str, basis: str) -> bool:
    return host == basis or host.endswith("." + basis)


def gesperrt(host: str) -> bool:
    return bild_host_gesperrt(host)


def _text(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", html or "")).split())


def _gleich(a: str, b: str) -> bool:
    """Bildadressen vergleichen: Schema, Host ohne www., Pfad und Abfrage; das Fragment zählt nicht."""
    pa, pb = urlsplit(a.strip()), urlsplit(b.strip())

    def ort(p) -> str:  # vollständige Adresse (netloc mit Port und Benutzerteil), nur www. und Groß/klein egal
        return p.netloc.lower().removeprefix("www.")

    return (pa.scheme.lower(), ort(pa), pa.path, pa.query) == (pb.scheme.lower(), ort(pb), pb.path, pb.query)


def _intern_pruefen(url: str) -> None:
    try:
        net.check_url(url)
    except net.UnsafeURL as exc:
        grund = "interne Adresse" if "Interne Adresse" in str(exc) else "Adresse gesperrt"
        raise Abgelehnt(f"{grund}: {url[:80]}") from None


def _alt(raw) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise Abgelehnt("alt: Text erwartet")
    alt = _text(raw)
    alt = "".join(c for c in alt if c.isprintable())
    if len(alt) > ALT_MAX:
        raise Abgelehnt(f"alt: höchstens {ALT_MAX} Zeichen")
    return alt or None


RETRY_AFTER_MAX = 10.0  # länger wartet ein Aufruf nicht; dann abgelehnt mit Grund, der Agent sendet später erneut
_schlafen = time.sleep


def _retry_after(wert: str) -> float | None:
    wert = (wert or "").strip()
    return float(wert) if wert.isdecimal() and len(wert) < 6 else None  # Datumsangaben: nicht warten


def _abrufen(store: Store, abruf: Callable, url: str, *, bild: bool, uhr, ende, frist_abruf: float,
             zaehler: list[int] | None = None) -> net.Fetched:
    """Ein Abruf nach außen; bei 429 mit kurzem Retry-After genau eine Wiederholung nach der Wartezeit."""
    try:
        return _abrufen_einmal(store, abruf, url, bild=bild, uhr=uhr, ende=ende, frist_abruf=frist_abruf,
                               zaehler=zaehler)
    except _ZuViele as exc:
        warten = _retry_after(exc.retry_after)
        if warten is None or warten > RETRY_AFTER_MAX or (ende is not None and uhr() + warten >= ende):
            raise Abgelehnt(f"nicht abrufbar (429, später erneut senden): {url[:80]}") from None
        _schlafen(warten)
    try:
        return _abrufen_einmal(store, abruf, url, bild=bild, uhr=uhr, ende=ende, frist_abruf=frist_abruf,
                               zaehler=zaehler)
    except _ZuViele:
        raise Abgelehnt(f"nicht abrufbar (429, später erneut senden): {url[:80]}") from None


class _ZuViele(Exception):
    def __init__(self, retry_after: str):
        super().__init__("429")
        self.retry_after = retry_after


def _abrufen_einmal(store: Store, abruf: Callable, url: str, *, bild: bool, uhr, ende, frist_abruf: float,
                    zaehler: list[int] | None = None) -> net.Fetched:
    jetzt = uhr()
    if ende is not None and jetzt >= ende:
        raise Zeitlimit
    schalter.pruefen(store, "redaktion")  # unmittelbar vor dem Abruf nach außen
    frist = time.monotonic() + frist_abruf
    if ende is not None:
        frist = min(frist, time.monotonic() + max(0.0, ende - jetzt))
    if zaehler is not None:
        zaehler[0] += 1
    try:
        return abruf(url, frist=frist, bild=bild)
    except net.Zeitlimit:
        raise Zeitlimit from None
    except net.UnsafeURL as exc:
        raise Abgelehnt(f"Adresse gesperrt: {url[:80]} ({exc})"[:200]) from None
    except net.ResponseTooLarge:
        raise Abgelehnt(f"Bild größer als {MAX_BYTES // 1_000_000} MB") from None
    except net.WrongContentType:
        raise Abgelehnt(f"falscher Dateityp: {url[:80]}") from None
    except net.HTTPError as exc:
        if exc.status == 429:
            raise _ZuViele(getattr(exc, "retry_after", "") or "") from None
        raise Abgelehnt(f"nicht abrufbar (HTTPError): {url[:80]}") from None
    except Exception as exc:  # noqa: BLE001 – Netzfehler lehnen den Eintrag ab, nicht den Stapel
        raise Abgelehnt(f"nicht abrufbar ({type(exc).__name__}): {url[:80]}") from None


def _bild_lesen(daten: bytes, *, streng: bool) -> Image.Image:
    """Datei prüfen: JPEG, PNG oder WebP, Breite ≥ 800; streng (Quelle): kürzere Kante ≥ 400, Verhältnis 0,5–2,4.
    Abmessungen werden vor dem Dekodieren geprüft (höchstens MAX_PIXEL, gegen Dekompressionsbomben); JPEGs werden per
    draft() schon beim Dekodieren verkleinert, alles andere vor dem Zuschnitt per thumbnail()."""
    if len(daten) > MAX_BYTES:
        raise Abgelehnt(f"Bild größer als {MAX_BYTES // 1_000_000} MB")
    try:
        with warnings.catch_warnings():  # die Pixelgrenze prüft diese Funktion selbst (MAX_PIXEL), gleich danach
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(daten), formats=sorted(FORMATE))
    except Image.DecompressionBombError:
        raise Abgelehnt("Bild zu groß (zu viele Pixel)") from None
    except (OSError, ValueError):
        raise Abgelehnt("Dateityp nicht erlaubt oder Bild nicht lesbar (nur JPEG, PNG, WebP)") from None
    breite, hoehe = img.size
    grenze = MAX_PIXEL if img.format == "JPEG" else MAX_PIXEL_VERLUSTFREI  # JPEG wird per draft() verkleinert
    if breite * hoehe > grenze:
        raise Abgelehnt(f"Bild zu groß ({breite}×{hoehe} Pixel, höchstens {grenze // 1_000_000} Mio.)")
    if img.mode in ("I;16", "I;16B", "I;16L", "I;16N", "I", "F"):
        raise Abgelehnt(f"Farbmodus {img.mode} nicht erlaubt (16/32 Bit)")
    roh = img.size
    try:
        if img.getexif().get(0x0112) in (5, 6, 7, 8):  # EXIF-Drehung um 90°: Breite und Höhe tauschen
            breite, hoehe = hoehe, breite
    except (OSError, ValueError):
        pass
    if breite < MIN_BREITE:
        raise Abgelehnt(f"Bild zu klein ({breite} Pixel breit, mindestens {MIN_BREITE})")
    if streng:
        if min(breite, hoehe) < MIN_KANTE:
            raise Abgelehnt(f"Bild zu klein (kürzere Kante {min(breite, hoehe)} Pixel, mindestens {MIN_KANTE})")
        if not VERHAELTNIS[0] <= breite / hoehe <= VERHAELTNIS[1]:
            raise Abgelehnt(f"Seitenverhältnis {breite / hoehe:.2f} passt nicht (Logo, Icon oder Banner?)")
    # Ziel: nur so groß, dass der Zuschnitt auf SIZE das Bild gerade noch füllt (nie darunter)
    faktor = min(1.0, max(SIZE[0] / breite, SIZE[1] / hoehe))
    try:
        if img.format == "JPEG":
            img.draft("RGB", (math.ceil(roh[0] * faktor), math.ceil(roh[1] * faktor)))
        img.load()
        img = ImageOps.exif_transpose(img)
        ziel = (math.ceil(breite * faktor), math.ceil(hoehe * faktor))  # breite/hoehe nach EXIF-Drehung
        if img.size[0] > ziel[0] and img.size[1] > ziel[1]:
            img.thumbnail(ziel, Image.Resampling.LANCZOS)
    except (OSError, ValueError, Image.DecompressionBombError):
        raise Abgelehnt("Bild nicht lesbar") from None
    img.info["original_groesse"] = (breite, hoehe)  # Originalmaße nach EXIF-Drehung, vor dem Verkleinern
    return img


# ---- Weg „commons“ ------------------------------------------------------------------------------------

def commons_datei(seite_url: str) -> str:
    teile = urlsplit(seite_url.strip())
    m = re.fullmatch(r"/wiki/(?:File|Datei):(.+)", teile.path)
    if teile.scheme != "https" or (teile.hostname or "").lower() != "commons.wikimedia.org" or not m \
            or teile.username or teile.port:
        raise Abgelehnt("seite_url ist keine Commons-Dateiseite (https://commons.wikimedia.org/wiki/File:…)")
    name = unquote(m.group(1)).replace("_", " ").strip()
    if not name or teile.query or teile.fragment or any(c in name for c in "/|#<>[]{}") \
            or not all(c.isprintable() for c in name):
        raise Abgelehnt("seite_url ist keine Commons-Dateiseite (Dateiname fehlt oder enthält |#<>[]{}/Steuerzeichen)")
    return name


def urhebername(roh: str) -> str:
    """Urheber aus Commons (HTML): erst Entitäten zurückwandeln, dann Skripte und Tags entfernen. Steuer-, Format- und
    Bidi-Zeichen oder mehr als 80 Zeichen → abgelehnt (eine gekürzte Namensnennung wäre unvollständig)."""
    t = unescape(roh or "")
    t = re.sub(r"<(script|style)\b.*?</\1\s*>", " ", t, flags=re.I | re.S)
    t = " ".join(re.sub(r"<[^>]*>", " ", t).split())
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn") or not c.isprintable() for c in t) \
            or "<" in t or ">" in t:
        raise Abgelehnt("Urhebername enthält Steuer- oder Sonderzeichen")
    if re.search(r"&#?\w+;", t):  # Entitäten-Reste (doppelt kodiert o. Ä.): Name nicht sicher lesbar
        raise Abgelehnt("Urhebername enthält nicht aufgelöste Entitäten")
    if len(t) > URHEBER_MAX:
        raise Abgelehnt(f"Urhebername länger als {URHEBER_MAX} Zeichen (Namensnennung nicht vollständig möglich)")
    return t


UNBEKANNT = {"unknown", "unknown author", "author unknown", "unbekannt", "autor unbekannt", "unbekannter autor",
             "unbekannter urheber", "urheber unbekannt", "anonymous", "anonym", "anon", "anonymous author", "n a", "na"}


def unbekannt(name: str) -> bool:
    return " ".join(re.sub(r"[^\w]+", " ", name.lower()).split()) in UNBEKANNT


def commons_api_url(name: str) -> str:
    return COMMONS_API + "?" + urlencode({
        "action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        # Wikimedia liefert nur Standardbreiten zuverlässig aus (…, 1280, 1920, 3840; Spezifikation Bilder L20)
        "iiurlwidth": "1920", "titles": f"File:{name}"})


def _ext(meta: dict, key: str) -> str:
    wert = meta.get(key)
    if isinstance(wert, dict):
        wert = wert.get("value")
    return str(wert or "").strip()


def lizenz_kanonisch(url: str) -> str:
    """https://creativecommons.org/<pfad>/ – ohne www., Abfrage, Fragment; nur für schon geprüfte Adressen."""
    teile = urlsplit(url.strip() if "://" in url else "https:" + url.strip())
    return f"https://creativecommons.org{teile.path.rstrip('/')}/"


def commons_lizenz(kurzname: str, lizenz_url: str = "") -> str | None:
    """'gemeinfrei', 'cc-by' oder 'cc-by-sa' – sonst None (abgelehnt). Im Zweifel None."""
    norm = _lizenz_norm(kurzname)
    if not norm or _VERBOTEN.search(norm):
        return None
    url = (lizenz_url or "").strip()
    if not url:
        return None
    teile = urlsplit(url if "://" in url else "https:" + url)
    if teile.scheme not in ("http", "https") or (teile.hostname or "").lower() not in (
            "creativecommons.org", "www.creativecommons.org") or teile.query or teile.port or teile.fragment \
            or "@" in teile.netloc or "#" in url:
        return None
    pfad = teile.path.rstrip("/")
    for rx, art in _LIZENZ_PFADE:
        m = rx.fullmatch(pfad)
        if not m:
            continue
        k = _KURZ[art].fullmatch(norm)
        if not k or (k.group(1) and k.group(1) != m.group(1)):
            return None
        return "gemeinfrei" if art in ("cc0", "pdm") else art
    return None


def _commons(eintrag: dict, abrufen: Callable) -> dict:
    name = commons_datei(eintrag["seite_url"])
    try:
        data = abrufen(commons_api_url(name), bild=False).json()
        query = (data or {}).get("query") or {}
        seiten = list((query.get("pages") or {}).values())
        angefragt = f"File:{name}"
        for n in query.get("normalized") or []:
            if n.get("from") == angefragt:
                angefragt = n.get("to") or angefragt
        if len(seiten) != 1:  # genau die verlinkte Datei, keine zweite über die Abfrage
            raise Abgelehnt("Datei auf Commons nicht gefunden" if not seiten else "Commons liefert mehr als eine Datei")
        if seiten[0].get("title") != angefragt:
            raise Abgelehnt("Commons liefert eine andere Datei als die verlinkte")
        info = (seiten[0].get("imageinfo") or [None])[0]
    except (ValueError, AttributeError, TypeError) as exc:
        if isinstance(exc, Abgelehnt):
            raise
        raise Abgelehnt("Commons-Antwort unlesbar") from None
    if not info:
        raise Abgelehnt("Datei auf Commons nicht gefunden")
    meta = info.get("extmetadata") or {}
    kurzname = _text(_ext(meta, "LicenseShortName"))
    lizenz_url = _ext(meta, "LicenseUrl")
    if _ext(meta, "NonFree").lower() in ("true", "1", "yes"):
        raise Abgelehnt("Lizenz nicht erlaubt (Commons markiert die Datei als NonFree)")
    art = commons_lizenz(kurzname, lizenz_url)
    if art is None and not lizenz_url and re.match(r"public domain|pd|cc0", _lizenz_norm(kurzname)):
        raise Abgelehnt(f"Lizenz nicht erlaubt: Gemeinfreiheit nicht eindeutig ({kurzname} ohne Lizenz-Adresse)")
    if art is None:
        raise Abgelehnt(f"Lizenz nicht erlaubt ({kurzname or 'leer'}; nur gemeinfrei, CC0, CC BY, CC BY-SA)")
    artist = urhebername(_ext(meta, "Artist"))
    if art != "gemeinfrei" and artist and unbekannt(artist):
        raise Abgelehnt(f"Namensnennung nicht erfüllbar ({kurzname}, Urheber unbekannt)")
    if art != "gemeinfrei" and not artist:
        raise Abgelehnt(f"Namensnennung nicht erfüllbar ({kurzname} ohne Urheber)")
    mime = str(info.get("mime") or "").lower()
    if mime not in COMMONS_MIME:
        raise Abgelehnt(f"Dateityp nicht erlaubt ({mime or 'unbekannt'}; nur JPEG, PNG, WebP)")
    if int(info.get("width") or 0) < MIN_BREITE:
        raise Abgelehnt(f"Bild zu klein ({info.get('width')} Pixel breit, mindestens {MIN_BREITE})")
    bild_url = str(info.get("thumburl") or info.get("url") or "")
    if urlsplit(bild_url).scheme != "https" or (urlsplit(bild_url).hostname or "") not in COMMONS_BILDHOSTS:
        raise Abgelehnt("Commons liefert keine Bildadresse auf upload.wikimedia.org oder thumb.wikimedia.org")
    if art == "gemeinfrei":
        nachweis = f"Foto: {artist} / Wikimedia Commons, gemeinfrei" if artist else "Foto: Wikimedia Commons, gemeinfrei"
    else:
        nachweis = f"Foto: {artist} / Wikimedia Commons, {kurzname}"
    lizenz = f"{kurzname} ({lizenz_kanonisch(lizenz_url)})"  # nur die kanonische Adresse
    got = abrufen(bild_url, bild=True)
    if (urlsplit(got.url).hostname or "").lower() not in COMMONS_BILDHOSTS:  # Umleitung weg von Commons
        raise Abgelehnt("Bild leitet weg von Wikimedia um")
    img = _bild_lesen(got.content, streng=False)
    hinweis = ", ".join(t for t in re.split(r"[|,]\s*", _text(_ext(meta, "Restrictions"))) if t)[:200]
    kuerzel = lizenz_mod.kuerzel_aus_url(lizenz_url)
    # Hinweis von Commons (Persönlichkeitsrechte, Marken …): kein Social (2.3); der Wortlaut steht im Beleg
    return {"img": img, "nachweis": nachweis, "lizenz": lizenz, "rechteinhaber": artist or "gemeinfrei",
            "urheber": artist, "lizenz_kuerzel": kuerzel, "lizenz_url": lizenz_kanonisch(lizenz_url),
            "umfang": "website" if hinweis else lizenz_mod.umfang_fuer(kuerzel),
            "beleg": f"commons-api {now_iso()}" + (f"; Hinweis von Commons: {hinweis}" if hinweis else ""),
            "quelle_url": eintrag["seite_url"].strip(), "bild_url": bild_url,
            # Originalmaße der Datei auf Commons (nicht des abgerufenen Vorschaubilds)
            "original_breite": int(info.get("width") or 0), "original_hoehe": int(info.get("height") or 0)}


# ---- Weg „quelle“ -------------------------------------------------------------------------------------

_ATTR = re.compile(r"""([\w:-]+)\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+))""")


def _attrs(tag: str) -> dict[str, str]:
    return {m.group(1).lower(): unescape(m.group(3) if m.group(3) is not None else m.group(4) if m.group(4) is not None
                                         else m.group(5)) for m in _ATTR.finditer(tag)}


def _figcaption(html: str, start: int) -> str:
    auf = html.lower().rfind("<figure", 0, start)
    if auf < 0 or "</figure" in html.lower()[auf:start]:
        return ""
    zu = html.lower().find("</figure", start)
    m = re.search(r"<figcaption[^>]*>(.*?)</figcaption", html[auf:zu if zu > 0 else len(html)], re.I | re.S)
    return _text(m.group(1)) if m else ""


_NACHWEIS_TAG = re.compile(
    r"<(\w+)\b[^>]*?(?:class|id|itemprop|data-[\w-]+)\s*=\s*[\"'][^\"']*"
    r"(?:credit|copyright|caption|bildnachweis|quelle|source)[^\"']*[\"'][^>]*>"
    r"|<(\w+)\b[^>]*?\bdata-(?:credit|copyright|caption|bildnachweis|quelle|source)\b[^>]*>", re.I)


def nachweise_der_seite(html: str) -> list[str]:
    """Bildnachweise der ganzen Seite: alle figcaption, Elemente mit Klassen/Attributen für Nachweis (credit,
    copyright, caption, bildnachweis, quelle, source) samt Attributwerten, meta author/copyright."""
    texte = [_text(m.group(1)) for m in re.finditer(r"<figcaption[^>]*>(.*?)</figcaption", html, re.I | re.S)]
    for m in _NACHWEIS_TAG.finditer(html):
        tag = m.group(1) or m.group(2)
        zu = html.lower().find(f"</{tag.lower()}", m.end())
        inhalt = html[m.end():zu if 0 < zu < m.end() + 500 else m.end() + 500]
        texte.append(" ".join((*_attrs(m.group(0)).values(), _text(inhalt))))
    for m in re.finditer(r"<meta\b[^>]*>", html, re.I):
        a = _attrs(m.group(0))
        if (a.get("name") or "").lower() in ("author", "copyright"):
            texte.append(a.get("content", ""))
    return [t for t in texte if t.strip()]


def _stamm(url: str) -> str:
    """Dateistamm ohne Endung und Größen-Zusätze (feier-800.jpg, feier-1200x675.jpg, feier_scaled.webp → feier)."""
    name = unquote(urlsplit(url).path.rsplit("/", 1)[-1]).lower().rsplit(".", 1)[0]
    vorher = None
    while vorher != name:
        vorher = name
        name = re.sub(r"[-_@](?:\d{2,4}(?:x\d{2,4})?|\d{2,4}w|w\d{2,4}|\dx|small|medium|large|thumb|thumbnail|scaled|"
                      r"full|og|social)$", "", name)
    return name


def _img_adressen(a: dict[str, str]) -> list[str]:
    adressen = [a.get("src", "")] + [t.strip().split(" ")[0] for t in a.get("srcset", "").split(",")]
    return [u.strip() for u in adressen if u.strip()]


def bilder_der_seite(html: str, basis: str) -> tuple[list[tuple[str, str]], str, str]:
    """([(Adresse, Umfeld)], og:image, twitter:image) – Adressen gegen die Seite aufgelöst."""
    kandidaten: list[tuple[str, str]] = []
    for m in re.finditer(r"<img\b[^>]*>", html, re.I):
        a = _attrs(m.group(0))
        umfeld = " ".join((a.get("alt", ""), a.get("title", ""), _figcaption(html, m.start()),
                           _text(html[max(0, m.start() - 300):m.end() + 300])))
        kandidaten += [(urljoin(basis, u), umfeld) for u in _img_adressen(a)]
    og = tw = ""
    for m in re.finditer(r"<meta\b[^>]*>", html, re.I):
        a = _attrs(m.group(0))
        name = (a.get("property") or a.get("name") or "").lower()
        if name in ("og:image", "og:image:url", "og:image:secure_url") and not og and a.get("content", "").strip():
            og = urljoin(basis, a["content"].strip())
        elif name == "twitter:image" and not tw and a.get("content", "").strip():
            tw = urljoin(basis, a["content"].strip())
    meta_alt = " ".join(_attrs(m.group(0)).get("content", "") for m in re.finditer(r"<meta\b[^>]*>", html, re.I)
                        if re.search(r"(?:og|twitter):image:alt", m.group(0), re.I))
    for u in (og, tw):
        if u:
            kandidaten.append((u, meta_alt))
    return kandidaten, og, tw


def _meta(html: str, *namen: str) -> list[str]:
    """Inhalte der meta-Tags mit diesen Namen (property oder name)."""
    out = []
    for m in re.finditer(r"<meta\b[^>]*>", html, re.I):
        a = _attrs(m.group(0))
        if (a.get("property") or a.get("name") or "").lower() in namen and a.get("content", "").strip():
            out.append(a["content"].strip())
    return out


def _dateiname(bild_url: str) -> str:
    return unquote(urlsplit(bild_url).path.rsplit("/", 1)[-1])


def _logo_texte(html: str, basis: str, bild_url: str, og: str, tw: str) -> list[str]:
    """Texte, die das Bild selbst beschreiben: alt und title aller <img> mit derselben Datei (auch andere Größen),
    og:image:alt bzw. twitter:image:alt, wenn das Bild das Teilbild der Seite ist. Nicht das Umfeld – ein „Logo“ in
    der Navigation sagt nichts über das Foto im Artikel. Der Dateiname wird getrennt geprüft (_dateiname)."""
    texte = []
    stamm = _stamm(bild_url)
    for m in re.finditer(r"<img\b[^>]*>", html, re.I):
        a = _attrs(m.group(0))
        if any(_gleich(urljoin(basis, u), bild_url) or (stamm and _stamm(urljoin(basis, u)) == stamm)
               for u in _img_adressen(a)):
            texte += [a.get("alt", ""), a.get("title", "")]
    if og and _gleich(bild_url, og):
        texte += _meta(html, "og:image:alt")
    if tw and _gleich(bild_url, tw):
        texte += _meta(html, "twitter:image:alt")
    return [t for t in texte if t.strip()]


def _marken(html: str, quelle: Bildquelle, host: str) -> list[str]:
    """Namen, unter denen die Quelle auftritt: Betreiber, og:site_name, Domain ohne Endung (kinopolis.de → kinopolis)."""
    teile = host.removeprefix("www.").split(".")
    return [quelle.betreiber, *_meta(html, "og:site_name", "application-name"), teile[-2] if len(teile) >= 2 else ""]


def _register(settings: Settings, host: str) -> Bildquelle | None:
    treffer = [b for b in settings.bildquellen if _unter(host, b.host)]
    return max(treffer, key=lambda b: len(b.host)) if treffer else None


def _quelle_vorpruefen(store: Store, settings: Settings, eintrag: dict, story_id: int) -> Bildquelle:
    seite_url = eintrag["seite_url"].strip()
    host = _host(seite_url)
    if gesperrt(host):
        raise Abgelehnt(f"Host gesperrt (soziales Netzwerk oder Bildagentur): {host}")
    _intern_pruefen(seite_url)
    if eintrag.get("bild_url"):
        if gesperrt(_host(eintrag["bild_url"])):
            raise Abgelehnt(f"Host gesperrt (soziales Netzwerk oder Bildagentur): {_host(eintrag['bild_url'])}")
        _intern_pruefen(eintrag["bild_url"])
    quelle = _register(settings, host)
    if quelle is None:
        raise Abgelehnt(f"Host nicht im Bildquellen-Register: {host}")
    norm = repo.normalize_url(seite_url)
    if not any(norm in (r["url_norm"], repo.normalize_url(r["url"] or "")) for r in store.db.execute(
            "SELECT url, url_norm FROM source_documents WHERE story_id = ?", (story_id,))):
        raise Abgelehnt("seite_url ist kein Dokument dieser Story")
    return quelle


def _quelle(store: Store, settings: Settings, eintrag: dict, story_id: int, abrufen: Callable) -> dict:
    quelle = _quelle_vorpruefen(store, settings, eintrag, story_id)
    seite = abrufen(eintrag["seite_url"].strip(), bild=False)
    if not _unter(_host(seite.url or eintrag["seite_url"]), quelle.host):  # auch nicht zu einem anderen Registerhost
        raise Abgelehnt(f"Seite wird auf einen anderen Host umgeleitet: {_host(seite.url)} statt {quelle.host}")
    basis = seite.url or eintrag["seite_url"]
    kandidaten, og, tw = bilder_der_seite(seite.text, basis)
    marken = _marken(seite.text, quelle, _host(basis))
    if eintrag.get("bild_url"):
        bild_url = eintrag["bild_url"].strip()
        if not any(_gleich(bild_url, k) for k, _ in kandidaten):
            raise Abgelehnt("bild_url steht nicht auf der Seite (img, srcset, og:image, twitter:image)")
        reihe = [bild_url]
    else:
        # Teilbild der Seite: og:image, sonst twitter:image – ein Logo oder Standardbild wird übersprungen
        reihe = list(dict.fromkeys(u for u in (og, tw) if u))
        if not reihe:
            raise Abgelehnt("kein Bild auf der Seite (og:image, twitter:image)")
    fehler: Abgelehnt | None = None
    for bild_url in reihe:
        texte = _logo_texte(seite.text, basis, bild_url, og, tw)
        logo = images.logo_grund(texte, marken, datei=_dateiname(bild_url))
        if logo:
            fehler = Abgelehnt(f"Logo oder Markenbild ({logo}) – kein Beitragsbild")
            continue
        # „Marke – Text“ ist oft ein normaler Bildtext („WDR - Tamilen feiern Pongal in Köln“): nur ein Hinweis,
        # abgelehnt wird erst, wenn auch die Pixelprüfung ein Logo findet
        claim = any(images.markenclaim(t, marken) for t in texte)
        try:
            return _quelle_bild(settings, eintrag, quelle, seite, kandidaten, og, bild_url, claim, abrufen)
        except LogoPixel as exc:  # nächster Kandidat (twitter:image), sonst diese Ablehnung
            fehler = exc
    raise fehler


NUR_VON_HAND = ("kino", "festival")  # Plakate und Filmbilder: nur zu genau diesem Film, das prüft ein Mensch (2.2)
MAX_SEITEN_AUTO = 2


def register_bild(store: Store, settings: Settings, story_id: int, urls: list[str]) -> dict | None:
    """Automatische Bildkette: das Teilbild einer Belegseite, deren Host im Bildquellen-Register steht. Dieselben
    Prüfungen wie der Weg „quelle“; zusätzlich robots.txt, keine Plakate und kein Bild, das schon ein anderer Beitrag
    trägt (festes Teilbild der ganzen Website). None, wenn nichts passt; schalter.Gestoppt geht nach oben."""
    from . import quellencheck

    log = logging.getLogger(__name__)

    def abrufen(url: str, *, bild: bool) -> net.Fetched:
        if bild and store.db.execute("SELECT 1 FROM assets WHERE bild_url = ? AND story_id IS NOT ? LIMIT 1",
                                     (url, story_id)).fetchone():
            raise Abgelehnt("Bild steht schon an einem anderen Beitrag")
        return _abrufen(store, standard_abruf, url, bild=bild, uhr=time.monotonic, ende=None,
                        frist_abruf=FRIST_ABRUF)

    passend = []
    for url in dict.fromkeys(u.strip() for u in urls if (u or "").startswith(("http://", "https://"))):
        quelle = None if gesperrt(_host(url)) else _register(settings, _host(url))
        if quelle is not None and quelle.art not in NUR_VON_HAND:
            passend.append(url)
    for url in passend[:MAX_SEITEN_AUTO]:
        schalter.pruefen(store, "redaktion")
        if quellencheck.robots_status(url) == "verboten":
            log.info("Register-Bild: robots.txt verbietet %s", _host(url))
            continue
        try:
            return _quelle(store, settings, {"seite_url": url}, story_id, abrufen)
        except (Abgelehnt, Zeitlimit) as exc:
            log.info("Register-Bild nicht übernommen (%s): %s", _host(url), exc)
    return None


def _quelle_bild(settings: Settings, eintrag: dict, quelle: Bildquelle, seite, kandidaten, og: str, bild_url: str,
                 claim: bool, abrufen: Callable) -> dict:
    bild_host = _host(bild_url)
    if gesperrt(bild_host):
        raise Abgelehnt(f"Bild-Host gesperrt (soziales Netzwerk oder Bildagentur): {bild_host}")
    erlaubt = (quelle.host, *quelle.bild_hosts)
    if not any(_unter(bild_host, h) for h in erlaubt):
        raise Abgelehnt(f"Bild liegt nicht beim eingetragenen Host ({bild_host} statt {', '.join(erlaubt)})")
    # Umfeld: Dateiname, das Bild selbst und alle <img> mit gleichem Dateistamm (andere Größen desselben Bildes)
    stamm = _stamm(bild_url)
    gleich = [(k, u) for k, u in kandidaten if _gleich(k, bild_url) or (stamm and _stamm(k) == stamm)]
    umfeld = " ".join([unquote(urlsplit(bild_url).path.rsplit("/", 1)[-1])] + [u for _, u in gleich])
    treffer = agentur(umfeld)
    if treffer:
        raise Abgelehnt(f"Agenturbild ({treffer}) – nur eigenes Material der Quelle")
    seite_agentur = next((agentur(t) for t in nachweise_der_seite(seite.text) if agentur(t)), "")
    if seite_agentur:
        # Agentur-Nachweis irgendwo auf der Seite: nur ein Bild mit eigener, agenturfreier Unterschrift geht durch
        eigene = [_figcaption(seite.text, m.start()) for m in re.finditer(r"<img\b[^>]*>", seite.text, re.I)
                  if any(_gleich(urljoin(seite.url or eintrag["seite_url"], u), k) for k, _ in gleich
                         for u in _img_adressen(_attrs(m.group(0))))]
        if (og and _gleich(bild_url, og)) or not any(c and not agentur(c) for c in eigene):
            raise Abgelehnt(f"Agenturbild nicht ausgeschlossen ({seite_agentur} auf der Seite)")
    _intern_pruefen(bild_url)
    got = abrufen(bild_url, bild=True)
    ziel = _host(got.url or bild_url)  # nach Umleitungen: nie gesperrt, sonst derselbe oder der eingetragene Host
    if gesperrt(ziel) or not any(_unter(ziel, h) for h in erlaubt):
        raise Abgelehnt(f"Bild leitet auf einen anderen Host um: {ziel}")
    img = _bild_lesen(got.content, streng=True)
    if images.wenige_farben(img):
        hinweis = "Bildtext ist nur Marke bzw. Werbeslogan; " if claim else ""
        raise LogoPixel(f"Logo oder Grafik ({hinweis}wenige Farben decken {images.farbanteil(img):.0%} der Fläche) – "
                        "kein Beitragsbild")
    # „Bildquelle öffnen“ im Cockpit zeigt auf die Seite, auf der das Bild steht (dort prüft der Mensch die Herkunft)
    if quelle.art in ("kino", "festival"):  # Plakate und Filmbilder gehören dem Verleih bzw. der Produktion
        rechteinhaber = f"Verleih bzw. Produktion (über {quelle.betreiber})"
        lizenz = (f"Werbematerial des Verleihs (Plakat oder Filmbild), über {quelle.betreiber}; redaktionelle Nutzung "
                  "mit Bildnachweis; keine ausdrückliche Lizenz")
    else:
        rechteinhaber = quelle.betreiber
        lizenz = f"Material der Quelle ({quelle.art}), redaktionelle Nutzung mit Bildnachweis; keine ausdrückliche Lizenz"
    # ohne schriftliche Erlaubnis: presse-redaktionell, nur Website (2.2); Beleg ist die Fassung des Registers
    return {"img": img, "nachweis": quelle.nachweis, "rechteinhaber": rechteinhaber, "lizenz": lizenz,
            "lizenz_kuerzel": "presse-redaktionell", "umfang": "website",
            "beleg": f"Bildquellen-Register {quelle.host} (sources.toml {settings.register_fassung()}) {now_iso()}",
            "quelle_url": eintrag["seite_url"].strip(), "bild_url": bild_url,
            "original_breite": img.info["original_groesse"][0], "original_hoehe": img.info["original_groesse"][1]}


# ---- Weg „symbolbild“ ---------------------------------------------------------------------------------

def _base64_bild(wert) -> bytes:
    """bild_base64 (auch als data:image/…;base64,…) streng dekodieren; Größe vor dem Dekodieren begrenzt."""
    if not isinstance(wert, str) or not wert.strip():
        raise Abgelehnt("bild_base64 fehlt (JPEG, PNG oder WebP als base64)")
    wert = re.sub(r"^data:image/[a-z0-9.+-]+;base64,", "", wert.strip(), flags=re.I)
    wert = "".join(wert.split())
    if len(wert) > (MAX_BYTES * 4) // 3 + 4:
        raise Abgelehnt(f"Bild größer als {MAX_BYTES // 1_000_000} MB")
    try:
        daten = base64.b64decode(wert, validate=True)
    except (ValueError, binascii.Error):
        raise Abgelehnt("bild_base64 ist kein gültiges base64") from None
    if len(daten) > MAX_BYTES:
        raise Abgelehnt(f"Bild größer als {MAX_BYTES // 1_000_000} MB")
    return daten


def _symbolbild_felder(raw: dict) -> tuple[str, str, str]:
    """(alt, prompt, werkzeug) prüfen. Alt ist Pflicht und beginnt mit „Symbolbild:“ (Spezifikation Bilder 5.5)."""
    prompt = raw.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise Abgelehnt("prompt fehlt (Text, mit dem das Bild erzeugt wurde)")
    prompt = " ".join(prompt.split())
    if len(prompt) > PROMPT_MAX or not all(c.isprintable() for c in prompt):
        raise Abgelehnt(f"prompt: höchstens {PROMPT_MAX} druckbare Zeichen")
    werkzeug = raw.get("werkzeug")
    if not isinstance(werkzeug, str) or not WERKZEUG.fullmatch(werkzeug.strip()):
        raise Abgelehnt("werkzeug fehlt oder ungültig (Name des Bildwerkzeugs, höchstens 60 Zeichen, a-z 0-9 . _ : / + -)")
    alt = _alt(raw.get("alt"))
    if not alt:
        raise Abgelehnt("alt fehlt (Pflicht beim Symbolbild)")
    fehler = lizenz_mod.alt_fehler(alt)
    if not fehler and not alt.startswith(SYMBOL_ALT):
        # genau „Symbolbild: “ vorn; ein vorhandenes „Symbolbild“/„symbolbild:“ wird ersetzt, nicht verdoppelt
        alt = SYMBOL_ALT + re.sub(r"^symbolbild(?![a-zäöüß])\s*:?\s*", "", alt, flags=re.I)
        if len(alt) > ALT_MAX:
            fehler = f"Alt-Text muss mit „Symbolbild: “ {lizenz_mod.ALT_MIN} bis {ALT_MAX} Zeichen haben"
    if fehler:
        raise Abgelehnt(fehler)
    return alt, prompt, werkzeug.strip()


def _symbolbild(store: Store, settings: Settings, raw: dict, story_id: int, entwurf: dict, alt: str, prompt: str,
                werkzeug: str, von: str) -> dict:
    """Prüft Regeln und Datei; liefert die Angaben für _setzen wie die eingebaute KI-Stufe (lizenz.datensatz)."""
    if (entwurf.get("bild_origin") or "") not in ERSETZBAR:
        raise Abgelehnt(f"Entwurf hat schon ein Bild mit Lizenz ({entwurf['bild_origin']}) – kein KI-Symbolbild "
                        "darüber (Spezifikation Bilder 4.2, Punkt 2)")
    sperre = bilder.symbolbild_sperre(store, settings, story_id,
                                      (entwurf.get("titel") or "", entwurf.get("teaser") or "",
                                       entwurf.get("kategorie") or "", prompt, alt))
    if sperre:
        raise Abgelehnt(sperre)
    img = _bild_lesen(_base64_bild(raw.get("bild_base64")), streng=False)
    breite, hoehe = img.info["original_groesse"]
    modell = f"claude-code:{werkzeug}"
    fi = FeaturedImage(b"", "", "image/jpeg", bilder.KI_CREDIT, "ki", prompt=prompt, modell=modell, breite=breite,
                       hoehe=hoehe)
    d = lizenz_mod.datensatz(fi, von=f"agent:{von}", alt=alt)
    return {"img": img, "nachweis": d["attribution"], "rechteinhaber": d["rechteinhaber"], "lizenz": d["lizenz"],
            "lizenz_kuerzel": d["lizenz_kuerzel"], "umfang": d["umfang"], "herkunft": d["herkunft"], "ki": True,
            "ki_modell": d["ki_modell"], "prompt_hash": d["prompt_hash"], "prompt": prompt, "werkzeug": werkzeug,
            "beleg": f"KI-Symbolbild der Agent-Sitzung ({modell}) {now_iso()}", "quelle_url": "", "bild_url": "",
            "original_breite": breite, "original_hoehe": hoehe}


# ---- Entwurf und Ablauf -------------------------------------------------------------------------------

def _wartender_entwurf(store: Store, story_id: int) -> dict:
    rows = [dict(r) for r in store.db.execute(
        "SELECT id, status, uid, titel, teaser, kategorie, bild_datei, bild_alt, bild_origin FROM drafts "
        "WHERE story_id = ? ORDER BY id DESC",
        (story_id,))]
    offen = [r for r in rows if r["status"] in OPEN_STATES]
    if offen:
        return offen[0]
    if any(r["status"] not in ("abgelehnt",) for r in rows):
        raise Abgelehnt("schon freigegeben (veröffentlichte Beiträge ändert dieser Weg nicht)")
    raise Abgelehnt("kein wartender Entwurf")


def _setzen(store: Store, settings: Settings, entwurf: dict, story_id: int, weg: str, bild: dict,
            alt: str | None, von: str) -> dict:
    herkunft = bild.get("herkunft") or weg  # symbolbild: Herkunft „ki“ wie bei der eingebauten KI-Stufe
    ki = bool(bild.get("ki"))
    data = images._encode(ImageOps.fit(bild["img"].convert("RGB"), SIZE, Image.Resampling.LANCZOS), ki=ki)
    basis = (entwurf.get("bild_datei") or f"{(entwurf.get('uid') or 'bild')[:12]}-{entwurf['id']}.jpg")
    basis = re.sub(r"(?:-e\d+)?-(?:\d+|[0-9a-f]{8})$", "", basis.removesuffix(".jpg"))
    # Entwurfsnummer fest im Namen: zwei Entwürfe teilen nie eine Datei (und nie einen Lizenz-Datensatz)
    stem = f"{basis}-e{entwurf['id']}-{hashlib.sha256(data).hexdigest()[:8]}"
    original = bild.get("original_breite") or 0, bild.get("original_hoehe") or 0
    if not all(original):  # ohne Angabe der Quelle: Maße der geprüften Datei
        original = bild["img"].info.get("original_groesse") or (0, 0)
    fi = FeaturedImage(data, f"{stem}.jpg", "image/jpeg", bild["nachweis"], herkunft, breite=original[0],
                       hoehe=original[1])
    name, thumb = images.save_pair(fi, settings.bilder_dir, stem)
    felder = {"bild_datei": name, "bild_credit": bild["nachweis"], "bild_origin": herkunft}
    if alt is not None:
        felder["bild_alt"] = alt
    sets = ", ".join(f"{k} = ?" for k in felder)
    marks = ",".join("?" for _ in OPEN_STATES)
    alt_datei = entwurf.get("bild_datei")
    # Lizenz-Datensatz und Bild am Entwurf in einer Transaktion; das UPDATE gilt nur, solange der Entwurf noch wartet
    # und noch das Bild trägt, von dem dieser Vorschlag ausging (zwischen Prüfung und hier lagen die Abrufe).
    gesetzt = False
    with store.lock:
        db = store.db
        try:
            if db.in_transaction:
                db.commit()
            db.execute("BEGIN IMMEDIATE")
            if ki and bilder.ki_bilder(store, story_id) >= settings.ki_bilder_je_artikel:  # zweiter Aufruf parallel
                raise Abgelehnt(f"höchstens {settings.ki_bilder_je_artikel} KI-Bild(er) je Story "
                                "(RADAR_KI_BILDER_JE_ARTIKEL) – schon erreicht")
            if ki and bilder.ki_bilder_heute(store) >= settings.ki_bilder_tag:  # Tagesgrenze ebenso
                raise Abgelehnt(f"höchstens {settings.ki_bilder_tag} KI-Bild(er) je Tag (RADAR_KI_BILDER_TAG) – "
                                "heute schon erreicht, die Bildkarte bleibt")
            asset_id = repo.asset_einfuegen(db, repo.asset_werte(
                datei=name, herkunft=herkunft, ki=ki, daten=data, story_id=story_id, draft_id=entwurf["id"],
                rechteinhaber=bild["rechteinhaber"], lizenz=bild["lizenz"], umfang=bild.get("umfang") or "",
                attribution=bild["nachweis"], quelle_url=bild["quelle_url"], urheber=bild.get("urheber") or "",
                lizenz_kuerzel=bild.get("lizenz_kuerzel") or "", lizenz_url=bild.get("lizenz_url") or "",
                bild_url=bild.get("bild_url") or "", bearbeitung="zugeschnitten", beleg=bild.get("beleg") or "",
                ki_modell=bild.get("ki_modell") or "", prompt_hash=bild.get("prompt_hash") or "",
                geprueft_von=f"agent:{von}", geprueft_am=now_iso(), original_breite=fi.breite,
                original_hoehe=fi.hoehe,
                alt=alt if alt is not None else entwurf.get("bild_alt") or ""))
            cur = db.execute(
                f"UPDATE drafts SET {sets}, updated_at = ?, bearbeitet_von = ? "
                f"WHERE id = ? AND status IN ({marks}) AND bild_datei IS ?",
                (*felder.values(), now_iso(), von, entwurf["id"], *OPEN_STATES, alt_datei))
            if cur.rowcount == 1:
                db.commit()
                gesetzt = True
            else:
                db.rollback()  # nimmt den Lizenz-Datensatz mit zurück
        except sqlite3.OperationalError as exc:  # Datenbank belegt o. Ä.: nichts gesetzt, später erneut
            db.rollback()
            gesetzt = False
            raise NichtBearbeitet(f"Datenbank belegt ({str(exc)[:60]}) – später erneut senden") from None
        except BaseException:
            db.rollback()
            gesetzt = False
            raise
        finally:
            if not gesetzt:
                aktuell = (store.get_draft(entwurf["id"]) or {}).get("bild_datei")
                if name not in (alt_datei, aktuell):
                    for neu in (name, thumb):
                        (settings.bilder_dir / neu).unlink(missing_ok=True)
    if not gesetzt:
        raise Abgelehnt("Entwurf hat sich während des Abrufs geändert (freigegeben oder anderes Bild)")
    try:  # nach dem Festschreiben darf ein Schreibfehler das Protokoll unten nicht verhindern
        images.datei_sicherstellen(fi, settings.bilder_dir, name)
    except OSError:
        logging.getLogger(__name__).exception("Bilddatei %s ließ sich nicht wiederherstellen", name)
    andere = alt_datei and store.db.execute(  # nie eine Datei löschen, auf die ein anderer Entwurf zeigt
        "SELECT 1 FROM drafts WHERE bild_datei = ? AND id != ? LIMIT 1", (alt_datei, entwurf["id"])).fetchone()
    for alt_pfad in (() if andere else (alt_datei, (alt_datei or "").replace(".jpg", "-thumb.jpg"))):
        if alt_pfad and alt_pfad not in (name, thumb):
            (settings.bilder_dir / alt_pfad).unlink(missing_ok=True)
    # Protokoll ohne Personendaten: Host, Asset-Nummer und kurzer Hash; die volle Adresse steht im Lizenz-Datensatz
    host, kurz = _host(bild.get("bild_url", "")), adress_hash(bild.get("bild_url", ""))
    if weg == "symbolbild":  # kein Abruf: Werkzeug und Prompt-Text ins Protokoll, der Hash steht im Datensatz
        store.event("bild", id=entwurf["id"], aktion="agent_symbolbild", origin=herkunft, von=von[:60],
                    asset=asset_id,
                    werkzeug=bild.get("werkzeug") or "", prompt=bild.get("prompt") or "",
                    prompt_hash=bild.get("prompt_hash") or "")
        notiz = (f"Bild mit Nachweis (symbolbild, KI, {bild.get('werkzeug')}): Asset {asset_id}, "
                 f"Prompt #{(bild.get('prompt_hash') or '')[:10]}")
    else:
        store.event("bild", id=entwurf["id"], aktion=f"agent_{weg}", origin=weg, von=von, asset=asset_id,
                    bild_host=host, bild_hash=kurz)
        notiz = f"Bild mit Nachweis ({weg}): Asset {asset_id}, {host}, #{kurz}"
    repo.aktion(store, wer=von, aktion="bild", draft_id=entwurf["id"], story_id=story_id, kanal="redaktion",
                ausloeser="agent", notiz=notiz)
    return {"ergebnis": "gesetzt", "grund": "Bild gesetzt", "entwurf_id": entwurf["id"],
            "nachweis": bild["nachweis"], "lizenz": bild["lizenz"]}


def _eins(store: Store, settings: Settings, raw, nr: int, von: str, abrufen: Callable) -> dict:
    out: dict = {"nr": nr, "story_id": raw.get("story_id") if isinstance(raw, dict) else None}
    try:
        if not isinstance(raw, dict):
            raise Abgelehnt("Eintrag muss ein Objekt sein")
        if raw.get("weg") not in WEGE:
            raise Abgelehnt("weg muss „commons“, „quelle“ oder „symbolbild“ sein")
        sid = raw.get("story_id")
        if not isinstance(sid, int) or isinstance(sid, bool):
            raise Abgelehnt("story_id fehlt")
        if raw["weg"] == "symbolbild":
            alt, prompt, werkzeug = _symbolbild_felder(raw)
            entwurf = _wartender_entwurf(store, sid)
            bild = _symbolbild(store, settings, raw, sid, entwurf, alt, prompt, werkzeug, von)
            schalter.pruefen(store, "redaktion")  # unmittelbar vor dem Setzen (kein Abruf nach außen)
            return {**out, **_setzen(store, settings, entwurf, sid, "symbolbild", bild, alt, von)}
        for feld in ("seite_url", "bild_url"):
            wert = raw.get(feld)
            if feld == "bild_url" and wert in (None, ""):
                continue
            if not isinstance(wert, str) or len(wert) > 2000 or not wert.strip().lower().startswith(("http://", "https://")):
                raise Abgelehnt(f"{feld}: nur http/https-Adressen")
            teile = urlsplit(wert.strip())
            try:
                port = teile.port
            except ValueError:
                port = -1
            if feld == "bild_url" and (port is not None or "@" in teile.netloc):
                raise Abgelehnt("bild_url: keine Adresse mit Port oder Benutzerteil")
        alt = _alt(raw.get("alt"))
        if raw["weg"] == "commons":
            commons_datei(raw["seite_url"])  # Form prüfen, bevor etwas abgerufen wird
        entwurf = _wartender_entwurf(store, sid)
        if raw["weg"] == "commons":
            bild = _commons(raw, abrufen)
        else:
            bild = _quelle(store, settings, raw, sid, abrufen)
        return {**out, **_setzen(store, settings, entwurf, sid, raw["weg"], bild, alt, von)}
    except Abgelehnt as exc:
        return {**out, "ergebnis": "abgelehnt", "grund": str(exc)[:300]}


ERGEBNISSE = ("gesetzt", "abgelehnt", "nicht_bearbeitet")


def _protokoll_ohne_bild(store: Store, von: str, ergebnis: dict, eintrag, abgerufen: bool) -> None:
    """Protokollzeile für jeden Eintrag, bei dem etwas nach außen abgerufen wurde, auch ohne Bild (gesetzte Bilder
    schreibt _setzen). Nur Ergebnis, Weg und Grund – keine Personendaten (Urhebernamen stehen nie im Grund)."""
    if ergebnis["ergebnis"] == "gesetzt":
        return
    if not abgerufen and not (isinstance(eintrag, dict) and eintrag.get("weg") == "symbolbild"):
        return
    try:
        _protokoll_schreiben(store, von, ergebnis, eintrag)
    except sqlite3.OperationalError as exc:  # Protokoll belegt: nicht als 500 enden, aber im Log festhalten
        logging.getLogger(__name__).warning("Protokollzeile Bild nicht geschrieben: %s", exc)


def _protokoll_schreiben(store: Store, von: str, ergebnis: dict, eintrag) -> None:
    sid = ergebnis.get("story_id") if isinstance(ergebnis.get("story_id"), int) else None
    weg = eintrag.get("weg") if isinstance(eintrag, dict) and eintrag.get("weg") in WEGE else "?"
    repo.aktion(store, wer=von, aktion=f"bild_{ergebnis['ergebnis']}", story_id=sid, kanal="redaktion",
                ausloeser="agent", notiz=f"{weg}: {ergebnis.get('grund') or ''}"[:300])
    if weg == "symbolbild":  # Prompt-Text auch bei Ablehnung im Protokoll (Prüfung gegen die heiklen Themen)
        prompt = eintrag.get("prompt") if isinstance(eintrag.get("prompt"), str) else ""
        werkzeug = eintrag.get("werkzeug").strip() if isinstance(eintrag.get("werkzeug"), str) else ""
        store.event("bild_symbolbild", story=sid, ergebnis=ergebnis["ergebnis"], von=von[:60],
                    grund=(ergebnis.get("grund") or "")[:300], prompt=" ".join(prompt.split())[:PROMPT_MAX],
                    werkzeug=werkzeug if WERKZEUG.fullmatch(werkzeug) else "")


def annehmen(store: Store, settings: Settings, raw, *, von: str = "agent", abruf: Callable | None = None,
             max_bilder: int = MAX_BILDER, frist_gesamt: float | None = None, frist_abruf: float = FRIST_ABRUF,
             uhr: Callable[[], float] = time.monotonic) -> dict:
    """Bildvorschläge annehmen. Hält der Schalter „redaktion“ schon vorher an, wirft schalter.Gestoppt (nichts getan);
    hält er mitten im Stapel an, enthält die Antwort die bisherigen Ergebnisse und „angehalten“."""
    schalter.pruefen(store, "redaktion")
    items = raw.get("bilder") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        raise ValueError('Bilder: erwartet {"bilder": [...]} oder eine Liste')
    if len(items) > max_bilder:
        raise ValueError(f"höchstens {max_bilder} Bilder je Aufruf")
    if not isinstance(von, str) or not re.fullmatch(r"[a-z0-9-]{1,40}", von):
        raise ValueError("von: nur a-z, 0-9 und Bindestrich, höchstens 40 Zeichen")
    abruf = abruf or (lambda url, frist=None, bild=False: standard_abruf(url, frist=frist, bild=bild))
    ende = uhr() + frist_gesamt if frist_gesamt is not None else None

    abgerufen = [0]  # Abrufe nach außen (gezählt unmittelbar vor dem Aufruf, nach Schalter und Frist)

    def abrufen(url: str, *, bild: bool) -> net.Fetched:
        return _abrufen(store, abruf, url, bild=bild, uhr=uhr, ende=ende, frist_abruf=frist_abruf, zaehler=abgerufen)

    ergebnisse: list[dict] = []
    angehalten = None
    for nr, eintrag in enumerate(items, 1):
        vorher = abgerufen[0]
        if angehalten is None and (ende is None or uhr() < ende):
            try:
                ergebnisse.append(_eins(store, settings, eintrag, nr, von, abrufen))
                _protokoll_ohne_bild(store, von, ergebnisse[-1], eintrag, abgerufen[0] > vorher)
                continue
            except Zeitlimit:
                pass
            except NichtBearbeitet as exc:
                sid = eintrag.get("story_id") if isinstance(eintrag, dict) else None
                ergebnisse.append({"nr": nr, "story_id": sid, "ergebnis": "nicht_bearbeitet",
                                   "grund": f"nicht bearbeitet: {exc}"})
                _protokoll_ohne_bild(store, von, ergebnisse[-1], eintrag, abgerufen[0] > vorher)
                continue
            except schalter.Gestoppt as exc:
                angehalten = {"kanal": exc.sperre["kanal"], "seit": exc.sperre["seit"]}
        grund = "nicht bearbeitet: angehalten" if angehalten else "nicht bearbeitet: Zeitlimit"
        sid = eintrag.get("story_id") if isinstance(eintrag, dict) else None
        ergebnisse.append({"nr": nr, "story_id": sid, "ergebnis": "nicht_bearbeitet", "grund": grund})
        _protokoll_ohne_bild(store, von, ergebnisse[-1], eintrag, abgerufen[0] > vorher)
    out = {"ergebnisse": ergebnisse, **{k: sum(1 for e in ergebnisse if e["ergebnis"] == k) for k in ERGEBNISSE}}
    if angehalten:
        out["angehalten"] = angehalten
    return out
