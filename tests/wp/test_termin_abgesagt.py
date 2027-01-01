"""Abgesagte und verschobene Termine: Artikel, Kalender, Kalenderdatei, Google und Startseite."""

import re

import pytest


@pytest.fixture()
def termin(wp_cli):
    pid = wp_cli("""echo wp_insert_post( array( 'post_title' => 'Absageprobe qx Konzert', 'post_status' => 'publish', 'post_content' => '<p>Text</p>',
        'post_category' => array( (int) get_term_by( 'slug', 'events', 'category' )->term_id ), 'meta_input' => array( 'event_datum' => current_datetime()->modify( '+1 day' )->format( 'Y-m-d 19:00' ),
        'event_ort' => 'Halle, Köln', 'event_land' => 'DE', 'ticket_url' => 'https://tickets.example/qx' ) ) );""").strip()
    yield int(pid)
    wp_cli(f"wp_delete_post( {pid}, true );")


@pytest.mark.parametrize(("stand", "wort", "satz", "google"), [
    ("abgesagt", "Abgesagt", "Dieser Termin ist abgesagt.", "EventCancelled"),
    ("verschoben", "Verschoben", "ein neuer steht noch nicht fest", "EventPostponed"),
])
def test_stand_ueberall_sichtbar(wp, wp_cli, termin, stand, wort, satz, google):
    vorher = wp.get(f"/?p={termin}").text
    assert "EventScheduled" in vorher and "tickets.example" in vorher and "kalender=1" in vorher and "artikel__vorbei" not in vorher
    wp_cli(f"update_post_meta( {termin}, 'event_stand', '{stand}' );")
    html = wp.get(f"/?p={termin}").text
    assert satz in html and google in html and "kalender=1" not in html
    assert "tickets.example" not in re.sub(r"<script.*?</script>", "", html, flags=re.S)
    assert re.search(rf'data-grafik="termin"[^<]*<a[^>]*absageprobe-qx(?:(?!</li>).)*<time[^>]*>{wort}: ', wp.get("/events/").text, re.S)
    ics = wp.get("/termine.ics").text
    assert "STATUS:CANCELLED" in ics and f"SUMMARY:{wort}: Absageprobe qx" in ics
    assert wp_cli(f"echo in_array( {termin}, tamil_site_termine_sicher( 50 ), true ) ? 'ja' : 'nein', in_array( {termin}, tamil_woche_auswahl()['termine'], true ) ? 'ja' : 'nein';") == "neinnein"


def test_unbekannter_stand_wird_verworfen(wp_cli):
    assert wp_cli("echo '[' . tamil_site_sanitize_meta( 'quatsch', 'stand' ) . tamil_site_sanitize_meta( 'Abgesagt', 'stand' ) . ']';") == "[abgesagt]"
