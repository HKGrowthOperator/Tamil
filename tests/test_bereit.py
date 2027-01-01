"""Bereitschafts-Check (Luis: „Alles ready, umschalten, sobald die Zugänge da sind“): je Automation läuft /
bereit, aber aus / fehlt etwas – aus denselben Bedingungen, die der Dienst nutzt, ohne je einen geheimen Wert zu zeigen."""

import json

import pytest

from news_radar import bereit, schalter
from news_radar.config import load_settings
from news_radar.social import regelwerk
from news_radar.store import Store

VARIABLEN = ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "WP_POST_STATUS", "GEMINI_API_KEY", "PEXELS_API_KEY",
             "UNSPLASH_ACCESS_KEY", "BILD_KI_FREIGABE", "BILD_POOL_DIR", "BILD_REIHENFOLGE", "NOTIFY_WEBHOOK_URL",
             "ANTHROPIC_API_KEY", "RADAR_ANTHROPIC_API_KEY", "RADAR_AGENT_TOKEN", "RADAR_LESE_TOKEN", "RADAR_WORKFLOW",
             "RADAR_SOCIAL", "RADAR_SOCIAL_LIVE", "META_ZUGANG", "META_IG_USER_ID", "META_PAGE_ID",
             "WHATSAPP_KANAL_URL", "RADAR_EINGANG", "RADAR_VERZEICHNIS", "RADAR_AUTOPILOT",
             "SICHERUNG_S3_URL", "SICHERUNG_S3_ID", "SICHERUNG_S3_GEHEIMNIS")

# Dummy-Geheimnisse: keiner dieser Werte darf je im Ergebnis, in der CLI, auf der Seite oder im Bericht stehen
GEHEIM = {"WP_URL": "https://wp-geheim-host.example", "WP_USER": "wpnutzer-geheim", "WP_APP_PASSWORD": "wp-pass-GEHEIM-1",
          "GEMINI_API_KEY": "gemini-GEHEIM-2", "PEXELS_API_KEY": "pexels-GEHEIM-3", "ANTHROPIC_API_KEY": "sk-ant-GEHEIM-4",
          "RADAR_AGENT_TOKEN": "agent-GEHEIM-5", "RADAR_LESE_TOKEN": "lese-GEHEIM-6", "META_ZUGANG": "meta-GEHEIM-7",
          "META_IG_USER_ID": "17840000GEHEIM8", "META_PAGE_ID": "10000GEHEIM9",
          "WHATSAPP_KANAL_URL": "https://whatsapp.com/channel/GEHEIM10",
          "NOTIFY_WEBHOOK_URL": "https://hooks.example/GEHEIM11",
          "SICHERUNG_S3_URL": "https://s3.example/GEHEIM12", "SICHERUNG_S3_ID": "s3id-GEHEIM13",
          "SICHERUNG_S3_GEHEIMNIS": "s3-GEHEIM14"}
ALLES_AN = {**GEHEIM, "WP_POST_STATUS": "publish", "BILD_KI_FREIGABE": "an", "RADAR_WORKFLOW": "v2",
            "RADAR_SOCIAL": "an", "RADAR_SOCIAL_LIVE": "an", "RADAR_EINGANG": "an", "RADAR_VERZEICHNIS": "an",
            "RADAR_AUTOPILOT": "an"}


def _settings(monkeypatch, tmp_path, env: dict):
    for var in VARIABLEN:
        monkeypatch.setenv(var, env.get(var, ""))
    monkeypatch.setenv("BILD_POOL_DIR", str(tmp_path / "pool"))
    s = load_settings()
    s.data_dir = tmp_path
    return s


def _stand(eintraege):
    return {e["id"]: e for e in eintraege}


@pytest.fixture
def leer(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, {})
    with Store(s.db_path) as store:
        yield s, store


