<?php
/**
 * Verzeichnis öffentlich (Festlegung F2): Shortcode [tamil_verzeichnis] mit Suche und Filtern in der Adresse,
 * Profil je Eintrag unter /verzeichnis/<name>/ mit Schema-Auszeichnung, Formulare über ?vz_formular=neu|aenderung.
 *
 * Markup schlicht mit Klassen vz-*; die Gestaltung macht das Theme nach Tor G3. Schalter „verzeichnis“ aus: neutraler
 * Hinweis statt Liste, Profile 404, keine Einträge in der Sitemap. Jeder Eintrag hat ein Bild (Auftraggeber 17.11.):
 * sein Beitragsbild oder ein Symbolbild seiner Art.
 */

defined( 'ABSPATH' ) || exit;

/** Einträge je Seite. */
define( 'TAMIL_SITE_VZ_JE_SEITE', 20 );

function tamil_site_vz_shortcode_anmelden(): void {
	add_shortcode( 'tamil_verzeichnis', 'tamil_site_vz_shortcode' );
}
add_action( 'init', 'tamil_site_vz_shortcode_anmelden' );

function tamil_site_vz_css(): void {
	$css = 'assets/verzeichnis.css';
	wp_enqueue_style( 'tamil-site-verzeichnis', TAMIL_SITE_URL . $css, array(), TAMIL_SITE_VERSION . '.' . filemtime( TAMIL_SITE_DIR . $css ) );
}

/**
 * CSS schon im Kopf laden, wenn die Seite das Verzeichnis oder ein Profil zeigt (sonst springen die Bilder der Liste,
 * weil das CSS erst im Fuß käme). Mit ausgeschaltetem Baustein nie.
 */
function tamil_site_vz_css_frueh(): void {
	if ( ! tamil_site_funktion_an( 'verzeichnis' ) ) {
		return;
	}
	/** Zeigt diese Seite Einträge außerhalb des Shortcodes (Theme: Seite einer Stadt)? */
	if ( apply_filters( 'tamil_site_vz_css_laden', false ) ) {
		tamil_site_vz_css();
		return;
	}
	$post = is_singular() ? get_queried_object() : null;
	if ( is_singular( TAMIL_SITE_VZ_TYP ) || ( $post instanceof WP_Post && has_shortcode( $post->post_content, 'tamil_verzeichnis' ) ) ) {
		tamil_site_vz_css();
	}
}
add_action( 'wp_enqueue_scripts', 'tamil_site_vz_css_frueh' );

/**
 * Ersatzbilder je Art, wenn ein Eintrag kein eigenes Bild hat (assets/img/verzeichnis/, Herkunft und Lizenz in
 * NACHWEIS.md). Sie zeigen nie den Eintrag selbst und tragen darum immer „Symbolbild“.
 *
 * @return array<string,array{datei:string,klein:string,w:int,h:int,alt:string,nachweis:string,quelle:string,lizenz:string}>
 */
function tamil_site_vz_ersatzbilder(): array {
	$firma = array(
		'datei'    => 'firma.webp',
		'klein'    => 'firma-600.webp',
		'w'        => 820,
		'h'        => 461,
		'alt'      => __( 'Symbolbild: Gewürze in Schalen an einem Marktstand', 'tamil-site' ),
		'nachweis' => __( 'Foto: Markusurlaub / Wikimedia Commons, CC BY-SA 4.0, zugeschnitten', 'tamil-site' ),
		'quelle'   => 'https://commons.wikimedia.org/wiki/File:Carmel_Markt_Sep_2018.jpg',
		'lizenz'   => 'https://creativecommons.org/licenses/by-sa/4.0/',
	);
	return array(
		'business'      => $firma,
		'dienstleister' => $firma,
		'verein'        => array(
			'datei'    => 'verein.webp',
			'klein'    => 'verein-600.webp',
			'w'        => 1200,
			'h'        => 800,
			'alt'      => __( 'Symbolbild: eine Gruppe tanzt Bharatanatyam auf einer Bühne', 'tamil-site' ),
			'nachweis' => __( 'Foto: Mohd Zishan / Wikimedia Commons, CC BY-SA 4.0, zugeschnitten', 'tamil-site' ),
			'quelle'   => 'https://commons.wikimedia.org/wiki/File:A_Vibrant_Bharatanatyam_Group_Interpretation.jpg',
			'lizenz'   => 'https://creativecommons.org/licenses/by-sa/4.0/',
		),
		'tempel'        => array(
			'datei'    => 'tempel.webp',
			'klein'    => 'tempel-600.webp',
			'w'        => 1200,
			'h'        => 900,
			'alt'      => __( 'Symbolbild: der Sri-Mayurapathy-Murugan-Tempel in Berlin-Britz mit seinem bunten Turm', 'tamil-site' ),
			'nachweis' => __( 'Foto: Fridolin freudenfett / Wikimedia Commons, CC BY-SA 4.0, zugeschnitten', 'tamil-site' ),
			'quelle'   => 'https://commons.wikimedia.org/wiki/File:Britz_Blaschkoallee_Sri-Mayurapathy-Murugan-Tempel.JPG',
			'lizenz'   => 'https://creativecommons.org/licenses/by-sa/4.0/',
		),
	);
}

