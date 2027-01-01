"""Einrichtung des Testsystems (wordpress/docker/wp-helfer.php testsystem, aufgerufen von start.sh außerhalb des
Echtbetriebs): Seiten production, einreichen, werben, verzeichnis; einmalig Bausteine Einreichungen, Verzeichnis und
Werbebuchung an (Entscheidung Luis 17.11.) und erkennbar erfundene Beispiel-Einträge im Verzeichnis.

Gegen ein lokales WordPress (wordpress/dev/setup.sh + serve.sh); der Helfer läuft zweimal, um die Idempotenz zu zeigen.
Danach wird alles auf den Stand vor dem Test zurückgesetzt. Die Prüfungen von start.sh brauchen kein WordPress.
"""

import base64
import contextlib
import json
import os
import re
import shlex
import subprocess
from pathlib import Path

import pytest
import requests
from wp_umgebung import URL, WP_CLI

ROOT = Path(__file__).resolve().parents[2]
HELFER = ROOT / "wordpress" / "docker" / "wp-helfer.php"
START = (ROOT / "wordpress" / "docker" / "start.sh").read_text(encoding="utf-8")
SEITEN = ("production", "einreichen", "werben", "verzeichnis")


def _helfer(aufgabe: str) -> str:
    env = os.environ | {"WP_ADMIN_USER": os.environ.get("WP_ADMIN_USER", "admin")}
    r = subprocess.run([*shlex.split(WP_CLI), "eval-file", str(HELFER), aufgabe], capture_output=True, text=True, env=env, check=False)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout + r.stderr


def _php(wp_cli, code: str):
    return json.loads(wp_cli(code))


@contextlib.contextmanager
def _gesichert(wp_cli):
    """Stand der Seiten, Schalter, Merker und Einträge sichern; nach dem Test genau so zurück. Dazu gehört der Schalter
    „Startseiten-Proben“ (theme_mod), den der Helfer einmalig einschaltet: Er bliebe sonst lokal an."""
    sicher = wp_cli(
        "global $wpdb; $seiten = array(); foreach ( array( 'production', 'einreichen', 'werben', 'verzeichnis' ) as $slug ) {"
        " $p = get_page_by_path( $slug, OBJECT, 'page' ); $seiten[ $slug ] = $p ? array( $p->ID, $p->post_status ) : null; }"
        " echo base64_encode( wp_json_encode( array( 'seiten' => $seiten, 'funktionen' => get_option( 'tamil_site_funktionen', null ),"
        " 'merker' => get_option( 'tamil_c_testsystem', null ), 'proben' => get_theme_mod( 'tamil_startseiten_proben', null ), 'max' => (int) $wpdb->get_var( \"SELECT MAX(ID) FROM {$wpdb->posts}\" ),"
        " 'beispiele' => get_posts( array( 'post_type' => TAMIL_SITE_VZ_TYP, 'post_status' => 'any', 'numberposts' => -1, 'fields' => 'ids',"
        " 'meta_key' => '_tamil_vz_beispiel' ) ) ) ) );")
    # Schon vorhandene Beispiel-Einträge (etwa auf einem eingerichteten Testbett) vorübergehend ohne Kennzeichen: Der
    # Helfer legt dann eigene an, und „beispiele-entfernen“ löscht die vorhandenen nicht mit.
    vorhanden = ", ".join(str(int(i)) for i in json.loads(base64.b64decode(sicher))["beispiele"])
    # Bilder in Texten: eigener Test unten, sonst schriebe jeder Lauf den Altbestand um
    wp_cli("update_option( 'tamil_c_testsystem', array( 'textbilder' => 'test' ), false );"
           f" foreach ( array( {vorhanden} ) as $id ) {{ delete_post_meta( (int) $id, '_tamil_vz_beispiel' ); }}")
    yield json.loads(base64.b64decode(sicher))
    alt = json.loads(base64.b64decode(sicher))
    wp_cli(f"$alt = json_decode( base64_decode( '{sicher}' ), true ); global $wpdb;"
           " foreach ( get_posts( array( 'post_type' => array( 'page', 'post', 'tamil_ig', 'attachment', TAMIL_SITE_VZ_TYP ), 'post_status' => array_keys( get_post_stati() ), 'numberposts' => -1, 'fields' => 'ids' ) ) as $id ) {"
           f" if ( $id > {int(alt['max'])} ) {{ wp_delete_post( $id, true ); }} }}"
           " foreach ( $alt['seiten'] as $slug => $s ) { if ( $s ) { wp_update_post( array( 'ID' => $s[0], 'post_status' => $s[1] ) ); } }"
           " foreach ( array( 'funktionen' => 'tamil_site_funktionen', 'merker' => 'tamil_c_testsystem' ) as $k => $o ) {"
           " if ( null === $alt[ $k ] ) { delete_option( $o ); } else { update_option( $o, $alt[ $k ] ); } }"
           " if ( null === $alt['proben'] ) { remove_theme_mod( 'tamil_startseiten_proben' ); } else { set_theme_mod( 'tamil_startseiten_proben', $alt['proben'] ); }"
           " foreach ( $alt['beispiele'] as $id ) { update_post_meta( (int) $id, '_tamil_vz_beispiel', '1' ); }")


