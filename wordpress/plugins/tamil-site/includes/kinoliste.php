<?php
/**
 * Kinoliste von Hand pflegen: im Kasten „Vorspann und Termin“ steht je Spielort eine Zeile „Stadt | Kino | Termine |
 * Ticket-Link“. Daraus entsteht dieselbe Angabe (kino_fakten), die auch der News-Radar schreibt; Rubrik Kino,
 * Startseite, Städteauswahl und die Tabelle im Artikel folgen von selbst. Zeilen, die nicht zu lesen sind, gehen nicht
 * verloren: Sie bleiben im Feld stehen und werden gemeldet.
 */

defined( 'ABSPATH' ) || exit;

/** Zeilen, die beim letzten Speichern nicht zu lesen waren. */
define( 'TAMIL_SITE_KINO_OFFEN', '_tamil_site_kino_offen' );

/**
 * Land einer Zeile: „Zürich (CH)“ oder „Wien, AT“, sonst nach den großen Städten, sonst Deutschland.
 *
 * @return array{0:string,1:string} Stadt ohne Zusatz, Land.
 */
function tamil_site_kino_ort( string $stadt ): array {
	if ( preg_match( '/^(.+?)\s*(?:\(\s*(DE|AT|CH)\s*\)|[,\s]\s*(DE|AT|CH))$/u', $stadt, $m ) ) {
		return array( trim( $m[1] ), '' !== $m[2] ? $m[2] : $m[3] );
	}
	$bekannt = array(
		'CH' => array( 'zürich', 'basel', 'bern', 'luzern', 'winterthur', 'st. gallen', 'genf', 'genève', 'lausanne', 'biel', 'thun', 'aarau', 'olten', 'solothurn', 'freiburg im üechtland', 'fribourg', 'chur', 'zug', 'schaffhausen', 'dietikon', 'spreitenbach', 'pratteln', 'lugano' ),
		'AT' => array( 'wien', 'graz', 'linz', 'salzburg', 'innsbruck', 'klagenfurt', 'villach', 'wels', 'st. pölten', 'dornbirn', 'bregenz' ),
	);
	foreach ( $bekannt as $land => $staedte ) {
		if ( in_array( mb_strtolower( $stadt ), $staedte, true ) ) {
			return array( $stadt, $land );
		}
	}
	return array( $stadt, 'DE' );
}

/**
 * Tag aus „7.1.2027“, „7.1.“ oder „2027-01-07“. Ohne Jahr gilt das Jahr, in dem der Tag am nächsten an heute liegt
 * (bis zwei Monate zurück, sonst der nächste).
 */
function tamil_site_kino_tag( string $tag, string $monat, string $jahr ): string {
	if ( '' === $jahr ) {
		$heute = current_datetime();
		$jahr  = $heute->format( 'Y' );
		if ( checkdate( (int) $monat, (int) $tag, (int) $jahr ) && sprintf( '%04d-%02d-%02d', $jahr, $monat, $tag ) < $heute->modify( '-60 days' )->format( 'Y-m-d' ) ) {
			++$jahr;
		} elseif ( sprintf( '%04d-%02d-%02d', $jahr, $monat, $tag ) > $heute->modify( '+300 days' )->format( 'Y-m-d' ) ) {
			--$jahr;
		}
	} elseif ( 2 === strlen( $jahr ) ) {
		$jahr = '20' . $jahr;
		if ( abs( (int) $jahr - (int) current_time( 'Y' ) ) > 2 ) {
			return ''; // „7.1. 20, 9.1. 17“ meint Uhrzeiten, nicht das Jahr 2020: lieber nachfragen
		}
	}
	return checkdate( (int) $monat, (int) $tag, (int) $jahr ) ? sprintf( '%04d-%02d-%02d', $jahr, $monat, $tag ) : '';
}

/**
 * Termine einer Zeile: „Do 7.1. 20:00, 9.1. 17 Uhr und 20:30“, „7.1.–13.1.“ oder „ab 7.1.“.
 *
 * @return array<string,mixed> termine oder von/bis; leer, wenn nicht alles zu lesen war.
 */
