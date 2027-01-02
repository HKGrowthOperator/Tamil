/* „Merken“ im Artikel und die Liste unter /gemerkt/ (inc/merkliste.php). Alles bleibt im localStorage dieses Browsers
   (Schlüssel tamil_gemerkt, Neuestes zuerst, höchstens 100); keine Anfrage an den Server. */
(function () {
  "use strict";
  var SCHLUESSEL = "tamil_gemerkt", HOECHSTENS = 100;

  var eigen = function (adresse) {
    try { var u = new URL(adresse, location.href); return /^https?:$/.test(u.protocol) && u.origin === location.origin ? u.href : ""; } catch (e) { return ""; }
  };
  var lesen = function () {
    var liste;
    try { liste = JSON.parse(window.localStorage.getItem(SCHLUESSEL) || "[]"); } catch (e) { liste = []; }
    return Array.isArray(liste) ? liste.filter(function (a) { return a && typeof a.t === "string" && eigen(a.u); }) : [];
  };
  var schreiben = function (liste) {
    try { window.localStorage.setItem(SCHLUESSEL, JSON.stringify(liste.slice(0, HOECHSTENS))); return true; } catch (e) { return false; }
  };
  var drin = function (adresse) { return lesen().some(function (a) { return a.u === adresse; }); };
  var setzen = function (artikel, ja) {
    var rest = lesen().filter(function (a) { return a.u !== artikel.u; });
    return schreiben(ja ? [artikel].concat(rest) : rest);
  };
  var bau = function (art, klasse, text) {
    var el = document.createElement(art);
    if (klasse) el.className = klasse;
    if (text) el.textContent = text;
    return el;
  };

  // Knopf im Artikel
  Array.prototype.forEach.call(document.querySelectorAll("[data-merken]"), function (knopf) {
    var artikel, meldung = null;
    try { artikel = JSON.parse(knopf.getAttribute("data-merken")); } catch (e) { return; }
    var zeige = function () {
      var ja = drin(artikel.u);
      knopf.setAttribute("aria-pressed", ja ? "true" : "false");
      knopf.textContent = ja ? "Gemerkt" : "Merken";
    };
    zeige();
    window.addEventListener("storage", zeige); // in einem anderen Tab entfernt
    window.addEventListener("pageshow", zeige); // zurück aus der Liste
    knopf.addEventListener("click", function () {
      var ja = !drin(artikel.u), ging = setzen(artikel, ja);
      zeige();
      if (!meldung) {
        meldung = bau("p", "artikel__gemerkt");
        meldung.setAttribute("role", "status");
        (knopf.closest(".artikel__leiste") || knopf.parentNode).appendChild(meldung);
      }
      meldung.textContent = !ging ? "Dieser Browser erlaubt das Merken gerade nicht." : ja ? "Liegt in eurer Liste. " : "Aus der Liste genommen.";
      if (ging && ja) {
        var weg = bau("a", "", "Zur Liste");
        weg.href = knopf.getAttribute("data-liste");
        meldung.appendChild(weg);
      }
    });
  });

  // Liste
  var feld = document.querySelector("[data-gemerkt]");
  if (!feld) return;
  var zeile = document.querySelector("[data-gemerkt-zeile]"), leer = zeile ? zeile.textContent : "";
  var zaehle = function () {
    var n = lesen().length;
    if (zeile) zeile.textContent = !n ? leer : n === 1 ? "Ein Artikel für später." : n + " Artikel für später.";
  };
  var male = function () {
    var liste = lesen();
    feld.textContent = "";
    feld.classList.toggle("karten--eins", liste.length === 1);
    liste.forEach(function (a) {
      var eintrag = bau("li", "karten__eintrag"), karte = bau("article", "karte karte--zeile"), weg = bau("a", "anr imbild-anr");
      var rahmen = bau("div", "rahmen r169"), text = bau("div", "imbild"), meta = bau("p", "meta"), knopf = bau("button", "textlink gemerkt__weg", "Entfernen");
      weg.href = a.u;
      if (a.b && eigen(a.b)) {
        var bild = bau("img");
        bild.src = a.b; bild.alt = ""; bild.loading = "lazy"; bild.decoding = "async";
        bild.addEventListener("error", function () { bild.remove(); });
        rahmen.appendChild(bild);
      }
      if (a.r) meta.appendChild(bau("span", "meta__rubrik", a.r));
      if (a.m) { var tag = bau("time", "", a.m); tag.dateTime = a.d || ""; meta.appendChild(tag); }
      text.appendChild(meta);
      text.appendChild(bau("h2", "titel", a.t));
      rahmen.appendChild(text);
      weg.appendChild(rahmen);
      knopf.type = "button";
      knopf.setAttribute("aria-label", "Entfernen: " + a.t);
      // Die Karte bleibt bis zum nächsten Besuch stehen, damit ein Fehlgriff sich zurücknehmen lässt
      knopf.addEventListener("click", function () {
        var ja = eintrag.classList.contains("gemerkt__entfernt");
        if (!setzen(a, ja)) return;
        eintrag.classList.toggle("gemerkt__entfernt", !ja);
        knopf.textContent = ja ? "Entfernen" : "Wieder merken";
        knopf.setAttribute("aria-label", knopf.textContent + ": " + a.t);
        zaehle();
      });
      karte.appendChild(weg);
      karte.appendChild(knopf);
      eintrag.appendChild(karte);
      feld.appendChild(eintrag);
    });
    zaehle();
  };
  male();
  window.addEventListener("storage", function (e) { if (e.key === SCHLUESSEL) male(); });
  window.addEventListener("pageshow", function (e) { if (e.persisted) male(); });
})();
