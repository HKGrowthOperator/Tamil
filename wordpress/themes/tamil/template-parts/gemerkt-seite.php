<?php
/**
 * /gemerkt/: die Merkliste dieses Browsers (inc/merkliste.php). Die Karten baut assets/js/merken.js aus dem
 * localStorage; darunter stehen immer die neuesten Beiträge, damit auch eine leere Liste nicht leer aussieht.
 */

defined( 'ABSPATH' ) || exit;

get_header();
?>
<div class="innen">
	<header class="seitenkopf seitenkopf--signet">
		<?php tamil_signatur( 'kopf' ); ?>
		<h1 class="seitenkopf__titel"><?php esc_html_e( 'Gemerkt', 'tamil' ); ?></h1>
		<p class="seitenkopf__zeile" data-gemerkt-zeile><?php esc_html_e( 'Tippt in einem Artikel auf „Merken“, dann liegt er hier.', 'tamil' ); ?></p>
	</header>
	<noscript><p class="seitenkopf__zeile"><?php esc_html_e( 'Zum Merken muss JavaScript eingeschaltet sein.', 'tamil' ); ?></p></noscript>
	<ul class="karten karten--raster gemerkt" data-gemerkt></ul>
	<p class="block__notiz"><?php esc_html_e( 'Die Liste liegt nur in diesem Browser. Auf anderen Geräten fehlt sie, und manche Browser löschen sie, wenn ihr länger nicht hier wart.', 'tamil' ); ?></p>
	<?php get_template_part( 'template-parts/zuletzt', null, array( 'zahl' => 3 ) ); ?>
</div>
<?php
get_footer();
