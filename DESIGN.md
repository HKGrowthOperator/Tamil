# Design – Tamil.de: „klar2“ mit Bewegung D

> **Stand 8.12.2026 (Theme 4.1.0):** Neustart des Frontends auf Ansage von Luis
> (`docs/abnahme/2026-12-08-neustart-frontend.md`): Tamil-Rot `#B52224` statt Titan und Impact, Wortmarke in Rot und
> Weiß, roter Kopf, Hero über die ganze Breite, Top-Meldungen im Magazin-Raster. Verbindlich sind der Abschnitt
> „Farben“ und `docs/entscheidungen.md` (08.12.2026); ältere Stände unten sind dort überholt, wo sie widersprechen.
>
> **Stand 16.11.2026:** Richtung `klar2` und Bewegung D gewählt von Luis (`docs/abnahme/2026-11-16-G2-klar2.md`,
> `docs/entscheidungen.md`). Eine Probeseite und Tor G3 entfallen; das Theme `wordpress/themes/tamil` (Version 3.0)
> wird direkt umgebaut und auf dem Testsystem mit echten Beiträgen abgenommen. Quellen: `design/richtungen/klar2/`
> (Startseite, Artikel, CSS), `design/richtungen/klar2/bewegung/` (Variante D), Regeln in `design/brief.md` §10.
> Tokens: `design/tokens.css`.
>
> **Stand 19.11.2026 (Theme 3.4.0):** Markenfarben von Luis (`docs/abnahme/2026-11-19-signature.md`, Branding Master
> Handoff v1.1): Weiß, Titan Red dominant, Impact Red als Akzent, Schwarz für Schrift, Gewichtung „Red Dominance /
> Power“. Sie ersetzen die Farbwerte von klar2 und die Regel „Rot nur als Akzent“. Das Logo bleibt unverändert.
>
> **Stand 19.11.2026 (Theme 3.5.0):** Das Signet „Tamil Dots 04A“ steht als Hintergrund im Theme (Abschnitt „Signet“).
> Freigegeben ist die Form (Luis, 19.11.) und die Platzierungen im Theme 3.5.0 (Luis, 19.11.,
> `docs/abnahme/2026-11-19-signature.md`).
>
> **Stand 20.11.2026 (Theme 3.6.0):** Entscheidungen von Luis (`docs/abnahme/2026-11-20-logo-startseite.md`,
> `docs/entscheidungen.md`): **neues Logo** genau so übernommen (Abschnitt „Logo“; hebt für dieses Logo „das Logo bleibt
> unverändert“ aus dem Branding-Handoff auf), **Startseite „Text auf Bild“** (jeder Beitrag als Bildkarte mit Titel im
> Foto) und der **Punktbogen an jedem Beitrag** (Abschnitt „Signet“). Freigegeben von Luis am 20.11.
>
> **Stand 20.11.2026 (Theme 3.7.0):** **Jede Meldung als Karte** (Luis, 20.11.: „auf jeder meldung tamil dots und
> schrift auf der karte“): Jeder Beitrags-Anreißer der Website ist eine Bildkarte mit Titel im Foto und Punktbogen –
> nicht nur auf der Startseite (Abschnitt „Bausteine“, „Seiten“). Freigabe ausstehend.

> **Stand 21.11.2026 (Theme 3.9.0):** Auftrag von Luis „tamil logo beim runterscrollen in der leitse … bilder nicht
> alle eckig also die karten auf einer höhe“, in der Nacht ohne Rückfrage umgesetzt (`docs/entscheidungen.md`, 21.11.):
> **Logo im stehenden Band** (Abschnitt „Bausteine“), **abgerundete Ecken** und **Karten einer Reihe gleich hoch**
> (Abschnitt „Ecken und Reihen“).

> **Stand 21.11.2026 (Theme 3.10.0):** **Wow-Aufmacher „Punkt für Punkt zum Bild“** auf der Startseite (Abschnitt
> „Wow-Aufmacher“), Logo-Fläche im Band mit 3 px Impact unten, Terminkarten mit gleich hohen Bildflächen.

> **Stand 21.11.2026 (Theme 3.11.0):** Korrekturen aus der unabhängigen Kritik: Wow-Aufmacher zeigt sofort das Foto,
> kurzer Titel, halber Weg, eingebettet in die Seite; Rubrikblöcke im Wechsel aus Reihe und Bühne; runde Ecken auch an
> Bedienelementen.

**Idee:** eine ruhige Nachrichtenseite mit mehr Bild und mehr Bühne. Vorbild BBC News für Kopf und Ordnung,
tagesschau für den Titel im Bild, Spiegel für die Bildblöcke. Das Wow kommt aus Fotos, Fläche und dem Wechsel von
Weiß und Titan Red, nicht aus Schriftgröße oder Effekten.

## Farben

**Seit 8.12.2026 (Theme 4.1.0, Luis):** einzige Markenfarbe ist **Tamil-Rot `#B52224`** (gemessen an der heutigen
tamil.de), dazu Schwarz und Weiß. Titan Red `#660000`, Impact Red `#B30000` und `#520000` sind aufgehoben und kommen im
Theme und in `design/tokens.css` nicht mehr vor (`tests/test_farben.py`). Keine weiteren Markenfarben (kein Orange,
Pink, Gold, Violett); Grauwerte und die Fehlerfarbe sind neutral bzw. semantisch benannt. Quelle: `theme.css`
(Abschnitt Tokens), `design/tokens.css`; `theme.json` trägt dieselben Hex-Werte.

| Token | Wert | Rolle |
|---|---|---|
| `--tamil-color-primary`, `--tamil-color-accent` (`rot`, `--rot`) | `#B52224` | **Markenfarbe:** Kopf, Knöpfe, aktive Filter, Linien über Blöcken, Rubrik in der Dachzeile auf Weiß, Schild „Neu“, Ziffern der Liste „Neueste“, Links im Text, Punkt vor der Dachzeile im Hero |
| `--schwarz`, `--tief` | `#000000` | **dunkle Flächen:** Zeile „Neu“, „Diese Woche“, Kino „Im Programm“, Termine „Ab heute“, Stadtstreifen, Zeile mit Rechtlichem im Fuß |
| `--neutral-tief` | `#1F1F1F` | Bildkacheln auf Schwarz, Grund hinter Hero-Bildern |
| `neutral-hell-leise` (`hell-leise`) | `#CCCCCC` | Nebeninfos auf Schwarz und im Bild (auf Schwarz 13,1 : 1) |
| Weiß, Schrift, Grau, Linien | unverändert | wie bisher (`design/tokens.css`) |
| `status-fehler` | = Tamil-Rot | Formularfehler (Text, Rand) |
| Signet | Tamil-Rot und Weiß mit Deckkraft | „Tamil Dots 04A“ (Abschnitt „Signet“); keine eigenen Farbwerte |

