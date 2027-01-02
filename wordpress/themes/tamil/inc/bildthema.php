<?php
/**
 * Symbolbild nach Thema statt nach Nummer: Ein Foto, das einen bestimmten Ort zeigt, wirkt unter einer Meldung wie der
 * gemeldete Ort, auch mit dem Schild „Symbolbild“ („Tamilisches Café in Stuttgart eröffnet“ über dem Rathaus von
 * Emsdetten). Darum stehen solche Fotos nur bei Beiträgen, die davon handeln; sonst kommt ein Motiv ohne Ort.
 *
 * Gelesen werden nur Überschrift und Vorspann. Die Bilder selbst stehen in inc/bildpool.php (erzeugt).
 */

defined( 'ABSPATH' ) || exit;

/**
 * Bilder, die nur zu bestimmten Beiträgen passen (ein erkennbarer Ort, ein Tempelwagen, eine Sportart) → Worte dazu.
 *
 * @return array<string,string>
 */
function tamil_pool_orte(): array {
	$tempelfest = 'tempelfest|wagenfest|tempelumzug|thaipusam|theertham|\bther\b';
	return array(
		'news-1.webp'      => 'bundestag|bundesregierung|bundesrat\b|bundeskanzler|bundesminister|reichstag',
		'news-2.webp'      => 'emsdetten',
		'news-3.webp'      => 'flughafen|flughäfen|flüge|airline|visum|visa\b|einreise',
		'community-1.webp' => 'hasenheide|ganesha.{0,20}berlin|berlin.{0,20}ganesha',
		'community-2.webp' => 'kamadchi|hamm\b.{0,40}tempel|tempel.{0,40}\bhamm\b',
		'allgemein-1.webp' => 'frankfurt',
		'allgemein-2.webp' => 'aarau|aargau',
		'allgemein-3.webp' => '\bleuk\b|wallis',
		'events-1.webp'    => $tempelfest,
		'events-2.webp'    => $tempelfest,
		'events-3.webp'    => $tempelfest,
		'events-5.webp'    => $tempelfest,
		'events-6.webp'    => $tempelfest,
		'events-7.webp'    => 'karneval|umzug',
		'events-8.webp'    => $tempelfest,
		'sport-2.webp'     => 'cricket|kricket',
		'sport-3.webp'     => 'fußball|futsal',
		'sport-5.webp'     => 'karate|kampfsport|kampfkunst',
	);
}

/**
 * Gerichte: Worte → Bilder, das passendste zuerst. Ein Dosa über dem Rezept für Dosa; ist das Bild auf der Seite schon
 * vergeben, kommt das nächste Essen und nicht ein Motiv einer anderen Rubrik.
 *
 * @return array<string,string[]>
 */
function tamil_pool_gerichte(): array {
	return array(
		'\bdosai?\b'                                      => array( 'kueche-4.webp', 'kueche-1.webp', 'kueche-5.webp', 'kueche-6.webp' ),
		'\bkott?h?u\b|\brott?i\b|\broti\b'                => array( 'kueche-2.webp', 'kueche-3.webp', 'kueche-6.webp', 'kueche-1.webp' ),
		'\bidli|\bsambar\b'                               => array( 'kueche-5.webp', 'kueche-4.webp', 'kueche-1.webp', 'kueche-6.webp' ),
		'filterkaffee|\bkaffee\b|\bchai\b'                => array( 'kueche-7.webp', 'kueche-6.webp', 'kueche-1.webp' ),
		'biryani|payasam|\bcurry\b|gewürz|chutney|masala' => array( 'kueche-6.webp', 'kueche-1.webp', 'kueche-5.webp', 'kueche-4.webp' ),
	);
}

/**
 * Themen: Worte → Bilder aus allen Rubriken, die das Thema zeigen. Nachrichten nehmen davon nur echte Fotos.
 *
 * @return array<string,string[]>
 */
function tamil_pool_themen(): array {
	return array(
		'tempelfest|wagenfest|tempelumzug|thaipusam|theertham' => array( 'events-3.webp', 'events-6.webp', 'events-8.webp' ),
		'cricket|kricket'                   => array( 'sport-2.webp' ),
		'fußball|futsal|stadion'            => array( 'sport-1.webp', 'sport-3.webp' ),
		'handball|volleyball|badminton'     => array( 'sport-4.webp' ),
		'bharatanatyam|\btanz'              => array( 'kultur-2.webp', 'kultur-3.webp' ),
		'\bparai\b'                         => array( 'kultur-4.webp' ),
		'kino|\bfilm|kollywood'             => array( 'kino-3.webp', 'kino-5.webp', 'kino-7.webp', 'kino-8.webp' ),
		'konzert|festival|open.air|musik|\bchor\b|chöre|\bsing(?:t|en)\b|\blieder' => array( 'events-4.webp', 'entertainment-1.webp', 'entertainment-2.webp', 'entertainment-3.webp' ),
		'tempel(?!fest)|\bkovil\b|\bkoil\b' => array( 'community-3.webp' ),
		'pongal|deepavali|diwali|neujahr'   => array( 'kultur-1.webp' ),
		'\bcaf[eé]|restaurant|imbiss|rezept|\bküche\b|street.?food|kochen|kochkurs' => array( 'kueche-1.webp', 'kueche-2.webp', 'kueche-3.webp', 'kueche-4.webp', 'kueche-5.webp' ),
	);
}

