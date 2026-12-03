/* Tamil.de Theme – Menü „Mehr“, Rubrikzeile, mobiler Werbeplatz, Filter im Kalender, Videos, Link kopieren, TV-Player,
   Zutaten abhaken, Zeile „Neu“ und das ruhige Einblenden der Karten. Kein Framework. */
(function () {
  "use strict";
  var $ = function (s, root) { return (root || document).querySelector(s); };
  var $$ = function (s, root) { return Array.prototype.slice.call((root || document).querySelectorAll(s)); };
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Menü „Mehr“ (details): mit Escape, Klick daneben und wenn der Fokus das Menü verlässt schließen (am Handy
  // verdeckt das offene Menü sonst den Aufmacher, WCAG 2.4.11); ohne Skript öffnet und schließt es trotzdem
  var menue = $(".band .mehr");
  if (menue) {
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menue.open) { menue.open = false; var s = $("summary", menue); s && s.focus(); }
    });
    document.addEventListener("click", function (e) { if (menue.open && !menue.contains(e.target)) menue.open = false; });
    menue.addEventListener("focusout", function (e) {
      if (menue.open && e.relatedTarget && !menue.contains(e.relatedTarget)) menue.open = false;
    });
  }

  // Rubrikband am Handy und Tablet: die aktive Rubrik beim Laden in die Mitte holen (nur der Streifen scrollt, nie die
  // Seite) und einen Verlauf am rechten Rand zeigen, solange rechts noch Rubriken folgen
  var streifen = $(".band__liste");
  if (streifen) {
    var aktiv = $("a[aria-current]", streifen);
    if (aktiv && streifen.scrollWidth > streifen.clientWidth) {
      var abstand = aktiv.getBoundingClientRect().left - streifen.getBoundingClientRect().left;
      streifen.scrollLeft += abstand - (streifen.clientWidth - aktiv.offsetWidth) / 2;
    }
    var rand = function () {
      streifen.classList.toggle("mehr-rechts", streifen.scrollLeft + streifen.clientWidth < streifen.scrollWidth - 2);
      streifen.classList.toggle("mehr-links", streifen.scrollLeft > 2);
    };
    rand();
    streifen.addEventListener("scroll", rand, { passive: true });
    window.addEventListener("resize", rand);
  }

  // Logo im stehenden Band: sobald der Kopf mit dem großen Logo aus dem Bild ist, zeigt das Band links das Logo
  var band = $(".band"), kopf = $(".kopf");
  if (band && kopf && "IntersectionObserver" in window) {
    new IntersectionObserver(function (eintraege) {
      var e = eintraege[0];
      band.classList.toggle("band--steht", !e.isIntersecting && e.boundingClientRect.top < 0);
    }).observe(kopf);
  }

  // Handy-Leiste (Werbeplatz „mobile“ des Plugins, aside#ad-mobile; genau eine je Seite): erst einblenden, wenn der
  // erste Abschnitt aus dem Bild unter dem Rubrikband verschwunden ist – der Aufmacher, sonst der erste Block in main –,
  // spätestens nach einem Bildschirm. Früher hing das am ersten main > section/header/article: Im Artikel ist das der
  // ganze Beitrag (am Handy über 4000 px), auf der Startseite „Diese Woche“ weit unten; die Leiste kam dort erst am Ende.
  // Gemessen beim Scrollen (ein Mal je Bild), nach dem Einblenden hört das auf. Schließen blendet sie für die Seite aus.
  var sticky = $("#ad-mobile");
  if (sticky) {
    var hauptteil = $("main");
    var erster = $("main .aufmacher") || (hauptteil && Array.prototype.filter.call(hauptteil.children, function (el) { return el.offsetHeight > 40; })[0]);
    var leiste = $(".band");
    var geplant = false;
    var pruefe = function () {
      geplant = false;
      var kante = leiste ? leiste.getBoundingClientRect().bottom : 0;
      var weg = erster ? erster.getBoundingClientRect().bottom <= kante : false;
      if (!weg && window.scrollY < window.innerHeight) return;
      sticky.classList.add("ist-sichtbar");
      window.removeEventListener("scroll", plane);
      window.removeEventListener("resize", plane);
    };
    var plane = function () { if (!geplant) { geplant = true; requestAnimationFrame(pruefe); } };
    window.addEventListener("scroll", plane, { passive: true });
    window.addEventListener("resize", plane, { passive: true });
    pruefe();
    var zu = $(".schliessen", sticky);
    zu && zu.addEventListener("click", function () { sticky.hidden = true; var site = $(".site"); site && site.classList.remove("has-sticky-ad"); });
  }

  // Filter im Kalender (Land, Stadt): Knöpfe mit aria-pressed, erst mit Skript sichtbar; ohne Skript steht die ganze
  // Liste da. Monate ohne passende Termine verschwinden, die Zahl oben wird mitgezählt (aria-live).
  $$("[data-filter]").forEach(function (block) {
    var leiste = $(".filter", block); if (!leiste) return;
    var wahl = { land: "", stadt: "" };
    var zeilen = $$("li[data-land]", block);
    var zahl = $("[data-filter-zahl]", block), leer = $("[data-filter-leer]", block);
    leiste.hidden = false;
    leiste.addEventListener("click", function (e) {
      var knopf = e.target.closest(".chip"); if (!knopf) return;
      var gruppe = knopf.closest("[data-filter-art]"); if (!gruppe) return;
      wahl[gruppe.getAttribute("data-filter-art")] = knopf.getAttribute("data-wert") || "";
      $$(".chip", gruppe).forEach(function (c) { c.setAttribute("aria-pressed", c === knopf ? "true" : "false"); });
      var n = 0;
      zeilen.forEach(function (z) {
        var ok = (!wahl.land || z.getAttribute("data-land") === wahl.land) && (!wahl.stadt || z.getAttribute("data-stadt") === wahl.stadt);
        z.hidden = !ok; if (ok) n++;
      });
      // Mit Filter zeigt die Liste auch die Termine aus „Ab heute“ (ohne Filter blendet das CSS sie hier aus)
      block.classList.toggle("gefiltert", !!(wahl.land || wahl.stadt));
      $$(".kalender__monat", block).forEach(function (m) { m.hidden = !$("li[data-land]:not([hidden])", m); });
      if (zahl) zahl.textContent = n === 1 ? "1 Termin" : n + " Termine";
      if (leer) leer.hidden = n > 0;
      // Der Filter gilt auch für „Ab heute“ darüber (Q2-12): eine Karte dort bleibt, wenn ihr Termin in der Liste passt
      var aktiv = !!(wahl.land || wahl.stadt);
      $$("[data-ab-heute-liste] > li").forEach(function (karte) {
        var link = $("a[href]", karte), zeile = null;
        if (link) zeilen.forEach(function (z) { var a = $("a[href]", z); if (a && a.href === link.href) zeile = z; });
        karte.hidden = aktiv && !!zeile && zeile.hidden;
      });
    });
  });

  // YouTube erst nach Klick laden – oder sofort, wenn die Zustimmung „externe_medien“ vorliegt (Plugin tamil-site)
  function ladeVideo(box, perKlick) {
    if (box.classList.contains("is-geladen")) return;
    var id = box.getAttribute("data-video");
    var frame = document.createElement("iframe");
    frame.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) + (perKlick ? "?autoplay=1" : "");
    frame.title = "YouTube-Video";
    frame.allow = "autoplay; encrypted-media; picture-in-picture";
    frame.allowFullscreen = true;
    if (!perKlick) frame.loading = "lazy";
    box.classList.add("is-geladen");
    box.textContent = "";
    box.appendChild(frame);
    if (perKlick) frame.focus(); // der Knopf ist weg; der Fokus bleibt beim Video statt an den Seitenanfang zu springen
  }
  $$(".video-embed").forEach(function (box) {
    var btn = $(".video-load", box); if (!btn) return;
    btn.addEventListener("click", function () { ladeVideo(box, true); });
  });

  // Bilder im Text, die nicht laden (Altbestand mit Bildern fremder Server per http://, Q2-05): ausblenden statt eines
  // leeren Rahmens mit Alternativtext als Link; der Inhalt selbst bleibt unverändert
  var bildWeg = function (img) {
    var huelle = img.closest(".blocks-gallery-item, .gallery-item, figure, .bild-ecke") || img;
    var link = img.parentNode && img.parentNode.tagName === "A" && img.parentNode.textContent.trim() === "" ? img.parentNode : null;
    (huelle !== img ? huelle : (link || img)).hidden = true;
  };
  $$(".inhalt img").forEach(function (img) {
    if (!img.getAttribute("src") || (img.complete && img.naturalWidth === 0 && !/\.svg(\?|$)/i.test(img.src))) bildWeg(img);
    else img.addEventListener("error", function () { bildWeg(img); }, { once: true });
  });

  // Link kopieren
  $$("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var txt = btn.getAttribute("data-copy") || location.href;
      var done = function () { var alt = btn.innerHTML; btn.innerHTML = "Kopiert"; setTimeout(function () { btn.innerHTML = alt; }, 1600); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done, done); else done();
    });
  });


  // Tamil TV: Stream erst nach Klick laden (Safari/iOS spielen HLS direkt, sonst Link zum Stream) – oder sofort bei Zustimmung
  function ladeStream(box, perKlick) {
    if (box.classList.contains("is-geladen")) return;
    var src = box.getAttribute("data-stream"), v = document.createElement("video");
    box.classList.add("is-geladen");
    if (v.canPlayType("application/vnd.apple.mpegurl")) {
      v.src = src; v.controls = true; v.autoplay = perKlick; v.playsInline = true; v.preload = perKlick ? "auto" : "metadata";
      v.style.width = "100%"; v.style.height = "100%";
      box.innerHTML = ""; box.appendChild(v);
    } else {
      box.innerHTML = '<a class="knopf" href="' + src.replace(/"/g, "") + '" target="_blank" rel="noopener">Stream öffnen</a>';
    }
  }
  $$(".player[data-stream]").forEach(function (box) {
    var btn = $(".play", box); if (!btn) return;
    btn.addEventListener("click", function () { ladeStream(box, true); });
  });

  // Zustimmung „externe_medien“: Videos und Streams ohne Klick laden (nur wenn das Plugin die Zustimmung anbietet)
  function externeMedien() {
    var z = window.tamilZustimmung;
    if (!z || !z.hat("externe_medien")) return;
    $$(".video-embed").forEach(function (box) { if ($(".video-load", box)) ladeVideo(box, false); });
    $$(".player[data-stream]").forEach(function (box) { if ($(".play", box)) ladeStream(box, false); });
  }
  document.addEventListener("tamil:zustimmung", externeMedien);
  externeMedien();

  // Zutaten abhaken
  $$(".rezept-zutaten li").forEach(function (li) { li.addEventListener("click", function () { li.classList.toggle("ist-ab"); }); });
})();

