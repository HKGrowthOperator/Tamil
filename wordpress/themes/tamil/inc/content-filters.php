<?php
/**
 * Eingriffe in Inhalt und Ausgabe: Werbeplatz im Artikel, Textauszug, Body-Klassen, Suche nur in Beiträgen.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Werbeplatz 03 („Im Artikel“) nach dem zweiten Absatz, wie in Festlegung F3: im Hauptinhalt jedes Beitrags mit einem
 * zweiten Absatz, ohne weitere Mindestlänge, und nur, wenn die Redaktion den Platz nicht selbst per [tamil_anzeige]
 * gesetzt hat. (Bis 3.12.0 galt zusätzlich „mindestens vier Absätze“; das steht nicht in der Festlegung.)
 */
function tamil_inarticle_anzeige( string $content ): string {
	if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() || ! function_exists( 'tamil_site_anzeige' ) ) {
		return $content;
	}
	if ( str_contains( $content, 'class="ad ' ) ) {
		return $content;
	}
	$anzeige = tamil_site_anzeige( 'inarticle', false );
	$pos     = '' !== $anzeige ? tamil_inarticle_stelle( $content ) : 0;
	return $pos ? substr( $content, 0, $pos ) . "\n" . $anzeige . "\n" . substr( $content, $pos ) : $content;
}
add_filter( 'the_content', 'tamil_inarticle_anzeige', 20 );

/**
 * Stelle hinter dem zweiten Absatz. Es zählen Absätze mit Text oder Bild, nicht der Hinweis im Platzhalter eines Videos (sonst
 * stünde die Anzeige im Video und verdeckte dessen Knopf). Kündigt der Absatz nur an, was folgt („… darunter:“, eine
 * fette Frage, der Anfang einer Aufzählung mit + oder –), rückt die Anzeige hinter das Angekündigte; findet sich dort
 * keine Stelle mehr, bleibt es beim zweiten Absatz.
 *
 * @return int 0 = kein zweiter Absatz.
 */
function tamil_inarticle_stelle( string $content ): int {
	preg_match_all( '#<p\b([^>]*)>(.*?)</p>#is', $content, $m, PREG_SET_ORDER | PREG_OFFSET_CAPTURE );
	$absaetze = array();
	foreach ( $m as $a ) {
		$text = trim( html_entity_decode( wp_strip_all_tags( $a[2][0] ), ENT_QUOTES | ENT_HTML5, 'UTF-8' ), " \n\r\t\u{00A0}" );
		if ( ( '' !== $text || str_contains( $a[2][0], '<img' ) ) && ! str_contains( $a[1][0], 'video-hint' ) ) {
			$absaetze[] = array(
				'ende'   => $a[0][1] + strlen( $a[0][0] ),
				'text'   => $text,
				'fett'   => 1 === preg_match( '#^\s*<(strong|b)\b[^>]*>(?:(?!</\1>).)*</\1>\s*$#is', $a[2][0] ),
				'zeilen' => preg_match( '#<br\b#i', $a[2][0] ),
			);
		}
	}
	if ( count( $absaetze ) < 2 ) {
		return 0;
	}
	$zweiter = tamil_hinter_kasten( $content, $absaetze[1]['ende'] );
	$anzahl  = min( count( $absaetze ), 40 );
	$punkt   = static fn( int $i ): bool => $i < $anzahl && ! $absaetze[ $i ]['zeilen'] && 1 === preg_match( '/^[+\-–•]\s*\S/u', $absaetze[ $i ]['text'] );
	for ( $i = 1; $i < $anzahl; $i++ ) {
		$text = $absaetze[ $i ]['text'];
		// Eine oder mehrere Listen gleich dahinter, auch verschachtelte, gehören zusammen
		if ( str_ends_with( $text, ':' ) && preg_match( '#^(?:\s*(<([uo]l)\b[^>]*>(?:(?!</?[uo]l\b).|(?1))*</[uo]l>))+#is', substr( $content, $absaetze[ $i ]['ende'] ), $liste ) ) {
			return tamil_hinter_kasten( $content, $absaetze[ $i ]['ende'] + strlen( $liste[0] ) );
		}
		$kuendigt_an = str_ends_with( $text, ':' ) || ( $absaetze[ $i ]['fett'] && mb_strlen( $text ) < 120 );
		if ( ! $kuendigt_an && ! ( $punkt( $i ) && ( $punkt( $i - 1 ) || $punkt( $i + 1 ) || str_ends_with( $absaetze[ $i - 1 ]['text'], ':' ) ) ) ) {
			$nach = $i > 1 && $punkt( $i - 1 ) ? $i - 1 : $i; // nach einer Aufzählung direkt hinter ihrem letzten Punkt
			return 1 === $i ? $zweiter : tamil_hinter_kasten( $content, $absaetze[ $nach ]['ende'] );
		}
	}
	return $zweiter;
}

