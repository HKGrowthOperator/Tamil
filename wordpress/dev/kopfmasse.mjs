#!/usr/bin/env node
// Kopf der Website messen und prüfen (Kopf A „Groß und ruhig“, Theme 3.18.0; Luis 3.12.2026: „Nichts überlappt“).
//   node wordpress/dev/kopfmasse.mjs <basis-url> [--widths 390,820,1024,1100,1280,1440] [--json] [--shots <ordner>] [Pfade …]
// Ohne Pfade: Startseite. Je Breite und Pfad:
//   Maße     Logohöhe, weiße Kopffläche (Kopfzeile + Logozeile), Bandhöhe, ganzer Kopf, Logo in der stehenden Leiste
//   Regeln   Logo ist die Wortmarke (Seitenverhältnis 1920 : 519) und groß genug (Desktop ≥ 60 px, Handy ≥ 38 px);
//            in der Kopffläche (Logo, „Neu“, Datum, Suche) überschneidet sich nichts und nichts ist abgeschnitten; im Band liegen
//            Rubriken, Punktmuster und „Mehr“ nebeneinander; in der stehenden Leiste verdeckt die Wortmarke (≥ 20 px)
//            keine sichtbare Rubrik; Tippflächen im Band am Handy ≥ 44 px; kein seitliches Scrollen.
// --shots schreibt je Breite den Kopf (oberste 500 px), dazu Maus über einer Rubrik und die stehende Leiste.
// Exit 1 bei einem Verstoß.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const VERHAELTNIS = 1920 / 519;

function argumente(argv) {
  const a = { basis: null, widths: [390, 820, 1024, 1100, 1280, 1440], pfade: [], json: false, shots: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--widths") a.widths = argv[++i].split(",").map(Number).filter(Boolean);
    else if (argv[i] === "--json") a.json = true;
    else if (argv[i] === "--shots") a.shots = argv[++i];
    else if (!a.basis) a.basis = argv[i].replace(/\/$/, "");
    else a.pfade.push(argv[i]);
  }
  if (!a.pfade.length) a.pfade = ["/"];
  return a;
}

// Läuft im Browser: Rechtecke der sichtbaren Kopfteile.
function lesen() {
  const r = (el) => {
    if (!el) return null;
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden") return null;
    const b = el.getBoundingClientRect();
    if (b.width < 1 || b.height < 1) return null;
    return { l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height };
  };
  const q = (s) => document.querySelector(s);
  const logo = q(".kopf__logo img");
  const liste = q(".band__liste");
  const lb = liste ? liste.getBoundingClientRect() : null;
  const rubriken = [...document.querySelectorAll(".band__liste a")].map((a) => {
    const b = a.getBoundingClientRect();
    return { text: a.textContent.trim(), l: b.left, r: b.right, t: b.top, b: b.bottom, h: b.height,
      abgeschnitten: a.scrollWidth > a.clientWidth + 1 };
  });
  // Gruppen, in denen nichts über- oder ineinander liegen darf: die Kopffläche selbst, „Neu“ und Datum/Suche
  const zeile = [[".kopf__zeile > *", "Kopf"], [".kopf__neu > *", "Neu"], [".kopf__dienst > *", "Datum/Suche"]].flatMap(([sel, teil]) =>
    [...document.querySelectorAll(sel)].map((el) => {
      const x = r(el);
      return x ? { ...x, name: el.className.split(" ")[0] || el.tagName.toLowerCase(), teil } : null;
    }).filter(Boolean));
  const kz = q(".kopf__zeile");
  const kzb = kz ? kz.getBoundingClientRect() : null;
  const such = r(q(".kopf__suche")) || r(q(".kopf__suchfeld"));
  // Schlagzeilen: abgeschnitten heißt, die Auslassung der Sicherung greift (das Theme kürzt vorher am Wortende)
  const neu = [...document.querySelectorAll(".kopf__neu a")].filter((a) => getComputedStyle(a).display !== "none")
    .map((a) => ({ text: a.textContent.trim().slice(0, 40), abgeschnitten: a.scrollWidth > a.clientWidth + 1 }));
  const signet = q(".signatur--band");
  return {
    breite: innerWidth,
    seitlich: document.documentElement.scrollWidth > innerWidth + 1,
    logo: logo ? { ...r(logo), src: logo.currentSrc || logo.src, nw: logo.naturalWidth, nh: logo.naturalHeight,
      attr: [Number(logo.getAttribute("width")), Number(logo.getAttribute("height"))] } : null,
    logoLink: r(q(".kopf__logo")),
    kopf: r(q(".kopf")), flaeche: kzb ? { l: kzb.left, r: kzb.right, t: kzb.top, b: kzb.bottom } : null, such, band: r(q(".band")),
    liste: lb ? { l: lb.left, r: lb.right, scroll: liste.scrollWidth > liste.clientWidth + 1, links: liste.scrollLeft } : null,
    rubriken, zeile, neu,
    signet: r(signet), mehr: r(q(".mehr summary")),
    bandLogo: r(q(".band__logo")), bandLogoBild: r(q(".band__logo img")),
    steht: q(".band")?.classList.contains("band--steht") || false,
  };
}

