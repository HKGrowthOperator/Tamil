<?php
/**
 * Auswahl für Startseite, „Diese Woche“ und „Weiterlesen“. Ergebnisse der Startseite sind ID-Listen im Transient
 * (10 Minuten, Schlüssel mit dem heutigen Datum, damit um Mitternacht nichts Vergangenes stehen bleibt) und werden bei
 * jeder Statusänderung eines Beitrags verworfen – die Startseite kostet so wenige Abfragen.
 *
 * Das Cover (Aufmacher) verfällt (3.15.0, TML-W02): ein gesetztes höchstens bis „Aufmacher gilt bis“, sonst sieben
 * Tage; ein markierter Beitrag sieben Tage nach Veröffentlichung. Danach greift die Kette (neuestes Foto). Regeln und
 * Altbestand: tamil_cover_manuell().
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_START_RUBRIKEN = array( 'community', 'kultur', 'entertainment', 'sport', 'news' );

/**
 * Zahl der „Weiteren Meldungen“ auf der Startseite (Bildkarten 16:9 neben dem Aufmacher).
 */
const TAMIL_START_MELDUNGEN = 3;

/**
 * Hero der Startseite (Theme 4.1.0): höchstens so viele Beiträge, jeder mit eigenem Foto ab dieser Breite.
 */
const TAMIL_HERO_ANZAHL     = 5;
const TAMIL_HERO_MIN_BREITE = 960;

/**
 * Zahl der Einträge in der nummerierten Liste „Neueste“ neben den Top-Meldungen (ohne Bilder).
 */
const TAMIL_START_LISTE = 6;

/** Beiträge mit dem Haken „Aus dem Archiv“. */
const TAMIL_ARCHIV_WAHL = array(
	'meta_key'   => 'archiv', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- alle zehn Minuten einmal
	'meta_value' => '1', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value -- wie oben
);

/**
 * So viele Tage bleibt ein Cover ohne eigenes Enddatum höchstens stehen (gesetzt oder markiert).
 */
const TAMIL_COVER_TAGE = 7;

/**
 * So viele Beiträge ohne abgelaufenen Termin braucht es oben: drei im Hero, vier Top-Meldungen und die Reihe „Weitere
 * Meldungen“.
 */
const TAMIL_START_OFFEN = 10;

/**
 * Option mit dem Zeitpunkt (Unix-Zeit), zu dem der Aufmacher im Customizer zuletzt geändert wurde.
 */
const TAMIL_COVER_SEIT = 'tamil_aufmacher_seit';

/**
 * Beitrags-IDs (veröffentlicht, ohne bereits verwendete). Beiträge, Meta und Rubriken landen gleich im Cache, damit
 * die Anreißer danach ohne weitere Abfragen auskommen.
 *
 * @param array<string,mixed> $args WP_Query-Argumente.
 * @param int[]               $ohne Ausschließen.
 * @return int[]
 */
function tamil_ids( array $args, array $ohne = array() ): array {
	$defaults = array(
		'post_type'           => 'post',
		'post_status'         => 'publish',
		'fields'              => 'ids',
		'no_found_rows'       => true,
		'ignore_sticky_posts' => true,
		'post__not_in'        => array_values( array_unique( array_map( 'intval', $ohne ) ) ),
	);
	$query    = new WP_Query( array_merge( $defaults, $args ) );
	$ids      = array_map( 'intval', $query->posts );
	tamil_cache_fuellen( $ids );
	return $ids;
}

/**
 * Beiträge, ihre Meta, Rubriken und Beitragsbilder in einem Zug laden.
 *
 * @param int[] $ids Beiträge.
 */
function tamil_cache_fuellen( array $ids ): void {
	if ( ! $ids ) {
		return;
	}
	_prime_post_caches( $ids, true, true );
	$bilder = array_filter( array_map( static fn( $id ) => (int) get_post_meta( $id, '_thumbnail_id', true ), $ids ) );
	if ( $bilder ) {
		_prime_post_caches( array_values( $bilder ), false, true );
	}
}

/**
 * Beiträge mit eigenem Bild (Foto als Beitragsbild oder Bild im Text, keine Titelkarte). Die übrigen bekommen ein
 * Symbolbild aus dem Pool; für die vorderen Plätze werden eigene Bilder bevorzugt.
 *
 * @param array<string,mixed> $args WP_Query-Argumente.
 * @param int[]               $ohne Ausschließen.
 * @return int[]
 */
function tamil_ids_mit_bild( array $args, array $ohne = array(), int $anzahl = 0 ): array {
	$ids = array_values( array_filter( tamil_ids( $args, $ohne ), 'tamil_bild_zeigbar' ) );
	return $anzahl ? array_slice( $ids, 0, $anzahl ) : $ids;
}

/**
 * Frisch ist ein Beitrag bis zu diesem Alter: Dann geht er oben auch mit Symbolbild einem älteren mit Foto vor.
 */
const TAMIL_FRISCH_TAGE = 14;

/** Mit so vielen frischen Beiträgen mit Foto (Hero und Top-Meldungen) braucht es oben keine Symbolbilder. */
const TAMIL_FRISCH_FOTOS = 8;

function tamil_frisch( int $post_id ): bool {
	return (int) get_post_time( 'U', true, $post_id ) > time() - TAMIL_FRISCH_TAGE * DAY_IN_SECONDS;
}

