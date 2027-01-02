<?php
/**
 * Vorschaubild beim Teilen (WhatsApp, Facebook, Telegram) für Beiträge ohne eigenes Foto.
 *
 * Bisher zeigte ein geteilter Link dann immer dasselbe Tempelfoto oder eine alte, dunkelblaue Titelkarte. Jetzt gilt:
 * 1. eigenes Foto des Beitrags (macht das Plugin, includes/seo.php),
 * 2. Foto aus dem Text oder Bild des Films (wie auf der Website, inc/bildkette.php),
 * 3. Karte mit Rubrik und Überschrift auf Tamil-Rot, bei ernsten Meldungen auf Schwarz.
 * Ein Symbolfoto wird nie geteilt, weil in der Vorschau der Hinweis „Symbolbild“ fehlt.
 *
 * Die Karte entsteht beim ersten Aufruf und liegt dann unter uploads/teilenkarten/. Der Name enthält eine Prüfsumme von
 * Rubrik, Überschrift und Farbe: ändert sich etwas, entsteht eine neue Datei (WhatsApp merkt sich Bilder je Adresse) und
 * die alte verschwindet. Fehlt die Bildbibliothek oder ist der Ordner nicht beschreibbar, bleibt das Standardbild.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_TEILENKARTE_STAND = 1;

/**
 * Zeilen einer Überschrift bei fester Schriftgröße und Breite.
 *
 * @param array<int,string> $worte   Wörter der Überschrift.
 * @param int               $groesse Größe in Punkt (GD rechnet mit 96 dpi).
 * @param string            $schrift Pfad der TTF-Datei.
 * @param int               $breite  Höchste Zeilenbreite in Pixeln.
 * @return array<int,string>
 */
function tamil_teilenkarte_zeilen( array $worte, int $groesse, string $schrift, int $breite ): array {
	$zeilen = array();
	$zeile  = '';
	foreach ( $worte as $wort ) {
		$probe  = '' === $zeile ? $wort : $zeile . ' ' . $wort;
		$kasten = imagettfbbox( $groesse, 0, $schrift, $probe );
		if ( '' !== $zeile && $kasten && $kasten[2] - $kasten[0] > $breite ) {
			$zeilen[] = $zeile;
			$zeile    = $wort;
		} else {
			$zeile = $probe;
		}
	}
	$zeilen[] = $zeile;
	return $zeilen;
}

/**
 * Überschrift umbrechen: kurze groß, lange kleiner, höchstens fünf Zeilen. Danach werden die Zeilen gleichmäßig verteilt,
 * damit unten kein einzelnes Wort steht.
 *
 * @param string $titel   Überschrift.
 * @param string $schrift Pfad der TTF-Datei.
 * @return array{groesse:int,zeilen:array<int,string>}
 */
function tamil_teilenkarte_umbruch( string $titel, string $schrift ): array {
	$worte   = (array) preg_split( '/[ \t\r\n]+/', trim( $titel ) );
	$stufen  = array(
		66 => 2,
		54 => 4,
		48 => 4,
		42 => 5,
		36 => 5,
	);
	$groesse = 36;
	$zeilen  = array();
	foreach ( $stufen as $groesse => $hoechstens ) {
		$zeilen = tamil_teilenkarte_zeilen( $worte, $groesse, $schrift, 1056 );
		if ( count( $zeilen ) <= $hoechstens ) {
			break;
		}
	}
	for ( $breite = 1026; $breite >= 480; $breite -= 30 ) {
		$schmal = tamil_teilenkarte_zeilen( $worte, $groesse, $schrift, $breite );
		if ( count( $schmal ) > count( $zeilen ) ) {
			break;
		}
		$zeilen = $schmal;
	}
	if ( count( $zeilen ) > 5 ) {
		$zeilen    = array_slice( $zeilen, 0, 5 );
		$zeilen[4] = rtrim( $zeilen[4], ' ,;:(–-' ) . ' …';
	}
	return array(
		'groesse' => $groesse,
		'zeilen'  => $zeilen,
	);
}

/**
 * Karte zeichnen.
 *
 * @return bool Ob die Datei geschrieben ist.
 */
