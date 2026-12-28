"""Messwoche: Was kostet ein Beitrag, und wie viele bestehen die Regeln? (Backend-Plan 28.12.2026)

  python -m news_radar messwoche [--tage 7]   ·  Cockpit: Kosten   ·  /api/bericht: `messwoche`

Grundlage für die Entscheidung, ob Budget und Tageslimit passen und ob der Autopilot anspringen darf. Geprüft werden die
Regeln A1–A5 (Inhalt) zum Zeitpunkt des Entwurfs; Tagesgrenze, Ruhezeit und Schalter (A6, A7) sagen nichts über den Text.
Nur lesen, kein Modellaufruf.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from . import autopilot
from .workflow import repo

INHALT = ("A1", "A2", "A3", "A4", "A5")


def bericht(store, settings, tage: int = 7, jetzt: datetime | None = None) -> dict:
    jetzt = jetzt or datetime.now(timezone.utc)
    seit = (jetzt - timedelta(days=tage)).astimezone(timezone.utc).isoformat(timespec="seconds")
    kosten = repo.kosten_bericht(store, tage)
    konf = autopilot.Konfig()
    ids = [r[0] for r in store.db.execute(
        "SELECT id FROM drafts WHERE story_id IS NOT NULL AND created_at >= ? ORDER BY id", (seit,))]
    bestanden, regeln, status, offen = 0, Counter(), Counter(), []
    for draft_id in ids:
        d = store.get_draft(draft_id)
        status[d["status"]] += 1
        p = autopilot.pruefen(store, settings, d, konf, datetime.fromisoformat(d["created_at"]))
        verletzt = [k for k in INHALT if not p[k]["ok"]]
        regeln.update(verletzt)
        bestanden += not verletzt
        if verletzt:
            offen.append({"id": draft_id, "titel": d["titel"],
                          "gruende": [f"{k} {autopilot.REGELN[k]}: {p[k]['grund']}" for k in verletzt]})
    verworfen = Counter((r[0] or "ohne Grund").split(":")[0].strip()[:80] for r in store.db.execute(
        "SELECT notiz FROM stories WHERE status = 'verworfen' AND aktualisiert >= ?", (seit,)))
    je = kosten["je_entwurf_usd"]
    monat = round(je * settings.entwuerfe_tag * 30, 2) if je else None
    return {
        "tage": tage, "entwuerfe": len(ids), "bestanden": bestanden,
        "bestanden_anteil": round(bestanden / len(ids), 2) if ids else None,
        "regeln": {k: regeln[k] for k in INHALT if regeln[k]}, "nicht_bestanden": offen[-20:],
        "status": dict(status), "verworfen": dict(verworfen.most_common(8)),
        "gesamt_usd": kosten["gesamt_usd"], "je_entwurf_usd": je,
        "monat_bei_tageslimit_usd": monat, "tageslimit": settings.entwuerfe_tag,
        "budget_monat_usd": settings.budget_monat_usd,
        "budget_reicht": None if monat is None else monat <= settings.budget_monat_usd,
    }


def text(m: dict) -> list[str]:
    """Kurzfassung für die Kommandozeile."""
    if not m.get("entwuerfe"):
        return [f"Messung ({m.get('tage')} Tage): noch keine Entwürfe"]
    z = [f"Messung ({m['tage']} Tage): {m['bestanden']} von {m['entwuerfe']} Entwürfen bestehen die Regeln A1–A5"]
    if m.get("regeln"):
        z.append("  nicht bestanden: " + ", ".join(f"{k} {n}×" for k, n in m["regeln"].items()))
    if m.get("je_entwurf_usd"):
        z.append(f"  {m['je_entwurf_usd']:.3f} $ je Entwurf, bei {m['tageslimit']} am Tag rund "
                 f"{m['monat_bei_tageslimit_usd']:.2f} $ im Monat (Grenze {m['budget_monat_usd']:.2f} $"
                 + (")" if m["budget_reicht"] else ", reicht nicht)"))
    return z
