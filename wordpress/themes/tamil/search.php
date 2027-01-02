<?php
/**
 * Suche in klar2: Seitenkopf mit Suchfeld und Zahl der Treffer, Treffer als Bildkarten (Suchwort hervorgehoben),
 * Seitennavigation. Treffer, Reihenfolge, Vorschlag bei Tippfehlern und passende Seiten kommen aus dem Suchindex des
 * Plugins (includes/suche.php). Ohne Suchbegriff (Link „Suche“ in der Kopfzeile) nur das Suchfeld und die Rubriken.
 */

defined( 'ABSPATH' ) || exit;

get_header();
global $wp_query;
$tamil_q   = trim( get_search_query( false ) );
$tamil_ids = '' !== $tamil_q ? array_map( 'intval', wp_list_pluck( $wp_query->posts, 'ID' ) ) : array();
$tamil_n   = '' !== $tamil_q ? (int) $wp_query->found_posts : 0;
tamil_cache_fuellen( $tamil_ids );
$tamil_index  = '' !== $tamil_q && function_exists( 'tamil_site_suche_stand' ) && $wp_query->get( 'tamil_suchindex' );
$tamil_stand  = $tamil_index ? tamil_site_suche_stand() : array(
	'teilweise' => false,
	'vorschlag' => '',
);
$tamil_seiten = array_merge(
	$tamil_index && function_exists( 'tamil_site_suche_ziele' ) ? tamil_site_suche_ziele( $tamil_q ) : array(),
	array_map(
		static fn( WP_Post $s ): array => array(
			'titel' => get_the_title( $s ),
			'url'   => (string) get_permalink( $s ),
		),
		$tamil_index ? tamil_site_suche_seiten( $tamil_q ) : array()
	)
);
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Suche', 'tamil' ); ?></h1>
		<?php get_search_form(); ?>
		<p class="seitenkopf__zeile">
			<?php
			if ( '' === $tamil_q ) {
				esc_html_e( 'Sucht nach einem Film, einer Stadt, einem Fest oder einem Namen.', 'tamil' );
			} elseif ( 0 === $tamil_n ) {
				/* translators: %s: Suchbegriff */
				echo tamil_text( sprintf( __( 'Nichts gefunden zu „%s“.', 'tamil' ), $tamil_q ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text()
			} elseif ( $tamil_stand['teilweise'] ) {
				/* translators: %s: Suchbegriff */
				echo tamil_text( sprintf( __( 'Kein Beitrag passt genau zu „%s“. Diese kommen nah dran:', 'tamil' ), $tamil_q ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text()
			} else {
				/* translators: 1: Anzahl, 2: Suchbegriff */
				echo tamil_text( sprintf( _n( '%1$d Beitrag zu „%2$s“', '%1$d Beiträge zu „%2$s“', $tamil_n, 'tamil' ), $tamil_n, $tamil_q ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text(), tamilische Wörter mit lang="ta"
			}
			?>
		</p>
		<?php if ( '' !== $tamil_stand['vorschlag'] ) : ?>
			<p class="seitenkopf__zeile suche-hinweis">
				<?php esc_html_e( 'Meint ihr', 'tamil' ); ?>
				<a href="<?php echo esc_url( add_query_arg( 's', rawurlencode( $tamil_stand['vorschlag'] ), home_url( '/' ) ) ); ?>"><?php echo tamil_text( $tamil_stand['vorschlag'] ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text() ?></a>?
			</p>
		<?php endif; ?>
		<?php if ( $tamil_seiten ) : ?>
			<p class="seitenkopf__zeile suche-hinweis">
				<?php echo esc_html( _n( 'Passende Seite:', 'Passende Seiten:', count( $tamil_seiten ), 'tamil' ) ); ?>
				<?php foreach ( $tamil_seiten as $tamil_i => $tamil_s ) : ?>
					<?php echo $tamil_i ? ', ' : ''; ?><a href="<?php echo esc_url( $tamil_s['url'] ); ?>"><?php echo esc_html( $tamil_s['titel'] ); ?></a>
				<?php endforeach; ?>
			</p>
		<?php endif; ?>
		<?php echo tamil_film_hinweis_zu( get_search_query( false ) ) . tamil_fest_hinweis_zu( get_search_query( false ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_film_zeilen() und tamil_fest_hinweis_zu() ?>
	</header>

	<?php if ( $tamil_ids ) : ?>
		<section class="block block--treffer" aria-label="<?php esc_attr_e( 'Treffer', 'tamil' ); ?>">
			<?php
			echo tamil_zeilen( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen()
				$tamil_ids,
				array(
					'ebene'       => 'h2',
					'markiere'    => $tamil_q,
					'erste_eager' => true,
				)
			);
			?>
		</section>
		<?php get_template_part( 'template-parts/pagination' ); ?>
	<?php elseif ( '' !== $tamil_q ) : ?>
		<section class="block leer">
			<p class="leer__satz"><?php esc_html_e( 'Versucht es mit einem anderen Wort, zum Beispiel einem Filmtitel, einer Stadt oder einem Fest. Oder stöbert in den Rubriken.', 'tamil' ); ?></p>
		</section>
	<?php endif; ?>

	<?php
	if ( '' !== $tamil_q && count( $tamil_ids ) < 3 && ! is_paged() ) {
		get_template_part(
			'template-parts/zuletzt',
			null,
			array(
				'ohne' => $tamil_ids,
				'zahl' => 3,
			)
		);
	}
	?>
	<?php if ( ! $tamil_ids ) : ?>
		<?php echo tamil_kacheln( tamil_kacheln_ohne(), __( 'Rubriken mit Bild', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
	<?php endif; ?>
</div>
<?php
get_footer();
