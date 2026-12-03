<?php
/**
 * Anreißer im Nachrichten-Layout (Theme 4.0.0, Bauvorgabe design/richtungen/satellex/vorgabe.md): Titel stehen unter
 * oder neben dem Bild, nicht mehr im Bild (Luis, 3.12.2026; hebt „Titel im Bild“ vom 20.11.2026 auf). Jeder Anreißer
 * ist ein einziger Link (a.anr) um Bild und Text; Bilder füllen ihren Rahmen (object-fit: cover), Nachweise sammelt
 * der Fuß.
 *
 * Kartenarten (tamil_karte(), Attribut data-karte): „aufmacher“ (Bild links, Text daneben), „oben“ (Bild oben, Schild
 * auf dem Bild, Datum und Titel darunter), „links“ (Bild links, Text rechts), „mini“ (kleines quadratisches Bild,
 * Datum und Titel daneben), „text“ (reine Textzeile ohne Bild, ausdrücklich so gekennzeichnet) und „gross“ (großes
 * Bild, Datum und großer Titel darunter). Schrift steht nie auf einem Bild (Luis, 3.12.2026: „Die Schrift muss einzeln
 * sein“): Auf dem Bild stehen nur das Rubrik-Schild, das Schild „Symbolbild“ und der Punktbogen.
 *
 * Jede Bildkarte holt ihr Bild aus tamil_bild() (inc/bildkette.php): eigenes Foto, Bild aus dem Text oder Symbolbild
 * aus dem Rubrik-Pool, mit Punktbogen unten rechts und, wenn nötig, dem Schild „Symbolbild“. Die älteren Namen
 * tamil_anr_imbild(), tamil_anr_stueck(), tamil_anr_zeile() und tamil_zeilen() bleiben als Aufrufe von tamil_karte().
 */

defined( 'ABSPATH' ) || exit;

/**
 * Alternativtext eines Beitragsbilds: der Text aus der Mediathek, leer, wenn er nur den Titel wiederholt (der Titel
 * steht im selben Link).
 */
function tamil_bild_alt( int $post_id ): string {
	$alt = trim( (string) get_post_meta( (int) get_post_thumbnail_id( $post_id ), '_wp_attachment_image_alt', true ) );
	return wp_strip_all_tags( get_the_title( $post_id ) ) === $alt ? '' : $alt;
}

/**
 * Metazeile mit dem Datum (klein, grau, Kalender-Zeichen per CSS). Die Rubrik steht als Schild an der Karte.
 *
 * @param array<string,mixed> $opt { @type int $ts anderer Zeitpunkt. }
 */
function tamil_meta( int $post_id, array $opt = array() ): string {
	$ts = (int) ( $opt['ts'] ?? get_post_timestamp( $post_id ) );
	return sprintf(
		'<p class="meta"><time datetime="%1$s">%2$s</time></p>',
		esc_attr( wp_date( 'Y-m-d', $ts ) ),
		esc_html( wp_date( 'j. F Y', $ts ) )
	);
}

/**
 * Rubrik-Schild eines Beitrags (klein, dunkel, weiße Schrift); leer ohne Rubrik.
 */
function tamil_schild( int $post_id ): string {
	$kat = tamil_hauptkategorie( $post_id );
	return $kat ? '<span class="schild">' . esc_html( $kat->name ) . '</span>' : '';
}

/**
 * Titel eines Beitrags für Anreißer (escapt, tamilische Wörter mit lang="ta").
 */
function tamil_titel( int $post_id ): string {
	return tamil_text( get_the_title( $post_id ) );
}

/**
 * Überschriftenebene prüfen.
 */
function tamil_ebene( string $ebene, string $sonst = 'h3' ): string {
	return in_array( $ebene, array( 'h2', 'h3', 'h4' ), true ) ? $ebene : $sonst;
}

/**
 * Kurzer Vorspann für Karten: ganze Sätze bis etwa 130 Zeichen; nur ein überlanger erster Satz wird an einer
 * Wortgrenze gekürzt (kein abgeschnittenes Datum, kein Schnitt mitten im Wort).
 */
