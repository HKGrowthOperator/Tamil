"""Bildpool: mehrere Beiträge entstehen gleichzeitig, keiner verliert oder überschreibt ein Bild des anderen."""

from concurrent.futures import ThreadPoolExecutor

from news_radar.bilder import BildPool
from news_radar.images import FeaturedImage, branded_card


def _bild(n: int) -> FeaturedImage:
    return FeaturedImage(f"bild-{n}".encode(), "x.jpg", "image/jpeg", "", "ki")


def test_gleichzeitig_ablegen_verliert_nichts(tmp_path):
    pools = [BildPool(tmp_path) for _ in range(12)]  # jeder Beitrag öffnet den Pool selbst, alle mit altem Stand
    with ThreadPoolExecutor(6) as ex:
        pfade = list(ex.map(lambda p: p[1].add("tempel", _bild(p[0])), enumerate(pools)))
    assert len(set(pfade)) == 12 and {p.read_bytes() for p in pfade} == {f"bild-{n}".encode() for n in range(12)}
    assert BildPool(tmp_path).anzahl("tempel") == 12


def test_zwei_beitraege_bekommen_verschiedene_bilder(tmp_path):
    pool = BildPool(tmp_path)
    for titel in ("Eins", "Zwei"):
        pool.add("tempel", branded_card(titel, "Kultur", "x"))
    a, b = BildPool(tmp_path), BildPool(tmp_path)
    assert a.pick("tempel", "a").data != b.pick("tempel", "b").data


def test_kaputter_index_ueberschreibt_keine_bilder(tmp_path):
    alt = BildPool(tmp_path).add("tempel", _bild(1))
    (tmp_path / "pool.json").write_text("{halb")
    neu = BildPool(tmp_path).add("tempel", _bild(2))
    assert neu != alt and alt.read_bytes() == b"bild-1"