/**
 * Was oben stehen darf: Beiträge mit eigenem Bild, dazu frische mit Symbolbild, solange es zu wenige frische mit Foto
 * gibt. Der Radar liefert oft kein Foto; ohne diese Regel stünde wochenlang Altes oben.
 *
 * @param int[] $ids Beiträge, neueste zuerst.
 * @return int[]
 */
function tamil_oben_zeigbar( array $ids ): array {
	$fotos = array_filter( $ids, 'tamil_bild_zeigbar' );
	return array_values( count( array_filter( $fotos, 'tamil_frisch' ) ) >= TAMIL_FRISCH_FOTOS ? $fotos : array_filter( $ids, static fn( $id ): bool => tamil_bild_zeigbar( (int) $id ) || tamil_frisch( (int) $id ) ) );
}

/**
 * Reihenfolge für den Hero: frische Fotos, dann höchstens zwei frische Beiträge mit Symbolbild. Ältere Fotos
 * füllen dann nur noch bis zum dritten Platz auf; ohne etwas Frisches bleiben sie alle.
 *
 * @param int[] $ids  Beiträge, neueste zuerst.
 * @param int[] $vorn Was schon im Hero steht; es zählt mit.
 * @return int[]
 */
function tamil_hero_folge( array $ids, array $vorn = array() ): array {
	$fotos = array_filter( $ids, 'tamil_hero_tauglich' );
	$neu   = array_filter( $fotos, 'tamil_frisch' );
	$alt   = array_diff( $fotos, $neu );
	$neu   = array_merge( $neu, array_slice( array_filter( $ids, static fn( $id ): bool => tamil_frisch( (int) $id ) && ! tamil_bild_zeigbar( (int) $id ) ), 0, 2 ) );
	$da    = count( $neu ) + count( $vorn );
	return array_merge( $neu, $neu || array_filter( $vorn, 'tamil_frisch' ) ? array_slice( $alt, 0, max( 0, 3 - $da ) ) : $alt );
}

/**
 * Schlüssel des Transients der Startseite (mit dem heutigen Datum in der Zeitzone der Website: ein Cover, das mit dem
 * Tag „Aufmacher gilt bis“ endet, fällt so um Mitternacht ohne Leeren des Zwischenspeichers weg).
 */
function tamil_start_schluessel(): string {
	return 'tamil_start_' . TAMIL_THEME_VERSION . '_' . current_time( 'Ymd' );
}

/**
 * Das im Customizer gesetzte Cover mit seiner Frist.
 *
 * Regel (Masterplan 21.11.2026, TML-W02):
 * 1. Ist „Aufmacher gilt bis“ gesetzt, gilt das Cover bis zum Ende dieses Tages (Zeitzone der Website), egal wie
 *    lange es schon steht.
 * 2. Ohne Datum gilt es höchstens TAMIL_COVER_TAGE Tage ab dem Zeitpunkt, an dem die Beitrags-ID zuletzt geändert
 *    wurde (Option TAMIL_COVER_SEIT, geschrieben von tamil_cover_merken()).
 * 3. Altbestand ohne diesen Zeitpunkt (Cover vor 3.15.0 gesetzt): Es zählt die Veröffentlichung des Beitrags plus
 *    TAMIL_COVER_TAGE Tage. Bewusst nicht das Änderungsdatum: Eine Tippfehlerkorrektur am Beitrag darf ein altes
 *    Cover nicht verlängern, und die Regel ist dieselbe wie bei markierten Beiträgen. Wer ein älteres Stück länger
 *    oben halten will, setzt das Datum.
 *
 * @return array{id:int,ende:int,abgelaufen:bool,grund:string} ende: Unix-Zeit, ab der das Cover nicht mehr gilt
 *                                                             (0 ohne gesetztes Cover); grund: datum|gesetzt|altbestand.
 */
function tamil_cover_manuell(): array {
	$id = absint( tamil_opt( 'aufmacher_id' ) );
	if ( ! $id ) {
		return array(
			'id'         => 0,
			'ende'       => 0,
			'abgelaufen' => false,
			'grund'      => '',
		);
	}
	$bis   = tamil_sanitize_datum( tamil_opt( 'aufmacher_bis' ) );
	$seit  = (int) get_option( TAMIL_COVER_SEIT, 0 );
	$dauer = TAMIL_COVER_TAGE * DAY_IN_SECONDS;
	if ( '' !== $bis ) {
		$grund = 'datum';
		$ende  = ( new DateTimeImmutable( $bis . ' 00:00:00', wp_timezone() ) )->modify( '+1 day' )->getTimestamp();
	} elseif ( $seit > 0 ) {
		$grund = 'gesetzt';
		$ende  = $seit + $dauer;
	} else {
		$grund = 'altbestand';
		$ende  = (int) get_post_time( 'U', true, $id ) + $dauer;
	}
	return array(
		'id'         => $id,
		'ende'       => $ende,
		'abgelaufen' => time() >= $ende,
		'grund'      => $grund,
	);
}

/**
 * Zeitpunkt festhalten, sobald sich die Beitrags-ID des Aufmachers ändert (Customizer, wp-cli, Import), und die
 * Auswahl der Startseite verwerfen. Hängt an der Option der Theme-Einstellungen; wird die ID geleert, verschwindet
 * auch der Zeitpunkt.
 *
 * @param mixed $alt Bisherige Theme-Einstellungen.
 * @param mixed $neu Neue Theme-Einstellungen.
 */
