"""Maschinenwege ändern nur wartende Entwürfe: Wird ein Entwurf zwischen Lesen und Schreiben freigegeben, bleiben
Inhalt und Bild, und es wird keine Datei gelöscht (sonst überträgt der Timer etwas, das niemand gesehen hat)."""

import json

from news_radar import agent
from news_radar.images import FeaturedImage, branded_card
from news_radar.store import OPEN_STATES, Store

from test_agent import _fertig, _row, settings  # noqa: F401 – Fixture


def test_update_draft_nur_wartend(settings):  # noqa: F811
    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("u1", "Tempelfest Hamm"))
        assert store.update_draft(did, titel="Neu", nur_status=OPEN_STATES) == 1
        store.set_status(did, "freigeben")
        assert store.update_draft(did, titel="Ungesehen", nur_status=OPEN_STATES) == 0
        assert store.get_draft(did)["titel"] == "Neu"


def test_kino_fakten_nicht_nach_der_freigabe(settings):  # noqa: F811
    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("kino:1", "Jailer 2", typ="kino_termine", fingerprint="a"))
        echt = store.draft_by_uid

        def lesen_dann_freigeben(uid):  # zwischen Lesen und Schreiben gibt jemand frei
            row = echt(uid)
            store.set_status(did, "freigeben")
            return row

        store.draft_by_uid = lesen_dann_freigeben
        assert store.update_kino_facts("kino:1", {"kinos": ["neu"]}, "b", "Neue Spielorte") is False
        store.draft_by_uid = echt
        d = store.get_draft(did)
        assert d["fingerprint"] == "a" and d["status"] == "freigegeben"


def test_agent_import_freigabe_zwischen_lesen_und_schreiben(settings, tmp_path, monkeypatch):  # noqa: F811
    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("u1", "Tempelfest Hamm", bild_datei="alt.jpg"))
        settings.bilder_dir.mkdir(parents=True, exist_ok=True)
        (settings.bilder_dir / "alt.jpg").write_bytes(b"x")

        def bild_und_freigabe(settings, **kw):  # der Bildabruf dauert; währenddessen gibt jemand frei
            store.set_status(did, "freigeben", von="luis")
            karte = branded_card("Neu", "Community", kw["slug"], "community")
            return FeaturedImage(karte.data, karte.filename, karte.mime, karte.credit, "karte")

        monkeypatch.setattr(agent, "beitragsbild", bild_und_freigabe)
        datei = tmp_path / "ergebnis.json"
        datei.write_text(json.dumps({"ergebnisse": [_fertig(did, "Ungesehener Titel")]}), encoding="utf-8")
        stats = agent.import_results(store, settings, datei)
        d = store.get_draft(did)
        assert stats["uebernommen"] == 0 and stats["fehler"], stats
        assert d["titel"] == "Tempelfest Hamm" and d["bild_datei"] == "alt.jpg" and d["status"] == "freigegeben"
        assert sorted(p.name for p in settings.bilder_dir.iterdir()) == ["alt.jpg"]


# ---- Orchestrator: entwurf_anlegen -------------------------------------------------------------------

def _orchestrator_story(store, settings):
    from news_radar.agents import Kontext
    from news_radar.workflow import repo

    sid = repo.story_anlegen(store, typ="news", titel="Thaipusam in Zürich")
    repo.dokument_hinzufuegen(store, sid, url="https://www.example.org/a", publisher="ex", text="Prozession")
    ctx = Kontext(settings, store, fetch_text=lambda u: "")
    felder = {"titel": "Thaipusam in Zürich", "teaser": "T", "inhalt_html": "<p>Erste</p>", "kategorie": "community"}
    return ctx, sid, felder


def _bildstand(store, settings, did):
    import hashlib

    from news_radar.workflow import repo

    d = store.get_draft(did)
    return (d["bild_datei"], d["inhalt_html"], d["status"],
            hashlib.sha256((settings.bilder_dir / d["bild_datei"]).read_bytes()).hexdigest(),
            repo.asset_fuer_datei(store, d["bild_datei"])["id"])


def test_orchestrator_wiederlauf_bei_freigegebenem_entwurf(settings):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        store.set_status(did, "freigeben", von="luis")
        vorher = _bildstand(store, settings, did)
        dateien = sorted(p.name for p in settings.bilder_dir.iterdir())
        assets = store.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        felder2 = {**felder, "inhalt_html": "<p>Zweite</p>", "kategorie": "kultur", "bild_thema": "konzert"}
        assert orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder2, {}, typ="artikel", hinweise=[]) is None
        assert _bildstand(store, settings, did) == vorher
        assert sorted(p.name for p in settings.bilder_dir.iterdir()) == dateien
        assert store.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == assets
        assert repo.story(store, sid)["status"] == "verworfen"