/**
 * Liegt die Stelle in einem Kasten (Spielorte, Termin, Spalten, Zitat, aufklappbarer Text …), dann die Stelle dahinter.
 * Umschließt der Kasten den ganzen Artikel, bleibt sie, wo sie ist.
 */
function tamil_hinter_kasten( string $html, int $pos ): int {
	$offen = array();
	preg_match_all( '#<(/?)(section|blockquote|figure|details|table|ul|ol|div)\b([^>]*)>#i', $html, $tags, PREG_SET_ORDER | PREG_OFFSET_CAPTURE );
	foreach ( $tags as $t ) {
		if ( $t[0][1] >= $pos && ! in_array( true, $offen, true ) ) {
			break;
		}
		if ( '/' !== $t[1][0] ) {
			// Ein <div> ohne Block-Klasse ist nur eine Hülle aus altem Code
			$offen[] = 'div' !== strtolower( $t[2][0] ) || str_contains( $t[3][0], 'wp-block-' ) || str_contains( $t[3][0], 'video-embed' );
			continue;
		}
		array_pop( $offen );
		if ( $t[0][1] >= $pos && ! in_array( true, $offen, true ) ) {
			$ende = $t[0][1] + strlen( $t[0][0] );
			return 'section' === strtolower( $t[2][0] ) || str_contains( substr( $html, $ende ), '</p>' ) ? $ende : $pos;
		}
	}
	return $pos;
}

function tamil_excerpt_length(): int {
	return 28;
}
add_filter( 'excerpt_length', 'tamil_excerpt_length' );

function tamil_excerpt_more(): string {
	return ' …';
}
add_filter( 'excerpt_more', 'tamil_excerpt_more' );

/**
 * Body-Klassen: Seitentyp für das CSS (page-start, page-artikel …).
 */
function tamil_body_class( array $classes ): array {
	if ( is_front_page() ) {
		$classes[] = 'page-start';
	} elseif ( is_singular( 'post' ) ) {
		$classes[] = 'page-artikel';
	} elseif ( is_category() ) {
		$classes[] = 'page-kategorie';
	}
	return $classes;
}
add_filter( 'body_class', 'tamil_body_class' );

/**
 * Die Suche zeigt Beiträge, keine Seiten oder Anhänge. Zwölf Karten je Seite gehen in zwei und drei Spalten auf; bei
 * Suche, Schlagwort, Datum und Autor gilt das nur, solange die Einstellung „Blogseiten zeigen maximal“ auf dem
 * WordPress-Standard (10) steht.
 */
