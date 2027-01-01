"""Bild mit Lizenz: Archiv → Quelle → Register → Stock → Pool → KI → Bildkarte (Reihenfolge per BILD_REIHENFOLGE).

- archiv: lizenzierte eigene Bilder unter data/archiv/ mit archiv.json (Rechteinhaber, Lizenz, Umfang, Ablauf, Themen)
- quelle: Pressebild der Quelle nur, wenn im Register `bild_nutzen = true` steht (dokumentierte Erlaubnis)
- register: Teilbild einer Belegseite, deren Host im Bildquellen-Register steht (Tempel, Verein, Veranstalter …; Regeln
  wie der Weg „quelle“ in bildvorschlag.py), keine Plakate, nie bei heiklen Themen; nur mit RADAR_FOTOS_VERANSTALTER=an,
  denn eine schriftliche Erlaubnis liegt nicht vor (sonst setzt ein Mensch das Foto im Cockpit)
- stock: Unsplash/Pexels mit Schlüssel, Lizenz der Plattform
- pool: Reserve-Symbolbilder (KI) je Thema – nur mit BILD_KI_FREIGABE
- ki: neues KI-Symbolbild – nur mit BILD_KI_FREIGABE, höchstens RADAR_KI_BILDER_JE_ARTIKEL je Story, nur mit Budget
- karte: Tamil.de-Bildkarte (immer möglich)
Jedes Bild bekommt über `lizenz.anlegen` einen Datensatz in `assets` (Kürzel, Umfang je Kürzel, Nachweis, Beleg).
KI-Bilder bleiben als Symbolbild gekennzeichnet.
"""

from __future__ import annotations

import io
import json
import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from PIL import Image, ImageOps

from .. import bilder, images, lizenz, net, prompts, schalter
from ..config import Source
from ..images import FeaturedImage
from ..store import now_iso
from ..workflow import costs, repo
from ..workflow.providers import usage_protokollieren
from . import Kontext

log = logging.getLogger(__name__)


@dataclass
class Bild:
    image: FeaturedImage
    rechteinhaber: str
    lizenz: str
    umfang: str = ""  # Menge aus website, social, print (lizenz.umfang_text)
    attribution: str = ""
    ablauf: str = ""
    quelle_url: str = ""
    ki: bool = False
    felder: dict = field(default_factory=dict)  # weitere Felder des Lizenz-Datensatzes (urheber, lizenz_kuerzel …)


def _aus_datensatz(image: FeaturedImage, d: dict) -> Bild:
    d = dict(d)
    d.pop("herkunft", None)
    return Bild(image, d.pop("rechteinhaber", ""), d.pop("lizenz", ""), d.pop("umfang", ""), d.pop("attribution", ""),
                d.pop("ablauf", ""), d.pop("quelle_url", ""), bool(d.pop("ki", False)), d)


def karte(titel: str, kategorie_label: str, slug: str, kategorie: str = "") -> Bild:
    img = images.branded_card(titel, kategorie_label, slug, kategorie)
    return _aus_datensatz(img, lizenz.datensatz(img, titel=titel))


def _archiv_beleg(eintrag: dict) -> str:
    return f"Archiv data/archiv/archiv.json: {eintrag.get('datei')}"


def _archiv(ctx: Kontext, thema: str, kategorie: str, slug: str) -> Bild | None:
    ordner = ctx.settings.data_dir / "archiv"
    index = ordner / "archiv.json"
    if not index.exists():
        return None
    try:
        eintraege = json.loads(index.read_text(encoding="utf-8"))
    except ValueError:
        log.warning("archiv.json unlesbar")
        return None
    heute = date.today().isoformat()
    genutzt = Counter(r[0] for r in ctx.store.db.execute("SELECT beleg FROM assets WHERE herkunft = 'archiv'"))
    # Erst Bilder zum Thema, dann zur Rubrik; darin das am seltensten genutzte (sonst trüge jeder Beitrag das erste)
    for e in sorted(eintraege, key=lambda e: (thema not in (e.get("themen") or []), genutzt[_archiv_beleg(e)])):
        themen = set(e.get("themen") or []) | set(e.get("rubriken") or [])
        if thema not in themen and kategorie not in themen:
            continue
        if e.get("ablauf") and e["ablauf"] < heute:
            continue
        pfad = ordner / e.get("datei", "")
        if not e.get("lizenz") or not e.get("rechteinhaber") or not pfad.is_file():
            continue  # ohne dokumentierte Lizenz kein Bild
        data = images.from_upload(pfad.read_bytes(), slug, credit=e.get("attribution") or f"Foto: {e['rechteinhaber']}")
        kuerzel = e.get("lizenz_kuerzel") if lizenz.gueltig(e.get("lizenz_kuerzel") or "") else ""
        wunsch = lizenz.umfang_menge(e.get("umfang")) or None
        return Bild(FeaturedImage(data.data, data.filename, data.mime, data.credit, "archiv", breite=data.breite,
                                  hoehe=data.hoehe), e["rechteinhaber"],
                    e["lizenz"], lizenz.umfang_fuer(kuerzel, wunsch) if kuerzel else "", data.credit, e.get("ablauf", ""),
                    felder={"urheber": e.get("urheber") or "", "lizenz_kuerzel": kuerzel,
                            "lizenz_url": e.get("lizenz_url") or lizenz.lizenz_url(kuerzel),
                            "bearbeitung": "zugeschnitten", "beleg": _archiv_beleg(e),
                            "geprueft_von": "dienst", "geprueft_am": now_iso(), **lizenz.masse_felder(data)})
    return None


