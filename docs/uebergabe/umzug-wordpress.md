# Umzug: neue Website auf tamil.de

Stand 01.01.2027. Vorbereitet ist alles, umgezogen ist nichts. Die alte tamil.de läuft unverändert weiter. Der Umzug
braucht ein Ja von Luis und KBS (Tor B3).

**Hilfe in WordPress:** Unter **Werkzeuge → Umzug und alte Adressen** (Plugin Tamil.de Website ab 1.4.0) steht, was vor dem
Start noch offen ist. Dort gibt es Knöpfe für Grundeinrichtung, Testinhalte und das Ersetzen der alten Adresse. Nach dem
Umzug sammelt die Seite Adressen, die Besucher vergeblich aufrufen, und macht daraus mit einem Klick Weiterleitungen.

## Weg A (empfohlen): Domain auf die fertige Seite legen

Die neue Seite läuft schon als WordPress in Coolify (App „tamil-web“), mit allen Beiträgen, Bildern und Weiterleitungen.
Es muss nichts kopiert werden, nur die Domain zeigt danach dorthin.

0. **Autopilot aus:** im Radar `RADAR_AUTOPILOT` leeren und neu starten. Er bleibt aus, bis KBS zugestimmt hat
   (`docs/uebergabe/radar-einschalten.md`, Schritt 5).
1. **Alte Seite sichern:** vollständige Sicherung beim bisherigen Anbieter (Dateien und Datenbank), Download aufbewahren.
2. **Nachzügler übernehmen:** Beiträge, die seit der Übernahme vom 11.11.2026 auf der alten Seite erschienen sind, mit
   `tools/export_site.py` und `tools/migration.py` nachziehen (Skill `tamil-migration`).
3. **Neue Seite sichern:** Werkzeuge → Umzug → „Jetzt sichern“ und die Datei herunterladen (Datenbank); dazu in Coolify die
   Volumes `uploads` und `database`. Zurückspielen: unten, „Sicherung der Datenbank“.
4. **Testinhalte entfernen:** Knopf „Testinhalte entfernen“ (Beispiel-Einträge im Verzeichnis, Startseiten-Proben).
5. **Rechtstexte prüfen:** Impressum, Datenschutz, Zustimmung. Die Einwilligungen der Formulare und des
   Verzeichnisses stehen unter Werkzeuge → Einsendungen, der Cookie-Text unter Einstellungen → Tamil.de Website. Solange
   dort „Vorläufige Fassung“ steht, meldet das die Liste unter Werkzeuge → Umzug; ebenso erfundene Kontaktdaten.
   Was die Website speichert, wie lange und wer etwas erfährt,
   steht fertig zum Weitergeben unter Einstellungen → Datenschutz → Leitfaden, Abschnitt „Tamil.de Website“.
6. **Coolify „tamil-web“:** Domains `https://tamil.de` und `https://www.tamil.de` eintragen, `WP_URL_PUBLIC=https://tamil.de`,
   `WP_ENVIRONMENT_TYPE=production`. Ohne den zweiten Wert bleibt die Seite für Suchmaschinen gesperrt.
7. **Interne Links:** einmal in WordPress anmelden, dann in Werkzeuge → Umzug bei der alten Testadresse „Ersetzen“ drücken
   (Beiträge, Felder, Menüs, Einstellungen; die Adresse merkt sich das Plugin selbst). Vorher Schritt 3.
8. **DNS:** Haltezeit (TTL) einen Tag vorher auf 300 Sekunden. Dann A-Einträge für `tamil.de` und `www` auf
   167.233.76.202. **MX- und TXT-Einträge nicht anfassen**, sonst fällt die E-Mail aus.
9. **Prüfen:** Werkzeuge → Umzug → „Jetzt prüfen“ (tote Links und Bilder, die noch von der alten Adresse kommen), dann Startseite, je Rubrik ein Artikel, `/events/`, `/kontakt/`, `/reels/`, Suche, fünf alte Adressen (Weiterleitung),
   Zertifikat, `robots.txt` ohne Sperre. In der Google Search Console `wp-sitemap.xml` und `news-sitemap.xml` eintragen.
   In den ersten Wochen täglich die Liste „Aufgerufene Adressen, die es nicht gibt“ ansehen.
10. **Radar:** WordPress-Adresse im Radar auf `https://tamil.de` stellen (Backend-Chat).

**Rückweg:** A-Einträge auf den alten Server zurückstellen. Den alten Server mindestens vier Wochen stehen lassen.

## Sicherung der Datenbank

Jede Nacht um 3 Uhr legt das Plugin eine geprüfte Kopie in `wp-content/database/sicherung/` ab und behält die letzten sieben.
Dasselbe passiert vor „Adresse ersetzen“. Die Kopien liegen auf demselben Server: Vor großen Änderungen eine herunterladen.
Bilder sind nicht enthalten, dafür das Volume `uploads` in Coolify sichern.

Zurückspielen in Coolify („tamil-web“ → Terminal), `<datei>` durch den Namen der Kopie ersetzen:

```bash
cd /var/www/html/wp-content/database && ls sicherung/
gunzip -c sicherung/<datei> > neu.sqlite && chown www-data:www-data neu.sqlite
mkdir -p vorher && mv -f tamil.sqlite* vorher/ && mv neu.sqlite tamil.sqlite
```

Danach „Restart“ drücken und die Seite ansehen. Ist alles in Ordnung, den Ordner `vorher` löschen (`rm -r vorher`).

## Weg B: Paket in ein anderes WordPress einspielen

Für einen anderen Hoster. Mindestens WordPress 6.6 und PHP 8.1. Nicht ohne Sicherung in die laufende tamil.de laden:
Ein neues Theme ändert sofort das Aussehen.

1. Pakete bauen: `bash wordpress/dev/package.sh` → `wordpress/dist/tamil.zip`, `tamil-site.zip`, `tamil-radar.zip`.
2. Design → Themes → Hochladen: `tamil.zip`, aktivieren. Plugins → Hochladen: beide Zips, aktivieren.
3. Werkzeuge → Umzug und alte Adressen → „Fehlendes anlegen“: Rubriken, Seiten Events und Kontakt, deutsche Datumsangaben, auf
   einer leeren Website auch die Adressform. Steht dort „nicht auf Beitragsname“, unter Einstellungen → Permalinks umstellen.
4. Einstellungen → Tamil.de Website → Funktionen: gewünschte Bausteine einschalten.
5. Inhalte mit `tools/migration.py` übernehmen; die Zips enthalten nur Technik und Gestaltung, keine Beiträge.
   Bessere Titel und Vorspänne für alte Artikel kommen fünf Minuten nach der Übernahme von selbst dazu.

Geprüft am 26.12.2026: Alle drei Pakete lassen sich in einem frischen WordPress installieren und aktivieren; Startseite,
Rubrik, Artikel, Reels und Werben antworten ohne Fehler.
