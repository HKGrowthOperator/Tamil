"""Fast gleiche Titel, verschiedene Dinge: Feste in zwei Städten dürfen nie eine Story werden (Fund vor Pongal 2027)."""
from datetime import datetime, timedelta, timezone

import pytest

from news_radar import filtering, sources
from news_radar.agents import cluster
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo

NOW = datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)


def _item(titel, n=0, kind="news", ort="", datum="", quelle="Google News DACH"):
    return sources.NewsItem(title=titel, url=f"https://beispiel-{n}.de/a", summary="", source=quelle, kind=kind, ort=ort,
                            published=NOW - timedelta(hours=1), facts={"event_datum": datum} if datum else {})


@pytest.mark.parametrize("a,b,anders", [
    ("Pongal-Fest in Köln", "Pongal-Fest in Bonn", True),
    ("Tamilische Schule Zürich feiert Jubiläum", "Tamilische Schule Basel feiert Jubiläum", True),
    ("Tempelfest am 3. August", "Tempelfest am 5. Juli", True),
    ("Tempelfest am 3.8.", "Tempelfest am 3. August", False),
    ("Pongal 2026 im Bürgerhaus", "Pongal 2027 im Bürgerhaus", True),
    ("Familie aus Hamm abgeschoben", "Familie aus Hamm nicht abgeschoben", True),
    ("Pongal-Fest in Köln", "Pongal-Fest am Rhein", False),
    ("Tamil festival in Cologne", "Tamil festival in Köln", False),
    ("Familie aus Hamm in Köln vor Gericht", "Familie aus Hamm vor Gericht", False)])
def test_widerspruch(a, b, anders):
    assert filtering.titel_widerspruch(a, b, load_settings().regions) is anders


def test_vorfilter_legt_feste_zweier_staedte_nicht_zusammen():
    s = load_settings()
    a, b, c = (_item(t, n) for n, t in enumerate(["Tamilisches Pongal-Fest in Köln", "Tamilisches Pongal-Fest in Bonn",
                                                   "Tamilisches Pongal-Fest in Köln!"]))
    picked = filtering.select([a, b, c], s, set(), [], now=NOW)
    assert sorted(i.ort for i in picked) == ["Bonn", "Köln"]
    assert [len(i.related) for i in sorted(picked, key=lambda i: i.ort)] == [0, 1]


@pytest.mark.parametrize("kind", ["news", "event"])
def test_bestehende_story_aus_anderer_stadt_nimmt_nichts_auf(tmp_path, kind):
    s = load_settings()
    s.data_dir = tmp_path
    with Store(s.db_path) as store:
        sid = repo.story_anlegen(store, typ=kind, titel="Tamilisches Pongal-Fest in Köln", ort="Köln")
        ctx = orchestrator.kontext(s, store, client=None, fetch_text=lambda u: "", suche=lambda q: [])
        ctx.claude = None
        z = cluster.zuordnen(ctx, [_item("Tamilisches Pongal-Fest in Bonn", 1, kind, "Bonn", "2027-01-16"),
                                   _item("Tamilisches Pongal-Fest in Köln (Programm)", 2, kind, "Köln")])
    assert z[0].story_id is None and z[0].bezug is None
    assert z[1].story_id == sid


def test_gleicher_titel_ohne_ort_im_titel_aber_andere_stadt(tmp_path):
    s = load_settings()
    s.data_dir = tmp_path
    with Store(s.db_path) as store:
        repo.story_anlegen(store, typ="event", titel="Tamil Pongal Vizha", ort="Zürich")
        ctx = orchestrator.kontext(s, store, client=None, fetch_text=lambda u: "", suche=lambda q: [])
        ctx.claude = None
        z = cluster.zuordnen(ctx, [_item("Tamil Pongal Vizha", 1, "event", "Bern", "2027-01-17")])
    assert z[0].story_id is None


@pytest.mark.parametrize("titel,kind,bleibt", [
    ("Tamilisches Konzert im Theater Casino", "event", True),
    ("Tamilische Gemeinde feiert Pongal im Casino Bern", "news", True),
    ("Tamilische Filmstars werben für Online-Casino", "news", False)])
def test_casino_als_saal_ist_kein_gluecksspiel(titel, kind, bleibt):
    s = load_settings()
    assert bool(filtering.select([_item(titel, 1, kind, datum="2027-01-16")], s, set(), [], now=NOW)) is bleibt
