<?php
/**
 * Instagram-Bibliothek (Luis, 25.12.2026): Reels und Beiträge des eigenen Kontos als Bibliothek unter /reels/.
 *
 * Abruf nur lesend über Metas offizielle Graph API (`GET /{ig-user-id}/media`, Recht `instagram_basic`), alle fünf
 * Minuten per WP-Cron; einmal am Tag Abgleich über alle Seiten, der auf Instagram Gelöschtes auch hier entfernt.
 * Zugang nur aus der Umgebung bzw. wp-config.php (META_IG_USER_ID, META_ZUGANG, META_GRAPH_VERSION; dieselben Namen
 * wie im News-Radar). Der Token steht nur im Kopf des Aufrufs, nie in Adresse, Datenbank, Meldung oder Protokoll.
 *
 * Gespeichert wird je Beitrag ein Eintrag (Typ tamil_ig) mit Text, Datum, Link und einem eigenen Vorschaubild (Metas
 * Bildadressen laufen ab). Videos bleiben bei Instagram und laden erst nach einem Klick über die offizielle Einbettung.
 * Hängt am Funktionsschalter „instagram“: Aus heißt kein Abruf und keine Ausgabe.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_IG_TYP      = 'tamil_ig';
const TAMIL_SITE_IG_JE_SEITE = 50;
const TAMIL_SITE_IG_SEITEN   = 100; // Obergrenze je Lauf: 5000 Beiträge
const TAMIL_SITE_IG_SEKUNDEN = 40;  // Zeitbudget je Lauf; der nächste Lauf macht weiter

/**
 * Wert aus wp-config.php (Konstante) oder Umgebung.
 */
function tamil_site_ig_wert( string $name ): string {
	if ( defined( $name ) ) {
		return trim( (string) constant( $name ) );
	}
	$wert = getenv( $name );
	return false === $wert ? '' : trim( (string) $wert );
}

/**
 * Ist der Zugang vollständig (Konto-Nummer und Token)?
 */
function tamil_site_ig_bereit(): bool {
	return 1 === preg_match( '/^\d+$/', tamil_site_ig_wert( 'META_IG_USER_ID' ) ) && '' !== tamil_site_ig_wert( 'META_ZUGANG' );
}

/**
 * Inhaltstyp mit Archiv /reels/. Einzelseiten gibt es nicht (Umleitung auf das Archiv), Suche und Sitemap lassen ihn aus.
 */
function tamil_site_ig_typ(): void {
	$an = tamil_site_funktion_an( 'instagram' );
	register_post_type(
		TAMIL_SITE_IG_TYP,
		array(
			'labels'              => array(
				'name'          => __( 'Instagram', 'tamil-site' ),
				'singular_name' => __( 'Instagram-Beitrag', 'tamil-site' ),
			),
			'public'              => false,
			'publicly_queryable'  => $an,
			'exclude_from_search' => true,
			'show_ui'             => true,
			'show_in_rest'        => false,
			'menu_icon'           => 'dashicons-instagram',
			'supports'            => array( 'title', 'editor', 'thumbnail' ),
			'capabilities'        => array( 'create_posts' => 'do_not_allow' ),
			'map_meta_cap'        => true,
			'has_archive'         => $an ? 'reels' : false,
			'rewrite'             => $an ? array(
				'slug'       => 'reels',
				'with_front' => false,
				'feeds'      => false,
			) : false,
		)
	);
	// Schalter umgelegt: Umschreibregeln einmal neu erzeugen (WordPress baut gelöschte Regeln nach wp_loaded neu).
	$stand = $an ? 'an-1' : 'aus';
	if ( get_option( 'tamil_site_ig_regeln', 'aus' ) !== $stand ) {
		update_option( 'tamil_site_ig_regeln', $stand, true );
		delete_option( 'rewrite_rules' );
	}
}
add_action( 'init', 'tamil_site_ig_typ', 9 );

/**
 * Art eines Beitrags der API: „reel“ (alle Videos) oder „beitrag“ (Bild, Galerie).
 *
 * @param array<string,mixed> $m Eintrag der API.
 */
function tamil_site_ig_art( array $m ): string {
	return 'REELS' === ( $m['media_product_type'] ?? '' ) || 'VIDEO' === ( $m['media_type'] ?? '' ) ? 'reel' : 'beitrag';
}

