"""Kinolisten nach der Veröffentlichung aktuell halten (01.01.2027).

Die Kinos melden ihre Vorstellungen nach und nach: Der Beitrag geht mit drei Kinos online, am Abend sind es zwanzig. Bis
hier blieb ein veröffentlichter Beitrag stehen, wie er war, obwohl sein Text Aktualisierungen verspricht.

- `neue_texte`: Titel, Teaser und Text der Vorlage nennen Zahl und Städte. Sie ziehen mit, solange kein Mensch sie
  geändert hat.
- `veroeffentlichte_aendern`: neue Spielorte eines veröffentlichten Beitrags speichern und zum Übertragen vormerken.
  Abgelaufene Vorstellungen allein sind keine Änderung, die blendet die Website selbst aus.
- `uebertragen`: Vorgemerktes auf die Website bringen. Von selbst nur, wo der Autopilot Kinolisten auch freigeben darf
  (Testsystem, Umfang „weit“), sonst wartet der Beitrag im Cockpit auf „Korrektur übertragen“.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime

from . import schalter
from .kino_providers import TZ, _fingerprint, _noch_aktuell, _wochen_ende

log = logging.getLogger(__name__)

GEAENDERT, WARTET, UEBERTRAGEN = "kinoliste_geaendert", "kinoliste_wartet", "kinoliste_uebertragen"
_TEXTFELDER = ("titel", "teaser", "inhalt_html", "schlagworte", "seo_titel", "meta_beschreibung", "ort")


def _nur_text(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html or "").split())


def neue_texte(row: dict, fakten: dict) -> dict:
    """Felder der Kino-Vorlage für die neuen Spielorte; leer, wenn der Text nicht (mehr) die Vorlage ist."""
    from .workflow.orchestrator import kino_text

    alt = kino_text(row.get("fakten") or {})
    if row.get("titel") != alt["titel"] or _nur_text(row.get("inhalt_html") or "") != _nur_text(alt["inhalt_html"]):
        return {}
    neu = kino_text(fakten)
    return {k: neu[k] for k in _TEXTFELDER}


def _kuenftig(fakten: dict, jetzt: datetime) -> str:
    bis = _wochen_ende(str((fakten or {}).get("woche") or ""))
    return _fingerprint([k for k in (_noch_aktuell(k, jetzt, None, bis) for k in (fakten or {}).get("kinos") or []) if k])


def korrektur_offen(store, row: dict) -> bool:
    """Gespeichert, aber noch nicht auf der Website: die Fassung weicht von der zuletzt übertragenen ab, oder neue
    Spielorte warten."""
    from .workflow import repo

    if row["status"] != "veroeffentlicht":
        return False
    aktionen = repo.aktionen(store, row["id"])
    gesendet = [a["fassung_hash"] for a in aktionen
                if a["aktion"] in ("veroeffentlicht", "korrigiert", UEBERTRAGEN) and a["fassung_hash"]]
    return (bool(gesendet) and gesendet[-1] != repo.fassung_hash(row)) or _vormerkung(aktionen) in (GEAENDERT, WARTET)


def _vormerkung(aktionen: list[dict]) -> str:
    """Die letzte Aktion, die über die Kinoliste auf der Website entscheidet."""
    return next((a["aktion"] for a in reversed(aktionen)
                 if a["aktion"] in (GEAENDERT, WARTET, UEBERTRAGEN, "korrigiert", "veroeffentlicht")), "")


def veroeffentlichte_aendern(store, row: dict, fakten: dict, fingerprint: str, notiz: str) -> bool:
    """Neue Spielorte an einem veröffentlichten Beitrag speichern. Liegt dort noch eine nicht übertragene Änderung eines
    Menschen, geht nichts von selbst hinaus: Sonst ginge sie ungefragt mit."""
    from .workflow import repo

    jetzt = datetime.now(TZ)
    if row["status"] != "veroeffentlicht" or not row.get("wp_post_id") or (
            _kuenftig(row.get("fakten") or {}, jetzt) == _kuenftig(fakten, jetzt)):
        return False
    vorher = _vormerkung(repo.aktionen(store, row["id"]))
    mensch = korrektur_offen(store, row) and vorher != GEAENDERT
    if not store.update_draft(row["id"], nur_status=("veroeffentlicht",), stand=row["stand"], fakten=fakten,
                              fingerprint=fingerprint, hinweise=row["hinweise"] + [notiz], **neue_texte(row, fakten)):
        return False
    repo.aktion(store, wer="dienst", aktion=WARTET if mensch else GEAENDERT, draft_id=row["id"], story_id=row.get("story_id"),
                kanal="website", ausloeser="dienst", notiz=notiz[:200])
    return True


def uebertragen(settings, store, wp=None) -> int:
    """Vorgemerkte Kinolisten auf die Website bringen; gibt die Zahl der aktualisierten Beiträge zurück."""
    from . import autopilot
    from .publisher import aktualisieren, korrektur_payload, make_wordpress, voruebergehend
    from .wordpress import TamilRadarClient
    from .workflow import repo

    offen = [r[0] for r in store.db.execute(
        "SELECT d.id FROM drafts d WHERE d.typ = 'kino_termine' AND d.status = 'veroeffentlicht' AND d.wp_post_id IS NOT NULL "
        "AND (SELECT a.aktion FROM editorial_actions a WHERE a.draft_id = d.id AND a.aktion IN (?, ?, ?, 'korrigiert', "
        "'veroeffentlicht') ORDER BY a.id DESC LIMIT 1) = ? ORDER BY d.id", (GEAENDERT, WARTET, UEBERTRAGEN, GEAENDERT))]
    konf = autopilot.konfig()
    if not offen or not konf.an or not autopilot.umfang_weit(store, settings, konf) or autopilot.zielsperre(store, settings, konf) \
            or schalter.gestoppt(store, autopilot.KANAL):
        return 0
    try:
        wp = wp or make_wordpress(settings)
    except Exception as exc:  # noqa: BLE001 – Website weg oder Zugang fehlt: alles bleibt vorgemerkt
        log.warning("Kinolisten folgen im nächsten Lauf: %s", exc)
        return 0
    if not isinstance(wp, TamilRadarClient):
        return 0
    n = 0
    for draft_id in offen:
        row = store.get_draft(draft_id)
        try:
            schalter.pruefen(store, "website")  # unmittelbar vor dem Aufruf an WordPress
            post = aktualisieren(wp, row["uid"], korrektur_payload(row))
        except schalter.Gestoppt:
            return n
        except Exception as exc:  # noqa: BLE001 – Störung: bleibt vorgemerkt, der nächste Lauf versucht es wieder
            log.warning("Kinoliste %s nicht übertragen: %s", draft_id, exc)
            if voruebergehend(exc):
                return n
            # Endgültig (etwa Beitrag in WordPress gelöscht): nicht bei jedem Lauf neu anklopfen, im Cockpit zeigen
            repo.aktion(store, wer="dienst", aktion=WARTET, draft_id=draft_id, story_id=row.get("story_id"),
                        kanal="website", ausloeser="dienst", notiz=f"nicht übertragen: {exc}"[:200])
            continue
        repo.aktion(store, wer="dienst", aktion=UEBERTRAGEN, draft_id=draft_id, story_id=row.get("story_id"),
                    fassung=repo.fassung_hash(row), wp_post_id=row["wp_post_id"], kanal="website", ausloeser="dienst",
                    notiz="neue Spielorte" + ("; Text in WordPress von Hand geändert, bleibt stehen"
                                              if post.get("handarbeit") else ""))
        store.event("kinoliste_uebertragen", id=draft_id, titel=row["titel"], wp_post_id=row["wp_post_id"])
        n += 1
    return n
