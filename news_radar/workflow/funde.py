"""Fundspeicher und Altersgrenze: kein Fund geht am Tageslimit verloren, und nichts Veraltetes wird geschrieben.

- merken: Meldungen, die wegen des Tageslimits (oder ohne Urteil zur Grauzone) keine Story wurden, liegen in `funde` und
  kommen an einem Tag mit freiem Platz wieder in den Scan. Zu alte bleiben mit Status „abgelaufen“ gespeichert.
- aussortieren: wartende Storys, deren jüngste Quelle älter ist als `story_max_alter_stunden`, werden mit Grund verworfen,
  bevor ein bezahlter Aufruf läuft. Entwürfe, Nachträge, Kino, Dossiers und von Hand ergänzte Storys bleiben unberührt.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from ..config import Settings
from ..sources import NewsItem
from ..store import now_iso
from . import repo

WARTEND = ("neu", "recherche", "recherche_erforderlich")  # Status vor dem Schreiben
_FELDER = ("title", "url", "summary", "source", "image_url", "language", "score", "category_hint", "kind", "dach_score",
           "ort", "facts", "fingerprint", "uid_override", "verlag_url")


def _zeit(wert: str) -> datetime | None:
    try:
        t = datetime.fromisoformat(wert)
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


# ---- Fundspeicher -------------------------------------------------------------------------------

def _als_dict(item: NewsItem) -> dict:
    d = {k: getattr(item, k) for k in _FELDER}
    d["published"] = item.published.isoformat()
    d["source_published"] = item.source_published.isoformat() if item.source_published else ""
    d["signal"] = getattr(item, "signal", None)
    d["related"] = [_als_dict(r) for r in item.related]
    return d


def _als_item(d: dict) -> NewsItem:
    item = NewsItem(**{k: d[k] for k in _FELDER if k in d}, published=_zeit(d["published"]),
                    source_published=_zeit(d["source_published"]), related=[_als_item(r) for r in d["related"]])
    if d.get("signal"):
        item.signal = d["signal"]
    return item


def merken(store, item: NewsItem, art: str = "tageslimit") -> bool:
    """Fund ablegen; False, wenn er schon gespeichert ist. Kino läuft ohne Tageslimit und wird nie abgelegt."""
    if item.kind == "kino":
        return False
    ts = now_iso()
    return store._write(
        "INSERT OR IGNORE INTO funde (uid, art, titel, url, quelle, kind, veroeffentlicht, meldung, erstellt, aktualisiert) "
        "VALUES (?,?,?,?,?,?,?,?,?,?)",
        (item.uid, art, item.title, item.url, item.source, item.kind,
         (item.source_published or item.published).astimezone(timezone.utc).isoformat(timespec="seconds"),
         json.dumps(_als_dict(item), ensure_ascii=False, default=str), ts, ts)).rowcount == 1


def abgleichen(store, s: Settings, now: datetime) -> None:
    """Inzwischen verarbeitete Funde schließen und zu alte als „abgelaufen“ kennzeichnen (gelöscht wird nichts)."""
    ts = now_iso()
    store._write("UPDATE funde SET status = 'erledigt', aktualisiert = ? WHERE status = 'offen' "
                 "AND uid IN (SELECT uid FROM seen)", (ts,))
    news = (now - timedelta(hours=s.story_max_alter_stunden or s.max_age_hours)).astimezone(timezone.utc)
    termin = (now - timedelta(days=s.event_max_alter_tage)).astimezone(timezone.utc)
    store._write("UPDATE funde SET status = 'abgelaufen', aktualisiert = ? WHERE status = 'offen' AND "
                 "((kind = 'news' AND veroeffentlicht < ?) OR (kind != 'news' AND erstellt < ?))",
                 (ts, news.isoformat(timespec="seconds"), termin.isoformat(timespec="seconds")))


def offene(store) -> dict[str, tuple[str, NewsItem]]:
    """uid → (art, Meldung) aller Funde, die noch auf einen Platz warten."""
    return {r[0]: (r[1], _als_item(json.loads(r[2])))
            for r in store.db.execute("SELECT uid, art, meldung FROM funde WHERE status = 'offen'")}


def zaehlen(store) -> dict[str, int]:
    out = {"offen": 0, "erledigt": 0, "abgelaufen": 0}
    out.update((r[0], r[1]) for r in store.db.execute("SELECT status, COUNT(*) FROM funde GROUP BY status"))
    return out


def liste(store, status: str | None = None, limit: int = 200) -> list[dict]:
    """Für das Cockpit: gespeicherte Funde, jüngste zuerst (ohne den Meldungstext)."""
    wo, params = ("WHERE status = ? ", (status,)) if status else ("", ())
    return [dict(r) for r in store.db.execute(
        f"SELECT uid, art, status, titel, url, quelle, kind, veroeffentlicht, erstellt FROM funde {wo}"
        "ORDER BY veroeffentlicht DESC, uid LIMIT ?", (*params, limit))]


# ---- Altersgrenze -------------------------------------------------------------------------------

def veraltet_grund(store, s: Settings, story: dict, now: datetime) -> str:
    """Grund, wenn eine Nachricht zu alt zum Schreiben ist, sonst leer. Es zählt die jüngste Quelle: Ein neuer Bericht
    hält die Story aktuell. Ohne Datum gilt der Tag, an dem die Story angelegt wurde."""
    if not s.story_max_alter_stunden or story["typ"] != "news" or story.get("herkunft") == "nachtrag":
        return ""
    if story["status"] not in WARTEND:
        return ""
    docs = repo.dokumente(store, story["id"])
    if any(d.quelle == "Redaktion" for d in docs):  # ein Mensch wollte diese Story ausdrücklich
        return ""
    # Meldung aus dem Scan, deren Quelle kein Datum nennt: Es zählt der Tag, an dem sie auftauchte
    zeiten = [t for t in (_zeit(d.published_at or (d.retrieved_at if d.uid else "")) for d in docs) if t]
    juengste = max(zeiten) if zeiten else _zeit(story["erstellt"])
    if juengste is None or juengste >= now - timedelta(hours=s.story_max_alter_stunden):
        return ""
    return f"Veraltet: jüngste Quelle vom {juengste:%d.%m.%Y}, Grenze {s.story_max_alter_stunden} Stunden"


def _verwerfen(store, story: dict, grund: str) -> bool:
    """Story und wartende Jobs in einer Transaktion schließen; nicht, wenn gerade ein Job läuft oder ein Entwurf da ist."""
    ts = now_iso()
    with store.lock:
        cur = store.db.execute(
            f"UPDATE stories SET status = 'verworfen', notiz = ?, aktualisiert = ? WHERE id = ? "
            f"AND status IN ({','.join('?' * len(WARTEND))}) "
            "AND NOT EXISTS (SELECT 1 FROM workflow_jobs j WHERE j.story_id = stories.id AND j.status = 'laeuft') "
            "AND NOT EXISTS (SELECT 1 FROM drafts d WHERE d.story_id = stories.id)",
            (grund, ts, story["id"], *WARTEND))
        if cur.rowcount == 1:
            store.db.execute("UPDATE workflow_jobs SET status = 'fertig', fehler = ?, aktualisiert = ? "
                             "WHERE story_id = ? AND status IN ('offen', 'wartet_budget')", (grund, ts, story["id"]))
        store.db.commit()
    if cur.rowcount != 1:
        return False
    store.event("verworfen", story=story["id"], titel=story["titel"], grund=grund)
    return True


def aussortieren(store, s: Settings, now: datetime, termin_vorbei) -> int:
    """Wartende Storys durchgehen und Veraltetes schließen. `termin_vorbei(story, docs)` liefert das Datum eines
    vergangenen Termins (orchestrator.termin_vorbei)."""
    marken = ",".join("?" * len(WARTEND))
    n = 0
    for story in [dict(r) for r in store.db.execute(
            f"SELECT * FROM stories WHERE status IN ({marken}) AND typ IN ('news', 'event') AND herkunft != 'nachtrag'",
            WARTEND)]:
        grund = veraltet_grund(store, s, story, now)
        if story["typ"] == "event":
            vorbei = termin_vorbei(story, repo.dokumente(store, story["id"]))
            grund = f"Termin vom {vorbei} liegt zurück" if vorbei else ""
        if grund and _verwerfen(store, story, grund):
            n += 1
    return n
