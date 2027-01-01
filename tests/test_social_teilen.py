"""Knopf „Teilen“ auf /social: am Handy öffnet er das Teilen-Menü des Geräts (Web Share API Level 2) mit Bild(ern)
und Text – eine Bedienhilfe fürs Posten von Hand (WhatsApp-Kanal, Instagram-Story, Karussell), kein automatisches
Posten. Ohne Unterstützung bleibt der Knopf verborgen, sichtbar ist der Hinweis auf „Kopieren“ und „Bild sichern“.
„Als gepostet markieren“ wird nach dem Teilen nur angeboten, nie selbst ausgelöst.

Der Browser-Test läuft mit Node, Playwright und Chromium gegen ein lokales Cockpit (sonst übersprungen).
"""

import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import threading
from datetime import datetime, timezone

import pytest

from test_social import LANG, FakeWP, NUTZER, app, login, post, settings, store, zeilen  # noqa: F401

from news_radar.social import ablauf

APP_JS = pathlib.Path(__file__).parents[1] / "news_radar" / "web" / "static" / "app.js"
TEMPLATE = pathlib.Path(__file__).parents[1] / "news_radar" / "web" / "templates" / "social.html"


@pytest.fixture
def app_lang(app, store, settings):
    """Zusätzlich ein langer Beitrag: Instagram-Paket mit Karussell-Folien."""
    lang = {**post(92, titel=LANG["title"]["rendered"], rubrik="kultur", jetzt=datetime.now(timezone.utc)),
            "content": LANG["content"]}
    ablauf.erkennen(store, settings, FakeWP([lang]), datetime.now(timezone.utc))
    return app


def _knoepfe(seite: str) -> list[dict]:
    out = []
    for m in re.finditer(r"<button [^>]*data-teilen='([^']*)'[^>]*>([^<]*)</button>", seite):
        tag = m.group(0)
        out.append({"dateien": json.loads(html.unescape(m.group(1))), "text": m.group(2), "tag": tag,
                    "quelle": re.search(r'data-teilen-text="([^"]+)"', tag).group(1),
                    "modus": re.search(r'data-teilen-modus="([^"]+)"', tag).group(1),
                    "danach": (re.search(r'data-teilen-danach="([^"]+)"', tag) or [None, None])[1]})
    return out


def test_knoepfe_mit_route_textquelle_und_verborgen_bis_js(app_lang, store):
    client, _ = login(app_lang, "priya")
    seite = client.get("/social").get_data(as_text=True)
    knoepfe = _knoepfe(seite)
    assert knoepfe and all(" hidden " in k["tag"] for k in knoepfe)   # ohne Web Share bleibt alles beim Alten
    assert seite.count("data-teilen-ersatz") == 2
    wa = zeilen(store, wp_post_id=80, kanal="whatsapp")[0]
    ig = zeilen(store, wp_post_id=92, kanal="instagram")[0]
    # WhatsApp im Paket: Kanalbild + Text, danach wird „als gepostet markieren“ angeboten (verborgenes Formular)
    paket_wa = next(k for k in knoepfe if k["quelle"] == f"#paket-{wa['id']}")
    assert paket_wa["modus"] == "mit" and paket_wa["danach"] == f"#gepostet-paket-{wa['id']}"
    assert paket_wa["dateien"] == [{"url": f"/social/{wa['id']}/datei/{wa['bild_datei']}",
                                    "name": "tamil-de-80-whatsapp-1080x1080.jpg"}]
    form = re.search(rf'<form [^>]*id="gepostet-paket-{wa["id"]}"[^>]*>', seite).group(0)
    assert " hidden" in form and f'action="/social/{wa["id"]}/gepostet"' in form and "data-confirm" in form
    assert re.search(rf'id="gepostet-paket-{wa["id"]}"[^>]*>\s*<input type="hidden" name="_csrf" value="[^"]+"', seite)
    # WhatsApp-Entwürfe: dieselbe Hilfe, danach der vorhandene Knopf
    entwurf = next(k for k in knoepfe if k["quelle"] == f"#wa-{wa['id']}")
    assert entwurf["dateien"][0]["url"] == f"/social/{wa['id']}/bild" and entwurf["danach"] == f"#gepostet-{wa['id']}"
    # Instagram: Story und Karussell (alle Folien in Reihenfolge), Text wird kopiert statt mitgeschickt
    paket = json.loads(ig["paket"])
    folien = [b for b in paket["bilder"] if b["rolle"] == "karussell"]
    karussell = next(k for k in knoepfe if k["text"].startswith("Karussell teilen"))
    assert karussell["quelle"] == f"#paket-{ig['id']}" and karussell["modus"] == "kopieren"
    assert [d["url"] for d in karussell["dateien"]] == [f"/social/{ig['id']}/datei/{b['datei']}" for b in folien]
    assert [d["name"] for d in karussell["dateien"]] == [f"tamil-de-92-karussell-{n}-1080x1350.jpg"
                                                        for n in range(1, len(folien) + 1)]
    assert f"({len(folien)} Folien)" in karussell["text"]
    story = next(k for k in knoepfe if k["text"] == "Story teilen" and k["quelle"] == f"#paket-{ig['id']}")
    assert story["dateien"][0]["name"] == "tamil-de-92-story-1080x1920.jpg"
    # Facebook geht nach Regelwerk automatisch: kein Teilen-Knopf
    fb = zeilen(store, wp_post_id=80, kanal="facebook")[0]
    assert not any(k["quelle"] == f"#paket-{fb['id']}" for k in knoepfe)
    # jede Route liefert das Bild unter genau diesem Namen
    for k in knoepfe:
        for d in k["dateien"]:
            antwort = client.get(d["url"] + "?download=1")
            assert antwort.status_code == 200 and antwort.mimetype == "image/jpeg", d
            if "/datei/" in d["url"]:
                assert d["name"] in antwort.headers["Content-Disposition"]
    assert wa["status"] == "entwurf"


