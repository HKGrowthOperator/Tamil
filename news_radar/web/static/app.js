// Cockpit-Helfer: Sicherheitsabfragen, Busy-Zustand, Live-Vorschau, Anweisungs-Chips, Tastaturkürzel im Feed, Countdown, PWA
document.addEventListener("submit", (e) => {
  const form = e.target;
  const frage = form.getAttribute("data-confirm");
  if (frage && !window.confirm(frage)) { e.preventDefault(); return; }
  const btn = form.querySelector("button[data-busy]");
  if (btn) { btn.textContent = btn.getAttribute("data-busy"); btn.disabled = true; }
});

const inhalt = document.getElementById("inhalt");
if (inhalt) {
  const ziel = document.getElementById("vorschau-text");
  const titel = document.querySelector("input[name=titel]");
  const teaser = document.querySelector("textarea[name=teaser]");
  let t;
  const update = () => {
    clearTimeout(t);
    t = setTimeout(() => {
      if (ziel) {
        const parser = new DOMParser();
        const doc = parser.parseFromString(inhalt.value, "text/html");
        // Live-Vorschau: dieselbe Allowlist wie auf dem Server (render.sanitize_html), dazu blockt die CSP Inline-Skripte
        const TAGS = /^(P|H2|H3|STRONG|EM|B|I|UL|OL|LI|A|BR|BLOCKQUOTE|FIGURE|FIGCAPTION|IMG|DIV|SPAN|TABLE|THEAD|TBODY|TR|TH|TD)$/;
        const ATTR = /^(class|href|src|alt|title|rel|target|width|height|colspan|rowspan)$/;
        doc.querySelectorAll("script,style,iframe,object,embed,template,noscript").forEach((n) => n.remove());
        [...doc.body.querySelectorAll("*")].reverse().forEach((n) => {
          [...n.attributes].forEach((a) => {
            const wert = a.value.replace(/[\u0000-\u0020\u007f]/g, "");
            if (!ATTR.test(a.name) || ((a.name === "href" || a.name === "src") && !/^(https?:|mailto:|\/(?!\/)|#)/i.test(wert))) n.removeAttribute(a.name);
          });
          if (!TAGS.test(n.tagName)) n.replaceWith(...n.childNodes);
        });
        ziel.innerHTML = doc.body.innerHTML;
      }
      const vt = document.getElementById("vorschau-titel"); if (vt && titel) vt.textContent = titel.value;
      const vz = document.getElementById("vorschau-teaser"); if (vz && teaser) vz.textContent = teaser.value;
    }, 250);
  };
  inhalt.addEventListener("input", update);
  titel && titel.addEventListener("input", update);
  teaser && teaser.addEventListener("input", update);
}

document.querySelectorAll(".chip[data-anweisung]").forEach((chip) => {
  chip.addEventListener("click", () => {
    const ta = chip.closest("form").querySelector("textarea[name=anweisung]");
    ta.value = chip.getAttribute("data-anweisung");
    ta.focus();
  });
});

// Sammelfreigabe: Auswahl je Karte, „alle sichtbaren“, Rückfrage mit Anzahl (Server prüft jeden Entwurf einzeln)
const sammel = document.querySelector("form[data-sammel]");
if (sammel) {
  const boxen = [...document.querySelectorAll('input[name="ids"][form="sammel"]')];
  const alle = sammel.querySelector("[data-alle]");
  const anzahl = sammel.querySelector("[data-anzahl]");
  const knopf = sammel.querySelector("button");
  const zaehle = () => {
    const n = boxen.filter((b) => b.checked).length;
    anzahl.textContent = n ? `${n} ausgewählt` : "Keiner ausgewählt";
    knopf.disabled = n === 0;
    alle.checked = n > 0 && n === boxen.length;
    alle.indeterminate = n > 0 && n < boxen.length;
    sammel.setAttribute("data-confirm", `${n} ${n === 1 ? "Entwurf" : "Entwürfe"} freigeben?`);
  };
  boxen.forEach((b) => b.addEventListener("change", zaehle));
  alle.addEventListener("change", () => { boxen.forEach((b) => { b.checked = alle.checked; }); zaehle(); });
  zaehle();
}

// Tastatur im Feed: J/K wechseln, F freigeben, A ablehnen, Enter öffnet
const board = document.querySelector("[data-board]");
if (board) {
  const karten = [...board.querySelectorAll(".entwurf-karte")];
  let idx = -1;
  const setze = (i) => {
    if (!karten.length) return;
    idx = Math.max(0, Math.min(karten.length - 1, i));
    karten.forEach((k, n) => k.classList.toggle("ist-fokus", n === idx));
    karten[idx].scrollIntoView({ block: "nearest", behavior: "smooth" });
  };
  karten.forEach((k, n) => k.addEventListener("focus", () => setze(n)));
  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input, textarea, select") || e.metaKey || e.ctrlKey || e.altKey) return;
    const key = e.key.toLowerCase();
    if (key === "j" || key === "arrowdown") { e.preventDefault(); setze(idx + 1); }
    else if (key === "k" || key === "arrowup") { e.preventDefault(); setze(idx - 1); }
    else if (idx >= 0 && (key === "f" || key === "a")) { const f = karten[idx].querySelector(`form[data-key="${key}"]`); if (f) { e.preventDefault(); f.requestSubmit ? f.requestSubmit() : f.submit(); } }
    else if (idx >= 0 && key === "enter") { const a = karten[idx].querySelector("[data-open]"); if (a) { e.preventDefault(); a.click(); } }
  });
}

// Countdown bis zum nächsten Lauf (Takt: 3 Minuten ab dem letzten Start)
const status = document.querySelector(".rail .status[data-lauf]");
if (status) {
  const ziel = status.querySelector("[data-countdown] b");
  const start = Date.parse(status.getAttribute("data-lauf").replace(" ", "T"));
  if (ziel && !Number.isNaN(start)) {
    const tick = () => {
      const takt = 180000;
      let rest = takt - ((Date.now() - start) % takt);
      const s = Math.floor(rest / 1000);
      ziel.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    };
    tick(); setInterval(tick, 1000);
  }
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

document.querySelectorAll("select[data-auto-submit]").forEach((sel) => sel.addEventListener("change", () => sel.form.submit()));

// Social: WhatsApp-Entwurf in die Zwischenablage (Knopf mit data-kopieren="#id-des-textfelds")
document.querySelectorAll("button[data-kopieren]").forEach((btn) => btn.addEventListener("click", async () => {
  const feld = document.querySelector(btn.getAttribute("data-kopieren"));
  if (!feld) return;
  const vorher = btn.textContent;
  try {
    await navigator.clipboard.writeText(feld.value || feld.textContent);
    btn.textContent = "Kopiert";
  } catch (_) {
    feld.select();
    btn.textContent = "Mit Strg+C kopieren";
  }
  setTimeout(() => { btn.textContent = vorher; }, 2000);
}));

// Social: „Teilen“ öffnet das Teilen-Menü des Geräts (Web Share API Level 2) mit Bild(ern) und Text, z. B. für den
// WhatsApp-Kanal, die Instagram-Story oder das Karussell. Gepostet wird von Hand; nichts wird automatisch markiert.
// Knopf: data-teilen='[{"url": "/social/…", "name": "….jpg"}, …]' (Reihenfolge = Folien), data-teilen-text="#feld",
// data-teilen-modus="mit" (Text geht mit) oder "kopieren" (Text in die Zwischenablage, nur Bilder teilen),
// data-teilen-danach="#form" (nach dem Teilen anbieten: „Als gepostet markieren“). Ohne Unterstützung bleibt der Knopf
// verborgen und der Hinweis [data-teilen-ersatz] sichtbar („Kopieren“, „Bild sichern“).
const teilenMoeglich = (() => {
  try {
    return typeof navigator.share === "function" && typeof navigator.canShare === "function" &&
      navigator.canShare({ files: [new File([new Uint8Array([0xff, 0xd8, 0xff])], "probe.jpg", { type: "image/jpeg" })] });
  } catch (_) {
    return false;
  }
})();
if (teilenMoeglich) {
  document.querySelectorAll("[data-teilen-ersatz]").forEach((el) => { el.hidden = true; });
  document.querySelectorAll("button[data-teilen]").forEach((btn) => {
    const beschriftung = btn.textContent;
    let dateien = null;
    let meldung = null;
    const melde = (text) => {
      if (!meldung) {
        meldung = document.createElement("span");
        meldung.className = "leise";
        meldung.setAttribute("role", "status");
        btn.parentElement.append(meldung);
      }
      meldung.textContent = text;
    };
    const laden = async () => {
      let liste = [];
      try { liste = JSON.parse(btn.getAttribute("data-teilen") || "[]"); } catch (_) { liste = []; }
      if (!Array.isArray(liste) || !liste.length) throw new Error("keine Bilder");
      return Promise.all(liste.map(async (d) => {
        const r = await fetch(d.url, { credentials: "same-origin" });
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        const blob = await r.blob();
        return new File([blob], d.name || "tamil-de.jpg", { type: blob.type || "image/jpeg" });
      }));
    };
    btn.hidden = false;
    btn.addEventListener("click", async () => {
      if (btn.disabled) return;
      const feld = document.querySelector(btn.getAttribute("data-teilen-text"));
      const text = feld ? (feld.value || feld.textContent || "") : "";
      const mitText = btn.getAttribute("data-teilen-modus") !== "kopieren";
      let kopiert = null;                                       // Text in die Zwischenablage (Instagram nimmt keinen)
      if (!mitText && text && navigator.clipboard) kopiert = navigator.clipboard.writeText(text).then(() => true, () => false);
      if (!dateien) {
        btn.disabled = true;
        btn.textContent = "Bilder laden …";
        try {
          dateien = await laden();
        } catch (_) {
          dateien = null;
          melde("Bilder nicht geladen: bitte „Bild sichern“ nutzen.");
          return;
        } finally {
          btn.disabled = false;
          btn.textContent = beschriftung;
        }
      }
      let daten = mitText && text ? { files: dateien, text } : { files: dateien };
      if (!navigator.canShare(daten) && daten.text) daten = { files: dateien };
      if (!navigator.canShare(daten)) {
        melde(dateien.length > 1 ? "Dieses Gerät teilt nicht alle Folien auf einmal: Folien einzeln sichern."
          : "Teilen geht hier nicht: Text kopieren, Bild sichern.");
        return;
      }
      try {
        await navigator.share(daten);
      } catch (e) {
        if (e && e.name === "AbortError") return;              // Menü geschlossen: nichts passiert
        if (e && e.name === "NotAllowedError") { melde("Bilder bereit: bitte noch einmal tippen."); return; }
        melde("Teilen nicht möglich: Text kopieren, Bild sichern.");
        return;
      }
      const danach = btn.getAttribute("data-teilen-danach") && document.querySelector(btn.getAttribute("data-teilen-danach"));
      if (!mitText && text) melde((kopiert && await kopiert) ? "Geteilt. Der Text liegt in der Zwischenablage."
        : "Geteilt. Text bitte mit „Kopieren“ übernehmen.");
      else if (mitText && text && !daten.text) melde("Geteilt, aber ohne Text: bitte „Kopieren“.");
      else if (!danach || !danach.hidden) melde("Geteilt.");
      if (danach) {
        danach.hidden = false;
        const k = danach.querySelector("button");
        if (k) k.focus();
      }
    });
  });
}
