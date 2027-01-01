<?php
/**
 * Seitenspeicher: fertige Seiten für nicht angemeldete Besucher fünf Minuten als Datei ablegen und ausliefern, bevor
 * WordPress Theme und Abfragen lädt. Damit hält die Website auch dann, wenn ein Link im WhatsApp-Kanal von vielen
 * zugleich geöffnet wird.
 *
 * Was sich ändert, ist sofort zu sehen: Veröffentlichen, Ändern, Löschen, Menüs, Customizer und Einstellungen leeren
 * den Speicher. Nie gespeichert werden Suche, Formulare, Buchung, Seiten mit Passwort und alles, was sich über den
 * Filter tamil_site_nie_zwischenspeichern anmeldet; wer angemeldet ist oder ein Cookie von WordPress oder Tamil.de
 * mitbringt, bekommt immer eine frische Seite. Die Seiten enthalten für Gäste nichts Persönliches (Ort und
 * Einwilligung liegen im Browser).
 *
 * Abschalten: define( 'TAMIL_SITE_SEITENSPEICHER', false ). Mit einem anderen Cache-Plugin (WP_CACHE) hält er sich
 * heraus. In der lokalen Umgebung nur mit der Kopfzeile X-Tamil-Seitenspeicher (für Tests).
 */

defined( 'ABSPATH' ) || exit;

/** Höchstens so viele Seiten liegen im Speicher (etwa 100 KB je Seite). */
define( 'TAMIL_SITE_SEITEN_ZAHL', 2000 );
/** So lange gilt eine gespeicherte Seite (Sekunden). */
define( 'TAMIL_SITE_SEITEN_DAUER', 300 );

/**
 * Ordner der gespeicherten Seiten: wp-content/cache, im Container (wp-content gehört root) unter den Uploads.
 *
 * @return string[] Erst der Ordner, in den dieser Aufruf schreiben darf; dann der andere (zum Leeren: wp-cli läuft oft
 *                  als anderer Benutzer als die Website).
 */
function tamil_site_seiten_ordner(): array {
	$ordner = array( WP_CONTENT_DIR . '/cache/tamil-site/', WP_CONTENT_DIR . '/uploads/tamil-seiten/' );
	return wp_is_writable( WP_CONTENT_DIR ) ? $ordner : array_reverse( $ordner );
}

/**
 * Darf dieser Aufruf aus dem Speicher bedient werden oder ihn füllen? Entscheidet nur nach Aufruf und Cookies, denn die
 * Frage wird gestellt, bevor WordPress Benutzer und Seite kennt.
 *
 * @param array<string,mixed> $server  $_SERVER.
 * @param array<string,mixed> $cookies $_COOKIE.
 * @return string Dateiname oder leer.
 */
