"""KI-Symbolbild aus der Agent-Sitzung (Weg „symbolbild“ in /api/agent/bild und `agent bild --datei`): die Sitzung
reicht ein selbst erzeugtes Bild ein; der Radar prüft es mit denselben Regeln wie die eingebaute KI-Stufe
(BILD_KI_FREIGABE, heikle Themen, RADAR_KI_BILDER_JE_ARTIKEL, wartender Entwurf, Stopp-Schalter) und legt den
Lizenz-Datensatz wie für ein KI-Bild an. Kein Netz, kein Modell.
"""

import base64
import io
import json

import pytest
from PIL import Image
from test_bildvorschlag import foto, settings  # noqa: F401 – settings ist eine Fixture

from news_radar import bilder, bildvorschlag, lizenz, publisher, schalter
from news_radar.store import Store
from news_radar.workflow import repo

PROMPT = "Warm evening light over a temple courtyard with oil lamps and marigold garlands, people from behind"


def bild_b64(w=1600, h=1200, fmt="PNG") -> str:
    buf = io.BytesIO()
    foto(w, h).save(buf, fmt)
    return base64.b64encode(buf.getvalue()).decode()


def story_mit_entwurf(store, titel="Pongal-Fest im Tempel Hamm", status=None, sensibel=False) -> tuple[int, int]:
    sid = repo.story_anlegen(store, typ="news", titel=titel, kategorie="community")
    if sensibel:
        repo.story_setzen(store, sid, sensibel=True)
    did = store.insert_draft({"uid": f"sym-{sid}", "titel": titel, "story_id": sid, "kategorie": "community",
                              "bild_datei": "alt.jpg", "bild_credit": "Grafik: Tamil.de", "bild_origin": "karte"})
    if status:
        store.set_status(did, status)
    return sid, did


def eintrag(sid, **kw) -> dict:
    return {"story_id": sid, "weg": "symbolbild", "bild_base64": bild_b64(), "alt": "Öllampen im Tempelhof am Abend",
            "prompt": PROMPT, "werkzeug": "bildwerkzeug-test", **kw}


def eins(store, settings, e) -> dict:
    return bildvorschlag.annehmen(store, settings, {"bilder": [e]}, von="test")["ergebnisse"][0]


@pytest.fixture
def frei(settings):
    settings.bild_ki_freigabe = True
    settings.ki_bilder_je_artikel = 1
    return settings


def test_symbolbild_gesetzt_wie_ki_stufe(frei):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "gesetzt", e
        assert e["nachweis"] == bilder.KI_CREDIT == "Symbolbild: KI-generiert · Tamil.de"
        d = store.get_draft(did)
        assert d["bild_origin"] == "ki" and d["bild_credit"] == bilder.KI_CREDIT
        assert d["bild_alt"] == "Symbolbild: Öllampen im Tempelhof am Abend"  # KI-Bilder beginnen mit „Symbolbild:“
        with Image.open(frei.bilder_dir / d["bild_datei"]) as img:
            assert img.size == (1200, 675) and b"trainedAlgorithmicMedia" in (img.info.get("xmp") or b"")
        a = repo.asset_fuer_entwurf(store, did, d["bild_datei"])
        assert a["herkunft"] == "ki" and a["ki"] == 1 and a["lizenz_kuerzel"] == "ki-symbolbild"
        assert a["umfang"] == "website,social" and a["attribution"] == bilder.KI_CREDIT
        assert a["rechteinhaber"] == "Tamil.de (KI-generiert)" and a["ki_modell"] == "claude-code:bildwerkzeug-test"
        assert a["prompt_hash"] == lizenz.prompt_hash(PROMPT) and a["geprueft_von"] == "agent:test"
        assert (a["original_breite"], a["original_hoehe"]) == (1600, 1200)
        assert lizenz.fehlend(a) == [] and lizenz.luecken(store, d, frei) == []
        assert publisher.lizenz_meta(a)["bild_symbolbild"] == 1
        # Protokoll: Aktion am Entwurf, Ereignis mit Prompt-Text und Werkzeug
        zeile = repo.aktionen(store, did)[-1]
        assert zeile["aktion"] == "bild" and zeile["ausloeser"] == "agent" and "symbolbild" in zeile["notiz"]
        ev = [x for x in store.iter_log(event="bild") if x.get("id") == did][-1]
        assert ev["prompt"] == PROMPT and ev["werkzeug"] == "bildwerkzeug-test" and ev["origin"] == "ki"


