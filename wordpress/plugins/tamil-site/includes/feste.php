<?php
/**
 * Erinnerung an tamilische Feste in „Tamil.de: Was ansteht“: drei Wochen vorher, damit Termine und ein Beitrag rechtzeitig
 * da sind. Steht schon ein Beitrag zum Fest an oder ist einer erschienen, fällt der Punkt weg.
 *
 * Die Tage stammen aus der Feiertagsliste 2027 des Bundesstaats Tamil Nadu (Bericht DT Next). Örtliche Kalender können um
 * einen Tag abweichen, darum sagt der Hinweis „um den“. Neue Jahre hier ergänzen; ohne Eintrag erscheint nichts.
 */

defined( 'ABSPATH' ) || exit;

/** Tag „Y-m-d“ => Name und Suchwort für Überschriften. */
const TAMIL_SITE_FESTE = array(
	'2027-01-15' => array( 'Thai Pongal', 'Pongal' ),
	'2027-01-22' => array( 'Thaipusam', 'pusam' ),
	'2027-04-14' => array( 'Puthandu, das tamilische Neujahr', 'Puthandu' ),
	'2027-09-04' => array( 'Vinayagar Chaturthi', 'Vinayagar' ),
	'2027-10-08' => array( 'Ayudha Puja und Navaratri', 'Navarat' ),
	'2027-10-28' => array( 'Deepavali', 'Deepavali' ),
);

/**
 * Feste der nächsten drei Wochen, zu denen in den letzten 60 Tagen noch kein Beitrag entstanden ist.
 *
 * @param string $heute Tag „Y-m-d“.
 * @return array<string,string> Tag => Name.
 */
function tamil_site_feste_offen( string $heute ): array {
	$bis   = ( new DateTimeImmutable( $heute ) )->modify( '+21 days' )->format( 'Y-m-d' );
	$offen = array();
	foreach ( TAMIL_SITE_FESTE as $tag => list( $name, $wort ) ) {
		if ( $tag < $heute || $tag > $bis ) {
			continue;
		}
		$da = get_posts(
			array(
				's'              => $wort,
				'search_columns' => array( 'post_title' ),
				'post_status'    => array( 'publish', 'future', 'draft', 'pending' ),
				'posts_per_page' => 1,
				'fields'         => 'ids',
				'date_query'     => array( array( 'after' => '60 days ago' ) ),
			)
		);
		if ( ! $da ) {
			$offen[ $tag ] = $name;
		}
	}
	return $offen;
}

add_filter(
	'tamil_site_uebersicht',
	static function ( array $punkte ): array {
		foreach ( tamil_site_feste_offen( current_time( 'Y-m-d' ) ) as $tag => $name ) {
			$punkte[] = array(
				/* translators: 1: Fest, 2: Tag */
				'text' => sprintf( __( '%1$s ist um den %2$s: Termine sammeln und Beitrag vorbereiten', 'tamil-site' ), $name, (string) wp_date( 'j. F', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() ) ),
				'url'  => admin_url( 'post-new.php?post_title=' . rawurlencode( $name . ' ' . substr( $tag, 0, 4 ) . ': Hier wird gefeiert' ) ),
			);
		}
		return $punkte;
	}
);
