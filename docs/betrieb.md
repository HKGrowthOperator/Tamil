# Betrieb

Alles läuft in **Coolify v4** auf dem Server 167.233.76.202. Hier stehen nur Namen, Pfade und Abläufe, **keine Werte**:
Passwörter, Tokens und Schlüssel liegen ausschließlich in den Coolify-Variablen der jeweiligen App.

## Coolify

| | |
|---|---|
| Oberfläche / API | `https://coolify.167.233.76.202.sslip.io` · API `…/api/v1` |
| Quelle | GitHub-App-Source `52`, Repo `HKGrowthOperator/Tamil`, Branch `claude/radar-multiagent` (nach dem Merge von PR #2: `main`) |
| API-Token | nie in Dateien im Repo, Ausgaben oder Docs; `tools/coolify.py` liest ihn nur aus `COOLIFY_TOKEN`. **Stand 11.11.2026:** Die Einrichtung der Website lief auf Anweisung von Luis mit zwei Tokens, die er im Chat gezeigt hat („TAMIL“ nur lesen, „Forever“ mit Root-Rechten). Beide gelten als offengelegt und sind nach der Einrichtung zu widerrufen (Tor B2). **Zielzustand:** A-Eintrag `coolify.hk-growthoperator.de` auf den Coolify-Server, die Adresse in Coolify als Instanz-Adresse, ein Token mit den Rechten lesen, schreiben und deployen (kein Root), hinterlegt über das sichere Formular der Sitzung (es nimmt nur echte Hostnamen an, nicht die sslip-Adresse); dann `COOLIFY_URL=https://coolify.hk-growthoperator.de` und ein Platzhalter als `COOLIFY_TOKEN` |
| Werkzeug | `tools/coolify.py` (Status, Deploy und Warten, Logs, Variablen setzen ohne Ausgabe, Volumes) |

### App „tamil.de“ – News-Radar und Cockpit

| | |
|---|---|
| UUID | `igq37g4vbxzhw5u19efuk9ip` |
| Domain | `https://tamil.hk-growthoperator.de` (DNS A → 167.233.76.202, Let's Encrypt) |
| Build | `Dockerfile` im Repo-Root, Port 3000, Healthcheck `GET /gesund` (curl im Image) |
| Prozess | `python -m news_radar dienst` (gunicorn, Worker, Scan alle 3 Min., Digest 08:00, Sicherung 03:00) |
| Volume | `/app/data` (SQLite, Bilder, `backup/`) |
| Variablen (gesetzt) | `RADAR_WORKFLOW`, `RADAR_BUDGET_TAG_USD`, `RADAR_BUDGET_MONAT_USD`, `RADAR_ENTWUERFE_TAG`, `RADAR_KI_BILDER_JE_ARTIKEL`, `RADAR_PROXY_HOPS`, `RADAR_WEB_URL`, `WEB_USER`, `WEB_PASSWORD`, `WEB_SECRET`, `RADAR_LESE_TOKEN`, `RADAR_AGENT_TOKEN` |
| Variablen (seit 11.11.2026) | `WP_URL` (die Vorschau-Adresse der Website), `WP_USER` (`ki-agent`), `WP_APP_PASSWORD`, `WP_POST_STATUS` (`publish`): Freigegebenes erscheint beim nächsten Lauf auf der Website. `RADAR_WP_OHNE_PLUGIN` (leer lassen; `an` nur, wenn es das Plugin tamil-radar dort nicht gibt) |
| Variablen (offen) | `ANTHROPIC_API_KEY` (Tor B1, trägt Luis ein) |
| Variablen (optional, Standard im Code) | `RADAR_KOSTEN_STORY_USD` (1,00: Kostendeckel je Story, Dossiers ausgenommen, darüber verworfen mit Grund; ein KI-Bild zählt mit), `RADAR_KOSTEN_STORY_PRUEFUNG_USD` (0,30: davon für die zweite KI `pruefung`/`endpruefung` freigehalten; muss kleiner als der Deckel sein, sonst beim Laden auf 30 % begrenzt mit Warnung), `RADAR_EVENT_MAX_ALTER_TAGE` (30: Termin-Berichte, die laut Quelle älter sind und kein Datum in der Zukunft nennen, fallen im Vorfilter heraus; Laufnotiz `termin_veraltet`), `RADAR_NACHTRAG_TAG` (60: so viele Nachtrag-Entwürfe für den Rückblick nimmt der Radar am Tag an), `RADAR_KI_BILDER_TAG` (10: höchstens so viele neue KI-Symbolbilder am Tag (Europe/Berlin) über alle Storys – KI-Stufe, Weg `symbolbild` und „Neu generieren“ im Cockpit) |
| Social (F4, nicht gesetzt = aus) | `RADAR_SOCIAL` (Funktionsschalter, Standard aus: nur mit `an` plant der Dienst `social lauf` alle 3 Min.; im Echtbetrieb aus bis Auftragsverarbeitung und Rechtstexte), `RADAR_SOCIAL_LIVE` (live statt Trockenmodus, wirkt nur mit allen Meta-Angaben), `META_ZUGANG` (geheim: Seiten- bzw. Systembenutzer-Token), `META_IG_USER_ID`, `META_PAGE_ID`, `META_GRAPH_VERSION` (Standard `v23.0`), `WHATSAPP_KANAL_URL` (kein Geheimnis). Ohne diese Werte: Trockenmodus, nichts geht an Meta. Stand: `python -m news_radar social status`; Cockpit `/social` |
| Autopilot (Festlegung Autopilot, nicht gesetzt = aus) | `RADAR_AUTOPILOT` (Funktionsschalter, Standard aus: nur mit `an`, `1` oder `ja` plant der Dienst `autopilot lauf` alle 3 Min.; im Echtbetrieb aus bis zum Ja von KBS, Auftragsverarbeitung und Rechtstexten), `RADAR_AUTOPILOT_KBS` (nur `ja`, wenn KBS zugestimmt hat; ohne sie gibt der Autopilot auf tamil.de nichts frei, auf dem Testsystem reicht `RADAR_AUTOPILOT`), `RADAR_AUTOPILOT_WARTEN_MIN` (Wartezeit vor der Selbst-Freigabe, Standard 30), `RADAR_AUTOPILOT_TAG` (höchstens so viele Selbst-Freigaben je Tag, Standard 10), `RADAR_AUTOPILOT_UMFANG` (Standard `weit`: auf dem Testsystem gehen auch Kinolisten und Beiträge mit kleinen Lücken hinaus; `eng` schaltet das ab; auf tamil.de immer eng), `RADAR_AUTOPILOT_MIN_WOERTER` (Standard 40: kürzere Artikel gibt nur ein Mensch frei, Termine und Kinolisten ausgenommen; `0` schaltet das ab), `RADAR_FOTOS_VERANSTALTER` (Standard aus: Fotos von Tempeln, Vereinen und Veranstaltern ohne schriftliche Erlaubnis setzt und gibt nur ein Mensch frei). Ruhezeit 23–6 Uhr (Europe/Berlin) fest. Stopp-Schalter `autopilot` hält nur die Selbst-Freigabe an; `website` und `alles` wirken zusätzlich. Stand: `python -m news_radar autopilot status`; Cockpit zeigt am Entwurf „geht um HH:MM automatisch raus“ bzw. den Grund |
| Wochenblick (nicht gesetzt = aus) | `RADAR_WOCHENBLICK` (`an`: täglich 08:10 zusätzlich Festlisten zu Pongal, Thaipusam, Puthandu und Deepavali, sobald drei Feste online stehen; donnerstags 08:00 entsteht aus den veröffentlichten Terminen und Kinolisten der nächsten zehn Tage ein Entwurf „Tamilische Termine vom … bis …“, feste Vorlage ohne KI, erst ab drei Terminen, höchstens einer je Kalenderwoche, Freigabe immer von Hand). Ansehen ohne Anlegen: `python -m news_radar wochenblick vorschau` |
| Eingang (F1, nicht gesetzt = aus) | `RADAR_EINGANG` (Funktionsschalter, Standard aus: nur mit `an` und eingerichtetem WordPress holt der Dienst Einsendungen alle 3 Min. ab; im Echtbetrieb aus bis Auftragsverarbeitung und Rechtstexte). Stopp-Schalter `eingang` wirkt zusätzlich |
| Verzeichnis (F2, nicht gesetzt = aus) | `RADAR_VERZEICHNIS` (Funktionsschalter, Standard aus: nur mit `an` und eingerichtetem WordPress holt und prüft der Dienst Verzeichnis-Einsendungen alle 3 Min., Löschfrist täglich 03:40; im Echtbetrieb aus bis Auftragsverarbeitung und Rechtstexte). Modell für den Kategorie-Vorschlag: `RADAR_MODELL_VERZEICHNIS` (ohne Schlüssel entfällt nur der Vorschlag). Stopp-Schalter `verzeichnis` wirkt zusätzlich, auch auf jede Freigabe im Cockpit |
| Lesezugriff | `GET /api/bericht` mit `Authorization: Bearer $RADAR_LESE_TOKEN` oder `Bearer $RADAR_AGENT_TOKEN` (die tägliche Redaktionsroutine kommt mit dem Agent-Token allein aus); ist keines der beiden gesetzt, gibt es den Endpunkt nicht (404). Das Lese-Token öffnet `/api/agent/*` nicht. `tools/radar_bericht.py` nimmt `RADAR_LESE_TOKEN`, sonst `RADAR_AGENT_TOKEN`, und sendet es nur an `https://` (lokal auch `http://localhost`/`127.0.0.1`) |
| Agent-Modus | `GET /api/agent/export`, `POST /api/agent/import` mit `Bearer $RADAR_AGENT_TOKEN`. Export: `?limit=N` (die ersten N offenen, höchstens 20) · `?ids=3,4,5` (genau diese Storys, soweit offen, in dieser Reihenfolge; höchstens 20, nur Ziffern, sonst 400) · `?nur=uebersicht` (nur Liste der offenen Storys ohne Dokumente und ohne Abruf, höchstens 200; Stopp-Schalter gilt). CLI: `agent export --v2 --ids 3,4,5` |
| Nachtrag (Rückblick) | `POST /api/agent/vorschlag?von=<name>` mit `Bearer $RADAR_AGENT_TOKEN`: höchstens fünf Vorschläge je Aufruf (Thema, Datum, ein bis sechs Quellen); der Radar ruft die Quellen selbst ab (HTML bis 3 MB; PDF bis 8 MB, Text mit pypdf in einem eigenen Prozess (`news_radar/pdf_kind.py`: höchstens 20 s, 300 MB Speicher je Prozess, höchstens zwei zugleich je Radar-Prozess – zusammen also bis 600 MB je Gunicorn-Worker –, je Seite höchstens 2 MB Inhaltsstrom, zusammen 8 MB; ab der ersten zu aufwendigen Seite wird nicht weitergelesen – der Text ist ein lückenloser Anfang, das Ergebnis meldet je Quelle `quellen_hinweise` „gekürzt …“; ist schon die Startseite zu aufwendig: „PDF zu aufwendig“), Titel aus den PDF-Metadaten; Anker `#page=N` = Text ab Seite N, höchstens 40 Seiten, der Anker bleibt im Link; verschlüsselte oder kaputte PDF werden mit Grund übersprungen; Seiten ohne lesbaren Text, aber mit JSON-LD vom Typ Movie/Event/ScreeningEvent/NewsArticle/Article: „Angaben der Seite (strukturierte Daten)“ aus den wörtlichen Werten, gespeichert als `art=daten`: Aussagen bleiben belegbar, die Längenregel macht daraus keinen langen Beitrag). Größere Mengen: `python -m news_radar agent vorschlag --datei <json>` im Container. **Story ergänzen:** optional `story_id` je Vorschlag – nennt eine bestehende Story (Nachtrag oder vom Scan) im Status „In Nachrecherche“ ohne Entwurf, an der kein Job läuft (eine Story vom Scan bekommt danach wieder einen Recherche-Job); der Radar holt nur Quellen, die noch nicht Beleg dieser Story sind (sonst „schon Beleg dieser Story“), hängt sie als Q<n+1> … an, setzt die Story auf „neu“, ergänzt die Notiz („Ergänzt am …“) und führt die Hinweise zusammen (leere Felder behalten Bezug und Bildhinweis der Story, Kernfakten aus neu und alt ohne Doppel, neue zuerst, höchstens 12); Ergebnis `ergaenzt`, ohne neue Quelle `vorhanden`, sonst `abgelehnt` mit Grund. Ohne Titel-Dublettenprüfung, `erzwingen` wird ignoriert |
| Bild mit Nachweis | `POST /api/agent/bild?von=<name>` mit `Bearer $RADAR_AGENT_TOKEN`: höchstens fünf Bildvorschläge je Aufruf (`story_id`, `weg` commons oder quelle, `seite_url`, optional `bild_url`, `alt`); der Radar prüft Lizenz bzw. Bildquellen-Register (`[[bildquellen]]` in `sources.toml`), holt das Bild selbst und setzt es am wartenden Entwurf. Weg `symbolbild`: ein KI-Symbolbild, das die Sitzung selbst erzeugt hat (`story_id`, `weg` symbolbild, `bild_base64` JPEG/PNG/WebP bis 8 MB, `alt`, `prompt`, `werkzeug`; Aufruf bis 12 MiB); gleiche Regeln wie die KI-Stufe: nur mit `BILD_KI_FREIGABE`, nie bei heiklen Themen (Story sensibel, Gate-Liste, Liste heikler Themen des Social-Regelwerks, dazu englische und tamilische Kernbegriffe; geprüft werden Titel, Teaser, Rubrik, Prompt und Alt-Text), höchstens `RADAR_KI_BILDER_JE_ARTIKEL` je Story und `RADAR_KI_BILDER_TAG` je Tag, nie über ein Bild mit Lizenz (nur Bildkarte, KI- oder Poolbild wird ersetzt); noch offen: keine Sperre für Berichte über eine bestimmte Person; Nachweis „Symbolbild: KI-generiert · Tamil.de“, Lizenz-Datensatz Herkunft `ki` (Kürzel `ki-symbolbild`, Umfang website,social), Prompt und Werkzeug im Protokoll. Die Export-Mappe sagt je Story im Feld `bild`, ob ein Symbolbild erlaubt ist. Größere Mengen: `python -m news_radar agent bild --datei <json>` im Container |

### App „tamil-web“ – Website (WordPress)

| | |
|---|---|
| UUID | `exmew1h1b2tzc0csay3dzr2g` (angelegt am 11.11.2026; Projekt und Server wie der Radar) |
| Domain | `https://tamil-web.167.233.76.202.sslip.io` (Vorschau-Adresse und Testsystem nach §9 des Vertrags, bis die Domain tamil.de umgeschaltet wird, Tor B3) |
| Build | `wordpress/Dockerfile`, Build-Kontext Repo-Root, Port 80, Healthcheck `/wp-login.php` (Start 90 s, alle 10 s, 15 Versuche: der erste Start richtet WordPress ein) |
| Volumes | `…-tamil-web-uploads` → `/var/www/html/wp-content/uploads`, `…-tamil-web-database` → `/var/www/html/wp-content/database` |
| Variablen | `WP_URL_PUBLIC`, `WP_ADMIN_USER` (luis), `WP_ADMIN_PASSWORD`, `RADAR_APP_PASSWORD` (= `WP_APP_PASSWORD` im Radar), `RADAR_COCKPIT_URL`, optional `WP_ENVIRONMENT_TYPE`, `TAMIL_PROXY_ANZAHL` (zusätzliche Proxys **vor** Traefik, z. B. Cloudflare; Standard 0, hinter Traefik allein 0 lassen. Apache (`mod_remoteip`, Basis-Image und `wordpress/Dockerfile`) setzt hinter Traefik schon die Adresse des Besuchers als `REMOTE_ADDR`; jeder Wert über 0 nimmt einen Eintrag aus dem restlichen `X-Forwarded-For` und macht die Adresse fälschbar, wenn davor kein weiterer Proxy steht). Werbebuchung (F3, noch nicht gesetzt): `STRIPE_SECRET_KEY` (Test `sk_test_…`, Modus folgt aus dem Schlüssel), `STRIPE_WEBHOOK_SECRET` (`whsec_…` des Endpunkts `<domain>/wp-json/tamil-site/v1/werbung/stripe`, Ereignisse `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`, `charge.refunded`, `refund.updated`, `refund.failed`); das Plugin liest sie als Konstante oder aus der Umgebung. `MIGRATION_APP_PASSWORD` nur für die Dauer einer Übernahme setzen; ohne die Variable entfernt der nächste Start das Anwendungspasswort „migration“ |
| Start | `wordpress/docker/start.sh`: Code frisch aus dem Image, wp-config aus Variablen, Erstinstallation, Nutzer `ki-agent` mit Anwendungspasswort |
| Testsystem | Nur wenn `WP_ENVIRONMENT_TYPE` nicht `production` ist, richtet jeder Start (`wp-helfer.php testsystem`) die Seiten `production` („Live mit dir!“, Vorlage `page-production.php`, Links auf die Archivbeiträge 2420/2423/2417/2494), `einreichen` (alle Formulare, zuerst „Event einreichen“), `werben` und `verzeichnis` ein, sofern sie fehlen (Entwürfe der Upgrade-Routine mit dem Shortcode werden veröffentlicht, gepflegte Seiten bleiben unverändert). Einmalig (Merker `tamil_c_testsystem`) schaltet er die Bausteine Einreichungen, Verzeichnis und Werbebuchung ein und legt vier Beispiel-Einträge im Verzeichnis an („Beispiel: … Musterstadt“, example.org, Meta `_tamil_vz_beispiel`); Entscheidung Luis 17.11. Später im Backend Ausgeschaltetes bleibt aus. Ein Fehler hier hält den Container nicht an. **Vor dem Livegang:** `wp eval-file /opt/tamil/wp-helfer.php beispiele-entfernen` (als `www-data`) löscht die Beispiel-Einträge. Ohne Stripe-Schlüssel zeigt „Werben“ „Online-Zahlung noch nicht eingerichtet“ und Preise „auf Anfrage“ |
| Inhalt | Altbestand übernommen am 11.11.2026 mit `tools/migration.py` (532 Beiträge, 7 Seiten, 1445 Medien, 25 Weiterleitungen); Prüfliste in `docs/abnahme/2026-11-11-uebernahme.md` |
| Anmeldung | `/wp-login.php`, Benutzer aus `WP_ADMIN_USER`; das Passwort liest Luis in Coolify bei den Variablen der App nach |
| Suchmaschinen | Solange `WP_ENVIRONMENT_TYPE` nicht `production` ist (Standard im Container: `staging`), sperrt das Plugin `tamil-site` die Website für Suchmaschinen (noindex, `robots.txt` mit `Disallow: /`, keine Sitemap). **Beim Livegang (Tor B3) `WP_ENVIRONMENT_TYPE=production` setzen**, sonst bleibt tamil.de unsichtbar |

## Deploy

1. Lokal fertig nach `CLAUDE.md` („Fertig heißt“), Push auf den Branch.
2. `python tools/coolify.py deploy <uuid>` startet den Deploy und wartet bis `finished` oder `failed`, zeigt die
   letzten Log-Zeilen.
3. Prüfen: Radar `curl -fsS https://tamil.hk-growthoperator.de/gesund`; Website `curl -fsSI <domain>/`.
4. Nach einem Theme-Update mit neuen Bildgrößen (zuletzt `tamil-320`/`tamil-640`, Theme 3.1): einmalig
   `wp media regenerate --only-missing --yes` als `www-data` im Container, damit der Bestand die kleinen Größen für
   srcset bekommt (neue Uploads haben sie automatisch, verkleinert als WebP). Läuft lange; nicht nötig für die
   Funktion, nur für das Tempo.
5. Bei Fehler: Logs lesen, beheben, erneut. **Rollback:** in Coolify den letzten grünen Deploy erneut ausrollen
   (Deployments → Redeploy) oder den fehlerhaften Commit per PR zurücknehmen.

## Variablen setzen (Stolperfallen)

- `PATCH /applications/{uuid}/envs/bulk` mit `is_buildtime: false`, `is_runtime: true`, `is_literal: false`.
  Buildtime-Variablen landen sonst im Image.
- Werte nie aus `real_value` zurückschreiben: Der ist schon gequotet, das führte zu doppelten Anführungszeichen und
  einem `.env`-Parse-Fehler.
- Zufallswerte (Passwörter, Tokens) erzeugt das Werkzeug selbst und gibt sie nie aus. Luis liest sie in Coolify nach.
- Ohne `curl` im Image rollt Coolify jeden Deploy über den Healthcheck zurück.

## Wächter und Störungen

- `python -m news_radar waechter status` zeigt alle offenen Probleme; der Dienst prüft alle 10 Minuten. Dieselbe Liste
  steht oben im Cockpit und in `/api/bericht`.
- Alarm aufs Handy oder in einen Chat: `NOTIFY_WEBHOOK_URL` setzen. Ohne die Variable steht der Alarm nur im Cockpit.
- „Stillstand“ heißt: Es entstehen oder erscheinen keine Beiträge (Schlüssel fehlt, Guthaben leer, Suche steht, Budget
  verbraucht). Jede Meldung nennt den Handgriff; ist das Problem weg, kommt eine Entwarnung.
- Anbieter der KI gestört: Der Radar pausiert nur die bezahlten Schritte und versucht es von selbst wieder. Nichts
  neu starten, keine Story geht verloren. Lehnt der Anbieter drei Anfragen hintereinander als fehlerhaft ab, pausiert
  der Radar ebenfalls: Dann passt meist die Version der Schnittstelle nicht (`anthropic` in `requirements.txt`).
- Website nicht erreichbar: Freigegebene Beiträge bleiben freigegeben und gehen beim nächsten Lauf hinaus.
- Datenbank: Migrationen 19 bis 22 laufen beim Start von selbst. Letzter Stand davor: die Sicherung von 03:00.

## Suche und Tempo

- GDELT fragt höchstens alle 15 Minuten. Antwortet der Dienst nicht, steht das unter **Quellen**; die übrigen Quellen
  laufen weiter. Abschalten: `enabled = false` am Eintrag in `sources.toml`.
- „Artikel gelesen“ in der Laufnotiz: Treffer, deren Überschrift kein Stichwort nennt. Gemerkt in der Tabelle
  `fundstellen`, Einträge älter als 14 Tage löscht der Scan.
- Mehr Beiträge zugleich: `RADAR_PARALLEL_JOBS` (Standard 3). Die Tagesgrenze bleibt `RADAR_ENTWUERFE_TAG`.
- `RADAR_VERLAGE_ALLEIN` (Standard aus): `an` lässt einen Bericht der öffentlich-rechtlichen Sender allein als Beleg
  gelten, `zeitungen` zusätzlich den ganz gelesenen Artikel einer Regionalzeitung aus `[verlage]` in `sources.toml`,
  nie bei heiklen Themen (Politik, Gericht, Gesundheit, Tod, Kinder). Nur nach Ja von Luis.
- Zeit vom Fund zum fertigen Entwurf: Cockpit → **Kosten**.

## Sicherung und Wiederherstellung

- Radar: täglich 03:00 `python -m news_radar sicherung erstellen --ziel /app/data/backup`; wiederherstellen per
  „Execute command“: im Cockpit den Stopp-Schalter „alles“ setzen, `python -m news_radar sicherung wiederherstellen
  <YYYY-MM-DD>` (prüft Integrität vorher; ohne Datum nennt der Befehl die vorhandenen Stände), danach die App neu
  starten. Der bisherige Stand bleibt als `radar.sqlite.vor-restore-<Zeit>` liegen.
- Aufbewahrt werden 14 Stände der Datenbank und 3 Bildarchive; fehlt zum Stand ein Bildarchiv, nimmt die
  Wiederherstellung das nächste spätere. Alles liegt auf demselben Volume wie das Original.
- Kopie außerhalb des Servers: `SICHERUNG_S3_URL` (`https://<endpunkt>/<bucket>`, privater Bucket bei einem
  S3-Anbieter in der EU, zum Beispiel Hetzner Object Storage), `SICHERUNG_S3_ID`, `SICHERUNG_S3_GEHEIMNIS`, wahlweise
  `SICHERUNG_S3_REGION`. Dann lädt der Dienst täglich 03:20 die geprüfte Datenbank hoch, montags auch die Bilder. Elf
  feste Plätze werden reihum überschrieben, nichts ist älter als fünf Wochen. Stände zeigen:
  `python -m news_radar sicherung ausgelagert`. Neuer Server: `sicherung holen`, dann wie oben `wiederherstellen`.
- Website: beide Volumes in Coolify sichern (Backups der Persistent Storages).
- systemd-Variante (HK-Server, nur Alternative): `deploy/install.sh`, `deploy/restore.sh`.

## Kosten

Radar-Budget im Pilot: 2 $ pro Tag und 2 $ pro Monat, harter Stopp für neue bezahlte Jobs, Freigabe läuft weiter.
Stand: `/gesund` oder `/api/bericht` → `budget`.