@pytest.mark.parametrize("titel,feld,wert", [
    ("Abschiebung nach Sri Lanka: Familie aus Hamm", None, None),
    ("Asylverfahren für tamilische Familie", None, None),
    ("Pongal-Fest im Tempel Hamm", "prompt", "Police officers in front of a courthouse, court building"),
    ("Pongal-Fest im Tempel Hamm", "prompt", "Polizei vor dem Tempel"),
    ("Krieg in Sri Lanka: Gedenken in Bern", None, None),
    ("Politiker besucht Tempel in Hamm", None, None),
    ("Pongal-Fest im Tempel Hamm", "alt", "Trauer um den verstorbenen Priester"),
])
def test_heikles_thema_abgelehnt(frei, titel, feld, wert):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store, titel=titel)
        e = eins(store, frei, eintrag(sid, **({feld: wert} if feld else {})))
        assert e["ergebnis"] == "abgelehnt" and "heikles Thema" in e["grund"], e
        assert store.get_draft(did)["bild_origin"] == "karte"
        assert store.db.execute("SELECT COUNT(*) FROM assets WHERE herkunft = 'ki'").fetchone()[0] == 0
        # Ablehnung steht im Protokoll, mit Weg und Grund
        assert any(z["aktion"] == "bild_abgelehnt" and z["notiz"].startswith("symbolbild:")
                   for z in store.db.execute("SELECT * FROM editorial_actions").fetchall())


def test_story_als_sensibel_markiert_abgelehnt(frei):
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store, sensibel=True)
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "sensibel" in e["grund"]


def test_grenze_je_artikel(frei):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        assert eins(store, frei, eintrag(sid))["ergebnis"] == "gesetzt"
        e = eins(store, frei, eintrag(sid, bild_base64=bild_b64(1800, 1200)))
        assert e["ergebnis"] == "abgelehnt" and "RADAR_KI_BILDER_JE_ARTIKEL" in e["grund"]
        frei.ki_bilder_je_artikel = 2
        assert eins(store, frei, eintrag(sid, bild_base64=bild_b64(1800, 1200)))["ergebnis"] == "gesetzt"


