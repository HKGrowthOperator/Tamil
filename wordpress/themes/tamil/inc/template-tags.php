<?php
/**
 * Bausteine für die Vorlagen: Icon-Sprite (für die Eigenanzeigen des Plugins), Lesezeit, Vorspann, Bildnachweis,
 * Werbeplätze, Social, Seiten, Datumsangaben.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Icon aus dem Sprite (assets/icons.svg, nach <body> eingebunden).
 */
function tamil_icon( string $name, string $cls = 'ico', bool $ausgeben = true ): string {
	$svg = sprintf( '<svg class="%1$s" aria-hidden="true"><use href="#i-%2$s"/></svg>', esc_attr( $cls ), esc_attr( $name ) );
	if ( $ausgeben ) {
		echo $svg; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- oben escaped
	}
	return $svg;
}

/**
 * Lesezeit in Minuten (200 Wörter pro Minute, mindestens 1).
 */
function tamil_lesezeit( int $post_id ): int {
	$words = count( (array) preg_split( '/\s+/u', trim( wp_strip_all_tags( (string) get_post_field( 'post_content', $post_id ) ) ), -1, PREG_SPLIT_NO_EMPTY ) );
	return max( 1, (int) ceil( $words / 200 ) );
}

/**
 * Text ohne Reste der alten tamil.de: Teilen-Knopf des alten WhatsApp-Plugins („Share on: WhatsApp“), Hinweis des
 * alten Video-Players. Nutzt die Bereinigung des Plugins tamil-site, sonst eine eigene, kleinere. Gibt reinen Text.
 */
function tamil_text_bereinigen( string $text ): string {
	// Blockgrenzen (Absatz, Überschrift, Listenpunkt, Zeilenumbruch) werden zu Leerzeichen, sonst kleben Überschrift und
	// Text im Auszug zusammen („…?Arabisch“)
	$text = (string) preg_replace( '#(</(?:p|h[1-6]|li|div|figcaption|blockquote|td|th|dt|dd)>|<br\s*/?>)#i', '$1 ', $text );
	// Gespeicherte Auszüge kleben oft schon („… dem Ende zu.Meine Sicht …“)
	$text = (string) preg_replace( '/(?<=\p{Ll}{2})([.!?])(?=\p{Lu}\p{Ll}+[\s,.])/u', '$1 ', $text );
	if ( function_exists( 'tamil_site_seo_text_bereinigen' ) ) {
		return tamil_site_seo_text_bereinigen( $text );
	}
	$text = html_entity_decode( wp_strip_all_tags( tamil_altreste_entfernen( $text ) ), ENT_QUOTES, 'UTF-8' );
	$text = (string) preg_replace( array( '/\bShare on:\s*(?:WhatsApp|Facebook|Twitter)?/iu', '/To view this video please enable JavaScript[^.]*\./iu' ), ' ', $text );
	return trim( (string) preg_replace( '/\s+/u', ' ', $text ) );
}

/**
 * Teilen-Feld des alten WhatsApp-Plugins aus HTML entfernen. Es steht im Altbestand am Ende fast jedes Beitrags und
 * mancher Seiten, mit einfachen oder doppelten Anführungszeichen:
 * <div class='share-to-whatsapp-wrapper'><div class='share-on-whsp'>Share on: </div><p><a … class='whatsapp-button
 * whatsapp-share'>WhatsApp</a></p><div class='clear '></div></div>. Der Block wird samt allen inneren div bis zu
 * seinem eigenen Ende entfernt (gezählt, nicht per Muster bis zum ersten </div>); Reste ohne Hülle ebenso.
 */
function tamil_altreste_entfernen( string $html ): string {
	if ( ! preg_match( '/share-to-whatsapp|share-on-whsp|whatsapp-button/i', $html ) ) {
		return $html;
	}
	$html = tamil_div_entfernen( $html, 'share-to-whatsapp-wrapper' );
	$html = tamil_div_entfernen( $html, 'share-on-whsp' );
	$ohne = preg_replace(
		array(
			'#(?:<p>\s*)?<a\b[^>]*class\s*=\s*["\'][^"\']*whatsapp-button[^"\']*["\'][^>]*>.*?</a>(?:\s*</p>)?#is',
			'#<div\b[^>]*class\s*=\s*["\']clear\s*["\'][^>]*>\s*</div>#i',
		),
		'',
		$html
	);
	return null === $ohne ? $html : $ohne;
}

