"""Veröffentlichen freigegebener Entwürfe in WordPress („Direkt posten“ und Timer-Lauf).

Stopp-Schalter „website“ (oder „alles“): `publish_draft` prüft ihn unmittelbar vor dem ersten Aufruf an WordPress;
der Timer-Lauf überträgt dann nichts, Freigegebenes wartet und geht beim ersten Lauf nach dem Einschalten hinaus.
Jede Übertragung im Lauf steht mit Auslöser „dienst“ und Kanal im Protokoll der Aktionen.

Lizenz-Gate (Spezifikation Bilder 3.3): unmittelbar vor dem Senden prüft `publish_draft` den Lizenz-Datensatz des
Bildes und den Alt-Text; fehlt etwas, wird nichts gesendet („Lizenz unvollständig: …“, Status „Fehler“, Protokoll).
"""

from __future__ import annotations

import base64
import logging
import re
from datetime import datetime, timedelta, timezone

import requests

from . import kinoliste, lizenz, schalter, termine
from .config import Settings
from .images import load_image
from .render import render_content
from .store import Store
from .wordpress import TamilRadarClient, VonHandGeaendert, WordPress, make_client, slugify

log = logging.getLogger(__name__)

# Meta-Felder, die der Radar an das Plugin übergibt (Spalte im Store → Meta-Schlüssel)
META_FIELDS = (
    ("relevanz", "radar_relevanz"), ("quelle_name", "quelle_name"), ("quelle_url", "quelle_url"),
    ("quelle_datum", "quelle_datum"), ("quelle_sprache", "quelle_sprache"), ("bild_credit", "bild_credit"),
    ("bild_origin", "bild_origin"), ("ort", "ort"), ("event_datum", "event_datum"), ("event_ort", "event_ort"),
    ("ticket_url", "ticket_url"),
    # aus dem Lizenz-Datensatz (lizenz_meta): Kürzel, Lizenz-Adresse und Seite der Bildquelle für Links im Theme
    ("bild_lizenz", "bild_lizenz"), ("bild_lizenz_url", "bild_lizenz_url"), ("bild_quelle_url", "bild_quelle_url"),
    # Symbolbild (1 bei KI- und Poolbildern) und Originalmaße, daran erkennt das Theme „zugeschnitten“ (Übergabe 6b)
    ("bild_symbolbild", "bild_symbolbild"), ("bild_breite", "bild_breite"), ("bild_hoehe", "bild_hoehe"),
)

TERMIN_FAKTEN = tuple(termine.TERMIN_FELDER)  # event_ende, event_veranstalter, event_preis, event_land (in `fakten`)


def _http(url: str | None) -> str:
    url = (url or "").strip()
    return url if url.startswith(("https://", "http://")) and len(url) <= 2000 else ""


def _pixel(wert) -> int:
    try:
        return max(0, int(wert or 0))
    except (TypeError, ValueError):
        return 0


def ist_symbolbild(asset: dict | None) -> bool:
    """KI- und Poolbilder sind Symbolbilder (Spezifikation Bilder G5, 4.8) – nach Herkunft oder Kürzel."""
    asset = asset or {}
    return asset.get("herkunft") in ("ki", "pool") or asset.get("lizenz_kuerzel") == "ki-symbolbild"


def lizenz_meta(asset: dict | None) -> dict:
    """Felder aus dem Lizenz-Datensatz, die mit dem Beitrag nach WordPress gehen (L19, Übergabe 6b): Kürzel,
    Lizenz-Adresse, Dateiseite, Symbolbild (1/0) und Originalmaße (0 = unbekannt, wird nicht gesendet)."""
    if not asset:
        return {}
    return {"bild_lizenz": asset.get("lizenz_kuerzel") or "", "bild_lizenz_url": _http(asset.get("lizenz_url")),
            "bild_quelle_url": _http(asset.get("quelle_url")), "bild_symbolbild": 1 if ist_symbolbild(asset) else 0,
            "bild_breite": _pixel(asset.get("original_breite")), "bild_hoehe": _pixel(asset.get("original_hoehe"))}