def test_ohne_ki_freigabe_abgelehnt(settings):
    settings.bild_ki_freigabe = False
    with Store(settings.db_path) as store:
        sid, did = story_mit_entwurf(store)
        e = eins(store, settings, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "BILD_KI_FREIGABE" in e["grund"]
        assert store.get_draft(did)["bild_origin"] == "karte"


def _bombe() -> str:
    """PNG mit 12000 × 9000 Pixeln (108 Mio.) in wenigen Kilobyte: würde dekodiert über 300 MB belegen."""
    buf = io.BytesIO()
    Image.new("1", (12000, 9000)).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _gif() -> str:
    buf = io.BytesIO()
    foto(1600, 1200).save(buf, "GIF")
    return base64.b64encode(buf.getvalue()).decode()


@pytest.mark.filterwarnings("ignore::PIL.Image.DecompressionBombWarning")
@pytest.mark.parametrize("wert,grund", [
    ("kein base64 !!!", "base64"),
    (base64.b64encode(b"<html>kein Bild</html>").decode(), "nicht lesbar"),
    ("GIF", "nicht lesbar"),
    ("BOMBE", "zu groß"),
    ("KLEIN", "zu klein"),
    ("", "bild_base64"),
])
def test_kaputtes_bild_abgelehnt(frei, wert, grund):
    wert = {"GIF": _gif, "BOMBE": _bombe, "KLEIN": lambda: bild_b64(600, 400, "JPEG")}.get(wert, lambda: wert)()
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        e = eins(store, frei, eintrag(sid, bild_base64=wert))
        assert e["ergebnis"] == "abgelehnt" and grund in e["grund"], e
        assert store.get_draft(did)["bild_origin"] == "karte"


def test_zu_grosse_datei_abgelehnt_ohne_dekodieren(frei, monkeypatch):
    monkeypatch.setattr(bildvorschlag, "MAX_BYTES", 1000)
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "größer als" in e["grund"]


def test_webp_und_jpeg_und_data_url(frei):
    with Store(frei.db_path) as store:
        for fmt in ("WEBP", "JPEG"):
            sid, did = story_mit_entwurf(store)
            e = eins(store, frei, eintrag(sid, bild_base64=f"data:image/{fmt.lower()};base64," + bild_b64(fmt=fmt)))
            assert e["ergebnis"] == "gesetzt", e


@pytest.mark.parametrize("feld,wert,grund", [
    ("prompt", "", "prompt"),
    ("prompt", "x" * 2001, "prompt"),
    ("werkzeug", "", "werkzeug"),
    ("werkzeug", "Werkzeug mit <script>", "werkzeug"),
    ("alt", None, "alt"),
    ("alt", "kurz", "Alt-Text"),
])
def test_pflichtfelder(frei, feld, wert, grund):
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        e = eins(store, frei, eintrag(sid, **{feld: wert}))
        assert e["ergebnis"] == "abgelehnt" and grund in e["grund"], e


def test_nur_an_wartendem_entwurf(frei):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store, status="freigeben")
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "freigegeben" in e["grund"]
        sid2 = repo.story_anlegen(store, typ="news", titel="Ohne Entwurf")
        assert "kein wartender Entwurf" in eins(store, frei, eintrag(sid2))["grund"]


def test_stopp_schalter(frei):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        schalter.setzen(store, "redaktion", True, wer="anna", grund="prüfen")
        with pytest.raises(schalter.Gestoppt):
            eins(store, frei, eintrag(sid))
        assert store.get_draft(did)["bild_origin"] == "karte"


def test_stopp_mitten_im_stapel(frei, monkeypatch):
    """Der Schalter wird unmittelbar vor dem Setzen geprüft: hält er nach dem ersten Eintrag an, bleibt der Rest."""
    with Store(frei.db_path) as store:
        sid1, _ = story_mit_entwurf(store)
        sid2, did2 = story_mit_entwurf(store, titel="Kolam-Kurs in Bern")
        echt = bildvorschlag._setzen

        def setzen_und_stoppen(*a, **kw):
            out = echt(*a, **kw)
            schalter.setzen(store, "redaktion", True, wer="anna", grund="prüfen")
            return out

        monkeypatch.setattr(bildvorschlag, "_setzen", setzen_und_stoppen)
        out = bildvorschlag.annehmen(store, frei, {"bilder": [eintrag(sid1), eintrag(sid2)]}, von="test")
        assert out["gesetzt"] == 1 and out["nicht_bearbeitet"] == 1 and out["angehalten"]["kanal"] == "redaktion"
        assert store.get_draft(did2)["bild_origin"] == "karte"


def test_symbolbild_sperre_gemeinsam_mit_ki_stufe(frei):
    """Dieselbe Prüfung für die eingebaute KI-Stufe (media._ki) und den Weg „symbolbild“."""
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        assert bilder.symbolbild_sperre(store, frei, sid, ["Pongal im Tempel"]) == ""
        assert "heikles Thema" in bilder.symbolbild_sperre(store, frei, sid, ["Abschiebung droht"])
        frei.bild_ki_freigabe = False
        assert "BILD_KI_FREIGABE" in bilder.symbolbild_sperre(store, frei, sid, ["Pongal"])


