"""Beitragsbild-Kette: KI-Symbolbild → Bildpool → Stockfoto → Bildkarte. Es gibt keinen Beitrag ohne Bild.

- KI: Gemini-Bildmodell („Nano Banana“) über die Interactions-API, Prompt aus prompts/bild.md + Motiv des Writers.
  Nur mit `bild_prompt` – Rohfassungen bekommen ein Reserve-Bild, das KI-Bild entsteht mit dem fertigen Text.
- Bildpool: je Thema (prompts/bildpool.md) mehrere Symbolbilder unter data/bildpool/<thema>/, das am wenigsten
  genutzte zuerst. KI-Treffer wandern zusätzlich in den Pool ihres Themas.
- Stock/Karte: wie bisher in images.py (Unsplash/Pexels nur mit Schlüssel, sonst Tamil.de-Bildkarte).

KI-Bilder sind Symbolbilder und werden so gekennzeichnet (Bildnachweis), siehe prompts/bild.md.
"""

from __future__ import annotations

import base64
import io
import json
import logging
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

import requests
from PIL import Image, ImageOps

from . import images, prompts
from .config import Settings
from .images import SIZE, FeaturedImage

log = logging.getLogger(__name__)

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
KI_CREDIT = "Symbolbild: KI-generiert · Tamil.de"
MODI = ("ki", "pool", "stock", "karte")
# (headers, body) -> (status, json) – austauschbar für Tests
Transport = Callable[[dict, dict], tuple[int, dict]]


def _http_transport(timeout: float) -> Transport:
    def send(headers: dict, body: dict) -> tuple[int, dict]:
        resp = requests.post(GEMINI_URL, headers=headers, json=body, timeout=timeout)
        try:
            data = resp.json()
        except ValueError:
            data = {"text": resp.text[:300]}
        return resp.status_code, data if isinstance(data, dict) else {"data": data}

    return send


