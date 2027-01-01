<?php
/**
 * Seiten je Stadt: /stadt/ (Übersicht) und /stadt/berlin/ – welche tamilischen Filme dort laufen, welche Termine
 * anstehen und was Tamil.de über die Stadt geschrieben hat. Für Leser („läuft bei mir etwas?“) und für Google
 * („tamilisches Kino Berlin“).
 *
 * Die Seiten entstehen aus den Kinolisten, den Terminen und dem Feld „Ort der Meldung“; es gibt nichts zu pflegen.
 * Im Index und in der Sitemap stehen nur Städte, in denen ab heute etwas läuft oder stattfindet. Ist gerade nichts,
 * bleibt die Adresse erreichbar (alte Links), aber „noindex“. Städte, die nirgends vorkommen, gibt es nicht (404).
 *
 * Keine Umschreibregeln: Der Pfad wird verglichen, sobald WordPress ihn zerlegt hat. Eine echte Seite mit dem
 * Kurznamen „stadt“ hätte Vorrang.
 */

defined( 'ABSPATH' ) || exit;

/** So viele Beiträge über eine Stadt stehen höchstens auf ihrer Seite. */
const TAMIL_STADT_BEITRAEGE = 12;

/**
 * Städte, in denen ab heute ein Film läuft oder ein Termin stattfindet, alphabetisch.
 *
 * @return array<string,array{name:string,land:string,filme:array<int,array<string,mixed>>,termine:int[]}>
 */
function tamil_staedte_aktuell(): array {
	static $staedte = null;
	if ( null !== $staedte ) {
		return $staedte;
	}
	$staedte = array();
	$merke   = static function ( string $name, string $land ) use ( &$staedte ): string {
		$name = trim( (string) preg_replace( '/\s+/u', ' ', $name ) );
		$slug = sanitize_title( $name );
		if ( '' !== $slug ) {
			$staedte[ $slug ] ??= array(
				'name'    => $name,
				'land'    => '',
				'filme'   => array(),
				'termine' => array(),
			);
			if ( '' === $staedte[ $slug ]['land'] ) {
				$staedte[ $slug ]['land'] = strtoupper( trim( $land ) );
			}
		}
		return $slug;
	};
	$heute   = current_time( 'Y-m-d' );
	foreach ( tamil_kino_filme( 20 ) as $f ) {
		$je_stadt = array();
		foreach ( (array) ( $f['fakten']['kinos'] ?? array() ) as $k ) {
			$k    = tamil_stadt_kino_laeuft( (array) $k, $heute );
			$slug = $k ? $merke( (string) ( $k['stadt'] ?? '' ), (string) ( $k['land'] ?? '' ) ) : '';
			if ( '' !== $slug ) {
				$je_stadt[ $slug ][] = $k;
			}
		}
		foreach ( $je_stadt as $slug => $kinos ) {
			$g                           = $f;
			$g['fakten']['kinos']        = $kinos;
			$g['kinos']                  = count( $kinos );
			$g['staedte']                = array( $staedte[ $slug ]['name'] );
			$staedte[ $slug ]['filme'][] = $g;
		}
	}
	if ( function_exists( 'tamil_site_upcoming_events' ) ) {
		$ids = array_map( 'intval', tamil_site_upcoming_events( 200, array( 'fields' => 'ids' ) )->posts );
		tamil_cache_fuellen( $ids );
		foreach ( $ids as $id ) {
			$e = tamil_site_event( $id );
			// Nur lesbare Städte: „Halle 5“ oder „Ort folgt“ bekommt keine eigene Seite
			foreach ( $e ? tamil_stadt_namen( tamil_ort_kurz( $e['ort'] ) ) : array() as $name ) {
				$slug = $merke( $name, $e['land'] );
				if ( '' !== $slug ) {
					$staedte[ $slug ]['termine'][] = $id;
				}
			}
		}
	}
	uasort( $staedte, static fn( $a, $b ) => strcoll( remove_accents( $a['name'] ), remove_accents( $b['name'] ) ) );
	return $staedte;
}

