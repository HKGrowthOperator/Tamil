"""Tamilische Filme in der Schweiz stehen nur im Ticketportal Eventfrog: sie kommen in die Kinoliste statt als einzelne
Termine (Befund 01.01.2027: „IRANDU VAANAM Tamil/e“, sieben Vorstellungen in Kloten)."""
from datetime import datetime

import pytest

from news_radar import kino_providers as kp
from news_radar import sources
from news_radar.config import load_settings


class _Seite:
    def __init__(self, text):
        self.text = text


def _quelle(name):
    return next(q for q in load_settings().sources if q.name == name)


def _kachel(n, titel, zeit, ort="Kino Claudia, Kloten (CH)", pfad="kino/kino", monat="Jan", tag="1"):
    i = "event-list__events__tile__content__infos"
    d = "event-list__events__tile__content__date"
    return (f'<a href="/de/p/{pfad}/x-{n}.html" class="event-list__events__tile"><span class="{d}__month">{monat}</span>'
            f'<span class="{d}__day">{tag}</span><span class="{i}__title">{titel}</span><span class="{i}__time">{zeit}</span>'
            f'<span class="{i}__location">{ort}</span></a>')


@pytest.mark.parametrize("titel, film", [
    ("IRANDU VAANAM Tamil/e", "Irandu Vaanam"), ("JAILER 2  - (Tamil - Kino Claudia - Kloten)", "Jailer 2"),
    ("Jeiler 2 Tamil St Gallen Kino City", "Jeiler 2"), ("(Tamil) Jana Nayagan", "Jana Nayagan"),
    ("Tamil Film: Kaithi 2", "Kaithi 2"), ("SCENE - KINO CLAUDIA - ZH (Tamil) 2nd WEEK", "Scene"), ("Tamil Kino", "")])
def test_filmtitel_aus_den_titeln_der_veranstalter(titel, film):
    assert kp.film_aus_titel(titel) == film


def test_nur_tamilische_filme_kein_konzert_im_kinosaal():
    link, ort = "/de/p/kino/kino/x.html", "Kino Claudia, Kloten (CH)"
    assert kp.ticketportal_vorstellung("IRANDU VAANAM Tamil/e", link, ort) == ("Irandu Vaanam", "Kino Claudia", "Kloten")
    assert kp.ticketportal_vorstellung("Jana Nayagan (Tamil)", "/de/p/theater/theater/x.html", "Kino Rex, Burgdorf (CH)")
    for titel in ("ATHIMANOHARAM Malyalam/e", "Tamil Comedy Night", "Pongal Vizha Tamil Kino", "Kino über Tamil Nadu",
                  "Devara (Telugu, Tamil)", "Tamil Konzert"):
        assert kp.ticketportal_vorstellung(titel, link, ort) is None, titel
    assert kp.ticketportal_vorstellung("Tamil Kochkurs", "/de/p/kurse/x.html", "Volkshaus, Zürich (CH)") is None


def test_vorstellungen_werden_eine_kinoliste_und_kein_zweiter_termin(monkeypatch):
    html = "".join([_kachel(1, "IRANDU VAANAM Tamil/e", "Freitag, 1. Januar, 18:00"),
                    _kachel(2, "IRANDU VAANAM Tamil/e", "Samstag, 2. Januar, 14:00"),
                    _kachel(3, "IRRANDU VAANAM Tamil/e", "Samstag, 2. Januar, 20:00", "Kino Rex, Burgdorf (CH)"),
                    _kachel(4, "Tamil Pongal Vizha", "Samstag, 16. Januar, 15:00", "Halle, Basel (CH)", "feste/feste")])
    monkeypatch.setattr(sources, "_get", lambda url, **kw: _Seite(html))
    jetzt = datetime(2027, 1, 1, 10, tzinfo=kp.TZ)
    shows = kp.fetch_eventfrog(_quelle("Eventfrog CH · Kino"), load_settings(), now=jetzt)
    items = kp.gleiche_schreibweise(kp.aggregate_shows(shows, jetzt, quelle="Eventfrog CH · Kino"), [])
    assert len(items) == 1 and items[0].facts["film"] == "Irandu Vaanam"
    assert {(k["kino"], k["stadt"], len(k["termine"])) for k in items[0].facts["kinos"]} == {
        ("Kino Claudia", "Kloten", 2), ("Kino Rex", "Burgdorf", 1)}
    termine = sources._html_seite(_quelle("Eventfrog CH"), "https://x", jetzt)
    assert [t.title for t in termine] == ["Tamil Pongal Vizha"]


def test_eventgruppe_ohne_uhrzeit_wird_laufzeit_und_leere_seite_ist_ein_fehler(monkeypatch):
    quelle = _quelle("Eventfrog CH · Kino")
    html = open("tests/fixtures/eventfrog_search.html", encoding="utf-8").read()
    monkeypatch.setattr(sources, "_get", lambda url, **kw: _Seite(html))
    shows = kp.fetch_eventfrog(quelle, None, now=datetime(2026, 10, 14, 10, tzinfo=kp.TZ))
    assert [(s.film, s.stadt, str(s.start)[:16], str(s.von), str(s.bis)) for s in shows] == [
        ("Jeiler 2", "Uzwil", "2026-10-17 23:15", "None", "None"), ("Jailer 2", "Kloten", "None", "2026-10-16", "2026-10-19")]
    monkeypatch.setattr(sources, "_get", lambda url, **kw: _Seite("<html><body>neu gebaut</body></html>"))
    with pytest.raises(ValueError, match="keinen Eintrag"):
        kp.fetch_eventfrog(quelle, None)


def test_tippfehler_ergibt_keinen_zweiten_beitrag_zum_selben_film():
    jetzt = datetime(2026, 10, 14, 10, tzinfo=kp.TZ)
    neu = kp.aggregate_shows([kp.Show("Jeiler 2", "Kino City", "Uzwil", "CH", start=datetime(2026, 10, 17, 23, tzinfo=kp.TZ))], jetzt)
    alt = kp.aggregate_shows([kp.Show("Jailer 2", "CineStar", "Bremen", "DE", start=datetime(2026, 10, 17, 20, tzinfo=kp.TZ))], jetzt)
    out = kp.gleiche_schreibweise(neu, [alt[0].title])
    assert out[0].uid == alt[0].uid and "„Jailer 2“" in out[0].title
    for a, b in (("Viduthalai Part 1", "Viduthalai Part 2"), ("Ponniyin Selvan I", "Ponniyin Selvan II"), ("Leo", "Leon"),
                 ("Kaithi", "Kaithi 2")):
        assert not kp._gleicher_film(a, b), (a, b)
