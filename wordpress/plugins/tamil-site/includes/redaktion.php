<?php
/**
 * Hilfen für den Redaktionsalltag in WordPress:
 *
 *   Prüfliste      im Editor (Kasten rechts und vor dem Veröffentlichen) und als Spalte in der Beitragsliste: Was fehlt
 *                  dem Beitrag noch? Sie weist nur hin und hält nichts auf.
 *   Kopieren       „Als Entwurf kopieren“ in der Beitragsliste, für wiederkehrende Termine
 *   Übersicht      Kasten „Tamil.de: Was ansteht“ auf der Startseite der Verwaltung
 *
 * Regeln stehen nur hier (tamil_site_pruefung()); der Editor fragt sie über REST mit dem ungespeicherten Stand ab.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Angaben eines gespeicherten Beitrags für die Prüfliste.
 *
 * @return array{titel:string,inhalt:string,kategorien:int[],schlagwoerter:int,bild:int,felder:array<string,string>,id:int}
 */
function tamil_site_pruefung_angaben( WP_Post $post ): array {
	$felder = array();
	foreach ( array( 'standfirst', 'event_datum', 'event_ende', 'event_ort', 'ticket_url', 'bild_credit', 'bild_origin' ) as $feld ) {
		$felder[ $feld ] = (string) get_post_meta( $post->ID, $feld, true );
	}
	if ( '' === trim( $felder['standfirst'] ) ) {
		$felder['standfirst'] = $post->post_excerpt;
	}
	$tags = get_the_terms( $post->ID, 'post_tag' );
	$kats = get_the_terms( $post->ID, 'category' );
	return array(
		'id'            => (int) $post->ID,
		'titel'         => $post->post_title,
		'inhalt'        => $post->post_content,
		'kategorien'    => is_array( $kats ) ? array_map( 'intval', wp_list_pluck( $kats, 'term_id' ) ) : array(),
		'schlagwoerter' => is_array( $tags ) ? count( $tags ) : 0,
		'bild'          => (int) get_post_thumbnail_id( $post ),
		'felder'        => $felder,
	);
}

/**
 * Zusammengeklebte Wörter („moralischeWerte“, „Ende.Danach“), wie sie beim Einfügen aus anderen Programmen entstehen.
 * Eigennamen mit Binnenmajuskel beginnen fast immer groß („WhatsApp“); gemeldet werden nur klein beginnende Wörter.
 *
 * @return string[] Höchstens drei Stellen.
 */
function tamil_site_pruefung_klebt( string $text ): array {
	$text = (string) preg_replace( '#(?:https?://|www\.)\S+|\S+@\S+|[@\#]\S+#u', ' ', html_entity_decode( $text, ENT_QUOTES, 'UTF-8' ) );
	preg_match_all( '/(?<![\p{L}\p{N}.\-])\p{Ll}{4,}\p{Lu}\p{Ll}{2,}(?![\p{L}])|(?<!\p{L})\p{L}\p{Ll}{2,}[.!?,]\p{Lu}\p{Ll}{2,}(?![\p{L}.])/u', $text, $m );
	return array_slice( array_values( array_unique( $m[0] ) ), 0, 3 );
}

/**
 * Nicht ersetzte Platzhalter aus den Vorlagen des Themes („[Tag, Datum, Uhrzeit]“). Andere eckige Klammern, etwa
 * „[Anm. d. Red.]“, sind erlaubt. Dazu die erfundenen Beispiele aus den Vorlagen bis Theme 4.5.
 *
 * @return string[] Höchstens drei.
 */
function tamil_site_pruefung_platzhalter( string $text ): array {
	$vorlagen = array( 'Samstag, 25. Oktober, 18 Uhr', 'Stadthalle, Hamm', 'Wir wollten, dass unsere Kinder die Lieder ihrer Großeltern kennen.' );
	foreach ( WP_Block_Patterns_Registry::get_instance()->get_all_registered() as $muster ) {
		if ( str_starts_with( (string) $muster['name'], 'tamil/' ) && preg_match_all( '/\[[^\[\]<>]{3,140}\]/u', (string) $muster['content'], $m ) ) {
			$vorlagen = array_merge( $vorlagen, $m[0] );
		}
	}
	return array_slice( array_values( array_filter( array_unique( $vorlagen ), static fn( string $v ): bool => str_contains( $text, $v ) ) ), 0, 3 );
}

/**
 * Was fehlt dem Beitrag? „fehlt“ sollte vor dem Erscheinen behoben sein, „tipp“ macht ihn besser.
 *
 * @param array<string,mixed> $a Angaben wie aus tamil_site_pruefung_angaben().
 * @return array<int,array{art:string,kurz:string,text:string}>
 */
