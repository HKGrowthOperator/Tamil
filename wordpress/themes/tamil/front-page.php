<?php
/**
 * Startseite klar2, Fassung 4.1 (Luis, 8.12.2026: eigenes Magazin-Raster):
 * 1. Hero über die ganze Breite mit schwarzem Textband (template-parts/home/hero.php).
 * 2. Top-Meldungen als ungleiches Raster: ein großes Feld, zwei mittlere, rechts die nummerierte Liste „Neueste“
 *    ohne Bilder; darunter „Weitere Meldungen“ als Reihe und die Rubrikkacheln. Was im Hero steht, kommt hier nicht
 *    noch einmal.
 * 3. Werbeplatz 01, „Diese Woche“ als schwarzes Band (Kino und Termine), „Küche“, Werbeplatz Billboard.
 * 4. Rubrikblöcke in zwei Formen im Wechsel (template-parts/home/rubrik.php).
 * Jeder Beitrag mit Bild steht als Bildkarte mit Dachzeile und Titel im Foto (20.11.2026); Ausnahmen sind der Hero
 * (Text unter dem Bild) und die nummerierte Liste. Auswahl aus tamil_start_auswahl() (inc/queries.php).
 */

defined( 'ABSPATH' ) || exit;

get_header();

$tamil_a = tamil_start_auswahl();
// Beiträge der Startseite vermerken (ohne Rubrikkacheln), damit geliehene Filmbilder ihrem Besitzer ausweichen (CODE-06)
$tamil_ohne = $tamil_a;
unset( $tamil_ohne['kacheln'] );
$tamil_alle = array();
array_walk_recursive(
	$tamil_ohne,
	static function ( $wert, $schluessel ) use ( &$tamil_alle ) {
		// Beitrags-IDs stehen in Listen (Zahl als Schlüssel) oder unter „lead“ bzw. „post“, nicht unter Zählern wie „kinos“
		if ( is_int( $wert ) && $wert > 0 && ( is_int( $schluessel ) || in_array( $schluessel, array( 'lead', 'post' ), true ) ) ) {
			$tamil_alle[] = $wert;
		}
	}
);
tamil_seite_beitraege( $tamil_alle );
tamil_cache_fuellen( $tamil_alle ); // die Auswahl kommt aus dem Zwischenspeicher, die Beiträge selbst in einem Zug

// Startseiten-Proben (inc/proben.php): nur mit dem Schalter im Customizer und ?probe=cover|news|community|ausgabe. Ohne
// Probe bleibt diese Vorlage, wie sie ist; die Probe ersetzt nur den ersten Abschnitt und fügt „Tamil in meiner Stadt“
// ein. In der Probe „Ausgabe“ steht „Tamil in meiner Stadt“ als Streifen im ersten Abschnitt und ersetzt „Diese Woche“.
$tamil_probe = $tamil_a['lead'] ? tamil_probe() : '';
if ( '' !== $tamil_probe ) {
	tamil_seite_beitraege( tamil_stadt_daten()['ids'] );
}

if ( ! $tamil_a['lead'] ) :
	?>
	<div class="innen seitenkopf">
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Noch keine Beiträge', 'tamil' ); ?></h1>
		<p class="seitenkopf__zeile"><?php esc_html_e( 'Sobald der erste Beitrag veröffentlicht ist, erscheint hier die Startseite.', 'tamil' ); ?></p>
	</div>
	<?php
	get_footer();
	return;
endif;

$tamil_eigen = in_array( $tamil_probe, array( 'cover', 'news', 'ausgabe' ), true ); // diese Proben bauen ihren ersten Abschnitt selbst
?>
<h1 class="nur-vorlesen"><?php echo esc_html( get_bloginfo( 'name' ) . ', ' . __( 'Startseite', 'tamil' ) ); ?></h1>
<?php
if ( '' !== $tamil_probe ) {
	tamil_probe_umschalter();
}
if ( 'community' === $tamil_probe ) {
	get_template_part( 'template-parts/home/probe-community' );
}
if ( $tamil_eigen ) :
	get_template_part( 'template-parts/home/probe-' . $tamil_probe, null, array( 'kacheln' => $tamil_a['kacheln'] ) );
else :
	?>

	<?php
	get_template_part( 'template-parts/home/hero', null, array( 'ids' => $tamil_a['hero'] ) );
	$tamil_pool    = tamil_start_top( $tamil_a ); // im großen Feld ein Foto, das groß genug ist (wie im Hero)
	$tamil_top     = array_slice( $tamil_pool, 0, 3 );
	$tamil_weitere = array_slice( $tamil_pool, 3 );
	?>

