# Design – Tamil.de: Nachrichten-Layout (Theme 4.0.0)

> **Stand 3.12.2026 (Theme 4.0.0):** Auftrag von Luis: „komplett danach umbauen jetzt sofort“ (Vorlage: TemplateMonster
> 83334, WordPress-Theme „Satellex, News Blog“), dazu fünf Bildschirmfotos der Demo mit den Worten „für unser Design
> einsetzen. So.“ Das Theme folgt jetzt **Aufbau und Anmutung** dieser Vorlage, mit eigenem Code; aus der Vorlage
> stammen weder Code noch Bilder, Texte oder der Name. Bauvorgabe: `design/richtungen/satellex/vorgabe.md`,
> Entscheidung: `docs/entscheidungen.md` (3.12.2026).
>
> **Abgelöst** sind damit aus „klar2“ (16.11. bis 22.11.2026): der Titel im Bild an jedem Anreißer (20.11.), das
> dunkelrote Rubrikband über die volle Breite, die Titan-Flächen „Diese Woche“ und „Ab heute“, die Rubrikkacheln mit
> Bild, die runden Ecken (21.11.), die Bewegung „Variante D“, der Wow-Aufmacher und die vier Startseiten-Proben
> (21./22.11.). Die Abschnitte dazu sind aus diesem Dokument entfernt; ihr Stand steht im Entscheidungslog und in der
> Git-Geschichte (Theme 3.17.1).
>
> **Es bleibt:** Farben, Logo, Schrift (Abschnitte unten, unverändert), der Punktbogen „Tamil Dots“ in jedem
> Beitragsbild, die Bildkette mit Schild „Symbolbild“ und Nachweisen, die Werbeplätze nach F3, die Pflichten
> (WCAG 2.2 AA, Fließtext am Handy 18 px, Tippflächen 44 px, kein seitliches Scrollen, `prefers-reduced-motion`).

**Idee:** eine klassische, aufgeräumte Nachrichtenseite: viel Weiß, schwarze fette Titel, kleine graue Metazeilen,
kleine schwarze Schilder, feine Linien, alles eckig, keine Schatten. Farbe steht nur an wenigen Stellen: Titan Red für
das Schild „Neu“, den Kasten zum WhatsApp-Kanal, die Linie unter der aktiven Rubrik und die Linie am Fuß; Impact Red
beim Überfahren und für Links im Text. Die Wiedererkennung trägt der Punktbogen in jedem Bild.

## Farben

Markenfarben von Luis (19.11.2026), unverändert. Im Nachrichten-Layout (seit 4.0.0) ist Weiß die Fläche, Schwarz die
Schrift; Titan und Impact stehen nur als Akzente (der Richtwert „35 % Titan“ aus klar2 gilt für dieses Layout nicht mehr). Die vier Markenwerte stehen als Hex im CSS, damit sie exakt so erscheinen (oklch nur im Kommentar). Keine
weiteren Markenfarben (kein Orange, Pink, Gold, Violett); Grauwerte und die Fehlerfarbe sind neutral bzw. semantisch
benannt. Quelle: `theme.css` (Abschnitt Tokens), `design/tokens.css`; `theme.json` trägt dieselben Hex-Werte.

| Token | Wert | Rolle |
|---|---|---|
| `--tamil-color-background` (`grund`, `weiss`) | `#FFFFFF` | Seitengrund |
| `--tamil-color-primary` (`titan`) | `#660000` | Schild „Neu“, Kasten zum WhatsApp-Kanal, Linie unter der aktiven Rubrik, Linie links in „Empfohlen“, Linie am Fuß, Knöpfe, aktive Seitenzahl, Schild „Symbolbild“ |
| `--tamil-color-accent` (`rot`) | `#B30000` | Überfahren (Titel, Links, Knöpfe), Links im Text, Fehler |
| `--tamil-color-text` (`tinte`) | `#000000` | Schrift auf Weiß, dunkle Leiste im Kopf, Rubrik-Schilder, durchgehende Linien, Rahmen der Kästen, Fuß |
| `titan-tief` | `#520000` | Ableitung (Titan mit 20 % Schwarz), derzeit ohne Einsatz |
| `neutral-flaeche` (`flaeche`) | `#F2F2F2` | Bildgrund beim Laden, Hinweise, Meldungen der Formulare |
| `neutral-linie` (`linie`) | `#D9D9D9` | Trennlinien zwischen Zeilen |
| `neutral-leise` (`leise`) | `#555555` | Datum, Orte, Nachweise, Beschriftungen, „Anzeige“ |
| `neutral-hell-leise` (`hell-leise`) | `#CCCCCC` | Nebeninfos im dunklen Fuß |
| `status-fehler` | = Impact | Formularfehler (Text, Rand) |
| Punktbogen | Weiß bzw. Titan und Impact | in jedem Beitragsbild (Abschnitt „Punktbogen“); keine eigenen Farbwerte |