Kontraste (WCAG 2.2 AA): Weiß auf Tamil-Rot 6,6 : 1, Tamil-Rot auf Weiß 6,6 : 1, Weiß auf Schwarz 21 : 1, `#CCC` auf
Schwarz 13,1 : 1. **Tamil-Rot auf Schwarz hat nur 3,2 : 1:** Rot steht auf Schwarz nie als kleine Schrift, nur als
Fläche, Punkt oder Linie; Dachzeilen auf Schwarz und im Bild sind weiß. Die aktive Rubrik im Kopf steht auf Schwarz und
trägt 3 px Weiß darunter, der Zustand hängt also nicht nur an der Farbe. Beim Überfahren wechseln Knöpfe und Links von
Rot nach Schwarz (früher von Titan nach Impact). Der einzige Verlauf liegt unter Schrift im Bild: durchsichtig nach
Schwarz. Ecken gerundet (10 px, klein 6 px), unverändert. Anzeigen bleiben neutral.

> **Lesehilfe für den Rest dieses Dokuments:** Die Abschnitte unten sind noch nicht alle umgeschrieben. Wo „Titan“ steht,
> gilt jetzt Tamil-Rot (Kopf, Knöpfe, Linien) oder Schwarz (dunkle Flächen wie „Diese Woche“); wo „Impact“ steht, gilt
> Tamil-Rot. Der Abschnitt „Kopf“ beschreibt noch den weißen Kopf A vom 3.12.; es gilt der rote Kopf aus
> `docs/entscheidungen.md` (08.12.2026): eine rote Zeile (64 px am Desktop) mit weißer Wortmarke, Rubriken, „Mehr“ und
> Suchfeld, darunter die schwarze Zeile „Neu“ (44 px) mit Datum rechts. Der Wow-Aufmacher ist entfernt; an seiner
> Stelle steht der Hero (Bild über die ganze Breite, weiße Schrift unten auf dem Bild mit weichem dunklem Verlauf, nur Balken, kein Pause-Knopf (seit 4.1.2), Wechsel alle 6 s, keine Pfeile).

## Milchglas (Theme 4.2.0, Luis 12.12.2026)

„Eleganter Milchglaseffekt über die ganze Seite … ein bisschen Transparenz, ein bisschen Glas.“ Vorbilder, gemessen:
Apple-Navigation (`saturate(1.8) blur(20px)` auf 80 % Weiß), Arc (`blur(20px) saturate(1.6)` auf 82 %, Haarlinie),
Linear (`blur(20px)`, helle Haarlinie), Stripe (`blur(12px)` auf 45 %). **Regel: Glas bekommen nur stehende Leisten,
schwebende Felder und der Saum unter den Strichen des Hero; nie über dem Motiv eines Fotos.** Inhaltsflächen, Karten auf Weiß, „Diese Woche“, Fuß und
Anzeigen bleiben deckend. Tokens `--glas-*` in `design/tokens.css` und `theme.css`.

| Stelle | Glas | Schrift, ungünstigster Fall (hinter dem Glas reines Weiß bzw. Schwarz) |
|---|---|---|
| Kopf | **kein Glas seit 4.3.1** (Luis, 25.12.2026): fest Tamil-Rot `#B52224`, oben und stehend | Weiß 6,6 : 1 |
| Zeile „Neu“ über dem Hero (Startseite) | Schwarz 66 %, `saturate(1.6) blur(20px)` | Weiß 7,3 : 1 |
| Paneel „Mehr“ | Weiß 86 %, `saturate(1.8) blur(20px)`, Haarlinie, weicher Schatten, am Desktop unten 10 px gerundet | Schwarz 15,2 : 1, Grau `#555` 5,4 : 1 |
| Suchfeld im Kopf | Schwarz 16 % auf dem roten Kopf, helle Haarlinie; mit Fokus deckend weiß, Schrift schwarz | Weiß 7,8 : 1 |
| Social-Icons | runde Knöpfe, Weiß 14 %, helle Haarlinie; überfahren, im Fokus und gedrückt weiß mit Icon in Tamil-Rot | Icon 4,8 : 1 (Kopf), 5,1 : 1 („Neu“) |
| Hero | seit 4.5.0 nur ein Saum von 72 px unter den Strichen: `saturate(1.3) blur(6px)`; Verlauf bis 66 % Schwarz | Weiß auf weißem Foto ab der Dachzeile 4,9 : 1 |
| Große Bildfelder (Aufmacher, großes Feld der Top-Meldungen, große Kacheln) | **kein Glas seit 4.5.0** (verdeckte Gesichter), nur Verlauf 56–66 % | Weiß 4,9 : 1 |
| Schild „Symbolbild“ | Schwarz 60 %, `saturate(1.4) blur(10px)` | Weiß 5,7 : 1 |

- **Der Kopf ist immer fest Tamil-Rot**, die Farbe steht an `.kopf` selbst. Rubriken werden nur beim Überfahren mit der
  Maus, im Tastaturfokus und kurz beim Antippen weiß mit Tamil Dots und roter Schrift; in Ruhe wird die weiße Ebene
  nicht gezeichnet.
- **Die Zeile „Neu“ ist nur über dem Hero Glas** und liegt dort über dem oberen Rand des Fotos. Auf allen anderen
  Seiten bleibt sie schwarz: Glas über weißem Grund wäre nur Grau.
- **Kleine Bildkarten bekommen kein Glas.** Gemessen (1440 px, ohne Grafikkarte): Mit Glas unter allen 25 Bildtiteln
  der Startseite dauerten beim Scrollen 23–37 % der Bilder länger als 20 ms, nur mit den großen Feldern 7–8 %.
- **Rückfall:** ohne `backdrop-filter` und mit „Transparenz reduzieren“ (`prefers-reduced-transparency: reduce`) gelten
  die deckenden Flächen aus 4.1.2 (Kopf Tamil-Rot, „Neu“ schwarz, Paneel weiß, Suchfeld weißer Kasten).

## Logo (Wortmarke „tamil.de“ seit 3.12.2026)

Auf der Website steht nur noch die **Wortmarke „tamil.de“** („tamil“ in Rot, „.de“ in Dunkelgrau). Luis, 3.12.2026:
„Den unteren Teil können wir wegtun, also dass nur noch tamil.de drauf steht.“ Das ist das Logo vom 20.11.2026, nur
beschnitten: kein Neuzeichnen, kein Vektor-Nachbau, keine Umfärbung, keine Verzerrung. Die Zeilen „portal • lifestyle •
entertainment“ und „& KOMMUNITYPLATTFORM DER COMMUNITY“ entfallen auf der Website.

- **Quelle:** `design/inhalte/logo-wortmarke.png` (1920 × 519, durchsichtiger Grund), der obere Teil von
  `design/inhalte/logo.png` (1920 × 695, freigestellt aus `logo-2026-11.webp` mit `logo_freistellen.py`). Die alten
  Dateien bleiben unter `design/inhalte/` liegen.
- **Dateien im Theme** (`design/inhalte/wortmarke_bauen.py`, nur verkleinert): `assets/img/wortmarke.webp` (252 × 68),
  `wortmarke-2x.webp` (503 × 136) per `srcset`, `wortmarke.png` (533 × 144) für das Schema (Herausgeber) und als
  Rückfall. `logo.webp`, `logo-2x.webp` und `logo.png` gibt es im Theme nicht mehr.
- **Größen:** Kopf 40 / 48 / 68 px hoch (Handy / Tablet / Desktop; 148 / 178 / 252 px breit), stehende Leiste 20 / 26 px,
  Fuß 48 px. `alt="tamil.de"`, Breite und Höhe stehen am Bild (Seitenverhältnis 1920 : 519, kein Layout-Sprung).
