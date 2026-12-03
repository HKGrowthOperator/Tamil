# Bauvorgabe „Nachrichten-Layout nach Vorlage“ (Theme 4.0.0)

Auftrag von Luis, 3.12.2026: „komplett danach umbauen jetzt sofort“ (Vorlage: TemplateMonster 83334, WordPress-Theme
„Satellex, News Blog“). Nachgebaut werden **Aufbau und Anmutung**, mit eigenem Code. Aus der Vorlage stammen weder
Code noch Bilder, Texte oder der Name. Kein Elementor, keine Jet-Plugins.

## Was von der Vorlage zu sehen war

Die Live-Demo und die Produktseite verweigern den Abruf (402/403); das wurde nicht umgangen. Grundlage ist nur das eine
öffentliche Vorschaubild (1200 × 627, zwei schräg gestellte Ansichten der Startseite). Das Bild liegt nicht im Repo.

| Gesehen (Startseite, Desktop) | Abgeleitet (nicht zu sehen) |
|---|---|
| dünne dunkle Leiste, Logo mittig, schmale mittige Navigation, feine graue Linien | Handy-Layout, stehende Leiste beim Scrollen |
| Zeile „Trending“ mit kleinem Schild | Rubrik-, Such- und Archivseite |
| Aufmacher: Bild links, Titel, Vorspann und Datum rechts daneben | Artikelseite |
| Seitenspalte: kleine quadratische Vorschaubilder mit Titel, farbiger Kasten, Textliste „Recommended“ | Kino, Termine, Verzeichnis, Werben, Kontakt, 404 |
| Reihe reiner Text-Schlagzeilen mit Rubrik-Schild und Datum | genaue Maße, Abstände und Schriftgrößen |
| Abschnitte mit schlichter Überschrift, Karten in drei Spalten (Bild oben, Schild auf dem Bild, Titel, Datum) | |
| ein großes Bild mit Titel im Bild neben kleinen Bild-Text-Zeilen; dunkler Fuß | |

## Raster

- Inhalt höchstens **1200 px**, Ränder 16 px (Handy), 24 px (ab 600 px), 32 px (ab 1024 px). Alle Blöcke teilen die
  linke und die rechte Kante.
- Zweispaltig ab 1024 px: **Hauptspalte + Seitenspalte 300 px**, Abstand 40 px (`.zweispaltig`). Darunter einspaltig,
  die Seitenspalte folgt der Hauptspalte.
- Kartenraster: Handy 1 Spalte, ab 600 px 2, ab 1024 px 3 (`.raster`). Abstand 24 px quer, 32 px längs.
- Abstand zwischen Abschnitten 40 px (Handy) bis 56 px (Desktop).
- Radien: `--radius` 4 px (Bilder, Karten, Kasten), `--radius-klein` 3 px (Schilder, Bedienelemente).

## Kopf

1. Dünne dunkle Leiste (Schwarz): Datum links, rechts „Termin einreichen“ und „Suche“.
2. Logo mittig auf Weiß.
3. Navigation mittig, 14 px, Versalien nein, feine Linie darüber und darunter; aktive Rubrik mit Linie in Titan. Am
   Handy und Tablet seitlich wischbar, „Mehr“ bleibt rechts stehen.
4. Beim Scrollen bleibt die Navigation stehen (weiß, feine Linie, kleines Logo links).
5. Darunter die Zeile „Neu“ (Schild in Impact Red, bis zu zwei neueste Schlagzeilen): die bisherige Top-News-Zeile.

## Kartenarten (`inc/anreisser.php`, `tamil_karte()`)

| Art | Aufbau | Wo |
|---|---|---|
| `aufmacher` | Bild links (58 %, 4:3), rechts Schild, Titel, Vorspann, Datum; am Handy Bild oben | Startseite, Rubrik Seite 1 |
| `oben` | Bild 3:2 oben, Rubrik-Schild oben links auf dem Bild, darunter Titel, optional Vorspann, Datum | Raster überall |
| `links` | Bild links (3:2), rechts Titel, Vorspann, Datum | Listen (Rubrik, Suche, Archiv) |
| `mini` | kleines quadratisches Bild, Titel und Datum daneben | Seitenspalte, neben dem großen Bild |
| `text` | nur Text: Schild, Titel, Datum (gekennzeichnet mit `data-karte="text"`) | Textreihe, „Empfohlen“ |
| `imbild` | großes Bild mit Titel im Bild (die eine Ausnahme der Vorlage) | Block „groß + Zeilen“ (Küche, jede zweite Rubrik) |