def radar_meta(row: dict) -> dict:
    """Meta für das Plugin: Herkunft, Bildnachweis, Ort, Event- und Kinodaten."""
    meta = {"radar_uid": row["uid"]}
    if row.get("story_id"):
        meta["radar_story_id"] = int(row["story_id"])  # Redaktion v2: Verweis auf Story, Belege und Kosten im Radar
    for column, key in META_FIELDS:
        value = row.get(column)
        if value not in (None, "", 0):
            meta[key] = value
    if row.get("typ") == "kino_termine" and row.get("fakten"):
        meta["kino_fakten"] = termine.kino_fakten_bereinigt(row["fakten"])  # Kinoname ohne Stadt (6c)
    if row.get("typ") == "event":
        # Termin (Scan, Agent-Modus oder Einsendung): Beginn, Ende, „Ort, Stadt“, Land, Veranstalter, Eintritt und die
        # Stadt als `ort` – einheitlich, unbrauchbare Werte fehlen (Übergabe 6, 6e a)
        for key in ("event_datum", "event_ort", "ort"):
            meta.pop(key, None)
        meta.update(termine.termin_meta(row.get("event_datum") or "", row.get("event_ort") or "", row.get("ort") or "",
                                        row.get("fakten") or {}))
    else:
        for key in ("event_datum", "event_ort", "ticket_url"):
            meta.pop(key, None)
    return meta


def bild_payload(row: dict, settings: Settings) -> dict:
    path = settings.bilder_dir / (row.get("bild_datei") or "")
    if not row.get("bild_datei") or not path.exists():
        return {}
    return {
        "daten": base64.b64encode(path.read_bytes()).decode("ascii"),
        "dateiname": path.name,
        "alt": row.get("bild_alt") or "",  # Pflicht nach dem Lizenz-Gate, kein Rückfall auf den Titel (5.5)
        "credit": row.get("bild_credit") or "",
    }


MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
          "Dezember")


def ist_nachtrag(row: dict) -> bool:
    return row.get("herkunft") == "nachtrag" and bool(row.get("ereignis_datum"))


def nachtrag_vermerk(row: dict, jetzt: datetime | None = None) -> str:
    """Sichtbarer Vermerk am Ende eines Nachtrags (eigener Absatz, kein Beleg-Absatz: er entsteht erst beim
    Veröffentlichen, nach Gate und Freigabe). Monat und Jahr der tatsächlichen Veröffentlichung."""
    try:
        from zoneinfo import ZoneInfo

        jetzt = (jetzt or datetime.now(timezone.utc)).astimezone(ZoneInfo("Europe/Berlin"))
    except Exception:  # noqa: BLE001 – ohne Zeitzonendaten gilt UTC
        jetzt = jetzt or datetime.now(timezone.utc)
    jahr = str(row.get("ereignis_datum") or "")[:4]
    return (f"<p><em>Nachtrag der Redaktion: Dieser Beitrag wurde im {MONATE[jetzt.month - 1]} {jetzt.year} für den "
            f"Rückblick auf das Jahr {jahr} geschrieben.</em></p>")


RUECKBLICK_AB_TAGEN = 14  # jüngere oder kommende Ereignisse sind aktuell, kein Rückblick


def ist_rueckblick(row: dict, jetzt: datetime | None = None) -> bool:
    """Nachtrag zu einem Ereignis, das bei der Veröffentlichung mehr als 14 Tage zurückliegt."""
    if not ist_nachtrag(row):
        return False
    try:
        tag = datetime.strptime(str(row.get("ereignis_datum"))[:10], "%Y-%m-%d").date()
    except ValueError:
        return True  # unlesbares Datum: lieber kennzeichnen als still weglassen
    heute = (jetzt or datetime.now(timezone.utc)).date()
    return (heute - tag).days > RUECKBLICK_AB_TAGEN