function tamil_search_nur_beitraege( WP_Query $query ): void {
	if ( ! is_admin() && $query->is_main_query() && $query->is_search() ) {
		$query->set( 'post_type', 'post' );
	}
	if ( is_admin() || ! $query->is_main_query() ) {
		return;
	}
	$liste = $query->is_search() || $query->is_tag() || $query->is_date() || $query->is_author();
	if ( $query->is_category() || ( $liste && 10 === (int) get_option( 'posts_per_page' ) ) ) {
		$query->set( 'posts_per_page', 12 );
	}
	// Die Filme aus „Im Programm“ stehen auf Seite 1 schon oben: ohne sie bleiben zwölf Karten und keine Lücke
	if ( $query->is_category( 'kino' ) && ! $query->is_feed() ) {
		$query->set( 'post__not_in', array_map( 'intval', wp_list_pluck( tamil_kino_filme( TAMIL_KINO_PROGRAMM ), 'post' ) ) );
	}
}
add_action( 'pre_get_posts', 'tamil_search_nur_beitraege' );

/**
 * Links mit target="_blank" im Inhalt bekommen rel="noopener", sofern sie kein rel haben.
 */
function tamil_links_noopener( string $content ): string {
	if ( ! str_contains( $content, 'target="_blank"' ) ) {
		return $content;
	}
	return (string) preg_replace( '/<a ((?:(?!rel=)[^>])*?)target="_blank"((?:(?!rel=)[^>])*)>/i', '<a $1target="_blank" rel="noopener"$2>', $content );
}
add_filter( 'the_content', 'tamil_links_noopener', 30 );

/**
 * YouTube-Kennung aus einer Video-Adresse (watch, embed, shorts, youtu.be); leer, wenn es keine ist.
 */
function tamil_youtube_id( string $url ): string {
	if ( preg_match( '~^https?://(?:www\.|m\.)?(?:youtube(?:-nocookie)?\.com/(?:watch\?(?:[^#\s]*&)?v=|embed/|shorts/)|youtu\.be/)([\w-]{6,20})~i', $url, $treffer ) ) {
		return $treffer[1];
	}
	return '';
}

/**
 * Die Box „Video laden“ für eine YouTube-Kennung. Sie enthält nur Zeilenelemente, damit wpautop sie nicht zerlegt.
 */
function tamil_youtube_box( string $id ): string {
	return sprintf(
		'<div class="video-embed" data-video="%1$s"><button type="button" class="video-load">%2$s</button><span class="video-hint">%3$s <a href="%4$s" rel="noopener">%5$s</a></span></div>',
		esc_attr( $id ),
		esc_html__( 'Video laden', 'tamil' ),
		esc_html__( 'Beim Laden werden Daten an YouTube übertragen.', 'tamil' ),
		esc_url( 'https://www.youtube.com/watch?v=' . $id ),
		esc_html__( 'Bei YouTube ansehen', 'tamil' )
	);
}

/**
 * Besteht ein Beitrag nur aus einem YouTube-Video? Dann steht das Video im großen Bild statt als zweites Feld darunter.
 *
 * @return string Kennung des Videos oder leer.
 */
function tamil_nur_video( string $inhalt ): string {
	if ( 1 !== substr_count( $inhalt, 'data-video="' ) || ! preg_match( '/^\s*<div class="video-embed" data-video="([\w-]{6,20})">.*<\/div>\s*$/s', $inhalt, $m ) ) {
		return '';
	}
	$rest = (string) preg_replace( array( '/<button\b.*?<\/button>/s', '/<(p|span) class="video-hint">.*?<\/\1>/s' ), '', $inhalt );
	return '' === trim( wp_strip_all_tags( $rest ) ) && ! preg_match( '/<(?:img|iframe|a)\b/i', $rest ) ? $m[1] : '';
}

/**
 * YouTube erst nach Klick laden (DSGVO). Statt des eingebetteten Players erscheint die Box .video-embed mit Knopf;
 * assets/js/app.js lädt das Video dann von youtube-nocookie.com. Der Filter greift vor dem oEmbed-Abruf, beim Aufbau
 * der Seite geht also keine Anfrage an YouTube hinaus, und der feste iframe (läuft am Handy seitlich über) entfällt.
 *
 * @param string|null $result Vorab-Ergebnis anderer Filter.
 * @param string      $url    Adresse, die eingebettet werden soll.
 */
