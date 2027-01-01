"""Kopie der Sicherung außerhalb des Servers: S3-kompatibler Speicher (Hetzner Object Storage, Cloudflare R2, AWS …).

  python -m news_radar sicherung auslagern          (täglich 03:20 im Dienst, sobald die Zugänge gesetzt sind)
  python -m news_radar sicherung ausgelagert        (welche Stände liegen dort)
  python -m news_radar sicherung holen [YYYY-MM-DD] (Stand zurück in den Ordner der Sicherungen; danach wiederherstellen)

Variablen: SICHERUNG_S3_URL (https://<endpunkt>/<bucket>), SICHERUNG_S3_ID, SICHERUNG_S3_GEHEIMNIS, wahlweise
SICHERUNG_S3_REGION. Der Bucket muss privat sein: Die Datenbank enthält Einsendungen und Konten.

Feste Plätze statt Löschen: sieben Tagesplätze und vier Wochenplätze werden reihum überschrieben. So ist nichts älter als
fünf Wochen (Löschfristen wirken auch dort), und der Zugang braucht kein Recht zum Löschen. Bilder nur montags, zwei Plätze.
"""

from __future__ import annotations

import gzip
import hashlib
import hmac
import os
import shutil
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Mapping
from urllib.parse import quote, urlsplit

import requests

from . import sicherung

VARIABLEN = ("SICHERUNG_S3_URL", "SICHERUNG_S3_ID", "SICHERUNG_S3_GEHEIMNIS")
MAX_BYTES = 5_000_000_000  # Grenze eines einzelnen PUT bei S3
FRIST = (15, 300)
LEER = hashlib.sha256(b"").hexdigest()
PLAETZE_DB = tuple(f"radar-tag{i}.sqlite.gz" for i in range(7)) + tuple(f"radar-woche{i}.sqlite.gz" for i in range(4))
PLAETZE_BILDER = ("bilder-0.tgz", "bilder-1.tgz")


class Fehler(RuntimeError):
    """Auslagern oder Holen gescheitert; der Text nennt nie einen Zugang."""


@dataclass(frozen=True)
class Ziel:
    url: str
    id: str
    geheimnis: str
    region: str = "auto"


def ziel_aus(env: Mapping[str, str] | None = None) -> Ziel | None:
    """Das Ziel aus der Umgebung; None, solange etwas fehlt."""
    env = os.environ if env is None else env
    url, kennung, geheimnis = ((env.get(n) or "").strip() for n in VARIABLEN)
    if not (url and kennung and geheimnis):
        return None
    teile = urlsplit(url)
    if teile.scheme != "https" or not teile.hostname or teile.username or teile.query or not teile.path.strip("/"):
        raise Fehler("SICHERUNG_S3_URL muss so aussehen: https://<endpunkt>/<bucket>")
    # Region: bei Hetzner steht sie vorn im Namen (fsn1.your-objectstorage.com), sonst nimmt der Anbieter „auto“
    erste = teile.hostname.split(".", 1)[0]
    region = (env.get("SICHERUNG_S3_REGION") or "").strip() or (
        erste if teile.hostname.endswith(".your-objectstorage.com") else "auto")
    return Ziel(url.rstrip("/"), kennung, geheimnis, region)


def unterschrift(z: Ziel, methode: str, url: str, kopf: dict[str, str], inhalt: str, jetzt: datetime) -> dict[str, str]:
    """Kopfzeilen mit AWS Signature Version 4. `inhalt` ist der SHA-256 des Körpers (hex)."""
    teile = urlsplit(url)
    zeit = jetzt.strftime("%Y%m%dT%H%M%SZ")
    tag = zeit[:8]
    alle = {k.lower(): v.strip() for k, v in kopf.items()} | {
        "host": teile.netloc, "x-amz-content-sha256": inhalt, "x-amz-date": zeit}
    namen = ";".join(sorted(alle))
    anfrage = "\n".join([methode, teile.path or "/", teile.query, *(f"{k}:{alle[k]}" for k in sorted(alle)), "", namen,
                         inhalt])
    bereich = f"{tag}/{z.region}/s3/aws4_request"
    text = "\n".join(["AWS4-HMAC-SHA256", zeit, bereich, hashlib.sha256(anfrage.encode()).hexdigest()])
    schluessel = ("AWS4" + z.geheimnis).encode()
    for teil in (tag, z.region, "s3", "aws4_request"):
        schluessel = hmac.new(schluessel, teil.encode(), hashlib.sha256).digest()
    wert = hmac.new(schluessel, text.encode(), hashlib.sha256).hexdigest()
    alle["authorization"] = f"AWS4-HMAC-SHA256 Credential={z.id}/{bereich},SignedHeaders={namen},Signature={wert}"
    alle.pop("host")  # setzt requests selbst
    return alle


def _anfrage(z: Ziel, methode: str, name: str, kopf: dict[str, str] | None = None, inhalt: str = LEER, **mehr):
    url = f"{z.url}/{quote(name)}"
    kopf = unterschrift(z, methode, url, kopf or {}, inhalt, datetime.now(timezone.utc))
    try:
        # ohne Umleitung: die Unterschrift gilt nur für diesen Host, und der Inhalt soll nirgends sonst landen
        r = requests.request(methode, url, headers=kopf, timeout=FRIST, allow_redirects=False, **mehr)
    except requests.RequestException as exc:
        raise Fehler(f"Speicher nicht erreichbar ({type(exc).__name__})") from None
    if r.status_code == 404 and methode == "HEAD":
        return None
    if r.status_code >= 300:
        grund = {403: "Zugang abgelehnt (Schlüssel, Region oder Recht prüfen)", 404: "Bucket oder Datei nicht gefunden"}
        r.close()
        raise Fehler(f"{methode} {name}: HTTP {r.status_code} {grund.get(r.status_code, '')}".strip())
    return r