def test_ki_stufe_ohne_bild_bei_heiklem_thema(frei):
    """Die eingebaute KI-Stufe ruft Gemini bei heiklen Themen gar nicht erst auf (Spezifikation Bilder 4.2, Punkt 3)."""
    from news_radar.agents import Kontext, media

    aufrufe = []
    frei.gemini_key = "test-schluessel"
    frei.bild_reihenfolge = ("ki", "karte")

    def transport(headers, body):
        aufrufe.append(body)
        return 500, {}

    with Store(frei.db_path) as store:
        sid = repo.story_anlegen(store, typ="news", titel="Abschiebung nach Sri Lanka")
        ctx = Kontext(settings=frei, store=store, bild_transport=transport)
        bild, versucht = media.besorgen(ctx, repo.story(store, sid), {"titel": "Abschiebung nach Sri Lanka",
                                                                       "bild_prompt": "an airport at dusk"},
                                        "abschiebung", kategorie_label="Nachrichten")
        assert aufrufe == [] and bild.image.origin == "karte" and versucht == ["ki"]


def test_route_symbolbild(frei):
    from news_radar.web import create_app

    frei.web_user, frei.web_password, frei.web_secret = "luis", "geheim", "s3cret"
    frei.agent_token = "agent-token-mit-genug-zeichen"
    client = create_app(frei, testing=True).test_client()
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
    kopf = {"Authorization": "Bearer agent-token-mit-genug-zeichen"}
    # ein Bild nahe der Grenze von 8 MB passt als base64 in den Aufruf (Körper bis 12 MB)
    gross = {"bilder": [eintrag(sid, bild_base64="A" * 10_500_000)]}
    resp = client.post("/api/agent/bild?von=claude-code", data=json.dumps(gross), headers=kopf,
                       content_type="application/json")
    assert resp.status_code == 200 and resp.get_json()["abgelehnt"] == 1
    resp = client.post("/api/agent/bild?von=claude-code", json={"bilder": [eintrag(sid)]}, headers=kopf)
    data = resp.get_json()
    assert resp.status_code == 200 and data["gesetzt"] == 1, data
    with Store(frei.db_path) as store:
        assert store.get_draft(did)["bild_origin"] == "ki"


def test_cli_symbolbild(frei, monkeypatch, tmp_path, capsys):
    from news_radar.__main__ import main

    monkeypatch.setattr("news_radar.__main__.load_settings", lambda: frei, raising=False)
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
    datei = tmp_path / "bilder.json"
    datei.write_text(json.dumps({"bilder": [eintrag(sid)]}), encoding="utf-8")
    assert main(["agent", "bild", "--datei", str(datei)]) == 0
    assert "1 gesetzt" in capsys.readouterr().out


# ---- Export-Mappe: Feld „bild“ je Story ----------------------------------------------------------------

def _offene_story(store, titel, sensibel=False) -> int:
    from news_radar.workflow import jobs

    sid = repo.story_anlegen(store, typ="news", titel=titel, kategorie="community", sensibel=sensibel)
    jobs.einreihen(store, sid, "recherche", prio=jobs.PRIO_NEWS, key=f"{sid}:recherche", payload={})
    return sid


def _mappe(store, settings) -> dict:
    from news_radar.agent_v2 import paket_v2
    from news_radar.agents import Kontext

    ctx = Kontext(settings=settings, store=store, fetch_text=lambda url: "", suche=lambda q: [])
    return {p["story_id"]: p for p in paket_v2(store, settings, ctx=ctx)["storys"]}


