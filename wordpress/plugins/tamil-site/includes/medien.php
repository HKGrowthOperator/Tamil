<?php
/**
 * Hochgeladene Fotos: Aufnahmeort entfernen, Fotograf übernehmen.
 *
 *   Aufnahmeort   Handys schreiben die genauen Koordinaten in jedes Foto. Die hochgeladene Datei kann jeder herunterladen,
 *                 und auch die kleinen Fassungen übernehmen die Angaben (WordPress mit Imagick). Bei Fotos aus Wohnungen
 *                 oder von Kindern geht das niemanden etwas an. Deshalb verschwindet der Ort, bevor WordPress die Datei
 *                 verarbeitet; das Bild selbst, Urheber und Copyright bleiben unangetastet.
 *   Fotograf      Steht ein Name in der Datei und fehlt die Beschriftung, wird daraus der Bildnachweis „Foto: …“.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Koordinaten in den Bytes einer JPEG-Datei überschreiben, ohne etwas zu verschieben (EXIF und XMP).
 *
 * @return string Gleich lange Daten; unverändert, wenn kein Ort darin steht oder die Datei nicht lesbar ist.
 */
function tamil_site_jpeg_ohne_ort( string $daten ): string {
	$laenge = strlen( $daten );
	$pos    = 2;
	if ( $laenge < 4 || "\xFF\xD8" !== substr( $daten, 0, 2 ) ) {
		return $daten;
	}
	while ( $pos + 4 <= $laenge && "\xFF" === $daten[ $pos ] ) {
		$marke = ord( $daten[ $pos + 1 ] );
		$gross = unpack( 'n', $daten, $pos + 2 )[1];
		if ( 0xDA === $marke || $gross < 2 || $pos + 2 + $gross > $laenge ) {
			break; // ab hier Bilddaten oder kaputt
		}
		if ( 0xE1 === $marke ) {
			$teil  = substr( $daten, $pos + 4, $gross - 2 );
			$neu   = str_starts_with( $teil, "Exif\0\0" ) ? "Exif\0\0" . tamil_site_exif_ohne_ort( substr( $teil, 6 ) ) : $teil;
			$neu   = str_starts_with( $teil, 'http://ns.adobe.com/' ) ? (string) preg_replace_callback(
				'#(exif:GPS\w+\s*=\s*(["\']))([^"\']*)(\2)|(<exif:GPS(\w+)[^>]*>)([^<]*)(</exif:GPS\6>)#',
				static fn( array $m ): string => isset( $m[5] ) && '' !== $m[5] ? $m[5] . str_repeat( ' ', strlen( $m[7] ) ) . $m[8] : $m[1] . str_repeat( ' ', strlen( $m[3] ) ) . $m[4],
				$teil
			) : $neu;
			$daten = strlen( $neu ) === strlen( $teil ) ? substr_replace( $daten, $neu, $pos + 4, strlen( $teil ) ) : $daten;
		}
		$pos += 2 + $gross;
	}
	return $daten;
}

/**
 * GPS-Verzeichnis eines EXIF-Blocks (TIFF) leeren: alle Werte auf null, Zahl der Einträge auf null.
 */
function tamil_site_exif_ohne_ort( string $tiff ): string {
	$laenge = strlen( $tiff );
	if ( $laenge < 8 || ! in_array( substr( $tiff, 0, 2 ), array( 'II', 'MM' ), true ) ) {
		return $tiff;
	}
	$klein = 'II' === substr( $tiff, 0, 2 );
	$kurz  = static fn( int $p ): int => $p >= 0 && $p + 2 <= $laenge ? unpack( $klein ? 'v' : 'n', $tiff, $p )[1] : 0;
	$lang  = static fn( int $p ): int => $p >= 0 && $p + 4 <= $laenge ? unpack( $klein ? 'V' : 'N', $tiff, $p )[1] : 0;
	$ifd   = $lang( 4 );
	$gps   = 0;
	for ( $i = 0, $n = $kurz( $ifd ); $i < $n; $i++ ) {
		if ( 0x8825 === $kurz( $ifd + 2 + 12 * $i ) ) {
			$gps = $lang( $ifd + 2 + 12 * $i + 8 );
		}
	}
	$zahl = $gps ? $kurz( $gps ) : 0;
	if ( ! $zahl || $gps + 2 + 12 * $zahl > $laenge ) {
		return $tiff;
	}
	$breite = array( 1 => 1, 2 => 1, 3 => 2, 4 => 4, 5 => 8, 6 => 1, 7 => 1, 8 => 2, 9 => 4, 10 => 8, 11 => 4, 12 => 8 ); // phpcs:ignore WordPress.Arrays.ArrayDeclarationSpacing.AssociativeArrayFound -- Bytes je EXIF-Typ
	$neu    = $tiff;
	for ( $i = 0; $i < $zahl; $i++ ) {
		$eintrag = $gps + 2 + 12 * $i;
		$bytes   = ( $breite[ $kurz( $eintrag + 2 ) ] ?? 0 ) * $lang( $eintrag + 4 );
		$ziel    = $lang( $eintrag + 8 );
		if ( $bytes > 4 && $ziel + $bytes <= $laenge ) {
			$neu = substr_replace( $neu, str_repeat( "\0", $bytes ), $ziel, $bytes );
		}
	}
	return substr_replace( $neu, str_repeat( "\0", 2 + 12 * $zahl ), $gps, 2 + 12 * $zahl );
}

