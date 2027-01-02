<?php
/**
 * Angaben für Suchmaschinen und soziale Netze: Beschreibung, OpenGraph, Twitter-Karte, JSON-LD (NewsArticle,
 * BreadcrumbList, WebSite mit Suche) und noindex für Suchergebnisse.
 *
 * Läuft nur, wenn kein SEO-Plugin (Yoast, Rank Math) aktiv ist – sonst gäbe es alles doppelt. Das Event-Schema der
 * Termine kommt weiter aus dem Theme (themes/tamil/inc/schema.php) und wird hier nicht wiederholt. Die Sitemap kommt
 * aus WordPress.
 *
 * Beschreibung eines Beitrags: Feld _tamil_seo_description (schreibt der Radar), sonst Vorspann (standfirst), sonst
 * der gekürzte Auszug, ohne Reste der alten Seite („Share on: WhatsApp“); ohne Text die Beschreibung der Website.
 * Titel: Feld _tamil_seo_title, sonst der Titel von WordPress.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Höchstlänge der Beschreibung in Zeichen.
 */
define( 'TAMIL_SITE_SEO_LAENGE', 160 );

/**
 * Ist die eigene SEO-Ausgabe aktiv? Nein, sobald Yoast oder Rank Math läuft.
 */
function tamil_site_seo_aktiv(): bool {
	$aktiv = ! defined( 'WPSEO_VERSION' ) && ! defined( 'RANK_MATH_VERSION' );
	/**
	 * Eigene SEO-Ausgabe ein- oder ausschalten.
	 *
	 * @param bool $aktiv Stand.
	 */
	return (bool) apply_filters( 'tamil_site_seo_aktiv', $aktiv );
}

/**
 * Vorschaubild für soziale Netze: 1200 × 630, beschnitten.
 */
function tamil_site_seo_bildgroesse(): void {
	add_image_size( 'tamil-og', 1200, 630, true );
}
add_action( 'after_setup_theme', 'tamil_site_seo_bildgroesse', 20 );

/**
 * Einstellungen (Standardbild für Seiten ohne Beitragsbild).
 *
 * @return array{bild:string}
 */
function tamil_site_seo_einstellungen(): array {
	$gespeichert = get_option( 'tamil_site_seo', array() );
	$gespeichert = is_array( $gespeichert ) ? $gespeichert : array();
	return array( 'bild' => (string) ( $gespeichert['bild'] ?? '' ) );
}

/**
 * @param mixed $input Formularwerte.
 * @return array{bild:string}
 */
function tamil_site_sanitize_seo( $input ): array {
	$input = is_array( $input ) ? $input : array();
	return array( 'bild' => esc_url_raw( trim( (string) ( $input['bild'] ?? '' ) ) ) );
}

/**
 * Text auf höchstens $laenge Zeichen kürzen, an einer Wortgrenze, mit Auslassungszeichen.
 */
function tamil_site_seo_kuerzen( string $text, int $laenge = TAMIL_SITE_SEO_LAENGE ): string {
	$text = trim( (string) preg_replace( '/\s+/u', ' ', wp_strip_all_tags( html_entity_decode( $text, ENT_QUOTES, 'UTF-8' ) ) ) );
	if ( mb_strlen( $text ) <= $laenge ) {
		return $text;
	}
	$schnitt = mb_substr( $text, 0, $laenge - 1 );
	$leer    = mb_strrpos( $schnitt, ' ' );
	if ( false !== $leer && $leer > $laenge / 2 ) {
		$schnitt = mb_substr( $schnitt, 0, $leer );
	}
	return rtrim( $schnitt, ' ,.;:–-' ) . '…';
}

/**
 * Darf ein Beitrag Angaben für Suchmaschinen bekommen? Nur veröffentlicht und ohne Passwort. Geschützte, private und
 * nicht veröffentlichte Beiträge bekommen keine Beschreibung, kein Bild und kein Artikel-Schema – auch nicht nach
 * Eingabe des Passworts.
 */
function tamil_site_seo_oeffentlich( $post ): bool {
	return $post instanceof WP_Post && 'publish' === $post->post_status && '' === (string) $post->post_password;
}

/**
 * Reste der alten tamil.de und Bedienelemente aus einem Text entfernen, bevor er Beschreibung wird: der Teilen-Knopf
 * des alten WhatsApp-Plugins („Share on: WhatsApp“, im Altbestand an fast jedem Auszug), der Hinweis des alten
 * Video-Players („To view this video please enable JavaScript …“) und die Knöpfe des Video-Platzhalters. Gibt reinen
 * Text zurück.
 */