def test_export_nennt_bildstand_und_ob_symbolbild_erlaubt(frei):
    with Store(frei.db_path) as store:
        gut = _offene_story(store, "Pongal-Fest im Tempel Hamm")
        heikel = _offene_story(store, "Abschiebung nach Sri Lanka droht")
        sensibel = _offene_story(store, "Kulturabend in Bern", sensibel=True)
        mappe = _mappe(store, frei)
    b = mappe[gut]["bild"]
    assert b["hat_bild"] is False and b["herkunft"] == ""
    assert b["symbolbild"] == {"erlaubt": True, "grund": ""}
    assert b["bildthema"] and b["motiv"] and b["nachweis"] == bilder.KI_CREDIT
    assert "symbolbild" in b["weg"] and "bild_base64" in b["weg"]
    assert mappe[heikel]["bild"]["symbolbild"]["erlaubt"] is False
    assert "heikles Thema" in mappe[heikel]["bild"]["symbolbild"]["grund"]
    assert "sensibel" in mappe[sensibel]["bild"]["symbolbild"]["grund"]


def test_export_ohne_freigabe_und_mit_vorhandenem_bild(settings):
    settings.bild_ki_freigabe = False
    with Store(settings.db_path) as store:
        sid = _offene_story(store, "Pongal-Fest im Tempel Hamm")
        store.insert_draft({"uid": f"x-{sid}", "titel": "Pongal", "story_id": sid, "kategorie": "community",
                            "bild_datei": "p.jpg", "bild_credit": "Foto: X / Wikimedia Commons, CC BY 4.0",
                            "bild_origin": "commons"})
        b = _mappe(store, settings)[sid]["bild"]
    assert b["hat_bild"] is True and b["herkunft"] == "commons"
    assert b["symbolbild"]["erlaubt"] is False and "BILD_KI_FREIGABE" in b["symbolbild"]["grund"]


# ---- Befunde aus dem Code-Review ---------------------------------------------------------------------

def test_heikler_teaser_wird_geprueft(frei):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        store.update_draft(did, teaser="Polizei ermittelt nach Anschlag")
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "heikles Thema" in e["grund"], e


@pytest.mark.parametrize("herkunft", ["commons", "quelle", "archiv", "upload", "stock", "register"])
def test_vorhandenes_lizenziertes_bild_wird_nicht_ueberschrieben(frei, herkunft):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        store.update_draft(did, bild_origin=herkunft)
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "schon ein Bild" in e["grund"], e
        assert store.get_draft(did)["bild_origin"] == herkunft


@pytest.mark.parametrize("herkunft", ["karte", "ki", "", None])
def test_karte_und_ki_bild_duerfen_ersetzt_werden(frei, herkunft):
    frei.ki_bilder_je_artikel = 5
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        store.update_draft(did, bild_origin=herkunft)
        assert eins(store, frei, eintrag(sid))["ergebnis"] == "gesetzt"


@pytest.mark.parametrize("prompt", [
    "A funeral procession with mourners in white", "Hospital corridor at night", "Car crash on a highway",
    "Police officers at a checkpoint", "A judge in a trial", "Soldiers in a war zone", "Refugee camp at dawn",
    "Deportation flight at the airport", "Protest march with banners", "A politician giving a speech",
    "Election posters in a street", "A weapon on a table", "Blood on the floor", "Victims of an accident",
    "Asylum seekers waiting", "A dead body", "Death in the family", "Court building", "Civil war memorial",
    "காவல் நிலையம்", "நீதிமன்ற வளாகம்", "மரண ஊர்வலம்", "போர் காட்சி", "அகதி முகாம்",
])
def test_englische_und_tamilische_heikle_woerter(frei, prompt):
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        e = eins(store, frei, eintrag(sid, prompt=prompt))
        assert e["ergebnis"] == "abgelehnt" and "heikles Thema" in e["grund"], (prompt, e)


@pytest.mark.parametrize("prompt", [
    "Courtyard of a temple with oil lamps", "Warm light over a market street with fruit stalls",
    "Dancers on a stage, warm light", "A kitchen with steaming rice and spices", "Cricket field at sunset",
])
def test_harmlose_englische_prompts(frei, prompt):
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        e = eins(store, frei, eintrag(sid, prompt=prompt))
        assert e["ergebnis"] == "gesetzt", (prompt, e)


