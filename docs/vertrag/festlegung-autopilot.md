# Festlegung Autopilot: Veröffentlichen ohne Einzelfreigabe

Stand: **Ja von Luis am 18.12.2026 mit allen Vorschlägen** (`docs/abnahme/2026-12-18-autopilot.md`); Zustimmung von KBS steht aus.
**28.12.2026:** Auf dem Testsystem darf er vorher laufen (`docs/abnahme/2026-12-28-autopilot-testsystem.md`); tamil.de ist im Code gesperrt.
**01.01.2027:** Nur auf dem Testsystem gilt A1/A2 weiter gefasst (Kinolisten, kleine Lücken), abschaltbar mit
`RADAR_AUTOPILOT_UMFANG=eng`. Das ist eine Wahl der Projektkoordination, kein Ja von Luis oder KBS
(`docs/entscheidungen.md`). Auf tamil.de gelten die Regeln unten unverändert.
Anlass: Luis am 18.12.2026 im Backend-Chat: Die Beiträge schreibt dauerhaft der Radar selbst über die API, und zwischen
KI-Text und Veröffentlichung steht kein Mensch mehr („alles automatisch“); Instagram und Facebook automatisch, WhatsApp
per Tipp. **Ändert:** A3 Nr. 4 der Übergabe („Freigabe bleibt Handarbeit“) und den Ablauf „Freigabe im Cockpit“.

## Rahmen aus dem Vertrag

§8 Abs. 1: Automatisch läuft nur, was in freigegebenen, dokumentierten Regeln liegt; **Sicherheits-, Fehler- und
Ausnahmefälle gehen in eine manuelle Prüfstufe**; alles wird protokolliert. „Alles automatisch“ heißt deshalb: Was jede
Prüfung besteht, geht ohne Einzelfreigabe hinaus. Was eine Prüfung nicht besteht oder unklar ist, wartet im Cockpit.
Für Inhalte ist KBS verantwortlich (§8 Abs. 3). Deshalb braucht der Autopilot zusätzlich das Ja von KBS, über Luis.

## Was gebaut wird

1. **Funktionsschalter `RADAR_AUTOPILOT`** (Standard aus). Mit `an` gibt der Radar Entwürfe selbst frei, die alle
   Regeln unten erfüllen. Der Publisher veröffentlicht sie beim nächsten Lauf wie eine Freigabe im Cockpit. Danach folgt
   Social nach seinem Regelwerk (Fassung 1 oder 2).
2. **Wartezeit vor der Website** (Vorschlag 30 Minuten): Der Entwurf steht im Cockpit als „geht um HH:MM automatisch
   raus“. In dieser Zeit lässt er sich ändern, zurückstellen oder stoppen.
3. **Stopp-Schalter „autopilot“**: hält nur die Selbst-Freigabe an. Der Stopp „website“ und der globale Stopp wirken
   wie bisher.
4. **Protokoll** je Selbst-Freigabe: Agent, Regelfassung, welche Prüfungen bestanden wurden.
5. **Rückruf**: Ein veröffentlichter Beitrag lässt sich im Cockpit mit einem Klick auf „Entwurf“ zurücksetzen
   (WordPress-Status über das Plugin `tamil-radar`), mit Protokoll.
6. **Tagesbericht** (Digest): was der Autopilot veröffentlicht hat und was warum im Cockpit wartet.

## Regeln: wann der Radar selbst freigibt (Vorschlag)

| Nr. | Regel |
|---|---|
| A1 | Der Entwurf kommt aus der Redaktion v2 mit allen Gates: Kernaussagen aus bestätigten Claims, Belege je Absatz, Faktencheck, zweite KI-Prüfung ohne offene P1/P2-Befunde |
| A2 | Keine offenen Hinweise am Entwurf (z. B. „Termin-Angaben fehlen“, „Quelle widerspricht“, ungedeckte Sätze gestrichen); SEO- und Längenhinweise sind nur Information (Luis, 18.12.) |
| A3 | Kein heikles Thema (Politik, Justiz, Unglück, Tod, Medizin, Asyl, Polizei, Krieg, Personen der Politik), dieselbe Liste wie Gate und Social-Regelwerk |
| A4 | Bild mit vollständigem Lizenz-Datensatz, sonst die Titelkarte oder kein Bild; KI-Bilder nur gekennzeichnet |
| A5 | Termine nur mit Datum in der Zukunft; Kino nur mit Spieltagen ab heute |
| A6 | Höchstens N Selbst-Freigaben am Tag (Vorschlag 10), nicht zwischen 23 und 6 Uhr |
| A7 | Budget nicht im Stopp, kein Stopp-Schalter aktiv |

Alles, was eine Regel verletzt, steht im Cockpit unter „wartet auf Freigabe“ mit dem Grund. Das ist die manuelle
Prüfstufe nach §8.

## Offen für Luis (mit Vorschlag)

1. Wartezeit vor der Website: **30 Minuten**, oder sofort?
2. Höchstzahl am Tag: **10**?
3. Heikle Themen (A3): **immer von Hand** (Vorschlag, auch wegen §8), oder ebenfalls automatisch?
4. Rubrik „Nachrichten“: automatisch wie die übrigen, wenn A1 bis A7 erfüllt sind?
5. Wer bei KBS stimmt dem Autopilot zu? Die Zustimmung kommt über Luis und wird in `docs/abnahme/` festgehalten.

## Voraussetzungen für den Echtbetrieb

`ANTHROPIC_API_KEY` (Tor B1, Konto von KBS), Ja zu dieser Festlegung von Luis und KBS, Auftragsverarbeitung und
Rechtstexte. Bis dahin: gebaut und getestet, Schalter aus.
