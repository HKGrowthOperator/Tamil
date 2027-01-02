<?php
/**
 * Beiträge → Kalender: ein Monat auf einen Blick. Je Tag die erschienenen und geplanten Beiträge, die Entwürfe mit
 * Wunschtag und die Termine, die an dem Tag stattfinden (damit vorher etwas darüber erscheint). „+“ legt einen Entwurf
 * für den Tag an. Tamilische Feste stehen im Kopf ihres Tages. Der Kalender zeigt nur; veröffentlicht wird im Beitrag.
 */

defined( 'ABSPATH' ) || exit;

/**
 * Was in einem Monat steht, je Tag.
 *
 * @param string $monat JJJJ-MM.
 * @return array<string,array{beitraege:array<int,array{id:int,status:string,zeit:string,titel:string}>,termine:array<int,array{id:int,titel:string,stand:string}>}>
 */
function tamil_site_kalender_monat( string $monat ): array {
	$tage   = array();
	$tag    = static function ( string $d ) use ( &$tage ): void {
		$tage[ $d ] ??= array(
			'beitraege' => array(),
			'termine'   => array(),
		);
	};
	$letzte = gmdate( 'Y-m-t', (int) strtotime( $monat . '-01' ) );
	$posts  = get_posts(
		array(
			'numberposts'            => 500, // phpcs:ignore WordPress.WP.PostsPerPage.posts_per_page_numberposts -- ein Monat, Seite in der Verwaltung
			'post_status'            => array( 'publish', 'future', 'draft', 'pending', 'private' ),
			'orderby'                => 'date',
			'order'                  => 'ASC',
			'update_post_term_cache' => false,
			'date_query'             => array(
				array(
					'after'     => $monat . '-01 00:00:00',
					'before'    => $letzte . ' 23:59:59',
					'inclusive' => true,
				),
			),
		)
	);
	foreach ( $posts as $p ) {
		// Entwürfe ohne gewählten Tag tragen das Datum des letzten Speicherns; das wäre hier irreführend
		if ( in_array( $p->post_status, array( 'draft', 'pending' ), true ) && '0000-00-00 00:00:00' === $p->post_date_gmt ) {
			continue;
		}
		$d = substr( $p->post_date, 0, 10 );
		$tag( $d );
		$tage[ $d ]['beitraege'][] = array(
			'id'     => (int) $p->ID,
			'status' => $p->post_status,
			'zeit'   => substr( $p->post_date, 11, 5 ),
			'titel'  => html_entity_decode( wp_strip_all_tags( get_the_title( $p ) ), ENT_QUOTES, 'UTF-8' ),
		);
	}
	$termine = get_posts(
		array(
			'numberposts' => 200, // phpcs:ignore WordPress.WP.PostsPerPage.posts_per_page_numberposts -- ein Monat, Seite in der Verwaltung
			'post_status' => array( 'publish', 'future' ),
			'orderby'     => 'meta_value',
			'order'       => 'ASC',
			'meta_key'    => 'event_datum', // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_key -- eine Seite in der Verwaltung
			'meta_query'  => array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_meta_query
				array(
					'key'     => 'event_datum',
					'value'   => array( $monat . '-01', $letzte . ' 23:59' ),
					'compare' => 'BETWEEN',
				),
			),
		)
	);
	foreach ( $termine as $p ) {
		$d = substr( (string) get_post_meta( $p->ID, 'event_datum', true ), 0, 10 );
		$tag( $d );
		$tage[ $d ]['termine'][] = array(
			'id'    => (int) $p->ID,
			'titel' => html_entity_decode( wp_strip_all_tags( get_the_title( $p ) ), ENT_QUOTES, 'UTF-8' ),
			'stand' => tamil_site_termin_staende()[ (string) get_post_meta( $p->ID, 'event_stand', true ) ] ?? '',
		);
	}
	return $tage;
}

/**
 * Entwurf für einen Tag anlegen (10 Uhr). Vergangene Tage gehen nicht.
 *
 * @return int|WP_Error
 */
function tamil_site_kalender_entwurf( string $datum ) {
	$d = date_create_immutable_from_format( '!Y-m-d', $datum, wp_timezone() );
	if ( ! $d || $d->format( 'Y-m-d' ) !== $datum || $datum < current_time( 'Y-m-d' ) ) {
		return new WP_Error( 'tag', __( 'Der Tag liegt in der Vergangenheit oder ist kein Datum.', 'tamil-site' ) );
	}
	$zeit = $datum . ' 10:00:00';
	return wp_insert_post(
		array(
			'post_title'    => '',
			'post_content'  => '',
			'post_status'   => 'draft',
			'post_date'     => $zeit,
			'post_date_gmt' => get_gmt_from_date( $zeit ),
		),
		true
	);
}

