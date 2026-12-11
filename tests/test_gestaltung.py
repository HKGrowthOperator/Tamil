"""Gemeinsame Bausteine der Grafiken (`news_radar/gestaltung.py`): Schrift mit Rückfall für Tamil, Rückfall bei
fehlender Schriftdatei, Überlauf der Überschrift."""

import io

from PIL import Image, ImageChops

from news_radar import gestaltung as g
from news_radar import images
from news_radar.social import bild

TAMIL = "தைப்பொங்கல் விழா பெர்லினில்"
TAMIL_ANDERS = "".join(z if z.isspace() else "க" for z in TAMIL)   # gleich viele Zeichen, andere Buchstaben
NOTDEF = "\U0010fffd"


def _notdef(font):
    m = font.getmask(NOTDEF)
    return m.size, bytes(m)


def _maske(font, zeichen):
    m = font.getmask(zeichen)
    return m.size, bytes(m)


def test_tamil_text_bekommt_eine_schrift_mit_tamil_glyphen():
    """Libre Franklin (latin) hat kein Tamil: ohne Rückfall wären alle Zeichen das Notdef-Kästchen."""
    latin = g.schrift(60, 760)
    assert all(_maske(latin, z) == _notdef(latin) for z in "தபொ")           # Ausgangslage: Kästchen
    font = g.schrift(60, 760, text=TAMIL)
    for z in {z for z in TAMIL if not z.isspace()}:
        assert _maske(font, z) != _notdef(font), z
    assert g.schrift(60, 760, text="Lichterfest in Hamm – „Deepavali“ 2026 €") is latin   # Latin bleibt Franklin
    assert not g.abgedeckt(TAMIL) and g.abgedeckt("Düsseldorf – „Pongal“ …")


def test_passend_waehlt_die_schrift_nach_dem_text():
    font, zeilen, _groesse, _ = g.passend(TAMIL, (74, 66), 760, 968, 3)
    assert zeilen and all(_maske(font, z) != _notdef(font) for z in "தைப")


def _flaeche(daten, kasten):
    with Image.open(io.BytesIO(daten)) as im:
        return im.convert("L").crop(kasten)


def test_titelkarte_und_social_bild_setzen_tamil_nicht_als_kaestchen():
    """Zwei verschiedene Tamil-Titel ergeben verschiedene Bilder – als Kästchen sähen sie gleich aus."""
    a = images.branded_card(TAMIL, "தமிழ்", "a").data
    b = images.branded_card(TAMIL_ANDERS, "தமிழ்", "b").data
    assert ImageChops.difference(_flaeche(a, (104, 400, 1096, 620)), _flaeche(b, (104, 400, 1096, 620))).getbbox()
    k1, k2 = bild.Karte(titel=TAMIL, rubrik="சமூகம்"), bild.Karte(titel=TAMIL_ANDERS, rubrik="சமூகம்")
    f1, f2 = bild.feed(k1), bild.feed(k2)
    assert ImageChops.difference(_flaeche(f1, (56, 600, 1024, 1250)), _flaeche(f2, (56, 600, 1024, 1250))).getbbox()
