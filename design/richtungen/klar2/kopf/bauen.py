#!/usr/bin/env python3
"""Baut die Kopf-Vorschau: index.html (relativ, Schriften und Bilder im Ordner) und daraus artifact.html
(ein Stück ohne <html>/<head>/<body>, alles als data-URI, kein externer Aufruf).

    python3 bauen.py          # liest masse.json (von messen.cjs), wenn vorhanden

Inhalte: Testsystem tamil-web, Stand 3.12.2026 (Datum, „Neu“, Rubriken, „Mehr“, Aufmacher). Nichts erfunden.
"""
import base64, json, mimetypes, re
from pathlib import Path

HIER = Path(__file__).resolve().parent
LUPE = ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><circle cx="6.8" cy="6.8" r="5" fill="none" '
        'stroke="currentColor" stroke-width="1.6"/><path d="M10.6 10.6 14.5 14.5" stroke="currentColor" '
        'stroke-width="1.6" stroke-linecap="round"/></svg>')
DATUM = '<time datetime="2026-12-03">Donnerstag, 3. Dezember 2026</time>'
RUBRIKEN = ["Nachrichten", "Entertainment", "Events", "Community", "Küche", "Kino", "Sport", "Kultur", "Kontakt"]
MEHR = ["Suche", "Termin einreichen", "Werben", "Verzeichnis", "Tamil.de Production", "Über Tamil.de", "WhatsApp-Kanal", "Instagram"]
# (kurz, lang, voll): kurz und lang wie das Theme am Wortende kürzt, voll ist der ganze Titel
NEU = [
    ("THADAM 2026: Tamilische …", "THADAM 2026: Tamilische Networking- und …",
     "THADAM 2026: Tamilische Networking- und Gala-Nacht am 13. Dezember in Bern"),
    ("„OM“ im Kino: 12 …", "„OM“ im Kino: 12 Spielorte in Deutschland", "„OM“ im Kino: 12 Spielorte in Deutschland"),
]
WEITERE = [
    "Erstmals in Deutschland angekündigt: Yuvan Shankar Raja in der Grugahalle Essen",
    "Tamilische Küche zum Kennenlernen: Benefiz-Länderabend in Luzern, Kulturtag in Basel",
    "Vaani Vizha: In den Tamilalayams schrieben Kinder ihren ersten Buchstaben",
]


def neu():
    a = "".join(f'<a href="#"><span class="kurz">{k}</span><span class="lang">{l}</span><span class="voll">{v}</span></a>'
                for k, l, v in NEU)
    return f'<nav class="neu" aria-label="Neueste Beiträge"><strong class="neu__schild">Neu</strong>{a}</nav>'


def such(klasse=""):
    return f'<a class="such {klasse}" href="#">{LUPE}<span>Suche</span></a>'


def rubriken(aktiv="Events"):
    li = "".join(f'<li><a href="#"{" aria-current=\"page\"" if r == aktiv else ""}>{r}</a></li>' for r in RUBRIKEN)
    return f'<ul class="rub">{li}</ul>'


def mehr():
    li = "".join(f'<li><a href="#">{m}</a></li>' for m in MEHR)
    return f'<details class="mehr"><summary>Mehr</summary><div class="mehr__paneel"><ul>{li}</ul></div></details>'


def band(platte=""):
    return (f'<nav class="band auf-titan zeile-rel" aria-label="Rubriken"><div class="band__innen">{platte}{rubriken()}'
            f'<span class="signet signet--band" aria-hidden="true"></span>{mehr()}</div></nav>')


def kopf_heute():
    return (f'<header class="kopf k-h" data-kopf="heute"><div class="h-zeile"><div class="innen">{DATUM}{neu()}{such()}</div></div>'
            f'<div class="innen"><a class="logo logo--alt" href="#" aria-label="tamil.de, Startseite"><i></i></a></div>{band()}</header>')


def kopf_a():
    feld = ('<form class="suchfeld" role="search"><label><span class="such-label">Suche</span>'
            '<input type="search" placeholder="Film, Stadt, Fest"></label>'
            f'<button type="submit" aria-label="Suchen">{LUPE}</button></form>')
    return (f'<header class="kopf k-a" data-kopf="a"><div class="innen a-oben">'
            f'<a class="logo" href="#" aria-label="tamil.de, Startseite"><i></i></a>{neu()}{such()}'
            f'<div class="a-rechts">{DATUM}{feld}</div></div>{band()}</header>')


