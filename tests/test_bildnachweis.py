"""Vollständige Bildnachweise (Übergabe 6b, 6e e): Originalmaße im Lizenz-Datensatz und als Meta für das Theme,
Kennzeichen „Symbolbild“, Meta-Schlüssel im Plugin tamil-radar angemeldet."""

import io
import re
from pathlib import Path

import pytest
from PIL import Image

from news_radar import bilder, images, lizenz, publisher
from news_radar.store import Store
from news_radar.workflow import repo, schema

WURZEL = Path(__file__).resolve().parents[1]


def _bild(groesse=(1600, 900), fmt="PNG", exif_drehung: int | None = None) -> bytes:
    import random

    rnd = random.Random(7)
    img = Image.new("RGB", groesse)
    img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(groesse[0] * groesse[1])])
    buf = io.BytesIO()
    if exif_drehung:
        ex = Image.Exif()
        ex[0x0112] = exif_drehung
        img.save(buf, "JPEG", exif=ex)
    else:
        img.save(buf, fmt)
    return buf.getvalue()


def test_migration_v14_originalmasse(tmp_path):
    assert schema.LATEST >= 14 and 14 in schema.MIGRATIONS
    with Store(tmp_path / "r.db") as store:
        spalten = {r[1]: r[2] for r in store.db.execute("PRAGMA table_info(assets)")}
    assert spalten["original_breite"] == "INTEGER" and spalten["original_hoehe"] == "INTEGER"


def test_asset_werte_masse_als_zahlen():
    w = repo.asset_werte(datei="a.jpg", herkunft="commons", original_breite="4000", original_hoehe=2500)
    assert w["original_breite"] == 4000 and w["original_hoehe"] == 2500
    leer = repo.asset_werte(datei="a.jpg", herkunft="karte")
    assert leer["original_breite"] is None and leer["original_hoehe"] is None
    assert repo.asset_werte(datei="a.jpg", herkunft="x", original_breite="kaputt")["original_breite"] is None


def test_featured_image_masse_je_weg(tmp_path):
    karte = images.branded_card("Tempelfest", "Community", "k")
    assert (karte.breite, karte.hoehe) == (1200, 675)
    up = images.from_upload(_bild((900, 1400)), "u")
    assert (up.breite, up.hoehe) == (900, 1400)
    gedreht = images.from_upload(_bild((1400, 900), exif_drehung=6), "g")  # EXIF 90°: hochkant
    assert (gedreht.breite, gedreht.hoehe) == (900, 1400)
    pool = bilder.BildPool(tmp_path / "pool")
    pool.add("tempelfest", images.FeaturedImage(_bild((1024, 576), "JPEG"), "x.jpg", "image/jpeg", "c", "ki"), "p")
    gewaehlt = pool.pick("tempelfest", "s")
    assert (gewaehlt.breite, gewaehlt.hoehe) == (1024, 576)


def test_datensatz_uebernimmt_masse(tmp_path):
    karte = lizenz.datensatz(images.branded_card("T", "News", "k"), titel="T")
    assert karte["original_breite"] == 1200 and karte["original_hoehe"] == 675
    stock = images.FeaturedImage(b"x", "s.jpg", "image/jpeg", "Foto: Ana / Pexels", "pexels", urheber="Ana",
                                 breite=5000, hoehe=3333)
    assert lizenz.datensatz(stock)["original_breite"] == 5000
    ohne = lizenz.datensatz(images.FeaturedImage(b"x", "u.jpg", "image/jpeg", "", "upload"))
    assert "original_breite" not in ohne  # nichts erfunden
    with Store(tmp_path / "r.db") as store:
        aid = lizenz.anlegen(store, datei="k.jpg", daten=b"k", felder=karte)
        row = store.db.execute("SELECT original_breite, original_hoehe FROM assets WHERE id = ?", (aid,)).fetchone()
    assert tuple(row) == (1200, 675)


def test_stock_masse_aus_der_api(monkeypatch):
    class Antwort:
        def __init__(self, data=None, content=b""):
            self._data, self.content = data, content

        def json(self):
            return self._data

        def raise_for_status(self):
            pass

    def get(url, **kw):
        if "pexels.com/v1/search" in url:
            return Antwort({"photos": [{"photographer": "Ana", "url": "https://www.pexels.com/photo/1/", "width": 6000,
                                        "height": 4000, "src": {"large2x": "https://images.pexels.com/1.jpg"}}]})
        if "unsplash.com/search" in url:
            return Antwort({"results": [{"user": {"name": "Bo"}, "width": 3000, "height": 2000,
                                         "links": {"download_location": "https://dl", "html": "https://unsplash.com/p/1"},
                                         "urls": {"regular": "https://images.unsplash.com/1.jpg"}}]})
        return Antwort(content=b"bild")

    monkeypatch.setattr(images.requests, "get", get)
    p = images.from_pexels("tempel", "k", "s")
    u = images.from_unsplash("tempel", "k", "s")
    assert (p.breite, p.hoehe) == (6000, 4000) and (u.breite, u.hoehe) == (3000, 2000)


def test_gemini_masse_der_antwort(tmp_path, monkeypatch):
    import base64

    from news_radar.config import load_settings

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    s = load_settings()
    roh = base64.b64encode(_bild((1376, 768))).decode()
    antwort = {"status": "completed", "outputs": [{"type": "image", "mime_type": "image/png", "data": roh}]}
    img = bilder.from_gemini("Temple at dusk", s, "s", transport=lambda h, b: (200, antwort))
    assert img is not None and (img.breite, img.hoehe) == (1376, 768)


@pytest.mark.parametrize("asset,symbol", [
    ({"herkunft": "ki", "lizenz_kuerzel": "ki-symbolbild"}, 1),
    ({"herkunft": "pool", "lizenz_kuerzel": "ki-symbolbild"}, 1),
    ({"herkunft": "upload", "lizenz_kuerzel": "ki-symbolbild"}, 1),
    ({"herkunft": "commons", "lizenz_kuerzel": "cc-by-sa-4.0"}, 0),
    ({"herkunft": "karte", "lizenz_kuerzel": "tamil-grafik"}, 0),
])
def test_lizenz_meta_symbolbild_und_masse(asset, symbol):
    meta = publisher.lizenz_meta({**asset, "original_breite": 4000, "original_hoehe": 2500})
    assert meta["bild_symbolbild"] == symbol and meta["bild_breite"] == 4000 and meta["bild_hoehe"] == 2500
    rm = publisher.radar_meta({"uid": "x", **meta})
    assert rm["bild_breite"] == 4000 and rm["bild_hoehe"] == 2500
    assert ("bild_symbolbild" in rm) == bool(symbol)  # 0 wird nicht gesendet (wie andere leere Felder)


def test_lizenz_meta_ohne_masse():
    meta = publisher.lizenz_meta({"herkunft": "karte", "lizenz_kuerzel": "tamil-grafik"})
    assert meta["bild_breite"] == 0 and meta["bild_hoehe"] == 0
    assert "bild_breite" not in publisher.radar_meta({"uid": "x", **meta})


def test_plugin_meldet_alle_meta_schluessel_an():
    php = (WURZEL / "wordpress/plugins/tamil-radar/includes/meta.php").read_text(encoding="utf-8")
    schluessel = dict(re.findall(r"'(\w+)'\s*=>\s*'(\w+)'", php.split("function tamil_radar_meta_keys")[1].split("}")[0]))
    for _, key in publisher.META_FIELDS:
        assert key in schluessel, key
    assert schluessel["bild_symbolbild"] == "int"
    assert schluessel["bild_breite"] == "id" and schluessel["bild_hoehe"] == "id"