function tamil_youtube_nach_klick( $result, $url ) {
	$id = tamil_youtube_id( (string) $url );
	return '' === $id ? $result : tamil_youtube_box( $id );
}
add_filter( 'pre_oembed_result', 'tamil_youtube_nach_klick', 10, 2 );

/**
 * Dasselbe für schon zwischengespeicherte Einbettungen (Metadaten _oembed_*), die noch den festen Player enthalten.
 *
 * @param string|false $html Gespeichertes oder frisch geholtes Einbettungs-HTML.
 * @param string       $url  Adresse der Einbettung.
 */
function tamil_youtube_nach_klick_gespeichert( $html, $url ) {
	$id = tamil_youtube_id( (string) $url );
	return '' === $id ? $html : tamil_youtube_box( $id );
}
add_filter( 'embed_oembed_html', 'tamil_youtube_nach_klick_gespeichert', 10, 2 );

/**
 * Instagram-Beitrag im Text: Knopf statt Einbettung. Ein Klick öffnet dasselbe Abspielfeld wie auf der Seite Reels
 * (assets/js/app.js, data-ig), ohne Skript führt er zu Instagram.
 */
function tamil_instagram_box( string $url ): string {
	if ( ! preg_match( '~^https?://(?:www\.)?instagram\.com/(?:[\w.]+/)?(p|reel|tv)/([\w-]+)~i', $url, $t ) ) {
		return '';
	}
	$ziel = 'https://www.instagram.com/' . strtolower( $t[1] ) . '/' . $t[2] . '/';
	return sprintf(
		'<div class="video-embed video-embed--flach"><a class="video-load" href="%1$s" target="_blank" rel="noopener" data-ig="%1$sembed/"><span class="titel">%2$s</span></a><span class="video-hint">%3$s</span></div>',
		esc_url( $ziel ),
		esc_html__( 'Beitrag auf Instagram ansehen', 'tamil' ),
		esc_html__( 'Beim Öffnen werden Daten an Instagram übertragen.', 'tamil' )
	);
}

/**
 * Ein eingefügter Link zu Instagram auf eigener Zeile (WordPress selbst bettet Instagram nicht ein).
 *
 * @param string|null $result Vorab-Ergebnis anderer Filter.
 * @param string      $url    Adresse, die eingebettet werden soll.
 */
function tamil_instagram_nach_klick( $result, $url ) {
	$box = tamil_instagram_box( (string) $url );
	return '' === $box ? $result : $box;
}
add_filter( 'pre_oembed_result', 'tamil_instagram_nach_klick', 11, 2 );

/**
 * Eingefügter Code anderer Anbieter im Text lädt erst nach einem Klick, wie YouTube: Rahmen (Karten, Spotify, Vimeo …)
 * werden zur Box mit Knopf, Instagram-Zitate zum Abspielknopf, und die Skripte von Instagram, TikTok, X und Facebook
 * fallen weg; deren Zitat mit Link bleibt stehen. Ohne das erführe der Anbieter von jedem Leser. Der gespeicherte
 * Inhalt bleibt unverändert.
 */
