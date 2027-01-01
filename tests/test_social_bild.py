"""Social-Bilder nach dem Kartensystem `design/social/` in Tamil-Rot (Übergabe Abschnitt 0b, 1 und 6d): Maße je
Format, Wortmarke oben links, Überschriftfeld in Tamil-Rot, Bildnachweis auf jeder Karte mit Foto, keine alten Farben,
Einzelbild oder Karussell nach Länge, Signet aus."""

import io
import json
import pathlib

import pytest
from PIL import Image

from news_radar import gestaltung as g
from news_radar.social import bild

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "social_langer_beitrag.json"
ROT = (181, 34, 36)
ALT = [(102, 0, 0), (179, 0, 0), (82, 0, 0), (248, 239, 228), (51, 41, 36)]


def _foto(farbe=(30, 110, 60), groesse=(1600, 900)):
    buf = io.BytesIO()
    Image.new("RGB", groesse, farbe).save(buf, "JPEG", quality=95)
    return buf.getvalue()


def _bild(daten):
    with Image.open(io.BytesIO(daten)) as roh:
        assert roh.format == "JPEG"
        return roh.convert("RGB")


def _nah(px, farbe, toleranz=24):
    return sum(abs(a - b) for a, b in zip(px, farbe)) <= toleranz


def _karte(**kw):
    daten = {"titel": "Deepavali 2026: Lichterfest in Berlin, Bayern und Düsseldorf", "rubrik": "Events",
             "foto": _foto(), "nachweis": "Foto: 18quirl08 / Wikimedia Commons, CC BY-SA 4.0"}
    return bild.Karte(**{**daten, **kw})


def _keine_alten_farben(img):
    """Keine Fläche in einem alten Ton (Kantenglättung von Weiß auf Rot streift einzelne Pixel, Flächen nicht)."""
    farben = img.getcolors(1 << 20)
    for alt in ALT:
        flaeche = sum(n for n, px in farben if sum(abs(a - b) for a, b in zip(px, alt)) <= 12)
        assert flaeche < 400, (alt, flaeche)


