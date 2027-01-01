# Neustart Frontend, 8.12.2026: Theme 4.1.0 (Tamil-Rot, roter Kopf, Hero, Magazin-Raster)

- **Auftrag (Luis, 8.12.2026, im Chat, sinngemäß festgehalten):** Das Frontend soll eigenständig aussehen und der
  heutigen Seite nicht mehr ähneln. Im Einzelnen: Hero sitzt nicht, Anordnung gefällt nicht, der weiße Kopf gefällt
  nicht, das Weinrot muss raus (auch aus dem Logo), zurück zum normalen Tamil-Rot („weil der Kunde das so will“). Der
  Hero soll ein Bild über die ganze Breite sein, das von selbst zur Seite weiterwischt, ohne Pfeile. Die Tamil Dots
  bleiben.
- **Antworten von Luis auf die Rückfragen (8.12.):**
  - **Kopf:** Tamil-Rot, Logo weiß.
  - **Hero-Text:** eigene Fläche unter dem Bild, nichts liegt auf dem Foto.
  - **Anordnung:** ohne fremde Vorlage, eigenes Magazin-Raster.
- **Gemessen:** Tamil-Rot der heutigen tamil.de ist `#B52224` (Weiß darauf 6,6 : 1). Das gelieferte Logo war weinrot,
  „.de“ dunkelgrau.

## Aufgehobene Festlegungen

| Festlegung | vom | jetzt |
|---|---|---|
| Markenfarben Titan Red `#660000` und Impact Red `#B30000` (dazu `#520000`) | 19.11.2026 | einzige Markenfarbe Tamil-Rot `#B52224`, dazu Schwarz und Weiß |
| „Logo genau so übernommen“, nicht umgefärbt | 20.11.2026 (Zuschnitt 3.12.) | dieselbe Wortmarke, umgefärbt: Tamil-Rot und Weiß; Form unverändert |
| weißer Kopf A „Groß und ruhig“ | 3.12.2026 | roter Kopf mit weißer Wortmarke, darunter die schwarze Zeile „Neu“ |
| Wow-Aufmacher | 3.17.0 | entfernt, der Hero ersetzt ihn |
| Bilderpflicht ohne Ausnahme auf der Startseite | 17.11.2026 | bleibt, mit einer benannten Ausnahme: Liste „Neueste“ ohne Bilder |

## Was gebaut wurde

Einzelheiten und Begründungen: `docs/entscheidungen.md` (08.12.2026). Kurz: Farben und Wortmarke, roter Kopf, Hero
(`template-parts/home/hero.php`, `assets/js/hero.js`), Top-Meldungen mit Liste „Neueste“, „Diese Woche“ als schwarzes
Band, Rubrikblöcke im Wechsel, Version 4.1.0. Alle anderen Seitentypen und die Startseiten-Proben sind nur umgefärbt.

## Stand der Abnahme

**Offen.** Luis hat den Stand noch nicht gesehen. `main` bleibt auf 3.18.0, bis er ihn gesehen hat. Messwerte der
Prüfungen stehen im Bericht der Sitzung und werden hier nachgetragen, sobald der Stand auf dem Testsystem liegt.

**Nachtrag 13.12.2026 (historisch):** Seit 11.12. geht die Website nach jedem geprüften Schritt direkt auf `main`
(Anweisung Luis); Weiterentwicklung und Messwerte: `2026-12-13-kopf-icons-farben.md`.

## Bekannt offen

- Cockpit, Social-Vorlagen und Fallbackfarben im Plugin `tamil-site` zeigen noch Weinrot (Backend: Nick).
- Kommentare in Theme-Dateien und weite Teile von `DESIGN.md` nennen noch „Titan“ und „Impact“; gemeint ist dort jetzt
  Tamil-Rot bzw. Schwarz. Die Werte selbst kommen nicht mehr vor.
- Das Datum steht am Desktop in der schwarzen Zeile „Neu“, nicht in der roten Zeile (kein Platz, siehe Entscheidungslog).
