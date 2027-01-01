"""Relative Zeitangaben einer Quelle in Daten umrechnen.

Ein Artikel vom 31.12. schreibt „gestern“ und „am Samstag“. Übernimmt der Beitrag das wörtlich, ist es am nächsten Tag
falsch; rechnet das Modell selbst, verrechnet es sich, und die Zahlenprüfung des Gates fände die Zahl in keiner Quelle.
Deshalb rechnet der Code: Jedes Dokument bekommt die Liste seiner relativen Angaben mit Datum (`zeitangaben`), und genau
diese Zahlen gelten im Gate als gelesen. Nur wenn die Quelle ihr Erscheinungsdatum nennt.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Berlin")
MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember")
_TAGE = {0: ("heute", "today", "tonight", "aujourd'hui", "aujourd’hui", "oggi", "இன்று"),
         -1: ("gestern", "yesterday", "hier", "ieri", "நேற்று"), -2: ("vorgestern", "avant-hier", "l'altro ieri"),
         1: ("morgen", "tomorrow", "demain", "domani", "நாளை"), 2: ("übermorgen", "après-demain", "dopodomani")}
# „hier“ heißt auf Deutsch etwas anderes; „morgen“ steht auch in „am Morgen“, „morgens“
_NUR_SPRACHE = {"hier": ("fr",), "morgen": ("de",)}
_WOCHENTAGE = (("montag", "monday", "lundi", "lunedì", "திங்கட்கிழமை"), ("dienstag", "tuesday", "mardi", "martedì", "செவ்வாய்க்கிழமை"),
               ("mittwoch", "wednesday", "mercredi", "mercoledì", "புதன்கிழமை"),
               ("donnerstag", "thursday", "jeudi", "giovedì", "வியாழக்கிழமை"),
               ("freitag", "friday", "vendredi", "venerdì", "வெள்ளிக்கிழமை"),
               ("samstag", "sonnabend", "saturday", "samedi", "sabato", "சனிக்கிழமை"),
               ("sonntag", "sunday", "dimanche", "domenica", "ஞாயிற்றுக்கிழமை"))
# Steht das Datum schon dabei („Samstag, 2. Januar“, „Saturday, January 2“, „samedi 2 janvier“), ist nichts zu rechnen
_DATUM_FOLGT = r"(?!\w)(?!,?\s*(?:den|dem|the|le|il)?\s*(?:\d|(?:" + "|".join(
    ("jan", "feb", "mar", "mär", "apr", "ma[iy]", "jun", "jul", "aug", "sep", "okt", "oct", "nov", "de[cz]")) + r")\w*\.?\s*\d))"


def datum_text(tag: date) -> str:
    return f"{tag.day}. {MONATE[tag.month - 1]} {tag.year}"


def erscheinungstag(published_at: str) -> date | None:
    try:
        zeit = datetime.fromisoformat(published_at)
    except (TypeError, ValueError):
        return None
    return (zeit.astimezone(ZONE) if zeit.tzinfo else zeit).date()


def zeitangaben(titel: str, text: str, published_at: str, sprache: str = "de") -> dict[str, str]:
    """{„gestern“: „30. Dezember 2026“, „samstag“: „26. Dezember 2026 (davor) oder 2. Januar 2027 (danach)“}."""
    tag = erscheinungstag(published_at)
    if tag is None:
        return {}
    roh = f"{titel}\n{text}"
    klein, out = roh.lower(), {}
    for abstand, worte in _TAGE.items():
        for w in worte:
            if sprache not in _NUR_SPRACHE.get(w, (sprache,)):
                continue
            # „Morgen“ groß ist die Tageszeit (am Satzanfang mehrdeutig, dann lieber nichts)
            if re.search(rf"(?<!\w)(?<!-){re.escape(w)}(?!\w)", roh if w == "morgen" else klein):
                out[w] = datum_text(tag + timedelta(days=abstand))
    for nr, worte in enumerate(_WOCHENTAGE):
        for w in worte:
            if re.search(rf"(?<!\w){w}{_DATUM_FOLGT}", klein):
                davor = tag - timedelta(days=(tag.weekday() - nr) % 7)
                out[w] = (f"{datum_text(davor)} ({'Erscheinungstag' if davor == tag else 'davor'}) oder "
                          f"{datum_text(davor + timedelta(days=7))} (danach)")
    return out


def von(doc) -> dict[str, str]:
    """Die Zeitangaben eines Dokuments; strukturierte Daten und bloße Titel aus der Suche haben keine."""
    return {} if doc.art in ("daten", "hinweis") else zeitangaben(doc.titel, doc.text, doc.published_at, doc.language)