function tamil_cover_merken( $alt, $neu ): void {
	$vorher  = absint( is_array( $alt ) ? ( $alt['tamil_aufmacher_id'] ?? 0 ) : 0 );
	$nachher = absint( is_array( $neu ) ? ( $neu['tamil_aufmacher_id'] ?? 0 ) : 0 );
	if ( $vorher !== $nachher ) {
		if ( $nachher ) {
			update_option( TAMIL_COVER_SEIT, time(), false );
		} else {
			delete_option( TAMIL_COVER_SEIT );
		}
	}
	tamil_flush_auswahl();
}
add_action( 'update_option_theme_mods_' . get_option( 'stylesheet' ), 'tamil_cover_merken', 10, 2 );
add_action( 'add_option_theme_mods_' . get_option( 'stylesheet' ), static fn( $name, $neu ) => tamil_cover_merken( array(), $neu ), 10, 2 );

/**
 * Markierte Beiträge, die noch als Cover taugen: veröffentlicht vor weniger als TAMIL_COVER_TAGE Tagen.
 *
 * @return int[]
 */
function tamil_cover_markierte(): array {
	$grenze = time() - TAMIL_COVER_TAGE * DAY_IN_SECONDS;
	$ids    = array_map( 'intval', (array) get_option( 'sticky_posts', array() ) );
	return array_values( array_filter( $ids, static fn( $id ) => (int) get_post_time( 'U', true, $id ) > $grenze ) );
}

/**
 * Taugt der Beitrag für den Hero? Nur mit eigenem Foto (Beitragsbild oder Bild im Text), nie ein Symbolbild, ein
 * Pool- oder Filmbild oder eine Titelkarte, kein beschnittenes Band, und das Original mindestens
 * TAMIL_HERO_MIN_BREITE breit (das Bild steht über die ganze Seitenbreite).
 */
function tamil_hero_tauglich( int $post_id ): bool {
	$w = tamil_bildwahl( $post_id );
	if ( 'eigen' !== $w['art'] || ! empty( $w['symbol'] ) || ! empty( $w['breit'] ) ) {
		return false;
	}
	$meta = wp_get_attachment_metadata( (int) $w['id'] );
	return (int) ( $meta['width'] ?? 0 ) >= TAMIL_HERO_MIN_BREITE;
}

/**
 * Hat sich der Beitrag überlebt? Ankündigung eines Termins, der vorbei ist (Feld „Termin“ oder der Tag in der
 * Überschrift eines Events), oder Kinoliste, deren letzter Spieltag vorbei ist.
 */
function tamil_beitrag_vorbei( int $id ): bool {
	if ( tamil_termin_vorbei( (string) get_post_meta( $id, 'event_datum', true ), (string) get_post_meta( $id, 'event_ende', true ) ) ) {
		return true;
	}
	$film = tamil_kino_film( $id );
	if ( ! empty( $film['bis'] ) && $film['bis'] < current_time( 'Y-m-d' ) ) {
		return true;
	}
	return function_exists( 'tamil_site_termin_im_text_vorbei' ) && tamil_site_termin_im_text_vorbei( $id );
}

/**
 * Gehört nicht mehr nach oben: vorbei oder Kino und Events, die älter als 60 Tage sind („läuft auch in der neuen Woche“).
 * Kritiken, Texte fürs Archiv und alles mit einem Tag, der noch kommt, sind ausgenommen.
 */
function tamil_ueberholt( int $id ): bool {
	if ( tamil_beitrag_vorbei( $id ) ) {
		return true;
	}
	return has_category( array( 'kino', 'events' ), $id ) && (int) get_post_time( 'U', true, $id ) < time() - 60 * DAY_IN_SECONDS
		&& ! get_post_meta( $id, 'archiv', true ) && '' === (string) get_post_meta( $id, 'event_datum', true ) && ! tamil_kino_film( $id )
		&& ! ( function_exists( 'tamil_site_kritik' ) && tamil_site_kritik( $id ) );
}

/**
 * Wurde der Beitrag vor dem Termin geschrieben, und ist der Termin vorbei? Ein Bericht vom Tag danach ist keine
 * Ankündigung mehr, auch wenn das Feld „Termin“ ausgefüllt ist.
 */
function tamil_ankuendigung_vorbei( int $id ): bool {
	$tag = substr( (string) get_post_meta( $id, 'event_ende', true ) ?: (string) get_post_meta( $id, 'event_datum', true ), 0, 10 ); // phpcs:ignore Universal.Operators.DisallowShortTernary.Found -- leeres Ende: Beginn zählt
	return ( '' === $tag || get_the_date( 'Y-m-d', $id ) <= $tag ) && tamil_beitrag_vorbei( $id );
}

/**
 * Vergangene Ankündigungen hinter alles andere stellen, sonst bleibt die Reihenfolge. Sie fallen nicht weg, damit eine
 * Seite mit wenigen Beiträgen keine Lücken bekommt.
 *
 * @param int[] $ids Beiträge.
 * @return int[]
 */
