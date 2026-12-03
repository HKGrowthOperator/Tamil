"""Theme tamil 4.0.0: Artikel, Rubrik, Suche, Kino und Termine im Nachrichten-Layout (Luis, 3.12.2026).

Artikel: Rubrik-Schild, Titel und Metazeile über dem Bild; Bild mit Punktbogen und Nachweis; Seitenspalte mit dem
Werbeplatz „Half Page“ (Festlegung F3: neben dem Artikel) und „Mehr aus der Rubrik“; Werbeplatz „Im Artikel“ nach dem
zweiten Absatz, Leaderboard unter dem Beitrag, Fuß-Platz über dem Fuß. Rubrik und Suche: Liste in der Hauptspalte (Bild
links, Titel, Vorspann und Datum rechts), Seitenspalte rechts, Seitennavigation. Kino und Termine: Karten im Raster,
keine Titan-Fläche mehr.
"""

import re

import pytest


def _seite(wp, pfad: str) -> str:
    r = wp.get(pfad, headers={"Cache-Control": "no-cache"})
    assert r.status_code == 200, pfad
    return r.text


def _main(html: str) -> str:
    return re.search(r"<main\b.*?</main>", html, re.S).group(0)


def _karten(html: str) -> list[str]:
    return re.findall(r'<(?:article|li)\b[^>]*\bdata-karte="[a-z]+"[^>]*>.*?</a>', html, re.S)


def _art(karte: str) -> str:
    return re.search(r'data-karte="([a-z]+)"', karte).group(1)


@pytest.fixture
def artikel(wp_cli):
    """Ein Beitrag mit vier Absätzen und Rubrik „Community“ (ohne eigenes Bild: die Bildkette liefert ein Symbolbild)."""
    pid = int(wp_cli(
        "$k = get_category_by_slug( 'community' );"
        " echo (int) wp_insert_post( array( 'post_status' => 'publish', 'post_title' => 'Layoutprobe Artikel 4000',"
        " 'post_name' => 'layoutprobe-artikel-4000', 'post_category' => $k ? array( $k->term_id ) : array(),"
        " 'post_content' => '<p>Erster Absatz der Layoutprobe.</p><p>Zweiter Absatz.</p><p>Dritter Absatz.</p><p>Vierter Absatz.</p>' ) );").strip())
    wp_cli("tamil_flush_auswahl();")
    yield "/layoutprobe-artikel-4000/"
    wp_cli(f"wp_delete_post( {pid}, true ); tamil_flush_auswahl();")


def test_artikel_schild_titel_meta_ueber_dem_bild_und_seitenspalte(wp, artikel):
    seite = _seite(wp, artikel)
    haupt = _main(seite)
    art = re.search(r'<article [^>]*class="[^"]*\bartikel hauptspalte\b[^"]*"[^>]*>.*?</article>', haupt, re.S).group(0)
    kopf = re.search(r'<header class="artikel__kopf">.*?</header>', art, re.S).group(0)
    # Reihenfolge im Kopf: Schild (verlinkte Rubrik), Titel, Metazeile mit Datum und Lesezeit
    assert kopf.index('class="schild"') < kopf.index('<h1 class="artikel__titel">') < kopf.index('class="artikel__leiste"')
    assert re.search(r'<span class="schild"><a href="[^"]+/category/community/">Community</a></span>', kopf)
    assert "<time datetime=" in kopf and "Min. Lesezeit" in kopf and "Per WhatsApp teilen" in kopf
    # danach das Bild mit Punktbogen und Nachweis, dann der Text
    assert art.index("</header>") < art.index('<figure class="artikel__figur">') < art.index('<div class="artikel__text">')
    figur = re.search(r'<figure class="artikel__figur">.*?</figure>', art, re.S).group(0)
    assert 'class="artikel__bild' in figur and 'class="signatur-ecke' in figur and 'fetchpriority="high"' in figur
    assert 'class="symbolbild"' in figur and '<figcaption class="artikel__nachweis">' in figur, "Symbolbild ist gekennzeichnet und nachgewiesen"
    assert "Bildnachweise dieser Seite" in seite, "Nachweise gesammelt im Fuß"
    assert '<div class="imbild">' not in art, "kein Titel im Bild"
    # Teilen-Zeile und Redaktion am Ende des Texts
    assert art.index('<div class="inhalt">') < art.index('class="teilen"') < art.index('class="autor"')
    # Seitenspalte neben dem Artikel, mit „Mehr aus …“ als Bildzeilen und dem Kasten zum WhatsApp-Kanal
    spalte = haupt[haupt.index("</article>"):]
    spalte = spalte[spalte.index('<div class="seitenspalte">'):spalte.index("</section>\n</div>") if "</section>\n</div>" in spalte else None]
    assert "Mehr aus Community" in spalte and 'class="kanal"' in spalte
    minis = [k for k in _karten(spalte[:spalte.index('class="ad ad-leaderboard')] if 'class="ad ad-leaderboard' in spalte else spalte) if _art(k) == "mini"]
    assert minis and all("layoutprobe-artikel-4000" not in k for k in minis), "Bildzeilen aus der Rubrik, nie der Beitrag selbst"
    # „Weiterlesen“ unter dem Beitrag im Dreierraster, ohne Dublette mit der Seitenspalte
    weiter = re.search(r'<section class="abschnitt weiterlesen innen".*?</section>', haupt, re.S).group(0)
    ziele = [re.search(r'href="([^"]+)"', k).group(1) for k in _karten(weiter)]
    assert 1 <= len(ziele) <= 3 and not set(ziele) & {re.search(r'href="([^"]+)"', k).group(1) for k in minis}


