<?php
/**
 * Bausteine hinter den Anreißern: Bildnachweise der Seite für den Fuß, welche Bilder gezeigt werden, Kürzungen für
 * Titel und Orte, Kinolisten (Spielzeit, Filme, Tabelle „Nach Stadt“), tamilische Wörter mit lang="ta".
 */

defined( 'ABSPATH' ) || exit;

/**
 * Bildnachweise der aktuellen Seite sammeln (der Fuß zeigt sie gesammelt) oder abrufen.
 *
 * Ein Nachweis als reiner Text (etwa aus dem Plugin) läuft durch tamil_nachweis_bauen(): Lizenz verlinkt, Herkunft
 * und Zuschnitt wie überall. Kommt derselbe Text später mit Dateiseite und Lizenz-Adresse (Aktion
 * tamil_site_bildnachweis des Plugins), ersetzt die verlinkte Fassung den Eintrag.
 *
 * @param string $nachweis   Nachweis als escaptes HTML (Links auf Dateiseite und Lizenz) oder als reiner Text; leer =
 *                           nur abrufen.
 * @param string $seite      Dateiseite zum reinen Text (leer, wenn unbekannt).
 * @param string $lizenz_url Lizenz-Adresse zum reinen Text (leer, wenn unbekannt).
 * @return string[]
 */
function tamil_nachweise( string $nachweis = '', string $seite = '', string $lizenz_url = '' ): array {
	static $liste = array();
	$schluessel   = trim( $nachweis );
	if ( '' !== $schluessel ) {
		$html = str_contains( $schluessel, '<' ) || tamil_ki_nachweis() === $schluessel ? $schluessel : tamil_nachweis_bauen(
			html_entity_decode( $schluessel, ENT_QUOTES, 'UTF-8' ),
			array(
				'seite'      => $seite,
				'lizenz_url' => $lizenz_url,
			)
		);
		if ( ! isset( $liste[ $schluessel ] ) || '' !== $seite || '' !== $lizenz_url ) {
			$liste[ $schluessel ] = $html;
		}
	}
	return array_values( array_unique( $liste ) );
}

/**
 * Nachweis einer Abbildung aus dem Plugin mit Dateiseite und Lizenz-Adresse (Aktion tamil_site_bildnachweis).
 *
 * @param mixed $text   Nachweis als Text.
 * @param mixed $quelle Dateiseite.
 * @param mixed $lizenz Lizenz-Adresse.
 */
function tamil_nachweis_aus_plugin( $text, $quelle = '', $lizenz = '' ): void {
	tamil_nachweise( (string) $text, (string) $quelle, (string) $lizenz );
}
add_action( 'tamil_site_bildnachweis', 'tamil_nachweis_aus_plugin', 10, 3 );

/**
 * Rubrik-Slug eines Beitrags für den Rubrik-Pool.
 */
function tamil_rubrik_slug( int $post_id ): string {
	$kat = tamil_hauptkategorie( $post_id );
	return $kat ? $kat->slug : 'allgemein';
}

/**
 * Titel gekürzt (Kopfzeile, Tabellen): höchstens etwa zwei Zeilen (60 Zeichen), an einer Wortgrenze. Der volle Titel
 * steht auf der Seite des Beitrags. Serverseitig statt line-clamp, damit kein verdeckter Text im Bild liegt.
 */
function tamil_titel_kurz( string $titel, int $zeichen = 60 ): string {
	$titel = trim( wp_strip_all_tags( $titel ) );
	if ( mb_strlen( $titel ) <= $zeichen ) {
		return $titel;
	}
	$kurz = mb_substr( $titel, 0, $zeichen );
	$pos  = mb_strrpos( $kurz, ' ' );
	return rtrim( false !== $pos ? mb_substr( $kurz, 0, $pos ) : $kurz, ' ,;:(' ) . ' …';
}

/**
 * Höchstens $anzahl Sätze eines Texts (für den Vorspann des Aufmachers). Kein Satzende ist ein Punkt nach einer Zahl
 * („Am 8. November“) oder nach einer Abkürzung („Dr.“, „St.“, „z. B.“).
 */
