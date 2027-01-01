"""Zustand des Betriebs als Schlüssel und Wert (Tabelle `zustand`): Störung der Modell-API, Lebenszeichen des Workers."""

from __future__ import annotations

from datetime import datetime, timezone

from ..store import now_iso

_PULS = "worker_puls:"


def lesen(store, schluessel: str) -> str | None:
    row = store.db.execute("SELECT wert FROM zustand WHERE schluessel = ?", (schluessel,)).fetchone()
    return row[0] if row else None


def setzen(store, schluessel: str, wert: str) -> None:
    store._write("INSERT INTO zustand (schluessel, wert, gesetzt) VALUES (?,?,?) ON CONFLICT(schluessel) DO UPDATE SET "
                 "wert = excluded.wert, gesetzt = excluded.gesetzt", (schluessel, wert, now_iso()))


def loeschen(store, schluessel: str) -> bool:
    return store._write("DELETE FROM zustand WHERE schluessel = ?", (schluessel,)).rowcount == 1


def puls(store, nr: int) -> None:
    """Lebenszeichen eines Worker-Threads, höchstens alle 30 Sekunden geschrieben."""
    alt = lesen(store, f"{_PULS}{nr}")
    if alt is None or (datetime.now(timezone.utc) - datetime.fromisoformat(alt)).total_seconds() >= 30:
        setzen(store, f"{_PULS}{nr}", now_iso())


def puls_loeschen(store) -> None:
    store._write("DELETE FROM zustand WHERE substr(schluessel, 1, ?) = ?", (len(_PULS), _PULS))


def puls_alter(store, now: datetime | None = None) -> float | None:
    """Sekunden seit dem ältesten Lebenszeichen der Worker-Threads (ein hängender Thread genügt); None ohne Worker."""
    row = store.db.execute("SELECT MIN(wert) FROM zustand WHERE substr(schluessel, 1, ?) = ?",
                           (len(_PULS), _PULS)).fetchone()
    if not row or not row[0]:
        return None
    return ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(row[0])).total_seconds()