def inhalt_fuer_wp(row: dict, jetzt: datetime | None = None) -> str:
    inhalt = render_content(row)
    if ist_rueckblick(row, jetzt):
        inhalt = inhalt.rstrip() + "\n" + nachtrag_vermerk(row, jetzt)
    return inhalt


def _schlagworte(row: dict) -> list:
    return [s for s in (row.get("schlagworte") or []) if str(s).strip()]


def _seo(row: dict) -> dict:
    return {"title": row.get("seo_titel") or row["titel"],
            "description": row.get("meta_beschreibung") or row.get("teaser") or "",
            "focus": (_schlagworte(row) or [""])[0]}


def plugin_payload(row: dict, settings: Settings, status: str, jetzt: datetime | None = None) -> dict:
    """Nachtrag: `datum` = Ereignisdatum (12 Uhr Ortszeit), damit WordPress den Beitrag am Tag des Ereignisses
    einsortiert; dazu der Vermerk am Ende. Normale Entwürfe bleiben unverändert."""
    payload = {
        "titel": row["titel"],
        "inhalt": inhalt_fuer_wp(row, jetzt),
        "teaser": row.get("teaser") or "",
        "status": status,
        "slug": slugify(row["titel"]),
        "kategorie": row.get("kategorie") or "news",
        "schlagworte": _schlagworte(row),
        "meta": radar_meta(row),
        "seo": _seo(row),
        "bild": bild_payload(row, settings),
    }
    if ist_nachtrag(row):
        payload["datum"] = f"{str(row['ereignis_datum'])[:10]} 12:00:00"
    return payload


KORREKTUR_META = ("event_datum", "event_ort", "ort", "ticket_url", *TERMIN_FAKTEN)


def korrektur_payload(row: dict, jetzt: datetime | None = None) -> dict:
    """Änderung an einem schon veröffentlichten Beitrag (PUT beitrag/{uid}): Texte, Rubrik, Schlagworte, SEO und bei
    Terminen die Termindaten (geleerte Felder leert auch die Website). Status, Adresse, Datum und Bild bleiben."""
    payload = {"titel": row["titel"], "inhalt": inhalt_fuer_wp(row, jetzt), "teaser": row.get("teaser") or "",
               "kategorie": row.get("kategorie") or "news", "schlagworte": _schlagworte(row), "seo": _seo(row)}
    if row.get("typ") == "event":
        meta = radar_meta(row)
        payload["meta"] = {key: meta.get(key, "") for key in KORREKTUR_META}
    elif row.get("typ") == "kino_termine" and row.get("fakten"):
        payload["meta"] = {"kino_fakten": termine.kino_fakten_bereinigt(row["fakten"]), "ort": row.get("ort") or ""}
    return payload


def seo_meta(settings: Settings, row: dict) -> dict | None:
    """Meta-Felder des SEO-Plugins – nur wirksam, wenn das Plugin sie per REST freigibt."""
    titel, desc = row.get("seo_titel") or row.get("titel"), row.get("meta_beschreibung") or row.get("teaser")
    if settings.wp_seo_meta == "rankmath":
        return {"rank_math_title": titel, "rank_math_description": desc}
    if settings.wp_seo_meta == "yoast":
        return {"_yoast_wpseo_title": titel, "_yoast_wpseo_metadesc": desc}
    return None


def make_wordpress(settings: Settings) -> WordPress | TamilRadarClient:
    """Client des Plugins tamil-radar; die Core-REST nur mit RADAR_WP_OHNE_PLUGIN=an."""
    return make_client(settings.wp_url, settings.wp_user, settings.wp_app_password, ohne_plugin=settings.wp_ohne_plugin)


