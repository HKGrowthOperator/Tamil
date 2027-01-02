<?php
/**
 * Beitrags-Meta, die der Radar schreibt: Herkunft (radar_uid, Quelle, Relevanz), Bildnachweis, Ort, Termin, Kinoliste.
 *
 * Die Website-Felder (Vorspann, Termin, Kinoliste) registriert das Plugin „Tamil.de Website“ mit Eingabemaske; ist es
 * aktiv, überspringt dieses Plugin die schon registrierten Schlüssel. Die REST-Routen des Radars säubern alle Felder
 * selbst (tamil_radar_sanitize_meta), damit der Radar auch ohne das Website-Plugin vollständig schreibt.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Meta-Schlüssel → Typ (text | url | int | id | datetime | land | json | lizenz). `int` ist eine Wertung 0–10, `id` ein
 * Verweis oder eine Pixelzahl ohne Obergrenze (bild_breite, bild_hoehe: Originalmaße), `bild_symbolbild` 1 = Symbolbild;
 * `lizenz` ein Lizenz-Kürzel aus der Positivliste des Radars (z. B. cc-by-sa-4.0).
 *
 * @return array<string,string>
 */
function tamil_radar_meta_keys(): array {
	return array(
		'radar_uid'          => 'text',
		'radar_story_id'     => 'id',
		'radar_relevanz'     => 'int',
		'quelle_name'        => 'text',
		'quelle_url'         => 'url',
		'quelle_datum'       => 'datetime',
		'quelle_sprache'     => 'text',
		'bild_credit'        => 'text',
		'bild_origin'        => 'text',
		'bild_lizenz'        => 'lizenz',
		'bild_lizenz_url'    => 'url',
		'bild_quelle_url'    => 'url',
		'bild_symbolbild'    => 'int',
		'bild_breite'        => 'id',
		'bild_hoehe'         => 'id',
		'ort'                => 'text',
		'standfirst'         => 'text',
		'event_datum'        => 'datetime',
		'event_ende'         => 'datetime',
		'event_ort'          => 'text',
		'event_land'         => 'land',
		'event_veranstalter' => 'text',
		'event_preis'        => 'text',
		'ticket_url'         => 'url',
		'ticket_label'       => 'text',
		'kino_fakten'        => 'json',
		'rezept'             => 'json',
	);
}

/**
 * Einen Meta-Wert nach Typ säubern. Unbrauchbares wird leer (bzw. 0).
 *
 * @param mixed  $value Rohwert.
 * @param string $type  Typ aus tamil_radar_meta_keys().
 * @return string|int
 */
function tamil_radar_sanitize_meta( $value, string $type ) {
	switch ( $type ) {
		case 'int':
			return max( 0, min( 10, (int) $value ) );
		case 'id':
			return max( 0, (int) $value );
		case 'url':
			return esc_url_raw( (string) $value );
		case 'datetime':
			$raw = trim( (string) $value );
			if ( '' === $raw ) {
				return '';
			}
			foreach ( array( 'Y-m-d H:i', 'Y-m-d\TH:i', 'Y-m-d\TH:iP', 'Y-m-d\TH:i:sP', 'Y-m-d' ) as $format ) {
				$dt = DateTimeImmutable::createFromFormat( $format, $raw );
				if ( $dt instanceof DateTimeImmutable ) {
					return 'Y-m-d' === $format ? $dt->format( 'Y-m-d' ) : $dt->format( 'Y-m-d H:i' );
				}
			}
			return '';
		case 'lizenz':
			$kuerzel = strtolower( trim( (string) $value ) );
			return 1 === preg_match( '/^[a-z0-9][a-z0-9.-]{0,39}$/', $kuerzel ) ? $kuerzel : '';
		case 'land':
			$land = strtoupper( sanitize_text_field( (string) $value ) );
			return in_array( $land, array( 'DE', 'AT', 'CH', 'DACH' ), true ) ? $land : '';
		case 'json':
			if ( is_array( $value ) ) {
				return wp_json_encode( $value, JSON_UNESCAPED_UNICODE );
			}
			$raw = trim( (string) $value );
			if ( '' === $raw ) {
				return '';
			}
			$decoded = json_decode( $raw, true );
			return null === $decoded ? '' : wp_json_encode( $decoded, JSON_UNESCAPED_UNICODE );
		default:
			return sanitize_text_field( (string) $value );
	}
}

/**
 * Ob ein Meta-Typ als Zahl gespeichert wird.
 *
 * @param string $type Typ aus tamil_radar_meta_keys().
 */
function tamil_radar_meta_ist_zahl( string $type ): bool {
	return in_array( $type, array( 'int', 'id' ), true );
}

/**
 * register_post_meta für die Radar-Felder (single, REST-sichtbar, nur für Redakteure schreibbar); Schlüssel, die
 * das Website-Plugin schon registriert hat, bleiben bei dessen Definition.
 */
function tamil_radar_register_meta(): void {
	foreach ( tamil_radar_meta_keys() as $key => $type ) {
		if ( registered_meta_key_exists( 'post', $key, 'post' ) ) {
			continue;
		}
		register_post_meta(
			'post',
			$key,
			array(
				'type'              => tamil_radar_meta_ist_zahl( $type ) ? 'integer' : 'string',
				'single'            => true,
				'default'           => tamil_radar_meta_ist_zahl( $type ) ? 0 : '',
				'show_in_rest'      => true,
				'sanitize_callback' => static function ( $value ) use ( $type ) {
					return tamil_radar_sanitize_meta( $value, $type );
				},
				'auth_callback'     => static function () {
					return current_user_can( 'edit_posts' );
				},
			)
		);
	}
}

/**
 * JSON-Meta als Array lesen (leer, wenn nichts oder kaputt).
 *
 * @param int    $post_id Beitrag.
 * @param string $key     Meta-Schlüssel (kino_fakten, rezept).
 * @return array<string,mixed>
 */
function tamil_radar_get_json( int $post_id, string $key ): array {
	$raw = get_post_meta( $post_id, $key, true );
	if ( ! is_string( $raw ) || '' === $raw ) {
		return array();
	}
	$decoded = json_decode( $raw, true );
	return is_array( $decoded ) ? $decoded : array();
}

/**
 * Beitrag zu einer Radar-UID (auch Entwürfe und Papierkorb), sonst 0.
 */
function tamil_radar_post_id_by_uid( string $uid, bool $papierkorb = false ): int {
	if ( '' === $uid ) {
		return 0;
	}
	$ids = get_posts(
		array(
			'post_type'      => 'post',
			'post_status'    => $papierkorb ? 'trash' : 'any', // „any“ schließt den Papierkorb aus
			'posts_per_page' => 1,
			'orderby'        => 'ID',
			'order'          => 'ASC',
			'fields'         => 'ids',
			'meta_key'       => 'radar_uid', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key
			'meta_value'     => $uid, // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_value
			'no_found_rows'  => true,
		)
	);
	return $ids ? (int) $ids[0] : 0;
}

/**
 * Anzahl der Beiträge, die der Radar angelegt hat (radar_uid gesetzt).
 */
function tamil_radar_count_posts( string $status = 'any' ): int {
	$query = new WP_Query(
		array(
			'post_type'      => 'post',
			'post_status'    => $status,
			'posts_per_page' => 1,
			'fields'         => 'ids',
			'meta_query'     => array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_query
				array(
					'key'     => 'radar_uid',
					'value'   => '',
					'compare' => '!=',
				),
			),
		)
	);
	return (int) $query->found_posts;
}
