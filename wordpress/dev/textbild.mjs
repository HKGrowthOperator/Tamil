#!/usr/bin/env node
// Schrift und Bilder überlappen sich nie (Luis, 3.12.2026: „dass man alles sieht, Schrift und Fotos, und dass es sich
// nicht überlappt. Das darf auf gar keinen Fall so sein.“).
//
// Gemessen wird je Seite und Breite:
// 1. Überlappung: Jede sichtbare Textzeile der Seite (Zeilenkästen aller Textknoten) wird mit jedem sichtbaren Bild
//    (Bildrahmen .rahmen und jedes <img>) geschnitten. Eine Schnittfläche über 2 px² ist ein Fund.
//    SCHRIFT STEHT NIE AUF EINEM BILD (Luis, 3.12.2026: „Die Schrift muss einzeln sein“). Auf Bildern erlaubt sind
//    nur das kleine Rubrik-Schild (.schild), das Schild „Symbolbild“ (.symbolbild, im Verzeichnis .vz-symbolbild) und
//    der Punktbogen (.signatur-ecke, kein Text). Eine Ausnahme für Titel im Bild gibt es nicht mehr.
//    Werbeplätze des Plugins (.ad, .anzeige) sind fertige Werbemittel nach F3 und werden nicht bewertet, aber als
//    eigene Kategorie ausgewiesen: wie viele Werbemittel Schrift auf ihrem Foto tragen, mit Namen.
// 2. Abgeschnittene Schrift: ein Textelement, dessen Inhalt breiter ist als sein Kasten (scrollWidth > clientWidth),
//    das höher ist als sein abgeschnittener Kasten (overflow verborgen, scrollHeight > clientHeight), oder eine
//    Textzeile, die aus dem Fenster oder aus ihrer Karte bzw. Spalte läuft. Ausgenommen ist nur die seitlich wischbare
//    Rubrikzeile am Handy und Tablet (.band__liste), die mit Absicht breiter ist als ihr Platz.
//
//   node wordpress/dev/textbild.mjs <basis-url> [--widths 390,820,1024,1100,1280,1440] [--json <datei>] [pfade …]
// Ohne Pfade: Startseite, eine Rubrik, Kino, Termine, ein Artikel (erster Link der Startseite), Suche, Verzeichnis,
// Werben, Kontakt. Exit 1 bei einem Fund.
import fs from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const AUSNAHME_TEXT = ".schild, .symbolbild, .vz-symbolbild, .ad, .anzeige, .nur-vorlesen, .screen-reader-text, .skip, select, option, script, style, noscript, template";
const AUSNAHME_BILD = ".ad, .anzeige";
const WISCHBAR = ".band__liste";
const PFADE = ["/", "/category/community/", "/category/kino/", "/events/", "/?s=tamil", "/verzeichnis/", "/werben/", "/kontakt/"];
const BREITEN = [390, 820, 1024, 1100, 1280, 1440];

function argumente(argv) {
  const a = { basis: null, widths: BREITEN, pfade: [], json: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--widths") a.widths = argv[++i].split(",").map(Number).filter(Boolean);
    else if (argv[i] === "--json") a.json = argv[++i];
    else if (!a.basis) a.basis = argv[i].replace(/\/$/, "");
    else a.pfade.push(argv[i]);
  }
  return a;
}

