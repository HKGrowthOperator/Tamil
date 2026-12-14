"""Kanalgerechte Post-Pakete (Wunsch von Luis, 14.12.2026): je Kanal ein eigenes Bild und ein eigener Text.

Instagram: Feed 1080 × 1350, Text mit „Link in der Bio“. Facebook: Querbild 1200 × 630 und Text mit anklickbarem
Link – automatisch aber nur, wenn das Regelwerk es sagt (`facebook_bild`, `facebook_text`); der Standard ist das
Verhalten von Fassung 1 (dasselbe Bild, derselbe Text wie Instagram). WhatsApp: Kanalbild 1080 × 1080, kurzer Text
mit WhatsApp-Formatierung; hinaus geht er nur von Hand (`PaketTransport`). Kein Netz: Fake-WordPress, FakeMeta.
"""

import json
from datetime import timedelta

import pytest

from news_radar.social import regelwerk

from test_social import START, kbs_freigabe, zeilen  # noqa: F401 – Fixtures und Hilfen wie im Social-Test
from test_social import settings, store  # noqa: F401


# ---- Regelwerk: Schlüssel facebook_bild und facebook_text ------------------------------------------

def test_fassung_1_kennt_die_schluessel_nicht_standard_ist_ihr_verhalten(store):
    rw = regelwerk.aktuell(store)
    assert rw.fassung == "1" and (rw.facebook_bild, rw.facebook_text) == ("feed", "gleich")
    assert "facebook_bild" not in regelwerk.DATEI.read_text(encoding="utf-8")  # Fassung 1 bleibt, wie sie ist
    assert regelwerk.freigegeben(rw)  # die Freigabe von Fassung 1 gilt weiter


def test_schluessel_aendern_ergibt_neue_fassung_ohne_freigabe(store):
    neu = regelwerk.speichern(store, {"facebook_bild": "quer", "facebook_text": "eigen"}, wer="anna")
    assert neu.fassung == "2" and (neu.facebook_bild, neu.facebook_text) == ("quer", "eigen")
    assert not regelwerk.freigegeben(neu)
    gespeichert = json.loads(store.db.execute("SELECT inhalt FROM social_regelwerk WHERE fassung = 2").fetchone()[0])
    assert gespeichert["facebook_bild"] == "quer" and gespeichert["facebook_text"] == "eigen"
    with pytest.raises(ValueError):
        regelwerk.speichern(store, {"facebook_bild": "breit"}, wer="anna")
    with pytest.raises(ValueError):  # derselbe Wert ist keine Änderung
        regelwerk.speichern(store, {"facebook_bild": "quer"}, wer="anna")


def test_aeltere_gespeicherte_fassung_ohne_schluessel_liest_den_standard(store):
    inhalt = regelwerk.aktuell(store).inhalt()
    for k in ("facebook_bild", "facebook_text"):
        inhalt.pop(k)
    store._write("INSERT INTO social_regelwerk (fassung, inhalt, erstellt, von) VALUES (2, ?, '2026-12-01', 'anna')",
                 (json.dumps(inhalt),))
    rw = regelwerk.aktuell(store)
    assert rw.fassung == "2" and (rw.facebook_bild, rw.facebook_text) == ("feed", "gleich")
