<?php
/**
 * Ausgaben der Seite „Werben“ (Teil von werbung-seiten.php): Angebote, Buchungsschritte, Zusammenfassung, Meldungen,
 * Kundenübersicht. Alles escaped; Klassen wb-…
 */

defined( 'ABSPATH' ) || exit;

/**
 * Versteckte Felder für GET-Formulare: die Abfrageparameter der Seitenadresse (z. B. page_id ohne schöne Links).
 *
 * @param array<string,string|int> $weitere Zusätzliche Felder.
 */
function tamil_site_werbung_html_versteckt( array $weitere ): string {
	$felder = array();
	wp_parse_str( (string) wp_parse_url( tamil_site_werbung_seite_url(), PHP_URL_QUERY ), $felder );
	$out = '';
	foreach ( array_merge( $felder, $weitere ) as $name => $wert ) {
		$out .= '<input type="hidden" name="' . esc_attr( (string) $name ) . '" value="' . esc_attr( (string) $wert ) . '">';
	}
	return $out;
}

/**
 * Formatbeschreibung aus der Konfiguration, z. B. „728 × 90, unter 768 px Breite 320 × 100“.
 */
function tamil_site_werbung_html_masse( string $platz ): string {
	return tamil_site_werbung_masse_text( $platz );
}

function tamil_site_werbung_datum_text( string $tag ): string {
	return mysql2date( 'd.m.Y', $tag );
}

/**
 * Steht auf „Werben“ das Anfrageformular? Dann braucht niemand den Umweg über eine andere Seite.
 */
function tamil_site_werbung_mit_formular(): bool {
	return tamil_site_funktion_an( 'einreichungen' ) && shortcode_exists( 'tamil_einsendung' );
}

/**
 * Ziel von „Werbung anfragen“: das Formular auf dieser Seite, sonst die Kontaktseite; $platz füllt das Feld vor.
 */
function tamil_site_werbung_anfrage_url( string $platz = '' ): string {
	if ( tamil_site_werbung_mit_formular() ) {
		$url = tamil_site_werbung_seite_url();
		return ( '' !== $platz ? add_query_arg( 'anfrage', $platz, $url ) : $url ) . '#tf-werbung';
	}
	return function_exists( 'tamil_site_seite_oder' ) ? tamil_site_seite_oder( 'kontakt', '' ) : '';
}

/**
 * Hinweis, solange die Website keine Zahlung starten kann (ohne Stripe-Schlüssel oder, mit echtem Schlüssel, ohne
 * veröffentlichte Verkaufsbedingungen). Für Werbekunden zählt der Weg zur Buchung, nicht unser technischer Stand;
 * den nennt die Verwaltung (werbung-admin.php).
 */
function tamil_site_werbung_html_zahlung_aus(): string {
	$url = tamil_site_werbung_anfrage_url();
	return '<div class="wb-zahlung-aus" role="status"><p>' . esc_html__( 'Werbeplätze buchen Sie derzeit über eine Anfrage: Nennen Sie uns Platz und Zeitraum, dann klären wir Preis und freie Termine mit Ihnen.', 'tamil-site' ) . '</p>'
		. ( '' !== $url ? '<p><a class="wb-knopf" href="' . esc_url( $url ) . '">' . esc_html__( 'Werbung anfragen', 'tamil-site' ) . '</a></p>' : '' ) . '</div>';
}

/**
 * Anfrageformular unter den Werbeplätzen.
 */
function tamil_site_werbung_html_anfrage(): string {
	if ( ! tamil_site_werbung_mit_formular() ) {
		return '';
	}
	return '<section class="wb-anfrage"><h2>' . esc_html__( 'Werbung anfragen', 'tamil-site' ) . '</h2>' . do_shortcode( '[tamil_einsendung art="werbung"]' ) . '</section>';
}

/**
 * Mit ?anfrage=<platz> steht der gewählte Werbeplatz schon im Formular.
 *
 * @param array<string,string> $werte Vorbelegung.
 * @param string               $art   Art der Einsendung.
 * @return array<string,string>
 */
function tamil_site_werbung_anfrage_vorbelegen( array $werte, string $art ): array {
	$platz = 'werbung' === $art ? sanitize_key( tamil_site_werbung_get( 'anfrage' ) ) : '';
	$f     = tamil_site_werbung_formate()[ $platz ] ?? null;
	return $f ? array_merge( $werte, array( 'platz_zeitraum' => $f['name'] . ', ' ) ) : $werte;
}
add_filter( 'tamil_site_einsendung_vorbelegung', 'tamil_site_werbung_anfrage_vorbelegen', 10, 2 );

/**
 * Seite „Werben“ mit Formular nie zwischenspeichern (Nonce, Zeitstempel).
 *
 * @param bool $nie Bisheriger Wert.
 */
