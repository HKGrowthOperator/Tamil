"""Plugin tamil-radar: REST-Schnittstelle für den News-Radar (Beiträge, Bilder, Meta) gegen das lokale WordPress.

Aufräumen über die Core-REST mit dem Admin-Anwendungspasswort; ohne Admin-Zugang versucht es der Radar-Benutzer, dessen
Rolle veröffentlichte Beiträge nicht löschen darf. Zugänge und Überspringen: siehe conftest.py.
"""

import base64
import io
import os
import uuid

import pytest
import requests
from PIL import Image
from wp_umgebung import PW, URL, USER

from news_radar import lizenz, publisher
from news_radar.config import load_settings
from news_radar.images import branded_card, save_pair
from news_radar.store import Store
from news_radar.wordpress import TamilRadarClient, make_client


def _png() -> str:
    buf = io.BytesIO()
    Image.new("RGB", (640, 360), (200, 16, 46)).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def client(wp):
    c = TamilRadarClient(URL, USER, PW)
    created: list[int] = []
    yield c, created
    # Die Rolle „radar“ darf veröffentlichte Beiträge nicht löschen – aufräumen mit dem Admin-Zugang, falls vorhanden
    auth = (os.environ.get("WP_ADMIN_USER") or "admin", os.environ["WP_ADMIN_APP_PASSWORD"]) if os.environ.get("WP_ADMIN_APP_PASSWORD") else (USER, PW)
    for post_id in created:
        r = requests.delete(f"{URL}/wp-json/wp/v2/posts/{post_id}", params={"force": "true"}, auth=auth, timeout=30)
        assert r.status_code == 200 or auth == (USER, PW), f"Aufräumen von Post {post_id} fehlgeschlagen: {r.status_code}"


def test_status_reports_plugin_and_categories(client):
    c, _ = client
    status = c.status()
    assert status and status["plugin"] and status["rolle_radar"] is True
    assert {"news", "kino", "events", "community"} <= set(status["kategorien"])
    assert isinstance(make_client(URL, USER, PW), TamilRadarClient)


def test_create_get_duplicate_and_update(client):
    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    payload = {
        "titel": "Testbeitrag aus dem Radar", "inhalt": "<p>Erster Absatz.</p><p class=\"quelle\">Quelle: Test</p>",
        "teaser": "Teaser des Tests", "status": "publish", "slug": f"radar-test-{uid}", "kategorie": "kino",
        "schlagworte": ["Radar-Test", "Kino"],
        "meta": {"radar_uid": uid, "radar_relevanz": 8, "quelle_name": "Testquelle", "quelle_url": "https://example.test/a",
                 "ort": "Hamm", "event_datum": "2030-01-05", "event_ort": "Kinopark", "event_land": "de",
                 "kino_fakten": {"film": "Test", "woche": "2030-W01", "kinos": [{"kino": "K1", "stadt": "Hamm", "land": "DE"}]}},
        "seo": {"title": "SEO-Titel", "description": "SEO-Beschreibung"},
        "bild": {"daten": _png(), "dateiname": "radar-test.png", "alt": "Alt-Text", "credit": "Grafik: Test"},
    }
    post = c.create(payload)
    created.append(post["id"])
    assert post["status"] == "publish" and post["featured_media"] > 0 and post["categories"] == ["kino"]
    assert set(post["tags"]) == {"Radar-Test", "Kino"} and post["radar_uid"] == uid
    assert post["meta"]["event_datum"] == "2030-01-05" and post["meta"]["event_land"] == "DE"
    assert post["meta"]["ort"] == "Hamm" and post["meta"]["kino_fakten"]["woche"] == "2030-W01"
    assert post["link"].endswith(f"/radar-test-{uid}/") and "action=edit" in post["edit_link"]

    # Dublette → 409 mit vorhandener ID
    dup = c.create(payload)
    assert dup["duplikat"] is True and dup["id"] == post["id"]

    got = c.get(uid)
    assert got and got["id"] == post["id"] and got["titel"] == "Testbeitrag aus dem Radar"

    updated = c.update(uid, {"titel": "Testbeitrag aktualisiert", "meta": {"kino_fakten": {"film": "Test", "woche": "2030-W02", "kinos": []}}})
    assert updated["titel"] == "Testbeitrag aktualisiert" and updated["meta"]["kino_fakten"]["woche"] == "2030-W02"

    # Beitragsbild liegt in der Mediathek mit Alt-Text
    media = requests.get(f"{URL}/wp-json/wp/v2/media/{post['featured_media']}", auth=(USER, PW), timeout=30).json()
    assert media["alt_text"] == "Alt-Text" and media["mime_type"] == "image/png"
    assert c.get("gibt-es-nicht") is None


