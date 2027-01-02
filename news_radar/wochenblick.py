"""Wochenblick: einmal je Woche ein Beitrag „Tamilische Termine vom … bis …“ – ohne Sprachmodell, ohne Kosten.

  python -m news_radar wochenblick lauf|vorschau   ·  Dienst: donnerstags 08:00, nur mit RADAR_WOCHENBLICK=an

Grundlage sind nur Termine und Kinolisten, die schon auf der Website stehen (Status „veroeffentlicht“, mit Adresse):
Datum, Uhrzeit, Ort und Eintritt kommen aus deren geprüften Feldern, der Text aus einer festen Vorlage. Der Beitrag
landet als Entwurf im Cockpit und braucht eine Freigabe (der Autopilot gibt ihn nicht frei: keine Claims, A1). Unter
`MINDESTENS` Terminen entsteht nichts. Je Kalenderwoche gibt es höchstens einen.
"""

from __future__ import annotations

import html
import logging
import os
import re
from datetime import date, datetime, timedelta
from typing import Mapping
from zoneinfo import ZoneInfo

from . import render, schalter, termine
from .workflow import repo

log = logging.getLogger(__name__)
TZ = ZoneInfo("Europe/Berlin")
AN = ("an", "1", "ja")
TAGE = 10  # Donnerstag bis zum Sonntag der nächsten Woche: zwei Wochenenden
MINDESTENS = 3
TYP = "uebersicht"  # Story-Typ: nie mit einer Meldung zusammengelegt, zählt nicht zum Tageslimit
WOCHENTAG = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
MONAT = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
         "Dezember")
LAND = {"DE": "Deutschland", "AT": "Österreich", "CH": "Schweiz"}


def ist_an(env: Mapping[str, str] | None = None) -> bool:
    return ((os.environ if env is None else env).get("RADAR_WOCHENBLICK") or "").strip().lower() in AN


def _tag(wert) -> date | None:
    try:
        return date.fromisoformat(str(wert or "")[:10])
    except ValueError:
        return None


def _datum(t: date, jahr: bool = False) -> str:
    return f"{t.day}. {MONAT[t.month - 1]}" + (f" {t.year}" if jahr else "")


def sammeln(store, von: date, bis: date) -> tuple[list[dict], list[dict]]:
    """(Termine, Filme) des Zeitraums aus den veröffentlichten Beiträgen; Abgesagtes und doppelte Termine fehlen."""
    from .waechter import absage_quelle, ist_absage

    events, filme, gesehen = [], [], set()
    for (did,) in store.db.execute(
            "SELECT id FROM drafts WHERE status = 'veroeffentlicht' AND typ IN ('event', 'kino_termine') "
            "AND COALESCE(wp_link, '') != '' ORDER BY id DESC").fetchall():
        d = store.get_draft(did)
        if not render.safe_url(d.get("wp_link")) or ist_absage(d.get("titel") or ""):
            continue
        fakten = d.get("fakten") if isinstance(d.get("fakten"), dict) else {}
        if d["typ"] == "kino_termine":
            kinos = [k for k in fakten.get("kinos") or [] if isinstance(k, dict) and (
                any(von <= t <= bis for t in map(_tag, k.get("termine") or []) if t)
                or ((_tag(k.get("von")) or date.max) <= bis and (_tag(k.get("bis")) or date.min) >= von))]
            film = str(fakten.get("film") or "").strip()
            if kinos and film and film.casefold() not in gesehen:
                gesehen.add(film.casefold())
                filme.append({"film": film, "staedte": sorted({k["stadt"] for k in kinos if k.get("stadt")}),
                              "url": d["wp_link"]})
            continue
        beginn = termine.iso_zeit(d.get("event_datum"))
        tag, letzter = _tag(beginn), _tag(fakten.get("event_ende")) or _tag(beginn)
        if tag is None or tag > bis or letzter < von or absage_quelle(store, d):
            continue
        schluessel = (tag, " ".join((d["titel"] or "").casefold().split()))
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        meta = termine.termin_meta(d.get("event_datum") or "", d.get("event_ort") or "", d.get("ort") or "", fakten)
        events.append({"titel": d["titel"], "teaser": d.get("teaser") or "", "schlagworte": d.get("schlagworte") or [],
                       "url": d["wp_link"], "beginn": beginn, "tag": max(tag, von),
                       "seit": tag if tag < von else None, "bis": letzter if letzter > tag else None,
                       "ort": meta.get("event_ort") or meta.get("ort") or "", "stadt": meta.get("ort") or "",
                       "land": meta.get("event_land") or "", "preis": meta.get("event_preis") or ""})
    events.sort(key=lambda e: (e["tag"], e["seit"] is not None, e["beginn"], e["titel"]))
    return events, sorted(filme, key=lambda f: f["film"])


def _aufzaehlung(teile: list[str]) -> str:
    return teile[0] if len(teile) == 1 else f"{', '.join(teile[:-1])} und {teile[-1]}" if teile else ""


def _satz(teaser: str, titel: str) -> str:
    """Der erste Satz des veröffentlichten Vorspanns, wenn er kurz ist und mehr sagt als der Titel."""
    # Satzende erst nach einem Wort ab vier Buchstaben: „St. Gallen“ und „am 15. Januar“ trennen nicht
    satz = re.split(r"(?<=\w{4}[.!?])\s+", " ".join(html.unescape(teaser or "").split()), maxsplit=1)[0]
    neu = set(re.findall(r"\w{4,}", satz.casefold())) - set(re.findall(r"\w{4,}", titel.casefold()))
    return satz if 30 <= len(satz) <= 170 and len(neu) >= 3 else ""


