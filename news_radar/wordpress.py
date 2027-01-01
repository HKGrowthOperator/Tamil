"""WordPress-REST-Anbindung (Vertrag Pos. B.3.2) mit Anwendungspasswort."""

from __future__ import annotations

import logging
import re
import unicodedata

import requests
from urllib.parse import quote

from .images import FeaturedImage

log = logging.getLogger(__name__)


def slugify(text: str, max_len: int = 70) -> str:
    """Slug aus dem Titel, höchstens `max_len` Zeichen, gekürzt an der letzten Wortgrenze (Befund 6a: nie „…-in-ber“).

    Nur ein Wort, das allein über die Grenze reicht (oder vor dem die Wortgrenze in der ersten Hälfte läge), wird hart
    gekürzt – sonst schrumpfte der Slug auf ein, zwei kurze Wörter. Bestehende Slugs ändert das nicht (WordPress
    behält den Slug eines angelegten Beitrags); alte Slugs listet `python -m news_radar slugs` (nur Trockenlauf)."""
    text = text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    if len(text) > max_len:
        grenze = text.rfind("-", 0, max_len + 1)  # Bindestrich direkt hinter der Grenze zählt: ganzes Wort
        text = text[:grenze] if grenze >= max_len // 2 else text[:max_len]
    return text.rstrip("-") or "beitrag"


class WordPress:
    def __init__(self, base_url: str, user: str, app_password: str, session: requests.Session | None = None):
        self.api = f"{base_url.rstrip('/')}/wp-json/wp/v2"
        self.http = session or requests.Session()
        self.http.auth = (user, app_password)
        self.http.headers["User-Agent"] = "TamilDE-NewsRadar/1.0"
        self._categories: dict[str, int] | None = None
        self._tags: dict[str, int] = {}

    def _req(self, method: str, path: str, **kwargs) -> dict | list:
        resp = self.http.request(method, f"{self.api}/{path}", timeout=30, **kwargs)
        if resp.status_code >= 400:
            raise RuntimeError(f"WordPress {method} {path} -> {resp.status_code}: {resp.text[:300]}")
        return resp.json()

    def category_id(self, slug: str) -> int | None:
        if self._categories is None:
            cats = self._req("GET", "categories", params={"per_page": 100, "_fields": "id,slug"})
            self._categories = {c["slug"]: c["id"] for c in cats}
        return self._categories.get(slug)

    def tag_id(self, name: str) -> int:
        key = name.strip().lower()
        if key in self._tags:
            return self._tags[key]
        found = self._req("GET", "tags", params={"search": name, "per_page": 20, "_fields": "id,name"})
        for tag in found:
            if tag["name"].strip().lower() == key:
                self._tags[key] = tag["id"]
                return tag["id"]
        created = self._req("POST", "tags", json={"name": name.strip()})
        self._tags[key] = created["id"]
        return created["id"]

    def upload_media(self, image: FeaturedImage, alt: str) -> int:
        media = self._req(
            "POST",
            "media",
            data=image.data,
            headers={"Content-Disposition": f'attachment; filename="{image.filename}"', "Content-Type": image.mime},
        )
        self._req("POST", f"media/{media['id']}", json={"alt_text": alt, "caption": image.credit})
        return media["id"]

    def media_quelle(self, media_id: int) -> str:
        """Öffentliche Adresse einer Datei aus der Mediathek (Social: Meta lädt das Bild von dort)."""
        return str(self._req("GET", f"media/{media_id}", params={"_fields": "source_url"}).get("source_url", ""))

    def create_post(
        self,
        *,
        title: str,
        content: str,
        excerpt: str,
        status: str,
        category_slug: str,
        tags: list[str],
        media_id: int | None,
        slug: str,
        meta: dict | None = None,
    ) -> dict:
        payload: dict = {
            "title": title,
            "content": content,
            "excerpt": excerpt,
            "status": status,
            "slug": slug,
            "tags": [self.tag_id(t) for t in tags if t.strip()],
        }
        cat_id = self.category_id(category_slug) or self.category_id("news")
        if cat_id:
            payload["categories"] = [cat_id]
        if media_id:
            payload["featured_media"] = media_id
        if meta:
            payload["meta"] = meta
        return self._req("POST", "posts", json=payload)

    def edit_link(self, post: dict) -> str:
        base = self.api.removesuffix("/wp-json/wp/v2")
        return f"{base}/wp-admin/post.php?post={post['id']}&action=edit"


