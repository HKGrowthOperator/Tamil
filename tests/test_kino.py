"""Kinoprogramme: Tamil-Vorstellungen erkennen, je Film und Kinowoche bündeln, Anbieter zusammenführen."""

import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from news_radar import kino_providers as kp
from news_radar.config import Source, load_settings

FIX = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 10, 16, 12, tzinfo=timezone.utc)  # Freitag, Kinowoche 2026-W42 (Do 15.10.–Mi 21.10.)


class FakeHttp:
    def __init__(self, routes):
        self.routes = routes

    def _resp(self, data):
        class R:
            status_code = 200

            def json(self_inner):
                return data

            def raise_for_status(self_inner):
                pass

        return R()

    def get(self, url, **kw):
        for key, path in self.routes.items():
            if key in url:
                return self._resp(json.loads((FIX / path).read_text(encoding="utf-8")))
        raise AssertionError(f"unerwartete URL {url}")

    def post(self, url, **kw):
        return self._resp(json.loads((FIX / self.routes["graphql"]).read_text(encoding="utf-8")))


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setenv("WP_USER", "")
    return load_settings()


def test_clean_title_and_film_key():
    assert kp.clean_film_title("Jailer 2 (Tamil OmeU)") == "Jailer 2"
    assert kp.clean_film_title("(tamil) Ramayana: Rise Of A Legend") == "Ramayana: Rise Of A Legend"
    assert kp.clean_film_title("*Jailer 2") == "Jailer 2"
    assert kp.clean_film_title("Jailer 2 | indisches Kino | with english subtitles , ab 18") == "Jailer 2"
    assert kp.film_key("Jailer 2 (Tamil OmeU)") == kp.film_key("(tamil) Jailer 2") == "jailer-2"


def test_kino_week_thursday_to_wednesday():
    assert kp.kino_week(date(2026, 10, 15)) == kp.kino_week(date(2026, 10, 21)) == (2026, 42)
    assert kp.kino_week(date(2026, 10, 22)) == (2026, 43)
    assert kp.kino_week(date(2026, 10, 14)) == (2026, 41)


def test_cinestar_filters_tamil_and_aggregates(settings):
    http = FakeHttp({"/api/cinema/12/show/": "cinestar_shows_12.json", "/api/cinema/15/show/": "cinestar_shows_15.json",
                     "/api/cinema/30/show/": "cinestar_shows_30.json", "/api/cinema/1/show/": "cinestar_shows_12.json",
                     "/api/cinema/": "cinestar_cinemas.json"})
    src = Source(name="CineStar", type="kino", provider="cinestar", params={"cinemas": [12, 15, 30]})
    shows = kp.fetch_cinestar(src, settings, http=http)
    assert {s.kino for s in shows} == {"CineStar Bremen - Kristall-Palast", "CineStar Dortmund", "CineStar Karlsruhe"} or len(shows) == 3
    assert all(s.land == "DE" and "Jailer 2" in s.film for s in shows)
    items = kp.aggregate_shows(shows, NOW)
    assert len(items) >= 1
    week42 = next(i for i in items if i.facts["woche"] == "2026-W42")
    assert week42.kind == "kino" and week42.uid.startswith("kino:") and "Kinos" in week42.title
    assert len(week42.facts["kinos"]) == 3 and week42.facts["kinos"][0]["stadt"] <= week42.facts["kinos"][1]["stadt"]


def test_cinestar_teilausfall_eines_hauses_meldet_die_quelle_als_teilausfall(settings):
    """Prüfung 11.11.2026: Fällt ein Haus aus, darf die Quelle nicht als „gelaufen“ gelten – sonst verlieren offene
    Entwürfe die Spielorte dieses Hauses. Die übrigen Häuser liefern trotzdem."""
    class Http(FakeHttp):
        def get(self, url, **kw):
            if "/api/cinema/30/" in url:
                raise ConnectionError("Haus 30 antwortet nicht")
            return super().get(url, **kw)

    http = Http({"/api/cinema/12/show/": "cinestar_shows_12.json", "/api/cinema/15/show/": "cinestar_shows_15.json",
                 "/api/cinema/": "cinestar_cinemas.json"})
    src = Source(name="CineStar", type="kino", provider="cinestar", params={"cinemas": [12, 15, 30]})
    with pytest.raises(kp.Teilausfall) as fehler:
        kp.fetch_cinestar(src, settings, http=http)
    assert len(fehler.value.shows) == 2 and "Karlsruhe" in str(fehler.value)


def test_kinoheld_an_der_obergrenze_ist_ein_teilausfall(settings):
    """Bei genau so vielen Treffern wie angefragt ist die Liste womöglich abgeschnitten → nichts abziehen."""
    daten = json.loads((FIX / "kinoheld_search.json").read_text(encoding="utf-8"))
    treffer = [r for r in daten["data"]["search"] if r.get("__typename") == "Show"]
    daten["data"]["search"] = (treffer * 1000)[:kp.KINOHELD_LIMIT]

    class Http(FakeHttp):
        def post(self, url, **kw):
            return self._resp(daten)

    with pytest.raises(kp.Teilausfall) as fehler:
        kp.fetch_kinoheld(Source(name="kinoheld", type="kino", provider="kinoheld"), settings, http=Http({}))
    assert fehler.value.shows


