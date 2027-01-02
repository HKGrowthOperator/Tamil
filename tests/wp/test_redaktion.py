"""Hilfen für die Redaktion (includes/redaktion.php): Prüfliste, Kopieren, Übersicht."""

import json
import re

import pytest
import requests

LEER = ("array( 'id' => 0, 'titel' => 'Titel', 'inhalt' => 'Text', 'kategorien' => array( get_term_by( 'slug', 'events', 'category' )->term_id ),"
        " 'schlagwoerter' => 2, 'bild' => 0, 'felder' => array( 'standfirst' => 'x' ) )")


def _kurz(wp_cli, aenderung: str) -> dict[str, str]:
    r = json.loads(wp_cli(f"$a = {LEER}; {aenderung} echo wp_json_encode( tamil_site_pruefung( $a ) );"))
    return {p["kurz"]: p["art"] for p in r}


@pytest.mark.parametrize(("aenderung", "punkt", "art"), [
    ("$a['titel'] = ' ';", "Überschrift", "fehlt"),
    ("$a['titel'] = str_repeat( 'ab ', 40 );", "lange Überschrift", "tipp"),
    ("$a['kategorien'] = array();", "Rubrik", "fehlt"),
    ("$a['inhalt'] = '<p> </p>';", "Text", "fehlt"),
    ("$a['schlagwoerter'] = 0;", "Schlagwörter", "tipp"),
    ("$a['felder']['standfirst'] = '';", "Vorspann", "tipp"),
    ("$a['inhalt'] = '<p>Der Tempel in Hamm feiert im Juni sein Fest mit Gästen aus ganz Europa.</p>'; $a['felder']['standfirst'] = 'Der Tempel in Hamm feiert im Juni sein Fest …';",
     "Vorspann wie Textanfang", "tipp"),
    ("", "Termin", "tipp"),
    ("$a['felder']['event_datum'] = '2027-05-01T10:00';", "Veranstaltungsort", "fehlt"),
    ("$a['felder'] += array( 'event_datum' => '2027-05-01T10:00', 'event_ort' => 'Köln', 'event_ende' => '2027-04-30 10:00' );", "Ende vor Beginn", "fehlt"),
    ("$a['inhalt'] .= '<a href=\"https://tamil-web.1.2.3.4.sslip.io/x/\">x</a>';", "Testadresse", "fehlt"),
    ("$a['inhalt'] = '<p>Die moralischeWerte am Ende.Danach mehr.</p>';", "Leerzeichen", "tipp"),
    ("$a['inhalt'] = '<p><strong>Wann:</strong> [Tag, Datum, Uhrzeit]</p>';", "Platzhalter", "fehlt"),
    ("$a['inhalt'] .= '<img src=\"/a.jpg\" alt=\"Tempel\"><img src=\"/b.jpg\">';", "Bilder im Text", "tipp"),
])
def test_pruefliste_punkte(wp_cli, aenderung, punkt, art):
    r = _kurz(wp_cli, aenderung)
    assert r.get(punkt) == art
    assert r["Beitragsbild"] == "fehlt"


def test_eure_geschichte_von_der_rubrik_zum_formular(wp):
    html = requests.get(wp.url + "/community/", timeout=60).text
    if "t-geschichte" not in html:
        html = requests.get(wp.url + "/category/community/", timeout=60).text
    ziel = re.search(r'id="t-geschichte".*?class="textlink" href="([^"]+)"', html, re.S)[1]
    formular = requests.get(ziel.split("#")[0], timeout=60).text
    assert ziel.endswith("#tf-beitrag") and 'id="tf-beitrag"' in formular and "Worum geht es? Wo lebt ihr?" in formular


def test_pruefliste_eigennamen_kleben_nicht(wp_cli):
    text = "Auf WhatsApp, YouTube und SwissTamilMedia, per iPhone; mehr bei Tamil.de, www.beispielSeite.de und z.B. Köln."
    assert json.loads(wp_cli(f"echo wp_json_encode( tamil_site_pruefung_klebt( '{text}' ) );")) == []


