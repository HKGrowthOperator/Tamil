"""Suchprobe: Wie viele von Hand gesuchte Meldungen kennt der Radar? (Backend-Plan 28.12.2026, Ziel 18 von 20)

  python -m news_radar suchprobe <datei>   ·  Cockpit: „Gespeicherte Funde“ → Suchprobe

Je Zeile eine Adresse oder eine Überschrift (auch „Überschrift | Adresse“). Bekannt ist, was als Quelle einer Story, als
verarbeitete Meldung oder als gespeicherter Fund vorliegt. Nur lesen, kein Netz.
"""

from __future__ import annotations

import re

from .filtering import similar
from .sources import normalize_url

ZIEL = 0.9
ZEILEN_MAX = 50
ZEICHEN_MAX = 20_000
_URL = re.compile(r"https?://\S+")


def _bekannt(store) -> list[tuple[str, str, str]]:
    """(Ort, Überschrift, normalisierte Adresse) von allem, was der Radar je gesehen und behalten hat."""
    out = []
    for wo, sql in (("Story", "SELECT titel, url FROM source_documents"),
                    ("verarbeitete Meldung", "SELECT title, url FROM seen ORDER BY created_at DESC LIMIT 5000"),
                    ("gespeicherter Fund", "SELECT titel, url FROM funde")):
        for titel, url in store.db.execute(sql):
            out.append((wo, (titel or "").strip(), _norm(url)))
    return out


def _norm(url: str | None) -> str:
    try:
        return normalize_url(url or "").split("://", 1)[-1]
    except ValueError:
        return ""


def pruefen(store, text: str) -> dict:
    eintraege = [z.strip() for z in text.splitlines() if z.strip()][:ZEILEN_MAX]
    bekannt = _bekannt(store) if eintraege else []
    zeilen = []
    for eintrag in eintraege:
        treffer = _URL.search(eintrag)
        adresse = _norm(treffer.group(0)) if treffer else ""
        titel = _URL.sub("", eintrag).strip(" |\t–-")
        wo = next((w for w, _t, u in bekannt if adresse and u == adresse), "") or next(
            (w for w, t, _u in bekannt if titel and t and similar(titel, t)), "")
        zeilen.append({"eintrag": eintrag, "gefunden": bool(wo), "wo": wo})
    gefunden = sum(z["gefunden"] for z in zeilen)
    return {"zeilen": zeilen, "gesamt": len(zeilen), "gefunden": gefunden,
            "ziel_erreicht": bool(zeilen) and gefunden >= ZIEL * len(zeilen)}