<div class="innen oben oben--top">
	<?php if ( $tamil_top ) : ?>
		<section class="top" aria-labelledby="t-top">
			<div class="block-kopf"><h2 class="block-titel" id="t-top"><?php esc_html_e( 'Top-Meldungen', 'tamil' ); ?></h2></div>
			<div class="top__raster top__raster--<?php echo (int) count( $tamil_top ); ?><?php echo $tamil_a['liste'] ? '' : ' top__raster--ohne-liste'; ?>">
				<?php
				foreach ( $tamil_top as $tamil_i => $tamil_id ) {
					echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
						$tamil_id,
						0 === $tamil_i ? array(
							'klasse'       => 'kachel kachel--gross top__gross',
							'rahmen'       => 'r43',
							'ebene'        => 'h3',
							'sizes'        => '(min-width: 1024px) 590px, (min-width: 600px) calc(100vw - 48px), calc(100vw - 32px)',
							'titel_stufen' => true,
						) : array(
							'klasse'  => 'karte top__mittel',
							'rahmen'  => 'r169',
							'ebene'   => 'h3',
							'niedrig' => true,
							'sizes'   => '(min-width: 1024px) 290px, (min-width: 600px) calc(50vw - 32px), calc(100vw - 32px)',
						)
					);
				}
				?>
				<?php if ( $tamil_a['liste'] ) : ?>
					<div class="top__liste">
						<h3 class="top__liste-titel" id="t-neueste"><?php esc_html_e( 'Neueste', 'tamil' ); ?></h3>
						<ol aria-labelledby="t-neueste">
							<?php foreach ( $tamil_a['liste'] as $tamil_id ) : ?>
								<li><a href="<?php echo esc_url( get_permalink( $tamil_id ) ); ?>"><span class="top__liste-text"><?php echo tamil_titel( $tamil_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_titel() ?></span><?php echo tamil_meta( $tamil_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_meta() ?></a></li>
							<?php endforeach; ?>
						</ol>
					</div>
				<?php endif; ?>
			</div>
		</section>
	<?php endif; ?>

	<?php if ( $tamil_weitere ) : ?>
		<section class="meldungen" aria-labelledby="t-meldungen">
			<div class="block-kopf"><h2 class="block-titel" id="t-meldungen"><?php esc_html_e( 'Weitere Meldungen', 'tamil' ); ?></h2></div>
			<div class="neben karten karten--reihe top__weitere">
				<?php
				foreach ( $tamil_weitere as $tamil_id ) {
					echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
						$tamil_id,
						array(
							'klasse'   => 'karte',
							'rahmen'   => 'r169',
							'ebene'    => 'h3',
							'vorspann' => true,
							'niedrig'  => true,
							'sizes'    => '(min-width: 1024px) 290px, (min-width: 600px) calc(50vw - 36px), 320px',
						)
					);
				}
				?>
			</div>
		</section>
	<?php endif; ?>

	<?php echo tamil_kacheln( $tamil_a['kacheln'], __( 'Rubriken mit Bild', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
<?php endif; ?>

<?php
// Werbeplatz 01 unter dem ersten Abschnitt (nicht über dem Aufmacher).
tamil_leaderboard( 'innen anzeige-zwischen' );

// Cover First und News First: „Tamil in meiner Stadt“ nach dem Werbeplatz, vor „Diese Woche“ (Community First: ganz oben)
if ( 'cover' === $tamil_probe || 'news' === $tamil_probe ) {
	get_template_part( 'template-parts/home/stadt' );
}

// Ausgabe: der Stadtstreifen unter dem Cover ersetzt „Diese Woche“ (kein doppelter Inhalt hintereinander)
if ( 'ausgabe' !== $tamil_probe ) {
	get_template_part( 'template-parts/home/woche', null, array( 'woche' => $tamil_a['woche'] ) );
}

// Instagram-Bibliothek (4.4.0): Reihe der neuesten Reels; ohne Inhalte gibt der Teil nichts aus
get_template_part( 'template-parts/home/reels' );

if ( $tamil_a['kueche'] ) {
	get_template_part( 'template-parts/home/kueche', null, array( 'ids' => $tamil_a['kueche'] ) );
}

$tamil_billboard = function_exists( 'tamil_site_anzeige' ) ? tamil_site_anzeige( 'billboard', false ) : '';
if ( '' !== $tamil_billboard ) :
	?>
	<div class="innen anzeige-zwischen"><?php echo $tamil_billboard; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- Werbeplatz aus dem Plugin, dort escapt ?></div>
	<?php
endif;

// Rubrikblöcke in zwei Formen im Wechsel (4.1.0): A = großes Bild links und Liste rechts, B = drei Karten
$tamil_nr = 0;
foreach ( $tamil_a['rubriken'] as $tamil_slug => $tamil_ids ) {
	get_template_part(
		'template-parts/home/rubrik',
		null,
		array(
			'slug' => $tamil_slug,
			'ids'  => $tamil_ids,
			'form' => 0 === $tamil_nr % 2 && count( $tamil_ids ) >= 3 ? 'a' : 'b',
		)
	);
	++$tamil_nr;
}
if ( $tamil_a['kritiken'] ) {
	get_template_part(
		'template-parts/home/archiv',
		null,
		array(
			'ids'   => $tamil_a['kritiken'],
			'titel' => __( 'Filmkritiken, die besten zuerst', 'tamil' ),
			'url'   => tamil_rubrik( 'kino' )['url'],
			'anker' => 'kritiken',
		)
	);
}
if ( $tamil_a['archiv'] ) {
	get_template_part( 'template-parts/home/archiv', null, array( 'ids' => $tamil_a['archiv'] ) );
}

// Folgt auf das Billboard kein Block mehr, weiß der Fuß: keine zweite Eigenanzeige direkt darunter
get_footer( null, array( 'davor' => '' !== $tamil_billboard && ! $tamil_a['rubriken'] && ! $tamil_a['kritiken'] && ! $tamil_a['archiv'] ? 'billboard' : '' ) );
