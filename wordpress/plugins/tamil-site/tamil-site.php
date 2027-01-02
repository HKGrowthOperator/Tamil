<?php
/**
 * Plugin Name:       Tamil.de Website
 * Plugin URI:        https://github.com/HKGrowthOperator/Tamil
 * Description:       Website-Funktionen für Tamil.de, unabhängig vom Theme und vom News-Radar: Event- und Kinofelder mit Eingabemaske, Werbeplätze (Advanced Ads, Banner-HTML, Eigenanzeigen) und 301-Weiterleitungen für den Relaunch.
 * Version:           1.5.0
 * Requires at least: 6.6
 * Requires PHP:      8.1
 * Author:            HK Growth Operator
 * License:           MIT
 * Text Domain:       tamil-site
 */

defined( 'ABSPATH' ) || exit;

define( 'TAMIL_SITE_VERSION', '1.5.0' );
define( 'TAMIL_SITE_DIR', plugin_dir_path( __FILE__ ) );
define( 'TAMIL_SITE_URL', plugin_dir_url( __FILE__ ) );

require_once TAMIL_SITE_DIR . 'includes/seitenspeicher.php'; // zuerst: fertige Seiten ausliefern
require_once TAMIL_SITE_DIR . 'includes/sprache.php';
require_once TAMIL_SITE_DIR . 'includes/upgrade.php';
require_once TAMIL_SITE_DIR . 'includes/funktionen.php';
require_once TAMIL_SITE_DIR . 'includes/meta.php';
require_once TAMIL_SITE_DIR . 'includes/metabox.php';
require_once TAMIL_SITE_DIR . 'includes/queries.php';
require_once TAMIL_SITE_DIR . 'includes/suche.php';
require_once TAMIL_SITE_DIR . 'includes/ads.php';
require_once TAMIL_SITE_DIR . 'includes/redirects.php';
require_once TAMIL_SITE_DIR . 'includes/seo.php';
require_once TAMIL_SITE_DIR . 'includes/rezept.php';
require_once TAMIL_SITE_DIR . 'includes/autoren.php';
require_once TAMIL_SITE_DIR . 'includes/indexierung.php';
require_once TAMIL_SITE_DIR . 'includes/dateien.php';
require_once TAMIL_SITE_DIR . 'includes/aktualisiert.php';
require_once TAMIL_SITE_DIR . 'includes/termin-erkennen.php';
require_once TAMIL_SITE_DIR . 'includes/redaktion.php';
require_once TAMIL_SITE_DIR . 'includes/feste.php';
require_once TAMIL_SITE_DIR . 'includes/bildausschnitt.php';
require_once TAMIL_SITE_DIR . 'includes/medien.php';
require_once TAMIL_SITE_DIR . 'includes/vorschau-link.php';
require_once TAMIL_SITE_DIR . 'includes/kinoliste.php';
require_once TAMIL_SITE_DIR . 'includes/schlagwoerter.php';
require_once TAMIL_SITE_DIR . 'includes/verweise.php';
require_once TAMIL_SITE_DIR . 'includes/weitersagen.php';
require_once TAMIL_SITE_DIR . 'includes/wochenueberblick.php';
require_once TAMIL_SITE_DIR . 'includes/kalender.php';
require_once TAMIL_SITE_DIR . 'includes/startseite.php';
require_once TAMIL_SITE_DIR . 'includes/leistung.php';
require_once TAMIL_SITE_DIR . 'includes/consent.php';
require_once TAMIL_SITE_DIR . 'includes/instagram.php';
require_once TAMIL_SITE_DIR . 'includes/einsendungen.php';
require_once TAMIL_SITE_DIR . 'includes/einsendungen-formular.php';
require_once TAMIL_SITE_DIR . 'includes/einsendungen-admin.php';
require_once TAMIL_SITE_DIR . 'includes/admin.php';
require_once TAMIL_SITE_DIR . 'includes/werbung.php';
require_once TAMIL_SITE_DIR . 'includes/werbung-stripe.php';
require_once TAMIL_SITE_DIR . 'includes/werbung-zaehlung.php';
require_once TAMIL_SITE_DIR . 'includes/lesezahlen.php';
require_once TAMIL_SITE_DIR . 'includes/werbung-seiten.php';
require_once TAMIL_SITE_DIR . 'includes/werbung-admin.php';
require_once TAMIL_SITE_DIR . 'includes/verzeichnis.php';
require_once TAMIL_SITE_DIR . 'includes/verzeichnis-formular.php';
require_once TAMIL_SITE_DIR . 'includes/verzeichnis-ansicht.php';
require_once TAMIL_SITE_DIR . 'includes/verzeichnis-admin.php';
require_once TAMIL_SITE_DIR . 'includes/alte-adressen.php';
require_once TAMIL_SITE_DIR . 'includes/kurzadressen.php';
require_once TAMIL_SITE_DIR . 'includes/umzug.php';
require_once TAMIL_SITE_DIR . 'includes/titel.php';
require_once TAMIL_SITE_DIR . 'includes/verfasser.php';
require_once TAMIL_SITE_DIR . 'includes/altbestand.php';
require_once TAMIL_SITE_DIR . 'includes/kritik.php';
require_once TAMIL_SITE_DIR . 'includes/zeitausloeser.php';
require_once TAMIL_SITE_DIR . 'includes/sicherung.php';
require_once TAMIL_SITE_DIR . 'includes/linkpruefung.php';
require_once TAMIL_SITE_DIR . 'includes/sicherheit.php';
require_once TAMIL_SITE_DIR . 'includes/datenschutz.php';
require_once TAMIL_SITE_DIR . 'includes/anleitung.php';

/**
 * Aktivieren und Deaktivieren: Umschreibregeln nicht sofort neu erzeugen. Beim Aktivieren lief init noch ohne das
 * Plugin (das Verzeichnis fehlte in den Regeln), beim Deaktivieren ist es noch registriert (alte Regeln blieben).
 * Gelöschte Regeln erzeugt WordPress beim nächsten Aufruf neu, und zwar erst nach wp_loaded, wenn alle Beitragstypen
 * registriert sind.
 */
function tamil_site_regeln_erneuern(): void {
	delete_option( 'rewrite_rules' );
}
register_activation_hook( __FILE__, 'tamil_site_regeln_erneuern' );
register_deactivation_hook( __FILE__, 'tamil_site_regeln_erneuern' );

/**
 * init (früh, Priorität 5): Meta registrieren, bevor andere Plugins dieselben Schlüssel anfassen.
 */
function tamil_site_init(): void {
	load_plugin_textdomain( 'tamil-site', false, dirname( plugin_basename( __FILE__ ) ) . '/languages' );
	tamil_site_register_meta();
	add_shortcode( 'tamil_anzeige', 'tamil_site_shortcode_anzeige' );
}
add_action( 'init', 'tamil_site_init', 5 );