const schneidet = (a, b, luft = 0) => a && b && a.l < b.r - luft && b.l < a.r - luft && a.t < b.b - luft && b.t < a.b - luft;

function pruefen(m, w) {
  const f = [];
  if (m.seitlich) f.push("seitliches Scrollen");
  if (!m.logo) return [...f, "kein Logo im Kopf"];
  const handy = w < 600;
  if (!/wortmarke/.test(m.logo.src)) f.push(`Logo ist nicht die Wortmarke (${m.logo.src})`);
  if (Math.abs(m.logo.nw / m.logo.nh - VERHAELTNIS) > 0.02) f.push(`Logodatei ${m.logo.nw} × ${m.logo.nh} ist nicht 1920 : 519`);
  if (Math.abs(m.logo.w / m.logo.h - VERHAELTNIS) > 0.03) f.push(`Logo verzerrt (${m.logo.w.toFixed(1)} × ${m.logo.h.toFixed(1)})`);
  if (Math.abs(m.logo.attr[0] / m.logo.attr[1] - VERHAELTNIS) > 0.02) f.push(`width/height am Logo ${m.logo.attr.join(" × ")} passen nicht zu 1920 : 519`);
  const mind = handy ? 38 : w >= 1024 ? 60 : 44;
  if (m.logo.h < mind) f.push(`Logo nur ${m.logo.h.toFixed(1)} px hoch (mindestens ${mind})`);
  if (m.logo.r > m.breite || m.logo.l < 0) f.push("Logo ragt aus dem Fenster");
  // Kopfzeile und Logozeile: nichts über- oder ineinander
  for (const teil of ["Kopf", "Neu", "Datum/Suche"]) {
    const z = m.zeile.filter((x) => x.teil === teil);
    for (let i = 0; i < z.length; i++) {
      for (let j = i + 1; j < z.length; j++) if (schneidet(z[i], z[j], 0.5)) f.push(`${teil}: ${z[i].name} überschneidet ${z[j].name}`);
      if (z[i].r > m.breite + 0.5 || z[i].l < -0.5) f.push(`${teil}: ${z[i].name} ragt aus dem Fenster`);
    }
  }
  for (const n of m.neu) if (n.abgeschnitten) f.push(`Schlagzeile abgeschnitten: „${n.text}“`);
  for (const z of m.zeile) if (m.kopf && (z.t < m.kopf.t - 0.5 || z.b > m.kopf.b + 0.5)) f.push(`${z.name} ragt aus der Kopffläche`);
  if (!m.such) f.push("keine Suche im Kopf");
  else if (handy && (m.such.w < 44 || m.such.h < 44)) f.push(`Suche: Tippfläche ${m.such.w.toFixed(0)} × ${m.such.h.toFixed(0)} px`);
  if (m.band && m.logo.b > m.band.t + 0.5) f.push("Logo ragt ins Rubrikband");
  // Band
  if (m.band) {
    if (handy && m.band.h < 48) f.push(`Band am Handy nur ${m.band.h} px hoch`);
    for (const a of m.rubriken) {
      if (a.abgeschnitten) f.push(`Rubrik „${a.text}“ abgeschnitten`);
      if (a.h < 44) f.push(`Rubrik „${a.text}“: Tippfläche ${a.h} px`);
    }
    if (m.mehr) {
      if (m.mehr.h < 44 || m.mehr.w < 44) f.push(`„Mehr“: Tippfläche ${m.mehr.w.toFixed(0)} × ${m.mehr.h.toFixed(0)} px`);
      if (m.mehr.r > m.breite + 0.5) f.push("„Mehr“ ragt aus dem Fenster");
      // ohne Wischen (Desktop) darf keine Rubrik unter „Mehr“ liegen; mit Wischen läuft die Reihe davor aus
      if (m.liste && !m.liste.scroll) for (const a of m.rubriken) if (a.r > m.mehr.l + 0.5) f.push(`Rubrik „${a.text}“ liegt unter „Mehr“`);
      if (m.liste && m.liste.scroll && m.liste.r > m.mehr.l + 0.5 && !m.steht) f.push("Rubrikreihe läuft unter „Mehr“");
    }
    if (m.signet) {
      const letzte = m.rubriken[m.rubriken.length - 1];
      if (letzte && m.signet.l < letzte.r - 0.5) f.push("Punktmuster liegt unter der letzten Rubrik");
      if (m.mehr && m.signet.r > m.mehr.l + 0.5) f.push("Punktmuster liegt unter „Mehr“");
    } else if (w >= 1280 && !m.steht) f.push("Punktmuster im Band fehlt");
  }
  return f;
}

