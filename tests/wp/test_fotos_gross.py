"""Fotos im Artikel groß ansehen: Skript nur, wo es Bilder gibt; Galerie-Block mit vollen Breiten (assets/js/bilder.js)."""

import pytest
import requests


@pytest.mark.parametrize(("inhalt", "da"), [('<p>Text</p><img src="/x.jpg" alt="">', True), ("<p>Nur Text</p>", False)])
def test_skript_nur_mit_bildern(wp, wp_cli, inhalt, da):
    nr = wp_cli(f"echo wp_insert_post( array( 'post_title' => 'qx Foto', 'post_status' => 'publish', 'post_content' => '{inhalt}' ) );")
    try:
        assert ("assets/js/bilder.js" in requests.get(f"{wp.url}/?p={nr}", timeout=30).text) is da
    finally:
        wp_cli(f"wp_delete_post( {nr}, true );")
