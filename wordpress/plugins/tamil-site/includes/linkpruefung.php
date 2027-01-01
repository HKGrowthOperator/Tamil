<?php
/**
 * Tote Links und fehlende Bilder in den eigenen Texten finden, bevor es Leser oder Google tun. Geprüft wird nur, was auf
 * diese Website zeigt (auch über frühere Adressen und tamil.de); fremde Websites werden nicht angefragt. Bilder, die der
 * Browser der Leser von anderen Websites lädt, stehen ebenfalls auf der Liste. Läuft einmal
 * in der Woche von selbst und auf Knopfdruck unter Werkzeuge → „Umzug und alte Adressen“.
 *
 * @package tamil-site
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_LINKS_OPTION = 'tamil_site_linkpruefung';
const TAMIL_SITE_LINKS_MAX    = 200;

/**
 * Hosts, die diese Website meinen.
 *
 * @return string[]
 */
function tamil_site_links_hosts(): array {
	$hosts = array( 'tamil.de', 'www.tamil.de' );
	foreach ( array_merge( array( home_url() ), tamil_site_fruehere_adressen() ) as $adresse ) {
		$hosts[] = strtolower( (string) wp_parse_url( $adresse, PHP_URL_HOST ) );
	}
	return array_values( array_unique( array_filter( $hosts ) ) );
}

/**
 * Führt ein Verweis aus einem Text ins Leere? Fremde Ziele, Sprungmarken, E-Mail und Telefon gelten als gut.
 */
function tamil_site_link_tot( string $url ): bool {
	static $bekannt = array();
	$url            = trim( html_entity_decode( $url, ENT_QUOTES | ENT_HTML5 ) );
	$teile          = wp_parse_url( $url );
	if ( '' === $url || str_starts_with( $url, '#' ) || ! is_array( $teile ) || ! in_array( $teile['scheme'] ?? 'https', array( 'http', 'https' ), true ) ) {
		return false;
	}
	if ( isset( $teile['host'] ) && ! in_array( strtolower( $teile['host'] ), tamil_site_links_hosts(), true ) ) {
		return false;
	}
	$pfad = (string) ( $teile['path'] ?? '/' );
	if ( ! isset( $teile['host'] ) && ! str_starts_with( $pfad, '/' ) ) {
		return false; // „www.beispiel.de“ ohne https:// oder relativ zum Beitrag: nicht sicher zu deuten
	}
	if ( isset( $teile['query'] ) && '/' === $pfad ) {
		return preg_match( '/^(?:p|page_id)=(\d+)$/', $teile['query'], $m ) && 'publish' !== get_post_status( (int) $m[1] );
	}
	if ( ! isset( $bekannt[ $pfad ] ) ) {
		$bekannt[ $pfad ] = tamil_site_pfad_tot( $pfad );
	}
	return $bekannt[ $pfad ];
}

/**
 * Gibt es unter dem Pfad weder Datei noch Seite noch Weiterleitung?
 */
function tamil_site_pfad_tot( string $pfad ): bool {
	$stelle = strpos( $pfad, '/wp-content/' );
	if ( false !== $stelle ) {
		$datei = rawurldecode( substr( $pfad, $stelle + strlen( '/wp-content' ) ) );
		if ( 0 !== validate_file( $datei ) ) {
			return false;
		}
		$uploads = wp_get_upload_dir();
		$ordner  = str_starts_with( $datei, '/uploads/' ) ? $uploads['basedir'] . substr( $datei, strlen( '/uploads' ) ) : WP_CONTENT_DIR . $datei;
		return ! file_exists( $ordner );
	}
	if ( preg_match( '#^/(?:wp-|xmlrpc)#', $pfad ) ) {
		return false;
	}
	return ! tamil_site_ziel_gibt_es( $pfad ) && ! isset( tamil_site_redirects()[ tamil_site_normalize_path( $pfad ) ] );
}

/**
 * Tote Verweise und fehlende Bilder eines Textes.
 *
 * @return array<int,array{art:string,url:string}>
 */
