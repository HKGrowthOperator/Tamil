<?php
/**
 * Werkzeuge → Umzug und alte Adressen.
 *
 * Nimmt die Handgriffe aus docs/uebergabe/umzug-wordpress.md ab: Grundeinrichtung (Rubriken, Seiten, Permalinks),
 * Testinhalte entfernen, alte Adresse in Texten ersetzen, und eine Liste, was vor dem Start noch offen ist. Alles hat
 * einen eigenen Knopf; von selbst ändert sich nichts.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Rubriken der Website, Kurzname → Name (wie wordpress/docker/wp-helfer.php).
 */
const TAMIL_SITE_RUBRIKEN = array(
	'news'          => 'Nachrichten',
	'entertainment' => 'Entertainment',
	'events'        => 'Events',
	'community'     => 'Community',
	'kueche'        => 'Küche',
	'kino'          => 'Kino',
	'sport'         => 'Sport',
	'kultur'        => 'Kultur',
);

/**
 * Seiten, ohne die Adressen der Website leer laufen.
 */
const TAMIL_SITE_SEITEN = array(
	'events'  => 'Events',
	'kontakt' => 'Kontakt',
);

/**
 * Merkt sich frühere Adressen der Website, damit sie nach dem Umzug in Texten ersetzt werden können.
 */
function tamil_site_adresse_merken(): void {
	$jetzt = untrailingslashit( home_url() );
	$stand = get_option( 'tamil_site_adressen', array() );
	$stand = is_array( $stand ) ? $stand : array();
	if ( end( $stand ) === $jetzt ) {
		return;
	}
	$stand   = array_values( array_diff( $stand, array( $jetzt ) ) );
	$stand[] = $jetzt;
	update_option( 'tamil_site_adressen', array_slice( $stand, -5 ), true );
}
add_action( 'admin_init', 'tamil_site_adresse_merken' );

/**
 * Frühere Adressen (ohne die jetzige).
 *
 * @return string[]
 */
function tamil_site_fruehere_adressen(): array {
	return array_values( array_diff( array_map( 'strval', (array) get_option( 'tamil_site_adressen', array() ) ), array( untrailingslashit( home_url() ) ) ) );
}

/**
 * Grundeinrichtung: legt an, was fehlt, und ändert nichts Vorhandenes.
 *
 * @return string[] Was getan wurde.
 */
function tamil_site_einrichten(): array {
	$getan = array();
	foreach ( TAMIL_SITE_RUBRIKEN as $slug => $name ) {
		if ( ! get_term_by( 'slug', $slug, 'category' ) && ! is_wp_error( wp_insert_term( $name, 'category', array( 'slug' => $slug ) ) ) ) {
			/* translators: %s: Name */
			$getan[] = sprintf( __( 'Rubrik „%s“ angelegt', 'tamil-site' ), $name );
		}
	}
	$news     = get_term_by( 'slug', 'news', 'category' );
	$standard = get_term( (int) get_option( 'default_category' ), 'category' );
	if ( $news && $standard instanceof WP_Term && in_array( $standard->slug, array( 'uncategorized', 'allgemein', 'unkategorisiert' ), true ) ) {
		update_option( 'default_category', (int) $news->term_id );
		$getan[] = __( 'Standard-Rubrik auf „Nachrichten“ gestellt', 'tamil-site' );
	}
	foreach ( TAMIL_SITE_SEITEN as $slug => $titel ) {
		if ( get_page_by_path( $slug ) ) {
			continue;
		}
		$id = wp_insert_post(
			array(
				'post_type'   => 'page',
				'post_status' => 'publish',
				'post_name'   => $slug,
				'post_title'  => $titel,
			)
		);
		if ( $id ) {
			/* translators: %s: Name */
			$getan[] = sprintf( __( 'Seite „%s“ angelegt', 'tamil-site' ), $titel );
		}
	}
	if ( '/%postname%/' !== get_option( 'permalink_structure' ) && ! (int) wp_count_posts()->publish ) {
		// nur auf einer leeren Website: sonst änderten sich die Adressen vorhandener Beiträge
		tamil_site_permalinks_setzen();
		$getan[] = __( 'Adressen auf „Beitragsname“ gestellt', 'tamil-site' );
	}
	if ( '' === (string) get_option( 'timezone_string' ) && 0.0 === (float) get_option( 'gmt_offset' ) ) {
		update_option( 'timezone_string', 'Europe/Berlin' );
		$getan[] = __( 'Zeitzone auf Berlin gestellt', 'tamil-site' );
	}
	if ( 'F j, Y' === get_option( 'date_format' ) ) {
		update_option( 'date_format', 'j. F Y' );
		update_option( 'time_format', 'H:i' );
		$getan[] = __( 'Datum und Uhrzeit auf deutsche Schreibweise gestellt', 'tamil-site' );
	}
	return $getan;
}

