"""HTML eines Entwurfs so, wie er auf tamil.de erscheint – für Vorschau und Veröffentlichung."""

from __future__ import annotations

import html
import re
from datetime import datetime
from urllib.parse import urlsplit

import nh3

_QUELLE_RE = re.compile(r'<p class="quelle">.*?</p>\s*', re.S)
_TAGS = {"p", "h2", "h3", "strong", "em", "b", "i", "ul", "ol", "li", "a", "br", "blockquote", "figure", "figcaption", "img",
         "div", "span", "table", "thead", "tbody", "tr", "th", "td"}
_ATTRIBUTE = {"*": {"class"}, "a": {"href", "title", "rel", "target"}, "img": {"src", "alt", "width", "height"},
              "th": {"colspan", "rowspan"}, "td": {"colspan", "rowspan"}}
_STEUERZEICHEN_RE = re.compile(r"[\x00-\x20\x7f]")


def sanitize_html(text: str) -> str:
    """Allowlist-Bereinigung (nh3/ammonia): nur erlaubte Tags und Attribute, Links und Bilder nur mit http/https/mailto
    oder relativ, keine Event-Handler, kein style, Inhalt von script/style wird verworfen. WordPress filtert für Autoren
    noch einmal (wp_kses_post)."""
    return nh3.clean(text or "", tags=_TAGS, attributes=_ATTRIBUTE, url_schemes={"http", "https", "mailto"},
                     link_rel=None, strip_comments=True)


def safe_url(url: str | None) -> str:
    """Nur absolute http/https-Adressen – alles andere (javascript:, data:, relative Pfade, Müll) wird zu „“,
    ebenso Adressen mit Benutzernamen: „https://wdr.de@boese.example“ sieht aus wie wdr.de und führt woandershin."""
    kandidat = _STEUERZEICHEN_RE.sub("", (url or "").strip())
    try:
        teile = urlsplit(kandidat)
    except ValueError:
        return ""
    if teile.scheme.lower() not in ("http", "https") or not teile.hostname or "@" in teile.netloc:
        return ""
    return kandidat


def format_date_de(value: str | None, with_time: bool = False) -> str:
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return value
    return dt.strftime("%d.%m.%Y %H:%M" if with_time else "%d.%m.%Y")


def _link(url: str, label: str) -> str:
    sicher = safe_url(url)
    if not sicher:
        return html.escape(label)
    return f'<a href="{html.escape(sicher, quote=True)}" rel="nofollow noopener" target="_blank">{html.escape(label)}</a>'


def render_kino_liste(fakten: dict) -> str:
    kinos = (fakten or {}).get("kinos") or []
    if not kinos:
        return ""
    by_city: dict[str, list[dict]] = {}
    for k in kinos:
        by_city.setdefault(k.get("stadt") or "Weitere Orte", []).append(k)
    parts = ["<h2>Spielorte und Termine</h2>", '<ul class="kino-liste">']
    for stadt in sorted(by_city):
        for k in sorted(by_city[stadt], key=lambda x: x.get("kino", "")):
            termine = [format_date_de(t, with_time=True) for t in k.get("termine") or []]
            termin_txt = ", ".join(t for t in termine if t)
            if not termin_txt and k.get("von") and k.get("bis") and str(k["bis"]) >= str(k["von"]):
                termin_txt = f"{format_date_de(k['von'])} bis {format_date_de(k['bis'])}"
            elif not termin_txt and k.get("von"):
                termin_txt = f"ab {format_date_de(k['von'])}"
            land = f" ({k['land']})" if k.get("land") and k["land"] != "DE" else ""
            line = f"<strong>{html.escape(stadt)}{land}</strong> – {html.escape(k.get('kino', ''))}"
            if termin_txt:
                line += f": {html.escape(termin_txt)}"
            if k.get("url"):
                line += " · " + _link(k["url"], "Tickets & Infos")
            parts.append(f"<li>{line}</li>")
    parts.append("</ul>")
    woche = (fakten or {}).get("woche")
    if woche:
        from .kino_providers import kinowoche_text

        zeit = kinowoche_text(str(woche)) or html.escape(str(woche))
        parts.append(f'<p class="hinweis">Stand: Kinowoche {zeit}. Angaben ohne Gewähr, bitte beim Kino prüfen.</p>')
    return "\n".join(parts)


