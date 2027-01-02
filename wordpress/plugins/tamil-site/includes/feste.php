<?php
/**
 * Tamilische Feste mit ihren Tagen: für die Seite /feste/ des Themes und als Erinnerung in „Tamil.de: Was ansteht“,
 * drei Wochen vorher, damit Termine und ein Beitrag rechtzeitig da sind.
 *
 * Die Tage 2027 stammen aus der Feiertagsliste des Bundesstaats Tamil Nadu (Bericht DT Next). Neue Jahre trägt die
 * Redaktion im Customizer ein (Tamil.de → Allgemein → „Tamilische Feste“), eine Zeile je Fest: „2028-01-15 | Thai Pongal“.
 * Derselbe Name im selben Jahr berichtigt den Tag.
 */

defined( 'ABSPATH' ) || exit;

/** Name => Suchworte für Überschriften und ein Satz für Leser. */
function tamil_site_feste_texte(): array {
	return array(
		'Thai Pongal'         => array( array( 'Pongal' ), __( 'Das Erntefest zum Beginn des Monats Thai. Frischer Reis kocht im Topf, bis er überschäumt, als Dank an die Sonne.', 'tamil-site' ) ),
		'Thaipusam'           => array( array( 'Thaipusam', 'Thaipoosam' ), __( 'Fest für den Gott Murugan am Vollmond im Monat Thai, mit Gelübden und Umzügen mit dem Kavadi.', 'tamil-site' ) ),
		'Puthandu'            => array( array( 'Puthandu', 'Neujahr' ), __( 'Das tamilische Neujahr, der erste Tag des Monats Chithirai. Familien schmücken das Haus und essen zusammen.', 'tamil-site' ) ),
		'Vinayagar Chaturthi' => array( array( 'Vinayagar', 'Ganesha' ), __( 'Fest für den Gott Ganesha, den Tamilen Vinayagar oder Pillaiyar nennen. Dazu gibt es süße Kozhukattai.', 'tamil-site' ) ),
		'Ayudha Puja'         => array( array( 'Ayudha', 'Navarat', 'Saraswati' ), __( 'Gegen Ende der neun Nächte von Navaratri, auch Saraswati Puja: Bücher, Instrumente und Werkzeug werden geehrt.', 'tamil-site' ) ),
		'Vijayadasami'        => array( array( 'Vijayadasami', 'Vijayadashami' ), __( 'Der Tag nach Navaratri. Er gilt als guter Tag, um etwas Neues zu lernen, etwa Lesen, Tanz oder Musik.', 'tamil-site' ) ),
		'Deepavali'           => array( array( 'Deepavali', 'Diwali' ), __( 'Das Lichterfest, mit Öllampen, neuer Kleidung und Süßem am Morgen.', 'tamil-site' ) ),
	);
}

/** Tag => Name, ab Werk. */
const TAMIL_SITE_FESTE = array(
	'2027-01-15' => 'Thai Pongal',
	'2027-01-22' => 'Thaipusam',
	'2027-04-14' => 'Puthandu',
	'2027-09-04' => 'Vinayagar Chaturthi',
	'2027-10-08' => 'Ayudha Puja',
	'2027-10-09' => 'Vijayadasami',
	'2027-10-28' => 'Deepavali',
);

/**
 * Alle Feste ab einem Tag, das nächste zuerst.
 *
 * @param string $ab Tag „Y-m-d“.
 * @return array<string,array{name:string,worte:string[],text:string}> Je Tag.
 */
