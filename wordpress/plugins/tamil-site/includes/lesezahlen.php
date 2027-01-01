<?php
/**
 * Lesezahlen: welche Artikel gelesen werden und woher die Leser kommen (Schalter „lesezahlen“).
 *
 * Gezählt wird ein Aufruf, wenn der Artikel acht Sekunden sichtbar war. Ohne Cookies, ohne Speicher im Browser, ohne
 * IP-Adresse: In der Tabelle steht nur, wie oft ein Artikel an einem Tag aus welcher Richtung (Google, WhatsApp,
 * Instagram …) gelesen wurde. Wer zweimal liest, zählt zweimal; es sind Aufrufe, keine Besucher. Angemeldete und
 * erkennbare Bots zählen nicht. Nach 400 Tagen werden die Zahlen gelöscht.
 */

defined( 'ABSPATH' ) || exit;

define( 'TAMIL_SITE_LESEN_TAGE', 400 );

tamil_site_upgrade_schritt( 6, 'lesezahlen', 'tamil_site_lesen_tabelle_anlegen' );

function tamil_site_lesen_tabelle(): string {
	global $wpdb;
	return $wpdb->prefix . 'tamil_lesezahlen';
}

/**
 * Tabelle anlegen oder angleichen (Upgrade-Schritt, idempotent).
 */
function tamil_site_lesen_tabelle_anlegen(): void {
	global $wpdb;
	require_once ABSPATH . 'wp-admin/includes/upgrade.php';
	$t = tamil_site_lesen_tabelle();
	$c = $wpdb->get_charset_collate();
	dbDelta(
		"CREATE TABLE {$t} (
 post_id bigint(20) unsigned NOT NULL,
 tag date NOT NULL,
 quelle varchar(20) NOT NULL,
 zahl int(10) unsigned NOT NULL DEFAULT 0,
 PRIMARY KEY  (post_id, tag, quelle),
 KEY tag (tag)
) {$c};"
	);
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- Kontrolle nach dbDelta
	if ( $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $t ) ) !== $t ) {
		throw new RuntimeException( 'Tabelle ' . esc_html( $t ) . ' fehlt nach dbDelta' );
	}
}

/**
 * Richtungen, aus denen Leser kommen.
 *
 * @return array<string,string>
 */
function tamil_site_lesen_quellen(): array {
	return array(
		'google'    => 'Google',
		'suche'     => __( 'andere Suche', 'tamil-site' ),
		'whatsapp'  => 'WhatsApp',
		'instagram' => 'Instagram',
		'facebook'  => 'Facebook',
		'intern'    => __( 'auf der Website weitergelesen', 'tamil-site' ),
		'andere'    => __( 'andere Websites', 'tamil-site' ),
		'direkt'    => __( 'direkt oder unbekannt', 'tamil-site' ),
	);
}

/**
 * Herkunft einordnen.
 *
 * @param string $host     Domain der vorherigen Seite oder leer.
 * @param string $kennung  utm_source aus dem Link oder leer.
 */
function tamil_site_lesen_quelle( string $host, string $kennung = '' ): string {
	$host    = strtolower( $host );
	$kennung = strtolower( $kennung );
	foreach ( array(
		'whatsapp'  => array( '/whatsapp/', '/(^|\.)(whatsapp\.com|wa\.me)$/' ),
		'instagram' => array( '/^(instagram|ig)$/', '/(^|\.)instagram\.com$/' ),
		'facebook'  => array( '/^(facebook|fb)$/', '/(^|\.)(facebook\.com|fb\.me|messenger\.com)$/' ),
		'google'    => array( '/^google/', '/(^|\.)google\.[a-z.]{2,6}$|^com\.google\./' ),
		'suche'     => array( '/^(bing|duckduckgo|ecosia)$/', '/(^|\.)(bing\.com|duckduckgo\.com|ecosia\.org|startpage\.com|qwant\.com|search\.yahoo\.com|yandex\.[a-z]+)$/' ),
	) as $name => $muster ) {
		if ( ( '' !== $kennung && preg_match( $muster[0], $kennung ) ) || ( '' !== $host && preg_match( $muster[1], $host ) ) ) {
			return $name;
		}
	}
	if ( '' === $host ) {
		return 'direkt';
	}
	return strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) ) === $host ? 'intern' : 'andere';
}

