<?php
/**
 * Kopf in Tamil-Rot (Theme 4.1.0; Luis, 8.12.2026: „Kopf: Tamil-Rot, Logo weiß“). Ein <header>, der beim Scrollen
 * stehen bleibt, und darunter die schwarze Zeile „Neu“ mit den zwei neuesten Schlagzeilen.
 * Desktop (ab 1024 px): eine Zeile mit weißer Wortmarke, Rubriken, „Mehr“ und Suchfeld; sie bleibt ganz stehen. Datum
 * und Social-Icons (Instagram, Facebook, WhatsApp; seit 4.2.0) stehen rechts in der Zeile „Neu“.
 * Handy und Tablet: oben Wortmarke, Social-Icons und Lupe, darunter die Rubriken zum Wischen; stehen bleibt nur die Zeile mit den
 * Rubriken, links erscheint dann die kleine weiße Wortmarke (app.js setzt .band--steht).
 * Im Band rechts „Mehr“ mit Suche, Diensten und Social.
 */

defined( 'ABSPATH' ) || exit;

$tamil_items   = tamil_nav_items();
$tamil_dienste = tamil_dienste();
$tamil_social  = tamil_social();
$tamil_neu     = tamil_kopf_neu();
$tamil_bald    = $tamil_neu ? '' : tamil_fest_verweis(); // nichts Neues: das nächste Fest, wenn es nah ist
// Beginnt die Seite mit dem Hero (Startseite ohne Probe), liegt die Zeile „Neu“ als dunkles Glas über dessen oberem
// Rand. Die Klasse kommt vom Server und nicht aus einem :has() im CSS: Sonst stünde die Zeile beim ersten Bild noch
// über dem Hero und spränge, sobald <main> eingelesen ist (Layout-Sprung).
$tamil_auswahl = is_front_page() ? tamil_start_auswahl() : array();
$tamil_ueber   = ! empty( $tamil_auswahl['lead'] ) && ! empty( $tamil_auswahl['hero'] ) && '' === tamil_probe();
$tamil_lupe    = '<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><circle cx="6.8" cy="6.8" r="5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10.6 10.6 14.5 14.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
?>
<header class="kopf">
	<div class="innen kopf__zeile">
		<?php
		get_template_part(
			'template-parts/header/logo',
			null,
			array(
				'class' => 'kopf__logo',
				'weiss' => true,
			)
		);
		?>
		<nav class="band" aria-label="<?php esc_attr_e( 'Rubriken', 'tamil' ); ?>">
			<div class="band__innen">
				<?php
				// Kleine weiße Wortmarke in der stehenden Rubrikzeile (Handy und Tablet): erscheint erst, wenn die Zeile mit
				// dem großen Logo aus dem Bild ist (app.js setzt .band--steht); vorher unsichtbar und nicht fokussierbar.
				get_template_part(
					'template-parts/header/logo',
					null,
					array(
						'class' => 'band__logo',
						'weiss' => true,
					)
				);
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
									<?php foreach ( array_filter( $tamil_dienste, static fn( array $d ): bool => empty( $d['haus'] ) ) as $tamil_d ) : ?>
										<li><a href="<?php echo esc_url( $tamil_d['url'] ); ?>"<?php echo $tamil_d['aktiv'] ? ' aria-current="page"' : ''; ?>><?php echo esc_html( $tamil_d['label'] ); ?></a></li>
									<?php endforeach; ?>
								</ul>
							</div>
							<div>
								<p class="mehr__titel" id="mehr-haus">Tamil.de</p>
								<ul aria-labelledby="mehr-haus">
									<?php foreach ( array_filter( $tamil_dienste, static fn( array $d ): bool => ! empty( $d['haus'] ) ) as $tamil_d ) : ?>
										<li><a href="<?php echo esc_url( $tamil_d['url'] ); ?>"<?php echo $tamil_d['aktiv'] ? ' aria-current="page"' : ''; ?>><?php echo esc_html( $tamil_d['label'] ); ?></a></li>
									<?php endforeach; ?>
								</ul>
								<?php if ( $tamil_social ) : ?>
									<p class="mehr__titel" id="mehr-folgen"><?php esc_html_e( 'Folgen', 'tamil' ); ?></p>
									<ul aria-labelledby="mehr-folgen">
										<?php foreach ( $tamil_social as $tamil_s ) : ?>
											<li><a href="<?php echo esc_url( $tamil_s['url'] ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $tamil_s['name'] ); ?></a></li>
										<?php endforeach; ?>
									</ul>
								<?php endif; ?>
							</div>
						</div>
					</div>
				</details>
			</div>
		</nav>
		<div class="kopf__dienst">
			<time class="kopf__datum" datetime="<?php echo esc_attr( wp_date( 'Y-m-d' ) ); ?>"><?php echo esc_html( tamil_heute() ); ?></time>
			<?php tamil_folgen_icons( 'folgen--kopf' ); // Handy und Tablet: Icons links neben der Lupe; am Desktop stehen sie in der Zeile „Neu“ ?>
			<?php // Handy und Tablet: Lupe als Verweis auf die Suchseite; Desktop: das Suchfeld selbst ?>
			<a class="kopf__suche" href="<?php echo esc_url( add_query_arg( 's', '', home_url( '/' ) ) ); ?>" aria-label="<?php esc_attr_e( 'Suche', 'tamil' ); ?>"><?php echo $tamil_lupe; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- festes SVG ?><span><?php esc_html_e( 'Suche', 'tamil' ); ?></span></a>
			<form class="kopf__suchfeld" role="search" aria-label="<?php esc_attr_e( 'Suche im Kopf', 'tamil' ); ?>" method="get" action="<?php echo esc_url( home_url( '/' ) ); ?>">
				<label class="nur-vorlesen" for="kopf-suche"><?php esc_html_e( 'Suchbegriff', 'tamil' ); ?></label>
				<input id="kopf-suche" type="search" name="s" value="<?php echo esc_attr( get_search_query() ); ?>" placeholder="<?php esc_attr_e( 'Suchen', 'tamil' ); ?>">
				<button type="submit" aria-label="<?php esc_attr_e( 'Suchen', 'tamil' ); ?>"><?php echo $tamil_lupe; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- festes SVG ?></button>
			</form>
		</div>
	</div>
	<?php // Schatten unter der stehenden Leiste: blendet beim Scrollen ein (app.js setzt .kopf--gescrollt), sonst unsichtbar ?>
	<span class="kopf__schatten" aria-hidden="true"></span>
