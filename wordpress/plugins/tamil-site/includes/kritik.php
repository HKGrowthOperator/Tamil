<?php
/**
 * Filmkritiken: Wertung (0 bis 10) und ein Wort dazu als Felder am Beitrag. Die Wertung steht auf der Karte, oben im
 * Artikel, auf der Kinoseite und als „Review“ für Google.
 *
 * Die alten Kritiken tragen sie nur als letzte Zeile („FINAL RATING 9.5 von 10.0 GUT“); daraus füllt dieser Baustein
 * die leeren Felder, beim Speichern und einmalig für den Bestand. Ohne Wertung im Text und ohne Eintrag der Redaktion
 * gibt es keine. Die Aufzählungen „+ …“ und „– …“ unter „Pluspunkte“ und „Minuspunkte“ werden beim Anzeigen zu Listen,
 * der gespeicherte Text bleibt, wie er ist.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_KRITIK_ZEILE = '/\bfinal\s+rating\s*:?\s*(\d{1,2}(?:[.,]\d)?)\s*von\s*10(?:[.,]0)?(?:\s+([\p{L}]{2,30}))?/iu';

/**
 * Wertung säubern: „7,5“ → „7.5“, außerhalb von 0 bis 10 oder unlesbar → leer.
 */
function tamil_site_kritik_note( string $wert ): string {
	$wert = str_replace( ',', '.', trim( $wert ) );
	if ( ! preg_match( '/^\d{1,2}(?:\.\d+)?$/', $wert ) || (float) $wert > 10 ) {
		return '';
	}
	return number_format( (float) $wert, 1, '.', '' );
}

/**
 * Text ohne HTML, Leerzeichen vereinheitlicht.
 */
function tamil_site_kritik_klar( string $html ): string {
	return trim( (string) preg_replace( '/[\s\x{00A0}]+/u', ' ', html_entity_decode( wp_strip_all_tags( $html ), ENT_QUOTES, 'UTF-8' ) ) );
}

/**
 * Wertung eines Beitrags.
 *
 * @return array{note:string,wort:string,satz:string}|null note mit Komma; satz: „9,5 von 10“.
 */
function tamil_site_kritik( int $post_id ): ?array {
	$note = tamil_site_kritik_note( (string) get_post_meta( $post_id, 'kritik_note', true ) );
	if ( '' === $note ) {
		return null;
	}
	$zahl = str_replace( '.', ',', str_ends_with( $note, '.0' ) ? substr( $note, 0, -2 ) : $note );
	return array(
		'note' => $zahl,
		'wort' => trim( (string) get_post_meta( $post_id, 'kritik_wort', true ) ),
		/* translators: %s: Wertung */
		'satz' => sprintf( __( '%s von 10', 'tamil-site' ), $zahl ),
	);
}

/**
 * Leere Felder aus der letzten Zeile einer alten Kritik füllen.
 *
 * @param int $post_id Beitrag.
 */
function tamil_site_kritik_aus_text( $post_id ): void {
	$post = get_post( (int) $post_id );
	if ( ! $post instanceof WP_Post || 'post' !== $post->post_type || false === stripos( $post->post_content, 'rating' ) || '' !== (string) get_post_meta( $post->ID, 'kritik_note', true ) ) {
		return;
	}
	if ( preg_match( TAMIL_SITE_KRITIK_ZEILE, tamil_site_kritik_klar( $post->post_content ), $m ) && '' !== tamil_site_kritik_note( $m[1] ) ) {
		update_post_meta( $post->ID, 'kritik_note', $m[1] );
		if ( ! empty( $m[2] ) ) {
			$wort = mb_strtolower( $m[2] );
			update_post_meta( $post->ID, 'kritik_wort', mb_strtoupper( mb_substr( $wort, 0, 1 ) ) . mb_substr( $wort, 1 ) );
		}
	}
}
add_action( 'save_post_post', 'tamil_site_kritik_aus_text', 20 );

/**
 * Einmaliger Schritt der Upgrade-Routine für den Bestand.
 */
function tamil_site_kritik_bestand(): void {
	$ids = get_posts(
		array(
			's'                => 'rating',
			'post_status'      => 'any',
			'numberposts'      => 200, // phpcs:ignore WordPress.WP.PostsPerPage.posts_per_page_numberposts -- einmalig
			'fields'           => 'ids',
			'suppress_filters' => true,
		)
	);
	array_map( 'tamil_site_kritik_aus_text', $ids );
}
tamil_site_upgrade_schritt( 9, 'kritik', 'tamil_site_kritik_bestand' );

/**
 * Veröffentlichte Kritiken, beste Wertung zuerst, bei gleicher Wertung die neuere.
 *
 * @return int[]
 */
function tamil_site_kritiken( int $anzahl = 6 ): array {
	$ids = get_posts(
		array(
			'numberposts' => 100,
			'fields'      => 'ids',
			'meta_key'    => 'kritik_note', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- wenige Beiträge, eine Seite
		)
	);
	$ids = array_values( array_filter( array_map( 'intval', $ids ), 'tamil_site_kritik' ) );
	usort( $ids, static fn( int $a, int $b ): int => (float) get_post_meta( $b, 'kritik_note', true ) <=> (float) get_post_meta( $a, 'kritik_note', true ) );
	return array_slice( $ids, 0, $anzahl );
}