function tamil_site_seo_text_bereinigen( string $text ): string {
	// Ganze Elemente, deren Inhalt nie Beschreibung ist: Skripte, Stile, Knöpfe, Hinweise des Video-Platzhalters,
	// das Teilen-Feld des alten Plugins und sein Link.
	$text = (string) preg_replace(
		array(
			'#<(script|style|button|noscript)\b[^>]*>.*?</\1>#is',
			'#<(\w+)\b[^>]*class=(["\'])[^"\']*\b(?:video-hint|vjs-no-js|share-on-whsp|whatsapp-button|whatsapp-share)\b[^"\']*\2[^>]*>.*?</\1>#is',
		),
		' ',
		$text
	);
	// Blockgrenzen nicht verkleben („Die Konzerte im ArchivIlaiyaraaja …“): Überschriften enden mit einem Punkt, andere
	// Blöcke und Zeilenumbrüche mit einem Leerzeichen; ein Punkt hinter schon vorhandenem Satzzeichen entfällt.
	$text = (string) preg_replace( '#</h[1-6]\s*>#i', '. ', $text );
	$text = (string) preg_replace( '#</(?:p|div|li|ul|ol|dt|dd|figcaption|blockquote|td|th|tr|section|figure)\s*>|<br\s*/?>#i', ' ', $text );
	$text = html_entity_decode( wp_strip_all_tags( $text ), ENT_QUOTES, 'UTF-8' );
	$text = (string) preg_replace( '/([.:!?…])\s*\.(?=\s|$)/u', '$1', $text );
	$text = (string) preg_replace(
		array(
			'/To view this video please enable JavaScript,?\s*and consider upgrading to a\s*web browser that\s*supports HTML5 video\.?/iu',
			'/\bShare on:\s*(?:WhatsApp|Facebook|Twitter|\[(?:…|\.\.\.)\])?/iu',
			'/\b(?:Video laden|Beim Laden werden Daten an YouTube übertragen\.?|Bei YouTube ansehen)/u',
		),
		' ',
		$text
	);
	return trim( (string) preg_replace( '/\s+/u', ' ', $text ) );
}

/**
 * Taugt der bereinigte Text als Beschreibung? Mindestens zwei Wörter außerhalb von Adressen (sonst bleibt etwa nur
 * „WhatsApp“ oder „www.santhora.tv“ übrig).
 */
function tamil_site_seo_text_brauchbar( string $text ): bool {
	$ohne_adressen = (string) preg_replace( '~\S*(?:https?://|www\.|@)\S*|\S+\.[a-z]{2,6}(?:/\S*)?(?=\s|$)~iu', ' ', $text );
	return preg_match_all( '/\p{L}{2,}/u', $ohne_adressen ) >= 2;
}

/**
 * Beschreibung eines Beitrags oder einer Seite (leer, wenn er nicht öffentlich ist): Feld des Radars, Vorspann,
 * Auszug, Text – jeweils ohne Reste der alten Seite. Bleibt kein Text, gilt die Beschreibung der Website.
 */
function tamil_site_seo_beschreibung_beitrag( int $post_id ): string {
	$post = get_post( $post_id );
	if ( ! tamil_site_seo_oeffentlich( $post ) ) {
		return '';
	}
	$kandidaten = array(
		(string) get_post_meta( $post_id, '_tamil_seo_description', true ),
		(string) get_post_meta( $post_id, 'standfirst', true ),
		has_excerpt( $post ) ? (string) $post->post_excerpt : '',
		excerpt_remove_blocks( strip_shortcodes( (string) $post->post_content ) ),
	);
	foreach ( $kandidaten as $text ) {
		$text = tamil_site_seo_text_bereinigen( $text );
		if ( tamil_site_seo_text_brauchbar( $text ) ) {
			return tamil_site_seo_kuerzen( $text );
		}
	}
	return tamil_site_seo_kuerzen( tamil_site_seo_beschreibung_seite( $post ) );
}

/**
 * Seiten ohne eigenen Fließtext (Verzeichnis, Werben, Kontakt, Events …): ein Satz, der sagt, was dort steht, statt auf
 * jeder Seite derselbe Untertitel. Das Theme ergänzt seine Seiten über den Filter.
 */
function tamil_site_seo_beschreibung_seite( WP_Post $post ): string {
	$satz = '';
	if ( has_shortcode( $post->post_content, 'tamil_verzeichnis' ) ) {
		$satz = __( 'Tamilische Geschäfte, Dienstleister, Vereine und Tempel in Deutschland, Österreich und der Schweiz, nach Ort und Kategorie.', 'tamil-site' );
	} elseif ( has_shortcode( $post->post_content, 'tamil_werbung' ) ) {
		$satz = __( 'Werben auf Tamil.de: alle Werbeplätze mit Maßen und Position, dazu das Formular für eure Anfrage.', 'tamil-site' );
	}
	/**
	 * Beschreibung einer Seite ohne eigenen Text.
	 *
	 * @param string  $satz Satz oder leer.
	 * @param WP_Post $post Seite.
	 */
	$satz = (string) apply_filters( 'tamil_site_seo_beschreibung_seite', $satz, $post );
	if ( '' === $satz && 'post' === $post->post_type ) {
		$satz = tamil_site_seo_beschreibung_ohne_text( $post );
	}
	return '' !== $satz ? $satz : tamil_site_seo_beschreibung_website();
}