function tamil_saetze( string $text, int $anzahl = 2 ): string {
	$teile = preg_split( '/(?<=[.!?])(?<![0-9]\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bNr\.)(?<!\bca\.)(?<!\bvgl\.)(?<!\bbzw\.)(?<!\bz\. B\.)(?<!\bProf\.)\s+(?=[A-ZÄÖÜ„"0-9])/u', trim( $text ) );
	return is_array( $teile ) ? implode( ' ', array_slice( $teile, 0, $anzahl ) ) : $text;
}

/**
 * Ganze Sätze eines Texts bis etwa $zeichen Zeichen (Vorspann des Aufmachers: bis zum Satzende innerhalb von etwa vier
 * Zeilen), mindestens ein Satz.
 */
function tamil_saetze_bis( string $text, int $zeichen = 260 ): string {
	$wahl = tamil_saetze( $text, 1 );
	for ( $n = 2; $n <= 4; $n++ ) {
		$mehr = tamil_saetze( $text, $n );
		if ( mb_strlen( $mehr ) > $zeichen || $mehr === $wahl ) {
			break;
		}
		$wahl = $mehr;
	}
	return $wahl;
}

/**
 * Ist das Beitragsbild ein Foto? Nur Bilder mit Nachweis „Foto: …“, ohne die Kennung einer Bildkarte oder eines
 * KI-Bilds, nicht breiter als 2,5:1 und mit einem eigenen Alternativtext (steht dort nur der Titel, ist es meist ein
 * Plakat oder Flyer). Nur Fotos taugen als Leitbild (Rubrikkacheln, Aufmacher).
 */
function tamil_ist_foto( int $post_id ): bool {
	$w = tamil_bildwahl( $post_id );
	if ( 'eigen' !== $w['art'] || $w['breit'] || ! str_starts_with( strtolower( tamil_bildnachweis( $post_id ) ), 'foto:' ) ) {
		return false;
	}
	if ( in_array( (string) get_post_meta( $post_id, 'bild_origin', true ), array( 'karte', 'ki' ), true ) ) {
		return false;
	}
	$alt = trim( (string) get_post_meta( (int) get_post_thumbnail_id( $post_id ), '_wp_attachment_image_alt', true ) );
	return '' !== $alt && wp_strip_all_tags( get_the_title( $post_id ) ) !== $alt;
}

/**
 * Leitbild für einen Seitenkopf: der erste Beitrag mit Foto; ohne Foto kein Bild (keine Plakate, Flyer, Logos).
 *
 * @param int[] $ids Kandidaten in der gewünschten Reihenfolge.
 */
function tamil_leitbild( array $ids ): int {
	foreach ( $ids as $id ) {
		if ( tamil_ist_foto( (int) $id ) ) {
			return (int) $id;
		}
	}
	return 0;
}

/**
 * „Wer“ in der Festtafel: nur der Name des Veranstalters, ohne Telefonnummer und Zusätze; leer, wenn er schon im
 * Titel oder im Ort steht.
 */
function tamil_wer_kurz( string $wer, string $titel, string $ort ): string {
	$wer = (string) preg_replace( '/\b(?:Tel\.?|Telefon|Tel)\s*:?\s*[\d+()\/\s-]{5,}/iu', '', $wer );
	$wer = trim( (string) preg_split( '/\s*[·,;|]\s*/u', $wer )[0] );
	if ( '' === $wer || false !== mb_stripos( $titel, $wer ) || false !== mb_stripos( $ort, $wer ) ) {
		return '';
	}
	return $wer;
}

/**
 * „Wo“ in der Festtafel: nur die Stadt (letzter Teil der Ortsangabe ohne Postleitzahl); „Ort folgt“, wenn der Ort
 * noch nicht feststeht.
 */
