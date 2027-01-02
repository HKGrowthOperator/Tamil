<?php
/**
 * Wer einen Text geschrieben hat und zu welcher Reihe er gehört. Beides trägt die Redaktion ein; ohne Eintrag bleibt es
 * bei der Redaktion (includes/autoren.php: nie der Benutzer, unter dem ein Beitrag angelegt ist).
 */

defined( 'ABSPATH' ) || exit;

/**
 * Name aus dem Feld „Text von“, leer ohne Eintrag.
 */
function tamil_site_text_von( int $post_id ): string {
	return trim( (string) get_post_meta( $post_id, 'text_von', true ) );
}

/**
 * Autor für Google: die Person aus dem Feld, sonst die Redaktion.
 *
 * @return array<string,string>
 */
function tamil_site_autor_schema( int $post_id ): array {
	$name = tamil_site_text_von( $post_id );
	return '' !== $name
		? array(
			'@type' => 'Person',
			'name'  => $name,
		)
		: array(
			'@type' => 'Organization',
			'name'  => tamil_site_seo_autor_name(),
			'url'   => home_url( '/' ),
		);
}

/**
 * Veröffentlichte Beiträge mit demselben Wert in einem Feld.
 *
 * @return int[] Älteste zuerst.
 */
function tamil_site_gleiches_feld( string $feld, string $wert ): array {
	return '' === $wert ? array() : array_map(
		'intval',
		get_posts(
			array(
				'numberposts' => 30,
				'fields'      => 'ids',
				'orderby'     => 'date',
				'order'       => 'ASC',
				'meta_key'    => $feld, // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- eine Abfrage je Artikel, nur mit Eintrag
				'meta_value'  => $wert, // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value -- wie oben
			)
		)
	);
}

/**
 * Die Reihe eines Beitrags, ab zwei Teilen.
 *
 * @return array{name:string,teile:int[]}|null
 */
function tamil_site_reihe( int $post_id ): ?array {
	$name  = trim( (string) get_post_meta( $post_id, 'reihe', true ) );
	$teile = tamil_site_gleiches_feld( 'reihe', $name );
	return count( $teile ) > 1 ? array(
		'name'  => $name,
		'teile' => $teile,
	) : null;
}

/**
 * Was zuerst unter „Weiterlesen“ steht: die anderen Teile der Reihe, dann Texte derselben Person.
 *
 * @return int[]
 */
function tamil_site_verwandte( int $post_id ): array {
	$ids = array_merge(
		tamil_site_gleiches_feld( 'reihe', trim( (string) get_post_meta( $post_id, 'reihe', true ) ) ),
		array_reverse( tamil_site_gleiches_feld( 'text_von', tamil_site_text_von( $post_id ) ) )
	);
	return array_values( array_diff( array_unique( $ids ), array( $post_id ) ) );
}

/**
 * Feed: der Name aus dem Feld statt der Redaktion.
 *
 * @param string $name Name im Feed.
 */
function tamil_site_text_von_im_feed( $name ): string {
	$von = is_feed() ? tamil_site_text_von( (int) get_the_ID() ) : '';
	return '' !== $von ? $von : (string) $name;
}
add_filter( 'the_author', 'tamil_site_text_von_im_feed', 20 );