function tamil_site_permalinks_setzen(): void {
	global $wp_rewrite;
	$wp_rewrite->set_permalink_structure( '/%postname%/' );
	flush_rewrite_rules();
}

/**
 * Beispiel-Einträge des Verzeichnisses (vom Testsystem angelegt und gekennzeichnet).
 *
 * @return int[]
 */
function tamil_site_beispiele(): array {
	return array_map(
		'intval',
		get_posts(
			array(
				'post_type'   => TAMIL_SITE_VZ_TYP,
				'post_status' => 'any',
				'numberposts' => -1,
				'fields'      => 'ids',
				'meta_key'    => '_tamil_vz_beispiel', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- nur auf dieser Verwaltungsseite
			)
		)
	);
}

/**
 * Adresse in einem Wert ersetzen, auch verschachtelt und in JSON-Schreibweise („https:\/\/…“). Objekte bleiben, wie sie
 * sind.
 *
 * @param mixed $wert Wert.
 * @return mixed
 */
function tamil_site_adresse_tauschen( $wert, string $alt, string $neu ) {
	if ( is_array( $wert ) ) {
		return array_map( static fn( $w ) => tamil_site_adresse_tauschen( $w, $alt, $neu ), $wert );
	}
	if ( ! is_string( $wert ) ) {
		return $wert;
	}
	$grenze = '(?![A-Za-z0-9.-]*[A-Za-z0-9])(?!:\d)'; // „https://tamil.de“ nicht in „https://tamil.de.example“ treffen
	foreach ( array( array( $alt, $neu ), array( str_replace( '/', '\/', $alt ), str_replace( '/', '\/', $neu ) ) ) as [ $a, $n ] ) {
		$wert = (string) preg_replace_callback( '~' . preg_quote( $a, '~' ) . $grenze . '~i', static fn() => $n, $wert );
	}
	return $wert;
}

/**
 * Alte Adresse in Beiträgen, Seiten, Feldern, Menüs und Einstellungen der Website ersetzen. guid bleibt (so will es
 * WordPress).
 *
 * @param bool $probe Nur zählen.
 * @return int Zahl der betroffenen Einträge.
 */
function tamil_site_adresse_ersetzen( string $alt, bool $probe = true ): int {
	global $wpdb;
	$alt = untrailingslashit( trim( $alt ) );
	$neu = untrailingslashit( home_url() );
	if ( ! preg_match( '#^https?://[^/\s]+#i', $alt ) || 0 === strcasecmp( $alt, $neu ) ) {
		return 0;
	}
	$zahl = 0;
	$like = '%' . $wpdb->esc_like( (string) preg_replace( '#^https?://#i', '', $alt ) ) . '%';
	// phpcs:disable WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- einmaliges Werkzeug
	foreach ( $wpdb->get_results( $wpdb->prepare( "SELECT ID, post_content, post_excerpt FROM {$wpdb->posts} WHERE post_type <> 'revision' AND ( post_content LIKE %s OR post_excerpt LIKE %s )", $like, $like ) ) as $zeile ) {
		$werte = array(
			'post_content' => tamil_site_adresse_tauschen( $zeile->post_content, $alt, $neu ),
			'post_excerpt' => tamil_site_adresse_tauschen( $zeile->post_excerpt, $alt, $neu ),
		);
		if ( $werte['post_content'] === $zeile->post_content && $werte['post_excerpt'] === $zeile->post_excerpt ) {
			continue;
		}
		++$zahl;
		if ( ! $probe ) {
			$wpdb->update( $wpdb->posts, $werte, array( 'ID' => (int) $zeile->ID ) );
			clean_post_cache( (int) $zeile->ID );
		}
	}
	// JSON-Schreibweise „host\/pfad“ enthält den Host ebenso; eine Adresse mit Unterordner steht dort maskiert.
	$like_json = '%' . $wpdb->esc_like( str_replace( '/', '\/', (string) preg_replace( '#^https?://#i', '', $alt ) ) ) . '%';
	foreach ( $wpdb->get_results( $wpdb->prepare( "SELECT meta_id, post_id, meta_value FROM {$wpdb->postmeta} WHERE meta_value LIKE %s OR meta_value LIKE %s", $like, $like_json ) ) as $zeile ) {
		$wert = maybe_unserialize( $zeile->meta_value );
		$wert = is_object( $wert ) ? $zeile->meta_value : maybe_serialize( tamil_site_adresse_tauschen( $wert, $alt, $neu ) );
		if ( $wert === $zeile->meta_value ) {
			continue;
		}
		++$zahl;
		if ( ! $probe ) {
			$wpdb->update( $wpdb->postmeta, array( 'meta_value' => $wert ), array( 'meta_id' => (int) $zeile->meta_id ) ); // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value -- Schreiben über den Schlüssel
			wp_cache_delete( (int) $zeile->post_id, 'post_meta' );
		}
	}
	// phpcs:enable
	foreach ( array( 'tamil_site_settings', 'tamil_site_seo', 'tamil_site_zustimmung', 'theme_mods_' . get_stylesheet(), 'widget_block', 'widget_custom_html', 'widget_text' ) as $name ) {
		$wert   = get_option( $name );
		$danach = false === $wert ? false : tamil_site_adresse_tauschen( $wert, $alt, $neu );
		if ( $danach !== $wert ) {
			++$zahl;
			if ( ! $probe ) {
				update_option( $name, $danach );
			}
		}
	}
	return $zahl;
}

