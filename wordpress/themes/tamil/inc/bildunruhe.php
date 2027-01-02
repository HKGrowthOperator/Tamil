<?php
/**
 * Bilder mit viel Schrift oder vielen Kanten (Filmplakate, Flyer, Menschenmengen): Dort ist ein weißer Titel auf dem
 * üblichen Verlauf schwer zu lesen. Die Website misst jedes Bild einmal; unruhige bekommen die Klasse „bild--unruhig“
 * und im CSS einen dunkleren Verlauf unter dem Titel. Am Bild selbst ändert sich nichts.
 */

defined( 'ABSPATH' ) || exit;

/** Ab so viel Prozent harter Kanten gilt ein Bild als unruhig (Porträt 3 bis 9, Flyer 15 bis 26). */
const TAMIL_UNRUHIG_AB = 10;

/**
 * Anteil harter Kanten in den unteren 60 Prozent, dort steht der Titel: Sprünge der Helligkeit über 28 von 255 zwischen
 * Nachbarpunkten, gemessen auf 240 × 135 Punkten.
 *
 * @return float|null Prozent, null bei unlesbarer Datei.
 */
function tamil_bild_kanten( string $pfad ): ?float {
	if ( ! function_exists( 'imagecreatefromstring' ) || ! is_readable( $pfad ) ) {
		return null;
	}
	$roh  = file_get_contents( $pfad ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- lokale Datei der Mediathek
	$bild = false === $roh ? false : @imagecreatefromstring( $roh ); // phpcs:ignore WordPress.PHP.NoSilencedErrors.Discouraged -- defekte Dateien melden sich mit einer Warnung
	if ( ! $bild ) {
		return null;
	}
	$klein = imagecreatetruecolor( 240, 135 );
	imagecopyresampled( $klein, $bild, 0, 0, 0, 0, 240, 135, imagesx( $bild ), imagesy( $bild ) );
	$hart = 0;
	for ( $y = 55; $y < 135; $y++ ) {
		$davor = null;
		for ( $x = 0; $x < 240; $x++ ) {
			$c    = imagecolorat( $klein, $x, $y );
			$grau = ( 299 * ( ( $c >> 16 ) & 0xFF ) + 587 * ( ( $c >> 8 ) & 0xFF ) + 114 * ( $c & 0xFF ) ) / 1000;
			if ( null !== $davor && abs( $grau - $davor ) > 28 ) {
				++$hart;
			}
			$davor = $grau;
		}
	}
	return 100 * $hart / ( 239 * 80 );
}

/**
 * Ist das Bild unruhig? Einmal gemessen, gemerkt im Meta „_tamil_unruhe“; ohne lesbare Fassung „medium“ gilt es als ruhig.
 */
function tamil_bild_unruhig( int $attachment_id ): bool {
	$wert = get_post_meta( $attachment_id, '_tamil_unruhe', true );
	if ( '' === $wert ) {
		$klein = image_get_intermediate_size( $attachment_id, 'medium' );
		$pfad  = is_array( $klein ) && ! empty( $klein['path'] ) ? trailingslashit( wp_get_upload_dir()['basedir'] ) . $klein['path'] : '';
		$wert  = (string) round( '' !== $pfad ? (float) tamil_bild_kanten( $pfad ) : 0, 1 );
		update_post_meta( $attachment_id, '_tamil_unruhe', $wert );
	}
	return (float) $wert >= TAMIL_UNRUHIG_AB;
}

// Bild ersetzt oder neu berechnet: neu messen
add_filter(
	'wp_update_attachment_metadata',
	static function ( $daten, $attachment_id ) {
		delete_post_meta( (int) $attachment_id, '_tamil_unruhe' );
		return $daten;
	},
	10,
	2
);