/**
 * Beiträge ganz ohne Text (im Altbestand oft nur ein Video): Titel, Rubrik und Datum statt des Untertitels der Website,
 * den sonst alle diese Beiträge gemeinsam hätten.
 */
function tamil_site_seo_beschreibung_ohne_text( WP_Post $post ): string {
	$titel = trim( wp_strip_all_tags( get_the_title( $post ) ) );
	if ( '' === $titel ) {
		return '';
	}
	$rubriken = get_the_category( $post->ID );
	$rubrik   = $rubriken ? $rubriken[0]->name : '';
	$datum    = (string) get_the_date( 'j. F Y', $post );
	$video    = (bool) preg_match( '/data-video=|youtube\.com|youtu\.be|<video\b/i', (string) $post->post_content );
	$titel    = preg_match( '/[.!?…]$/u', $titel ) ? $titel : $titel . '.';
	if ( '' === $rubrik ) {
		/* translators: 1: Titel, 2: Datum */
		return sprintf( $video ? __( '%1$s Video auf Tamil.de vom %2$s.', 'tamil-site' ) : __( '%1$s Beitrag auf Tamil.de vom %2$s.', 'tamil-site' ), $titel, $datum );
	}
	/* translators: 1: Titel, 2: Rubrik, 3: Datum */
	return sprintf( $video ? __( '%1$s Video aus der Rubrik %2$s auf Tamil.de vom %3$s.', 'tamil-site' ) : __( '%1$s Beitrag aus der Rubrik %2$s auf Tamil.de vom %3$s.', 'tamil-site' ), $titel, $rubrik, $datum );
}

/**
 * Beschreibung der Website: der Untertitel. Ein sehr kurzer („Nachrichten, Kino und Community“) sagt in den
 * Suchergebnissen nicht, für wen die Seite ist; dann steht das dahinter.
 */
function tamil_site_seo_beschreibung_website(): string {
	$text = trim( (string) get_bloginfo( 'description' ) );
	if ( '' === $text || mb_strlen( $text ) >= 60 || false !== mb_stripos( $text, 'Deutschland' ) ) {
		return $text;
	}
	/* translators: %s: Untertitel der Website ohne Punkt am Ende */
	return sprintf( __( '%s. Für Tamilen in Deutschland, Österreich und der Schweiz.', 'tamil-site' ), rtrim( $text, ' .' ) );
}

/**
 * Schlagwort ohne eigene Beschreibung: das Thema und die neuesten Überschriften der Seite.
 */
function tamil_site_seo_beschreibung_schlagwort( WP_Term $term ): string {
	global $wp_query;
	$titel = array();
	foreach ( array_slice( (array) ( $wp_query->posts ?? array() ), 0, 3 ) as $post ) {
		if ( tamil_site_seo_oeffentlich( $post ) ) {
			$titel[] = trim( wp_strip_all_tags( get_the_title( $post ) ) );
		}
	}
	$titel = array_filter( $titel );
	/* translators: %s: Schlagwort */
	$satz = sprintf( __( 'Alle Beiträge zum Thema %s auf Tamil.de', 'tamil-site' ), $term->name );
	return $titel ? $satz . ': ' . implode( ' · ', $titel ) : $satz . '.';
}

/**
 * Angaben einer Seite, die weder Beitrag noch Seite noch Rubrik ist und vom Theme kommt (Stadtseiten).
 *
 * @return array{url?:string,beschreibung?:string,krumen?:array<int,array{name:string,url:string}>}
 */
function tamil_site_seo_eigene_seite(): array {
	/**
	 * Adresse, Beschreibung und Brotkrumen (ohne „Start“) der aktuellen Seite.
	 *
	 * @param array $seite Standard: leer.
	 */
	return (array) apply_filters( 'tamil_site_seo_eigene_seite', array() );
}

/**
 * Beschreibung der aktuellen Seite (leer, wenn es keine sinnvolle gibt).
 */
function tamil_site_seo_beschreibung(): string {
	$eigene = tamil_site_seo_eigene_seite();
	if ( $eigene ) {
		return tamil_site_seo_kuerzen( (string) ( $eigene['beschreibung'] ?? '' ) );
	}
	if ( is_singular() ) {
		return tamil_site_seo_beschreibung_beitrag( (int) get_queried_object_id() );
	}
	if ( is_front_page() || is_home() ) {
		return tamil_site_seo_kuerzen( tamil_site_seo_beschreibung_website() );
	}
	if ( is_category() || is_tag() || is_tax() ) {
		$text = trim( (string) term_description() );
		$term = get_queried_object();
		return tamil_site_seo_kuerzen( '' === $text && is_tag() && $term instanceof WP_Term ? tamil_site_seo_beschreibung_schlagwort( $term ) : $text );
	}
	return '';
}