/**
 * Adressen, die in Texten stehen und nach einem Testsystem aussehen, samt früheren Adressen dieser Website.
 *
 * @return array<string,int> Adresse → Zahl der Einträge.
 */
function tamil_site_umzug_adressen(): array {
	global $wpdb;
	$adressen = tamil_site_fruehere_adressen();
	// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- nur auf dieser Verwaltungsseite
	foreach ( $wpdb->get_col( "SELECT post_content FROM {$wpdb->posts} WHERE post_type <> 'revision' AND ( post_content LIKE '%.sslip.io%' OR post_content LIKE '%//localhost%' OR post_content LIKE '%//127.0.0.1%' ) LIMIT 500" ) as $text ) {
		preg_match_all( '#https?://(?:[a-z0-9.-]+\.sslip\.io|localhost|127\.0\.0\.1)(?::\d+)?#i', $text, $m );
		$adressen = array_merge( $adressen, $m[0] );
	}
	$liste = array();
	foreach ( array_unique( array_map( 'strtolower', $adressen ) ) as $adresse ) {
		$zahl = tamil_site_adresse_ersetzen( $adresse );
		if ( $zahl ) {
			$liste[ $adresse ] = $zahl;
		}
	}
	return $liste;
}

/**
 * Prüfung vor dem Start. „stand“: gut, offen (vor dem Start zu erledigen) oder hinweis.
 *
 * @return array<int,array{stand:string,text:string,url:string}>
 */