/**
 * Bild eines Eintrags: das Beitragsbild, sonst das Ersatzbild seiner Art (gekennzeichnet als Symbolbild). Merkt den
 * Bildnachweis für den Fuß der Seite (Theme: tamil_nachweise()).
 *
 * @param string $wo „liste“ (kleines Bild neben dem Namen) oder „profil“ (großes Bild über den Angaben).
 * @return array{html:string,symbol:bool,nachweis:string} html leer, wenn es weder Beitragsbild noch Ersatzbild gibt.
 */
function tamil_site_vz_bild( int $id, string $wo = 'liste' ): array {
	$sizes  = 'profil' === $wo ? '(min-width: 760px) 720px, 100vw' : '(min-width: 600px) 160px, 112px';
	$thumb  = (int) get_post_thumbnail_id( $id );
	$quelle = '';
	$lizenz = '';
	$aus    = array(
		'html'     => '',
		'symbol'   => false,
		'nachweis' => '',
	);
	if ( $thumb && wp_attachment_is_image( $thumb ) ) {
		$alt             = trim( (string) get_post_meta( $thumb, '_wp_attachment_image_alt', true ) );
		$aus['html']     = (string) wp_get_attachment_image(
			$thumb,
			'profil' === $wo ? 'large' : 'medium_large',
			false,
			array(
				'class'    => 'vz-bild__img',
				'alt'      => '' !== $alt ? $alt : sprintf( /* translators: %s: Name des Eintrags */ __( 'Bild: %s', 'tamil-site' ), get_the_title( $id ) ),
				'sizes'    => $sizes,
				'loading'  => 'lazy',
				'decoding' => 'async',
			)
		);
		$aus['nachweis'] = trim( (string) wp_get_attachment_caption( $thumb ) );
	}
	if ( '' === $aus['html'] ) {
		$art = (string) ( tamil_site_vz_eintrag_werte( $id )['art'] ?? '' );
		$e   = tamil_site_vz_ersatzbilder()[ $art ] ?? tamil_site_vz_ersatzbilder()['business'];
		if ( ! is_readable( TAMIL_SITE_DIR . 'assets/img/verzeichnis/' . $e['datei'] ) ) {
			return $aus;
		}
		$url           = TAMIL_SITE_URL . 'assets/img/verzeichnis/';
		$srcset        = ( is_readable( TAMIL_SITE_DIR . 'assets/img/verzeichnis/' . $e['klein'] ) ? $url . $e['klein'] . ' 600w, ' : '' ) . $url . $e['datei'] . ' ' . (int) $e['w'] . 'w';
		$aus['html']   = sprintf(
			'<img class="vz-bild__img" src="%1$s" srcset="%2$s" sizes="%3$s" width="%4$d" height="%5$d" alt="%6$s" loading="lazy" decoding="async">',
			esc_url( $url . $e['datei'] ),
			esc_attr( $srcset ),
			esc_attr( $sizes ),
			(int) $e['w'],
			(int) $e['h'],
			esc_attr( $e['alt'] )
		);
		$aus['symbol'] = true;
		// „Symbolbild, Foto: …“: in dieser Form erkennt das Theme Präfix, Urheber und Lizenz und verlinkt nur den Urheber.
		$aus['nachweis'] = trim( __( 'Symbolbild,', 'tamil-site' ) . ' ' . $e['nachweis'] );
		$quelle          = (string) ( $e['quelle'] ?? '' );
		$lizenz          = (string) ( $e['lizenz'] ?? '' );
	}
	tamil_site_nachweis_melden( $aus['nachweis'], $quelle, $lizenz );
	return $aus;
}

/**
 * Zeigt das Theme das Beitragsbild des Profils schon selbst (Theme Tamil.de, single.php)? Dann steht im Profil kein
 * zweites; sonst zeigt das Profil Beitragsbild oder Symbolbild.
 */
function tamil_site_vz_theme_zeigt_bild( int $id ): bool {
	return function_exists( 'tamil_bild_zeigbar' ) && tamil_bild_zeigbar( $id );
}

/**
 * Filter aus der Adresse (bereinigt).
 *
 * @return array{suche:string,art:string,kategorie:string,land:string,region:string,stadt:string,seite:int}
 */
function tamil_site_vz_filter(): array {
	// phpcs:disable WordPress.Security.NonceVerification.Recommended -- öffentliche Suche, nur lesend
	$get = static function ( string $k ): string {
		return isset( $_GET[ $k ] ) ? sanitize_text_field( wp_unslash( $_GET[ $k ] ) ) : '';
	};
	$f   = array(
		'suche'     => mb_substr( $get( 'vz_suche' ), 0, 100 ),
		'art'       => sanitize_key( $get( 'vz_art' ) ),
		'kategorie' => sanitize_title( $get( 'vz_kategorie' ) ),
		'land'      => strtoupper( sanitize_key( $get( 'vz_land' ) ) ),
		'region'    => mb_substr( $get( 'vz_region' ), 0, 60 ),
		'stadt'     => mb_substr( $get( 'vz_stadt' ), 0, 100 ),
		'seite'     => max( 1, absint( $get( 'vz_seite' ) ) ),
	);
	// phpcs:enable WordPress.Security.NonceVerification.Recommended
	if ( ! array_key_exists( $f['art'], tamil_site_vz_arten() ) ) {
		$f['art'] = '';
	}
	if ( ! array_key_exists( $f['land'], tamil_site_vz_laender() ) ) {
		$f['land'] = '';
	}
	return $f;
}