function tamil_site_pruefung( array $a ): array {
	$liste  = array();
	$melden = static function ( string $art, string $kurz, string $text ) use ( &$liste ): void {
		$liste[] = array(
			'art'  => $art,
			'kurz' => $kurz,
			'text' => $text,
		);
	};
	$titel  = trim( wp_strip_all_tags( (string) $a['titel'] ) );
	$felder = (array) $a['felder'];
	$feld   = static fn( string $name ): string => trim( (string) ( $felder[ $name ] ?? '' ) );

	if ( '' === $titel ) {
		$melden( 'fehlt', __( 'Überschrift', 'tamil-site' ), __( 'Es fehlt eine Überschrift.', 'tamil-site' ) );
	} elseif ( mb_strlen( $titel ) > 80 ) {
		/* translators: %d: Anzahl Zeichen */
		$melden( 'tipp', __( 'lange Überschrift', 'tamil-site' ), sprintf( __( 'Die Überschrift hat %d Zeichen. Gut sind 45 bis 65, höchstens 80: Sie steht im Bild und verdeckt es am Handy sonst.', 'tamil-site' ), mb_strlen( $titel ) ) );
	}

	$ohne  = (int) get_option( 'default_category' );
	$kats  = array_map( 'intval', (array) $a['kategorien'] );
	$echte = array_filter( $kats, static fn( int $id ): bool => ! ( $id === $ohne && in_array( (string) get_term_field( 'slug', $id, 'category' ), array( 'uncategorized', 'allgemein', 'unkategorisiert' ), true ) ) );
	if ( ! $echte ) {
		$melden( 'fehlt', __( 'Rubrik', 'tamil-site' ), __( 'Keine Rubrik gewählt. Ohne sie erscheint der Beitrag in keiner Rubrik der Website.', 'tamil-site' ) );
	}

	if ( '' === $feld( 'standfirst' ) ) {
		$melden( 'tipp', __( 'Vorspann', 'tamil-site' ), __( 'Kein Vorspann. Zwei Sätze unter der Überschrift erscheinen auch bei Google und in WhatsApp-Vorschauen.', 'tamil-site' ) );
	} elseif ( function_exists( 'tamil_vorspann_wiederholt_text' ) && tamil_vorspann_wiederholt_text( $feld( 'standfirst' ), (string) $a['inhalt'] ) ) {
		$melden( 'tipp', __( 'Vorspann wie Textanfang', 'tamil-site' ), __( 'Der Vorspann wiederholt nur den Anfang des Textes, darum zeigt ihn der Artikel nicht. Besser: in zwei Sätzen, warum es sich zu lesen lohnt.', 'tamil-site' ) );
	}

	$bild = (int) $a['bild'];
	if ( ! $bild || ! wp_attachment_is_image( $bild ) ) {
		$melden( 'fehlt', __( 'Beitragsbild', 'tamil-site' ), __( 'Kein Beitragsbild. Die Website zeigt dann nur ein Symbolbild oder eine Grafik. Mit eigenem Foto steht der Beitrag weiter oben.', 'tamil-site' ) );
	} else {
		$breite = (int) ( wp_get_attachment_metadata( $bild )['width'] ?? 0 );
		if ( $breite && $breite < 960 ) {
			/* translators: %d: Breite in Pixeln */
			$melden( 'tipp', __( 'kleines Bild', 'tamil-site' ), sprintf( __( 'Das Beitragsbild ist nur %d Pixel breit. Für den Aufmacher der Startseite braucht es 960, für Google Discover 1200.', 'tamil-site' ), $breite ) );
		}
		if ( '' === trim( (string) get_post_meta( $bild, '_wp_attachment_image_alt', true ) ) ) {
			$melden( 'tipp', __( 'Alternativtext', 'tamil-site' ), __( 'Dem Beitragsbild fehlt der Alternativtext (kurz beschreiben, was zu sehen ist). Er hilft blinden Lesern und der Google-Bildersuche.', 'tamil-site' ) );
		}
		if ( '' === trim( (string) wp_get_attachment_caption( $bild ) ) && '' === $feld( 'bild_credit' ) && 'ki' !== $feld( 'bild_origin' ) ) {
			$melden( 'fehlt', __( 'Bildnachweis', 'tamil-site' ), __( 'Dem Beitragsbild fehlt der Bildnachweis. Bitte in der Mediathek als Beschriftung eintragen, zum Beispiel „Foto: Name“.', 'tamil-site' ) );
		}
	}

	if ( '' !== $titel ) {
		$zwilling = tamil_site_pruefung_zwilling( $titel, (int) ( $a['id'] ?? 0 ) );
		if ( $zwilling ) {
			/* translators: 1: Überschrift, 2: Datum */
			$melden( 'tipp', __( 'schon berichtet?', 'tamil-site' ), sprintf( __( 'Vielleicht gibt es das schon: „%1$s“ vom %2$s. Dann lieber den vorhandenen Beitrag ergänzen.', 'tamil-site' ), get_the_title( $zwilling ), (string) get_the_date( 'j. F Y', $zwilling ) ) );
		}
	}

	$text    = wp_strip_all_tags( str_replace( '<', ' <', strip_shortcodes( (string) $a['inhalt'] ) ) );
	$woerter = (int) preg_match_all( '/[\p{L}\p{M}\p{N}]+/u', $text );
	if ( 0 === $woerter ) {
		$melden( 'fehlt', __( 'Text', 'tamil-site' ), __( 'Der Beitrag hat noch keinen Text.', 'tamil-site' ) );
	}
	$rest = tamil_site_pruefung_platzhalter( $text );
	if ( $rest ) {
		/* translators: %s: Textstellen */
		$melden( 'fehlt', __( 'Platzhalter', 'tamil-site' ), sprintf( __( 'Aus der Vorlage steht noch Beispieltext im Artikel: %s. Bitte ersetzen oder löschen.', 'tamil-site' ), implode( ', ', array_map( static fn( string $r ): string => '„' . $r . '“', $rest ) ) ) );
	}
	$klebt = tamil_site_pruefung_klebt( $text );
	if ( $klebt ) {
		/* translators: %s: Textstellen */
		$melden( 'tipp', __( 'Leerzeichen', 'tamil-site' ), sprintf( __( 'Hier fehlt vielleicht ein Leerzeichen: %s', 'tamil-site' ), '„' . implode( '“, „', $klebt ) . '“' ) );
	}
	$ohne_alt = 0;
	$fremd    = array();
	$kaputt   = 0;
	$marken   = new WP_HTML_Tag_Processor( (string) $a['inhalt'] );
	while ( $marken->next_tag( 'img' ) ) {
		$alt       = $marken->get_attribute( 'alt' );
		$ohne_alt += is_string( $alt ) && '' !== trim( $alt ) ? 0 : 1;
		$quelle    = tamil_site_bildquelle( (string) $marken->get_attribute( 'src' ) );
		$kaputt   += 'kaputt' === $quelle ? 1 : 0;
		if ( ! in_array( $quelle, array( '', 'kaputt' ), true ) ) {
			$fremd[ $quelle ] = $quelle;
		}
	}
	if ( $kaputt ) {
		/* translators: %d: Anzahl der Bilder */
		$melden( 'fehlt', __( 'Bild im Text', 'tamil-site' ), sprintf( _n( '%d Bild im Text ist nicht hochgeladen (aus Word oder einer E-Mail kopiert?). Leser sehen eine Lücke. Bitte in die Mediathek laden und neu einfügen.', '%d Bilder im Text sind nicht hochgeladen (aus Word oder einer E-Mail kopiert?). Leser sehen Lücken. Bitte in die Mediathek laden und neu einfügen.', $kaputt, 'tamil-site' ), $kaputt ) );
	}
	if ( $fremd ) {
		/* translators: %s: Domains */
		$melden( 'fehlt', __( 'fremdes Bild', 'tamil-site' ), sprintf( __( 'Ein Bild im Text wird von einer anderen Website geladen (%s). Es kann dort jederzeit verschwinden, und jeder Leser wird dorthin gemeldet. Bitte in die Mediathek laden, wenn wir es verwenden dürfen.', 'tamil-site' ), implode( ', ', $fremd ) ) );
	}
	if ( $ohne_alt ) {
		/* translators: %d: Anzahl der Bilder */
		$melden( 'tipp', __( 'Bilder im Text', 'tamil-site' ), sprintf( _n( '%d Bild im Text hat keinen Alternativtext.', '%d Bilder im Text haben keinen Alternativtext.', $ohne_alt, 'tamil-site' ), $ohne_alt ) );
	}
	if ( 0 === (int) $a['schlagwoerter'] ) {
		$melden( 'tipp', __( 'Schlagwörter', 'tamil-site' ), __( 'Keine Schlagwörter. Zwei bis fünf (Personen, Orte, Filme) verbinden ihn unter „Weiterlesen“ mit ähnlichen Beiträgen.', 'tamil-site' ) );
	}

	$events = get_term_by( 'slug', 'events', 'category' );
	$datum  = $feld( 'event_datum' );
	$ende   = $feld( 'event_ende' );
	if ( '' === $datum && $events && in_array( (int) $events->term_id, $kats, true ) ) {
		$melden( 'tipp', __( 'Termin', 'tamil-site' ), __( 'Rubrik Events, aber kein Beginn eingetragen. Ohne Datum steht der Beitrag nicht im Veranstaltungskalender, und mit Ort oder Ticketlink gilt er nach 60 Tagen als vorbei.', 'tamil-site' ) );
		$stand = ! empty( $a['id'] ) && 'publish' === get_post_status( (int) $a['id'] ) ? (string) get_post_time( 'Y-m-d', false, (int) $a['id'] ) : current_time( 'Y-m-d' );
		$fund  = tamil_site_termin_aus_texten( array( $a['titel'], $feld( 'standfirst' ), strip_shortcodes( (string) $a['inhalt'] ) ), $stand );
		if ( $fund ) {
			$tag    = static fn( string $iso ): string => wp_date( strlen( $iso ) > 10 ? 'j. F Y, H:i' : 'j. F Y', (int) date_create_immutable( $iso, wp_timezone() )->getTimestamp() ) . ( strlen( $iso ) > 10 ? ' Uhr' : '' );
			$letzte = array_key_last( $liste );

			$liste[ $letzte ]['termin'] = array(
				'event_datum' => tamil_site_datetime_input( $fund['beginn'] ),
				'event_ende'  => tamil_site_datetime_input( $fund['ende'] ),
				/* translators: %s: Datum */
				'text'        => sprintf( __( '%s übernehmen', 'tamil-site' ), $tag( $fund['beginn'] ) . ( '' !== $fund['ende'] ? ' bis ' . $tag( $fund['ende'] ) : '' ) ),
			);
		}
	}
	$kino = get_term_by( 'slug', 'kino', 'category' );
	if ( '' === $datum && '' !== $feld( 'ticket_url' ) && $kino && in_array( (int) $kino->term_id, $kats, true ) && ! ( $events && in_array( (int) $events->term_id, $kats, true ) ) && ! ( ! empty( $a['id'] ) && ! empty( tamil_site_kino_fakten( (int) $a['id'] )['kinos'] ) ) ) {
		$melden( 'tipp', __( 'Termin', 'tamil-site' ), __( 'Ticketlink, aber weder ein Beginn noch Kinos mit Spielzeiten. Nach 60 Tagen gilt der Beitrag als vorbei.', 'tamil-site' ) );
	}
	if ( '' !== $datum && '' === $feld( 'event_ort' ) ) {
		$melden( 'fehlt', __( 'Veranstaltungsort', 'tamil-site' ), __( 'Der Termin hat keinen Ort.', 'tamil-site' ) );
	}
	if ( '' !== $datum && '' !== $ende && str_replace( 'T', ' ', $ende ) < str_replace( 'T', ' ', $datum ) ) {
		$melden( 'fehlt', __( 'Ende vor Beginn', 'tamil-site' ), __( 'Das Ende des Termins liegt vor dem Beginn.', 'tamil-site' ) );
	}

	// Verweise auf ein Testsystem oder die alte Adresse www.tamil.de/wp-content bleiben nach dem Umzug tot.
	$host = strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) );
	if ( preg_match_all( '#(?:href|src)=["\']https?://([^/"\']+)#i', (string) $a['inhalt'], $m ) ) {
		foreach ( array_unique( array_map( 'strtolower', (array) preg_replace( '/:\d+$/', '', $m[1] ) ) ) as $ziel ) {
			if ( $ziel !== $host && preg_match( '/(^|\.)sslip\.io$|^localhost|^127\.0\.0\.1/', $ziel ) ) {
				/* translators: %s: Adresse */
				$melden( 'fehlt', __( 'Testadresse', 'tamil-site' ), sprintf( __( 'Im Text steht ein Link auf eine Testadresse (%s).', 'tamil-site' ), $ziel ) );
			}
		}
	}
	/**
	 * Punkte der Prüfliste ergänzen oder streichen.
	 *
	 * @param array<int,array{art:string,kurz:string,text:string}> $liste Punkte.
	 * @param array<string,mixed>                                  $a     Angaben des Beitrags.
	 */
	return (array) apply_filters( 'tamil_site_pruefung', $liste, $a );
}