// stehende Leiste: Wortmarke lesbar, verdeckt keine sichtbare Rubrik
function pruefenSteht(m) {
  const f = [];
  if (!m.steht) return ["stehende Leiste erscheint nicht (band--steht fehlt)"];
  if (!m.bandLogo || !m.bandLogoBild) return ["stehende Leiste ohne Wortmarke"];
  if (m.bandLogoBild.h < 20) f.push(`Wortmarke in der Leiste nur ${m.bandLogoBild.h.toFixed(1)} px hoch`);
  if (m.bandLogoBild.l < m.bandLogo.l + 3 || m.bandLogoBild.r > m.bandLogo.r - 3) f.push("Wortmarke stößt an den Rand ihrer weißen Fläche");
  // das stehende Band rutscht um die Differenz zur vollen Höhe unter den Fensterrand: sichtbar bleiben 46 / 48 px
  if (m.band.t > 0.5 || m.band.b < 44 || m.band.b > 50) f.push(`stehende Leiste: sichtbar ${m.band.b} px (top ${m.band.t})`);
  if (m.bandLogoBild.t < 2 || m.bandLogoBild.b > m.band.b - 2) f.push("Wortmarke steht nicht ganz im sichtbaren Band");
  for (const a of m.rubriken) if (a.t < -0.5) f.push(`stehende Leiste: Rubrik „${a.text}“ ragt über den Fensterrand`);
  const sichtbar = m.rubriken.filter((a) => a.r > m.bandLogo.r + 1 && (!m.mehr || a.l < m.mehr.l - 1));
  if (!sichtbar.length) f.push("keine Rubrik neben der Wortmarke sichtbar");
  // die erste Rubrik beginnt rechts der weißen Fläche (vor dem Wischen)
  if (m.rubriken[0] && m.liste && m.liste.links < 1 && m.rubriken[0].l < m.bandLogo.r - 0.5) f.push(`erste Rubrik liegt ${(m.bandLogo.r - m.rubriken[0].l).toFixed(1)} px unter der Wortmarke`);
  if (m.liste && !m.liste.scroll && m.mehr) for (const a of m.rubriken) if (a.r > m.mehr.l + 0.5) f.push(`stehende Leiste: Rubrik „${a.text}“ liegt unter „Mehr“`);
  if (m.signet && m.mehr && m.signet.r > m.mehr.l + 0.5) f.push("stehende Leiste: Punktmuster liegt unter „Mehr“");
  if (m.signet && m.rubriken.length && m.signet.l < m.rubriken[m.rubriken.length - 1].r - 0.5) f.push("stehende Leiste: Punktmuster liegt unter der letzten Rubrik");
  return f;
}

