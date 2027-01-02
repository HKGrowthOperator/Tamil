<?php
/**
 * Rubrik in klar2: Seitenkopf mit Name und Beschreibung; auf Seite 1 der neueste Beitrag mit eigenem Bild (sonst der
 * neueste) als Aufmacher (4:3, Titel im Bild) und daneben die nächsten zwei als Stapel; die Zeile „Neu in der Rubrik“
 * steht über beiden, Ober- und Unterkanten der Bilder liegen auf einer Linie. So bleiben von zwölf Beiträgen neun für
 * das Raster mit drei Spalten (seit 4.5.0, vorher blieb eine Lücke); dann alle weiteren als Kartenraster mit Vorspann (seit 3.7.0
 * jede Meldung als Karte), Seitennavigation und die übrigen Rubriken als Kacheln. Die Rubrik „Kino“ zeigt auf Seite 1
 * vorn das Kinoprogramm (template-parts/kino-seite.php).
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
			'filme'  => tamil_kino_filme( TAMIL_KINO_PROGRAMM ),
			'ids'    => $tamil_ids,
		)
	);
	get_footer();
	return;
}

$tamil_lead  = 0;
$tamil_seite = array();
$tamil_neu   = true;
if ( 1 === $tamil_paged && $tamil_ids ) {
	$tamil_mit_bild = tamil_oben_zeigbar( $tamil_ids );
	$tamil_lead     = (int) ( $tamil_mit_bild[0] ?? $tamil_ids[0] );
	$tamil_rest     = array_values( array_diff( $tamil_ids, array( $tamil_lead ) ) );
	$tamil_seite    = array_slice( $tamil_rest, 0, 2 );
	$tamil_ids      = array_values( array_diff( $tamil_rest, $tamil_seite ) );
	// „Neu“ steht nur darüber, wenn alle gezeigten Beiträge aus dem letzten Jahr sind.
	foreach ( array_merge( array( $tamil_lead ), $tamil_seite ) as $tamil_id ) {
		$tamil_neu = $tamil_neu && (int) get_post_time( 'U', true, $tamil_id ) > time() - YEAR_IN_SECONDS;
	}
}
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php echo esc_html( $tamil_rubrik['label'] ); ?></h1>
		<?php
		if ( '' !== $tamil_rubrik['beschreibung'] ) :
			?>
			<p class="seitenkopf__zeile"><?php echo esc_html( $tamil_rubrik['beschreibung'] ); ?></p><?php endif; ?>
	</header>

	<?php if ( $tamil_lead ) : ?>
		<section class="buehne buehne--<?php echo count( $tamil_seite ); ?>" aria-labelledby="t-neu">
			<h2 class="block-titel" id="t-neu"><?php echo esc_html( $tamil_neu ? __( 'Neu in der Rubrik', 'tamil' ) : ( 'kueche' === $tamil_slug ? __( 'Aus der Küche', 'tamil' ) : __( 'Aus dieser Rubrik', 'tamil' ) ) ); ?></h2>
			<?php
			echo tamil_anr_imbild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_imbild()
				$tamil_lead,
				array(
					'klasse'   => 'aufmacher aufmacher--rubrik',
					'rahmen'   => 'r43',
					'ebene'    => 'h3',
					'vorspann' => true,
					'eager'    => true,
					'sizes'    => '(min-width: 1024px) 780px, (min-width: 600px) calc(100vw - 48px), 100vw',
				)
			);
			?>
			<?php if ( $tamil_seite ) : ?>
				<div class="buehne__seite">
					<ul class="karten karten--reihe">
						<?php
						foreach ( $tamil_seite as $tamil_id ) {
							echo tamil_anr_zeile( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_zeile()
								$tamil_id,
								array(
									'klasse' => 'karte--meldung',
									'rubrik' => false,
									'sizes'  => '(min-width: 1024px) 388px, 320px',
								)
							);
						}
						?>
					</ul>
				</div>
			<?php endif; ?>
		</section>
		<?php tamil_leaderboard( 'anzeige-zwischen' ); ?>
	<?php endif; ?>

	<?php if ( 'community' === $tamil_slug && 1 === $tamil_paged && $tamil_lead ) : ?>
		<section class="block" aria-labelledby="t-geschichte">
			<h2 class="block-titel" id="t-geschichte"><?php esc_html_e( 'Erzählt eure Geschichte', 'tamil' ); ?></h2>
			<p class="leer__satz"><?php esc_html_e( 'Worum geht es? Wo lebt ihr? Was sollen andere wissen? Ein paar Sätze reichen, gern mit Foto. Die Redaktion prüft alles, bevor etwas erscheint.', 'tamil' ); ?></p>
			<p class="aktionen"><a class="textlink" href="<?php echo esc_url( tamil_geschichte_url() ); ?>"><?php esc_html_e( 'Geschichte einreichen', 'tamil' ); ?></a></p>
		</section>
	<?php endif; ?>

	<?php if ( $tamil_ids ) : ?>
		<section class="block" aria-labelledby="t-alle">
			<?php /* translators: %s: Rubrik */ ?>
			<h2 class="block-titel" id="t-alle"><?php echo esc_html( 1 === $tamil_paged ? sprintf( __( 'Weitere Beiträge aus %s', 'tamil' ), $tamil_rubrik['label'] ) : sprintf( __( 'Beiträge aus %s', 'tamil' ), $tamil_rubrik['label'] ) ); ?></h2>
			<?php
			echo tamil_zeilen( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen()
				$tamil_ids,
				array(
					'rubrik'      => false,
					'erste_eager' => ! $tamil_lead, // ab Seite 2 steht die Liste im ersten Bildschirm
				)
			);
			?>
		</section>
	<?php endif; ?>
	<?php get_template_part( 'template-parts/pagination' ); ?>
	<?php
	// Eine Rubrik mit ein bis drei Beiträgen wirkte sonst leer: darunter das Neueste von der ganzen Website
	if ( $tamil_lead && ! $tamil_ids && (int) $GLOBALS['wp_query']->found_posts < 4 ) {
		get_template_part(
			'template-parts/zuletzt',
			null,
			array(
				'ohne' => array_merge( array( $tamil_lead ), $tamil_seite ),
				'zahl' => 3,
			)
		);
	}
	?>

	<?php if ( ! $tamil_lead && ! $tamil_ids ) : ?>
		<section class="block leer">
			<?php /* translators: %s: Rubrik */ ?>
			<h2 class="block-titel"><?php echo esc_html( sprintf( __( '%s: Hier fehlt noch eure Geschichte', 'tamil' ), $tamil_rubrik['label'] ) ); ?></h2>
			<p class="leer__satz"><?php esc_html_e( 'Ihr habt ein Thema, ein Turnier oder ein Fest? Erzählt der Redaktion davon.', 'tamil' ); ?></p>
			<p class="aktionen"><a class="textlink" href="<?php echo esc_url( tamil_geschichte_url() ); ?>"><?php esc_html_e( 'Thema vorschlagen', 'tamil' ); ?></a></p>
		</section>
	<?php endif; ?>

	<?php echo tamil_kacheln( tamil_kacheln_ohne( $tamil_slug ), __( 'Weitere Rubriken', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
<?php
get_footer();
