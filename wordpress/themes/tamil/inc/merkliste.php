<?php
/**
 * „Merken“: Leser legen Artikel für später ab und finden sie unter /gemerkt/ wieder, ohne Konto.
 *
 * Die Liste liegt nur im Browser (localStorage „tamil_gemerkt“), nichts davon geht an den Server; darum stehen Titel,
 * Bild und Datum gleich im Knopf. Den Rest macht assets/js/merken.js. Ohne Skript gibt es keinen Knopf.
 *
 * Keine Umschreibregel, wie bei den Stadtseiten: Der Pfad wird verglichen, eine echte Seite „gemerkt“ hätte Vorrang.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_MERKLISTE = 'gemerkt';

function tamil_merkliste_url(): string {
	return home_url( '/' . TAMIL_MERKLISTE . '/' );
}

function tamil_ist_merkliste(): bool {
	return ( did_action( 'wp' ) || doing_action( 'wp' ) ) && '1' === (string) get_query_var( 'tamil_merkliste' );
}

/**
 * Knopf „Merken“ für einen Beitrag. Der Text wechselt im Skript auf „Gemerkt“.
 */
function tamil_merken_knopf( int $post_id ): string {
	$kat  = tamil_hauptkategorie( $post_id );
	$bild = tamil_bildwahl( $post_id );
	$post = array(
		'u' => (string) get_permalink( $post_id ),
		't' => html_entity_decode( wp_strip_all_tags( get_the_title( $post_id ) ), ENT_QUOTES, 'UTF-8' ),
		'b' => $bild['id'] ? (string) wp_get_attachment_image_url( (int) $bild['id'], 'medium_large' ) : '',
		'r' => $kat ? html_entity_decode( $kat->name, ENT_QUOTES, 'UTF-8' ) : '',
		'd' => (string) get_the_date( 'Y-m-d', $post_id ),
		'm' => (string) get_the_date( 'j. F Y', $post_id ),
	);
	return '<button type="button" class="artikel__teilen artikel__merken" aria-pressed="false" data-merken="' . esc_attr( (string) wp_json_encode( $post ) ) . '" data-liste="' . esc_url( tamil_merkliste_url() ) . '">' . esc_html__( 'Merken', 'tamil' ) . '</button>';
}

/* ---------- Seite /gemerkt/ ---------- */

add_filter(
	'query_vars',
	static function ( array $vars ): array {
		$vars[] = 'tamil_merkliste';
		return $vars;
	}
);

/**
 * Von außen über ?tamil_merkliste= ist die Variable wirkungslos.
 *
 * @param array<string,mixed> $vars Zerlegte Anfrage.
 * @return array<string,mixed>
 */
function tamil_merkliste_anfrage( array $vars ): array {
	unset( $vars['tamil_merkliste'] );
	$pfad = function_exists( 'tamil_site_datei_pfad' ) ? tamil_site_datei_pfad() : '';
	return is_admin() || TAMIL_MERKLISTE !== $pfad || get_page_by_path( TAMIL_MERKLISTE ) ? $vars : array( 'tamil_merkliste' => '1' );
}
add_filter( 'request', 'tamil_merkliste_anfrage' );

add_action(
	'parse_query',
	static function ( WP_Query $q ): void {
		if ( $q->is_main_query() && $q->get( 'tamil_merkliste' ) ) {
			$q->is_home = false;
		}
	}
);
add_filter( 'posts_pre_query', static fn( $posts, WP_Query $q ) => $q->is_main_query() && $q->get( 'tamil_merkliste' ) ? array() : $posts, 10, 2 );
add_filter( 'pre_handle_404', static fn( $fertig, WP_Query $q ): bool => $fertig || (bool) $q->get( 'tamil_merkliste' ), 10, 2 );
add_filter( 'template_include', static fn( $vorlage ) => tamil_ist_merkliste() ? TAMIL_THEME_DIR . '/template-parts/merkliste-seite.php' : $vorlage );
add_filter( 'body_class', static fn( array $k ): array => tamil_ist_merkliste() ? array_merge( $k, array( 'merklistenseite' ) ) : $k );
add_filter( 'tamil_site_nicht_indexieren', static fn( $nicht ) => tamil_ist_merkliste() ? true : $nicht );
add_filter(
	'document_title_parts',
	static function ( array $teile ): array {
		if ( tamil_ist_merkliste() ) {
			$teile['title'] = __( 'Gemerkt', 'tamil' );
			unset( $teile['tagline'] );
		}
		return $teile;
	}
);
add_filter(
	'tamil_site_seo_eigene_seite',
	static fn( array $seite ): array => tamil_ist_merkliste() ? array(
		'url'          => tamil_merkliste_url(),
		'beschreibung' => __( 'Artikel von Tamil.de, die ihr euch für später gemerkt habt.', 'tamil' ),
		'krumen'       => array(
			array(
				'name' => __( 'Gemerkt', 'tamil' ),
				'url'  => tamil_merkliste_url(),
			),
		),
	) : $seite
);