def _finish(row: dict, store: Store, post: dict, status: str, edit_link: str) -> dict:
    if status == "publish":
        link = post.get("link") or edit_link
        store.mark_published(row["id"], post.get("id"), link)
        store.event("veroeffentlicht", id=row["id"], titel=row["titel"], wp_post_id=post.get("id"), link=link)
    else:
        store.mark_in_wordpress(row["id"], post.get("id"), edit_link)
        store.event("in_wordpress", id=row["id"], titel=row["titel"], wp_post_id=post.get("id"), link=edit_link)
        link = edit_link
    return {"post_id": post.get("id"), "link": link, "edit_link": edit_link, "status": status}


def aktualisieren(wp: TamilRadarClient, uid: str, payload: dict) -> dict:
    """Schreiben, ohne Handarbeit in WordPress zu überschreiben: dann gehen nur Daten (Spielzeiten, Termin) und Status
    hinaus, Titel, Text, Teaser und SEO bleiben. Antwort mit `handarbeit` = True, wenn das so war."""
    try:
        return wp.update(uid, {**payload, "nur_unberuehrt": True})
    except VonHandGeaendert:
        rest = {k: v for k, v in payload.items() if k in ("meta", "status")}
        post = wp.update(uid, rest) if rest else wp.get(uid) or {}
        return {**post, "handarbeit": True}


def publish_via_plugin(row: dict, settings: Settings, wp: TamilRadarClient, store: Store, status: str) -> dict:
    """Ein Aufruf ans Plugin. Gibt es den Beitrag schon (409), entscheidet sein Zustand: im Papierkorb → Fehler für einen
    Menschen; Entwurf → geht mit der freigegebenen Fassung online; online → Kinolisten werden aktualisiert, sonst
    übernommen. Handarbeit in WordPress bleibt dabei stehen."""
    payload = plugin_payload(row, settings, status)
    post = wp.create(payload)
    if post.get("duplikat"):
        ist = post.get("status") or (wp.get(row["uid"]) or {}).get("status")  # älteres Plugin: Status fehlt im 409
        post["status"] = ist
        if ist == "trash":
            raise RuntimeError("Der Beitrag liegt in WordPress im Papierkorb – dort wiederherstellen oder endgültig löschen, "
                               "dann erneut freigeben")
        online = {"status": status} if status == "publish" and ist != "publish" else {}
        if row.get("typ") == "kino_termine" or online:
            felder = ("titel", "inhalt", "teaser", "meta", *(("kategorie", "schlagworte", "seo") if online else ()))
            post = aktualisieren(wp, row["uid"], {k: payload[k] for k in felder} | online)
            store.event("aktualisiert", id=row["id"], titel=row["titel"], wp_post_id=post.get("id"),
                        grund="vorhandener Entwurf veröffentlicht" if online else "Kinoliste")
        else:
            log.info("Beitrag %s existiert schon in WordPress (Post %s)", row["uid"], post.get("id"))
    edit_link = wp.edit_link(post)
    wp_status = post.get("status") or status
    return _finish(row, store, post, "publish" if wp_status == "publish" else wp_status, edit_link)


def publish_draft(row: dict, settings: Settings, wp: WordPress | TamilRadarClient, store: Store,
                  status: str | None = None) -> dict:
    """Bild hochladen, Beitrag anlegen, Entwurf als veröffentlicht (oder WP-Entwurf) markieren.

    Der Entwurf muss vorher per `store.claim_draft`/`claim_for_publish` reserviert sein.
    Wirft bei WordPress-Fehlern; der Aufrufer markiert dann `fehler`.
    """
    status = status or settings.wp_post_status
    schalter.pruefen(store, "website")  # unmittelbar vor dem ersten Aufruf an WordPress
    asset = lizenz.pruefen_fuer_wp(store, row, settings)  # LizenzFehlt: nichts gesendet
    row = {**row, **lizenz_meta(asset)}
    if isinstance(wp, TamilRadarClient):
        return publish_via_plugin(row, settings, wp, store, status)
    if ist_nachtrag(row):
        # Der alte REST-Weg kennt kein Ereignisdatum: der Beitrag stünde mit heutigem Datum auf der Website
        raise RuntimeError("Nachtrag nur über das Plugin tamil-radar veröffentlichen (Ereignisdatum) – ohne Plugin "
                           "nicht gesendet")
    media_id = None
    if row.get("bild_datei"):
        path = settings.bilder_dir / row["bild_datei"]
        if path.exists():
            media_id = wp.upload_media(load_image(path, row.get("bild_credit") or ""), row.get("bild_alt") or "")
    post = wp.create_post(
        title=row["titel"],
        content=render_content(row),
        excerpt=row.get("teaser") or "",
        status=status,
        category_slug=row.get("kategorie") or "news",
        tags=row.get("schlagworte") or [],
        media_id=media_id,
        slug=slugify(row["titel"]),
        meta=seo_meta(settings, row),
    )
    return _finish(row, store, post, status, wp.edit_link(post))