function tamil_fremdes_nach_klick( string $content ): string {
	if ( ! preg_match( '#<iframe|<script|instagram\.com/#i', $content ) ) {
		return $content;
	}
	$eigen   = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
	$content = (string) preg_replace( '#(?:<p>\s*)?<script\b[^>]*\ssrc\s*=\s*["\'](?:https?:)?//(?:[\w-]+\.)*(?:instagram\.com|tiktok\.com|ttwstatic\.com|twitter\.com|x\.com|facebook\.net)/[^>]*>\s*</script>(?:\s*</p>)?#i', '', $content );
	$content = (string) preg_replace_callback(
		'#<blockquote\b[^>]*>(?:(?!</blockquote>).)*</blockquote>#is',
		static function ( array $m ): string {
			// nur die Einbettung selbst, kein Zitat, in dem ein Link zu Instagram vorkommt
			if ( ! preg_match( '#instagram-media|utm_source=ig_embed#', $m[0] ) || ! preg_match( '#https?://(?:www\.)?instagram\.com/[^\s"\'<]+#i', $m[0], $url ) ) {
				return $m[0];
			}
			$box = tamil_instagram_box( $url[0] );
			return '' === $box ? $m[0] : $box;
		},
		$content
	);
	return (string) preg_replace_callback(
		'#(?:<p>\s*)?<iframe\b[^>]*\ssrc\s*=\s*(["\'])(.*?)\1[^>]*>.*?</iframe>(?:\s*</p>)?#is',
		static function ( array $m ) use ( $eigen ): string {
			$url  = html_entity_decode( $m[2], ENT_QUOTES | ENT_HTML5 );
			$url  = str_starts_with( $url, '//' ) ? 'https:' . $url : $url;
			$host = strtolower( (string) wp_parse_url( $url, PHP_URL_HOST ) );
			if ( '' === $host || $eigen === $host ) {
				return $m[0];
			}
			$youtube = tamil_youtube_id( $url );
			if ( '' !== $youtube ) {
				return tamil_youtube_box( $youtube );
			}
			$box  = tamil_instagram_box( $url );
			$name = (string) preg_replace( '#^(?:www|player|open|embed|w)\.#', '', $host );
			return '' !== $box ? $box : sprintf(
				'<div class="video-embed" data-quelle="%1$s" data-name="%2$s"><button type="button" class="video-load">%3$s</button><span class="video-hint">%4$s</span></div>',
				esc_url( $url ),
				esc_attr( $name ),
				/* translators: %s: Domain des Anbieters */
				esc_html( sprintf( __( 'Inhalt von %s laden', 'tamil' ), $name ) ),
				/* translators: %s: Domain des Anbieters */
				esc_html( sprintf( __( 'Beim Laden werden Daten an %s übertragen.', 'tamil' ), $name ) )
			);
		},
		$content
	);
}
add_filter( 'the_content', 'tamil_fremdes_nach_klick', 12 );

/**
 * Kino-Artikel: Die Spielortliste aus dem Radar (ul.kino-liste mit Überschrift davor) ersetzt das Theme durch die
 * Tabelle „Spielorte und Termine“ aus kino_fakten, wie in der Rubrik Kino. Hat die Redaktion die Kinoliste von Hand
 * eingetragen, steht keine Liste im Text; die Tabelle folgt dann am Ende. Der gespeicherte Inhalt bleibt unverändert.
 */
function tamil_kino_liste_ersetzen( string $content ): string {
	if ( ! is_singular( 'post' ) || ! in_the_loop() || ! is_main_query() || get_the_ID() !== get_queried_object_id() ) {
		return $content;
	}
	$film = tamil_kino_film( (int) get_the_ID() );
	if ( ! $film ) {
		return $content;
	}
	ob_start();
	echo '<section class="kino-orte" aria-labelledby="spielorte-titel"><h2 id="spielorte-titel">' . esc_html__( 'Spielorte und Termine', 'tamil' ) . '</h2>';
	if ( '' !== $film['stand'] ) {
		echo '<p class="kino-orte__stand">' . esc_html( $film['stand'] ) . '</p>';
	}
	tamil_kino_orte_tafel( array( $film ) );
	echo '<p class="kino-orte__notiz">' . esc_html__( 'Aus den Programmen der Kinos, Angaben ohne Gewähr.', 'tamil' ) . '</p></section>';
	$tafel = (string) ob_get_clean();
	if ( ! str_contains( $content, 'class="kino-liste"' ) ) {
		return $content . $tafel;
	}
	$neu = preg_replace( '#(?:<h[23][^>]*>[^<]*</h[23]>\s*)?<ul class="kino-liste">.*?</ul>#s', $tafel, $content, 1 );
	return is_string( $neu ) ? $neu : $content;
}
add_filter( 'the_content', 'tamil_kino_liste_ersetzen', 15 );

