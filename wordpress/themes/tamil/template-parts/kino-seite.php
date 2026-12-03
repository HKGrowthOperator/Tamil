<?php
/**
 * Rubrik Kino, Seite 1 (Nachrichten-Layout): Seitenkopf; „Im Programm“ nur mit Filmen, die Spieltage ab heute haben,
 * als Karten im Dreierraster (ein einzelner Film quer: Bild links, Angaben rechts); „Nach Stadt“ als Tabelle mit dem
 * Bild des Films in jeder Zeile; „Aus dem Kinojahr“ mit den übrigen Beiträgen im Dreierraster; die übrigen Rubriken
 * als Linkzeile.
 *
 * @var array $args { @type array $rubrik, @type array $filme Ergebnis von tamil_kino_filme(), @type int[] $ids }
 */

defined( 'ABSPATH' ) || exit;

$tamil_rubrik = $args['rubrik'];
$tamil_filme  = $args['filme'];
$tamil_posts  = array_map( 'intval', wp_list_pluck( $tamil_filme, 'post' ) );
$tamil_ids    = array_values( array_diff( array_map( 'intval', $args['ids'] ), $tamil_posts ) );
$tamil_n      = max( 1, count( $tamil_filme ) ); // der Leerzustand zählt als eine Karte
?>
<div class="innen">
	<header class="seitenkopf">
		<h1 class="seitenkopf__titel"><?php echo esc_html( $tamil_rubrik['label'] ); ?></h1>
		<p class="seitenkopf__zeile"><?php echo esc_html( $tamil_rubrik['beschreibung'] ); ?></p>
		<p class="aktionen">
			<?php
			if ( $tamil_filme ) :
				?>
				<a class="textlink" href="#nach-stadt"><?php esc_html_e( 'Meine Stadt finden', 'tamil' ); ?></a><?php endif; ?>
			<a class="textlink" href="<?php echo esc_url( tamil_wa_teilen( __( 'Tamilisches Kino diese Woche', 'tamil' ), $tamil_rubrik['url'] ) ); ?>"><?php esc_html_e( 'Per WhatsApp schicken', 'tamil' ); ?></a>
		</p>
	</header>
</div>

<div class="innen">
	<section class="abschnitt programm" aria-labelledby="t-programm">
		<div class="block-kopf">
			<h2 class="block-titel" id="t-programm"><?php esc_html_e( 'Im Programm', 'tamil' ); ?></h2>
			<p class="meta"><span><?php echo esc_html( $tamil_filme && '' !== $tamil_filme[0]['stand'] ? $tamil_filme[0]['stand'] : __( 'Filme mit laufender Spielzeit', 'tamil' ) ); ?></span></p>
		</div>
		<ul class="raster termine-raster<?php echo 1 === $tamil_n ? ' raster--1' : ( 2 === $tamil_n ? ' raster--2' : '' ); ?>">
			<?php
			foreach ( $tamil_filme as $tamil_i => $tamil_f ) {
				echo tamil_grafik_kino( $tamil_f, 'h3', 0 === $tamil_i ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_kino()
			}
			if ( ! $tamil_filme ) {
				echo tamil_grafik_leer( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_grafik_leer()
					__( 'Kino melden', 'tamil' ),
					__( 'Für diese Woche kennen wir keine tamilische Vorstellung. Kennt ihr eine? Schickt sie der Redaktion.', 'tamil' ),
					tamil_seiten_url( 'kontakt' ),
					'kino'
				);
			}
			?>
		</ul>
		<?php if ( $tamil_filme ) : ?>
			<p class="aktionen"><a class="textlink" href="#nach-stadt"><?php esc_html_e( 'Kinos und Termine nach Stadt', 'tamil' ); ?></a></p>
		<?php endif; ?>
	</section>

	<?php if ( $tamil_filme ) : ?>
		<section class="abschnitt" id="nach-stadt" aria-labelledby="t-nach-stadt">
			<h2 class="block-titel" id="t-nach-stadt"><?php esc_html_e( 'Nach Stadt', 'tamil' ); ?></h2>
			<?php tamil_kino_orte_tafel( $tamil_filme, true ); ?>
			<p class="block__notiz"><?php esc_html_e( 'Aus den Programmen der Kinos, Angaben ohne Gewähr. Fehlt ein Kino? Schreibt der Redaktion.', 'tamil' ); ?></p>
		</section>
	<?php endif; ?>
	<?php tamil_leaderboard( 'anzeige-zwischen' ); ?>

	<?php if ( $tamil_ids ) : ?>
		<section class="abschnitt" aria-labelledby="t-kinojahr">
			<h2 class="block-titel" id="t-kinojahr"><?php esc_html_e( 'Aus dem Kinojahr', 'tamil' ); ?></h2>
			<?php echo tamil_zeilen( $tamil_ids, array( 'rubrik' => false ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen() ?>
		</section>
	<?php endif; ?>
	<?php get_template_part( 'template-parts/pagination' ); ?>

	<?php echo tamil_kacheln( tamil_kacheln_ohne( 'kino' ), __( 'Weitere Rubriken', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
