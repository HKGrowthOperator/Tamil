<?php
/**
 * Theme-Unterstützung, Bildgrößen, Menüs, Aufräumen im <head>.
 */

defined( 'ABSPATH' ) || exit;

function tamil_setup(): void {
	load_theme_textdomain( 'tamil', TAMIL_THEME_DIR . '/languages' );

	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'automatic-feed-links' );
	add_theme_support( 'responsive-embeds' );
	add_theme_support( 'align-wide' );
	add_theme_support( 'editor-styles' );
	add_theme_support( 'html5', array( 'search-form', 'gallery', 'caption', 'style', 'script', 'navigation-widgets' ) );
	add_theme_support(
		'custom-logo',
		array(
			'height'      => 121,
			'width'       => 300,
			'flex-height' => true,
			'flex-width'  => true,
		)
	);
	add_editor_style( 'assets/css/editor.css' );

	// Geschnittene Größen für die Mediathek und ältere Inhalte. Die Vorlagen (klar2) laden die ungeschnittene Größe
	// „large“ mit srcset und schneiden per CSS auf 4:3, 16:9 und 8:3; neu erzeugte Vorschaubilder braucht es nicht.
	add_image_size( 'tamil-lead', 1600, 1000, true );
	add_image_size( 'tamil-card', 960, 720, true );
	add_image_size( 'tamil-zeile', 480, 480, true );
	set_post_thumbnail_size( 960, 720, true );
	// Ungeschnittene kleine Breiten für srcset: Rubrikkacheln (160 px), Listenbilder (96 bis 240 px) und Nebenstücke
	// (112 bis 290 px) laden so 320 bzw. 640 px statt 768. Gilt für neue Uploads; der Bestand bekommt sie erst mit
	// „wp media regenerate --only-missing“.
	add_image_size( 'tamil-320', 320, 0, false );
	add_image_size( 'tamil-640', 640, 0, false );

	register_nav_menus(
		array(
			'haupt'          => __( 'Hauptnavigation', 'tamil' ),
			'footer_service' => __( 'Footer: Service', 'tamil' ),
			'footer_legal'   => __( 'Footer: Rechtliches', 'tamil' ),
		)
	);
}
add_action( 'after_setup_theme', 'tamil_setup' );

/**
 * Breite des Textes im Artikel (für eingebettete Medien).
 */
function tamil_content_width(): void {
	$GLOBALS['content_width'] = 720;
}
add_action( 'after_setup_theme', 'tamil_content_width', 0 );

/**
 * Neue Uploads: verkleinerte Fassungen als WebP (das Original bleibt JPEG). Nur, wenn der Server WebP schreiben kann;
 * PNG (Logos, Grafiken) bleibt PNG. Der Bestand wird nicht neu gerechnet.
 *
 * @param array<string,string> $formate Zuordnung Quelltyp → Zieltyp.
 * @return array<string,string>
 */
function tamil_webp_ausgabe( $formate ): array {
	$formate = is_array( $formate ) ? $formate : array();
	if ( wp_image_editor_supports( array( 'mime_type' => 'image/webp' ) ) ) {
		$formate['image/jpeg'] = 'image/webp';
	}
	return $formate;
}
add_filter( 'image_editor_output_format', 'tamil_webp_ausgabe' );

/**
 * WebP etwas stärker komprimieren als WordPress (86): rund ein Viertel kleiner, mit bloßem Auge nicht zu unterscheiden.
 *
 * @param int    $guete Qualität.
 * @param string $typ   Dateityp.
 */
function tamil_webp_guete( $guete, $typ = '' ): int {
	return 'image/webp' === $typ ? 78 : (int) $guete;
}
add_filter( 'wp_editor_set_quality', 'tamil_webp_guete', 10, 2 );

/**
 * Handys mit dreifacher Pixeldichte laden Bilder in zweifacher Auflösung: am kleinen Bildschirm nicht zu sehen, spart
 * aber über die Hälfte der Bildpunkte. Gilt für den letzten Eintrag von „sizes“ (Handy); Browser, die die Bedingung
 * nicht kennen, nehmen den unveränderten Eintrag.
 *
 * @param array<string,mixed> $attr Attribute des Bildes.
 * @return array<string,mixed>
 */
function tamil_bild_sizes_handy( $attr ): array {
	$attr  = (array) $attr;
	$sizes = (string) ( $attr['sizes'] ?? '' );
	if ( is_admin() || '' === $sizes || str_contains( $sizes, 'dppx' ) || ! preg_match( '/^(.*,\s*)?((?:calc\([^,]+\))|[\d.]+(?:vw|px))$/', $sizes, $m ) ) {
		return $attr;
	}
	$attr['sizes'] = $m[1] . '(min-resolution: 2.5dppx) calc(' . $m[2] . ' * 0.67), ' . $m[2];
	return $attr;
}
add_filter( 'wp_get_attachment_image_attributes', 'tamil_bild_sizes_handy', 20 );

// „sizes=auto“ (WordPress ab 6.7) würde die Regel oben in Chrome bei allen später geladenen Bildern aushebeln: Der
// Browser rechnet dann wieder mit dreifacher Dichte. Die Größen stehen an jeder Stelle des Themes genau fest.
add_filter( 'wp_img_tag_add_auto_sizes', '__return_false' );

/**
 * Bildgrößen in der Mediathek wählbar machen.
 */
function tamil_image_size_names( array $sizes ): array {
	return array_merge(
		$sizes,
		array(
			'tamil-lead' => __( 'Aufmacher (16:10)', 'tamil' ),
			'tamil-card' => __( 'Karte (4:3)', 'tamil' ),
		)
	);
}
add_filter( 'image_size_names_choose', 'tamil_image_size_names' );

