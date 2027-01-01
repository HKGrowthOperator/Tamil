"""Heikle Themen gehen nie ohne Mensch online: Wortliste für Gate (sensibel), Autopilot (A3) und Symbolbilder."""

import pytest

from news_radar.agents.factcheck import sensibel_treffer


@pytest.mark.parametrize("text", [
    "Mullivaikkal-Marsch in Düsseldorf", "Gedenken an den Genozid", "Völkermord an Tamilen", "Maaveerar Naal in Dortmund",
    "முள்ளிவாய்க்காலில் நினைவேந்தல்", "Messerangriff in Hamm", "Mann in Hamm niedergestochen", "Leiche in Dortmund gefunden",
    "Tamilen demonstrieren vor der UNO", "LTTE-Fahne gezeigt", "Familie muss ausreisen", "Mutmaßlicher Täter in U-Haft",
    "Hausdurchsuchung bei Verein", "Betrug mit Spendengeldern", "Vorwürfe gegen Tempelvorstand", "Kind vermisst in Zürich",
    "Junge ertrinkt im See", "Brand im Tempel Hamm", "Häusliche Gewalt: Beratung für Tamilinnen", "Rassismus an Schulen",
    "Zwangsheirat", "Geflüchtete aus Sri Lanka", "Wegweisungen nach Sri Lanka", "Bundesrat empfängt Delegation",
    "Nationalrätin mit tamilischen Wurzeln", "Präsident Dissanayake in Berlin",
    "Das Landgericht entscheidet", "Er steht vor Gericht", "Beschluss des Bundesverwaltungsgerichts",
])
def test_heikel_wird_erkannt(text):
    assert sensibel_treffer(text)


@pytest.mark.parametrize("text", [  # Probe vom 01.01.2027: diese Titel gingen an der Liste vorbei
    "Mann aus Sri Lanka stirbt nach Streit in Hamm", "Tamilische Familie muss Deutschland verlassen",
    "Ladenbesitzer aus Jaffna in Dortmund überfallen", "Tamilischer Arzt verliert Zulassung",
    "Abschied von Lehrerin der Tamilschule in Bonn", "Tamilischer Kandidat für den Stadtrat in Winterthur",
    "Neues Mittel gegen Diabetes bei Südasiaten", "Großeinsatz am Hindu-Tempel in Berlin",
    "Tamilischer Schüler gemobbt: Eltern klagen an", "Tamil Eelam: Verein sammelt Spenden", "Masernfälle nach Tempelfest",
    "Lebensmittelvergiftung nach Hochzeit in Stuttgart", "Zoll stellt Goldschmuck bei tamilischem Händler sicher",
    "Kirche und Tempel streiten um Lärm", "Sri Lankas Präsident besucht Berlin", "Obdachloser Tamile erfroren",
    "Babyleiche in Wuppertal gefunden", "Rückruf: Gewürzpulver aus Indien mit Salmonellen",
    "Tamilischer Busfahrer bewusstlos geschlagen", "Einbruch im Tempel: Götterstatuen gestohlen", "Tsunami-Gedenken in Köln",
    "Schauspieler Vijay nach Gedränge in der Kritik", "Junge (9) fällt beim Tempelfest vom Wagen",
    "Mann beim Kavadi zusammengebrochen", "Erdrutsch in Sri Lanka", "Fahrer flüchtet nach Zusammenstoß",
])
def test_neue_themen_in_der_liste(text):
    assert sensibel_treffer(text)


@pytest.mark.parametrize("text", [  # Gegenprüfung vom 02.01.2027: 21 von 26 neuen Titeln gingen an der Liste vorbei
    "Tamilischer Rentner leblos in Wohnung entdeckt", "Tamilische Studentin seit Dienstag verschwunden",
    "Fahrgast beleidigt Tamilin in der S-Bahn", "Sri Lanka: Massengrab in Chemmani geöffnet", "Tamilischer Lehrer suspendiert",
    "Familie aus Jaffna bekommt Bescheid: Ausreise bis März", "Hygienemängel: Stadt schließt Restaurant in Essen",
    "Junge tamilische Mutter spricht über ihre Krebserkrankung", "Zwölfjähriger ertrank im Baggersee",
    "Gasexplosion in Mehrfamilienhaus", "Tamilischer Taxifahrer angefahren", "Jugendamt nimmt tamilische Kinder in Obhut",
    "Kinderarbeit bei Gewürzhändler vermutet", "Ausgebeutet in der Küche", "Kastendenken in der Diaspora",
    "Priester schwer verletzt", "Referendum über unabhängigen Staat",
])
def test_titel_der_gegenpruefung(text):
    assert sensibel_treffer(text)


def test_filmhandlung_ist_kein_verbrechen():
    handlung = "Ein Koch jagt einen Drogenboss und klärt den Mord an seinem Bruder auf"
    assert sensibel_treffer(handlung) and sensibel_treffer(handlung, "news")
    assert sensibel_treffer(handlung, "kino") == ""
    assert sensibel_treffer("Schauspieler nach Drogenfund festgenommen", "kino")


@pytest.mark.parametrize("text", [
    "Pongal-Fest in Köln mit Tanz und Musik", "Kavadi-Prozession in Hamm", "Tempelfest mit Wagenumzug",
    "Jana Nayagan startet im Kino", "Junge Tamilen gewinnen Pokal", "Neues Restaurant mit südindischen Gerichten",
    "Der Präsident des Vereins begrüßte die Gäste", "Die Bürgermeisterin sprach ein Grußwort",
    "Der Stadtrat unterstützt das Fest", "Ein Mordsspaß für Kinder", "Der Tempel ist eine Zuflucht",
    "Brandneuer Film", "Ein Reisgericht für sechs Personen",
    "Der Streit ums beste Biryani", "Kandidatin bei The Voice singt auf Tamil", "Trauung im Tempel",
    "Der Preis fällt von 20 auf 10 Euro", "Abschiedskonzert von Ilaiyaraaja", "Der Gewinner fällt auf",
    "Alkoholfreie Drinks zur tamilischen Hochzeit", "Bombenstimmung beim Tamil Street Festival",
])
def test_harmloses_bleibt_frei(text):
    assert sensibel_treffer(text) == ""


def test_kandidaturen_und_wahlen_vor_ort_sind_heikel_vereinswahlen_nicht():
    from news_radar.agents.factcheck import sensibel_treffer as treffer

    for text in ("Zürcher Tamilin kandidiert für den Kantonsrat", "Tamile in den Stadtrat gewählt", "Kandidatin zur Kommunalwahl",
                 "Neue Großrätin mit tamilischen Wurzeln", "Oberbürgermeisterwahl: Tamile tritt an"):
        assert treffer(text), text
    for text in ("Priya Nathan zur Vorsitzenden des Tamilvereins gewählt", "Oberbürgermeister gratuliert zum Tempelfest",
                 "Der Stadtrat besucht die Tamilschule", "Große Auswahl an Gewürzen", "Gemeinderat vergibt Integrationspreis"):
        assert not treffer(text), text
