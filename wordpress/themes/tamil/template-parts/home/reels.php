<?php
/**
 * Startseite: wischbare Reihe mit den neuesten Reels (gibt es keine, den neuesten Beiträgen). Ohne Inhalte nichts.
 */

defined( 'ABSPATH' ) || exit;

if ( ! function_exists( 'tamil_ig_da' ) || ! tamil_ig_da() ) {
	return;
}
$tamil_ids = tamil_site_ig_ids( tamil_site_ig_anzahl()['reel'] ? 'reel' : '', 8 );
?>
<section class="innen reels" aria-labelledby="t-reels">
	<div class="block-kopf">
		<h2 class="block-titel" id="t-reels"><a href="<?php echo esc_url( (string) get_post_type_archive_link( 'tamil_ig' ) ); ?>"><?php esc_html_e( 'Reels', 'tamil' ); ?></a></h2>
		<a class="textlink" href="<?php echo esc_url( (string) get_post_type_archive_link( 'tamil_ig' ) ); ?>"><?php esc_html_e( 'Alle Reels', 'tamil' ); ?></a>
	</div>
	<div class="karten--reihe reels__reihe">
		<?php
		foreach ( $tamil_ids as $tamil_id ) {
			echo tamil_ig_karte( $tamil_id, array( 'ebene' => 'h3' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_ig_karte()
		}
		?>
	</div>
</section>
