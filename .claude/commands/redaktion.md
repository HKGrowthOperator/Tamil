---
description: Tageslauf der Redaktion über Claude Code – Storys schreiben, Bilder setzen, Freigabe und Social-Pakete prüfen. Ersetzt die Modell-API, bis die Schlüssel gesetzt sind.
argument-hint: "[limit, Standard 5]"
allowed-tools: Agent, Read, Bash(python tools/radar_bericht.py*), Bash(curl -fsS*)
---

# /redaktion [limit]

Solange `ANTHROPIC_API_KEY` im Radar fehlt, ist diese Sitzung die Redaktion: Sie schreibt im Agent-Modus mit denselben
Gates wie der Worker. Mit Schlüssel macht der Radar dasselbe selbst; dieser Befehl dient dann nur noch der Kontrolle.
Ablauf und Umschalten: `docs/automatik-kette.md`.

## Ausführungsvertrag

- Tokens nie ausgeben; nur Variablennamen (`RADAR_AGENT_TOKEN`, `RADAR_LESE_TOKEN`) oder eine Datei mit Rechten 600.
- Schreiben macht der `redakteur` (Skill `radar-research`), nicht die Hauptsitzung.
- Freigegeben wird nur im Cockpit von einem Menschen. Diese Sitzung gibt nichts frei und postet nichts.

## Schritte

1. **Stand:** `python tools/radar_bericht.py`: offene Storys, Budget, Stopp-Schalter, Entwürfe „neu“, Social-Stand.
   Ist der Radar gestoppt oder hat keine offenen Storys, das melden und bei Schritt 4 weitermachen.
2. **Schreiben:** `redakteur` mit Limit (Standard 5) beauftragen: Mappe holen (`GET /api/agent/export`), je Story
   Claims mit Fundstelle, Beitrag mit Belegen, bei Terminen alle Felder aus `termin.felder`, oder begründet
   verwerfen; `POST /api/agent/import`.
3. **Bilder:** Für jeden neuen Entwurf ohne eigenes Foto (Feld `bild` der Mappe):
   - zuerst ein echtes Foto mit Lizenz suchen, `POST /api/agent/bild` mit `weg: commons` oder `weg: quelle`;
   - sonst, nur wenn die Mappe `symbolbild_erlaubt` meldet, ein Symbolbild erzeugen und mit `weg: symbolbild`
     einreichen (keine realen Personen, kein heikles Thema; der Radar prüft und kennzeichnet);
   - sonst ohne Bild lassen (die Website zeigt ein Poolbild, Social die Bildkarte).
4. **Nachher:** `python tools/radar_bericht.py` erneut, mit dem Bericht des Redakteurs abgleichen.
5. **Bericht an Luis:** Tabelle Story · Ergebnis · Titel oder Grund · Bild (Herkunft) · Hinweise. Dazu: was im
   Cockpit auf Freigabe wartet und was unter `/social` von Hand zu posten ist (WhatsApp-Pakete, „von Hand
   entscheiden“).
