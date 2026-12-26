<?php
/**
 * Rubrikblock der Startseite in zwei Formen, die sich abwechseln (Theme 4.1.0), damit nicht jeder Block gleich aussieht:
 * Form A  ein großes Bild links, die übrigen Beiträge als Liste kleiner Bildkarten rechts daneben (gebaut wie die
 *         Küche; am Handy untereinander).
 * Form B  drei Bildkarten nebeneinander mit Vorspann darunter (am Handy eine wischbare Reihe).
 * Blocktitel als Link zur Rubrik; Titel im Bild und Punktbogen wie überall.
 *
 * @var array $args { @type string $slug Rubrik, @type int[] $ids Beiträge mit Bild, @type string $form „a“ oder „b“. }
 */

defined( 'ABSPATH' ) || exit;

$tamil_rubrik = tamil_rubrik( (string) $args['slug'] );
$tamil_id_t   = 't-rubrik-' . sanitize_html_class( (string) $args['slug'] );
?>
<section class="rubrikblock rubrikblock--<?php echo 'a' === ( $args['form'] ?? 'b' ) ? 'a' : 'b'; ?> innen" aria-labelledby="<?php echo esc_attr( $tamil_id_t ); ?>">
	<div class="block-kopf">
		<h2 class="block-titel" id="<?php echo esc_attr( $tamil_id_t ); ?>"><a href="<?php echo esc_url( $tamil_rubrik['url'] ); ?>"><?php echo esc_html( $tamil_rubrik['label'] ); ?></a></h2>
	</div>
	<?php if ( 'a' === ( $args['form'] ?? 'b' ) ) : ?>
		<?php $tamil_ids = array_slice( array_map( 'intval', (array) $args['ids'] ), 0, 4 ); ?>
		<div class="kueche__raster rubrikblock__buehne kueche__raster--<?php echo (int) count( $tamil_ids ); ?>">
			<?php
			foreach ( $tamil_ids as $tamil_i => $tamil_id ) {
				echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
					$tamil_id,
					0 === $tamil_i ? array(
						'klasse' => 'kachel kachel--gross',
						'rahmen' => 'r169',
						'rubrik' => false,
						'sizes'  => '(min-width: 1024px) 800px, (min-width: 600px) calc(66vw - 32px), calc(100vw - 32px)',
					) : array(
						'klasse' => 'kachel kachel--klein',
						'rahmen' => 'r83',
						'rubrik' => false,
						'sizes'  => '(min-width: 1024px) 380px, (min-width: 600px) 33vw, calc(100vw - 32px)',
					)
				);
			}
			?>
		</div>
	<?php else : ?>
	<div class="neben karten karten--reihe karten--drei">
		<?php
		foreach ( array_slice( (array) $args['ids'], 0, 3 ) as $tamil_id ) {
			echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
				(int) $tamil_id,
				array(
					'klasse'   => 'karte',
					'rahmen'   => 'r169',
					'rubrik'   => false,
					'vorspann' => true,
					'sizes'    => '(min-width: 1024px) 390px, (min-width: 600px) calc(33vw - 24px), 320px',
				)
			);
		}
		?>
	</div>
	<?php endif; ?>
</section>
