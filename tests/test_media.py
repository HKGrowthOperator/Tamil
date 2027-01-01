"""Bildkette mit Lizenz: Archiv → Quelle (nur mit Erlaubnis) → Stock → Pool → KI (max. 1, Budget) → Bildkarte."""

import base64
import io
import json

import pytest
from PIL import Image

from news_radar.agents import Kontext, media
from news_radar.config import Source, load_settings
from news_radar.store import Store
from news_radar.workflow import costs, repo


def _png(farbe=(200, 30, 30)) -> bytes:
    buf = io.BytesIO()
    rauschen = Image.merge("RGB", [Image.effect_noise((1600, 900), 80) for _ in range(3)])  # fotoähnlich, kein Logo
    Image.blend(Image.new("RGB", (1600, 900), farbe), rauschen, 0.75).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    for var in ("UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY", "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    store = Store(s.db_path)
    yield Kontext(settings=s, store=store, budget=costs.Budget(store, 5, 150))
    store.close()


STORY = {"id": 1, "typ": "news"}
FELDER = {"titel": "Tempelfest in Hamm", "kategorie": "community", "bild_thema": "tempelfest",
          "bild_prompt": "Temple courtyard at dusk with oil lamps, no people in focus"}


def test_archive_image_with_license_comes_first_and_expired_is_skipped(ctx):
    ordner = ctx.settings.data_dir / "archiv"
    ordner.mkdir()
    (ordner / "alt.jpg").write_bytes(_png())
    (ordner / "neu.jpg").write_bytes(_png((10, 10, 200)))
    (ordner / "archiv.json").write_text(json.dumps([
        {"datei": "alt.jpg", "themen": ["tempelfest"], "rechteinhaber": "A", "lizenz": "L", "ablauf": "2020-01-01"},
        {"datei": "ohne-lizenz.jpg", "themen": ["tempelfest"], "rechteinhaber": "B"},
        {"datei": "neu.jpg", "themen": ["tempelfest"], "rechteinhaber": "Foto Kumar", "lizenz": "Nutzungsrecht tamil.de",
         "attribution": "Foto: Kumar"},
    ]))
    bild, versucht = media.besorgen(ctx, STORY, FELDER, "s1", kategorie_label="Community")
    assert bild.image.origin == "archiv" and bild.rechteinhaber == "Foto Kumar" and versucht == []
    name, asset_id = media.speichern(ctx, bild, "s1-tempel", 1)
    asset = repo.asset_fuer_datei(ctx.store, name)
    assert asset["lizenz"] == "Nutzungsrecht tamil.de" and asset["sha256"] and not asset["ki"]
    assert (asset["original_breite"], asset["original_hoehe"]) == (1600, 900)  # Originalmaße (V14)


def test_press_image_only_with_documented_permission(ctx, monkeypatch):
    from news_radar import net

    class Got:
        content = _png()

    monkeypatch.setattr(net, "safe_get", lambda url, **kw: Got())
    ohne = Source(name="Verlag", type="rss")
    bild, versucht = media.besorgen(ctx, STORY, FELDER, "s1", kategorie_label="Community", quelle=ohne,
                                    quelle_bild="https://verlag.de/bild.jpg")
    assert bild.image.origin == "karte" and "quelle" in versucht
    mit = Source(name="Swiss Tamil Media", type="rss", bild_nutzen=True, betreiber="Swiss Tamil Media",
                 vertrag="Mail 10/2026")
    bild, _ = media.besorgen(ctx, STORY, FELDER, "s1", kategorie_label="Community", quelle=mit,
                             quelle_bild="https://swisstamilmedia.com/bild.jpg")
    assert bild.image.origin == "quelle" and "Mail 10/2026" in bild.lizenz and bild.image.credit == "Foto: Swiss Tamil Media"
    assert (bild.felder["original_breite"], bild.felder["original_hoehe"]) == (1600, 900)


def test_ki_image_at_most_once_per_story_with_budget_and_cost(ctx):
    ctx.settings.gemini_key = "test"
    ctx.settings.bild_retry_pause = 0
    data = base64.b64encode(_png()).decode()
    ctx.bild_transport = lambda headers, body: (200, {"status": "completed", "outputs": [{"type": "image", "data": data}]})
    # ohne BILD_KI_FREIGABE (Standard): weder Pool noch KI, kein Aufruf, keine Kosten
    aus, versucht = media.besorgen(ctx, STORY, FELDER, "s0", kategorie_label="Community")
    assert aus.image.origin == "karte" and {"pool", "ki"} <= set(versucht)
    assert ctx.store.db.execute("SELECT COUNT(*) FROM agent_usage").fetchone()[0] == 0
    ctx.settings.bild_ki_freigabe = True
    bild, _ = media.besorgen(ctx, STORY, FELDER, "s1", kategorie_label="Community")
    assert bild.image.origin == "ki" and bild.ki
    name, _ = media.speichern(ctx, bild, "s1-ki", 1)
    asset = repo.asset_fuer_datei(ctx.store, name)
    assert asset["lizenz_kuerzel"] == "ki-symbolbild" and asset["ki"] == 1 and asset["umfang"] == "website,social"
    assert asset["ki_modell"] == ctx.settings.bild_modell and asset["prompt_hash"]
    usage = dict(ctx.store.db.execute("SELECT * FROM agent_usage WHERE rolle = 'bild'").fetchone())
    assert usage["provider"] == "gemini" and usage["bilder"] == 1 and usage["kosten_usd"] == pytest.approx(0.0336)
    zweites, versucht = media.besorgen(ctx, STORY, {**FELDER, "bild_thema": "kino-saal"}, "s1b", kategorie_label="Community")
    assert zweites.image.origin == "karte" and "ki" in versucht  # höchstens ein KI-Bild je Story
    ctx.budget = costs.Budget(ctx.store, 0.0, 150)
    leer, _ = media.besorgen(ctx, {"id": 2, "typ": "news"}, {**FELDER, "bild_thema": "kino-saal"}, "s2", kategorie_label="x")
    assert leer.image.origin == "karte"


def test_archiv_wechselt_die_bilder_und_thema_geht_vor_rubrik(ctx):
    ordner = ctx.settings.data_dir / "archiv"
    ordner.mkdir()
    eintraege = []
    for n, themen in enumerate((["community"], ["tempelfest"], ["tempelfest"])):
        (ordner / f"{n}.jpg").write_bytes(_png((n * 60, 10, 90)))
        eintraege.append({"datei": f"{n}.jpg", "themen": themen, "rechteinhaber": "K", "lizenz": "L"})
    (ordner / "archiv.json").write_text(json.dumps(eintraege))
    genommen = []
    for lauf in range(4):
        bild, _ = media.besorgen(ctx, STORY, FELDER, f"s{lauf}", kategorie_label="Community")
        media.speichern(ctx, bild, f"s{lauf}", 1)
        genommen.append(bild.felder["beleg"].rsplit(" ", 1)[1])
    assert genommen == ["1.jpg", "2.jpg", "1.jpg", "2.jpg"]


def test_stockfoto_nicht_zweimal_dasselbe(monkeypatch):
    from news_radar import images

    fotos = [{"url": f"https://pexels.com/{n}", "photographer": "P", "src": {"large2x": f"https://i/{n}.jpg"},
              "width": 1600, "height": 900} for n in (1, 2)]

    class Antwort:
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: {"photos": fotos})

    monkeypatch.setattr(images.requests, "get", lambda *a, **kw: Antwort())
    monkeypatch.setattr(images, "_download", lambda url: b"x")
    assert images.from_pexels("tempel", "k", "s").quelle_url.endswith("/1")
    assert images.from_pexels("tempel", "k", "s", {"https://pexels.com/1"}).quelle_url.endswith("/2")
    assert images.from_pexels("tempel", "k", "s", {"https://pexels.com/1", "https://pexels.com/2"}).quelle_url.endswith("/1")


