<?php
/**
 * Datenschutz: Auskunft und Löschung auf Anfrage, technische Angaben für die Datenschutzerklärung.
 *
 * Werkzeuge → Personenbezogene Daten exportieren / löschen (Bordmittel von WordPress) kennen damit auch Einsendungen,
 * Vorschläge fürs Verzeichnis und Werbebuchungen einer E-Mail-Adresse.
 *
 * Einstellungen → Datenschutz → Leitfaden enthält einen Abschnitt „Tamil.de Website“: was die eingeschalteten
 * Bausteine speichern, wie lange, und wann etwas an andere Anbieter geht. Das sind Tatsachen aus dem Programm, kein
 * Rechtstext; den schreibt der Kunde.
 */

defined( 'ABSPATH' ) || exit;

// phpcs:disable WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- eigene Tabellen, seltene Anfrage

/**
 * Alles, was unter einer E-Mail-Adresse gespeichert ist.
 *
 * @return array{einsendungen:array<int,array<string,mixed>>,verzeichnis:array<int,array<string,mixed>>,werbung:array<int,array<string,mixed>>,eintraege:int[]}
 */
function tamil_site_daten_zu( string $email ): array {
	global $wpdb;
	$aus   = array(
		'einsendungen' => array(),
		'verzeichnis'  => array(),
		'werbung'      => array(),
		'eintraege'    => array(),
	);
	$email = strtolower( trim( $email ) );
	if ( ! is_email( $email ) ) {
		return $aus;
	}
	$stand = tamil_site_datenversion();
	if ( $stand >= 2 ) {
		$aus['einsendungen'] = (array) $wpdb->get_results( $wpdb->prepare( 'SELECT * FROM %i WHERE LOWER(email) = %s ORDER BY id', tamil_site_einsendung_tabelle(), $email ), ARRAY_A );
	}
	if ( $stand >= 3 ) {
		$aus['werbung'] = (array) $wpdb->get_results( $wpdb->prepare( 'SELECT * FROM %i WHERE LOWER(email) = %s ORDER BY id', tamil_site_werbung_tabelle( 'buchungen' ), $email ), ARRAY_A );
	}
	if ( $stand >= 4 ) {
		$aus['verzeichnis'] = (array) $wpdb->get_results( $wpdb->prepare( 'SELECT * FROM %i WHERE LOWER(einsender_email) = %s ORDER BY id', tamil_site_vz_tabelle(), $email ), ARRAY_A );
		$ids                = get_posts(
			array(
				'post_type'   => TAMIL_SITE_VZ_TYP,
				'post_status' => array( 'publish', 'draft', 'pending', 'private' ),
				'numberposts' => -1,
				'fields'      => 'ids',
			)
		);
		$aus['eintraege']   = array_values( array_filter( $ids, static fn( int $id ): bool => strtolower( (string) ( tamil_site_vz_eintrag_werte( $id )['email'] ?? '' ) ) === $email ) );
	}
	return $aus;
}

/**
 * Zeile einer Tabelle als Liste für den Export. Verwaltungsspalten bleiben weg, das Feld „felder“ (JSON) wird ausgepackt.
 *
 * @param array<string,mixed> $zeile Datensatz.
 * @return array<int,array{name:string,value:string}>
 */
function tamil_site_daten_export_zeile( array $zeile ): array {
	$felder = json_decode( (string) ( $zeile['felder'] ?? '' ), true );
	unset( $zeile['id'], $zeile['felder'], $zeile['ip_hash'], $zeile['kunden_hash'], $zeile['bild_sha256'], $zeile['bild_datei'], $zeile['pruefung'], $zeile['entscheidung'], $zeile['warnung'], $zeile['werbemittel_desktop'], $zeile['werbemittel_mobil'], $zeile['stripe_session'] );
	$aus = array();
	foreach ( $zeile + ( is_array( $felder ) ? $felder : array() ) as $name => $wert ) {
		$wert = is_array( $wert ) ? implode( ', ', array_map( static fn( $w ): string => is_scalar( $w ) ? (string) $w : (string) wp_json_encode( $w ), $wert ) ) : (string) $wert;
		if ( '' !== $wert ) {
			$aus[] = array(
				'name'  => ucfirst( str_replace( '_', ' ', (string) $name ) ),
				'value' => $wert,
			);
		}
	}
	return $aus;
}

/**
 * Auskunft: alle Datensätze zu einer Adresse.
 *
 * @return array{data:array<int,array<string,mixed>>,done:bool}
 */