def _quelle(source: Source | None, bild_url: str, slug: str) -> Bild | None:
    if not source or not source.bild_nutzen or not bild_url:
        return None
    logo = images.logo_grund([], datei=bild_url.rsplit("/", 1)[-1].split("?")[0])
    if logo:  # Logos und Standardbilder der Quelle sind kein Beitragsbild: nächste Stufe
        log.info("Pressebild nicht übernommen: Logo oder Markenbild (%s)", logo)
        return None
    try:
        got = net.safe_get(bild_url, accept=net.IMAGE_TYPES, max_bytes=8_000_000, timeout=10)
        with Image.open(io.BytesIO(got.content)) as img:
            gedreht = ImageOps.exif_transpose(img)
            if images.wenige_farben(gedreht):
                log.info("Pressebild nicht übernommen: Logo oder Grafik (wenige Farben)")
                return None
            original = gedreht.size  # Originalmaße nach EXIF-Drehung
            fitted = images.zuschneiden(gedreht.convert("RGB"))
    except (requests.RequestException, ValueError, OSError) as exc:
        log.info("Pressebild nicht übernommen: %s", exc)
        return None
    credit = f"Foto: {source.betreiber or source.name}"
    # dokumentierte Erlaubnis im Register: Nutzungsrecht; ihr Umfang ist nicht eingetragen, also nur Website
    bild = FeaturedImage(images._encode(fitted), f"{slug}.jpg", "image/jpeg", credit, "quelle", breite=original[0],
                         hoehe=original[1])
    return Bild(bild,
                source.betreiber or source.name, f"Erlaubnis laut Quellen-Register ({source.vertrag or 'bild_nutzen'})",
                umfang="website", attribution=credit, quelle_url=bild_url,
                felder={"lizenz_kuerzel": "nutzungsrecht", "bild_url": bild_url, "bearbeitung": "zugeschnitten",
                        "beleg": f"Quellen-Register sources.toml: {source.name} ({source.vertrag or 'bild_nutzen'})",
                        "geprueft_von": "dienst", "geprueft_am": now_iso(), **lizenz.masse_felder(bild)})


def _register(ctx: Kontext, story_id: int, slug: str) -> Bild | None:
    from .. import bildvorschlag

    if ctx.fetch_text is not None:  # Kontext mit Fake-Netz (Tests, Abnahme): nie das echte Netz
        return None
    b = bildvorschlag.register_bild(ctx.store, ctx.settings, story_id,
                                    [d.url for d in repo.dokumente(ctx.store, story_id)])
    if b is None:
        return None
    fitted = images.zuschneiden(b["img"].convert("RGB"))
    img = FeaturedImage(images._encode(fitted), f"{slug}.jpg", "image/jpeg", b["nachweis"], "quelle",
                        breite=b["original_breite"], hoehe=b["original_hoehe"])
    return Bild(img, b["rechteinhaber"], b["lizenz"], umfang=b["umfang"], attribution=b["nachweis"],
                quelle_url=b["quelle_url"],
                felder={"lizenz_kuerzel": b["lizenz_kuerzel"], "bild_url": b["bild_url"], "bearbeitung": "zugeschnitten",
                        "beleg": b["beleg"], "geprueft_von": "dienst", "geprueft_am": now_iso(),
                        **lizenz.masse_felder(img)})


