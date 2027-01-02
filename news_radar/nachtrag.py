"""Nachtrag (Rückblick): eine Story aus einem Vorschlag mit Quellen anlegen – ohne Scan, ohne Modell, ohne Kosten.

  POST /api/agent/vorschlag  (Bearer RADAR_AGENT_TOKEN)   ·   python -m news_radar agent vorschlag --datei v.json

Eingabe: {"vorschlaege": [...]} oder eine Liste (Web höchstens 5, CLI höchstens 100 je Aufruf). Je Vorschlag:
arbeitstitel, datum (JJJJ-MM-TT, Tag des Ereignisses oder der Meldung), rubrik, ort, bezug, heikel, quellen
[{url, titel, herausgeber, datum, sprache, art}], optional kernfakten, bild_hinweis (nur Hinweise für den Agenten,
nie Belege) und erzwingen (legt trotz „vielleicht schon vorhanden“ an).

Story ergänzen: mit story_id (positive Ganzzahl) hängt der Vorschlag seine neuen Quellen an eine bestehende Story im
Status „recherche_erforderlich“ („In Nachrecherche“) ohne Entwurf an, an der gerade kein Job läuft (Kennungen
Q<n+1> …) – egal ob Herkunft „nachtrag“ oder „radar“ (Scan) –, und gibt sie wieder zum Schreiben frei (Status „neu“;
eine Story vom Scan bekommt wieder einen Recherche-Job). Adressen, die schon Beleg dieser Story sind, werden nicht
geholt; die Titel-Ähnlichkeit wird nicht geprüft und erzwingen ignoriert. Ergebnis „ergaenzt“, ohne Neues „vorhanden“.

Ergebnis je Vorschlag: angelegt · vorhanden (alle Adressen sind schon Beleg derselben Story) · vielleicht_vorhanden
(ähnlicher Titel, gleicher oder unbekannter Ort, im selben Zeitraum) · abgelehnt · nicht_bearbeitet (Zeitlimit oder
Stopp). Dublettenprüfung und Anlegen laufen zusammen in einer Schreibtransaktion.

Der Radar holt jede Quelle selbst (net.safe_get, Stopp-Schalter vor jedem Abruf) und legt sie als source_documents
an; Text und Titel eines Dokuments stammen nie aus dem Vorschlag, sondern aus der abgerufenen Seite (Titel aus
og:title bzw. <title>, sonst leer) – sonst würde ein erfundener „Titel“ zur Fundstelle im Gate. PDF-Quellen
(Drucksachen, Urteile, Berichte) liest pypdf: höchstens 8 MB, ab der Seite aus dem Anker „#page=N“ (sonst Seite 1),
höchstens 40 Seiten bzw. TEXT_MAX; Titel aus den PDF-Metadaten; der Anker bleibt im Link und in der Adresse für die
Dublettenprüfung. Danach steht die Story im Agent-Export
(Herkunft „nachtrag“, Status „neu“, kein Job) und läuft durch Import und Gate wie jede andere.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import date, timedelta
from difflib import SequenceMatcher
from html import unescape
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, ValidationError, field_validator

from . import net, schalter, sources
from .agents import Kontext
from .agents.research import VOLLTEXT_MIN
from .config import Settings
from .store import Store, now_iso
from .workflow import repo

RUBRIKEN = ("news", "community", "entertainment", "kino", "events", "kueche", "sport", "kultur")
MAX_QUELLEN = 6
MAX_VORSCHLAEGE = 100  # CLI je Aufruf; die Web-Route erlaubt höchstens WEB_MAX_VORSCHLAEGE
WEB_MAX_VORSCHLAEGE = 5
WEB_FRIST_GESAMT = 90.0  # Sekunden je Web-Aufruf (der Webserver bricht nach 120 s ab)
FRIST_ABRUF = 20.0  # Sekunden je Seitenabruf (gesamt, nicht je Socket-Operation)
FRUEHESTES = date(2020, 1, 1)
ZEITRAUM_TAGE = 14  # Titel-Ähnlichkeit: im Abstand von höchstens so vielen Tagen zum Ereignisdatum
AEHNLICH = 0.82
TEXT_MAX = 20000


class Quelle(BaseModel):
    url: str = Field(max_length=2000)
    titel: str = Field(default="", max_length=300)  # nur zur Orientierung, wird nie Dokument-Titel
    herausgeber: str = Field(default="", max_length=120)
    datum: str = Field(default="", max_length=40)
    sprache: str = Field(default="de", max_length=8)
    art: str = Field(default="", max_length=40)


class Vorschlag(BaseModel):
    arbeitstitel: str = Field(min_length=3, max_length=200)
    datum: str
    rubrik: str
    ort: str = Field(default="", max_length=120)
    bezug: str = Field(default="", max_length=1000)
    heikel: bool = False
    quellen: list[Quelle] = Field(min_length=1)
    kernfakten: list[str] = Field(default_factory=list, max_length=12)
    bild_hinweis: str = Field(default="", max_length=300)
    erzwingen: bool = False
    story_id: int | None = Field(default=None, gt=0, le=2_147_483_647, strict=True)  # ergänzen statt anlegen
    neu_abrufen: bool = False  # mit story_id: Quellen, die schon Beleg sind, neu abrufen und ihren Text ersetzen

    @field_validator("datum")
    @classmethod
    def _datum(cls, v: str) -> str:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v or ""):
            raise ValueError("datum muss JJJJ-MM-TT sein")
        date.fromisoformat(v)  # wirft bei 2026-02-30
        return v

    @field_validator("rubrik")
    @classmethod
    def _rubrik(cls, v: str) -> str:
        if v not in RUBRIKEN:
            raise ValueError(f"rubrik muss eine von {', '.join(RUBRIKEN)} sein")
        return v

    @field_validator("kernfakten")
    @classmethod
    def _kernfakten(cls, v: list[str]) -> list[str]:
        if any(len(k) > 300 for k in v):
            raise ValueError("je Kernfakt höchstens 300 Zeichen")
        return v

    @field_validator("quellen")
    @classmethod
    def _quellen(cls, v: list[Quelle]) -> list[Quelle]:
        if len(v) > MAX_QUELLEN:
            raise ValueError(f"höchstens {MAX_QUELLEN} Quellen")
        for q in v:
            if not q.url.lower().startswith(("http://", "https://")):
                raise ValueError(f"nur http/https-Adressen ({q.url[:80]})")
        return v


class VorschlagAbgelehnt(ValueError):
    pass


_TITEL_RES = (
    re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']*)["\']', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+property=["\']og:title["\']', re.I),
)
_META_RE = re.compile(r"<meta", re.I)
_TITLE_START_RE = re.compile(r"<(title)", re.I)  # wie bisher „<title[^>]*>“, aber linear (sources.bloecke)


def _og_titel(roh: str) -> list[str]:
    """og:title je Muster (erster Treffer auf der Seite, Muster in Reihenfolge) – linear: nur an „<meta“-Stellen
    geprüft und je Tag höchstens bis kurz hinter sein Ende (ein Regex über die Rohseite wäre bei fehlendem „>“
    quadratisch)."""
    treffer: list[str | None] = [None] * len(_TITEL_RES)
    pos = 0
    while None in treffer:  # nur im Original suchen: Positionen aus roh.lower() verrutschen bei „İ“
        meta = _META_RE.search(roh, pos)
        j = roh.find(">", meta.start()) if meta else -1
        if j < 0:
            break
        i = meta.start()
        for n, rx in enumerate(_TITEL_RES):
            if treffer[n] is None:
                m = rx.match(roh, i, j + 1000)
                if m:
                    treffer[n] = m.group(1)
        pos = j + 1
    return [t for t in treffer if t is not None]


SEITE_MAX = 3_000_000  # Bytes je HTML-Seite
PDF_MAX = 8_000_000  # Bytes je PDF-Datei
PDF_SEITEN_MAX = 40  # gelesen ab der Anker-Seite, bis TEXT_MAX (pdf_kind.SEITEN_MAX)
PDF_TYPES = ("application/pdf",)
ANKER_JE_DATEI = 2  # Quellen je Vorschlag, die auf dieselbe Datei zeigen (verschiedene Seiten)
_ANKER_RE = re.compile(r"#page=([0-9]{1,5})\Z")


class Unlesbar(ValueError):
    """Die Quelle ist abgerufen, aber nicht lesbar; der Text der Ausnahme ist der Grund für den Bericht."""


def standard_abruf(url: str, frist: float | None = None) -> net.Fetched:
    """Seite oder PDF holen: SSRF-Schutz, Umleitungen geprüft, Größenlimit (net.safe_get) schon beim Lesen nach dem
    gemeldeten Content-Type: PDF höchstens PDF_MAX, alles andere höchstens SEITE_MAX Bytes."""
    return net.safe_get(url, accept=net.TEXT_TYPES + PDF_TYPES, timeout=8, max_bytes=SEITE_MAX,
                        max_bytes_je_typ={PDF_TYPES[0]: PDF_MAX}, frist=frist)


def anker_seite(url: str) -> int:
    """Seite aus dem Anker „#page=N“ (ab 1); 0 ohne Anker."""
    m = _ANKER_RE.search(url or "")
    return int(m.group(1)) if m and int(m.group(1)) > 0 else 0


