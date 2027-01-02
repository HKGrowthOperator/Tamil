"""Korrektur: gespeicherte Änderungen eines schon veröffentlichten Beitrags auf die Website übertragen."""

from news_radar import schalter
from news_radar.publisher import korrektur_payload
from news_radar.workflow import repo
from news_radar.wordpress import TamilRadarClient
from tests.test_autopilot import PluginSession, _veroeffentlicht, app, entwurf, login, settings, store  # noqa: F401


class Live(PluginSession):
    def __init__(self, code=200):
        super().__init__()
        self.code = code

    def request(self, method, url, timeout=None, json=None, **kw):
        antwort = super().request(method, url, timeout=timeout, json=json, **kw)
        antwort.status_code = self.code
        return antwort


def _wp(app, session):
    app.extensions["wordpress"] = TamilRadarClient("https://www.tamil.de", "u", "p", session=session)
    return session


def _senden(client, token, store, did, **extra):
    daten = {"_csrf": token, "stand": store.get_draft(did)["stand"], **extra}
    return client.post(f"/entwurf/{did}/korrektur", data=daten, follow_redirects=True)


def test_korrektur_uebertraegt_text_ohne_status_slug_und_bild(app, store):
    did = _veroeffentlicht(store)
    session = _wp(app, Live())
    client, token = login(app, "priya")
    store.update_draft(did, titel="Lichterfest in Hamm am Sonntag")
    seite = _senden(client, token, store, did).get_data(as_text=True)
    (methode, url, last), = session.aufrufe
    assert methode == "PUT" and "/beitrag/" in url and last["titel"] == "Lichterfest in Hamm am Sonntag"
    assert not {"status", "slug", "bild", "datum"} & set(last)
    d = store.get_draft(did)
    assert d["status"] == "veroeffentlicht" and d["wp_link"] == "https://www.tamil.de/lichterfest/"
    z, = [a for a in repo.aktionen(store, did) if a["aktion"] == "korrigiert"]
    assert (z["wer"], z["kanal"], z["fassung_hash"]) == ("priya", "website", repo.fassung_hash(d))
    assert "Korrektur ist online" in seite


def test_seite_zeigt_ungesendete_aenderung_bis_zur_uebertragung(app, store):
    did = _veroeffentlicht(store)
    repo.aktion(store, wer="dienst", aktion="veroeffentlicht", draft_id=did, kanal="website",
                fassung=repo.fassung_hash(store.get_draft(did)))
    _wp(app, Live())
    client, token = login(app, "priya")
    hinweis = "noch nicht auf der Website"
    assert hinweis not in client.get(f"/entwurf/{did}").get_data(as_text=True)
    store.update_draft(did, teaser="Neuer Teaser")
    assert hinweis in client.get(f"/entwurf/{did}").get_data(as_text=True)
    _senden(client, token, store, did)
    assert hinweis not in client.get(f"/entwurf/{did}").get_data(as_text=True)


def test_geleerte_terminfelder_werden_auf_der_website_geleert(store):
    did = entwurf(store, typ="event", event_datum="2027-02-14T18:00")
    meta = korrektur_payload({**store.get_draft(did), "ticket_url": "", "fakten": {}})["meta"]
    assert meta["event_datum"].startswith("2027-02-14") and meta["ticket_url"] == "" and meta["event_ende"] == ""
    assert "meta" not in korrektur_payload(store.get_draft(entwurf(store, uid="b")))


def test_korrektur_rechte_stopp_fehler_und_alter_stand(app, store):
    did = _veroeffentlicht(store)
    session = _wp(app, Live())
    lena, ltoken = login(app, "lena")
    assert _senden(lena, ltoken, store, did).status_code == 403
    client, token = login(app, "priya")
    alt = store.get_draft(did)["stand"]
    store.update_draft(did, titel="Inzwischen geändert")
    assert "inzwischen geändert" in _senden(client, token, store, did, stand=alt).get_data(as_text=True)
    schalter.setzen(store, "website", True, wer="priya", grund="Test")
    assert "angehalten" in _senden(client, token, store, did).get_data(as_text=True)
    assert session.aufrufe == []
    schalter.setzen(store, "website", False, wer="priya", grund="Test")
    _wp(app, Live(500))
    assert "WordPress-Fehler" in _senden(client, token, store, did).get_data(as_text=True)
    offen = entwurf(store, uid="offen")
    assert "nur bei veröffentlichten" in _senden(client, token, store, offen).get_data(as_text=True)
    assert not [a for a in repo.aktionen(store, did) if a["aktion"] == "korrigiert"]


def test_handarbeit_in_wordpress_wird_erst_nach_ausdruecklichem_klick_ueberschrieben(app, store):
    class VonHand(Live):
        def request(self, method, url, timeout=None, json=None, **kw):
            antwort = super().request(method, url, timeout=timeout, json=json, **kw)
            if json.get("nur_unberuehrt"):
                antwort.status_code, antwort.json = 409, lambda: {"code": "tamil_radar_von_hand"}
            return antwort

    did = _veroeffentlicht(store)
    session = _wp(app, VonHand())
    client, token = login(app, "priya")
    seite = _senden(client, token, store, did).get_data(as_text=True)
    assert "direkt in WordPress geändert" in seite and 'name="ueberschreiben" value="1"' in seite
    assert not [a for a in repo.aktionen(store, did) if a["aktion"] == "korrigiert"]
    assert "ist online" in _senden(client, token, store, did, ueberschreiben="1").get_data(as_text=True)
    assert session.aufrufe[-1][2]["nur_unberuehrt"] is False
