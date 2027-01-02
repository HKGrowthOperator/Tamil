<?php
/**
 * „Aus dem Archiv“: vier ältere Texte, die die Redaktion dafür ausgewählt hat (Haken im Beitrag), jede Woche ein Stück
 * weiter. So steht Altes als Altes da und nicht wie eine neue Meldung zwischen den Rubriken.
 *
 * Dieselbe Reihe zeigt „Filmkritiken, die besten zuerst“, solange es kaum Rubrikblöcke gibt (tamil_start_auswahl()).
 *
 * @var array $args { @type int[] $ids Beiträge mit Bild, @type string $titel Überschrift, @type string $url Ziel der Überschrift, @type string $anker Kennung. }
 */

defined( 'ABSPATH' ) || exit;

$tamil_anker = 't-' . ( $args['anker'] ?? 'archiv' );
?>
<section class="rubrikblock innen" aria-labelledby="<?php echo esc_attr( $tamil_anker ); ?>">
	<div class="block-kopf">
		<h2 class="block-titel" id="<?php echo esc_attr( $tamil_anker ); ?>">
			<?php
			echo isset( $args['titel'] ) ? '<a href="' . esc_url( $args['url'] ) . '">' . esc_html( $args['titel'] ) . '</a>' : esc_html__( 'Aus dem Archiv', 'tamil' );
			?>
		</h2>
	</div>
	<div class="neben karten karten--reihe">
		<?php
		foreach ( (array) $args['ids'] as $tamil_id ) {
			echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
				(int) $tamil_id,
				array(
					'klasse'   => 'karte',
					'rahmen'   => 'r169',
					'vorspann' => true,
					'dach'     => tamil_meta( (int) $tamil_id, array( 'archiv' => false ) ), // die Reihe hat ihre eigene Überschrift
					'sizes'    => '(min-width: 1024px) 290px, (min-width: 600px) calc(50vw - 36px), 320px',
				)
			);
		}
		?>
	</div>
</section>