function tamil_site_feste( string $ab ): array {
	$tage = TAMIL_SITE_FESTE;
	foreach ( (array) preg_split( '/\R/', (string) get_theme_mod( 'tamil_feste', '' ) ) as $zeile ) {
		if ( preg_match( '/^\s*(\d{4})-(\d{2})-(\d{2})\s*\|\s*([^|]+?)\s*$/u', (string) $zeile, $m ) && checkdate( (int) $m[2], (int) $m[3], (int) $m[1] ) ) {
			$name = sanitize_text_field( $m[4] );
			$jahr = $m[1];
			// Ein Eintrag der Redaktion ersetzt den Tag ab Werk: dasselbe Fest steht je Jahr nur einmal
			$tage = array_filter( $tage, static fn( string $n, string $tag ): bool => $n !== $name || ! str_starts_with( $tag, $jahr ), ARRAY_FILTER_USE_BOTH );

			$tage[ $jahr . '-' . $m[2] . '-' . $m[3] ] = $name;
		}
	}
	ksort( $tage );
	$texte = tamil_site_feste_texte();
	$aus   = array();
	foreach ( $tage as $tag => $name ) {
		if ( $tag >= $ab ) {
			$aus[ $tag ] = array(
				'name'  => $name,
				'worte' => $texte[ $name ][0] ?? array( $name ),
				'text'  => $texte[ $name ][1] ?? '',
			);
		}
	}
	return $aus;
}

/**
 * Beiträge, deren Überschrift ein Fest nennt, das neueste zuerst.
 *
 * @param string[]            $worte Suchworte, eines genügt.
 * @param array<string,mixed> $args  Weitere Angaben für get_posts().
 * @return int[]
 */
function tamil_site_fest_beitraege( array $worte, array $args = array() ): array {
	$ids = array();
	foreach ( $worte as $wort ) {
		$ids = array_merge(
			$ids,
			get_posts(
				$args + array(
					's'              => $wort,
					'search_columns' => array( 'post_title' ),
					'posts_per_page' => 6,
					'fields'         => 'ids',
				)
			)
		);
	}
	$ids = array_values( array_unique( array_map( 'intval', $ids ) ) );
	usort( $ids, static fn( int $a, int $b ): int => (string) get_post_field( 'post_date', $b ) <=> (string) get_post_field( 'post_date', $a ) ); // nicht die ID: Übernommenes ist später angelegt als geschrieben
	return $ids;
}

/**
 * Feste der nächsten drei Wochen, zu denen in den letzten 60 Tagen noch kein Beitrag entstanden ist.
 *
 * @param string $heute Tag „Y-m-d“.
 * @return array<string,string> Tag => Name.
 */
function tamil_site_feste_offen( string $heute ): array {
	$bis   = ( new DateTimeImmutable( $heute ) )->modify( '+21 days' )->format( 'Y-m-d' );
	$neu   = array(
		'post_status' => array( 'publish', 'future', 'draft', 'pending' ),
		'date_query'  => array( array( 'after' => '60 days ago' ) ),
	);
	$nahe  = array_filter( tamil_site_feste( $heute ), static fn( string $tag ): bool => $tag <= $bis, ARRAY_FILTER_USE_KEY );
	$offen = array_filter( $nahe, static fn( array $f ): bool => ! tamil_site_fest_beitraege( $f['worte'], $neu ) );
	return array_map( static fn( array $f ): string => $f['name'], $offen );
}

add_filter(
	'tamil_site_uebersicht',
	static function ( array $punkte ): array {
		$heute = current_time( 'Y-m-d' );
		foreach ( tamil_site_feste_offen( $heute ) as $tag => $name ) {
			$punkte[] = array(
				/* translators: 1: Fest, 2: Tag */
				'text' => sprintf( __( '%1$s ist am %2$s: Termine sammeln und Beitrag vorbereiten', 'tamil-site' ), $name, (string) wp_date( 'j. F', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() ) ),
				'url'  => admin_url( 'post-new.php?post_title=' . rawurlencode( $name . ' ' . substr( $tag, 0, 4 ) ) ),
			);
		}
		if ( count( tamil_site_feste( $heute ) ) < 2 && current_user_can( 'customize' ) ) {
			$punkte[] = array(
				'text' => __( 'Feste: Tage fürs nächste Jahr eintragen (Customizer, Allgemein)', 'tamil-site' ),
				'url'  => admin_url( 'customize.php?autofocus[control]=tamil_feste' ),
			);
		}
		return $punkte;
	}
);
