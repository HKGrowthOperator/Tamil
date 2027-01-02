# Entscheidungslog

Neueste oben. Format: Datum · Entscheidung · wer · warum. Was hier steht, gilt, bis ein neuerer Eintrag es ändert.
Eine Entscheidung nicht stillschweigend umkehren: neuen Eintrag schreiben.

## 02.01.2027, Radar (Nacht)

- **Gegen Inhalte, die den Radar austricksen wollen.** Mit nachgebauten Seiten geprüft; schon dicht waren interne Adressen,
  das Schließen des Datenblocks und fremde Links im Text. Vier Lücken sind zu: (1) Text, den eine Seite selbst versteckt
  (Kommentar, `hidden`, `display:none`, Schriftgröße 0), wurde mitgelesen und konnte als Fundstelle dienen; er fällt jetzt
  weg, ebenso unsichtbare und umdrehende Schriftzeichen. Verstecken über fremde Stylesheets bleibt unerkannt. (2) Ein vom
  Sprachmodell gesetztes Bild von fremder Adresse wäre durchgekommen; Bilder im Text fallen weg. (3) Adressen mit
  Benutzernamen („https://wdr.de@andere-seite“) werden nicht verlinkt. (4) Nennt ein Artikel selbst die Seite, die ihn
  bestätigt, kann beides aus einer Hand sein: Der Autopilot gibt das nicht mehr frei, ein Mensch schaut hin. Nicht
  zu erkennen sind zwei erfundene, voneinander getrennte Seiten, die dasselbe in eigenen Worten behaupten.
- **KI-Anfragen mit der Anthropic-Dokumentation abgeglichen (02.01.2027).** Modellnamen und Preise stimmen mit den Seiten
  „Models overview“ und „Pricing“ überein. Die echte Anfrage jeder Rolle lief durch das installierte SDK gegen eine
  nachgebaute Antwort: angenommen, und die Schemas enthalten keine Angaben, die die Schnittstelle ablehnt. Ein Aufruf gegen
  den echten Dienst fehlt noch, dafür ist der Probelauf da.
- **Trefferquote an echten Meldungen gemessen.** Rund 50 Titel aus den letzten Monaten (Nachrichten und Termine, per Websuche
  geholt) liefen durch die Auswahl. Tempel, Schulen, Vereine und Konzerte kamen durch. Lücken: Meldungen, die nur den Namen
  nennen („Das Stadtparlament wählt Jeyakumar Thurairajah“), Porträts mit „aus Sri Lanka geflüchtet“ und deutsche Titel, die
  nur Sri Lanka nennen („Zu Besuch in «Little Sri Lanka»“).
  Neu: `[personen] namen` in `sources.toml` (nur Personen, die öffentlich auftreten und deren Herkunft öffentlich ist),
  tamilische Nachnamen als Hinweis in der Auswahl, eine weitere Suche ohne Ort, und deutsche Sri-Lanka-Titel werden im
  Artikel nachgelesen statt verworfen. Ein Name allein macht nie eine Story, das entscheidet die Rolle „signal“.
  Gegenprobe mit den 73 Themen aus dem Rückblick 2026 (eigene Arbeitstitel, darum leichter als Pressetitel): 65 kommen durch,
  acht ohne erkennbares Wort werden im Artikel nachgelesen, keines geht verloren.
- **Doppelte trotz anderer Ortsangabe.** „Zürcher Kreis 5“, „Neukölln“, „Uentrop“, „Bümpliz“ und „St.Gallen“ zählen jetzt
  auch beim Vergleich zweier Meldungen als Ort, „temple opens“ und „Tempel eröffnet“ als dieselben Wörter. Das wählt nur
  Paare aus, ob es dieselbe Geschichte ist, entscheidet weiter das Modell.
- **Autopilot gibt keinen einzelnen Satz frei** (Wahl von Claude, abschaltbar). In der Gesamtprobe ging ein Beitrag mit 13
  Wörtern online, weil nur eine Aussage belegt war. Artikel unter 40 Wörtern warten jetzt auf einen Menschen. Der Hinweis
  auf die Regellänge bleibt wie von Luis entschieden (18.12.2026) reine Information.
- **Fremde Feste in gemischten Kalendern** (Garba, Bollywood, Holi) gehen ohne tamilisches Wort im Titel erst an „signal“
  (`[bezug] fremdfest`). Vorher galten sie als eindeutig.

Auftrag Luis, 01.01., 21:56 UTC: „Lauf die ganze Nacht durch bis 10 Uhr. … Mache alles richtig.“

- **Zweite Quelle, zweite Gegenprüfung.** Das Stück des zweiten Hauses muss zwei tragende Wörter mit der Aussage teilen oder
  dieselbe Menge nennen („500 Gäste“, „Rund 500 Besucher“), und die Zahlen müssen im Satz dieses Stücks stehen, nicht irgendwo
  im Artikel (Preis 15 Euro, Beginn am 12. Januar stützt nicht „12 Euro“). Ein Datum ohne Jahr genügt, wenn das Haus kein
  anderes Jahr nennt. Folge: Ganz anders formulierte Sätze zählen manchmal nicht, das ist gewollt vorsichtig.
- **Zwei Quellen mit eigenen Worten (wichtigster Fund der Nacht).** Eine Aussage trug nur eine wörtliche Fundstelle, und
  jede Quelle zählte nur, wenn genau diese Worte auch in ihr standen. Zwei Zeitungen schreiben nie gleich, also waren
  „zwei unabhängige Quellen“ nur bei Agenturtext erreichbar. Das traf Meldungen aus Google News, der freien Suche
  (GDELT) und der Nachrecherche, wenn das Haus nicht allein als Beleg gilt, also den Großteil der Regionalpresse. Seiten
  von Vereinen, Veranstaltern und direkt gelesene Feeds zählen wie bisher für sich. Jetzt nennt die Recherche je weiterer Quelle ein eigenes wörtliches Stück
  (`weitere_fundstellen`, Datenbank V23). Strenger als vorher: Jede Zahl der Aussage muss dann in dieser Quelle selbst
  stehen. Zitate mit „[…]“ werden auf das längste Stück gekürzt, wenn jedes Stück wörtlich im selben Dokument steht.
- **Gegenprüfung derselben Nacht, strenger gezählt.** Eine zweite Quelle zählt nur, wenn ihr Stück von der Aussage
  handelt (gemeinsames tragendes Wort oder Zahl, ein Ort allein reicht nicht; keine Verneinung gegen die Aussage) und
  jedes der beiden Häuser die Zahlen der Aussage selbst nennt. Häuser zählen zusammen als eines, wenn der halbe Text
  wörtlich gleich ist (dpa, Schwesterblätter) oder eines sich auf das andere beruft („Wie die WAZ berichtet“). Folge:
  Eine Agenturmeldung in zwei Zeitungen reicht nicht mehr, auch wenn sie das bis dahin tat.
- **Heikel über alle Prüfrunden.** Sagt die zweite KI in einer Runde „unklar“ oder „ja“, bleibt der Beitrag beim
  Menschen, auch wenn sie nach der Überarbeitung „nein“ sagt. Die Wortliste kennt 25 der 26 Titel der Gegenprüfung.
- **Suche nach der zweiten Quelle.** Gesucht wurde mit sechs Wörtern der eigenen Überschrift, das findet fast nur den
  eigenen Artikel. Jetzt kommt eine breite Anfrage dazu („Tamilen … Ort“, sieben Tage), in der Google-Ausgabe des
  Landes (DE, AT, CH), die passendsten Treffer zuerst. Dafür prüft der Abgleich strenger: Der Ortsname zählt nicht mehr
  doppelt, und ein Artikel zu einer tamilischen Story muss selbst etwas Tamilisches nennen. Gegen echtes Google ist das
  ungetestet (kein Netz in der Cloud-Sitzung).
- **Recherche zieht vollständig.** Die Länge hängt an der Zahl belegter Aussagen (Luis, November: „mehrere Minuten“),
  der Auftrag an die Recherche nannte aber kein Maß. Jetzt: alles Brauchbare, meist acht bis fünfzehn, höchstens 25. Und
  wer sich auf das andere Haus beruft („laut «Tsüri.ch»“), ist keine zweite Quelle. Ob die Modelle das gut treffen, zeigt
  die Messwoche.
- **Kein Beitrag geht von selbst online, ohne dass die zweite KI das Thema für unbedenklich erklärt.** · Befund der
  Gesamtprobe: 26 von 50 erfundenen heiklen Titeln („Tamilische Familie muss Deutschland verlassen“) gingen an der
  Wortliste vorbei. · Der Prüfer beantwortet zu jedem Entwurf „heikel: nein/ja/unklar“. Nur „nein“ gibt frei, eine fehlende
  Antwort hält an. Die erweiterte Wortliste gilt daneben weiter und lässt sich durch ein „nein“ nicht aufheben. Entwürfe,
  die vorher geprüft wurden, bleiben beim Menschen. Gilt auch für den Agent-Modus (Feld `heikel` im Block `pruefung`).
- **Festlisten zu Pongal, Thaipusam, Puthandu, Deepavali.** · Vorschlag aus dem Vergleich mit zehn Magazinen, von Claude
  gewählt, nicht von der Person. · Ab drei Wochen vor dem Fest und ab drei veröffentlichten Terminen entsteht ein Entwurf
  (ohne KI), der mit neuen Festen wächst; Freigabe immer von Hand. Läuft mit dem Wochenblick (`RADAR_WOCHENBLICK=an`).
  Festtage 2027 stehen mit Quelle in `news_radar/anlaesse.py`, 2028 muss nachgetragen werden.
- **Kürzere Titel, Teaser ohne Wiederholung, einheitliche Schlagworte.** · Derselbe Vergleich: Radar-Titel hatten im
  Mittel 78 Zeichen, der Altbestand 46. · Ziel 45 bis 65, höchstens 80. Zu lange Titel und wiederholende Teaser gehen als
  Befund ans Lektorat, halten aber keinen Beitrag auf. Schlagworte übernehmen die Schreibweise der Website.
- **Probelauf im Cockpit.** · Die Bereitschaft kennt nur, ob Variablen gesetzt sind. Der Probelauf ruft jeden Dienst einmal
  wirklich auf (je Modell ein Satz, eine Testnachricht) und nennt je Punkt den Handgriff. Er läuft nur auf Klick eines
  Admins oder mit `python -m news_radar probelauf`, durch Budget und Stopp-Schalter, und veröffentlicht nichts.
- **Handarbeit in WordPress bleibt stehen.** · Befund: Die selbst wachsende Kinoliste setzte einen dort verbesserten Titel
  und Text wieder auf die Fassung des Radars. · Das Plugin merkt sich seine letzte Fassung und erkennt Änderungen; dann
  gehen nur noch Spielzeiten und Termindaten hinaus. „Korrektur übertragen“ im Cockpit fragt vorher nach.
- **„Veröffentlicht“ nur mit Beitrag.** · Eine Wartungsseite mit Status 200 galt als Erfolg; eine Freigabe, zu der es nur
  einen Entwurf gab, blieb offline. Beides behoben. Ein Beitrag im WordPress-Papierkorb kommt nicht als zweiter zurück,
  und gleichzeitige Aufrufe legen nur einen an.
- **Ohne Antwort des Plugins wartet der Radar,** statt still über die Core-REST zu schreiben (Beitrag ohne Kennung,
  Bildnachweis und Termin, beim nächsten Lauf doppelt). Alter Weg nur mit `RADAR_WP_OHNE_PLUGIN=an`.
- **Sicherung außerhalb des Servers (aus, bis ein Speicher eingetragen ist).** · Befund: Datenbank und Sicherung liegen auf
  demselben Volume. · Täglich eine geprüfte Kopie in einen S3-Speicher (`SICHERUNG_S3_*`), feste Plätze statt Löschen.
- **Zeitraffer mit Abstürzen.** · 19 Läufe über zusammen rund 50 Radar-Tage, etwa 1.700 erzwungene Abbrüche mitten im
  Schreiben, dazu Ausfälle von KI und WordPress: kein Beitrag doppelt, keiner verloren. · Behoben: Eine Story, die genau
  vor ihrer ersten Aufgabe abbrach, blieb für immer liegen (holt der nächste Scan nach). Ein Ausfall der KI von über einer
  Stunde kostete die oberste Story; jetzt zählt er nur, wenn andere Aufgaben gleichzeitig durchkommen.
- **Fast gleiche Überschriften mit anderem Hauptwort** („… lädt zum Konzert in Köln“, „… lädt zum Kochkurs in Köln“)
  galten ab 82 % Ähnlichkeit als eine Meldung. Bei Nachrichten entscheidet jetzt das günstige Modell.
- **Mischung statt Film-Überhang.** · Vorschlag aus dem Magazinvergleich, von Claude gewählt. · Bis 18 Uhr gehen höchstens
  die Hälfte der Tagesplätze an Film und Musik und höchstens die Hälfte der Selbst-Freigaben an Kinolisten; was nicht
  drankommt, ist gemerkt und füllt abends freie Plätze. Luis' Grenze von zehn Selbst-Freigaben am Tag bleibt unverändert.

## 1.1.2027 (Nachtschicht)

Auftrag Luis, 1.1., 21:56 UTC: „Lauf die ganze Nacht durch bis 10 Uhr … Baue fertig.“

- **Geteilte Links ohne Foto:** WhatsApp, Facebook und Telegram zeigten bei Beiträgen ohne eigenes Foto immer dasselbe Tempelbild
  oder eine alte dunkelblaue Titelkarte. Jetzt nehmen sie das Foto aus dem Text oder das Filmbild, sonst eine Karte mit Rubrik und
  Überschrift in Tamil-Rot (ernste Meldungen schwarz). Symbolfotos werden nie geteilt, weil dort der Hinweis fehlt. · Website-Thread
- **Suche und Schlagwort antworten direkt:** Wer einen Filmtitel sucht oder das Schlagwort öffnet, sieht oben, in wie vielen Kinos der
  Film läuft, und unsere Wertung; wer ein Fest sucht, sieht dessen Tag. · Website-Thread
- **Startseite nach dem Umzug** (mit den echten Daten der alten Beiträge nachgestellt). · Befund: Alte Beiträge sind von 2017 bis 2024,
  darum fehlten alle Rubrikblöcke, und „Neueste“ führte mit Terminen vom Oktober. · Solange es weniger als zwei Rubrikblöcke gibt, steht dort
  „Filmkritiken, die besten zuerst“ (mit Jahr und Wertung); vorbei gegangene Ankündigungen rücken in „Neueste“ ans Ende. Am Handy ist
  das große Bild der Top-Meldungen quadratisch, damit die Überschrift kein Gesicht verdeckt. „Neu in der Rubrik“ steht nur noch, wenn alle
  drei gezeigten Beiträge aus dem letzten Jahr sind. · Website-Thread
- **Rubriken im Altbestand:** Filme standen auf der alten Seite unter Entertainment oder Nachrichten, ein Saalplan unter Kultur. · Elf
  Beiträge bekommen im Datenschritt 8 die passende Rubrik (`daten/altbestand.json`, Feld `rubrik`), aber nur, solange noch die Rubriken der
  alten Seite eingetragen sind. Die drei reinen Videobeiträge „Live mit dir“ haben jetzt einen Vorspann statt „Share on: WhatsApp“ (stand
  so im Feed). · Website-Thread
- **Beitrag nur aus einem Video** („A.R. Rahman Live mit dir!“): · Bisher stand unter dem großen Foto ein zweites rotes Feld „Video laden“.
  · Der Knopf sitzt jetzt auf dem Foto, das Video spielt an derselben Stelle; statt der Lesezeit steht „Video“. Geladen wird weiterhin erst
  nach dem Klick. · Nach einer Filmkritik beginnt „Weiterlesen“ mit zwei anderen Kritiken, den besten zuerst. · Website-Thread
- **Kurze Adressen:** · Befund: `/kino/` führte zu einem alten Beitrag (WordPress rät nach dem Wortanfang), `/nachrichten/`, `/kultur/` und
  `/termine/` ins Leere. · Solche Wörter führen jetzt vorläufig (302) zur Rubrik, zum Dienst, zum Schlagwort oder zur Stadt
  (`includes/kurzadressen.php`). Eine eigene Seite oder Weiterleitung gleichen Namens geht vor. · Website-Thread
- **Vorspann im Editor:** · Befund: Wer zum ersten Mal schreibt, sieht das Feld nicht, es lag in einem zugeklappten Kasten unter dem Text. ·
  Es steht jetzt oben in der Seitenleiste mit Zeichenzahl, darunter offen die Prüfliste; gespeichert wird weiter an derselben Stelle. Der
  Kasten „Diskussion“ ist weg, Kommentare gibt es nicht. · Website-Thread
- **Menü „Mehr“ in zwei vollen Spalten:** links die Dienste (Wochenende, Stadt, Feste, Termin, Gemerkt, Verzeichnis),
  rechts „Tamil.de“ (Werben, Production, Über, Kontakt) und „Folgen“. Vorher standen links neun Einträge und rechts zwei.
  Das schwarze Feld reicht am Handy bis an den Rand, und die weiße Leselinie beginnt am linken Rand statt hinter dem Logo.
- **Probe mit 4.000 Beiträgen** (ein Jahr Radar, SQLite): alle Seiten in unter 0,15 s, Suche 0,4 s, Speichern 0,03 s,
  tägliche Sicherung 0,9 s. Es braucht dafür keine andere Datenbank.
- **Titel auf Plakaten und Flyern lesbar:** Die Website misst jedes Bild einmal (`inc/bildunruhe.php`, Anteil harter
  Kanten in den unteren 60 Prozent). Bilder mit viel Schrift oder Gewimmel bekommen unter dem Titel einen dunkleren
  Verlauf, Porträts nicht. Am Bild selbst ändert sich nichts, die Redaktion muss nichts ankreuzen.
- **„25. Oktober“ bricht in Überschriften nicht mehr um** (ebenso „18 Uhr“, „200 Euro“).
- **E-Mail-Adressen in Formularen:** Sie werden geprüft, aber nicht mehr bereinigt. `sanitize_email()` machte aus
  „müller@web.de“ still „mller@web.de“; die Redaktion hätte nie antworten können. Jetzt bleibt das Getippte stehen und
  der Fehler wird genannt.
- **Druck:** Die Bewegung beim Scrollen gilt nur am Bildschirm. Vorher fehlte auf Papier alles, wozu noch niemand
  gescrollt hatte. Der Festkalender druckt nur die Feste, ohne „Bei uns dazu“.
- **Event-Daten für Google:** `streetAddress` steht nur da, wenn der Ort eine Straße mit Hausnummer nennt.
- **Einwilligung im Verzeichnis:** Der Text lässt sich jetzt unter Werkzeuge → Einsendungen ändern (vorher nur im Code).
  Die Fassung entsteht aus dem Text, dadurch kann niemand vergessen, sie hochzuzählen; alle Texte bleiben im Archiv.
- **Vor dem Start:** Die Prüfung unter Werkzeuge → Umzug nennt auch vorläufige Einwilligungstexte und Beispielangaben im
  Kontakt. Die Beispielnummer für WhatsApp wird nie verlinkt, sie könnte jemandem gehören.
- **„Vorbei“ auf der Karte:** Ankündigungen, deren Termin oder letzter Spieltag vorbei ist, zeigen statt der Rubrik
  „Vorbei“. Berichte, die nach dem Termin erschienen sind, behalten ihre Rubrik.
- **Ruhige Zeiten:** Geprüft mit vorgestellter Uhr (Juli 2027, seit Januar nichts Neues). Unter Events steht dann der
  Rückblick auf zwölf Monate, sonst „Zuletzt auf Tamil.de“; ebenso auf der Städteseite ohne Filme und Termine.
- **Suche mit vielen Treffern:** Auf dem Server (SQLite) blieb die Suche ab 128 Treffern leer, weil eine Funktion dort
  höchstens 127 Werte annimmt. Die Reihenfolge läuft jetzt über einen Text. Mit dem Radar wäre das nach wenigen Wochen
  bei jeder Suche nach „Tamil“ passiert.
- **Geplantes im Container:** Beim Proben des Redeploys lief nichts Geplantes, sobald der Container die eigene öffentliche
  Adresse nicht erreicht: WordPress setzt bei jedem Aufruf eine Sperre von 60 Sekunden, die auch unseren Zeitauslöser
  aufhält. Der Aufruf geht im Container jetzt direkt an den eigenen Apache (`includes/zeitausloeser.php`). Bleibt etwas
  länger als eine Stunde liegen, steht es in der Übersicht.
- **Alte Artikel später übernommen:** Die besseren Titel, Vorspänne und Zwischenüberschriften liefen nur einmal beim Update.
  Auf einer neuen Website gibt es die Artikel dann noch nicht. Darum laufen sie fünf Minuten nach der Übernahme
  (`tools/migration.py`) noch einmal.
- **Ältere iPhones** (vor iOS 16, nachgestellt ohne `color-mix`, `:has` und Container-Abfragen): Alles hält, nur die
  Hausanzeigen verloren Verlauf und Überschrift. Ihr Verlauf ist jetzt einfaches Schwarz, und ohne Container-Abfrage
  stehen nur Titel und Link da.
- **Ein Festtag lässt sich berichtigen:** Derselbe Name im selben Jahr im Customizer ersetzt den Tag ab Werk.
- **Vergangenes steht nie als neu oder groß da** (gegenlesen-4):
  - Der Ticketknopf auf `/production/` erscheint nur mit „letztem Tag“ im Customizer. Fehlt der Tag, steht das unter „Was ansteht“.
  - Hero und Top-Meldungen nehmen statt abgelaufener Termine Texte fürs Archiv, mit „Aus dem Archiv“ in der Dachzeile und höchstens so viele, wie Vergangenes weicht. Reicht auch das nicht, steht Vergangenes klein am Ende. Ein von Hand gesetzter Platz gilt weiter.
  - Die Zeile „Neu“ lässt alles weg, was vorbei ist. Gibt es nichts Neues, nennt sie unter „Bald“ das nächste Fest der kommenden 14 Tage.
  - Kino und Events ohne erkennbaren Tag, aber mit Ticketlink (Events auch mit Ort), gelten 60 Tage nach Erscheinen als vorbei. Die Prüfliste weist beim Schreiben darauf hin.
  - Kino und Events ohne Tag, die älter als 60 Tage sind, stehen weder groß noch in „Neu“ („läuft auch in der neuen Woche“). Kritiken und Texte fürs Archiv sind ausgenommen.
  - Auch der Artikel sagt jetzt „Dieser Termin ist vorbei“, wenn die Karte „Vorbei“ trägt. Der Quellenlink im Text bleibt als Beleg stehen.
- **Rezept und Feste:** „Zum Rezept“ unter dem Vorspann springt zu den Zutaten. Auf `/feste/` steht beim Fest unser neuester Beitrag dazu, wenn es einen gibt.
- **Filme verbinden:** Unter dem Titel einer Filmnachricht oder Kritik steht, wo der Film läuft oder ab wann; unter Kinoliste und
  Nachricht steht unsere Wertung mit Weg zur Kritik. „Weiterlesen“ beginnt mit Beiträgen zum selben Film. Alles kommt aus
  Kinoliste, Wertung und Überschrift, niemand muss etwas eintragen. · Website-Thread
- **Ohne Termin im Kalender** zeigen Startseite und Events das nächste Fest der kommenden zwei Monate statt nur der Bitte um
  Termine. „Uncategorized“ gilt nicht als Rubrik und steht nirgends. · Website-Thread
- **Feste im Kalender:** `/feste.ics` zum Abonnieren (ganze Tage, zeigen niemanden als beschäftigt), im Kalender der Redaktion
  stehen sie im Kopf des Tages, die Suche führt direkt zu den Seiten Feste und Wochenende. · Website-Thread
- **Handy-Leiste wiederholt die Anzeige im Text nicht:** Wirbt der Platz im Text für den WhatsApp-Kanal, zeigt die Leiste den
  Terminhinweis. Gebuchte Anzeigen sind davon nicht berührt. · Website-Thread
- **Die Redaktion bestimmt die Startseite (Beiträge → Startseite).** · Befund: Wer nicht Administrator ist, konnte nur mit
  „oben halten“ einen Aufmacher setzen; der Customizer verlangt eine Beitrags-ID, und die Top-Meldungen ließen sich gar nicht
  wählen. · Fünf Plätze im Aufmacher, drei Top-Meldungen, jeder „automatisch“ oder gesetzt, immer mit Ablauf (ohne Datum
  sieben Tage, `TAMIL_SITE_START_TAGE`). Gesetzte Plätze gehen Customizer und markierten Beiträgen vor. Lücken füllen sich wie
  bisher, kein Beitrag steht doppelt. Recht: `edit_others_posts`. Gestaltung und automatische Auswahl bleiben, wie sie waren.
- **„Merken“ ohne Konto.** · Befund: Wer einen Artikel später lesen will, hat auf der Seite keinen Weg dafür. · Knopf neben
  „Per WhatsApp teilen“, Liste unter `/gemerkt/` (Menü „Mehr“, „Gemerkte Artikel“). Alles liegt im localStorage des Browsers wie schon
  die Stadtwahl, nichts geht an den Server; darum kein Schalter. Die Seite sagt, dass Browser die Liste löschen können.
- **Symbolbild nach Thema, nicht nach Nummer** (`inc/bildthema.php`). · Befund der Gesamtprobe: Über „Tamilisches Café in Stuttgart
  eröffnet“ stand das Rathaus von Emsdetten. · Fotos mit erkennbarem Ort nur bei Beiträgen, die davon handeln; Nachrichten nehmen
  nach Überschrift ein echtes Foto zum Thema (Essen, Kino, Konzert, Tempelfest, Flughafen, Bundestag), bei ernsten Meldungen und
  sonst ein neutrales. · Offen: mehr neutrale echte Nachrichtenfotos (bisher zwei), sobald `holen.py` Commons erreicht. Themen gelten in allen Rubriken; Tempelwagen nur noch bei
  Tempelfesten, der Karateanzug nur beim Kampfsport.
- **Frisches geht oben vor, auch mit Symbolbild.** · Befund der Gesamtprobe: Der Radar liefert meist kein Foto; fünf Beiträge vom 1. Januar
  standen nur in der Liste, oben stand der Oktober. · Bis 14 Tage (`TAMIL_FRISCH_TAGE`) kommen Beiträge mit Symbolbild in Hero (höchstens
  zwei, nach frischen Fotos), Top-Meldungen und Rubrikkopf, solange es weniger als acht frische mit Foto gibt.
- **Nachrichten wiederholen kein Foto.** · Ernste Meldungen (Unglück, Gericht, Krankheit) und alles, wofür kein passendes Foto frei ist, bekommen eine Grafik aus den Tamil Dots
  („Grafik: Tamil.de“, wie die Bildkarte vom Radar; kein KI-Bild). Das Handyfoto steht nicht mehr zugleich in der WhatsApp-Anzeige; dort steht
  jetzt ein gekennzeichnetes KI-Symbolbild (Bahnsteig). · Echte neutrale Fotos bleiben besser, sobald es welche gibt.
- **Ernste Worte wie im Radar** (`inc/ernst.php`). · Befund der Gesamtprobe: Von 76 ernsten Titeln erkannte die Website 54 nicht, „Familie muss
  Deutschland verlassen“ stand unter Handy und Kaffeebecher. · Dieselben Wortlisten wie `factcheck.py`, ohne Parlament und Regierung. Die Grafik
  gilt jetzt in allen Rubriken („Trauer um Gründer der Tamilschule“); im Kino zählen Mord und Entführung als Handlung. · Ändert der Radar seine
  Liste, hier nachtragen.
- **Gerichte bekommen ihr Essen als Bild** (`tamil_pool_gerichte()`): Dosa unter „Dosa“, Kottu unter „Kottu Roti“. Sind alle passenden Fotos auf einer
  Seite vergeben, kommt in jeder Rubrik die Grafik statt desselben Fotos noch einmal (vorher nur bei Nachrichten).
- **Rezepte zum Mitkochen** (`inc/rezept.php`, `rezept.js`). · Vorbild Milk Street: Portionen und Übersicht beim Kochen. · Zutaten abhaken (echte
  Kästchen, auch per Tastatur; vorher nur Mausklick), Mengen umrechnen nur, wo der Text „für 4 Personen“ sagt, Bildschirm anlassen auf Knopfdruck.
  Zeiten rechnen wir nicht um und sagen das. Gespeichert wird nichts.
- **Kein Loch in der letzten Kartenreihe.** · „Nichts ist leer“: Bei 5, 7, 8 … Karten stehen die ersten zwei oder vier größer zu zweit, der Rest zu
  dritt. Reines CSS (`.karten--raster`), gilt für Themen, Suche, Rubriken und Merkliste.
- **Seite „Tamilische Feste“ (`/feste/`).** · „Wann ist Pongal?“ ist eine Frage, die jedes Jahr wiederkommt. · Tage ab Werk für 2027, weitere
  Jahre im Customizer (Allgemein). Ohne künftiges Fest verschwinden die Verweise, und die Redaktion wird vorher erinnert.
- **Hausanzeige in kurzen Texten bleibt** (Vorschlag aus dem Magazin-Vergleich: unter 150 Wörtern weglassen). · F3 ist bestätigt und gilt,
  „bis Luis anders entscheidet“. · Frage liegt bei Luis.
- **Vergleich mit zehn starken Magazinen** (Auftrag Luis, auch außerhalb von News; Liste des Nachbar-Threads, geprüft an Text und
  Aufbau, nicht am Aussehen). Daraus bisher:
  - **Alter offen nennen.** · Befund: Leser kommen über die Suche auf „Sri Lanka schafft Visum ab“ von 2024 und lesen es als neu.
    · Artikel über einem Jahr sagen „Dieser Beitrag ist von August 2024.“ Nicht bei Küche, Kritiken, Haken „Zeitlos“ und
    frisch Aktualisiertem (`tamil_beitrag_alt()`).
  - **Aktuelles und Archiv getrennt.** · Rubrikblöcke der Startseite zeigen nur Beiträge des letzten Jahres und entfallen unter drei;
    „Aus dem Archiv“ zeigt vier von Hand gewählte (Haken „Archiv“), wöchentlich wechselnd. Küche bleibt ohne Altersgrenze.
  - **Erinnerung an Feste** in „Was ansteht“ (`includes/feste.php`), drei Wochen vorher, nur für die Redaktion. Tage 2027 aus der
    Feiertagsliste von Tamil Nadu (dtnext.in); 2028 trägt die Redaktion ein, sobald die Liste erscheint.
  - **Gegenlesen 3:** Drei alte Konzert- und Festivaltexte tragen ihr Datum und gelten als vorbei; drei Konzertvideos stehen unter Entertainment
    statt Kino; „Kontakt“ verspricht ab Werk keine Antwortzeit mehr (niemand hat sie bestätigt); Leitfragen stehen über dem Textfeld;
    die Suche kennt mehr Schreibweisen von Namen (Ilaiyaraaja, Rajinikanth, Suriya).
  - **Altes steht oben nie als neu** (gegenlesen-2): Hero, Top-Meldungen und „Neueste“ zeigen nur Beiträge des letzten Jahres; der Hero wird
    bei wenigen neuen kürzer, „Weitere Meldungen“ gibt es nur als volle Reihe. Unter drei neuen Beiträgen füllen Archivtexte auf.
    „Aus dem Archiv“ hat elf Texte und rückt jede Woche um vier weiter.
  - **„Erzählt eure Geschichte“** in der Rubrik Community führt zum vorhandenen Formular „Beitrag oder Thema“, das jetzt drei Leitfragen nennt.
    Keine neue Formularart: Der Radar kennt nur die fünf. Prüfliste: Überschrift über 80 Zeichen, Vorspann gleich Textanfang.
  - **Seite „Dieses Wochenende“** (`/wochenende/`, `inc/wochenende.php`): Freitag bis Sonntag aus Terminen und Kinolisten, feste Adresse zum
    Weiterschicken. Leer zeigt sie die nächsten Termine und ist `noindex`.
  - **Namen und Reihen.** · Felder „Text von“ und „Reihe“. Eingetragen nur, was im Text belegt ist (fünf Personen, eine Reihe).
    Ohne Eintrag bleibt es bei der Redaktion, Anmeldenamen bleiben verborgen (`includes/verfasser.php`).
  - **Vorspänne für den Altbestand.** · Befund: 59 Beiträge zeigten auf Karten den abgeschnittenen Textanfang. · Neue Vorspänne nur
    aus dem Artikel selbst, acht sprechende Überschriften, sechs lange Texte gegliedert (`daten/altbestand.json`, Datenschritt 8).
    Was die Redaktion geändert hat, bleibt. **Die Redaktion sollte die Texte einmal lesen.**
  - **Kritiken mit sichtbarer Wertung.** · Befund: Die Wertung stand als „FINAL RATING“ am Ende. · Felder „Wertung“ und „In einem
    Wort“; auf Karte, oben im Artikel, auf der Kinoseite und als `Review` für Google. Alte Zahlen sind übernommen; das Wort dazu
    nicht, weil im Bestand 9,5 „Gut“ und 8 „Großartig“ heißt (**klärt die Redaktion**). Ohne Wertung im Text oder Eintrag der Redaktion gibt es keine.

## 1.1.2027 (Nachmittag)

Auftrag Luis, 1.1., 13:46 UTC: „was kannst du noch besser umsetzen … Setz dich da jetzt bitte 5 Stunden dran.“ Umgesetzt in
Theme 4.6.0 und Plugin tamil-site 1.4.0. Für die Redaktion erklärt in `wordpress/plugins/tamil-site/anleitung.md`; dieselbe Datei steht in der Verwaltung unter
Beiträge → Anleitung.

- **Eigener Suchindex.** · Befund: Die Suche von WordPress fand keine Umlaut- und Schreibvarianten und sortierte nach
  Datum. · Eigene Tabelle `tamil_suche`, Treffer nach Gewicht, Vorschläge beim Tippen.
- **Google:** News-Sitemap, Kalender `termine.ics`, Recipe-Daten, eigene Beschreibung für jede feste Seite, RSS mit Bild.
- **Seitenspeicher.** · Befund: Jede Seite wurde für jeden Besucher neu gebaut; ein Link im WhatsApp-Kanal trifft einen
  einzelnen Container mit SQLite. · Fertige Seiten für Gäste, fünf Minuten, bei jeder Änderung sofort leer
  (`includes/seitenspeicher.php`). Nie für Suche, Formulare, Buchung, Passwort, Angemeldete. Lokal nur mit Kopfzeile, damit
  Tests den frischen Stand sehen. **Ergänzt den Eintrag „kein gemeinsamer Zwischenspeicher“:** Er gilt weiter für fremde
  Proxys.
- **Ladezeit:** `theme.min.css` ist eingecheckt und wird mit `wordpress/dev/css_klein.py` aus `theme.css` gebaut; ein Test
  vergleicht beide. Die Startseite braucht 66 statt 196 Datenbankabfragen.
- **Kinoliste auch von Hand.** · Befund: Kinotermine konnte nur der Radar eintragen, und der schreibt zurzeit nicht. · Eine
  Zeile je Spielort im Beitrag; Unlesbares bleibt stehen und wird gemeldet. Leser sehen Tag und Uhrzeit statt „3
  Vorstellungen ab“. Hat der Radar die Liste angelegt, kann er sie weiter überschreiben.
- **Lesezahlen ohne Cookies (Schalter „lesezahlen“, aus; auf dem Testsystem an).** · Befund: Niemand sieht, welche Artikel
  gelesen werden; ohne Zahlen ist auch Werbung schwer zu verkaufen. · Gezählt werden Aufrufe ab acht sichtbaren Sekunden,
  je Artikel, Tag und Herkunft. Keine IP-Adresse, nichts im Browser, kein fremder Dienst, Löschung nach 400 Tagen. Vor dem
  Einschalten auf tamil.de gehört ein Satz dazu in den Datenschutztext.
- **Website ist immer deutsch.** · Befund: Ohne Sprachpaket meldete sie sich bei Google als englisch, und Adressen verloren
  ihre Umlaute. · `includes/sprache.php` setzt Deutsch und ersetzt Monate, Tage und Zahlen.
- **Mit SQLite geprüft**, der Datenbank des Containers: alle Tests und 320 Aufrufe bei gleichzeitigem Schreiben ohne Sperre.
- **Seiten je Stadt (`/stadt/`, `/stadt/berlin/`).** · Befund: „Tamilisches Kino Berlin“ hatte kein Ziel; die Angaben
  lagen in einer langen Tabelle. · Entstehen von selbst aus Kinolisten, Terminen und „Ort der Meldung“, nichts zu pflegen.
  Bei Google und in der Sitemap stehen nur Städte mit Programm; sonst bleibt die Adresse erreichbar, aber „noindex“
  (`themes/tamil/inc/stadtseiten.php`).
- **Zeitauslöser im Container.** · Befund: Geplante Beiträge, Sicherung und Löschfristen hingen daran, dass jemand die Seite
  aufruft und der Server sich über die eigene öffentliche Adresse erreicht. · `docker/start.sh` stößt `wp-cron.php` jede
  Minute von innen an; der übliche Weg von WordPress bleibt zusätzlich an.
- **Kalender und Wochenüberblick** (Beiträge → …): der Monat auf einen Blick; ein fertiger Text für WhatsApp, Instagram und
  Facebook aus Kinolisten, Terminen und neuen Beiträgen. Beide zeigen nur, sie veröffentlichen nichts.
- **Redaktion:** Prüfliste, Kopieren, Schlagwort-Vorschläge, Weitersagen, Übersicht, tote Links. Nur Hinweise und
  Vorschläge; nichts ändert sich ohne Speichern.
- **Umzug der Domain:** Liste vergeblich aufgerufener alter Adressen, mit einem Klick umgeleitet; feste Seiten, tote Links.
- **Werben ohne Zahlungsanbieter.** · Befund: Kontakt und Werben verwiesen nur aufeinander. · Das Anfrageformular steht auf
  der Seite Werben, der gewählte Platz ist vorbelegt; Preise nur, wenn welche gepflegt sind.
- **Vergangenes ist erkennbar.** · Artikel zu vorbei gegangenen Terminen und Filmen sagen das oben und zeigen den Weg zu
  Aktuellem; Production blendet den Ticket-Knopf nach dem letzten Tag aus.
- **Sicherheit:** XML-RPC aus, Anmeldung nach zehn falschen Passwörtern gebremst, Kopfzeilen gesetzt, `readme.html` und
  Lizenzdateien gesperrt, kein Gravatar. Eine neuere WordPress-Version steht in der Übersicht; eingespielt wird sie über
  Coolify, nicht in der Verwaltung.
- **Tägliche Sicherung der SQLite-Datei**, sieben Kopien, höchstens acht Tage (`includes/sicherung.php`). · Länger nicht,
  weil Einsendungen mit Löschfristen darin stehen. Sie liegen im selben Volume: Gegen den Verlust des Servers hilft nur
  der Download.
- **Entwurf per Link (sieben Tage, sperrbar)** für die Freigabe durch den Kunden, ohne WordPress-Zugang.
- **Fremdes im Artikel lädt erst nach Klick** (Instagram, Karten, Musik; wie bisher schon Videos). · Gilt auch für Code aus
  alten Beiträgen; der Filter sitzt beim Ausgeben, der gespeicherte Text bleibt unverändert.
- **Bilder von anderen Websites** lassen sich je Beitrag in die Mediathek holen. · Nie von selbst: Ob wir ein Bild zeigen
  dürfen, entscheidet ein Mensch. Offen ist nur der FSK-Artikel.
- **22 fehlende Bilder in übernommenen Artikeln** liegen in `wordpress/docker/inhalte/textbilder/` und kommen beim Start des
  Testsystems einmal dazu. Ein Bild ohne brauchbare Adresse lässt das Theme weg.
- **Fotos:** Der Aufnahmeort (GPS) wird beim Hochladen entfernt; ein Fotograf in den Bilddaten wird als Nachweis
  vorgeschlagen. Der Bildausschnitt ist je Beitrag wählbar.
- **Datenschutz ohne erfundenen Text.** · Der Text kommt vom Kunden. Die technischen Angaben dafür (was, wie lange, wohin)
  stehen fertig in der Verwaltung unter Einstellungen → Datenschutz → Leitfaden; Auskunft und Löschung laufen über die
  Werkzeuge von WordPress. Was dort steht, muss zum Code passen: Bei neuen Daten `includes/datenschutz.php` mitändern.
- **Ältere Beiträge verlinken, „Fehler gefunden?“, Suche ohne Treffer.** · Der Editor schlägt passende Artikel vor; Leser
  melden Fehler über das Kontaktformular; unter Lesezahlen steht, wonach vergeblich gesucht wurde (nur mit dem Schalter
  „lesezahlen“, ohne Angabe zur Person).
- **Kommentare sind überall zu.** · Befund: Die Website zeigt keine Kommentare, WordPress nahm aber über
  `wp-comments-post.php` welche an. · `comments_open` ist jetzt immer falsch, Kommentar-Feeds leiten zum Artikel. Notizen
  der Redaktion im Editor gehen weiter.
- **Vorlagen für Artikel** (Ankündigung, Rückblick, Interview) tragen Platzhalter in [eckigen Klammern], keine erfundenen
  Beispiele. · Die Prüfliste meldet, was davon stehen bleibt. Vorlagen merkt sich WordPress je Theme-Version: Eine neue
  Vorlage erscheint erst mit neuer Versionsnummer.
- **Kalender je Stadt** (`/termine.ics?stadt=berlin`) bleibt gültig, auch wenn dort gerade nichts ansteht.
- **Tamilische Überschriften** bekommen eine lesbare lateinische Adresse statt Prozentzeichen; vorhandene Adressen bleiben.
- **Fotos in Galerien** öffnen groß und lassen sich durchwischen, ohne fremde Bibliothek; ohne Skript öffnet sich das Bild.
- **Kurze Listen** (404, Suche mit weniger als drei Treffern, Rubriken mit weniger als vier) zeigen darunter die neuesten
  Beiträge. · „Nichts ist leer“.
- **Seitentitel von Suche, 404 und Folgeseiten** setzt das Theme selbst auf Deutsch. · Im Container fehlt das Sprachpaket,
  wenn der Download beim Bau scheitert.
- **Kein Springen bei langsamem Netz.** · Befund: Kam das HTML stückweise an, wanderte auf Kino, Events, Kontakt und
  Einreichen Sichtbares (bis 0,30; gut ist unter 0,10). · Die Kuppel steht im HTML am Ende ihres Bereichs; Auswahl der
  Formulare und Filter sind von Anfang an da und per `@media (scripting)` ohne Skript ausgeblendet. Nicht mehr mit `hidden`
  verstecken und per Skript zeigen, was im ersten Bildschirm steht.
- **Gleiches Datum, feste Reihenfolge:** Der zuletzt angelegte Beitrag zuerst. · Sonst entschied die Datenbank bei jeder
  Abfrage neu, und beim Blättern konnte ein Beitrag doppelt stehen oder fehlen.
- **Anzeige im Artikel zerreißt nichts mehr.** · Befund: Auf den drei Artikeln „Live mit dir!“ lag sie im Platzhalter des
  Videos und verdeckte den Knopf; in Kritiken trennte sie die Plus- und Minuspunkte. · Es bleibt beim Platz nach dem zweiten
  Absatz (Festlegung F3). Kündigt der nur an, was folgt, steht sie hinter der Liste oder dem nächsten Absatz. Ein Beitrag, der
  nur aus einem Video besteht, hat keine Anzeige im Text.
- **Fünf Überschriften berichtigt.** · Befund: Die Übernahme aus der alten Seite machte aus Großbuchstaben „ZUM Ersten MAL IN
  Tamil Cinema!“ und „Dhanush’S Internationaler Film“. · Einmaliger Schritt (Datenversion 7, `includes/titel.php`), nur wenn die
  Überschrift noch genau so dasteht. Adresse und Datum bleiben. Die Importdaten (`posts.json`) sind ebenso berichtigt.
- **Kino ohne Lücke.** · Die Filme aus „Im Programm“ zählten in der Liste „Aus dem Kinojahr“ mit und fehlten dort; unten blieb
  eine einzelne Karte. · Die Abfrage der Rubrik lässt sie jetzt aus, der RSS-Feed nennt sie weiter.
- **`*.md` im Theme und Plugin** liefert der Webserver nicht aus (Dockerfile).
- **Werben-Seite war für Google gesperrt**, jetzt auffindbar. Bezahlte Buchungen melden sich in der Übersicht, mit
  CSV-Ausgabe für die Buchhaltung.
- **Formulare** verkleinern große Handyfotos im Browser und fragen bei einem Datum in der Vergangenheit nach.
- **Probeläufe:** Plugin 1.3.2 → 1.4.0 und zurück ohne Verlust; 4.000 Beiträge (jede Seite unter 0,2 s); 516 kaputte
  und bösartige Anfragen ohne Fehler; Bau und Start des echten Containers.

## 01.01.2027, Website

Auftrag Luis, 1.1.: Frontend nach Plan fertig machen. Durchgang über alle Seiten bei 390, 820 und 1280 px, behoben in
Theme 4.5.0 und Plugin tamil-site 1.3.2:

- **Kein Milchglas mehr über Gesichtern.** · Befund: Die Glaszone aus 4.2.0 machte bei Porträts Mund und Kinn
  unkenntlich, im Hero die untere Bildhälfte. Das widerspricht „dass das ganze Bild ersichtlich ist“. · Große Bildfelder
  haben nur noch den dunklen Verlauf, der Hero einen 72 px hohen Glassaum unter den Strichen. **Ändert den Eintrag vom
  12.12. für Schrift im Bild;** „Neu“, Menü, Suchfeld und Schilder bleiben Glas. Der Kontrast war ohne Glas gerechnet und
  bleibt 4,9 : 1.
- **Rubrikseite: eine Linie, kein Loch.** · Aufmacher und zwei statt drei Karten daneben, die Zeile „Neu in der Rubrik“
  über beiden; so bleiben neun Karten für drei Spalten. Suche und Archive zeigen zwölf je Seite, 404 sechs, Production
  drei Termine. Genau zwei oder vier Karten teilen sich die Breite. Ab 768 px drei Spalten.
- **Nichts ist leer.** · Kino ohne Vorstellung und Events ohne Termin stehen quer über die ganze Breite. Von Januar bis
  März zeigt Events statt „Das Jahr“ einen „Rückblick“ auf zwölf Monate. Mit weniger als vier Reels zeigen Startseite und
  /reels/ alle Instagram-Einträge.
- **Seiten beginnen an derselben linken Kante** wie alle anderen (vorher mittige 720 px). Einreichen und Kontakt
  zeigen das gewählte Formular statt aller untereinander; ohne Skript bleiben alle sichtbar.
- **Handy:** „Diese Woche“ wischt jede Karte einzeln (vorher leere schwarze Fläche), lange Knöpfe brechen um, der
  Aufmacher der Rubrik ist quadratisch. Unter 1100 px steht im Kopf nur die Lupe, alle Rubriken passen hinein.
- **Reihenfolge der Plugins egal.** · Befund: War tamil-site vor tamil-radar aktiv, bekam die Rolle „radar“ das Recht
  zum Abholen der Einsendungen nie. · Das Plugin gleicht die Rechte jetzt bei jedem Aufruf ab, nicht nur beim Upgrade.

## 01.01.2027, Radar

- **Fotos von Veranstaltern nur nach Freigabe durch einen Menschen, auch auf dem Testsystem.** · Projektkoordination,
  01.01. (Urheberrecht; das Testsystem ist öffentlich) · Die Kette nimmt ohne schriftliche Erlaubnis kein Foto von
  Tempeln, Vereinen oder Veranstaltern, sondern ein eigenes, ein freies oder die Bildkarte. Setzt ein Mensch oder die
  Agent-Sitzung ein solches Foto, hält der Autopilot den Entwurf an. Schalter `RADAR_FOTOS_VERANSTALTER`, Standard aus.
- **Kandidaturen und Wahlen vor Ort sind heikel:** „Tamilin kandidiert für den Kantonsrat“ wäre auf dem Testsystem ohne
  Mensch online gegangen, obwohl Politik immer von Hand läuft. Vereinswahlen bleiben frei.
- **Autopilot (nur Testsystem, Umfang „weit“):** Der Hinweis „Neue Quelle: …“ hält nicht mehr an. Meldete ein zweites
  Haus dasselbe, während der Entwurf wartete, blieb der Beitrag liegen; gerade bei den großen Themen. Eine Absage in der
  neuen Quelle hält weiter an. Ebenso gehen Kurzmeldungen durch, in denen nur Belegtes steht.
- **Zwei Zeitungen, zwei Überschriften, eine Geschichte:** Bisher hatte jede Story nur ihre eine Quelle und scheiterte
  allein. Jetzt findet die Nachrecherche auch Artikel, die schon an einer anderen Story der letzten sieben Tage hängen.
  Gegen doppelte Beiträge weicht nun auch die ältere Story, wenn die jüngere schon einen Entwurf hat.
- **Eine Quelle allein kostet nichts mehr:** Liegt nur ein Haus vor, das allein nicht reicht, sucht der Radar erst
  kostenlos die zweite Quelle und lässt die Artikel danach vom Modell lesen. Findet er keine, endet die Story ohne
  bezahlten Aufruf; eine spätere Quelle startet sie neu. Das Gate konnte daraus auch bisher nie etwas bestätigen.
- **Nicht entschieden, aus:** `RADAR_VERLAGE_ALLEIN=zeitungen` ließe auch den ganz gelesenen Artikel einer
  Regionalzeitung allein als Beleg gelten, nie bei heiklen Themen. Vom Tempelfest oder von der Tamilschule berichtet
  meist nur die Zeitung am Ort; ohne zweite Quelle wird daraus heute kein Beitrag. Wartet auf Luis.
- **Originalartikel auch über die Startseite des Verlags.** Nach der News-Sitemap sucht der Radar den Titel jetzt auf der
  ohnehin geladenen Startseite. Viele Lokalzeitungen haben weder News-Sitemap noch Feed, zeigen die Meldung aber dort.
- **Die Uhrzeit eines Termins geht nicht mehr verloren.** Nannte der geschriebene Beitrag nur den Tag, stand auf der
  Website keine Uhrzeit, obwohl der Kalender der Quelle sie kennt (`event_zeit`). Jetzt gilt für denselben Tag die Uhrzeit
  der Quelle; nennt der Beitrag selbst eine, bleibt sie.
- **Kinotext nennt die Woche mit Datum, die Liste der nächsten Woche kommt erst kurz vorher.** Der Radar legt Listen für
  diese und die nächste Kinowoche an; der Text der zweiten sagte trotzdem „diese Woche“, und beide wären am selben Tag
  fast gleich erschienen. Jetzt steht „vom 7. bis 13. Januar“ darin, und solange der Film noch läuft, folgt die nächste
  Liste erst ab Dienstag davor. Startet ein Film erst nächste Woche, erscheint sie sofort. Der unbelegte Satz „oft
  schnell ausverkauft“ ist gestrichen.
- **Filterprobe mit echten Überschriften vom 01.01.2027.** Gefundene Lücken: „Little Sri Lanka im Zürcher Kreis 5“ und
  „Ein Hauch Sri Lanka in Kirchheim“ fielen als Ausland heraus, „Tempelfest“ ohne „Hindu“ zählte nichts. Jetzt gelten
  Städte auch als Beiwort („Zürcher“, „Krefelder“, nicht in Zeitungsnamen) und rund 50 weitere Orte mit tamilischem
  Tempel oder Verein. Die Google-Suche fragt auch nach „Sri-Lanker“, „sri-lankischer Herkunft“ und „Tempelfest“.
- **Gedenkanlässe mit LTTE-Bezug gibt der Autopilot nie frei, auch nicht als Bericht.** Die Namensliste galt nur für
  Termine; ein Bericht über eine Gedenkfeier, der „LTTE“ nicht nennt, wäre durchgegangen. Ein Mensch entscheidet.
- **Kinoquelle OV Kinos (ganz Deutschland).** CinemaxX, UFA und Traumpalast fehlten: „Irandu Vaanam“ lief am 01.01. in
  zwölf deutschen Kinos, der Radar sah davon nur einen Teil. ovkinos.de nennt alle tamilischen Vorstellungen mit
  Uhrzeit auf einer Seite; robots.txt sperrt nur `/api/` und `/admin/`, beides ruft der Radar nie ab. Ungewisse
  Sprachangaben („Audio unconfirmed“) zählen nicht. Sammelseiten (OV Kinos, dein-dein) nennen Häuser oft etwas anders
  („Babylon Mitte“): Meldet das Kino selbst den Film, zählt das Haus einmal und dessen Angabe gilt.
- **Veröffentlichte Kinolisten wachsen weiter.** Bisher blieb ein Beitrag nach der Veröffentlichung stehen, obwohl die
  Kinos ihre Vorstellungen nach und nach melden und der Text Aktualisierungen verspricht. Jetzt speichert der Radar neue
  Spielorte auch dort, zieht Titel und Text der Vorlage mit (Zahl, Städte; nur solange kein Mensch sie geändert hat) und
  überträgt sie. Von selbst geschieht das nur, wo der Autopilot Kinolisten auch freigeben darf (Testsystem, Umfang
  „weit“, Schalter nicht gestoppt). Auf tamil.de und ohne Autopilot wartet die Änderung im Cockpit auf „Korrektur
  übertragen“, ebenso, wenn dort noch eine eigene Änderung eines Menschen liegt. Code: `news_radar/kinoliste.py`.
- **Hollywood Megaplex als Kinoquelle für Österreich.** · Befund 01.01. · Die meisten tamilischen Filme Österreichs laufen
  im Gasometer Wien, der Radar kannte nur Cineplexx. Am 01.01. stand dort „Irandu Vaanam (Tamil), ab Fr, 08.01.2027“.
  robots.txt erlaubt die Programmseiten. Uhrzeiten zeigt die Seite nicht im Quelltext, deshalb nennt die Kinoliste nur
  die Tage und verlinkt das Kino. Die „Highlights“ zählen nicht als Vorstellung, sie stehen auf jeder Tagesseite.
- **Tamilische Filme in Schweizer Kinos kommen in die Kinoliste.** · Befund 01.01. · In der Schweiz mieten Veranstalter
  einen Saal (Kloten, Burgdorf, Uzwil) und verkaufen über Eventfrog. Der Radar machte daraus höchstens einzelne Termine
  ohne Kinoliste. Neue Quelle „Eventfrog CH · Kino“ liest dieselbe Trefferliste, die Terminquelle lässt die Filme aus.
  Die Titel tippen Veranstalter selbst: „Jeiler 2“ und „Irrandu Vaanam“ werden an die bekannte Schreibweise angeglichen,
  sonst gäbe es zwei Beiträge zum selben Film. Ein Konzert im Kinosaal bleibt ein Termin.
- **Wiederherstellen klappt jetzt so, wie es in der Anleitung steht.** · Befund 01.01. · Der Befehl suchte im Container
  neben `data/` statt in `data/backup` und nahm den Stand nur als `--datum`. Im Notfall wäre nichts zurückgekommen.
  Fehlt der Stand, nennt er jetzt die vorhandenen.
- **Landespolitik um Vijay ist kein Kino.** · Befund 01.01. · Joseph Vijay ist seit Mai 2026 Chief Minister von Tamil
  Nadu. Jede Meldung „CM Vijay …“ lief über seinen Namen als Kollywood durch (am 12.11. als Restfall notiert, inzwischen
  täglich). Ohne Filmwort, anderen Star oder DACH-Bezug fällt sie jetzt als „ausland“ heraus. Die Anweisungen für
  Vorprüfung und Redaktion kennen sein Amt.
- **Tamil-Schrift: „Tempel“ nur am Wortanfang, mehr Orte und Länder.** · Befund mit echten Schlagzeilen, 01.01. ·
  „மெட்சோவிக்கோவில்“ (in Mezzovico) enthält zufällig „கோவில்“ (Tempel): Ein Tötungsfall galt als Tempelmeldung. Deutschland
  und Österreich in der Schreibweise aus Sri Lanka (ஜேர்மனி, யேர்மனி, ஒஸ்திரியா) und weitere Städte zählen jetzt im
  Ranking als DACH (am 12.11. nur in der Ausland-Regel); Frankreich, Norwegen und andere zählen als Ausland.
- **Zwei Terminquellen für die Schweiz: tamilswiss.com und Tamils.co Schweiz.** · Eigene Suche, 01.01. · Nur Fakten,
  keine Texte und Bilder. Die Sperre für den Veranstalter STCC (Entscheidung 13.11.) kennt jetzt auch den
  ausgeschriebenen Namen auf Englisch und Tamil; dort stand er nur so. Für Österreich fand sich keine lesbare
  Terminseite: Vienna Tamil Sangam ist nur auf Facebook und YouTube, Tamils.co und Vizha haben keine Seite für AT.
- **Autopilot-Umfang `weit` (nur Testsystem) hält bei zwei Hinweisen nicht mehr an.** · Wahl der Umsetzung, nicht von
  Luis · „Nebenangabe steht in keinem Dokument, nicht übernommen“ und „kein Volltext, höchstens …“. In beiden Fällen ist
  die Angabe schon weggelassen. tamil.de bleibt immer `eng`.
- **Datenbank: jede Anweisung unter einem Lock.** · Fund 01.01. · Ein Test scheiterte nur manchmal. Ursache: Mehrere
  Threads teilten sich eine SQLite-Verbindung, gelesen wurde ohne Lock. Dabei fiel ein Artikel still aus oder eine
  Abfrage lieferte nichts. `store.Verbindung` führt jetzt jede Anweisung samt Lesen der Zeilen unter dem Lock aus.
- **Neue Terminquelle myThirai (mythirai.com).** · Eigene Suche, 01.01. · Kalender aus Stuttgart mit Terminen
  tamilischer Vereine, Konzerten und Turnieren in DE, AT und CH; robots.txt erlaubt das Lesen, Nutzungsbedingungen gibt
  es nicht. Übernommen werden nur Fakten, keine Texte und Bilder. Die Seiten haben vermutlich keine strukturierten
  Daten, deshalb liest `text_termin` Datum und Anschrift aus dem Text; fehlt eins davon, entsteht kein Termin. Gegen die
  echte Seite noch nicht erprobt. Das Kinoprogramm dort lesen wir nicht (fremde Sammlung, eigene Kinoquellen vorhanden).
- **Zu nah an der Quelle: Das Lektorat formuliert um.** · Befund beim Durchlauf, 01.01. · Der Hinweis „Text zu nah am
  Quelltext“ nannte keine Sätze und blieb stehen; der Beitrag wartete auf einen Menschen. Jetzt bekommt das Lektorat die
  wörtlichen Sätze genannt und ersetzt sie (gleiche Zahlen, danach Prüfung der zweiten KI). Gekennzeichnete Zitate
  zählen nicht mehr als Nähe. Die Grenze von 12 % bleibt.
- **Aufgegebene Jobs starten nach drei Stunden einmal von selbst neu.** · Die drei Versuche liegen in 36 Minuten; eine
  längere Störung kostete bisher einen fast fertigen Beitrag, bis jemand im Cockpit auf „Erneut“ klickte.
- **Nur der Teaser nicht gedeckt:** Der Radar ersetzt ihn durch Sätze, die die zweite KI als gedeckt beurteilt hat. ·
  Vorher: neu schreiben, beim zweiten Mal verwerfen, obwohl der Text geprüft war.
- **Suchmaschinen-Titel und -Beschreibung** prüfte niemand gegen den Text; gestrichene Angaben konnten dort stehen
  bleiben. · Nennen sie etwas, das nicht im geprüften Beitrag steht, gelten Titel und Teaser.
- **Artikel ohne `<p>`:** Steht der Text in `<div>`, `<br>`, Listen oder nur in den strukturierten Angaben
  (`articleBody`), liest der Radar ihn jetzt auch; bisher blieb so eine Meldung ein bloßer Hinweis ohne Beitrag. Weist
  die Seite den Text als nicht frei zugänglich aus, wird er nicht gelesen.
- **Verstummte Quellen:** Gelingt der Abruf, aber es kommt wochenlang nichts an (Nachrichten 14 Tage, Termine und
  Kino 45), meldet der Wächter „Quelle liefert nichts mehr“. Eine Sperr- oder Zustimmungsseite statt eines Feeds ist ein
  Fehler, kein leerer Erfolg.
- **Suche ohne stille Lücken:** Die Runde durch die Google-Abfragen zählt Läufe statt Uhrzeit (bei einem Takt von
  sechs Minuten wären manche Orte nie drangekommen). Fällt eine Abfrage aus, gelten die Treffer der übrigen. Wer nach
  dem Zeitbudget fertig wird, zählt als Ausfall, und sein „unverändert“-Stand wird nicht gemerkt.
- **Zahlen im Faktencheck:** „4.500“, „4500“, „4'500“ und „4 500“ sind dieselbe Zahl, ebenso „35 Tausend“, „ten
  thousand“ und „1 lakh“. Bisher zerfiel „4.500“ in 4 und 500: Richtige Zahlen galten als erfunden, und „4 Redner,
  500 Gäste“ hätte „4.500 Gäste“ gedeckt.
- **Ankündigung in der Zeitung und Eintrag im Kalender sind ein Beitrag.** · Radar, 01.01. · Nennt eine Nachricht einen
  Ort mit kommendem Termin und ein weiteres gemeinsames Merkmal, entscheidet das Cluster-Modell, ob sie diesen Termin
  ankündigt; dann wird sie zur weiteren Quelle. Umgekehrt (Termin nach Nachricht) bleibt der Termin eigen, weil der
  Kalender der Website ihn braucht. Berichte nach dem Fest bleiben eigene Beiträge.
- **Fotos von Tempeln, Vereinen und Veranstaltern von selbst.** · Radar, 01.01. · **Am selben Tag abgeschaltet**
  (Eintrag oben, `RADAR_FOTOS_VERANSTALTER`). · Die automatische Bildkette nimmt das
  Teilbild einer Belegseite, wenn deren Host im Bildquellen-Register steht (Stufe `register`, Soll laut Spezifikation
  Bilder 2, Lücke L7). Alle Prüfungen des Agent-Wegs gelten (Agentur, Logo, Host, Größe), dazu robots.txt, nie heikle
  Themen, nie Plakate, kein Bild zweimal. Lizenz bleibt `presse-redaktionell`, nur Website. Der Autopilot gibt solche
  Beiträge nur auf dem Testsystem frei; auf tamil.de entscheidet ein Mensch (Entscheidung 11.11. bleibt). Eine freie
  Suche auf Wikimedia Commons gibt es bewusst nicht: Kein Programm sieht, ob das Foto zum Beitrag passt.
- **Lektorat arbeitet seine Vorschläge selbst ein.** · Befund beim Durchlauf, 01.01. · Bisher hielt fast jeder Vorschlag
  den Autopilot an (Regel A2), obwohl ihn niemand einarbeitete. Jetzt ersetzt oder streicht das Lektorat die Stelle
  selbst; Zahlen, Links und beanstandete Sätze bleiben geschützt. Was offen bleibt, steht weiter als Hinweis am Entwurf.
- **Autopilot auf dem Testsystem: auch Kinolisten und kleine Lücken.** · Projektkoordination, 01.01. (nicht Luis, nicht
  KBS; gilt, bis Luis etwas anderes sagt) · Es fehlen dürfen Ende, Veranstalter und Eintritt, nie Beginn, Stadt oder
  Land. Heikle Themen, Wartezeit und Tagesgrenze unverändert. Rückweg: `RADAR_AUTOPILOT_UMFANG=eng`. Auf tamil.de gelten
  immer die Regeln vom 18.12., auch mit dem Ja von KBS.
- **Suche ohne Ortsangabe, dazu Romandie und Tessin.** · Auftrag Luis („möglichst jede Information über Tamilen im
  DACH-Raum“), 01.01. · Google News wurde nur mit Land oder gelistetem Ort gefragt; ein Bericht aus Konz fehlte. Jetzt
  zuerst deutsche Wortformen ohne Ort, dazu Schweizer Verlage auf Französisch und Italienisch. Weiter 6 Abrufe je Lauf.
- **Deutsche Meldungen nur über Tamil Nadu oder Sri Lanka fallen heraus,** wenn sie keine Tamilen nennen · 01.01. ·
  präzisiert den Eintrag vom 12.11. (deutscher Text zählt als DACH-Bezug).

Zweiter Auftrag Luis, 1.1. nachmittags („Das Backend ist die meiste Arbeit. Setze um, fange an und erweitere.“). Die
Einzelheiten hat die Sitzung gewählt, nicht Luis:

- **Wächter gegen stillen Stillstand.** · Befund: Von 13.11. an fehlte der Schlüssel, und niemand merkte es. · Alle
  zehn Minuten prüft `news_radar waechter`, ob Beiträge entstehen und ankommen. Meldung im Cockpit und an
  `NOTIFY_WEBHOOK_URL`, mit Handgriff und Entwarnung. Er liest nur.
- **Störung beim Anbieter kostet keine Story.** · Guthaben leer, Schlüssel ungültig, Überlast: Der Radar hält die
  bezahlten Schritte an und macht von selbst weiter. Auch eine kurz nicht erreichbare Website kostet keine Freigabe.
- **Mehrdeutige Treffer prüft erst das kleine Modell** (`[bezug] stark` in `sources.toml`). · Befund: Meldungen wie
  „Kurdische Diaspora in Berlin“ belegten einen der fünf Tagesplätze. · Nur mit Modell; ohne Modell wie bisher.
- **Gleiche Geschichte, andere Überschrift oder Sprache:** wird vor dem Schreiben erkannt und angehängt statt doppelt
  geschrieben.
- **Google-News-Funde werden gelesen.** · Google liefert nur Titel. Der Radar sucht den Artikel beim Verlag selbst
  (Sitemap, Feed, WordPress-Suche), nie über den Google-Link. Gegen echte Verlagsseiten noch nicht geprobt.
- **Ohne lesbaren Beleg kein bezahlter Aufruf.** · Solche Storys enden mit „Ohne Beleg verworfen“ und leben wieder auf,
  sobald eine neue Quelle dazukommt.
- **GDELT als Quelle.** · Freie Nachrichtensuche, Nutzung laut Anbieter auch kommerziell mit Nennung. · Eine Abfrage je
  15 Minuten. Eine unbekannte Seite, die nur dort auftaucht, ist allein kein Beleg. Gegen den echten Dienst noch nicht
  geprobt.
- **Derselbe Verlag ist nie seine eigene zweite Quelle,** auch wenn der Artikel auf zwei Wegen gefunden wurde.
- **Tagesplätze verteilen sich:** gespeicherte Funde bekommen bis 12 Uhr ein Drittel, bis 18 Uhr zwei Drittel. So
  bleibt Platz für frische Meldungen.
- **Drei Storys zugleich** (`RADAR_PARALLEL_JOBS`) und Messung der Zeit vom Fund zum Entwurf unter `/kosten`. · Ziel
  von Luis: fünf Minuten.
- **Absage eines schon veröffentlichten Termins** meldet der Wächter. Der Radar ändert den Beitrag nicht selbst.
- **Artikel lesen, wenn nur der Text Tamilen nennt.** · Befund: Google News und GDELT suchen im ganzen Artikel, liefern
  aber nur die Überschrift; solche Treffer fielen still heraus. · Höchstens zwölf Artikel je Scan, zwei je Verlag,
  Ergebnis 14 Tage gemerkt (Migration 21). Das kleine Modell entscheidet danach, ob Tamilen Thema sind.
- **Ergiebigste Google-Abfragen alle 15 Minuten** (seit dem Nachmittag mit „Tamil Film/Schule/Verein …“) statt einmal je Stunde. · Weiter 6 Abrufe je Lauf; die Runde über alle
  Orte dauert dafür länger.
- **Kein Feed-Eintrag geht verloren.** · Befund: Brachte ein Feed mehr Neues als `max_items`, blieb der Rest liegen, bis
  sich der Feed wieder änderte; ebenso nach einem abgebrochenen Scan. · Jetzt liest der nächste Scan den Feed noch einmal
  ganz. Scheitert ein Scan, geht Freigegebenes trotzdem auf die Website.
- **Redeploy mitten in der Arbeit:** laufende Schritte gehen sofort zurück in die Schlange (vorher bis zu 25 Minuten
  Wartezeit und ein verlorener Versuch). Schritt und Folgeschritt werden zusammen gespeichert.
- **Mehr Themen gelten als heikel:** Gewalt, Verbrechen, Gedenken (Mullivaikkal, Maaveerar), Rassismus, Flucht, Parteien
  und Ämter im Bund. · Befund: „Messerangriff“ oder „Völkermord“ hätten die Regel „heikel nur von Hand“ (18.12.) nicht
  ausgelöst. Umgekehrt gelten „Gerichte“ aus der Küche nicht mehr als Justiz. Ein Grußwort der Bürgermeisterin ist frei.
- **Feste in zwei Städten sind nie eine Geschichte,** auch bei fast gleicher Überschrift.
- **„Gestern“ und „am Samstag“** rechnet der Radar vom Erscheinungstag der Quelle aus. Nennt sie keinen, bleibt das Datum leer.
- **Endprüfung fragt einmal nach,** wenn die zweite KI Sätze vergisst, statt den Beitrag anzuhalten. Zahlen, Namen und
  Verneinungen müssen weiter genau stimmen.
- **Vorschläge für eigene Quellen** stehen unter „Quellen“. Aufgenommen wird eine Quelle weiter nur von Hand.
- **Sicherung:** drei statt vierzehn Bildarchive, 14 Stände der Datenbank wie bisher. Sie liegt auf demselben Volume wie
  das Original; eine Kopie außerhalb des Servers fehlt noch.
- **Datum und Uhrzeit in üblichen Schreibweisen** („18 Uhr“, „18h30“, Jänner, französische und italienische Monate,
  Spannen). Laufende mehrtägige Feste gelten bis zum letzten Tag nicht als vorbei. Beginn, Ort und Eintritt liest der
  Radar auch aus Listen, Tabellen und strukturierten Angaben; solche Seiten bleiben kurzer Stoff, kein Volltext.
- **Fotos von Bilddiensten heißen „Symbolfoto“,** heikle Themen bekommen kein fremdes Foto, sondern die Titelkarte. Der
  Alt-Text behauptet nichts über ein Bild, das niemand angesehen hat.
- **Belegstellen gelten auch bei anderen Strichen, Leerzeichen und unsichtbaren Zeichen** als gefunden. Der Wortlaut
  muss weiter stimmen.
- **Abgesagter Termin geht nie von selbst raus:** Spricht eine Quelle der Story von Absage oder Verschiebung und der
  Beitrag nicht, wartet er auf einen Menschen.
- **Quelle ändert einen Termin unter derselben Adresse** (neuer Tag, abgesagt): Der Radar vergleicht bei jedem Scan,
  meldet es und hält den Entwurf an. Den Beitrag ändert er nicht selbst. Eine andere Uhrzeit am selben Tag erkennt er
  bei neu gefundenen Terminen (ältere haben keine Uhrzeit gespeichert).
- **Absage nach der Freigabe:** Auch ein schon freigegebener Termin wird zurückgehalten, wenn seitdem eine Absage
  gefunden wurde. Die Warnung bleibt, bis ein Mensch den Beitrag bearbeitet oder neu freigibt.
- **„In WordPress bearbeiten“ ist keine Freigabe:** Bricht die Übertragung ab, steht der Beitrag auf „Fehler“ und geht
  nicht von selbst online.
- **Filterprobe mit 86 Überschriften:** Orte wie Erlangen, Konz oder Davos zählen als DACH-Hinweis; Konzerte erkennt der
  Radar auch am Künstlernamen (Sid Sriram, Yuvan Shankar Raja …, nur mit Ort in DACH); LTTE-Prozesse, „Secondos“ und die
  Asylstatistik fallen nicht mehr heraus. Zwei neue Suchthemen (Künstler, Prozesse), Zahl der Abrufe je Lauf unverändert.
- **Cineplexx Österreich an:** Bisher hatte Österreich keine Kinoquelle. Der Radar prüft vor jedem Abruf die robots.txt
  und lässt es, wenn sie das Programm sperrt. Ein Film ohne Enddatum bleibt jetzt auch ab der zweiten Woche in der Liste.
- **Nicht lesbare Seite ist kein Urteil:** Antwortet eine Seite nicht, wartet der Treffer und wird nach sechs Stunden
  neu gelesen, statt als „nichts Tamilisches“ zu verschwinden.
- **Erschienene Beiträge korrigieren:** Im Cockpit speichern und „Korrektur übertragen“ wählen. Übertragen werden Text,
  Rubrik, SEO und Termindaten; Adresse, Datum und Bild bleiben. Handänderungen in WordPress werden dabei überschrieben.
- **Eventfrog gründlicher:** je Abruf ein Zusatzwort (Pongal, Kollywood, Sri Lanka …). Treffer ohne tamilisches Wort im
  Titel liest der Radar auf der Terminseite nach; steht dort auch nichts, fällt der Termin weg. Bisher kam jedes „Konzert“
  aus der unscharfen Suche ungeprüft durch.
- **Düsseldorfer Kinoreihe:** Die Adresse trägt die Jahreszahl; der Radar nimmt von selbst die Seite des neuen Jahres.
- **Bericht nach dem Fest ist eine eigene Story,** auch bei gleicher Überschrift wie die Ankündigung.
- **Abgelaufener Website-Zugang:** Freigegebenes wartet, statt einzeln als „Fehler“ zu enden; der Wächter meldet es.
- **Wochenblick, aus:** `RADAR_WOCHENBLICK=an` legt donnerstags eine Terminübersicht aus den veröffentlichten Beiträgen
  als Entwurf an, ohne KI. Freigabe von Hand, auch mit Autopilot.
- **Nicht entschieden, aus:** `RADAR_VERLAGE_ALLEIN=an` ließe einen Bericht von ARD, ZDF, SRF, ORF und Ähnlichen allein
  als Beleg gelten. Mehr Beiträge, aber ohne zweite Quelle. Wartet auf Luis.

## 28.12.2026

- **Eigener Anthropic-Schlüssel von Luis bis zur Übergabe.** · Luis, 28.12. („Vorerst eigener Schlüssel“) · Ändert
  vorläufig den Eintrag vom 18.12. (Konten bei KBS): Die Modellkosten trägt bis zur Übergabe Luis, danach stellt KBS
  den Schlüssel.
- **Autopilot auf dem Testsystem vor dem Ja von KBS.** · Luis, 28.12. („Ja, auf dem Testsystem“) ·
  `docs/abnahme/2026-12-28-autopilot-testsystem.md`. Für die echte tamil.de bleibt er gesperrt: Zeigt `WP_URL` oder der
  zuletzt veröffentlichte Beitrag auf tamil.de, gibt der Radar nichts selbst frei, bis `RADAR_AUTOPILOT_KBS=ja` steht.
- **Restliche Schritte des Backend-Plans vorbereitet.** · Luis, 28.12. („setzt im bestehenden Repository alles so um“) ·
  Cockpit-Seite `/funde` mit Suchprobe, Messung je Beitrag unter `/kosten` (`messwoche`), Anleitung
  `docs/uebergabe/radar-einschalten.md`.
- **SwissNews7 nur noch mit tamilischem Bezug.** · Befund beim Nachsehen, 28.12. · Der Feed bringt vor allem allgemeine
  Schweizer Nachrichten (Davos, Gotthardstau); sie belegten Plätze am Tageslimit. Rückweg: `bezug_noetig` entfernen.
- **Gedenk-Sperre ergänzt.** · Befund, 28.12. · Im Termin-Feed von SwissTamilMedia standen Ehrungen für Anton
  Balasingham und „எழுச்சி வணக்க நிகழ்வு“ ohne Sperrbegriff. Gleiche Linie wie am 12. und 13.11.
- **Quellen nachgesehen.** · 28.12. · Tamil Guardian, SwissTamilMedia, SwissNews7 und dein-dein antworten und haben
  aktuelle Einträge. The Hindu war von hier nicht prüfbar. Neue örtliche Quellen: keine aufgenommen, Prüfliste in
  `docs/uebergabe/radar-einschalten.md`. Bezahlte Nachrichtendienste: nicht gebucht (GNews ab 49 $, NewsAPI ab 449 $ im
  Monat).

- **Altersgrenze für wartende Meldungen.** · Luis, 28.12. („ja“ zu Aufräumen und Ausbau der Suche) · Nachrichten, deren
  jüngste Quelle älter als 72 Stunden ist (`RADAR_STORY_MAX_ALTER_STUNDEN`, 0 = aus), werden vor dem ersten bezahlten
  Schritt mit Grund verworfen; der Scan räumt auch die bestehende Warteschlange auf. Termine zählen nach dem
  Termindatum. Entwürfe, Nachträge, Dossiers und von Hand ergänzte Storys bleiben. Sonst hätte der Radar mit dem neuen
  Schlüssel zuerst Meldungen vom November geschrieben.
- **Fundspeicher (`funde`, Migration 18).** · Luis, 28.12. · Was am Tageslimit keine Story wird, bleibt gespeichert und
  kommt dran, sobald Platz ist. Nach der Altersgrenze gilt es als abgelaufen, gelöscht wird nichts. Zahlen in
  `/api/bericht` unter `funde`.
- **Mehr Orte und Themen in der Suche.** · Luis, 28.12. · Google News bekommt mehr Suchorte, fünf Themen und tamilische
  Schreibweisen. Die Zahl der Abrufe je Lauf bleibt gleich (6), nur die Runde dauert länger. Die Frage zur robots.txt von
  Google News bleibt offen (siehe `sources.toml`).

## 26.12.2026

- **Neue Instagram-Posts als Artikel und in der Bibliothek (Plugin 1.3.1).** · Luis, 26.12.: „die neuen post nachsehen auf
  instagram bitte auch direkt auf die live seite bringen und alles schonmal für wordpress aufbauen“. · Fünf Artikel, neu
  geschrieben und mit Quellen, vier Einträge unter `/reels/`; einmalig beim Start des Testsystems eingespielt
  (`wordpress/docker/inhalte/instagram-2026-12/`). **Ausgelassen:** Video vom 11.12. (fremdes TikTok-Material, kein Bezug zu
  Tamilen). Beim Artikel zum Rücktritt bei Hertha BSC steht nur, was der Verein mitteilt, ohne Foto. Mit dem
  Meta-Zugang übernimmt der automatische Abruf die Einträge. Umzug: `docs/uebergabe/umzug-wordpress.md`.

- **Quadratische Bilder im Aufmacher ganz zeigen (Theme 4.4.1).** · Befund beim Nachsehen, 26.12.: Das Instagram-Bild von
  Vijay war im breiten Aufmacher auf Stirn und Augen beschnitten. · Ab Tablet steht ein quadratisches oder hohes Bild ganz
  rechts, dahinter dasselbe Bild weichgezeichnet. Am Handy unverändert.

## 25.12.2026

- **Instagram-Bibliothek /reels/ (Theme 4.4.0, Plugin tamil-site 1.3.0).** · Luis, 25.12.: „Die Reels generell da anzeigen als
  bibliothekmäßig … wenn ein Reel gepostet worden ist, aktualisiert anzeigen immer direkt.“ und „Ja, so bauen“ zur
  offiziellen Schnittstelle. · Reels und Beiträge des eigenen Kontos über Metas Graph API, nur lesend, alle fünf Minuten;
  Vorschaubilder liegen bei uns, Videos laden erst nach Klick von Instagram. Schalter „instagram“ Standard aus; ohne
  Schalter, Zugang oder Inhalte ist nichts zu sehen. Anleitung: `docs/uebergabe/instagram-zugang.md`.
- **Kopf fest Tamil-Rot, ohne Milchglas (Theme 4.3.1).** · Luis, 25.12.: „Der Header ist immer noch weiß und färbt sich in
  rot, wenn man draufklickt. Der soll rot sein und sich in weiß färben.“ · **Hebt das Kopfglas vom 12.12. auf** (übriges
  Milchglas bleibt). Die Farbe steht jetzt am Kopf selbst statt in einer Zusatzebene; die weiße Punktebene der Rubriken
  wird in Ruhe nicht gezeichnet. In Chromium und WebKitGTK war der Kopf schon vorher rot, die Ursache auf dem Gerät von
  Luis ist nicht nachgestellt; beseitigt sind die beiden Stellen, an denen ein Browser Weiß zeigen konnte.

## 18.12.2026

- **KI-Dienste beim Kunden: Text über die Anthropic-API, Bilder über Google Gemini, beides auf Konten von KBS.** · Luis,
  18.12., im Backend-Chat („Gemini nehmen“; zuvor „Radar selbst per API“). · Der Radar schreibt dauerhaft selbst
  (`ANTHROPIC_API_KEY`, Tor B1); Claude Code ist nur die Brücke bis dahin, kein Abo-Login für den Server. KI-Symbolbilder
  über Gemini (`GEMINI_API_KEY`, `BILD_KI_FREIGABE`), echte Fotos (Commons, Quellen, optional Pexels) haben Vorrang.
  Liste der Konten: `docs/vertrag/zugaenge-kbs/`.
- **Autopilot: Veröffentlichen ohne Einzelfreigabe.** · Luis, 18.12. („Vorschläge passen“). · `docs/vertrag/festlegung-autopilot.md`,
  `docs/abnahme/2026-12-18-autopilot.md`. **Hebt auf:** A3 Nr. 4 der Übergabe („Freigabe bleibt Handarbeit“), soweit
  alle Regeln A1–A7 erfüllt sind; Ausnahmen bleiben beim Menschen (§8 Abs. 1). Echtbetrieb erst mit Zustimmung von KBS.

## 14.12.2026

- **Social: je Kanal ein eigenes Bild und ein eigener Text (Zweig `claude/dd-kanaele`).** · Wunsch von Luis · Instagram
  behält das Einzelbild 1080 × 1350, der Text verweist mit „Link in der Bio“ auf tamil.de (der Link bleibt zusätzlich
  im Text, weil der Abgleich nach einem Abbruch den Beitrag darüber findet). Facebook bekommt ein Querbild 1200 × 630
  (Foto links, rotes Feld rechts) und einen Text mit anklickbarem Link unter dem Titel und höchstens drei Hashtags.
  WhatsApp: Kanalbild 1080 × 1080, *Titel* fett, 1–2 Sätze, Link, höchstens 700 Zeichen. **Automatisch zu Facebook
  geht weiter, was Fassung 1 sagt** (dasselbe Einzelbild, derselbe Text wie Instagram, aber ohne „Link in der Bio“: dort steht wie bisher „Mehr auf tamil.de: <Link>“); Querbild und eigener Text
  nur über die neuen Schlüssel `facebook_bild = "quer"` und `facebook_text = "eigen"`, also mit neuer Fassung des
  Regelwerks und deren Freigabe durch KBS. Bis dahin liegen beide im Post-Paket zum Posten von Hand. WhatsApp geht
  über die Schnittstelle `WhatsAppTransport`; die einzige Umsetzung `PaketTransport` schickt nichts nach außen
  (Entscheidung vom 13.11. gilt weiter). Keine Migration nötig (Paket und Fassung liegen in vorhandenen Spalten).

## 13.12.2026

- **Social-Icons auch im Fuß (Theme 4.3.0).** · Luis, 13.12.: „Arbeite bis 19:00 an der Webseite … du planst, gibst frei, machst alles.“ · Unter „Folgen“ steht vor WhatsApp-Kanal und Instagram derselbe runde Knopf wie im Kopf, Tamil-Rot auf Weiß; Facebook erscheint, sobald die Adresse hinterlegt ist.
- **Kopf am Handy bleibt rot (Theme 4.2.1).** · Luis, 13.12.: „Der Header ist immer noch weiß, nicht rot.“ · Auf
  Handy und Tablet blieb eine angetippte Rubrik über `:hover` weiß stehen. Überfahren (weiß, Tamil Dots, rote Schrift)
  gilt jetzt nur für Maus und Trackpad (`hover: hover` und `pointer: fine`); beim Antippen zeigt sich das Weiß nur
  kurz (`.gedrueckt`, 0,22 s nach dem Loslassen weg). Gilt auch für die Social-Icons.
- **Direkt ausliefern.** · Luis, 13.12.: „Du sollst alles direkt auf Main mergen, nicht vorher rumpoppeln.“ · Nach
  jedem geprüften Website-Schritt ohne Rückfrage: Testzweig, `main` (Website-Pfade) und Redeploy von „tamil-web“ in
  Coolify selbst anstoßen. Zugangsdaten nie ins Repo.

## 12.12.2026

- **Milchglas (Theme 4.2.0).** · Luis, 12.12.: „Mach mal einen eleganten Milchglaseffekt über die ganze Seite. Schau
  dir vorher andere Seiten an, die ein bisschen Transparenz, ein bisschen Glas mit reinbringen.“ · Vorbilder gemessen
  (Apple, Arc, Linear, Stripe). **Glas bekommen:** der stehende Kopf (rotes Glas), die Zeile „Neu“ über dem Hero
  (dunkles Glas), das Paneel „Mehr“ (helles Glas), das Suchfeld im Kopf, die Zone unter der Schrift im Hero und in
  den großen Bildfeldern, das Schild „Symbolbild“. **Kein Glas:** Inhaltsflächen, Karten auf Weiß, kleine Bildkarten
  (gemessen: Scrollen würde spürbar langsamer), „Diese Woche“, Fuß, Anzeigen; die Zeile „Neu“ außerhalb der
  Startseite bleibt schwarz. Ganz oben auf der Seite ist der Kopf deckend Tamil-Rot, das Glas blendet erst über
  Inhalt ein. Ohne `backdrop-filter` und mit „Transparenz reduzieren“ gelten die deckenden Flächen. **Abweichend vom
  Auftrag entschieden:** Das Suchfeld ist dunkel getönt statt weiß getönt (weißer Platzhalter auf weiß getöntem Rot
  käme nicht auf 4,5 : 1); die Tönung des Kopfs ist ein abgedunkeltes Tamil-Rot, damit das Glas über weißem Inhalt
  Tamil-Rot zeigt und kein Rosa. Werte und Kontraste: `DESIGN.md` „Milchglas“.
- **Der Kopf bleibt rot; Weiß nur beim Überfahren und Antippen.** · Luis, 12.12.: „Der Header ist rot; wenn du
  draufklickst bzw. drüber gehst, weiß mit den Dots und mit roter Schrift. Oben normal rot, in einer Linie mit
  Nachrichten, Magazin, News soll rot sein.“ · Bestätigt den Eintrag unten. In der roten Zeile ist in Ruhe nichts
  weiß (auch das Suchfeld nicht mehr). Am Handy und Tablet zeigt das Antippen einer Rubrik, von „Mehr“ und eines
  Social-Icons denselben Zustand wie das Überfahren, ohne die Navigation zu verzögern.
- **Social-Icons im Kopf (Theme 4.2.0).** · Luis, 12.12.: „Oben sollen die Icons sein von Instagram, Facebook und
  WhatsApp für die Gruppen etc. Guck, was du selber findest, den Rest schicke ich dir.“ · Reihenfolge Instagram,
  Facebook, WhatsApp. Am Handy und Tablet in der obersten Kopfzeile links neben der Lupe, ab 1024 px rechts in der
  Zeile „Neu“ (in der roten Zeile ist kein Platz); das Datum daneben weicht, wenn die Schlagzeilen den Platz
  brauchen. Hinterlegt sind der WhatsApp-Kanal und Instagram (beide auf der echten tamil.de verlinkt). **Für Facebook
  gibt es keine Adresse** (auf tamil.de nicht verlinkt), es wird keine erfunden: Das Icon ist gebaut und erscheint,
  sobald die Adresse im Customizer steht. **Offen bei Luis:** Facebook-Adresse, weitere Gruppen.
- **Mehr Bewegung (Theme 4.2.0).** · Luis, 12.12.: „Generell muss auf die Seite mehr Animation rein.“ · Aufbauend auf
  Bewegung D: Liste „Neueste“ und kleine Kacheln blenden gestaffelt ein, die rote Linie der Blocktitel zieht von
  links auf, Bilder zoomen beim Überfahren sanfter (1,04 in 0,6 s) und der Punktbogen geht mit, der Hero zoomt
  langsam und bringt den Text beim Wechsel gestaffelt, Kopf, Paneel „Mehr“, Knöpfe und Icons geben kurze
  Rückmeldung. **Ändert „Der erste Bildschirm bewegt sich nie von selbst“ (16.11.) für den Hero:** Sein Bild zoomt
  von selbst. Weiter gilt: nur ohne „Bewegung reduzieren“, ohne Skript ist alles sofort sichtbar, kein Layout-Sprung.
  Liste mit Dauern: `DESIGN.md` „Mehr Bewegung“.
- **Hero: weiße Schrift direkt auf dem Bild (Theme 4.1.2).** · Luis, 12.12.: „Das Bild soll transparent sein … nur
  mit Schrift da drauf, wie bei Bild … dass nichts in Rot draufsteht, sondern dass das ganze Bild ersichtlich ist …
  das Bild als Hintergrund, nur mit Schrift auf dem Bild immer.“ · **Hebt für den Hero auf:** „kein Text auf dem
  Foto“ (8.12.) und „rote Schrift auf Weiß unter dem Bild“ (11.12.). Dachzeile, Titel, Datum und Balken stehen weiß
  unten im Foto; lesbar durch einen weichen dunklen Verlauf am unteren Rand und einen Schatten an der Schrift, keine
  Farbfläche. Bild am Handy 4:5 statt 4:3, damit unter der Schrift genug Foto bleibt. Weiter ohne Pfeile und ohne
  Pause-Knopf.
- **Kopf durchgehend rot; Weiß nur beim Überfahren (Theme 4.1.2).** · Luis, 12.12.: „Der Header soll nicht weiß
  sein, sondern rot, und weiß nur, wenn man drauf geht, mit roter Schrift … wenn man drüber slidet, mit den Dots
  drin.“ · **Berichtigt den Eintrag vom 11.12. zur geöffneten Rubrik:** Sie bekommt kein weißes Feld; sie ist rot
  mit weißer Schrift und einem weißen Strich darunter. Weiß mit roter Schrift (Tamil Dots) wird eine Rubrik nur beim
  Überfahren, im Tastaturfokus und im Moment des Drückens.

## 11.12.2026

- **Website-Stände gehen direkt auf `main`.** · Luis, 11.12., im Chat: „pushe immer direkt auf main, um uns das
  zusammen anzuschauen“. · **Hebt für die Website auf:** „gemergt wird nur per PR und nach dem jeweiligen Tor“ und
  „auf `main` nur live Geprüftes“. Ablauf: bauen auf `claude/klar2-ausbau`, merge nach `claude/radar-multiagent`,
  sofort Abgleich der Website-Pfade nach `main` (`wordpress/themes/tamil`, `wordpress/plugins/tamil-site`,
  `wordpress/dev`, `wordpress/docker`, `wordpress/Dockerfile`, `design/`-Teile, `DESIGN.md`, `tests/wp`,
  `docs/branding`, `docs/uebergabe`, `docs/entscheidungen.md`). Vor jedem Push lokal: Lint, betroffene Tests,
  `shots.mjs`. Unverändert: nie force, nie `--no-verify`, keine Geheimnisse. Backend-Code schiebt dieser Chat nicht
  nach `main`. **Offen:** Die Coolify-App „tamil-web“ baut von `claude/radar-multiagent`; sichtbar wird `main` erst,
  wenn sie auf `main` umgestellt und neu deployt wird (nur Luis).
- **Hero-Band ohne Schwarz, Schrift rot, nur Balken, kein Pause-Knopf (Theme 4.1.1).** · Luis, 11.12., zum
  Bildausschnitt des Bands: „das raus, also nur Balken; der schwarze weg, soll transparent mit roter Schrift sein,
  und ohne Pause.“ · **Ändert „Text im schwarzen Band“ vom 8.12.** Dachzeile und Titel stehen unter dem Bild auf dem
  weißen Seitengrund in Tamil-Rot (6,6 : 1), das Datum in Grau; Balken rot auf Grau (Spur 3,0 : 1), der Punktbogen in
  der roten Fassung. Weiter gilt: nichts liegt auf dem Foto. **Bewusste Abweichung auf Anweisung:** Ohne Pause-Knopf
  ist WCAG 2.2.2 nur eingeschränkt erfüllt; es bleibt das Anhalten bei Überfahren, Tastaturfokus und Berührung und
  der Stillstand bei „Bewegung reduzieren“. Rückweg: Knopf rechts neben den Balken wieder einsetzen.
- **Geöffnete Rubrik im roten Kopf: weißes Feld mit roter Schrift.** · Luis, 11.12.: „einfach der Header zum
  Auswählen, was man lesen will, rot machen; wenn man drauf klickt, wird der weiß, mehr nicht.“ · Bisher schwarz mit
  weißer Schrift. Derselbe Zustand beim Drücken. Kopf und Zeile „Neu“ sonst unverändert.
- **Backend-Übergabe heißt jetzt `docs/uebergabe/backend-start.md`.** · Luis, 8.12.: Die Zusammenarbeit mit dem
  bisherigen Backend-Entwickler ist beendet, Luis führt das Backend in einem eigenen Chat. Die Datei ist die
  Start-Anleitung für diesen Chat.

## 08.12.2026

- **Neustart des Frontends (Theme 4.1.0): Tamil-Rot `#B52224` ist die einzige Markenfarbe, das Weinrot ist raus.** ·
  Luis, 8.12., sinngemäß im Chat: Das Weinrot muss raus (auch aus dem Logo), zurück zum normalen Tamil-Rot („weil der
  Kunde das so will“). · Gemessen ist das Rot der heutigen tamil.de `#B52224` (Weiß darauf 6,6 : 1). Dazu nur Schwarz
  `#000000` für dunkle Flächen („Diese Woche“, Textband des Hero, Zeile „Neu“, Zeile mit Rechtlichem im Fuß) und Weiß.
  **Hebt die Markenfarben vom 19.11. auf** (Titan Red `#660000`, Impact Red `#B30000`, abgeleitet `#520000`): Diese
  Werte kommen im Theme und in `design/tokens.css` nicht mehr vor (Test `tests/test_farben.py`). Kleine rote Schrift
  auf Schwarz gibt es nicht; Rot steht auf Schwarz nur als Fläche, Punkt oder Linie. Wo früher zwischen Titan und
  Impact gewechselt wurde (Überfahren von Knöpfen und Links), geht es jetzt nach Schwarz.
- **Wortmarke umgefärbt: in Tamil-Rot und in Weiß.** · Luis (8.12., „auch aus dem Logo“) · **Ändert die Festlegung vom
  20.11. („genau so übernehmen“) und vom 3.12. („nicht umgefärbt“) in der Farbe**, nicht in der Form: dieselbe
  Wortmarke (`design/inhalte/logo-wortmarke.png`, 1920 × 519), nicht nachgezeichnet, nicht verzerrt.
  `design/inhalte/wortmarke_bauen.py` färbt die weinroten Punkte auf `#B52224` (das dunkelgraue „.de“ bleibt) und baut
  eine ganz weiße Fassung: `wortmarke.webp/-2x.webp/.png` (rot) und `wortmarke-weiss.webp/-2x.webp/.png`.
- **Kopf in Tamil-Rot mit weißer Wortmarke.** · Luis (8.12.): „Kopf: Tamil-Rot, Logo weiß“; der weiße Kopf gefällt
  nicht. · **Hebt den weißen Kopf A „Groß und ruhig“ vom 3.12. auf.** Desktop: eine rote Zeile von 64 px (Wortmarke
  38 px, Rubriken, „Mehr“, Suchfeld), sie bleibt beim Scrollen stehen; darunter die schwarze Zeile „Neu“ (44 px) mit
  den zwei neuesten Schlagzeilen. Handy und Tablet: Wortmarke und Suche, darunter die Rubriken zum Wischen; stehen
  bleibt die Rubrikzeile mit kleiner weißer Wortmarke. Die Tamil Dots beim Überfahren bleiben (Punkte wachsen zu Weiß,
  Schrift wird Tamil-Rot). **Abweichung vom Auftrag, eigene Entscheidung:** Das Datum steht am Desktop rechts in der
  schwarzen Zeile statt in der roten; in der roten Zeile (höchstens 1200 px) sind 1184 px belegt. Rückweg: weniger
  Rubriken im Band oder ein schmaleres Suchfeld. Der Fuß bleibt weiß mit roter Wortmarke, die Zeile mit Rechtlichem
  ist schwarz.
- **Hero: Bild über die ganze Breite, wechselt von selbst zur Seite, ohne Pfeile; Text im schwarzen Band darunter.** ·
  Luis (8.12.): „Hero-Text: eigene Fläche unter dem Bild, nichts liegt auf dem Foto.“ · Bis zu fünf Beiträge (der
  gesetzte Aufmacher zuerst, dann die neuesten mit eigenem Foto ab 960 px Breite, nie ein Symbolbild), Wechsel alle
  6 Sekunden, mit dem Finger wischbar, Striche und ein Pausenknopf als Knöpfe. Hält beim Überfahren, bei Tastaturfokus,
  Berührung und im unsichtbaren Tab; mit „Bewegung reduzieren“ und ohne JavaScript steht der erste Beitrag. Hero-Beiträge
  stehen darunter nicht noch einmal. **Der Wow-Aufmacher (3.17.0) ist entfernt** (`inc/wow.php`, `wow.js`, Option im
  Customizer). Am Hero-Bild liegt damit kein Titel im Bild; das ist die benannte Ausnahme „Hero“ in
  `wordpress/dev/bilder_pflicht.mjs`, der Punktbogen sitzt unten rechts im Band.
- **Startseite mit eigenem Magazin-Raster.** · Luis (8.12.): „Anordnung: ohne fremde Vorlage, eigenes Magazin-Raster.“ ·
  Unter dem Hero „Top-Meldungen“: ein großes Feld, zwei mittlere und rechts die nummerierte Liste „Neueste“ (1–6, große
  rote Ziffern, schwarze Titel, **ohne Bilder**: benannte Ausnahme von der Bilderpflicht vom 17.11., nur für diese
  Liste). „Diese Woche“ ist ein schwarzes Band, am Handy liegen die Karten nebeneinander und lassen sich wischen.
  Rubrikblöcke wechseln: großes Bild mit Stapel daneben, dann drei Karten. Stadtstreifen, Küche, alle anderen
  Seitentypen und die Startseiten-Proben sind nur umgefärbt.
- **Grenze:** `main` bleibt auf 3.18.0, bis Luis den Stand gesehen hat. Cockpit, Social-Vorlagen und das Plugin
  `tamil-site` (Fallbackfarben in `consent.css`, `werbung.css`, Ansichten der Werbung) zeigen noch Weinrot; das Backend
  gehört dem Backend-Chat (`docs/uebergabe/backend-start.md`, Abschnitt 0b). Abnahme: `docs/abnahme/2026-12-08-neustart-frontend.md`.

## 03.12.2026

- **Umbau nach Vorlage „Satellex“ begonnen und am selben Tag vollständig zurückgenommen.** · Luis · Der Umbau der
  Website auf ein Nachrichten-Layout nach Vorlage (Theme 4.0.0) wurde am 3.12. begonnen und auf Ansage von Luis
  („Wieder zurück zur alten Version“) noch am selben Tag ganz zurückgenommen. Der Stand ist wieder Theme 3.17.1; nichts
  aus dem Umbau gilt. Die Sicherung des abgebrochenen Stands liegt auf dem Branch `claude/satellex-versuch` (Rohmaterial,
  nicht geprüft, nicht zurückholen ohne neuen Auftrag).
- **Logo auf der Website nur noch die Wortmarke „tamil.de“ (Theme 3.18.0).** · Luis, wörtlich: „Den unteren Teil können
  wir wegtun, also dass nur noch tamil.de drauf steht.“ · Das ändert die Festlegung vom 20.11. („genau so übernehmen“)
  **nur im Zuschnitt**: dasselbe Logo, oben auf die Wortmarke beschnitten (`design/inhalte/logo-wortmarke.png`,
  1920 × 519), nicht nachgezeichnet, nicht umgefärbt, nicht verzerrt. Die Zeilen „portal • lifestyle • entertainment“
  und „& KOMMUNITYPLATTFORM DER COMMUNITY“ entfallen in Kopf, stehender Leiste, Fuß, Schema (Herausgeber-Logo) und im
  Standard-Teilenbild. Favicon „t.“ bleibt. Die alten Logodateien bleiben unter `design/inhalte/` liegen. Nicht
  umgestellt (nicht Teil der Website): `screenshot.jpg` des Themes, Social-Muster, Cockpit.
- **Kopf A „Groß und ruhig“ gewählt (Theme 3.18.0).** · Luis, wörtlich: „A, Groß und ruhig: wie heute, aber
  aufgeräumt, mit größerem Logo und etwas höherem Rubrikband.“ · Gebaut vom Theme-Bauer nach den Maßen der Vorschau
  `design/richtungen/klar2/kopf/` (Branch `claude/wow-referenzen`). Maße und Aufbau: `DESIGN.md`, Abschnitt
  „Bausteine“. Kurz: Desktop eine weiße Kopffläche von 100 px (Wortmarke 68 px, daneben „Neu“ mit zwei Schlagzeilen
  untereinander, rechts Datum über dem Suchfeld), Rubrikband 54 px, Kopf gesamt 154 px (vorher 179); Handy Zeile „Neu“,
  Logozeile mit Wortmarke 40 px und Lupe, Band 48 px, gesamt 149 px (vorher 159); stehende Leiste 48 / 46 px mit der
  Wortmarke auf weißer Fläche. Farben, Schrift und Radien unverändert, keine neue Farbe; alles unter dem Kopf bleibt
  wie in 3.17.1.
  - **Vom Bauer entschieden** (in der Vorschau nicht ausprobiert): Tablet (600 bis 1023 px) bekommt den Aufbau des
    Handys mit Datum und „Suche“ in der Logozeile, weil neben dem Logo für Schlagzeilen kein Platz ist. Schlagzeilen
    neben dem Logo stehen nie abgeschnitten: bis 1239 px die Fassung mit 44 Zeichen, darüber höchstens 72 Zeichen, am
    Wortende gekürzt (nicht der ganze Titel, lange Titel liefen sonst in die Auslassung). Von 1024 bis 1239 px stehen
    die Rubriken enger (10 px Innenabstand), sonst läge in der stehenden Leiste „Kontakt“ unter „Mehr“ (das tat es
    schon in 3.17.1 bei 1024 px).
  - **Harte Regel von Luis (3.12.): Nichts überlappt.** Kein Text über einem Bild, kein Bild über Text, kein Text
    abgeschnitten, bei 390, 820, 1024, 1100, 1280 und 1440 px. Für den Kopf misst das `wordpress/dev/kopfmasse.mjs`
    (Test `tests/wp/test_kopf.py`).
- **„Diese Woche“: leere Kinokarte auf der Linie der Terminbilder (Theme 3.18.0).** · Korrektur, keine
  Gestaltungsentscheidung. Läuft kein Film und gibt es keine Bildkachel, steht die leere Kinokarte neben den Terminen.
  Ihr Bild endete 41 px unter dem Terminbild (1280 und 1440 px), weil die Regel für gleich hohe Bilder nur Karten mit
  Titel im Bild erfasste. Die Zusammenstellung kam am 22.11. nicht vor (damals lief ein Film). Jetzt gilt die Regel für
  jede Karte der Reihe; Test `tests/wp/test_woche_leere_kinokarte.py` für ein, zwei und drei Termine.

## 22.11.2026

- **Unterlagen nachgezogen:** Übergabe an Nick bereinigt, Spalte „Stand“ im Leistungsverzeichnis aktualisiert (Ja von
  Luis am 22.11.). Kein Leistungstext geändert. · Luis
- **Probe „Ausgabe“: Fehler aus der zweiten unabhängigen Kritik behoben (Theme 3.17.1).** · Korrekturen, umgesetzt
  vom Theme-Bauer im Auftrag der Hauptsitzung. **Keine Gestaltungsentscheidung**; was die Kritik an Gestaltung und
  Inhalt anmerkt (Kinozahlen, wählbare Städte, tamilische Schrift, Gewichtung, Symbolbilder), bleibt bei Luis.
  - **Stadtwahl leerte die Karten** (alle vier Proben, nur ohne „Bewegung reduzieren“): Die Stadtwahl suchte den
    umschaltbaren Kopf eines Fachs über `[data-art]`; dasselbe Attribut setzt `app.js` für das Einblenden an jede
    Karte. In Fächern ohne solchen Kopf traf die Suche die erste Karte und überschrieb sie mit leerem Text. Der Kopf
    hat jetzt ein eigenes Kennzeichen (`data-fach-kopf`). Die Browser-Tests der Stadtwahl laufen nun auch mit Bewegung.
  - **Vergangener Termin nie als Cover der Ausgabe:** Ist der Aufmacher ein Beitrag, dessen Termin vorbei ist, rückt
    der erste Beitrag mit eigenem Foto ohne vergangenen Termin aufs Cover, sonst der neueste ohne vergangenen Termin;
    der verdrängte Beitrag wird ein Beistück. Gilt nur für diese Probe; `tamil_start_auswahl()` und Cover First
    bleiben unverändert.
  - **Ersatzhinweis im Streifen:** am Handy als ganzer Satz über der Reihe („Für … kein Termin. In der Reihe stehen
    Termine aus anderen Städten.“), ab 600 px wie bisher in der Spalte. Spaltentitel stehen immer auf einer Höhe.
  - **Titelbild am Handy:** `sizes` nennt die wirkliche Bildbreite (Höhe mal Seitenverhältnis, bei 16:9 222vw statt
    100vw), der Browser lädt damit die größte passende Fassung. Mehr als das Original gibt es nicht her: Viele Bilder
    im Bestand sind nur 900 bis 1200 px breit und bleiben am Handy bei Faktor 2 weich (Datenbefund, nicht behoben).
  - **Titelstufen am Handy:** großes Beistück 20 px (vorher 24), kleine 17 px (vorher 19); der Covertitel bleibt.
  - **Bildkanten auf gemeinsamen Linien (Vorgabe von Luis, 22.11.: „Das muss alles auf einer Höhe sein“).** Gilt für
    die normale Startseite und die Ausgabe ab 600 px: Oberkante der Bilder in allen Spalten gleich, Unterkante des
    letzten Bilds jeder Spalte gleich; Text unter einem Bild steht unter dieser Linie. Geändert: Aufmacher neben
    „Weitere Meldungen“ (die Überschrift steht über der Bildlinie, die drei Karten teilen sich die Höhe des
    Aufmacherbilds; **das ändert die normale Startseite bewusst**), „Diese Woche“ (Kinokarte: Bild in der Bildzeile,
    Städte darunter; Kino und Termine in einer Reihe mit gleich breiten Spalten), Beistücke der Ausgabe. Nicht
    angeglichen: der Wow-Aufmacher (eigene Bahn, derzeit aus) und „Diese Woche“ mit mehreren Filmen untereinander.
    Messung: `wordpress/dev/kantenlinie.mjs`, Regel in `DESIGN.md`.
  - **Streifen mit weniger als drei Karten:** Die Karten werden breiter und füllen die Reihe (ab 600 px); eine
    einzelne Karte wird so breit wie bei zweien, nicht bildschirmfüllend.

- **Vierte Startseiten-Probe „Ausgabe“ (Theme 3.17.0, `/?probe=ausgabe`).** · Auftrag von Luis (Block 1) nach der
  Empfehlung der unabhängigen Kritik vom 22.11., gebaut vom Theme-Bauer im Auftrag der Hauptsitzung
  - **Das ist keine Entscheidung, Luis wählt.** Die normale Startseite und die drei Proben bleiben unverändert; die
    Probe gibt es nur mit dem Schalter „Startseiten-Proben“, mit `noindex`, nirgends verlinkt.
  - **Cover:** die Titelgeschichte über die volle Breite. Titel im Bild 32 px am Handy bis 60 px am Desktop, nach
    Länge in Stufen kleiner, nie gekürzt. Die Bildhöhe richtet sich nach dem Bildschirm, damit Bild und ganzer Titel
    im ersten Bildschirm stehen (Handy mindestens 407 px, Desktop 480 bis 640 px).
  - **„Tamil in meiner Stadt“ als Streifen auf Titan** direkt unter dem Cover: Stadtwahl und eine Reihe mit Filmen ab
    heute und Terminen ab heute, wischbar mit Balken und Pfeilen. Nur Kommendes, keine Geschichten; wählbar sind nur
    Städte mit Vorstellung oder Termin. Der Streifen **ersetzt in dieser Probe „Diese Woche“**; damit gibt es dort
    nur noch eine Kinozählung (Kinos mit Vorstellung ab heute, bei Abweichung „ab heute noch N von M Kinos“).
  - **Beistücke mit Gewicht:** ein großes Stück mit zwei kleineren daneben, „Weitere Meldungen“ gespiegelt mit einer
    großen Karte und drei flachen. Jeder Beitrag bleibt eine Bildkarte mit Titel im Bild und Punktbogen.
  - **Tamilische Schrift, nur aus dem Bestand:** die tamilischen Rubriknamen aus `inc/rubriken.php` stehen in den
    Rubrikkacheln über dem deutschen Namen und einmal am Kontextfeld der Titelgeschichte (`lang="ta"`, Catamaran).
    Das weicht in dieser Probe von „Nur Deutsch“ (Luis, 09.11.) ab, weil der Auftrag es so vorgibt; es gilt nur
    hier und ist keine neue Regel. Übersetzt oder erfunden wird nichts; tamilische Titel gibt es im Bestand nicht.
  - Aufbau: `design/richtungen/klar2/proben-start/ausgabe.md`. Code: `inc/proben.php`,
    `template-parts/home/probe-ausgabe.php`, `stadt-streifen.php`, `assets/js/streifen.js`, `inc/anreisser.php`
    (`tamil_kacheln()` mit Schalter für den tamilischen Namen), Tests in `tests/wp/test_startseiten_proben.py`.

- **Startseiten-Proben: Wahrheits- und Datenfehler behoben (Theme 3.16.1).** · Korrekturen aus der unabhängigen
  Kritik vom 22.11., umgesetzt vom Theme-Bauer im Auftrag der Hauptsitzung
  - **Das ist keine Gestaltungsentscheidung.** Die drei Proben bleiben, wie sie sind; welche Richtung gilt, entscheidet
    Luis. Die Dopplung „Stadtbereich zeigt dieselben Karten wie Diese Woche“ ist bewusst nicht angefasst.
  - **Eine erklärte Kinozahl:** „Diese Woche“ nennt alle Kinos der Kinoliste, „Tamil in meiner Stadt“ nur die mit
    Vorstellung ab heute. Weichen die Zahlen ab, steht im Stadtbereich „ab heute noch N von M Kinos“.
  - **Vergangene Termine:** Das Kontextfeld der Titelgeschichte schreibt einen Termin vor heute als „war am …“.
  - **„Zuletzt erschienen“ (News First):** Fehlt die Titelgeschichte in der Liste, obwohl sie nach ihrem Datum
    hineingehört, sagt eine Zeile unter der Überschrift das und führt zu ihr. Die Auswahl bleibt unverändert.
  - **Dünne Stadt:** Hat die gewählte Stadt in einem Fach nichts, zeigt das Fach den Bestand aus allen Städten mit
    einer Zeile darüber („In Bern gerade kein Film. Im Kino anderswo:“). Leersätze stehen nur noch, wenn es nirgends
    etwas gibt; sie sind kurz und nicht mehr fett.
  - **Stadtauswahl:** Gezählt werden die 200 neuesten Beiträge mit Ort (vorher 24). Wählbar ist jede Stadt mit Kino
    ab heute, kommendem Termin oder zwei Beiträgen. Unter „Alle Städte“ stehen nur Geschichten der letzten 60 Tage,
    neueste zuerst (vorher Rubrik Community zuerst, ohne Altersgrenze); das Fach heißt dort „Aus den Städten“ und
    entfällt ohne junge Geschichte.
  - Code: `inc/proben.php`, `inc/anreisser.php` (`zahl_text`), `template-parts/home/stadt.php`, `probe-news.php`,
    `assets/js/stadt-start.js`; Tests in `tests/wp/test_startseiten_proben.py`.

## 21.11.2026

- **Drei Startseiten-Proben zum Vergleichen (Theme 3.16.0; Masterplan von Luis vom 21.11., Teil B, Ticket TML-W06).**
  · Luis, umgesetzt vom Theme-Bauer im Auftrag der Hauptsitzung
  - **Das ist keine Entscheidung über die Startseite.** Gebaut sind drei Proben für den ersten Bildschirm, damit Luis
    vergleichen und wählen kann: „Cover First“ (`/?probe=cover`), „News First“ (`/?probe=news`), „Community First“
    (`/?probe=community`). Bauvorgabe und Begründung: `design/richtungen/klar2/proben-start/`.
  - **Nur mit Schalter:** Customizer „Tamil.de → Startseite → Startseiten-Proben“ (`tamil_startseiten_proben`,
    Standard aus). Ist er aus oder der Wert unbekannt, steht exakt die normale Startseite da (geprüft: gleiche
    Ausgabe wie vor dem Einbau). Probenseiten tragen `noindex`, werden nicht zwischengespeichert, sind nirgends
    verlinkt und zeigen oben einen kleinen Umschalter zwischen den Proben und der normalen Startseite.
  - **Gleiche Beiträge, kein eigener Zwischenspeicher:** Die Proben ordnen die acht Beiträge neu, die
    `tamil_start_auswahl()` für den ersten Abschnitt schon reserviert (Aufmacher, Nebenstücke, Meldungen). Alles
    darunter bleibt die bestehende Seite; die Werbeplätze nach F3 stehen an ihrem Ort (Leaderboard nach den
    Rubrikkacheln, Billboard nach „Küche“, Fuß, Handy-Leiste).
  - **Neu in allen Proben: „Tamil in meiner Stadt“** (Kino, Termine, Geschichten mit Ort, Stadtwahl). Die Wahl bleibt
    nur im `localStorage` des Browsers; kein Cookie, keine Anfrage an den Server, keine Standortabfrage. Ohne Skript
    steht der Zustand „Alle Städte“. Städte kommen aus `kino_fakten`, den Termin-Feldern und dem Freitext „Ort der
    Meldung“; ein eigenes Stadt-Feld gibt es nicht.
  - **Nichts erfunden:** kein Etikett „Warum das wichtig ist“ (das Feld gibt es nicht), „Heute wichtig“ nur mit einem
    Beitrag von heute, sonst „Zuletzt erschienen“; Uhrzeit nur bei Beiträgen von heute oder gestern.
  - **Offen bei Luis** (Fragen 1 bis 5 der Bauvorgabe): eigenes Feld für den Kontextsatz, Dopplung mit „Diese
    Woche“, tägliche Beiträge, Stadt und Land als eigene Felder, Abweichungen vom Brief §10 bei Cover First.
  - Code: `inc/proben.php`, `template-parts/home/probe-*.php`, `template-parts/home/stadt.php`,
    `assets/js/stadt-start.js`, `assets/js/stadt.js`, Abschnitt „Startseiten-Proben“ in `assets/css/theme.css`;
    Test `tests/wp/test_startseiten_proben.py`.
- **Grundlage reparieren (Theme 3.15.0; Masterplan von Luis vom 21.11., Teil A, Tickets TML-W02, TML-W03, TML-W05).**
  · Luis, umgesetzt vom Theme-Bauer im Auftrag der Hauptsitzung
  - **Cover mit Ablauf (TML-W02):** Ein abgelaufenes Cover bleibt nie stehen. Ein im Customizer gesetzter Aufmacher
    gilt bis zum Ende des Tages „Aufmacher gilt bis“ (neues Datumsfeld, Zeitzone der Website). Ohne Datum gilt er
    höchstens sieben Tage ab dem Eintragen der Beitrags-ID (Zeitpunkt in der Option `tamil_aufmacher_seit`,
    geschrieben bei jeder Änderung der ID). **Altbestand** ohne Zeitpunkt (Cover vor 3.15.0 gesetzt): Es zählt die
    Veröffentlichung des Beitrags plus sieben Tage, nicht das Änderungsdatum, damit eine Tippfehlerkorrektur kein
    altes Cover verlängert. Folge beim Ausrollen: Ein heute gesetzter Aufmacher, dessen Beitrag älter als sieben Tage
    ist, fällt sofort weg; wer ihn halten will, trägt das Datum ein. Ein markierter Beitrag („oben halten“) ist nur
    sieben Tage nach Veröffentlichung Cover. Danach greift die bisherige Kette (neuestes Foto). Der Customizer sagt
    am Feld, bis wann das Cover gilt oder seit wann es abgelaufen ist. Der Zwischenspeicher der Startseite trägt
    das Tagesdatum im Schlüssel und zusätzlich die Frist des Covers. Code: `inc/queries.php`
    (`tamil_cover_manuell()`), `inc/customizer.php`; Test `tests/wp/test_cover_ablauf.py`.
  - **„Diese Woche“ nur mit kommenden Vorstellungen (TML-W03):** Die Bildkacheln zeigen nur noch Beiträge, deren
    Film laut Kinoliste (`kino_fakten`, `tamil_kino_filme()`) mindestens einen Spieltag ab heute hat: Beiträge der
    Rubrik Kino mit genau demselben Filmschlüssel (Film aus der Kinoliste oder Titel in Anführungszeichen), dann die
    Kinolisten selbst. Die Regel „Kino-Beiträge der letzten 30 Tage“ (17.11.) entfällt; ein neuer Beitrag über einen
    Film ohne kommende Vorstellung steht dort nicht mehr. Gibt es keine, bleiben die Plätze leer und das Raster
    rückt zusammen. Die Datenquelle (Plugin, Radar) ist unverändert. Test `tests/wp/test_woche_spieltage.py`.
  - **Ein Radius (TML-W05):** `design/tokens.css` führt jetzt wie das Theme `--radius: 10px` und
    `--radius-klein: 6px` (dort stand noch 0 aus der Zeit vor 3.9.0). `tests/test_tokens_radius.py` vergleicht beide
    Dateien.

- **Rubriken im Band mit Tamil-Dots-Bewegung (Theme 3.14.0).** Luis am 21.11.: bei den Rubriken im Kopf „mehr
  Animation“; beim Darübergehen „gehen da Tamil Dots rein“ und die Fläche wird „von Rot auf Weiß“. Umgesetzt in
  `assets/css/theme.css` (Abschnitt Band): Punkte wachsen im Raster bis zur weißen Fläche, Schrift auf Titan; auch
  im Tastaturfokus, ohne Bewegung bei „Bewegung reduzieren“. · Luis
- **Wow-Aufmacher abgeschaltet (Theme 3.13.1).** Luis am 21.11.: Die Tamil Dots liegen im Aufmacher „über die ganze
  Seite“ und sehen „ganz rot“ aus; sie sollen „klein, minimiert rechts unten in der Ecke nur, wie bei den anderen
  Beiträgen“ sitzen, weil die Decke „den ganzen Aufmacher kaputt“ macht. Der Schalter im Customizer steht jetzt
  standardmäßig auf aus; der Aufmacher ist die normale Bildkarte mit Punktbogen unten rechts. Der Code bleibt
  liegen, bis der neue Aufmacher mit Luis entschieden ist. · Luis

- **KI-Symbolbilder als Ersatzbilder im Rubrik-Pool erlaubt (Theme 3.13.0).** Auftrag von Luis am 21.11.: „suche
  außerdem täglich beiträge und wenn keine bilder vorhanden oder sonst was gebe mir bitte ein generiertes bild das
  aussieht wie echt hyperrealistisch nicht nach ki“ und „gehe mit higgsfield und skills noch mal über die bestehende
  seite komplett rüber“. Das kehrt den Eintrag vom 11.11. („keine KI-Bilder“) für genau diesen Fall um: nur
  Symbolbilder ohne erkennbare Personen, Marken, Schrift oder nachgestellte Ereignisse, immer mit Schild „Symbolbild“
  und dem Nachweis genau „Symbolbild: KI-generiert · Tamil.de“ (Spezifikation 4.8; nachgezogen in
  `docs/spezifikation/bilder-und-lizenzen.md` 4.1). Alles andere aus dem 11.11. bleibt. · Luis, umgesetzt vom
  Theme-Bauer im Auftrag der Hauptsitzung
  - **Heikle Themen ohne KI-Bild (Spezifikation 4.2 bleibt):** Das Theme kennt die Einstufung nicht. Darum kommen die
    vier Nachrichten-Bilder `news-4` bis `news-7` nicht in den Pool (Dateien nur unter `design/inhalte/bilder-lauf/`),
    und für Beiträge der Rubrik Nachrichten wählt die Bildkette nie ein Poolbild mit `'ki' => true`, auch nicht über
    den allgemeinen Ausweich-Pool und auch nicht, wenn die Hauptrubrik eine andere ist (Test
    `tests/wp/test_bildpool_ki.py`).
  - **Vorbehalte:** `community-4` (Ganesha-Relief am Tempeleingang) bleibt draußen; `events-10` und `events-12` sind
    drin. Im Pool stehen 27 KI-Bilder (Entertainment 4, Events 4, Community 3, Küche 4, Kino 4, Sport 4, Kultur 4),
    je Rubrik abwechselnd mit den Commons-Fotos. Quelle, Prompt und Modell je Bild: `design/inhalte/bilder-lauf/pool/`;
    erzeugt wird die Liste mit `design/inhalte/bildpool/holen.py --text`. Rückweg: in `holen.py` die Einträge über
    `KI_AUS` ausschließen oder `KI_JSON` leeren und neu schreiben.

- **Theme 3.12.0 / Plugin tamil-site 1.2.0 (Kritik-Bogen 3.11.0, Stufe 2):** · Hauptsitzung im Auftrag von Luis,
  umgesetzt vom Theme-Bauer
  - **Einzelne letzte Karte in normaler Breite (N-04):** Bleibt in einem Raster eine Karte allein in der letzten Zeile,
    steht sie in normaler Spaltenbreite linksbündig, nie über die ganze Zeile (Rubrik, Suche, Events-Archiv, Production
    einheitlich). Warum: aufgezogen wurde ihr Bild weit über die Dateibreite vergrößert und weich (Production 1280:
    1200 statt 384 px). Rückweg: die
    entfernten Regeln QA-04 und K-19 in `theme.css` (siehe Kommentar dort).
  - **Bühnen einheitlich (N-03, N-08):** Küche und Rubrik-Bühnen nutzen dieselben Regeln (`.kueche__raster`), Titel der
    kleinen Karten ganz. Rückweg: Commit 52bb761.
  - **„Kommende Termine“ entfällt, wenn alles unter „Ab heute“ steht (N-05):** die Filter wandern dann nach „Ab heute“.
  - **N-06 nur als Vorschlag an Luis, nicht umgesetzt:** Die Kritik fand auf kurzen Artikeln (eine Minute Lesezeit) vier
    Werbeflächen und schlug vor, die Anzeige im Text erst ab fünf Absätzen und bei kurzen Artikeln höchstens zwei
    Flächen zu zeigen. Das ändert verkaufbare Plätze der von Luis bestätigten Festlegung F3
    (`docs/vertrag/festlegung-werbung.md`: „Im Artikel: nach dem zweiten Absatz“, „Fuß: über dem Fuß jeder Seite“);
    die freie Hand der Nacht deckt Gestaltung, keine Änderung einer Festlegung. Gebaut und wieder zurückgenommen
    (Reverts f67445d, 76afb9a). Stand jetzt wörtlich nach F3: „Im Artikel“ nach dem zweiten Absatz ohne Mindestlänge
    (die Mindestlänge „vier Absätze“ der ersten Theme-Fassung entfällt), Fuß auf jeder Seite; Test
    `tests/wp/test_artikel_werbung.py` prüft das. · Hauptsitzung
  - **Hausanzeigen-Regeln aus 3.9.0 gegen F3 geprüft:** „keine zwei Eigenanzeigen direkt hintereinander“ und „keine
    Eigenanzeige für die eigene Seite“ betreffen nur Eigenanzeigen (bleiben). „Keine Anzeigen auf Impressum und
    Datenschutz“ unterdrückte auch gebuchte Plätze und gilt jetzt nur noch für Eigenanzeigen; gebuchte Plätze stehen
    dort wie auf jeder Seite (F3).
  - **Teilen als Knopfzeile, Infokasten als Terminkasten (N-10, N-11).**
  - **Leichterer Verlauf (N-12):** 66 % Schwarz am Beginn der Schrift (7,2 : 1 auf Weiß, schlechtester Titel 7,6 : 1).
  - **Kuppel ohne Bodenschatten (N-13),** Alt-Text beim Laden unsichtbar (N-16), „Im Kino“ nicht zwischen zwei
    Kinokarten (N-17), Skizze je Werbeplatz auf „Werben“ (N-07).
  - **Ein Termin als Band (K-13):** Bild in Dateigröße, Text mittig daneben (Entscheidung statt schmaler Karte, weil
    die schmale Karte zwei Drittel der Zeile leer ließe).
  - **Nicht umgesetzt:** N-09 (Anschnitt der nächsten Karte am Handy) widerspricht dem Scrollweg des Aufmachers und
    gehört mit N-15 (tote Strecke) und K-07 (Splitter) in eine Überarbeitung von `wow.js` mit neuer Bildratenmessung;
    N-14 (eine linke Kante für Textseiten) braucht eine Entscheidung über die Spaltenbreiten (Artikel 560 px, Seiten
    720 px, Kontakt volle Breite).
- **Theme 3.11.1 (P0 aus dem Live-Stand 3.11.0):** „Weitere Meldungen“ haftet nur noch innerhalb der Aufmacher-Zeile
  (N-01, vorher in 8 von 8 gemessenen Fenstern über der nächsten Zeile, danach 0; Messung `wordpress/dev/ueberdeckung.mjs`);
  Titel im Aufmacher und H1 werden nie gekürzt oder getrennt, lange Titel bekommen kleinere Stufen (N-02). · Hauptsitzung
  im Auftrag von Luis, umgesetzt vom Theme-Bauer

- **Startseite im Wechsel: Reihe und Bühne (Theme 3.11.0, K-06):** Die Rubrikblöcke unter dem Aufmacher wechseln
  zwischen der Reihe aus vier Karten und der Bühne (die erste Karte groß, die übrigen klein gestapelt daneben, gebaut
  wie die Küche). Warum: Die unabhängige Kritik fand fünf gleich gebaute Reihen nacheinander (das „gleichförmige
  Kartenraster“ der Verbotsliste); Luis will „was komplett Spezielles“. Kartenart, Titel im Bild und Punktbogen bleiben,
  die Seite bekommt weitere Höhepunkte. Rückweg: in `front-page.php` beim Rubrik-Block `buehne` auf `false` setzen.

  · Hauptsitzung im Auftrag von Luis, umgesetzt vom Theme-Bauer
- **Wow-Aufmacher überarbeitet (Theme 3.11.0, K-01 bis K-05):** Kuppel größer und am Anfang halb geöffnet (Foto sofort
  erkennbar), Titel 26/38 px und höchstens 84 Zeichen sichtbar, Weg halbiert, Punkte und Titelfeld zugleich, am Desktop
  steht „Weitere Meldungen“ mit, am Tablet hängt der Weg an der Rahmenhöhe. Warum: Kritik-Note 6/10, Anfang fast nur
  Titan, fünf Titelzeilen, Leere neben und unter dem Aufmacher. Rückweg: Werte in `assets/js/wow.js` (T0, Größe) und
  `assets/css/theme.css` (Abschnitt Wow-Aufmacher).

  · Hauptsitzung im Auftrag von Luis, umgesetzt vom Theme-Bauer

- **Wow-Aufmacher „Punkt für Punkt zum Bild“ (Theme 3.10.0):** Der Aufmacher der Startseite bekommt, wenn er ein
  eigenes Foto ab 960 px Breite hat, eine Decke in Titan mit den 238 Punkten des Masters als Fenster aufs Foto; beim
  Scrollen wachsen die Punkte, bis das volle Foto steht (Vorlage `design/richtungen/klar2/wow/punkt-zum-bild/`,
  Variante A). Warum: Luis wollte ausdrücklich einen Wow-Effekt mit den Tamil Dots; das Signet tut hier etwas, statt
  nur Dekor zu sein, und es kann nur tamil.de zeigen. Begrenzt auf eine Stelle, nur mit echtem Foto, der erste
  Bildschirm bewegt sich nicht von selbst, Titel von Anfang an sichtbar. Gemessen: Lighthouse mobil Start (5 Läufe,
  Median) 84 → 83, LCP 4,22 → 4,29 s, CLS 0. **Abschalten:** Customizer → Tamil.de → Startseite → „Wow-Aufmacher“
  oder Filter `add_filter( 'tamil_wow_aufmacher', '__return_false' );`. Ohne Skript und mit „Bewegung reduzieren“
  steht sofort das fertige Foto.

  · Hauptsitzung im Auftrag von Luis (freie Hand bis 8 Uhr), umgesetzt vom Theme-Bauer
- **Logo-Fläche im Band mit 3 px Impact unten** wie unter der aktiven Rubrik. Umkehren: `box-shadow` an
  `.band__logo` entfernen. · Theme-Bauer im Auftrag von Luis

Luis, 00:45 Uhr: Die Nacht wird ohne Rückfragen gearbeitet („entscheide selber … komplett automatisch“). Die folgenden
Gestaltungsentscheidungen zu seinem Auftrag „tamil logo beim runterscrollen in der leitse theme ausarbeiten spezial
mehr rein bilder nicht alle eckig also die karten auf einer höhe alles“ hat der Theme-Bauer getroffen; jede lässt sich
einzeln umkehren.

- **Logo im stehenden Band (Theme 3.9.0):** Sobald der Kopf mit dem großen Logo aus dem Bild ist, zeigt das Rubrikband
  links das ganze Logo klein (30 px hoch, ab 1024 px 34 px) auf einer weißen Fläche bündig am linken Rand in voller
  Bandhöhe. Warum: Das Logo ist dunkelrot und auf Titan unsichtbar; eine weiße Fassung gibt es nicht, Umfärben oder
  Zuschneiden wäre ein Eingriff ins Logo. Die weiße Fläche wiederholt Rot auf Weiß wie im Kopf. Die Rubriken rücken
  per transform zur Seite (kein Springen), Einblenden 0,2 s nur ohne reduzierte Bewegung. Umkehren: `.band__logo`
  in `template-parts/header/kopf.php` entfernen.

  · Theme-Bauer im Auftrag von Luis
- **Abgerundete Ecken (Theme 3.9.0):** Ein Radius für Karten und Bilder, `--radius` 10 px, für kleine Kacheln und die
  Bilder der Kinotabelle `--radius-klein` 6 px. Warum: deutlich weicher, aber noch ruhig und redaktionell; größere
  Radien wirken bei Titel im Bild wie App-Kacheln. Punktbogen und Schild „Symbolbild“ werden von der Rundung
  angeschnitten, nichts steht über. Gerade bleiben Bänder, Kopf, Fuß und Bilder, die am Handy von Rand zu Rand laufen
  (Aufmacher, Artikelbild unter 600 px), weil eine Rundung am Bildschirmrand wie ein Fehler aussieht. Umkehren:
  `--radius` und `--radius-klein` in `assets/css/theme.css` auf 0.

  · Theme-Bauer im Auftrag von Luis
- **Karten auf einer Höhe (Theme 3.9.0):** Der Vorspann unter Karten hält immer drei Zeilen Platz, die Kinokarte in
  „Diese Woche“ ist neben den Terminen so hoch wie diese. Warum: Unterkanten einer Reihe fluchten, ohne Text zu kürzen
  oder Karten zu beschneiden. Messung `wordpress/dev/kartenhoehe.mjs`. Umkehren: die Regel mit `min-height:
  calc(3 * 1.45em)` entfernen.

  · Theme-Bauer im Auftrag von Luis

- **Punktbogen bleibt weiß auf dunklen, rot auf hellen Bildecken:** Luis fragte zuerst „warum sind die tamil dots nicht
  in rot ??“ und wollte den Bogen überall in Titan/Impact. Nach Rückfrage bestätigte er die bestehende Regel aus
  3.7.x (Wahl über den Ton der Bildecke, `tamil_signatur_ecke_ton`). Wortlaut: „Die weißen Punkte in den Bildecken
  bleiben, weil diese Ecken meist dunkel sind; rot wäre dort kaum zu sehen, außer auf hellen Bildern. genau so
  umsetzen“. Keine rote Fassung mit weißer Eckfläche.

  · Luis

## 20.11.2026

- **Jede Meldung als Karte (Theme 3.7.0):** Was auf der Startseite gilt, gilt jetzt überall, wo Beiträge angerissen
  werden: jeder Beitrags-Anreißer ist eine Bildkarte mit Dachzeile „Rubrik | Datum“ und Titel im Foto, Punktbogen unten
  rechts, Schild „Symbolbild“ oben rechts – Rubrikseiten („Neu in der Rubrik“, „Weitere Beiträge“), Suche, Archive,
  404, Production, „Weiterlesen“, Termine („Ab heute“, „Kommende Termine“, „Das Jahr“) und Kino („Im Programm“, „Aus
  dem Kinojahr“). Es bleiben: Top-News im Kopf, Navigation, Fußlisten, Rubrikkacheln, Verzeichnis, Anzeigen,
  Formulare, reine Textseiten und die Kinotabelle (Spielorte; ihre Zeilen verlinken auf Kinos, nicht auf Beiträge).
  Wortlaut Luis: „auf jeder meldung tamil dots und schrift auf der karte tamil dots auchh auf der akrte“.

  · Luis (`docs/abnahme/2026-11-20-logo-startseite.md`, Nachtrag 3.7.0)
- **Neues Logo, genau so übernommen:** Das Logo aus `design/inhalte/logo-2026-11.webp` („tamil“ in Rot, „.de“ in
  Dunkelgrau, darunter „portal • lifestyle • entertainment“ und „& KOMMUNITYPLATTFORM DER COMMUNITY“) ersetzt das
  bisherige Logo in Kopf, Fuß, Teilenbild, Theme-Vorschau und Social-Vorlagen – in genau dieser Form und
  Schreibweise, ohne Neuzeichnen oder Vektor-Nachbau, nur vom weißen Grund freigestellt. Das hebt die Regel
  „Logo bleibt unverändert“ aus dem Branding-Handoff v1.1 für dieses Logo auf; alle anderen Logo-Regeln gelten weiter
  (Signet nie am, im oder hinter dem Logo). Favicon und App-Icon „t.“ bleiben, bis Luis anders entscheidet.

  · Luis (`docs/abnahme/2026-11-20-logo-startseite.md`)
- **Startseite „Text auf Bild“:** Alle Beiträge der Startseite stehen als Bildkarten mit Dachzeile „Rubrik | Datum“ und
  Titel im Foto (auf dem Verlauf nach Schwarz) – Nebenstücke, „Weitere Meldungen“, Küche, Rubrikblöcke und „Diese
  Woche“. Die Rubrikkacheln (Navigation) bleiben. Bewegung D und die Bilderpflicht bleiben.

  · Luis (`docs/abnahme/2026-11-20-logo-startseite.md`)
- **Punktbogen an jedem Beitrag:** Das Signet steht klein und dezent an jedem einzelnen Beitrag, als Bogen unten rechts
  im Bild (Anreißer, Listen, Kacheln, Kino, Termine, Suche, Artikelbild). Ausgenommen: Rubrikkacheln (Navigation),
  Leerzustände, Seiten, Verzeichnis, Anzeigen, Logo. Das ergänzt die Regel „nicht über Fotos, nicht in Anreißern“ aus
  dem Theme 3.5.0 um diese eine Ausnahme.

  · Luis (19./20.11., `docs/abnahme/2026-11-20-logo-startseite.md`)

## 19.11.2026

- **Freigaben vom 19.11.:**
  - Die Farben des Themes 3.4.0 kommen aufs Testsystem.
  - Die Form des Signets Tamil Dots 04A (`design/signature/master.svg`) ist freigegeben.
  - Die Richtung der Social-Karten (`design/social/`) stimmt und geht als Vorgabe ans Backend.
  - Als Nächstes kommt das Signet als Hintergrund-Element in die Website. Gezeigt wird es vor dem Einbau aufs
    Testsystem.

  · Luis (`docs/abnahme/2026-11-19-signature.md`)
- **Markenfarben und Signature-System:**
  - **Farben:** Hintergrund Weiß #FFFFFF, Hauptfarbe Titan Red #660000, Akzentfarbe Impact Red #B30000,
    Farbgewichtung „Red Dominance / Power“.
  - **Signet:** „Tamil Dots 04A“, Haupt-Element Tamil Dots A, unabhängig vom Logo.
    - Animation: Punkte bauen die Form auf.
    - Variante C nur als abgeleitetes Bewegungselement, Spatial nur an Sonderstellen.
    - Richtung: einheitliches Kartensystem für News, Social und Website.
  - **Was das ändert:** Die Farbwerte von klar2 (kühles Off-White, Logo-Rot) gelten nicht mehr. Ebenso die Regel „Rot nur
    als Akzent“.
  - **Was bleibt:** Bewegung D, die Bilderpflicht und die Gestaltung von klar2.

  · Luis (`docs/abnahme/2026-11-19-signature.md`)

## 17.11.2026

- **Kopfzeile mit Top-News in Rot:** Zwischen Datum und Suche steht wieder eine Zeile mit Direktlinks, jetzt als
  „Neu“ mit den Überschriften der neuesten Beiträge in Rot (ab 1024 px zwei, darunter einer, einzeilig mit
  Auslassung, am Handy ohne Datum), ohne den Aufmacher der Startseite und ohne den offenen Artikel. Kein Laufband,
  keine Bewegung. Die Zeile ist Navigation und deshalb von der Bilderpflicht ausgenommen. Ersetzt den Wegfall der
  Hinweise „Diese Woche“ vom selben Tag. · Luis
- **Aufteilung:** Luis' Sitzung macht nur noch Website, Design und Fulfillment. Dazu gehören das Theme, die
  Frontend-Teile von `tamil-site` und das Testsystem der Website. Nick macht das Backend: News-Radar, Cockpit, Agenten,
  Publisher, Social-Automatik und `tamil-radar`. Die Übergabe an Nick steht in `docs/uebergabe/backend-nick.md`. · Luis
- **Website-Ergebnisse direkt auf `main`, nur Website-Dateien.**
  - Was auf `main` kommt: `wordpress/themes/tamil`, `wordpress/plugins/tamil-site`, `wordpress/dev`,
    `wordpress/docker`, `wordpress/Dockerfile`, `design/`, `DESIGN.md` und `tests/wp`, als eigener Commit je
    Ergebnis. Ohne Radar und Backend.
  - Das Testsystem baut weiter aus `claude/radar-multiagent`. Dorthin wird jedes Ergebnis zuerst gemergt.
  - Weicht für diese Pfade bewusst von „nie direkt auf main“ ab (`CLAUDE.md`). · Luis
- **Bilderpflicht auf der Website:** Jeder sichtbare Anreißer, jede Listenzeile, Kachel, jedes Suchergebnis,
  „Weiterlesen“ und jeder Kino- und Termineintrag zeigt ein echtes Bild. Ausnahmen: Rubrikband, Fußlisten, Formulare,
  reine Textseiten (Impressum, Datenschutz). Das Theme nimmt das eigene Foto, sonst ein Bild aus dem Text, sonst ein
  gekennzeichnetes Symbolbild aus einem Commons-Pool je Rubrik (`docs/spezifikation/bilder-und-lizenzen.md` 2.7).
  Kehrt die frühere Regel um, Beiträge ohne Foto als reine Textzeile zu zeigen. · Luis
- **„Diese Woche“ nur mit Aktuellem:** Filme mit Spieltagen ab heute, Termine der nächsten 14 Tage (sonst die nächsten
  drei), nie Beiträge älter als 30 Tage ohne kommenden Termin; die Hinweise „Diese Woche“ in der Kopfzeile entfallen.
  · Luis
- **Rubrikband rot mit weißer Schrift** statt dunkel (Tinte). Aktive Rubrik mit 3 px Weiß darunter, Leselinie der
  Bewegung D hell, Fokusring weiß. Damit ist „Diese Woche“ die einzige dunkle Fläche; Rot ist als Fläche nur im Band
  erlaubt. Kehrt §10.1 von `design/brief.md` („Dunkle Flächen, genau zwei“, „Rot nie als Fläche“) für das Band um. ·
  Luis

## 16.11.2026

- **Bewegung D, Theme direkt in klar2, ohne Probeseite und Tor G3, direkt aufs Testsystem.**
  - Luis wählt aus der Vorschau die Variante D: Kopf faltet ins Band, rote Leselinie, Tiefe am Aufmacher, dunkle
    Fläche zieht auf, große Bilder decken auf, Listen steigen.
  - Statt Probeseite und Tor G3 wird das WordPress-Theme sofort umgebaut und über `claude/radar-multiagent` auf
    das Testsystem gebracht. Die Abnahme geschieht dort mit echten Beiträgen.
  - Das Cockpit folgt im zweiten Schritt.

  · Luis (`docs/abnahme/2026-11-16-G2-klar2.md`, Nachtrag)
- **Design: `klar2` statt „Tageskalender“, auf allen Seiten von Website und Cockpit.** Das kehrt zwei frühere
  Entscheidungen um:
  - das Urteil vom 13.11. („komplett generisch“, gilt für klar2);
  - die Wahl vom 14.11. (Mischung A + B, „Tageskalender“).

  Was daraus folgt:
  - Die Verbote aus „Runden 5–7“ in `abgelehnt.md` sind für die Bestandteile von klar2 aufgehoben. Das betrifft
    Dachzeilen, Bildkacheln mit Verlauf und Titel im Bild, den dunklen „Diese Woche“-Bereich, Rubrikkacheln und
    Metazeilen mit „·“.
  - Für die Gestaltung gelten wieder `design/brief.md` §10 (klar2) und diese Wahl. `design/brief-v3.md` und der
    Hallmark-Floor gelten nicht mehr, wo sie klar2 widersprechen.
  - Neu ist **Bewegung beim Scrollen**: ruhig, nicht hyperrealistisch, nur unter
    `prefers-reduced-motion: no-preference`. Luis wählt die Art aus einer Vorschau. Damit ist §10.1 („kein
    Einblenden beim Scrollen“) aufgehoben.
  - Tageskalender bleibt in der Git-Historie (`claude/mache-weiter-i23fs9`, Theme 2.0.0) und wird nicht weitergebaut.

  Weg: Vorschau Bewegung → `/design-ausbau klar2` für Website und Cockpit → Tor G3 → `/design-umsetzung`. · Luis
  (`docs/abnahme/2026-11-16-G2-klar2.md`)

## 14.11.2026

- **Theme „Tageskalender“: Wortdichte (Hallmark Gate 58) bewusst über der Grenze.** Die Dichte entsteht aus der
  Termintabelle Tag · Was · Wer · Wo, dem Teil aus Linie B, den Luis ausdrücklich wollte; sie liegt im Rahmen großer
  Nachrichtenseiten (Kritik r3). Keine Ausnahme im CSS-Stempel (Hallmark lehnt sie ab), sondern dieser Eintrag. ·
  Hauptsitzung · Wieder ansehen, wenn Luis die Seite mit echten Daten gesehen hat.
- **Eigenanzeigen auf ungebuchten Werbeplätzen bleiben (F3), bis Luis anders entscheidet.** Die Kritik r3 empfiehlt,
  ungebuchte Plätze leer zu lassen; das widerspricht der bestätigten Festlegung F3 („nach dem Ende steht wieder die
  Eigenanzeige“). Frage an Luis im Morgenbericht. · Hauptsitzung

- **Satzprüfung im Agent-Import strenger, aber ohne Überstrenge:** Zahlen nur als ganze Zahl, Zahlwörter und
  Verneinungen sind Fakten, höchstens drei überlappende Claims je Satz (nicht überlappende zählen nicht, statt den Satz
  abzulehnen), ein Name am Satzanfang braucht einen Beleg; Datum und Uhrzeit im Beleg tragen ihre Zahlen nur in ihrer
  Form („19.00 Uhr“ trägt 19, „12.50 Franken“ nicht 12). Szenario 95 hält fest, dass ein fremder Zusatzclaim einen
  belegten Satz nicht kippt. · Hauptsitzung nach Prüfung und zwei Gegenprüfungen
- **Kostendeckel je Story mit Prüfanteil:** Recherche, Schreiben, Faktencheck, Lektorat und SEO laufen bis Deckel minus
  Prüfanteil (Standard 1 $ − 0,30 $ = 0,70 $); Prüfung und Endprüfung bis zum vollen Deckel; ein KI-Bild zählt mit
  (darüber: Bildkarte). Variable `RADAR_KOSTEN_STORY_PRUEFUNG_USD`. · Hauptsitzung · Sonst konnte die Pflichtprüfung am
  Deckel scheitern.

- **Design: Mischung aus A (Tagesblatt) und B (Kalenderblatt), noch nicht fertig.** A gibt das Gerüst (Datum als
  Hauptfigur, Aufmacher mit großem Foto), B die Ordnung (Feste als Tabelle Tag · Was · Wer · Wo, Kino als Tabelle).
  Probe `hm-tageskalender`, danach Theme auf eigenem Branch; aufs Testsystem erst nach dem Ja von Luis. · Luis
  (`docs/abnahme/2026-11-14-design-luis.md`)
- **Stand vom 12.11. in `claude/radar-multiagent` zusammengeführt** (`d0e088c`, ohne Konflikte; 1491 Tests, 86 von 86,
  WordPress 177 von 177). · Luis
- **Nachtschicht 14./15.11. mit drei Ästen** statt zehn Aufgaben: Probe und Theme „Tageskalender“, Verzeichnis
  Radar-Seite (B1.4) mit Härtungen, Abnahmeprotokoll B5 (`docs/nachtschicht/2026-11-14.md`). Ohne Agent-Token keine
  Storys in dieser Nacht. · Hauptsitzung

## 13.11.2026

- **Bezahlte Werbebuchungen überdauern die Deinstallation** (steuerliche Aufbewahrung): Buchungen und Protokoll
  bleiben, nie bezahlte Buchungen werden entfernt; ganz gelöscht wird nur mit der Option
  `tamil_site_werbung_deinstallation_loeschen`. Datenversion 4 mit den Schritten F1 = 2, F3 = 3, F2 = 4. ·
  Hauptsitzung bei der Zusammenführung der Bausteine
- **Einsendungen ohne Abschluss werden nach 90 Tagen gelöscht** (F1 nannte nur Fristen für Abgeschlossenes); Abholen
  und Status bleiben auch bei ausgeschaltetem Schalter erreichbar, damit nichts liegen bleibt. Die Frist gilt auch bei
  angehaltenem Eingang (Stopp `eingang`): Was länger als 90 Tage nicht abgeholt wurde, wird ungesehen gelöscht. ·
  Hauptsitzung nach Code-Prüfung
- **Recherche bleibt nie offen:** Nachrecherche durch den Radar, zweite KI prüft, Ende immer als Entwurf oder
  verworfen mit Grund; keine Links von Hand. Termin-Seiten liefern ihre strukturierten Angaben (Datum, Uhrzeit,
  Adresse) mit. · Luis („Es muss alles mit der Recherche klappen … auch keine Links einfügen“)
- **Ja zu allem (21:50):** F0–F4 mit allen Vorschlägen, Regelwerk Social Fassung 1; Gedenk-Sperre für alle
  Terminquellen (dann Tempel Backnang an, mit Festauswahl `params.nur_titel`); Veranstalter STCC gesperrt
  (`[blocklist] veranstalter`); dein-dein.de an. Design: keine Auswahl, mehrere fertige Linien (A Tagesblatt, B
  Kalenderblatt, C Aushang, D Terrazzo), Luis wählt. Nicht automatisch: Freigabe der Rückblick-Entwürfe, Echtbetrieb
  neuer Funktionen, Tore B1–B3. · Luis (`docs/abnahme/2026-11-13-ja-zu-allem.md`)
- **Design aller bisherigen Runden abgelehnt, Neugestaltung mit Hallmark:** `mix-ordnung`, `mix-feed` und alles davor
  gelten als „komplett generisch“. Neuer Brief `design/brief-v3.md`; gestaltet wird mit dem Hallmark-Skill (Floor,
  Reflex-Gates, `sloplint --render`, Prüfung aus frischem Kontext). Der Hallmark-Floor geht den alten Regeln aus
  `tamil-marke`/`tamil-richtung` vor (keine Dachzeilen, keine Versal-Labels, keine „·“-Metazeilen). Website **und**
  Cockpit werden neu gestaltet. · Luis · „generischer AI-Slop“, der Auftrag hat Gewicht.
- **Neugestaltung auf Anordnung von Luis, ohne Umweg über `/design-runde`:** Die Hauptsitzung baut die erste Probe
  selbst (die Sitzung stand im Planmodus, Hintergrund-Agenten durften nicht schreiben); die Prüfung kommt trotzdem
  aus frischem Kontext (`design/kritik/hm-eigen-r1.md`). Abnahme durch den Auftraggeber bleibt Tor G4. · Luis
  („alles selber entscheiden“), Hauptsitzung
- **Erste Probe „Tagesblatt“ (`design/richtungen/hm-eigen/`):** Das Datum ist die Hauptfigur wie im tamilischen
  Küchenkalender; Rot (Logo-Rot) nur für Sonntage, Festtage, Logo, einen Primärknopf und den Fokus; Bananenblatt-Grün
  nur für den Kino-Bereich; Rethink Sans und Golos Text (OFL, selbst gehostet). · Hauptsitzung
- **Vertrag ohne weitere Festlegungsrunde bauen:** „Alle Sachen, die im Vertrag drinstehen“ gilt als Ja zu F4
  (Instagram, Facebook, WhatsApp-Entwurf; Trockenmodus bis Konten von KBS und Freigabe des Regelwerks) und als Ja
  zum Bau von F0–F3 auf dem Testsystem mit den Vorschlägen der Festlegungen; im Echtbetrieb bleiben neue Funktionen
  per Schalter aus, bis Auftragsverarbeitung und Rechtstexte vorliegen. · Luis
- **Lizenzpflicht für jedes Bild:** vollständiger Lizenz-Datensatz oder keine Freigabe; fehlt er, trägt die Redaktion
  ihn im Cockpit ein. Reihenfolge der Quellen und Felder in `docs/spezifikation/bilder-und-lizenzen.md`. · Luis
- **Software-Spezifikation** `docs/spezifikation/` ist ab jetzt die Grundlage für alle Bausteine (Felder,
  Statusmaschinen, Agenten, Automationen, Integrationen). · Luis („die ganze Software definieren“)

## 12.11.2026

- **Termin-Abgleich ohne Ort braucht einen Vereinshinweis:** Fehlt auf einer Seite die Stadt und teilen beide Titel nur
  ein Kernwort („Deepavali“), werden sie nur zusammengelegt, wenn derselbe Verein dahintersteht (Kürzel „MTS“ ↔ Quelle
  „München Tamil Sangam · Termine“, oder „Hamburg Tamil Sangam“ im Titel ↔ „HTS“; Portale wie „Swiss Tamil Info“
  sind keine Vereine). Ortsnamen auf -ring, -weg, -damm
  sind keine Straßen mehr; in Titeln ganz in Großbuchstaben zählen nur Wörter ohne Selbstlaut als Kürzel. · Hauptsitzung
  (Folgearbeit P3 aus PR #4) · Deepavali ist am selben Tag in vielen Städten; lieber eine Dublette als zwei Feste in
  einer Story. Bekannte Grenze: ein Fest mit zwei gemeinsamen Kernwörtern („Thai Pongal“) ohne Ort wird weiter
  zusammengelegt.
- **Film-Reihentitel bleibt getrennt (xfail bleibt):** „OM“ und „OM: Chapter 1“ werden nicht automatisch ein Film. ·
  Hauptsitzung · Bestätigt die Prüfung vom 11.11.; „Kantara“ und „Kantara: Chapter 1“ sind verschiedene Filme.
- **Nach außen schreibt immer die Redaktion:** Schema (`NewsArticle.author`), Feed (`dc:creator`) und oEmbed nennen den
  Namen der Autorenzeile („Redaktion Tamil.de“), nie einen Anmeldenamen. Autorenarchive leiten auf die Startseite,
  `/wp/v2/users` nur für Angemeldete. Abschalten über den Filter `tamil_site_autorenarchive`, sobald es Profile gibt
  (Lückenliste Nr. 1). · Hauptsitzung nach SEO-Prüfung · Bisher standen dort „luis“, „News-Radar“ und `ki-agent`.
- **Schlagwörter unter drei Beiträgen: noindex,follow und nicht in der Sitemap;** Benutzer nicht in der Sitemap,
  Rubriken vollständig. Herausgeber als `NewsMediaOrganization` mit Logo; Canonical für Start, Rubrik, Schlagwort. ·
  Hauptsitzung · F0 Punkt 2. Die Sitemap selbst bleibt die von WordPress.
- **Google-News-Sitemap: Vorschlag, nicht gebaut.** F0 sagt „Die Sitemap kommt weiter aus WordPress“. Eine eigene
  News-Sitemap (Beiträge der letzten 48 Stunden, wie bei Merzenich Aktuell) braucht das Ja von Luis. · Hauptsitzung

- **Gedenk-Sperre um Namen von LTTE-Gedenkanlässen erweitert, Terminquelle Vizha an:** `[blocklist] termine` nennt
  zusätzlich Thamilselvan, Brigadier (பிரிகேடியர்), Thileepan, Annai Poopathi/Poopathy, Prabhakaran (jeweils auch in
  Tamil-Schrift); Kittu/Kiddu/கிட்டு stehen in `termine_wort` und treffen nur als ganzes Wort (nicht „Kittur“, nicht
  das Verb „கிட்டும்“). Gesperrt wird nur die automatische Story; eine Redaktion kann solche Termine weiter von Hand
  bearbeiten. · Hauptsitzung · Die Vizha-Probe zeigte drei Gedenkturniere ohne Sperrbegriff (Thamilselvan Memorial
  Cup Dormagen, Colonel Kiddu Cup Rafz, Kiddu Cup Junior Seon); nach der Erweiterung blieben 28 Termine ohne
  Gedenkbezug, daher läuft „Vizha · Termine DACH“.
- **Ausland-Regel: Genf und Romandie zählen als DACH-Hinweis, Ajith nur als „Ajith Kumar“:** Genf/Geneva/Genève/ஜெனீவா
  (UN-Menschenrechtsrat, Kundgebungen) und Orte der Romandie (Lausanne, Fribourg, Neuchâtel, Sion als ganzes Wort …)
  halten eine Meldung drin; in der Kollywood-Ausnahme zählen Starnamen nur als ganze Wörter. Bekannte Restfälle, die
  durchkommen und im Cockpit abgelehnt werden: „ajith“ über die Kino-Hinweise der Kategorien, „Geneva Conventions“,
  „Credit Suisse“, Sion in Mumbai, TVK-Politik über „Vijay“; die Schreibweise ஜெனிவா fehlt noch. · Hauptsitzung nach
  drei Prüfrunden · Gegenüber dem Stand vor der Regel ist keiner davon ein Rückschritt.
- **Terminquelle Tempel Backnang vorerst aus:** Die Gedenktermin-Sperre (`[blocklist] termine`) wirkt heute nur bei
  `tribe_events`-Quellen; ob sie für alle Terminquellen gilt, entscheidet Luis (ändert Abnahme-Szenarien 15, 22–26).
  München Tamil Sangam (`tribe_events`) läuft. · Hauptsitzung nach unabhängiger Prüfung
- **Deutschsprachiger Text gilt für die Ausland-Regel als DACH-Presse:** Deutschsprachige Auslandsnachrichten (z. B.
  tagesschau zu Tamil Nadu) bleiben deshalb vorerst drin, wie vor der Regel. · Hauptsitzung · Ohne Anthropic-Schlüssel
  gibt es keine Grauzonen-Entscheidung; die Redaktion lehnt im Cockpit ab. Wieder ansehen mit Tor B1.
- **Der Verlagsname am Ende von Titel/Anriss ist kein Inhalt:** Er zählt für die Ausland-Regel weder als Bezug noch als
  DACH-Hinweis; in `score_item` und `hat_bezug` zählt er vorerst weiter. · Hauptsitzung
- **Kollywood und Stars gelten für die Ausland-Regel als Kino/Entertainment:** Nachrichten ohne DACH-Bezug aus der
  Kollywood-Quelle (`kollywood = true`) oder mit einem Begriff aus `[bezug] kollywood` (Kollywood, Rajinikanth, Vijay,
  Ilaiyaraaja …) fallen nicht als „ausland“ heraus, auch wenn die Stichwörter der Kategorien „news“ ergeben. ·
  Hauptsitzung nach unabhängiger Prüfung · „Rajinikanth meets Tamil Nadu Chief Minister“ und „Ilaiyaraaja honoured by
  India“ fielen sonst heraus.
- **Design: Mischung aus `klar2` und den Gen-Z-/Feed-Entwürfen, überall Bilder.** Das Live-Design (Runde 2) ist für
  Luis „hässlich und klassisch“; frühere Entwürfe fand er besser. Zwei Probeseiten (`mix-ordnung`, `mix-feed`), dann
  entscheidet Luis (G3). Jeder Anreißer mit Bild (nur mit Nachweis). Die Haltung „im Zweifel leiser“ aus Runde 2 gilt
  für diese Runde nicht mehr; die Verbotsliste (`abgelehnt.md`) gilt weiter. · Luis · `docs/abnahme/2026-11-12-design-luis.md`
- **Schreib-Automatik später:** Kein Anthropic-Schlüssel und keine tägliche Routine vorerst; der Radar scannt weiter, das
  Schreiben bleibt manuell über den Agent-Modus. · Luis

## 11.11.2026

- **Bild mit Nachweis (`POST /api/agent/bild`):** Ein Agent darf für einen wartenden Entwurf ein Bild vorschlagen, der
  Radar prüft Herkunft und Rechte selbst und setzt Nachweis und Lizenz aus Commons bzw. dem Register, nie aus dem
  Vorschlag. Erlaubt: Wikimedia Commons nur mit Lizenz-Adresse bei creativecommons.org (CC BY, CC BY-SA; nichts mit NC
  oder ND) und eigenes Material von Hosts aus dem Register `[[bildquellen]]` (Tempel, Vereine, Veranstalter, Kinos;
  Plakate gehören dem Verleih), nur wenn die Seite ein Beleg der Story ist. Abgelehnt: Agenturbilder, Logos, Banner,
  Bilder auf fremden CDNs, soziale Netzwerke, KI-Bilder. · Hauptsitzung nach vier unabhängigen Code-Prüfungen · Luis
  will „überall Bilder“, aber keine fremden Fotos ohne Recht.
- **Freigabe gilt nur für den gesehenen Stand:** Jeder Entwurf trägt einen Zähler `stand` (Migration 6, Trigger bei
  jeder inhaltlichen Änderung). Freigabe, Sammelfreigabe und Veröffentlichen nehmen den Stand mit, den die Redaktion
  gesehen hat; hat sich der Entwurf inzwischen geändert (z. B. ein Bild kam dazu), wird die Freigabe abgelehnt
  („veraltet“). Belege und Claims zählen den Stand bewusst nicht, weil sie den Text nicht ändern. · Hauptsitzung
- **Rückblick 2026:** Die Website bekommt die wichtigsten Ereignisse des Jahres 2026 aus der tamilischen Community in
  Deutschland, Österreich und der Schweiz als neu geschriebene Beiträge; der Altbestand bleibt unverändert stehen.
  Neueste zuerst. · Luis („komplett auffrischen, nur mit Daten aus 2026, die aktuellen nach oben, nichts löschen“)
- **Nachtrag statt Rückdatierung ohne Hinweis:** Jeder Rückblick-Beitrag trägt das Datum des Ereignisses und am Ende
  den Vermerk, dass er im November 2026 für den Rückblick geschrieben wurde. Im Cockpit steht „Nachtrag · Datum“. ·
  Hauptsitzung · Ein Beitrag darf nicht so aussehen, als sei er damals erschienen.
- **Vorschläge für den Rückblick kommen über `POST /api/agent/vorschlag`**: Thema, Datum und ein bis sechs Quellen.
  Der Radar ruft die Quellen selbst ab; Titel, Herausgeber und Text zählen nur aus der abgerufenen Seite. Für
  Nachträge läuft nie ein bezahlter Modell-Job; eigene Tagesgrenze `RADAR_NACHTRAG_TAG`. · Hauptsitzung nach
  unabhängiger Code-Prüfung
- **Länge nach Stofflage:** wenig Stoff (unter 4 bestätigte Aussagen) Kurzmeldung 80–150 Wörter; mittel (4–7, mit
  Volltext) 250–400; viel (ab 8 aus zwei Verlagen oder aus einer Primärquelle mit Volltext) 450–750, Kino und Termine
  350–550; Dossier 600–1000. Zwischentitel ab 350 Wörtern. Ohne Volltext nie mehr als knapp. · Luis („nicht nur eine
  Minute, sondern mehrere Minuten“) · Länge entsteht nur aus belegtem Stoff, nicht aus Füllsätzen.
- **Stil wie die alte Seite:** 19 Beispiele aus dem Altbestand dienen als Tonvorlage (je Story zwei passende). Viele
  lange Altbeiträge sind aus anderen Medien übernommen; sie sind nur Vorbild für den Ton, neue Beiträge entstehen aus
  den Quellen. · Luis („genau in dem gleichen redaktionellen Stil“)
- **Freigabe bleibt bei Luis:** Rückblick-Beiträge erscheinen erst nach Freigabe im Cockpit; neu ist „Ausgewählte
  freigeben“ (bis 100 auf einmal). · Hauptsitzung · Vertrag §8 Abs. 1
- **Bilder:** Plakate und Szenenbilder vom Verleih, Material von Veranstaltern, Tempeln, Vereinen und von der
  betroffenen Person selbst, Wikimedia Commons mit Lizenz, später eigene Instagram-Bilder; jeweils mit Nachweis. Sonst
  die Bildkarte „Grafik: Tamil.de“. Keine Agenturfotos aus anderen Medien (dpa, Keystone, Getty …), keine KI-Bilder.
  · Luis („mit allen Bildern, alles Mögliche“), Grenze bei Agenturfotos: Hauptsitzung · Fremde Agenturfotos sind
  ohne Lizenz ein Abmahnrisiko für KBS.
- **Instagram als Quelle nur über einen Export oder den offiziellen Zugang von Meta**, nicht durch Auslesen der
  Seite. Der Rückblick startet ohne Instagram. · Luis („ausgenommen von Instagram kannst du es trotzdem machen“) ·
  Vertrag §3 Abs. 3
- **Laufende Automatik für neue Meldungen:** Der Radar bekommt weitere Quellen aus einer Quellen-Inventur. Schreiben
  ohne Zutun braucht den Anthropic-Schlüssel (Tor B1) oder bis dahin eine tägliche Runde im Agent-Modus. · Luis („eine
  Automation, dass immer alles neu rausgesucht wird“)
- **Angaben für Suchmaschinen und Cache-Kopfzeilen haben keinen eigenen Schalter** und sind live; sie enthalten keine
  Geschäftsregel. Auf das Ja zu F0 warten nur die Rollen-Zuordnung, das Einschalten des Cookie-Hinweises und die
  Löschfristen. · Hauptsitzung nach Code-Prüfung
- **Das Testsystem ist für Suchmaschinen gesperrt**, solange `WP_ENVIRONMENT_TYPE` nicht `production` ist (noindex,
  `robots.txt`, keine Sitemap). · Hauptsitzung · Sonst stünden 535 Beiträge doppelt im Netz.
- **Der Vertrag ist der Maßstab.** Für tamil.de gilt Anlage 1, Teil A und B des Gesamtvertrags (Vertragsstand
  11.11.2026). Das Leistungsverzeichnis steht in `docs/vertrag/leistungen.md`; Preise, Zahlungsplan und die
  Vertragsdatei liegen nicht im Repo. Merzlicht und AJ Gamestation sind eigene Projekte. · Luis („genau so müssen wir
  das angehen, alles für tamil.de übernehmen und fertig machen, genauer definieren zusammen“)
- **Reihenfolge der Bausteine:** Grundlage, dann Formulare und Verzeichnis, dann Werbebuchung, dann Instagram und
  Facebook. · Luis · Formulare und Verzeichnis brauchen am Anfang nichts von KBS, und die späteren Bausteine bauen
  darauf auf.
- **Zahlungsanbieter: Stripe**, zuerst im Testmodus; KBS legt später ein eigenes Konto an. · Luis
- **Erst festlegen, dann bauen:** Je Baustein eine Festlegung (`docs/vertrag/festlegung-<baustein>.md`, für Luis als
  Reiter im Projekt-Dokument); Luis bestätigt oder ändert, dann wird gebaut. Neue Tore F0 bis F4. · Luis · Der
  Vertrag verlangt für alles Automatische freigegebene, dokumentierte Regeln (§8 Abs. 1).
- **Website und Cockpit bleiben getrennt abnehmbar:** WordPress hält Öffentliches, Kunden und Geld (Formulare,
  Verzeichnis, Werbebuchung, Zahlung); das Cockpit hält Agenten, Prüfung, Freigabe, Zeitplan, Stopp und Protokoll.
  Der Radar holt bei WordPress ab, nie umgekehrt. · Hauptsitzung nach gegengeprüftem Bauplan
- **Keine automatische E-Mail, auch keine Bestätigungen** (§8 Abs. 2). Rückmeldung steht auf der Website; die
  Buchungsübersicht kommt über einen geheimen Link. Ein Test sichert ab, dass im Code kein Mailversand vorkommt. ·
  Hauptsitzung
- **WhatsApp bleibt Handarbeit:** Entwurf zum Kopieren, weil Meta für Kanäle keine Schnittstelle zum Veröffentlichen
  nennt (geprüft in der Doku von Meta am 11.11.). · Hauptsitzung · Vertrag B3, §3 Abs. 3
- **Neue Funktionen sind im Echtbetrieb aus**, bis Auftragsverarbeitung und Rechtstexte vorliegen; auf dem Testsystem
  (Vorschau-Adresse) laufen sie. · Hauptsitzung · §8 Abs. 3
- **„Alle Szenarien“ statt „51/51“:** Die Abnahme des Radars wächst mit den Bausteinen; die Regel nennt keine feste
  Zahl mehr. · Hauptsitzung
- **Website steht mit dem vollen Altbestand** (532 Beiträge, 7 Seiten, 1445 Medien, 25 Weiterleitungen; Stichprobe,
  alle Weiterleitungen und der zweite Lauf ohne Befund). Der Radar ist verbunden und veröffentlicht Freigegebenes
  direkt. · Ablauf `/website-live` · Prüfliste in `docs/abnahme/2026-11-11-uebernahme.md`
- **Coolify-Zugang über Tokens aus dem Chat.** Luis hat zwei Tokens als Bildschirmfoto gegeben und angewiesen, sie zu
  verwenden („behalte den und mache“); der DNS-Eintrag für das sichere Formular wurde nicht gesetzt. Die Werte liegen
  nur in Sitzungsdateien, wurden nie ausgegeben und nur für die beiden Tamil-Apps benutzt. Beide Tokens sind zu
  widerrufen (Tor B2). Das löst den Eintrag vom 10.11. („Zugang bleibt beim DNS-Namen“) für die Einrichtung ab; als
  Zielzustand bleibt er richtig. · Luis

## 10.11.2026

- **Website geht jetzt auf Coolify, mit echten Inhalten und dem bisherigen Theme** (App „tamil-web“ unter der
  Vorschau-Adresse; voller Altbestand, Radar verbunden). Das neue Design `klar2` folgt als Theme nach dem Urteil des
  Auftraggebers und der Probeseite. · Luis („alles auf Coolify pushen, deployen“; auf Rückfrage: Website mit echten
  Inhalten)
- **Die drei schon freigegebenen Entwürfe** (Diwali in Basel, „Scene“, „Ramayana“) **erscheinen beim Verbinden alle
  drei.** · Luis · Diwali in Basel ist mit 73 Wörtern kurz und hat keine Quellenzeile; das war ihm bekannt.
- **Coolify-Zugang bleibt beim DNS-Namen:** Das sichere Formular nimmt nur echte Hostnamen an, die Adresse
  `coolify.167.233.76.202.sslip.io` lehnt es ab. Luis legt den A-Eintrag `coolify.hk-growthoperator.de` auf den
  Coolify-Server, trägt die Adresse in Coolify ein und erzeugt ein Token ohne Root-Rechte (Tor B2). · Luis · Die
  Alternativen (Token als Umgebungsvariable, App von Hand anlegen) hat er nicht gewählt.
- **Texte der alten Seite bleiben unverändert**, auch Kontaktangaben darin (`info@tamil.de` ist die echte Adresse der
  alten Seite). Leer bleiben nur die Kontaktfelder der neuen Website, bis der Auftraggeber die echten Werte nennt;
  die Beispielwerte aus `prototyp/content/site.json` werden nie eingetragen. · Hauptsitzung nach Code-Review · Das
  Import-Werkzeug hatte die Adresse zuerst aus 11 Beiträgen entfernt.
- **YouTube-Videos laden erst nach Klick** (Box „Video laden“, dann youtube-nocookie.com); das gilt für alle
  übernommenen Beiträge. · Hauptsitzung · Pflicht aus den Markenregeln (Drittanbieter erst nach Klick); der feste
  Player lief am Handy außerdem seitlich über.
- **`klar2` passt, das Aufmacherfoto bleibt groß (4:3).** `klar2` wird die Vorlage für den Auftraggeber; `klar`
  bleibt als Rückfall im Repo. · Luis · nach der internen Vorschau und dem Blick auf alle Bilder im Chat. Am Desktop
  stehen damit sechs statt rund zehn Schlagzeilen im ersten Bildschirm; das ist so gewollt.
- **`klar` bekommt mehr Wow: Fassung `klar2`.** Überall ein Bild (kein Anreißer ohne Bild), großes Aufmacherbild mit
  der Schlagzeile im Bild, Rubrikkacheln mit Bild, große Bildkacheln in „Küche“, ein dunkler Bereich „Diese Woche“,
  ein dreiteiliger Kopf mit dunklem Rubrikband, sanfte Bewegung. · Luis · nach dem Blick auf die Vorlage: „gut vom
  Design, aber noch ein wenig zu classic“; er hat alle acht angebotenen Verstärkungen gewählt.
- **Dafür gelockert, jeweils mit messbarer Grenze** (`design/brief.md`, Abschnitt 10): genau zwei dunkle Flächen in
  der kühlen Tinte (bisher: Dunkel verboten); heller Titel im Bild auf einem Verlauf (bisher: kein Verlauf, kein
  Text im Bild); Zoom beim Überfahren bis 1,04 und ein stehendes Rubrikband (bisher: keine Bewegung); Schlagzeile des
  Aufmachers bis 34 und 44 px (bisher 32 und 38); Kopf am Handy bis 152 px (bisher 120); drei Bildformate (bisher
  zwei); Aufmacherbild und je eine große Kachel bis zur Dateibreite. · Hauptsitzung nach Luis' Auswahl · Unverändert
  bleiben Rot höchstens 3 %, keine rote Schrift über 20 px, normale Schriftbreite, Radius höchstens 2 px, nur
  Deutsch. Runde 4 ist an „zu laut“ gescheitert; deshalb hat jede Lockerung eine Zahl.
- **Einträge aus dem News-Radar ohne Foto bekommen eine gestaltete Kachel**, kein erfundenes Bild. · Hauptsitzung ·
  Der Radar erzeugt für solche Beiträge schon heute eine Grafik („Grafik: Tamil.de“); deren Aussehen folgt später der
  abgenommenen Kachel.
- **Reihenfolge der Vorlage:** Luis sieht `klar2` zuerst in der internen Vorschau; die Vorlage für den Auftraggeber
  wird erst danach und nur ohne offenes P0 oder P1 ersetzt. · Hauptsitzung · Zwei Runden sind ungesehen
  weitergegangen und durchgefallen.
- **Probe `klar` wird ausgearbeitet** (nüchtern und kompakt nach BBC und Tagesschau, Schrift Libre Franklin). Brief 2
  ist damit bestätigt. · Luis · gewählt, ohne die Vorschau anzusehen; er sieht die Vorlage, bevor sie zum
  Auftraggeber geht. `blatt` und `bild` bleiben als Alternativen im Repo.
- **Vorlage für den Auftraggeber als eigenes Artifact**, getrennt von der internen Vorschau (dort liegen Bilder
  fremder Nachrichtenseiten zum Vergleich). · Hauptsitzung

## 09.11.2026

- **Neue Richtung: wie eine große Nachrichtenmarke.** Ruhig und seriös, viele Geschichten auf einen Blick, Rot nur
  als Akzent, normale Schrift; Vorbilder Zeit Online, Spiegel, Tagesschau/BBC, Guardian/NZZ. Das löst den Eintrag
  „Redesign für Gen Z: Hypebeast/Highsnobiety, Rot trägt die Seite“ weiter unten ab, ebenso „erster Bildschirm = die
  eine große Geschichte“ und „laut im Kopf“ vom selben Tag. · Luis · nach Ablehnung der vier Richtungsskizzen („zu
  viel Rot, zu laut“, „Baukasten“, „Schrift ist hässlich“, „nicht hochwertig genug“).
- **Prüfung misst statt zu bepunkten.** Die Summe 28/40 ist kein Tor mehr. Durchgelassen wird, was die harten
  Kriterien des Briefs erfüllt und kein offenes P0 oder P1 hat. Luis sieht Schnellproben früh und ungefiltert; der
  Auftraggeber sieht weiter nur Gewähltes und Bestandenes. · Hauptsitzung, von Luis mit „mache es weiter“ getragen ·
  Drei Skizzen hatten mit genau 28/40 bestanden und fielen bei Luis sofort durch.
- **Design-Runde 1, Ergebnis der Kritik:** `zine`, `raster` und `feed` bestehen nach einer Überarbeitung mit je
  28/40 und kommen auf die Vergleichsseite. `plakatwand` erreicht 29/40, hat aber ein offenes P1 und wird nach der
  Regel „nur bestandene“ nicht gezeigt. Stand in `docs/abnahme/2026-11-09-G2.md`. · Ablauf `/design-runde`
- **Radar: keine Ländernamen in der Ausland-Liste.** „Sri Lanka“ oder „Indien“ stehen in fast jedem Bericht der
  Diaspora und würden echte Termine ohne bekannte Stadt verwerfen; in der Liste stehen nur Orte. Altersgrenze für
  Termin-Berichte: 30 Tage (`RADAR_EVENT_MAX_ALTER_TAGE`). · Code-Review, Hauptsitzung
- **Tor G1 bestätigt (vorläufig):** Brief `design/brief.md` mit den Vorbildern des Scouts; die Auswahl des
  Auftraggebers fließt bis G2 ein. Alle vier Richtungen gehen in die Skizzenrunde. · Luis · Die Runde soll nicht auf
  die Rückmeldung warten.
- **Nur Deutsch:** keine tamilische Schrift als Gestaltungsmittel. Die Richtung „Raster + Tamil-Schrift“ wird zu
  „Raster + große Schrift“. · Luis
- **Erster Bildschirm = die eine große Geschichte** (Cover); Kino und Events folgen als zweiter Abschnitt. Laut im
  Kopf, ruhig im Text. · Luis
- **Radar: nur Meldungen mit tamilischem Bezug.** Allgemeine Schweizer Meldungen (Unfall, Polizei, Wahl) erscheinen
  nicht; Quellen, die solche Meldungen liefern, verlangen ein Community-Stichwort. · Luis · Leser finden das auf
  Deutsch überall, und jede Recherche kostet.
- **Coolify-Zugang über DNS-Namen und sicheres Formular:** `coolify.hk-growthoperator.de`, enges Token statt
  Root-Token, Wert nie im Chat (Tor B2). · Luis
- **Projekt-Ordnung (Phase 7):** `CLAUDE.md`, `docs/`, `design/`, Bereichsregeln, 12 Skills, 10 Agents, 7 Commands, vier
  Abnahme-Tore. · Luis · Drei Designrunden sind am Ablauf gescheitert, das Wissen lag nur im Chat.
- **`prototyp/` bleibt Archiv**, Pfade unverändert; `prototyp/content/` bleibt Datenquelle. · Luis · Kein Umbau ohne
  Nutzen.
- **PR #1 wird jetzt gemergt** (Merge-Commit), PR #2 danach gegen `main`; PR #2 wird nach Tor G4 gemergt. · Luis
- **Adressen:** Der Radar bleibt unter `tamil.hk-growthoperator.de`, die Website läuft vorerst unter
  `tamil-web.167.233.76.202.sslip.io`. · Luis · Kein DNS-Aufwand jetzt.
- **Agents mit gemischten Modellen:** Opus für Gestalten, Bauen, Kritik, Code-Prüfung, Redaktion; Sonnet für
  Referenzsuche, Technik-QA, Migration. · Luis · Qualität dort, wo sie zählt, Limit schonen.
- **Kritik-Filter:** Der Auftraggeber sieht nur Richtungen mit mindestens 28/40 und bestandenem Slop-Test. · Luis
- **Abnahmen über Luis**, Referenzen aus Auftraggeber und Scout, Design und Website-Livegang parallel, alle vier
  Richtungen in die Skizzenrunde (Kollywood-Plakatwand, Diaspora-Zine, Raster + Tamil-Schrift, Vertikaler Feed). · Luis
- **Gen-Z-Probeseite abgelehnt** („Trash, komplett generisch“, aber „viel Potenzial, Luft nach oben“). · Auftraggeber
  über Luis · Siehe `.claude/skills/tamil-marke/references/abgelehnt.md`.
- **Redesign für Gen Z:** jung und alt gleich lesbar, Hypebeast/Highsnobiety und Instagram/TikTok als Richtung, Rot trägt
  die Seite, helles Grundbild. · Auftraggeber über Luis · Community-Magazin galt als „altbacken, hingerotzt“.
- **Keine Demo-Inhalte:** Der ganze echte Altbestand von tamil.de wird übernommen (Originaldatum, Slug, Bilder, Seiten,
  301-Weiterleitungen). · Luis
- **„Freigeben“ veröffentlicht sofort** (`WP_POST_STATUS=publish`). · Luis
- **Website als zweite Coolify-App** (WordPress mit SQLite, ein Container). · Luis
- **Agent-Modus übers Netz** (`/api/agent/export|import`, eigenes Token): wartende Storys schreibt eine Claude-Sitzung
  ohne API-Kosten. · Luis · Der Anthropic-Schlüssel fehlt noch.
- **Radar komplett in Coolify** (ein Container: Cockpit, Scan, Worker, Digest, Sicherung), gebaut von
  `claude/radar-multiagent`. · Luis · Statt systemd auf dem HK-Server.
- **Pilot:** 2 $ pro Tag und Monat, 5 Entwürfe pro Tag, keine KI-Bilder, 20 Quellen, Modelle je Rolle wie gesetzt. · Luis
- **Ausland-Filter:** Termine außerhalb von DE/AT/CH werden verworfen (Kanada, UK, Sri Lanka, Indien …). · Ergebnis des
  kostenlosen Pilot-Scans.
- **Root-Token nur für die Einrichtung**, danach widerrufen (Tor B2). · Luis

## 08.11.2026

- **Nachtlauf freigegeben:** Multi-Agenten-Redaktion nach dem Blueprint vom 19.10. ohne Rückfragen bauen. · Luis

## 20.10.2026

- **Blueprint umgesetzt:** Branch `claude/radar-multiagent` mit eigenem PR; Modelle je Rolle (Haiku: Signal, Cluster,
  Lektorat, SEO · Sonnet: Recherche, Faktencheck, Text · Opus: Dossier); keine Embeddings; 20 aktive Quellen;
  Bildreihenfolge Archiv → Quelle → Stock → Pool → KI → Karte. · Luis
- **Newsletter komplett entfernt** (Theme, Plugin, Prototyp, Doku). · Luis
- **Erster Entwurf (Nachtblau, Gold, Ornamente, Tamil-Wörter vor Überschriften) abgelehnt** als „Katastrophe“. ·
  Auftraggeber