@pytest.fixture
def testsystem(wp_cli):
    with _gesichert(wp_cli) as stand:
        yield stand


def _stand(wp_cli) -> dict:
    return _php(wp_cli,
                "$seiten = array(); foreach ( array( 'production', 'einreichen', 'werben', 'verzeichnis' ) as $slug ) {"
                " $p = get_page_by_path( $slug, OBJECT, 'page' ); $seiten[ $slug ] = $p ? array( 'id' => $p->ID, 'status' => $p->post_status,"
                " 'inhalt' => $p->post_content, 'titel' => $p->post_title, 'vorlage' => get_page_template_slug( $p ) ) : null; }"
                " $b = get_posts( array( 'post_type' => TAMIL_SITE_VZ_TYP, 'post_status' => 'any', 'numberposts' => -1, 'meta_key' => '_tamil_vz_beispiel' ) );"
                " echo wp_json_encode( array( 'seiten' => $seiten, 'funktionen' => array_map( 'tamil_site_funktion_an', array( 'einreichungen' => 'einreichungen',"
                " 'verzeichnis' => 'verzeichnis', 'werbung' => 'werbung', 'zustimmung' => 'zustimmung' ) ),"
                " 'beispiele' => array_map( static function ( $p ) { return array( 'id' => $p->ID, 'titel' => $p->post_title, 'inhalt' => $p->post_content,"
                " 'status' => $p->post_status, 'werte' => tamil_site_vz_eintrag_werte( $p->ID ) ); }, $b ) ) );")


