"""Kinotexte nennen die richtige Woche, und zwei Wochen desselben Films erscheinen nicht am selben Tag."""
from datetime import date, datetime

from news_radar import kino_providers as kp
from news_radar.workflow.orchestrator import kino_text

FREITAG = datetime(2027, 1, 1, 12, tzinfo=kp.TZ)


def _items(*tage, film="Irandu Vaanam"):
    return kp.aggregate_shows([kp.Show(film, "Kino", "Mainz", "DE", start=datetime(2027, 1, t, 20, tzinfo=kp.TZ)) for t in tage], FREITAG)


def test_kinowoche_mit_datum():
    assert kp.kinowoche_text("2026-W53") == "31. Dezember bis 6. Januar"
    assert kp.kinowoche_text("2027-W01") == "7. bis 13. Januar" and kp.kinowoche_text("") == ""


def test_text_nennt_die_woche_statt_diese_woche():
    k = lambda s, l: {"kino": "Kino", "stadt": s, "land": l}  # noqa: E731,E741
    t = kino_text({"film": "Jailer 2", "woche": "2027-W01", "kinos": [k("Mainz", "DE"), k("Wien", "AT"), k("Bern", "CH")]})
    assert t["titel"].startswith("„Jailer 2“ im Kino: 3 Spielorte in Österreich, der Schweiz und Deutschland") and len(t["titel"]) <= 90
    assert "läuft vom 7. bis 13. Januar in Bern, Mainz und Wien." in t["teaser"]
    assert "in der Kinowoche vom 7. bis 13. Januar in 3 Kinos" in t["inhalt_html"]
    eins = kino_text({"film": "Jailer 2", "kinos": [k("Mainz", "DE")]})
    assert eins["titel"] == "„Jailer 2“ im Kino: 1 Spielort in Deutschland" and "läuft in einem Kino in Deutschland" in eins["meta_beschreibung"]
    for text in (t, eins):
        assert not any(w in "|".join(map(str, text.values())) for w in ("diese Woche", "dieser Kinowoche", "ausverkauft", "  "))


def test_liste_nennt_die_woche_lesbar():
    from news_radar.render import render_kino_liste

    assert "Stand: Kinowoche 7. bis 13. Januar. " in render_kino_liste({"woche": "2027-W01", "kinos": [{"kino": "Kino", "stadt": "Mainz"}]})


def test_naechste_woche_erst_kurz_vorher():
    beide = _items(2, 9)
    assert len(beide) == 2
    wochen = lambda items, heute, bekannt=frozenset(): [i.facts["woche"] for i in kp.folgewoche_zurueckhalten(items, set(bekannt), heute)]  # noqa: E731
    assert wochen(beide, date(2027, 1, 1)) == ["2026-W53"]
    assert wochen(beide, date(2027, 1, 5)) == ["2026-W53", "2027-W01"]  # Dienstag vor dem Start
    spaeter = [i for i in beide if i.facts["woche"] == "2027-W01"]
    diese = [i for i in beide if i not in spaeter]
    assert wochen(spaeter, date(2027, 1, 1)) == ["2027-W01"]  # startet erst nächste Woche: sofort
    assert wochen(spaeter, date(2027, 1, 1), {diese[0].uid}) == []  # diese Woche schon erschienen
    assert wochen(beide, date(2027, 1, 1), {spaeter[0].uid}) == ["2026-W53", "2027-W01"]  # schon da: weiter aktuell halten
