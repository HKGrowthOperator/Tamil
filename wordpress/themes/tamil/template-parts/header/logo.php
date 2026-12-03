<?php
/**
 * Logo: Custom Logo aus dem Customizer, sonst die Wortmarke „tamil.de“ des Themes (Luis, 3.12.2026: „Den unteren
 * Teil können wir wegtun, also dass nur noch tamil.de drauf steht.“). Das ist das Logo vom 20.11.2026, nur auf die
 * Wortmarke beschnitten (design/inhalte/logo-wortmarke.png, 1920 × 519; verkleinert mit
 * design/inhalte/wortmarke_bauen.py): WebP 1x und 2x mit durchsichtigem Grund. Breite und Höhe stehen am Bild, damit
 * beim Laden nichts springt. Alternativtext „tamil.de“.
 *
 * @var array $args { @type string $class CSS-Klasse des Links. }
 */

defined( 'ABSPATH' ) || exit;

$tamil_klasse = $args['class'] ?? 'kopf__logo';
$tamil_logo   = (int) get_theme_mod( 'custom_logo' );
?>
<a class="<?php echo esc_attr( $tamil_klasse ); ?>" href="<?php echo esc_url( home_url( '/' ) ); ?>" rel="home">
	<?php
	if ( $tamil_logo ) {
		echo wp_get_attachment_image( $tamil_logo, 'medium', false, array( 'alt' => 'tamil.de' ) );
	} else {
		$tamil_mass = wp_getimagesize( TAMIL_THEME_DIR . '/assets/img/wortmarke.webp' );
		printf(
			'<img src="%1$s" srcset="%1$s 1x, %2$s 2x" width="%3$d" height="%4$d" alt="tamil.de">',
			esc_url( TAMIL_THEME_URI . '/assets/img/wortmarke.webp' ),
			esc_url( TAMIL_THEME_URI . '/assets/img/wortmarke-2x.webp' ),
			(int) ( $tamil_mass[0] ?? 252 ),
			(int) ( $tamil_mass[1] ?? 68 )
		);
	}
	?>
</a>