const a = argumente(process.argv.slice(2));
if (!a.basis) { console.error("Aufruf: node wordpress/dev/kopfmasse.mjs <basis-url> [--widths …] [--json] [--shots <ordner>] [Pfade …]"); process.exit(2); }
if (a.shots) fs.mkdirSync(a.shots, { recursive: true });
const browser = await chromium.launch();
const ergebnis = [];
let fehler = 0;
for (const w of a.widths) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 600 ? 844 : 900 }, deviceScaleFactor: a.shots ? 2 : 1, hasTouch: w < 600 });
  for (const pfad of a.pfade) {
    const page = await ctx.newPage();
    let cls = 0;
    await page.addInitScript(() => {
      window.__cls = 0;
      try { new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: "layout-shift", buffered: true }); } catch (_) { /* ohne Messung */ }
    });
    await page.goto(a.basis + pfad, { waitUntil: "load" });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(400);
    const oben = await page.evaluate(lesen);
    const name = (pfad.replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "") || "start") + "-" + w;
    const verstoesse = pruefen(oben, w);
    if (a.shots) await page.screenshot({ path: path.join(a.shots, `${name}-kopf.png`), clip: { x: 0, y: 0, width: w, height: 500 } });
    // Maus über einer Rubrik (nur mit Maus): Punkte wachsen zur weißen Fläche, Schrift wird Titan
    let hover = null;
    if (w >= 1024) {
      const ziel = page.locator(".band__liste a:not([aria-current])").nth(1);
      await ziel.hover();
      await page.waitForTimeout(900);
      hover = await ziel.evaluate((el) => ({ farbe: getComputedStyle(el).color, punkt: getComputedStyle(el, "::before").getPropertyValue("--punkt").trim() }));
      if (hover.farbe !== "rgb(102, 0, 0)") verstoesse.push(`Rubrik unter der Maus: Schrift ${hover.farbe} statt Titan`);
      if (hover.punkt !== "1") verstoesse.push(`Rubrik unter der Maus: --punkt ${hover.punkt} statt 1`);
      if (a.shots) await page.screenshot({ path: path.join(a.shots, `${name}-hover.png`), clip: { x: 0, y: 0, width: w, height: 500 } });
      await page.mouse.move(5, 400);
    }
    // nach dem Scrollen: stehende Leiste
    await page.evaluate(() => window.scrollTo(0, 900));
    await page.waitForTimeout(700);
    const steht = await page.evaluate(lesen);
    const vSteht = pruefenSteht(steht);
    if (a.shots) await page.screenshot({ path: path.join(a.shots, `${name}-steht.png`), clip: { x: 0, y: 0, width: w, height: 300 } });
    cls = await page.evaluate(() => window.__cls);
    if (cls > 0.001) verstoesse.push(`Layout-Sprung (CLS ${cls.toFixed(4)})`);
    const alle = [...verstoesse, ...vSteht];
    fehler += alle.length;
    ergebnis.push({
      pfad, breite: w,
      logo: oben.logo ? Math.round(oben.logo.h * 10) / 10 : null,
      logoBreite: oben.logo ? Math.round(oben.logo.w * 10) / 10 : null,
      weiss: oben.kopf ? Math.round(oben.kopf.h * 10) / 10 : null,
      leiste: steht.band ? Math.round(steht.band.b * 10) / 10 : null,
      band: oben.band ? Math.round(oben.band.h * 10) / 10 : null,
      gesamt: oben.band ? Math.round(oben.band.b * 10) / 10 : null,
      leisteLogo: steht.bandLogoBild ? Math.round(steht.bandLogoBild.h * 10) / 10 : null,
      cls, hover, verstoesse: alle,
    });
    await page.close();
  }
  await ctx.close();
}
await browser.close();
if (a.json) console.log(JSON.stringify(ergebnis, null, 1));
else {
  for (const e of ergebnis) {
    console.log(`${String(e.breite).padStart(5)}  ${e.pfad.padEnd(28)} Logo ${e.logo} px (${e.logoBreite} breit) · weiße Fläche ${e.weiss} · Band ${e.band} · Kopf gesamt ${e.gesamt} · stehende Leiste ${e.leiste} mit Logo ${e.leisteLogo} px · CLS ${e.cls.toFixed(4)}`);
    for (const v of e.verstoesse) console.log(`       ✗ ${v}`);
  }
  console.log(fehler ? `${fehler} Verstöße` : "Kopf: keine Verstöße");
}
process.exit(fehler ? 1 : 0);