async function messen(page) {
  return page.evaluate(({ AUSNAHME_TEXT, AUSNAHME_BILD, WISCHBAR }) => {
    const y0 = window.scrollY;
    const breite = document.documentElement.clientWidth;
    const sichtbar = (el) => {
      if (!el || el.closest("[hidden]")) return false;
      const s = getComputedStyle(el);
      if (s.display === "none" || s.visibility === "hidden" || Number(s.opacity) === 0) return false;
      if (!el.getClientRects().length) return false;
      // nur für Vorleseprogramme (auf 1 px beschnitten, etwa der Tabellenkopf am Handy)
      for (let x = el; x && x !== document.body; x = x.parentElement) { const c = getComputedStyle(x); if (/inset\(50%\)/.test(c.clipPath) || (c.position === "absolute" && /rect\(0px,? 0px,? 0px,? 0px\)/.test(c.clip))) return false; }
      return true;
    };
    const kurz = (t) => t.trim().replace(/\s+/g, " ").slice(0, 60);
    const kennung = (el) => el.tagName.toLowerCase() + (typeof el.className === "string" && el.className.trim() ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "");
    // zugeklappte <details> zählen nicht (ihr Inhalt ist nicht zu sehen)
    const zu = (el) => { const d = el.closest("details:not([open])"); return !!d && !el.closest("summary"); };

    // Bilder: Rahmen und alle <img>, die nicht schon in einem Rahmen stehen
    const bilder = [];
    for (const el of document.querySelectorAll(".rahmen, img")) {
      if (el.closest(AUSNAHME_BILD) || !sichtbar(el) || zu(el)) continue;
      if (el.tagName === "IMG" && el.closest(".rahmen")) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 8 || r.height < 8) continue;
      bilder.push({ el, l: r.left, r: r.right, o: r.top + y0, u: r.bottom + y0, name: kennung(el) });
    }

    // Textzeilen: Zeilenkästen aller sichtbaren Textknoten
    const zeilen = [];
    const elemente = new Set();
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (!n.textContent.trim()) continue;
      const el = n.parentElement;
      if (!el || el.closest(AUSNAHME_TEXT) || !sichtbar(el) || zu(el)) continue;
      elemente.add(el);
      const b = document.createRange();
      b.selectNodeContents(n);
      for (const q of b.getClientRects()) {
        if (q.width < 1 || q.height < 1) continue;
        zeilen.push({ el, text: kurz(n.textContent), l: q.left, r: q.right, o: q.top + y0, u: q.bottom + y0 });
      }
    }

    // Werbemittel (eigene Kategorie, kein Fund): Anzeigen, in denen Schrift auf ihrem Foto steht
    const anzeigen = [];
    for (const ad of document.querySelectorAll(".ad")) {
      if (!sichtbar(ad)) continue;
      const foto = [...ad.querySelectorAll("img")].filter(sichtbar).map((i) => i.getBoundingClientRect());
      if (!foto.length) continue;
      const tw = document.createTreeWalker(ad, NodeFilter.SHOW_TEXT);
      let auf = "";
      for (let n = tw.nextNode(); n && !auf; n = tw.nextNode()) {
        if (!n.textContent.trim() || !sichtbar(n.parentElement) || n.parentElement.closest(".ad-label, .schliessen")) continue;
        const b = document.createRange(); b.selectNodeContents(n);
        for (const q of b.getClientRects()) if (foto.some((f) => Math.min(q.right, f.right) - Math.max(q.left, f.left) > 1 && Math.min(q.bottom, f.bottom) - Math.max(q.top, f.top) > 1)) { auf = kurz(n.textContent); break; }
      }
      if (auf) anzeigen.push({ platz: (ad.className.match(/ad-([a-z]+)/) || [])[1] || "?", text: auf });
    }

    const funde = [];
    let paare = 0;
    // 1. Überlappung Text/Bild. Textzeilen in einer seitlich wischbaren Reihe zählen nur, soweit sie im Fenster liegen.
    for (const z of zeilen) {
      const wisch = z.el.closest(WISCHBAR);
      const wr = wisch ? wisch.getBoundingClientRect() : null;
      if (wr && (z.r <= wr.left || z.l >= wr.right)) continue;
      for (const b of bilder) {
        paare++;
        if (b.el.contains(z.el)) { funde.push({ art: "Schrift im Bild", text: z.text, was: kennung(z.el), bild: b.name }); continue; }
        const f = Math.max(0, Math.min(z.r, b.r) - Math.max(z.l, b.l)) * Math.max(0, Math.min(z.u, b.u) - Math.max(z.o, b.o));
        if (f > 2) funde.push({ art: "Überlappung", text: z.text, was: kennung(z.el), bild: b.name, flaeche: Math.round(f) });
      }
    }
    // 2. abgeschnittene oder auslaufende Schrift
    for (const el of elemente) {
      if (el.closest(WISCHBAR)) continue;
      const s = getComputedStyle(el);
      const text = kurz(el.textContent);
      if (s.display !== "inline" && el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
        funde.push({ art: "Text breiter als sein Kasten", text, was: kennung(el), mass: `${el.scrollWidth} > ${el.clientWidth}` });
      }
      if (/hidden|clip/.test(s.overflowY + s.overflowX) && el.scrollHeight > el.clientHeight + 1 && el.clientHeight > 0) {
        funde.push({ art: "Text abgeschnitten", text, was: kennung(el), mass: `${el.scrollHeight} > ${el.clientHeight}` });
      }
      if (s.textOverflow === "ellipsis" || (s.webkitLineClamp && s.webkitLineClamp !== "none")) {
        funde.push({ art: "Text mit Auslassung gekürzt", text, was: kennung(el) });
      }
    }
    for (const z of zeilen) {
      if (z.el.closest(WISCHBAR)) continue;
      if (z.r > breite + 1 || z.l < -1) { funde.push({ art: "Text läuft aus dem Fenster", text: z.text, was: kennung(z.el), mass: `${Math.round(z.l)} bis ${Math.round(z.r)} von ${breite}` }); continue; }
      // aus der Karte oder Spalte: der nächste Kasten, der eine Spalte bildet
      const kasten = z.el.closest(".karte, .kasten, .kanal, .hauptspalte, .seitenspalte, .artikel__text, .innen");
      if (kasten && kasten !== z.el) {
        const k = kasten.getBoundingClientRect();
        if (z.r > k.right + 1.5 || z.l < k.left - 1.5) funde.push({ art: "Text läuft aus seiner Spalte", text: z.text, was: kennung(z.el), mass: `${Math.round(z.l)} bis ${Math.round(z.r)}, Spalte ${Math.round(k.left)} bis ${Math.round(k.right)}` });
      }
    }
    // gleiche Funde (mehrere Zeilen desselben Texts am selben Bild) zusammenfassen
    const eindeutig = [...new Map(funde.map((f) => [`${f.art}|${f.text}|${f.was}|${f.bild || ""}`, f])).values()];
    return { texte: zeilen.length, bilder: bilder.length, paare, funde: eindeutig, anzeigen };
  }, { AUSNAHME_TEXT, AUSNAHME_BILD, WISCHBAR });
}

