#!/usr/bin/env python3
"""Marken-Kit für die Kanäle: Profil- und Titelbilder, Favicon und App-Icons aus den Dateien der Website.

Maßgeblich ist das Favicon der Website (Luis, 14.12.2026: „Jedes Symbol passt zu jeder App und stimmt überall
überein“): `wordpress/themes/tamil/assets/img/favicon.svg` (Tamil-Rot #B52224, weißes „t.“), dazu
`apple-touch-icon.png`, `icon-32/192/512.png` und die Wortmarke. Nichts wird neu gezeichnet:

- Die Icons der Website werden Byte für Byte übernommen; fehlende Größen (16, 48) rendert Chromium aus favicon.svg.
- Die runden Profilbilder (Instagram, Facebook, WhatsApp) und das maskierbare App-Icon zeigen dieselben Pfade aus
  favicon.svg, nur kleiner und mittig gesetzt, damit das „t.“ im Kreis liegt (Chromium rendert das SVG in Zielgröße,
  nichts wird hochgerechnet).
- Das Facebook-Titelbild zeigt die weiße Wortmarke auf Tamil-Rot. Sie entsteht wie `wortmarke-weiss.png` im Theme
  (`design/inhalte/wortmarke_bauen.py`: nur die Farbe ersetzt, Alpha unverändert), aber aus der großen Quelle
  `design/inhalte/logo-wortmarke.png` verkleinert, weil die Theme-Datei (533 px) für 1640 px zu klein ist.

    python tools/marke_kit.py                       # nach data/marke-kit/ (nicht eingecheckt)
    python tools/marke_kit.py --out /pfad/zum/ordner
    python tools/marke_kit.py --cockpit             # zusätzlich news_radar/web/static/icon-maskable-512.png

Braucht Node mit Playwright und Chromium (`require('playwright')`). Schreibt README.md (welche Datei in welche App),
kit.html (Übersicht) und kontaktbogen.png (Bildschirmfoto der Übersicht).
"""

from __future__ import annotations

import argparse
import base64
import importlib.util
import io
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

WURZEL = Path(__file__).resolve().parents[1]
THEME_IMG = WURZEL / "wordpress" / "themes" / "tamil" / "assets" / "img"
FAVICON_SVG = THEME_IMG / "favicon.svg"
WORTMARKE_QUELLE = WURZEL / "design" / "inhalte" / "logo-wortmarke.png"
COCKPIT_STATIC = WURZEL / "news_radar" / "web" / "static"
STANDARD_AUSGABE = WURZEL / "data" / "marke-kit"

ROT = "#B52224"
ROT_RGB = (0xB5, 0x22, 0x24)

# Kreis-sicher: Der Umkreis des „t.“ (um die Mitte seines Rahmens) nimmt diesen Anteil des Bildradius ein. Instagram,
# Facebook und WhatsApp schneiden das Profilbild auf den Innenkreis; maskierbare Icons garantieren nur einen Kreis
# mit 80 % des Radius (W3C, „safe zone“). 0,66 lässt in beiden Fällen Luft.
KREIS_ANTEIL = 0.66

# Facebook-Titelbild: Desktop zeigt 1640 × 624 ganz (820 × 312 bei 2x), das Handy schneidet oben und unten auf etwa
# 400 px Höhe und an den Seiten auf 16 : 9 (1110 px Breite). Die Wortmarke bleibt in beiden Ausschnitten.
TITEL_GROESSE = (1640, 624)
TITEL_SICHER = (1110, 400)  # mittig
TITEL_MARKE_BREITE = 760

