"""Kinoliste von Hand (includes/kinoliste.php): Zeilen lesen, speichern, im Artikel zeigen."""

import json
import re

import pytest
import requests


def _lesen(wp_cli, text: str) -> dict:
    return json.loads(wp_cli(f"echo wp_json_encode( tamil_site_kino_lesen( json_decode( '{json.dumps(text, ensure_ascii=False)}' ) ) );"))


@pytest.mark.parametrize(("zeile", "erwartet"), [
    ("Zürich | Corso | Do 7.1.2027 20:00, 9.1.2027 17 Uhr und 20:30 | https://example.org/t",
     {"kino": "Corso", "stadt": "Zürich", "land": "CH", "termine": ["2027-01-07 20:00", "2027-01-09 17:00", "2027-01-09 20:30"], "url": "https://example.org/t"}),
    ("Hamm|Cineplex|7.1.2027-13.1.2027", {"kino": "Cineplex", "stadt": "Hamm", "land": "DE", "von": "2027-01-07", "bis": "2027-01-13"}),
    ("Baden (CH) | Trafo | ab 7.1.2027", {"kino": "Trafo", "stadt": "Baden", "land": "CH", "von": "2027-01-07"}),
    ("Essen\tLichtburg\t2027-01-08 19.30 Uhr", {"kino": "Lichtburg", "stadt": "Essen", "land": "DE", "termine": ["2027-01-08 19:30"]}),
])
def test_zeile_lesen_und_wieder_schreiben(wp_cli, zeile, erwartet):
    r = _lesen(wp_cli, zeile)
    assert r == {"kinos": [erwartet], "offen": []}
    noch = wp_cli(f"echo tamil_site_kino_schreiben( json_decode( '{json.dumps(r, ensure_ascii=False)}', true ) );").strip()
    assert _lesen(wp_cli, noch)["kinos"] == [erwartet]


@pytest.mark.parametrize("zeile", ["kaputt", "Wien | Gartenbau", "Wien | Gartenbau | 31.2.2027 20:00", "Wien | Gartenbau | bald", "Hamm | Cineplex | 13.1.2027–7.1.2027", "Wien | Gartenbau | 7.1. 20, 9.1. 17"])
def test_unlesbare_zeile_bleibt_erhalten(wp_cli, zeile):
    assert _lesen(wp_cli, zeile) == {"kinos": [], "offen": [zeile]}


def test_jahr_ergaenzen(wp_cli):
    """Ohne Jahr: gestern bleibt gestern, morgen wird morgen (auch über den Jahreswechsel)."""
    r = json.loads(wp_cli("$a = array(); foreach ( array( '-20 days', '+20 days' ) as $v ) { $d = current_datetime()->modify( $v );"
                          " $a[] = tamil_site_kino_tag( $d->format( 'j' ), $d->format( 'n' ), '' ) === $d->format( 'Y-m-d' ); } echo wp_json_encode( $a );"))
    assert r == [True, True]


@pytest.fixture
def beitrag(wp_cli):
    pid = int(wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Kinoliste', 'post_content' => '<p>Text.</p>', 'post_status' => 'publish' ) );"))
    yield pid
    wp_cli(f"wp_delete_post( {pid}, true );")


def _speichern(wp_cli, pid: int, **feld) -> None:
    wp_cli(f"tamil_site_kino_speichern( {pid}, json_decode( '{json.dumps(feld, ensure_ascii=False)}', true ) );")


def test_speichern_zeigen_und_radar_nicht_ueberschreiben(wp_cli, beitrag):
    morgen, gestern = (wp_cli(f"echo current_datetime()->modify( '{v}' )->format( 'j.n.Y' );").strip() for v in ("+1 day", "-1 day"))
    _speichern(wp_cli, beitrag, film="Probefilm", zeilen=f"Hamm | Cineplex | {gestern} 20:00, {morgen} 20:15\nkaputt", vorher="")
    html = requests.get(wp_cli(f"echo get_permalink( {beitrag} );").strip(), timeout=30).text
    tafel = re.search(r'<section class="kino-orte".*?</section>', html, re.S).group(0)
    assert "20:15" in tafel and "20:00" not in tafel  # vergangene Vorstellungen fallen weg
    assert "class=\"ad " not in tafel  # Werbung steht nicht mitten in der Tabelle
    feld = wp_cli(f"echo tamil_site_kino_feldtext( {beitrag} );").strip()
    assert feld.endswith("\nkaputt") and "Hamm | Cineplex" in feld
    # Der Radar schreibt inzwischen, im Editor wurde nichts geändert: seine Liste bleibt
    wp_cli(f"update_post_meta( {beitrag}, 'kino_fakten', '{{\"film\":\"Radar\",\"woche\":\"2030-W01\",\"kinos\":[]}}' );")
    _speichern(wp_cli, beitrag, film="", zeilen=feld, vorher=feld)
    assert json.loads(wp_cli(f"echo get_post_meta( {beitrag}, 'kino_fakten', true );"))["woche"] == "2030-W01"
    _speichern(wp_cli, beitrag, film="x", zeilen="", vorher=feld)
    assert wp_cli(f"echo get_post_meta( {beitrag}, 'kino_fakten', true ) . get_post_meta( {beitrag}, '_tamil_site_kino_offen', true );").strip() == ""


def test_vorschau_nur_mit_recht(wp, wp_admin, beitrag):
    url = f"{wp.url}/wp-json/tamil-site/v1/kinoliste/{beitrag}"
    daten = {"zeilen": "Hamm | Cineplex | 7.1.2027 20:00\nkaputt"}
    assert requests.post(url, json=daten, timeout=30).status_code == 401
    r = requests.post(url, json=daten, auth=wp_admin, timeout=30).json()
    assert r == {"text": "1 Spielort gelesen, letzter Termin 7.1.2027", "offen": ["kaputt"]}
