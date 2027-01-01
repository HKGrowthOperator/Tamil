"""Slugs an der Wortgrenze (Befund 6a/6e c): echte, mitten im Wort gekürzte Fälle vom Testsystem."""

import json
from pathlib import Path

import pytest

from news_radar.wordpress import slugify

FAELLE = json.loads((Path(__file__).parent / "fixtures" / "slugs_testsystem.json").read_text(encoding="utf-8"))["faelle"]


@pytest.mark.parametrize("fall", FAELLE, ids=[f["alt"][-12:] for f in FAELLE])
def test_slug_endet_an_einer_wortgrenze(fall):
    neu = slugify(fall["titel"])
    voll = slugify(fall["titel"], 1000)
    assert len(neu) <= 70
    assert neu != fall["alt"]
    # nur ganze Wörter: der Slug ist ein Anfangsstück des vollen Slugs, das an einem Bindestrich endet
    assert voll.startswith(neu) and voll[len(neu)] == "-"
    assert len(neu) >= 60  # nicht unnötig kurz: nur das angeschnittene Wort fällt weg


def test_slug_beispiele():
    assert slugify(FAELLE[1]["titel"]) == "erstmals-in-deutschland-angekuendigt-yuvan-shankar-raja-in-der"
    assert slugify(FAELLE[3]["titel"]) == "thadam-2026-tamilische-networking-und-gala-nacht-am-13-dezember-in"


def test_kurzer_titel_bleibt_unveraendert():
    assert slugify("Küche: Dosa & Sambar für Groß und Klein!") == "kueche-dosa-sambar-fuer-gross-und-klein"
    genau = "a" * 30 + "-" + "b" * 39  # genau 70 Zeichen
    assert slugify(genau) == genau


def test_wortgrenze_genau_am_ende():
    titel = "x" * 35 + " " + "y" * 34 + " zusatz"  # die ersten 70 Zeichen enden mit einem ganzen Wort
    assert slugify(titel) == "x" * 35 + "-" + "y" * 34


def test_einzelnes_ueberlanges_wort():
    # ein Wort länger als die Grenze: hart kürzen (es gibt keine Wortgrenze), nie ein leerer Slug
    assert slugify("Donaudampfschifffahrtsgesellschaft" * 3) == ("donaudampfschifffahrtsgesellschaft" * 3)[:70]
    # ein kurzes Wort vor einem überlangen: nicht auf „tamil“ zusammenschrumpfen, sondern das lange Wort kürzen
    lang = "tamil-" + "z" * 100
    assert slugify(lang) == lang[:70]


def test_leer_und_sonderzeichen():
    assert slugify("!!!") == "beitrag"
    assert slugify("தமிழ்") == "beitrag"


def test_kuerzere_grenze_fuer_dateinamen():
    # orchestrator nutzt slugify(titel, 50) für Bilddateien: auch dort keine angeschnittenen Wörter
    s = slugify(FAELLE[2]["titel"], 50)
    assert len(s) <= 50 and slugify(FAELLE[2]["titel"], 1000).startswith(s + "-")


# ---- Werkzeug für alte Slugs: nur Trockenlauf (Liste alt → neu, Änderung nur mit 301) -----------------------------

from news_radar import slugs  # noqa: E402
from news_radar.config import load_settings  # noqa: E402
from news_radar.store import Store  # noqa: E402


@pytest.fixture
def store(tmp_path, monkeypatch):
    settings = load_settings()
    settings.data_dir = tmp_path
    s = Store(settings.db_path)
    yield s
    s.close()


def _veroeffentlicht(store, uid, titel, link, status="veroeffentlicht"):
    draft_id = store.insert_draft(dict(uid=uid, typ="artikel", titel=titel, teaser="T", inhalt_html="<p>x</p>",
                                       kategorie="news", original_json={}))
    store.db.execute("UPDATE drafts SET status = ?, wp_post_id = ?, wp_link = ? WHERE id = ?",
                     (status, 500 + draft_id, link, draft_id))
    store.db.commit()
    return draft_id


def test_alte_slugs_liste_alt_neu(store):
    basis = "https://tamil-web.example/"
    for i, f in enumerate(FAELLE):
        _veroeffentlicht(store, f"u{i}", f["titel"], basis + f["alt"] + "/")
    _veroeffentlicht(store, "kurz", "Kurzer Titel", basis + "kurzer-titel/")  # passt schon: nicht in der Liste
    # WordPress-Entwurf: Adresse ist der Bearbeiten-Link, der alte Slug kommt aus der alten Regel
    _veroeffentlicht(store, "wp", FAELLE[0]["titel"] + " (Entwurf)", "https://tamil-web.example/wp-admin/post.php?post=9"
                     "&action=edit", status="in_wordpress")
    vorher = [dict(r) for r in store.db.execute("SELECT * FROM drafts ORDER BY id")]
    liste = slugs.alte_slugs(store)
    assert [e["alt"] for e in liste[:4]] == [f["alt"] for f in FAELLE]
    assert [e["neu"] for e in liste[:4]] == [slugify(f["titel"]) for f in FAELLE]
    assert liste[4]["alt"] == FAELLE[0]["alt"] and liste[4]["neu"] == slugify(FAELLE[0]["titel"] + " (Entwurf)")
    assert len(liste) == 5 and all(e["wp_post_id"] for e in liste)
    assert [dict(r) for r in store.db.execute("SELECT * FROM drafts ORDER BY id")] == vorher  # nichts geändert


def test_cli_slugs_nur_trockenlauf(tmp_path, monkeypatch, capsys):
    from news_radar.__main__ import main

    monkeypatch.setenv("RADAR_DATA_DIR", str(tmp_path))
    settings = load_settings()
    with Store(settings.db_path) as s:
        _veroeffentlicht(s, "u", FAELLE[1]["titel"], "https://tamil-web.example/" + FAELLE[1]["alt"] + "/")
    assert main(["slugs"]) == 0
    out = capsys.readouterr().out
    assert FAELLE[1]["alt"] in out and slugify(FAELLE[1]["titel"]) in out
    assert "Trockenlauf" in out and "301" in out
    with pytest.raises(SystemExit):  # kein Schreibschalter
        main(["slugs", "--schreiben"])


def test_film_key_bleibt_hart_gekuerzt():
    """Der Filmschlüssel steckt in der uid der Kino-Beiträge und darf sich durch die Wortgrenzen-Kürzung nicht ändern."""
    import re

    from news_radar.kino_providers import clean_film_title, film_key
    titel = "Ein sehr langer Filmtitel mit vielen Woertern der ueber sechzig Zeichen hinaus geht"
    alt = re.sub(r"[^a-z0-9]+", "-", clean_film_title(titel).lower()).strip("-")[:60].rstrip("-")  # Regel vor 6a
    assert film_key(titel) == alt and len(alt) == 60