/**
 * Eigener SEO-Titel eines Beitrags (leer, wenn keiner gesetzt ist).
 */
function tamil_site_seo_titel_feld( int $post_id ): string {
	return trim( (string) get_post_meta( $post_id, '_tamil_seo_title', true ) );
}

/**
 * Längster <title> mit Markenzusatz; Suchmaschinen kürzen ab etwa 60 Zeichen.
 */
const TAMIL_SITE_SEO_TITEL_MAX = 60;

/**
 * <title> aus dem Feld _tamil_seo_title, wenn gesetzt. Wie bei allen anderen Seiten folgt „| Tamil.de“, solange der
 * Titel damit höchstens TAMIL_SITE_SEO_TITEL_MAX Zeichen hat und die Marke nicht schon enthält; sonst bleibt der
 * SEO-Titel allein stehen (er ist wichtiger als der Zusatz).
 *
 * @param string $titel Bisheriger Titel (leer = WordPress bildet ihn).
 */
function tamil_site_seo_document_title( $titel ) {
	if ( tamil_site_seo_aktiv() && is_singular() ) {
		$eigen = tamil_site_seo_titel_feld( (int) get_queried_object_id() );
		if ( '' !== $eigen ) {
			$marke  = trim( wp_strip_all_tags( (string) get_bloginfo( 'name', 'display' ) ) );
			$zusatz = ' ' . apply_filters( 'document_title_separator', '-' ) . ' ' . $marke; // phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedHooknameFound -- Hook von WordPress.
			if ( '' !== $marke && false === mb_stripos( $eigen, $marke ) && mb_strlen( $eigen . $zusatz ) <= TAMIL_SITE_SEO_TITEL_MAX ) {
				$eigen .= $zusatz;
			}
			// WordPress gibt den Rückgabewert ungefiltert in <title> aus.
			return esc_html( $eigen );
		}
	}
	return $titel;
}
add_filter( 'pre_get_document_title', 'tamil_site_seo_document_title', 20 );

/**
 * Bild eines Beitrags zum Teilen: das Beitragsbild, sonst was das Theme meldet (Filter tamil_site_seo_beitragsbild).
 *
 * @return array{url:string,width:int,height:int,alt:string}|null
 */
function tamil_site_seo_beitragsbild( int $post_id ): ?array {
	$id   = (int) get_post_thumbnail_id( $post_id );
	$src  = $id ? wp_get_attachment_image_src( $id, 'tamil-og' ) : false;
	$bild = $src ? array(
		'url'    => (string) $src[0],
		'width'  => (int) $src[1],
		'height' => (int) $src[2],
		'alt'    => (string) get_post_meta( $id, '_wp_attachment_image_alt', true ),
	) : null;
	/**
	 * Bild zum Teilen. Das Theme ersetzt fehlende Fotos und alte Titelkarten.
	 *
	 * @param array{url:string,width:int,height:int,alt:string}|null $bild    Beitragsbild oder null.
	 * @param int                                                    $post_id Beitrag.
	 */
	$bild = apply_filters( 'tamil_site_seo_beitragsbild', $bild, $post_id );
	return is_array( $bild ) && ! empty( $bild['url'] ) ? $bild : null;
}

/**
 * Vorschaubild: Beitragsbild in 1200 × 630 (fehlt die Größe bei alten Bildern, das Original), sonst das Standardbild
 * aus den Einstellungen, sonst das Website-Icon.
 *
 * @return array{url:string,width:int,height:int,alt:string}|null
 */
function tamil_site_seo_bild(): ?array {
	if ( is_singular() && tamil_site_seo_oeffentlich( get_queried_object() ) ) {
		$bild = tamil_site_seo_beitragsbild( (int) get_queried_object_id() );
		if ( $bild ) {
			return $bild;
		}
	}
	$standard = tamil_site_seo_einstellungen()['bild'];
	if ( '' !== $standard ) {
		return array(
			'url'    => $standard,
			'width'  => 0,
			'height' => 0,
			'alt'    => '',
		);
	}
	$icon = get_site_icon_url( 512 );
	return $icon ? array(
		'url'    => $icon,
		'width'  => 512,
		'height' => 512,
		'alt'    => '',
	) : null;
}

/**
 * Adresse der aktuellen Seite für og:url (leer, wenn es keine feste gibt).
 */