function tamil_ort_kurz( string $ort ): string {
	$ort = trim( $ort );
	if ( '' === $ort || preg_match( '/bekannt gegeben|wird noch|folgt|tba|tbd/iu', $ort ) ) {
		return __( 'Ort folgt', 'tamil' );
	}
	$teile = array_values( array_filter( array_map( 'trim', explode( ',', $ort ) ) ) );
	$stadt = (string) preg_replace( '/^(?:[A-Z]{1,2}-)?\d{4,5}\s+/u', '', (string) end( $teile ) );
	return '' !== $stadt ? $stadt : $ort;
}

/**
 * Straße und Hausnummer aus einer Ortsangabe („Bürgerhaus, Steeler Str. 12, 45127 Essen“). Leer, wenn keine genannt ist:
 * Ein Hausname oder „Halle 5“ ist keine Straße.
 */
function tamil_ort_strasse( string $ort ): string {
	foreach ( array_map( 'trim', explode( ',', $ort ) ) as $teil ) {
		if ( preg_match( '/^\p{L}[\p{L}\p{M}\d.\' \-]*\s\d{1,4}\s?[a-z]?(?:\s?[-\/–]\s?\d{1,4}\s?[a-z]?)?$/iu', $teil ) && ! preg_match( '/\b(?:halle|saal|raum|tor|etage|ebene|kino|hof|gate|bühne)\s\d/iu', $teil ) ) {
			return $teil;
		}
	}
	return '';
}

/**
 * WhatsApp-Link zum Weiterschicken (wa.me ohne Nummer: Leser wählen selbst, an wen).
 */
function tamil_wa_teilen( string $text, string $url = '' ): string {
	return 'https://wa.me/?text=' . rawurlencode( trim( $text . ( '' !== $url ? ' ' . $url : '' ) ) );
}

/**
 * Spielzeit einer Kinoliste: bis wann sie gilt (letzter Spieltag, Ende der Kinowoche) und der Stand als Text aus den
 * Kinodaten selbst (Kinowoche oder erster Spieltag), nicht aus dem Änderungsdatum des Beitrags.
 *
 * @param array<string,mixed> $fakten Ergebnis von tamil_site_kino_fakten().
 * @return array{bis:string,stand:string}
 */
function tamil_kino_spielzeit( array $fakten ): array {
	$tage  = array();
	$woche = (string) ( $fakten['woche'] ?? '' );
	if ( preg_match( '/^(\d{4})-W(\d{2})$/', $woche, $m ) ) {
		$tage[] = ( new DateTimeImmutable( 'now', wp_timezone() ) )->setISODate( (int) $m[1], (int) $m[2], 4 )->modify( '+6 days' )->format( 'Y-m-d' );
	}
	$erster = '';
	foreach ( (array) ( $fakten['kinos'] ?? array() ) as $k ) {
		foreach ( array_merge( (array) ( $k['termine'] ?? array() ), array( (string) ( $k['bis'] ?? '' ) ) ) as $d ) {
			if ( '' !== (string) $d ) {
				$tage[] = substr( (string) $d, 0, 10 );
			}
		}
		$von = substr( (string) ( $k['von'] ?? ( $k['termine'][0] ?? '' ) ), 0, 10 );
		if ( '' !== $von && ( '' === $erster || $von < $erster ) ) {
			$erster = $von;
		}
	}
	if ( ! $tage && '' !== $erster ) {
		$tage[] = gmdate( 'Y-m-d', (int) strtotime( $erster . ' +6 days' ) );
	}
	$bis = $tage ? max( $tage ) : '';
	if ( '' !== $woche ) {
		/* translators: %s: Kinowoche */
		$stand = sprintf( __( 'Stand: %s', 'tamil' ), tamil_kinowoche( $woche ) );
	} elseif ( '' !== $erster ) {
		/* translators: %s: Datum */
		$stand = sprintf( __( 'Spielzeit ab %s', 'tamil' ), wp_date( 'j. F', (int) strtotime( $erster ) ) );
	} else {
		$stand = '';
	}
	$beginn = '' !== $erster ? $erster : '';
	if ( preg_match( '/^(\\d{4})-W(\\d{2})$/', $woche, $m ) ) {
		$beginn = ( new DateTimeImmutable( 'now', wp_timezone() ) )->setISODate( (int) $m[1], (int) $m[2], 4 )->format( 'Y-m-d' );
	}
	return array(
		'bis'    => $bis,
		'beginn' => $beginn,
		'stand'  => $stand,
	);
}

