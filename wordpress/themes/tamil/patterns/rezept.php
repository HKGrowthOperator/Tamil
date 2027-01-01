<?php
/**
 * Title: Rezept: Zutaten und Zubereitung
 * Slug: tamil/rezept
 * Categories: tamil
 * Keywords: rezept, zutaten, zubereitung, küche
 * Description: Zutatenliste (zum Abhaken) neben den nummerierten Schritten, darunter ein Tipp.
 */
?>
<!-- wp:group {"className":"rezept-layout","layout":{"type":"default"}} -->
<div class="wp-block-group rezept-layout">
<!-- wp:group {"className":"zutaten","layout":{"type":"default"}} -->
<div class="wp-block-group zutaten">
<!-- wp:heading {"level":3} -->
<h3 class="wp-block-heading">Zutaten</h3>
<!-- /wp:heading -->
<!-- wp:list {"className":"rezept-zutaten"} -->
<ul class="wp-block-list rezept-zutaten"><!-- wp:list-item -->
<li>[Menge und Zutat]</li>
<!-- /wp:list-item --><!-- wp:list-item -->
<li>[Menge und Zutat]</li>
<!-- /wp:list-item --><!-- wp:list-item -->
<li>[Menge und Zutat]</li>
<!-- /wp:list-item --></ul>
<!-- /wp:list -->
</div>
<!-- /wp:group -->
<!-- wp:group {"layout":{"type":"default"}} -->
<div class="wp-block-group">
<!-- wp:heading {"level":3} -->
<h3 class="wp-block-heading">Zubereitung</h3>
<!-- /wp:heading -->
<!-- wp:list {"ordered":true,"className":"schritte"} -->
<ol class="wp-block-list schritte"><!-- wp:list-item -->
<li>[Erster Schritt]</li>
<!-- /wp:list-item --><!-- wp:list-item -->
<li>[Nächster Schritt]</li>
<!-- /wp:list-item --></ol>
<!-- /wp:list -->
<!-- wp:paragraph {"className":"tipp"} -->
<p class="tipp"><strong>Tipp:</strong> [Tipp zum Servieren oder Abwandeln]</p>
<!-- /wp:paragraph -->
</div>
<!-- /wp:group -->
</div>
<!-- /wp:group -->
