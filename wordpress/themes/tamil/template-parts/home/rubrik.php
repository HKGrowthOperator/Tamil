<?php
/**
 * Rubrikblock der Startseite: Abschnittstitel als Link zur Rubrik, darunter die Beiträge in einer von drei Bauarten.
 *
 * - „raster“: Karten mit Bild oben in drei Spalten, nur volle Reihen (sechs oder drei; unter drei, was da ist).
 * - „gross“: links ein großes Bild mit Datum und großem Titel darunter (nie im Bild), rechts kleine Bildzeilen,
 *   zusammen so hoch wie die große Karte (Bild und Textblock): bis vier in einer Spalte, ab sechs in zwei Spalten zu je drei oder vier.
 * - „text“: reine Textspalten (vier nebeneinander), ohne Bild, mit kurzem Vorspann.
 *
 * Das Rubrik-Schild entfällt hier: Der Abschnittstitel nennt die Rubrik.
 *
 * @var array $args { @type string $slug Rubrik, @type int[] $ids Beiträge mit Bild, @type string $bau Bauart. }
 */

defined( 'ABSPATH' ) || exit;

$tamil_rubrik = tamil_rubrik( (string) $args['slug'] );
$tamil_id_t   = 't-rubrik-' . sanitize_html_class( (string) $args['slug'] );
$tamil_ids    = array_values( array_map( 'intval', (array) $args['ids'] ) );
$tamil_bau    = (string) ( $args['bau'] ?? 'raster' );
if ( 'gross' === $tamil_bau && count( $tamil_ids ) < 3 ) {
	$tamil_bau = 'raster';
}
?>
<section class="abschnitt rubrikblock innen" aria-labelledby="<?php echo esc_attr( $tamil_id_t ); ?>">
	<div class="block-kopf">
		<h2 class="block-titel" id="<?php echo esc_attr( $tamil_id_t ); ?>"><a href="<?php echo esc_url( $tamil_rubrik['url'] ); ?>"><?php echo esc_html( $tamil_rubrik['label'] ); ?></a></h2>
		<a class="textlink" href="<?php echo esc_url( $tamil_rubrik['url'] ); ?>"><?php esc_html_e( 'Alle Beiträge', 'tamil' ); ?><span class="nur-vorlesen"> <?php echo esc_html( $tamil_rubrik['label'] ); ?></span></a>
	</div>
	<?php if ( 'gross' === $tamil_bau ) : ?>
		<?php
		$tamil_minis = array_slice( $tamil_ids, 1 );
		$tamil_n     = count( $tamil_minis );
		// volle Spalten: 8 oder 6 in zwei Spalten, sonst höchstens vier in einer
		$tamil_n     = $tamil_n >= 8 ? 8 : ( $tamil_n >= 6 ? 6 : min( 4, $tamil_n ) );
		$tamil_minis = array_slice( $tamil_minis, 0, $tamil_n );
		$tamil_sp    = $tamil_n >= 6 ? 2 : 1;
		?>
		<div class="gross gross--spalten-<?php echo (int) $tamil_sp; ?>" style="--zeilen: <?php echo (int) ceil( $tamil_n / $tamil_sp ); ?>">
			<?php
			echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
				$tamil_ids[0],
				array(
					'art'    => 'gross',
					'rubrik' => false,
				)
			);
			?>
			<ul class="minis gross__minis">
				<?php
				foreach ( $tamil_minis as $tamil_id ) {
					echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
						$tamil_id,
						array(
							'art'   => 'mini',
							'tag'   => 'li',
							'sizes' => '160px',
						)
					);
				}
				?>
			</ul>
		</div>
	<?php elseif ( 'text' === $tamil_bau ) : ?>
		<ul class="textspalten textspalten--breit">
			<?php
			foreach ( array_slice( $tamil_ids, 0, 4 ) as $tamil_id ) {
				echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
					$tamil_id,
					array(
						'art'      => 'text',
						'tag'      => 'li',
						'rubrik'   => false,
						'vorspann' => 'kurz',
					)
				);
			}
			?>
		</ul>
	<?php else : ?>
		<ul class="raster">
			<?php
			$tamil_ids = count( $tamil_ids ) >= 3 ? array_slice( $tamil_ids, 0, count( $tamil_ids ) - count( $tamil_ids ) % 3 ) : $tamil_ids;
			foreach ( $tamil_ids as $tamil_id ) {
				echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
					$tamil_id,
					array(
						'tag'    => 'li',
						'rubrik' => false,
					)
				);
			}
			?>
		</ul>
	<?php endif; ?>
</section>
