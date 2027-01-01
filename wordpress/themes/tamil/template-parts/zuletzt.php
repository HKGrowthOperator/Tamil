<?php
/**
 * „Zuletzt bei tamil.de“: die neuesten Beiträge als Bildkarten, auf der Fehlerseite und unter kurzen Listen (Suche ohne
 * oder mit wenigen Treffern, Schlagwort mit ein, zwei Beiträgen), damit dort niemand vor einer leeren Seite steht.
 *
 * @var array $args { @type int[] $ohne Beiträge, die auf der Seite schon stehen. @type int $zahl Anzahl, sonst sechs. }
 */

defined( 'ABSPATH' ) || exit;

$tamil_neu = tamil_ids(
	array(
		'posts_per_page' => (int) ( $args['zahl'] ?? 6 ),
		'post__not_in'   => array_map( 'intval', (array) ( $args['ohne'] ?? array() ) ), // phpcs:ignore WordPressVIPMinimum.Performance.WPQueryParams.PostNotIn_post__not_in -- höchstens drei
	)
);
if ( ! $tamil_neu ) {
	return;
}
?>
<section class="block" aria-labelledby="neu-titel">
	<div class="block-kopf">
		<h2 class="block-titel" id="neu-titel"><?php esc_html_e( 'Zuletzt bei tamil.de', 'tamil' ); ?></h2>
		<a class="textlink" href="<?php echo esc_url( home_url( '/' ) ); ?>"><?php esc_html_e( 'Zur Startseite', 'tamil' ); ?></a>
	</div>
	<?php echo tamil_zeilen( $tamil_neu ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen() ?>
</section>
