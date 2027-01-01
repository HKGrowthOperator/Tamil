# Bilder der Eigenanzeigen (Plugin tamil-site)

Standardbilder der Eigenanzeigen (`includes/ads.php`, `tamil_site_eigenanzeige_standardbilder()`). Je Bild eine Datei in
höchstens 1200 px Breite und eine in 600 px (WebP, ohne Metadaten). In den Einstellungen (Einstellungen → Tamil.de
Website → Bilder der Eigenanzeigen) lässt sich jedes durch ein Bild aus der Mediathek ersetzen. Der Nachweis steht im
Fuß der Seite („Bildnachweise dieser Seite“), ohne das Theme Tamil.de klein im Banner.

Fremde Bilder nur von Wikimedia Commons mit CC0, CC BY oder CC BY-SA; geladen am 17.11.2026 über die Commons-API
(Vorschaubild 1280 px), verkleinert, nicht bearbeitet.

| Datei | Anzeige | Motiv | Urheber | Lizenz | Dateiseite |
|---|---|---|---|---|---|
| `production.webp`, `production-600.webp` | „Live mit dir!“ (Production) | A.R. Rahman auf der Bühne | eigenes Archiv tamil.de (Medien-ID 2424 auf dem Testsystem, Beitrag „A.R.Rahman Live mit dir!“, Datei `prototyp/static/img/p9562.jpg`); Urheber unbekannt | **Rechte von KBS zu bestätigen** (`docs/vertrag/zuarbeit-kbs.md`, Nr. 14). Bis dahin Nachweis „Foto: Archiv Tamil.de“ | – |
| `event.webp`, `event-600.webp` | „Euer Fest im Kalender.“ (Termin einreichen) | Tempelfest am Sri-Kamadchi-Ampal-Tempel in Hamm: Besucher mit Schirmen vor Tempelturm und Festwagen | Rainer Halama | CC BY-SA 2.5, https://creativecommons.org/licenses/by-sa/2.5 | https://commons.wikimedia.org/wiki/File:Hamm_Tempelfest_2118.jpg |
| `werben.webp`, `werben-600.webp` | „Werben auf Tamil.de“ | Fußgängerzone Gorkistraße in Berlin-Tegel | Fridolin freudenfett | CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0 | https://commons.wikimedia.org/wiki/File:Tegel_Gorkistra%C3%9Fe_Fu%C3%9Fg%C3%A4ngerzone-001.JPG |
| `whatsapp.webp`, `whatsapp-600.webp` | WhatsApp-Kanal (beide Größen) | Hände mit Smartphone und Kaffeebecher | www.Pixel.la Free Stock Photos | CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/ | https://commons.wikimedia.org/wiki/File:Hands-coffee-smartphone-technology_(23698591814).jpg |

Angezeigter Nachweis (wie in `ads.php`):

- Production: „Foto: Archiv Tamil.de“
- Event: „Foto: Rainer Halama / Wikimedia Commons, CC BY-SA 2.5, zugeschnitten“
- Werben: „Foto: Fridolin freudenfett / Wikimedia Commons, CC BY-SA 4.0, zugeschnitten“
- WhatsApp: „Foto: Pixel.la / Wikimedia Commons, CC0, zugeschnitten“ (bei CC0 nicht verlangt, steht trotzdem da)

„zugeschnitten“, weil jedes Banner nur einen Ausschnitt des Fotos zeigt (`object-fit: cover`). Dateiseite und
Lizenz-URL stehen zusätzlich im Code (`quelle`, `lizenz`) und gehen mit der Aktion `tamil_site_bildnachweis` an das
Theme (verlinkte Nachweise).

Weitergabe unter gleichen Bedingungen (BY-SA): Die verkleinerten Dateien stehen unter derselben Lizenz wie das
Original.