function tamil_site_text_links( string $html ): array {
	$aus = array();
	if ( ! preg_match_all( '/<(a|img)\b[^>]*?\s(?:href|src)\s*=\s*(["\'])(.*?)\2/is', $html, $m, PREG_SET_ORDER ) ) {
		return $aus;
	}
	foreach ( $m as $t ) {
		$bild   = 'img' === strtolower( $t[1] );
		$quelle = $bild ? tamil_site_bildquelle( $t[3] ) : '';
		$art    = 'kaputt' === $quelle || tamil_site_link_tot( $t[3] ) ? ( $bild ? 'bild' : 'link' ) : ( '' !== $quelle ? 'fremdbild' : '' );
		if ( '' !== $art ) {
			$aus[ $t[3] ] = array(
				'art' => $art,
				'url' => html_entity_decode( $t[3], ENT_QUOTES | ENT_HTML5 ),
			);
		}
	}
	return array_values( $aus );
}

/**
 * Alle veröffentlichten Beiträge und Seiten prüfen und das Ergebnis merken.
 *
 * @return array{zeit:int,geprueft:int,funde:array<int,array{id:int,art:string,url:string}>}
 */
function tamil_site_links_pruefen(): array {
	$funde = array();
	$ids   = get_posts(
		array(
			'post_type'   => array( 'post', 'page' ),
			'post_status' => 'publish',
			'numberposts' => -1,
			'fields'      => 'ids',
		)
	);
	foreach ( array_chunk( $ids, 100 ) as $paket ) {
		_prime_post_caches( $paket, false, true );
		foreach ( $paket as $id ) {
			$liste = tamil_site_text_links( (string) get_post_field( 'post_content', $id ) );
			$bild  = (int) get_post_thumbnail_id( $id );
			$datei = $bild ? (string) get_attached_file( $bild ) : '';
			if ( $bild && ( '' === $datei || ! file_exists( $datei ) ) ) {
				$liste[] = array(
					'art' => 'beitragsbild',
					'url' => $datei ? wp_basename( $datei ) : '#' . $bild,
				);
			}
			foreach ( $liste as $fund ) {
				$funde[] = array( 'id' => (int) $id ) + $fund;
			}
		}
	}
	$ergebnis = array(
		'zeit'     => time(),
		'geprueft' => count( $ids ),
		'funde'    => array_slice( $funde, 0, TAMIL_SITE_LINKS_MAX ),
	);
	update_option( TAMIL_SITE_LINKS_OPTION, $ergebnis, false );
	return $ergebnis;
}
add_action( 'tamil_site_links_woche', 'tamil_site_links_pruefen' );

function tamil_site_links_planen(): void {
	if ( ! wp_next_scheduled( 'tamil_site_links_woche' ) ) {
		wp_schedule_event( time() + HOUR_IN_SECONDS, 'weekly', 'tamil_site_links_woche' );
	}
}
add_action( 'admin_init', 'tamil_site_links_planen' );

/**
 * Gemerkte Funde, ohne die inzwischen behobenen: Was im Text nicht mehr steht oder wieder erreichbar ist, fällt heraus.
 *
 * @return array<int,array{id:int,art:string,url:string}>
 */
function tamil_site_links_offen(): array {
	$ergebnis = get_option( TAMIL_SITE_LINKS_OPTION );
	return array_values(
		array_filter(
			is_array( $ergebnis ) ? $ergebnis['funde'] : array(),
			static function ( array $f ): bool {
				if ( 'publish' !== get_post_status( $f['id'] ) ) {
					return false;
				}
				if ( 'beitragsbild' === $f['art'] ) {
					$datei = (string) get_attached_file( (int) get_post_thumbnail_id( $f['id'] ) );
					return has_post_thumbnail( $f['id'] ) && ! file_exists( $datei );
				}
				return in_array( $f['url'], wp_list_pluck( tamil_site_text_links( (string) get_post_field( 'post_content', $f['id'] ) ), 'url' ), true );
			}
		)
	);
}

/**
 * Bilder, die ein Beitrag von anderen Websites lädt, in die eigene Mediathek holen und im Text austauschen. Danach
 * erfährt keine fremde Website mehr, wer den Artikel liest, und das Bild bleibt auch, wenn es dort verschwindet.
 * Woher es kam, steht am Bild (Feld _tamil_bild_herkunft). Was sich nicht laden lässt, bleibt unverändert.
 *
 * @return array{geholt:int,nicht:int}
 */