def _zeile(e: dict) -> str:
    link = f'<a href="{html.escape(render.safe_url(e["url"]), quote=True)}">{html.escape(e["titel"])}</a>'
    zeit = f"{e['beginn'][11:16]} Uhr" if "T" in e["beginn"] and not e["seit"] else ""
    lauf = (f"läuft seit {_datum(e['seit'])}, bis {_datum(e['bis'])}" if e["seit"] and e["bis"]
            else f"bis {_datum(e['bis'])}" if e["bis"] else "")
    angaben = [zeit, lauf, e["ort"], f"Eintritt: {e['preis']}" if e["preis"] else ""]
    satz = _satz(e.get("teaser") or "", e["titel"])
    return (f"<li><strong>{link}</strong><br>{html.escape(' · '.join(a for a in angaben if a))}"
            + (f"<br>{html.escape(satz)}" if satz else "") + "</li>")


def nach_tagen(events: list[dict]) -> list[str]:
    """Je Tag eine Zwischenüberschrift mit ihren Terminen."""
    return [f"<h2>{WOCHENTAG[tag.weekday()]}, {_datum(tag)}</h2>\n<ul>"
            + "".join(_zeile(e) for e in events if e["tag"] == tag) + "</ul>" for tag in dict.fromkeys(e["tag"] for e in events)]


def text(events: list[dict], filme: list[dict], von: date, bis: date) -> dict:
    """Die Felder des Beitrags aus der Vorlage."""
    zeitraum = (f"{von.day}. bis {_datum(bis)}" if von.month == bis.month else f"{_datum(von)} bis {_datum(bis)}")
    staedte = list(dict.fromkeys(e["stadt"] for e in events if e["stadt"]))
    laender = [LAND[x] for x in LAND if any(e["land"] == x for e in events)]
    n = len(events)
    orte = _aufzaehlung(staedte[:3]) if len(staedte) <= 3 else f"{', '.join(staedte[:3])} und weiteren Städten"
    teile = [f"<p>Vom {zeitraum} stehen {n} tamilische Termine im Kalender von Tamil.de"
             + (f", unter anderem in {html.escape(orte)}" if orte else "") + ". Die Übersicht ist nach Tagen geordnet, "
             "die Einzelheiten stehen jeweils im verlinkten Beitrag.</p>"]
    teile += nach_tagen(events)
    if filme:
        teile.append("<h2>Im Kino</h2>\n<ul>" + "".join(
            f'<li><strong><a href="{html.escape(render.safe_url(f["url"]), quote=True)}">{html.escape(f["film"])}</a></strong>'
            + (f"<br>{html.escape(', '.join(f['staedte']))}" if f["staedte"] else "") + "</li>" for f in filme) + "</ul>")
    teile.append("<p>Angaben ohne Gewähr. Bitte vor der Anreise beim Veranstalter nachsehen, ob sich etwas geändert hat.</p>")
    return {
        "titel": f"Tamilische Termine vom {zeitraum}",
        "teaser": f"{n} Termine" + (f" in {orte}" if orte else "") + f": was die tamilische Community vom {zeitraum} vorhat.",
        "inhalt_html": "\n".join(teile), "kategorie": "events", "typ": "artikel",
        "schlagworte": ["Termine", *staedte[:4]], "seo_titel": f"Tamilische Termine vom {zeitraum}"[:60],
        "meta_beschreibung": (f"Alle tamilischen Termine vom {zeitraum} auf einen Blick: {n} Veranstaltungen"
                              + (f" in {_aufzaehlung(laender)}" if laender else "") + ", mit Uhrzeit und Ort.")[:155],
        "bild_alt": "", "bild_thema": "", "bild_prompt": "", "bild_suchbegriff": "", "event_datum": "", "event_ort": "",
        "ticket_url": "", "relevanz": 8, "dach_bezug": True, "ort": staedte[0] if len(staedte) == 1 else "",
        "begruendung": "Wochenübersicht aus den veröffentlichten Terminen",
    }


def zeitraum(jetzt: datetime | None = None) -> tuple[date, date]:
    von = (jetzt or datetime.now(TZ)).astimezone(TZ).date()
    return von, von + timedelta(days=TAGE)


def lauf(ctx, jetzt: datetime | None = None) -> dict:
    """Den Entwurf dieser Kalenderwoche anlegen, wenn es ihn noch nicht gibt und genug Termine da sind."""
    from .workflow import orchestrator

    store = ctx.store
    schalter.pruefen(store, "redaktion")
    von, bis = zeitraum(jetzt)
    jahr, woche, _ = von.isocalendar()
    key = f"wochenblick:{jahr}-W{woche:02d}"
    sid = repo.story_zu(store, schluessel=key)
    if sid and store.db.execute("SELECT 1 FROM drafts WHERE story_id = ?", (sid,)).fetchone():
        return {"ergebnis": "schon da"}
    events, filme = sammeln(store, von, bis)
    if len(events) < MINDESTENS:
        return {"ergebnis": "zu wenige Termine", "termine": len(events)}
    felder = text(events, filme, von, bis)
    sid = sid or repo.story_anlegen(store, typ=TYP, titel=felder["titel"], kategorie="events", schluessel=key, relevanz=8,
                             begruendung=felder["begruendung"])
    repo.fassung_speichern(store, sid, "vorlage", felder, von="wochenblick-vorlage")
    did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {"uid": key}, typ="artikel", fakten={},
                                       hinweise=["Wochenblick ohne KI: Vorlage aus veröffentlichten Terminen, bitte kurz ansehen"])
    return {"ergebnis": "angelegt", "termine": len(events), "filme": len(filme), "entwurf": did}
