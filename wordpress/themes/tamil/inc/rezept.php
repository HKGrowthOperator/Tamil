<?php
/**
 * Rezepte zum Mitkochen: Die Liste unter „Zutaten“ bekommt Kästchen zum Abhaken, bei „für 4 Personen“ lassen sich die
 * Mengen umrechnen, und der Bildschirm bleibt auf Wunsch an (assets/js/rezept.js). Gilt für die Vorlage „Rezept“ und
 * für Beiträge, in denen nur die Überschriften stehen. Ohne Skript bleibt es eine gewöhnliche Liste.
 *
 * @package Tamil
 */

defined( 'ABSPATH' ) || exit;

/**
 * Ist das ein Beitrag mit Rezept?
 */
function tamil_ist_rezept( int $post_id ): bool {
	return function_exists( 'tamil_site_ist_rezept' ) && tamil_site_ist_rezept( $post_id );
}

/** Die Liste unter der Überschrift „Zutaten“. */
const TAMIL_REZEPT_ZUTATEN = '/<(h[2-4]|p)\b[^>]*>(?:\s|<(?:strong|b|br)\b[^>]*>)*Zutaten\b[^<]{0,40}(?:\s|<\/(?:strong|b)>|<br\b[^>]*>)*<\/\1>\s*<ul\b([^>]*)>/iu';

/**
 * Hat der Beitrag eine Zutatenliste, zu der „Zum Rezept“ springen kann?
 */
function tamil_rezept_ziel( int $post_id ): bool {
	return tamil_ist_rezept( $post_id ) && preg_match( TAMIL_REZEPT_ZUTATEN, wpautop( (string) preg_replace( '/<!--.*?-->\s*/s', '', (string) get_post_field( 'post_content', $post_id ) ) ) );
}

/**
 * Kennzeichnet die Zutatenlisten im Text und merkt an der Liste, für wie viele Personen sie gilt. Die Zahl steht in der
 * Überschrift oder kurz davor („Kothu Rotti für 4 Personen“); steht keine da, wird nichts umgerechnet.
 *
 * @param string $inhalt Inhalt des Beitrags.
 */
function tamil_rezept_listen( string $inhalt ): string {
	if ( ! is_singular( 'post' ) || ! in_the_loop() || ! tamil_ist_rezept( (int) get_the_ID() ) ) {
		return $inhalt;
	}
	$stelle = 0; // bis hierher gehört der Text zum Rezept davor
	while ( preg_match( TAMIL_REZEPT_ZUTATEN, $inhalt, $m, PREG_OFFSET_CAPTURE, $stelle ) ) {
		$anfang = $m[0][1];
		$davor  = wp_strip_all_tags( substr( $inhalt, $stelle, $anfang - $stelle ) . ' ' . $m[0][0] );
		$menge  = preg_match_all( '/\bfür\s+(?:etwa\s+|ca\.\s*)?(\d{1,2})\s+(Personen|Portionen)\b/iu', $davor, $z ) ? (int) end( $z[1] ) : 0;
		$attr   = str_contains( $m[2][0], 'rezept-zutaten' ) ? $m[2][0] : ( preg_match( '/\bclass="/', $m[2][0] ) ? str_replace( 'class="', 'class="rezept-zutaten ', $m[2][0] ) : $m[2][0] . ' class="rezept-zutaten"' );
		if ( $menge ) {
			$attr .= sprintf( ' data-menge="%d" data-einheit="%s"', $menge, esc_attr( ucfirst( strtolower( end( $z[2] ) ) ) ) );
		}
		if ( ! str_contains( $inhalt, 'id="rezept"' ) && ! preg_match( '/\bid=/', $attr ) ) {
			$attr .= ' id="rezept"'; // Ziel von „Zum Rezept“ unter dem Vorspann
		}
		$neu    = '<ul' . $attr . '>';
		$ab     = (int) strrpos( $m[0][0], '<ul' ) + $anfang;
		$inhalt = substr( $inhalt, 0, $ab ) . $neu . substr( $inhalt, $anfang + strlen( $m[0][0] ) );
		$stelle = $ab + strlen( $neu );
	}
	return $inhalt;
}
add_filter( 'the_content', 'tamil_rezept_listen', 13 );
