"""„Diese Woche“ ohne laufenden Film: leere Kinokarte neben einem, zwei oder drei Terminen (Theme 3.18.0).

Am 3.12.2026 stand auf der Startseite genau diese Zusammenstellung (kein Film mit Spieltag ab heute, keine Bildkachel,
ein Termin): Die leere Kinokarte („Für diese Woche kennen wir keine tamilische Vorstellung“, .grafik--leer) hat weniger
Text als die Terminkarte, ihr Bild wuchs deshalb 41 px über die Unterkante des Terminbilds hinaus. Die Regel für gleich
hohe Bilder galt nur für .grafik--karte. Am 22.11.2026, als die Bildkanten-Regel entstand, lief ein Film; die
Zusammenstellung kam nicht vor. Gemessen wird mit wordpress/dev/kantenlinie.mjs (Abweichung höchstens 1 px).
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

SKRIPT = pathlib.Path(__file__).resolve().parents[2] / "wordpress" / "dev" / "kantenlinie.mjs"


@pytest.fixture
def termine(wp_cli):
    """Füllt die kommenden Termine von „Diese Woche“ auf die gewünschte Zahl auf und räumt danach auf."""
    ids: list[int] = []

    def auf(anzahl: int) -> None:
        da = len(json.loads(wp_cli("tamil_flush_auswahl(); echo wp_json_encode( tamil_woche_auswahl()['termine'] );")))
        if da > anzahl:
            pytest.skip(f"im Bestand stehen schon {da} kommende Termine (gewünscht {anzahl})")
        for n in range(anzahl - da):
            ids.append(int(wp_cli(
                f"$p = wp_insert_post( array( 'post_title' => 'Terminprobe leere Kinokarte {n}', 'post_status' => 'publish',"
                " 'post_content' => '<p>Ein Satz zum Test.</p>' ) );"
                " update_post_meta( $p, 'event_datum', wp_date( 'Y-m-d', time() + 2 * DAY_IN_SECONDS ) );"
                " update_post_meta( $p, 'event_ort', 'Stadthalle, 12345 Terminstadt' );"
                " $k = get_category_by_slug( 'events' ); if ( $k ) { wp_set_post_categories( $p, array( $k->term_id ) ); }"
                " tamil_flush_auswahl(); echo $p;")))

    yield auf
    if ids:
        wp_cli(f"foreach ( array( {', '.join(map(str, ids))} ) as $id ) {{ wp_delete_post( $id, true ); }} tamil_flush_auswahl();")


@pytest.mark.parametrize("anzahl", [1, 2, 3])
def test_leere_kinokarte_endet_auf_der_linie_der_terminbilder(wp, wp_cli, termine, anzahl):
    if not shutil.which("node"):
        pytest.skip("node fehlt")
    termine(anzahl)
    seite = wp.get("/").text
    woche = seite[seite.index('id="diese-woche"'):]
    woche = woche[:woche.index("</section>")]
    raster = re.search(r'class="woche__raster([^"]*)"', woche).group(1).split()
    if "grafik--leer" not in woche or "ohne-gross" not in raster or "ohne-klein" not in raster:
        pytest.skip("im Bestand läuft ein Film ab heute: die leere Kinokarte kommt nicht vor")
    assert f"termine-{anzahl}" in raster and woche.count("grafik--karte") == anzahl, raster
    lauf = subprocess.run(["node", str(SKRIPT), wp.url, "--alles", "--widths", "820,1024,1280,1440", "/"],
                          capture_output=True, text=True, timeout=300, cwd=SKRIPT.parents[2])
    if lauf.returncode == 2 and "Cannot find module" in lauf.stderr:
        pytest.skip("Playwright für Node fehlt")
    zeilen = [z for z in lauf.stdout.splitlines() if " Diese Woche:" in z]
    assert zeilen and all(z.startswith("ok") for z in zeilen), "\n".join(zeilen) + lauf.stderr[-300:]
    # wirklich als mehrspaltiger Block gemessen: Kinokarte und Terminkarten nebeneinander
    for breite in (1280, 1440):
        treffer = [z for z in zeilen if re.match(rf"ok\s+{breite}\s", z)]
        assert treffer and treffer[0].count(" | ") >= 1, treffer