KANAL = "website"


def zurueckhalten_protokollieren(store: Store) -> int:
    """Website angehalten: je freigegebenem Entwurf einmal je Stopp eine Zeile „zurueckgehalten“ (mit dem Schalter als
    Grund) – nicht bei jedem Lauf alle drei Minuten erneut."""
    from .workflow import repo

    sperre = schalter.sperre(store, KANAL)
    if sperre is None:
        return 0
    n = 0
    for row in store.db.execute(
            "SELECT d.id, d.story_id FROM drafts d WHERE d.status = 'freigegeben' AND NOT EXISTS (SELECT 1 FROM "
            "editorial_actions a WHERE a.draft_id = d.id AND a.aktion = 'zurueckgehalten' AND a.ts >= ?)",
            (sperre["seit"],)).fetchall():
        repo.aktion(store, wer="dienst", aktion="zurueckgehalten", draft_id=row["id"], story_id=row["story_id"],
                    kanal=KANAL, ausloeser="dienst", notiz=f"Schalter „{sperre['kanal']}“ angehalten seit {sperre['seit']}")
        n += 1
    return n


VERTAGEN_STD = 24  # so lange versucht der Lauf es von selbst, danach „Fehler“ für einen Menschen
HAENGT_MIN = 15
_CODE_RE = re.compile(r"-> (\d{3})\b")


def voruebergehend(exc: Exception) -> bool:
    """Website nicht erreichbar, überlastet oder im Neustart – kein Fehler des Beitrags."""
    if isinstance(exc, requests.RequestException):
        return True
    m = _CODE_RE.search(str(exc)) if isinstance(exc, RuntimeError) else None
    return bool(m) and (m[1] in ("408", "429") or m[1].startswith("5"))


def _darf_warten(row: dict) -> bool:
    try:
        frei = datetime.fromisoformat(row.get("freigegeben_at") or "")
    except ValueError:
        return False
    return datetime.now(timezone.utc) - frei < timedelta(hours=VERTAGEN_STD)


