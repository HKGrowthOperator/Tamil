"""Ob ein Thema heikel ist, sagt auch die zweite KI: ohne ihr ausdrückliches „nein“ geht nichts von selbst online
(Probe vom 01.01.2027: 26 von 50 erfundenen heiklen Titeln gingen an der Wortliste vorbei)."""

import pytest

from news_radar import autopilot
from news_radar.agents import pruefer
from news_radar.store import Store
from news_radar.workflow import fake as fake_mod
from news_radar.workflow import orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic
from news_radar.workflow.models import EntwurfPruefung
from news_radar.workflow.providers import schema_fuer
from test_autopilot import entwurf, settings, store  # noqa: F401
from test_pruefung_befunde import HAMM, hamm, lauf


def a3(store, settings, did):
    d = store.get_draft(did)
    return autopilot._a3(store, settings, d, repo.story(store, d["story_id"]))


@pytest.mark.parametrize("heikel,ok", [("nein", True), ("ja", False), ("unklar", False), (None, False)])
def test_nur_ein_nein_der_zweiten_ki_gibt_frei(store, settings, heikel, ok):  # noqa: F811
    assert a3(store, settings, entwurf(store, heikel=heikel))["ok"] is ok


def test_nein_hebt_die_wortliste_nicht_auf(store, settings):  # noqa: F811
    did = entwurf(store, titel="Tamilin in Zürich erstochen", heikel="nein")
    assert "erstochen" in a3(store, settings, did)["grund"]


def test_feld_ist_pflicht_in_der_anfrage():
    assert {"heikel", "heikel_grund"} <= set(schema_fuer(EntwurfPruefung, "pruefer")["required"])
    assert EntwurfPruefung(saetze=[], gesamt="").heikel == "unklar"


def _antwort(heikel, grund):
    def antwort(user, system, req):
        out = fake_mod.pruefer(user, system, req)
        if fake_mod.block(user, "entwurf") is not None:
            out.update(heikel=heikel, heikel_grund=grund)
        return out
    return FakeAnthropic({"pruefer": antwort})


@pytest.mark.parametrize("heikel,anfang,sensibel", [("ja", "Sensibles Thema (Trauer um eine Lehrerin)", 1),
                                                    ("unklar", "Zweite KI ist nicht sicher", 0)])
def test_urteil_steht_am_entwurf_und_an_der_story(settings, heikel, anfang, sensibel):  # noqa: F811
    lauf(settings, [hamm()], client=_antwort(heikel, "Trauer um eine Lehrerin"), texte={hamm().url: HAMM})
    with Store(settings.db_path) as st:
        d = st.get_draft(1)
        story = repo.story(st, d["story_id"])
        assert story["sensibel"] == sensibel
        assert [h for h in d["hinweise"] if h.startswith(anfang)]
        assert len([h for h in d["hinweise"] if h.startswith("Sensibles Thema")]) == sensibel
        assert not autopilot._a3(st, settings, d, story)["ok"]


def test_nachfrage_zu_vergessenen_saetzen_behaelt_das_strengere_urteil(monkeypatch):
    antworten = iter([([], EntwurfPruefung(saetze=[], gesamt="", heikel="ja", heikel_grund="Unfall")),
                      ([], EntwurfPruefung(saetze=[], gesamt="", heikel="nein"))])
    monkeypatch.setattr(pruefer, "_entwurf_fragen", lambda *a: next(antworten))
    monkeypatch.setattr(pruefer, "saetze_des_entwurfs", lambda f: ["A.", "B.", "C."])
    monkeypatch.setattr(pruefer, "abdeckung", lambda f, u: (["A."], []))
    assert pruefer.entwurf_pruefen(None, {}, {}, [], []).heikel == "ja"


def test_hinweis_nur_bei_ja_oder_unklar():
    assert orchestrator.heikel_hinweis("nein", "egal") == []
    assert orchestrator.heikel_hinweis("ja", "")[0].startswith("Sensibles Thema (laut zweiter KI)")


@pytest.mark.parametrize("frueher", ["unklar", "ja"])
def test_strengste_antwort_aller_pruefrunden_gilt(store, settings, frueher):  # noqa: F811
    """Nach „unklar“ wurde der Text überarbeitet, die zweite Prüfung sagte „nein“: Das Thema ist dasselbe geblieben."""
    did = entwurf(store, heikel=frueher)
    sid = store.get_draft(did)["story_id"]
    repo.fassung_speichern(store, sid, "pruefung", {"heikel": "nein", "heikel_grund": ""}, von="test")
    assert not a3(store, settings, did)["ok"]
