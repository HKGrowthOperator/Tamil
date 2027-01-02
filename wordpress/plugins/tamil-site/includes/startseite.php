<?php
/**
 * Beiträge → Startseite: Die Redaktion legt selbst fest, was im großen Aufmacher und in den Top-Meldungen steht, ohne
 * Customizer und ohne Beitrags-ID. Was frei bleibt, füllt die Website wie bisher von selbst. Jeder gesetzte Platz hat
 * ein Ablaufdatum, damit nie ein altes Stück stehen bleibt. Ein geplanter Beitrag kann vorab gesetzt werden; er rückt
 * mit dem Erscheinen auf seinen Platz. Das Theme liest die Plätze über den Filter „tamil_start_gesetzt“
 * (inc/queries.php, tamil_start_auswahl()).
 */

defined( 'ABSPATH' ) || exit;

/** Option: array( 'hero' => array( Platz => array( 'id' => int, 'bis' => 'JJJJ-MM-TT' ) ), 'top' => … ), Plätze ab 0. */
const TAMIL_SITE_START = 'tamil_site_startseite';

/** So viele Tage steht ein gesetzter Beitrag ohne eigenes Datum. */
const TAMIL_SITE_START_TAGE = 7;

/**
 * Bereiche mit ihrer Zahl der Plätze (wie in der Startseite des Themes).
 *
 * @return array<string,int>
 */
function tamil_site_start_bereiche(): array {
	return array(
		'hero' => defined( 'TAMIL_HERO_ANZAHL' ) ? (int) TAMIL_HERO_ANZAHL : 5,
		'top'  => 3,
	);
}

/**
 * Gespeicherte Plätze, die noch gelten (Beitrag vorhanden, Datum nicht vorbei).
 *
 * @return array<string,array<int,array{id:int,bis:string}>>
 */
function tamil_site_start_plaetze(): array {
	$roh   = (array) get_option( TAMIL_SITE_START, array() );
	$heute = current_time( 'Y-m-d' );
	$aus   = array();
	foreach ( tamil_site_start_bereiche() as $bereich => $zahl ) {
		$aus[ $bereich ] = array();
		for ( $i = 0; $i < $zahl; $i++ ) {
			$p = $roh[ $bereich ][ $i ] ?? null;
			if ( is_array( $p ) && (string) ( $p['bis'] ?? '' ) >= $heute && in_array( get_post_status( (int) ( $p['id'] ?? 0 ) ), array( 'publish', 'future' ), true ) ) {
				$aus[ $bereich ][ $i ] = array(
					'id'  => (int) $p['id'],
					'bis' => (string) $p['bis'],
				);
			}
		}
	}
	return $aus;
}

/**
 * Für das Theme: erschienene Beiträge je Platz und der Zeitpunkt, an dem der erste Platz abläuft.
 *
 * @return array{hero:array<int,int>,top:array<int,int>,frist:int}
 */
function tamil_site_start_gesetzt(): array {
	$aus     = array(
		'hero'  => array(),
		'top'   => array(),
		'frist' => 0,
	);
	$fristen = array();
	foreach ( tamil_site_start_plaetze() as $bereich => $plaetze ) {
		foreach ( $plaetze as $i => $p ) {
			if ( 'publish' === get_post_status( $p['id'] ) ) {
				$aus[ $bereich ][ $i ] = $p['id'];
				$fristen[]             = ( new DateTimeImmutable( $p['bis'] . ' 00:00:00', wp_timezone() ) )->modify( '+1 day' )->getTimestamp();
			}
		}
	}
	$aus['frist'] = $fristen ? min( $fristen ) : 0;
	return $aus;
}
add_filter( 'tamil_start_gesetzt', 'tamil_site_start_gesetzt', 10, 0 );

/**
 * Eingabe des Formulars prüfen: nur erschienene oder geplante Beiträge, jeder höchstens einmal, Datum ab heute.
 *
 * @param mixed $roh Je Bereich und Platz „id“ und „bis“.
 * @return array<string,array<int,array{id:int,bis:string}>>
 */
