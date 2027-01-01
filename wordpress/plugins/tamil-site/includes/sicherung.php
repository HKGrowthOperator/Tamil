<?php
/**
 * Tägliche Sicherung der SQLite-Datenbank, mit Download unter Werkzeuge → Umzug und alte Adressen.
 *
 * Die Website läuft ohne Datenbank-Server: Beiträge, Seiten und Einstellungen stehen in einer einzigen Datei. Ein
 * Fehlgriff (Adresse ersetzt, Beiträge endgültig gelöscht) wäre ohne Kopie nicht rückgängig zu machen. Deshalb legt
 * das Plugin jeden Tag und vor jedem Ersetzen einer Adresse eine geprüfte Kopie an und behält die letzten sieben.
 * Die Kopien liegen im selben Volume: Gegen den Verlust des Servers hilft nur der Download oder die Sicherung des
 * Volumes. Länger als acht Tage bleibt keine liegen, weil auch Einsendungen mit ihren Löschfristen darin stehen.
 *
 * Mit MySQL oder MariaDB (anderer Hoster) macht dieses Modul nichts, dort sichert der Anbieter.
 */

defined( 'ABSPATH' ) || exit;

const TAMIL_SITE_SICHERUNG_ANZAHL = 7;
const TAMIL_SITE_SICHERUNG_TAGE   = 8;

/**
 * Pfad der SQLite-Datei, leer ohne SQLite.
 */
function tamil_site_sicherung_quelle(): string {
	$datei = defined( 'DB_ENGINE' ) && 'sqlite' !== DB_ENGINE ? '' : ( defined( 'FQDB' ) ? (string) FQDB : '' );
	return '' !== $datei && is_file( $datei ) && class_exists( 'PDO' ) ? $datei : '';
}

/**
 * Ordner der Kopien neben der Datenbank (nicht aus dem Netz erreichbar), bei Bedarf angelegt.
 */
