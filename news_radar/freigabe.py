"""Freigabe eines Entwurfs – ein Weg für das Cockpit (Freigeben, Sammelfreigabe, Direkt posten ohne WordPress) und den
Autopiloten (Festlegung Autopilot): Lizenz-Gate (Spezifikation Bilder 3.3), Übergang der Status-Maschine mit Stand im
selben UPDATE, Protokollzeile mit Person bzw. Agent, Fassung, Kanal und Regelfassung."""

from __future__ import annotations

from typing import Iterable

from . import lizenz
from .store import OPEN_STATES, ConflictError
from .workflow import repo


def freigeben(store, settings, row: dict, *, von: str, stand: int | None = None, nur_aus: Iterable[str] | None = None,
              ausloeser: str = "person", kanal: str | None = None, regel_fassung: str | None = None,
              notiz: str = "") -> str:
    """Offenen Entwurf freigeben, einen mit Fehler erneut freigeben. Gibt die tatsächliche Aktion zurück („freigeben“
    oder „erneut“); leer, wenn er es schon war, nicht freigebbar ist, das Lizenz-Gate sperrt oder sich der Stand bzw.
    Zustand inzwischen geändert hat."""
    aktion = "erneut" if row["status"] == "fehler" else "freigeben"
    if row["status"] not in OPEN_STATES and row["status"] != "fehler":
        return ""
    if lizenz.sperre(store, store.get_draft(row["id"]) or row, settings):  # Gate auf jedem Freigabeweg
        return ""
    try:
        store.set_status(row["id"], aktion, von=von, stand=stand, nur_aus=nur_aus)
    except ConflictError:
        return ""
    repo.aktion(store, wer=von, aktion=aktion, draft_id=row["id"], story_id=row.get("story_id"),
                fassung=repo.fassung_hash(row), kanal=kanal, regel_fassung=regel_fassung, notiz=notiz,
                ausloeser=ausloeser)
    return aktion