function tamil_site_seiten_datei( array $server, array $cookies ): string {
	if ( defined( 'TAMIL_SITE_SEITENSPEICHER' ) ? ! TAMIL_SITE_SEITENSPEICHER : ( defined( 'WP_CACHE' ) && WP_CACHE ) ) {
		return '';
	}
	if ( 'local' === wp_get_environment_type() && empty( $server['HTTP_X_TAMIL_SEITENSPEICHER'] ) ) {
		return '';
	}
	if ( 'GET' !== ( $server['REQUEST_METHOD'] ?? '' ) || ! empty( $server['HTTP_AUTHORIZATION'] ) || ! empty( $server['PHP_AUTH_USER'] ) || ! empty( $server['HTTP_X_TAMIL_FUNKTIONEN'] ) ) {
		return '';
	}
	if ( is_admin() || wp_doing_cron() || ( defined( 'WP_CLI' ) && WP_CLI ) || ( defined( 'XMLRPC_REQUEST' ) && XMLRPC_REQUEST ) ) {
		return '';
	}
	foreach ( array_keys( $cookies ) as $name ) {
		if ( preg_match( '/^(?:WordPress|wp-|comment_|tamil)/i', (string) $name ) ) {
			return '';
		}
	}
	// Nur die eigene Adresse: fremde Host-Angaben dürfen nichts in den Speicher schreiben
	$heim = wp_parse_url( (string) get_option( 'home' ) );
	$host = strtolower( (string) ( $heim['host'] ?? '' ) ) . ( isset( $heim['port'] ) ? ':' . $heim['port'] : '' );
	if ( '' === $host || strtolower( (string) ( $server['HTTP_HOST'] ?? '' ) ) !== $host ) {
		return '';
	}
	$teile = explode( '?', (string) ( $server['REQUEST_URI'] ?? '' ), 2 );
	if ( '' === $teile[0] || '/' !== $teile[0][0] || strlen( $teile[0] ) > 400 || preg_match( '#^/(?:wp-|index\.php|xmlrpc)|\.(?:php|xml|txt|ics|xsl)$#i', $teile[0] ) ) {
		return '';
	}
	// Kennungen aus geteilten Links ändern die Seite nicht; jede andere Angabe geht am Speicher vorbei
	parse_str( $teile[1] ?? '', $angaben );
	foreach ( array_keys( $angaben ) as $name ) {
		if ( ! preg_match( '/^(?:utm_[a-z]+|fbclid|gclid|igshid|igsh|mc_cid|mc_eid)$/', (string) $name ) ) {
			return '';
		}
	}
	$stand = TAMIL_SITE_VERSION . '|' . (string) get_option( 'stylesheet' ) . '|' . ( is_ssl() ? 's' : '' );
	return hash( 'sha256', $stand . '|' . $host . $teile[0] ) . ( isset( $teile[1] ) && '' !== $teile[1] ? '' : '.neu' ) . '.html';
}

/**
 * Gespeicherte Seite ausliefern (beim Laden des Plugins) oder merken, wohin diese Seite gespeichert wird.
 */