def test_orchestrator_freigabe_zwischen_lesen_und_schreiben(settings, monkeypatch):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        datei, inhalt, _, inhalt_sha, asset = _bildstand(store, settings, did)
        dateien = sorted(p.name for p in settings.bilder_dir.iterdir())

        def freigeben_waehrenddessen(existing):  # gelesen als „wartet“, dann gibt jemand frei
            store.set_status(did, "freigeben", von="luis")
            return False

        monkeypatch.setattr(orchestrator, "von_mensch_bearbeitet", freigeben_waehrenddessen)
        felder2 = {**felder, "inhalt_html": "<p>Zweite</p>", "kategorie": "kultur"}
        assert orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder2, {}, typ="artikel", hinweise=[]) is None
        assert _bildstand(store, settings, did) == (datei, inhalt, "freigegeben", inhalt_sha, asset)
        assert sorted(p.name for p in settings.bilder_dir.iterdir()) == dateien
        assert store.db.execute("SELECT COUNT(*) FROM assets WHERE draft_id IS NULL").fetchone()[0] == 0
        assert repo.story(store, sid)["status"] == "verworfen"


def test_orchestrator_menschlich_bearbeitet_laesst_kein_neues_bild_zurueck(settings):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        store.update_draft(did, von="luis", titel="Von Hand verbessert")
        vorher = _bildstand(store, settings, did)
        dateien = sorted(p.name for p in settings.bilder_dir.iterdir())
        felder2 = {**felder, "inhalt_html": "<p>Zweite</p>", "kategorie": "kultur"}
        assert orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder2, {}, typ="artikel", hinweise=[]) == did
        assert _bildstand(store, settings, did) == vorher
        assert sorted(p.name for p in settings.bilder_dir.iterdir()) == dateien
        assert store.db.execute("SELECT COUNT(*) FROM assets WHERE draft_id IS NULL").fetchone()[0] == 0



def test_agent_import_eindeutiger_name_und_conflict_nur_fuer_den_eintrag(settings, tmp_path, monkeypatch):  # noqa: F811
    from news_radar.store import ConflictError

    with Store(settings.db_path) as store:
        a = store.insert_draft(_row("u1", "Tempelfest Hamm"))
        b = store.insert_draft(_row("u2", "Tempelfest Hamm"))
        echt = store.set_status

        def set_status(draft_id, aktion, **kw):
            if draft_id == a and aktion == "bearbeiten":
                raise ConflictError("Zustand hat sich geändert")
            return echt(draft_id, aktion, **kw)

        monkeypatch.setattr(store, "set_status", set_status)
        datei = tmp_path / "ergebnis.json"
        datei.write_text(json.dumps({"ergebnisse": [_fertig(a, "Gleicher Titel"), _fertig(b, "Gleicher Titel")]}),
                         encoding="utf-8")
        stats = agent.import_results(store, settings, datei)
        assert stats["uebernommen"] == 1 and len(stats["fehler"]) == 1 and str(a) in stats["fehler"][0]
        da, db_ = store.get_draft(a)["bild_datei"], store.get_draft(b)["bild_datei"]
        assert da != db_ and f"-e{a}-" in da and f"-e{b}-" in db_
        assert store.get_draft(b)["status"] == "bearbeitet"


def test_kino_update_ignoriert_wird_protokolliert(settings, monkeypatch):  # noqa: F811
    from news_radar import pipeline

    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("kino:1", "Jailer 2", typ="kino_termine", fingerprint="a",
                                      fakten={"kinos": [{"kino": "A"}]}))
        echt = store.update_kino_facts

        def freigeben_dann_update(*args, **kw):  # Freigabe zwischen Lesen und bedingtem Update
            store.set_status(did, "freigeben")
            return echt(*args, **kw)

        monkeypatch.setattr(store, "update_kino_facts", freigeben_dann_update)

        class Item:
            uid, fingerprint, facts, kind = "kino:1", "b", {"kinos": [{"kino": "B"}]}, "kino"

        pipeline.refresh_kino([Item()], store, {"kino:1"})
        assert any(e.get("id") == did for e in store.iter_log(event="kino_update_ignoriert"))
        assert store.get_draft(did)["fingerprint"] == "a"