/**
 * Jedes <div> mit der Klasse $klasse samt Inhalt bis zu seinem passenden </div> entfernen (verschachtelte div
 * werden gezählt). Ohne passendes Ende bleibt der Rest stehen.
 */
function tamil_div_entfernen( string $html, string $klasse ): string {
	$muster = '/<div\b[^>]*\bclass\s*=\s*(["\'])[^"\']*\b' . preg_quote( $klasse, '/' ) . '\b[^"\']*\1[^>]*>/i';
	$runden = 0;
	while ( $runden++ < 50 && preg_match( $muster, $html, $m, PREG_OFFSET_CAPTURE ) ) {
		$anfang = (int) $m[0][1];
		$pos    = $anfang + strlen( $m[0][0] );
		$tiefe  = 1;
		while ( $tiefe > 0 && preg_match( '#<(/?)div\b[^>]*>#i', $html, $t, PREG_OFFSET_CAPTURE, $pos ) ) {
			$tiefe += '/' === $t[1][0] ? -1 : 1;
			$pos    = (int) $t[0][1] + strlen( $t[0][0] );
		}
		if ( $tiefe > 0 ) {
			break;
		}
		$html = substr( $html, 0, $anfang ) . substr( $html, $pos );
	}
	return $html;
}

/**
 * Bilder der alten Adresse www.tamil.de/wp-content/uploads/… im Text: Liegt die Datei in den Uploads dieser Website,
 * zeigt die Adresse dorthin; sonst fallen das Bild und eine Hülle (figure, Link auf die Datei) weg, statt ein kaputtes
 * Bild zu zeigen. srcset mit alten Adressen entfällt (WordPress rechnet es für lokale Bilder neu).
 */
function tamil_alte_uploads( string $html ): string {
	if ( ! preg_match( '#(?:https?:)?//(?:www\.)?tamil\.de/wp-content/uploads/#i', $html ) ) {
		return $html;
	}
	$uploads = wp_get_upload_dir();
	$basis   = trailingslashit( (string) $uploads['basedir'] );
	$url     = trailingslashit( (string) $uploads['baseurl'] );
	$alt     = '~(?:https?:)?//(?:www\.)?tamil\.de/wp-content/uploads/([^"\'\s?#>]+)~i';
	$da      = static function ( string $pfad ) use ( $basis ): bool {
		$pfad = rawurldecode( $pfad );
		return ! str_contains( $pfad, '..' ) && is_file( $basis . $pfad );
	};
	$roh     = $html;
	// Bilder (mit Hülle) ohne lokale Datei entfernen
	$html = preg_replace_callback(
		'#(?:<figure\b[^>]*>\s*)?(?:<a\b[^>]*>\s*)?<img\b[^>]*>(?:\s*</a>)?(?:\s*<figcaption\b.*?</figcaption>)?(?:\s*</figure>)?#is',
		static function ( array $m ) use ( $alt, $da ): string {
			if ( ! preg_match( '#<img\b[^>]*\ssrc\s*=\s*["\']([^"\']+)["\']#i', $m[0], $src ) || ! preg_match( $alt, $src[1], $pfad ) ) {
				return $m[0];
			}
			if ( $da( $pfad[1] ) ) {
				return (string) preg_replace( '#\ssrcset\s*=\s*(["\'])[^"\']*tamil\.de/wp-content/uploads/[^"\']*\1#i', '', $m[0] );
			}
			return '';
		},
		$html
	);
	if ( null === $html ) {
		return $roh;
	}
	// Links auf alte Dateien: mit lokaler Datei dorthin, sonst bleibt nur der Linktext
	$html = preg_replace_callback(
		'#<a\b([^>]*)\shref\s*=\s*(["\'])([^"\']+)\2([^>]*)>(.*?)</a>#is',
		static function ( array $m ) use ( $alt, $da, $url ): string {
			if ( ! preg_match( $alt, $m[3], $pfad ) ) {
				return $m[0];
			}
			return $da( $pfad[1] ) ? '<a' . $m[1] . ' href="' . esc_url( $url . $pfad[1] ) . '"' . $m[4] . '>' . $m[5] . '</a>' : $m[5];
		},
		$html
	);
	// übrige Adressen (etwa in Attributen) auf die eigenen Uploads, wenn es die Datei gibt
	$html = null === $html ? null : preg_replace_callback(
		$alt,
		static fn( array $m ): string => $da( $m[1] ) ? $url . $m[1] : $m[0],
		$html
	);
	return null === $html ? $roh : $html;
}

