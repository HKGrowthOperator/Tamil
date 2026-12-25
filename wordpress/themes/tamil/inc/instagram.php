<?php
/**
 * Instagram-Bibliothek: Karten für Reels und Beiträge. Die Daten kommen aus dem Plugin tamil-site
 * (includes/instagram.php); ohne Plugin, Schalter oder Inhalte gibt es nichts zu zeigen.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Gibt es Einträge in der Bibliothek?
 */
function tamil_ig_da(): bool {
	return function_exists( 'tamil_site_ig_anzahl' ) && array_sum( tamil_site_ig_anzahl() ) > 0;
}

/**
 * Karte: Vorschaubild im Hochformat 9 : 16 mit Datum und Titel im Bild. Der Verweis führt ohne Skript zu Instagram; mit
 * Skript öffnet er das Abspielfeld (app.js), erst dann gehen Daten an Instagram.
 *
 * @param array{ebene?:string,eager?:bool} $opt Überschriftenebene, erstes Bild sofort laden.
 */
function tamil_ig_karte( int $id, array $opt = array() ): string {
	$link = (string) get_post_meta( $id, '_tamil_ig_link', true );
	$bild = (int) get_post_thumbnail_id( $id );
	if ( '' === $link || ! $bild ) {
		return '';
	}
	$reel  = 'reel' === get_post_meta( $id, '_tamil_ig_art', true );
	$ebene = tamil_ebene( (string) ( $opt['ebene'] ?? 'h2' ) );
	$img   = wp_get_attachment_image(
		$bild,
		'large',
		false,
		array(
			'alt'     => '', // der Titel steht als Text im Bild
			'sizes'   => '(min-width: 1024px) 290px, (min-width: 600px) 33vw, 50vw',
			'loading' => empty( $opt['eager'] ) ? 'lazy' : 'eager',
		)
	);
	return sprintf(
		'<article class="karte ig"><a class="anr imbild-anr" href="%1$s" target="_blank" rel="noopener" data-ig="%1$sembed/"><div class="rahmen r916">%2$s%3$s<div class="imbild"><p class="meta">%4$s<time datetime="%5$s">%6$s</time></p><%7$s class="titel">%8$s</%7$s></div>%9$s</div></a></article>',
		esc_url( $link ),
		$img,
		$reel ? '<span class="ig__play" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg></span>' : '',
		$reel ? '<span class="nur-vorlesen">' . esc_html__( 'Reel abspielen, ', 'tamil' ) . '</span>' : '<span class="nur-vorlesen">' . esc_html__( 'Instagram-Beitrag, ', 'tamil' ) . '</span>',
		esc_attr( (string) get_the_date( 'Y-m-d', $id ) ),
		esc_html( (string) get_the_date( 'j. F Y', $id ) ),
		$ebene,
		tamil_titel( $id ),
		tamil_signatur_ecke_html( 'dunkel' )
	);
}

/**
 * Titel des Archivs: „Reels“ statt des Namens des Inhaltstyps.
 *
 * @param string $titel Titel.
 * @param string $typ   Inhaltstyp.
 */
function tamil_ig_archivtitel( $titel, $typ ) {
	return 'tamil_ig' === $typ ? __( 'Reels und Beiträge auf Instagram', 'tamil' ) : $titel;
}
add_filter( 'post_type_archive_title', 'tamil_ig_archivtitel', 10, 2 );
