<?php
/**
 * Weitersagen: fertige Texte für WhatsApp-Kanal, Instagram und Facebook sowie Bilder im Format für Beitrag und Story,
 * alles aus dem Beitrag selbst (Überschrift, Vorspann, Termin, Schlagwörter, Beitragsbild). Die Redaktion kopiert und
 * lädt herunter; die Website verschickt und veröffentlicht nichts.
 *
 * Seite: Beiträge → „Weitersagen“ unter dem Titel, Link auch im Editor. Die Bilder zeichnet der Browser
 * (assets/weitersagen.js), der Server speichert keine.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Hashtag aus einem Schlagwort („Tamil Nadu“ → „#TamilNadu“); leer, wenn nichts Brauchbares bleibt.
 */
function tamil_site_hashtag( string $wort ): string {
	$teile = preg_split( '/[^\p{L}\p{M}\p{N}]+/u', html_entity_decode( $wort, ENT_QUOTES, 'UTF-8' ), -1, PREG_SPLIT_NO_EMPTY );
	$tag   = implode( '', array_map( static fn( string $t ): string => mb_strtoupper( mb_substr( $t, 0, 1 ) ) . mb_substr( $t, 1 ), (array) $teile ) );
	return '' === $tag || ctype_digit( $tag ) || mb_strlen( $tag ) > 30 ? '' : '#' . $tag;
}

/**
 * Texte und Angaben für das Bild.
 *
 * @return array{whatsapp:string,instagram:string,facebook:string,titel:string,dach:string,zeile:string,bild:string,fokus:string,nachweis:string,farbe:string,hinweis:string}
 */