function tamil_site_werbung_nie_zwischenspeichern( bool $nie ): bool {
	$post = get_queried_object();
	return $nie || ( $post instanceof WP_Post && is_singular() && tamil_site_funktion_an( 'werbung' ) && has_shortcode( $post->post_content, 'tamil_werbung' ) );
}
add_filter( 'tamil_site_nie_zwischenspeichern', 'tamil_site_werbung_nie_zwischenspeichern' );

/**
 * Gibt es schon eine Buchung?
 */
function tamil_site_werbung_hat_buchungen(): bool {
	global $wpdb;
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching, WordPress.DB.PreparedSQL.NotPrepared -- eigene Tabelle, kein Fremdwert
	return (bool) $wpdb->get_var( 'SELECT id FROM ' . tamil_site_werbung_tabelle( 'buchungen' ) . ' LIMIT 1' );
}

/**
 * Schematische Skizze eines Werbeplatzes (Prüfung 21.11., N-07): Seitenumriss, Kopf, Textzeilen und die Fläche des
 * Platzes in Tamil-Rot, in der Spalte „Wo“ über der Beschreibung. Dekorativ (aria-hidden). Nur Rechtecke, keine erfundenen Zahlen.
 */
function tamil_site_werbung_skizze( string $platz ): string {
	// je Platz: Umriss (Breite, Höhe) und die markierte Fläche (x, y, Breite, Höhe) in einer 48 × 64 großen Zeichnung
	$flaechen = array(
		'leaderboard' => array( 48, array( 4, 22, 40, 6 ) ),
		'sidebar'     => array( 48, array( 33, 14, 11, 22 ) ),
		'inarticle'   => array( 48, array( 9, 27, 22, 12 ) ),
		'billboard'   => array( 48, array( 4, 28, 40, 10 ) ),
		'footer'      => array( 48, array( 4, 48, 40, 5 ) ),
		'mobile'      => array( 28, array( 3, 55, 22, 5 ) ),
	);
	if ( ! isset( $flaechen[ $platz ] ) ) {
		return '';
	}
	[ $breite, $f ] = $flaechen[ $platz ];
	$links          = ( 48 - $breite ) / 2;
	$zeilen         = '';
	foreach ( array( 14, 18, 42 ) as $y ) {
		$zeilen .= sprintf( '<rect x="%d" y="%d" width="%d" height="2" fill="currentColor" opacity=".25"/>', $links + 4, $y, 'sidebar' === $platz ? 26 : $breite - 8 );
	}
	return sprintf(
		'<svg class="wb-skizze" data-platz="%1$s" viewBox="0 0 48 64" width="48" height="64" aria-hidden="true" focusable="false">'
		. '<rect x="%2$s" y=".5" width="%3$d" height="63" rx="2" fill="none" stroke="currentColor" opacity=".5"/>'
		. '<rect x="%2$s" y=".5" width="%3$d" height="8" fill="currentColor" opacity=".25"/>%4$s'
		. '<rect class="wb-skizze__flaeche" x="%5$d" y="%6$d" width="%7$d" height="%8$d" fill="#B52224"/></svg>',
		esc_attr( $platz ),
		esc_attr( (string) ( $links + 0.5 ) ),
		$breite - 1,
		$zeilen,
		$f[0] + $links,
		$f[1],
		$f[2],
		$f[3]
	);
}

/**
 * Preisseite: alle sechs Plätze (Festlegung F3) mit Maßen, Position, Preisen je Laufzeit und nächstem freien Termin.
 * Ohne Preis von KBS steht „auf Anfrage“; erfunden wird kein Preis.
 */