function tamil_site_umzug_pruefung(): array {
	$liste  = array();
	$melden = static function ( bool $gut, string $ja, string $nein, string $url = '', string $sonst = 'offen' ) use ( &$liste ): void {
		$liste[] = array(
			'stand' => $gut ? 'gut' : $sonst,
			'text'  => $gut ? $ja : $nein,
			'url'   => $gut ? '' : $url,
		);
	};
	$host   = (string) wp_parse_url( home_url(), PHP_URL_HOST );

	$melden( in_array( $host, array( 'tamil.de', 'www.tamil.de' ), true ), __( 'Die Website läuft unter tamil.de.', 'tamil-site' ), sprintf( /* translators: %s: Adresse */ __( 'Die Website läuft noch unter %s. In Coolify Domain und WP_URL_PUBLIC umstellen.', 'tamil-site' ), $host ) );
	$melden( str_starts_with( home_url(), 'https://' ), __( 'Verschlüsselte Adresse (https).', 'tamil-site' ), __( 'Die Adresse der Website beginnt nicht mit https.', 'tamil-site' ) );
	$melden( tamil_site_indexierbar(), __( 'Google darf die Website aufnehmen.', 'tamil-site' ), __( 'Google ist ausgesperrt (Testsystem). Beim Start WP_ENVIRONMENT_TYPE auf production stellen.', 'tamil-site' ) );
	$melden( (bool) get_option( 'blog_public' ), __( 'Einstellung „Suchmaschinen“ steht richtig.', 'tamil-site' ), __( 'Unter Einstellungen → Lesen ist „Suchmaschinen davon abhalten“ angehakt.', 'tamil-site' ), admin_url( 'options-reading.php' ) );
	$melden( '/%postname%/' === get_option( 'permalink_structure' ), __( 'Adressen der Beiträge haben die richtige Form.', 'tamil-site' ), __( 'Die Adressen der Beiträge stehen nicht auf „Beitragsname“.', 'tamil-site' ), admin_url( 'options-permalink.php' ) );
	$melden( tamil_site_sprachpaket(), __( 'Das deutsche Sprachpaket ist da.', 'tamil-site' ), __( 'Das deutsche Sprachpaket von WordPress fehlt. Besucher sehen trotzdem Deutsch, die Verwaltung ist englisch. Unter Einstellungen → Allgemein „Deutsch“ wählen und speichern.', 'tamil-site' ), admin_url( 'options-general.php' ) );

	$fehlend = array_filter( array_keys( TAMIL_SITE_RUBRIKEN ), static fn( string $s ): bool => ! get_term_by( 'slug', $s, 'category' ) );
	/* translators: %s: Liste */
	$melden( ! $fehlend, __( 'Alle acht Rubriken sind da.', 'tamil-site' ), sprintf( __( 'Es fehlen Rubriken: %s. „Fehlendes anlegen“ erledigt das.', 'tamil-site' ), implode( ', ', $fehlend ) ) );
	$fehlend = array_filter( array_keys( TAMIL_SITE_SEITEN ), static fn( string $s ): bool => 'publish' !== get_post_status( get_page_by_path( $s ) ?? 0 ) );
	/* translators: %s: Liste */
	$melden( ! $fehlend, __( 'Die Seiten Events und Kontakt sind da.', 'tamil-site' ), sprintf( __( 'Es fehlen Seiten: %s. „Fehlendes anlegen“ erledigt das.', 'tamil-site' ), implode( ', ', $fehlend ) ) );

	foreach ( array(
		'impressum'   => 'Impressum',
		'datenschutz' => 'Datenschutz',
	) as $slug => $name ) {
		$seite = get_page_by_path( $slug );
		if ( ! $seite && 'datenschutz' === $slug ) {
			$seite = get_post( (int) get_option( 'wp_page_for_privacy_policy' ) ) ?? get_page_by_path( 'datenschutzerklaerung' );
		}
		$gut = $seite && 'publish' === $seite->post_status && str_word_count( wp_strip_all_tags( $seite->post_content ) ) > 30;
		/* translators: %s: Seite */
		$melden( $gut, sprintf( __( '%s ist veröffentlicht.', 'tamil-site' ), $name ), sprintf( __( '%s fehlt, ist nicht veröffentlicht oder fast leer. Den Text liefert der Kunde.', 'tamil-site' ), $name ), $seite ? (string) get_edit_post_link( $seite->ID, 'raw' ) : admin_url( 'post-new.php?post_type=page' ) );
	}

	$liste[] = array(
		'stand' => 'hinweis',
		'text'  => __( 'Für den Datenschutz-Text: Was die Website speichert und wie lange, steht fertig im Leitfaden, Abschnitt „Tamil.de Website“.', 'tamil-site' ),
		'url'   => admin_url( 'options-privacy.php?tab=policyguide' ),
	);

	$vorlaeufig = array_filter(
		array(
			__( 'Formulare', 'tamil-site' )   => tamil_site_einsendung_einwilligung()['text'],
			__( 'Verzeichnis', 'tamil-site' ) => tamil_site_vz_einwilligung()['text'],
			__( 'Cookies und externe Inhalte', 'tamil-site' ) => tamil_site_zustimmung_texte()['text'],
		),
		static fn( string $t ): bool => str_contains( $t, 'Vorläufige Fassung' )
	);
	/* translators: %s: Liste */
	$melden( ! $vorlaeufig, __( 'Die Einwilligungstexte sind endgültig.', 'tamil-site' ), sprintf( __( 'Besucher lesen noch „Vorläufige Fassung“ in der Einwilligung: %s. Den Text liefert der Kunde.', 'tamil-site' ), implode( ', ', array_keys( $vorlaeufig ) ) ), array( __( 'Cookies und externe Inhalte', 'tamil-site' ) ) === array_keys( $vorlaeufig ) ? admin_url( 'options-general.php?page=tamil-site' ) : admin_url( 'tools.php?page=tamil-einsendungen' ) );

	$kontakt = array();
	foreach ( array(
		'telefon'  => __( 'Telefon', 'tamil-site' ),
		'whatsapp' => __( 'WhatsApp-Nummer', 'tamil-site' ),
		'email'    => __( 'E-Mail', 'tamil-site' ),
		'adresse'  => __( 'Anschrift', 'tamil-site' ),
	) as $feld => $name ) {
		$wert = (string) get_theme_mod( 'tamil_' . $feld, '' );
		if ( preg_match( '/beispiel|example/i', $wert ) || in_array( preg_replace( '/\D+/', '', $wert ), array( '491701234567', '4969123456' ), true ) ) {
			$kontakt[] = $name;
		}
	}
	/* translators: %s: Liste */
	$melden( ! $kontakt, __( 'Keine erfundenen Kontaktdaten.', 'tamil-site' ), sprintf( __( 'Im Customizer unter Tamil.de → Kontakt stehen noch Beispielangaben: %s.', 'tamil-site' ), implode( ', ', $kontakt ) ), admin_url( 'customize.php' ) );

	$beispiele = count( tamil_site_beispiele() );
	/* translators: %d: Anzahl */
	$melden( ! $beispiele, __( 'Keine Beispiel-Einträge im Verzeichnis.', 'tamil-site' ), sprintf( _n( '%d erfundener Beispiel-Eintrag steht noch im Verzeichnis.', '%d erfundene Beispiel-Einträge stehen noch im Verzeichnis.', $beispiele, 'tamil-site' ), $beispiele ) );
	$melden( '1' !== (string) get_theme_mod( 'tamil_startseiten_proben', '' ), __( 'Startseiten-Proben sind aus.', 'tamil-site' ), __( 'Die Startseiten-Proben zum Vergleichen sind noch an.', 'tamil-site' ) );

	$adressen = tamil_site_umzug_adressen();
	/* translators: %d: Anzahl */
	$melden( ! $adressen, __( 'In keinem Text steht eine alte Testadresse.', 'tamil-site' ), sprintf( _n( '%d Eintrag verweist noch auf eine frühere Adresse (unten ersetzen).', '%d Einträge verweisen noch auf eine frühere Adresse (unten ersetzen).', array_sum( $adressen ), 'tamil-site' ), array_sum( $adressen ) ) );

	$tabelle = tamil_site_redirects();
	$tot     = array_keys( array_filter( $tabelle, static fn( string $ziel ): bool => ! tamil_site_ziel_gibt_es( $ziel ) ) );
	/* translators: %d: Anzahl */
	$melden( $tabelle && ! $tot, sprintf( _n( '%d Weiterleitung alter Adressen, Ziel erreichbar.', '%d Weiterleitungen alter Adressen, alle Ziele erreichbar.', count( $tabelle ), 'tamil-site' ), count( $tabelle ) ), $tabelle ? sprintf( /* translators: 1: Anzahl, 2: Beispiele */ __( '%1$d Weiterleitungen führen ins Leere, zum Beispiel %2$s.', 'tamil-site' ), count( $tot ), implode( ', ', array_slice( $tot, 0, 5 ) ) ) : __( 'Es sind noch keine Weiterleitungen alter Adressen eingetragen.', 'tamil-site' ), admin_url( 'options-general.php?page=tamil-site' ) );

	$melden( wp_image_editor_supports( array( 'mime_type' => 'image/webp' ) ), __( 'Der Server kann kleine WebP-Bilder erzeugen.', 'tamil-site' ), __( 'Der Server kann kein WebP: Bilder laden langsamer als nötig.', 'tamil-site' ), '', 'hinweis' );
	return $liste;
}