def test_pruefliste_rest_nur_mit_recht(wp, wp_admin, wp_cli):
    pid = wp_cli("echo get_posts( array( 'numberposts' => 1, 'fields' => 'ids' ) )[0];")
    url = f"{wp.url}/wp-json/tamil-site/v1/pruefung/{pid}"
    assert requests.post(url, json={}, timeout=30).status_code == 401
    r = requests.post(url, json={"titel": "", "bild": 0}, auth=wp_admin, timeout=30)
    assert r.status_code == 200 and {"Überschrift", "Beitragsbild"} <= {p["kurz"] for p in r.json()}


def test_kopieren_ohne_datum_und_radar_kennung(wp_cli):
    r = json.loads(wp_cli(r"""$a = wp_insert_post( wp_slash( array( 'post_title' => 'Testfall Kopie', 'post_content' => 'C:\\Pfad "x"', 'post_status' => 'publish',
            'tags_input' => array( 'Testmarke-K' ), 'meta_input' => array( 'event_datum' => '2026-05-01 10:00', 'event_ort' => 'Halle', 'radar_uid' => 'u1' ) ) ) );
        $b = tamil_site_kopieren( $a );
        $p = get_post( $b );
        $r = array( $p->post_status, $p->post_title, $p->post_content === get_post( $a )->post_content, get_post_meta( $b, 'event_datum', true ),
            get_post_meta( $b, 'event_ort', true ), get_post_meta( $b, 'radar_uid', true ), wp_get_post_tags( $b, array( 'fields' => 'names' ) ) );
        wp_delete_post( $a, true ); wp_delete_post( $b, true ); wp_delete_term( get_term_by( 'name', 'Testmarke-K', 'post_tag' )->term_id, 'post_tag' );
        echo wp_json_encode( $r );"""))
    assert r == ["draft", "Testfall Kopie (Kopie)", True, "", "Halle", "", ["Testmarke-K"]]


def test_beitragsliste_und_uebersicht(wp, wp_cli, wp_sitzung):
    liste = wp_sitzung.get(wp.url + "/wp-admin/edit.php?orderby=tamil_termin&order=desc", timeout=60).text
    assert "Prüfliste" in liste and "Als Entwurf kopieren" in liste
    spaet = wp_cli("global $wpdb; echo wp_date( 'd.m.Y', strtotime( $wpdb->get_var( \"SELECT MAX(SUBSTR(m.meta_value,1,10)) FROM $wpdb->postmeta m JOIN $wpdb->posts p ON p.ID = m.post_id"
                   " WHERE m.meta_key = 'event_datum' AND p.post_type = 'post' AND p.post_status IN ('publish','draft','future','pending')\" ) . ' 12:00' ) );").strip()
    assert spaet in liste  # sortiert nach Termin: der späteste zuerst
    link = re.search(r'href="([^"]+action=tamil_site_kopieren[^"]+)"', liste)[1].replace("&#038;", "&").replace("&amp;", "&")
    ohne = re.sub(r"_wpnonce=\w+", "_wpnonce=falsch", link)
    assert wp_sitzung.get(ohne, timeout=30).status_code == 403
    assert "Was ansteht" in wp_sitzung.get(wp.url + "/wp-admin/index.php", timeout=60).text