# (Datei, Breite, Höhe, Art, App, Hinweis)
PROFILE = [
    (
        "instagram-profilbild-1080.png",
        1080,
        "Instagram",
        "Profilbild (Bearbeiten > Bild ändern). Instagram zeigt es rund.",
    ),
    ("facebook-profilbild-720.png", 720, "Facebook", "Profilbild der Seite. Facebook zeigt es rund."),
    ("whatsapp-kanal-640.png", 640, "WhatsApp-Kanal", "Kanalbild (Kanalinfo > Bild). WhatsApp zeigt es rund."),
    ("icon-maskable-512.png", 512, "App/PWA", "Maskierbares App-Icon (Manifest, purpose „maskable“)."),
]
ICONS_THEME = [  # Byte für Byte aus dem Theme
    ("favicon.svg", "favicon.svg", None, "Website/Browser", "Favicon als Vektor (rel=icon, type=image/svg+xml)."),
    ("icon-32.png", "icon-32.png", 32, "Website/Browser", "Favicon 32 × 32 (rel=icon)."),
    ("apple-touch-icon.png", "apple-touch-icon-180.png", 180, "iPhone/iPad", "Home-Bildschirm (rel=apple-touch-icon)."),
    ("icon-192.png", "icon-192.png", 192, "Android/PWA", "App-Icon 192 (Manifest, purpose „any“)."),
    ("icon-512.png", "icon-512.png", 512, "Android/PWA", "App-Icon 512 (Manifest, purpose „any“)."),
]
ICONS_GERENDERT = [  # aus favicon.svg in Zielgröße
    ("icon-16.png", 16, "Website/Browser", "Favicon 16 × 16 (Tabs, Lesezeichen)."),
    ("icon-48.png", 48, "Website/Windows", "Favicon 48 × 48 (Windows, Suchergebnisse)."),
]

_HINTERGRUND = re.compile(r'<rect width="32" height="32" fill="#B52224"\s*/>', re.IGNORECASE)

_NODE = r"""
const {chromium} = require('playwright');
let roh = '';
process.stdin.on('data', c => roh += c).on('end', async () => {
  const auftraege = JSON.parse(roh);
  const browser = await chromium.launch();
  const aus = [];
  try {
    for (const a of auftraege) {
      const seite = await browser.newPage({viewport: {width: a.w, height: a.h}, deviceScaleFactor: 1});
      if (a.url) {
        await seite.goto(a.url, {waitUntil: 'load'});
        aus.push((await seite.screenshot({fullPage: true})).toString('base64'));
      } else {
        await seite.setContent('<!doctype html><html><body style="margin:0;background:transparent">' + a.html +
                               '</body></html>');
        aus.push((await seite.screenshot({omitBackground: true,
                                          clip: {x: 0, y: 0, width: a.w, height: a.h}})).toString('base64'));
      }
      await seite.close();
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(aus));
});
"""


class KeinChromium(RuntimeError):
    """Node, Playwright oder Chromium fehlt."""


def chromium_rendern(auftraege: list[dict]) -> list[Image.Image]:
    """Rendert SVG/HTML-Schnipsel ({html, w, h}) oder Seiten ({url, w, h}) mit Chromium, liefert RGBA-Bilder."""
    if not shutil.which("node"):
        raise KeinChromium("node fehlt")
    lauf = subprocess.run(
        ["node", "-e", _NODE],
        input=json.dumps(auftraege),
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
        cwd=WURZEL,
    )
    if lauf.returncode != 0:
        raise KeinChromium(lauf.stderr.strip()[-400:] or "Chromium-Aufruf fehlgeschlagen")
    return [Image.open(io.BytesIO(base64.b64decode(b))).convert("RGBA") for b in json.loads(lauf.stdout)]


def svg_teile(svg: str) -> tuple[str, str]:
    """(Hintergrund, Zeichen) aus favicon.svg: das rote Quadrat und die weißen Pfade des „t.“, unverändert."""
    treffer = _HINTERGRUND.search(svg)
    if not treffer:
        raise ValueError("favicon.svg: rotes Grundquadrat nicht gefunden – hat sich die Datei geändert?")
    innen = svg[svg.index(">", svg.index("<svg")) + 1 : svg.rindex("</svg>")]
    zeichen = innen.replace(treffer.group(0), "", 1).strip()
    return treffer.group(0), zeichen


