# Umzug: neue Website auf tamil.de

Stand 26.12.2026. Vorbereitet ist alles, umgezogen ist nichts. Die alte tamil.de läuft unverändert weiter. Der Umzug
braucht ein Ja von Luis und KBS (Tor B3).

## Weg A (empfohlen): Domain auf die fertige Seite legen

Die neue Seite läuft schon als WordPress in Coolify (App „tamil-web“), mit allen Beiträgen, Bildern und Weiterleitungen.
Es muss nichts kopiert werden, nur die Domain zeigt danach dorthin.

0. **Autopilot aus:** im Radar `RADAR_AUTOPILOT` leeren und neu starten. Er bleibt aus, bis KBS zugestimmt hat
   (`docs/uebergabe/radar-einschalten.md`, Schritt 5).
1. **Alte Seite sichern:** vollständige Sicherung beim bisherigen Anbieter (Dateien und Datenbank), Download aufbewahren.
2. **Nachzügler übernehmen:** Beiträge, die seit der Übernahme vom 11.11.2026 auf der alten Seite erschienen sind, mit
   `tools/export_site.py` und `tools/migration.py` nachziehen (Skill `tamil-migration`).
3. **Neue Seite sichern:** Volumes `uploads` und `database` (`docs/betrieb.md`, Sicherung).
4. **Testinhalte entfernen:** `wp eval-file /opt/tamil/wp-helfer.php beispiele-entfernen`; Startseiten-Proben im Customizer aus.
5. **Rechtstexte prüfen:** Impressum, Datenschutz (Instagram, YouTube, Einsendungen), Zustimmung.
6. **Coolify „tamil-web“:** Domains `https://tamil.de` und `https://www.tamil.de` eintragen, `WP_URL_PUBLIC=https://tamil.de`,
   `WP_ENVIRONMENT_TYPE=production`. Ohne den zweiten Wert bleibt die Seite für Suchmaschinen gesperrt.
7. **Interne Links:** `wp search-replace 'https://tamil-web.167.233.76.202.sslip.io' 'https://tamil.de' --skip-columns=guid`, erst
   mit `--dry-run`.
8. **DNS:** Haltezeit (TTL) einen Tag vorher auf 300 Sekunden. Dann A-Einträge für `tamil.de` und `www` auf
   167.233.76.202. **MX- und TXT-Einträge nicht anfassen**, sonst fällt die E-Mail aus.
9. **Prüfen:** Startseite, je Rubrik ein Artikel, `/events/`, `/kontakt/`, `/reels/`, Suche, fünf alte Adressen (Weiterleitung),
   Zertifikat, `robots.txt` ohne Sperre, Sitemap.
10. **Radar:** WordPress-Adresse im Radar auf `https://tamil.de` stellen (Backend-Chat).

**Rückweg:** A-Einträge auf den alten Server zurückstellen. Den alten Server mindestens vier Wochen stehen lassen.

## Weg B: Paket in ein anderes WordPress einspielen

Für einen anderen Hoster. Mindestens WordPress 6.6 und PHP 8.1. Nicht ohne Sicherung in die laufende tamil.de laden:
Ein neues Theme ändert sofort das Aussehen.

1. Pakete bauen: `bash wordpress/dev/package.sh` → `wordpress/dist/tamil.zip`, `tamil-site.zip`, `tamil-radar.zip`.
2. Design → Themes → Hochladen: `tamil.zip`, aktivieren. Plugins → Hochladen: beide Zips, aktivieren.
3. Einstellungen → Permalinks: „Beitragsname“, speichern.
4. Die acht Rubriken anlegen (Kurzname): news, entertainment, events, community, kueche, kino, sport, kultur.
5. Seiten „Events“ (`events`) und „Kontakt“ (`kontakt`) anlegen und veröffentlichen; ohne sie antworten diese Adressen mit 404.
6. Einstellungen → Tamil.de Website → Funktionen: gewünschte Bausteine einschalten.
7. Inhalte mit `tools/migration.py` übernehmen; die Zips enthalten nur Technik und Gestaltung, keine Beiträge.

Geprüft am 26.12.2026: Alle drei Pakete lassen sich in einem frischen WordPress installieren und aktivieren; Startseite,
Rubrik, Artikel, Reels und Werben antworten ohne Fehler.