function tamil_site_sicherung_ordner(): string {
	$ordner = dirname( tamil_site_sicherung_quelle() ) . '/sicherung/';
	if ( ! is_dir( $ordner ) && wp_mkdir_p( $ordner ) ) {
		// Für Server ohne die Sperre aus dem Dockerfile; der zufällige Namensteil schützt auch ohne .htaccess
		file_put_contents( $ordner . '.htaccess', "Require all denied\n" ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_file_put_contents -- eigener Ordner
		file_put_contents( $ordner . 'index.php', "<?php\n" ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_file_put_contents -- eigener Ordner
	}
	return $ordner;
}

/**
 * Vorhandene Kopien, neueste zuerst.
 *
 * @return array<int,array{name:string,zeit:int,groesse:int}>
 */
function tamil_site_sicherungen(): array {
	if ( '' === tamil_site_sicherung_quelle() ) {
		return array();
	}
	$liste = array();
	foreach ( (array) glob( dirname( tamil_site_sicherung_quelle() ) . '/sicherung/tamil-*.sqlite.gz' ) as $datei ) {
		$liste[] = array(
			'name'    => basename( (string) $datei ),
			'zeit'    => (int) filemtime( (string) $datei ),
			'groesse' => (int) filesize( (string) $datei ),
		);
	}
	usort( $liste, static fn( array $a, array $b ): int => array( $b['zeit'], $b['name'] ) <=> array( $a['zeit'], $a['name'] ) );
	return $liste;
}

/**
 * Kopie anlegen, prüfen, packen und alte wegräumen. VACUUM INTO liefert auch bei laufendem Betrieb einen
 * vollständigen Stand, ein einfaches Kopieren der Datei nicht.
 *
 * @return string Dateiname oder leer bei Fehler.
 */
function tamil_site_sicherung_erstellen(): string {
	$quelle = tamil_site_sicherung_quelle();
	if ( '' === $quelle ) {
		return '';
	}
	$ordner = tamil_site_sicherung_ordner();
	$name   = 'tamil-' . wp_date( 'Y-m-d-Hi' ) . '-' . strtolower( wp_generate_password( 12, false ) ) . '.sqlite';
	$ziel   = $ordner . $name;
	$gut    = false;
	// phpcs:disable WordPress.DB.RestrictedClasses.mysql__PDO, WordPress.WP.AlternativeFunctions -- SQLite-Datei und eigener Ordner, kein $wpdb und kein Upload
	try {
		$pdo = new PDO( 'sqlite:' . $quelle, null, null, array( PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION ) );
		$pdo->exec( 'PRAGMA busy_timeout = 10000' );
		$pdo->exec( 'VACUUM INTO ' . $pdo->quote( $ziel ) );
		$pdo   = null;
		$kopie = new PDO( 'sqlite:' . $ziel, null, null, array( PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION ) );
		$gut   = 'ok' === $kopie->query( 'PRAGMA quick_check' )->fetchColumn();
		$kopie = null;
		if ( $gut ) {
			$gut  = false;
			$ein  = fopen( $ziel, 'rb' );
			$aus  = gzopen( $ziel . '.teil', 'wb6' );
			$soll = filesize( $ziel );
			if ( $ein && $aus ) {
				$ist = 0;
				while ( ! feof( $ein ) ) {
					$ist += (int) gzwrite( $aus, (string) fread( $ein, 1048576 ) );
				}
				fclose( $ein );
				$gut = gzclose( $aus ) && $ist === $soll && rename( $ziel . '.teil', $ziel . '.gz' );
			}
		}
	} catch ( PDOException $e ) {
		$gut = false;
	}
	foreach ( array( $ziel, $ziel . '.teil' ) as $rest ) {
		if ( is_file( $rest ) ) {
			wp_delete_file( $rest );
		}
	}
	// phpcs:enable
	if ( ! $gut ) {
		return '';
	}
	tamil_site_sicherung_aufraeumen();
	return $name . '.gz';
}

/**
 * Nur die letzten sieben behalten und nichts, was älter als acht Tage ist.
 */
function tamil_site_sicherung_aufraeumen(): void {
	$ordner = dirname( tamil_site_sicherung_quelle() ) . '/sicherung/';
	foreach ( tamil_site_sicherungen() as $i => $kopie ) {
		if ( $i >= TAMIL_SITE_SICHERUNG_ANZAHL || $kopie['zeit'] < time() - TAMIL_SITE_SICHERUNG_TAGE * DAY_IN_SECONDS ) {
			wp_delete_file( $ordner . $kopie['name'] );
		}
	}
}

/**
 * Täglicher Lauf. Aufgeräumt wird auch, wenn die neue Kopie scheitert (Löschfristen).
 */
function tamil_site_sicherung_taeglich(): void {
	if ( '' === tamil_site_sicherung_quelle() ) {
		return;
	}
	tamil_site_sicherung_erstellen();
	tamil_site_sicherung_aufraeumen();
}
add_action( 'tamil_site_sicherung_tag', 'tamil_site_sicherung_taeglich' );

function tamil_site_sicherung_planen(): void {
	if ( '' !== tamil_site_sicherung_quelle() && ! wp_next_scheduled( 'tamil_site_sicherung_tag' ) ) {
		// Nachts um drei, in der Zeitzone der Website
		$drei = ( new DateTimeImmutable( 'tomorrow 03:00', wp_timezone() ) )->getTimestamp();
		wp_schedule_event( $drei, 'daily', 'tamil_site_sicherung_tag' );
	}
}
add_action( 'init', 'tamil_site_sicherung_planen' );

/**
 * Download einer Kopie, nur für Administratoren (die Datei enthält Konten und Einsendungen).
 */
function tamil_site_sicherung_laden(): void {
	check_admin_referer( 'tamil_site_sicherung' );
	if ( ! current_user_can( 'manage_options' ) ) {
		wp_die( esc_html__( 'Dafür fehlt die Berechtigung.', 'tamil-site' ), '', array( 'response' => 403 ) );
	}
	$name = sanitize_file_name( wp_unslash( $_GET['datei'] ?? '' ) );
	if ( ! in_array( $name, array_column( tamil_site_sicherungen(), 'name' ), true ) ) {
		wp_die( esc_html__( 'Diese Sicherung gibt es nicht mehr.', 'tamil-site' ), '', array( 'response' => 404 ) );
	}
	$datei = tamil_site_sicherung_ordner() . $name;
	while ( ob_get_level() ) {
		ob_end_clean();
	}
	nocache_headers();
	header( 'Content-Type: application/gzip' );
	header( 'Content-Disposition: attachment; filename="' . $name . '"' );
	header( 'Content-Length: ' . filesize( $datei ) );
	readfile( $datei ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_readfile -- eigene Datei, in Stücken ausgegeben
	exit;
}
add_action( 'admin_post_tamil_site_sicherung', 'tamil_site_sicherung_laden' );

/**
 * Abschnitt auf der Seite „Umzug und alte Adressen“.
 */
function tamil_site_sicherung_abschnitt(): void {
	echo '<h2>' . esc_html__( 'Sicherung der Datenbank', 'tamil-site' ) . '</h2>';
	if ( '' === tamil_site_sicherung_quelle() ) {
		echo '<p>' . esc_html__( 'Diese Website nutzt einen Datenbank-Server. Die Sicherung macht der Anbieter.', 'tamil-site' ) . '</p>';
		return;
	}
	echo '<p>' . esc_html__( 'Jede Nacht entsteht eine Kopie aller Beiträge, Seiten und Einstellungen. Die letzten sieben bleiben liegen. Bilder sind nicht enthalten. Vor großen Änderungen eine Kopie herunterladen und sicher aufbewahren: Sie enthält auch Konten und Einsendungen.', 'tamil-site' ) . '</p>';
	tamil_site_umzug_formular( 'sicherung', 'margin:8px 0' );
	echo '<button class="button">' . esc_html__( 'Jetzt sichern', 'tamil-site' ) . '</button></form>';
	$liste = tamil_site_sicherungen();
	if ( ! $liste ) {
		echo '<p><strong>' . esc_html__( 'Noch keine Sicherung.', 'tamil-site' ) . '</strong></p>';
		return;
	}
	echo '<ul>';
	foreach ( $liste as $kopie ) {
		$url = wp_nonce_url( admin_url( 'admin-post.php?action=tamil_site_sicherung&datei=' . rawurlencode( $kopie['name'] ) ), 'tamil_site_sicherung' );
		echo '<li><a href="' . esc_url( $url ) . '">' . esc_html( wp_date( 'd.m.Y, H:i', $kopie['zeit'] ) ) . '</a> (' . esc_html( (string) size_format( $kopie['groesse'], 1 ) ) . ')</li>';
	}
	echo '</ul>';
}

/**
 * Hinweis in der Übersicht „Was ansteht“, wenn die nächtliche Kopie seit mehr als zwei Tagen ausbleibt.
 *
 * @param array<int,array{text:string,url:string}> $punkte Punkte.
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_sicherung_uebersicht( $punkte ): array {
	$punkte = (array) $punkte;
	if ( '' === tamil_site_sicherung_quelle() || ! current_user_can( 'manage_options' ) ) {
		return $punkte;
	}
	$liste = tamil_site_sicherungen();
	if ( ( $liste[0]['zeit'] ?? 0 ) < time() - 2 * DAY_IN_SECONDS ) {
		$punkte[] = array(
			'text' => $liste ? __( 'Die tägliche Sicherung der Datenbank bleibt seit mehr als zwei Tagen aus', 'tamil-site' ) : __( 'Es gibt noch keine Sicherung der Datenbank', 'tamil-site' ),
			'url'  => tamil_site_umzug_url(),
		);
	}
	return $punkte;
}
add_filter( 'tamil_site_uebersicht', 'tamil_site_sicherung_uebersicht' );