function tamil_site_start_saeubern( $roh ): array {
	$aus   = array();
	$schon = array();
	$heute = current_time( 'Y-m-d' );
	foreach ( tamil_site_start_bereiche() as $bereich => $zahl ) {
		for ( $i = 0; $i < $zahl; $i++ ) {
			$p  = is_array( $roh ) && is_array( $roh[ $bereich ][ $i ] ?? null ) ? $roh[ $bereich ][ $i ] : array();
			$id = absint( $p['id'] ?? 0 );
			if ( ! $id || isset( $schon[ $id ] ) || 'post' !== get_post_type( $id ) || ! in_array( get_post_status( $id ), array( 'publish', 'future' ), true ) ) {
				continue;
			}
			$schon[ $id ] = true;
			$bis          = is_scalar( $p['bis'] ?? '' ) ? (string) ( $p['bis'] ?? '' ) : '';
			$d            = date_create_immutable_from_format( '!Y-m-d', $bis, wp_timezone() );
			if ( ! $d || $d->format( 'Y-m-d' ) !== $bis || $bis < max( $heute, (string) get_the_date( 'Y-m-d', $id ) ) ) { // ein geplanter Beitrag ist vorher nicht da
				$bis = tamil_site_start_bis( $id );
			}
			$aus[ $bereich ][ $i ] = array(
				'id'  => $id,
				'bis' => $bis,
			);
		}
	}
	return $aus;
}

/**
 * Ablauf ohne eigenes Datum: sieben Tage ab heute, bei einem geplanten Beitrag ab seinem Erscheinen.
 */
function tamil_site_start_bis( int $id ): string {
	$ab = 'future' === get_post_status( $id ) ? max( time(), (int) get_post_time( 'U', true, $id ) ) : time();
	return (string) wp_date( 'Y-m-d', $ab + TAMIL_SITE_START_TAGE * DAY_IN_SECONDS );
}

/**
 * Geänderte Plätze gelten sofort: Auswahl des Themes und fertige Seiten verwerfen.
 */
function tamil_site_start_geaendert(): void {
	if ( function_exists( 'tamil_flush_auswahl' ) ) {
		tamil_flush_auswahl();
	}
	tamil_site_seiten_leeren();
}
add_action( 'add_option_' . TAMIL_SITE_START, 'tamil_site_start_geaendert', 10, 0 );
add_action( 'update_option_' . TAMIL_SITE_START, 'tamil_site_start_geaendert', 10, 0 );
add_action( 'delete_option_' . TAMIL_SITE_START, 'tamil_site_start_geaendert', 10, 0 );

/* ---- Verwaltung ---------------------------------------------------------------------------- */

function tamil_site_start_menue(): void {
	add_posts_page( __( 'Startseite', 'tamil-site' ), __( 'Startseite', 'tamil-site' ), 'edit_others_posts', 'tamil-startseite', 'tamil_site_start_seite', 3 );
}
add_action( 'admin_menu', 'tamil_site_start_menue' );

/**
 * In der Beitragsliste: „Auf die Startseite“ öffnet die Seite mit diesem Beitrag auf dem ersten Platz (ungespeichert).
 *
 * @param array<string,string> $aktionen Links.
 * @param WP_Post              $post     Beitrag.
 * @return array<string,string>
 */
function tamil_site_start_aktion( $aktionen, $post ): array {
	$aktionen = (array) $aktionen;
	if ( 'post' === $post->post_type && in_array( $post->post_status, array( 'publish', 'future' ), true ) && current_user_can( 'edit_others_posts' ) ) {
		$aktionen['tamil_start'] = '<a href="' . esc_url( admin_url( 'edit.php?page=tamil-startseite&beitrag=' . $post->ID ) ) . '">' . esc_html__( 'Auf die Startseite', 'tamil-site' ) . '</a>';
	}
	return $aktionen;
}
add_filter( 'post_row_actions', 'tamil_site_start_aktion', 12, 2 );