def test_jeder_eintrag_hat_die_felder_und_einen_gueltigen_stand(leer):
    s, store = leer
    eintraege = bereit.pruefen(s, {}, store)
    assert [e["id"] for e in eintraege] == list(bereit.REIHENFOLGE)
    for e in eintraege:
        assert set(e) >= {"id", "automation", "stand", "fehlt", "hinweis", "naechster_schritt"}
        assert e["stand"] in bereit.STAENDE and isinstance(e["fehlt"], list)
        assert e["stand"] != "fehlt" or e["fehlt"], e["id"]


def test_ohne_zugaenge_nennt_es_die_fehlenden_namen(leer):
    s, store = leer
    st = _stand(bereit.pruefen(s, {}, store))
    assert st["scan"]["stand"] == "läuft"
    assert st["redaktion_modell"]["stand"] == "fehlt" and "ANTHROPIC_API_KEY" in st["redaktion_modell"]["fehlt"]
    assert "Tor B1" in st["redaktion_modell"]["fehlt"]
    assert st["agent_modus"]["fehlt"] == ["RADAR_AGENT_TOKEN"]
    assert st["website"]["fehlt"] == ["WP_URL", "WP_USER", "WP_APP_PASSWORD"]
    assert "BILD_KI_FREIGABE" in st["bilder_ki"]["fehlt"] and "GEMINI_API_KEY" in st["bilder_ki"]["fehlt"]
    assert "PEXELS_API_KEY" in st["bilder_stock"]["fehlt"]
    ig = st["social_instagram"]
    for name in ("META_ZUGANG", "META_IG_USER_ID", "META_PAGE_ID", "WP_URL", "RADAR_SOCIAL", "RADAR_SOCIAL_LIVE"):
        assert name in ig["fehlt"], name
    assert any("Regelwerk" in f and "KBS" in f for f in ig["fehlt"])
    assert st["whatsapp"]["fehlt"] == ["WP_URL", "RADAR_SOCIAL"]  # Kanal-Link optional: nur Hinweis
    assert "WHATSAPP_KANAL_URL" in st["whatsapp"]["hinweis"]
    assert {"RADAR_EINGANG", "WP_URL"} <= set(st["eingang"]["fehlt"])
    assert {"RADAR_VERZEICHNIS", "WP_URL"} <= set(st["verzeichnis"]["fehlt"])
    assert set(st["bericht"]["fehlt"]) == {"RADAR_LESE_TOKEN", "RADAR_AGENT_TOKEN"}
    assert st["stopps"]["stand"] == "läuft"


