<?php
/**
 * Kopf im Nachrichten-Layout (Theme 4.0.0): dünne dunkle Leiste (Datum, Kanäle), weiße Fläche mit Suche links, Logo
 * mittig und dem Knopf zum WhatsApp-Kanal rechts (nur mit hinterlegter Adresse; kein Newsletter), darunter die mittige
 * Rubrikzeile als eigenes <nav>, die beim Scrollen stehen bleibt, und die Zeile „Neu“ mit den neuesten Schlagzeilen.
 */

defined( 'ABSPATH' ) || exit;

$tamil_items   = tamil_nav_items();
$tamil_dienste = tamil_dienste();
$tamil_social  = tamil_social();
$tamil_neu     = tamil_kopf_neu();
$tamil_kanal   = tamil_opt( 'social_whatsapp' );
$tamil_lupe    = '<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><circle cx="6.8" cy="6.8" r="5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10.6 10.6 14.5 14.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
?>
<header class="kopf">
	<div class="kopfzeile">
		<div class="innen kopfzeile__innen">
			<time class="kopfzeile__datum" datetime="<?php echo esc_attr( wp_date( 'Y-m-d' ) ); ?>"><?php echo esc_html( tamil_heute() ); ?></time>
			<?php if ( $tamil_social ) : ?>
				<ul class="kopfzeile__kanaele" aria-label="<?php esc_attr_e( 'Tamil.de folgen', 'tamil' ); ?>">
					<?php foreach ( $tamil_social as $tamil_s ) : ?>
						<li><a href="<?php echo esc_url( $tamil_s['url'] ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $tamil_s['name'] ); ?></a></li>
					<?php endforeach; ?>
				</ul>
			<?php endif; ?>
		</div>
	</div>
	<div class="innen kopf__mitte">
		<a class="kopf__suche" href="<?php echo esc_url( add_query_arg( 's', '', home_url( '/' ) ) ); ?>"><?php echo $tamil_lupe; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- festes SVG ?><span class="nur-vorlesen"><?php esc_html_e( 'Suche', 'tamil' ); ?></span></a>
		<?php get_template_part( 'template-parts/header/logo', null, array( 'class' => 'kopf__logo' ) ); ?>
		<?php if ( '' !== $tamil_kanal ) : ?>
			<a class="kopf__kanal" href="<?php echo esc_url( $tamil_kanal ); ?>" target="_blank" rel="noopener"><?php esc_html_e( 'WhatsApp-Kanal', 'tamil' ); ?></a>
		<?php else : ?>
			<a class="kopf__kanal" href="<?php echo esc_url( tamil_einreichen_url() ); ?>"><?php esc_html_e( 'Termin einreichen', 'tamil' ); ?></a>
		<?php endif; ?>
	</div>
</header>
<nav class="band" aria-label="<?php esc_attr_e( 'Rubriken', 'tamil' ); ?>">
	<div class="band__innen">
		<?php
		// Logo in der stehenden Zeile: erscheint erst, wenn der Kopf mit dem großen Logo aus dem Bild ist (app.js setzt
		// .band--steht); vorher unsichtbar und nicht fokussierbar.
		get_template_part( 'template-parts/header/logo', null, array( 'class' => 'band__logo' ) );
		?>
		<ul class="band__liste">
			<?php foreach ( $tamil_items as $tamil_item ) : ?>
				<li><a href="<?php echo esc_url( $tamil_item['url'] ); ?>"<?php echo $tamil_item['aktiv'] ? ' aria-current="page"' : ''; ?>><?php echo esc_html( $tamil_item['label'] ); ?></a></li>
			<?php endforeach; ?>
		</ul>
		<details class="mehr">
			<summary><?php esc_html_e( 'Mehr', 'tamil' ); ?></summary>
			<div class="mehr__paneel">
				<form class="suchfeld" role="search" method="get" action="<?php echo esc_url( home_url( '/' ) ); ?>">
					<label class="nur-vorlesen" for="mehr-suche"><?php esc_html_e( 'Suchbegriff', 'tamil' ); ?></label>
					<input id="mehr-suche" type="search" name="s" value="<?php echo esc_attr( get_search_query() ); ?>" placeholder="<?php esc_attr_e( 'Film, Stadt, Fest', 'tamil' ); ?>">
					<button type="submit" class="knopf"><?php esc_html_e( 'Suchen', 'tamil' ); ?></button>
				</form>
				<div class="mehr__spalten">
					<div>
						<p class="mehr__titel" id="mehr-dienste"><?php esc_html_e( 'Dienste', 'tamil' ); ?></p>
						<ul aria-labelledby="mehr-dienste">
							<?php foreach ( $tamil_dienste as $tamil_d ) : ?>
								<li><a href="<?php echo esc_url( $tamil_d['url'] ); ?>"<?php echo $tamil_d['aktiv'] ? ' aria-current="page"' : ''; ?>><?php echo esc_html( $tamil_d['label'] ); ?></a></li>
							<?php endforeach; ?>
						</ul>
					</div>
					<?php if ( $tamil_social ) : ?>
						<div>
							<p class="mehr__titel" id="mehr-folgen"><?php esc_html_e( 'Folgen', 'tamil' ); ?></p>
							<ul aria-labelledby="mehr-folgen">
								<?php foreach ( $tamil_social as $tamil_s ) : ?>
									<li><a href="<?php echo esc_url( $tamil_s['url'] ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $tamil_s['name'] ); ?></a></li>
								<?php endforeach; ?>
							</ul>
						</div>
					<?php endif; ?>
				</div>
			</div>
		</details>
	</div>
</nav>
<?php if ( $tamil_neu ) : ?>
	<nav class="neu" aria-label="<?php esc_attr_e( 'Neueste Beiträge', 'tamil' ); ?>" data-neu>
		<div class="innen neu__innen">
			<strong class="neu__schild"><?php esc_html_e( 'Neu', 'tamil' ); ?></strong>
			<ul class="neu__liste">
				<?php foreach ( $tamil_neu as $tamil_i => $tamil_n ) : ?>
					<li<?php echo $tamil_i ? ' data-neu-weiter' : ''; ?>>
						<time datetime="<?php echo esc_attr( get_the_date( 'Y-m-d', $tamil_n ) ); ?>"><?php echo esc_html( get_the_date( 'j. F Y', $tamil_n ) ); ?></time>
						<a href="<?php echo esc_url( get_permalink( $tamil_n ) ); ?>"><?php echo tamil_titel( $tamil_n ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_titel() ?></a>
					</li>
				<?php endforeach; ?>
			</ul>
			<?php if ( count( $tamil_neu ) > 1 ) : ?>
				<div class="neu__pfeile" hidden>
					<button type="button" data-neu-schritt="-1" aria-label="<?php esc_attr_e( 'Vorherige Schlagzeile', 'tamil' ); ?>"><svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M10 3 5 8l5 5" fill="none" stroke="currentColor" stroke-width="2"/></svg></button>
					<button type="button" data-neu-schritt="1" aria-label="<?php esc_attr_e( 'Nächste Schlagzeile', 'tamil' ); ?>"><svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="m6 3 5 5-5 5" fill="none" stroke="currentColor" stroke-width="2"/></svg></button>
				</div>
			<?php endif; ?>
		</div>
	</nav>
<?php endif; ?>