function tamil_site_werbung_html_angebote(): string {
	$a         = tamil_site_werbung_angebote();
	$zeilen    = array();
	$fehlt     = false;
	$mit_preis = false;
	$kaeuflich = false;
	$offen     = true; // weder Preise noch buchbare Tage: dann sagen zwei Spalten „auf Anfrage“ nichts
	foreach ( tamil_site_werbung_formate() as $platz => $f ) {
		if ( empty( $a['plaetze'][ $platz ]['aktiv'] ) ) {
			continue;
		}
		$preise = '';
		$keiner = true;
		foreach ( $a['laufzeiten'] as $tage ) {
			$keiner = $keiner && ! tamil_site_werbung_preis( $platz, $tage );
		}
		$mit_preis = $mit_preis || ! $keiner;
		foreach ( $keiner ? array() : $a['laufzeiten'] as $tage ) {
			$cent  = tamil_site_werbung_preis( $platz, $tage );
			$fehlt = $fehlt || ! $cent;
			/* translators: %d: Tage */
			$preise .= '<li>' . esc_html( sprintf( _n( '%d Tag', '%d Tage', $tage, 'tamil-site' ), $tage ) ) . ': '
				. ( $cent ? esc_html( tamil_site_werbung_betrag_text( $cent ) ) : '<span class="wb-platzhalter">' . esc_html__( 'auf Anfrage', 'tamil-site' ) . '</span>' ) . '</li>';
		}
		if ( $keiner ) {
			$fehlt  = true;
			$preise = '<li><span class="wb-platzhalter">' . esc_html__( 'auf Anfrage', 'tamil-site' ) . '</span></li>';
		}
		$buchbar   = array_filter(
			$a['laufzeiten'],
			static function ( $tage ) use ( $platz ) {
				return tamil_site_werbung_buchbar( $platz, $tage );
			}
		);
		$frei      = $buchbar ? tamil_site_werbung_freie_starts( $platz, min( $buchbar ), 1 ) : array();
		$termin    = $frei ? tamil_site_werbung_datum_text( $frei[0] ) : __( 'auf Anfrage', 'tamil-site' );
		$offen     = $offen && $keiner && ! $buchbar;
		$kaeuflich = $kaeuflich || $buchbar;
		$link      = $buchbar ? '<a class="wb-knopf" href="' . esc_url(
			add_query_arg(
				array(
					'wb'    => 'buchen',
					'platz' => $platz,
				),
				tamil_site_werbung_seite_url()
			)
		) . '">' . esc_html__( 'Buchen', 'tamil-site' ) . '</a>' : '';
		if ( '' === $link && tamil_site_werbung_mit_formular() ) {
			/* translators: %s: Name des Werbeplatzes */
			$link = '<a class="wb-anfragen" href="' . esc_url( tamil_site_werbung_anfrage_url( $platz ) ) . '" aria-label="' . esc_attr( sprintf( __( '%s anfragen', 'tamil-site' ), $f['name'] ) ) . '">' . esc_html__( 'Anfragen', 'tamil-site' ) . '</a>';
		}
		$zeilen[] = array(
			sprintf(
				'<tr><th scope="row">%1$s</th><td class="wb-wo" data-label="%4$s">%6$s<span>%2$s</span></td><td data-label="%5$s">%3$s</td>',
				esc_html( $f['name'] ),
				esc_html( $f['wo'] ),
				esc_html( tamil_site_werbung_html_masse( $platz ) ),
				esc_attr__( 'Wo', 'tamil-site' ),
				esc_attr__( 'Maße in Pixel', 'tamil-site' ),
				tamil_site_werbung_skizze( $platz )
			),
			sprintf(
				'<td data-label="%1$s"><ul class="wb-preise">%2$s</ul></td><td data-label="%3$s">%4$s</td>',
				esc_attr__( 'Preis je Laufzeit', 'tamil-site' ),
				$preise,
				esc_attr__( 'Nächster freier Termin', 'tamil-site' ),
				esc_html( $termin )
			),
			$link,
		);
	}
	// Die Spalte „Buchen“ nur, wenn es etwas zu buchen oder anzufragen gibt (Prüfung 17.11., P2: keine leere Spalte).
	$buchen = (bool) array_filter( array_column( $zeilen, 2 ) );
	$tbody  = '';
	foreach ( $zeilen as [ $zeile, $preis_termin, $link ] ) {
		$tbody .= $zeile . ( $offen ? '' : $preis_termin ) . ( $buchen ? '<td>' . $link . '</td>' : '' ) . '</tr>';
	}
	$out  = '<section class="wb-angebote"><h2>' . esc_html( $offen ? __( 'Werbeplätze', 'tamil-site' ) : __( 'Werbeplätze und Preise', 'tamil-site' ) ) . '</h2>';
	$out .= tamil_site_werbung_zahlung_bereit() ? '' : tamil_site_werbung_html_zahlung_aus();
	$out .= '<div class="wb-tabelle-wrap"><table class="wb-tabelle"><thead><tr><th scope="col">' . esc_html__( 'Platz', 'tamil-site' ) . '</th><th scope="col">'
		. esc_html__( 'Wo', 'tamil-site' ) . '</th><th scope="col">' . esc_html__( 'Maße in Pixel', 'tamil-site' ) . '</th>'
		. ( $offen ? '' : '<th scope="col">' . esc_html__( 'Preis je Laufzeit', 'tamil-site' ) . '</th><th scope="col">' . esc_html__( 'Nächster freier Termin', 'tamil-site' ) . '</th>' )
		. ( $buchen ? '<th scope="col"><span class="screen-reader-text">' . esc_html( $kaeuflich ? __( 'Buchen', 'tamil-site' ) : __( 'Anfragen', 'tamil-site' ) ) . '</span></th>' : '' )
		. '</tr></thead><tbody>' . $tbody . '</tbody></table></div>';
	// „Preise inklusive Umsatzsteuer“ nur, wenn es Preise gibt (P2).
	$out .= '<p class="wb-hinweis">' . ( $mit_preis ? esc_html__( 'Preise inklusive Umsatzsteuer.', 'tamil-site' ) . ' ' : '' )
		. esc_html__( 'Je Platz läuft zur selben Zeit genau eine Anzeige. Jedes Werbemittel wird vor dem Start geprüft; Vorlauf zwei Werktage. Bilder als JPEG oder PNG in den genannten Maßen.', 'tamil-site' ) . '</p>';
	$out .= '<p class="wb-hinweis">' . esc_html__( 'Am Handy (unter 600 px Breite) füllen Banner die Breite der Spalte; das Seitenverhältnis bleibt.', 'tamil-site' ) . '</p>';
	if ( $fehlt && ! $offen ) {
		$out .= '<p class="wb-hinweis wb-platzhalter">' . esc_html__( 'Preise auf Anfrage: Plätze und Laufzeiten ohne Preis sind noch nicht online buchbar.', 'tamil-site' ) . '</p>';
	}
	$out .= '</section>';
	// „Buchung wiederfinden“ erst, wenn es Buchungen geben kann
	$wieder = tamil_site_werbung_zahlung_bereit() || tamil_site_werbung_zustand()['fehler'] || tamil_site_werbung_hat_buchungen() ? tamil_site_werbung_html_wiederfinden() : '';
	return $out . tamil_site_werbung_html_anfrage() . $wieder;
}

