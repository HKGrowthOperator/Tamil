"""Probelauf: je Dienst ein echter kleiner Aufruf, verständliche Ergebnisse, nie ein Zugang in der Ausgabe."""

from datetime import timedelta, timezone, datetime
from types import SimpleNamespace

import pytest
import requests

from news_radar import probelauf, schalter
from news_radar.config import load_settings
from news_radar.workflow import stoerung, zustand
from news_radar.workflow.fake import FakeAnthropic
from news_radar.workflow.providers import Claude
from news_radar.wordpress import TamilRadarClient
from test_autopilot import NUTZER, app, login, settings, store  # noqa: F401

GUT = {"stadt": "Hamm", "datum": "2027-01-15"}
WP = {"plugin": "1.1.0", "kann_publish": True, "kategorien": {c.slug: 1 for c in load_settings().categories}}


class Netz:
    """WordPress: antwortet immer gleich oder wirft."""

    def __init__(self, code=200, daten=None, fehler=None):
        self.code, self.daten, self.fehler, self.headers, self.auth = code, WP if daten is None else daten, fehler, {}, None

    def request(self, *_a, **_kw):
        if self.fehler:
            raise self.fehler
        return SimpleNamespace(status_code=self.code, json=lambda: self.daten, text="")


class Kaputt(Exception):
    def __init__(self, status):
        super().__init__("invalid x-api-key")
        self.status_code = status


@pytest.fixture
def probe(settings, store, monkeypatch):  # noqa: F811
    settings.wp_url, settings.wp_user, settings.wp_app_password = "https://test.example", "radar", "pass-GEHEIM"
    settings.unsplash_key = settings.pexels_key = settings.notify_webhook = ""
    monkeypatch.setattr(probelauf.sources, "_get", lambda *_a, **_k: SimpleNamespace(content=b"<item><item>"))

    def los(fake=None, wp=None, env=None):
        fake = fake or FakeAnthropic({"probelauf": GUT})
        punkte = probelauf.lauf(settings, store, env=env or {}, claude=Claude(settings, store, client=fake),
                                wp=TamilRadarClient("https://test.example", "u", "p", session=wp or Netz()))
        return fake, {p.name: p for p in punkte}
    return los


def test_ein_aufruf_je_modell_und_alles_in_ordnung(probe, settings, store):  # noqa: F811
    fake, p = probe()
    modelle = {settings.modell_fuer(r) for r in probelauf.ROLLEN_NAME}
    assert sorted(r["kwargs"]["model"] for r in fake.requests) == sorted(modelle)
    assert {p[f"Modell {m}"].stand for m in modelle} == {"ok"} and p["Website"].stand == p["Suche"].stand == "ok"
    assert p["Symbolfotos"].stand == p["Meldungen"].stand == p["Sicherung außerhalb"].stand == "aus"
    assert store.db.execute("SELECT COUNT(*) FROM agent_usage WHERE rolle = 'probelauf' AND kosten_usd > 0").fetchone()[0] == len(modelle)
    assert not store.list_drafts("neu") or all(d["typ"] != "probelauf" for d in store.list_drafts("neu"))


def test_jede_rolle_kommt_vor():
    from news_radar.config import ROLLEN_MODELLE

    assert set(probelauf.ROLLEN_NAME) == set(ROLLEN_MODELLE)


def test_falscher_schluessel_wird_einmal_gemeldet_und_nach_der_reparatur_sofort_neu_probiert(probe, store):  # noqa: F811
    fake, p = probe(FakeAnthropic(fehler={"probelauf": Kaputt(401)}))
    assert len(fake.requests) == 1
    punkt, = [x for n, x in p.items() if n.startswith("Modell")]
    assert punkt.stand == "fehler" and "Schlüssel, Guthaben" in punkt.handgriff
    assert stoerung.pausiert(store)
    _, p = probe()  # die Pause von zehn Minuten hält den nächsten Probelauf nicht auf
    assert all(x.stand == "ok" for n, x in p.items() if n.startswith("Modell")) and not stoerung.stand(store)


