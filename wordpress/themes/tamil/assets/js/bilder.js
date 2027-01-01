/* Fotos im Artikel groß ansehen (4.6.0): Antippen öffnet das Bild ganz und ungeschnitten auf Schwarz, weitere Fotos des
   Artikels liegen daneben zum Wischen; Pfeiltasten und mit Maus zwei Knöpfe blättern. Galerien zeigen im Text nur
   Ausschnitte. Ohne Skript oder ohne <dialog> bleibt der Artikel, wie er ist. Große Fassungen laden erst beim Öffnen. */
(function () {
  "use strict";
  var inhalt = document.querySelector(".artikel .inhalt");
  if (!inhalt || !window.HTMLDialogElement) return;
  var GALERIE = ".blocks-gallery-item, .gallery-item, .wp-block-gallery";
  var DATEI = /\.(?:jpe?g|png|webp|avif|gif)(?:\?|$)/i;
  var fotos = [], feld = null, bahn, stand, zurueck, weiter, ausloeser = null, jetzt = 0, ziel = null;
  var ruhig = window.matchMedia("(prefers-reduced-motion: reduce)");

  function groesste(img) {
    var w = Number(img.getAttribute("width")) || img.naturalWidth || 0;
    (img.getAttribute("srcset") || "").replace(/\s(\d+)w/g, function (_, n) { w = Math.max(w, Number(n)); });
    return w;
  }
  function unterschrift(img) {
    var h = img.closest("figure, .gallery-item, .wp-caption"), t = h && h.querySelectorAll("img").length === 1 && h.querySelector("figcaption, .gallery-caption, .wp-caption-text");
    return t ? t.textContent.trim() : "";
  }

  Array.prototype.forEach.call(inhalt.querySelectorAll("img"), function (img) {
    if (!img.getAttribute("src") || img.closest(".karten, .video-embed, .ad, .anzeige-zwischen, .vz, .signatur, dialog, button")) return;
    var link = img.closest("a");
    if (link && (!DATEI.test(link.pathname || "") || link.host !== location.host)) return; // Link führt woandershin
    if (!link && !img.closest(GALERIE) && groesste(img) < img.clientWidth * 1.2) return; // mehr ist nicht zu sehen
    fotos.push({ img: img, link: link, text: unterschrift(img) });
  });
  if (!fotos.length) return;

  fotos.forEach(function (f, i) {
    var knopf = f.link, name = "groß ansehen" + (fotos.length > 1 ? ", Foto " + (i + 1) + " von " + fotos.length : "");
    if (!knopf) {
      knopf = document.createElement("button");
      knopf.type = "button";
      f.img.parentNode.insertBefore(knopf, f.img);
      knopf.appendChild(f.img);
    }
    knopf.classList.add("bild-auf");
    knopf.setAttribute("aria-haspopup", "dialog");
    knopf.setAttribute("aria-label", (f.img.alt || f.text || "Foto") + " – " + name);
    knopf.addEventListener("click", function (e) {
      if (e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      oeffne(i, knopf);
    });
  });

  function baue() {
    feld = document.createElement("dialog");
    feld.className = "foto-feld";
    feld.setAttribute("aria-label", "Fotos");
    feld.innerHTML = '<div class="foto-feld__leiste"><span class="foto-feld__stand" aria-live="polite"></span><button type="button" class="foto-feld__zu">Schließen</button></div>' +
      '<div class="foto-feld__bahn" tabindex="0" role="group" aria-label="Fotos, mit Pfeiltasten blättern"></div>' +
      '<button type="button" class="foto-feld__blatt foto-feld__blatt--zurueck" aria-label="Voriges Foto"></button><button type="button" class="foto-feld__blatt foto-feld__blatt--weiter" aria-label="Nächstes Foto"></button>';
    bahn = feld.querySelector(".foto-feld__bahn");
    stand = feld.querySelector(".foto-feld__stand");
    zurueck = feld.querySelector(".foto-feld__blatt--zurueck");
    weiter = feld.querySelector(".foto-feld__blatt--weiter");
    fotos.forEach(function (f) {
      var fig = document.createElement("figure"), img = document.createElement("img");
      img.alt = f.img.alt;
      img.loading = "lazy";
      img.decoding = "async";
      if (f.link) img.src = f.link.href;
      else {
        img.sizes = "100vw";
        if (f.img.srcset) img.srcset = f.img.srcset;
        img.src = f.img.src;
      }
      fig.appendChild(img);
      if (f.text) {
        var t = document.createElement("figcaption");
        t.textContent = f.text;
        fig.appendChild(t);
      }
      bahn.appendChild(fig);
    });
    document.body.appendChild(feld);
    feld.querySelector(".foto-feld__zu").addEventListener("click", function () { feld.close(); });
    zurueck.addEventListener("click", function () { gehe(jetzt - 1); });
    weiter.addEventListener("click", function () { gehe(jetzt + 1); });
    feld.addEventListener("click", function (e) { if (e.target.tagName === "FIGURE") feld.close(); }); // neben das Bild getippt
    feld.addEventListener("keydown", function (e) {
      var d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (d) { e.preventDefault(); gehe(jetzt + d); }
    });
    feld.addEventListener("close", function () {
      document.documentElement.classList.remove("foto-offen");
      if (ausloeser) ausloeser.focus({ preventScroll: true });
    });
    bahn.addEventListener("scroll", function () {
      var i = Math.round(bahn.scrollLeft / (bahn.clientWidth || 1));
      if (ziel !== null && i !== ziel) return; // unterwegs zum gewählten Foto
      ziel = null;
      if (i !== jetzt) { jetzt = i; zeige(); }
    }, { passive: true });
    bahn.addEventListener("pointerdown", function () { ziel = null; }); // selbst gewischt
    window.addEventListener("resize", function () { if (feld.open) bahn.scrollTo({ left: jetzt * bahn.clientWidth, behavior: "instant" }); });
  }
  function zeige() {
    stand.textContent = fotos.length > 1 ? (jetzt + 1) + " von " + fotos.length : "";
    zurueck.disabled = jetzt === 0;
    weiter.disabled = jetzt === fotos.length - 1;
  }
  function gehe(i) {
    i = Math.max(0, Math.min(fotos.length - 1, i));
    bahn.scrollTo({ left: i * bahn.clientWidth, behavior: ruhig.matches ? "instant" : "smooth" });
    ziel = jetzt = i;
    zeige();
  }
  function oeffne(i, knopf) {
    if (!feld) baue();
    ausloeser = knopf;
    document.documentElement.classList.add("foto-offen");
    feld.classList.toggle("foto-feld--eins", fotos.length === 1);
    feld.showModal();
    bahn.focus({ preventScroll: true });
    jetzt = i;
    bahn.scrollTo({ left: i * bahn.clientWidth, behavior: "instant" });
    zeige();
  }
})();
