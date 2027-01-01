"""Der ganze Weg gegen ein echtes WordPress: RSS-Feed → Scan → Seite der Quelle → Redaktion v2 (nachgestellte
Modellantworten) → Autopilot (A1–A7, Wartezeit) → Plugin tamil-radar → öffentliche Seite. Nichts wird von Hand
geputzt: Was die Rollen an Hinweisen liefern, entscheidet, ob der Beitrag von selbst hinausgeht."""

import os
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
import requests
from wp_umgebung import PW, URL, USER

from news_radar import autopilot, publisher
from news_radar.config import Source, load_settings
from news_radar.store import Store
from news_radar.wordpress import TamilRadarClient
from news_radar.workflow import orchestrator
from news_radar.workflow.fake import FakeAnthropic, block

SEITE = "https://nachrichten-hamm.example.org/kultur/tanzschule"
FEED = "https://nachrichten-hamm.example.org/feed"
KONF = autopilot.Konfig(an=True)
ARTIKEL = """<html lang="de"><head><title>Tamilische Tanzschule in Hamm eröffnet</title></head><body><article>
<h1>Tamilische Tanzschule in Hamm eröffnet neue Räume</h1>
<p>Nach zwei Jahren Suche hat die tamilische Tanzschule Natya in Hamm eigene Räume bezogen. Am Montag übergab der
Vermieter die Schlüssel für das Gebäude an der Werler Straße.</p>
<p>In der Schule lernen derzeit 85 Kinder und Jugendliche den klassischen Tanz Bharatanatyam. Bisher fand der Unterricht
in wechselnden Gemeindesälen statt.</p>
<p>Leiterin Priya Nathan kündigte an, dass es künftig auch Kurse für Erwachsene geben soll. Die Kurse beginnen im
Frühjahr.</p>
<p>Finanziert wurde der Umbau mit 40.000 Euro aus Spenden. Die Stadt Hamm stellte Stühle und Spiegel bereit.</p>
</article></body></html>"""
CLAIMS = [
    ("was", "Die tamilische Tanzschule Natya in Hamm hat nach zwei Jahren Suche eigene Räume bezogen.", True,
     "Nach zwei Jahren Suche hat die tamilische Tanzschule Natya in Hamm eigene Räume bezogen."),
    ("wo", "Das Gebäude der Tanzschule liegt an der Werler Straße in Hamm.", True,
     "die Schlüssel für das Gebäude an der Werler Straße."),
    ("zahl", "In der Schule lernen 85 Kinder und Jugendliche den klassischen Tanz Bharatanatyam.", False,
     "In der Schule lernen derzeit 85 Kinder und Jugendliche den klassischen Tanz Bharatanatyam."),
    ("wer", "Leiterin Priya Nathan plant künftig auch Kurse für Erwachsene.", False,
     "Leiterin Priya Nathan kündigte an, dass es künftig auch Kurse für Erwachsene geben soll."),
    ("zahl", "Der Umbau wurde mit 40.000 Euro aus Spenden finanziert.", False,
     "Finanziert wurde der Umbau mit 40.000 Euro aus Spenden."),
]
TEXT = {
    "titel": "Hamm: Tanzschule Natya zieht in eigene Räume",
    "teaser": "85 Kinder und Jugendliche lernen in Hamm den Tanz Bharatanatyam – jetzt in eigenen Räumen.",
    "inhalt_html": "<p>Die tamilische Tanzschule Natya in Hamm hat ein festes Zuhause: Zwei Jahre dauerte die Suche, nun "
                   "liegen die Räume an der Werler Straße.</p>\n<p>85 Kinder und Jugendliche üben dort den klassischen "
                   "Tanz Bharatanatyam. Das wird sicher eine wunderbare Zeit für alle.</p>\n<p>Auch Erwachsene sollen "
                   "bald tanzen können: Leiterin Priya Nathan plant Kurse für sie. Den Umbau haben Spenden in Höhe von "
                   "40.000 € getragen.</p>\n<p class=\"quelle\">Quelle: Nachrichten Hamm</p>",
}


def _recherche(user, system, req):
    q = block(user, "dokumente")[0]["doc_key"]
    return {"claims": [{"id": f"C{n}", "aussage": a, "art": art, "kern": kern, "quellen": [q], "fundstelle": f,
                        "sicherheit": 0.9, "support": "offen"} for n, (art, a, kern, f) in enumerate(CLAIMS, 1)],
            "widersprueche": [], "fehlende_angaben": []}


def _text(user, system, req):
    from news_radar.workflow.fake import text

    return {**text(user, system, req), **TEXT, "kategorie": "community", "ort": "Hamm", "dach_bezug": True,
            "schlagworte": ["Tanz", "Hamm"], "meta_beschreibung": TEXT["teaser"],
            "belege": [{"absatz": n, "claim_ids": ids} for n, ids in ((1, ["C1", "C2"]), (2, ["C3"]), (3, ["C4", "C5"]))]}


def _faktencheck(user, system, req):
    from news_radar.agents.pruefer import saetze_des_entwurfs

    return {"saetze": [{"nr": n, "satz": s, "claim_ids": ["C1"], "fundstelle": "", "kern": False,
                        "urteil": "kein_fakt" if "wunderbare" in s else "gedeckt"}
                       for n, s in enumerate(saetze_des_entwurfs({"inhalt_html": block(user, "entwurf")["inhalt_html"]}), 1)]}


