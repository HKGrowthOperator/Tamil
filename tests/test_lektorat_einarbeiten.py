"""Hinweise des Lektorats werden eingearbeitet statt liegen gelassen: Jeder offene Hinweis hält den Autopilot an (A2).
Im Lauf mit echtem Modell hat fast jeder Text mindestens einen; ohne Einarbeitung ginge nie etwas von selbst hinaus.
Die zweite KI prüft den geänderten Text danach Satz für Satz."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import autopilot, sources
from news_radar.agents import copydesk
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic, block
from news_radar.workflow.fake import text as fake_text
from news_radar.workflow.models import LektoratHinweis, SourceDocument

URL = "https://www.ruhrnachrichten.de/hamm/lichterfest"
ARTIKEL = ("Die tamilische Gemeinde in Hamm feiert am Samstag, 14. November, ihr Lichterfest im Tempel. "
           "Erwartet werden rund 3000 Besucherinnen und Besucher aus ganz Deutschland. "
           "Der Tempel in Hamm-Uentrop ist der größte hinduistische Tempel Deutschlands. "
           "Die Feier beginnt um 10 Uhr mit einer Prozession, der Eintritt ist frei. "
           "Veranstalter ist der Tempelverein, der seit 2002 in Hamm aktiv ist.")
FELDER = {"titel": "Lichterfest in Hamm", "teaser": "Die Gemeinde feiert.",
          "inhalt_html": "<p>Der Tempel ist gross. Rund 3000 Gäste kommen nach Hamm. Das wird sicher ein tolles Fest für "
                         "alle.</p>\n<p>Der Eintritt ist frei, und die Prozession beginnt am Vormittag um 10 Uhr vor dem "
                         "Tempel, den der Verein seit vielen Jahren betreibt.</p>\n<p class=\"quelle\">Quelle: Ruhr</p>"}


def h(stelle, aktion="ersetzen", ersatz="", art="sprache", vorschlag="Vorschlag"):
    return LektoratHinweis(art=art, stelle=stelle, vorschlag=vorschlag, aktion=aktion, ersatz=ersatz)


def test_ersetzt_eindeutige_stelle_und_streicht_ganzen_satz():
    neu, erledigt, offen = copydesk.einarbeiten(FELDER, [
        h("ist gross", ersatz="ist groß"), h("Das wird sicher ein tolles Fest für alle.", "streichen", art="stil"),
        h("Die Gemeinde feiert.", ersatz="Die tamilische Gemeinde feiert.")])
    assert len(erledigt) == 3 and offen == []
    assert "ist groß." in neu["inhalt_html"] and "tolles Fest" not in neu["inhalt_html"]
    assert neu["teaser"] == "Die tamilische Gemeinde feiert." and neu["titel"] == FELDER["titel"]
    assert neu["inhalt_html"].startswith("<p>Der Tempel ist groß. Rund 3000 Gäste kommen nach Hamm.</p>\n<p>Der Eintritt")
    assert "ist gross" in FELDER["inhalt_html"]  # das Original bleibt, wie es war


@pytest.mark.parametrize("hinweis", [
    h("ist gross", "hinweis"),                                     # kein fertiger Ersatz
    h("steht nirgends", ersatz="egal"),                            # Stelle nicht gefunden
    h("Tempel", ersatz="Heiligtum"),                               # mehrdeutig
    h("Rund 3000 Gäste", ersatz="Rund 5000 Gäste"),                # andere Zahl
    h("Rund 3000 Gäste", ersatz="Viele Gäste"),                    # Zahl geht verloren
    h("ist gross", ersatz='ist <a href="https://x.test">groß</a>'),  # Markup
    h("ist gross", ersatz="ist groß, siehe https://x.test"),       # Link
    h("ist gross", ersatz="ist groß und " + "sehr schön " * 20),   # aufgefüllt
    h("tolles Fest", "streichen"),                                 # nur ein Satzteil
    h("Quelle: Ruhr", ersatz="Quelle: Eigene"),                    # Quellenzeile baut der Radar
    h("ist gross", ersatz=""),                                     # leer ersetzen heißt streichen, nicht ersetzen
])
def test_laesst_alles_andere_unveraendert_und_offen(hinweis):
    neu, erledigt, offen = copydesk.einarbeiten(FELDER, [hinweis])
    assert neu == FELDER and erledigt == [] and offen == [hinweis]


def test_vom_faktencheck_beanstandete_saetze_bleiben_wortgleich():
    satz = "Rund 3000 Gäste kommen nach Hamm."
    neu, erledigt, _ = copydesk.einarbeiten(FELDER, [h("kommen nach Hamm", ersatz="reisen nach Hamm")], gesperrt=[satz])
    assert neu == FELDER and not erledigt


def _doc(text):
    return SourceDocument(doc_key="Q1", url=URL, text=text, titel="", art="volltext", primaer=True)


@pytest.mark.parametrize("quelle, text, offen", [
    ("Beginn 19:30 Uhr am 14.11.2026", "Beginn ist am 14. November um 19.30 Uhr.", []),
    ("Doors open at 7 pm", "Einlass ist um 19 Uhr.", []),
    ("rund 3.000 Besucher", "Rund 3000 Menschen kamen.", []),
    ("rund 3000 Besucher", "Rund 3.000 Menschen kamen.", []),
    ("Eintritt 12.50 Franken", "Der Eintritt kostet 12,50 Franken.", []),
    ("rund 1.500 Besucher", "Rund 500 Menschen kamen.", ["500"]),
    ("viele Besucher", "Rund 2500 Menschen kamen.", ["2500"]),
    ("Eintritt 12 Euro", "Der Eintritt kostet 12,50 Euro.", ["12,50"]),
])
def test_zahlen_gegen_den_beleg(quelle, text, offen):
    hin = copydesk.pruefen({"titel": "", "inhalt_html": f"<p>{text}</p>"}, [], [_doc(quelle)], "kurz", ["news"])
    assert [x for x in hin if x.startswith("Zahl „")] == [f"Zahl „{z}“ steht in keinem Beleg" for z in offen]


# ---- im Ablauf ----------------------------------------------------------------------------------

@pytest.fixture
def settings(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "NOTIFY_WEBHOOK_URL", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY",
                "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path / "data"
    return s


def lauf(settings, **antworten):
    now = datetime.now(timezone.utc)
    item = sources.NewsItem(title="Tamilisches Lichterfest im Tempel Hamm", url=URL, summary="Tamilen feiern in Hamm",
                            source="Ruhr Nachrichten", published=now - timedelta(hours=1), kind="news")
    fake = FakeAnthropic(antworten)
    with Store(settings.db_path) as store:
        ctx = orchestrator.kontext(settings, store, client=fake, fetch_text=lambda u: ARTIKEL, suche=lambda q: [])
        orchestrator.scan(ctx, [item])
        orchestrator.abarbeiten(ctx)
        drafts = store.list_drafts("neu")
        rollen = [v["rolle"] for v in repo.fassungen(store)] if drafts else []
    assert len(drafts) == 1
    return drafts[0], fake, rollen


def _offen(d):
    return [x for x in d["hinweise"] if not any(m.match(x) for m in autopilot.INFO_HINWEISE)]


def test_eingearbeiteter_hinweis_haelt_den_autopilot_nicht_an(settings):
    d, fake, _ = lauf(settings, lektorat={"hinweise": [
        {"art": "stil", "stelle": "Erwartet werden rund 3000", "vorschlag": "aktiver", "aktion": "ersetzen",
         "ersatz": "Erwartet werden etwa 3000"}]})
    assert "etwa 3000" in d["inhalt_html"]
    assert any(x.startswith("Lektorat eingearbeitet: 1 ") for x in d["hinweise"])
    assert not any(x.startswith("Lektorat (") for x in _offen(d))
    pruefer = [r for r in fake.requests if r["rolle"] == "pruefer"][-1]
    assert "etwa 3000" in str(block(pruefer["user"], "saetze"))  # die zweite KI sieht den geänderten Text


def test_nicht_einarbeitbarer_hinweis_bleibt_offen(settings):
    d, _, _ = lauf(settings, lektorat={"hinweise": [
        {"art": "verstaendlichkeit", "stelle": "Prozession", "vorschlag": "erklären", "aktion": "hinweis", "ersatz": ""}]})
    assert any(x.startswith("Lektorat (verstaendlichkeit)") for x in _offen(d))


def test_faktenfrage_des_lektorats_klaert_die_zweite_ki(settings):
    frage = {"hinweise": [{"art": "fakten", "stelle": "seit 2002 in Hamm aktiv", "vorschlag": "Beleg?",
                           "aktion": "hinweis", "ersatz": ""}]}
    d, _, _ = lauf(settings, lektorat=frage)
    assert not any("Beleg?" in x for x in _offen(d))
    assert any(x.startswith("Lektorat-Frage geklärt") for x in d["hinweise"])


def test_lektorat_bekommt_die_befunde_der_regeln(settings):
    _, fake, _ = lauf(settings)
    user = next(r["user"] for r in fake.requests if r["rolle"] == "lektorat")
    assert any("zu nah am Quelltext" in b for b in block(user, "befunde"))


def _anders(satz):
    w = satz.split()
    return " ".join(x + (" auch" if i % 4 == 3 and i < len(w) - 1 else "") for i, x in enumerate(w))


def test_lektorat_erfaehrt_welche_saetze_woertlich_sind_und_formuliert_sie_um(settings):
    """„92 % gleiche Wortfolgen“ allein hilft nicht: Das Lektorat sieht die Quelle nicht, der Hinweis blieb stehen und
    hielt jeden solchen Beitrag an."""
    def umformulieren(user, system, req):
        saetze = [b.split("„", 1)[1][:-1] for b in block(user, "befunde") if b.startswith("Wörtlich aus der Quelle")]
        assert saetze
        return {"hinweise": [h(s, ersatz=_anders(s)).model_dump() for s in saetze]}

    d, _, _ = lauf(settings, lektorat=umformulieren)
    assert any(x.startswith("Lektorat eingearbeitet: ") for x in d["hinweise"])
    assert not any("zu nah am Quelltext" in x for x in d["hinweise"])


def test_gekennzeichnetes_zitat_zaehlt_nicht_als_naehe():
    zitat = "Wir freuen uns sehr über jeden einzelnen Gast, der an diesem Tag zu uns nach Hamm kommt"
    quelle = f"Der Vorsitzende sagte: {zitat}. Danach begann das Programm."
    assert copydesk.naehe(f"Der Verein lädt ein. „{zitat}“, sagt der Vorsitzende.", quelle) == 0
    assert copydesk.naehe(f"{zitat}.", quelle) > 0.9
    doc = SourceDocument(doc_key="Q1", url=URL, publisher="x", quelle="x", art="volltext", titel="t", text=quelle)
    assert copydesk.nahe_saetze(f"<p>{zitat}. Der Eintritt zum Fest ist für alle Kinder unter zwölf Jahren frei.</p>", [doc]) == [f"{zitat}."]


def test_hinweise_zur_alten_fassung_verschwinden_nach_der_ueberarbeitung(settings):
    """Nach der Überarbeitung durch die zweite KI lief das Lektorat erneut und hängte seine Hinweise an die alten an."""
    def erster(user, system, req):
        t = fake_text(user, system, req)
        return {**t, "titel": "Sensationell: 77 Elefanten beim Lichterfest"}

    d, fake, _ = lauf(settings, text=[erster, fake_text])
    assert fake.rollen().count("text") == 2
    assert not any("Sensationell" in x or "sensationell" in x or "77" in x for x in d["hinweise"])


def test_berichtende_hinweise_sind_information():
    for x in ("C7 (unbestaetigt) bleibt aus dem Text: 500 Gäste", "Recherche: Claim verworfen – C9 ohne Quelle",
              "Faktencheck: Text nach Beanstandung einmal überarbeitet",
              "Zweite KI: Text nach Beanstandung einmal überarbeitet", "Lektorat eingearbeitet: 2 Stellen",
              "Nachrecherche Runde 1 von 2: 1 neue Quelle"):
        assert any(m.match(x) for m in autopilot.INFO_HINWEISE), x
    for x in ("C7 (widerspruch) bleibt aus dem Text: 500 Gäste", "Fehlt: Eintritt", "Lektorat (ton): „x“ → y",
              "Termin-Angaben fehlen: Ende", "Nicht im Text, weil nicht belegt: x"):
        assert not any(m.match(x) for m in autopilot.INFO_HINWEISE), x
