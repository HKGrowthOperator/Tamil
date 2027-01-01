"""Vorschlag neuer Quellen: Seiten, die nur über Nachrichtensuchen kommen und mehrfach Beiträge brachten."""
from datetime import datetime, timedelta, timezone

from news_radar.quellenvorschlag import vorschlaege
from news_radar.store import Store
from news_radar.workflow import repo
from test_nachrecherche import settings  # noqa: F401


def _story(store, n, *, url, verlag="", beitrag=False, status="neu", verlag_url=""):
    sid = repo.story_anlegen(store, typ="news", titel=f"Story {n}")
    repo.dokument_hinzufuegen(store, sid, url=url, publisher=verlag, verlag_url=verlag_url)
    if beitrag:
        store.insert_draft({"uid": f"u{n}", "typ": "news", "titel": f"Beitrag {n}", "story_id": sid, "quelle_url": url})
        store._write("UPDATE drafts SET status = ? WHERE uid = ?", (status, f"u{n}"))
    return sid


def test_ergiebige_seiten_zuerst_bekannte_und_dienste_nie(settings):
    bekannt = next(q.url for q in settings.alle_quellen if q.type == "rss" and "google" not in q.url)
    with Store(settings.db_path) as store:
        for n in range(3):
            _story(store, n, url=f"https://www.hellwegeranzeiger.de/hamm/{n}", verlag="Hellweger Anzeiger", beitrag=True)
        for n in range(10, 12):
            _story(store, n, url=f"https://news.google.com/rss/articles/{n}", verlag="bielertagblatt.ch", beitrag=True,
                   verlag_url="https://www.bielertagblatt.ch")
        for n in range(20, 25):
            _story(store, n, url=f"https://oft-ohne-beitrag.de/{n}")
        for n in range(30, 33):
            _story(store, n, url=f"https://einmal{n}.de/x", beitrag=True)
            _story(store, n + 10, url=f"{bekannt.split('/feed')[0].rstrip('/')}/artikel-{n}", beitrag=True)
            _story(store, n + 20, url=f"https://www.facebook.com/p/{n}", beitrag=True)
            _story(store, n + 30, url=f"https://abgelehnt.de/{n}", beitrag=True, status="abgelehnt")
        out = vorschlaege(store, settings)
        assert [(v["host"], v["storys"], v["beitraege"]) for v in out] == [
            ("hellwegeranzeiger.de", 3, 3), ("bielertagblatt.ch", 2, 2), ("oft-ohne-beitrag.de", 5, 0)]
        assert out[0]["verlag"] == "Hellweger Anzeiger"
        assert vorschlaege(store, settings, now=datetime.now(timezone.utc) + timedelta(days=61)) == []


def test_cockpit_zeigt_die_vorschlaege(settings):
    from news_radar.web import create_app
    from test_web_redaktion import login

    settings.web_user, settings.web_password, settings.web_secret = "luis", "geheim", "s3cret"
    client = create_app(settings, testing=True).test_client()
    login(client)
    assert "Lohnt sich als eigene Quelle" not in client.get("/quellen").get_data(as_text=True)
    with Store(settings.db_path) as store:
        for n in range(2):
            _story(store, n, url=f"https://www.hellwegeranzeiger.de/{n}", verlag="<b>Hellweger", beitrag=True)
    seite = client.get("/quellen").get_data(as_text=True)
    assert "Lohnt sich als eigene Quelle" in seite and "&lt;b&gt;Hellweger" in seite
