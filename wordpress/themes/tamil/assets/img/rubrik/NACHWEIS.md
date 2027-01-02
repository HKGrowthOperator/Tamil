# Rubrik-Pool (Symbolbilder für Beiträge ohne eigenes Foto)

Je Rubrik echte Fotos von Wikimedia Commons (nur CC0, CC BY und CC BY-SA) und seit 21.11.2026 KI-generierte
Symbolbilder (Entscheidung in `docs/entscheidungen.md`); eine Rubrik ohne eigene Bilder nimmt den allgemeinen
Pool, Nachrichten nie ein KI-Bild. Commons: Urheber, Lizenz und Lizenz-Adresse hat
`design/inhalte/bildpool/holen.py` aus der Dateiseite auf Commons gelesen (Abruf 2026-11-17) bzw. aus `design/inhalte/rueckblick/rueckblick.json` übernommen (dort beim Rückblick aus der Commons-API); Beleg je Bild in `design/inhalte/bildpool/bildpool.json`. Auf
960 px Breite verkleinert, höchstens auf 4:3 zugeschnitten (WebP, Qualität 78). Am Bild steht „Symbolbild“, im
Fuß der volle Nachweis mit Links und „zugeschnitten“. KI-Bilder: ohne erkennbare Personen, Marken, Schrift oder
nachgestellte Ereignisse, Nachweis „Symbolbild: KI-generiert · Tamil.de“; Prompt und Modell je Bild in
`design/inhalte/bilder-lauf/pool/liste.md`.