Kontraste (WCAG 2.2 AA): Schwarz auf Weiß 21 : 1, Weiß auf Schwarz 21 : 1, Weiß auf Titan 13,4 : 1, Impact auf Weiß
7,2 : 1, `#555` auf Weiß 7,5 : 1, `#CCC` auf Schwarz 13,1 : 1. Die aktive Rubrik ist fett und trägt eine Linie in Titan;
der Zustand hängt so nicht allein an einer Farbe. Der einzige Verlauf liegt unter Datum und Titel im großen Bild
(durchsichtig nach Schwarz). Alles eckig, keine Schatten, nichts gedreht. Anzeigen bleiben neutral, damit sie sich
vom redaktionellen Teil abheben.

## Logo (seit 20.11.2026)

Das neue Logo von Luis, **genau so übernommen**, auch die Schreibweise: „tamil“ in Rot, „.de“ in Dunkelgrau, darunter
„portal • lifestyle • entertainment“ und „& KOMMUNITYPLATTFORM DER COMMUNITY“. Kein Neuzeichnen, kein Vektor-Nachbau,
Farben aus der Vorlage.

- **Quelle:** `design/inhalte/logo-2026-11.webp` (1969 × 799, weißer Grund). `design/inhalte/logo_freistellen.py`
  stellt den Grund je Bildpunkt frei (Lage zwischen Weiß und der Druckfarbe = Deckkraft; voll deckende Punkte behalten
  ihre Farbe) und schneidet ohne Rand zu. Auf Weiß weicht das Ergebnis im Mittel um 1 von 255 von der Quelle ab.
- **Dateien:** `design/inhalte/logo.png` (1920 × 695, Social und Druck), im Theme `assets/img/logo.webp` (199 × 72),
  `logo-2x.webp` (398 × 144, unter 30 KB) per `srcset`, `logo.png` (398 × 144) für Schema und als Rückfall.
- **Kopf:** 56 / 64 / 72 px hoch (Handy / Tablet / Desktop), damit „portal • lifestyle • entertainment“ lesbar bleibt
  (die Zeile ist rund ein Sechstel der Logohöhe); die Zeile „& KOMMUNITYPLATTFORM …“ ist im Kopf nur angedeutet, so
  ist sie in der Vorlage angelegt. **Fuß:** 56 px. `alt="tamil.de"`, Breite und Höhe aus der Datei.
- **Teilenbild** `assets/img/teilen.jpg` (1200 × 630, `design/inhalte/teilen_bauen.mjs`) und `screenshot.jpg` zeigen
  das neue Logo; die Social-Muster (`design/social/`) ebenso.
- **Favicon und App-Icon „t.“** bleiben vorerst (offene Frage an Luis).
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


## Raster

- Inhalt höchstens **1200 px**, Rand 16 / 24 / 32 px (ab 600 / 1024 px). Alle Blöcke teilen die linke und die rechte
  Kante.
- Ab 1024 px zweispaltig, wo eine Seitenspalte steht: **Hauptspalte und Seitenspalte 276 px**, Abstand 34 px
  (`.zweispaltig`). Darunter einspaltig; die Seitenspalte folgt der Hauptspalte.
