<?php
/**
 * Suche auf der Website: eigener Suchindex statt der einfachen Volltextsuche von WordPress.
 *
 * WordPress sucht nur in Titel, Auszug und Text und vergleicht Zeichen für Zeichen. „Zuerich“ findet so nichts, „Zürich“
 * nicht den Ort der Meldung, „Konzerte“ nicht „Konzert“, und ein Tippfehler endet auf einer leeren Seite. Hier liegt je
 * veröffentlichtem Beitrag eine Zeile mit vereinheitlichtem Text (klein, ohne Umlaute und Akzente) aus Titel, Rubriken,
 * Schlagwörtern, Orten, Vorspann und Inhalt.
 *
 * Reihenfolge der Treffer: erst Beiträge, bei denen alle Suchwörter in Überschrift, Ort oder Schlagwort stehen, dann die
 * übrigen; innerhalb beider Gruppen die neuesten zuerst.
 *
 * Der Index pflegt sich selbst: Jedes Speichern schreibt die Zeile neu, fehlende Zeilen holt die nächste Suche nach.
 */

defined( 'ABSPATH' ) || exit;

/**
 * So viele fehlende Beiträge nimmt ein einzelner Aufruf höchstens in den Index auf.
 */
define( 'TAMIL_SITE_SUCHE_NACHHOLEN', 400 );

tamil_site_upgrade_schritt( 5, 'suchindex', 'tamil_site_suche_tabelle_anlegen' );

function tamil_site_suche_tabelle(): string {
	global $wpdb;
	return $wpdb->prefix . 'tamil_suche';
}

/**
 * Tabelle anlegen oder angleichen (Upgrade-Schritt, idempotent).
 */
function tamil_site_suche_tabelle_anlegen(): void {
	global $wpdb;
	require_once ABSPATH . 'wp-admin/includes/upgrade.php';
	$t = tamil_site_suche_tabelle();
	$c = $wpdb->get_charset_collate();
	dbDelta(
		"CREATE TABLE {$t} (
 post_id bigint(20) unsigned NOT NULL,
 titel text NOT NULL,
 begriffe text NOT NULL,
 inhalt longtext NOT NULL,
 PRIMARY KEY  (post_id)
) {$c};"
	);
	if ( $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $t ) ) !== $t ) {
		throw new RuntimeException( 'Tabelle ' . esc_html( $t ) . ' fehlt nach dbDelta' );
	}
}

/**
 * Text vereinheitlichen: klein, Umlaute und Akzente weg, nur Buchstaben und Ziffern, ein Leerzeichen zwischen Wörtern.
 * „Zürich“, „Zuerich“ und „Zurich“ werden gleich. Tamilische Schrift bleibt samt Vokalzeichen erhalten.
 */
function tamil_site_suche_norm( string $text ): string {
	$text = mb_strtolower( html_entity_decode( $text, ENT_QUOTES | ENT_HTML5, 'UTF-8' ), 'UTF-8' );
	$text = strtolower( remove_accents( $text ) );
	$text = str_replace( array( 'ae', 'oe', 'ue' ), array( 'a', 'o', 'u' ), $text );
	$text = (string) preg_replace( '/[^\p{L}\p{M}\p{N}]+/u', ' ', $text );
	return trim( $text );
}

/**
 * Gleichbedeutende Schreibweisen (schon vereinheitlicht). Wer ein Wort der Gruppe sucht, findet alle.
 *
 * @return array<int,array<int,string>>
 */
