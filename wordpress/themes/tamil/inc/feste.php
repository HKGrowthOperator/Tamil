<?php
/**
 * /feste/: wann die nächsten tamilischen Feste sind. Die Tage kommen aus dem Plugin (includes/feste.php); ohne ein
 * künftiges Fest fehlen die Verweise, und die Seite bleibt aus dem Index. Adresse und Titel: inc/eigene-seiten.php.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Feste ab heute.
 *
 * @return array<string,array{name:string,worte:string[],text:string}> Je Tag „Y-m-d“.
 */
function tamil_feste(): array {
	return function_exists( 'tamil_site_feste' ) ? tamil_site_feste( current_time( 'Y-m-d' ) ) : array();
}

/**
 * „heute“, „morgen“, „in 14 Tagen“; weiter weg leer (der Tag steht daneben).
 */
function tamil_fest_bald( string $tag ): string {
	$tage = (int) ( new DateTimeImmutable( current_time( 'Y-m-d' ) ) )->diff( new DateTimeImmutable( $tag ) )->days;
	if ( $tage > 30 ) {
		return '';
	}
	/* translators: %d: Tage */
	return array( __( 'heute', 'tamil' ), __( 'morgen', 'tamil' ) )[ $tage ] ?? sprintf( __( 'in %d Tagen', 'tamil' ), $tage );
}

tamil_eigene_seite(
	'feste',
	array(
		'titel' => static fn(): string => __( 'Tamilische Feste', 'tamil' ),
		'kopf'  => static function (): string {
			$jahre = array_unique( array_map( static fn( $t ): string => substr( (string) $t, 0, 4 ), array_keys( tamil_feste() ) ) );
			return trim( __( 'Tamilische Feste', 'tamil' ) . ' ' . implode( ' und ', $jahre ) ) . ': ' . __( 'Wann ist Pongal, wann Deepavali?', 'tamil' );
		},
		'text'  => static function (): string {
			$teile = array();
			foreach ( array_slice( tamil_feste(), 0, 4 ) as $tag => $f ) {
				$teile[] = $f['name'] . ' ' . wp_date( 'j. F Y', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() );
			}
			return __( 'Die nächsten tamilischen Feste:', 'tamil' ) . ' ' . implode( ', ', $teile ) . '.';
		},
		'index' => static fn(): bool => (bool) tamil_feste(),
		'suche' => static fn(): array => array_merge( array( 'Feste', 'Feiertage' ), array_column( tamil_feste(), 'name' ), ...array_values( array_column( tamil_feste(), 'worte' ) ) ),
	)
);
