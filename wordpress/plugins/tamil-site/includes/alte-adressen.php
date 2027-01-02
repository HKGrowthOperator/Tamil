<?php
/**
 * Alte Adressen: merkt sich, welche Seiten Besucher vergeblich aufrufen, und macht aus einer toten Adresse mit einem
 * Klick eine Weiterleitung. Nach dem Umzug auf tamil.de zeigt die Liste, welche alten Links noch fehlen.
 *
 * Gespeichert werden nur der Pfad, die Zahl der Aufrufe und der letzte Tag: keine IP-Adresse, keine Herkunft, keine
 * Parameter. Höchstens 300 Adressen; ist die Liste voll, weicht die am längsten nicht aufgerufene mit den wenigsten
 * Aufrufen.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_TOTE_OPTION = 'tamil_site_tote_adressen';
const TAMIL_SITE_TOTE_MAX    = 300;

/**
 * Lohnt es sich, den Pfad zu merken? Angriffsversuche (wp-login, .php, .env …) und Dateien nicht.
 */
function tamil_site_tote_zaehlt( string $pfad ): bool {
	return strlen( $pfad ) <= 200 && '/' !== $pfad
		&& ! preg_match( '#^/(wp-|\.|(feed|xmlrpc|cgi-bin|vendor|admin|phpmyadmin|backup|old|api)(/|$))#', $pfad )
		&& ! preg_match( '#\.(?!html?/?$|pdf/?$)[a-z0-9]{1,6}/?$#', $pfad )
		&& ! preg_match( '#[<>"\'{}|\\\\]|%3c|%3e|%00|\.\./#', $pfad );
}

/**
 * Gemerkte Adressen: Pfad → [Aufrufe, letzter Tag].
 *
 * @return array<string,array{0:int,1:string}>
 */
function tamil_site_tote_adressen(): array {
	$liste = get_option( TAMIL_SITE_TOTE_OPTION, array() );
	return is_array( $liste ) ? $liste : array();
}

function tamil_site_tote_merken( string $pfad ): void {
	$liste = tamil_site_tote_adressen();
	if ( ! isset( $liste[ $pfad ] ) && count( $liste ) >= TAMIL_SITE_TOTE_MAX ) {
		uasort( $liste, static fn( $a, $b ) => $a <=> $b ); // wenigste Aufrufe, dann ältester Tag
		array_shift( $liste );
	}
	$liste[ $pfad ] = array( (int) ( $liste[ $pfad ][0] ?? 0 ) + 1, current_time( 'Y-m-d' ) );
	update_option( TAMIL_SITE_TOTE_OPTION, $liste, false );
}

/**
 * Spät in template_redirect: Die Weiterleitungen und das Erraten durch WordPress hatten ihre Gelegenheit.
 */
