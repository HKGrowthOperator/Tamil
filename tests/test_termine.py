"""Termin-Angaben vollständig und einheitlich als Meta (Übergabe A5, 6, 6e a): Datum im ISO-Format, Ende, Stadt, Land,
Ort, Veranstalter, Eintritt – unter den Namen, die Theme und Plugins lesen (`tamil_site_event()`)."""

from types import SimpleNamespace

import pytest

from news_radar import publisher, termine
from news_radar.config import load_settings


@pytest.mark.parametrize("ort, stadt, land", [
    ("Gemeindesaal, 10967 Berlin", "Berlin", "DE"),
    ("Festhalle Bern", "Bern", "CH"),
    ("Stadthalle, CH-8004 Zürich", "Zürich", "CH"),
    ("Festsaal, 1150 Wien", "Wien", "AT"),
    ("Saal, Zurich", "Zürich", "CH"),
    ("Tempel, Hamm", "Hamm", "DE"),
    ("Salle des fêtes, 75001 Paris", "", ""),  # unbekannt: weder Stadt noch Land geraten
    ("Kulturhaus, Freiburg", "", ""),  # Freiburg im Breisgau oder Fribourg: nicht eindeutig
    ("Zürich, Deutschland", "Zürich", ""),  # Widerspruch: lieber leer
    ("Mehrzweckhalle, A-6020 Innsbruck", "Innsbruck", "AT"),
    ("Saal 2, Schweiz", "", "CH"),
    ("wird noch bekannt gegeben", "", ""),
    ("", "", ""),
])
def test_stadt_und_land_aus_dem_ort_nur_ueber_feste_zuordnung(ort, stadt, land):
    assert termine.ort_teile(ort) == (stadt, land)


def test_feste_zuordnung_widerspricht_nie_den_regionen_aus_sources_toml():
    settings = load_settings()
    for name, land in settings.regions.staedte.items():
        assert termine.stadt_land(name) in ((name, land.upper()), ("", "")), name


@pytest.mark.parametrize("wert, iso", [
    ("2026-11-14", "2026-11-14"), ("2026-11-14T18:30", "2026-11-14T18:30"), ("2026-11-14 18:30", "2026-11-14T18:30"),
    ("2026-11-14T18:30:00+01:00", "2026-11-14T18:30"), ("14.11.2026", ""), ("2026-02-30", ""), ("morgen", ""), ("", ""),
])
def test_iso_zeit(wert, iso):
    assert termine.iso_zeit(wert) == iso


def test_scan_termin_schreibt_land_stadt_im_ort_und_ende_als_meta():
    """Befund 17.11./22.11.: bei Scan-Terminen blieb `event_land` immer leer, `event_ort` war Freitext ohne Stadt."""
    row = {"uid": "https://swisstamilinfo.ch/30001/", "typ": "event", "event_datum": "2026-12-19",
           "event_ort": "Festhalle Bern", "ort": "Schweiz", "ticket_url": "https://tickets.example/x",
           "fakten": {"event_datum": "2026-12-19", "event_ort": "Festhalle Bern", "event_ende": "2026-12-20",
                      "event_veranstalter": "Tamilischer Kulturverein Bern", "event_preis": "20 CHF"}}
    meta = publisher.radar_meta(row)
    assert meta["event_datum"] == "2026-12-19" and meta["event_ende"] == "2026-12-20"
    assert meta["event_ort"] == "Festhalle, Bern" and meta["event_land"] == "CH" and meta["ort"] == "Bern"
    assert meta["event_veranstalter"] == "Tamilischer Kulturverein Bern" and meta["event_preis"] == "20 CHF"
    assert meta["ticket_url"] == "https://tickets.example/x"


def test_termin_meta_haengt_die_stadt_an_und_laesst_unklares_leer():
    meta = publisher.radar_meta({"uid": "x", "typ": "event", "event_datum": "2026-12-19 19:00",
                                 "event_ort": "Bürgerhaus", "ort": "Dortmund", "fakten": {"event_ende": "18.12.2026"}})
    assert meta["event_datum"] == "2026-12-19T19:00" and meta["event_ort"] == "Bürgerhaus, Dortmund"
    assert meta["event_land"] == "DE" and "event_ende" not in meta  # kein ISO-Datum: leer statt geraten
    ohne = publisher.radar_meta({"uid": "y", "typ": "event", "event_datum": "2026-12-19", "event_ort": "Halle 3",
                                 "ort": "", "fakten": {"event_ende": "2026-12-18"}})
    assert ohne["event_ort"] == "Halle 3" and "event_land" not in ohne and "ort" not in ohne
    assert "event_ende" not in ohne  # Ende vor dem Beginn
    falsch = publisher.radar_meta({"uid": "w", "typ": "event", "event_datum": "19. Dezember", "event_ort": "Bern"})
    assert "event_datum" not in falsch  # das Theme sortiert nur ISO-Daten


