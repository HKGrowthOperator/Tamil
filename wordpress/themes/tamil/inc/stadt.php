<?php
/**
 * „Tamil in meiner Stadt“ (Abschnitt der Startseite, template-parts/home/stadt.php): Städte aus Kinolisten, Terminen
 * und dem Freitext „Ort der Meldung“, dazu die Hilfen für vergangene Termine und den einen Satz zu einer Geschichte.
 * Bis 3.17 Teil der Startseiten-Proben (inc/proben.php, mit Theme 4.0.0 entfallen); die Logik ist unverändert.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Sortierung „neueste zuerst“ (bei gleicher Zeit die höhere ID zuerst, damit die Reihenfolge fest ist).
 */
function tamil_neuer_zuerst( int $x, int $y ): int {
	$nach_zeit = (int) get_post_timestamp( $y ) <=> (int) get_post_timestamp( $x );
	return 0 !== $nach_zeit ? $nach_zeit : $y <=> $x;
}

/**
 * Ein Satz zu einem Beitrag (erster Satz des Vorspanns; über 150 Zeichen an der Wortgrenze gekürzt wie bei den Karten).
 */
function tamil_ein_satz( int $post_id ): string {
	$satz = tamil_saetze( tamil_standfirst( $post_id ), 1 );
	return mb_strlen( $satz ) > 150 ? wp_trim_words( $satz, 20, ' …' ) : $satz;
}

/**
 * Ist ein Termin vorbei? Maßgeblich ist sein letzter Tag (das Ende, wenn es nach dem Beginn liegt, sonst der Beginn):
 * vor heute = vorbei; ein Termin von heute gilt den ganzen Tag als kommend (wie tamil_site_upcoming_events()).
 */
function tamil_termin_vorbei( string $datum, string $ende = '' ): bool {
	$tag = max( substr( $datum, 0, 10 ), substr( $ende, 0, 10 ) );
	return (bool) preg_match( '/^\d{4}-\d{2}-\d{2}$/', $tag ) && $tag < current_time( 'Y-m-d' );
}

/**
 * Städte aus dem Freitext „Ort der Meldung“ (Meta ort): trennt an Komma, Semikolon, Schrägstrich und „ und “, verwirft
 * Länder, Kantone, Klammern, Postleitzahlen und Einrichtungen. Es gibt kein eigenes Stadt-Feld; das Ergebnis ist eine
 * Zerlegung von Freitext und kennt keine Länder.
 *
 * @return array<string,string> Schlüssel (sanitize_title) → Schreibweise.
 */
function tamil_stadt_namen( string $ort ): array {
	$ort   = (string) preg_replace( '/\([^)]*\)/u', ' ', $ort );
	$teile = preg_split( '/\s*[,;\/]\s*|\s+und\s+/u', $ort );
	$kein  = array( 'deutschland', 'schweiz', 'österreich', 'oesterreich', 'sri lanka', 'indien', 'frankreich', 'italien', 'kanada', 'grossbritannien', 'großbritannien', 'england', 'europa', 'tamil nadu', 'tamil eelam', 'weltweit', 'online', 'ort folgt' );
	$namen = array();
	foreach ( is_array( $teile ) ? $teile : array() as $teil ) {
		$teil  = trim( (string) preg_replace( '/^(?:[A-Z]{1,2}-)?\d{4,5}\s+/u', '', trim( (string) preg_replace( '/\s+/u', ' ', $teil ) ) ) );
		$klein = mb_strtolower( $teil );
		if ( '' === $teil || in_array( $klein, $kein, true ) || mb_strlen( $teil ) > 30 || count( explode( ' ', $teil ) ) > 3 ) {
			continue;
		}
		if ( preg_match( '/\d|kanton|tamilalayam|schule|verein|tempel|zentrum|halle|stra(?:ß|ss)e|platz\b/iu', $teil ) || ! preg_match( '/^\p{Lu}/u', $teil ) ) {
			continue;
		}
		$schluessel = sanitize_title( $teil );
		if ( '' !== $schluessel && ! isset( $namen[ $schluessel ] ) ) {
			$namen[ $schluessel ] = $teil;
		}
	}
	return $namen;
}