function tamil_site_suche_gleich(): array {
	/**
	 * Gruppen gleichbedeutender Suchwörter.
	 *
	 * @param array<int,array<int,string>> $gruppen Jede Gruppe ist eine Liste von Schreibweisen.
	 */
	$gruppen = (array) apply_filters(
		'tamil_site_suche_gleich',
		array(
			array( 'Diwali', 'Deepavali', 'Dipavali', 'Deepawali', 'தீபாவளி' ),
			array( 'Pongal', 'Thaipongal', 'பொங்கல்' ),
			array( 'Navaratri', 'Navarathri', 'Navarathiri' ),
			array( 'Puthandu', 'Puthaandu', 'Puthandhu', 'Varushapirappu' ),
			array( 'Ilaiyaraaja', 'Ilaiyaraja', 'Ilayaraja', 'Ilayaraaja', 'Illayaraja', 'இளையராஜா' ),
			array( 'Rahman', 'Rehman' ),
			array( 'Rajinikanth', 'Rajnikanth', 'Rajinikant', 'Rajini' ),
			array( 'Suriya', 'Surya', 'Sooriya' ),
			array( 'Kothu', 'Kottu', 'Koththu' ),
			array( 'Roti', 'Rotti', 'Rotty' ),
			array( 'Jaffna', 'Yalpanam', 'Yazhpanam', 'Yarlpanam', 'யாழ்ப்பாணம்' ),
			array( 'Tamilisch', 'Tamil', 'Tamilen', 'தமிழ்' ),
			array( 'Schweiz', 'Schweizer', 'Switzerland', 'Suisse' ),
			array( 'Österreich', 'Austria' ),
			array( 'Deutschland', 'Germany' ),
			array( 'Wien', 'Vienna' ),
			array( 'Genf', 'Genève', 'Geneva' ),
			array( 'München', 'Munich' ),
			array( 'Köln', 'Cologne' ),
		)
	);
	return array_map( static fn( $gruppe ): array => array_map( 'tamil_site_suche_norm', array_map( 'strval', (array) $gruppe ) ), $gruppen );
}

/**
 * Suchwörter einer Anfrage: je Wort alle Schreibweisen, von denen eine vorkommen muss. Einzelne Buchstaben und
 * Füllwörter fallen weg, solange noch etwas übrig bleibt. Höchstens acht Wörter.
 *
 * @return array<int,array<int,string>>
 */
function tamil_site_suche_woerter( string $anfrage ): array {
	$alle = array_values( array_unique( array_filter( explode( ' ', tamil_site_suche_norm( $anfrage ) ), 'strlen' ) ) );
	// Füllwörter in der vereinheitlichten Schreibweise („für“ → „fur“).
	$fuell = array( 'der', 'die', 'das', 'den', 'dem', 'des', 'ein', 'eine', 'und', 'oder', 'in', 'im', 'am', 'an', 'auf', 'bei', 'fur', 'mit', 'von', 'vom', 'zu', 'zum', 'zur', 'the', 'of', 'and' );
	$gut   = array_values( array_filter( $alle, static fn( string $w ): bool => mb_strlen( $w ) > 1 && ! in_array( $w, $fuell, true ) ) );
	$alle  = array_slice( $gut ? $gut : $alle, 0, 8 );
	$out   = array();
	foreach ( $alle as $wort ) {
		$formen = array( tamil_site_suche_stamm( $wort ) );
		foreach ( tamil_site_suche_gleich() as $gruppe ) {
			if ( in_array( $wort, $gruppe, true ) ) {
				$formen = array_merge( $formen, $gruppe );
			}
		}
		$out[] = array_values( array_unique( $formen ) );
	}
	return $out;
}

/**
 * Deutsche Endung abschneiden, damit Ein- und Mehrzahl einander finden („Konzerte“ → „konzert“). Mindestens vier
 * Zeichen bleiben stehen; tamilische Wörter und Zahlen bleiben, wie sie sind.
 */
function tamil_site_suche_stamm( string $wort ): string {
	if ( ! preg_match( '/^[a-z]{5,}$/', $wort ) ) {
		return $wort;
	}
	return (string) preg_replace( '/^([a-z]{4,}?)(?:en|ern|er|es|e|n|s)$/', '$1', $wort );
}

/**
 * Die Zeile eines Beitrags: Titel, Begriffe (Rubriken, Schlagwörter, Orte, Film) und Inhalt, jeweils vereinheitlicht und
 * mit Leerzeichen am Rand, damit „ wort“ den Wortanfang trifft.
 *
 * @return array{post_id:int,titel:string,begriffe:string,inhalt:string}
 */