def test_leser_bekommt_kein_gepostet_angebot(app, store):
    client, _ = login(app, "lena")
    seite = client.get("/social").get_data(as_text=True)
    assert "data-teilen=" in seite and "data-teilen-danach" not in seite and "gepostet-paket-" not in seite


def test_kein_inline_code_im_template_und_teilen_nur_in_app_js():
    vorlage = TEMPLATE.read_text(encoding="utf-8")
    assert not re.search(r"\son[a-z]+\s*=", vorlage) and "<script" not in vorlage and "javascript:" not in vorlage
    js = APP_JS.read_text(encoding="utf-8")
    assert "navigator.canShare" in js and "navigator.share" in js and "button[data-teilen]" in js
    assert not re.search(r"\b(eval|new Function|innerHTML\s*=\s*[^;]*(teilen|meldung))", js.split("// Social: „Teilen“")[1])
    assert "requestSubmit" not in js.split("// Social: „Teilen“")[1]   # markiert nie selbst als gepostet


# ---- Browser: Chromium mit und ohne Web Share --------------------------------------------------------------------

NODE = r"""
const { chromium } = require("playwright");
(async () => {
  const basis = process.env.BASIS, modus = process.env.MODUS;
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  if (modus === "ohne") {
    await ctx.addInitScript(() => { delete Navigator.prototype.share; delete Navigator.prototype.canShare; });
  } else {
    await ctx.addInitScript(() => {
      window.__geteilt = [];
      Navigator.prototype.canShare = function (d) { return !!(d && d.files && d.files.length && d.files.length <= 10); };
      Navigator.prototype.share = function (d) {
        window.__geteilt.push({ namen: d.files.map((f) => f.name), typen: d.files.map((f) => f.type),
                                groessen: d.files.map((f) => f.size), text: d.text || "" });
        return Promise.resolve();
      };
    });
  }
  const page = await ctx.newPage();
  const fehler = [];
  page.on("console", (m) => m.type() === "error" && fehler.push(m.text()));
  page.on("pageerror", (e) => fehler.push(String(e)));
  await page.goto(basis + "/login");
  await page.fill('input[name="user"]', process.env.NUTZER);
  await page.fill('input[name="password"]', process.env.PASSWORT);
  await Promise.all([page.waitForNavigation(), page.click("form button")]);
  await page.goto(basis + "/social", { waitUntil: "networkidle" });
  const ergebnis = { fehler };
  ergebnis.knoepfe_sichtbar = await page.locator("button[data-teilen]:visible").count();
  ergebnis.knoepfe = await page.locator("button[data-teilen]").count();
  ergebnis.ersatz_sichtbar = await page.locator("[data-teilen-ersatz]:visible").count();
  if (modus === "mit") {
    const wa = page.locator(`button[data-teilen-text="#paket-${process.env.WA_ID}"]`);
    const form = page.locator(`#gepostet-paket-${process.env.WA_ID}`);
    ergebnis.form_vorher = await form.isVisible();
    await wa.click();
    await page.waitForFunction(() => window.__geteilt.length === 1);
    ergebnis.form_nachher = await form.isVisible();
    await page.locator("button[data-teilen]", { hasText: "Karussell teilen" }).click();
    await page.waitForFunction(() => window.__geteilt.length === 2);
    ergebnis.geteilt = await page.evaluate(() => window.__geteilt);
  }
  console.log(JSON.stringify(ergebnis));
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ absturz: String(e) })); process.exit(1); });
"""


