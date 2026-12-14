"""Ein Symbol für alle Apps (Luis, 14.12.2026): Cockpit-Icons und Marken-Kit (`tools/marke_kit.py`) stammen aus
favicon.svg und den Icons der Website (`wordpress/themes/tamil/assets/img/`), Tamil-Rot #B52224 mit weißem „t.“.

Die Kit-Tests rendern mit Chromium (Node + Playwright) und werden ohne Chromium übersprungen."""

import importlib.util
import json
import math
import pathlib
import shutil
import subprocess

import pytest
from PIL import Image, ImageChops

WURZEL = pathlib.Path(__file__).resolve().parents[1]
THEME = WURZEL / "wordpress" / "themes" / "tamil" / "assets" / "img"
STATIC = WURZEL / "news_radar" / "web" / "static"
ROT = (181, 34, 36)
ALTE_TOENE = [(176, 30, 44), (102, 0, 0), (179, 0, 0), (82, 0, 0), (200, 16, 46), (14, 18, 38), (212, 175, 55)]

spec = importlib.util.spec_from_file_location("marke_kit", WURZEL / "tools" / "marke_kit.py")
marke_kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(marke_kit)


def _nah(px, farbe, toleranz=12):
    return sum(abs(a - b) for a, b in zip(px[:3], farbe)) <= toleranz


def _flaeche(bild, farbe):
    return sum(n for n, px in bild.convert("RGB").getcolors(1 << 22) if _nah(px, farbe))


def _zeichen(bild):
    """Maske der weißen Pixel (das „t.“ bzw. die Wortmarke)."""
    return bild.convert("L").point(lambda v: 255 if v > 200 else 0)


def _kreis_sicher(bild, anteil):
    """Alle weißen Pixel liegen im Kreis mit `anteil` des halben Bildes um die Mitte."""
    maske = _zeichen(bild)
    w, h = maske.size
    r = anteil * w / 2
    daten = maske.load()
    return all(math.hypot(x + 0.5 - w / 2, y + 0.5 - h / 2) <= r for y in range(h) for x in range(w) if daten[x, y])


def _form(bild, groesse=64):
    maske = _zeichen(bild)
    return maske.crop(maske.getbbox()).resize((groesse, groesse), Image.LANCZOS)


# --- Cockpit -------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["favicon.svg", "icon-32.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png"])
def test_cockpit_icons_byte_gleich_mit_dem_theme(name):
    assert (STATIC / name).read_bytes() == (THEME / name).read_bytes(), name


def test_cockpit_maskierbar_rot_mit_sicherheitsrand():
    with Image.open(STATIC / "icon-maskable-512.png") as roh:
        assert roh.size == (512, 512)
        bild = roh.convert("RGB")
    for p in ((0, 0), (511, 0), (0, 511), (511, 511), (256, 20), (20, 256)):
        assert _nah(bild.getpixel(p), ROT, 3), p
    assert _kreis_sicher(bild, 0.8)  # W3C: sicher ist der Kreis mit 80 % des Radius
    assert _flaeche(bild, (255, 255, 255)) > 10000
    for alt in ALTE_TOENE:
        assert _flaeche(bild, alt) < 50, alt
    # dasselbe „t.“ wie im App-Icon der Website
    with Image.open(STATIC / "icon-512.png") as theme:
        diff = ImageChops.difference(_form(bild), _form(theme))
    assert sum(diff.get_flattened_data()) / (64 * 64) < 12


def test_base_html_verlinkt_die_icons_der_website():
    html = (WURZEL / "news_radar" / "web" / "templates" / "base.html").read_text(encoding="utf-8")
    assert '<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">' in html
    assert '<link rel="icon" href="/static/icon-32.png" type="image/png" sizes="32x32">' in html
    assert '<link rel="apple-touch-icon" href="/static/apple-touch-icon.png" sizes="180x180">' in html
    assert '<link rel="manifest" href="/manifest.webmanifest">' in html
    login = (WURZEL / "news_radar" / "web" / "templates" / "login.html").read_text(encoding="utf-8")
    assert login.lstrip().startswith('{% extends "base.html" %}')  # Anmeldeseite hat denselben Kopf


def test_manifest_any_und_maskable(tmp_path, monkeypatch):
    from news_radar.config import load_settings
    from news_radar.web import create_app

    settings = load_settings()
    settings.data_dir = tmp_path
    settings.web_user, settings.web_password, settings.web_secret = "luis", "geheim", "s3cret"
    client = create_app(settings, testing=True).test_client()
    daten = json.loads(client.get("/manifest.webmanifest").data)
    icons = {(i["src"], i["sizes"], i["purpose"]) for i in daten["icons"]}
    assert icons == {
        ("/static/icon-192.png", "192x192", "any"),
        ("/static/icon-512.png", "512x512", "any"),
        ("/static/icon-maskable-512.png", "512x512", "maskable"),
    }
    for i in daten["icons"]:
        assert client.get(i["src"]).status_code == 200
    for pfad in ("/static/favicon.svg", "/static/icon-32.png", "/static/apple-touch-icon.png"):
        assert client.get(pfad).status_code == 200, pfad