def test_artikel_werbeplaetze_nach_f3(wp, artikel):
    seite = _seite(wp, artikel)
    plaetze = re.findall(r'class="ad ad-([a-z-]+)', seite)
    assert {"inarticle", "leaderboard", "footer"} <= set(plaetze), plaetze
    haupt = _main(seite)
    # Im Artikel: genau einmal, nach dem zweiten Absatz
    inhalt = haupt[haupt.index('<div class="inhalt">'):]
    vor = inhalt[:inhalt.index('class="ad ad-inarticle')]
    assert vor.count("</p>") == 2 and haupt.count('class="ad ad-inarticle') == 1
    # Half Page: nur in der Seitenspalte neben dem Artikel (im Platz des Themes dafür), nie im Text
    if "sidebar" in plaetze:
        assert plaetze.count("sidebar") == 1
        platz = haupt.index('class="ad ad-sidebar')
        assert haupt.index("</article>") < haupt.index('<div class="seitenspalte__anzeige">') < platz
        assert platz < haupt.index('class="ad ad-leaderboard'), "die Seitenspalte steht vor dem Leaderboard unter dem Beitrag"
    # Leaderboard unter dem Beitrag, vor „Weiterlesen“; Fuß-Platz über dem Fuß
    assert haupt.index("</article>") < haupt.index('class="ad ad-leaderboard') < haupt.index('class="abschnitt weiterlesen innen"')
    assert seite.index("</main>") < seite.index('class="ad ad-footer') < seite.index('<footer class="fuss">')


def test_rubrik_liste_in_der_hauptspalte_mit_seitenspalte(wp):
    seite = _seite(wp, "/category/community/")
    haupt = _main(seite)
    assert haupt.index('<header class="seitenkopf">') < haupt.index('<div class="zweispaltig abschnitt">')
    zwei = haupt[haupt.index('<div class="zweispaltig abschnitt">'):]
    hauptspalte, spalte = zwei.split('<div class="seitenspalte">', 1)
    karten = _karten(hauptspalte)
    assert _art(karten[0]) == "aufmacher" and 'fetchpriority="high"' in karten[0], "Seite 1 beginnt mit dem Aufmacher der Rubrik"
    liste = karten[1:]
    assert len(liste) >= 3 and all(_art(k) == "links" for k in liste), "alle weiteren als Liste: Bild links, Text rechts"
    for k in liste:
        rahmen, text = k.split('<div class="karte__text">')
        assert "<img" in rahmen and "signatur-ecke" in rahmen and 'class="titel"' in text and "<time" in text
        assert 'class="schild"' not in k, "in der Rubrik nennt der Seitenkopf die Rubrik"
    assert 'class="vorspann"' in "".join(liste), "Liste mit Vorspann"
    ziele = [re.search(r'href="([^"]+)"', k).group(1) for k in karten]
    assert len(ziele) == len(set(ziele)), "kein Beitrag doppelt"
    # Seitenspalte: Bildzeilen aus anderen Rubriken, nichts aus der Liste
    neben = [k for k in _karten(spalte) if _art(k) == "mini"]
    assert neben and not {re.search(r'href="([^"]+)"', k).group(1) for k in neben} & set(ziele)
    assert 'class="kanal"' in spalte and 'class="ad ad-sidebar' not in spalte
    assert '<nav class="rubriklinks"' in haupt and "<img" not in re.search(r'<nav class="rubriklinks".*?</nav>', haupt, re.S).group(0)
    # Seite 2: nur die Liste, die erste Karte lädt sofort; Seitennavigation
    if 'class="seiten"' in haupt:
        zweite = _main(_seite(wp, "/category/community/page/2/"))
        k2 = _karten(zweite.split('<div class="seitenspalte">', 1)[0])
        assert k2 and all(_art(k) == "links" for k in k2) and 'fetchpriority="high"' in k2[0]
        assert 'aria-label="Seiten"' in zweite and "Seite 2 von" in zweite


def test_suche_liste_mit_hervorhebung_und_leere_suche(wp):
    treffer = _main(_seite(wp, "/?s=tamil"))
    hauptspalte = treffer.split('<div class="seitenspalte">', 1)[0]
    karten = _karten(hauptspalte)
    assert karten and all(_art(k) == "links" for k in karten)
    assert "<mark>" in hauptspalte and re.search(r"\d+ Beitr(?:ag|äge) zu „tamil“", treffer)
    assert all(re.search(r'<h2 class="titel">', k) for k in karten), "Treffer als h2 unter dem Seitentitel"
    assert '<div class="seitenspalte">' in treffer
    leer = _main(_seite(wp, "/?s="))
    assert not _karten(leer) and '<nav class="rubriklinks"' in leer and 'role="search"' in leer
    nichts = _main(_seite(wp, "/?s=qqqxyzgibtesnicht"))
    assert "Nichts gefunden" in nichts and not _karten(nichts)


def test_kino_und_termine_als_karten_ohne_titanflaeche(wp):
    for pfad, kopf in (("/category/kino/", "Im Programm"), ("/events/", "Ab heute")):
        haupt = _main(_seite(wp, pfad))
        assert f">{kopf}</h2>" in haupt and 'class="woche woche--seite"' not in haupt and "signatur--flaeche" not in haupt, pfad
        assert "tafel" not in haupt or 'class="tafel orte' in haupt
        for k in _karten(haupt):
            assert _art(k) in ("oben", "leer"), (pfad, _art(k))
            assert '<div class="imbild">' not in k, f"{pfad}: kein Titel im Bild"
    events = _main(_seite(wp, "/events/"))
    assert "data-ab-heute-liste" in events, "die Filter erreichen die Karten unter „Ab heute“"
    assert "Termin einreichen" in events
