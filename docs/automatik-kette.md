# Ein Beitrag, alle Kanäle: die Automatik-Kette

Stand 14.12.2026. Ziel von Luis: Ein Beitrag geht auf der Website hinaus, und im selben Zug geht ein passender Post
nach Instagram, nach Facebook und in den WhatsApp-Kanal – jeder mit eigenem Bild und eigenem Text für die App.
Vorerst läuft die Redaktion über Claude Code (Agent-Modus); umgeschaltet wird, indem die Zugänge gesetzt werden.
Am Code ändert sich dafür nichts.

## Die Kette

```
Quellen ─► Scan (alle 3 Min.) ─► Story ─► Recherche + Text + Prüfung + Bild ─► Entwurf im Cockpit
                                            │ heute: Claude Code (/redaktion, Agent-Modus)
                                            │ später: Worker mit ANTHROPIC_API_KEY (gleiche Gates)
                                                                              │
                                          ★ Freigabe im Cockpit (Mensch, einziger Handgriff)
                                            oder, mit RADAR_AUTOPILOT=an: Autopilot (A1–A7, 30 Min. Wartezeit)
                                                                              ▼
Website-Beitrag (publisher.py → tamil-radar, sofort beim nächsten Lauf)
   │  social lauf alle 3 Min. erkennt den neuen Beitrag
   ▼
Regelwerk R1–R9 ─► Post-Paket je Kanal ─► 10 Min. Karenz (ändern/stoppen im Cockpit)
   ├─► Instagram: Feed 1080 × 1350, Text mit Hashtags („Link in der Bio“)        automatisch
   ├─► Facebook: eigenes Bild und eigener Text mit anklickbarem Link             automatisch
   └─► WhatsApp-Kanal: Bild 1080 × 1080, kurzer Text mit Link                    Paket, Posten von Hand
```

Was nicht in die Regeln passt (heikles Thema, kein Bildrecht, Ruhezeit 22–7 Uhr, mehr als sechs am Tag, Überschrift
zu lang), wartet im Cockpit unter „von Hand entscheiden“. Stopp-Schalter je Kanal und global wirken sofort.

## Mit Autopilot: die Kette ohne den Handgriff

Festlegung `docs/vertrag/festlegung-autopilot.md` (Ja von Luis 18.12.2026, Zustimmung von KBS steht aus). Mit
`RADAR_AUTOPILOT=an` entfällt die Freigabe im Cockpit für Entwürfe, die jede Regel erfüllen:

```
Entwurf im Cockpit (Status „neu“)
   │  autopilot lauf alle 3 Min.: Regeln A1–A7
   ├─ verletzt ─► „wartet auf Freigabe: <Grund>“ – Freigabe von Hand wie bisher (manuelle Prüfstufe, §8)
   └─ erfüllt ─► „geht um HH:MM automatisch raus“ (Wartezeit 30 Min., Ruhezeit 23–6 Uhr verschiebt auf 6 Uhr)
                    │  in der Wartezeit: ändern, zurückstellen, ablehnen oder „Autopilot anhalten“ → bleibt beim Menschen
                    ▼  nach Ablauf: A1–A7 erneut, Stopp „autopilot“ und „website“ unmittelbar davor
               Freigabe von „autopilot“ (derselbe Weg wie im Cockpit, Protokoll mit Regelfassung und A1–A7)
                    ▼
Website-Beitrag (publisher.py) ─► Social nach Regelwerk wie oben
```

| Regel | Prüft |
|---|---|
| A1 | Redaktion v2: Story fertig, Kernaussagen aus bestätigten Claims, Fassung „pruefung“ der zweiten KI ohne offene P1/P2, Vermerk der zweiten KI am Entwurf |
| A2 | keine offenen Hinweise (nur Vermerke der Prüfung, P3- und behobene Befunde, Agent-Modus, interne Links gelten als erledigt) |
| A3 | kein heikles Thema: Story sensibel, Liste des Gates, Liste des Social-Regelwerks, englische und tamilische Begriffe, Rubrik – immer von Hand |
| A4 | Bild mit vollständigem Lizenz-Datensatz, Titelkarte oder kein Bild; KI-Bild nur mit Kennzeichnung; Bild der Quelle ohne schriftliche Erlaubnis gibt ein Mensch frei, auch auf dem Testsystem (Ausnahme dort nur mit `RADAR_FOTOS_VERANSTALTER=an`, Standard aus) |
| A5 | Termine mit Datum in der Zukunft; Kino nur mit Spieltagen ab heute |
| A6 | höchstens `RADAR_AUTOPILOT_TAG` (10) am Tag; nicht 23–6 Uhr |
| A7 | Budget nicht im Stopp, kein Stopp-Schalter „autopilot“, „website“ oder „alles“ |

