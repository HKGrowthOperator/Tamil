"""Vorfilter: Aktualität, Ausschlussliste, Stichwort- und DACH-Relevanz, Dubletten.

Zweistufig: Meldungen mit erkennbarem DACH-Bezug brauchen nur wenige tamilische Stichworte,
Meldungen ohne DACH-Bezug die volle Schwelle. Events und Kinoprogramme umgehen die Stichwortwertung.
Termine brauchen ein junges echtes Datum oder einen Termin in der Zukunft; Quellen mit `bezug_noetig` einen
Begriff mit tamilischem Bezug.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from functools import lru_cache

from . import dates
from .config import Regions, Settings, Source
from .sources import NewsItem

_TAMIL_SCRIPT = re.compile(r"[஀-௿]")
# „Tempel“ steckt zufällig in Ortsnamen: மெட்சோவிக்கோவில் („in Mezzovico“), நாகர்கோவில் (Stadt in Tamil Nadu)
_NUR_WORTANFANG = {"கோவில்", "கோயில்"}


def _contains(text: str, term: str, exact: bool = False, suffix: int = 0) -> bool:
    """Ganzes Wort (optional mit bis zu `suffix` Flexionsbuchstaben: tamilisch → tamilischer/-en);
    tamilische Schrift per Teilstring ohne abschließendes Pulli (தமிழ் trifft தமிழர்கள்);
    `exact` = Groß-/Kleinschreibung beachten (Essen, Hamm, Bern)."""
    if term in _NUR_WORTANFANG:
        return re.search(r"(?<![\u0b80-\u0bff])" + term.rstrip("\u0bcd"), text) is not None
    if _TAMIL_SCRIPT.search(term):
        return term.rstrip("\u0bcd") in text
    flags = 0 if exact else re.I
    tail = rf"[a-zäöüß]{{0,{suffix}}}" if suffix else ""
    return re.search(rf"(?<![\w]){re.escape(term)}{tail}(?![^\W_])", text, flags) is not None


def score_item(item: NewsItem, keywords: dict[str, int]) -> int:
    title = item.title.lower()
    body = item.summary.lower()
    score = 0
    for term, weight in keywords.items():
        if _contains(title, term, suffix=2):
            score += weight * 2
        elif _contains(body, term, suffix=2):
            score += weight
    return score


# Tamilische Nachnamen, wie sie in DACH geschrieben werden (Thurairajah, Suntharalingam, Balaruban). Gegen die Texte des
# Projekts geprüft: kein deutsches Wort dabei. Nur ein Hinweis, ob es passt, entscheidet „signal“.
_NAME_RE = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöü]{3,}(?:raja[hn]?|eswar[ae]n|ishwaran|lingam|s[iy]ngh?am|n[ae]than|anandan|moorth[iy]|murth[iy]|[td]h?asan|"
    r"tharan|selvan|chelvan|pillai|kumaran|varathan|ganesan|sivam|thurai|ratnam|rathinam|yogan|nayagam|ruban|kandan|"
    r"th?aparan|thiran)s?\b")


def nennt_person(text: str, settings: Settings) -> bool:
    """Steht eine bekannte Person aus [personen] oder ein tamilischer Nachname im Text?"""
    return bool(_NAME_RE.search(text)) or bekannte_person(text, settings)


def bekannte_person(text: str, settings: Settings) -> bool:
    return any(_contains(text, n.split()[-1] if len(n.split()[-1]) >= 8 else n, suffix=1) for n in settings.personen)


_EINWOHNER = {"Zürich": "Zürcher", "Basel": "Basler", "München": "Münche?ner", "Bremen": "Bremer", "Dresden": "Dresd(?:e?)ner",
              "Hannover": "Hannoveraner|Hannoversche[rns]?", "Münster": "Münsteraner", "Olten": "Oltner", "Schaffhausen": "Schaffhauser",
              "St. Gallen": r"St\. ?Galler", "Braunschweig": "Braunschweiger", "Saarbrücken": "Saarbrücker",
              "Hamm": ""}  # „Hammer“ ist meist das Werkzeug
_ZEITUNG = (r"(?:Allgemeine|[\w-]*[Zz]eitung|[\w-]*[Aa]nzeiger|[\w-]*[Pp]ost|Nachrichten|Rundschau|Kurier|[\w-]*[Bb]latt|Merkur|"
            r"Express|Presse|Woche|Neueste|Oberländer|Landbote|Volks\w*|Kreiszeitung)\b")


@lru_cache(maxsize=512)
def _einwohner_re(stadt: str) -> re.Pattern | None:
    """„Zürcher Kreis 5“, „Krefelder Tamilen“: Stadt als Beiwort vor einem Hauptwort, aber kein Zeitungsname."""
    form = _EINWOHNER.get(stadt)
    if form is None:
        form = re.escape(stadt[:-2] + "er" if stadt.endswith("ingen") else stadt + ("r" if stadt.endswith("e") else "er"))
    return re.compile(rf"(?<!\w)(?:{form})\s+(?!{_ZEITUNG})[„»«\"]?[A-ZÄÖÜ]") if form else None


def _nennt_stadt(text: str, stadt: str, regions: Regions) -> bool:
    exakt = stadt in regions.exakt
    if any(_contains(text, n, exakt) for n in [stadt, *regions.aliases.get(stadt, [])]):
        return True
    beiwort = _einwohner_re(stadt)
    return bool(beiwort and beiwort.search(text))


def dach_score(item: NewsItem, regions: Regions) -> tuple[int, str]:
    """(Punkte, Ort): Stadt im Titel 3, im Text 1, Land 1. Ort = erste Stadt im Titel, sonst im Text, sonst Land."""
    title, body = item.title, item.summary
    score, ort, body_ort, land_ort = 0, "", "", ""
    for stadt, land in regions.staedte.items():
        if _nennt_stadt(title, stadt, regions):
            score += 3
            ort = ort or stadt
        elif _nennt_stadt(body, stadt, regions):
            score += 1
            body_ort = body_ort or stadt
    for term, land in regions.laender.items():
        if _contains(title, term) or _contains(body, term):
            score += 1
            land_ort = land_ort or {"DE": "Deutschland", "CH": "Schweiz", "AT": "Österreich"}.get(land, land)
    return score, ort or body_ort or land_ort


def guess_category(item: NewsItem, settings: Settings) -> str:
    text = f"{item.title} {item.summary}".lower()
    best, best_hits = settings.categories[0].slug if settings.categories else "news", 0
    for cat in settings.categories:
        hits = sum(1 for h in cat.hints if _contains(text, h))
        if hits > best_hits:
            best, best_hits = cat.slug, hits
    if best_hits == 0 and item.kind == "kino":
        return "kino"
    if best_hits == 0 and item.kind == "event":
        return "events"
    return best


def similar(a: str, b: str, threshold: float = 0.82) -> bool:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() >= threshold


_TITEL_TAG_RE = re.compile(r"\b(\d{1,2})\.\s?(?:(\d{1,2})\.|(jan|feb|mär|apr|mai|jun|jul|aug|sep|okt|nov|dez)\w*)", re.I)
_MONATE = ("jan", "feb", "mär", "apr", "mai", "jun", "jul", "aug", "sep", "okt", "nov", "dez")
_NEIN_RE = re.compile(r"\b(?:nicht|kein\w*|ohne|not|no)\b", re.I)


def _titel_angaben(titel: str, regions: Regions) -> tuple[set, set, set]:
    """Orte, Tage und Jahre, die ein Titel nennt."""
    orte = {stadt for stadt in {**regions.staedte, **regions.suchorte}
            if _nennt_stadt(titel, stadt, regions)}
    tage = {(int(t), int(m) if m else _MONATE.index(name.lower()) + 1) for t, m, name in _TITEL_TAG_RE.findall(titel)}
    return orte, tage, set(re.findall(r"\b20\d\d\b", titel))


def titel_widerspruch(a: str, b: str, regions: Regions) -> bool:
    """Fast gleiche Titel, aber verschiedene Dinge: „Pongal-Fest in Köln“ und „Pongal-Fest in Bonn“, ein anderer Tag,
    ein anderes Jahr oder eine Verneinung. Nennt nur einer der Titel Ort oder Tag, ist das kein Widerspruch."""
    if any(x and y and not x & y for x, y in zip(_titel_angaben(a, regions), _titel_angaben(b, regions))):
        return True
    return bool(_NEIN_RE.search(a)) != bool(_NEIN_RE.search(b))


_HAUPTWORT_RE = re.compile(r"\b[A-ZÄÖÜ][^\W\d_]{4,}")


def anderer_anlass(a: NewsItem, b_titel: str) -> bool:
    """Nachrichten mit fast gleichem Titel, in denen auf beiden Seiten ein anderes Hauptwort steht: „Kulturverein lädt
    zum Konzert“ und „… lädt zum Kochkurs“. Das ist kein Beleg für zwei Dinge (Restaurant/Lokal), aber Grund genug,
    nicht ungefragt zusammenzulegen. Schreibweisen und Zusammensetzungen (Tempelfest, Tempel-Fest) zählen als gleich."""
    if a.kind != "news":
        return False
    wa, wb = ({w.lower() for w in _HAUPTWORT_RE.findall(t)} for t in (a.title, b_titel))

    def fremd(worte: set[str], andere: set[str], titel: str) -> bool:
        return any(w not in titel.lower() and not any(o in w or similar(w, o, 0.7) for o in andere) for w in worte)
    return fremd(wa - wb, wb, b_titel) and fremd(wb - wa, wa, a.title)


def gesperrtes_thema(item: NewsItem, settings: Settings) -> bool:
    """Begriff aus [blocklist] terms. „Casino“ sperrt Glücksspiel, nicht den Saal: Tamilische Feste und Konzerte laufen
    im Theater Casino Zug oder im Casino Bern. Termine und „Casino <Stadt>“ gehen deshalb durch."""
    text = f"{item.title} {item.summary}".lower()
    for term in settings.blocklist:
        if not _contains(text, term):
            continue
        if term == "casino" and (item.kind == "event" or any(
                re.search(rf"\bcasino[ -]{re.escape(stadt)}\b", text, re.I) for stadt in settings.regions.staedte)):
            continue
        return True
    return False


def quelle_nach_name(name: str, quellen: list[Source]) -> Source | None:
    """Quelle zu einem Meldungsnamen: exakt oder „<Quelle> · <Verlag>“, der längste bekannte Name gewinnt.

    Quellennamen enthalten selbst „ · “ („Google News EN · Kollywood“); ein bloßes Präfix („Google News EN“) trifft
    nichts (Review 12.11.: max_items griff für Google-News-Meldungen mit Verlag nicht)."""
    name = name or ""
    treffer = [q for q in quellen if name == q.name or name.startswith(f"{q.name} · ")]
    return max(treffer, key=lambda q: len(q.name), default=None)


def quelle_fuer(item: NewsItem, settings: Settings) -> Source | None:
    return quelle_nach_name(item.source, settings.sources)


def hat_bezug(item: NewsItem, settings: Settings) -> bool:
    """Nennt die Meldung einen Begriff mit Bezug zur tamilischen Community ([bezug] in sources.toml)?"""
    text = f"{item.title} {item.summary}".lower()
    return any(_contains(text, term, suffix=2) for term in settings.bezug)


_DEUTSCH_RE = re.compile(
    r"\b(?:und|oder|das|dem|nach|mit|für|vom|zum|zur|bei|über|gegen|sich|ist|sind|wird|werden|nicht|auch|ein|eine|"
    r"einer|einen|wie|auf|im|secondos?|zweite|asyl(?:gesuch|statistik|antr|bewerb|verfahren)\w*|tamilisch\w*|tamile|tamilen|tamilin\w*)\b|[äöüß]", re.I)


def hat_tamil_wort(text: str) -> bool:
    return "tamil" in text.lower() or "தமிழ" in text


def deutschsprachig(text: str) -> bool:
    """Deutscher Text? Ein Funktionswort, das es im Englischen nicht gibt („nach“, „mit“, „wie“; bewusst nicht „die“,
    „in“, „an“, „von“, „aus“), ein deutsches Wort für Tamilen/tamilisch oder ein Umlaut. Englische und tamilische
    Meldungen treffen das nicht."""
    return _DEUTSCH_RE.search(text) is not None


_COMMUNITY_RE = re.compile(
    r"\b(?:little (?:sri lanka|jaffna)|klein[ -](?:sri[- ]lanka|jaffna)|tamile|tamilen\w*|tamilin(?:nen)?|tamilisch\w*|diaspora|wegweisung\w*|weggewiesen\w*|ausschaffung\w*|ausgeschafft\w*|asyl\w*|abschieb\w*|abgeschoben\w*|flüchtling\w*|flucht|floh|flohen|geflohen\w*|"
    r"geflüchtet\w*|wurzeln|secondos?|zweite generation|sri[- ]?lanker\w*)\b", re.I)


def dach_hinweis(text: str, regions: Regions) -> bool:
    """Nennt der Text DACH als Adjektiv oder Variante ([regions] dach_hinweise: German, Austrian, Schweizer, ஜேர்மனி)?
    Nur für die Ausland-Regel; das Ranking zählt weiter nur [regions.laender] und Städte."""
    for t in regions.dach_hinweise:
        if _TAMIL_SCRIPT.search(t):
            if _contains(text, t):
                return True
        elif re.search(rf"(?<![\w]){re.escape(t)}", text, re.I):  # Wortanfang: deutsch → deutsche, Deutschland
            return True
    return any(_contains(text, t) for t in regions.dach_hinweise_wort)  # ganzes Wort: „Sion“, nicht „Sionist“


def _ohne_verlag(item: NewsItem, source: Source | None) -> str:
    """Titel und Text ohne den Verlagsanhang von Google News („… - The Hindu“, „…  The Hindu“): Der Verlag steht im
    Quellennamen nach der Quelle („Google News EN · Kollywood · The Hindu“) und ist kein Inhalt (Prüfung 12.11.: „The
    Hindu“ zählte als tamilischer Bezug „hindu“)."""
    title, summary = item.title, item.summary
    verlag = item.source[len(source.name) + 3:].strip() if source and item.source.startswith(f"{source.name} · ") else ""
    if verlag:
        title = re.sub(rf"\s*[-–—|]?\s*{re.escape(verlag)}\s*$", "", title)
        summary = re.sub(rf"\s*{re.escape(verlag)}\s*$", "", summary)
    return f"{title} {summary}"


_STADT_KLAMMER_RE = re.compile(r",\s*([^,()\d]{2,40}?)\s*\((?:CH|DE|AT)\)\s*$")

# Joseph Vijay ist seit Mai 2026 Chief Minister von Tamil Nadu: Sein Name allein heißt nicht mehr Kino.
_VIJAY_RE = re.compile(r"\bvijay\b(?!\s+(?:sethupathi|antony|deverakonda|devarakonda))", re.I)
_LANDESPOLITIK_RE = re.compile(
    r"\b(?:chief minister|cm|tvk|tamilaga vettri|govt|government|cabinet|ministers?|assembly|mlas?|polls?|elections?|"
    r"governor|a?i?a?dmk|bjp|budget|scheme|regierungschef\w*|ministerpräsident\w*|regierung\w*|wahl\w*|kabinett\w*|"
    r"partei\w*|fisher(?:men|man|folk)|demands?|urges|pm modi|inaugurates|protests?)\b", re.I)
_FILM_RE = re.compile(
    r"\b(?:films?|filme\w*|movies?|cinemas?|kinos?|kinostart|kollywood|box[ -]?office|trailer|teaser|audio|songs?|ott|"
    r"jana nayagan|director|regisseur\w*|sequel|remake|album|soundtrack|stream\w*)\b", re.I)


def landespolitik(text: str, settings: Settings) -> bool:
    """Landespolitik um Vijay („CM Vijay announces housing scheme“) ohne ein Wort zum Film und ohne anderen Star."""
    return bool(_VIJAY_RE.search(text) and _LANDESPOLITIK_RE.search(text) and not _FILM_RE.search(text)
                and not any(_contains(text, t) for t in settings.kollywood if t != "vijay"))


def _kino(item: NewsItem, settings: Settings, source: Source | None, text: str) -> bool:
    """Kino/Entertainment für die Ausland-Regel: Kategorie-Hinweise, eine Quelle mit `kollywood = true` oder ein Begriff
    aus [bezug] kollywood (Stars). Entscheidung 12.11.: guess_category allein ergab „news“ für „Rajinikanth meets Tamil
    Nadu Chief Minister“ und „Ilaiyaraaja honoured by India“."""
    if source and source.kollywood:
        return True
    if any(_contains(text, t) for t in settings.kollywood):  # ganzes Wort: „vijay“ trifft nicht „Vijayan“
        return True
    return guess_category(item, settings) in ("kino", "entertainment")


def ohne_dach_grund(item: NewsItem, settings: Settings, source: Source | None) -> str:
    """Warum eine Nachricht ohne DACH-Bezug keine Story wird: „fremdes_kino“, „ausland“ oder „“ (bleibt).

    Gilt nur für Nachrichten (kind = news) mit `dach_score` 0 aus Quellen ohne Land (Google News, Tamil Guardian,
    The Hindu, Lankasri). Ein DACH-Hinweis (German, Schweizer, ஜேர்மனி) oder deutscher Text (deutschsprachige Presse
    ist DACH-Presse) zählt als DACH-Bezug (Prüfung 12.11.); seit 01.01.2027 aber nicht, wenn der deutsche Text nur die
    Herkunftsregion nennt und keine Tamilen („Tamil Nadu: Zugunglück mit vielen Toten“). Fremdes Kino: mehr Begriffe aus [bezug] fremdkino als aus
    [bezug] terms (Tollywood-Bilanz, die Kollywood nur nennt). Ausland: ein Ort aus [regions] ausland oder eine Region
    aus [regions] herkunft (Sri Lanka, Tamil Nadu) – außer bei Kino und Entertainment (Kategorie, Kollywood-Quelle oder
    Star, siehe `_kino`), die als Kollywood-Meldungen gewollt sind (Fund und Entscheidung 12.11.). Landespolitik um
    Vijay ist kein Kino (`landespolitik`, 01.01.2027)."""
    if item.kind != "news" or item.dach_score > 0 or (source and source.country):
        return ""
    text = _ohne_verlag(item, source)
    if dach_hinweis(text, settings.regions):
        return ""
    if deutschsprachig(text) and (
            _COMMUNITY_RE.search(text) or not any(_contains(text, t) for t in settings.regions.herkunft)):
        return ""
    if landespolitik(text, settings):
        return "ausland"
    fremd = sum(1 for t in settings.fremdkino if _contains(text, t, suffix=2))
    if fremd and fremd > sum(1 for t in settings.bezug if _contains(text, t, suffix=2)):
        return "fremdes_kino"
    if _kino(item, settings, source, text):
        return ""
    orte = settings.regions.ausland + settings.regions.herkunft
    return "ausland" if any(_contains(text, t) for t in orte) else ""


_TAMIL_NADU_RE = re.compile(r"\btamil\s*-?\s*nadu\w*|தமிழ்\s*நாடு|தமிழ்?நாட்ட?\w*|தமிழக\w*", re.I)


def terminsuche(source: Source | None) -> bool:
    """Trefferliste einer unscharfen Suche auf einer Terminseite (`params.suche = true`), kein Kalender der Community."""
    return bool(source and source.params.get("suche"))


def eindeutig(item: NewsItem, settings: Settings) -> bool:
    """Ist die Nachricht ohne Rückfrage ein Thema für tamil.de? Ja bei Terminen (außer aus einer Terminsuche) und Kino, bei Quellen der Community
    (min_score 0) und bei einem Begriff aus [bezug] stark mit DACH-Bezug (Ort, Hinweis, deutscher Text) oder aus einer
    Kollywood-Quelle. Sonst entscheidet vor der Story die Rolle „signal“ – für Bruchteile eines Cents."""
    source = quelle_fuer(item, settings)
    suche = item.kind == "event" and terminsuche(source)  # „Sri Lanka – Reisevortrag“: Treffer, aber nicht Thema
    if item.kind == "event" and not suche and any(_contains(item.title, t, suffix=1) for t in settings.fremdfest) \
            and not any(t in item.title.lower() for t in settings.bezug_stark):
        return False  # „GARBA NIGHT“ im gemischten Kalender
    if (item.kind != "news" and not suche) or (source and source.min_score == 0 and not source.bezug_noetig):
        return True
    # Google News und GDELT suchen im Volltext: dort zählt nur der Titel, eine Nebenbemerkung im Artikel (Anriss aus
    # agents/fundstelle.py) macht ihn nicht zum Thema
    roh = _ohne_verlag(item, source)
    if suche or (source and source.type in ("gdelt", "gnews_region")):
        roh = _ohne_verlag(replace(item, summary=""), source)
    text = _TAMIL_NADU_RE.sub(" ", roh)
    stark = any(t in text if _TAMIL_SCRIPT.search(t) else re.search(rf"(?<![\w]){re.escape(t)}", text, re.I)
                for t in settings.bezug_stark)
    if not stark:
        return False
    return (item.dach_score > 0 or dach_hinweis(text, settings.regions) or deutschsprachig(text)
            or bool(source and source.kollywood))


_APOSTROPHE = str.maketrans("", "", "'’ʼ‘`´")
_BESITZ_S_RE = re.compile(r"['’ʼ‘`´]s\b", re.I)  # „Maaveerar's Day“ → „Maaveerar Day“


def _ohne_zeichen(text: str) -> str:
    """Kleinbuchstaben ohne Formatzeichen (ZWJ, ZWNJ, ZWSP, weiches Trennzeichen), Apostrophe und Diakritika
    („Māvīrar Nāḷ“ → „mavirar nal“, „Heroes’“ → „heroes“); tamilische Schrift bleibt sonst unverändert (Vokalzeichen
    und Pulli sind dort Teil der Buchstaben)."""
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    out = []
    for c in _BESITZ_S_RE.sub("", text).translate(_APOSTROPHE).lower():
        if "\u0b80" <= c <= "\u0bff":
            out.append(c)
        else:
            out.append("".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x)))
    return "".join(out)


def gedenktermin(item: NewsItem, settings: Settings) -> bool:
    """Termin (kein Bericht), der einen Begriff aus [blocklist] termine nennt – z. B. Maaveerar-Gedenken mit
    LTTE-Bezug. Gilt für alle Terminquellen (Entscheidung Luis 13.11.2026): Kalender lassen solche Termine schon beim
    Abruf weg, `select` sortiert sie aus allen übrigen Quellen aus (Abnahme-Szenario 90)."""
    return item.kind == "event" and gedenkbegriff(item.title, item.summary, settings)


def gedenkbegriff(titel: str, text: str, settings: Settings) -> bool:
    """Nennt der Text einen Namen oder Anlass aus [blocklist] termine? Der Autopilot hält solche Berichte an."""
    text = _ohne_zeichen(f"{titel} {text}")
    museum = "museum" in _ohne_zeichen(titel)
    for begriff in (_ohne_zeichen(t) for t in settings.blocklist_termine):
        if begriff == "national heroes" and museum:
            continue  # „National Heroes Museum“ ist kein Gedenktermin
        if _TAMIL_SCRIPT.search(begriff):
            if begriff.rstrip("\u0bcd") in text:
                return True
        elif re.search(r"(?<![^\W_])" + re.escape(begriff), text):  # Wortanfang: „Maaveerarnaal“, „Maaveerars Day“
            return True
    # Ganzes Wort ([blocklist] termine_wort): „Kittu“, nicht „Kittur“; „கிட்டு“, nicht „கிட்டும்“ (Verb). Tamilische
    # Vokalzeichen sind für `\w` keine Buchstaben, deshalb zählt der ganze Tamil-Block als Wortinneres.
    for begriff in (_ohne_zeichen(t) for t in settings.blocklist_termine_wort):
        if re.search(rf"(?<![\w\u0b80-\u0bff]){re.escape(begriff)}(?![\w\u0b80-\u0bff])", text):
            return True
    return False


def veranstalter_gesperrt(namen: list[str], settings: Settings) -> bool:
    """Ein Name aus [blocklist] veranstalter steht als ganzes Wort in einem der Veranstalternamen (Entscheidung Luis
    13.11.: Termine des Veranstalters STCC kommen nicht automatisch)."""
    for name in (_ohne_zeichen(n) for n in namen if n):
        for begriff in (_ohne_zeichen(t) for t in settings.blocklist_veranstalter):
            if re.search(rf"(?<![\w\u0b80-\u0bff]){re.escape(begriff)}(?![\w\u0b80-\u0bff])", name):
                return True
    return False


def termin_veraltet(item: NewsItem, settings: Settings, now: datetime) -> bool:
    """Alter Bericht statt Termin: laut Quelle älter als `event_max_alter_tage` und kein Datum in der Zukunft.

    Termin-Rubriken mit Archiv (z. B. Swiss Tamil Info · Events) liefern monatealte Berichte; ihr `published` ist der
    Abrufzeitpunkt. Ohne echtes Datum (Kalender, Termin-Seiten) gibt es keine Altersprüfung. Ein Datum ohne Jahr im
    Text wird vom Veröffentlichungstag aus gelesen, nicht von heute."""
    echt = item.source_published
    if item.kind != "event" or echt is None or echt >= now - timedelta(days=settings.event_max_alter_tage):
        return False
    heute = now.astimezone(dates.TZ).date()
    letzter = dates.termin_letzter_tag(item.facts)
    if letzter and letzter >= heute:
        return False
    termine = dates.alle_daten(f"{item.title}\n{item.summary}", now=echt.astimezone(dates.TZ))
    return not any(d >= heute for d in termine)


def select(
    items: list[NewsItem],
    settings: Settings,
    seen_uids: set[str],
    recent_titles: list[str],
    now: datetime | None = None,
    zaehler: Counter | None = None,
    gekuerzt: set[str] | None = None,
) -> list[NewsItem]:
    """Die relevantesten neuen Meldungen, DACH zuerst, dann nach Punkten und Datum.

    `zaehler` (optional) zählt, was herausfällt: `termin_veraltet` (alter Bericht aus einer Termin-Quelle),
    `ausland` (Termin an einem Ort außerhalb von DACH, Nachricht aus dem Ausland ohne DACH-Bezug), `fremdes_kino`
    (Telugu, Bollywood … ohne DACH-Bezug) und `ohne_bezug` (Quelle mit bezug_noetig, aber kein Begriff
    aus [bezug]). `gekuerzt` (optional) sammelt die Namen der Quellen, bei denen `max_items` etwas übrig ließ."""
    now = now or datetime.now(timezone.utc)
    zaehler = zaehler if zaehler is not None else Counter()
    cutoff = now - timedelta(hours=settings.max_age_hours)
    per_source: dict[str, int] = {}
    picked: list[NewsItem] = []
    titles = list(recent_titles)
    for item in sorted(items, key=lambda i: i.published, reverse=True):
        text = f"{item.title} {item.summary}".lower()
        if item.uid in seen_uids or (item.facts or {}).get("abgesagt"):  # Absagen dienen nur dem Abgleich
            continue
        if item.kind == "news" and item.published < cutoff:
            continue
        if gesperrtes_thema(item, settings):
            zaehler["sperrliste"] += 1
            continue
        source = quelle_nach_name(item.source, settings.sources)
        if source and source.kind != "news" and item.kind == "news":
            item.kind = source.kind
        if termin_veraltet(item, settings, now):
            zaehler["termin_veraltet"] += 1
            continue
        if gedenktermin(item, settings):  # gilt seit 13.11. für alle Terminquellen (Entscheidung Luis), nicht nur Kalender
            zaehler["gedenktermin"] += 1
            continue
        item.score = score_item(item, settings.keywords)
        if item.kind == "news" and (bekannte_person(item.title, settings)
                                    or nennt_person(item.title, settings) and deutschsprachig(text)):
            item.score += 4  # „Das Stadtparlament wählt Jeyakumar Thurairajah“ nennt sonst nichts Tamilisches
        item.dach_score, item.ort = dach_score(item, settings.regions)
        ausland = item.dach_score == 0 and any(_contains(text, t) for t in settings.regions.ausland)
        if ausland and item.kind == "event":
            zaehler["ausland"] += 1
            continue  # Termin im Ausland, auch wenn die Quelle aus DACH berichtet
        if source and source.country and not item.ort and not ausland:
            # „Kino Claudia, Kloten (CH)“: die Stadt steht da, auch wenn sie nicht in [regions.staedte] ist
            stadt = _STADT_KLAMMER_RE.search(str((item.facts or {}).get("event_ort") or ""))
            item.ort = stadt.group(1).strip() if stadt else {"DE": "Deutschland", "CH": "Schweiz", "AT": "Österreich"}.get(
                source.country, source.country)
            item.dach_score = max(item.dach_score, 1)
        if source and source.bezug_noetig and not hat_bezug(item, settings):
            zaehler["ohne_bezug"] += 1  # allgemeine Meldung der Quelle ohne tamilischen Bezug (Entscheidung 09.11.)
            continue
        grund = ohne_dach_grund(item, settings, source)
        if grund:
            zaehler[grund] += 1  # Nachricht aus dem Ausland oder aus fremdem Kino ohne DACH-Bezug (Fund 12.11.)
            continue
        needed = None
        if source and source.min_score is not None:
            needed = source.min_score  # 0 = vertrauenswürdige Quelle, alles durchlassen
        elif item.kind == "news":
            needed = settings.min_score_dach if item.dach_score > 0 else settings.min_score
        if needed and item.score < needed:
            continue
        twin = next((p for p in picked if similar(item.title, p.title)
                     and not titel_widerspruch(item.title, p.title, settings.regions)
                     and not anderer_anlass(item, p.title)), None)
        if twin is not None:
            twin.related.append(item)
            continue
        if any(similar(item.title, t) and not titel_widerspruch(item.title, t, settings.regions)
               and not anderer_anlass(item, t) for t in titles):
            continue
        key = source.name if source else item.source
        limit = source.max_items if source else settings.max_articles
        if per_source.get(key, 0) >= limit:
            if gekuerzt is not None:
                gekuerzt.add(key)
            continue
        per_source[key] = per_source.get(key, 0) + 1
        item.category_hint = guess_category(item, settings)
        titles.append(item.title)
        picked.append(item)
    picked.sort(key=lambda i: (i.dach_score > 0, i.score + i.dach_score, i.published), reverse=True)
    return picked
