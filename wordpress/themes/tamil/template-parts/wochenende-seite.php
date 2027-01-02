<?php
/**
 * „Dieses Wochenende“ (/wochenende/): Freitag, Samstag, Sonntag, je Tag Termine und Kino; Daten: inc/wochenende.php.
 */

defined( 'ABSPATH' ) || exit;

get_header();
$tamil_w      = tamil_wochenende();
$tamil_tage   = $tamil_w['tage'];
$tamil_zeit   = static fn( string $tag, string $form ): string => (string) wp_date( $form, (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() );
$tamil_schon  = array_merge( array(), ...array_values( array_map( static fn( array $t ): array => $t['termine'], $tamil_w['programm'] ) ) );
$tamil_danach = function_exists( 'tamil_site_termine_sicher' ) ? array_diff( array_map( 'intval', tamil_site_termine_sicher( 30 ) ), $tamil_schon ) : array();
if ( $tamil_w['programm'] ) {
	// „Danach“ ist nach Sonntag; was noch vor Freitag stattfindet, steht auf der Seite Events
	$tamil_danach = array_filter( $tamil_danach, static fn( int $id ): bool => substr( (string) get_post_meta( $id, 'event_datum', true ), 0, 10 ) > end( $tamil_tage ) );
}
$tamil_danach   = array_slice( array_values( $tamil_danach ), 0, 3 );
$tamil_ein_tag  = 1 === count( $tamil_tage );
$tamil_zeitraum = $tamil_ein_tag ? $tamil_zeit( $tamil_tage[0], 'l, j. F' ) : sprintf( /* translators: 1: erster Tag, 2: letzter Tag */ __( '%1$s bis %2$s', 'tamil' ), $tamil_zeit( $tamil_tage[0], 'l, j. F' ), $tamil_zeit( end( $tamil_tage ), 'l, j. F' ) );
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Dieses Wochenende', 'tamil' ); ?></h1>
		<p class="seitenkopf__zeile"><?php echo esc_html( $tamil_zeitraum . '. ' . ( $tamil_w['programm'] ? __( 'Was für Tamilen in Deutschland, Österreich und der Schweiz läuft.', 'tamil' ) : __( 'Dafür steht bei uns gerade nichts im Kalender.', 'tamil' ) ) ); ?></p>
		<p class="aktionen">
			<?php if ( $tamil_w['programm'] ) : ?>
				<a class="textlink" href="<?php echo esc_url( tamil_wa_teilen( __( 'Dieses Wochenende auf Tamil.de', 'tamil' ), tamil_eigene_url( 'wochenende' ) ) ); ?>"><?php esc_html_e( 'Per WhatsApp schicken', 'tamil' ); ?></a>
			<?php endif; ?>
			<?php if ( tamil_staedte_da() ) : ?>
				<a class="textlink" href="<?php echo esc_url( tamil_stadt_url() ); ?>"><?php esc_html_e( 'Nach Stadt', 'tamil' ); ?></a>
			<?php endif; ?>
			<a class="textlink" href="<?php echo esc_url( tamil_einreichen_url() ); ?>"><?php esc_html_e( 'Termin einreichen', 'tamil' ); ?></a>
			<?php echo tamil_fest_verweis(); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_fest_verweis() ?>
		</p>
	</header>

	<?php foreach ( $tamil_w['programm'] as $tamil_tag => $tamil_p ) : ?>
		<section class="block" aria-labelledby="<?php echo esc_attr( 'tag-' . $tamil_tag ); ?>">
			<h2 class="block-titel" id="<?php echo esc_attr( 'tag-' . $tamil_tag ); ?>"><time datetime="<?php echo esc_attr( $tamil_tag ); ?>"><?php echo esc_html( $tamil_zeit( $tamil_tag, 'l, j. F' ) ); ?></time></h2>
			<?php if ( $tamil_p['termine'] ) : ?>
				<ul class="termine-raster<?php echo count( $tamil_p['termine'] ) < 2 ? ' termine-raster--eins' : ( 2 === count( $tamil_p['termine'] ) ? ' termine-raster--zwei' : '' ); ?>">
					<?php echo implode( '', array_map( static fn( int $id ): string => tamil_grafik_termin( $id ), $tamil_p['termine'] ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_termin() ?>
				</ul>
			<?php endif; ?>
			<?php if ( $tamil_p['filme'] ) : ?>
				<?php /* translators: %s: Film */ ?>
				<h3 class="kalender__titel"><?php echo esc_html( 1 === count( $tamil_p['filme'] ) ? sprintf( __( 'Im Kino: „%s“', 'tamil' ), $tamil_p['filme'][0]['film'] ) : __( 'Im Kino', 'tamil' ) ); ?></h3>
				<?php tamil_kino_orte_tafel( $tamil_p['filme'], true ); ?>
			<?php endif; ?>
		</section>
	<?php endforeach; ?>

	<?php if ( $tamil_danach ) : ?>
		<section class="block" aria-labelledby="t-danach">
			<h2 class="block-titel" id="t-danach"><?php echo esc_html( $tamil_w['programm'] ? __( 'Danach', 'tamil' ) : __( 'Die nächsten Termine', 'tamil' ) ); ?></h2>
			<ul class="termine-raster<?php echo count( $tamil_danach ) < 2 ? ' termine-raster--eins' : ( 2 === count( $tamil_danach ) ? ' termine-raster--zwei' : '' ); ?>">
				<?php echo implode( '', array_map( static fn( int $id ): string => tamil_grafik_termin( $id ), $tamil_danach ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_termin() ?>
			</ul>
		</section>
	<?php elseif ( ! $tamil_w['programm'] ) : ?>
		<?php get_template_part( 'template-parts/zuletzt' ); ?>
	<?php endif; ?>

	<?php tamil_leaderboard( 'anzeige-zwischen' ); ?>
	<?php echo tamil_kacheln( tamil_kacheln_ohne(), __( 'Rubriken mit Bild', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
<?php
get_footer();