- Kartenraster (`.raster`): Handy eine Spalte, ab 600 px zwei, ab 1024 px drei; Abstand 24 px quer, 44 px längs.
  **Keine Löcher:** eine einzige Karte steht quer (Bild links, Text rechts), zwei teilen sich die Breite, am Tablet
  steht bei ungerader Zahl die letzte Karte quer über beide Spalten.
- Jeder Abschnitt (`.abschnitt`) beginnt mit der gepunkteten Doppellinie; Abstand zwischen Abschnitten 40 px (Handy)
  bis 52 px.
- Radius 0 (`--radius`, `--radius-klein` in `design/tokens.css` und im Theme; `tests/test_tokens_radius.py`).
- **Bildkanten auf gemeinsamen Linien** (Luis, 22.11.2026): In jedem mehrspaltigen Block liegen die Oberkanten der
  Bilder und die Unterkante des letzten Bilds jeder Spalte auf einer Linie. Der Aufmacher und die drei Bildzeilen
  daneben sind dafür gleich hoch (das Aufmacherbild wächst mit, mindestens 4:3). Messung:
  `wordpress/dev/kantenlinie.mjs`, `wordpress/dev/kartenhoehe.mjs`.

## Bausteine

- **Kopf:** dünne schwarze Leiste (Datum mit Uhr-Zeichen, rechts die hinterlegten Kanäle als Text); weiße Fläche mit
  Lupe links, Logo mittig, rechts der umrandete Knopf „WhatsApp-Kanal“ (kein Newsletter; ohne hinterlegten Kanal
  „Termin einreichen“); darunter die mittige Rubrikzeile (15 px, normale Stärke) mit durchgehender schwarzer Linie.
  Die Rubrikzeile bleibt beim Scrollen stehen (weiß); ab 1200 px erscheint links das kleine Logo. Am Handy und Tablet
  läuft die Liste seitlich, „Mehr“ (Suche, Dienste, Kanäle) steht rechts fest. Keine Anmeldung, keine erfundenen Kanäle.
- **Zeile „Neu“:** zwischen zwei Linien; Schild in Titan mit Pfeilspitze, Datum, Schlagzeile, zwei umrandete Pfeile zum
  Blättern durch bis zu vier neueste Beiträge (ohne Skript steht die erste da).
- **Karten** (`tamil_karte()` in `inc/anreisser.php`, Attribut `data-karte`): jede Karte ist ein einziger Link.

  | Art | Aufbau | Wo |
  |---|---|---|
  | `aufmacher` | Bild links (4:3), rechts Titel (bis 36 px, 800), Vorspann grau, Datum; am Handy Bild oben | Startseite, Rubrik Seite 1 |
  | `oben` | Bild 5:4, schwarzes Rubrik-Schild oben links auf dem Bild, darunter Datum mit Kalender-Zeichen und Titel | Raster überall |
  | `links` | Bild links, rechts Datum, Titel, Vorspann | Listen: Rubrik, Suche, Archive |
  | `mini` | quadratisches Bild (76 bis 108 px), daneben Datum und Titel | neben Aufmacher und großem Bild, Seitenspalte |
  | `text` | reine Textzeile: Schild, Titel, optional Vorspann, Datum; kein Bild | Textspalten, „Empfohlen“ |
  | `imbild` | großes Bild 6:5, Datum und Titel weiß im Bild auf dem Verlauf | Block „groß + Bildzeilen“ (die eine Ausnahme) |

  Titel werden nie mit „…“ abgeschnitten. Jede Bildkarte trägt den Punktbogen unten rechts und, wenn nötig, das Schild
  „Symbolbild“ oben rechts.
- **Abschnittskopf:** `h2.block-titel` (21 bis 24 px, 750), ohne Linie darunter; rechts optional ein Textlink.
- **Seitenspalte** (`template-parts/seitenspalte.php`): Kasten in Titan zum WhatsApp-Kanal (Überschrift, ein Satz, ein
  weißer Knopf; kein Formular), gerahmte Kästen mit Bildzeilen und „Empfohlen“ (Textliste mit 2 px Linie in Titan
  links), „Folgen“ mit den hinterlegten Kanälen. Im Artikel oben der Werbeplatz „Half Page“ (F3).
