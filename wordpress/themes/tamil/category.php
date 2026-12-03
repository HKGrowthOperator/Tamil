<?php
/**
 * Rubrik im Nachrichten-Layout: Seitenkopf mit Name und Beschreibung; in der Hauptspalte auf Seite 1 der neueste
 * Beitrag mit eigenem Bild (sonst der neueste) als Aufmacher (Bild links, Text daneben), darunter alle weiteren als
 * Liste (Bild links, Titel, Vorspann und Datum rechts) mit Seitennavigation; rechts die Seitenspalte („Neu bei
 * tamil.de“ als Bildzeilen aus anderen Rubriken, Kasten zum WhatsApp-Kanal, „Folgen“). Die Rubrik „Kino“ zeigt auf
 * Seite 1 vorn das Kinoprogramm (template-parts/kino-seite.php).
 */

defined( 'ABSPATH' ) || exit;

get_header();

$tamil_term   = get_queried_object();
$tamil_slug   = $tamil_term instanceof WP_Term ? $tamil_term->slug : '';
$tamil_rubrik = tamil_rubrik( $tamil_slug );
$tamil_paged  = max( 1, (int) get_query_var( 'paged' ) );
$tamil_ids    = array_map( 'intval', wp_list_pluck( $GLOBALS['wp_query']->posts, 'ID' ) );
tamil_cache_fuellen( $tamil_ids );

if ( 'kino' === $tamil_slug && 1 === $tamil_paged && function_exists( 'tamil_site_kino_posts' ) ) {
	get_template_part(
		'template-parts/kino-seite',
		null,
		array(
			'rubrik' => $tamil_rubrik,
			'filme'  => tamil_kino_filme( 6 ),
			'ids'    => $tamil_ids,
		)
	);
	get_footer();
	return;
}

$tamil_lead = 0;
if ( 1 === $tamil_paged && $tamil_ids ) {
	$tamil_mit_bild = array_values( array_filter( $tamil_ids, 'tamil_bild_zeigbar' ) );
	$tamil_lead     = (int) ( $tamil_mit_bild[0] ?? $tamil_ids[0] );
	$tamil_ids      = array_values( array_diff( $tamil_ids, array( $tamil_lead ) ) );
}
// Seitenspalte: die neuesten Beiträge mit Bild aus den anderen Rubriken (nichts, was diese Seite schon zeigt)
$tamil_andere = array();
foreach ( tamil_ids_mit_bild( array( 'posts_per_page' => 24 ), array_merge( $tamil_ids, array( $tamil_lead ) ) ) as $tamil_id ) {
	$tamil_k = tamil_hauptkategorie( (int) $tamil_id );
	if ( ( ! $tamil_k || $tamil_k->slug !== $tamil_slug ) && count( $tamil_andere ) < 4 ) {
		$tamil_andere[] = (int) $tamil_id;
	}
}
?>
<div class="innen">
	<header class="seitenkopf">
		<h1 class="seitenkopf__titel"><?php echo esc_html( $tamil_rubrik['label'] ); ?></h1>
		<?php
		if ( '' !== $tamil_rubrik['beschreibung'] ) :
			?>
			<p class="seitenkopf__zeile"><?php echo esc_html( $tamil_rubrik['beschreibung'] ); ?></p><?php endif; ?>
	</header>

	<div class="zweispaltig abschnitt">
		<div class="hauptspalte">
			<?php if ( $tamil_lead ) : ?>
				<div class="buehne">
					<?php
					echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
						$tamil_lead,
						array(
							'art'      => 'aufmacher',
							'klasse'   => 'aufmacher aufmacher--rubrik',
							'ebene'    => 'h2',
							'rubrik'   => false,
							'vorspann' => true,
							'eager'    => true,
							'zusatz'   => tamil_termin_hinweis( $tamil_lead ),
						)
					);
					?>
				</div>
				<?php tamil_leaderboard( 'anzeige-zwischen' ); ?>
			<?php endif; ?>

			<?php if ( $tamil_ids ) : ?>
				<section class="rubrik-liste" aria-labelledby="t-alle">
					<?php /* translators: %s: Rubrik */ ?>
					<h2 class="nur-vorlesen" id="t-alle"><?php echo esc_html( 1 === $tamil_paged ? sprintf( __( 'Weitere Beiträge aus %s', 'tamil' ), $tamil_rubrik['label'] ) : sprintf( __( 'Beiträge aus %s', 'tamil' ), $tamil_rubrik['label'] ) ); ?></h2>
					<?php
					echo tamil_zeilen( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen()
						$tamil_ids,
						array(
							'art'         => 'links',
							'rubrik'      => false,
							'erste_eager' => ! $tamil_lead, // ab Seite 2 steht die Liste im ersten Bildschirm
						)
					);
					?>
				</section>
			<?php endif; ?>
			<?php get_template_part( 'template-parts/pagination' ); ?>

			<?php if ( ! $tamil_lead && ! $tamil_ids ) : ?>
				<section class="leer">
					<?php /* translators: %s: Rubrik */ ?>
					<h2 class="block-titel"><?php echo esc_html( sprintf( __( 'Hier entsteht die Rubrik %s', 'tamil' ), $tamil_rubrik['label'] ) ); ?></h2>
					<p class="leer__satz"><?php esc_html_e( 'Noch keine Beiträge. Ihr habt ein Thema, ein Turnier oder ein Fest? Meldet es der Redaktion.', 'tamil' ); ?></p>
					<p class="aktionen"><a class="textlink" href="<?php echo esc_url( tamil_seiten_url( 'kontakt' ) ); ?>"><?php esc_html_e( 'Thema vorschlagen', 'tamil' ); ?></a></p>
				</section>
			<?php endif; ?>
		</div>
		<?php
		get_template_part(
			'template-parts/seitenspalte',
			null,
			array(
				'minis'       => $tamil_andere,
				'minis_titel' => __( 'Neu bei tamil.de', 'tamil' ),
			)
		);
		?>
	</div>

	<?php echo tamil_kacheln( tamil_kacheln_ohne( $tamil_slug ), __( 'Weitere Rubriken', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
<?php
get_footer();