def test_einsendung_behaelt_das_land_aus_dem_formular():
    meta = publisher.radar_meta({"uid": "einsendung:E-1", "typ": "event", "event_datum": "2026-12-19T18:00",
                                 "event_ort": "Gemeindesaal, Berlin", "ort": "Berlin",
                                 "fakten": {"einsendung": "E-1", "event_ende": "2026-12-19T23:00",
                                            "event_veranstalter": "Verein", "event_preis": "10 €", "event_land": "de"}})
    assert (meta["event_land"], meta["event_ende"], meta["event_ort"]) == ("DE", "2026-12-19T23:00", "Gemeindesaal, Berlin")


def test_kein_termin_kein_termin_meta():
    meta = publisher.radar_meta({"uid": "z", "typ": "artikel", "event_datum": "2026-12-19", "event_ort": "Bern",
                                 "ort": "Bern", "fakten": {"event_land": "CH"}})
    assert not any(k.startswith("event_") for k in meta) and meta["ort"] == "Bern"


def _doc(text, titel=""):
    return SimpleNamespace(titel=titel, text=text)


def test_angaben_aus_dem_beitrag_nur_mit_beleg_im_dokument():
    docs = [_doc("Das Lichterfest am 14. November in Hamm beginnt um 10 Uhr. Der Eintritt ist frei. "
                 "Veranstalter ist der Tempelverein Hamm. Ende gegen 18 Uhr.")]
    felder = {"event_datum": "2026-11-14T10:00", "event_ort": "Tempel", "ort": "Hamm", "event_ende": "2026-11-14T18:00",
              "event_veranstalter": "Tempelverein Hamm", "event_preis": "Eintritt frei", "event_land": "DE"}
    fakten, hinweise = termine.angaben_pruefen(felder, {"event_datum": "2026-11-14"}, docs)
    assert fakten == {"event_datum": "2026-11-14", "event_ende": "2026-11-14T18:00",
                      "event_veranstalter": "Tempelverein Hamm", "event_preis": "Eintritt frei", "event_land": "DE"}
    assert hinweise == []

    erfunden = {**felder, "event_veranstalter": "Tamil Sangam e. V.", "event_preis": "15 €", "event_land": "CH",
                "event_ende": "abends"}
    fakten, hinweise = termine.angaben_pruefen(erfunden, {}, docs)
    assert fakten == {}
    text = " ".join(hinweise)
    assert "Tamil Sangam" in text and "15 €" in text and "CH" in text and "abends" in text
    assert any(h.startswith("Termin-Angaben fehlen") for h in hinweise)


def test_angaben_aus_der_quelle_bleiben_wenn_der_beitrag_nichts_liefert():
    fakten, hinweise = termine.angaben_pruefen({"event_datum": "2026-11-14", "event_ort": "Saal, 8004 Zürich"},
                                               {"event_ende": "2026-11-15", "event_ort": "Saal"}, [_doc("Fest")])
    assert fakten["event_ende"] == "2026-11-15" and "event_land" not in fakten
    assert any("Veranstalter" in h and "Eintritt" in h for h in hinweise)


# ---- Agent-Modus: Export nennt die Felder, Import prüft und übernimmt sie --------------------------------------

