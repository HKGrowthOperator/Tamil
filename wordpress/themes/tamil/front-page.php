<?php
/**
 * Startseite im Nachrichten-Layout (Theme 4.0.0, Luis 3.12.2026, Bauvorgabe design/richtungen/satellex/vorgabe.md):
 * Aufmacher (Bild links, Text daneben, rechts drei kleine Bildzeilen); darunter in der Hauptspalte vier Meldungen als
 * reine Textspalten und „Neu“ im Dreierraster, in der Seitenspalte der Kasten zum WhatsApp-Kanal, „Empfohlen“ und
 * „Folgen“; Werbeplatz 01; „Diese Woche“ und „Tamil in meiner Stadt“ (beide hell); „Küche“ als großes Bild mit
 * Bildzeilen (Titel darunter); Werbeplatz Billboard; Rubrikblöcke. Auswahl aus tamil_start_auswahl() (inc/queries.php), ohne Dubletten.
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

tamil_seite_beitraege( tamil_stadt_daten()['ids'] );
$tamil_seite = array_map( 'intval', (array) ( $tamil_a['seite'] ?? array() ) );
?>
<h1 class="nur-vorlesen"><?php echo esc_html( get_bloginfo( 'name' ) . ', ' . __( 'Startseite', 'tamil' ) ); ?></h1>

<div class="innen oben<?php echo $tamil_seite ? '' : ' oben--ohne-seite'; ?>">
	<?php
	echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
		(int) $tamil_a['lead'],
		array(
			'art'      => 'aufmacher',
			'klasse'   => 'aufmacher',
			'ebene'    => 'h2',
			'vorspann' => true,
			'eager'    => true,
			'zusatz'   => tamil_termin_hinweis( (int) $tamil_a['lead'] ),
		)
	);
	?>
	<?php if ( $tamil_seite ) : ?>
		<ul class="minis oben__minis" aria-label="<?php esc_attr_e( 'Weitere Geschichten', 'tamil' ); ?>">
			<?php
			foreach ( $tamil_seite as $tamil_id ) {
				echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
					$tamil_id,
					array(
						'art'     => 'mini',
						'tag'     => 'li',
						'niedrig' => true,
					)
				);
			}
			?>
		</ul>
	<?php endif; ?>
</div>

<div class="innen zweispaltig">
	<div class="hauptspalte">
		<?php if ( $tamil_a['meldungen'] ) : ?>
			<section class="abschnitt" aria-labelledby="t-meldungen">
				<h2 class="nur-vorlesen" id="t-meldungen"><?php esc_html_e( 'Weitere Meldungen', 'tamil' ); ?></h2>
				<ul class="textspalten">
					<?php
					foreach ( $tamil_a['meldungen'] as $tamil_id ) {
						echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
							(int) $tamil_id,
							array(
								'art'      => 'text',
								'tag'      => 'li',
								'vorspann' => 'kurz',
							)
						);
					}
					?>
				</ul>
			</section>
		<?php endif; ?>
		<?php if ( $tamil_a['neben'] ) : ?>
			<section class="abschnitt" aria-labelledby="t-neu">
				<h2 class="block-titel" id="t-neu"><?php esc_html_e( 'Neu bei tamil.de', 'tamil' ); ?></h2>
				<ul class="raster raster--haupt">
					<?php
					// volle Reihen: sechs oder drei Karten; weniger als drei bleiben, wie sie sind
					$tamil_neben = array_map( 'intval', (array) $tamil_a['neben'] );
					$tamil_neben = count( $tamil_neben ) >= 3 ? array_slice( $tamil_neben, 0, count( $tamil_neben ) - count( $tamil_neben ) % 3 ) : $tamil_neben;
					foreach ( $tamil_neben as $tamil_id ) {
						echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
							$tamil_id,
							array(
								'tag'     => 'li',
								'niedrig' => true,
								'sizes'   => '(min-width: 1024px) 280px, (min-width: 600px) calc(50vw - 36px), calc(100vw - 32px)',
							)
						);
					}
					?>
				</ul>
			</section>
		<?php endif; ?>
	</div>
	<?php
	get_template_part(
		'template-parts/seitenspalte',
		null,
		array( 'empfohlen' => (array) ( $tamil_a['empfohlen'] ?? array() ) )
	);
	?>
</div>

<?php
// Werbeplatz 01 unter dem ersten Abschnitt (nicht über dem Aufmacher).
tamil_leaderboard( 'innen anzeige-zwischen' );

get_template_part( 'template-parts/home/woche', null, array( 'woche' => $tamil_a['woche'] ) );
get_template_part( 'template-parts/home/stadt' );

if ( $tamil_a['kueche'] ) {
	get_template_part(
		'template-parts/home/rubrik',
		null,
		array(
			'slug' => 'kueche',
			'ids'  => $tamil_a['kueche'],
			'bau'  => 'gross',
		)
	);
}

$tamil_billboard = function_exists( 'tamil_site_anzeige' ) ? tamil_site_anzeige( 'billboard', false ) : '';
if ( '' !== $tamil_billboard ) :
	?>
	<div class="innen anzeige-zwischen"><?php echo $tamil_billboard; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- Werbeplatz aus dem Plugin, dort escapt ?></div>
	<?php
endif;

// Rhythmus wie in der Vorlage: Dreierraster, großes Bild mit Bildzeilen, Dreierraster, Textspalten
$tamil_bauten = array( 'raster', 'gross', 'raster', 'text' );
$tamil_nr     = 0;
foreach ( $tamil_a['rubriken'] as $tamil_slug => $tamil_ids ) {
	get_template_part(
		'template-parts/home/rubrik',
		null,
		array(
			'slug' => $tamil_slug,
			'ids'  => $tamil_ids,
			'bau'  => $tamil_bauten[ $tamil_nr % count( $tamil_bauten ) ],
		)
	);
	++$tamil_nr;
}

get_footer();
