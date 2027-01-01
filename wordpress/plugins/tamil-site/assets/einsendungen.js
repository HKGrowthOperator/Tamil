/* Formulare „Einsenden“ (includes/einsendungen-formular.php): große Fotos vor dem Senden verkleinern, Doppelklick
   abfangen. Ohne Skript geht alles wie bisher; verbindlich prüft der Server. */
(function () {
  "use strict";
  var KANTE = 2400, OHNE = 1.5 * 1024 * 1024; // kleinere Dateien bleiben unverändert

  function groesse(bytes) {
    return bytes < 1e6 ? Math.max(1, Math.round(bytes / 1024)) + " KB" : (bytes / 1048576).toFixed(1).replace(".", ",") + " MB";
  }

  // Foto im Browser neu speichern: gedreht wie aufgenommen, höchstens 2400 px. Aufnahmeort und Kamera bleiben auf dem Gerät.
  function verkleinern(datei) {
    return createImageBitmap(datei, { imageOrientation: "from-image" }).then(function (bild) {
      var mass = Math.min(1, KANTE / Math.max(bild.width, bild.height));
      if (mass === 1 && datei.size <= OHNE) { bild.close(); return datei; }
      var flaeche = document.createElement("canvas");
      flaeche.width = Math.round(bild.width * mass);
      flaeche.height = Math.round(bild.height * mass);
      var stift = flaeche.getContext("2d");
      stift.fillStyle = "#fff";
      stift.fillRect(0, 0, flaeche.width, flaeche.height);
      stift.drawImage(bild, 0, 0, flaeche.width, flaeche.height);
      bild.close();
      return new Promise(function (fertig) { flaeche.toBlob(fertig, "image/jpeg", 0.88); }).then(function (neu) {
        if (!neu || neu.size >= datei.size) { return datei; }
        return new File([neu], datei.name.replace(/\.[^.]*$/, "") + ".jpg", { type: "image/jpeg" });
      });
    });
  }

  document.querySelectorAll(".tf-formular").forEach(function (formular) {
    var laeuft = Promise.resolve(), knopf = formular.querySelector(".tf-senden"), text = knopf.textContent, gesendet = false;
    var feld = formular.querySelector('input[type="file"]');
    if (feld && window.createImageBitmap && window.DataTransfer) {
      var stand = document.createElement("span");
      stand.className = "tf-hilfe tf-bildstand";
      stand.setAttribute("role", "status");
      feld.insertAdjacentElement("afterend", stand);
      feld.addEventListener("change", function () {
        var datei = feld.files[0];
        stand.textContent = "";
        if (!datei || !/^image\//.test(datei.type)) { return; }
        stand.textContent = "Das Bild wird vorbereitet …";
        laeuft = verkleinern(datei).then(function (neu) {
          if (feld.files[0] !== datei) { return; } // inzwischen ein anderes gewählt
          if (neu !== datei) {
            var korb = new DataTransfer();
            korb.items.add(neu);
            feld.files = korb.files;
          }
          stand.textContent = "Bild bereit, " + groesse(neu.size) + ".";
        }).catch(function () { stand.textContent = ""; }); // nicht lesbar: unverändert senden, der Server sagt, was fehlt
      });
    }
    formular.addEventListener("submit", function (e) {
      e.preventDefault();
      if (gesendet) { return; }
      gesendet = true;
      knopf.setAttribute("aria-disabled", "true");
      knopf.textContent = "Wird gesendet …";
      laeuft.then(function () { HTMLFormElement.prototype.submit.call(formular); });
    });
    window.addEventListener("pageshow", function (e) { // mit „Zurück“ wieder da
      if (e.persisted) { gesendet = false; knopf.removeAttribute("aria-disabled"); knopf.textContent = text; }
    });
  });
})();