/**
 * Jede neue Datei, bevor WordPress sie liest und verkleinert (Mediathek, Editor und REST, also auch der Radar).
 *
 * @param array<string,mixed> $datei Ergebnis des Hochladens: file, url, type.
 * @return array<string,mixed>
 */
function tamil_site_medien_ort_weg( $datei ) {
	$pfad = (string) ( $datei['file'] ?? '' );
	if ( 'image/jpeg' === ( $datei['type'] ?? '' ) && is_file( $pfad ) ) {
		$alt = (string) file_get_contents( $pfad ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- lokale Datei
		$neu = tamil_site_jpeg_ohne_ort( $alt );
		if ( $neu !== $alt ) {
			file_put_contents( $pfad, $neu, LOCK_EX ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_file_put_contents -- eigene Datei, gleich lang
		}
	}
	return $datei;
}
add_filter( 'wp_handle_upload', 'tamil_site_medien_ort_weg', 5 );

/**
 * Nach dem Verarbeiten: Bildnachweis aus den Angaben der Datei, wenn noch keine Beschriftung da ist.
 *
 * @param array<string,mixed> $meta    Angaben des Bildes.
 * @param int                 $bild_id Bild.
 * @param string              $anlass  „create“ beim Hochladen.
 * @return array<string,mixed>
 */
function tamil_site_medien_nachweis( $meta, $bild_id, $anlass = 'create' ) {
	$name = 'create' === $anlass ? tamil_site_medien_fotograf( (array) ( $meta['image_meta'] ?? array() ) ) : '';
	$post = '' !== $name ? get_post( $bild_id ) : null;
	if ( $post && '' === trim( $post->post_excerpt ) ) {
		wp_update_post(
			wp_slash(
				array(
					'ID'           => $bild_id,
					/* translators: %s: Name des Fotografen */
					'post_excerpt' => sprintf( __( 'Foto: %s', 'tamil-site' ), $name ),
				)
			)
		);
	}
	return $meta;
}
add_filter( 'wp_generate_attachment_metadata', 'tamil_site_medien_nachweis', 20, 3 );

/**
 * Fotograf oder Rechteinhaber aus den Angaben der Datei, ohne „©“ und „Foto:“; leer, wenn nichts Brauchbares darin steht.
 *
 * @param array<string,mixed> $angaben image_meta von WordPress.
 */
function tamil_site_medien_fotograf( array $angaben ): string {
	foreach ( array( 'credit', 'copyright' ) as $feld ) {
		$name = trim( wp_strip_all_tags( is_string( $angaben[ $feld ] ?? null ) ? $angaben[ $feld ] : '' ) );
		$name = trim( (string) preg_replace( '/^(?:(?:foto|photo|bild|credit|copyright|\(c\)|©)\s*[:\-]?\s*)+(?:by\s+)?(?:\d{4}(?:\s*[\-–]\s*\d{4})?,?\s+)?/iu', '', $name ) );
		if ( preg_match( '/\p{L}{2,}/u', $name ) && mb_strlen( $name ) <= 120 && ! preg_match( '/^(?:unknown|none|n\/a|user|owner|camera|picasa|all rights reserved)\b/i', $name ) ) {
			return $name;
		}
	}
	return '';
}