/**
 * „Tamil in meiner Stadt“: so viele der neuesten Beiträge mit Ort zählen für die Auswahl der Städte.
 */
const TAMIL_STADT_VORRAT = 200;

/**
 * „Tamil in meiner Stadt“ unter „Alle Städte“: Geschichten sind höchstens so viele Tage alt.
 */
const TAMIL_STADT_TAGE = 60;

/**
 * Hat dieses Kino einer Kinoliste noch eine Vorstellung ab heute? Mit einzelnen Spieltagen zählen nur die kommenden,
 * mit Zeitraum das Ende; ein Kino ohne beides läuft, solange die Liste selbst gilt (tamil_kino_filme()).
 *
 * @param array<string,mixed> $k     Eintrag aus kino_fakten['kinos'].
 * @param string              $heute JJJJ-MM-TT.
 * @return array<string,mixed> Der Eintrag mit den kommenden Spieltagen, leer, wenn nichts mehr läuft.
 */
function tamil_stadt_kino_laeuft( array $k, string $heute ): array {
	if ( ! empty( $k['termine'] ) ) {
		$k['termine'] = array_values( array_filter( (array) $k['termine'], static fn( $d ) => substr( (string) $d, 0, 10 ) >= $heute ) );
		return $k['termine'] ? $k : array();
	}
	if ( ! empty( $k['bis'] ) && substr( (string) $k['bis'], 0, 10 ) < $heute ) {
		return array();
	}
	return $k;
}

/**
 * Daten für „Tamil in meiner Stadt“: Städte der Auswahl und alles, was der Abschnitt zeigen kann (je Beitrag mit den
 * Schlüsseln seiner Städte). Einmal je Seitenaufruf gerechnet, ohne eigenen Zwischenspeicher.
 *
 * - Kino: tamil_kino_filme( 6 ), je Kino nur mit Vorstellung ab heute. Zählt die Kinoliste mehr Kinos, als ab heute
 *   noch spielen, trägt der Film „zahl_text“ („ab heute noch 1 von 13 Kinos“), damit die Karte hier nicht ohne
 *   Erklärung eine andere Zahl nennt als „Diese Woche“ (dort stehen alle Kinos der Liste).
 * - Termine: die nächsten zwölf (Plugin tamil-site), Stadt aus tamil_termin_angaben(); „Ort folgt“ hat keine Stadt.
 * - Geschichten: Beiträge mit „Ort der Meldung“, aus dem eine Stadt lesbar ist, neueste zuerst; ohne die Beiträge des
 *   ersten Abschnitts, von „Diese Woche“ und ohne die Filme und Termine dieses Abschnitts. Gezählt werden die
 *   TAMIL_STADT_VORRAT neuesten (bis 3.16.0 nur 24: Städte mit zwei älteren Beiträgen fehlten in der Auswahl). Unter
 *   „Alle Städte“ stehen nur die drei neuesten der letzten TAMIL_STADT_TAGE Tage („alle“); gibt es keine, entfällt das
 *   Fach dort. Für eine gewählte Stadt stehen ihre drei neuesten da, ohne Altersgrenze.
 * - In die Auswahl kommt jede Stadt mit mindestens einer Vorstellung ab heute, einem kommenden Termin oder zwei
 *   Geschichten; alphabetisch. Einträge des Verzeichnisses werden nicht verwendet.
 *
 * @return array{staedte:array<string,string>,filme:array<int,array<string,mixed>>,termine:array<int,array{id:int,stadt:string}>,geschichten:array<int,array{id:int,staedte:string[],alle:bool}>,ids:int[]}
 */