/* Zeile „Neu“: mit den Pfeilen durch die neuesten Schlagzeilen blättern (ohne Skript steht die erste da). */
(function () {
  "use strict";
  var zeile = document.querySelector("[data-neu]");
  if (!zeile) return;
  var punkte = Array.prototype.slice.call(zeile.querySelectorAll(".neu__liste li"));
  var pfeile = zeile.querySelector(".neu__pfeile");
  if (punkte.length < 2 || !pfeile) return;
  var i = 0;
  var zeige = function () { punkte.forEach(function (p, n) { p.classList.toggle("ist-da", n === i); }); };
  zeile.classList.add("neu--skript");
  pfeile.hidden = false;
  zeige();
  pfeile.addEventListener("click", function (e) {
    var knopf = e.target.closest("[data-neu-schritt]");
    if (!knopf) return;
    i = (i + parseInt(knopf.getAttribute("data-neu-schritt"), 10) + punkte.length) % punkte.length;
    zeige();
  });
})();

/* Bewegung (Theme 4.0.0): Karten, die beim Laden unter dem Bildschirm liegen, blenden beim ersten Erscheinen einmal
   ein. Nichts startet von selbst; mit „Bewegung reduzieren“ oder ohne IntersectionObserver passiert nichts. */
(function () {
  "use strict";
  var reduziert = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : { matches: true };
  if (reduziert.matches || !("IntersectionObserver" in window)) return;
  var hoch = window.innerHeight;
  var karten = Array.prototype.filter.call(document.querySelectorAll("main .karte"), function (k) {
    // was schon im Bild ist, steht sofort da; verborgene Karten (Stadtwahl, zugeklappte Monate) bleiben unberührt,
    // sonst erschienen sie später unsichtbar
    return k.getClientRects().length > 0 && k.getBoundingClientRect().top > hoch;
  });
  if (!karten.length) return;
  var zeige = function (k) { k.classList.remove("ein"); };
  var beob = new IntersectionObserver(function (eintraege) {
    eintraege.forEach(function (e) {
      if (!e.isIntersecting && e.boundingClientRect.top > 0) return;
      zeige(e.target);
      beob.unobserve(e.target);
    });
  }, { rootMargin: "0px 0px -6% 0px" });
  karten.forEach(function (k) { k.classList.add("ein"); beob.observe(k); });
  document.documentElement.classList.add("bewegt");
  // „Bewegung reduzieren“ bei offener Seite oder Druck: alles zeigen
  var alle = function () { karten.forEach(zeige); beob.disconnect(); };
  if (reduziert.addEventListener) reduziert.addEventListener("change", function () { if (reduziert.matches) alle(); });
  window.addEventListener("beforeprint", alle);
})();