def _pexels(monkeypatch, ctx, daten):
    from news_radar import images

    class Antwort:
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: {"photos": [{"url": "https://pexels.com/1", "photographer": "P", "width": 1600,
                                                 "height": 900, "src": {"large2x": "https://i/1.jpg"}}]})

    ctx.settings.pexels_key = "k"
    monkeypatch.setattr(images.requests, "get", lambda *a, **kw: Antwort())
    monkeypatch.setattr(images, "_download", lambda url: daten)


def test_stockfoto_ist_als_symbolfoto_erkennbar_und_behauptet_nichts(ctx, monkeypatch):
    _pexels(monkeypatch, ctx, _png())
    bild, _ = media.besorgen(ctx, STORY, {**FELDER, "bild_alt": "Priester vor dem Tempel in Hamm"}, "s1",
                             kategorie_label="Community")
    assert bild.image.credit == bild.attribution == "Symbolfoto: P / Pexels"
    assert bild.felder["alt"] == "Symbolbild zum Thema: Tempelfest in Hamm"


def test_heikles_thema_bekommt_kein_fremdes_foto(ctx, monkeypatch):
    _pexels(monkeypatch, ctx, _png())
    bild, versucht = media.besorgen(ctx, STORY, {**FELDER, "titel": "Messerangriff am Tempel in Hamm"}, "s1",
                                    kategorie_label="Community")
    assert bild.image.origin == "karte" and {"archiv", "stock", "pool"} <= set(versucht)