/**
 * Titel aus dem Text: erste Zeile mit Wörtern, ohne Hashtags am Ende, an der Wortgrenze gekürzt.
 */
function tamil_site_ig_titel( string $text ): string {
	foreach ( (array) preg_split( '/\R/u', $text ) as $zeile ) {
		$zeile = trim( (string) preg_replace( '/(?:\s*#[\p{L}\p{M}\p{N}_]+)+\s*$/u', '', trim( (string) $zeile ) ) );
		if ( 1 !== preg_match( '/[\p{L}\p{N}]/u', $zeile ) ) {
			continue;
		}
		if ( mb_strlen( $zeile ) > 90 ) {
			$zeile = rtrim( (string) preg_replace( '/\s+\S*$/u', '', mb_substr( $zeile, 0, 90 ) ), ' ,;:–-' ) . ' …';
		}
		return $zeile;
	}
	return '';
}

/**
 * Adresse eines Instagram-Beitrags geprüft: nur https://www.instagram.com/{p|reel|tv}/{Kürzel}/, sonst leer.
 */
function tamil_site_ig_link( string $url ): string {
	return 1 === preg_match( '#^https://(?:www\.)?instagram\.com/(?:[A-Za-z0-9._]+/)?(p|reel|tv)/([A-Za-z0-9_-]+)/?(?:\?.*)?$#', $url, $t )
		? "https://www.instagram.com/{$t[1]}/{$t[2]}/"
		: '';
}

/**
 * Eine Seite der API lesen.
 *
 * @return array{daten:array<int,array<string,mixed>>,weiter:string}|WP_Error Fehlertext ohne Token und ohne Adresse.
 */
function tamil_site_ig_seite( string $nach = '' ) {
	$version = tamil_site_ig_wert( 'META_GRAPH_VERSION' );
	$version = 1 === preg_match( '/^v\d+\.\d+$/', $version ) ? $version : 'v23.0';
	$url     = add_query_arg(
		array_filter(
			array(
				'fields' => 'id,media_type,media_product_type,caption,permalink,timestamp,thumbnail_url,media_url',
				'limit'  => TAMIL_SITE_IG_JE_SEITE,
				'after'  => rawurlencode( $nach ),
			)
		),
		"https://graph.facebook.com/{$version}/" . tamil_site_ig_wert( 'META_IG_USER_ID' ) . '/media'
	);
	$antwort = wp_remote_get(
		$url,
		array(
			'timeout'     => 15,
			'redirection' => 0,
			'headers'     => array( 'Authorization' => 'Bearer ' . tamil_site_ig_wert( 'META_ZUGANG' ) ),
		)
	);
	if ( is_wp_error( $antwort ) ) {
		return new WP_Error( 'netz', __( 'Instagram ist gerade nicht erreichbar.', 'tamil-site' ) );
	}
	$status = (int) wp_remote_retrieve_response_code( $antwort );
	$json   = json_decode( wp_remote_retrieve_body( $antwort ), true );
	if ( 200 !== $status || ! is_array( $json ) || ! isset( $json['data'] ) || ! is_array( $json['data'] ) ) {
		$code = (int) ( is_array( $json ) ? ( $json['error']['code'] ?? 0 ) : 0 );
		if ( 190 === $code ) {
			return new WP_Error( 'zugang', __( 'Der Zugang ist ungültig oder abgelaufen (Code 190). META_ZUGANG erneuern.', 'tamil-site' ) );
		}
		/* translators: 1: HTTP-Status, 2: Fehlercode von Meta */
		return new WP_Error( 'antwort', sprintf( __( 'Meta hat die Anfrage abgelehnt (HTTP %1$d, Code %2$d).', 'tamil-site' ), $status, $code ) );
	}
	// Den Zeiger nehmen, nicht paging.next: Dort steht der Token in der Adresse.
	$weiter = isset( $json['paging']['next'] ) ? (string) ( $json['paging']['cursors']['after'] ?? '' ) : '';
	return array(
		'daten'  => array_values( array_filter( $json['data'], 'is_array' ) ),
		'weiter' => $weiter,
	);
}

/**
 * Vorhandener Eintrag zum Kürzel im Instagram-Link (0 = keiner). So übernimmt der Abruf von Hand eingetragene Beiträge,
 * deren Nummer in der API noch unbekannt ist. /p/ und /reel/ meinen denselben Beitrag; Groß und klein zählt.
 */