- **Teilenbild** `assets/img/teilen.jpg` (1200 × 630, `design/inhalte/teilen_bauen.mjs`) zeigt die Wortmarke.
  `screenshot.jpg` (Theme-Vorschau im Backend), die Social-Muster (`design/social/`) und das Cockpit zeigen noch das
  Logo mit den Zeilen (nicht Teil der Website; offen).
- **Teilenkarte** (`inc/teilenkarte.php`, seit 4.7.0): Beiträge ohne eigenes Foto bekommen beim Teilen eine Karte mit Rubrik und
  Überschrift in Weiß auf Tamil-Rot, bei ernsten Meldungen auf Schwarz, Wortmarke unten links, Tamil Dots unten rechts.
  Gründe: `design/inhalte/teilenkarte_bauen.mjs`. Auf der Website selbst erscheint die Karte nie.
- **Favicon und App-Icon „t.“** bleiben.
- Signet und Logo bleiben getrennt: der Punktbogen steht nie am, im oder hinter dem Logo.

## Schrift

Eine Familie: **Libre Franklin** (variabel 100–900, OFL, selbst gehostet, nur der lateinische Teil wird vorgeladen).
Tamil fällt über `unicode-range` und `:lang(ta)` auf die Tamil-Untermenge von **Catamaran**.

| Rolle | Größe Handy / Desktop | Gewicht |
|---|---|---|
| Aufmacher (Titel im Bild) | 30 / 34 (Tablet) / 40 px | 650 |
| Artikeltitel | 28 / 38 px | 650 |
| Seitenkopf | 28 / 34 px | 700 |
| Titel große Kachel | 22 / 26 px | 650 |
| Titel Bildkarte | 19–21 / 17–20 px, ausgeglichen, höchstens 4 Zeilen | 650 |
| Nebenstück, Blocktitel | 19 / 20 px | 650 / 700 |
| Meldung, Listenzeile | 17 / 19 px | 600 |
| Fließtext im Artikel | 18 / 19 px, Zeilenhöhe 1,6 | 400 |
| Text sonst | 17 px | 400 |
| Dachzeile „Rubrik \| Datum“, Nachweise | 13 px | 600 / 400 |

Keine Versalien, keine Kursive. Der Artikel steht in einer Spalte von höchstens 560 px (am Tablet 600 px mit
gemeinsamer Kante für Kopf, Bild und Text), höchstens 70 Zeichen je Zeile.

## Bausteine

- **Kopf A „Groß und ruhig“ (seit 3.18.0, Wahl von Luis am 3.12.2026;** Maße aus `design/richtungen/klar2/kopf/`**):**
  eine weiße Kopffläche und darunter das Rubrikband. Gemessen mit `wordpress/dev/kopfmasse.mjs`.

  | | Handy (390) | Tablet (820) | Desktop (ab 1024) | bis 3.17.1 (Handy / Desktop) |
  |---|---|---|---|---|
  | Wortmarke | 40 px | 48 px | 68 px | 56 / 72 px mit Unterzeilen (Wortmarke allein rund 42 / 54 px) |
  | weiße Kopffläche | 101 px | 109 px | 100 px | 113 / 131 px |
  | Rubrikband | 48 px | 48 px | 54 px | 46 / 48 px |
  | Kopf gesamt | 149 px | 157 px | 154 px | 159 / 179 px |
  | stehende Leiste | 46 px, Wortmarke 20 px | 46 px, 20 px | 48 px, Wortmarke 26 px | 46 / 48 px |

  - **Desktop:** drei Spalten mit 32 px Abstand, senkrecht mittig. Links die Wortmarke; daneben hinter einer feinen
    Linie das Schild „Neu“ (Impact) und zwei Schlagzeilen untereinander (14 px, 600, Impact, beim Überfahren Titan mit
    Unterstreichung); rechts rechtsbündig das Datum (13 px, leise) über dem Suchfeld (200 × 38 px, Rahmen 1 px, Radius
    6 px, beim Schreiben Titan, Lupe als Knopf, Platzhalter „Film, Stadt, Fest“). Die eigene schmale Zeile über dem Logo
    gibt es nicht mehr.
  - **Handy und Tablet:** oben die Zeile „Neu“ mit einer Schlagzeile (44 px + 1 px Linie), darunter die Logozeile mit
    der Wortmarke links und der Suche rechts (am Handy die Lupe als Tippfläche 44 × 44 px, ab 600 px „Suche“ mit Wort
    und davor das Datum).
  - **Schlagzeilen** in drei Fassungen, jede am Wortende gekürzt: 26 Zeichen (Handy), 44 (600 bis 1239 px), 72 (ab
    1240 px). Die Auslassung im CSS ist nur Sicherung; abgeschnitten wird nichts.
  - **Rubrikband** in Titan mit weißer Schrift (`nav`), Rubriken 15 px (Handy, Tablet) und 16 px (Desktop), aktive
    Rubrik in Impact mit Gewicht 600 und 3 px Weiß darunter, am Handy seitlich wischbar mit Auslauf; „Mehr“ am Ende mit
    Suche, Diensten und Social; ab 1024 px das Punktmuster `band.svg` in voller Bandhöhe rechts vor „Mehr“. Von 1024
    bis 1239 px stehen die Rubriken enger (10 statt 14 px Innenabstand), damit auch in der stehenden Leiste alle neben
    Wortmarke und „Mehr“ passen.
  - **Maus und Tastatur:** Tamil Dots wachsen im 8-px-Raster zur weißen Fläche, die Schrift wird Titan. In Ruhe bleibt
    kein Punktrest (seit 3.18.0 auch bei doppelter Pixeldichte).
  - **Stehende Leiste:** Ist der Kopf aus dem Bild, bleibt das Band stehen und ist dabei niedriger (46 / 48 px). Es
    rutscht dafür um die Differenz unter den Fensterrand (`top` negativ, `--band-steht`); die Höhe im Fluss ändert sich
    nicht, es springt nichts (CLS 0). Links die Wortmarke klein auf weißer Fläche bündig am Rand (92 / 136 px breit,
    unten 2 px Impact), als Link zur Startseite; die Rubriken rücken per `transform` zur Seite und beginnen am Desktop
    12 px dahinter. Oben auf der Seite ist sie weg und nicht fokussierbar.
  - **Regel (Luis, 3.12.2026): Nichts überlappt.** Im Kopf liegen Logo, „Neu“, Datum, Suche, Rubriken, Punktmuster und
    „Mehr“ nebeneinander, nichts ist abgeschnitten; geprüft bei 390, 820, 1024, 1100, 1280 und 1440 px.
- **Anreißer:** ein Link um Bild und Text; Dachzeile „Rubrik | Datum“; Bild füllt seinen Rahmen. Formate: 4:3
  (Aufmacher, große Kachel in „Diese Woche“, Viererreihen am Desktop), 16:9 (Bildkarten, Rubrikkacheln, Küche groß),
  8:3 (kleine Kacheln). Beim Überfahren Zoom 1,03 in 0,35 s, Titel unterstrichen.
