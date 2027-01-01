"""Bildnachweise im Altbestand nachtragen (Übergabe 6b): Trockenlauf als Standard, Schreiben nur über den Client des
Plugins tamil-radar (hier ein Fake, nie das Netz), nur fehlende Felder, Stopp-Schalter, Protokoll."""

import json

import pytest

from news_radar import bildnachweis, lizenz, schalter
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import repo

RB_SEITE = "https://commons.wikimedia.org/wiki/File:Sri_Ganesha_Hindutempel_1_Berlin_2026.jpg"
COMMONS_SEITE = "https://commons.wikimedia.org/wiki/File:Thaipusam_Zurich_2019.jpg"


UPLOADS = "https://tamil-web.example/wp-content/uploads/2026/12/"
# Beitragsbild in WordPress wie vom Plugin hochgeladen (WordPress hängt bei großen Bildern „-scaled“ an)
BILDER = {"rb": UPLOADS + "s30-deepavali-e1-abcd1234-scaled.jpg", "co": UPLOADS + "thaipusam-e2-1234abcd.jpg",
          "ln": UPLOADS + "x-e3-1.jpg", "an": UPLOADS + "s33-y.jpg"}


class FakeClient:
    def __init__(self, meta: dict | None = None, bilder: dict | None = None):
        self.meta = meta or {}
        self.bilder = {**BILDER, **(bilder or {})}
        self.aufrufe: list[tuple] = []

    def get(self, uid):
        self.aufrufe.append(("get", uid))
        if uid not in self.meta:
            return None
        return {"id": 1, "featured_media": 55 if self.bilder.get(uid) else 0, "bild_url": self.bilder.get(uid, ""),
                "meta": dict(self.meta.get(uid, {}))}

    def update(self, uid, payload):
        self.aufrufe.append(("update", uid, payload))
        self.meta[uid].update(payload["meta"])
        return {"id": 1}


def _beitrag(store, uid, *, bild_datei, credit, story_id=None, wp=True):
    did = store.insert_draft({"uid": uid, "titel": f"Beitrag {uid}", "kategorie": "community", "story_id": story_id,
                              "bild_datei": bild_datei, "bild_credit": credit, "bild_origin": "commons"})
    if wp:
        store.mark_published(did, 1000 + did, f"https://tamil-web.example/{uid}/")
    return did


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "r.db") as s:
        # 1: Rückblick (Story-ID aus dem Präfix s30- im Dateinamen, nicht aus story_id)
        _beitrag(s, "rb", bild_datei="s30-deepavali-e1-abcd1234.jpg",
                 credit="Foto: 18quirl08 / Wikimedia Commons, CC BY-SA 4.0")
        # 2: Commons-Datensatz in assets (mit Originalmaßen)
        d2 = _beitrag(s, "co", bild_datei="thaipusam-e2-1234abcd.jpg",
                      credit="Foto: Anna K. / Wikimedia Commons, CC BY-SA 4.0", story_id=7)
        repo.asset_anlegen(s, datei="thaipusam-e2-1234abcd.jpg", herkunft="commons", story_id=7, draft_id=d2,
                           sha256="ab", rechteinhaber="Anna K.", urheber="Anna K.", lizenz_kuerzel="cc-by-sa-4.0",
                           lizenz_url="https://creativecommons.org/licenses/by-sa/4.0/", quelle_url=COMMONS_SEITE,
                           attribution="Foto: Anna K. / Wikimedia Commons, CC BY-SA 4.0", original_breite=4000,
                           original_hoehe=2500)
        # 3: nur Lizenzname im Nachweis
        _beitrag(s, "ln", bild_datei="x-e3.jpg", credit="Foto: B. / Wikimedia Commons, CC BY 2.0", story_id=8)
        # 4: Bildkarte – nichts nachzutragen; 5: nicht in WordPress
        _beitrag(s, "ka", bild_datei="k-e4.jpg", credit="Grafik: Tamil.de")
        _beitrag(s, "nw", bild_datei="s30-x.jpg", credit="Foto: 18quirl08 / Wikimedia Commons, CC BY-SA 4.0", wp=False)
        # 6: Rückblick-Story, aber anderer Nachweis am Entwurf: Dateiseite wird nicht geraten
        _beitrag(s, "an", bild_datei="s33-y.jpg", credit="Foto: Jemand anderes / Wikimedia Commons, CC BY-SA 4.0")
        yield s


