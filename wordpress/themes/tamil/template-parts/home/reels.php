<?php
/**
 * Startseite: wischbare Reihe mit den neuesten Reels. Bei weniger als vier Reels stehen die neuesten
 * Einträge beider Arten da (Überschrift „Instagram“), damit die Reihe nicht fast leer ist. Ohne Inhalte nichts.
 */

defined( 'ABSPATH' ) || exit;

if ( ! function_exists( 'tamil_ig_da' ) || ! tamil_ig_da() ) {
	return;
}
$tamil_nur_reels = tamil_site_ig_anzahl()['reel'] >= 4;
$tamil_ids       = tamil_site_ig_ids( $tamil_nur_reels ? 'reel' : '', 8 );
?>
<section class="innen reels" aria-labelledby="t-reels">
	<div class="block-kopf">
		<h2 class="block-titel" id="t-reels"><a href="<?php echo esc_url( (string) get_post_type_archive_link( 'tamil_ig' ) ); ?>"><?php echo esc_html( $tamil_nur_reels ? __( 'Reels', 'tamil' ) : __( 'Instagram', 'tamil' ) ); ?></a></h2>
		<a class="textlink" href="<?php echo esc_url( (string) get_post_type_archive_link( 'tamil_ig' ) ); ?>"><?php echo esc_html( $tamil_nur_reels ? __( 'Alle Reels', 'tamil' ) : __( 'Alle ansehen', 'tamil' ) ); ?></a>
	</div>
	<div class="karten--reihe reels__reihe">
		<?php
		foreach ( $tamil_ids as $tamil_id ) {
			echo tamil_ig_karte( $tamil_id, array( 'ebene' => 'h3' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_ig_karte()
		}
		?>
	</div>
</section>