@pytest.mark.parametrize("fn, groesse, foto_h", [(bild.feed, (1080, 1350), 760), (bild.whatsapp, (1080, 1080), 590)])
def test_titelkarte_foto_oben_rotes_feld_wortmarke_auf_roter_platte(fn, groesse, foto_h):
    img = _bild(fn(_karte()))
    assert img.size == groesse
    assert _nah(img.getpixel((300, foto_h // 2)), (30, 110, 60))          # Foto
    assert _nah(img.getpixel((groesse[0] - 30, foto_h + 30)), ROT)        # Feld in Tamil-Rot statt Titan
    assert _nah(img.getpixel((60, 60)), ROT)                              # Platte der Wortmarke (Rot) …
    platte = img.crop((76, 72, 56 + 20 + 200, 120))
    assert sum(1 for px in platte.get_flattened_data() if min(px) > 235) > 300   # … mit weißer Wortmarke
    titel = img.crop((56, foto_h + 120, groesse[0] - 56, foto_h + 300))
    assert sum(1 for px in titel.get_flattened_data() if min(px) > 235) > 3000   # weiße Überschrift
    _keine_alten_farben(img)


def test_bildnachweis_steht_auf_jeder_karte_mit_foto():
    """Rechts unten im Foto auf dem Verlauf: mit Nachweis sind dort helle Schriftpixel, ohne nicht."""
    for fn, foto_unten in ((bild.feed, 760), (bild.whatsapp, 590), (bild.story, 1140)):
        mit = _bild(fn(_karte())).crop((500, foto_unten - 50, 1050, foto_unten - 10))
        ohne = _bild(fn(_karte(nachweis=""))).crop((500, foto_unten - 50, 1050, foto_unten - 10))
        hell = lambda b: sum(1 for px in b.get_flattened_data() if min(px) > 200)  # noqa: E731
        assert hell(mit) > 200 and hell(ohne) == 0, fn.__name__
    titel = _bild(bild.karussell(_karte(folien=[{"titel": "A", "text": ["Satz."]}] * 2))[0])
    assert sum(1 for px in titel.crop((500, 710, 1050, 750)).get_flattened_data() if min(px) > 200) > 200


def test_story_roter_grund_weisse_wortmarke_und_sichere_zonen():
    img = _bild(bild.story(_karte()))
    assert img.size == (1080, 1920)
    assert _nah(img.getpixel((10, 10)), ROT) and _nah(img.getpixel((1070, 1910)), ROT)
    assert _nah(img.getpixel((540, 780)), (30, 110, 60))                  # Foto in der Mitte (y 420–1140)
    marke = img.crop((64, 262, 64 + 256, 262 + 70))
    assert sum(1 for px in marke.get_flattened_data() if min(px) > 235) > 1000
    for y in list(range(0, 250, 10)) + list(range(1670, 1920, 10)):        # obere und untere 250 px frei
        assert all(_nah(img.getpixel((x, y)), ROT, 30) for x in range(0, 1080, 40)), y
    _keine_alten_farben(img)


def test_karussell_titel_inhalt_schluss():
    folien = [{"titel": "Das Lichterfest", "text": ["Am Sonntag, 8. November 2026, war Deepavali."]},
              {"titel": "Hier wurde gefeiert", "liste": [["Berlin", "Sri Ganesha Hindu Temple"]]}]
    bilder = [_bild(d) for d in bild.karussell(_karte(folien=folien))]
    assert len(bilder) == 4 and all(b.size == (1080, 1350) for b in bilder)
    innen = bilder[1]
    assert min(innen.getpixel((540, 1300))) > 245                         # weißer Grund
    kopf = innen.crop((56, 56, 256, 110))                                 # rote Wortmarke ohne Platte
    assert sum(1 for px in kopf.get_flattened_data() if _nah(px, ROT, 60)) > 500
    assert sum(1 for px in innen.crop((56, 280, 900, 340)).get_flattened_data() if _nah(px, ROT, 60)) > 1000
    schluss = bilder[-1]
    assert _nah(schluss.getpixel((540, 1300)), ROT) and min(schluss.getpixel((540, 600))) > 245
    for b in bilder:
        _keine_alten_farben(b)


def test_ohne_foto_die_bildkarte_mit_grafik_nachweis():
    for fn, groesse in ((bild.feed, (1080, 1350)), (bild.whatsapp, (1080, 1080)), (bild.story, (1080, 1920))):
        img = _bild(fn(_karte(foto=None, nachweis="")))
        assert img.size == groesse and _nah(img.getpixel((540, 400)), ROT)
        _keine_alten_farben(img)


def test_signet_ist_aus_und_vorbereitet():
    """README: keine Einbindung des Signets vor Zustimmung von Luis – vorbereitet, aber aus."""
    assert bild.SIGNET is False
    ohne = bild.feed(_karte())
    leer = Image.new("RGB", (1080, 1350), ROT)
    bild.signet(leer, 448, 1086, 840, ROT, (255, 255, 255))
    assert sum(1 for px in leer.get_flattened_data() if px != ROT) > 20000   # die Geometrie lässt sich zeichnen
    assert bild.feed(_karte()) == ohne                                    # Ausgabe ändert sich nicht


def test_saetze_trennen_nicht_an_abkuerzungen_und_ordnungszahlen():
    text = "Am 8. November war es so weit. Die Ruinen reichen bis 950 v. Chr. zurück. Dr. K. sprach."
    assert bild.saetze(text) == ["Am 8. November war es so weit.", "Die Ruinen reichen bis 950 v. Chr. zurück.",
                                 "Dr. K. sprach."]


def test_langer_beitrag_wird_karussell_mit_woertlichen_aussagen():
    post = json.loads(FIXTURE.read_text(encoding="utf-8"))
    inhalt = post["content"]["rendered"]
    art, folien = bild.form(inhalt)
    assert art == "karussell" and 2 <= len(folien) <= 3
    klartext = bild._klartext(inhalt)
    for f in folien:
        assert f["titel"] in klartext and f["text"]
        for satz in f["text"]:
            assert satz in klartext                                       # nichts erfunden, nur übernommen
        assert len(" ".join(f["text"])) <= bild.FOLIE_ZEICHEN


def test_kurzer_beitrag_bleibt_einzelbild():
    assert bild.form("<p>Kurze Meldung.</p><h2>A</h2><p>Eins.</p><h2>B</h2><p>Zwei.</p>") == ("einzelbild", [])
    ohne_abschnitte = "<p>" + "Langer Text ohne Zwischenüberschrift. " * 120 + "</p>"
    assert bild.form(ohne_abschnitte) == ("einzelbild", [])


UEBERLANG = ("Deepavali 2026 in Deutschland: Tausende Tamilinnen und Tamilen feiern das Lichterfest in Berlin, Hamm, "
             "Düsseldorf, Stuttgart und München mit Prozessionen, Tänzen, Musik und einem großen Festessen")


def _weiss(b):
    return sum(1 for px in b.get_flattened_data() if min(px) > 200)


def test_ueberlange_ueberschrift_meldet_ueberlauf_und_bleibt_ueber_der_fusszeile():
    """~200 Zeichen passen in keine Stufe: die Karte meldet den Überlauf (der Ablauf setzt „von Hand“), die Überschrift
    wird in Notstufen kleiner gesetzt und läuft weder in die Fußzeile noch über die Wortmarke."""
    assert 180 <= len(UEBERLANG) <= 220
    k = _karte(titel=UEBERLANG)
    img = _bild(bild.feed(k))
    assert "feed" in k.ueberlauf
    assert _weiss(img.crop((56, 1240, 1024, 1278))) == 0                   # Luft über der Fußzeile (ab y 1281)
    for fn, h in ((bild.feed, 1350), (bild.whatsapp, 1080), (bild.story, 1920)):
        k = _karte(titel=UEBERLANG, foto=None, nachweis="")
        img = _bild(fn(k))
        assert k.ueberlauf, fn.__name__
        marke_unten = bild.FORMATE[fn.__name__]["logo_oben" if fn is bild.story else "rand"] + g.wortmarke(
            "weiss", bild.FORMATE[fn.__name__]["logo_b"] + 40).height
        assert _weiss(img.crop((56, marke_unten + 4, 1024, marke_unten + 30))) == 0, fn.__name__   # nicht über der Marke
        fuss = bild.FORMATE[fn.__name__].get("fuss_oben", h - 40 - 24 * 1.2)
        assert _weiss(img.crop((56, int(fuss) - 40, 1024, int(fuss) - 2))) == 0, fn.__name__        # nicht in den Fuß


def test_normale_ueberschrift_ohne_ueberlauf():
    k = _karte()
    bild.feed(k), bild.story(k), bild.whatsapp(k)
    assert not k.ueberlauf


# ---- Facebook-Querbild 1200 × 630 (kanalgerechte Pakete, 14.12.2026) ---------------------------------------------

def test_facebook_querbild_foto_links_rotes_feld_rechts_mit_wortmarke_und_ueberschrift():
    k = _karte()
    img = _bild(bild.facebook(k))
    assert img.size == (1200, 630) and bild.QUER == (1200, 630) and not k.ueberlauf
    assert _nah(img.getpixel((300, 200)), (30, 110, 60))                  # Foto links
    assert _nah(img.getpixel((1190, 620)), ROT)                           # Feld in Tamil-Rot
    marke = img.crop((760, 40, 760 + 168, 100))
    assert sum(1 for px in marke.get_flattened_data() if min(px) > 235) > 300      # weiße Wortmarke im Feld
    titel = img.crop((760, 170, 1160, 360))
    assert sum(1 for px in titel.get_flattened_data() if min(px) > 235) > 2000     # weiße Überschrift
    nachweis = img.crop((200, 590, 715, 625))
    assert sum(1 for px in nachweis.get_flattened_data() if min(px) > 200) > 150   # Nachweis unten im Foto
    _keine_alten_farben(img)


def test_facebook_ohne_foto_die_bildkarte_im_querformat():
    img = _bild(bild.facebook(_karte(foto=None)))
    assert img.size == (1200, 630) and _nah(img.getpixel((600, 200)), ROT)


def test_facebook_tamil_titel_mit_rueckfallschrift_ohne_ueberlauf():
    k = _karte(titel="தீபாவளி 2026: பெர்லினில் ஒளித் திருவிழா கொண்டாட்டம்")
    assert _bild(bild.facebook(k)).size == (1200, 630) and not k.ueberlauf


def test_facebook_ueberlanger_titel_meldet_ueberlauf_fuer_facebook():
    k = _karte(titel="Deepavali 2026 in Deutschland: Tausende Tamilinnen und Tamilen feiern das Lichterfest in "
                     "Berlin, Hamm, Düsseldorf, Stuttgart und München mit Prozessionen, Tänzen, Musik und Essen")
    bild.facebook(k)
    assert "facebook" in k.ueberlauf
