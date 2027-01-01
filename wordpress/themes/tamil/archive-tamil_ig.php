<?php
/**
 * Instagram-Bibliothek /reels/ (Luis, 25.12.2026): Reels und Beiträge des eigenen Kontos, neueste zuerst, 24 je Seite.
 * Filter Reels, Beiträge, Alle als Verweise (?art=…), geht ohne Skript. Abspielen erst nach Klick.
 */

defined( 'ABSPATH' ) || exit;

get_header();

$tamil_zahl    = tamil_site_ig_anzahl();
$tamil_ansicht = tamil_site_ig_ansicht();
$tamil_archiv  = (string) get_post_type_archive_link( 'tamil_ig' );
$tamil_wege    = array(
	'reels'     => array( __( 'Reels', 'tamil' ), $tamil_zahl['reel'] ),
	'beitraege' => array( __( 'Beiträge', 'tamil' ), $tamil_zahl['beitrag'] ),
	'alle'      => array( __( 'Alle', 'tamil' ), array_sum( $tamil_zahl ) ),
);
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Reels', 'tamil' ); ?></h1>
		<p class="seitenkopf__zeile"><?php esc_html_e( 'Videos und Beiträge von Tamil.de auf Instagram, die neuesten zuerst.', 'tamil' ); ?></p>
		<?php if ( $tamil_zahl['reel'] && $tamil_zahl['beitrag'] ) : ?>
			<nav class="filter" aria-label="<?php esc_attr_e( 'Art', 'tamil' ); ?>"><div class="chips">
				<?php foreach ( $tamil_wege as $tamil_art => [ $tamil_name, $tamil_n ] ) : ?>
					<a class="chip chip--weg" href="<?php echo esc_url( add_query_arg( 'art', $tamil_art, $tamil_archiv ) ); ?>"<?php echo $tamil_art === $tamil_ansicht ? ' aria-current="page"' : ''; ?>><?php echo esc_html( $tamil_name . ' (' . number_format_i18n( $tamil_n ) . ')' ); ?></a>
				<?php endforeach; ?>
			</div></nav>
		<?php endif; ?>
	</header>
	<?php if ( have_posts() ) : ?>
		<ul class="ig-raster">
			<?php
			$tamil_nr = 0;
			while ( have_posts() ) {
				the_post();
				echo '<li>' . tamil_ig_karte( get_the_ID(), array( 'eager' => $tamil_nr < 4 ) ) . '</li>'; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_ig_karte()
				++$tamil_nr;
			}
			?>
		</ul>
		<?php get_template_part( 'template-parts/pagination' ); ?>
	<?php else : ?>
		<p class="block__notiz"><?php esc_html_e( 'Noch keine Videos hier. Neues seht ihr zuerst auf Instagram.', 'tamil' ); ?></p>
	<?php endif; ?>
	<p class="block__notiz ig-hinweis"><?php esc_html_e( 'Videos laden erst nach eurem Klick von Instagram; dabei gehen Daten an Instagram.', 'tamil' ); ?></p>
</div>
<?php
get_footer();
