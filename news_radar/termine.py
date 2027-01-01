"""Termin- und Kinodaten so, wie das Theme sie liest (Übergabe A5, 6, 6c, 6d, 6e).

Meta-Namen sind die, die Theme und Plugins schon kennen (tamil-radar `includes/meta.php`, tamil-site
`tamil_site_event()`): `event_datum`, `event_ende`, `event_ort`, `event_land`, `event_veranstalter`, `event_preis`,
`ticket_url` und `kino_fakten` ({film, woche, kinos: [{kino, stadt, land, termine[] | von, bis, url}]}).
"""

from __future__ import annotations

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from . import dates

LAENDER = ("DE", "AT", "CH")
LAND_ERLAUBT = (*LAENDER, "DACH")  # wie tamil_radar_sanitize_meta( …, 'land' ) im Plugin

# Feste, geprüfte Zuordnung Stadt → Land. Nur Namen, die im DACH-Raum genau ein Land meinen; mehrdeutige fehlen mit
# Absicht (Baden, Burgdorf, Freiburg/Fribourg, Münsingen, Neuenburg, Rheinfelden, Laufenburg, Neustadt, Halle). Unbekannt = leer, nie geraten.
STAEDTE = {
    "DE": ("Aachen", "Augsburg", "Berlin", "Bielefeld", "Bochum", "Bonn", "Braunschweig", "Bremen", "Bremerhaven",
           "Chemnitz", "Darmstadt", "Dormagen", "Dortmund", "Dresden", "Duisburg", "Düsseldorf", "Erfurt", "Erlangen",
           "Essen", "Frankfurt", "Frankfurt am Main", "Gelsenkirchen", "Göttingen", "Gummersbach", "Hagen", "Hamburg",
           "Hamm", "Hannover", "Heidelberg", "Heilbronn", "Herne", "Ingolstadt", "Karlsruhe", "Kassel", "Kiel",
           "Koblenz", "Köln", "Konstanz", "Krefeld", "Leipzig", "Leverkusen", "Lübeck", "Ludwigshafen", "Magdeburg",
           "Mainz", "Mannheim", "Mönchengladbach", "Mülheim an der Ruhr", "München", "Münster", "Neuss", "Nürnberg",
           "Oberhausen", "Offenbach", "Oldenburg", "Osnabrück", "Paderborn", "Pforzheim", "Potsdam", "Recklinghausen",
           "Regensburg", "Remscheid", "Rostock", "Saarbrücken", "Siegen", "Solingen", "Stuttgart", "Ulm", "Velbert",
           "Wiesbaden", "Witten", "Wolfsburg", "Wuppertal", "Würzburg",
           # 01.01.2027: Orte mit Tempeln, Vereinen und Schulen außerhalb der Großstädte
           "Ahlen", "Ansbach", "Arnsberg", "Backnang", "Bamberg", "Bayreuth", "Bergisch Gladbach", "Bergkamen",
           "Bocholt", "Böblingen", "Bottrop", "Celle", "Delmenhorst", "Detmold", "Ennepetal", "Esslingen",
           "Flensburg", "Friedrichshafen", "Fürth", "Fulda", "Gießen", "Gladbeck", "Göppingen", "Gütersloh", "Hanau",
           "Hattingen", "Herford", "Hilden", "Hildesheim", "Iserlohn", "Kaiserslautern", "Kamen", "Kempten", "Kevelaer",
           "Kleve", "Konz", "Landshut", "Ludwigsburg", "Lüdenscheid", "Lünen", "Marburg", "Marl", "Menden", "Minden",
           "Moers", "Nordhorn", "Passau", "Ratingen", "Ravensburg", "Reutlingen", "Rheine", "Rosenheim",
           "Rüsselsheim", "Schwelm", "Schwerte", "Siegburg", "Sindelfingen", "Soest", "Speyer", "Trier", "Troisdorf",
           "Tübingen", "Unna", "Werl", "Werne", "Wesel", "Wetzlar", "Wilhelmshaven", "Worms"),
    "AT": ("Bregenz", "Dornbirn", "Feldkirch", "Graz", "Innsbruck", "Klagenfurt", "Linz", "Salzburg", "St. Pölten",
           "Steyr", "Villach", "Wels", "Wien", "Amstetten", "Bludenz", "Hallein", "Hohenems", "Kapfenberg", "Kufstein",
           "Leoben", "Leonding", "Lustenau", "Mödling", "Traun", "Wiener Neustadt"),
    "CH": ("Aarau", "Basel", "Bern", "Biel", "Chur", "Dietikon", "Genf", "Kreuzlingen", "Lausanne", "Lugano", "Luzern",
           "Olten", "Rafz", "Schaffhausen", "Seon", "Solothurn", "St. Gallen", "Thun", "Uster", "Wetzikon", "Wil",
           "Winterthur", "Zug", "Zürich", "Adliswil", "Bellinzona", "Biberist", "Brugg", "Bülach", "Derendingen",
           "Dübendorf", "Emmenbrücke", "Frauenfeld", "Gerlafingen", "Glattbrugg", "Gossau", "Grenchen", "Herisau",
           "Horgen", "Kloten", "Köniz", "Kriens", "Langenthal", "Lenzburg", "Liestal", "Locarno", "Muttenz",
           "Neuchâtel", "Opfikon", "Ostermundigen", "Pratteln", "Renens", "Rorschach", "Spreitenbach",
           "St. Margrethen", "Thalwil", "Trimbach", "Wädenswil", "Wettingen", "Zofingen"),
}
SCHREIBWEISEN = {"zurich": "Zürich", "zuerich": "Zürich", "munich": "München", "muenchen": "München",
                 "cologne": "Köln", "koeln": "Köln", "duesseldorf": "Düsseldorf", "nuremberg": "Nürnberg",
                 "nuernberg": "Nürnberg", "vienna": "Wien", "geneva": "Genf", "genève": "Genf", "geneve": "Genf",
                 "biel/bienne": "Biel", "hanover": "Hannover", "brunswick": "Braunschweig", "st.gallen": "St. Gallen", "sankt gallen": "St. Gallen",
                 "frankfurt a. m.": "Frankfurt am Main", "frankfurt a.m.": "Frankfurt am Main"}