function tamil_site_kino_termine( string $text ): array {
	$text  = (string) preg_replace( '/\b(\d{4})-(\d{2})-(\d{2})\b/', '$3.$2.$1', $text );
	$text  = (string) preg_replace( '/\b(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag|Mo|Di|Mi|Do|Fr|Sa|So)\b\.?,?/iu', ' ', $text );
	$text  = trim( (string) preg_replace( '/\s+/u', ' ', $text ) );
	$datum = '(\d{1,2})\.\s?(\d{1,2})\.(?:\s?(\d{4}|\d{2})(?![\d:.]|\s?Uhr))?';
	if ( preg_match( '/^(?:vom |von )?' . $datum . '\s?(?:–|—|-|bis(?: zum)?)\s?' . $datum . '$/iu', $text, $m ) ) {
		$bis = tamil_site_kino_tag( $m[4], $m[5], $m[6] ?? '' );
		$von = tamil_site_kino_tag( $m[1], $m[2], $m[3] );
		return '' !== $von && '' !== $bis && $von <= $bis ? array(
			'von' => $von,
			'bis' => $bis,
		) : array();
	}
	if ( preg_match( '/^ab ' . $datum . '$/iu', $text, $m ) ) {
		$von = tamil_site_kino_tag( $m[1], $m[2], $m[3] ?? '' );
		return '' !== $von ? array( 'von' => $von ) : array();
	}
	$termine = array();
	$tag     = '';
	$offen   = false; // Tag ohne Uhrzeit
	while ( '' !== $text ) {
		if ( preg_match( '/^' . $datum . '/u', $text, $m ) ) {
			if ( $offen ) {
				$termine[] = $tag;
			}
			$tag   = tamil_site_kino_tag( $m[1], $m[2], $m[3] ?? '' );
			$offen = true;
			if ( '' === $tag ) {
				return array();
			}
		} elseif ( '' !== $tag && preg_match( '/^([01]?\d|2[0-3])(?:[:.]([0-5]\d)(?:\s?Uhr)?|\s?Uhr)(?!\d)/u', $text, $m ) ) {
			$termine[] = $tag . sprintf( ' %02d:%02d', $m[1], $m[2] ?? 0 );
			$offen     = false;
		} elseif ( ! preg_match( '/^(?:[,;\/+&\s]|und\b|um\b|,)+/iu', $text, $m ) ) {
			return array();
		}
		$text = substr( $text, strlen( $m[0] ) );
	}
	if ( $offen ) {
		$termine[] = $tag;
	}
	$termine = array_values( array_unique( $termine ) );
	sort( $termine );
	return $termine ? array( 'termine' => $termine ) : array();
}

/**
 * Eingabe lesen: je Zeile „Stadt | Kino | Termine | Link“ (auch mit Tabulator aus einer Tabelle).
 *
 * @return array{kinos:array<int,array<string,mixed>>,offen:array<int,string>}
 */
function tamil_site_kino_lesen( string $text ): array {
	$aus = array(
		'kinos' => array(),
		'offen' => array(),
	);
	foreach ( (array) preg_split( '/\R/u', $text ) as $zeile ) {
		$zeile = trim( sanitize_text_field( str_replace( "\t", ' | ', (string) $zeile ) ) );
		if ( '' === $zeile ) {
			continue;
		}
		$teile = array_values( array_filter( array_map( 'trim', explode( '|', $zeile ) ), static fn( string $t ): bool => '' !== $t ) );
		$url   = '';
		if ( $teile && preg_match( '#^https?://\S+$#i', (string) end( $teile ) ) ) {
			$url = esc_url_raw( (string) array_pop( $teile ) );
		}
		$zeiten = 3 === count( $teile ) ? tamil_site_kino_termine( $teile[2] ) : array();
		if ( ! $zeiten ) {
			$aus['offen'][] = $zeile;
			continue;
		}
		list( $stadt, $land ) = tamil_site_kino_ort( $teile[0] );

		$aus['kinos'][] = array(
			'kino'  => $teile[1],
			'stadt' => $stadt,
			'land'  => $land,
		) + $zeiten + ( '' !== $url ? array( 'url' => $url ) : array() );
	}
	return $aus;
}

/**
 * Kinoliste als Zeilen für das Eingabefeld.
 *
 * @param array<string|int,mixed> $fakten kino_fakten.
 */