def _image_blocks(obj) -> Iterator[dict]:
    """Alle Bildblöcke {"type": "image", "data": …} in der Antwort, egal wie tief sie liegen."""
    if isinstance(obj, dict):
        if obj.get("type") == "image" and obj.get("data"):
            yield obj
        for value in obj.values():
            yield from _image_blocks(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _image_blocks(value)


def gemini_request(prompt: str, settings: Settings) -> dict:
    return {
        "model": settings.bild_modell,
        "input": prompt,
        "store": False,
        "response_format": {
            "type": "image",
            "mime_type": "image/png",
            "aspect_ratio": "16:9",
            "image_size": settings.bild_groesse,
        },
    }


def from_gemini(prompt: str, settings: Settings, slug: str, transport: Transport | None = None) -> FeaturedImage | None:
    """Ein Symbolbild von der Bild-KI; None bei fehlendem Schlüssel, Fehler oder unbrauchbarer Antwort (nie Exception)."""
    if not settings.gemini_key or not prompt.strip():
        return None
    headers = {"x-goog-api-key": settings.gemini_key, "Content-Type": "application/json"}
    body = gemini_request(prompt, settings)
    send = transport or _http_transport(90)
    status, data = 0, {}
    for attempt in (1, 2):
        try:
            status, data = send(headers, body)
        except requests.RequestException as exc:
            log.warning("Bild-KI nicht erreichbar: %s", exc)
            status, data = 0, {}
        if status == 200:
            break
        if (status == 0 or status == 429 or status >= 500) and attempt == 1:
            time.sleep(settings.bild_retry_pause)
            continue
        log.warning("Bild-KI antwortet %s: %s", status, json.dumps(data, ensure_ascii=False)[:300])
        return None
    if status != 200:
        return None
    if data.get("errors") or data.get("status") not in (None, "completed"):
        log.warning("Bild-KI ohne Ergebnis (%s): %s", data.get("status"), json.dumps(data.get("errors"), ensure_ascii=False)[:300])
        return None
    block = next(_image_blocks(data), None)
    if block is None:
        log.warning("Bild-KI-Antwort ohne Bildblock")
        return None
    try:
        raw = base64.b64decode(block["data"])
        with Image.open(io.BytesIO(raw)) as img:
            original = img.size
            fitted = ImageOps.fit(img.convert("RGB"), SIZE, Image.Resampling.LANCZOS)
    except (OSError, ValueError, TypeError) as exc:
        log.warning("Bild-KI-Bild unbrauchbar: %s", exc)
        return None
    return FeaturedImage(images._encode(fitted, ki=True), f"{slug}.jpg", "image/jpeg", KI_CREDIT, "ki", prompt=prompt,
                         modell=settings.bild_modell, breite=original[0], hoehe=original[1])



def ki_bilder(store, story_id: int) -> int:
    """Wie viele KI-Bilder (Herkunft `ki`, neu erzeugt) diese Story schon hat – für RADAR_KI_BILDER_JE_ARTIKEL."""
    return store.db.execute("SELECT COUNT(*) FROM assets WHERE story_id = ? AND herkunft = 'ki'",
                            (story_id,)).fetchone()[0]


def ki_bilder_heute(store, jetzt: datetime | None = None) -> int:
    """Neue KI-Bilder (Lizenz-Datensätze mit Herkunft `ki`, alle Storys) am heutigen Tag in Europe/Berlin – für
    RADAR_KI_BILDER_TAG. Poolbilder zählen nicht (sie sind kein neues Bild)."""
    from datetime import timedelta

    from .dates import TZ

    tag = (jetzt or datetime.now(timezone.utc)).astimezone(TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    von, bis = (t.astimezone(timezone.utc).isoformat(timespec="seconds") for t in (tag, tag + timedelta(days=1)))
    return store.db.execute("SELECT COUNT(*) FROM assets WHERE herkunft = 'ki' AND erstellt >= ? AND erstellt < ?",
                            (von, bis)).fetchone()[0]


# Zusätzlich zu den deutschen Listen (Gate, Social-Regelwerk): Prompts sind meist englisch, Quellen auch tamilisch.
# Englisch mit Wortgrenzen (nicht „war“ allein: im Deutschen „das Fest war schön“; nicht „court“ in „courtyard“).
HEIKEL_EN = re.compile(
    r"(?<![a-z])(?:funerals?|mourn(?:er|ers|ing)?|deaths?|dead|dying|corpses?|coffins?|graves?|hospitals?|"
    r"accidents?|crash(?:es|ed)?|disasters?|police(?:man|men|woman|women)?|polic(?:e|ing)|arrest(?:s|ed)?|"
    r"prisons?|jails?|court(?:s|room|rooms|house|houses)?|trials?|judges?|lawsuits?|"
    r"war(?:s|fare|time|[- ]zone|[- ]torn|[- ]memorial|[- ]crimes?)|(?:civil|at|the|of|a) war|soldiers?|"
    r"military|army|troops|refugees?|asylum|deport(?:ed|ation|ations)?|protest(?:s|ers?|ing)?|demonstrators?|"
    r"riots?|politicians?|politics|political|elections?|voting|parliament|ministers?|weapons?|guns?|rifles?|"
    r"bomb(?:s|ing|ings)?|explosions?|attacks?|terror(?:ism|ist|ists)?|blood(?:y)?|victims?|injur(?:y|ies|ed)|"
    r"wounded|killed|killings?|murder(?:s|ed)?|violence|violent)(?![a-z])", re.I)
# Tamilische Kernbegriffe als Wortanfang (Tamil hängt Endungen an: நீதிமன்றத்தில், மரணம்): Polizei, Gericht, Tod,
# Krieg, Flüchtling, Abschiebung, Leichnam, Begräbnis, Politik, Wahl, Waffe, Anschlag
HEIKEL_TA = ("காவல்", "போலீஸ்", "நீதிமன்ற", "நீதிபதி", "மரண", "இறப்பு", "இறந்த", "போர்", "யுத்த", "அகதி",
             "நாடுகடத்த", "சடலம்", "இறுதிச்சடங்கு", "அரசியல்", "தேர்தல்", "ஆயுத", "தாக்குதல்", "குண்டு")


def heikel_mehrsprachig(texte) -> str:
    """Erstes heikle Wort auf Englisch oder Tamil in den Texten; leer = keins."""
    for t in texte:
        m = HEIKEL_EN.search(t or "")
        if m:
            return m.group(0)
        tamil = next((w for w in HEIKEL_TA if re.search(r"(?<![\u0b80-\u0bff])" + w, t or "")), "")
        if tamil:
            return tamil
    return ""


def heikle_story(store, settings: Settings, story_id: int, texte=()) -> str:
    """Grund, warum die Story als heikel gilt (Markierung, Titel, Rubrik oder ein Wort in `texte`); leer = nicht."""
    from .agents.factcheck import sensibel_treffer
    from .social import regelwerk
    from .workflow import repo

    story = repo.story(store, story_id) or {}
    if story.get("sensibel"):
        return "heikles Thema: Story ist als sensibel markiert"
    # Rubrik der Story als Slug und Name (die Rubrik des Entwurfs gibt der Aufrufer in `texte` mit)
    kategorie = story.get("kategorie") or ""
    namen = [c.label for c in settings.categories if c.slug == kategorie]
    texte = [t for t in (story.get("titel") or "", kategorie, *namen, *texte) if isinstance(t, str) and t.strip()]
    treffer = next((w for w in map(sensibel_treffer, texte) if w), "") or regelwerk.heikel_wort(
        texte, regelwerk.aktuell(store)) or heikel_mehrsprachig(texte)
    return f"heikles Thema („{treffer}“)" if treffer else ""


def symbolbild_sperre(store, settings: Settings, story_id: int, texte=(), *, grenze: bool = True,
                      jetzt: datetime | None = None) -> str:
    """Leer, wenn für diese Story ein neues KI-Symbolbild entstehen darf – sonst der Grund (Spezifikation Bilder 4.2).
    Gemeinsam für die eingebaute KI-Stufe (agents/media.py) und den Weg „symbolbild“ der Agent-Sitzung
    (bildvorschlag.py): 1. BILD_KI_FREIGABE; 3. kein heikles Thema – Story als sensibel markiert, ein Wort aus der
    Liste des Gates (factcheck) oder aus der Liste heikler Themen des Social-Regelwerks (R2) in Titel, Prompt, Alt-Text
    o. Ä., dazu englische und tamilische Kernbegriffe (heikel_mehrsprachig) und die Rubrik; 5. höchstens
    RADAR_KI_BILDER_JE_ARTIKEL je Story und höchstens RADAR_KI_BILDER_TAG am Tag (Europe/Berlin, alle Storys; beides
    mit `grenze`). Auch „Neu generieren“ im Cockpit prüft hiermit.
    Offen (nicht gebaut): 4.2 Punkt 3 „nicht bei Berichten über eine bestimmte Person“ (nicht sicher erkennbar)."""
    if not settings.bild_ki_freigabe:
        return "KI-Symbolbilder nicht freigegeben (BILD_KI_FREIGABE)"
    if grund := heikle_story(store, settings, story_id, texte):
        return f"{grund} – kein KI-Bild, die Bildkarte bleibt"
    if grenze and ki_bilder(store, story_id) >= settings.ki_bilder_je_artikel:
        return (f"höchstens {settings.ki_bilder_je_artikel} KI-Bild(er) je Story (RADAR_KI_BILDER_JE_ARTIKEL) – "
                "schon erreicht")
    if grenze and ki_bilder_heute(store, jetzt) >= settings.ki_bilder_tag:
        return (f"höchstens {settings.ki_bilder_tag} KI-Bild(er) je Tag (RADAR_KI_BILDER_TAG) – heute schon "
                "erreicht, die Bildkarte bleibt")
    return ""

def gueltiges_thema(thema: str, kategorie: str = "", titel: str = "") -> str:
    """Nur Themen aus bildpool.md (das Thema kommt aus der Modellantwort und wird Teil eines Dateipfads)."""
    if thema in prompts.thema_slugs():
        return thema
    return prompts.thema_fuer(kategorie, titel)


class BildPool:
    """Reserve-Bilder je Thema mit Nutzungszähler (pool.json)."""

    _sperre = threading.Lock()  # mehrere Beiträge entstehen gleichzeitig; jeder liest und schreibt dieselbe pool.json

    def __init__(self, folder: Path):
        self.folder = folder
        self.index = folder / "pool.json"
        self._data: dict[str, list[dict]] = {}
        self._laden()

    def _laden(self) -> None:
        if self.index.exists():
            try:
                self._data = json.loads(self.index.read_text(encoding="utf-8"))
            except ValueError:
                log.warning("pool.json unlesbar – Pool wird neu aufgebaut")
                self._data = {}

    def _save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        # nie in place: ein Abbruch mittendrin ließe eine halbe Datei zurück, und der Pool finge bei Bild 1 wieder an
        images._schreiben(self.index, json.dumps(self._data, ensure_ascii=False, indent=1).encode("utf-8"))

    def themen(self) -> list[str]:
        return sorted(self._data)

    def status(self) -> dict[str, dict]:
        return {t: {"anzahl": len(e), "genutzt": sum(x.get("genutzt", 0) for x in e)} for t, e in sorted(self._data.items())}

    def anzahl(self, thema: str) -> int:
        return len(self._data.get(thema, []))

    def add(self, thema: str, image: FeaturedImage, prompt: str = "") -> Path:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", thema or ""):
            raise ValueError(f"Ungültiges Bildthema: {thema!r}")
        with self._sperre:
            self._laden()
            entries = self._data.setdefault(thema, [])
            (self.folder / thema).mkdir(parents=True, exist_ok=True)
            nummer = len(entries) + 1
            while (self.folder / thema / f"{thema}-{nummer:03d}.jpg").exists():
                nummer += 1  # nie ein vorhandenes Bild überschreiben
            name = f"{thema}-{nummer:03d}.jpg"
            (self.folder / thema / name).write_bytes(image.data)
            entries.append({
                "datei": name, "prompt": prompt, "credit": image.credit, "origin": image.origin,
                "modell": image.modell, "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "genutzt": 0,
            })
            self._save()
        return self.folder / thema / name

    def pick(self, thema: str, slug: str) -> FeaturedImage | None:
        """Das am wenigsten genutzte Bild des Themas (bei Gleichstand das älteste); zählt die Nutzung hoch."""
        with self._sperre:
            self._laden()
            entries = [e for e in self._data.get(thema, []) if (self.folder / thema / e["datei"]).exists()]
            if not entries:
                return None
            entry = min(entries, key=lambda e: (e.get("genutzt", 0), e.get("erstellt", "")))
            entry["genutzt"] = entry.get("genutzt", 0) + 1
            self._save()
        data = (self.folder / thema / entry["datei"]).read_bytes()
        breite, hoehe = images.masse(data)
        return FeaturedImage(data, f"{slug}.jpg", "image/jpeg", entry.get("credit") or KI_CREDIT, "pool",
                             prompt=entry.get("prompt") or "", modell=entry.get("modell") or "", breite=breite,
                             hoehe=hoehe)

    def fuellen(self, settings: Settings, thema: str | None = None, anzahl: int = 3,
                transport: Transport | None = None, store=None, budget=None) -> dict[str, int]:
        """Erzeugt fehlende Bilder je Thema aus den Motiv-Prompts in prompts/bildpool.md.

        Mit `store`/`budget` (Timer): jedes Bild wird vorher reserviert und als Kosten protokolliert; ist das Budget
        erreicht, hört das Auffüllen auf.
        """
        themen = [thema] if thema else prompts.thema_slugs()
        erzeugt: dict[str, int] = {}
        for t in themen:
            motiv = prompts.motiv_fuer_thema(t)
            if not motiv:
                log.warning("Thema %s steht nicht in bildpool.md", t)
                continue
            for n in range(self.anzahl(t), anzahl):
                prompt = prompts.bild_prompt_bauen(motiv, t)
                reservierung = None
                if budget is not None:
                    from .workflow.costs import BudgetErschoepft, bild_kosten

                    try:
                        reservierung = budget.reservieren(bild_kosten(settings.bild_modell, settings.bild_groesse), "bildpool")
                    except BudgetErschoepft as exc:
                        log.warning("Bildpool: %s", exc)
                        return erzeugt
                try:
                    image = from_gemini(prompt, settings, f"{t}-{n + 1}", transport)
                finally:
                    if reservierung is not None:
                        budget.freigeben(reservierung)
                if store is not None:
                    from .workflow.costs import bild_kosten
                    from .workflow.providers import usage_protokollieren

                    usage_protokollieren(store, rolle="bildpool", provider="gemini", modell_angefragt=settings.bild_modell,
                                         modell=settings.bild_modell, bilder=1 if image else 0,
                                         usd=bild_kosten(settings.bild_modell, settings.bild_groesse) if image else 0.0,
                                         status="ok" if image else "fehler")
                if image is None:
                    break
                self.add(t, image, prompt)
                erzeugt[t] = erzeugt.get(t, 0) + 1
        return erzeugt


def beitragsbild(
    settings: Settings,
    *,
    titel: str,
    kategorie: str,
    kategorie_label: str,
    slug: str,
    bild_prompt: str = "",
    bild_thema: str = "",
    bild_suchbegriff: str = "",
    transport: Transport | None = None,
    pool: BildPool | None = None,
    ki_sperre: str = "",
) -> FeaturedImage:
    """Immer ein Bild: KI (nur mit Prompt und Schlüssel) → Pool → Stock (nur mit Schlüssel) → Karte.
    KI und Pool nur mit BILD_KI_FREIGABE (Spezifikation Bilder 4.1, L11); sonst beginnt die Kette bei Stock.
    `ki_sperre` ist der Grund aus `symbolbild_sperre` (heikles Thema, Grenzen): dann kein neues KI-Bild, weiter beim
    Pool."""
    modus = settings.bild_modus if settings.bild_modus in MODI else "ki"
    if modus in ("ki", "pool") and not settings.bild_ki_freigabe:
        modus = "stock"
    thema = gueltiges_thema(bild_thema, kategorie, titel)
    if modus == "karte":
        return images.branded_card(titel, kategorie_label, slug, kategorie)
    pool = pool or BildPool(settings.bildpool_dir)
    if modus == "ki" and ki_sperre:
        log.info("Kein neues KI-Bild für %s: %s", slug, ki_sperre)
    if modus == "ki" and not ki_sperre and bild_prompt.strip() and settings.gemini_key:
        prompt = prompts.bild_prompt_bauen(bild_prompt, thema)
        image = from_gemini(prompt, settings, slug, transport)
        if image is not None:
            if thema:
                try:
                    pool.add(thema, image, prompt)
                except (OSError, ValueError) as exc:
                    log.warning("Pool nicht beschreibbar: %s", exc)
            return image
    if modus in ("ki", "pool") and thema:
        image = pool.pick(thema, slug)
        if image is not None:
            return image
    return images.featured_image(settings, bild_suchbegriff or titel, titel, kategorie_label, slug)