def adresse_norm(url: str, pdf: bool = True) -> str:
    """Normalisierte Adresse. Bei PDF bleibt ein Seitenanker ab Seite 2 Teil davon (dieselbe Datei, andere Seite =
    andere Adresse); „#page=1“ gilt wie ohne Anker, bei HTML zählt der Anker nie. Vor dem Abruf (Typ noch unbekannt)
    wird mit pdf=True gesucht; die ankerlose Form prüft _dublette zusätzlich."""
    n = anker_seite(url)
    return repo.normalize_url(url) + (f"#page={n}" if pdf and n > 1 else "")


_OHNE_ANKER_SQL = "CASE WHEN instr({0}, '#page=') > 0 THEN substr({0}, 1, instr({0}, '#page=') - 1) ELSE {0} END"


def ist_pdf(seite: net.Fetched) -> bool:
    return seite.content_type.lower().startswith(PDF_TYPES) or seite.content[:5] == b"%PDF-"


PDF_ZEIT_MAX = 20.0  # Sekunden je PDF im Kindprozess (höchstens; sonst der Rest der Frist)
PDF_BEFEHL = [sys.executable, "-I", str(Path(__file__).with_name("pdf_kind.py"))]  # austauschbar (Tests)
PDF_PARALLEL = 2  # Kinder zugleich je Prozess (je höchstens 300 MB, pdf_kind.SPEICHER_MAX)
_PDF_PLAETZE = threading.BoundedSemaphore(PDF_PARALLEL)


def pdf_lesen(daten: bytes, ab_seite: int = 1, frist: float | None = None) -> tuple[str, str, str]:
    """(Text, Titel, Hinweis „gekürzt …“ oder leer) eines PDF ab `ab_seite`, höchstens PDF_SEITEN_MAX Seiten bzw. TEXT_MAX Zeichen; Titel nur aus den
    Metadaten (/Title). Gelesen wird in einem eigenen Prozess (pdf_kind.py) mit hartem Zeitlimit (Rest der Frist,
    höchstens PDF_ZEIT_MAX) und Speichergrenze – eine präparierte Datei hält den Web-Worker nicht auf.
    Verschlüsselt, kaputt, zu groß oder zu aufwendig → Unlesbar (nie eine andere Ausnahme)."""
    if len(daten) > PDF_MAX:
        raise Unlesbar(f"PDF zu groß (mehr als {PDF_MAX // 1_000_000} MB)")
    ende = time.monotonic() + (PDF_ZEIT_MAX if frist is None else min(PDF_ZEIT_MAX, frist - time.monotonic()))
    if ende <= time.monotonic() or not _PDF_PLAETZE.acquire(timeout=ende - time.monotonic()):
        raise Unlesbar("PDF zu aufwendig (Zeitlimit)")  # höchstens PDF_PARALLEL Kinder zugleich
    try:
        zeit = ende - time.monotonic()
        if zeit <= 0:
            raise Unlesbar("PDF zu aufwendig (Zeitlimit)")
        lauf = subprocess.run([*PDF_BEFEHL, str(max(1, ab_seite))], input=daten, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=zeit, check=False,  # Warnungen nicht sammeln
                              env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C.UTF-8"})
    except subprocess.TimeoutExpired:
        raise Unlesbar("PDF zu aufwendig (Zeitlimit)") from None
    except OSError:
        raise Unlesbar("PDF nicht lesbar (Leser nicht startbar)") from None
    finally:
        _PDF_PLAETZE.release()
    try:
        out = json.loads(lauf.stdout.decode("utf-8"))
    except ValueError:
        out = None
    if lauf.returncode != 0 or not isinstance(out, dict):
        raise Unlesbar("PDF zu aufwendig")  # vom Speicherlimit beendet o. Ä.
    if out.get("fehler"):
        raise Unlesbar(str(out["fehler"])[:120])
    return (str(out.get("text") or "")[:TEXT_MAX], sources.clean_text(str(out.get("titel") or ""))[:300],
            str(out.get("hinweis") or "")[:120])


def _flach(s: str) -> str:
    s = (s or "").lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]", "", s)


def herausgeber(name: str, url: str) -> str:
    """Herausgeber für die Quellenangabe: der Host der tatsächlich gelesenen Adresse (nach Umleitungen). Ein Name aus
    dem Vorschlag gilt nur, wenn er zum Host passt („SRF“ ↔ srf.ch), sonst steht der Host da."""
    host = (urlsplit(url).hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    if not host:
        return ""
    kern, n = _flach(host.rsplit(".", 1)[0]), _flach(name)
    if n and (n == _flach(host) or (len(n) >= 3 and n in kern) or (len(kern) >= 3 and kern in n)):
        return name.strip()[:120]
    return host[:120]


def _datum_streng(wert: str) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", wert or ""):
        return ""
    try:
        date.fromisoformat(wert)
    except ValueError:
        return ""
    return wert


LD_BLOECKE_MAX = 20
_SCRIPT_START_RE = re.compile(r"<(script)\b", re.I)
_LD_TYP_RE = re.compile(r"type\s*=\s*[\"']?application/ld\+json", re.I)
LD_BYTES_MAX = 200_000  # Zeichen JSON-LD je Seite zusammen
LD_TYPEN = {"Movie", "Event", "ScreeningEvent", "NewsArticle", "Article"}
LD_FELDER = ("name", "description", "startDate", "endDate", "datePublished", "location.name", "location.address",
             "director", "actor", "duration", "inLanguage", "offers.price")
LD_KOPF = "Angaben der Seite (strukturierte Daten)"


def _ld_bloecke(roh: str) -> list[str]:
    """Inhalte der <script type="application/ld+json">-Blöcke – linear über sources.bloecke (kein Regex über
    die Rohseite: „(.*?)</script>“ wäre bei fehlenden Schluss-Tags quadratisch). Höchstens LD_BLOECKE_MAX Blöcke und
    zusammen LD_BYTES_MAX Zeichen; ein Block darüber und alles danach wird ignoriert."""
    gefunden, summe = [], 0
    for anfang, inhalt_anfang, inhalt_ende, _ in sources.bloecke(roh, _SCRIPT_START_RE):
        if len(gefunden) >= LD_BLOECKE_MAX:
            break
        if not _LD_TYP_RE.search(roh, anfang, inhalt_anfang):
            continue
        summe += inhalt_ende - inhalt_anfang
        if summe > LD_BYTES_MAX:
            break
        gefunden.append(roh[inhalt_anfang:inhalt_ende])
    return gefunden


def _ld_objekte(roh: str):
    for block in _ld_bloecke(roh):
        try:
            daten = json.loads(block.strip())
        except (ValueError, RecursionError):  # kaputt oder zu tief verschachtelt: Block überspringen
            continue
        stapel = daten if isinstance(daten, list) else [daten]
        for obj in stapel:
            if isinstance(obj, dict):
                yield obj
                stapel_graph = obj.get("@graph")
                if isinstance(stapel_graph, list):
                    yield from (o for o in stapel_graph if isinstance(o, dict))


LD_TIEFE_MAX = 5


def _ld_werte(wert, tiefe: int = 0) -> list[str]:
    """Wörtliche Werte: Text und Zahlen unverändert, Personen/Orte über name, Adressen über ihre Felder; tiefer als
    LD_TIEFE_MAX Ebenen wird nicht gelesen."""
    if isinstance(wert, (str, int, float)) and not isinstance(wert, bool):
        return [sources.clean_text(unescape(str(wert)))]
    if tiefe >= LD_TIEFE_MAX:
        return []
    if isinstance(wert, list):
        return [w for x in wert for w in _ld_werte(x, tiefe + 1)]
    if isinstance(wert, dict):
        if "name" in wert:
            return _ld_werte(wert["name"], tiefe + 1)
        teile = [w for k in ("streetAddress", "postalCode", "addressLocality", "addressRegion", "addressCountry")
                 for w in _ld_werte(wert.get(k), tiefe + 1)]
        return [" ".join(teile)] if teile else []
    return []


_UTC_RE = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|\+00:?00)")