function tamil_site_seo_url(): string {
	if ( is_singular() ) {
		return (string) wp_get_canonical_url( (int) get_queried_object_id() );
	}
	if ( is_front_page() ) {
		return home_url( '/' );
	}
	if ( is_category() || is_tag() || is_tax() ) {
		$link = get_term_link( get_queried_object() );
		return is_wp_error( $link ) ? '' : (string) $link;
	}
	return (string) ( tamil_site_seo_eigene_seite()['url'] ?? '' );
}

/**
 * Logo des Herausgebers: eigenes Logo aus dem Customizer, sonst das, was das Theme meldet (Filter
 * tamil_site_seo_logo), sonst das Website-Icon.
 *
 * @return array{url:string,width:int,height:int}|null
 */
function tamil_site_seo_logo(): ?array {
	$id  = (int) get_theme_mod( 'custom_logo' );
	$src = $id ? wp_get_attachment_image_src( $id, 'full' ) : false;
	if ( $src ) {
		return array(
			'url'    => (string) $src[0],
			'width'  => (int) $src[1],
			'height' => (int) $src[2],
		);
	}
	$icon = (string) get_site_icon_url( 512 );
	$logo = '' !== $icon ? array(
		'url'    => $icon,
		'width'  => 512,
		'height' => 512,
	) : null;
	/**
	 * Logo für das Schema, wenn kein eigenes Logo gesetzt ist (das Theme meldet seine Wortmarke).
	 *
	 * @param array{url:string,width:int,height:int}|null $logo Website-Icon oder null.
	 */
	$logo = apply_filters( 'tamil_site_seo_logo', $logo );
	return is_array( $logo ) && ! empty( $logo['url'] ) ? $logo : null;
}

/**
 * Herausgeber (die Website) für das Artikel-Schema: ein Nachrichtenmedium mit fester Kennung und Logo.
 *
 * @return array<string,mixed>
 */
function tamil_site_seo_herausgeber(): array {
	$org  = array(
		'@type' => 'NewsMediaOrganization',
		'@id'   => home_url( '/#organization' ),
		'name'  => wp_strip_all_tags( (string) get_bloginfo( 'name' ) ),
		'url'   => home_url( '/' ),
	);
	$logo = tamil_site_seo_logo();
	if ( $logo ) {
		$org['logo'] = array(
			'@type'  => 'ImageObject',
			'url'    => $logo['url'],
			'width'  => (int) $logo['width'],
			'height' => (int) $logo['height'],
		);
	}
	return $org;
}

/**
 * Name in der Autorenzeile. Steht so sichtbar im Artikel, im Schema und im Feed – nie ein Anmeldename.
 */
function tamil_site_seo_autor_name(): string {
	/**
	 * Name in der Autorenzeile (das Theme meldet seinen Customizer-Wert).
	 *
	 * @param string $name Standard: „Redaktion <Name der Website>“.
	 */
	$name = (string) apply_filters( 'tamil_site_seo_autor_name', 'Redaktion ' . wp_strip_all_tags( (string) get_bloginfo( 'name' ) ) );
	return '' !== trim( $name ) ? $name : wp_strip_all_tags( (string) get_bloginfo( 'name' ) );
}

/**
 * NewsArticle für einen Beitrag. Kein Event: das liefert das Theme.
 *
 * @return array<string,mixed>
 */
function tamil_site_seo_artikel( WP_Post $post ): array {
	// Autor wie in der sichtbaren Zeile (Feld „Text von“, sonst die Redaktion), nie der Benutzer, unter dem der Beitrag angelegt ist:
	// der Altbestand läuft auf einem Benutzer, Radar-Beiträge auf dem Benutzer des Radars.
	$daten      = array(
		'@context'            => 'https://schema.org',
		'@type'               => 'NewsArticle',
		'headline'            => wp_strip_all_tags( get_the_title( $post ) ),
		'description'         => tamil_site_seo_beschreibung_beitrag( (int) $post->ID ),
		'datePublished'       => (string) get_post_time( 'c', true, $post ),
		'dateModified'        => tamil_site_aktualisiert_iso( $post ),
		'mainEntityOfPage'    => (string) get_permalink( $post ),
		'inLanguage'          => str_replace( '_', '-', get_locale() ),
		'author'              => tamil_site_autor_schema( $post->ID ),
		'publisher'           => tamil_site_seo_herausgeber(),

		'isAccessibleForFree' => true,
	);
	$kategorien = get_the_category( $post->ID );
	if ( $kategorien ) {
		$daten['articleSection'] = $kategorien[0]->name;
	}
	$teilen = tamil_site_seo_beitragsbild( (int) $post->ID );
	$eigen  = has_post_thumbnail( $post ) ? (string) wp_get_attachment_image_url( (int) get_post_thumbnail_id( $post ), 'tamil-og' ) : '';
	if ( $teilen && $teilen['url'] !== $eigen ) {
		$daten['image'] = array( $teilen['url'] ); // Beitrag ohne eigenes Foto: dasselbe Bild wie beim Teilen.
	} elseif ( '' !== $eigen ) {
		$bilder = array();
		foreach ( array( 'tamil-og', 'tamil-lead', 'full' ) as $groesse ) {
			$src = wp_get_attachment_image_src( (int) get_post_thumbnail_id( $post ), $groesse );
			if ( $src && ! in_array( $src[0], $bilder, true ) ) {
				$bilder[] = (string) $src[0];
			}
		}
		$daten['image'] = $bilder;
	}
	return $daten;
}

