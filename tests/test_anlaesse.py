"""Festlisten: je Anlass ein Entwurf aus veröffentlichten Terminen; er wächst mit und lässt Handarbeit stehen."""

from datetime import date, datetime

from news_radar import anlaesse, dienst, notify, render
from news_radar.wochenblick import TZ
from news_radar.workflow import orchestrator
from test_wochenblick import beitrag, env  # noqa: F401

TAG = datetime(2027, 1, 7, 8, 10, tzinfo=TZ)
PONGAL = anlaesse.ANLAESSE[0]


def feste(store):
    a = beitrag(store, "Pongal in Hamm", "2027-01-16T17:00", fakten={"event_preis": "frei"})
    store.update_draft(a, teaser="Der Kulturverein kocht ab 11 Uhr im Hof, danach tanzen Kinder aus St. Gallen. Mehr folgt.")
    beitrag(store, "Erntedank der Tamilschule", "2027-01-23", ort="Zürich")
    store.update_draft(a + 1, schlagworte=["Thai Pongal"])
    beitrag(store, "Konzert in Köln", "2027-01-16", ort="Köln")


def test_liste_ab_drei_festen_mit_freigabe(env):  # noqa: F811
    s, store = env
    ctx = orchestrator.kontext(s, store)
    feste(store)
    assert anlaesse.lauf(ctx, TAG) == {"Pongal": "erst 2 Termine", "Thaipusam": "erst 0 Termine"}
    beitrag(store, "Pongal Vizha Wien", "2027-01-17T15:00", ort="Wien")
    assert anlaesse.lauf(ctx, TAG)["Pongal"] == "angelegt"
    d = store.draft_by_uid("anlass:pongal-2027")
    assert d["status"] == "neu" and d["titel"] == "Pongal 2027: 3 Feiern in Deutschland, Österreich und der Schweiz"
    html = render.render_content(d)
    assert "Samstag, 16. Januar" in html and "Konzert" not in html and "15. Januar" in html
    assert "danach tanzen Kinder aus St. Gallen." in html and "Mehr folgt" not in html
    assert anlaesse.lauf(ctx, TAG)["Pongal"] == "unverändert"


def test_waechst_mit_und_laesst_handarbeit_stehen(env):  # noqa: F811
    s, store = env
    ctx = orchestrator.kontext(s, store)
    feste(store)
    beitrag(store, "Pongal Wien", "2027-01-17", ort="Wien")
    anlaesse.lauf(ctx, TAG)
    did = store.draft_by_uid("anlass:pongal-2027")["id"]
    beitrag(store, "Pongal Bern", "2027-01-24", ort="Bern")
    store._write("UPDATE drafts SET status = 'veroeffentlicht', wp_link = 'https://t.example/liste/' WHERE id = ?", (did,))
    assert anlaesse.lauf(ctx, TAG)["Pongal"] == "gewachsen"
    assert "4 Feiern" in store.get_draft(did)["titel"] and "Bern" in store.get_draft(did)["inhalt_html"]
    store.update_draft(did, titel="Pongal: hier wird gekocht")
    beitrag(store, "Pongal Graz", "2027-01-30", ort="Graz")
    assert anlaesse.lauf(ctx, TAG)["Pongal"] == "von Hand geändert"
    assert store.get_draft(did)["titel"] == "Pongal: hier wird gekocht"


def test_abbruch_vor_dem_merken_legt_keinen_zweiten_entwurf_an(env, monkeypatch):  # noqa: F811
    import pytest

    s, store = env
    ctx = orchestrator.kontext(s, store)
    feste(store)
    beitrag(store, "Pongal Wien", "2027-01-17", ort="Wien")
    with monkeypatch.context() as m:
        m.setattr(anlaesse, "_merken", lambda *a: (_ for _ in ()).throw(RuntimeError("Neustart")))
        with pytest.raises(RuntimeError):
            anlaesse.lauf(ctx, TAG)
    anlaesse.lauf(ctx, TAG)
    assert store.db.execute("SELECT COUNT(*) FROM drafts WHERE uid LIKE 'anlass:%'").fetchone()[0] == 1


def test_zusammenfassung_erinnert_an_fehlende_feste(env, monkeypatch):  # noqa: F811
    s, store = env
    zeile = anlaesse.hinweise(store, date(2027, 1, 7))[0]
    assert "Pongal ist am 15. Januar" in zeile and "keine Termine" in zeile
    assert anlaesse.hinweise(store, date(2027, 3, 1)) == []
    assert "abgelaufen" in anlaesse.hinweise(store, date(2028, 1, 1))[0]
    monkeypatch.setattr(anlaesse, "hinweise", lambda *_a: ["📅 Probe"])
    assert "📅 Probe" in notify.digest(s, store, {"RADAR_WOCHENBLICK": "an"})
    assert "📅" not in notify.digest(s, store, {})


def test_plan_und_muster(env):  # noqa: F811
    import re

    s, _ = env
    assert "anlaesse" in [e.name for e in dienst.plan(s, {"RADAR_WOCHENBLICK": "an"})]
    assert "anlaesse" not in [e.name for e in dienst.plan(s, {})]
    for wort, kuerzel in {"Diwali-Feier": "deepavali", "Deepavali": "deepavali", "Tamilisches Neujahr": "puthandu",
                          "Puthandu": "puthandu", "Thaipoosam": "thaipusam", "Thai Pongal": "pongal"}.items():
        treffer = [a.kuerzel for a in anlaesse.ANLAESSE if re.search(a.worte, wort, re.I)]
        assert treffer == [kuerzel]