def _ortszeit(wert: str) -> str:
    """Beginn und Ende in Weltzeit („13:30:00.000Z“) als Ortszeit: Sonst stünde im Beitrag 13:30 statt 14:30 Uhr."""
    from .dates import parse_de_termin

    zeit = parse_de_termin(wert)[0] if _UTC_RE.fullmatch(wert) else None
    return f"{zeit:%Y-%m-%dT%H:%M} (Ortszeit)" if zeit else wert


def _ist_termin(typen: set) -> bool:
    return any(isinstance(t, str) and t.endswith("Event") for t in typen)


def _typen(obj: dict) -> set[str]:
    """@type als Menge – nur Strings (eine Liste mit Objekten oder Zahlen darf nicht werfen)."""
    typ = obj.get("@type")
    if isinstance(typ, str):
        return {typ}
    return {x for x in typ if isinstance(x, str)} if isinstance(typ, list) else set()


_CANONICAL_RE = re.compile(r"<link\b[^>]{0,300}?rel\s*=\s*[\"']?canonical[^>]{0,300}>", re.I)
_HREF_RE = re.compile(r"href\s*=\s*[\"']?([^\"'\s>]{1,500})", re.I)


def _seiten_kennungen(roh: str, titel: str = "") -> list[str]:
    """Titel der Seite (og:title, <title>) und der Pfad der kanonischen Adresse, normalisiert – damit ein Termin aus
    JSON-LD der Seite zugeordnet werden kann."""
    werte = [titel, *_og_titel(roh)]
    block = next(sources.bloecke(roh, _TITLE_START_RE), None)
    if block:
        werte.append(roh[block[1]:block[2]])
    m = _CANONICAL_RE.search(roh[:200_000])
    href = _HREF_RE.search(m.group(0)) if m else None
    if href:
        werte.append(urlsplit(href.group(1)).path.replace("-", " ").replace("/", " "))
    return [k for k in (_norm(unescape(w or "")) for w in werte) if len(k) >= 4]


def _passt_zur_seite(name: str, kennungen: list[str]) -> bool:
    n = _norm(name)
    return len(n) >= 4 and any(n in k or (len(k) >= 8 and k in n) for k in kennungen)


def _zur_seite(objekte: list[dict], kennungen: list[str]) -> list[dict]:
    """Nur das Objekt, das zur Seite gehört: genau eines, oder das eine, dessen Name zu Titel oder kanonischer Adresse
    passt. Objekte ohne Namen nie (sie lassen sich keiner Seite zuordnen)."""
    mit_name = [o for o in objekte if _ld_werte(o.get("name"))]
    if len(mit_name) == 1:
        return mit_name
    passend = [o for o in mit_name if _passt_zur_seite(" ".join(_ld_werte(o.get("name"))), kennungen)]
    return passend if len(passend) == 1 else []


def _kuerzen(text: str, grenze: int) -> str:
    """Höchstens `grenze` Zeichen, nur an einer Zeilengrenze – nie mitten in einem Wert."""
    if len(text) <= grenze:
        return text
    schnitt = text.rfind("\n", 0, grenze + 1)
    return text[:schnitt].rstrip() if schnitt > 0 else ""


def strukturierte_angaben(roh: str, nur_termine: bool = False, titel: str = "") -> str:
    """Notanker für Seiten ohne lesbaren Text: Felder aus JSON-LD (Movie, Event, ScreeningEvent, NewsArticle, Article),
    nur wörtlich übernommene Werte, höchstens TEXT_MAX. Leer, wenn nichts Passendes da ist.
    `nur_termine`: nur Termine (Typ …Event mit startDate) und Filme (Movie) – sie ergänzen auch Seiten mit sichtbarem
    Text, weil Datum, Uhrzeit, Adresse, Regie und Besetzung oft nur in den strukturierten Angaben stehen (Eventfrog,
    Kinoketten, Fund 13.11.2026). Termine und Filme nur, wenn sie zur Seite gehören (_zur_seite)."""
    if nur_termine:  # angehängt an sichtbaren Text: nur Termin und Film, die zur Seite gehören
        objekte = list(_ld_objekte(roh))
        termine = [o for o in objekte if _ist_termin(_typen(o)) and o.get("startDate")]
        filme = [o for o in objekte if "Movie" in _typen(o)]
        kennungen = _seiten_kennungen(roh, titel)
        auswahl = _zur_seite(filme, kennungen) + _zur_seite(termine, kennungen)
    else:  # Notanker ohne sichtbaren Text: Film und Termin der Seite, wenn erkennbar – sonst alle, wie bisher
        objekte = [o for o in _ld_objekte(roh) if _typen(o) & LD_TYPEN]
        filme = [o for o in objekte if "Movie" in _typen(o)]
        termine = [o for o in objekte if _ist_termin(_typen(o)) and o.get("startDate")]
        rest = [o for o in objekte if o not in filme and o not in termine]
        kennungen = _seiten_kennungen(roh, titel)
        auswahl = (_zur_seite(filme, kennungen) or filme) + (_zur_seite(termine, kennungen) or termine) + rest
    zeilen = []
    for obj in auswahl:
        for feld in LD_FELDER:
            wert = obj
            for teil in feld.split("."):
                wert = (wert[0] if wert else None) if isinstance(wert, list) else wert
                wert = wert.get(teil) if isinstance(wert, dict) else None
            werte = [_ortszeit(w) if feld in ("startDate", "endDate") else w for w in _ld_werte(wert) if w]
            if werte:
                zeilen.append(f"{feld}: {', '.join(werte)}")
        zeilen.append("")
    text = "\n".join(zeilen).strip()
    return _kuerzen(f"{LD_KOPF}\n\n{text}", TEXT_MAX) if text else ""


KURZ_KOPF = "Kurzangaben der Seite"
KURZ_ZEILEN_MAX = 40
KURZ_ROH_MAX = 1_500_000  # Zeichen HTML, die für Kurzangaben geparst werden
_LABEL_WERT_RE = re.compile(r"^((?!\d)[^:\n]{1,29}(?<!\d)):\s*(\S.{0,120})$|^([^:\n]{2,30}):\s+(\S.{0,120})$")  # nie „18“: „30 Uhr“
# Ohne Label nur, was eindeutig zu einem Termin gehört: Uhrzeit, Preis oder ein Datum mit Wochentag. Ein bloßes Datum
# ist meist das eines anderen Beitrags.
_ANGABE_RE = re.compile(r"(?<!\d)\d{1,2}(?:[:.]\d{2})?\s*(?:uhr|h)\b|\d:\d{2}\s*[ap]\.?\s?m\b|(?:€|\beuro?\b|\bchf\b|\bfr\.)\s*\d|\d\s*(?:€|euro?\b|chf\b|franken\b)|"
                        r"\b(?:montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonnabend|sonntag|mo|di|mi|do|fr|sa|so)"
                        r"\.?,?\s+(?:den\s+)?\d{1,2}\.", re.I)
_RAUSCHEN = ("script", "style", "noscript", "template", "svg", "nav", "header", "footer", "aside", "form", "button")


TIEFE_MAX = 1500  # tiefer verschachtelt ist keine echte Seite; der Parser bräuchte dafür Minuten (quadratisch)
_TAG_TIEFE_RE = re.compile(r"<(/?)(?!(?:br|img|hr|input|meta|link|source|wbr|area|base|col|embed|param|track)\b)[a-z]", re.I)


