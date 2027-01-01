<?php
/**
 * Ältere Beiträge im Text verlinken: schlägt im Editor bis zu drei veröffentlichte Beiträge vor, die zum Thema passen
 * und noch nicht verlinkt sind. Ein Klick setzt „Mehr dazu: …“ hinter den passenden Absatz. Leser finden so den
 * Zusammenhang, und Google die älteren Artikel. Vorgeschlagen wird nach seltenen gemeinsamen Wörtern in Überschrift
 * und Schlagwörtern; vergangene Termine und abgelaufene Kinolisten bleiben weg.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Passende Beiträge.
 *
 * @param int[] $tags Schlagwörter des Beitrags (Stand des Editors).
 * @return array<int,array{id:int,titel:string,url:string,datum:string,wort:string}> Beste zuerst, höchstens drei.
 */
function tamil_site_verweise( string $titel, string $inhalt, array $tags = array(), int $post_id = 0 ): array {
	global $wpdb;
	if ( ! tamil_site_suche_bereit() ) {
		return array();
	}
	$namen = array();
	foreach ( $tags as $tag ) {
		$term    = get_term( (int) $tag, 'post_tag' );
		$namen[] = $term instanceof WP_Term ? $term->name : '';
	}
	$themen = tamil_site_verweise_woerter( implode( ' ', $namen ) );
	$meine  = array_slice( array_values( array_unique( array_merge( $themen, tamil_site_verweise_woerter( $titel ) ) ) ), 0, 20 );
	if ( ! $meine ) {
		return array();
	}
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- eigener Suchindex, nur Überschriften und Begriffe
	$zeilen  = (array) $wpdb->get_results( $wpdb->prepare( "SELECT s.post_id, s.titel, s.begriffe, p.post_date FROM %i s INNER JOIN {$wpdb->posts} p ON p.ID = s.post_id WHERE p.post_type = 'post' AND p.post_status = 'publish' AND p.post_password = '' AND p.ID <> %d ORDER BY p.post_date DESC LIMIT 5000", tamil_site_suche_tabelle(), $post_id ) );
	$wie_oft = array_fill_keys( $meine, 0 );
	$treffer = array();
	foreach ( $zeilen as $z ) {
		foreach ( $meine as $wort ) {
			$oben = str_contains( $z->titel, ' ' . $wort );
			if ( $oben || str_contains( $z->begriffe, ' ' . $wort ) ) {
				++$wie_oft[ $wort ];
				$treffer[ (int) $z->post_id ][ $wort ] = $oben ? 2 : 1;
			}
		}
	}
	// Ein Wort, das in jedem zehnten Beitrag steht („Tamil“, „Deutschland“), verbindet nichts.
	$grenze = max( 3, count( $zeilen ) / 10 );
	$punkte = array();
	$worte  = array();
	foreach ( $treffer as $id => $gefunden ) {
		$wert  = 0.0;
		$thema = false;
		$zahl  = 0;
		foreach ( $gefunden as $wort => $gewicht ) {
			if ( $wie_oft[ $wort ] <= $grenze ) {
				++$zahl;
				// Im Schlagwort steht das Thema; ein Wort nur in beiden Überschriften („zurück“) kann Zufall sein.
				$thema = $thema || in_array( $wort, $themen, true ) || 1 === $gewicht;
				$wert += $gewicht * log( 1 + count( $zeilen ) / $wie_oft[ $wort ] );
				if ( empty( $worte[ $id ] ) || $wie_oft[ $wort ] < $wie_oft[ $worte[ $id ] ] ) {
					$worte[ $id ] = $wort;
				}
			}
		}
		if ( $thema || $zahl > 1 ) {
			$punkte[ $id ] = $wert;
		}
	}
	// Gleich gut: der neuere Beitrag zuerst (die Zeilen kommen schon so sortiert, arsort hält die Reihenfolge).
	arsort( $punkte );
	$aus = array();
	foreach ( array_keys( $punkte ) as $id ) {
		$url = (string) get_permalink( $id );
		if ( str_contains( $inhalt, (string) wp_make_link_relative( $url ) ) || tamil_site_verweis_vorbei( $id ) ) {
			continue;
		}
		$aus[] = array(
			'id'    => $id,
			'titel' => html_entity_decode( wp_strip_all_tags( get_the_title( $id ) ), ENT_QUOTES, 'UTF-8' ),
			'url'   => $url,
			'datum' => (string) get_the_date( 'j. F Y', $id ),
			'wort'  => $worte[ $id ],
		);
		if ( 3 === count( $aus ) ) {
			break;
		}
	}
	return $aus;
}

