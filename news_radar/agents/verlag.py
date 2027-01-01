"""Vom Google-News-Treffer zum Originalartikel beim Verlag – ohne Google und ohne Sprachmodell.

Google News nennt Titel und Verlag samt Startseite (<source url="https://www.wdr.de">), der Link selbst ist eine
JavaScript-Weiterleitung ohne Text. Bis 01.01.2027 blieben diese Funde deshalb Hinweise ohne Beleg und wurden fast alle
verworfen, obwohl die meisten Meldungen aus dem DACH-Raum so gefunden werden. Hier wird der Artikel dort gesucht, wo der
Verlag ihn selbst für Programme veröffentlicht:

  1. News-Sitemap laut robots.txt des Verlags (Titel und Adresse der letzten Tage)
  2. Startseite: Link mit demselben Titel
  3. RSS-/Atom-Feeds, auf die die Startseite verweist
  4. Suche der WordPress-Schnittstelle, wenn die Seite WordPress ist

Übernommen wird nur ein Artikel mit demselben Titel auf einer Adresse des Verlags, die dessen robots.txt erlaubt. Gelesen
wird über net.safe_get, höchstens MAX_ABRUFE Seiten und MAX_SEKUNDEN je Treffer. Keine sozialen Netzwerke, keine Quellen
mit Paywall. Ob der Artikel allein als Beleg reicht, entscheidet wie immer das Gate (Veranstalter und geprüfte
Quellen ja, sonst braucht es einen zweiten Verlag).
"""

from __future__ import annotations

import html
import io
import json
import logging
import re
import time
import unicodedata
import urllib.robotparser
from difflib import SequenceMatcher
from urllib.parse import quote_plus, unquote, urljoin, urlsplit

from .. import net, schalter
from ..quellencheck import _PAYWALL_RE
from ..sources import clean_text
from ..workflow import repo
from ..workflow.models import SourceDocument
from . import Kontext

log = logging.getLogger(__name__)

MAX_ABRUFE, MAX_SEKUNDEN = 8, 25
GLEICH = 0.8  # Ähnlichkeit der Titel
TEXT_MAX = 20000

_LOC_RE = re.compile(r"<loc>(?:\s{0,20}<!\[CDATA\[)?([^<\]]{1,2000})(?:\]\]>\s{0,20})?</loc>", re.I)
_TITEL_RE = re.compile(r"<news:title>(.{1,1000}?)</news:title>", re.S | re.I)
_CDATA_RE = re.compile(r"<!\[CDATA\[|\]\]>")
_LINK_RE = re.compile(r"<link\b[^>]{0,600}>", re.I)
_ANKER_RE = re.compile(r"<a\b([^>]{0,600})>(.{0,1500}?)</a>", re.S | re.I)
_HREF_RE = re.compile(r"""\bhref\s*=\s*["']([^"']{1,2000})["']""", re.I)
_TITLE_RE = re.compile(r"""\btitle\s*=\s*["']([^"']{1,500})["']""", re.I)
_ATTR_RE = re.compile(r"""\b(rel|type|href)\s*=\s*["']([^"']*)["']""", re.I)
_UMLAUT = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def _host(url: str) -> str:
    try:
        h = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def _gleiches_haus(url: str, host: str) -> bool:
    """Adresse auf der Seite des Verlags oder einer Unterseite davon (www1.wdr.de gehört zu wdr.de)."""
    h = _host(url)
    return bool(h) and (h == host or h.endswith("." + host) or host.endswith("." + h) and h.count(".") >= 1)


def _worte(text: str) -> list[str]:
    glatt = unicodedata.normalize("NFKC", html.unescape(text or "")).lower()
    return re.findall(r"[^\W_]+", glatt)


def titel_gleich(a: str, b: str) -> bool:
    """Derselbe Titel, auch mit Dachzeile oder gekürzt; ein kurzer Titel allein (zwei Wörter) reicht nicht."""
    wa, wb = _worte(a), _worte(b)
    if min(len(wa), len(wb)) < 3:
        return False
    if SequenceMatcher(None, " ".join(wa), " ".join(wb)).ratio() >= GLEICH:
        return True
    kurz, lang = sorted((set(wa), set(wb)), key=len)
    return len(kurz) >= 5 and len(kurz & lang) / len(kurz) >= 0.9