Jede Karte ist ein einziger Link. Jede Bildkarte trägt den Punktbogen (`.signatur-ecke`) unten rechts und, wenn
nötig, das Schild „Symbolbild“ oben rechts. Titel werden nie mit „…“ abgeschnitten.

## Abschnittskopf

`h2.block-titel`: 20 bis 22 px, fett, schwarz, darunter eine graue Linie über die Breite mit einem kurzen Stück in
Titan unter dem Wort. Rechts optional ein Textlink („Alle Beiträge“).

## Seitenspalte (`template-parts/seitenspalte.php`)

1. „Aktuell“: Liste aus Mini-Karten.
2. WhatsApp-Kasten in Titan (vorhandene Einstellung `whatsapp_kanal`/`whatsapp`; ohne Adresse entfällt er). Kein
   Newsletter, kein Formular.
3. „Empfohlen“: reine Textliste.
4. Im Artikel zusätzlich oben der Werbeplatz „Half Page“ (F3: Seitenspalte neben dem Artikel, ab 1024 px). Auf
   anderen Seiten steht in der Seitenspalte keine Werbung; F3 nennt dort keinen Platz.

## Fuß

Dunkel (Schwarz), Schrift weiß und hellgrau: Logo auf weißem Feld mit Unterzeile, Rubriken, Dienste, Folgen; darunter
Bildnachweise der Seite und die Zeile mit Rechtlichem. Werbeplatz „Fuß“ darüber, Handy-Leiste darunter (F3).

## Typo (Libre Franklin)

| Stufe | Wert |
|---|---|
| Aufmacher-Titel | `clamp(26px, 1.2rem + 1.6vw, 38px)`, 750 |
| Artikeltitel | `clamp(28px, 1.3rem + 2vw, 44px)`, 750 |
| Seitentitel | `clamp(28px, 1.3rem + 1.6vw, 40px)`, 750 |
| Kartentitel `oben` | `clamp(18px, 1rem + 0.3vw, 20px)`, 700 |
| Kartentitel `links` | `clamp(19px, 1rem + 0.6vw, 24px)`, 700 |
| Mini und Text | 16 px, 650 |
| Abschnittskopf | `clamp(20px, 1.1rem + 0.4vw, 23px)`, 750 |
| Vorspann, Fließtext | 17 px in Karten; Artikel 18 px am Handy, 19 px ab 1024 px |
| Metazeile, Schild | 13 px; Schild 12 px, 650, Versalien mit 0,04em |

## Farben

Unverändert: Weiß, Schwarz, Titan `#660000`, Impact Red `#B30000`, neutrale Tokens. Das Blau der Vorlage wird Titan
(Schilder, Linien, Kasten) bzw. Impact Red (Schild „Neu“, Überfahren). Keine neue Farbe, keine großen Farbflächen.

## Startseite, Reihenfolge

1. Zeile „Neu“ (im Kopf).
2. Aufmacher, darunter Textreihe (drei Meldungen), darunter „Top-Meldungen“ (bis sechs Karten `oben`); rechts die
   Seitenspalte.
3. Werbeplatz Leaderboard.
4. „Diese Woche“ (hell): „Im Kino“ und „Termine“ als Karten `oben` in drei Spalten.
5. „Tamil in meiner Stadt“ (hell): Stadtwahl, Kino, Termine, Geschichten.
6. „Küche“: großes Bild mit Titel im Bild, daneben bis zu drei Mini-Zeilen.
7. Werbeplatz Billboard.
8. Rubrikblöcke: abwechselnd drei Karten `oben` und „groß + Zeilen“.

Am Handy dieselbe Reihenfolge einspaltig; die Seitenspalte steht nach „Top-Meldungen“.

## Weiterverwendet

`tamil_start_auswahl()` (um `seite` und `empfohlen` ergänzt), `tamil_woche_auswahl()`, `tamil_stadt_daten()` mit
`stadt-start.js` und `stadt.js`, Bildkette (`inc/bildkette.php`), Signet (`inc/signatur.php`), Kino- und
Terminbausteine (`inc/bausteine.php`), Werbeplätze des Plugins, Suche, SEO, Schema, Customizer.

## Entfällt

Die vier Startseiten-Proben, der Wow-Aufmacher, das dunkelrote Rubrikband, die Titan-Flächen „Diese Woche“ und „Ab
heute“, die Rubrikkacheln mit Bild (jetzt eine schlichte Linkzeile), die Bewegung „Variante D“ (ersetzt durch ein
ruhiges Einblenden der Karten und die Linie unter der Rubrik beim Überfahren).