/**
 * Emoji-Skripte, Generator-Tag und den RSD-/WLW-Ballast weglassen.
 */
function tamil_cleanup_head(): void {
	remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
	remove_action( 'wp_print_styles', 'print_emoji_styles' );
	remove_action( 'admin_print_scripts', 'print_emoji_detection_script' );
	remove_action( 'admin_print_styles', 'print_emoji_styles' );
	remove_action( 'wp_head', 'wp_generator' );
	remove_action( 'wp_head', 'rsd_link' );
	remove_action( 'wp_head', 'wlwmanifest_link' );
	remove_action( 'embed_content_meta', 'print_embed_comments_button' ); // Kommentare gibt es nicht
	add_filter( 'the_generator', '__return_empty_string' ); // auch im Feed keine WordPress-Version
}
add_action( 'init', 'tamil_cleanup_head' );

/**
 * Trenner im Seitentitel.
 */
function tamil_title_separator(): string {
	return '|';
}
add_filter( 'document_title_separator', 'tamil_title_separator' );

/**
 * Icons aus dem Theme (weißes „t.“ auf Tamil-Rot, der Farbe des Kopfs), solange kein Website-Icon im Customizer
 * gesetzt ist: SVG, PNG 32 als Rückfall, 180 für iOS, Manifest mit 192 und 512. Die Farbe der Browserleiste
 * (theme-color) ist immer Tamil-Rot wie der Kopf.
 */
function tamil_favicon(): void {
	echo '<meta name="theme-color" content="#B52224">' . "\n";
	if ( has_site_icon() ) {
		return; // WordPress gibt das Website-Icon selbst aus
	}
	$img = TAMIL_THEME_URI . '/assets/img/';
	printf( '<link rel="icon" href="%s" type="image/svg+xml">' . "\n", esc_url( $img . 'favicon.svg' ) );
	printf( '<link rel="icon" href="%s" type="image/png" sizes="32x32">' . "\n", esc_url( $img . 'icon-32.png' ) );
	printf( '<link rel="icon" href="%s" type="image/png" sizes="192x192">' . "\n", esc_url( $img . 'icon-192.png' ) ); // Google zeigt erst Zeichen ab 48 px neben dem Treffer
	printf( '<link rel="apple-touch-icon" href="%s" sizes="180x180">' . "\n", esc_url( $img . 'apple-touch-icon.png' ) );
	printf( '<link rel="manifest" href="%s">' . "\n", esc_url( TAMIL_THEME_URI . '/assets/manifest.webmanifest' ) );
}
add_action( 'wp_head', 'tamil_favicon', 2 );

/**
 * Adressen, die Browser, Handys und Suchmaschinen ohne Hinweis im Quelltext abrufen: /favicon.ico zeigte sonst das Logo
 * von WordPress, /apple-touch-icon.png lief ins Leere. Ein eigenes Website-Icon aus den Einstellungen geht vor.
 */
function tamil_icon_adressen(): void {
	$pfad = (string) wp_parse_url( sanitize_url( wp_unslash( $_SERVER['REQUEST_URI'] ?? '' ) ), PHP_URL_PATH );
	$name = str_starts_with( $pfad, '/' ) ? substr( $pfad, strlen( (string) wp_parse_url( home_url( '/' ), PHP_URL_PATH ) ) ) : '';
	$bild = array(
		'favicon.ico'                      => array( 'icon-32.png', 32 ),
		'apple-touch-icon.png'             => array( 'apple-touch-icon.png', 180 ),
		'apple-touch-icon-precomposed.png' => array( 'apple-touch-icon.png', 180 ),
	)[ $name ] ?? null;
	if ( $bild ) {
		wp_safe_redirect( get_site_icon_url( $bild[1], TAMIL_THEME_URI . '/assets/img/' . $bild[0] ), 301, 'Tamil.de' );
		exit;
	}
}
add_action( 'parse_request', 'tamil_icon_adressen', 1 );

/**
 * Vorschau auf fremden Websites (/artikel/embed/): Zeichen von Tamil.de statt WordPress-Logo.
 *
 * @param string $html Kopfzeile mit Zeichen und Name.
 */
function tamil_embed_zeichen( $html ): string {
	return has_site_icon() ? (string) $html : (string) preg_replace( '#(<img\b[^>]*?)\ssrc="[^"]*"(?:\ssrcset="[^"]*")?#', '$1 src="' . esc_url( TAMIL_THEME_URI . '/assets/img/icon-192.png' ) . '"', (string) $html, 1 );
}
add_filter( 'embed_site_title_html', 'tamil_embed_zeichen' );

/**
 * Anmeldeseite der Redaktion mit Wortmarke statt WordPress-Logo.
 */
function tamil_anmeldung_stil(): void {
	printf(
		'<style>#login h1 a{background:url("%s") center/contain no-repeat;width:190px;height:58px}.login .button-primary{background:#B52224!important;border-color:#B52224!important}.login .button-primary:hover,.login .button-primary:focus{background:#8F1A1C!important;border-color:#8F1A1C!important}</style>' . "\n",
		esc_url( TAMIL_THEME_URI . '/assets/img/wortmarke-2x.webp' )
	);
}
add_action( 'login_head', 'tamil_anmeldung_stil' );
add_filter( 'login_headerurl', static fn(): string => home_url( '/' ) );
add_filter( 'login_headertext', static fn(): string => wp_strip_all_tags( (string) get_bloginfo( 'name' ) ) );
