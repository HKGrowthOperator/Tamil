/* Tamil.de Theme – Vorschläge in den Suchfeldern (Kopf, Suchseite, 404). Ohne Skript oder ohne Netz sucht das Formular
   wie bisher. Bedienung nach dem ARIA-Muster „Combobox“: Pfeiltasten wählen, Enter öffnet, Escape schließt. */
(function () {
  "use strict";
  document.querySelectorAll("form[role=search] input[name=s]").forEach(function (feld, nr) {
    var form = feld.form, liste = null, status = null, punkte = [], aktiv = -1, uhr = 0, anfrage = null, gemerkt = {};

    function bauen() {
      if (liste) return;
      liste = document.createElement("ul");
      liste.id = "suchliste-" + nr;
      liste.className = "suchliste";
      liste.setAttribute("role", "listbox");
      liste.setAttribute("aria-label", "Vorschläge");
      liste.hidden = true;
      status = document.createElement("span");
      status.className = "nur-vorlesen";
      status.setAttribute("role", "status");
      form.append(liste, status);
      form.classList.add("hat-suchliste");
      feld.setAttribute("role", "combobox");
      feld.setAttribute("aria-autocomplete", "list");
      feld.setAttribute("aria-expanded", "false");
      feld.setAttribute("aria-controls", liste.id);
      feld.setAttribute("autocomplete", "off");
      // pointerdown nähme dem Feld den Fokus, die Liste wäre vor dem Klick weg
      liste.addEventListener("pointerdown", function (e) { if (e.pointerType === "mouse") e.preventDefault(); });
    }
    function zu() {
      if (!liste) return;
      liste.hidden = true;
      feld.setAttribute("aria-expanded", "false");
      waehle(-1);
    }
    function waehle(i) {
      aktiv = i;
      punkte.forEach(function (p, j) { p.setAttribute("aria-selected", j === i ? "true" : "false"); });
      if (i > -1) { feld.setAttribute("aria-activedescendant", punkte[i].id); punkte[i].scrollIntoView({ block: "nearest" }); } else feld.removeAttribute("aria-activedescendant");
    }
    function eintrag(text, klein, url) {
      var li = document.createElement("li"), a = document.createElement("a");
      li.id = liste.id + "-" + punkte.length;
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      a.href = url;
      a.tabIndex = -1;
      a.textContent = text;
      if (klein) { var s = document.createElement("small"); s.textContent = klein; a.append(s); }
      li.append(a);
      liste.append(li);
      punkte.push(li);
    }
    function zeige(wort, daten) {
      if (document.activeElement !== feld || feld.value.trim() !== wort) return;
      var ziel = function (s) { return form.action + (form.action.indexOf("?") > -1 ? "&" : "?") + "s=" + encodeURIComponent(s); };
      liste.textContent = "";
      punkte = [];
      if (daten.vorschlag) eintrag("Meintet ihr „" + daten.vorschlag + "“?", "", ziel(daten.vorschlag));
      daten.treffer.forEach(function (t) { eintrag(t.titel, t.art, t.url); });
      if (daten.treffer.length > 5) eintrag("Alle Treffer zu „" + wort + "“", "", ziel(wort));
      waehle(-1);
      liste.hidden = !punkte.length;
      feld.setAttribute("aria-expanded", punkte.length ? "true" : "false");
      status.textContent = punkte.length ? (punkte.length === 1 ? "1 Vorschlag" : punkte.length + " Vorschläge") : "Keine Vorschläge";
    }
    function lade() {
      var wort = feld.value.trim();
      if (wort.length < 2 || wort.length > 80) { zu(); return; }
      if (gemerkt[wort]) { zeige(wort, gemerkt[wort]); return; }
      if (anfrage) anfrage.abort();
      anfrage = new AbortController();
      fetch(window.tamilSuche + (window.tamilSuche.indexOf("?") > -1 ? "&" : "?") + "s=" + encodeURIComponent(wort), { signal: anfrage.signal, credentials: "omit" })
        .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
        .then(function (d) { gemerkt[wort] = d; zeige(wort, d); })
        .catch(function (f) { if (!f || f.name !== "AbortError") zu(); });
    }

    feld.addEventListener("focus", bauen);
    feld.addEventListener("input", function () { bauen(); clearTimeout(uhr); uhr = setTimeout(lade, 180); });
    feld.addEventListener("keydown", function (e) {
      if (e.isComposing || !liste) return;
      var offen = !liste.hidden;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        if (!offen) { if (e.key === "ArrowDown") lade(); return; }
        e.preventDefault();
        var n = punkte.length, neu = aktiv + (e.key === "ArrowDown" ? 1 : -1);
        waehle(neu >= n ? -1 : neu < -1 ? n - 1 : neu);
      } else if (e.key === "Enter" && offen && aktiv > -1) {
        e.preventDefault();
        punkte[aktiv].firstChild.click();
      } else if (e.key === "Escape" && offen) {
        e.preventDefault();
        zu();
      }
    });
    form.addEventListener("focusout", function (e) { if (!e.relatedTarget || !form.contains(e.relatedTarget)) setTimeout(function () { if (document.activeElement !== feld) zu(); }, 150); });
    form.addEventListener("submit", function () { clearTimeout(uhr); if (anfrage) anfrage.abort(); zu(); });
    if (document.activeElement === feld) bauen(); // Suchseite mit autofocus
  });
})();
