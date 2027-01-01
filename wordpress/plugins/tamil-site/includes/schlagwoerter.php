<?php
/**
 * Schlagwörter vorschlagen: Welche vorhandenen Schlagwörter kommen in Überschrift und Text vor? Im Editor als Knöpfe
 * zum Übernehmen, für den Altbestand (die meisten Beiträge haben keine) als Liste unter Beiträge → Schlagwörter
 * ergänzen. Erfunden wird nichts: Vorgeschlagen wird nur, was es schon gibt und was im Beitrag steht. Gemeinsame
 * Schlagwörter bestimmen „Weiterlesen“, und die Suche wertet sie höher.
 */

defined( 'ABSPATH' ) || exit;

/** Beiträge je Seite der Liste. */
define( 'TAMIL_SITE_SCHLAGWORT_JE_SEITE', 25 );

/**
 * Vorhandene Schlagwörter, die nicht schon eine Rubrik sind.
 *
 * @return array<int,string> ID → Name.
 */
function tamil_site_schlagwort_bestand(): array {
	$rubriken = array_map(
		'mb_strtolower',
		(array) get_terms(
			array(
				'taxonomy'   => 'category',
				'hide_empty' => false,
				'fields'     => 'names',
			)
		)
	);
	$alle     = (array) get_terms(
		array(
			'taxonomy'   => 'post_tag',
			'hide_empty' => true,
			'fields'     => 'id=>name',
		)
	);
	return array_filter( $alle, static fn( $name ): bool => mb_strlen( html_entity_decode( (string) $name, ENT_QUOTES, 'UTF-8' ) ) >= 3 && ! in_array( mb_strtolower( (string) $name ), $rubriken, true ) );
}

/**
 * Passende Schlagwörter zu einem Text: ganze Wörter, auch mit Genitiv-s („Indiens“). Ein Treffer in der Überschrift
 * zählt mehr als einer im Text; „sicher“ sind Überschrift oder mindestens zwei Nennungen.
 *
 * @param int[]                  $schon   IDs, die der Beitrag schon hat.
 * @param array<int,string>|null $bestand Ergebnis von tamil_site_schlagwort_bestand() (für viele Beiträge einmal holen).
 * @return array<int,array{id:int,name:string,sicher:bool}> Beste zuerst, höchstens acht.
 */
function tamil_site_schlagwort_vorschlaege( string $titel, string $inhalt, array $schon = array(), ?array $bestand = null ): array {
	$klar   = static fn( string $t ): string => html_entity_decode( wp_strip_all_tags( str_replace( '<', ' <', $t ) ), ENT_QUOTES, 'UTF-8' );
	$titel  = $klar( $titel );
	$text   = $klar( strip_shortcodes( $inhalt ) );
	$punkte = array();
	foreach ( $bestand ?? tamil_site_schlagwort_bestand() as $id => $name ) {
		if ( in_array( (int) $id, $schon, true ) ) {
			continue;
		}
		$name   = html_entity_decode( (string) $name, ENT_QUOTES, 'UTF-8' );
		$klein  = mb_strtolower( $name ) === $name; // „live“ gilt in jeder Schreibweise, „Rolls“ und „Deva“ nur als Name
		$muster = '/(?<![\p{L}\p{N}])' . str_replace( ' ', '\s+', preg_quote( $name, '/' ) ) . 's?(?![\p{L}\p{N}])/u' . ( $klein ? 'i' : '' );
		$oben   = (int) preg_match_all( $muster, $titel );
		$unten  = (int) preg_match_all( $muster, $text );
		if ( $oben + $unten ) {
			// „Vijay Sethupathi“ ist nicht Vijay: ein großgeschriebenes Wort gleich dahinter macht den Treffer unsicher
			$allein   = $klein ? $muster : str_replace( 's?(?![\p{L}\p{N}])', '(?:s(?![\p{L}\p{N}])|(?![\p{L}\p{N}])(?!\s+\p{Lu}))', $muster );
			$punkte[] = array(
				'id'     => (int) $id,
				'name'   => $name,
				'sicher' => preg_match_all( $allein, $titel ) > 0 || preg_match_all( $allein, $text ) > 1,
				'wert'   => 5 * $oben + min( 4, $unten ) + mb_strlen( $name ) / 100,
			);
		}
	}
	usort( $punkte, static fn( array $a, array $b ): int => $b['wert'] <=> $a['wert'] );
	return array_map(
		static function ( array $p ): array {
			unset( $p['wert'] );
			return $p;
		},
		array_slice( $punkte, 0, 8 )
	);
}