/**
 * Abfrage der veröffentlichten Einträge: Premium zuerst, dann nach Name.
 *
 * @param array{suche:string,art:string,kategorie:string,land:string,region:string,stadt:string,seite:int} $f Filter.
 */
function tamil_site_vz_abfrage( array $f ): WP_Query {
	$meta = array(
		'relation' => 'AND',
		'premium'  => array(
			'key'  => '_tamil_vz_premium',
			'type' => 'NUMERIC',
		),
	);
	$zu   = array(
		'art'    => '_tamil_vz_art',
		'land'   => '_tamil_vz_land',
		'region' => '_tamil_vz_bundesland_kanton',
		'stadt'  => '_tamil_vz_stadt',
	);
	foreach ( $zu as $k => $key ) {
		if ( '' !== $f[ $k ] ) {
			$meta[] = array(
				'key'   => $key,
				'value' => $f[ $k ],
			);
		}
	}
	$args = array(
		'post_type'      => TAMIL_SITE_VZ_TYP,
		'post_status'    => 'publish',
		'posts_per_page' => TAMIL_SITE_VZ_JE_SEITE,
		'paged'          => $f['seite'],
		'meta_query'     => $meta, // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_query -- Filter des Verzeichnisses
		'orderby'        => array(
			'premium' => 'DESC',
			'title'   => 'ASC',
		),
	);
	if ( '' !== $f['suche'] ) {
		$args['s'] = $f['suche'];
	}
	if ( '' !== $f['kategorie'] ) {
		$args['tax_query'] = array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_tax_query -- Filter des Verzeichnisses
			array(
				'taxonomy' => TAMIL_SITE_VZ_KATEGORIE,
				'field'    => 'slug',
				'terms'    => $f['kategorie'],
			),
		);
	}
	return new WP_Query( $args );
}

/**
 * Vorhandene Werte eines Feldes bei veröffentlichten Einträgen (für die Auswahl von Bundesland und Stadt).
 *
 * @return array<int,string>
 */
function tamil_site_vz_vorhandene_werte( string $feld ): array {
	global $wpdb;
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- kleine Liste für die Filter
	$werte = $wpdb->get_col( $wpdb->prepare( "SELECT DISTINCT m.meta_value FROM {$wpdb->postmeta} m JOIN {$wpdb->posts} p ON p.ID = m.post_id WHERE p.post_type = %s AND p.post_status = 'publish' AND m.meta_key = %s AND m.meta_value != '' ORDER BY m.meta_value", TAMIL_SITE_VZ_TYP, '_tamil_vz_' . $feld ) );
	return array_map( 'strval', (array) $werte );
}

/**
 * [tamil_verzeichnis]: Liste mit Suche oder – mit ?vz_formular=neu|aenderung – das Formular.
 */
