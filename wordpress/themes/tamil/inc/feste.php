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

/**
 * Zeile für Suche und Schlagwort: wann das gesuchte Fest ist („Pongal“, „wann ist Deepavali 2027“); leer, wenn kein Fest
 * so heißt.
 */
function tamil_fest_hinweis_zu( string $name ): string {
	$wort = trim( (string) preg_replace( '/\b(?:wann|ist|war|das|fest|datum|20\d\d)\b|[?„“"]|\s+(?=\s)/iu', '', $name ) );
	if ( mb_strlen( $wort ) < 5 ) {
		return '';
	}
	foreach ( tamil_feste() as $tag => $f ) {
		foreach ( array_merge( array( $f['name'] ), $f['worte'] ) as $w ) {
			if ( mb_strtolower( $w ) === mb_strtolower( $wort ) ) {
				$datum = (string) wp_date( 'l, j. F Y', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() );
				return '<p class="artikel__vorbei"><strong>' . tamil_text( $f['name'] . ': ' . $datum ) . '</strong> <a href="' . esc_url( tamil_eigene_url( 'feste' ) ) . '">' . esc_html__( 'Alle Feste', 'tamil' ) . '</a></p>';
			}
		}
	}
	return '';
}

/**
 * Textlink auf das nächste Fest, wenn es in höchstens zwei Wochen ist („Thai Pongal am 15. Januar, in 14 Tagen“).
 */
function tamil_fest_verweis(): string {
	$tag = (string) array_key_first( tamil_feste() );
	if ( '' === $tag || $tag > wp_date( 'Y-m-d', time() + 14 * DAY_IN_SECONDS ) ) {
		return '';
	}
	$datum = (string) wp_date( 'j. F', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() );
	/* translators: 1: Fest, 2: Tag, 3: „heute“, „morgen“, „in 9 Tagen“ */
	$text = sprintf( __( '%1$s am %2$s, %3$s', 'tamil' ), tamil_feste()[ $tag ]['name'], $datum, tamil_fest_bald( $tag ) );
	return '<a class="textlink" href="' . esc_url( tamil_eigene_url( 'feste' ) ) . '">' . esc_html( $text ) . '</a>';
}

/**
 * Bildkachel, wenn kein Termin im Kalender steht: das nächste Fest in den kommenden zwei Monaten, sonst die Bitte um
 * einen Termin.
 */
function tamil_termin_leer(): string {
	$tag = (string) array_key_first( tamil_feste() );
	if ( '' === $tag || $tag > wp_date( 'Y-m-d', time() + 60 * DAY_IN_SECONDS ) ) {
		return tamil_grafik_leer(
			__( 'Termin einreichen', 'tamil' ),
			__( 'Gerade steht kein kommender Termin im Kalender. Kennt ihr einen? Schickt ihn der Redaktion, kostenlos für Vereine, Tempel und Schulen.', 'tamil' ),
			tamil_einreichen_url(),
			'events'
		);
	}
	$datum = (string) wp_date( 'j. F', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() );
	$bald  = tamil_fest_bald( $tag );
	return tamil_grafik_leer(
		/* translators: %s: Name des Fests */
		sprintf( __( 'Nächstes Fest: %s', 'tamil' ), tamil_feste()[ $tag ]['name'] ),
		/* translators: %s: Tag, etwa „15. Januar, in 14 Tagen“ */
		sprintf( __( 'Am %s. Feiert euer Tempel oder Verein? Noch steht kein Termin im Kalender, schickt ihn der Redaktion.', 'tamil' ), $datum . ( '' !== $bald ? ', ' . $bald : '' ) ),
		tamil_eigene_url( 'feste' ),
		'events'
	);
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