/* ---- Editor ------------------------------------------------------------------------------ */

/**
 * Woher kommt ein Bild im Text? Leer = eigene Website oder eingebettet, „kaputt“ = Adresse, die kein Leser öffnen kann
 * (Datei auf dem eigenen Rechner, halbe Adresse), sonst die fremde Domain.
 */
function tamil_site_bildquelle( string $src ): string {
	$src = trim( html_entity_decode( $src, ENT_QUOTES | ENT_HTML5 ) );
	if ( preg_match( '#^(?:https?:)?//([^/:?\#]+)#i', $src, $m ) ) {
		$host = strtolower( $m[1] );
		return strtolower( (string) wp_parse_url( home_url(), PHP_URL_HOST ) ) === $host ? '' : $host;
	}
	return str_starts_with( $src, '/' ) || str_starts_with( $src, 'data:image/' ) ? '' : 'kaputt';
}

/**
 * Wurde dieselbe Nachricht in den 60 Tagen davor oder danach schon veröffentlicht? Verglichen werden die Wörter der
 * Überschriften ab vier Buchstaben; mindestens drei und sechs von zehn müssen gleich sein.
 *
 * @return int Beitrag oder 0.
 */
function tamil_site_pruefung_zwilling( string $titel, int $post_id ): int {
	static $vorrat = array();
	$woerter       = static fn( string $t ): array => array_unique( array_filter( explode( ' ', tamil_site_suche_norm( $t ) ), static fn( string $w ): bool => mb_strlen( $w ) > 3 ) );
	$meine         = $woerter( $titel );
	if ( count( $meine ) < 3 ) {
		return 0;
	}
	$tag    = $post_id && 'publish' === get_post_status( $post_id ) ? (string) get_post_time( 'Y-m-d', false, $post_id ) : current_time( 'Y-m-d' );
	$monat  = substr( $tag, 0, 7 );
	$grenze = static fn( string $um ): string => (string) gmdate( 'Y-m-d', (int) strtotime( $tag . ' ' . $um ) );
	if ( ! isset( $vorrat[ $monat ] ) ) {
		global $wpdb;
		$von = gmdate( 'Y-m-d', (int) strtotime( $monat . '-01 -60 days' ) );
		$bis = gmdate( 'Y-m-d', (int) strtotime( $monat . '-01 +92 days' ) );
		// phpcs:ignore WordPress.DB.DirectDatabaseQuery.DirectQuery, WordPress.DB.DirectDatabaseQuery.NoCaching -- nur Überschriften, je Aufruf einmal
		$vorrat[ $monat ] = (array) $wpdb->get_results( $wpdb->prepare( "SELECT ID, post_title, post_date FROM {$wpdb->posts} WHERE post_type = 'post' AND post_status = 'publish' AND post_date >= %s AND post_date < %s ORDER BY post_date DESC LIMIT 1000", $von, $bis ) );
		foreach ( $vorrat[ $monat ] as $zeile ) {
			$zeile->woerter = $woerter( $zeile->post_title );
		}
	}
	$beste = array( 0, 0.6 );
	foreach ( $vorrat[ $monat ] as $zeile ) {
		if ( (int) $zeile->ID === $post_id || $zeile->post_date < $grenze( '-60 days' ) || $zeile->post_date > $grenze( '+61 days' ) ) {
			continue;
		}
		$gleich = count( array_intersect( $meine, $zeile->woerter ) );
		$anteil = $gleich / max( 1, min( count( $meine ), count( $zeile->woerter ) ) );
		if ( $gleich >= 3 && $anteil >= $beste[1] ) {
			$beste = array( (int) $zeile->ID, $anteil );
		}
	}
	return $beste[0];
}

