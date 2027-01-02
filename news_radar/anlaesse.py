"""Anlässe: zu jedem großen Fest eine Liste „Pongal 2027: … Feste in …“, ohne Sprachmodell, ohne Kosten.

  python -m news_radar anlaesse lauf|vorschau   ·  Dienst: täglich 08:10, nur mit RADAR_WOCHENBLICK=an

Wie der Wochenblick: nur Termine, die schon auf der Website stehen, mit ihren geprüften Angaben. Ab drei Wochen vor dem
Fest und ab drei Terminen entsteht ein Entwurf; eine Freigabe braucht er immer. Kommen danach Feste dazu, wächst die
Liste mit, solange kein Mensch sie geändert hat. Ist sie schon online, zeigt das Cockpit die Änderung zum Übertragen an.

Die Tage stehen fest in der Liste, weil sie dem tamilischen Kalender folgen und sich nicht ausrechnen lassen. Geprüft am
01.01.2027: Feiertagsliste Tamil Nadu 2027 (dtnext.in), officeholidays.com, drikpanchang.com. Für 2028 nachtragen.
"""

from __future__ import annotations

import html
import json
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import schalter, wochenblick
from .wochenblick import LAND, MINDESTENS, TYP, TZ, _aufzaehlung, _datum
from .workflow import repo, zustand

log = logging.getLogger(__name__)
VORLAUF = 21


@dataclass(frozen=True)
class Anlass:
    kuerzel: str
    name: str
    tag: date
    danach: int  # so viele Tage nach dem Fest wird in DACH noch gefeiert (Vereine weichen auf Wochenenden aus)
    worte: str  # Muster für Titel, Vorspann und Schlagworte
    satz: str  # was das Fest ist; feste, geprüfte Worte

    @property
    def schluessel(self) -> str:
        return f"anlass:{self.kuerzel}-{self.tag.year}"


ANLAESSE = (
    Anlass("pongal", "Pongal", date(2027, 1, 15), 30, r"pongal|பொங்கல்", "Pongal ist das tamilische Erntedankfest."),
    Anlass("thaipusam", "Thaipusam", date(2027, 1, 22), 10, r"thai ?p(oo|u)sam|தைப்பூசம்",
           "Thaipusam ist ein Fest zu Ehren des Gottes Murugan."),
    Anlass("puthandu", "Puthandu", date(2027, 4, 14), 21,
           r"puth?and[ue]|tamilische\w* neujahr|tamil new year|chithirai|புத்தாண்டு", "Puthandu ist das Neujahr im tamilischen Kalender."),
    Anlass("deepavali", "Deepavali", date(2027, 10, 28), 21, r"d(ee|i)pa(v|w)ali|diwali|தீபாவளி",
           "Deepavali, auch Diwali genannt, ist das Lichterfest."),
)
_IN = {"DE": "Deutschland", "AT": "Österreich", "CH": "der Schweiz"}


def faellig(heute: date) -> list[Anlass]:
    return [a for a in ANLAESSE if a.tag - timedelta(days=VORLAUF) <= heute <= a.tag + timedelta(days=a.danach)]


def sammeln(store, a: Anlass, heute: date) -> list[dict]:
    """Kommende veröffentlichte Termine zu diesem Fest, schon eine Woche vor dem Festtag."""
    events, _ = wochenblick.sammeln(store, max(heute, a.tag - timedelta(days=7)), a.tag + timedelta(days=a.danach))
    muster = re.compile(a.worte, re.IGNORECASE)
    return [e for e in events if muster.search(" ".join([e["titel"], e["teaser"], *map(str, e["schlagworte"])]))]


def text(a: Anlass, events: list[dict]) -> dict:
    n, jahr = len(events), a.tag.year
    laender = [x for x in LAND if any(e["land"] == x for e in events)]
    wo = f" in {_aufzaehlung([_IN[x] for x in laender])}" if laender else ""
    staedte = list(dict.fromkeys(e["stadt"] for e in events if e["stadt"]))
    orte = _aufzaehlung(staedte) if len(staedte) <= 4 else f"{', '.join(staedte[:4])} und weiteren Städten"
    titel = f"{a.name} {jahr}: {n} Feiern{wo}"
    teile = [f"<p>{html.escape(a.satz)} {jahr} fällt der Festtag auf den {_datum(a.tag)}. Im Kalender von Tamil.de "
             f"stehen dazu {n} Feiern{wo}" + (f", unter anderem in {html.escape(orte)}" if orte else "") + ".</p>",
             *wochenblick.nach_tagen(events),
             "<p>Ein Fest fehlt? Über „Termin einreichen“ auf Tamil.de kommt es in den Kalender. Bitte vor der Anreise "
             "beim Veranstalter nachsehen, ob sich etwas geändert hat.</p>"]
    return {
        "titel": titel, "teaser": (f"Wo {a.name} gefeiert wird: " + (f"{orte}. " if orte else "")
                                   + "Mit Tag, Uhrzeit und Ort, soweit bekannt."),
        "inhalt_html": "\n".join(teile), "kategorie": "events", "typ": "artikel", "schlagworte": [a.name, *staedte[:4]],
        "seo_titel": titel[:60], "meta_beschreibung": f"{titel}. Alle Termine nach Tagen, mit Uhrzeit und Ort."[:155],
        "bild_alt": "", "bild_thema": "", "bild_prompt": "", "bild_suchbegriff": "", "event_datum": "", "event_ort": "",
        "ticket_url": "", "relevanz": 9, "dach_bezug": True, "ort": staedte[0] if len(staedte) == 1 else "",
        "begruendung": f"Festliste {a.name} aus den veröffentlichten Terminen",
    }