function tamil_teilenkarte_zeichnen( string $ziel, string $rubrik, string $titel, bool $ernst ): bool {
	$schrift = TAMIL_THEME_DIR . '/assets/fonts/libre-franklin-teilen.ttf';
	$grund   = TAMIL_THEME_DIR . '/assets/img/teilenkarte-' . ( $ernst ? 'schwarz' : 'rot' ) . '.png';
	$roh     = is_readable( $grund ) && is_readable( $schrift ) ? imagecreatefrompng( $grund ) : false;
	if ( ! $roh ) {
		return false;
	}
	$bild = imagecreatetruecolor( 1200, 630 );
	imagecopy( $bild, $roh, 0, 0, 0, 0, 1200, 630 );
	$weiss = (int) imagecolorallocate( $bild, 255, 255, 255 );
	imagettftext( $bild, 21, 0, 72, 92, $weiss, $schrift, $rubrik );
	$umbruch = tamil_teilenkarte_umbruch( $titel, $schrift );
	$hoehe   = (int) round( $umbruch['groesse'] * 1.333 * 1.14 );
	$y       = 122 + (int) round( $umbruch['groesse'] * 1.05 );
	foreach ( $umbruch['zeilen'] as $zeile ) {
		imagettftext( $bild, $umbruch['groesse'], 0, 70, $y, $weiss, $schrift, $zeile );
		$y += $hoehe;
	}
	// Erst unter fremdem Namen schreiben: zwei Aufrufe zugleich dürfen keine halbe Datei ausliefern.
	$neu = $ziel . '.' . wp_rand() . '.tmp';
	return imagejpeg( $bild, $neu, 88 ) && rename( $neu, $ziel ); // phpcs:ignore WordPress.WP.AlternativeFunctions.rename_rename -- eigene Datei im Upload-Ordner
}

/**
 * Adresse der Karte eines Beitrags; zeichnet sie, wenn es sie noch nicht gibt. Leer, wenn das nicht geht.
 */
function tamil_teilenkarte( int $post_id ): string {
	$titel = trim( html_entity_decode( wp_strip_all_tags( get_the_title( $post_id ) ), ENT_QUOTES, 'UTF-8' ) );
	$titel = str_replace( "\u{AD}", '', $titel );
	$kat   = tamil_hauptkategorie( $post_id );
	$name  = $kat ? html_entity_decode( $kat->name, ENT_QUOTES, 'UTF-8' ) : 'Tamil.de';
	// Die Schrift kennt nur lateinische Zeichen; eine Überschrift auf Tamil ergäbe leere Kästen.
	if ( '' === $titel || ! preg_match( '/^[\x{20}-\x{24F}\x{1E00}-\x{1EFF}\x{2010}-\x{2026}\x{20AC}]+$/u', $titel . $name ) || ! function_exists( 'imagettftext' ) ) {
		return '';
	}
	$ernst  = tamil_ernst( $titel . ' ' . get_post_field( 'post_excerpt', $post_id ), in_array( tamil_rubrik_slug( $post_id ), array( 'kino', 'entertainment' ), true ) );
	$ordner = wp_upload_dir();
	if ( ! empty( $ordner['error'] ) ) {
		return '';
	}
	$pfad  = $ordner['basedir'] . '/teilenkarten/';
	$datei = $post_id . '-' . substr( md5( TAMIL_TEILENKARTE_STAND . '|' . $name . '|' . $titel . '|' . (int) $ernst ), 0, 10 ) . '.jpg';
	if ( ! file_exists( $pfad . $datei ) ) {
		if ( ! wp_mkdir_p( $pfad ) || ! wp_is_writable( $pfad ) ) {
			return '';
		}
		tamil_teilenkarte_loeschen( $post_id );
		if ( ! tamil_teilenkarte_zeichnen( $pfad . $datei, $name, $titel, $ernst ) ) {
			return '';
		}
	}
	return $ordner['baseurl'] . '/teilenkarten/' . $datei;
}

/**
 * Karten eines Beitrags löschen (neue Überschrift, Beitrag endgültig gelöscht).
 */
function tamil_teilenkarte_loeschen( int $post_id ): void {
	$ordner  = wp_upload_dir( null, false );
	$dateien = glob( $ordner['basedir'] . '/teilenkarten/' . $post_id . '-*.jpg' );
	foreach ( $dateien ? $dateien : array() as $datei ) {
		wp_delete_file( $datei );
	}
}
add_action( 'deleted_post', 'tamil_teilenkarte_loeschen' );

/**
 * Vorschaubild für das Plugin, wenn der Beitrag kein eigenes Foto hat.
 *
 * @param mixed $bild    Bild aus dem Plugin oder null.
 * @param int   $post_id Beitrag.
 * @return mixed
 */
function tamil_teilenbild_beitrag( $bild, int $post_id ) {
	if ( 'post' !== get_post_type( $post_id ) ) {
		return $bild;
	}
	$wahl = tamil_bildwahl( $post_id );
	if ( 'eigen' === $wahl['art'] ) {
		return $bild;
	}
	$src = $wahl['id'] && ! $wahl['symbol'] ? wp_get_attachment_image_src( $wahl['id'], 'tamil-og' ) : false;
	if ( $src ) {
		return array(
			'url'    => (string) $src[0],
			'width'  => (int) $src[1],
			'height' => (int) $src[2],
			'alt'    => $wahl['alt'],
		);
	}
	$url = tamil_teilenkarte( $post_id );
	return '' === $url ? $bild : array(
		'url'    => $url,
		'width'  => 1200,
		'height' => 630,
		'alt'    => wp_strip_all_tags( get_the_title( $post_id ) ),
	);
}
add_filter( 'tamil_site_seo_beitragsbild', 'tamil_teilenbild_beitrag', 10, 2 );