def test_testsystem_einrichten_zweimal_gleich(wp, wp_cli, testsystem):
    zustimmung_vorher = _php(wp_cli, "echo wp_json_encode( tamil_site_funktion_an( 'zustimmung' ) );")
    vorher = _stand(wp_cli)["seiten"]
    erste = _helfer("testsystem")
    stand = _stand(wp_cli)
    zweite = _helfer("testsystem")
    assert _stand(wp_cli) == stand, "zweiter Lauf ändert nichts"
    assert "angelegt" not in zweite and "eingeschaltet" not in zweite and "veröffentlicht" not in zweite, zweite
    assert "Bausteine eingeschaltet" in erste
    assert "Startseiten-Proben eingeschaltet" in erste and wp_cli("echo get_theme_mod( 'tamil_startseiten_proben', '' );").strip() == "1"

    seiten = stand["seiten"]
    for slug in SEITEN:
        assert seiten[slug] and seiten[slug]["status"] == "publish", slug
    # Eine schon veröffentlichte Seite (etwa „Production“ aus einer Übernahme) behält Titel, Inhalt und Vorlage; geprüft
    # wird der Inhalt nur bei Seiten, die der Helfer selbst angelegt oder veröffentlicht hat.
    gepflegt = {slug for slug in SEITEN if vorher[slug] and vorher[slug]["status"] == "publish"}
    for slug in gepflegt:
        assert seiten[slug] == vorher[slug], f"{slug}: bestehende Seite verändert"
    if "production" not in gepflegt:
        assert seiten["production"]["titel"] == "Live mit dir!"
        if "page-production.php" in wp_cli("echo wp_json_encode( array_keys( wp_get_theme()->get_page_templates() ) );"):
            assert seiten["production"]["vorlage"] == "page-production.php"
        # Archivbeiträge der Konzertreihe (Testsystem) oder, ohne sie, der Satz aus dem Altbestand
        assert "Die Konzerte im Archiv" in seiten["production"]["inhalt"] or "auf deutschen Bühnen" in seiten["production"]["inhalt"]
    if "einreichen" not in gepflegt:
        assert '[tamil_einsendung art="event"]' in seiten["einreichen"]["inhalt"]
        for art in ("beitrag", "kooperation", "werbung"):
            assert f'href="#tf-{art}"' in seiten["einreichen"]["inhalt"], art
    for slug, kennung in (("werben", "[tamil_werbung]"), ("verzeichnis", "[tamil_verzeichnis]")):
        if slug not in gepflegt:
            assert kennung in seiten[slug]["inhalt"], slug

    assert stand["funktionen"] == {"einreichungen": True, "verzeichnis": True, "werbung": True, "zustimmung": zustimmung_vorher}

    beispiele = stand["beispiele"]
    assert len(beispiele) == 4
    assert {b["werte"]["art"] for b in beispiele} == {"tempel", "verein", "business", "dienstleister"}
    for b in beispiele:
        assert b["titel"].startswith("Beispiel: ") and "Beispiel" in b["inhalt"] and b["status"] == "publish"
        assert b["werte"]["stadt"] == "Musterstadt" and b["werte"]["website"] == "https://example.org/"
        assert not b["werte"]["telefon"] and not b["werte"]["email"], "keine echt wirkenden Kontaktdaten"

    # Die Seiten antworten, die Formulare und das Verzeichnis sind da, Werben sagt den Stand der Zahlung
    if "einreichen" not in gepflegt:
        assert "tf-formular" in requests.get(f"{URL}/einreichen/", timeout=30).text
    if "verzeichnis" not in gepflegt:
        assert "Beispiel: Tempelverein Musterstadt" in requests.get(f"{URL}/verzeichnis/", timeout=30).text
    if "werben" not in gepflegt:
        assert "auf Anfrage" in requests.get(f"{URL}/werben/", timeout=30).text
    assert requests.get(f"{URL}/production/", timeout=30).status_code == 200


def test_ausgeschaltet_bleibt_ausgeschaltet(wp_cli, testsystem):
    """Schaltet jemand einen Baustein im Backend wieder aus, schaltet ihn der nächste Start nicht erneut ein."""
    _helfer("testsystem")
    wp_cli("$f = (array) get_option( 'tamil_site_funktionen' ); $f['werbung'] = false; update_option( 'tamil_site_funktionen', $f );")
    _helfer("testsystem")
    assert _php(wp_cli, "echo wp_json_encode( tamil_site_funktion_an( 'werbung' ) );") is False


def test_beispiele_entfernen(wp_cli, testsystem):
    _helfer("testsystem")
    assert len(_stand(wp_cli)["beispiele"]) == 4
    aus = _helfer("beispiele-entfernen")
    assert "4 Beispiel-Einträge entfernt" in aus and _stand(wp_cli)["beispiele"] == []


def test_vorhandene_seite_bleibt_unveraendert(wp_cli, testsystem):
    """Eine schon gepflegte Seite (anderer Inhalt) wird nicht überschrieben."""
    if testsystem["seiten"]["production"]:
        pytest.skip("Seite production gibt es lokal schon")
    pid = int(wp_cli("echo (int) wp_insert_post( array( 'post_type' => 'page', 'post_status' => 'publish', 'post_name' => 'production',"
                     " 'post_title' => 'Gepflegt', 'post_content' => 'Eigener Text' ) );").strip())
    _helfer("testsystem")
    assert _php(wp_cli, f"echo wp_json_encode( array( get_post( {pid} )->post_title, get_post( {pid} )->post_content ) );") == ["Gepflegt", "Eigener Text"]


# --- ohne WordPress: start.sh und Helfer im Quelltext -----------------------------------------------------------------

