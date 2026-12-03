<?php
/**
 * Seitenspalte (ab 1024 px rechts neben der Hauptspalte, darunter nach ihr): Werbeplatz „Half Page“ (nur im Artikel,
 * Festlegung F3), Liste kleiner Bildzeilen, Kasten zum WhatsApp-Kanal in Titan (nur mit hinterlegter Adresse; kein
 * Newsletter, kein Formular), „Empfohlen“ als reine Textliste und „Folgen“ mit den hinterlegten Kanälen.
 *
 * @var array $args {
 *     @type string $anzeige   Werbeplatz als fertiges HTML (leer: keiner).
 *     @type int[]  $minis     Beiträge für die Bildzeilen.
 *     @type string $minis_titel Überschrift der Bildzeilen.
 *     @type int[]  $empfohlen Beiträge für „Empfohlen“.
 *     @type string $empfohlen_titel Überschrift der Textliste (Standard „Empfohlen“).
 *     @type bool   $kanal     Kasten zum WhatsApp-Kanal zeigen (Standard ja).
 * }
 */

defined( 'ABSPATH' ) || exit;

$tamil_minis  = array_map( 'intval', (array) ( $args['minis'] ?? array() ) );
$tamil_empf   = array_map( 'intval', (array) ( $args['empfohlen'] ?? array() ) );
$tamil_kanal  = ( $args['kanal'] ?? true ) ? tamil_opt( 'social_whatsapp' ) : '';
$tamil_social = tamil_social();
$tamil_rand   = (string) ( $args['anzeige'] ?? '' );
?>
<div class="seitenspalte">
	<?php if ( '' !== $tamil_rand ) : ?>
		<div class="seitenspalte__anzeige"><?php echo $tamil_rand; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- Werbeplatz aus dem Plugin (benannter Bereich „Anzeige: Half Page“), dort escapt ?></div>
	<?php endif; ?>
	<?php if ( '' !== $tamil_kanal ) : ?>
		<section class="kanal" aria-labelledby="t-kanal">
			<h2 class="kanal__titel" id="t-kanal"><?php esc_html_e( 'Tamil.de auf WhatsApp', 'tamil' ); ?></h2>
			<p class="kanal__satz"><?php esc_html_e( 'Neue Beiträge, Kino und Termine direkt im Kanal.', 'tamil' ); ?></p>
			<a class="kanal__knopf" href="<?php echo esc_url( $tamil_kanal ); ?>" target="_blank" rel="noopener"><?php esc_html_e( 'Zum WhatsApp-Kanal', 'tamil' ); ?></a>
		</section>
	<?php endif; ?>
	<?php if ( $tamil_minis ) : ?>
		<section class="kasten" aria-labelledby="t-seite-minis">
			<h2 class="kasten__titel" id="t-seite-minis"><?php echo esc_html( (string) ( $args['minis_titel'] ?? __( 'Aktuell', 'tamil' ) ) ); ?></h2>
			<ul class="minis">
				<?php
				foreach ( $tamil_minis as $tamil_id ) {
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
		</section>
	<?php endif; ?>
	<?php if ( $tamil_empf ) : ?>
		<section class="kasten" aria-labelledby="t-empfohlen">
			<h2 class="kasten__titel" id="t-empfohlen"><?php echo esc_html( (string) ( $args['empfohlen_titel'] ?? __( 'Empfohlen', 'tamil' ) ) ); ?></h2>
			<ul class="textliste">
				<?php
				foreach ( $tamil_empf as $tamil_id ) {
					echo tamil_karte( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_karte()
						$tamil_id,
						array(
							'art' => 'text',
							'tag' => 'li',
						)
					);
				}
				?>
			</ul>
		</section>
	<?php endif; ?>
	<?php if ( $tamil_social ) : ?>
		<section class="kasten" aria-labelledby="t-folgen">
			<h2 class="kasten__titel" id="t-folgen"><?php esc_html_e( 'Folgen', 'tamil' ); ?></h2>
			<ul class="folgen">
				<?php foreach ( $tamil_social as $tamil_s ) : ?>
					<li><a href="<?php echo esc_url( $tamil_s['url'] ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $tamil_s['name'] ); ?></a></li>
				<?php endforeach; ?>
			</ul>
		</section>
	<?php endif; ?>
</div>
