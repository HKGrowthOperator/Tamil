<?php
/**
 * Kopf jeder Seite: dunkle Leiste, Logo mittig, mittige Rubrikzeile (bleibt beim Scrollen stehen), Zeile „Neu“. Werbeplatz 01
 * steht nicht hier, sondern unter dem ersten Abschnitt der Seite (tamil_leaderboard()).
 */

defined( 'ABSPATH' ) || exit;
?><!doctype html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo( 'charset' ); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="skip" href="#inhalt"><?php esc_html_e( 'Zum Inhalt', 'tamil' ); ?></a>
<div class="site<?php echo tamil_hat_mobile_anzeige() ? ' has-sticky-ad' : ''; ?>">
<?php get_template_part( 'template-parts/header/kopf' ); ?>
<main id="inhalt" tabindex="-1">
