"""Bereitschafts-Check: je Automation „läuft“, „bereit, aber aus“ oder „fehlt etwas“ (Luis: „Alles ready, umschalten,
sobald die Zugänge da sind“).

  python -m news_radar bereit [--json]      ·  Cockpit /bereit  ·  /api/bericht → `bereit`

Die Bedingungen kommen aus dem Code, den der Dienst selbst nutzt – keine zweite Wahrheit: der Zeitplan aus
`dienst.plan()` (Eingang, Verzeichnis, Social, Bildpool), `Settings` (WordPress, Modell, Bilder, Tokens),
`social.konfig.laden()` und `social.regelwerk.freigegeben()`, die Stopp-Schalter aus `schalter`, das Budget aus
`providers.budget_fuer()`.

Stände:
  läuft       alles da, kein Schalter hält an
  bereit_aus  Zugänge und Freigaben da; nur ein Funktionsschalter (RADAR_SOCIAL, RADAR_SOCIAL_LIVE, RADAR_EINGANG,
              RADAR_VERZEICHNIS, BILD_KI_FREIGABE …) ist aus oder ein Stopp-Schalter hält an
  fehlt       ein Zugang, eine Freigabe oder ein Tor fehlt – `fehlt` nennt nur Namen

Nie ein Wert: Das Ergebnis enthält nur Variablen*namen*, ob etwas gesetzt ist, Zahlen des Budgets und Gründe von
Stopp-Schaltern.
"""

from __future__ import annotations

import os
from typing import Mapping

from . import dienst, schalter
from .config import Settings

STAENDE = ("läuft", "bereit_aus", "fehlt")
STAND_TEXT = {"läuft": "läuft", "bereit_aus": "bereit, aber aus", "fehlt": "fehlt etwas"}
NAMEN = {
    "scan": "Scan der Quellen",
    "redaktion_modell": "Redaktion mit Modell (Worker)",
    "agent_modus": "Redaktion im Agent-Modus",
    "budget": "Budget",
    "bilder_symbol": "KI-Symbolbilder der Agent-Sitzung",
    "bilder_ki": "Bild-KI im Radar",
    "bilder_stock": "Stockfotos",
    "bilder_pool": "Bildpool",
    "website": "Veröffentlichen auf der Website",
    "autopilot": "Autopilot",
    "social_instagram": "Instagram",
    "social_facebook": "Facebook",
    "whatsapp": "WhatsApp-Kanal (Paket von Hand)",
    "eingang": "Eingang (Einsendungen)",
    "verzeichnis": "Verzeichnis",
    "digest": "Digest",
    "sicherung": "Sicherung",
    "sicherung_extern": "Sicherung außerhalb des Servers",
    "bericht": "Lesezugang /api/bericht",
    "stopps": "Stopp-Schalter",
}
REIHENFOLGE = tuple(NAMEN)
AN = ("an", "1", "ja")  # wie dienst.plan() für RADAR_EINGANG und RADAR_VERZEICHNIS
AV_HINWEIS = "im Echtbetrieb erst nach Auftragsverarbeitung und Rechtstexten einschalten"

BUDGET_TAG_MIN = 2.0  # darunter stoppt die Reservierung eines Schritts (volle max_tokens) schon vor dem Limit


def _eintrag(id_: str, *, zugaenge: list[str] = (), schalter_aus: list[str] = (), sperre: dict | None = None,
             hinweis: list[str] = (), schritt: str = "", stand: str | None = None, gruende: bool = True) -> dict:
    """`zugaenge`: fehlende Zugänge, Freigaben, Tore; `schalter_aus`: ausgeschaltete Funktionsschalter;
    `sperre`: der Stopp-Schalter, der anhält."""
    hinweise = list(hinweis)
    if sperre is not None:
        hinweise.insert(0, f"angehalten durch Stopp-Schalter „{schalter.LABEL[sperre['kanal']]}“"
                           + (f" ({sperre.get('grund')})" if gruende and sperre.get("grund") else ""))
    if stand is None:
        stand = "fehlt" if zugaenge else ("bereit_aus" if schalter_aus or sperre is not None else "läuft")
    if not schritt:
        if zugaenge:
            schritt = "Fehlendes setzen bzw. einholen: " + ", ".join(zugaenge) + (
                "; danach einschalten: " + ", ".join(f"{n}=an" for n in schalter_aus) if schalter_aus else "") + \
                "; danach Neustart"
        elif schalter_aus:
            schritt = "Einschalten: " + ", ".join(f"{n}=an" for n in schalter_aus) + ", danach Neustart"
        elif sperre is not None:
            schritt = f"Schalter „{schalter.LABEL[sperre['kanal']]}“ im Cockpit (/schalter) wieder einschalten"
        else:
            schritt = "–"
    return {"id": id_, "automation": NAMEN[id_], "stand": stand, "stand_text": STAND_TEXT[stand],
            "fehlt": list(zugaenge) + list(schalter_aus), "hinweis": " · ".join(h for h in hinweise if h),
            "naechster_schritt": schritt}