def adresse_passt(url: str, titel: str) -> bool:
    """Steht der Titel in der Adresse (…/tamilischer-verein-in-koeln-gewinnt-integrationspreis-100.html)?"""
    pfad = set(re.findall(r"[a-z0-9]+", unquote(urlsplit(url).path).lower().translate(_UMLAUT)))
    worte = {w for w in re.findall(r"[a-z0-9]+", " ".join(_worte(titel)).translate(_UMLAUT)) if len(w) >= 4}
    # Drei Wörter reichen nur, wenn alle dastehen („Hinduistisches Tempelfest in Kirchheim“)
    return len(worte) >= 3 and len(worte & pfad) / len(worte) >= (0.75 if len(worte) >= 4 else 1)


class _Suche:
    def __init__(self, ctx: Kontext, startseite: str):
        teile = urlsplit(startseite)
        self.ctx, self.basis, self.host = ctx, f"https://{teile.netloc}", _host(startseite)
        self.ende = time.monotonic() + MAX_SEKUNDEN
        self.abrufe = 0
        self.robots = urllib.robotparser.RobotFileParser()

    def holen(self, url: str, max_bytes: int = 3_000_000) -> str:
        """Seite als Text; leer bei Fehler, erschöpfter Grenze oder wenn robots.txt sie verbietet."""
        if self.abrufe >= MAX_ABRUFE or time.monotonic() > self.ende or not self.erlaubt(url):
            return ""
        self.abrufe += 1
        try:
            return self.ctx.seite_von(url, max_bytes=max_bytes)
        except schalter.Gestoppt:
            raise
        except Exception as exc:  # noqa: BLE001 – eine kaputte Seite beendet nur diesen Weg
            log.info("Verlagssuche: %s nicht gelesen (%s)", url[:100], exc)
            return ""

    def erlaubt(self, url: str) -> bool:
        return self.robots.can_fetch(net.USER_AGENT, url)

    def start(self) -> list[str] | None:
        """robots.txt lesen; None, wenn sie nicht zu bekommen ist (dann lieber nichts abrufen). Gibt die Sitemaps."""
        self.abrufe += 1
        try:
            text = self.ctx.seite_von(f"{self.basis}/robots.txt", max_bytes=500_000)
        except schalter.Gestoppt:
            raise
        except net.HTTPError as exc:
            if not 400 <= exc.status < 500:
                return None
            text = ""  # kein robots.txt = keine Einschränkung
        except Exception:  # noqa: BLE001
            return None
        self.robots.parse(text.splitlines())
        maps = [s for s in (self.robots.site_maps() or []) if _gleiches_haus(s, self.host)]
        return sorted(maps, key=lambda u: "news" not in urlsplit(u).path.lower())

    def treffer(self, url: str) -> str:
        return url if url.startswith("https://") and _gleiches_haus(url, self.host) and self.erlaubt(url) else ""

    def in_sitemaps(self, maps: list[str], titel: str) -> str:
        offen, gelesen = [m for m in maps if "news" in urlsplit(m).path.lower()][:2] or maps[:1], set()
        while offen and len(gelesen) < 4:
            karte = offen.pop(0)
            if karte in gelesen:
                continue
            gelesen.add(karte)
            xml = self.holen(karte)
            if "<sitemapindex" in xml[:2000]:
                kinder = [html.unescape(u.strip()) for u in _LOC_RE.findall(xml)]
                offen = [u for u in kinder if "news" in urlsplit(u).path.lower() and _gleiches_haus(u, self.host)][:2] + offen
                continue
            for eintrag in xml.split("<url>")[1:]:
                loc = _LOC_RE.search(eintrag)
                if not loc:
                    continue
                url, name = html.unescape(loc.group(1).strip()), _TITEL_RE.search(eintrag)
                if titel_gleich(titel, clean_text(_CDATA_RE.sub("", name.group(1)))) if name else adresse_passt(url, titel):
                    if self.treffer(url):
                        return url
        return ""

    def in_startseite(self, startseite: str, titel: str) -> str:
        """Lokalzeitungen zeigen ihre Meldungen selbst auf der Startseite: Link mit diesem Titel (Text, title-Angabe oder
        Adresse). Kostet keinen weiteren Abruf."""
        for attr, text in _ANKER_RE.findall(startseite[:1_500_000]):
            ziel = _HREF_RE.search(attr)
            if not ziel:
                continue
            url = urljoin(self.basis + "/", html.unescape(ziel.group(1).strip())).split("#")[0]
            name = _TITLE_RE.search(attr)
            namen = [clean_text(text), clean_text(html.unescape(name.group(1))) if name else ""]
            if len(urlsplit(url).path) > 1 and (any(n and titel_gleich(titel, n) for n in namen) or adresse_passt(url, titel)):
                if self.treffer(url):
                    return url
        return ""

    def in_feeds(self, startseite: str, titel: str) -> str:
        import feedparser

        feeds = []
        for tag in _LINK_RE.findall(startseite[:400_000]):
            attr = {k.lower(): v for k, v in _ATTR_RE.findall(tag)}
            if "alternate" in attr.get("rel", "").lower() and re.search(r"rss|atom", attr.get("type", ""), re.I):
                url = urljoin(self.basis + "/", html.unescape(attr.get("href", "")))
                if _gleiches_haus(url, self.host) and "comment" not in url.lower():
                    feeds.append(url)
        for url in list(dict.fromkeys(feeds))[:3]:
            for e in feedparser.parse(io.BytesIO(self.holen(url).encode("utf-8"))).entries:
                if titel_gleich(titel, clean_text(e.get("title", ""))) and self.treffer(e.get("link", "")):
                    return e["link"]
        return ""

    def in_wordpress(self, startseite: str, titel: str) -> str:
        if "/wp-content/" not in startseite and "/wp-json" not in startseite:
            return ""
        q = quote_plus(" ".join(_worte(titel)[:6]))
        try:
            daten = json.loads(self.holen(f"{self.basis}/wp-json/wp/v2/posts?search={q}&per_page=5&_fields=link,title") or "[]")
        except ValueError:
            return ""
        for e in daten if isinstance(daten, list) else []:
            name = e.get("title") if isinstance(e, dict) else None
            name = name.get("rendered", "") if isinstance(name, dict) else str(name or "")
            link = str(e.get("link") or "") if isinstance(e, dict) else ""
            if titel_gleich(titel, clean_text(name)) and self.treffer(link):
                return link
        return ""


