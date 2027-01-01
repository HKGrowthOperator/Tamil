"""Kino-Programme (CineStar, kinoheld, Cineplexx und Megaplex AT, Eventfrog CH) → tamilische Vorstellungen → ein Item je Film und Kinowoche.

Die APIs sind inoffiziell; jede Anbindung ist hinter `Show` gekapselt, damit Formatänderungen lokal bleiben.
Echte Antworten liegen als Fixtures in tests/fixtures/.
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
from zoneinfo import ZoneInfo

import requests

from .config import Settings, Source
from .sources import NewsItem, USER_AGENT
from .termine import kino_fakten_bereinigt, kino_name
from .wordpress import slugify

log = logging.getLogger(__name__)

TZ = ZoneInfo("Europe/Berlin")
TAMIL_RE = re.compile(r"\btamil\b", re.I)
_VERSION_RE = re.compile(
    r"[\(\[\-–]?\s*(tamil(?:isch)?\s*(?:om(?:e)?u|ov|original)?|om(?:e)?u|ov|omdu|sondervorstellung)\s*[\)\]]?", re.I
)


class Teilausfall(Exception):
    """Der Anbieter hat geliefert, aber nicht vollständig (ein Haus ohne Antwort, Trefferliste an der Obergrenze).
    Die Vorstellungen gelten, die Quelle zählt aber nicht als „gelaufen“: sie zieht keine Spielorte ab."""

    def __init__(self, shows: list, grund: str):
        super().__init__(grund)
        self.shows = shows


@dataclass
class Show:
    film: str
    kino: str
    stadt: str
    land: str
    start: datetime | None = None  # konkrete Vorstellung
    von: date | None = None  # Laufzeit (wenn keine Uhrzeiten bekannt)
    bis: date | None = None
    url: str = ""
    provider: str = ""
    offen: bool = False  # läuft seit `von`, Ende unbekannt: zählt auch für die laufende Kinowoche


def is_tamil(*texts: str) -> bool:
    return any(TAMIL_RE.search(t or "") for t in texts)


# Kino-HTML: „Tamil“ als Sprachangabe, nicht als Ortsname („Tamil Nadu“) oder beiläufige Nennung in einer Beschreibung
_TAMIL = r"tamil(?:isch(?:e[nr]?)?)?\b(?!\s*-?\s*nadu)(?![-‐])"
_FASSUNG = r"(?:om(?:e)?u|ov|omdu|original\w*|version|fassung|subs?|ut)"
_TAMIL_FASSUNG_RE = re.compile(
    rf"[\(\[]\s*{_TAMIL}(?:[\s,/]+{_FASSUNG})*\s*\\?[\)\]]"  # (Tamil), [Tamil], (Tamil OmeU), \[Tamil\]
    rf"|\b{_TAMIL}\s+{_FASSUNG}\b"  # Tamil version, Tamil OmU, tamil Original
    rf"|\b(?:ov|om(?:e)?u|original(?:fassung|version)?|sprache|language)\s*[:\-–]?\s*{_TAMIL}",  # OV Tamil, Sprache: Tamil
    re.I,
)
_NUR_TAMIL_RE = re.compile(rf"\W*{_TAMIL}\W*", re.I)
_SPRACHEN = {"tamil", "tamilisch", "telugu", "hindi", "malayalam", "kannada", "bengali", "bengalisch", "marathi",
             "punjabi", "gujarati", "urdu", "englisch", "english", "deutsch", "sinhala", "singhalesisch"}
_KLAMMER_RE = re.compile(r"[\(\[]\s*([a-zäöü]+)[^\)\]]*[\)\]]", re.I)


def _klammer_sprachen(text: str) -> set[str]:
    """Sprachen, die in Klammern stehen: „(OmeU) [Telugu]“ → {"telugu"} („OmeU“ ist keine Sprache)."""
    return {m.group(1).lower() for m in _KLAMMER_RE.finditer(text or "")} & _SPRACHEN


def ist_tamil_fassung(titel: str, sprache: str = "") -> bool:
    """Tamilische Vorstellung laut Titel oder Sprachangabe (Selektor `sprache`), nie über die Beschreibung."""
    sprache = (sprache or "").strip()
    if sprache and _NUR_TAMIL_RE.fullmatch(sprache):  # Sprachfeld enthält nur „Tamil“
        return True
    for text in (titel, sprache):
        if klammer := _klammer_sprachen(text):  # eine Sprachmarke in Klammern entscheidet allein
            if any(s.startswith("tamil") for s in klammer):
                return True
            continue
        if _TAMIL_FASSUNG_RE.search(text or ""):
            return True
    return False


# Zusätze der Kinoprogramme, die keinen eigenen Film bezeichnen: „SCENE , FSK folgt“, „… /engl. Untertitel“, „(3D)“
_ZUSATZ_RE = re.compile(
    r"\s*[,/\-–(\[]*\s*(?:fsk\s*(?:folgt|ab\s*\d+|\d+)|(?:mit\s+)?(?:engl(?:isch(?:en?)?)?\.?|dt\.?|deutsch(?:en?)?)\s*"
    r"(?:untertitel\w*|ut|subtitles?)|untertitelt|engl\.?\s*subs?|[23]d)\s*[)\]]?",
    re.I,
)


def clean_film_title(title: str) -> str:
    """„Jailer 2 (Tamil OmeU)“, „(tamil) Jailer 2“, „*Jailer 2“, „SCENE , FSK folgt“ → „Jailer 2“ bzw. „Scene“."""
    t = (title or "").split(" | ")[0]
    t = _VERSION_RE.sub(" ", t)
    t = _ZUSATZ_RE.sub(" ", t)
    t = re.sub(r"^\W+|\W+$", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    if t.isupper() and len(t) > 3:  # „SCENE“ → „Scene“ (Kinos schreiben Titel oft in Großbuchstaben)
        t = t.title()
    return t


def film_key(title: str) -> str:
    """Schlüssel eines Films (steckt in der uid der Kino-Beiträge): bewusst hart nach 60 Zeichen gekürzt, wie vor der
    Kürzung an Wortgrenzen in `slugify`, damit bestehende Schlüssel gleich bleiben und keine doppelten Entwürfe entstehen."""
    return slugify(clean_film_title(title).lower(), 10_000)[:60].rstrip("-") or "beitrag"


def kino_week(d: date) -> tuple[int, int]:
    """Kinowoche läuft Donnerstag bis Mittwoch → auf die ISO-Woche des Donnerstags abbilden."""
    return (d - timedelta(days=3)).isocalendar()[:2]


def _parse_cinestar_dt(value: str) -> datetime | None:
    # "2026-10-18 20:00 CEST"
    try:
        return datetime.strptime(value[:16], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
    except (TypeError, ValueError):
        return None


# ---- Anbieter ---------------------------------------------------------------

def fetch_cinestar(source: Source, settings: Settings, http=requests) -> list[Show]:
    base = source.url or "https://www.cinestar.de"
    headers = {"User-Agent": USER_AGENT}
    cinemas = http.get(f"{base}/api/cinema/", headers=headers, timeout=10).json()
    wanted = set(source.params.get("cinemas") or [])
    if wanted:
        cinemas = [c for c in cinemas if c["id"] in wanted]
    shows: list[Show] = []
    ausgefallen: list[str] = []

    def one(cinema: dict) -> list[Show]:
        try:
            data = http.get(f"{base}/api/cinema/{cinema['id']}/show/", headers=headers, timeout=6).json()
        except Exception as exc:  # noqa: BLE001 - ein Kino fällt aus, die anderen laufen weiter
            log.debug("CineStar %s: %s", cinema.get("name"), exc)
            ausgefallen.append(str(cinema.get("name") or cinema.get("id")))
            return []
        out = []
        for s in data:
            if not is_tamil(s.get("title"), s.get("subtitle"), " ".join(s.get("attributes") or [])):
                continue
            film = clean_film_title(s.get("title") or "")
            url = f"{base}{s['detailLink']}" if s.get("detailLink") else f"{base}/{cinema.get('slug', '')}"
            times = [_parse_cinestar_dt(st.get("datetime", "")) for st in s.get("showtimes") or []]
            times = [t for t in times if t]
            if times:
                out += [Show(film, cinema["name"], cinema["city"], "DE", start=t, url=url, provider="cinestar") for t in times]
            else:
                von, bis = _parse_cinestar_dt(s.get("startDate", "")), _parse_cinestar_dt(s.get("endDate", ""))
                out.append(Show(film, cinema["name"], cinema["city"], "DE", von=von.date() if von else None,
                                bis=bis.date() if bis else None, url=url, provider="cinestar"))
        return out

    with ThreadPoolExecutor(max_workers=6) as pool:
        for batch in pool.map(one, cinemas):
            shows += batch
    if ausgefallen:
        raise Teilausfall(shows, "ohne Antwort: " + ", ".join(sorted(ausgefallen)))
    return shows


KINOHELD_LIMIT = 100  # ob die Schnittstelle mehr liefert, ist ungeprüft; an der Grenze Teilausfall (im Takt dank last_try)
KINOHELD_QUERY = """{ search(query: "tamil", limit: %d) { __typename ... on Show { id name beginning
  cinema { id name city { name } } movie { id title } } } }""" % KINOHELD_LIMIT


def fetch_kinoheld(source: Source, settings: Settings, http=requests) -> list[Show]:
    url = source.url or "https://next-live.kinoheld.de/graphql"
    resp = http.post(url, json={"query": KINOHELD_QUERY}, headers={"User-Agent": USER_AGENT}, timeout=15)
    resp.raise_for_status()
    shows = []
    daten = resp.json()
    if daten.get("errors"):  # GraphQL meldet Fehler mit Status 200; eine leere Liste zöge alle Spielorte ab
        raise ValueError(f"kinoheld: {str(daten['errors'])[:200]}")
    treffer = (daten.get("data") or {}).get("search") or []
    for r in treffer:
        if r.get("__typename") != "Show" or not is_tamil(r.get("name")):
            continue
        try:
            start = datetime.fromisoformat(r["beginning"])
        except (KeyError, ValueError):
            continue
        cinema = r.get("cinema") or {}
        shows.append(Show(clean_film_title(r["name"]), cinema.get("name", "?"), (cinema.get("city") or {}).get("name", ""),
                          "DE", start=start, url="https://www.kinoheld.de/", provider="kinoheld"))
    if len(treffer) >= KINOHELD_LIMIT:  # Liste womöglich abgeschnitten → nichts abziehen
        raise Teilausfall(shows, f"{len(treffer)} Treffer = Obergrenze")
    return shows


def _cineplexx_city(c: dict) -> str:
    for key in ("city", "address2"):
        val = c.get(key) or ""
        if m := re.search(r"\d{4}\s+(.+)$", val):
            return m.group(1).strip()
        if val and not re.search(r"\d", val):
            return val.strip()
    return ""


def fetch_cineplexx(source: Source, settings: Settings, http=requests) -> list[Show]:
    from .quellencheck import robots_status

    base = source.url or "https://app.cineplexx.at"
    if http is requests and robots_status(f"{base}/api/v2/movies") == "verboten":
        raise ValueError("robots.txt verbietet das Programm – Quelle abschalten")
    headers = {"User-Agent": USER_AGENT}
    movies = http.get(f"{base}/api/v2/movies", headers=headers, timeout=15).json()
    cinemas = {c["id"]: c for c in http.get(f"{base}/api/v1/cinemas", headers=headers, timeout=15).json()}
    shows = []
    for m in movies:
        if (m.get("originLangCMS") or "").lower() != "tamil" and not is_tamil(m.get("title"), m.get("titleCalculated")):
            continue
        film = clean_film_title(m.get("titleCalculated") or m.get("title") or "")
        von = None
        if m.get("startDate"):
            try:
                von = date.fromisoformat(m["startDate"][:10])
            except ValueError:
                von = None
        url = f"https://www.cineplexx.at/film/{m['shortURL']}" if m.get("shortURL") else "https://www.cineplexx.at/"
        for cid in m.get("cinemaIds") or []:
            c = cinemas.get(cid, {})
            shows.append(Show(film, c.get("name", f"Cineplexx {cid}"), _cineplexx_city(c), "AT", von=von, url=url, provider="cineplexx",
                              offen=True))
    return shows


def _seite_des_jahres(source: Source, jahr: int) -> str:
    """Programmseite einer Reihe, deren Adresse die Jahreszahl trägt (`params.jahr_in_adresse`): die Seite des laufenden
    Jahres; gibt es sie noch nicht (404), die eingetragene. So muss im Januar niemand die Quelle umstellen."""
    from . import net
    from . import sources as quellen

    neu = re.sub(r"(?<!\d)20\d\d(?!\d)", str(jahr), source.url) if source.params.get("jahr_in_adresse") else source.url
    if neu != source.url:
        try:
            return quellen._get(neu).text
        except net.HTTPError as exc:
            if exc.status not in (404, 410):
                raise
    return quellen._get(source.url).text


def fetch_html_kino(source: Source, settings: Settings, http=None, now: datetime | None = None) -> list[Show]:
    """Kinoseite oder Filmreihe mit CSS-Selektoren (wie Quellentyp html): eine Vorstellung je Eintrag, nur Einträge,
    deren Titel oder Sprachangabe (Selektor `sprache`) eine tamilische Fassung nennt (`ist_tamil_fassung`).
    `params.kino`/`params.stadt` benennen das Haus, sonst der Ort-Selektor. Nennt die Seite nur den Tag, wird daraus
    eine Laufzeit ab diesem Tag (`von`), keine Vorstellung um 00:00."""
    from urllib.parse import urljoin

    from bs4 import BeautifulSoup

    from . import sources as quellen
    from .dates import parse_de_termin

    sel, now = source.selectors, now or datetime.now(TZ)
    soup = BeautifulSoup(_seite_des_jahres(source, now.year), "html.parser")
    shows = []
    knoten = soup.select(sel.get("item", "article"))
    behaelter = soup.select_one(sel["behaelter"]) if not knoten and sel.get("behaelter") else None
    if behaelter is not None and not behaelter.select_one("a[href]") and len(behaelter.get_text(" ", strip=True)) < 40:
        return []  # Behälter da und wirklich leer (kein Link, kaum Text): die Reihe hat gerade keine Vorstellungen
    if not knoten:  # Seite umgebaut: Fehler statt [] – sonst fielen alle Spielorte der Quelle still weg
        raise ValueError(f"Selektor {sel.get('item', 'article')!r} findet keinen Eintrag auf {source.url}")
    for node in knoten:
        film = quellen._select_text(node, sel.get("title", "h2"))
        if not film or not ist_tamil_fassung(film, quellen._select_text(node, sel.get("sprache", ""))):
            continue
        link = quellen._select_text(node, sel.get("link", "a::attr(href)"))
        datum = quellen._select_text(node, sel.get("date", ""))
        ort = quellen._select_text(node, sel.get("ort", ""))
        termin, hat_zeit = parse_de_termin(datum, now)
        shows.append(Show(clean_film_title(film), source.params.get("kino") or ort or source.name,
                          source.params.get("stadt") or ort, source.country or "DE",
                          start=termin if hat_zeit else None,  # ohne Uhrzeit: Laufzeit „ab Datum“, nie 00:00
                          von=termin.date() if termin and not hat_zeit else None,
                          url=urljoin(source.url, link) if link else source.url, provider="html"))
    return shows


# ---- Eventfrog: in der Schweiz vermieten Kinos den Saal, die Vorstellung steht als Event im Ticketportal --------

_TAMIL_WORT_RE = re.compile(rf"(?<!\w){_TAMIL}", re.I)
_KINO_WORT_RE = re.compile(r"\b(?:kinos?|kinosaal|cin[eé]mas?|cinem\w+|path[eé]|filmtheater|lichtspiele?)\b", re.I)
_KEIN_FILM_RE = re.compile(r"comedy|kabarett|konzert|concert|live\b|party|festival|vizha|pongal|deepavali|diwali|tanz|dance|"
                           r"lesung|workshop|gottesdienst|gala\b", re.I)
# Alles ab hier gehört nicht mehr zum Filmtitel: „ - “, Klammer, Schrägstrich, Sprache, Kino, „2nd Week“
_TITEL_ENDE_RE = re.compile(r"\s+[-–—|:]+\s*|\s*[(\[/|]|(?<!\w)(?:tamil\w*|kino\w*|cin[eé]ma\w*|path[eé]|ome?u|"
                            r"\d(?:st|nd|rd|th)\s+week|\d+\.\s*woche)\b", re.I)
_TITEL_ANFANG_RE = re.compile(rf"^\W*(?:{_TAMIL}\W*)?(?:(?:film|movie|kino|cinema)\b\W*)?", re.I)
_ORT_LAND_RE = re.compile(r"\s*\((CH|DE|AT|LI)\)\s*$")


def film_aus_titel(titel: str) -> str:
    """„IRANDU VAANAM Tamil/e“, „JAILER 2  - (Tamil - Kino Claudia - Kloten)“ → „Irandu Vaanam“, „Jailer 2“. Die Titel
    tippen die Veranstalter selbst. Leer, wenn kein Filmtitel übrig bleibt."""
    rest = (titel or "")[_TITEL_ANFANG_RE.match(titel or "").end():]
    m = _TITEL_ENDE_RE.search(rest)
    film = clean_film_title(rest[:m.start()] if m else rest)
    return film if len(re.findall(r"[^\W\d_]", film)) >= 2 else ""


def ticketportal_vorstellung(titel: str, link: str, ort: str) -> tuple[str, str, str] | None:
    """(Film, Kino, Stadt), wenn der Eintrag des Ticketportals eine tamilische Filmvorstellung ist, sonst None: Dann
    bleibt er ein Termin. Im Zweifel None – ein Konzert im Kinosaal ist kein Film."""
    if not _TAMIL_WORT_RE.search(titel) or _KEIN_FILM_RE.search(titel):
        return None
    if not re.search(r"/(?:kino|cinema)/", link) and not _KINO_WORT_RE.search(f"{titel} {ort}"):
        return None
    if any(s in _SPRACHEN and not s.startswith(("tamil", "engl", "deutsch")) for s in re.findall(r"[a-zäöü]+", titel.lower())):
        return None  # „(Telugu, Tamil)“: welche Fassung läuft, ist offen
    film = film_aus_titel(titel)
    haus, _, stadt = _ORT_LAND_RE.sub("", ort or "").rpartition(",")
    return (film, haus.strip() or stadt.strip(), stadt.strip()) if film and stadt.strip() else None


def _zeitraum(monat: str, tag: str, now: datetime) -> tuple[date | None, date | None]:
    """Eventgruppe ohne Uhrzeiten: „Okt - Okt“ und „16 - 19“ → erster und letzter Tag."""
    from .dates import parse_de_termin

    monate, tage = re.findall(r"[^\W\d_]+", monat or ""), re.findall(r"\d{1,2}", tag or "")
    if not monate or not tage:
        return None, None
    von, bis = (parse_de_termin(f"{t}. {m}", now)[0] for t, m in ((tage[0], monate[0]), (tage[-1], monate[-1])))
    if not von or not bis:
        return None, None
    if bis < von:  # Zeitraum läuft schon: der Anfang wurde ins nächste Jahr gelegt
        von = now
    return von.date(), bis.date()


def fetch_eventfrog(source: Source, settings: Settings, http=None, now: datetime | None = None) -> list[Show]:
    """Filmvorstellungen aus der Trefferliste von Eventfrog. Die übrigen Treffer nimmt die Terminquelle
    (`params.ohne_kino`), so steht nichts doppelt im Radar."""
    from urllib.parse import urljoin

    from bs4 import BeautifulSoup

    from . import sources as quellen
    from .dates import parse_de_termin

    sel, now = source.selectors, now or datetime.now(TZ)
    soup = BeautifulSoup(quellen._get(source.url).text, "html.parser")
    knoten, shows = soup.select(sel["item"]), []
    if not knoten:  # Seite umgebaut: Fehler statt [], sonst fielen alle Spielorte der Quelle still weg
        raise ValueError(f"Selektor {sel['item']!r} findet keinen Eintrag auf {source.url}")
    for node in knoten:
        link = node.get("href") or ""
        v = ticketportal_vorstellung(quellen._select_text(node, sel["title"]), link, quellen._select_text(node, sel["ort"]))
        if not v:
            continue
        termin, hat_zeit = parse_de_termin(quellen._select_text(node, sel["date"]), now)
        von = bis = None
        if not (termin and hat_zeit):
            von, bis = _zeitraum(quellen._select_text(node, sel["monat"]), quellen._select_text(node, sel["tag"]), now)
            if not von:
                continue
        shows.append(Show(v[0], v[1], v[2], source.country or "CH", start=termin if hat_zeit else None, von=von, bis=bis,
                          url=urljoin(source.url, link), provider="eventfrog"))
    return shows


# ---- Hollywood Megaplex (Österreich): Sprache im Titel („Irandu Vaanam (Tamil)“), keine Uhrzeiten auf der Seite --

_AB_DATUM_RE = re.compile(r"\bab\b[^\d]{0,12}(\d{1,2}\.\d{1,2}\.\d{4})")
_DATUM_RE = re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{4}\b")


def _tamil_links(knoten, haus: str) -> dict[str, tuple[str, object]]:
    """Filmlinks eines Hauses mit „(Tamil)“ im Text: Adresse → (Titel, Element)."""
    out = {}
    for a in knoten:
        href = str(a.get("href") or "").split("?")[0]
        titel = a.get_text(" ", strip=True)
        m = re.search(r"^.*?\(\s*tamil[^)]*\)", titel, re.I)
        if f"/film/{haus}/" in href and m:
            out.setdefault(href, (m.group(0), a))
    return out


def _megaplex_vorschau(soup, haus: str) -> list[tuple[str, str, date]]:
    """Vorschauseite: (Titel, Adresse, Starttag) aus „ab Fr, 08.01.2027“ im kleinsten Kasten um den Film."""
    out = []
    for href, (titel, a) in _tamil_links(soup.select("a[href]"), haus).items():
        kasten = a
        while kasten is not None and not _AB_DATUM_RE.search(kasten.get_text(" ", strip=True)):
            kasten = kasten.parent
            if kasten is not None and len({str(x.get("href")).split("?")[0] for x in kasten.select(f"a[href*='/film/{haus}/']")}) > 1:
                kasten = None  # der nächste Kasten umfasst schon andere Filme: Datum nicht zuzuordnen
        if kasten is not None:
            tag = _AB_DATUM_RE.search(kasten.get_text(" ", strip=True)).group(1)
            out.append((titel, href, datetime.strptime(tag, "%d.%m.%Y").date()))
    return out


def _megaplex_tag(soup, haus: str, tag: date) -> dict[str, str]:
    """Programmseite eines Tages: Adresse → Titel. Nur Filme unter der Überschrift „Kinoprogramm … TT.MM.JJJJ“; die
    „Highlights“ darüber stehen auf jeder Tagesseite, auch wenn der Film an dem Tag nicht läuft."""
    kopf = None
    for el in soup.body.find_all(True) if soup.body else []:
        text = el.get_text(" ", strip=True)
        if len(text) < 120 and "kinoprogramm" in text.lower() and _DATUM_RE.search(text):
            kopf = el
            break
    if kopf is None:
        raise ValueError("Überschrift mit Datum fehlt auf der Programmseite")
    if datetime.strptime(_DATUM_RE.search(kopf.get_text(" ", strip=True)).group(0), "%d.%m.%Y").date() != tag:
        return {}  # anderer Tag ausgeliefert (kein Programm für diesen Tag)
    return {href: titel for href, (titel, _) in _tamil_links(kopf.find_all_next("a", href=True), haus).items()}


def fetch_megaplex(source: Source, settings: Settings, http=None, now: datetime | None = None) -> list[Show]:
    """Je Haus (`params.haeuser`: Kürzel → [Name, Stadt]) die Vorschau („ab …“) und für `params.programm` die nächsten
    sieben Tagesseiten. Uhrzeiten lädt die Seite nach, deshalb nur Tage."""
    from urllib.parse import urljoin

    from bs4 import BeautifulSoup

    from . import sources as quellen

    heute = (now or datetime.now(TZ)).astimezone(TZ).date()
    pause, shows, fehler = float(source.params.get("pause", 0.5)), [], []
    # fetch_all verwirft eine Quelle, die zu lange läuft: vorher aufhören und das Gefundene melden
    frist = time.monotonic() + max(5.0, settings.fetch_seconds - 15)

    def seite(pfad: str):
        if time.monotonic() > frist:
            raise TimeoutError("Zeit für diesen Lauf aufgebraucht")
        time.sleep(pause)
        return BeautifulSoup(quellen._get(urljoin(source.url, pfad)).text, "html.parser")

    for haus, (name, stadt) in source.params["haeuser"].items():
        def show(titel: str, href: str, von: date, bis: date | None) -> Show:
            return Show(clean_film_title(titel), name, stadt, "AT", von=von, bis=bis, url=urljoin(source.url, href),
                        provider="megaplex", offen=bis is None)
        try:
            shows += [show(titel, href, ab, None) for titel, href, ab in _megaplex_vorschau(seite(f"/filmvorschau/{haus}"), haus)
                      if ab >= heute]
            if haus in source.params.get("programm", []):
                for n in range(7):
                    tag = heute + timedelta(days=n)
                    shows += [show(titel, href, tag, tag) for href, titel in
                              _megaplex_tag(seite(f"/kinoprogramm/{haus}/{tag.isoformat()}"), haus, tag).items()]
        except Exception as exc:  # noqa: BLE001 – ein Haus ohne Antwort stoppt die anderen nicht
            fehler.append(f"{name}: {exc}")
    if fehler:
        if len(fehler) == len(source.params["haeuser"]):
            raise ValueError("; ".join(fehler)[:300])
        raise Teilausfall(shows, "; ".join(fehler)[:300])
    return shows


_OV_ZEIT_RE = re.compile(r"\b\d{1,2}:\d{2}\b")


def fetch_ovkinos(source: Source, settings: Settings, http=None, now: datetime | None = None) -> list[Show]:
    """Sprachseite von ovkinos.de: Film (Link /…/film/…), darunter je Kino (Link /kino/…, daneben die Stadt, teils
    englisch) die Vorstellungen (Links /api/go?url=<Buchungsseite>). Nur diese eine Seite wird geladen, die
    Buchungslinks nie. Verlinkt wird das Kino selbst. „Audio unconfirmed“ zählt nicht: Sprache ungewiss."""
    from urllib.parse import parse_qs, urljoin, urlsplit

    from bs4 import BeautifulSoup, NavigableString

    from . import sources as quellen
    from .dates import parse_de_termin
    from .termine import stadt_land

    soup = BeautifulSoup(quellen._get(source.url).text, "html.parser")
    titel = " ".join(x.get_text(" ") for x in soup.find_all(["title", "h1"]))
    if not re.search(r"\btamil", titel, re.I) or not soup.select_one('a[href*="/kino/"], a[href*="/film/"]'):
        raise ValueError("Seite nicht wiedererkannt: kein tamilisches Kinoprogramm")
    shows, film, kino, stadt, kino_url = [], "", "", "", ""
    for el in soup.body.descendants if soup.body else []:
        if isinstance(el, NavigableString):
            if kino and not stadt and not el.find_parent("a"):  # erster Text neben dem Kino
                text = " ".join(el.split()).strip(" ·,|()–-")
                if re.search(r"[^\W\d_]{2}", text) and not re.search(r"\d", text):  # nicht „27 screenings“
                    stadt = stadt_land(text)[0] or text
            continue
        if el.name != "a":
            continue
        pfad, text = urlsplit(urljoin(source.url, el.get("href") or "")), " ".join(el.get_text(" ").split())
        if "/film/" in pfad.path:
            if el.find_parent(["h1", "h2", "h3", "h4"]) or el.find(["h2", "h3", "h4"]):
                film, kino, stadt = clean_film_title(text), "", ""
        elif re.match(r"^(?:/[a-z]{2})?/kino/", pfad.path):
            if text:
                kino, stadt, kino_url = text, "", pfad.geturl()
        elif pfad.path == "/api/go" and film and kino and stadt and not re.search(r"unconfirmed|unbestätigt", text, re.I):
            start, hat_zeit = parse_de_termin(text, now)
            if not start or not hat_zeit or not _OV_ZEIT_RE.search(text):
                continue
            ziel = urlsplit((parse_qs(pfad.query).get("url") or [""])[0])
            url = f"https://{ziel.hostname}/" if ziel.scheme in ("http", "https") and ziel.hostname else kino_url
            shows.append(Show(film, kino, stadt, source.country or "DE", start=start, url=url, provider="ovkinos"))
    if not shows and soup.select_one('a[href*="/api/go"]'):
        raise ValueError("Vorstellungen da, aber keine lesbar: Aufbau der Seite geändert")
    return shows


PROVIDERS = {"ovkinos": fetch_ovkinos, "megaplex": fetch_megaplex, "eventfrog": fetch_eventfrog, "cinestar": fetch_cinestar, "kinoheld": fetch_kinoheld, "cineplexx": fetch_cineplexx,
             "html": fetch_html_kino}


# ---- Aggregation --------------------------------------------------------------

def _weeks_of(show: Show, weeks: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if show.start:
        w = kino_week(show.start.date())
        return [w] if w in weeks else []
    if show.von or show.bis:
        von, bis = show.von or show.bis, show.bis or show.von
        if show.offen and not show.bis:  # noch im Programm: sonst fehlte der Film ab der zweiten Woche
            bis = max(bis, date.fromisocalendar(weeks[0][0], weeks[0][1], 4))
        return [w for w in weeks if _week_overlaps(w, von, bis)]
    return []


def _week_overlaps(week: tuple[int, int], von: date, bis: date) -> bool:
    thursday = date.fromisocalendar(week[0], week[1], 4)  # Donnerstag der Kinowoche
    return von <= thursday + timedelta(days=6) and bis >= thursday


def _fingerprint(kinos: list[dict]) -> str:
    parts = sorted(f"{k.get('kino')}/{k.get('stadt')}/" + ",".join(t[:10] for t in k.get("termine") or [])
                   + (f"/ab {k['von']}" if k.get("von") else "") + (f"/bis {k['bis']}" if k.get("bis") else "")
                   for k in kinos)
    return hashlib.sha1("|".join(parts).encode()).hexdigest()


def aggregate_shows(shows: list[Show], now: datetime | None = None, quelle: str = "") -> list[NewsItem]:
    """Ein NewsItem je Film und Kinowoche (diese und nächste Woche). `quelle` (Name in sources.toml) steht an jedem
    Spielort, damit ein späterer Scan weiß, welche Quelle ihn abziehen darf."""
    now = now or datetime.now(timezone.utc)
    this_week = kino_week(now.astimezone(TZ).date())
    next_week = kino_week(date.fromisocalendar(this_week[0], this_week[1], 4) + timedelta(days=7))
    weeks = [this_week, next_week]
    groups: dict[tuple[str, tuple[int, int]], dict] = {}
    for s in shows:
        key = film_key(s.film)
        if not key:
            continue
        for week in _weeks_of(s, weeks):
            g = groups.setdefault((key, week), {"film": clean_film_title(s.film), "kinos": {}})
            name = kino_name(s.kino, s.stadt)  # „CineStar Kristall-Palast - Bremen“ → Name und Stadt getrennt (6c)
            k = g["kinos"].setdefault((name, s.stadt), {"kino": name, "stadt": s.stadt, "land": s.land, "termine": [],
                                                        "url": s.url})
            if quelle:
                k["quelle"] = quelle
            if s.start:
                k["termine"].append(s.start.isoformat(timespec="minutes"))
            elif s.von:
                k["von"] = min(k.get("von") or s.von.isoformat(), s.von.isoformat())
            if not s.start and s.bis:  # Laufzeit mit Ende (CineStar endDate): das Theme zählt je Kino bis dahin (6e b)
                k["bis"] = max(k.get("bis") or s.bis.isoformat(), s.bis.isoformat())
    items = []
    for (key, (year, week)), g in groups.items():
        kinos = sorted(g["kinos"].values(), key=lambda k: (k["stadt"], k["kino"]))
        for k in kinos:
            k["termine"] = sorted(set(k["termine"]))
        cities = sorted({k["stadt"] for k in kinos if k["stadt"]})
        n = len(kinos)
        title = f"„{g['film']}“ (Tamil) läuft in {n} {'Kino' if n == 1 else 'Kinos'}: " + ", ".join(cities[:6]) + (" …" if len(cities) > 6 else "")
        facts = {"film": g["film"], "woche": f"{year}-W{week:02d}", "kinos": kinos}
        summary = "; ".join(f"{k['kino']} ({k['stadt']})" for k in kinos)
        items.append(NewsItem(
            title=title, url=kinos[0].get("url") or "https://www.tamil.de/kino/", summary=summary[:1200],
            source="Kinoprogramm", published=now, language="de", kind="kino", category_hint="kino",
            facts=facts, fingerprint=_fingerprint(kinos), uid_override=kino_uid(key, f"{year}W{week}"),
        ))
    return items


# Sammelseiten: Meldet das Kino selbst (oder seine Kette) denselben Film, gilt dessen Angabe. Reihenfolge = Rang.
NACHRANGIG = ("OV Kinos · Tamil (DE)", "dein-dein · Tamil Films in Germany")
_KINO_FUELL = {"kino", "kinos", "cinema", "filmtheater", "filmpalast", "am", "im", "in", "der", "die", "das", "und", "gmbh"}


def _haus(k: dict) -> tuple[frozenset[str], frozenset[str]]:
    def woerter(text: str) -> frozenset[str]:
        return frozenset(film_key(text).split("-")) - {""}
    stadt = woerter(str(k.get("stadt") or ""))
    return woerter(str(k.get("kino") or "")) - _KINO_FUELL, stadt


def _gleiches_haus(a: dict, b: dict) -> bool:
    """„Babylon“ = „Babylon Mitte“ (Berlin), „CinemaxX Berlin“ = „CinemaxX Potsdamer Platz“ (Berlin)."""
    (na, sa), (nb, sb) = _haus(a), _haus(b)
    if not (na - sa) & (nb - sb):  # ein gemeinsames Wort, das nicht nur die Stadt ist
        return False
    return (na | sa) <= (nb | sb) or (nb | sb) <= (na | sa)


def ohne_doppelte_haeuser(kinos: list[dict]) -> list[dict]:
    """Sammelseiten nennen ein Kino oft etwas anders als das Kino selbst. Ein Haus einer Sammelseite fällt weg, wenn eine
    bessere Quelle es schon nennt. Zwei Häuser derselben Quelle bleiben immer beide."""
    def rang(k: dict) -> int:
        return NACHRANGIG.index(k["quelle"]) + 1 if k.get("quelle") in NACHRANGIG else 0
    return [k for k in kinos if not rang(k) or not any(rang(b) < rang(k) and _gleiches_haus(k, b) for b in kinos)]


def merge_kino_items(items: list[NewsItem]) -> list[NewsItem]:
    """Derselbe Film in derselben Woche aus mehreren Anbietern → ein Item mit allen Spielorten."""
    merged: dict[str, NewsItem] = {}
    others: list[NewsItem] = []
    for it in items:
        if it.kind != "kino":
            others.append(it)
            continue
        if it.uid not in merged:
            merged[it.uid] = it
            continue
        base = merged[it.uid]
        known = {(k["kino"], k["stadt"]) for k in base.facts["kinos"]}
        base.facts["kinos"] += [k for k in it.facts["kinos"] if (k["kino"], k["stadt"]) not in known]
        base.facts["kinos"] = sorted(ohne_doppelte_haeuser(base.facts["kinos"]), key=lambda k: (k["stadt"], k["kino"]))
        base.fingerprint = _fingerprint(base.facts["kinos"])
        cities = sorted({k["stadt"] for k in base.facts["kinos"] if k["stadt"]})
        n = len(base.facts["kinos"])
        base.title = f"„{base.facts['film']}“ (Tamil) läuft in {n} {'Kino' if n == 1 else 'Kinos'}: " + ", ".join(cities[:6]) + (" …" if len(cities) > 6 else "")
        base.summary = "; ".join(f"{k['kino']} ({k['stadt']})" for k in base.facts["kinos"])[:1200]
    return others + list(merged.values())


_FILM_IM_TITEL_RE = re.compile(r"^„(.+?)“ \(Tamil\)")
_ROEMISCH = {"i", "ii", "iii", "iv", "v"}


def _gleicher_film(a: str, b: str) -> bool:
    """Derselbe Titel mit Tippfehler („Jeiler 2“ = „Jailer 2“, „Irrandu Vaanam“ = „Irandu Vaanam“). Teil 1 und Teil 2
    bleiben verschieden, kurze Titel müssen genau stimmen."""
    a, b = film_key(a), film_key(b)
    if a == b:
        return True
    teile = [[w for w in x.split("-") if w.isdigit() or w in _ROEMISCH] for x in (a, b)]
    return min(len(a), len(b)) >= 7 and teile[0] == teile[1] and SequenceMatcher(None, a, b).ratio() >= 0.87


def gleiche_schreibweise(items: list[NewsItem], bekannt: list[str]) -> list[NewsItem]:
    """Kinotitel an die Schreibweise angleichen, unter der es den Film schon gibt (`bekannt`: Titel der Kino-Storys),
    sonst an die mit den meisten Kinos in diesem Scan. Ein Tippfehler eines Veranstalters ergäbe sonst einen zweiten
    Beitrag zum selben Film."""
    kino = sorted((i for i in items if i.kind == "kino" and i.facts.get("film")), key=lambda i: -len(i.facts["kinos"]))
    namen = [m.group(1) for m in (_FILM_IM_TITEL_RE.match(t or "") for t in bekannt) if m]
    geaendert = False
    for it in kino:
        film = it.facts["film"]
        if any(film_key(film) == film_key(n) for n in namen):
            continue
        richtig = next((n for n in namen if _gleicher_film(film, n)), None)
        if richtig is None:
            namen.append(film)
            continue
        it.facts["film"], geaendert = richtig, True
        it.title = it.title.replace(f"„{film}“", f"„{richtig}“", 1)
        it.uid_override = kino_uid(film_key(richtig), it.facts["woche"].replace("-W0", "-W").replace("-W", "W"))
    return merge_kino_items(items) if geaendert else items


def kino_uid(key: str, woche: str) -> str:
    """Kennung eines Kino-Beitrags: Film und Kinowoche („2027W1“)."""
    return "kino:" + hashlib.sha1(f"{key}:{woche}".encode()).hexdigest()


def _wochen_ende(woche: str) -> str:
    """„2026-W47“ (Kinowoche, Donnerstag bis Mittwoch) → letzter Tag als „JJJJ-MM-TT“; sonst ""."""
    try:
        jahr, nummer = woche.split("-W")
        return (date.fromisocalendar(int(jahr), int(nummer), 4) + timedelta(days=6)).isoformat()
    except (AttributeError, ValueError):
        return ""


_MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")


def kinowoche_text(woche: str) -> str:
    """„2027-W01“ → „7. bis 13. Januar“, über den Monatswechsel „31. Dezember bis 6. Januar“; unlesbar = ""."""
    if not (ende := _wochen_ende(woche)):
        return ""
    bis = date.fromisoformat(ende)
    von = bis - timedelta(days=6)
    monat = "" if von.month == bis.month else f" {_MONATE[von.month - 1]}"
    return f"{von.day}.{monat} bis {bis.day}. {_MONATE[bis.month - 1]}"


def folgewoche_zurueckhalten(items: list[NewsItem], bekannt: set[str], heute: date, vorlauf: int = 2) -> list[NewsItem]:
    """Läuft der Film schon in dieser Kinowoche, kommt die Liste der nächsten erst `vorlauf` Tage vor deren Beginn: Sonst
    erschienen am selben Tag zwei fast gleiche Beiträge. Ein Film, der erst nächste Woche startet, kommt sofort."""
    jahr, nummer = kino_week(heute)
    naechste = date.fromisocalendar(jahr, nummer, 4) + timedelta(days=7)
    if heute >= naechste - timedelta(days=vorlauf):
        return items
    spaeter = "{}-W{:02d}".format(*kino_week(naechste))
    da = {i.uid for i in items} | bekannt
    return [i for i in items if i.kind != "kino" or (i.facts or {}).get("woche") != spaeter or i.uid in bekannt
            or kino_uid(film_key(i.facts.get("film") or ""), f"{jahr}W{nummer}") not in da]


def _noch_aktuell(k: dict, now: datetime, aktiv, bis: str = "") -> dict | None:
    """Ein bleibender Spielort nur mit aktiver Quelle und künftigem Termin (bzw. Laufzeit ab heute oder später)."""
    if aktiv is not None and k.get("quelle") not in aktiv:
        return None
    termine = []
    for t in k.get("termine") or []:
        try:
            zeit = datetime.fromisoformat(t)
        except ValueError:
            continue
        if (zeit if zeit.tzinfo else zeit.replace(tzinfo=TZ)) >= now:
            termine.append(t)
    if termine:
        return {**k, "termine": termine}
    heute = now.astimezone(TZ).date().isoformat()
    bis = k.get("bis") or bis  # eigenes Ende des Kinos vor dem Ende der Kinowoche
    if not k.get("termine") and k.get("von") and (k["von"] >= heute or bis >= heute):
        return k  # Laufzeit „ab“: bleibt, solange die Kinowoche des Entwurfs läuft
    return None


def kino_fingerprint(fakten: dict) -> str:
    """Fingerprint der Spielorte mit Kinonamen ohne Stadt – vergleichbar mit dem eines neuen Scans, auch wenn der
    Entwurf noch alte Namen („CineStar Kristall-Palast - Bremen“) trägt."""
    return _fingerprint(kino_fakten_bereinigt(fakten or {}).get("kinos") or [])


def vereinige_fakten(alt: dict, item: NewsItem, now: datetime | None = None) -> tuple[dict, str]:
    """Spielorte eines offenen Entwurfs mit einem neuen Scan vereinigen (Prüfung 11.11.2026, P1).

    Ein bisheriger Spielort bleibt, solange seine Quelle in diesem Scan nicht gelaufen ist (nicht fällig, pausiert,
    ausgefallen) und der Scan ihn nicht selbst neu meldet – aber nur mit aktiver Quelle und künftigem Termin. Spielorte ohne Quelle (ältere Entwürfe) und Scans ohne
    Angabe der gelaufenen Quellen ersetzen wie bisher."""
    neu, fingerprint = item.facts or {}, item.fingerprint
    gelaufen = getattr(item, "quellen_gelaufen", None)
    if gelaufen is None:
        return neu, fingerprint
    alt = kino_fakten_bereinigt(alt or {})  # ältere Entwürfe: „CineStar … - Bremen“ ist derselbe Spielort (6c)
    gemeldet = {(k.get("kino"), k.get("stadt")) for k in neu.get("kinos") or []}
    now, aktiv = now or datetime.now(TZ), getattr(item, "quellen_aktiv", None)
    bleiben = [k for k in (alt or {}).get("kinos") or []
               if k.get("quelle") and k["quelle"] not in gelaufen and (k.get("kino"), k.get("stadt")) not in gemeldet]
    bis = _wochen_ende(str((alt or {}).get("woche") or neu.get("woche") or ""))
    bleiben = [k for k in (_noch_aktuell(k, now, aktiv, bis) for k in bleiben) if k]
    if not bleiben:
        return neu, fingerprint
    kinos = sorted(ohne_doppelte_haeuser((neu.get("kinos") or []) + bleiben), key=lambda k: (k.get("stadt") or "", k.get("kino") or ""))
    return {**neu, "kinos": kinos}, _fingerprint(kinos)


def fetch_kino(source: Source, settings: Settings) -> list[NewsItem]:
    provider = PROVIDERS.get(source.provider)
    if provider is None:
        raise ValueError(f"Unbekannter Kino-Anbieter: {source.provider}")
    try:
        shows = provider(source, settings)
    except Teilausfall as teil:
        from .sources import Teilausfall as QuellenTeilausfall

        raise QuellenTeilausfall(aggregate_shows(teil.shows, quelle=source.name), str(teil)) from teil
    return aggregate_shows(shows, quelle=source.name)