def test_orchestrator_ausnahme_zwischen_speichern_und_binden(settings, monkeypatch):  # noqa: F811
    import pytest

    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        store.set_status(did, "freigeben", von="luis")
        vorher = _bildstand(store, settings, did)
        dateien = sorted(p.name for p in settings.bilder_dir.iterdir())

        def kaputt(*a, **k):
            raise RuntimeError("DB belegt")

        monkeypatch.setattr(store, "insert_draft", kaputt)
        with pytest.raises(RuntimeError):
            orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), {**felder, "inhalt_html": "<p>3</p>"}, {},
                                         typ="artikel", hinweise=[])
        assert _bildstand(store, settings, did) == vorher
        assert sorted(p.name for p in settings.bilder_dir.iterdir()) == dateien
        assert store.db.execute("SELECT COUNT(*) FROM assets WHERE draft_id IS NULL").fetchone()[0] == 0


def test_asset_fuer_datei_bevorzugt_gebundene(settings):  # noqa: F811
    from news_radar.workflow import repo

    with Store(settings.db_path) as store:
        gebunden = repo.asset_anlegen(store, datei="x.jpg", herkunft="karte", draft_id=7)
        repo.asset_anlegen(store, datei="x.jpg", herkunft="ki")  # verwaist, aber neuer
        assert repo.asset_fuer_datei(store, "x.jpg")["id"] == gebunden



def test_save_pair_schreibt_gleiche_datei_nicht_neu(tmp_path):
    from news_radar import images

    bild = branded_card("Titel", "Community", "x", "community")
    name, thumb = images.save_pair(bild, tmp_path, "datei")
    vorher = {n: ((tmp_path / n).stat().st_ino, (tmp_path / n).stat().st_mtime_ns) for n in (name, thumb)}
    assert images.save_pair(bild, tmp_path, "datei") == (name, thumb)
    assert {n: ((tmp_path / n).stat().st_ino, (tmp_path / n).stat().st_mtime_ns) for n in (name, thumb)} == vorher
    anders = branded_card("Anderer Titel", "Kultur", "x", "kultur")
    images.save_pair(anders, tmp_path, "datei")
    assert (tmp_path / name).read_bytes() == anders.data
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([name, thumb])  # keine Temp-Dateien übrig



def test_orchestrator_zwei_entwuerfe_einer_story_teilen_keine_datei(settings):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        a = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {"uid": "u-a"}, typ="artikel", hinweise=[])
        b = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {"uid": "u-b"}, typ="artikel", hinweise=[])
        assert a != b and store.get_draft(a)["bild_datei"] != store.get_draft(b)["bild_datei"]



def test_fassung_entwurf_neu_zeigt_auf_keine_geloeschte_datei(settings):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        store.update_draft(did, von="luis", titel="Von Hand")
        orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), {**felder, "kategorie": "kultur"}, {}, typ="artikel",
                                     hinweise=[])
        neu = [f for f in repo.fassungen(store, story_id=sid) if f["rolle"] == "entwurf_neu"]
        inhalt = neu[-1]["inhalt"]
        inhalt = json.loads(inhalt) if isinstance(inhalt, str) else inhalt
        assert neu and inhalt.get("bild_datei", "") == ""



def test_agent_import_name_mit_inhalts_hash(settings, tmp_path):  # noqa: F811
    import hashlib

    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("u1", "Tempelfest Hamm"))
        datei = tmp_path / "ergebnis.json"
        datei.write_text(json.dumps({"ergebnisse": [_fertig(did, "Tempelfest")]}), encoding="utf-8")
        assert agent.import_results(store, settings, datei)["uebernommen"] == 1
        name = store.get_draft(did)["bild_datei"]
        kurz = hashlib.sha256((settings.bilder_dir / name).read_bytes()).hexdigest()[:8]
        assert f"-e{did}-" in name and name.endswith(f"-{kurz}.jpg")



def test_orchestrator_ausnahme_nach_festschreiben_laesst_lizenz_beim_entwurf(settings, monkeypatch):  # noqa: F811
    import pytest

    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)

        def gesperrt(*a, **k):  # Entwurf ist schon festgeschrieben, nur das Binden scheitert
            raise RuntimeError("database is locked")

        monkeypatch.setattr(repo, "asset_draft_setzen", gesperrt)
        with pytest.raises(RuntimeError):
            orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        d = store.list_drafts("neu")[0]
        asset = repo.asset_fuer_datei(store, d["bild_datei"])
        assert asset is not None and asset["herkunft"] == "karte"
        assert (settings.bilder_dir / d["bild_datei"]).is_file()


