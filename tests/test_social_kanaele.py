"""Kanalgerechte Post-Pakete (Wunsch von Luis, 14.12.2026): je Kanal ein eigenes Bild und ein eigener Text.

Instagram: Feed 1080 × 1350, Text mit „Link in der Bio“. Facebook: Querbild 1200 × 630 und Text mit anklickbarem
Link – automatisch aber nur, wenn das Regelwerk es sagt (`facebook_bild`, `facebook_text`); der Standard ist das
Verhalten von Fassung 1 (dasselbe Bild, derselbe Text wie Instagram). WhatsApp: Kanalbild 1080 × 1080, kurzer Text
mit WhatsApp-Formatierung; hinaus geht er nur von Hand (`PaketTransport`). Kein Netz: Fake-WordPress, FakeMeta.
"""

import json
from datetime import timedelta

import pytest

from news_radar.social import regelwerk

from test_social import START, kbs_freigabe, zeilen  # noqa: F401 – Fixtures und Hilfen wie im Social-Test
from test_social import settings, store  # noqa: F401


# ---- Regelwerk: Schlüssel facebook_bild und facebook_text ------------------------------------------

def test_fassung_1_kennt_die_schluessel_nicht_standard_ist_ihr_verhalten(store):
    rw = regelwerk.aktuell(store)
    assert rw.fassung == "1" and (rw.facebook_bild, rw.facebook_text) == ("feed", "gleich")
    assert "facebook_bild" not in regelwerk.DATEI.read_text(encoding="utf-8")  # Fassung 1 bleibt, wie sie ist
    assert regelwerk.freigegeben(rw)  # die Freigabe von Fassung 1 gilt weiter


def test_schluessel_aendern_ergibt_neue_fassung_ohne_freigabe(store):
    neu = regelwerk.speichern(store, {"facebook_bild": "quer", "facebook_text": "eigen"}, wer="anna")
    assert neu.fassung == "2" and (neu.facebook_bild, neu.facebook_text) == ("quer", "eigen")
    assert not regelwerk.freigegeben(neu)
    gespeichert = json.loads(store.db.execute("SELECT inhalt FROM social_regelwerk WHERE fassung = 2").fetchone()[0])
    assert gespeichert["facebook_bild"] == "quer" and gespeichert["facebook_text"] == "eigen"
    with pytest.raises(ValueError):
        regelwerk.speichern(store, {"facebook_bild": "breit"}, wer="anna")
    with pytest.raises(ValueError):  # derselbe Wert ist keine Änderung
        regelwerk.speichern(store, {"facebook_bild": "quer"}, wer="anna")


def test_aeltere_gespeicherte_fassung_ohne_schluessel_liest_den_standard(store):
    inhalt = regelwerk.aktuell(store).inhalt()
    for k in ("facebook_bild", "facebook_text"):
        inhalt.pop(k)
    store._write("INSERT INTO social_regelwerk (fassung, inhalt, erstellt, von) VALUES (2, ?, '2026-12-01', 'anna')",
                 (json.dumps(inhalt),))
    rw = regelwerk.aktuell(store)
    assert rw.fassung == "2" and (rw.facebook_bild, rw.facebook_text) == ("feed", "gleich")


# ---- Text je Kanal ----------------------------------------------------------------------------------

from news_radar.social import ablauf  # noqa: E402
from news_radar.social.quelle import beitrag_aus_wp  # noqa: E402

from test_social import mit_startmarke, post  # noqa: E402


def _beitrag(**kw):
    return beitrag_aus_wp(post(120, **kw))


def _texte(rw, b, rubrik="community", ki=False):
    return {k: ablauf.text_bauen(b, rw, rubrik, ki, kanal=k) for k in ("instagram", "facebook", "whatsapp")}


def test_instagram_text_link_in_der_bio_der_link_bleibt_fuer_den_abgleich(store):
    rw = regelwerk.aktuell(store)
    text, tags = _texte(rw, _beitrag())["instagram"]
    assert text.startswith("Lichterfest im Tempel Hamm\n\nTausende feiern Deepavali in Hamm.")
    assert "Link in der Bio" in text and tags == rw.hashtags["community"] and text.endswith(" ".join(tags))
    assert ablauf._link_im_text("https://www.tamil.de/beitrag-120/", text)
    assert len(text) <= ablauf.TEXT_MAX