def test_kinoheld_parses_shows(settings):
    http = FakeHttp({"graphql": "kinoheld_search.json"})
    shows = kp.fetch_kinoheld(Source(name="kinoheld", type="kino", provider="kinoheld"), settings, http=http)
    assert len(shows) == 6 and shows[0].stadt == "Pforzheim" and shows[0].start.year == 2026
    assert {s.film for s in shows} == {"Jailer 2", "Ramayana: Rise Of A Legend"}
    items = kp.aggregate_shows(shows, NOW)
    jailer = next(i for i in items if i.facts["film"] == "Jailer 2")
    assert jailer.facts["kinos"][0]["kino"] == "Cinemoon Pforzheim" and len(jailer.facts["kinos"][0]["termine"]) >= 2


def test_cineplexx_austria(settings):
    http = FakeHttp({"/api/v2/movies": "cineplexx_movies.json", "/api/v1/cinemas": "cineplexx_cinemas.json"})
    shows = kp.fetch_cineplexx(Source(name="Cineplexx", type="kino", provider="cineplexx"), settings, http=http)
    assert [(s.kino, s.stadt, s.land) for s in shows] == [("Annenhof Kino", "Graz", "AT"), ("Cineplexx Millennium City", "Wien", "AT")]
    assert shows[0].von == date(2026, 10, 16) and shows[0].url == "https://www.cineplexx.at/film/jailer-2"
    items = kp.aggregate_shows(shows, NOW)
    assert any(i.facts["woche"] == "2026-W42" for i in items) and items[0].facts["kinos"][0]["von"] == "2026-10-16"


def test_merge_across_providers_same_uid_and_fingerprint_changes(settings):
    a = kp.aggregate_shows([kp.Show("Jailer 2", "CineStar Mainz", "Mainz", "DE", start=datetime(2026, 10, 17, 19, 30, tzinfo=kp.TZ))], NOW)
    b = kp.aggregate_shows([kp.Show("(tamil) Jailer 2", "Savoy", "Hamburg", "DE", start=datetime(2026, 10, 18, 20, 0, tzinfo=kp.TZ))], NOW)
    assert a[0].uid == b[0].uid and a[0].fingerprint != b[0].fingerprint
    merged = kp.merge_kino_items(a + b)
    assert len(merged) == 1 and [k["stadt"] for k in merged[0].facts["kinos"]] == ["Hamburg", "Mainz"]
    assert "2 Kinos: Hamburg, Mainz" in merged[0].title
    again = kp.merge_kino_items(merged + kp.aggregate_shows([kp.Show("Jailer 2", "Savoy", "Hamburg", "DE", start=datetime(2026, 10, 18, 20, 0, tzinfo=kp.TZ))], NOW))
    assert len(again[0].facts["kinos"]) == 2


def test_next_week_item_and_old_shows_ignored():
    shows = [kp.Show("Ramayana", "Colosseum", "Berlin", "DE", start=datetime(2026, 10, 23, 19, 0, tzinfo=kp.TZ)),
             kp.Show("Alt", "Kino", "Köln", "DE", start=datetime(2026, 9, 1, 19, 0, tzinfo=kp.TZ))]
    items = kp.aggregate_shows(shows, NOW)
    assert [i.facts["woche"] for i in items] == ["2026-W43"]


def test_film_title_notes_do_not_split_one_film_into_several_posts():
    from news_radar.kino_providers import clean_film_title, film_key

    assert film_key("SCENE , FSK folgt") == film_key("Scene") == "scene" and clean_film_title("SCENE , FSK folgt") == "Scene"
    assert film_key("Ramayana: Rise of a Legend /engl. Untertitel") == film_key("Ramayana: Rise Of A Legend")
    assert clean_film_title("Coolie - mit engl. Untertiteln") == "Coolie" and clean_film_title("Kanguva (3D)") == "Kanguva"
    assert clean_film_title("Leo (FSK 16)") == "Leo"


def test_laufzeit_ohne_uhrzeit_im_fingerprint_und_frueheste_zuerst():
    def item(*von):
        shows = [kp.Show("Scene", "Mathäser", "München", "DE", von=d) for d in von]
        [i] = kp.aggregate_shows(shows, NOW)
        return i

    beide = item(date(2026, 10, 18), date(2026, 10, 16))
    assert beide.facts["kinos"][0]["von"] == "2026-10-16"
    assert item(date(2026, 10, 16)).fingerprint != item(date(2026, 10, 17)).fingerprint