def test_orchestrator_aufraeumen_ersetzt_die_ausnahme_nicht(settings, monkeypatch):  # noqa: F811
    import pytest

    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)

        def abbruch(*a, **k):
            raise SystemExit(3)

        def kaputt(*a, **k):
            raise OSError("Aufräumen geht nicht")

        monkeypatch.setattr(store, "insert_draft", abbruch)
        monkeypatch.setattr(orchestrator, "_alte_datei_aufraeumen", kaputt)
        with pytest.raises(SystemExit):
            orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])



def test_schreiben_zwei_threads_gleichzeitig(tmp_path):
    import threading

    from news_radar import images

    daten, fehler = b"x" * 2_000_000, []

    def lauf(pfad, schranke):
        schranke.wait()
        try:
            images._schreiben(pfad, daten)
        except Exception as exc:  # noqa: BLE001
            fehler.append(type(exc).__name__)

    for i in range(60):
        pfad, schranke = tmp_path / f"b{i}.jpg", threading.Barrier(2)
        laeufe = [threading.Thread(target=lauf, args=(pfad, schranke)) for _ in range(2)]
        [t.start() for t in laeufe]
        [t.join() for t in laeufe]
        assert pfad.read_bytes() == daten
    assert fehler == []
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(f"b{i}.jpg" for i in range(60))


def test_save_pair_anderer_inhalt_neue_inode(tmp_path):
    from news_radar import images

    name, _ = images.save_pair(branded_card("Titel", "Community", "x", "community"), tmp_path, "datei")
    inode = (tmp_path / name).stat().st_ino
    images.save_pair(branded_card("Anderer Titel", "Kultur", "x", "kultur"), tmp_path, "datei")
    assert (tmp_path / name).stat().st_ino != inode  # ersetzt, nicht in place überschrieben


def test_save_pair_dateien_fuer_andere_nutzer_lesbar(tmp_path):
    """Schreibt ein Befehl im Container als root, liest Cockpit und Publisher als Nutzer radar: 0644, nie 0600."""
    from news_radar import images

    name, thumb = images.save_pair(branded_card("Titel", "Community", "x", "community"), tmp_path, "datei")
    for n in (name, thumb):
        assert (tmp_path / n).stat().st_mode & 0o777 == 0o644



def test_agent_import_ueberschreibt_kein_bild_aus_dem_cockpit(settings, tmp_path, monkeypatch):  # noqa: F811
    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("u1", "Tempelfest Hamm", bild_datei="alt.jpg"))
        settings.bilder_dir.mkdir(parents=True, exist_ok=True)
        for n in ("alt.jpg", "cockpit.jpg"):
            (settings.bilder_dir / n).write_bytes(b"x")

        def bild_waehrend_cockpit(settings, **kw):  # während des Bildabrufs ersetzt ein Mensch das Bild
            store.update_draft(did, bild_datei="cockpit.jpg", bild_origin="upload")
            karte = branded_card("Neu", "Community", kw["slug"], "community")
            return FeaturedImage(karte.data, karte.filename, karte.mime, karte.credit, "karte")

        monkeypatch.setattr(agent, "beitragsbild", bild_waehrend_cockpit)
        datei = tmp_path / "ergebnis.json"
        datei.write_text(json.dumps({"ergebnisse": [_fertig(did, "Ungesehener Titel")]}), encoding="utf-8")
        stats = agent.import_results(store, settings, datei)
        d = store.get_draft(did)
        assert stats["uebernommen"] == 0 and d["bild_datei"] == "cockpit.jpg" and d["titel"] == "Tempelfest Hamm"
        assert sorted(p.name for p in settings.bilder_dir.iterdir()) == ["alt.jpg", "cockpit.jpg"]


def test_orchestrator_ueberschreibt_kein_bild_aus_dem_cockpit(settings, monkeypatch):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        (settings.bilder_dir / "cockpit.jpg").write_bytes(b"x")

        def cockpit_bild_dazwischen(existing):
            store.update_draft(did, bild_datei="cockpit.jpg", bild_origin="upload")
            return False

        monkeypatch.setattr(orchestrator, "von_mensch_bearbeitet", cockpit_bild_dazwischen)
        felder2 = {**felder, "inhalt_html": "<p>Zweite</p>", "kategorie": "kultur"}
        assert orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder2, {}, typ="artikel", hinweise=[]) is None
        d = store.get_draft(did)
        assert d["bild_datei"] == "cockpit.jpg" and d["inhalt_html"] == "<p>Erste</p>"