def _svg(viewbox: tuple[float, float, float, float], breite: int, hoehe: int, inhalt: str) -> str:
    x, y, w, h = viewbox
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.4f} {y:.4f} {w:.4f} {h:.4f}" width="{breite}" '
        f'height="{hoehe}" style="display:block" shape-rendering="geometricPrecision">{inhalt}</svg>'
    )


def zeichen_rahmen(zeichen: str) -> tuple[float, float, float, float]:
    """Rahmen des „t.“ in SVG-Einheiten (links, oben, rechts, unten), gemessen an einem Render mit 128 px je Einheit."""
    skala = 128
    (bild,) = chromium_rendern(
        [{"html": _svg((0, 0, 32, 32), 32 * skala, 32 * skala, zeichen), "w": 32 * skala, "h": 32 * skala}]
    )
    l, o, r, u = bild.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    return l / skala, o / skala, r / skala, u / skala


def kreis_svg(zeichen: str, rahmen: tuple[float, float, float, float], groesse: int) -> str:
    """Rotes Quadrat, „t.“ mittig; der Umkreis seines Rahmens ist KREIS_ANTEIL des halben Bildes."""
    l, o, r, u = rahmen
    mx, my = (l + r) / 2, (o + u) / 2
    umkreis = math.hypot(r - l, u - o) / 2
    seite = umkreis / KREIS_ANTEIL * 2  # Bildseite in SVG-Einheiten
    vb = (mx - seite / 2, my - seite / 2, seite, seite)
    grund = f'<rect x="{vb[0]:.4f}" y="{vb[1]:.4f}" width="{seite:.4f}" height="{seite:.4f}" fill="{ROT}"/>'
    return _svg(vb, groesse, groesse, grund + zeichen)


def _wortmarke_bauen_modul():
    spec = importlib.util.spec_from_file_location(
        "wortmarke_bauen", WURZEL / "design" / "inhalte" / "wortmarke_bauen.py"
    )
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def wortmarke_weiss(breite: int) -> Image.Image:
    """Weiße Wortmarke wie im Theme (gleiche Umfärbung, gleiche Verkleinerung), in der gewünschten Breite."""
    bau = _wortmarke_bauen_modul()
    gross = Image.open(WORTMARKE_QUELLE).convert("RGBA")
    weiss = bau.gefaerbt(gross, "weiss")
    hoehe = round(gross.height * breite / gross.width)
    return bau.verkleinert(weiss, hoehe)