Rückruf: Im Cockpit setzt „Zurückziehen“ einen veröffentlichten Beitrag über das Plugin `tamil-radar` in WordPress
auf „Entwurf“ (Stopp „website“ geprüft, Protokoll). Social-Beiträge dazu, die noch nicht hinausgegangen sind
(Karenz, geplant, pausiert, von Hand, WhatsApp-Entwurf), stoppt er mit Grund „Beitrag zurückgezogen“; schon
veröffentlichte bleiben stehen, das Cockpit sagt das. Ruhte der Autopilot länger als zwei Takte (Schalter aus, Dienst
stand) oder war ein Stopp gesetzt, beginnt die Wartezeit neu. Der Digest
nennt, was der Autopilot freigegeben hat und was warum wartet; `/bereit` zeigt den Eintrag „Autopilot“.

## Bild und Text je App

| Kanal | Bild | Text | Weg |
|---|---|---|---|
| Website | Beitragsbild mit vollständigem Nachweis (Foto, sonst Symbolbild mit Kennzeichnung, sonst Titelkarte) | Beitrag mit Belegen | `publisher.py` |
| Instagram | Feed 1080 × 1350; Story 1080 × 1920 und Karussell nur im Paket (nie automatisch, Regelwerk) | Titel, Vorspann, „Link in der Bio“, Hashtags der Rubrik | Graph API, Content Publishing |
| Facebook | Querbild 1200 × 630 (ab Fassung 2, Schlüssel `facebook_bild = "quer"`); in Fassung 1 dasselbe Feed-Bild | eigener Text, Link anklickbar, höchstens drei Hashtags (`facebook_text = "eigen"`) | Graph API, Foto der Seite |
| WhatsApp-Kanal | 1080 × 1080 | *Titel* fett, ein bis zwei Sätze, Link | Paket im Cockpit („Kopieren“, „Bild sichern“) |

Profilbilder und App-Icons aller Kanäle kommen aus einer Quelle, dem Favicon der Website („t.“ auf Tamil-Rot):
`python tools/marke_kit.py` legt sie mit den Maßen je App ab.

## WhatsApp: warum dort von Hand gepostet wird

Meta bietet für WhatsApp-Kanäle keine Schnittstelle zum Veröffentlichen (Entscheidung 13.11.2026). Inoffizielle
Dienste sind ausgeschlossen (Vertrag §3 Abs. 3, Festlegung F4). Der Radar baut deshalb je Beitrag das fertige Paket,
und jemand postet es mit zwei Klicks. Am Handy geht es mit einem Tipp: „Teilen“ im Cockpit (/social) öffnet das Teilen-Menü des Geräts mit
Bild und Text (Web Share API), die Redaktion wählt WhatsApp und postet selbst; danach bietet das Cockpit „als
gepostet markieren“ an, markiert aber nie von allein (dasselbe für Instagram-Story und Karussell, Text in der
Zwischenablage). Wo der Browser keine Bilder teilen kann, bleiben „Kopieren“ und „Bild sichern“. Der Weg ist als austauschbarer Transport gebaut (`WhatsAppTransport`): Bietet
Meta eine offizielle Schnittstelle an, wird sie dort eingesteckt, und der Kanal läuft wie Instagram.

Eine Rundsendung über die WhatsApp Business Cloud API an einzelne Abonnenten wäre etwas anderes als der Kanal. Sie
braucht Einwilligungen, freigegebene Vorlagen und kostet je Nachricht. Sie fiele unter „kein Newsletter“ und bräuchte
eine eigene Festlegung. Sie ist nicht gebaut.

