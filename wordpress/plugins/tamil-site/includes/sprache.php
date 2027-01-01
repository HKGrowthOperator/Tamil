<?php
/**
 * Die Website ist deutsch, auch wenn WordPress es nicht ist.
 *
 * Das deutsche Sprachpaket kommt beim Bau des Containers oder nach der Installation aus dem Netz. Fehlt es oder steht
 * die Sprache noch auf Englisch, meldete die Seite Google und Vorleseprogrammen „Englisch“, neue Adressen verloren ihre
 * Umlaute („lauft“ statt „laeuft“) und Datumsangaben waren englisch. Hier steht, was Leser davon sehen; die Verwaltung
 * bleibt ohne Sprachpaket englisch. Ist eine deutsche Variante eingestellt (de_AT, de_CH, de_DE_formal), gilt sie.
 */

defined( 'ABSPATH' ) || exit;

/**
 * @param string $sprache Eingestellte Sprache, z. B. „en_US“.
 */
function tamil_site_sprache( $sprache ): string {
	return str_starts_with( (string) $sprache, 'de' ) ? (string) $sprache : 'de_DE';
}
add_filter( 'locale', 'tamil_site_sprache', 1 ); // vor WP_Locale_Switcher (10), damit switch_to_locale() weiter gilt

/**
 * Ist das deutsche Sprachpaket von WordPress vorhanden?
 */
function tamil_site_sprachpaket(): bool {
	$sprache = get_locale();
	return is_readable( WP_LANG_DIR . "/$sprache.mo" ) || is_readable( WP_LANG_DIR . "/$sprache.l10n.php" );
}

/**
 * Ohne Sprachpaket: Monate, Wochentage, Zahlen und die wenigen Texte, die WordPress selbst auf der Website ausgibt.
 */
function tamil_site_sprache_ersatz(): void {
	global $wp_locale;
	if ( tamil_site_sprachpaket() || ! $wp_locale instanceof WP_Locale ) {
		return;
	}
	$monate = array( 'Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember' );
	$tage   = array( 'Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag' );
	foreach ( $monate as $i => $monat ) {
		$wp_locale->month[ zeroise( $i + 1, 2 ) ]          = $monat;
		$wp_locale->month_genitive[ zeroise( $i + 1, 2 ) ] = $monat;
		$wp_locale->month_abbrev[ $monat ]                 = mb_substr( $monat, 0, 3 );
	}
	foreach ( $tage as $i => $tag ) {
		$wp_locale->weekday[ $i ]           = $tag;
		$wp_locale->weekday_initial[ $tag ] = mb_substr( $tag, 0, 1 );
		$wp_locale->weekday_abbrev[ $tag ]  = mb_substr( $tag, 0, 2 );
	}
	$wp_locale->number_format = array(
		'thousands_sep' => '.',
		'decimal_point' => ',',
	);

	if ( is_admin() ) {
		return; // dort nur Datum und Zahlen: Sie stehen in den Texten zum Weitersagen und im Kalender
	}
	$texte = array(
		'Page not found'                      => 'Seite nicht gefunden',
		'Page %s'                             => 'Seite %s',
		'Search Results for &#8220;%s&#8221;' => 'Suchergebnisse für „%s“',
		'This content is password protected. To view it please enter your password below:' => 'Dieser Inhalt ist geschützt. Bitte gib das Passwort ein:',
		'Password:'                           => 'Passwort:',
		'Skip to content'                     => 'Zum Inhalt springen',
	);
	add_filter( 'gettext_default', static fn( $text, $original ) => $texte[ $original ] ?? $text, 10, 2 );
}
add_action( 'init', 'tamil_site_sprache_ersatz', 0 );

/* ---- Tamilische Titel: lesbare Adresse --------------------------------------------------- */

/**
 * Tamilische Schrift in lateinische Buchstaben übertragen, in der Schreibweise, die Tamilen selbst benutzen („பொங்கல்“
 * → „pongal“). Nur für Adressen: WordPress macht aus tamilischen Titeln sonst „%e0%ae%aa%e0%af…“, schneidet sie mitten
 * im Wort ab, und ein geteilter Link füllt den halben Bildschirm.
 */