function tamil_site_kino_schreiben( array $fakten ): string {
	$tag    = static fn( string $d ): string => preg_match( '/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}:\d{2}))?/', $d, $m ) ? (int) $m[3] . '.' . (int) $m[2] . '.' . $m[1] . ( isset( $m[4] ) ? ' ' . $m[4] : '' ) : '';
	$zeilen = array();
	foreach ( (array) ( $fakten['kinos'] ?? array() ) as $k ) {
		$k     = (array) $k;
		$stadt = trim( (string) ( $k['stadt'] ?? '' ) );
		$land  = (string) ( $k['land'] ?? '' );
		if ( '' !== $land && tamil_site_kino_ort( $stadt )[1] !== $land ) {
			$stadt .= ' (' . $land . ')';
		}
		if ( ! empty( $k['termine'] ) ) {
			$zeit = implode( ', ', array_map( $tag, array_map( 'strval', (array) $k['termine'] ) ) );
		} elseif ( ! empty( $k['von'] ) ) {
			$zeit = ! empty( $k['bis'] ) ? $tag( (string) $k['von'] ) . '–' . $tag( (string) $k['bis'] ) : 'ab ' . $tag( (string) $k['von'] );
		} else {
			$zeit = '';
		}
		$zeilen[] = implode( ' | ', array_filter( array( $stadt, trim( (string) ( $k['kino'] ?? '' ) ), $zeit, (string) ( $k['url'] ?? '' ) ), static fn( string $t ): bool => '' !== $t ) );
	}
	return implode( "\n", $zeilen );
}

/**
 * Text im Feld: die gespeicherte Liste und darunter, was noch nicht zu lesen war.
 */
function tamil_site_kino_feldtext( int $post_id ): string {
	return trim( tamil_site_kino_schreiben( tamil_site_get_json( $post_id, 'kino_fakten' ) ) . "\n" . (string) get_post_meta( $post_id, TAMIL_SITE_KINO_OFFEN, true ) );
}

/**
 * Teil des Kastens „Vorspann und Termin“.
 */
function tamil_site_kino_feld( WP_Post $post ): void {
	$fakten = tamil_site_get_json( $post->ID, 'kino_fakten' );
	$text   = tamil_site_kino_feldtext( $post->ID );
	?>
	<hr>
	<details class="tamil-kinoliste" id="tamil-kinoliste" data-post="<?php echo esc_attr( (string) $post->ID ); ?>"<?php echo '' !== $text ? ' open' : ''; ?>>
		<summary style="cursor:pointer;font-weight:600"><?php esc_html_e( 'Kinoliste (nur ausfüllen, wenn der Beitrag Spielorte eines Films nennt)', 'tamil-site' ); ?></summary>
		<p><label for="tamil-kino-film"><strong><?php esc_html_e( 'Film', 'tamil-site' ); ?></strong></label><br>
			<input type="text" class="widefat" id="tamil-kino-film" name="tamil_site_kino[film]" value="<?php echo esc_attr( (string) ( $fakten['film'] ?? '' ) ); ?>"></p>
		<p><label for="tamil-kino-zeilen"><strong><?php esc_html_e( 'Spielorte', 'tamil-site' ); ?></strong></label><br>
			<textarea class="widefat code" rows="<?php echo esc_attr( (string) min( 18, max( 5, substr_count( $text, "\n" ) + 2 ) ) ); ?>" id="tamil-kino-zeilen" name="tamil_site_kino[zeilen]" wrap="off" spellcheck="false" aria-describedby="tamil-kino-hilfe tamil-kino-stand"><?php echo esc_textarea( $text ); ?></textarea>
			<input type="hidden" name="tamil_site_kino[vorher]" value="<?php echo esc_attr( $text ); ?>">
			<span class="description" id="tamil-kino-hilfe"><?php esc_html_e( 'Je Spielort eine Zeile: Stadt | Kino | Termine | Ticket-Link. Der Link darf fehlen. Termine: „7.1. 20:00, 9.1. 17:00 20:30“, „7.1.–13.1.“ oder „ab 7.1.“. Schweiz und Österreich bei kleineren Orten dazuschreiben: „Baden (CH)“. Zeilen aus einer Tabelle lassen sich einfügen.', 'tamil-site' ); ?></span></p>
		<p id="tamil-kino-stand" role="status"></p>
		<p class="description"><?php esc_html_e( 'Die Tabelle im Artikel, die Rubrik Kino und die Startseite entstehen daraus von selbst. Hat der News-Radar den Beitrag angelegt, kann er die Liste später mit neuen Spielzeiten überschreiben.', 'tamil-site' ); ?></p>
	</details>
	<?php
}

