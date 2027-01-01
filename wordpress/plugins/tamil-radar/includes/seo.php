<?php
/**
 * SEO-Felder setzen: für Rank Math oder Yoast, wenn eines davon aktiv ist, sonst in die eigenen Felder
 * _tamil_seo_title, _tamil_seo_description und _tamil_seo_focus, die das Plugin tamil-site ausgibt.
 */

defined( 'ABSPATH' ) || exit;

function tamil_radar_seo_plugin(): string {
	if ( defined( 'RANK_MATH_VERSION' ) ) {
		return 'rankmath';
	}
	if ( defined( 'WPSEO_VERSION' ) ) {
		return 'yoast';
	}
	return 'none';
}

/**
 * @param int   $post_id Beitrag.
 * @param array $seo     {title?, description?, focus?}.
 * @return string Wohin geschrieben wurde (rankmath|yoast|eigen).
 */
function tamil_radar_write_seo( int $post_id, array $seo ): string {
	$title       = sanitize_text_field( (string) ( $seo['title'] ?? '' ) );
	$description = sanitize_text_field( (string) ( $seo['description'] ?? '' ) );
	$focus       = sanitize_text_field( (string) ( $seo['focus'] ?? '' ) );
	$plugin      = tamil_radar_seo_plugin();
	if ( 'rankmath' === $plugin ) {
		if ( $title ) {
			update_post_meta( $post_id, 'rank_math_title', wp_slash( $title ) );
		}
		if ( $description ) {
			update_post_meta( $post_id, 'rank_math_description', wp_slash( $description ) );
		}
		if ( $focus ) {
			update_post_meta( $post_id, 'rank_math_focus_keyword', wp_slash( $focus ) );
		}
	} elseif ( 'yoast' === $plugin ) {
		if ( $title ) {
			update_post_meta( $post_id, '_yoast_wpseo_title', wp_slash( $title ) );
		}
		if ( $description ) {
			update_post_meta( $post_id, '_yoast_wpseo_metadesc', wp_slash( $description ) );
		}
		if ( $focus ) {
			update_post_meta( $post_id, '_yoast_wpseo_focuskw', wp_slash( $focus ) );
		}
	} else {
		$felder = array(
			'_tamil_seo_title'       => $title,
			'_tamil_seo_description' => $description,
			'_tamil_seo_focus'       => $focus,
		);
		foreach ( $felder as $key => $wert ) {
			if ( $wert ) {
				update_post_meta( $post_id, $key, wp_slash( $wert ) );
			}
		}
		$plugin = 'eigen';
	}
	return $plugin;
}