def _sha256(datei: Path) -> str:
    with datei.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _hoch(z: Ziel, datei: Path, name: str, stamp: str) -> None:
    groesse = datei.stat().st_size
    if groesse > MAX_BYTES:
        raise Fehler(f"{datei.name} ist größer als 5 GB")
    summe = _sha256(datei)
    with datei.open("rb") as f:
        _anfrage(z, "PUT", name, {"content-type": "application/gzip", "content-length": str(groesse),
                                  "x-amz-meta-stand": stamp, "x-amz-meta-sha256": summe}, summe, data=f)
    da = _anfrage(z, "HEAD", name)
    if da is None or int(da.headers.get("content-length") or -1) != groesse or da.headers.get("x-amz-meta-stand") != stamp:
        raise Fehler(f"{name} kam nicht vollständig an")


def auslagern(z: Ziel, ordner: Path) -> list[str]:
    """Den jüngsten Stand prüfen und hochladen; gibt die belegten Plätze zurück."""
    staende = sicherung.staende(ordner)
    if not staende:
        raise Fehler("Noch keine lokale Sicherung vorhanden")
    stamp = staende[0]
    db = ordner / f"radar-{stamp}.sqlite"
    sicherung.pruefen(db)  # eine beschädigte Kopie überschreibt nie eine heile
    tag = date.fromisoformat(stamp)
    gz = ordner / "auslagern.gz.teil"
    belegt = []
    try:
        with db.open("rb") as ein, gzip.open(gz, "wb", compresslevel=6) as aus:
            shutil.copyfileobj(ein, aus, 1 << 20)
        plaetze = [f"radar-tag{tag.weekday()}.sqlite.gz"]
        woche = f"radar-woche{tag.toordinal() // 7 % 4}.sqlite.gz"
        if tag.weekday() == 0 or _stand_von(z, woche) is None:
            plaetze.append(woche)
        for name in plaetze:
            _hoch(z, gz, name, stamp)
            belegt.append(name)
    finally:
        gz.unlink(missing_ok=True)
    bilder = ordner / f"bilder-{stamp}.tgz"
    platz = PLAETZE_BILDER[tag.toordinal() // 7 % 2]
    if bilder.is_file() and (tag.weekday() == 0 or _stand_von(z, platz) is None):
        _hoch(z, bilder, platz, stamp)
        belegt.append(platz)
    return belegt


def _stand_von(z: Ziel, name: str) -> str | None:
    r = _anfrage(z, "HEAD", name)
    return None if r is None else r.headers.get("x-amz-meta-stand") or ""


def ausgelagert(z: Ziel) -> dict[str, str]:
    """{Platz: Stand} aller belegten Plätze."""
    return {n: s for n in (*PLAETZE_DB, *PLAETZE_BILDER) if (s := _stand_von(z, n))}


def holen(z: Ziel, ordner: Path, stamp: str = "") -> list[Path]:
    """Einen Stand (ohne Angabe den jüngsten) in den Ordner der Sicherungen laden und prüfen; dazu das Bildarchiv."""
    da = ausgelagert(z)
    dbs = {s: n for n, s in da.items() if n in PLAETZE_DB}
    if not dbs:
        raise Fehler("Dort liegt keine Sicherung")
    stamp = sicherung.stand(stamp) if stamp else max(dbs)
    if stamp not in dbs:
        raise Fehler(f"Stand {stamp} liegt dort nicht. Vorhanden: {', '.join(sorted(dbs, reverse=True))}")
    ordner.mkdir(parents=True, exist_ok=True)
    db = ordner / f"radar-{sicherung.stand(stamp)}.sqlite"

    def entpackt(teil: Path) -> None:
        gz = teil.with_name(teil.name + ".gz")
        try:
            _laden(z, dbs[stamp], gz)
            with gzip.open(gz, "rb") as ein, teil.open("wb") as aus:
                shutil.copyfileobj(ein, aus, 1 << 20)
            sicherung.pruefen(teil)
        finally:
            gz.unlink(missing_ok=True)

    sicherung.fertig_umbenennen(db, entpackt)
    out = [db]
    bilder = {s: n for n, s in da.items() if n in PLAETZE_BILDER}
    if bilder:  # das erste ab diesem Tag enthält alle älteren Bilder; sonst das jüngste
        ab = [s for s in sorted(bilder) if s >= stamp]
        bs = sicherung.stand(ab[0] if ab else max(bilder))
        tgz = ordner / f"bilder-{bs}.tgz"
        sicherung.fertig_umbenennen(tgz, lambda teil: _laden(z, bilder[bs], teil))
        out.append(tgz)
    return out


def _laden(z: Ziel, name: str, nach: Path) -> None:
    r = _anfrage(z, "GET", name, stream=True)
    try:
        with r, nach.open("wb") as f:
            for stueck in r.iter_content(1 << 20):
                f.write(stueck)
    except requests.RequestException as exc:
        raise Fehler(f"{name}: Übertragung abgebrochen ({type(exc).__name__})") from None
    if r.headers.get("x-amz-meta-sha256") != _sha256(nach):
        raise Fehler(f"{name}: Prüfsumme stimmt nicht")