def test_facebook_text_link_unter_dem_titel_hoechstens_drei_hashtags(store):
    rw = regelwerk.speichern(store, {"hashtags": {"community": ["#A", "#B", "#C", "#D", "#E"]}}, wer="anna")
    text, tags = _texte(rw, _beitrag(), ki=True)["facebook"]
    zeilen_ = text.split("\n")
    assert zeilen_[0] == "Lichterfest im Tempel Hamm" and zeilen_[1] == "https://www.tamil.de/beitrag-120/"
    assert tags == ["#A", "#B", "#C"] and "#D" not in text and "Bio" not in text
    assert rw.ki_hinweis in text and ablauf._link_im_text("https://www.tamil.de/beitrag-120/", text)


def test_whatsapp_text_fett_kurz_ohne_hashtags_mit_link_und_ki_hinweis(store):
    rw = regelwerk.aktuell(store)
    lang = "Erster Satz über das Fest. Zweiter Satz mit mehr. Dritter Satz, der fehlt. " + "Wort " * 300
    text, tags = _texte(rw, _beitrag(titel="Lichterfest *im* Tempel", standfirst=lang), ki=True)["whatsapp"]
    assert text.startswith("*Lichterfest im Tempel*\n\nErster Satz über das Fest. Zweiter Satz mit mehr.\n\n")
    assert "Dritter" not in text and "#" not in text and tags == []
    assert "https://www.tamil.de/beitrag-120/" in text and rw.ki_hinweis in text and len(text) <= 700


def test_whatsapp_text_mit_termin_und_ueberlangem_satz_bleibt_unter_700(store):
    rw = regelwerk.aktuell(store)
    b = beitrag_aus_wp(post(121, event="2026-11-28 18:00", standfirst="Ein sehr langer Satz " * 80 + "."))
    b.quelle_typ = "termin"
    text, _ = ablauf.text_bauen(b, rw, "events", False, kanal="whatsapp")
    assert "Termin: 28.11.2026, 18:00 Uhr" in text and len(text) <= 700 and "…" in text
    assert text.rstrip().endswith("https://www.tamil.de/beitrag-121/")


def test_standard_facebook_text_gleich_instagram(store, settings):
    mit_startmarke(store, settings, [post(122)])
    ig, fb = zeilen(store, kanal="instagram")[0], zeilen(store, kanal="facebook")[0]
    assert fb["hashtags"] == ig["hashtags"] and "Link in der Bio" in ig["text"]
    # Facebook: derselbe Text ohne „Link in der Bio“, der Verweis steht wie in Fassung 1
    assert "Bio" not in fb["text"] and "Mehr auf tamil.de: https://www.tamil.de/beitrag-122/" in fb["text"]
    assert fb["text"] == ig["text"].replace(f"{ablauf.BIO_HINWEIS}\n", "Mehr auf tamil.de: ")
    assert ablauf._link_im_text(fb["link"], fb["text"])


def test_text_aendern_im_modus_gleich_wirkt_auf_beide_ohne_bio_auf_facebook(store, settings):
    from news_radar.social import aktionen

    mit_startmarke(store, settings, [post(125)])
    ig = zeilen(store, kanal="instagram")[0]
    neu = f"Neu\n\n{ablauf.BIO_HINWEIS}\nhttps://www.tamil.de/beitrag-125/"
    assert aktionen.text_aendern(store, ig["id"], neu, wer="priya") == 2
    assert zeilen(store, kanal="instagram")[0]["text"] == neu
    assert zeilen(store, kanal="facebook")[0]["text"] == "Neu\n\nMehr auf tamil.de: https://www.tamil.de/beitrag-125/"


def test_facebook_text_eigen_nach_neuer_fassung(store, settings):
    regelwerk.speichern(store, {"facebook_text": "eigen"}, wer="anna")
    mit_startmarke(store, settings, [post(123)])
    ig, fb = zeilen(store, kanal="instagram")[0], zeilen(store, kanal="facebook")[0]
    assert fb["text"] != ig["text"] and fb["text"].split("\n")[1] == "https://www.tamil.de/beitrag-123/"
    assert len(json.loads(fb["hashtags"])) <= 3 and fb["regel_fassung"] == "2"


