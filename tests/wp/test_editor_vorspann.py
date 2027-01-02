"""Vorspann in der Seitenleiste des Editors: schreibt in das Feld des Kastens unten und wird mit dem Beitrag gespeichert."""

import os

import pytest


def test_vorspann_in_der_seitenleiste(wp, wp_cli):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    url = wp_cli("echo home_url();").strip()
    name, wort = "probe_editor", "pw-" + os.urandom(8).hex()
    nutzer = wp_cli(f"$u = wp_insert_user( array( 'user_login' => '{name}', 'user_pass' => '{wort}', 'role' => 'editor' ) ); echo is_wp_error( $u ) ? 0 : $u;").strip()
    beitrag = wp_cli(f"echo wp_insert_post( array( 'post_title' => 'Editorprobe', 'post_content' => '<!-- wp:paragraph --><p>Text.</p><!-- /wp:paragraph -->', 'post_status' => 'draft', 'post_author' => {nutzer} ) );").strip()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            s = b.new_page(viewport={"width": 1300, "height": 950})
            s.goto(url + "/wp-login.php")
            s.fill("#user_login", name)
            s.fill("#user_pass", wort)
            s.click("#wp-submit")
            s.wait_for_url("**/wp-admin/**")
            s.goto(url + f"/wp-admin/post.php?post={beitrag}&action=edit")
            feld = s.locator(".editor-sidebar textarea").first  # offen, ohne etwas anzuklicken
            feld.wait_for(timeout=20000)
            s.keyboard.press("Escape")  # Begrüßung von WordPress
            feld.fill("Aus der Seitenleiste.")
            assert s.locator("#tamil-site-standfirst").input_value() == "Aus der Seitenleiste."
            s.keyboard.press("Control+s")
            s.wait_for_function("() => ! wp.data.select('core/edit-post').isSavingMetaBoxes() && ! wp.data.select('core/editor').isSavingPost()")
            s.wait_for_timeout(1500)
            b.close()
        assert wp_cli(f"echo get_post_meta( {beitrag}, 'standfirst', true );").strip() == "Aus der Seitenleiste."
    finally:
        wp_cli(f"wp_delete_post( {beitrag}, true ); require_once ABSPATH . 'wp-admin/includes/user.php'; wp_delete_user( {nutzer} );")