@pytest.fixture
def cockpit(app_lang):
    if (not shutil.which("node")
            or subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, check=False).returncode):
        pytest.skip("Node mit Playwright fehlt")
    from werkzeug.serving import make_server

    srv = make_server("127.0.0.1", 0, app_lang, threaded=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def _browser(basis, modus, **env):
    lauf = subprocess.run(["node", "-e", NODE], capture_output=True, text=True, timeout=120, check=False,
                          env={**os.environ, "BASIS": basis, "MODUS": modus, "NUTZER": "priya",
                               "PASSWORT": NUTZER["priya"][0], **env})
    zeile = (lauf.stdout.strip().splitlines() or ["{}"])[-1]
    daten = json.loads(zeile)
    if "absturz" in daten and ("Executable doesn't exist" in daten["absturz"] or "browserType.launch" in daten["absturz"]):
        pytest.skip(f"Chromium fehlt: {daten['absturz'][:120]}")
    assert "absturz" not in daten, daten
    return daten


def test_browser_ohne_web_share_kein_konsolenfehler_und_ersatz_sichtbar(cockpit):
    d = _browser(cockpit, "ohne")
    assert d["fehler"] == []
    assert d["knoepfe"] >= 4 and d["knoepfe_sichtbar"] == 0 and d["ersatz_sichtbar"] == 2


def test_browser_mit_web_share_teilt_bilder_und_bietet_gepostet_an(cockpit, store):
    wa = zeilen(store, wp_post_id=80, kanal="whatsapp")[0]
    d = _browser(cockpit, "mit", WA_ID=str(wa["id"]))
    assert d["fehler"] == [] and d["knoepfe_sichtbar"] == d["knoepfe"] and d["ersatz_sichtbar"] == 0
    assert d["form_vorher"] is False and d["form_nachher"] is True
    erst, karussell = d["geteilt"]
    assert erst["namen"] == ["tamil-de-80-whatsapp-1080x1080.jpg"] and erst["typen"] == ["image/jpeg"]
    assert erst["groessen"][0] > 1000 and "https://www.tamil.de/beitrag-80/" in erst["text"]
    n = len(karussell["namen"])
    assert n >= 4 and karussell["namen"] == [f"tamil-de-92-karussell-{i}-1080x1350.jpg" for i in range(1, n + 1)]
    assert karussell["text"] == ""   # Instagram: Text liegt in der Zwischenablage, geteilt werden nur die Folien
    # nichts wurde automatisch markiert
    assert zeilen(store, wp_post_id=80, kanal="whatsapp")[0]["status"] == "entwurf"


# ---- Befunde aus dem Code-Review ------------------------------------------------------------------------------

def test_kaputte_paketeintraege_brechen_weder_seite_noch_dateinamen():
    import json

    from news_radar.social import aktionen
    z = {"id": 1, "kanal": "instagram", "wp_post_id": None, "bild_datei": "", "paket": json.dumps({"bilder": [
        {"rolle": "karussell", "datei": "social-" + "a" * 32 + ".jpg", "groesse": "1080x1350"},  # Folie ohne nr
        {"rolle": "karussell", "datei": "social-" + "b" * 32 + ".jpg", "groesse": "1080x1350", "nr": 2},
        {"rolle": "feed\r\nX-Kopf: 1", "datei": "social-" + "c" * 32 + ".jpg", "groesse": "1080x1350"}]})}
    bilder = aktionen.paket(z)["bilder"]
    assert [b.get("nr") for b in bilder if b["rolle"] == "karussell"] == [2]
    assert all(b["rolle"].isalpha() and b["rolle"].islower() for b in bilder)
    assert all(b["name"].startswith("tamil-de-beitrag-") and "\n" not in b["name"] for b in bilder)


def test_alte_whatsapp_zeile_ohne_paket_hat_das_kanalformat():
    from news_radar.social import aktionen
    b = aktionen.paket({"id": 2, "kanal": "whatsapp", "wp_post_id": 9, "bild_datei": "social-" + "d" * 32 + ".jpg",
                        "paket": None})["bilder"][0]
    assert b["groesse"] == "1080x1080" and b["name"] == "tamil-de-9-whatsapp-1080x1080.jpg"