function tamil_site_suche_zeile( WP_Post $post ): array {
	$id       = (int) $post->ID;
	$begriffe = array();
	foreach ( array( 'category', 'post_tag' ) as $taxonomie ) {
		$terme = get_the_terms( $id, $taxonomie );
		foreach ( is_array( $terme ) ? $terme : array() as $term ) {
			$begriffe[] = $term->name;
		}
	}
	foreach ( array( 'ort', 'event_ort', 'event_veranstalter' ) as $feld ) {
		$begriffe[] = (string) get_post_meta( $id, $feld, true );
	}
	$kino       = tamil_site_get_json( $id, 'kino_fakten' );
	$begriffe[] = is_scalar( $kino['film'] ?? '' ) ? (string) ( $kino['film'] ?? '' ) : '';
	$staedte    = array();
	foreach ( is_array( $kino['kinos'] ?? null ) ? $kino['kinos'] : array() as $k ) {
		if ( is_array( $k ) ) {
			$staedte[] = ( is_scalar( $k['stadt'] ?? '' ) ? (string) ( $k['stadt'] ?? '' ) : '' ) . ' ' . ( is_scalar( $k['kino'] ?? '' ) ? (string) ( $k['kino'] ?? '' ) : '' );
		}
	}
	$begriffe = array_merge( $begriffe, array_unique( $staedte ) );
	// Beiträge mit Passwort: nur die Überschrift, nie der geschützte Inhalt.
	$inhalt = '' !== $post->post_password ? '' : implode(
		' ',
		array(
			(string) get_post_meta( $id, 'standfirst', true ),
			$post->post_excerpt,
			wp_strip_all_tags( str_replace( '<', ' <', strip_shortcodes( $post->post_content ) ) ),
		)
	);
	return array(
		'post_id'  => $id,
		'titel'    => ' ' . tamil_site_suche_norm( wp_strip_all_tags( $post->post_title ) ) . ' ',
		'begriffe' => ' ' . tamil_site_suche_norm( implode( ' ', $begriffe ) ) . ' ',
		'inhalt'   => ' ' . tamil_site_suche_norm( $inhalt ) . ' ',
	);
}

/**
 * Beitrag in den Index schreiben oder, wenn er nicht (mehr) öffentlich ist, daraus entfernen.
 */
function tamil_site_suche_schreiben( int $post_id ): void {
	global $wpdb;
	$post = get_post( $post_id );
	// phpcs:disable WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- eigene Tabelle
	if ( $post instanceof WP_Post && 'post' === $post->post_type && 'publish' === $post->post_status ) {
		$wpdb->replace( tamil_site_suche_tabelle(), tamil_site_suche_zeile( $post ), array( '%d', '%s', '%s', '%s' ) );
	} else {
		$wpdb->delete( tamil_site_suche_tabelle(), array( 'post_id' => $post_id ), array( '%d' ) );
	}
	// phpcs:enable
}

/**
 * Steht die Tabelle? (Ohne sie gilt die Suche von WordPress.)
 */
function tamil_site_suche_bereit(): bool {
	return tamil_site_datenversion() >= 5;
}

/**
 * Geänderte Beiträge sammeln und am Ende des Aufrufs einmal schreiben: Radar und Editor setzen Felder und Schlagwörter
 * erst nach dem Beitrag.
 *
 * @param int  $post_id Beitrag; 0 = nichts hinzufügen.
 * @param bool $leeren  Liste danach leeren.
 * @return array<int,int>
 */
function tamil_site_suche_warteliste( int $post_id = 0, bool $leeren = false ): array {
	static $ids = array();
	if ( $post_id > 0 ) {
		$ids[ $post_id ] = $post_id;
	}
	$jetzt = $ids;
	if ( $leeren ) {
		$ids = array();
	}
	return $jetzt;
}

function tamil_site_suche_vormerken( $post_id ): void {
	if ( 'post' === get_post_type( (int) $post_id ) ) {
		tamil_site_suche_warteliste( (int) $post_id );
	}
}
add_action( 'save_post_post', 'tamil_site_suche_vormerken' );
add_action( 'set_object_terms', 'tamil_site_suche_vormerken' );
add_action( 'before_delete_post', 'tamil_site_suche_vormerken' );

/**
 * Felder, die im Index stehen.
 *
 * @param mixed  $meta_id  Nicht benutzt.
 * @param mixed  $post_id  Beitrag.
 * @param string $meta_key Feld.
 */
function tamil_site_suche_vormerken_feld( $meta_id, $post_id, $meta_key ): void {
	if ( in_array( $meta_key, array( 'standfirst', 'ort', 'event_ort', 'event_veranstalter', 'kino_fakten' ), true ) ) {
		tamil_site_suche_vormerken( $post_id );
	}
}
add_action( 'added_post_meta', 'tamil_site_suche_vormerken_feld', 10, 3 );
add_action( 'updated_post_meta', 'tamil_site_suche_vormerken_feld', 10, 3 );
add_action( 'deleted_post_meta', 'tamil_site_suche_vormerken_feld', 10, 3 );

