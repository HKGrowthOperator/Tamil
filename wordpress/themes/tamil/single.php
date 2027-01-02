<?php
/**
 * Beitrag in klar2: Dachzeile, Titel, Vorspann, Leiste mit Lesezeit und „Per WhatsApp teilen“; großes Bild (am Handy
 * randlos) mit Nachweis; Text in einer Spalte von höchstens 560 px (am Tablet eine gemeinsame Kante für Kopf, Bild und
 * Text, am Desktop in der Mitte); Termin, Quelle, Schlagworte, Teilen und Redaktion; Werbeplatz 02 ab 1280 px rechts
 * neben der Spalte, von 1024 bis 1279 px nach dem Bild; danach „Weiterlesen“. Ein Vorspann, der nur den Anfang des
 * Texts wiederholt (Altbestand), entfällt.
 */

defined( 'ABSPATH' ) || exit;

get_header();

while ( have_posts() ) :
	the_post();
	$tamil_id      = (int) get_the_ID();
	$tamil_kat     = tamil_hauptkategorie( $tamil_id );
	$tamil_url     = (string) get_permalink();
	$tamil_titel   = get_the_title();
	$tamil_event   = function_exists( 'tamil_site_event' ) ? tamil_site_event( $tamil_id ) : array();
	$tamil_inhalt  = (string) get_post_field( 'post_content', $tamil_id );
	$tamil_ort     = trim( (string) get_post_meta( $tamil_id, 'ort', true ) );
	$tamil_neu     = function_exists( 'tamil_site_aktualisiert' ) ? tamil_site_aktualisiert( $tamil_id ) : 0;
	$tamil_neu     = $tamil_neu && wp_date( 'Y-m-d', $tamil_neu ) > get_the_date( 'Y-m-d' ) ? $tamil_neu : 0; // am selben Tag nicht wiederholen
	$tamil_film    = tamil_kino_film( $tamil_id );
	$tamil_minuten = tamil_lesezeit( $tamil_id );
	$tamil_rand    = function_exists( 'tamil_site_anzeige' ) ? tamil_site_anzeige( 'sidebar', false ) : '';
	// Bild aus der Kette; ein Bild aus dem Text steht schon im Text und wird oben nicht wiederholt
	$tamil_bild   = 'inhalt' === tamil_bildwahl( $tamil_id )['art'] ? '' : tamil_bild(
		$tamil_id,
		array(
			'eager'  => true,
			'klasse' => 'artikel__bild',
			'sizes'  => '(min-width: 1024px) 1040px, (min-width: 600px) 600px, 100vw',
		)
	);
	$tamil_video  = '' !== $tamil_bild ? tamil_nur_video( $tamil_inhalt ) : '';
	$tamil_teilen = array(
		array( 'Facebook', 'https://www.facebook.com/sharer/sharer.php?u=' . rawurlencode( $tamil_url ) ),
		array( 'X', 'https://twitter.com/intent/tweet?url=' . rawurlencode( $tamil_url ) . '&text=' . rawurlencode( $tamil_titel ) ),
		array( 'Telegram', 'https://t.me/share/url?url=' . rawurlencode( $tamil_url ) . '&text=' . rawurlencode( $tamil_titel ) ),
	);
	$tamil_von    = function_exists( 'tamil_site_text_von' ) ? tamil_site_text_von( $tamil_id ) : '';
	$tamil_leiste = array(
		/* translators: %d: Minuten */
		'' !== $tamil_video ? __( 'Video', 'tamil' ) : sprintf( _n( '%d Min. Lesezeit', '%d Min. Lesezeit', $tamil_minuten, 'tamil' ), $tamil_minuten ),
	);
	if ( '' !== $tamil_von ) {
		/* translators: %s: Name */
		array_unshift( $tamil_leiste, sprintf( __( 'Von %s', 'tamil' ), $tamil_von ) );
	}
	if ( '' !== $tamil_ort ) {
		$tamil_leiste[] = $tamil_ort;
	}
	if ( $tamil_film && '' !== $tamil_film['stand'] ) {
		// Stand aus den Kinodaten (Kinowoche), nicht aus dem Änderungsdatum; vorbei ist vorbei.
		$tamil_leiste[] = $tamil_film['stand'];
	}
	?>
	<article <?php post_class( 'artikel' . ( '' !== $tamil_rand ? ' artikel--mit-rand' : '' ) ); ?> data-url="<?php echo esc_url( get_permalink() ); ?>">
		<header class="artikel__kopf">
			<p class="meta">
				<?php if ( $tamil_kat ) : ?>
					<span class="meta__rubrik"><a href="<?php echo esc_url( get_category_link( $tamil_kat ) ); ?>"><?php echo esc_html( $tamil_kat->name ); ?></a></span>
				<?php endif; ?>
				<time datetime="<?php echo esc_attr( get_the_date( 'Y-m-d' ) ); ?>"><?php echo esc_html( get_the_date( 'j. F Y' ) ); ?></time>
				<?php if ( $tamil_neu ) : ?>
					<?php /* translators: %s: Datum */ ?>
					<time class="meta__neu" datetime="<?php echo esc_attr( wp_date( 'c', $tamil_neu ) ); ?>"><?php echo esc_html( sprintf( __( 'Aktualisiert am %s', 'tamil' ), wp_date( 'j. F Y', $tamil_neu ) ) ); ?></time>
				<?php endif; ?>
			</p>
			<h1 class="artikel__titel"><?php echo tamil_zusammen( tamil_text( $tamil_titel ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text() ?></h1>
			<?php $tamil_vorspann = tamil_vorspann_artikel( $tamil_id ); ?>
			<?php if ( '' !== $tamil_vorspann && ! tamil_vorspann_wiederholt_text( $tamil_vorspann, $tamil_inhalt ) ) : ?>
				<p class="artikel__vorspann"><?php echo tamil_text( $tamil_vorspann ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text() ?></p>
			<?php endif; ?>
			<?php $tamil_kritik = function_exists( 'tamil_site_kritik' ) ? tamil_site_kritik( $tamil_id ) : null; ?>
			<?php if ( $tamil_kritik ) : ?>
				<p class="artikel__note"><span class="artikel__note-titel"><?php esc_html_e( 'Unsere Wertung', 'tamil' ); ?></span> <strong><?php echo esc_html( $tamil_kritik['note'] ); ?></strong> <span><?php esc_html_e( 'von 10', 'tamil' ); ?></span><?php echo '' !== $tamil_kritik['wort'] ? ' <span class="artikel__note-wort">' . esc_html( $tamil_kritik['wort'] ) . '</span>' : ''; ?></p>
			<?php endif; ?>
			<div class="artikel__leiste">
				<span><?php echo esc_html( implode( ', ', $tamil_leiste ) ); ?></span>
				<span class="artikel__wege">
					<?php if ( tamil_rezept_ziel( $tamil_id ) ) : ?>
						<a class="artikel__teilen" href="#rezept"><?php esc_html_e( 'Zum Rezept', 'tamil' ); ?></a>
					<?php endif; ?>
					<?php echo tamil_merken_knopf( $tamil_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_merken_knopf() ?>
					<a class="artikel__teilen" href="<?php echo esc_url( tamil_wa_teilen( $tamil_titel, $tamil_url ) ); ?>"><?php esc_html_e( 'Per WhatsApp teilen', 'tamil' ); ?></a>
				</span>
			</div>
			<?php
			// Über die Suche kommen Leser noch lange nach dem Termin hierher: sagen, dass er vorbei ist, und zeigen, was läuft
			$tamil_kino_vorbei = ! empty( $tamil_film['bis'] ) && $tamil_film['bis'] < current_time( 'Y-m-d' );
			if ( ! $tamil_event && ! $tamil_kino_vorbei && tamil_beitrag_vorbei( $tamil_id ) ) { // der Tag steht nur im Text oder fehlt
				$tamil_kino_vorbei = has_category( 'kino', $tamil_id );
				$tamil_text_vorbei = true;
			}
			$tamil_stand = $tamil_event ? (string) ( $tamil_event['stand'] ?? '' ) : '';
			if ( '' !== $tamil_stand || $tamil_kino_vorbei || ! empty( $tamil_text_vorbei ) || ( $tamil_event && tamil_termin_vorbei( (string) $tamil_event['datum'], (string) $tamil_event['ende'] ) ) ) :
				if ( 'abgesagt' === $tamil_stand ) {
					$tamil_satz = __( 'Dieser Termin ist abgesagt.', 'tamil' );
				} elseif ( 'verschoben' === $tamil_stand ) {
					$tamil_satz = __( 'Dieser Termin ist verschoben, ein neuer steht noch nicht fest.', 'tamil' );
				} else {
					$tamil_satz = $tamil_kino_vorbei ? __( 'Diese Spielzeit ist vorbei.', 'tamil' ) : __( 'Dieser Termin ist vorbei.', 'tamil' );
				}
				$tamil_zum_kino = '' === $tamil_stand && $tamil_kino_vorbei;
				?>
				<p class="artikel__vorbei">
					<strong><?php echo esc_html( $tamil_satz ); ?></strong>
					<a href="<?php echo esc_url( tamil_rubrik( $tamil_zum_kino ? 'kino' : 'events' )['url'] ); ?>"><?php echo esc_html( $tamil_zum_kino ? __( 'Was jetzt im Kino läuft', 'tamil' ) : __( 'Was als Nächstes ansteht', 'tamil' ) ); ?></a>
				</p>
			<?php elseif ( tamil_beitrag_alt( $tamil_id ) ) : ?>
				<?php /* translators: %s: Monat und Jahr */ ?>
				<p class="artikel__vorbei"><strong><?php echo esc_html( sprintf( __( 'Dieser Beitrag ist von %s.', 'tamil' ), get_the_date( 'F Y', $tamil_id ) ) ); ?></strong> <?php esc_html_e( 'Manches kann sich seitdem geändert haben.', 'tamil' ); ?></p>
			<?php endif; ?>
			<?php echo tamil_film_hinweis( $tamil_id ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_film_hinweis() ?>
		</header>

		<?php if ( '' !== $tamil_bild ) : ?>
			<figure class="artikel__figur<?php echo '' !== $tamil_video ? ' artikel__figur--video' : ''; ?>">
				<?php echo $tamil_bild; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_bild() ?>
				<?php if ( '' !== $tamil_video ) : ?>
					<div class="video-embed" data-video="<?php echo esc_attr( $tamil_video ); ?>"><button type="button" class="video-load"><?php esc_html_e( 'Video laden', 'tamil' ); ?></button><p class="video-hint"><?php esc_html_e( 'YouTube-Video, wird erst nach Klick geladen (Datenschutz).', 'tamil' ); ?></p></div>
				<?php endif; ?>
				<?php if ( '' !== tamil_bild_nachweis_html( $tamil_id ) ) : ?>
					<figcaption class="artikel__nachweis"><?php echo wp_kses( tamil_bild_nachweis_html( $tamil_id ), tamil_nachweis_kses() ); ?></figcaption>
				<?php endif; ?>
			</figure>
		<?php endif; ?>

		<div class="artikel__haupt">
			<div class="artikel__text">
				<?php
				if ( $tamil_event && ! str_contains( $tamil_inhalt, 'event-box' ) ) {
					get_template_part(
						'template-parts/article/termin',
						null,
						array(
							'post'  => $tamil_id,
							'event' => $tamil_event,
						)
					);
				}
				?>
				<?php if ( '' === $tamil_video ) : ?>
					<div class="inhalt">
						<?php the_content(); ?>
					</div>
				<?php endif; ?>
				<?php
				wp_link_pages(
					array(
						'before' => '<nav class="seiten-links" aria-label="' . esc_attr__( 'Seiten des Beitrags', 'tamil' ) . '">',
						'after'  => '</nav>',
					)
				);
				get_template_part(
					'template-parts/article/quelle',
					null,
					array(
						'post'   => $tamil_id,
						'inhalt' => $tamil_inhalt,
					)
				);
				?>
				<?php $tamil_reihe = function_exists( 'tamil_site_reihe' ) ? tamil_site_reihe( $tamil_id ) : null; ?>
				<?php if ( $tamil_reihe ) : ?>
					<nav class="reihe" aria-labelledby="reihe-titel">
						<?php /* translators: %s: Name der Reihe */ ?>
						<h2 class="reihe__titel" id="reihe-titel"><?php echo esc_html( sprintf( __( 'Reihe: %s', 'tamil' ), $tamil_reihe['name'] ) ); ?></h2>
						<ol>
							<?php foreach ( $tamil_reihe['teile'] as $tamil_teil ) : ?>
								<li>
									<?php if ( $tamil_teil === $tamil_id ) : ?>
										<span aria-current="page"><?php echo esc_html( get_the_title( $tamil_teil ) ); ?></span>
									<?php else : ?>
										<a href="<?php echo esc_url( get_permalink( $tamil_teil ) ); ?>"><?php echo esc_html( get_the_title( $tamil_teil ) ); ?></a>
									<?php endif; ?>
								</li>
							<?php endforeach; ?>
						</ol>
					</nav>
				<?php endif; ?>
				<?php if ( tamil_tags( $tamil_id ) ) : ?>
					<p class="schlagworte">
						<span class="schlagworte__titel"><?php esc_html_e( 'Schlagworte', 'tamil' ); ?></span>
						<?php foreach ( tamil_tags( $tamil_id ) as $tamil_tag ) : ?>
							<a href="<?php echo esc_url( get_tag_link( $tamil_tag ) ); ?>"><?php echo esc_html( $tamil_tag->name ); ?></a>
						<?php endforeach; ?>
					</p>
				<?php endif; ?>
				<div class="teilen" role="group" aria-label="<?php esc_attr_e( 'Teilen', 'tamil' ); ?>">
					<?php // N-10: eine Knopfzeile; WhatsApp gefüllt (meistgenutzt), die anderen als leise Knöpfe gleicher Höhe ?>
					<div class="teilen__zeile">
						<a class="knopf" href="<?php echo esc_url( tamil_wa_teilen( $tamil_titel, $tamil_url ) ); ?>"><?php esc_html_e( 'WhatsApp', 'tamil' ); ?></a>
						<?php foreach ( $tamil_teilen as [ $tamil_name, $tamil_href ] ) : ?>
							<a class="knopf knopf-leise" data-dienst href="<?php echo esc_url( $tamil_href ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $tamil_name ); ?></a>
						<?php endforeach; ?>
						<a class="knopf knopf-leise" data-dienst href="<?php echo esc_url( 'mailto:?subject=' . rawurlencode( $tamil_titel ) . '&body=' . rawurlencode( $tamil_url ), array( 'mailto' ) ); ?>"><?php esc_html_e( 'E-Mail', 'tamil' ); ?></a>
						<button type="button" class="knopf knopf-leise" data-copy="<?php echo esc_attr( $tamil_url ); ?>"><?php esc_html_e( 'Link kopieren', 'tamil' ); ?></button>
						<?php // Auswahl des Handys (Instagram, Signal, Nachrichten …); app.js blendet den Knopf ein, wo es sie gibt ?>
						<button type="button" class="knopf knopf-leise" data-teilen="<?php echo esc_attr( $tamil_url ); ?>" data-titel="<?php echo esc_attr( $tamil_titel ); ?>" aria-label="<?php esc_attr_e( 'Mehr: über eine andere App teilen', 'tamil' ); ?>" hidden><?php esc_html_e( 'Mehr …', 'tamil' ); ?></button>
					</div>
				</div>
				<p class="autor"><strong><?php echo esc_html( tamil_opt( 'autor_name' ) ); ?></strong> <?php echo esc_html( tamil_opt( 'autor_text' ) ); ?>
					<?php $tamil_korrektur = function_exists( 'tamil_site_korrektur_url' ) ? tamil_site_korrektur_url( $tamil_id ) : ''; ?>
					<?php if ( '' !== $tamil_korrektur ) : ?>
						<a class="autor__fehler" href="<?php echo esc_url( $tamil_korrektur ); ?>" rel="nofollow"><?php esc_html_e( 'Fehler gefunden? Schreibt uns.', 'tamil' ); ?></a>
					<?php endif; ?>
				</p>
			</div>
			<?php
			if ( '' !== $tamil_rand ) :
				?>
				<div class="artikel__rand"><?php echo $tamil_rand; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- Werbeplatz aus dem Plugin (benannter Bereich „Anzeige: Half Page“), dort escapt ?></div>
			<?php endif; ?>
		</div>
	</article>
	<?php tamil_leaderboard( 'innen anzeige-zwischen' ); ?>

	<?php $tamil_related = tamil_related( $tamil_id, 4 ); ?>
	<?php if ( $tamil_related ) : ?>
		<section class="weiterlesen innen" aria-labelledby="weiterlesen-titel">
			<div class="block-kopf">
				<h2 class="block-titel" id="weiterlesen-titel"><?php esc_html_e( 'Weiterlesen', 'tamil' ); ?></h2>
				<?php if ( $tamil_kat ) : ?>
					<?php /* translators: %s: Rubrik */ ?>
					<a class="textlink" href="<?php echo esc_url( get_category_link( $tamil_kat ) ); ?>"><?php echo esc_html( sprintf( __( 'Mehr aus %s', 'tamil' ), $tamil_kat->name ) ); ?></a>
				<?php endif; ?>
			</div>
			<div class="neben karten karten--reihe">
				<?php
				foreach ( $tamil_related as $tamil_r ) {
					echo tamil_anr_stueck( $tamil_r ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_anr_stueck()
				}
				?>
			</div>
		</section>
	<?php endif; ?>
	<?php
endwhile;

get_footer();