- **Fuß:** schwarze Fläche über die volle Breite, oben 4 px Linie in Titan; Logo auf weißem Feld, Rubriken, Dienste,
  Kanäle, Bildnachweise der Seite, Zeile mit Rechtlichem.
- **Rubriken als Linkzeile** (`tamil_kacheln()`): reine Textlinks unter Rubrik, Suche und 404 (früher Bildkacheln).

## Seiten

- **Startseite:** Aufmacher mit drei Bildzeilen; Hauptspalte mit vier Textspalten und „Neu bei tamil.de“ (sechs Karten),
  Seitenspalte; Werbeplatz 01; „Diese Woche“ (hell: „Im Kino“, „Termine“); „Tamil in meiner Stadt“ (hell, Stadtwahl
  ohne Standortabfrage); „Küche“ als großes Bild mit Bildzeilen; Billboard; Rubrikblöcke im Wechsel Dreierraster,
  großes Bild mit Bildzeilen, Dreierraster, Textspalten. Kein Beitrag doppelt im selben Abschnitt.
- **Rubrik, Suche, Archive:** Seitenkopf, in der Hauptspalte (Rubrik Seite 1: Aufmacher der Rubrik, Werbeplatz 01) die
  Liste mit Seitennavigation, rechts die Seitenspalte.
- **Artikel:** Rubrik-Schild, Titel (bis 44 px), Vorspann, Metazeile (Datum, Lesezeit, „Per WhatsApp teilen“) über dem
  Bild; Bild mit Punktbogen und Nachweis; Lesespalte höchstens 680 px (etwa 70 Zeichen), Fließtext 18 px am Handy,
  19 px ab 1024 px; Termin, Quelle, Schlagworte, Teilen, Redaktion; Seitenspalte; Werbeplatz 01; „Weiterlesen“.
- **Kino, Termine:** Karten im Raster („Im Programm“, „Ab heute“, Monate), Kino „Nach Stadt“ als Tabelle, Filter als
  eckige Knöpfe; keine Titan-Fläche.
- **Verzeichnis, Werben, Einreichen, Kontakt, Rechtstexte, 404:** Kopf, Raster und Typo wie oben; die Funktionen kommen
  unverändert aus dem Plugin `tamil-site`.

## Punktbogen „Tamil Dots“

- Unten rechts in **jedem Beitragsbild** (`.signatur-ecke`, `inc/signatur.php`): weiß mit weichem dunklem Schein auf
  dunklen Bildecken, Titan und Impact auf hellen; Breite 13 % des Rahmens, 20 bis 56 px.
- **Grenze:** In Rahmen unter 120 px Breite (die kleinen quadratischen Vorschaubilder) entfällt er, weil die Punkte
  dort nicht mehr einzeln lesbar sind. Listen am Handy zeigen ihr Bild deshalb 120 px breit.
- Nicht an Leerzuständen, Seiten, Verzeichniseinträgen, Anzeigen und nie am Logo.
- Die früheren Platzierungen als Hintergrund (Band, Seitenköpfe, Titan-Flächen, Fuß, 404, Production) gibt es seit
  4.0.0 nicht mehr; die Dateien liegen weiter in `assets/img/signatur/`.

## Bewegung

Ruhig und nur ohne „Bewegung reduzieren“: Karten, die beim Laden unter dem Bildschirm liegen, blenden beim ersten
Erscheinen einmal ein (0,5 s, 12 px); Bilder zoomen beim Überfahren leicht im Rahmen; unter der Rubrik wächst beim
Überfahren die Linie in Titan (statt der Punkte im dunkelroten Band). Die Stadtwahl blendet kurz um (160 ms).

## Prüfung

`wordpress/dev/bilder_pflicht.mjs` (jeder Anreißer mit Bild, Punktbogen, verlinkter Titel am Bild; Textzeilen und kleine
Bilder getrennt gezählt), `kantenlinie.mjs`, `kartenhoehe.mjs`, `ueberdeckung.mjs`, `tests/wp/test_startseite_layout.py`,
`tests/wp/test_seitentypen_layout.py`.
