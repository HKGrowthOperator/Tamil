"""Farben seit Theme 4.1.0 (Luis 8.12.2026): einzige Markenfarbe ist Tamil-Rot #B52224, dazu Schwarz und Weiß.
Titan Red #660000, sein dunkler Ton #520000 und Impact Red #B30000 kommen im Theme und in den Tokens nicht mehr vor,
auch nicht als rgb()-Schreibweise oder in einer Bilddatei (SVG). Die Wortmarke gibt es in Rot und in Weiß."""

import pathlib
import re

WURZEL = pathlib.Path(__file__).resolve().parents[1]
THEME = WURZEL / "wordpress" / "themes" / "tamil"
ALT = re.compile(r"#600\b|660000|520000|B30000|102[ ,]+0[ ,]+0\b|82[ ,]+0[ ,]+0\b|179[ ,]+0[ ,]+0\b", re.I)
TEXT = {".css", ".php", ".js", ".json", ".svg", ".html", ".txt", ".py", ".webmanifest", ".md"}


def _dateien():
    yield WURZEL / "design" / "tokens.css"
    # seit 4.3.0 auch das Website-Plugin tamil-site (Cookie-Hinweis, Werbe-Skizzen)
    for datei in sorted([*THEME.rglob("*"), *(WURZEL / "wordpress" / "plugins" / "tamil-site").rglob("*")]):
        if datei.is_file() and datei.suffix in TEXT:
            yield datei


def test_alte_rottoene_kommen_nicht_mehr_vor():
    treffer = []
    for datei in _dateien():
        for nr, zeile in enumerate(datei.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if ALT.search(zeile):
                treffer.append(f"{datei.relative_to(WURZEL)}:{nr}: {zeile.strip()[:120]}")
    assert not treffer, "\n".join(treffer)


def test_tamil_rot_ist_die_markenfarbe():
    tokens = (WURZEL / "design" / "tokens.css").read_text(encoding="utf-8")
    assert re.search(r"--tamil-color-accent:\s*#B52224", tokens, re.I) and re.search(r"--tamil-color-primary:\s*#B52224", tokens, re.I)
    assert "--titan" not in tokens
    import json
    palette = {f["slug"]: f["color"].upper() for f in json.loads((THEME / "theme.json").read_text(encoding="utf-8"))["settings"]["color"]["palette"]}
    assert palette.get("rot") == "#B52224" and "titan" not in palette and "titan-tief" not in palette, palette
    kopf = re.search(r"Version:\s*(\S+)", (THEME / "style.css").read_text(encoding="utf-8")).group(1)
    assert kopf == "4.4.0" and "'4.4.0'" in (THEME / "functions.php").read_text(encoding="utf-8")


def test_wortmarke_in_rot_und_weiss():
    from PIL import Image
    bilder = THEME / "assets" / "img"
    for name in ("wortmarke", "wortmarke-2x", "wortmarke-weiss", "wortmarke-weiss-2x"):
        assert (bilder / f"{name}.webp").exists(), name
    with Image.open(bilder / "wortmarke-weiss.png") as weiss:
        deckend = [p[:3] for p in weiss.convert("RGBA").get_flattened_data() if p[3] == 255]
        assert deckend and all(min(p) >= 250 for p in deckend), "die weiße Wortmarke ist nicht rein weiß"
    with Image.open(bilder / "wortmarke.png") as rot:
        deckend = [p[:3] for p in rot.convert("RGBA").get_flattened_data() if p[3] == 255]
        rote = [p for p in deckend if p[0] - p[1] > 40]
        # fast alle roten Punkte sind genau Tamil-Rot; das Verkleinern (Lanczos) lässt nur an Kanten Abweichung zu
        from collections import Counter
        ton, zahl = Counter(rote).most_common(1)[0]
        assert ton == (181, 34, 36) and zahl / len(rote) >= 0.85, (ton, zahl, len(rote))
        assert all(170 <= p[0] <= 205 and p[1] <= 45 and p[2] <= 45 for p in rote), sorted(set(rote))[:5]
    # im Kopf steht die weiße Fassung, im Fuß die rote
    kopf = (THEME / "template-parts" / "header" / "kopf.php").read_text(encoding="utf-8")
    logo = (THEME / "template-parts" / "header" / "logo.php").read_text(encoding="utf-8")
    assert kopf.count("'weiss'") >= 2 and "wortmarke-weiss" in logo
    assert "'weiss'" not in (THEME / "footer.php").read_text(encoding="utf-8")
