"""Code anderer Anbieter im Text lädt erst nach Klick (Theme inc/content-filters.php, tamil_fremdes_nach_klick)."""

import base64

import pytest


def _inhalt(wp_cli, html: str) -> str:
    return wp_cli(f"echo apply_filters( 'the_content', base64_decode( '{base64.b64encode(html.encode()).decode()}' ) );")


@pytest.mark.parametrize(("html", "drin", "weg"), [
    ('<iframe src="https://www.youtube.com/embed/ioA8hoTD8wo?rel=0" width="560"></iframe>', 'data-video="ioA8hoTD8wo"', "<iframe"),
    ('<p><iframe src="https://open.spotify.com/embed/track/1?a=1&amp;b=2"></iframe></p>',
     'data-quelle="https://open.spotify.com/embed/track/1?a=1&#038;b=2" data-name="spotify.com"', "<iframe"),
    ('<blockquote class="instagram-media" data-instgrm-permalink="https://www.instagram.com/reel/C9m4W9EtJn7/?utm_source=ig_embed"><a href="https://www.instagram.com/reel/C9m4W9EtJn7/">x</a></blockquote>'
     '<script async src="//www.instagram.com/embed.js"></script>', 'data-ig="https://www.instagram.com/reel/C9m4W9EtJn7/embed/"', "<script"),
    ('<blockquote class="tiktok-embed"><a href="https://www.tiktok.com/@x">@x</a></blockquote> <script async src="https://www.tiktok.com/embed.js"></script>', "tiktok-embed", "<script"),
    ("https://www.instagram.com/p/DhP9Q63o6O3/", 'data-ig="https://www.instagram.com/p/DhP9Q63o6O3/embed/"', "<iframe"),
])
def test_erst_nach_klick(wp_cli, html, drin, weg):
    aus = _inhalt(wp_cli, html)
    assert drin in aus and weg not in aus, aus


def test_eigenes_und_zitate_bleiben(wp_cli):
    html = '<blockquote><p>Siehe https://www.instagram.com/p/abc/ dort</p></blockquote><iframe src="/karte.html"></iframe><p><a href="#x"></a><a id="anker"></a>Text</p>'
    aus = _inhalt(wp_cli, html)
    assert "<blockquote>" in aus and '<iframe src="/karte.html">' in aus and "data-ig" not in aus
    assert '<a href="#x">' not in aus and '<a id="anker">' in aus
