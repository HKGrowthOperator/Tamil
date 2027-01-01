"""Bildkette, Stufe „register“: Bild von der Seite des Tempels, Vereins oder Veranstalters, über den berichtet wird.
Dieselben Prüfungen wie der Weg „quelle“ der Agent-Sitzung (bildvorschlag), hier ohne Zutun im automatischen Lauf."""

import pytest
from test_bildvorschlag import DOK, OG, TEMPEL, fake, jpeg, seite, settings  # noqa: F401 – Fixture

from news_radar import bildvorschlag, lizenz, quellencheck, schalter
from news_radar.agents import Kontext, media
from news_radar.config import BILD_REIHENFOLGE
from news_radar.store import Store
from news_radar.workflow import costs, repo

FELDER = {"titel": "Thaipusam in Zürich", "kategorie": "community", "teaser": "Der Tempel lädt ein."}


@pytest.fixture
def ctx(settings, monkeypatch):  # noqa: F811
    monkeypatch.setattr(quellencheck, "robots_status", lambda url, **kw: "erlaubt")
    settings.fotos_veranstalter = True  # Schalter RADAR_FOTOS_VERANSTALTER, Standard aus
    store = Store(settings.db_path)
    yield Kontext(settings=settings, store=store, budget=costs.Budget(store, 5, 150))
    store.close()


def _story(ctx, url=DOK, titel="Thaipusam in Zürich") -> dict:
    sid = repo.story_anlegen(ctx.store, typ="news", titel=titel)
    repo.dokument_hinzufuegen(ctx.store, sid, url="https://zeitung.example/bericht", publisher="Zeitung", text="x")
    repo.dokument_hinzufuegen(ctx.store, sid, url=url, publisher="murugantemple.ch", text="Prozession")
    return repo.story(ctx.store, sid)


def _netz(monkeypatch, seiten, abrufe=None):
    monkeypatch.setattr(bildvorschlag, "standard_abruf", fake(seiten, abrufe))


def _besorgen(ctx, story, felder=FELDER, stem="s1"):
    return media.besorgen(ctx, story, felder, stem, kategorie_label="Community")


def test_stufe_steht_nach_archiv_und_vor_stock():
    r = BILD_REIHENFOLGE
    assert r.index("archiv") < r.index("register") < r.index("stock")


def test_ohne_schalter_kein_fremdes_foto(ctx, monkeypatch):
    """Ohne schriftliche Erlaubnis setzt nur ein Mensch das Foto; die Kette nimmt ein eigenes oder freies Bild."""
    abrufe = []
    ctx.settings.fotos_veranstalter = False
    _netz(monkeypatch, {DOK: seite(), OG: jpeg()}, abrufe)
    bild, versucht = _besorgen(ctx, _story(ctx))
    assert bild.image.origin == "karte" and "register" in versucht and not abrufe


def test_schalter_ist_von_haus_aus_aus(monkeypatch):
    from news_radar import config

    monkeypatch.delenv("RADAR_FOTOS_VERANSTALTER", raising=False)
    assert config.load_settings().fotos_veranstalter is False
    monkeypatch.setenv("RADAR_FOTOS_VERANSTALTER", "an")
    assert config.load_settings().fotos_veranstalter is True