# Zweiter Versuch, wenn der Suchbegriff des Textes nichts findet („arangetram hamm stage“): ein fester, einfacher
# Begriff je Thema. Ohne ihn blieb es bei der Bildkarte, obwohl es passende Symbolfotos gibt.
STOCK_SUCHE = {
    "tempelfest": "hindu temple festival", "tempel-innen": "hindu temple oil lamp", "gemeindefest": "indian festival food",
    "tamilschule": "classroom notebooks", "kolam": "rangoli", "pongal": "pongal festival",
    "bharatanatyam": "bharatanatyam dance", "parai-musik": "drums hands", "kino-saal": "cinema seats",
    "kino-abend": "cinema night", "filmplakat-wand": "cinema foyer", "konzert-buehne": "concert crowd stage",
    "musik-studio": "recording studio microphone", "sri-lanka-kueste": "sri lanka coast", "sri-lanka-stadt": "colombo street",
    "tamil-nadu-tempel": "tamil nadu temple", "chennai-stadt": "chennai", "rezept-kueche": "indian spices kitchen",
    "gericht-tisch": "dosa", "strassenkueche": "street food cooking", "cricket": "cricket match",
    "fussball": "football pitch", "event-halle": "event hall stage", "hochzeit": "indian wedding decoration",
    "buch-literatur": "books reading", "tamil-sprache": "handwriting notebook",
}


def _stock(ctx: Kontext, suchbegriff: str, slug: str, thema: str = "") -> Bild | None:
    for begriff in dict.fromkeys(b for b in (suchbegriff.strip(), STOCK_SUCHE.get(thema, "")) if b):
        bild = _stock_suche(ctx, begriff, slug)
        if bild is not None:
            return bild
    return None


def _stock_suche(ctx: Kontext, suchbegriff: str, slug: str) -> Bild | None:
    s = ctx.settings
    seit = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat(timespec="seconds")
    benutzt = {r[0] for r in ctx.store.db.execute(
        "SELECT quelle_url FROM assets WHERE herkunft = 'stock' AND erstellt >= ?", (seit,)) if r[0]}
    for fn, key, plattform in ((images.from_unsplash, s.unsplash_key, "Unsplash"), (images.from_pexels, s.pexels_key, "Pexels")):
        if not key:
            continue
        try:
            img = fn(suchbegriff, key, slug, benutzt)
            if img:
                with Image.open(io.BytesIO(img.data)) as probe:
                    probe.load()  # abgebrochener Download oder Fehlerseite statt Bild: nächste Stufe
        except (requests.RequestException, OSError, ValueError, LookupError, TypeError) as exc:
            log.info("Stockfoto (%s) fehlgeschlagen: %s", plattform, exc)
            continue
        if img:
            return _aus_datensatz(img, lizenz.datensatz(img))
    return None


def _ki(ctx: Kontext, story_id: int, bild_prompt: str, thema: str, slug: str, pool: bilder.BildPool,
        texte: tuple[str, ...] = ()) -> Bild | None:
    s = ctx.settings
    if not s.gemini_key or not bild_prompt.strip():
        return None
    # Freigabe, heikles Thema, Grenze je Story: dieselbe Prüfung wie für Symbolbilder der Agent-Sitzung
    sperre = bilder.symbolbild_sperre(ctx.store, s, story_id, (*texte, bild_prompt))
    if sperre:
        log.info("KI-Bild übersprungen: %s", sperre)
        return None
    betrag = costs.bild_kosten(s.bild_modell, s.bild_groesse)
    story = repo.story(ctx.store, story_id)
    if story and story.get("typ") != "dossier" and \
            repo.kosten_story(ctx.store, story_id)["usd"] + betrag > s.kosten_story_usd:
        log.info("KI-Bild übersprungen: Kostendeckel je Story erreicht")  # das Bild zählt zum Deckel
        return None
    reservierung = None
    if ctx.budget is not None:
        try:
            reservierung = ctx.budget.reservieren(betrag, "bild", story_id)
        except costs.BudgetErschoepft:
            log.info("KI-Bild übersprungen: Budget erreicht")
            return None
    try:
        prompt = prompts.bild_prompt_bauen(bild_prompt, thema)
        img = bilder.from_gemini(prompt, s, slug, ctx.bild_transport)
        usage_protokollieren(ctx.store, rolle="bild", provider="gemini", modell_angefragt=s.bild_modell,
                             modell=s.bild_modell, usd=betrag if img else 0.0, bilder=1 if img else 0,
                             status="ok" if img else "fehler", story_id=story_id)
    finally:
        if reservierung is not None:
            ctx.budget.freigeben(reservierung)
    if img is None:
        return None
    if thema:
        try:
            pool.add(thema, img, prompt)
        except (OSError, ValueError) as exc:
            log.warning("Pool nicht beschreibbar: %s", exc)
    return _aus_datensatz(img, lizenz.datensatz(img))