| Datei | Rubrik | Nachweis | Lizenz | Dateiseite bzw. Quelle im Repo |
|---|---|---|---|---|
| `news-1.webp` | Nachrichten | Foto: Jörg Braukmann / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Reichstagsgeb%C3%A4ude_von_Westen.jpg |
| `news-2.webp` | Nachrichten | Foto: Ewe vonDetten / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Am_Markt_01_-_Rathaus.jpg |
| `news-3.webp` | Nachrichten | Foto: ANKAN / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Bandaranaike_International_Airport_(2).jpg |
| `news-8.webp` | Nachrichten | Foto: www.Pixel.la Free Stock Photos / Wikimedia Commons, zugeschnitten | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | https://commons.wikimedia.org/wiki/File:Hands-coffee-smartphone-technology_(23698591814).jpg |
| `entertainment-1.webp` | Entertainment | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/entertainment/konzert-publikum.jpg` |
| `entertainment-2.webp` | Entertainment | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/entertainment/mikrofon-buehne.jpg` |
| `entertainment-3.webp` | Entertainment | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/entertainment/mischpult.jpg` |
| `entertainment-4.webp` | Entertainment | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/entertainment/mridangam-haende.jpg` |
| `events-1.webp` | Events | Foto: D Neethidoss / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Kovagam_koothandavar_temple.jpg |
| `events-9.webp` | Events | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/events/kolam-haustuer.jpg` |
| `events-2.webp` | Events | Foto: Rainer Halama / Wikimedia Commons, zugeschnitten | [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/) | https://commons.wikimedia.org/wiki/File:Hamm_Tempelfest_2118.jpg |
| `events-10.webp` | Events | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/events/oellampen-reihe.jpg` |
| `events-3.webp` | Events | Foto: SathiyaSundar / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Theer_the_Temple_Car.jpg |
| `events-11.webp` | Events | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/events/festsaal-vorbereitet.jpg` |
| `events-4.webp` | Events | Foto: Artep ^_^ from München, Germany / Wikimedia Commons, zugeschnitten | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | https://commons.wikimedia.org/wiki/File:Rock_am_See,_B%C3%BChne_2006.jpg |
| `events-12.webp` | Events | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/events/blumengirlanden.jpg` |
| `events-5.webp` | Events | Foto: Rainer Halama / Wikimedia Commons, zugeschnitten | [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/) | https://commons.wikimedia.org/wiki/File:Hamm_Tempelfest_2185.jpg |
| `events-6.webp` | Events | Foto: ChanakaW / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Sri_Muthumariamman_Temple(Hindu_temple)_Teru_Festival_Chariot.jpg |
| `events-7.webp` | Events | Foto: Lear 21 / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:KDK_in_B_2025_03.jpg |
| `events-8.webp` | Events | Foto: Seelit2004 / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Thaipusam_Festival_The_Golden_Chariot.jpg |
| `community-1.webp` | Community | Foto: 18quirl08 / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Sri_Ganesha_Hindutempel_1_Berlin_2026.jpg |
| `community-3.webp` | Community | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/community/gopuram-grauer-himmel.jpg` |
| `community-2.webp` | Community | Foto: Rainer Halama / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Hamm-Tempel-Farbgestaltung2014-11-02-13-07.jpg |
| `community-5.webp` | Community | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/community/klassenzimmer-tamilschule.jpg` |
| `community-6.webp` | Community | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/community/tee-vereinsheim.jpg` |
| `kueche-1.webp` | Küche | Foto: KARTY JazZ / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Veg_Full_Meals_in_Tamil_Nadu.JPG |
| `kueche-4.webp` | Küche | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kueche/dosa-pfanne.jpg` |
| `kueche-2.webp` | Küche | Foto: Janice99999999999 / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Kottu.jpg |
| `kueche-5.webp` | Küche | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kueche/idli-sambar.jpg` |
| `kueche-3.webp` | Küche | Foto: Dan arndt / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Chicken_Kottu.jpg |
| `kueche-6.webp` | Küche | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kueche/gewuerzdose.jpg` |
| `kueche-7.webp` | Küche | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kueche/filterkaffee.jpg` |
| `kino-1.webp` | Kino | Foto: Tuxyso / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Lichtburg-Essen-Kinosaal-2025.jpg |
| `kino-9.webp` | Kino | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kino/publikum-leinwandlicht.jpg` |
| `kino-2.webp` | Kino | Foto: Elisabeth S. Meyer-Lassahn / Wikimedia Commons, zugeschnitten | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | https://commons.wikimedia.org/wiki/File:ESML_Eden-Lichtspiele_L%C3%BCbeck_Projektor.jpg |
| `kino-10.webp` | Kino | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kino/projektorstrahl.jpg` |
| `kino-3.webp` | Kino | Foto: Taskmanager117 / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Kinosaal_Savoy_Filmtheater.jpg |
| `kino-11.webp` | Kino | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kino/popcorn-foyer.jpg` |
| `kino-4.webp` | Kino | Foto: Linie29 / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Lichtspiele_Zell_am_See.JPG |
| `kino-12.webp` | Kino | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kino/kinoeingang-abend.jpg` |
| `kino-5.webp` | Kino | Foto: an-d / Wikimedia Commons, zugeschnitten | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | https://commons.wikimedia.org/wiki/File:Doberan_Kamp-Theater_Kinosaal_1.jpg |
| `kino-6.webp` | Kino | Foto: Pedro s.l.i. ger / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Zeughauskino_Leinwand_(2).jpg |
| `kino-7.webp` | Kino | Foto: Schlachthof Soest / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Innenansicht_Kinosaal_%22SchlachthofKino%22.jpg |
| `kino-8.webp` | Kino | Foto: Rialto Lichtspiele / Wikimedia Commons, zugeschnitten | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | https://commons.wikimedia.org/wiki/File:RIALTO_Lichtspiele_Kinosaal_-_Leinwand_im_R%C3%BCcken.jpg |
| `sport-1.webp` | Sport | Foto: Vincenzo.togni / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:The_Stade_Municipal_of_Yverdon_in_2022.jpg |
| `sport-2.webp` | Sport | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/sport/kricket-ausruestung.jpg` |
| `sport-3.webp` | Sport | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/sport/fussball-vereinsplatz.jpg` |
| `sport-4.webp` | Sport | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/sport/sporthalle-hallenfussball.jpg` |
| `sport-5.webp` | Sport | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/sport/karate-guertel.jpg` |
| `kultur-1.webp` | Kultur | Foto: Roland zh / Wikimedia Commons, zugeschnitten | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | https://commons.wikimedia.org/wiki/File:Arulmigu_Sivan_Temple,_Glattbrugg_-_Innenansicht_20210320_133243.jpg |
| `kultur-2.webp` | Kultur | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kultur/bharatanatyam-fuesse.jpg` |
| `kultur-3.webp` | Kultur | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kultur/mudra-haende.jpg` |
| `kultur-4.webp` | Kultur | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kultur/parai-trommel.jpg` |
| `kultur-5.webp` | Kultur | Symbolbild: KI-generiert · Tamil.de | – | `design/inhalte/bilder-lauf/pool/kultur/buecher-messinglampe.jpg` |
| `allgemein-1.webp` | alle übrigen | Foto: DXR / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Hauptwache,_Frankfurt,_South_view_20190915_1.jpg |
| `allgemein-2.webp` | alle übrigen | Foto: Lutz Fischer / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Aarau_Altstadt_Kirche_8941.jpg |
| `allgemein-3.webp` | alle übrigen | Foto: Björrn Sothmann / Wikimedia Commons, zugeschnitten | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | https://commons.wikimedia.org/wiki/File:Leuk_20_12_2014_01.jpg |

`grafik-1.webp` bis `grafik-3.webp`: eigene Grafiken aus den Tamil Dots (`design/inhalte/bildpool/grafik_bauen.mjs`), Nachweis „Grafik: Tamil.de“.