function tamil_site_kalender_neu(): void {
	$datum = sanitize_text_field( wp_unslash( $_GET['tag'] ?? '' ) );
	check_admin_referer( 'tamil_kalender_' . $datum );
	if ( ! current_user_can( 'edit_posts' ) ) {
		wp_die( esc_html__( 'Dafür fehlt das Recht.', 'tamil-site' ), 403 );
	}
	add_filter( 'wp_insert_post_empty_content', '__return_false' );
	$id = tamil_site_kalender_entwurf( $datum );
	remove_filter( 'wp_insert_post_empty_content', '__return_false' );
	if ( is_wp_error( $id ) ) {
		wp_die( esc_html( $id->get_error_message() ), 400 );
	}
	wp_safe_redirect( admin_url( 'post.php?action=edit&post=' . $id ) );
	exit;
}
add_action( 'admin_post_tamil_kalender_neu', 'tamil_site_kalender_neu' );

function tamil_site_kalender_menue(): void {
	add_submenu_page( 'edit.php', __( 'Kalender', 'tamil-site' ), __( 'Kalender', 'tamil-site' ), 'edit_others_posts', 'tamil-kalender', 'tamil_site_kalender_seite', 2 );
}
add_action( 'admin_menu', 'tamil_site_kalender_menue' );