/**
 * Vorspann: Meta „standfirst“, sonst der Textauszug, sonst der Anfang des Texts – ohne Reste der alten Seite.
 */
function tamil_standfirst( int $post_id ): string {
	$text = tamil_ohne_adressen( tamil_text_bereinigen( (string) get_post_meta( $post_id, 'standfirst', true ) ) );
	if ( '' === $text && has_excerpt( $post_id ) ) {
		$text = tamil_ohne_adressen( tamil_text_bereinigen( (string) get_the_excerpt( $post_id ) ) );
	}
	if ( '' === $text ) {
		$text = wp_trim_words( tamil_ohne_adressen( tamil_text_bereinigen( strip_shortcodes( (string) get_post_field( 'post_content', $post_id ) ) ) ), 34, ' …' );
	}
	return $text;
}

/**
 * Rohe Adressen („https://www.youtube.com/watch?v=…“, „www.…“) aus einem Vorspann entfernen; bleibt nichts übrig,
 * gibt es keinen Vorspann (Q2-04).
 */
function tamil_ohne_adressen( string $text ): string {
	$text = (string) preg_replace( '#(?:\bhttps?://|\bwww\.)\S+#iu', ' ', $text );
	return trim( (string) preg_replace( '/\s+/u', ' ', $text ), " \t\n-–—:|·•" );
}

/**
 * Ist der Beitrag älter als ein Jahr, sodass der Artikel sein Alter nennt? Über die Suche kommen Leser auf alte
 * Meldungen („Sri Lanka schafft Visum ab“) und lesen sie als neu. Nicht bei Rezepten, Kritiken, bei „Zeitlos“ (Feld im Beitrag) und
 * wenn die Redaktion den Beitrag im letzten Jahr aktualisiert hat.
 */
function tamil_beitrag_alt( int $post_id ): bool {
	$grenze = time() - YEAR_IN_SECONDS;
	$neu    = function_exists( 'tamil_site_aktualisiert' ) ? (int) tamil_site_aktualisiert( $post_id ) : 0;
	$kritik = function_exists( 'tamil_site_kritik' ) && tamil_site_kritik( $post_id );
	return ! $kritik && (int) get_post_time( 'U', true, $post_id ) < $grenze && $neu < $grenze && ! has_category( 'kueche', $post_id ) && '1' !== (string) get_post_meta( $post_id, 'zeitlos', true );
}

/**
 * Vorspann im Artikel: Meta „standfirst“, sonst der eigene Textauszug, sonst die ersten ganzen Sätze des Texts
 * (höchstens zwei und etwa 260 Zeichen), damit kein Satz mitten im Wort endet.
 */
function tamil_vorspann_artikel( int $post_id ): string {
	$text = tamil_ohne_adressen( tamil_text_bereinigen( (string) get_post_meta( $post_id, 'standfirst', true ) ) );
	if ( '' === $text && has_excerpt( $post_id ) ) {
		$text = tamil_ohne_adressen( tamil_text_bereinigen( (string) get_the_excerpt( $post_id ) ) );
	}
	if ( '' !== $text ) {
		return tamil_ganze_saetze( $text );
	}
	$roh   = tamil_ohne_adressen( tamil_text_bereinigen( strip_shortcodes( (string) get_post_field( 'post_content', $post_id ) ) ) );
	$saetz = tamil_saetze( $roh, 2 );
	if ( mb_strlen( $saetz ) > 260 ) {
		$saetz = tamil_saetze( $roh, 1 );
	}
	return mb_strlen( $saetz ) > 320 ? wp_trim_words( $saetz, 40, ' …' ) : $saetz;
}

/**
 * Wiederholt der Vorspann nur den Anfang des Texts (Altbestand ohne eigenen Vorspann)? Verglichen wird ohne Tags,
 * Satzzeichen und Groß-/Kleinschreibung; ein gekürzter Vorspann („…“) zählt mit seinem Anfang.
 */
