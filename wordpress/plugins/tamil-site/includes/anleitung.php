<?php
/**
 * Beiträge → Anleitung: zeigt anleitung.md des Plugins in der Verwaltung. Die Redaktion findet so ohne fremdes Dokument,
 * was es gibt und wo es steht; genannte Seiten sind verlinkt. Gelesen wird nur das Format dieser einen Datei: Absätze
 * und eine Tabelle mit drei Spalten.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Zeilen der Tabelle und Absätze der Anleitung.
 *
 * @return array{absaetze:string[],zeilen:array<int,string[]>}
 */
function tamil_site_anleitung_lesen(): array {
	$text     = (string) file_get_contents( TAMIL_SITE_DIR . 'anleitung.md' ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- eigene Datei
	$absaetze = array();
	$zeilen   = array();
	foreach ( preg_split( '/\n{2,}/', trim( $text ) ) as $block ) {
		if ( ! str_starts_with( $block, '|' ) ) {
			if ( ! str_starts_with( $block, '#' ) ) {
				$absaetze[] = str_replace( "\n", ' ', $block );
			}
			continue;
		}
		foreach ( array_slice( explode( "\n", $block ), 2 ) as $zeile ) {
			$zeilen[] = array_map( static fn( string $z ): string => trim( str_replace( '\|', '|', $z ) ), preg_split( '/(?<!\\\\)\|/', trim( $zeile, '| ' ) ) );
		}
	}
	return array(
		'absaetze' => $absaetze,
		'zeilen'   => $zeilen,
	);
}

/**
 * Genannte Seiten der Verwaltung verlinken, `Beispiele` als Code zeigen.
 */
function tamil_site_anleitung_text( string $text ): string {
	$seiten = array(
		'Startseite der Verwaltung'                      => 'index.php',
		'Beiträge → Kalender'                            => 'edit.php?page=tamil-kalender',
		'Beiträge → Startseite'                          => 'edit.php?page=tamil-startseite',
		'Beiträge → Weitersagen'                         => 'edit.php?page=tamil-weitersagen',
		'Beiträge → Wochenüberblick'                     => 'edit.php?page=tamil-woche',
		'Beiträge → Lesezahlen'                          => tamil_site_funktion_an( 'lesezahlen' ) ? 'edit.php?page=tamil-lesezahlen' : '',
		'Werkzeuge → Umzug und alte Adressen'            => current_user_can( 'manage_options' ) ? 'tools.php?page=tamil-umzug' : '',
		'Einstellungen → Tamil.de Website'               => current_user_can( 'manage_options' ) ? 'options-general.php?page=tamil-site' : '',
		'Werkzeuge → Personenbezogene Daten exportieren' => current_user_can( 'export_others_personal_data' ) ? 'export-personal-data.php' : '',
	);
	$html   = (string) preg_replace( '/`([^`]+)`/', '<code>$1</code>', esc_html( $text ) );
	foreach ( array_filter( $seiten ) as $name => $ziel ) {
		$html = str_replace( $name, '<a href="' . esc_url( admin_url( $ziel ) ) . '">' . $name . '</a>', $html );
	}
	return $html;
}

function tamil_site_anleitung_menu(): void {
	add_posts_page( __( 'Anleitung', 'tamil-site' ), __( 'Anleitung', 'tamil-site' ), 'edit_posts', 'tamil-anleitung', 'tamil_site_anleitung_seite' );
}
add_action( 'admin_menu', 'tamil_site_anleitung_menu', 30 );

function tamil_site_anleitung_seite(): void {
	$inhalt = tamil_site_anleitung_lesen();
	echo '<div class="wrap" style="max-width:62em"><h1>' . esc_html__( 'Anleitung', 'tamil-site' ) . '</h1>';
	foreach ( $inhalt['absaetze'] as $absatz ) {
		echo '<p>' . wp_kses_post( tamil_site_anleitung_text( $absatz ) ) . '</p>';
	}
	foreach ( $inhalt['zeilen'] as $z ) {
		echo '<div class="card" style="max-width:none;margin-top:12px;padding:12px 16px"><h2 style="margin:0 0 4px;font-size:15px">' . esc_html( $z[0] ) . '</h2>';
		echo '<p style="margin:0 0 4px"><strong>' . esc_html__( 'Wo:', 'tamil-site' ) . '</strong> ' . wp_kses_post( tamil_site_anleitung_text( $z[1] ?? '' ) ) . '</p>';
		echo '<p style="margin:0">' . wp_kses_post( tamil_site_anleitung_text( $z[2] ?? '' ) ) . '</p></div>';
	}
	echo '</div>';
}
