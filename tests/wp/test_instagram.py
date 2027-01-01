"""Instagram-Bibliothek (Plugin 1.3.0, Theme 4.4.0; Luis, 25.12.2026): Abruf über Metas Graph API mit falschem Transport
(nie das Netz), Blättern, Dubletten, Gelöschtes, Fehler, Zugang nie sichtbar; Anzeige unter /reels/ und auf der
Startseite; Abspielen erst nach Klick."""

import json

import pytest

TOKEN = "GEHEIM-TEST-TOKEN"

# Falscher Transport: $GLOBALS['ig_seiten'] = Zeiger → Antwort; Bilder kommen als kleines JPEG zurück.
FAKE = """
define( 'META_IG_USER_ID', '178414' ); define( 'META_ZUGANG', '%s' );
$GLOBALS['ig_seiten'] = json_decode( base64_decode( '%s' ), true ); $GLOBALS['ig_aufrufe'] = array();
add_filter( 'pre_http_request', function ( $r, $args, $url ) {
    $GLOBALS['ig_aufrufe'][] = array( $url, $args['headers']['Authorization'] ?? '' );
    $antwort = fn( $code, $body ) => array( 'headers' => array(), 'body' => $body, 'response' => array( 'code' => $code, 'message' => '' ), 'cookies' => array(), 'filename' => null );
    if ( str_starts_with( $url, 'https://graph.facebook.com/' ) ) {
        parse_str( (string) wp_parse_url( $url, PHP_URL_QUERY ), $q );
        $s = $GLOBALS['ig_seiten'][ $q['after'] ?? '' ];
        return $antwort( $s['status'] ?? 200, wp_json_encode( $s ) );
    }
    if ( str_contains( $url, 'kaputt' ) ) { return $antwort( 404, '' ); }
    $b = imagecreatetruecolor( 270, 480 ); imagefill( $b, 0, 0, imagecolorallocate( $b, 40, 60, 90 ) );
    ob_start(); imagejpeg( $b ); return $antwort( 200, ob_get_clean() );
}, 10, 3 );
delete_transient( 'tamil_site_ig_laeuft' );
$stand = tamil_site_ig_abrufen( %s );
$eintraege = array_map( fn( $p ) => array( 'ig' => get_post_meta( $p->ID, '_tamil_ig_id', true ), 'art' => get_post_meta( $p->ID, '_tamil_ig_art', true ), 'titel' => $p->post_title, 'status' => $p->post_status, 'bild' => (bool) get_post_thumbnail_id( $p->ID ), 'datum' => $p->post_date_gmt ),
    get_posts( array( 'post_type' => 'tamil_ig', 'post_status' => array( 'publish', 'draft', 'trash' ), 'numberposts' => -1 ) ) );
echo wp_json_encode( array( 'stand' => $stand, 'eintraege' => $eintraege, 'aufrufe' => $GLOBALS['ig_aufrufe'], 'gespeichert' => get_option( 'tamil_site_ig_stand' ) ) );
"""


def medium(nr: int, art: str = "reel", **mehr) -> dict:
    m = {"id": f"1790{nr:04d}", "media_type": "VIDEO" if art == "reel" else "IMAGE",
         "media_product_type": "REELS" if art == "reel" else "FEED", "caption": f"Testeintrag {nr}\n\nMehr Text #test",
         "permalink": f"https://www.instagram.com/{'reel' if art == 'reel' else 'p'}/TEST{nr:03d}/",
         "timestamp": f"2026-12-{nr % 27 + 1:02d}T10:00:00+0000"}
    m["thumbnail_url" if art == "reel" else "media_url"] = f"https://scontent.cdninstagram.com/test{nr}.jpg"
    return {**m, **mehr}


def seite(*daten: dict, weiter: str = "") -> dict:
    s: dict = {"data": list(daten)}
    if weiter:
        s["paging"] = {"next": f"https://graph.facebook.com/x?access_token={TOKEN}", "cursors": {"after": weiter}}
    return s


