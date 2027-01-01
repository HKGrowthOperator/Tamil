"""Termin-Abgleich: Hat die Quelle einen Termin geändert, über den es schon einen Beitrag gibt?

Kalenderseiten ändern Termine unter derselben Adresse. Der Scan kennt die Adresse schon und überspringt sie – ohne
diesen Abgleich bliebe ein abgesagtes oder verlegtes Fest unverändert auf der Website stehen. Verglichen wird Quelle
gegen Quelle (Tag und Uhrzeit aus den strukturierten Angaben damals und jetzt), nicht gegen den Beitrag.

Die Änderung kommt als Dokument zur Story: Der Wächter meldet sie bei Veröffentlichtem, der Autopilot lässt den Entwurf
liegen (A5, und A2 über den Hinweis). Geändert wird der Beitrag nicht von selbst.
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from datetime import date, datetime

from .dates import TZ
from .store import OPEN_STATES
from .workflow import repo

log = logging.getLogger(__name__)


def _tag(wert) -> date | None:
    try:
        return date.fromisoformat(str(wert or "")[:10])
    except ValueError:
        return None


def _deutsch(t: date) -> str:
    return t.strftime("%d.%m.%Y")


def _laeuft_am(facts: dict, tag: date) -> bool:
    """Liegt der Tag in einem mehrtägigen Termin („16.–18. April“)? Dann hat sich nur die Lesart geändert."""
    von, bis = _tag(facts.get("event_datum")), _tag(facts.get("event_ende"))
    return bool(von and bis and von <= tag <= bis)


def _zeiten(items: list, tag: date) -> list[str]:
    """Anfangszeiten an diesem Tag; leer, sobald ein Eintrag keine nennt (dann ist nichts sicher)."""
    am_tag = [i.facts for i in items if not i.facts.get("abgesagt") and _tag(i.facts.get("event_datum")) == tag]
    return sorted(f["event_zeit"] for f in am_tag) if all(f.get("event_zeit") for f in am_tag) else []


def ohne_absagen(items: list) -> list:
    """Abgesagte Termine dienen nur dem Abgleich und werden nie zur Story."""
    return [i for i in items if not (i.facts or {}).get("abgesagt")]


def abgleichen(store, items: list, now: datetime) -> int:
    """Geänderte Termine an ihre Story hängen; Rückgabe: Zahl der neuen Änderungen."""
    heute = now.astimezone(TZ).date()
    jetzt: dict[str, list] = defaultdict(list)
    for item in items:
        if item.kind == "event" and item.uid:
            jetzt[item.uid].append(item)
    if not jetzt:
        return 0
    n = 0
    for r in store.db.execute(
            "SELECT d.id, d.status, d.story_id, q.uid, q.url, q.publisher, a.text FROM drafts d "
            "JOIN source_documents q ON q.story_id = d.story_id AND q.uid != '' "
            "JOIN source_documents a ON a.story_id = d.story_id AND a.art = 'daten' AND a.url = q.url || '#daten' "
            "WHERE d.typ = 'event' AND d.event_datum > ? AND d.status NOT IN ('abgelehnt', 'fehler')",
            (heute.isoformat(),)).fetchall():
        neue = jetzt.get(r["uid"])
        if not neue:
            continue
        try:
            damals = json.loads(r["text"] or "{}")
            vorher, zeit_vorher = _tag(damals.get("event_datum")), damals.get("event_zeit")
        except (ValueError, AttributeError):
            continue
        if vorher is None or vorher <= heute:  # wiederkehrender Termin zeigt danach den nächsten Tag: keine Änderung
            continue
        tage = {t for i in neue if not (i.facts or {}).get("abgesagt") and (t := _tag((i.facts or {}).get("event_datum")))}
        absage = next((i for i in neue if (i.facts or {}).get("abgesagt")), None)
        if absage is not None and not tage:
            art = "abgesagt" if absage.facts["abgesagt"] == "abgesagt" else "verschoben"
            marke, text = f"stand-{art}", f"Termin laut Quelle {art}: {absage.title}"
        elif tage and vorher not in tage and not any(_laeuft_am(i.facts or {}, vorher) for i in neue):
            neu = min(tage)
            marke = f"stand-{neu.isoformat()}"
            text = f"Termin laut Quelle verschoben: jetzt {_deutsch(neu)}, vorher {_deutsch(vorher)}"
        elif zeit_vorher and (zeiten := _zeiten(neue, vorher)) and zeit_vorher not in zeiten:
            marke = f"stand-{vorher.isoformat()}-{zeiten[0].replace(':', '')}"
            text = f"Beginn laut Quelle verschoben: jetzt {zeiten[0]} Uhr, vorher {zeit_vorher} Uhr (am {_deutsch(vorher)})"
        else:
            continue
        if not repo.dokument_hinzufuegen(store, r["story_id"], url=f"{r['url']}#{marke}", publisher=r["publisher"] or "",
                                         quelle="Termin-Abgleich", rights="zitat", art="hinweis", titel=text, text=text):
            continue  # schon bekannt
        n += 1
        log.info("Entwurf %s: %s", r["id"], text)
        store.event("termin_geaendert", id=r["id"], story=r["story_id"], text=text, quelle=r["url"])
        if r["status"] in OPEN_STATES:
            hinweise = (store.get_draft(r["id"]) or {}).get("hinweise") or []
            store.update_draft(r["id"], nur_status=OPEN_STATES, hinweise=[f"{text} ({r['url']})", *hinweise])
    return n