LAND_NAMEN = {"deutschland": "DE", "germany": "DE", "österreich": "AT", "oesterreich": "AT", "austria": "AT",
              "schweiz": "CH", "switzerland": "CH", "suisse": "CH", "svizzera": "CH"}
_STADT_LAND = {name.casefold(): (name, land) for land, namen in STAEDTE.items() for name in namen}
_PLZ_RE = re.compile(r"^(?:(D|A|CH)\s*-\s*)?(\d{4,5})\s+(.+)$", re.I)
_PRAEFIX_LAND = {"D": "DE", "A": "AT", "CH": "CH"}
_OFFEN_RE = re.compile(r"\b(?:bekannt gegeben|wird noch|folgt|tba|tbd)\b", re.I)  # wie tamil_ort_kurz() im Theme, mit Wortgrenzen
_ISO_RE = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?")
_ORTSZEIT = ZoneInfo("Europe/Berlin")


def stadt_land(name: str) -> tuple[str, str]:
    """Stadt aus der festen Zuordnung: (Schreibweise der Tabelle, Land) oder ("", "")."""
    schluessel = " ".join((name or "").split()).casefold()
    schluessel = SCHREIBWEISEN.get(schluessel, schluessel).casefold()
    return _STADT_LAND.get(schluessel, ("", ""))