def titelbild() -> Image.Image:
    breite, hoehe = TITEL_GROESSE
    bild = Image.new("RGBA", TITEL_GROESSE, ROT_RGB + (255,))
    marke = wortmarke_weiss(TITEL_MARKE_BREITE)
    bild.alpha_composite(marke, ((breite - marke.width) // 2, (hoehe - marke.height) // 2))
    return bild.convert("RGB")


def _png(bild: Image.Image, pfad: Path) -> None:
    if bild.mode == "RGBA" and bild.getchannel("A").getextrema() == (255, 255):
        bild = bild.convert("RGB")
    bild.save(pfad, optimize=True)


def _kit_html(eintraege: list[dict]) -> str:
    karten = []
    for e in eintraege:
        rund = e["rund"]
        anzeige_b = (
            (1200 if e["w"] > 1200 else min(e["w"], 360 if e["w"] > 1000 else 240)) if e["w"] >= 64 else e["w"] * 4
        )
        anzeige_h = round(anzeige_b * e["h"] / e["w"])
        bild = (
            f'<img src="{e["datei"]}" width="{anzeige_b}" height="{anzeige_h}" alt="" '
            f'style="image-rendering:{"pixelated" if e["w"] < 64 else "auto"}">'
        )
        vorschau = ""
        if rund:
            vorschau = (
                f'<img class="rund" src="{e["datei"]}" width="{anzeige_b}" height="{anzeige_h}" alt="">'
                if e["w"] >= 64
                else ""
            )
        if e["datei"].startswith("facebook-titelbild"):
            sb, sh = TITEL_SICHER
            f = anzeige_b / e["w"]
            vorschau = (
                f'<div class="titel" style="width:{anzeige_b}px;height:{anzeige_h}px">{bild}'
                f'<span style="left:{(e["w"] - sb) / 2 * f:.1f}px;top:{(e["h"] - sh) / 2 * f:.1f}px;'
                f'width:{sb * f:.1f}px;height:{sh * f:.1f}px"></span></div>'
            )
            bild = ""
        grund = ' style="background:#B52224"' if "weiss" in e["datei"] else ""
        karten.append(
            f'<figure class="{"breit" if e["w"] > 1200 else ""}"><div class="bilder"{grund}>{bild}{vorschau}</div>'
            f"<figcaption><b>{e['datei']}</b><br>{e['w']} × {e['h']} px · {e['app']}<br>"
            f"<small>{e['hinweis']}</small></figcaption></figure>"
        )
    return (
        '<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Marken-Kit tamil.de</title><style>'
        "body{margin:0;padding:40px;font:15px/1.4 system-ui,sans-serif;color:#000;background:#fff}"
        "h1{font-size:26px;margin:0 0 4px}p{margin:0 0 28px;color:#333}"
        "main{display:flex;flex-wrap:wrap;gap:28px;align-items:flex-start;width:1400px}"
        "figure{margin:0;padding:16px;border:1px solid #ddd;border-radius:10px}figure.breit{width:100%}"
        ".bilder{display:flex;gap:16px;align-items:center;background:repeating-conic-gradient(#eee 0 25%,#fff 0 50%)"
        " 0 0/16px 16px;padding:12px;border-radius:6px}"
        ".rund{border-radius:50%}figcaption{margin-top:10px}small{color:#444}"
        ".titel{position:relative}.titel img{display:block;width:100%;height:100%}"
        ".titel span{position:absolute;outline:2px dashed #fff;outline-offset:-2px}"
        "</style></head><body><h1>Marken-Kit tamil.de</h1>"
        "<p>Alles aus favicon.svg und der Wortmarke der Website abgeleitet. Rechts neben runden Bildern: so schneidet "
        "die App. Gestrichelt im Titelbild: sicherer Bereich für das Handy.</p><main>"
        + "".join(karten)
        + "</main></body></html>"
    )


def _readme(eintraege: list[dict]) -> str:
    zeilen = [
        "# Marken-Kit tamil.de",
        "",
        "Erzeugt von `tools/marke_kit.py` aus den Dateien der Website (`wordpress/themes/tamil/assets/img/`):",
        "`favicon.svg` (Tamil-Rot #B52224, weißes „t.“) und die Wortmarke. Nichts ist neu gezeichnet.",
        "",
        "| Datei | Maße | App | Wohin |",
        "|---|---|---|---|",
    ]
    for e in eintraege:
        zeilen.append(f"| `{e['datei']}` | {e['w']} × {e['h']} | {e['app']} | {e['hinweis']} |")
    zeilen += [
        "",
        "Runde Bilder: Das „t.“ liegt mittig mit Rand, die Apps schneiden auf den Kreis, nichts wird angeschnitten.",
        f"Facebook-Titelbild: Wortmarke mittig im sicheren Bereich {TITEL_SICHER[0]} × {TITEL_SICHER[1]}, "
        "Desktop zeigt das ganze Bild, das Handy schneidet oben, unten und an den Seiten.",
        "",
        "Übersicht: `kit.html` (im Browser öffnen) und `kontaktbogen.png`.",
        "",
    ]
    return "\n".join(zeilen)


def bauen(ausgabe: Path, cockpit: bool = False) -> list[dict]:
    ausgabe.mkdir(parents=True, exist_ok=True)
    svg = FAVICON_SVG.read_text(encoding="utf-8")
    _, zeichen = svg_teile(svg)
    rahmen = zeichen_rahmen(zeichen)

    auftraege = [{"html": kreis_svg(zeichen, rahmen, g), "w": g, "h": g} for _, g, _, _ in PROFILE]
    voll = svg.replace("<svg ", '<svg width="{g}" height="{g}" style="display:block" ', 1)
    auftraege += [{"html": voll.replace("{g}", str(g)), "w": g, "h": g} for _, g, _, _ in ICONS_GERENDERT]
    bilder = chromium_rendern(auftraege)

    eintraege = []
    for (datei, g, app, hinweis), bild in zip(PROFILE, bilder[: len(PROFILE)]):
        _png(bild, ausgabe / datei)
        eintraege.append({"datei": datei, "w": g, "h": g, "app": app, "hinweis": hinweis, "rund": True})
    titel = titelbild()
    _png(titel, ausgabe / "facebook-titelbild-1640x624.png")
    eintraege.insert(
        2,
        {
            "datei": "facebook-titelbild-1640x624.png",
            "w": TITEL_GROESSE[0],
            "h": TITEL_GROESSE[1],
            "app": "Facebook",
            "hinweis": "Titelbild der Seite (Desktop ganz, Handy mittig beschnitten).",
            "rund": False,
        },
    )
    for quelle, datei, g, app, hinweis in ICONS_THEME:
        shutil.copyfile(THEME_IMG / quelle, ausgabe / datei)
        eintraege.append({"datei": datei, "w": g or 32, "h": g or 32, "app": app, "hinweis": hinweis, "rund": False})
    klein = {}
    for (datei, g, app, hinweis), bild in zip(ICONS_GERENDERT, bilder[len(PROFILE) :]):
        _png(bild, ausgabe / datei)
        klein[g] = bild.convert("RGB")
        eintraege.append({"datei": datei, "w": g, "h": g, "app": app, "hinweis": hinweis, "rund": False})
    klein[32] = Image.open(THEME_IMG / "icon-32.png").convert("RGB")
    # Pillow lässt Größen über dem ersten Bild weg: deshalb 48 zuerst, 16 und 32 als eigene Bilder dazu
    klein[48].save(ausgabe / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=[klein[16], klein[32]])
    eintraege.append(
        {
            "datei": "favicon.ico",
            "w": 48,
            "h": 48,
            "app": "ältere Browser",
            "hinweis": "Favicon mit 16, 32 und 48 px (/favicon.ico im Wurzelverzeichnis).",
            "rund": False,
        }
    )
    for name in ("wortmarke.png", "wortmarke-weiss.png"):
        shutil.copyfile(THEME_IMG / name, ausgabe / name)
        with Image.open(THEME_IMG / name) as m:
            w, h = m.size
        eintraege.append(
            {
                "datei": name,
                "w": w,
                "h": h,
                "app": "Vorlagen",
                "hinweis": "Wortmarke "
                + ("rot, für weißen Grund." if name == "wortmarke.png" else "weiß, für Rot oder Schwarz."),
                "rund": False,
            }
        )

    (ausgabe / "README.md").write_text(_readme(eintraege), encoding="utf-8")
    (ausgabe / "kit.html").write_text(_kit_html(eintraege), encoding="utf-8")
    (bogen,) = chromium_rendern([{"url": (ausgabe / "kit.html").resolve().as_uri(), "w": 1480, "h": 900}])
    bogen.convert("RGB").save(ausgabe / "kontaktbogen.png", optimize=True)
    if cockpit:
        shutil.copyfile(ausgabe / "icon-maskable-512.png", COCKPIT_STATIC / "icon-maskable-512.png")
    return eintraege


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, default=STANDARD_AUSGABE, help="Zielordner (Standard: data/marke-kit/)")
    p.add_argument("--cockpit", action="store_true", help="maskierbares Icon auch ins Cockpit legen")
    args = p.parse_args(argv)
    try:
        eintraege = bauen(args.out, cockpit=args.cockpit)
    except KeinChromium as fehler:
        print(f"Chromium nicht verfügbar: {fehler}", file=sys.stderr)
        return 2
    for e in eintraege:
        print(f"{e['datei']:34} {e['w']:>5} × {e['h']:<5} {e['app']}")
    print(f"→ {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