def test_bild_lizenz_meta_wird_gesaeubert(client):
    """Lizenz-Meta (Spezifikation Bilder L19): Kürzel nur aus [a-z0-9.-], Adressen nur als URL."""
    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    post = c.create({"titel": "Lizenz-Meta", "inhalt": "<p>x</p>", "status": "draft", "slug": f"lizenz-{uid}",
                     "kategorie": "news", "meta": {"radar_uid": uid, "bild_lizenz": "CC-BY-SA-4.0",
                                                   "bild_lizenz_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                                                   "bild_quelle_url": "javascript:alert(1)"}})
    created.append(post["id"])
    meta = c.get(uid)["meta"]
    assert meta["bild_lizenz"] == "cc-by-sa-4.0"
    assert meta["bild_lizenz_url"] == "https://creativecommons.org/licenses/by-sa/4.0/" and meta["bild_quelle_url"] == ""
    c.update(uid, {"meta": {"bild_lizenz": "<b>frei</b>"}})
    assert c.get(uid)["meta"]["bild_lizenz"] == ""


def test_publisher_end_to_end_via_plugin(tmp_path, monkeypatch, client):
    _, created = client
    monkeypatch.setenv("WP_URL", URL)
    monkeypatch.setenv("WP_USER", USER)
    monkeypatch.setenv("WP_APP_PASSWORD", PW)
    monkeypatch.setenv("WP_POST_STATUS", "draft")
    settings = load_settings()
    settings.data_dir = tmp_path
    uid = f"test-{uuid.uuid4().hex[:10]}"
    with Store(settings.db_path) as store:
        karte = branded_card("Radar Ende zu Ende", "Kino", uid)
        name, _ = save_pair(karte, settings.bilder_dir, uid)
        draft_id = store.insert_draft(dict(
            uid=uid, typ="artikel", titel="Radar Ende zu Ende", teaser="T", inhalt_html="<p>x</p>", kategorie="kino",
            schlagworte=["Kino"], seo_titel="SEO", meta_beschreibung="Meta", bild_datei=name,
            bild_alt="Grafik mit der Überschrift: Radar Ende zu Ende",
            bild_credit="Grafik: Tamil.de", quelle_url="https://q.de", quelle_name="Q", relevanz=7, original_json={},
        ))
        # Lizenz-Gate: ohne vollständigen Datensatz ginge nichts hinaus (Spezifikation Bilder 3.3)
        lizenz.anlegen(store, datei=name, daten=karte.data, draft_id=draft_id,
                       felder=lizenz.datensatz(karte, titel="Radar Ende zu Ende"))
        store.db.execute("UPDATE drafts SET story_id = 4711 WHERE id = ?", (draft_id,))
        store.db.commit()
        row = store.claim_draft(draft_id, von="test")
        wp = publisher.make_wordpress(settings)
        assert isinstance(wp, TamilRadarClient)
        info = publisher.publish_draft(row, settings, wp, store)
        created.append(info["post_id"])
        assert info["status"] == "draft" and "action=edit" in info["link"]
        assert store.get_draft(draft_id)["status"] == "in_wordpress"
    got = wp.get(uid)
    assert got["meta"]["quelle_name"] == "Q" and got["meta"]["radar_relevanz"] == 7 and got["featured_media"] > 0
    assert got["meta"]["radar_story_id"] == 4711  # Story-Verweis wird nicht wie die Relevanz auf 10 begrenzt
    assert got["meta"]["bild_lizenz"] == "tamil-grafik" and got["meta"]["bild_lizenz_url"] == ""  # Lizenz-Meta (L19)


def test_korrektur_aendert_text_und_termin_nicht_adresse_bild_status(client):
    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    row = {"uid": uid, "typ": "event", "titel": f"Fest {uid}", "teaser": "Alt", "inhalt_html": "<p>Alt.</p>",
           "kategorie": "events", "schlagworte": ["Fest"], "event_datum": "2030-01-05T18:00", "event_ort": "Halle, Hamm",
           "ort": "Hamm", "ticket_url": "https://example.test/t", "fakten": {}, "quelle_name": "Q",
           "quelle_url": "https://example.test/a"}
    neu = c.create({**publisher.plugin_payload(row, load_settings(), "publish"), "bild": {
        "daten": _png(), "dateiname": "fest.png", "alt": "Halle", "credit": "Foto: Test"}})
    created.append(neu["id"])
    c.update(uid, publisher.korrektur_payload({**row, "titel": f"Fest verlegt {uid}", "inhalt_html": "<p>Neu.</p>",
                                               "event_datum": "2030-01-12T18:00", "ticket_url": ""}))
    post = requests.get(f"{URL}/wp-json/wp/v2/posts/{neu['id']}", params={"context": "edit"}, auth=(USER, PW),
                        timeout=30).json()
    assert post["title"]["raw"] == f"Fest verlegt {uid}" and "Neu." in post["content"]["raw"]
    assert post["status"] == "publish" and post["link"] == neu["link"] and post["featured_media"]
    meta = post["meta"]
    assert meta["event_datum"].startswith("2030-01-12") and not meta.get("ticket_url")


def test_kinoliste_waechst_auf_der_website_an_derselben_adresse(tmp_path, monkeypatch, client):
    """Ganzer Weg: Liste mit einem Kino online, am Abend kommen zwei Kinos dazu, die Seite zeigt alle drei."""
    from datetime import datetime, timedelta

    from news_radar import kino_providers as kp
    from news_radar import kinoliste, pipeline
    from news_radar.workflow import repo
    from news_radar.workflow.orchestrator import kino_text

    c, created = client
    monkeypatch.setenv("RADAR_AUTOPILOT", "an")
    settings = load_settings()
    settings.data_dir, settings.wp_url, settings.wp_user, settings.wp_app_password = tmp_path, URL, USER, PW
    film = f"Probefilm {uuid.uuid4().hex[:6]}"

    def liste(*orte):
        wann = datetime.now(kp.TZ).replace(hour=20, minute=0, second=0, microsecond=0) + timedelta(days=1)
        return kp.aggregate_shows([kp.Show(film, f"Kino {o}", o, "DE", start=wann) for o in orte], quelle="kinoheld")[0]

    alt, neu = liste("Mainz"), liste("Mainz", "Bremen", "Essen")
    row = {"uid": alt.uid, "typ": "kino_termine", "kategorie": "kino", "fakten": alt.facts, "fingerprint": alt.fingerprint,
           "quelle_name": "Kinoprogramme", "quelle_url": "https://example.test/k", "relevanz": 8, "hinweise": [],
           "original_json": {}, **kino_text(alt.facts)}
    online = c.create(publisher.plugin_payload(row, settings, "publish"))
    created.append(online["id"])
    with Store(settings.db_path) as store:
        did = store.insert_draft(row)
        store._write("UPDATE drafts SET status = 'veroeffentlicht', wp_post_id = ? WHERE id = ?", (online["id"], did))
        repo.aktion(store, wer="dienst", aktion="veroeffentlicht", draft_id=did, fassung=repo.fassung_hash(store.get_draft(did)))
        assert pipeline.refresh_kino([neu], store, {neu.uid})
        assert kinoliste.uebertragen(settings, store, c) == 1 and kinoliste.uebertragen(settings, store, c) == 0
    seite = requests.get(online["link"], timeout=30)
    assert seite.status_code == 200 and "3 Spielorte" in seite.text
    assert all(f"Kino {o}" in seite.text for o in ("Mainz", "Bremen", "Essen"))


def _probe(c, created, uid, **mehr):
    post = c.create({"titel": "Probe", "inhalt": "<p>Text des Radars.</p>", "teaser": "Teaser", "status": "publish",
                     "meta": {"radar_uid": uid}, **mehr})
    created.append(post["id"])
    return post


def test_anfuehrungszeichen_backslash_und_umbruch_bleiben(client):
    c, created = client
    fakten = {"film": 'Der „Boss“ sagt "Hallo"', "kinos": [], "hinweis": "Zeile 1\nZeile 2 \\ Ende"}
    uid = f"test-{uuid.uuid4().hex[:10]}"
    meta = {"radar_uid": uid, "kino_fakten": fakten, "bild_credit": 'Foto: "A" \\ B'}
    post = _probe(c, created, uid, meta=meta)
    assert post["meta"]["kino_fakten"] == fakten and post["meta"]["bild_credit"] == 'Foto: "A" \\ B'
    assert c.update(uid, {"meta": {"kino_fakten": fakten}})["meta"]["kino_fakten"] == fakten


def test_gleichzeitige_aufrufe_legen_einen_beitrag_an(client):
    from concurrent.futures import ThreadPoolExecutor

    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    payload = {"titel": "Gleichzeitig", "inhalt": "<p>Text.</p>", "status": "draft", "meta": {"radar_uid": uid}}
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda _: TamilRadarClient(URL, USER, PW)._req("POST", "beitrag", json=payload), range(4)))
    ids = {d["id"] for code, d in codes if code == 201}
    created.extend(ids)
    assert len(ids) == 1 and all(code in (201, 409, 503) for code, _ in codes)
    assert c.create(payload)["id"] in ids  # die Sperre ist wieder frei


def test_papierkorb_zaehlt_als_vorhanden(client, wp_admin):
    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    post = _probe(c, created, uid)
    assert requests.delete(f"{URL}/wp-json/wp/v2/posts/{post['id']}", auth=wp_admin, timeout=30).status_code == 200
    dup = c.create({"titel": "Probe", "inhalt": "<p>x</p>", "status": "publish", "meta": {"radar_uid": uid}})
    assert dup["duplikat"] and dup["id"] == post["id"] and dup["status"] == "trash"


def test_handarbeit_in_wordpress_wird_erkannt_und_nicht_ueberschrieben(client, wp_admin):
    from news_radar.wordpress import VonHandGeaendert

    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    post = _probe(c, created, uid)
    assert post["von_hand"] is False
    neu = {"titel": "Probe 2", "inhalt": "<p>Zweite Fassung.</p>", "teaser": "T2", "nur_unberuehrt": True}
    assert c.update(uid, neu)["von_hand"] is False
    r = requests.post(f"{URL}/wp-json/wp/v2/posts/{post['id']}", json={"title": "Von Hand verbessert"}, auth=wp_admin, timeout=30)
    assert r.status_code == 200 and c.get(uid)["von_hand"] is True
    with pytest.raises(VonHandGeaendert):
        c.update(uid, neu)
    assert c.get(uid)["titel"] == "Von Hand verbessert"
    assert c.update(uid, {"meta": {"ort": "Hamm"}})["von_hand"] is True  # nur Daten: die Handarbeit bleibt erkannt
    assert c.update(uid, {**neu, "nur_unberuehrt": False})["titel"] == "Probe 2"


def test_freigabe_bringt_vorhandenen_entwurf_online(tmp_path, client):
    c, created = client
    uid = f"test-{uuid.uuid4().hex[:10]}"
    _probe(c, created, uid, status="draft")
    settings = load_settings()
    settings.data_dir = tmp_path
    with Store(settings.db_path) as store:
        did = store.insert_draft({"uid": uid, "typ": "artikel", "titel": "Freigegebene Fassung", "teaser": "T", "kategorie": "news",
                                  "inhalt_html": "<p>Freigegeben.</p>", "quelle_url": "https://example.test/a", "quelle_name": "Q",
                                  "hinweise": [], "relevanz": 5, "original_json": {}})
        info = publisher.publish_via_plugin(store.get_draft(did), settings, c, store, "publish")
    assert info["status"] == "publish" and c.get(uid)["status"] == "publish" and c.get(uid)["titel"] == "Freigegebene Fassung"
