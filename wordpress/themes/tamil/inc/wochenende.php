<?php
/**
 * /wochenende/: was am kommenden (ab Freitag: am laufenden) Wochenende läuft, nach Tagen, zum Weiterschicken. Alles kommt
 * aus den Kinolisten und Terminen; es gibt nichts zu pflegen. Steht nichts im Kalender, zeigt die Seite die nächsten
 * Termine und bleibt aus dem Index.
 *
 * Keine Umschreibregel, wie bei den Stadtseiten: Der Pfad wird verglichen, eine echte Seite „wochenende“ hätte Vorrang.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_WOCHENENDE = 'wochenende';

function tamil_wochenende_url(): string {
	return home_url( '/' . TAMIL_WOCHENENDE . '/' );
}

function tamil_ist_wochenende(): bool {
	return ( did_action( 'wp' ) || doing_action( 'wp' ) ) && '1' === (string) get_query_var( 'tamil_wochenende' );
}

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

/* ---------- Adresse ---------- */

add_filter(
	'query_vars',
	static function ( array $vars ): array {
		$vars[] = 'tamil_wochenende';
		return $vars;
	}
);

/**
 * Von außen über ?tamil_wochenende= ist die Variable wirkungslos.
 *
 * @param array<string,mixed> $vars Zerlegte Anfrage.
 * @return array<string,mixed>
 */
function tamil_wochenende_anfrage( array $vars ): array {
	unset( $vars['tamil_wochenende'] );
	$pfad = function_exists( 'tamil_site_datei_pfad' ) ? tamil_site_datei_pfad() : '';
	return is_admin() || TAMIL_WOCHENENDE !== $pfad || get_page_by_path( TAMIL_WOCHENENDE ) ? $vars : array( 'tamil_wochenende' => '1' );
}
add_filter( 'request', 'tamil_wochenende_anfrage' );

add_action(
	'parse_query',
	static function ( WP_Query $q ): void {
		if ( $q->is_main_query() && $q->get( 'tamil_wochenende' ) ) {
			$q->is_home = false;
		}
	}
);
add_filter( 'posts_pre_query', static fn( $posts, WP_Query $q ) => $q->is_main_query() && $q->get( 'tamil_wochenende' ) ? array() : $posts, 10, 2 );
add_filter( 'pre_handle_404', static fn( $fertig, WP_Query $q ): bool => $fertig || (bool) $q->get( 'tamil_wochenende' ), 10, 2 );
add_filter( 'template_include', static fn( $vorlage ) => tamil_ist_wochenende() ? TAMIL_THEME_DIR . '/template-parts/wochenende-seite.php' : $vorlage );
add_filter( 'body_class', static fn( array $k ): array => tamil_ist_wochenende() ? array_merge( $k, array( 'wochenendseite' ) ) : $k );

/* ---------- Suchmaschinen ---------- */

add_filter( 'tamil_site_nicht_indexieren', static fn( $nicht ) => tamil_ist_wochenende() ? ! tamil_wochenende()['programm'] : $nicht );
add_filter(
	'document_title_parts',
	static function ( array $teile ): array {
		if ( tamil_ist_wochenende() ) {
			$teile['title'] = __( 'Dieses Wochenende: tamilisches Kino und Events', 'tamil' );
			unset( $teile['tagline'] );
		}
		return $teile;
	}
);
add_filter(
	'tamil_site_seo_eigene_seite',
	static fn( array $seite ): array => tamil_ist_wochenende() ? array(
		'url'          => tamil_wochenende_url(),
		'beschreibung' => __( 'Tamilische Filme, Feste und Konzerte am Wochenende in Deutschland, Österreich und der Schweiz, nach Tagen sortiert.', 'tamil' ),
		'krumen'       => array(
			array(
				'name' => __( 'Dieses Wochenende', 'tamil' ),
				'url'  => tamil_wochenende_url(),
			),
		),
	) : $seite
);