def _agent_settings(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "NOTIFY_WEBHOOK_URL", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY",
                "GEMINI_API_KEY", "BILD_POOL_DIR", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path / "data"
    s.web_url = "https://radar.test"
    return s


def test_agent_modus_termin_kommt_mit_allen_angaben_als_meta_an(tmp_path, monkeypatch):
    import json
    from datetime import datetime, timedelta, timezone

    from news_radar import sources
    from news_radar.agent_v2 import export_v2, import_v2
    from news_radar.agents import Kontext
    from news_radar.store import Store
    from news_radar.workflow import orchestrator
    from news_radar.workflow.fake import pruefung_block, recherche, text

    settings = _agent_settings(tmp_path, monkeypatch)
    jetzt = datetime.now(timezone.utc)
    tag = (jetzt + timedelta(days=20)).date()
    monate = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
              "November", "Dezember")
    datum_text = f"{tag.day}. {monate[tag.month - 1]}"
    artikel = (f"Der Tamilische Kulturverein lädt am {datum_text} zum Pongal-Fest ein. "
               "Das Fest findet in der Festhalle Bern statt. Der Eintritt kostet 20 CHF, Kinder sind frei. "
               "Veranstalter ist der Tamilische Kulturverein Bern, der das Fest seit 2010 ausrichtet. "
               "Auf dem Programm stehen Tanz, Musik und ein gemeinsames Essen mit Pongal aus dem Tontopf.")
    item = sources.NewsItem(title=f"Pongal-Fest in Bern am {datum_text}", url="https://swisstamilinfo.ch/40001/",
                            summary="Pongal in Bern", source="Swiss Tamil Info · Events", kind="event", ort="Bern",
                            published=jetzt - timedelta(hours=1),
                            facts={"event_datum": tag.isoformat(), "event_ort": "Festhalle Bern",
                                   "event_ende": (tag + timedelta(days=1)).isoformat()})
    with Store(settings.db_path) as store:
        orchestrator.scan(orchestrator.kontext(settings, store, fetch_text=lambda u: artikel, suche=lambda q: []), [item])
        mappe = export_v2(store, settings, tmp_path / "m.json",
                          ctx=Kontext(settings, store, fetch_text=lambda u: artikel, suche=lambda q: []))
        paket = mappe["storys"][0]
        assert paket["typ"] == "event" and "event_veranstalter" in mappe["anleitung"]
        assert set(paket["termin"]["felder"]) >= {"event_datum", "event_ende", "event_ort", "ort", "event_land",
                                                  "event_veranstalter", "event_preis"}
        assert paket["termin"]["aus_der_quelle"]["event_ort"] == "Festhalle Bern"
        claims = recherche("<dokumente>\n" + json.dumps(paket["dokumente"]) + "\n</dokumente>", "", {})["claims"]
        beitrag = text("<story>\n" + json.dumps({"titel": paket["titel"], "ort": "Bern", "typ": "event"})
                       + "\n</story>\n<claims>\n" + json.dumps(claims) + "\n</claims>", "", {})
        beitrag.update(event_datum=f"{tag.isoformat()}T18:00", event_ort="Festhalle", ort="Bern",
                       event_veranstalter="Tamilische Kulturverein Bern", event_preis="20 CHF, Kinder frei",
                       event_land="CH")
        (tmp_path / "e.json").write_text(json.dumps({"ergebnisse": [
            {"story_id": paket["story_id"], "claims": claims, "widersprueche": [], "beitrag": beitrag,
             "pruefung": pruefung_block(beitrag, claims)}]}))
        stats = import_v2(store, settings, tmp_path / "e.json", von="cloud-sitzung",
                          ctx=Kontext(settings, store, fetch_text=lambda u: ""))
        assert stats["entwuerfe"] == 1, [tuple(r) for r in store.db.execute("SELECT notiz FROM stories")]
        draft = store.list_drafts("neu")[0]
    meta = publisher.radar_meta(draft)
    assert meta["event_datum"] == f"{tag.isoformat()}T18:00"
    assert meta["event_ende"] == (tag + timedelta(days=1)).isoformat()  # aus den strukturierten Daten der Quelle
    assert (meta["event_ort"], meta["ort"], meta["event_land"]) == ("Festhalle, Bern", "Bern", "CH")
    assert (meta["event_veranstalter"], meta["event_preis"]) == ("Tamilische Kulturverein Bern", "20 CHF, Kinder frei")
    assert not any(h.startswith(("Termin:", "Termin-Angaben fehlen")) for h in draft["hinweise"]), draft["hinweise"]


# ---- Befunde aus dem Code-Review ------------------------------------------------------------------------------


def test_erfundenes_ende_kommt_nicht_durch_und_das_ende_der_quelle_hat_vorrang():
    docs = [_doc("Tamil Fest am 14. November in der Stadthalle")]
    fakten, hinweise = termine.angaben_pruefen({"event_datum": "2026-11-14", "event_ende": "2026-11-20"}, {}, docs)
    assert "event_ende" not in fakten and any("Ende 2026-11-20 steht in keinem Dokument" in h for h in hinweise)
    fakten, hinweise = termine.angaben_pruefen({"event_datum": "2026-11-14", "event_ende": "2026-11-20"},
                                               {"event_ende": "2026-11-14T23:00"}, docs)
    assert fakten["event_ende"] == "2026-11-14T23:00" and any("Quelle gilt" in h for h in hinweise)
    fakten, _ = termine.angaben_pruefen({"event_datum": "2026-11-14", "event_ende": "2026-11-15"}, {},
                                        [_doc("vom 14. bis 15. November")])
    assert fakten["event_ende"] == "2026-11-15"


