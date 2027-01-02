"""Vom Google-News-Treffer zum Originalartikel beim Verlag (agents/verlag.py)."""

from datetime import datetime, timedelta, timezone

import pytest

from news_radar import net, sources
from news_radar.agents import verlag
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import orchestrator, repo
from news_radar.workflow.fake import FakeAnthropic

TITEL = "Tamilischer Verein in Köln gewinnt Integrationspreis"
URL = "https://www1.wdr.de/nachrichten/integrationspreis-100.html"
TEXT = ("Der Tamilische Kulturverein Köln hat am 3. Dezember den Integrationspreis der Stadt erhalten. Der Preis ist mit "
        "5000 Euro dotiert. Die Jury lobte die Hausaufgabenhilfe für 120 Kinder im Stadtteil Mülheim. Die Vorsitzende "
        "Kamala Sivakumar nahm die Urkunde im Rathaus entgegen. Der Verein besteht seit 1998 und hat 340 Mitglieder.")
# Eigener Text je Zeitung: Zwei Artikel mit demselben Wortlaut zählen seit 02.01.2027 als eine Quelle (dpa)
EIGEN_A = (" Im Foyer standen am Abend Trommler und eine kleine Tanzgruppe bereit. Viele Eltern waren direkt von der Arbeit "
           "gekommen und blieben bis spät. Eine ehemalige Schülerin erzählte, wie sie dort lesen lernte und heute selbst "
           "unterrichtet. Der Hausmeister musste zweimal Stühle nachholen, so voll war es zwischen den Säulen. Zum Abschied "
           "gab es Tee, Linsengebäck und ein Gruppenfoto auf der Treppe.")
EIGEN_B = (" Lob kam auch aus der Nachbarschaft, denn die Räume liegen neben einer Bäckerei und einem Kiosk. Wer vorbeigeht, "
           "hört oft Kinderstimmen und manchmal eine Veena. Die Jury besuchte den Unterricht vorher unangemeldet und "
           "schrieb ein langes Protokoll darüber. Ein Großvater übersetzte seinen Enkeln die Reden leise mit. Draußen "
           "regnete es, drinnen wurde trotzdem weiter gesungen und gelacht.")
ROBOTS = "User-agent: *\nDisallow: /intern/\nSitemap: https://www.wdr.de/sitemap.xml\nSitemap: https://www.wdr.de/news-sitemap.xml\n"
NEWSMAP = ("<?xml version='1.0'?><urlset><url><loc>https://www1.wdr.de/nachrichten/anderes-100.html</loc><news:news>"
           "<news:title>Stau auf der A3 bei Köln löst sich auf</news:title></news:news></url>"
           f"<url><loc>{URL}</loc><news:news><news:title><![CDATA[{TITEL}]]></news:title></news:news></url></urlset>")
RSS = ("<rss version='2.0'><channel><item><title>{titel}</title><link>{url}</link></item></channel></rss>")