function tamil_site_weitersagen( WP_Post $post ): array {
	$klar   = static fn( string $t ): string => trim( html_entity_decode( wp_strip_all_tags( $t ), ENT_QUOTES, 'UTF-8' ) );
	$titel  = $klar( get_the_title( $post ) );
	$text   = $klar( (string) get_post_meta( $post->ID, 'standfirst', true ) );
	$text   = '' !== $text ? $text : $klar( $post->post_excerpt );
	$url    = (string) get_permalink( $post );
	$host   = (string) preg_replace( '/^www\./', '', (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
	$termin = '';
	$e      = tamil_site_event( $post->ID );
	if ( $e && '' !== $e['datum'] ) {
		$termin = function_exists( 'tamil_termin_text' ) ? tamil_termin_text( $e['datum'], $e['ende'] ) : $e['datum'];
		$termin = implode( ', ', array_filter( array( $termin, $klar( $e['ort'] ) ) ) );
		$stand  = tamil_site_termin_staende()[ $e['stand'] ] ?? '';
		$termin = '' !== $stand ? $stand . ': ' . $termin : $termin;
	}
	$bild_id = (int) get_post_thumbnail_id( $post );
	$bild    = $bild_id && wp_attachment_is_image( $bild_id ) ? (string) wp_get_attachment_image_url( $bild_id, 'full' ) : '';
	if ( '' !== $bild && function_exists( 'tamil_ist_titelkarte' ) && tamil_ist_titelkarte( $post->ID ) ) {
		$bild = ''; // alte Titelkarte: die Überschrift stünde zweimal im Bild
	}
	$rubrik   = function_exists( 'tamil_hauptkategorie' ) ? tamil_hauptkategorie( $post->ID ) : ( get_the_category( $post->ID )[0] ?? null );
	$kino     = $rubrik instanceof WP_Term && in_array( $rubrik->slug, array( 'kino', 'entertainment' ), true );
	$ernst    = function_exists( 'tamil_ernst' ) && tamil_ernst( $titel . ' ' . $text, $kino );
	$nachweis = '' !== $bild && function_exists( 'tamil_bildnachweis' ) ? $klar( tamil_bildnachweis( $post->ID ) ) : '';
	if ( '' !== $bild && function_exists( 'tamil_ist_symbolbild' ) && tamil_ist_symbolbild( $post->ID, $bild_id ) && false === mb_stripos( $nachweis, 'symbolbild' ) ) {
		$nachweis = trim( __( 'Symbolbild', 'tamil-site' ) . ( '' !== $nachweis ? ', ' . $nachweis : '' ) );
	}

	$tags = array( '#Tamil' );
	foreach ( wp_get_post_tags( $post->ID, array( 'fields' => 'names' ) ) as $name ) {
		$tags[] = tamil_site_hashtag( (string) $name );
	}
	$tags      = array_slice( array_unique( array_filter( $tags ) ), 0, 8 );
	$absaetze  = static fn( array $teile ): string => implode( "\n\n", array_filter( $teile, static fn( string $t ): bool => '' !== $t ) );
	$instagram = $absaetze(
		array(
			$titel,
			$termin,
			$text,
			/* translators: %s: Domain */
			sprintf( __( 'Der ganze Beitrag steht auf %s', 'tamil-site' ), $host ),
			$nachweis,
			implode( ' ', $tags ),
		)
	);
	// Aus der WhatsApp-App kommt keine Herkunft mit; nur die Kennung zeigt in den Lesezahlen, was der Kanal bringt
	$url_wa = tamil_site_funktion_an( 'lesezahlen' ) ? add_query_arg( 'utm_source', 'whatsapp', $url ) : $url;
	return array(
		// Sternchen macht WhatsApp fett; eines im Titel selbst bräche das
		'whatsapp'  => $absaetze( array( '*' . str_replace( '*', '', $titel ) . '*', $termin, $text, $url_wa ) ),
		'instagram' => $instagram,
		'facebook'  => $absaetze( array( $titel, $termin, $text, $url ) ),
		'titel'     => $titel,
		'dach'      => $rubrik instanceof WP_Term ? $klar( $rubrik->name ) : '',
		'zeile'     => $termin,
		'bild'      => $bild,
		'fokus'     => '' !== $bild ? tamil_site_fokus_saeubern( get_post_meta( $bild_id, TAMIL_SITE_FOKUS, true ) ) : '',
		'nachweis'  => $nachweis,
		'farbe'     => $ernst ? '#000000' : '#B52224', // Grund der Bilder ohne Foto
		'hinweis'   => 'publish' === $post->post_status ? '' : __( 'Der Beitrag ist noch nicht veröffentlicht. Der Link funktioniert erst danach.', 'tamil-site' ),
	);
}

function tamil_site_weitersagen_url( int $post_id ): string {
	return admin_url( 'edit.php?page=tamil-weitersagen&beitrag=' . $post_id );
}

/**
 * Seite ohne eigenen Menüpunkt: erreichbar aus der Beitragsliste und dem Editor.
 */
function tamil_site_weitersagen_menue(): void {
	$seite = add_submenu_page( 'edit.php', __( 'Weitersagen', 'tamil-site' ), __( 'Weitersagen', 'tamil-site' ), 'edit_posts', 'tamil-weitersagen', 'tamil_site_weitersagen_seite' );
	if ( $seite ) {
		add_action( 'admin_print_scripts-' . $seite, 'tamil_site_weitersagen_skript' );
	}
}
add_action( 'admin_menu', 'tamil_site_weitersagen_menue' );

/**
 * Beitrag aus der Adresse, sonst der neueste veröffentlichte, den der Benutzer bearbeiten darf.
 */
function tamil_site_weitersagen_beitrag(): ?WP_Post {
	$id = absint( $_GET['beitrag'] ?? 0 ); // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Anzeige, Recht wird geprüft
	if ( ! $id ) {
		$neueste = get_posts(
			array(
				'numberposts' => 1,
				'fields'      => 'ids',
			)
		);
		$id      = (int) ( $neueste[0] ?? 0 );
	}
	$post = $id ? get_post( $id ) : null;
	return $post instanceof WP_Post && 'post' === $post->post_type && current_user_can( 'edit_post', $post->ID ) ? $post : null;
}

function tamil_site_weitersagen_skript(): void {
	$post = tamil_site_weitersagen_beitrag();
	if ( ! $post ) {
		return;
	}
	$js    = 'assets/weitersagen.js';
	$theme = get_template_directory_uri() . '/assets/';
	wp_enqueue_script( 'tamil-site-weitersagen', TAMIL_SITE_URL . $js, array(), TAMIL_SITE_VERSION . '.' . filemtime( TAMIL_SITE_DIR . $js ), true );
	wp_localize_script(
		'tamil-site-weitersagen',
		'tamilWeitersagen',
		array_merge(
			tamil_site_weitersagen( $post ),
			array(
				'name'    => $post->post_name ? $post->post_name : 'beitrag-' . $post->ID,
				'schrift' => $theme . 'fonts/libre-franklin-latin-wght-normal.woff2',
				'tamil'   => $theme . 'fonts/catamaran-tamil.woff2',
				'logo'    => $theme . 'img/wortmarke-weiss-2x.webp',
				'signet'  => $theme . 'img/signatur/ecke.svg',
				'kopiert' => __( 'Kopiert', 'tamil-site' ),
				'fehler'  => __( 'Das Bild ließ sich nicht erzeugen. Bitte die Seite neu laden.', 'tamil-site' ),
			)
		)
	);
}

function tamil_site_weitersagen_seite(): void {
	$post = tamil_site_weitersagen_beitrag();
	echo '<div class="wrap"><h1>' . esc_html__( 'Weitersagen', 'tamil-site' ) . '</h1>';
	if ( ! $post ) {
		echo '<p>' . esc_html__( 'Kein Beitrag gewählt. In der Beitragsliste steht unter jedem Titel „Weitersagen“.', 'tamil-site' ) . '</p></div>';
		return;
	}
	$w = tamil_site_weitersagen( $post );
	/* translators: %s: Titel */
	echo '<p>' . sprintf( esc_html__( 'Texte und Bilder zu %s. Kopieren, anpassen, posten: Die Website verschickt nichts selbst.', 'tamil-site' ), '<a href="' . esc_url( (string) get_edit_post_link( $post->ID ) ) . '"><strong>' . esc_html( $w['titel'] ) . '</strong></a>' ) . '</p>';
	if ( '' !== $w['hinweis'] ) {
		echo '<div class="notice notice-warning inline"><p>' . esc_html( $w['hinweis'] ) . '</p></div>';
	}
	echo '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px;max-width:1200px">';
	foreach ( array(
		'whatsapp'  => __( 'WhatsApp-Kanal', 'tamil-site' ),
		'instagram' => 'Instagram',
		'facebook'  => 'Facebook',
	) as $art => $name ) {
		printf(
			'<div><h2><label for="tamil-ws-%1$s">%2$s</label></h2><textarea id="tamil-ws-%1$s" rows="12" class="widefat">%3$s</textarea><p><button type="button" class="button button-primary" data-kopiere="tamil-ws-%1$s">%4$s</button></p></div>',
			esc_attr( $art ),
			esc_html( $name ),
			esc_textarea( $w[ $art ] ),
			esc_html__( 'Text kopieren', 'tamil-site' )
		);
	}
	echo '</div><h2>' . esc_html__( 'Bilder', 'tamil-site' ) . '</h2>';
	echo '<p>' . ( '' === $w['bild']
		? esc_html__( 'Der Beitrag hat kein eigenes Foto, darum steht hier nur die Überschrift.', 'tamil-site' )
		: esc_html__( 'Bitte nur verwenden, wenn das Foto auch außerhalb der Website gezeigt werden darf.', 'tamil-site' ) ) . '</p>';
	echo '<div style="display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start">';
	foreach ( array(
		'beitrag' => array( __( 'Beitrag (4:5)', 'tamil-site' ), 1080, 1350 ),
		'story'   => array( __( 'Story und Status (9:16)', 'tamil-site' ), 1080, 1920 ),
	) as $art => [ $name, $breite, $hoehe ] ) {
		printf(
			'<figure style="margin:0"><canvas data-format="%1$s" width="%3$d" height="%4$d" style="display:block;width:300px;height:auto;background:#000" role="img" aria-label="%5$s"></canvas><figcaption style="margin:8px 0">%2$s</figcaption><button type="button" class="button" data-lade="%1$s" disabled>%6$s</button></figure>',
			esc_attr( $art ),
			esc_html( $name ),
			(int) $breite,
			(int) $hoehe,
			/* translators: %s: Überschrift */
			esc_attr( sprintf( __( 'Vorschau: Bild mit der Überschrift „%s“', 'tamil-site' ), $w['titel'] ) ),
			esc_html__( 'Bild herunterladen', 'tamil-site' )
		);
	}
	echo '</div></div>';
}

/**
 * Link „Weitersagen“ unter dem Titel in der Beitragsliste.
 *
 * @param array<string,string> $aktionen Aktionen.
 * @param WP_Post              $post     Beitrag.
 * @return array<string,string>
 */
function tamil_site_weitersagen_aktion( $aktionen, $post ): array {
	$aktionen = (array) $aktionen;
	if ( $post instanceof WP_Post && 'post' === $post->post_type && in_array( $post->post_status, array( 'publish', 'future' ), true ) && current_user_can( 'edit_post', $post->ID ) ) {
		$aktionen['tamil_weitersagen'] = '<a href="' . esc_url( tamil_site_weitersagen_url( $post->ID ) ) . '">' . esc_html__( 'Weitersagen', 'tamil-site' ) . '</a>';
	}
	return $aktionen;
}
add_filter( 'post_row_actions', 'tamil_site_weitersagen_aktion', 11, 2 );