function tamil_vorbei_ans_ende( array $ids ): array {
	$vorbei = array_values( array_filter( $ids, 'tamil_beitrag_vorbei' ) );
	return array_merge( array_values( array_diff( $ids, $vorbei ) ), $vorbei );
}

/**
 * Gesetzte Beiträge auf ihren Plätzen lassen und die Lücken der Reihe nach füllen. Reicht der Nachschub nicht, rücken
 * die übrigen auf (keine leeren Plätze).
 *
 * @param array<int,int> $fest  Platz => Beitrag.
 * @param int[]          $rest  Nachschub, das Erste zuerst.
 * @param int            $zahl  Zahl der Plätze.
 * @return int[]
 */
function tamil_plaetze_fuellen( array $fest, array $rest, int $zahl ): array {
	$rest = array_values( $rest );
	$aus  = array();
	for ( $i = 0; $i < $zahl; $i++ ) {
		$aus[] = (int) ( $fest[ $i ] ?? array_shift( $rest ) );
	}
	return array_values( array_filter( $aus ) );
}

/**
 * Das erste Foto, das groß genug für ein großes Feld ist, nach vorn; ein kleines Logo-Bild rückt nach hinten. Ein
 * altes Foto überholt dabei keinen frischen Beitrag.
 *
 * @param int[] $ids Beiträge.
 * @return int[]
 */
function tamil_grosses_foto_vorn( array $ids ): array {
	$offen = array_filter( $ids, static fn( $id ): bool => ! tamil_ueberholt( (int) $id ) ); // Vergangenes nie groß, solange es anderes gibt
	foreach ( $offen ? $offen : $ids as $id ) {
		if ( tamil_hero_tauglich( (int) $id ) && ( tamil_frisch( (int) $id ) || ! array_filter( $offen ? $offen : $ids, 'tamil_frisch' ) ) ) {
			return array_merge( array( (int) $id ), array_values( array_diff( $ids, array( $id ) ) ) );
		}
	}
	return array_values( $ids );
}

/**
 * Reihenfolge der Top-Meldungen und der Reihe darunter: die ersten drei stehen im Raster, davon die erste im großen Feld.
 *
 * @param array<string,mixed> $a Ergebnis von tamil_start_auswahl().
 * @return int[]
 */
function tamil_start_top( array $a ): array {
	$pool = array_map( 'intval', array_merge( $a['neben'], $a['meldungen'] ) );
	return empty( $a['top_fest'] ) ? tamil_grosses_foto_vorn( $pool ) : $pool;
}

/**
 * Startseite klar2 (seit 4.1.0): Hero mit bis zu fünf Beiträgen (der Aufmacher vorn), Top-Meldungen (ein großes
 * Stück in „neben“[0], zwei mittlere in „neben“[1..2]), die nummerierte Liste „Neueste“ (liste), drei Meldungen, Rubrikkacheln, „Diese Woche“ (zwei Kino-Beiträge
 * mit Bild), „Küche“ (vier mit Bild) und weitere Rubrikblöcke. Ohne Dubletten; Ergebnis zehn Minuten im Transient,
 * höchstens aber bis zum Ablauf des Covers (frist).
 *
 * @return array{lead:int,frist:int,hero:int[],neben:int[],top_fest:bool,liste:int[],meldungen:int[],kacheln:array,woche:array,kueche:int[],rubriken:array<string,int[]>,kritiken:int[],archiv:int[]}
 */
