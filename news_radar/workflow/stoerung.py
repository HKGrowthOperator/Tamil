"""Störung der Modell-API: ein Fehler des Kontos oder des Anbieters ist kein Fehler der Story.

Ohne diese Unterscheidung verbraucht ein leeres Guthaben, ein ungültiger Schlüssel oder ein Ausfall des Anbieters in
sechs Minuten alle drei Versuche jedes wartenden Jobs: Die Storys enden auf „fehler“ und kommen auch nach dem Aufladen
nicht wieder. Stattdessen pausieren hier alle bezahlten Schritte gemeinsam, der Versuch zählt nicht, und nach der Pause
probiert ein einziger Job, ob es wieder geht.

  zugang      Schlüssel ungültig, Guthaben leer, Limit des Kontos erreicht, Modellname falsch → ein Mensch muss ran;
              ebenso, wenn die API die Anfragen mehrerer Storys nacheinander als ungültig ablehnt (reihenweise())
  ueberlast   Anbieter überlastet oder nicht erreichbar → löst sich meist von selbst

Der Stand liegt in `zustand` (Schlüssel „api_stoerung“), damit Worker, Scan, Cockpit und Wächter denselben sehen.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from . import zustand

SCHLUESSEL = "api_stoerung"
PAUSE_ZUGANG = 600  # nach dem Aufladen geht es spätestens nach zehn Minuten von selbst weiter
PAUSE_UEBERLAST = (60, 120, 300, 600)
MAX_UEBERLAST_JE_JOB = 8  # danach zählt der Fehler dem Job an, wenn andere Aufgaben inzwischen durchkamen: eine
MAX_UEBERLAST_AUSFALL = 60  # Anfrage, an der die API immer scheitert, endet. Kam niemand durch (Ausfall), erst nach 10 h
VORTRITT = 45  # Sekunden, die der gescheiterte Job nach der Pause wartet: erst probiert es ein anderer
REIHE = 3
_KONTO = ("credit balance", "usage limit", "billing", "spend limit", "purchase credits")


class ApiStoerung(Exception):
    """Der Aufruf scheitert am Konto oder am Anbieter; der Job wartet, ohne einen Versuch zu verlieren."""

    def __init__(self, art: str, text: str, bis: str = ""):
        super().__init__(text)
        self.art, self.bis = art, bis


def einordnen(exc: Exception) -> str:
    """„zugang“, „ueberlast“ oder „“ (Fehler dieser einen Anfrage). Ohne Import des SDK: Status und Klassenname. Eine
    Zeitüberschreitung gehört zur Anfrage (zu viel Text), nicht zum Anbieter."""
    status = getattr(exc, "status_code", None)
    namen = {k.__name__ for k in type(exc).__mro__}
    if status in (401, 402, 403, 404):
        return "zugang"
    if status == 400 and any(k in str(exc).lower() for k in _KONTO):
        return "zugang"
    if status == 429 or (isinstance(status, int) and status >= 500):
        return "ueberlast"
    if "APIConnectionError" in namen and "APITimeoutError" not in namen:
        return "ueberlast"
    return ""


def liegt_am_job(store, job_id: int | None) -> bool:
    """Scheitert nur diese Aufgabe an „überlastet“, während andere durchkommen? Bei einem echten Ausfall probiert nach
    jeder Pause ein Job für alle; dessen Fehlversuche sagen nichts über ihn (Zeitraffer 01.01.2027: nach gut einer
    Stunde Ausfall endete so die oberste Story)."""
    if job_id is None:
        return False
    fehler = [r[0] for r in store.db.execute(
        "SELECT id FROM agent_usage WHERE job_id = ? AND status = 'fehler' ORDER BY id", (job_id,))]
    if len(fehler) <= MAX_UEBERLAST_JE_JOB:
        return False
    if len(fehler) > MAX_UEBERLAST_AUSFALL:
        return True
    return store.db.execute("SELECT 1 FROM agent_usage WHERE provider = 'anthropic' AND status = 'ok' AND id > ? "
                            "AND job_id IS NOT ? LIMIT 1", (fehler[-MAX_UEBERLAST_JE_JOB - 1], job_id)).fetchone() is not None


def reihenweise(store, exc: Exception) -> bool:
    """Lehnt die API gerade jede Anfrage als ungültig ab (400), nicht nur diese eine? Dann liegt es am Radar oder an
    einer Änderung beim Anbieter, und weiterzumachen würde alle wartenden Storys verbrauchen. Maß: die letzten
    REIHE Aufrufe, diesen eingeschlossen, endeten alle so und gehörten zu mindestens zwei Aufgaben."""
    if getattr(exc, "status_code", None) != 400:
        return False
    letzte = store.db.execute("SELECT status, fehler, job_id FROM agent_usage WHERE provider = 'anthropic' "
                              "ORDER BY id DESC LIMIT ?", (REIHE,)).fetchall()
    return (len(letzte) == REIHE and all(s == "fehler" and (f or "").startswith(type(exc).__name__) for s, f, _ in letzte)
            and len({j for *_, j in letzte}) > 1)


def stand(store) -> dict | None:
    """Die laufende Störung {art, text, seit, zahl, bis} oder None."""
    wert = zustand.lesen(store, SCHLUESSEL)
    return json.loads(wert) if wert else None


def pausiert(store, now: datetime | None = None) -> dict | None:
    """Die Störung, solange ihre Pause läuft. Danach None: der nächste Aufruf probiert es."""
    s = stand(store)
    now = now or datetime.now(timezone.utc)
    return s if s and datetime.fromisoformat(s["bis"]) > now else None


def pause_beenden(store, now: datetime | None = None) -> None:
    """Die Pause vorzeitig beenden, ohne die Störung zu vergessen: erst ein gelungener Aufruf hebt sie auf."""
    s = stand(store)
    if s:
        s["bis"] = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
        zustand.setzen(store, SCHLUESSEL, json.dumps(s, ensure_ascii=False))


def melden(store, art: str, text: str, now: datetime | None = None) -> dict:
    """Störung eintragen oder verlängern. Zwei Worker, die gleichzeitig scheitern, zählen einmal (die Pause läuft)."""
    now = now or datetime.now(timezone.utc)
    alt = stand(store)
    if alt and alt["art"] == art and datetime.fromisoformat(alt["bis"]) > now:
        return alt
    zahl = alt["zahl"] + 1 if alt else 1
    pause = PAUSE_ZUGANG if art == "zugang" else PAUSE_UEBERLAST[min(zahl, len(PAUSE_UEBERLAST)) - 1]
    neu = {"art": art, "text": text[:300], "seit": alt["seit"] if alt else now.isoformat(timespec="seconds"),
           "zahl": zahl, "bis": (now + timedelta(seconds=pause)).isoformat(timespec="seconds")}
    zustand.setzen(store, SCHLUESSEL, json.dumps(neu, ensure_ascii=False))
    if alt is None:
        store.event("api_stoerung", art=art, text=neu["text"])
    return neu


def behoben(store) -> bool:
    """Nach einem gelungenen Aufruf: Störung schließen."""
    if stand(store) is None:
        return False
    weg = zustand.loeschen(store, SCHLUESSEL)
    if weg:
        store.event("api_stoerung_behoben")
    return weg