/**
 * Gibt es gerade eine Stadt mit Programm? Steht im Menü jeder Seite, darum zehn Minuten gemerkt (verworfen mit der
 * Startseite, tamil_flush_auswahl()).
 */
function tamil_staedte_da(): bool {
	$da = get_transient( 'tamil_staedte_da' );
	if ( false === $da ) {
		$da = tamil_staedte_aktuell() ? 'ja' : 'nein';
		set_transient( 'tamil_staedte_da', $da, 10 * MINUTE_IN_SECONDS );
	}
	return 'ja' === $da;
}

/**
 * Adresse der Stadtseite; ohne Namen die der Übersicht.
 */
function tamil_stadt_url( string $slug = '' ): string {
	return home_url( '/stadt/' . ( '' !== $slug ? $slug . '/' : '' ) );
}

/**
 * Name der Stadt als Link auf ihre Seite, sofern dort gerade etwas läuft; sonst nur der Name. Fertig escapt.
 */
function tamil_stadt_link( string $stadt ): string {
	$slug = sanitize_title( $stadt );
	if ( '' === $slug || get_query_var( 'tamil_stadt' ) === $slug || ! isset( tamil_staedte_aktuell()[ $slug ] ) ) {
		return esc_html( $stadt );
	}
	return '<a class="stadt-link" href="' . esc_url( tamil_stadt_url( $slug ) ) . '">' . esc_html( $stadt ) . '</a>';
}

/**
 * Was in einer Stadt ansteht, in Worten: „2 Filme im Kino, 1 Termin“.
 *
 * @param array{filme:array,termine:array} $s Eintrag aus tamil_staedte_aktuell().
 */
function tamil_stadt_satz( array $s ): string {
	$n = count( $s['filme'] );
	$t = count( $s['termine'] );
	return implode(
		', ',
		array_filter(
			array(
				/* translators: %d: Anzahl der Filme */
				$n ? sprintf( _n( '%d Film im Kino', '%d Filme im Kino', $n, 'tamil' ), $n ) : '',
				/* translators: %d: Anzahl der Termine */
				$t ? sprintf( _n( '%d Termin', '%d Termine', $t, 'tamil' ), $t ) : '',
			)
		)
	);
}

/**
 * Beiträge über eine Stadt (Feld „Ort der Meldung“ oder Schlagwort), neueste zuerst.
 *
 * @param int[] $ohne Ausschließen.
 * @return int[]
 */
function tamil_stadt_beitraege( string $slug, array $ohne = array() ): array {
	$mit_ort = tamil_ids(
		array(
			'posts_per_page' => 400, // phpcs:ignore WordPress.WP.PostsPerPage.posts_per_page_posts_per_page -- nur Kennungen, die Seite liegt im Seitenspeicher
			'meta_query'     => array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_query
				array(
					'key'     => 'ort',
					'value'   => '',
					'compare' => '!=',
				),
			),
		)
	);
	$ids     = array_filter( $mit_ort, static fn( int $id ): bool => isset( tamil_stadt_namen( (string) get_post_meta( $id, 'ort', true ) )[ $slug ] ) );
	$ids     = array_merge(
		$ids,
		tamil_ids(
			array(
				'posts_per_page' => TAMIL_STADT_BEITRAEGE + count( $ohne ),
				'tag'            => $slug,
			)
		)
	);
	$ids     = array_values( array_diff( array_unique( $ids ), $ohne ) );
	usort( $ids, 'tamil_probe_neuer_zuerst' );
	return array_slice( $ids, 0, TAMIL_STADT_BEITRAEGE );
}

/**
 * Schreibweise einer Stadt, in der gerade nichts ansteht: aus vergangenen Terminen, alten Kinolisten und „Ort der
 * Meldung“. Leer, wenn die Stadt nirgends vorkommt.
 */
