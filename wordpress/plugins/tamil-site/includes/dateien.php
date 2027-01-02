<?php
/**
 * Erzeugte Dateien unter festen Adressen: Nachrichten-Sitemap für Google News und Termine als Kalenderdatei.
 *
 *   /news-sitemap.xml      Beiträge der letzten 48 Stunden (Vorgabe von Google News); steht in der robots.txt
 *   /termine.ics           alle kommenden Termine, zum Abonnieren im Kalender auf Handy und Rechner;
 *                          ?stadt=berlin nur die einer Stadt (leer, wenn dort nichts ansteht, damit ein Abo gültig bleibt)
 *   /feste.ics             die nächsten tamilischen Feste als ganze Tage, zum Abonnieren
 *   <Beitrag>?kalender=1   ein einzelner Termin zum Speichern
 *
 * Die Adressen brauchen keine Umschreibregeln: Verglichen wird der Pfad der Anfrage, sobald WordPress geladen ist.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Pfad der Anfrage unterhalb der Website, ohne Schrägstriche am Rand („news-sitemap.xml“).
 */
function tamil_site_datei_pfad(): string {
	$pfad  = (string) wp_parse_url( esc_url_raw( wp_unslash( $_SERVER['REQUEST_URI'] ?? '' ) ), PHP_URL_PATH );
	$basis = (string) wp_parse_url( home_url( '/' ), PHP_URL_PATH );
	if ( '' !== $basis && str_starts_with( $pfad, $basis ) ) {
		$pfad = substr( $pfad, strlen( $basis ) );
	}
	return trim( $pfad, '/' );
}