def artikel_finden(ctx: Kontext, startseite: str, titel: str) -> str:
    """Adresse des Artikels mit diesem Titel auf der Seite des Verlags; leer, wenn er dort nicht zu finden ist."""
    if not _host(startseite) or len(_worte(titel)) < 3:
        return ""
    s = _Suche(ctx, startseite)
    maps = s.start()
    if maps is None:
        return ""
    url = s.in_sitemaps(maps, titel)
    if url:
        return url
    seite = s.holen(s.basis + "/")
    return s.in_startseite(seite, titel) or s.in_feeds(seite, titel) or s.in_wordpress(seite, titel)


def aufloesen(ctx: Kontext, story_id: int, doc: SourceDocument, primaer_hosts: set[str], paywall: set[str],
              pruefen=None) -> bool:
    """Einen Hinweis von Google News durch den Originalartikel ersetzen (Adresse, Verlag, Volltext). `pruefen(text)` sagt
    bei Suchtreffern, ob der Artikel zur Story passt. False = bleibt ein Hinweis."""
    from ..writer import split_source_suffix
    from .nachrecherche import sozial
    from .research import ist_google, ist_volltext

    if doc.art != "hinweis" or doc.text.strip() and not ist_google(doc.url) or not doc.verlag_url or sozial(doc.verlag_url):
        return False
    host = _host(doc.verlag_url)
    if any(host == p or host.endswith("." + p) for p in paywall):
        return False
    titel = split_source_suffix(clean_text(doc.titel))[0]
    url = artikel_finden(ctx, doc.verlag_url, titel)
    if not url:
        return False
    try:
        text = ctx.text_von(url)
    except schalter.Gestoppt:
        raise
    except Exception as exc:  # noqa: BLE001
        log.info("Originalartikel %s nicht gelesen (%s)", url[:100], exc)
        return False
    if not ist_volltext(text) or _PAYWALL_RE.search(text[:4000]) or (pruefen and not pruefen(text)):
        return False
    h = _host(url)
    ok = repo.dokument_setzen(ctx.store, story_id, doc.doc_key, url=url, text=text[:TEXT_MAX], art="volltext", titel=titel,
                              publisher=re.sub(r"\s*\(via Google News\)$", "", doc.publisher) or host,
                              primaer=any(h == x or h.endswith("." + x) for x in primaer_hosts))
    if ok:
        ctx.store.event("original_gefunden", story=story_id, dokument=doc.doc_key, url=url)
    return ok