function tamil_site_ig_finden_link( string $link ): int {
	$kuerzel = basename( untrailingslashit( $link ) );
	foreach ( get_posts(
		array(
			'post_type'    => TAMIL_SITE_IG_TYP,
			'post_status'  => array( 'publish', 'draft', 'private', 'trash' ),
			'meta_key'     => '_tamil_ig_link', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- kleiner Bestand, nur im Cron
			'meta_value'   => '/' . $kuerzel . '/', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value -- kleiner Bestand, nur im Cron
			'meta_compare' => 'LIKE',
			'fields'       => 'ids',
			'numberposts'  => 5,
		)
	) as $id ) {
		if ( basename( untrailingslashit( (string) get_post_meta( $id, '_tamil_ig_link', true ) ) ) === $kuerzel ) {
			return (int) $id;
		}
	}
	return 0;
}

/**
 * Vorhandener Eintrag zu einer Instagram-Nummer (0 = keiner).
 */
function tamil_site_ig_finden( string $ig ): int {
	$ids = get_posts(
		array(
			'post_type'        => TAMIL_SITE_IG_TYP,
			'post_status'      => array( 'publish', 'draft', 'private', 'trash' ),
			'name'             => 'ig-' . $ig,
			'fields'           => 'ids',
			'numberposts'      => 1,
			'suppress_filters' => true,
		)
	);
	if ( $ids ) {
		return (int) $ids[0];
	}
	// Im Papierkorb hängt WordPress „__trashed“ an den Namen: über die Nummer suchen, damit Entferntes entfernt bleibt.
	$ids = get_posts(
		array(
			'post_type'   => TAMIL_SITE_IG_TYP,
			'post_status' => 'trash',
			'meta_key'    => '_tamil_ig_id', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- kleiner Bestand, nur im Cron
			'meta_value'  => $ig, // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value -- kleiner Bestand, nur im Cron
			'fields'      => 'ids',
			'numberposts' => 1,
		)
	);
	return $ids ? (int) $ids[0] : 0;
}

/**
 * Vorschaubild laden und am Eintrag ablegen. Nur Metas Bildserver, nur echte Bilder.
 */
function tamil_site_ig_bild( int $post_id, string $url, string $alt ): bool {
	$host = strtolower( (string) wp_parse_url( $url, PHP_URL_HOST ) );
	if ( 'https' !== wp_parse_url( $url, PHP_URL_SCHEME ) || 1 !== preg_match( '/(^|\.)(cdninstagram\.com|fbcdn\.net)$/', $host ) ) {
		return false;
	}
	$antwort = wp_safe_remote_get(
		$url,
		array(
			'timeout'             => 15,
			'redirection'         => 0,
			'limit_response_size' => 10 * MB_IN_BYTES,
		)
	);
	if ( is_wp_error( $antwort ) || 200 !== (int) wp_remote_retrieve_response_code( $antwort ) ) {
		return false;
	}
	return tamil_site_ig_bild_ablegen( $post_id, wp_remote_retrieve_body( $antwort ), $alt );
}

/**
 * Bilddaten prüfen (nur echte JPEG, PNG, WebP) und als Vorschaubild am Eintrag ablegen.
 */
function tamil_site_ig_bild_ablegen( int $post_id, string $inhalt, string $alt ): bool {
	$angaben = getimagesizefromstring( $inhalt );
	$endung  = array(
		'image/jpeg' => 'jpg',
		'image/png'  => 'png',
		'image/webp' => 'webp',
	)[ $angaben['mime'] ?? '' ] ?? '';
	if ( '' === $endung ) {
		return false;
	}
	$datei = wp_upload_bits( 'instagram-' . $post_id . '.' . $endung, null, $inhalt );
	if ( ! empty( $datei['error'] ) ) {
		return false;
	}
	require_once ABSPATH . 'wp-admin/includes/image.php';
	$bild = wp_insert_attachment(
		array(
			'post_mime_type' => $angaben['mime'],
			'post_title'     => 'Instagram ' . $post_id,
			'post_status'    => 'inherit',
		),
		$datei['file'],
		$post_id
	);
	if ( ! $bild ) {
		wp_delete_file( $datei['file'] );
		return false;
	}
	wp_update_attachment_metadata( $bild, wp_generate_attachment_metadata( $bild, $datei['file'] ) );
	update_post_meta( $bild, '_wp_attachment_image_alt', $alt );
	set_post_thumbnail( $post_id, $bild );
	return true;
}

