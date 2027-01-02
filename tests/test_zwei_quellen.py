"""Zwei Häuser melden dasselbe mit eigenen Worten (Fund der Nacht zum 02.01.2027).

Eine Aussage hatte nur eine wörtliche Fundstelle, und jede Quelle zählte nur, wenn genau diese Worte auch in ihr standen.
Zwei Zeitungen schreiben aber nie gleich: „zwei unabhängige Quellen“ war außer bei Agenturtext unerreichbar.
"""

import pytest

from news_radar.agents import factcheck
from news_radar.store import Store
from news_radar.workflow import repo
from news_radar.workflow.models import Claim, Fundstelle, SourceDocument

WA = ("Die Stadt Hamm hat am Dienstag den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt. Platz ist dann für 400 "
      "Menschen. Die Arbeiten beginnen im März.")
WDR = "Grünes Licht für den Hindu-Tempel in Hamm: Der Rat stimmte dem Ausbau zu. Baustart ist im März."


def _doc(key, haus, text, **kw):
    return SourceDocument(doc_key=key, url=f"https://www.{haus}.de/x", publisher=haus.upper(), art="volltext", text=text, **kw)


DOCS = [_doc("Q1", "wa", WA), _doc("Q2", "wdr", WDR)]


def _claim(aussage="Die Stadt Hamm hat den Ausbau des Tempels genehmigt.", stelle="den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt",
           weitere=(("Q2", "Der Rat stimmte dem Ausbau zu"),), quellen=("Q1", "Q2")):
    return Claim(id="C1", aussage=aussage, art="was", kern=True, quellen=list(quellen), fundstelle=stelle, sicherheit=0.9,
                 weitere_fundstellen=[Fundstelle(quelle=q, stelle=s) for q, s in weitere])


def _gate(claim, docs=DOCS):
    return factcheck.gate({"typ": "news", "titel": "Tempel"}, docs, [claim], [])


def test_zwei_haeuser_mit_eigenen_worten_bestaetigen():
    assert _gate(_claim()).ok


@pytest.mark.parametrize("weitere", [
    (),                                                # die zweite Quelle nur behauptet
    (("Q2", "Der Rat lehnte den Ausbau nicht ab"),),   # steht so nicht im Dokument
    (("Q1", "Die Arbeiten beginnen im März"),),        # zweite Stelle aus demselben Haus
    (("Q9", "Der Rat stimmte dem Ausbau zu"),),        # Dokument gibt es nicht
])
def test_ohne_eigene_stelle_zaehlt_die_zweite_quelle_nicht(weitere):
    assert _gate(_claim(weitere=weitere)).claims[0].support == "einzelquelle"


def test_die_zahl_muss_auch_in_der_zweiten_quelle_stehen():
    c = _claim("Der Tempel in Hamm bekommt nach dem Ausbau Platz für 400 Menschen.", "Platz ist dann für 400 Menschen")
    assert _gate(c).claims[0].support == "einzelquelle"


# ---- Gegenprüfung vom 02.01.2027: Das zählte fälschlich als bestätigt ----

FEST_A = _doc("Q1", "waz", "Am Samstag feierte der Kulturverein in Hamm sein Jubiläum. Viele Gäste kamen in die Halle.")
FEST_B = _doc("Q2", "wdr", "In Hamm hat der Kulturverein am Samstag gefeiert. 500 Gäste waren in der Halle dabei. Es gab Reis und Curry.")
DPA = ("Hamm (dpa) - Der tamilische Kulturverein hat am Samstag in Hamm ein neues Haus eröffnet. Rund 300 Menschen kamen "
       "zur Feier, wie der Verein mitteilte.")