function tamil_vorspann_wiederholt_text( string $vorspann, string $inhalt ): bool {
	$norm  = static fn( string $t ): string => trim( (string) preg_replace( '/[^\p{L}\p{N}]+/u', ' ', mb_strtolower( $t ) ) );
	$kopf  = $norm( (string) preg_replace( '/\s*(?:…|\.\.\.)\s*$/u', '', $vorspann ) );
	$start = $norm( mb_substr( tamil_text_bereinigen( strip_shortcodes( $inhalt ) ), 0, mb_strlen( $vorspann ) + 80 ) );
	return mb_strlen( $kopf ) >= 20 && str_starts_with( $start, $kopf );
}

/**
 * Endet ein Text mitten im Satz (gekürzt, „…“), bis zum letzten ganzen Satz kürzen; gibt es keinen, bleibt er.
 */
function tamil_ganze_saetze( string $text ): string {
	$text = trim( $text );
	if ( '' === $text || preg_match( '/[.!?“"»)]$/u', $text ) ) {
		return $text;
	}
	// Satzende: Punkt, Frage- oder Ausrufezeichen nicht nach einer Ziffer („4. Juli“ ist kein Satzende)
	if ( preg_match( '/^(.*[^\d\s][.!?][“"»)]?)\s/us', $text, $m ) && mb_strlen( $m[1] ) >= 40 ) {
		return $m[1];
	}
	return $text;
}

/**
 * Bildnachweis des Beitragsbilds: Bildunterschrift des Anhangs, sonst Meta „bild_credit“.
 * KI-Symbolbilder tragen immer den Hinweis (EU-KI-Verordnung Art. 50).
 */
function tamil_bildnachweis( int $post_id ): string {
	$thumb  = (int) get_post_thumbnail_id( $post_id );
	$credit = $thumb ? trim( (string) wp_get_attachment_caption( $thumb ) ) : '';
	if ( '' === $credit ) {
		$credit = trim( (string) get_post_meta( $post_id, 'bild_credit', true ) );
	}
	if ( 'ki' === get_post_meta( $post_id, 'bild_origin', true ) && ! str_contains( strtolower( $credit ), 'ki' ) ) {
		$credit = trim( __( 'Symbolbild: KI-generiert', 'tamil' ) . ( $credit ? ', ' . $credit : '' ) );
	}
	if ( '' === $credit && ! $thumb ) {
		$credit = __( 'Grafik: Tamil.de', 'tamil' );
	}
	return $credit;
}

/**
 * Werbeplatz aus dem Plugin „Tamil.de Website“ (ohne Plugin: nichts).
 */
function tamil_anzeige( string $platz ): void {
	if ( function_exists( 'tamil_site_anzeige' ) ) {
		tamil_site_anzeige( $platz );
	}
}

/**
 * Werbeplatz 01 (Leaderboard, am Handy Banner) einmal je Seite, unter dem ersten Abschnitt statt über dem Aufmacher.
 * Die Vorlagen rufen ihn an ihrer Stelle auf; footer.php ruft ihn zuletzt noch einmal auf, falls eine Vorlage ihn
 * nicht gesetzt hat (dann steht er über dem Fuß). Ein ungebuchter Platz zeigt die Eigenanzeige (Festlegung F3). Der
 * benannte Bereich ist das <aside> des Plugins („Anzeige: Leaderboard“); der Rahmen hier ist nur ein <div> für den
 * Abstand (kein Bereich im Bereich, axe landmark-complementary-is-top-level).
 *
 * @param string $klasse Klasse des umgebenden Elements („innen anzeige-zwischen“ oder ein Rasterbereich).
 * @param string $davor  Werbeplatz, der unmittelbar darüber steht (dann keine zweite Eigenanzeige).
 */
function tamil_leaderboard( string $klasse = 'innen anzeige-zwischen', string $davor = '' ): bool {
	static $gezeigt = false;
	if ( $gezeigt || ! function_exists( 'tamil_site_anzeige' ) ) {
		return false;
	}
	$gezeigt = true;
	$html    = tamil_site_anzeige( 'leaderboard', false, $davor );
	if ( '' !== $html ) {
		echo '<div class="' . esc_attr( $klasse ) . '">' . $html . '</div>'; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- Werbeplatz aus dem Plugin, dort escapt
	}
	return '' !== $html;
}