def _segment(seg: str) -> tuple[str, set[str]]:
    """Ein Teil von „Ort, PLZ Stadt“: bekannte Stadt und die Länder, auf die er hinweist."""
    seg = seg.strip()
    laender: set[str] = set()
    if seg.casefold() in LAND_NAMEN:
        return "", {LAND_NAMEN[seg.casefold()]}
    if m := _PLZ_RE.match(seg):
        if m.group(1):
            laender.add(_PRAEFIX_LAND[m.group(1).upper()])
        seg = m.group(3).strip()
    stadt, land = stadt_land(seg)
    if not stadt:  # „Festhalle Bern“: die letzten Wörter
        woerter = seg.split()
        for n in (3, 2, 1):
            if len(woerter) > n:
                stadt, land = stadt_land(" ".join(woerter[-n:]))
                if stadt:
                    break
    if not stadt and "-" in seg:  # „Hamm-Uentrop“, „Zürich-Oerlikon“: Stadt mit Stadtteil
        stadt, land = stadt_land(seg.split("-")[0])
    if land:
        laender.add(land)
    return stadt, laender


def ort_teile(ort: str) -> tuple[str, str]:
    """(Stadt, Land) aus einem Ort wie „Gemeindesaal, 10967 Berlin“ – nur über die feste Zuordnung, Länderpräfixe der
    PLZ (D-, A-, CH-) und Ländernamen. Widersprechen sich die Hinweise, bleibt das Land leer."""
    ort = (ort or "").strip()
    if not ort or _OFFEN_RE.search(ort):
        return "", ""
    stadt, laender = "", set()
    for seg in reversed([s for s in ort.split(",") if s.strip()]):
        s, l = _segment(seg)
        laender |= l
        stadt = stadt or s
    return stadt, (laender.pop() if len(laender) == 1 else "")


def iso_zeit(wert) -> str:
    """„JJJJ-MM-TT“ oder „JJJJ-MM-TTTHH:MM“ (Ortszeit, ohne Versatz) – alles andere wird leer, nie geraten."""
    m = _ISO_RE.fullmatch(str(wert or "").strip())
    if not m:
        return ""
    try:
        date.fromisoformat(m.group(1))
    except ValueError:
        return ""
    if m.group(2) is None:
        return m.group(1)
    if int(m.group(2)) > 23 or int(m.group(3)) > 59:
        return ""
    if m.group(4):  # Angabe mit Versatz (z. B. UTC „Z“): in Ortszeit umrechnen, nicht einfach abschneiden
        versatz = "+00:00" if m.group(4) == "Z" else m.group(4)
        if ":" not in versatz:
            versatz = f"{versatz[:3]}:{versatz[3:]}"
        try:
            zeit = datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}{versatz}")
        except ValueError:
            return ""
        return zeit.astimezone(_ORTSZEIT).strftime("%Y-%m-%dT%H:%M")
    return f"{m.group(1)}T{m.group(2)}:{m.group(3)}"


def beginn_mit_zeit(event_datum, fakten: dict | None) -> str:
    """Beginn des Termins im ISO-Format. Nennt der Beitrag nur den Tag, die Quelle für denselben Tag aber die Uhrzeit,
    gilt diese: Sonst stünde auf der Website keine Uhrzeit, obwohl der Radar sie kennt."""
    fakten = fakten or {}
    quelle = iso_zeit(fakten.get("event_datum"))
    if len(quelle) == 10 and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", zeit := str(fakten.get("event_zeit") or "")):
        quelle = f"{quelle}T{zeit}"
    beginn = iso_zeit(event_datum)
    return quelle if not beginn or (len(beginn) == 10 and quelle[:10] == beginn) else beginn


def _ende_passt(beginn: str, ende: str) -> bool:
    if not beginn:
        return True
    if ende[:10] != beginn[:10]:
        return ende[:10] > beginn[:10]
    return len(ende) == 10 or len(beginn) == 10 or ende >= beginn


def _ist_land_oder_leer(ort: str) -> bool:
    return not (ort or "").strip() or ort.strip().casefold() in LAND_NAMEN or ort.strip().upper() in LAND_ERLAUBT


