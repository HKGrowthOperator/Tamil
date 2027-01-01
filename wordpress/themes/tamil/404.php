<?php
/**
 * Seite nicht gefunden: Seitenkopf mit Suche, Beiträge, die zur aufgerufenen Adresse passen (Plugin), die neuesten Beiträge als Bildkarten und die Rubriken als Kacheln.
 */

defined( 'ABSPATH' ) || exit;

get_header();
$tamil_nah = function_exists( 'tamil_site_aehnlich_zur_adresse' ) ? tamil_site_aehnlich_zur_adresse( (string) ( $_SERVER['REQUEST_URI'] ?? '' ) ) : array(); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput -- nur der Pfad, im Plugin geprüft
?>
<div class="innen">
	<header class="seitenkopf<?php echo $tamil_nah ? ' seitenkopf--signet' : ' seitenkopf--raum'; ?>">
		<?php if ( $tamil_nah ) : ?>
			<?php tamil_signatur( 'kopf' ); // der Treffer soll am Handy ohne Scrollen zu sehen sein ?>
		<?php endif; ?>
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Diese Seite gibt es nicht (mehr).', 'tamil' ); ?></h1>
		<p class="seitenkopf__zeile"><?php esc_html_e( 'Vielleicht ist der Beitrag umgezogen. Die Suche hilft weiter, oder ihr startet bei den neuesten Beiträgen.', 'tamil' ); ?></p>
		<?php get_search_form(); ?>
		<?php if ( ! $tamil_nah ) : ?>
			<?php tamil_signatur( 'raum' ); ?>
		<?php endif; ?>
	</header>
	<?php if ( $tamil_nah ) : ?>
		<section class="block" aria-labelledby="nah-titel">
			<div class="block-kopf">
				<h2 class="block-titel" id="nah-titel"><?php echo esc_html( _n( 'Vielleicht ist das gemeint', 'Vielleicht ist einer davon gemeint', count( $tamil_nah ), 'tamil' ) ); ?></h2>
			</div>
			<?php echo tamil_zeilen( $tamil_nah ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_zeilen() ?>
		</section>
	<?php endif; ?>
	<?php get_template_part( 'template-parts/zuletzt', null, array( 'ohne' => $tamil_nah ) ); ?>
	<?php echo tamil_kacheln( tamil_kacheln_ohne(), __( 'Rubriken mit Bild', 'tamil' ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_kacheln() ?>
</div>
<?php
get_footer();