/**
 * Reste der alten Seite im Text nicht anzeigen: das Teilen-Feld des alten WhatsApp-Plugins („Share on: WhatsApp“, steht
 * über der neuen Teilen-Leiste und verlinkt auf www.tamil.de) und Bilder unter www.tamil.de/wp-content/uploads/ (auf
 * die eigenen Uploads umgeschrieben oder, ohne lokale Datei, weggelassen). Ebenso Bilder ohne brauchbare Adresse
 * („img/a.jpg“, „file:///…“ aus einem Textprogramm): Statt des Symbols für ein fehlendes Bild steht dort nichts; der
 * Redaktion nennen Prüfliste und Linkprüfung sie. Der gespeicherte Inhalt bleibt unverändert.
 */
function tamil_inhalt_altreste( string $content ): string {
	$content = tamil_alte_uploads( tamil_altreste_entfernen( $content ) );
	// Links ohne Inhalt: unsichtbar, aber mit der Tabulatortaste und im Vorleseprogramm da
	$content = (string) preg_replace( '#<a\b(?![^>]*\s(?:id|name|aria-label)=)[^>]*>(?:\s|&nbsp;)*</a>#i', '', $content );
	if ( ! preg_match( '#<img\b[^>]*\ssrc\s*=\s*["\'](?!https?:|/|data:image/)#i', $content ) ) {
		return $content;
	}
	$content = (string) preg_replace( '#<img\b[^>]*\ssrc\s*=\s*(["\'])(?!https?:|/|data:image/).*?\1[^>]*>#is', '', $content );
	do { // leere Hüllen darum, auch verschachtelte
		$content = (string) preg_replace( '#<(figure|a|p)\b[^>]*>\s*</\1>#i', '', $content, -1, $zahl );
	} while ( $zahl );
	return $content;
}
add_filter( 'the_content', 'tamil_inhalt_altreste', 1 );

/**
 * Infokasten aus dem Import (<div class="event-box"> mit „Wann:“, „Wo:“ und Ticket-Link) wie der Terminkasten des
 * Themes ausgeben (N-11): Überschrift „Termin“, Angaben als Liste, Datum im Hausformat („Do, 5. November 2026“), Links
 * als Textlinks. Was nicht dem Muster folgt, bleibt unverändert. Der gespeicherte Inhalt bleibt unverändert.
 */
function tamil_event_box_wie_termin( string $content ): string {
	if ( ! str_contains( $content, 'event-box' ) ) {
		return $content;
	}
	return (string) preg_replace_callback(
		'#<div class="(?:[^"]* )?event-box(?: [^"]*)?">(.*?)</div>#s', // Import und Muster „Termin-Kasten (im Text)“
		static function ( array $m ): string {
			preg_match_all( '#<p\b[^>]*>(.*?)</p>#s', $m[1], $absaetze );
			$angaben = '';
			$links   = '';
			foreach ( $absaetze[1] as $p ) {
				if ( preg_match( '#^\s*<strong>([^<:]+):</strong>\s*(.+)$#s', $p, $a ) ) {
					$wert = trim( $a[2] );
					if ( preg_match( '#^(\d{1,2})\.(\d{1,2})\.(\d{4})$#', wp_strip_all_tags( $wert ), $d ) ) {
						$wert = esc_html( tamil_termin_text( sprintf( '%04d-%02d-%02d', $d[3], $d[2], $d[1] ) ) );
					}
					$angaben .= '<div><dt>' . esc_html( trim( $a[1] ) ) . '</dt><dd>' . $wert . '</dd></div>';
				} elseif ( preg_match( '#^\s*(<a\s[^>]*>[^<]*</a>\s*)+$#', $p ) ) {
					$links .= str_replace( '<a ', '<a class="textlink" ', trim( $p ) ) . ' ';
				} else {
					return $m[0];
				}
			}
			if ( '' === $angaben ) {
				return $m[0];
			}
			$ics = is_singular( 'post' ) && function_exists( 'tamil_site_kalender_url' ) ? tamil_site_kalender_url( (int) get_the_ID() ) : '';
			if ( '' !== $ics ) {
				$links .= '<a class="textlink" href="' . esc_url( $ics ) . '" rel="nofollow">' . esc_html__( 'In den Kalender', 'tamil' ) . '</a>';
			}
			return '<section class="termin-box termin-box--im-text" aria-labelledby="termin-titel"><h2 class="termin-box__titel" id="termin-titel">'
				. esc_html__( 'Termin', 'tamil' ) . '</h2><dl class="angaben">' . $angaben . '</dl>'
				. ( '' !== $links ? '<p class="aktionen">' . trim( $links ) . '</p>' : '' )
				. '<p class="termin-box__hinweis">' . esc_html__( 'Angaben ohne Gewähr, bitte beim Veranstalter prüfen.', 'tamil' ) . '</p></section>';
		},
		$content
	);
}
add_filter( 'the_content', 'tamil_event_box_wie_termin', 16 );

