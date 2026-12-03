# Kopf-Vorschau: Heute und Vorschlag A „Groß und ruhig“

Stand 3.12.2026. Auftrag von Luis: neue Köpfe vorschlagen, Logo nur noch als Wortmarke „tamil.de“ ohne Unterzeilen.
Geplant waren vier Vorschläge (A Groß und ruhig, B Mittig, C Eine Zeile, D Logo auf dem Band). **Luis hat sich während
des Baus für A entschieden**; B, C und D wurden deshalb nicht fertig gebaut und stehen nicht auf der Seite. Die Seite
zeigt den heutigen Kopf und A. Das Theme ist nicht angefasst; der Umbau läuft getrennt.

## Dateien

- `index.html` + `kopf.css`: die Vorschau, alles relativ (`schriften/`, `bilder/`).
- `artifact.html`: dieselbe Seite als ein Stück für claude.ai (alles als data-URI, kein externer Aufruf).
- `bauen.py`: erzeugt `index.html` und daraus `artifact.html`; liest `masse.json`.
- `messen.cjs`: misst die Kopfhöhen mit Playwright, schreibt `masse.json`, macht Aufnahmen je Kasten.
- `bilder/wortmarke*.webp`: aus `design/inhalte/logo-wortmarke.png` nur verkleinert (72/144 px und 32/64 px hoch).
  `logo-alt*.webp`, `band.svg` und die Schrift (mit `OFL-libre-franklin.txt`) unverändert aus dem Theme.
  `aufmacher.webp`: Aufmacherbild vom Testsystem (Aarau, Stadtbibliothek), 1200 px, Qualität 70.

## A, Groß und ruhig

**Idee:** Aufbau wie heute, aufgeräumt. Die Wortmarke steht groß links; die beiden neuesten Schlagzeilen rücken
ungekürzt in die bisher leere weiße Fläche neben dem Logo; Datum und ein echtes Suchfeld stehen rechts. Die eigene
Zeile über dem Logo entfällt am Desktop. Rubrikband in Titan, etwas höher, Punktmuster am rechten Ende vor „Mehr“.

**Stärke:** Wortmarke am Desktop 252 px breit statt rund 190 px, Schlagzeilen ganz lesbar, Kopf trotzdem niedriger.

**Preis:** Der Aufbau bleibt der bekannte; am Handy ändert sich außer dem Logo wenig; unter etwa 1100 px Breite
müssen die Schlagzeilen neben dem Logo wieder gekürzt werden (Auslassung steht als Sicherung).

**Kopfhöhen (gemessen, `masse.json`):**

| | Desktop 1280 | Handy 390 |
|---|---|---|
| Heute (Nachbau; Testsystem live ebenfalls 179 / 159) | 179 px | 159 px |
| A | 154 px | 149 px |
| A, stehende Leiste | 48 px | 46 px |

### Maße von A für das Theme

Desktop (ab 1024 px):
- Weiße Kopffläche 100 px hoch, Rand links/rechts 40 px, drei Spalten (Logo, „Neu“, Datum/Suche) mit 32 px Abstand,
  senkrecht mittig.
- Logo 68 px hoch (252 px breit), ohne eigenen Innenabstand.
- „Neu“: feine Linie links (1 px, `--linie`), 24 px Abstand zur Linie; Schild wie heute (12 px, fett, Impact), 12 px
  Abstand; zwei Schlagzeilen untereinander, 14 px, Stärke 600, Zeilenhöhe 1,35, je 4 px oben und unten, Impact Red,
  beim Überfahren Titan mit Unterstreichung; einzeilig mit Auslassung als Sicherung.
- Rechts, rechtsbündig untereinander mit 8 px Abstand: Datum (13 px, `--leise`), Suchfeld 200 × 38 px, Rahmen 1 px
  `--linie`, Radius 6 px, im Fokus Rahmen Titan; Lupe als Knopf rechts im Feld (40 px breit).