/* ---- Seite in der Verwaltung ------------------------------------------------------------- */

function tamil_site_umzug_menue(): void {
	add_management_page( __( 'Umzug und alte Adressen', 'tamil-site' ), __( 'Umzug und alte Adressen', 'tamil-site' ), 'manage_options', 'tamil-umzug', 'tamil_site_umzug_seite' );
}
add_action( 'admin_menu', 'tamil_site_umzug_menue' );

function tamil_site_umzug_url(): string {
	return admin_url( 'tools.php?page=tamil-umzug' );
}

/**
 * Knöpfe der Seite. Das Ergebnis steht nach dem Zurückkehren oben auf der Seite.
 */
function tamil_site_umzug_ausfuehren(): void {
	check_admin_referer( 'tamil_site_umzug' );
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( esc_html__( 'Dafür fehlt die Berechtigung.', 'tamil-site' ), '', array( 'response' => 403 ) );
	}
	$fehler = false;
	$text   = '';
	switch ( sanitize_key( $_POST['schritt'] ?? '' ) ) {
		case 'einrichten':
			$getan = tamil_site_einrichten();
			$text  = $getan ? implode( '. ', $getan ) . '.' : __( 'Es war schon alles da.', 'tamil-site' );
			break;
		case 'testinhalte':
			$ids = tamil_site_beispiele();
			foreach ( $ids as $id ) {
				wp_delete_post( $id, true );
			}
			remove_theme_mod( 'tamil_startseiten_proben' );
			/* translators: %d: Anzahl */
			$text = sprintf( __( '%d Beispiel-Einträge entfernt, Startseiten-Proben aus.', 'tamil-site' ), count( $ids ) );
			break;
		case 'sicherung':
			$fehler = '' === tamil_site_sicherung_erstellen();
			$text   = $fehler ? __( 'Die Sicherung ist fehlgeschlagen. Ist noch Platz auf dem Server?', 'tamil-site' ) : __( 'Sicherung angelegt.', 'tamil-site' );
			break;
		case 'adresse':
			// Erst sichern, dann in allen Texten ersetzen; ohne Kopie nicht anfangen
			if ( '' !== tamil_site_sicherung_quelle() && '' === tamil_site_sicherung_erstellen() ) {
				$fehler = true;
				$text   = __( 'Nichts ersetzt: Die Sicherung davor ist fehlgeschlagen. Ist noch Platz auf dem Server?', 'tamil-site' );
				break;
			}
			$zahl = tamil_site_adresse_ersetzen( esc_url_raw( wp_unslash( $_POST['adresse'] ?? '' ) ), false );
			/* translators: %d: Anzahl */
			$text = sprintf( __( 'Adresse in %d Einträgen ersetzt.', 'tamil-site' ), $zahl );
			break;
		case 'weiterleiten':
			$alt    = tamil_site_normalize_path( (string) wp_unslash( $_POST['alt'] ?? '' ) ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput.InputNotSanitized -- nur der Pfad; sanitize_text_field() entfernte %-Zeichen
			$text   = tamil_site_weiterleitung_ergaenzen( $alt, esc_url_raw( wp_unslash( $_POST['neu'] ?? '' ) ) );
			$fehler = '' !== $text;
			/* translators: %s: Pfad */
			$text = $fehler ? $text : sprintf( __( '%s wird jetzt weitergeleitet.', 'tamil-site' ), $alt );
			break;
		case 'links':
			tamil_site_links_pruefen();
			$zahl = count( tamil_site_links_offen() );
			/* translators: %d: Anzahl */
			$text = $zahl ? sprintf( _n( 'Geprüft: %d Link oder Bild braucht eine Korrektur.', 'Geprüft: %d Links oder Bilder brauchen eine Korrektur.', $zahl, 'tamil-site' ), $zahl ) : __( 'Geprüft: alles in Ordnung.', 'tamil-site' );
			break;
		case 'bilder':
			$zahl   = tamil_site_fremdbilder_holen( absint( $_POST['beitrag'] ?? 0 ) );
			$fehler = $zahl['nicht'] > 0;
			/* translators: %d: Anzahl */
			$text = sprintf( _n( '%d Bild in die Mediathek geholt.', '%d Bilder in die Mediathek geholt.', $zahl['geholt'], 'tamil-site' ), $zahl['geholt'] );
			/* translators: %d: Anzahl */
			$text .= $fehler ? ' ' . sprintf( _n( '%d ließ sich nicht laden und blieb im Text, wie es war.', '%d ließen sich nicht laden und blieben im Text, wie sie waren.', $zahl['nicht'], 'tamil-site' ), $zahl['nicht'] ) : '';
			break;
		case 'vergessen':
			tamil_site_tote_vergessen( tamil_site_normalize_path( (string) wp_unslash( $_POST['alt'] ?? '' ) ) ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput.InputNotSanitized -- Schlüssel einer vorhandenen Liste
			$text = __( 'Adresse aus der Liste entfernt.', 'tamil-site' );
	}
	set_transient( 'tamil_site_umzug_meldung_' . get_current_user_id(), array( $fehler, $text ), MINUTE_IN_SECONDS );
	wp_safe_redirect( tamil_site_umzug_url() );
	exit;
}
add_action( 'admin_post_tamil_site_umzug', 'tamil_site_umzug_ausfuehren' );

/**
 * Anfang eines Formulars mit genau einem Schritt.
 */
function tamil_site_umzug_formular( string $schritt, string $stil = '' ): void {
	echo '<form method="post" action="' . esc_url( admin_url( 'admin-post.php' ) ) . '" style="' . esc_attr( $stil ) . '"><input type="hidden" name="action" value="tamil_site_umzug"><input type="hidden" name="schritt" value="' . esc_attr( $schritt ) . '">';
	wp_nonce_field( 'tamil_site_umzug' );
}

function tamil_site_umzug_seite(): void {
	$meldung = get_transient( 'tamil_site_umzug_meldung_' . get_current_user_id() );
	delete_transient( 'tamil_site_umzug_meldung_' . get_current_user_id() );
	$pruefung = tamil_site_umzug_pruefung();
	$offen    = count( wp_list_filter( $pruefung, array( 'stand' => 'offen' ) ) );
	$zeichen  = array(
		'gut'     => array( 'yes-alt', '#00843b', __( 'Erledigt', 'tamil-site' ) ),
		'offen'   => array( 'warning', '#b32d2e', __( 'Offen', 'tamil-site' ) ),
		'hinweis' => array( 'info', '#996800', __( 'Hinweis', 'tamil-site' ) ),
	);
	?>
	<div class="wrap">
		<h1><?php esc_html_e( 'Umzug und alte Adressen', 'tamil-site' ); ?></h1>
		<?php if ( is_array( $meldung ) ) : ?>
			<div class="notice notice-<?php echo $meldung[0] ? 'error' : 'success'; ?>"><p><?php echo esc_html( $meldung[1] ); ?></p></div>
		<?php endif; ?>

		<h2><?php esc_html_e( 'Bereit für den Start?', 'tamil-site' ); ?></h2>
		<p>
			<?php
			/* translators: %d: Anzahl */
			echo esc_html( $offen ? sprintf( _n( '%d Punkt ist noch offen.', '%d Punkte sind noch offen.', $offen, 'tamil-site' ), $offen ) : __( 'Alles erledigt.', 'tamil-site' ) );
			?>
		</p>
		<ul>
			<?php foreach ( $pruefung as $p ) : ?>
				<?php [ $icon, $farbe, $wort ] = $zeichen[ $p['stand'] ]; ?>
				<li><span class="dashicons dashicons-<?php echo esc_attr( $icon ); ?>" style="color:<?php echo esc_attr( $farbe ); ?>" aria-hidden="true"></span> <span class="screen-reader-text"><?php echo esc_html( $wort ); ?>:</span>
					<?php echo esc_html( $p['text'] ); ?>
					<?php if ( '' !== $p['url'] ) : ?>
						<a href="<?php echo esc_url( $p['url'] ); ?>"><?php esc_html_e( 'Öffnen', 'tamil-site' ); ?></a>
					<?php endif; ?>
				</li>
			<?php endforeach; ?>
		</ul>
		<div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center">
			<?php tamil_site_umzug_formular( 'einrichten' ); ?>
				<button class="button button-primary"><?php esc_html_e( 'Fehlendes anlegen', 'tamil-site' ); ?></button>
			</form>
			<?php if ( tamil_site_beispiele() || '1' === (string) get_theme_mod( 'tamil_startseiten_proben', '' ) ) : ?>
				<?php tamil_site_umzug_formular( 'testinhalte' ); ?>
					<button class="button" onclick="return confirm( <?php echo esc_attr( (string) wp_json_encode( __( 'Beispiel-Einträge endgültig löschen und Startseiten-Proben ausschalten?', 'tamil-site' ) ) ); ?> )"><?php esc_html_e( 'Testinhalte entfernen', 'tamil-site' ); ?></button>
				</form>
			<?php endif; ?>
		</div>
		<p class="description"><?php esc_html_e( '„Fehlendes anlegen“ ergänzt Rubriken, Seiten und Grundeinstellungen. Vorhandenes bleibt, wie es ist.', 'tamil-site' ); ?></p>

		<?php tamil_site_sicherung_abschnitt(); ?>

		<h2><?php esc_html_e( 'Frühere Adresse in Texten ersetzen', 'tamil-site' ); ?></h2>
		<?php $adressen = tamil_site_umzug_adressen(); ?>
		<?php if ( ! $adressen ) : ?>
			<p><?php esc_html_e( 'Nichts zu ersetzen.', 'tamil-site' ); ?></p>
		<?php endif; ?>
		<?php foreach ( $adressen as $adresse => $zahl ) : ?>
			<?php tamil_site_umzug_formular( 'adresse', 'margin:8px 0' ); ?>
				<input type="hidden" name="adresse" value="<?php echo esc_attr( $adresse ); ?>">
				<?php /* translators: 1: alte Adresse, 2: Anzahl, 3: neue Adresse */ ?>
				<?php echo esc_html( sprintf( _n( '%1$s steht in %2$d Eintrag. Neu: %3$s', '%1$s steht in %2$d Einträgen. Neu: %3$s', $zahl, 'tamil-site' ), $adresse, $zahl, untrailingslashit( home_url() ) ) ); ?>
				<button class="button" onclick="return confirm( <?php echo esc_attr( (string) wp_json_encode( '' !== tamil_site_sicherung_quelle() ? __( 'Adresse in allen Texten ersetzen? Vorher wird die Datenbank gesichert.', 'tamil-site' ) : __( 'Adresse in allen Texten ersetzen? Vorher eine Sicherung der Datenbank anlegen.', 'tamil-site' ) ) ); ?> )"><?php esc_html_e( 'Ersetzen', 'tamil-site' ); ?></button>
			</form>
		<?php endforeach; ?>

		<?php tamil_site_links_abschnitt(); ?>

		<h2><?php esc_html_e( 'Aufgerufene Adressen, die es nicht gibt', 'tamil-site' ); ?></h2>
		<p><?php esc_html_e( 'Hierhin kamen Besucher oder Google und fanden nichts. Mit einem Ziel wird daraus eine dauerhafte Weiterleitung. Gespeichert werden nur Adresse, Anzahl und Tag.', 'tamil-site' ); ?></p>
		<?php
		$tote = tamil_site_tote_adressen();
		uasort( $tote, static fn( $a, $b ) => $b <=> $a );
		?>
		<?php if ( ! $tote ) : ?>
			<p><strong><?php esc_html_e( 'Bisher keine.', 'tamil-site' ); ?></strong></p>
		<?php else : ?>
			<table class="widefat striped">
				<thead><tr><th scope="col"><?php esc_html_e( 'Adresse', 'tamil-site' ); ?></th><th scope="col"><?php esc_html_e( 'Aufrufe', 'tamil-site' ); ?></th><th scope="col"><?php esc_html_e( 'Zuletzt', 'tamil-site' ); ?></th><th scope="col"><?php esc_html_e( 'Weiterleiten auf', 'tamil-site' ); ?></th><th scope="col"><span class="screen-reader-text"><?php esc_html_e( 'Aktionen', 'tamil-site' ); ?></span></th></tr></thead>
				<tbody>
				<?php foreach ( array_slice( $tote, 0, 50, true ) as $pfad => [ $zahl, $tag ] ) : ?>
					<tr>
						<td><code><?php echo esc_html( rawurldecode( $pfad ) ); ?></code></td>
						<td><?php echo esc_html( (string) $zahl ); ?></td>
						<td><?php echo esc_html( wp_date( 'd.m.Y', (int) strtotime( $tag . ' 12:00' ) ) ); ?></td>
						<td>
							<?php tamil_site_umzug_formular( 'weiterleiten', 'display:flex;gap:6px' ); ?>
								<input type="hidden" name="alt" value="<?php echo esc_attr( $pfad ); ?>">
								<input type="text" name="neu" class="regular-text" required placeholder="/…/" aria-label="<?php esc_attr_e( 'Ziel', 'tamil-site' ); ?>" value="<?php echo esc_attr( tamil_site_tote_vorschlag( $pfad ) ); ?>">
								<button class="button"><?php esc_html_e( 'Weiterleiten', 'tamil-site' ); ?></button>
							</form>
						</td>
						<td>
							<?php tamil_site_umzug_formular( 'vergessen' ); ?>
								<input type="hidden" name="alt" value="<?php echo esc_attr( $pfad ); ?>">
								<button class="button-link"><?php esc_html_e( 'Entfernen', 'tamil-site' ); ?></button>
							</form>
						</td>
					</tr>
				<?php endforeach; ?>
				</tbody>
			</table>
		<?php endif; ?>
	</div>
	<?php
}

/**
 * Hinweise in der Übersicht „Was ansteht“: tote Adressen mit mehreren Aufrufen, frühere Adresse in Texten.
 *
 * @param array<int,array{text:string,url:string}> $punkte Punkte.
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_umzug_uebersicht( $punkte ): array {
	$punkte = (array) $punkte;
	if ( ! current_user_can( 'manage_options' ) ) {
		return $punkte;
	}
	$tote = count( array_filter( tamil_site_tote_adressen(), static fn( $e ): bool => (int) $e[0] >= 3 ) );
	if ( $tote ) {
		$punkte[] = array(
			/* translators: %d: Anzahl */
			'text' => sprintf( _n( '%d alte Adresse wird mehrfach aufgerufen und führt ins Leere', '%d alte Adressen werden mehrfach aufgerufen und führen ins Leere', $tote, 'tamil-site' ), $tote ),
			'url'  => tamil_site_umzug_url(),
		);
	}
	foreach ( tamil_site_fruehere_adressen() as $alt ) {
		if ( tamil_site_adresse_ersetzen( $alt ) ) {
			$punkte[] = array(
				/* translators: %s: Adresse */
				'text' => sprintf( __( 'In Texten steht noch die frühere Adresse %s', 'tamil-site' ), $alt ),
				'url'  => tamil_site_umzug_url(),
			);
			break;
		}
	}
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_site_umzug_uebersicht' );
