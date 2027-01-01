"""Auskunft, Löschung auf Anfrage und Angaben für die Datenschutzerklärung (includes/datenschutz.php)."""

import json

ADRESSE = "auskunft-probe@example.test"

ANLEGEN = """global $wpdb; $mail = '%s';
    tamil_site_einsendung_speichern( array( 'art' => 'kontakt', 'name' => 'Probe Person', 'email' => strtoupper( $mail ), 'telefon' => '', 'felder' => array( 'nachricht' => 'Hallo' ),
        'einwilligung_fassung' => 'x', 'bild' => null, 'bild_recht' => false, 'ip_hash' => '' ) );
    tamil_site_vz_einsendung_speichern( array( 'typ' => 'neu', 'eintrag_id' => 0, 'einsender_name' => 'Probe Person', 'einsender_email' => $mail, 'berechtigung' => 'hinweis',
        'felder' => array( 'name' => 'Probeverein' ), 'anmerkung' => '', 'einwilligung_fassung' => 'x', 'ip_hash' => '' ) );
    foreach ( array( 'PROBE-BEZ' => 'bezahlt', 'PROBE-NIE' => 'fehlgeschlagen' ) as $nummer => $zahlung ) {
        $wpdb->insert( tamil_site_werbung_tabelle( 'buchungen' ), array( 'nummer' => $nummer, 'platz' => 'sidebar', 'laufzeit' => 7, 'start' => '2020-01-01', 'ende' => '2020-01-07', 'reserviert_bis' => '2020-01-01 00:00:00',
            'firma' => 'Probefirma', 'rechnungsadresse' => 'Weg 1', 'email' => $mail, 'zahlung' => $zahlung, 'ablehnungsgrund' => '', 'warnung' => '', 'erstellt_at' => gmdate( 'Y-m-d H:i:s' ) ) );
    }""" % ADRESSE
WEG = "global $wpdb; $wpdb->query( \"DELETE FROM \" . tamil_site_werbung_tabelle( 'buchungen' ) . \" WHERE nummer LIKE 'PROBE-%'\" );"


def test_auskunft_und_loeschung(wp_cli):
    try:
        r = json.loads(wp_cli(ANLEGEN + f"""
            $export = apply_filters( 'wp_privacy_personal_data_exporters', array() )['tamil-site']['callback'];
            $loeschen = apply_filters( 'wp_privacy_personal_data_erasers', array() )['tamil-site']['callback'];
            echo wp_json_encode( array( $export( '{ADRESSE}', 1 ), $loeschen( '{ADRESSE}', 1 ), $export( '{ADRESSE}', 1 ), $loeschen( 'keine-adresse', 1 ),
                $wpdb->get_row( "SELECT firma, email, rechnungsadresse FROM " . tamil_site_werbung_tabelle( 'buchungen' ) . " WHERE nummer = 'PROBE-NIE'", ARRAY_N ) ) );"""))
    finally:
        wp_cli(WEG)
    vorher, geloescht, nachher, fremd, geleert = r
    assert sorted(g["group_id"] for g in vorher["data"]) == ["tamil-einsendungen", "tamil-verzeichnis", "tamil-werbung", "tamil-werbung"]
    text = json.dumps(vorher["data"], ensure_ascii=False)
    assert "Hallo" in text and "Probeverein" in text and "Probefirma" in text and "hash" not in text.lower()
    assert geloescht["items_removed"] == 3 and geloescht["items_retained"] is True
    assert any("PROBE-BEZ" in m for m in geloescht["messages"]) and not any("PROBE-NIE" in m for m in geloescht["messages"])
    assert [g["group_id"] for g in nachher["data"]] == ["tamil-werbung"], "nur die bezahlte Buchung bleibt"
    assert geleert == ["", "", ""]
    assert fremd["items_removed"] == 0 and fremd["items_retained"] is False


def test_angaben_folgen_den_schaltern(wp_cli):
    r = json.loads(wp_cli("""$lesen = static function ( array $an ): string {
            add_filter( 'pre_option_tamil_site_funktionen', $f = static fn() => $an );
            $text = wp_json_encode( tamil_site_daten_angaben(), JSON_UNESCAPED_UNICODE );
            remove_filter( 'pre_option_tamil_site_funktionen', $f ); return $text; };
        echo wp_json_encode( array( $lesen( array() ), $lesen( array( 'werbung' => true, 'lesezahlen' => true ) ) ) );"""))
    assert "Stripe" not in r[0] and "Lesezahlen" not in r[0]
    assert "Stripe" in r[1] and "400 Tagen" in r[1]


def test_abschnitt_im_leitfaden(wp, wp_sitzung):
    html = wp_sitzung.get(wp.url + "/wp-admin/options-privacy.php?tab=policyguide", timeout=60).text
    assert "Tamil.de Website" in html and "tamil_stadt" in html
