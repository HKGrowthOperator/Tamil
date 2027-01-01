/* Rezept zum Mitkochen (inc/rezept.php): Zutaten abhaken, Mengen für mehr oder weniger Personen, Bildschirm anlassen.
   Gespeichert wird nichts. */
(function () {
  "use strict";
  var BRUCH = { "½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3 };
  var ZAHL = "(?:\\d+\\s*[½¼¾⅓⅔]|\\d+\\s*/\\s*\\d+|\\d+(?:[.,]\\d+)?|[½¼¾⅓⅔])";
  var MENGE = new RegExp("^(\\s*(?:ca\\.\\s*|etwa\\s+)?)(" + ZAHL + ")(?:(\\s*(?:–|-|bis)\\s*)(" + ZAHL + "))?(?![\\d.,]*\\s*%)");
  var EIN = /^(\s*)(?:eine?[nr]?)\s+(?=\S)/i;

  function wert(t) {
    var m;
    t = t.trim();
    if ((m = /^(\d+)\s*\/\s*(\d+)$/.exec(t))) return m[2] === "0" ? 0 : m[1] / m[2];
    if ((m = /^(\d*)\s*([½¼¾⅓⅔])$/.exec(t))) return Number(m[1] || 0) + BRUCH[m[2]];
    return Number(t.replace(",", "."));
  }
  function schreib(n) {
    if (n >= 100) return String(Math.round(n / 5) * 5);
    if (n >= 10) return String(Math.round(n));
    var ganz = Math.floor(n + 0.001), rest = n - ganz, nah = null;
    if (Math.abs(rest) < 0.02) return String(ganz);
    Object.keys(BRUCH).forEach(function (z) { if (Math.abs(BRUCH[z] - rest) < 0.02) nah = z; });
    return nah ? (ganz ? ganz + nah : nah) : String(Math.round(n * 10) / 10 || 0.1).replace(".", ",");
  }
  function rechne(text, faktor) {
    if (faktor === 1) return text;
    if (MENGE.test(text)) {
      return text.replace(MENGE, function (_, vor, a, bis, b) { return vor + schreib(wert(a) * faktor) + (b ? bis + schreib(wert(b) * faktor) : ""); });
    }
    return text.replace(EIN, function (_, vor) { return vor + schreib(faktor) + " × "; });
  }
  function knopf(text, name) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "rezept-knopf"; b.textContent = text;
    if (name) b.setAttribute("aria-label", name);
    return b;
  }

  /* Bildschirm anlassen: endet mit dem Verlassen der Seite, beim Zurückkommen wieder an */
  var an = false, sperre = null;
  function halten() {
    return navigator.wakeLock.request("screen").then(function (s) { if (an) sperre = s; else s.release(); });
  }
  document.addEventListener("visibilitychange", function () { if (an && !document.hidden) halten().catch(function () {}); });
  function bildschirm() {
    var b = knopf("Bildschirm anlassen");
    b.setAttribute("aria-pressed", "false");
    b.addEventListener("click", function () {
      an = !an;
      (an ? halten() : Promise.resolve(sperre && sperre.release())).catch(function () { an = false; }).then(function () {
        b.setAttribute("aria-pressed", String(an));
        b.textContent = an ? "Bildschirm bleibt an" : "Bildschirm anlassen";
      });
    });
    return b;
  }

  document.querySelectorAll(".rezept-zutaten").forEach(function (liste, nr) {
    var texte = [];
    liste.querySelectorAll("li").forEach(function (li) {
      var feld = document.createElement("label"), kasten = document.createElement("input"), satz = document.createElement("span");
      kasten.type = "checkbox";
      while (li.firstChild) satz.appendChild(li.firstChild);
      feld.append(kasten, satz);
      li.appendChild(feld);
      li.classList.add("hat-feld");
      kasten.addEventListener("change", function () { li.classList.toggle("ist-ab", kasten.checked); });
      var lauf = document.createTreeWalker(satz, NodeFilter.SHOW_TEXT), k;
      while ((k = lauf.nextNode()) && !k.data.trim());
      if (k) texte.push([k, k.data]);
    });
    var leiste = document.createElement("div"), fuer = Number(liste.dataset.menge), jetzt = fuer;
    leiste.className = "rezept-leiste";
    if (fuer && texte.some(function (t) { return MENGE.test(t[1]); })) {
      var gruppe = document.createElement("div"), weniger = knopf("−", "Weniger " + liste.dataset.einheit), mehr = knopf("+", "Mehr " + liste.dataset.einheit);
      var zahl = document.createElement("output"), hinweis = document.createElement("p");
      gruppe.className = "rezept-menge"; gruppe.setAttribute("role", "group"); gruppe.setAttribute("aria-label", "Mengen umrechnen");
      hinweis.className = "rezept-hinweis"; hinweis.hidden = true;
      hinweis.textContent = "Mengen umgerechnet. Die Zeiten in der Zubereitung gelten für " + fuer + " " + liste.dataset.einheit + ".";
      var zeig = function (n) {
        jetzt = Math.min(24, Math.max(1, n));
        zahl.textContent = jetzt + " " + (jetzt === 1 ? liste.dataset.einheit.replace(/en$/, "") : liste.dataset.einheit);
        texte.forEach(function (t) { t[0].data = rechne(t[1], jetzt / fuer); });
        hinweis.hidden = jetzt === fuer;
        weniger.disabled = jetzt === 1; mehr.disabled = jetzt === 24;
      };
      weniger.addEventListener("click", function () { zeig(jetzt - 1); });
      mehr.addEventListener("click", function () { zeig(jetzt + 1); });
      gruppe.append(weniger, zahl, mehr);
      leiste.appendChild(gruppe);
      liste.after(hinweis);
      zeig(fuer);
    }
    if (!nr && "wakeLock" in navigator) leiste.appendChild(bildschirm());
    if (leiste.firstChild) liste.before(leiste);
  });
})();