@pytest.fixture
def settings(tmp_path, monkeypatch):
    for var in ("WP_URL", "NOTIFY_WEBHOOK_URL", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY", "GEMINI_API_KEY", "BILD_POOL_DIR"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path / "data"
    return s


class Netz:
    def __init__(self, seiten):
        self.seiten, self.abrufe = seiten, []

    def __call__(self, url):
        self.abrufe.append(url)
        if url not in self.seiten:
            raise net.HTTPError(404, url)
        return self.seiten[url]


def _ctx(settings, store, seiten, texte=None, client=None, suche=None):
    return orchestrator.kontext(settings, store, client=client or FakeAnthropic(), fetch_seite=Netz(seiten),
                                fetch_text=lambda u: (texte or {}).get(u, ""), suche=suche or (lambda q: []))


@pytest.mark.parametrize("a, b, gleich", [
    (TITEL, TITEL + " | WDR", True),
    (TITEL, "Ehrung: Tamilischer Verein in Köln gewinnt Integrationspreis der Stadt", True),
    (TITEL, "Tamilischer Verein in Bonn sucht neue Räume", False),
    ("Köln heute", "Köln heute", False),  # zu kurz, um eindeutig zu sein
])
def test_titel_gleich(a, b, gleich):
    assert verlag.titel_gleich(a, b) is gleich


START_RSS = '<html><head><link rel="alternate" type="application/rss+xml" href="/feed/"></head></html>'


@pytest.mark.parametrize("name, seiten, erwartet", [
    ("news_sitemap", {"https://www.wdr.de/robots.txt": ROBOTS, "https://www.wdr.de/news-sitemap.xml": NEWSMAP}, URL),
    ("sitemap_index", {"https://www.wdr.de/robots.txt": "Sitemap: https://www.wdr.de/index.xml",
                       "https://www.wdr.de/index.xml": "<sitemapindex><sitemap><loc>https://www.wdr.de/news-1.xml</loc>"
                                                       "</sitemap></sitemapindex>",
                       "https://www.wdr.de/news-1.xml": NEWSMAP}, URL),
    ("feed", {"https://www.wdr.de/": START_RSS, "https://www.wdr.de/feed/": RSS.format(titel=TITEL, url=URL)}, URL),
    ("wordpress", {"https://www.wdr.de/": "<link href='/wp-content/x.css'>",
                   "https://www.wdr.de/wp-json/wp/v2/posts?search=tamilischer+verein+in+k%C3%B6ln+gewinnt+integrationspreis"
                   "&per_page=5&_fields=link,title": '[{"link": "%s", "title": {"rendered": "%s"}}]' % (URL, TITEL)}, URL),
    ("startseite", {"https://www.wdr.de/": f'<a href="/">{TITEL}</a><a href="/anderes">Stau auf der A3 löst sich langsam auf</a>'
                                           f'<a class="t" href="{URL}#k"><span>Köln</span> <h3>{TITEL}</h3><p>Die Jury lobte.</p></a>'}, URL),
    ("startseite_nur_bild", {"https://www.wdr.de/": f'<a title="{TITEL}" href="{URL}"><img src="x.jpg"></a>'}, URL),
    ("startseite_fremd", {"https://www.wdr.de/": f'<a href="https://boese.example/x">{TITEL}</a>'}, ""),
    ("startseite_gesperrt", {"https://www.wdr.de/robots.txt": ROBOTS, "https://www.wdr.de/": f'<a href="/intern/x">{TITEL}</a>'}, ""),
    ("fremde_adresse", {"https://www.wdr.de/": START_RSS,
                        "https://www.wdr.de/feed/": RSS.format(titel=TITEL, url="https://boese.example/x")}, ""),
    ("robots_verbietet", {"https://www.wdr.de/robots.txt": "User-agent: *\nDisallow: /nachrichten/\n"
                                                           "Sitemap: https://www.wdr.de/news-sitemap.xml",
                          "https://www.wdr.de/news-sitemap.xml": NEWSMAP}, ""),
    ("nicht_da", {"https://www.wdr.de/": START_RSS, "https://www.wdr.de/feed/": RSS.format(titel="Wetter", url=URL)}, ""),
])
def test_artikel_finden(settings, name, seiten, erwartet):
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, seiten)
        assert verlag.artikel_finden(ctx, "https://www.wdr.de", TITEL) == erwartet
        assert len(ctx.fetch_seite.abrufe) <= verlag.MAX_ABRUFE


def test_ohne_robots_auskunft_kein_weiterer_abruf(settings):
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, {})
        ctx.fetch_seite = lambda url: (_ for _ in ()).throw(net.HTTPError(503, url))
        assert verlag.artikel_finden(ctx, "https://www.wdr.de", TITEL) == ""


def google(n=1, titel=TITEL, name="WDR", haus="https://www.wdr.de"):
    return sources.NewsItem(title=f"{titel} - {name}", url=f"https://news.google.com/rss/articles/k{n}",
                            summary=f"{titel} {name}", source=f"Google News DACH · {name}", verlag_url=haus,
                            published=datetime.now(timezone.utc) - timedelta(hours=1))