def test_media_speichern_raeumt_bei_fehler_auf(settings, monkeypatch):  # noqa: F811
    import pytest

    from news_radar.agents import Kontext, media
    from news_radar.workflow import repo

    def kaputt(*a, **k):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(repo, "asset_anlegen", kaputt)
    with Store(settings.db_path) as store:
        karte = branded_card("Titel", "Community", "x", "community")
        bild = media.Bild(karte, "Tamil.de", "eigene Grafik", attribution=karte.credit)
        with pytest.raises(RuntimeError):
            media.speichern(Kontext(settings, store), bild, "stem-x", None)
    assert not settings.bilder_dir.exists() or list(settings.bilder_dir.iterdir()) == []



def _loeschen_vor_dem_schreiben(store, settings, methode, monkeypatch):
    """Ein anderer Lauf räumt die (gleich benannte) Datei auf, nachdem save_pair sie als vorhanden übersprungen hat."""
    echt = getattr(store, methode)

    def schreiben(*args, **kw):
        daten = args[0] if methode == "insert_draft" else kw
        (settings.bilder_dir / daten["bild_datei"]).unlink(missing_ok=True)
        return echt(*args, **kw)

    monkeypatch.setattr(store, methode, schreiben)


def test_orchestrator_datei_nach_dem_schreiben_vorhanden(settings, monkeypatch):  # noqa: F811
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        ctx, sid, felder = _orchestrator_story(store, settings)
        _loeschen_vor_dem_schreiben(store, settings, "insert_draft", monkeypatch)
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="artikel", hinweise=[])
        assert (settings.bilder_dir / store.get_draft(did)["bild_datei"]).is_file()


def test_agent_import_datei_nach_dem_schreiben_vorhanden(settings, tmp_path, monkeypatch):  # noqa: F811
    with Store(settings.db_path) as store:
        did = store.insert_draft(_row("u1", "Tempelfest Hamm"))
        _loeschen_vor_dem_schreiben(store, settings, "update_draft", monkeypatch)
        datei = tmp_path / "ergebnis.json"
        datei.write_text(json.dumps({"ergebnisse": [_fertig(did, "Tempelfest")]}), encoding="utf-8")
        assert agent.import_results(store, settings, datei)["uebernommen"] == 1
        assert (settings.bilder_dir / store.get_draft(did)["bild_datei"]).is_file()



def test_agent_import_fehlerpfad_loescht_keine_datei_eines_anderen_entwurfs(settings, tmp_path, monkeypatch):  # noqa: F811
    """Scheitert das Übernehmen (inzwischen freigegeben), darf die neue Datei nicht weg, wenn ein Entwurf auf sie zeigt."""
    with Store(settings.db_path) as store:
        a = store.insert_draft(_row("u1", "Tempelfest Hamm"))
        b = store.insert_draft(_row("u2", "Anderer Entwurf"))
        echt = agent.save_pair

        def speichern_und_dazwischen(image, folder, stem):
            name, thumb = echt(image, folder, stem)
            store.update_draft(b, bild_datei=name)  # ein anderer Entwurf zeigt auf dieselbe Datei
            store.set_status(a, "freigeben", von="luis")  # und A wird freigegeben
            return name, thumb

        monkeypatch.setattr(agent, "save_pair", speichern_und_dazwischen)
        datei = tmp_path / "ergebnis.json"
        datei.write_text(json.dumps({"ergebnisse": [_fertig(a, "Ungesehen")]}), encoding="utf-8")
        assert agent.import_results(store, settings, datei)["uebernommen"] == 0
        assert (settings.bilder_dir / store.get_draft(b)["bild_datei"]).is_file()