def test_ein_unbrauchbares_modell_verdeckt_die_anderen_nicht(probe):
    _, p = probe(FakeAnthropic({"probelauf": [{"stadt": "Köln", "datum": "2027-01-15"}, GUT, GUT]}))
    assert sorted(x.stand for n, x in p.items() if n.startswith("Modell")) == ["achtung", "ok", "ok"]


def test_stopp_schalter_verhindert_den_aufruf(probe, store):  # noqa: F811
    schalter.setzen(store, "redaktion", True, wer="test", grund="Probe")
    fake, p = probe()
    assert not fake.requests and p["Modelle"].stand == "aus"


@pytest.mark.parametrize("wp,stand,wort", [
    (Netz(401, {}), "fehler", "lehnt den Zugang ab"),
    (Netz(404, {"code": "rest_no_route"}), "fehler", "Plugin"),
    (Netz(200, WP | {"plugin": "1.0.9"}), "achtung", "älter"),
    (Netz(200, WP | {"kann_publish": False}), "fehler", "darf nicht veröffentlichen"),
    (Netz(200, WP | {"kategorien": {}}), "achtung", "fehlen Kategorien"),
    (Netz(fehler=requests.ConnectionError("https://test.example/GEHEIM")), "fehler", "nicht erreichbar"),
])
def test_website_sagt_was_fehlt(probe, settings, wp, stand, wort):  # noqa: F811
    settings.wp_post_status = "publish"
    p = probe(wp=wp)[1]["Website"]
    assert p.stand == stand and wort in p.text and p.handgriff and "GEHEIM" not in p.text


def test_meldungen_und_sicherung_nennen_keine_zugaenge(probe, settings, monkeypatch):  # noqa: F811
    settings.notify_webhook = "https://hooks.example/GEHEIM"
    texte = []

    def post(url, json=None, **_kw):
        texte.append(json["text"])
        raise requests.ConnectionError(f"Max retries exceeded with url: {url}")
    monkeypatch.setattr(probelauf.notify.requests, "post", post)
    monkeypatch.setattr(probelauf.sicherung_extern, "_stand_von",
                        lambda *_a: (_ for _ in ()).throw(requests.ConnectionError("host https://s3.example/GEHEIM weg")))
    env = {"SICHERUNG_S3_URL": "https://s3.example/GEHEIM", "SICHERUNG_S3_ID": "GEHEIM", "SICHERUNG_S3_GEHEIMNIS": "GEHEIM"}
    _, p = probe(env=env)
    assert p["Meldungen"].stand == p["Sicherung außerhalb"].stand == "fehler" and "Probelauf" in texte[0]
    assert "GEHEIM" not in probelauf.tabelle(list(p.values()))


def test_cockpit_startet_zeigt_und_schuetzt_den_probelauf(app, store, monkeypatch, probe):  # noqa: F811
    gestartet = []
    monkeypatch.setattr(probelauf, "starten", lambda s: gestartet.append(s))
    monkeypatch.setitem(NUTZER, "luis", ("geheim", "admin"))
    client, token = login(app, "luis")
    assert "Probelauf starten" in client.get("/bereit").get_data(as_text=True)
    client.post("/bereit/probelauf", data={"_csrf": token})
    assert len(gestartet) == 1
    probe()
    assert "Antwortet richtig" in client.get("/bereit").get_data(as_text=True)
    zustand.setzen(store, probelauf.SCHLUESSEL, '{"beginn": "%s", "punkte": null}' % datetime.now(timezone.utc).isoformat())
    assert "Läuft gerade" in client.get("/bereit").get_data(as_text=True)
    client.post("/bereit/probelauf", data={"_csrf": token})
    assert len(gestartet) == 1
    assert not probelauf.letzter(store, datetime.now(timezone.utc) + timedelta(minutes=6))["laeuft"]


def test_nur_admin_startet(app, monkeypatch):  # noqa: F811
    monkeypatch.setattr(probelauf, "starten", lambda s: pytest.fail("darf nicht starten"))
    client, token = login(app, "priya")
    assert client.post("/bereit/probelauf", data={"_csrf": token}).status_code == 403