def test_text_aendern_mit_eigenem_facebook_text_nur_die_eine_zeile(store, settings):
    from news_radar.social import aktionen

    regelwerk.speichern(store, {"facebook_text": "eigen"}, wer="anna")
    mit_startmarke(store, settings, [post(124)])
    ig, fb = zeilen(store, kanal="instagram")[0], zeilen(store, kanal="facebook")[0]
    assert aktionen.text_aendern(store, fb["id"], "Nur Facebook https://www.tamil.de/beitrag-124/", wer="priya") == 1
    assert zeilen(store, kanal="instagram")[0]["text"] == ig["text"]
    assert zeilen(store, kanal="facebook")[0]["text"].startswith("Nur Facebook")


# ---- Bild je Kanal im Post-Paket ----------------------------------------------------------------------------------

from PIL import Image  # noqa: E402

from news_radar.social.fake import FakeMeta  # noqa: E402
from news_radar.social.transport import TrockenTransport  # noqa: E402


def _groesse(settings, datei):
    with Image.open(settings.data_dir / "social" / datei) as im:
        return im.size


def _url(zeile):
    return f"https://www.tamil.de/wp-content/uploads/{zeile['bild_datei']}"


def test_standard_facebook_bekommt_das_einzelbild_querbild_liegt_von_hand_bereit(store, settings):
    mit_startmarke(store, settings, [post(130)])
    ig, fb = zeilen(store, kanal="instagram")[0], zeilen(store, kanal="facebook")[0]
    assert fb["bild_datei"] == ig["bild_datei"] and _groesse(settings, fb["bild_datei"]) == (1080, 1350)
    paket = json.loads(fb["paket"])
    quer = [b for b in paket["bilder"] if b["rolle"] == "facebook"][0]
    assert paket["bild_regel"] == "feed" and not quer["automatisch"] and quer["groesse"] == "1200x630"
    assert _groesse(settings, quer["datei"]) == (1200, 630)
    ablauf.senden(store, settings, TrockenTransport(), START + timedelta(minutes=11))
    nutzlast = json.loads(zeilen(store, kanal="facebook")[0]["nutzlast"])
    assert nutzlast["bild_datei"] == ig["bild_datei"]


def test_facebook_bild_quer_geht_als_querbild_mit_eigenem_upload(store, settings):
    regelwerk.speichern(store, {"facebook_bild": "quer"}, wer="anna")
    kbs_freigabe(store)
    mit_startmarke(store, settings, [post(131)])
    ig, fb = zeilen(store, kanal="instagram")[0], zeilen(store, kanal="facebook")[0]
    assert fb["bild_datei"] != ig["bild_datei"] and _groesse(settings, fb["bild_datei"]) == (1200, 630)
    assert json.loads(fb["paket"])["bilder"][1]["automatisch"] and fb["text"] == ablauf.ohne_bio(ig["text"])  # Text wie bisher
    hochgeladen = []
    meta = FakeMeta()
    ablauf.senden(store, settings, meta, START + timedelta(minutes=11),
                  bild_url=lambda z: hochgeladen.append(z["bild_datei"]) or _url(z))
    assert hochgeladen == [ig["bild_datei"], fb["bild_datei"]]
    fb_aufruf = next(d for n, d in meta.aufrufe if n == "fb_foto")
    assert fb_aufruf["url"].endswith(fb["bild_datei"])
    assert json.loads(zeilen(store, kanal="facebook")[0]["nutzlast"])["bild_datei"] == fb["bild_datei"]


def test_ueberlauf_im_querbild_zaehlt_nur_wenn_es_automatisch_geht(store, settings, monkeypatch):
    from news_radar.social import bild

    echt = bild.facebook

    def mit_ueberlauf(k):
        k.ueberlauf.add("facebook")
        return echt(k)

    monkeypatch.setattr(bild, "facebook", mit_ueberlauf)
    mit_startmarke(store, settings, [post(132)])
    assert {z["status"] for z in zeilen(store) if z["kanal"] != "whatsapp"} == {"karenz"}  # Fassung 1 unverändert
    regelwerk.speichern(store, {"facebook_bild": "quer"}, wer="anna")
    ablauf.erkennen(store, settings, lambda p: [post(133)], START + timedelta(minutes=1))
    assert {z["status"] for z in zeilen(store, wp_post_id=133) if z["kanal"] != "whatsapp"} == {"von_hand"}


# ---- WhatsApp: austauschbarer Weg, heute nur das Paket -----------------------------------------------------------

from news_radar.social import konfig  # noqa: E402
from news_radar.social.transport import PaketTransport, WhatsAppTransport  # noqa: E402
from news_radar.workflow import repo  # noqa: E402


