"""Farben im Backend seit 8.12.2026 (Luis, `docs/entscheidungen.md`; Übergabe Abschnitt 0b): einzige Markenfarbe ist
Tamil-Rot #B52224, dazu Schwarz und Weiß. Das Cockpit, die Bildkarte des Radars, die Social-Bilder und die
Admin-Ansicht des Plugins `tamil-radar` zeigen weder Weinrot (Titan #660000, Impact #B30000, #520000) noch die älteren
Farben (Navy #0e1226, #c8102e, der Sand-Look mit seinen Rubrikfarben). Vorbild: `tests/test_farben.py` (Theme)."""

import pathlib
import re

from PIL import Image

WURZEL = pathlib.Path(__file__).resolve().parents[1]
WEB = WURZEL / "news_radar" / "web"

# Weinrot (auch als rgb()-Tupel), alte Plugin-Farben, Sand-Look (Grund, Tinte, altes Rot, Rubrikfarben)
WEINROT = r"660000|520000|B30000|\b102[ ,]+0[ ,]+0\b|\b82[ ,]+0[ ,]+0\b|\b179[ ,]+0[ ,]+0\b"
AELTER = r"0e1226|c8102e|\b200[ ,]+16[ ,]+46\b"
SAND = (r"FDF9F5|FFFDFB|F8EFE4|F2E6D9|E5DCD5|332924|655851|72665F|B5282A|921A1D|FFEAE8|8A57AE|DA8A11|3D8E53|C96736|"
        r"346AAC|0D9298|C65085|\b248[ ,]+239[ ,]+228\b|\b242[ ,]+230[ ,]+217\b|\b51[ ,]+41[ ,]+36\b|"
        r"\b101[ ,]+88[ ,]+81\b|\b181[ ,]+40[ ,]+42\b|\b255[ ,]+253[ ,]+251\b")
ALT = re.compile(f"{WEINROT}|{AELTER}|{SAND}", re.I)


def _dateien():
    yield WEB / "static" / "app.css"
    yield WEB / "views.py"
    yield from sorted((WEB / "templates").glob("*.html"))
    yield WURZEL / "wordpress" / "plugins" / "tamil-radar" / "assets" / "admin.css"


def test_keine_alten_farben_im_backend():
    treffer = []
    for datei in _dateien():
        for nr, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), 1):
            if ALT.search(zeile):
                treffer.append(f"{datei.relative_to(WURZEL)}:{nr}: {zeile.strip()[:120]}")
    assert not treffer, "\n".join(treffer)


def test_cockpit_tamil_rot_und_theme_color():
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    assert re.search(r"--rot:\s*#B52224", css, re.I)
    basis = (WEB / "templates" / "base.html").read_text(encoding="utf-8")
    assert re.search(r'name="theme-color" content="#FFFFFF"', basis, re.I)
    views = (WEB / "views.py").read_text(encoding="utf-8")
    assert '"theme_color": "#B52224"' in views and '"background_color": "#FFFFFF"' in views


def test_cockpit_zeigt_die_wortmarke_der_website():
    """Logo im Cockpit ist die rote Wortmarke aus dem Theme (kopiert, nicht nachgezeichnet) auf hellem Grund. Das
    App-Icon bleibt vorerst (offene Frage an Luis, Übergabe Abschnitt 0a)."""
    theme = WURZEL / "wordpress" / "themes" / "tamil" / "assets" / "img"
    for name in ("wortmarke.webp", "wortmarke-2x.webp"):
        assert (WEB / "static" / name).read_bytes() == (theme / name).read_bytes(), name
    with Image.open(WEB / "static" / "wortmarke.webp") as marke:
        assert marke.size == (252, 68)
    for vorlage in ("base.html", "login.html"):
        html = (WEB / "templates" / vorlage).read_text(encoding="utf-8")
        assert 'src="/static/wortmarke.webp"' in html and "wortmarke-2x.webp 2x" in html and 'alt="tamil.de"' in html
