<?php
/**
 * /wochenende/: was am kommenden (ab Freitag: am laufenden) Wochenende läuft, nach Tagen, zum Weiterschicken. Alles kommt
 * aus den Kinolisten und Terminen; es gibt nichts zu pflegen. Steht nichts im Kalender, zeigt die Seite die nächsten
 * Termine und bleibt aus dem Index.
 * Adresse und Titel: inc/eigene-seiten.php.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Freitag bis Sonntag ab einem Tag: von Montag bis Donnerstag das kommende Wochenende, danach nur, was davon bleibt.
 *
 * @param string $heute Tag „Y-m-d“.
 * @return string[] Tage „Y-m-d“.
 */
function tamil_wochenende_tage( string $heute ): array {
	$tag  = new DateTimeImmutable( $heute . ' 12:00' );
	$nr   = (int) $tag->format( 'N' );
	$tage = array();
	for ( $i = max( 5, $nr ); $i <= 7; $i++ ) {
		$tage[] = $tag->modify( '+' . ( $i - $nr ) . ' days' )->format( 'Y-m-d' );
	}
	return $tage;
}

/**
 * Programm je Tag, nur Tage, an denen etwas ist. Ein Kino ohne einzelne Spieltage zählt, wenn seine Spielzeit den Tag
 * umfasst; Abgesagtes fehlt (tamil_site_termine_sicher()).
 *
 * @param string[] $tage Tage „Y-m-d“.
 * @return array<string,array{filme:array<int,array<string,mixed>>,termine:int[]}>
 */
function tamil_wochenende_programm( array $tage ): array {
	$aus     = array();
	$filme   = tamil_kino_filme( 20 );
	$termine = function_exists( 'tamil_site_termine_sicher' ) ? tamil_site_termine_sicher( 60 ) : array();
	foreach ( $tage as $tag ) {
		$heute = array(
			'filme'   => array(),
			'termine' => array(),
		);
		foreach ( $filme as $f ) {
			$kinos = array();
			foreach ( (array) ( $f['fakten']['kinos'] ?? array() ) as $k ) {
				$k = (array) $k;
				if ( ! empty( $k['termine'] ) ) {
					$k['termine'] = array_values( array_filter( (array) $k['termine'], static fn( $t ): bool => substr( (string) $t, 0, 10 ) === $tag ) );
					$laeuft       = (bool) $k['termine'];
				} else {
					$laeuft = ! empty( $k['von'] ) && substr( (string) $k['von'], 0, 10 ) <= $tag && ( empty( $k['bis'] ) || substr( (string) $k['bis'], 0, 10 ) >= $tag );
				}
				if ( $laeuft ) {
					$kinos[] = $k;
				}
			}
			if ( $kinos ) {
				$f['fakten']['kinos'] = $kinos;
				$heute['filme'][]     = $f;
			}
		}
		foreach ( $termine as $id ) {
			$e    = tamil_site_event( $id );
			$von  = substr( (string) ( $e['datum'] ?? '' ), 0, 10 );
			$ende = substr( (string) ( $e['ende'] ?? '' ), 0, 10 );
			if ( '' !== $von && $von <= $tag && max( $von, $ende ) >= $tag ) {
				$heute['termine'][] = (int) $id;
			}
		}
		if ( $heute['filme'] || $heute['termine'] ) {
			$aus[ $tag ] = $heute;
		}
	}
	return $aus;
}

/**
 * Tage und Programm dieser Anfrage, einmal gerechnet.
 *
 * @return array{tage:string[],programm:array<string,array{filme:array,termine:int[]}>}
 */
function tamil_wochenende(): array {
	static $w = null;
	if ( null === $w ) {
		$tage = tamil_wochenende_tage( current_time( 'Y-m-d' ) );
		$w    = array(
			'tage'     => $tage,
			'programm' => tamil_wochenende_programm( $tage ),
		);
	}
	return $w;
}

tamil_eigene_seite(
	'wochenende',
	array(
		'titel' => static fn(): string => __( 'Dieses Wochenende', 'tamil' ),
		'kopf'  => static fn(): string => __( 'Dieses Wochenende: tamilisches Kino und Events', 'tamil' ),
		'text'  => static fn(): string => __( 'Tamilische Filme, Feste und Konzerte am Wochenende in Deutschland, Österreich und der Schweiz, nach Tagen sortiert.', 'tamil' ),
		'index' => static fn(): bool => (bool) tamil_wochenende()['programm'],
		'suche' => static fn(): array => array( 'Wochenende' ),
	)
);
