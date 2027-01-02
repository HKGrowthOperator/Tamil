<?php
/**
 * Rezepte für Google: Hat ein Beitrag die Überschriften „Zutaten“ und „Zubereitung“ (Vorlage „Rezept“ des Themes oder
 * von Hand), steht er zusätzlich als Recipe im Schema. Gelesen wird nur, was sichtbar im Text steht; fehlt etwas oder
 * enthält der Beitrag mehrere Rezepte, gibt es kein Recipe statt eines halben.
 *
 * @package tamil-site
 */

defined( 'ABSPATH' ) || exit;

/**
 * Text eines Elements ohne überzählige Leerzeichen.
 */
function tamil_site_rezept_text( DOMNode $knoten ): string {
	return trim( (string) preg_replace( '/[\s\x{00A0}]+/u', ' ', $knoten->textContent ) ); // phpcs:ignore WordPress.NamingConventions.ValidVariableName.UsedPropertyNotSnakeCase -- DOM
}

/**
 * Zutaten, Schritte und Menge aus dem Inhalt.
 *
 * @param bool $mehrere Auch Beiträge mit mehreren Rezepten lesen (für die Marke auf der Karte; Google bekommt nur eines).
 * @return array{zutaten:string[],schritte:string[],menge:string}|null
 */
function tamil_site_rezept_lesen( string $html, bool $mehrere = false ): ?array {
	if ( false === stripos( $html, 'zutaten' ) || false === stripos( $html, 'zubereitung' ) || ! class_exists( 'DOMDocument' ) ) {
		return null;
	}
	$dom    = new DOMDocument();
	$vorher = libxml_use_internal_errors( true );
	$dom->loadHTML( '<?xml encoding="utf-8"?><div>' . $html . '</div>', LIBXML_NOERROR | LIBXML_NOWARNING );
	libxml_clear_errors();
	libxml_use_internal_errors( $vorher );

	$teil  = '';
	$zahl  = 0;
	$aus   = array(
		'zutaten'  => array(),
		'schritte' => array(),
	);
	$liste = false;
	foreach ( ( new DOMXPath( $dom ) )->query( '//h2|//h3|//h4|//p|//li' ) as $knoten ) {
		$text = tamil_site_rezept_text( $knoten );
		$name = strtolower( $knoten->nodeName ); // phpcs:ignore WordPress.NamingConventions.ValidVariableName.UsedPropertyNotSnakeCase -- DOM
		if ( '' === $text ) {
			continue;
		}
		if ( preg_match( '/^(zutaten|zubereitung)\b[^.!?]{0,40}$/iu', $text, $m ) && ( 'h' === $name[0] || ( 'p' === $name && ( str_ends_with( $text, ':' ) || mb_strlen( $text ) <= 12 ) ) ) ) {
			$teil  = 'zutaten' === strtolower( $m[1] ) ? 'zutaten' : 'schritte';
			$zahl += 'zutaten' === $teil ? 1 : 0;
			$liste = false;
		} elseif ( 'h' === $name[0] ) {
			$teil = '';
		} elseif ( 'li' === $name && '' !== $teil ) {
			$aus[ $teil ][] = $text;
			$liste          = true;
		} elseif ( 'p' === $name && 'schritte' === $teil && ! $liste && ! str_contains( (string) $knoten->getAttribute( 'class' ), 'tipp' ) ) {
			$aus['schritte'][] = $text;
		}
	}
	if ( ! $zahl || ( $zahl > 1 && ! $mehrere ) || count( $aus['zutaten'] ) < 2 || ! $aus['schritte'] ) {
		return null;
	}
	$aus['menge'] = preg_match( '/\bfür\s+(?:etwa\s+|ca\.\s*)?(\d+(?:\s*(?:–|-|bis)\s*\d+)?\s+(?:Personen|Portionen))\b/iu', wp_strip_all_tags( str_replace( '<', ' <', $html ) ), $m ) ? $m[1] : '';
	return $aus;
}

/**
 * Steht im Beitrag ein vollständiges Rezept mit Zutaten und Zubereitung?
 */
function tamil_site_ist_rezept( int $post_id ): bool {
	static $gelesen      = array();
	$stand               = $post_id . '|' . get_post_field( 'post_modified_gmt', $post_id );
	$gelesen[ $stand ] ??= (bool) tamil_site_rezept_lesen( (string) get_post_field( 'post_content', $post_id ), true );
	return $gelesen[ $stand ];
}

/**
 * Recipe zum Beitrag; leer, wenn keins zu lesen ist.
 *
 * @return array<string,mixed>
 */
function tamil_site_rezept_schema( WP_Post $post ): array {
	$r = tamil_site_rezept_lesen( strip_shortcodes( (string) $post->post_content ) );
	if ( ! $r || ! has_post_thumbnail( $post ) ) {
		return array(); // ohne Bild nimmt Google das Rezept nicht
	}
	$artikel = tamil_site_seo_artikel( $post );
	$daten   = array(
		'@context'           => 'https://schema.org',
		'@type'              => 'Recipe',
		'name'               => $artikel['headline'],
		'description'        => $artikel['description'],
		'image'              => $artikel['image'],
		'datePublished'      => $artikel['datePublished'],
		'author'             => $artikel['author'],
		'mainEntityOfPage'   => $artikel['mainEntityOfPage'],
		'inLanguage'         => $artikel['inLanguage'],
		'recipeIngredient'   => $r['zutaten'],
		'recipeInstructions' => array_map(
			static fn( string $schritt ): array => array(
				'@type' => 'HowToStep',
				'text'  => $schritt,
			),
			$r['schritte']
		),
	);
	if ( '' !== $r['menge'] ) {
		$daten['recipeYield'] = $r['menge'];
	}
	return $daten;
}
