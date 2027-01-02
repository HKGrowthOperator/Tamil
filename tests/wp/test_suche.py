"""Suche auf der Website: Suchindex (wordpress/plugins/tamil-site/includes/suche.php) und Suchseite des Themes."""

import html
import json
import re

import pytest

pytestmark = pytest.mark.usefixtures("beitraege")


@pytest.fixture
def beitraege(wp_cli):
    """Drei Beiträge mit Kunstwörtern; Ort und Schlagwort kommen wie beim Radar erst nach dem Beitrag."""
    ids = json.loads(
        wp_cli("""$a = wp_insert_post( array( 'post_title' => 'Qxörbel-Konzerte am See', 'post_content' => '<p>Ein Abend.</p>',
            'post_status' => 'publish', 'post_date' => '2026-01-01 10:00:00' ) );
        update_post_meta( $a, 'ort', 'Qzürlingen' );
        $b = wp_insert_post( array( 'post_title' => 'Ganz anderes Thema', 'post_content' => '<p>Nur im Text: <b>Qxoerbel</b>-Konzert.</p>',
            'post_status' => 'publish', 'post_date' => '2026-06-01 10:00:00' ) );
        $c = wp_insert_post( array( 'post_title' => 'Qxörbel geheim', 'post_content' => 'Qwertzgeheim', 'post_status' => 'draft' ) );
        echo wp_json_encode( array( $a, $b, $c ) );""")
    )
    yield ids
    wp_cli("foreach ( array( %s ) as $id ) { wp_delete_post( $id, true ); }" % ",".join(map(str, ids)))


def _ids(wp_cli, anfrage: str) -> list[int]:
    return json.loads(
        wp_cli(f"echo wp_json_encode( tamil_site_suche_ids( tamil_site_suche_woerter( {json.dumps(anfrage, ensure_ascii=False)} ) ) );")
    )


def _seite(wp, anfrage: str) -> str:
    r = wp.get("/", params={"s": anfrage})
    assert r.status_code == 200
    return html.unescape(r.text)


@pytest.mark.parametrize("anfrage", ["Qxörbel", "qxoerbel", "QXORBEL", "qxörbel konzert", "das Qxörbel-Konzert"])
def test_schreibweisen_finden_dasselbe_titel_vor_text(wp_cli, beitraege, anfrage):
    a, b, _ = beitraege
    assert _ids(wp_cli, anfrage) == [a, b]  # Treffer in der Überschrift zuerst, obwohl älter


@pytest.mark.parametrize("anfrage", ["Qzürlingen", "qzuerlingen"])
def test_ort_wird_gefunden(wp_cli, beitraege, anfrage):
    assert _ids(wp_cli, anfrage) == [beitraege[0]]


def test_entwurf_und_zurueckgezogener_beitrag_fehlen(wp_cli, beitraege):
    a, b, c = beitraege
    assert _ids(wp_cli, "Qwertzgeheim") == []
    wp_cli(f"wp_update_post( array( 'ID' => {a}, 'post_status' => 'draft' ) );")
    assert _ids(wp_cli, "qxörbel") == [b]
    wp_cli(f"wp_update_post( array( 'ID' => {c}, 'post_status' => 'publish' ) );")
    assert c in _ids(wp_cli, "qxörbel")


def test_passwortbeitrag_verraet_inhalt_nicht(wp_cli, beitraege):
    b = beitraege[1]
    wp_cli(f"wp_update_post( array( 'ID' => {b}, 'post_password' => 'x' ) );")
    assert b not in _ids(wp_cli, "qxörbel")


def test_fehlende_zeilen_holt_die_suche_nach(wp, wp_cli, beitraege):
    wp_cli("global $wpdb; $wpdb->query( 'DELETE FROM ' . tamil_site_suche_tabelle() );")
    assert "2 Beiträge zu „qxoerbel“" in _seite(wp, "qxoerbel")
    offen = wp_cli(
        "global $wpdb; echo (int) $wpdb->get_var( 'SELECT COUNT(*) FROM ' . tamil_site_suche_tabelle() ) - (int) wp_count_posts()->publish;"
    )
    assert int(offen) == 0


def test_suchseite_hebt_hervor_und_schlaegt_vor(wp):
    assert "<mark>Qxörbel</mark>-<mark>Konzerte</mark>" in _seite(wp, "qxoerbel konzert")
    vorschlag = re.search(r'Meint ihr\s*<a href="[^"]+">([^<]+)</a>', _seite(wp, "qxröbel"))
    assert vorschlag and vorschlag[1] == "Qxörbel"
    teil = _seite(wp, "qxörbel gibtesnichtxy")
    assert "Kein Beitrag passt genau" in teil and "Qxörbel" in teil


