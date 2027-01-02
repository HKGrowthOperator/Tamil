"""Suche nach der zweiten Quelle (Probe an echten Schlagzeilen, Nacht zum 02.01.2027).

Gesucht wurde mit bis zu sechs Wörtern der eigenen Überschrift: Google verlangt sie alle und findet fast nur den Artikel,
den man schon hat. Und der Ortsname zählte beim Abgleich doppelt: „Krefeld: Neuer Supermarkt“ passte zu jeder Story aus Krefeld.
"""

import pytest

from news_radar.agents import nachrecherche as n
from news_radar.agents import research

KREFELD = {"titel": "Krefelder Tamilen sind auf der Suche nach einem neuen Tempel", "ort": "Krefeld", "typ": "news"}
AARE = {"titel": "Bern erteilt Erlaubnis für tamilische Wasserbestattungen an der Aare", "ort": "Bern", "typ": "news"}


@pytest.mark.parametrize("story,text,erwartet", [
    (KREFELD, "Hindu-Gemeinde in Krefeld muss ihren Tempel verlassen", True),
    (KREFELD, "Tamilische Gemeinde in Krefeld: Suche nach Räumen", True),
    (KREFELD, "Krefeld: Neuer Supermarkt eröffnet im Süden", False),
    (KREFELD, "Krefeld sucht neuen Trainer, die Suche dauert an", False),  # nichts Tamilisches im ganzen Artikel
    (AARE, "Hochwasser in Bern: Die Aare steigt", False),
    (AARE, "In Bern dürfen Tamilen die Asche der Toten jetzt in die Aare streuen", True),
])
def test_passt_ein_artikel_zur_story(story, text, erwartet):
    assert n.passt_zur_story(story, [])(text) is erwartet


def test_breite_anfrage_sucht_nach_tamilen_am_ort():
    a = n.breite_anfrage(KREFELD)
    assert "Krefeld" in a and "Tamilen OR" in a and "Suche" not in a
    assert a in n.suchanfragen(KREFELD, [], [])[:2]  # gleich nach der genauen
    ohne = n.breite_anfrage({"titel": "Tamilische Ärztin erhält Bundesverdienstkreuz", "ort": "", "typ": "news"})
    assert "Bundesverdienstkreuz" in ohne and "Tamilen OR" in ohne
    assert n.breite_anfrage({"titel": "Kurz notiert", "ort": "", "typ": "news"}) == ""


def test_passende_treffer_zuerst():
    treffer = [{"titel": "Tamilisches Konzert in Krefeld"}, {"titel": "Hindus in Krefeld verlieren ihren Tempel"}]
    assert n.rangfolge(KREFELD, treffer)[0]["titel"].startswith("Hindus")


def test_recherche_sucht_auch_breit(tmp_path):
    from types import SimpleNamespace

    from news_radar.store import Store
    from news_radar.workflow import repo

    gefragt = []

    def suche(q):
        gefragt.append(q)
        if "Tamilen OR" not in q:
            return []
        return [{"titel": "Hindus in Krefeld verlieren ihren Tempel", "url": "https://news.google.com/rss/articles/abc", "publisher": "Rheinische Post"}]

    with Store(tmp_path / "r.sqlite") as store:
        sid = repo.story_anlegen(store, typ="news", titel=KREFELD["titel"], ort="Krefeld")
        repo.dokument_hinzufuegen(store, sid, url="https://www.wz.de/x", publisher="WZ", art="volltext", titel=KREFELD["titel"], text="x" * 900)
        ctx = SimpleNamespace(store=store, suche=suche, text_von=lambda u: "", settings=SimpleNamespace(
            recherche_google_news=True, bildquellen=[], alle_quellen=[], verlage_allein=(), data_dir=tmp_path))
        docs = research.belege_sammeln(ctx, {**KREFELD, "id": sid})
    assert len(gefragt) == 2 and any(d.publisher == "Rheinische Post" for d in docs)


@pytest.mark.parametrize("ort,gl", [("Thun", "CH"), ("Wien", "AT"), ("Krefeld", "DE"), ("", "DE")])
def test_suche_in_der_ausgabe_des_landes(monkeypatch, ort, gl):
    from types import SimpleNamespace

    from news_radar import sources

    adressen = []
    monkeypatch.setattr(sources, "_get", lambda url, **kw: adressen.append(url) or SimpleNamespace(content=b"<rss><channel></channel></rss>"))
    research.suche_fuer(SimpleNamespace(suche=None), {"ort": ort})("Tempel")
    assert f"gl={gl}" in adressen[0]