function tamil_vorspann_kurz( int $post_id ): string {
	$kurz = tamil_saetze_bis( tamil_standfirst( $post_id ), 130 );
	return mb_strlen( $kurz ) > 150 ? wp_trim_words( $kurz, 20, ' …' ) : $kurz;
}

/**
 * Formatklasse und sizes-Angabe je Kartenart.
 *
 * @return array{rahmen:string,sizes:string}
 */
function tamil_karte_masse( string $art ): array {
	$masse = array(
		'aufmacher' => array( 'r43', '(min-width: 1024px) 482px, (min-width: 600px) calc(100vw - 48px), calc(100vw - 32px)' ),
		'oben'      => array( 'r54', '(min-width: 1024px) 384px, (min-width: 600px) calc(50vw - 36px), calc(100vw - 32px)' ),
		'links'     => array( 'r54', '(min-width: 600px) 300px, 120px' ),
		'mini'      => array( 'r11', '112px' ),
		'gross'     => array( 'r65', '(min-width: 1024px) 588px, (min-width: 600px) calc(100vw - 48px), calc(100vw - 32px)' ),
	);
	$m     = $masse[ $art ] ?? $masse['oben'];
	return array(
		'rahmen' => $m[0],
		'sizes'  => $m[1],
	);
}

/**
 * Eine Karte (Anreißer) in einer der Kartenarten.
 *
 * @param array<string,mixed> $opt {
 *     @type string      $art      aufmacher, oben (Standard), links, mini, text oder gross.
 *     @type string      $tag      äußeres Element: article (Standard) oder li.
 *     @type string      $klasse   weitere Klassen des äußeren Elements.
 *     @type string      $attr     weitere Attribute des äußeren Elements (escapt, etwa data-land für Filter).
 *     @type string      $rahmen   Formatklasse des Bildrahmens (sonst je Art).
 *     @type string      $ebene    h2, h3 oder h4.
 *     @type bool|string $vorspann true (ganze Sätze bis 260 Zeichen) oder „kurz“.
 *     @type bool        $rubrik   Rubrik-Schild zeigen (Standard ja; nein in Blöcken, deren Titel die Rubrik nennt).
 *     @type int         $ts       anderer Zeitpunkt für das Datum.
 *     @type string      $dach     eigene Metazeile statt des Datums (escaptes HTML, etwa das Datum eines Termins).
 *     @type string      $schild   eigener Text des Schilds statt der Rubrik.
 *     @type string      $titel    eigener Titel (reiner Text) statt des Beitragstitels (etwa der Filmname).
 *     @type string      $zusatz   Angaben unter dem Titel (escaptes HTML, etwa Ort und Eintritt eines Termins).
 *     @type string      $markiere Suchwort, das in Titel und Vorspann hervorgehoben wird.
 *     @type string      $sizes, @type bool $eager, @type bool $niedrig (siehe tamil_bild()).
 * }
 */
