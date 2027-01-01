"""Ältere Beiträge zum Verlinken vorschlagen (includes/verweise.php)."""

import json

import pytest
import requests


@pytest.fixture
def probe(wp_cli):
    r = json.loads(wp_cli("""$t = wp_insert_term( 'Probesängerin', 'post_tag' )['term_id'];
        $neu = static function ( string $titel, array $tags, array $meta = array() ): int {
            $id = wp_insert_post( array( 'post_title' => $titel, 'post_content' => '<p>x</p>', 'post_status' => 'publish', 'post_date' => '2026-01-05 10:00:00', 'meta_input' => $meta ) );
            wp_set_post_terms( $id, $tags, 'post_tag' );
            return $id;
        };
        echo wp_json_encode( array( 't' => $t, 'ids' => array(
            'thema'   => $neu( 'Testfall: Probesängerin auf Tournee', array( $t ) ),
            'termin'  => $neu( 'Testfall: Probesängerin in Bonn', array( $t ), array( 'event_datum' => '2026-01-09' ) ),
            'zufall'  => $neu( 'Testfall: Querkopfwort allein', array() ),
            'beitrag' => $neu( 'Probesängerin und das Querkopfwort', array( $t ) ),
        ) ) );"""))
    yield r
    wp_cli(f"foreach ( {json.dumps(list(r['ids'].values()))} as $i ) {{ wp_delete_post( $i, true ); }} wp_delete_term( {r['t']}, 'post_tag' );")


def test_nur_thema_nichts_vergangenes_nichts_schon_verlinktes(wp, wp_admin, wp_cli, probe):
    ids = probe["ids"]
    url = f"{wp.url}/wp-json/tamil-site/v1/verweise/{ids['beitrag']}"
    daten = {"titel": "Probesängerin und das Querkopfwort", "inhalt": "<p>Text</p>", "tags": [probe["t"]]}
    assert requests.post(url, json=daten, timeout=30).status_code == 401
    r = requests.post(url, json=daten, auth=wp_admin, timeout=30).json()
    # Ein einzelnes gemeinsames Wort der Überschrift ohne Schlagwort („zufall“) reicht nicht, der Termin ist vorbei.
    assert [v["id"] for v in r] == [ids["thema"]]
    assert r[0]["wort"] == "probesangeri"  # Wortstamm
    daten["inhalt"] = f'<p><a href="{r[0]["url"]}">schon da</a></p>'
    assert requests.post(url, json=daten, auth=wp_admin, timeout=30).json() == []


def test_ohne_eigenes_thema_kein_vorschlag(wp_cli):
    assert json.loads(wp_cli("echo wp_json_encode( tamil_site_verweise( 'Tamilen in Deutschland und der Schweiz', '' ) );")) == []