function tamil_site_seiten_ausliefern(): void {
	$name = tamil_site_seiten_datei( $_SERVER, $_COOKIE );
	if ( '' === $name ) {
		return;
	}
	$schreiben = str_contains( $name, '.neu.' ); // Seiten mit Kennung im Link werden gelesen, aber nicht gespeichert
	$datei     = tamil_site_seiten_ordner()[0] . str_replace( '.neu.', '.', $name );
	$zeit      = is_file( $datei ) ? (int) filemtime( $datei ) : 0;
	$alt       = time() - $zeit;
	if ( $zeit && $schreiben && $alt >= TAMIL_SITE_SEITEN_DAUER && $alt < DAY_IN_SECONDS ) {
		// Abgelaufen: dieser Aufruf erneuert sie, alle anderen bekommen so lange (höchstens 30 Sekunden) noch die alte
		touch( $datei, time() - TAMIL_SITE_SEITEN_DAUER + 30 ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_touch -- eigene Datei
	} elseif ( $zeit && $alt < TAMIL_SITE_SEITEN_DAUER ) {
		$html = (string) file_get_contents( $datei ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- eigene Datei
		if ( '' !== $html ) {
			$kopf = (array) json_decode( (string) strtok( $html, "\n" ), true );
			$html = substr( $html, (int) strpos( $html, "\n" ) + 1 );
			$etag = '"' . md5( $html ) . '"';
			foreach ( $kopf as $zeile ) {
				header( (string) $zeile, false );
			}
			header( 'ETag: ' . $etag );
			header( 'X-Tamil-Seitenspeicher: treffer' );
			$hat = isset( $_SERVER['HTTP_IF_NONE_MATCH'] ) ? sanitize_text_field( wp_unslash( $_SERVER['HTTP_IF_NONE_MATCH'] ) ) : '';
			if ( '' !== $hat && str_contains( $hat, trim( $etag, '"' ) ) ) { // Apache hängt beim Packen „-gzip“ an
				status_header( 304 );
				exit;
			}
			echo $html; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- fertige Seite
			exit;
		}
	}
	if ( $schreiben ) {
		add_action(
			'template_redirect',
			static function () use ( $datei ): void {
				tamil_site_seiten_aufnehmen( $datei );
			},
			100 // nach der Regel für Cache-Control (99)
		);
	}
}

/**
 * Ausgabe mitschneiden und nach dem Ende speichern, wenn die Seite vollständig und für alle gleich ist.
 */
function tamil_site_seiten_aufnehmen( string $datei ): void {
	$regel = 'Cache-Control: ' . tamil_site_cache_regel( false, false, false );
	if ( is_user_logged_in() || is_404() || is_search() || is_feed() || is_robots() || is_favicon() || is_trackback() || is_embed() || ! in_array( $regel, headers_list(), true ) ) {
		return;
	}
	$beginn = microtime( true );
	ob_start(
		static function ( string $html ) use ( $datei, $beginn ): string {
			$fehler = error_get_last();
			if ( 200 !== http_response_code() || ( defined( 'DONOTCACHEPAGE' ) && DONOTCACHEPAGE ) || ! str_contains( substr( $html, -200 ), '</html>' )
				|| ( $fehler && in_array( $fehler['type'], array( E_ERROR, E_PARSE, E_COMPILE_ERROR, E_USER_ERROR ), true ) ) ) {
				return $html;
			}
			$kopf = array();
			foreach ( headers_list() as $zeile ) {
				if ( 0 === stripos( $zeile, 'Set-Cookie:' ) ) {
					return $html;
				}
				if ( ! preg_match( '/^(?:X-Powered-By|Content-Length|Date|ETag|Last-Modified):/i', $zeile ) ) {
					$kopf[] = $zeile;
				}
			}
			// Während die Seite entstand, hat jemand etwas veröffentlicht: diese Fassung ist schon alt
			$geleert = dirname( $datei ) . '/geleert';
			clearstatcache();
			if ( is_file( $geleert ) && filemtime( $geleert ) >= (int) $beginn ) {
				return $html;
			}
			$ordner = dirname( $datei );
			if ( ! is_dir( $ordner ) && ! wp_mkdir_p( $ordner ) ) {
				return $html;
			}
			if ( ! is_file( $datei ) && count( (array) glob( $ordner . '/*.html' ) ) >= TAMIL_SITE_SEITEN_ZAHL ) {
				tamil_site_seiten_loeschen();
			}
			$neben = $datei . '.' . wp_generate_password( 8, false ) . '.tmp';
			// phpcs:disable WordPress.WP.AlternativeFunctions -- eigener Ordner; erst schreiben, dann in einem Zug umbenennen
			if ( false !== @file_put_contents( $neben, wp_json_encode( $kopf ) . "\n" . $html ) ) { // phpcs:ignore WordPress.PHP.NoSilencedErrors.Discouraged -- volle Platte darf die Seite nicht stören
				rename( $neben, $datei );
			}
			// phpcs:enable
			return $html;
		}
	);
}

/**
 * Speicher leeren (am Ende des Aufrufs, einmal).
 */
function tamil_site_seiten_leeren(): void {
	add_action( 'shutdown', 'tamil_site_seiten_loeschen', 1 );
}

function tamil_site_seiten_loeschen(): void {
	// phpcs:disable WordPress.WP.AlternativeFunctions -- eigene Ordner
	foreach ( array_filter( tamil_site_seiten_ordner(), 'is_dir' ) as $ordner ) {
		@touch( $ordner . 'geleert' ); // phpcs:ignore WordPress.PHP.NoSilencedErrors.Discouraged -- gehört dort der Website, hier läuft wp-cli
		foreach ( array_merge( (array) glob( $ordner . '*.html' ), (array) glob( $ordner . '*.tmp' ) ) as $datei ) {
			@unlink( (string) $datei ); // phpcs:ignore WordPress.PHP.NoSilencedErrors.Discouraged -- ein anderer Aufruf kann schneller sein
		}
	}
	// phpcs:enable
}

/* ---- Was den Speicher leert -------------------------------------------------------------- */

foreach ( array( 'deleted_post', 'created_term', 'edited_term', 'delete_term', 'wp_update_nav_menu', 'switch_theme', 'customize_save_after', 'activated_plugin', 'deactivated_plugin', 'upgrader_process_complete', 'wp_set_comment_status', 'profile_update' ) as $tamil_site_anlass ) {
	add_action( $tamil_site_anlass, 'tamil_site_seiten_leeren', 10, 0 );
}
unset( $tamil_site_anlass );

/**
 * Beitrag oder Seite: nur, wenn vorher oder nachher etwas öffentlich ist (Entwürfe ändern die Website nicht).
 *
 * @param string  $neu  Neuer Status.
 * @param string  $alt  Alter Status.
 * @param WP_Post $post Beitrag.
 */
function tamil_site_seiten_bei_beitrag( $neu, $alt, $post ): void {
	if ( ( 'publish' === $neu || 'publish' === $alt ) && ! in_array( $post->post_type, array( 'revision', 'oembed_cache', 'customize_changeset' ), true ) ) {
		tamil_site_seiten_leeren();
	}
}
add_action( 'transition_post_status', 'tamil_site_seiten_bei_beitrag', 10, 3 );

/**
 * Rubriken und Schlagwörter eines veröffentlichten Beitrags.
 *
 * @param int $post_id Beitrag.
 */
function tamil_site_seiten_bei_rubrik( $post_id ): void {
	if ( 'publish' === get_post_status( (int) $post_id ) ) {
		tamil_site_seiten_leeren();
	}
}
add_action( 'set_object_terms', 'tamil_site_seiten_bei_rubrik' );

/**
 * Felder eines Beitrags oder Bilds (der Radar schreibt sie nach dem Beitrag).
 *
 * @param int|int[] $meta_id ID der Angabe.
 * @param int       $post_id Beitrag.
 * @param string    $key     Schlüssel.
 */
function tamil_site_seiten_bei_feld( $meta_id, $post_id, $key ): void {
	if ( ! str_starts_with( (string) $key, '_edit_' ) && '_encloseme' !== $key && '_pingme' !== $key && in_array( get_post_status( (int) $post_id ), array( 'publish', 'inherit' ), true ) ) {
		tamil_site_seiten_leeren();
	}
}
add_action( 'added_post_meta', 'tamil_site_seiten_bei_feld', 10, 3 );
add_action( 'updated_post_meta', 'tamil_site_seiten_bei_feld', 10, 3 );
add_action( 'deleted_post_meta', 'tamil_site_seiten_bei_feld', 10, 3 );

/**
 * Einstellungen, die man auf der Website sieht. Zähler und Merker des Plugins leeren nichts.
 *
 * @param string $name Option.
 */
function tamil_site_seiten_bei_option( $name ): void {
	$name = (string) $name;
	if ( preg_match( '/^(?:theme_mods_|widget_)|^(?:blogname|blogdescription|home|siteurl|show_on_front|page_on_front|page_for_posts|posts_per_page|permalink_structure|date_format|time_format|site_icon|blog_public|sidebars_widgets|WPLANG|timezone_string)$|^tamil_site_(?:settings|redirects|funktionen|seo|zustimmung|werbung_angebote)$/', $name ) ) {
		tamil_site_seiten_leeren();
	}
}
add_action( 'added_option', 'tamil_site_seiten_bei_option' );
add_action( 'updated_option', 'tamil_site_seiten_bei_option' );
add_action( 'deleted_option', 'tamil_site_seiten_bei_option' );

tamil_site_seiten_ausliefern();
