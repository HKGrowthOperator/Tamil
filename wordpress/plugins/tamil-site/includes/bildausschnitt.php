<?php
/**
 * Bildausschnitt: Die Website schneidet Bilder je nach Karte zu (16:9, Hochformat, breit). Damit dabei kein Kopf
 * abgeschnitten wird, merkt sich jedes Bild der Mediathek den Punkt, der immer zu sehen sein soll. Gewählt wird er im
 * Editor mit einem Klick ins Beitragsbild; die Datei selbst bleibt, wie sie ist.
 */

defined( 'ABSPATH' ) || exit;

/** Feld am Bild: „links oben“ in Prozent, zum Beispiel „50 20“. */
define( 'TAMIL_SITE_FOKUS', 'tamil_fokus' );

/**
 * @param mixed $wert Rohwert.
 * @return string „x y“ (je 0 bis 100) oder leer.
 */
function tamil_site_fokus_saeubern( $wert ): string {
	return preg_match( '/^(\d{1,3}) (\d{1,3})$/', trim( is_scalar( $wert ) ? (string) $wert : '' ), $m ) ? min( 100, (int) $m[1] ) . ' ' . min( 100, (int) $m[2] ) : '';
}

function tamil_site_fokus_anmelden(): void {
	register_post_meta(
		'attachment',
		TAMIL_SITE_FOKUS,
		array(
			'type'              => 'string',
			'single'            => true,
			'default'           => '',
			'show_in_rest'      => true,
			'sanitize_callback' => 'tamil_site_fokus_saeubern',
			'auth_callback'     => static fn( $erlaubt, $feld, $id ): bool => current_user_can( 'edit_post', (int) $id ),
		)
	);
}
add_action( 'init', 'tamil_site_fokus_anmelden' );

/**
 * Gewählten Punkt an jedes Bild schreiben, das die Website aus der Mediathek zeigt.
 *
 * @param array<string,string> $attr Attribute.
 * @param WP_Post              $bild Bild.
 * @return array<string,string>
 */
function tamil_site_fokus_attribut( $attr, $bild ): array {
	$attr  = (array) $attr;
	$fokus = is_admin() ? '' : tamil_site_fokus_saeubern( get_post_meta( (int) $bild->ID, TAMIL_SITE_FOKUS, true ) );
	if ( '' !== $fokus ) {
		$stil          = rtrim( (string) ( $attr['style'] ?? '' ), '; ' );
		$attr['style'] = ( '' !== $stil ? $stil . '; ' : '' ) . 'object-position: ' . str_replace( ' ', '% ', $fokus ) . '%';
	}
	return $attr;
}
add_filter( 'wp_get_attachment_image_attributes', 'tamil_site_fokus_attribut', 30, 2 );
