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
 * Fotos mit erkennbarem Ort → Worte, bei denen sie passen.
 *
 * @return array<string,string>
 */
function tamil_pool_orte(): array {
	return array(
		'news-1.webp'      => 'bundestag|bundesregierung|bundesrat\b|bundeskanzler|bundesminister|reichstag',
		'news-2.webp'      => 'emsdetten',
		'news-3.webp'      => 'flughafen|flughäfen|flüge|airline|visum|visa\b|einreise',
		'community-1.webp' => 'hasenheide|ganesha.{0,20}berlin|berlin.{0,20}ganesha',
		'community-2.webp' => 'kamadchi|hamm\b.{0,40}tempel|tempel.{0,40}\bhamm\b',
		'allgemein-1.webp' => 'frankfurt',
		'allgemein-2.webp' => 'aarau|aargau',
	);
}

/**
 * Themen für Nachrichten (dort sind nur echte Fotos erlaubt, und davon hat der eigene Pool wenige): Worte → Fotos
 * anderer Rubriken, die das Thema zeigen.
 *
 * @return array<string,string[]>
 */
function tamil_pool_themen(): array {
	return array(
		'\bcaf[eé]|restaurant|imbiss|gericht(?:e|en)?\b.{0,30}(?:koch|essen)|rezept|\bküche\b|streetfood|street food' => array( 'kueche-1.webp', 'kueche-2.webp', 'kueche-3.webp' ),
		'kino|\bfilm|kollywood'                    => array( 'kino-3.webp', 'kino-5.webp', 'kino-7.webp', 'kino-8.webp' ),
		'konzert|festival|open.air'                => array( 'events-4.webp' ),
		'tempelfest|wagenfest|thaipusam|theertham' => array( 'events-3.webp', 'events-6.webp', 'events-8.webp' ),
		'fußball|stadion'                          => array( 'sport-1.webp' ),
		'pongal|deepavali|diwali|neujahr'          => array( 'kultur-1.webp' ),
	);
}

/**
 * Die Auswahl für einen Beitrag: aus dem Pool seiner Rubrik alles, was passt.
 *
 * @param array<int,array<string,mixed>> $liste   Pool der Rubrik.
 * @param bool                           $ohne_ki Nachricht: nur echte Fotos.
 * @return array<int,array<string,mixed>> Nie leer, wenn $liste es nicht ist.
 */
function tamil_pool_passend( array $liste, int $post_id, bool $ohne_ki ): array {
	$text  = html_entity_decode( get_the_title( $post_id ) . ' ' . get_post_meta( $post_id, 'standfirst', true ), ENT_QUOTES, 'UTF-8' );
	$orte  = tamil_pool_orte();
	$genau = array_filter( $liste, static fn( array $p ): bool => isset( $orte[ $p['datei'] ] ) && preg_match( '/' . $orte[ $p['datei'] ] . '/iu', $text ) );
	if ( $genau ) {
		return array_values( $genau );
	}
	// Ein Teller Essen über „Tote nach Feuer in Restaurant“ wäre schlimmer als ein neutrales Bild
	if ( $ohne_ki && ! preg_match( '/\btot|\btöt|getötet|gestorben|\bstirbt|\bmord|unfall|unglück|feuer\b|\bbrand\b|anschlag|angriff|überfall|krieg|gewalt|verletzt|opfer|trauer|gedenk|protest|verhaft|vergift/iu', $text ) ) {
		$alle = array_column( array_merge( ...array_values( tamil_bildpool() ) ), null, 'datei' );
		foreach ( tamil_pool_themen() as $worte => $dateien ) {
			if ( preg_match( '/' . $worte . '/iu', $text ) ) {
				return array_values( array_intersect_key( $alle, array_flip( $dateien ) ) );
			}
		}
	}
	$rest = array_values( array_filter( $liste, static fn( array $p ): bool => ! isset( $orte[ $p['datei'] ] ) ) );
	return $rest ? $rest : $liste;
}
