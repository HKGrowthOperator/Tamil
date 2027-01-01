"""Lesezugang für Auswertungen (Pilot): GET /api/bericht mit `Authorization: Bearer <RADAR_LESE_TOKEN>` oder
`<RADAR_AGENT_TOKEN>`.
Agent-Modus übers Netz: GET /api/agent/export und POST /api/agent/import mit `Bearer <RADAR_AGENT_TOKEN>` – dieselbe
Aufgabenmappe und derselbe Import wie `agent export/import --v2`, mit allen Gates. POST /api/agent/vorschlag nimmt
Nachtrag-Vorschläge mit Quellen an (`nachtrag.annehmen`, kein Modell); POST /api/agent/bild setzt ein Bild mit
Nachweis an einem wartenden Entwurf (`bildvorschlag.annehmen`, kein Modell; Weg „symbolbild“ mit dem Bild als base64,
Körper bis 12 MiB).

Nur lesen, kein Login, keine Änderungen. Ohne RADAR_LESE_TOKEN und RADAR_AGENT_TOKEN gibt es den Endpunkt nicht (404).
Er liefert Storys, Quellen-Dokumente, Claims, Entwürfe, Fassungen mit Belegen, Kosten je Aufruf, Warteschlange und
Budget und den Bereitschafts-Check (`bereit`: je Automation Stand und fehlende Variablen*namen*) – nie Benutzer,
Sitzungen oder Werte von Einstellungen.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, g, jsonify, request

from .. import bereit, messwoche, schalter, waechter
from ..workflow import funde, jobs, repo
from . import get_store, gleich

api = Blueprint("api", __name__)

TEXT_MAX = 8000  # Zeichen je Quellen-Dokument


def _berechtigt(*tokens: str) -> bool:
    """Bearer-Token gegen die gesetzten Tokens prüfen (zeitkonstant, jedes gesetzte wird verglichen).

    Ist keines gesetzt, gibt es den Endpunkt nicht (404)."""
    gesetzt = [t for t in tokens if t]
    if not gesetzt:
        abort(404)
    kopf = request.headers.get("Authorization", "")
    wert = kopf[7:].strip() if kopf.startswith("Bearer ") else ""
    treffer = [gleich(wert, t) for t in gesetzt]  # alle vergleichen, kein früher Abbruch
    return bool(wert) and any(treffer)


def _angehalten(exc: schalter.Gestoppt):
    """409: Der Schalter hält die Redaktion an – nichts abgerufen, nichts angelegt."""
    resp = jsonify({"fehler": str(exc), "kanal": exc.sperre["kanal"], "seit": exc.sperre["seit"]})
    resp.status_code = 409
    return resp


def _abgewiesen():
    resp = jsonify({"fehler": "nicht berechtigt"})
    resp.status_code = 401
    resp.headers["WWW-Authenticate"] = 'Bearer realm="radar"'
    return resp


@api.get("/api/agent/export")
def agent_export():
    if not _berechtigt(g.settings.agent_token):
        return _abgewiesen()
    from ..agent_v2 import ids_lesen, paket_v2, uebersicht

    try:
        limit = min(20, max(1, int(request.args.get("limit", 5))))
    except ValueError:
        limit = 5
    nur = request.args.get("nur")
    if nur not in (None, "uebersicht"):
        return jsonify({"fehler": "nur: erlaubt ist „uebersicht“"}), 400
    ids = None
    if "ids" in request.args:
        try:
            ids = ids_lesen(request.args.get("ids", ""))
        except ValueError as exc:
            return jsonify({"fehler": str(exc)}), 400
    try:
        if nur == "uebersicht":  # nur die Liste, ohne Dokumente und ohne Abruf nach außen
            return jsonify(uebersicht(get_store(), ids=ids))
        return jsonify(paket_v2(get_store(), g.settings, limit=limit, ids=ids))
    except schalter.Gestoppt as exc:
        return _angehalten(exc)


@api.post("/api/agent/import")
def agent_import():
    if not _berechtigt(g.settings.agent_token):
        return _abgewiesen()
    from ..agent_v2 import import_daten

    raw = request.get_json(silent=True)
    if raw is None:
        return jsonify({"fehler": "JSON erwartet"}), 400
    von = str(request.args.get("von") or "claude-code")[:60]
    try:
        stats = import_daten(get_store(), g.settings, raw, von=von)
    except schalter.Gestoppt as exc:
        return _angehalten(exc)
    except ValueError as exc:
        return jsonify({"fehler": str(exc)}), 400
    get_store().event("agent_api", von=von, **{k: v for k, v in stats.items() if k != "fehler"},
                      fehler=len(stats["fehler"]))
    return jsonify(stats)


@api.post("/api/agent/vorschlag")
def agent_vorschlag():
    """Nachtrag: Vorschläge mit Quellen annehmen – der Radar holt die Quellen selbst, legt Storys an, kein Modell."""
    if not _berechtigt(g.settings.agent_token):
        return _abgewiesen()
    from ..nachtrag import annehmen

    raw = request.get_json(silent=True)
    if raw is None:
        return jsonify({"fehler": "JSON erwartet"}), 400
    von = str(request.args.get("von") or "claude-code")[:60]
    from ..nachtrag import WEB_FRIST_GESAMT, WEB_MAX_VORSCHLAEGE

    try:
        out = annehmen(get_store(), g.settings, raw, von=von, max_vorschlaege=WEB_MAX_VORSCHLAEGE,
                       frist_gesamt=WEB_FRIST_GESAMT)
    except schalter.Gestoppt as exc:
        return _angehalten(exc)
    except ValueError as exc:
        return jsonify({"fehler": str(exc)}), 400
    get_store().event("agent_api_vorschlag", von=von, **{k: v for k, v in out.items() if isinstance(v, int)})
    if out.get("angehalten"):  # mitten im Stapel angehalten: 409, mit den bis dahin erzielten Ergebnissen
        return jsonify({"fehler": "Redaktion angehalten", **out["angehalten"], **out}), 409
    return jsonify(out)


@api.post("/api/agent/bild")
def agent_bild():
    """Bild mit Nachweis: der Radar prüft Herkunft und Rechte selbst, holt das Bild und setzt es am wartenden Entwurf."""
    if not _berechtigt(g.settings.agent_token):
        return _abgewiesen()
    from ..bildvorschlag import WEB_FRIST_GESAMT, WEB_KOERPER_MAX, WEB_MAX_BILDER, annehmen

    # Weg „symbolbild“ trägt das Bild als base64: für diesen Aufruf mehr als die allgemeinen 8 MiB (erst nach dem Token)
    request.max_content_length = WEB_KOERPER_MAX
    raw = request.get_json(silent=True)
    if raw is None:
        return jsonify({"fehler": "JSON erwartet"}), 400
    von = str(request.args.get("von") or "claude-code")
    try:
        out = annehmen(get_store(), g.settings, raw, von=von, max_bilder=WEB_MAX_BILDER, frist_gesamt=WEB_FRIST_GESAMT)
    except schalter.Gestoppt as exc:
        return _angehalten(exc)
    except ValueError as exc:
        return jsonify({"fehler": str(exc)}), 400
    get_store().event("agent_api_bild", von=von, **{k: v for k, v in out.items() if isinstance(v, int)})
    if out.get("angehalten"):  # mitten im Stapel angehalten: 409, mit den bis dahin erzielten Ergebnissen
        return jsonify({"fehler": "Redaktion angehalten", **out["angehalten"], **out}), 409
    return jsonify(out)


@api.get("/api/bericht")
def bericht():
    # Lese-Token (Auswertung) oder Agent-Token (tägliche Redaktionsroutine mit nur einem Token)
    if not _berechtigt(g.settings.lese_token, g.settings.agent_token):
        return _abgewiesen()
    try:
        tage = min(60, max(1, int(request.args.get("tage", 7))))
    except ValueError:
        tage = 7
    from .redaktion import budget_stand

    store = get_store()
    seit = (datetime.now(timezone.utc) - timedelta(days=tage)).isoformat(timespec="seconds")
    storys = [dict(r) for r in store.db.execute(
        "SELECT * FROM stories WHERE aktualisiert >= ? OR erstellt >= ? ORDER BY id", (seit, seit))]
    for s in storys:
        sid = s["id"]
        s["dokumente"] = [{**d.model_dump(), "text": (d.text or "")[:TEXT_MAX]} for d in repo.dokumente(store, sid)]
        s["claims"] = [c.model_dump() for c in repo.claims(store, sid)]
        s["fassungen"] = [{k: f.get(k) for k in ("rolle", "von", "erstellt", "hash", "draft_id", "inhalt")}
                          for f in repo.fassungen(store, story_id=sid)]
        s["kosten"] = repo.kosten_story(store, sid)
        s["jobs"] = [dict(r) for r in store.db.execute(
            "SELECT id, schritt, status, versuche, fehler, aktualisiert FROM workflow_jobs WHERE story_id = ? ORDER BY id",
            (sid,))]
    entwuerfe = [{k: d.get(k) for k in ("id", "story_id", "status", "typ", "kategorie", "titel", "teaser", "inhalt_html",
                                         "hinweise", "quelle_name", "quelle_url", "weitere_quellen", "event_datum",
                                         "event_ort", "ticket_url", "bild_origin", "bild_credit", "relevanz", "ort",
                                         "created_at", "updated_at")}
                 for d in store.list_drafts(limit=500) if (d.get("created_at") or "") >= seit]
    return jsonify({
        "stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tage": tage,
        "budget": budget_stand(store),
        "warteschlange": jobs.zaehlen(store),
        "funde": funde.zaehlen(store),
        "messwoche": messwoche.bericht(store, g.settings, tage),
        "kosten": repo.kosten_bericht(store, tage=tage),
        "aufrufe": repo.usage_zeilen(store, tage=tage),
        "storys": storys,
        "entwuerfe": entwuerfe,
        "laeufe": store.recent_runs(20),
        "gestoppt": [{"kanal": z["kanal"], "seit": z["seit"]} for z in schalter.aktive(store)],
        "social": _social_stand(store, seit),
        "waechter": waechter.offene(store),
        "bereit": _bereit(store),
    })


def _bereit(store):
    """Bereitschafts-Check für den Bericht: nur Namen und Stände, ohne Freitext-Gründe der Stopp-Schalter. Scheitert
    er, bleibt der Bericht erreichbar (Fehlertext ohne Interna)."""
    import logging

    try:
        return bereit.pruefen(g.settings, None, store, gruende=False)
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).exception("Bereitschafts-Check im Bericht fehlgeschlagen")
        return {"fehler": "Bereitschafts-Check nicht verfügbar"}


SOCIAL_VON_HAND = ("entwurf", "von_hand", "unklar", "pausiert")  # wartet auf einen Menschen (WhatsApp: Posten von Hand)


def _social_stand(store, seit: str) -> dict:
    """Social je Kanal und Status (seit `seit`) und was ein Mensch erledigen muss – ohne Texte und Personendaten."""
    kanaele: dict[str, dict[str, int]] = {}
    for r in store.db.execute("SELECT kanal, status, COUNT(*) FROM social_beitraege WHERE erkannt_at >= ? "
                              "GROUP BY kanal, status ORDER BY kanal, status", (seit,)):
        kanaele.setdefault(r[0], {})[r[1]] = r[2]
    platz = ",".join("?" * len(SOCIAL_VON_HAND))
    von_hand = [dict(r) for r in store.db.execute(
        f"SELECT id, wp_post_id, kanal, status, titel, erkannt_at FROM social_beitraege WHERE status IN ({platz}) "
        "ORDER BY erkannt_at DESC, id DESC LIMIT 50", SOCIAL_VON_HAND)]
    return {"kanaele": kanaele, "von_hand": von_hand}