def publish_approved(settings: Settings, store: Store, wp: WordPress | None = None, limit: int = 10) -> list:
    """Timer-Lauf: alles Freigegebene veröffentlichen, das noch nicht gepostet ist – außer der Schalter hält an."""
    from .pipeline import Result  # zirkulärer Import vermeiden
    from .waechter import absage_quelle
    from .workflow import repo

    results: list[Result] = []
    if schalter.gestoppt(store, KANAL):
        zurueckhalten_protokollieren(store)
        return results
    kinoliste.uebertragen(settings, store, wp)
    grenze = (datetime.now(timezone.utc) - timedelta(minutes=HAENGT_MIN)).isoformat(timespec="seconds")
    haengend = store.claims_haengend(grenze)
    if not haengend and not store.db.execute("SELECT 1 FROM drafts WHERE status = 'freigegeben' LIMIT 1").fetchone():
        return results
    try:
        wp = wp or make_wordpress(settings)  # vor dem Reservieren: ist die Website weg, bleibt alles „freigegeben“
    except requests.RequestException as exc:
        log.warning("%s – Freigegebenes folgt im nächsten Lauf", exc)
        return results
    for draft_id in haengend:  # abgebrochener Lauf: das Plugin erkennt an der Kennung, ob der Beitrag schon da ist
        if (store.get_draft(draft_id) or {}).get("fehler") == store.ABSICHT_ENTWURF:  # nie freigegeben: nie von selbst live
            store.mark_publish_failed(draft_id, "Übertragung als WordPress-Entwurf abgebrochen – bitte noch einmal wählen")
        elif isinstance(wp, TamilRadarClient):
            store.release_claim(draft_id)
            store.event("uebertragung_wiederholt", id=draft_id)
        else:
            store.mark_publish_failed(draft_id, "Übertragung abgebrochen – bitte prüfen, ob der Beitrag schon online ist")
    claimed = store.claim_for_publish(limit)
    for i, row in enumerate(claimed):
        absage = absage_quelle(store, row, seit=row.get("freigegeben_at") or "") if row.get("typ") == "event" else None
        if absage:  # erst nach der Freigabe bekannt geworden: ein Mensch sieht noch einmal hin
            grund = f"Termin vielleicht abgesagt oder verschoben: „{(absage['titel'] or absage['auszug'] or '')[:120]}“"
            store.mark_publish_failed(row["id"], f"{grund} – bitte ansehen, dann erneut freigeben")
            repo.aktion(store, wer="dienst", aktion="zurueckgehalten", draft_id=row["id"], story_id=row.get("story_id"),
                        kanal=KANAL, ausloeser="dienst", notiz=grund)
            results.append(Result(row["titel"], "fehler", row.get("kategorie") or "", note=grund, draft_id=row["id"]))
            continue
        try:
            info = publish_draft(row, settings, wp, store)
        except schalter.Gestoppt:
            for rest in claimed[i:]:  # mitten im Lauf angehalten: der Rest wartet wieder als „freigegeben“
                store.release_claim(rest["id"])
            zurueckhalten_protokollieren(store)
            break
        except Exception as exc:  # noqa: BLE001 - ein fehlerhafter Beitrag stoppt den Lauf nicht
            # Nur über das Plugin: es erkennt an der Kennung, ob ein Beitrag trotz verlorener Antwort schon da ist
            if isinstance(wp, TamilRadarClient) and voruebergehend(exc) and _darf_warten(row):
                log.warning("Website nicht erreichbar (%s) – %s folgt im nächsten Lauf", exc, row["titel"])
                store.publish_vertagen(row["id"], str(exc))
                results.append(Result(row["titel"], "vertagt", row.get("kategorie") or "", note=str(exc)[:200],
                                      draft_id=row["id"]))
                if isinstance(exc, requests.RequestException):  # nicht für jeden Beitrag die volle Wartezeit absitzen
                    for rest in claimed[i + 1:]:
                        store.release_claim(rest["id"])
                    break
                continue
            log.exception("Veröffentlichen fehlgeschlagen: %s", row["titel"])
            store.mark_publish_failed(row["id"], str(exc))
            if isinstance(exc, lizenz.LizenzFehlt):
                repo.aktion(store, wer="dienst", aktion="lizenz_fehlt", draft_id=row["id"], story_id=row.get("story_id"),
                            kanal=KANAL, ausloeser="dienst", notiz=str(exc)[:200])
            store.event("fehler", id=row["id"], titel=row["titel"], fehler=str(exc)[:300], schritt="veroeffentlichen")
            results.append(Result(row["titel"], "fehler", row.get("kategorie") or "", note=str(exc)[:200], draft_id=row["id"]))
            continue
        repo.aktion(store, wer="dienst", aktion="veroeffentlicht" if info["status"] == "publish" else "in_wordpress",
                    draft_id=row["id"], story_id=row.get("story_id"), fassung=repo.fassung_hash(row),
                    wp_post_id=info.get("post_id"), kanal=KANAL, ausloeser="dienst")
        results.append(Result(row["titel"], "veroeffentlicht", row.get("kategorie") or "", info["link"], draft_id=row["id"]))
    return results