def test_whatsapp_weg_ist_immer_das_paket_auch_live():
    konf = konfig.laden({"RADAR_SOCIAL": "an", "RADAR_SOCIAL_LIVE": "an", "META_ZUGANG": "x", "META_IG_USER_ID": "1",
                         "META_PAGE_ID": "2"})
    weg = ablauf.whatsapp_transport_fuer(konf)
    assert isinstance(weg, PaketTransport) and weg.nach_aussen is False
    assert isinstance(weg, WhatsAppTransport) and weg.bereitstellen({})["nach_aussen"] is False


def test_whatsapp_entwurf_ueber_den_paket_weg_im_protokoll(store, settings):
    mit_startmarke(store, settings, [post(140)])
    wa = zeilen(store, kanal="whatsapp")[0]
    assert wa["status"] == "entwurf" and wa["text"].startswith("*Lichterfest im Tempel Hamm*")
    notiz = repo.aktionen_liste(store, aktion="social_erkannt", kanal="whatsapp")[0]["notiz"]
    assert "Posten von Hand" in notiz


class WegNachAussen:
    name = "test-nach-aussen"
    nach_aussen = True

    def __init__(self):
        self.aufrufe = 0

    def bereitstellen(self, zeile):
        self.aufrufe += 1
        return {}


def test_ein_weg_nach_aussen_wird_nach_fassung_1_nie_aufgerufen(store, settings):
    weg = WegNachAussen()
    ablauf.erkennen(store, settings, lambda p: [], START - timedelta(hours=1))
    ablauf.erkennen(store, settings, lambda p: [post(141)], START, wa_transport=weg)
    wa = zeilen(store, kanal="whatsapp")[0]
    assert weg.aufrufe == 0 and wa["status"] == "entwurf"
    assert "nicht zugelassen" in repo.aktionen_liste(store, aktion="social_erkannt", kanal="whatsapp")[0]["notiz"]


# ---- Cockpit: Vorschau je Kanal -----------------------------------------------------------------------------------

from test_social import app, login  # noqa: E402,F401


def test_cockpit_vorschau_je_kanal_mit_bild_text_kopieren_und_bild_sichern(app, store):
    client, _ = login(app, "lena")
    seite = client.get("/social").get_data(as_text=True)
    assert "Post-Pakete je Kanal" in seite and "|safe" not in seite
    for kanal in ("instagram", "facebook", "whatsapp"):
        z = zeilen(store, wp_post_id=80, kanal=kanal)[0]
        assert f'class="kanal kanal-{kanal}"' in seite
        assert f'data-kopieren="#paket-{z["id"]}"' in seite
        assert f'/social/{z["id"]}/datei/{z["bild_datei"]}?download=1' in seite
    quer = json.loads(zeilen(store, wp_post_id=80, kanal="facebook")[0]["paket"])["bilder"][1]
    fb_id = zeilen(store, wp_post_id=80, kanal="facebook")[0]["id"]
    antwort = client.get(f"/social/{fb_id}/datei/{quer['datei']}?download=1")
    assert antwort.status_code == 200 and "facebook-1200x630" in antwort.headers["Content-Disposition"]


def test_cockpit_text_wird_escaped(app, store):
    store._write("UPDATE social_beitraege SET text = '<script>alert(1)</script>' WHERE wp_post_id = 80 AND "
                 "kanal = 'whatsapp'")
    client, _ = login(app, "lena")
    seite = client.get("/social").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in seite and "&lt;script&gt;alert(1)&lt;/script&gt;" in seite


def test_cockpit_admin_stellt_facebook_auf_querbild(app, store):
    client, token = login(app, "anna")
    antwort = client.post("/social/regelwerk", data={"_csrf": token, "facebook_bild": "quer"})
    assert antwort.status_code == 302
    rw = regelwerk.aktuell(store)
    assert rw.facebook_bild == "quer" and rw.facebook_text == "gleich" and not regelwerk.freigegeben(rw)
    assert "facebook_bild = „quer“" in client.get("/social").get_data(as_text=True)


# ---- Nachbesserungen aus dem Code-Review ----------------------------------------------------------------------------

