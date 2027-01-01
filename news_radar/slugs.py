"""Alte Slugs der Radar-Beiträge: Liste alt → neu, nur Trockenlauf (Befund 6a).

Bis Dezember 2026 kürzte `slugify` mitten im Wort („…-in-ber“). Neue Beiträge bekommen den Slug an der Wortgrenze;
bestehende bleiben, wie sie sind. Dieses Werkzeug zeigt nur, welche Beiträge betroffen wären. Ein alter Slug wird
nur zusammen mit einer 301-Weiterleitung alt → neu geändert, und das geschieht in WordPress, nicht hier.

  python -m news_radar slugs [--json]
"""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlsplit

from .store import Store
from .wordpress import slugify

HINWEIS = ("Trockenlauf: nichts geändert. Ein alter Slug wird nur zusammen mit einer 301-Weiterleitung alt → neu "
           "geändert (in WordPress), sonst brechen geteilte Links.")
_SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def alter_slug(titel: str, max_len: int = 70) -> str:
    """Slug nach der alten Regel (hart bei `max_len` gekürzt) – für Beiträge, deren Adresse der Radar nicht kennt."""
    text = titel.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:max_len].rstrip("-") or "beitrag"


def slug_aus_link(link: str) -> str:
    """Letztes Pfadstück einer Beitragsadresse (schöne Permalinks); leer bei Bearbeiten-Links und ?p=…"""
    teile = urlsplit(link or "")
    if teile.query or "/wp-admin/" in teile.path:
        return ""
    letztes = teile.path.rstrip("/").rsplit("/", 1)[-1]
    return letztes if _SLUG_RE.fullmatch(letztes) else ""


def alte_slugs(store: Store) -> list[dict]:
    """Beiträge in WordPress, deren Slug von der neuen Regel abweicht: {id, wp_post_id, titel, alt, neu, link}."""
    out = []
    for r in store.db.execute(
            "SELECT id, titel, wp_post_id, wp_link FROM drafts WHERE wp_post_id IS NOT NULL "
            "AND status IN ('veroeffentlicht', 'in_wordpress') ORDER BY id"):
        alt = slug_aus_link(r["wp_link"]) or alter_slug(r["titel"] or "")
        neu = slugify(r["titel"] or "")
        # WordPress hängt bei gleichen Slugs „-2“ an: das ist kein gekürzter Slug
        if alt == neu or re.fullmatch(re.escape(neu) + r"-\d+", alt):
            continue
        out.append({"id": r["id"], "wp_post_id": r["wp_post_id"], "titel": r["titel"], "alt": alt, "neu": neu,
                    "link": r["wp_link"] or ""})
    return out