def steht_a():
    platte = '<a class="logo logo--klein s-platte" href="#" aria-label="tamil.de, Startseite"><i></i></a>'
    return f'<header class="kopf s-a" data-kopf="a-steht">{band(platte)}</header>'


def seite():
    w = "".join(f"<li>{t}</li>" for t in WEITERE)
    return ('<div class="seite"><div class="innen seite__raster"><article class="auf">'
            '<p class="dach"><b>Events</b><span>13. November 2026</span></p>'
            '<h3>Aarau: Tamilische Geschichtenstunde für Kinder in der Stadtbibliothek am 21. November</h3>'
            '<div class="bild" role="img" aria-label="Die Stadtbibliothek Aarau von außen"></div></article>'
            f'<aside class="weitere"><h4>Weitere Meldungen</h4><ul>{w}</ul></aside></div></div>')


def seite_mitte():
    return ('<div class="seite seite--mitte"><div class="innen"><p>Einmal im Monat gibt es samstags in der Stadtbibliothek Aarau '
            'Geschichten auf Tamilisch. Termine sind der 21. November und der 19. Dezember, jeweils ab 14 Uhr.</p></div></div>')


def schau(titel, kopf, art, steht=False):
    kl = "geraet" + (" geraet--desktop" if art == "desktop" else "") + (" geraet--steht" if steht else "")
    innen = kopf + (seite_mitte() if steht else seite())
    return (f'<figure class="schau schau--{art}"><figcaption>{titel}</figcaption>'
            f'<div class="rollbar" tabindex="0" role="group" aria-label="{titel}"><div class="{kl}">{innen}</div></div></figure>')


