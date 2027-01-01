"""Artikel lesen, auch wenn die Seite ihre Absätze nicht in <p> schreibt (Fund 01.01.2027: div, br, li, JSON-LD und
ASP.NET-Seiten ergaben keinen Text, und aus der Meldung wurde nie ein Beitrag)."""

import json

import pytest

from news_radar import nachtrag, sources

S = ["Die tamilische Gemeinde in Hamm hat am Sonntag ihr großes Tempelfest gefeiert, rund 20.000 Menschen kamen.",
     "Der Priester sagte, die Vorbereitungen hätten sechs Monate gedauert und viele Helfer gebraucht.",
     "Im kommenden Jahr soll das Fest noch größer werden, kündigte der Verein am Montag an.",
     "Die Stadt lobte das friedliche Fest und dankte den Ehrenamtlichen für ihren Einsatz vor Ort."]


def _lesen(monkeypatch, inhalt):
    seite = ("<html><head><title>Tempelfest</title></head><body><nav><div>" + "Navigation " * 12 + ".</div></nav>" + inhalt
             + "<footer><p>" + "Impressum " * 12 + ".</p></footer></body></html>")
    monkeypatch.setattr(sources.net, "safe_get_text", lambda *a, **kw: seite)
    return sources.fetch_article_text("https://zeitung.example/a")


def _p(saetze):
    return "".join(f"<p>{s}</p>" for s in saetze)


def _ld(**mehr):
    return ('<script type="application/ld+json">' + json.dumps({"@graph": [
        {"@type": ["NewsArticle"], "headline": "x", "articleBody": " ".join(S), **mehr}]}) + "</script><div id='app'></div>")


@pytest.mark.parametrize("inhalt", [
    "<article>" + _p(S) + "</article>",
    "<article>" + "".join(f"<div class='text'>{s}</div>" for s in S) + "</article>",
    "<article><div>" + "<br><br>".join(S) + "</div></article>",
    "<main>" + "".join(f"<section><span>{s}</span></section>" for s in S) + "</main>",
    "<article><ul>" + "".join(f"<li>{s}</li>" for s in S) + "</ul></article>",
    "<form><article>" + _p(S) + "</article></form>",
    "<article><header><p>" + S[0] + "</p></header>" + _p(S[1:]) + "</article>",
    "<article><h3>Anderes</h3>" + "<p>Kurz.</p>" * 50 + "</article><article>" + _p(S) + "</article>",
    _ld(), _ld(isAccessibleForFree=True)], ids=["p", "div", "br", "span", "li", "aspx", "vorspann", "teaser", "ld", "ld_frei"])
def test_artikel_wird_gelesen(monkeypatch, inhalt):
    text = _lesen(monkeypatch, inhalt)
    assert all(s in text for s in S) and "Navigation Nav" not in text and "Impressum Imp" not in text
    assert not nachtrag.nur_eckdaten(text)


@pytest.mark.parametrize("wert", [False, "False", "http://schema.org/False"])
def test_bezahlschranke_wird_nicht_umgangen(monkeypatch, wert):
    assert S[1] not in _lesen(monkeypatch, _ld(isAccessibleForFree=wert))


def test_hinweise_und_linklisten_sind_kein_artikel(monkeypatch):
    hinweise = ("<div>Wir verwenden Cookies, um Inhalte zu personalisieren. Mit einem Klick stimmen Sie allen Zwecken zu.</div>"
                "<div>Bitte aktivieren Sie JavaScript in Ihrem Browser, damit diese Seite richtig angezeigt werden kann.</div>")
    links = "".join(f"<div><a href='/{i}'>{s}</a></div>" for i, s in enumerate(S))
    assert _lesen(monkeypatch, hinweise + links) == ""


def test_kaputte_und_tiefe_seiten_kosten_keine_zeit():
    import time

    t = time.monotonic()
    for roh in ("<div>" * 200_000, "<article>" * 100_000, "<div>" * 1400 + "text" + "</div>" * 1400):
        assert nachtrag.artikeltext(roh, 20_000) == ""
    assert time.monotonic() - t < 5