def test_uebersicht_meldet_liegen_gebliebene_einsendungen(wp_cli):
    """Erst nach zwei Tagen ohne Abholung, und nur für Verwalter (Personendaten)."""
    r = json.loads(wp_cli("""global $wpdb; $t = tamil_site_einsendung_tabelle();
        $zahl = static fn( $wer ) => ( wp_set_current_user( $wer ) || true ) ? (int) ( array_values( array_filter( tamil_site_einsendungen_uebersicht( array() ) ) )[0]['text'] ?? 0 ) : 0;
        $v = tamil_site_einsendung_speichern( array( 'art' => 'kontakt', 'name' => 'Erika Beispiel', 'email' => 'erika@example.test', 'einwilligung_fassung' => 'test' ) );
        $frisch = $zahl( 1 );
        $wpdb->update( $t, array( 'eingang_at' => gmdate( 'Y-m-d H:i:s', time() - 3 * DAY_IN_SECONDS ) ), array( 'vorgangsnummer' => $v ) );
        $alt = $zahl( 1 ); $ohne = $zahl( 0 );
        $wpdb->delete( $t, array( 'vorgangsnummer' => $v ) );
        echo wp_json_encode( array( $alt - $frisch, $ohne ) );"""))
    assert r == [1, 0]


def test_pruefliste_kennt_kaputte_fremde_und_doppelte(wp_cli):
    r = json.loads(wp_cli("""$q = array_map( 'tamil_site_bildquelle', array( 'file:///C:/bild.png', 'img/a.jpg', '', '/wp-content/a.jpg', home_url( '/a.jpg' ), 'data:image/png;base64,xx', '//cdn.example/a.jpg', 'https://CDN.example:8443/a' ) );
        $id = wp_insert_post( array( 'post_title' => 'Zwillingsprobe: Tempelverein Musterhausen sammelt Spenden', 'post_status' => 'publish', 'post_content' => 'x' ) );
        $z = array( tamil_site_pruefung_zwilling( 'Musterhausen: Tempelverein sammelt zwillingsprobe Geld', 0 ) === $id, tamil_site_pruefung_zwilling( 'Tempelverein Musterhausen feiert Sommerfest', 0 ), tamil_site_pruefung_zwilling( get_the_title( $id ), $id ) );
        wp_delete_post( $id, true ); echo wp_json_encode( array( $q, $z ) );"""))
    assert r[0] == ["kaputt", "kaputt", "kaputt", "", "", "", "cdn.example", "cdn.example"] and r[1] == [True, 0, 0]


def test_anleitung_in_der_verwaltung(wp, wp_sitzung):
    html = wp_sitzung.get(wp.url + "/wp-admin/edit.php?page=tamil-anleitung", timeout=30).text
    assert html.count('class="card"') >= 20 and "Stadt | Kino | Termine | Link" in html
    for ziel in re.findall(r'href="([^"]*wp-admin/[^"]+)"', html.split("<h1>Anleitung")[1].split("</body>")[0]):
        assert wp_sitzung.get(ziel.replace("&amp;", "&").replace("&#038;", "&"), timeout=30).status_code == 200, ziel


def test_vorlagen_sind_gueltig_und_ohne_erfundene_angaben(wp_cli):
    """Jede Vorlage lässt sich lesen; was ersetzt werden muss, steht in eckigen Klammern und fällt in der Prüfliste auf."""
    r = json.loads(wp_cli("""$aus = array(); foreach ( WP_Block_Patterns_Registry::get_instance()->get_all_registered() as $m ) { if ( str_starts_with( $m['name'], 'tamil/' ) ) {
        $frei = array_filter( parse_blocks( $m['content'] ), static fn( $b ) => null === $b['blockName'] && '' !== trim( $b['innerHTML'] ) );
        $aus[ $m['name'] ] = array( count( $frei ), count( tamil_site_pruefung_platzhalter( wp_strip_all_tags( $m['content'] ) ) ) ); } } echo wp_json_encode( $aus );"""))
    assert len(r) >= 7 and all(frei == 0 for frei, _ in r.values())
    assert {name for name, (_, offen) in r.items() if not offen} == {"tamil/hinweis"}
    assert "Platzhalter" not in _kurz(wp_cli, "$a['inhalt'] = '<p>Er sagte [Anm. d. Red.: gestern] zu.</p>';")
