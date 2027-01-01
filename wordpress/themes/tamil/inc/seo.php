<?php
/**
 * Ergänzungen zur SEO-Ausgabe des Plugins tamil-site (Meta, Open Graph, Artikel-Schema kommen von dort; hier nichts
 * doppelt): Ersatz für leere Beschreibungen (Startseite, Rubriken), ein Standard-Teilenbild für Seiten ohne eigenes
 * Bild und das Organization-Schema der Startseite. Läuft Yoast oder Rank Math, gibt das Plugin nichts aus und das
 * Theme ebenso wenig.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Ist die eigene SEO-Ausgabe (Plugin tamil-site) aktiv? Ohne Plugin: nur, wenn kein SEO-Plugin läuft.
 */
function tamil_seo_aktiv(): bool {
	if ( function_exists( 'tamil_site_seo_aktiv' ) ) {
		return tamil_site_seo_aktiv();
	}
	return ! defined( 'WPSEO_VERSION' ) && ! defined( 'RANK_MATH_VERSION' );
}

/**
 * Ersatz für die Beschreibung der Website, solange unter „Einstellungen → Allgemein“ kein Untertitel steht. Das Plugin
 * nimmt den Untertitel als Meta-Beschreibung der Startseite.
 *
 * @param mixed $wert Gespeicherter Untertitel.
 */
function tamil_seo_untertitel( $wert ) {
	if ( is_admin() ) {
		return $wert; // im Formular „Einstellungen → Allgemein“ bleibt das Feld leer
	}
	return '' === trim( (string) $wert ) ? __( 'Nachrichten, Kino und Community für Tamilen in Deutschland, Österreich und der Schweiz', 'tamil' ) : $wert;
}
add_filter( 'option_blogdescription', 'tamil_seo_untertitel' );

/**
 * Ersatz für leere Beschreibungen der Rubriken: die kurzen Texte aus tamil_rubriken_standard() (die auch im
 * Seitenkopf der Rubrik stehen). Das Plugin nimmt term_description() als Meta-Beschreibung der Rubrikseite.
 *
 * @param mixed $wert    Gespeicherte Beschreibung.
 * @param int   $term_id Rubrik.
 */
function tamil_seo_rubrik_beschreibung( $wert, $term_id = 0 ) {
	if ( '' !== trim( (string) $wert ) || ! $term_id ) {
		return $wert;
	}
	$term = get_term( (int) $term_id, 'category' );
	$text = $term instanceof WP_Term ? ( tamil_rubriken_standard()[ $term->slug ]['beschreibung'] ?? '' ) : '';
	return '' !== $text ? $text : $wert;
}
add_filter( 'category_description', 'tamil_seo_rubrik_beschreibung', 10, 2 );

/**
 * Meta-Beschreibung der Seiten, deren Text aus der Vorlage kommt (Events, Production, Kontakt).
 *
 * @param string  $satz Bisher.
 * @param WP_Post $post Seite.
 */
function tamil_seo_seite_beschreibung( string $satz, WP_Post $post ): string {
	if ( '' !== $satz || 'page' !== $post->post_type ) {
		return $satz;
	}
	if ( 'events' === $post->post_name ) {
		// Nicht der Text der Rubrik: /events/ zeigt die Termine, /category/events/ alle Beiträge dazu.
		return __( 'Kommende Termine für Tamilen in Deutschland, Österreich und der Schweiz: Konzerte, Feste, Kinoabende und Wettbewerbe mit Datum, Ort und Karte.', 'tamil' );
	}
	if ( 'page-tv.php' === get_page_template_slug( $post ) || 'tv' === $post->post_name ) {
		return __( 'Tamil TV: tamilisches Fernsehen im Browser, für Tamilen in Deutschland, Österreich und der Schweiz.', 'tamil' );
	}
	if ( 'production' === $post->post_name ) {
		return tamil_opt( 'production_claim' );
	}
	return 'kontakt' === $post->post_name ? __( 'Kontakt zur Redaktion von Tamil.de: Nachricht schreiben, Termin einreichen, Kooperation oder Werbung anfragen. Auf Deutsch, Tamil oder Englisch.', 'tamil' ) : '';
}
add_filter( 'tamil_site_seo_beschreibung_seite', 'tamil_seo_seite_beschreibung', 10, 2 );

/**
 * <title> der Terminseite: „Events“ allein steht schon über der Rubrik /category/events/ und sagt nicht, was dort ist.
 *
 * @param array<string,string> $teile Teile des Titels.
 */