/**
 * So viele Filme stehen auf der Kino-Seite unter „Im Programm“.
 */
const TAMIL_KINO_PROGRAMM = 6;

/**
 * Kino in Kurzform: je Beitrag mit Kinoliste Film, Städte, Zahl der Kinos, Link, Stand und Spielzeit. Nur Listen mit
 * Spieltagen ab heute; was vorbei ist, fällt weg (wie vergangene Feste). Geprüft werden die 20 neuesten Kinolisten.
 *
 * @return array<int,array{film:string,staedte:string[],kinos:int,link:string,stand:string,bis:string,post:int,fakten:array}>
 */
function tamil_kino_filme( int $anzahl = 3 ): array {
	if ( ! function_exists( 'tamil_site_kino_posts' ) ) {
		return array();
	}
	$heute = current_time( 'Y-m-d' );
	$filme = array();
	$ids   = array_map( 'intval', tamil_site_kino_posts( max( 20, $anzahl ), array( 'fields' => 'ids' ) )->posts );
	tamil_cache_fuellen( $ids );
	foreach ( $ids as $id ) {
		$f = tamil_kino_film( $id );
		if ( $f && '' !== $f['bis'] && $f['bis'] >= $heute ) {
			$filme[] = $f;
		}
		if ( count( $filme ) >= $anzahl ) {
			break;
		}
	}
	return $filme;
}

/**
 * Ein Film aus einem Beitrag mit Kinoliste (auch, wenn die Spielzeit vorbei ist); leer ohne Kinoliste.
 *
 * @return array<string,mixed>
 */
function tamil_kino_film( int $id ): array {
	$fakten = function_exists( 'tamil_site_kino_fakten' ) ? tamil_site_kino_fakten( $id ) : array();
	$kinos  = is_array( $fakten['kinos'] ?? null ) ? $fakten['kinos'] : array();
	if ( ! $kinos ) {
		return array();
	}
	$film = trim( (string) ( $fakten['film'] ?? '' ) );
	$zeit = tamil_kino_spielzeit( $fakten );
	return array(
		'film'    => '' !== $film ? $film : get_the_title( $id ),
		'staedte' => array_values( array_unique( array_filter( array_map( static fn( $k ) => trim( (string) ( $k['stadt'] ?? '' ) ), $kinos ) ) ) ),
		'kinos'   => count( $kinos ),
		'link'    => (string) get_permalink( $id ),
		'stand'   => $zeit['stand'],
		'bis'     => $zeit['bis'],
		'beginn'  => $zeit['beginn'],
		'post'    => $id,
		'fakten'  => $fakten,
	);
}

/**
 * Vorstellungen eines Kinos ab heute; sind alle vorbei, alle (Artikel bleiben im Archiv lesbar).
 *
 * @param array<string,mixed> $k Ein Eintrag aus kino_fakten['kinos'].
 * @return string[]
 */
function tamil_kino_vorstellungen( array $k ): array {
	$alle  = array_values( array_filter( array_map( 'strval', (array) ( $k['termine'] ?? array() ) ) ) );
	$heute = current_time( 'Y-m-d' );
	$neu   = array_values( array_filter( $alle, static fn( string $t ): bool => $t >= $heute ) );
	return $neu ? $neu : $alle;
}

/**
 * Vorstellungen mit Uhrzeit: „So 3.1. 20:00, Di 5.1. 17:00 und 20:30“. Mehr als $tage Spieltage werden gezählt
 * („… und 4 weitere Tage“), die übrigen stehen hinter dem Ticket-Link.
 *
 * @param array<string,mixed> $k Ein Eintrag aus kino_fakten['kinos'].
 */