/**
 * Grafiken aus den Tamil Dots für ernste Meldungen und wenn kein passendes Foto mehr frei ist. Kein Symbolbild, sie
 * zeigen nichts (gebaut mit design/inhalte/bildpool/grafik_bauen.mjs).
 *
 * @return array<int,array<string,mixed>> Wie ein Eintrag aus tamil_bildpool(), dazu 'grafik' => true.
 */
function tamil_pool_grafiken(): array {
	return array_map(
		static fn( int $nr ): array => array(
			'datei'      => 'grafik-' . $nr . '.webp',
			'w'          => 960,
			'h'          => 540,
			'alt'        => '',
			'urheber'    => '',
			'lizenz'     => '',
			'lizenz_url' => '',
			'seite'      => '',
			'fokus'      => '50% 50%',
			'grafik'     => true,
		),
		array( 1, 2, 3 )
	);
}

/**
 * Die Auswahl für einen Beitrag: aus dem Pool seiner Rubrik alles, was passt.
 *
 * @param array<int,array<string,mixed>> $liste   Pool der Rubrik.
 * @param bool                           $ohne_ki Nachricht: nur echte Fotos.
 * @return array<int,array<string,mixed>> Nie leer.
 */
function tamil_pool_passend( array $liste, int $post_id, bool $ohne_ki ): array {
	$text  = html_entity_decode( get_the_title( $post_id ) . ' ' . get_post_meta( $post_id, 'standfirst', true ), ENT_QUOTES, 'UTF-8' );
	$text  = in_category( 'kueche', $post_id ) ? (string) preg_replace( '/\bgericht\b/iu', '', $text ) : $text; // „das fertige Gericht“ ist keine Justiz
	$orte  = tamil_pool_orte();
	$ernst = tamil_ernst( $text, in_category( array( 'kino', 'entertainment' ), $post_id ) ); // inc/ernst.php
	// Der Bundestag ist auch über einer ernsten Meldung richtig („Bundestag berät über Asyl“), ein Festwagen nicht
	$genau = array_filter( $liste, static fn( array $p ): bool => ( ! $ernst || 'news-1.webp' === $p['datei'] ) && isset( $orte[ $p['datei'] ] ) && preg_match( '/' . $orte[ $p['datei'] ] . '/iu', $text ) );
	if ( $genau ) {
		return array_values( $genau );
	}
	if ( ! $ernst ) {
		$alle = array_column( array_merge( ...array_values( tamil_bildpool() ) ), null, 'datei' );
		foreach ( tamil_pool_gerichte() as $worte => $dateien ) {
			if ( preg_match( '/' . $worte . '/iu', $text ) ) {
				$bilder = array_values( array_filter( array_replace( array_flip( $dateien ), array_intersect_key( $alle, array_flip( $dateien ) ) ), static fn( $p ): bool => is_array( $p ) && ( ! $ohne_ki || empty( $p['ki'] ) ) ) );
				if ( $bilder ) {
					$bilder[0]['zuerst'] = true; // tamil_pool_seite() beginnt hier statt bei der Beitragsnummer
					return $bilder;
				}
			}
		}
		foreach ( tamil_pool_themen() as $worte => $dateien ) {
			if ( preg_match( '/' . $worte . '/iu', $text ) ) {
				$bilder = array_filter( array_intersect_key( $alle, array_flip( $dateien ) ), static fn( array $p ): bool => ! $ohne_ki || empty( $p['ki'] ) );
				if ( $bilder ) {
					return array_values( $bilder );
				}
			}
		}
	}
	$rest = array_values( array_filter( $liste, static fn( array $p ): bool => ! isset( $orte[ $p['datei'] ] ) ) );
	// Ernste Meldungen jeder Rubrik und was sonst nur ein fremder Ort bebildern würde: die ruhige Grafik
	return ! $rest || $ernst ? tamil_pool_grafiken() : $rest;
}