/**
 * Wird der mobile Sticky-Werbeplatz gezeigt? (Dann bekommt die Seite unten Platz.)
 */
function tamil_hat_mobile_anzeige(): bool {
	static $hat = null;
	if ( null === $hat ) {
		$hat = function_exists( 'tamil_site_anzeige' ) && '' !== tamil_site_anzeige( 'mobile', false );
	}
	return $hat;
}

/**
 * Social-Profile mit Adresse.
 *
 * @return array<int,array{icon:string,name:string,url:string}>
 */
function tamil_social(): array {
	$out = array();
	foreach ( array(
		'whatsapp'  => __( 'WhatsApp-Kanal', 'tamil' ),
		'instagram' => 'Instagram',
		'facebook'  => 'Facebook',
		'youtube'   => 'YouTube',
	) as $icon => $name ) {
		$url = tamil_opt( 'social_' . $icon );
		if ( '' !== $url ) {
			$out[] = array(
				'icon' => $icon,
				'name' => $name,
				'url'  => $url,
			);
		}
	}
	return $out;
}

/**
 * Social-Icons im Kopf (Luis, 12.12.2026): Instagram, Facebook, WhatsApp in dieser Reihenfolge, je nur mit hinterlegter
 * Adresse (Customizer). Runde Glasknöpfe mit dem Icon aus dem Sprite; der Name steht im aria-label.
 *
 * @param string $ort Zusatzklasse für den Platz (z. B. „folgen--neu“ in der Zeile „Neu“, „folgen--kopf“ in der Kopfzeile).
 */
function tamil_folgen_icons( string $ort = '' ): void {
	$nach_icon = array_column( tamil_social(), null, 'icon' );
	$links     = array();
	foreach ( array( 'instagram', 'facebook', 'whatsapp' ) as $icon ) {
		if ( isset( $nach_icon[ $icon ] ) ) {
			$links[] = $nach_icon[ $icon ];
		}
	}
	if ( ! $links ) {
		return;
	}
	printf( '<ul class="folgen%s" aria-label="%s">', '' !== $ort ? ' ' . esc_attr( $ort ) : '', esc_attr__( 'Tamil.de folgen', 'tamil' ) );
	foreach ( $links as $link ) {
		/* translators: %s: Name des Netzwerks, z. B. Instagram */
		$name = sprintf( __( 'Tamil.de auf %s', 'tamil' ), 'whatsapp' === $link['icon'] ? 'WhatsApp' : $link['name'] );
		printf(
			'<li><a href="%1$s" target="_blank" rel="noopener" aria-label="%2$s" title="%2$s" data-netz="%3$s">%4$s</a></li>',
			esc_url( $link['url'] ),
			esc_attr( $name ),
			esc_attr( $link['icon'] ),
			tamil_icon( $link['icon'], 'ico', false ) // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- in tamil_icon() escapt
		);
	}
	echo '</ul>';
}

/**
 * wa.me-Link zur Redaktionsnummer (leer, wenn keine Nummer hinterlegt ist).
 */
function tamil_whatsapp_link( string $text = '' ): string {
	$nummer = preg_replace( '/\D+/', '', tamil_opt( 'whatsapp' ) );
	if ( '491701234567' === $nummer ) { // Beispielnummer aus den Testdaten: Sie könnte jemandem gehören, also nie verlinken
		return '';
	}
	if ( ! $nummer ) {
		return '';
	}
	return 'https://wa.me/' . $nummer . ( '' !== $text ? '?text=' . rawurlencode( $text ) : '' );
}

/**
 * Seite per Slug (nur veröffentlicht), sonst null.
 */
function tamil_seite( string $slug ): ?WP_Post {
	$page = get_page_by_path( $slug );
	return $page instanceof WP_Post && 'publish' === $page->post_status ? $page : null;
}

/**
 * URL einer Seite per Slug; Rückfall auf die Startseite mit Anker.
 */
function tamil_seiten_url( string $slug, string $anker = '' ): string {
	$page = tamil_seite( $slug );
	$url  = $page ? (string) get_permalink( $page ) : home_url( '/' );
	return $url . ( '' !== $anker ? '#' . $anker : '' );
}

/**
 * Datum im Kopf: „Samstag, 18. Oktober 2026“.
 */
