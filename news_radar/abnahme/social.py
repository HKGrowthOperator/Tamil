"""Abnahme F4 (Festlegung Social, Tests T1–T3) ohne Konten: Fake-Website (lesende REST-Antworten) und FakeMeta als
nachgestellte Schnittstelle bzw. der Trocken-Transport. Feste Uhr (Montag 9 Uhr Berlin), damit die Ruhezeit nie
zufällig greift. Jeder Fall liefert Zählungen, die das Szenario erwartet; kein Modellaufruf, kein Netz.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone

from .. import schalter
from ..social import ablauf, aktionen, regelwerk
from ..social.fake import FakeMeta
from ..social.transport import TrockenTransport
from ..workflow import repo

START = datetime(2026, 11, 16, 8, 0, tzinfo=timezone.utc)
NACH_KARENZ = START + timedelta(minutes=11)


def _post(pid: int, titel: str, *, rubrik: str = "community", stunden: float = 0.5, uid: str | None = None,
          event: str = "", tags: tuple[str, ...] = ()) -> dict:
    datum = (START - timedelta(hours=stunden)).replace(tzinfo=None).isoformat(timespec="seconds")
    return {"id": pid, "date_gmt": datum, "link": f"https://www.tamil.de/abnahme-{pid}/",
            "title": {"rendered": titel}, "excerpt": {"rendered": "<p>Vorspann aus der Abnahme.</p>"},
            "meta": {"radar_uid": uid if uid is not None else f"radar-abnahme-{pid}", "event_datum": event,
                     "event_ort": "Festhalle Bern" if event else ""},
            "_embedded": {"wp:term": [[{"taxonomy": "category", "slug": rubrik}],
                                      [{"taxonomy": "post_tag", "name": t} for t in tags]]}}


def _start(ctx, posts: list[dict], *, freigabe: bool = True) -> Counter:
    """Freigabe des Regelwerks durch KBS (nachgestellt; ohne sie bleibt alles trocken), erster Lauf setzt die
    Startmarke (eine Stunde vor START), der zweite erkennt die Beiträge."""
    if freigabe:
        regelwerk.freigabe_eintragen(ctx.store, wer="abnahme", freigegeben_von="KBS (Abnahme, nachgestellt)",
                                     datum="2026-11-14", beleg="Abnahme-Szenario")
    ablauf.erkennen(ctx.store, ctx.settings, lambda p: [], START - timedelta(hours=1))
    return ablauf.erkennen(ctx.store, ctx.settings, lambda p: list(posts), START)


def _zeilen(ctx, **wo) -> list[dict]:
    sql = "SELECT * FROM social_beitraege" + (" WHERE " + " AND ".join(f"{k} = ?" for k in wo) if wo else "")
    return [dict(r) for r in ctx.store.db.execute(sql + " ORDER BY id", tuple(wo.values()))]


def _url(zeile: dict) -> str:
    return f"https://www.tamil.de/wp-content/uploads/{zeile['bild_datei']}"


def t1_artikel(ctx) -> dict:
    _start(ctx, [_post(701, "Tamilische Schule in Hamm feiert zehn Jahre")])
    meta = FakeMeta()
    vorher = ablauf.senden(ctx.store, ctx.settings, meta, START + timedelta(minutes=9), bild_url=_url)
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    ig, fb = _zeilen(ctx, kanal="instagram")[0], _zeilen(ctx, kanal="facebook")[0]
    namen = [a[0] for a in meta.aufrufe]
    return {"vor_karenz_gesendet": vorher["gesendet"],
            "veroeffentlicht": sum(z["status"] == "veroeffentlicht" for z in (ig, fb)),
            "links": sum(bool(z["meta_link"]) for z in (ig, fb)), "kennungen": sum(bool(z["meta_id"]) for z in (ig, fb)),
            "instagram_zuerst": int(namen.index("ig_veroeffentlichen") < namen.index("fb_foto")),
            "regel_fassung": int(ig["regel_fassung"] == fb["regel_fassung"] == "1")}


def t2_termine(ctx) -> dict:
    zukunft = (START + timedelta(days=12)).date().isoformat() + " 18:00"
    vergangen = (START - timedelta(days=2)).date().isoformat()
    _start(ctx, [_post(711, "Maaveerar-Gedenken in Bern", rubrik="events", event=zukunft),
                 _post(712, "Deepavali-Feier in Zürich", rubrik="events", event=vergangen)])
    meta = FakeMeta()
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    zukunft_z = [z for z in _zeilen(ctx, wp_post_id=711) if z["kanal"] != "whatsapp"]
    alt_z = [z for z in _zeilen(ctx, wp_post_id=712) if z["kanal"] != "whatsapp"]
    return {"termin_veroeffentlicht": sum(z["status"] == "veroeffentlicht" for z in zukunft_z),
            "vergangen_uebersprungen": sum(z["status"] == "von_hand" and "R3" in (z["fehler"] or "") for z in alt_z),
            "aufrufe_vergangen": sum(1 for _n, d in meta.aufrufe if "Deepavali" in str(d))}


def t3_heikel(ctx) -> dict:
    _start(ctx, [_post(721, "Urteil im Prozess gegen Schleuser", rubrik="news", tags=("Justiz",))])
    meta = FakeMeta()
    for minuten in (11, 30, 60):
        ablauf.senden(ctx.store, ctx.settings, meta, START + timedelta(minutes=minuten), bild_url=_url)
    zeilen = [z for z in _zeilen(ctx) if z["kanal"] != "whatsapp"]
    return {"von_hand": sum(z["status"] == "von_hand" for z in zeilen),
            "grund_r2": sum("R2" in (z["fehler"] or "") for z in zeilen), "meta_aufrufe": len(meta.aufrufe),
            "in_ansicht": len(aktionen.ansicht(ctx.store)["von_hand"])}


def stopp_instagram(ctx) -> dict:
    schalter.setzen(ctx.store, "instagram", True, wer="abnahme", grund="Abnahme: Kanal Instagram angehalten")
    _start(ctx, [_post(731, "Tamil-Sportfest in Wuppertal", rubrik="sport")])
    meta = FakeMeta()
    for minuten in (11, 14, 17):
        ablauf.senden(ctx.store, ctx.settings, meta, START + timedelta(minutes=minuten), bild_url=_url)
    zeilen = repo.aktionen_liste(ctx.store, aktion="social_angehalten", kanal="instagram")
    return {"meta_aufrufe": len(meta.aufrufe),
            "gesendet": sum(z["status"] in ("veroeffentlicht", "trocken") for z in _zeilen(ctx)),
            "protokoll_grund": sum("Abnahme: Kanal Instagram angehalten" in (z["notiz"] or "") for z in zeilen)}


def whatsapp(ctx) -> dict:
    _start(ctx, [_post(741, "Kochabend im Tempel Hamm", rubrik="kueche")])
    wa = _zeilen(ctx, kanal="whatsapp")[0]
    aktionen.gepostet(ctx.store, wa["id"], wer="abnahme-redaktion")
    z = repo.aktionen_liste(ctx.store, aktion="whatsapp_gepostet")
    return {"gepostet": int(_zeilen(ctx, kanal="whatsapp")[0]["status"] == "gepostet"),
            "protokoll_person": sum(r["wer"] == "abnahme-redaktion" and r["kanal"] == "whatsapp" for r in z),
            "protokoll_zeit": sum(bool(r["ts"]) for r in z)}


def altbestand(ctx) -> dict:
    alt = [_post(751, "Alter Beitrag aus 2024", stunden=3), _post(752, "Übernommener Beitrag", uid="alt-4711")]
    stats = _start(ctx, alt)
    meta = FakeMeta()
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    return {"altbestand": stats["altbestand"], "zeilen": len(_zeilen(ctx)), "meta_aufrufe": len(meta.aufrufe)}


def abbruch(ctx) -> dict:
    _start(ctx, [_post(761, "Tamilische Bibliothek in Zürich eröffnet")])
    meta = FakeMeta(abbruch_bei=("ig_veroeffentlichen",), kommt_an=True)
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    unklar = _zeilen(ctx, kanal="instagram")[0]["status"] == "unklar"
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ + timedelta(minutes=3), bild_url=_url)
    ig = _zeilen(ctx, kanal="instagram")[0]
    return {"erst_unklar": int(unklar), "abgleich_gefunden": int(ig["status"] == "veroeffentlicht"),
            "veroeffentlichen_aufrufe": [a[0] for a in meta.aufrufe].count("ig_veroeffentlichen"),
            "instagram_beitraege": len(meta.ig_beitraege)}


def trocken(ctx) -> dict:
    _start(ctx, [_post(771, "Bharatanatyam-Abend in Köln", rubrik="kultur")])
    ablauf.senden(ctx.store, ctx.settings, TrockenTransport(), NACH_KARENZ)  # wirft bei jedem Aufruf nach außen
    zeilen = [z for z in _zeilen(ctx) if z["kanal"] != "whatsapp"]
    return {"trocken": sum(z["status"] == "trocken" for z in zeilen),
            "nutzlast": sum(bool(json.loads(z["nutzlast"] or "{}").get("schritte")) for z in zeilen),
            "ohne_kennung": sum(not z["meta_id"] for z in zeilen)}


def ohne_freigabe(ctx) -> dict:
    """Live-Transport vorhanden, Regelwerk aber nicht von KBS freigegeben: nichts geht an Meta, die Beiträge warten
    mit Grund und gehen nach der eingetragenen Freigabe live hinaus."""
    _start(ctx, [_post(781, "Tamil-Kulturtag in Hamburg", rubrik="kultur")], freigabe=False)
    meta = FakeMeta()
    stats = ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    zeilen = [z for z in _zeilen(ctx) if z["kanal"] != "whatsapp"]
    wartend = sum(z["status"] == "geplant" and "nicht freigegeben" in (z["wartet_grund"] or "") for z in zeilen)
    aufrufe_vorher = len(meta.aufrufe)
    regelwerk.freigabe_eintragen(ctx.store, wer="abnahme", freigegeben_von="KBS (Abnahme, nachgestellt)",
                                 datum="2026-11-14", beleg="Abnahme-Szenario")
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ + timedelta(minutes=3), bild_url=_url)
    zeilen = [z for z in _zeilen(ctx) if z["kanal"] != "whatsapp"]
    return {"meta_aufrufe_ohne_freigabe": aufrufe_vorher, "ohne_freigabe": stats["ohne_freigabe"],
            "wartend": wartend, "nach_freigabe_live": sum(z["status"] == "veroeffentlicht" for z in zeilen)}


# ---- Post-Paket (Übergabe Abschnitt 1 und 2), Szenarien 100–104 -------------------------------------

_LANG_HTML = "".join(
    f"<h2>{t}</h2><p>{s1} {s2}</p><p>{'Weiterer Text aus dem Beitrag für die Länge. ' * 20}</p>"
    for t, s1, s2 in (
        ("Das Fest", "Am Sonntag feiert die Gemeinde in Hamm das Lichterfest.", "Der Tempel öffnet um 9 Uhr."),
        ("Das Programm", "Am Nachmittag tanzen Kinder der Tanzschule.", "Danach gibt es Essen für alle."),
        ("Anreise", "Der Tempel liegt am Stadtrand von Hamm.", "Busse fahren ab dem Hauptbahnhof."),
    ))


def _groesse(ctx, datei: str) -> str:
    from PIL import Image

    with Image.open(ctx.settings.data_dir / "social" / datei) as im:
        return f"{im.width}x{im.height}"


def _paket(zeile: dict) -> dict:
    return json.loads(zeile["paket"] or "{}")


def paket_kurz(ctx) -> dict:
    """Kurzer Beitrag im Trockenmodus: Einzelbild (automatisch) und Story (von Hand), Text, nichts an Meta."""
    _start(ctx, [_post(1001, "Tamilische Schule in Hamm feiert zehn Jahre")])
    ablauf.senden(ctx.store, ctx.settings, TrockenTransport(), NACH_KARENZ)  # wirft bei jedem Aufruf nach außen
    ig = _zeilen(ctx, kanal="instagram")[0]
    p = _paket(ig)
    return {"form_einzelbild": int(p.get("form") == "einzelbild"),
            "feed_automatisch": sum(b["rolle"] == "feed" and b["automatisch"] for b in p["bilder"]),
            "story_von_hand": sum(b["rolle"] == "story" and not b["automatisch"] for b in p["bilder"]),
            "groessen_stimmen": sum(_groesse(ctx, b["datei"]) == b["groesse"] for b in p["bilder"]),
            "text": int("https://www.tamil.de/abnahme-1001/" in ig["text"]),
            "trocken": sum(z["status"] == "trocken" for z in _zeilen(ctx) if z["kanal"] != "whatsapp")}


def paket_lang(ctx) -> dict:
    """Langer Beitrag: Karussell-Folien im Paket, nur von Hand; automatisch (trocken) geht nur das Einzelbild."""
    post = {**_post(1011, "Lichterfest im Tempel Hamm: das ganze Programm", rubrik="kultur"),
            "content": {"rendered": _LANG_HTML}}
    _start(ctx, [post])
    ablauf.senden(ctx.store, ctx.settings, TrockenTransport(), NACH_KARENZ)
    ig = _zeilen(ctx, kanal="instagram")[0]
    p = _paket(ig)
    folien = [b for b in p["bilder"] if b["rolle"] == "karussell"]
    nutzlast = json.loads(ig["nutzlast"] or "{}")
    return {"form_karussell": int(p.get("form") == "karussell"), "folien": len(folien),
            "folien_von_hand": sum(not b["automatisch"] for b in folien),
            "folien_1080x1350": sum(_groesse(ctx, b["datei"]) == "1080x1350" for b in folien),
            "nutzlast_einzelbild": int(nutzlast.get("bild_datei") == ig["bild_datei"]
                                       and "CAROUSEL" not in json.dumps(nutzlast)),
            "trocken": int(ig["status"] == "trocken")}


def whatsapp_paket(ctx) -> dict:
    _start(ctx, [_post(1021, "Kochabend im Tempel Hamm", rubrik="kueche")])
    wa = _zeilen(ctx, kanal="whatsapp")[0]
    p = _paket(wa)
    erkannt = repo.aktionen_liste(ctx.store, aktion="social_erkannt", kanal="whatsapp")
    return {"entwurf": int(wa["status"] == "entwurf"),
            "kanalbild_1080": int(_groesse(ctx, wa["bild_datei"]) == "1080x1080"
                                  and p["bilder"][0]["datei"] == wa["bild_datei"]),
            "text_mit_link": int("https://www.tamil.de/abnahme-1021/" in wa["text"]),
            "protokoll": len(erkannt)}


def cockpit_paket(ctx) -> dict:
    """Das Paket erscheint im Cockpit unter /social mit „Kopieren“ und „Bild sichern“; die Bilder lassen sich laden."""
    from ..web import create_app

    _start(ctx, [_post(1031, "Tamil-Kulturtag in Hamburg", rubrik="kultur")])
    repo.nutzer_anlegen(ctx.store, "abnahme-leser", "abnahme-passwort-1", "leser")
    app = create_app(ctx.settings, testing=True)
    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as sitzung:
        token = sitzung["csrf"]
    client.post("/login", data={"user": "abnahme-leser", "password": "abnahme-passwort-1", "_csrf": token})
    seite = client.get("/social").get_data(as_text=True)
    ig, wa = _zeilen(ctx, kanal="instagram")[0], _zeilen(ctx, kanal="whatsapp")[0]
    bilder = [(z, b) for z in (ig, wa) for b in _paket(z)["bilder"]]
    geladen = 0
    for z, b in bilder:
        antwort = client.get(f"/social/{z['id']}/datei/{b['datei']}?download=1")
        geladen += int(antwort.status_code == 200 and antwort.mimetype == "image/jpeg")
    return {"abschnitt": int("Post-Pakete" in seite),
            "kopieren": sum(f'data-kopieren="#paket-{z["id"]}"' in seite for z in (ig, wa)),
            "bild_sichern": int(seite.count("Bild sichern") >= len(bilder)),
            "bilder_geladen": int(geladen == len(bilder))}


def live_ohne_schluessel(ctx) -> dict:
    """RADAR_SOCIAL_LIVE ohne alle Meta-Angaben bleibt trocken: Paket entsteht, nichts geht an Meta."""
    from ..social import konfig

    konf = konfig.laden({"RADAR_SOCIAL": "an", "RADAR_SOCIAL_LIVE": "an", "META_IG_USER_ID": "1"})
    transport = ablauf.transport_fuer(konf)
    _start(ctx, [_post(1041, "Bharatanatyam-Abend in Köln", rubrik="kultur")])
    ablauf.senden(ctx.store, ctx.settings, transport, NACH_KARENZ)
    zeilen = [z for z in _zeilen(ctx) if z["kanal"] != "whatsapp"]
    return {"modus_trocken": int(konf.modus == "trocken" and isinstance(transport, TrockenTransport)),
            "trocken": sum(z["status"] == "trocken" for z in zeilen),
            "ohne_kennung": sum(not z["meta_id"] for z in zeilen),
            "paket": int(bool(_paket(_zeilen(ctx, kanal="instagram")[0]).get("bilder")))}


# ---- Kanalgerechte Pakete (Wunsch von Luis, 14.12.2026), Szenarien 110–115 ----

def _seite(ctx, pfad: str = "/social") -> tuple:
    from ..web import create_app

    repo.nutzer_anlegen(ctx.store, "abnahme-leser", "abnahme-passwort-1", "leser")
    client = create_app(ctx.settings, testing=True).test_client()
    client.get("/login")
    with client.session_transaction() as sitzung:
        token = sitzung["csrf"]
    client.post("/login", data={"user": "abnahme-leser", "password": "abnahme-passwort-1", "_csrf": token})
    return client, client.get(pfad).get_data(as_text=True)


def kanaele_drei(ctx) -> dict:
    """Ein Beitrag → drei kanalgerechte Pakete: Instagram 1080 × 1350 mit „Link in der Bio“, Facebook mit Querbild
    1200 × 630 im Paket, WhatsApp 1080 × 1080 mit *Titel*, kurz und ohne Hashtags. Nichts an Meta (trocken)."""
    _start(ctx, [_post(1101, "Tamilische Schule in Hamm feiert zehn Jahre")])
    ablauf.senden(ctx.store, ctx.settings, TrockenTransport(), NACH_KARENZ)
    ig, fb, wa = (_zeilen(ctx, kanal=k)[0] for k in ("instagram", "facebook", "whatsapp"))
    fb_bilder = {b["rolle"]: b for b in _paket(fb)["bilder"]}
    return {"pakete": sum(bool(_paket(z).get("bilder")) for z in (ig, fb, wa)),
            "instagram_1080x1350": int(_groesse(ctx, ig["bild_datei"]) == "1080x1350"),
            "instagram_bio": int("Link in der Bio" in ig["text"] and ablauf._link_im_text(ig["link"], ig["text"])),
            "facebook_querbild": int(_groesse(ctx, fb_bilder["facebook"]["datei"]) == "1200x630"),
            "whatsapp_1080x1080": int(_groesse(ctx, wa["bild_datei"]) == "1080x1080"),
            "whatsapp_text": int(wa["text"].startswith("*") and "#" not in wa["text"] and len(wa["text"]) <= 700
                                 and ig["link"] in wa["text"]),
            "trocken": sum(z["status"] == "trocken" for z in (ig, fb))}


def standard_fassung_1(ctx) -> dict:
    """Ohne Änderung des Regelwerks bleibt Fassung 1: Facebook bekommt dasselbe Einzelbild und denselben Text wie
    Instagram – ohne „Link in der Bio“, mit „Mehr auf tamil.de: <Link>“ wie bisher; die Freigabe gilt weiter."""
    _start(ctx, [_post(1111, "Kochabend im Tempel Hamm", rubrik="kueche")])
    meta = FakeMeta()
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    ig, fb = _zeilen(ctx, kanal="instagram")[0], _zeilen(ctx, kanal="facebook")[0]
    rw = regelwerk.aktuell(ctx.store)
    fb_aufruf = next(d for n, d in meta.aufrufe if n == "fb_foto")
    ig_aufruf = next(d for n, d in meta.aufrufe if n == "ig_container")
    return {"fassung_1": int(rw.fassung == "1" and regelwerk.freigegeben(rw)),
            "schluessel_standard": int((rw.facebook_bild, rw.facebook_text) == ("feed", "gleich")),
            "gleiches_bild": int(fb["bild_datei"] == ig["bild_datei"] and fb_aufruf["url"] == ig_aufruf["image_url"]),
            "gleicher_text": int(fb["text"] == ablauf.ohne_bio(ig["text"]) == fb_aufruf["caption"]
                                 and "Link in der Bio" in ig["text"] and "Bio" not in fb["text"]
                                 and f"Mehr auf tamil.de: {fb['link']}" in fb["text"]),
            "veroeffentlicht": sum(z["status"] == "veroeffentlicht" for z in (ig, fb))}


def facebook_quer(ctx) -> dict:
    """facebook_bild = „quer“ (neue Fassung, eingetragene Freigabe nachgestellt): das Querbild steht in der Nutzlast
    und geht an Meta; Instagram behält das Einzelbild."""
    regelwerk.speichern(ctx.store, {"facebook_bild": "quer"}, wer="abnahme")
    _start(ctx, [_post(1121, "Tamil-Kulturtag in Hamburg", rubrik="kultur")])
    meta = FakeMeta()
    ablauf.senden(ctx.store, ctx.settings, meta, NACH_KARENZ, bild_url=_url)
    ig, fb = _zeilen(ctx, kanal="instagram")[0], _zeilen(ctx, kanal="facebook")[0]
    nutzlast = json.loads(fb["nutzlast"] or "{}")
    fb_aufruf = next(d for n, d in meta.aufrufe if n == "fb_foto")
    return {"fassung_2": int(fb["regel_fassung"] == "2"),
            "nutzlast_querbild": int(nutzlast.get("bild_datei") == fb["bild_datei"]
                                     and _groesse(ctx, fb["bild_datei"]) == "1200x630"),
            "an_meta_querbild": int(fb_aufruf["url"].endswith(fb["bild_datei"])),
            "instagram_einzelbild": int(_groesse(ctx, ig["bild_datei"]) == "1080x1350"),
            "veroeffentlicht": sum(z["status"] == "veroeffentlicht" for z in (ig, fb))}


def facebook_text_eigen(ctx) -> dict:
    """facebook_text = „eigen“: Facebook bekommt den Link in der Zeile nach dem Titel und höchstens drei Hashtags."""
    regelwerk.speichern(ctx.store, {"facebook_text": "eigen"}, wer="abnahme")
    _start(ctx, [_post(1131, "Bharatanatyam-Abend in Köln", rubrik="kultur")])
    ig, fb = _zeilen(ctx, kanal="instagram")[0], _zeilen(ctx, kanal="facebook")[0]
    zeilen_ = fb["text"].split("\n")
    return {"eigener_text": int(fb["text"] != ig["text"]),
            "link_unter_titel": int(zeilen_[0] == fb["titel"] and zeilen_[1] == fb["link"]),
            "hoechstens_3_hashtags": int(len(json.loads(fb["hashtags"])) <= 3 and "Link in der Bio" not in fb["text"]),
            "instagram_bio": int("Link in der Bio" in ig["text"])}


def whatsapp_weg(ctx) -> dict:
    """WhatsApp über den austauschbaren Weg: heute nur das Paket, nichts nach außen – auch mit allen Meta-Angaben."""
    from ..social import konfig
    from ..social.transport import PaketTransport

    konf = konfig.laden({"RADAR_SOCIAL": "an", "RADAR_SOCIAL_LIVE": "an", "META_ZUGANG": "x",
                         "META_IG_USER_ID": "1", "META_PAGE_ID": "2"})
    weg = ablauf.whatsapp_transport_fuer(konf)
    _start(ctx, [_post(1141, "Pongal-Fest in Stuttgart", rubrik="community")])
    wa = _zeilen(ctx, kanal="whatsapp")[0]
    notiz = repo.aktionen_liste(ctx.store, aktion="social_erkannt", kanal="whatsapp")[0]["notiz"]
    return {"paket_weg": int(isinstance(weg, PaketTransport) and not weg.nach_aussen),
            "entwurf": int(wa["status"] == "entwurf"), "protokoll_von_hand": int("Posten von Hand" in notiz)}


def cockpit_kanaele(ctx) -> dict:
    """/social zeigt je Beitrag drei Vorschauen (Instagram, Facebook, WhatsApp) mit Bild, Text, „Kopieren“ und
    „Bild sichern“; die Bilder lassen sich laden."""
    _start(ctx, [_post(1151, "Tamilische Bibliothek in Essen eröffnet", rubrik="kultur")])
    client, seite = _seite(ctx)
    zeilen_ = [_zeilen(ctx, kanal=k)[0] for k in ("instagram", "facebook", "whatsapp")]
    geladen = sum(client.get(f"/social/{z['id']}/datei/{z['bild_datei']}?download=1").status_code == 200
                  for z in zeilen_)
    return {"vorschauen": sum(f'class="kanal kanal-{z["kanal"]}"' in seite for z in zeilen_),
            "kopieren": sum(f'data-kopieren="#paket-{z["id"]}"' in seite for z in zeilen_),
            "bild_sichern": sum(f'/social/{z["id"]}/datei/{z["bild_datei"]}?download=1' in seite for z in zeilen_),
            "bilder_geladen": geladen}


FAELLE = {"ohne_freigabe": ohne_freigabe, "t1": t1_artikel, "t2": t2_termine, "t3": t3_heikel, "stopp_instagram": stopp_instagram,
          "whatsapp": whatsapp, "altbestand": altbestand, "abbruch": abbruch, "trocken": trocken,
          "paket_kurz": paket_kurz, "paket_lang": paket_lang, "whatsapp_paket": whatsapp_paket,
          "cockpit_paket": cockpit_paket, "live_ohne_schluessel": live_ohne_schluessel,
          "kanaele_drei": kanaele_drei, "standard_fassung_1": standard_fassung_1, "facebook_quer": facebook_quer,
          "facebook_text_eigen": facebook_text_eigen, "whatsapp_weg": whatsapp_weg,
          "cockpit_kanaele": cockpit_kanaele}


def ausfuehren(ctx, sz, now) -> dict:
    return FAELLE[sz.einstellungen["_social"]](ctx)
