# Instagram-Zugang für die Reels-Bibliothek

Die Website liest die Reels und Beiträge von `@tamil_de` über Metas offizielle Schnittstelle. Dafür braucht sie einmal
einen Zugang. Menüs bei Meta heißen gelegentlich anders; gemeint ist jeweils der beschriebene Schritt.

## Bei Meta (macht, wer das Instagram-Konto verwaltet, in der Regel KBS)

1. **Instagram auf Business oder Creator stellen:** Instagram-App → Einstellungen → Kontotyp und Tools → Zu professionellem
   Konto wechseln.
2. **Mit der Facebook-Seite von Tamil.de verbinden:** Facebook-Seite → Einstellungen → Verknüpfte Konten → Instagram.
3. **Business-Portfolio:** business.facebook.com; Facebook-Seite und Instagram-Konto müssen darin liegen.
4. **App anlegen:** developers.facebook.com → Meine Apps → App erstellen, dem Business-Portfolio zuordnen. Eine App-Prüfung
   durch Meta ist für das eigene Konto nicht nötig.
5. **Systembenutzer anlegen:** Business-Einstellungen → Nutzer → Systembenutzer → hinzufügen; Facebook-Seite,
   Instagram-Konto und App zuweisen.
6. **Token erzeugen:** beim Systembenutzer „Token generieren“, die App wählen, Ablauf „nie“, Rechte `instagram_basic`,
   `pages_show_list`, `pages_read_engagement`. Mehr braucht die Website nicht, sie liest nur.
7. **Instagram-Kontonummer:** Business-Einstellungen → Konten → Instagram-Konten → das Konto öffnen; gebraucht wird die Nummer
   des Business-Kontos (beginnt meist mit 1784), nicht der Name.

## In Coolify (App „tamil-web“ → Environment Variables)

| Name | Wert |
|---|---|
| `META_IG_USER_ID` | die Kontonummer aus Schritt 7 |
| `META_ZUGANG` | der Token aus Schritt 6 |

Danach einmal „Redeploy“. Den Token nie per Chat, Mail oder ins Repo.

## In WordPress

Einstellungen → Tamil.de Website → Funktionen: „Instagram-Bibliothek (Reels)“ einschalten. Unter „Instagram“ im Menü steht
der Stand des Abrufs. Die ersten Reels erscheinen nach wenigen Minuten, neue danach innerhalb von etwa fünf Minuten,
sofern die Website gerade besucht wird (der Zeitplan von WordPress läuft mit den Aufrufen). Was in der Liste in den
Papierkorb kommt, bleibt weg.

## Vor dem Echtbetrieb

Die Datenschutzerklärung muss nennen, dass beim Abspielen Daten an Instagram (Meta) gehen.