@pytest.fixture
def abruf(wp_cli, funktion):
    import base64
    leeren = ("foreach ( get_posts( array( 'post_type' => 'tamil_ig', 'post_status' => array( 'publish', 'draft', 'trash' ), 'numberposts' => -1, 'fields' => 'ids' ) ) as $id ) { tamil_site_ig_loeschen( $id ); }"
              " delete_option( 'tamil_site_ig_voll' ); delete_option( 'tamil_site_ig_stand' ); delete_option( 'rewrite_rules' );")
    funktion("instagram")
    wp_cli(leeren)

    def lauf(seiten: dict, voll: bool = False) -> dict:
        daten = base64.b64encode(json.dumps(seiten).encode()).decode()
        return json.loads(wp_cli(FAKE % (TOKEN, daten, "true" if voll else "false")))

    yield lauf
    wp_cli(leeren)


def test_abruf_blaettert_ohne_dubletten_und_ohne_token_in_adresse_oder_datenbank(abruf, wp_cli):
    seiten = {"": seite(medium(3), medium(2, "beitrag"), weiter="ZEIGER2"), "ZEIGER2": seite(medium(1))}
    eins = abruf(seiten)
    assert eins["stand"] | {"zeit": 0} == {"zeit": 0, "fehler": "", "neu": 3, "geloescht": 0, "voll": True}
    assert {(e["ig"], e["art"], e["titel"], e["status"], e["bild"]) for e in eins["eintraege"]} == {
        ("17900003", "reel", "Testeintrag 3", "publish", True), ("17900002", "beitrag", "Testeintrag 2", "publish", True),
        ("17900001", "reel", "Testeintrag 1", "publish", True)}
    assert next(e for e in eins["eintraege"] if e["ig"] == "17900003")["datum"] == "2026-12-04 10:00:00"
    graph = [a for a in eins["aufrufe"] if "graph.facebook.com" in a[0]]
    assert len(graph) == 2 and all(k == f"Bearer {TOKEN}" for _, k in graph)
    assert not any(TOKEN in u for u, _ in eins["aufrufe"]) and all(k == "" for u, k in eins["aufrufe"] if "cdninstagram" in u)
    zwei = abruf(seiten)
    assert zwei["stand"]["neu"] == 0 and len(zwei["eintraege"]) == 3, "keine Dubletten"
    assert len(zwei["aufrufe"]) == 1, "kurzer Lauf: erste Seite ohne Neues genügt"
    assert wp_cli(f"global $wpdb; echo (int) $wpdb->get_var( \"SELECT COUNT(*) FROM $wpdb->options WHERE option_value LIKE '%{TOKEN}%'\" );").strip() == "0"


def test_neues_kommt_dazu_und_auf_instagram_geloeschtes_verschwindet(abruf):
    abruf({"": seite(medium(1), medium(2))})
    neu = abruf({"": seite(medium(5), medium(2))})
    assert neu["stand"]["neu"] == 1
    voll = abruf({"": seite(medium(5), medium(2))}, voll=True)
    assert {e["ig"] for e in voll["eintraege"]} == {"17900005", "17900002"} and "17900001" not in str(voll["eintraege"])


@pytest.mark.parametrize("antwort,wort", [
    ({"status": 400, "error": {"code": 190, "message": f"Error validating access token {TOKEN}"}}, "ungültig"),
    ({"status": 500, "error": {"code": 2, "message": "x"}}, "HTTP 500"),
])
def test_fehler_laesst_den_letzten_stand_stehen_und_verraet_nichts(abruf, antwort, wort):
    abruf({"": seite(medium(1), medium(2))})
    kaputt = abruf({"": seite(medium(1), weiter="Z"), "Z": antwort}, voll=True)
    assert wort in kaputt["stand"]["fehler"] and TOKEN not in json.dumps(kaputt["gespeichert"])
    assert len(kaputt["eintraege"]) == 2 and not kaputt["stand"]["voll"], "halber Abgleich löscht nichts"
    leer = abruf({"": seite()}, voll=True)
    assert len(leer["eintraege"]) == 2, "ein leer gemeldetes Konto löscht nichts"


def test_uebersicht_meldet_fehler_und_ausbleibenden_abruf(abruf, wp_cli):
    """Ein abgelaufener Token steht auf der Startseite der Verwaltung, nicht nur in der Instagram-Liste."""
    zugang = f"define( 'META_IG_USER_ID', '178414' ); define( 'META_ZUGANG', '{TOKEN}' );"
    punkte = zugang + " echo wp_json_encode( wp_list_pluck( tamil_site_ig_uebersicht( array() ), 'text' ) );"
    abruf({"": seite(medium(1))})
    assert json.loads(wp_cli(punkte)) == []
    abruf({"": {"status": 400, "error": {"code": 190, "message": "x"}}})
    (text,) = json.loads(wp_cli(punkte))
    assert "nicht mehr abgerufen" in text and "META_ZUGANG erneuern" in text and TOKEN not in text
    alt = "update_option( 'tamil_site_ig_stand', array( 'zeit' => time() - DAY_IN_SECONDS, 'fehler' => '' ), false );"
    assert "kein Abruf" in json.loads(wp_cli(zugang + alt + punkte.replace(zugang, "")))[0]


