<?php
/**
 * Termin eines Beitrags (Felder „Vorspann und Termin“) als Kasten ohne Kasten: Linie in Titan Red oben, Titel, Angaben
 * Zeile für Zeile, darunter Tickets, Weitersagen und der Weg zu allen Terminen.
 *
 * @var array $args { @type int $post, @type array $event }
 */

defined( 'ABSPATH' ) || exit;

$tamil_id      = (int) $args['post'];
$tamil_e       = $args['event'];
$tamil_laender = array(
	'DE'   => __( 'Deutschland', 'tamil' ),
	'AT'   => __( 'Österreich', 'tamil' ),
	'CH'   => __( 'Schweiz', 'tamil' ),
	'DACH' => __( 'Deutschland, Österreich und Schweiz', 'tamil' ),
);
$tamil_angaben = array_filter(
	array(
		__( 'Wann', 'tamil' )         => tamil_termin_text( (string) $tamil_e['datum'], (string) $tamil_e['ende'] ),
		__( 'Wo', 'tamil' )           => trim( (string) $tamil_e['ort'] ),
		__( 'Veranstalter', 'tamil' ) => trim( (string) $tamil_e['veranstalter'] ),
		__( 'Land', 'tamil' )         => $tamil_laender[ $tamil_e['land'] ] ?? '',
		__( 'Preis', 'tamil' )        => trim( (string) $tamil_e['preis'] ),
	)
);
$tamil_titel   = get_the_title( $tamil_id );
$tamil_vorbei  = substr( (string) $tamil_e['datum'], 0, 10 ) < current_time( 'Y-m-d' ) && ( '' === (string) $tamil_e['ende'] || substr( (string) $tamil_e['ende'], 0, 10 ) < current_time( 'Y-m-d' ) );
$tamil_stand   = tamil_termin_stand( $tamil_e );
$tamil_ics     = function_exists( 'tamil_site_kalender_url' ) ? tamil_site_kalender_url( $tamil_id ) : '';
// Karte nur mit Halle und Stadt („Festhalle, 60327 Frankfurt“); sie öffnet erst beim Antippen, geladen wird vorher nichts
$tamil_ort   = trim( (string) $tamil_e['ort'] );
$tamil_karte = ! $tamil_vorbei && '' === $tamil_stand && str_contains( $tamil_ort, ',' ) && __( 'Ort folgt', 'tamil' ) !== tamil_ort_kurz( $tamil_ort ) ? 'https://www.google.com/maps/search/?api=1&query=' . rawurlencode( $tamil_ort ) : '';
// Seite der Stadt, wenn dort außer diesem Termin noch etwas ansteht
$tamil_mehr = array_filter(
	array_intersect_key( tamil_staedte_aktuell(), tamil_stadt_namen( tamil_ort_kurz( $tamil_ort ) ) ),
	static fn( array $s ): bool => $s['filme'] || array_diff( $s['termine'], array( $tamil_id ) )
);
?>
<section class="termin-box" aria-labelledby="termin-titel">
	<h2 class="termin-box__titel" id="termin-titel"><?php echo esc_html( '' !== $tamil_stand ? $tamil_stand : ( $tamil_vorbei ? __( 'Termin (vorbei)', 'tamil' ) : __( 'Termin', 'tamil' ) ) ); ?></h2>
	<dl class="angaben">
		<?php foreach ( $tamil_angaben as $tamil_label => $tamil_wert ) : ?>
			<div><dt><?php echo esc_html( $tamil_label ); ?></dt><dd><?php echo esc_html( $tamil_wert ); ?></dd></div>
		<?php endforeach; ?>
	</dl>
	<p class="aktionen">
		<?php if ( ! empty( $tamil_e['ticket_url'] ) && ! $tamil_vorbei && '' === $tamil_stand ) : ?>
			<a class="textlink" href="<?php echo esc_url( $tamil_e['ticket_url'] ); ?>" target="_blank" rel="noopener nofollow"><?php echo esc_html( '' !== (string) $tamil_e['ticket_label'] ? $tamil_e['ticket_label'] : __( 'Tickets', 'tamil' ) ); ?></a>
		<?php endif; ?>
		<?php if ( '' !== $tamil_ics ) : ?>
			<a class="textlink" href="<?php echo esc_url( $tamil_ics ); ?>" rel="nofollow"><?php esc_html_e( 'In den Kalender', 'tamil' ); ?></a>
		<?php endif; ?>
		<a class="textlink" href="<?php echo esc_url( tamil_wa_teilen( ( '' !== $tamil_stand ? $tamil_stand . ': ' : '' ) . $tamil_titel . ', ' . tamil_termin_text( (string) $tamil_e['datum'], (string) $tamil_e['ende'] ), (string) get_permalink( $tamil_id ) ) ); ?>"><?php esc_html_e( 'Per WhatsApp schicken', 'tamil' ); ?></a>
		<?php if ( '' !== $tamil_karte ) : ?>
			<a class="textlink" href="<?php echo esc_url( $tamil_karte ); ?>" target="_blank" rel="noopener nofollow"><?php esc_html_e( 'Auf der Karte', 'tamil' ); ?></a>
		<?php endif; ?>
		<?php if ( $tamil_mehr ) : ?>
			<?php /* translators: %s: Stadt */ ?>
			<a class="textlink" href="<?php echo esc_url( tamil_stadt_url( (string) key( $tamil_mehr ) ) ); ?>"><?php echo esc_html( sprintf( __( 'Mehr in %s', 'tamil' ), current( $tamil_mehr )['name'] ) ); ?></a>
		<?php endif; ?>
		<a class="textlink" href="<?php echo esc_url( tamil_rubrik( 'events' )['url'] ); ?>"><?php esc_html_e( 'Alle Termine', 'tamil' ); ?></a>
	</p>
	<p class="termin-box__hinweis"><?php esc_html_e( 'Angaben ohne Gewähr, bitte beim Veranstalter prüfen.', 'tamil' ); ?></p>
</section>
