"""Was die Redaktion im Cockpit mit Social-Beiträgen tut. Jede Aktion braucht eine Person, ändert nur aus dem
erwarteten Zustand (bedingtes UPDATE, kein Rennen mit dem Senden) und schreibt eine Zeile ins Protokoll.

Stoppen, Freigeben und Verwerfen wirken auf beide Meta-Zeilen eines Beitrags. Text ändern ebenso, solange beide
denselben Text tragen (Fassung 1, `facebook_text = "gleich"`); mit eigenem Facebook-Text nur auf die eine Zeile. WhatsApp ist ein Entwurf, den ein Mensch postet und danach als gepostet markiert.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from .. import schalter
from ..store import now_iso
from . import ERLEDIGT, META_KANAELE, OFFEN, regelwerk
from .ablauf import TEXT_MAX, UEBERLAUF_GRUND, _iso, _link_im_text, _protokoll, ohne_bio

GRUND_MAX = 300
STOPPBAR = ("karenz", "geplant", "pausiert")
AENDERBAR = ("karenz", "geplant", "von_hand")
STATUS_TEXT = {
    "von_hand": "von Hand entscheiden", "karenz": "Karenz", "gestoppt": "gestoppt", "geplant": "geplant",
    "wird_gesendet": "wird gesendet", "unklar": "Ausgang unklar", "veroeffentlicht": "veröffentlicht",
    "trocken": "Trockenlauf", "pausiert": "pausiert", "verworfen": "verworfen", "entwurf": "Entwurf",
    "gepostet": "gepostet",
}


def zeile(store, zeile_id: int) -> dict | None:
    row = store.db.execute("SELECT * FROM social_beitraege WHERE id = ?", (zeile_id,)).fetchone()
    return dict(row) if row else None


def _pflicht(zeile_id: int, store) -> dict:
    z = zeile(store, zeile_id)
    if z is None:
        raise LookupError(f"Social-Beitrag {zeile_id} gibt es nicht")
    return z


def _person(wer: str) -> str:
    wer = (wer or "").strip()
    if not wer:
        raise ValueError("Person fehlt")
    return wer


def _grund(grund: str) -> str:
    grund = " ".join((grund or "").split())[:GRUND_MAX]
    if not grund:
        raise ValueError("Grund fehlt")
    return grund


def text_gemeinsam(store, z: dict) -> bool:
    """Tragen Instagram und Facebook dieses Beitrags denselben Text? (Fassung 1: ja; Facebook ohne „Link in der
    Bio“.)"""
    texte = {r[0]: r[1] for r in store.db.execute(
        "SELECT kanal, text FROM social_beitraege WHERE wp_post_id = ? AND kanal IN ('instagram', 'facebook')",
        (z["wp_post_id"],))}
    if len(texte) < 2:
        return True
    return ohne_bio(texte["instagram"]) == ohne_bio(texte["facebook"])


def _meta_setzen(store, z: dict, aus: tuple[str, ...], *, kanaele: tuple[str, ...] = META_KANAELE,
                 **felder) -> list[dict]:
    """Die Meta-Zeilen des Beitrags (Standard: beide) bedingt umstellen; gibt die geänderten Zeilen (vorher) zurück."""
    felder["aktualisiert"] = now_iso()
    zeilen = [dict(r) for r in store.db.execute(
        f"SELECT * FROM social_beitraege WHERE wp_post_id = ? AND kanal IN ({','.join('?' * len(kanaele))}) "
        f"AND status IN ({','.join('?' * len(aus))})", (z["wp_post_id"], *kanaele, *aus))]
    geaendert = []
    for r in zeilen:
        spalten = ", ".join(f"{k} = ?" for k in felder)
        cur = store._write(f"UPDATE social_beitraege SET {spalten} WHERE id = ? AND status = ?",
                           (*felder.values(), r["id"], r["status"]))
        if cur.rowcount == 1:
            geaendert.append(r)
    return geaendert


def stoppen(store, zeile_id: int, *, wer: str, grund: str) -> int:
    """Während der Karenz (oder solange geplant/pausiert) anhalten: der Beitrag geht nicht hinaus."""
    wer, grund = _person(wer), _grund(grund)
    z = _pflicht(zeile_id, store)
    geaendert = _meta_setzen(store, z, STOPPBAR, status="gestoppt", entschieden_von=wer,
                             entscheidung=f"gestoppt: {grund}")
    if not geaendert:
        raise ValueError("Nicht mehr stoppbar: der Beitrag ist schon gesendet, entschieden oder gestoppt")
    for r in geaendert:
        _protokoll(store, r, "social_gestoppt", grund, wer=wer, ausloeser="person")
    return len(geaendert)


ZURUECKGEZOGEN_STOPPBAR = ("karenz", "geplant", "pausiert", "von_hand", "entwurf")  # noch nicht hinausgegangen


def beitrag_zurueckgezogen(store, wp_post_id: int, *, wer: str, grund: str = "Beitrag zurückgezogen") -> dict:
    """Der Website-Beitrag wurde zurückgezogen (Festlegung Autopilot, Rückruf): alle Social-Zeilen dazu, die noch nicht
    hinausgegangen sind (Karenz, geplant, pausiert, von Hand, WhatsApp-Entwurf), auf „gestoppt“ mit Grund und
    Protokoll. Schon Veröffentlichtes bleibt; gezählt wird es für die Meldung im Cockpit."""
    wer, grund = _person(wer), _grund(grund)
    marks = ",".join("?" * len(ZURUECKGEZOGEN_STOPPBAR))
    zeilen = [dict(r) for r in store.db.execute(
        f"SELECT * FROM social_beitraege WHERE wp_post_id = ? AND status IN ({marks})",
        (wp_post_id, *ZURUECKGEZOGEN_STOPPBAR))]
    gestoppt = 0
    for r in zeilen:
        cur = store._write("UPDATE social_beitraege SET status = 'gestoppt', entschieden_von = ?, entscheidung = ?, "
                           "aktualisiert = ? WHERE id = ? AND status = ?",
                           (wer, f"gestoppt: {grund}", now_iso(), r["id"], r["status"]))
        if cur.rowcount == 1:
            _protokoll(store, r, "social_gestoppt", grund, wer=wer, ausloeser="person")
            gestoppt += 1
    draussen = store.db.execute(
        f"SELECT COUNT(*) FROM social_beitraege WHERE wp_post_id = ? AND status IN ('veroeffentlicht', 'gepostet', "
        f"'wird_gesendet', 'unklar')", (wp_post_id,)).fetchone()[0]
    return {"gestoppt": gestoppt, "veroeffentlicht": draussen}


def text_aendern(store, zeile_id: int, text: str, *, wer: str) -> int:
    wer = _person(wer)
    text = (text or "").replace("\r\n", "\n").strip()
    if not text:
        raise ValueError("Text fehlt")
    if len(text) > TEXT_MAX:
        raise ValueError(f"Text länger als {TEXT_MAX} Zeichen (Grenze von Instagram)")
    z = _pflicht(zeile_id, store)
    if z["link"] and not _link_im_text(z["link"], text):
        # der Abgleich nach einem Abbruch findet den Beitrag bei Meta nur über diesen Link
        raise ValueError(f"Der Link auf tamil.de muss im Text stehen ({z['link']}), allein und vollständig")
    if text_gemeinsam(store, z):  # beide Zeilen; Facebook ohne „Link in der Bio“
        geaendert = (_meta_setzen(store, z, AENDERBAR, kanaele=("instagram",), text=text)
                     + _meta_setzen(store, z, AENDERBAR, kanaele=("facebook",), text=ohne_bio(text)))
    else:
        geaendert = _meta_setzen(store, z, AENDERBAR, kanaele=(z["kanal"],), text=text)
    if not geaendert:
        raise ValueError("Text nur vor dem Senden änderbar (Karenz, geplant, von Hand)")
    for r in geaendert:
        _protokoll(store, r, "social_text", "Text geändert", wer=wer, ausloeser="person")
    return len(geaendert)


def freigeben(store, zeile_id: int, *, wer: str, grund: str, jetzt: datetime | None = None) -> int:
    """„Von Hand entscheiden“ → freigeben: neue Karenz von zehn Minuten, dann wie jeder regelkonforme Beitrag."""
    wer, grund = _person(wer), _grund(grund)
    jetzt = jetzt or datetime.now(timezone.utc)
    rw = regelwerk.aktuell(store)
    z = _pflicht(zeile_id, store)
    geaendert = _meta_setzen(store, z, ("von_hand",), status="karenz",
                             karenz_bis=_iso(jetzt + timedelta(minutes=rw.karenz_min)), geplant_fuer=None,
                             entschieden_von=wer, entscheidung=f"freigegeben: {grund}", wartet_grund=None)
    if not geaendert:
        raise ValueError("Nur Beiträge unter „von Hand entscheiden“ lassen sich freigeben")
    for r in geaendert:
        _protokoll(store, r, "social_freigegeben", grund, wer=wer, ausloeser="person")
    return len(geaendert)


def verwerfen(store, zeile_id: int, *, wer: str, grund: str) -> int:
    wer, grund = _person(wer), _grund(grund)
    z = _pflicht(zeile_id, store)
    geaendert = _meta_setzen(store, z, ("von_hand",), status="verworfen", entschieden_von=wer,
                             entscheidung=f"verworfen: {grund}")
    if not geaendert:
        raise ValueError("Nur Beiträge unter „von Hand entscheiden“ lassen sich verwerfen")
    for r in geaendert:
        _protokoll(store, r, "social_verworfen", grund, wer=wer, ausloeser="person")
    return len(geaendert)


def gepostet(store, zeile_id: int, *, wer: str) -> None:
    """WhatsApp: von Hand im Kanal gepostet – Person und Zeit stehen am Beitrag und im Protokoll."""
    wer = _person(wer)
    z = _pflicht(zeile_id, store)
    if z["kanal"] != "whatsapp":
        raise ValueError("Nur WhatsApp-Entwürfe werden als gepostet markiert")
    jetzt = now_iso()
    cur = store._write("UPDATE social_beitraege SET status = 'gepostet', gepostet_von = ?, gepostet_at = ?, "
                       "aktualisiert = ? WHERE id = ? AND status = 'entwurf'", (wer, jetzt, jetzt, zeile_id))
    if cur.rowcount != 1:
        raise ValueError("Schon als gepostet markiert")
    _protokoll(store, z, "whatsapp_gepostet", f"von Hand gepostet am {jetzt}", wer=wer, ausloeser="person")


ROLLE_TEXT = {"feed": "Einzelbild 1080 × 1350", "karussell": "Karussell", "story": "Story 1080 × 1920",
              "whatsapp": "Kanalbild 1080 × 1080", "facebook": "Querbild 1200 × 630"}


_GROESSE = re.compile(r"([1-9][0-9]{0,4})x([1-9][0-9]{0,4})")
_ROLLE = re.compile(r"[a-z]{1,20}")


def _bild_eintrag(b) -> dict | None:
    """Ein Bild des Pakets, wenn es brauchbar ist: dict mit Dateiname und Größe „BxH“ (beide > 0), Folie als Zahl."""
    if not isinstance(b, dict) or not isinstance(b.get("datei"), str) or not b["datei"]:
        return None
    groesse = b.get("groesse") or "1080x1350"
    if not isinstance(groesse, str) or not _GROESSE.fullmatch(groesse):
        return None
    nr = b.get("nr")
    if nr is not None and (isinstance(nr, bool) or not isinstance(nr, int)):
        return None
    rolle = b.get("rolle") if isinstance(b.get("rolle"), str) else ""
    rolle = rolle if _ROLLE.fullmatch(rolle) else "bild"  # geht in den Dateinamen (Datei-Route, Teilen)
    if rolle == "karussell" and nr is None:  # Folien ohne Nummer lassen sich nicht ordnen
        return None
    return {**b, "rolle": rolle, "groesse": groesse}


def paket(z: dict) -> dict:
    """Post-Paket einer Zeile (JSON aus V15); ältere Zeilen ohne Paket haben nur ihr eines Bild. Unbrauchbare Einträge
    in `bilder` fallen weg (die Seite /social und die Datei-Route dürfen daran nicht scheitern)."""
    import json

    try:
        p = json.loads(z.get("paket") or "null")
    except ValueError:
        p = None
    if not isinstance(p, dict) or not isinstance(p.get("bilder"), list):
        rolle = "whatsapp" if z.get("kanal") == "whatsapp" else "feed"
        p = {"form": "einzelbild", "hinweis": "", "bilder": [] if not z.get("bild_datei") else [
            {"rolle": rolle, "datei": z["bild_datei"], "groesse": "1080x1080" if rolle == "whatsapp" else "1080x1350",
             "automatisch": rolle == "feed"}]}
    p["bilder"] = [e for e in map(_bild_eintrag, p["bilder"]) if e is not None]
    for b in p["bilder"]:
        b["text"] = ROLLE_TEXT.get(b.get("rolle"), b.get("rolle", "")) + (f", Folie {b['nr']}" if b.get("nr") else "")
        # Dateiname beim Sichern und Teilen, z. B. tamil-de-80-karussell-2-1080x1350.jpg
        teil = b["rolle"] + (f"-{b['nr']}" if b.get("nr") else "")
        beitrag = z.get("wp_post_id") if isinstance(z.get("wp_post_id"), int) else "beitrag"
        b["name"] = f"tamil-de-{beitrag}-{teil}-{b['groesse']}.jpg"
    return p


def ansicht(store, *, historie: int = 100) -> dict:
    """Daten für /social: Warteschlange, von Hand entscheiden, WhatsApp-Entwürfe, Historie."""
    import json

    def liste(sql: str, params: tuple = ()) -> list[dict]:
        out = []
        for r in store.db.execute(sql, params):
            d = dict(r)
            d["pruefung"] = json.loads(d.get("regelpruefung") or "{}")
            d["gruende"] = regelwerk.gruende(d["pruefung"])
            if UEBERLAUF_GRUND in (d.get("fehler") or "") and d["status"] == "von_hand":
                d["gruende"].append(UEBERLAUF_GRUND)   # kein Regelverstoß, aber der Grund für „von Hand“
            d["hashtags_liste"] = json.loads(d.get("hashtags") or "[]")
            d["status_text"] = STATUS_TEXT.get(d["status"], d["status"])
            d["text_gemeinsam"] = d["kanal"] == "whatsapp" or text_gemeinsam(store, d)
            out.append(d)
        return out

    marks = ",".join("?" * len(OFFEN))
    whatsapp_aus = schalter.gestoppt(store, "whatsapp")
    return {
        "warteschlange": liste(f"SELECT * FROM social_beitraege WHERE kanal != 'whatsapp' AND status IN ({marks}) "
                               "ORDER BY COALESCE(geplant_fuer, karenz_bis), id", OFFEN),
        "von_hand": liste("SELECT * FROM social_beitraege WHERE kanal != 'whatsapp' AND status = 'von_hand' "
                          "ORDER BY id DESC"),
        "whatsapp": [] if whatsapp_aus else liste(
            "SELECT * FROM social_beitraege WHERE kanal = 'whatsapp' AND status = 'entwurf' ORDER BY id DESC LIMIT 50"),
        "whatsapp_aus": whatsapp_aus,
        "historie": liste("SELECT * FROM social_beitraege WHERE status NOT IN ('entwurf', 'von_hand') AND "
                          f"status NOT IN ({marks}) ORDER BY aktualisiert DESC, id DESC LIMIT ?", (*OFFEN, historie)),
        "erledigt": ERLEDIGT,
        # Post-Pakete: je Beitrag eine Vorschau je Kanal (Instagram, Facebook, WhatsApp) mit Bild und Text
        "pakete": _pakete(liste("SELECT * FROM social_beitraege WHERE kanal IN ('instagram', 'facebook', 'whatsapp') "
                                "AND status != 'verworfen' AND wp_post_id IN (SELECT wp_post_id FROM social_beitraege "
                                "GROUP BY wp_post_id ORDER BY MAX(id) DESC LIMIT 20) ORDER BY id DESC")),
    }


def _pakete(zeilen: list[dict]) -> list[dict]:
    beitraege: dict[int, dict] = {}
    for z in zeilen:
        b = beitraege.setdefault(z["wp_post_id"], {"wp_post_id": z["wp_post_id"], "titel": z["titel"],
                                                   "link": z["link"], "erkannt_at": z["erkannt_at"]})
        z["paket_daten"] = d = paket(z)
        # das Bild, das mit der Zeile hinausgeht (bzw. bei WhatsApp das Kanalbild) groß, die übrigen klein
        z["hauptbild"] = next((e for e in d["bilder"] if e["datei"] == z.get("bild_datei")), None)
        z["weitere_bilder"] = [e for e in d["bilder"] if e is not z["hauptbild"]]
        b[z["kanal"]] = z
    return list(beitraege.values())