function tamil_site_suche_warteliste_schreiben(): void {
	$ids = tamil_site_suche_warteliste( 0, true );
	if ( ! $ids || ! tamil_site_suche_bereit() ) {
		return;
	}
	foreach ( $ids as $id ) {
		tamil_site_suche_schreiben( $id );
	}
}
add_action( 'shutdown', 'tamil_site_suche_warteliste_schreiben', 5 );

/**
 * Rubrik oder Schlagwort umbenannt: Zeilen der Beiträge verwerfen, die nächste Suche baut sie neu.
 *
 * @param mixed  $term_id  Begriff.
 * @param mixed  $tt_id    Nicht benutzt.
 * @param string $taxonomy Taxonomie.
 */
function tamil_site_suche_begriff_geaendert( $term_id, $tt_id, $taxonomy ): void {
	if ( ! in_array( $taxonomy, array( 'category', 'post_tag' ), true ) || ! tamil_site_suche_bereit() ) {
		return;
	}
	global $wpdb;
	$ids = get_objects_in_term( (int) $term_id, $taxonomy );
	foreach ( is_array( $ids ) ? $ids : array() as $id ) {
		$wpdb->delete( tamil_site_suche_tabelle(), array( 'post_id' => (int) $id ), array( '%d' ) ); // phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- eigene Tabelle
	}
}
add_action( 'edited_term', 'tamil_site_suche_begriff_geaendert', 10, 3 );

/**
 * Veröffentlichte Beiträge ohne Zeile nachtragen (Erstaufbau, Import an WordPress vorbei), die neuesten zuerst.
 *
 * @return int Zahl der nachgetragenen Beiträge.
 */
function tamil_site_suche_nachholen( int $hoechstens = TAMIL_SITE_SUCHE_NACHHOLEN ): int {
	global $wpdb;
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- eigene Tabelle
	$ids = array_map( 'intval', $wpdb->get_col( $wpdb->prepare( "SELECT p.ID FROM {$wpdb->posts} p LEFT JOIN %i s ON s.post_id = p.ID WHERE p.post_type = 'post' AND p.post_status = 'publish' AND s.post_id IS NULL ORDER BY p.post_date DESC LIMIT %d", tamil_site_suche_tabelle(), $hoechstens ) ) );
	if ( $ids ) {
		_prime_post_caches( $ids );
	}
	foreach ( $ids as $id ) {
		tamil_site_suche_schreiben( $id );
	}
	return count( $ids );
}

/**
 * Beiträge zu Suchwörtern, in der Reihenfolge der Ausgabe.
 *
 * @param array<int,array<int,string>> $woerter Aus tamil_site_suche_woerter().
 * @param bool                         $alle    Alle Wörter müssen vorkommen (sonst reicht eines).
 * @return array<int,int>
 */
function tamil_site_suche_ids( array $woerter, bool $alle = true ): array {
	global $wpdb;
	if ( ! $woerter ) {
		return array();
	}
	$vorn   = array();
	$irgend = array();
	$w_vorn = array();
	$w_alle = array();
	foreach ( $woerter as $formen ) {
		$a = array();
		$b = array();
		foreach ( $formen as $form ) {
			// Kurze Wörter nur am Wortanfang („ost“ soll nicht „Kosten“ finden), längere auch mitten im Wort
			// („fest“ findet „Tamilfest“).
			$like     = '%' . ( mb_strlen( $form ) < 4 ? ' ' : '' ) . $wpdb->esc_like( $form ) . '%';
			$a[]      = '( s.titel LIKE %s OR s.begriffe LIKE %s )';
			$b[]      = '( s.titel LIKE %s OR s.begriffe LIKE %s OR s.inhalt LIKE %s )';
			$w_vorn[] = $like;
			$w_vorn[] = $like;
			array_push( $w_alle, $like, $like, $like );
		}
		$vorn[]   = '( ' . implode( ' OR ', $a ) . ' )';
		$irgend[] = '( ' . implode( ' OR ', $b ) . ' )';
	}
	$sql = 'SELECT p.ID FROM %i s INNER JOIN ' . $wpdb->posts . " p ON p.ID = s.post_id WHERE p.post_type = 'post' AND p.post_status = 'publish' AND ( "
		. implode( $alle ? ' AND ' : ' OR ', $irgend ) . ' ) ORDER BY CASE WHEN ' . implode( ' AND ', $vorn ) . ' THEN 0 ELSE 1 END, p.post_date DESC, p.ID DESC';
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching, WordPress.DB.PreparedSQL.NotPrepared -- Bausteine oben sind fest, alle Werte laufen durch prepare()
	return array_map( 'intval', $wpdb->get_col( $wpdb->prepare( $sql, array_merge( array( tamil_site_suche_tabelle() ), $w_alle, $w_vorn ) ) ) );
}

