// Neutrale Grafiken für Nachrichten ohne Foto (themes/tamil/assets/img/rubrik/grafik-*.webp): Tamil Dots groß auf Tamil-Rot
// oder Schwarz, nur Markenfarben. Aufruf: node design/inhalte/bildpool/grafik_bauen.mjs <Ordner>; schreibt PNG in 960 x 540,
// danach mit Pillow als WebP in 960, 480 und 320 px Breite ablegen (Qualität 82).
import {createRequire} from "node:module"; import {readFileSync} from "node:fs";
const require = createRequire(import.meta.url), {chromium} = require("playwright");
const svg = readFileSync(new URL("../../../wordpress/themes/tamil/assets/img/signatur/flaeche.svg", import.meta.url), "utf8");
const weiss = svg.replaceAll("#B52224", "#FFFFFF");
const arten = [["#B52224", weiss, "left:22%;top:-6%;width:92%;opacity:.5"], ["#000", svg, "left:-4%;top:-14%;width:112%;opacity:1"], ["#B52224", weiss, "left:-34%;top:-2%;width:150%;opacity:.38"]];
const b = await chromium.launch(), s = await b.newPage({viewport: {width: 960, height: 540}});
for (const [i, [grund, punkte, lage]] of arten.entries()) {
  await s.setContent(`<body style="margin:0;height:540px;overflow:hidden;position:relative;background:${grund}"><div style="position:absolute;${lage}">${punkte}</div>`);
  await s.screenshot({path: `${process.argv[2]}/grafik-${i + 1}.png`});
}
await b.close();