function tamil_start_auswahl(): array {
	$cached = get_transient( tamil_start_schluessel() );
	if ( is_array( $cached ) && isset( $cached['lead'], $cached['hero'], $cached['kritiken'] ) && ( empty( $cached['frist'] ) || time() < (int) $cached['frist'] ) ) {
		return $cached;
	}
	$used = array();

	// Von der Redaktion gesetzte Plätze (Plugin tamil-site, Beiträge → Startseite): Platz => Beitrag. Sie gehen allem
	// vor; die übrigen Plätze füllen sich von selbst. Im Hero braucht auch ein gesetzter Beitrag ein zeigbares Bild.
	$fest      = (array) apply_filters( 'tamil_start_gesetzt', array() );
	$fest_hero = array_filter( array_map( 'intval', (array) ( $fest['hero'] ?? array() ) ), 'tamil_bild_zeigbar' );
	$fest_top  = array_diff( array_map( 'intval', (array) ( $fest['top'] ?? array() ) ), $fest_hero );
	// Oben steht nur, was jünger als ein Jahr ist. Gibt es davon keine drei, füllen die Texte fürs Archiv und dann der
	// übrige Bestand auf, damit eine frisch umgezogene Website nicht leer ist.
	$jung     = array( 'date_query' => array( array( 'after' => '1 year ago' ) ) );
	$vergeben = array_merge( $fest_hero, $fest_top );
	$mit_bild = tamil_oben_zeigbar( tamil_ids( array( 'posts_per_page' => 60 ) + $jung, $vergeben ) );
	if ( count( $mit_bild ) < 3 ) {
		$jung     = array();
		$archiv   = tamil_ids_mit_bild( array( 'posts_per_page' => 12 ) + TAMIL_ARCHIV_WAHL, array_merge( $vergeben, $mit_bild ) );
		$mit_bild = array_merge( $mit_bild, $archiv, tamil_ids_mit_bild( array( 'posts_per_page' => 60 ), array_merge( $vergeben, $mit_bild, $archiv ) ) );
	}
	$mit_bild = tamil_vorbei_ans_ende( $mit_bild );
	// In ruhigen Wochen bliebe oben sonst Vergangenes stehen („Porattam kommt am 25. Oktober“ im Januar): Dann rücken
	// Texte fürs Archiv davor, mit „Aus dem Archiv“ in der Dachzeile (tamil_meta()).
	$offen  = array_values( array_filter( $mit_bild, static fn( $id ): bool => ! tamil_ueberholt( (int) $id ) ) );
	$fehlen = min( TAMIL_START_OFFEN - count( $offen ), count( $mit_bild ) - count( $offen ) ); // höchstens so viele, wie Vergangenes weicht
	if ( $fehlen > 0 ) {
		$archiv   = tamil_ids_mit_bild( array( 'posts_per_page' => 12 ) + TAMIL_ARCHIV_WAHL, array_merge( $vergeben, $mit_bild ) );
		$offen    = array_merge( $offen, array_slice( $archiv, 0, $fehlen ) );
		$mit_bild = array_merge( $offen, array_values( array_diff( $mit_bild, $offen ) ) );
	}
	$offen = $offen ? $offen : $mit_bild;

	// Aufmacher: im Customizer gesetzt und noch gültig (tamil_cover_manuell()), sonst neuester markierter Beitrag mit
	// Bild aus den letzten sieben Tagen, sonst neuester mit Foto (kein beschnittenes Band), sonst neuester mit Bild.
	// Ein abgelaufenes Cover bleibt nie stehen. frist: wann das gewählte Cover verfällt (0 = kein Verfall).
	$cover = tamil_cover_manuell();
	$lead  = $cover['abgelaufen'] ? 0 : $cover['id'];
	$frist = $cover['ende'];
	if ( ! $lead || 'publish' !== get_post_status( $lead ) || ! tamil_bild_zeigbar( $lead ) ) {
		$sticky = tamil_cover_markierte();
		$lead   = $sticky ? ( tamil_ids_mit_bild(
			array(
				'post__in'       => $sticky,
				'posts_per_page' => count( $sticky ),
			),
			array(),
			1
		)[0] ?? 0 ) : 0;
		$frist  = $lead ? (int) get_post_time( 'U', true, $lead ) + TAMIL_COVER_TAGE * DAY_IN_SECONDS : 0;
	}
	if ( ! $lead ) {
		$fotos = array_values( array_filter( $mit_bild, static fn( $id ) => ! tamil_bildwahl( $id )['breit'] ) );
		$folge = tamil_hero_folge( $offen );
		$lead  = $folge && tamil_frisch( $folge[0] ) ? $folge[0] : $fotos[0] ?? ( $mit_bild[0] ?? ( tamil_vorbei_ans_ende( tamil_ids( array( 'posts_per_page' => 5 ) ) )[0] ?? 0 ) );
		$frist = 0;
	}
	if ( isset( $fest_hero[0] ) ) {
		$lead  = $fest_hero[0];
		$frist = 0;
	}
	$fest_hero = array( 0 => (int) $lead ) + array_diff( $fest_hero, array( (int) $lead ) );
	$fest_top  = array_diff( $fest_top, $fest_hero );
	$fristen   = array_filter( array( $frist, (int) ( $fest['frist'] ?? 0 ) ) );
	$frist     = $fristen ? min( $fristen ) : 0;
	$used      = array_merge( array( $lead ), $fest_top );

	// Hero: der Aufmacher vorn (er steht dort immer, auch wenn sein Bild kein eigenes Foto ist: ein gesetztes Cover
	// gilt), dahinter die neuesten Beiträge mit eigenem Foto. Was im Hero steht, erscheint darunter nicht noch einmal.
	$hero = $lead ? tamil_plaetze_fuellen(
		$fest_hero,
		tamil_hero_folge( array_diff( $offen, $fest_hero ), $fest_hero ),
		// Bei wenigen neuen Beiträgen wird der Hero kürzer, damit darunter drei Top-Meldungen bleiben
		max( array_key_last( $fest_hero ) + 1, min( TAMIL_HERO_ANZAHL, max( 1, count( $mit_bild ) - 7, min( 3, count( $mit_bild ) - 3 ) ) ) )
	) : array();
	$used = array_merge( $used, $hero );

	// Diese Woche zuerst (nur Aktuelles, tamil_woche_auswahl()): Filme und Termine stehen dort und nicht noch einmal
	// unter den Nebenstücken oder Meldungen.
	$woche = tamil_woche_auswahl( $used );
	$used  = array_merge( $used, $woche['bilder'], array_map( 'intval', wp_list_pluck( $woche['filme'], 'post' ) ), $woche['termine'] );

	// Nebenstücke: vier mit Bild; Meldungen: drei Bildkarten 16:9 (so hoch wie der Aufmacher daneben), mit Bild
	// bevorzugt, sonst die neuesten. Was hier nicht steht, rückt in die Rubrikblöcke.
	$neben     = array_diff( $mit_bild, $used );
	$neben     = $fest_top ? tamil_plaetze_fuellen( $fest_top, isset( $fest_top[0] ) ? $neben : tamil_grosses_foto_vorn( $neben ), 4 ) : array_slice( array_values( $neben ), 0, 4 );
	$used      = array_merge( $used, $neben );
	$meldungen = array_slice( array_values( array_diff( $mit_bild, $used ) ), 0, TAMIL_START_MELDUNGEN );
	if ( count( $meldungen ) < TAMIL_START_MELDUNGEN ) {
		$meldungen = array_merge( $meldungen, tamil_ids( array( 'posts_per_page' => TAMIL_START_MELDUNGEN - count( $meldungen ) ) + $jung, array_merge( $used, $meldungen ) ) );
	}
	// „Weitere Meldungen“ gibt es nur als volle Reihe; was nicht reicht, steht in der Liste daneben
	if ( ! $fest_top && count( $neben ) + count( $meldungen ) < 4 + TAMIL_START_MELDUNGEN ) {
		$used      = array_diff( $used, $neben );
		$neben     = array_slice( tamil_grosses_foto_vorn( array_merge( $neben, $meldungen ) ), 0, 3 );
		$meldungen = array();
		$used      = array_merge( $used, $neben );
	}
	$used = array_merge( $used, $meldungen );

	// Nummerierte Liste „Neueste“ neben den Top-Meldungen: die neuesten Beiträge ohne Rücksicht aufs Bild (die Liste
	// zeigt keine Bilder), ohne alles, was im Hero oder in den Top-Meldungen steht.
	// Vorbei gegangene Ankündigungen nur, wenn es sonst nichts gibt: „am 25. Oktober“ ist im Januar nicht neu.
	// Davor stehen Kino und Events, die älter als 30 Tage sind und keinen erkennbaren Tag nennen („Samstagnacht in Uzwil“).
	$liste  = tamil_ids( array( 'posts_per_page' => 4 * TAMIL_START_LISTE ) + $jung, $used );
	$grenze = time() - 30 * DAY_IN_SECONDS;
	$aelter = array_filter( $liste, static fn( $id ) => (int) get_post_time( 'U', true, $id ) < $grenze && has_category( array( 'kino', 'events' ), $id ) );
	$liste  = array_slice( tamil_vorbei_ans_ende( array_merge( array_diff( $liste, $aelter ), $aelter ) ), 0, TAMIL_START_LISTE );
	$used   = array_merge( $used, $liste );

	// Küche: Rezept der Woche aus dem Customizer zuerst, dann die neuesten mit Bild.
	$kueche = array();
	$rezept = absint( tamil_opt( 'rezept_id' ) );
	if ( $rezept && 'publish' === get_post_status( $rezept ) && tamil_bild_zeigbar( $rezept ) ) {
		$kueche[] = $rezept;
	}
	if ( get_category_by_slug( 'kueche' ) ) {
		$kueche = array_merge(
			$kueche,
			tamil_ids_mit_bild(
				array(
					'posts_per_page' => 12,
					'category_name'  => 'kueche',
				),
				array_merge( $used, $kueche ),
				4 - count( $kueche )
			)
		);
	}
	$used = array_merge( $used, $kueche );

	// Weitere Rubriken: je vier mit Bild aus dem letzten Jahr, ein Block erst ab drei Beiträgen. Lieber kein Block als
	// einer, der Jahre alte Meldungen zeigt, als wären sie neu; Altes steht unter „Aus dem Archiv“.
	$rubriken = array();
	foreach ( TAMIL_START_RUBRIKEN as $slug ) {
		if ( ! get_category_by_slug( $slug ) ) {
			continue;
		}
		$ids = array_slice(
			tamil_vorbei_ans_ende(
				tamil_ids_mit_bild(
					array(
						'posts_per_page' => 12,
						'category_name'  => $slug,
						'date_query'     => array( array( 'after' => '1 year ago' ) ),
					),
					$used
				)
			),
			0,
			4
		);
		if ( count( $ids ) >= 3 ) {
			$rubriken[ $slug ] = $ids;
			$used              = array_merge( $used, $ids );
		}
	}

	$archiv = tamil_start_archiv( $used );
	$used   = array_merge( $used, $archiv );

	// Solange es kaum Rubrikblöcke gibt (nach dem Umzug, in ruhigen Zeiten), stehen dort unsere Kritiken: Sie veralten
	// nicht, und Jahr und Wertung stehen auf der Karte.
	$kritiken = array();
	if ( count( $rubriken ) < 2 && function_exists( 'tamil_site_kritiken' ) ) {
		$kritiken = array_slice( array_values( array_filter( array_diff( tamil_site_kritiken( 20 ), $used ), 'tamil_bild_zeigbar' ) ), 0, 4 );
		$kritiken = count( $kritiken ) >= 3 ? $kritiken : array();
	}

	$auswahl = array(
		'lead'      => (int) $lead,
		'frist'     => (int) $frist,
		'hero'      => $hero,
		'neben'     => $neben,
		'top_fest'  => (bool) $fest_top,
		'liste'     => $liste,
		'meldungen' => $meldungen,
		'kacheln'   => tamil_kacheln_auswahl(),
		'woche'     => $woche,
		'kueche'    => $kueche,
		'rubriken'  => $rubriken,
		'kritiken'  => $kritiken,
		'archiv'    => $archiv,
	);
	set_transient( tamil_start_schluessel(), $auswahl, 10 * MINUTE_IN_SECONDS );
	return $auswahl;
}

