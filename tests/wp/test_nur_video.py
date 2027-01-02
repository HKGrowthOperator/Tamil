"""Beitrag nur aus einem YouTube-Video: Das Video steht im großen Bild, nicht als zweites Feld darunter. Und nach einer
Kritik folgen in „Weiterlesen“ zwei andere Kritiken."""

import json

BOX = ('<div class="video-embed" data-video="ioA8hoTD8wo"><button type="button" class="video-load">Video laden</button>'
       '<p class="video-hint">YouTube-Video</p></div>')


def test_erkennung(wp_cli):
    r = json.loads(wp_cli(f"""$b = '{BOX}'; echo wp_json_encode( array( tamil_nur_video( $b ), tamil_nur_video( "\\n$b\\n" ), tamil_nur_video( $b . '<p>Text</p>' ),
        tamil_nur_video( '<p>Text</p>' . $b ), tamil_nur_video( $b . $b ), tamil_nur_video( str_replace( 'YouTube-Video</p>', 'x</p><img src="a.jpg">', $b ) ), tamil_nur_video( '' ) ) );"""))
    assert r == ["ioA8hoTD8wo", "ioA8hoTD8wo", "", "", "", "", ""]


def test_video_steht_einmal_im_bild(wp, wp_cli):
    pfad = wp_cli("echo wp_make_link_relative( get_permalink( get_page_by_path( 'a-r-rahman-live-mit-dir', OBJECT, 'post' ) ) );").strip()
    html = wp.get(pfad).text
    assert html.count('data-video="') == 1 and "artikel__figur--video" in html
    assert "Min. Lesezeit" not in html.split("artikel__leiste")[1].split("</div>")[0]
    assert "artikel__figur--video" not in wp.get("/was-ist-arwi-arabisch-tamil/").text


def test_nach_kritik_folgen_kritiken(wp_cli):
    r = json.loads(wp_cli("""$k = tamil_site_kritiken( 20 ); $r = tamil_related( $k[1], 4 ); $a = get_page_by_path( 'was-ist-arwi-arabisch-tamil', OBJECT, 'post' )->ID;
        echo wp_json_encode( array( count( $k ), count( array_intersect( $r, $k ) ), in_array( $k[0], $r, true ), count( $r ), count( array_intersect( tamil_related( $a, 4 ), $k ) ) ) );"""))
    assert r[0] >= 3 and r[1] >= 2 and r[2] and r[3] == 4 and r[4] == 0
