# Radar einschalten: die Handgriffe

Stand 02.01.2027. Alles läuft in Coolify in der App „tamil.de“ (Radar und Cockpit). Werte stehen nur dort, nie in Chat,
Repo oder Doku. Reihenfolge einhalten.

## 1. Neuen Stand ausliefern

1. App „tamil-web“ → **Redeploy** (Plugin 1.1.0), danach App „tamil.de“ → **Redeploy**.
2. Cockpit → **Warteschlange**: Nach einigen Minuten sind alte Nachrichten verworfen (Grund „Veraltet“).

Erst danach Schritt 2. Sonst schreibt der Radar zuerst Meldungen vom November.

## 2. Schlüssel und Budget eintragen

| Variable | Wert | Warum |
|---|---|---|
| `ANTHROPIC_API_KEY` | eigener Schlüssel | ohne ihn schreibt der Radar nichts |
| `RADAR_BUDGET_MONAT_USD` | `50` | harte Grenze im Monat; laut Doku stehen dort 2 $ |
| `RADAR_BUDGET_TAG_USD` | `5` | harte Grenze am Tag |
| `RADAR_ENTWUERFE_TAG` | `5` | so viele neue Beiträge am Tag, für die Messwoche |

Speichern, neu starten. Prüfen: Cockpit → **Bereitschaft** → „Redaktion mit Modell (Worker)“ steht auf „läuft“. Zusätzlich beim Anbieter
des Schlüssels ein Ausgabenlimit setzen.

Dann Cockpit → **Bereitschaft** → **Probelauf starten** (nur als Admin). Er ruft jedes Modell, die Suche, die Website, den
Fotodienst, den Meldekanal und den Sicherungsspeicher einmal auf und sagt je Punkt, was zu tun ist. Dauer etwa eine
Minute, Kosten wenige Cent, veröffentlicht wird nichts. Erst wenn kein Punkt „Fehler“ zeigt, geht es mit Schritt 3 weiter.

Empfohlen: `NOTIFY_WEBHOOK_URL` (Adresse eines Chat-Kanals, zum Beispiel Slack). Dann meldet sich der Radar von selbst,
wenn keine Beiträge mehr entstehen. Ohne die Variable steht das nur im Cockpit.

Empfohlen: Sicherung außerhalb des Servers. Speicher (S3) bei Hetzner oder Cloudflare anlegen und `SICHERUNG_S3_URL`,
`SICHERUNG_S3_ID`, `SICHERUNG_S3_GEHEIMNIS` eintragen; Einzelheiten in `docs/betrieb.md`. Ohne ihn liegt die Sicherung auf
demselben Server wie der Radar.

## 3. Eine Woche messen

- Cockpit → **Kosten** (7 Tage): Kosten je Entwurf, Hochrechnung auf den Monat, wie viele Entwürfe alle Regeln bestehen
  und warum die anderen nicht.
- Cockpit → **Warteschlange → Gespeicherte Funde → Suchprobe**: rund 20 Meldungen von Hand suchen und einfügen. Ziel:
  18 von 20 gefunden. Was fehlt, zeigt, welche Quelle fehlt.

- Auf derselben Seite steht, wie viele Storys nur an der fehlenden zweiten Quelle scheiterten. Sollen Sender oder
  Regionalzeitungen allein reichen, `RADAR_VERLAGE_ALLEIN` auf `an` oder `zeitungen` setzen. Heikle Themen brauchen bei
  Regionalzeitungen immer zwei Quellen.

Danach Tageslimit und Budget nach den gemessenen Zahlen anpassen.

## 4. Autopilot auf dem Testsystem

1. Bereitschaft → „Veröffentlichen auf der Website“ steht auf „läuft“ (`WP_URL` zeigt auf das Testsystem, `WP_POST_STATUS=publish`).
2. `RADAR_AUTOPILOT` auf `an` setzen, neu starten.
3. Der Radar gibt nur Entwürfe frei, die alle Regeln bestehen, 30 Minuten nach dem Vormerken, höchstens 10 am Tag, nicht
   zwischen 23 und 6 Uhr. Heikle Themen warten immer auf einen Menschen.
4. Auf dem Testsystem gehen auch Kinolisten und Beiträge hinaus, denen Ende, Veranstalter oder Eintritt fehlen. Der Text
   erfindet nichts dazu. Datum, Stadt und Land bleiben Pflicht. Abschalten: `RADAR_AUTOPILOT_UMFANG=eng`.
5. Anhalten: Cockpit → **Schalter** → „autopilot“. Fertig ist der Test nach sieben Tagen ohne falschen Beitrag.

## 5. Echte tamil.de

Der Radar gibt dort nichts selbst frei, solange `RADAR_AUTOPILOT_KBS` nicht auf `ja` steht. Voraussetzungen: Ja von KBS
(Eintrag in `docs/abnahme/`), Vertrag zur Auftragsverarbeitung, Rechtstexte. Umzug: `umzug-wordpress.md`.

## 6. Instagram und Facebook

Braucht den Meta-Zugang und die Freigabe des Regelwerks durch KBS: `instagram-zugang.md`, `docs/automatik-kette.md`.

## Quellen: Stand der Prüfung vom 28.12.2026

| Quelle | Ergebnis |
|---|---|
| Tamil Guardian, SwissNews7 | Feed gültig, Einträge vom 27. und 28.12. |
| SwissTamilMedia · Events | Feed gültig, jüngster Eintrag vom 21.12. |
| dein-dein | Seite lädt, nächste Vorstellung 31.12. in Heidelberg |
| The Hindu | von hier nicht prüfbar; ob der Radar abgewiesen wird, zeigt Cockpit → **Quellen** |

**01.01.2027, tamillocal.com** (Kalender von Vannitec, am 01.01. rund 19 kommende Termine in Deutschland, darunter Pongal
in Essen und Hamm): inhaltlich sehr gut, aber die Nutzungsbedingungen verbieten automatisches Auslesen ohne schriftliche
Zustimmung. Nicht eingebaut. Nächster Schritt: Luis oder KBS fragt den Betreiber nach einer Erlaubnis oder Partnerschaft.

**01.01.2027, neue Quellen:** myThirai (DE, AT, CH), TamilSwiss, Tamils.co Schweiz,
„Eventfrog CH · Kino“, Hollywood Megaplex (Österreich) und OV Kinos (Deutschland). Alle sechs sind an, aber
gegen die echten Seiten noch nicht erprobt. Nach dem Redeploy einen Tag später unter Cockpit → **Quellen** nachsehen, ob
dort Treffer stehen; bleibt eine stumm, meldet es der Wächter.

Der Abruf lief nicht vom Server des Radars. Zeigt Cockpit → Quellen dort einen Fehler, sperrt der Anbieter den Server.

Geprüft und **nicht** aufgenommen, weil keine aktuellen Termine mit Datum lesbar sind: Sivan-Tempel Dortmund (nur
Jahreskalender 2026), Hindu-Tempel Berlin, Amman Kovil (ammankovil.ch), Tamil-Schule Hamburg. Die Hinduistische
Religionsgesellschaft in Österreich (hroe.at/event) hat einen Kalender, dort steht zurzeit nichts Tamilisches. Der Tamil
Sangam Dresden war nicht erreichbar. Örtliche Zeitungen und Städte deckt die Suche nach 80 Orten in Google News ab.
