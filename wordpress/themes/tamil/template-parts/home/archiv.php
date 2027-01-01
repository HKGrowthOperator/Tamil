<?php
/**
 * „Aus dem Archiv“: vier ältere Texte, die die Redaktion dafür ausgewählt hat (Haken im Beitrag), jede Woche ein Stück
 * weiter. So steht Altes als Altes da und nicht wie eine neue Meldung zwischen den Rubriken.
 *
 * @var array $args { @type int[] $ids Beiträge mit Bild. }
 */

defined( 'ABSPATH' ) || exit;
?>
<section class="rubrikblock innen" aria-labelledby="t-archiv">
	<div class="block-kopf"><h2 class="block-titel" id="t-archiv"><?php esc_html_e( 'Aus dem Archiv', 'tamil' ); ?></h2></div>
	<div class="neben karten karten--reihe">
		<?php
		foreach ( (array) $args['ids'] as $tamil_id ) {
			echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
				(int) $tamil_id,
				array(
					'klasse'   => 'karte',
					'rahmen'   => 'r169',
					'vorspann' => true,
					'sizes'    => '(min-width: 1024px) 290px, (min-width: 600px) calc(50vw - 36px), 320px',
				)
			);
		}
		?>
	</div>
</section>