function tamil_site_fremdbilder_holen( int $post_id ): array {
	require_once ABSPATH . 'wp-admin/includes/file.php';
	require_once ABSPATH . 'wp-admin/includes/media.php';
	require_once ABSPATH . 'wp-admin/includes/image.php';
	$zahl   = array(
		'geholt' => 0,
		'nicht'  => 0,
	);
	$fertig = array();
	$html   = (string) get_post_field( 'post_content', $post_id, 'raw' );
	$neu    = (string) preg_replace_callback(
		'/<img\b[^>]*>/i',
		static function ( array $m ) use ( $post_id, &$zahl, &$fertig ): string {
			if ( ! preg_match( '/\ssrc\s*=\s*(["\'])(.*?)\1/is', $m[0], $q ) || in_array( tamil_site_bildquelle( $q[2] ), array( '', 'kaputt' ), true ) ) {
				return $m[0];
			}
			$url = html_entity_decode( $q[2], ENT_QUOTES | ENT_HTML5 );
			$url = str_starts_with( $url, '//' ) ? 'https:' . $url : $url;
			if ( ! isset( $fertig[ $url ] ) ) {
				$fertig[ $url ] = tamil_site_bild_holen( $url, $post_id );
				++$zahl[ $fertig[ $url ] ? 'geholt' : 'nicht' ];
			}
			$eigen = $fertig[ $url ] ? (string) wp_get_attachment_url( $fertig[ $url ] ) : '';
			if ( '' === $eigen ) {
				return $m[0];
			}
			// Größen und Kennung des alten Bilds gelten für das neue nicht; WordPress ergänzt sie beim Ausgeben selbst.
			$tag = (string) preg_replace( '/\s(?:srcset|sizes)\s*=\s*(["\']).*?\1/is', '', str_replace( $q[0], ' src="' . esc_url( $eigen ) . '"', $m[0] ) );
			return (string) preg_replace( '/\bwp-image-\d+\b/', 'wp-image-' . $fertig[ $url ], $tag );
		},
		$html
	);
	if ( $neu !== $html && '' !== $neu ) {
		wp_update_post(
			array(
				'ID'           => $post_id,
				'post_content' => wp_slash( $neu ),
			)
		);
	}
	return $zahl;
}

/**
 * Ein Bild herunterladen und in der Mediathek ablegen.
 *
 * @return int Bild oder 0.
 */
function tamil_site_bild_holen( string $url, int $post_id ): int {
	$datei = download_url( $url, 20 ); // nur öffentliche Adressen (wp_safe_remote_get)
	if ( is_wp_error( $datei ) ) {
		return 0;
	}
	// Der Inhalt entscheidet über die Endung, nicht die Adresse („bild.php?id=7“); SVG und anderes bleibt draußen.
	$art = array(
		'image/jpeg' => 'jpg',
		'image/png'  => 'png',
		'image/gif'  => 'gif',
		'image/webp' => 'webp',
		'image/avif' => 'avif',
	)[ (string) wp_get_image_mime( $datei ) ] ?? '';
	$id  = '' === $art ? 0 : media_handle_sideload(
		array(
			'name'     => sanitize_file_name( pathinfo( (string) wp_parse_url( $url, PHP_URL_PATH ), PATHINFO_FILENAME ) . '.' . $art ),
			'tmp_name' => $datei,
		),
		$post_id
	);
	if ( file_exists( $datei ) ) {
		wp_delete_file( $datei );
	}
	if ( ! $id || is_wp_error( $id ) ) {
		return 0;
	}
	update_post_meta( $id, '_tamil_bild_herkunft', esc_url_raw( $url ) );
	return $id;
}

/**
 * Abschnitt auf der Seite „Umzug und alte Adressen“.
 */