@pytest.mark.parametrize("aussage, stelle, zweite, docs", [
    ("500 Gäste kamen zum Fest.", "Viele Gäste kamen in die Halle", "500 Gäste waren in der Halle dabei", [FEST_A, FEST_B]),
    ("Die Stadt kündigt dem Verein die Halle.", "Viele Gäste kamen in die Halle", "Es gab Reis und Curry", [FEST_A, FEST_B]),
    ("Der Kulturverein feierte in Hamm.", "feierte der Kulturverein in Hamm", "feierte der Kulturverein am Samstag in Hamm",
     [FEST_A, _doc("Q2", "derwesten", "Wie die WAZ berichtet, feierte der Kulturverein am Samstag in Hamm.")]),
    ("Der Kulturverein hat ein neues Haus eröffnet.", "ein neues Haus eröffnet", "ein neues Haus eröffnet",
     [_doc("Q1", "waz", DPA), _doc("Q2", "rp-online", DPA)]),
    ("Der Kulturverein feierte am Samstag in Hamm.", "feierte der Kulturverein in Hamm", "Das Fest des Kulturvereins am Samstag in Hamm fiel aus",
     [FEST_A, _doc("Q2", "wdr", "Das Fest des Kulturvereins am Samstag in Hamm fiel aus, sagt die Stadt.")]),
], ids=["zahl_nur_in_einer", "stueck_passt_nicht", "beruft_sich", "dpa", "gegenteil"])
def test_keine_unabhaengige_zweite_quelle(aussage, stelle, zweite, docs):
    assert _gate(_claim(aussage, stelle, (("Q2", zweite),)), docs).claims[0].support == "einzelquelle"


@pytest.mark.parametrize("aussage,stelle,zweite,text", [
    ("Der Eintritt kostet 12 Euro.", "Der Eintritt kostet 12 Euro", "Der Eintritt kostet 15 Euro",
     "Der Eintritt kostet 15 Euro. Los geht es am 12. Januar."),
    ("Zum Fest kamen 500 Gäste.", "Zum Fest kamen 500 Gäste", "Die Miete beträgt 500 Euro im Monat",
     "Die Miete beträgt 500 Euro im Monat, sagt der Vermieter."),
    ("Der Kulturverein eröffnet eine Sprachschule.", "Der Kulturverein eröffnet im März eine Sprachschule",
     "Der Kulturverein feierte ausgelassen bis spät", "Der Kulturverein feierte ausgelassen bis spät in die Nacht, es gab Musik."),
])
def test_gleicher_name_oder_gleiche_zahl_ist_nicht_dieselbe_sache(aussage, stelle, zweite, text):
    """Gegenprüfung 02.01.2027, zweite Runde: ein gemeinsames Wort oder eine Zahl an anderer Stelle genügte."""
    docs = [_doc("Q1", "waz", f"{stelle}, schreibt der Verein."), _doc("Q2", "wdr", text)]
    assert not _gate(_claim(aussage, stelle, (("Q2", zweite),)), docs).ok


def test_dieselbe_menge_mit_anderem_wort_zaehlt():
    docs = [_doc("Q1", "waz", "Zum Fest kamen 500 Gäste aus der Region."), _doc("Q2", "wdr", "Rund 500 Besucher waren in der Halle.")]
    assert _gate(_claim("Zum Fest kamen 500 Gäste.", "Zum Fest kamen 500 Gäste", (("Q2", "Rund 500 Besucher waren"),)), docs).ok


def test_datum_ohne_jahr_beim_zweiten_haus_genuegt_ein_anderes_jahr_nicht():
    aussage, eins = "Priya Ragu tritt am 10. April 2027 in Berlin auf.", "Priya Ragu live am 10.04.2027 in Berlin"
    for text, ok in (("Die Sängerin Priya Ragu kommt am 10. April nach Berlin", True),
                     ("Die Sängerin Priya Ragu kam am 10. April 2025 nach Berlin", False)):
        docs = [_doc("Q1", "waz", f"{eins}."), _doc("Q2", "wdr", f"{text}.")]
        assert _gate(_claim(aussage, eins, (("Q2", text),)), docs).ok is ok, text


def test_glatte_tausender_mit_leerzeichen():
    assert factcheck.tausender("20 000 Gläubige, Halle 4 500 Gäste") == "20000 Gläubige, Halle 4 500 Gäste"


def test_eigene_worte_zaehlen_weiter():
    c = _claim("Der Kulturverein feierte am Samstag in Hamm.", "feierte der Kulturverein in Hamm",
               (("Q2", "In Hamm hat der Kulturverein am Samstag gefeiert"),))
    assert _gate(c, [FEST_A, FEST_B]).ok