/**
 * Einen Beitrag anlegen oder auffrischen. Von der Redaktion Entferntes (Papierkorb, Entwurf) bleibt, wie es ist.
 * Ohne Vorschaubild bleibt ein neuer Eintrag Entwurf („wartet auf Bild“) und wird beim nächsten Lauf nachgeholt.
 *
 * @param array<string,mixed> $m Eintrag der API.
 * @return string „neu“, „bekannt“ oder „ausgelassen“.
 */
function tamil_site_ig_speichern( array $m ): string {
	$ig   = (string) ( $m['id'] ?? '' );
	$link = tamil_site_ig_link( (string) ( $m['permalink'] ?? '' ) );
	$zeit = strtotime( (string) ( $m['timestamp'] ?? '' ) );
	if ( 1 !== preg_match( '/^\d+$/', $ig ) || '' === $link || ! $zeit ) {
		return 'ausgelassen';
	}
	$text  = sanitize_textarea_field( (string) ( $m['caption'] ?? '' ) );
	$art   = tamil_site_ig_art( $m );
	$titel = tamil_site_ig_titel( $text );
	$titel = '' !== $titel ? $titel : ( 'reel' === $art ? __( 'Reel auf Instagram', 'tamil-site' ) : __( 'Beitrag auf Instagram', 'tamil-site' ) );
	$id    = tamil_site_ig_finden( $ig );
	if ( ! $id ) {
		$id = tamil_site_ig_finden_link( $link );
		if ( $id ) {
			update_post_meta( $id, '_tamil_ig_id', $ig ); // von Hand eingetragen: ab jetzt führt ihn der Abruf
		}
	}
	$wartet = $id && '1' === get_post_meta( $id, '_tamil_ig_wartet', true );
	if ( $id && ! $wartet ) {
		$alt = get_post( $id );
		if ( 'publish' === $alt->post_status && $alt->post_content !== $text ) {
			wp_update_post(
				wp_slash(
					array(
						'ID'           => $id,
						'post_title'   => $titel,
						'post_content' => $text,
					)
				)
			);
		}
		return 'bekannt';
	}
	if ( ! $id ) {
		$id = wp_insert_post(
			wp_slash(
				array(
					'post_type'     => TAMIL_SITE_IG_TYP,
					'post_status'   => 'draft',
					'post_name'     => 'ig-' . $ig,
					'post_title'    => $titel,
					'post_content'  => $text,
					'post_date_gmt' => gmdate( 'Y-m-d H:i:s', $zeit ),
					'post_date'     => get_date_from_gmt( gmdate( 'Y-m-d H:i:s', $zeit ) ),
					'meta_input'    => array(
						'_tamil_ig_id'     => $ig,
						'_tamil_ig_art'    => $art,
						'_tamil_ig_link'   => $link,
						'_tamil_ig_wartet' => '1',
					),
				)
			)
		);
		if ( ! $id ) {
			return 'ausgelassen';
		}
	}
	$bild = (string) ( 'VIDEO' === ( $m['media_type'] ?? '' ) ? ( $m['thumbnail_url'] ?? '' ) : ( $m['media_url'] ?? '' ) );
	if ( ! tamil_site_ig_bild( $id, $bild, $titel ) ) {
		return 'ausgelassen';
	}
	delete_post_meta( $id, '_tamil_ig_wartet' );
	wp_publish_post( $id );
	return 'neu';
}

/**
 * Beitrag von Hand eintragen (solange der Zugang fehlt): Link, Text, Zeit und Vorschaubild liefert der Aufrufer.
 *
 * @return int Eintrag; 0, wenn der Link nicht stimmt, das Bild fehlt oder es den Beitrag schon gibt.
 */
