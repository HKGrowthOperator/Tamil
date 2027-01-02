"""Recipe im Schema (includes/rezept.php): nur was sichtbar im Text steht."""

import json


def _lesen(wp_cli, inhalt: str):
    return json.loads(wp_cli(f"echo wp_json_encode( tamil_site_rezept_lesen( {json.dumps(inhalt, ensure_ascii=False)} ) );") or "null")


def test_vorlage_des_themes_wird_gelesen(wp_cli):
    r = json.loads(wp_cli("ob_start(); include get_theme_file_path( 'patterns/rezept.php' ); echo wp_json_encode( tamil_site_rezept_lesen( ob_get_clean() ) );"))
    assert r["zutaten"] == ["[Menge und Zutat]"] * 3
    assert r["schritte"] == ["[Erster Schritt]", "[Nächster Schritt]"]  # ohne Tipp
    assert r["menge"] == ""


def test_von_hand_geschrieben_mehrere_oder_unvollstaendig(wp_cli):
    hand = "<p>Reicht für 4 Personen.</p><p><strong>Zutaten:</strong></p><ul><li>Milch</li><li>Reis &amp; Zucker</li></ul><h3>Zubereitung:</h3><p>Kochen.</p><p>Rühren.</p><h3>Dazu passt</h3><p>Tee.</p>"
    assert _lesen(wp_cli, hand) == {"zutaten": ["Milch", "Reis & Zucker"], "schritte": ["Kochen.", "Rühren."], "menge": "4 Personen"}
    assert _lesen(wp_cli, hand + hand) is None  # zwei Rezepte: keins davon ist „das“ Rezept
    assert _lesen(wp_cli, "<p>Die Zutaten sind Reis und Milch, die Zubereitung dauert.</p>") is None


def test_rezept_steht_neben_dem_artikel(wp, wp_cli):
    pid = wp_cli("""$mit = get_posts( array( 'meta_key' => '_thumbnail_id', 'numberposts' => 20 ) ); $bild = 0;
        foreach ( $mit as $p ) { if ( wp_get_attachment_image_src( (int) get_post_thumbnail_id( $p ) ) ) { $bild = (int) get_post_thumbnail_id( $p ); } }
        $id = wp_insert_post( array( 'post_title' => 'Testfall Rezept', 'post_status' => 'publish', 'post_content' => '<h3>Zutaten</h3><ul><li>A</li><li>B</li></ul><h3>Zubereitung</h3><ol><li>Kochen.</li></ol>' ) );
        set_post_thumbnail( $id, $bild ); echo $id;""")
    try:
        html = wp.get(f"/?p={pid}").text
        assert '"@type":"Recipe"' in html and '"@type":"NewsArticle"' in html and '"recipeIngredient":["A","B"]' in html
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")


def test_marke_rezept_nur_wo_eins_steht(wp_cli):
    """Karten der Küche sagen „Rezept“ nur bei Zutaten und Zubereitung; auch bei zweien im Beitrag (Google bekommt dann keins)."""
    eins = "<h3>Zutaten:</h3><ul><li>Mehl</li><li>Salz</li></ul><h3>Zubereitung:</h3><p>Kneten.</p>"
    r = json.loads(wp_cli(f"""$r = array(); foreach ( array( '<p>Dosa ist ein Gericht.</p>', '{eins}', '{eins}{eins}' ) as $t ) {{
        $p = wp_insert_post( array( 'post_title' => 'Qr Küche', 'post_content' => $t, 'post_status' => 'publish' ) ); wp_set_object_terms( $p, 'kueche', 'category' );
        $r[] = array( str_contains( tamil_meta( $p ), '>Rezept<' ), null !== tamil_site_rezept_lesen( $t ) ); wp_delete_post( $p, true ); }} echo wp_json_encode( $r );"""))
    assert r == [[False, False], [True, True], [True, False]]


def test_listen_zum_mitkochen(wp, wp_cli):
    """Zutatenlisten ohne Vorlage werden erkannt; die Personenzahl gilt nur für das Rezept, bei dem sie steht."""
    inhalt = ("<p><strong><br>Zutaten:</strong></p><ul><li>500 g Mehl</li><li>Salz</li></ul><h3>Zubereitung:</h3><p>Kneten.</p>"
              "<p>Kothu Rotti für 4 Personen:</p><h3>Zutaten:</h3><ul class=\"wp-block-list\"><li>6 Rotti</li><li>ein Ei</li></ul><h3>Zubereitung:</h3><p>Braten.</p><h3>Dazu</h3><ul><li>Tee</li></ul>")
    pid = wp_cli(f"echo wp_insert_post( array( 'post_title' => 'Testfall Mitkochen', 'post_status' => 'publish', 'post_content' => '{inhalt}' ) );").strip()
    try:
        html = wp.get(f"/?p={pid}").text.replace("\n<li>", "<li>")
        assert '<ul class="rezept-zutaten" id="rezept"><li>500 g Mehl' in html
        assert '<ul class="rezept-zutaten wp-block-list" data-menge="4" data-einheit="Personen"><li>6 Rotti' in html
        assert "<ul><li>Tee" in html and "assets/js/rezept.js" in html
    finally:
        wp_cli(f"wp_delete_post( {pid}, true );")
    assert "assets/js/rezept.js" not in wp.get("/dosa/").text
