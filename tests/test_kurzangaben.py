"""Beginn, Ort und Eintritt stehen auf Vereinsseiten selten in langen Absätzen – der Radar muss sie trotzdem lesen."""

from news_radar import net, sources

ABSATZ = "<p>Der tamilische Kulturverein lädt zum Pongal-Fest mit Tanz, Musik und gemeinsamem Kochen in die Festhalle ein.</p>"
ECK = ("<ul><li>Samstag, 16. Januar 2027</li><li>Beginn: 18:30 Uhr</li><li>Ort: Bürgerhaus Hamm</li>"
       "<li>Eintritt 15 € / 8 €</li><li>Kontakt: Kumar 0176 12345678</li><li>02.01.2027</li></ul>")


def _seite(monkeypatch, body: str, kopf: str = "") -> str:
    html = f"<html><head><title>Pongal in Hamm</title>{kopf}</head><body><nav><li>Öffnung: 9:00 Uhr</li></nav>{body}</body></html>"
    monkeypatch.setattr(net, "safe_get_text", lambda url, **kw: html)
    return sources.fetch_article_text("https://verein.example/pongal")


def test_kurzangaben_stehen_hinter_den_absaetzen(monkeypatch):
    text = _seite(monkeypatch, ABSATZ * 4 + ECK)
    assert text.startswith("Der tamilische Kulturverein")
    for zeile in ("Samstag, 16. Januar 2027", "Beginn: 18:30 Uhr", "Ort: Bürgerhaus Hamm", "Eintritt 15 € / 8 €"):
        assert zeile in text
    assert "0176" not in text and "Öffnung" not in text and "02.01.2027" not in text


def test_langer_artikel_verdraengt_die_kurzangaben_nicht(monkeypatch):
    text = _seite(monkeypatch, ABSATZ * 200 + ECK)
    assert len(text) <= 6000 and "Beginn: 18:30 Uhr" in text


def test_seite_ohne_absaetze_liefert_eckdaten_und_bleibt_knapp(monkeypatch, tmp_path):
    from news_radar.agents import Kontext, research
    from news_radar.config import load_settings
    from news_radar.store import Store
    from news_radar.workflow import repo

    _seite(monkeypatch, f"<div>{ECK}</div>{ABSATZ}")
    s = load_settings()
    s.data_dir = tmp_path
    s.recherche_google_news = False
    store = Store(s.db_path)
    sid = repo.story_anlegen(store, typ="event", titel="Pongal in Hamm")
    repo.dokument_hinzufuegen(store, sid, url="https://verein.example/pongal", publisher="Verein", quelle="Verein",
                              art="zusammenfassung", titel="Pongal", text="Pongal-Fest in Hamm")
    doc = research.belege_sammeln(Kontext(settings=s, store=store), repo.story(store, sid))[0]
    store.close()
    assert doc.art == "zusammenfassung" and doc.primaer
    assert all(t in doc.text for t in ("Pongal-Fest in Hamm", "Beginn: 18:30 Uhr", "gemeinsamem Kochen"))


def test_kaputte_seite_bleibt_leer(monkeypatch):
    def kaputt(url, **kw):
        raise ValueError("zu groß")

    monkeypatch.setattr(net, "safe_get_text", kaputt)
    assert sources.fetch_article_text("https://x.example") == ""


def test_weltzeit_wird_ortszeit_und_kontakte_fehlen(monkeypatch):
    ld = ('<script type="application/ld+json">{"@type":"Event","name":"Pongal in Hamm","startDate":'
          '"2027-01-16T17:30:00.000Z","description":"Tickets bei Kumar: 0176-34567890"}</script>')
    text = _seite(monkeypatch, "<div>x</div>", ld)
    assert "startDate: 2027-01-16T18:30 (Ortszeit)" in text and "0176" not in text and "17:30" not in text


def test_uhrzeit_wird_nicht_als_label_gelesen(monkeypatch):
    text = _seite(monkeypatch, "<li>Sa 16.1. 18:30 Uhr</li><li>23:15 Uhr</li><li>January 16, 2027 6:00 p.m.</li>")
    assert "18:30 Uhr" in text and "23:15 Uhr" in text and "6:00 p.m." in text


def test_endlos_verschachtelte_seite_haelt_den_worker_nicht_auf(monkeypatch):
    import time

    beginn = time.monotonic()
    _seite(monkeypatch, "<div>" * 100_000)
    assert time.monotonic() - beginn < 5
