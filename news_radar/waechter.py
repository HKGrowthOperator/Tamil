"""Wächter: merkt, wenn der Radar still steht, und sagt es – einmal je Problem, mit Handgriff und Entwarnung.

  python -m news_radar waechter [lauf|status]   ·  Zeitplan alle 10 Minuten  ·  Banner im Cockpit  ·  /api/bericht

Anlass: Vom 13.11.2026 an fehlte der Schlüssel der Modell-API; Scan und Cockpit liefen weiter, nur schrieb niemand mehr,
und es fiel wochenlang keinem auf. „Der Prozess läuft“ sagt also nichts darüber, ob Beiträge entstehen. Der Wächter
misst deshalb das Ergebnis (Scan fertig, Jobs bewegen sich, Entwürfe entstehen, Freigegebenes kommt an).

Nur lesen, kein Modellaufruf, keine Änderung am Betrieb. Nachrichten gehen an NOTIFY_WEBHOOK_URL; ohne Webhook stehen die
Meldungen im Cockpit und im Bericht. Schlägt die Zustellung fehl, versucht es der nächste Lauf wieder.

Stufen: stillstand (es entstehen oder erscheinen keine Beiträge; wird täglich erinnert) · warnung (Teil fällt aus)
"""

from __future__ import annotations

import logging
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from . import notify, schalter
from .config import Settings
from .store import now_iso
from .workflow import stoerung, zustand
from .workflow.providers import budget_fuer

log = logging.getLogger(__name__)

SCAN_STILL_MIN = 30
WORKER_STILL_MIN = 40  # eine Recherche darf bis zu 25 Minuten dauern
JOB_WARTET_STD = 3
UEBERLAST_MIN = 30
KEIN_ENTWURF_STD = 36
KEIN_FUND_STD = 48
QUELLE_STILL_STD = 48
QUELLE_STUMM_TAGE = {"news": 14}  # Termine und Kino haben Pausen: 45 Tage
FREIGABE_WARTET_MIN = 30
TOTE_JOBS = 3
STOPP_VERGESSEN_STD = 24
SICHERUNG_STD = 50
SPEICHER_FREI_MB = 500
ERINNERN_STD = 24


@dataclass
class Problem:
    id: str
    stufe: str  # stillstand | warnung
    titel: str
    text: str
    handgriff: str = ""


