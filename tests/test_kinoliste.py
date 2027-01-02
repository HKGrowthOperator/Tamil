"""Veröffentlichte Kinolisten wachsen weiter: neue Spielorte kommen auf die Website, ohne dass jemand klickt (Testsystem)."""
from datetime import timedelta

import pytest

from news_radar import kino_providers as kp
from news_radar import kinoliste, pipeline, publisher, schalter
from news_radar.store import Store
from news_radar.workflow import repo
from news_radar.workflow.orchestrator import kino_text
from news_radar.wordpress import TamilRadarClient
from tests.test_agent import _row
from tests.test_autopilot import PluginSession
from tests.test_kino_scans import _termin, settings  # noqa: F401

TEST = "https://test.example"


class Live(PluginSession):
    fehler = 0

    def request(self, method, url, timeout=None, json=None, **kw):
        antwort = super().request(method, url, timeout=timeout, json=json, **kw)
        antwort.status_code = self.fehler or 200
        return antwort


def _item(*orte, tage=0, film="Irandu Vaanam"):
    shows = [kp.Show(film, f"Kino {o}", o, "DE", start=_termin(19) + timedelta(days=tage)) for o in orte]
    return kp.aggregate_shows(shows, quelle="kinoheld")[0]


def _entwurf(item, **extra):
    felder = kino_text(item.facts)
    return _row(item.uid, felder["titel"]) | felder | {
        "typ": "kino_termine", "fakten": item.facts, "hinweise": [], "fingerprint": item.fingerprint, **extra}


def _online(store, item, **extra):
    did = store.insert_draft(_entwurf(item, **extra))
    store._write("UPDATE drafts SET status = 'veroeffentlicht', wp_post_id = 7, wp_link = ? WHERE id = ?", (TEST + "/x/", did))
    repo.aktion(store, wer="dienst", aktion="veroeffentlicht", draft_id=did, fassung=repo.fassung_hash(store.get_draft(did)))
    return did


@pytest.fixture
def radar(settings, monkeypatch):  # noqa: F811
    monkeypatch.setenv("RADAR_AUTOPILOT", "an")
    settings.wp_url = TEST
    with Store(settings.db_path) as store:
        session = Live()
        yield settings, store, session, TamilRadarClient(TEST, "u", "p", session=session)


def test_neue_kinos_kommen_von_selbst_auf_die_website(radar):
    settings, store, session, wp = radar  # noqa: F811
    did = _online(store, _item("Mainz"))
    neu = _item("Mainz", "Bremen", "Essen")
    assert len(pipeline.refresh_kino([neu], store, {neu.uid})) == 1
    assert "3 Spielorte" in store.get_draft(did)["titel"]
    publisher.publish_approved(settings, store, wp=wp)
    (methode, _, gesendet), = session.aufrufe
    assert methode == "PUT" and "3 Kinos" in gesendet["inhalt"] and "status" not in gesendet
    assert {k["stadt"] for k in gesendet["meta"]["kino_fakten"]["kinos"]} == {"Mainz", "Bremen", "Essen"}
    publisher.publish_approved(settings, store, wp=wp)
    pipeline.refresh_kino([neu], store, {neu.uid})
    publisher.publish_approved(settings, store, wp=wp)
    assert len(session.aufrufe) == 1 and not kinoliste.korrektur_offen(store, store.get_draft(did))


def test_abgelaufene_vorstellung_allein_ist_keine_aenderung(radar):
    _, store, _, _ = radar
    morgen = _item("Mainz")
    alt = {**morgen.facts, "kinos": [{**morgen.facts["kinos"][0], "termine": [
        (_termin(19) - timedelta(days=3)).isoformat(timespec="minutes"), *morgen.facts["kinos"][0]["termine"]]}]}
    did = _online(store, morgen, fakten=alt, fingerprint="alt")
    assert pipeline.refresh_kino([morgen], store, {morgen.uid}) == [] and store.get_draft(did)["hinweise"] == []


