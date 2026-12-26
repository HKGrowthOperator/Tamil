<?php
/**
 * Logo: Custom Logo aus dem Customizer, sonst die Wortmarke „tamil.de“ des Themes (Luis, 3.12.2026: nur noch die
 * Wortmarke). Quelle design/inhalte/logo-wortmarke.png (1920 × 519), seit 4.1.0 umgefärbt mit
 * design/inhalte/wortmarke_bauen.py (Luis, 8.12.2026): in Tamil-Rot mit grauem „.de“ für weiße Flächen und ganz in
 * Weiß für den roten Kopf. WebP 1x und 2x mit durchsichtigem Grund. Breite und Höhe stehen am Bild, damit beim Laden
 * nichts springt. Alternativtext „tamil.de“.
 *
 * @var array $args { @type string $class CSS-Klasse des Links, @type bool $weiss weiße Fassung (auf Rot oder Schwarz). }
 */

defined( 'ABSPATH' ) || exit;

$tamil_klasse = $args['class'] ?? 'kopf__logo';
$tamil_logo   = (int) get_theme_mod( 'custom_logo' );
$tamil_datei  = empty( $args['weiss'] ) ? 'wortmarke' : 'wortmarke-weiss';
?>
<a class="<?php echo esc_attr( $tamil_klasse ); ?>" href="<?php echo esc_url( home_url( '/' ) ); ?>" rel="home">
	<?php
	if ( $tamil_logo ) {
		echo wp_get_attachment_image( $tamil_logo, 'medium', false, array( 'alt' => 'tamil.de' ) );
	} else {
		$tamil_mass = wp_getimagesize( TAMIL_THEME_DIR . '/assets/img/' . $tamil_datei . '.webp' );
		printf(
			'<img src="%1$s" srcset="%1$s 1x, %2$s 2x" width="%3$d" height="%4$d" alt="tamil.de">',
			esc_url( TAMIL_THEME_URI . '/assets/img/' . $tamil_datei . '.webp' ),
			esc_url( TAMIL_THEME_URI . '/assets/img/' . $tamil_datei . '-2x.webp' ),
			(int) ( $tamil_mass[0] ?? 252 ),
			(int) ( $tamil_mass[1] ?? 68 )
		);
	}
	?>
</a>