/**
 * Kinoliste aus dem Kasten speichern; nur, wenn im Feld etwas geändert wurde.
 *
 * @param array<string,mixed> $eingabe film, zeilen, vorher (ohne Schrägstriche).
 */
function tamil_site_kino_speichern( int $post_id, array $eingabe ): void {
	$norm   = static fn( $t ): string => trim( str_replace( "\r\n", "\n", (string) $t ) );
	$fakten = tamil_site_get_json( $post_id, 'kino_fakten' );
	$film   = sanitize_text_field( (string) ( $eingabe['film'] ?? '' ) );
	$zeilen = $norm( $eingabe['zeilen'] ?? '' );
	if ( $norm( $eingabe['vorher'] ?? '' ) === $zeilen ) {
		if ( $fakten && '' !== $film && ( $fakten['film'] ?? '' ) !== $film ) {
			$fakten['film'] = $film;
			update_post_meta( $post_id, 'kino_fakten', wp_slash( (string) wp_json_encode( $fakten, JSON_UNESCAPED_UNICODE ) ) );
		}
		return;
	}
	$neu = tamil_site_kino_lesen( $zeilen );
	if ( $neu['offen'] ) {
		update_post_meta( $post_id, TAMIL_SITE_KINO_OFFEN, wp_slash( implode( "\n", $neu['offen'] ) ) );
	} else {
		delete_post_meta( $post_id, TAMIL_SITE_KINO_OFFEN );
	}
	if ( ! $neu['kinos'] ) {
		delete_post_meta( $post_id, 'kino_fakten' );
		return;
	}
	// Die Kinowoche des Radars gilt für eine von Hand geänderte Liste nicht mehr
	$wert = array(
		'film'  => $film,
		'kinos' => $neu['kinos'],
	);
	update_post_meta( $post_id, 'kino_fakten', wp_slash( (string) wp_json_encode( $wert, JSON_UNESCAPED_UNICODE ) ) );
}

function tamil_site_kino_rest(): void {
	register_rest_route(
		'tamil-site/v1',
		'/kinoliste/(?P<id>\d+)',
		array(
			'methods'             => 'POST',
			'callback'            => static function ( WP_REST_Request $r ) {
				$neu   = tamil_site_kino_lesen( (string) $r['zeilen'] );
				$tage  = array();
				foreach ( $neu['kinos'] as $k ) {
					$tage = array_merge( $tage, array_map( static fn( string $t ): string => substr( $t, 0, 10 ), (array) ( $k['termine'] ?? array( $k['bis'] ?? $k['von'] ) ) ) );
				}
				$zahl = count( $neu['kinos'] );
				/* translators: %d: Anzahl der Spielorte */
				$text = $zahl ? sprintf( _n( '%d Spielort gelesen', '%d Spielorte gelesen', $zahl, 'tamil-site' ), $zahl ) : '';
				if ( $tage ) {
					/* translators: %s: Datum */
					$text .= ', ' . sprintf( __( 'letzter Termin %s', 'tamil-site' ), wp_date( 'j.n.Y', (int) strtotime( max( $tage ) . ' 12:00' ) ) );
				}
				return array(
					'text'  => $text,
					'offen' => $neu['offen'],
				);
			},
			'permission_callback' => static fn( WP_REST_Request $r ): bool => current_user_can( 'edit_post', (int) $r['id'] ),
			'args'                => array( 'zeilen' => array( 'type' => 'string' ) ),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_kino_rest' );

function tamil_site_kino_skript( string $seite ): void {
	if ( ! in_array( $seite, array( 'post.php', 'post-new.php' ), true ) || 'post' !== get_current_screen()->post_type ) {
		return;
	}
	$js = 'assets/kinoliste.js';
	wp_enqueue_script( 'tamil-site-kinoliste', TAMIL_SITE_URL . $js, array( 'wp-api-fetch' ), TAMIL_SITE_VERSION . '.' . filemtime( TAMIL_SITE_DIR . $js ), true );
	wp_localize_script( 'tamil-site-kinoliste', 'tamilSiteKino', array( 'offen' => __( 'Noch nicht zu lesen (Stadt, Kino und Termin prüfen):', 'tamil-site' ) ) );
}
add_action( 'admin_enqueue_scripts', 'tamil_site_kino_skript' );