/**
 * Tippfehler: für jedes Suchwort ohne Treffer das ähnlichste Wort aus Überschriften und Schlagwörtern einsetzen.
 *
 * @return string Vorschlag in normaler Schreibweise; leer, wenn es keinen mit Treffern gibt.
 */
function tamil_site_suche_vorschlag( string $anfrage ): string {
	global $wpdb;
	$eigene = preg_split( '/\s+/u', trim( $anfrage ), -1, PREG_SPLIT_NO_EMPTY );
	if ( ! $eigene || count( $eigene ) > 6 ) {
		return '';
	}
	$schatz = null;
	$neu    = false;
	foreach ( $eigene as $i => $wort ) {
		$norm = tamil_site_suche_norm( $wort );
		if ( ! preg_match( '/^(?=.*[a-z])[a-z0-9]{4,40}$/', $norm ) || tamil_site_suche_ids( array( array( tamil_site_suche_stamm( $norm ) ) ) ) ) {
			continue;
		}
		if ( null === $schatz ) {
			// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- Wortschatz nur bei leerem Ergebnis
			$titel  = $wpdb->get_col( "SELECT post_title FROM {$wpdb->posts} WHERE post_type = 'post' AND post_status = 'publish' ORDER BY post_date DESC LIMIT 3000" );
			$marken = get_terms(
				array(
					'taxonomy' => array( 'post_tag', 'category' ),
					'fields'   => 'names',
					'number'   => 3000,
				)
			);
			$schatz = array();
			foreach ( array_merge( $titel, is_array( $marken ) ? $marken : array(), array_merge( array(), ...tamil_site_suche_gleich() ) ) as $text ) {
				preg_match_all( '/[\p{L}\p{M}\p{N}]{4,}/u', html_entity_decode( (string) $text, ENT_QUOTES, 'UTF-8' ), $m );
				foreach ( $m[0] as $original ) {
					$schluessel            = tamil_site_suche_norm( $original );
					$schatz[ $schluessel ] = array( $schatz[ $schluessel ][0] ?? $original, ( $schatz[ $schluessel ][1] ?? 0 ) + 1 );
				}
			}
		}
		if ( isset( $schatz[ $norm ] ) ) {
			continue; // richtig geschrieben, nur ohne Beitrag
		}
		$beste  = '';
		$abst   = strlen( $norm ) < 7 ? 1 : 2;
		$dreher = array(); // zwei vertauschte Nachbarn zählen als eine Abweichung
		$ende   = strlen( $norm ) - 1;
		for ( $n = 0; $n < $ende; $n++ ) {
			$dreher[] = substr( $norm, 0, $n ) . $norm[ $n + 1 ] . $norm[ $n ] . substr( $norm, $n + 2 );
		}
		$besser = array( $abst + 1, 0 );
		foreach ( $schatz as $schluessel => [ $original, $zahl ] ) {
			$schluessel = (string) $schluessel;
			if ( abs( strlen( $schluessel ) - strlen( $norm ) ) > $abst || strlen( $schluessel ) > 255 ) {
				continue;
			}
			$d = in_array( $schluessel, $dreher, true ) ? 1 : levenshtein( $norm, $schluessel );
			if ( $d > 1 && $schluessel[0] !== $norm[0] ) {
				continue; // zwei Abweichungen und anderer Anfangsbuchstabe: meist ein anderes Wort
			}
			if ( $d < $besser[0] || ( $d === $besser[0] && $d <= $abst && $zahl > $besser[1] ) ) {
				$beste  = $original;
				$besser = array( $d, $zahl );
			}
		}
		if ( '' !== $beste && $besser[0] <= $abst ) {
			$eigene[ $i ] = $beste;
			$neu          = true;
		}
	}
	$vorschlag = implode( ' ', $eigene );
	return $neu && tamil_site_suche_ids( tamil_site_suche_woerter( $vorschlag ), false ) ? $vorschlag : '';
}