// phpcs:disable WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- Zähler in eigener Tabelle, atomar erhöht

function tamil_site_lesen_zaehlen( int $post_id, string $quelle, ?string $tag = null ): void {
	global $wpdb;
	$t   = tamil_site_lesen_tabelle();
	$tag = $tag ?? current_time( 'Y-m-d' );
	$wpdb->query( $wpdb->prepare( 'INSERT IGNORE INTO %i (post_id, tag, quelle, zahl) VALUES (%d, %s, %s, 0)', $t, $post_id, $tag, $quelle ) );
	$wpdb->query( $wpdb->prepare( 'UPDATE %i SET zahl = zahl + 1 WHERE post_id = %d AND tag = %s AND quelle = %s', $t, $post_id, $tag, $quelle ) );
}

/**
 * Erster Tag eines Zeitraums, der heute endet.
 */
function tamil_site_lesen_ab( int $tage, int $zurueck = 0 ): string {
	return current_datetime()->modify( '-' . ( $tage - 1 + $zurueck ) . ' days' )->format( 'Y-m-d' );
}

/**
 * Meistgelesene Beiträge.
 *
 * @return array<int,int> Beitrag → Aufrufe, meiste zuerst.
 */
function tamil_site_lesen_beste( int $tage, int $anzahl ): array {
	global $wpdb;
	$zeilen = (array) $wpdb->get_results( $wpdb->prepare( 'SELECT post_id, SUM(zahl) AS summe FROM %i WHERE tag >= %s GROUP BY post_id ORDER BY summe DESC, post_id DESC LIMIT %d', tamil_site_lesen_tabelle(), tamil_site_lesen_ab( $tage ), $anzahl ), ARRAY_A );
	return array_map( 'intval', array_column( $zeilen, 'summe', 'post_id' ) );
}

/**
 * Alle Aufrufe eines Zeitraums nach Herkunft, meiste zuerst.
 *
 * @param int $tage    Länge.
 * @param int $zurueck So viele Tage vor heute endet er.
 * @return array<string,int>
 */
function tamil_site_lesen_herkunft( int $tage, int $zurueck = 0 ): array {
	global $wpdb;
	$zeilen = (array) $wpdb->get_results( $wpdb->prepare( 'SELECT quelle, SUM(zahl) AS summe FROM %i WHERE tag >= %s AND tag <= %s GROUP BY quelle ORDER BY summe DESC', tamil_site_lesen_tabelle(), tamil_site_lesen_ab( $tage, $zurueck ), tamil_site_lesen_ab( 1, $zurueck ) ), ARRAY_A );
	return array_map( 'intval', array_column( $zeilen, 'summe', 'quelle' ) );
}

function tamil_site_lesen_aufraeumen(): void {
	global $wpdb;
	if ( tamil_site_datenversion() >= 6 ) {
		$wpdb->query( $wpdb->prepare( 'DELETE FROM %i WHERE tag < %s', tamil_site_lesen_tabelle(), tamil_site_lesen_ab( TAMIL_SITE_LESEN_TAGE ) ) );
	}
}
add_action( 'tamil_site_links_woche', 'tamil_site_lesen_aufraeumen' );

/**
 * @param int $post_id Gelöschter Beitrag.
 */
function tamil_site_lesen_vergessen( $post_id ): void {
	global $wpdb;
	if ( tamil_site_datenversion() >= 6 && 'post' === get_post_type( (int) $post_id ) ) {
		$wpdb->delete( tamil_site_lesen_tabelle(), array( 'post_id' => (int) $post_id ), array( '%d' ) );
	}
}
add_action( 'before_delete_post', 'tamil_site_lesen_vergessen' );

// phpcs:enable

/* ---- Zählen ------------------------------------------------------------------------------- */

/**
 * POST /wp-json/tamil-site/v1/gelesen/<id> (host, kennung). Nimmt nur Meldungen der eigenen Seiten an.
 */
function tamil_site_lesen_rest( WP_REST_Request $request ): WP_REST_Response {
	$antwort = new WP_REST_Response( null, 204 );
	$id      = absint( $request['id'] );
	$eigen   = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
	$von     = strtolower( (string) wp_parse_url( (string) $request->get_header( 'origin' ), PHP_URL_HOST ) );
	if ( tamil_site_funktion_an( 'lesezahlen' ) && $von === $eigen && ! tamil_site_werbung_bot() && 'post' === get_post_type( $id ) && 'publish' === get_post_status( $id ) ) {
		tamil_site_lesen_zaehlen( $id, tamil_site_lesen_quelle( (string) $request->get_param( 'host' ), (string) $request->get_param( 'kennung' ) ) );
	}
	return $antwort;
}