/**
 * „Aus dem Archiv“: vier Beiträge mit dem Haken „archiv“, die älter als ein Jahr sind. Jede Woche rückt die Auswahl um
 * vier weiter, damit alle vier wechseln. Unter vier passenden gibt es den Block nicht.
 *
 * @param int[] $ohne Schon auf der Seite.
 * @return int[]
 */
function tamil_start_archiv( array $ohne ): array {
	$ids = tamil_ids_mit_bild(
		array(
			'posts_per_page' => 60,
			'date_query'     => array( array( 'before' => '1 year ago' ) ),
		) + TAMIL_ARCHIV_WAHL,
		$ohne
	);
	if ( count( $ids ) < 4 ) {
		return array();
	}
	$start = 4 * (int) floor( time() / WEEK_IN_SECONDS ) % count( $ids );
	return array_slice( array_merge( array_slice( $ids, $start ), $ids ), 0, 4 );
}

/**
 * „Diese Woche“: nur, was diese Woche zählt.
 * - Im Kino: Filme mit Spieltagen ab heute (aus kino_fakten), höchstens zwei.
 * - Bildkacheln groß und klein: nur Beiträge, deren Film einen Spieltag ab heute hat (tamil_woche_bilder()). Gibt es
 *   keine, bleiben die Plätze leer; das Raster rückt zusammen (ohne-gross, ohne-klein). Nie ein alter Film
 *   (TML-W03, 3.15.0; bis 3.14.0 reichte ein Kino-Beitrag der letzten 30 Tage).
 * - Termine: die kommenden der nächsten 14 Tage (höchstens drei), sonst die nächsten drei.
 *
 * @param int[] $ohne Schon auf der Seite verwendete Beiträge.
 * @return array{bilder:int[],filme:array<int,array<string,mixed>>,termine:int[]}
 */
