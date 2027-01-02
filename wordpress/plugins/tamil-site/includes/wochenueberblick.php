<?php
/**
 * Beiträge → Wochenüberblick: ein fertiger Text für WhatsApp-Kanal, Instagram und Facebook mit allem, was in den
 * nächsten sieben Tagen läuft (Filme mit Städten, Termine, Feste), und den neuen Beiträgen der letzten sieben Tage. Alles kommt
 * aus den Beiträgen; die Redaktion kopiert und kürzt, die Website verschickt nichts.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Inhalt des Überblicks.
 *
 * @param int $tage Zeitraum ab heute, zugleich das Alter der neuen Beiträge.
 * @return array{von:string,bis:string,filme:array<int,array{text:string,url:string}>,termine:array<int,array{text:string,url:string}>,feste:array<int,array{text:string,url:string}>,neu:array<int,array{text:string,url:string}>}
 */
function tamil_site_woche( int $tage = 7 ): array {
	$klar   = static fn( string $t ): string => trim( str_replace( '*', '', html_entity_decode( wp_strip_all_tags( $t ), ENT_QUOTES, 'UTF-8' ) ) );
	$heute  = current_datetime();
	$bis    = $heute->modify( '+' . ( $tage - 1 ) . ' days' );
	$ende   = $bis->format( 'Y-m-d' );
	$aus    = array(
		'von'     => $heute->format( 'Y-m-d' ),
		'bis'     => $ende,
		'filme'   => array(),
		'termine' => array(),
		'feste'   => array(),
		'neu'     => array(),
	);
	$belegt = array();
	foreach ( function_exists( 'tamil_kino_filme' ) ? tamil_kino_filme( 20 ) : array() as $f ) {
		$belegt[] = (int) $f['post'];
		$staedte  = array();
		foreach ( (array) ( $f['fakten']['kinos'] ?? array() ) as $k ) {
			$tage_hier = array_filter( array_map( static fn( $t ): string => substr( (string) $t, 0, 10 ), (array) ( $k['termine'] ?? array() ) ), static fn( string $t ): bool => $t >= $aus['von'] && $t <= $ende );
			$laeuft    = ! empty( $k['termine'] ) ? (bool) $tage_hier : ( (string) ( $k['von'] ?? '' ) <= $ende && ( empty( $k['bis'] ) || (string) $k['bis'] >= $aus['von'] ) );
			$stadt     = trim( (string) ( $k['stadt'] ?? '' ) );
			if ( $laeuft && '' !== $stadt ) {
				$staedte[ $stadt ] = true;
			}
		}
		if ( $staedte ) {
			$namen = array_keys( $staedte );
			sort( $namen, SORT_LOCALE_STRING );
			$aus['filme'][] = array(
				'text' => $klar( (string) $f['film'] ) . ': ' . implode( ', ', $namen ),
				'url'  => (string) $f['link'],
			);
		}
	}
	// Abgesagtes und Verschobenes wird nicht empfohlen
	foreach ( tamil_site_termine_sicher( 60 ) as $id ) {
		$e = tamil_site_event( $id );
		if ( ! $e || substr( $e['datum'], 0, 10 ) > $ende ) {
			continue;
		}
		$belegt[] = $id;
		$beginn   = date_create_immutable( $e['datum'], wp_timezone() );
		if ( ! $beginn ) {
			continue;
		}
		$uhr              = strlen( $e['datum'] ) > 10 && '00:00' !== $beginn->format( 'H:i' ) ? ', ' . $beginn->format( 'H:i' ) . ' Uhr' : '';
		$aus['termine'][] = array(
			'text' => $beginn->format( 'Y-m-d' ) < $aus['von'] ? sprintf( /* translators: 1: Titel, 2: Ort */ __( 'läuft: %1$s%2$s', 'tamil-site' ), $klar( get_the_title( $id ) ), '' !== $e['ort'] ? ', ' . $klar( $e['ort'] ) : '' ) : wp_date( 'D j.n.', $beginn->getTimestamp() ) . $uhr . ': ' . $klar( get_the_title( $id ) ) . ( '' !== $e['ort'] ? ', ' . $klar( $e['ort'] ) : '' ),
			'url'  => (string) get_permalink( $id ),
		);
	}
	foreach ( tamil_site_feste( $aus['von'] ) as $tag => $f ) {
		if ( $tag <= $ende ) {
			$aus['feste'][] = array(
				'text' => wp_date( 'D j.n.', (int) ( new DateTimeImmutable( $tag . ' 12:00', wp_timezone() ) )->getTimestamp() ) . ': ' . $klar( $f['name'] ),
				'url'  => home_url( '/feste/' ),
			);
		}
	}
	$neu = get_posts(
		array(
			'numberposts'  => 8,
			'has_password' => false,
			'exclude'      => $belegt,
			'date_query'   => array( array( 'after' => $heute->modify( '-' . $tage . ' days' )->format( 'Y-m-d H:i:s' ) ) ),
		)
	);
	foreach ( $neu as $post ) {
		$aus['neu'][] = array(
			'text' => $klar( get_the_title( $post ) ),
			'url'  => (string) get_permalink( $post ),
		);
	}
	return $aus;
}