function tamil_site_ig_von_hand( string $link, string $text, int $zeit, string $art, string $bild ): int {
	$link = tamil_site_ig_link( $link );
	if ( '' === $link || $zeit <= 0 || tamil_site_ig_finden_link( $link ) ) {
		return 0;
	}
	$text  = sanitize_textarea_field( $text );
	$titel = tamil_site_ig_titel( $text );
	$id    = (int) wp_insert_post(
		wp_slash(
			array(
				'post_type'     => TAMIL_SITE_IG_TYP,
				'post_status'   => 'draft',
				'post_name'     => 'ig-' . strtolower( basename( untrailingslashit( $link ) ) ),
				'post_title'    => '' !== $titel ? $titel : __( 'Beitrag auf Instagram', 'tamil-site' ),
				'post_content'  => $text,
				'post_date_gmt' => gmdate( 'Y-m-d H:i:s', $zeit ),
				'post_date'     => get_date_from_gmt( gmdate( 'Y-m-d H:i:s', $zeit ) ),
				'meta_input'    => array(
					'_tamil_ig_art'  => 'reel' === $art ? 'reel' : 'beitrag',
					'_tamil_ig_link' => $link,
				),
			)
		)
	);
	if ( ! $id || ! tamil_site_ig_bild_ablegen( $id, $bild, $titel ) ) {
		if ( $id ) {
			wp_delete_post( $id, true );
		}
		return 0;
	}
	wp_publish_post( $id );
	return $id;
}

/**
 * Eintrag samt Vorschaubild endgültig löschen.
 */
function tamil_site_ig_loeschen( int $id ): void {
	$bild = (int) get_post_thumbnail_id( $id );
	wp_delete_post( $id, true );
	if ( $bild ) {
		wp_delete_attachment( $bild, true );
	}
}

/**
 * Abruf. Kurz: hört auf, sobald eine Seite nichts Neues bringt. Vollständig (beim ersten Mal und einmal am Tag): liest
 * alle Seiten und löscht, was es auf Instagram nicht mehr gibt, aber nur, wenn alle Seiten fehlerfrei gelesen wurden und
 * das Konto nicht leer gemeldet wird. Bei einem Fehler bleibt der letzte Stand stehen.
 *
 * @return array{zeit:int,fehler:string,neu:int,geloescht:int,voll:bool}
 */
function tamil_site_ig_abrufen( bool $voll = false ): array {
	$stand = array(
		'zeit'      => time(),
		'fehler'    => '',
		'neu'       => 0,
		'geloescht' => 0,
		'voll'      => false,
	);
	if ( ! tamil_site_funktion_an( 'instagram' ) || ! tamil_site_ig_bereit() || get_transient( 'tamil_site_ig_laeuft' ) ) {
		return $stand;
	}
	set_transient( 'tamil_site_ig_laeuft', 1, 4 * MINUTE_IN_SECONDS );
	$letzter = (int) get_option( 'tamil_site_ig_voll', 0 );
	$voll    = $voll || $letzter < time() - DAY_IN_SECONDS;
	$ende    = microtime( true ) + TAMIL_SITE_IG_SEKUNDEN;
	$gesehen = array();
	$nach    = '';
	for ( $nr = 1; $nr <= TAMIL_SITE_IG_SEITEN; $nr++ ) {
		$seite = tamil_site_ig_seite( $nach );
		if ( is_wp_error( $seite ) ) {
			$stand['fehler'] = $seite->get_error_message();
			break;
		}
		$neues = false;
		foreach ( $seite['daten'] as $m ) {
			if ( microtime( true ) > $ende ) {
				break 2; // Zeitbudget: Bekanntes überspringt der nächste Lauf schnell und kommt weiter
			}
			$gesehen[] = (string) ( $m['id'] ?? '' );
			$ergebnis  = tamil_site_ig_speichern( $m );
			if ( 'neu' === $ergebnis ) {
				++$stand['neu'];
				$neues = true;
			}
		}
		if ( '' === $seite['weiter'] ) {
			$stand['voll'] = true;
			break;
		}
		if ( ! $voll && ! $neues ) {
			break;
		}
		$nach = $seite['weiter'];
	}
	if ( $stand['voll'] && $gesehen ) {
		foreach ( get_posts(
			array(
				'post_type'   => TAMIL_SITE_IG_TYP,
				'post_status' => array( 'publish', 'draft', 'private', 'trash' ),
				'numberposts' => -1,
				'fields'      => 'ids',
			)
		) as $id ) {
			if ( ! in_array( (string) get_post_meta( $id, '_tamil_ig_id', true ), $gesehen, true ) ) {
				tamil_site_ig_loeschen( (int) $id );
				++$stand['geloescht'];
			}
		}
		update_option( 'tamil_site_ig_voll', time(), false );
	}
	update_option( 'tamil_site_ig_stand', $stand, false );
	delete_transient( 'tamil_site_ig_laeuft' );
	return $stand;
}
add_action( 'tamil_site_ig_abrufen', 'tamil_site_ig_abrufen', 10, 0 );

