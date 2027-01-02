"""Zusammengehöriges in Überschriften bricht nicht um (Theme, tamil_zusammen())."""

import json


def test_tag_und_monat_bleiben_zusammen(wp_cli):
    faelle = {
        "kommt am 25. Oktober zurück": "kommt am 25.~Oktober zurück",
        "Ab 18 Uhr für 200 Euro": "Ab 18~Uhr für 200~Euro",
        "Im Jahr 2026. Januar folgt": "Im Jahr 2026. Januar folgt",
        "Jailer 2 im Kino": "Jailer 2 im Kino",
        "Platz 3. Oktoberfest": "Platz 3.~Oktoberfest",
    }
    raus = json.loads(wp_cli(f"echo wp_json_encode( array_map( 'tamil_zusammen', json_decode( '{json.dumps(list(faelle))}' ) ) );"))
    assert [t.replace("\u00a0", "~") for t in raus] == list(faelle.values())