function tamil_woche_auswahl( array $ohne = array() ): array {
	$heute   = current_time( 'Y-m-d' );
	$alle    = tamil_kino_filme( 20 );
	$filme   = array_slice( $alle, 0, 2 );
	$bilder  = tamil_woche_bilder( $alle, array_merge( $ohne, wp_list_pluck( $filme, 'post' ) ) );
	$termine = array();
	if ( function_exists( 'tamil_site_termine_sicher' ) ) {
		$kommend = array_values( array_diff( tamil_site_termine_sicher( 12 ), $ohne ) );
		$grenze  = wp_date( 'Y-m-d', (int) strtotime( $heute . ' +14 days' ) );
		$bald    = array_values( array_filter( $kommend, static fn( $id ) => substr( (string) get_post_meta( $id, 'event_datum', true ), 0, 10 ) <= $grenze ) );
		$termine = array_slice( $bald ? $bald : $kommend, 0, 3 );
		tamil_cache_fuellen( $termine );
	}
	return array(
		'bilder'  => $bilder,
		'filme'   => $filme,
		'termine' => $termine,
	);
}

/**
 * Bildkacheln von „Diese Woche“: Beiträge zu Filmen, die ab heute noch laufen. Zuerst Beiträge der Rubrik Kino, die
 * von einem dieser Filme handeln (gleicher Filmschlüssel wie in inc/filmbilder.php: Film aus der Kinoliste oder
 * Titel in Anführungszeichen, genau gleich, kein ungefährer Treffer), neueste zuerst; dann die Kinolisten der Filme
 * selbst. Die Quelle der Spieltage bleibt tamil_kino_filme() (Plugin tamil-site, Meta kino_fakten).
 *
 * @param array<int,array<string,mixed>> $laufend Ergebnis von tamil_kino_filme(): Filme mit Spieltag ab heute.
 * @param int[]                          $ohne    Schon verwendete Beiträge (auch die Filme unter „Im Kino“).
 * @return int[]
 */
function tamil_woche_bilder( array $laufend, array $ohne = array(), int $anzahl = 2 ): array {
	if ( ! $laufend ) {
		return array();
	}
	$ohne       = array_map( 'intval', $ohne );
	$posts      = array_map( 'intval', wp_list_pluck( $laufend, 'post' ) );
	$schluessel = array_filter( array_map( static fn( $f ) => tamil_film_norm( (string) $f['film'] ), $laufend ) );
	$bilder     = array();
	if ( get_category_by_slug( 'kino' ) ) {
		$kandidaten = tamil_ids(
			array(
				'posts_per_page' => 40,
				'category_name'  => 'kino',
			),
			$ohne
		);
		foreach ( $kandidaten as $id ) {
			if ( in_array( $id, $posts, true ) || array_intersect( tamil_film_schluessel( $id ), $schluessel ) ) {
				$bilder[] = $id;
			}
		}
	}
	foreach ( $posts as $id ) {
		if ( ! in_array( $id, $bilder, true ) && ! in_array( $id, $ohne, true ) ) {
			$bilder[] = $id;
		}
	}
	return array_slice( $bilder, 0, $anzahl );
}

/**
 * Rubrikkacheln: jede Rubrik des Bands mit dem Foto ihres neuesten Beitrags (sonst das Rubrikfoto).
 *
 * @return array<int,array{label:string,url:string,slug:string,bild:int}>
 */