def test_feed_von_google_nennt_die_startseite_des_verlags():
    roh = (b'<rss version="2.0"><channel><item><title>a - WDR</title><link>https://news.google.com/rss/articles/1</link>'
           b'<source url="https://www.wdr.de">WDR</source></item></channel></rss>')
    item = sources._feed_items(roh, sources.Source(name="Google News DACH", type="rss"))[0]
    assert item.verlag_url == "https://www.wdr.de" and item.source == "Google News DACH · WDR"


SEITEN = {"https://www.wdr.de/robots.txt": ROBOTS, "https://www.wdr.de/news-sitemap.xml": NEWSMAP}


def _durchlauf(settings, items, *, zweite=True):
    """Ein Google-Treffer vom WDR; die Suche nach einer zweiten Quelle nennt den Stadtanzeiger (auch über Google)."""
    ksta = "https://www.ksta.de/koeln/preis-1"
    seiten = {**SEITEN, "https://www.ksta.de/": START_RSS,
              "https://www.ksta.de/feed/": RSS.format(titel="Integrationspreis für tamilischen Verein in Köln", url=ksta)}
    treffer = [{"titel": "Integrationspreis für tamilischen Verein in Köln - KSTA", "publisher": "KSTA",
                "url": "https://news.google.com/rss/articles/zz", "verlag_url": "https://www.ksta.de"}] if zweite else []
    client = FakeAnthropic()
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, seiten, {URL: TEXT + EIGEN_A, ksta: TEXT + EIGEN_B}, client, lambda q: treffer)
        orchestrator.scan(ctx, items)
        for _ in range(6):
            orchestrator.abarbeiten(ctx)
        story = repo.stories(store)[-1]
        return client, story, repo.dokumente(store, story["id"]), store.list_drafts(), repo.stories(store)


def test_google_treffer_wird_beitrag_mit_zwei_gelesenen_verlagen(settings):
    client, story, docs, entwuerfe, _ = _durchlauf(settings, [google()])
    assert story["status"] == "fertig" and len(entwuerfe) == 1
    assert {(d.url, d.art, d.primaer) for d in docs} >= {(URL, "volltext", False),
                                                         ("https://www.ksta.de/koeln/preis-1", "volltext", False)}
    assert entwuerfe[0]["quelle_url"] == URL and "Google" not in entwuerfe[0]["quelle_name"]


def test_ein_unbekannter_verlag_allein_reicht_dem_gate_nicht(settings):
    client, story, docs, entwuerfe, _ = _durchlauf(settings, [google()], zweite=False)
    assert docs[0].art == "volltext" and entwuerfe == [] and "text" not in client.rollen()
    # Ohne zweites Haus kann das Gate nichts bestätigen: kein einziger bezahlter Aufruf, und eine neue Quelle startet neu
    assert client.rollen() == [] and story["status"] == "verworfen"
    from news_radar.agents import nachrecherche
    assert nachrecherche.neu_startbar(story)


def test_oeffentlich_rechtlicher_sender_reicht_allein_nur_mit_schalter(settings, monkeypatch):
    assert settings.verlage_allein == []
    monkeypatch.setenv("RADAR_VERLAGE_ALLEIN", "an")
    settings.verlage_allein = load_settings().verlage_allein
    _, story, docs, entwuerfe, _ = _durchlauf(settings, [google()], zweite=False)
    assert docs[0].primaer and story["status"] == "fertig" and len(entwuerfe) == 1


@pytest.mark.parametrize("schalter, zusatz, fertig", [("", "", False), ("an", "", False), ("zeitungen", "", True),
                                                     ("zeitungen", " Die Polizei ermittelt wegen Betrug.", False)])