function tamil_heute(): string {
	return wp_date( 'l, j. F Y' );
}

/**
 * Datumsangabe eines Termins: „Sa, 25. Oktober 2026, 18:00 Uhr“, mit Ende am selben Tag „18:00 bis 23:00 Uhr“,
 * über mehrere Tage als Zeitraum.
 */
function tamil_termin_text( string $datum, string $ende = '' ): string {
	$start = date_create_immutable( $datum, wp_timezone() );
	if ( ! $start ) {
		return $datum;
	}
	$mit_zeit = strlen( $datum ) > 10 && '00:00' !== $start->format( 'H:i' );
	$text     = wp_date( 'D, j. F Y', $start->getTimestamp() ) . ( $mit_zeit ? ', ' . $start->format( 'H:i' ) . "\u{00A0}Uhr" : '' );
	$bis      = '' !== $ende ? date_create_immutable( $ende, wp_timezone() ) : false;
	if ( $bis && $bis->format( 'Y-m-d' ) > $start->format( 'Y-m-d' ) ) { // ein Ende vor dem Beginn ist ein Datenfehler und wird nicht ausgegeben
		$text = wp_date( 'j. F', $start->getTimestamp() ) . ' bis ' . wp_date( 'j. F Y', $bis->getTimestamp() );
	} elseif ( $bis && $mit_zeit && strlen( $ende ) > 10 && $bis > $start && $bis->format( 'Y-m-d' ) === $start->format( 'Y-m-d' ) ) {
		$text = wp_date( 'D, j. F Y', $start->getTimestamp() ) . ', ' . $start->format( 'H:i' ) . ' bis ' . $bis->format( 'H:i' ) . "\u{00A0}Uhr";
	}
	return str_replace( '.,', ',', $text );
}

/**
 * „Abgesagt“ oder „Verschoben“, wenn ein Termin nicht wie angekündigt stattfindet, sonst leer.
 *
 * @param array<string,string> $e Ergebnis von tamil_site_event().
 */
function tamil_termin_stand( array $e ): string {
	return function_exists( 'tamil_site_termin_staende' ) ? ( tamil_site_termin_staende()[ $e['stand'] ?? '' ] ?? '' ) : '';
}

/**
 * Kinowoche lesbar: „2026-W42“ wird zu „Kinowoche 15. bis 21. Oktober“, sonst der Text wie geliefert.
 */
function tamil_kinowoche( string $woche ): string {
	if ( ! preg_match( '/^(\d{4})-W(\d{2})$/', $woche, $m ) ) {
		return '' !== $woche ? sprintf( /* translators: %s: Zeitraum */ __( 'Kinowoche %s', 'tamil' ), $woche ) : __( 'Diese Kinowoche', 'tamil' );
	}
	$start = ( new DateTimeImmutable( 'now', wp_timezone() ) )->setISODate( (int) $m[1], (int) $m[2], 4 ); // Kinowoche beginnt donnerstags
	$ende  = $start->modify( '+6 days' );
	return sprintf(
		/* translators: 1: Beginn, 2: Ende */
		__( 'Kinowoche %1$s bis %2$s', 'tamil' ),
		wp_date( 'j.', $start->getTimestamp() ),
		wp_date( 'j. F', $ende->getTimestamp() )
	);
}

/**
 * Schlagworte eines Beitrags (immer ein Array, auch ohne Schlagworte).
 *
 * @return WP_Term[]
 */
function tamil_tags( int $post_id ): array {
	$tags = get_the_tags( $post_id );
	return is_array( $tags ) ? $tags : array();
}

/**
 * Impressum oder Datenschutzerklärung außerhalb des Echtbetriebs? Dort steht ein Hinweis, dass der Text von KBS noch
 * folgt (Vertrag: Rechtstexte liefert KBS); im Echtbetrieb (WP_ENVIRONMENT_TYPE „production“) nie.
 */
function tamil_ist_rechtstext_entwurf( int $page_id ): bool {
	if ( 'production' === wp_get_environment_type() ) {
		return false;
	}
	$slug = (string) get_post_field( 'post_name', $page_id );
	return in_array( $slug, array( 'impressum', 'datenschutz', 'datenschutzerklaerung' ), true ) || (int) get_option( 'wp_page_for_privacy_policy' ) === $page_id;
}