- **Bilderpflicht** (Luis, 17.11.): Jeder Anreißer, jede Listenzeile, Kachel, jedes Suchergebnis, „Weiterlesen“ und
  jeder Kino- und Termineintrag zeigt ein echtes Bild; nichts nur als Text. Ausgenommen sind Rubrikband, Top-News im
  Kopf, Fußlisten, Formulare und reine Textseiten. Bildkette an einer Stelle (`inc/bildkette.php`): eigenes Foto (Titelkarten nie;
  Bänder über 2,5:1 werden beschnitten, Nachweis „zugeschnitten“) → erstes Bild aus dem Text ab 600 px → bei Kino und
  Terminen das Foto eines anderen Beitrags zum selben Film bzw. zur selben Veranstaltung (ohne Schild) → Symbolbild
  aus dem Rubrik-Pool (Commons-Fotos und seit 3.13.0 KI-Symbolbilder, je Rubrik abwechselnd; je Seite reihum
  vergeben, damit kein Ersatzbild auf einer Seite doppelt erscheint; Kino und Events mit eigenen Pools, nie Kirchen
  oder Rathäuser für Kino und Entertainment; Nachrichten nie mit KI-Bild; Schild „Symbolbild“ oben rechts ab 150 px
  Rahmenbreite, darunter ein „S“; „Symbolbild,“ vor dem Commons-Nachweis, KI-Bilder genau „Symbolbild: KI-generiert ·
  Tamil.de“, auch im Fuß). Die KI-Bilder haben das Motiv oben links der Mitte und unten eine ruhige, dunkle Fläche:
  der Punktbogen ist auf allen weiß (Ecke gemessen 0,001 bis 0,135, Grenze 0,3). Nachweise entstehen an
  einer Stelle (`tamil_nachweis_bauen()`): Urheber verlinkt auf die Dateiseite, Lizenz auf den Lizenztext,
  „zugeschnitten“ bei freien Lizenzen und Bändern. Prüfung: `node wordpress/dev/bilder_pflicht.mjs`.
- **Bild mit Titel im Bild:** Aufmacher, große Kacheln und seit 3.6.0 **jede Bildkarte der Startseite** („Text auf
  Bild“, unten); das Format ist nur Mindesthöhe, längere Titel machen die Kachel höher statt abzuschneiden (Bildkarten:
  höchstens vier Zeilen); Fokus als Rahmen nach innen. Rechts unten hält der Text den Platz für den Punktbogen frei.
- **Bildkarte „Text auf Bild“** (Luis 20.11.2026; seit 3.7.0 **jeder Beitrags-Anreißer der Website**, nicht nur die
  Startseite): Foto 16:9 (am Desktop in Viererreihen 4:3), darauf auf
  dem Verlauf nach Schwarz die Dachzeile „Rubrik | Datum“ und der Titel, weiß, ausgeglichen umbrochen
  (`text-wrap: balance`). Der Verlauf erreicht 66 % Schwarz (auf Titan 86 % Titan), bevor die Schrift beginnt (N-12, 21.11.: auf reinem Weiß 7,2 : 1, schlechtester Titel der Startseite 7,6 : 1); gemessen
  hält jede Textzeile im 5-%-Quantil mindestens 5,9 : 1 (Ziel 4,5 : 1). Das Foto sitzt höher im Rahmen (Position
  50 % 28 %), damit Gesichter über dem Verlauf bleiben; Pool-Bilder behalten ihren Fokus. Vorspann unter dem Bild
  (drei Zeilen): in Listen und „Weiterlesen“ immer, auf der Startseite nur am Desktop.
- **Kartenraster** (`tamil_zeilen()`, seit 3.7.0 jede Liste von Beiträgen: Rubrik, Suche, Archive, 404, Production,
  Termine, „Aus dem Kinojahr“): Handy eine Spalte, Tablet zwei, Desktop drei; Vorspann und Angaben (Ort, Eintritt)
  unter dem Bild; Suchwort fett in Titel und Vorspann. Die erste Karte im ersten Bildschirm lädt sofort, alle anderen
  mit geringem Vorrang; Karten ab der dritten mit `content-visibility: auto`, wischbare Reihen laden kurz vor dem Bild.
- **Keine Karten** (gewollt, so gezählt): Top-News im Kopf, Rubrikband, Fußlisten, Rubrikkacheln (Navigation),
  Kinotabelle „Nach Stadt“ (ihre Zeilen verlinken auf Kinos, nicht auf Beiträge), Verzeichnis, Anzeigen, Formulare,
  reine Textseiten, der Artikel selbst (Titel über dem Bild). Prüfung: `bilder_pflicht.mjs`, Wert „Titel im Bild“
  (Soll 100 %, Ausnahmen mit Namen).
- **Rubrikkacheln:** Navigation mit Bild (Foto des neuesten Beitrags der Rubrik, sonst das erste Bild ihres Pools),
  Name im Bild.
- **Bildkacheln auf Titan** (`data-grafik`, Grund `titan-tief`): Kino mit Bild 4:3 links (Film, Zahl der Kinos, Städte) und Termine mit
  Bild 16:9 oben (Titel, Datum mit Uhrzeit und Ende als größte Angabe, Ort, Veranstalter, Eintritt, Vorspann); leer
  zeigen sie ein Symbolbild und sagen, wo es weitergeht.
- **Blocktitel:** 19 px, schwarz, 2 px Linie in Titan darüber; Listen mit Linien statt Kästen; Tabellen ebenso
  (Kopflinien in Titan, Zeilenlinien neutral).
- **Knöpfe** nur für Formulare und Bedienung: Titan mit weißer Schrift, beim Überfahren Impact, eckig, 48 px hoch. Sonst unterstrichene Textlinks, 44 px tippbar.
- **Anzeigen:** Label „Anzeige“, je Platz ein benannter Bereich des Plugins; Formate aus
  `tamil_site_werbung_formate()`, dieselbe Fläche für Eigenanzeige (Bildbanner), gebuchte Anzeige und Banner-Code.
  Handy-Leiste 320 × 50 fest unten, erst wenn der erste Abschnitt aus dem Bild ist (spätestens nach einem
  Bildschirm), schließbar, nur unter 768 px Breite und ab 500 px Fensterhöhe.
- **Fuß:** weißer Grund mit 3 px Linie in Titan oben, die Zeile mit Rechtlichem als Band in Titan über die volle Breite; Logo und Unterzeile, Rubriken, Dienste, Social (nur mit Adresse),
  Bildnachweise der Seite, Rechtliches mit Platz für „Cookie-Einstellungen“.

## Seiten