/**
 * Brotkrumen: Start → (Rubrik bzw. übergeordnete Seiten) → aktuelle Seite.
 *
 * @return array<int,array{name:string,url:string}>
 */
function tamil_site_seo_krumen(): array {
	$krumen = array(
		array(
			'name' => __( 'Start', 'tamil-site' ),
			'url'  => home_url( '/' ),
		),
	);
	if ( is_singular( 'post' ) ) {
		$post       = get_queried_object();
		$kategorien = get_the_category( $post->ID );
		if ( $kategorien ) {
			$krumen[] = array(
				'name' => $kategorien[0]->name,
				'url'  => (string) get_category_link( $kategorien[0] ),
			);
		}
		$krumen[] = array(
			'name' => wp_strip_all_tags( get_the_title( $post ) ),
			'url'  => (string) get_permalink( $post ),
		);
	} elseif ( is_page() && ! is_front_page() ) {
		$post = get_queried_object();
		foreach ( array_reverse( get_post_ancestors( $post ) ) as $vorfahr ) {
			$krumen[] = array(
				'name' => wp_strip_all_tags( get_the_title( $vorfahr ) ),
				'url'  => (string) get_permalink( $vorfahr ),
			);
		}
		$krumen[] = array(
			'name' => wp_strip_all_tags( get_the_title( $post ) ),
			'url'  => (string) get_permalink( $post ),
		);
	} elseif ( is_category() || is_tag() ) {
		$term = get_queried_object();
		$link = get_term_link( $term );
		if ( ! is_wp_error( $link ) ) {
			$krumen[] = array(
				'name' => $term->name,
				'url'  => (string) $link,
			);
		}
	} else {
		$krumen = array_merge( $krumen, (array) ( tamil_site_seo_eigene_seite()['krumen'] ?? array() ) );
	}
	return count( $krumen ) > 1 ? $krumen : array();
}

/**
 * Alle JSON-LD-Blöcke der aktuellen Seite.
 *
 * @return array<int,array<string,mixed>>
 */
function tamil_site_seo_schema(): array {
	$bloecke = array();
	if ( is_front_page() ) {
		$bloecke[] = array(
			'@context'        => 'https://schema.org',
			'@type'           => 'WebSite',
			'name'            => wp_strip_all_tags( (string) get_bloginfo( 'name' ) ),
			'url'             => home_url( '/' ),
			'inLanguage'      => str_replace( '_', '-', get_locale() ),
			'potentialAction' => array(
				'@type'       => 'SearchAction',
				'target'      => array(
					'@type'       => 'EntryPoint',
					'urlTemplate' => home_url( '/?s={search_term_string}' ),
				),
				'query-input' => 'required name=search_term_string',
			),
		);
	}
	if ( is_singular( 'post' ) && tamil_site_seo_oeffentlich( get_queried_object() ) ) {
		$bloecke[] = tamil_site_seo_artikel( get_queried_object() );
		$rezept    = tamil_site_rezept_schema( get_queried_object() );
		if ( $rezept ) {
			$bloecke[] = $rezept;
		}
		$kritik = tamil_site_kritik_schema( get_queried_object() );
		if ( $kritik ) {
			$bloecke[] = $kritik;
		}
	}
	$krumen = tamil_site_seo_krumen();
	if ( $krumen ) {
		$liste = array();
		foreach ( $krumen as $i => $krume ) {
			$liste[] = array(
				'@type'    => 'ListItem',
				'position' => $i + 1,
				'name'     => $krume['name'],
				'item'     => $krume['url'],
			);
		}
		$bloecke[] = array(
			'@context'        => 'https://schema.org',
			'@type'           => 'BreadcrumbList',
			'itemListElement' => $liste,
		);
	}
	return $bloecke;
}

/**
 * Meta-Angaben als Liste [Attribut, Name, Inhalt] (Attribut name oder property).
 *
 * @return array<int,array{0:string,1:string,2:string}>
 */