def test_dasselbe_haus_zaehlt_weiter_nur_einmal():
    assert not _gate(_claim(), [DOCS[0], _doc("Q2", "wa", WDR)]).ok


def test_zitat_mit_auslassung_wird_auf_das_laengste_stueck_gekuerzt():
    docs = [_doc("Q1", "wa", WA, primaer=True)]
    c = _gate(_claim(stelle="Die Stadt Hamm hat […] den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt", weitere=(), quellen=("Q1",)), docs).claims[0]
    assert c.support == "bestaetigt" and c.fundstelle == "den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt"
    falsch = _claim(stelle="Die Stadt Köln hat … den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt", weitere=(), quellen=("Q1",))
    assert _gate(falsch, docs).claims[0].support != "bestaetigt"


def test_weitere_fundstellen_bleiben_gespeichert(tmp_path):
    store = Store(tmp_path / "r.sqlite")
    repo.claims_setzen(store, 1, [_claim()])
    assert repo.claims(store, 1)[0].weitere_fundstellen == [Fundstelle(quelle="Q2", stelle="Der Rat stimmte dem Ausbau zu")]


def test_ganze_kette_zwei_zeitungen_werden_ein_beitrag(tmp_path, monkeypatch):
    """Scan bis Entwurf: zweimal dieselbe Nachricht, jede Zeitung in eigenen Worten."""
    from test_redaktion import meldung

    from news_radar.config import load_settings
    from news_radar.workflow import orchestrator
    from news_radar.workflow.fake import FakeAnthropic

    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "NOTIFY_WEBHOOK_URL", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY",
                "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    wa, wdr = "https://www.wa.de/hamm/tempel", "https://www1.wdr.de/nachrichten/tempel-hamm"
    texte = {wa: WA + " Im Tempel treffen sich jedes Jahr Tamilinnen und Tamilen aus ganz Deutschland zum Fest im Sommer. " * 2,
             wdr: WDR + " Viele Familien aus Sri Lanka kommen regelmäßig zum Beten in das Gebäude im Gewerbegebiet. " * 2}

    def recherche(user, system, req):
        keys = {"wa": "", "wdr": ""}
        from news_radar.workflow.fake import block
        for d in block(user, "dokumente"):
            if d.get("art") == "volltext":
                keys["wdr" if "Grünes Licht" in d["text"] else "wa"] = d["doc_key"]
        a, b = keys["wa"], keys["wdr"]

        def c(nr, art, aussage, stelle, zweite):
            return {"id": f"C{nr}", "aussage": aussage, "art": art, "kern": True, "quellen": [a, b], "sicherheit": 0.9,
                    "fundstelle": stelle, "weitere_fundstellen": [{"quelle": b, "stelle": zweite}], "support": "offen"}
        return {"claims": [
            c(1, "was", "Der tamilische Tempel in Hamm darf ausbauen, das hat die Stadt genehmigt.", "den Ausbau des Sri-Kamadchi-Ampal-Tempels genehmigt",
              "Der Rat stimmte dem Ausbau zu"),
            c(2, "wann", "Die Arbeiten am Tempel in Hamm beginnen im März.", "Die Arbeiten beginnen im März", "Baustart ist im März"),
        ], "widersprueche": [], "fehlende_angaben": []}

    fake = FakeAnthropic({"recherche": recherche})
    with Store(s.db_path) as store:
        ctx = orchestrator.kontext(s, store, client=fake, fetch_text=lambda u: texte.get(u, ""), suche=lambda q: [])
        orchestrator.scan(ctx, [meldung("Tamilischer Tempel in Hamm darf ausbauen", "Tamilen in Hamm", url=wa, source="WA"),
                                meldung("Tamilischer Tempel in Hamm darf größer bauen", "Tamilen in Hamm", url=wdr, source="WDR")])
        orchestrator.abarbeiten(ctx)
        stories = store.db.execute("SELECT status, notiz FROM stories").fetchall()
        assert len(store.list_drafts("neu")) == 1, [tuple(r) for r in stories]
        assert fake.rollen().count("recherche") == 1
