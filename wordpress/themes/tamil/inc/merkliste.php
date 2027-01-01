<?php
/**
 * „Merken“: Leser legen Artikel für später ab und finden sie unter /gemerkt/ wieder, ohne Konto.
 *
 * Die Liste liegt nur im Browser (localStorage „tamil_gemerkt“), nichts davon geht an den Server; darum stehen Titel,
 * Bild und Datum gleich im Knopf. Den Rest macht assets/js/merken.js. Ohne Skript gibt es keinen Knopf.
 * Adresse und Titel der Seite: inc/eigene-seiten.php.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Knopf „Merken“ für einen Beitrag. Der Text wechselt im Skript auf „Gemerkt“.
 */
function tamil_merken_knopf( int $post_id ): string {
	$kat  = tamil_hauptkategorie( $post_id );
	$bild = tamil_bildwahl( $post_id );
	$post = array(
		'u' => (string) get_permalink( $post_id ),
		't' => html_entity_decode( wp_strip_all_tags( get_the_title( $post_id ) ), ENT_QUOTES, 'UTF-8' ),
		'b' => $bild['id'] ? (string) wp_get_attachment_image_url( (int) $bild['id'], 'medium_large' ) : '',
		'r' => $kat ? html_entity_decode( $kat->name, ENT_QUOTES, 'UTF-8' ) : '',
		'd' => (string) get_the_date( 'Y-m-d', $post_id ),
		'm' => (string) get_the_date( 'j. F Y', $post_id ),
	);
	return '<button type="button" class="artikel__teilen artikel__merken" aria-pressed="false" data-merken="' . esc_attr( (string) wp_json_encode( $post ) ) . '" data-liste="' . esc_url( tamil_eigene_url( 'gemerkt' ) ) . '">' . esc_html__( 'Merken', 'tamil' ) . '</button>';
}

tamil_eigene_seite(
	'gemerkt',
	array(
		'titel' => static fn(): string => __( 'Gemerkt', 'tamil' ),
		'text'  => static fn(): string => __( 'Artikel von Tamil.de, die ihr euch für später gemerkt habt.', 'tamil' ),
		'index' => static fn(): bool => false,
	)
);