def _tiefe(roh: str) -> int:
    tiefe = hoechste = 0
    for m in _TAG_TIEFE_RE.finditer(roh):
        tiefe = max(0, tiefe - 1) if m.group(1) else tiefe + 1
        hoechste = max(hoechste, tiefe)
    return hoechste


def kurzangaben(roh: str) -> list[str]:
    """Kurze Felder, die extract_paragraphs verwirft (Kinoseiten megaplex.at, kinopolis.de: Filmstart, Regie, Besetzung
    unter 60 Zeichen; Datumsangaben außerhalb von <p>): Definitionslisten (dt/dd), Tabellenzeilen (th/td oder zwei td)
    und „Label: Wert“-Zeilen aus Listen und kurzen Elementen – wörtlich, je Zeile „Label: Wert“, ohne Navigation,
    Kopf, Fuß und Formulare."""
    from bs4 import BeautifulSoup

    if _tiefe(roh[:KURZ_ROH_MAX]) > TIEFE_MAX:
        return []
    soup = BeautifulSoup(roh[:KURZ_ROH_MAX], "html.parser")
    for tag in soup.find_all(_RAUSCHEN):
        tag.decompose()

    def wort(el) -> str:
        return sources.clean_text(el.get_text(" ", strip=True))

    zeilen: list[str] = []
    for dl in soup.find_all("dl"):
        label = ""
        for el in dl.find_all(["dt", "dd"]):
            if el.name == "dt":
                label = wort(el)
            elif label and wort(el):
                zeilen.append(f"{label}: {wort(el)}")
    for tr in soup.find_all("tr"):
        zellen = [wort(z) for z in tr.find_all(["th", "td"], recursive=False)]
        if len(zellen) == 2 and all(zellen) and len(zellen[0]) <= 40:
            zeilen.append(f"{zellen[0]}: {zellen[1]}")
    for el in soup.find_all(["li", "span", "p", "div", "td", "dd"]):
        if el.find(["li", "p", "div", "table", "dl", "ul", "ol"]):
            continue  # nur innerste Elemente
        text = wort(el)
        m = _LABEL_WERT_RE.match(text)
        if m:
            zeilen.append(f"{(m.group(1) or m.group(3)).strip()}: {(m.group(2) or m.group(4)).strip()}")
        elif len(text) <= 120 and _ANGABE_RE.search(text):
            zeilen.append(text)
    out = [z for z in dict.fromkeys(zeilen) if len(z) <= 160]
    return out[:KURZ_ZEILEN_MAX]


def seite_lesen(seite: net.Fetched, adresse: str = "", frist: float | None = None) -> tuple[str, str, str, str]:
    """(Text, Titel, Art, Hinweis) der abgerufenen Seite. Der Titel kommt nur aus og:title oder <title>, sonst bleibt er leer.
    PDF: Text ab der Seite aus dem Anker „#page=N“ der Adresse (sonst Seite 1), Titel aus den Metadaten.
    Art „volltext“; „daten“, wenn der Text nur aus strukturierten Angaben (JSON-LD) stammt – kein sichtbarer
    Seitentext: Aussagen bleiben belegbar, die Längenregel macht daraus aber keinen langen Beitrag."""
    if ist_pdf(seite):
        text, titel, hinweis = pdf_lesen(seite.content, max(1, anker_seite(adresse or seite.url)), frist=frist)
        return text, titel, "volltext", hinweis
    roh = seite.text
    titel = ""
    kandidaten = _og_titel(roh)
    block = next(sources.bloecke(roh, _TITLE_START_RE), None)
    if block:
        kandidaten.append(roh[block[1]:block[2]])
    for wert in kandidaten:
        if wert.strip():
            titel = sources.clean_text(unescape(wert))[:300]
            break
    text, art = seitentext(sources.ohne_verstecktes(roh), titel, TEXT_MAX)
    return text, titel, art, ""


def nur_eckdaten(text: str) -> bool:
    """Seite ohne Artikel: nur Kurzangaben oder strukturierte Angaben. Zählt nie als Volltext."""
    return (text or "").startswith((KURZ_KOPF, LD_KOPF))


_ARTIKEL_TYP_RE = re.compile(r"(?:Article|BlogPosting|Report)$")
_BLOCK_TAGS = {"p", "div", "section", "article", "main", "li", "ul", "ol", "dl", "dt", "dd", "td", "th", "tr", "table", "blockquote",
               "h1", "h2", "h3", "h4", "h5", "h6", "br", "hr", "figure", "figcaption", "pre", "address", "details", "summary"}
# Hinweise der Seite an den Leser, kein Inhalt: Cookies, Anmeldung, JavaScript
_SEITENHINWEIS_RE = re.compile(r"\bcookies?\b|javascript|datenschutz|privacy policy|newsletter|einwilligung|\bconsent\b|"
                               r"werbung|abonn|anmelden|registrier|alle rechte vorbehalten|all rights reserved|©", re.I)


def _ld_artikel(roh: str) -> str:
    """Text aus `articleBody` der strukturierten Angaben; leer, wenn die Seite ihn als nicht frei zugänglich ausweist
    (Bezahlschranke: Auch wenn der Text im Quelltext steht, wird er nicht gelesen)."""
    texte = []
    for obj in _ld_objekte(roh):
        if str(obj.get("isAccessibleForFree", "")).strip().lower() in ("false", "no") or "false" in str(
                obj.get("isAccessibleForFree", "")).lower():
            return ""
        if any(_ARTIKEL_TYP_RE.search(t) for t in _typen(obj)) and isinstance(obj.get("articleBody"), str):
            texte.append(unescape(obj["articleBody"]))
    roh_text = max(texte, key=len, default="")
    return "\n".join(z for z in (sources.clean_text(t) for t in re.split(r"\n+|</p>|<br\s*/?>", roh_text)) if z)


def _blocktext(roh: str) -> str:
    """Fließtext einer Seite, die ihre Absätze nicht in <p> schreibt (<div>, <br>, <span>, <li>): Textstücke ab 60
    Zeichen zwischen Blockgrenzen aus dem größten <article>, sonst <main>, sonst der Seite – ohne Navigation, Linklisten
    und Hinweise zu Cookies oder Anmeldung."""
    from bs4 import BeautifulSoup, NavigableString, Tag
    from bs4.element import PreformattedString

    if _tiefe(roh[:KURZ_ROH_MAX]) > TIEFE_MAX:
        return ""
    soup = BeautifulSoup(roh[:KURZ_ROH_MAX], "html.parser")
    for tag in soup.find_all([t for t in _RAUSCHEN if t not in ("form", "header")]):
        tag.decompose()

    def stuecke(behaelter: Tag) -> list[str]:
        out: list[str] = []
        teile: list[str] = []
        im_link = 0

        def schluss() -> None:
            nonlocal im_link
            text = sources.clean_text(" ".join(teile).replace("<", "&lt;"))
            if 60 <= len(text) <= 5000 and im_link < len(text) / 2 and re.search(r"[.!?…:“\"»]", text) and not (
                    len(text) < 400 and _SEITENHINWEIS_RE.search(text)):
                out.append(text)
            teile.clear()
            im_link = 0

        stapel = [(iter(list(behaelter.contents)), False, False)]  # (Kinder, Block, im Link) – ohne Rekursion
        while stapel:
            kinder, block, link = stapel[-1]
            knoten = next(kinder, None)
            if knoten is None:
                stapel.pop()
                if block:
                    schluss()
            elif isinstance(knoten, Tag):
                neu = knoten.name in _BLOCK_TAGS
                if neu:
                    schluss()
                stapel.append((iter(list(knoten.contents)), neu, link or knoten.name == "a"))
            elif isinstance(knoten, NavigableString) and not isinstance(knoten, PreformattedString) and knoten.strip():
                teile.append(str(knoten))
                im_link += len(knoten.strip()) if link else 0
        schluss()
        return list(dict.fromkeys(out))

    artikel = [stuecke(a) for a in soup.find_all("article")[:30]]
    for auswahl in (max(artikel, key=lambda x: sum(map(len, x)), default=[]),
                    *(stuecke(m) for m in soup.select("main, [role=main], [itemprop=articleBody]")[:3])):
        if sum(map(len, auswahl)) >= VOLLTEXT_MIN:
            return "\n".join(auswahl)
    for tag in soup.find_all("header"):
        tag.decompose()
    ganze = stuecke(soup)
    return "\n".join(ganze) if len(ganze) >= 2 else ""


