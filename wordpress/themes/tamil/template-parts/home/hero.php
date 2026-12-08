<?php
/**
 * Hero der Startseite (Theme 4.1.0; Luis, 8.12.2026): ein Bild über die ganze Seitenbreite, das von selbst zur Seite
 * weiterwischt, ohne Pfeile. Direkt darunter ein schwarzes Textband mit Dachzeile, Titel und Datum; auf dem Foto liegt
 * keine Schrift. Im Band die Fortschrittsstriche (je Beitrag einer, anklickbar), der Knopf zum Anhalten und rechts
 * unten der Punktbogen (Tamil Dots).
 *
 * Bis zu fünf Beiträge aus tamil_start_auswahl()['hero']: der Aufmacher vorn, dahinter die neuesten mit eigenem Foto.
 * Mit nur einem Beitrag steht ein Bild ohne Wechsel und ohne Striche. Ohne Skript und mit „Bewegung reduzieren“
 * steht der erste Beitrag; den Wechsel, das Anhalten (Überfahren, Tastaturfokus, Berührung, unsichtbarer Tab) und die
 * Striche steuert assets/js/hero.js. Die Texte aller Beiträge liegen im selben Rasterfeld übereinander, damit die
 * Seite beim Wechsel nicht springt; sichtbar und bedienbar ist nur der aktive (die übrigen tragen inert).
 *
 * @var array $args { @type int[] $ids Beiträge des Hero. }
 */

defined( 'ABSPATH' ) || exit;

$tamil_ids = array_values( array_filter( array_map( 'intval', (array) ( $args['ids'] ?? array() ) ) ) );
if ( ! $tamil_ids ) {
	return;
}
$tamil_zahl   = count( $tamil_ids );
$tamil_mehrer = $tamil_zahl > 1;
?>
<section class="hero<?php echo $tamil_mehrer ? '' : ' hero--einzeln'; ?>" id="hero" data-hero data-takt="6000"<?php echo $tamil_mehrer ? ' aria-roledescription="' . esc_attr__( 'Karussell', 'tamil' ) . '"' : ''; ?> aria-label="<?php esc_attr_e( 'Titelgeschichten', 'tamil' ); ?>">
	<div class="hero__buehne">
		<div class="hero__spur">
			<?php foreach ( $tamil_ids as $tamil_i => $tamil_id ) : ?>
				<?php // Das Bild ist ein zweiter Weg zum selben Beitrag wie der Titel darunter: für Tastatur und Vorleser ausgeblendet ?>
				<a class="hero__bild rahmen" href="<?php echo esc_url( get_permalink( $tamil_id ) ); ?>" tabindex="-1" aria-hidden="true" data-hero-bild="<?php echo (int) $tamil_i; ?>">
					<?php
					echo tamil_bild( // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_bild()
						$tamil_id,
						array(
							'size'   => 'full',
							'sizes'  => '100vw',
							'eager'  => 0 === $tamil_i,
							'signet' => false, // der Punktbogen steht im Textband
						)
					);
					?>
				</a>
			<?php endforeach; ?>
		</div>
	</div>
	<div class="hero__band">
		<div class="innen hero__innen">
			<div class="hero__texte" data-hero-texte>
				<?php foreach ( $tamil_ids as $tamil_i => $tamil_id ) : ?>
					<?php
					$tamil_laenge = mb_strlen( html_entity_decode( get_the_title( $tamil_id ), ENT_QUOTES, 'UTF-8' ) );
					$tamil_stufe  = $tamil_laenge > 90 ? ' titel--klein' : ( $tamil_laenge > 60 ? ' titel--mittel' : '' );
					$tamil_kat    = tamil_hauptkategorie( $tamil_id );
					$tamil_ts     = (int) get_post_timestamp( $tamil_id );
					/* translators: 1: Nummer des Beitrags, 2: Zahl der Beiträge */
					$tamil_name = sprintf( __( 'Beitrag %1$d von %2$d', 'tamil' ), $tamil_i + 1, $tamil_zahl );
					?>
					<article class="hero__text<?php echo 0 === $tamil_i ? ' ist-aktiv' : ''; ?>" data-hero-text="<?php echo (int) $tamil_i; ?>"<?php echo $tamil_mehrer ? ' role="group" aria-roledescription="' . esc_attr__( 'Folie', 'tamil' ) . '" aria-label="' . esc_attr( $tamil_name ) . '"' : ''; ?><?php echo 0 === $tamil_i ? '' : ' inert aria-hidden="true"'; ?>>
						<?php if ( $tamil_kat ) : ?>
							<p class="hero__dach"><?php echo esc_html( $tamil_kat->name ); ?></p>
						<?php endif; ?>
						<h2 class="hero__titel<?php echo esc_attr( $tamil_stufe ); ?>"><a href="<?php echo esc_url( get_permalink( $tamil_id ) ); ?>"><?php echo tamil_titel( $tamil_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_titel() ?></a></h2>
						<p class="hero__datum"><time datetime="<?php echo esc_attr( wp_date( 'Y-m-d', $tamil_ts ) ); ?>"><?php echo esc_html( wp_date( 'j. F Y', $tamil_ts ) ); ?></time></p>
					</article>
				<?php endforeach; ?>
			</div>
			<?php if ( $tamil_mehrer ) : ?>
				<?php // Bedienung erst mit Skript sichtbar (hero.js nimmt hidden weg); ohne Skript steht der erste Beitrag ?>
				<div class="hero__bedienung" data-hero-bedienung hidden>
					<div class="hero__striche" role="group" aria-label="<?php esc_attr_e( 'Beitrag wählen', 'tamil' ); ?>">
						<?php foreach ( $tamil_ids as $tamil_i => $tamil_id ) : ?>
							<?php
							/* translators: 1: Nummer des Beitrags, 2: Zahl der Beiträge, 3: Titel */
							$tamil_label = sprintf( __( 'Beitrag %1$d von %2$d: %3$s', 'tamil' ), $tamil_i + 1, $tamil_zahl, wp_strip_all_tags( html_entity_decode( get_the_title( $tamil_id ), ENT_QUOTES, 'UTF-8' ) ) );
							?>
							<button type="button" class="hero__strich" data-hero-strich="<?php echo (int) $tamil_i; ?>" aria-label="<?php echo esc_attr( $tamil_label ); ?>"<?php echo 0 === $tamil_i ? ' aria-current="true"' : ''; ?>><span></span></button>
						<?php endforeach; ?>
					</div>
					<button type="button" class="hero__pause" data-hero-pause aria-pressed="false" aria-label="<?php esc_attr_e( 'Wechsel anhalten', 'tamil' ); ?>" data-an="<?php esc_attr_e( 'Wechsel anhalten', 'tamil' ); ?>" data-aus="<?php esc_attr_e( 'Wechsel fortsetzen', 'tamil' ); ?>">
						<svg class="hero__pause-halt" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M4 3h3v10H4zM9 3h3v10H9z" fill="currentColor"/></svg>
						<svg class="hero__pause-weiter" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M4.5 2.5v11l9-5.5z" fill="currentColor"/></svg>
					</button>
				</div>
			<?php endif; ?>
		</div>
		<span class="hero__bogen" aria-hidden="true"></span>
	</div>
</section>