function tamil_kino_zeiten_text( array $k, int $tage = 7 ): string {
	$je_tag = array();
	foreach ( tamil_kino_vorstellungen( $k ) as $t ) {
		$je_tag[ substr( $t, 0, 10 ) ][] = substr( $t, 11, 5 );
	}
	$teile = array();
	foreach ( array_slice( $je_tag, 0, $tage, true ) as $tag => $zeiten ) {
		$zeiten  = array_values( array_filter( $zeiten, static fn( string $z ): bool => '' !== $z && '00:00' !== $z ) );
		$letzte  = (string) array_pop( $zeiten );
		$uhr     = $zeiten ? implode( ', ', $zeiten ) . ' ' . __( 'und', 'tamil' ) . ' ' . $letzte : $letzte;
		$teile[] = str_replace( ' ', "\u{00A0}", trim( wp_date( 'D j.n.', (int) strtotime( $tag . ' 12:00' ) ) . ' ' . $uhr ) );
	}
	$rest = count( $je_tag ) - count( $teile );
	/* translators: %d: Anzahl der Spieltage */
	return implode( ', ', $teile ) . ( $rest > 0 ? ' ' . sprintf( _n( 'und %d weiterer Tag', 'und %d weitere Tage', $rest, 'tamil' ), $rest ) : '' );
}

/**
 * Termin eines Kinos aus einer Kinoliste als Text: „3 Vorstellungen ab 21.11.“, „19.11. bis 25.11.“ oder „ab 19.11.“
 * (Tafel „Nach Stadt“ und „Tamil in meiner Stadt“). Leer ohne Angaben.
 *
 * @param array<string,mixed> $k Ein Eintrag aus kino_fakten['kinos'].
 */
function tamil_kino_termin_text( array $k ): string {
	$fmt  = static fn( string $d ): string => wp_date( 'j.n.', (int) strtotime( $d ) );
	$tage = tamil_kino_vorstellungen( $k );
	if ( $tage ) {
		/* translators: 1: Anzahl, 2: Datum */
		$termin = sprintf( _n( '%1$d Vorstellung ab %2$s', '%1$d Vorstellungen ab %2$s', count( $tage ), 'tamil' ), count( $tage ), $fmt( $tage[0] ) );
	} elseif ( ! empty( $k['von'] ) && ! empty( $k['bis'] ) && (string) $k['bis'] >= (string) $k['von'] ) {
		/* translators: 1: Beginn, 2: Ende */
		$termin = sprintf( __( '%1$s bis %2$s', 'tamil' ), $fmt( (string) $k['von'] ), $fmt( (string) $k['bis'] ) );
	} else {
		/* translators: %s: Datum */
		$termin = ! empty( $k['von'] ) ? sprintf( __( 'ab %s', 'tamil' ), $fmt( (string) $k['von'] ) ) : '';
	}
	// Zahl und Wort nicht trennen („1 Vorstellung“), auch „ab“ nicht vom Datum (QA-11)
	return (string) preg_replace( '/(^\d+|\bab) /u', "\$1\u{00A0}", $termin );
}

/**
 * Tafel „Nach Stadt“: Land, Stadt, Film, Kino, Termin und Link zu Tickets und Zeiten aus den Kinolisten. Auf der
 * Kinoseite trägt jede Zeile das Bild des Films (im Artikel steht es schon darüber).
 *
 * @param array<int,array> $filme  Ergebnis von tamil_kino_filme() bzw. tamil_kino_film().
 * @param bool             $bilder Bild des Films in jeder Zeile.
 * @param bool             $orte_zeigen Spalte „Stadt“ und Land (entfällt auf der Seite einer Stadt).
 */