function tamil_karte( int $post_id, array $opt = array() ): string {
	$art    = (string) ( $opt['art'] ?? 'oben' );
	$art    = in_array( $art, array( 'aufmacher', 'oben', 'links', 'mini', 'text', 'gross' ), true ) ? $art : 'oben';
	$tag    = 'li' === ( $opt['tag'] ?? '' ) ? 'li' : 'article';
	$masse  = tamil_karte_masse( $art );
	$wort   = (string) ( $opt['markiere'] ?? '' );
	$ebene  = tamil_ebene( (string) ( $opt['ebene'] ?? 'h3' ) );
	$meta   = isset( $opt['dach'] ) ? (string) $opt['dach'] : tamil_meta( $post_id, ! empty( $opt['ts'] ) ? array( 'ts' => (int) $opt['ts'] ) : array() );
	$schild = '';
	if ( $opt['rubrik'] ?? true ) {
		$schild = isset( $opt['schild'] ) ? ( '' !== (string) $opt['schild'] ? '<span class="schild">' . esc_html( (string) $opt['schild'] ) . '</span>' : '' ) : tamil_schild( $post_id );
	}
	$titel = isset( $opt['titel'] ) ? esc_html( (string) $opt['titel'] ) : tamil_titel( $post_id );
	$titel = sprintf( '<%1$s class="titel">%2$s</%1$s>', $ebene, tamil_markiere( $titel, $wort ) );
	$vor   = '';
	if ( 'kurz' === ( $opt['vorspann'] ?? false ) ) {
		$vor = tamil_vorspann_kurz( $post_id );
	} elseif ( ! empty( $opt['vorspann'] ) ) {
		$vor = tamil_ganze_saetze( tamil_saetze_bis( tamil_standfirst( $post_id ), 260 ) );
	}
	$vor    = '' !== trim( $vor ) ? '<p class="vorspann">' . tamil_markiere( tamil_text( $vor ), $wort ) . '</p>' : '';
	$zusatz = (string) ( $opt['zusatz'] ?? '' );
	$bild   = 'text' === $art ? '' : tamil_bild(
		$post_id,
		array(
			'sizes'   => (string) ( $opt['sizes'] ?? $masse['sizes'] ),
			'eager'   => ! empty( $opt['eager'] ),
			'niedrig' => ! empty( $opt['niedrig'] ),
		)
	);
	$rahmen = '<div class="rahmen ' . esc_attr( (string) ( $opt['rahmen'] ?? $masse['rahmen'] ) ) . '">' . $bild;

	if ( 'text' === $art ) {
		$innen = '<div class="karte__text">' . $schild . $titel . $vor . $meta . $zusatz . '</div>';
	} elseif ( 'aufmacher' === $art ) {
		$innen = $rahmen . $schild . '</div><div class="karte__text">' . $titel . $vor . $meta . $zusatz . '</div>';
	} elseif ( 'mini' === $art ) {
		$innen = $rahmen . '</div><div class="karte__text">' . $meta . $titel . '</div>';
	} else {
		$innen = $rahmen . $schild . '</div><div class="karte__text">' . $meta . $titel . $vor . $zusatz . '</div>';
	}
	return sprintf(
		'<%1$s class="%2$s" data-karte="%3$s"%4$s><a class="anr" href="%5$s">%6$s</a></%1$s>',
		$tag,
		esc_attr( trim( 'karte karte--' . $art . ' ' . (string) ( $opt['klasse'] ?? '' ) ) ),
		esc_attr( $art ),
		(string) ( $opt['attr'] ?? '' ),
		esc_url( (string) ( $opt['link'] ?? get_permalink( $post_id ) ) ),
		$innen
	);
}

/**
 * Älterer Name von tamil_karte() (bis 3.x eine Karte mit dem Titel im Foto; der Titel steht jetzt nie im Bild): die Klasse „aufmacher“ ergibt die Art
 * „aufmacher“, sonst gilt $opt['art'] bzw. „oben“.
 *
 * @param array<string,mixed> $opt Wie tamil_karte().
 */
function tamil_anr_imbild( int $post_id, array $opt = array() ): string {
	if ( ! isset( $opt['art'] ) && str_contains( ' ' . (string) ( $opt['klasse'] ?? '' ) . ' ', ' aufmacher ' ) ) {
		$opt['art'] = 'aufmacher';
	}
	unset( $opt['rahmen'] );
	return tamil_karte( $post_id, $opt );
}

/**
 * Nebenstück („Weiterlesen“): Karte mit Bild oben und kurzem Vorspann.
 *
 * @param array<string,mixed> $opt Wie tamil_karte().
 */
function tamil_anr_stueck( int $post_id, array $opt = array() ): string {
	return tamil_karte( $post_id, array_merge( array( 'niedrig' => true ), $opt ) );
}

/**
 * Eintrag einer Liste (Rubrik, Suche, Archive, Termine, Production, 404) als <li>.
 *
 * @param array<string,mixed> $opt Wie tamil_karte(); „vorspann“ wahr ergibt den kurzen Vorspann.
 */