def render_event_box(row: dict) -> str:
    rows = []
    from .termine import beginn_mit_zeit

    def zeitpunkt(wert: str) -> str:  # Uhrzeit nur, wenn eine bekannt ist („00:00“ stand sonst bei reinen Tagen)
        mit_zeit = "T" in wert and wert[11:16] != "00:00"
        return html.escape(format_date_de(wert, with_time=mit_zeit) + (" Uhr" if mit_zeit else ""))

    fakten = row.get("fakten") or {}
    if row.get("event_datum"):
        rows.append(f"<p><strong>Wann:</strong> {zeitpunkt(beginn_mit_zeit(row['event_datum'], fakten) or str(row['event_datum']))}</p>")
    if fakten.get("event_ende") and str(fakten["event_ende"]) != str(row.get("event_datum") or "")[:10]:  # selber Tag: sagt nichts Neues
        rows.append(f"<p><strong>Bis:</strong> {zeitpunkt(str(fakten['event_ende']))}</p>")
    if row.get("event_ort"):
        rows.append(f"<p><strong>Wo:</strong> {html.escape(row['event_ort'])}</p>")
    if fakten.get("event_veranstalter"):
        rows.append(f"<p><strong>Veranstalter:</strong> {html.escape(str(fakten['event_veranstalter']))}</p>")
    if fakten.get("event_preis"):
        rows.append(f"<p><strong>Eintritt:</strong> {html.escape(str(fakten['event_preis']))}</p>")
    if row.get("ticket_url"):
        rows.append(f"<p>{_link(row['ticket_url'], 'Tickets')}</p>")
    if not rows:
        return ""
    return '<div class="event-box">\n' + "\n".join(rows) + "\n</div>"


def url_schluessel(url: str) -> str:
    """Vergleichsform einer Adresse: ohne Anker, Schema und Host klein, ohne „www.“ und Schrägstrich am Ende."""
    try:
        teile = urlsplit((url or "").strip())
    except ValueError:
        return (url or "").strip()
    host = (teile.hostname or "").lower().removeprefix("www.")
    return f"{host}{teile.path.rstrip('/')}" + (f"?{teile.query}" if teile.query else "")


def _kurz(text: str, laenge: int = 60) -> str:
    text = " ".join((text or "").split())
    if len(text) <= laenge:
        return text
    return text[:laenge].rsplit(" ", 1)[0].rstrip(" ,;:–-") + " …"


def quellen_links(row: dict) -> list[tuple[str, str]]:
    """(Adresse, Name) der Quellenzeile: jede Adresse nur einmal; tragen zwei Quellen denselben Namen
    („Eventfrog CH, Eventfrog CH“, Befund 6c), bekommt jede weitere den Titel ihres Dokuments („Eventfrog CH: …“),
    ohne Titel eine Zählung („Eventfrog CH (2)“)."""
    roh = [(row.get("quelle_url") or "", row.get("quelle_name") or "Quelle", "")]
    roh += [(e.get("url") or "", e.get("name") or e.get("url") or "", e.get("titel") or "")
            for e in row.get("weitere_quellen") or [] if isinstance(e, dict)]
    gesehen: set[str] = set()
    namen: dict[str, int] = {}
    vergeben: set[str] = set()
    out = []
    for url, name, titel in roh:
        if not url or url_schluessel(url) in gesehen:
            continue
        gesehen.add(url_schluessel(url))
        schluessel = name.strip().lower()
        namen[schluessel] = namen.get(schluessel, 0) + 1
        label = name
        if namen[schluessel] > 1:
            label = f"{name}: {_kurz(titel)}" if titel.strip() and _kurz(titel).lower() != schluessel else ""
            if not label or label.lower() in vergeben:
                label = f"{name} ({namen[schluessel]})"
        vergeben.add(label.lower())
        out.append((url, label))
    return out


def render_content(row: dict) -> str:
    """Haupttext + Kino-/Event-Block + verlinkte Quellen. `row` ist ein Entwurf aus dem Store."""
    body = _QUELLE_RE.sub("", sanitize_html(row.get("inhalt_html") or "")).rstrip()
    blocks = [body]
    if row.get("typ") == "kino_termine":
        blocks.append(render_kino_liste(row.get("fakten") or {}))
    elif row.get("typ") == "event":
        blocks.append(render_event_box(row))
    if row.get("quelle_url"):
        links = [_link(url, name) for url, name in quellen_links(row)]
        blocks.append('<p class="quelle">Quelle: ' + ", ".join(links) + "</p>")
    return "\n".join(b for b in blocks if b)
