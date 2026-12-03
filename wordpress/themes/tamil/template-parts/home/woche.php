<?php
/**
 * „Diese Woche“ (hell, wie jeder andere Abschnitt): „Im Kino“ mit den Filmen, die ab heute laufen, und den Beiträgen
 * zu Filmen mit Spieltag ab heute (tamil_woche_auswahl(): nie ein alter Film); „Termine“ mit den nächsten Terminen.
 * Alles als Karten mit Bild oben im Dreierraster. Fehlt etwas, sagt eine Karte, wo es weitergeht.
 *
 * @var array $args { @type array $woche Ergebnis von tamil_woche_auswahl(). }
 */

defined( 'ABSPATH' ) || exit;

$tamil_woche   = (array) ( $args['woche'] ?? array() );
$tamil_ids     = array_map( 'intval', (array) ( $tamil_woche['bilder'] ?? array() ) );
$tamil_filme   = (array) ( $tamil_woche['filme'] ?? array() );
$tamil_termine = array_map( 'intval', (array) ( $tamil_woche['termine'] ?? array() ) );
$tamil_kino    = tamil_rubrik( 'kino' );
// Keine Löcher: Zahl der Karten je Gruppe (ein Leerzustand zählt als eine). Zusammen höchstens drei: beide Gruppen
// nebeneinander in einer Reihe; sonst jede Gruppe in ihrer eigenen Reihe (eine Karte quer, zwei, drei oder vier Spalten).
$tamil_n_kino = max( 1, count( $tamil_filme ) + count( $tamil_ids ) );
$tamil_n_term = max( 1, count( $tamil_termine ) );
$tamil_reihe  = $tamil_n_kino + $tamil_n_term <= 3;
?>
<section class="abschnitt woche innen<?php echo $tamil_reihe ? ' woche--reihe' : ''; ?>" id="diese-woche" aria-labelledby="t-woche" style="--spalten: <?php echo (int) ( $tamil_n_kino + $tamil_n_term ); ?>">
	<div class="block-kopf">
		<h2 class="block-titel" id="t-woche"><?php esc_html_e( 'Diese Woche', 'tamil' ); ?></h2>
	</div>
	<div class="woche__gruppen">
	<div class="woche__gruppe woche__gruppe--kino" style="--n: <?php echo (int) $tamil_n_kino; ?>">
		<div class="block-kopf block-kopf--klein">
			<h3 class="woche__art" id="t-kino"><?php esc_html_e( 'Im Kino', 'tamil' ); ?></h3>
			<a class="textlink" href="<?php echo esc_url( $tamil_kino['url'] ); ?>"><?php esc_html_e( 'Kino nach Stadt', 'tamil' ); ?></a>
		</div>
		<ul class="raster raster--<?php echo (int) $tamil_n_kino; ?>" aria-labelledby="t-kino">
			<?php
			foreach ( $tamil_filme as $tamil_f ) {
				echo tamil_grafik_kino( $tamil_f, 'h4' ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_kino()
			}
			foreach ( $tamil_ids as $tamil_id ) {
				echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
					$tamil_id,
					array(
						'tag'    => 'li',
						'klasse' => 'woche__beitrag',
						'ebene'  => 'h4',
					)
				);
			}
			if ( ! $tamil_filme && ! $tamil_ids ) {
				echo tamil_grafik_leer( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_leer()
					__( 'Kinoprogramm', 'tamil' ),
					__( 'Für diese Woche kennen wir keine tamilische Vorstellung. Kinostarts, Kritiken und frühere Spielorte stehen in der Rubrik Kino.', 'tamil' ),
					$tamil_kino['url'],
					'kino',
					'h4'
				);
			}
			?>
		</ul>
	</div>
	<div class="woche__gruppe woche__gruppe--termine" style="--n: <?php echo (int) $tamil_n_term; ?>">
		<div class="block-kopf block-kopf--klein">
			<h3 class="woche__art" id="t-termine"><?php esc_html_e( 'Termine', 'tamil' ); ?></h3>
			<a class="textlink" href="<?php echo esc_url( tamil_rubrik( 'events' )['url'] ); ?>"><?php esc_html_e( 'Alle Termine', 'tamil' ); ?></a>
		</div>
		<ul class="raster raster--<?php echo (int) $tamil_n_term; ?>" aria-labelledby="t-termine">
			<?php
			foreach ( $tamil_termine as $tamil_id ) {
				echo tamil_grafik_termin( $tamil_id, 'h4', false ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_termin()
			}
			if ( ! $tamil_termine ) {
				echo tamil_grafik_leer( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_leer()
					__( 'Termin einreichen', 'tamil' ),
					__( 'Gerade steht kein kommender Termin im Kalender. Kennt ihr einen? Schickt ihn der Redaktion, kostenlos für Vereine, Tempel und Schulen.', 'tamil' ),
					tamil_einreichen_url(),
					'events',
					'h4'
				);
			}
			?>
		</ul>
	</div>
	</div>
</section>