def artikeltext(roh: str, grenze: int) -> str:
    """Artikeltext, wenn die Seite keine lesbaren <p>-Absätze hat; leer, wenn es wirklich keinen gibt."""
    for quelle in (_ld_artikel, _blocktext):
        text = quelle(roh)
        if len(text) >= VOLLTEXT_MIN:
            return text[:grenze]
    return ""


def seitentext(roh: str, titel: str, grenze: int) -> tuple[str, str]:
    """(Text, Art) einer HTML-Seite: Absätze und dahinter die Kurzangaben (Beginn, Ort, Eintritt), die in keinem Absatz
    stehen. Gemeinsam für Nachtrag und Radar (sources.fetch_article_text)."""
    text = sources.extract_paragraphs(roh, grenze)
    if len(text or "") < VOLLTEXT_MIN:  # Absätze stehen in <div>, <br> oder nur in den strukturierten Angaben
        text = artikeltext(roh, grenze) or text
    kurz = [z for z in kurzangaben(roh) if z not in (text or "")]
    kurz_block = f"{KURZ_KOPF}\n\n" + "\n".join(kurz) if kurz else ""
    if len(text or "") < VOLLTEXT_MIN:  # ohne JavaScript kein Text: Kurzangaben und strukturierte Angaben als Notanker
        daten = strukturierte_angaben(roh, titel=titel)
        notanker = "\n\n".join(b for b in (kurz_block, daten) if b)
        if notanker:
            return _kuerzen(notanker, grenze), "daten"
    termin = strukturierte_angaben(roh, nur_termine=True, titel=titel)  # Datum, Ort, Regie stehen oft nur dort
    anhang = _kuerzen("\n\n".join(b for b in (kurz_block, termin) if b), grenze // 4)  # Block bleibt ganz
    if anhang and text:
        text = f"{text[:grenze - len(anhang) - 2].rstrip()}\n\n{anhang}"
    return text, "volltext"


class Zeitlimit(Exception):
    """Die Gesamtfrist des Aufrufs ist abgelaufen."""


def _fehlertext(exc: ValidationError) -> str:
    err = exc.errors()[0]
    feld = ".".join(str(x) for x in err.get("loc", ()))
    return f"{feld}: {err['msg']}".replace("Value error, ", "")


def _norm(titel: str) -> str:
    return " ".join(re.findall(r"\w+", (titel or "").lower()))


def _uid(url: str, pdf: bool = True) -> str:
    return f"nachtrag:{adresse_norm(url, pdf)}"


def _alle_adressen_belegt(store: Store, v: Vorschlag, ohne_anker: bool = False) -> int | None:
    """Harte Dublette: **alle** Adressen des Vorschlags sind schon Beleg derselben Story. Eine einzelne gemeinsame
    Adresse (etwa ein Jahresbericht) reicht nicht. Vom Scan verworfene Radar-Storys zählen nicht (ein vergangenes
    Ereignis ist dort oft als „vorbei“ verworfen worden); Nachtrag-Storys zählen in jedem Status.
    `ohne_anker`: Vergleich ohne Seitenanker (dieselbe Datei, andere Seite)."""
    gemeinsam: set[int] | None = None
    if ohne_anker:
        bedingung = f"({_OHNE_ANKER_SQL.format('d.url_norm')} = ? OR {_OHNE_ANKER_SQL.format('d.uid')} = ?)"
    else:
        bedingung = "(d.url_norm = ? OR d.uid = ?)"
    for q in v.quellen:
        schluessel = (adresse_norm(q.url, pdf=not ohne_anker), _uid(q.url, pdf=not ohne_anker))
        ids = {r[0] for r in store.db.execute(
            "SELECT DISTINCT s.id FROM source_documents d JOIN stories s ON s.id = d.story_id "
            f"WHERE {bedingung} AND NOT (s.herkunft = 'radar' AND s.status = 'verworfen')", schluessel)}
        gemeinsam = ids if gemeinsam is None else gemeinsam & ids
        if not gemeinsam:
            return None
    return min(gemeinsam) if gemeinsam else None


def _aehnlicher_titel(store: Store, v: Vorschlag) -> int | None:
    """Weiche Dublette: sehr ähnlicher Titel im selben Zeitraum – nicht bei verschiedenem Ort."""
    tag = date.fromisoformat(v.datum)
    von, bis = (tag - timedelta(days=ZEITRAUM_TAGE)).isoformat(), (tag + timedelta(days=ZEITRAUM_TAGE)).isoformat()
    titel, ort = _norm(v.arbeitstitel), _norm(v.ort)
    for row in store.db.execute(
            "SELECT id, titel, ort FROM stories WHERE (herkunft = 'nachtrag' AND ereignis_datum BETWEEN ? AND ?) "
            "OR (herkunft = 'radar' AND status != 'verworfen' AND substr(erstellt, 1, 10) BETWEEN ? AND ?) ORDER BY id",
            (von, bis, von, bis)):
        anderer_ort = _norm(row["ort"])
        if ort and anderer_ort and ort != anderer_ort:
            continue
        if SequenceMatcher(None, titel, _norm(row["titel"])).ratio() >= AEHNLICH:
            return row["id"]
    return None


def _dublette(store: Store, v: Vorschlag) -> dict | None:
    sid = _alle_adressen_belegt(store, v)
    if sid:
        return {"ergebnis": "vorhanden", "story_id": sid, "grund": f"schon vorhanden: Story {sid}"}
    if not v.erzwingen:
        sid = _alle_adressen_belegt(store, v, ohne_anker=True)
        if sid:
            return {"ergebnis": "vielleicht_vorhanden", "story_id": sid,
                    "grund": f"vielleicht schon vorhanden: Story {sid} (dieselbe Adresse, andere Seite)"}
        sid = _aehnlicher_titel(store, v)
        if sid:
            return {"ergebnis": "vielleicht_vorhanden", "story_id": sid,
                    "grund": f"vielleicht schon vorhanden: Story {sid}"}
    return None


def _pruefen(raw, heute: date) -> Vorschlag:
    if not isinstance(raw, dict):
        raise VorschlagAbgelehnt("Vorschlag muss ein Objekt sein")
    try:
        v = Vorschlag.model_validate(raw)
    except ValidationError as exc:
        raise VorschlagAbgelehnt(_fehlertext(exc)) from None
    tag = date.fromisoformat(v.datum)
    if tag > heute:
        raise VorschlagAbgelehnt(f"datum: {v.datum} liegt in der Zukunft")
    if tag < FRUEHESTES:
        raise VorschlagAbgelehnt(f"datum: {v.datum} liegt vor {FRUEHESTES.isoformat()}")
    for q in v.quellen:  # vor jedem Abruf: interne Adressen lehnen den ganzen Vorschlag ab
        try:
            net.check_url(q.url)
        except net.UnsafeURL as exc:
            grund = "interne Adresse" if "Interne Adresse" in str(exc) else "Adresse gesperrt"
            raise VorschlagAbgelehnt(f"{grund}: {q.url[:80]} ({exc})") from None
    return v


ERGAENZBAR = ("recherche_erforderlich",)  # nicht „neu“: ein gleichzeitiger Import könnte die Quelle am Gate vorbei führen
SCHON_BELEG = "schon Beleg dieser Story"
NICHT_ERGAENZBAR = "Story nicht ergänzbar"  # nach außen einheitlich; der genaue Grund steht im Ereignis
JOB_LAEUFT = "an der Story läuft gerade ein Job"


def _nach_aussen(store: Store, sid: int, grund: str, von: str, story: dict | None = None,
                 inzwischen: bool = False) -> str:
    """Genauen Grund ins Ereignis schreiben, nach außen: Job läuft · Story inzwischen <status> · nicht ergänzbar."""
    store.event("nachtrag_ergaenzen_abgelehnt", story=sid, grund=grund, von=von[:60])
    if grund == JOB_LAEUFT:
        return grund
    if inzwischen and story is not None and grund.startswith("Story ist "):
        return f"Story inzwischen {story['status']}"
    return NICHT_ERGAENZBAR


def _ziel_grund(store: Store, sid: int) -> tuple[dict | None, str]:
    """(Story, Grund) – Grund leer, wenn die Story ergänzt werden darf: Status ERGAENZBAR, kein Entwurf, kein Job läuft
    (wie agent_v2._OFFEN_SQL). Seit 13.11.2026 jede Story, egal ob Herkunft „nachtrag“ oder „radar“ (Scan); nur
    Kino-Datensätze nicht."""
    row = store.db.execute("SELECT * FROM stories WHERE id = ?", (sid,)).fetchone()
    if row is None:
        return None, "Story nicht gefunden"
    story = dict(row)
    if story["typ"] == "kino":
        return story, "Kino-Datensatz"
    if story["status"] not in ERGAENZBAR:
        return story, f"Story ist {story['status']}"
    if store.db.execute("SELECT 1 FROM drafts WHERE story_id = ?", (sid,)).fetchone():
        return story, "Story hat schon einen Entwurf"
    if store.db.execute("SELECT 1 FROM workflow_jobs WHERE story_id = ? AND status = 'laeuft'", (sid,)).fetchone():
        return story, JOB_LAEUFT
    # jeder wartende Job außer einer Recherche (die liest die neuen Quellen ohnehin): Nachrecherche, Prüfung,
    # Endprüfung, Text … – sonst liefe ein Schritt mit einem Belegstand, den niemand geprüft hat
    if store.db.execute("SELECT 1 FROM workflow_jobs WHERE story_id = ? AND status IN ('offen', 'wartet_budget') "
                        "AND schritt != 'recherche'", (sid,)).fetchone():
        return story, JOB_LAEUFT
    return story, ""


MAX_DOKUMENTE = 10  # je Nachtrag-Story, auch über mehrere Ergänzungen
GRUND_SEITEN = "höchstens zwei Seiten je Datei"
GRUND_MAX = f"höchstens {MAX_DOKUMENTE} Dokumente je Story"


def _ohne_anker(wert: str) -> str:
    return (wert or "").split("#page=", 1)[0]


def _bestand(store: Store, sid: int) -> tuple[set[str], dict[str, int], int]:
    """(Adressen – url_norm und uid –, Dokumente je Datei ohne Seitenanker, Anzahl Dokumente) der Story."""
    zeilen = list(store.db.execute("SELECT url_norm, uid FROM source_documents WHERE story_id = ?", (sid,)))
    je_datei: dict[str, int] = {}
    for url_norm, uid in zeilen:
        for datei in {_ohne_anker(url_norm), _ohne_anker((uid or "").removeprefix("nachtrag:"))} - {""}:
            je_datei[datei] = je_datei.get(datei, 0) + 1
    return {w for z in zeilen for w in z if w}, je_datei, len(zeilen)


def _schon_beleg(belege: set[str], url: str, pdf: bool = True) -> bool:
    """Wie die Dublettenprüfung (_alle_adressen_belegt, mit Anker-Regel), nur für die genannte Story."""
    return adresse_norm(url, pdf) in belege or _uid(url, pdf) in belege


def _dokument(db, sid: int, doc_key: str, eintrag: tuple, ts: str) -> None:
    q, text, seitentitel, gelesen, pdf, art = eintrag
    # verlinkt wird die gelesene Adresse; die Ursprungsadresse bleibt als uid für die Dublettenprüfung
    db.execute(
        "INSERT INTO source_documents (story_id, doc_key, url, url_norm, uid, publisher, quelle, "
        "published_at, retrieved_at, language, rights, primaer, art, titel, text, text_sha256, auszug) "
        "VALUES (?,?,?,?,?,?, 'Nachtrag', ?,?,?, 'zitat', 1, ?, ?,?,?,?)",
        (sid, doc_key, gelesen, adresse_norm(gelesen, pdf), _uid(q.url, pdf),
         herausgeber(q.herausgeber, gelesen), _datum_streng(q.datum), ts, (q.sprache or "de")[:8],
         art, seitentitel, text, hashlib.sha256(text.encode("utf-8")).hexdigest(), text[:500]))


UMGELEITET = "umgeleitet, nicht ersetzt"


def _ziel_dokument(db, sid: int, url: str, pdf: bool = True):
    """Das Dokument der Story zu genau dieser Adresse (url_norm oder uid der Ursprungsadresse) – nie über die Adresse,
    auf die eine Umleitung zeigt."""
    return db.execute("SELECT id, url_norm, text_sha256, doc_key, titel, text, url FROM source_documents "
                      "WHERE story_id = ? AND (url_norm = ? OR uid = ?) ORDER BY id LIMIT 1",
                      (sid, adresse_norm(url, pdf), _uid(url, pdf))).fetchone()


def _gleiche_adresse(zeile, url: str, gelesen: str, pdf: bool) -> bool:
    """Ist die gelesene Seite noch die des Dokuments? Leitet die Adresse auf die Startseite oder eine andere Quelle
    um, nicht – sonst bekäme das Dokument einen fremden Text und der Beleg ginge verloren (Prüfung von a6b13cf)."""
    return zeile is not None and adresse_norm(gelesen, pdf) in {zeile[1], adresse_norm(url, pdf)}


def _aktualisieren(db, sid: int, eintrag: tuple, ts: str) -> int:
    """Text und Titel (immer zusammen, auch durch einen leeren Titel) eines Dokuments, das schon Beleg der Story ist,
    durch den neu abgerufenen ersetzen (doc_key bleibt). 1, wenn sich etwas geändert hat, sonst 0. Der alte Stand
    bleibt als Fassung „quelle_vorher“; die Claims der Story löscht _ergaenzen in derselben Transaktion."""
    q, text, seitentitel, gelesen, pdf, art = eintrag
    zeile = _ziel_dokument(db, sid, q.url, pdf)
    if not _gleiche_adresse(zeile, q.url, gelesen, pdf):
        return 0
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if zeile[2] == sha and (zeile[4] or "") == seitentitel:
        return 0
    alt = {"doc_key": zeile[3], "url": zeile[6], "titel": zeile[4] or "", "text": zeile[5] or ""}
    db.execute("INSERT INTO article_versions (story_id, draft_id, rolle, von, hash, inhalt, erstellt) "
               "VALUES (?, NULL, 'quelle_vorher', 'neu_abrufen', ?, ?, ?)",
               (sid, zeile[2] or "", json.dumps(alt, ensure_ascii=False), ts))
    db.execute("UPDATE source_documents SET text = ?, text_sha256 = ?, auszug = ?, art = ?, retrieved_at = ?, "
               "titel = ? WHERE id = ?", (text, sha, text[:500], art, ts, seitentitel, zeile[0]))
    return 1


def _hinweise_zusammen(alt_json: str | None, v: Vorschlag) -> dict:
    """Hinweise der Story mit denen des Vorschlags: leere Felder behalten den alten Wert, Kernfakten aus neu und alt
    ohne Doppel (neue zuerst, höchstens 12)."""
    try:
        alt = json.loads(alt_json or "{}")
    except ValueError:
        alt = {}
    alt = alt if isinstance(alt, dict) else {}
    alte_fakten = [k for k in alt.get("kernfakten") or [] if isinstance(k, str)]
    return {"bezug": v.bezug or str(alt.get("bezug") or ""),
            "kernfakten": list(dict.fromkeys([*v.kernfakten, *alte_fakten]))[:12],
            "bild_hinweis": v.bild_hinweis or str(alt.get("bild_hinweis") or "")}


def _ergaenzen(store: Store, v: Vorschlag, geholt: list, heute: date) -> dict:
    """Neue Quellen an die genannte Story hängen und sie wieder freigeben – in einer Schreibtransaktion mit erneuter
    Prüfung von Status, Job und Belegen (zwischen erster Prüfung und hier lagen die Abrufe)."""
    sid = v.story_id
    with store.lock:
        db = store.db
        if db.in_transaction:
            db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            story, grund = _ziel_grund(store, sid)
            if grund:
                db.rollback()
                return {"ergebnis": "abgelehnt", "story_id": sid, "grund": grund, "_story": story}
            belege, je_datei, anzahl = _bestand(store, sid)
            neu, grund, aktualisiert = [], "", 0
            ts = now_iso()
            for g in geholt:  # Grenzen wie vor den Abrufen, jetzt mit dem Bestand zum Zeitpunkt des Schreibens
                if _schon_beleg(belege, g[0].url, g[4]) or adresse_norm(g[3], g[4]) in belege:
                    if v.neu_abrufen:
                        aktualisiert += _aktualisieren(db, sid, g, ts)
                    continue
                dateien = {repo.normalize_url(g[0].url), repo.normalize_url(g[3])}
                if max(je_datei.get(d, 0) for d in dateien) >= ANKER_JE_DATEI:
                    grund = GRUND_SEITEN
                elif anzahl + len(neu) >= MAX_DOKUMENTE:
                    grund = GRUND_MAX
                else:
                    for d in dateien:
                        je_datei[d] = je_datei.get(d, 0) + 1
                    neu.append(g)
            if aktualisiert:  # die Claims bezogen sich auf den alten Text: der nächste Import zieht sie neu
                db.execute("DELETE FROM claims WHERE story_id = ?", (sid,))
            if not neu and not aktualisiert:
                db.rollback()
                if grund:
                    return {"ergebnis": "abgelehnt", "story_id": sid, "grund": grund}
                return {"ergebnis": "vorhanden", "story_id": sid, "grund": f"schon vorhanden: Story {sid}"}
            nummern = [int(r[0][1:]) for r in db.execute(
                "SELECT doc_key FROM source_documents WHERE story_id = ?", (sid,)) if re.fullmatch(r"Q[0-9]+", r[0])]
            start = max(nummern, default=0) + 1
            for n, eintrag in enumerate(neu, start):
                _dokument(db, sid, f"Q{n}", eintrag, ts)
            teile = []
            if neu:
                teile.append(f"Ergänzt am {heute.isoformat()}: {len(neu)} {'Quelle' if len(neu) == 1 else 'Quellen'}")
            if aktualisiert:
                teile.append(f"Neu abgerufen am {heute.isoformat()}: {aktualisiert} "
                             f"{'Quelle' if aktualisiert == 1 else 'Quellen'}")
            zusatz = " · ".join(teile)
            alt = (story.get("notiz") or "").strip()
            notiz = f"{alt[:900 - len(zusatz) - 3]} · {zusatz}" if alt else zusatz
            hinweise = _hinweise_zusammen(story.get("vorschlag"), v)
            # das Ereignisdatum der Story bleibt (ein Platzhalter-Datum im Vorschlag verschiebt den Beitrag nicht)
            db.execute("UPDATE stories SET status = 'neu', notiz = ?, vorschlag = ?, sensibel = MAX(sensibel, ?), "
                       "aktualisiert = ? WHERE id = ?",  # heikel stuft nur hoch, nie zurück
                       (notiz, json.dumps(hinweise, ensure_ascii=False), 1 if v.heikel else 0, ts, sid))
            db.commit()
        except BaseException:
            db.rollback()
            raise
    out = {"ergebnis": "ergaenzt", "story_id": sid, "quellen_geholt": len(neu)}
    if aktualisiert:
        out["aktualisiert"] = aktualisiert
    alt_datum = story.get("ereignis_datum") or ""
    return {**out, "hinweis": f"Datum der Story bleibt {alt_datum}"} if alt_datum and alt_datum != v.datum else out


def _anlegen(store: Store, v: Vorschlag, geholt: list) -> dict:
    """Dublettenprüfung wiederholen und Story mit Dokumenten anlegen – in einer Schreibtransaktion (BEGIN IMMEDIATE),
    damit zwei gleichzeitige Aufrufe nicht beide anlegen (zwischen erster Prüfung und hier lagen die Abrufe)."""
    hinweise = {"bezug": v.bezug, "kernfakten": v.kernfakten, "bild_hinweis": v.bild_hinweis}
    with store.lock:
        db = store.db
        if db.in_transaction:
            db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            dublette = _dublette(store, v)
            if dublette:
                db.rollback()
                return dublette
            ts = now_iso()
            sid = db.execute(
                "INSERT INTO stories (typ, status, titel, kategorie, ort, region, sensibel, schluessel, prioritaet, "
                "laenge, relevanz, begruendung, notiz, herkunft, ereignis_datum, vorschlag, erstellt, aktualisiert) "
                "VALUES ('news', 'neu', ?, ?, ?, '', ?, '', 0, 'normal', 7, 'Nachtrag für den Rückblick', ?, "
                "'nachtrag', ?, ?, ?, ?)",
                (v.arbeitstitel, v.rubrik, v.ort, 1 if v.heikel else 0, f"Nachtrag · Bezug: {v.bezug}"[:900], v.datum,
                 json.dumps(hinweise, ensure_ascii=False), ts, ts)).lastrowid
            for n, eintrag in enumerate(geholt, 1):
                _dokument(db, sid, f"Q{n}", eintrag, ts)
            db.commit()
        except BaseException:
            db.rollback()
            raise
    return {"ergebnis": "angelegt", "story_id": sid}


def _eins(store: Store, raw, nr: int, von: str, abruf: Callable, heute: date, uhr: Callable[[], float],
          ende: float | None, frist_abruf: float) -> dict:
    titel = raw.get("arbeitstitel", "") if isinstance(raw, dict) else ""
    out: dict = {"nr": nr, "arbeitstitel": str(titel)[:120]}
    try:
        v = _pruefen(raw, heute)
    except VorschlagAbgelehnt as exc:
        return {**out, "ergebnis": "abgelehnt", "grund": str(exc)[:300]}
    belege: set[str] = set()
    je_datei: dict[str, int] = {}  # je Datei (ohne Anker); beim Ergänzen mit den Seiten, die schon Beleg sind
    anzahl = 0
    if v.story_id:  # Nachtrag ergänzen: die Story ist genannt, keine Dublettenprüfung
        _, grund = _ziel_grund(store, v.story_id)
        if grund:
            return {**out, "ergebnis": "abgelehnt", "story_id": v.story_id,
                    "grund": _nach_aussen(store, v.story_id, grund, von)}
        belege, je_datei, anzahl = _bestand(store, v.story_id)
    else:
        dublette = _dublette(store, v)  # vor den Abrufen: nichts holen, was schon da ist
        if dublette:
            return {**out, **dublette}
    geholt, uebersprungen = [], []
    abgerufen: dict[str, net.Fetched | Exception] = {}  # je Datei (ohne Anker) nur ein Abruf je Vorschlag
    gesehen: set[str] = set()
    hinweise: list[dict] = []  # z. B. „gekürzt …“ je Quelle
    for q in v.quellen:
        erneut = bool(v.story_id and v.neu_abrufen and _schon_beleg(belege, q.url))
        if v.story_id and _schon_beleg(belege, q.url) and not erneut:  # nicht noch einmal holen
            uebersprungen.append({"url": q.url, "grund": SCHON_BELEG})
            continue
        if adresse_norm(q.url) in gesehen:  # vor dem Abruf und Lesen; nach Umleitungen prüft die Stelle unten
            uebersprungen.append({"url": q.url, "grund": "doppelt im Vorschlag"})
            continue
        gesehen.add(adresse_norm(q.url))
        datei = repo.normalize_url(q.url)
        if not erneut:  # ein erneuter Abruf ersetzt ein Dokument, er legt kein neues an
            je_datei[datei] = je_datei.get(datei, 0) + 1
        if not erneut and je_datei[datei] > ANKER_JE_DATEI:
            uebersprungen.append({"url": q.url, "grund": GRUND_SEITEN})
            continue
        if v.story_id and not erneut and anzahl + len(geholt) >= MAX_DOKUMENTE:
            uebersprungen.append({"url": q.url, "grund": GRUND_MAX})
            continue
        jetzt = uhr()
        if ende is not None and jetzt >= ende:
            raise Zeitlimit
        frist = jetzt + frist_abruf if ende is None else min(jetzt + frist_abruf, ende)
        if datei not in abgerufen:
            schalter.pruefen(store, "redaktion")  # unmittelbar vor dem Abruf
            try:
                abgerufen[datei] = abruf(q.url, frist=frist)
            except Exception as exc:  # noqa: BLE001 – unten wie jeder Abruffehler behandelt
                abgerufen[datei] = exc
        try:
            seite = abgerufen[datei]
            if isinstance(seite, Exception):
                raise seite
            # Lesen (PDF) mit eigener Frist ab jetzt (höchstens PDF_ZEIT_MAX), nur durch das Gesamtende begrenzt
            frist_lesen = None if ende is None else time.monotonic() + (ende - uhr())
            text, seitentitel, art, hinweis = seite_lesen(seite, q.url, frist=frist_lesen)
        except Unlesbar as exc:
            uebersprungen.append({"url": q.url, "grund": str(exc)[:80]})
            continue
        except Exception as exc:  # noqa: BLE001 – eine kaputte Seite stoppt den Vorschlag nicht
            uebersprungen.append({"url": q.url, "grund": f"nicht abrufbar ({type(exc).__name__})"[:80]})
            continue
        if len(text or "") < VOLLTEXT_MIN:
            uebersprungen.append({"url": q.url, "grund": "ohne lesbaren Text"})
            continue
        gelesen, pdf = seite.url or q.url, ist_pdf(seite)
        if pdf and anker_seite(q.url) > 1 and "#" not in gelesen:
            gelesen += f"#page={anker_seite(q.url)}"  # der Link führt auf die gelesene Seite
        if erneut and not _gleiche_adresse(_ziel_dokument(store.db, v.story_id, q.url, pdf), q.url, gelesen, pdf):
            uebersprungen.append({"url": q.url, "grund": UMGELEITET})
            continue
        if v.story_id and not erneut and adresse_norm(gelesen, pdf) in belege:  # nach einer Umleitung schon Beleg
            uebersprungen.append({"url": q.url, "grund": SCHON_BELEG})
            continue
        if any(adresse_norm(g[3], g[4]) == adresse_norm(gelesen, pdf) for g in geholt):
            uebersprungen.append({"url": q.url, "grund": "doppelt im Vorschlag"})
            continue
        geholt.append((q, text[:TEXT_MAX], seitentitel, gelesen, pdf, art))
        if hinweis:
            hinweise.append({"url": q.url, "hinweis": hinweis})
    if v.story_id and not geholt and all(u["grund"] in (SCHON_BELEG, "doppelt im Vorschlag") for u in uebersprungen):
        return {**out, "ergebnis": "vorhanden", "story_id": v.story_id, "grund": f"schon vorhanden: Story {v.story_id}",
                "quellen_uebersprungen": uebersprungen}
    if not geholt:
        grund = "keine neue Quelle anhängbar" if v.story_id else "keine Quelle abrufbar"
        return {**out, "ergebnis": "abgelehnt", "grund": grund, "quellen_uebersprungen": uebersprungen}
    if v.story_id:
        return _ergaenzt_melden(store, out, v, geholt, uebersprungen, hinweise, heute, von)
    ergebnis = _anlegen(store, v, geholt)
    if ergebnis["ergebnis"] != "angelegt":
        return {**out, **ergebnis}
    sid = ergebnis["story_id"]
    repo.aktion(store, wer=von[:60], aktion="nachtrag_angelegt", story_id=sid, kanal="redaktion", ausloeser="agent",
                notiz=f"{len(geholt)} Quellen geholt, {len(uebersprungen)} übersprungen")
    store.event("nachtrag", story=sid, quellen=len(geholt), uebersprungen=len(uebersprungen), von=von[:60])
    out = {**out, "ergebnis": "angelegt", "story_id": sid, "quellen_geholt": len(geholt),
           "quellen_uebersprungen": uebersprungen}
    return {**out, "quellen_hinweise": hinweise} if hinweise else out


def _recherche_einreihen(store: Store, sid: int) -> None:
    """Story vom Scan nach dem Ergänzen: wieder ein Recherche-Job (Worker mit Modell oder Agent-Export). Steht schon eine
    Recherche oder Nachrecherche an, liest sie die neuen Quellen ohnehin. Nachträge bekommen nie einen Job."""
    from .workflow import jobs

    if jobs.ist_nachtrag(store, sid) or any(j["schritt"] in ("recherche", "nachrecherche")
                                            for j in jobs.offen_fuer_story(store, sid)):
        return
    n = store.db.execute("SELECT COUNT(*) FROM workflow_jobs WHERE story_id = ? AND schritt = 'recherche'",
                         (sid,)).fetchone()[0]
    jobs.einreihen(store, sid, "recherche", prio=jobs.PRIO_NEWS, key=f"{sid}:recherche:ergaenzt{n + 1}",
                   payload={"hinweise": ["Neue Quelle: per Vorschlag ergänzt"]})


def _ergaenzt_melden(store: Store, out: dict, v: Vorschlag, geholt: list, uebersprungen: list, hinweise: list,
                     heute: date, von: str) -> dict:
    ergebnis = _ergaenzen(store, v, geholt, heute)
    if "_story" in ergebnis:  # Story-Prüfung in der Schreibtransaktion gescheitert
        story = ergebnis.pop("_story")
        ergebnis["grund"] = _nach_aussen(store, v.story_id, ergebnis["grund"], von, story, inzwischen=True)
    if ergebnis["ergebnis"] != "ergaenzt":
        return {**out, **ergebnis, "quellen_uebersprungen": uebersprungen}
    sid, n = ergebnis["story_id"], ergebnis["quellen_geholt"]
    _recherche_einreihen(store, sid)
    repo.aktion(store, wer=von[:60], aktion="nachtrag_ergaenzt", story_id=sid, kanal="redaktion", ausloeser="agent",
                notiz=f"{n} Quellen angehängt, {len(uebersprungen)} übersprungen")
    store.event("nachtrag_ergaenzt", story=sid, quellen=n, uebersprungen=len(uebersprungen), von=von[:60])
    out = {**out, **ergebnis, "quellen_uebersprungen": uebersprungen}
    return {**out, "quellen_hinweise": hinweise} if hinweise else out


ERGEBNISSE = ("angelegt", "ergaenzt", "vorhanden", "vielleicht_vorhanden", "abgelehnt", "nicht_bearbeitet")


def annehmen(store: Store, settings: Settings, raw, *, von: str = "agent", ctx: Kontext | None = None,
             abruf: Callable | None = None, max_vorschlaege: int = MAX_VORSCHLAEGE,
             frist_gesamt: float | None = None, frist_abruf: float = FRIST_ABRUF,
             uhr: Callable[[], float] = time.monotonic) -> dict:
    """Vorschläge annehmen. Hält der Schalter „redaktion“ schon vorher an, wirft schalter.Gestoppt (nichts getan);
    hält er mitten im Stapel an, enthält die Antwort die bisherigen Ergebnisse und „angehalten“."""
    schalter.pruefen(store, "redaktion")
    items = raw.get("vorschlaege") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        raise ValueError('Vorschläge: erwartet {"vorschlaege": [...]} oder eine Liste')
    if len(items) > max_vorschlaege:
        raise ValueError(f"höchstens {max_vorschlaege} Vorschläge je Aufruf")
    ctx = ctx or Kontext(settings=settings, store=store)
    abruf = abruf or (lambda url, frist=None: standard_abruf(url, frist=frist))  # zur Laufzeit (austauschbar)
    heute = ctx.uhr().date()
    ende = uhr() + frist_gesamt if frist_gesamt is not None else None
    ergebnisse: list[dict] = []
    angehalten = None
    for nr, raw_v in enumerate(items, 1):
        titel = str(raw_v.get("arbeitstitel", "") if isinstance(raw_v, dict) else "")[:120]
        if angehalten is None and (ende is None or uhr() < ende):
            try:
                ergebnisse.append(_eins(store, raw_v, nr, von, abruf, heute, uhr, ende, frist_abruf))
                continue
            except Zeitlimit:
                pass
            except schalter.Gestoppt as exc:
                angehalten = {"kanal": exc.sperre["kanal"], "seit": exc.sperre["seit"]}
        grund = "nicht bearbeitet: angehalten" if angehalten else "nicht bearbeitet: Zeitlimit"
        ergebnisse.append({"nr": nr, "arbeitstitel": titel, "ergebnis": "nicht_bearbeitet", "grund": grund})
    out = {"ergebnisse": ergebnisse, **{k: sum(1 for e in ergebnisse if e["ergebnis"] == k) for k in ERGEBNISSE}}
    if angehalten:
        out["angehalten"] = angehalten
    return out
