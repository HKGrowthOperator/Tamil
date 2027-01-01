<?php
/**
 * Schutz der Anmeldung und Sicherheits-Kopfzeilen.
 *
 * Nach zehn falschen Passwörtern ist die Anmeldung von diesem Anschluss aus 15 Minuten gesperrt. Gemerkt wird nur ein
 * Hash der Adresse, er verfällt von selbst. XML-RPC (alte Schnittstelle, über die Passwörter massenhaft probiert werden)
 * ist aus; der Radar nutzt REST mit Anwendungspasswort und ist davon nicht betroffen.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_LOGIN_VERSUCHE = 10;
const TAMIL_SITE_LOGIN_PAUSE    = 15 * MINUTE_IN_SECONDS;

/**
 * Kopfzeilen der Website: Dateitypen nicht raten, nicht in fremde Seiten einbetten, Herkunft nur als Domain weitergeben.
 *
 * @param array<string,string> $kopf Kopfzeilen.
 * @return array<string,string>
 */
function tamil_site_sicherheit_kopfzeilen( $kopf ): array {
	$kopf = (array) $kopf;

	$kopf['X-Content-Type-Options'] = 'nosniff';
	$kopf['X-Frame-Options']        = 'SAMEORIGIN';
	$kopf['Referrer-Policy']        = 'strict-origin-when-cross-origin';
	$kopf['Permissions-Policy']     = 'camera=(), microphone=(), geolocation=()';
	if ( is_ssl() && 'production' === wp_get_environment_type() ) {
		$kopf['Strict-Transport-Security'] = 'max-age=2592000'; // 30 Tage, ohne Subdomains
	}
	return $kopf;
}
add_filter( 'wp_headers', 'tamil_site_sicherheit_kopfzeilen' );

// Kein Gravatar: WordPress fragte sonst für jedes Konto der Redaktion ein Bild bei einem fremden Dienst ab
add_filter( 'pre_option_show_avatars', '__return_zero' );

/*
 * Kommentare gibt es auf Tamil.de nicht. WordPress nähme sie über /wp-comments-post.php trotzdem an und speicherte dabei
 * E-Mail- und IP-Adresse; Spam-Programme nutzen genau das. Notizen der Redaktion im Editor sind davon nicht betroffen.
 */
add_filter( 'comments_open', '__return_false', 99 );
add_filter( 'pings_open', '__return_false', 99 );
add_filter( 'feed_links_show_comments_feed', '__return_false' );

/** Kommentar-Feeds sind leer: zur Seite, zu der sie gehören. */
function tamil_site_kein_kommentar_feed(): void {
	if ( is_comment_feed() ) {
		wp_safe_redirect( is_singular() ? (string) get_permalink() : home_url( '/' ), 301 );
		exit;
	}
}
add_action( 'template_redirect', 'tamil_site_kein_kommentar_feed', 0 );

/** Der Menüpunkt „Kommentare“ bleibt nur, solange es alte Kommentare gibt (etwa vom Umzug). */
function tamil_site_kommentare_menue(): void {
	if ( 0 === (int) wp_count_comments()->all && 0 === (int) wp_count_comments()->spam ) {
		remove_menu_page( 'edit-comments.php' );
	}
}
add_action( 'admin_menu', 'tamil_site_kommentare_menue', 99 );
add_action( 'admin_bar_menu', static fn( WP_Admin_Bar $leiste ) => $leiste->remove_node( 'comments' ), 99 );

add_filter( 'xmlrpc_enabled', '__return_false' );
add_filter( 'xmlrpc_methods', '__return_empty_array' );
remove_action( 'wp_head', 'rsd_link' );
add_filter(
	'wp_headers',
	static function ( $kopf ): array {
		unset( $kopf['X-Pingback'] );
		return $kopf;
	}
);

/**
 * Schlüssel des Zählers für den Anschluss; leer, wenn die Adresse des Besuchers nicht bekannt ist (private Adresse =
 * Proxy): Sonst sperrte ein Angreifer alle aus.
 */
function tamil_site_login_schluessel(): string {
	$ip = tamil_site_einsendung_client_ip();
	if ( ! filter_var( $ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE ) ) {
		return '';
	}
	return 'tamil_login_' . substr( hash_hmac( 'sha256', tamil_site_einsendung_ip_netz( $ip ), wp_salt( 'nonce' ) ), 0, 24 );
}

function tamil_site_login_fehlschlag(): void {
	$schluessel = tamil_site_login_schluessel();
	if ( '' !== $schluessel ) {
		set_transient( $schluessel, (int) get_transient( $schluessel ) + 1, TAMIL_SITE_LOGIN_PAUSE );
	}
}
add_action( 'wp_login_failed', 'tamil_site_login_fehlschlag' );

/**
 * Gesperrter Anschluss: auch das richtige Passwort zählt nicht (sonst verriete die Antwort es).
 *
 * @param WP_User|WP_Error|null $benutzer Ergebnis der Prüfung.
 * @param string                $name     Benutzername; leer beim bloßen Aufruf der Seite.
 * @return WP_User|WP_Error|null
 */
function tamil_site_login_sperre( $benutzer, $name ) {
	$schluessel = '' !== (string) $name ? tamil_site_login_schluessel() : '';
	if ( '' === $schluessel || (int) get_transient( $schluessel ) < TAMIL_SITE_LOGIN_VERSUCHE ) {
		return $benutzer;
	}
	return new WP_Error( 'tamil_zu_viele_versuche', __( 'Zu viele falsche Versuche. Bitte in 15 Minuten noch einmal probieren.', 'tamil-site' ) );
}
add_filter( 'authenticate', 'tamil_site_login_sperre', 99, 2 );

function tamil_site_login_geschafft(): void {
	$schluessel = tamil_site_login_schluessel();
	if ( '' !== $schluessel ) {
		delete_transient( $schluessel );
	}
}
add_action( 'wp_login', 'tamil_site_login_geschafft' );

/**
 * Neue WordPress-Version in „Was ansteht“. Im Container kommt WordPress aus dem Abbild: Ein Update in der Verwaltung
 * wäre beim nächsten Start wieder weg, deshalb steht dort der Weg über den Neubau.
 *
 * @param array<int,array{text:string,url:string}> $punkte Punkte.
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_wordpress_veraltet( $punkte ): array {
	$stand = get_site_transient( 'update_core' );
	$neu   = '';
	foreach ( is_object( $stand ) && is_array( $stand->updates ?? null ) ? $stand->updates : array() as $u ) {
		if ( 'upgrade' === ( $u->response ?? '' ) && version_compare( (string) ( $u->current ?? '' ), '' !== $neu ? $neu : get_bloginfo( 'version' ), '>' ) ) {
			$neu = (string) $u->current;
		}
	}
	if ( '' === $neu || ! current_user_can( 'manage_options' ) ) {
		return $punkte;
	}
	$punkte[] = array(
		'text' => is_dir( '/opt/tamil' )
			/* translators: 1: neue Version, 2: jetzige Version */
			? sprintf( __( 'WordPress %1$s ist erschienen (hier läuft %2$s). In Coolify „tamil-web“ neu bauen: Redeploy ohne Cache.', 'tamil-site' ), $neu, get_bloginfo( 'version' ) )
			/* translators: 1: neue Version, 2: jetzige Version */
			: sprintf( __( 'WordPress %1$s ist erschienen (hier läuft %2$s).', 'tamil-site' ), $neu, get_bloginfo( 'version' ) ),
		'url'  => admin_url( 'update-core.php' ),
	);
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_site_wordpress_veraltet' );