def test_fehler_im_querbild_blockiert_im_modus_feed_nichts(store, settings, monkeypatch):
    from news_radar.social import bild

    def kaputt(k):
        raise RuntimeError("Querbild kaputt")

    monkeypatch.setattr(bild, "facebook", kaputt)
    mit_startmarke(store, settings, [post(150)])
    assert {z["kanal"]: z["status"] for z in zeilen(store, wp_post_id=150)} == {
        "instagram": "karenz", "facebook": "karenz", "whatsapp": "entwurf"}
    fb = zeilen(store, kanal="facebook")[0]
    assert fb["bild_datei"] == zeilen(store, kanal="instagram")[0]["bild_datei"]
    assert [b["rolle"] for b in json.loads(fb["paket"])["bilder"]] == ["feed"]
    assert any("Querbild" in json.dumps(e, ensure_ascii=False) for e in store.iter_log("social_bild_fehler"))


def test_fehler_im_querbild_im_modus_quer_geht_an_einen_menschen(store, settings, monkeypatch):
    from news_radar.social import bild

    monkeypatch.setattr(bild, "facebook", lambda k: (_ for _ in ()).throw(RuntimeError("kaputt")))
    regelwerk.speichern(store, {"facebook_bild": "quer"}, wer="anna")
    mit_startmarke(store, settings, [post(151)])
    assert not zeilen(store, wp_post_id=151, kanal="facebook")  # Fehler beim Anlegen: im Log, nichts geht automatisch


def test_text_aendern_ohne_link_wird_abgelehnt(store, settings):
    from news_radar.social import aktionen

    mit_startmarke(store, settings, [post(152)])
    ig = zeilen(store, kanal="instagram")[0]
    with pytest.raises(ValueError, match="Link"):
        aktionen.text_aendern(store, ig["id"], "Text ohne Link #TamilDE", wer="priya")
    with pytest.raises(ValueError, match="Link"):  # nur der Anfang eines längeren Links zählt nicht
        aktionen.text_aendern(store, ig["id"], "https://www.tamil.de/beitrag-152/teil-2", wer="priya")
    assert zeilen(store, kanal="instagram")[0]["text"] == ig["text"]


def test_redaktion_darf_facebook_bild_nicht_umstellen(app, store):
    client, token = login(app, "priya")
    assert client.post("/social/regelwerk", data={"_csrf": token, "facebook_bild": "quer"}).status_code == 403
    assert regelwerk.aktuell(store).facebook_bild == "feed"


def test_cockpit_mit_alter_facebook_zeile_ohne_paket(app, store):
    store._write("UPDATE social_beitraege SET paket = NULL WHERE kanal = 'facebook'")
    client, _ = login(app, "lena")
    antwort = client.get("/social")
    seite = antwort.get_data(as_text=True)
    fb = zeilen(store, wp_post_id=80, kanal="facebook")[0]
    assert antwort.status_code == 200 and 'class="kanal kanal-facebook"' in seite
    assert f'/social/{fb["id"]}/datei/{fb["bild_datei"]}?download=1' in seite
    assert client.get(f'/social/{fb["id"]}/datei/{fb["bild_datei"]}').status_code == 200


# ---- Überlange Titel: der Link bleibt immer erhalten ---------------------------------------------------------

@pytest.mark.parametrize("kanal, laenge", [("whatsapp", 750), ("instagram", 2300), ("facebook", 2300)])
@pytest.mark.parametrize("mit_termin", [False, True])
def test_ueberlanger_titel_der_link_bleibt(store, kanal, laenge, mit_termin):
    rw = regelwerk.aktuell(store)
    titel = ("Tamilisches Lichterfest im Tempel Hamm " * 80)[:laenge]
    b = beitrag_aus_wp(post(122, titel=titel, event="2026-11-28 18:00" if mit_termin else None,
                            standfirst="Tausende feiern Deepavali in Hamm. " * 20))
    if mit_termin:
        b.quelle_typ = "termin"
    assert len(b.titel) >= laenge - 5
    grenze = ablauf.WA_TEXT_MAX if kanal == "whatsapp" else ablauf.TEXT_MAX
    text, _ = ablauf.text_bauen(b, rw, "community", True, kanal=kanal, whatsapp_url="https://whatsapp.com/channel/x")
    assert len(text) <= grenze
    assert ablauf._link_im_text("https://www.tamil.de/beitrag-122/", text), text[-300:]
    assert rw.ki_hinweis in text  # KI-Hinweis bleibt ebenso
    assert "…" in text and text.lstrip("*").startswith("Tamilisches Lichterfest")
    if mit_termin:
        assert "Termin: 28.11.2026, 18:00 Uhr" in text