function tamil_site_lesen_route(): void {
	$text = array(
		'type'      => 'string',
		'default'   => '',
		'maxLength' => 200,
	);
	register_rest_route(
		'tamil-site/v1',
		'/gelesen/(?P<id>\d+)',
		array(
			'methods'             => 'POST',
			'callback'            => 'tamil_site_lesen_rest',
			'permission_callback' => '__return_true', // öffentlich: erhöht nur eine Summe je Tag
			'args'                => array(
				'host'    => $text,
				'kennung' => $text,
			),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_lesen_route' );

/**
 * Im Artikel: nach acht sichtbaren Sekunden einmal melden.
 */
function tamil_site_lesen_skript(): void {
	if ( ! is_singular( 'post' ) || is_preview() || is_user_logged_in() || ! tamil_site_funktion_an( 'lesezahlen' ) ) {
		return;
	}
	$js = '(function(){var d=document,t,z=%s;if(!navigator.sendBeacon)return;'
		. 'function an(){clearTimeout(t);if(d.visibilityState==="visible")t=setTimeout(ab,8000)}'
		. 'function ab(){d.removeEventListener("visibilitychange",an);var f=new FormData(),h="",k=new URLSearchParams(location.search).get("utm_source")||"";'
		. 'try{h=d.referrer?new URL(d.referrer).hostname:""}catch(e){}f.append("host",h);f.append("kennung",k.slice(0,60));navigator.sendBeacon(z,f)}'
		. 'd.addEventListener("visibilitychange",an);an()})();';
	wp_print_inline_script_tag( sprintf( $js, wp_json_encode( rest_url( 'tamil-site/v1/gelesen/' . get_the_ID() ) ) ) );
}
add_action( 'wp_footer', 'tamil_site_lesen_skript', 100 );

/* ---- Suche ohne Ergebnis ------------------------------------------------------------------ */

/**
 * Wonach Leser vergeblich suchen: Hinweise auf fehlende Themen. Gemerkt werden nur das Suchwort, wie oft es kam und der
 * letzte Tag. Was nach persönlichen Angaben aussieht (E-Mail-Adresse, lange Zahlen, ganze Sätze), zählt nicht.
 */
const TAMIL_SITE_SUCHE_LEER_OPTION = 'tamil_site_suche_leer';
const TAMIL_SITE_SUCHE_LEER_MAX    = 200;
const TAMIL_SITE_SUCHE_LEER_TAGE   = 90;

function tamil_site_suche_leer_merken(): void {
	if ( ! is_search() || is_paged() || is_user_logged_in() || ! tamil_site_funktion_an( 'lesezahlen' ) || tamil_site_werbung_bot() ) {
		return;
	}
	// Treffer für alle Wörter oder ein Tippfehler mit Vorschlag: kein fehlendes Thema
	$stand = tamil_site_suche_stand();
	if ( '' !== $stand['vorschlag'] || ( ! $stand['teilweise'] && (int) $GLOBALS['wp_query']->found_posts > 0 ) ) {
		return;
	}
	// Nur Suchen von der eigenen Website; Werbe-Bots rufen Suchadressen direkt auf.
	$von  = strtolower( (string) wp_parse_url( (string) wp_get_raw_referer(), PHP_URL_HOST ) );
	$wort = (string) preg_replace( '/\s+/u', ' ', trim( mb_strtolower( wp_strip_all_tags( get_search_query( false ) ), 'UTF-8' ) ) );
	if ( strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) ) !== $von || mb_strlen( $wort ) < 3 || mb_strlen( $wort ) > 40 || substr_count( $wort, ' ' ) > 3 || preg_match( '#@|://|www\.|\d[\d\s/-]{4,}#', $wort ) ) {
		return;
	}
	$liste          = tamil_site_suche_leer();
	$liste[ $wort ] = array( (int) ( $liste[ $wort ][0] ?? 0 ) + 1, current_time( 'Y-m-d' ) );
	// Voll: Seltenes und Altes fällt zuerst heraus, nie das eben Gesuchte
	uasort( $liste, static fn( array $a, array $b ): int => array( $b[0], $b[1] ) <=> array( $a[0], $a[1] ) );
	$liste = array( $wort => $liste[ $wort ] ) + $liste;
	update_option( TAMIL_SITE_SUCHE_LEER_OPTION, array_slice( $liste, 0, TAMIL_SITE_SUCHE_LEER_MAX, true ), false );
}
add_action( 'template_redirect', 'tamil_site_suche_leer_merken' );

/**
 * Gemerkte Suchwörter, häufigste zuerst, ohne abgelaufene.
 *
 * @return array<string,array{0:int,1:string}>
 */
function tamil_site_suche_leer(): array {
	$liste = get_option( TAMIL_SITE_SUCHE_LEER_OPTION, array() );
	$ab    = tamil_site_lesen_ab( TAMIL_SITE_SUCHE_LEER_TAGE );
	$liste = array_filter( is_array( $liste ) ? $liste : array(), static fn( $w ): bool => is_array( $w ) && ( $w[1] ?? '' ) >= $ab );
	uasort( $liste, static fn( array $a, array $b ): int => array( $b[0], $b[1] ) <=> array( $a[0], $a[1] ) );
	return $liste;
}

function tamil_site_suche_leer_zeigen(): void {
	$liste = array_slice( tamil_site_suche_leer(), 0, 20, true );
	if ( ! $liste ) {
		return;
	}
	echo '<h2>' . esc_html__( 'Gesucht und nicht gefunden', 'tamil-site' ) . '</h2><table class="widefat striped" style="max-width:36em"><thead><tr><th scope="col">' . esc_html__( 'Suchwort', 'tamil-site' ) . '</th><th scope="col" style="text-align:right">' . esc_html__( 'Suchen', 'tamil-site' ) . '</th><th scope="col">' . esc_html__( 'zuletzt', 'tamil-site' ) . '</th></tr></thead><tbody>';
	foreach ( $liste as $wort => $w ) {
		// Inzwischen gibt es etwas dazu? Der Link zeigt es.
		printf( '<tr><td><a href="%s">%s</a></td><td style="text-align:right">%s</td><td>%s</td></tr>', esc_url( get_search_link( (string) $wort ) ), esc_html( (string) $wort ), esc_html( number_format_i18n( $w[0] ) ), esc_html( (string) mysql2date( 'd.m.Y', $w[1] ) ) );
	}
	echo '</tbody></table><p class="description">' . esc_html__( 'Dazu gibt es auf der Website noch nichts, vielleicht ein Thema. Ein fehlendes Schlagwort hilft ebenfalls. Letzte 90 Tage, ohne Angaben zur Person.', 'tamil-site' ) . '</p>';
}

/* ---- Ansehen ------------------------------------------------------------------------------ */

/**
 * Tabelle der meistgelesenen Beiträge.
 *
 * @param array<int,int> $liste Beitrag → Aufrufe.
 */
function tamil_site_lesen_tabelle_zeigen( array $liste ): void {
	_prime_post_caches( array_keys( $liste ), false, false );
	echo '<table class="widefat striped"><thead><tr><th scope="col">' . esc_html__( 'Beitrag', 'tamil-site' ) . '</th><th scope="col" style="width:6em;text-align:right">' . esc_html__( 'Gelesen', 'tamil-site' ) . '</th></tr></thead><tbody>';
	foreach ( $liste as $id => $zahl ) {
		printf( '<tr><td><a href="%s">%s</a></td><td style="text-align:right">%s</td></tr>', esc_url( (string) get_permalink( $id ) ), esc_html( get_the_title( $id ) ), esc_html( number_format_i18n( $zahl ) ) );
	}
	echo '</tbody></table>';
}

/**
 * Satz zum Zeitraum: Summe und Vergleich mit dem gleich langen Zeitraum davor.
 */
function tamil_site_lesen_satz( int $tage ): string {
	$jetzt = array_sum( tamil_site_lesen_herkunft( $tage ) );
	$davor = array_sum( tamil_site_lesen_herkunft( $tage, $tage ) );
	/* translators: 1: Aufrufe, 2: Anzahl Tage */
	$satz = sprintf( __( '%1$s Aufrufe in den letzten %2$d Tagen.', 'tamil-site' ), number_format_i18n( $jetzt ), $tage );
	/* translators: 1: Anzahl Tage, 2: Aufrufe */
	return $davor ? $satz . ' ' . sprintf( __( 'In den %1$d Tagen davor waren es %2$s.', 'tamil-site' ), $tage, number_format_i18n( $davor ) ) : $satz;
}

function tamil_site_lesen_widget(): void {
	$liste = tamil_site_lesen_beste( 7, 8 );
	if ( ! $liste ) {
		echo '<p>' . esc_html__( 'In den letzten sieben Tagen wurde noch nichts gezählt.', 'tamil-site' ) . '</p>';
		return;
	}
	echo '<p>' . esc_html( tamil_site_lesen_satz( 7 ) ) . '</p>';
	tamil_site_lesen_tabelle_zeigen( $liste );
	printf( '<p><a href="%s">%s</a></p>', esc_url( admin_url( 'edit.php?page=tamil-lesezahlen' ) ), esc_html__( 'Alle Lesezahlen', 'tamil-site' ) );
}

function tamil_site_lesen_widget_anmelden(): void {
	if ( current_user_can( 'edit_others_posts' ) && tamil_site_funktion_an( 'lesezahlen' ) ) {
		wp_add_dashboard_widget( 'tamil_site_lesen', __( 'Tamil.de: Meistgelesen', 'tamil-site' ), 'tamil_site_lesen_widget', null, null, 'side', 'high' );
	}
}
add_action( 'wp_dashboard_setup', 'tamil_site_lesen_widget_anmelden' );

function tamil_site_lesen_menue(): void {
	if ( tamil_site_funktion_an( 'lesezahlen' ) ) {
		add_posts_page( __( 'Lesezahlen', 'tamil-site' ), __( 'Lesezahlen', 'tamil-site' ), 'edit_others_posts', 'tamil-lesezahlen', 'tamil_site_lesen_seite' );
	}
}
add_action( 'admin_menu', 'tamil_site_lesen_menue' );

function tamil_site_lesen_seite(): void {
	$tage = isset( $_GET['tage'] ) ? absint( $_GET['tage'] ) : 30; // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Ansicht
	$tage = in_array( $tage, array( 7, 30, 90, 365 ), true ) ? $tage : 30;
	echo '<div class="wrap"><h1>' . esc_html__( 'Lesezahlen', 'tamil-site' ) . '</h1><ul class="subsubsub" style="float:none">';
	foreach ( array( 7, 30, 90, 365 ) as $i => $n ) {
		/* translators: %d: Anzahl Tage */
		printf( '<li>%s<a href="%s"%s>%s</a></li>', $i ? ' | ' : '', esc_url( admin_url( 'edit.php?page=tamil-lesezahlen&tage=' . $n ) ), $n === $tage ? ' class="current" aria-current="page"' : '', esc_html( sprintf( __( '%d Tage', 'tamil-site' ), $n ) ) );
	}
	echo '</ul><p>' . esc_html( tamil_site_lesen_satz( $tage ) ) . '</p>';
	$herkunft = tamil_site_lesen_herkunft( $tage );
	if ( $herkunft ) {
		$namen = tamil_site_lesen_quellen();
		$summe = max( 1, array_sum( $herkunft ) );
		echo '<h2>' . esc_html__( 'Woher die Leser kommen', 'tamil-site' ) . '</h2><table class="widefat striped" style="max-width:36em"><tbody>';
		foreach ( $herkunft as $quelle => $zahl ) {
			printf( '<tr><th scope="row">%s</th><td style="text-align:right">%s</td><td style="text-align:right">%d&nbsp;%%</td></tr>', esc_html( $namen[ $quelle ] ?? $quelle ), esc_html( number_format_i18n( $zahl ) ), (int) round( 100 * $zahl / $summe ) );
		}
		echo '</tbody></table><h2>' . esc_html__( 'Meistgelesen', 'tamil-site' ) . '</h2><div style="max-width:60em">';
		tamil_site_lesen_tabelle_zeigen( tamil_site_lesen_beste( $tage, 50 ) );
		echo '</div>';
	}
	tamil_site_suche_leer_zeigen();
	echo '<p class="description">' . esc_html__( 'Gezählt wird ein Artikel, der acht Sekunden zu sehen war, ohne Cookies und ohne IP-Adresse. Es sind Aufrufe, keine Besucher. Angemeldete zählen nicht.', 'tamil-site' ) . '</p></div>';
}
