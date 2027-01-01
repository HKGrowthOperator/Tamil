<?php
/**
 * Stylesheet, Skript (defer) und das Icon-Sprite.
 */

defined( 'ABSPATH' ) || exit;

function tamil_asset_version( string $rel ): string {
	$path = TAMIL_THEME_DIR . '/' . $rel;
	return file_exists( $path ) ? TAMIL_THEME_VERSION . '.' . filemtime( $path ) : TAMIL_THEME_VERSION;
}

/**
 * Gekürztes Stylesheet (wordpress/dev/css_klein.py); das lange, solange es nach dem Kürzen noch geändert wurde.
 */
function tamil_stylesheet(): string {
	$kurz = TAMIL_THEME_DIR . '/assets/css/theme.min.css';
	return file_exists( $kurz ) && filemtime( $kurz ) >= filemtime( TAMIL_THEME_DIR . '/assets/css/theme.css' ) ? 'assets/css/theme.min.css' : 'assets/css/theme.css';
}

function tamil_enqueue(): void {
	$css = tamil_stylesheet();
	wp_enqueue_style( 'tamil-theme', TAMIL_THEME_URI . '/' . $css, array(), tamil_asset_version( $css ) );
	wp_enqueue_script(
		'tamil-app',
		TAMIL_THEME_URI . '/assets/js/app.js',
		array(),
		tamil_asset_version( 'assets/js/app.js' ),
		array(
			'strategy'  => 'defer',
			'in_footer' => true,
		)
	);
	// Vorschläge in den Suchfeldern; die Treffer liefert das Plugin (includes/suche.php)
	if ( function_exists( 'tamil_site_suche_route' ) ) {
		wp_enqueue_script(
			'tamil-suche',
			TAMIL_THEME_URI . '/assets/js/suche.js',
			array(),
			tamil_asset_version( 'assets/js/suche.js' ),
			array(
				'strategy'  => 'defer',
				'in_footer' => true,
			)
		);
		wp_add_inline_script( 'tamil-suche', 'var tamilSuche=' . wp_json_encode( rest_url( 'tamil-site/v1/suche' ) ) . ';', 'before' );
	}
	// Fotos im Artikel groß ansehen
	if ( is_singular( 'post' ) && preg_match( '/<img\b|\[gallery\b/', (string) get_post_field( 'post_content', get_queried_object_id() ) ) ) {
		wp_enqueue_script(
			'tamil-bilder',
			TAMIL_THEME_URI . '/assets/js/bilder.js',
			array(),
			tamil_asset_version( 'assets/js/bilder.js' ),
			array(
				'strategy'  => 'defer',
				'in_footer' => true,
			)
		);
	}
	// Rezepte: abhaken, Mengen umrechnen, Bildschirm anlassen (inc/rezept.php)
	if ( is_singular( 'post' ) && tamil_ist_rezept( get_queried_object_id() ) ) {
		wp_enqueue_script(
			'tamil-rezept',
			TAMIL_THEME_URI . '/assets/js/rezept.js',
			array(),
			tamil_asset_version( 'assets/js/rezept.js' ),
			array(
				'strategy'  => 'defer',
				'in_footer' => true,
			)
		);
	}
	// „Merken“ im Artikel und die Liste /gemerkt/ (inc/merkliste.php)
	if ( is_singular( 'post' ) || 'gemerkt' === tamil_eigene_jetzt() ) {
		wp_enqueue_script(
			'tamil-merken',
			TAMIL_THEME_URI . '/assets/js/merken.js',
			array(),
			tamil_asset_version( 'assets/js/merken.js' ),
			array(
				'strategy'  => 'defer',
				'in_footer' => true,
			)
		);
	}
	// Hero der Startseite (template-parts/home/hero.php): Wechsel, Anhalten, Striche
	if ( is_front_page() && ! is_paged() ) {
		wp_enqueue_script(
			'tamil-hero',
			TAMIL_THEME_URI . '/assets/js/hero.js',
			array(),
			tamil_asset_version( 'assets/js/hero.js' ),
			array(
				'strategy'  => 'defer',
				'in_footer' => true,
			)
		);
	}
	wp_add_inline_style( 'tamil-theme', tamil_anzeigen_flaechen_css() );
	// Gutenberg-Grundstile braucht das Theme nur für Blöcke im Inhalt; die globalen Stile aus theme.json bleiben.
	wp_dequeue_style( 'classic-theme-styles' );
}
add_action( 'wp_enqueue_scripts', 'tamil_enqueue' );

/**
 * Seitenverhältnis der Werbeflächen für Banner-Code (Einstellungen, Advanced Ads) aus derselben Konfiguration wie
 * Eigenanzeigen und gebuchte Anzeigen (Plugin: tamil_site_werbung_formate(), dort auch die Breite je Platz als Raster):
 * Banner-Code steht so in derselben Fläche, und das Handy-Format wechselt an derselben Grenze. Ohne Plugin: nichts.
 * Die Handy-Leiste (320 × 50) steht in theme.css.
 */
function tamil_anzeigen_flaechen_css(): string {
	if ( ! function_exists( 'tamil_site_werbung_formate' ) ) {
		return '';
	}
	$css = '';
	foreach ( tamil_site_werbung_formate() as $platz => $f ) {
		if ( 'mobile' === $platz ) {
			continue;
		}
		$flaeche = '.ad.ad-' . sanitize_key( $platz ) . ' .flaeche';
		$css    .= sprintf( '%1$s{aspect-ratio:%2$d/%3$d}', $flaeche, (int) $f['mobil'][0], (int) $f['mobil'][1] );
		if ( (int) $f['ab'] && $f['desktop'] !== $f['mobil'] ) {
			$css .= sprintf( '@media (min-width:%1$dpx){%2$s{aspect-ratio:%3$d/%4$d}}', (int) $f['ab'], $flaeche, (int) $f['desktop'][0], (int) $f['desktop'][1] );
		}
	}
	return $css;
}

/**
 * Schrift vorladen: Libre Franklin, nur der lateinische Teil (eine Datei für alle Stärken).
 */
function tamil_preload_fonts(): void {
	printf( '<link rel="preload" href="%s" as="font" type="font/woff2" crossorigin>' . "\n", esc_url( TAMIL_THEME_URI . '/assets/fonts/libre-franklin-latin-wght-normal.woff2' ) );
}
add_action( 'wp_head', 'tamil_preload_fonts', 1 );

/**
 * Icon-Sprite direkt nach <body>, damit <use href="#i-…"> überall greift.
 */
function tamil_icon_sprite(): void {
	$file = TAMIL_THEME_DIR . '/assets/icons.svg';
	if ( is_readable( $file ) ) {
		echo file_get_contents( $file ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped, WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- eigene Datei
	}
}
add_action( 'wp_body_open', 'tamil_icon_sprite', 1 );
