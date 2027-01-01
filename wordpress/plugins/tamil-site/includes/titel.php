<?php
/**
 * Fünf Überschriften, die auf der alten Seite in Großbuchstaben standen, hat die Übernahme entstellt („ZUM Ersten MAL
 * IN Tamil Cinema!“, „Dhanush’S Internationaler Film“). Der Schritt setzt sie in normale Schreibweise, aber nur, wenn
 * die Überschrift noch genau so dasteht: Was die Redaktion geändert hat, bleibt. Adresse und Datum bleiben ebenfalls,
 * der Beitrag gilt nicht als aktualisiert.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Adresse des Beitrags => entstellte und richtige Überschrift.
 *
 * @return array<string,array{0:string,1:string}>
 */
function tamil_site_titel_berichtigungen(): array {
	return array(
		'zum-ersten-mal-in-tamil-cinema-der-debuet-film-varmaa-von-vikrams-sohn' => array( 'ZUM Ersten MAL IN Tamil Cinema! Der Debüt-Film „Varmaa“ von Vikram’s Sohn Dhruv wird nochmal neu gedreht!', 'Zum ersten Mal in Tamil Cinema! Der Debüt-Film „Varmaa“ von Vikram’s Sohn Dhruv wird nochmal neu gedreht!' ),
		'dhanushs-internationaler-film-ab-heute-in-den-deutschen-kinos' => array( 'Dhanush’S Internationaler Film Ab Heute In Den Deutschen Kinos!', 'Dhanush’s internationaler Film ab heute in den deutschen Kinos!' ),
		'sind-filme-fuer-erwachsene-das-neue-hit-genre-in-tamil-cinema' => array( 'Sind Filme Für Erwachsene Das Neue Hit Genre In Tamil Cinema?', 'Sind Filme für Erwachsene das neue Hit Genre in Tamil Cinema?' ),
		'neue-top-serie-tere-bin-nicht-ohne-dich-feiert-premiere-auf-zee-one-in' => array( 'Neue Top Serie „Tere Bin – Nicht Ohne Dich“ Feiert Premiere Auf Zee.One In Deutschland!', 'Neue Top Serie „Tere Bin – Nicht ohne dich“ feiert Premiere auf Zee.One in Deutschland!' ),
		'die-unglaubliche-reise-des-fakirs' => array( 'Die Unglaubliche Reise Des Fakirs', 'Die unglaubliche Reise des Fakirs' ),
	);
}

/**
 * Einmaliger Schritt der Upgrade-Routine, beliebig wiederholbar.
 */
function tamil_site_titel_berichtigen(): void {
	global $wpdb;
	foreach ( tamil_site_titel_berichtigungen() as $adresse => list( $alt, $neu ) ) {
		$post = get_page_by_path( $adresse, OBJECT, 'post' );
		if ( ! $post instanceof WP_Post || preg_replace( '/\s+/u', ' ', $post->post_title ) !== $alt ) {
			continue;
		}
		// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- wp_update_post() setzte das Änderungsdatum
		$wpdb->update( $wpdb->posts, array( 'post_title' => $neu ), array( 'ID' => $post->ID ) );
		clean_post_cache( $post->ID );
		tamil_site_seiten_leeren();
	}
}
tamil_site_upgrade_schritt( 7, 'titel', 'tamil_site_titel_berichtigen' );