# --- Marken-Kit ----------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    if (
        not shutil.which("node")
        or subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, check=False).returncode != 0
    ):
        pytest.skip("Node mit Playwright fehlt")
    ziel = tmp_path_factory.mktemp("marke-kit")
    try:
        marke_kit.bauen(ziel)
    except marke_kit.KeinChromium as fehler:
        pytest.skip(f"Chromium fehlt: {fehler}")
    return ziel


MASSE = {
    "instagram-profilbild-1080.png": (1080, 1080),
    "facebook-profilbild-720.png": (720, 720),
    "facebook-titelbild-1640x624.png": (1640, 624),
    "whatsapp-kanal-640.png": (640, 640),
    "icon-maskable-512.png": (512, 512),
    "icon-16.png": (16, 16),
    "icon-32.png": (32, 32),
    "icon-48.png": (48, 48),
    "apple-touch-icon-180.png": (180, 180),
    "icon-192.png": (192, 192),
    "icon-512.png": (512, 512),
}
RUND = [
    "instagram-profilbild-1080.png",
    "facebook-profilbild-720.png",
    "whatsapp-kanal-640.png",
    "icon-maskable-512.png",
]


def test_kit_vollstaendig_mit_massen(kit):
    for name, mass in MASSE.items():
        with Image.open(kit / name) as bild:
            assert bild.size == mass, name
    for name in (
        "favicon.svg",
        "favicon.ico",
        "README.md",
        "kit.html",
        "kontaktbogen.png",
        "wortmarke.png",
        "wortmarke-weiss.png",
    ):
        assert (kit / name).stat().st_size > 0, name
    readme = (kit / "README.md").read_text(encoding="utf-8")
    html = (kit / "kit.html").read_text(encoding="utf-8")
    for name in MASSE:
        assert f"`{name}`" in readme and f'src="{name}"' in html, name
    with Image.open(kit / "favicon.ico") as ico:
        assert {(16, 16), (32, 32), (48, 48)} <= set(ico.info["sizes"])


@pytest.mark.parametrize(
    "name", ["favicon.svg", "icon-32.png", "icon-192.png", "icon-512.png", "wortmarke.png", "wortmarke-weiss.png"]
)
def test_kit_uebernimmt_dateien_der_website(kit, name):
    assert (kit / name).read_bytes() == (THEME / name).read_bytes()
    assert (kit / "apple-touch-icon-180.png").read_bytes() == (THEME / "apple-touch-icon.png").read_bytes()


@pytest.mark.parametrize("name", RUND)
def test_kit_rund_kreis_sicher_und_tamil_rot(kit, name):
    with Image.open(kit / name) as roh:
        bild = roh.convert("RGB")
    w = bild.width
    for p in ((0, 0), (w - 1, 0), (0, w - 1), (w - 1, w - 1), (w // 2, 2), (2, w // 2)):
        assert _nah(bild.getpixel(p), ROT, 3), (name, p)
    assert _flaeche(bild, ROT) > 0.6 * w * w
    assert _kreis_sicher(bild, 0.7), name  # das „t.“ liegt im inneren Kreis
    for alt in ALTE_TOENE:
        assert _flaeche(bild, alt) < w * w / 5000, (name, alt)
    with Image.open(THEME / "icon-512.png") as theme:
        diff = ImageChops.difference(_form(bild), _form(theme))
    assert sum(diff.get_flattened_data()) / (64 * 64) < 12, name  # dieselbe Form wie das Favicon


@pytest.mark.parametrize("groesse", [16, 48])
def test_kit_kleine_favicons_wie_das_svg(kit, groesse):
    with Image.open(kit / f"icon-{groesse}.png") as roh:
        bild = roh.convert("RGB")
    assert _nah(bild.getpixel((0, 0)), ROT, 3)
    with Image.open(THEME / "icon-512.png") as theme:
        vergleich = theme.convert("RGB").resize((groesse, groesse), Image.LANCZOS)
    diff = ImageChops.difference(bild, vergleich).convert("L")
    assert sum(diff.get_flattened_data()) / groesse**2 < 25


def test_kit_titelbild_wortmarke_im_sicheren_bereich(kit):
    with Image.open(kit / "facebook-titelbild-1640x624.png") as roh:
        bild = roh.convert("RGB")
    for p in ((0, 0), (1639, 0), (0, 623), (1639, 623), (820, 30)):
        assert _nah(bild.getpixel(p), ROT, 3), p
    l, o, r, u = _zeichen(bild).getbbox()
    sb, sh = marke_kit.TITEL_SICHER
    assert (1640 - sb) / 2 <= l and r <= (1640 + sb) / 2 and (624 - sh) / 2 <= o and u <= (624 + sh) / 2
    assert sh / 2 <= (u - o) <= sh  # gut lesbar, nicht winzig
    for alt in ALTE_TOENE:
        assert _flaeche(bild, alt) < 200, alt
    # dieselbe Wortmarke wie wortmarke-weiss.png im Theme
    with Image.open(THEME / "wortmarke-weiss.png") as theme:
        a = theme.getchannel("A")
        ziel = a.crop(a.getbbox())
    marke = _zeichen(bild).crop((l, o, r, u)).resize(ziel.size, Image.LANCZOS)
    diff = ImageChops.difference(marke, ziel.point(lambda v: 255 if v > 128 else 0))
    assert sum(diff.get_flattened_data()) / (ziel.width * ziel.height) < 20
