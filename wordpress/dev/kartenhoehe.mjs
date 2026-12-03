#!/usr/bin/env node
// Karten auf einer Höhe (Nachrichten-Layout, Theme 4.0.0): je Reihe von Karten (Raster, Textspalten, „Diese Woche“,
// „Tamil in meiner Stadt“) liegen die Oberkanten und, bei Bildkarten, die Unterkanten der Bilder höchstens 1 px
// auseinander. Der Text steht jetzt unter dem Bild und ist je Karte verschieden lang (Titel werden nie abgeschnitten);
// seine Unterkante wird deshalb nicht verglichen. Bis 3.x stand der Titel im Bild, und verglichen wurde die ganze Karte.
//   node wordpress/dev/kartenhoehe.mjs <basis-url> [--widths 390,820,1280] [weitere Pfade …]
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const LISTEN = ".raster, .textspalten, .stadt__karten, .woche__gruppen";
const KARTE = ":scope > li, :scope > article, :scope > .woche__gruppe";
const PFADE = ["/", "/category/kultur/", "/category/kino/", "/events/", "/?s=tamil", "/production/", "/2026/10/"];

function argumente(argv) {
  const a = { basis: null, widths: [390, 820, 1280], pfade: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--widths") a.widths = argv[++i].split(",").map(Number).filter(Boolean);
    else if (!a.basis) a.basis = argv[i].replace(/\/$/, "");
    else a.pfade.push(argv[i]);
  }
  return a;
}

async function messen(page) {
  return page.evaluate(({ LISTEN, KARTE }) => {
    const sichtbar = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== "hidden"; };
    const flaeche = (el) => {
      for (const x of [el, el.querySelector(":scope > a, :scope > .anr")].filter(Boolean)) {
        const bg = getComputedStyle(x).backgroundColor;
        if (bg && bg !== "transparent" && !/rgba\(0, 0, 0, 0\)/.test(bg)) return x.getBoundingClientRect();
      }
      // ohne eigene Fläche: die Kästen des Inhalts (Bild, Titel, Vorspann mit seiner Zeilenzahl), nicht die Karte selbst
      const rs = [...el.querySelectorAll("*")].filter((x) => x.children.length === 0 || x.matches("p, .rahmen") || !/^(transparent|rgba\(0, 0, 0, 0\))$/.test(getComputedStyle(x).backgroundColor)).map((x) => x.getBoundingClientRect()).filter((q) => q.width > 0 && q.height > 0);
      return { top: Math.min(...rs.map((q) => q.top)), bottom: Math.max(...rs.map((q) => q.bottom)) };
    };
    const reihen = [];
    for (const liste of document.querySelectorAll(LISTEN)) {
      if (liste.closest(".kacheln, .band, .fuss, .mehr, .tafel")) continue;
      const karten = [...liste.querySelectorAll(KARTE)].filter(sichtbar);
      if (karten.length < 2) continue;
      const boxen = karten.map((k) => ({ k, b: flaeche(k), r: k.getBoundingClientRect() })).sort((x, y) => x.r.top - y.r.top);
      // Reihen: Karten, deren senkrechte Spannen sich überlappen. Steht eine große Kachel über zwei Zeilen neben zwei
      // gestapelten, ist das eine Reihe aus zwei Spalten: verglichen werden je Spalte die oberste Ober- und die
      // unterste Unterkante.
      const reihenHier = [];
      for (const x of boxen) {
        const g = reihenHier.find((g) => g.some((y) => x.r.top < y.r.bottom - 1 && y.r.top < x.r.bottom - 1));
        if (g) g.push(x); else reihenHier.push([x]);
      }
      for (const reihe of reihenHier) {
        const spalten = new Map();
        for (const x of reihe) { const s = Math.round(x.r.left / 4); (spalten.get(s) || spalten.set(s, []).get(s)).push(x); }
        if (spalten.size < 2) continue;
        const sp = [...spalten.values()];
        const oben = sp.map((c) => Math.min(...c.map((x) => x.b.top)));
        // Unterkante der Bilder: nur wenn jede Karte der Reihe ein Bild hat (Textspalten haben keins)
        const bildkante = (x) => { const r = [...x.k.querySelectorAll(".rahmen")].filter(sichtbar); return r.length ? Math.max(...r.map((q) => q.getBoundingClientRect().bottom)) : null; };
        const kanten = sp.map((c) => { const v = c.map(bildkante); return v.every((q) => q !== null) ? Math.max(...v) : null; });
        const unten = kanten.every((v) => v !== null) ? kanten : [0];
        const bild = 0;
        reihen.push({ liste: liste.className, n: reihe.length, oben: Math.max(...oben) - Math.min(...oben), unten: Math.max(...unten) - Math.min(...unten), bild, text: (reihe[0].k.textContent || "").trim().replace(/\s+/g, " ").slice(0, 40) });
      }
    }
    return reihen;
  }, { LISTEN, KARTE });
}

async function main() {
  const a = argumente(process.argv.slice(2));
  if (!a.basis) { console.error("Aufruf: node wordpress/dev/kartenhoehe.mjs <basis-url> [--widths …] [pfade …]"); process.exit(2); }
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: "reduce" });
  await page.goto(a.basis + "/", { waitUntil: "domcontentloaded" });
  const artikel = await page.evaluate((b) => { const x = document.querySelector(".aufmacher a.anr"); return x && x.href.startsWith(b) ? x.href.slice(b.length) : null; }, a.basis);
  const pfade = [...new Set([...PFADE, ...(artikel ? [artikel] : []), ...a.pfade])];
  let reihenAlle = 0, fehler = 0;
  for (const pfad of pfade) {
    for (const w of a.widths) {
      await page.setViewportSize({ width: w, height: 900 });
      const antwort = await page.goto(a.basis + pfad, { waitUntil: "networkidle" }).catch(() => null);
      if (!antwort || antwort.status() >= 400) { console.log(`fehlt   ${w}  ${pfad}`); continue; }
      await page.evaluate(async () => { document.querySelectorAll("[style*=content-visibility], li").forEach((e) => (e.style.contentVisibility = "visible")); await Promise.all([...document.images].map((i) => { i.loading = "eager"; return i.decode().catch(() => {}); })); });
      const reihen = await messen(page);
      const schief = reihen.filter((r) => r.oben > 1 || r.unten > 1 || r.bild > 1);
      reihenAlle += reihen.length; fehler += schief.length;
      console.log(`${schief.length ? "FEHLER" : "ok    "} ${String(w).padStart(4)}  ${pfad}  ${reihen.length} Reihen, ${schief.length} uneben`);
      for (const r of schief) console.log(`          ${r.liste}: ${r.n} Karten, oben Δ${r.oben.toFixed(1)} px, Bildunterkante Δ${r.unten.toFixed(1)} px  „${r.text}“`);
    }
  }
  await browser.close();
  console.log(`\n${reihenAlle} Reihen geprüft, ${fehler} uneben (Abweichung > 1 px)`);
  process.exit(fehler ? 1 : 0);
}

main().catch((f) => { console.error(f); process.exit(2); });
