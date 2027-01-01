"""Probelauf: einmal wirklich nach draußen, bevor der Radar eine Nacht allein läuft.

Die Bereitschaft sagt, welche Variablen gesetzt sind. Ob der Schlüssel gilt, das Modell so heißt, WordPress antwortet
und der Kanal die Meldung annimmt, zeigt erst ein echter Aufruf. Der Probelauf macht je Dienst genau einen, den
kleinsten, der etwas beweist. Er schreibt keinen Beitrag und veröffentlicht nichts.

  python -m news_radar probelauf      im Cockpit: Bereitschaft → „Probelauf starten“

Kosten: je Modell ein Satz, zusammen wenige Cent; sie laufen durch Budget, Stopp-Schalter und Kostenliste wie jeder
andere Aufruf. Die Ausgabe nennt nie einen Zugang.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import threading
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

import requests
from pydantic import BaseModel

from . import images, notify, schalter, sicherung_extern, sources
from .config import Settings
from .store import Store, now_iso
from .workflow import costs, stoerung, zustand
from .workflow.providers import Claude, budget_fuer
from .wordpress import TamilRadarClient

log = logging.getLogger(__name__)

SCHLUESSEL = "probelauf"
HOECHSTENS = timedelta(minutes=5)  # länger läuft keiner: danach gilt ein angefangener als abgebrochen
PLUGIN_MINDESTENS = (1, 1, 0)
PLATZ_GB = 1.0
SYSTEM = "Du liest aus einer kurzen Meldung Stadt und Datum heraus. Erfinde nichts."
MELDUNG = "Am 15. Januar 2027 feiert ein tamilischer Verein in der Stadthalle in Hamm das Erntefest Pongal (பொங்கல்)."
ROLLEN_NAME = {"signal": "Auswahl", "cluster": "Zusammenführen", "recherche": "Recherche", "faktencheck": "Faktencheck",
               "text": "Text", "lektorat": "Lektorat", "seo": "Suchtext", "dossier": "Dossier", "eingang": "Einsendungen",
               "verzeichnis": "Verzeichnis", "pruefer": "zweite KI"}


class Ortszeit(BaseModel):
    stadt: str
    datum: str


@dataclass
class Punkt:
    name: str
    stand: str  # ok | achtung | fehler | aus
    text: str
    handgriff: str = ""


def _kurz(exc: Exception) -> str:
    """Fehlertext ohne Adressen (Webhook und Bucket stehen in der URL) und ohne Zeilenumbrüche."""
    return re.sub(r"\s+", " ", re.sub(r"(https?://|url: ?/)\S+", "…", str(exc)))[:200]


def _modelle(settings: Settings, store: Store, claude: Claude | None) -> list[Punkt]:
    if not settings.modell_aktiv and claude is None:
        return [Punkt("Modelle", "fehler", "Der Schlüssel fehlt. Ohne ihn entsteht kein Beitrag.",
                      "In Coolify bei „tamil.de“ ANTHROPIC_API_KEY eintragen und neu starten.")]
    claude = claude or Claude(settings, store, budget=budget_fuer(settings, store))
    stoerung.pause_beenden(store)  # wer hier klickt, hat meist gerade den Schlüssel oder das Guthaben in Ordnung gebracht
    je_modell: dict[str, list[str]] = {}
    for rolle, name in ROLLEN_NAME.items():
        je_modell.setdefault(settings.modell_fuer(rolle), []).append(name)
    punkte = []
    for modell, rollen in je_modell.items():
        titel = f"Modell {modell}"
        try:
            a = claude.call("probelauf", SYSTEM, MELDUNG, Ortszeit, modell=modell, max_tokens=2000, effort="low",
                            timeout=45, retries=0)
        except schalter.Gestoppt:
            return [*punkte, Punkt("Modelle", "aus", "Die Redaktion ist angehalten, darum kein Aufruf.",
                                   "Cockpit → Schalter → Redaktion einschalten, dann noch einmal.")]
        except costs.BudgetErschoepft as exc:
            return [*punkte, Punkt("Modelle", "fehler", f"Das Budget lässt keinen Aufruf zu: {_kurz(exc)}",
                                   "RADAR_BUDGET_TAG_USD und RADAR_BUDGET_MONAT_USD in Coolify prüfen.")]
        except stoerung.ApiStoerung as exc:
            hilfe = ("Schlüssel, Guthaben und Limit beim Anbieter prüfen; danach geht es von selbst weiter."
                     if exc.art == "zugang" else "Der Anbieter ist überlastet. In zehn Minuten noch einmal.")
            punkte.append(Punkt(titel, "fehler", f"Kein Zugang für {', '.join(rollen)}: {_kurz(exc)}", hilfe))
            return punkte  # die Pause gilt für alle Modelle; weitere Aufrufe brächten dieselbe Antwort
        except Exception as exc:  # noqa: BLE001 – ein Modell sagt nichts über das nächste
            punkte.append(Punkt(titel, "fehler", f"Der Aufruf scheiterte ({type(exc).__name__}): {_kurz(exc)}",
                                "Die Meldung an Claude weitergeben."))
            continue
        fuer = f"Zuständig für {', '.join(rollen)}. Kosten {a.kosten_usd:.4f} $."
        if not a.ok:
            punkte.append(Punkt(titel, "fehler", f"Antwort nicht brauchbar ({a.status}: {a.hinweis}). {fuer}",
                                "Die Meldung an Claude weitergeben."))
        elif "hamm" not in a.daten.stadt.lower() or not ("2027-01-15" in a.daten.datum or "15." in a.daten.datum):
            punkte.append(Punkt(titel, "achtung", f"Antwortet, las aber „{a.daten.stadt}, {a.daten.datum}“. {fuer}"))
        elif not a.modell.startswith(modell):
            punkte.append(Punkt(titel, "achtung", f"Es antwortete ein anderes Modell ({a.modell}). {fuer}"))
        else:
            punkte.append(Punkt(titel, "ok", f"Antwortet richtig. {fuer}"))
    return punkte


def _suche(settings: Settings, store: Store) -> Punkt:
    try:
        antwort = sources._get(sources.gnews_url("Tamil Deutschland", "DE"))
        zahl = len(re.findall(rb"<item>", antwort.content))
    except Exception as exc:  # noqa: BLE001
        return Punkt("Suche", "fehler", f"Google News ist vom Server aus nicht erreichbar: {_kurz(exc)}",
                     "Meist sperrt der Anbieter den Server für kurze Zeit. In einer Stunde noch einmal.")
    gestoert = [r["name"] for r in store.source_status_all()
                if r["last_error"] and r["last_error"] > (r["last_ok"] or "")]
    if not zahl:
        return Punkt("Suche", "achtung", "Google News antwortet, aber ohne Treffer.", "Cockpit → Quellen ansehen.")
    if gestoert:
        return Punkt("Suche", "achtung", f"Google News liefert {zahl} Treffer. Zuletzt gestört: {', '.join(gestoert[:6])}"
                     + (f" und {len(gestoert) - 6} weitere" if len(gestoert) > 6 else "") + ".", "Cockpit → Quellen ansehen.")
    return Punkt("Suche", "ok", f"Google News liefert {zahl} Treffer, keine Quelle meldet einen Fehler.")


def _website(settings: Settings, wp: TamilRadarClient | None) -> Punkt:
    if not (settings.wp_url and settings.wp_user and settings.wp_app_password):
        return Punkt("Website", "fehler", "Die Zugangsdaten für WordPress fehlen; Freigegebenes wartet.",
                     "WP_URL, WP_USER und WP_APP_PASSWORD in Coolify eintragen.")
    wp = wp or TamilRadarClient(settings.wp_url, settings.wp_user, settings.wp_app_password)
    try:
        code, daten = wp._req("GET", "status")
    except requests.RequestException as exc:
        return Punkt("Website", "fehler", f"WordPress ist nicht erreichbar ({type(exc).__name__}).",
                     "Läuft „tamil-web“ in Coolify, und stimmt WP_URL?")
    if code in (401, 403):
        return Punkt("Website", "fehler", "WordPress lehnt den Zugang ab.",
                     "In WordPress ein neues Anwendungspasswort für den Radar anlegen und als WP_APP_PASSWORD eintragen.")
    if code != 200 or "plugin" not in daten:
        return Punkt("Website", "fehler", f"Das Plugin „tamil-radar“ antwortet nicht (Status {code}).",
                     "In WordPress unter Plugins „Tamil Radar“ aktivieren.")
    version = str(daten.get("plugin") or "")
    if tuple(int(t) for t in re.findall(r"\d+", version)[:3]) < PLUGIN_MINDESTENS:
        return Punkt("Website", "achtung", f"WordPress antwortet, das Plugin ist aber älter als der Radar ({version or '?'}).",
                     "App „tamil-web“ in Coolify neu ausliefern (Redeploy).")
    if settings.wp_post_status == "publish" and daten.get("kann_publish") is False:
        return Punkt("Website", "fehler", "Der WordPress-Benutzer des Radars darf nicht veröffentlichen.",
                     "In WordPress diesem Benutzer die Rolle „Radar“ geben.")
    fehlend = [c.label for c in settings.categories if c.slug not in (daten.get("kategorien") or {})]
    if fehlend:
        return Punkt("Website", "achtung", f"In WordPress fehlen Kategorien: {', '.join(fehlend)}. Beiträge daraus "
                     "landen unter „News“.", "App „tamil-web“ neu ausliefern oder die Kategorien in WordPress anlegen.")
    return Punkt("Website", "ok", f"WordPress nimmt den Zugang an, Plugin {version}. Freigegebenes "
                 + ("erscheint sofort." if settings.wp_post_status == "publish" else "kommt als Entwurf an."))


def _fotos(settings: Settings) -> Punkt:
    anbieter = [(n, fn, key) for n, fn, key in (("Unsplash", images.from_unsplash, settings.unsplash_key),
                                                ("Pexels", images.from_pexels, settings.pexels_key)) if key]
    if not anbieter:
        return Punkt("Symbolfotos", "aus", "Kein Zugang gesetzt. Ohne eigenes Foto bekommen Beiträge eine Textkarte.",
                     "Kostenlosen Schlüssel holen und als PEXELS_API_KEY eintragen.")
    fehler = []
    for name, fn, key in anbieter:
        try:
            if fn("temple festival", key, "probelauf") is None:
                fehler.append(f"{name} fand nichts")
        except Exception as exc:  # noqa: BLE001
            fehler.append(f"{name}: {_kurz(exc)}")
    namen = " und ".join(n for n, _, _ in anbieter)
    return (Punkt("Symbolfotos", "achtung", "; ".join(fehler), "Schlüssel beim Anbieter prüfen.") if fehler
            else Punkt("Symbolfotos", "ok", f"{namen} liefert Fotos mit Nachweis."))


def _meldungen(settings: Settings) -> Punkt:
    if not settings.notify_webhook:
        return Punkt("Meldungen", "aus", "Kein Kanal gesetzt. Steht der Radar still, sieht man das nur im Cockpit.",
                     "Adresse eines Chat-Kanals als NOTIFY_WEBHOOK_URL eintragen.")
    if notify._post(settings, "Tamil.de Radar, Probelauf: Meldungen kommen hier an."):
        return Punkt("Meldungen", "ok", "Eine Testnachricht ist angekommen. Bitte im Kanal nachsehen.")
    return Punkt("Meldungen", "fehler", "Der Kanal nimmt die Testnachricht nicht an.", "NOTIFY_WEBHOOK_URL neu anlegen.")


def _sicherung(env: Mapping[str, str]) -> Punkt:
    try:
        ziel = sicherung_extern.ziel_aus(env)
        if ziel is None:
            return Punkt("Sicherung außerhalb", "aus", "Nicht eingerichtet. Geht der Server verloren, sind Radar und "
                         "Entwürfe weg.", "Speicher bei Hetzner oder Cloudflare anlegen, drei Werte eintragen (betrieb.md).")
        stand = sicherung_extern._stand_von(ziel, sicherung_extern.PLAETZE_DB[0])
    except (sicherung_extern.Fehler, requests.RequestException) as exc:
        return Punkt("Sicherung außerhalb", "fehler", _kurz(exc), "Adresse und Schlüssel des Speichers prüfen.")
    return Punkt("Sicherung außerhalb", "ok", "Der Speicher nimmt den Zugang an"
                 + (", dort liegt schon eine Sicherung." if stand else ". Die erste Kopie kommt in der Nacht."))


def _platz(settings: Settings) -> Punkt:
    frei = shutil.disk_usage(settings.data_dir).free / 1e9
    return (Punkt("Speicherplatz", "ok", f"{frei:.1f} GB frei.") if frei >= PLATZ_GB
            else Punkt("Speicherplatz", "fehler", f"Nur noch {frei:.1f} GB frei.", "Auf dem Server Platz schaffen."))


def pruefen(settings: Settings, store: Store, env: Mapping[str, str] | None = None, *, claude: Claude | None = None,
            wp: TamilRadarClient | None = None) -> list[Punkt]:
    env = os.environ if env is None else env
    punkte: list[Punkt] = []
    schritte: list[tuple[str, Callable[[], Punkt | list[Punkt]]]] = [
        ("Modelle", lambda: _modelle(settings, store, claude)), ("Suche", lambda: _suche(settings, store)),
        ("Website", lambda: _website(settings, wp)), ("Symbolfotos", lambda: _fotos(settings)),
        ("Meldungen", lambda: _meldungen(settings)), ("Sicherung außerhalb", lambda: _sicherung(env)),
        ("Speicherplatz", lambda: _platz(settings))]
    for name, schritt in schritte:
        try:
            ergebnis = schritt()
        except Exception as exc:  # noqa: BLE001 – eine kaputte Prüfung darf die anderen nicht verdecken
            log.exception("Probelauf: %s", name)
            ergebnis = Punkt(name, "fehler", f"Die Prüfung brach ab ({type(exc).__name__}).", "An Claude weitergeben.")
        punkte += ergebnis if isinstance(ergebnis, list) else [ergebnis]
    return punkte


def lauf(settings: Settings, store: Store, **kw) -> list[Punkt]:
    """Prüfen und das Ergebnis für das Cockpit ablegen."""
    beginn = now_iso()
    zustand.setzen(store, SCHLUESSEL, json.dumps({"beginn": beginn, "punkte": None}))
    punkte = pruefen(settings, store, **kw)
    zustand.setzen(store, SCHLUESSEL, json.dumps({"beginn": beginn, "punkte": [asdict(p) for p in punkte]},
                                                 ensure_ascii=False))
    return punkte


def letzter(store: Store, now: datetime | None = None) -> dict | None:
    """{beginn, punkte, laeuft} des letzten Probelaufs; ein nach fünf Minuten nicht fertiger zählt nicht als laufend."""
    wert = zustand.lesen(store, SCHLUESSEL)
    if not wert:
        return None
    d = json.loads(wert)
    alter = (now or datetime.now(timezone.utc)) - datetime.fromisoformat(d["beginn"])
    return d | {"laeuft": d["punkte"] is None and alter < HOECHSTENS}


def starten(settings: Settings) -> threading.Thread:
    """Im Hintergrund, mit eigener Datenbankverbindung: die Seite im Cockpit wartet nicht auf fremde Dienste."""
    def arbeit() -> None:
        with Store(settings.db_path) as store:
            lauf(settings, store)

    faden = threading.Thread(target=arbeit, name="probelauf", daemon=True)
    faden.start()
    return faden


def tabelle(punkte: list[Punkt]) -> str:
    zeichen = {"ok": "OK      ", "achtung": "ACHTUNG ", "fehler": "FEHLER  ", "aus": "AUS     "}
    zeilen = []
    for p in punkte:
        zeilen.append(f"{zeichen[p.stand]}{p.name}: {p.text}")
        if p.handgriff:
            zeilen.append(f"          → {p.handgriff}")
    return "\n".join(zeilen)
