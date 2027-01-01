"""Hochgeladene Fotos: Aufnahmeort weg, Fotograf übernommen (includes/medien.php)."""

import io

import pytest
import requests

Image = pytest.importorskip("PIL.Image")

XMP = (b'http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:Description exif:GPSLatitude="48,8.123N" '
       b'dc:title="bleibt"><exif:GPSLongitude>11,34.567E</exif:GPSLongitude></rdf:Description></x:xmpmeta>')


def _foto(artist: str = "") -> bytes:
    bild = Image.radial_gradient("L").convert("RGB").resize((1400, 900))
    exif = Image.Exif()
    exif[0x010F] = "Qxhandy"
    exif[0x8298] = artist
    exif.get_ifd(0x8825).update({1: "N", 2: (48.0, 8.0, 7.389), 3: "E", 4: (11.0, 34.0, 33.99)})
    b = io.BytesIO()
    bild.save(b, "JPEG", exif=exif, quality=85)
    roh = b.getvalue()
    return roh[:2] + b"\xff\xe1" + (len(XMP) + 2).to_bytes(2, "big") + XMP + roh[2:]


def _laden(wp, auth, daten, **felder):
    r = requests.post(f"{wp.url}/?rest_route=/wp/v2/media", auth=auth, data=felder, timeout=60,
                      files={"file": ("qxfoto.jpg", daten, "image/jpeg")})
    assert r.status_code == 201, r.text[:300]
    return r.json()


def test_aufnahmeort_weg_rest_bleibt(wp, wp_admin, wp_cli):
    roh = _foto("(c) Qxname Berlin")
    assert dict(Image.open(io.BytesIO(roh)).getexif().get_ifd(0x8825))
    m = _laden(wp, wp_admin, roh)
    try:
        neu = requests.get(wp_cli(f"echo wp_get_original_image_url( {m['id']} );"), timeout=30).content
        bild = Image.open(io.BytesIO(neu))
        assert len(neu) == len(roh) and bild.tobytes() == Image.open(io.BytesIO(roh)).tobytes()
        exif = bild.getexif()
        assert not dict(exif.get_ifd(0x8825)) and exif[0x010F] == "Qxhandy" and "Qxname" in exif[0x8298]
        assert b"48,8.123N" not in neu and b"11,34.567E" not in neu and b"bleibt" in neu
        klein = requests.get(m["media_details"]["sizes"]["medium"]["source_url"], timeout=30).content
        assert not dict(Image.open(io.BytesIO(klein)).getexif().get_ifd(0x8825))
        assert wp_cli(f"echo get_post( {m['id']} )->post_excerpt;") == "Foto: Qxname Berlin"
    finally:
        wp_cli(f"wp_delete_attachment( {m['id']}, true );")


def test_eigene_beschriftung_bleibt(wp, wp_admin, wp_cli):
    m = _laden(wp, wp_admin, _foto("Jemand"), caption="Foto: Redaktion")
    try:
        assert wp_cli(f"echo get_post( {m['id']} )->post_excerpt;") == "Foto: Redaktion"
    finally:
        wp_cli(f"wp_delete_attachment( {m['id']}, true );")


def test_kaputte_dateien_bleiben_wie_sie_sind(wp_cli):
    r = wp_cli(r"""foreach ( array( '', "\xFF\xD8", "\xFF\xD8\xFF\xE1\xFF\xFFExif", "\xFF\xD8\xFF\xE1\x00\x10Exif\0\0II*\0\xFF\xFF\xFF\xFF", 'GIF89a' ) as $d ) { echo (int) ( tamil_site_jpeg_ohne_ort( $d ) === $d ); }
        foreach ( array( '(c) 2026 Anna Muster', 'Copyright: unknown', '©', 'Foto: Photo by Ravi K.' ) as $n ) { echo '|', tamil_site_medien_fotograf( array( 'credit' => $n ) ); }""")
    assert r == "11111|Anna Muster|||Ravi K."