function tamil_stadt_daten(): array {
	static $daten = null;
	if ( null !== $daten ) {
		return $daten;
	}
	$a     = tamil_start_auswahl();
	$heute = current_time( 'Y-m-d' );
	$namen = array();
	$zahl  = array();
	$merke = static function ( string $name, string $fach ) use ( &$namen, &$zahl ): string {
		$schluessel = sanitize_title( $name );
		if ( '' === $schluessel ) {
			return '';
		}
		if ( ! isset( $namen[ $schluessel ] ) ) {
			$namen[ $schluessel ] = $name;
			$zahl[ $schluessel ]  = array(
				'kino'        => 0,
				'termine'     => 0,
				'geschichten' => 0,
			);
		}
		++$zahl[ $schluessel ][ $fach ];
		return $schluessel;
	};

	$filme = array();
	foreach ( tamil_kino_filme( 6 ) as $f ) {
		$gesamt = count( (array) ( $f['fakten']['kinos'] ?? array() ) );
		$kinos  = array_values( array_filter( array_map( static fn( $k ) => tamil_stadt_kino_laeuft( (array) $k, $heute ), (array) ( $f['fakten']['kinos'] ?? array() ) ) ) );
		$orte   = array();
		foreach ( $kinos as $k ) {
			$stadt = trim( (string) preg_replace( '/\s+/u', ' ', (string) ( $k['stadt'] ?? '' ) ) );
			if ( '' === $stadt ) {
				continue;
			}
			$schluessel = isset( $orte[ sanitize_title( $stadt ) ] ) ? sanitize_title( $stadt ) : $merke( $stadt, 'kino' );
			if ( '' === $schluessel ) {
				continue;
			}
			$orte[ $schluessel ][] = array(
				'kino'   => trim( (string) ( $k['kino'] ?? '' ) ),
				'termin' => tamil_kino_termin_text( $k ),
				'url'    => (string) ( $k['url'] ?? '' ),
			);
		}
		if ( ! $kinos ) {
			continue;
		}
		$f['fakten']['kinos'] = $kinos;
		$f['kinos']           = count( $kinos );
		if ( count( $kinos ) < $gesamt ) {
			// Dieser Abschnitt zählt nur Kinos mit Vorstellung ab heute, „Diese Woche“ alle Kinos der Liste. Stehen beide
			// Zahlen auf derselben Seite, sagt die Karte hier, was sie zählt (Kritik vom 22.11.2026: „1 Kino“ neben „13 Kinos“).
			/* translators: 1: Kinos mit Vorstellung ab heute, 2: alle Kinos der Kinoliste */
			$f['zahl_text'] = sprintf( __( 'ab heute noch %1$d von %2$d Kinos', 'tamil' ), count( $kinos ), $gesamt );
		}
		$f['staedte'] = array_values( array_map( static fn( $s ) => $namen[ $s ], array_keys( $orte ) ) );
		$filme[]      = array(
			'film' => $f,
			'orte' => $orte,
		);
	}

	$termine = array();
	if ( function_exists( 'tamil_site_upcoming_events' ) && function_exists( 'tamil_site_event' ) ) {
		$ids = array_map( 'intval', tamil_site_upcoming_events( 12, array( 'fields' => 'ids' ) )->posts );
		tamil_cache_fuellen( $ids );
		foreach ( $ids as $id ) {
			$e = tamil_site_event( $id );
			if ( ! $e ) {
				continue;
			}
			$stadt     = tamil_termin_angaben( $id, $e )['stadt'];
			$termine[] = array(
				'id'    => $id,
				'stadt' => __( 'Ort folgt', 'tamil' ) === $stadt ? '' : $merke( $stadt, 'termine' ),
			);
		}
	}

	$belegt  = array_merge(
		array( (int) $a['lead'] ),
		array_map( 'intval', (array) ( $a['seite'] ?? array() ) ),
		array_map( 'intval', (array) $a['neben'] ),
		array_map( 'intval', (array) ( $a['empfohlen'] ?? array() ) ),
		array_map( 'intval', (array) $a['meldungen'] ),
		array_map( 'intval', (array) ( $a['woche']['bilder'] ?? array() ) ),
		array_map( 'intval', wp_list_pluck( (array) ( $a['woche']['filme'] ?? array() ), 'post' ) ),
		array_map( 'intval', (array) ( $a['woche']['termine'] ?? array() ) ),
		array_map( static fn( $f ) => (int) $f['film']['post'], $filme ),
		wp_list_pluck( $termine, 'id' )
	);
	$mit_ort = tamil_ids(
		array(
			'posts_per_page' => TAMIL_STADT_VORRAT,
			'meta_query'     => array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_query -- einmal je Aufruf der Startseite
				array(
					'key'     => 'ort',
					'value'   => '',
					'compare' => '!=',
				),
			),
		),
		$belegt
	);
	usort( $mit_ort, 'tamil_neuer_zuerst' );
	$grenze = (int) strtotime( $heute . ' 00:00:00 ' . wp_timezone_string() ) - TAMIL_STADT_TAGE * DAY_IN_SECONDS;
	$vorrat = array();
	foreach ( $mit_ort as $id ) {
		$orte = array();
		foreach ( tamil_stadt_namen( (string) get_post_meta( $id, 'ort', true ) ) as $name ) {
			$orte[] = $merke( $name, 'geschichten' );
		}
		$orte = array_values( array_filter( $orte ) );
		if ( $orte ) {
			$vorrat[ $id ] = $orte;
		}
	}

	// Auswahl: mindestens eine Vorstellung ab heute, ein kommender Termin oder zwei Geschichten
	$staedte = array();
	foreach ( $namen as $schluessel => $name ) {
		if ( $zahl[ $schluessel ]['kino'] || $zahl[ $schluessel ]['termine'] || $zahl[ $schluessel ]['geschichten'] >= 2 ) {
			$staedte[ $schluessel ] = $name;
		}
	}
	asort( $staedte, SORT_LOCALE_STRING | SORT_FLAG_CASE );

	// Ins HTML kommen nur Geschichten, die jemand sehen kann: die drei neuesten je wählbarer Stadt und, für „Alle
	// Städte“, die drei neuesten der letzten TAMIL_STADT_TAGE Tage (Schlüssel „alle“).
	$geschichten = array();
	$je_stadt    = array();
	$alle        = 0;
	foreach ( $vorrat as $id => $orte ) {
		$orte   = array_values( array_filter( $orte, static fn( string $s ): bool => isset( $staedte[ $s ] ) ) );
		$frisch = $alle < 3 && (int) get_post_timestamp( $id ) >= $grenze;
		$zeigen = array_filter( $orte, static fn( string $s ): bool => ( $je_stadt[ $s ] ?? 0 ) < 3 );
		if ( ! $frisch && ! $zeigen ) {
			continue;
		}
		foreach ( $orte as $s ) {
			$je_stadt[ $s ] = ( $je_stadt[ $s ] ?? 0 ) + 1;
		}
		$alle         += $frisch ? 1 : 0;
		$geschichten[] = array(
			'id'      => (int) $id,
			'staedte' => $orte,
			'alle'    => $frisch,
		);
	}

	$daten = array(
		'staedte'     => $staedte,
		'filme'       => $filme,
		'termine'     => $termine,
		'geschichten' => $geschichten,
		'ids'         => array_values( array_unique( array_merge( array_map( static fn( $f ) => (int) $f['film']['post'], $filme ), wp_list_pluck( $termine, 'id' ), wp_list_pluck( $geschichten, 'id' ) ) ) ),
	);
	return $daten;
}