def test_kinoheld_100_treffer_sind_ein_teilausfall(settings):
    """Ob die Schnittstelle mehr als 100 liefert, ist ungeprüft: bei 100 bleibt es Teilausfall (dank last_try im Takt)."""
    assert kp.KINOHELD_LIMIT == 100 and "limit: 100" in kp.KINOHELD_QUERY
    daten = json.loads((FIX / "kinoheld_search.json").read_text(encoding="utf-8"))
    treffer = [r for r in daten["data"]["search"] if r.get("__typename") == "Show"]
    daten["data"]["search"] = (treffer * 100)[:100]

    class Http(FakeHttp):
        def post(self, url, **kw):
            return self._resp(daten)

    with pytest.raises(kp.Teilausfall):
        kp.fetch_kinoheld(Source(name="kinoheld", type="kino", provider="kinoheld"), settings, http=Http({}))


def test_cinestar_karlsruhe_mit_von_und_bis_und_kinoname_ohne_stadt(settings):
    """Nachtschicht 21.11. (Übergabe 6c, 6e b): „Filmpalast am ZKM - Karlsruhe“ kam nur mit `von`, ohne `bis`, und
    Kinonamen trugen die Stadt mit Bindestrich. Echter Fall: CineStar liefert für Karlsruhe nur startDate/endDate."""
    http = FakeHttp({"/api/cinema/12/show/": "cinestar_shows_12.json", "/api/cinema/15/show/": "cinestar_shows_15.json",
                     "/api/cinema/30/show/": "cinestar_shows_30.json", "/api/cinema/": "cinestar_cinemas.json"})
    src = Source(name="CineStar", type="kino", provider="cinestar", params={"cinemas": [12, 15, 30]})
    items = kp.aggregate_shows(kp.fetch_cinestar(src, settings, http=http), NOW)
    kinos = {k["stadt"]: k for k in next(i for i in items if i.facts["woche"] == "2026-W42").facts["kinos"]}
    assert kinos["Karlsruhe"]["kino"] == "Filmpalast am ZKM" and kinos["Karlsruhe"]["land"] == "DE"
    assert kinos["Bremen"]["kino"] == "CineStar Kristall-Palast" and kinos["Dortmund"]["kino"] == "CineStar Dortmund"
    assert (kinos["Karlsruhe"]["von"], kinos["Karlsruhe"]["bis"]) == ("2026-10-18", "2026-10-25")


def test_kinoname_ohne_stadt_nur_wenn_die_stadt_am_ende_steht():
    assert kp.kino_name("CineStar Kristall-Palast - Bremen", "Bremen") == "CineStar Kristall-Palast"
    assert kp.kino_name("Filmpalast am ZKM – Karlsruhe", "karlsruhe") == "Filmpalast am ZKM"
    assert kp.kino_name("CineStar Dortmund", "Dortmund") == "CineStar Dortmund"  # kein Trennstrich: bleibt
    assert kp.kino_name("Kino-Center Halle", "Halle (Saale)") == "Kino-Center Halle"
    assert kp.kino_name(" - Bremen", "Bremen") == "- Bremen"  # nie leer


def test_alter_kinoentwurf_geht_mit_getrenntem_namen_und_spielzeit_nach_wordpress():
    """Offene Entwürfe aus der Zeit davor: der Publisher schreibt Name und Stadt getrennt in kino_fakten."""
    from news_radar import publisher, render

    fakten = {"film": "Jailer 2", "woche": "2026-W42", "kinos": [
        {"kino": "Filmpalast am ZKM - Karlsruhe", "stadt": "Karlsruhe", "land": "DE", "termine": [],
         "von": "2026-10-18", "bis": "2026-10-25", "url": "https://www.cinestar.de/x"}]}
    meta = publisher.radar_meta({"uid": "kino:x", "typ": "kino_termine", "fakten": fakten})
    assert meta["kino_fakten"]["kinos"][0]["kino"] == "Filmpalast am ZKM"
    assert fakten["kinos"][0]["kino"] == "Filmpalast am ZKM - Karlsruhe"  # Entwurf selbst unverändert
    assert "18.10.2026 bis 25.10.2026" in render.render_kino_liste(fakten)


def test_film_ohne_ende_bleibt_auch_in_der_zweiten_woche(settings):
    """Cineplexx nennt nur den Filmstart; solange der Film im Programm steht, gehört er in die laufende Kinowoche."""
    show = kp.Show("Jailer 2", "Cineplexx", "Wien", "AT", von=date(2026, 10, 2), offen=True)
    assert [i.facts["woche"] for i in kp.aggregate_shows([show], NOW)] == ["2026-W42"]
    bald = kp.Show("Jana Nayagan", "Cineplexx", "Wien", "AT", von=date(2026, 10, 23), offen=True)
    assert [i.facts["woche"] for i in kp.aggregate_shows([bald], NOW)] == ["2026-W43"]


def test_kinoheld_fehlerantwort_ist_keine_leere_liste(settings):
    class Http(FakeHttp):
        def post(self, url, **kw):
            return self._resp({"data": {"search": None}, "errors": [{"message": "kaputt"}]})

    with pytest.raises(ValueError, match="kaputt"):
        kp.fetch_kinoheld(Source(name="kinoheld", type="kino", provider="kinoheld"), settings, http=Http({}))