async function main() {
  const a = argumente(process.argv.slice(2));
  if (!a.basis) { console.error("Aufruf: node wordpress/dev/textbild.mjs <basis-url> [--widths …] [--json <datei>] [pfade …]"); process.exit(2); }
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: "reduce", ignoreHTTPSErrors: true });
  let pfade = a.pfade;
  if (!pfade.length) {
    await page.goto(a.basis + "/", { waitUntil: "domcontentloaded" });
    const artikel = await page.evaluate((b) => { const x = document.querySelector("main .karte a.anr"); return x && x.href.startsWith(b) ? x.href.slice(b.length) : null; }, a.basis);
    pfade = [...PFADE.slice(0, 4), ...(artikel ? [artikel] : []), ...PFADE.slice(4)];
  }
  const bericht = [];
  let paare = 0, funde = 0, fehlt = 0;
  const anzeigen = new Map();
  for (const pfad of pfade) {
    for (const w of a.widths) {
      await page.setViewportSize({ width: w, height: 900 });
      const antwort = await page.goto(a.basis + pfad, { waitUntil: "networkidle" }).catch(() => null);
      if (!antwort || antwort.status() >= 400) { console.log(`fehlt   ${String(w).padStart(4)}  ${pfad}`); fehlt++; continue; }
      // alle Bilder laden (sonst haben „lazy“-Bilder noch keine Fläche), Schrift abwarten
      await page.evaluate(async () => {
        document.querySelectorAll("img[loading=lazy]").forEach((i) => { i.loading = "eager"; });
        await Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((ok) => { i.addEventListener("load", ok, { once: true }); i.addEventListener("error", ok, { once: true }); setTimeout(ok, 6000); }))));
        if (document.fonts && document.fonts.ready) await document.fonts.ready;
      });
      await page.evaluate(() => window.scrollTo(0, 0));
      const m = await messen(page);
      paare += m.paare; funde += m.funde.length;
      for (const x of m.anzeigen) anzeigen.set(`${x.platz}: „${x.text}“`, (anzeigen.get(`${x.platz}: „${x.text}“`) || 0) + 1);
      bericht.push({ pfad, breite: w, texte: m.texte, bilder: m.bilder, paare: m.paare, funde: m.funde, anzeigen: m.anzeigen });
      console.log(`${m.funde.length ? "FEHLER" : "ok    "} ${String(w).padStart(4)}  ${pfad}  ${m.texte} Textzeilen × ${m.bilder} Bilder = ${m.paare} Paare, ${m.funde.length} Funde`);
      for (const f of m.funde.slice(0, 12)) console.log(`          ${f.art}: „${f.text}“ (${f.was})${f.bild ? " / " + f.bild : ""}${f.flaeche ? `, ${f.flaeche} px²` : ""}${f.mass ? `, ${f.mass}` : ""}`);
      if (m.funde.length > 12) console.log(`          … und ${m.funde.length - 12} weitere`);
    }
  }
  await browser.close();
  if (a.json) fs.writeFileSync(a.json, JSON.stringify(bericht, null, 1));
  console.log(`\n${bericht.length} Aufnahmen, ${paare} Paare aus Textzeile und Bild geprüft, ${funde} Funde` + (fehlt ? `, ${fehlt} Seiten fehlen` : ""));
  if (anzeigen.size) {
    console.log("Werbemittel mit Schrift auf dem Foto (eigene Kategorie nach F3, kein Fund):");
    for (const [name, n] of anzeigen) console.log(`  ${name}  (${n} Aufnahmen)`);
  }
  process.exit(funde || fehlt ? 1 : 0);
}

main().catch((f) => { console.error(f); process.exit(2); });
