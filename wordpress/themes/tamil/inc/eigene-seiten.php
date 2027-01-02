<?php
/**
 * Seiten des Themes ohne Eintrag unter „Seiten“: /wochenende/, /feste/, /gemerkt/. Ein Eintrag bei tamil_eigene_seite()
 * genügt, der Rest (Adresse, Vorlage, Titel, Angaben für Suchmaschinen) steht hier einmal.
 *
 * Keine Umschreibregel, wie bei den Stadtseiten: Der Pfad wird verglichen, eine echte Seite mit demselben Namen hat
 * Vorrang. Von außen über ?tamil_eigene= ist die Variable wirkungslos.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Seite anmelden (mit Angaben) oder alle lesen.
 *
 * @param string                                                                                    $slug    Pfad, zugleich Name der Vorlage „template-parts/<slug>-seite.php“.
 * @param array{titel:callable():string,kopf?:callable():string,text:callable():string,index:callable():bool,suche?:callable():string[]}|null $angaben Name, Titel im Browser (sonst der Name), Beschreibung, im Index?, Suchworte.
 * @return array<string,array<string,callable>>
 */
function tamil_eigene_seite( string $slug = '', ?array $angaben = null ): array {
	static $seiten = array();
	if ( '' !== $slug && $angaben ) {
		$seiten[ $slug ] = $angaben;
	}
	return $seiten;
}

/**
 * Welche dieser Seiten gerade angezeigt wird, sonst leer.
 */
function tamil_eigene_jetzt(): string {
	return did_action( 'wp' ) || doing_action( 'wp' ) ? (string) get_query_var( 'tamil_eigene' ) : '';
}

function tamil_eigene_url( string $slug ): string {
	return home_url( '/' . $slug . '/' );
}

add_filter(
	'query_vars',
	static function ( array $vars ): array {
		$vars[] = 'tamil_eigene';
		return $vars;
	}
);

/**
 * @param array<string,mixed> $vars Zerlegte Anfrage.
 * @return array<string,mixed>
 */
function tamil_eigene_anfrage( array $vars ): array {
	unset( $vars['tamil_eigene'] );
	$pfad = function_exists( 'tamil_site_datei_pfad' ) ? tamil_site_datei_pfad() : '';
	return is_admin() || ! isset( tamil_eigene_seite()[ $pfad ] ) || get_page_by_path( $pfad ) ? $vars : array( 'tamil_eigene' => $pfad );
}
add_filter( 'request', 'tamil_eigene_anfrage' );

add_action(
	'parse_query',
	static function ( WP_Query $q ): void {
		if ( $q->is_main_query() && $q->get( 'tamil_eigene' ) ) {
			$q->is_home = false;
		}
	}
);
add_filter( 'posts_pre_query', static fn( $posts, WP_Query $q ) => $q->is_main_query() && $q->get( 'tamil_eigene' ) ? array() : $posts, 10, 2 );
add_filter( 'pre_handle_404', static fn( $fertig, WP_Query $q ): bool => $fertig || (bool) $q->get( 'tamil_eigene' ), 10, 2 );
add_filter( 'template_include', static fn( $vorlage ) => '' !== tamil_eigene_jetzt() ? TAMIL_THEME_DIR . '/template-parts/' . tamil_eigene_jetzt() . '-seite.php' : $vorlage );
add_filter( 'body_class', static fn( array $k ): array => '' !== tamil_eigene_jetzt() ? array_merge( $k, array( 'seite-' . tamil_eigene_jetzt() ) ) : $k );

/* ---------- Suchmaschinen ---------- */

add_filter( 'tamil_site_nicht_indexieren', static fn( $nicht ) => '' !== tamil_eigene_jetzt() ? ! tamil_eigene_seite()[ tamil_eigene_jetzt() ]['index']() : $nicht );
add_filter(
	'document_title_parts',
	static function ( array $teile ): array {
		$s = tamil_eigene_seite()[ tamil_eigene_jetzt() ] ?? null;
		if ( $s ) {
			$teile['title'] = ( $s['kopf'] ?? $s['titel'] )();
			unset( $teile['tagline'] );
		}
		return $teile;
	}
);
add_filter(
	'tamil_site_seo_eigene_seite',
	static function ( array $seite ): array {
		$slug = tamil_eigene_jetzt();
		$s    = tamil_eigene_seite()[ $slug ] ?? null;
		return $s ? array(
			'url'          => tamil_eigene_url( $slug ),
			'beschreibung' => $s['text'](),
			'krumen'       => array(
				array(
					'name' => $s['titel'](),
					'url'  => tamil_eigene_url( $slug ),
				),
			),
		) : $seite;
	}
);

/**
 * Suche: „pongal“ oder „feste“ führt zuerst zu den Festen, „wochenende“ zum Wochenende (Angabe „suche“ einer Seite:
 * Worte, von denen eines in der Anfrage steht; beim Tippen reichen vier Buchstaben).
 */
add_filter(
	'tamil_site_suche_ziele',
	static function ( array $ziele, string $norm ): array {
		foreach ( '' === $norm ? array() : tamil_eigene_seite() as $slug => $s ) {
			foreach ( isset( $s['suche'] ) && $s['index']() ? array_map( 'tamil_site_suche_norm', $s['suche']() ) : array() as $wort ) {
				if ( str_contains( ' ' . $norm . ' ', ' ' . $wort . ' ' ) || ( mb_strlen( $norm ) > 3 && str_starts_with( $wort, $norm ) ) ) {
					$ziele[] = array(
						'titel' => $s['titel'](),
						'url'   => tamil_eigene_url( $slug ),
						'art'   => __( 'Seite', 'tamil' ),
					);
					break;
				}
			}
		}
		return $ziele;
	},
	10,
	2
);
