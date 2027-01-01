"""Lektorat: deterministische Prüfungen (immer) plus Hinweise von Haiku (wenn Budget da ist).

Deterministisch: Wortzahl gegen die Längenregel, Zahlen im Text ohne Beleg, Nähe zum Quelltext (8-Wort-Folgen),
Tabu-Wendungen aus dem Redaktionsprofil, Rubrik, Quellenzeile. Das Modell schlägt je Stelle einen fertigen Ersatz oder
das Streichen vor; `einarbeiten` übernimmt nur, was eindeutig ist und keine Zahl ändert. Danach prüft die zweite KI den
geänderten Text Satz für Satz. Was sich nicht einarbeiten lässt, bleibt als Hinweis für einen Menschen.
"""

from __future__ import annotations

import re
from html import escape

from .. import prompts
from ..workflow.costs import BudgetErschoepft
from ..workflow.models import Claim, LektoratErgebnis, LektoratHinweis, SourceDocument
from ..workflow.providers import json_block
from . import Kontext
from .factcheck import TAUSENDER_RE, monate_und_pm
from .schreiben import H2_AB_WOERTER, LAENGEN, woerter

NAEHE_MAX = 0.12  # Anteil der 8-Wort-Folgen, die wörtlich in einem Quelltext stehen dürfen
TABUS = (
    ("share on", "Social-Hinweise gehören nicht in den Text"),
    ("klicken sie", "Tamil.de spricht Leser:innen mit „ihr“ an"),
    ("kein veranstalter hat je", "Superlativ des Veranstalters"),
    ("der beste", "Superlativ – als Zitat kennzeichnen oder weglassen"),
    ("sensationell", "Boulevard-Wort"),
    ("unglaublich", "Boulevard-Wort"),
    ("skandal", "Boulevard-Wort, nur mit Beleg"),
    ("gerüchten zufolge", "keine Gerüchte"),
    ("angeblich", "nur mit Quelle und Einordnung"),
    ("#", "keine Hashtags"),
)
_WORTANFANG = r"(?<!\w)"
# 1.500 und 1,500 (Tausender, factcheck.py) · 12,50 · 19:30 · 2500; ein Datum „14.11.“ zerfällt in Tag und Monat
_DATUM_RE = re.compile(r"(?<![\d.,])\d{1,2}\.\d{1,2}\.(?:\d{2,4})?(?!\d)")
_UHR_RE = re.compile(r"(?<![\d.,:])\d{1,2}(?::\d{2}(?!\d)|\.\d{2}(?=\s*(?:Uhr|h\b|[ap]\.?m)))", re.I)
_ZAHL_RE = re.compile(r"\d+(?:[.,]\d+)?")


def _zahlen(text: str, quelle: bool = False) -> dict[str, str]:
    """Zahlen eines Texts in einheitlicher Form → Schreibweise im Text: „1.500“, „1,500“ und „1500“ sind gleich,
    „12,50“ und „12.50“ auch; Datum und Uhrzeit zählen in ihren Teilen. Für Quellen zusätzlich Monatsnamen als Zahl
    und „7 pm“ als 19."""
    out: dict[str, str] = {}
    rest = text or ""

    def nimm(muster: re.Pattern, teilen: bool) -> None:
        nonlocal rest
        for m in muster.finditer(rest):
            for z in (re.findall(r"\d+", m.group(0)) if teilen else [re.sub(r"\D", "", m.group(0))]):
                if not (teilen and int(z) == 0):  # „19:00“: die vollen Minuten sind keine eigene Zahl
                    out.setdefault(str(int(z)), z if teilen else m.group(0))
        rest = muster.sub(" ", rest)

    nimm(_DATUM_RE, True)
    nimm(_UHR_RE, True)
    nimm(TAUSENDER_RE, False)
    for m in _ZAHL_RE.finditer(rest):
        z = m.group(0)
        ganz, _, nach = z.replace(",", ".").partition(".")
        out.setdefault(str(int(ganz)) + (f".{nach.rstrip('0')}" if nach.strip("0") else ""), z)
    if quelle:
        out.update({z: z for z in monate_und_pm(text)})
    return out


def _text(html_text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_text or "")).strip()


_ZITAT_RE = re.compile(r"„[^„“”]{1,300}[“”]|»[^»«]{1,300}«")