- **Startseite („Text auf Bild“ seit 3.6.0):** jeder Beitrag als Bildkarte mit Titel im Foto. Aufmacher 4:3, am
  Desktop daneben „Weitere Meldungen“ als Stapel von drei Karten 16:9 (so hoch wie der Aufmacher; Handy und Tablet:
  wischbare Reihe, die nächste Karte schaut an), vier Nebenstücke als Karten (Handy untereinander, Tablet 2 × 2,
  Desktop zu viert in 4:3 mit Vorspann), Rubrikkacheln (Navigation, unverändert), Werbeplatz 01, „Diese Woche“ (Kino
  groß 4:3 und klein 8:3; am Desktop Kachel und zwei Kinokarten der rechten Spalte gleich hoch mit 24 px Abstand, 4.6.0; „Im Kino“ mit Zahl der Kinos in der Dachzeile und den Städten darunter, „Termine“ mit dem
  Datum des Termins in der Dachzeile und Ort und Eintritt darunter, alle mit Titel im Bild), „Küche“ (groß 16:9, klein
  8:3 mit Titel im Bild, am Tablet die kleinen 16:9 nebeneinander), Billboard, Rubrikblöcke mit je vier Karten (Handy
  wischbar, Tablet 2 × 2, Desktop zu viert). „Diese Woche“ zeigt nur Aktuelles: Filme mit Spieltagen
  ab heute, als Bildkacheln nur Beiträge zu Filmen mit Spieltag ab heute (3.15.0; fehlen sie, rückt das Raster
  zusammen), Termine der nächsten 14 Tage (sonst die nächsten drei); was dort steht, kommt oben nicht noch einmal.
  Der Aufmacher verfällt (3.15.0): gesetzt bis „Aufmacher gilt bis“, sonst nach sieben Tagen; markierte Beiträge
  sieben Tage nach Veröffentlichung; danach das neueste Foto. Ein einzelner Termin über die ganze Breite steht als Band: Bild in
  Dateigröße (höchstens 380 px), Orte und Vorspann mittig daneben (3.12.0, K-13).
- **Artikel:** Dachzeile, Titel, Vorspann, Leiste mit Lesezeit und „Per WhatsApp teilen“, Bild (randlos am Handy) mit
  Nachweis, Text, Termin als Angaben (auch der Infokasten aus dem Import erscheint als Terminkasten, Datum im
  Hausformat, 3.12.0), Quelle, Schlagworte, Teilen als eine Knopfzeile (WhatsApp gefüllt, Facebook, X, Telegram,
  E-Mail, Link kopieren leise; ab 600 px in einer Zeile), Redaktion; Werbeplatz „Im Artikel“ nach dem zweiten Absatz
  (Festlegung F3); Textspalte mittig wie im Entwurf; Werbeplatz 02 ab 1280 px rechts daneben, darunter nach dem Bild;
  „Weiterlesen“ mit vier Bildkarten (Desktop zu viert in 4:3, Tablet 2 × 2, Handy wischbar).
- **Rubrik:** Seitenkopf, „Neu in der Rubrik“: Aufmacher und daneben zwei Karten als Stapel, Kanten auf einer Linie (Handy: Aufmacher
  quadratisch, Karten wischbar),
  „Weitere Beiträge“ als Kartenraster mit Vorspann, Seiten, Kacheln.
- **Kino:** Seitenkopf, Bereich „Im Programm“ in Titan (Filme als Karten mit Titel im Bild), „Nach Stadt“ (Tabelle,
  jede Zeile mit dem Bild des Films), „Aus dem Kinojahr“ (Kartenraster).
- **Termine:** Seitenkopf, Bereich „Ab heute“ in Titan (Termine der nächsten 14 Tage, sonst die nächsten drei; Karten
  mit dem Datum des Termins in der Dachzeile, Ort und Eintritt darunter), „Kommende Termine“ nach Monaten (Kartenraster:
  Datum mit Uhrzeit in der Dachzeile, Ort, Veranstalter, Eintritt unter dem Bild; Filter nach Land und Stadt als Knöpfe
  mit `aria-pressed`, nur mit Skript), „Das Jahr“ (vergangene Termine als Karten, Monate zum Aufklappen; Januar bis März „Rückblick“ auf zwölf Monate).
- **Kontakt:** Formulare des Plugins (Nachricht, Termin, Kooperation, mit Danke-Anzeige), daneben Redaktionsdaten nur
  aus dem Customizer und „Andere Wege“; darunter die Werbeplätze aus dem Plugin mit „Preis: auf Anfrage“. Kein alter
  Seiteninhalt.
- **Tamil TV:** ohne Sender „Tamil TV kommt“ mit Symbolbild; nicht im Band und nicht unter „Mehr“.
- **Verzeichnisprofil** (`single-tamil_vz_eintrag.php`): Dachzeile, Name, Bild mit Nachweis, Profil des Plugins,
  Link zur Karte (OpenStreetMap, nicht eingebettet); ohne Lesezeit und Teilen-Leiste.
- **Impressum, Datenschutz:** außerhalb des Echtbetriebs der Hinweis „Entwurf: Der Text von KBS folgt.“
- **Kurze Listen (4.6.0):** Hat eine Liste nur wenige Treffer, folgt darunter „Zuletzt bei tamil.de“ im selben Kartenraster
  (`template-parts/zuletzt.php`).
- **Suche, 404, Seiten, Archive:** Seitenkopf, Blöcke mit Blocktitel, Kartenraster; Seiten ab 600 px an der linken Kante des
  Inhalts, Formulare zweispaltig bis 920 px (ab 1024 px). Bildnachweise im Fuß eingeklappt („Bildnachweise dieser Seite (n)“).

## Startseiten-Proben, nur mit Option (Theme 3.16.0)

Drei Entwürfe für den ersten Bildschirm zum Vergleichen, keine Entscheidung (Luis wählt). Es gibt sie nur mit dem
Schalter „Tamil.de → Startseite → Startseiten-Proben“ im Customizer (Standard aus) und über `/?probe=cover`,
`/?probe=news`, `/?probe=community`; sonst steht die normale Startseite unverändert da. Probenseiten tragen `noindex`
und oben einen kleinen Umschalter. Bauvorgabe und Begründung: `design/richtungen/klar2/proben-start/`.

- **Cover First:** Cover (Handy 4:3, Tablet 16:10, Desktop 16:10 oder 3:2 nach Bild und Titellänge) mit Kontextfeld
  („Titelgeschichte“, Ort, Quelle, Datum, Vorspann), daneben drei Beistücke in drei Formaten (4:3, 16:9, 8:3),
  darunter „Weitere Meldungen“ als Reihe. Covertitel `clamp(28px, 22px + 1.52vw, 44px)`, in Stufen nach Länge.
- **News First:** Zeitfolge der fünf neuesten Beiträge (Zeit, Bildkarte, Ort mit einem Satz und Quelle), daneben das
  Cover kleiner und zwei ältere Stücke. Blocktitel „Heute wichtig“ nur mit einem Beitrag von heute, sonst „Zuletzt
  erschienen“; Uhrzeit nur bei heute und gestern.
- **Community First:** „Tamil in meiner Stadt“ ganz oben, danach der erste Abschnitt der Startseite unverändert.
- **„Tamil in meiner Stadt“** (in allen Proben; bei Cover und News nach dem Leaderboard): Auswahlfeld „Stadt“
  (48 px hoch, Radius 6 px), Fächer „Im Kino“, „Termine“, „Aus der Stadt“ (Bühne wie die Küche) auf Weiß mit der
  Linie in Titan. Ein leeres Fach ist ein Satz mit Link, keine leere Bildkachel. Wahl nur im `localStorage`.
- Es gelten alle Regeln dieser Datei: nur die vorhandenen Farben, Radien 10 px und 6 px, jeder Beitrag eine Bildkarte
  mit Titel im Bild und Punktbogen; der Text neben der Karte (`.kontext`) steht im selben Link. Bewegung nur als
  Antwort auf eine Handlung (Überfahren, Stadtwahl 160 ms), nie von selbst. Werbeplätze nach F3 unverändert.

