<?php
/**
 * Geplantes läuft auch, wenn der Container sich über die eigene öffentliche Adresse nicht erreicht.
 *
 * WordPress setzt bei einem Seitenaufruf erst eine Sperre (60 Sekunden) und ruft dann wp-cron.php über die öffentliche
 * Adresse auf. Kommt dieser Aufruf nicht an, hält die Sperre auch den Zeitauslöser des Containers auf; bei einer
 * Zustandsprüfung alle 30 Sekunden läuft dann nie etwas: keine geplanten Beiträge, keine Sicherung, keine Löschfristen.
 * Im Container geht der Aufruf deshalb direkt an den eigenen Apache.
 *
 * @package Tamil_Site
 */

defined( 'ABSPATH' ) || exit;

/**
 * Nur im eigenen Container (Variable WP_URL_PUBLIC); auf anderen Servern bleibt alles, wie WordPress es vorsieht.
 *
 * @param mixed $anfrage Adresse, Schlüssel und Angaben des Aufrufs.
 * @return mixed
 */
function tamil_site_cron_intern( $anfrage ) {
	if ( ! getenv( 'WP_URL_PUBLIC' ) || ! is_array( $anfrage ) || ! isset( $anfrage['url'] ) ) {
		return $anfrage;
	}
	$teile = wp_parse_url( (string) $anfrage['url'] );
	if ( ! is_array( $teile ) || empty( $teile['host'] ) || empty( $teile['path'] ) ) {
		return $anfrage;
	}
	$anfrage['url']                     = 'http://127.0.0.1' . $teile['path'] . ( isset( $teile['query'] ) ? '?' . $teile['query'] : '' );
	$anfrage['args']['headers']['Host'] = $teile['host'] . ( isset( $teile['port'] ) ? ':' . $teile['port'] : '' );
	return $anfrage;
}
add_filter( 'cron_request', 'tamil_site_cron_intern' );

/**
 * Hinweis in der Übersicht „Was ansteht“, wenn Geplantes länger als eine Stunde überfällig ist.
 *
 * @param array<int,array{text:string,url:string}> $punkte Punkte.
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_cron_uebersicht( $punkte ): array {
	$punkte = (array) $punkte;
	$zeiten = array_keys( (array) _get_cron_array() );
	if ( $zeiten && current_user_can( 'manage_options' ) && (int) min( $zeiten ) < time() - HOUR_IN_SECONDS ) {
		$punkte[] = array(
			'text' => __( 'Geplantes läuft nicht: Beiträge mit Termin und die nächtliche Sicherung bleiben liegen. Bitte der Technik melden.', 'tamil-site' ),
			'url'  => admin_url( 'site-health.php' ),
		);
	}
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_site_cron_uebersicht' );
