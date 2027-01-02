<?php
/**
 * Kurze Adressen zum Sagen und Drucken: tamil.de/kino, tamil.de/küche, tamil.de/termine, tamil.de/rajinikanth. Sie führen
 * zur Rubrik, zum Dienst, zum Schlagwort oder zur Stadt. Gefragt wird nur, wenn es unter der Adresse keine Seite gibt; die Liste
 * der Redaktion (Weiterleitungen) geht vor. Ohne diesen Schritt rät WordPress und schickt /kino/ zum erstbesten
 * Beitrag, dessen Adresse mit „kino“ beginnt.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Andere Wörter für vorhandene Seiten und Rubriken. Gibt es das Ziel nicht, bleibt es bei „nicht gefunden“.
 */
const TAMIL_SITE_KURZWORTE = array(
	'termine'           => '/events/',
	'kalender'          => '/events/',
	'veranstaltungen'   => '/events/',
	'festkalender'      => '/feste/',
	'feiertage'         => '/feste/',
	'pongal'            => '/feste/',
	'deepavali'         => '/feste/',
	'merkliste'         => '/gemerkt/',
	'werbung'           => '/werben/',
	'mediadaten'        => '/werben/',
	'anzeigen'          => '/werben/',
	'geschaefte'        => '/verzeichnis/',
	'branchenbuch'      => '/verzeichnis/',
	'kino-nach-stadt'   => '/stadt/',
	'staedte'           => '/stadt/',
	'termin-einreichen' => '/einreichen/',
	'rezepte'           => 'kueche',
	'filme'             => 'kino',
	'kritiken'          => 'kino',
	'musik'             => 'entertainment',
	'konzerte'          => 'entertainment',
);

/**
 * Ziel einer kurzen Adresse als volle Adresse, leer ohne Treffer.
 */
function tamil_site_kurzadresse( string $pfad ): string {
	$wort = trim( rawurldecode( tamil_site_normalize_path( $pfad ) ), '/' );
	$wort = str_contains( $wort, '/' ) || strlen( $wort ) > 60 ? '' : sanitize_title(
		strtr(
			mb_strtolower( $wort ),
			array(
				'ä' => 'ae',
				'ö' => 'oe',
				'ü' => 'ue',
				'ß' => 'ss',
			)
		)
	);
	if ( '' === $wort ) {
		return '';
	}
	$rubrik = get_term_by( 'slug', $wort, 'category' );
	if ( ! $rubrik ) { // „Nachrichten“ hat die Adresse /category/news/
		foreach ( (array) get_categories( array( 'hide_empty' => false ) ) as $kat ) {
			if ( sanitize_title(
				strtr(
					mb_strtolower( html_entity_decode( $kat->name, ENT_QUOTES, 'UTF-8' ) ),
					array(
						'ä' => 'ae',
						'ö' => 'oe',
						'ü' => 'ue',
						'ß' => 'ss',
					)
				)
			) === $wort ) {
				$rubrik = $kat;
				break;
			}
		}
	}
	$ziel = TAMIL_SITE_KURZWORTE[ $wort ] ?? '';
	if ( ! $rubrik && '' !== $ziel && ! str_starts_with( $ziel, '/' ) ) {
		$rubrik = get_term_by( 'slug', $ziel, 'category' );
	}
	if ( $rubrik ) {
		return $rubrik->count || in_array( $rubrik->slug, array( 'kino', 'events' ), true ) ? (string) get_category_link( $rubrik ) : '';
	}
	if ( str_starts_with( $ziel, '/' ) ) {
		return tamil_site_ziel_gibt_es( $ziel ) ? home_url( $ziel ) : '';
	}
	// Ein Schlagwort erst ab zwei Beiträgen; bei einem trifft das Raten von WordPress den Beitrag selbst
	$tag = get_term_by( 'slug', $wort, 'post_tag' );
	if ( $tag && $tag->count > 1 ) {
		return (string) get_tag_link( $tag );
	}
	return function_exists( 'tamil_staedte_aktuell' ) && isset( tamil_staedte_aktuell()[ $wort ] ) ? tamil_stadt_url( $wort ) : '';
}

/**
 * Vor dem Raten von WordPress (redirect_canonical, 10), nach den Weiterleitungen der Redaktion (1). Vorläufig (302), damit
 * die Redaktion unter der Adresse später eine eigene Seite anlegen kann.
 */
function tamil_site_kurzadresse_weiterleiten(): void {
	if ( ! is_404() || ! in_array( $_SERVER['REQUEST_METHOD'] ?? '', array( 'GET', 'HEAD' ), true ) ) {
		return;
	}
	$ziel = tamil_site_kurzadresse( (string) ( $_SERVER['REQUEST_URI'] ?? '/' ) ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput -- nur der Pfad, als Kurzname geprüft
	if ( '' !== $ziel ) {
		wp_safe_redirect( $ziel, 302, 'Tamil.de Kurzadresse' );
		exit;
	}
}
add_action( 'template_redirect', 'tamil_site_kurzadresse_weiterleiten', 2 );