function tamil_stadt_bekannt( string $slug ): string {
	global $wpdb;
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- eine Abfrage, nur auf Stadtseiten ohne aktuelles Programm
	$werte = $wpdb->get_results( "SELECT m.meta_key, m.meta_value FROM {$wpdb->postmeta} m INNER JOIN {$wpdb->posts} p ON p.ID = m.post_id WHERE p.post_status = 'publish' AND p.post_type = 'post' AND m.meta_key IN ( 'ort', 'event_ort', 'kino_fakten' ) AND m.meta_value <> '' ORDER BY m.meta_id DESC LIMIT 2000" );
	foreach ( $werte as $w ) {
		if ( 'kino_fakten' === $w->meta_key ) {
			$liste = json_decode( $w->meta_value, true );
			$namen = array_map( static fn( $k ): string => trim( (string) ( $k['stadt'] ?? '' ) ), (array) ( $liste['kinos'] ?? array() ) );
		} else {
			$namen = tamil_stadt_namen( 'event_ort' === $w->meta_key ? tamil_ort_kurz( $w->meta_value ) : $w->meta_value );
		}
		foreach ( $namen as $name ) {
			if ( sanitize_title( $name ) === $slug ) {
				return $name;
			}
		}
	}
	return tamil_stadt_adressen( $slug )['name'] ?? '';
}

/**
 * Einträge des Verzeichnisses in dieser Stadt (Plugin tamil-site, Schalter „verzeichnis“).
 *
 * @return array{name:string,ids:int[],gesamt:int,url:string}|array{} Leer, wenn es keine gibt.
 */
function tamil_stadt_adressen( string $slug ): array {
	static $da = array();
	if ( ! isset( $da[ $slug ] ) ) {
		$adressen    = function_exists( 'tamil_site_vz_stadt' ) ? tamil_site_vz_stadt( $slug ) : array( 'ids' => array() );
		$da[ $slug ] = $adressen['ids'] ? $adressen : array();
	}
	return $da[ $slug ];
}

/**
 * Die aufgerufene Stadtseite: null, wenn es keine ist; slug leer auf der Übersicht.
 *
 * @return array{slug:string,name:string,filme:array,termine:int[],land:string}|null
 */
function tamil_stadt_seite(): ?array {
	static $seite = false;
	if ( ! did_action( 'wp' ) && ! doing_action( 'wp' ) ) {
		return null;
	}
	if ( false === $seite ) {
		$var   = (string) get_query_var( 'tamil_stadt' );
		$leer  = array(
			'slug'    => '',
			'name'    => '',
			'land'    => '',
			'filme'   => array(),
			'termine' => array(),
		);
		$seite = null;
		if ( '-' === $var ) {
			$seite = $leer;
		} elseif ( '' !== $var ) {
			$da   = tamil_staedte_aktuell()[ $var ] ?? null;
			$name = $da ? $da['name'] : tamil_stadt_bekannt( $var );
			if ( '' !== $name ) {
				$seite = array_merge(
					$leer,
					(array) $da,
					array(
						'slug' => $var,
						'name' => $name,
					)
				);
			}
		}
	}
	return $seite;
}

/* ---------- Adresse ---------- */

add_filter(
	'query_vars',
	static function ( array $vars ): array {
		$vars[] = 'tamil_stadt';
		return $vars;
	}
);

/**
 * /stadt/ und /stadt/<name>/ erkennen. Von außen über ?tamil_stadt= ist die Variable wirkungslos.
 *
 * @param array<string,mixed> $vars Zerlegte Anfrage.
 * @return array<string,mixed>
 */
function tamil_stadt_anfrage( array $vars ): array {
	unset( $vars['tamil_stadt'] );
	$pfad = function_exists( 'tamil_site_datei_pfad' ) ? tamil_site_datei_pfad() : '';
	if ( is_admin() || ! preg_match( '#^stadt(?:/([a-z0-9-]{2,60}))?$#', $pfad, $m ) || get_page_by_path( 'stadt' ) ) {
		return $vars;
	}
	return array( 'tamil_stadt' => $m[1] ?? '-' );
}
add_filter( 'request', 'tamil_stadt_anfrage' );