function tamil_site_tamil_latein( string $text ): string {
	if ( ! preg_match( '/\p{Tamil}/u', $text ) ) {
		return $text;
	}
	// Eingeführte Schreibweisen gehen vor
	$text   = strtr(
		$text,
		array(
			'சென்னை'  => 'chennai',
			'தீபாவளி' => 'deepavali',
		)
	);
	$selbst = array_combine( mb_str_split( 'அஆஇஈஉஊஎஏஐஒஓஔஃ' ), array( 'a', 'a', 'i', 'i', 'u', 'u', 'e', 'e', 'ai', 'o', 'o', 'au', 'k' ) );
	$zahlen = array_combine( mb_str_split( '௦௧௨௩௪௫௬௭௮௯' ), range( 0, 9 ) );
	$laute  = array(
		'ா' => 'a',
		'ி' => 'i',
		'ீ' => 'i',
		'ு' => 'u',
		'ூ' => 'u',
		'ெ' => 'e',
		'ே' => 'e',
		'ை' => 'ai',
		'ொ' => 'o',
		'ோ' => 'o',
		'ௌ' => 'au',
		'்' => '',
	);
	// Laut am Wortanfang oder doppelt | zwischen Vokalen | nach Nasal
	$stumm = array(
		'க' => array( 'k', 'g', 'g' ),
		'ச' => array( 's', 's', 'j' ),
		'ட' => array( 't', 'd', 'd' ),
		'த' => array( 'th', 'th', 'th' ),
		'ப' => array( 'p', 'b', 'b' ),
		'ற' => array( 't', 'r', 'r' ),
		'ங' => 'n',
		'ஞ' => 'n',
		'ண' => 'n',
		'ந' => 'n',
		'ன' => 'n',
		'ம' => 'm',
		'ய' => 'y',
		'ர' => 'r',
		'ல' => 'l',
		'ள' => 'l',
		'ழ' => 'zh',
		'வ' => 'v',
		'ஜ' => 'j',
		'ஶ' => 'sh',
		'ஷ' => 'sh',
		'ஸ' => 's',
		'ஹ' => 'h',
	);
	$aus   = '';
	$davor = ''; // '' = Wortanfang, 'v' = Vokal, 'n' = Nasal, sonst der stumme Mitlaut
	preg_match_all( '/([க-ஹ])(\p{M}*)|./us', class_exists( 'Normalizer' ) ? (string) Normalizer::normalize( $text ) : $text, $teile, PREG_SET_ORDER );
	foreach ( $teile as $i => $t ) {
		$k = $t[1] ?? '';
		if ( '' === $k ) {
			$aus  .= $selbst[ $t[0] ] ?? $zahlen[ $t[0] ] ?? $t[0];
			$davor = isset( $selbst[ $t[0] ] ) ? 'v' : '';
			continue;
		}
		$zeichen = $t[2];
		$stark   = $davor === $k || ( '்' === $zeichen && ( $teile[ $i + 1 ][1] ?? '' ) === $k ); // doppelt: ப்ப
		$laut    = $stumm[ $k ] ?? '';
		if ( 'ச' === $k && $stark ) {
			$laut = $davor === $k ? 'ch' : ''; // ச்ச ist ein „ch“, nicht zwei
		} elseif ( 'ற' === $k && $stark ) {
			$laut = $davor === $k ? 'r' : 't'; // ற்ற klingt „tr“
		} elseif ( 'த' === $k && $stark ) {
			$laut = $davor === $k ? 'th' : ''; // முத்து: „muthu“
		} elseif ( is_array( $laut ) ) {
			$laut = $laut[ ! $stark && 'v' === $davor ? 1 : ( 'n' === $davor ? 2 : ( 'ற' === $k ? 1 : 0 ) ) ];
		}
		$aus  .= $laut . ( '' === $zeichen ? 'a' : ( $laute[ $zeichen ] ?? '' ) );
		$davor = '்' !== $zeichen ? 'v' : ( in_array( $k, array( 'ங', 'ஞ', 'ண', 'ந', 'ன', 'ம' ), true ) ? 'n' : $k );
	}
	return str_replace( 'thamizh', 'tamil', $aus );
}

/**
 * Nur während WordPress einen Beitrag oder Begriff speichert. Dauerhaft eingehängt träfe der Filter auch das
 * Nachschlagen, und vorhandene tamilische Adressen liefen ins Leere.
 *
 * @param mixed $wert Unverändert durchgereicht.
 * @return mixed
 */
function tamil_site_tamil_adresse_an( $wert ) {
	add_filter( 'sanitize_title', 'tamil_site_tamil_latein', 5 );
	return $wert;
}
add_filter( 'wp_insert_post_empty_content', 'tamil_site_tamil_adresse_an', 99 );
add_filter( 'pre_insert_term', 'tamil_site_tamil_adresse_an', 99 );

/**
 * @param mixed $wert Unverändert durchgereicht.
 * @return mixed
 */
function tamil_site_tamil_adresse_aus( $wert ) {
	remove_filter( 'sanitize_title', 'tamil_site_tamil_latein', 5 );
	return $wert;
}
add_filter( 'wp_insert_post_data', 'tamil_site_tamil_adresse_aus', 1 );
add_filter( 'wp_insert_term_data', 'tamil_site_tamil_adresse_aus', 1 );
