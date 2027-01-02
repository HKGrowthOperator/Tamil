<?php
/**
 * Termin aus dem Text erkennen: „am Samstag, 24. Oktober, um 15 Uhr“, „24.10.2026“, „9. bis 11. Mai“.
 *
 * Ein Beitrag steht nur im Kalender, wenn der Beginn eingetragen ist. Steht das Datum im Text, schlägt die Prüfliste es
 * zum Übernehmen vor (sie trägt nichts selbst ein). Die Website nutzt es nur, um einen Beitrag der Rubrik Events ohne
 * Termin nicht mehr zu empfehlen, wenn der Tag vorbei ist.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Erster Tag im Text, der nicht vor dem Erscheinen liegt. Ohne Jahr gilt der nächste solche Tag.
 *
 * @param string $text  Text, auch mit HTML.
 * @param string $stand Tag des Erscheinens (JJJJ-MM-TT).
 * @return array{beginn:string,ende:string}|array{} „2026-10-24“ oder mit belegter Uhrzeit „2026-10-24T15:00“.
 */
function tamil_site_termin_erkennen( string $text, string $stand ): array {
	$monate = array( 'januar', 'februar', 'märz', 'april', 'mai', 'juni', 'juli', 'august', 'september', 'oktober', 'november', 'dezember' );
	$text   = html_entity_decode( (string) preg_replace( '/<[^>]+>/', ' ', $text ), ENT_QUOTES | ENT_HTML5, 'UTF-8' );
	$text   = (string) preg_replace( '/[\s\x{00A0}\x{202F}]+/u', ' ', $text );
	$tag    = static function ( string $t, string $m, string $j ) use ( $monate, $stand ): string {
		$m     = is_numeric( $m ) ? (int) $m : (int) array_search( mb_strtolower( str_replace( 'Jänner', 'Januar', $m ) ), $monate, true ) + 1;
		$jahre = '' !== $j ? array( (int) $j ) : array( (int) substr( $stand, 0, 4 ), (int) substr( $stand, 0, 4 ) + 1 );
		foreach ( $jahre as $jahr ) {
			$iso = checkdate( $m, (int) $t, $jahr ) ? sprintf( '%04d-%02d-%02d', $jahr, $m, $t ) : '';
			if ( $iso >= $stand ) {
				return $iso;
			}
		}
		return '';
	};
	$monat  = '(Januar|Jänner|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)(?!\p{L})';
	$muster = '/(?<![\d.])(?:(\d{1,2})\. ?(?:bis(?: zum)?|und|[–—-]) ?)?(\d{1,2})\. ?(?:' . $monat . '|(1[0-2]|0?[1-9])\.(?=\d{4}|[ ,;)]|$))(?: ?(20\d\d)(?!\d))?(?:,? (?:um |ab )?([01]?\d|2[0-3])(?:[:.]([0-5]\d))? Uhr)?/u';
	preg_match_all( $muster, $text, $treffer, PREG_SET_ORDER | PREG_UNMATCHED_AS_NULL );
	foreach ( $treffer as $f ) {
		$m   = (string) ( $f[3] ?? $f[4] );
		$bis = $tag( (string) $f[2], $m, (string) ( $f[5] ?? '' ) );
		if ( '' === $bis ) {
			continue;
		}
		$von = null !== $f[1] && (int) $f[1] < (int) $f[2] && (int) $f[1] > 0 ? substr( $bis, 0, 8 ) . sprintf( '%02d', $f[1] ) : '';
		$uhr = isset( $f[6] ) ? sprintf( 'T%02d:%02d', $f[6], $f[7] ?? 0 ) : '';
		return '' !== $von ? array(
			'beginn' => $von,
			'ende'   => $bis,
		) : array(
			'beginn' => $bis . $uhr,
			'ende'   => '',
		);
	}
	return array();
}

/**
 * Termin eines Beitrags aus Überschrift, Vorspann und Text, in dieser Reihenfolge. Nennt der Vorspann denselben Tag mit
 * Uhrzeit, gilt die genauere Angabe.
 *
 * @param string[] $texte Texte, wichtigster zuerst.
 * @param string   $stand Tag des Erscheinens.
 * @return array{beginn:string,ende:string}|array{}
 */
function tamil_site_termin_aus_texten( array $texte, string $stand ): array {
	$fund = array();
	foreach ( $texte as $text ) {
		$neu = tamil_site_termin_erkennen( (string) $text, $stand );
		if ( $neu && ( ! $fund || ( strlen( $fund['beginn'] ) === 10 && '' === $fund['ende'] && str_starts_with( $neu['beginn'], $fund['beginn'] . 'T' ) ) ) ) {
			$fund = $neu;
		}
	}
	return $fund;
}

/**
 * Beitrag der Rubrik Events ohne eingetragenen Termin, dessen Überschrift oder Vorspann einen vergangenen Tag nennt. In
 * der Rubrik Kino zählt nur die Überschrift, und erst zwei Wochen danach: Ein Film läuft nach seinem Start weiter.
 */
function tamil_site_termin_im_text_vorbei( int $post_id ): bool {
	$kino = has_category( 'kino', $post_id );
	if ( '' !== (string) get_post_meta( $post_id, 'event_datum', true ) || ( ! $kino && ! has_category( 'events', $post_id ) ) ) {
		return false;
	}
	$texte = array( get_post_field( 'post_title', $post_id ) );
	if ( ! $kino ) {
		$texte[] = (string) get_post_meta( $post_id, 'standfirst', true );
	}
	$fund = tamil_site_termin_aus_texten( $texte, (string) get_post_time( 'Y-m-d', false, $post_id ) );
	if ( ! $fund ) {
		// Karten oder ein Ort, aber nirgends ein Tag (die Prüfliste meldet das): nach 60 Tagen lädt der Beitrag nicht mehr ein
		$karten = '' !== (string) get_post_meta( $post_id, 'ticket_url', true ) || ( ! $kino && '' !== (string) get_post_meta( $post_id, 'event_ort', true ) );
		return $karten && empty( tamil_site_kino_fakten( $post_id )['kinos'] ) && (int) get_post_time( 'U', true, $post_id ) < time() - 60 * DAY_IN_SECONDS;
	}
	$grenze = $kino ? current_datetime()->modify( '-14 days' )->format( 'Y-m-d' ) : current_time( 'Y-m-d' );
	return substr( $fund['ende'] ? $fund['ende'] : $fund['beginn'], 0, 10 ) < $grenze;
}