/**
 * Der Überblick als Text.
 *
 * @param array<string,mixed> $w     Ergebnis von tamil_site_woche().
 * @param bool                $links Unter jeder Zeile die Adresse (WhatsApp, Facebook); Instagram zeigt keine Links.
 * @param bool                $fett  Überschriften in Sternchen (WhatsApp macht sie fett).
 */
function tamil_site_woche_text( array $w, bool $links = true, bool $fett = true ): string {
	$kopf = static fn( string $t ): string => $fett ? '*' . $t . '*' : $t;
	$host = (string) preg_replace( '/^www\./', '', (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
	$tag  = static fn( string $d, string $form ): string => (string) wp_date( $form, (int) strtotime( $d . ' 12:00' ) );
	/* translators: 1: erster Tag, 2: letzter Tag */
	$teile = array( $kopf( sprintf( __( 'Die Woche auf Tamil.de: %1$s bis %2$s', 'tamil-site' ), $tag( $w['von'], 'j. F' ), $tag( $w['bis'], 'j. F' ) ) ) );
	$utm   = $fett && tamil_site_funktion_an( 'lesezahlen' );
	foreach ( array(
		'filme'   => __( 'Im Kino', 'tamil-site' ),
		'termine' => __( 'Events und Termine', 'tamil-site' ),
		'feste'   => __( 'Tamilische Feste', 'tamil-site' ),
		'neu'     => __( 'Neu auf Tamil.de', 'tamil-site' ),
	) as $art => $name ) {
		if ( ! $w[ $art ] ) {
			continue;
		}
		$zeilen  = array_map( static fn( array $z ): string => '• ' . $z['text'] . ( $links ? "\n" . ( $utm ? add_query_arg( 'utm_source', 'whatsapp', $z['url'] ) : $z['url'] ) : '' ), $w[ $art ] );
		$teile[] = $kopf( $name ) . "\n" . implode( "\n", $zeilen );
	}
	if ( ! $links ) {
		/* translators: %s: Domain */
		$teile[] = sprintf( __( 'Zeiten, Tickets und alle Beiträge auf %s', 'tamil-site' ), $host ) . "\n\n#Tamil";
	}
	return implode( "\n\n", $teile );
}

function tamil_site_woche_menue(): void {
	$seite = add_submenu_page( 'edit.php', __( 'Wochenüberblick', 'tamil-site' ), __( 'Wochenüberblick', 'tamil-site' ), 'edit_others_posts', 'tamil-woche', 'tamil_site_woche_seite' );
	if ( $seite ) {
		add_action(
			'admin_print_scripts-' . $seite,
			static function (): void {
				$js = 'assets/weitersagen.js'; // Kopierknöpfe; ohne Bildflächen zeichnet das Skript nichts
				wp_enqueue_script( 'tamil-site-weitersagen', TAMIL_SITE_URL . $js, array(), TAMIL_SITE_VERSION . '.' . filemtime( TAMIL_SITE_DIR . $js ), true );
				wp_localize_script( 'tamil-site-weitersagen', 'tamilWeitersagen', array( 'kopiert' => __( 'Kopiert', 'tamil-site' ) ) );
			}
		);
	}
}
add_action( 'admin_menu', 'tamil_site_woche_menue' );

function tamil_site_woche_seite(): void {
	$w = tamil_site_woche();
	echo '<div class="wrap"><h1>' . esc_html__( 'Wochenüberblick', 'tamil-site' ) . '</h1>';
	echo '<p>' . esc_html__( 'Alles, was in den nächsten sieben Tagen läuft, und die neuen Beiträge der letzten sieben Tage, als fertiger Text. Kopieren, kürzen, posten: Die Website verschickt nichts selbst.', 'tamil-site' ) . '</p>';
	if ( ! $w['filme'] && ! $w['termine'] ) {
		echo '<div class="notice notice-info inline"><p>' . esc_html__( 'In den nächsten sieben Tagen steht kein Film und kein Termin auf der Website.', 'tamil-site' ) . '</p></div>';
	}
	echo '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px;max-width:1200px">';
	foreach ( array(
		'whatsapp'  => array( __( 'WhatsApp-Kanal', 'tamil-site' ), tamil_site_woche_text( $w ) ),
		'instagram' => array( 'Instagram', tamil_site_woche_text( $w, false, false ) ),
		'facebook'  => array( 'Facebook', tamil_site_woche_text( $w, true, false ) ),
	) as $art => [ $name, $text ] ) {
		printf(
			'<div><h2><label for="tamil-wo-%1$s">%2$s</label></h2><textarea id="tamil-wo-%1$s" rows="22" class="widefat">%3$s</textarea><p><button type="button" class="button button-primary" data-kopiere="tamil-wo-%1$s">%4$s</button></p></div>',
			esc_attr( $art ),
			esc_html( $name ),
			esc_textarea( $text ),
			esc_html__( 'Text kopieren', 'tamil-site' )
		);
	}
	echo '</div></div>';
}
