<?php
/**
 * Customizer-Abschnitt „Tamil.de“: Kontakt, Social, Texte, Startseite, Production, TV.
 *
 * Kontaktdaten sind standardmäßig leer und erscheinen erst, wenn sie eingetragen sind – keine Beispielnummern live.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Felder: Schlüssel → [Bereich, Beschriftung, Typ, Standard]. Typen: text, textarea, email, url, number, checkbox,
 * date (JJJJ-MM-TT, tamil_sanitize_datum()).
 *
 * @return array<string,array{0:string,1:string,2:string,3:string}>
 */
function tamil_customizer_felder(): array {
	return array(
		'tagline'                 => array( 'allgemein', __( 'Unterzeile im Kopf', 'tamil' ), 'text', 'Nachrichten, Kino und Community für Tamilen in DE, AT und CH' ),
		'ueber_uns'               => array( 'allgemein', __( 'Über Tamil.de (Footer)', 'tamil' ), 'textarea', 'Tamil.de ist eine Plattform für deutschsprachige Tamilen in Deutschland, der Schweiz und Österreich: Nachrichten aus der tamilischen Welt, Kino, Veranstaltungen, Feste und praktische Hinweise.' ),
		'org'                     => array( 'allgemein', __( 'Betreiber (Footer, Impressum)', 'tamil' ), 'text', 'KBS Management GmbH' ),
		'autor_name'              => array( 'allgemein', __( 'Autorenbox: Name', 'tamil' ), 'text', 'Redaktion Tamil.de' ),
		'autor_text'              => array( 'allgemein', __( 'Autorenbox: Text', 'tamil' ), 'textarea', 'Die Redaktion schreibt über die tamilische Community im deutschsprachigen Raum, auf Deutsch, mit Blick auf Deutschland, Österreich und die Schweiz.' ),
		'telefon'                 => array( 'kontakt', __( 'Telefon', 'tamil' ), 'text', '' ),
		'email'                   => array( 'kontakt', __( 'E-Mail', 'tamil' ), 'email', '' ),
		'feste'                   => array( 'allgemein', __( 'Tamilische Feste ergänzen oder berichtigen (eine Zeile je Fest: JJJJ-MM-TT | Name, z. B. 2028-01-15 | Thai Pongal)', 'tamil' ), 'textarea', '' ),
		'whatsapp'                => array( 'kontakt', __( 'WhatsApp-Nummer (international, z. B. +49 170 …)', 'tamil' ), 'text', '' ),
		'adresse'                 => array( 'kontakt', __( 'Anschrift (eine Zeile pro Zeile)', 'tamil' ), 'textarea', '' ),
		'antwortzeit'             => array( 'kontakt', __( 'Antwortzeit', 'tamil' ), 'text', '' ),
		'kontakt_formular'        => array( 'kontakt', __( 'Kontaktformular (Shortcode eines Formular-Plugins)', 'tamil' ), 'text', '' ),
		'event_formular'          => array( 'kontakt', __( 'Formular „Termin einreichen“ (Shortcode)', 'tamil' ), 'text', '' ),
		'social_whatsapp'         => array( 'social', __( 'WhatsApp-Kanal', 'tamil' ), 'url', 'https://whatsapp.com/channel/0029VaFIN43KWEKo3BGoE13t' ),
		'social_instagram'        => array( 'social', __( 'Instagram', 'tamil' ), 'url', 'https://www.instagram.com/tamil_de/' ),
		'social_facebook'         => array( 'social', __( 'Facebook', 'tamil' ), 'url', '' ),
		'social_youtube'          => array( 'social', __( 'YouTube', 'tamil' ), 'url', '' ),
		'aufmacher_id'            => array( 'start', __( 'Aufmacher (Beitrags-ID, leer = neuester markierter Beitrag mit Bild aus den letzten sieben Tagen, sonst neuestes Foto)', 'tamil' ), 'number', '' ),
		'aufmacher_bis'           => array( 'start', __( 'Aufmacher gilt bis (einschließlich dieses Tages)', 'tamil' ), 'date', '' ),
		'rezept_id'               => array( 'start', __( 'Rezept der Woche (Beitrags-ID, leer = neuestes aus „Küche“)', 'tamil' ), 'number', '' ),
		'rezept_kicker'           => array( 'start', __( 'Rezept: Überschrift des Bands', 'tamil' ), 'text', 'Rezept der Woche' ),
		'production_tag'          => array( 'production', __( 'Schlagwort der Konzertbeiträge', 'tamil' ), 'text', 'production' ),
		'production_titel'        => array( 'production', __( 'Titel', 'tamil' ), 'text', 'Tamil.de Production' ),
		'production_claim'        => array( 'production', __( 'Claim', 'tamil' ), 'textarea', 'Die Konzertreihe „Live mit dir!“: Tamil.de holt die großen Namen der tamilischen Musik nach Deutschland.' ),
		'production_text'         => array( 'production', __( 'Text', 'tamil' ), 'textarea', 'A.R. Rahman, Ilaiyaraaja, Anirudh und Santhosh Narayanan standen oder stehen mit Tamil.de Production auf deutschen Bühnen. Hier stehen alle Konzerte, Tickets, Saalpläne und Antworten auf die häufigsten Fragen rund um den Konzertbesuch.' ),
		'production_ticket_label' => array( 'production', __( 'Ticket-Knopf: Beschriftung', 'tamil' ), 'text', 'Tickets' ),
		'production_ticket_url'   => array( 'production', __( 'Ticket-Knopf: Link', 'tamil' ), 'url', '' ),
		'production_ticket_bis'   => array( 'production', __( 'Ticket-Knopf: letzter Tag (meist der Konzerttag; ohne Tag und danach gibt es keinen Knopf)', 'tamil' ), 'date', '' ),
		'startseiten_proben'      => array( 'start', __( 'Startseiten-Proben (vier Entwürfe zum Vergleichen, nur über /?probe=cover, /?probe=news, /?probe=community und /?probe=ausgabe; nirgends verlinkt, nicht für Suchmaschinen)', 'tamil' ), 'checkbox', '' ),
		'tv_text'                 => array( 'tv', __( 'Einleitung', 'tamil' ), 'textarea', 'Tamilisches Fernsehen im Browser. Die Streams starten erst nach Klick.' ),
		'tv_sender'               => array( 'tv', __( 'Sender (eine Zeile pro Sender: Name | Stream-Adresse .m3u8)', 'tamil' ), 'textarea', '' ),
	);
}