/**
 * Formular „Buchung wiederfinden“.
 */
function tamil_site_werbung_html_wiederfinden(): string {
	$z    = tamil_site_werbung_zustand();
	$alt  = $z['alt'];
	$ff   = (array) ( $z['feldfehler'] ?? array() );
	$feld = static function ( string $name, string $id, string $label, string $typ, string $wert, string $auto ) use ( $ff ): string {
		$fehler = (string) ( $ff[ $name ] ?? '' );
		return '<label for="' . esc_attr( $id ) . '">' . esc_html( $label ) . '</label>'
			. '<input type="' . esc_attr( $typ ) . '" id="' . esc_attr( $id ) . '" name="' . esc_attr( $name ) . '" required autocomplete="' . esc_attr( $auto ) . '" value="' . esc_attr( $wert ) . '"'
			. ( '' !== $fehler ? ' aria-invalid="true" aria-describedby="' . esc_attr( $id . '-fehler' ) . '"' : '' ) . '>'
			. ( '' !== $fehler ? '<span class="wb-feldfehler" id="' . esc_attr( $id . '-fehler' ) . '">' . esc_html( $fehler ) . '</span>' : '' );
	};
	return '<section class="wb-wiederfinden"><h2>' . esc_html__( 'Buchung wiederfinden', 'tamil-site' ) . '</h2>'
		. '<p>' . esc_html__( 'Link zur Buchung verloren? Mit Buchungsnummer und E-Mail-Adresse erhalten Sie hier einen neuen Link; der alte gilt dann nicht mehr.', 'tamil-site' ) . '</p>'
		// novalidate: eigene deutsche Fehlertexte am Feld statt der Meldungen des Browsers (Prüfung 17.11., P2).
		. '<form class="wb-formular" method="post" action="' . esc_url( tamil_site_werbung_seite_url() ) . '" novalidate>'
		. wp_nonce_field( 'tamil_wb_wiederfinden', '_wpnonce', false, false )
		. '<input type="hidden" name="tamil_wb_aktion" value="wiederfinden">'
		. $feld( 'nummer', 'wb-such-nummer', __( 'Buchungsnummer', 'tamil-site' ), 'text', (string) ( $alt['nummer'] ?? '' ), 'off' )
		. $feld( 'email', 'wb-such-email', __( 'E-Mail-Adresse der Buchung', 'tamil-site' ), 'email', (string) ( $alt['email'] ?? '' ), 'email' )
		. '<p><button type="submit">' . esc_html__( 'Buchung anzeigen', 'tamil-site' ) . '</button></p></form></section>';
}

/**
 * Schritte 1 bis 4.
 */
