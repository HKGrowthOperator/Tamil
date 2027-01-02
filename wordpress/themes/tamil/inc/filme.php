<?php
/**
 * Beiträge zum selben Film verbinden: Unter dem Titel einer Nachricht oder Kritik steht, wo der Film gerade läuft, unter
 * dem einer Kinoliste oder Nachricht unsere Kritik. „Weiterlesen“ beginnt mit Beiträgen zum selben Film. Erkannt wird
 * der Film am Schlüssel aus inc/filmbilder.php (Kinoliste, Titel in Anführungszeichen) oder am Filmtitel in der
 * Überschrift.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Steht ein Filmtitel (Schlüssel) als ganze Wörter in der Überschrift? Kurze Titel aus einem Wort („96“) zählen nur als
 * eigener Schlüssel des Beitrags, sonst träfe jede Zahl.
 */
function tamil_film_im_titel( string $film, int $post_id ): bool {
	if ( '' === $film ) {
		return false;
	}
	return in_array( $film, tamil_film_schluessel( $post_id ), true )
		|| ( ( str_contains( $film, ' ' ) || strlen( $film ) >= 5 ) && str_contains( ' ' . tamil_film_norm( get_the_title( $post_id ) ) . ' ', ' ' . $film . ' ' ) );
}

/**
 * Die laufende oder angekündigte Kinoliste zum Film dieses Beitrags; leer, wenn er selbst die Liste ist.
 *
 * @return array<string,mixed> Eintrag aus tamil_kino_filme().
 */
function tamil_film_laeuft( int $post_id ): array {
	if ( ! tamil_ist_film_oder_termin( $post_id ) ) {
		return array();
	}
	foreach ( tamil_kino_filme( 20 ) as $f ) {
		if ( $f['post'] === $post_id ) {
			return array();
		}
		if ( tamil_film_im_titel( tamil_film_norm( $f['film'] ), $post_id ) ) {
			return $f;
		}
	}
	return array();
}

/**
 * Andere Beiträge zum selben Film, neueste zuerst; abgelaufene Kinolisten und Termine fehlen.
 *
 * @return int[]
 */
function tamil_film_beitraege( int $post_id ): array {
	if ( ! tamil_ist_film_oder_termin( $post_id ) ) {
		return array();
	}
	$ids    = array();
	$laeuft = tamil_film_laeuft( $post_id );
	foreach ( array_unique( array_merge( tamil_film_schluessel( $post_id ), $laeuft ? array( tamil_film_norm( $laeuft['film'] ) ) : array() ) ) as $film ) {
		if ( strlen( $film ) < 4 && ! str_contains( $film, ' ' ) ) {
			continue;
		}
		$treffer = tamil_ids(
			array(
				's'              => $film,
				'search_columns' => array( 'post_title' ),
				'posts_per_page' => 20,
				'orderby'        => 'date',
				'order'          => 'DESC',
			),
			array( $post_id )
		);
		$ids     = array_merge( $ids, array_filter( $treffer, static fn( int $id ): bool => tamil_film_im_titel( $film, $id ) && tamil_ist_film_oder_termin( $id ) && ! tamil_beitrag_vorbei( $id ) ) );
	}
	return array_values( array_unique( $ids ) );
}

/**
 * Unsere Kritik zum Film dieses Beitrags (er selbst oder der neueste andere mit Wertung).
 *
 * @return array{id:int,note:string,wort:string,satz:string}|null
 */
function tamil_film_kritik( int $post_id ): ?array {
	if ( ! function_exists( 'tamil_site_kritik' ) ) {
		return null;
	}
	if ( tamil_site_kritik( $post_id ) ) {
		return array( 'id' => $post_id ) + tamil_site_kritik( $post_id );
	}
	foreach ( tamil_film_beitraege( $post_id ) as $id ) {
		if ( tamil_site_kritik( $id ) ) {
			return array( 'id' => $id ) + tamil_site_kritik( $id );
		}
	}
	return null;
}

/**
 * Zeilen „Läuft in … Kinos“ und „Unsere Wertung“.
 *
 * @param array<string,mixed>                                       $f Eintrag aus tamil_kino_filme() oder leer.
 * @param array{id:int,note:string,wort:string,satz:string}|null $k Kritik.
 */
function tamil_film_zeilen( array $f, ?array $k ): string {
	$zeilen = array();
	if ( $f ) {
		/* translators: 1: Film, 2: Zahl der Kinos */
		$satz  = _n( '„%1$s“ läuft in %2$d Kino.', '„%1$s“ läuft in %2$d Kinos.', $f['kinos'], 'tamil' );
		$start = (string) $f['beginn'];
		if ( $start > current_time( 'Y-m-d' ) ) {
			/* translators: 1: Film, 2: Zahl der Kinos, 3: Tag */
			$satz = _n( '„%1$s“ läuft ab %3$s in %2$d Kino.', '„%1$s“ läuft ab %3$s in %2$d Kinos.', $f['kinos'], 'tamil' );
		}
		$tag      = '' !== $start ? (string) wp_date( 'j. F', (int) ( new DateTimeImmutable( $start . ' 12:00', wp_timezone() ) )->getTimestamp() ) : '';
		$zeilen[] = array( sprintf( $satz, $f['film'], $f['kinos'], $tag ), $f['link'], __( 'Spielorte und Zeiten', 'tamil' ) );
	}
	if ( $k ) {
		/* translators: %s: Note */
		$zeilen[] = array( sprintf( __( 'Unsere Wertung: %s von 10.', 'tamil' ), $k['note'] ), (string) get_permalink( $k['id'] ), __( 'Zur Kritik', 'tamil' ) );
	}
	$html = '';
	foreach ( $zeilen as [ $satz, $url, $link ] ) {
		$html .= '<p class="artikel__vorbei"><strong>' . tamil_text( $satz ) . '</strong> <a href="' . esc_url( $url ) . '">' . esc_html( $link ) . '</a></p>';
	}
	return $html;
}

/**
 * Zeilen unter dem Titel eines Beitrags; leer, wenn es nichts davon gibt.
 */
function tamil_film_hinweis( int $post_id ): string {
	$k = tamil_film_kritik( $post_id );
	return tamil_film_zeilen( tamil_film_laeuft( $post_id ), $k && $k['id'] !== $post_id ? $k : null );
}

/**
 * Dieselben Zeilen zu einem Namen, für Schlagwort- und Suchseiten („Jailer 2“); leer, wenn kein Film so heißt.
 */
function tamil_film_hinweis_zu( string $name ): string {
	$film = tamil_film_norm( $name );
	if ( strlen( $film ) < 2 ) {
		return '';
	}
	foreach ( tamil_kino_filme( 20 ) as $f ) {
		if ( tamil_film_norm( $f['film'] ) === $film ) {
			return tamil_film_zeilen( $f, tamil_film_kritik( (int) $f['post'] ) );
		}
	}
	return '';
}
