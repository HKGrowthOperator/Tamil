"""Kopie der Sicherung außerhalb des Servers (S3): Unterschrift, feste Plätze, Rückweg."""
import hashlib
import io
from datetime import datetime, timezone
from urllib.parse import urlsplit

import pytest
import requests

from news_radar import sicherung
from news_radar import sicherung_extern as x
from news_radar.store import Store

Z = x.Ziel("https://fsn1.example/eimer", "KENNUNG", "GEHEIMNIS-XYZ", "fsn1")
AWS = x.Ziel("https://examplebucket.s3.amazonaws.com", "AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
             "us-east-1")
AWS_ZEIT = datetime(2013, 5, 24, tzinfo=timezone.utc)


def test_unterschrift_wie_in_den_beispielen_von_aws():
    k = x.unterschrift(AWS, "GET", AWS.url + "/test.txt", {"Range": "bytes=0-9"}, x.LEER, AWS_ZEIT)
    assert k["authorization"].endswith("Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41")
    k = x.unterschrift(AWS, "PUT", AWS.url + "/test%24file.text", {"Date": "Fri, 24 May 2013 00:00:00 GMT",
                       "x-amz-storage-class": "REDUCED_REDUNDANCY"}, hashlib.sha256(b"Welcome to Amazon S3.").hexdigest(), AWS_ZEIT)
    assert k["authorization"].endswith("Signature=98ad721746da40c64f1a55b78f14c238d841ea1380cd77a1b5971af0ece108bd")


class Speicher:
    """Ein Bucket im Speicher; `kaputt` verfälscht, was ankommt."""

    def __init__(self):
        self.da, self.status, self.kaputt = {}, 0, False

    def request(self, methode, url, headers, timeout, allow_redirects, data=None, stream=False):
        assert url.startswith(Z.url + "/") and not allow_redirects and "GEHEIMNIS" not in str(headers)
        name = urlsplit(url).path.rsplit("/", 1)[-1]
        r = requests.Response()
        r.status_code = self.status or (200 if methode == "PUT" or name in self.da else 404)
        r.raw = io.BytesIO(b"")
        if r.status_code != 200:
            return r
        if methode == "PUT":
            inhalt = data.read()
            assert hashlib.sha256(inhalt).hexdigest() == headers["x-amz-content-sha256"]
            self.da[name] = (inhalt[:-1] if self.kaputt else inhalt, {k: v for k, v in headers.items() if "meta" in k})
            return r
        inhalt, meta = self.da[name]
        r.headers.update({"content-length": str(len(inhalt)), **meta})
        r.raw = io.BytesIO(inhalt if methode == "GET" else b"")
        return r


@pytest.fixture
def s3(monkeypatch):
    s = Speicher()
    monkeypatch.setattr(x.requests, "request", s.request)
    return s


@pytest.fixture
def daten(tmp_path):
    d = tmp_path / "data"
    (d / "bilder").mkdir(parents=True)
    (d / "bilder" / "a.jpg").write_bytes(b"bild")
    store = Store(d / "radar.sqlite")
    store.insert_draft({"uid": "u1", "titel": "Pongal in Hamm"})
    store.close()
    return d


def test_hin_und_zurueck_auf_einen_leeren_server(s3, daten, tmp_path):
    ordner = daten / "backup"
    for tag in range(1, 32):
        sicherung.erstellen(daten, ordner, f"2027-01-{tag:02}")
        x.auslagern(Z, ordner)
    stand = x.ausgelagert(Z)
    assert len(stand) == 13 and set(stand) == set(s3.da)  # elf Plätze für die Datenbank, zwei für Bilder
    db = sorted(s for n, s in stand.items() if n.startswith("radar-tag"))
    assert db == [f"2027-01-{t}" for t in range(25, 32)]
    assert sorted(s for n, s in stand.items() if n.startswith("radar-woche")) == [f"2027-01-{t:02}" for t in (4, 11, 18, 25)]
    neu = tmp_path / "neu"
    dateien = x.holen(Z, neu / "backup")
    assert [p.name for p in dateien] == ["radar-2027-01-31.sqlite", "bilder-2027-01-25.tgz"]
    sicherung.wiederherstellen(neu / "data", neu / "backup", "2027-01-31")
    store = Store(neu / "data" / "radar.sqlite")
    assert store.db.execute("SELECT titel FROM drafts").fetchone()[0] == "Pongal in Hamm"
    store.close()
    assert (neu / "data" / "bilder" / "a.jpg").read_bytes() == b"bild"
    assert not list(ordner.glob("*.teil*")) and not list((neu / "backup").glob("*.teil*"))


def test_fehler_werden_gemeldet_ohne_zugang_zu_nennen(s3, daten):
    ordner = daten / "backup"
    with pytest.raises(x.Fehler, match="Noch keine lokale"):
        x.auslagern(Z, ordner)
    sicherung.erstellen(daten, ordner, "2027-01-04")
    s3.status = 403
    with pytest.raises(x.Fehler, match="Zugang abgelehnt") as e:
        x.auslagern(Z, ordner)
    assert "GEHEIMNIS" not in str(e.value) and "KENNUNG" not in str(e.value)
    s3.status = 307  # eine Umleitung nimmt nie Daten mit
    with pytest.raises(x.Fehler, match="307"):
        x.auslagern(Z, ordner)
    s3.status, s3.kaputt = 0, True
    with pytest.raises(x.Fehler, match="nicht vollständig"):
        x.auslagern(Z, ordner)
    s3.kaputt = False
    x.auslagern(Z, ordner)
    with pytest.raises(x.Fehler, match="Vorhanden: 2027-01-04"):
        x.holen(Z, ordner, "2027-01-01")
    for name in list(s3.da):
        s3.da[name] = (b"y" + s3.da[name][0][1:], s3.da[name][1])
    with pytest.raises(x.Fehler, match="Prüfsumme"):
        x.holen(Z, ordner)
    assert sicherung.pruefen(ordner / "radar-2027-01-04.sqlite")["integritaet"] == "ok"  # der lokale Stand bleibt heil


def test_beschaedigte_sicherung_ueberschreibt_keine_heile(s3, daten):
    ordner = daten / "backup"
    sicherung.erstellen(daten, ordner, "2027-01-04")
    (ordner / "radar-2027-01-05.sqlite").write_bytes(b"kein sqlite" * 100)
    with pytest.raises(Exception):  # noqa: B017 – sqlite3.DatabaseError oder ValueError
        x.auslagern(Z, ordner)
    assert not s3.da


def test_ziel_aus_der_umgebung():
    env = {"SICHERUNG_S3_URL": "https://fsn1.your-objectstorage.com/tamil/", "SICHERUNG_S3_ID": "a", "SICHERUNG_S3_GEHEIMNIS": "b"}
    z = x.ziel_aus(env)
    assert z.url == "https://fsn1.your-objectstorage.com/tamil" and z.region == "fsn1" and x.ziel_aus({}) is None
    assert x.ziel_aus({**env, "SICHERUNG_S3_URL": "https://x.example/tamil"}).region == "auto"
    for falsch in ("http://x.example/tamil", "https://x.example", "https://u:p@x.example/tamil"):
        with pytest.raises(x.Fehler):
            x.ziel_aus({**env, "SICHERUNG_S3_URL": falsch})