function tamil_site_dateien_ausliefern(): void {
	switch ( tamil_site_datei_pfad() ) {
		case 'news-sitemap.xml':
			if ( ! tamil_site_indexierbar() ) {
				return; // Testsystem: wie die Sitemap von WordPress nicht vorhanden
			}
			tamil_site_datei_senden( 'application/xml', tamil_site_news_sitemap() );
			break;
		case 'termine.ics':
			$stadt = isset( $_GET['stadt'] ) && is_string( $_GET['stadt'] ) ? sanitize_title( wp_unslash( $_GET['stadt'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- öffentlicher Link, liest nur
			if ( '' !== $stadt && function_exists( 'tamil_staedte_aktuell' ) ) {
				$eine = tamil_staedte_aktuell()[ $stadt ] ?? array();
				tamil_site_datei_senden( 'text/calendar', tamil_site_ics( $eine['termine'] ?? array(), (string) ( $eine['name'] ?? '' ) ), 'termine-' . $stadt . '.ics' );
			}
			$ids = array_map( 'intval', tamil_site_upcoming_events( 200, array( 'fields' => 'ids' ) )->posts );
			tamil_site_datei_senden( 'text/calendar', tamil_site_ics( $ids ), 'termine.ics' );
			break;
		case 'feste.ics':
			tamil_site_datei_senden( 'text/calendar', tamil_site_feste_ics(), 'feste.ics' );
	}
}
add_action( 'parse_request', 'tamil_site_dateien_ausliefern', 1 );

/**
 * @param string $typ    MIME-Typ.
 * @param string $inhalt Inhalt der Datei.
 * @param string $name   Dateiname zum Speichern (leer = im Browser zeigen).
 * @return never
 */
function tamil_site_datei_senden( string $typ, string $inhalt, string $name = '' ): void {
	status_header( 200 );
	header( 'Content-Type: ' . $typ . '; charset=UTF-8' );
	header( 'X-Robots-Tag: noindex' );
	header( 'Cache-Control: public, max-age=300' );
	if ( '' !== $name ) {
		header( 'Content-Disposition: inline; filename="' . $name . '"' );
	}
	echo $inhalt; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- XML bzw. iCalendar, beim Bauen maskiert
	exit;
}

/**
 * Nachrichten-Sitemap nach den Vorgaben von Google News: nur Beiträge der letzten 48 Stunden, höchstens 1000.
 */
function tamil_site_news_sitemap(): string {
	$abfrage = new WP_Query(
		array(
			'post_type'              => 'post',
			'post_status'            => 'publish',
			'has_password'           => false,
			'posts_per_page'         => 1000, // phpcs:ignore WordPress.WP.PostsPerPage.posts_per_page_posts_per_page -- Obergrenze von Google News, praktisch wenige Dutzend
			'no_found_rows'          => true,
			'ignore_sticky_posts'    => true,
			'update_post_term_cache' => false,
			'date_query'             => array(
				array(
					'column' => 'post_date_gmt',
					'after'  => gmdate( 'Y-m-d H:i:s', time() - 2 * DAY_IN_SECONDS ),
				),
			),
		)
	);
	$name    = wp_strip_all_tags( (string) get_bloginfo( 'name' ) );
	$sprache = strtolower( substr( get_locale(), 0, 2 ) );
	$xml     = '<?xml version="1.0" encoding="UTF-8"?>' . "\n" . '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' . "\n";
	foreach ( $abfrage->posts as $post ) {
		$titel = html_entity_decode( wp_strip_all_tags( get_the_title( $post ) ), ENT_QUOTES | ENT_HTML5, 'UTF-8' );
		$xml  .= sprintf(
			"<url><loc>%s</loc><news:news><news:publication><news:name>%s</news:name><news:language>%s</news:language></news:publication><news:publication_date>%s</news:publication_date><news:title>%s</news:title></news:news></url>\n",
			esc_xml( (string) get_permalink( $post ) ),
			esc_xml( html_entity_decode( $name, ENT_QUOTES | ENT_HTML5, 'UTF-8' ) ),
			esc_xml( $sprache ),
			esc_xml( (string) get_post_time( 'c', true, $post ) ),
			esc_xml( $titel )
		);
	}
	return $xml . '</urlset>' . "\n";
}

/**
 * Nachrichten-Sitemap in der robots.txt nennen (nur, wenn die Website in den Index darf; siehe indexierung.php).
 *
 * @param string $ausgabe Bisheriger Inhalt.
 * @param mixed  $oeffentlich Einstellung „Suchmaschinen erlauben“.
 */
function tamil_site_news_sitemap_robots( $ausgabe, $oeffentlich ): string {
	return $oeffentlich && tamil_site_indexierbar() ? rtrim( (string) $ausgabe ) . "\nSitemap: " . home_url( '/news-sitemap.xml' ) . "\n" : (string) $ausgabe;
}
add_filter( 'robots_txt', 'tamil_site_news_sitemap_robots', 20, 2 );

/**
 * Text für iCalendar maskieren (RFC 5545, 3.3.11).
 */
function tamil_site_ics_text( string $text ): string {
	$text = trim( html_entity_decode( wp_strip_all_tags( $text ), ENT_QUOTES | ENT_HTML5, 'UTF-8' ) );
	$text = str_replace( array( '\\', ';', ',' ), array( '\\\\', '\;', '\,' ), $text );
	return (string) preg_replace( '/\r\n|\r|\n/', '\n', $text );
}

/**
 * Zeile auf höchstens 75 Byte umbrechen (RFC 5545, 3.1), ohne ein UTF-8-Zeichen zu zerschneiden.
 */
function tamil_site_ics_zeile( string $zeile ): string {
	$out   = '';
	$rest  = $zeile;
	$platz = 75;
	$bytes = strlen( $rest );
	while ( $bytes > $platz ) {
		$stueck = mb_strcut( $rest, 0, $platz, 'UTF-8' );
		$out   .= $stueck . "\r\n ";
		$rest   = substr( $rest, strlen( $stueck ) );
		$bytes -= strlen( $stueck );
		$platz  = 74; // das Leerzeichen am Anfang zählt mit
	}
	return $out . $rest . "\r\n";
}

/**
 * Anfang einer Kalenderdatei mit dem Namen, unter dem sie im Kalender steht.
 */
function tamil_site_ics_kopf( string $name ): string {
	return "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//tamil.de//Termine//DE\r\nCALSCALE:GREGORIAN\r\nMETHOD:PUBLISH\r\n"
		. tamil_site_ics_zeile( 'X-WR-CALNAME:' . tamil_site_ics_text( $name ) )
		. "REFRESH-INTERVAL;VALUE=DURATION:PT12H\r\nX-PUBLISHED-TTL:PT12H\r\n";
}

/**
 * Die nächsten tamilischen Feste als iCalendar: ganze Tage, die niemanden als beschäftigt zeigen. DTSTAMP ist fest,
 * damit die Datei gleich bleibt, solange sich die Tage nicht ändern.
 */
function tamil_site_feste_ics(): string {
	$host = (string) wp_parse_url( home_url(), PHP_URL_HOST );
	$out  = tamil_site_ics_kopf( __( 'Tamilische Feste', 'tamil-site' ) );
	foreach ( tamil_site_feste( current_time( 'Y-m-d' ) ) as $tag => $f ) {
		$zeilen = array(
			'BEGIN:VEVENT',
			'UID:fest-' . $tag . '@' . $host,
			'DTSTAMP:20270101T000000Z',
			'DTSTART;VALUE=DATE:' . str_replace( '-', '', $tag ),
			'DTEND;VALUE=DATE:' . ( new DateTimeImmutable( $tag ) )->modify( '+1 day' )->format( 'Ymd' ),
			'TRANSP:TRANSPARENT',
			'SUMMARY:' . tamil_site_ics_text( $f['name'] ),
			'DESCRIPTION:' . tamil_site_ics_text( trim( $f['text'] . "\n" . __( 'Tag nach dem Kalender in Tamil Nadu. Tempel und Vereine hier feiern manchmal an einem anderen Tag.', 'tamil-site' ) ) ),
			'END:VEVENT',
		);
		$out   .= implode( '', array_map( 'tamil_site_ics_zeile', $zeilen ) );
	}
	return $out . "END:VCALENDAR\r\n";
}

/**
 * Termine als iCalendar. Ohne Uhrzeit wird es ein ganztägiger Eintrag; mit Beginn, aber ohne Ende steht kein Ende da
 * (nichts erfinden). Zeiten gehen als UTC hinaus, das versteht jeder Kalender.
 *
 * @param int[]  $ids   Beiträge mit Termin.
 * @param string $stadt Name der Stadt für den Titel des Kalenders, leer für alle.
 */
function tamil_site_ics( array $ids, string $stadt = '' ): string {
	$host = (string) wp_parse_url( home_url(), PHP_URL_HOST );
	$name = wp_strip_all_tags( (string) get_bloginfo( 'name' ) ) . ( '' !== $stadt ? ', ' . $stadt : '' );
	/* translators: %s: Name der Website */
	$out = tamil_site_ics_kopf( sprintf( __( 'Termine von %s', 'tamil-site' ), $name ) );
	$utc = new DateTimeZone( 'UTC' );
	foreach ( $ids as $id ) {
		$e     = tamil_site_event( $id );
		$start = $e ? date_create_immutable( $e['datum'], wp_timezone() ) : false;
		if ( ! $start ) {
			continue;
		}
		$ende     = '' !== $e['ende'] ? date_create_immutable( $e['ende'], wp_timezone() ) : false;
		$ende     = $ende && $ende >= $start ? $ende : false;
		$mit_zeit = strlen( $e['datum'] ) > 10 && '00:00' !== $start->format( 'H:i' );
		$zeilen   = array(
			'BEGIN:VEVENT',
			'UID:termin-' . $id . '@' . $host,
			'DTSTAMP:' . (string) get_post_modified_time( 'Ymd\THis\Z', true, $id ),
		);
		if ( $mit_zeit ) {
			$zeilen[] = 'DTSTART:' . $start->setTimezone( $utc )->format( 'Ymd\THis\Z' );
			if ( $ende && strlen( $e['ende'] ) > 10 && $ende > $start ) {
				$zeilen[] = 'DTEND:' . $ende->setTimezone( $utc )->format( 'Ymd\THis\Z' );
			}
		} else {
			$zeilen[] = 'DTSTART;VALUE=DATE:' . $start->format( 'Ymd' );
			$zeilen[] = 'DTEND;VALUE=DATE:' . ( $ende ? $ende : $start )->modify( '+1 day' )->format( 'Ymd' ); // Ende zählt nicht mit
		}
		$stand = tamil_site_termin_staende()[ $e['stand'] ] ?? '';
		if ( '' !== $stand ) {
			$zeilen[] = 'STATUS:CANCELLED'; // auch verschoben: an diesem Tag findet nichts statt
			$zeilen[] = 'SEQUENCE:1';
		}
		$zeilen[] = 'SUMMARY:' . tamil_site_ics_text( ( '' !== $stand ? $stand . ': ' : '' ) . get_the_title( $id ) );
		if ( '' !== $e['ort'] ) {
			$zeilen[] = 'LOCATION:' . tamil_site_ics_text( $e['ort'] );
		}
		$zeilen[] = 'DESCRIPTION:' . tamil_site_ics_text( __( 'Angaben ohne Gewähr, bitte beim Veranstalter prüfen.', 'tamil-site' ) . "\n" . get_permalink( $id ) );
		$zeilen[] = 'URL:' . esc_url_raw( (string) get_permalink( $id ) );
		$zeilen[] = 'END:VEVENT';
		$out     .= implode( '', array_map( 'tamil_site_ics_zeile', $zeilen ) );
	}
	return $out . "END:VCALENDAR\r\n";
}

/**
 * Adresse der Kalenderdatei eines Beitrags; leer, wenn er keinen Termin hat oder der Termin vorbei,
 * abgesagt oder verschoben ist.
 */
function tamil_site_kalender_url( int $post_id ): string {
	$e = tamil_site_event( $post_id );
	if ( ! $e || '' !== $e['stand'] || substr( '' !== $e['ende'] ? max( $e['ende'], $e['datum'] ) : $e['datum'], 0, 10 ) < current_time( 'Y-m-d' ) ) {
		return '';
	}
	return add_query_arg( 'kalender', '1', (string) get_permalink( $post_id ) );
}

function tamil_site_kalender_ausliefern(): void {
	// phpcs:ignore WordPress.Security.NonceVerification.Recommended -- öffentlicher Link, liest nur
	if ( ! isset( $_GET['kalender'] ) || ! is_singular( 'post' ) ) {
		return;
	}
	$post = get_queried_object();
	if ( tamil_site_seo_oeffentlich( $post ) && tamil_site_event( (int) $post->ID ) ) {
		tamil_site_datei_senden( 'text/calendar', tamil_site_ics( array( (int) $post->ID ) ), $post->post_name . '.ics' );
	}
	wp_safe_redirect( (string) get_permalink( $post ), 302 );
	exit;
}
add_action( 'template_redirect', 'tamil_site_kalender_ausliefern', 2 );

/* ---- RSS: Beitragsbild je Eintrag ------------------------------------------------------------- */

/**
 * Namensraum für media:content.
 */
function tamil_site_feed_namensraum(): void {
	echo 'xmlns:media="http://search.yahoo.com/mrss/"' . "\n\t";
}
add_action( 'rss2_ns', 'tamil_site_feed_namensraum' );

/**
 * Beitragsbild mit Nachweis in jeden Eintrag: Nachrichten-Apps und Werkzeuge, die aus dem Feed posten, zeigen es an.
 */
function tamil_site_feed_bild(): void {
	$bild_id = (int) get_post_thumbnail_id();
	$bild    = $bild_id && ! post_password_required() ? wp_get_attachment_image_src( $bild_id, 'large' ) : false;
	if ( ! $bild ) {
		return;
	}
	$nachweis = trim( (string) get_post_meta( (int) get_the_ID(), 'bild_credit', true ) );
	printf(
		"\t\t<media:content url=\"%1\$s\" medium=\"image\">%2\$s</media:content>\n",
		esc_url( $bild[0] ),
		'' !== $nachweis ? '<media:credit>' . esc_html( ent2ncr( wp_strip_all_tags( $nachweis ) ) ) . '</media:credit>' : ''
	);
}
add_action( 'rss2_item', 'tamil_site_feed_bild' );

// Kommentare gibt es auf der Website nicht, ihr Feed muss nicht im Seitenkopf stehen
add_filter( 'feed_links_show_comments_feed', '__return_false' );
