/* Tamil.de Theme – Hero der Startseite (template-parts/home/hero.php, Theme 4.1.0).
   Das Bild wechselt alle sechs Sekunden von selbst mit einer Wischbewegung zur Seite; es gibt keine Pfeile. Der Takt
   ist die Füllung des aktiven Strichs (eine CSS-Animation): Ist sie zu Ende, kommt der nächste Beitrag. Anhalten
   heißt, diese Animation anzuhalten; so laufen Anzeige und Wechsel nie auseinander.
   Angehalten wird beim Überfahren mit der Maus, bei Tastaturfokus im Hero, bei Berührung, bei unsichtbarem Tab und
   über den Knopf (der bleibt, bis er wieder gedrückt wird). Mit „Bewegung reduzieren“ gibt es keinen Wechsel von
   selbst und keine Wischbewegung; die Striche schalten dann sofort um. Ohne Skript steht der erste Beitrag. */
(function () {
  "use strict";
  var hero = document.querySelector("[data-hero]");
  if (!hero) return;
  var bilder = Array.prototype.slice.call(hero.querySelectorAll("[data-hero-bild]"));
  var texte = Array.prototype.slice.call(hero.querySelectorAll("[data-hero-text]"));
  var striche = Array.prototype.slice.call(hero.querySelectorAll("[data-hero-strich]"));
  var bedienung = hero.querySelector("[data-hero-bedienung]");
  var knopf = hero.querySelector("[data-hero-pause]");
  var spur = hero.querySelector(".hero__spur");
  var buehne = hero.querySelector(".hero__buehne");
  var textfeld = hero.querySelector("[data-hero-texte]");
  var zahl = bilder.length;
  if (zahl < 2 || !spur || !bedienung) return;

  var ruhig = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
  var aktiv = 0;
  // Gründe fürs Anhalten; läuft nur, wenn keiner gilt
  var halt = { knopf: false, maus: false, fokus: false, finger: false, tab: document.hidden, ruhig: ruhig.matches };

  function laeuft() {
    return !(halt.knopf || halt.maus || halt.fokus || halt.finger || halt.tab || halt.ruhig);
  }

  function zustand() {
    var an = laeuft();
    hero.classList.toggle("hero--laeuft", an);
    hero.classList.toggle("hero--ruhig", halt.ruhig);
    // Vorleser: solange es von selbst wechselt, wird nichts angesagt; steht es, wird der gewählte Beitrag angesagt
    if (textfeld) textfeld.setAttribute("aria-live", an ? "off" : "polite");
    if (knopf) {
      // gedrückt = angehalten; mit „Bewegung reduzieren“ gibt es keinen Wechsel, der Knopf entfällt
      knopf.hidden = halt.ruhig;
      knopf.setAttribute("aria-pressed", halt.knopf ? "true" : "false");
      knopf.setAttribute("aria-label", halt.knopf ? knopf.getAttribute("data-aus") : knopf.getAttribute("data-an"));
    }
  }

  function zeige(i, vonHand) {
    i = (i % zahl + zahl) % zahl;
    if (i === aktiv && !vonHand) return;
    aktiv = i;
    spur.style.transform = "translate3d(" + (-100 * i) + "%, 0, 0)";
    texte.forEach(function (t, n) {
      var an = n === i;
      t.classList.toggle("ist-aktiv", an);
      if (an) { t.removeAttribute("inert"); t.removeAttribute("aria-hidden"); }
      else { t.setAttribute("inert", ""); t.setAttribute("aria-hidden", "true"); }
    });
    striche.forEach(function (s, n) {
      if (n === i) s.setAttribute("aria-current", "true"); else s.removeAttribute("aria-current");
      // Füllung neu beginnen: Animation des Strichs zurücksetzen
      var f = s.firstElementChild;
      if (f) { f.style.animation = "none"; void f.offsetWidth; f.style.animation = ""; }
    });
    // die Bilder dahinter laden „lazy“: das nächste schon holen, bevor es hereinwischt
    var naechstes = bilder[(i + 1) % zahl].querySelector("img[loading=lazy]");
    if (naechstes) naechstes.loading = "eager";
    var dieses = bilder[i].querySelector("img[loading=lazy]");
    if (dieses) dieses.loading = "eager";
  }

  // Takt: die Füllung des aktiven Strichs ist zu Ende
  striche.forEach(function (s, n) {
    var f = s.firstElementChild;
    if (f) f.addEventListener("animationend", function () { if (n === aktiv && laeuft()) zeige(aktiv + 1); });
    s.addEventListener("click", function () { zeige(n, true); });
  });

  if (knopf) knopf.addEventListener("click", function () { halt.knopf = !halt.knopf; zustand(); });

  // Maus (nicht Finger): Überfahren hält an
  hero.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") { halt.maus = true; zustand(); } });
  hero.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") { halt.maus = false; zustand(); } });
  // Tastaturfokus im Hero hält an (ein Klick mit der Maus zählt über das Überfahren)
  hero.addEventListener("focusin", function (e) {
    var sichtbar = true;
    try { sichtbar = e.target.matches(":focus-visible"); } catch (f) { sichtbar = true; }
    if (sichtbar) { halt.fokus = true; zustand(); }
  });
  hero.addEventListener("focusout", function (e) {
    if (!hero.contains(e.relatedTarget)) { halt.fokus = false; zustand(); }
  });
  document.addEventListener("visibilitychange", function () { halt.tab = document.hidden; zustand(); });
  var ruhigNeu = function () { halt.ruhig = ruhig.matches; zustand(); };
  if (ruhig.addEventListener) ruhig.addEventListener("change", ruhigNeu);
  else if (ruhig.addListener) ruhig.addListener(ruhigNeu);

  // Finger: Berührung hält an; waagerecht wischen blättert (senkrecht scrollt die Seite wie immer)
  var start = null, fingerUhr = 0;
  buehne.addEventListener("touchstart", function (e) {
    clearTimeout(fingerUhr);
    halt.finger = true; zustand();
    var t = e.touches[0];
    start = { x: t.clientX, y: t.clientY };
  }, { passive: true });
  buehne.addEventListener("touchend", function (e) {
    var t = e.changedTouches[0];
    if (start && t) {
      var dx = t.clientX - start.x, dy = t.clientY - start.y;
      if (Math.abs(dx) > 40 && Math.abs(dx) > 1.5 * Math.abs(dy)) zeige(aktiv + (dx < 0 ? 1 : -1), true);
    }
    start = null;
    fingerUhr = setTimeout(function () { halt.finger = false; zustand(); }, 4000);
  }, { passive: true });
  buehne.addEventListener("touchcancel", function () { start = null; halt.finger = false; zustand(); }, { passive: true });

  bedienung.hidden = false;
  hero.classList.add("hero--bereit");
  zustand();
})();