**Nachtrag 3.17.0, vierte Probe „Ausgabe“ (`/?probe=ausgabe`).** Nach der Empfehlung der unabhängigen Kritik vom
22.11.2026, keine Entscheidung (Luis wählt). Aufbau: `design/richtungen/klar2/proben-start/ausgabe.md`.

- **Cover** über die volle Breite, Titel `clamp(32px, 21.6px + 2.667vw, 60px)`, ab 61 und ab 91 Zeichen je eine Stufe
  kleiner; Höhe am Handy mindestens 407 px (sonst Bildschirmhöhe minus 280 px, höchstens 4:5), am Desktop 480 bis
  640 px nach Bildschirmhöhe. Darunter Rubrik auf Tamil und Deutsch, Kontextfeld, Vorspann in ganzen Sätzen.
- **Streifen „Tamil in meiner Stadt“** auf Titan direkt unter dem Cover, ersetzt in dieser Probe „Diese Woche“: Filme
  ab heute und Termine ab heute in einer wischbaren Reihe (Bild 3:2, Karten gleich hoch), Balken und Pfeile 44 px.
- **Beistücke mit Gewicht:** groß (2/3) mit zwei kleineren (1/3); „Weitere Meldungen“ gespiegelt mit drei flachen.
- **Tamilische Rubriknamen** (Bestand aus `inc/rubriken.php`, `lang="ta"`, Catamaran 700) nur in den Rubrikkacheln
  und einmal am Cover; nie vor Überschriften, nie in Karten.

## Signet „Tamil Dots 04A“ (Theme 3.5.0, an jedem Post seit 3.6.0)

Die Form hat Luis am 19.11.2026 freigegeben (`docs/abnahme/2026-11-19-signature.md`, `design/signature/master.svg`,
238 elliptische Punkte); der Abgleich mit Feld A der Originalreferenz ist nicht erfolgt. Die Platzierungen unten sind
im Theme 3.5.0 gebaut und am 19.11. freigegeben; der Bogen an jedem Post (3.6.0) ist zur Freigabe vorgelegt. Das Signet ist das wiedererkennbare Merkmal der
Marke und wird vor allem als Hintergrund eingesetzt.

**Regeln**

- **Nicht das Logo.** Nie am, im, hinter oder verschmolzen mit dem Logo; das Logo bleibt unverändert.
- **Nur in freier Fläche.** Nie hinter Überschriften, Text oder Gesichtern; nicht im Artikeltext, nicht im
  Logobereich. Über Fotos nur als kleiner Bogen in der Bildecke jedes Beitrags („An jedem Post“, unten). Es rahmt, hinterlegt und gliedert und ist von der Kante seines
  Bereichs angeschnitten (rechts, unten, am Fensterrand). Die freie Fläche unter dem Bogen bleibt frei.
- **Form unverändert:** nicht drehen, spiegeln, stauchen; großer Fuß links, Auslauf rechts. Keine Pfeile oder anderen
  Zeichen dazu. Variante C nur als abgeleitete Bewegung (im Theme nicht eingesetzt), Spatial nur an Sonderstellen.
- **Farben:** nur Titan `#660000`, Impact `#B30000` und Weiß, abgestuft allein über Deckkraft (`fill-opacity`), keine
  neuen Farbwerte. Auf Titan: Impact (leise, 1,9 : 1 gegen Titan); auf Weiß: Impact mit 8–17 % Deckkraft.
- **Immer dekorativ:** `aria-hidden="true"`, inline zusätzlich `focusable="false"`, ohne Titel und Text; Hilfsmittel
  lesen nichts vor. Im Druck ausgeblendet.

**Platzierungen**

| Ort | Fassung | Verhalten |
|---|---|---|
| Rubrikband | `band.svg`: Streifen der Kuppel, Impact auf Titan | ab 1024 px in der freien Fläche zwischen letzter Rubrik und „Mehr“, rechts vor „Mehr“; nur wenn dort mindestens 300 px frei sind (Container-Abfrage), nie unter Schrift |
| Titan-Flächen „Diese Woche“, Termine „Ab heute“ | `flaeche.svg` inline: ganze Kuppel, Impact auf Titan | unten rechts angeschnitten, über der Fläche und unter Kacheln, Titeln und Links; der Bogen steigt in einer Zone unter dem letzten Inhalt auf (Handy 34vw, Tablet 196 px, Desktop 104 px Abstand unten) |
| Kino „Im Programm“ | wie oben, `signatur--hoch` | Desktop höher, in der freien Fläche rechts neben dem großen Bild |
| Seitenköpfe: Rubrik, Kino, Termine, Kontakt, Suche, Archive; Werben, Verzeichnis, Einreichen | `hell.svg`: leise Tönung auf Weiß | rechts vom Fensterrand angeschnitten; unter 1024 px schwimmt sie rechts oben und Titel und Zeile fließen herum, ab 1024 px rechts neben der Kopfzeile (Kopf mindestens 152 px hoch). Seiten mit mittiger Spalte (Werben …) ab 1200 px. Rechtstexte ohne |
| Fuß | `band.svg` | ab 1024 px rechts in der Zeile mit Rechtlichem (Titan), am Fensterrand angeschnitten, nur bei freiem Platz |
| 404, Production („Live mit dir!“) | `raum.svg` (03 Spatial) | ganz, ohne Anschnitt und ohne Bodenschatten (3.12.0, N-13); am Handy unter dem Kopf (höchstens 340 px), ab 1024 px rechts daneben (42 %) |

Nicht eingesetzt: ein kleiner Punktbogen über Blocktiteln (die Linie in Titan gliedert schon; er hätte unruhig gewirkt).

**An jedem Post (seit 3.6.0; Luis 19./20.11.: „klein und dezent, aber auf jeden einzelnen Beitrag“).** Ein kleiner
Punktbogen unten rechts im Bild jedes Beitrags, bündig in der Ecke; die Bildkante schneidet rechts den Auslauf und unten
ein Stück vom Fuß ab.

| | |
|---|---|
| Wo | jedes Beitragsbild in einem Rahmen: Aufmacher, Bildkarten, Kacheln, Listen der Rubriken, Suche, 404, Archive, „Weiterlesen“, Kino- und Termineinträge, Zeilen der Kinotabelle (auch mit Symbolbild), Production; das Bild im Artikel (steht es nur im Text, dieses Bild) |
| Nicht | Rubrikkacheln (Navigation), Leerzustände ohne Beitrag, Seiten (Impressum, Werben …), Verzeichniseinträge, Anzeigen, Logo |
| Form | `ecke.svg`: Small-Geometrie als Mini (47 Punkte, Größen leicht gestaucht, damit sie bei 20–56 px einzeln bleiben), unter 4 KB; als CSS-Hintergrund, einmal geladen |
| Größe | 13 % der Rahmenbreite, 20 bis 56 px (Listenzeile 96 px → 20 px, Karte 340 px → 44 px, Aufmacher → 56 px) |
| Farbe | weiß, Deckkraft 95 % am Fuß bis 72 % am Auslauf, mit leisem dunklem Schein (nur Schwarz mit Deckkraft); auf hellen Bildecken `ecke-rot.svg` in Titan (Fuß) und Impact (Bogen). Die Ecke wird einmal gemessen (relative Helligkeit über 0,3) und am Anhang gemerkt |
| Titel im Bild | weiß auf dem Verlauf, ohne Schein; der Text hält rechts die Breite des Bogens + 10 px frei, so liegt der Bogen nie unter Schrift |
| Schild „Symbolbild“ | bleibt oben rechts (in kleinen Rahmen „S“); der Bogen sitzt unten rechts, beide berühren sich nie |
| Bewegung | statisch; er erscheint mit seinem Bild (Aufdecken, Steigen), mit „Bewegung reduzieren“ steht er einfach da |