def test_kandidaten_und_herkunft_der_werte(store):
    liste = {e["uid"]: e for e in bildnachweis.kandidaten(store)}  # echte rueckblick.json
    assert set(liste) == {"rb", "co", "ln", "an"}
    assert liste["rb"]["story_id"] == 30 and liste["rb"]["herkunft"] == "rueckblick.json"
    assert liste["rb"]["meta"] == {"bild_quelle_url": RB_SEITE, "bild_lizenz": "cc-by-sa-4.0",
                                   "bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/"}
    assert liste["co"]["herkunft"].startswith("assets #") and liste["co"]["meta"] == {
        "bild_lizenz": "cc-by-sa-4.0", "bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "bild_quelle_url": COMMONS_SEITE, "bild_breite": 4000, "bild_hoehe": 2500}
    assert liste["ln"]["meta"] == {"bild_lizenz_url": "https://creativecommons.org/licenses/by/2.0/"}
    assert liste["an"]["meta"] == {"bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/"}


def test_trockenlauf_ruft_nichts_auf_und_aendert_nichts(store):
    client = FakeClient({"rb": {}})
    vorher = store.db.execute("SELECT COUNT(*) FROM editorial_actions").fetchone()[0]
    ergebnis = bildnachweis.nachtragen(store, client=client)
    assert ergebnis["trocken"] and ergebnis["gesendet"] == 0 and len(ergebnis["beitraege"]) == 4
    assert client.aufrufe == []
    assert store.db.execute("SELECT COUNT(*) FROM editorial_actions").fetchone()[0] == vorher


def test_schreiben_nur_fehlende_felder_mit_protokoll(store):
    client = FakeClient({"rb": {"bild_lizenz": "cc-by-sa-4.0", "bild_credit": "Foto: 18quirl08 / Wikimedia Commons"},
                         "co": {"bild_quelle_url": COMMONS_SEITE, "bild_lizenz": "cc-by-sa-4.0",
                                "bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                                "bild_breite": 4000, "bild_hoehe": 2500},
                         "ln": {"bild_lizenz_url": ""}})
    ergebnis = bildnachweis.nachtragen(store, client=client, schreiben=True, von="luis")
    updates = {a[1]: a[2] for a in client.aufrufe if a[0] == "update"}
    assert updates == {"rb": {"meta": {"bild_quelle_url": RB_SEITE,
                                       "bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/"}},
                       "ln": {"meta": {"bild_lizenz_url": "https://creativecommons.org/licenses/by/2.0/"}}}
    status = {e["uid"]: e["ergebnis"] for e in ergebnis["beitraege"]}
    assert status == {"rb": "gesendet", "co": "schon vollständig", "ln": "gesendet", "an": "nicht gefunden"}
    zeilen = [dict(r) for r in store.db.execute(
        "SELECT * FROM editorial_actions WHERE aktion = 'bildnachweis_nachgetragen' ORDER BY id")]
    assert len(zeilen) == 2 and all(z["kanal"] == "website" and z["wer"] == "luis" for z in zeilen)
    assert zeilen[0]["wp_post_id"] and "bild_quelle_url" in zeilen[0]["notiz"]


def test_stopp_schalter_haelt_vor_dem_ersten_aufruf(store):
    schalter.setzen(store, "website", True, wer="luis", grund="Test")
    client = FakeClient({"rb": {}, "ln": {}})
    with pytest.raises(schalter.Gestoppt):
        bildnachweis.nachtragen(store, client=client, schreiben=True)
    assert client.aufrufe == []


def test_rueckblick_fehlt_oder_kaputt(tmp_path, store):
    (tmp_path / "rb.json").write_text("{kaputt")
    assert bildnachweis.rueckblick_laden(tmp_path / "rb.json") == {}
    liste = {e["uid"]: e for e in bildnachweis.kandidaten(store, rueckblick={})}
    assert liste["rb"]["meta"] == {"bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/"}


@pytest.mark.parametrize("text,kuerzel", [
    ("Foto: X / Wikimedia Commons, CC BY-SA 4.0", "cc-by-sa-4.0"), ("Foto: X, CC BY 2.0, zugeschnitten", "cc-by-2.0"),
    ("Foto: X / Wikimedia Commons, CC0", "cc0-1.0"), ("Foto: X / Wikimedia Commons, gemeinfrei", ""),
    ("Grafik: Tamil.de", ""),
])
def test_kuerzel_aus_nachweis(text, kuerzel):
    assert bildnachweis.kuerzel_aus_nachweis(text) == kuerzel
    if kuerzel:
        assert lizenz.lizenz_url(kuerzel)


def test_cli_standard_ist_trockenlauf(tmp_path, monkeypatch, capsys):
    from news_radar.__main__ import main

    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD"):
        monkeypatch.setenv(var, "")
    monkeypatch.setenv("RADAR_DATA_DIR", str(tmp_path))
    with Store(load_settings().db_path) as s:
        _beitrag(s, "rb", bild_datei="s30-a.jpg", credit="Foto: 18quirl08 / Wikimedia Commons, CC BY-SA 4.0")
    assert main(["bildnachweis", "nachtragen"]) == 0
    out = capsys.readouterr().out
    assert "Trockenlauf" in out and RB_SEITE in out
    assert main(["bildnachweis", "nachtragen", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["trocken"] is True
    assert main(["bildnachweis", "nachtragen", "--schreiben"]) == 1  # ohne WordPress-Zugang nichts gesendet


@pytest.mark.parametrize("bild_url", [UPLOADS + "neues-foto-vom-fest.jpg", "", UPLOADS + "s30-deepavali-e1-x.jpg"])
def test_bild_in_wp_geaendert_nichts_gesendet(store, bild_url):
    """Beitragsbild in WordPress ausgetauscht (oder entfernt): der Nachweis gehört zum alten Bild – nichts senden."""
    client = FakeClient({"rb": {}, "ln": {}}, bilder={"rb": bild_url})
    ergebnis = bildnachweis.nachtragen(store, client=client, schreiben=True, von="luis")
    status = {e["uid"]: e["ergebnis"] for e in ergebnis["beitraege"]}
    assert status["rb"] == "Bild geändert" and status["ln"] == "gesendet"
    assert [a[1] for a in client.aufrufe if a[0] == "update"] == ["ln"]
    assert ergebnis["gesendet"] == 1
    notizen = [r[0] for r in store.db.execute(
        "SELECT notiz FROM editorial_actions WHERE aktion = 'bildnachweis_nachgetragen'")]
    assert len(notizen) == 1


@pytest.mark.parametrize("datei,url,gleich", [
    ("s30-a.jpg", UPLOADS + "s30-a.jpg", True),
    ("s30-a.jpg", UPLOADS + "s30-a-1.jpg", True),
    ("s30-a.jpg", UPLOADS + "s30-a-scaled.jpg", True),
    ("s30-a.jpg", UPLOADS + "s30-a-1200x675.jpg?ver=2", True),
    ("S30-A.jpg", UPLOADS + "s30-a-2-scaled.jpg", True),
    ("s30-a.jpg", UPLOADS + "s30-ab.jpg", False),
    ("s30-a.jpg", UPLOADS + "s30-a-fest.jpg", False),
    ("s30-a.jpg", "", False),
    ("", UPLOADS + "s30-a.jpg", False),
])
def test_bild_gleich(datei, url, gleich):
    assert bildnachweis.bild_gleich(datei, url) is gleich


def test_protokollfehler_bricht_nicht_ab_und_sendet_nichts_unprotokolliert(store, monkeypatch):
    """Scheitert die Protokollzeile, geht für diesen Beitrag nichts hinaus; der Lauf geht mit dem nächsten weiter."""
    echt = repo.aktion

    def aktion(s, **kw):
        if kw.get("draft_id") == store.db.execute("SELECT id FROM drafts WHERE uid = 'rb'").fetchone()[0]:
            raise RuntimeError("Datenbank gesperrt")
        return echt(s, **kw)

    monkeypatch.setattr(repo, "aktion", aktion)
    client = FakeClient({"rb": {}, "ln": {}})
    ergebnis = bildnachweis.nachtragen(store, client=client, schreiben=True)
    status = {e["uid"]: e["ergebnis"] for e in ergebnis["beitraege"]}
    assert status["rb"] == "fehler" and status["ln"] == "gesendet"
    assert [a[1] for a in client.aufrufe if a[0] == "update"] == ["ln"]
    assert ergebnis["gesendet"] == 1 and ergebnis["fehler"] == 1


def test_sendefehler_hinterlaesst_keine_protokollzeile(store):
    class Kaputt(FakeClient):
        def update(self, uid, payload):
            raise RuntimeError("HTTP 500")

    ergebnis = bildnachweis.nachtragen(store, client=Kaputt({"rb": {}}), schreiben=True)
    assert ergebnis["fehler"] == 1 and ergebnis["gesendet"] == 0
    assert store.db.execute(
        "SELECT COUNT(*) FROM editorial_actions WHERE aktion = 'bildnachweis_nachgetragen'").fetchone()[0] == 0


def test_cli_stopp_schalter_vor_dem_ersten_aufruf(tmp_path, monkeypatch, capsys):
    """Mit gesetztem Stopp-Schalter „website“ fragt --schreiben auch den Status des Plugins nicht ab."""
    from news_radar import wordpress
    from news_radar.__main__ import main

    monkeypatch.setenv("WP_URL", "https://tamil-web.example")
    monkeypatch.setenv("WP_USER", "radar")
    monkeypatch.setenv("WP_APP_PASSWORD", "x")
    monkeypatch.setenv("RADAR_DATA_DIR", str(tmp_path))
    aufrufe = []
    monkeypatch.setattr(wordpress.TamilRadarClient, "status", lambda self: aufrufe.append("status") or {})
    with Store(load_settings().db_path) as s:
        schalter.setzen(s, "website", True, wer="luis", grund="Test")
    assert main(["bildnachweis", "nachtragen", "--schreiben"]) == 1
    assert aufrufe == [] and "Angehalten" in capsys.readouterr().out
