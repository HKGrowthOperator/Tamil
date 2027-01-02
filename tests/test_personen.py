"""Meldungen, die nur den Namen nennen, und fremde Feste in gemischten Kalendern (Messung an echten Titeln, 02.01.2027)."""
from datetime import datetime, timedelta, timezone

import pytest

from news_radar import filtering, sources
from news_radar.agents import fundstelle
from news_radar.config import load_settings

NOW = datetime(2027, 1, 2, 9, 0, tzinfo=timezone.utc)
S = load_settings()


def meldung(titel, quelle="Google News DACH · Tagblatt", kind="news", summary=""):
    return sources.NewsItem(title=titel, url=f"https://x.example/{abs(hash(titel))}", summary=summary, source=quelle,
                            published=NOW - timedelta(hours=2), kind=kind, facts={"event_datum": "2027-02-06"} if kind == "event" else None)


def auswahl(item):
    return filtering.select([item], S, set(), [], NOW)


@pytest.mark.parametrize("titel", [
    "Das Stadtparlament wählt Jeyakumar Thurairajah zum höchsten St.Galler",
    "Priya Ragu kommt für ein Konzert nach Berlin", "Ashvin Balarubans Treffer entscheidet das Spiel für Thun",
    "Reena Krishnaraja: Kurkuma", "Vaani Vizha: In den Tamilalayams schrieben Kinder ihren ersten Buchstaben",
    "Apotheker Kumar Sivanathan aus Hagen für sein Ehrenamt geehrt",
])
def test_name_genuegt_fuer_die_auswahl_das_urteil_faellt_signal(titel):
    item = meldung(titel)
    assert auswahl(item)
    assert "Tamilalayam" in titel or not filtering.eindeutig(item, S)
    assert not fundstelle._stumm(item, S)


@pytest.mark.parametrize("titel", [
    "Jonathan Meyer wird Bürgermeister in Hamm", "Der Marathon in Zürich war ausverkauft", "Roman Kandinsky stellt in Basel aus",
    "Katalanen feiern in Köln ihr Fest", "Thuner Stadtrat wählt neue Spitze", "Ein Orang-Utan ist im Zoo Basel geboren",
])
def test_deutsche_woerter_sind_keine_tamilischen_namen(titel):
    assert not filtering.nennt_person(titel, S) and not auswahl(meldung(titel))


def test_little_sri_lanka_in_zuerich_wird_gelesen_und_dann_gewaehlt():
    titel = "Zu Besuch in «Little Sri Lanka»"
    assert fundstelle._stumm(meldung(titel), S)
    assert auswahl(meldung(titel, summary="In Zürich leben viele Tamilen, ihre Läden prägen das Quartier."))


def test_deutscher_titel_nur_mit_sri_lanka_wird_im_artikel_nachgelesen():
    assert fundstelle._stumm(meldung("Sein Weg von Sri Lanka in die Backstube"), S)
    # Tamil Nadu im Titel bleibt Ausland, ohne dass ein Artikel gelesen wird
    assert not fundstelle._stumm(meldung("Zugunglück in Tamil Nadu: Zahl der Toten steigt"), S)
    assert fundstelle.anriss("Iniya zeigt ihr Ranga Pravesha im Theater Baden. Bharata Natyam verbindet Kraft und Ausdruck.")


@pytest.mark.parametrize("titel,klar", [("GARBA NIGHT", False), ("Bollynight - Bollywood Halloween Party", False),
                                        ("DESI Jalebi BABY - Tamil / Indian Bollywood Night", True),
                                        ("TSSC Heilbronn Indoor Cup", True), ("Kuruji Live on Stage", True)])
def test_fremde_feste_im_gemischten_kalender_gehen_erst_an_signal(titel, klar):
    assert filtering.eindeutig(meldung(titel, "myThirai · Termine DACH", "event"), S) is klar


def test_personen_werden_nur_in_der_ueberschrift_gesucht():
    anfrage = sources.personen_anfragen(S.personen)
    assert len(anfrage) == 1 and "intitle:Thurairajah" in anfrage[0] and 'intitle:"Priya Ragu"' in anfrage[0]