Prüfung: `node wordpress/dev/bilder_pflicht.mjs` zählt je Seite und Breite, ob jedes Beitragsbild den Bogen trägt
(sichtbar, bündig unten rechts im Bild, zuoberst, ohne Text im Bild oder das Schild zu überdecken); Soll 100 %.

**Technik.** Bogen an jedem Post: `tamil_bild()` (`inc/bildkette.php`) hängt `tamil_signatur_ecke_html()`
(`<span class="signatur-ecke" aria-hidden="true">`) an jedes Beitragsbild; Option `signet => false` für die Ausnahmen,
`tamil_signatur_ecke_im_text()` für Bilder nur im Text, CSS im Abschnitt „Signet an jedem Post“.
`inc/signatur.php`: `tamil_signatur( $variante, $args )` gibt `<span class="signatur signatur--…"
aria-hidden="true">` aus, inline mit SVG nur für `flaeche` (Animation), sonst leer mit CSS-Hintergrund (zwischengespeichert,
`?ver=` im CSS bei Änderungen erhöhen). Dateien in `assets/img/signatur/` (je unter 30 KB), gebaut mit
`assets/img/signatur/bauen.py` aus `design/signature/daten/punkte.json` über den Generator
`design/signature/tamil_dots.py`. CSS: `theme.css`, Abschnitt „Signet“. Die Kuppel ragt nie aus dem Fenster: Bilder
werden in ihrem Rahmen beschnitten, die Titan-Flächen schneiden mit `overflow: hidden`; was bis an den Fensterrand
reicht, rechnet mit `100vw` und wird bei sichtbarer Bildlaufleiste von `html, body { overflow-x: clip }` abgeschnitten.

**Animation „Punkte bauen die Form auf“** (Bewegung D, nur Titan-Flächen): Beim Hineinscrollen (IntersectionObserver
wie alle Auftritte, nach dem Vorhang von „Diese Woche“) wächst jeder Punkt in der Reihenfolge `--i` vom großen linken
Fuß zum Auslauf von `scale: 0` auf 1 und blendet ein, ease-out-expo, zusammen 1,5 s (`--t-aufbau`), einmal. Nur
`scale` und `opacity`. Ohne Skript, mit „Bewegung reduzieren“ und im ersten Bildschirm steht die fertige Form still.

## Bewegung D

Nur unter `prefers-reduced-motion: no-preference`, nur `transform` (als `translate`/`scale`), `opacity` und
`clip-path`; ohne Skript und mit „Bewegung reduzieren“ ist alles sichtbar und still. Der erste Bildschirm bewegt sich
nie von selbst; was einmal erschienen ist, bleibt.

| Teil | Bewegung | Dauer |
|---|---|---|
| Kopf | „Neu“, Datum und Suche verblassen, Logo wird 0,8 und schiebt sich unter das Band (am Scrollweg) | Weg = Kopfhöhe |
| Band | Leselinie 2 px in Impact an der Unterkante des Bands in Titan wächst mit dem Lesefortschritt | ganze Seite |
| Aufmacherbild | bis 40 px langsamer als die Seite | beim Hinausscrollen |
| „Diese Woche“ | Titan-Fläche zieht von links auf, danach steigt der Inhalt | 800 ms, Inhalt ab 55 % |
| Große Kacheln | Bild deckt sich von unten auf, Maßstab 1,06 → 1, Titel zeilenweise | 750 / 1100 / 700 ms |
| Blocktitel | steigen aus ihrer Linie | 700 ms |
| Kacheln, Bildkarten, Nebenstücke, Meldungen, Listen | 16 px nach oben, einblenden, gestaffelt 60 ms je Spalte, 100 ms je Reihe; wischbare Reihen erscheinen gemeinsam | 560 ms |
| Signet auf Titan-Flächen | Punkte bauen die Form auf (vom Fuß zum Auslauf, `scale` 0 → 1) | 1500 ms |

Am Scrollweg per CSS-Scroll-Timeline (`@supports (animation-timeline: scroll())`), sonst ein passiver Scroll-Handler
mit `requestAnimationFrame`. Auftritte über IntersectionObserver (Auslöser 10 % über der Unterkante). Code:
`assets/js/app.js` (Abschnitt „Bewegung“) und `theme.css` (Abschnitt „Bewegung beim Scrollen“).

### Mehr Bewegung (Theme 4.2.0, Luis 12.12.2026)

„Generell muss auf die Seite mehr Animation rein.“ Aufbauend auf Bewegung D, weiter nur ohne „Bewegung reduzieren“,
nur `transform`/`scale`/`translate`/`opacity`, immer ease-out, nichts federt, kein Layout ändert sich. Ohne Skript und
mit „Bewegung reduzieren“ ist alles sofort sichtbar (`tests/wp/test_bewegung.py`). Neu gilt: Der Hero bewegt sich im
ersten Bildschirm von selbst (langsamer Zoom); alles andere dort steht weiter still.

| Teil | Bewegung | Dauer |
|---|---|---|
| Liste „Neueste“, kleine Kacheln der Rubrikblöcke | steigen wie die Karten, gestaffelt 60 ms | 560 ms |
| Blocktitel | die rote Linie darüber zieht von links auf | 800 ms |
| Karten und Kacheln, Überfahren | Bild auf Maßstab 1,04 (vorher 1,03 in 0,35 s), der Punktbogen in der Ecke wächst auf 1,12 mit | 600 ms |
| Hero, aktives Bild | wächst langsam auf 1,06 (Ken Burns), geht beim Wechsel zurück | 7 s hin, 0,9 s zurück |
| Hero, Text beim Wechsel | Dachzeile, Titel, Datum kommen nacheinander 12 px herauf | 560 ms, je 70 ms versetzt |
| Kopf | Glas blendet ein, sobald Inhalt darunter läuft; darunter ein weicher Schatten | 300 ms |
| Paneel „Mehr“ | öffnet 8 px von oben | 240 ms |
| Knöpfe, Social-Icons | Knopf gibt beim Drücken nach (0,97); Icon wächst beim Überfahren auf 1,08, gedrückt 0,94 | 120 / 200 ms |
| Rubriken, „Mehr“, Icons am Handy | Antippen zeigt den Zustand vom Überfahren (weiß, Tamil Dots, rote Schrift), bis 0,22 s nach dem Loslassen | Punkte 120 ms |

## Ecken und Reihen (Theme 3.9.0)