/**
 * Wert aus dem Customizer, sonst Standard.
 */
function tamil_opt( string $key ): string {
	$felder   = tamil_customizer_felder();
	$standard = $felder[ $key ][3] ?? '';
	return (string) get_theme_mod( 'tamil_' . $key, $standard );
}

/**
 * Schalter im Customizer: „1“ oder leer.
 *
 * @param mixed $wert Eingabe.
 */
function tamil_sanitize_schalter( $wert ): string {
	return ! empty( $wert ) && 'false' !== $wert ? '1' : '';
}

/**
 * Datum im Customizer: „JJJJ-MM-TT“ (so liefert es das Datumsfeld) oder leer.
 *
 * @param mixed $wert Eingabe.
 */
function tamil_sanitize_datum( $wert ): string {
	$wert = is_scalar( $wert ) ? trim( (string) $wert ) : '';
	if ( ! preg_match( '/^(\d{4})-(\d{2})-(\d{2})$/', $wert, $m ) || ! wp_checkdate( (int) $m[2], (int) $m[3], (int) $m[1], $wert ) ) {
		return '';
	}
	return $wert;
}

/**
 * Hinweistext unter einem Feld (leer = keiner). Am Aufmacher steht die Verfallsregel und, wenn das gesetzte Cover
 * abgelaufen ist, seit wann die Startseite wieder selbst wählt (tamil_cover_manuell(), inc/queries.php).
 */
