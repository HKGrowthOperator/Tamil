"""Verlage und Vereine, die der Radar bisher nur über Nachrichtensuchen findet, die aber immer wieder Beiträge bringen.

Direkt gelesen kommen ihre Meldungen früher und vollständiger an als über Google News oder GDELT. Gezählt wird nur, was
ohnehin in der Datenbank steht (Dokumente der Storys); kein Abruf, kein Sprachmodell. Die Liste ist ein Vorschlag fürs
Cockpit: Aufgenommen wird eine Quelle weiter von Hand in sources.toml, nach dem Blick auf robots.txt und Bedingungen.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from .agents.verlag import _host as host_aus
from .config import Settings, bild_host_gesperrt

TAGE, MIN_BEITRAEGE, MIN_STORYS = 60, 2, 4
# Verteiler und Dienste sind keine Verlage
_DIENSTE = ("google.com", "gdeltproject.org", "msn.com", "yahoo.com", "wikipedia.org", "wikidata.org", "eventbrite.de",
            "eventbrite.com", "eventbrite.ch", "eventbrite.at")


def _gehoert_zu(host: str, menge) -> bool:
    return any(host == h or host.endswith("." + h) for h in menge)


def vorschlaege(store, settings: Settings, now: datetime | None = None, limit: int = 20) -> list[dict]:
    """[{host, verlag, storys, beitraege, zuletzt}], die ergiebigsten zuerst."""
    seit = ((now or datetime.now(timezone.utc)) - timedelta(days=TAGE)).isoformat(timespec="seconds")
    bekannt = {h for h in (host_aus(q.url) for q in settings.alle_quellen) if h and not _gehoert_zu(h, _DIENSTE)}
    gruppen: dict[str, dict] = defaultdict(lambda: {"storys": set(), "beitraege": set(), "verlag": "", "zuletzt": ""})
    for r in store.db.execute(
            "SELECT d.story_id, d.url, d.publisher, d.verlag_url, s.erstellt, EXISTS (SELECT 1 FROM drafts e WHERE e.story_id = s.id "
            "AND e.status != 'abgelehnt') AS beitrag FROM source_documents d JOIN stories s ON s.id = d.story_id "
            "WHERE s.erstellt >= ? AND s.herkunft != 'nachtrag' AND d.url LIKE 'http%' ORDER BY s.erstellt", (seit,)):
        host = host_aus(r["url"])
        if host == "news.google.com":  # Originalartikel nicht gefunden: der Verlag steht trotzdem am Treffer
            host = host_aus(r["verlag_url"] or "")
        if not host or _gehoert_zu(host, bekannt) or _gehoert_zu(host, _DIENSTE) or bild_host_gesperrt(host):
            continue
        g = gruppen[host]
        g["storys"].add(r["story_id"])
        if r["beitrag"]:
            g["beitraege"].add(r["story_id"])
        g["verlag"], g["zuletzt"] = (r["publisher"] or g["verlag"] or host), r["erstellt"]
    out = [{"host": h, "verlag": g["verlag"], "storys": len(g["storys"]), "beitraege": len(g["beitraege"]),
            "zuletzt": g["zuletzt"]} for h, g in gruppen.items()
           if len(g["beitraege"]) >= MIN_BEITRAEGE or len(g["storys"]) >= MIN_STORYS]
    return sorted(out, key=lambda v: (-v["beitraege"], -v["storys"], v["host"]))[:limit]