/**
 * Weder Startseite noch Liste: eine eigene Seite ohne Hauptabfrage.
 */
add_action(
	'parse_query',
	static function ( WP_Query $q ): void {
		if ( $q->is_main_query() && '' !== (string) $q->get( 'tamil_stadt' ) ) {
			$q->is_home = false;
		}
	}
);
add_filter(
	'posts_pre_query',
	static fn( $posts, WP_Query $q ) => $q->is_main_query() && '' !== (string) $q->get( 'tamil_stadt' ) ? array() : $posts,
	10,
	2
);
add_filter( 'pre_handle_404', static fn( $fertig, WP_Query $q ): bool => $fertig || '' !== (string) $q->get( 'tamil_stadt' ), 10, 2 );

add_action(
	'wp',
	static function (): void {
		if ( is_admin() || '' === (string) get_query_var( 'tamil_stadt' ) ) {
			return;
		}
		if ( ! tamil_stadt_seite() ) {
			$GLOBALS['wp_query']->set_404();
			status_header( 404 );
			nocache_headers();
		}
	}
);

add_filter( 'template_include', static fn( $vorlage ) => tamil_stadt_seite() ? TAMIL_THEME_DIR . '/template-parts/stadt-seite.php' : $vorlage );
add_filter( 'tamil_site_vz_css_laden', static fn( $ja ): bool => $ja || tamil_stadt_adressen( (string) ( tamil_stadt_seite()['slug'] ?? '' ) ) );
add_filter( 'body_class', static fn( array $k ): array => tamil_stadt_seite() ? array_merge( $k, array( 'stadtseite' ) ) : $k );

/**
 * Suche: „Berlin“, „Zuerich“ oder „kino berlin“ führt zuerst zur Seite der Stadt. Beim Tippen reichen vier Buchstaben.
 */
add_filter(
	'tamil_site_suche_ziele',
	static function ( array $ziele, string $norm ): array {
		foreach ( '' === $norm ? array() : tamil_staedte_aktuell() as $slug => $s ) {
			$stadt = tamil_site_suche_norm( $s['name'] );
			if ( str_contains( ' ' . $norm . ' ', ' ' . $stadt . ' ' ) || ( mb_strlen( $norm ) > 3 && str_starts_with( $stadt, $norm ) ) ) {
				$ziele[] = array(
					/* translators: %s: Stadt */
					'titel' => sprintf( __( 'Kino und Events in %s', 'tamil' ), $s['name'] ),
					'url'   => tamil_stadt_url( (string) $slug ),
					'art'   => __( 'Stadt', 'tamil' ),
				);
			}
		}
		return $ziele;
	},
	10,
	2
);

/* ---------- Suchmaschinen ---------- */

/**
 * Überschrift der Seite.
 */
function tamil_stadt_titel( array $s ): string {
	if ( '' !== $s['slug'] && ! $s['filme'] && ! $s['termine'] && tamil_stadt_adressen( $s['slug'] ) ) {
		/* translators: %s: Stadt */
		return sprintf( __( 'Tamilisches Leben in %s', 'tamil' ), $s['name'] );
	}
	/* translators: %s: Stadt */
	return '' === $s['slug'] ? __( 'Tamilisches Kino und Events nach Stadt', 'tamil' ) : sprintf( __( 'Tamilisches Kino und Events in %s', 'tamil' ), $s['name'] );
}

add_filter(
	'document_title_parts',
	static function ( array $teile ): array {
		$s = tamil_stadt_seite();
		if ( $s ) {
			$teile['title'] = tamil_stadt_titel( $s );
			unset( $teile['tagline'] );
		}
		return $teile;
	}
);

/**
 * Beschreibung, Adresse und Brotkrumen für das Plugin tamil-site.
 */
