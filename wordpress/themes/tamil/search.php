<?php
/**
 * Suche im Nachrichten-Layout: Seitenkopf mit Suchfeld und Zahl der Treffer; Treffer als Liste (Bild links, Titel,
 * Vorspann und Datum rechts, Suchwort hervorgehoben) mit Seitennavigation; rechts die Seitenspalte. Ohne Suchbegriff
 * (Lupe im Kopf) nur das Suchfeld und die Rubriken.
 */

defined( 'ABSPATH' ) || exit;

get_header();
global $wp_query;
$tamil_q   = trim( get_search_query( false ) );
$tamil_ids = '' !== $tamil_q ? array_map( 'intval', wp_list_pluck( $wp_query->posts, 'ID' ) ) : array();
$tamil_n   = '' !== $tamil_q ? (int) $wp_query->found_posts : 0;
tamil_cache_fuellen( $tamil_ids );
?>
<div class="innen">
	<header class="seitenkopf">
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Suche', 'tamil' ); ?></h1>
		<?php get_search_form(); ?>
		<p class="seitenkopf__zeile">
			<?php
			if ( '' === $tamil_q ) {
				esc_html_e( 'Sucht nach einem Film, einer Stadt, einem Fest oder einem Namen.', 'tamil' );
			} else {
				/* translators: 1: Anzahl, 2: Suchbegriff */
				echo tamil_text( sprintf( _n( '%1$d Beitrag zu „%2$s“, die neuesten zuerst', '%1$d Beiträge zu „%2$s“, die neuesten zuerst', $tamil_n, 'tamil' ), $tamil_n, $tamil_q ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text(), tamilische Wörter mit lang="ta"
			}
			?>
		</p>
	</header>

	<?php if ( $tamil_ids ) : ?>
		<div class="zweispaltig abschnitt">
			<div class="hauptspalte">
				<section class="block--treffer" aria-label="<?php esc_attr_e( 'Treffer', 'tamil' ); ?>">
					<?php
					echo tamil_zeilen( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen()
						$tamil_ids,
						array(
							'art'         => 'links',
							'ebene'       => 'h2',
							'markiere'    => $tamil_q,
							'erste_eager' => true,
						)
					);
					?>
				</section>
				<?php get_template_part( 'template-parts/pagination' ); ?>
			</div>
			<?php
			get_template_part(
				'template-parts/seitenspalte',
				null,
				array(
					'minis'       => tamil_seite_neueste( $tamil_ids ),
					'minis_titel' => __( 'Neu bei tamil.de', 'tamil' ),
				)
			);
			?>
		</div>
	<?php elseif ( '' !== $tamil_q ) : ?>
		<section class="abschnitt leer">
			<h2 class="block-titel"><?php esc_html_e( 'Nichts gefunden', 'tamil' ); ?></h2>
			<p class="leer__satz"><?php esc_html_e( 'Versucht es mit einem anderen Wort, zum Beispiel einem Filmtitel, einer Stadt oder einem Fest. Oder stöbert in den Rubriken.', 'tamil' ); ?></p>
		</section>
	<?php endif; ?>

	<?php if ( ! $tamil_ids ) : ?>
		<?php echo tamil_kacheln( tamil_kacheln_ohne(), __( 'Rubriken', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
	<?php endif; ?>
</div>
<?php
get_footer();