_TEXTFELDER = ("titel", "teaser", "inhalt_html")


def _merken(store, a: Anlass, did: int, events: list[dict]) -> None:
    d = store.get_draft(did)
    zustand.setzen(store, a.schluessel, json.dumps({
        "entwurf": did, "urls": sorted(e["url"] for e in events), "text": {k: d[k] for k in _TEXTFELDER}}, ensure_ascii=False))


def _wachsen(store, a: Anlass, stand: dict, events: list[dict]) -> str:
    d = store.get_draft(stand["entwurf"])
    if d is None or d["status"] not in ("neu", "veroeffentlicht"):
        return "liegt bei der Redaktion"
    if {e["url"] for e in events} <= set(stand["urls"]):
        return "unverändert"  # nichts Neues: vergangene Feste allein sind kein Anlass für eine neue Fassung
    if {k: d[k] for k in _TEXTFELDER} != stand["text"]:
        return "von Hand geändert"
    neu = text(a, events)
    if not store.update_draft(d["id"], nur_status=("neu", "veroeffentlicht"), stand=d["stand"],
                              **{k: neu[k] for k in (*_TEXTFELDER, "schlagworte", "seo_titel", "meta_beschreibung")}):
        return "liegt bei der Redaktion"
    _merken(store, a, d["id"], events)
    store.event("anlass_gewachsen", id=d["id"], titel=neu["titel"])
    return "gewachsen"


def lauf(ctx, jetzt: datetime | None = None) -> dict[str, str]:
    """Je fälligem Anlass ein kurzer Stand: angelegt, gewachsen, unverändert, erst n Termine …"""
    from .workflow import orchestrator

    store = ctx.store
    schalter.pruefen(store, "redaktion")
    heute = (jetzt or datetime.now(TZ)).astimezone(TZ).date()
    ergebnis = {}
    for a in faellig(heute):
        events = sammeln(store, a, heute)
        wert = zustand.lesen(store, a.schluessel)
        if wert:
            ergebnis[a.name] = _wachsen(store, a, json.loads(wert), events)
            continue
        if len(events) < MINDESTENS:
            ergebnis[a.name] = f"erst {len(events)} Termine"
            continue
        felder = text(a, events)
        sid = repo.story_zu(store, schluessel=a.schluessel) or repo.story_anlegen(
            store, typ=TYP, titel=felder["titel"], kategorie="events", schluessel=a.schluessel, relevanz=9,
            begruendung=felder["begruendung"])
        da = store.db.execute("SELECT id FROM drafts WHERE story_id = ?", (sid,)).fetchone()  # Abbruch vor dem Merken
        if da is None:
            repo.fassung_speichern(store, sid, "vorlage", felder, von="anlass-vorlage")
        did = da[0] if da else orchestrator.entwurf_anlegen(
            ctx, repo.story(store, sid), felder, {"uid": a.schluessel}, typ="artikel", fakten={},
            hinweise=["Festliste ohne KI: Vorlage aus veröffentlichten Terminen, bitte kurz ansehen"])
        _merken(store, a, did, events)
        ergebnis[a.name] = "angelegt"
    return ergebnis


def hinweise(store, heute: date | None = None) -> list[str]:
    """Für die Tageszusammenfassung: Feste in den nächsten zwei Wochen, zu denen noch zu wenig im Kalender steht."""
    heute = heute or datetime.now(TZ).date()
    zeilen = []
    for a in ANLAESSE:
        tage = (a.tag - heute).days
        if 0 <= tage <= 14 and (n := len(sammeln(store, a, heute))) < MINDESTENS:
            zeilen.append(f"📅 {a.name} ist am {_datum(a.tag)}, online {'steht' if n == 1 else 'stehen'} dazu erst {n or 'keine'} "
                          f"Termin{'' if n == 1 else 'e'}. Ab {MINDESTENS} entsteht die Festliste von selbst.")
    if not any(a.tag >= heute for a in ANLAESSE):
        zeilen.append("📅 Der Festkalender ist abgelaufen: neue Tage in news_radar/anlaesse.py eintragen.")
    return zeilen
