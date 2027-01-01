"""Deutsche Datumsangaben aus Webseiten parsen – klein und vorhersehbar statt dateparser."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")

MONTHS = {
    "januar": 1, "jan": 1, "februar": 2, "feb": 2, "märz": 3, "maerz": 3, "mär": 3, "mar": 3, "april": 4, "apr": 4,
    "mai": 5, "juni": 6, "jun": 6, "juli": 7, "jul": 7, "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
    "oktober": 10, "okt": 10, "oct": 10, "november": 11, "nov": 11, "dezember": 12, "dez": 12, "dec": 12,
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7, "october": 10, "december": 12,
    # Österreich, Romandie und Tessin
    "jänner": 1, "jän": 1, "feber": 2,
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
    "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
    "settembre": 9, "ottobre": 10, "dicembre": 12,
    # tamilische Monatsnamen (Schreibweisen aus Sri Lanka und Indien), wie sie Swiss Tamil Info & Co. verwenden
    "ஜனவரி": 1, "பெப்ரவரி": 2, "பிப்ரவரி": 2, "மார்ச்": 3, "ஏப்ரல்": 4, "மே": 5, "ஜூன்": 6, "ஜூலை": 7,
    "ஆகஸ்ட்": 8, "ஓகஸ்ட்": 8, "ஆகஸ்டு": 8, "செப்டம்பர்": 9, "ஒக்டோபர்": 10, "அக்டோபர்": 10, "நவம்பர்": 11,
    "டிசம்பர்": 12,
}
# „2 Augen“ ist kein August; „20 may attend“ ist kein Mai (der englische Monat steht immer groß)
MONTH_RE = ("(?:" + "|".join("(?-i:May|MAY)" if m == "may" else m for m in sorted(MONTHS, key=len, reverse=True))
            + ")(?![a-zäöüß])")
# „18:30“, „18.30 Uhr“, „18 Uhr“, „18h“, „18h30“; kein Teil eines Datums („02.01.2027“)
_TIME_RE = re.compile(r"(?<![\d.])(\d{1,2})(?:[:.](\d{2})(?![\d.]*\d)(?:\s*uhr)?|\s*h\s?(\d{2})(?!\d)|\s*(?:uhr|h)\b)", re.I)
_BEGINN_RE = re.compile(r"\b(?:beginn|start|anfang|begin|show)\w*\W{0,3}(?:(?:um|ab|at)\s+)?$", re.I)
_EINLASS_RE = re.compile(r"\b(?:einlass|türöffnung|saalöffnung|doors?(?:\s+open)?|kassenöffnung)\w*\W{0,3}(?:(?:um|ab|at)\s+)?$", re.I)
_ABENDS_RE = re.compile(r"\s*(?:abends|nachmittags)\b", re.I)
# 12-Stunden-Uhrzeit: „6:00 p.m.“, „6:30 P.M.“, „6 pm“, „10 AM“. Ohne Punkte nur „pm“, „AM“, „PM“ – das kleine
# „am“ ist im Deutschen eine Präposition („10:30 am Bahnhof“) und bleibt außen vor. Spanne ohne Doppelpunkt
# („6–9 pm“): Beginn ist die erste Stunde mit dem gemeinsamen Zusatz; über Mittag („11–1 pm“) am Vormittag.
_AMPM_RE = re.compile(r"(?<![\d:.])(?:(\d{1,2})\s*[–—-]\s*)?(\d{1,2})(?:[:.](\d{2}))?\s*"
                      r"(?:([aApP])\.\s?[mM]\.?|(AM|PM|pm)(?![A-Za-z]))")
# Zahl vor dem Bindestrich gehört zu solch einem Wort („Saal 2 – 6 pm“, „Tag 1 - 6 pm“): keine Spanne
_NUMMERN_WORT_RE = re.compile(r"\b(?:saal|tag|day|halle|hall|raum|room|zimmer|nr|no|bühne|stage|gate|tor|platz|"
                              r"gleis|block|haus|teil|runde|level|ebene|stock|eingang|sektor|court|feld)\.?\s*$", re.I)


# Spanne mit Doppelpunkt und gemeinsamem Zusatz am Ende („6:00 – 9:30 p.m.“): die erste Zeit direkt vor dem Treffer
_SPANNE_VOR_RE = re.compile(r"(?<![\d:.])(\d{1,2})[:.](\d{2})\s*[–—-]\s*$")


def _spanne_anfang(anfang: int, anfang_min: int, ende: int, minuten: int, nachmittag: bool,
                   mitternacht: bool = True) -> tuple[int, int] | None:
    """Beginn einer Spanne, deren Zusatz nur am Ende steht („6–9 pm“, „6:30 – 9:30 p.m.“), im 24-Stunden-Format;
    None, wenn die erste Zahl keine 12-Stunden-Zeit sein kann oder der Beginn nicht vor dem Ende liegt.
    `mitternacht=False`: keine Abend-Annahme „bis 12 pm = bis Mitternacht“ (Spannen mit Doppelpunkt)."""
    if not 1 <= anfang <= 12 or anfang_min > 59:
        return None
    ende24 = ende % 12 + (12 if nachmittag else 0)
    # „6–12 pm“: Abend bis Mitternacht; „11–1 pm“, „10–12 pm“: Vormittag (bei Ende 12 erst ab 9 Uhr).
    # „12:30 pm“ ist immer Mittag, nie Mitternacht.
    bis_mitternacht = mitternacht and nachmittag and ende == 12 and minuten == 0 and anfang < 9
    vormittag = nachmittag and anfang % 12 > ende % 12 and not bis_mitternacht
    anfang24 = anfang % 12 + (12 if nachmittag and not vormittag else 0)
    ende_spanne = 24 if bis_mitternacht else ende24
    if anfang24 * 60 + anfang_min < ende_spanne * 60 + minuten and ende_spanne - anfang24 <= 12:  # Beginn vor Ende
        return anfang24, anfang_min
    return None


def _ampm_zeit(ap: re.Match, davor: str) -> tuple[int, int] | None:
    """(Stunde, Minute) im 24-Stunden-Format aus einem _AMPM_RE-Treffer; None, wenn ungültig. Steht direkt davor eine
    Zeit mit Doppelpunkt und Strich („6:00 – 9:30 p.m.“), gilt der Zusatz auch für sie und sie ist der Beginn."""
    nachmittag = (ap.group(4) or ap.group(5)).lower().startswith("p")
    ende, minuten = int(ap.group(2)), int(ap.group(3) or 0)
    if not 1 <= ende <= 12 or minuten > 59:
        return None
    if ap.group(1) and not _NUMMERN_WORT_RE.search(davor):
        if beginn := _spanne_anfang(int(ap.group(1)), 0, ende, minuten, nachmittag):
            return beginn
    elif not ap.group(1) and (sp := _SPANNE_VOR_RE.search(davor)):
        # None: die erste Zeit gilt für sich, z. B. „18:00 – 9:30 p.m.“
        return _spanne_anfang(int(sp.group(1)), int(sp.group(2)), ende, minuten, nachmittag, mitternacht=False)
    return ende % 12 + (12 if nachmittag else 0), minuten


_ISO_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?")
_NUMERIC_RE = re.compile(r"(?<!\d)(\d{1,2})(?:\.(\d{1,2})\.(?=\d)|/(\d{1,2})/(?=20\d\d))(\d{4}|\d{2})(?!\d)")
_NUMERIC_NOYEAR_RE = re.compile(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(?!\d)")
_DAY_MONTH_RE = re.compile(rf"(?<!\d)(\d{{1,2}})(?:\.|st\b|nd\b|rd\b|th\b|er\b)?\s*(?:of\s+)?({MONTH_RE})\.?,?\s*(\d{{4}})?", re.I)
# „Nov 7“, aber weder „Mai 2027“ noch eine Uhrzeit hinter dem Monat („16. Januar 18 Uhr“, „18h30“, „18:30“)
_MONTH_DAY_RE = re.compile(rf"\b({MONTH_RE})\.?\s+(\d{{1,2}})(?!\d|[:.]\d|\s*(?:uhr|h\d{{0,2}}|[ap]\.?m)\b)"
                           rf"(?:st\b|nd\b|rd\b|th\b)?(?:\s*,?\s*(\d{{4}}))?", re.I)
# Erster Tag einer Spanne direkt vor dem gefundenen Datum: „16./17. Januar“, „16.–18. April“, „16. bis 18.04.2027“
_SPANNE_TAG_RE = re.compile(r"(?<![\d.:])(\d{1,2})\.?\s*(?:/|–|—|-|\+|&|bis|und|au)\s*$", re.I)
_MORGEN_RE = re.compile(r"(?<!guten )(?<!am )(?<!jeden )(?<!frühen )\bmorgen\b", re.I)


def _erster_tag(davor: str, tag: int) -> int | None:
    """Der erste Tag, wenn das Datum mit `tag` das Ende einer Spanne im selben Monat ist."""
    m = _SPANNE_TAG_RE.search(davor)
    if not m or _NUMMERN_WORT_RE.search(davor[:m.start()]):  # „Halle 4 – 17. Januar“: die Nummer gehört zur Halle
        return None
    return int(m.group(1)) if 1 <= int(m.group(1)) < tag else None


_STRICH = r"\s*(?:–|—|-|/|\+|&|\b(?:bis|und|to|au|al)\b)\s*(?:[^\W\d]{2,10}\.?,?\s+)??"
_TM = rf"\d{{1,2}}\.(?:\d{{1,2}}\.|\s*{MONTH_RE}\.?)"
_MT = rf"\b{MONTH_RE}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?"
_JAHR_AM_ENDE_RE = re.compile(rf"(?<![\d.])(?:({_TM})({_STRICH}{_TM}\s*)|({_MT})({_STRICH}{_MT},?\s*))(20\d\d)(?!\d)", re.I)
_MONAT_SPANNE_RE = re.compile(rf"\b({MONTH_RE}\.?)\s+(\d{{1,2}})(?:st|nd|rd|th)?\s*[–—-]\s*(\d{{1,2}})(?:st|nd|rd|th)?,?\s*(20\d\d)(?!\d)", re.I)


def _monat(teil: str) -> int:
    m = re.search(MONTH_RE, teil, re.I)
    return MONTHS[m.group(0).lower()] if m else int(teil.split(".")[1])


def _jahr_ergaenzen(text: str) -> str:
    """Steht das Jahr nur am Ende einer Spanne, gilt es auch für ihren Anfang: „16.01. – 17.01.2027“, „30. Dezember bis
    2. Januar 2028“ (dann das Jahr davor), „January 16 – 18, 2027“."""
    def einsetzen(m: re.Match) -> str:
        anfang, rest = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        ende = re.search(_TM if m.group(1) else _MT, rest, re.I)
        jahr = int(m.group(5)) - (_monat(anfang) > _monat(ende.group(0)))
        return f"{anfang}{'' if re.search(r'[.]$', anfang) and anfang[-2].isdigit() else ' '}{jahr}{rest}{m.group(5)}"

    text = _MONAT_SPANNE_RE.sub(r"\1 \2, \4 – \1 \3, \4", text)
    return _JAHR_AM_ENDE_RE.sub(einsetzen, text)


def _ohne_daten(text: str) -> str:
    """Text ohne weitere Datumsangaben, damit „– 02.01.2027“ nicht als Uhrzeit 02:01 gelesen wird."""
    for muster in (_ISO_RE, _NUMERIC_RE, _NUMERIC_NOYEAR_RE):
        text = muster.sub(lambda m: " " * len(m.group(0)), text)
    return text


UHRZEIT_NAH = 250  # Zeichen nach dem Datum: eine Uhrzeit weiter hinten gehört zu etwas anderem


def _beginn_zeit(text: str) -> tuple[re.Match | None, int, int]:
    """Die Uhrzeit des Beginns: ausdrücklich „Beginn“, sonst die erste, die kein Einlass ist, sonst die erste."""
    treffer = []
    for m in _TIME_RE.finditer(text):
        stunde, minute = int(m.group(1)), int(m.group(2) or m.group(3) or 0)
        if _ABENDS_RE.match(text, m.end()) and stunde < 12:
            stunde += 12
        davor = text[:m.start()]
        rang = 0 if _BEGINN_RE.search(davor) else 2 if _EINLASS_RE.search(davor) else 1
        treffer.append((rang, m.start(), m, stunde, minute))
    if not treffer:
        return None, 0, 0
    _, _, m, stunde, minute = min(treffer, key=lambda t: t[:2])
    return m, stunde, minute


def _year_for(month: int, day: int, now: date) -> int:
    """Ohne Jahresangabe: das nächste Datum in der Zukunft (max. 2 Monate zurück)."""
    year = now.year
    try:
        candidate = date(year, month, day)
    except ValueError:
        return year
    if candidate < now - timedelta(days=60):
        return year + 1
    try:  # Anfang Januar liegt „30. Dezember“ hinter uns, nicht elf Monate vor uns
        return year - 1 if date(year - 1, month, day) >= now - timedelta(days=60) else year
    except ValueError:
        return year


def parse_de_datetime(text: str, now: datetime | None = None) -> datetime | None:
    """„Sa, 7.11.2026 19:30“, „7. November 2026“, „Okt 17“, „07.11.26“, ISO, heute/morgen → datetime (Europe/Berlin)."""
    return parse_de_termin(text, now)[0]


def parse_de_termin(text: str, now: datetime | None = None) -> tuple[datetime | None, bool]:
    """Wie parse_de_datetime, dazu, ob der Text eine Uhrzeit nennt (sonst steht 00:00 nur als Platzhalter)."""
    if not text:
        return None, False
    now = now or datetime.now(TZ)
    today = now.date()
    t = _jahr_ergaenzen(text.strip())
    low = t.lower()
    day = month = year = None

    if m := _ISO_RE.search(t):
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        hour, minute = (int(m.group(4)), int(m.group(5))) if m.group(4) else (0, 0)
        try:
            if m.group(6):  # mit Versatz: in Ortszeit umrechnen
                versatz = m.group(6).replace("Z", "+00:00")
                return datetime.fromisoformat(f"{m.group(0)[:10]}T{hour:02}:{minute:02}{versatz}").astimezone(TZ), True
            return datetime(year, month, day, hour, minute, tzinfo=TZ), bool(m.group(4))
        except ValueError:
            return None, False
    # Ein genanntes Datum geht vor „heute“ und „morgen“; von mehreren gilt das erste im Text
    if m := min((x for x in (r.search(t) for r in (_NUMERIC_RE, _DAY_MONTH_RE, _MONTH_DAY_RE)) if x),
                key=lambda x: x.start(), default=None) or _NUMERIC_NOYEAR_RE.search(t):
        if m.re is _NUMERIC_RE:
            day, month, year = int(m.group(1)), int(m.group(2) or m.group(3)), int(m.group(4))
            year += 2000 if year < 100 else 0
        elif m.re is _NUMERIC_NOYEAR_RE:
            day, month = int(m.group(1)), int(m.group(2))
        elif m.re is _DAY_MONTH_RE:
            day, month = int(m.group(1)), MONTHS[m.group(2).lower()]
            year = int(m.group(3)) if m.group(3) else None
        else:
            month, day = MONTHS[m.group(1).lower()], int(m.group(2))
            year = int(m.group(3)) if m.group(3) else None
        if m.re is not _MONTH_DAY_RE:
            day = _erster_tag(t[:m.start()], day) or day
        year = year or _year_for(month, day, today)
    elif "übermorgen" in low:
        d = today + timedelta(days=2)
        day, month, year = d.day, d.month, d.year
    elif _MORGEN_RE.search(low):
        d = today + timedelta(days=1)
        day, month, year = d.day, d.month, d.year
    elif re.search(r"\bheute\b", low):
        day, month, year = today.day, today.month, today.year
    if day is None:
        return None, False

    hour = minute = 0
    hat_zeit = False
    # Uhrzeit nur nach dem Datum suchen, damit „7.11.“ nicht als 7:11 gelesen wird
    tail = _ohne_daten((t[m.end():] if m else t)[:UHRZEIT_NAH])
    tm, tm_stunde, tm_minute = _beginn_zeit(tail)
    ap = _AMPM_RE.search(tail)
    # 12-Stunden-Zeit, wenn sie zuerst kommt oder die erste Zeit als Beginn ihrer Spanne mitliest („6:00 – 9:30 p.m.“)
    spanne = bool(ap and tm and ap.start() > tm.start() and not ap.group(1)
                  and (sp := _SPANNE_VOR_RE.search(tail[:ap.start()])) and sp.start() == tm.start())
    zwoelf = _ampm_zeit(ap, tail[:ap.start()]) if ap and (tm is None or ap.start() <= tm.start() or spanne) else None
    if zwoelf:
        hour, minute = zwoelf
        hat_zeit = True
    elif tm:
        hour, minute = tm_stunde, tm_minute
        hat_zeit = True
        if hour > 23 or minute > 59:
            hour = minute = 0
            hat_zeit = False
    try:
        return datetime(year, month, day, hour, minute, tzinfo=TZ), hat_zeit
    except ValueError:
        return None, False


def parse_de_date(text: str, now: datetime | None = None) -> date | None:
    dt = parse_de_datetime(text, now)
    return dt.date() if dt else None


_SPANNE_RE = re.compile(r"\d\.?\s*(?:/|–|—|-|\+|&)\s*(?:[^\W\d]{2,12}\.?,?\s*)?\d|\b(?:bis|und|to|au)\b", re.I)


def letzter_tag(text: str, now: datetime | None = None) -> date | None:
    """Letzter Tag eines mehrtägigen Termins aus einer kurzen Datumszeile („16.–18. April 2027“, „30. April bis
    2. Mai“); None bei einem einzelnen Tag oder wenn die Zeile keine eindeutige Spanne ist (höchstens 31 Tage)."""
    tage = alle_daten(text, now)
    if len(tage) != 2 or (tage[1] - tage[0]).days > 31 or not _SPANNE_RE.search(text):
        return None
    return tage[1]


def termin_letzter_tag(fakten: dict | None) -> date | None:
    """Der Tag, bis zu dem ein Termin aus den strukturierten Daten läuft: das Ende, sonst der Beginn."""
    tage = []
    for key in ("event_datum", "event_ende"):
        try:
            tage.append(date.fromisoformat(str((fakten or {}).get(key) or "")[:10]))
        except ValueError:
            pass
    return max(tage) if tage else None


def alle_daten(text: str, now: datetime | None = None) -> list[date]:
    """Alle Kalenderdaten in einem Text (ISO, 7.11.2026, 7.11., 7. November 2026, Nov 7) – ohne heute/morgen."""
    if not text:
        return []
    text = _jahr_ergaenzen(text)
    today = (now or datetime.now(TZ)).date()
    gefunden: set[date] = set()

    def add(year: int, month: int, day: int) -> None:
        try:
            gefunden.add(date(year, month, day))
        except ValueError:
            pass

    def mit_erstem(m: re.Match, year: int, month: int, day: int) -> None:
        add(year, month, day)
        if erster := _erster_tag(text[max(0, m.start() - 12):m.start()], day):
            add(year, month, erster)

    for m in _ISO_RE.finditer(text):
        add(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    for m in _NUMERIC_RE.finditer(text):
        year, month, day = int(m.group(4)), int(m.group(2) or m.group(3)), int(m.group(1))
        mit_erstem(m, year + 2000 if year < 100 else year, month, day)
    for m in _NUMERIC_NOYEAR_RE.finditer(text):
        day, month = int(m.group(1)), int(m.group(2))
        mit_erstem(m, _year_for(month, day, today), month, day)
    for m in _DAY_MONTH_RE.finditer(text):
        day, month = int(m.group(1)), MONTHS[m.group(2).lower()]
        mit_erstem(m, int(m.group(3)) if m.group(3) else _year_for(month, day, today), month, day)
    for m in _MONTH_DAY_RE.finditer(text):
        month, day = MONTHS[m.group(1).lower()], int(m.group(2))
        add(int(m.group(3)) if m.group(3) else _year_for(month, day, today), month, day)
    return sorted(gefunden)