def _zeit(wert: str | None) -> datetime | None:
    try:
        t = datetime.fromisoformat(wert or "")
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _dauer(t: timedelta) -> str:
    minuten = int(t.total_seconds() // 60)
    if minuten < 120:
        return f"{minuten} Minuten"
    return f"{minuten // 60} Stunden" if minuten < 48 * 60 else f"{minuten // 1440} Tagen"


def _wert(store, sql: str, *params):
    row = store.db.execute(sql, params).fetchone()
    return row[0] if row else None


def pruefen(store, settings: Settings, jetzt: datetime | None = None) -> list[Problem]:
    """Alle Probleme in diesem Augenblick, Stillstand zuerst."""
    jetzt = jetzt or datetime.now(timezone.utc)
    vor = lambda **kw: (jetzt - timedelta(**kw)).isoformat(timespec="seconds")  # noqa: E731
    out: list[Problem] = []
    sperre = schalter.sperre(store, "redaktion")
    if sperre is not None:
        seit = _zeit(sperre.get("seit"))
        if seit and jetzt - seit > timedelta(hours=STOPP_VERGESSEN_STD):
            out.append(Problem("stopp_vergessen", "warnung", "Redaktion ist noch angehalten",
                               f"Der Schalter „{schalter.LABEL[sperre['kanal']]}“ steht seit {_dauer(jetzt - seit)} auf "
                               "Stopp; es wird nichts gesucht und nichts geschrieben.",
                               "Im Cockpit unter Schalter wieder einschalten, wenn der Grund erledigt ist."))
    else:
        out += _scan(store, settings, jetzt, vor) + _redaktion(store, settings, jetzt, vor)
    out += _budget(store, settings) + _website(store, settings, vor) + _absagen(store, jetzt) + _betrieb(store, settings, jetzt, vor)
    return sorted(out, key=lambda p: p.stufe != "stillstand")


def _scan(store, settings: Settings, jetzt: datetime, vor) -> list[Problem]:
    out = []
    letzter = _zeit(_wert(store, "SELECT MAX(finished_at) FROM runs"))
    begonnen = _zeit(_wert(store, "SELECT MIN(started_at) FROM runs"))
    bezug = letzter or begonnen
    if bezug and jetzt - bezug > timedelta(minutes=SCAN_STILL_MIN):
        return [Problem("scan_steht", "stillstand", "Die Suche läuft nicht mehr",
                        f"Seit {_dauer(jetzt - bezug)} ist kein Durchlauf der Suche fertig geworden.",
                        "App „tamil.de“ in Coolify neu starten; hilft das nicht, das Protokoll der App ansehen.")]
    fund = _zeit(_wert(store, "SELECT MAX(erstellt) FROM stories WHERE herkunft != 'nachtrag'"))
    if fund and jetzt - fund > timedelta(hours=KEIN_FUND_STD):
        out.append(Problem("kein_fund", "warnung", "Keine neuen Funde",
                           f"Die Suche läuft, hat aber seit {_dauer(jetzt - fund)} keine neue Meldung ergeben.",
                           "Im Cockpit unter Quellen nachsehen, ob viele Quellen gestört sind."))
    aktiv = {s.name for s in settings.sources}
    stand = [s for s in store.source_status_all() if s["name"] in aktiv]
    grenze = jetzt - timedelta(hours=QUELLE_STILL_STD)
    # gestört heißt: zuletzt ein Fehler und seit zwei Tagen kein gelungener Abruf
    still = [s["name"] for s in stand if s.get("error_msg") and max(
        _zeit(s["last_ok"]) or grenze, _zeit(s.get("last_treffer")) or grenze) <= grenze]
    if still and len(still) * 2 >= len(aktiv):
        out.append(Problem("quellen_aus", "stillstand", "Die meisten Quellen antworten nicht",
                           f"{len(still)} von {len(aktiv)} Quellen liefern seit zwei Tagen nichts.",
                           "Netzzugang des Servers prüfen; Einzelheiten im Cockpit unter Quellen."))
    elif still:
        out.append(Problem("quellen_gestoert", "warnung", f"{len(still)} {'Quelle' if len(still) == 1 else 'Quellen'} gestört",
                           "Seit zwei Tagen kein gelungener Abruf: " + ", ".join(sorted(still)[:6])
                           + (f" und {len(still) - 6} weitere" if len(still) > 6 else "") + ".",
                           "Im Cockpit unter Quellen die Fehlermeldung ansehen; die Adresse hat sich oft geändert."))
    # verstummt heißt: der Abruf gelingt, aber es kommt nichts mehr an (Seite umgebaut) – sonst sähe alles gesund aus
    art = {s.name: s.kind for s in settings.sources}
    stumm = [s["name"] for s in stand if not s.get("error_msg") and (
        bezug := _zeit(s.get("last_treffer")) or _zeit(s.get("erster_ok"))) and jetzt - bezug > timedelta(
            days=QUELLE_STUMM_TAGE.get(art[s["name"]], 45))]
    if stumm:
        out.append(Problem("quellen_stumm", "warnung", f"{len(stumm)} {'Quelle liefert' if len(stumm) == 1 else 'Quellen liefern'} nichts mehr",
                           "Der Abruf gelingt, aber seit Wochen kommt keine Meldung an: " + ", ".join(sorted(stumm)[:6])
                           + (f" und {len(stumm) - 6} weitere" if len(stumm) > 6 else "") + ".",
                           "Seite im Browser öffnen: Stehen dort neue Meldungen, hat sich ihr Aufbau geändert."))
    return out


def _redaktion(store, settings: Settings, jetzt: datetime, vor) -> list[Problem]:
    if settings.workflow != "v2":
        return []
    faellig = _wert(store, "SELECT COUNT(*) FROM workflow_jobs WHERE status = 'offen'")
    if not settings.modell_aktiv:
        return [Problem("kein_schluessel", "stillstand", "Es wird nichts geschrieben: der Schlüssel fehlt",
                        "ANTHROPIC_API_KEY ist nicht gesetzt. Die Suche sammelt weiter, aber kein Fund wird zum Beitrag"
                        + (f"; {faellig} Aufgaben warten." if faellig else "."),
                        "In Coolify bei der App „tamil.de“ die Variable ANTHROPIC_API_KEY eintragen und neu starten.")]
    out = []
    s = stoerung.stand(store)
    if s and s["art"] == "zugang":
        out.append(Problem("api_zugang", "stillstand", "Es wird nichts geschrieben: Zugang zur KI abgelehnt",
                           f"Meldung des Anbieters: {s['text'][:200]}",
                           "Guthaben, Limit und Schlüssel bei Anthropic prüfen. Danach geht es von selbst weiter "
                           "(spätestens nach zehn Minuten), es geht nichts verloren."))
    elif s and (jetzt - (_zeit(s["seit"]) or jetzt)) > timedelta(minutes=UEBERLAST_MIN):
        out.append(Problem("api_ueberlast", "warnung", "Die KI ist nicht erreichbar",
                           f"Seit {_dauer(jetzt - _zeit(s['seit']))} scheitern die Aufrufe beim Anbieter; der Radar "
                           "probiert es weiter.", "Abwarten; Stand des Anbieters: status.claude.com"))
    puls = zustand.puls_alter(store, jetzt)
    wartend = _zeit(_wert(store, "SELECT MIN(naechster_versuch) FROM workflow_jobs WHERE status = 'offen'"))
    bewegt = _zeit(_wert(store, "SELECT MAX(aktualisiert) FROM workflow_jobs WHERE status != 'offen'"))
    liegt = wartend is not None and jetzt - wartend > timedelta(hours=JOB_WARTET_STD) and (
        bewegt is None or jetzt - bewegt > timedelta(hours=JOB_WARTET_STD))
    if puls is not None and puls > WORKER_STILL_MIN * 60 or (liegt and not s):
        seit = timedelta(seconds=puls) if puls is not None and puls > WORKER_STILL_MIN * 60 else jetzt - wartend
        out.append(Problem("worker_steht", "stillstand", "Die Redaktion arbeitet nicht",
                           f"Seit {_dauer(seit)} wurde keine Aufgabe mehr bearbeitet, {faellig} warten.",
                           "App „tamil.de“ in Coolify neu starten."))
    tot = _wert(store, "SELECT COUNT(*) FROM workflow_jobs WHERE status = 'tot' AND aktualisiert >= ?", vor(hours=24))
    if tot >= TOTE_JOBS:
        fehler = _wert(store, "SELECT fehler FROM workflow_jobs WHERE status = 'tot' AND aktualisiert >= ? "
                              "GROUP BY fehler ORDER BY COUNT(*) DESC LIMIT 1", vor(hours=24)) or ""
        out.append(Problem("tote_jobs", "warnung", f"{tot} Aufgaben abgebrochen",
                           f"In 24 Stunden sind {tot} Schritte dreimal gescheitert. Häufigster Grund: {fehler[:160]}",
                           "Im Cockpit unter Warteschlange ansehen und „Erneut“ drücken."))
    entwurf = _zeit(_wert(store, "SELECT MAX(created_at) FROM drafts WHERE typ != 'kino_termine' AND herkunft != 'nachtrag'"))
    storys = _wert(store, "SELECT COUNT(*) FROM stories WHERE typ NOT IN ('kino', 'uebersicht') AND herkunft != 'nachtrag' AND erstellt >= ? "
                          "AND erstellt <= ?", vor(hours=KEIN_ENTWURF_STD), vor(hours=1))
    # erst, wenn die KI seit einem Tag schreibt: gleich nach dem Eintragen des Schlüssels gibt es noch keinen Beitrag
    schreibt_seit = _zeit(_wert(store, "SELECT MIN(ts) FROM agent_usage WHERE status = 'ok' AND provider = 'anthropic' "
                                       "AND ts >= ?", vor(days=4)))
    if storys and not out and schreibt_seit and jetzt - schreibt_seit > timedelta(hours=24) and (entwurf is None or jetzt - entwurf > timedelta(hours=KEIN_ENTWURF_STD)):
        gruende = [f"{(n or 'ohne Grund').split(':')[0][:60]} ({z}×)" for n, z in store.db.execute(
            "SELECT notiz, COUNT(*) n FROM stories WHERE status = 'verworfen' AND aktualisiert >= ? GROUP BY "
            "substr(notiz, 1, 40) ORDER BY n DESC LIMIT 3", (vor(hours=KEIN_ENTWURF_STD),))]
        out.append(Problem("kein_entwurf", "stillstand", "Aus Funden werden keine Beiträge",
                           f"{storys} Funde in {KEIN_ENTWURF_STD} Stunden, aber kein fertiger Beitrag."
                           + (f" Häufigste Gründe: {', '.join(gruende)}." if gruende else ""),
                           "Im Cockpit unter Nachrecherche und Warteschlange nachsehen."))
    return out


def _budget(store, settings: Settings) -> list[Problem]:
    b = budget_fuer(settings, store).stand()
    wartet = _wert(store, "SELECT COUNT(*) FROM workflow_jobs WHERE status = 'wartet_budget'")
    if b["monat_usd"] >= b["monat_limit"] or (wartet and b["monat_usd"] + 1 > b["monat_limit"]):
        return [Problem("budget_monat", "stillstand", "Monatsbudget aufgebraucht",
                        f"{b['monat_usd']:.2f} von {b['monat_limit']:.2f} $ verbraucht, {wartet} Aufgaben warten bis "
                        "zum nächsten Monat.", "Wenn es weitergehen soll: RADAR_BUDGET_MONAT_USD in Coolify anheben.")]
    if wartet:
        return [Problem("budget_tag", "warnung", "Tagesbudget aufgebraucht",
                        f"Heute {b['tag_usd']:.2f} von {b['tag_limit']:.2f} $, {wartet} Aufgaben warten bis morgen.",
                        "Kommt das öfter vor: RADAR_BUDGET_TAG_USD in Coolify anheben.")]
    return []


def _website(store, settings: Settings, vor) -> list[Problem]:
    if not settings.wordpress_enabled:
        return []
    out = []
    wartet = _wert(store, "SELECT COUNT(*) FROM drafts WHERE status = 'freigegeben' AND freigegeben_at < ?",
                   vor(minutes=FREIGABE_WARTET_MIN))
    if wartet and not schalter.gestoppt(store, "website"):
        out.append(Problem("website_steht", "stillstand", "Freigegebenes erscheint nicht",
                           f"{wartet} freigegebene Beiträge sind seit über {FREIGABE_WARTET_MIN} Minuten nicht auf der "
                           "Website.", "Prüfen, ob die Website erreichbar ist und der Zugang WP_APP_PASSWORD noch gilt."))
    fehler = _wert(store, "SELECT COUNT(*) FROM drafts WHERE status = 'fehler'")
    if fehler:
        text = _wert(store, "SELECT fehler FROM drafts WHERE status = 'fehler' ORDER BY updated_at DESC LIMIT 1") or ""
        out.append(Problem("website_fehler", "warnung", f"{fehler} {'Beitrag' if fehler == 1 else 'Beiträge'} nicht übertragen",
                           f"Letzte Fehlermeldung: {text[:160]}", "Im Cockpit im Feed unter „Fehler“ erneut freigeben."))
    return out


_ABSAGE_RE = re.compile(r"\b(?:abgesagt\w*|absage|entfällt|fällt aus|verschoben\w*|verlegt|cancel+ed|postponed|called off)\b|"
                        r"ரத்து|ஒத்திவை", re.I)


def ist_absage(text: str) -> bool:
    return bool(_ABSAGE_RE.search(text or ""))


_GESEHEN = ("gespeichert", "korrigiert", "freigeben", "erneut", "veroeffentlicht", "wp_entwurf")  # ein Mensch war dran


def absage_quelle(store, d: dict, seit: str = "") -> dict | None:
    """Erste Quelle der Story, die von Absage oder Verschiebung spricht, wenn der Entwurf selbst nichts davon sagt;
    mit `seit` nur Quellen, die danach dazukamen."""
    if not d.get("story_id") or _ABSAGE_RE.search(f"{d.get('titel') or ''} {d.get('teaser') or ''} {d.get('inhalt_html') or ''}"):
        return None
    for q in store.db.execute("SELECT titel, auszug FROM source_documents WHERE story_id = ? AND retrieved_at > ? "
                              "ORDER BY id", (d["story_id"], seit)):
        if _ABSAGE_RE.search(f"{q['titel'] or ''} {q['auszug'] or ''}"):
            return dict(q)
    return None


def _absagen(store, jetzt: datetime) -> list[Problem]:
    """Ein veröffentlichter Termin steht bevor, und eine spätere Quelle derselben Story spricht von Absage oder
    Verschiebung. Erledigt, sobald ein Mensch den Beitrag danach bearbeitet, freigibt oder zurückzieht; was der Radar
    selbst am Entwurf ändert (Veröffentlichen, Quellen nachtragen), zählt nicht."""
    out = []
    for r in store.db.execute(
            "SELECT d.id, d.titel, d.event_datum, q.titel qt, q.auszug qa, q.publisher, q.url FROM drafts d "
            "JOIN source_documents q ON q.story_id = d.story_id AND q.retrieved_at > COALESCE("
            f"(SELECT MAX(ts) FROM editorial_actions e WHERE e.draft_id = d.id AND e.ausloeser = 'person' AND e.aktion IN {_GESEHEN}), "
            "d.freigegeben_at, d.created_at) "
            "WHERE d.status IN ('freigegeben', 'in_wordpress', 'veroeffentlicht') AND d.event_datum >= ? ORDER BY q.id",
            (jetzt.date().isoformat(),)):
        if _ABSAGE_RE.search(f"{r['qt'] or ''} {r['qa'] or ''}") and not _ABSAGE_RE.search(r["titel"] or ""):
            out.append(Problem(f"absage_{r['id']}", "warnung", f"Termin vielleicht abgesagt oder verschoben: {r['titel'][:80]}",
                               f"Neue Quelle {r['publisher'] or ''}: „{(r['qt'] or '')[:120]}“ {r['url'] or ''}",
                               f"Im Cockpit Entwurf {r['id']} ändern und „Korrektur übertragen“ wählen, oder zurückziehen."))
    return list({p.id: p for p in out}.values())


def _betrieb(store, settings: Settings, jetzt: datetime, vor) -> list[Problem]:
    out = []
    # Aufgaben des Zeitplans, die zuletzt dreimal hintereinander scheiterten (der Scan hat eine eigene Prüfung)
    for (aufgabe,) in store.db.execute("SELECT DISTINCT aufgabe FROM dienst_laeufe WHERE start >= ?", (vor(days=2),)).fetchall():
        letzte = [r[0] or "" for r in store.db.execute(
            "SELECT ergebnis FROM dienst_laeufe WHERE aufgabe = ? AND ende IS NOT NULL ORDER BY id DESC LIMIT 3", (aufgabe,))]
        if len(letzte) == 3 and all(e.startswith("fehler") or e == "timeout" for e in letzte):
            out.append(Problem(f"aufgabe_{aufgabe}", "warnung", f"Aufgabe „{aufgabe}“ scheitert",
                               f"Die letzten drei Läufe endeten mit: {letzte[0]}.",
                               "Im Cockpit unter Zeitplan und im Protokoll der App nachsehen."))
    sicherung = _zeit(_wert(store, "SELECT MAX(ende) FROM dienst_laeufe WHERE aufgabe = 'sicherung' AND ergebnis = 'ok'"))
    erster = _zeit(_wert(store, "SELECT MIN(start) FROM dienst_laeufe"))
    bezug = sicherung or erster
    if bezug and jetzt - bezug > timedelta(hours=SICHERUNG_STD):
        out.append(Problem("keine_sicherung", "warnung", "Keine aktuelle Sicherung",
                           f"Die letzte gelungene Sicherung ist {_dauer(jetzt - bezug)} her." if sicherung else
                           "Es gibt noch keine gelungene Sicherung.", "Speicherplatz und Protokoll der App prüfen."))
    extern = _zeit(_wert(store, "SELECT MAX(ende) FROM dienst_laeufe WHERE aufgabe = 'sicherung-extern' AND ergebnis = 'ok'"))
    probiert = _zeit(_wert(store, "SELECT MAX(start) FROM dienst_laeufe WHERE aufgabe = 'sicherung-extern'"))
    if probiert and jetzt - probiert < timedelta(days=2) and (extern is None or jetzt - extern > timedelta(hours=SICHERUNG_STD)):
        out.append(Problem("keine_externe_sicherung", "warnung", "Sicherung verlässt den Server nicht",
                           f"Die letzte gelungene Kopie nach außen ist {_dauer(jetzt - extern)} her." if extern else
                           "Die Kopie nach außen ist noch nie gelungen.",
                           "Die Variablen SICHERUNG_S3_* in Coolify und den Speicher beim Anbieter prüfen."))
    try:
        frei = shutil.disk_usage(settings.data_dir).free // (1024 * 1024)
    except OSError:
        frei = None
    if frei is not None and frei < SPEICHER_FREI_MB:
        out.append(Problem("speicher_voll", "stillstand", "Speicher fast voll",
                           f"Nur noch {frei} MB frei; ohne Platz lassen sich keine Beiträge speichern.",
                           "Auf dem Server Platz schaffen (alte Container-Abbilder in Coolify aufräumen)."))
    return out


# ---- Melden -------------------------------------------------------------------------------------

def _nachricht(settings: Settings, neue: list[Problem], erinnert: list[Problem], behoben: list[str]) -> str:
    zeilen = []
    for p in neue + erinnert:
        zeichen = "🛑" if p.stufe == "stillstand" else "⚠️"
        zeilen.append(f"{zeichen} {'Weiterhin: ' if p in erinnert else ''}{p.titel}. {p.text}")
        if p.handgriff:
            zeilen.append(f"→ {p.handgriff}")
    zeilen += [f"✅ Wieder in Ordnung: {t}" for t in behoben]
    return "\n".join([*zeilen, f"Cockpit: {settings.web_url}/"])


def lauf(store, settings: Settings, jetzt: datetime | None = None) -> dict:
    """Prüfen, Meldungen nachführen, Neues und Behobenes an den Webhook."""
    jetzt = jetzt or datetime.now(timezone.utc)
    ts = jetzt.isoformat(timespec="seconds")
    probleme = pruefen(store, settings, jetzt)
    alt = {r["id"]: dict(r) for r in store.db.execute("SELECT * FROM waechter_meldungen")}
    neue, erinnert = [], []
    for p in probleme:
        a = alt.get(p.id)
        laeuft = a is not None and a["behoben"] is None
        if not laeuft or not a["gemeldet"]:
            neue.append(p)
        elif p.stufe == "stillstand" and jetzt - _zeit(a["gemeldet"]) >= timedelta(hours=ERINNERN_STD):
            erinnert.append(p)
        store._write(
            "INSERT INTO waechter_meldungen (id, stufe, titel, text, handgriff, seit, zuletzt) VALUES (?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET stufe = excluded.stufe, titel = excluded.titel, text = excluded.text, "
            "handgriff = excluded.handgriff, zuletzt = excluded.zuletzt"
            + ("" if laeuft else ", seit = excluded.seit, gemeldet = NULL, behoben = NULL"),
            (p.id, p.stufe, p.titel, p.text, p.handgriff, ts, ts))
        if not laeuft:
            store.event("waechter_problem", id=p.id, stufe=p.stufe, titel=p.titel, text=p.text)
    da = {p.id for p in probleme}
    weg = [a for a in alt.values() if a["behoben"] is None and a["id"] not in da]
    for a in weg:
        store._write("UPDATE waechter_meldungen SET behoben = ? WHERE id = ?", (ts, a["id"]))
        store.event("waechter_behoben", id=a["id"], titel=a["titel"])
    entwarnung = [a["titel"] for a in weg if a["gemeldet"]]  # nur, wovon jemand erfahren hat
    zugestellt = False
    if neue or erinnert or entwarnung:
        zugestellt = notify._post(settings, _nachricht(settings, neue, erinnert, entwarnung))
        if zugestellt:
            for p in neue + erinnert:
                store._write("UPDATE waechter_meldungen SET gemeldet = ? WHERE id = ?", (ts, p.id))
    for p in probleme:
        log.log(logging.ERROR if p.stufe == "stillstand" else logging.WARNING, "Wächter: %s – %s", p.titel, p.text)
    return {"probleme": len(probleme), "neu": len(neue), "behoben": len(weg), "zugestellt": zugestellt}


def offene(store) -> list[dict]:
    """Was der letzte Lauf offen gelassen hat (Cockpit, /gesund, Bericht) – ohne neu zu prüfen."""
    return [dict(r) for r in store.db.execute(
        "SELECT id, stufe, titel, text, handgriff, seit FROM waechter_meldungen WHERE behoben IS NULL "
        "ORDER BY stufe != 'stillstand', seit")]


def text(probleme: list[Problem]) -> str:
    if not probleme:
        return "Wächter: alles in Ordnung."
    return "\n".join(f"{'STILLSTAND' if p.stufe == 'stillstand' else 'Warnung   '}  {p.titel}\n            {p.text}"
                     + (f"\n            → {p.handgriff}" if p.handgriff else "") for p in probleme)
