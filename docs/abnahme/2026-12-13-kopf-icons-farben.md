# 13.12.2026: Kopf am Handy, Social-Icons im Fuß, letzte Weinrot-Werte (Theme 4.2.1 bis 4.3.0, Plugin 1.2.1)

- **Auftrag (Luis, 13.12.2026, im Chat):** „Der Header ist immer noch weiß, nicht rot.“ „Du sollst alles direkt auf
  Main mergen, nicht vorher rumpoppeln.“ „Arbeite bis 19:00 an der Webseite … du planst, gibst frei, machst alles.“
- **Ausgeliefert** jeweils über Testzweig, `main` (Website-Pfade) und Redeploy von „tamil-web“ in Coolify:
  - **4.2.1:** Überfahren (weiß, Tamil Dots, rote Schrift) nur mit Maus/Trackpad; am Handy bleibt eine angetippte Rubrik
    nicht mehr weiß stehen. Gilt auch für die Social-Icons im Kopf.
  - **4.3.0:** Social-Icons auch im Fuß unter „Folgen“ (runder Knopf, Tamil-Rot auf Weiß).
  - **Plugin `tamil-site` 1.2.1:** Cookie-Hinweis, Formularfehler, Skizzen auf „Werben“ und Symbolbild-Grund im
    Verzeichnis ohne Weinrot; der Farbtest prüft jetzt auch das Plugin.

## Gemessen (live, Testsystem, 13.12. nach 16:02 UTC)

| Prüfung | Ergebnis |
|---|---|
| `kantenlinie.mjs` | 63 Blöcke, 0 Abweichungen |
| `ueberdeckung.mjs` | keine Überdeckung |
| `kopfmasse.mjs` | keine Verstöße (einmal 1 Verstoß, in zwei Wiederholungen nicht nachstellbar) |
| `shots.mjs` 390/820/1280 | Start, Nachrichten, Events, Werben: 0 Fehler |
| Kopf (iPhone 13 nachgestellt) | nach Antippen und Zurück rot mit weißer Schrift |
| Kopf (Desktop) | Ruhe rot; Überfahren weiß mit Punkten, Schrift Tamil-Rot |
| Fuß | WhatsApp-Kanal und Instagram mit Icon |
| `tests/wp` lokal | 323 bestanden, 2 übersprungen, 5 rot (unten) |

## Nicht geprüft

- Echtes iPhone mit Safari (kein WebKit in der Sitzung), echte Touch-Geräte.

## Bekannt offen

- 5 rote Tests in `tests/wp/test_startseiten_proben.py`: betreffen nur die verborgenen Startseiten-Proben
  (`?probe=…`, Schalter aus). Ursache liegt in den Testdaten (Stadtauswahl, „Heute wichtig“ braucht einen Beitrag von
  heute; der neueste Beitrag ist vom 13.11.), nicht in der ausgelieferten Startseite.
- Facebook-Adresse und WhatsApp-Gruppen-Links fehlen noch (Icon erscheint, sobald die Adresse hinterlegt ist).
- Luis nannte „manche Dinge sind noch nicht da“ ohne Beispiel; nachgefragt.

## Stand der Abnahme

**Offen** bis zur Rückmeldung von Luis.