function tamil_site_tote_erfassen(): void {
	if ( ! is_404() || is_user_logged_in() || 'GET' !== ( $_SERVER['REQUEST_METHOD'] ?? '' ) ) {
		return;
	}
	$pfad = tamil_site_normalize_path( (string) ( $_SERVER['REQUEST_URI'] ?? '/' ) ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput -- nur der Pfad, unten geprüft
	if ( tamil_site_tote_zaehlt( $pfad ) ) {
		tamil_site_tote_merken( $pfad );
	}
}
add_action( 'template_redirect', 'tamil_site_tote_erfassen', 999 );

/**
 * Gibt es auf dieser Website etwas unter dem Pfad? (Beitrag, Seite, Rubrik, Schlagwort, Übersicht.)
 */
function tamil_site_ziel_gibt_es( string $pfad ): bool {
	$pfad = tamil_site_normalize_path( $pfad );
	if ( '/' === $pfad || in_array( $pfad, array( '/feed/', '/termine.ics/', '/feste.ics/', '/news-sitemap.xml/' ), true ) ) {
		return true;
	}
	// Seiten des Themes ohne Eintrag unter „Seiten“: /feste/, /wochenende/, /gemerkt/, /stadt/berlin/
	if ( ( function_exists( 'tamil_eigene_seite' ) && isset( tamil_eigene_seite()[ trim( $pfad, '/' ) ] ) )
		|| ( function_exists( 'tamil_staedte_aktuell' ) && preg_match( '#^/stadt/(?:([^/]+)/)?$#', $pfad, $m ) && ( ! isset( $m[1] ) || isset( tamil_staedte_aktuell()[ rawurldecode( $m[1] ) ] ) ) ) ) {
		return true;
	}
	$id = url_to_postid( home_url( $pfad ) );
	if ( $id ) {
		return 'publish' === get_post_status( $id );
	}
	foreach ( array( 'category', 'post_tag' ) as $taxonomie ) {
		$basis = '/' . trim( (string) get_option( 'category' === $taxonomie ? 'category_base' : 'tag_base' ), '/' ) . '/';
		$basis = '//' === $basis ? ( 'category' === $taxonomie ? '/category/' : '/tag/' ) : $basis;
		if ( str_starts_with( $pfad, $basis ) ) {
			$teile = explode( '/', trim( substr( $pfad, strlen( $basis ) ), '/' ) );
			return (bool) get_term_by( 'slug', (string) end( $teile ), $taxonomie );
		}
	}
	foreach ( get_post_types( array( 'has_archive' => true ), 'names' ) as $typ ) {
		if ( tamil_site_normalize_path( (string) get_post_type_archive_link( $typ ) ) === $pfad ) {
			return true;
		}
	}
	return false;
}

/**
 * Passendes Ziel für eine tote Adresse: gleicher Kurzname, sonst der beste Beitrag zu den Wörtern der Adresse, sonst
 * eine Rubrik gleichen Namens. Leer, wenn nichts passt.
 */
function tamil_site_tote_vorschlag( string $pfad ): string {
	$teile = array_values( array_filter( explode( '/', preg_replace( '/\.(html?|pdf)$/', '', trim( rawurldecode( $pfad ), '/' ) ) ) ) );
	$kurz  = (string) end( $teile );
	if ( '' === $kurz ) {
		return '';
	}
	// WordPress hängt bei doppelten Titeln „-2“ an: erst genau so suchen, dann ohne die Zahl
	$ohne = (string) preg_replace( '/-\d{1,3}$/', '', $kurz );
	if ( $ohne !== $kurz && '' !== $ohne && ! get_page_by_path( $kurz, OBJECT, array( 'post', 'page' ) ) ) {
		$kurz = $ohne;
	}
	$treffer = get_posts(
		array(
			'name'        => sanitize_title( $kurz ),
			'post_type'   => array( 'post', 'page' ),
			'post_status' => 'publish',
			'numberposts' => 1,
		)
	);
	if ( $treffer ) {
		return tamil_site_normalize_path( (string) get_permalink( $treffer[0] ) );
	}
	$rubrik = get_term_by( 'slug', sanitize_title( $kurz ), 'category' );
	if ( $rubrik ) {
		return tamil_site_normalize_path( (string) get_category_link( $rubrik ) );
	}
	if ( tamil_site_suche_bereit() ) {
		$woerter = tamil_site_suche_woerter( str_replace( array( '-', '_' ), ' ', $kurz ) );
		$ids     = count( $woerter ) > 1 || mb_strlen( (string) ( $woerter[0][0] ?? '' ) ) > 5 ? tamil_site_suche_ids( $woerter ) : array();
		// Ein einzelnes Wort irgendwo im Text sagt zu wenig, dann muss es im Titel stehen
		if ( $ids && ( count( $woerter ) > 1 || str_contains( sanitize_title( get_the_title( $ids[0] ) ), sanitize_title( $kurz ) ) ) ) {
			return tamil_site_normalize_path( (string) get_permalink( $ids[0] ) );
		}
	}
	return '';
}

/**
 * Beiträge, deren Überschrift oder Schlagwörter zu den Wörtern einer toten Adresse passen, für die Seite „nicht
 * gefunden“. Mindestens zwei Wörter und vier von zehn müssen vorkommen; bei einem einzigen Wort genügt dieses, wenn es
 * lang genug ist.
 *
 * @return int[] Beste zuerst.
 */
function tamil_site_aehnlich_zur_adresse( string $pfad, int $anzahl = 3 ): array {
	global $wpdb;
	$pfad = tamil_site_normalize_path( $pfad );
	if ( ! tamil_site_suche_bereit() || ! tamil_site_tote_zaehlt( $pfad ) ) {
		return array();
	}
	$teile = explode( '/', trim( (string) preg_replace( '/\.(html?|pdf)\/?$/', '', rawurldecode( $pfad ) ), '/' ) );
	$wort  = str_replace( array( '-', '_', '+' ), ' ', (string) end( $teile ) );
	// Zahlen und Wörter, die überall stehen, sagen nichts über den Beitrag
	$woerter = array_values(
		array_filter(
			tamil_site_suche_woerter( $wort ),
			static fn( array $formen ): bool => mb_strlen( $formen[0] ) > 2 && ! preg_match( '/^(?:\d+|tamil\w*|deutsch\w*|html?|index|page|seite)$/', $formen[0] )
		)
	);
	$zahl    = count( $woerter );
	if ( ! $zahl || ( 1 === $zahl && mb_strlen( $woerter[0][0] ) < 5 ) ) {
		return array();
	}
	$punkte = array();
	$werte  = array();
	foreach ( $woerter as $formen ) {
		$oder = array();
		foreach ( $formen as $form ) {
			$oder[] = '( s.titel LIKE %s OR s.begriffe LIKE %s )';
			$like   = '% ' . $wpdb->esc_like( $form ) . '%'; // nur am Wortanfang
			array_push( $werte, $like, $like );
		}
		$punkte[] = 'CASE WHEN ' . implode( ' OR ', $oder ) . ' THEN 1 ELSE 0 END';
	}
	$sql = 'SELECT p.ID, ( ' . implode( ' + ', $punkte ) . ' ) AS punkte FROM %i s INNER JOIN ' . $wpdb->posts . " p ON p.ID = s.post_id WHERE p.post_type = 'post' AND p.post_status = 'publish' ORDER BY punkte DESC, p.post_date DESC LIMIT %d";
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching, WordPress.DB.PreparedSQL.NotPrepared -- Bausteine oben sind fest, alle Werte laufen durch prepare()
	$zeilen = $wpdb->get_results( $wpdb->prepare( $sql, array_merge( $werte, array( tamil_site_suche_tabelle(), $anzahl ) ) ) );
	$noetig = max( min( 2, $zahl ), (int) ceil( $zahl * 0.4 ) );
	return array_map( static fn( $z ): int => (int) $z->ID, array_values( array_filter( (array) $zeilen, static fn( $z ): bool => (int) $z->punkte >= $noetig ) ) );
}

/**
 * Eine Weiterleitung zu den bestehenden hinzufügen; gibt den Fehler als Text zurück, leer bei Erfolg.
 */
function tamil_site_weiterleitung_ergaenzen( string $alt, string $neu ): string {
	$alt = tamil_site_normalize_path( $alt );
	if ( '' === trim( $neu ) ) {
		return __( 'Bitte ein Ziel angeben.', 'tamil-site' );
	}
	if ( ! str_starts_with( $neu, 'http' ) && ! tamil_site_ziel_gibt_es( $neu ) ) {
		/* translators: %s: Pfad */
		return sprintf( __( 'Unter %s gibt es auf der Website nichts.', 'tamil-site' ), $neu );
	}
	$csv = trim( (string) get_option( 'tamil_site_redirects_csv', '' ) );
	$csv = '' === $csv ? tamil_site_redirects_als_csv( tamil_site_redirects() ) : $csv;
	// Die Spalten der vorhandenen Liste beachten (redirects.csv hat mehr als zwei).
	$kopf  = str_getcsv( (string) strtok( $csv, "\n" ), ',', '"', '\\' );
	$klein = array_map( 'strtolower', array_map( 'trim', $kopf ) );
	$zeile = array( $alt, trim( $neu ) );
	if ( in_array( 'alt', $klein, true ) && in_array( 'neu', $klein, true ) ) {
		$zeile = array_fill( 0, count( $klein ), '' );

		$zeile[ (int) array_search( 'alt', $klein, true ) ] = $alt;
		$zeile[ (int) array_search( 'neu', $klein, true ) ] = trim( $neu );
	}
	$prep = tamil_site_prepare_redirects( $csv . "\n" . implode( ',', array_map( static fn( string $z ): string => '' === $z ? '' : '"' . str_replace( '"', '""', $z ) . '"', $zeile ) ) );
	if ( is_wp_error( $prep ) ) {
		return $prep->get_error_message();
	}
	if ( ! isset( $prep['table'][ $alt ] ) ) {
		$grund = wp_list_filter( $prep['verworfen'], array( 'alt' => $alt ) );
		return $grund ? (string) reset( $grund )['grund'] : __( 'Diese Weiterleitung geht nicht.', 'tamil-site' );
	}
	update_option( 'tamil_site_redirects_csv', $prep['csv'], false );
	update_option( 'tamil_site_redirects', $prep['table'], false );
	tamil_site_tote_vergessen( $alt );
	return '';
}

function tamil_site_tote_vergessen( string $pfad ): void {
	$liste = tamil_site_tote_adressen();
	unset( $liste[ $pfad ] );
	update_option( TAMIL_SITE_TOTE_OPTION, $liste, false );
}
