<?php
/**
 * Texte zum Altbestand (daten/altbestand.json): Die alte Seite hatte keine Vorspänne; Karten und Artikel zeigten den
 * abgeschnittenen Anfang des Texts. Der Schritt setzt Vorspänne, die nur sagen, was im Artikel steht, ersetzt
 * nichtssagende Überschriften („Wichtige Informationen“) und gliedert lange Texte mit Zwischenüberschriften.
 *
 * Was die Redaktion geändert hat, bleibt: Ein Vorspann wird nur gesetzt, wenn keiner da ist oder er bloß den Textanfang
 * wiederholt, eine Überschrift nur ersetzt, wenn sie noch genau so dasteht, und ein Text nur gegliedert, wenn er keine
 * eigenen Zwischenüberschriften hat. Adresse und Datum bleiben, der Beitrag gilt nicht als aktualisiert.
 */

defined( 'ABSPATH' ) || exit;

/**
 * @return array<string,array{titel?:string[],vorspann?:string,zwischen?:array<int,string[]>,weg?:string,anhang?:string[],absatz?:string[],ersetzen?:array<int,string[]>,text_von?:string,reihe?:string,zeitlos?:string,archiv?:string,event_datum?:string,event_ende?:string,rubrik?:string[]}> Adresse => Texte. rubrik: bisherige Rubriken (mehrere Stände mit |), neue Rubrik.
 */