/**
 * WP-Cron alle fünf Minuten, nur solange Schalter und Zugang da sind.
 *
 * @param array<string,array{interval:int,display:string}> $plaene Zeitpläne.
 * @return array<string,array{interval:int,display:string}>
 */
function tamil_site_ig_zeitplan( array $plaene ): array {
	$plaene['tamil_fuenf_minuten'] = array(
		'interval' => 5 * MINUTE_IN_SECONDS,
		'display'  => 'Alle fünf Minuten (Tamil.de)',
	);
	return $plaene;
}
add_filter( 'cron_schedules', 'tamil_site_ig_zeitplan' ); // phpcs:ignore WordPress.WP.CronInterval.CronSchedulesInterval -- neue Reels sollen nach wenigen Minuten stehen (Luis, 25.12.2026)

function tamil_site_ig_cron_planen(): void {
	$soll    = tamil_site_funktion_an( 'instagram' ) && tamil_site_ig_bereit();
	$geplant = wp_next_scheduled( 'tamil_site_ig_abrufen' );
	if ( $soll && ! $geplant ) {
		wp_schedule_event( time(), 'tamil_fuenf_minuten', 'tamil_site_ig_abrufen' );
	} elseif ( ! $soll && $geplant ) {
		wp_clear_scheduled_hook( 'tamil_site_ig_abrufen' );
	}
}
add_action( 'init', 'tamil_site_ig_cron_planen', 30 );

/**
 * Anzahl veröffentlichter Einträge je Art; ohne Schalter 0.
 *
 * @return array{reel:int,beitrag:int}
 */
function tamil_site_ig_anzahl(): array {
	static $zahl = null;
	if ( null === $zahl ) {
		$zahl = array(
			'reel'    => 0,
			'beitrag' => 0,
		);
		if ( tamil_site_funktion_an( 'instagram' ) ) {
			foreach ( array_keys( $zahl ) as $art ) {
				$zahl[ $art ] = count( tamil_site_ig_ids( $art, -1 ) );
			}
		}
	}
	return $zahl;
}

/**
 * Neueste Einträge einer Art („“ = alle).
 *
 * @return int[]
 */
function tamil_site_ig_ids( string $art, int $anzahl ): array {
	if ( ! tamil_site_funktion_an( 'instagram' ) ) {
		return array();
	}
	$q = array(
		'post_type'   => TAMIL_SITE_IG_TYP,
		'numberposts' => $anzahl,
		'fields'      => 'ids',
	);
	if ( '' !== $art ) {
		$q['meta_key']   = '_tamil_ig_art'; // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- kleiner Bestand
		$q['meta_value'] = $art; // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value -- kleiner Bestand
	}
	return array_map( 'intval', get_posts( $q ) );
}

/**
 * Gewählte Ansicht der Bibliothek: ?art=reels|beitraege|alle, Standard Reels; bei weniger als vier Reels alles,
 * sonst stünde die Seite fast leer.
 */
function tamil_site_ig_ansicht(): string {
	$art = isset( $_GET['art'] ) && is_string( $_GET['art'] ) ? sanitize_key( $_GET['art'] ) : ''; // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Filter der Ansicht
	if ( in_array( $art, array( 'reels', 'beitraege', 'alle' ), true ) ) {
		return $art;
	}
	return tamil_site_ig_anzahl()['reel'] >= 4 ? 'reels' : 'alle';
}

/**
 * Archiv: 24 je Seite, nach Art gefiltert.
 */
function tamil_site_ig_archiv( WP_Query $q ): void {
	if ( is_admin() || ! $q->is_main_query() || ! $q->is_post_type_archive( TAMIL_SITE_IG_TYP ) ) {
		return;
	}
	$q->set( 'posts_per_page', 24 );
	$art = array(
		'reels'     => 'reel',
		'beitraege' => 'beitrag',
	)[ tamil_site_ig_ansicht() ] ?? '';
	if ( '' !== $art ) {
		$q->set( 'meta_key', '_tamil_ig_art' );
		$q->set( 'meta_value', $art );
	}
}
add_action( 'pre_get_posts', 'tamil_site_ig_archiv' );

