"""Keine Logos von Kinoketten als Beitragsbild (Befund 6c, P0): /api/agent/bild mit weg=quelle ohne bild_url fiel auf
das og:image von kinopolis.de zurück – das Firmenlogo „KINOPOLIS – Mehr Kino geht nicht“ mit dem Nachweis
„Filmplakat: via Kinopolis“. Erkannt am Bildtext (Dateiname, alt, og:image:alt) und an den Pixeln."""

import io

import pytest
from PIL import Image, ImageDraw
from test_bildvorschlag import eins, fake, foto, jpeg, settings  # noqa: F401 – settings ist eine Fixture

from news_radar import images, net
from news_radar.agents import Kontext, media
from news_radar.config import Bildquelle, Source
from news_radar.store import Store
from news_radar.workflow import costs, repo

KINO = Bildquelle(host="kinopolis.de", betreiber="Kinopolis", art="kino", nachweis="Filmplakat: via Kinopolis")
SEITE = "https://www.kinopolis.de/bn/filmprogramm/jailer-2"
LOGO_OG = "https://www.kinopolis.de/media/kinopolis-share.jpg"
PLAKAT = "https://www.kinopolis.de/media/filme/jailer-2-plakat.jpg"
PLAKAT_TW = "https://www.kinopolis.de/media/filme/jailer-2-szene.jpg"


def logo_bild(w=1200, h=630) -> bytes:
    """Wie das Teilbild der Kinokette: einfarbige Fläche, Schriftzug in einer zweiten Farbe."""
    img = Image.new("RGB", (w, h), (12, 18, 40))
    d = ImageDraw.Draw(img)
    d.rectangle((200, 250, 1000, 330), fill=(230, 0, 40))
    d.text((220, 360), "KINOPOLIS - Mehr Kino geht nicht", fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return buf.getvalue()


def kino_seite(og=LOGO_OG, og_alt="KINOPOLIS – Mehr Kino geht nicht", tw="", body="") -> str:
    kopf = f'<meta property="og:site_name" content="Kinopolis"><meta property="og:image" content="{og}">'
    if og_alt:
        kopf += f'<meta property="og:image:alt" content="{og_alt}">'
    if tw:
        kopf += f'<meta name="twitter:image" content="{tw}">'
    return (f'<html><head><title>Jailer 2 – Kinopolis Bonn</title>{kopf}</head><body>'
            f'<nav><img src="/media/kinopolis-logo.svg" alt="Kinopolis Logo"></nav>'
            f'<main><h1>Jailer 2</h1>{body}</main></body></html>')


def story(store):
    sid = repo.story_anlegen(store, typ="kino", titel="Jailer 2 im Kinopolis")
    repo.dokument_hinzufuegen(store, sid, url=SEITE, publisher="kinopolis.de", text="Spielzeiten")
    did = store.insert_draft({"uid": f"kino-{sid}", "titel": "Jailer 2 im Kinopolis", "story_id": sid,
                              "kategorie": "kino", "bild_datei": "alt.jpg", "bild_credit": "Grafik: Tamil.de",
                              "bild_origin": "karte"})
    return sid, did


def test_kinopolis_og_logo_abgelehnt_echter_fall(settings):  # noqa: F811
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, did = story(store)
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE},
                 {SEITE: kino_seite(), LOGO_OG: logo_bild()})
        assert e["ergebnis"] == "abgelehnt" and "Logo" in e["grund"], e
        d = store.get_draft(did)
        assert d["bild_origin"] == "karte" and d["bild_credit"] == "Grafik: Tamil.de"
        assert store.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == 0


def test_logo_nur_an_den_pixeln_erkannt(settings):  # noqa: F811
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, _ = story(store)
        neutral = "https://www.kinopolis.de/media/teaser-1234.jpg"
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE},
                 {SEITE: kino_seite(og=neutral, og_alt=""), neutral: logo_bild()})
        assert e["ergebnis"] == "abgelehnt" and "wenige Farben" in e["grund"], e


@pytest.mark.parametrize("og,og_alt", [
    ("https://www.kinopolis.de/media/logo-kinopolis.jpg", ""),
    ("https://www.kinopolis.de/media/og-default.jpg", ""),
    ("https://www.kinopolis.de/media/teaser.jpg", "Kinopolis"),
    ("https://www.kinopolis.de/media/brand-image.jpg", ""),
    ("https://www.kinopolis.de/media/icon_kinopolis.png", ""),
])
def test_logo_am_bildtext_erkannt(settings, og, og_alt):  # noqa: F811
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, _ = story(store)
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE},
                 {SEITE: kino_seite(og=og, og_alt=og_alt), og: jpeg()})
        assert e["ergebnis"] == "abgelehnt" and "Logo oder Markenbild" in e["grund"], e