function tamil_site_altbestand_texte(): array {
	return (array) json_decode( (string) file_get_contents( TAMIL_SITE_DIR . 'daten/altbestand.json' ), true ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- eigene Datei
}

/**
 * Nur Wörter, zum Vergleichen: ohne HTML, Satzzeichen und Großschreibung.
 */
function tamil_site_altbestand_norm( string $text ): string {
	$text = html_entity_decode( (string) preg_replace( '/<[^>]+>/', ' ', strip_shortcodes( $text ) ), ENT_QUOTES, 'UTF-8' );
	return trim( (string) preg_replace( '/[^\p{L}\p{N}]+/u', ' ', mb_strtolower( $text ) ) );
}

/**
 * Wiederholt der Vorspann nur den Anfang des Texts (die Übernahme schnitt ihn dort mit „…“ ab)?
 */
function tamil_site_altbestand_wiederholt( string $vorspann, string $inhalt ): bool {
	$vorspann = (string) preg_replace( '/\bShare on:\s*(?:WhatsApp|Facebook|Twitter)?/i', '', $vorspann ); // Teilen-Knopf der alten Seite
	$kopf     = str_replace( ' ', '', tamil_site_altbestand_norm( (string) preg_replace( '/\s*\S*\s*(?:…|\.\.\.)\s*$/u', '', $vorspann ) ) );
	return '' === $kopf || str_starts_with( str_replace( ' ', '', tamil_site_altbestand_norm( $inhalt ) ), $kopf );
}

/**
 * Zwischenüberschriften vor die Absätze setzen, die mit den angegebenen Worten beginnen. Passt ein Anfang nicht genau
 * einmal oder hat der Text schon Überschriften, bleibt er, wie er ist.
 *
 * @param array<int,string[]> $zwischen Je [Anfang des Absatzes, Überschrift].
 */
function tamil_site_altbestand_gliedern( string $inhalt, array $zwischen ): string {
	if ( preg_match( '/<h[2-4]\b/i', $inhalt ) ) {
		return $inhalt;
	}
	$teile = (array) preg_split( '/(?=<p\b)/i', $inhalt );
	$vor   = array();
	foreach ( $zwischen as list( $anfang, $titel ) ) {
		$treffer = array_keys( array_filter( $teile, static fn( $t ): bool => str_starts_with( trim( (string) preg_replace( '/[\s\x{00A0}]+/u', ' ', html_entity_decode( wp_strip_all_tags( (string) $t ), ENT_QUOTES, 'UTF-8' ) ) ), $anfang ) ) );
		if ( 1 !== count( $treffer ) ) {
			return $inhalt;
		}
		$vor[ $treffer[0] ] = $titel;
	}
	foreach ( $vor as $i => $titel ) {
		$teile[ $i ] = '<h2>' . esc_html( $titel ) . "</h2>\n\n" . $teile[ $i ];
	}
	return implode( '', $teile );
}

/**
 * Einen langen Absatz vor den angegebenen Worten teilen. Steht die Stelle nicht genau einmal da, beginnt dort schon ein
 * Absatz oder ist davor noch eine Auszeichnung offen, bleibt er ganz.
 *
 * @param string[] $stellen Anfänge der neuen Absätze.
 */
function tamil_site_altbestand_absaetze( string $inhalt, array $stellen ): string {
	foreach ( $stellen as $stelle ) {
		$ort = (int) strpos( $inhalt, $stelle );
		if ( 1 !== substr_count( $inhalt, $stelle ) || ! preg_match( '#.*<(p|div)\b[^>]*>(.*)$#is', substr( $inhalt, 0, $ort ), $m ) || '' === trim( wp_strip_all_tags( $m[2] ) ) ) {
			continue;
		}
		$offen = preg_match_all( '#<(?!/|br\b|img\b)[a-z]#i', $m[2] ) - preg_match_all( '#</[a-z]#i', $m[2] );
		if ( 0 === $offen ) {
			$inhalt = rtrim( substr( $inhalt, 0, $ort ) ) . '</' . $m[1] . ">\n<" . $m[1] . '>' . substr( $inhalt, $ort );
		}
	}
	return $inhalt;
}

/**
 * Den ersten Absatz streichen, wenn er mit $anfang beginnt und der nächste Absatz dasselbe noch einmal sagt.
 */
function tamil_site_altbestand_doppelt_weg( string $inhalt, string $anfang ): string {
	if ( ! preg_match_all( '#<p\b[^>]*>.*?</p>\s*#is', $inhalt, $p ) || count( $p[0] ) < 2 || strpos( $inhalt, $p[0][0] ) > 0 ) {
		return $inhalt;
	}
	$eins = tamil_site_altbestand_norm( $p[0][0] );
	$kopf = tamil_site_altbestand_norm( $anfang );
	$rest = trim( substr( $eins, strlen( $kopf ) ) );
	similar_text( $rest, tamil_site_altbestand_norm( $p[0][1] ), $gleich );
	return str_starts_with( $eins, $kopf ) && $gleich > 90 ? substr( $inhalt, strlen( $p[0][0] ) ) : $inhalt;
}

/**
 * Die Rubriken eines Beitrags nach dem Alphabet, mit Komma („events,kultur“).
 */
function tamil_site_altbestand_rubriken( int $post_id ): string {
	$slugs = (array) wp_get_post_categories( $post_id, array( 'fields' => 'slugs' ) );
	sort( $slugs );
	return implode( ',', $slugs );
}

/**
 * Einmaliger Schritt der Upgrade-Routine, beliebig wiederholbar.
 */
function tamil_site_altbestand_einspielen(): void {
	global $wpdb;
	foreach ( tamil_site_altbestand_texte() as $adresse => $t ) {
		$post = get_page_by_path( $adresse, OBJECT, 'post' );
		if ( ! $post instanceof WP_Post ) {
			continue;
		}
		if ( isset( $t['vorspann'] ) && tamil_site_altbestand_wiederholt( (string) get_post_meta( $post->ID, 'standfirst', true ), $post->post_content ) ) {
			update_post_meta( $post->ID, 'standfirst', wp_slash( $t['vorspann'] ) );
		}
		foreach ( array( 'text_von', 'reihe', 'zeitlos', 'archiv', 'event_datum', 'event_ende' ) as $feld ) {
			if ( isset( $t[ $feld ] ) && ! metadata_exists( 'post', $post->ID, $feld ) ) {
				update_post_meta( $post->ID, $feld, wp_slash( $t[ $feld ] ) );
			}
		}
		if ( isset( $t['rubrik'] ) && in_array( tamil_site_altbestand_rubriken( $post->ID ), explode( '|', $t['rubrik'][0] ), true ) ) { // nur, solange noch die Rubriken der alten Seite stehen
			$rubrik = get_category_by_slug( $t['rubrik'][1] );
			if ( $rubrik ) {
				wp_set_post_categories( $post->ID, array( (int) $rubrik->term_id ) );
			}
		}
		$neu = array();
		if ( isset( $t['vorspann'] ) && preg_match( '/^\s*Share on:\s*\S*\s*$/i', $post->post_excerpt ) ) {
			$neu['post_excerpt'] = $t['vorspann']; // der Auszug steht im Feed
		}
		if ( isset( $t['titel'] ) && preg_replace( '/\s+/u', ' ', $post->post_title ) === $t['titel'][0] ) {
			$neu['post_title'] = $t['titel'][1];
		}
		$inhalt = isset( $t['zwischen'] ) ? tamil_site_altbestand_gliedern( $post->post_content, $t['zwischen'] ) : $post->post_content;
		$inhalt = tamil_site_altbestand_absaetze( $inhalt, $t['absatz'] ?? array() );
		$inhalt = str_replace( array_column( $t['ersetzen'] ?? array(), 0 ), array_column( $t['ersetzen'] ?? array(), 1 ), $inhalt ); // Tippfehler, erst nach den Absätzen
		$inhalt = isset( $t['weg'] ) ? tamil_site_altbestand_doppelt_weg( $inhalt, $t['weg'] ) : $inhalt;
		if ( isset( $t['anhang'] ) && ! str_contains( $inhalt, '/' . $t['anhang'][0] . '/' ) ) {
			$ziel    = get_page_by_path( $t['anhang'][0], OBJECT, 'post' );
			$inhalt .= $ziel ? sprintf( "\n\n<p>%s <a href=\"%s\">%s</a></p>", esc_html( $t['anhang'][1] ), esc_url( (string) wp_make_link_relative( get_permalink( $ziel ) ) ), esc_html( $t['anhang'][2] ) ) : '';
		}
		if ( $inhalt !== $post->post_content ) {
			$neu['post_content'] = $inhalt;
		}
		if ( $neu ) {
			$wpdb->update( $wpdb->posts, $neu, array( 'ID' => $post->ID ) ); // phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- wp_update_post() setzte das Änderungsdatum
			clean_post_cache( $post->ID );
			tamil_site_suche_vormerken( $post->ID );
		}
	}
	tamil_site_einreichen_worte();
	tamil_site_seiten_leeren();
}

/**
 * Seite „einreichen“: die alten Überschriften der Formulare durch die heutigen Namen ersetzen, wenn sie noch so dastehen.
 */
function tamil_site_einreichen_worte(): void {
	global $wpdb;
	$seite = get_page_by_path( 'einreichen' );
	if ( ! $seite instanceof WP_Post || ! str_contains( $seite->post_content, '[tamil_einsendung' ) ) {
		return;
	}
	$neu = strtr(
		$seite->post_content,
		array(
			'>Event einreichen<'               => '>Termin einreichen<',
			'>Beitrag oder Thema vorschlagen<' => '>Eure Geschichte oder euer Thema<',
			'die Vorgangsnummer steht nach dem Absenden auf dieser Seite' => 'nach dem Absenden steht hier eure Nummer für Rückfragen',
		)
	);
	if ( $neu !== $seite->post_content ) {
		$wpdb->update( $wpdb->posts, array( 'post_content' => $neu ), array( 'ID' => $seite->ID ) ); // phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- wie oben
		clean_post_cache( $seite->ID );
	}
}
tamil_site_upgrade_schritt( 8, 'altbestand', 'tamil_site_altbestand_einspielen' );

/**
 * Nach der Übernahme alter Artikel (tools/migration.py, Kennung „alt-…“) die Texte nachholen: Der einmalige Schritt lief
 * auf einer neuen Website, bevor es die Artikel gab. Ein Lauf, fünf Minuten nach dem letzten neuen Artikel. Später ändert
 * sich die Kennung nicht mehr, Speichern im Editor löst also nichts aus.
 *
 * @param int    $meta_id   Nummer des Feldes.
 * @param int    $post_id   Beitrag.
 * @param string $schluessel Name des Feldes.
 * @param mixed  $wert      Wert.
 */
function tamil_site_altbestand_vormerken( $meta_id, $post_id, $schluessel, $wert ): void {
	if ( 'radar_uid' !== $schluessel || ! is_string( $wert ) || ! str_starts_with( $wert, 'alt-' ) ) {
		return;
	}
	wp_clear_scheduled_hook( 'tamil_site_altbestand_nachholen' );
	wp_schedule_single_event( time() + 5 * MINUTE_IN_SECONDS, 'tamil_site_altbestand_nachholen' );
}
add_action( 'added_post_meta', 'tamil_site_altbestand_vormerken', 10, 4 );
add_action( 'tamil_site_altbestand_nachholen', 'tamil_site_titel_berichtigen' );
add_action( 'tamil_site_altbestand_nachholen', 'tamil_site_altbestand_einspielen' );
