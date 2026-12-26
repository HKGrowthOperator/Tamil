"""Ablauf F4: erkennen → Regelprüfung → vorbereiten → Karenz → senden (zuerst Instagram, dann Facebook) → Historie.

  python -m news_radar social lauf       (Dienst alle 3 Minuten, nur mit RADAR_SOCIAL=an)

Grundsätze (Vertrag §8, `.claude/rules/vertrag.md`):
- Der Altbestand löst nie etwas aus: der erste Lauf setzt nur die Startmarke; Beiträge davor und aus der Übernahme
  (`radar_uid` alt-…) werden übergangen.
- Höchstens einmal je Beitrag und Kanal (UNIQUE in der Datenbank); spätere Korrekturen am Artikel ändern nichts.
- Unmittelbar vor jedem Aufruf nach außen prüft der Ablauf den Stopp-Schalter des Kanals (und „alles“); jeder Schritt
  steht im Protokoll (`editorial_actions`) mit Kanal und Fassung des Regelwerks.
- Den Zustand „wird gesendet“ setzt ein bedingtes UPDATE (nur aus dem erwarteten Zustand); Stoppen im Cockpit setzt
  ebenso bedingt – wer zuerst schreibt, gewinnt, nie beide.
- Nach einem Abbruch beim Veröffentlichen wird nicht wiederholt: der nächste Lauf gleicht mit den letzten Beiträgen
  des Kontos ab; bleibt es unklar, entscheidet ein Mensch.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Callable

from PIL import Image

from .. import schalter
from ..store import now_iso
from ..workflow import repo
from . import ERLEDIGT, KANAELE, META_KANAELE, OFFEN, SYSTEM, bild, quelle, regelwerk
from .konfig import Konfig
from .transport import (GraphTransport, MetaFehler, PaketTransport, TrockenTransport, UnklarFehler, WarteFehler,
                        WhatsAppTransport, ZugangFehler)

TEXT_MAX = 2200          # Instagram
HASHTAGS_MAX = 30
CONTAINER_WARTEN = timedelta(minutes=5)
STARTMARKE = "startmarke"


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).isoformat(timespec="seconds")


def _zeit(wert: str | None) -> datetime | None:
    if not wert:
        return None
    dt = datetime.fromisoformat(wert)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def transport_fuer(konf: Konfig):
    """Live nur mit RADAR_SOCIAL_LIVE und allen Schlüsseln. Die Freigabe des Regelwerks prüft `senden`: ohne sie
    warten die Zeilen, statt trocken zu enden (sonst gingen sie nach der Freigabe nie mehr live)."""
    return GraphTransport(konf) if konf.live else TrockenTransport()


def whatsapp_transport_fuer(konf: Konfig) -> WhatsAppTransport:
    """Immer `PaketTransport`: für WhatsApp-Kanäle gibt es keinen offiziellen Weg zum Veröffentlichen (Fassung 1:
    gepostet wird von Hand). Ein künftiger Weg kommt hier hinein – mit neuer Fassung des Regelwerks."""
    return PaketTransport()


def _whatsapp_bereitstellen(store, transport: WhatsAppTransport, zeile: dict) -> str:
    """Den Entwurf über den WhatsApp-Weg bereitstellen. Ein Weg nach außen wird nach Fassung 1 nie benutzt (Posten
    im Kanal nur von Hand); er wäre zudem erst nach Stopp-Schalter und Protokoll aufzurufen."""
    if getattr(transport, "nach_aussen", True):
        store.event("social_whatsapp_weg_abgelehnt", weg=getattr(transport, "name", "?"))
        return "Weg nach außen nicht zugelassen (Regelwerk: WhatsApp nur von Hand) – Entwurf bleibt im Cockpit"
    return transport.bereitstellen(zeile).get("hinweis", "")


def _protokoll(store, zeile: dict, aktion: str, notiz: str = "", *, wer: str = SYSTEM, ausloeser: str = "dienst",
               regel_fassung: str | None = None):
    """Zeile im Protokoll; `regel_fassung` ist die angewandte Fassung (Standard: die, nach der geprüft wurde)."""
    repo.aktion(store, wer=wer, aktion=aktion, gegenstand_typ="social", gegenstand_id=zeile["id"],
                kanal=zeile["kanal"], regel_fassung=regel_fassung or zeile["regel_fassung"],
                wp_post_id=zeile["wp_post_id"],
                notiz=notiz, ausloeser=ausloeser)


def _setzen(store, zeile_id: int, **felder) -> None:
    felder["aktualisiert"] = now_iso()
    spalten = ", ".join(f"{k} = ?" for k in felder)
    store._write(f"UPDATE social_beitraege SET {spalten} WHERE id = ?", (*felder.values(), zeile_id))


def _zeile(store, zeile_id: int) -> dict:
    return dict(store.db.execute("SELECT * FROM social_beitraege WHERE id = ?", (zeile_id,)).fetchone())


# ---- Startmarke ---------------------------------------------------------------------------------

def startmarke(store) -> datetime | None:
    row = store.db.execute("SELECT wert FROM social_stand WHERE schluessel = ?", (STARTMARKE,)).fetchone()
    return _zeit(row["wert"]) if row else None


def _startmarke_setzen(store, jetzt: datetime) -> None:
    store._write("INSERT OR IGNORE INTO social_stand (schluessel, wert, gesetzt) VALUES (?,?,?)",
                 (STARTMARKE, _iso(jetzt), now_iso()))
    repo.aktion(store, wer=SYSTEM, aktion="social_startmarke", gegenstand_typ="social", gegenstand_id=STARTMARKE,
                notiz=f"Altbestand bis {_iso(jetzt)} löst nichts aus", ausloeser="dienst")


# ---- Vorbereiten --------------------------------------------------------------------------------

def _termin_text(b: quelle.Beitrag) -> str:
    tag = regelwerk._event_tag(b.event_datum)
    if tag is None:
        return ""
    wann = tag.strftime("%d.%m.%Y, %H:%M Uhr") if isinstance(tag, datetime) else tag.strftime("%d.%m.%Y")
    return "Termin: " + " · ".join(t for t in (wann, b.event_ort) if t)


FB_HASHTAGS_MAX = 3      # Facebook: höchstens drei Hashtags
WA_TEXT_MAX = 700        # WhatsApp-Kanal: kurz
BIO_HINWEIS = "Den ganzen Beitrag lest ihr auf tamil.de – Link in der Bio."


def _kuerzen(text: str, rest: int) -> str:
    """Auf `rest` Zeichen kürzen, am Wortende mit „…“; reicht der Platz nicht einmal dafür, bleibt nichts."""
    if len(text) <= rest:
        return text
    if rest < 2:
        return ""
    return text[:rest - 1].rsplit(" ", 1)[0].rstrip(" ,;:–-") + "…"


def _wa_vorspann(vorspann: str, rest: int) -> str:
    """1–2 Sätze des Vorspanns (wörtlich), passend in `rest` Zeichen; sonst der erste Satz gekürzt."""
    saetze = bild.saetze(" ".join((vorspann or "").split()))
    for n in (2, 1):
        teil = " ".join(saetze[:n])
        if teil and len(teil) <= rest:
            return teil
    return _kuerzen(saetze[0] if saetze else "", rest)


def ohne_bio(text: str) -> str:
    """Facebook im Modus „gleich“: der Instagram-Text ohne „Link in der Bio“; der Verweis steht wie in Fassung 1
    („Mehr auf tamil.de: <Link>“)."""
    return (text or "").replace(f"{BIO_HINWEIS}\n", "Mehr auf tamil.de: ").replace(BIO_HINWEIS, "").rstrip()


def text_bauen(b: quelle.Beitrag, rw: regelwerk.Regelwerk, rubrik: str, ki: bool, *, kanal: str = "instagram",
               hashtags: bool = True, whatsapp_url: str = "") -> tuple[str, list[str]]:
    """Text je Kanal; gibt (Text, Hashtags) zurück. Der Link auf tamil.de steht immer als ganzes Wort im Text: der
    Abgleich nach einem Abbruch (`_abgleichen`) findet den Beitrag darüber unter den letzten des Kontos.

    instagram  Titel, Termin, Vorspann, „Link in der Bio“ (Instagram macht Links nicht anklickbar), Link, KI-Hinweis,
               Hashtags der Rubrik; höchstens 2200 Zeichen (gekürzt wird der Vorspann, bei überlangem Titel
               auch der Titel – nie Link, Termin oder KI-Hinweis)
    facebook   Titel, in der Zeile darunter der anklickbare Link, Termin, Vorspann, KI-Hinweis, höchstens 3 Hashtags
    whatsapp   *Titel* (fett), Termin, 1–2 Sätze Vorspann, Link, KI-Hinweis, kein Hashtag; höchstens 700 Zeichen
    """
    termin = _termin_text(b) if b.quelle_typ == "termin" else ""
    hinweis = rw.ki_hinweis if ki else ""
    if kanal == "whatsapp":
        titel = " ".join(b.titel.replace("*", "").split())
        schluss = "\n".join(t for t in (b.link, hinweis, f"WhatsApp-Kanal: {whatsapp_url}" if whatsapp_url else "")
                            if t)
        # Link und Hinweis bleiben immer: ein überlanger Titel wird gekürzt (der Vorspann fällt dann zuerst weg)
        titel = _kuerzen(titel, WA_TEXT_MAX - len(schluss) - (len(termin) + 1 if termin else 0) - 2 - 4)
        kopf = "\n".join(t for t in (f"*{titel}*" if titel else "", termin) if t)
        vorspann = _wa_vorspann(b.vorspann, WA_TEXT_MAX - len(kopf) - len(schluss) - 4)
        return "\n\n".join(t for t in (kopf, vorspann, schluss) if t)[:WA_TEXT_MAX], []
    grenze = FB_HASHTAGS_MAX if kanal == "facebook" else HASHTAGS_MAX
    tags = list(rw.hashtags.get(rubrik) or [])[:grenze] if hashtags else []
    schluss = " ".join(tags)
    if kanal == "facebook":
        rest_kopf, verweis = [b.link, termin], hinweis
    else:
        rest_kopf, verweis = [termin], "\n".join(t for t in (BIO_HINWEIS, b.link, hinweis) if t)
    # Link, Termin und Hinweis bleiben immer: ein überlanger Titel wird gekürzt (der Vorspann fällt zuerst weg)
    titel = _kuerzen(b.titel, TEXT_MAX - len(verweis) - len(schluss) - 6
                     - sum(len(t) + 1 for t in rest_kopf if t))
    kopf = "\n".join(t for t in (titel, *rest_kopf) if t)
    vorspann = _kuerzen(b.vorspann, TEXT_MAX - len(kopf) - len(verweis) - len(schluss) - 6)
    return "\n\n".join(t for t in (kopf, vorspann, verweis, schluss) if t)[:TEXT_MAX], tags


def _fokus(wert) -> tuple[float, float]:
    """Bildausschnitt aus dem Lizenz-Datensatz („x,y“ in Prozent); Vorgabe der Vorlage 50 % / 45 %."""
    try:
        x, y = (float(t) for t in str(wert or "").replace("%", "").split(","))
        return max(0.0, min(1.0, x / 100)), max(0.0, min(1.0, y / 100))
    except ValueError:
        return 0.5, 0.45


def _rubrik_label(settings, rubrik: str) -> str:
    return next((c.label for c in settings.categories if c.slug == rubrik), rubrik.title() or "Tamil.de")


def _karte(store, settings, b: quelle.Beitrag, rw: regelwerk.Regelwerk, rubrik: str) -> bild.Karte:
    """Daten der Karte; das Foto nur mit Umfang „social“ (R4), sonst bleibt es leer und es entsteht die Bildkarte."""
    k = bild.Karte(titel=b.titel, rubrik=_rubrik_label(settings, rubrik))
    erlaubt, _grund = regelwerk.bild_social(b)
    if erlaubt:
        try:
            k.foto = b.bild_pfad.read_bytes()
        except OSError as exc:
            store.event("social_bild_fehler", wp_post_id=b.wp_post_id, fehler=str(exc)[:200])
            return k
        k.nachweis = (b.asset or {}).get("attribution") or ""
        k.ki_hinweis = rw.ki_hinweis if b.bild_ki else ""
        k.fokus = _fokus((b.asset or {}).get("fokus"))
    return k


def _rendern(store, b: quelle.Beitrag, k: bild.Karte, fn):
    """Bild(er) rendern; ist das Foto kaputt oder riesig (Dekompressionsbombe), lieber die Bildkarte als nichts
    (Ereignis im Log)."""
    if k.foto is not None:
        try:
            return fn(k)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            store.event("social_bild_fehler", wp_post_id=b.wp_post_id, fehler=f"{type(exc).__name__}: {exc}"[:200])
            k.foto, k.nachweis, k.ki_hinweis = None, "", ""
    return fn(k)


UEBERLAUF_GRUND = "Bild: Überschrift passt in keine Schriftstufe – Bild prüfen, sonst Titel kürzen"

PAKET_HINWEIS = ("Karussell und Story gehen nach dem Regelwerk nie automatisch hinaus (Storys, Karussells: nur von "
                 "Hand). Automatisch geht nur das Einzelbild.")


def _eintrag(datei: str, rolle: str, groesse: tuple[int, int], automatisch: bool, nr: int | None = None) -> dict:
    e = {"rolle": rolle, "datei": datei, "groesse": f"{groesse[0]}x{groesse[1]}", "automatisch": automatisch}
    if nr is not None:
        e["nr"] = nr
    return e


FB_HINWEIS = {"feed": "Automatisch geht nach dem Regelwerk das Einzelbild wie auf Instagram (facebook_bild = „feed“); "
                      "das Querbild liegt zum Posten von Hand bereit.",
              "quer": "Automatisch geht nach dem Regelwerk das Querbild 1200 × 630 (facebook_bild = „quer“)."}


def _paket(store, settings, b: quelle.Beitrag, rw: regelwerk.Regelwerk, rubrik: str) -> dict:
    """Post-Paket des Beitrags (Übergabe Abschnitt 1 und 2): Bilder je Kanal nach `design/social/`.

    Instagram: das Einzelbild 1080 × 1350 geht nach Regelwerk automatisch (`bild_datei`); dazu – nur zum Posten von
    Hand – die Story 1080 × 1920 und bei langen Beiträgen die Folien des Karussells. Facebook: Einzelbild und Querbild
    1200 × 630; automatisch geht das, was `facebook_bild` sagt (Fassung 1: das Einzelbild). WhatsApp bekommt das
    Kanalbild 1080 × 1080. Foto nur mit Umfang „social“ (R4), sonst Bildkarte.

    `ueberlauf` zählt nur Formate, die im Paket gelten wie bisher (Feed, Karussell, Story, WhatsApp) und das Querbild
    nur, wenn es automatisch zu Facebook geht – sonst ändert ein Querbild nichts an „von Hand“. Bewusst so: passt die
    Überschrift im automatischen Querbild nicht, geht der ganze Beitrag „von Hand“, auch Instagram (wie bei jedem
    Überlauf; beide Meta-Zeilen entscheidet ein Mensch zusammen). Scheitert das Querbild im Modus „feed“, geht es
    ohne Querbild weiter (Ereignis im Log)."""
    ordner = settings.data_dir / "social"
    k = _karte(store, settings, b, rw, rubrik)
    feed = bild.ablegen(_rendern(store, b, k, bild.feed), ordner)
    foto = k.foto is not None
    form, folien = bild.form(b.inhalt_html)
    ig = [_eintrag(feed, "feed", bild.GROESSE, True)]
    if form == "karussell":
        k.folien = folien
        for nr, daten in enumerate(_rendern(store, b, k, bild.karussell), 1):
            ig.append(_eintrag(bild.ablegen(daten, ordner), "karussell", bild.GROESSE, False, nr))
    ig.append(_eintrag(bild.ablegen(_rendern(store, b, k, bild.story), ordner), "story", (1080, 1920), False))
    wa = bild.ablegen(_rendern(store, b, k, bild.whatsapp), ordner)
    fb_quer = rw.facebook_bild == "quer"
    try:
        quer = bild.ablegen(_rendern(store, b, k, bild.facebook), ordner)
    except Exception as exc:  # noqa: BLE001 – im Modus „feed“ nur ein Bild zum Posten von Hand: nichts blockieren
        if fb_quer:
            raise  # geht es automatisch, entsteht lieber keine Zeile als eine ohne Bild (Fehler im Log)
        store.event("social_bild_fehler", wp_post_id=b.wp_post_id,
                    fehler=f"Querbild: {type(exc).__name__}: {exc}"[:200])
        quer = None
    ueberlauf = sorted(f for f in k.ueberlauf if f != "facebook" or fb_quer)
    return {
        "feed": feed, "whatsapp": wa, "facebook": quer if fb_quer else feed, "art": "foto" if foto else "karte",
        "ueberlauf": ueberlauf, "asset_id": (b.asset or {}).get("id") if foto else None,
        "ki": bool(foto and k.ki_hinweis),
        "instagram": {"form": form, "bilder": ig, "hinweis": PAKET_HINWEIS, "ueberlauf": ueberlauf},
        "facebook_paket": {"form": "einzelbild", "bild_regel": rw.facebook_bild, "hinweis": FB_HINWEIS[rw.facebook_bild],
                           "bilder": [_eintrag(feed, "feed", bild.GROESSE, not fb_quer),
                                      *([_eintrag(quer, "facebook", bild.QUER, fb_quer)] if quer else [])],
                           "ueberlauf": sorted(k.ueberlauf & {"facebook"})},
        "whatsapp_paket": {"form": "einzelbild", "bilder": [_eintrag(wa, "whatsapp", (1080, 1080), False)],
                           "hinweis": "Posten von Hand: Text kopieren, Bild sichern, im Kanal posten."},
    }


def erkennen(store, settings, abruf: quelle.Abruf, jetzt: datetime, rw: regelwerk.Regelwerk | None = None,
             whatsapp_url: str = "", wa_transport: WhatsAppTransport | None = None) -> Counter:
    """Neue Beiträge der Website holen, prüfen und vorbereiten. Gibt Zählungen zurück."""
    stats: Counter = Counter()
    sperre = schalter.haelt_an(store, KANAELE)
    if sperre is not None:
        stats["angehalten"] += 1
        return stats
    marke = startmarke(store)
    if marke is None:
        _startmarke_setzen(store, jetzt)
        stats["startmarke_gesetzt"] += 1
        return stats
    rw = rw or regelwerk.aktuell(store)
    posts: list[dict] = []
    for seite in range(1, 6):
        teil = abruf(quelle.abfrage(marke, jetzt, seite))
        posts.extend(teil)
        if len(teil) < 50:
            break
    for post in posts:
        try:
            b = quelle.beitrag_aus_wp(post)
        except (KeyError, TypeError, ValueError):
            stats["unlesbar"] += 1
            continue
        if quelle.altbestand(b, marke):
            stats["altbestand"] += 1
            continue
        if store.db.execute("SELECT 1 FROM social_beitraege WHERE wp_post_id = ? LIMIT 1", (b.wp_post_id,)).fetchone():
            stats["bekannt"] += 1  # R7: Korrekturen lösen nichts erneut aus
            continue
        try:
            _anlegen(store, settings, quelle.anreichern(store, settings, b), rw, jetzt, whatsapp_url,
                     wa_transport or PaketTransport())
        except Exception as exc:  # noqa: BLE001 – ein kaputter Beitrag hält die übrigen nicht auf
            store.event("social_erkennen_fehler", wp_post_id=b.wp_post_id, fehler=f"{type(exc).__name__}: {exc}"[:300])
            stats["fehler"] += 1
            continue
        stats["neu"] += 1
    return stats


def _anlegen(store, settings, b: quelle.Beitrag, rw: regelwerk.Regelwerk, jetzt: datetime, whatsapp_url: str,
             wa_transport: WhatsAppTransport) -> None:
    pruefung = regelwerk.pruefen(b, rw, jetzt)
    rubrik = regelwerk.rubrik(b, rw)
    p = _paket(store, settings, b, rw, rubrik)
    # Regeln unverändert; passt die Überschrift nicht ins Bild, entscheidet zusätzlich ein Mensch („von Hand“)
    auto = regelwerk.automatisch(pruefung) and not p["ueberlauf"]
    gruende = "; ".join([*regelwerk.gruende(pruefung),
                         *([f"{UEBERLAUF_GRUND} ({', '.join(p['ueberlauf'])})"] if p["ueberlauf"] else [])])
    art, asset_id, ki = p["art"], p["asset_id"], p["ki"]
    text, tags = text_bauen(b, rw, rubrik, ki, kanal="instagram")
    # Facebook: nach Fassung 1 derselbe Text wie Instagram (ohne „Link in der Bio“, der Verweis wie in Fassung 1);
    # mit facebook_text = „eigen“ der Text für Facebook
    fb_text, fb_tags = ((ohne_bio(text), tags) if rw.facebook_text == "gleich"
                        else text_bauen(b, rw, rubrik, ki, kanal="facebook"))
    wa_text, _ = text_bauen(b, rw, rubrik, ki, kanal="whatsapp", whatsapp_url=whatsapp_url)
    karenz = _iso(jetzt + timedelta(minutes=rw.karenz_min))
    for kanal in KANAELE:
        if kanal == "whatsapp":
            status, t, h, datei, paket = "entwurf", wa_text, [], p["whatsapp"], p["whatsapp_paket"]
        else:
            status = "karenz" if auto else "von_hand"
            if kanal == "instagram":
                t, h, datei, paket = text, tags, p["feed"], p["instagram"]
            else:
                t, h, datei, paket = fb_text, fb_tags, p["facebook"], p["facebook_paket"]
        cur = store._write(
            "INSERT OR IGNORE INTO social_beitraege (wp_post_id, quelle_typ, kanal, status, regel_fassung, "
            "regelpruefung, titel, rubrik, quelle_datum, event_datum, text, hashtags, link, bild_datei, bild_art, "
            "asset_id, ki_hinweis, karenz_bis, fehler, erkannt_at, aktualisiert, paket) VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (b.wp_post_id, b.quelle_typ, kanal, status, rw.fassung, json.dumps(pruefung, ensure_ascii=False),
             b.titel, rubrik, _iso(b.datum) if b.datum else None, b.event_datum or None, t,
             json.dumps(h, ensure_ascii=False), b.link, datei, art, asset_id, 1 if ki else 0,
             karenz if status == "karenz" else None, gruende if status == "von_hand" else None, now_iso(), now_iso(),
             json.dumps(paket, ensure_ascii=False) if paket else None))
        if cur.rowcount != 1:
            continue
        zeile = _zeile(store, cur.lastrowid)
        weg = _whatsapp_bereitstellen(store, wa_transport, zeile) if kanal == "whatsapp" else ""
        notiz = {"karenz": f"Karenz bis {karenz}", "von_hand": f"von Hand: {gruende}",
                 "entwurf": "WhatsApp-Entwurf bereit" + (f" (Hinweis: {gruende})" if gruende else "")
                 + (f"; {weg}" if weg else "")}[status]
        _protokoll(store, zeile, "social_erkannt", notiz)


# ---- Senden -------------------------------------------------------------------------------------

def naechster_slot(store, kanal: str, rw: regelwerk.Regelwerk, jetzt: datetime,
                   modus: str = "live") -> tuple[datetime, str]:
    """Frühester zulässiger Zeitpunkt für `kanal` ab `jetzt` und der Grund, falls später (R5 Menge/Abstand, R6).
    Gezählt wird nur, was im selben Modus hinausging: Trockenläufe verbrauchen keine echten Beiträge des Tages."""
    gesendet = sorted(_zeit(r[0]) for r in store.db.execute(
        "SELECT sende_at FROM social_beitraege WHERE kanal = ? AND sende_at IS NOT NULL AND modus = ?",
        (kanal, modus)))
    t, grund = jetzt, ""
    for _ in range(20):
        if regelwerk.in_ruhezeit(t, rw):
            t, grund = regelwerk.ende_ruhezeit(t, rw), f"R6 Ruhezeit {rw.ruhe_von}–{rw.ruhe_bis} Uhr"
            continue
        vorher = [g for g in gesendet if g <= t]
        if vorher and t < vorher[-1] + timedelta(minutes=rw.abstand_min):
            t, grund = vorher[-1] + timedelta(minutes=rw.abstand_min), f"R5 {rw.abstand_min} Minuten Abstand"
            continue
        tag = t.astimezone(regelwerk.TZ).date()
        if sum(1 for g in gesendet if g.astimezone(regelwerk.TZ).date() == tag) >= rw.max_je_tag:
            morgen = t.astimezone(regelwerk.TZ) + timedelta(days=1)
            t = morgen.replace(hour=rw.ruhe_bis, minute=0, second=0, microsecond=0)
            grund = f"R5 höchstens {rw.max_je_tag} je Tag"
            continue
        break
    return t, (grund if t > jetzt else "")


def _warten(store, zeile: dict, grund: str, *, protokoll: str = "") -> None:
    """Wartegrund setzen; ins Protokoll nur, wenn er sich ändert (sonst alle drei Minuten dieselbe Zeile)."""
    if zeile.get("wartet_grund") == grund:
        return
    _setzen(store, zeile["id"], wartet_grund=grund)
    if protokoll:
        _protokoll(store, zeile, protokoll, grund)


def _nutzlast(zeile: dict, bild_url: str) -> dict:
    alt = (zeile["titel"] or "")[:1000]
    if zeile["kanal"] == "instagram":
        schritte = [
            {"methode": "POST", "pfad": "/{ig-user-id}/media",
             "daten": {"image_url": bild_url, "caption": zeile["text"], "alt_text": alt}},
            {"methode": "GET", "pfad": "/{container-id}?fields=status_code"},
            {"methode": "GET", "pfad": "/{ig-user-id}/content_publishing_limit"},
            {"methode": "POST", "pfad": "/{ig-user-id}/media_publish", "daten": {"creation_id": "{container-id}"}},
            {"methode": "GET", "pfad": "/{media-id}?fields=permalink"},
        ]
    else:
        schritte = [
            {"methode": "POST", "pfad": "/{page-id}/photos",
             "daten": {"url": bild_url, "caption": zeile["text"], "alt_text_custom": alt, "published": "true"}},
            {"methode": "GET", "pfad": "/{post-id}?fields=permalink_url"},
        ]
    return {"kanal": zeile["kanal"], "bild_datei": zeile["bild_datei"], "schritte": schritte}


def wp_bild_url(settings) -> Callable[[dict], str]:
    """Live: das Social-JPEG als Medium in WordPress hochladen und dessen öffentliche Adresse nutzen (Meta lädt das
    Bild von dort). Im Trockenmodus wird nichts hochgeladen."""
    from .. import images
    from ..wordpress import WordPress

    def hochladen(zeile: dict) -> str:
        wp = WordPress(settings.wp_url, settings.wp_user, settings.wp_app_password)
        bild_datei = settings.data_dir / "social" / zeile["bild_datei"]
        mid = wp.upload_media(images.load_image(bild_datei, credit="Grafik: Tamil.de"), alt=zeile["titel"] or "")
        return wp.media_quelle(mid)

    return hochladen


VERWAIST = timedelta(minutes=10)  # länger als ein Lauf des Dienstes (Timeout 300 s)


def _verwaiste(store, jetzt: datetime) -> Counter:
    """Zeilen, die ein abgebrochener Lauf (Kill, Deploy, Absturz) in „wird gesendet“ zurückgelassen hat: im Trockenlauf
    ging nichts hinaus (zurück auf geplant); live ist der Ausgang unklar (Abgleich, nie blind wiederholen)."""
    stats: Counter = Counter()
    grenze = _iso(jetzt - VERWAIST)
    for r in store.db.execute("SELECT * FROM social_beitraege WHERE status = 'wird_gesendet' AND "
                              "(sende_at IS NULL OR sende_at <= ?)", (grenze,)).fetchall():
        zeile = dict(r)
        if zeile["modus"] == "trocken":
            cur = store._write("UPDATE social_beitraege SET status = 'geplant', geplant_fuer = ?, sende_at = NULL, "
                               "aktualisiert = ? WHERE id = ? AND status = 'wird_gesendet'",
                               (_iso(jetzt), now_iso(), zeile["id"]))
            notiz = "Lauf abgebrochen (Trockenlauf): erneut eingeplant"
        else:
            cur = store._write("UPDATE social_beitraege SET status = 'unklar', fehler = ?, aktualisiert = ? WHERE id = ? "
                               "AND status = 'wird_gesendet'",
                               ("Ausgang unklar: der Lauf brach während des Sendens ab", now_iso(), zeile["id"]))
            notiz = "Lauf abgebrochen: Ausgang unklar, Abgleich folgt"
        if cur.rowcount == 1:
            _protokoll(store, zeile, "social_verwaist", notiz)
            stats["verwaist"] += 1
    return stats


SPERRE = "lauf"


def sperre_nehmen(store, jetzt: datetime) -> bool:
    """Ein Sendelauf zur Zeit (der Dienst startet nie doppelt, ein Lauf von Hand in der Konsole aber schon). Die
    Sperre läuft nach VERWAIST ab, damit ein getöteter Lauf nichts für immer blockiert; das bedingte UPDATE ist der
    wirksame Übergang (zwei Prozesse können nicht beide gewinnen)."""
    with store.lock:
        store.db.execute("INSERT OR IGNORE INTO social_stand (schluessel, wert, gesetzt) VALUES (?, NULL, ?)",
                         (SPERRE, now_iso()))
        cur = store.db.execute("UPDATE social_stand SET wert = ?, gesetzt = ? WHERE schluessel = ? AND "
                               "(wert IS NULL OR wert < ?)", (_iso(jetzt + VERWAIST), now_iso(), SPERRE, _iso(jetzt)))
        store.db.commit()
    return cur.rowcount == 1


def sperre_freigeben(store) -> None:
    store._write("UPDATE social_stand SET wert = NULL WHERE schluessel = ?", (SPERRE,))


def senden(store, settings, transport, jetzt: datetime, bild_url: Callable[[dict], str] | None = None) -> Counter:
    """Fällige Zeilen nach der Karenz hinausschicken: zuerst Instagram, danach Facebook. Trocken ohne Aufruf; live
    nur, wenn die aktuelle Fassung des Regelwerks von KBS freigegeben ist – sonst warten die Zeilen (kein Endstand)."""
    if not sperre_nehmen(store, jetzt):
        return Counter({"laeuft_schon": 1})
    try:
        return _senden(store, settings, transport, jetzt, bild_url)
    finally:
        sperre_freigeben(store)


def _ohne_freigabe_halten(store, rw, jetzt: datetime) -> Counter:
    """Live gewünscht, aktuelle Fassung aber nicht freigegeben: fällige Zeilen bleiben „geplant“ mit Grund und gehen
    nach der Freigabe sofort live hinaus. Kein Aufruf an Meta, auch kein Abgleich."""
    grund = f"Regelwerk Fassung {rw.fassung} nicht freigegeben (einmalige Freigabe durch KBS) – live wartet"
    stats: Counter = Counter({"ohne_freigabe": 1})
    for r in store.db.execute("SELECT * FROM social_beitraege WHERE kanal != 'whatsapp' AND status IN "
                              "('karenz', 'geplant', 'pausiert') ORDER BY id").fetchall():
        zeile = dict(r)
        faellig = _zeit(zeile["geplant_fuer"] if zeile["status"] != "karenz" else zeile["karenz_bis"])
        if (faellig is not None and faellig > jetzt) or zeile["wartet_grund"] == grund:
            continue
        cur = store._write("UPDATE social_beitraege SET status = 'geplant', geplant_fuer = ?, wartet_grund = ?, "
                           "aktualisiert = ? WHERE id = ? AND status = ?",
                           (_iso(faellig or jetzt), grund, now_iso(), zeile["id"], zeile["status"]))
        if cur.rowcount == 1:
            _protokoll(store, zeile, "social_angehalten", grund, regel_fassung=rw.fassung)
            stats["angehalten"] += 1
    return stats


def _senden(store, settings, transport, jetzt: datetime, bild_url) -> Counter:
    stats: Counter = Counter()
    rw = regelwerk.aktuell(store)
    stats.update(_verwaiste(store, jetzt))
    if transport.live and not regelwerk.freigegeben(rw):
        return stats + _ohne_freigabe_halten(store, rw, jetzt)
    if transport.live:
        stats.update(_abgleichen(store, transport, jetzt))
    if transport.live and bild_url is None:
        bild_url = wp_bild_url(settings)
    for kanal in META_KANAELE:
        zeilen = [dict(r) for r in store.db.execute(
            "SELECT * FROM social_beitraege WHERE kanal = ? AND status IN ('karenz', 'geplant', 'pausiert') "
            "ORDER BY COALESCE(geplant_fuer, karenz_bis), id", (kanal,))]
        for zeile in zeilen:
            stats.update(_eine(store, settings, transport, rw, zeile, jetzt, bild_url))
    return stats


def _r3_neu(store, rw, zeile: dict, jetzt: datetime) -> bool:
    """R3 gilt beim Senden noch einmal (Ruhezeit und Menge können Stunden verschieben). Was ein Mensch freigegeben
    hat, bleibt freigegeben. True, wenn die Zeile deshalb an einen Menschen geht."""
    if zeile["entschieden_von"]:
        return False
    r3 = regelwerk.pruefe_alter(_zeit(zeile["quelle_datum"]), zeile["quelle_typ"], zeile["event_datum"] or "", rw,
                                jetzt)
    if r3["ergebnis"] == "erfuellt":
        return False
    pruefung = json.loads(zeile["regelpruefung"] or "{}")
    pruefung["R3"] = r3
    grund = f"R3 {regelwerk.REGELN['R3']}: {r3['grund']} (beim Senden geprüft)"
    cur = store._write("UPDATE social_beitraege SET status = 'von_hand', fehler = ?, regelpruefung = ?, wartet_grund = "
                       "NULL, aktualisiert = ? WHERE id = ? AND status = ?",
                       (grund, json.dumps(pruefung, ensure_ascii=False), now_iso(), zeile["id"], zeile["status"]))
    if cur.rowcount == 1:
        _protokoll(store, zeile, "social_von_hand", grund, regel_fassung=rw.fassung)
    return True


def _eine(store, settings, transport, rw, zeile: dict, jetzt: datetime, bild_url) -> Counter:
    stats: Counter = Counter()
    kanal = zeile["kanal"]
    faellig = _zeit(zeile["geplant_fuer"] if zeile["status"] != "karenz" else zeile["karenz_bis"])
    nur_regel = zeile["status"] == "geplant" and (zeile["wartet_grund"] or "").startswith(("R5", "R6"))
    if faellig is not None and faellig > jetzt and not nur_regel:
        return stats  # Karenz oder Wartezeit nach einem Fehler von Meta
    # Wer nur wegen Menge oder Ruhezeit wartet, wird neu eingeplant (z. B. nach dem Wechsel von trocken auf live)
    if kanal == "facebook":
        ig = store.db.execute("SELECT status FROM social_beitraege WHERE wp_post_id = ? AND kanal = 'instagram'",
                              (zeile["wp_post_id"],)).fetchone()
        if ig is not None and ig["status"] in OFFEN:
            _warten(store, zeile, "wartet auf Instagram (zuerst Instagram, dann Facebook)", protokoll="social_wartet")
            return stats
    if _r3_neu(store, rw, zeile, jetzt):
        stats["von_hand"] += 1
        return stats
    slot, grund = naechster_slot(store, kanal, rw, jetzt, "live" if transport.live else "trocken")
    if slot > jetzt:
        if zeile["status"] != "geplant" or zeile["geplant_fuer"] != _iso(slot) or zeile["wartet_grund"] != grund:
            _setzen(store, zeile["id"], status="geplant", geplant_fuer=_iso(slot), wartet_grund=grund)
        stats["geplant"] += 1
        return stats
    # Kanal (und „alles“); live lädt der erste Kanal das Bild zur Website hoch – das hält der Schalter „website“ an
    for pruef in (kanal, "website") if transport.live and not zeile["bild_url"] else (kanal,):
        sperre = schalter.sperre(store, pruef)
        if sperre is not None:
            _warten(store, zeile, str(schalter.Gestoppt(pruef, sperre)), protokoll="social_angehalten")
            stats["angehalten"] += 1
            return stats
    modus = "live" if transport.live else "trocken"
    # bedingt auf den gelesenen Stand: ändert die Redaktion dazwischen Text oder Status, geht diese Fassung nicht
    cur = store._write("UPDATE social_beitraege SET status = 'wird_gesendet', sende_at = ?, versuche = versuche + 1, "
                       "modus = ?, wartet_grund = NULL, aktualisiert = ? WHERE id = ? AND status = ? AND "
                       "aktualisiert = ? AND geplant_fuer IS ?",
                       (_iso(jetzt), modus, now_iso(), zeile["id"], zeile["status"], zeile["aktualisiert"],
                        zeile["geplant_fuer"]))
    if cur.rowcount != 1:  # inzwischen gestoppt, geändert oder von einem anderen Lauf übernommen
        return stats
    zeile = _zeile(store, zeile["id"])
    _protokoll(store, zeile, "social_senden", f"{modus}: {kanal}; geprüft nach Fassung {zeile['regel_fassung']}",
               regel_fassung=rw.fassung)
    if not transport.live:
        nutzlast = _nutzlast(zeile, f"(Trockenmodus, nicht hochgeladen) {zeile['bild_datei']}")
        _setzen(store, zeile["id"], status="trocken", nutzlast=json.dumps(nutzlast, ensure_ascii=False),
                veroeffentlicht_at=_iso(jetzt), geplant_fuer=None)
        _protokoll(store, zeile, "social_trocken", "vorbereitet und gespeichert, nichts an Meta geschickt",
                   regel_fassung=rw.fassung)
        stats.update({"gesendet": 1, "trocken": 1})
        return stats
    phase = {"entscheidend": False}  # ab dem veröffentlichenden Aufruf ist jeder Abbruch „unklar“
    try:
        if not zeile["bild_url"]:
            _vor_aufruf(store, "website")
            url = bild_url(zeile)
            # dieselbe Datei nur einmal hochladen (Fassung 1: Instagram und Facebook teilen das Einzelbild)
            store._write("UPDATE social_beitraege SET bild_url = ? WHERE wp_post_id = ? AND bild_datei = ? AND "
                         "bild_url IS NULL", (url, zeile["wp_post_id"], zeile["bild_datei"]))
            zeile["bild_url"] = url
        _setzen(store, zeile["id"], nutzlast=json.dumps(_nutzlast(zeile, zeile["bild_url"]), ensure_ascii=False))
        ergebnis = (_instagram if kanal == "instagram" else _facebook)(store, transport, zeile, jetzt, phase)
    except schalter.Gestoppt as exc:
        _setzen(store, zeile["id"], status="geplant", geplant_fuer=_iso(jetzt), sende_at=None)
        _warten(store, {**zeile, "wartet_grund": None}, str(exc), protokoll="social_angehalten")
        stats["angehalten"] += 1
        return stats
    except UnklarFehler as exc:
        return stats + _unklar(store, zeile, str(exc))
    except ZugangFehler as exc:
        _setzen(store, zeile["id"], status="pausiert", fehler=f"Meta-Fehler {exc.code}: {exc.text}"[:300],
                sende_at=None, geplant_fuer=_iso(jetzt))
        _protokoll(store, zeile, "social_fehler", f"Kanal pausiert: Meta-Fehler {exc.code}")
        if not schalter.gestoppt(store, kanal):
            schalter.setzen(store, kanal, True, wer=SYSTEM, grund=f"Meta-Fehler {exc.code}: {exc.text}")
        stats["pausiert"] += 1
        return stats
    except WarteFehler as exc:
        if phase["entscheidend"]:
            return stats + _unklar(store, zeile, f"Meta-Fehler {exc.code} beim Veröffentlichen: {exc.text}")
        spaeter = jetzt + timedelta(minutes=15 if exc.code == 0 else 60)
        _setzen(store, zeile["id"], status="geplant", geplant_fuer=_iso(spaeter), sende_at=None,
                wartet_grund=f"Meta: {exc.text}"[:300], fehler=f"Meta-Fehler {exc.code}: {exc.text}"[:300])
        _protokoll(store, zeile, "social_warten", f"Meta-Fehler {exc.code}, erneut ab {_iso(spaeter)}")
        stats["warten"] += 1
        return stats
    except MetaFehler as exc:
        _setzen(store, zeile["id"], status="von_hand", sende_at=None, fehler=f"Meta-Fehler {exc.code}: {exc.text}"[:300])
        _protokoll(store, zeile, "social_fehler", f"an einen Menschen: Meta-Fehler {exc.code}")
        stats["von_hand"] += 1
        return stats
    except Exception as exc:  # noqa: BLE001 – nichts darf eine Zeile in „wird gesendet“ zurücklassen
        text = f"{type(exc).__name__}: {exc}"[:250]
        if phase["entscheidend"]:
            return stats + _unklar(store, zeile, text)
        if zeile["versuche"] >= 3:
            _setzen(store, zeile["id"], status="von_hand", sende_at=None, fehler=f"Fehler vor dem Senden: {text}")
            _protokoll(store, zeile, "social_fehler", f"nach {zeile['versuche']} Versuchen an einen Menschen: {text}")
            stats["von_hand"] += 1
        else:
            spaeter = jetzt + timedelta(minutes=15)
            _setzen(store, zeile["id"], status="geplant", geplant_fuer=_iso(spaeter), sende_at=None,
                    fehler=f"Fehler vor dem Senden: {text}", wartet_grund=f"Fehler, erneut ab {_iso(spaeter)}")
            _protokoll(store, zeile, "social_warten", f"Fehler vor dem Senden: {text}")
            stats["warten"] += 1
        return stats
    stats.update(ergebnis)
    return stats


def _unklar(store, zeile: dict, text: str) -> Counter:
    _setzen(store, zeile["id"], status="unklar", fehler=f"Ausgang unklar: {text}"[:300])
    _protokoll(store, zeile, "social_unklar", text)
    return Counter({"unklar": 1})


def _vor_aufruf(store, kanal: str) -> None:
    schalter.pruefen(store, kanal)  # wirft Gestoppt


def _veroeffentlicht(store, zeile: dict, jetzt: datetime, meta_id: str, link: str) -> Counter:
    """„veröffentlicht“ nur aus „wird gesendet“ oder „unklar“ (bedingtes UPDATE). Hat jemand die Zeile inzwischen
    anders gesetzt, bleibt ihr Status; Kennung und Link von Meta gehen trotzdem nicht verloren (Protokoll)."""
    cur = store._write(
        "UPDATE social_beitraege SET status = 'veroeffentlicht', meta_id = ?, meta_link = ?, veroeffentlicht_at = ?, "
        "geplant_fuer = NULL, fehler = NULL, aktualisiert = ? WHERE id = ? AND status IN ('wird_gesendet', 'unklar')",
        (meta_id, link, _iso(jetzt), now_iso(), zeile["id"]))
    if cur.rowcount != 1:
        store._write("UPDATE social_beitraege SET meta_id = ?, meta_link = ?, aktualisiert = ? WHERE id = ?",
                     (meta_id, link, now_iso(), zeile["id"]))
        _protokoll(store, zeile, "social_konflikt", f"bei Meta veröffentlicht (Kennung {meta_id}), Zeile stand aber "
                                                    "nicht mehr auf „wird gesendet“ – bitte prüfen")
        return Counter({"konflikt": 1})
    _protokoll(store, zeile, "social_veroeffentlicht", f"Kennung {meta_id}")
    return Counter({"gesendet": 1, "veroeffentlicht": 1})


def _permalink(store, kanal: str, holen: Callable[[], str]) -> str:
    """Link für die Historie – auch das ist ein Aufruf nach außen: im Stopp entfällt er, der Abgleich trägt ihn nach."""
    try:
        _vor_aufruf(store, kanal)
        return holen() or ""
    except Exception:  # noqa: BLE001 – veröffentlicht ist veröffentlicht; nur der Link fehlt (noch)
        return ""


def _instagram(store, t, zeile: dict, jetzt: datetime, phase: dict) -> Counter:
    nutzlast = json.loads(zeile["nutzlast"] or "{}")
    cid = zeile["container_id"]
    if not cid:
        _vor_aufruf(store, "instagram")
        cid = t.ig_container(zeile["bild_url"], zeile["text"], (zeile["titel"] or "")[:1000])
        _setzen(store, zeile["id"], container_id=cid, container_at=_iso(jetzt))
        zeile.update(container_id=cid, container_at=_iso(jetzt))
    _vor_aufruf(store, "instagram")
    status = t.ig_status(cid)
    alt = jetzt - (_zeit(zeile["container_at"]) or jetzt)
    if status in ("ERROR", "EXPIRED") or (status != "FINISHED" and alt > CONTAINER_WARTEN):
        if nutzlast.get("container_neu"):
            raise MetaFehler(0, f"Container {status or 'ohne Status'} auch nach neuem Versuch")
        nutzlast["container_neu"] = 1
        _setzen(store, zeile["id"], status="geplant", geplant_fuer=_iso(jetzt), sende_at=None, container_id=None,
                nutzlast=json.dumps(nutzlast, ensure_ascii=False), wartet_grund=f"Container {status}: einmal neu")
        return Counter({"warten": 1})
    if status != "FINISHED":
        _setzen(store, zeile["id"], status="geplant", geplant_fuer=_iso(jetzt + timedelta(minutes=1)), sende_at=None,
                wartet_grund=f"Instagram bereitet das Bild vor ({status or 'ohne Status'})")
        return Counter({"warten": 1})
    _vor_aufruf(store, "instagram")
    genutzt, grenze = t.ig_limit()
    if genutzt >= grenze:
        raise WarteFehler(9, f"Tagesgrenze von Meta erreicht ({genutzt}/{grenze})")
    _vor_aufruf(store, "instagram")
    phase["entscheidend"] = True
    mid = t.ig_veroeffentlichen(cid)
    return _veroeffentlicht(store, zeile, jetzt, mid, _permalink(store, "instagram", lambda: t.ig_permalink(mid)))


def _facebook(store, t, zeile: dict, jetzt: datetime, phase: dict) -> Counter:
    _vor_aufruf(store, "facebook")
    phase["entscheidend"] = True
    antwort = t.fb_foto(zeile["bild_url"], zeile["text"], (zeile["titel"] or "")[:1000])
    post_id = antwort.get("post_id") or antwort.get("id")
    return _veroeffentlicht(store, zeile, jetzt, post_id, _permalink(store, "facebook", lambda: t.fb_permalink(post_id)))


def _link_im_text(link: str, text) -> bool:
    """Der Link als ganzes Wort (zwischen Leerraum bzw. Anfang/Ende), nicht als Anfang eines längeren Links."""
    if not link:
        return False
    return re.search(rf"(?:^|\s){re.escape(link)}(?=\s|$)", str(text or "")) is not None


def _abgleichen(store, t, jetzt: datetime) -> Counter:
    """Unklare Zeilen mit den letzten Beiträgen des Kontos vergleichen (Treffer über den Link auf tamil.de im Text);
    fehlende Links veröffentlichter Beiträge nachtragen. Nur bei laufendem Kanal (Stopp-Schalter)."""
    stats: Counter = Counter()
    for kanal in META_KANAELE:
        if schalter.gestoppt(store, kanal):
            continue
        ohne_link = [dict(r) for r in store.db.execute(
            "SELECT * FROM social_beitraege WHERE kanal = ? AND status = 'veroeffentlicht' AND modus = 'live' AND "
            "meta_id IS NOT NULL AND COALESCE(meta_link, '') = '' ORDER BY id", (kanal,))]
        for zeile in ohne_link:
            holen = (lambda m=zeile["meta_id"]: t.ig_permalink(m)) if kanal == "instagram" else \
                (lambda m=zeile["meta_id"]: t.fb_permalink(m))
            link = _permalink(store, kanal, holen)
            if link:
                _setzen(store, zeile["id"], meta_link=link)
                stats["link_nachgetragen"] += 1
        zeilen = [dict(r) for r in store.db.execute(
            "SELECT * FROM social_beitraege WHERE kanal = ? AND status = 'unklar' ORDER BY id", (kanal,))]
        if not zeilen:
            continue
        try:
            _vor_aufruf(store, kanal)
            letzte = t.ig_letzte() if kanal == "instagram" else t.fb_letzte()
        except Exception as exc:  # noqa: BLE001 – nächster Lauf gleicht erneut ab
            store.event("social_abgleich_fehler", kanal=kanal, fehler=f"{type(exc).__name__}: {exc}"[:200])
            continue
        for zeile in zeilen:
            treffer = next((e for e in letzte if _link_im_text(zeile["link"], e.get("caption") or e.get("message"))),
                           None)
            if treffer:
                link = treffer.get("permalink") or treffer.get("permalink_url") or ""
                ergebnis = _veroeffentlicht(store, zeile, jetzt, str(treffer.get("id", "")), link)
                if ergebnis["veroeffentlicht"]:
                    _protokoll(store, zeile, "social_abgleich", f"gefunden: Kennung {treffer.get('id', '')}")
                    stats["abgleich_gefunden"] += 1
            else:
                cur = store._write(
                    "UPDATE social_beitraege SET status = 'von_hand', fehler = ?, aktualisiert = ? WHERE id = ? AND "
                    "status = 'unklar'",
                    ("Ausgang unklar: Beitrag nicht unter den letzten des Kontos – bitte prüfen", now_iso(), zeile["id"]))
                if cur.rowcount == 1:
                    _protokoll(store, zeile, "social_abgleich", "nicht gefunden: an einen Menschen")
                    stats["abgleich_offen"] += 1
    return stats


def lauf(store, settings, konf: Konfig, jetzt: datetime | None = None, *, abruf: quelle.Abruf | None = None,
         transport=None, bild_url=None) -> Counter:
    """Ein Lauf des Dienstes: erkennen, dann senden. Scheitert das Erkennen (Website nicht erreichbar), gehen fällige
    Zeilen trotzdem hinaus; der Fehler steht im Log."""
    jetzt = jetzt or datetime.now(timezone.utc)
    stats = Counter()
    if settings.wp_url or abruf is not None:
        try:
            stats.update(erkennen(store, settings, abruf or quelle.wp_abruf(settings), jetzt,
                                  whatsapp_url=konf.whatsapp_url, wa_transport=whatsapp_transport_fuer(konf)))
        except Exception as exc:  # noqa: BLE001 – Erkennen ist nur Lesen; das Senden hängt nicht davon ab
            store.event("social_erkennen_fehler", fehler=f"{type(exc).__name__}: {exc}"[:300])
            stats["erkennen_fehler"] += 1
    else:
        stats["ohne_website"] += 1
    stats.update(senden(store, settings, transport or transport_fuer(konf), jetzt,
                        bild_url=bild_url))
    return stats


__all__ = ["erkennen", "senden", "lauf", "transport_fuer", "whatsapp_transport_fuer", "startmarke", "naechster_slot", "text_bauen", "ERLEDIGT"]
