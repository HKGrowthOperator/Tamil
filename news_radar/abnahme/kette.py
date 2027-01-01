"""Abnahme „Ein Beitrag, alle Kanäle“ (docs/automatik-kette.md), Szenarien 130–139: die ganze Kette ohne
Modell-Schlüssel, wie sie heute über Claude Code läuft.

  Scan → Story → Agent-Export → Agent-Import (Claims, Belege, Prüfblock) → Symbolbild (Weg „symbolbild“)
  → Freigabe im Cockpit (Testclient, Rolle redaktion) → publisher an Fake-WordPress (Plugin tamil-radar)
  → social erkennen (liest denselben Beitrag über den Fake-Abruf) → Pakete je Kanal → Karenz → FakeMeta

Jeder Schritt zählt, was er im Protokoll hinterlassen hat (Log-Ereignisse und `editorial_actions`). Mit
`einstellungen["_kette_stopp"]` steht vor dem Senden der Stopp-Schalter dieses Kanals; danach wird er wieder gelöst.
Kein Netz, kein Modellaufruf; die Social-Uhr steht fest (Montag 9 Uhr Berlin), damit die Ruhezeit nie greift.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta

from .. import lizenz as lizenz_mod
from .. import schalter
from ..social import ablauf, regelwerk
from ..social.fake import FakeMeta
from ..workflow import repo
from . import social as S

WER = "abnahme-redaktion"
SITZUNG = "claude-code-sitzung"


def _protokoll(store, aktion: str, **wo) -> list[dict]:
    return [z for z in repo.aktionen_liste(store, aktion=aktion, limit=None)
            if all(z.get(k) == v for k, v in wo.items())]


def _scan(ctx, stats: Counter) -> dict:
    storys = repo.stories(ctx.store)
    story = storys[0] if storys else {}
    stats["scan_story"] = len(storys)
    stats["scan_belege"] = int(bool(story) and len(repo.dokumente(ctx.store, story["id"])) >= 1)
    return story


def _agent(ctx, sz, now, stats: Counter) -> dict:
    from . import _agent_v2

    stats.update(_agent_v2(ctx, sz, now))
    mappe = json.loads((ctx.settings.data_dir / "m.json").read_text(encoding="utf-8"))
    stats["export_symbolbild_erlaubt"] = sum(int(p["bild"]["symbolbild"]["erlaubt"]) for p in mappe["storys"])
    stats["protokoll_import"] = sum(1 for ev in ctx.store.iter_log(event="agent")
                                    if ev.get("aktion") == "geschrieben" and ev.get("von") == "cloud-sitzung")
    d = ctx.store.list_drafts("neu")[0]
    stats["import_belege"] = int(bool(d.get("belege")) or bool(repo.claims(ctx.store, d["story_id"])))
    stats["import_bildkarte"] = int(d.get("bild_origin") == "karte")
    return d


def _symbolbild(ctx, d: dict, stats: Counter) -> dict:
    from ..bildvorschlag import annehmen
    from ..publisher import lizenz_meta
    from . import _symbolbild_b64
    from .szenarien import SYMBOL

    abrufe: list[str] = []

    def abruf(url, frist=None, bild=False):  # der Weg „symbolbild“ ruft nichts ab
        abrufe.append(url)
        raise AssertionError("kein Abruf beim Weg symbolbild")

    eintrag = {**SYMBOL, "story_id": d["story_id"], "bild_base64": _symbolbild_b64(SYMBOL["bild_base64"])}
    out = annehmen(ctx.store, ctx.settings, {"bilder": [eintrag]}, von=SITZUNG, abruf=abruf)
    stats["symbolbild_gesetzt"] = sum(e["ergebnis"] == "gesetzt" for e in out["ergebnisse"])
    d = ctx.store.get_draft(d["id"])
    asset = repo.asset_fuer_datei(ctx.store, d.get("bild_datei") or "") or {}
    stats["symbolbild_lizenz"] = int(asset.get("herkunft") == "ki" and not lizenz_mod.fehlend(asset)
                                     and "social" in lizenz_mod.umfang_menge(asset.get("umfang")))
    stats["symbolbild_meta"] = int(lizenz_meta(asset).get("bild_symbolbild") == 1)
    stats["symbolbild_abrufe"] = len(abrufe)
    stats["protokoll_symbolbild"] = len([a for a in repo.aktionen(ctx.store, d["id"])
                                         if a["aktion"] == "bild" and a["wer"] == SITZUNG])
    return d


def _freigabe(ctx, d: dict, stats: Counter) -> None:
    """Freigabe über das Cockpit selbst (Formular „Freigeben“ mit Stand und CSRF), nicht an der Oberfläche vorbei."""
    from ..web import create_app

    repo.nutzer_anlegen(ctx.store, WER, "abnahme-passwort-1", "redaktion")
    client = create_app(ctx.settings, testing=True).test_client()
    client.get("/login")
    with client.session_transaction() as sitzung:
        token = sitzung["csrf"]
    client.post("/login", data={"user": WER, "password": "abnahme-passwort-1", "_csrf": token})
    seite = client.get(f"/entwurf/{d['id']}").get_data(as_text=True)
    stats["cockpit_nachweis_ki"] = int("Symbolbild: KI-generiert" in seite)
    antwort = client.post(f"/entwurf/{d['id']}/status",
                          data={"aktion": "freigeben", "stand": str(d["stand"]), "_csrf": token})
    stats["freigegeben"] = int(antwort.status_code == 302 and ctx.store.get_draft(d["id"])["status"] == "freigegeben")
    stats["protokoll_freigabe"] = len([a for a in repo.aktionen(ctx.store, d["id"])
                                       if a["aktion"] == "freigeben" and a["wer"] == WER])


def _website(ctx, d: dict, stats: Counter):
    from .. import publisher
    from ..wordpress import TamilRadarClient
    from . import FakePluginSession

    session = FakePluginSession()
    publisher.publish_approved(ctx.settings, ctx.store,
                               wp=TamilRadarClient("https://www.tamil.de", "u", "p", session=session))
    post = session.posts[0] if session.posts else {}
    stats["wp_posts"] = len(session.posts)
    stats["wp_bild_mit_nachweis"] = int(bool((post.get("bild") or {}).get("daten"))
                                        and post["bild"]["credit"] == "Symbolbild: KI-generiert · Tamil.de")
    stats["wp_meta_symbolbild"] = int((post.get("meta") or {}).get("bild_symbolbild") == 1)
    stats["protokoll_website"] = len([a for a in _protokoll(ctx.store, "veroeffentlicht", kanal="website")
                                      if a["draft_id"] == d["id"] and a["wer"] == "dienst"])
    return session


def _social_erkennen(ctx, session, stats: Counter) -> dict[str, dict]:
    regelwerk.freigabe_eintragen(ctx.store, wer="abnahme", freigegeben_von="KBS (Abnahme, nachgestellt)",
                                 datum="2026-11-14", beleg="Abnahme-Szenario")
    ablauf.erkennen(ctx.store, ctx.settings, lambda p: [], S.START - timedelta(hours=1))  # Startmarke
    erkannt = ablauf.erkennen(ctx.store, ctx.settings, lambda p: session.rest_posts(S.START - timedelta(minutes=30)),
                              S.START)
    stats["social_neu"] = erkannt["neu"]
    zeilen = {k: S._zeilen(ctx, kanal=k)[0] for k in ("instagram", "facebook", "whatsapp") if S._zeilen(ctx, kanal=k)}
    if len(zeilen) < 3:
        return zeilen
    ig, fb, wa = zeilen["instagram"], zeilen["facebook"], zeilen["whatsapp"]
    hinweis = regelwerk.aktuell(ctx.store).ki_hinweis  # „Symbolbild: KI-generiert“ (R8)
    fb_bilder = {b["rolle"]: b for b in S._paket(fb)["bilder"]}
    stats["paket_instagram_1080x1350"] = int(S._groesse(ctx, ig["bild_datei"]) == "1080x1350")
    stats["paket_facebook_1080x1350"] = int(S._groesse(ctx, fb["bild_datei"]) == "1080x1350")  # Fassung 1: Feed
    stats["paket_facebook_quer_1200x630"] = int(S._groesse(ctx, fb_bilder["facebook"]["datei"]) == "1200x630")
    stats["paket_whatsapp_1080x1080"] = int(S._groesse(ctx, wa["bild_datei"]) == "1080x1080")
    stats["foto_statt_karte"] = sum(z["bild_art"] == "foto" for z in (ig, fb, wa))
    stats["r8_kennzeichnung"] = sum(bool(z["ki_hinweis"]) and hinweis in z["text"]
                                    and "KI-Bild" in json.loads(z["regelpruefung"])["R8"]["grund"]
                                    for z in (ig, fb, wa))
    stats["link_im_text"] = sum(ablauf._link_im_text(z["link"], z["text"]) for z in (ig, fb, wa))
    stats["karenz"] = sum(z["status"] == "karenz" for z in (ig, fb))
    stats["whatsapp_entwurf"] = int(wa["status"] == "entwurf")
    stats["protokoll_erkannt"] = len(_protokoll(ctx.store, "social_erkannt"))
    return zeilen


def _social_senden(ctx, sz, stats: Counter) -> None:
    stopp = sz.einstellungen.get("_kette_stopp", "")
    meta = FakeMeta()
    vorher = ablauf.senden(ctx.store, ctx.settings, meta, S.START + timedelta(minutes=9), bild_url=S._url)
    stats["vor_karenz_meta_aufrufe"] = len(meta.aufrufe) + vorher["gesendet"]
    if stopp:
        schalter.setzen(ctx.store, stopp, True, wer="abnahme", grund=f"Abnahme: Kanal {stopp} angehalten")
    ablauf.senden(ctx.store, ctx.settings, meta, S.NACH_KARENZ, bild_url=S._url)
    ig, fb, wa = (S._zeilen(ctx, kanal=k)[0] for k in ("instagram", "facebook", "whatsapp"))
    if stopp:
        stats["im_stopp_meta_aufrufe"] = len(meta.aufrufe)
        stats["im_stopp_veroeffentlicht"] = sum(z["status"] == "veroeffentlicht" for z in (ig, fb))
        stats["protokoll_stopp_grund"] = sum(f"Abnahme: Kanal {stopp} angehalten" in (z["notiz"] or "")
                                             for z in _protokoll(ctx.store, "social_angehalten", kanal=stopp))
        stats["facebook_wartet_auf_instagram"] = int("wartet auf Instagram" in (fb["wartet_grund"] or ""))
        schalter.setzen(ctx.store, stopp, False, wer="abnahme")
        ablauf.senden(ctx.store, ctx.settings, meta, S.NACH_KARENZ + timedelta(minutes=3), bild_url=S._url)
        ig, fb, wa = (S._zeilen(ctx, kanal=k)[0] for k in ("instagram", "facebook", "whatsapp"))
    namen = [a[0] for a in meta.aufrufe]
    stats["veroeffentlicht"] = sum(z["status"] == "veroeffentlicht" for z in (ig, fb))
    stats["permalinks"] = int(ig["meta_link"].startswith("https://www.instagram.com/p/")
                              and fb["meta_link"].startswith("https://www.facebook.com/"))
    stats["instagram_zuerst"] = int("ig_veroeffentlichen" in namen and "fb_foto" in namen
                                    and namen.index("ig_veroeffentlichen") < namen.index("fb_foto"))
    texte = {d.get("caption") for n, d in meta.aufrufe if n in ("ig_container", "fb_foto")}
    stats["an_meta_mit_kennzeichnung"] = sum("Symbolbild: KI-generiert" in (t or "") for t in texte)
    stats["whatsapp_bleibt_paket"] = int(wa["status"] == "entwurf" and not wa["meta_id"]
                                         and not any("whatsapp" in n for n in namen))
    stats["protokoll_senden"] = len(_protokoll(ctx.store, "social_senden"))
    stats["protokoll_veroeffentlicht"] = len(_protokoll(ctx.store, "social_veroeffentlicht"))


def ausfuehren(ctx, sz, now: datetime) -> dict:
    stats: Counter = Counter()
    _scan(ctx, stats)
    d = _agent(ctx, sz, now, stats)
    d = _symbolbild(ctx, d, stats)
    _freigabe(ctx, d, stats)
    session = _website(ctx, d, stats)
    if len(_social_erkennen(ctx, session, stats)) == 3:
        _social_senden(ctx, sz, stats)
    return dict(stats)