function tamil_site_werbung_html_buchen(): string {
	$a        = tamil_site_werbung_angebote();
	$z        = tamil_site_werbung_zustand();
	$alt      = $z['alt'];
	$platz    = sanitize_key( (string) ( $alt['platz'] ?? tamil_site_werbung_get( 'platz' ) ) );
	$laufzeit = absint( $alt['laufzeit'] ?? tamil_site_werbung_get( 'laufzeit' ) );
	$start    = (string) ( $alt['start'] ?? tamil_site_werbung_get( 'start' ) );
	$url      = tamil_site_werbung_seite_url();
	$out      = '<section class="wb-buchen"><h2>' . esc_html__( 'Werbeplatz buchen', 'tamil-site' ) . '</h2>';
	if ( ! tamil_site_werbung_zahlung_bereit() ) {
		return $out . tamil_site_werbung_html_zahlung_aus() . '<p><a href="' . esc_url( $url ) . '">' . esc_html__( 'Zurück zu den Werbeplätzen', 'tamil-site' ) . '</a></p></section>';
	}

	// Schritt 1: Platz und Laufzeit
	$plaetze = '';
	foreach ( tamil_site_werbung_formate() as $p => $f ) {
		if ( ! empty( $a['plaetze'][ $p ]['aktiv'] ) ) {
			$plaetze .= '<option value="' . esc_attr( $p ) . '"' . selected( $p, $platz, false ) . '>' . esc_html( $f['name'] . ', ' . tamil_site_werbung_html_masse( $p ) ) . '</option>';
		}
	}
	$laufzeiten = '';
	foreach ( $a['laufzeiten'] as $tage ) {
		$cent        = '' !== $platz ? tamil_site_werbung_preis( $platz, $tage ) : 0;
		$laufzeiten .= '<label><input type="radio" name="laufzeit" value="' . esc_attr( (string) $tage ) . '"' . checked( $tage, $laufzeit, false ) . ' required> '
			/* translators: %d: Tage */
			. esc_html( sprintf( _n( '%d Tag', '%d Tage', $tage, 'tamil-site' ), $tage ) )
			. ( $cent ? ', ' . esc_html( tamil_site_werbung_betrag_text( $cent ) ) : '' ) . '</label>';
	}
	$out .= '<form class="wb-formular wb-schritt" method="get" action="' . esc_url( strtok( $url, '?' ) ) . '"><h3>' . esc_html__( '1. Platz und Laufzeit', 'tamil-site' ) . '</h3>'
		. tamil_site_werbung_html_versteckt( array( 'wb' => 'buchen' ) )
		. '<label for="wb-platz">' . esc_html__( 'Platz', 'tamil-site' ) . '</label><select id="wb-platz" name="platz" required>' . $plaetze . '</select>'
		. '<fieldset><legend>' . esc_html__( 'Laufzeit', 'tamil-site' ) . '</legend>' . $laufzeiten . '</fieldset>'
		. '<p><button type="submit">' . esc_html__( 'Freie Termine zeigen', 'tamil-site' ) . '</button></p></form>';
	if ( '' === $platz || ! $laufzeit ) {
		return $out . '</section>';
	}
	if ( ! tamil_site_werbung_buchbar( $platz, $laufzeit ) ) {
		return $out . '<p class="wb-hinweis">' . esc_html__( 'Dieser Platz ist mit dieser Laufzeit noch nicht online buchbar (Preis auf Anfrage).', 'tamil-site' ) . '</p></section>';
	}

	// Schritt 2: Startdatum (nur freie Starttage wählbar)
	$starts = tamil_site_werbung_freie_starts( $platz, $laufzeit );
	$opt    = '';
	foreach ( $starts as $s ) {
		$opt .= '<option value="' . esc_attr( $s ) . '"' . selected( $s, $start, false ) . '>' . esc_html( tamil_site_werbung_datum_text( $s ) . ' bis ' . tamil_site_werbung_datum_text( tamil_site_werbung_plus_tage( $s, $laufzeit - 1 ) ) ) . '</option>';
	}
	$out .= '<form class="wb-formular wb-schritt" method="get" action="' . esc_url( strtok( $url, '?' ) ) . '"><h3>' . esc_html__( '2. Startdatum', 'tamil-site' ) . '</h3>'
		. tamil_site_werbung_html_versteckt(
			array(
				'wb'       => 'buchen',
				'platz'    => $platz,
				'laufzeit' => $laufzeit,
			)
		)
		. ( $starts ? '<label for="wb-start">' . esc_html__( 'Zeitraum (belegte Tage sind nicht wählbar)', 'tamil-site' ) . '</label><select id="wb-start" name="start" required>' . $opt . '</select><p><button type="submit">' . esc_html__( 'Weiter', 'tamil-site' ) . '</button></p>'
			: '<p>' . esc_html__( 'In den nächsten zwölf Monaten ist kein passender Zeitraum frei.', 'tamil-site' ) . '</p>' )
		. '</form>';
	if ( ! in_array( $start, $starts, true ) ) {
		return $out . '</section>';
	}

	// Schritte 3 und 4: Kundendaten und Werbemittel
	$f    = tamil_site_werbung_formate()[ $platz ];
	$feld = static function ( string $name, string $label, string $typ = 'text', bool $pflicht = true, string $auto = '' ) use ( $alt ): string {
		$id = 'wb-' . $name;
		return '<label for="' . esc_attr( $id ) . '">' . esc_html( $label ) . ( $pflicht ? '' : ' ' . esc_html__( '(freiwillig)', 'tamil-site' ) ) . '</label>'
			. '<input type="' . esc_attr( $typ ) . '" id="' . esc_attr( $id ) . '" name="' . esc_attr( $name ) . '" value="' . esc_attr( (string) ( $alt[ $name ] ?? '' ) ) . '"'
			. ( $pflicht ? ' required' : '' ) . ( '' !== $auto ? ' autocomplete="' . esc_attr( $auto ) . '"' : '' ) . '>';
	};
	$bild = static function ( string $name, string $label, array $mass ): string {
		/* translators: 1: Breite, 2: Höhe, 3: KB */
		$hinweis = sprintf( __( 'JPEG oder PNG, genau %1$d × %2$d Pixel, höchstens %3$d KB', 'tamil-site' ), $mass[0], $mass[1], (int) ( TAMIL_SITE_WERBUNG_MAX_BYTES / 1024 ) );
		return '<label for="wb-' . esc_attr( $name ) . '">' . esc_html( $label ) . '</label><input type="file" id="wb-' . esc_attr( $name ) . '" name="' . esc_attr( $name ) . '" accept="image/jpeg,image/png" required aria-describedby="wb-' . esc_attr( $name ) . '-hinweis">'
			. '<span class="wb-feldhinweis" id="wb-' . esc_attr( $name ) . '-hinweis">' . esc_html( $hinweis ) . '</span>';
	};
	$out .= '<form class="wb-formular wb-schritt" method="post" enctype="multipart/form-data" action="' . esc_url( add_query_arg( array( 'wb' => 'buchen', 'platz' => $platz, 'laufzeit' => $laufzeit, 'start' => $start ), $url ) ) . '">' // phpcs:ignore WordPress.Arrays.ArrayDeclarationSpacing.AssociativeArrayFound
		. wp_nonce_field( 'tamil_wb_buchen', '_wpnonce', false, false )
		. '<input type="hidden" name="tamil_wb_aktion" value="buchen"><input type="hidden" name="platz" value="' . esc_attr( $platz ) . '"><input type="hidden" name="laufzeit" value="' . esc_attr( (string) $laufzeit ) . '"><input type="hidden" name="start" value="' . esc_attr( $start ) . '">'
		. '<h3>' . esc_html__( '3. Ihre Angaben', 'tamil-site' ) . '</h3>'
		. $feld( 'firma', __( 'Firma', 'tamil-site' ), 'text', true, 'organization' )
		. $feld( 'ansprechperson', __( 'Ansprechperson', 'tamil-site' ), 'text', true, 'name' )
		. '<label for="wb-rechnungsadresse">' . esc_html__( 'Rechnungsadresse', 'tamil-site' ) . '</label><textarea id="wb-rechnungsadresse" name="rechnungsadresse" rows="3" required autocomplete="street-address">' . esc_textarea( (string) ( $alt['rechnungsadresse'] ?? '' ) ) . '</textarea>'
		. $feld( 'email', __( 'E-Mail-Adresse', 'tamil-site' ), 'email', true, 'email' )
		. $feld( 'telefon', __( 'Telefon', 'tamil-site' ), 'tel', false, 'tel' )
		. $feld( 'ust_id', __( 'USt-ID', 'tamil-site' ), 'text', false )
		. '<h3>' . esc_html__( '4. Werbemittel', 'tamil-site' ) . '</h3>'
		. $bild( 'werbemittel_desktop', tamil_site_werbung_zwei_bilder( $platz ) ? __( 'Bild für große Bildschirme', 'tamil-site' ) : __( 'Bild', 'tamil-site' ), $f['desktop'] )
		. ( tamil_site_werbung_zwei_bilder( $platz ) ? $bild( 'werbemittel_mobil', __( 'Bild fürs Handy', 'tamil-site' ), $f['mobil'] ) : '' )
		. $feld( 'ziel_url', __( 'Zieladresse beim Klick (https://…)', 'tamil-site' ), 'url', true, 'url' )
		/* translators: %d: Minuten */
		. '<p class="wb-hinweis">' . esc_html( sprintf( __( 'Mit „Weiter“ werden die gewählten Tage %d Minuten für Sie reserviert. Ohne Zahlung werden sie danach wieder frei.', 'tamil-site' ), TAMIL_SITE_WERBUNG_RESERVIERUNG_MINUTEN ) ) . '</p>'
		. '<p><button type="submit">' . esc_html__( 'Weiter zur Zusammenfassung', 'tamil-site' ) . '</button></p></form>';
	return $out . '</section>';
}

