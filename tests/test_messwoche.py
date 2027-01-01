"""Messwoche, Suchprobe und die Cockpit-Seite „Gespeicherte Funde“ (Backend-Plan 28.12.2026). Kein Netz."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import messwoche, suchprobe
from news_radar.sources import NewsItem
from news_radar.workflow import funde, repo
from test_autopilot import app, entwurf, login, settings, store  # noqa: F401 – Fixtures


def fund(titel, url, stunden=2):
    return NewsItem(title=titel, url=url, summary="", source="Lokalblatt",
                    published=datetime.now(timezone.utc) - timedelta(hours=stunden))


def test_messung_ohne_entwuerfe(store, settings):  # noqa: F811
    m = messwoche.bericht(store, settings, 7)
    assert m["entwuerfe"] == 0 and m["bestanden_anteil"] is None and m["budget_reicht"] is None
    assert "noch keine Entwürfe" in messwoche.text(m)[0]


def test_messung_zaehlt_regeln_kosten_und_hochrechnung(store, settings):  # noqa: F811
    entwurf(store)
    heikel = entwurf(store, titel="Polizei lädt zum Tag der offenen Tür")
    store._write("INSERT INTO agent_usage (ts, rolle, status, kosten_usd) VALUES (?,?,?,?)",
                 (datetime.now(timezone.utc).isoformat(timespec="seconds"), "text", "ok", 0.8))
    sid = repo.story_anlegen(store, typ="news", titel="Alt", status="neu")
    store._write("UPDATE stories SET status = 'verworfen', notiz = 'Veraltet: jüngste Quelle vom 1.12.' WHERE id = ?", (sid,))
    settings.entwuerfe_tag, settings.budget_monat_usd = 5, 50.0
    m = messwoche.bericht(store, settings, 7)
    assert (m["entwuerfe"], m["bestanden"], m["bestanden_anteil"]) == (2, 1, 0.5)
    assert m["regeln"] == {"A3": 1} and m["nicht_bestanden"][0]["id"] == heikel
    assert m["je_entwurf_usd"] == 0.4 and m["monat_bei_tageslimit_usd"] == 60.0 and m["budget_reicht"] is False
    assert m["verworfen"] == {"Veraltet": 1}
    assert "reicht nicht" in " ".join(messwoche.text(m))


def test_messung_zaehlt_storys_die_nur_an_der_zweiten_quelle_scheitern(app, store, settings):  # noqa: F811
    settings.beleg_listen = {"allein": ["wdr.de"], "zeitungen": ["teckbote.de"]}
    faelle = [("Tempelfest in Kirchheim", "https://www.teckbote.de/a", "Viele kamen.", "Ohne Beleg verworfen – x"),
              ("Tamilschule in Köln", "https://www1.wdr.de/b", "Viele kamen.", "Zweite KI: verworfen – x"),
              ("Tamile vor Gericht", "https://www.teckbote.de/c", "Das Gericht verurteilte ihn.", "Ohne Beleg verworfen – x"),
              ("Lesung in Ulm", "https://unbekannt.example/d", "Viele kamen.", "Ohne Beleg verworfen – x"),
              ("Alt", "https://www.teckbote.de/e", "Viele kamen.", "Veraltet: x")]
    for titel, url, text, notiz in faelle:
        sid = repo.story_anlegen(store, typ="news", titel=titel)
        repo.dokument_hinzufuegen(store, sid, url=url, publisher=url, art="volltext", titel=titel, text=text)
        store._write("UPDATE stories SET status = 'verworfen', notiz = ? WHERE id = ?", (notiz, sid))
    e = messwoche.bericht(store, settings, 7)["eine_quelle"]
    assert (e["gesamt"], e["mit_sendern"], e["mit_zeitungen"]) == (4, 1, 2)
    assert "4 Storys" in " ".join(messwoche.text(messwoche.bericht(store, settings, 7)))
    client, _ = login(app, "priya")
    seite = client.get("/kosten").get_data(as_text=True)
    assert "scheiterten nur an der fehlenden zweiten Quelle" in seite and "Tempelfest in Kirchheim" in seite


def test_suchprobe_erkennt_adresse_titel_und_unbekanntes(store):  # noqa: F811
    funde.merken(store, fund("Tamilische Gemeinde feiert Tempelfest in Krefeld", "https://www.blatt.de/a?utm_source=x"))
    store.mark("u", "Pongal-Fest in Essen", "https://essen.de/pongal", "Stadt Essen", "entwurf")
    p = suchprobe.pruefen(store, "https://blatt.de/a/\nPongal-Fest in Essen | https://anderswo.de/x\n\nNie gesehen\n")
    assert [z["wo"] for z in p["zeilen"]] == ["gespeicherter Fund", "verarbeitete Meldung", ""]
    assert (p["gefunden"], p["gesamt"], p["ziel_erreicht"]) == (2, 3, False)
    leer = suchprobe.pruefen(store, " \n")
    assert leer["gesamt"] == 0 and not leer["ziel_erreicht"]


def test_cockpit_zeigt_funde_suchprobe_und_messung(app, store):  # noqa: F811
    funde.merken(store, fund("<b>Fest</b> in Hamm", "https://blatt.de/hamm"))
    funde.merken(store, fund("Boeser Link", "javascript:alert(1)"))
    entwurf(store, titel="Polizei lädt zum Tag der offenen Tür")
    assert app.test_client().get("/funde").status_code == 302  # nur angemeldet
    leser, _ = login(app, "lena")
    assert "Suchprobe" not in leser.get("/funde").get_data(as_text=True)
    client, token = login(app, "priya")
    seite = client.get("/funde").get_data(as_text=True)
    assert "&lt;b&gt;Fest&lt;/b&gt; in Hamm" in seite and 'href="https://blatt.de/hamm"' in seite
    assert "javascript:alert" not in seite
    assert "Keine Funde." in client.get("/funde?status=abgelaufen").get_data(as_text=True)
    assert client.get("/funde?status=quatsch").status_code == 404
    assert client.post("/funde/suchprobe", data={"liste": "x"}).status_code == 400  # ohne CSRF-Token
    antwort = client.post("/funde/suchprobe", data={"_csrf": token, "liste": "https://blatt.de/hamm\n<i>fremd</i>"})
    text = antwort.get_data(as_text=True)
    assert antwort.status_code == 200 and "1 von 2" in text and "<i>fremd" not in text
    assert "0 von 1" in client.get("/kosten?tage=7").get_data(as_text=True)


def test_messung_zeigt_wie_lange_ein_fund_bis_zum_entwurf_braucht(app, store, settings):  # noqa: F811
    jetzt = datetime.now(timezone.utc)
    for minuten in (4, 6, 20):
        sid = store.get_draft(entwurf(store))["story_id"]
        store._write("UPDATE stories SET erstellt = ? WHERE id = ?",
                     ((jetzt - timedelta(minutes=minuten)).isoformat(timespec="seconds"), sid))
        store._write("UPDATE drafts SET created_at = ? WHERE story_id = ?", (jetzt.isoformat(timespec="seconds"), sid))
        store._write("INSERT INTO agent_usage (ts, rolle, status, kosten_usd, latenz_ms, story_id, provider) "
                     "VALUES (?,?,?,?,?,?,?)", (jetzt.isoformat(timespec="seconds"), "pruefer", "ok", 0.1, 61000, sid,
                                                "anthropic"))
    d = messwoche.bericht(store, settings, 7)["dauer"]
    assert (d["anzahl"], d["median_min"], d["laengste_min"], d["im_ziel"]) == (3, 6.0, 20.0, 1)
    assert d["rollen_s"] == {"pruefer": 61.0}
    client, _ = login(app, "priya")
    seite = client.get("/kosten").get_data(as_text=True)
    assert "6,0 Minuten" in seite and "1 von 3 in höchstens 5 Minuten" in seite and "pruefer 61 s" in seite