def test_orchestrator_wiederlauf_uebernimmt_neu_gepruefte_termin_angaben(settings):  # noqa: F811
    """Ein offener Termin-Entwurf wird neu geschrieben: Ende, Veranstalter, Eintritt und Land aus der neuen Prüfung
    landen in `fakten`. Hat ein Mensch den Entwurf bearbeitet, wird kein vorhandener Wert überschrieben."""
    from news_radar.agents import Kontext
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        sid = repo.story_anlegen(store, typ="event", titel="Pongal in Bern")
        repo.dokument_hinzufuegen(store, sid, url="https://www.example.org/pongal", publisher="ex",
                                  text="Pongal-Fest am 14. November 2027 in der Festhalle Bern, bis 15. November. "
                                       "Veranstalter ist der Tamil Kulturverein Bern. Eintritt 20 CHF, Kinder frei.")
        ctx = Kontext(settings, store, fetch_text=lambda u: "")
        felder = {"titel": "Pongal in Bern", "teaser": "T", "inhalt_html": "<p>Fest</p>", "kategorie": "events",
                  "event_datum": "2027-11-14T18:00", "event_ort": "Festhalle, Bern", "ort": "Bern"}
        payload = {"fakten": {"event_datum": "2027-11-14", "event_ort": "Festhalle Bern"}}
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, payload, typ="event", hinweise=[])
        assert "event_veranstalter" not in store.get_draft(did)["fakten"]

        felder2 = {**felder, "event_veranstalter": "Kulturverein Bern", "event_preis": "20 CHF",
                   "event_land": "CH"}
        assert orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder2, payload, typ="event",
                                            hinweise=[]) == did
        fakten = store.get_draft(did)["fakten"]
        assert (fakten["event_veranstalter"], fakten["event_preis"], fakten["event_land"]) == \
            ("Kulturverein Bern", "20 CHF", "CH")
        assert fakten["event_datum"] == "2027-11-14"  # Daten der Quelle bleiben

        store.update_draft(did, von="luis", titel="Von Hand")
        felder3 = {**felder2, "event_veranstalter": "Tamil Kulturverein Bern", "event_preis": "20 CHF, Kinder frei",
                   "event_ende": "2027-11-15"}
        assert orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder3, payload, typ="event",
                                            hinweise=[]) == did
        d = store.get_draft(did)
    assert d["titel"] == "Von Hand"
    assert (d["fakten"]["event_veranstalter"], d["fakten"]["event_preis"]) == ("Kulturverein Bern", "20 CHF")
    assert d["fakten"]["event_ende"] == "2027-11-15"  # nur Leeres wird ergänzt
    # wer freigibt, sieht die ergänzten Angaben im Hinweis
    assert "Termin-Angaben ergänzt: Ende – bitte vor der Freigabe prüfen" in d["hinweise"], d["hinweise"]
    assert any(h.startswith("Neue Radar-Fassung") for h in d["hinweise"])


def test_termin_ergaenzung_nur_auf_dem_gelesenen_stand(settings, monkeypatch):  # noqa: F811
    """Ändert jemand den bearbeiteten Entwurf zwischen Lesen und Schreiben, ergänzt der Radar keine Termin-Angaben."""
    from news_radar.agents import Kontext
    from news_radar.workflow import orchestrator, repo

    with Store(settings.db_path) as store:
        sid = repo.story_anlegen(store, typ="event", titel="Pongal in Bern")
        repo.dokument_hinzufuegen(store, sid, url="https://www.example.org/pongal", publisher="ex",
                                  text="Pongal-Fest am 14. November 2027 in der Festhalle Bern, bis 15. November.")
        ctx = Kontext(settings, store, fetch_text=lambda u: "")
        felder = {"titel": "Pongal in Bern", "teaser": "T", "inhalt_html": "<p>Fest</p>", "kategorie": "events",
                  "event_datum": "2027-11-14T18:00", "event_ort": "Festhalle, Bern", "ort": "Bern"}
        did = orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), felder, {}, typ="event", hinweise=[])
        store.update_draft(did, von="luis", titel="Von Hand")
        echt = orchestrator.von_mensch_bearbeitet

        def dazwischen(existing):  # gelesen, dann speichert jemand im Cockpit
            store.update_draft(did, von="luis", teaser="Neu von Hand")
            return echt(existing)

        monkeypatch.setattr(orchestrator, "von_mensch_bearbeitet", dazwischen)
        orchestrator.entwurf_anlegen(ctx, repo.story(store, sid), {**felder, "event_ende": "2027-11-15"}, {},
                                     typ="event", hinweise=[])
        d = store.get_draft(did)
    assert "event_ende" not in d["fakten"] and d["teaser"] == "Neu von Hand"
    assert not any(h.startswith("Termin-Angaben ergänzt") for h in d["hinweise"])