def termin_meta(event_datum: str, event_ort: str, ort: str, fakten: dict | None) -> dict:
    """Meta eines Termins unter den Namen des Themes: Beginn und Ende im ISO-Format, `event_ort` als „Ort, Stadt“
    (das Theme liest die Stadt aus dem letzten Teil), Land DE/AT/CH, Veranstalter, Eintritt; dazu `ort` = Stadt.
    Leere oder unbrauchbare Werte fehlen im Ergebnis."""
    fakten = fakten or {}
    beginn = beginn_mit_zeit(event_datum, fakten)
    ende = iso_zeit(fakten.get("event_ende"))
    if ende and not _ende_passt(beginn, ende):
        ende = ""
    event_ort = " ".join(str(event_ort or "").split())
    ort = " ".join(str(ort or "").split())
    stadt, land = ort_teile(event_ort)
    if not stadt:
        stadt_o, land_o = ort_teile(ort)
        stadt = stadt_o or ("" if _ist_land_oder_leer(ort) or re.search(r"\d", ort) else ort)
        land = land or land_o
    teile = [t.strip() for t in event_ort.split(",") if t.strip()]
    while teile and teile[-1].casefold() in LAND_NAMEN:  # „…, Schweiz“: das Land steht in event_land
        teile.pop()
    if stadt:
        letzte = _PLZ_RE.sub(r"\3", teile[-1]) if teile else ""
        if not teile:
            teile = [stadt]
        elif stadt_land(letzte)[0] != stadt and letzte.casefold() != stadt.casefold():
            if letzte.casefold().endswith(" " + stadt.casefold()) and len(teile) == 1:
                teile = [letzte[: -len(stadt)].strip(), stadt]  # „Festhalle Bern“ → „Festhalle, Bern“
            else:
                teile.append(stadt)
    explizit = str(fakten.get("event_land") or "").strip().upper()
    meta = {
        "event_datum": beginn, "event_ende": ende, "event_ort": ", ".join(teile)[:300],
        "event_land": explizit if explizit in LAND_ERLAUBT else land,
        "event_veranstalter": " ".join(str(fakten.get("event_veranstalter") or "").split()),
        "event_preis": " ".join(str(fakten.get("event_preis") or "").split()),
        "ort": stadt if stadt and _ist_land_oder_leer(ort) else ort,
    }
    return {k: v for k, v in meta.items() if v}


TERMIN_FELDER = {"event_ende": "Ende", "event_veranstalter": "Veranstalter", "event_preis": "Eintritt",
                 "event_land": "Land"}