def test_land_ohne_bekannte_stadt_nur_mit_beleg():
    fakten, hinweise = termine.angaben_pruefen({"event_ort": "Saal, Rheinfelden", "event_land": "DE"}, {},
                                               [_doc("Saal in Rheinfelden")])
    assert "event_land" not in fakten and any("Land DE" in h for h in hinweise)
    fakten, _ = termine.angaben_pruefen({"event_ort": "Saal, Rheinfelden", "event_land": "CH"}, {},
                                        [_doc("Rheinfelden, Schweiz")])
    assert fakten["event_land"] == "CH"


def test_beginn_weicht_von_der_quelle_ab_oder_faellt_auf_sie_zurueck():
    _, hinweise = termine.angaben_pruefen({"event_datum": "2026-11-15"}, {"event_datum": "2026-11-14"}, [])
    assert any("weicht von der Quelle ab (2026-11-14)" in h for h in hinweise)
    assert termine.termin_meta("", "Saal, Bern", "", {"event_datum": "2026-11-14"})["event_datum"] == "2026-11-14"


def test_utc_wird_ortszeit_und_offen_nur_als_ganzes_wort():
    assert termine.iso_zeit("2026-11-14T18:00:00Z") == "2026-11-14T19:00"
    assert termine.iso_zeit("2026-07-14T18:00:00+00:00") == "2026-07-14T20:00"
    meta = termine.termin_meta("2026-11-14", "Saal am Stadtbahnhof, Bern", "", {})
    assert meta["ort"] == "Bern" and meta["event_land"] == "CH"
    assert "ort" not in termine.termin_meta("2026-11-14", "Ort folgt", "", {})


@pytest.mark.parametrize("wert, quelle, belegt", [
    ("10 Euro", "Eintritt: €10", True), ("15 CHF", "Eintritt Fr. 15.-", True), ("ab 20 Euro", "Tickets ab 20,00 €", True),
    ("Eintritt frei", "Free entry for everyone", True), ("kostenlos", "Der Eintritt ist frei.", True),
    ("Erwachsene 10 €, Kinder 5 €", "Adults 10€, kids 5€", True),
    ("Eintritt frei", "Free parking, Tickets 10 €", False), ("10 Euro", "am 10. Mai, Eintritt 5 €", False),
    ("10 Euro", "Eintritt 10 CHF", False), ("12 Euro", "Eintritt 10 €", False), ("Spende erbeten", "Eintritt 5 €", False)])
def test_eintritt_in_anderer_schreibweise(wert, quelle, belegt):
    fakten, hinweise = termine.angaben_pruefen({"event_datum": "2027-02-14", "event_preis": wert}, {}, [_doc(quelle)])
    assert (fakten.get("event_preis") == wert) is belegt and any("Eintritt „" in h for h in hinweise) is not belegt


@pytest.mark.parametrize("ort, stadt, land", [
    ("Hindu-Tempel, 59071 Hamm-Uentrop", "Hamm", "DE"), ("Zürich-Oerlikon", "Zürich", "CH"), ("Turnhalle Langenthal", "Langenthal", "CH"),
    ("Stadthalle, 59425 Unna", "Unna", "DE"), ("Saal, Baden-Baden", "", ""), ("Saal, Burgdorf", "", "")])
def test_stadtteil_und_kleinere_orte(ort, stadt, land):
    assert termine.ort_teile(ort) == (stadt, land)


def test_uhrzeit_der_quelle_geht_nicht_verloren():
    """Die Text-Rolle nennt oft nur den Tag, der Kalender kennt die Uhrzeit (`event_zeit`)."""
    from news_radar.render import render_event_box

    quelle = {"event_datum": "2027-01-16", "event_zeit": "18:30"}
    assert termine.termin_meta("2027-01-16", "Halle, Bern", "Bern", quelle)["event_datum"] == "2027-01-16T18:30"
    assert termine.termin_meta("2027-01-16T17:00", "", "", quelle)["event_datum"] == "2027-01-16T17:00"  # Beitrag genauer
    assert termine.termin_meta("2027-01-17", "", "", quelle)["event_datum"] == "2027-01-17"  # anderer Tag: nichts mischen
    assert termine.termin_meta("2027-01-16", "", "", {"event_datum": "2027-01-16", "event_zeit": "abends"})["event_datum"] == "2027-01-16"
    kasten = render_event_box({"event_datum": "2027-01-16", "fakten": {**quelle, "event_ende": "2027-01-17"}})
    assert "16.01.2027 18:30 Uhr<" in kasten and "17.01.2027<" in kasten
    assert "Bis:" not in render_event_box({"event_datum": "2027-01-16T18:30", "fakten": {"event_ende": "2027-01-16"}})
