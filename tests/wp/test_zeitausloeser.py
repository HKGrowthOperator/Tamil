"""Geplantes läuft im Container über den eigenen Apache, sonst wie von WordPress vorgesehen."""

import json

FRAGE = (
    "{env} echo wp_json_encode( apply_filters( 'cron_request', array( 'url' => 'https://tamil.example:8443/wp-cron.php?doing_wp_cron=1.5',"
    " 'key' => '1.5', 'args' => array( 'timeout' => 0.01 ) ), '1.5' ) );"
)


def test_im_container_direkt_an_den_eigenen_server(wp_cli):
    r = json.loads(wp_cli(FRAGE.format(env="putenv( 'WP_URL_PUBLIC=https://tamil.example:8443' );")))
    assert r["url"] == "http://127.0.0.1/wp-cron.php?doing_wp_cron=1.5"
    assert r["args"] == {"timeout": 0.01, "headers": {"Host": "tamil.example:8443"}}


def test_anderswo_unveraendert(wp_cli):
    r = json.loads(wp_cli(FRAGE.format(env="putenv( 'WP_URL_PUBLIC' );")))
    assert r["url"].startswith("https://tamil.example:8443/wp-cron.php") and "headers" not in r["args"]


def test_uebersicht_meldet_liegengebliebenes(wp_cli):
    lauf = (
        "wp_set_current_user( get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) )[0] );"
        " foreach ( array( 7200, 60 ) as $alt ) {{ add_filter( 'pre_option_cron', $f = fn() => array( time() - $alt => array(), 'version' => 2 ) );"
        " echo (int) str_contains( wp_json_encode( tamil_site_cron_uebersicht( array() ), JSON_UNESCAPED_UNICODE ), 'Geplantes läuft nicht' );"
        " remove_filter( 'pre_option_cron', $f ); }}"
    ).replace("{{", "{").replace("}}", "}")
    assert wp_cli(lauf).strip() == "10"
