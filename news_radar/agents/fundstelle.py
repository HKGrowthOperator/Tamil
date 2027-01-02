"""Steht es im Artikel? Treffer einer Volltextsuche, deren Überschrift nichts Tamilisches nennt, vor der Auswahl lesen.

Google News und GDELT suchen im ganzen Artikel, liefern aber nur die Überschrift: „Autorin liest in Berlin“, „Brand in
Hamm“, „Familie darf bleiben“. Ohne Stichwort fielen solche Meldungen bis 01.01.2027 still heraus. Hier wird der Artikel
gelesen und der Satz mit dem Stichwort als Anriss an die Meldung gehängt; ob das Thema passt, entscheidet danach wie
immer der Vorfilter und im Zweifel Haiku. Dasselbe gilt für die unscharfe Suche einer Terminseite (`params.suche`, z. B.
Eventfrog): Nennt auch die Terminseite nichts Tamilisches, fällt der Treffer weg. Gelesen wird höchstens JE_SCAN je Scan und jede Adresse nur einmal: Der Scan
läuft als eigener Prozess, deshalb steht das Ergebnis in der Datenbank (Tabelle fundstellen).
"""

from __future__ import annotations

import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta

from .. import filtering, schalter
from ..sources import NewsItem, clean_text
from ..store import now_iso
from . import Kontext, verlag

log = logging.getLogger(__name__)

JE_SCAN, JE_SEITE, MAX_SEKUNDEN, TAGE = 12, 2, 45, 14
JE_TERMINSEITE = 6  # Terminsuche (params.suche): ein Anbieter, alle zwei Stunden
SUCHDIENSTE = ("gnews_region", "gdelt")
TREFFER_RE = re.compile(r"tamil|tamoul|tamul|sri[- ]?lank|srilank|eelam|jaffna|hindu|bharat(?:h?a)?[ -]?natyam|arangetram|ranga ?pravesh|[\u0b80-\u0bff]", re.I)


def anriss(text: str) -> str:
    """Der Satz des Artikels, der den Treffer erklärt, samt Umgebung und dem Anfang; leer ohne Treffer."""
    m = TREFFER_RE.search(text or "")
    if not m:
        return ""
    if m.start() < 450:
        return clean_text(text[:m.end() + 350])[:900]
    return clean_text(text[:200] + " … " + text[m.start() - 250:m.end() + 350])[:900]


NOCH_EINMAL_H = 6  # eine Seite ohne lesbaren Text (Ausfall, 429) darf nach so vielen Stunden noch einmal
UNLESBAR = "?"  # so lange steht das statt des Anrisses in der Tabelle; die Meldung wartet


class NichtLesbar(Exception):
    """Die Seite kam ohne Text zurück: kein Urteil darüber, ob sie etwas Tamilisches nennt."""


def _lesen(ctx: Kontext, item: NewsItem, dienst: str) -> str:
    from ..writer import split_source_suffix

    url = item.url
    if dienst == "gnews_region":  # der Google-Link hat keinen Text: Artikel beim Verlag suchen
        if not item.verlag_url:
            return ""
        url = verlag.artikel_finden(ctx, item.verlag_url, split_source_suffix(clean_text(item.title))[0])
    if not url:
        return ""
    text = ctx.text_von(url)
    if not (text or "").strip():
        raise NichtLesbar(url)
    return anriss(text)


def _gesucht(item: NewsItem, quelle) -> bool:
    """Kommt die Meldung aus einer Volltextsuche (Nachrichten) oder der Suche einer Terminseite?"""
    return bool(quelle) and (item.kind == "news" and quelle.type in SUCHDIENSTE
                             or item.kind == "event" and filtering.terminsuche(quelle))


def _anhaengen(item: NewsItem, text: str) -> bool:
    """Anriss übernehmen; False, wenn ein Termin nirgends etwas Tamilisches nennt. Ein Termin behält Datum und Ort."""
    if item.kind == "event":
        item.summary = f"{item.summary} · {text}"[:1200] if text else item.summary
        return bool(text)
    item.summary = text or item.summary
    return True


# Kurze deutsche Wörter, an denen ein Titel ohne Umlaut als deutsch gilt („Zu Besuch in «Little Sri Lanka»“). Nur fürs
# Nachlesen, darum großzügiger als `filtering.deutschsprachig`.
_DEUTSCH_KURZ = re.compile(r"\b(?:zu|zum|zur|der|das|und|sein|seine|ihr|ihre|ist|im|wer|eine?[mnrs]?)\b", re.I)


