"""Bildnachweise im Altbestand nachtragen (Übergabe 6b): `bild_quelle_url`, `bild_lizenz_url` und was der Radar sonst
sicher weiß, für Beiträge, die schon in WordPress stehen.

  python -m news_radar bildnachweis nachtragen [--schreiben] [--json]

Standard ist der Trockenlauf: nichts wird gesendet, kein Aufruf nach außen; die Liste zeigt je Beitrag die Felder
und woher sie kommen. Mit `--schreiben` geht es über das Plugin tamil-radar (PUT beitrag/<uid>, nur `meta`), und
zwar nur mit Feldern, die auf der Website noch leer sind, und nur, wenn das Beitragsbild dort noch die Bilddatei des
Entwurfs ist (sonst „Bild geändert“, nichts gesendet). Vor jedem Aufruf prüft das Werkzeug den Stopp-Schalter
„website“ und schreibt je geändertem Beitrag eine Zeile ins Protokoll.

Woher die Werte kommen (in dieser Reihenfolge, nie geraten):
1. Commons-Datensatz in `assets` (Bild des Entwurfs, sonst Commons-Bild derselben Story, wenn der Nachweis am
   Entwurf auf Commons lautet): Kürzel, Lizenz-Adresse, Dateiseite, Originalmaße.
2. `design/inhalte/rueckblick/rueckblick.json`: `quelle_bild` (Dateiseite) der Story, wenn der Nachweis dort mit dem
   am Entwurf übereinstimmt; Lizenz aus dem Lizenznamen im Nachweis.
3. Nur die Lizenz-Adresse aus dem Lizenznamen im Nachweis am Entwurf („CC BY-SA 4.0“).
Die Story-ID steht im Bilddateinamen als Präfix `s<id>-`, sonst gilt `story_id` des Entwurfs.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from . import lizenz, publisher, schalter
from .store import Store
from .workflow import repo

log = logging.getLogger(__name__)

RUECKBLICK = Path(__file__).resolve().parents[1] / "design" / "inhalte" / "rueckblick" / "rueckblick.json"
KANAL = "website"
HINWEIS = ("Trockenlauf: nichts gesendet. Mit --schreiben gehen nur fehlende Felder über das Plugin tamil-radar "
           "hinaus (Stopp-Schalter „website“, Protokoll).")
_STORY_PRAEFIX = re.compile(r"^s(\d+)-")
_CC_NAME = re.compile(r"\bcc[ -]?by(?:[ -](sa))?[ -](\d\.\d)\b", re.I)
_CC0 = re.compile(r"\bcc[ -]?0\b|\bcc[ -]?zero\b", re.I)
COMMONS = "commons.wikimedia.org"
# Was WordPress beim Hochladen an den Dateistamm hängt: Zähler bei gleichem Namen („-1“), große Bilder („-scaled“),
# gedrehte („-rotated“), bearbeitete („-e1700000000“) und Zwischengrößen („-1200x675“)
_WP_ZUSATZ = re.compile(r"(?:-(?:\d{1,3}|scaled|rotated|e\d{10,}|\d+x\d+))*")


def kuerzel_aus_nachweis(text: str) -> str:
    """Lizenz-Kürzel aus dem Lizenznamen im Nachweis („… / Wikimedia Commons, CC BY-SA 4.0“); leer, wenn keiner."""
    m = _CC_NAME.search(text or "")
    if m:
        return f"cc-by{'-sa' if m.group(1) else ''}-{m.group(2)}"
    return "cc0-1.0" if _CC0.search(text or "") else ""


def story_id_fuer(row: dict) -> int | None:
    m = _STORY_PRAEFIX.match(row.get("bild_datei") or "")
    return int(m.group(1)) if m else row.get("story_id")


def rueckblick_laden(pfad: Path | None = None) -> dict[int, dict]:
    pfad = pfad or RUECKBLICK
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {int(b["story_id"]): b for b in daten.get("beitraege") or [] if isinstance(b.get("story_id"), int)}


def _commons_nachweis(credit: str) -> bool:
    return "wikimedia commons" in (credit or "").lower()


def _commons_asset(store: Store, row: dict, sid: int | None) -> dict | None:
    eigenes = store.db.execute(
        "SELECT * FROM assets WHERE herkunft = 'commons' AND datei = ? ORDER BY draft_id = ? DESC, id DESC LIMIT 1",
        (row.get("bild_datei") or "", row["id"])).fetchone()
    if eigenes:
        return dict(eigenes)
    if sid is None or not _commons_nachweis(row.get("bild_credit")):
        return None
    for a in store.db.execute("SELECT * FROM assets WHERE herkunft = 'commons' AND story_id = ? ORDER BY id DESC",
                              (sid,)):
        if (a["attribution"] or "").strip() == (row.get("bild_credit") or "").strip():  # dasselbe Bild
            return dict(a)
    return None


def werte_fuer(store: Store, row: dict, rueckblick: dict[int, dict]) -> tuple[dict, str]:
    """(Meta-Felder, Herkunft der Werte) für einen Beitrag; leer, wenn der Radar nichts sicher weiß."""
    sid = story_id_fuer(row)
    asset = _commons_asset(store, row, sid)
    if asset:
        meta = {k: v for k, v in publisher.lizenz_meta(asset).items() if v not in ("", 0, None)}
        if meta:
            return meta, f"assets #{asset['id']}"
    credit = row.get("bild_credit") or ""
    rb = rueckblick.get(sid) if sid is not None else None
    if rb and _commons_nachweis(credit) and COMMONS in (rb.get("quelle_bild") or ""):
        urheber_teil = (rb.get("nachweis") or "").split(",")[0].strip()
        if urheber_teil and urheber_teil in credit:
            kuerzel = kuerzel_aus_nachweis(rb.get("nachweis") or "") or kuerzel_aus_nachweis(credit)
            meta = {"bild_quelle_url": rb["quelle_bild"]}
            if kuerzel:
                meta.update(bild_lizenz=kuerzel, bild_lizenz_url=lizenz.lizenz_url(kuerzel))
            return meta, "rueckblick.json"
    kuerzel = kuerzel_aus_nachweis(credit)
    if kuerzel and lizenz.lizenz_url(kuerzel):
        return {"bild_lizenz_url": lizenz.lizenz_url(kuerzel)}, "Lizenzname im Nachweis"
    return {}, ""


def bild_gleich(bild_datei: str, bild_url: str) -> bool:
    """Ist das Beitragsbild in WordPress (Adresse) noch die Bilddatei des Entwurfs? Verglichen wird der Dateistamm,
    ohne Endung, Groß-/Kleinschreibung und die Zusätze, die WordPress beim Hochladen anhängt."""
    if not bild_datei or not bild_url:
        return False
    stamm = PurePosixPath(bild_datei).stem.lower()
    wp = PurePosixPath(unquote(urlsplit(bild_url).path)).stem.lower()
    return wp.startswith(stamm) and _WP_ZUSATZ.fullmatch(wp[len(stamm):]) is not None


def kandidaten(store: Store, rueckblick: dict[int, dict] | None = None) -> list[dict]:
    """Beiträge in WordPress mit nachtragbaren Werten: {id, uid, wp_post_id, story_id, titel, meta, herkunft}."""
    rueckblick = rueckblick_laden() if rueckblick is None else rueckblick
    out = []
    for r in store.db.execute(
            "SELECT id, uid, titel, story_id, wp_post_id, bild_datei, bild_credit FROM drafts "
            "WHERE wp_post_id IS NOT NULL ORDER BY id"):
        row = dict(r)
        meta, herkunft = werte_fuer(store, row, rueckblick)
        if meta:
            out.append({"id": row["id"], "uid": row["uid"], "wp_post_id": row["wp_post_id"],
                        "story_id": story_id_fuer(row), "titel": row["titel"], "bild_datei": row["bild_datei"] or "",
                        "meta": meta, "herkunft": herkunft})
    return out


def nachtragen(store: Store, *, client=None, schreiben: bool = False, von: str = "cli",
               rueckblick: dict[int, dict] | None = None) -> dict:
    """Trockenlauf (Standard) oder Schreiben über den tamil-radar-Client: nur fehlende Felder, Stopp-Schalter vor jedem
    Aufruf, Protokollzeile je geändertem Beitrag. Ergebnis: {"trocken", "beitraege": [...], "gesendet", "fehler"}."""
    liste = kandidaten(store, rueckblick)
    ergebnis = {"trocken": not schreiben, "beitraege": liste, "gesendet": 0, "fehler": 0}
    if not schreiben:
        return ergebnis
    if client is None:
        raise ValueError("Zum Schreiben fehlt der Client des Plugins tamil-radar")
    for e in liste:
        try:
            schalter.pruefen(store, KANAL)  # unmittelbar vor dem Lesen bei WordPress
            post = client.get(e["uid"])
            if post is None:
                e["ergebnis"] = "nicht gefunden"
                continue
            if not bild_gleich(e["bild_datei"], post.get("bild_url") or ""):
                # Beitragsbild in WordPress ausgetauscht oder entfernt: der Nachweis gehört zum alten Bild
                e["ergebnis"] = "Bild geändert"
                continue
            vorhanden = post.get("meta") or {}
            fehlend = {k: v for k, v in e["meta"].items() if vorhanden.get(k) in (None, "", 0)}
            if not fehlend:
                e["ergebnis"] = "schon vollständig"
                continue
            schalter.pruefen(store, KANAL)  # unmittelbar vor dem Schreiben
            # Protokollzeile und Senden als eine Einheit: scheitert die Zeile, geht nichts hinaus; scheitert das
            # Senden, wird die Zeile zurückgerollt
            with store.transaktion():
                repo.aktion(store, wer=von, aktion="bildnachweis_nachgetragen", draft_id=e["id"],
                            story_id=e["story_id"], wp_post_id=e["wp_post_id"], kanal=KANAL, ausloeser="person",
                            notiz=f"Felder: {', '.join(sorted(fehlend))} ({e['herkunft']})")
                client.update(e["uid"], {"meta": fehlend})
        except schalter.Gestoppt:
            e["ergebnis"] = "angehalten"
            raise
        except Exception as exc:  # noqa: BLE001 – ein Fehler stoppt den Lauf nicht
            log.warning("Bildnachweis für Entwurf %s nicht nachgetragen: %s", e["id"], exc)
            e["ergebnis"] = "fehler"
            ergebnis["fehler"] += 1
            continue
        e["ergebnis"] = "gesendet"
        e["gesendet"] = sorted(fehlend)
        ergebnis["gesendet"] += 1
    return ergebnis