def test_zeitung_reicht_allein_nur_mit_schalter_und_nie_bei_heiklem(settings, monkeypatch, schalter, zusatz, fertig):
    from news_radar.agents import factcheck
    from news_radar.workflow.models import Claim, SourceDocument

    monkeypatch.setenv("RADAR_VERLAGE_ALLEIN", schalter)
    s = load_settings()
    doc = SourceDocument(doc_key="Q1", publisher="Teckbote", url="https://www.teckbote.de/a", art="volltext", titel=TITEL, text=TEXT + zusatz)
    claim = Claim(id="C1", aussage="Der Verein hat den Integrationspreis erhalten." + zusatz, art="was", kern=True, quellen=["Q1"],
                  fundstelle="hat am 3. Dezember den Integrationspreis der Stadt erhalten", sicherheit=0.9)
    story = {"titel": TITEL, "typ": "news", "kategorie": "community"}
    assert factcheck.gate(story, [doc], [claim], [], zeitungen=s.zeitungen_allein).ok is fertig
    assert not factcheck.gate(story, [doc.model_copy(update={"art": "zusammenfassung"})], [claim], [], zeitungen=s.zeitungen_allein).ok
    assert not factcheck.gate(story, [doc.model_copy(update={"url": "https://teckbote.de.boese.example/a"})], [claim], [], zeitungen=s.zeitungen_allein).ok


def test_paywall_des_verlags_wird_nicht_gelesen(settings):
    settings.alle_quellen.append(sources.Source(name="Zeitung", type="rss", url="https://www.wdr.de/rss", paywall=True))
    _, _, docs, _, _ = _durchlauf(settings, [google()], zweite=False)
    assert docs[0].art == "hinweis"


def test_derselbe_artikel_ueber_zwei_wege_wird_eine_story(settings):
    direkt = sources.NewsItem(title="Auszeichnung im Rathaus", url=URL, summary="Köln", source="Ruhr Nachrichten",
                              published=datetime.now(timezone.utc) - timedelta(hours=1))
    with Store(settings.db_path) as store:
        ctx = _ctx(settings, store, SEITEN, {URL: TEXT})
        erste = repo.story_anlegen(store, typ="news", titel=direkt.title, status="fertig")
        repo.dokument_hinzufuegen(store, erste, url=URL, titel=direkt.title, text=TEXT, art="volltext")
        orchestrator.scan(ctx, [google()])
        orchestrator.abarbeiten(ctx)
        neu = repo.stories_seit(store)[0]
    assert neu["id"] != erste and neu["status"] == "verworfen" and "derselbe Artikel" in neu["notiz"]


@pytest.mark.parametrize("namen,urls,anzahl", [
    (("WDR", "wdr.de"), ("https://www1.wdr.de/a", "https://wdr.de/b"), 1),
    (("WDR (via Google News)", "WDR"), ("https://news.google.com/rss/articles/x", "https://www1.wdr.de/a"), 1),
    (("WDR", "Ruhr Nachrichten"), ("https://www1.wdr.de/a", "https://www.ruhrnachrichten.de/b"), 2),
    (("BBC", "Guardian"), ("https://www.bbc.co.uk/a", "https://x.guardian.co.uk/b"), 2),
    (("A", "B"), ("https://news.google.com/rss/articles/x", "https://news.google.com/rss/articles/y"), 2)])
def test_derselbe_verlag_zaehlt_nur_einmal(namen, urls, anzahl):
    from news_radar.agents import factcheck
    from news_radar.workflow.models import SourceDocument

    docs = [SourceDocument(doc_key=f"Q{n}", publisher=p, url=u) for n, (p, u) in enumerate(zip(namen, urls), 1)]
    assert factcheck.verlage(docs) == anzahl


def test_kaputte_sitemap_kostet_keine_zeit():
    import time

    start = time.monotonic()
    for muell in ("<loc>" * 20000, "<loc>" + " " * 60000, "<news:title>" * 20000, "<loc><![CDATA[" * 8000):
        verlag._LOC_RE.findall(muell), verlag._TITEL_RE.findall(muell)
    assert time.monotonic() - start < 2
    assert verlag._LOC_RE.findall("<loc> <![CDATA[https://a.de/x]]> </loc><loc>\n https://a.de/y </loc>")[0] == "https://a.de/x"


def test_kurzer_titel_in_der_adresse():
    url = "https://www.teckbote.de/nachrichten/kirchheim/hinduistisches-tempelfest-in-kirchheim_arid-510419.html"
    assert verlag.adresse_passt(url, "Hinduistisches Tempelfest in Kirchheim")
    assert not verlag.adresse_passt(url, "Hinduistisches Lichterfest in Kirchheim") and not verlag.adresse_passt(url, "Tempelfest in Kirchheim")