function tamil_customizer_hinweis( string $key ): string {
	if ( 'aufmacher_bis' === $key ) {
		/* translators: %d: Tage */
		return sprintf( __( 'Leer: Der Aufmacher gilt höchstens %d Tage ab dem Eintragen der Beitrags-ID. Danach wählt die Startseite wieder selbst den neuesten Beitrag mit Foto.', 'tamil' ), TAMIL_COVER_TAGE );
	}
	if ( 'aufmacher_id' === $key ) {
		$cover = tamil_cover_manuell();
		if ( $cover['id'] && $cover['abgelaufen'] ) {
			/* translators: %s: Datum und Uhrzeit */
			return sprintf( __( 'Achtung: Dieser Aufmacher ist seit %s abgelaufen und steht nicht mehr auf der Startseite. Neues Datum unter „Aufmacher gilt bis“ setzen oder einen anderen Beitrag eintragen.', 'tamil' ), wp_date( 'j. F Y, H:i', $cover['ende'] ) );
		}
		if ( $cover['id'] ) {
			/* translators: %s: Datum und Uhrzeit */
			return sprintf( __( 'Gilt bis %s.', 'tamil' ), wp_date( 'j. F Y, H:i', $cover['ende'] ) );
		}
	}
	return '';
}

function tamil_customize_register( WP_Customize_Manager $wp_customize ): void {
	$wp_customize->add_panel(
		'tamil',
		array(
			'title'    => __( 'Tamil.de', 'tamil' ),
			'priority' => 30,
		)
	);
	$bereiche = array(
		'allgemein'  => __( 'Allgemein', 'tamil' ),
		'kontakt'    => __( 'Kontakt und Formulare', 'tamil' ),
		'social'     => __( 'Social Media', 'tamil' ),
		'start'      => __( 'Startseite', 'tamil' ),
		'production' => __( 'Production', 'tamil' ),
		'tv'         => __( 'Tamil TV', 'tamil' ),
	);
	foreach ( $bereiche as $id => $titel ) {
		$wp_customize->add_section(
			'tamil_' . $id,
			array(
				'title' => $titel,
				'panel' => 'tamil',
			)
		);
	}
	foreach ( tamil_customizer_felder() as $key => [ $bereich, $label, $typ, $standard ] ) {
		$sanitize = match ( $typ ) {
			'url'      => 'esc_url_raw',
			'email'    => 'sanitize_email',
			'number'   => 'absint',
			'textarea' => 'sanitize_textarea_field',
			'checkbox' => 'tamil_sanitize_schalter',
			'date'     => 'tamil_sanitize_datum',
			default    => 'sanitize_text_field',
		};
		$wp_customize->add_setting(
			'tamil_' . $key,
			array(
				'default'           => $standard,
				'sanitize_callback' => $sanitize,
			)
		);
		$wp_customize->add_control(
			'tamil_' . $key,
			array(
				'label'       => $label,
				'description' => tamil_customizer_hinweis( $key ),
				'section'     => 'tamil_' . $bereich,
				'type'        => $typ,
			)
		);
	}
}
add_action( 'customize_register', 'tamil_customize_register' );

/**
 * Übersicht „Was ansteht“: Ticket-Link ohne letzten Tag. Der Knopf auf /production/ fehlt dann.
 *
 * @param array<int,array<string,string>> $punkte Punkte.
 * @return array<int,array<string,string>>
 */
function tamil_ticket_uebersicht( array $punkte ): array {
	if ( '' !== tamil_opt( 'production_ticket_url' ) && '' === tamil_opt( 'production_ticket_bis' ) && current_user_can( 'customize' ) ) {
		$punkte[] = array(
			'text' => __( 'Production: Ticket-Link ohne letzten Tag, darum fehlt der Knopf', 'tamil' ),
			'url'  => admin_url( 'customize.php?autofocus%5Bcontrol%5D=tamil_production_ticket_bis' ),
		);
	}
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_ticket_uebersicht' );