@pytest.mark.parametrize("daten", [b"<html>Fehler</html>", b""])
def test_kaputtes_stockfoto_haelt_die_story_nicht_an(ctx, monkeypatch, daten):
    _pexels(monkeypatch, ctx, daten)
    bild, versucht = media.besorgen(ctx, STORY, FELDER, "s1", kategorie_label="Community")
    assert bild.image.origin == "karte" and "stock" in versucht


def test_alt_text_des_pressebilds_behauptet_keinen_inhalt(ctx, monkeypatch):
    from news_radar import lizenz, net

    class Got:
        content = _png()

    monkeypatch.setattr(net, "safe_get", lambda url, **kw: Got())
    mit = Source(name="STM", type="rss", bild_nutzen=True, betreiber="STM", vertrag="Mail")
    # ohne SEO-Aufruf (Budget) stand bisher der Titel als Alt-Text da, den die Lizenzprüfung ablehnt
    bild, _ = media.besorgen(ctx, STORY, {**FELDER, "bild_alt": FELDER["titel"]}, "s1", kategorie_label="Community",
                             quelle=mit, quelle_bild="https://stm.example/bild.jpg")
    assert bild.felder["alt"] == "Pressebild zum Thema: Tempelfest in Hamm"
    assert lizenz.alt_fehler(bild.felder["alt"], FELDER["titel"]) == ""


def test_stock_sucht_ein_zweites_mal_mit_einfachem_begriff(monkeypatch, ctx):
    """Der Begriff aus dem Text findet nichts: ein fester Begriff zum Thema statt gleich der Bildkarte."""
    from news_radar import images, prompts

    gefragt = []
    monkeypatch.setattr(ctx.settings, "pexels_key", "k")
    monkeypatch.setattr(images, "from_pexels", lambda begriff, *a: gefragt.append(begriff))
    assert media._stock(ctx, "arangetram hamm", "s", "bharatanatyam") is None
    assert gefragt == ["arangetram hamm", "bharatanatyam dance"]
    assert set(prompts.thema_slugs()) - set(media.STOCK_SUCHE) <= {"diaspora-stadt", "behoerde-deutschland", "bahnhof-ankunft"}


def test_hochformat_behaelt_den_kopf():
    from news_radar import images

    bild = Image.new("RGB", (900, 1600), "blue")
    bild.paste("red", (300, 300, 600, 600))  # Kopf im oberen Drittel
    breite, hoehe = images.SIZE
    fertig = images.zuschneiden(bild)
    assert fertig.size == (breite, hoehe) and fertig.getpixel((breite // 2, 100)) == (255, 0, 0)