class UnklareAntwort(requests.RequestException):
    """Die Website antwortet mit „ok“, aber nicht als Plugin (Wartungsseite, Zwischenspeicher, fremde Anmeldung): ob der
    Beitrag dort liegt, ist offen. Vorübergehend; der nächste Versuch erkennt ihn an der Kennung."""


class VonHandGeaendert(RuntimeError):
    """Jemand hat Titel, Text oder Teaser in WordPress geändert; nichts wurde überschrieben."""


def _beitrag(was: str, code: int, data: dict) -> dict:
    if not isinstance(data.get("id"), int) or data["id"] <= 0:
        raise UnklareAntwort(f"WordPress {was} -> {code} ohne Beitrag: {str(data)[:200]}")
    return data


class TamilRadarClient:
    """Plugin-Pfad (tamil-radar/v1): ein Aufruf legt Beitrag, Bild, Kategorie, Schlagworte, Meta und SEO an.

    Dubletten erkennt das Plugin an `meta.radar_uid` (409) – `create()` liefert dann {"duplikat": True, "id", "link",
    "edit_link", "status", "von_hand"}, statt zu werfen. Alles andere ≥ 400 wirft RuntimeError wie der Core-Client.
    """

    def __init__(self, base_url: str, user: str, app_password: str, session: requests.Session | None = None):
        self.base = base_url.rstrip("/")
        self.api = f"{self.base}/wp-json/tamil-radar/v1"
        self.http = session or requests.Session()
        self.http.auth = (user, app_password)
        self.http.headers["User-Agent"] = "TamilDE-NewsRadar/1.0"

    def _req(self, method: str, path: str, **kwargs) -> tuple[int, dict]:
        resp = self.http.request(method, f"{self.api}/{path}", timeout=60, **kwargs)
        try:
            data = resp.json()
        except ValueError:
            data = {"text": resp.text[:300]}
        return resp.status_code, data if isinstance(data, dict) else {"data": data}

    def status(self) -> dict | None:
        """None, wenn das Plugin nicht antwortet."""
        try:
            code, data = self._req("GET", "status")
        except requests.RequestException as exc:
            log.info("tamil-radar/v1/status nicht erreichbar: %s", exc)
            return None
        return data if code == 200 and "plugin" in data else None

    def create(self, payload: dict) -> dict:
        code, data = self._req("POST", "beitrag", json=payload)
        if code == 409:
            extra = data.get("data") if isinstance(data.get("data"), dict) else {}
            return {"duplikat": True, "id": extra.get("id"), "link": extra.get("link"), "edit_link": extra.get("edit_link"),
                    "status": extra.get("beitrag_status"), "von_hand": bool(extra.get("von_hand"))}
        if code >= 400:
            raise RuntimeError(f"WordPress POST beitrag -> {code}: {str(data)[:300]}")
        return _beitrag("POST beitrag", code, data)

    def get(self, uid: str) -> dict | None:
        code, data = self._req("GET", f"beitrag/{quote(uid, safe='')}")
        return _beitrag("GET beitrag", code, data) if code == 200 else None

    def update(self, uid: str, payload: dict) -> dict:
        """Mit `nur_unberuehrt` schreibt das Plugin nur, wenn niemand den Beitrag in WordPress geändert hat, sonst
        VonHandGeaendert."""
        # uid als ein Pfadsegment: Adressen als uid („https://…/:story-12“) dürfen den Pfad nicht verändern
        code, data = self._req("PUT", f"beitrag/{quote(uid, safe='')}", json=payload)
        if code == 409 and data.get("code") == "tamil_radar_von_hand":
            raise VonHandGeaendert("Der Beitrag wurde in WordPress von Hand geändert")
        if code >= 400:
            raise RuntimeError(f"WordPress PUT beitrag/{uid} -> {code}: {str(data)[:300]}")
        return _beitrag(f"PUT beitrag/{uid}", code, data)

    def edit_link(self, post: dict) -> str:
        return post.get("edit_link") or f"{self.base}/wp-admin/post.php?post={post.get('id')}&action=edit"

    # ---- Einsendungen (F1, integrationen.md §3): der Radar holt ab, WordPress ruft nie den Radar --------------
    # Fehlertexte nennen nur HTTP-Status und Fehlercode – nie den Inhalt (darin stehen Namen und Kontaktdaten).
    @staticmethod
    def _vorgang(vorgang: str) -> str:
        if not VORGANG_RE.fullmatch(vorgang or ""):
            raise ValueError("keine gültige Vorgangsnummer")
        return vorgang

    @staticmethod
    def _fehler(was: str, code: int, data: dict) -> RuntimeError:
        kennung = data.get("code") if isinstance(data.get("code"), str) else ""
        return RuntimeError(f"WordPress {was} -> {code}" + (f" ({kennung[:60]})" if kennung else ""))

    def einsendungen(self, nach: int, anzahl: int = 50) -> dict | None:
        """Neue Einsendungen ab dem Cursor. None bei 503 (Funktion aus oder tamil-site fehlt: nichts abzuholen)."""
        code, data = self._req("GET", "einsendungen", params={"nach": int(nach), "anzahl": int(anzahl)})
        if code == 503:
            return None
        if code != 200 or not isinstance(data.get("einsendungen"), list):
            raise self._fehler("GET einsendungen", code, data)
        return data

    def einsendung(self, vorgang: str) -> dict | None:
        """Eine Einsendung; None, wenn es sie (nicht mehr) gibt."""
        code, data = self._req("GET", f"einsendung/{self._vorgang(vorgang)}")
        if code == 404:
            return None
        if code != 200:
            raise self._fehler("GET einsendung", code, data)
        return data

    def einsendung_status(self, vorgang: str, status: str) -> dict:
        """Status setzen. 409 (schon anders abgeschlossen) → {"konflikt": True, "aktuell": …}; 404 → {"fehlt": True};
        eine dauerhafte Ablehnung (4xx außer 401, 403, 408, 429) → {"abgewiesen": code}. Sonst RuntimeError."""
        code, data = self._req("POST", f"einsendung/{self._vorgang(vorgang)}/status", json={"status": status})
        if code == 409:
            extra = data.get("data") if isinstance(data.get("data"), dict) else {}
            return {"konflikt": True, "aktuell": str(extra.get("aktuell", ""))}
        if code == 404:
            return {"fehlt": True}
        if 400 <= code < 500 and code not in VORUEBERGEHEND:
            return {"abgewiesen": code}
        if code != 200:
            raise self._fehler("POST einsendung/status", code, data)
        return data

    def einsendung_bild(self, vorgang: str) -> dict | None:
        code, data = self._req("GET", f"einsendung/{self._vorgang(vorgang)}/bild")
        if code == 404:
            return None
        if code != 200:
            raise self._fehler("GET einsendung/bild", code, data)
        return data

    # ---- Verzeichnis (F2, integrationen.md §3 „Verzeichnis“): abholen, prüfen ablegen, nach Freigabe schreiben ------
    # Lesen wirft bei Fehlern (nur Status und Fehlercode im Text); Schreiben gibt (HTTP-Status, Antwort) zurück, damit
    # verzeichnis.py 409 (Stand, Konflikt) und 4xx (Abweisung mit Feldnamen) unterscheiden kann.
    @staticmethod
    def _vz_vorgang(vorgang: str) -> str:
        if not VZ_VORGANG_RE.fullmatch(vorgang or ""):
            raise ValueError("keine gültige Vorgangsnummer des Verzeichnisses")
        return vorgang

    def _vz_liste(self, was: str, nach: int, anzahl: int) -> dict | None:
        code, data = self._req("GET", f"verzeichnis/{was}", params={"nach": int(nach), "anzahl": int(anzahl)})
        if code == 503:  # Funktion „verzeichnis“ aus oder tamil-site fehlt: nichts abzuholen
            return None
        if code != 200 or not isinstance(data.get(was), list):
            raise self._fehler(f"GET verzeichnis/{was}", code, data)
        return data

    def vz_einsendungen(self, nach: int, anzahl: int = 50) -> dict | None:
        """{einsendungen: [...], naechster: id} ab dem Cursor; None bei 503."""
        return self._vz_liste("einsendungen", nach, anzahl)

    def vz_eintraege(self, nach: int, anzahl: int = 100) -> dict | None:
        """{eintraege: [...], naechster: id} (alle Status) für die Dublettenprüfung; None bei 503."""
        return self._vz_liste("eintraege", nach, anzahl)

    def vz_einsendung(self, vorgang: str) -> dict | None:
        code, data = self._req("GET", f"verzeichnis/einsendung/{self._vz_vorgang(vorgang)}")
        if code == 404:
            return None
        if code != 200:
            raise self._fehler("GET verzeichnis/einsendung", code, data)
        return data

    def vz_eintrag(self, eintrag_id: int) -> dict | None:
        code, data = self._req("GET", f"verzeichnis/eintrag/{int(eintrag_id)}")
        if code == 404:
            return None
        if code != 200:
            raise self._fehler("GET verzeichnis/eintrag", code, data)
        return data

    def vz_status(self, vorgang: str, status: str, pruefung: dict | None = None) -> tuple[int, dict]:
        body: dict = {"status": status}
        if pruefung is not None:
            body["pruefung"] = pruefung
        return self._req("POST", f"verzeichnis/einsendung/{self._vz_vorgang(vorgang)}/status", json=body)

    def vz_anlegen(self, vorgang: str, felder: dict) -> tuple[int, dict]:
        return self._req("POST", "verzeichnis/eintrag", json={"einsendung": self._vz_vorgang(vorgang), "felder": felder})

    def vz_aendern(self, eintrag_id: int, vorgang: str, stand: str, felder: dict) -> tuple[int, dict]:
        return self._req("POST", f"verzeichnis/eintrag/{int(eintrag_id)}",
                         json={"einsendung": self._vz_vorgang(vorgang), "stand": stand, "felder": felder})

    def vz_entfernen(self, eintrag_id: int, vorgang: str, stand: str) -> tuple[int, dict]:
        return self._req("POST", f"verzeichnis/eintrag/{int(eintrag_id)}/entfernen",
                         json={"einsendung": self._vz_vorgang(vorgang), "stand": stand})