/**
 * Daten einer Buchung als Liste.
 *
 * @param array<string,mixed> $b Buchung.
 */
function tamil_site_werbung_html_daten( array $b ): string {
	$f      = tamil_site_werbung_formate()[ $b['platz'] ] ?? array( 'name' => $b['platz'] );
	$zeilen = array(
		__( 'Buchungsnummer', 'tamil-site' ) => $b['nummer'],
		__( 'Platz', 'tamil-site' )          => $f['name'],
		__( 'Zeitraum', 'tamil-site' )       => tamil_site_werbung_datum_text( $b['start'] ) . ' bis ' . tamil_site_werbung_datum_text( $b['ende'] ),
		__( 'Betrag', 'tamil-site' )         => tamil_site_werbung_betrag_text( (int) $b['betrag'] ) . ' ' . __( '(inkl. USt.)', 'tamil-site' ),
		__( 'Zieladresse', 'tamil-site' )    => $b['ziel_url'],
	);
	$out    = '<dl class="wb-daten">';
	foreach ( $zeilen as $name => $wert ) {
		$out .= '<dt>' . esc_html( $name ) . '</dt><dd>' . esc_html( (string) $wert ) . '</dd>';
	}
	return $out . '</dl>';
}

/**
 * Schritt 5: Zusammenfassung, Bedingungen, Bezahlen.
 */