/**
 * REST: Prüfliste für den ungespeicherten Stand des Editors.
 */
function tamil_site_pruefung_route(): void {
	register_rest_route(
		'tamil-site/v1',
		'/pruefung/(?P<id>\d+)',
		array(
			'methods'             => 'POST',
			'callback'            => static function ( WP_REST_Request $r ) {
				$post = get_post( (int) $r['id'] );
				if ( ! $post || 'post' !== $post->post_type ) {
					return new WP_Error( 'tamil_site_kein_beitrag', __( 'Beitrag nicht gefunden.', 'tamil-site' ), array( 'status' => 404 ) );
				}
				$a = tamil_site_pruefung_angaben( $post );
				foreach ( array(
					'titel'  => 'titel',
					'inhalt' => 'inhalt',
				) as $feld => $ziel ) {
					if ( is_string( $r[ $feld ] ) ) {
						$a[ $ziel ] = $r[ $feld ];
					}
				}
				if ( is_array( $r['kategorien'] ) ) {
					$a['kategorien'] = array_map( 'absint', $r['kategorien'] );
				}
				if ( null !== $r['schlagwoerter'] ) {
					$a['schlagwoerter'] = absint( $r['schlagwoerter'] );
				}
				if ( null !== $r['bild'] ) {
					$a['bild'] = absint( $r['bild'] );
				}
				foreach ( is_array( $r['felder'] ) ? $r['felder'] : array() as $name => $wert ) {
					if ( isset( $a['felder'][ $name ] ) && is_string( $wert ) ) {
						$a['felder'][ $name ] = $wert;
					}
				}
				return new WP_REST_Response( tamil_site_pruefung( $a ) );
			},
			'permission_callback' => static fn( WP_REST_Request $r ): bool => current_user_can( 'edit_post', (int) $r['id'] ),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_pruefung_route' );

function tamil_site_pruefung_editor(): void {
	if ( 'post' !== get_current_screen()->post_type ) {
		return;
	}
	$js = 'assets/redaktion.js';
	wp_enqueue_script( 'tamil-site-redaktion', TAMIL_SITE_URL . $js, array( 'wp-plugins', 'wp-editor', 'wp-element', 'wp-data', 'wp-api-fetch', 'wp-components', 'wp-compose', 'wp-preferences' ), TAMIL_SITE_VERSION . '.' . filemtime( TAMIL_SITE_DIR . $js ), true );
	wp_localize_script(
		'tamil-site-redaktion',
		'tamilSiteRedaktion',
		array(
			'titel'         => __( 'Prüfliste', 'tamil-site' ),
			'vorspann'      => __( 'Vorspann', 'tamil-site' ),
			/* translators: %d: Zahl der Zeichen */
			'vorspannHilfe' => __( 'Zwei, drei Sätze unter der Überschrift, auch auf den Karten und bei Google. Gut sind 80 bis 185 Zeichen, jetzt: %d.', 'tamil-site' ),
			'gut'           => __( 'Alles da. Der Beitrag kann erscheinen.', 'tamil-site' ),
			'fehlt'         => __( 'Fehlt noch', 'tamil-site' ),
			'tipp'          => __( 'Noch besser mit', 'tamil-site' ),
			'laeuft'        => __( 'Wird geprüft …', 'tamil-site' ),
			'schlagwort'    => __( 'Passende Schlagwörter, zum Übernehmen anklicken:', 'tamil-site' ),
			'verweis'       => __( 'Ältere Beiträge zum Thema, noch nicht verlinkt:', 'tamil-site' ),
			'verweisSetzen' => __( 'In den Text setzen', 'tamil-site' ),
			'verweisVor'    => __( 'Mehr dazu:', 'tamil-site' ),
			'fokus'         => __( 'Bildausschnitt', 'tamil-site' ),
			'fokusText'     => __( 'Auf das Wichtigste im Beitragsbild klicken, etwa ein Gesicht. Es bleibt in jeder Karte zu sehen.', 'tamil-site' ),
			'fokusVorschau' => __( 'So schneiden die Karten zu:', 'tamil-site' ),
			'fokusWeg'      => __( 'Auf Standard zurücksetzen', 'tamil-site' ),
			'fokusDa'       => __( 'Gespeichert. Gilt überall, wo dieses Bild steht.', 'tamil-site' ),
			'fokusNicht'    => __( 'Nicht gespeichert. Bitte noch einmal versuchen.', 'tamil-site' ),
			'laeuftFokus'   => __( 'Wird gespeichert …', 'tamil-site' ),
			'entwurf'       => __( 'Entwurf per Link zeigen', 'tamil-site' ),
			'entwurfText'   => __( 'Mit dem Link liest jemand diesen Beitrag ohne Zugang zu WordPress, etwa zur Freigabe. Er gilt sieben Tage und zeigt immer den zuletzt gespeicherten Stand.', 'tamil-site' ),
			'entwurfNeu'    => __( 'Link erstellen', 'tamil-site' ),
			/* translators: %s: Tag und Uhrzeit */
			'entwurfBis'    => __( 'Gültig bis %s Uhr', 'tamil-site' ),
			'entwurfKopie'  => __( 'Link kopieren', 'tamil-site' ),
			'entwurfDa'     => __( 'Kopiert', 'tamil-site' ),
			'entwurfWeg'    => __( 'Link sperren', 'tamil-site' ),
			'entwurfNicht'  => __( 'Das hat nicht geklappt. Bitte den Beitrag speichern und noch einmal versuchen.', 'tamil-site' ),
			'weiter'        => __( 'Weitersagen', 'tamil-site' ),
			'weiterText'    => __( 'Fertige Texte und Bilder für WhatsApp, Instagram und Facebook:', 'tamil-site' ),
			'weiterLink'    => __( 'Weitersagen öffnen', 'tamil-site' ),
			'weiterUrl'     => admin_url( 'edit.php?page=tamil-weitersagen&beitrag=' ),
		)
	);
}
add_action( 'enqueue_block_editor_assets', 'tamil_site_pruefung_editor' );

/* ---- Beitragsliste ----------------------------------------------------------------------- */

/**
 * Spalten „Termin“ und „Prüfliste“.
 *
 * @param array<string,string> $spalten Spalten.
 * @return array<string,string>
 */
function tamil_site_liste_spalten( $spalten ): array {
	$spalten                   = (array) $spalten;
	$spalten['tamil_termin']   = __( 'Termin', 'tamil-site' );
	$spalten['tamil_pruefung'] = __( 'Prüfliste', 'tamil-site' );
	return $spalten;
}
add_filter( 'manage_post_posts_columns', 'tamil_site_liste_spalten' );

function tamil_site_liste_spalte( string $spalte, int $post_id ): void {
	if ( 'tamil_termin' === $spalte ) {
		$datum = (string) get_post_meta( $post_id, 'event_datum', true );
		$ts    = '' !== $datum ? date_create_immutable( $datum, wp_timezone() ) : false;
		echo $ts ? esc_html( wp_date( strlen( $datum ) > 10 ? 'd.m.Y, H:i' : 'd.m.Y', $ts->getTimestamp() ) ) : '<span aria-hidden="true">–</span>';
		$stand = tamil_site_termin_staende()[ (string) get_post_meta( $post_id, 'event_stand', true ) ] ?? '';
		echo $ts && '' !== $stand ? '<br><strong>' . esc_html( $stand ) . '</strong>' : '';
		return;
	}
	$post = 'tamil_pruefung' === $spalte ? get_post( $post_id ) : null;
	if ( ! $post ) {
		return;
	}
	$liste = tamil_site_pruefung( tamil_site_pruefung_angaben( $post ) );
	$kurz  = static fn( string $art ): string => implode( ', ', wp_list_pluck( wp_list_filter( $liste, array( 'art' => $art ) ), 'kurz' ) );
	if ( '' !== $kurz( 'fehlt' ) ) {
		/* translators: %s: fehlende Angaben */
		echo '<strong style="color:#b32d2e">' . esc_html( sprintf( __( 'Fehlt: %s', 'tamil-site' ), $kurz( 'fehlt' ) ) ) . '</strong><br>';
	}
	if ( '' !== $kurz( 'tipp' ) ) {
		echo '<small>' . esc_html( $kurz( 'tipp' ) ) . '</small>';
	}
	if ( ! $liste ) {
		esc_html_e( 'vollständig', 'tamil-site' );
	}
}
add_action( 'manage_post_posts_custom_column', 'tamil_site_liste_spalte', 10, 2 );

/**
 * Platz für die Überschrift: „Autor“ ist ab Werk ausgeblendet (auf der Website steht überall die Redaktion; über
 * „Ansicht anpassen“ kommt die Spalte zurück), und die Titelspalte behält eine Mindestbreite.
 *
 * @param string[]  $versteckt Ausgeblendete Spalten.
 * @param WP_Screen $screen    Ansicht.
 * @return string[]
 */
function tamil_site_liste_versteckt( $versteckt, $screen ): array {
	return 'edit-post' === $screen->id ? array_merge( (array) $versteckt, array( 'author', 'comments' ) ) : (array) $versteckt;
}
add_filter( 'default_hidden_columns', 'tamil_site_liste_versteckt', 10, 2 );

function tamil_site_liste_breiten(): void {
	if ( 'edit-post' === get_current_screen()->id ) {
		echo '<style>@media (min-width:783px){.wp-list-table .column-title{width:30%}.column-tamil_termin{width:9em}.column-tamil_pruefung{width:16%}.column-tamil_radar{width:9em}}</style>';
	}
}
add_action( 'admin_head', 'tamil_site_liste_breiten' );

/**
 * Nach dem Termin sortieren können (Beiträge ohne Termin fallen dabei weg).
 *
 * @param array<string,mixed> $spalten Sortierbare Spalten.
 * @return array<string,mixed>
 */
function tamil_site_liste_sortierbar( $spalten ): array {
	return array_merge( (array) $spalten, array( 'tamil_termin' => array( 'tamil_termin', true ) ) );
}
add_filter( 'manage_edit-post_sortable_columns', 'tamil_site_liste_sortierbar' );

function tamil_site_liste_sortieren( WP_Query $query ): void {
	if ( is_admin() && $query->is_main_query() && 'tamil_termin' === $query->get( 'orderby' ) ) {
		$query->set( 'meta_key', 'event_datum' );
		$query->set( 'orderby', 'meta_value' );
	}
}
add_action( 'pre_get_posts', 'tamil_site_liste_sortieren' );

/* ---- Als Entwurf kopieren ---------------------------------------------------------------- */

/**
 * Link „Als Entwurf kopieren“ unter dem Titel.
 *
 * @param array<string,string> $aktionen Aktionen.
 * @param WP_Post              $post     Beitrag.
 * @return array<string,string>
 */
function tamil_site_kopieren_aktion( $aktionen, $post ): array {
	$aktionen = (array) $aktionen;
	if ( $post instanceof WP_Post && 'post' === $post->post_type && 'trash' !== $post->post_status && current_user_can( 'edit_post', $post->ID ) && current_user_can( 'edit_posts' ) ) {
		$url                      = wp_nonce_url( admin_url( 'admin-post.php?action=tamil_site_kopieren&post=' . $post->ID ), 'tamil_site_kopieren_' . $post->ID );
		$aktionen['tamil_kopier'] = '<a href="' . esc_url( $url ) . '">' . esc_html__( 'Als Entwurf kopieren', 'tamil-site' ) . '</a>';
	}
	return $aktionen;
}
add_filter( 'post_row_actions', 'tamil_site_kopieren_aktion', 10, 2 );

/**
 * Entwurf mit Text, Rubriken, Schlagwörtern, Bild und Angaben eines Beitrags anlegen. Beginn und Ende des Termins
 * bleiben leer, damit kein altes Datum stehen bleibt; Kennungen des Radars und die Kinoliste gehen nicht mit.
 *
 * @return int|WP_Error ID des Entwurfs.
 */
function tamil_site_kopieren( int $post_id ) {
	$post = get_post( $post_id );
	if ( ! $post || 'post' !== $post->post_type ) {
		return new WP_Error( 'tamil_site_kein_beitrag', __( 'Beitrag nicht gefunden.', 'tamil-site' ) );
	}
	$neu = wp_insert_post(
		wp_slash(
			array(
				'post_type'     => 'post',
				'post_status'   => 'draft',
				/* translators: %s: Titel */
				'post_title'    => sprintf( __( '%s (Kopie)', 'tamil-site' ), $post->post_title ),
				'post_content'  => $post->post_content,
				'post_excerpt'  => $post->post_excerpt,
				'post_category' => wp_get_post_categories( $post_id ),
				'tags_input'    => wp_get_post_tags( $post_id, array( 'fields' => 'names' ) ),
			)
		),
		true
	);
	if ( is_wp_error( $neu ) ) {
		return $neu;
	}
	foreach ( array( '_thumbnail_id', 'standfirst', 'ort', 'event_ort', 'event_land', 'event_veranstalter', 'event_preis', 'ticket_url', 'ticket_label', 'bild_credit', 'bild_origin' ) as $feld ) {
		$wert = get_post_meta( $post_id, $feld, true );
		if ( '' !== (string) $wert ) {
			update_post_meta( $neu, $feld, wp_slash( $wert ) );
		}
	}
	return $neu;
}

function tamil_site_kopieren_ausfuehren(): void {
	$id = absint( $_GET['post'] ?? 0 );
	check_admin_referer( 'tamil_site_kopieren_' . $id );
	if ( ! current_user_can( 'edit_post', $id ) || ! current_user_can( 'edit_posts' ) ) {
		wp_die( esc_html__( 'Dafür fehlt die Berechtigung.', 'tamil-site' ), '', array( 'response' => 403 ) );
	}
	$neu = tamil_site_kopieren( $id );
	if ( is_wp_error( $neu ) ) {
		wp_die( esc_html( $neu->get_error_message() ) );
	}
	wp_safe_redirect( admin_url( 'post.php?action=edit&post=' . $neu ) );
	exit;
}
add_action( 'admin_post_tamil_site_kopieren', 'tamil_site_kopieren_ausfuehren' );

/* ---- Übersicht auf der Startseite der Verwaltung ----------------------------------------- */

function tamil_site_uebersicht_anmelden(): void {
	// Werbung für WordPress selbst; die Kästen der Website stehen so ohne Scrollen oben
	remove_action( 'welcome_panel', 'wp_welcome_panel' );
	remove_meta_box( 'dashboard_primary', 'dashboard', 'side' );
	if ( current_user_can( 'edit_others_posts' ) ) {
		wp_add_dashboard_widget( 'tamil_site_uebersicht', __( 'Tamil.de: Was ansteht', 'tamil-site' ), 'tamil_site_uebersicht', null, null, 'normal', 'high' );
	}
}
add_action( 'wp_dashboard_setup', 'tamil_site_uebersicht_anmelden' );

/**
 * Punkte der Übersicht: Text und Ziel. Nur, was es gerade gibt.
 *
 * @return array<int,array{text:string,url:string}>
 */
function tamil_site_uebersicht_punkte(): array {
	$punkte  = array();
	$zaehler = wp_count_posts();
	$liste   = admin_url( 'edit.php' );
	if ( (int) $zaehler->pending ) {
		$punkte[] = array(
			/* translators: %d: Anzahl */
			'text' => sprintf( _n( '%d Beitrag wartet auf die Freigabe', '%d Beiträge warten auf die Freigabe', (int) $zaehler->pending, 'tamil-site' ), (int) $zaehler->pending ),
			'url'  => add_query_arg( 'post_status', 'pending', $liste ),
		);
	}
	if ( (int) $zaehler->future ) {
		$punkte[] = array(
			/* translators: %d: Anzahl */
			'text' => sprintf( _n( '%d Beitrag ist geplant', '%d Beiträge sind geplant', (int) $zaehler->future, 'tamil-site' ), (int) $zaehler->future ),
			'url'  => add_query_arg( 'post_status', 'future', $liste ),
		);
	}
	// Verpasste Zeitpunkte: Der Auslöser von WordPress hängt am Besucherverkehr.
	$verpasst = get_posts(
		array(
			'post_status'    => 'future',
			'posts_per_page' => 20,
			'fields'         => 'ids',
			'date_query'     => array(
				array(
					'column' => 'post_date_gmt',
					'before' => gmdate( 'Y-m-d H:i:s', time() - 10 * MINUTE_IN_SECONDS ),
				),
			),
		)
	);
	if ( $verpasst ) {
		$punkte[] = array(
			/* translators: %d: Anzahl */
			'text' => sprintf( _n( '%d geplanter Beitrag ist nicht erschienen, obwohl die Zeit vorbei ist', '%d geplante Beiträge sind nicht erschienen, obwohl die Zeit vorbei ist', count( $verpasst ), 'tamil-site' ), count( $verpasst ) ),
			'url'  => add_query_arg( 'post_status', 'future', $liste ),
		);
	}
	$letzte  = get_posts(
		array(
			'post_status'    => 'publish',
			'posts_per_page' => 30,
			'date_query'     => array( array( 'after' => '30 days ago' ) ),
		)
	);
	$lueckig = array_filter( $letzte, static fn( WP_Post $p ): bool => (bool) wp_list_filter( tamil_site_pruefung( tamil_site_pruefung_angaben( $p ) ), array( 'art' => 'fehlt' ) ) );
	if ( $lueckig ) {
		$punkte[] = array(
			/* translators: %d: Anzahl */
			'text' => sprintf( _n( '%d neuer Beitrag hat Lücken (Spalte „Prüfliste“)', '%d neue Beiträge haben Lücken (Spalte „Prüfliste“)', count( $lueckig ), 'tamil-site' ), count( $lueckig ) ),
			'url'  => add_query_arg( 'post_status', 'publish', $liste ),
		);
	}
	$termine = count( tamil_site_termine_sicher( 200 ) );
	if ( ! $termine ) {
		$punkte[] = array(
			'text' => __( 'Im Kalender steht kein kommender Termin', 'tamil-site' ),
			'url'  => admin_url( 'post-new.php' ),
		);
	}
	/**
	 * Punkte der Übersicht ergänzen.
	 *
	 * @param array<int,array{text:string,url:string}> $punkte Punkte.
	 */
	return (array) apply_filters( 'tamil_site_uebersicht', $punkte );
}

function tamil_site_uebersicht(): void {
	$punkte = tamil_site_uebersicht_punkte();
	if ( ! $punkte ) {
		echo '<p>' . esc_html__( 'Nichts offen.', 'tamil-site' ) . '</p>';
	} else {
		echo '<ul>';
		foreach ( $punkte as $p ) {
			printf( '<li><a href="%s">%s</a></li>', esc_url( $p['url'] ), esc_html( $p['text'] ) );
		}
		echo '</ul>';
	}
	printf( '<p><a href="%s">%s</a></p>', esc_url( admin_url( 'edit.php?page=tamil-anleitung' ) ), esc_html__( 'Anleitung: was es gibt und wo es steht', 'tamil-site' ) );
}
