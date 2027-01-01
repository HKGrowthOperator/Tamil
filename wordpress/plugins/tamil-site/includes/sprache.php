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
