#!/usr/bin/env node
// Grund der Teilenkarten bauen (1200 × 630, rot und schwarz): Tamil-Rot oder Schwarz, weiße Wortmarke unten links, Tamil
// Dots unten rechts. Rubrik und Überschrift schreibt das Theme je Beitrag darauf (wordpress/themes/tamil/inc/teilenkarte.php).
//
//   node design/inhalte/teilenkarte_bauen.mjs
//
// Die Schrift dafür (assets/fonts/libre-franklin-teilen.ttf) ist der Schnitt 700 aus den beiden woff2-Dateien des Themes,
// zusammengelegt mit fontTools, weil die Bildbibliothek von PHP kein woff2 liest.

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(import.meta.url)("playwright");
const hier = path.dirname(fileURLToPath(import.meta.url));
const bilder = path.resolve(hier, "..", "..", "wordpress", "themes", "tamil", "assets", "img");
const daten = (datei, art) => `data:${art};base64,${fs.readFileSync(path.join(bilder, datei)).toString("base64")}`;

const browser = await chromium.launch();
const seite = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
for (const [name, farbe] of [["rot", "#B52224"], ["schwarz", "#000000"]]) {
  await seite.setContent(`<style>*{margin:0}body{width:1200px;height:630px;overflow:hidden;background:${farbe}}
    .logo{position:absolute;left:72px;bottom:56px;height:72px}.punkte{position:absolute;right:-40px;bottom:-56px;width:330px}</style>
    <img class="logo" src="${daten("wortmarke-weiss.png", "image/png")}"><img class="punkte" src="${daten("signatur/ecke.svg", "image/svg+xml")}">`);
  await seite.waitForTimeout(200);
  await seite.screenshot({ path: path.join(bilder, `teilenkarte-${name}.png`) });
}
await browser.close();
