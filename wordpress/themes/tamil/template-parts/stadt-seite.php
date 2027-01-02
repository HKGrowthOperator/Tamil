<?php
/**
 * Seite einer Stadt (/stadt/berlin/) und Übersicht aller Städte (/stadt/); Daten und Adresse: inc/stadtseiten.php.
 */

defined( 'ABSPATH' ) || exit;

get_header();
$tamil_s       = tamil_stadt_seite();
$tamil_alle    = tamil_staedte_aktuell();
$tamil_eine    = '' !== $tamil_s['slug'];
$tamil_weitere = array_diff_key( $tamil_alle, array( $tamil_s['slug'] => 1 ) );
$tamil_text    = $tamil_eine ? tamil_stadt_beitraege( $tamil_s['slug'], array_merge( array_map( 'intval', wp_list_pluck( $tamil_s['filme'], 'post' ) ), $tamil_s['termine'] ) ) : array();
$tamil_adr     = $tamil_eine ? tamil_stadt_adressen( $tamil_s['slug'] ) : array();
$tamil_laender = array(
	'DE' => __( 'Deutschland', 'tamil' ),
	'AT' => __( 'Österreich', 'tamil' ),
	'CH' => __( 'Schweiz', 'tamil' ),
);
$tamil_nichts  = $tamil_eine && ! $tamil_s['filme'] && ! $tamil_s['termine'];
if ( ! $tamil_eine ) {
	$tamil_zeile = __( 'Wo gerade tamilische Filme laufen und was ansteht, in Deutschland, Österreich und der Schweiz.', 'tamil' );
} elseif ( $tamil_nichts ) {
	/* translators: %s: Stadt */
	$tamil_zeile = sprintf( __( 'In %s läuft gerade kein tamilischer Film, und es steht kein Termin im Kalender.', 'tamil' ), $tamil_s['name'] );
} else {
	/* translators: %s: „2 Filme im Kino, 1 Termin“ */
	$tamil_zeile = sprintf( __( 'Ab heute: %s.', 'tamil' ), tamil_stadt_satz( $tamil_s ) );
}
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php echo esc_html( tamil_stadt_titel( $tamil_s ) ); ?></h1>
		<p class="seitenkopf__zeile"><?php echo esc_html( $tamil_zeile ); ?></p>
		<p class="aktionen">
			<?php if ( $tamil_eine ) : ?>
				<a class="textlink" href="<?php echo esc_url( tamil_stadt_url() ); ?>"><?php esc_html_e( 'Alle Städte', 'tamil' ); ?></a>
				<?php if ( ! $tamil_nichts ) : ?>
					<a class="textlink" href="<?php echo esc_url( tamil_wa_teilen( tamil_stadt_titel( $tamil_s ), tamil_stadt_url( $tamil_s['slug'] ) ) ); ?>"><?php esc_html_e( 'Per WhatsApp schicken', 'tamil' ); ?></a>
				<?php endif; ?>
				<?php if ( $tamil_s['termine'] ) : ?>
					<a class="textlink" href="<?php echo esc_url( (string) preg_replace( '#^https?:#', 'webcal:', home_url( '/termine.ics?stadt=' . $tamil_s['slug'] ) ), array( 'webcal' ) ); ?>"><?php esc_html_e( 'Kalender abonnieren', 'tamil' ); ?></a>
				<?php endif; ?>
			<?php endif; ?>
			<a class="textlink" href="<?php echo esc_url( tamil_einreichen_url() ); ?>"><?php esc_html_e( 'Termin einreichen', 'tamil' ); ?></a>
		</p>
	</header>

	<?php if ( $tamil_s['filme'] ) : ?>
		<section class="block" aria-labelledby="t-kino">
			<h2 class="block-titel" id="t-kino"><?php esc_html_e( 'Im Kino', 'tamil' ); ?></h2>
			<?php tamil_kino_orte_tafel( $tamil_s['filme'], true, false ); ?>
			<p class="block__notiz"><?php esc_html_e( 'Aus den Programmen der Kinos, Angaben ohne Gewähr. Fehlt ein Kino? Schreibt der Redaktion.', 'tamil' ); ?></p>
		</section>
	<?php endif; ?>

	<?php if ( $tamil_s['termine'] ) : ?>
		<section class="block" aria-labelledby="t-termine">
			<h2 class="block-titel" id="t-termine"><?php esc_html_e( 'Events und Termine', 'tamil' ); ?></h2>
			<ul class="karten karten--raster<?php echo 1 === count( $tamil_s['termine'] ) ? ' karten--eins' : ''; ?>">
				<?php
				foreach ( $tamil_s['termine'] as $tamil_id ) {
					$tamil_a      = tamil_termin_angaben( $tamil_id, tamil_site_event( $tamil_id ) );
					$tamil_zusatz = array_filter( array( $tamil_a['orte'], $tamil_a['eintritt'] ) );
					echo tamil_anr_zeile( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_zeile()
						$tamil_id,
						array(
							'dach'   => '<p class="meta"><time datetime="' . esc_attr( $tamil_a['iso'] ) . '">' . esc_html( $tamil_a['datum'] ) . '</time></p>',
							'zusatz' => $tamil_zusatz ? '<p class="zeile__angaben">' . esc_html( implode( '. ', $tamil_zusatz ) ) . '</p>' : '',
						)
					);
				}
				?>
			</ul>
		</section>
	<?php endif; ?>

	<?php if ( $tamil_text ) : ?>
		<section class="block" aria-labelledby="t-berichte">
			<?php /* translators: %s: Stadt */ ?>
			<h2 class="block-titel" id="t-berichte"><?php echo esc_html( sprintf( __( 'Berichte aus %s', 'tamil' ), $tamil_s['name'] ) ); ?></h2>
			<?php echo tamil_zeilen( $tamil_text ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen() ?>
		</section>
	<?php endif; ?>

	<?php if ( $tamil_adr ) : ?>
		<section class="block vz" aria-labelledby="t-adressen">
			<?php /* translators: %s: Stadt */ ?>
			<h2 class="block-titel" id="t-adressen"><?php echo esc_html( sprintf( __( 'Geschäfte, Vereine und Tempel in %s', 'tamil' ), $tamil_s['name'] ) ); ?></h2>
			<ul class="vz-liste">
				<?php echo implode( '', array_map( 'tamil_site_vz_karte', $tamil_adr['ids'] ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_site_vz_karte() ?>
			</ul>
			<p class="aktionen"><a class="textlink" href="<?php echo esc_url( $tamil_adr['url'] ); ?>"><?php echo esc_html( $tamil_adr['gesamt'] > count( $tamil_adr['ids'] ) ? /* translators: %d: Anzahl */ sprintf( __( 'Alle %d Einträge', 'tamil' ), $tamil_adr['gesamt'] ) : __( 'Zum Verzeichnis', 'tamil' ) ); ?></a></p>
		</section>
	<?php endif; ?>

	<?php
	if ( $tamil_eine ) {
		tamil_leaderboard( 'anzeige-zwischen' );
	}
	?>

	<?php if ( $tamil_weitere ) : ?>
		<section class="block" aria-labelledby="t-staedte">
			<h2 class="<?php echo $tamil_eine ? 'block-titel' : 'nur-vorlesen'; ?>" id="t-staedte"><?php echo esc_html( $tamil_eine ? __( 'In anderen Städten', 'tamil' ) : __( 'Städte', 'tamil' ) ); ?></h2>
			<?php foreach ( $tamil_laender + array( '' => __( 'Weitere', 'tamil' ) ) as $tamil_k => $tamil_land ) : ?>
				<?php $tamil_gruppe = array_filter( $tamil_weitere, static fn( $s ) => ( isset( $tamil_laender[ $s['land'] ] ) ? $s['land'] : '' ) === $tamil_k ); ?>
				<?php if ( $tamil_gruppe ) : ?>
					<h3 class="kalender__titel"><?php echo esc_html( $tamil_land ); ?></h3>
					<ul class="staedte">
						<?php foreach ( $tamil_gruppe as $tamil_slug => $tamil_x ) : ?>
							<li><a href="<?php echo esc_url( tamil_stadt_url( (string) $tamil_slug ) ); ?>"><span class="staedte__name"><?php echo esc_html( $tamil_x['name'] ); ?></span> <span class="staedte__was"><?php echo esc_html( tamil_stadt_satz( $tamil_x ) ); ?></span></a></li>
						<?php endforeach; ?>
					</ul>
				<?php endif; ?>
			<?php endforeach; ?>
		</section>
	<?php elseif ( ! $tamil_eine ) : ?>
		<section class="block"><p class="leer__satz"><?php esc_html_e( 'Gerade kennen wir hier keinen tamilischen Film und keinen Termin. Kennt ihr etwas? Schickt es der Redaktion.', 'tamil' ); ?></p></section>
		<?php get_template_part( 'template-parts/zuletzt' ); ?>
	<?php endif; ?>

	<?php
	tamil_leaderboard( 'anzeige-zwischen' ); // steht je Seite nur einmal
	?>
	<?php echo tamil_kacheln( tamil_kacheln_ohne(), __( 'Rubriken mit Bild', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
<?php
get_footer();