def test_passende_seite_und_sonderzeichen(wp):
    assert re.search(r"Passende Seite:\s*<a href=\"[^\"]*/kontakt/\">", _seite(wp, "Kontakt"))
    for anfrage in ["%", "_", "'\" OR 1=1", "<script>alert(1)</script>", "a", "தமிழ்"]:
        text = _seite(wp, anfrage)
        assert "<script>alert(1)" not in text.replace("&lt;", "<") or anfrage.startswith("<script")
    assert "<script>alert(1)" not in wp.get("/", params={"s": "<script>alert(1)</script>"}).text


def test_vorschlaege_beim_tippen(wp, wp_cli):
    pid = wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Qxtippen & „Fest“', 'post_content' => 'x', 'post_status' => 'publish' ) );")
    geheim = wp_cli("echo wp_insert_post( array( 'post_title' => 'Testfall Qxtippen geheim', 'post_content' => 'x', 'post_status' => 'draft' ) );")
    try:
        r = wp.get("/wp-json/tamil-site/v1/suche", params={"s": "qxtip"})
        assert r.status_code == 200 and "max-age=60" in r.headers["Cache-Control"]
        assert [t["titel"] for t in r.json()["treffer"]] == ["Testfall Qxtippen & „Fest“"]
        assert wp.get("/wp-json/tamil-site/v1/suche", params={"s": "qxtipepn"}).json()["vorschlag"] == "Qxtippen"
        erster = wp.get("/wp-json/tamil-site/v1/suche", params={"s": "kino"}).json()["treffer"][0]
        assert erster["art"] == "Rubrik" and erster["url"].endswith("/category/kino/")
        assert wp.get("/wp-json/tamil-site/v1/suche", params={"s": "k"}).status_code == 400
    finally:
        wp_cli(f"wp_delete_post( {pid}, true ); wp_delete_post( {geheim}, true );")


def test_kurze_listen_enden_nicht_leer(wp):
    """Suche ohne Treffer zeigt darunter die neuesten Beiträge; bei vielen Treffern stehen sie nicht dort."""
    leer = wp.get("/?s=xqzypqa").text
    assert "Zuletzt auf Tamil.de" in leer and leer.count('id="neu-titel"') == 1
    assert "Zuletzt auf Tamil.de" not in wp.get("/?s=tamil").text


def test_anmeldung_mit_wortmarke(wp):
    seite = wp.get("/wp-login.php").text
    assert "wortmarke-2x.webp" in seite and "wordpress.org" not in seite


def test_viele_treffer_bleiben_sortiert_und_blaettern(wp, wp_cli):
    """SQLite erlaubt FIELD() nur 127 Werte: Mit mehr Treffern darf die Suche nicht leer werden."""
    try:
        wp_cli(
            "wp_defer_term_counting( true ); for ( $i = 1; $i <= 140; $i++ ) { wp_insert_post( array( 'post_title' => 'Testfall Qxmenge ' . $i,"
            " 'post_content' => 'x', 'post_status' => 'publish',"
            " 'post_date' => gmdate( 'Y-m-d H:i:s', strtotime( '2019-01-01' ) + ( $i * 37 % 140 ) * 3600 ) ) ); }"
        )
        seite = _seite(wp, "qxmenge")
        assert "140 Beiträge zu „qxmenge“" in seite
        erwartet = sorted(range(1, 141), key=lambda i: -(i * 37 % 140))
        je = None
        gefunden = []
        for nr in (1, 2):
            text = wp.get(f"/page/{nr}/" if nr > 1 else "/", params={"s": "qxmenge"}).text
            nummern = list(dict.fromkeys(int(n) for n in re.findall(r"Testfall (?:<mark>)?Qxmenge(?:</mark>)? (\d+)", text)))
            je = je or len(nummern)
            gefunden += nummern
        assert je >= 10 and gefunden == erwartet[: len(gefunden)] and len(gefunden) == 2 * je
    finally:
        wp_cli(
            "foreach ( get_posts( array( 's' => 'Qxmenge', 'numberposts' => -1, 'fields' => 'ids', 'post_status' => 'any' ) ) as $i )"
            " { wp_delete_post( $i, true ); }"
        )