- Rubrikband 54 px hoch (heute 48), Titan; Rubriken 16 px, Stärke 500, je 14 px Innenabstand, Text bündig auf 40 px;
  aktive Rubrik Impact mit 3 px Weiß unten; „Mehr +“ rechts.
- Punktmuster: `band.svg` unverändert, volle Bandhöhe (54 px hoch, 244 px breit), rechts in der freien Fläche, 12 px
  vor „Mehr“; nur wenn dort Platz ist (wie heute per Container-Abfrage).
- Gesamt 154 px.

Handy (390 px):
- Oben die Zeile „Neu“ mit einer gekürzten Schlagzeile, 44 px hoch, darunter 1 px Linie; kein Datum.
- Logozeile 56 px: Logo 40 px hoch (148 px breit), je 8 px oben und unten, Rand 16 px; rechts die Lupe als
  Tippfläche 44 × 44 px.
- Rubrikband 48 px (heute 46), Rubriken 15 px, je 12 px Innenabstand, wischbar, Auslauf rechts 36 px, „Mehr +“ fest
  rechts mit feiner Linie in Impact.
- Gesamt 149 px.

Stehende Leiste beim Scrollen (wie heute das Band, nur mit neuem Logo):
- Desktop 48 px hoch, weiße Fläche bündig links 136 px breit, Logo darin 26 px hoch (96 px breit), unten 2 px Impact;
  Rubriken beginnen 12 px dahinter. Punktmuster bleibt.
- Handy 46 px hoch, weiße Fläche 92 px breit, Logo 20 px hoch (74 px breit); Suche steht dann unter „Mehr“.

Überfahren und Tastaturfokus: Punkte wachsen wie im Theme im 8-px-Raster zur weißen Fläche, Schrift wird Titan.
Abweichung: Radius `calc(var(--punkt) * 6.4px - 0.6px)` statt `* 5.8px`, damit in Ruhe keine Punktreste zu sehen sind
(bei doppelter Pixeldichte waren mit der alten Formel feine Punkte sichtbar).

### Was im Theme zu ändern wäre

- `assets/img/`: neue Wortmarke als `logo.webp` / `logo-2x.webp` (und PNG), Maße in `template-parts/header/logo.php`.
- `template-parts/header/kopf.php`: „Neu“ und Datum/Suche in die Logozeile (Desktop), Suchfeld statt Suchlink,
  Lupe in der Logozeile am Handy; volle Titel zusätzlich zu den gekürzten ausgeben.
- `assets/css/theme.css`, Abschnitt „Kopf: Kopfzeile, Logo, Rubrikband“: Maße oben; `--band-hoehe` 48/54 nur für
  das Band im Kopf, stehend 46/48; `--band-logo-breite` 92/136.
- `assets/js/app.js`: nur prüfen, ob `.band--steht` weiter am richtigen Punkt schaltet (Kopf ist niedriger).

## Prüfung

- `node tools/shots.mjs` für `index.html` und `artifact.html` bei 390, 820 und 1280: je 0 Fehler, kein seitliches
  Scrollen, keine Konsolenfehler, Schrift geladen. Hinweis „7 kleine Tippflächen“ bei 390 und 820: alle sieben liegen
  im Desktop-Kasten (Zeilen von 38 px, Suchfeld), der dort verkleinert mitläuft; im Handy-Kasten sind alle
  Tippflächen mindestens 44 px hoch.
- Kästen einzeln aufgenommen und angesehen: A Desktop, A Desktop mit Maus über „Community“, A stehend Desktop,
  A Handy, A Handy mit offenem „Mehr“. Kein Text über dem Bild, nichts abgeschnitten außer dem gewollten Auslauf
  der wischbaren Rubriken am Handy.
- Nicht geprüft: echte Geräte und Safari, Breiten zwischen 390 und 1280 innerhalb des Kopfs (die Kästen haben feste
  Breiten), Tastaturbedienung nur über die CSS-Regeln, nicht von Hand; keine unabhängige Kritik, kein `sloplint`.