/**
 * Hinweis auf den Termin eines Beitrags für Anreißer: „Termin: Sa, 6. Dezember 2026“; ein Termin vor heute steht nie
 * da wie eine Ankündigung, sondern als „Termin: war am …“ bzw. „Termin: war vom … bis …“. Leer ohne Termin.
 *
 * @return string Escaptes HTML.
 */
function tamil_termin_hinweis( int $post_id ): string {
	$e = function_exists( 'tamil_site_event' ) ? (array) tamil_site_event( $post_id ) : array();
	if ( empty( $e['datum'] ) ) {
		return '';
	}
	$termin = tamil_termin_text( (string) $e['datum'], (string) ( $e['ende'] ?? '' ) );
	if ( tamil_termin_vorbei( (string) $e['datum'], (string) ( $e['ende'] ?? '' ) ) ) {
		/* translators: %s: Datum oder Zeitraum eines vergangenen Termins */
		$termin = sprintf( preg_match( '/^\d/', $termin ) ? __( 'war vom %s', 'tamil' ) : __( 'war am %s', 'tamil' ), $termin );
	}
	/* translators: %s: Datum des Termins, bei vergangenen Terminen mit „war am“ */
	return '<p class="karte__angaben karte__termin">' . esc_html( sprintf( __( 'Termin: %s', 'tamil' ), $termin ) ) . '</p>';
}
