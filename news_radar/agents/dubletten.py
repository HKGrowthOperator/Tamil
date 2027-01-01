"""Zweite Stufe gegen Doppelte: gleiche Geschichte trotz anderer Überschrift oder anderer Sprache.

cluster.py vergleicht Titel. „Tausende Tamilen demonstrieren in Genf“ und „Tamils rally outside UN in Geneva“ haben kaum
einen Buchstaben gemeinsam, „100.000 Gäste beim Tempelfest“ und „Hindu-Gemeinde feiert in Hamm“ kein Wort. Hier zählen
gemeinsame Merkmale (Ort in jeder Schreibweise, Zahlen, seltene Wörter). Sie wählen nur Kandidaten aus; ob es dieselbe
Geschichte ist, entscheidet Haiku (Rolle „cluster“). Ohne Modell bleibt jede Meldung eine eigene Story.

Zwei Zeitpunkte:
- beim Scan (kandidaten): eine neue Nachricht gegen die Storys der letzten Tage und gegen den Rest desselben Scans
- nach der Recherche, vor dem Schreiben (gleiche_story): dann liegen Aussagen auf Deutsch vor, auch aus einer
  tamilischen Meldung. Doppeltes endet hier, bevor Text und Prüfungen Geld kosten.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .. import filtering, prompts, schalter
from ..config import Settings
from ..sources import NewsItem
from ..workflow import repo
from ..workflow.costs import BudgetErschoepft
from ..workflow.models import ClusterErgebnis
from ..workflow.providers import json_block
from ..workflow.stoerung import ApiStoerung
from . import Kontext

log = logging.getLogger(__name__)

SCHWELLE = 2      # so viele Punkte machen eine Story zum Kandidaten (ein Ort oder zwei seltene Wörter)
JE_MELDUNG = 3    # höchstens so viele Kandidaten je Meldung
TAGE_STORY = 14   # Vergleich vor dem Schreiben: so weit zurück
STAMM = 6         # Wörter zählen nach ihren ersten Buchstaben: demonstrieren = Demonstration = demonstration

# Steht in fast jeder Meldung und sagt nichts über die einzelne Geschichte
_ALLGEMEIN = ("tamil", "deutsch", "german", "schweiz", "swiss", "switze", "österr", "oster", "austri", "srilan",
              "lanka", "indien", "indian", "indisc", "nachri", "bericht", "report", "heute", "gester", "people",
              "mensch", "commun", "gemein", "community", "diaspora", "diaspo", "google", "nach", "werden", "wurde",
              "haben", "nicht", "einer", "eines", "einem", "einen", "gegen", "unter", "über", "zwisch", "between",
              "about", "after", "their", "there", "which", "would", "first", "video", "fotos", "photos", "januar",
              "februa", "maerz", "march", "april", "august", "septem", "oktobe", "octobe", "novemb", "dezemb",
              "decemb", "januar", "montag", "dienst", "mittwo", "donner", "freita", "samsta", "sonnta")

# Nur für den Vergleich, nicht in [regions.aliases]: dort machte „Geneva“ jede Meldung über den UN-Menschenrechtsrat zu
# einer Meldung aus der Schweiz
_SCHREIBWEISEN = {"Genf": ["Geneva", "Genève", "ஜெனீவா", "ஜெனிவா"], "Basel": ["Basle", "Bâle"], "Bern": ["Berne"],
                  "Luzern": ["Lucerne"], "Hannover": ["Hanover"], "Zürich": ["Zurigo"], "Berlin": ["பெர்லின்"]}


@dataclass
class Merkmale:
    orte: set[str] = field(default_factory=set)
    zahlen: set[str] = field(default_factory=set)
    woerter: set[str] = field(default_factory=set)


# Dasselbe in anderer Sprache, als Wortstamm: „Hindu temple opens“ und „Hindu-Tempel eröffnet“
_GLEICHES_WORT = {"temple": "tempel", "opens": "eroffn", "opened": "eroffn", "openin": "eroffn", "offnet": "eroffn",
                  "inaugu": "eroffn", "einwei": "eroffn", "eingew": "eroffn", "celebr": "feiern", "feiert": "feiern",
                  "parlia": "parlam", "counci": "stadtr", "deport": "abschi", "abgesc": "abschi", "school": "schule",
                  "electe": "gewahl", "wahlt": "gewahl"}
_TAMIL_WORT = (("கோவில்", "tempel"), ("கோயில்", "tempel"), ("ஆலய", "tempel"), ("பாடசாலை", "schule"), ("நாடுகடத்த", "abschi"),
               ("தேர்தல்", "gewahl"), ("திறப்பு", "eroffn"))


def _glatt(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


_ALLGEMEIN_GLATT = tuple(_glatt(w) for w in _ALLGEMEIN)


def merkmale(text: str, settings: Settings) -> Merkmale:
    """Orte (Köln = Cologne = கொலோன்), Zahlen ab zwei Stellen ohne Jahreszahlen, Wortstämme ohne Allerweltswörter."""
    r = settings.regions
    orte, namen = set(), set()
    for stadt in {**r.staedte, **r.suchorte}:
        schreibweisen = [stadt, *r.aliases.get(stadt, []), *_SCHREIBWEISEN.get(stadt, [])]
        if filtering._nennt_stadt(text, stadt, r) or any(filtering._contains(text, n, stadt in r.exakt) for n in schreibweisen):
            orte.add(stadt)
            namen |= {_glatt(n) for n in schreibweisen}
    zahlen = {z for z in (re.sub(r"[.,' ]", "", m) for m in re.findall(r"\d[\d.,']*\d", text))
              if not re.fullmatch(r"(?:19|20)\d\d", z)}
    woerter = set()
    for w in re.findall(r"[^\W\d_]{5,}", _glatt(text)):
        if w not in namen and not w.startswith(_ALLGEMEIN_GLATT):
            woerter.add(_GLEICHES_WORT.get(w[:STAMM], w[:STAMM]))
    woerter |= {deutsch for tamil, deutsch in _TAMIL_WORT if tamil in text}
    return Merkmale(orte, zahlen, woerter)


def punkte(a: Merkmale, b: Merkmale) -> int:
    """Gemeinsamer Ort oder gemeinsame Zahl zählt zwei, ein gemeinsames Wort eins. Nennen beide Meldungen Orte, aber
    keinen gemeinsamen, sind es verschiedene Geschichten."""
    if a.orte and b.orte and not a.orte & b.orte:
        return 0
    return 2 * len(a.orte & b.orte) + 2 * len(a.zahlen & b.zahlen) + len(a.woerter & b.woerter)


def _beste(m: Merkmale, andere: list[tuple[object, Merkmale]], schwelle: int = SCHWELLE) -> list:
    bewertet = [(punkte(m, x), n, ziel) for n, (ziel, x) in enumerate(andere)]
    return [ziel for p, _, ziel in sorted((b for b in bewertet if b[0] >= schwelle), key=lambda b: (-b[0], b[1]))
            ][:JE_MELDUNG]


def meldungstext(item: NewsItem) -> str:
    return f"{item.title}. {item.summary[:400]}"


def storytexte(store, storys: list[dict]) -> dict[int, str]:
    """Titel, Ort und Anfang des ersten Dokuments je Story – das, was Haiku zum Vergleich sieht."""
    out = {s["id"]: f"{s.get('titel') or ''}. {s.get('ort') or ''}" for s in storys}
    if out:
        marken = ",".join("?" * len(out))
        for sid, auszug in store.db.execute(
                f"SELECT story_id, auszug FROM source_documents WHERE id IN (SELECT MIN(id) FROM source_documents "
                f"WHERE story_id IN ({marken}) AND art != 'daten' GROUP BY story_id)", tuple(out)):
            out[sid] += f". {(auszug or '')[:400]}"
    return out


def kandidaten(item: NewsItem, storys: list[tuple[dict, Merkmale]], frueher: list[tuple[int, Merkmale]],
               settings: Settings) -> tuple[list[dict], list[int]]:
    """Storys und frühere Meldungen desselben Scans (Index), die dieselbe Geschichte sein könnten."""
    m = merkmale(f"{meldungstext(item)} {item.ort}", settings)
    return _beste(m, storys), _beste(m, frueher)


def termin_kandidaten(item: NewsItem, termine: list[tuple[dict, Merkmale]], settings: Settings) -> list[dict]:
    """Kommende Termine, die diese Nachricht ankündigen könnte: derselbe Ort und mindestens ein weiteres Merkmal. Der Ort
    allein reicht nicht, in Hamm oder Zürich steht immer ein Termin an."""
    m = merkmale(f"{meldungstext(item)} {item.ort}", settings)
    return _beste(m, [(t, x) for t, x in termine if m.orte & x.orte], schwelle=SCHWELLE + 1)


def gleicher_artikel(store, story: dict, docs: list) -> dict | None:
    """Ältere Story oder eine mit Entwurf, an der der Artikel dieser Story (erstes Dokument, gelesen) schon hängt – ohne
    Modell."""
    if story["typ"] != "news" or story.get("herkunft") == "nachtrag" or not docs or docs[0].art != "volltext" or \
            store.db.execute("SELECT 1 FROM drafts WHERE story_id = ?", (story["id"],)).fetchone():
        return None
    row = store.db.execute(
        "SELECT s.* FROM stories s JOIN source_documents d ON d.story_id = s.id WHERE d.url_norm = ? AND s.id != ? "
        "AND (s.id < ? OR EXISTS (SELECT 1 FROM drafts e WHERE e.story_id = s.id)) "
        "AND s.typ = 'news' AND s.status NOT IN ('verworfen', 'fehler') AND s.herkunft != 'nachtrag' ORDER BY s.id LIMIT 1",
        (repo.normalize_url(docs[0].url), story["id"], story["id"])).fetchone()
    return dict(row) if row else None


# ---- vor dem Schreiben --------------------------------------------------------------------------

def gleiche_story(ctx: Kontext, story: dict, claims: list, job_id: int | None = None) -> tuple[dict, str] | None:
    """Gibt es die Geschichte schon? Vergleicht die belegten Aussagen mit älteren Storys, die leben oder fertig sind.
    Rückgabe (andere Story, Grund) oder None. Die jüngere Story weicht, die
    ältere nur, wenn die andere schon einen Entwurf hat; nie beide. Hat diese Story schon einen
    Entwurf, bleibt sie. Liefert das Modell nichts Brauchbares, läuft die Story weiter; fehlt Budget oder ist die API
    gestört, wartet der Schritt (danach wird ohnehin nichts geschrieben, und die Dublette fiele sonst nie mehr auf)."""
    store = ctx.store
    if story["typ"] != "news" or not claims or story.get("herkunft") == "nachtrag" or store.db.execute(
            "SELECT 1 FROM drafts WHERE story_id = ?", (story["id"],)).fetchone():
        return None
    seit = (datetime.now(timezone.utc) - timedelta(days=TAGE_STORY)).isoformat(timespec="seconds")
    andere = [dict(r) for r in store.db.execute(
        "SELECT * FROM stories WHERE id != ? AND (id < ? OR EXISTS (SELECT 1 FROM drafts e WHERE e.story_id = stories.id)) "
        "AND typ = 'news' AND erstellt >= ? AND status NOT IN ('verworfen', 'fehler', "
        "'neu') AND herkunft != 'nachtrag' ORDER BY id DESC LIMIT 200", (story["id"], story["id"], seit))]
    if not andere:
        return None
    texte = _aussagen(store, andere)
    hier = f"{story.get('titel') or ''}. {story.get('ort') or ''}. " + " ".join(c.aussage for c in claims[:8])
    wahl = _beste(merkmale(hier, ctx.settings),
                  [(s, merkmale(texte[s["id"]], ctx.settings)) for s in andere], schwelle=3)
    if not wahl:
        return None
    paare = [{"nr": n, "neu": hier[:900], "bestehend": texte[s["id"]][:900]} for n, s in enumerate(wahl, 1)]
    for nr, grund in entscheiden(ctx, paare, story_id=story["id"], job_id=job_id, warten=True):
        return wahl[nr - 1], grund
    return None


def _aussagen(store, storys: list[dict]) -> dict[int, str]:
    texte = storytexte(store, storys)
    marken = ",".join("?" * len(texte))
    je: dict[int, list[str]] = {}
    for sid, aussage in store.db.execute(
            f"SELECT story_id, aussage FROM claims WHERE story_id IN ({marken}) ORDER BY story_id, kern DESC, id",
            tuple(texte)):
        je.setdefault(sid, []).append(aussage)
    titel = {s["id"]: f"{s.get('titel') or ''}. {s.get('ort') or ''}" for s in storys}
    return {sid: f"{titel[sid]}. {' '.join(je[sid][:8])}" if sid in je else t for sid, t in texte.items()}


def entscheiden(ctx: Kontext, paare: list[dict], *, story_id: int | None = None, job_id: int | None = None,
                warten: bool = False) -> list[tuple[int, str]]:
    """Haiku über Paare (nr, neu, bestehend): die Nummern gleicher Geschichten mit Grund, in der Reihenfolge der Paare.
    Ohne Budget oder bei einem Ausfall leer (mit `warten` gehen Budget und API-Störung an den Aufrufer); der Stopp-Schalter bricht ab."""
    if not paare or ctx.claude is None:
        return []
    try:
        antwort = ctx.claude.call("cluster", prompts.load_prompt("cluster"), json_block("paare", paare), ClusterErgebnis,
                                  story_id=story_id, job_id=job_id)
    except (BudgetErschoepft, ApiStoerung):
        if warten:
            raise
        return []
    except schalter.Gestoppt:
        raise
    except Exception as exc:  # noqa: BLE001 – Ausfall des Modells: im Zweifel eigene Story
        log.warning("Dubletten-Prüfung fehlgeschlagen (%s)", exc)
        return []
    if not antwort.ok:
        return []
    return sorted((e.nr, e.grund) for e in antwort.daten.entscheidungen if e.gleiche_story and 1 <= e.nr <= len(paare))