function tamil_kino_orte_tafel( array $filme, bool $bilder = false, bool $orte_zeigen = true ): void {
	$laender = array(
		'DE' => __( 'Deutschland', 'tamil' ),
		'AT' => __( 'Österreich', 'tamil' ),
		'CH' => __( 'Schweiz', 'tamil' ),
	);
	$orte    = array();
	$namen   = array(); // Schreibweise je Stadt: die erste, die vorkommt
	foreach ( $filme as $f ) {
		foreach ( (array) ( $f['fakten']['kinos'] ?? array() ) as $k ) {
			// Städte nur eindeutig zusammenführen: Leerraum und Groß-/Kleinschreibung (QA-11); andere Schreibweisen
			// („Duesseldorf“) bleiben getrennt, das ist ein Datenbefund für den Radar
			$stadt = trim( (string) preg_replace( '/\s+/u', ' ', (string) ( $k['stadt'] ?? '' ) ) );
			if ( '' === $stadt ) {
				continue;
			}
			$schluessel = mb_strtolower( $stadt );
			if ( ! isset( $namen[ $schluessel ] ) ) {
				$namen[ $schluessel ] = $stadt;
			}
			$stadt = $namen[ $schluessel ];
			$orte[ (string) ( $k['land'] ?? '' ) ][ $stadt ][] = array(
				'post'   => (int) $f['post'],
				'film'   => $f['film'],
				'kino'   => trim( (string) ( $k['kino'] ?? '' ) ),
				'termin' => empty( $k['termine'] ) ? tamil_kino_termin_text( (array) $k ) : tamil_kino_zeiten_text( (array) $k ),
				'url'    => (string) ( $k['url'] ?? '' ),
			);
		}
	}
	if ( ! $orte ) {
		return;
	}
	$reihe = array_keys( $laender );
	$rang  = static function ( $land ) use ( $reihe ): int {
		$i = array_search( (string) $land, $reihe, true );
		return false === $i ? 9 : (int) $i;
	};
	uksort( $orte, static fn( $a, $b ) => $rang( $a ) <=> $rang( $b ) );
	$ein_film = 1 === count( $filme ); // bei einem Film steht er schon im Titel; der Name je Zeile entfällt
	$zeile    = 0;
	echo '<div class="tafel-wrap"><table class="tafel orte' . ( $bilder ? ' tafel--bilder' : '' ) . '"><thead><tr>' . ( $orte_zeigen ? '<th scope="col">' . esc_html__( 'Stadt', 'tamil' ) . '</th>' : '' ) . '<th scope="col">' . esc_html( $ein_film && $orte_zeigen ? __( 'Kino und Termin', 'tamil' ) : __( 'Film, Kino und Termin', 'tamil' ) ) . '</th></tr></thead>';
	foreach ( $orte as $land => $staedte ) {
		ksort( $staedte, SORT_LOCALE_STRING );
		echo '<tbody>' . ( $orte_zeigen ? '<tr class="land"><th scope="rowgroup" colspan="2">' . esc_html( $laender[ $land ] ?? $land ) . '</th></tr>' : '' );
		foreach ( $staedte as $stadt => $eintraege ) {
			foreach ( $eintraege as $i => $e ) {
				// mehrere Kinos einer Stadt stehen unter einer Stadt-Zelle (rowspan), statt die Stadt zu wiederholen (QA-11)
				echo '<tr>' . ( $orte_zeigen && 0 === $i ? '<th scope="row" class="stadt"' . ( count( $eintraege ) > 1 ? ' rowspan="' . (int) count( $eintraege ) . '"' : '' ) . '>' . tamil_stadt_link( (string) $stadt ) . '</th>' : '' ) . '<td class="was">'; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_stadt_link()
				if ( $bilder ) {
					// Zeigt der Film ein eigenes Bild, steht es in jeder seiner Zeilen; ein Symbolbild wechselt je Zeile (reihum
					// aus dem Kino-Pool), damit nicht dasselbe Ersatzbild untereinander steht
					$bild = 'pool' === tamil_bildwahl( $e['post'] )['art'] ? tamil_pool_img(
						'kino',
						array(
							'n'      => $e['post'] + ( ++$zeile ),
							'zaehlt' => false, // Tabelle: nicht vom Pool der Karten abziehen
							'sizes'  => '96px',
							'signet' => true, // das Bild steht für den Kino-Beitrag
						)
					) : tamil_bild( $e['post'], array( 'sizes' => '96px' ) );
					echo '<span class="tafel__bild rahmen r169">' . $bild . '</span><span class="tafel__text">'; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escapt in tamil_bild() bzw. tamil_pool_img()
				}
				if ( ! $orte_zeigen ) {
					echo '<a class="film" href="' . esc_url( (string) get_permalink( $e['post'] ) ) . '">' . esc_html( '„' . $e['film'] . '“' ) . '</a>';
				} elseif ( ! $ein_film ) {
					echo '<span class="film">' . esc_html( '„' . $e['film'] . '“' ) . '</span>';
				}
				echo '<span class="unter">' . esc_html( trim( $e['kino'] . ( '' !== $e['termin'] ? ', ' . $e['termin'] : '' ), ', ' ) );
				if ( '' !== $e['url'] ) {
					echo '<a class="ticket" href="' . esc_url( $e['url'] ) . '" target="_blank" rel="noopener nofollow">' . esc_html__( 'Tickets und Zeiten', 'tamil' ) . '</a>';
				}
				echo '</span>' . ( $bilder ? '</span>' : '' ) . '</td></tr>';
			}
		}
		echo '</tbody>';
	}
	echo '</table></div>';
}