def main():
    m = json.loads((HIER / "masse.json").read_text()) if (HIER / "masse.json").exists() else {}
    z = lambda k: f'<span class="zahl">{m[k]} px</span>' if k in m else "noch nicht gemessen"
    b = lambda k, kl="": f'<span class="balken {kl}" style="width:{m.get(k, 0)}px"></span>'
    diff = lambda a, h: (f"{m[h] - m[a]} px weniger" if m[h] >= m[a] else f"{m[a] - m[h]} px mehr") if a in m and h in m else ""
    D = "Desktop, 1280 px breit, erster Bildschirm (720 px hoch). In schmalen Fenstern seitlich verschiebbar."
    H = "Handy, 390 px breit, erster Bildschirm (640 px hoch)"
    koerper = f'''<div class="blatt">
<header>
<h1>Neuer Kopf für tamil.de</h1>
<p>Oben der Kopf, wie er heute im Theme steht, darunter Vorschlag A „Groß und ruhig“ mit dem Logo ohne Unterzeilen.
Beide stehen in einem Kasten in Desktop-Breite und in Handy-Breite; Überfahren, Tastaturfokus, Wischen und „Mehr“
funktionieren. Titel, Datum und Bild stammen vom Testsystem (Stand 3. Dezember 2026). „Events“ ist als aktive Rubrik
markiert, damit dieser Zustand sichtbar ist.</p>
</header>

<section class="vorschlag" id="heute">
<h2>Heute</h2>
<p>Schmale Zeile mit Datum, „Neu“ und Suche, darunter das Logo mit Unterzeilen auf Weiß, darunter das Rubrikband.</p>
{schau(D, kopf_heute(), "desktop")}
<div class="unten">
{schau(H, kopf_heute(), "handy")}
<div class="notiz"><dl>
<dt>Kopfhöhe</dt><dd>Desktop {z("heute_d")}, Handy {z("heute_h")}. Das Logo ist am Desktop 72 px hoch, die Wortmarke darin nur rund 45 px.</dd>
</dl></div>
</div>
</section>

<section class="vorschlag" id="a">
<h2>A, Groß und ruhig</h2>
<p>Derselbe Aufbau, aufgeräumt: Die Wortmarke steht groß links, die beiden neuesten Schlagzeilen rücken ungekürzt in die
freie weiße Fläche daneben, Datum und Suchfeld stehen rechts. Die eigene Zeile über dem Logo entfällt am Desktop, das
Rubrikband wird etwas höher.</p>
{schau(D, kopf_a(), "desktop")}
{schau("Beim Scrollen, Desktop: Das Band bleibt stehen (48 px), links das kleine Logo auf weißer Fläche.", steht_a(), "desktop", True)}
<div class="unten">
{schau(H, kopf_a(), "handy")}
{schau("Beim Scrollen, Handy: Band 46 px, Suche steht dann unter „Mehr“.", steht_a(), "handy", True)}
<div class="notiz"><dl>
<dt>Stärke</dt><dd>Die Wortmarke ist am Desktop 252 px breit statt bisher rund 190 px, die Schlagzeilen sind ganz lesbar, und der Kopf ist trotzdem niedriger als heute.</dd>
<dt>Preis</dt><dd>Der Aufbau bleibt der bekannte; am Handy ändert sich außer dem Logo wenig, und unter 1100 px Breite müssen die Schlagzeilen neben dem Logo wieder gekürzt werden.</dd>
<dt>Kopfhöhe</dt><dd>Desktop {z("a_d")} ({diff("a_d", "heute_d")} als heute), Handy {z("a_h")} ({diff("a_h", "heute_h")} als heute). Stehende Leiste: Desktop {z("a-steht_d")}, Handy {z("a-steht_h")}.</dd>
</dl></div>
</div>
</section>

<section class="vorschlag" id="vergleich">
<h2>Kopfhöhen im Vergleich</h2>
<p>Gemessen im Browser an den Kästen dieser Seite, vom oberen Rand bis zur Unterkante des Rubrikbands.</p>
<table class="vergleich">
<thead><tr><th scope="col">Kopf</th><th scope="col">Desktop 1280</th><th scope="col">Handy 390</th></tr></thead>
<tbody>
<tr><th scope="row">Heute</th><td>{b("heute_d", "balken--heute")}{m.get("heute_d", "?")} px</td><td>{m.get("heute_h", "?")} px</td></tr>
<tr><th scope="row">A, Groß und ruhig</th><td>{b("a_d")}{m.get("a_d", "?")} px</td><td>{m.get("a_h", "?")} px</td></tr>
</tbody>
</table>
</section>
</div>
<script>
// Vorschau: Verweise und Suchfeld führen nirgends hin
document.addEventListener("click", function (e) {{ var a = e.target.closest('a[href="#"]'); if (a) e.preventDefault(); }});
document.addEventListener("submit", function (e) {{ e.preventDefault(); }});
</script>'''
    kopfteil = ('<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                '<title>Tamil Kopf-Vorschläge</title>\n<link rel="stylesheet" href="kopf.css">')
    (HIER / "index.html").write_text(f'<!doctype html>\n<html lang="de">\n<head>\n{kopfteil}\n</head>\n<body>\n{koerper}\n</body>\n</html>\n',
                                     encoding="utf-8")

    # artifact.html: CSS eingebettet, jede Datei genau einmal als data-URI (die Bilder hängen an Variablen auf :root)
    css = (HIER / "kopf.css").read_text(encoding="utf-8")
    css = re.sub(r'image-set\(url\("[^"]+"\) 1x, (url\("[^"]+"\)) 2x\)', r"\1", css)

    def daten(t):
        p = HIER / t.group(1)
        typ = "font/woff2" if p.suffix == ".woff2" else mimetypes.guess_type(p.name)[0]
        return f'url("data:{typ};base64,{base64.b64encode(p.read_bytes()).decode()}")'

    css = re.sub(r'url\("([^"]+)"\)', daten, css)
    art = ('<title>Tamil Kopf-Vorschläge</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
           f'<style>\n{css}</style>\n{koerper}\n')
    assert "http" not in re.sub(r"http://www\.w3\.org/2000/svg", "", art), "externer Verweis im Artifact"
    (HIER / "artifact.html").write_text(art, encoding="utf-8")
    for n in ("index.html", "artifact.html"):
        print(n, (HIER / n).stat().st_size, "Bytes")


if __name__ == "__main__":
    main()
