"""Schlagwörter vorschlagen (includes/schlagwoerter.php): nur Vorhandenes, das im Beitrag steht; Altbestand ergänzen."""

import json
import re

import pytest
import requests


@pytest.fixture
def probe(wp_cli):
    """Zwei Schlagwörter an einem Beitrag und ein zweiter Beitrag ohne Schlagwort, in dem sie vorkommen."""
    r = json.loads(wp_cli("""$t = array_map( static fn( $n ) => wp_insert_term( $n, 'post_tag' )['term_id'], array( 'Probeperson', 'Probestadt Süd' ) );
        $a = wp_insert_post( array( 'post_title' => 'Testfall Schlagwort A', 'post_content' => 'x', 'post_status' => 'publish' ) );
        wp_set_post_terms( $a, $t, 'post_tag' );
        $b = wp_insert_post( array( 'post_title' => 'Testfall: Probepersons Auftritt', 'post_content' => '<p>In Probestadt  Süd.</p>', 'post_status' => 'publish' ) );
        echo wp_json_encode( array( 't' => $t, 'a' => $a, 'b' => $b ) );"""))
    yield r
    wp_cli(f"wp_delete_post( {r['a']}, true ); wp_delete_post( {r['b']}, true ); foreach ( {json.dumps(r['t'])} as $t ) {{ wp_delete_term( $t, 'post_tag' ); }}")


@pytest.mark.parametrize(("titel", "text", "erwartet"), [
    ("Probepersons Auftritt", "In Probestadt Süd.", [("Probeperson", True), ("Probestadt Süd", False)]),
    ("Ohne", "Probepersonal und probeperson", []),
    ("Ohne", "Probeperson und noch einmal Probeperson.", [("Probeperson", True)]),
    ("Ohne", "Probeperson Meier trifft Probeperson Müller.", [("Probeperson", False)]),  # andere Leute mit demselben Vornamen
])
def test_vorschlaege(wp_cli, probe, titel, text, erwartet):
    r = json.loads(wp_cli(f"echo wp_json_encode( tamil_site_schlagwort_vorschlaege( '{titel}', '<p>{text}</p>' ) );"))
    assert [(v["name"], v["sicher"]) for v in r if v["name"].startswith("Probe")] == erwartet


def test_rest_ohne_schon_vergebene_und_nur_mit_recht(wp, wp_admin, probe):
    url = f"{wp.url}/wp-json/tamil-site/v1/schlagwoerter/{probe['b']}"
    daten = {"titel": "Probeperson in Probestadt Süd", "inhalt": "", "tags": [probe["t"][0]]}
    assert requests.post(url, json=daten, timeout=30).status_code == 401
    assert [v["name"] for v in requests.post(url, json=daten, auth=wp_admin, timeout=30).json()] == ["Probestadt Süd"]


def test_altbestand_ergaenzen(wp, wp_sitzung, wp_cli, probe):
    seite = wp_sitzung.get(wp.url + "/wp-admin/edit.php?page=tamil-schlagwoerter", timeout=60).text
    zeile = re.search(r"<tr>(?:(?!</tr>).)*Probepersons Auftritt.*?</tr>", seite, re.S)[0]
    assert len(re.findall(r"checked='checked'", zeile)) == 1 and "Probestadt Süd" in zeile
    nonce = re.search(r'name="_wpnonce" value="(\w+)"', seite)[1]
    daten = {"action": "tamil_site_schlagwoerter", f"wahl[{probe['b']}][]": [str(probe["t"][0]), "99999999"]}
    ziel = wp.url + "/wp-admin/admin-post.php"
    assert wp_sitzung.post(ziel, data=daten | {"_wpnonce": "falsch"}, timeout=30).status_code == 403
    assert "1 Beitrag ergänzt." in wp_sitzung.post(ziel, data=daten | {"_wpnonce": nonce}, timeout=60).text
    assert json.loads(wp_cli(f"echo wp_json_encode( wp_get_post_tags( {probe['b']}, array( 'fields' => 'names' ) ) );")) == ["Probeperson"]
