"""E-Mail-Adressen werden nie still verändert, Listen statt Text stören kein Formular, zu Langes wird benannt."""
import json
import re
from pathlib import Path

import pytest
import requests

from tests.wp import test_einsendungen as te
from tests.wp import test_verzeichnis as tv

seite = te.seite
verzeichnis = tv.seite


@pytest.mark.parametrize("mail", ["müller@web.de", "anna@gmx.de, bert@gmx.de"])
def test_falsche_adresse_bleibt_stehen_und_wird_benannt(wp, wp_cli, seite, verzeichnis, mail):
    vorher = te._anzahl(wp_cli), tv._anzahl(wp_cli)
    r = te.absenden(wp, wp_cli, seite, "kontakt", {"nachricht": "Hallo", "email": mail})
    block = te._formular(r.text, "kontakt")
    assert "gültige E-Mail-Adresse" in block and f'value="{mail}"' in block
    r = tv.absenden(wp_cli, verzeichnis, tv._verein("adr"), einsender={**tv.EINSENDER, "vz_einsender_email": mail})
    assert "gültige E-Mail-Adresse für Rückfragen" in r.text and f'value="{mail}"' in r.text
    assert (te._anzahl(wp_cli), tv._anzahl(wp_cli)) == vorher


def test_verzeichnis_listen_und_zu_langes(wp, wp_cli, verzeichnis):
    vorher = tv._anzahl(wp_cli)
    r = tv.absenden(wp_cli, verzeichnis, tv._verein("liste"), einsender={**tv.EINSENDER, "vz_einsender_email": ""}, extra={"vz_einsender_email[]": "x"})
    assert r.status_code == 200 and "gültige E-Mail-Adresse für Rückfragen" in r.text
    r = tv.absenden(wp_cli, verzeichnis, tv._verein("falle"), extra={"vz_webseite[]": "x"})
    assert r.status_code == 200 and "nicht angenommen" in r.text
    r = tv.absenden(wp_cli, verzeichnis, tv._verein("lang"), einsender={**tv.EINSENDER, "vz_einsender_name": "x" * 201}, extra={"vz_anmerkung": "y" * 601})
    assert "Höchstens 200 Zeichen." in r.text and "Höchstens 600 Zeichen." in r.text and "später noch einmal" not in r.text
    assert tv._anzahl(wp_cli) == vorher


def test_strasse_nur_wenn_eine_genannt_ist(wp_cli):
    orte = ["Bürgerhaus, Essen", "Messe, Halle 5, Dortmund", "Bürgerhaus, Steeler Str. 12, 45127 Essen", "Straße des 17. Juni 135, Berlin",
            "Langstrasse 4a-6, 8004 Zürich", "45127 Essen", "Ort wird noch bekannt gegeben"]
    r = json.loads(wp_cli(f"echo wp_json_encode( array_map( 'tamil_ort_strasse', json_decode( '{json.dumps(orte)}' ) ) );"))
    assert r == ["", "", "Steeler Str. 12", "Straße des 17. Juni 135", "Langstrasse 4a-6", "", ""]


def test_suche_schlaegt_nicht_dasselbe_vor(wp, wp_cli):
    assert json.loads(wp_cli("echo wp_json_encode( array_map( 'tamil_site_suche_vorschlag', array( 'deepavali 2027', 'Deepavali', '2093' ) ) );")) == ["", "", ""]
    assert "Meint ihr" not in requests.get(wp.url + "/", params={"s": "deepavali 2027"}, timeout=30).text


def test_druck_zeigt_auch_was_niemand_gescrollt_hat():
    css = (Path(__file__).resolve().parents[2] / "wordpress/themes/tamil/assets/css/theme.css").read_text()
    vor = css[:css.index('.bewegt [data-art~="steigen"]:not(.da)')]
    assert re.findall(r"^@media[^{]*", vor, re.M)[-1].startswith("@media screen and")


def test_beispielnummer_wird_nie_verlinkt(wp_cli):
    r = wp_cli("""foreach ( array( '+49 170 123 4567', '+49 69 90000000' ) as $n ) {
        $f = static fn() => $n; add_filter( 'theme_mod_tamil_whatsapp', $f ); echo '[' . tamil_whatsapp_link() . ']'; remove_filter( 'theme_mod_tamil_whatsapp', $f ); }""")
    assert r.strip() == "[][https://wa.me/496990000000]"