add_filter(
	'tamil_site_seo_eigene_seite',
	static function ( array $seite ): array {
		$s = tamil_stadt_seite();
		if ( ! $s ) {
			return $seite;
		}
		$krumen = array(
			array(
				'name' => __( 'Städte', 'tamil' ),
				'url'  => tamil_stadt_url(),
			),
		);
		if ( '' === $s['slug'] ) {
			$satz = __( 'In welchen Städten in Deutschland, Österreich und der Schweiz gerade tamilische Filme laufen und Events stattfinden.', 'tamil' );
		} else {
			$krumen[] = array(
				'name' => $s['name'],
				'url'  => tamil_stadt_url( $s['slug'] ),
			);
			$filme    = array_map( static fn( $f ): string => '„' . $f['film'] . '“', array_slice( $s['filme'], 0, 3 ) );
			$satz     = implode(
				' ',
				array_filter(
					array(
						/* translators: 1: Stadt, 2: Filme */
						$filme ? sprintf( __( 'Im Kino in %1$s: %2$s, mit Spielzeiten und Tickets.', 'tamil' ), $s['name'], implode( ', ', $filme ) ) : '',
						/* translators: 1: Anzahl der Termine, 2: Stadt */
						$s['termine'] ? sprintf( _n( '%1$d kommender Termin für Tamilen in %2$s.', '%1$d kommende Termine für Tamilen in %2$s.', count( $s['termine'] ), 'tamil' ), count( $s['termine'] ), $s['name'] ) : '',
					)
				)
			);
			/* translators: %s: Stadt */
			$satz = '' !== $satz ? $satz : sprintf( __( 'Tamilisches Leben in %s: Kino, Events und Berichte auf Tamil.de.', 'tamil' ), $s['name'] );
		}
		return array(
			'url'          => tamil_stadt_url( $s['slug'] ),
			'beschreibung' => $satz,
			'krumen'       => $krumen,
		);
	}
);

add_filter(
	'tamil_site_nicht_indexieren',
	static function ( $nicht ) {
		$s = tamil_stadt_seite();
		return $s ? ( '' === $s['slug'] ? ! tamil_staedte_aktuell() : ! $s['filme'] && ! $s['termine'] && ! tamil_stadt_adressen( $s['slug'] ) ) : $nicht;
	}
);

/**
 * Sitemap „staedte“: Übersicht und jede Stadt mit Programm, dazu „Dieses Wochenende“, wenn etwas läuft.
 */
function tamil_stadt_sitemap(): void {
	if ( ! class_exists( 'WP_Sitemaps_Provider' ) ) {
		return;
	}
	wp_register_sitemap_provider(
		'staedte',
		new class() extends WP_Sitemaps_Provider {
			public function __construct() {
				$this->name        = 'staedte';
				$this->object_type = 'staedte';
			}

			/**
			 * @param int    $page_num       Seite.
			 * @param string $object_subtype Nicht verwendet.
			 * @return array<int,array{loc:string}>
			 */
			public function get_url_list( $page_num, $object_subtype = '' ) { // phpcs:ignore Generic.CodeAnalysis.UnusedFunctionParameter -- Signatur von WordPress
				$slugs = 1 === (int) $page_num ? array_keys( tamil_staedte_aktuell() ) : array();
				$liste = $slugs ? array_map( static fn( $s ): array => array( 'loc' => tamil_stadt_url( (string) $s ) ), array_merge( array( '' ), $slugs ) ) : array();
				$eigen = array();
				foreach ( 1 === (int) $page_num ? tamil_eigene_seite() : array() as $slug => $seite ) {
					if ( $seite['index']() ) {
						$eigen[] = array( 'loc' => tamil_eigene_url( $slug ) );
					}
				}
				return array_merge( $eigen, $liste );
			}

			/**
			 * @param string $object_subtype Nicht verwendet.
			 */
			public function get_max_num_pages( $object_subtype = '' ) { // phpcs:ignore Generic.CodeAnalysis.UnusedFunctionParameter -- Signatur von WordPress
				return tamil_staedte_aktuell() || array_filter( tamil_eigene_seite(), static fn( array $s ): bool => $s['index']() ) ? 1 : 0;
			}
		}
	);
}
add_action( 'init', 'tamil_stadt_sitemap' );