function tamil_anr_zeile( int $post_id, array $opt = array() ): string {
	$opt['tag']      = 'li';
	$opt['vorspann'] = ! empty( $opt['vorspann'] ) ? 'kurz' : false;
	$opt['niedrig']  = empty( $opt['eager'] );
	return tamil_karte( $post_id, $opt );
}

/**
 * Suchwort in schon escaptem HTML mit <mark> hervorheben (nur im Text, nie in Tags oder Attributen).
 */
function tamil_markiere( string $html, string $wort ): string {
	$wort = trim( $wort );
	if ( mb_strlen( $wort ) < 2 ) {
		return $html;
	}
	$muster = '/' . preg_quote( esc_html( $wort ), '/' ) . '/iu';
	$teile  = preg_split( '/(<[^>]*>)/u', $html, -1, PREG_SPLIT_DELIM_CAPTURE );
	if ( ! is_array( $teile ) ) {
		return $html;
	}
	foreach ( $teile as $i => $teil ) {
		if ( '' !== $teil && '<' !== $teil[0] ) {
			$teile[ $i ] = (string) preg_replace( $muster, '<mark>$0</mark>', $teil );
		}
	}
	return implode( '', $teile );
}

/**
 * Liste von Beiträgen (Rubrik, Suche, Archive, Production, 404, Kinojahr): als Raster (Art „oben“: Handy eine Spalte,
 * Tablet zwei, Desktop drei) oder als Liste untereinander (Art „links“: Bild links, Text rechts).
 *
 * @param int[]               $ids Beiträge.
 * @param array<string,mixed> $opt wie tamil_anr_zeile(), dazu @type bool $erste_eager die erste Karte sofort laden
 *                                 (Liste im ersten Bildschirm).
 */
function tamil_zeilen( array $ids, array $opt = array() ): string {
	$opt  = array_merge(
		array(
			'vorspann' => true,
			'art'      => 'oben',
		),
		$opt
	);
	$html = '<ul class="' . ( 'links' === $opt['art'] ? 'liste' : 'raster' ) . '">';
	foreach ( array_values( $ids ) as $i => $id ) {
		$html .= tamil_anr_zeile( (int) $id, array_merge( $opt, array( 'eager' => 0 === $i && ! empty( $opt['erste_eager'] ) ) ) );
	}
	return $html . '</ul>';
}

/**
 * Listen im Seiteninhalt, deren Punkte nur je einen Link auf einen Beitrag dieser Website enthalten (etwa „Die
 * Konzerte im Archiv“ auf /production/), als Kartenraster mit Bild ausgeben (Bilderpflicht, Tippflächen). Andere Listen
 * bleiben, wie sie sind; Beiträge aus $ohne (stehen auf der Seite schon) fallen aus der Liste.
 *
 * @param int[] $ohne Beiträge, die schon gezeigt werden.
 */
function tamil_beitragslisten_mit_bild( string $html, array $ohne = array() ): string {
	if ( ! str_contains( $html, '<ul' ) ) {
		return $html;
	}
	$neu = preg_replace_callback(
		'#<ul\b[^>]*>(.*?)</ul>#is',
		static function ( array $m ) use ( $ohne ): string {
			if ( ! preg_match_all( '#<li\b[^>]*>(.*?)</li>#is', $m[1], $punkte ) ) {
				return $m[0];
			}
			$ids = array();
			foreach ( $punkte[1] as $punkt ) {
				if ( 1 !== preg_match_all( '#<a\b[^>]*\shref\s*=\s*(["\'])([^"\']+)\1#i', $punkt, $links ) || '' !== trim( wp_strip_all_tags( (string) preg_replace( '#<a\b.*?</a>#is', '', $punkt ) ) ) ) {
					return $m[0]; // mehr als ein Link oder Text neben dem Link: eine normale Liste
				}
				$url = html_entity_decode( $links[2][0], ENT_QUOTES );
				$id  = url_to_postid( str_starts_with( $url, '/' ) ? home_url( $url ) : $url );
				if ( ! $id || 'post' !== get_post_type( $id ) || 'publish' !== get_post_status( $id ) ) {
					return $m[0];
				}
				$ids[] = $id;
			}
			$ids = array_values( array_diff( array_unique( $ids ), array_map( 'intval', $ohne ) ) );
			return $ids ? tamil_zeilen( $ids, array( 'rubrik' => false ) ) : '';
		},
		$html
	);
	return is_string( $neu ) ? $neu : $html;
}