</header>
<?php if ( $tamil_neu || '' !== $tamil_bald ) : ?>
	<?php // drei Fassungen je Schlagzeile, am Wortende gekürzt: Handy 26 Zeichen, Tablet und schmaler Desktop 44, ab 1240 px 72 ?>
	<nav class="kopf__neu<?php echo $tamil_ueber ? ' kopf__neu--ueber-bild' : ''; ?>" aria-label="<?php echo esc_attr( $tamil_neu ? __( 'Neueste Beiträge', 'tamil' ) : __( 'Nächstes Fest', 'tamil' ) ); ?>">
		<div class="innen kopf__neu-innen">
			<strong><?php echo esc_html( $tamil_neu ? __( 'Neu', 'tamil' ) : __( 'Bald', 'tamil' ) ); ?></strong>
			<?php echo str_replace( ' class="textlink"', '', $tamil_bald ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_fest_verweis() ?>
			<?php foreach ( $tamil_neu as $tamil_n ) : ?>
				<a href="<?php echo esc_url( get_permalink( $tamil_n ) ); ?>"><?php $tamil_t = html_entity_decode( get_the_title( $tamil_n ), ENT_QUOTES, 'UTF-8' ); ?><span class="neu__kurz"><?php echo tamil_text( tamil_titel_kurz( $tamil_t, 26 ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text() ?></span><span class="neu__lang"><?php echo tamil_text( tamil_titel_kurz( $tamil_t, 44 ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text() ?></span><span class="neu__voll"><?php echo tamil_text( tamil_titel_kurz( $tamil_t, 72 ) ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_text() ?></span></a>
			<?php endforeach; ?>
			<?php // Desktop: rechts das Datum (weicht, wenn die Schlagzeilen den Platz brauchen) und die Social-Icons ?>
			<span class="kopf__neu-rechts"><time class="kopf__neu-datum" datetime="<?php echo esc_attr( wp_date( 'Y-m-d' ) ); ?>"><?php echo esc_html( tamil_heute() ); ?></time></span>
			<?php tamil_folgen_icons( 'folgen--neu' ); ?>
		</div>
	</nav>
<?php endif; ?>
