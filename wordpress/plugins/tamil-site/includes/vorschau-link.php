<?php
/**
 * Entwurf per Link zeigen: Wer den Link hat, liest den unveröffentlichten Beitrag so, wie er erscheinen wird, ohne
 * WordPress-Zugang. Gedacht für die Freigabe durch den Kunden oder einen Gesprächspartner.
 *
 * Der Link entsteht nur auf Klick, gilt sieben Tage und lässt sich jederzeit sperren. Er zeigt genau einen Beitrag, und
 * nur solange der Entwurf, zur Prüfung vorgelegt oder geplant ist; danach führt er zum erschienenen Artikel. Suchmaschinen
 * und Zwischenspeicher bleiben draußen.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_VORSCHAU_META  = '_tamil_vorschau'; // „Schlüssel|gültig bis“
const TAMIL_SITE_VORSCHAU_DAUER = 7 * DAY_IN_SECONDS;

/**
 * Gültiger Zugang eines Beitrags.
 *
 * @return array{schluessel:string,bis:int}|null
 */
function tamil_site_vorschau_zugang( int $post_id ): ?array {
	$teile = explode( '|', (string) get_post_meta( $post_id, TAMIL_SITE_VORSCHAU_META, true ) );
	if ( 2 !== count( $teile ) || strlen( $teile[0] ) < 24 || (int) $teile[1] < time() ) {
		return null;
	}
	return array(
		'schluessel' => $teile[0],
		'bis'        => (int) $teile[1],
	);
}

/**
 * Link und Ablauf für den Editor.
 *
 * @return array{url:string,bis:string}
 */
function tamil_site_vorschau_angaben( int $post_id ): array {
	$zugang = tamil_site_vorschau_zugang( $post_id );
	return array(
		'url' => $zugang ? home_url( '/?p=' . $post_id . '&preview=true&entwurf=' . $zugang['schluessel'] ) : '',
		'bis' => $zugang ? wp_date( 'j. F, H:i', $zugang['bis'] ) : '',
	);
}

function tamil_site_vorschau_rest(): void {
	$darf = static fn( WP_REST_Request $r ): bool => 'post' === get_post_type( (int) $r['id'] ) && current_user_can( 'edit_post', (int) $r['id'] );
	register_rest_route(
		'tamil-site/v1',
		'/vorschau/(?P<id>\d+)',
		array(
			array(
				'methods'             => 'GET',
				'permission_callback' => $darf,
				'callback'            => static fn( WP_REST_Request $r ): array => tamil_site_vorschau_angaben( (int) $r['id'] ),
			),
			array(
				'methods'             => 'POST',
				'permission_callback' => $darf,
				'callback'            => static function ( WP_REST_Request $r ): array {
					$id     = (int) $r['id'];
					$zugang = tamil_site_vorschau_zugang( $id );
					// Ein noch gültiger Link bleibt derselbe und gilt wieder sieben Tage
					update_post_meta( $id, TAMIL_SITE_VORSCHAU_META, ( $zugang['schluessel'] ?? wp_generate_password( 32, false ) ) . '|' . ( time() + TAMIL_SITE_VORSCHAU_DAUER ) );
					return tamil_site_vorschau_angaben( $id );
				},
			),
			array(
				'methods'             => 'DELETE',
				'permission_callback' => $darf,
				'callback'            => static function ( WP_REST_Request $r ): array {
					delete_post_meta( (int) $r['id'], TAMIL_SITE_VORSCHAU_META );
					return tamil_site_vorschau_angaben( (int) $r['id'] );
				},
			),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_vorschau_rest' );

/**
 * Hauptabfrage mit gültigem Schlüssel: den Entwurf für diesen einen Aufruf als veröffentlicht behandeln. Geändert wird
 * nur das Objekt im Speicher.
 *
 * @param WP_Post[] $posts Ergebnis.
 * @param WP_Query  $query Abfrage.
 * @return WP_Post[]
 */
function tamil_site_vorschau_zeigen( $posts, $query ) {
	$schluessel = isset( $_GET['entwurf'] ) && is_string( $_GET['entwurf'] ) ? sanitize_text_field( wp_unslash( $_GET['entwurf'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- der Schlüssel selbst ist die Prüfung
	if ( '' === $schluessel || is_admin() || ! $query->is_main_query() || ! $query->is_preview() || ! $query->is_single() || 1 !== count( (array) $posts ) || 'post' !== $posts[0]->post_type ) {
		return $posts;
	}
	$zugang = tamil_site_vorschau_zugang( (int) $posts[0]->ID );
	if ( ! $zugang || ! hash_equals( $zugang['schluessel'], $schluessel ) ) {
		return $posts;
	}
	if ( 'publish' === $posts[0]->post_status ) {
		wp_safe_redirect( (string) get_permalink( $posts[0] ) );
		exit;
	}
	if ( in_array( $posts[0]->post_status, array( 'draft', 'pending', 'future' ), true ) ) {
		$GLOBALS['tamil_site_vorschau_bis'] = $zugang['bis'];
		$posts[0]->post_status              = 'publish';
	}
	return $posts;
}
add_filter( 'posts_results', 'tamil_site_vorschau_zeigen', 10, 2 );

/**
 * Kopfzeilen nach denen der Website (includes/sicherheit.php): nichts speichern, nichts in Suchmaschinen, und der Link
 * selbst darf nicht als Herkunft zu fremden Seiten wandern.
 */
function tamil_site_vorschau_kopf(): void {
	if ( ! empty( $GLOBALS['tamil_site_vorschau_bis'] ) ) {
		nocache_headers();
		header( 'X-Robots-Tag: noindex, nofollow, noarchive' );
		header( 'Referrer-Policy: no-referrer' );
	}
}
add_action( 'template_redirect', 'tamil_site_vorschau_kopf', 0 );

/**
 * Hinweis über der Seite, damit niemand den Entwurf für erschienen hält.
 */
function tamil_site_vorschau_hinweis(): void {
	if ( empty( $GLOBALS['tamil_site_vorschau_bis'] ) ) {
		return;
	}
	/* translators: %s: Tag und Uhrzeit */
	$text = sprintf( __( 'Entwurf, noch nicht erschienen. Dieser Link gilt bis %s Uhr.', 'tamil-site' ), wp_date( 'j. F, H:i', (int) $GLOBALS['tamil_site_vorschau_bis'] ) );
	// Teilen führte zu einer Adresse, die es noch nicht gibt
	echo '<style>.artikel__teilen,.teilen{display:none!important}</style>';
	echo '<p role="note" style="margin:0;padding:10px 16px;background:#000;color:#fff;text-align:center;font-size:.9375rem;line-height:1.4">' . esc_html( $text ) . '</p>';
}
add_action( 'wp_body_open', 'tamil_site_vorschau_hinweis', 5 );

/**
 * Erschienene Beiträge brauchen den Link noch zum Weiterleiten; im Papierkorb ist er sofort ungültig.
 */
function tamil_site_vorschau_papierkorb( int $post_id ): void {
	delete_post_meta( $post_id, TAMIL_SITE_VORSCHAU_META );
}
add_action( 'wp_trash_post', 'tamil_site_vorschau_papierkorb' );