/**
 * Rubriken als schlichte Linkzeile (bis 3.x Bildkacheln; im Nachrichten-Layout reine Navigation ohne Bild).
 *
 * @param array<int,array{label:string,url:string,slug:string,bild:int}> $kacheln Rubriken.
 */
function tamil_kacheln( array $kacheln, string $label ): string {
	if ( ! $kacheln ) {
		return '';
	}
	$html = '<nav class="rubriklinks" aria-label="' . esc_attr( $label ) . '"><p class="rubriklinks__titel">' . esc_html( $label ) . '</p><ul>';
	foreach ( $kacheln as $k ) {
		$html .= sprintf( '<li><a href="%1$s">%2$s</a></li>', esc_url( $k['url'] ), esc_html( $k['label'] ) );
	}
	return $html . '</ul></nav>';
}

/**
 * Karte „Im Kino“: Bild des Films oben, Schild „Kino“, Zahl der Kinos als Metazeile, Filmname als Titel, die Städte
 * darunter (Startseite „Diese Woche“, „Tamil in meiner Stadt“, Kino „Im Programm“).
 *
 * @param array<string,mixed> $f      Ergebnis von tamil_kino_film(); mit „zahl_text“ steht dieser Text statt „N Kinos“.
 * @param bool                $sofort Bild sofort und vorrangig laden (erste Karte im ersten Bildschirm).
 */
function tamil_grafik_kino( array $f, string $ebene = 'h3', bool $sofort = false ): string {
	$laender = array_unique( array_filter( array_map( static fn( $k ) => (string) ( $k['land'] ?? '' ), (array) ( $f['fakten']['kinos'] ?? array() ) ) ) );
	$namen   = array(
		'DE' => __( 'in Deutschland', 'tamil' ),
		'AT' => __( 'in Österreich', 'tamil' ),
		'CH' => __( 'in der Schweiz', 'tamil' ),
	);
	$wo      = 1 === count( $laender ) && isset( $namen[ reset( $laender ) ] ) ? ' ' . $namen[ reset( $laender ) ] : '';
	/* translators: %d: Anzahl der Kinos */
	$zahl = sprintf( _n( '%d Kino', '%d Kinos', (int) $f['kinos'], 'tamil' ), (int) $f['kinos'] ) . $wo;
	// „Tamil in meiner Stadt“ zählt nur Kinos mit Vorstellung ab heute und sagt das selbst (inc/stadt.php)
	$zahl = '' !== trim( (string) ( $f['zahl_text'] ?? '' ) ) ? (string) $f['zahl_text'] : $zahl;
	return tamil_karte(
		(int) $f['post'],
		array(
			'tag'    => 'li',
			'klasse' => 'grafik',
			'attr'   => ' data-grafik="kino"',
			'ebene'  => $ebene,
			'link'   => (string) $f['link'],
			'titel'  => (string) $f['film'],
			'dach'   => '<p class="meta meta--zahl"><span>' . esc_html( $zahl ) . '</span></p>',
			'zusatz' => $f['staedte'] ? '<p class="karte__angaben">' . esc_html( tamil_staedte_kurz( $f['staedte'] ) ) . '</p>' : '',
			'eager'  => $sofort,
		)
	);
}

/**
 * Angaben eines Termins für Kacheln und Zeilen: Datum mit Uhrzeit und Ende, Ort, Veranstalter, Eintritt.
 *
 * @param array<string,string> $e Ergebnis von tamil_site_event().
 * @return array{datum:string,iso:string,orte:string,eintritt:string,stadt:string,land:string}
 */
