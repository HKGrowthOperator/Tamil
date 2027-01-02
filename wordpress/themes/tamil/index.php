<?php
/**
 * Listen ohne eigene Vorlage (Schlagwort, Autor, Datum, Beitragsseite): Seitenkopf, Bildkarten mit Vorspann,
 * Seitennavigation.
 */

defined( 'ABSPATH' ) || exit;

get_header();

$tamil_titel = is_home() ? __( 'Neueste Beiträge', 'tamil' ) : wp_strip_all_tags( is_tag() ? (string) single_tag_title( '', false ) : get_the_archive_title() );
$tamil_ids   = array_map( 'intval', wp_list_pluck( $GLOBALS['wp_query']->posts, 'ID' ) );
tamil_cache_fuellen( $tamil_ids );
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php echo esc_html( $tamil_titel ); ?></h1>
		<?php
		if ( get_the_archive_description() ) :
			?>
			<div class="seitenkopf__zeile"><?php echo wp_kses_post( get_the_archive_description() ); ?></div>
		<?php elseif ( is_tag() ) : ?>
			<?php $tamil_n = (int) $GLOBALS['wp_query']->found_posts; ?>
			<?php /* translators: 1: Anzahl, 2: Schlagwort */ ?>
			<p class="seitenkopf__zeile"><?php echo esc_html( sprintf( _n( '%1$d Beitrag zum Thema %2$s', '%1$d Beiträge zum Thema %2$s', $tamil_n, 'tamil' ), $tamil_n, $tamil_titel ) ); ?></p>
		<?php endif; ?>
		<?php echo is_tag() ? ( tamil_film_hinweis_zu( $tamil_titel ) . tamil_fest_hinweis_zu( $tamil_titel ) ) : ''; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_film_zeilen() und tamil_fest_hinweis_zu() ?>
	</header>
	<?php if ( $tamil_ids ) : ?>
		<section class="block" aria-label="<?php esc_attr_e( 'Beiträge', 'tamil' ); ?>">
			<?php
			echo tamil_zeilen( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen()
				$tamil_ids,
				array(
					'ebene'       => 'h2',
					'erste_eager' => true,
				)
			);
			?>
		</section>
		<?php get_template_part( 'template-parts/pagination' ); ?>
		<?php
		if ( count( $tamil_ids ) < 4 && ! is_paged() && ! is_home() ) {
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
	<?php else : ?>
		<section class="block leer">
			<h2 class="block-titel"><?php esc_html_e( 'Keine Beiträge gefunden', 'tamil' ); ?></h2>
			<?php get_search_form(); ?>
		</section>
	<?php endif; ?>
</div>
<?php
get_footer();