function tamil_site_schlagwort_route(): void {
	register_rest_route(
		'tamil-site/v1',
		'/schlagwoerter/(?P<id>\d+)',
		array(
			'methods'             => 'POST',
			'callback'            => static fn( WP_REST_Request $r ): WP_REST_Response => new WP_REST_Response(
				tamil_site_schlagwort_vorschlaege( (string) $r['titel'], (string) $r['inhalt'], array_map( 'absint', (array) $r['tags'] ) )
			),
			'permission_callback' => static fn( WP_REST_Request $r ): bool => current_user_can( 'edit_post', (int) $r['id'] ),
			'args'                => array(
				'titel'  => array( 'type' => 'string' ),
				'inhalt' => array( 'type' => 'string' ),
				'tags'   => array(
					'type'    => 'array',
					'items'   => array( 'type' => 'integer' ),
					'default' => array(),
				),
			),
		)
	);
}
add_action( 'rest_api_init', 'tamil_site_schlagwort_route' );

/* ---- Altbestand: Beiträge → Schlagwörter ergänzen ------------------------------------------ */

function tamil_site_schlagwort_menue(): void {
	add_posts_page( __( 'Schlagwörter ergänzen', 'tamil-site' ), __( 'Schlagwörter ergänzen', 'tamil-site' ), 'edit_others_posts', 'tamil-schlagwoerter', 'tamil_site_schlagwort_seite' );
}
add_action( 'admin_menu', 'tamil_site_schlagwort_menue' );

/**
 * Veröffentlichte Beiträge ohne Schlagwort, zu denen es Vorschläge gibt, neueste zuerst.
 *
 * @return array<int,array{post:WP_Post,vorschlaege:array<int,array{id:int,name:string,sicher:bool}>}>
 */
function tamil_site_schlagwort_offen(): array {
	$bestand = tamil_site_schlagwort_bestand();
	$aus     = array();
	$posts   = get_posts(
		array(
			'numberposts' => 1000, // phpcs:ignore WordPress.WP.PostsPerPage.posts_per_page_numberposts -- Verwaltungsseite, selten geöffnet
			'post_status' => 'publish',
			'tax_query'   => array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_tax_query -- Verwaltungsseite
				array(
					'taxonomy' => 'post_tag',
					'operator' => 'NOT EXISTS',
				),
			),
		)
	);
	foreach ( $posts as $post ) {
		$v = tamil_site_schlagwort_vorschlaege( $post->post_title, $post->post_content, array(), $bestand );
		if ( $v ) {
			$aus[] = array(
				'post'        => $post,
				'vorschlaege' => $v,
			);
		}
	}
	return $aus;
}

