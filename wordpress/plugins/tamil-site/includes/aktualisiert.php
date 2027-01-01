<?php
/**
 * „Aktualisiert am …“: wann sich der Inhalt eines Beitrags nach dem Erscheinen wirklich geändert hat.
 *
 * Das Änderungsdatum von WordPress taugt dafür nicht: Es springt bei jedem Speichern, auch wenn nur ein Schlagwort
 * oder ein Bild dazukam. Gemerkt wird deshalb nur, wenn im veröffentlichten Text mindestens zwölf Wörter neu sind (der
 * Radar schreibt Kinolisten fort, die Redaktion trägt etwas nach). Kleine, aber wichtige Änderungen (ein neuer Termin)
 * kennzeichnet die Redaktion mit einem Haken im Kasten „Vorspann und Termin“.
 *
 * Das Theme zeigt das Datum im Artikel; Artikelschema und Open Graph nennen dasselbe.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_AKTUALISIERT_META    = '_tamil_aktualisiert';
const TAMIL_SITE_AKTUALISIERT_WOERTER = 12;

/**
 * Zahl der Wörter, die im neuen Text dazugekommen sind (Auszeichnung zählt nicht, mehrfache Wörter einzeln).
 */
function tamil_site_neue_woerter( string $alt, string $neu ): int {
	$zaehlen = static function ( string $html ): array {
		$text = mb_strtolower( wp_strip_all_tags( str_replace( '<', ' <', strip_shortcodes( $html ) ) ), 'UTF-8' );
		preg_match_all( '/[\p{L}\p{M}\p{N}]+/u', html_entity_decode( $text, ENT_QUOTES | ENT_HTML5, 'UTF-8' ), $m );
		return array_count_values( $m[0] );
	};
	$vorher  = $zaehlen( $alt );
	$summe   = 0;
	foreach ( $zaehlen( $neu ) as $wort => $zahl ) {
		$summe += max( 0, $zahl - ( $vorher[ $wort ] ?? 0 ) );
	}
	return $summe;
}

/**
 * Nach dem Speichern: Stand vorher und nachher vergleichen.
 *
 * @param int     $post_id Beitrag.
 * @param WP_Post $nachher Neuer Stand.
 * @param WP_Post $vorher  Alter Stand.
 */
function tamil_site_aktualisiert_pruefen( $post_id, $nachher, $vorher ): void {
	if ( 'post' !== $nachher->post_type || 'publish' !== $nachher->post_status || 'publish' !== $vorher->post_status ) {
		return;
	}
	// In der ersten Stunde nach dem Erscheinen sind Nachbesserungen normal und keine Nachricht.
	if ( time() - (int) get_post_time( 'U', true, $nachher ) < HOUR_IN_SECONDS ) {
		return;
	}
	if ( tamil_site_neue_woerter( $vorher->post_content, $nachher->post_content ) >= TAMIL_SITE_AKTUALISIERT_WOERTER ) {
		update_post_meta( (int) $post_id, TAMIL_SITE_AKTUALISIERT_META, current_time( 'Y-m-d H:i', true ) );
	}
}
add_action( 'post_updated', 'tamil_site_aktualisiert_pruefen', 10, 3 );

/**
 * Zeitpunkt der letzten inhaltlichen Änderung (Unix-Zeit); 0, wenn es keine gab.
 */
function tamil_site_aktualisiert( int $post_id ): int {
	$wert = (string) get_post_meta( $post_id, TAMIL_SITE_AKTUALISIERT_META, true );
	$ts   = '' !== $wert ? (int) strtotime( $wert . ' UTC' ) : 0;
	return $ts > (int) get_post_time( 'U', true, $post_id ) ? $ts : 0;
}

/**
 * Änderungsdatum für Schema und Open Graph (ISO 8601): die inhaltliche Änderung, sonst das Erscheinen.
 */
function tamil_site_aktualisiert_iso( WP_Post $post ): string {
	$ts = tamil_site_aktualisiert( (int) $post->ID );
	return $ts ? gmdate( 'c', $ts ) : (string) get_post_time( 'c', true, $post );
}

/**
 * Zeile im Kasten „Vorspann und Termin“.
 */
function tamil_site_aktualisiert_feld( WP_Post $post ): void {
	if ( 'publish' !== $post->post_status ) {
		return;
	}
	$ts = tamil_site_aktualisiert( (int) $post->ID );
	echo '<hr><p class="tamil-site-feld"><strong>' . esc_html__( 'Aktualisiert', 'tamil-site' ) . '</strong><br>';
	if ( $ts ) {
		/* translators: %s: Datum mit Uhrzeit */
		echo esc_html( sprintf( __( 'Im Artikel steht „Aktualisiert am %s“.', 'tamil-site' ), wp_date( 'j. F Y, H:i', $ts ) ) ) . '<br>';
		echo '<label><input type="radio" name="tamil_site_aktualisiert" value="" checked> ' . esc_html__( 'so lassen', 'tamil-site' ) . '</label> &nbsp; ';
		echo '<label><input type="radio" name="tamil_site_aktualisiert" value="jetzt"> ' . esc_html__( 'auf jetzt setzen', 'tamil-site' ) . '</label> &nbsp; ';
		echo '<label><input type="radio" name="tamil_site_aktualisiert" value="weg"> ' . esc_html__( 'nicht mehr anzeigen', 'tamil-site' ) . '</label>';
	} else {
		echo '<label><input type="checkbox" name="tamil_site_aktualisiert" value="jetzt"> ' . esc_html__( 'Artikel als „Aktualisiert“ kennzeichnen (Datum von heute)', 'tamil-site' ) . '</label>';
		echo '<br><span class="description">' . esc_html__( 'Bei größeren Ergänzungen im Text geschieht das von selbst.', 'tamil-site' ) . '</span>';
	}
	echo '</p>';
}

/**
 * Auswahl aus dem Kasten übernehmen (Nonce und Rechte prüft tamil_site_save_metabox()).
 */
function tamil_site_aktualisiert_speichern( int $post_id, string $wahl ): void {
	if ( 'jetzt' === $wahl && 'publish' === get_post_status( $post_id ) ) {
		update_post_meta( $post_id, TAMIL_SITE_AKTUALISIERT_META, current_time( 'Y-m-d H:i', true ) );
	} elseif ( 'weg' === $wahl ) {
		delete_post_meta( $post_id, TAMIL_SITE_AKTUALISIERT_META );
	}
}