function tamil_site_links_abschnitt(): void {
	$ergebnis = get_option( TAMIL_SITE_LINKS_OPTION );
	$funde    = tamil_site_links_offen();
	$worte    = array(
		'link'         => __( 'Link führt ins Leere', 'tamil-site' ),
		'bild'         => __( 'Bild im Text fehlt', 'tamil-site' ),
		'fremdbild'    => __( 'Bild wird von einer anderen Website geladen', 'tamil-site' ),
		'beitragsbild' => __( 'Datei des Beitragsbilds fehlt', 'tamil-site' ),
	);
	?>
	<h2><?php esc_html_e( 'Tote Links und fehlende Bilder in Beiträgen', 'tamil-site' ); ?></h2>
	<p>
		<?php
		if ( is_array( $ergebnis ) ) {
			/* translators: 1: Anzahl Beiträge, 2: Datum mit Uhrzeit */
			echo esc_html( sprintf( __( '%1$d Beiträge und Seiten geprüft, zuletzt am %2$s. Die Prüfung läuft jede Woche von selbst.', 'tamil-site' ), $ergebnis['geprueft'], wp_date( 'd.m.Y, H:i', $ergebnis['zeit'] ) ) );
		} else {
			esc_html_e( 'Noch nicht geprüft. Die Prüfung läuft jede Woche von selbst.', 'tamil-site' );
		}
		?>
	</p>
	<?php tamil_site_umzug_formular( 'links', 'margin-bottom:12px' ); ?>
		<button class="button"><?php esc_html_e( 'Jetzt prüfen', 'tamil-site' ); ?></button>
	</form>
	<?php
	if ( ! $funde ) {
		if ( is_array( $ergebnis ) ) {
			echo '<p><strong>' . esc_html__( 'Nichts gefunden.', 'tamil-site' ) . '</strong></p>';
		}
		return;
	}
	?>
	<table class="widefat striped">
		<thead><tr><th scope="col"><?php esc_html_e( 'Beitrag', 'tamil-site' ); ?></th><th scope="col"><?php esc_html_e( 'Problem', 'tamil-site' ); ?></th><th scope="col"><?php esc_html_e( 'Adresse oder Datei', 'tamil-site' ); ?></th></tr></thead>
		<tbody>
		<?php foreach ( $funde as $f ) : ?>
			<tr>
				<td><a href="<?php echo esc_url( (string) get_edit_post_link( $f['id'], 'raw' ) ); ?>"><?php echo esc_html( get_the_title( $f['id'] ) ); ?></a></td>
				<td><?php echo esc_html( $worte[ $f['art'] ] ?? '' ); ?></td>
				<td><code style="overflow-wrap:anywhere"><?php echo esc_html( $f['url'] ); ?></code></td>
			</tr>
		<?php endforeach; ?>
		</tbody>
	</table>
	<?php
	$von_fremd = array_unique( wp_list_pluck( array_filter( $funde, static fn( array $f ): bool => in_array( $f['art'], array( 'bild', 'fremdbild' ), true ) && ! in_array( tamil_site_bildquelle( $f['url'] ), array( '', 'kaputt' ), true ) ), 'id' ) );
	foreach ( $von_fremd as $id ) {
		tamil_site_umzug_formular( 'bilder', 'margin-top:12px' );
		?>
			<input type="hidden" name="beitrag" value="<?php echo (int) $id; ?>">
			<button class="button">
				<?php
				/* translators: %s: Titel des Beitrags */
				echo esc_html( sprintf( __( 'Bilder in die eigene Mediathek holen: %s', 'tamil-site' ), get_the_title( $id ) ) );
				?>
			</button>
		</form>
		<?php
	}
	if ( $von_fremd ) {
		echo '<p class="description">' . esc_html__( 'Nur für Bilder, die ihr zeigen dürft. Alle anderen bitte aus dem Beitrag nehmen.', 'tamil-site' ) . '</p>';
	}
}

/**
 * Punkt in „Was ansteht“.
 *
 * @param array<int,array{text:string,url:string}> $punkte Punkte.
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_links_uebersicht( $punkte ): array {
	$zahl = current_user_can( 'manage_options' ) ? count( tamil_site_links_offen() ) : 0;
	if ( $zahl ) {
		$punkte[] = array(
			/* translators: %d: Anzahl */
			'text' => sprintf( _n( '%d Link oder Bild in Beiträgen braucht eine Korrektur', '%d Links oder Bilder in Beiträgen brauchen eine Korrektur', $zahl, 'tamil-site' ), $zahl ),
			'url'  => tamil_site_umzug_url(),
		);
	}
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_site_links_uebersicht' );