def test_logo_im_og_dann_twitter_bild(settings):  # noqa: F811
    """Kette: Teilbild ist das Logo, twitter:image ist ein Szenenfoto – das Foto wird genommen."""
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, did = story(store)
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE},
                 {SEITE: kino_seite(tw=PLAKAT_TW), LOGO_OG: logo_bild(), PLAKAT_TW: jpeg(1600, 900)})
        assert e["ergebnis"] == "gesetzt", e
        a = repo.asset_fuer_datei(store, store.get_draft(did)["bild_datei"])
        assert a["bild_url"] == PLAKAT_TW and a["attribution"] == "Filmplakat: via Kinopolis"


def test_echtes_plakat_mit_bild_url_geht_durch(settings):  # noqa: F811
    """Das Logo in der Navigation färbt nicht auf das Plakat im Artikel ab."""
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, _ = story(store)
        body = '<figure><img src="/media/filme/jailer-2-plakat.jpg" alt="Filmplakat Jailer 2"></figure>'
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE, "bild_url": PLAKAT},
                 {SEITE: kino_seite(body=body), PLAKAT: jpeg(1000, 1400)})
        assert e["ergebnis"] == "gesetzt", e


def test_farbanteil_foto_gegen_logo():
    assert images.wenige_farben(Image.open(io.BytesIO(logo_bild())))
    assert not images.wenige_farben(foto(1600, 900))
    assert images.markenclaim("KINOPOLIS – Mehr Kino geht nicht", ["Kinopolis"])
    assert not images.markenclaim("Rajinikanth in Jailer 2, Szenenbild aus dem Film des Verleihs", ["Kinopolis"])


# ---- automatische Kette (agents/media.py, Stufe „quelle“) ---------------------------------------------