function tamil_site_start_speichern(): void {
	check_admin_referer( 'tamil_site_start' );
	if ( ! current_user_can( 'edit_others_posts' ) ) {
		wp_die( esc_html__( 'Dafür fehlt das Recht.', 'tamil-site' ), 403 );
	}
	// phpcs:ignore WordPress.Security.ValidatedSanitizedInput.InputNotSanitized -- tamil_site_start_saeubern() prüft jeden Wert
	$neu = isset( $_POST['automatisch'] ) ? array() : tamil_site_start_saeubern( wp_unslash( $_POST['platz'] ?? array() ) );
	update_option( TAMIL_SITE_START, $neu, false );
	wp_safe_redirect( admin_url( 'edit.php?page=tamil-startseite&gespeichert=1' ) );
	exit;
}
add_action( 'admin_post_tamil_site_start', 'tamil_site_start_speichern' );

/**
 * Beiträge zur Auswahl: geplante, die neuesten 80 und alle, die schon gesetzt oder gewünscht sind.
 *
 * @param int[] $dazu Weitere Beiträge.
 * @return array<int,string> ID => Beschriftung.
 */
function tamil_site_start_beitraege( array $dazu ): array {
	$holen = static fn( array $args ): array => get_posts(
		$args + array(
			'post_type'              => 'post',
			'orderby'                => 'date',
			'order'                  => 'DESC',
			'update_post_term_cache' => false,
		)
	);
	$posts = array_merge(
		$holen(
			array(
				'post_status' => 'future',
				'numberposts' => 30,
				'order'       => 'ASC',
			)
		),
		$holen(
			array(
				'post_status' => 'publish',
				'numberposts' => 80,
			)
		),
		$dazu ? $holen(
			array(
				'post_status' => array( 'publish', 'future' ),
				'post__in'    => $dazu,
				'numberposts' => count( $dazu ),
			)
		) : array()
	);
	$aus   = array();
	foreach ( $posts as $p ) {
		$tag = (string) get_the_date( 'j.n.', $p );
		/* translators: %s: Datum */
		$tag           = 'future' === $p->post_status ? sprintf( __( 'geplant %s', 'tamil-site' ), $tag ) : $tag;
		$aus[ $p->ID ] = $tag . '  ' . wp_html_excerpt( html_entity_decode( get_the_title( $p ), ENT_QUOTES, 'UTF-8' ), 90, '…' );
	}
	return $aus;
}

/**
 * Was auf der Startseite gerade je Platz steht.
 *
 * @return array{hero:int[],top:int[]}
 */
function tamil_site_start_jetzt(): array {
	if ( ! function_exists( 'tamil_start_auswahl' ) || ! function_exists( 'tamil_start_top' ) ) {
		return array(
			'hero' => array(),
			'top'  => array(),
		);
	}
	$a = tamil_start_auswahl();
	return array(
		'hero' => array_map( 'intval', $a['hero'] ),
		'top'  => array_slice( tamil_start_top( $a ), 0, 3 ),
	);
}

/**
 * Warum sich ein Beitrag für einen Platz im Aufmacher nicht eignet (leer = passt).
 */
function tamil_site_start_einwand( int $id, string $bereich ): string {
	if ( 'hero' !== $bereich || ! function_exists( 'tamil_bild_zeigbar' ) ) {
		return '';
	}
	if ( ! tamil_bild_zeigbar( $id ) ) {
		return __( 'Ohne eigenes Bild kommt der Beitrag nicht in den Aufmacher. Bitte ein Beitragsbild setzen.', 'tamil-site' );
	}
	return tamil_hero_tauglich( $id ) ? '' : __( 'Das Bild ist klein oder kein eigenes Foto und wirkt über die ganze Breite unscharf.', 'tamil-site' );
}

