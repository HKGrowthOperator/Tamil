"""Theme tamil 4.0.0: Startseite im Nachrichten-Layout (Luis, 3.12.2026; Bauvorgabe design/richtungen/satellex/vorgabe.md).

Geprüft wird der Aufbau (Aufmacher mit Text neben dem Bild, drei Bildzeilen, Seitenspalte, Textspalten, Dreierraster),
dass kein Beitrag in einem Abschnitt doppelt steht, dass jede Bildkarte Bild, Punktbogen und einen verlinkten Titel am
Bild hat (nie im Bild: „Die Schrift muss einzeln sein“), dass reine Textzeilen als solche gekennzeichnet sind und
dass die Werbeplätze nach F3 an ihrem Ort stehen. Die Startseiten-Proben (/?probe=…) und der Wow-Aufmacher sind
entfallen; der Parameter hat keine Wirkung mehr.

„Tamil in meiner Stadt“ ist jetzt ein normaler Abschnitt der Startseite. Seine Regeln aus 3.16.1 und 3.17.1 gelten
weiter und stehen hier: eine erklärte Kinozahl („ab heute noch N von M Kinos“), vergangene Termine als „war am …“,
Städte mit zwei älteren Beiträgen sind wählbar, unter „Alle Städte“ nur Geschichten der letzten 60 Tage, ein für die
Stadt leeres Fach zeigt den Bestand aus allen Städten, die Stadtwahl lässt (mit Bewegung) alle Karten stehen. Dazu die
Regel von Luis (22.11.2026): Bildkanten mehrspaltiger Blöcke liegen auf gemeinsamen Linien (wordpress/dev/kantenlinie.mjs).
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

ENTFALLEN = ("probe-wahl", "oben--probe", "probe-cover", "probe-news", "probe-community", "probe-ausgabe", "data-streifen",
             "assets/js/streifen.js", "assets/js/wow.js", "wow-decke", "imbild-anr", 'class="imbild"', 'class="kacheln', "kachel__ta", "rubrik-ta")


def _seite(wp, pfad: str) -> str:
    r = wp.get(pfad, headers={"Cache-Control": "no-cache"})
    assert r.status_code == 200, pfad
    return r.text


def _main(html: str) -> str:
    m = re.search(r"<main\b.*?</main>", html, re.S)
    assert m, "kein <main>"
    return m.group(0)


def _stadt(html: str) -> str:
    m = re.search(r'<section class="abschnitt stadt innen.*?</section>', html, re.S)
    assert m, "Abschnitt „Tamil in meiner Stadt“ fehlt"
    return m.group(0)


def _karten(html: str) -> list[str]:
    """Alle Karten (tamil_karte()): vom öffnenden <article|li … data-karte="…"> bis zum Ende ihres Links."""
    return re.findall(r'<(?:article|li)\b[^>]*\bdata-karte="[a-z]+"[^>]*>.*?</a>', html, re.S)


def _art(karte: str) -> str:
    return re.search(r'data-karte="([a-z]+)"', karte).group(1)


def _ziel(karte: str) -> str:
    return re.search(r'<a class="anr" href="([^"]+)"', karte).group(1)


def _plaetze(html: str) -> list[str]:
    return re.findall(r'class="ad ad-([a-z-]+)', html)


def _teil(html: str, start: str, ende: str) -> str:
    a = html.index(start)
    return html[a:html.index(ende, a)]


# --- Aufbau ----------------------------------------------------------------------------------------------------------

def test_aufbau_aufmacher_bildzeilen_seitenspalte_textspalten_dreierraster(wp):
    seite = _seite(wp, "/")
    haupt = _main(seite)
    for rest in ENTFALLEN:
        assert rest not in seite, f"Rest des alten Aufbaus: {rest}"
    # Kopf: dunkle Leiste, Logo, mittige Rubrikzeile, Zeile „Neu“
    assert seite.index('class="kopfzeile"') < seite.index('class="kopf__logo"') < seite.index('<nav class="band"') < seite.index('<nav class="neu"') < seite.index("<main")
    assert "Newsletter" not in seite and 'type="email"' not in haupt, "kein Newsletter, kein Anmeldefeld"
    # Aufmacher: Bild im Rahmen, Titel, Vorspann und Datum daneben im selben Link, nicht im Bild
    oben = _teil(haupt, '<div class="innen oben', '<div class="innen zweispaltig">')
    auf = re.search(r'<article class="karte karte--aufmacher aufmacher" data-karte="aufmacher">.*?</article>', oben, re.S).group(0)
    rahmen, text = auf.split('<div class="karte__text">')
    assert "<img" in rahmen and 'class="schild"' in rahmen and "signatur-ecke" in rahmen and 'class="titel"' not in rahmen
    assert re.search(r'<h2 class="titel">[^<]', text) and 'class="vorspann"' in text and "<time" in text
    assert 'fetchpriority="high"' in rahmen, "das Aufmacherbild lädt zuerst"
    minis = [k for k in _karten(oben) if _art(k) == "mini"]
    assert len(minis) == 3, "drei kleine Bildzeilen neben dem Aufmacher"
    # darunter Hauptspalte (vier Textspalten, „Neu“ im Dreierraster) und Seitenspalte
    zwei = _teil(haupt, '<div class="innen zweispaltig">', 'id="diese-woche"')
    spalte = zwei[zwei.index('<div class="seitenspalte">'):]
    spalte = spalte[:spalte.index('anzeige-zwischen')] if "anzeige-zwischen" in spalte else spalte  # danach folgt Werbeplatz 01
    hauptspalte = zwei[:zwei.index('<div class="seitenspalte">')]
    texte = [k for k in _karten(_teil(hauptspalte, '<ul class="textspalten">', "</ul>"))]
    assert len(texte) == 4 and all(_art(k) == "text" and "<img" not in k and 'class="rahmen' not in k for k in texte)
    raster = [k for k in _karten(_teil(hauptspalte, '<ul class="raster raster--haupt">', "</ul>"))]
    assert raster and len(raster) % 3 == 0 and all(_art(k) == "oben" for k in raster), "volle Dreierreihen"
    assert 'class="kanal"' in spalte and "whatsapp.com/channel/" in spalte and "<form" not in spalte and "<input" not in spalte
    empfohlen = _karten(_teil(spalte, 'id="t-empfohlen"', "</ul>"))
    assert 2 <= len(empfohlen) <= 4 and all(_art(k) == "text" for k in empfohlen), "„Empfohlen“ als reine Textliste"
    assert 'class="ad ' not in spalte, "F3 nennt auf der Startseite keinen Platz in der Seitenspalte"
    # Abschnitte danach: Diese Woche, Tamil in meiner Stadt (beide hell, als normale Abschnitte), Rubriken
    assert haupt.index('id="diese-woche"') < haupt.index('id="meine-stadt"') < haupt.index('class="abschnitt rubrikblock innen"')
    assert "assets/js/stadt.js" in seite and "data-stadt-bereich" in haupt
    assert 'class="gross gross--spalten-' in haupt and 'data-karte="gross"' in haupt, "ein Abschnitt mit großem Bild und Bildzeilen"


def test_probe_parameter_hat_keine_wirkung_mehr(wp, wp_cli):
    """Die vier Startseiten-Proben und der Wow-Aufmacher sind entfallen: kein Schalter, keine Funktionen, ?probe= ändert nichts."""
    normal = [_ziel(k) for k in _karten(_main(_seite(wp, "/")))]
    for probe in ("cover", "news", "community", "ausgabe"):
        seite = _seite(wp, f"/?probe={probe}")
        assert [_ziel(k) for k in _karten(_main(seite))] == normal, probe
        assert all(rest not in seite for rest in ENTFALLEN), probe
    weg = json.loads(wp_cli("echo wp_json_encode( array( function_exists( 'tamil_probe' ), function_exists( 'tamil_wow_auf_seite' ),"
                            " isset( tamil_customizer_felder()['startseiten_proben'] ), isset( tamil_customizer_felder()['wow_aufmacher'] ) ) );"))
    assert weg == [False, False, False, False]


def test_kein_beitrag_doppelt_im_selben_abschnitt(wp):
    haupt = _main(_seite(wp, "/"))
    # erster Bereich (Aufmacher, Bildzeilen, Textspalten, „Neu“, „Empfohlen“) und alle Rubrikblöcke: jeder Beitrag einmal
    erster = _teil(haupt, '<div class="innen oben', 'id="diese-woche"')
    bloecke = re.findall(r'<section class="abschnitt rubrikblock innen".*?</section>', haupt, re.S)
    assert bloecke, "es gibt Rubrikblöcke"
    ziele = [_ziel(k) for k in _karten(erster)] + [_ziel(k) for b in bloecke for k in _karten(b)]
    assert len(ziele) == len(set(ziele)), "Dublette: " + ", ".join(sorted({z for z in ziele if ziele.count(z) > 1}))
    # je Abschnitt für sich (auch „Diese Woche“ und „Tamil in meiner Stadt“, die denselben Film oder Termin zeigen dürfen)
    for name, teil in (("Diese Woche", _teil(haupt, 'id="diese-woche"', "</section>")), ("Tamil in meiner Stadt", _stadt(haupt))):
        z = [_ziel(k) for k in _karten(teil)]
        assert len(z) == len(set(z)), name


def test_jede_bildkarte_mit_bild_punktbogen_und_verlinktem_titel_am_bild(wp):
    """Neue Regel (löst „Titel im Bild“ vom 20.11.2026 ab): Jede Bildkarte hat ein Bild im Rahmen, den Punktbogen und
    ihren Titel im selben Link, unter oder neben dem Bild und nie im Bild (auch nicht im großen Bild). Reine
    Textzeilen sind gekennzeichnet (data-karte="text"), haben kein Bild und einen verlinkten Titel."""
    arten: dict[str, int] = {}
    for pfad in ("/", "/category/community/", "/category/kino/", "/events/", "/?s=tamil"):
        for karte in _karten(_main(_seite(wp, pfad))):
            art = _art(karte)
            arten[art] = arten.get(art, 0) + 1
            kurz = re.sub(r"<[^>]+>", " ", karte)[-70:]
            link = karte[karte.index('<a class="anr" href="'):]
            assert re.search(r'<h[234] class="titel">\s*[^<\s]', link) or re.search(r'<h[234] class="titel"><(?:span|mark)', link), f"{pfad}: Titel fehlt im Link: {kurz}"
            if art == "text":
                assert "<img" not in karte and 'class="rahmen' not in karte, f"{pfad}: Textzeile mit Bild: {kurz}"
                continue
            rahmen = re.search(r'<div class="rahmen [^"]*">(.*?)</div><div class="karte__text">', link, re.S)
            assert rahmen and "<img" in rahmen.group(1), f"{pfad}: kein Bild im Rahmen: {kurz}"
            if art == "leer":
                continue
            assert 'class="signatur-ecke' in rahmen.group(1), f"{pfad}: Punktbogen fehlt: {kurz}"
            assert 'class="titel"' not in rahmen.group(1) and "<time" not in rahmen.group(1) and "imbild" not in karte, f"{pfad}: Schrift im Bild: {art} {kurz}"
            # im Rahmen stehen nur Bild, Rubrik-Schild, Schild „Symbolbild“ und Punktbogen
            rest = re.sub(r'<img[^>]*>|<span class="schild">[^<]*</span>|<span class="symbolbild"[^>]*>.*?</span></span>|<span class="signatur-ecke[^"]*"[^>]*></span>', "", rahmen.group(1), flags=re.S)
            assert rest.strip() == "", f"{pfad}: im Bildrahmen steht mehr als Bild, Schilder und Punktbogen: {rest[:80]}"
    assert arten.get("aufmacher", 0) >= 2 and arten.get("oben", 0) >= 12 and arten.get("links", 0) >= 4 and arten.get("mini", 0) >= 6
    assert arten.get("text", 0) >= 6 and arten.get("gross", 0) >= 1 and "imbild" not in arten, arten


def test_werbeplaetze_nach_f3_bleiben_an_ihrem_ort(wp):
    seite = _seite(wp, "/")
    assert {"leaderboard", "billboard", "footer"} <= set(_plaetze(seite)) and "sidebar" not in _plaetze(seite), _plaetze(seite)
    assert _plaetze(seite).count("leaderboard") == 1 and _plaetze(seite).count("billboard") == 1 and _plaetze(seite).count("footer") == 1
    haupt = _main(seite)
    # nichts über dem ersten Beitrag; das Leaderboard unter dem ersten Abschnitt, vor „Diese Woche“
    assert haupt.index('class="ad ') > haupt.index("<article"), "keine Anzeige über dem ersten Beitrag"
    board = haupt.index('class="ad ad-leaderboard')
    assert haupt.index('<div class="seitenspalte">') < board < haupt.index('id="diese-woche"')
    assert 'class="ad ' not in _stadt(seite), "keine Anzeige in „Tamil in meiner Stadt“"
    # Billboard nach „Küche“, vor den übrigen Rubrikblöcken
    kueche = haupt.index('id="t-rubrik-kueche"')
    bill = haupt.index('class="ad ad-billboard')
    danach = [m.start() for m in re.finditer(r'<section class="abschnitt rubrikblock innen"', haupt) if m.start() > kueche]
    assert kueche < bill and all(bill < x for x in danach) and danach, "Billboard nach „Küche“ vor den Rubrikblöcken"
    # Fuß-Platz über dem Fuß, Handy-Leiste nach dem Fuß
    assert seite.index("</main>") < seite.index('class="ad ad-footer') < seite.index('<footer class="fuss">')
    if "ad-mobile" in seite:
        assert seite.index('<footer class="fuss">') < seite.index('id="ad-mobile"')


# --- „Tamil in meiner Stadt“: Regeln aus 3.16.1 ---------------------------------------------------------------------------

def test_staedte_aus_freitext_ohne_laender_und_einrichtungen(wp_cli):
    def namen(ort: str) -> list[str]:
        return list(json.loads(wp_cli(f"echo wp_json_encode( array_values( tamil_stadt_namen( '{ort}' ) ) );")))

    assert namen("Viersen, Arnsberg, Hannover, Stuttgart und Landau, Deutschland") == ["Viersen", "Arnsberg", "Hannover", "Stuttgart", "Landau"]
    assert namen("Deutschland") == [] and namen("Kanton Solothurn") == [] and namen("Sri Lanka") == []
    assert namen("CH-4056 Basel, Schweiz") == ["Basel"] and namen("Lysbüchelplatz 1, 4056 Basel") == ["Basel"]
    assert namen("Bern (Bundesplatz) / Zürich; Tamilalayams") == ["Bern", "Zürich"]


def test_kino_nur_mit_vorstellung_ab_heute(wp_cli):
    code = ("$h = '2026-11-21'; echo wp_json_encode( array("
            " (bool) tamil_stadt_kino_laeuft( array( 'termine' => array( '2026-10-16T19:30', '2026-11-20T19:30' ) ), $h ),"
            " tamil_stadt_kino_laeuft( array( 'termine' => array( '2026-11-20T19:30', '2026-11-21T19:30', '2026-11-23T16:00' ) ), $h )['termine'] ?? null,"
            " (bool) tamil_stadt_kino_laeuft( array( 'von' => '2026-11-19', 'bis' => '2026-11-20' ), $h ),"
            " (bool) tamil_stadt_kino_laeuft( array( 'von' => '2026-11-19', 'bis' => '2026-11-25' ), $h ),"
            " (bool) tamil_stadt_kino_laeuft( array( 'von' => '2026-11-19' ), $h ) ) );")
    assert json.loads(wp_cli(code)) == [False, ["2026-11-21T19:30", "2026-11-23T16:00"], False, True, True]
    # keine vergangenen Vorstellungen oder Termine im Abschnitt, jede Stadt der Auswahl hat mindestens ein gefülltes Fach
    d = json.loads(wp_cli(
        "$d = tamil_stadt_daten(); $h = current_time( 'Y-m-d' ); $alt = 0;"
        " foreach ( $d['termine'] as $t ) { if ( substr( (string) get_post_meta( $t['id'], 'event_datum', true ), 0, 10 ) < $h ) { ++$alt; } }"
        " $voll = array(); foreach ( $d['staedte'] as $s => $n ) { $z = 0;"
        "   foreach ( $d['filme'] as $f ) { $z += isset( $f['orte'][ $s ] ) ? 1 : 0; }"
        "   foreach ( $d['termine'] as $t ) { $z += $t['stadt'] === $s ? 1 : 0; }"
        "   foreach ( $d['geschichten'] as $g ) { $z += in_array( $s, $g['staedte'], true ) ? 1 : 0; } $voll[ $s ] = $z; }"
        " echo wp_json_encode( array( 'alt' => $alt, 'voll' => (object) $voll ) );"))
    assert d["alt"] == 0 and all(z >= 1 for z in d["voll"].values()), d


# --- 3.16.1: Wahrheits- und Datenfehler aus der Kritik vom 22.11.2026 ---------------------------------------------------

@pytest.fixture
def beitraege(wp_cli):
    """Legt Beiträge für einen Test an (Titel, Alter in Tagen, Meta) und löscht sie danach wieder."""
    ids: list[int] = []

    def lege(titel: str, tage: int = 0, meta: dict | None = None) -> int:
        setzen = "".join(f" update_post_meta( $p, '{k}', {v} );" for k, v in (meta or {}).items())
        pid = int(wp_cli(
            f"$p = wp_insert_post( array( 'post_title' => '{titel}', 'post_status' => 'publish', 'post_content' => '<p>Ein Satz zum Test.</p>',"
            f" 'post_date' => wp_date( 'Y-m-d H:i:s', time() - {tage} * DAY_IN_SECONDS - 60 ) ) );{setzen} echo $p;"))
        ids.append(pid)
        return pid

    yield lege
    if ids:
        wp_cli(f"foreach ( array( {', '.join(map(str, ids))} ) as $id ) {{ wp_delete_post( $id, true ); }} tamil_flush_auswahl();")


def _tag(tage: int) -> str:
    """PHP-Ausdruck für heute plus `tage` als JJJJ-MM-TT (Zeitzone der Website)."""
    return f"wp_date( 'Y-m-d', strtotime( current_time( 'Y-m-d' ) . ' {tage:+d} days' ) )"

def test_kinozahl_im_stadtbereich_sagt_was_sie_zaehlt(wp, wp_cli, beitraege):
    """P0-1: „Diese Woche“ nennt alle Kinos der Kinoliste, der Stadtbereich nur die mit Vorstellung ab heute. Weichen
    die Zahlen ab, steht im Stadtbereich „ab heute noch N von M Kinos“ und M ist die Zahl aus „Diese Woche“."""
    kino = lambda stadt, tage: f"array( 'kino' => 'Probekino {stadt}', 'stadt' => '{stadt}', 'land' => 'DE', 'termine' => array( {_tag(tage)} ) )"  # noqa: E731
    beitraege("Kinoliste Zahlenfilm Qwertz", 0, {"kino_fakten": "wp_json_encode( array( 'film' => 'Zahlenfilm Qwertz', 'kinos' => array( "
                                                  f"{kino('Altdorf', -1)}, {kino('Altheim', -1)}, {kino('Neustadt', 1)} ) ) )"})
    beitraege("Kinoliste Ganzfilm Asdfgh", 0, {"kino_fakten": "wp_json_encode( array( 'film' => 'Ganzfilm Asdfgh', 'kinos' => array( "
                                                f"{kino('Neustadt', 0)}, {kino('Neuheim', 2)} ) ) )"})
    wp_cli("tamil_flush_auswahl();")
    seite = _seite(wp, "/")

    def zahl(bereich: str, film: str) -> str:
        karte = next(k for k in _karten(bereich) if f">{film}<" in k)
        return re.sub(r"<[^>]+>", "", re.search(r'<p class="meta[^"]*">.*?</p>', karte, re.S).group(0))

    woche = seite[seite.index('id="diese-woche"'):]
    assert "3 Kinos" in zahl(woche, "Zahlenfilm Qwertz"), "„Diese Woche“ zählt alle Kinos der Liste"
    stadt = zahl(_stadt(seite), "Zahlenfilm Qwertz")
    assert "ab heute noch 1 von 3 Kinos" in stadt, f"Stadtbereich nennt Zählweise und Gesamtzahl: {stadt}"
    assert not re.search(r"\b1 Kino\b", stadt), "nicht „1 Kino“ ohne Erklärung neben „3 Kinos“"
    # laufen noch alle Kinos, stehen überall dieselben Worte
    assert "2 Kinos" in zahl(_stadt(seite), "Ganzfilm Asdfgh") and "ab heute" not in zahl(_stadt(seite), "Ganzfilm Asdfgh")
    assert "2 Kinos" in zahl(woche, "Ganzfilm Asdfgh")
    # die Städte ohne Vorstellung ab heute sind nicht wählbar, die mit Vorstellung schon
    auswahl = re.findall(r"<option[^>]*>([^<]+)</option>", _stadt(seite))
    assert "Neustadt" in auswahl and "Neuheim" in auswahl and "Altdorf" not in auswahl and "Altheim" not in auswahl


def test_vergangener_termin_steht_als_vergangen_am_anreisser(wp_cli, beitraege):
    """Ein Termin vor heute steht nie da wie eine Ankündigung: „Termin: war am …“ (Aufmacher, Rubrik-Aufmacher,
    Geschichten in „Tamil in meiner Stadt“)."""
    def feld(tage: int, ende: int | None = None) -> str:
        meta = {"event_datum": _tag(tage), "event_ort": "'Stadtbibliothek, 5000 Aarau'"} | ({"event_ende": _tag(ende)} if ende is not None else {})
        pid = beitraege(f"Terminprobe {tage} {ende}", 3, meta)
        html = wp_cli(f"echo tamil_termin_hinweis( {pid} );")
        return re.sub(r"<[^>]+>", "", re.search(r'<p class="karte__angaben karte__termin">(.*?)</p>', html, re.S).group(1))

    gestern, heute, morgen = feld(-1), feld(0), feld(1)
    assert re.fullmatch(r"Termin: war am \S+, \d{1,2}\. \S+ \d{4}", gestern), gestern
    assert "war" not in heute and "war" not in morgen, "heute und kommende Termine bleiben Ankündigung"
    assert re.fullmatch(r"Termin: \S+, \d{1,2}\. \S+ \d{4}", morgen), morgen
    assert feld(-3, -1).startswith("Termin: war vom "), "Zeitraum, der gestern endete"
    assert "war" not in feld(-3, 0), "Zeitraum, der heute noch läuft"
    assert wp_cli(f"echo tamil_termin_hinweis( {beitraege('Ohne Termin', 1)} );").strip() == "", "ohne Termin kein Hinweis"
    assert json.loads(wp_cli(f"echo wp_json_encode( array( tamil_termin_vorbei( {_tag(-1)} ), tamil_termin_vorbei( {_tag(0)} ),"
                             f" tamil_termin_vorbei( {_tag(-2)}, {_tag(0)} ), tamil_termin_vorbei( '' ) ) );")) == [True, False, False, False]



@pytest.fixture
def staedte_bestand(wp_cli, beitraege):
    """Zwei alte Beiträge aus „Altenhausen“ (200 Tage), davor 26 neuere Beiträge mit Ort ohne Stadt, dazu ein frischer
    aus „Frischdorf“ und einer aus „Altenhausen und Frischdorf“ von vor 70 Tagen."""
    alt = [beitraege(f"Stadtprobe Altenhausen {n}", 200 + n, {"ort": "'Altenhausen, Deutschland'"}) for n in (1, 2)]
    ids = wp_cli("$ids = array(); for ( $i = 0; $i < 26; $i++ ) { $p = wp_insert_post( array( 'post_title' => 'Stadtprobe Füller ' . $i,"
                 " 'post_status' => 'publish', 'post_content' => '<p>x</p>', 'post_date' => wp_date( 'Y-m-d H:i:s', time() - ( 100 + $i ) * DAY_IN_SECONDS ) ) );"
                 " update_post_meta( $p, 'ort', 'Deutschland' ); $ids[] = $p; } echo wp_json_encode( $ids );")
    frisch = beitraege("Stadtprobe Frischdorf", 2, {"ort": "'Frischdorf'"})
    mittel = beitraege("Stadtprobe beide Orte", 70, {"ort": "'Altenhausen und Frischdorf'"})
    wp_cli("tamil_flush_auswahl();")
    yield {"alt": alt, "frisch": frisch, "mittel": mittel}
    wp_cli(f"foreach ( json_decode( '{ids.strip()}' ) as $id ) {{ wp_delete_post( (int) $id, true ); }} tamil_flush_auswahl();")


def test_stadt_mit_zwei_aelteren_beitraegen_ist_waehlbar(wp, wp_cli, staedte_bestand):
    """P1-a: Jede Stadt mit Kino ab heute, kommendem Termin oder zwei Beiträgen ist wählbar, auch wenn ihre Beiträge
    nicht unter den 24 neuesten mit Ort stehen (bis 3.16.0 wurden nur diese gezählt)."""
    stadt = _stadt(_seite(wp, "/"))
    auswahl = re.findall(r'<option value="([^"]*)">', stadt)
    assert "altenhausen" in auswahl, "drei Beiträge, zwei davon 200 Tage alt"
    assert "frischdorf" in auswahl, "zwei Beiträge"
    assert json.loads(wp_cli("echo wp_json_encode( TAMIL_STADT_VORRAT );")) >= 100
    # die Karten der Stadt stehen im HTML (höchstens drei je Stadt), damit die Wahl etwas zeigt
    karten = re.findall(r"<li[^>]*data-stadt-karte[^>]*>", stadt[stadt.index('stadt__fach--geschichten'):])
    assert 2 <= sum("altenhausen" in re.search(r'data-stadt="([^"]*)"', k).group(1).split() for k in karten) <= 3


def test_alle_staedte_zeigt_nur_geschichten_der_letzten_60_tage(wp, wp_cli, staedte_bestand):
    """P1-b: Unter „Alle Städte“ (so steht der Abschnitt ohne Skript im HTML) stehen nur die neuesten Geschichten mit
    Ortsbezug, höchstens 60 Tage alt; ältere warten verborgen auf die Wahl ihrer Stadt."""
    assert json.loads(wp_cli("echo wp_json_encode( TAMIL_STADT_TAGE );")) == 60
    d = json.loads(wp_cli("$h = strtotime( current_time( 'Y-m-d' ) . ' 00:00:00 ' . wp_timezone_string() ); echo wp_json_encode( array_map( static fn( $g ) => array("
                          " 'id' => $g['id'], 'alle' => $g['alle'], 'tage' => (int) floor( ( $h - get_post_timestamp( $g['id'] ) ) / DAY_IN_SECONDS ),"
                          " 'link' => get_permalink( $g['id'] ) ), tamil_stadt_daten()['geschichten'] ) );"))
    nach_id = {g["id"]: g for g in d}
    assert nach_id[staedte_bestand["frisch"]]["alle"] is True
    assert all(nach_id[i]["alle"] is False for i in (*staedte_bestand["alt"], staedte_bestand["mittel"])), "über 60 Tage: nicht unter „Alle Städte“"
    assert all(g["tage"] < 60 for g in d if g["alle"]) and 1 <= sum(g["alle"] for g in d) <= 3
    assert [g["tage"] for g in d] == sorted(g["tage"] for g in d), "neueste zuerst"

    fach = re.search(r'<div class="stadt__fach stadt__fach--geschichten".*?</section>', _stadt(_seite(wp, "/")), re.S).group(0)
    assert not re.match(r"<div[^>]*\shidden", fach), "es gibt junge Geschichten: das Fach steht da"
    assert ">Aus den Städten<" in fach, "unter „Alle Städte“ heißt das Fach nicht „Aus der Stadt“"
    for karte in re.findall(r"<li[^>]*data-stadt-karte[^>]*>.*?</li>", fach, re.S):
        g = next(x for x in d if x["link"] in karte)
        kopf = re.match(r"<li[^>]*>", karte).group(0)
        assert ("data-alle" in kopf) == g["alle"] and (" hidden" in kopf) == (not g["alle"]), (g, kopf)


def test_duenne_stadt_fuellt_leere_faecher_mit_dem_bestand_aus_allen_staedten(wp, staedte_bestand, beitraege):
    """P0-4: Mit gespeicherter Stadt besteht der Abschnitt nie nur aus Leersätzen. Ein Fach ohne Inhalt für die Stadt
    zeigt den Bestand aus „Alle Städte“ und sagt es darüber; ein Leersatz steht nur, wenn es nirgends etwas gibt."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    beitraege("Kinoliste Stadtfilm Yxcvb", 0, {"kino_fakten": "wp_json_encode( array( 'film' => 'Stadtfilm Yxcvb', 'kinos' => array( array("
                                                f" 'kino' => 'Probekino', 'stadt' => 'Kinohausen', 'land' => 'DE', 'termine' => array( {_tag(1)} ) ) ) ) )"})
    messen = """() => { const b = document.querySelector('[data-stadt-bereich]'); const sichtbar = e => !!e && e.getClientRects().length > 0;
        return { titel: b.querySelector('[data-stadt-name]').textContent, status: b.querySelector('[data-stadt-status]').textContent,
          faecher: Object.fromEntries([...b.querySelectorAll('[data-fach]')].map(f => [f.dataset.fach, {
            sichtbar: sichtbar(f), karten: [...f.querySelectorAll('[data-stadt-karte]')].filter(sichtbar).map(k => k.dataset.stadt.split(' ')),
            alle: f.querySelectorAll('[data-stadt-karte][data-alle]').length, max: +f.dataset.max,
            ersatz: sichtbar(f.querySelector('[data-ersatz]')) ? f.querySelector('[data-ersatz]').textContent : '',
            art: f.querySelector('.stadt__art').textContent,
            orte: sichtbar(f.querySelector('.karte__angaben')) }])),
          leer: [...b.querySelectorAll('[data-leer]')].filter(sichtbar).map(p => p.dataset.leer),
          fett: [...b.querySelectorAll('.stadt__leer, .stadt__leer a')].map(e => +getComputedStyle(e).fontWeight) }; }"""
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as fehler:  # noqa: BLE001 – ohne Browser keine Messung
            pytest.skip(f"Chromium nicht startbar: {fehler}")
        for breite in (390, 1440):
            kontext = browser.new_context(viewport={"width": breite, "height": 844})
            kontext.add_init_script("try { localStorage.setItem('tamil_stadt', JSON.stringify({ slug: 'altenhausen', name: 'Altenhausen' })); } catch (e) {}")
            seite = kontext.new_page()
            seite.goto(f"{wp.url}/", wait_until="domcontentloaded")
            m = seite.evaluate(messen)
            assert m["titel"] == "Altenhausen", "die gespeicherte Stadt ist gewählt"
            f = m["faecher"]
            # Geschichten: die eigenen der Stadt, ohne Ersatzzeile
            assert f["geschichten"]["sichtbar"] and f["geschichten"]["ersatz"] == "" and f["geschichten"]["art"] == "Aus der Stadt"
            assert f["geschichten"]["karten"] and all("altenhausen" in k for k in f["geschichten"]["karten"])
            # Kino und Termine: Altenhausen hat nichts, also der Bestand aus allen Städten mit Beschriftung
            assert f["kino"]["alle"] >= 1 and f["kino"]["sichtbar"], (breite, f["kino"])
            assert len(f["kino"]["karten"]) == min(f["kino"]["max"], f["kino"]["alle"])
            assert f["kino"]["ersatz"] == "In Altenhausen gerade kein Film. Im Kino anderswo:"
            assert f["kino"]["orte"], "im aufgefüllten Fach steht, in welchen Städten der Film läuft"
            if f["termine"]["alle"]:
                assert f["termine"]["sichtbar"] and f["termine"]["ersatz"] == "Für Altenhausen steht kein Termin im Kalender. Termine anderswo:"
                assert "termine" not in m["leer"]
            else:
                assert m["leer"] == ["termine"], "Leersatz nur, wenn es auch anderswo nichts gibt"
            assert "kino" not in m["leer"] and "geschichten" not in m["leer"]
            assert max(m["fett"]) <= 400, "Leersätze und ihre Links sind nicht fett"
            # eine Stadt mit Kino, aber ohne Geschichte: Geschichten von anderswo, beschriftet
            seite.select_option("#stadt-wahl", "kinohausen")
            seite.wait_for_function("document.querySelector('[data-stadt-status]').textContent.startsWith('Kinohausen')")
            m = seite.evaluate(messen)
            f = m["faecher"]
            assert f["kino"]["ersatz"] == "" and all("kinohausen" in k for k in f["kino"]["karten"]) and not f["kino"]["orte"]
            assert f["geschichten"]["sichtbar"] and f["geschichten"]["art"] == "Aus den Städten"
            assert f["geschichten"]["ersatz"] == "Aus Kinohausen haben wir noch keine Geschichte. Aus anderen Städten:"
            assert m["status"] == "Kinohausen: 1 Film im Kino, kein Termin, keine Geschichte.", "die Ansage zählt nur, was aus der Stadt selbst kommt"
            # zurück zu „Alle Städte“: keine Ersatzzeilen
            seite.select_option("#stadt-wahl", "")
            seite.wait_for_function("document.querySelector('[data-stadt-status]').textContent.startsWith('Alle Städte')")
            assert all(x["ersatz"] == "" for x in seite.evaluate(messen)["faecher"].values())
            kontext.close()
        browser.close()


# --- 3.17.0: vierte Probe „Ausgabe“ ------------------------------------------------------------------------------------

def _streifen(html: str) -> str:
    m = re.search(r'<section class="streifen".*?</section>', html, re.S)
    assert m, "Stadtstreifen fehlt"
    return m.group(0)


# --- Stadtwahl mit Bewegung, Bildkanten ----------------------------------------------------------------------------------

def _playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright für Python fehlt")
    return sync_playwright


def _chromium(pw):
    try:
        return pw.chromium.launch()
    except Exception as fehler:  # noqa: BLE001 – ohne Browser keine Messung
        pytest.skip(f"Chromium nicht startbar: {fehler}")


@pytest.fixture
def streifen_bestand(wp_cli, beitraege):
    """Zwei Städte mit je einem Film ab morgen (Kinohausen, Filmstadt) und ein Termin morgen in einer dritten Stadt."""
    kino = lambda n, stadt: f"array( 'kino' => 'Probekino {n}', 'stadt' => '{stadt}', 'land' => 'DE', 'termine' => array( {_tag(1)} ) )"  # noqa: E731
    for n, stadt in ((1, "Kinohausen"), (2, "Filmstadt")):
        beitraege(f"Kinoliste Wahlfilm {n}", 0, {"kino_fakten": f"wp_json_encode( array( 'film' => 'Wahlfilm {n}', 'kinos' => array( {kino(n, stadt)} ) ) )"})
    termin = beitraege("Terminprobe Streifen Morgen", 0, {"event_datum": _tag(1), "event_ort": "'Stadthalle, 12345 Terminstadt'"})
    wp_cli(f"$k = get_category_by_slug( 'events' ); if ( $k ) {{ wp_set_post_categories( {termin}, array( $k->term_id ) ); }} tamil_flush_auswahl();")



def test_stadtwahl_mit_bewegung_laesst_die_karten_stehen(wp, streifen_bestand):
    """Ohne „Bewegung reduzieren“ bereitet app.js das Einblenden der Karten vor (Klasse .ein an Karten unter dem
    Bildschirm). Die Stadtwahl darf dabei keiner Karte den Inhalt nehmen und keine unsichtbar zurücklassen (bis 3.17.0
    leerte sie Karten). Der Test spielt die Wahl MIT Bewegung durch: Stadt, „Alle Städte“, zweite Stadt."""
    sync_playwright = _playwright()
    messen = """() => { const b = document.querySelector('[data-stadt-bereich]'); const da = e => !!e && e.getClientRects().length > 0;
        return { status: b.querySelector('[data-stadt-status]').textContent,
          karten: [...b.querySelectorAll('[data-stadt-karte]')].filter(da).map(k => ({ titel: ((k.querySelector('.titel') || {}).textContent || '').trim(),
            hoch: Math.round(k.getBoundingClientRect().height), bild: !!k.querySelector('img'), deckend: getComputedStyle(k).opacity })),
          leere: [...b.querySelectorAll('[data-stadt-karte]')].filter(k => !k.querySelector('.titel')).length,
          deckend: getComputedStyle(b.querySelector('[data-stadt-inhalt]')).opacity }; }"""
    with sync_playwright() as pw:
        browser = _chromium(pw)
        for breite, hoehe in ((390, 844), (1440, 900)):
            kontext = browser.new_context(viewport={"width": breite, "height": hoehe}, reduced_motion="no-preference")
            seite = kontext.new_page()
            seite.goto(f"{wp.url}/", wait_until="load")
            assert seite.evaluate("matchMedia('(prefers-reduced-motion: no-preference)').matches"), "der Test läuft mit Bewegung"
            # app.js hat das Einblenden vorbereitet; der Abschnitt wird ins Bild geholt wie beim Lesen
            seite.wait_for_function("document.documentElement.classList.contains('bewegt')", timeout=15000)
            seite.evaluate("document.querySelector('[data-stadt-bereich]').scrollIntoView({ block: 'start' })")
            seite.wait_for_timeout(900)
            vorher = seite.evaluate(messen)
            assert vorher["karten"] and vorher["leere"] == 0, (breite, vorher)
            for slug, name in (("kinohausen", "Kinohausen"), ("", "Alle Städte"), ("filmstadt", "Filmstadt")):
                seite.select_option("#stadt-wahl", slug)
                seite.wait_for_function(f"document.querySelector('[data-stadt-status]').textContent.startsWith('{name}')")
                seite.wait_for_timeout(400)  # das Umblenden (160 ms) ist vorbei
                m = seite.evaluate(messen)
                assert m["leere"] == 0, (breite, name, "keine Karte verliert ihren Inhalt", m)
                assert m["karten"] and all(k["titel"] and k["bild"] and k["hoch"] > 80 for k in m["karten"]), (breite, name, m)
                # jede Karte einmal ins Bild holen (Karten unter dem Bildschirm warten zu Recht auf ihr Einblenden)
                seite.evaluate("async () => { for (const k of document.querySelectorAll('[data-stadt-bereich] [data-stadt-karte]:not([hidden])')) { k.scrollIntoView({ block: 'center' }); await new Promise(r => setTimeout(r, 120)); } }")
                seite.wait_for_timeout(700)  # das Einblenden neu gezeigter Karten ist vorbei
                assert all(k["deckend"] == "1" for k in seite.evaluate(messen)["karten"]), (breite, name, "keine Karte bleibt unsichtbar")
                assert m["deckend"] == "1", "nach dem Umblenden steht der Inhalt wieder da"
                if slug:
                    assert any(k["titel"] == f"Wahlfilm {1 if slug == 'kinohausen' else 2}" for k in m["karten"]), (breite, name, m)
            kontext.close()
        browser.close()



def test_bildkanten_auf_gemeinsamen_linien(wp):
    """Luis, 22.11.2026: „Das muss alles auf einer Höhe sein“. In jedem mehrspaltigen Block der Startseite beginnen die
    Bilder aller Spalten auf einer Linie, das letzte Bild jeder Spalte endet auf einer Linie, und alle Blöcke teilen die
    linke und rechte Kante. Gemessen bei 820, 1280 und 1440 px von wordpress/dev/kantenlinie.mjs (höchstens 1 px)."""
    skript = pathlib.Path(__file__).resolve().parents[2] / "wordpress" / "dev" / "kantenlinie.mjs"
    if not shutil.which("node"):
        pytest.skip("node fehlt")
    lauf = subprocess.run(["node", str(skript), wp.url, "--alles"], capture_output=True, text=True, timeout=600, cwd=skript.parents[2])
    if lauf.returncode == 2 and "Cannot find module" in lauf.stderr:
        pytest.skip("Playwright für Node fehlt")
    zeilen = lauf.stdout.splitlines()
    assert lauf.returncode == 0, "Bildkanten nicht auf Linie:\n" + "\n".join(z for z in zeilen if z.startswith(("SCHIEF", "fehlt"))) + lauf.stderr[-500:]
    # die Messung hat die Blöcke wirklich gesehen (sonst wäre „0 Abweichungen“ leer)
    for block in ("Aufmacher und Bildzeilen", "Neu (Dreierraster der Hauptspalte)", "Rubrik (Dreierraster)", "Rubrik (großes Bild mit Bildzeilen)"):
        for breite in (1280, 1440):
            treffer = [z for z in zeilen if re.match(rf"ok\s+{breite}\s+/\s+{re.escape(block)}:", z)]
            assert treffer and " | " in treffer[0], f"{block} bei {breite} px ist als mehrspaltiger Block gemessen: {treffer}"