function tamil_kacheln_auswahl(): array {
	$kacheln = array();
	foreach ( tamil_nav_items() as $item ) {
		if ( '' === $item['slug'] ) {
			continue;
		}
		$bild = 0;
		if ( get_category_by_slug( $item['slug'] ) ) {
			$ids  = tamil_ids_mit_bild(
				array(
					'posts_per_page' => 8,
					'category_name'  => $item['slug'],
				)
			);
			$bild = tamil_leitbild( $ids ) ? tamil_leitbild( $ids ) : (int) ( $ids[0] ?? 0 );
		}
		$kacheln[] = array(
			'label' => $item['label'],
			'url'   => $item['url'],
			'slug'  => $item['slug'],
			'bild'  => $bild,
		);
	}
	return $kacheln;
}

/**
 * Rubrikkacheln ohne die aktuelle Rubrik (Rubrik- und Fehlerseiten), aus dem Transient der Startseite.
 *
 * @return array<int,array{label:string,url:string,slug:string,bild:int}>
 */
function tamil_kacheln_ohne( string $slug = '' ): array {
	$kacheln = tamil_start_auswahl()['kacheln'];
	return array_values( array_filter( $kacheln, static fn( $k ) => $k['slug'] !== $slug ) );
}

/**
 * Cache verwerfen, sobald sich an Beiträgen oder Einstellungen etwas ändert.
 */
function tamil_flush_auswahl(): void {
	delete_transient( tamil_start_schluessel() );
	delete_transient( 'tamil_staedte_da' ); // Menüpunkt „nach Stadt“ (inc/stadtseiten.php)
	delete_transient( 'tamil_filmbilder' ); // Verzeichnis der Filmbilder (inc/filmbilder.php)
	delete_transient( 'tamil_kopf_neu' ); // Top-News in der Kopfzeile (inc/navigation.php)
}
add_action( 'transition_post_status', 'tamil_flush_auswahl' );
add_action( 'deleted_post', 'tamil_flush_auswahl' );
add_action( 'customize_save_after', 'tamil_flush_auswahl' );
add_action( 'update_option_sticky_posts', 'tamil_flush_auswahl' );
add_action( 'updated_post_meta', 'tamil_flush_auswahl_meta', 10, 3 );
add_action( 'added_post_meta', 'tamil_flush_auswahl_meta', 10, 3 );

function tamil_flush_auswahl_meta( $meta_id, $post_id, $meta_key ): void {
	if ( in_array( $meta_key, array( '_thumbnail_id', 'kino_fakten', 'event_datum', 'bild_origin', 'bild_credit' ), true ) ) {
		tamil_flush_auswahl();
	}
}

/**
 * „Weiterlesen“: erst die Reihe und Texte derselben Person (Plugin, includes/verfasser.php), dann Beiträge zum selben Film, nach einer
 * Kritik zwei weitere Kritiken, dann Beiträge mit denselben Schlagwörtern (je seltener das gemeinsame Schlagwort, desto weiter vorn,
 * bei Gleichstand der neuere), dann die neuesten der Hauptkategorie, dann die neuesten überhaupt. Ankündigungen von
 * Terminen, die schon vorbei sind, fallen weg.
 *
 * @return int[]
 */
function tamil_related( int $post_id, int $anzahl = 3 ): array {
	$gueltig = static fn( int $id ): bool => ! tamil_beitrag_vorbei( $id );
	$punkte  = array();
	$tags    = get_the_tags( $post_id );
	foreach ( is_array( $tags ) ? $tags : array() as $tag ) {
		if ( $tag->count < 2 ) {
			continue;
		}
		foreach ( tamil_ids(
			array(
				'posts_per_page' => 20,
				'tag_id'         => $tag->term_id,
			),
			array( $post_id )
		) as $id ) {
			$punkte[ $id ] = ( $punkte[ $id ] ?? 0 ) + 1 / $tag->count;
		}
	}
	$punkte = array_filter( $punkte, $gueltig, ARRAY_FILTER_USE_KEY );
	uksort( $punkte, static fn( $a, $b ) => array( $punkte[ $b ], get_post_time( 'U', true, $b ) ) <=> array( $punkte[ $a ], get_post_time( 'U', true, $a ) ) );
	$erst = function_exists( 'tamil_site_verwandte' ) ? tamil_site_verwandte( $post_id ) : array();
	// Nach einer Kritik folgen zwei andere Kritiken, die besten zuerst
	$kritiken = function_exists( 'tamil_site_kritik' ) && tamil_site_kritik( $post_id ) ? array_slice( array_values( array_diff( tamil_site_kritiken( 8 ), array( $post_id ) ) ), 0, 2 ) : array();
	$ids      = array_slice( array_values( array_unique( array_merge( $erst, tamil_film_beitraege( $post_id ), $kritiken, array_keys( $punkte ) ) ) ), 0, $anzahl );

	$kat = tamil_hauptkategorie( $post_id );
	foreach ( array_filter( array( $kat ? array( 'cat' => $kat->term_id ) : null, array() ), 'is_array' ) as $args ) {
		if ( count( $ids ) < $anzahl ) {
			$neu = tamil_ids( array_merge( $args, array( 'posts_per_page' => $anzahl + 12 ) ), array_merge( $ids, array( $post_id ) ) );
			$ids = array_slice( array_merge( $ids, array_values( array_filter( $neu, $gueltig ) ) ), 0, $anzahl );
		}
	}
	return $ids;
}