/**
 * Wortstämme, die ein Thema ausmachen: ab vier Buchstaben, ohne Füllwörter und ohne Namen der Rubriken.
 *
 * @return string[]
 */
function tamil_site_verweise_woerter( string $text ): array {
	$fuell    = array( 'aber', 'alle', 'allem', 'also', 'auch', 'beim', 'damit', 'dann', 'dass', 'dein', 'diese', 'dieser', 'dieses', 'doch', 'durch', 'eine', 'einem', 'einen', 'einer', 'eines', 'euch', 'euer', 'erste', 'ersten', 'geht', 'gibt', 'haben', 'hier', 'ihre', 'immer', 'jetzt', 'kann', 'kommt', 'konnen', 'macht', 'mehr', 'mein', 'nach', 'neue', 'neuen', 'neuer', 'neues', 'nicht', 'noch', 'oder', 'ohne', 'schon', 'sein', 'seine', 'seiner', 'sich', 'sind', 'statt', 'uber', 'unter', 'viele', 'warum', 'weiter', 'wenn', 'werden', 'wieder', 'will', 'wird', 'wurde', 'zwei', 'drei', 'zwischen', 'januar', 'februar', 'marz', 'april', 'juni', 'juli', 'august', 'september', 'oktober', 'november', 'dezember', 'deutschland', 'deutsche', 'deutschen', 'schweiz', 'schweizer', 'osterreich', 'tamil', 'tamilen', 'tamilisch', 'tamilische', 'tamilischen', 'tamilischer', 'indien', 'indische', 'indischen', 'film', 'filme', 'kino', 'kinos', 'musik', 'fest', 'konzert', 'event' );
	$rubriken = array_map( 'tamil_site_suche_norm', (array) get_terms( array( 'taxonomy' => 'category', 'hide_empty' => false, 'fields' => 'names' ) ) ); // phpcs:ignore WordPress.Arrays.ArrayDeclarationSpacing.AssociativeArrayFound
	$woerter  = array_filter(
		explode( ' ', tamil_site_suche_norm( $text ) ),
		static fn( string $w ): bool => mb_strlen( $w ) > 3 && ! ctype_digit( $w ) && ! in_array( $w, $fuell, true ) && ! in_array( $w, $rubriken, true )
	);
	return array_slice( array_values( array_unique( array_map( 'tamil_site_suche_stamm', $woerter ) ) ), 0, 20 );
}

/**
 * Ist der Beitrag überholt: Termin vorbei oder Kinoliste abgelaufen?
 */
function tamil_site_verweis_vorbei( int $id ): bool {
	$heute = current_time( 'Y-m-d' );
	$tag   = (string) get_post_meta( $id, 'event_ende', true );
	$tag   = substr( '' !== $tag ? $tag : (string) get_post_meta( $id, 'event_datum', true ), 0, 10 );
	if ( '' !== $tag ) {
		return $tag < $heute;
	}
	return tamil_site_get_json( $id, 'kino_fakten' ) && get_post_time( 'Y-m-d', false, $id ) < gmdate( 'Y-m-d', strtotime( $heute . ' -21 days' ) );
}

function tamil_site_verweise_route(): void {
	register_rest_route(
		'tamil-site/v1',
		'/verweise/(?P<id>\d+)',
		array(
			'methods'             => 'POST',
			'callback'            => static fn( WP_REST_Request $r ): WP_REST_Response => new WP_REST_Response(
				tamil_site_verweise( (string) $r['titel'], (string) $r['inhalt'], array_map( 'absint', (array) $r['tags'] ), (int) $r['id'] )
			),
			'permission_callback' => static fn( WP_REST_Request $r ): bool => current_user_can( 'edit_post', (int) $r['id'] ),
			'args'                => array(
				'titel'  => array( 'type' => 'string' ),
				'inhalt' => array( 'type' => 'string' ),
				'tags'   => array(
					'type'    => 'array',
					'items'   => array( 'type' => 'integer' ),
					'default' => array(),
				),
			),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_verweise_route' );
