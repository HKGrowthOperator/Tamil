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
        "dauer": dauer(store, seit), "eine_quelle": eine_quelle(store, settings, seit),
        "gesamt_usd": kosten["gesamt_usd"], "je_entwurf_usd": je,
        "monat_bei_tageslimit_usd": monat, "tageslimit": settings.entwuerfe_tag,
        "budget_monat_usd": settings.budget_monat_usd,
        "budget_reicht": None if monat is None else monat <= settings.budget_monat_usd,
    }


def eine_quelle(store, settings, seit: str) -> dict:
    """Storys, die nur an der fehlenden zweiten Quelle scheiterten, und wie viele davon der Schalter RADAR_VERLAGE_ALLEIN
    gerettet hätte. Grundlage für die offene Entscheidung, ob Sender und Regionalzeitungen allein reichen sollen."""
    from .agents import factcheck

    sender = settings.beleg_listen.get("allein", [])
    zeitungen = sender + settings.beleg_listen.get("zeitungen", [])
    gesamt, an, mit_zeitungen, beispiele = 0, 0, 0, []
    for sid, titel, kategorie in store.db.execute(
            "SELECT id, titel, kategorie FROM stories WHERE status = 'verworfen' AND typ != 'kino' AND aktualisiert >= ? AND "
            "(notiz LIKE 'Ohne Beleg verworfen%' OR notiz LIKE 'Zweite KI: verworfen%') ORDER BY id DESC LIMIT 500", (seit,)).fetchall():
        docs = repo.dokumente(store, sid)
        artikel = [d for d in docs if d.art == "volltext" and d.text.strip()]
        if not artikel or factcheck.kann_bestaetigen(docs):
            continue
        gesamt += 1
        heikel = factcheck.sensibel_treffer(f"{titel} " + " ".join(d.text for d in artikel), kategorie or "")
        an += factcheck.kann_bestaetigen(artikel, sender)
        mit_zeitungen += factcheck.kann_bestaetigen(artikel, sender if heikel else zeitungen)
        if len(beispiele) < 10:
            beispiele.append({"titel": titel, "quelle": artikel[0].publisher, "url": artikel[0].url})
    return {"gesamt": gesamt, "mit_sendern": an, "mit_zeitungen": mit_zeitungen, "beispiele": beispiele}


ZIEL_MIN = 5  # vom Fund zum fertigen Entwurf


def _median(werte: list[float]) -> float | None:
    werte = sorted(werte)
    n = len(werte)
    return None if not n else round((werte[(n - 1) // 2] + werte[n // 2]) / 2, 1)


def dauer(store, seit: str) -> dict:
    """Wie schnell wird aus einem Fund ein Entwurf? Minuten vom Anlegen der Story (Scan) bis zum Entwurf, und wie viel
    davon auf die einzelnen Rollen entfällt. Ohne Kino (Vorlage) und Nachträge (Agent-Modus)."""
    minuten = [max(0.0, (datetime.fromisoformat(r[1]) - datetime.fromisoformat(r[0])).total_seconds() / 60)
               for r in store.db.execute(
                   "SELECT s.erstellt, MIN(d.created_at) FROM drafts d JOIN stories s ON s.id = d.story_id "
                   "WHERE s.typ NOT IN ('kino', 'dossier') AND s.herkunft != 'nachtrag' AND s.erstellt >= ? GROUP BY s.id "
                   "HAVING EXISTS (SELECT 1 FROM agent_usage u WHERE u.story_id = s.id AND u.provider = 'anthropic')",
                   (seit,))]
    rollen: dict[str, list[float]] = {}
    for rolle, ms in store.db.execute("SELECT rolle, latenz_ms FROM agent_usage WHERE ts >= ? AND status = 'ok' "
                                      "AND latenz_ms > 0 AND provider = 'anthropic'", (seit,)):
        rollen.setdefault(rolle, []).append(ms / 1000)
    return {"anzahl": len(minuten), "median_min": _median(minuten),
            "laengste_min": round(max(minuten), 1) if minuten else None, "ziel_min": ZIEL_MIN,
            "im_ziel": sum(1 for m in minuten if m <= ZIEL_MIN),
            "rollen_s": dict(sorted(((k, _median(v)) for k, v in rollen.items()), key=lambda x: -x[1]))}


def text(m: dict) -> list[str]:
    """Kurzfassung für die Kommandozeile."""
    e = m.get("eine_quelle") or {}
    einzeln = [f"  {e['gesamt']} Storys scheiterten nur an der zweiten Quelle; RADAR_VERLAGE_ALLEIN=an hätte {e['mit_sendern']} "
               f"zugelassen, =zeitungen {e['mit_zeitungen']}"] if e.get("gesamt") else []
    if not m.get("entwuerfe"):
        return [f"Messung ({m.get('tage')} Tage): noch keine Entwürfe", *einzeln]
    z = [f"Messung ({m['tage']} Tage): {m['bestanden']} von {m['entwuerfe']} Entwürfen bestehen die Regeln A1–A5"]
    if m.get("regeln"):
        z.append("  nicht bestanden: " + ", ".join(f"{k} {n}×" for k, n in m["regeln"].items()))
    if m.get("je_entwurf_usd"):
        z.append(f"  {m['je_entwurf_usd']:.3f} $ je Entwurf, bei {m['tageslimit']} am Tag rund "
                 f"{m['monat_bei_tageslimit_usd']:.2f} $ im Monat (Grenze {m['budget_monat_usd']:.2f} $"
                 + (")" if m["budget_reicht"] else ", reicht nicht)"))
    d = m.get("dauer") or {}
    if d.get("anzahl"):
        z.append(f"  vom Fund zum Entwurf: Mitte {d['median_min']:.1f} Min., längste {d['laengste_min']:.1f} Min., "
                 f"{d['im_ziel']} von {d['anzahl']} in höchstens {d['ziel_min']} Min.; "
                 + ", ".join(f"{k} {v:.0f} s" for k, v in list(d["rollen_s"].items())[:5]))
    return z + einzeln