def test_mit_allen_zugaengen_laeuft_alles(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    with Store(s.db_path) as store:
        regelwerk.freigabe_eintragen(store, wer="anna", freigegeben_von="KBS über Luis", datum="2026-11-14",
                                     beleg="Mail von Luis")
        st = _stand(bereit.pruefen(s, ALLES_AN, store))
    nicht = {k: (v["stand"], v["fehlt"]) for k, v in st.items() if v["stand"] != "läuft"}
    assert nicht == {}


def test_nur_funktionsschalter_aus_heisst_bereit_aber_aus(tmp_path, monkeypatch):
    env = {k: v for k, v in ALLES_AN.items() if k not in ("RADAR_SOCIAL", "RADAR_EINGANG", "RADAR_VERZEICHNIS")}
    s = _settings(monkeypatch, tmp_path, env)
    with Store(s.db_path) as store:
        regelwerk.freigabe_eintragen(store, wer="anna", freigegeben_von="KBS über Luis", datum="2026-11-14",
                                     beleg="Mail von Luis")
        st = _stand(bereit.pruefen(s, env, store))
    assert st["social_instagram"]["stand"] == "bereit_aus" and st["social_instagram"]["fehlt"] == ["RADAR_SOCIAL"]
    assert st["eingang"]["stand"] == "bereit_aus" and st["eingang"]["fehlt"] == ["RADAR_EINGANG"]
    assert st["verzeichnis"]["stand"] == "bereit_aus" and st["verzeichnis"]["fehlt"] == ["RADAR_VERZEICHNIS"]


def test_ohne_freigabe_des_regelwerks_fehlt_die_freigabe(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    with Store(s.db_path) as store:
        st = _stand(bereit.pruefen(s, ALLES_AN, store))
    for kanal in ("social_instagram", "social_facebook"):
        assert st[kanal]["stand"] == "fehlt"
        assert st[kanal]["fehlt"] == [f"Freigabe Regelwerk Fassung {regelwerk.aus_datei().fassung} durch KBS"]
    assert st["whatsapp"]["stand"] == "läuft"  # das Paket entsteht auch ohne Freigabe (gepostet wird von Hand)


def test_stopp_schalter_macht_bereit_aber_aus(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    with Store(s.db_path) as store:
        regelwerk.freigabe_eintragen(store, wer="anna", freigegeben_von="KBS über Luis", datum="2026-11-14",
                                     beleg="Mail von Luis")
        schalter.setzen(store, "instagram", True, wer="anna", grund="Regel unklar")
        schalter.setzen(store, "website", True, wer="anna", grund="Theme-Umbau")
        st = _stand(bereit.pruefen(s, ALLES_AN, store))
        assert st["social_instagram"]["stand"] == "bereit_aus" and "Instagram" in st["social_instagram"]["hinweis"]
        assert st["social_facebook"]["stand"] == "bereit_aus"  # Facebook wartet, weil Instagram zuerst geht
        assert st["website"]["stand"] == "bereit_aus" and st["website"]["fehlt"] == []
        assert st["scan"]["stand"] == "läuft"  # ruht erst, wenn Redaktion und Website angehalten sind
        assert st["stopps"]["stand"] == "bereit_aus" and "Theme-Umbau" in st["stopps"]["hinweis"]
        schalter.setzen(store, "alles", True, wer="anna", grund="Notfall")
        st = _stand(bereit.pruefen(s, ALLES_AN, store))
    assert st["scan"]["stand"] == "bereit_aus" and st["redaktion_modell"]["stand"] == "bereit_aus"
    assert st["sicherung"]["stand"] == "läuft"  # ohne Kanal, läuft auch im Stopp


def test_wp_post_status_ohne_publish_fehlt(tmp_path, monkeypatch):
    env = {**ALLES_AN, "WP_POST_STATUS": "pending"}
    s = _settings(monkeypatch, tmp_path, env)
    with Store(s.db_path) as store:
        st = _stand(bereit.pruefen(s, env, store))
    assert st["website"]["stand"] == "fehlt" and st["website"]["fehlt"] == ["WP_POST_STATUS"]


def test_bedingungen_kommen_aus_dem_plan_des_dienstes(tmp_path, monkeypatch):
    """Keine zweite Wahrheit: Eingang ohne WordPress steht nicht im Plan – der Check sagt dann „fehlt“."""
    from news_radar import dienst

    env = {"RADAR_EINGANG": "an", "RADAR_VERZEICHNIS": "an", "RADAR_SOCIAL": "an"}
    s = _settings(monkeypatch, tmp_path, env)
    namen = {e.name for e in dienst.plan(s, env)}
    with Store(s.db_path) as store:
        st = _stand(bereit.pruefen(s, env, store))
    assert "eingang" not in namen and st["eingang"]["stand"] == "fehlt"
    assert "social" in namen and st["social_instagram"]["stand"] == "fehlt"  # plant, aber nur trocken
    assert "Trockenmodus" in st["social_instagram"]["hinweis"]


def test_keine_geheimen_werte_im_ergebnis_cli_seite_und_bericht(tmp_path, monkeypatch, capsys):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    s.web_user, s.web_password, s.web_secret = "luis", "geheim-passwort-12", "web-secret-GEHEIM-12"
    with Store(s.db_path) as store:
        ergebnis = json.dumps(bereit.pruefen(s, ALLES_AN, store), ensure_ascii=False)
    for name, wert in GEHEIM.items():
        assert wert not in ergebnis, name
    # CLI mit denselben Dummy-Geheimnissen in der Umgebung
    from news_radar.__main__ import main

    monkeypatch.setenv("RADAR_DATA_DIR", str(tmp_path))
    assert main(["bereit"]) == 0
    assert main(["bereit", "--json"]) == 0
    aus = capsys.readouterr()
    for name, wert in GEHEIM.items():
        assert wert not in aus.out + aus.err, name
    # Seite und Bericht
    from news_radar.web import create_app

    app = create_app(s, testing=True)
    client = app.test_client()
    assert client.get("/bereit").status_code == 302  # nur angemeldet
    client.get("/login")
    with client.session_transaction() as sess:
        token = sess["csrf"]
    client.post("/login", data={"user": "luis", "password": "geheim-passwort-12", "_csrf": token})
    seite = client.get("/bereit").get_data(as_text=True)
    bericht = client.get("/api/bericht", headers={"Authorization": f"Bearer {GEHEIM['RADAR_LESE_TOKEN']}"}).get_json()
    for name, wert in GEHEIM.items():
        assert wert not in seite, name
        assert wert not in json.dumps(bericht["bereit"], ensure_ascii=False), name
    assert "web-secret-GEHEIM-12" not in seite


def test_cli_tabelle_nennt_jede_automation(leer, monkeypatch, capsys):
    s, _ = leer
    from news_radar.__main__ import main

    monkeypatch.setenv("RADAR_DATA_DIR", str(s.data_dir))
    assert main(["bereit"]) == 0
    aus = capsys.readouterr().out
    for e in bereit.REIHENFOLGE:
        assert bereit.NAMEN[e] in aus
    assert "ANTHROPIC_API_KEY" in aus and "fehlt" in aus
    assert main(["bereit", "--json"]) == 0
    daten = json.loads(capsys.readouterr().out)
    assert [e["id"] for e in daten] == list(bereit.REIHENFOLGE)


def test_whatsapp_ohne_kanal_url_laeuft_mit_hinweis(tmp_path, monkeypatch):
    """Das Paket entsteht auch ohne WHATSAPP_KANAL_URL – fehlt sie, steht sie nur im Hinweis und nächsten Schritt."""
    env = {k: v for k, v in ALLES_AN.items() if k != "WHATSAPP_KANAL_URL"}
    s = _settings(monkeypatch, tmp_path, env)
    with Store(s.db_path) as store:
        wa = _stand(bereit.pruefen(s, env, store))["whatsapp"]
    assert wa["stand"] == "läuft" and wa["fehlt"] == []
    assert "WHATSAPP_KANAL_URL" in wa["hinweis"] and "WHATSAPP_KANAL_URL" in wa["naechster_schritt"]


def test_digest_ohne_webhook_laeuft_mit_hinweis(leer):
    s, store = leer
    d = _stand(bereit.pruefen(s, {}, store))["digest"]
    assert d["stand"] == "läuft" and d["fehlt"] == [] and "NOTIFY_WEBHOOK_URL" in d["hinweis"]


# ---- Code-Review: Social braucht WordPress ganz, Scan ruht bei „redaktion“, kaputtes Regelwerk, Bericht ohne Gründe ----

def test_social_live_braucht_wordpress_ganz_und_ruht_bei_stopp_website(tmp_path, monkeypatch):
    env = {k: v for k, v in ALLES_AN.items() if k not in ("WP_USER", "WP_APP_PASSWORD")}
    s = _settings(monkeypatch, tmp_path, env)
    with Store(s.db_path) as store:
        regelwerk.freigabe_eintragen(store, wer="anna", freigegeben_von="KBS über Luis", datum="2026-11-14",
                                     beleg="Mail von Luis")
        st = _stand(bereit.pruefen(s, env, store))
        for kanal in ("social_instagram", "social_facebook"):
            assert st[kanal]["stand"] == "fehlt" and st[kanal]["fehlt"] == ["WP_USER", "WP_APP_PASSWORD"], kanal
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    with Store(s.db_path) as store:
        schalter.setzen(store, "website", True, wer="anna", grund="Theme-Umbau")
        st = _stand(bereit.pruefen(s, ALLES_AN, store))
    for kanal in ("social_instagram", "social_facebook"):
        assert st[kanal]["stand"] == "bereit_aus" and "Website" in st[kanal]["hinweis"], kanal


def test_scan_ruht_schon_bei_stopp_redaktion(leer):
    s, store = leer
    schalter.setzen(store, "redaktion", True, wer="anna", grund="Kosten")
    scan = _stand(bereit.pruefen(s, {}, store))["scan"]
    assert scan["stand"] == "bereit_aus" and "Freigegebenes" in scan["hinweis"]


def test_kaputtes_regelwerk_legt_seite_und_bericht_nicht_lahm(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    s.web_user, s.web_password, s.web_secret = "luis", "geheim-passwort-12", "web-secret-GEHEIM-12"
    with Store(s.db_path) as store:
        store._write("INSERT INTO social_regelwerk (fassung, inhalt, erstellt, von) VALUES (?,?,?,?)",
                     (2, "{kaputt", "2026-12-16T00:00:00+00:00", "anna"))
        st = _stand(bereit.pruefen(s, ALLES_AN, store))
    assert st["social_instagram"]["stand"] == "fehlt" and "lesbares Regelwerk" in st["social_instagram"]["fehlt"]
    assert st["website"]["stand"] == "läuft"
    from news_radar.web import create_app

    client = create_app(s, testing=True).test_client()
    client.get("/login")
    with client.session_transaction() as sess:
        token = sess["csrf"]
    client.post("/login", data={"user": "luis", "password": "geheim-passwort-12", "_csrf": token})
    assert client.get("/bereit").status_code == 200
    antwort = client.get("/api/bericht", headers={"Authorization": f"Bearer {GEHEIM['RADAR_LESE_TOKEN']}"})
    assert antwort.status_code == 200 and isinstance(antwort.get_json()["bereit"], list)


def test_bericht_ohne_freitext_gruende_und_ohne_token_namen(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    s.web_user, s.web_password, s.web_secret = "luis", "geheim-passwort-12", "web-secret-GEHEIM-12"
    with Store(s.db_path) as store:
        schalter.setzen(store, "website", True, wer="anna", grund="Grund-FREITEXT-xyz")
        assert "Grund-FREITEXT-xyz" in json.dumps(bereit.pruefen(s, ALLES_AN, store), ensure_ascii=False)
    from news_radar.web import create_app

    client = create_app(s, testing=True).test_client()
    teil = json.dumps(client.get("/api/bericht", headers={"Authorization": f"Bearer {GEHEIM['RADAR_LESE_TOKEN']}"})
                      .get_json()["bereit"], ensure_ascii=False)
    assert "Grund-FREITEXT-xyz" not in teil and "Website" in teil
    eintrag = next(e for e in json.loads(teil) if e["id"] == "bericht")
    assert eintrag["stand"] == "läuft" and "Lesezugang eingerichtet" in eintrag["hinweis"]
    assert "RADAR_LESE_TOKEN" not in eintrag["hinweis"] and "RADAR_AGENT_TOKEN" not in eintrag["hinweis"]


def test_bericht_bleibt_erreichbar_wenn_der_check_scheitert(tmp_path, monkeypatch):
    s = _settings(monkeypatch, tmp_path, ALLES_AN)
    monkeypatch.setattr(bereit, "pruefen", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("intern /pfad/x")))
    from news_radar.web import create_app

    client = create_app(s, testing=True).test_client()
    antwort = client.get("/api/bericht", headers={"Authorization": f"Bearer {GEHEIM['RADAR_LESE_TOKEN']}"})
    assert antwort.status_code == 200
    assert "fehler" in antwort.get_json()["bereit"] and "/pfad/x" not in json.dumps(antwort.get_json()["bereit"])


@pytest.mark.parametrize("tag,warnt", [(0.5, True), (5.0, False)])
def test_zu_kleines_tagesbudget_wird_genannt(tmp_path, monkeypatch, tag, warnt):
    s = _settings(monkeypatch, tmp_path, {"ANTHROPIC_API_KEY": "x", "RADAR_WORKFLOW": "v2"})
    s.budget_tag_usd = tag
    with Store(s.db_path) as store:
        eintrag = _stand(bereit.pruefen(s, {}, store))["budget"]
    assert ("halb fertig" in eintrag["hinweis"]) is warnt