/**
 * Zusatzangaben zur laufenden Suche: trifft nur ein Teil der Wörter zu, und gibt es einen Vorschlag?
 *
 * @param array{teilweise:bool,vorschlag:string}|null $setzen Neuer Stand.
 * @return array{teilweise:bool,vorschlag:string}
 */
function tamil_site_suche_stand( ?array $setzen = null ): array {
	static $stand = array(
		'teilweise' => false,
		'vorschlag' => '',
	);
	if ( null !== $setzen ) {
		$stand = $setzen;
	}
	return $stand;
}

/**
 * Hauptabfrage der Suchseite auf den Index umstellen.
 */
function tamil_site_suche_abfrage( WP_Query $query ): void {
	if ( is_admin() || ! $query->is_main_query() || ! $query->is_search() || ! tamil_site_suche_bereit() ) {
		return;
	}
	$anfrage = mb_substr( trim( (string) $query->get( 's' ) ), 0, 200 );
	if ( '' === $anfrage ) {
		return;
	}
	tamil_site_suche_nachholen();
	$woerter = tamil_site_suche_woerter( $anfrage );
	$ids     = tamil_site_suche_ids( $woerter );
	$stand   = array(
		'teilweise' => false,
		'vorschlag' => '',
	);
	if ( ! $ids && $woerter ) {
		$stand['vorschlag'] = tamil_site_suche_vorschlag( $anfrage );
		if ( count( $woerter ) > 1 ) {
			$ids                = tamil_site_suche_ids( $woerter, false );
			$stand['teilweise'] = (bool) $ids;
		}
	}
	tamil_site_suche_stand( $stand );
	$query->set( 'post_type', 'post' );
	$query->set( 'post__in', $ids ? $ids : array( 0 ) );
	$query->set( 'orderby', 'post__in' );
	$query->set( 'ignore_sticky_posts', true );
	$query->set( 'tamil_suchindex', true );
}
add_action( 'pre_get_posts', 'tamil_site_suche_abfrage', 20 );

/**
 * Die Textsuche von WordPress entfällt, wenn der Index die Treffer schon bestimmt hat.
 *
 * @param string   $sql   Suchbedingung.
 * @param WP_Query $query Abfrage.
 */
function tamil_site_suche_ohne_like( $sql, $query ): string {
	return $query instanceof WP_Query && $query->get( 'tamil_suchindex' ) ? '' : (string) $sql;
}
add_filter( 'posts_search', 'tamil_site_suche_ohne_like', 10, 2 );

/**
 * Reihenfolge der Treffer als Text statt als FIELD()-Liste: SQLite erlaubt einer Funktion höchstens 127 Werte, ab
 * 127 Treffern blieb die Suche dort sonst leer.
 *
 * @param string   $sql   Sortierung.
 * @param WP_Query $query Abfrage.
 */
function tamil_site_suche_reihenfolge( $sql, $query ): string {
	if ( ! $query instanceof WP_Query || ! $query->get( 'tamil_suchindex' ) ) {
		return (string) $sql;
	}
	global $wpdb;
	return "INSTR( '," . implode( ',', array_map( 'intval', (array) $query->get( 'post__in' ) ) ) . ",', CONCAT( ',', {$wpdb->posts}.ID, ',' ) )";
}
add_filter( 'posts_orderby', 'tamil_site_suche_reihenfolge', 10, 2 );

/**
 * Seiten, deren Titel zur Anfrage passt („Kontakt“, „Werben“): Die Trefferliste zeigt nur Beiträge.
 *
 * @return array<int,WP_Post>
 */
function tamil_site_suche_seiten( string $anfrage, int $hoechstens = 3 ): array {
	$woerter = tamil_site_suche_woerter( $anfrage );
	$treffer = array();
	foreach ( $woerter ? get_pages( array( 'post_status' => 'publish' ) ) : array() as $seite ) {
		$titel = ' ' . tamil_site_suche_norm( $seite->post_title . ' ' . $seite->post_name ) . ' ';
		foreach ( $woerter as $formen ) {
			$passt = false;
			foreach ( $formen as $form ) {
				$passt = $passt || str_contains( $titel, ' ' . $form );
			}
			if ( ! $passt ) {
				continue 2;
			}
		}
		$treffer[] = $seite;
	}
	return array_slice( $treffer, 0, $hoechstens );
}

