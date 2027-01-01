"""Gleiche Geschichte trotz anderer Überschrift oder Sprache (agents/dubletten.py)."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import sources
from news_radar.agents import cluster, dubletten
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic, block

TITEL_DE = "Tausende Tamilen demonstrieren vor der UNO in Genf"
TEXT_DE = ("Mehrere tausend Tamilinnen und Tamilen haben am 3. März 2027 in Genf vor dem Sitz der Vereinten Nationen "
           "demonstriert. Sie fordern eine internationale Untersuchung der Kriegsverbrechen in Sri Lanka. Die Polizei "
           "sprach von 4500 Teilnehmern. Die Kundgebung auf der Place des Nations verlief friedlich. "
           "Viele waren mit Bussen aus Deutschland und Frankreich angereist. Am Abend sprachen Angehörige von "
           "Vermissten und zeigten Fotos ihrer Familien. Die Veranstalter übergaben eine Erklärung mit sechs Forderungen.")
TITEL_EN = "Tamils rally outside UN in Geneva"
TEXT_EN = "About 4,500 people gathered in Geneva to demand an international investigation, police said."


@pytest.fixture
def settings(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "NOTIFY_WEBHOOK_URL", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY",
                "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path / "data"
    return s


def meldung(titel, text, url, source="Ruhr Nachrichten", **kw):
    return sources.NewsItem(title=titel, url=url, summary=text, source=source,
                            published=datetime.now(timezone.utc) - timedelta(hours=1), kind="news", **kw)


def alles_gleich(user, system, req):
    return {"entscheidungen": [{"nr": p["nr"], "gleiche_story": True, "grund": "gleiches Ereignis"}
                               for p in block(user, "paare")]}


@pytest.mark.parametrize("a, b, kandidat", [
    (f"{TITEL_DE}. {TEXT_DE}", f"{TITEL_EN}. {TEXT_EN}", True),
    ("100.000 Gäste beim Tempelfest in Hamm", "Hindu-Gemeinde zieht durch Uentrop: Hamm feiert", True),
    ("Tamilin aus Zürich gewinnt Schachturnier", "சூரிச் நகரில் தமிழ் மாணவி சதுரங்கப் போட்டியில் வெற்றி", True),
    ("Kundgebung in Genf", "Rally in Geneva", True),
    ("Konzert von Anirudh in Köln", "Konzert von Anirudh in Zürich", False),  # Orte widersprechen sich
    ("Tamilischer Verein lädt ein", "Sri Lanka: Tamilen warten auf Nachrichten", False),  # nur Allerweltswörter
    ("Pongal 2027 wird gefeiert", "Ausblick auf 2027", False),  # Jahreszahl ist kein Merkmal
])
def test_merkmale_waehlen_kandidaten(settings, a, b, kandidat):
    p = dubletten.punkte(dubletten.merkmale(a, settings), dubletten.merkmale(b, settings))
    assert (p >= dubletten.SCHWELLE) is kandidat, p


def _ctx(settings, store, client, text=TEXT_DE):
    return orchestrator.kontext(settings, store, client=client, fetch_text=lambda u: text, suche=lambda q: [])


@pytest.mark.parametrize("gleich", [True, False])
def test_scan_legt_englische_meldung_zur_deutschen_story(settings, gleich):
    client = FakeAnthropic({"cluster": alles_gleich} if gleich else None)
    with Store(settings.db_path) as store:
        sid = repo.story_anlegen(store, typ="news", titel=TITEL_DE, ort="Genf")
        repo.dokument_hinzufuegen(store, sid, url="https://a.example/1", titel=TITEL_DE, text=TEXT_DE)
        z = cluster.zuordnen(_ctx(settings, store, client), [meldung(TITEL_EN, TEXT_EN, "https://b.example/2")])[0]
    assert client.rollen() == ["cluster"] and "4500 Teilnehmern" in client.requests[0]["user"]
    assert z.story_id == (sid if gleich else None)


def test_zwei_sprachen_im_selben_scan_werden_eine_story(settings):
    client = FakeAnthropic({"cluster": alles_gleich})
    with Store(settings.db_path) as store:
        z = cluster.zuordnen(_ctx(settings, store, client), [
            meldung(TITEL_DE, TEXT_DE, "https://a.example/1"), meldung(TITEL_EN, TEXT_EN, "https://b.example/2")])
    assert z[0].bezug is None and z[1].bezug == 0


def test_ohne_gemeinsame_merkmale_kein_aufruf(settings):
    client = FakeAnthropic()
    with Store(settings.db_path) as store:
        repo.story_anlegen(store, typ="news", titel="Kulturverein Basel eröffnet Bibliothek", ort="Basel")
        cluster.zuordnen(_ctx(settings, store, client), [meldung(TITEL_DE, TEXT_DE, "https://a.example/1")])
    assert client.requests == []


def test_ausfall_des_modells_haelt_den_scan_nicht_an(settings):
    client = FakeAnthropic(fehler={"cluster": RuntimeError("kaputt")})
    with Store(settings.db_path) as store:
        z = cluster.zuordnen(_ctx(settings, store, client), [
            meldung(TITEL_DE, TEXT_DE, "https://a.example/1"), meldung(TITEL_EN, TEXT_EN, "https://b.example/2")])
    assert [x.story_id for x in z] == [None, None] and z[1].bezug is None


def _zwei_storys(settings, store, client):
    """Beim Scan nicht erkannt (Titel ohne Merkmale); erst der Volltext zeigt dieselbe Geschichte."""
    ids = []
    for n, titel in enumerate((TITEL_DE, "Eelam-Diaspora zeigt Flagge"), 1):
        url = f"https://quelle{n}.example/{n}"
        sid = repo.story_anlegen(store, typ="news", titel=titel)
        repo.dokument_hinzufuegen(store, sid, url=url, publisher=f"Quelle {n}", titel=titel, text="kurz", primaer=True)
        orchestrator.jobs.einreihen(store, sid, "recherche", payload={"url": url})
        orchestrator.abarbeiten(_ctx(settings, store, client))
        ids.append(sid)
    return ids


@pytest.mark.parametrize("gleich", [True, False])
def test_dublette_endet_vor_dem_schreiben_und_gibt_ihre_quelle_ab(settings, gleich):
    client = FakeAnthropic({"cluster": alles_gleich} if gleich else
                           {"cluster": lambda u, s, r: {"entscheidungen": []}})
    with Store(settings.db_path) as store:
        erste, zweite = _zwei_storys(settings, store, client)
        entwuerfe = store.list_drafts("neu")
        story = repo.story(store, zweite)
        urls = {d.url for d in repo.dokumente(store, erste)}
    assert client.rollen().count("text") == (1 if gleich else 2)
    assert len(entwuerfe) == (1 if gleich else 2)
    if gleich:
        assert story["status"] == "verworfen" and story["notiz"].startswith(f"Doppelt: gleiche Geschichte wie Story {erste}")
        assert "https://quelle2.example/2" in urls
        assert any("https://quelle2.example/2" in h for h in entwuerfe[0]["hinweise"])


def test_adresse_einer_dublette_fuehrt_zur_lebenden_story(settings):
    with Store(settings.db_path) as store:
        alt = repo.story_anlegen(store, typ="news", titel="Dublette", status="verworfen")
        neu = repo.story_anlegen(store, typ="news", titel="Ziel", status="fertig")
        for sid in (alt, neu):
            repo.dokument_hinzufuegen(store, sid, url="https://a.example/x", titel="t", text="t")
        assert repo.story_zu(store, url="https://a.example/x") == neu


@pytest.mark.parametrize("tage, eigene", [(-2, True), (3, False)])
def test_bericht_nach_dem_fest_wird_eigener_artikel(settings, tage, eigene):
    """Die Ankündigung ist fertig; der Bericht danach trägt fast dieselbe Überschrift und darf nicht in ihr verschwinden."""
    tag = (datetime.now(timezone.utc) + timedelta(days=tage)).date().isoformat()
    with Store(settings.db_path) as store:
        sid = repo.story_anlegen(store, typ="event", titel="Pongal-Fest in Hamm", ort="Hamm", status="fertig",
                                 schluessel=f"event:{tag}:hamm:fest-pongal")
        z = cluster.zuordnen(_ctx(settings, store, None), [meldung("Pongal-Fest in Hamm", "", "https://rn.example/9")])[0]
        assert z.story_id == (None if eigene else sid)


def test_gleiche_story_wartet_auf_budget_statt_die_dublette_durchzulassen(settings):
    from news_radar.agents import dubletten
    from news_radar.workflow.costs import BudgetErschoepft

    paar = [{"nr": 1, "neu": "a", "bestehend": "b"}]
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, FakeAnthropic())

        def leer(*a, **k):
            raise BudgetErschoepft("Tagesbudget")

        ctx.claude.call = leer
        assert dubletten.entscheiden(ctx, paar) == []  # Scan: weiter ohne
        with pytest.raises(BudgetErschoepft):
            dubletten.entscheiden(ctx, paar, warten=True)


@pytest.mark.parametrize("titel, tage, alter, gefragt", [
    ("Hindu-Tempel Hamm lädt zum Erntedank ein", 30, 40, True),  # Termin längst angelegt, ganz andere Überschrift
    ("Hindu-Tempel Hamm lädt zum Erntedank ein", -1, 5, False),  # schon vorbei: Bericht, kein Hinweis auf den Termin
    ("Tamilische Bäckerei eröffnet in Hamm", 30, 40, False),  # nur der Ort gleich: kein bezahlter Vergleich
    ("Tempel in Zürich lädt zum Erntedank ein", 30, 40, False),
])
def test_ankuendigung_in_der_zeitung_findet_den_termin(settings, titel, tage, alter, gefragt):
    """Der Kalender kennt das Fest schon; die Zeitung kündigt es Wochen später an. Das ist kein zweiter Beitrag."""
    tag = (datetime.now(timezone.utc) + timedelta(days=tage)).date().isoformat()
    client = FakeAnthropic({"cluster": alles_gleich})
    with Store(settings.db_path) as store:
        sid = repo.story_anlegen(store, typ="event", titel="Thai Pongal 2027 – Erntedank im Tempel", ort="Hamm",
                                 status="fertig", schluessel=f"event:{tag}:hamm:erntedank-pongal-tempel")
        repo.dokument_hinzufuegen(store, sid, url="https://verein.example/pongal", titel="Thai Pongal", text="Pongal")
        store._write("UPDATE stories SET erstellt = ? WHERE id = ?",
                     ((datetime.now(timezone.utc) - timedelta(days=alter)).isoformat(timespec="seconds"), sid))
        z = cluster.zuordnen(_ctx(settings, store, client), [meldung(titel, "", "https://wa.example/1")])[0]
    assert (client.rollen() == ["cluster"]) is gefragt and z.story_id == (sid if gefragt else None)
    if gefragt:
        assert f"Termin am {tag}" in client.requests[0]["user"]