def test_fremde_adressen_und_fehlende_bilder_erscheinen_nicht(abruf):
    r = abruf({"": seite(medium(1, permalink="https://boese.example/reel/X/"), medium(2, thumbnail_url="https://boese.example/a.jpg"),
                         medium(3, thumbnail_url="https://scontent.cdninstagram.com/kaputt.jpg"), medium(4))})
    assert {e["ig"]: e["status"] for e in r["eintraege"]} == {"17900002": "draft", "17900003": "draft", "17900004": "publish"}
    assert not any("boese" in u for u, _ in r["aufrufe"])
    nach = abruf({"": seite(medium(3), medium(4))})
    assert {e["ig"]: e["status"] for e in nach["eintraege"]}["17900003"] == "publish", "Bild nachgeholt"


def test_ohne_inhalte_und_ohne_schalter_ist_nichts_zu_sehen(abruf, wp, wp_cli):
    start = wp.get("/").text
    assert "t-reels" not in start and "/reels/" not in start
    assert wp.get("/reels/").status_code == 404
    abruf({"": seite(medium(1))})
    assert wp.get("/reels/").status_code == 200
    wp_cli("$f = (array) get_option( 'tamil_site_funktionen' ); $f['instagram'] = false; update_option( 'tamil_site_funktionen', $f );")
    assert "t-reels" not in wp.get("/").text
    assert wp.get("/reels/").status_code == 404


def test_bibliothek_filter_startseite_und_abspielen_erst_nach_klick(abruf, wp):
    from playwright.sync_api import expect, sync_playwright
    abruf({"": seite(*[medium(n) for n in range(1, 27)], medium(30, "beitrag"))})
    html = wp.get("/reels/").text
    assert "<title>Reels" in html and html.count("data-ig=") == 24 and "Reels (26)" in html and "Seite 1 von 2" in html
    assert wp.get("/reels/page/2/").text.count("data-ig=") == 2
    assert wp.get("/reels/?art=beitraege").text.count("data-ig=") == 1
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for breite, spalten in ((390, 2), (820, 3), (1280, 4)):
            s = b.new_page(viewport={"width": breite, "height": 850})
            fremd: list[str] = []
            s.route("**/*", lambda r: (fremd.append(r.request.url), r.fulfill(body="x", content_type="text/html")) if "127.0.0.1" not in r.request.url else r.continue_())
            s.goto(wp.url + "/reels/", wait_until="load")
            m = s.evaluate("""(() => { const k=[...document.querySelectorAll('.ig-raster > li')], y=k[0].getBoundingClientRect().top, r=k[0].querySelector('.rahmen').getBoundingClientRect();
                return { spalten: k.filter(e => e.getBoundingClientRect().top === y).length, quer: document.documentElement.scrollWidth - innerWidth, v: r.height / r.width }; })()""")
            assert m["spalten"] == spalten and m["quer"] <= 0 and abs(m["v"] - 16 / 9) < 0.02, m
            assert fremd == [], "vor dem Klick keine Anfrage an Dritte"
            s.locator("a[data-ig]").first.click()
            assert s.locator("dialog.ig-feld[open] iframe").get_attribute("src").startswith("https://www.instagram.com/reel/TEST")
            s.keyboard.press("Escape")
            expect(s.locator("dialog.ig-feld iframe")).to_have_count(0)  # „close“ kommt kurz nach dem Schließen
            s.close()
        s = b.new_page(viewport={"width": 1280, "height": 850})
        s.goto(wp.url + "/", wait_until="load")
        assert s.locator(".reels__reihe a[data-ig]").count() == 8
        v = s.locator(".reels__reihe .rahmen").first.bounding_box()
        assert 200 <= v["width"] <= 240 and abs(v["height"] / v["width"] - 16 / 9) < 0.02, v
        assert s.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
        assert s.locator(".mehr__paneel a", has_text="Reels").count() == 1
        b.close()