/* ---- Anzeige im Artikel --------------------------------------------------------------------- */

/**
 * „Pluspunkte“ und „Minuspunkte“ am Anfang des Texts als Listen, die letzte Zeile „FINAL RATING …“ entfällt (die Wertung
 * steht oben). Alles andere bleibt Zeichen für Zeichen, wie es ist.
 */
function tamil_site_kritik_inhalt( string $html ): string {
	$stuecke = (array) preg_split( '#(?<=</p>)|(?<=</div>)#i', $html );
	$listen  = array();
	$teil    = '';
	$von     = -1;
	$bis     = -1;
	foreach ( $stuecke as $i => $stueck ) {
		$zeilen = array_filter( array_map( 'tamil_site_kritik_klar', (array) preg_split( '#<br\s*/?>#i', (string) $stueck ) ), 'strlen' );
		if ( ! $zeilen && ! preg_match( '/<(?:img|figure|iframe)\b/i', (string) $stueck ) ) {
			continue;
		}
		$gelesen = array();
		foreach ( $zeilen as $zeile ) {
			if ( '' !== $teil && preg_match( '/^[+\-–−]$/u', $zeile ) ) {
				$gelesen[] = null; // ein Strich ohne Text
			} elseif ( preg_match( '/^(plus|minus)punkte\s*:?$/iu', $zeile, $m ) ) {
				$teil      = strtolower( $m[1] );
				$gelesen[] = null;
			} elseif ( '' !== $teil && preg_match( '/^[+\-–−]\s*(.+)$/u', $zeile, $m ) ) {
				$gelesen[] = array( $teil, $m[1] );
			} else {
				$gelesen = array();
				break;
			}
		}
		if ( ! $gelesen ) {
			if ( $von < 0 && $i < 4 ) {
				continue; // ein Bild oder ein Satz davor
			}
			break;
		}
		$von = $von < 0 ? $i : $von;
		$bis = $i;
		foreach ( array_filter( $gelesen ) as list( $art, $text ) ) {
			$listen[ $art ][] = '<li>' . esc_html( $text ) . '</li>';
		}
	}
	if ( $listen ) {
		$namen = array(
			'plus'  => __( 'Pluspunkte', 'tamil-site' ),
			'minus' => __( 'Minuspunkte', 'tamil-site' ),
		);
		$neu   = '<div class="kritik-punkte kritik-punkte--' . count( $listen ) . '">';
		foreach ( array_intersect_key( $namen, $listen ) as $art => $name ) {
			$neu .= '<div class="kritik-punkte__' . $art . '"><h2>' . esc_html( $name ) . '</h2><ul>' . implode( '', $listen[ $art ] ) . '</ul></div>';
		}
		array_splice( $stuecke, $von, $bis - $von + 1, array( $neu . '</div>' ) );
		$html = implode( '', $stuecke );
	}
	return (string) preg_replace_callback(
		'#<(h[2-4]|p|div)\b[^>]*>(?:(?!</?(?:h[2-4]|p|div)\b).)*?final\s+rating.*?</\1>\s*#isu',
		static fn( array $m ): string => preg_match( TAMIL_SITE_KRITIK_ZEILE, tamil_site_kritik_klar( $m[0] ) ) && mb_strlen( tamil_site_kritik_klar( $m[0] ) ) < 80 ? '' : $m[0],
		$html
	);
}

add_filter(
	'the_content',
	static fn( $html ): string => is_singular( 'post' ) && in_the_loop() && tamil_site_kritik( (int) get_the_ID() ) ? tamil_site_kritik_inhalt( (string) $html ) : (string) $html,
	12 // nach wpautop, vor Anzeigen und Galerien
);

/**
 * „Review“ für Google. Der Film heißt wie die Überschrift ohne das Wort „Kritik“.
 *
 * @return array<string,mixed> Leer, wenn der Beitrag keine Wertung hat oder der Filmtitel nicht klar ist.
 */
function tamil_site_kritik_schema( WP_Post $post ): array {
	$k    = tamil_site_kritik( $post->ID );
	$film = trim( (string) preg_replace( '/^(?:film)?kritik\s*[:–-]\s*|\s*[:–-]\s*(?:die\s+)?(?:film)?kritik$/iu', '', tamil_site_kritik_klar( $post->post_title ), 1, $mal ) );
	if ( ! $k || ! $mal || '' === $film ) {
		return array();
	}
	return array(
		'@context'      => 'https://schema.org',
		'@type'         => 'Review',
		'url'           => get_permalink( $post ),
		'datePublished' => get_post_time( 'c', false, $post ),
		'itemReviewed'  => array(
			'@type' => 'Movie',
			'name'  => $film,
		),
		'reviewRating'  => array(
			'@type'       => 'Rating',
			'ratingValue' => (float) str_replace( ',', '.', $k['note'] ),
			'bestRating'  => 10,
			'worstRating' => 0,
		),
		'author'        => array(
			'@type' => 'Organization',
			'name'  => get_bloginfo( 'name' ),
			'url'   => home_url( '/' ),
		),
	);
}