def _stumm(item: NewsItem, settings) -> bool:
    titel = filtering._ohne_verlag(item, filtering.quelle_fuer(item, settings))
    if (_DEUTSCH_KURZ.search(titel) or filtering.deutschsprachig(titel)) and not filtering.hat_tamil_wort(titel) \
            and filtering.ohne_dach_grund(item, settings, filtering.quelle_fuer(item, settings)) == "ausland":
        return True  # „Zu Besuch in … Sri Lanka“: Ob es um Tamilen hier geht, steht erst im Artikel
    return not filtering.nennt_person(titel, settings) and not TREFFER_RE.search(titel) and not filtering.hat_bezug(item, settings) and not any(
        filtering._contains(titel, t) for t in settings.kollywood)


def ergaenzen(ctx: Kontext, items: list[NewsItem], gesehen: set[str], now: datetime) -> tuple[list[NewsItem], int]:
    """(Meldungen mit Anriss, Zahl der gelesenen Artikel). Stumme Treffer, die in diesem Scan nicht mehr gelesen werden,
    fehlen in der Liste: Sie kommen mit dem nächsten Abruf der Quelle wieder."""
    s, store = ctx.settings, ctx.store
    grenze = now - timedelta(hours=s.max_age_hours)
    out, stumm = [], {}
    for item in items:
        quelle = filtering.quelle_fuer(item, s)
        if (_gesucht(item, quelle) and item.uid not in gesehen and item.published >= grenze
                and _stumm(item, s)):
            stumm.setdefault(item.uid, (item, quelle.type))
        else:
            out.append(item)
    if not stumm:
        return out, 0
    store._write("DELETE FROM fundstellen WHERE ts < ?", ((now - timedelta(days=TAGE)).isoformat(timespec="seconds"),))
    bekannt = dict(store.db.execute("SELECT uid, anriss FROM fundstellen").fetchall())
    offen, je_seite = [], {}
    for uid, (item, dienst) in sorted(stumm.items(), key=lambda x: x[1][0].published, reverse=True):
        if bekannt.get(uid) == UNLESBAR:
            continue
        if uid in bekannt:
            if _anhaengen(item, bekannt[uid]):
                out.append(item)
            continue
        seite = verlag._host(item.verlag_url or item.url)
        if len(offen) < JE_SCAN and je_seite.get(seite, 0) < (
                JE_TERMINSEITE if item.kind == "event" else JE_SEITE):
            je_seite[seite] = je_seite.get(seite, 0) + 1
            offen.append((item, dienst))
    out += _alle_lesen(ctx, offen)
    return out, len(offen)


def _alle_lesen(ctx: Kontext, offen: list[tuple[NewsItem, str]]) -> list[NewsItem]:
    """Parallel lesen, Ergebnis je Artikel merken. Was nach MAX_SEKUNDEN nicht da ist, zählt als nicht gelesen."""
    if not offen:
        return []
    fertig, ende = [], time.monotonic() + MAX_SEKUNDEN
    hosts = {verlag._host(i.verlag_url or i.url) for i, _ in offen}
    pool = ThreadPoolExecutor(max_workers=min(6, 2 * len(hosts)))  # höchstens zwei zugleich je Anbieter
    auftraege = {pool.submit(_lesen, ctx, item, dienst): item for item, dienst in offen}
    try:
        for f in as_completed(auftraege, timeout=max(1, ende - time.monotonic())):
            item, zeit = auftraege[f], now_iso()
            try:
                text = f.result()
            except schalter.Gestoppt:
                raise
            except Exception as exc:  # noqa: BLE001 – nicht lesbar: einmal versucht, die Überschrift entscheidet
                log.info("Fundstelle: %s nicht gelesen (%s)", item.url[:100], exc)
                text = UNLESBAR
                zeit = (ctx.uhr() - timedelta(days=TAGE, hours=-NOCH_EINMAL_H)).isoformat(timespec="seconds")
            ctx.store._write("INSERT OR REPLACE INTO fundstellen (uid, url, anriss, ts) VALUES (?,?,?,?)",
                             (item.uid, item.url, text, zeit))
            if text != UNLESBAR and _anhaengen(item, text):
                fertig.append(item)
    except TimeoutError:
        log.info("Fundstelle: Zeit um, %d von %d Artikeln gelesen", len(fertig), len(offen))
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return fertig