def test_bild_vom_veranstalter_mit_lizenz_datensatz(ctx, monkeypatch):
    abrufe = []
    _netz(monkeypatch, {DOK: seite(), OG: jpeg()}, abrufe)
    story = _story(ctx)
    bild, versucht = _besorgen(ctx, story)
    assert bild.image.origin == "quelle" and bild.image.credit == TEMPEL.nachweis and "register" not in versucht
    assert abrufe == [DOK, OG]  # nur die Seite des Tempels, nie die Zeitung
    name, asset_id = media.speichern(ctx, bild, "s1-thaipusam", story["id"])
    a = repo.asset_fuer_datei(ctx.store, name)
    assert a["lizenz_kuerzel"] == "presse-redaktionell" and a["umfang"] == "website" and a["bild_url"] == OG
    assert a["quelle_url"] == DOK and a["geprueft_von"] == "dienst" and a["alt"].startswith("Pressebild zum Thema")
    assert (a["original_breite"], a["original_hoehe"]) == (1600, 1000) and a["rechteinhaber"] == TEMPEL.betreiber
    did = ctx.store.insert_draft({"uid": "u1", "titel": FELDER["titel"], "story_id": story["id"], "bild_datei": name,
                                  "bild_credit": bild.image.credit, "bild_origin": "quelle", "bild_alt": a["alt"]})
    assert lizenz.sperre(ctx.store, ctx.store.get_draft(did), ctx.settings) == ""  # reicht für die Freigabe


@pytest.mark.parametrize("seiten", [
    {},  # Seite weg
    {DOK: seite(og=""), },  # kein Teilbild
    {DOK: seite(body="<p class='credit'>Foto: Keystone</p>"), OG: jpeg()},  # Agentur
    {DOK: seite(), OG: jpeg(w=300, h=200)},  # zu klein
    {DOK: seite(), OG: b"kein Bild"},
])
def test_ohne_brauchbares_bild_weiter_zur_naechsten_stufe(ctx, monkeypatch, seiten):
    _netz(monkeypatch, seiten)
    bild, versucht = _besorgen(ctx, _story(ctx))
    assert bild.image.origin == "karte" and "register" in versucht


def test_dasselbe_bild_nie_fuer_zwei_beitraege(ctx, monkeypatch):
    """Viele Vereinsseiten haben ein festes Teilbild für alle Seiten: es trüge sonst jeder Beitrag."""
    _netz(monkeypatch, {DOK: seite(), DOK + "-zwei": seite(), OG: jpeg()})
    erste = _story(ctx)
    bild, _ = _besorgen(ctx, erste)
    media.speichern(ctx, bild, "s1-a", erste["id"])
    wieder, _ = _besorgen(ctx, erste)
    assert wieder.image.origin == "quelle"  # derselbe Beitrag, neu geschrieben
    zweite, _ = _besorgen(ctx, _story(ctx, DOK + "-zwei", "Neujahr in Zürich"), stem="s2")
    assert zweite.image.origin == "karte"


@pytest.mark.parametrize("art", ["kino", "festival"])
def test_plakate_nie_automatisch(ctx, monkeypatch, art):
    """Plakate gehören dem Verleih und dürfen nur zu genau diesem Film stehen: das prüft ein Mensch."""
    from dataclasses import replace

    abrufe = []
    ctx.settings.bildquellen = [replace(TEMPEL, art=art)]
    _netz(monkeypatch, {DOK: seite(), OG: jpeg()}, abrufe)
    bild, _ = _besorgen(ctx, _story(ctx))
    assert bild.image.origin == "karte" and not abrufe


def test_heikles_thema_robots_und_stopp(ctx, monkeypatch):
    abrufe = []
    _netz(monkeypatch, {DOK: seite(), OG: jpeg()}, abrufe)
    bild, _ = _besorgen(ctx, _story(ctx, titel="Messerangriff am Tempel"), {**FELDER, "titel": "Messerangriff am Tempel"})
    assert bild.image.origin == "karte" and not abrufe
    monkeypatch.setattr(quellencheck, "robots_status", lambda url, **kw: "verboten")
    bild, _ = _besorgen(ctx, _story(ctx))
    assert bild.image.origin == "karte" and not abrufe
    monkeypatch.setattr(quellencheck, "robots_status", lambda url, **kw: "erlaubt")
    schalter.setzen(ctx.store, "redaktion", True, wer="test", grund="Probe")
    with pytest.raises(schalter.Gestoppt):
        _besorgen(ctx, _story(ctx))
    assert not abrufe