function tamil_site_werbung_html_zusammenfassung( string $nummer ): string {
	$paar = tamil_site_werbung_cookie_buchung( $nummer );
	if ( ! $paar ) {
		return '<p>' . esc_html__( 'Diese Buchung gehört nicht zu diesem Browser oder ist abgelaufen.', 'tamil-site' ) . '</p>';
	}
	$b = $paar[0];
	if ( 'reserviert' !== tamil_site_werbung_stand( $b ) ) {
		return '<p>' . esc_html__( 'Die Reservierung ist abgelaufen; die Tage sind wieder frei.', 'tamil-site' ) . ' <a href="' . esc_url( add_query_arg( 'wb', 'buchen', tamil_site_werbung_seite_url() ) ) . '">' . esc_html__( 'Neu buchen', 'tamil-site' ) . '</a></p>';
	}
	if ( ! tamil_site_werbung_zahlung_bereit() ) {
		return '<section class="wb-zusammenfassung"><h2>' . esc_html__( '5. Zusammenfassung', 'tamil-site' ) . '</h2>' . tamil_site_werbung_html_zahlung_aus() . '</section>';
	}
	$bed    = get_page_by_path( 'werbebedingungen', OBJECT, 'page' );
	$bed    = $bed && 'publish' === $bed->post_status ? '<a href="' . esc_url( (string) get_permalink( $bed ) ) . '" target="_blank" rel="noopener">' . esc_html__( 'Verkaufsbedingungen', 'tamil-site' ) . '</a>' : esc_html__( 'Verkaufsbedingungen (Text folgt)', 'tamil-site' );
	$bis    = wp_date( 'd.m.Y, H:i', (int) strtotime( $b['reserviert_bis'] . ' UTC' ) );
	$bilder = '<figure class="wb-vorschau"><img src="' . esc_url( tamil_site_werbung_bild_url( (string) $b['werbemittel_desktop'] ) ) . '" alt="' . esc_attr__( 'Ihr Werbemittel', 'tamil-site' ) . '"></figure>';
	if ( '' !== $b['werbemittel_mobil'] ) {
		$bilder .= '<figure class="wb-vorschau"><img src="' . esc_url( tamil_site_werbung_bild_url( (string) $b['werbemittel_mobil'] ) ) . '" alt="' . esc_attr__( 'Ihr Werbemittel fürs Handy', 'tamil-site' ) . '"></figure>';
	}
	return '<section class="wb-zusammenfassung"><h2>' . esc_html__( '5. Zusammenfassung', 'tamil-site' ) . '</h2>'
		/* translators: %s: Uhrzeit */
		. '<p>' . esc_html( sprintf( __( 'Die Tage sind bis %s Uhr für Sie reserviert.', 'tamil-site' ), $bis ) ) . '</p>'
		. tamil_site_werbung_html_daten( $b ) . $bilder
		. '<form class="wb-formular" method="post" action="' . esc_url( tamil_site_werbung_seite_url() ) . '">'
		. wp_nonce_field( 'tamil_wb_bezahlen', '_wpnonce', false, false )
		. '<input type="hidden" name="tamil_wb_aktion" value="bezahlen"><input type="hidden" name="nummer" value="' . esc_attr( $b['nummer'] ) . '">'
		/* translators: %s: Link zu den Bedingungen */
		. '<label><input type="checkbox" name="bedingungen" value="1" required> ' . sprintf( esc_html__( 'Ich nehme die %s an.', 'tamil-site' ), $bed ) . '</label>'
		. '<p class="wb-hinweis">' . esc_html__( 'Bezahlt wird auf der Seite von Stripe; Kartendaten sieht Tamil.de nicht. Das Werbemittel wird vor dem Start geprüft; bei Ablehnung wird der volle Betrag erstattet.', 'tamil-site' ) . '</p>'
		. '<p><button type="submit">' . esc_html__( 'Zahlungspflichtig buchen', 'tamil-site' ) . '</button></p></form></section>';
}

/**
 * Meldungen nach Rückkehr oder Abbruch (ohne Cookie dieses Browsers).
 */
function tamil_site_werbung_html_meldung( string $art, string $nummer ): string {
	if ( 'abbruch' === $art ) {
		return '<p>' . esc_html__( 'Die Zahlung wurde abgebrochen. Es ist keine Buchung entstanden; die Tage sind wieder frei.', 'tamil-site' ) . ' <a href="' . esc_url( tamil_site_werbung_seite_url() ) . '">' . esc_html__( 'Zurück zu den Werbeplätzen', 'tamil-site' ) . '</a></p>';
	}
	/* translators: %s: Buchungsnummer */
	return '<p>' . esc_html( sprintf( __( 'Danke. Die Zahlung zur Buchung %s wird bestätigt, sobald Stripe sie meldet.', 'tamil-site' ), $nummer ) ) . '</p>' . tamil_site_werbung_html_wiederfinden();
}