function tamil_site_seo_meta(): array {
	if ( is_search() || is_404() ) {
		return array();
	}
	$beschreibung = tamil_site_seo_beschreibung();
	$titel        = is_singular() ? tamil_site_seo_titel_feld( (int) get_queried_object_id() ) : '';
	if ( '' === $titel ) {
		$titel = is_singular() ? wp_strip_all_tags( get_the_title( (int) get_queried_object_id() ) ) : wp_get_document_title();
	}
	$artikel = is_singular( 'post' );
	$meta    = array();
	if ( '' !== $beschreibung ) {
		$meta[] = array( 'name', 'description', $beschreibung );
	}
	$meta[] = array( 'property', 'og:locale', get_locale() );
	$meta[] = array( 'property', 'og:site_name', wp_strip_all_tags( (string) get_bloginfo( 'name' ) ) );
	$meta[] = array( 'property', 'og:type', $artikel ? 'article' : 'website' );
	$meta[] = array( 'property', 'og:title', html_entity_decode( $titel, ENT_QUOTES, 'UTF-8' ) );
	if ( '' !== $beschreibung ) {
		$meta[] = array( 'property', 'og:description', $beschreibung );
	}
	$url = tamil_site_seo_url();
	if ( '' !== $url ) {
		$meta[] = array( 'property', 'og:url', $url );
	}
	if ( $artikel ) {
		$post   = get_queried_object();
		$meta[] = array( 'property', 'article:published_time', (string) get_post_time( 'c', true, $post ) );
		$meta[] = array( 'property', 'article:modified_time', tamil_site_aktualisiert_iso( $post ) );
	}
	$bild = tamil_site_seo_bild();
	if ( $bild ) {
		$meta[] = array( 'property', 'og:image', $bild['url'] );
		if ( $bild['width'] && $bild['height'] ) {
			$meta[] = array( 'property', 'og:image:width', (string) $bild['width'] );
			$meta[] = array( 'property', 'og:image:height', (string) $bild['height'] );
		}
		if ( '' !== $bild['alt'] ) {
			$meta[] = array( 'property', 'og:image:alt', $bild['alt'] );
		}
	}
	$meta[] = array( 'name', 'twitter:card', $bild ? 'summary_large_image' : 'summary' );
	$meta[] = array( 'name', 'twitter:title', html_entity_decode( $titel, ENT_QUOTES, 'UTF-8' ) );
	if ( '' !== $beschreibung ) {
		$meta[] = array( 'name', 'twitter:description', $beschreibung );
	}
	if ( $bild ) {
		$meta[] = array( 'name', 'twitter:image', $bild['url'] );
	}
	return $meta;
}

/**
 * Ausgabe im Kopf (nach <title>, vor dem Event-Schema des Themes).
 */
function tamil_site_seo_ausgeben(): void {
	if ( ! tamil_site_seo_aktiv() || is_admin() || is_feed() ) {
		return;
	}
	foreach ( tamil_site_seo_meta() as $m ) {
		$url = in_array( $m[1], array( 'og:url', 'og:image', 'twitter:image' ), true );
		printf( '<meta %s="%s" content="%s">' . "\n", esc_attr( $m[0] ), esc_attr( $m[1] ), $url ? esc_url( $m[2] ) : esc_attr( $m[2] ) );
	}
	foreach ( tamil_site_seo_schema() as $block ) {
		// JSON_HEX_TAG verhindert, dass ein „</script>“ in einem Titel den Block beendet.
		echo '<script type="application/ld+json">' . wp_json_encode( $block, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP ) . "</script>\n"; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped
	}
}
add_action( 'wp_head', 'tamil_site_seo_ausgeben', 5 );

/**
 * Suchergebnisse und Seiten, die sich anmelden, bleiben aus dem Index (z. B. spätere Buchungsseiten über den Filter
 * tamil_site_nicht_indexieren).
 *
 * @param array<string,bool|string> $robots Robots-Angaben.
 * @return array<string,bool|string>
 */
function tamil_site_seo_robots( array $robots ): array {
	/**
	 * Aktuelle Seite aus dem Index nehmen.
	 *
	 * @param bool $nicht Standard: Suchergebnisse und Schlagwörter mit zu wenigen Beiträgen.
	 */
	if ( apply_filters( 'tamil_site_nicht_indexieren', is_search() || tamil_site_seo_duennes_archiv() ) ) {
		$robots['noindex'] = true;
		$robots['follow']  = true;
		unset( $robots['max-image-preview'] );
	}
	return $robots;
}
add_filter( 'wp_robots', 'tamil_site_seo_robots', 20 );

/**
 * Mindestzahl an Beiträgen, ab der ein Schlagwort in den Index und in die Sitemap kommt.
 */
function tamil_site_seo_schlagwort_minimum(): int {
	/**
	 * Mindestzahl Beiträge je Schlagwort.
	 *
	 * @param int $minimum Standard 3.
	 */
	return max( 1, (int) apply_filters( 'tamil_site_seo_schlagwort_minimum', 3 ) );
}

/**
 * Ist die aktuelle Seite ein Schlagwort mit zu wenigen Beiträgen? (Altbestand: 219 von 269 Schlagwörtern haben genau
 * einen Beitrag – solche Seiten sind für Suchmaschinen dünn.)
 */
