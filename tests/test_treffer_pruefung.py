"""Treffer, die nur über ein mehrdeutiges Stichwort durchkommen, prüft erst die Rolle „signal“ (01.01.2027). Kein Netz."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import filtering
from news_radar.agents import relevance
from news_radar.store import Store
from news_radar.workflow import funde, orchestrator
from news_radar.workflow.fake import FakeAnthropic
from test_redaktion import ARTIKEL, settings  # noqa: F401 – Fixture
from news_radar.sources import NewsItem


def fund(titel, text="", quelle="Google News DACH · Blatt"):
    return NewsItem(title=titel, url=f"https://blatt.de/{abs(hash(titel))}", summary=text, source=quelle,
                    published=datetime.now(timezone.utc) - timedelta(hours=2))


def gewertet(item, settings):  # noqa: F811
    item.dach_score, item.ort = filtering.dach_score(item, settings.regions)
    return item


@pytest.mark.parametrize("titel", [
    "Kurdische Diaspora demonstriert in Berlin", "Urlaub in Sri Lanka: Condor fliegt ab Frankfurt",
    "Dortmund gegen Leverkusen: Vijay trifft", "BMW eröffnet Werk in Chennai, München zufrieden",
    "Siemens aus München investiert in Tamil Nadu", "Murugan heißt der neue Elefant im Zoo Zürich",
    "Tempel-Museum in Graz zeigt Ägypten", "Tamil party wins seat in parliament"])
def test_mehrdeutige_treffer_sind_nicht_eindeutig(titel, settings):  # noqa: F811
    assert not filtering.eindeutig(gewertet(fund(titel), settings), settings)


@pytest.mark.parametrize("titel", [
    "Tamilin aus Basel wird Grossrätin", "Tamilen demonstrieren in Genf", "Eelam Tamils rally outside German embassy",
    "Bharatanatyam-Abend in der Stadthalle Hamm", "Tamilische Jugendliche gewinnen Tanzwettbewerb",
    "சுவிஸ் நாட்டில் தமிழர் விழா", "Tamilen aus Tamil Nadu treffen sich in Köln"])
def test_eindeutige_treffer_brauchen_keine_rueckfrage(titel, settings):  # noqa: F811
    assert filtering.eindeutig(gewertet(fund(titel), settings), settings)


@pytest.mark.parametrize("titel", [
    "Sri-Lanker in Hamm: Familie soll abgeschoben werden", "Tausende beim Wagenfest in Hamm-Uentrop",
    "Flucht aus Sri Lanka: Wie ein Koch in Zug ankam", "Kottu Roti in Berlin: Neues Lokal",
    "Sri Lanker in Düsseldorf wegen Kriegsverbrechen vor Gericht"])
def test_meldungen_ohne_das_wort_tamilisch_gehen_nicht_mehr_verloren(titel, settings):  # noqa: F811
    item = fund(titel)
    picked = filtering.select([item], settings, set(), [])
    assert picked or relevance.grauzone([item], settings, set(), set())


def _scan(settings, store, client, items):  # noqa: F811
    ctx = orchestrator.kontext(settings, store, client=client, fetch_text=lambda u: ARTIKEL, suche=lambda q: [])
    return orchestrator.scan(ctx, items)


def _urteil(**relevanz):
    return {"signal": lambda u, s, r: {"bewertungen": [
        {"nr": m["nr"], "relevanz": 8 if "Hamm" in m["titel"] else 2, "land": "DE", "grund": "x", "risiko": "keins"}
        for m in __import__("news_radar.workflow.fake", fromlist=["block"]).block(u, "meldungen")]}}


def test_falscher_treffer_belegt_keinen_platz_am_tag(settings):  # noqa: F811
    falsch, echt = fund("Kurdische Diaspora demonstriert in Berlin"), fund("Sri-Lanker in Hamm gründen Chor", "Diaspora")
    klar = fund("Tamilische Schule in Köln feiert Jubiläum")
    client = FakeAnthropic(_urteil())
    with Store(settings.db_path) as store:
        _scan(settings, store, client, [falsch, echt, klar])
        titel = {r[0] for r in store.db.execute("SELECT titel FROM stories")}
        assert titel == {echt.title, klar.title}
        assert client.rollen().count("signal") == 1  # gebündelt
        assert falsch.uid in store.seen_uids()
        _scan(settings, store, client, [falsch, echt, klar])
        assert client.rollen().count("signal") == 1  # einmal beurteilt, nie wieder bezahlt


def test_ausfall_der_pruefung_verliert_nichts(settings):  # noqa: F811
    item = fund("Sri-Lanker in Hamm gründen Chor", "Diaspora")
    with Store(settings.db_path) as store:
        _scan(settings, store, FakeAnthropic(fehler={"signal": TimeoutError("weg")}), [item])
        assert item.uid not in store.seen_uids() and item.uid in funde.offene(store)
        _scan(settings, store, FakeAnthropic(_urteil()), [])
        assert store.db.execute("SELECT COUNT(*) FROM stories").fetchone()[0] == 1