/**
 * Kundenübersicht über den geheimen Link.
 */
function tamil_site_werbung_html_kunde( string $token ): string {
	$b = tamil_site_werbung_buchung_nach_token( $token );
	if ( ! $b ) {
		return '<p>' . esc_html__( 'Dieser Link ist nicht (mehr) gültig.', 'tamil-site' ) . '</p>' . tamil_site_werbung_html_wiederfinden();
	}
	$stand    = tamil_site_werbung_stand( $b );
	$zahlung  = array(
		'offen'          => __( 'offen', 'tamil-site' ),
		'bezahlt'        => __( 'bezahlt', 'tamil-site' ),
		'fehlgeschlagen' => __( 'nicht bezahlt', 'tamil-site' ),
		'erstattet'      => __( 'erstattet', 'tamil-site' ),
	);
	$pruefung = array(
		'offen'       => __( 'in Prüfung', 'tamil-site' ),
		'freigegeben' => __( 'freigegeben', 'tamil-site' ),
		'abgelehnt'   => __( 'abgelehnt', 'tamil-site' ),
	);
	$beleg    = in_array( $b['zahlung'], array( 'bezahlt', 'erstattet' ), true ) ? tamil_site_stripe_beleg( $b ) : '';
	$link     = add_query_arg( 'buchung', $token, tamil_site_werbung_seite_url() );
	$out      = '<section class="wb-kunde"><h2>' . esc_html__( 'Ihre Buchung', 'tamil-site' ) . '</h2>'
		. '<p class="wb-hinweis">' . esc_html__( 'Diese Seite ist nur über diesen Link erreichbar. Bitte den Link aufheben; wir schicken keine E-Mail.', 'tamil-site' ) . '</p>'
		. '<p><label for="wb-link">' . esc_html__( 'Ihr Link', 'tamil-site' ) . '</label><input type="text" id="wb-link" readonly value="' . esc_attr( $link ) . '"></p>'
		. '<p class="wb-stand">' . esc_html__( 'Stand:', 'tamil-site' ) . ' <strong>' . esc_html( tamil_site_werbung_staende()[ $stand ] ) . '</strong></p>'
		. tamil_site_werbung_html_daten( $b )
		. '<dl class="wb-daten"><dt>' . esc_html__( 'Zahlung', 'tamil-site' ) . '</dt><dd>' . esc_html( $zahlung[ $b['zahlung'] ] ?? $b['zahlung'] ) . '</dd>'
		. '<dt>' . esc_html__( 'Prüfung', 'tamil-site' ) . '</dt><dd>' . esc_html( $pruefung[ $b['pruefung'] ] ?? $b['pruefung'] ) . '</dd>';
	if ( 'abgelehnt' === $b['pruefung'] && '' !== $b['ablehnungsgrund'] ) {
		$out .= '<dt>' . esc_html__( 'Grund der Ablehnung', 'tamil-site' ) . '</dt><dd>' . esc_html( (string) $b['ablehnungsgrund'] ) . '</dd>';
	}
	if ( '' !== $beleg ) {
		$out .= '<dt>' . esc_html__( 'Beleg', 'tamil-site' ) . '</dt><dd><a href="' . esc_url( $beleg ) . '" rel="noopener noreferrer" target="_blank">' . esc_html__( 'Zahlungsbeleg von Stripe', 'tamil-site' ) . '</a></dd>';
	}
	$out .= '</dl>';
	$stat = tamil_site_werbung_statistik( (int) $b['id'] );
	if ( $stat ) {
		$out .= '<h3>' . esc_html__( 'Einblendungen und Klicks', 'tamil-site' ) . '</h3><div class="wb-tabelle-wrap"><table class="wb-tabelle"><thead><tr><th scope="col">' . esc_html__( 'Tag', 'tamil-site' ) . '</th><th scope="col">' . esc_html__( 'Einblendungen', 'tamil-site' ) . '</th><th scope="col">' . esc_html__( 'Klicks', 'tamil-site' ) . '</th></tr></thead><tbody>';
		foreach ( $stat as $z ) {
			$out .= '<tr><th scope="row">' . esc_html( tamil_site_werbung_datum_text( $z['tag'] ) ) . '</th><td data-label="' . esc_attr__( 'Einblendungen', 'tamil-site' ) . '">' . esc_html( number_format_i18n( $z['einblendungen'] ) ) . '</td><td data-label="' . esc_attr__( 'Klicks', 'tamil-site' ) . '">' . esc_html( number_format_i18n( $z['klicks'] ) ) . '</td></tr>';
		}
		$out .= '</tbody></table></div>';
	}
	return $out . '</section>';
}