## Was zum Umschalten fehlt (alles bei KBS bzw. Luis)

Was gerade fehlt, sagt der Radar selbst: `python -m news_radar bereit` (`--json` für Maschinen), im Cockpit die
Seite `/bereit` (Navigation „Bereitschaft“, alle Angemeldeten) und in `/api/bericht` der Schlüssel `bereit`
(`tools/radar_bericht.py` zeigt eine Zeile je Automation). Je Automation steht dort **läuft**, **bereit, aber aus**
(nur ein Funktions- oder Stopp-Schalter ist aus) oder **fehlt etwas** mit den Namen der Variablen, Freigaben und
Tore – nie Werte. Die Bedingungen kommen aus demselben Code, den der Dienst nutzt (`dienst.plan()`, `Settings`,
Social-Konfiguration und Regelwerk, Stopp-Schalter, Budget); die Tabelle hier ist nur die Übersicht.

| Schritt | Wer | Was dann läuft | Variable (nur Namen) |
|---|---|---|---|
| Anthropic-Konto (Tor B1) | KBS, Luis trägt ein | Recherche, Text, Prüfung im Radar selbst statt über Claude Code | `ANTHROPIC_API_KEY` |
| KI-Symbolbilder freigeben | Luis (Eintrag im Entscheidungslog) | Symbolbilder überhaupt; heute reicht Claude Code sie ein (`weg: symbolbild`), der Radar prüft heikle Themen (deutsch, englisch, tamilisch) und kennzeichnet | `BILD_KI_FREIGABE` |
| Bild-KI im Radar (optional) | KBS | Symbolbilder ohne Claude Code | `GEMINI_API_KEY` |
| Meta-Konten und App | KBS | Instagram und Facebook live | `META_ZUGANG`, `META_IG_USER_ID`, `META_PAGE_ID` |
| WhatsApp-Kanal | KBS | Link im Paket | `WHATSAPP_KANAL_URL` |
| Freigabe Regelwerk | KBS, einmalig | Fassung gilt für den Echtbetrieb | Eintrag in `docs/regeln-social.md` |
| Auftragsverarbeitung, Rechtstexte | KBS, Luis | neue Funktionen im Echtbetrieb an | `RADAR_SOCIAL=an`, `RADAR_SOCIAL_LIVE=an` |
| Zustimmung zum Autopilot | KBS über Luis (Eintrag in `docs/abnahme/`) | Selbst-Freigabe ohne Handgriff | `RADAR_AUTOPILOT=an` (optional `RADAR_AUTOPILOT_WARTEN_MIN`, `RADAR_AUTOPILOT_TAG`) |

Reihenfolge beim Umschalten: Variablen setzen → Neustart → Cockpit „Social“ zeigt „live“ → ein Testbeitrag nach den
Tests T1–T3 aus `docs/vertrag/festlegung-social.md` → Abnahme festhalten.

## Vorschlag Fassung 2 des Regelwerks (für Luis, danach einmalig KBS)

Fassung 1 bleibt gültig, bis Luis und KBS Fassung 2 freigeben. Vorgeschlagen:

1. **Facebook eigenes Querbild** 1200 × 630 statt des Instagram-Hochformats (`facebook_bild = "quer"`).
2. **Facebook eigener Text** mit anklickbarem Link oben und höchstens drei Hashtags (`facebook_text = "eigen"`).
3. Ablauf Schritt 3 neu beschreiben: Das Bild ist die Feed-Karte nach `design/social` (Foto oben, Überschrift auf
   Tamil-Rot, Wortmarke, Nachweis), nicht mehr „Foto mit schmaler Logo-Leiste“.
4. Unverändert: Storys, Karussells, Reels gehen nie automatisch; WhatsApp bleibt Paket.

Entschieden (Festlegung Autopilot, 18.12.2026): Die Freigabe im Cockpit entfällt mit `RADAR_AUTOPILOT=an` für alle
Rubriken, auch „Nachrichten“, sobald A1–A7 erfüllt sind; heikle Themen bleiben immer von Hand.