function tamil_site_kalender_seite(): void {
	$heute  = current_time( 'Y-m-d' );
	$wunsch = sanitize_text_field( wp_unslash( $_GET['monat'] ?? '' ) ); // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Anzeige
	$monat  = preg_match( '/^20\d\d-(?:0[1-9]|1[0-2])$/', $wunsch ) ? $wunsch : substr( $heute, 0, 7 );
	$erster = new DateTimeImmutable( $monat . '-01 12:00', wp_timezone() );
	$tage   = tamil_site_kalender_monat( $monat );
	$feste  = tamil_site_feste( $monat . '-01' );
	$url    = static fn( string $m ): string => admin_url( 'edit.php?page=tamil-kalender&monat=' . $m );
	$name   = static fn( DateTimeImmutable $d, string $form ): string => (string) wp_date( $form, $d->getTimestamp() );
	$status = array(
		'publish' => '',
		'future'  => __( 'geplant', 'tamil-site' ),
		'draft'   => __( 'Entwurf', 'tamil-site' ),
		'pending' => __( 'zur Freigabe', 'tamil-site' ),
		'private' => __( 'privat', 'tamil-site' ),
	);
	?>
	<style>
		.tk-kopf { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 12px 0; }
		.tk-kopf h2 { margin: 0 8px; min-width: 9em; }
		.tk-raster { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 1px; background: #c3c4c7; border: 1px solid #c3c4c7; max-width: 1400px; }
		.tk-wt { background: #f6f7f7; padding: 6px 8px; font-weight: 600; }
		.tk-tag { background: #fff; min-height: 104px; padding: 6px 8px 10px; }
		.tk-leer { background: #f6f7f7; }
		.tk-tag--heute { box-shadow: inset 0 0 0 2px #b52224; }
		.tk-zahl { display: flex; justify-content: space-between; align-items: center; font-weight: 600; margin-bottom: 4px; }
		.tk-zahl a { display: inline-block; min-width: 24px; text-align: center; text-decoration: none; font-size: 18px; line-height: 24px; }
		.tk-tag ul { margin: 0; }
		.tk-tag li { margin: 0 0 6px; line-height: 1.35; overflow-wrap: anywhere; }
		.tk-tag li a { text-decoration: none; }
		.tk-art { color: #50575e; font-size: 12px; }
		.tk-tag li.tk-offen { border-left: 3px solid #b52224; padding-left: 6px; }
		.tk-tag li.tk-termin { border-left: 3px solid #1d2327; padding-left: 6px; }
		.tk-fest { margin: 0 0 6px; color: #b52224; font-weight: 600; line-height: 1.35; }
		.tk-wtklein { display: none; }
		@media (max-width: 960px) {
			.tk-raster { grid-template-columns: 1fr; }
			.tk-wt, .tk-leer, .tk-tag--nichts { display: none; }
			.tk-tag { min-height: 0; }
			.tk-wtklein { display: inline; font-weight: 400; }
		}
	</style>
	<div class="wrap">
		<h1><?php esc_html_e( 'Kalender', 'tamil-site' ); ?></h1>
		<p><?php esc_html_e( 'Was erschienen und geplant ist und welche Termine anstehen. „+“ legt einen Entwurf für den Tag an. Entwürfe ohne festgelegten Tag stehen nur in der Beitragsliste.', 'tamil-site' ); ?></p>
		<div class="tk-kopf">
			<a class="button" href="<?php echo esc_url( $url( $erster->modify( '-1 month' )->format( 'Y-m' ) ) ); ?>"><?php echo esc_html( '‹ ' . $name( $erster->modify( '-1 month' ), 'F' ) ); ?></a>
			<h2><?php echo esc_html( $name( $erster, 'F Y' ) ); ?></h2>
			<a class="button" href="<?php echo esc_url( $url( $erster->modify( '+1 month' )->format( 'Y-m' ) ) ); ?>"><?php echo esc_html( $name( $erster->modify( '+1 month' ), 'F' ) . ' ›' ); ?></a>
			<?php if ( substr( $heute, 0, 7 ) !== $monat ) : ?>
				<a class="button" href="<?php echo esc_url( $url( substr( $heute, 0, 7 ) ) ); ?>"><?php esc_html_e( 'Heute', 'tamil-site' ); ?></a>
			<?php endif; ?>
		</div>
		<div class="tk-raster">
			<?php
			$vorn = (int) $erster->format( 'N' ) - 1;
			for ( $i = 0; $i < 7; $i++ ) {
				echo '<div class="tk-wt">' . esc_html( $name( $erster->modify( ( $i - $vorn ) . ' days' ), 'D' ) ) . '</div>';
			}
			echo str_repeat( '<div class="tk-tag tk-leer"></div>', $vorn ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- festes HTML
			$anzahl = (int) $erster->format( 't' );
			for ( $n = 0; $n < $anzahl; $n++ ) {
				$d = $erster->modify( '+' . $n . ' days' );
				$k = $d->format( 'Y-m-d' );
				$x = $tage[ $k ] ?? array(
					'beitraege' => array(),
					'termine'   => array(),
				);
				printf(
					'<div class="tk-tag%s"><div class="tk-zahl"><span><span class="tk-wtklein">%s </span>%d%s</span>',
					esc_attr( ( $k === $heute ? ' tk-tag--heute' : '' ) . ( ! $x['beitraege'] && ! $x['termine'] && ! isset( $feste[ $k ] ) && $k < $heute ? ' tk-tag--nichts' : '' ) ),
					esc_html( $name( $d, 'D' ) ),
					(int) ( $n + 1 ),
					$k === $heute ? ' <span class="screen-reader-text">' . esc_html__( '(heute)', 'tamil-site' ) . '</span>' : ''
				);
				if ( $k >= $heute ) {
					printf(
						'<a href="%s" aria-label="%s">+</a>',
						esc_url( wp_nonce_url( admin_url( 'admin-post.php?action=tamil_kalender_neu&tag=' . $k ), 'tamil_kalender_' . $k ) ),
						/* translators: %s: Datum */
						esc_attr( sprintf( __( 'Entwurf für den %s anlegen', 'tamil-site' ), $name( $d, 'j. F' ) ) )
					);
				}
				echo '</div>';
				if ( isset( $feste[ $k ] ) ) {
					echo '<p class="tk-fest">' . esc_html( $feste[ $k ]['name'] ) . '</p>';
				}
				echo '<ul>';
				foreach ( $x['beitraege'] as $b ) {
					$art  = trim( $b['zeit'] . ' ' . ( $status[ $b['status'] ] ?? '' ) );
					$text = '' !== $b['titel'] ? $b['titel'] : __( '(ohne Titel)', 'tamil-site' );
					$link = (string) get_edit_post_link( $b['id'] );
					echo '<li' . ( 'publish' === $b['status'] ? '' : ' class="tk-offen"' ) . '><span class="tk-art">' . esc_html( $art ) . '</span> ' . ( '' !== $link ? '<a href="' . esc_url( $link ) . '">' . esc_html( $text ) . '</a>' : esc_html( $text ) ) . '</li>';
				}
				foreach ( $x['termine'] as $t ) {
					$link = (string) get_edit_post_link( $t['id'] );
					echo '<li class="tk-termin"><span class="tk-art">' . esc_html( '' !== $t['stand'] ? __( 'Termin', 'tamil-site' ) . ', ' . $t['stand'] : __( 'Termin', 'tamil-site' ) ) . '</span> <a href="' . esc_url( $link ) . '">' . esc_html( $t['titel'] ) . '</a></li>';
				}
				echo '</ul></div>';
			}
			echo str_repeat( '<div class="tk-tag tk-leer"></div>', ( 7 - ( $vorn + $anzahl ) % 7 ) % 7 ); // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- festes HTML
			?>
		</div>
	</div>
	<?php
}