- **Radius:** `--radius` 10 px an Karten und Bildern (Aufmacher, Bildkarten, Kino- und Terminkarten als Ganzes,
  Anzeigenflächen, Artikelbild, Bilder im Text, Verzeichnisbilder); `--radius-klein` 6 px an Rubrikkacheln, den
  Bildern der Kinotabelle und (seit 3.11.0) an Bedienelementen: Felder, Knöpfe, Filter, Seitenzahlen. Ein Rahmen setzt seinen Radius über `--rahmen-r`. Punktbogen und Schild „Symbolbild“
  schließen mit der Rundung ab (angeschnitten, kein Überstand). Gerade bleiben Bänder, Kopf, Fuß und Bilder, die am
  Handy von Rand zu Rand laufen (Aufmacher, Artikelbild unter 600 px). Nur Ecken, keine runden Bildformen.
  Dieselben zwei Werte stehen in `design/tokens.css`; `tests/test_tokens_radius.py` hält beide Dateien gleich (3.15.0).
- **Rhythmus (3.11.0):** Die Rubrikblöcke der Startseite wechseln zwischen der Reihe aus vier Karten und der Bühne
  (eine große Kachel, die übrigen klein gestapelt daneben, gebaut wie die Küche); Titel auf kleinen Karten höchstens drei
  Zeilen. Kacheln einer Bühne füllen ihre Rasterzelle, das Bild wächst mit. Seit 3.12.0 (N-03, N-08) sind alle Bühnen
  gleich gebaut (Küche und Rubriken: eine Größe, eine Schrift), Titel der kleinen Karten ganz ohne Kürzung. Eine
  einzelne letzte Karte steht in normaler Breite, nie über die ganze Zeile aufgezogen (N-04).
- **Reihen:** Karten einer Reihe sind gleich hoch und schließen unten bündig: gleiches Bildformat je Reihe, Titel unten
  im Bild, der Vorspann darunter hält immer drei Zeilen Platz; in „Diese Woche“ ist die Kinokarte neben den Terminen so
  hoch wie diese; Terminkarten einer Reihe haben gleich hohe Bildflächen. Prüfung: `node wordpress/dev/kartenhoehe.mjs
  <basis-url>` (je Reihe Ober- und Unterkante und Unterkante der Bildfläche ≤ 1 px; Bühnen je Spalte).
- **Bildkanten auf gemeinsamen Linien (3.17.1; Luis, 22.11.2026: „Das muss alles auf einer Höhe sein“):** In jedem
  mehrspaltigen Block der Startseite beginnen die Bilder aller Spalten auf einer Linie, und das letzte Bild jeder Spalte
  endet auf einer Linie. Text unter einem Bild (Vorspann, Ort, Städte) steht unter dieser Linie und verschiebt keine
  Bildkante; Überschriften stehen über der gemeinsamen Oberkante. Alle Blöcke teilen die linke und rechte Kante der
  Inhaltsbreite. Prüfung: `node wordpress/dev/kantenlinie.mjs <basis-url>` (Startseite und `/?probe=ausgabe` bei 820,
  1280 und 1440 px, Abweichung ≤ 1 px). Geht hier vor „Karte schließt unten bündig“: Bündig ist das Bild, nicht das
  Textfeld darunter.

## Wow-Aufmacher „Punkt für Punkt zum Bild“ (Theme 3.10.0, überarbeitet 3.11.0)

- **Wo:** nur der Aufmacher der Startseite, nur mit eigenem Foto (kein Symbol-, Pool- oder Filmbild, keine
  Titelkarte, kein Band), dessen Originalfoto mindestens 960 px breit ist (`inc/wow.php`). Die Fensterbreite spielt
  keine Rolle: die Decke läuft am Handy, Tablet und Desktop. Sonst der normale Aufmacher.
- **Was:** Über dem Foto (`<img>`, `fetchpriority="high"`) liegt ein `<canvas>` in Titan mit den 238 Punkten des
  Masters „Tamil Dots 04A“ als Fenster aufs echte Foto. Die Form steht mittig über dem Titelfeld und berührt den Titel
  nie; Dachzeile und Titel stehen von Anfang an unten auf der Decke (weiß auf Titan 13,4 : 1). Seit 3.11.0 ist die
  Kuppel größer (Handy 98 %, sonst 90 % der Breite) und am Anfang schon halb geöffnet, so dass das Motiv sofort zu
  erkennen ist (Titan im ersten Bildschirm samt Band: 390 × 844 34 %, 1280 × 800 26 %). Beim Scrollen bleibt das Bild
  am Handy und am Desktop unter dem Band stehen (35 % einer Bildschirmhöhe, mindestens 260 px), am Desktop steht
  „Weitere Meldungen“ mit; am Tablet steht nichts fest, der Weg ist 60 % der Rahmenhöhe. Punkte und Titelfeld lösen
  sich über denselben Weg auf, der Titel liegt danach auf dem Verlauf des Fotos, der Punktbogen erscheint.
  Zurückscrollen spielt es rückwärts. Nur Bild, Titel und Vorspann sind Link, nicht die leere Fläche des Wegs.
- **Titel:** nie gekürzt und nie getrennt (seit 3.11.1, N-02; `hyphens: manual`): bis 60 Zeichen 26 px am Handy und
  38 px am Desktop, darüber zwei kleinere Stufen (über 60 und über 90 Zeichen, `titel--mittel`, `titel--klein`).
- **Rahmen:** am Handy hochkant (bis 116 vw, höchstens Bildschirm minus Band; der Vorspann steht über der festen
  Anzeige), von Rand zu Rand; ab 600 px 60 vw, ab 1024 px 420 bis 620 px hoch, mit dem Radius des Aufmachers.
- **Ruhe:** Ohne Skript, ohne Canvas und mit „Bewegung reduzieren“ steht sofort das fertige Foto mit Titel. Bewegung D
  ist für diesen Aufmacher aus. Der erste Bildschirm bewegt sich nie von selbst.
- **Abschalten:** Customizer (Tamil.de → Startseite → „Wow-Aufmacher“, **seit 3.13.1 Standard aus**, Entscheidung von Luis vom 21.11.) oder Filter `tamil_wow_aufmacher`.
- **Technik:** `assets/js/wow.js` (17 KB, 6,9 KB gepackt, Punktdaten darin), nur auf der Startseite, `defer`; ein
  Skript im Kopf setzt `wow-an`. Die Decke zeichnet ruhend höchstens zweifach, in Bewegung mit rund 250 000 Bildpunkten.

## Raster

Inhalt höchstens 1280 px, Rand 16 / 24 / 40 px (ab 600 / 1024 px). Desktop-Startseite: Aufmacher und 388 px
Meldungen mit 32 px Abstand; „Diese Woche“ dreispaltig. Brüche bei 600 und 1024 px.

## Instagram-Bibliothek (seit Theme 4.4.0)

Seite `/reels/` und wischbare Reihe „Reels“ auf der Startseite. Karten im Hochformat 9 : 16 mit Datum und Titel im Bild,
Punktbogen und rundem roten Abspielzeichen oben links (nur Reels). Raster 2 / 3 / 4 Spalten (Handy / Tablet / Desktop).
Filter Reels, Beiträge, Alle als Verweise. Abspielen in einem Feld über der Seite (`<dialog>`), erst nach Klick.