VORUEBERGEHEND = (401, 403, 408, 429)  # Anmeldung, Recht, Zeit, Drossel: beim nächsten Lauf erneut
VORGANG_RE = re.compile(r"T\d{6}-[A-HJ-NP-Z2-9]{5}")
VZ_VORGANG_RE = re.compile(r"V\d{6}-[A-HJ-NP-Z2-9]{5}")  # Verzeichnis (F2): V + Datum + fünf Zeichen


def make_client(base_url: str, user: str, app_password: str, session: requests.Session | None = None,
                ohne_plugin: bool = False):
    """Client des Plugins tamil-radar. Der Core-REST-Client nur mit `ohne_plugin` (RADAR_WP_OHNE_PLUGIN=an).

    Ist die Website gerade nicht erreichbar (Neustart, Wartung) oder lehnt sie die Anmeldung ab, wirft das einen ConnectionError, statt auf den Core-Weg
    auszuweichen: der legt Beiträge ohne Kennung, Bildnachweis und Termindaten an, und der nächste Lauf doppelt sie."""
    client = TamilRadarClient(base_url, user, app_password, session)
    try:
        code, _ = client._req("GET", "status")
    except requests.RequestException as exc:
        raise requests.ConnectionError(f"Website nicht erreichbar: {exc}") from exc
    if code == 429 or code >= 500:
        raise requests.ConnectionError(f"Website nicht erreichbar (Status {code})")
    if code in (401, 403):  # Zugang abgelaufen: der Core-Weg scheitert ebenso und verbrennt jede Freigabe als „Fehler“
        raise requests.ConnectionError(f"Website lehnt die Anmeldung ab (Status {code}) – WP_USER und WP_APP_PASSWORD prüfen")
    if client.status() is not None:
        return client
    if ohne_plugin:
        return WordPress(base_url, user, app_password, session)
    # Bis 01.01.2027 schrieb der Radar hier still über die Core-REST; war das Plugin nur kurz aus oder kam eine
    # Wartungsseite, entstand ein Beitrag ohne Kennung und beim nächsten Lauf ein zweiter.
    raise requests.ConnectionError(f"Plugin tamil-radar antwortet nicht (Status {code}) – in WordPress unter Plugins prüfen")