def besorgen(ctx: Kontext, story: dict, felder: dict, slug: str, *, kategorie_label: str,
             quelle: Source | None = None, quelle_bild: str = "") -> tuple[Bild, list[str]]:
    """Das erste verfügbare Bild in der eingestellten Reihenfolge; die Bildkarte fällt nie aus."""
    s = ctx.settings
    thema = bilder.gueltiges_thema(felder.get("bild_thema") or "", felder.get("kategorie") or "", felder.get("titel") or "")
    pool = bilder.BildPool(s.bildpool_dir)
    versucht = []
    # Neben einem Bericht über Gewalt oder ein Verfahren steht nie ein fremdes Gesicht oder ein fremder Tempel
    heikel = bilder.heikle_story(ctx.store, s, story["id"], (felder.get("titel") or "", felder.get("teaser") or ""))
    for stufe in s.bild_reihenfolge:
        bild = None
        if stufe in ("pool", "ki") and not s.bild_ki_freigabe:  # KI-Bilder nur mit eigenem Ja (L11)
            versucht.append(stufe)
            continue
        if stufe == "register" and not s.fotos_veranstalter:
            versucht.append(stufe)
            continue
        if heikel and stufe in ("archiv", "register", "stock", "pool"):
            log.info("Kein Bild (%s): %s", stufe, heikel)
            versucht.append(stufe)
            continue
        if stufe in ("quelle", "register", "stock", "ki"):  # Aufruf nach außen: Gestoppt geht nach oben, kein Ausweichen
            schalter.pruefen(ctx.store, "redaktion")
        if stufe == "archiv":
            bild = _archiv(ctx, thema, felder.get("kategorie") or "", slug)
        elif stufe == "quelle":
            bild = _quelle(quelle, quelle_bild, slug)
        elif stufe == "register":
            bild = _register(ctx, story["id"], slug)
        elif stufe == "stock":
            bild = _stock(ctx, felder.get("bild_suchbegriff") or felder.get("titel") or "", slug, thema)
        elif stufe == "pool" and thema:
            img = pool.pick(thema, slug)
            if img:
                bild = _aus_datensatz(img, lizenz.datensatz(img))
        elif stufe == "ki":
            bild = _ki(ctx, story["id"], felder.get("bild_prompt") or "", thema, slug, pool,
                       texte=(felder.get("titel") or "", felder.get("teaser") or ""))
        elif stufe == "karte":
            bild = karte(felder.get("titel") or "", kategorie_label, slug, felder.get("kategorie") or "")
        if bild is not None:
            if stufe != "karte" and not bild.felder.get("alt"):
                bild.felder["alt"] = lizenz.alt_fuer_bild(stufe, felder.get("titel") or kategorie_label)
            return bild, versucht
        versucht.append(stufe)
    return karte(felder.get("titel") or "", kategorie_label, slug, felder.get("kategorie") or ""), versucht


def speichern(ctx: Kontext, bild: Bild, stem: str, story_id: int | None) -> tuple[str, int]:
    """Bild + Vorschaubild ablegen und den Lizenz-Datensatz anlegen. (Dateiname, asset_id)"""
    ordner = ctx.settings.bilder_dir
    vorher = {n: (ordner / n).exists() for n in (f"{stem}.jpg", f"{stem}-thumb.jpg")} if ordner.exists() else {}
    name, thumb = images.save_pair(bild.image, ordner, stem)
    try:
        herkunft = "stock" if bild.image.origin in lizenz.STOCK_URL else bild.image.origin
        asset_id = lizenz.anlegen(ctx.store, datei=name, daten=bild.image.data, story_id=story_id, felder={
            "herkunft": herkunft, "rechteinhaber": bild.rechteinhaber, "lizenz": bild.lizenz, "umfang": bild.umfang,
            "attribution": bild.attribution, "ablauf": bild.ablauf, "quelle_url": bild.quelle_url, "ki": bild.ki,
            **bild.felder})
    except BaseException:
        # ohne Lizenz-Datensatz kein Bild: neu angelegte Dateien wieder weg (vorhandene gleiche Dateien bleiben)
        for n in (name, thumb):
            if not vorher.get(n) and not ctx.store.db.execute(
                    "SELECT 1 FROM drafts WHERE bild_datei = ? LIMIT 1", (name,)).fetchone():
                (ordner / n).unlink(missing_ok=True)
        raise
    return name, asset_id


def archiv_vorlage(ordner: Path) -> Path:
    """Legt eine leere archiv.json mit Beispiel an, damit die Redaktion weiß, welche Angaben Pflicht sind."""
    ordner.mkdir(parents=True, exist_ok=True)
    index = ordner / "archiv.json"
    if not index.exists():
        index.write_text(json.dumps([{
            "datei": "beispiel.jpg", "themen": ["tempelfest"], "rubriken": ["community"],
            "rechteinhaber": "Name der Fotografin", "urheber": "Name der Fotografin",
            "lizenz": "Nutzungsrecht für tamil.de, unbefristet", "lizenz_kuerzel": "nutzungsrecht",
            "umfang": "website,social", "attribution": "Foto: Name",
            "ablauf": "",
        }], ensure_ascii=False, indent=1), encoding="utf-8")
    return index