@pytest.fixture
def ctx(tmp_path, monkeypatch):
    from news_radar.config import load_settings

    for var in ("UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY", "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    store = Store(s.db_path)
    yield Kontext(settings=s, store=store, budget=costs.Budget(store, 5, 150))
    store.close()


@pytest.mark.parametrize("url,daten,abgerufen", [
    ("https://swisstamilmedia.com/assets/logo.jpg", None, False),
    ("https://swisstamilmedia.com/bild.jpg", "logo", True),
])
def test_media_quelle_logo_geht_zur_naechsten_stufe(ctx, monkeypatch, url, daten, abgerufen):
    aufrufe = []

    class Got:
        content = logo_bild() if daten == "logo" else jpeg(1600, 900)

    monkeypatch.setattr(net, "safe_get", lambda u, **kw: aufrufe.append(u) or Got())
    quelle = Source(name="Swiss Tamil Media", type="rss", bild_nutzen=True, betreiber="Swiss Tamil Media",
                    vertrag="Mail 10/2026")
    bild, versucht = media.besorgen(ctx, {"id": 1, "typ": "news"}, {"titel": "Tempelfest", "kategorie": "community"},
                                    "s1", kategorie_label="Community", quelle=quelle, quelle_bild=url)
    assert bild.image.origin == "karte" and "quelle" in versucht
    assert bool(aufrufe) == abgerufen


# ---- Pixelprüfung: Schwarzweiß- und Low-Key-Fotos sind keine Logos (Review P2) -------------------------------

def _als_jpeg(img: Image.Image) -> Image.Image:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return Image.open(io.BytesIO(buf.getvalue()))


def sw_foto(w=1200, h=800) -> Image.Image:
    """Schwarzweißfoto: Mittelgrau mit Korn (Graurauschen, Streuung 30, wie im Review: 0,968), r = g = b."""
    grau = Image.effect_noise((w, h), 30)
    return _als_jpeg(Image.merge("RGB", [grau, grau, grau]))


def low_key_foto(w=1200, h=800) -> Image.Image:
    """Konzert/Bühne: fast alles dunkel (Schatten mit Rauschen), ein angestrahlter Sänger in warmem Licht."""
    schatten = Image.merge("RGB", [Image.effect_noise((w, h), 5).point(lambda v: max(0, v - 114 + k))
                                   for k in (0, -2, 4)])
    licht = Image.merge("RGB", [Image.effect_noise((w, h), 25).point(lambda v, f=f: min(255, int(v * f)))
                                for f in (1.4, 0.9, 0.5)])
    maske = Image.new("L", (w, h), 0)
    ImageDraw.Draw(maske).ellipse((w // 2 - 90, h // 3, w // 2 + 90, h - 60), fill=255)
    return _als_jpeg(Image.composite(licht, schatten, maske))


def sw_logo(w=1200, h=630) -> Image.Image:
    """Schwarzweißes Logo: weiße Fläche, schwarzer Balken und Schriftzug."""
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((150, 240, 1050, 340), fill=(0, 0, 0))
    d.text((170, 380), "TEMPEL VEREIN", fill=(0, 0, 0))
    return _als_jpeg(img)


def test_sw_foto_ist_kein_logo():
    assert not images.wenige_farben(sw_foto())


def test_low_key_foto_ist_kein_logo():
    assert not images.wenige_farben(low_key_foto())


def test_flaechige_logos_weiter_erkannt():
    assert images.wenige_farben(Image.open(io.BytesIO(logo_bild())))
    assert images.wenige_farben(sw_logo())


# ---- Logo-Wörter: „brand“ und „icon“ nur als Token im Dateinamen (Review P2) --------------------------------

@pytest.mark.parametrize("texte,datei", [
    (["Großbrand in Lagerhalle in Bonn"], "grossbrand-bonn.jpg"),
    (["Brand in Lagerhalle: Feuerwehr im Einsatz"], "feuerwehr.jpg"),
    (["Rajinikanth, ein Icon des tamilischen Kinos"], "rajinikanth.jpg"),
    ([], "großbrand.jpg"),
    ([], "lagerhallenbrand-2026.jpg"),
    ([], "iconic-moment.jpg"),
])
def test_brand_und_icon_treffen_keine_fotos(texte, datei):
    assert images.logo_grund(texte, datei=datei) == ""


@pytest.mark.parametrize("texte,datei", [
    ([], "brand.jpg"),
    ([], "kinopolis_brand_2026.png"),
    ([], "icon-192.png"),
    ([], "logo2.png"),
    ([], "Kinopolis_Logo.svg"),
    (["Kinopolis Logo"], "teaser.jpg"),
    (["Platzhalter"], "x.jpg"),
])
def test_logo_woerter_weiter_erkannt(texte, datei):
    assert images.logo_grund(texte, datei=datei)


def test_brand_im_og_alt_ist_kein_logo(settings):  # noqa: F811
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, _ = story(store)
        og = "https://www.kinopolis.de/media/feuer.jpg"
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE},
                 {SEITE: kino_seite(og=og, og_alt="Großbrand in Lagerhalle in Bonn"), og: jpeg(1600, 900)})
        assert e["ergebnis"] == "gesetzt", e



# ---- „Marke – Text“ allein ist kein Logo, nur mit Pixelbefund (Review P2) --------------------------------

def test_markenclaim_allein_kein_logo():
    assert not images.logo_grund(["WDR - Tamilen feiern Pongal in Köln"], ["WDR"], datei="pongal.jpg")
    assert not images.logo_grund(["Kinopolis: Premiere von Leo mit Vijay in Bad Godesberg"], ["Kinopolis"])
    assert images.markenclaim("KINOPOLIS – Mehr Kino geht nicht", ["Kinopolis"])


def test_marke_mit_alt_text_und_foto_geht_durch_kino(settings):  # noqa: F811
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, _ = story(store)
        og = "https://www.kinopolis.de/media/leo-premiere.jpg"
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE},
                 {SEITE: kino_seite(og=og, og_alt="Kinopolis: Premiere von Leo mit Vijay in Bad Godesberg"),
                  og: jpeg(1600, 900)})
        assert e["ergebnis"] == "gesetzt", e


def test_markenclaim_mit_flaechigem_logo_abgelehnt_mit_grund(settings):  # noqa: F811
    """Der Kinopolis-Fall bleibt abgelehnt: Claim im og:image:alt und flächiges Logo-Bild."""
    settings.bildquellen = [KINO]
    with Store(settings.db_path) as store:
        sid, _ = story(store)
        e = eins(store, settings, {"story_id": sid, "weg": "quelle", "seite_url": SEITE, "bild_url": LOGO_OG},
                 {SEITE: kino_seite(), LOGO_OG: logo_bild()})
        assert e["ergebnis"] == "abgelehnt" and "Logo" in e["grund"] and "Werbeslogan" in e["grund"], e