/**
 * Städte kurz: „Berlin, Bremen, Dortmund und 6 weitere Städte“.
 *
 * @param string[] $staedte Städte.
 */
function tamil_staedte_kurz( array $staedte, int $zeigen = 5 ): string {
	if ( count( $staedte ) <= $zeigen + 1 ) {
		return implode( ', ', $staedte );
	}
	$rest = count( $staedte ) - $zeigen;
	/* translators: 1: Städte, 2: Anzahl weiterer Städte */
	return sprintf( _n( '%1$s und %2$d weitere Stadt', '%1$s und %2$d weitere Städte', $rest, 'tamil' ), implode( ', ', array_slice( $staedte, 0, $zeigen ) ), $rest );
}

/**
 * „Stand: 9. November“ aus einem Zeitstempel.
 */
function tamil_stand( int $ts ): string {
	/* translators: %s: Datum */
	return sprintf( __( 'Stand: %s', 'tamil' ), wp_date( 'j. F', $ts ) );
}

/**
 * Tamilische Wörter in HTML mit lang="ta" auszeichnen (nur im Text, nie in Tags oder Attributen), damit Vorleser
 * und Schrift (Catamaran-Untermenge) sie richtig behandeln.
 */
function tamil_lang_ta( string $html ): string {
	if ( ! preg_match( '/[\x{0B80}-\x{0BFF}]/u', $html ) ) {
		return $html;
	}
	$teile = preg_split( '/(<[^>]*>)/u', $html, -1, PREG_SPLIT_DELIM_CAPTURE );
	if ( ! is_array( $teile ) ) {
		return $html;
	}
	$ueberspringen = false; // in <script>, <style> und <textarea> nichts ändern
	foreach ( $teile as $i => $teil ) {
		if ( '' === $teil ) {
			continue;
		}
		if ( '<' === $teil[0] ) {
			if ( preg_match( '/^<(script|style|textarea)\b/i', $teil ) ) {
				$ueberspringen = true;
			} elseif ( preg_match( '/^<\/(script|style|textarea)>/i', $teil ) ) {
				$ueberspringen = false;
			}
			continue;
		}
		if ( ! $ueberspringen ) {
			$teile[ $i ] = (string) preg_replace( '/[\x{0B80}-\x{0BFF}](?:[\x{0B80}-\x{0BFF}\x{200C}\x{200D} ]*[\x{0B80}-\x{0BFF}])?/u', '<span lang="ta">$0</span>', $teil );
		}
	}
	return implode( '', $teile );
}

/**
 * Text escapen und tamilische Wörter auszeichnen (für Vorspann und Anrisse).
 */
function tamil_text( string $text ): string {
	return tamil_lang_ta( esc_html( $text ) );
}