/**
 * Tamilische Wörter im Beitragstext mit lang="ta" auszeichnen (Altbestand hat Namen und Zitate auf Tamil).
 */
function tamil_inhalt_lang_ta( string $content ): string {
	return tamil_lang_ta( $content );
}
add_filter( 'the_content', 'tamil_inhalt_lang_ta', 40 );

/**
 * Quellenzeile im Text mit gleich benannten Links („Quelle: Eventfrog CH, Eventfrog CH“, zwei Seiten derselben Quelle):
 * ab dem zweiten gleichen Namen eine Zahl anhängen („Eventfrog CH (2)“), damit Lesende und Vorleser die Links
 * unterscheiden können (QA-08). Andere Inhalte bleiben unverändert.
 *
 * @param string $content Inhalt des Beitrags.
 */
function tamil_quelle_gleiche_namen( string $content ): string {
	if ( ! str_contains( $content, 'class="quelle"' ) ) {
		return $content;
	}
	$neu = preg_replace_callback(
		'#(<p class="quelle">)(.*?)(</p>)#s',
		static function ( array $m ): string {
			$zahl  = array();
			$innen = preg_replace_callback(
				'#(<a\b[^>]*>)([^<]+)(</a>)#',
				static function ( array $a ) use ( &$zahl ): string {
					$name          = trim( $a[2] );
					$zahl[ $name ] = ( $zahl[ $name ] ?? 0 ) + 1;
					return $zahl[ $name ] > 1 ? $a[1] . $a[2] . ' (' . $zahl[ $name ] . ')' . $a[3] : $a[0];
				},
				$m[2]
			);
			return $m[1] . ( is_string( $innen ) ? $innen : $m[2] ) . $m[3];
		},
		$content
	);
	return is_string( $neu ) ? $neu : $content;
}
add_filter( 'the_content', 'tamil_quelle_gleiche_namen', 35 );

/**
 * Einreichen: Die Liste der Sprungziele zu den Formularen sieht schon vom Server aus wie die Auswahl, die app.js daraus
 * macht. Sonst springt das Formular beim Laden, wenn aus der Aufzählung Knöpfe werden.
 */
function tamil_formular_wahl( string $content ): string {
	if ( ! str_contains( $content, 'href="#tf-' ) ) {
		return $content;
	}
	return (string) preg_replace_callback(
		'~<ul(?: class="[^"]*")?>((?:\s*<li>\s*<a href="#tf-[a-z]+">[^<]+</a>\s*</li>){2,}\s*)</ul>~',
		static fn( array $m ): string => '<ul class="formular-wahl">' . str_replace( '<a href', '<a class="chip" href', $m[1] ) . '</ul>',
		$content,
		1
	);
}
add_filter( 'the_content', 'tamil_formular_wahl', 14 );