@pytest.mark.parametrize("ort", ["story", "entwurf"])
def test_heikle_rubrik(frei, ort):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        if ort == "story":
            repo.story_setzen(store, sid, kategorie="politik")
        else:
            store.update_draft(did, kategorie="justiz")
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "heikles Thema" in e["grund"], e


@pytest.mark.parametrize("alt", ["Symbolbild Öllampen im Tempelhof", "symbolbild: Öllampen im Tempelhof",
                                 "Symbolbilder von Öllampen"])
def test_alt_praefix_genau(frei, alt):
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        assert eins(store, frei, eintrag(sid, alt=alt))["ergebnis"] == "gesetzt"
        assert store.get_draft(did)["bild_alt"].startswith("Symbolbild: ")


def test_protokoll_bei_ablehnung_ohne_ungueltiges_werkzeug_und_kurzem_von(frei):
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store, titel="Abschiebung droht")
        bildvorschlag.annehmen(store, frei, {"bilder": [eintrag(sid, werkzeug="<script>x")]}, von="a" * 40)
        ev = list(store.iter_log(event="bild_symbolbild"))[-1]
        assert ev["werkzeug"] == "" and len(ev["von"]) <= 60


# ---- Tagesgrenze RADAR_KI_BILDER_TAG (Spezifikation Bilder 4.2, Punkt 5) ----

def _ki_asset(store, erstellt: str, herkunft: str = "ki", story_id: int = 999) -> None:
    store._write("INSERT INTO assets (datei, herkunft, ki, story_id, erstellt) VALUES (?,?,?,?,?)",
                 (f"tag-{erstellt}-{herkunft}.jpg", herkunft, 1 if herkunft == "ki" else 0, story_id, erstellt))


def test_tagesgrenze_standard_zehn():
    from news_radar.config import load_settings

    assert load_settings().ki_bilder_tag == 10


def test_tagesgrenze_ki_bilder_berliner_tag(frei):
    """Gezählt werden Lizenz-Datensätze mit Herkunft ki des Tages in Europe/Berlin (andere Storys eingeschlossen);
    Poolbilder und KI-Bilder vom Vortag zählen nicht."""
    from datetime import datetime, timezone

    jetzt = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)  # 11 Uhr Berlin
    frei.ki_bilder_tag = 3
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        _ki_asset(store, "2026-12-13T22:59:00+00:00")             # 23:59 Berlin am Vortag – zählt nicht
        _ki_asset(store, "2026-12-13T23:30:00+00:00")             # 00:30 Berlin heute – zählt
        _ki_asset(store, "2026-12-14T09:00:00+00:00", "pool")     # Poolbild – kein neues KI-Bild
        _ki_asset(store, "2026-12-14T09:30:00+00:00")
        assert bilder.ki_bilder_heute(store, jetzt) == 2
        assert bilder.symbolbild_sperre(store, frei, sid, ["Pongal"], jetzt=jetzt) == ""
        _ki_asset(store, "2026-12-14T09:45:00+00:00", story_id=998)
        grund = bilder.symbolbild_sperre(store, frei, sid, ["Pongal"], jetzt=jetzt)
        assert "RADAR_KI_BILDER_TAG" in grund and "3" in grund
        # am nächsten Berliner Tag wieder frei
        assert bilder.symbolbild_sperre(store, frei, sid, ["Pongal"],
                                        jetzt=datetime(2026, 12, 14, 23, 5, tzinfo=timezone.utc)) == ""


def test_tagesgrenze_gilt_fuer_weg_symbolbild(frei):
    from news_radar.store import now_iso

    frei.ki_bilder_tag = 1
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)
        _ki_asset(store, now_iso(), story_id=998)
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "RADAR_KI_BILDER_TAG" in e["grund"]
        assert store.get_draft(did)["bild_origin"] == "karte"