/**
 * Ziele, die weder Beitrag noch Seite sind (Stadtseiten des Themes: „Berlin“ → „Kino und Events in Berlin“).
 *
 * @return array<int,array{titel:string,url:string,art:string}>
 */
function tamil_site_suche_ziele( string $anfrage ): array {
	/**
	 * Weitere Ziele zu einer Suche; sie stehen vor den Beiträgen.
	 *
	 * @param array<int,array{titel:string,url:string,art:string}> $ziele   Standard: keine.
	 * @param string                                               $anfrage Vereinheitlichte Anfrage (tamil_site_suche_norm()).
	 */
	return array_slice( (array) apply_filters( 'tamil_site_suche_ziele', array(), tamil_site_suche_norm( $anfrage ) ), 0, 2 );
}

/**
 * Vorschläge beim Tippen: GET tamil-site/v1/suche?s=… → passende Seiten und die ersten Beiträge, bei Tippfehlern das
 * ähnlichste Wort. Die Eingabe wird nirgends gespeichert.
 */
function tamil_site_suche_route(): void {
	register_rest_route(
		'tamil-site/v1',
		'/suche',
		array(
			'methods'             => 'GET',
			'permission_callback' => '__return_true',
			'callback'            => 'tamil_site_suche_antwort',
			'args'                => array(
				's' => array(
					'type'      => 'string',
					'required'  => true,
					'minLength' => 2,
					'maxLength' => 80,
				),
			),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_suche_route' );

function tamil_site_suche_antwort( WP_REST_Request $request ): WP_REST_Response {
	$anfrage = trim( (string) $request['s'] );
	$woerter = tamil_site_suche_bereit() ? tamil_site_suche_woerter( $anfrage ) : array();
	$ids     = $woerter ? array_slice( tamil_site_suche_ids( $woerter ), 0, 6 ) : array();
	$antwort = array(
		'vorschlag' => '',
		'treffer'   => array(),
	);
	if ( $ids ) {
		_prime_post_caches( $ids, true, false );
	} elseif ( $woerter ) {
		$antwort['vorschlag'] = tamil_site_suche_vorschlag( $anfrage );
	}
	// Rubrik mit diesem Namen („Kino“, „Küche“) zuerst
	$norm = tamil_site_suche_norm( $anfrage );
	foreach ( '' === $norm ? array() : get_categories( array( 'parent' => 0 ) ) as $rubrik ) {
		if ( str_starts_with( tamil_site_suche_norm( $rubrik->name ), $norm ) ) {
			$antwort['treffer'][] = array(
				'titel' => html_entity_decode( $rubrik->name, ENT_QUOTES, 'UTF-8' ),
				'url'   => (string) get_category_link( $rubrik ),
				'art'   => __( 'Rubrik', 'tamil-site' ),
			);
		}
	}
	$antwort['treffer'] = array_merge( $antwort['treffer'], $woerter ? tamil_site_suche_ziele( $anfrage ) : array() );
	foreach ( $woerter ? tamil_site_suche_seiten( $anfrage, 2 ) : array() as $seite ) {
		$antwort['treffer'][] = array(
			'titel' => wp_strip_all_tags( html_entity_decode( get_the_title( $seite ), ENT_QUOTES, 'UTF-8' ) ),
			'url'   => (string) get_permalink( $seite ),
			'art'   => __( 'Seite', 'tamil-site' ),
		);
	}
	foreach ( $ids as $id ) {
		$rubriken             = get_the_category( $id );
		$antwort['treffer'][] = array(
			'titel' => wp_strip_all_tags( html_entity_decode( get_the_title( $id ), ENT_QUOTES, 'UTF-8' ) ),
			'url'   => (string) get_permalink( $id ),
			'art'   => ( $rubriken ? html_entity_decode( $rubriken[0]->name, ENT_QUOTES, 'UTF-8' ) . ', ' : '' ) . get_the_date( 'j.n.Y', $id ),
		);
	}
	$antwort['treffer'] = array_slice( $antwort['treffer'], 0, 7 );
	$rest               = new WP_REST_Response( $antwort );
	$rest->header( 'Cache-Control', 'private, max-age=60' );
	return $rest;
}