/**
 * Einzelseiten führen auf die Bibliothek; ohne Inhalte gibt es sie nicht (404 statt leerer Seite).
 */
function tamil_site_ig_weiche(): void {
	if ( is_singular( TAMIL_SITE_IG_TYP ) ) {
		wp_safe_redirect( (string) get_post_type_archive_link( TAMIL_SITE_IG_TYP ), 302 );
		exit;
	}
	if ( is_post_type_archive( TAMIL_SITE_IG_TYP ) && 0 === array_sum( tamil_site_ig_anzahl() ) ) {
		global $wp_query;
		$wp_query->set_404();
		status_header( 404 );
		nocache_headers();
	}
}
add_action( 'template_redirect', 'tamil_site_ig_weiche', 1 );

/**
 * Stand des Abrufs über der Liste in wp-admin (ohne Zugangsdaten).
 */
function tamil_site_ig_hinweis(): void {
	$schirm = get_current_screen();
	if ( ! $schirm || 'edit-' . TAMIL_SITE_IG_TYP !== $schirm->id ) {
		return;
	}
	$stand = (array) get_option( 'tamil_site_ig_stand', array() );
	$art   = 'info';
	if ( ! tamil_site_funktion_an( 'instagram' ) ) {
		$text = __( 'Die Instagram-Bibliothek ist ausgeschaltet (Einstellungen → Tamil.de Website → Funktionen).', 'tamil-site' );
	} elseif ( ! tamil_site_ig_bereit() ) {
		$art  = 'warning';
		$text = __( 'Der Zugang fehlt: META_IG_USER_ID und META_ZUGANG in Coolify bei „tamil-web“ setzen und neu ausliefern.', 'tamil-site' );
	} elseif ( ! $stand ) {
		$text = __( 'Der erste Abruf steht noch aus (alle fünf Minuten).', 'tamil-site' );
	} elseif ( '' !== (string) ( $stand['fehler'] ?? '' ) ) {
		$art  = 'error';
		$text = $stand['fehler'] . ' ' . __( 'Der letzte Stand bleibt auf der Website stehen.', 'tamil-site' );
	} else {
		/* translators: %s: Datum und Uhrzeit */
		$text = sprintf( __( 'Letzter Abruf: %s.', 'tamil-site' ), wp_date( 'd.m.Y, H:i', (int) $stand['zeit'] ) );
	}
	printf( '<div class="notice notice-%s"><p>%s</p></div>', esc_attr( $art ), esc_html( $text ) );
}
add_action( 'admin_notices', 'tamil_site_ig_hinweis' );

/**
 * „Was ansteht“: meldet, wenn der Abruf nicht mehr geht (Token abgelaufen) oder seit Stunden keiner lief. Sonst merkt es
 * erst, wer zufällig die Instagram-Liste öffnet.
 *
 * @param array<int,array{text:string,url:string}> $punkte Punkte.
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_ig_uebersicht( $punkte ): array {
	$punkte = (array) $punkte;
	$stand  = (array) get_option( 'tamil_site_ig_stand', array() );
	if ( ! $stand || ! tamil_site_funktion_an( 'instagram' ) || ! tamil_site_ig_bereit() ) {
		return $punkte;
	}
	$text = '';
	if ( '' !== (string) ( $stand['fehler'] ?? '' ) ) {
		/* translators: %s: Fehler */
		$text = sprintf( __( 'Instagram wird nicht mehr abgerufen: %s', 'tamil-site' ), $stand['fehler'] );
	} elseif ( (int) $stand['zeit'] < time() - 6 * HOUR_IN_SECONDS ) {
		/* translators: %s: Datum und Uhrzeit */
		$text = sprintf( __( 'Instagram: seit %s kein Abruf', 'tamil-site' ), wp_date( 'd.m.Y, H:i', (int) $stand['zeit'] ) );
	}
	if ( '' !== $text ) {
		$punkte[] = array(
			'text' => $text,
			'url'  => admin_url( 'edit.php?post_type=' . TAMIL_SITE_IG_TYP ),
		);
	}
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_site_ig_uebersicht' );
