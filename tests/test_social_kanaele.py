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
    assert fb["text"] == ig["text"] and fb["hashtags"] == ig["hashtags"] and "Link in der Bio" in ig["text"]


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