function tamil_termin_angaben( int $post_id, array $e ): array {
	$start = date_create_immutable( (string) $e['datum'], wp_timezone() );
	$orte  = array_filter(
		array(
			tamil_ort_kurz( (string) $e['ort'] ),
			tamil_wer_kurz( (string) $e['veranstalter'], get_the_title( $post_id ), (string) $e['ort'] ),
		)
	);
	$preis = trim( (string) ( $e['preis'] ?? '' ) );
	return array(
		'datum'    => tamil_termin_text( (string) $e['datum'], (string) $e['ende'] ),
		'iso'      => $start ? $start->format( 'Y-m-d' ) : '',
		'orte'     => implode( ', ', $orte ),
		/* translators: %s: Eintrittspreis */
		'eintritt' => '' !== $preis ? sprintf( __( 'Eintritt: %s', 'tamil' ), $preis ) : '',
		'stadt'    => tamil_ort_kurz( (string) $e['ort'] ),
		'land'     => strtoupper( trim( (string) ( $e['land'] ?? '' ) ) ),
	);
}

/**
 * Karte „Termin“: Bild oben, Datum des Termins als Metazeile, Titel, Ort und Eintritt darunter, auf Wunsch ein Satz.
 *
 * @param bool $text   Vorspann unter dem Titel.
 * @param bool $sofort Bild sofort und vorrangig laden (erste Karte im ersten Bildschirm, etwa „Ab heute“ auf /events/).
 */
function tamil_grafik_termin( int $post_id, string $ebene = 'h3', bool $text = true, bool $sofort = false ): string {
	$e = function_exists( 'tamil_site_event' ) ? tamil_site_event( $post_id ) : array();
	if ( ! $e ) {
		return '';
	}
	$a     = tamil_termin_angaben( $post_id, $e );
	$datum = '' !== $a['iso'] ? '<time datetime="' . esc_attr( $a['iso'] ) . '">' . esc_html( $a['datum'] ) . '</time>' : '<span>' . esc_html( $a['datum'] ) . '</span>';
	$unter = implode( '. ', array_filter( array( $a['orte'], $a['eintritt'] ) ) );
	return tamil_karte(
		$post_id,
		array(
			'tag'    => 'li',
			'klasse' => 'grafik',
			'attr'   => ' data-grafik="termin"',
			'ebene'  => $ebene,
			'dach'   => '<p class="meta">' . $datum . '</p>',
			'zusatz' => ( '' !== $unter ? '<p class="karte__angaben">' . esc_html( $unter ) . '</p>' : '' ) . ( $text ? '<p class="vorspann">' . tamil_text( wp_trim_words( tamil_standfirst( $post_id ), 28, ' …' ) ) . '</p>' : '' ),
			'eager'  => $sofort,
		)
	);
}

/**
 * Leerzustand ohne Beitrag („Diese Woche“, Kino und Termine): Symbolbild der Rubrik, Titel, Satz, Ziel. Kein
 * Beitrags-Anreißer (data-karte="leer").
 */
function tamil_grafik_leer( string $titel, string $satz, string $url, string $rubrik = 'events', string $ebene = 'h3' ): string {
	$ebene = tamil_ebene( $ebene );
	return sprintf(
		'<li class="karte karte--oben grafik grafik--leer" data-karte="leer"><a class="anr" href="%1$s"><div class="rahmen r54">%5$s</div><div class="karte__text"><%2$s class="titel">%3$s</%2$s><p class="karte__angaben">%4$s</p></div></a></li>',
		esc_url( $url ),
		$ebene,
		esc_html( $titel ),
		esc_html( $satz ),
		tamil_pool_img(
			$rubrik,
			array(
				'n'     => 1,
				'sizes' => '(min-width: 1024px) 384px, (min-width: 600px) 50vw, 100vw',
			)
		)
	);
}