function tamil_site_seo_duennes_archiv(): bool {
	if ( ! is_tag() ) {
		return false;
	}
	$term = get_queried_object();
	return $term instanceof WP_Term && tamil_site_seo_schlagwort_duenn( $term );
}

/**
 * Schlagwort ohne eigenen Wert für Suchmaschinen: zu wenige Beiträge, oder es heißt wie eine Rubrik (Schlagwort „Kino“
 * neben der Rubrik „Kino“) und nähme ihr die Treffer weg.
 */
function tamil_site_seo_schlagwort_duenn( WP_Term $term ): bool {
	return (int) $term->count < tamil_site_seo_schlagwort_minimum() || get_term_by( 'slug', $term->slug, 'category' ) instanceof WP_Term;
}

/**
 * Sitemap von WordPress: keine Benutzer (Autorenarchive gibt es nicht, siehe autoren.php).
 *
 * @param WP_Sitemaps_Provider|mixed $provider Anbieter.
 * @param string                     $name     Name des Anbieters.
 * @return WP_Sitemaps_Provider|mixed|false
 */
function tamil_site_seo_sitemap_anbieter( $provider, $name ) {
	return 'users' === $name ? false : $provider;
}
add_filter( 'wp_sitemaps_add_provider', 'tamil_site_seo_sitemap_anbieter', 10, 2 );

/**
 * Sitemap von WordPress: Schlagwörter nur ab der Mindestzahl an Beiträgen; Rubriken bleiben vollständig.
 *
 * @param array<string,mixed> $args     Abfrage für get_terms().
 * @param string              $taxonomy Taxonomie.
 * @return array<string,mixed>
 */
function tamil_site_seo_sitemap_schlagwoerter( $args, $taxonomy ): array {
	$args = (array) $args;
	if ( 'post_tag' !== $taxonomy ) {
		return $args;
	}
	$duenn = array();
	foreach ( get_terms(
		array(
			'taxonomy'               => 'post_tag',
			'hide_empty'             => false,
			'number'                 => 0,
			'update_term_meta_cache' => false,
		)
	) as $term ) {
		if ( $term instanceof WP_Term && tamil_site_seo_schlagwort_duenn( $term ) ) {
			$duenn[] = (int) $term->term_id;
		}
	}
	if ( $duenn ) {
		$args['exclude'] = array_values( array_unique( array_merge( array_map( 'intval', (array) ( $args['exclude'] ?? array() ) ), $duenn ) ) );
	}
	return $args;
}
add_filter( 'wp_sitemaps_taxonomies_query_args', 'tamil_site_seo_sitemap_schlagwoerter', 10, 2 );

/**
 * Kanonische Adresse für Startseite, Beitragsseite, Rubriken und Schlagwörter (Folgeseiten verweisen auf sich selbst).
 * Die Startseite blättert nicht (front-page.php zeigt immer dasselbe): /page/2/ verweist auf die Startseite.
 * Einzelseiten bekommen sie weiter von WordPress (rel_canonical), Suchergebnisse keine.
 */
function tamil_site_seo_canonical_url(): string {
	if ( is_singular() || is_search() || is_404() ) {
		return '';
	}
	if ( is_front_page() ) {
		return home_url( '/' );
	}
	if ( is_home() ) {
		$blog  = (int) get_option( 'page_for_posts' );
		$basis = $blog ? (string) get_permalink( $blog ) : home_url( '/' );
	} elseif ( is_category() || is_tag() || is_tax() ) {
		$link  = get_term_link( get_queried_object() );
		$basis = is_wp_error( $link ) ? '' : (string) $link;
	} else {
		return (string) ( tamil_site_seo_eigene_seite()['url'] ?? '' );
	}
	$seite = max( 1, (int) get_query_var( 'paged' ) );
	if ( '' === $basis || 1 === $seite ) {
		return $basis;
	}
	global $wp_rewrite;
	if ( $wp_rewrite instanceof WP_Rewrite && $wp_rewrite->using_permalinks() ) {
		return trailingslashit( $basis ) . user_trailingslashit( $wp_rewrite->pagination_base . '/' . $seite, 'paged' );
	}
	return add_query_arg( 'paged', $seite, $basis );
}

/**
 * <link rel="canonical"> im Kopf für die Übersichtsseiten.
 */
function tamil_site_seo_canonical(): void {
	if ( ! tamil_site_seo_aktiv() || is_admin() || is_feed() ) {
		return;
	}
	$url = tamil_site_seo_canonical_url();
	if ( '' !== $url ) {
		printf( '<link rel="canonical" href="%s">' . "\n", esc_url( $url ) );
	}
}
add_action( 'wp_head', 'tamil_site_seo_canonical', 6 );