def test_start_sh_ruft_testsystem_nur_ausserhalb_des_echtbetriebs():
    block = re.search(r'if \[ "\$WP_ENVIRONMENT_TYPE" != "production" \]; then\n(.*?)\nfi\n', START, re.S)
    assert block and 'wp eval-file "$HELFER" testsystem ||' in block.group(1), "Aufruf nur außerhalb des Echtbetriebs und ohne Abbruch"
    assert START.index("testsystem") > START.index('wp eval-file "$HELFER" zugaenge') and START.index("testsystem") < START.index("exec docker-entrypoint.sh")
    r = subprocess.run(["bash", "-n", str(ROOT / "wordpress" / "docker" / "start.sh")], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr


def test_helfer_prueft_echtbetrieb_zuerst():
    text = HELFER.read_text(encoding="utf-8")
    rumpf = text[text.index("function tamil_c_testsystem(): void {"):]
    assert rumpf.index("'production' === wp_get_environment_type()") < rumpf.index("tamil_c_seite(")
    assert "example.org" in text and "Musterstadt" in text and "wp_mail" not in text


def test_sicherung_laesst_die_startseiten_proben_wie_sie_waren(wp_cli):
    """Der Helfer schaltet die Startseiten-Proben ein; nach einem Test mit der Fixture `testsystem` (hier ihre Sicherung
    direkt) steht der Schalter wieder wie vorher (bis 3.16.0 blieb er lokal an)."""
    lesen = "echo wp_json_encode( get_theme_mod( 'tamil_startseiten_proben', null ) );"
    alt = wp_cli(lesen).strip()
    try:
        for stand, setzen in (("null", "remove_theme_mod( 'tamil_startseiten_proben' );"), ('""', "set_theme_mod( 'tamil_startseiten_proben', '' );")):
            wp_cli(setzen)
            with _gesichert(wp_cli):
                _helfer("testsystem")
                assert wp_cli(lesen).strip() == '"1"'
            assert wp_cli(lesen).strip() == stand
    finally:
        wp_cli(f"$a = json_decode( '{alt}' ); if ( null === $a ) {{ remove_theme_mod( 'tamil_startseiten_proben' ); }}"
               " else { set_theme_mod( 'tamil_startseiten_proben', $a ); }")


INHALTE = ROOT / "wordpress" / "docker" / "inhalte" / "instagram-2026-12"
EINSPIELEN = ("SELECT ID, post_type, post_status, post_name, post_modified FROM {$wpdb->posts} WHERE post_type IN ('post','tamil_ig','attachment') ORDER BY ID")


@pytest.fixture
def ohne_eingespielte_artikel(wp_cli):
    """Liegen die fünf Artikel schon in der Datenbank, legte der Helfer nichts an: für den Test unter anderer Adresse
    und ohne Kennzeichen parken, danach genau so zurück."""
    tausch = ("global $wpdb; foreach ( $wpdb->get_results( $wpdb->prepare( \"SELECT post_id, meta_value FROM {$wpdb->postmeta} WHERE meta_key = %%s\", '%s' ) ) as $z ) {"
              " $wpdb->update( $wpdb->posts, array( 'post_name' => %s ), array( 'ID' => $z->post_id ) );"
              " $wpdb->update( $wpdb->postmeta, array( 'meta_key' => '%s' ), array( 'post_id' => $z->post_id, 'meta_key' => '%s' ) ); clean_post_cache( (int) $z->post_id ); }")
    wp_cli(tausch % ("_tamil_c_inhalt", "'geparkt-' . $z->meta_value", "_tamil_test_geparkt", "_tamil_c_inhalt"))
    yield
    wp_cli(tausch % ("_tamil_test_geparkt", "$z->meta_value", "_tamil_c_inhalt", "_tamil_test_geparkt"))


def test_instagram_inhalte_einmal_eingespielt_und_vom_abruf_uebernommen(wp, wp_cli, ohne_eingespielte_artikel, testsystem):
    """Artikel und Einträge vom 26.12.2026: einmal, mit Quellen und Nachweis; ein zweiter Lauf auch ohne Merker legt nichts
    doppelt an, Entferntes bleibt entfernt; kommt der Meta-Zugang, übernimmt der Abruf die Einträge statt sie zu doppeln."""
    daten = json.loads((INHALTE / "inhalte.json").read_text(encoding="utf-8"))
    alles = f"global $wpdb; echo wp_json_encode( $wpdb->get_results( \"{EINSPIELEN}\" ) );"
    erste = _helfer("testsystem")
    assert erste.count("Artikel angelegt") == 5 and erste.count("Instagram-Eintrag angelegt") == 4 and "Warning" not in erste, erste
    assert wp_cli("echo (int) tamil_site_funktion_an( 'instagram' );").strip() == "1"
    for a in daten["artikel"]:
        r = requests.get(f"{URL}/{a['slug']}/", timeout=30)
        assert r.status_code == 200 and all(q[0] in r.text for q in a["quellen"]), a["slug"]
        assert (a["nachweis"].split(":")[0] in r.text) if a["bild"] else True, a["slug"]
    assert "Alkohol" not in requests.get(f"{URL}/hertha-bsc-saravanan-sundaram-praesidium-ruecktritt/", timeout=30).text
    reels = requests.get(f"{URL}/reels/?art=alle", timeout=30).text
    assert reels.count("data-ig=") == 4 and "Dg0GZ51ItLp" not in reels
    stand = wp_cli(alles)
    weg = json.loads(wp_cli("$p = get_page_by_path( 'sc-merzenich-tamil-rolls-challenge', OBJECT, 'post' ); wp_trash_post( $p->ID ); echo $p->ID;"))
    wp_cli("$m = get_option( 'tamil_c_testsystem' ); unset( $m['instagram_2026_12'] ); update_option( 'tamil_c_testsystem', $m );")
    assert "angelegt" not in _helfer("testsystem")
    assert len(json.loads(wp_cli(alles))) == len(json.loads(stand)) and wp_cli(f"echo get_post_status( {weg} );") == "trash"

    from test_instagram import FAKE, TOKEN, medium, seite
    api = [medium(n, permalink=i["link"].replace("/p/", "/reel/") if n == 1 else i["link"], caption=i["text"]) for n, i in enumerate(daten["instagram"], 1)]
    wp_cli("delete_option( 'tamil_site_ig_voll' );")
    r = json.loads(wp_cli(FAKE % (TOKEN, base64.b64encode(json.dumps({"": seite(*api)}).encode()).decode(), "true")))
    assert r["stand"]["neu"] == 0 and r["stand"]["geloescht"] == 0 and {e["ig"] for e in r["eintraege"]} == {m["id"] for m in api}
    wp_cli("delete_option( 'tamil_site_ig_voll' ); delete_option( 'tamil_site_ig_stand' ); delete_option( 'rewrite_rules' );")


def test_bilder_in_uebernommenen_texten(wp_cli, testsystem):
    """„img/p6834-1.jpg“ aus dem Prototyp wird zu einem Bild der Mediathek; was nicht beiliegt, bleibt stehen."""
    wp_cli("""global $wpdb; update_option( 'tamil_test_textbilder', $wpdb->get_results( "SELECT ID, post_content FROM {$wpdb->posts} WHERE post_content LIKE '%src=\\"img/p%'" ), false );
        delete_option( 'tamil_c_testsystem' );""")
    bild = '<figure><img src="img/p6834-1.jpg" alt="" width="300" height="156"></figure>'
    post = int(wp_cli(f"""echo wp_insert_post( array( 'post_title' => 'Testfall Textbild', 'post_status' => 'publish', 'post_content' => '{bild}<img src="img/p1-9.jpg" alt="">' ) );"""))
    try:
        assert "Bilder in Texten übernommen" in _helfer("testsystem")
        html = wp_cli(f"echo get_post_field( 'post_content', {post}, 'raw' );")
        assert re.search(r'<img class="wp-image-\d+" src="[^"]+/wp-content/uploads/[^"]+p6834-1(-\d+)?\.\w+" alt="" width="300"', html), html
        assert 'src="img/p1-9.jpg"' in html
        assert "src=\"img/" not in requests.get(f"{URL}/?p={post}", timeout=30).text, "Leser sehen kein kaputtes Bild"
        assert "übernommen" not in _helfer("testsystem")
    finally:
        wp_cli("""global $wpdb; foreach ( get_option( 'tamil_test_textbilder' ) as $p ) { $wpdb->update( $wpdb->posts, array( 'post_content' => $p->post_content ), array( 'ID' => $p->ID ) ); }
            delete_option( 'tamil_test_textbilder' );""")