def _pruefer(user, system, req):
    return {"gesamt": "geprüft", "heikel": "nein", "heikel_grund": "",
            "saetze": [{"nr": s["nr"], "satz": s["satz"], "urteil": "gedeckt", "claim_ids": ["C1"],
                        "fundstelle": "", "kern": False} for s in block(user, "saetze")]}


LEKTORAT = {"hinweise": [
    {"art": "stil", "stelle": "Das wird sicher eine wunderbare Zeit für alle.", "vorschlag": "Floskel streichen",
     "aktion": "streichen", "ersatz": ""},
    {"art": "sprache", "stelle": "40.000 €", "vorschlag": "ausschreiben", "aktion": "ersetzen", "ersatz": "40.000 Euro"},
    {"art": "fakten", "stelle": "Zwei Jahre dauerte die Suche", "vorschlag": "Beleg?", "aktion": "hinweis", "ersatz": ""}]}


@pytest.fixture
def netz(monkeypatch):
    """Nur die zwei Adressen der erfundenen Quelle; WordPress läuft über die eigene Session des Clients."""
    pub = format_datetime(datetime.now(timezone.utc) - timedelta(hours=1))
    feed = (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Nachrichten Hamm</title><item>'
            f"<title>Tamilische Tanzschule in Hamm eröffnet neue Räume</title><link>{SEITE}</link>"
            f"<description>Die tamilische Tanzschule Natya hat eigene Räume in Hamm.</description>"
            f"<pubDate>{pub}</pubDate></item></channel></rss>")
    echt = requests.get

    def get(url, **kw):
        inhalt = {FEED: (feed, "application/rss+xml"), SEITE: (ARTIKEL, "text/html; charset=utf-8")}.get(url)
        if inhalt is None:
            if url.startswith(URL):
                return echt(url, **kw)
            raise requests.ConnectionError(f"kein Netz im Test: {url}")
        daten = inhalt[0].encode()
        return SimpleNamespace(status_code=200, headers={"Content-Type": inhalt[1]}, encoding="utf-8", url=url, ok=True,
                               content=daten, iter_content=lambda chunk_size=65536: [daten], close=lambda: None,
                               raise_for_status=lambda: None)

    monkeypatch.setattr(requests, "get", get)


def test_vom_feed_bis_zur_oeffentlichen_seite(wp, netz, tmp_path):
    s = replace(load_settings(), data_dir=tmp_path / "data", wp_url=URL, wp_user=USER, wp_app_password=PW,
                wp_post_status="publish", notify_webhook="", unsplash_key="", pexels_key="", gemini_key="",
                recherche_google_news=False, sources=[Source(name="Nachrichten Hamm", type="rss", url=FEED, min_score=0)])
    fake = FakeAnthropic({"recherche": _recherche, "text": _text, "faktencheck": _faktencheck, "pruefer": _pruefer,
                          "lektorat": LEKTORAT})
    mittag = datetime.now(ZoneInfo("Europe/Berlin")).replace(hour=12, minute=0, second=0, microsecond=0)
    with Store(s.db_path) as store:
        autopilot.lauf(store, s, KONF, jetzt=mittag - timedelta(hours=1))  # Startmarke
        ctx = orchestrator.kontext(s, store, client=fake)
        assert orchestrator.scan(ctx)["storys"] == 1
        orchestrator.abarbeiten(ctx)
        d = store.list_drafts("neu")[0]
        assert "wunderbare" not in d["inhalt_html"] and "40.000 Euro" in d["inhalt_html"]
        autopilot.lauf(store, s, KONF, jetzt=mittag)
        z = autopilot.eintrag(store, d["id"])
        assert z["zustand"] == "vorgemerkt", (z["gruende"], d["hinweise"])
        for minute in range(3, 31, 3):
            autopilot.lauf(store, s, KONF, jetzt=mittag + timedelta(minutes=minute))
        assert store.get_draft(d["id"])["status"] == "freigegeben"
        publisher.publish_approved(s, store)
        d = store.get_draft(d["id"])
        assert d["status"] == "veroeffentlicht" and d["wp_link"].startswith(URL), d.get("fehler")
        try:
            seite = requests.get(d["wp_link"], timeout=30)
            assert seite.status_code == 200 and "festes Zuhause" in seite.text and "Nachrichten Hamm" in seite.text
            assert "application/ld+json" in seite.text
            client = TamilRadarClient(URL, USER, PW)
            post = client.get(d["uid"])
            assert post["featured_media"] > 0 and post["categories"] == ["community"] and post["meta"]["ort"] == "Hamm"
            # zweiter Lauf: nichts doppelt, keine neue Story
            assert publisher.publish_approved(s, store) == []
            assert orchestrator.scan(ctx).get("storys", 0) == 0
        finally:
            auth = (os.environ.get("WP_ADMIN_USER") or "admin", os.environ.get("WP_ADMIN_APP_PASSWORD") or "")
            if auth[1]:
                requests.delete(f"{URL}/wp-json/wp/v2/posts/{d['wp_post_id']}", params={"force": "true"}, auth=auth, timeout=30)