function tamil_site_start_seite(): void {
	$plaetze = tamil_site_start_plaetze();
	$jetzt   = tamil_site_start_jetzt();
	$wunsch  = absint( wp_unslash( $_GET['beitrag'] ?? 0 ) ); // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Vorauswahl
	$wunsch  = $wunsch && 'post' === get_post_type( $wunsch ) && in_array( get_post_status( $wunsch ), array( 'publish', 'future' ), true ) ? $wunsch : 0;
	if ( $wunsch ) {
		foreach ( $plaetze as $bereich => $liste ) {
			$plaetze[ $bereich ] = array_filter( $liste, static fn( array $p ): bool => $p['id'] !== $wunsch );
		}
		$plaetze['hero'][0] = array(
			'id'  => $wunsch,
			'bis' => tamil_site_start_bis( $wunsch ),
		);
	}
	$ids       = array_merge( ...array_values( array_map( static fn( array $l ): array => array_column( $l, 'id' ), $plaetze ) ) );
	$beitraege = tamil_site_start_beitraege( $ids );
	$bereiche  = array(
		'hero' => array( __( 'Aufmacher', 'tamil-site' ), __( 'Das große Bild ganz oben. Platz 1 steht beim Öffnen der Seite, die übrigen folgen von selbst.', 'tamil-site' ) ),
		'top'  => array( __( 'Top-Meldungen', 'tamil-site' ), __( 'Direkt darunter. Platz 1 ist das große Feld.', 'tamil-site' ) ),
	);
	?>
	<style>
		.ts-start { max-width: 1100px; }
		.ts-start .widefat td { vertical-align: middle; }
		.ts-platz { width: 3em; font-size: 18px; font-weight: 600; text-align: center; }
		.ts-bild { width: 112px; }
		.ts-bild img { display: block; width: 112px; height: 63px; object-fit: cover; border-radius: 6px; }
		.ts-start select { width: 100%; max-width: 620px; }
		.ts-jetzt { margin: 6px 0 0; color: #50575e; }
		.ts-einwand { margin: 6px 0 0; color: #b52224; }
		.ts-bis { width: 170px; }
		@media (max-width: 782px) {
			.ts-start .widefat, .ts-start .widefat tbody { display: block; }
			.ts-start .widefat tr { display: grid; grid-template-columns: 2.5em minmax(0, 1fr); padding: 10px 0; }
			.ts-start .widefat thead, .ts-start .widefat td.ts-bild { display: none; }
			.ts-start .widefat td { display: block; width: auto; grid-column: 2; }
			.ts-start .widefat td.ts-platz { grid-column: 1; }
		}
	</style>
	<div class="wrap ts-start">
		<h1><?php esc_html_e( 'Startseite', 'tamil-site' ); ?></h1>
		<?php if ( isset( $_GET['gespeichert'] ) ) : // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Anzeige ?>
			<div class="notice notice-success is-dismissible"><p><?php esc_html_e( 'Gespeichert. Die Startseite zeigt es ab sofort.', 'tamil-site' ); ?> <a href="<?php echo esc_url( home_url( '/' ) ); ?>"><?php esc_html_e( 'Startseite ansehen', 'tamil-site' ); ?></a></p></div>
		<?php elseif ( $wunsch ) : ?>
			<div class="notice notice-info"><p><?php esc_html_e( 'Der Beitrag ist für Platz 1 im Aufmacher vorgemerkt. Mit „Speichern“ steht er dort.', 'tamil-site' ); ?></p></div>
		<?php endif; ?>
		<p><?php esc_html_e( 'Hier legt ihr fest, was oben steht. Jeder Platz auf „automatisch“ füllt sich mit dem neuesten passenden Beitrag. Gesetzte Beiträge machen nach dem Datum rechts von selbst wieder Platz.', 'tamil-site' ); ?></p>
		<form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>">
			<input type="hidden" name="action" value="tamil_site_start">
			<?php wp_nonce_field( 'tamil_site_start' ); ?>
			<?php foreach ( tamil_site_start_bereiche() as $bereich => $zahl ) : ?>
				<h2><?php echo esc_html( $bereiche[ $bereich ][0] ); ?></h2>
				<p><?php echo esc_html( $bereiche[ $bereich ][1] ); ?></p>
				<table class="widefat striped">
					<thead><tr>
						<th class="ts-platz"><?php esc_html_e( 'Platz', 'tamil-site' ); ?></th>
						<th class="ts-bild"><?php esc_html_e( 'Jetzt', 'tamil-site' ); ?></th>
						<th><?php esc_html_e( 'Beitrag', 'tamil-site' ); ?></th>
						<th class="ts-bis"><?php esc_html_e( 'Steht dort bis', 'tamil-site' ); ?></th>
					</tr></thead>
					<tbody>
						<?php
						for ( $i = 0; $i < $zahl; $i++ ) :
							$p     = $plaetze[ $bereich ][ $i ] ?? null;
							$steht = (int) ( $jetzt[ $bereich ][ $i ] ?? 0 );
							$feld  = 'platz[' . $bereich . '][' . $i . ']';
							$name  = $bereiche[ $bereich ][0] . ', ' . __( 'Platz', 'tamil-site' ) . ' ' . ( $i + 1 );
							?>
							<tr>
								<td class="ts-platz"><?php echo (int) ( $i + 1 ); ?></td>
								<td class="ts-bild"><?php echo $steht && function_exists( 'tamil_bildwahl' ) ? wp_get_attachment_image( (int) tamil_bildwahl( $steht )['id'], 'medium', false, array( 'alt' => '' ) ) : ''; ?></td>
								<td>
									<select name="<?php echo esc_attr( $feld ); ?>[id]" aria-label="<?php echo esc_attr( $name ); ?>">
										<option value="0"><?php esc_html_e( 'automatisch', 'tamil-site' ); ?></option>
										<?php foreach ( $beitraege as $id => $text ) : ?>
											<option value="<?php echo (int) $id; ?>"<?php selected( $p['id'] ?? 0, $id ); ?>><?php echo esc_html( $text ); ?></option>
										<?php endforeach; ?>
									</select>
									<?php if ( $steht && ( ! $p || $p['id'] !== $steht ) ) : ?>
										<p class="ts-jetzt"><?php esc_html_e( 'Jetzt dort:', 'tamil-site' ); ?> <?php echo esc_html( get_the_title( $steht ) ); ?></p>
									<?php endif; ?>
									<?php $einwand = $p ? tamil_site_start_einwand( $p['id'], $bereich ) : ''; ?>
									<?php if ( '' !== $einwand ) : ?>
										<p class="ts-einwand"><?php echo esc_html( $einwand ); ?></p>
									<?php endif; ?>
								</td>
								<td class="ts-bis"><input type="date" name="<?php echo esc_attr( $feld ); ?>[bis]" value="<?php echo esc_attr( $p['bis'] ?? '' ); ?>" min="<?php echo esc_attr( current_time( 'Y-m-d' ) ); ?>" aria-label="<?php echo esc_attr( $name . ', ' . __( 'Steht dort bis', 'tamil-site' ) ); ?>"></td>
							</tr>
						<?php endfor; ?>
					</tbody>
				</table>
			<?php endforeach; ?>
			<p class="description">
				<?php
				/* translators: %d: Tage */
				echo esc_html( sprintf( __( 'Ohne Datum sind es %d Tage. Ältere Beiträge: in der Beitragsliste auf „Auf die Startseite“ klicken.', 'tamil-site' ), TAMIL_SITE_START_TAGE ) );
				?>
			</p>
			<p class="submit">
				<button type="submit" class="button button-primary"><?php esc_html_e( 'Speichern', 'tamil-site' ); ?></button>
				<button type="submit" class="button" name="automatisch" value="1"><?php esc_html_e( 'Alles wieder automatisch', 'tamil-site' ); ?></button>
			</p>
		</form>
	</div>
	<?php
}