function tamil_site_daten_export( string $email ): array {
	$daten  = tamil_site_daten_zu( $email );
	$titel  = array(
		'einsendungen' => __( 'Einsendungen', 'tamil-site' ),
		'verzeichnis'  => __( 'Vorschläge für das Verzeichnis', 'tamil-site' ),
		'werbung'      => __( 'Werbebuchungen', 'tamil-site' ),
	);
	$export = array();
	foreach ( $titel as $art => $name ) {
		foreach ( $daten[ $art ] as $zeile ) {
			$export[] = array(
				'group_id'    => 'tamil-' . $art,
				'group_label' => $name,
				'item_id'     => 'tamil-' . $art . '-' . $zeile['id'],
				'data'        => tamil_site_daten_export_zeile( $zeile ),
			);
		}
	}
	foreach ( $daten['eintraege'] as $id ) {
		$export[] = array(
			'group_id'    => 'tamil-eintraege',
			'group_label' => __( 'Einträge im Verzeichnis', 'tamil-site' ),
			'item_id'     => 'tamil-eintrag-' . $id,
			'data'        => tamil_site_daten_export_zeile( array( 'name' => get_the_title( $id ) ) + (array) tamil_site_vz_eintrag_werte( $id ) ),
		);
	}
	return array(
		'data' => $export,
		'done' => true,
	);
}

/**
 * Löschung auf Anfrage. Bezahlte Buchungen bleiben (Buchungsunterlagen), öffentliche Einträge löscht die Redaktion
 * selbst; beides steht in der Meldung.
 *
 * @return array{items_removed:int,items_retained:bool,messages:string[],done:bool}
 */
function tamil_site_daten_loeschen( string $email ): array {
	global $wpdb;
	$daten = tamil_site_daten_zu( $email );
	$weg   = 0;
	$text  = array();
	foreach ( $daten['einsendungen'] as $z ) {
		if ( '' !== (string) $z['bild_datei'] ) {
			$pfad = tamil_site_einsendung_bildordner() . basename( (string) $z['bild_datei'] );
			if ( is_file( $pfad ) ) {
				wp_delete_file( $pfad );
			}
		}
		if ( $wpdb->delete( tamil_site_einsendung_tabelle(), array( 'id' => (int) $z['id'] ) ) ) {
			++$weg;
			tamil_site_einsendung_protokoll( 'geloescht', (string) $z['vorgangsnummer'], 'auf Anfrage' );
		}
	}
	foreach ( $daten['verzeichnis'] as $z ) {
		if ( $wpdb->delete( tamil_site_vz_tabelle(), array( 'id' => (int) $z['id'] ) ) ) {
			++$weg;
			tamil_site_vz_protokoll( 'geloescht', (string) $z['vorgangsnummer'], 0, 'auf Anfrage' );
		}
	}
	if ( $weg ) {
		$text[] = __( 'Im Cockpit kann noch eine Kopie der Einsendungen liegen. Dort bitte ebenfalls löschen.', 'tamil-site' );
	}
	$bleibt = array();
	foreach ( $daten['werbung'] as $b ) {
		if ( 'fehlgeschlagen' !== $b['zahlung'] ) {
			$bleibt[] = (string) $b['nummer'];
			continue;
		}
		tamil_site_werbung_bilder_loeschen( (int) $b['id'] );
		$leer = array_fill_keys( array( 'firma', 'ansprechperson', 'rechnungsadresse', 'email', 'telefon', 'ust_id', 'kunden_hash' ), '' );
		if ( $wpdb->update( tamil_site_werbung_tabelle( 'buchungen' ), $leer, array( 'id' => (int) $b['id'] ) ) ) {
			++$weg;
			tamil_site_werbung_protokoll( (int) $b['id'], tamil_site_werbung_wer(), 'Personendaten auf Anfrage gelöscht' );
		}
	}
	if ( $bleibt ) {
		/* translators: %s: Buchungsnummern */
		$text[] = sprintf( __( 'Werbebuchungen mit laufender oder erfolgter Zahlung bleiben (Buchungsunterlagen): %s.', 'tamil-site' ), implode( ', ', $bleibt ) );
	}
	if ( $daten['eintraege'] ) {
		/* translators: %s: Namen der Einträge */
		$text[] = sprintf( __( 'Öffentliche Einträge im Verzeichnis mit dieser Adresse bitte selbst prüfen und löschen: %s.', 'tamil-site' ), implode( ', ', array_map( 'get_the_title', $daten['eintraege'] ) ) );
	}
	if ( $weg ) {
		$text[] = __( 'In den nächtlichen Sicherungen verschwinden die Daten nach spätestens sieben Tagen.', 'tamil-site' );
	}
	return array(
		'items_removed'  => $weg,
		'items_retained' => $bleibt || $daten['eintraege'],
		'messages'       => $text,
		'done'           => true,
	);
}
// phpcs:enable WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching

add_filter(
	'wp_privacy_personal_data_exporters',
	static function ( array $liste ): array {
		$liste['tamil-site'] = array(
			'exporter_friendly_name' => __( 'Tamil.de Website', 'tamil-site' ),
			'callback'               => 'tamil_site_daten_export',
		);
		return $liste;
	}
);
add_filter(
	'wp_privacy_personal_data_erasers',
	static function ( array $liste ): array {
		$liste['tamil-site'] = array(
			'eraser_friendly_name' => __( 'Tamil.de Website', 'tamil-site' ),
			'callback'             => 'tamil_site_daten_loeschen',
		);
		return $liste;
	}
);

/**
 * Was die Website tatsächlich speichert und weitergibt, nach eingeschalteten Bausteinen.
 *
 * @return array<string,string[]> Überschrift → Sätze.
 */
function tamil_site_daten_angaben(): array {
	$an    = static fn( string $f ): bool => tamil_site_funktion_an( $f );
	$aus   = array(
		__( 'Beim Lesen', 'tamil-site' )    => array(
			__( 'Schriften, Bilder und Skripte kommen vom eigenen Server. Beim Öffnen einer Seite wird kein fremder Dienst geladen und kein Cookie gesetzt.', 'tamil-site' ),
			__( 'Ausnahme: Trägt die Redaktion unter Werbung fertigen Code eines anderen Anbieters ein, lädt dieser Code von dort. Dann gehört der Anbieter in den Text.', 'tamil-site' ),
			__( 'Gemerkte Artikel („Merken“, Seite /gemerkt/) bleiben im Browser (localStorage „tamil_gemerkt“) und gehen nicht an den Server.', 'tamil-site' ),
			__( 'Die Auswahl einer Stadt auf der Startseite bleibt im Browser (localStorage „tamil_stadt“) und geht nicht an den Server.', 'tamil-site' ),
			__( 'Die Knöpfe zum Teilen (WhatsApp, Facebook und andere) sind einfache Links. Daten gehen erst nach dem Klick an den Anbieter.', 'tamil-site' ),
			__( 'Der Webserver kann Zugriffe mit IP-Adresse protokollieren. Wie lange, legt der Betreiber des Servers fest; bitte dort erfragen.', 'tamil-site' ),
		),
		__( 'Videos und TV', 'tamil-site' ) => array(
			$an( 'zustimmung' )
				? __( 'Videos von YouTube (youtube-nocookie.com), Instagram und TV-Streams laden erst nach Zustimmung oder Klick. Dann erhält der Anbieter die IP-Adresse. Die Zustimmung bleibt sechs Monate im Browser.', 'tamil-site' )
				: __( 'Videos von YouTube (youtube-nocookie.com), Instagram und TV-Streams laden erst nach einem Klick. Dann erhält der Anbieter die IP-Adresse.', 'tamil-site' ),
		),
	);
	$fremd = array_unique( wp_list_pluck( wp_list_filter( tamil_site_links_offen(), array( 'art' => 'fremdbild' ) ), 'id' ) );
	if ( $fremd ) {
		/* translators: %s: Titel von Beiträgen */
		$aus[ __( 'Noch zu erledigen', 'tamil-site' ) ] = array( sprintf( __( 'Diese Beiträge laden Bilder direkt von anderen Websites, die dabei die IP-Adresse der Leser erfahren: %s. Unter Werkzeuge → Umzug und alte Adressen lassen sie sich in die eigene Mediathek holen.', 'tamil-site' ), implode( ', ', array_map( 'get_the_title', $fremd ) ) ) );
	}
	if ( $an( 'instagram' ) ) {
		$aus[ __( 'Instagram-Beiträge', 'tamil-site' ) ] = array( __( 'Texte und Vorschaubilder des eigenen Kontos holt der Server selbst und zeigt sie von hier. Besucher haben dabei keinen Kontakt mit Instagram.', 'tamil-site' ) );
	}
	if ( $an( 'lesezahlen' ) ) {
		/* translators: %d: Tage */
		$aus[ __( 'Lesezahlen', 'tamil-site' ) ] = array( sprintf( __( 'Gezählt wird, wie oft ein Artikel an einem Tag gelesen wurde und aus welcher Richtung (zum Beispiel Google oder WhatsApp). Ohne Cookie, ohne IP-Adresse, ohne Wiedererkennung. Die Zahlen werden nach %d Tagen gelöscht.', 'tamil-site' ), TAMIL_SITE_LESEN_TAGE ), /* translators: %d: Tage */ sprintf( __( 'Bleibt eine Suche auf der Website ohne Ergebnis, wird das Suchwort %d Tage lang gezählt, ohne Angabe, wer gesucht hat.', 'tamil-site' ), TAMIL_SITE_SUCHE_LEER_TAGE ) );
	}
	if ( $an( 'einreichungen' ) ) {
		$aus[ __( 'Formulare (Event, Beitrag, Kooperation, Werbung, Kontakt)', 'tamil-site' ) ] = array(
			__( 'Gespeichert werden Name, E-Mail-Adresse, auf Wunsch Telefonnummer, die Angaben im Formular, ein Bild und der Zeitpunkt der Einwilligung. Es wird keine E-Mail verschickt.', 'tamil-site' ),
			/* translators: 1, 2: Tage */
			sprintf( __( 'Gelöscht wird %1$d Tage nach Abschluss, Spam nach %2$d Tagen, nie bearbeitete Einsendungen spätestens 90 Tage nach Eingang.', 'tamil-site' ), TAMIL_SITE_EINSENDUNG_FRIST_TAGE, TAMIL_SITE_EINSENDUNG_SPAM_TAGE ),
			/* translators: %d: Stunden */
			sprintf( __( 'Gegen Missbrauch bleibt ein nicht zurückrechenbarer Wert aus der IP-Adresse %d Stunden gespeichert.', 'tamil-site' ), TAMIL_SITE_EINSENDUNG_IP_STUNDEN ),
			__( 'Die Redaktion bearbeitet die Einsendungen im Cockpit; dafür holt das Cockpit eine Kopie ab.', 'tamil-site' ),
		);
	}
	if ( $an( 'verzeichnis' ) ) {
		/* translators: %d: Tage */
		$aus[ __( 'Verzeichnis', 'tamil-site' ) ] = array( sprintf( __( 'Wer einen Eintrag vorschlägt, hinterlässt Name und E-Mail-Adresse. Sie werden nicht veröffentlicht und %d Tage nach Eingang gelöscht. Öffentlich sind nur die freigegebenen Angaben zum Betrieb, Verein oder Tempel.', 'tamil-site' ), TAMIL_SITE_VZ_FRIST_TAGE ) );
	}
	if ( $an( 'werbung' ) ) {
		$aus[ __( 'Werbebuchung', 'tamil-site' ) ] = array(
			__( 'Gespeichert werden Firma, Ansprechperson, Rechnungsadresse, E-Mail-Adresse, Telefon, Umsatzsteuer-Nummer und die Werbemittel. Ein technisch nötiges Cookie hält die Buchung offen und öffnet später die Übersicht (bis 30 Tage).', 'tamil-site' ),
			__( 'Die Zahlung läuft über Stripe. Kartendaten sieht und speichert diese Website nicht.', 'tamil-site' ),
			/* translators: %d: Tage */
			sprintf( __( 'Nie bezahlte Buchungen verlieren nach %d Tagen alle Personendaten, bezahlte bleiben als Buchungsunterlagen.', 'tamil-site' ), TAMIL_SITE_WERBUNG_FRIST_UNBEZAHLT_TAGE ),
			__( 'Einblendungen und Klicks gebuchter Anzeigen werden je Tag gezählt. Damit niemand doppelt zählt, bleibt bis zu einen Tag ein nicht zurückrechenbarer Wert aus der IP-Adresse gespeichert.', 'tamil-site' ),
		);
	}
	$aus[ __( 'Anmeldung und Sicherung', 'tamil-site' ) ] = array(
		__( 'Nur wer sich in der Verwaltung anmeldet, erhält Cookies von WordPress. Nach mehreren falschen Passwörtern wird kurz ein nicht zurückrechenbarer Wert aus der IP-Adresse gespeichert.', 'tamil-site' ),
		__( 'Jede Nacht entsteht eine Kopie der Datenbank auf demselben Server; die letzten sieben bleiben.', 'tamil-site' ),
	);
	return $aus;
}

/**
 * Abschnitt im Leitfaden von WordPress.
 */
function tamil_site_daten_leitfaden(): void {
	if ( ! function_exists( 'wp_add_privacy_policy_content' ) ) {
		return;
	}
	$html = '<p class="privacy-policy-tutorial">' . esc_html__( 'Technische Angaben zu den Bausteinen, die gerade eingeschaltet sind, als Zuarbeit für den Text der Datenschutzerklärung. Kein Rechtstext.', 'tamil-site' ) . '</p>';
	foreach ( tamil_site_daten_angaben() as $titel => $saetze ) {
		$html .= '<h3>' . esc_html( $titel ) . '</h3><ul><li>' . implode( '</li><li>', array_map( 'esc_html', $saetze ) ) . '</li></ul>';
	}
	wp_add_privacy_policy_content( 'Tamil.de Website', $html );
}
add_action( 'admin_init', 'tamil_site_daten_leitfaden' );