def _ngramme(text: str, n: int = 8) -> set[tuple[str, ...]]:
    w = re.findall(r"[\wäöüß]+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def _ohne_zitate(text: str) -> list[str]:
    """Der eigene Text des Beitrags in Stücken: Ein gekennzeichnetes Zitat muss wörtlich sein und zählt nicht als Nähe."""
    return _ZITAT_RE.split(text)


def naehe(entwurf_text: str, quelle: str) -> float:
    a = {g for teil in _ohne_zitate(entwurf_text) for g in _ngramme(teil)}
    if not a:
        return 0.0
    return len(a & _ngramme(quelle)) / len(a)


def nahe_saetze(html_text: str, docs: list[SourceDocument], hoechstens: int = 8) -> list[str]:
    """Sätze des Haupttexts, die zum großen Teil wörtlich aus einer Quelle stammen, die deutlichsten zuerst. Das
    Lektorat sieht die Quellen nicht; ohne diese Liste wüsste es nicht, welche Stellen es umformulieren soll."""
    from .pruefer import saetze_des_entwurfs

    quellen = [_ngramme(d.text) for d in docs if d.art in ("volltext", "zusammenfassung") and d.text]
    treffer = []
    for satz in saetze_des_entwurfs({"inhalt_html": html_text}):
        eigen = {g for teil in _ohne_zitate(satz) for g in _ngramme(teil)}
        anteil = max((len(eigen & q) / len(eigen) for q in quellen), default=0.0) if eigen else 0.0
        if anteil >= 0.3:
            treffer.append((anteil, satz))
    return [s for _, s in sorted(treffer, key=lambda x: -x[0])[:hoechstens]]


def pruefen(entwurf: dict, claims: list[Claim], docs: list[SourceDocument], laenge: str,
            kategorien: list[str]) -> list[str]:
    hinweise: list[str] = []
    html_text = entwurf.get("inhalt_html") or ""
    n = woerter(html_text)
    lo, hi = LAENGEN.get(laenge, LAENGEN["normal"])
    if n < lo * 0.85:
        hinweise.append(f"Länge: {n} Wörter, Regel „{laenge}“ sieht {lo}–{hi} vor – nur mit weiteren belegten "
                        "Einzelheiten verlängern, nicht strecken")
    elif n > hi * 1.15:
        hinweise.append(f"Länge: {n} Wörter, Regel „{laenge}“ erlaubt höchstens {hi}")
    if n >= H2_AB_WOERTER and "<h2" not in html_text:
        hinweise.append(f"Langer Text ({n} Wörter) ohne Zwischenüberschrift – Abschnitte mit <h2> gliedern")
    belegt = " ".join(c.aussage for c in claims) + " " + " ".join(d.text + " " + d.titel for d in docs)
    belegt_zahlen = _zahlen(belegt, quelle=True)
    fliesstext = _text(re.sub(r'<p class="quelle">.*?</p>', " ", html_text, flags=re.S))
    for schluessel, zahl in sorted(_zahlen(f"{entwurf.get('titel') or ''} {fliesstext}").items()):
        if schluessel not in belegt_zahlen and not (len(zahl) == 4 and zahl.startswith("20")):
            hinweise.append(f"Zahl „{zahl}“ steht in keinem Beleg")
    for d in docs:
        if d.art in ("volltext", "zusammenfassung") and d.text:
            anteil = naehe(fliesstext, d.text)
            if anteil > NAEHE_MAX:
                hinweise.append(f"Text zu nah am Quelltext {d.doc_key} ({anteil:.0%} gleiche 8-Wort-Folgen) – umformulieren")
    klein = f"{entwurf.get('titel', '')} {fliesstext}".lower()
    for wort, grund in TABUS:
        # am Wortanfang; „der beste“ nur als ganzes Wort („oder bestellt“, „wieder besteht“ sind kein Superlativ)
        if re.search(_WORTANFANG + re.escape(wort) + (r"(?!\w)" if wort == "der beste" else ""), klein):
            hinweise.append(f"„{wort}“: {grund}")
    if entwurf.get("kategorie") not in kategorien:
        hinweise.append(f"Unbekannte Rubrik „{entwurf.get('kategorie')}“")
    if 'class="quelle"' not in html_text:
        hinweise.append("Quellenzeile fehlt")
    return hinweise


TITEL_MAX = 80
WIEDERHOLT_AB = 0.6
_FUELL = frozenset("aber alle auch beim damit dann dass dein diese dieser dieses doch durch eine einem einen einer eines "
                   "euch eure für gibt haben ihre ihren kann mehr nach nicht noch oder schon sein seine sich sind über und "
                   "unter vom von vor war waren was wenn werden wird wurde zum zur zwischen".split())


def _inhaltswoerter(text: str) -> set[str]:
    return {w for w in re.findall(r"[^\W\d_]{4,}", text.lower()) if w not in _FUELL}


def stilbefunde(entwurf: dict) -> list[str]:
    """Nur für das Lektorat, nie ein Hinweis am Entwurf und nie ein Grund, ihn aufzuhalten."""
    titel, teaser = entwurf.get("titel") or "", entwurf.get("teaser") or ""
    out = []
    if len(titel) > TITEL_MAX:
        out.append(f"Titel zu lang: {len(titel)} Zeichen, höchstens {TITEL_MAX}, Ziel 45–65. Den ganzen Titel ersetzen: „{titel}“")
    absatz = re.search(r"<p>(.*?)</p>", entwurf.get("inhalt_html") or "", re.S)
    worte = _inhaltswoerter(teaser)
    if absatz and len(worte) >= 6:
        anteil = len(worte & _inhaltswoerter(f"{titel} {_text(absatz.group(1))}")) / len(worte)
        if anteil > WIEDERHOLT_AB:
            out.append(f"Teaser wiederholt zu {anteil:.0%} Titel und ersten Absatz. Den ganzen Teaser ersetzen durch das, "
                       f"was weiter unten steht (wer, warum, was man davon hat): „{teaser}“")
    return out


def lektorat(ctx: Kontext, story_id: int, entwurf: dict, job_id: int | None = None,
             befunde: list[str] | None = None) -> tuple[list[LektoratHinweis], list[str]]:
    """(Hinweise des Modells, Vermerke). `befunde` sind die Treffer der Regeln (Zahl ohne Beleg, zu nah an der Quelle,
    Tabu-Wendung), damit das Modell dafür gleich einen Ersatz vorschlägt."""
    if ctx.claude is None:
        return [], []
    user = json_block("entwurf", {k: entwurf.get(k) for k in ("titel", "teaser", "inhalt_html")})
    user += "\n\n" + json_block("befunde", befunde or [])
    try:
        antwort = ctx.claude.call("lektorat", prompts.redaktion() + "\n\n" + prompts.load_prompt("lektorat"), user,
                                  LektoratErgebnis, story_id=story_id, job_id=job_id)
    except BudgetErschoepft:
        return [], ["Lektorat übersprungen: Budget erreicht"]
    return (list(antwort.daten.hinweise[:12]) if antwort.ok else []), []


def als_text(h: LektoratHinweis) -> str:
    return f"Lektorat ({h.art}): „{h.stelle[:80]}“ → {(h.ersatz or h.vorschlag)[:160]}"


_QUELLE_RE = re.compile(r'<p class="quelle">.*?</p>', re.S | re.I)


def _aufraeumen(html_text: str) -> str:
    """Nach dem Streichen: doppelte Leerzeichen und leere Absätze weg."""
    t = re.sub(r" {2,}", " ", html_text)
    t = re.sub(r"(<(?:p|li)>) +", r"\1", re.sub(r" +(</(?:p|li)>)", r"\1", t))
    return re.sub(r"<(p|li)></\1>\s*", "", t)


_LINK_RE = re.compile(r"https?:|www\.|@", re.I)


def _zahlen_passen(feld: str, stelle: str, ersatz: str, orte: dict[str, str]) -> bool:
    """Im Text bleiben die Zahlen gleich. Wird Titel oder Teaser ganz ersetzt, dürfen welche wegfallen oder aus dem
    Beitrag dazukommen, aber keine, die nirgends darin steht."""
    neu = _zahlen(ersatz).keys()
    if feld in ("titel", "teaser") and stelle == orte[feld].strip():
        return neu <= _zahlen(f"{orte['titel']} {orte['teaser']} {_text(orte['inhalt_html'])}").keys()
    return neu == _zahlen(stelle).keys()


def einarbeiten(felder: dict, hinweise: list[LektoratHinweis], gesperrt: list[str] | None = None
                ) -> tuple[dict, list[LektoratHinweis], list[LektoratHinweis]]:
    """(neue Felder, eingearbeitet, offen). Übernommen wird nur, was ohne Urteil geht: Die Stelle kommt genau einmal
    vor (Titel, Teaser oder Haupttext, nicht in der Quellenzeile), der Ersatz ist reiner Text mit denselben Zahlen,
    ohne Link und nicht aufgefüllt; gestrichen werden nur ganze Sätze im Haupttext. `gesperrt`: vom Faktencheck
    beanstandete Sätze bleiben wortgleich, sonst fände die zweite KI sie zum Streichen nicht mehr."""
    from .pruefer import MIN_WOERTER, _woerter, satz_streichen

    neu, erledigt, offen = dict(felder), [], []
    for h in hinweise:
        stelle, ersatz = h.stelle.strip(), " ".join(h.ersatz.split())
        html_text = neu.get("inhalt_html") or ""
        orte = {"titel": neu.get("titel") or "", "teaser": neu.get("teaser") or "",
                "inhalt_html": _QUELLE_RE.sub("", html_text)}
        feld = next((k for k, v in orte.items() if stelle and stelle in v), "")
        ok = (len(stelle) >= 3 and bool(feld) and "<" not in stelle and sum(v.count(stelle) for v in orte.values()) == 1
              and html_text.count(stelle) <= 1 and (feld != "inhalt_html" or stelle in _text(html_text)) and not any(stelle in s or s in stelle for s in gesperrt or [] if s))
        if ok and h.aktion == "ersetzen":
            ok = (bool(ersatz) and ersatz != stelle and not re.search(r"[<>]", ersatz) and not _LINK_RE.search(ersatz)
                  and _zahlen_passen(feld, stelle, ersatz, orte) and len(ersatz) <= 1.5 * len(stelle) + 30)
            wert = (neu.get(feld) or "").replace(stelle, escape(ersatz, quote=False) if feld == "inhalt_html" else ersatz) if ok else ""
        elif ok and h.aktion == "streichen":
            ohne = satz_streichen(html_text, stelle)
            ok = feld == "inhalt_html" and len(stelle) > 20 and stelle[-1] in ".!?…" and ohne is not None
            wert = _aufraeumen(ohne) if ok else ""
            ok = ok and _woerter(wert) >= MIN_WOERTER
        else:
            ok = False
        if ok:
            neu[feld] = wert
            erledigt.append(h)
        else:
            offen.append(h)
    return neu, erledigt, offen
