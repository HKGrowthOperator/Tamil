"""Stand des Live-Radars aus GET /api/bericht als kurze Übersicht (nur lesen).

    RADAR_LESE_TOKEN=… python tools/radar_bericht.py [--url https://tamil.hk-growthoperator.de] [--tage 7] [--json]
    python tools/radar_bericht.py --token-datei /pfad/lese-token

Zeigt Gesundheit, Budget, Warteschlange, Entwürfe (Status, Typ, Titel, Hinweise), Storys je Status, Bereitschaft je
Automation und Kosten. Der
Token wird nie ausgegeben.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path


def holen(url: str, token: str | None = None) -> dict:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return json.load(r)


def zusammenfassen(b: dict) -> str:
    z = []
    bud = b.get("budget") or {}
    z.append(f"Budget heute {bud.get('tag_usd', 0):.2f}/{bud.get('tag_limit', 0):.2f} $, Monat "
             f"{bud.get('monat_usd', 0):.2f}/{bud.get('monat_limit', 0):.2f} $"
             + ("  · STOPP" if bud.get("stopp") else "") + ("  · Warnung" if bud.get("warnung") else ""))
    z.append(f"Warteschlange: {json.dumps(b.get('warteschlange') or {}, ensure_ascii=False)}")
    if b.get("funde"):
        z.append("Gespeicherte Funde: " + ", ".join(f"{k} {n}" for k, n in b["funde"].items()))
    m = b.get("messwoche") or {}
    if m.get("entwuerfe"):
        z.append(f"Messung: {m.get('bestanden')} von {m['entwuerfe']} Entwürfen bestehen die Regeln A1–A5"
                 + (f" · {m['je_entwurf_usd']:.3f} $ je Entwurf, rund {m['monat_bei_tageslimit_usd']:.2f} $ im Monat"
                    if m.get("je_entwurf_usd") else ""))
    storys = b.get("storys") or []
    z.append(f"Storys ({b.get('tage')} Tage): {len(storys)} · " + ", ".join(
        f"{k} {v}" for k, v in Counter(s.get("status") for s in storys).most_common()))
    entw = b.get("entwuerfe") or []
    z.append(f"Entwürfe: {len(entw)}")
    for d in entw:
        hin = d.get("hinweise") or ""
        hin = hin if isinstance(hin, str) else "; ".join(map(str, hin))
        z.append(f"  #{d.get('id')} [{d.get('status')}] {d.get('typ')}: {d.get('titel')}"
                 + (f"  · {d.get('event_datum')}" if d.get("event_datum") else "")
                 + (f"\n      Hinweise: {hin[:160]}" if hin else ""))
    social = b.get("social") or {}
    if social.get("kanaele"):
        z.append("Social: " + " · ".join(f"{kanal} {status} {n}" for kanal, stand in sorted(social["kanaele"].items())
                                         for status, n in sorted(stand.items())))
    for e in social.get("von_hand") or []:
        z.append(f"  von Hand: #{e.get('id')} {e.get('kanal')} [{e.get('status')}] {e.get('titel')}")
    if isinstance(b.get("bereit"), dict):  # Check im Radar gescheitert
        z.append(f"Bereitschaft: {b['bereit'].get('fehler') or 'nicht verfügbar'}")
    elif b.get("bereit"):  # Bereitschafts-Check (news_radar/bereit.py): nur Namen, nie Werte
        z.append("Bereitschaft:")
        for e in b["bereit"]:
            fehlt = ", ".join(e.get("fehlt") or [])
            z.append(f"  {e.get('automation')}: {e.get('stand_text') or e.get('stand')}" + (f" – {fehlt}" if fehlt else ""))
    kosten = b.get("kosten") or {}
    if kosten:
        z.append(f"Kosten: {json.dumps(kosten, ensure_ascii=False)[:400]}")
    return "\n".join(z)


def sicher(url: str) -> bool:
    """Token nur verschlüsselt übers Netz: https, oder http an diesen Rechner (lokale Tests)."""
    from urllib.parse import urlsplit

    teile = urlsplit(url)
    if teile.scheme == "https" and teile.hostname:
        return True
    return teile.scheme == "http" and teile.hostname in ("localhost", "127.0.0.1")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--url", default=os.environ.get("RADAR_URL", "https://tamil.hk-growthoperator.de"))
    p.add_argument("--tage", type=int, default=7)
    p.add_argument("--token-datei")
    p.add_argument("--json", action="store_true", help="rohen Bericht ausgeben")
    a = p.parse_args(argv)
    # /api/bericht nimmt das Lese- oder das Agent-Token; das Lese-Token geht vor
    token = (Path(a.token_datei).read_text().strip() if a.token_datei
             else os.environ.get("RADAR_LESE_TOKEN") or os.environ.get("RADAR_AGENT_TOKEN"))
    if not token:
        print("RADAR_LESE_TOKEN oder RADAR_AGENT_TOKEN fehlt (oder --token-datei).", file=sys.stderr)
        return 2
    basis = a.url.rstrip("/")
    if not sicher(basis):
        print(f"Abbruch: Das Token geht nur an https-Adressen (lokal auch http://localhost), nicht an {basis}.",
              file=sys.stderr)
        return 2
    # Mit --json geht die Gesundheitszeile nach stderr, damit die Standardausgabe reines JSON bleibt.
    kanal = sys.stderr if a.json else sys.stdout
    try:
        gesund = holen(f"{basis}/gesund")
        print(f"Gesundheit: {json.dumps(gesund, ensure_ascii=False)[:300]}", file=kanal)
    except Exception as e:  # noqa: BLE001 – Übersicht soll trotzdem weiterlaufen
        print(f"Gesundheit: nicht erreichbar ({e})", file=kanal)
    try:
        bericht = holen(f"{basis}/api/bericht?tage={a.tage}", token)
    except urllib.error.HTTPError as e:
        hinweis = {401: "Token abgewiesen – RADAR_LESE_TOKEN bzw. RADAR_AGENT_TOKEN prüfen",
                   404: "Bericht nicht eingerichtet – im Radar ist weder RADAR_LESE_TOKEN noch RADAR_AGENT_TOKEN gesetzt"}
        print(f"Bericht: HTTP {e.code} – {hinweis.get(e.code, 'Radar antwortet mit Fehler')}", file=sys.stderr)
        return 2
    print(json.dumps(bericht, ensure_ascii=False, indent=2) if a.json else zusammenfassen(bericht))
    return 0


if __name__ == "__main__":
    sys.exit(main())