function tamil_seo_titel_events( $teile ) {
	if ( is_page( 'events' ) ) {
		$teile['title'] = __( 'Events für Tamilen: Termine und Konzerte', 'tamil' );
	}
	return $teile;
}
add_filter( 'document_title_parts', 'tamil_seo_titel_events' );

/**
 * Suche, Fehlerseite und Seitenzahl immer deutsch. WordPress übersetzt sie nur, wenn sein Sprachpaket geladen ist, und
 * das holt der Server beim Bauen aus dem Netz.
 *
 * @param array<string,string> $teile Titel-Teile.
 * @return array<string,string>
 */
function tamil_seo_titel_deutsch( array $teile ): array {
	if ( is_search() ) {
		/* translators: %s: Suchbegriff */
		$teile['title'] = sprintf( __( 'Suche: „%s“', 'tamil' ), get_search_query( false ) );
	} elseif ( is_404() ) {
		$teile['title'] = __( 'Seite nicht gefunden', 'tamil' );
	}
	$seite = max( (int) get_query_var( 'paged' ), (int) get_query_var( 'page' ) );
	if ( isset( $teile['page'] ) && $seite > 1 ) {
		/* translators: %d: Seitenzahl */
		$teile['page'] = sprintf( __( 'Seite %d', 'tamil' ), $seite );
	}
	return $teile;
}
add_filter( 'document_title_parts', 'tamil_seo_titel_deutsch', 20 );
// „Oktober 2026“ statt „Monat: Oktober 2026“
add_filter( 'get_the_archive_title_prefix', '__return_empty_string' );

/**
 * Standard-Teilenbild (1200 × 630, Logo neben einem Foto aus dem Rubrik-Pool mit Nachweis im Bild), solange in den
 * Einstellungen des Plugins keins gesetzt ist. Das Plugin nimmt es für Startseite, Rubriken und Seiten ohne Bild.
 * Das Foto wird nur beschnitten, das Logo steht daneben und nicht darauf (CC BY-SA, Spezifikation Bilder 2.3).
 *
 * @param mixed $wert Gespeicherte Einstellungen des Plugins.
 */
function tamil_seo_teilenbild( $wert ) {
	$wert = is_array( $wert ) ? $wert : array();
	if ( empty( $wert['bild'] ) ) {
		$wert['bild'] = TAMIL_THEME_URI . '/assets/img/teilen.jpg';
	}
	return $wert;
}
add_filter( 'option_tamil_site_seo', 'tamil_seo_teilenbild' );
add_filter( 'default_option_tamil_site_seo', 'tamil_seo_teilenbild' );

/**
 * Organization-Schema der Startseite (das Plugin gibt dort nur WebSite aus): dieselbe Kennung wie der Herausgeber im
 * Artikel-Schema (#organization), Logo und die Social-Profile, die im Customizer stehen.
 *
 * @return array<string,mixed>
 */
function tamil_seo_organisation(): array {
	$logo = TAMIL_THEME_DIR . '/assets/img/wortmarke.png';
	$mass = is_readable( $logo ) ? wp_getimagesize( $logo ) : false;
	$org  = array(
		'@context' => 'https://schema.org',
		'@type'    => 'NewsMediaOrganization',
		'@id'      => home_url( '/#organization' ),
		'name'     => wp_strip_all_tags( (string) get_bloginfo( 'name' ) ),
		'url'      => home_url( '/' ),
	);
	if ( $mass ) {
		$org['logo'] = array(
			'@type'  => 'ImageObject',
			'url'    => get_theme_file_uri( 'assets/img/wortmarke.png' ),
			'width'  => (int) $mass[0],
			'height' => (int) $mass[1],
		);
	}
	$profile = array_values( array_filter( wp_list_pluck( tamil_social(), 'url' ), static fn( $u ) => str_starts_with( (string) $u, 'https://' ) ) );
	if ( $profile ) {
		$org['sameAs'] = $profile;
	}
	return $org;
}

/**
 * Gibt das Organization-Schema auf der Startseite aus.
 */
function tamil_seo_organisation_ausgeben(): void {
	if ( ! is_front_page() || ! tamil_seo_aktiv() ) {
		return;
	}
	echo '<script type="application/ld+json">' . wp_json_encode( tamil_seo_organisation(), JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP ) . "</script>\n"; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped
}
add_action( 'wp_head', 'tamil_seo_organisation_ausgeben', 21 );
