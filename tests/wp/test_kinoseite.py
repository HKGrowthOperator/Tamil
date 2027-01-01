"""Kino, Seite 1: Die Filme aus „Im Programm“ fehlen in „Aus dem Kinojahr“; trotzdem ist das Raster voll."""

import re


def test_kinojahr_hat_volle_reihen(wp, wp_cli):
    zahl = int(wp_cli("echo ( new WP_Query( array( 'category_name' => 'kino', 'posts_per_page' => 1 ) ) )->found_posts;"))
    filme = [int(i) for i in wp_cli("echo implode( ',', wp_list_pluck( tamil_kino_filme( TAMIL_KINO_PROGRAMM ), 'post' ) );").split(",") if i]
    html = wp.get("/category/kino/").text
    jahr = html[html.index('id="t-kinojahr"'):]
    jahr = jahr[: jahr.index("</section>")]
    karten = len(re.findall(r"<article\b", jahr))
    assert karten == min(12, zahl - len(filme))
    for i in filme:
        adresse = wp_cli(f"echo wp_parse_url( get_permalink( {i} ), PHP_URL_PATH );").strip()
        assert adresse not in jahr and adresse in html
    # Der RSS-Feed der Rubrik nennt die laufenden Filme weiterhin
    assert "<item>" in wp.get("/category/kino/feed/").text