def test_tagesgrenze_in_der_transaktion_neu_geprueft(frei, monkeypatch):
    """Zwei Aufrufe parallel: zwischen Prüfung und Schreiben legt ein anderer Lauf das letzte KI-Bild des Tages an.
    Die Grenze gilt dann in der Transaktion noch einmal (wie die Grenze je Story) – kein zweites Bild über der Grenze."""
    from news_radar.store import now_iso

    frei.ki_bilder_tag = 1
    echt = bildvorschlag.images.save_pair
    with Store(frei.db_path) as store:
        sid, did = story_mit_entwurf(store)

        def parallel(*a, **kw):  # der andere Lauf schreibt, während dieser das Bild speichert
            _ki_asset(store, now_iso(), story_id=998)
            return echt(*a, **kw)

        monkeypatch.setattr(bildvorschlag.images, "save_pair", parallel)
        e = eins(store, frei, eintrag(sid))
        assert e["ergebnis"] == "abgelehnt" and "RADAR_KI_BILDER_TAG" in e["grund"], e
        assert store.get_draft(did)["bild_origin"] == "karte"
        assert store.db.execute("SELECT COUNT(*) FROM assets WHERE story_id = ?", (sid,)).fetchone()[0] == 0


def test_index_fuer_die_tagesgrenze(frei):
    from news_radar.workflow import schema

    assert 16 in schema.MIGRATIONS and schema.LATEST >= 16
    with Store(frei.db_path) as store:
        assert store.db.execute("PRAGMA user_version").fetchone()[0] == schema.LATEST
        spalten = [r[2] for r in store.db.execute("PRAGMA index_info(assets_herkunft_erstellt)")]
        assert spalten == ["herkunft", "erstellt"]
        plan = " ".join(str(tuple(r)) for r in store.db.execute(
            "EXPLAIN QUERY PLAN SELECT COUNT(*) FROM assets WHERE herkunft = 'ki' AND erstellt >= ? AND erstellt < ?",
            ("a", "b")))
        assert "assets_herkunft_erstellt" in plan


def test_tagesgrenze_gilt_fuer_ki_stufe(frei):
    """Die eingebaute KI-Stufe nutzt dieselbe Sperre: Grenze erreicht → kein Aufruf der Bild-KI."""
    from news_radar.agents import Kontext, media
    from news_radar.store import now_iso
    from news_radar.workflow import costs

    frei.ki_bilder_tag = 1
    frei.gemini_key = "test"
    aufrufe = []
    with Store(frei.db_path) as store:
        sid, _ = story_mit_entwurf(store)
        _ki_asset(store, now_iso(), story_id=998)
        ctx = Kontext(settings=frei, store=store, budget=costs.Budget(store, 5, 50),
                      bild_transport=lambda h, b: aufrufe.append(b) or (500, {}))
        bild = media._ki(ctx, sid, "Oil lamps in a temple courtyard", "", "slug", bilder.BildPool(frei.bildpool_dir))
        assert bild is None and aufrufe == []


# ---- Review: alter Bildweg (beitragsbild) prüft die Sperre ----------------------------------------------------

def test_beitragsbild_mit_sperre_ruft_die_bild_ki_nicht_auf(tmp_path, monkeypatch):
    from dataclasses import replace

    from news_radar import bilder
    from news_radar.config import load_settings
    settings = replace(load_settings(), data_dir=tmp_path, bild_ki_freigabe=True, gemini_key="x", bild_modus="ki")
    aufrufe = []
    monkeypatch.setattr(bilder, "from_gemini", lambda *a, **k: aufrufe.append(a) or None)
    bilder.beitragsbild(settings, titel="Polizei ermittelt", kategorie="news", kategorie_label="Nachrichten",
                        slug="s1", bild_prompt="police car at night", ki_sperre="heikles Thema („Polizei“)",
                        pool=bilder.BildPool(tmp_path / "pool"))
    assert aufrufe == []
    bilder.beitragsbild(settings, titel="Pongal", kategorie="events", kategorie_label="Events", slug="s2",
                        bild_prompt="festive table", pool=bilder.BildPool(tmp_path / "pool"))
    assert len(aufrufe) == 1