@pytest.mark.parametrize("fall", ["autopilot_aus", "tamil_de", "eng", "schalter", "autopilot_schalter"])
def test_ohne_regel_wartet_die_liste_im_cockpit(radar, monkeypatch, fall):
    settings, store, session, wp = radar  # noqa: F811
    did = _online(store, _item("Mainz"))
    if fall == "autopilot_aus":
        monkeypatch.setenv("RADAR_AUTOPILOT", "")
    elif fall == "eng":
        monkeypatch.setenv("RADAR_AUTOPILOT_UMFANG", "eng")
    elif fall == "tamil_de":
        settings.wp_url = "https://www.tamil.de"
    else:
        schalter.setzen(store, "website" if fall == "schalter" else "autopilot", True, wer="luis", grund="Test")
    neu = _item("Mainz", "Bremen")
    pipeline.refresh_kino([neu], store, {neu.uid})
    publisher.publish_approved(settings, store, wp=wp)
    assert session.aufrufe == [] and kinoliste.korrektur_offen(store, store.get_draft(did))


def test_ungesendete_aenderung_eines_menschen_geht_nicht_ungefragt_mit(radar):
    settings, store, session, wp = radar  # noqa: F811
    did = _online(store, _item("Mainz"))
    store.update_draft(did, titel="Mein Titel", teaser="halb fertig")
    for orte in (("Mainz", "Bremen"), ("Mainz", "Bremen", "Essen")):
        neu = _item(*orte)
        pipeline.refresh_kino([neu], store, {neu.uid})
        publisher.publish_approved(settings, store, wp=wp)
    d = store.get_draft(did)
    assert session.aufrufe == [] and d["titel"] == "Mein Titel" and len(d["fakten"]["kinos"]) == 3


def test_website_weg_wird_im_naechsten_lauf_nachgeholt(radar):
    settings, store, session, wp = radar  # noqa: F811
    _online(store, _item("Mainz"))
    neu = _item("Mainz", "Bremen")
    pipeline.refresh_kino([neu], store, {neu.uid})
    session.fehler = 503
    publisher.publish_approved(settings, store, wp=wp)
    session.fehler = 0
    publisher.publish_approved(settings, store, wp=wp)
    publisher.publish_approved(settings, store, wp=wp)
    assert len(session.aufrufe) == 2


def test_geloeschter_beitrag_wird_nicht_endlos_versucht(radar):
    settings, store, session, wp = radar  # noqa: F811
    did = _online(store, _item("Mainz"))
    neu = _item("Mainz", "Bremen")
    pipeline.refresh_kino([neu], store, {neu.uid})
    session.fehler = 404
    for _ in range(3):
        publisher.publish_approved(settings, store, wp=wp)
    assert len(session.aufrufe) == 1 and kinoliste.korrektur_offen(store, store.get_draft(did))


def test_offener_entwurf_zieht_titel_und_text_mit(radar):
    _, store, _, _ = radar
    item, neu = _item("Mainz"), _item("Mainz", "Bremen")
    did = store.insert_draft(_entwurf(item))
    pipeline.refresh_kino([neu], store, {neu.uid})
    d = store.get_draft(did)
    assert "2 Spielorte" in d["titel"] and "2 Kinos" in d["inhalt_html"] and "Bremen" in d["schlagworte"]


class VonHand(Live):
    """WordPress meldet: jemand hat den Text dort geändert."""

    def request(self, method, url, timeout=None, json=None, **kw):
        antwort = super().request(method, url, timeout=timeout, json=json, **kw)
        if (json or {}).get("nur_unberuehrt"):
            antwort.status_code = 409
            antwort.json = lambda: {"code": "tamil_radar_von_hand", "data": {"status": 409}}
        return antwort


def test_text_von_hand_in_wordpress_bleibt_nur_spielzeiten_kommen_dazu(radar):
    settings, store, _, _ = radar  # noqa: F811
    did = _online(store, _item("Mainz"))
    session = VonHand()
    wp = TamilRadarClient(TEST, "u", "p", session=session)
    neu = _item("Mainz", "Bremen")
    pipeline.refresh_kino([neu], store, {neu.uid})
    assert kinoliste.uebertragen(settings, store, wp) == 1
    gesendet = session.aufrufe[-1][2]
    assert set(gesendet) == {"meta"} and len(gesendet["meta"]["kino_fakten"]["kinos"]) == 2
    assert "von Hand" in [a for a in repo.aktionen(store, did) if a["aktion"] == kinoliste.UEBERTRAGEN][0]["notiz"]
    assert kinoliste.uebertragen(settings, store, wp) == 0