function tamil_site_vz_shortcode(): string {
	if ( ! tamil_site_funktion_an( 'verzeichnis' ) ) {
		return '<div class="vz vz-aus"><p>' . esc_html__( 'Das Verzeichnis steht derzeit nicht zur Verfügung.', 'tamil-site' ) . '</p></div>';
	}
	tamil_site_vz_css();
	// phpcs:disable WordPress.Security.NonceVerification.Recommended -- nur Auswahl der Anzeige
	$formular = isset( $_GET['vz_formular'] ) ? sanitize_key( wp_unslash( $_GET['vz_formular'] ) ) : '';
	$eintrag  = isset( $_GET['vz_eintrag'] ) ? absint( $_GET['vz_eintrag'] ) : 0;
	// phpcs:enable WordPress.Security.NonceVerification.Recommended
	$hier = is_singular() ? (string) get_permalink( get_queried_object_id() ) : home_url( '/' );
	if ( in_array( $formular, array( 'neu', 'aenderung' ), true ) ) {
		return '<div class="vz"><p class="vz-zurueck"><a href="' . esc_url( $hier ) . '">' . esc_html__( 'Zum Verzeichnis', 'tamil-site' ) . '</a></p>'
			. '<h2>' . ( 'neu' === $formular ? esc_html__( 'Eintrag vorschlagen', 'tamil-site' ) : esc_html__( 'Änderung melden', 'tamil-site' ) ) . '</h2>'
			. tamil_site_vz_formular( $formular, $eintrag ) . '</div>';
	}
	$f         = tamil_site_vz_filter();
	$query     = tamil_site_vz_abfrage( $f );
	$gefiltert = '' !== implode( '', array_diff_key( $f, array( 'seite' => 0 ) ) );
	$neu       = add_query_arg( 'vz_formular', 'neu', $hier ) . '#vz-formular';
	// Nur anbieten, was es gibt: eine Auswahl, die immer „Keine Einträge“ ergibt, hilft niemandem. Gewähltes bleibt stehen.
	$belegt = static function ( array $alle, array $da, string $gewaehlt ): array {
		return array_intersect_key( $alle, array_flip( array_merge( $da, array( $gewaehlt ) ) ) );
	};
	$themen = get_terms(
		array(
			'taxonomy' => TAMIL_SITE_VZ_KATEGORIE,
			'fields'   => 'slugs',
		)
	);
	ob_start();
	?>
	<div class="vz">
		<p class="vz-einleitung"><?php esc_html_e( 'Tamilische Geschäfte, Dienstleister, Vereine und Tempel in Deutschland, Österreich und der Schweiz.', 'tamil-site' ); ?> <a href="<?php echo esc_url( $neu ); ?>"><?php esc_html_e( 'Eintrag vorschlagen', 'tamil-site' ); ?></a></p>
		<form class="vz-suche" method="get" action="<?php echo esc_url( $hier ); ?>" role="search">
			<p class="vz-feld">
				<label for="vz-suche"><?php esc_html_e( 'Suche', 'tamil-site' ); ?></label>
				<input type="search" id="vz-suche" name="vz_suche" value="<?php echo esc_attr( $f['suche'] ); ?>">
			</p>
			<?php
			$auswahl = array(
				'art'       => array( __( 'Art', 'tamil-site' ), $belegt( tamil_site_vz_arten(), tamil_site_vz_vorhandene_werte( 'art' ), $f['art'] ) ),
				'kategorie' => array( __( 'Kategorie', 'tamil-site' ), $belegt( tamil_site_vz_kategorie_optionen(), is_array( $themen ) ? $themen : array(), $f['kategorie'] ) ),
				'land'      => array( __( 'Land', 'tamil-site' ), $belegt( tamil_site_vz_laender(), tamil_site_vz_vorhandene_werte( 'land' ), $f['land'] ) ),
				'region'    => array( __( 'Bundesland oder Kanton', 'tamil-site' ), array_combine( tamil_site_vz_vorhandene_werte( 'bundesland_kanton' ), tamil_site_vz_vorhandene_werte( 'bundesland_kanton' ) ) ),
				'stadt'     => array( __( 'Stadt', 'tamil-site' ), array_combine( tamil_site_vz_vorhandene_werte( 'stadt' ), tamil_site_vz_vorhandene_werte( 'stadt' ) ) ),
			);
			foreach ( $auswahl as $k => $def ) :
				if ( ! $def[1] ) {
					continue; // leere Auswahl (z. B. noch kein Eintrag mit Bundesland) nicht zeigen (Prüfung 17.11., P2)
				}
				?>
			<p class="vz-feld">
				<label for="vz-filter-<?php echo esc_attr( $k ); ?>"><?php echo esc_html( $def[0] ); ?></label>
				<select id="vz-filter-<?php echo esc_attr( $k ); ?>" name="vz_<?php echo esc_attr( $k ); ?>">
					<option value=""><?php esc_html_e( 'alle', 'tamil-site' ); ?></option>
					<?php foreach ( (array) $def[1] as $wert => $label ) : ?>
					<option value="<?php echo esc_attr( (string) $wert ); ?>"<?php selected( $f[ $k ], (string) $wert ); ?>><?php echo esc_html( (string) $label ); ?></option>
					<?php endforeach; ?>
				</select>
			</p>
			<?php endforeach; ?>
			<p class="vz-aktion"><button type="submit"><?php esc_html_e( 'Suchen', 'tamil-site' ); ?></button></p>
		</form>
		<?php if ( ! $query->have_posts() ) : ?>
		<p class="vz-leer"><?php esc_html_e( 'Keine Einträge gefunden.', 'tamil-site' ); ?>
			<?php if ( $gefiltert ) : ?>
			<a href="<?php echo esc_url( $hier ); ?>"><?php esc_html_e( 'Alle Einträge zeigen', 'tamil-site' ); ?></a>
			<?php endif; ?>
		</p>
		<?php else : ?>
		<p class="vz-zahl">
			<?php /* translators: %d: Anzahl der Einträge */ ?>
			<?php echo esc_html( sprintf( _n( '%d Eintrag', '%d Einträge', (int) $query->found_posts, 'tamil-site' ), (int) $query->found_posts ) ); ?>
			<?php if ( $gefiltert ) : ?>
			<a href="<?php echo esc_url( $hier ); ?>"><?php esc_html_e( 'Alle Einträge zeigen', 'tamil-site' ); ?></a>
			<?php endif; ?>
		</p>
		<ul class="vz-liste">
			<?php
			foreach ( $query->posts as $post ) {
				echo tamil_site_vz_karte( (int) $post->ID ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- in tamil_site_vz_karte() escapt
			}
			?>
		</ul>
			<?php if ( $query->max_num_pages > 1 ) : ?>
		<nav class="vz-seiten" aria-label="<?php esc_attr_e( 'Seiten', 'tamil-site' ); ?>">
				<?php if ( $f['seite'] > 1 ) : ?>
			<a rel="prev" href="<?php echo esc_url( add_query_arg( 'vz_seite', $f['seite'] - 1 ) ); ?>"><?php esc_html_e( 'Zurück', 'tamil-site' ); ?></a>
				<?php endif; ?>
				<?php if ( $f['seite'] < $query->max_num_pages ) : ?>
			<a rel="next" href="<?php echo esc_url( add_query_arg( 'vz_seite', $f['seite'] + 1 ) ); ?>"><?php esc_html_e( 'Weiter', 'tamil-site' ); ?></a>
				<?php endif; ?>
		</nav>
			<?php endif; ?>
		<?php endif; ?>
	</div>
	<?php
	return (string) ob_get_clean();
}

/**
 * Ein Eintrag als Listenpunkt (Liste und „Weitere Einträge“).
 */
function tamil_site_vz_karte( int $id ): string {
	$premium = tamil_site_vz_premium( $id );
	$bild    = tamil_site_vz_bild( $id );
	ob_start();
	?>
	<li class="vz-eintrag<?php echo $premium ? ' vz-premium' : ''; ?><?php echo '' !== $bild['html'] ? ' vz-mit-bild' : ''; ?>">
		<?php if ( '' !== $bild['html'] ) : ?>
		<a class="vz-bild" href="<?php echo esc_url( (string) get_permalink( $id ) ); ?>" tabindex="-1" aria-hidden="true">
			<?php echo $bild['html']; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- in tamil_site_vz_bild() escapt ?>
			<?php if ( $bild['symbol'] ) : ?>
			<span class="vz-symbolbild"><?php esc_html_e( 'Symbolbild', 'tamil-site' ); ?></span>
			<?php endif; ?>
		</a>
		<?php endif; ?>
		<a class="vz-name" href="<?php echo esc_url( (string) get_permalink( $id ) ); ?>"><?php echo esc_html( get_the_title( $id ) ); ?></a>
		<?php if ( $premium ) : ?>
		<span class="vz-premium-marke"><?php esc_html_e( 'Premium', 'tamil-site' ); ?></span>
		<?php endif; ?>
		<span class="vz-meta"><?php echo esc_html( tamil_site_vz_kurzinfo( $id ) ); ?></span>
	</li>
	<?php
	return (string) ob_get_clean();
}

/**
 * Weitere Einträge zu einem Eintrag: erst dieselbe Stadt, dann dieselbe Kategorie, dann dieselbe Art im selben Land.
 *
 * @return array<int,int>
 */
function tamil_site_vz_weitere( int $id, int $anzahl = 3 ): array {
	$w      = (array) tamil_site_vz_eintrag_werte( $id );
	$leer   = array_fill_keys( array( 'art', 'land', 'region', 'stadt', 'kategorie', 'suche' ), '' ) + array( 'seite' => 1 );
	$stufen = array();
	if ( '' !== ( $w['stadt'] ?? '' ) ) {
		$stufen[] = array(
			'stadt' => $w['stadt'],
			'land'  => $w['land'] ?? '',
		);
	}
	if ( '' !== ( $w['kategorie'] ?? '' ) ) {
		$stufen[] = array( 'kategorie' => $w['kategorie'] );
	}
	if ( '' !== ( $w['art'] ?? '' ) ) {
		$stufen[] = array(
			'art'  => $w['art'],
			'land' => $w['land'] ?? '',
		);
	}
	$aus = array();
	foreach ( $stufen as $stufe ) {
		foreach ( tamil_site_vz_abfrage( array_merge( $leer, $stufe ) )->posts as $post ) {
			if ( (int) $post->ID !== $id ) {
				$aus[ (int) $post->ID ] = (int) $post->ID;
			}
		}
		if ( count( $aus ) >= $anzahl ) {
			break;
		}
	}
	return array_slice( array_values( $aus ), 0, $anzahl );
}

/**
 * Einträge einer Stadt (für die Seite der Stadt im Theme), Premium zuerst. Leer, solange der Baustein aus ist.
 *
 * @param string $slug Name der Stadt als Adressteil, z. B. „muenchen“.
 * @return array{name:string,ids:array<int,int>,gesamt:int,url:string}
 */
function tamil_site_vz_stadt( string $slug, int $anzahl = 6 ): array {
	$aus = array(
		'name'   => '',
		'ids'    => array(),
		'gesamt' => 0,
		'url'    => '',
	);
	if ( '' === $slug || ! tamil_site_funktion_an( 'verzeichnis' ) ) {
		return $aus;
	}
	foreach ( tamil_site_vz_vorhandene_werte( 'stadt' ) as $stadt ) {
		if ( sanitize_title( $stadt ) !== $slug ) {
			continue;
		}
		$leer    = array_fill_keys( array( 'art', 'land', 'region', 'kategorie', 'suche' ), '' );
		$treffer = tamil_site_vz_abfrage(
			array_merge(
				$leer,
				array(
					'stadt' => $stadt,
					'seite' => 1,
				)
			)
		);
		return array(
			'name'   => $stadt,
			'ids'    => array_slice( array_map( 'intval', wp_list_pluck( $treffer->posts, 'ID' ) ), 0, $anzahl ),
			'gesamt' => (int) $treffer->found_posts,
			'url'    => add_query_arg( 'vz_stadt', rawurlencode( $stadt ), tamil_site_vz_seite_url() ),
		);
	}
	return $aus;
}

/**
 * Kategorien als slug → „Art: Name“.
 *
 * @return array<string,string>
 */
function tamil_site_vz_kategorie_optionen(): array {
	$terms = get_terms(
		array(
			'taxonomy'   => TAMIL_SITE_VZ_KATEGORIE,
			'hide_empty' => false,
		)
	);
	$out   = array();
	foreach ( is_array( $terms ) ? $terms : array() as $term ) {
		$art                = (string) get_term_meta( $term->term_id, 'tamil_vz_art', true );
		$out[ $term->slug ] = ( tamil_site_vz_arten()[ $art ] ?? '' ) . ( '' !== $art ? ': ' : '' ) . $term->name;
	}
	return $out;
}

/**
 * „Art · Kategorie · Stadt“.
 */
function tamil_site_vz_kurzinfo( int $id ): string {
	$w     = (array) tamil_site_vz_eintrag_werte( $id );
	$teile = array( tamil_site_vz_arten()[ $w['art'] ?? '' ] ?? '' );
	if ( '' !== ( $w['kategorie'] ?? '' ) ) {
		$term    = get_term_by( 'slug', $w['kategorie'], TAMIL_SITE_VZ_KATEGORIE );
		$teile[] = $term ? $term->name : '';
	}
	$teile[] = (string) ( $w['stadt'] ?? '' );
	return implode( ', ', array_filter( $teile ) );
}

/**
 * Seite mit dem Verzeichnis (für Links aus dem Profil).
 */
function tamil_site_vz_seite_url(): string {
	$seite = get_page_by_path( 'verzeichnis', OBJECT, 'page' );
	return $seite instanceof WP_Post && 'publish' === $seite->post_status ? (string) get_permalink( $seite ) : home_url( '/verzeichnis/' );
}

/**
 * Profil eines Eintrags anstelle des Inhalts (nur Hauptabfrage, Einzelansicht).
 *
 * @param string $inhalt Inhalt.
 */
function tamil_site_vz_profil_inhalt( $inhalt ) {
	if ( ! is_singular( TAMIL_SITE_VZ_TYP ) || ! in_the_loop() || ! is_main_query() || get_the_ID() !== get_queried_object_id() ) {
		return $inhalt;
	}
	return tamil_site_vz_profil( (int) get_the_ID() );
}
add_filter( 'the_content', 'tamil_site_vz_profil_inhalt', 20 );

/**
 * Profil-Markup.
 */
function tamil_site_vz_profil( int $id ): string {
	tamil_site_vz_css();
	$w       = (array) tamil_site_vz_eintrag_werte( $id );
	$premium = tamil_site_vz_premium( $id );
	$zeilen  = array(
		'art'             => __( 'Art', 'tamil-site' ),
		'adresse'         => __( 'Adresse', 'tamil-site' ),
		'telefon'         => __( 'Telefon', 'tamil-site' ),
		'email'           => __( 'E-Mail', 'tamil-site' ),
		'website'         => __( 'Website', 'tamil-site' ),
		'oeffnungszeiten' => __( 'Öffnungszeiten', 'tamil-site' ),
	);
	/**
	 * Zeilen der Angaben im Profil. Ein Theme, das Art und Ort schon über dem Titel zeigt, nimmt „art“ heraus
	 * (sonst steht dieselbe Zeile zweimal, Q2-17).
	 *
	 * @param array<string,string> $zeilen Schlüssel => Beschriftung.
	 * @param int                  $id     Eintrag.
	 */
	$zeilen = (array) apply_filters( 'tamil_site_vz_profil_zeilen', $zeilen, $id );
	ob_start();
	?>
	<div class="vz-profil<?php echo $premium ? ' vz-premium' : ''; ?>">
		<?php
		$bild = tamil_site_vz_theme_zeigt_bild( $id ) ? null : tamil_site_vz_bild( $id, 'profil' );
		if ( $bild && '' !== $bild['html'] ) :
			?>
		<figure class="vz-bild vz-bild--profil">
			<?php echo $bild['html']; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- in tamil_site_vz_bild() escapt ?>
			<?php if ( '' !== $bild['nachweis'] ) : ?>
			<figcaption class="vz-nachweis"><?php echo esc_html( $bild['nachweis'] ); ?></figcaption>
			<?php endif; ?>
		</figure>
		<?php endif; ?>
		<?php if ( $premium ) : ?>
		<p class="vz-premium-marke"><?php esc_html_e( 'Premium', 'tamil-site' ); ?></p>
		<?php endif; ?>
		<?php if ( '' !== ( $w['beschreibung'] ?? '' ) ) : ?>
		<p class="vz-beschreibung"><?php echo nl2br( esc_html( $w['beschreibung'] ) ); ?></p>
		<?php endif; ?>
		<dl class="vz-angaben">
			<?php
			foreach ( $zeilen as $key => $label ) :
				if ( 'adresse' === $key ) {
					$ort  = trim( ( $w['plz'] ?? '' ) . ' ' . ( $w['stadt'] ?? '' ) );
					$wert = implode( ', ', array_filter( array( $w['adresse'] ?? '', $ort, tamil_site_vz_laender()[ $w['land'] ?? '' ] ?? '' ) ) );
				} elseif ( 'art' === $key ) {
					$wert = tamil_site_vz_kurzinfo( $id );
				} else {
					$wert = (string) ( $w[ $key ] ?? '' );
				}
				if ( '' === $wert ) {
					continue;
				}
				?>
			<dt><?php echo esc_html( $label ); ?></dt>
			<dd class="vz-<?php echo esc_attr( $key ); ?>">
				<?php if ( 'telefon' === $key ) : ?>
				<a href="<?php echo esc_url( 'tel:' . preg_replace( '/[^0-9+]/', '', $wert ) ); ?>"><?php echo esc_html( $wert ); ?></a>
				<?php elseif ( 'email' === $key ) : ?>
				<a href="<?php echo esc_url( 'mailto:' . antispambot( $wert ) ); ?>"><?php echo esc_html( antispambot( $wert ) ); ?></a>
				<?php elseif ( 'website' === $key ) : ?>
				<a href="<?php echo esc_url( $wert ); ?>" rel="nofollow noopener"><?php echo esc_html( rtrim( (string) preg_replace( '~^https?://~', '', $wert ), '/' ) ); ?></a>
				<?php else : ?>
					<?php echo nl2br( esc_html( $wert ) ); ?>
					<?php if ( 'adresse' === $key ) : // Link zu OpenStreetMap, kein eingebetteter Dienst ?>
				<a class="vz-karte" href="<?php echo esc_url( 'https://www.openstreetmap.org/search?query=' . rawurlencode( $wert ) ); ?>" target="_blank" rel="noopener nofollow"><?php esc_html_e( 'Auf der Karte ansehen', 'tamil-site' ); ?></a>
					<?php endif; ?>
				<?php endif; ?>
			</dd>
			<?php endforeach; ?>
		</dl>
		<p class="vz-aenderung"><a href="<?php echo esc_url( add_query_arg( array( 'vz_formular' => 'aenderung', 'vz_eintrag' => $id ), tamil_site_vz_seite_url() ) . '#vz-formular' ); // phpcs:ignore WordPress.Arrays.ArrayDeclarationSpacing.AssociativeArrayFound -- kurz ?>"><?php esc_html_e( 'Änderung melden', 'tamil-site' ); ?></a></p>
	</div>
	<?php
	return (string) ob_get_clean();
}

/**
 * Schalter aus: Profile antworten 404.
 */
function tamil_site_vz_aus_404(): void {
	if ( is_singular( TAMIL_SITE_VZ_TYP ) && ! tamil_site_funktion_an( 'verzeichnis' ) ) {
		global $wp_query;
		$wp_query->set_404();
		status_header( 404 );
		nocache_headers();
	}
}
add_action( 'template_redirect', 'tamil_site_vz_aus_404', 2 );

/**
 * Schalter aus: jede öffentliche Abfrage des Beitragstyps (Profil, Archiv, Feed) wird zu 404.
 *
 * @param array<string,mixed> $abfrage Abfragevariablen.
 * @return array<string,mixed>
 */
function tamil_site_vz_aus_anfrage( $abfrage ) {
	if ( is_admin() || ! is_array( $abfrage ) || tamil_site_funktion_an( 'verzeichnis' ) ) {
		return $abfrage;
	}
	$typ = $abfrage['post_type'] ?? '';
	if ( isset( $abfrage[ TAMIL_SITE_VZ_TYP ] ) || TAMIL_SITE_VZ_TYP === $typ || ( is_array( $typ ) && in_array( TAMIL_SITE_VZ_TYP, $typ, true ) ) ) {
		return array( 'error' => '404' );
	}
	return $abfrage;
}
add_filter( 'request', 'tamil_site_vz_aus_anfrage' );

/**
 * Sitemap nur mit eingeschaltetem Schalter.
 *
 * @param array<string,WP_Post_Type> $typen Beitragstypen.
 * @return array<string,WP_Post_Type>
 */
function tamil_site_vz_sitemap( $typen ) {
	if ( ! tamil_site_funktion_an( 'verzeichnis' ) ) {
		unset( $typen[ TAMIL_SITE_VZ_TYP ] );
	}
	return $typen;
}
add_filter( 'wp_sitemaps_post_types', 'tamil_site_vz_sitemap' );

/**
 * Öffnungszeiten in der Form, die Suchmaschinen lesen („Mo–Fr 10–18.30 Uhr“ wird „Mo-Fr 10:00-18:30“). Freitext, der
 * sich nicht eindeutig lesen lässt, ergibt nichts: lieber keine Angabe für Google als eine falsche.
 *
 * @return array<int,string>
 */
function tamil_site_vz_zeiten_schema( string $text ): array {
	$tage  = array(
		'mo' => 'Mo',
		'di' => 'Tu',
		'mi' => 'We',
		'do' => 'Th',
		'fr' => 'Fr',
		'sa' => 'Sa',
		'so' => 'Su',
	);
	$tag   = '(?:mo|di|mi|do|fr|sa|so)(?:ntag|enstag|ttwoch|nnerstag|eitag|mstag|nntag)?\.?';
	$zeit  = '(?:[01]?\d|2[0-4])(?:[:.][0-5]\d)?';
	$kurz  = static fn( string $t ): string => $tage[ substr( $t, 0, 2 ) ];
	$stund = static function ( string $z ): string {
		$teile = preg_split( '/[:.]/', $z );
		return sprintf( '%02d:%02d', (int) $teile[0], (int) ( $teile[1] ?? 0 ) );
	};
	$aus   = array();
	$text  = str_replace( array( '–', '—', ' bis ', 'sonnabend' ), array( '-', '-', '-', 'sa' ), mb_strtolower( $text ) );
	foreach ( (array) preg_split( '/[\r\n;]+/', $text, -1, PREG_SPLIT_NO_EMPTY ) as $zeile ) {
		$zeile = trim( (string) preg_replace( array( '/\s*uhr\b/', '/\s*-\s*/', '/\s+/' ), array( '', '-', ' ' ), $zeile ), ' .,' );
		if ( '' === $zeile || preg_match( "/^$tag(?:-$tag)?:? (?:geschlossen|ruhetag)$/", $zeile ) ) {
			continue;
		}
		if ( ! preg_match( "/^((?:$tag)(?:(?:-|, ?| und )$tag)*):? ($zeit-$zeit(?:(?:, ?| und )$zeit-$zeit)*)$/", $zeile, $m ) ) {
			return array();
		}
		$wann = implode( ',', array_map( static fn( string $g ): string => implode( '-', array_map( $kurz, explode( '-', $g ) ) ), (array) preg_split( '/, ?| und /', $m[1] ) ) );
		foreach ( (array) preg_split( '/, ?| und /', $m[2] ) as $spanne ) {
			$aus[] = $wann . ' ' . implode( '-', array_map( $stund, explode( '-', $spanne ) ) );
		}
	}
	return $aus;
}

/**
 * Schema.org für ein Profil: Geschäft, Organisation oder Gebetsstätte; nur öffentliche Felder.
 *
 * @return array<string,mixed>
 */
function tamil_site_vz_schema( int $id ): array {
	$w       = (array) tamil_site_vz_eintrag_werte( $id );
	$typen   = array(
		'business'      => 'LocalBusiness',
		'dienstleister' => 'LocalBusiness',
		'verein'        => 'Organization',
		'tempel'        => 'PlaceOfWorship',
	);
	$schema  = array(
		'@context' => 'https://schema.org',
		'@type'    => $typen[ $w['art'] ?? '' ] ?? 'Organization',
		'name'     => $w['name'] ?? '',
		'url'      => (string) get_permalink( $id ),
		'address'  => array_filter(
			array(
				'@type'           => 'PostalAddress',
				'streetAddress'   => $w['adresse'] ?? '',
				'postalCode'      => $w['plz'] ?? '',
				'addressLocality' => $w['stadt'] ?? '',
				'addressRegion'   => $w['bundesland_kanton'] ?? '',
				'addressCountry'  => $w['land'] ?? '',
			)
		),
	);
	$weitere = array(
		'description'  => $w['beschreibung'] ?? '',
		'telephone'    => $w['telefon'] ?? '',
		'email'        => $w['email'] ?? '',
		'sameAs'       => $w['website'] ?? '',
		'openingHours' => 'LocalBusiness' === $schema['@type'] ? tamil_site_vz_zeiten_schema( (string) ( $w['oeffnungszeiten'] ?? '' ) ) : array(),
	);
	return array_merge( $schema, array_filter( $weitere ) );
}

function tamil_site_vz_schema_ausgeben(): void {
	if ( ! is_singular( TAMIL_SITE_VZ_TYP ) || ! tamil_site_funktion_an( 'verzeichnis' ) ) {
		return;
	}
	echo '<script type="application/ld+json">' . wp_json_encode( tamil_site_vz_schema( (int) get_queried_object_id() ), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG ) . "</script>\n";
}
add_action( 'wp_head', 'tamil_site_vz_schema_ausgeben', 20 );

/**
 * Seiten mit dem Verzeichnis nie zwischenspeichern (Formular mit Nonce und Zeitstempel).
 *
 * @param bool $nie Bisheriger Wert.
 */
function tamil_site_vz_nie_zwischenspeichern( bool $nie ): bool {
	if ( $nie || ! is_singular() ) {
		return $nie;
	}
	$post = get_queried_object();
	return $post instanceof WP_Post && has_shortcode( $post->post_content, 'tamil_verzeichnis' );
}
add_filter( 'tamil_site_nie_zwischenspeichern', 'tamil_site_vz_nie_zwischenspeichern' );