function tamil_site_schlagwort_seite(): void {
	$offen = tamil_site_schlagwort_offen();
	$neu   = isset( $_GET['ergaenzt'] ) ? absint( $_GET['ergaenzt'] ) : -1; // phpcs:ignore WordPress.Security.NonceVerification.Recommended -- nur Anzeige
	?>
	<div class="wrap">
		<h1><?php esc_html_e( 'Schlagwörter ergänzen', 'tamil-site' ); ?></h1>
		<p><?php esc_html_e( 'Veröffentlichte Beiträge ohne Schlagwort, in denen ein vorhandenes Schlagwort vorkommt. Gemeinsame Schlagwörter verbinden Beiträge unter „Weiterlesen“ und helfen der Suche. Angekreuzt ist, was in der Überschrift oder mehrmals im Text steht; bei Namen bitte kurz prüfen, ob dieselbe Person gemeint ist.', 'tamil-site' ); ?></p>
		<?php if ( $neu >= 0 ) : ?>
			<?php /* translators: %d: Anzahl Beiträge */ ?>
			<div class="notice notice-success"><p><?php echo esc_html( sprintf( _n( '%d Beitrag ergänzt.', '%d Beiträge ergänzt.', $neu, 'tamil-site' ), $neu ) ); ?></p></div>
		<?php endif; ?>
		<?php if ( ! $offen ) : ?>
			<p><strong><?php esc_html_e( 'Nichts zu tun: Zu keinem Beitrag ohne Schlagwort gibt es einen Vorschlag.', 'tamil-site' ); ?></strong></p>
		<?php else : ?>
			<form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>">
				<input type="hidden" name="action" value="tamil_site_schlagwoerter">
				<?php wp_nonce_field( 'tamil_site_schlagwoerter' ); ?>
				<table class="widefat striped">
					<thead><tr>
						<th scope="col"><?php esc_html_e( 'Beitrag', 'tamil-site' ); ?></th>
						<th scope="col"><?php esc_html_e( 'Vorschläge', 'tamil-site' ); ?></th>
					</tr></thead>
					<tbody>
					<?php foreach ( array_slice( $offen, 0, TAMIL_SITE_SCHLAGWORT_JE_SEITE ) as $o ) : ?>
						<tr>
							<th scope="row"><a href="<?php echo esc_url( (string) get_edit_post_link( $o['post'] ) ); ?>"><?php echo esc_html( get_the_title( $o['post'] ) ); ?></a></th>
							<td>
							<?php foreach ( $o['vorschlaege'] as $v ) : ?>
								<label style="display:inline-block;margin:0 16px 4px 0"><input type="checkbox" name="wahl[<?php echo esc_attr( (string) $o['post']->ID ); ?>][]" value="<?php echo esc_attr( (string) $v['id'] ); ?>"<?php checked( $v['sicher'] ); ?>> <?php echo esc_html( $v['name'] ); ?></label>
							<?php endforeach; ?>
							</td>
						</tr>
					<?php endforeach; ?>
					</tbody>
				</table>
				<?php submit_button( __( 'Angekreuzte Schlagwörter eintragen', 'tamil-site' ) ); ?>
				<?php if ( count( $offen ) > TAMIL_SITE_SCHLAGWORT_JE_SEITE ) : ?>
					<?php /* translators: %d: Anzahl Beiträge */ ?>
					<p class="description"><?php echo esc_html( sprintf( __( 'Danach folgen %d weitere Beiträge.', 'tamil-site' ), count( $offen ) - TAMIL_SITE_SCHLAGWORT_JE_SEITE ) ); ?></p>
				<?php endif; ?>
			</form>
		<?php endif; ?>
	</div>
	<?php
}

/**
 * Auswahl eintragen: nur vorhandene Schlagwörter, nur Beiträge, die der Benutzer bearbeiten darf; nichts wird entfernt.
 */
function tamil_site_schlagwort_eintragen(): void {
	check_admin_referer( 'tamil_site_schlagwoerter' );
	if ( ! current_user_can( 'edit_others_posts' ) ) {
		wp_die( esc_html__( 'Dafür fehlt die Berechtigung.', 'tamil-site' ), '', array( 'response' => 403 ) );
	}
	$wahl = isset( $_POST['wahl'] ) && is_array( $_POST['wahl'] ) ? map_deep( wp_unslash( $_POST['wahl'] ), 'absint' ) : array();
	$zahl = 0;
	foreach ( $wahl as $post_id => $ids ) {
		$ids = array_values( array_filter( (array) $ids, static fn( $id ): bool => $id && term_exists( (int) $id, 'post_tag' ) ) );
		if ( $ids && 'post' === get_post_type( (int) $post_id ) && current_user_can( 'edit_post', (int) $post_id ) && is_array( wp_set_post_tags( (int) $post_id, $ids, true ) ) ) {
			++$zahl;
		}
	}
	wp_safe_redirect( admin_url( 'edit.php?page=tamil-schlagwoerter&ergaenzt=' . $zahl ) );
	exit;
}
add_action( 'admin_post_tamil_site_schlagwoerter', 'tamil_site_schlagwort_eintragen' );