def _letzter_lauf(store, aufgabe: str) -> str:
    row = store.db.execute("SELECT start, ergebnis FROM dienst_laeufe WHERE aufgabe = ? ORDER BY id DESC LIMIT 1",
                           (aufgabe,)).fetchone()
    if row is None:
        return "noch kein Lauf aufgezeichnet"
    return f"letzter Lauf {row['start'][:16].replace('T', ' ')} ({row['ergebnis'] or 'läuft gerade'})"


def _wp_fehlt(settings: Settings) -> list[str]:
    return [n for n, w in (("WP_URL", settings.wp_url), ("WP_USER", settings.wp_user),
                           ("WP_APP_PASSWORD", settings.wp_app_password)) if not w]


def pruefen(settings: Settings, env: Mapping[str, str] | None, store, *, gruende: bool = True) -> list[dict]:
    """Je Automation ein Eintrag {id, automation, stand, stand_text, fehlt, hinweis, naechster_schritt}.

    `gruende=False` (für /api/bericht): ohne den Freitext-Grund der Stopp-Schalter – der steht nur im Cockpit."""
    import functools
    from .bilder import BildPool
    from .social import konfig as social_konfig, regelwerk
    from .workflow.providers import budget_fuer

    env = os.environ if env is None else env
    plan = {e.name: e for e in dienst.plan(settings, env)}
    sperre = lambda kanal: schalter.sperre(store, kanal)  # noqa: E731
    out: list[dict] = []
    eintrag = functools.partial(_eintrag, gruende=gruende)

    # Scan: der Lauf startet, solange nicht „redaktion“ und „website“ beide angehalten sind (dienst.plan), ruft bei
    # Stopp „redaktion“ aber keine Quelle ab und überträgt nur Freigegebenes (pipeline.run, orchestrator.scan)
    scan_sperre = sperre("redaktion")
    out.append(eintrag("scan", zugaenge=[] if settings.sources else ["Quellen in sources.toml (enabled)"],
                        sperre=scan_sperre,
                        hinweis=[f"{len(settings.sources)} Quellen aktiv", _letzter_lauf(store, "scan"),
                                 "kein Abruf der Quellen; Freigegebenes wird weiter übertragen"
                                 if scan_sperre is not None and sperre("website") is None else ""]))

    # Redaktion mit Modell: Worker nur mit RADAR_WORKFLOW=v2 (dienst.aufbauen), Modell nur mit Schlüssel
    zug = [] if settings.modell_aktiv else ["ANTHROPIC_API_KEY", "Tor B1"]
    if settings.workflow != "v2":
        zug.append("RADAR_WORKFLOW")
    out.append(eintrag(
        "redaktion_modell", zugaenge=zug, sperre=sperre("redaktion"),
        hinweis=["ohne Schlüssel erledigt der Worker nur Kino, Gate und Bild; Recherche-Jobs warten auf den Agent-Modus"
                 if not settings.modell_aktiv else "Worker recherchiert, schreibt und prüft selbst",
                 "" if settings.workflow == "v2" else "RADAR_WORKFLOW=v2 nötig (Rollen, Belege, Worker)"],
        schritt="Luis trägt vorerst einen eigenen ANTHROPIC_API_KEY in Coolify ein (Tor B1, bis zur Übergabe an KBS), "
                "Neustart"
        if not settings.modell_aktiv else ""))

    out.append(eintrag("agent_modus", zugaenge=[] if settings.agent_token else ["RADAR_AGENT_TOKEN"],
                        sperre=sperre("redaktion"),
                        hinweis=["/api/agent/* für Claude-Code-Sitzungen (/research, /redaktion), kostet kein API-Budget"]))

    b = budget_fuer(settings, store).stand()
    out.append(eintrag(
        "budget", stand="bereit_aus" if b["stopp"] else "läuft",
        hinweis=[f"heute {b['tag_usd']:.2f} von {b['tag_limit']:.2f} $, Monat {b['monat_usd']:.2f} von "
                 f"{b['monat_limit']:.2f} $ (RADAR_BUDGET_TAG_USD, RADAR_BUDGET_MONAT_USD)",
                 "Budget erreicht – neue bezahlte Schritte warten" if b["stopp"] else
                 ("Warnschwelle erreicht" if b["warnung"] else ""),
                 f"Tagesgrenze unter {BUDGET_TAG_MIN:.0f} $: Ein Prüfschritt reserviert vorab bis zu 0,70 $, Beiträge "
                 "bleiben sonst halb fertig liegen" if settings.modell_aktiv and b["tag_limit"] < BUDGET_TAG_MIN else "",
                 "" if settings.modell_aktiv else "ohne Modellschlüssel fallen nur Kosten der Bild-KI an"],
        schritt="bis morgen bzw. nächsten Monat warten oder Grenzen in Coolify anheben" if b["stopp"] else "–"))

    # Bilder (Reihenfolge und Freigabe wie agents/media.besorgen und bilder.symbolbild_sperre)
    frei = [] if settings.bild_ki_freigabe else ["BILD_KI_FREIGABE"]
    frei_hinweis = "" if settings.bild_ki_freigabe else "Freigabe durch Luis (Eintrag im Entscheidungslog)"
    out.append(eintrag(
        "bilder_symbol", zugaenge=[] if settings.agent_token else ["RADAR_AGENT_TOKEN"], schalter_aus=frei,
        sperre=sperre("redaktion"),
        hinweis=[frei_hinweis, "Weg „symbolbild“ über /api/agent/bild, nie bei heiklen Themen, höchstens "
                 f"{settings.ki_bilder_je_artikel} je Story und {settings.ki_bilder_tag} am Tag"]))
    zug = [] if settings.gemini_key else ["GEMINI_API_KEY"]
    if "ki" not in settings.bild_reihenfolge:
        zug.append("BILD_REIHENFOLGE")
    out.append(eintrag("bilder_ki", zugaenge=zug, schalter_aus=frei, sperre=sperre("redaktion"),
                        hinweis=[frei_hinweis, "" if "ki" in settings.bild_reihenfolge else
                                 "BILD_REIHENFOLGE enthält „ki“ nicht"]))
    zug = [] if (settings.pexels_key or settings.unsplash_key) else ["PEXELS_API_KEY"]
    if "stock" not in settings.bild_reihenfolge:
        zug.append("BILD_REIHENFOLGE")
    out.append(eintrag("bilder_stock", zugaenge=zug, sperre=sperre("redaktion"),
                        hinweis=["optional; Alternative UNSPLASH_ACCESS_KEY" if not zug else "",
                                 "ohne: Commons, Quellen-Register und Bildkarte"]))
    themen = BildPool(settings.bildpool_dir).themen()
    zug = [] if themen or "bildpool" in plan else ["GEMINI_API_KEY"]
    if "pool" not in settings.bild_reihenfolge:
        zug.append("BILD_REIHENFOLGE")
    out.append(eintrag(
        "bilder_pool", zugaenge=zug, schalter_aus=frei,
        sperre=sperre("redaktion"),
        hinweis=[f"{len(themen)} Themen im Pool" if themen else "Pool leer",
                 "füllt montags 04:30 über die Bild-KI" if "bildpool" in plan else ""]))

    # Website: publisher.py nur mit settings.wordpress_enabled; öffentlich nur mit WP_POST_STATUS=publish
    zug = _wp_fehlt(settings)
    if not zug and settings.wp_post_status != "publish":
        zug.append("WP_POST_STATUS")
    out.append(eintrag(
        "website", zugaenge=zug, sperre=sperre("website"),
        hinweis=["" if settings.wp_post_status == "publish" else
                 f"WP_POST_STATUS={settings.wp_post_status}: Beiträge kommen nicht öffentlich an",
                 "nach der Freigabe im Cockpit beim nächsten Scan-Lauf"]))

    # Autopilot (Festlegung Autopilot): Selbst-Freigabe braucht die Redaktion v2 mit Modell und die Website
    from . import autopilot

    ap = autopilot.konfig(env)
    ziel = autopilot.zielsperre(store, settings, ap)
    zug = (([] if settings.modell_aktiv else ["ANTHROPIC_API_KEY"]) + _wp_fehlt(settings)
           + (["Zustimmung von KBS", "RADAR_AUTOPILOT_KBS"] if ziel else []))
    out.append(eintrag(
        "autopilot", zugaenge=zug, schalter_aus=[] if ap.an else ["RADAR_AUTOPILOT"],
        sperre=sperre("autopilot") or sperre("website"),
        hinweis=[ziel or ("Zustimmung von KBS eingetragen" if ap.kbs else
                          "auf dem Testsystem erlaubt; auf tamil.de gesperrt, bis KBS zustimmt"),
                 f"Wartezeit {ap.warten_min} Min. (RADAR_AUTOPILOT_WARTEN_MIN), höchstens {ap.tag} am Tag "
                 f"(RADAR_AUTOPILOT_TAG), nicht {ap.ruhe_von}–{ap.ruhe_bis} Uhr",
                 "Umfang: " + ("auch Kinolisten und Beiträge mit kleinen Lücken (abschaltbar: RADAR_AUTOPILOT_UMFANG=eng)"
                               if autopilot.umfang_weit(store, settings, ap) else "nur lückenlose Beiträge"),
                 "" if settings.modell_aktiv else "ohne ANTHROPIC_API_KEY entstehen Entwürfe nur im Agent-Modus",
                 AV_HINWEIS if not ap.an else ""]))

    # Social (F4): Plan, Konfig und Regelwerk wie social/ablauf.py
    konf = social_konfig.laden(env)
    try:  # ein kaputtes Regelwerk (JSON in der Datenbank, TOML-Datei) darf den Check nicht lahmlegen
        rw = regelwerk.aktuell(store)
        freigabe = [] if regelwerk.freigegeben(rw) else [f"Freigabe Regelwerk Fassung {rw.fassung} durch KBS"]
    except Exception:  # noqa: BLE001
        freigabe = ["lesbares Regelwerk"]
    meta = [n for n, w in (("META_ZUGANG", konf.zugang), ("META_IG_USER_ID", konf.ig_user_id),
                           ("META_PAGE_ID", konf.page_id)) if not w]
    wp = [] if settings.wp_url else ["WP_URL"]  # erkennen liest die Website (WhatsApp-Paket)
    social_aus = [n for n, an in (("RADAR_SOCIAL", "social" in plan), ("RADAR_SOCIAL_LIVE", konf.live_gewuenscht))
                  if not an]
    modus = "live" if konf.live else "Trockenmodus: nichts geht an Meta"
    for id_, kanal, extra in (("social_instagram", "instagram", ()), ("social_facebook", "facebook", ("instagram",))):
        # live lädt der erste Kanal das Bild über WordPress hoch (wp_bild_url): voller Zugang und Schalter „website“
        pruef = (kanal, *extra, *(("website",) if konf.live_gewuenscht else ()))
        sp = next((sperre(k) for k in pruef if sperre(k)), None)
        out.append(eintrag(
            id_, zugaenge=_wp_fehlt(settings) + meta + freigabe, schalter_aus=social_aus, sperre=sp,
            hinweis=[f"geplant alle 3 Minuten ({modus})" if "social" in plan else "nicht im Zeitplan",
                     "wartet mit, weil Instagram zuerst geht" if sp is not None and sp["kanal"] == "instagram"
                     and kanal == "facebook" else "", AV_HINWEIS if "RADAR_SOCIAL" in social_aus else ""],
            schritt="Reihenfolge: Variablen setzen → Neustart → Cockpit /social zeigt „live“ → Testbeitrag nach T1–T3"
            if _wp_fehlt(settings) + meta + freigabe else ""))
    # WHATSAPP_KANAL_URL ist optional: das Paket entsteht auch ohne, nur der Kanal-Link fehlt darin
    wa = eintrag(
        "whatsapp", zugaenge=wp, schalter_aus=[] if "social" in plan else ["RADAR_SOCIAL"], sperre=sperre("whatsapp"),
        hinweis=["Meta bietet für Kanäle keine Schnittstelle: Paket im Cockpit, gepostet wird von Hand",
                 "" if konf.whatsapp_url else "ohne WHATSAPP_KANAL_URL (optional) fehlt der Kanal-Link im Paket"])
    if not konf.whatsapp_url:
        link = "optional: WHATSAPP_KANAL_URL setzen (Link zum Kanal im Paket)"
        wa["naechster_schritt"] = link if wa["naechster_schritt"] == "–" else f"{wa['naechster_schritt']}; {link}"
    out.append(wa)

    # Eingang (F1) und Verzeichnis (F2): genau dann im Plan, wenn WordPress eingerichtet und der Schalter an ist
    for id_, var in (("eingang", "RADAR_EINGANG"), ("verzeichnis", "RADAR_VERZEICHNIS")):
        an = (env.get(var) or "").strip().lower() in AN
        im_plan = id_ in plan  # dienst.plan(): nur mit eingerichtetem WordPress und Schalter an
        out.append(eintrag(
            id_, zugaenge=_wp_fehlt(settings), schalter_aus=[] if an else [var], sperre=sperre(id_),
            hinweis=[_letzter_lauf(store, id_) if im_plan else "nicht im Zeitplan",
                     "" if settings.modell_aktiv else "ohne ANTHROPIC_API_KEY nur Regelprüfung, kein Modellvorschlag",
                     AV_HINWEIS if not an else ""]))

    digest = plan["digest"]
    out.append(eintrag(
        "digest", sperre=schalter.haelt_an(store, digest.kanaele),
        hinweis=[_letzter_lauf(store, "digest"), "geht an NOTIFY_WEBHOOK_URL" if settings.notify_webhook else
                 "ohne NOTIFY_WEBHOOK_URL nur im Log (optional)"]))
    out.append(eintrag("sicherung", hinweis=[_letzter_lauf(store, "sicherung"),
                                              "täglich 03:00 nach backup/, läuft auch im Stopp"]))
    from .sicherung_extern import VARIABLEN as s3

    out.append(eintrag("sicherung_extern", zugaenge=[n for n in s3 if not (env.get(n) or "").strip()],
                       hinweis=[_letzter_lauf(store, "sicherung-extern") if "sicherung-extern" in plan else
                                "die Sicherung liegt nur auf demselben Server; fällt er aus, ist sie mit weg"]))

    tokens = [n for n, w in (("RADAR_LESE_TOKEN", settings.lese_token), ("RADAR_AGENT_TOKEN", settings.agent_token)) if w]
    out.append(eintrag(
        "bericht", zugaenge=[] if tokens else ["RADAR_LESE_TOKEN", "RADAR_AGENT_TOKEN"],
        hinweis=["Lesezugang eingerichtet" if tokens else "eines der beiden genügt; ohne gibt es den Endpunkt nicht",
                 "tools/radar_bericht.py"]))

    aktive = schalter.aktive(store)
    out.append(eintrag(
        "stopps", stand="bereit_aus" if aktive else "läuft",
        hinweis=["; ".join(f"{z['label']} angehalten" + (f" ({z['grund']})" if gruende else "") for z in aktive) if aktive else
                 "kein Stopp-Schalter aktiv"],
        schritt="im Cockpit unter /schalter prüfen und wieder einschalten" if aktive else "–"))
    return out


def tabelle(eintraege: list[dict]) -> str:
    """Kurze Tabelle für die Konsole: Automation, Stand, was fehlt; darunter Hinweis und nächster Schritt."""
    breite = max(len(e["automation"]) for e in eintraege)
    zeilen = [f"{'Automation':{breite}}  {'Stand':16}  Fehlt", "-" * (breite + 40)]
    for e in eintraege:
        zeilen.append(f"{e['automation']:{breite}}  {e['stand_text']:16}  {', '.join(e['fehlt']) or '–'}")
        if e["hinweis"]:
            zeilen.append(f"{'':{breite}}  ↳ {e['hinweis']}")
        if e["stand"] != "läuft" and e["naechster_schritt"] != "–":
            zeilen.append(f"{'':{breite}}  → {e['naechster_schritt']}")
    zahl = {s: sum(1 for e in eintraege if e["stand"] == s) for s in STAENDE}
    zeilen.append(f"\n{zahl['läuft']} laufen · {zahl['bereit_aus']} bereit, aber aus · {zahl['fehlt']} mit Fehlendem")
    return "\n".join(zeilen)