def _woerter(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", (text or "").casefold())


_PREIS_WORT = {"eur": "euro", "chf": "franken", "fr": "franken", "sfr": "franken", "frs": "franken", "free": "frei",
               "kostenlos": "frei", "kostenfrei": "frei", "kostenloser": "frei", "freier": "frei", "gratis": "frei",
               "adults": "erwachsene", "adult": "erwachsene", "kids": "kinder", "children": "kinder", "from": "ab"}
_PREIS_FUELL = {"eintritt", "entry", "admission", "entrance", "preis", "tickets", "ticket", "karten"}


def _preis_form(text: str) -> str:
    """Preisangaben in einer Form: „€10“, „10,- €“, „10.00 EUR“ → „10 euro“; „Fr. 15.-“ → „15 franken“; gratis → frei."""
    text = re.sub(r"(?<=\d)[.,](?:00\b|[-–—]+)", " ", (text or "").casefold()).replace("€", " euro ")
    return " ".join(_PREIS_WORT.get(w, w) for w in _woerter(text))


_FREI_RE = re.compile(r"\b(?:eintritt|entry|admission|entrance|tickets?)(?: \w+){0,2} frei\b|"
                      r"\bfrei(?: \w+)? (?:eintritt|entry|admission|entrance)\b")


def preis_belegt(wert: str, docs) -> bool:
    """Steht der Eintritt in einem Dokument, gleich wie Währung und „frei“ dort geschrieben sind? Jede Zahl muss
    unmittelbar neben ihrer Währung stehen, „frei“ muss sich auf den Eintritt beziehen (nicht „free parking“)."""
    kern = [w for w in _preis_form(wert).split() if w not in _PREIS_FUELL]
    zahlen, waehrung = [w for w in kern if w.isdigit()], {"euro", "franken"} & set(kern)
    if not kern or (zahlen and len(waehrung) != 1) or not (zahlen or "frei" in kern):
        return False
    w = next(iter(waehrung), "")
    for d in docs or []:
        form = _preis_form(f"{getattr(d, 'titel', '') or ''} {getattr(d, 'text', '') or ''}")
        if set(kern) <= set(form.split()) and ("frei" not in kern or _FREI_RE.search(form)) and all(
                re.search(rf"\b(?:{z} {w}|{w} {z})\b", form) for z in zahlen):
            return True
    return False


def in_belegen(wert: str, docs) -> bool:
    """Steht der Wert in einem Dokument? Jedes Wort (und jede Zahl) des Werts muss in demselben Dokument vorkommen."""
    woerter = _woerter(wert)
    if not woerter:
        return False
    for d in docs or []:
        vorhanden = set(_woerter(f"{getattr(d, 'titel', '') or ''} {getattr(d, 'text', '') or ''}"))
        if all(w in vorhanden for w in woerter):
            return True
    return False


def datum_belegt(iso: str, docs) -> bool:
    """Steht der Tag eines ISO-Datums in einem Dokument, gleich in welcher Schreibweise („20.11.“, „20. November“,
    „20./21. November“, „Nov 20“, ISO)? Das Jahr wird nicht verglichen, viele Quellen nennen es nicht."""
    try:
        tag = date.fromisoformat(iso[:10])
    except ValueError:
        return False
    return any((d.month, d.day) == (tag.month, tag.day) for doc in docs or [] for d in
               dates.alle_daten(f"{getattr(doc, 'titel', '') or ''} {getattr(doc, 'text', '') or ''}"))


def land_belegt(land: str, docs) -> bool:
    """Nennt ein Dokument das Land (Ländername oder PLZ-Präfix D-/A-/CH-)?"""
    namen = [n for n, code in LAND_NAMEN.items() if code == land]
    praefix = {"DE": "D", "AT": "A", "CH": "CH"}[land]
    muster = re.compile(rf"\b(?:{'|'.join(map(re.escape, namen))})\b|(?<![\w-]){praefix}-\d{{4,5}}\b", re.I)
    return any(muster.search(f"{getattr(d, 'titel', '') or ''} {getattr(d, 'text', '') or ''}") for d in docs or [])


def angaben_pruefen(felder: dict, quelle: dict | None, docs) -> tuple[dict, list[str]]:
    """Termin-Angaben eines Beitrags (Agent-Import oder Text-Rolle) prüfen und mit den strukturierten Daten der Quelle
    zusammenführen. Übernommen wird nur, was die Prüfung besteht: Ende im ISO-Format und nicht vor dem Beginn,
    Veranstalter und Eintritt wörtlich in einem Dokument, Land DE/AT/CH und nicht im Widerspruch zur Stadt. Alles
    andere bleibt leer und steht als Hinweis am Entwurf."""
    fakten = {k: v for k, v in (quelle or {}).items() if v not in (None, "")}
    hinweise: list[str] = []
    beginn = iso_zeit(felder.get("event_datum"))
    if felder.get("event_datum") and not beginn:
        hinweise.append(f"Termin: Beginn „{str(felder['event_datum'])[:40]}“ ist kein Datum (JJJJ-MM-TT oder "
                        "JJJJ-MM-TTTHH:MM) – das Theme zeigt den Termin so nicht im Kalender")
    q_beginn = iso_zeit(fakten.get("event_datum"))
    if beginn and q_beginn and beginn[:10] != q_beginn[:10]:
        hinweise.append(f"Termin: Beginn {beginn[:10]} weicht von der Quelle ab ({q_beginn[:10]}) – bitte prüfen")
    beginn = beginn or q_beginn
    stadt, land_ort = ort_teile(felder.get("event_ort") or "")
    if not stadt:
        stadt, land_o = ort_teile(felder.get("ort") or "")
        land_ort = land_ort or land_o
    for key, label in TERMIN_FELDER.items():
        wert = " ".join(str(felder.get(key) or "").split())
        if not wert:
            continue
        if key == "event_ende":
            iso = iso_zeit(wert)
            if not iso or not _ende_passt(beginn, iso):
                hinweise.append(f"Termin: Ende „{wert[:40]}“ ist kein ISO-Datum oder liegt vor dem Beginn – leer gelassen")
                continue
            q_ende = iso_zeit(fakten.get("event_ende"))
            if q_ende:  # das strukturierte Ende der Quelle hat Vorrang
                if q_ende[:10] != iso[:10]:
                    hinweise.append(f"Termin: Ende {iso[:10]} weicht von der Quelle ab ({q_ende[:10]}) – Quelle gilt")
                continue
            if iso[:10] != (beginn or "")[:10] and not datum_belegt(iso, docs):
                hinweise.append(f"Termin: Ende {iso[:10]} steht in keinem Dokument – nicht übernommen")
                continue
            wert = iso
        elif key == "event_land":
            wert = wert.upper()
            if wert not in LAENDER or (land_ort and land_ort != wert):
                hinweise.append(f"Termin: Land „{wert[:10]}“ passt nicht zu {stadt or 'dem Ort'}"
                                f"{f' ({land_ort})' if land_ort else ''} oder ist nicht DE/AT/CH – leer gelassen")
                continue
            if not land_ort and not land_belegt(wert, docs):  # Stadt unbekannt: das Land muss belegt sein
                hinweise.append(f"Termin: Land {wert} lässt sich weder aus der Stadt noch aus einem Dokument belegen "
                                "– leer gelassen")
                continue
        elif not (in_belegen(wert, docs) or key == "event_preis" and preis_belegt(wert, docs)):
            hinweise.append(f"Termin: {label} „{wert[:80]}“ steht in keinem Dokument – nicht übernommen")
            continue
        fakten[key] = wert
    angaben = termin_meta(felder.get("event_datum") or "", felder.get("event_ort") or "", felder.get("ort") or "",
                          fakten)
    fehlen = [label for key, label in (("event_datum", "Beginn"), ("event_ende", "Ende"), ("ort", "Stadt"),
                                       ("event_land", "Land"), ("event_veranstalter", "Veranstalter"),
                                       ("event_preis", "Eintritt")) if not angaben.get(key)]
    if fehlen:
        hinweise.append(f"Termin-Angaben fehlen: {', '.join(fehlen)} – nur aus den Belegen ergänzen, sonst leer lassen")
    return fakten, hinweise


def kino_name(kino: str, stadt: str) -> str:
    """Name des Kinos ohne angehängte Stadt: „CineStar Kristall-Palast - Bremen“ → „CineStar Kristall-Palast“.

    Nur, wenn genau die Stadt des Eintrags hinter einem Trennstrich am Ende steht; sonst bleibt der Name, wie er ist.
    """
    kino, stadt = (kino or "").strip(), (stadt or "").strip()
    if not stadt:
        return kino
    ohne = re.sub(rf"\s+[-–—]\s+{re.escape(stadt)}$", "", kino, flags=re.I).strip()
    return ohne or kino


def kino_fakten_bereinigt(fakten: dict) -> dict:
    """Kopie der Kinoliste mit Kinonamen ohne Stadt (für ältere Entwürfe); der Entwurf selbst bleibt unverändert."""
    kinos = [{**k, "kino": kino_name(str(k.get("kino") or ""), str(k.get("stadt") or ""))}
             for k in (fakten or {}).get("kinos") or [] if isinstance(k, dict)]
    return {**(fakten or {}), "kinos": kinos} if kinos else dict(fakten or {})
