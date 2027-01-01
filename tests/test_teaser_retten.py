"""Ein ungedeckter Anreißer kostet keinen fertigen Beitrag; Suchmaschinen-Text nennt nur, was im Beitrag steht."""
from news_radar.agents import pruefer
from news_radar.agents.factcheck import SatzUrteil

FELDER = {"titel": "Tempelfest in Hamm", "teaser": "Zehntausende Gäste werden erwartet. Ein Fest für alle Sinne.",
          "inhalt_html": "<h2>Das Fest am Kanal in der Stadt Hamm</h2><p>Der Tempel in Hamm feiert am 7. Juni sein Jahresfest. "
                         "Die Prozession beginnt um 11 Uhr vor dem Tempel.</p><p class=\"quelle\">Quelle: Tempel</p>"}


def _u(satz, urteil="gedeckt", kern=False):
    return SatzUrteil(nr=0, satz=satz, urteil=urteil, claim_ids=[], fundstelle="", kern=kern)


def _urteile(schlecht):
    return [_u(s, "ungedeckt" if s in schlecht else "gedeckt", kern=True) for s in pruefer.saetze_des_entwurfs(FELDER)]


def _retten(*schlecht):
    u = _urteile(schlecht)
    return pruefer.teaser_retten(FELDER, u, [x for x in u if x.urteil != "gedeckt"])


def test_nur_der_teaser_ist_ungedeckt():
    a, b = pruefer.saetze_des_entwurfs({"teaser": FELDER["teaser"]})
    assert _retten(a, b) == "Die Prozession beginnt um 11 Uhr vor dem Tempel."  # geprüfter Satz, nicht der erste
    assert _retten(a) == "Die Prozession beginnt um 11 Uhr vor dem Tempel."  # der Rest wäre zu kurz
    assert pruefer.teaser_retten({**FELDER, "teaser": a + " " + "Der Tempel in Hamm lädt alle Familien zum Fest ein."},
                                 [_u(a, "ungedeckt"), _u("Der Tempel in Hamm lädt alle Familien zum Fest ein.")],
                                 [_u(a, "ungedeckt")]) == "Der Tempel in Hamm lädt alle Familien zum Fest ein."


def test_titel_oder_text_ungedeckt_rettet_nichts():
    teaser = pruefer.saetze_des_entwurfs({"teaser": FELDER["teaser"]})
    assert _retten() is None
    assert _retten("Tempelfest in Hamm", *teaser) is None
    assert _retten("Der Tempel in Hamm feiert am 7. Juni sein Jahresfest.", *teaser) is None
    u = [_u(teaser[0], "ungedeckt")]  # kein anderer Satz ist gedeckt
    assert pruefer.teaser_retten(FELDER, u, u) is None


def test_suchmaschinen_text_nennt_nur_geprueftes():
    gut = {**FELDER, "seo_titel": "Hamm: Tempelfest am 7. Juni", "meta_beschreibung": "Jahresfest in Hamm am 7. Juni um 11 Uhr."}
    assert pruefer.vorschau_sichern(gut) == gut
    neu = pruefer.vorschau_sichern({**gut, "seo_titel": "Tempelfest in Hamm mit 20.000 Gästen",
                                    "meta_beschreibung": "Mit Ministerpräsident Wüst: Jahresfest in Hamm."})
    assert neu["seo_titel"] == FELDER["titel"] and neu["meta_beschreibung"] == FELDER["teaser"]
