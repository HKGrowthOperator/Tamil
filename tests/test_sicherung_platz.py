"""Sicherung: Bildarchive füllen die Platte nicht, ein Abbruch zerstört keinen guten Stand."""
import pytest

from news_radar import sicherung
from news_radar.store import Store


def _daten(tmp_path):
    daten = tmp_path / "data"
    (daten / "bilder").mkdir(parents=True)
    Store(daten / "radar.sqlite").close()
    return daten, tmp_path / "backup"


def test_nur_die_letzten_bildarchive_bleiben_und_jeder_stand_ist_wiederherstellbar(tmp_path):
    daten, ziel = _daten(tmp_path)
    for tag in range(1, 7):
        (daten / "bilder" / f"b{tag}.jpg").write_bytes(b"x")
        sicherung.erstellen(daten, ziel, f"2027-01-0{tag}")
    (ziel / "fremd.tgz").write_bytes(b"bleibt")
    assert sorted(p.name for p in ziel.glob("bilder-*")) == [f"bilder-2027-01-0{n}.tgz" for n in (4, 5, 6)]
    assert len(list(ziel.glob("radar-*.sqlite"))) == 6 and (ziel / "fremd.tgz").exists()
    for p in (daten / "bilder").iterdir():
        p.unlink()
    sicherung.wiederherstellen(daten, ziel, "2027-01-02")
    assert {"b1.jpg", "b2.jpg"} <= {p.name for p in (daten / "bilder").iterdir()}


def test_abbruch_laesst_den_stand_des_tages_heil(tmp_path, monkeypatch):
    daten, ziel = _daten(tmp_path)
    sicherung.erstellen(daten, ziel, "2027-01-01")
    vorher = (ziel / "bilder-2027-01-01.tgz").read_bytes()

    def voll(*a, **k):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(sicherung.tarfile, "open", voll)
    with pytest.raises(OSError):
        sicherung.erstellen(daten, ziel, "2027-01-01")
    assert (ziel / "bilder-2027-01-01.tgz").read_bytes() == vorher and not list(ziel.glob("*.teil"))
    assert sicherung.pruefen(ziel / "radar-2027-01-01.sqlite")["integritaet"] == "ok"


def test_wiederherstellen_im_container_wie_in_der_anleitung(tmp_path, monkeypatch, capsys):
    """Der Befehl aus docs/betrieb.md suchte neben data/ statt in data/backup und nahm den Stand nicht an: im Notfall
    wäre nichts zurückgekommen."""
    from news_radar.__main__ import main

    daten, _ = _daten(tmp_path)
    monkeypatch.setenv("RADAR_DATA_DIR", str(daten))
    sicherung.erstellen(daten, daten / "backup", "2027-01-01")
    with Store(daten / "radar.sqlite") as s:
        s.event("danach")
    with pytest.raises(SystemExit, match="2027-01-01"):
        main(["sicherung", "wiederherstellen"])
    with pytest.raises(SystemExit, match="fehlt.*Vorhandene Stände.*2027-01-01"):
        main(["sicherung", "wiederherstellen", "2026-12-24"])
    assert main(["sicherung", "wiederherstellen", "2027-01-01"]) == 0
    assert "neu starten" in capsys.readouterr().out
    with Store(daten / "radar.sqlite") as s:
        assert not s.db.execute("SELECT 1 FROM log WHERE event = 'danach'").fetchone()
    assert list(daten.glob("radar.sqlite.vor-restore-*"))
