"""Autopilot (Festlegung docs/vertrag/festlegung-autopilot.md, Ja von Luis 18.12.2026): Selbst-Freigabe regelkonformer
Entwürfe nach einer Wartezeit, Regeln A1–A7, Stopp-Schalter „autopilot“, Protokoll, Anzeige und Knöpfe im Cockpit,
Rückruf über das Plugin, Dienst-Plan, Digest, Bereitschaft. Kein Netz: Fake-WordPress, feste Uhr."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from news_radar import autopilot, dienst, notify, publisher, schalter
from news_radar.config import load_settings
from news_radar.store import Store
from news_radar.workflow import repo, schema
from news_radar.workflow.models import Claim

TZ = ZoneInfo("Europe/Berlin")
MITTAG = datetime(2026, 12, 21, 10, 0, tzinfo=TZ)  # Montag, 10 Uhr Berlin
AN = autopilot.Konfig(an=True)
OHNE_RUHE = autopilot.Konfig(an=True, ruhe_von=0, ruhe_bis=0)  # Tests mit der echten Uhr: auch nachts grün
KOPF = "Geprüft von zweiter KI (pruefer-b, 2026-12-21 09:00): 6 Sätze gegen die Dokumente geprüft, alle gedeckt"


@pytest.fixture
def settings(tmp_path, monkeypatch):
    for var in ("WP_URL", "WP_USER", "WP_APP_PASSWORD", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY", "GEMINI_API_KEY",
                "BILD_POOL_DIR", "NOTIFY_WEBHOOK_URL", "ANTHROPIC_API_KEY", "RADAR_AUTOPILOT",
                "RADAR_AUTOPILOT_WARTEN_MIN", "RADAR_AUTOPILOT_TAG"):
        monkeypatch.setenv(var, "")
    s = load_settings()
    s.data_dir = tmp_path
    return s


@pytest.fixture
def store(settings):
    with Store(settings.db_path) as st:
        autopilot.lauf(st, settings, AN, jetzt=MITTAG - timedelta(hours=1))  # Startmarke: Altbestand bleibt beim Menschen
        yield st


def entwurf(store, *, titel="Lichterfest im Tempel Hamm", hinweise=None, typ="artikel", kategorie="community",
            sensibel=False, pruefung=True, heikel="nein", befunde=(), event_datum="", fakten=None, uid=None, teaser=None, inhalt="") -> int:
    """Ein Entwurf wie aus der Redaktion v2: Story fertig, Kernaussagen bestätigt, Fassung „pruefung“ der zweiten KI,
    Hinweis der zweiten KI oben; ohne Bild (Titelkarte bzw. kein Bild ist erlaubt)."""
    sid = repo.story_anlegen(store, typ="event" if typ == "event" else "news", titel=titel, kategorie=kategorie,
                             ort="Hamm", status="fertig", sensibel=sensibel)
    repo.claims_setzen(store, sid, [Claim(id="C1", aussage="Der Tempel feiert das Lichterfest.", art="was", kern=True,
                                          quellen=["Q1"], fundstelle="Lichterfest", sicherheit=0.9,
                                          support="bestaetigt")])
    if pruefung:
        repo.fassung_speichern(store, sid, "pruefung", {"titel": titel, "pruefung": {
            "pruefer": "pruefer-b", "autor": "autor-a", "urteil": "importieren", "heikel": heikel,
            "befunde": [{"schwere": s, "beschreibung": "Befund", "behoben": b} for s, b in befunde]}},
                               von="pruefer-b")
    did = store.insert_draft(dict(
        uid=uid or f"https://q.de/{sid}", typ=typ, story_id=sid, titel=titel, teaser=teaser or "Das Fest im Tempel.",
        inhalt_html=inhalt or "<p>Der Tempel feiert das Lichterfest. Am Abend zünden die Familien Öllampen an, danach gibt es ein gemeinsames Essen im "
                    "Saal. Kinder aus der Tanzschule zeigen, was sie im Herbst gelernt haben. Der Eintritt ist frei, der Tempel bittet "
                    "um Anmeldung bis Freitag.</p>", kategorie=kategorie, relevanz=8, dach_bezug=True,
        ort="Hamm", schlagworte=["Fest"], quelle_url="https://q.de/1", quelle_name="Q", event_datum=event_datum,
        fakten=fakten or {}, hinweise=[KOPF] if hinweise is None else hinweise, original_json={"titel": titel}))
    return did


def takt(store, settings, konf, von, bis):
    """Der Dienst-Takt: alle 3 Minuten ein Lauf von `von` bis einschließlich `bis`; gibt den letzten Lauf zurück."""
    t, stats = von, {}
    while t <= bis:
        stats = autopilot.lauf(store, settings, konf, jetzt=t)
        t += timedelta(minutes=3)
    return stats


def zustand(store, did):
    return autopilot.eintrag(store, did) or {}


class FakeWP:
    def __init__(self):
        self.posts = []

    def upload_media(self, image, alt):
        return 9

    def create_post(self, **kw):
        self.posts.append(kw)
        return {"id": 500 + len(self.posts), "link": f"https://www.tamil.de/{kw['slug']}/"}

    def edit_link(self, post):
        return f"https://www.tamil.de/wp-admin/post.php?post={post['id']}&action=edit"


# ---- Schalter, Parameter, Migration ----------------------------------------------------------------

def test_konfig_standard_aus_und_nur_an_1_ja():
    k = autopilot.konfig({})
    assert (k.an, k.warten_min, k.tag, k.ruhe_von, k.ruhe_bis) == (False, 30, 10, 23, 6)
    for wert in ("an", "1", "ja", " AN "):
        assert autopilot.konfig({"RADAR_AUTOPILOT": wert}).an
    for wert in ("", "aus", "true", "yes", "0"):
        assert not autopilot.konfig({"RADAR_AUTOPILOT": wert}).an
    k = autopilot.konfig({"RADAR_AUTOPILOT": "an", "RADAR_AUTOPILOT_WARTEN_MIN": "45", "RADAR_AUTOPILOT_TAG": "3"})
    assert (k.warten_min, k.tag) == (45, 3)
    assert autopilot.konfig({"RADAR_AUTOPILOT_WARTEN_MIN": "kaputt", "RADAR_AUTOPILOT_TAG": "-2"}).warten_min == 30
    assert autopilot.konfig({"RADAR_AUTOPILOT_TAG": "-2"}).tag == 10


def test_migration_v17_ist_additiv(store):
    assert schema.LATEST >= 17 and schema.LATEST == store.db.execute("PRAGMA user_version").fetchone()[0]
    tabellen = {r[0] for r in store.db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"autopilot", "autopilot_stand"} <= tabellen
    assert all(sql.upper().lstrip().startswith("CREATE") for sql in schema.V17)


def test_schalter_kanal_autopilot():
    assert "autopilot" in schalter.KANAELE and schalter.LABEL["autopilot"] == "Autopilot"
    assert "Selbst-Freigabe" in schalter.HAELT_AN["autopilot"]


def test_aus_tut_nichts(store, settings):
    did = entwurf(store)
    assert autopilot.lauf(store, settings, autopilot.Konfig(an=False), jetzt=MITTAG) == {}
    assert zustand(store, did) == {} and store.get_draft(did)["status"] == "neu"


# ---- Ablauf ------------------------------------------------------------------------------------------

def test_regelkonform_nach_wartezeit_freigegeben_und_veroeffentlicht(store, settings):
    did = entwurf(store)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    z = zustand(store, did)
    assert z["zustand"] == "vorgemerkt" and z["faellig_at"].startswith("2026-12-21T09:30")  # 10:30 Berlin = 09:30 UTC
    assert autopilot.anzeige(store, store.get_draft(did), AN)["text"] == "geht um 10:30 automatisch raus"
    takt(store, settings, AN, MITTAG + timedelta(minutes=3), MITTAG + timedelta(minutes=27))
    assert store.get_draft(did)["status"] == "neu"
    stats = autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(minutes=30))
    assert stats["freigegeben"] == 1
    d = store.get_draft(did)
    assert d["status"] == "freigegeben" and d["bearbeitet_von"] == "autopilot"
    zeile = [a for a in repo.aktionen(store, did) if a["aktion"] == "freigeben"]
    assert len(zeile) == 1
    z = zeile[0]
    assert (z["wer"], z["ausloeser"], z["kanal"], z["regel_fassung"]) == ("autopilot", "agent", "autopilot",
                                                                        autopilot.REGEL_FASSUNG)
    assert z["notiz"].startswith("A1–A7 bestanden") and len(z["notiz"]) < 300
    assert z["fassung_hash"] == repo.fassung_hash(d)
    wp = FakeWP()
    publisher.publish_approved(settings, store, wp=wp)
    assert len(wp.posts) == 1 and store.get_draft(did)["status"] == "veroeffentlicht"
    assert autopilot.anzeige(store, store.get_draft(did), AN)["art"] == "freigegeben"


def test_ein_einzelner_satz_wartet_auf_einen_menschen(store, settings):
    """Gesamtprobe 02.01.2027: Ein Beitrag mit 13 Wörtern ging von selbst online."""
    kurz = entwurf(store, inhalt="<p>Der Tempel feiert das Lichterfest.</p>")
    termin = entwurf(store, titel="Pongal in Hamm", typ="event", event_datum="2099-01-16", inhalt="<p>Pongal im Tempel.</p>")
    konf = autopilot.konfig({"RADAR_AUTOPILOT": "an"})
    regeln = {d: autopilot.pruefen(store, settings, store.get_draft(d), konf, datetime.now(timezone.utc)) for d in (kurz, termin)}
    assert not regeln[kurz]["A2"]["ok"] and "nur 5 Wörter" in regeln[kurz]["A2"]["grund"] and regeln[termin]["A2"]["ok"]
    aus = autopilot.konfig({"RADAR_AUTOPILOT": "an", "RADAR_AUTOPILOT_MIN_WOERTER": "0"})
    assert autopilot.pruefen(store, settings, store.get_draft(kurz), aus, datetime.now(timezone.utc))["A2"]["ok"]


@pytest.mark.parametrize("weg, frei", [("dokumente", False), ("suche", True)])
def test_quelle_die_die_erste_selbst_nennt_gibt_nichts_frei(store, settings, weg, frei):
    """Eine Falschmeldung nennt im Text ihre zweite Seite: Beide „Häuser“ kämen aus einer Hand."""
    did = entwurf(store)
    sid = store.get_draft(did)["story_id"]
    satz = "Der Tempel in Hamm feiert das Lichterfest mit allen Familien."
    repo.dokument_hinzufuegen(store, sid, url="https://eins.example/a", publisher="Eins", quelle="GDELT · Eins",
                              rights="zitat", art="volltext", titel="Fest", text=f"{satz} Mehr: https://zwei.example/b")
    zweit = "Das Lichterfest feiert der Tempel der Stadt am Abend im großen Saal."
    repo.dokument_hinzufuegen(store, sid, url="https://zwei.example/b", publisher="Zwei", quelle=f"Nachrecherche ({weg})",
                              rights="zitat", art="volltext", titel="Lichterfest", text=zweit)
    repo.claims_setzen(store, sid, [Claim(
        id="C1", aussage="Der Tempel feiert das Lichterfest.", art="was", kern=True, quellen=["Q1", "Q2"],
        fundstelle=satz, weitere_fundstellen=[{"quelle": "Q2", "stelle": zweit}], sicherheit=0.9, support="bestaetigt")])
    a1 = autopilot.pruefen(store, settings, store.get_draft(did), autopilot.konfig({"RADAR_AUTOPILOT": "an"}),
                           datetime.now(timezone.utc))["A1"]
    assert a1["ok"] is frei and (frei or "nur über einen Link" in a1["grund"])


def test_rubrik_nachrichten_geht_automatisch(store, settings):
    did = entwurf(store, kategorie="news")
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "vorgemerkt"


@pytest.mark.parametrize("kw, regel", [
    (dict(titel="Polizei sucht Zeugen nach Fest in Hamm"), "A3"),
    (dict(sensibel=True), "A3"),
    (dict(teaser="Nach dem Unfall trauert die Gemeinde."), "A3"),
    (dict(titel="Temple festival after the war in Jaffna"), "A3"),
    (dict(titel="Gedenkfeier für Anton Balasingham in Zürich"), "A3"),
    (dict(hinweise=[KOPF, "Termin-Angaben ergänzt: Ende – bitte vor der Freigabe prüfen"]), "A2"),
    (dict(hinweise=[KOPF, "Zweite KI hat gestrichen: „Ein Satz.“"]), "A2"),
    (dict(hinweise=[]), "A1"),
    (dict(pruefung=False), "A1"),
    (dict(befunde=[("P2", False)]), "A1"),
    (dict(typ="event", event_datum="2026-12-01T18:00"), "A5"),
    (dict(typ="event", event_datum=""), "A5"),
    (dict(typ="kino_termine", fakten={"film": "F", "kinos": [{"kino": "K", "stadt": "Hamm",
                                                              "termine": ["2026-12-10T20:00"]}]}), "A5"),
])
def test_regel_verletzt_wartet_mit_grund(store, settings, kw, regel):
    did = entwurf(store, **kw)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(hours=2))
    z = zustand(store, did)
    assert z["zustand"] == "wartet" and store.get_draft(did)["status"] == "neu"
    assert any(g.startswith(regel) for g in z["gruende"]), z["gruende"]
    text = autopilot.anzeige(store, store.get_draft(did), AN)["text"]
    assert text.startswith("wartet auf Freigabe: ") and regel in text


def test_unbehobener_p3_und_behobene_befunde_sind_kein_hindernis(store, settings):
    did = entwurf(store, befunde=[("P3", False), ("P1", True)],
                  hinweise=[KOPF, "Prüfer-Befund (P3): Stil", "Prüfer-Befund (P1, behoben): Datum",
                            "Agent-Modus (cloud): Text und Faktencheck aus der Cloud-Sitzung, Gate und Regeln vom Radar"])
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "vorgemerkt"


def test_termin_in_der_zukunft_und_kino_ab_heute(store, settings):
    e = entwurf(store, typ="event", event_datum="2026-12-28T18:00")
    k = entwurf(store, typ="kino_termine", fakten={"film": "F", "kinos": [
        {"kino": "K", "stadt": "Hamm", "termine": ["2026-12-21T20:00", "2026-12-22T20:00"]}]})
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, e)["zustand"] == zustand(store, k)["zustand"] == "vorgemerkt"


def test_abgesagter_termin_geht_nicht_automatisch_raus(store, settings):
    did = entwurf(store, typ="event", event_datum="2026-12-28T18:00")
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "vorgemerkt"
    repo.dokument_hinzufuegen(store, store.get_draft(did)["story_id"], url="https://q.de/2", titel="Lichterfest in Hamm abgesagt")
    takt(store, settings, AN, MITTAG + timedelta(minutes=3), MITTAG + timedelta(minutes=40))
    assert store.get_draft(did)["status"] == "neu" and "abgesagt" in " ".join(zustand(store, did)["gruende"])
    store.update_draft(did, titel="Lichterfest in Hamm verschoben")  # der Beitrag meldet es selbst
    assert autopilot.pruefen(store, settings, store.get_draft(did), AN, MITTAG)["A5"]["ok"]


def test_bild_ohne_lizenz_wartet(store, settings):
    did = entwurf(store)
    store.update_draft(did, bild_datei="x.jpg", bild_alt="Ein Tempel in Hamm am Abend", bild_origin="commons")
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert any(g.startswith("A4") and "Lizenz" in g for g in zustand(store, did)["gruende"])


def test_mensch_bearbeitet_in_wartezeit_bleibt_beim_menschen(store, settings):
    a, b, c, d = (entwurf(store, uid=f"u{i}") for i in range(4))
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    store.update_draft(a, von="priya", titel="Neuer Titel")
    store.set_status(a, "bearbeiten", von="priya")
    store.set_status(b, "zurueckstellen", von="priya")
    store.set_status(c, "ablehnen", von="priya")
    repo.aktion(store, wer="priya", aktion="lizenz", draft_id=d)  # Person hat den Entwurf angefasst (Status bleibt)
    for minuten in (31, 120, 600):
        autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(minutes=minuten))
    for did in (a, b, c, d):
        assert zustand(store, did)["zustand"] == "beim_menschen"
        assert not [x for x in repo.aktionen(store, did) if x["wer"] == "autopilot" and x["aktion"] == "freigeben"]
    assert store.get_draft(d)["status"] == "neu"
    assert [x["aktion"] for x in repo.aktionen(store, a) if x["wer"] == "autopilot"].count("autopilot_beim_menschen") == 1


def test_maschinelle_aenderung_startet_die_wartezeit_neu(store, settings):
    did = entwurf(store)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    store.update_draft(did, von="radar", teaser="Neuer Vorspann vom Radar.")  # z. B. neue Radar-Fassung
    autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(minutes=3))
    z = zustand(store, did)
    assert z["zustand"] == "vorgemerkt" and z["faellig_at"].startswith("2026-12-21T09:33")
    assert store.get_draft(did)["status"] == "neu"


def test_tagesgrenze(store, settings):
    k = autopilot.Konfig(an=True, tag=1)
    a, b = entwurf(store, uid="a"), entwurf(store, uid="b")
    takt(store, settings, k, MITTAG, MITTAG + timedelta(minutes=30))
    staende = sorted(store.get_draft(x)["status"] for x in (a, b))
    assert staende == ["freigegeben", "neu"]
    rest = a if store.get_draft(a)["status"] == "neu" else b
    assert any(g.startswith("A6") for g in zustand(store, rest)["gruende"])
    # am nächsten Tag geht er nach einer neuen Wartezeit
    morgen = MITTAG + timedelta(days=1)
    takt(store, settings, k, morgen, morgen + timedelta(minutes=30))
    assert store.get_draft(rest)["status"] == "freigegeben"


def test_ruhezeit_verschiebt_auf_sechs_uhr(store, settings):
    did = entwurf(store)
    abend = datetime(2026, 12, 21, 22, 50, tzinfo=TZ)
    autopilot.lauf(store, settings, AN, jetzt=abend)
    assert autopilot.anzeige(store, store.get_draft(did), AN)["text"].startswith("geht um 06:00 automatisch raus")
    takt(store, settings, AN, abend + timedelta(minutes=3), datetime(2026, 12, 22, 5, 59, tzinfo=TZ))
    assert store.get_draft(did)["status"] == "neu"
    autopilot.lauf(store, settings, AN, jetzt=datetime(2026, 12, 22, 6, 2, tzinfo=TZ))
    assert store.get_draft(did)["status"] == "freigegeben"


@pytest.mark.parametrize("kanal", ["autopilot", "website", "alles"])
def test_stopp_schalter_haelt_selbst_freigabe_an(store, settings, kanal):
    did = entwurf(store)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    schalter.setzen(store, kanal, True, wer="priya", grund="Test")
    takt(store, settings, AN, MITTAG + timedelta(minutes=3), MITTAG + timedelta(minutes=30))
    assert store.get_draft(did)["status"] == "neu"
    assert any(g.startswith("A7") and "Stopp" in g for g in zustand(store, did)["gruende"])
    schalter.setzen(store, kanal, False, wer="priya")
    takt(store, settings, AN, MITTAG + timedelta(minutes=33), MITTAG + timedelta(minutes=60))
    assert store.get_draft(did)["status"] == "neu"  # nach dem Lösen eine neue Wartezeit
    autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(minutes=63))
    assert store.get_draft(did)["status"] == "freigegeben"


def test_budget_stopp_ist_a7(store, settings, monkeypatch):
    from news_radar.workflow import providers

    class B:
        def stand(self):
            return {"stopp": True}

    monkeypatch.setattr(providers, "budget_fuer", lambda s, st: B())
    did = entwurf(store)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert any(g.startswith("A7") and "Budget" in g for g in zustand(store, did)["gruende"])


# ---- Zielseite: echte tamil.de erst mit KBS (Entscheidung 28.12.2026) ------------------------------

@pytest.mark.parametrize("adresse, gesperrt", [
    ("https://www.tamil.de", True), ("https://TAMIL.de./", True), ("tamil.de", True), ("https://neu.tamil.de:443", True),
    ("https://tamil-web.example.sslip.io", False), ("https://nichttamil.de", False),
    ("https://tamil.de.example.com", False), ("", False)])
def test_zielsperre_erkennt_die_echte_seite(store, settings, adresse, gesperrt):
    settings.wp_url = adresse
    assert bool(autopilot.zielsperre(store, settings, AN)) is gesperrt
    assert not autopilot.zielsperre(store, settings, autopilot.Konfig(an=True, kbs=True))


def test_auf_tamil_de_wartet_alles_bis_kbs_zustimmt(store, settings):
    did = entwurf(store)
    settings.wp_url = "https://testsystem.example"
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "vorgemerkt"
    settings.wp_url = "https://www.tamil.de"  # Umzug mitten in der Wartezeit
    takt(store, settings, AN, MITTAG + timedelta(minutes=3), MITTAG + timedelta(minutes=60))
    z = zustand(store, did)
    assert z["zustand"] == "wartet" and "KBS" in " ".join(z["gruende"])
    assert store.get_draft(did)["status"] == "neu"
    mit = autopilot.Konfig(an=True, kbs=True)
    takt(store, settings, mit, MITTAG + timedelta(minutes=63), MITTAG + timedelta(minutes=99))
    assert store.get_draft(did)["status"] == "freigegeben"


def test_umgezogene_domain_sperrt_auch_ohne_neue_wp_url(store, settings):
    settings.wp_url = "https://testsystem.example"
    alt = entwurf(store, uid="alt")
    store._write("UPDATE drafts SET status = 'veroeffentlicht', wp_link = 'https://www.tamil.de/fest/', "
                 "veroeffentlicht_at = '2026-12-20T10:00:00+00:00' WHERE id = ?", (alt,))
    did = entwurf(store, uid="neu")
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "wartet"


def test_kbs_schalter_nur_mit_ausdruecklichem_ja():
    assert autopilot.konfig({"RADAR_AUTOPILOT_KBS": "ja"}).kbs
    assert not any(autopilot.konfig({"RADAR_AUTOPILOT_KBS": w}).kbs for w in ("", "nein", "aus", "true?"))


def test_bereit_meldet_die_sperre(store, settings):
    from news_radar import bereit

    settings.wp_url = "https://www.tamil.de"
    e = {x["id"]: x for x in bereit.pruefen(settings, {"RADAR_AUTOPILOT": "an"}, store)}["autopilot"]
    assert e["stand"] == "fehlt" and "Zustimmung von KBS" in e["fehlt"]


def test_altbestand_vor_der_startmarke_bleibt_unberuehrt(settings):
    with Store(settings.db_path) as st:
        alt = entwurf(st)
        autopilot.lauf(st, settings, AN, jetzt=MITTAG)
        neu = entwurf(st, uid="neu")
        autopilot.lauf(st, settings, AN, jetzt=MITTAG)
        assert zustand(st, alt) == {} and zustand(st, neu)["zustand"] == "vorgemerkt"


def test_protokoll_vormerken_und_warten_ohne_wiederholung(store, settings):
    did = entwurf(store, titel="Polizei lädt zum Tag der offenen Tür")
    for minuten in (0, 3, 6):
        autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(minutes=minuten))
    zeilen = [a for a in repo.aktionen(store, did) if a["wer"] == "autopilot"]
    assert [a["aktion"] for a in zeilen] == ["autopilot_wartet"]
    assert zeilen[0]["regel_fassung"] == autopilot.REGEL_FASSUNG and "A3" in zeilen[0]["notiz"]


def test_dienst_ruht_im_stopp_nicht_und_nach_dem_loesen_beginnt_neue_wartezeit(store, settings):
    """Über den Dienst-Weg: Die Aufgabe hat keine Kanäle, läuft also auch im Stopp „autopilot“ bzw. „alles“ und setzt
    die Vormerkung auf „wartet“ (A7); nach dem Lösen beginnt die Wartezeit neu."""
    e = {x.name: x for x in dienst.plan(settings, env={"RADAR_AUTOPILOT": "an"})}["autopilot"]
    aufgabe = dienst.Aufgabe(e.name, list(e.args), e.regel, kanaele=e.kanaele)
    d = dienst.Dienst([], [aufgabe], store=store)
    for kanal in ("autopilot", "alles"):
        did = entwurf(store, uid=f"d-{kanal}")
        start = MITTAG + timedelta(hours=2 if kanal == "alles" else 0)
        autopilot.lauf(store, settings, AN, jetzt=start)
        schalter.setzen(store, kanal, True, wer="priya", grund="Test")
        assert d._sperre(aufgabe) is None  # der Dienst startet die Aufgabe trotzdem
        takt(store, settings, AN, start + timedelta(minutes=3), start + timedelta(minutes=12))
        assert zustand(store, did)["zustand"] == "wartet"
        schalter.setzen(store, kanal, False, wer="priya")
        takt(store, settings, AN, start + timedelta(minutes=15), start + timedelta(minutes=42))
        z = zustand(store, did)
        assert store.get_draft(did)["status"] == "neu" and z["zustand"] == "vorgemerkt"
        assert z["faellig_at"] == autopilot._iso(start + timedelta(minutes=45))


def test_ruhender_lauf_gibt_neue_wartezeit_statt_sofort_frei(store, settings):
    did = entwurf(store)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    stats = autopilot.lauf(store, settings, AN, jetzt=MITTAG + timedelta(minutes=45))  # Dienst stand 45 Minuten
    z = zustand(store, did)
    assert store.get_draft(did)["status"] == "neu" and stats.get("freigegeben", 0) == 0
    assert z["zustand"] == "vorgemerkt" and z["faellig_at"] == autopilot._iso(MITTAG + timedelta(minutes=75))
    notizen = [a["notiz"] for a in repo.aktionen(store, did) if a["aktion"] == "autopilot_vorgemerkt"]
    assert len(notizen) == 2 and "neue Wartezeit" in notizen[-1]


def test_fehler_bei_einem_entwurf_bricht_den_lauf_nicht_ab(store, settings, monkeypatch):
    a, b = entwurf(store, uid="a"), entwurf(store, uid="b")
    echt = autopilot.pruefen

    def kaputt(st, s, d, konf, jetzt):
        if d["id"] == a:
            raise RuntimeError("kaputt")
        return echt(st, s, d, konf, jetzt)

    monkeypatch.setattr(autopilot, "pruefen", kaputt)
    stats = autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert stats["fehler"] == 1 and zustand(store, b)["zustand"] == "vorgemerkt"
    assert any(e.get("schritt") == "autopilot" and e.get("id") == a for e in store.iter_log(event="fehler"))


def test_a5_robust_und_termin_heute_ohne_uhrzeit():
    jetzt = MITTAG
    assert autopilot._a5({"typ": "event", "event_datum": "2026-12-21"}, jetzt)["ok"]  # heute, ohne Uhrzeit
    assert not autopilot._a5({"typ": "event", "event_datum": "2026-12-20"}, jetzt)["ok"]
    assert not autopilot._a5({"typ": "event", "event_datum": None}, jetzt)["ok"]
    for fakten in (None, {"kinos": None}, {"kinos": [None]}, {"kinos": [{"termine": [None, "x"], "bis": None}]}):
        assert not autopilot._a5({"typ": "kino_termine", "fakten": fakten}, jetzt)["ok"]


# ---- Dienst, Digest, Bereitschaft ------------------------------------------------------------------

def test_dienst_plan_nur_mit_schalter(settings):
    assert "autopilot" not in [e.name for e in dienst.plan(settings, env={})]
    e = {x.name: x for x in dienst.plan(settings, env={"RADAR_AUTOPILOT": "an"})}["autopilot"]
    assert e.args == ("autopilot", "lauf") and e.regel == dienst.Regel(alle=180) and e.kanaele == ()


def test_digest_abschnitt_autopilot(store, settings):
    a = entwurf(store, uid="a")
    b = entwurf(store, uid="b", titel="Polizei lädt ein")
    jetzt = datetime.now(timezone.utc)
    takt(store, settings, OHNE_RUHE, jetzt - timedelta(minutes=40), jetzt - timedelta(minutes=5))
    text = notify.digest(settings, store, env={"RADAR_AUTOPILOT": "an"})
    assert "Autopilot" in text and "1 freigegeben" in text and "Polizei lädt ein" in text and "A3" in text
    assert store.get_draft(a)["titel"] in text
    assert "Autopilot" not in notify.digest(settings, store, env={})
    assert b


def test_bereit_eintrag_autopilot(store, settings):
    from news_radar import bereit

    e = {x["id"]: x for x in bereit.pruefen(settings, {}, store)}["autopilot"]
    assert e["automation"] == "Autopilot" and e["stand"] == "fehlt"
    assert "ANTHROPIC_API_KEY" in e["fehlt"] and "RADAR_AUTOPILOT" in e["fehlt"]
    assert "KBS" in e["hinweis"]


# ---- Cockpit -------------------------------------------------------------------------------------

NUTZER = {"priya": ("priya-passwort-1", "redaktion"), "lena": ("lena-passwort-1", "leser")}


@pytest.fixture
def app(settings, store):
    from news_radar.web import create_app

    for name, (pw, rolle) in NUTZER.items():
        repo.nutzer_anlegen(store, name, pw, rolle)
    settings.web_user, settings.web_password, settings.web_secret = "luis", "geheim", "s3cret"
    app = create_app(settings, testing=True)
    app.extensions["autopilot_env"] = {"RADAR_AUTOPILOT": "an"}
    return app


def login(app, user):
    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as s:
        token = s["csrf"]
    assert client.post("/login", data={"user": user, "password": NUTZER[user][0], "_csrf": token}).status_code == 302
    return client, token


def test_feed_und_entwurf_zeigen_zeitpunkt_und_grund(app, store, settings):
    a = entwurf(store, uid="a")
    b = entwurf(store, uid="b", titel="Polizei lädt ein")
    jetzt = datetime.now(timezone.utc)
    autopilot.lauf(store, settings, OHNE_RUHE, jetzt=jetzt)
    um = (jetzt + timedelta(minutes=30)).astimezone(TZ).strftime("%H:%M")
    client, _ = login(app, "priya")
    feed = client.get("/").get_data(as_text=True)
    assert f"geht um {um} automatisch raus" in feed and "wartet auf Freigabe: A3" in feed
    assert feed.count("Autopilot anhalten") == 1
    seite = client.get(f"/entwurf/{a}").get_data(as_text=True)
    assert f"geht um {um} automatisch raus" in seite and "Autopilot anhalten" in seite
    assert "<script>" not in seite and "onclick" not in seite
    app.extensions["autopilot_env"] = {}
    assert "automatisch raus" not in client.get("/").get_data(as_text=True)
    assert b


def test_autopilot_anhalten_stellt_zurueck(app, store, settings):
    did = entwurf(store)
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    lena, ltoken = login(app, "lena")
    assert lena.post(f"/entwurf/{did}/autopilot-anhalten", data={"_csrf": ltoken}).status_code == 403
    client, token = login(app, "priya")
    assert client.post(f"/entwurf/{did}/autopilot-anhalten", data={}).status_code == 400  # ohne CSRF
    r = client.post(f"/entwurf/{did}/autopilot-anhalten", data={"_csrf": token})
    assert r.status_code == 302
    assert store.get_draft(did)["status"] == "zurueckgestellt"
    assert zustand(store, did)["zustand"] == "beim_menschen"
    assert [a["aktion"] for a in repo.aktionen(store, did) if a["wer"] == "priya"] == ["autopilot_angehalten"]
    takt(store, settings, AN, MITTAG + timedelta(minutes=3), MITTAG + timedelta(minutes=33))
    assert store.get_draft(did)["status"] == "zurueckgestellt"


class PluginSession:
    """Fake-WordPress mit Plugin tamil-radar: merkt sich jeden Aufruf."""

    def __init__(self):
        self.aufrufe, self.headers, self.auth = [], {}, None

    def request(self, method, url, timeout=None, json=None, **kw):
        self.aufrufe.append((method, url, json))

        class A:
            status_code = 200

            @staticmethod
            def json():
                return {"id": 77, "status": "draft", "link": "https://www.tamil.de/?p=77",
                        "edit_link": "https://www.tamil.de/wp-admin/post.php?post=77&action=edit"}
        return A()


def _veroeffentlicht(store) -> int:
    did = entwurf(store, uid="https://q.de/a:story-1")
    store.mark_published(did, 77, "https://www.tamil.de/lichterfest/")
    return did


def test_zurueckziehen_setzt_wordpress_auf_entwurf(app, store):
    from news_radar.wordpress import TamilRadarClient

    did = _veroeffentlicht(store)
    session = PluginSession()
    app.extensions["wordpress"] = TamilRadarClient("https://www.tamil.de", "u", "p", session=session)
    lena, ltoken = login(app, "lena")
    assert lena.post(f"/entwurf/{did}/zurueckziehen", data={"_csrf": ltoken}).status_code == 403
    client, token = login(app, "priya")
    assert "Zurückziehen" in client.get(f"/entwurf/{did}").get_data(as_text=True)
    assert client.post(f"/entwurf/{did}/zurueckziehen", data={"_csrf": token}).status_code == 302
    (methode, url, nutzlast), = session.aufrufe
    assert methode == "PUT" and url.endswith("/beitrag/https%3A%2F%2Fq.de%2Fa%3Astory-1") and nutzlast == {"status": "draft"}
    d = store.get_draft(did)
    assert d["status"] == "in_wordpress" and "action=edit" in d["wp_link"]
    z, = [a for a in repo.aktionen(store, did) if a["aktion"] == "zurueckgezogen"]
    assert (z["wer"], z["kanal"], z["wp_post_id"]) == ("priya", "website", 77)


def _social(store, wp_post_id=77):
    from news_radar.store import now_iso

    ids = {}
    for kanal, status in (("instagram", "karenz"), ("facebook", "veroeffentlicht"), ("whatsapp", "entwurf")):
        ids[kanal] = store._write(
            "INSERT INTO social_beitraege (wp_post_id, quelle_typ, kanal, status, regel_fassung, erkannt_at, "
            "aktualisiert) VALUES (?,?,?,?,?,?,?)", (wp_post_id, "beitrag", kanal, status, "1", now_iso(),
                                                     now_iso())).lastrowid
    return ids


def _social_status(store):
    return {r["kanal"]: (r["status"], r["entscheidung"]) for r in store.db.execute("SELECT * FROM social_beitraege")}


def test_zurueckziehen_stoppt_offene_social_beitraege(app, store):
    from news_radar.wordpress import TamilRadarClient

    did = _veroeffentlicht(store)
    _social(store)
    app.extensions["wordpress"] = TamilRadarClient("https://www.tamil.de", "u", "p", session=PluginSession())
    client, token = login(app, "priya")
    seite = client.post(f"/entwurf/{did}/zurueckziehen", data={"_csrf": token}, follow_redirects=True)
    st = _social_status(store)
    assert st["instagram"] == ("gestoppt", "gestoppt: Beitrag zurückgezogen")
    assert st["whatsapp"] == ("gestoppt", "gestoppt: Beitrag zurückgezogen")
    assert st["facebook"][0] == "veroeffentlicht"
    zeilen = repo.aktionen_liste(store, aktion="social_gestoppt")
    assert len(zeilen) == 2 and all(z["wer"] == "priya" and "Beitrag zurückgezogen" in z["notiz"] for z in zeilen)
    text = seite.get_data(as_text=True)
    assert "2 Social-Beiträge gestoppt" in text and "1 schon veröffentlichter Social-Beitrag bleibt" in text


def test_zurueckziehen_wordpress_fehler_aendert_nichts(app, store):
    from news_radar.wordpress import TamilRadarClient

    class Kaputt(PluginSession):
        def request(self, *a, **kw):
            raise __import__("requests").ConnectionError("WordPress nicht erreichbar")

    did = _veroeffentlicht(store)
    _social(store)
    app.extensions["wordpress"] = TamilRadarClient("https://www.tamil.de", "u", "p", session=Kaputt())
    client, token = login(app, "priya")
    seite = client.post(f"/entwurf/{did}/zurueckziehen", data={"_csrf": token}, follow_redirects=True)
    assert store.get_draft(did)["status"] == "veroeffentlicht"
    assert _social_status(store)["instagram"][0] == "karenz"
    assert not [a for a in repo.aktionen(store, did) if a["aktion"] == "zurueckgezogen"]
    assert "WordPress-Fehler" in seite.get_data(as_text=True)


def test_zurueckziehen_im_stopp_ruft_wordpress_nicht(app, store):
    from news_radar.wordpress import TamilRadarClient

    did = _veroeffentlicht(store)
    session = PluginSession()
    app.extensions["wordpress"] = TamilRadarClient("https://www.tamil.de", "u", "p", session=session)
    schalter.setzen(store, "website", True, wer="priya", grund="Test")
    client, token = login(app, "priya")
    r = client.post(f"/entwurf/{did}/zurueckziehen", data={"_csrf": token}, follow_redirects=True)
    assert session.aufrufe == [] and store.get_draft(did)["status"] == "veroeffentlicht"
    assert "angehalten" in r.get_data(as_text=True)


def test_zurueckziehen_ohne_plugin_abgelehnt(app, store):
    did = _veroeffentlicht(store)
    app.extensions["wordpress"] = FakeWP()
    client, token = login(app, "priya")
    r = client.post(f"/entwurf/{did}/zurueckziehen", data={"_csrf": token}, follow_redirects=True)
    assert store.get_draft(did)["status"] == "veroeffentlicht" and "tamil-radar" in r.get_data(as_text=True)


def test_menschliche_freigabe_nutzt_denselben_weg(app, store, monkeypatch):
    """Die Freigabe im Cockpit und die des Autopiloten laufen durch freigabe.freigeben (Lizenz-Gate, Stand,
    Protokoll)."""
    from news_radar import freigabe

    aufrufe = []
    echt = freigabe.freigeben

    def zaehlen(*a, **kw):
        aufrufe.append(kw.get("von"))
        return echt(*a, **kw)

    monkeypatch.setattr(freigabe, "freigeben", zaehlen)
    did = entwurf(store)
    client, token = login(app, "priya")
    r = client.post("/entwurf/sammelfreigabe", data={"_csrf": token, "ids": [str(did)],
                                                       f"stand_{did}": str(store.get_draft(did)["stand"])})
    assert r.status_code == 302 and store.get_draft(did)["status"] == "freigegeben"
    assert aufrufe == ["priya"]


def test_seo_und_laengenhinweise_halten_den_autopilot_nicht_an():
    """Luis, 18.12.2026: SEO- und Längenhinweise sind nur Information (A2)."""
    from news_radar import autopilot
    info = ["Meta-Beschreibung nur 39 Zeichen (Ziel 120–160)",
            "SEO-Vorschlag übersprungen: Budget erreicht (Regeln wurden trotzdem angewendet)",
            "Länge: 520 Wörter, Regel „kurz“ erlaubt höchstens 300",
            "Länge: 90 Wörter, Regel „mittel“ sieht 250–400 vor – nur mit weiteren belegten Aussagen verlängern",
            "Langer Text (900 Wörter) ohne Zwischenüberschrift – Abschnitte mit <h2> gliedern"]
    assert all(any(m.match(h) for m in autopilot.INFO_HINWEISE) for h in info)
    for offen in ("Zahl „12“ steht in keinem Beleg", "Text zu nah am Quelltext Q1 (40% gleiche 8-Gramme)",
                  "Termin-Angaben fehlen: Ende", "Quellenzeile fehlt"):
        assert not any(m.match(offen) for m in autopilot.INFO_HINWEISE)


# ---- Umfang „weit“ (Lücken der Quelle, Kinolisten) ------------------------------------------------

WEIT = autopilot.Konfig(an=True, weit=True)


def test_umfang_abschaltbar_und_nie_auf_tamil_de(store, settings):
    assert autopilot.konfig({"RADAR_AUTOPILOT": "an"}).weit
    for wert in ("eng", "aus", "irgendwas"):
        assert not autopilot.konfig({"RADAR_AUTOPILOT": "an", "RADAR_AUTOPILOT_UMFANG": wert}).weit
    mit_kbs = autopilot.Konfig(an=True, weit=True, kbs=True)
    did = entwurf(store, hinweise=[KOPF, "Fehlt: Eintritt"])
    settings.wp_url = "https://tamil.de"
    autopilot.lauf(store, settings, mit_kbs, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "wartet"  # die bestätigten Regeln, auch mit dem Ja von KBS
    settings.wp_url = "https://test.example"
    autopilot.lauf(store, settings, mit_kbs, jetzt=MITTAG + timedelta(minutes=3))
    assert zustand(store, did)["zustand"] == "vorgemerkt"


@pytest.mark.parametrize("hinweis, geht", [
    ("Fehlt: Eintritt", True),
    ("Termin-Angaben fehlen: Ende, Eintritt – nur aus den Belegen ergänzen, sonst leer lassen", True),
    ("Termin-Angaben fehlen: Beginn, Eintritt – nur aus den Belegen ergänzen, sonst leer lassen", False),
    ("Termin-Angaben fehlen: Stadt – nur aus den Belegen ergänzen, sonst leer lassen", False),
    ("Termin: Veranstalter „Kulturverein“ steht in keinem Dokument – nicht übernommen", True),
    ("Termin: Ende 2027-02-03 steht in keinem Dokument – nicht übernommen", True),
    ("Termin: Beginn 2027-02-03 weicht von der Quelle ab (2027-02-04) – bitte prüfen", False),
    ("Termin: Ende 2027-02-03 weicht von der Quelle ab (2027-02-04) – Quelle gilt", False),
    ("Kein Volltext der Quelle verfügbar – höchstens 80–150 Wörter, nichts auffüllen", True),
    ("Zahl „12“ steht in keinem Beleg", False),
    ("Neue Quelle: WDR – https://www1.wdr.de/a", True),
    ("Kurzmeldung nur aus belegten Aussagen (zweite KI: Datum und Ort sind belegt)", True),
    ("Nicht im Text, weil nicht belegt: Der Bürgermeister kommt.", True),
    ("Zweite KI hat gestrichen: „Ein Satz.“", False),
])
def test_luecken_der_quelle(store, settings, hinweis, geht):
    did = entwurf(store, hinweise=[KOPF, hinweis])
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, did)["zustand"] == "wartet"
    autopilot.lauf(store, settings, WEIT, jetzt=MITTAG + timedelta(minutes=3))
    assert zustand(store, did)["zustand"] == ("vorgemerkt" if geht else "wartet")


def _kinoliste(store, settings, tag: str) -> int:
    from news_radar.workflow import orchestrator

    fakten = {"film": "Coolie", "kinos": [{"kino": "Cinema", "stadt": "Hamm", "land": "DE", "termine": [tag]}]}
    sid = repo.story_anlegen(store, typ="kino", titel="Coolie", kategorie="kino", schluessel=f"kino-{tag}")
    ctx = orchestrator.kontext(settings, store)
    orchestrator.schritt_kino(ctx, {"id": None, "story_id": sid, "payload": {"fakten": fakten, "uid": f"kino:{tag}"}})
    return next(d["id"] for d in store.list_drafts("neu") if d["story_id"] == sid)


def test_kinoliste_nur_mit_umfang_weit_und_kommendem_spieltag(store, settings):
    gut, alt = _kinoliste(store, settings, "2026-12-22T20:00"), _kinoliste(store, settings, "2026-12-10T20:00")
    autopilot.lauf(store, settings, AN, jetzt=MITTAG)
    assert zustand(store, gut)["zustand"] == "wartet"
    autopilot.lauf(store, settings, WEIT, jetzt=MITTAG + timedelta(minutes=3))
    assert zustand(store, gut)["zustand"] == "vorgemerkt", zustand(store, gut)["gruende"]
    assert zustand(store, alt)["zustand"] == "wartet" and "A5" in zustand(store, alt)["gruende"][0]


def test_bild_der_quelle_ohne_erlaubnis_gibt_ein_mensch_frei(store, settings):
    """presse-redaktionell heißt: keine ausdrückliche Lizenz. Ohne Schalter wartet das auch auf dem Testsystem."""
    did = entwurf(store)
    repo.asset_anlegen(store, datei="t.jpg", daten=b"x", herkunft="quelle", draft_id=did, rechteinhaber="Tempel Hamm",
                       lizenz="Material der Quelle", lizenz_kuerzel="presse-redaktionell", umfang="website",
                       attribution="Foto: Tempel Hamm", quelle_url="https://tempel.example/a", beleg="Register",
                       bild_url="https://tempel.example/a.jpg", bearbeitung="zugeschnitten", geprueft_von="dienst",
                       geprueft_am="2026-12-01T10:00:00+00:00", alt="Pressebild zum Thema: Fest")
    store.update_draft(did, bild_datei="t.jpg", bild_credit="Foto: Tempel Hamm", bild_origin="quelle",
                       bild_alt="Pressebild zum Thema: Fest")
    (settings.bilder_dir).mkdir(parents=True, exist_ok=True)
    (settings.bilder_dir / "t.jpg").write_bytes(b"x")
    d = store.get_draft(did)
    assert not autopilot._a4(store, settings, d, True)["ok"]
    settings.fotos_veranstalter = True
    assert autopilot._a4(store, settings, d, True)["ok"]
    eng = autopilot._a4(store, settings, d, False)
    assert not eng["ok"] and "Mensch" in eng["grund"]


def test_kinolisten_nehmen_tagsueber_hoechstens_die_haelfte_der_plaetze(store, settings):
    k = autopilot.Konfig(an=True, tag=2, weit=True)
    filme = [_kinoliste(store, settings, f"2026-12-22T{h}:00") for h in (18, 20)]
    takt(store, settings, k, MITTAG, MITTAG + timedelta(minutes=33))
    offen = [f for f in filme if store.get_draft(f)["status"] == "neu"]
    assert len(offen) == 1 and "weitere ab 18 Uhr" in zustand(store, offen[0])["gruende"][0]
    abend = MITTAG.replace(hour=18)
    takt(store, settings, k, abend, abend + timedelta(minutes=33))
    assert store.get_draft(offen[0])["status"] == "freigegeben"
