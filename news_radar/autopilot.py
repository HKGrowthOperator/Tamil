"""Autopilot: Veröffentlichen ohne Einzelfreigabe (docs/vertrag/festlegung-autopilot.md, Ja von Luis 18.12.2026).

  python -m news_radar autopilot lauf|status      ·  Dienst: Aufgabe `autopilot` alle 3 Minuten, nur mit Schalter an

Funktionsschalter `RADAR_AUTOPILOT` (Standard aus, nur „an“, „1“, „ja“). Mit an gibt der Radar Entwürfe selbst frei,
die alle Regeln A1–A7 erfüllen; der Publisher veröffentlicht sie beim nächsten Lauf wie eine Freigabe im Cockpit.

Ablauf je neuem Entwurf (Status „neu“, nach der Startmarke):
  1. Regeln A1–A7 prüfen. Verletzt → „wartet auf Freigabe: <Gründe>“ (manuelle Prüfstufe nach §8), sichtbar im Cockpit.
  2. Erfüllt → vorgemerkt: „geht um HH:MM automatisch raus“ (Wartezeit `RADAR_AUTOPILOT_WARTEN_MIN`, Standard 30;
     fiele der Zeitpunkt in die Ruhezeit 23–6 Uhr Europe/Berlin, dann 6 Uhr).
  3. Nach Ablauf: alle Regeln erneut, unmittelbar davor die Stopp-Schalter „autopilot“ und „website“ (bzw. „alles“),
     dann Freigabe über denselben Weg wie im Cockpit (`freigabe.freigeben`, von „autopilot“, nur aus „neu“, nur auf dem
     vorgemerkten Stand) mit Protokollzeile: Agent, Regelfassung, bestandene Regeln.
  Fasst ein Mensch den Entwurf an (bearbeiten, zurückstellen, ablehnen, freigeben, Lizenz, Bild – jede Protokollzeile
  mit Auslöser „person“, oder ein anderer Status als „neu“), bleibt er beim Menschen. Ändert der Radar selbst den
  Inhalt in der Wartezeit (neuer Stand ohne Person), beginnt die Wartezeit neu.

Ruhte der Lauf länger als zwei Takte (`LUECKE`, Schalter war aus, Dienst stand), beginnt für eine Vormerkung die
Wartezeit neu – sie geht nie hinaus, ohne dass sie im Cockpit die volle Wartezeit sichtbar war. Ein Stopp „autopilot“
oder „website“ setzt die Vormerkung auf „wartet“ (A7); nach dem Lösen beginnt die Wartezeit ebenfalls neu. Deshalb
hat die Dienst-Aufgabe keine Stopp-Kanäle: Sie läuft im Stopp weiter, gibt aber nichts frei.

Zielseite: Zeigt WP_URL (oder der letzte veröffentlichte Beitrag) auf tamil.de, wartet alles beim Menschen, bis KBS
zugestimmt hat (`RADAR_AUTOPILOT_KBS=ja`). Auf dem Testsystem reicht `RADAR_AUTOPILOT=an` (Luis, 28.12.2026).

Startmarke: Beim ersten Lauf merkt sich der Autopilot die höchste Entwurfsnummer; was davor angelegt wurde, ist
Altbestand und bleibt von Hand (wie R9 im Social-Regelwerk).
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Mapping
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from . import filtering, schalter
from .store import now_iso
from .workflow import repo

TZ = ZoneInfo("Europe/Berlin")
KANAL = "autopilot"
WER = "autopilot"
REGEL_FASSUNG = "autopilot-1 (Festlegung 18.12.2026)"
AN = ("an", "1", "ja")
LUECKE = timedelta(minutes=10)  # länger ohne Lauf: neue Wartezeit statt sofortiger Freigabe
STARTMARKE = "startmarke_entwurf"
REGELN = {
    "A1": "Redaktion v2 mit allen Gates",
    "A2": "keine offenen Hinweise",
    "A3": "kein heikles Thema",
    "A4": "Bild mit Lizenz",
    "A5": "Termin in der Zukunft",
    "A6": "Tagesgrenze",
    "A7": "Budget und Stopp-Schalter",
}
# Hinweise, die nur berichten und nichts offen lassen (A2). Alles andere am Entwurf gilt als offen.
INFO_HINWEISE = (
    re.compile(r"^Geprüft von zweiter KI \("),
    re.compile(r"^Agent-Modus \("),
    re.compile(r"^Prüfer-Befund \((?:P3|P[123], behoben)"),
    re.compile(r"^Interner Link möglich: "),
    # SEO- und Längenhinweise sind nur Information (Luis, 18.12.2026, „Nur Information“)
    re.compile(r"^Meta-Beschreibung nur \d+ Zeichen"),
    re.compile(r"^SEO-Vorschlag übersprungen: "),
    re.compile(r"^Länge: \d+ Wörter, Regel "),
    re.compile(r"^Langer Text \(\d+ Wörter\) ohne Zwischenüberschrift"),
    # Berichte über Erledigtes: danach lief die Prüfung der zweiten KI erneut, bzw. die Aussage steht nicht im Text
    re.compile(r"^Lektorat eingearbeitet: \d+ "),
    re.compile(r"^Lektorat-Frage geklärt \(zweite KI\)"),
    re.compile(r"^(?:Faktencheck|Zweite KI): Text nach Beanstandung einmal überarbeitet$"),
    re.compile(r"^C\d+ \(unbestaetigt\) bleibt aus dem Text: "),
    re.compile(r"^Recherche: Claim verworfen – "),
    re.compile(r"^Nachrecherche Runde \d+ von \d+: "),
)
# Nur auf dem Testsystem (Umfang „weit“, abschaltbar mit RADAR_AUTOPILOT_UMFANG=eng): Angaben, die die Quelle nicht nennt (der Text behauptet dazu nichts), und
# Kinolisten aus den Programmen der Kinos. Fehlen Beginn, Stadt oder Land eines Termins, wartet er weiter.
WEIT_HINWEISE = (
    re.compile(r"^Fehlt: "),
    re.compile(r"^Termin-Angaben fehlen: (?:(?:Ende|Veranstalter|Eintritt)(?:, )?)+ – "),
    re.compile(r"^Kino-Vorlage ohne KI: "),
    # Ein weiteres Haus berichtet dasselbe, während der Entwurf wartet: Gerade vielbeachtete Themen blieben sonst immer
    # liegen. Spricht die neue Quelle von einer Absage, hält A5 an.
    re.compile(r"^Neue Quelle: \S"),
    # Kurzmeldung: Nur Belegtes steht im Text, der Rest ist genannt und fehlt dort (wie „C4 (unbestaetigt) bleibt aus dem Text“)
    re.compile(r"^Kurzmeldung nur aus belegten Aussagen \(zweite KI: "),
    re.compile(r"^Nicht im Text, weil nicht belegt: "),
    # gleichbedeutend mit den beiden ersten: Die Angabe steht nicht im Termin; die Länge ist schon angepasst
    re.compile(r"^Termin: (?:Ende|Veranstalter|Eintritt) .+ steht in keinem Dokument – nicht übernommen$"),
    re.compile(r"^Kein Volltext der Quelle verfügbar – höchstens \d+–\d+ Wörter"),
)


@dataclass(frozen=True)
class Konfig:
    an: bool = False
    warten_min: int = 30
    tag: int = 10
    ruhe_von: int = 23
    ruhe_bis: int = 6
    kbs: bool = False  # Zustimmung von KBS liegt vor (RADAR_AUTOPILOT_KBS): erst dann auch auf der echten tamil.de
    min_woerter: int = 40  # kürzere Artikel wartet ein Mensch ab (RADAR_AUTOPILOT_MIN_WOERTER, 0 = aus)
    weit: bool = False  # kleine Lücken und Kinolisten halten nicht an; wirkt nie auf tamil.de (siehe `umfang_weit`)


def _zahl(wert, standard: int, minimum: int = 0) -> int:
    try:
        n = int(str(wert).strip())
    except (TypeError, ValueError):
        return standard
    return n if n >= minimum else standard


def konfig(env: Mapping[str, str] | None = None) -> Konfig:
    import os

    env = os.environ if env is None else env
    return Konfig(an=(env.get("RADAR_AUTOPILOT") or "").strip().lower() in AN,
                  warten_min=_zahl(env.get("RADAR_AUTOPILOT_WARTEN_MIN"), 30),
                  tag=_zahl(env.get("RADAR_AUTOPILOT_TAG"), 10),
                  kbs=(env.get("RADAR_AUTOPILOT_KBS") or "").strip().lower() in AN,
                  min_woerter=_zahl(env.get("RADAR_AUTOPILOT_MIN_WOERTER"), 40),
                  weit=(env.get("RADAR_AUTOPILOT_UMFANG") or "weit").strip().lower() == "weit")


# ---- Zielseite ----------------------------------------------------------------------------------

def _echte_seite(url: str | None) -> bool:
    """Zeigt die Adresse auf tamil.de (oder eine Unteradresse davon)?"""
    url = (url or "").strip()
    try:
        host = (urlsplit(url if "://" in url else f"//{url}").hostname or "").rstrip(".").lower()
    except ValueError:
        return True  # unlesbare Adresse: im Zweifel gesperrt
    return host == "tamil.de" or host.endswith(".tamil.de")


def _ziel_tamil_de(store, settings) -> bool:
    """Zielt der Radar auf die echte tamil.de? Neben WP_URL zählt die Adresse, die WordPress dem zuletzt
    veröffentlichten Beitrag gab: Zieht die Domain um und WP_URL bleibt stehen, greift die Sperre trotzdem."""
    row = store.db.execute("SELECT wp_link FROM drafts WHERE status = 'veroeffentlicht' AND COALESCE(wp_link, '') != '' "
                           "ORDER BY veroeffentlicht_at DESC, id DESC LIMIT 1").fetchone()
    return _echte_seite(settings.wp_url) or bool(row and _echte_seite(row["wp_link"]))


def umfang_weit(store, settings, konf: Konfig) -> bool:
    """Gelten die weiteren Regeln? Nur auf dem Testsystem (01.01.2027); auf tamil.de bleiben die bestätigten Regeln,
    auch mit dem Ja von KBS."""
    return konf.weit and not _ziel_tamil_de(store, settings)


def zielsperre(store, settings, konf: Konfig) -> str:
    """Grund, warum der Autopilot auf dieser Zielseite nichts freigibt, sonst leer. Entscheidung Luis 28.12.2026: auf dem
    Testsystem ja, auf der echten tamil.de erst mit dem Ja von KBS."""
    if not konf.kbs and _ziel_tamil_de(store, settings):
        return "Zielseite tamil.de: erst mit Zustimmung von KBS (RADAR_AUTOPILOT_KBS)"
    return ""


# ---- Zeit ---------------------------------------------------------------------------------------

def _utc(t: datetime) -> datetime:
    return t.astimezone(timezone.utc)


def _iso(t: datetime) -> str:
    return _utc(t).isoformat(timespec="seconds")


def _zeit(wert: str | None) -> datetime | None:
    if not wert:
        return None
    try:
        t = datetime.fromisoformat(wert)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def in_ruhe(t: datetime, konf: Konfig) -> bool:
    h = t.astimezone(TZ).hour
    if konf.ruhe_von == konf.ruhe_bis:
        return False
    if konf.ruhe_von > konf.ruhe_bis:
        return h >= konf.ruhe_von or h < konf.ruhe_bis
    return konf.ruhe_von <= h < konf.ruhe_bis


def ende_ruhe(t: datetime, konf: Konfig) -> datetime:
    """Der nächste Zeitpunkt `ruhe_bis` Uhr (Europe/Berlin) ab t."""
    lokal = t.astimezone(TZ)
    ziel = lokal.replace(hour=konf.ruhe_bis, minute=0, second=0, microsecond=0)
    if ziel < lokal:
        ziel = (lokal + timedelta(days=1)).replace(hour=konf.ruhe_bis, minute=0, second=0, microsecond=0)
    return ziel


def faellig_ab(jetzt: datetime, konf: Konfig) -> datetime:
    t = jetzt + timedelta(minutes=konf.warten_min)
    return ende_ruhe(t, konf) if in_ruhe(t, konf) else t


def uhrzeit(wert: str | None) -> str:
    t = _zeit(wert)
    return t.astimezone(TZ).strftime("%H:%M") if t else ""


def _tagesbeginn(jetzt: datetime) -> str:
    lokal = jetzt.astimezone(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    return _iso(lokal)


def heute_freigegeben(store, jetzt: datetime) -> int:
    return store.db.execute("SELECT COUNT(*) FROM autopilot WHERE zustand = 'freigegeben' AND freigegeben_at >= ?",
                            (_tagesbeginn(jetzt),)).fetchone()[0]


# ---- Regeln A1–A7 -------------------------------------------------------------------------------

def _r(ok: bool, grund: str) -> dict:
    return {"ok": ok, "grund": grund}


def _text(html_text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", html_text or "")).split())


def _nur_ueber_link(store, story_id: int, kern: list) -> bool:
    """Hängt eine Kernaussage an einer Seite, die der Radar nur kennt, weil ein anderes Dokument auf sie verweist?

    Wer eine Falschmeldung streut, nennt darin einfach seine zweite Seite: Dann kämen beide „unabhängigen“ Quellen aus
    einer Hand (02.01.2027). Im Cockpit zählt die Seite weiter als Beleg, von selbst geht der Beitrag nicht online."""
    from .agents.factcheck import support

    alle = {doc.doc_key: doc for doc in repo.dokumente(store, story_id)}
    verlinkt = {k for k, doc in alle.items() if doc.quelle == "Nachrecherche (dokumente)" and not doc.primaer}
    rest = {k: doc for k, doc in alle.items() if k not in verlinkt}
    return any(verlinkt & set(c.quellen) and support(c, rest, set()) != "bestaetigt" for c in kern)


def _a1(store, d: dict, story: dict | None, weit: bool = False) -> dict:
    if not d.get("story_id") or story is None:
        return _r(False, "nicht aus der Redaktion v2 (keine Story)")
    if story.get("status") != "fertig":
        return _r(False, f"Story im Zustand „{story.get('status')}“")
    if weit and d.get("typ") == "kino_termine" and story.get("typ") == "kino":
        return _r(True, "Kinoliste aus den Programmen der Kinos, feste Vorlage ohne KI")
    claims = repo.claims(store, d["story_id"])
    kern = [c for c in claims if c.kern]
    if not kern or any(c.support != "bestaetigt" for c in kern):
        return _r(False, "Kernaussagen nicht alle aus bestätigten Claims")
    if _nur_ueber_link(store, d["story_id"], kern):
        return _r(False, "zweite Quelle nur über einen Link in der ersten gefunden – bitte prüfen, ob sie unabhängig ist")
    pruefungen = [v for v in repo.fassungen(store, story_id=d["story_id"]) if v["rolle"] == "pruefung"]
    if not pruefungen:
        return _r(False, "keine Prüfung der zweiten KI (Fassung „pruefung“)")
    inhalt = pruefungen[-1]["inhalt"]
    block = inhalt.get("pruefung") if isinstance(inhalt, dict) else None
    if isinstance(block, dict):  # Agent-Modus: Block der zweiten KI mit Befunden
        if block.get("urteil") == "nicht_importieren":
            return _r(False, "zweite KI: nicht importieren")
        offen = [b for b in block.get("befunde") or [] if isinstance(b, dict) and b.get("schwere") in ("P1", "P2")
                 and not b.get("behoben")]
        if offen:
            return _r(False, f"zweite KI: offene Befunde {', '.join(b['schwere'] for b in offen)}")
    if not any(str(h).startswith("Geprüft von zweiter KI (") for h in d.get("hinweise") or []):
        return _r(False, "Vermerk der zweiten KI fehlt am Entwurf")
    return _r(True, "Story geprüft, Kernaussagen bestätigt, zweite KI ohne offene P1/P2")


def _a2(d: dict, weit: bool = False, min_woerter: int = 0) -> dict:
    # Ein Längenhinweis ist nur Information (Luis, 18.12.2026). Bleibt aber nur ein Satz übrig, steht auf der Website kein
    # Beitrag mehr (Gesamtprobe 02.01.2027: 13 Wörter gingen online). Termine und Kinolisten leben von ihren Angaben.
    woerter = len(_text(d.get("inhalt_html") or "").split())
    if woerter < min_woerter and d.get("typ") not in ("event", "kino_termine"):
        return _r(False, f"Text hat nur {woerter} Wörter (mindestens {min_woerter})")
    muster = INFO_HINWEISE + (WEIT_HINWEISE if weit else ())
    offen = [h for h in d.get("hinweise") or [] if not any(m.match(str(h)) for m in muster)]
    if offen:
        mehr = f" (+{len(offen) - 1} weitere)" if len(offen) > 1 else ""
        return _r(False, f"„{str(offen[0])[:120]}“{mehr}")
    return _r(True, "keine offenen Hinweise")


def _urteil_heikel(store, d: dict) -> dict:
    """Urteil der zweiten KI, ob das Thema heikel ist; fehlt es in der letzten Prüfung, gilt es als offen. Über alle
    Prüfrunden zählt die strengste Antwort: „unklar“ wird durch eine Überarbeitung des Textes nicht zu „nein“."""
    pruefungen = [v for v in repo.fassungen(store, story_id=d["story_id"]) if v["rolle"] == "pruefung"] \
        if d.get("story_id") else []
    urteile = [i["pruefung"] if isinstance(i.get("pruefung"), dict) else i  # Agent-Modus: im Block
               for i in (v["inhalt"] for v in pruefungen) if isinstance(i, dict)]
    for stufe in ("ja", "unklar"):
        if strenger := next((u for u in urteile if u.get("heikel") == stufe), None):
            return strenger
    return urteile[-1] if urteile and isinstance(pruefungen[-1]["inhalt"], dict) else {}


def _a3(store, settings, d: dict, story: dict | None, weit: bool = False) -> dict:
    from .agents.factcheck import sensibel_treffer
    from .bilder import heikel_mehrsprachig
    from .social import regelwerk

    if story and story.get("sensibel"):
        return _r(False, "Story als sensibel markiert")
    if any(str(h).startswith("Sensibles Thema") for h in d.get("hinweise") or []):
        return _r(False, "Hinweis „Sensibles Thema“")
    namen = [c.label for c in settings.categories if c.slug == d.get("kategorie")]
    texte = [t for t in (d.get("titel"), d.get("teaser"), _text(d.get("inhalt_html") or ""), *(d.get("schlagworte") or []),
                         d.get("kategorie"), *namen, (story or {}).get("titel")) if isinstance(t, str) and t.strip()]
    treffer = next((w for w in (sensibel_treffer(t, d.get("kategorie") or "") for t in texte) if w), "") or regelwerk.heikel_wort(
        texte, regelwerk.aktuell(store)) or heikel_mehrsprachig(texte)
    if treffer:
        return _r(False, f"heikles Thema („{treffer}“) – immer von Hand")
    # Berichte über Gedenkanlässe mit LTTE-Bezug nennen „LTTE“ oft nicht; als Termin sind sie ohnehin gesperrt (13.11.)
    if d.get("kategorie") != "kino" and filtering.gedenkbegriff(" ".join(texte), "", settings):
        return _r(False, "heikles Thema (Gedenkanlass mit möglichem LTTE-Bezug) – immer von Hand")
    if weit and d.get("typ") == "kino_termine":
        return _r(True, "Kinoliste nach fester Vorlage")
    # Die Wortliste kennt nur, was jemand hineingeschrieben hat („Mann aus Sri Lanka stirbt nach Streit“ ging durch):
    # ohne ein ausdrückliches „nein“ der zweiten KI geht nichts von selbst online (01.01.2027)
    urteil = _urteil_heikel(store, d)
    if urteil.get("heikel") != "nein":
        thema = str(urteil.get("heikel_grund") or "")[:80]
        return _r(False, f"heikles Thema nach Urteil der zweiten KI ({thema or 'ohne Begründung'}) – immer von Hand"
                  if urteil.get("heikel") == "ja" else "zweite KI hat nicht bestätigt, dass das Thema unbedenklich ist")
    return _r(True, "kein heikles Thema: Wortliste und zweite KI")


def _a4(store, settings, d: dict, weit: bool = False) -> dict:
    from . import lizenz

    if not d.get("bild_datei"):
        return _r(True, "kein Bild")
    gesperrt = lizenz.sperre(store, d, settings)
    if gesperrt:
        return _r(False, gesperrt)
    asset = lizenz.asset_fuer(store, d) or {}
    if asset.get("lizenz_kuerzel") == "presse-redaktionell" and not (weit and settings.fotos_veranstalter):
        return _r(False, "Bild der Quelle ohne schriftliche Erlaubnis – gibt ein Mensch frei")
    ki = asset.get("herkunft") in ("ki", "pool") or asset.get("lizenz_kuerzel") == "ki-symbolbild"
    if ki and "KI-generiert" not in (d.get("bild_credit") or ""):
        return _r(False, "KI-Bild ohne Kennzeichnung im Nachweis")
    if d.get("bild_origin") == "karte":
        return _r(True, "Titelkarte")
    return _r(True, "KI-Bild gekennzeichnet, Lizenz vollständig" if ki else "Bild mit vollständigem Lizenz-Datensatz")


def _tag(wert: str) -> date | None:
    try:
        return date.fromisoformat(str(wert or "")[:10])
    except ValueError:
        return None


def _a5(d: dict, jetzt: datetime) -> dict:
    """Termine nur mit Datum in der Zukunft; ein Termin nur mit Datum (ohne Uhrzeit) von heute gilt als heute, nicht
    als vergangen. Kino nur, wenn jeder Spielort einen Spieltag (oder eine Laufzeit bis) ab heute hat."""
    from . import termine

    heute = jetzt.astimezone(TZ).date()
    if d.get("typ") == "event":
        wert = termine.iso_zeit(d.get("event_datum"))
        if not wert:
            return _r(False, "Termin ohne lesbares Datum")
        if "T" in wert:
            beginn = datetime.fromisoformat(wert).replace(tzinfo=TZ)
            if beginn <= jetzt:
                return _r(False, f"Termin {wert.replace('T', ' ')} liegt nicht in der Zukunft")
        elif (_tag(wert) or date.min) < heute:
            return _r(False, f"Termin {wert} liegt in der Vergangenheit")
        return _r(True, f"Termin {wert.replace('T', ' ')} in der Zukunft")
    if d.get("typ") == "kino_termine":
        fakten = d.get("fakten") if isinstance(d.get("fakten"), dict) else {}
        kinos = fakten.get("kinos") if isinstance(fakten.get("kinos"), list) else []
        if not kinos:
            return _r(False, "Kino ohne Spielorte")
        for k in kinos:
            if not isinstance(k, dict):
                return _r(False, "Kino-Spielort nicht lesbar")
            tage = [_tag(t) for t in k.get("termine") or [] if t]
            bis = _tag(k.get("bis") or "")
            if not any(t and t >= heute for t in tage) and not (bis and bis >= heute):
                return _r(False, f"Kino „{k.get('kino', '')}“ ohne Spieltag ab heute")
        return _r(True, "Spieltage ab heute")
    return _r(True, "kein Termin")


def _a5_absage(store, d: dict, ergebnis: dict) -> dict:
    """Spricht eine Quelle der Story von Absage oder Verschiebung und der Beitrag nicht, wartet der Termin."""
    from .waechter import absage_quelle

    if not ergebnis["ok"] or d.get("typ") != "event":
        return ergebnis
    q = absage_quelle(store, d)
    return _r(False, f"Termin vielleicht abgesagt oder verschoben: „{(q['titel'] or q['auszug'] or '')[:120]}“") if q else ergebnis


KINO_BIS = 18  # Uhr: bis dahin höchstens die Hälfte der Selbst-Freigaben für Kinolisten


def _a6(store, konf: Konfig, jetzt: datetime, d: dict | None = None) -> dict:
    n = heute_freigegeben(store, jetzt)
    if n >= konf.tag:
        return _r(False, f"heute schon {n} Selbst-Freigaben (höchstens {konf.tag}, RADAR_AUTOPILOT_TAG)")
    if d and d.get("typ") == "kino_termine" and jetzt.astimezone(TZ).hour < KINO_BIS:
        kino = store.db.execute(  # am Starttag kommen oft mehr Filme als Plätze, Nachrichten stünden sonst bis morgen an
            "SELECT COUNT(*) FROM autopilot a JOIN drafts d ON d.id = a.draft_id WHERE a.zustand = 'freigegeben' AND "
            "a.freigegeben_at >= ? AND d.typ = 'kino_termine'", (_tagesbeginn(jetzt),)).fetchone()[0]
        if kino >= -(-konf.tag // 2):
            return _r(False, f"heute schon {kino} Kinolisten, weitere ab {KINO_BIS} Uhr (Plätze für andere Themen)")
    return _r(True, f"{n} von {konf.tag} heute, nicht {konf.ruhe_von}–{konf.ruhe_bis} Uhr")


def _a7(store, settings) -> dict:
    from .workflow import providers

    for kanal in (KANAL, "website"):
        s = schalter.sperre(store, kanal)
        if s is not None:
            return _r(False, f"Stopp-Schalter „{schalter.LABEL[s['kanal']]}“ angehalten")
    if providers.budget_fuer(settings, store).stand().get("stopp"):
        return _r(False, "Budget im Stopp")
    return _r(True, "Budget frei, kein Stopp-Schalter")


def pruefen(store, settings, d: dict, konf: Konfig, jetzt: datetime) -> dict[str, dict]:
    story = repo.story(store, d["story_id"]) if d.get("story_id") else None
    weit = umfang_weit(store, settings, konf)
    return {"A1": _a1(store, d, story, weit), "A2": _a2(d, weit, konf.min_woerter), "A3": _a3(store, settings, d, story, weit),
            "A4": _a4(store, settings, d, weit), "A5": _a5_absage(store, d, _a5(d, jetzt)), "A6": _a6(store, konf, jetzt, d),
            "A7": _a7(store, settings)}


def gruende(pruefung: dict[str, dict]) -> list[str]:
    return [f"{k} {REGELN[k]}: {v['grund']}" for k, v in pruefung.items() if not v["ok"]]


# ---- Speicher ----------------------------------------------------------------------------------

def eintrag(store, draft_id: int) -> dict | None:
    row = store.db.execute("SELECT * FROM autopilot WHERE draft_id = ?", (draft_id,)).fetchone()
    if row is None:
        return None
    d = dict(row)
    try:
        d["gruende"] = json.loads(d.get("gruende") or "[]")
    except ValueError:
        d["gruende"] = []
    return d


def _setzen(store, draft_id: int, zustand: str, jetzt: datetime, **felder) -> None:
    werte = {"zustand": zustand, "geprueft_at": _iso(jetzt), "regel_fassung": REGEL_FASSUNG, **felder}
    if isinstance(werte.get("gruende"), list):
        werte["gruende"] = json.dumps(werte["gruende"], ensure_ascii=False)
    spalten = ", ".join(werte)
    store._write(f"INSERT INTO autopilot (draft_id, {spalten}) VALUES (?, {', '.join('?' for _ in werte)}) "
                 f"ON CONFLICT(draft_id) DO UPDATE SET " + ", ".join(f"{k} = excluded.{k}" for k in werte),
                 (draft_id, *werte.values()))


def startmarke(store) -> int | None:
    row = store.db.execute("SELECT wert FROM autopilot_stand WHERE schluessel = ?", (STARTMARKE,)).fetchone()
    return int(row["wert"]) if row else None


def _startmarke_setzen(store) -> int:
    hoechste = store.db.execute("SELECT COALESCE(MAX(id), 0) FROM drafts").fetchone()[0]
    store._write("INSERT OR IGNORE INTO autopilot_stand (schluessel, wert, gesetzt) VALUES (?,?,?)",
                 (STARTMARKE, str(hoechste), now_iso()))
    marke = startmarke(store)
    repo.aktion(store, wer=WER, aktion="autopilot_startmarke", gegenstand_typ="autopilot", gegenstand_id=marke,
                kanal=KANAL, regel_fassung=REGEL_FASSUNG, ausloeser="agent",
                notiz=f"Entwürfe bis Nr. {marke} sind Altbestand und bleiben von Hand")
    return marke


def mensch_grund(store, d: dict) -> str:
    """Leer, solange kein Mensch den Entwurf angefasst hat; sonst, was er getan hat."""
    if d["status"] != "neu":
        return {"bearbeitet": "von Hand bearbeitet", "zurueckgestellt": "zurückgestellt", "abgelehnt": "abgelehnt",
                "freigegeben": "von Hand freigegeben"}.get(d["status"], f"Status „{d['status']}“")
    row = store.db.execute("SELECT wer, aktion FROM editorial_actions WHERE draft_id = ? AND ausloeser = 'person' "
                           "ORDER BY id DESC LIMIT 1", (d["id"],)).fetchone()
    return f"von {row['wer']} angefasst ({row['aktion']})" if row else ""


# ---- Lauf --------------------------------------------------------------------------------------

def _protokoll(store, d: dict, aktion: str, notiz: str) -> None:
    repo.aktion(store, wer=WER, aktion=aktion, draft_id=d["id"], story_id=d.get("story_id"), kanal=KANAL,
                regel_fassung=REGEL_FASSUNG, ausloeser="agent", notiz=notiz)


def _eins(store, settings, d: dict, konf: Konfig, jetzt: datetime, stats: Counter) -> None:
    from . import freigabe

    a = eintrag(store, d["id"])
    mensch = mensch_grund(store, d)
    if mensch:
        _setzen(store, d["id"], "beim_menschen", jetzt, gruende=[mensch], faellig_at=None)
        if a is not None:
            _protokoll(store, d, "autopilot_beim_menschen", f"{mensch} – keine Selbst-Freigabe")
        stats["beim_menschen"] += 1
        return
    p = pruefen(store, settings, d, konf, jetzt)
    verletzt = gruende(p)
    gesperrt = zielsperre(store, settings, konf)
    if gesperrt:
        verletzt.append(gesperrt)
    if verletzt:
        if a is None or a["zustand"] != "wartet" or a["gruende"] != verletzt:
            _setzen(store, d["id"], "wartet", jetzt, gruende=verletzt, faellig_at=None, stand=d["stand"])
            _protokoll(store, d, "autopilot_wartet", "; ".join(verletzt))
        stats["wartet"] += 1
        return
    zuletzt = _zeit(a["geprueft_at"]) if a else None
    geruht = a is not None and a["zustand"] == "vorgemerkt" and (zuletzt is None or jetzt - zuletzt > LUECKE)
    if a is None or a["zustand"] != "vorgemerkt" or a["stand"] != d["stand"] or geruht:
        faellig = faellig_ab(jetzt, konf)
        _setzen(store, d["id"], "vorgemerkt", jetzt, gruende=[], stand=d["stand"], faellig_at=_iso(faellig),
                vorgemerkt_at=_iso(jetzt))
        notiz = f"A1–A7 erfüllt, geht um {uhrzeit(_iso(faellig))} automatisch raus"
        if geruht:
            notiz += f" (Lauf ruhte seit {uhrzeit(a['geprueft_at'])} – neue Wartezeit)"
        _protokoll(store, d, "autopilot_vorgemerkt", notiz)
        stats["vorgemerkt"] += 1
        return
    faellig = _zeit(a["faellig_at"]) or jetzt
    if jetzt < faellig:
        _setzen(store, d["id"], "vorgemerkt", jetzt)  # nur „zuletzt geprüft“ (Takt) fortschreiben
        stats["vorgemerkt"] += 1
        return
    if in_ruhe(jetzt, konf):  # Ruhezeit (A6): verschieben auf das Ende der Ruhezeit
        _setzen(store, d["id"], "vorgemerkt", jetzt, faellig_at=_iso(ende_ruhe(jetzt, konf)))
        stats["vorgemerkt"] += 1
        return
    try:  # unmittelbar vor der Freigabe noch einmal die Schalter (A7 hat sie eben geprüft)
        schalter.pruefen(store, KANAL)
        schalter.pruefen(store, "website")
    except schalter.Gestoppt:
        stats["angehalten"] += 1
        return
    kurz = " · ".join(f"{k} {p[k]['grund'][:50]}" for k in ("A4", "A5", "A6"))
    aktion = freigabe.freigeben(store, settings, d, von=WER, stand=d["stand"], nur_aus=("neu",), ausloeser="agent",
                                kanal=KANAL, regel_fassung=REGEL_FASSUNG, notiz=f"A1–A7 bestanden · {kurz}")
    if not aktion:  # inzwischen geändert: der nächste Lauf entscheidet neu
        stats["geaendert"] += 1
        return
    _setzen(store, d["id"], "freigegeben", jetzt, freigegeben_at=_iso(jetzt), faellig_at=a["faellig_at"])
    store.event("aktion", id=d["id"], aktion=aktion, status="freigegeben", von=WER, autopilot=True)
    stats["freigegeben"] += 1


def lauf(store, settings, konf: Konfig | None = None, jetzt: datetime | None = None) -> dict:
    """Ein Lauf des Autopiloten (Dienst alle 3 Minuten). Ohne Schalter: nichts."""
    konf = konf or konfig()
    if not konf.an:
        return {}
    jetzt = jetzt or datetime.now(timezone.utc)
    marke = startmarke(store)
    if marke is None:
        marke = _startmarke_setzen(store)
    stats: Counter = Counter()
    ids = [r[0] for r in store.db.execute(
        "SELECT d.id FROM drafts d LEFT JOIN autopilot a ON a.draft_id = d.id WHERE d.id > ? AND "
        "((a.draft_id IS NULL AND d.status = 'neu') OR a.zustand IN ('wartet', 'vorgemerkt')) ORDER BY d.id",
        (marke,))]
    for draft_id in ids:
        d = store.get_draft(draft_id)
        if d is None:
            continue
        try:  # ein kaputter Entwurf hält die übrigen nicht auf
            _eins(store, settings, d, konf, jetzt, stats)
        except Exception as exc:  # noqa: BLE001
            import logging

            logging.getLogger(__name__).exception("Autopilot: Entwurf %s", draft_id)
            store.event("fehler", id=draft_id, schritt="autopilot", fehler=str(exc)[:300])
            stats["fehler"] += 1
    return dict(stats)


# ---- Anzeige (Cockpit, Digest) --------------------------------------------------------------------

def anzeige(store, d: dict, konf: Konfig) -> dict | None:
    """Was das Cockpit am Entwurf zeigt: {art, text} oder None (Schalter aus, Entwurf noch nicht geprüft)."""
    if not konf.an:
        return None
    a = eintrag(store, d["id"])
    if a is None:
        return None
    if a["zustand"] == "freigegeben":
        return {"art": "freigegeben", "text": f"vom Autopiloten freigegeben um {uhrzeit(a['freigegeben_at'])}"}
    if a["zustand"] == "beim_menschen":
        if d["status"] != "neu":
            return None
        return {"art": "mensch", "text": "Autopilot: bleibt beim Menschen – " + "; ".join(a["gruende"])}
    if d["status"] != "neu":
        return None
    if a["zustand"] == "wartet":
        return {"art": "wartet", "text": "wartet auf Freigabe: " + "; ".join(a["gruende"])}
    sperre = schalter.sperre(store, KANAL) or schalter.sperre(store, "website")
    if sperre is not None:
        return {"art": "wartet", "text": f"Autopilot angehalten (Stopp-Schalter „{schalter.LABEL[sperre['kanal']]}“) "
                                         "– geht nicht automatisch raus"}
    text = f"geht um {uhrzeit(a['faellig_at'])} automatisch raus"
    t = _zeit(a["faellig_at"])
    if t and t.astimezone(TZ).hour == konf.ruhe_bis and t.astimezone(TZ).minute == 0:
        text += f" (Ruhezeit {konf.ruhe_von}–{konf.ruhe_bis} Uhr)"
    return {"art": "vorgemerkt", "text": text}


def bericht(store, stunden: int = 24) -> dict:
    """Für den Digest: in den letzten `stunden` freigegeben, und was jetzt vorgemerkt ist oder wartet."""
    seit = _iso(datetime.now(timezone.utc) - timedelta(hours=stunden))

    def zeilen(sql: str, params: tuple) -> list[dict]:
        out = []
        for r in store.db.execute(sql, params):
            e = eintrag(store, r["draft_id"])
            out.append({**e, "titel": r["titel"], "status": r["status"]})
        return out

    return {
        "freigegeben": zeilen("SELECT a.draft_id, d.titel, d.status FROM autopilot a JOIN drafts d ON d.id = a.draft_id "
                              "WHERE a.zustand = 'freigegeben' AND a.freigegeben_at >= ? ORDER BY a.freigegeben_at",
                              (seit,)),
        "vorgemerkt": zeilen("SELECT a.draft_id, d.titel, d.status FROM autopilot a JOIN drafts d ON d.id = a.draft_id "
                             "WHERE a.zustand = 'vorgemerkt' AND d.status = 'neu' ORDER BY a.faellig_at", ()),
        "wartet": zeilen("SELECT a.draft_id, d.titel, d.status FROM autopilot a JOIN drafts d ON d.id = a.draft_id "
                         "WHERE a.zustand = 'wartet' AND d.status = 'neu' ORDER BY a.draft_id", ()),
    }
