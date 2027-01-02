<?php
/**
 * „Tamilische Feste“ (/feste/): die nächsten Feste mit Tag und einem Satz, darunter, was bei uns dazu steht; Daten:
 * inc/feste.php.
 */

defined( 'ABSPATH' ) || exit;

get_header();
$tamil_feste     = tamil_feste();
$tamil_zeit      = static fn( string $tag, string $form ): string => (string) wp_date( $form, (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() );
$tamil_beitraege = $tamil_feste ? tamil_site_fest_beitraege( array_unique( array_merge( ...array_values( array_column( $tamil_feste, 'worte' ) ) ) ) ) : array();
$tamil_jahr      = '';
// Zu jedem Fest unser neuester Beitrag, einmal je Fest; was hier steht, steht unter „Bei uns dazu“ nicht noch einmal
$tamil_links = array();
foreach ( $tamil_feste as $tamil_tag => $tamil_f ) {
	$tamil_frei = array_diff( tamil_site_fest_beitraege( $tamil_f['worte'] ), $tamil_links );
	if ( $tamil_frei && ! in_array( $tamil_f['name'], array_column( array_intersect_key( $tamil_feste, $tamil_links ), 'name' ), true ) ) {
		$tamil_links[ $tamil_tag ] = (int) reset( $tamil_frei );
	}
}
$tamil_beitraege = array_values( array_diff( $tamil_beitraege, $tamil_links ) );
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Tamilische Feste', 'tamil' ); ?></h1>
		<p class="seitenkopf__zeile"><?php echo esc_html( $tamil_feste ? __( 'Die Tage folgen dem Kalender in Tamil Nadu. Tempel und Vereine hier feiern manchmal an einem anderen Tag.', 'tamil' ) : __( 'Die nächsten Tage tragen wir bald ein.', 'tamil' ) ); ?></p>
		<p class="aktionen">
			<?php if ( $tamil_feste ) : ?>
				<a class="textlink" href="<?php echo esc_url( (string) preg_replace( '#^https?:#', 'webcal:', home_url( '/feste.ics' ) ), array( 'webcal' ) ); ?>"><?php esc_html_e( 'In den eigenen Kalender', 'tamil' ); ?></a>
				<a class="textlink" href="<?php echo esc_url( tamil_wa_teilen( __( 'Tamilische Feste auf Tamil.de', 'tamil' ), tamil_eigene_url( 'feste' ) ) ); ?>"><?php esc_html_e( 'Per WhatsApp schicken', 'tamil' ); ?></a>
			<?php endif; ?>
			<a class="textlink" href="<?php echo esc_url( tamil_rubrik( 'events' )['url'] ); ?>"><?php esc_html_e( 'Alle Events', 'tamil' ); ?></a>
			<a class="textlink" href="<?php echo esc_url( tamil_einreichen_url() ); ?>"><?php esc_html_e( 'Euer Fest eintragen', 'tamil' ); ?></a>
		</p>
	</header>

	<?php foreach ( $tamil_feste as $tamil_tag => $tamil_f ) : ?>
		<?php if ( substr( $tamil_tag, 0, 4 ) !== $tamil_jahr ) : ?>
			<?php echo '' !== $tamil_jahr ? '</ul></section>' : ''; ?>
			<?php $tamil_jahr = substr( $tamil_tag, 0, 4 ); ?>
			<section class="block" aria-labelledby="feste-<?php echo esc_attr( $tamil_jahr ); ?>">
				<h2 class="block-titel" id="feste-<?php echo esc_attr( $tamil_jahr ); ?>"><?php echo esc_html( $tamil_jahr ); ?></h2>
				<ul class="feste">
		<?php endif; ?>
		<?php $tamil_bald = tamil_fest_bald( $tamil_tag ); ?>
		<li class="fest">
			<p class="fest__tag"><time datetime="<?php echo esc_attr( $tamil_tag ); ?>"><strong><?php echo esc_html( $tamil_zeit( $tamil_tag, 'j. F' ) ); ?></strong> <?php echo esc_html( $tamil_zeit( $tamil_tag, 'l' ) . ( '' !== $tamil_bald ? ', ' . $tamil_bald : '' ) ); ?></time></p>
			<div>
				<h3 class="fest__name"><?php echo esc_html( $tamil_f['name'] ); ?></h3>
				<?php if ( '' !== $tamil_f['text'] ) : ?>
					<p><?php echo esc_html( $tamil_f['text'] ); ?></p>
				<?php endif; ?>
				<?php if ( isset( $tamil_links[ $tamil_tag ] ) ) : ?>
					<p><a class="textlink" href="<?php echo esc_url( get_permalink( $tamil_links[ $tamil_tag ] ) ); ?>"><?php echo esc_html( get_the_title( $tamil_links[ $tamil_tag ] ) ); ?></a></p>
				<?php endif; ?>
			</div>
		</li>
	<?php endforeach; ?>
	<?php echo $tamil_feste ? '</ul></section>' : ''; ?>

	<?php if ( $tamil_beitraege ) : ?>
		<section class="block feste-dazu" aria-labelledby="t-dazu">
			<h2 class="block-titel" id="t-dazu"><?php esc_html_e( 'Bei uns dazu', 'tamil' ); ?></h2>
			<?php echo tamil_zeilen( array_slice( $tamil_beitraege, 0, 6 ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen() ?>
		</section>
	<?php endif; ?>
	<?php
	if ( count( $tamil_beitraege ) + count( $tamil_links ) < 3 ) {
		get_template_part(
			'template-parts/zuletzt',
			null,
			array(
				'ohne' => array_merge( $tamil_beitraege, array_values( $tamil_links ) ),
				'zahl' => 3,
			)
		);
	}
	tamil_leaderboard( 'anzeige-zwischen' );
	?>
</div>
<?php
get_footer();
