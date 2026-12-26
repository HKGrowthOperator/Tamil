"""Abnahme Autopilot (docs/vertrag/festlegung-autopilot.md), Szenarien 150–159: Scan → Agent-Modus (Claims, Belege,
Prüfblock der zweiten KI) → Autopilot prüft A1–A7 → „geht um HH:MM automatisch raus“ → nach der Wartezeit Freigabe
von „autopilot“ → publisher an Fake-WordPress (Plugin tamil-radar). Kein Netz, kein Modellaufruf, feste Uhr.

Der Fake-Text ist kurz und quellennah; die Textprüfung hängt deshalb Hinweise an (Länge, Nähe zum Quelltext,
Meta-Beschreibung). Ein solcher Entwurf wartet nach A2 (das misst `ungeputzt_wartet_a2`). Danach nimmt das Szenario
einen sauberen Lauf an: Am Entwurf bleiben nur die Vermerke der Prüfung – so wie bei einem Text, den die Redaktion v2
ohne offene Hinweise liefert.

Gelaufen wird im Dienst-Takt (alle 3 Minuten), wie im Betrieb.

Varianten über `einstellungen["_autopilot"]`: regelkonform, heikel, mensch, anhalten, tagesgrenze, ruhezeit,
stopp_autopilot, stopp_website, zurueckziehen, aus.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .. import autopilot, dienst, publisher, schalter
from ..workflow import repo

TZ = ZoneInfo("Europe/Berlin")
T0 = datetime(2026, 12, 21, 10, 0, tzinfo=TZ)  # Montag 10 Uhr
WER = "abnahme-redaktion"
PW = "abnahme-passwort-1"


def _wp():
    from ..wordpress import TamilRadarClient
    from . import FakePluginSession

    session = FakePluginSession()
    return session, TamilRadarClient("https://www.tamil.de", "u", "p", session=session)


def _cockpit(ctx, wp=None):
    from ..web import create_app

    if not repo.nutzer_pruefen(ctx.store, WER, PW):
        repo.nutzer_anlegen(ctx.store, WER, PW, "redaktion")
    app = create_app(ctx.settings, testing=True)
    app.extensions["autopilot_env"] = {"RADAR_AUTOPILOT": "an"}
    if wp is not None:
        app.extensions["wordpress"] = wp
    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as sitzung:
        token = sitzung["csrf"]
    client.post("/login", data={"user": WER, "password": PW, "_csrf": token})
    return client, token


def _sauber(store, d: dict) -> None:
    """Nur die Vermerke der Prüfung bleiben (siehe Kopf): Hinweise der Textprüfung des Fake-Texts entfernen."""
    bleiben = [h for h in d.get("hinweise") or [] if any(m.match(str(h)) for m in autopilot.INFO_HINWEISE)]
    store.update_draft(d["id"], hinweise=bleiben)


def _takt(store, s, konf, von: datetime, bis: datetime) -> None:
    """Wie der Dienst: alle 3 Minuten ein Lauf (der Autopilot gibt nach einer Lücke nicht sofort frei)."""
    t = von
    while t <= bis:
        autopilot.lauf(store, s, konf, jetzt=t)
        t += timedelta(minutes=3)


def _veroeffentlichen(ctx, stats: Counter, wp) -> None:
    publisher.publish_approved(ctx.settings, ctx.store, wp=wp)


def ausfuehren(ctx, sz, now: datetime) -> dict:
    from . import _agent_v2

    variante = sz.einstellungen.get("_autopilot", "regelkonform")
    konf = autopilot.Konfig(an=variante != "aus", tag=int(sz.einstellungen.get("_autopilot_tag", 10)))
    t0 = T0.replace(hour=22, minute=50) if variante == "ruhezeit" else T0
    store, s = ctx.store, ctx.settings
    stats: Counter = Counter()
    autopilot.lauf(store, s, konf, jetzt=t0 - timedelta(hours=1))  # Startmarke vor den neuen Entwürfen
    stats.update(_agent_v2(ctx, sz, now))
    entwuerfe = store.list_drafts("neu")
    stats["entwuerfe_neu"] = len(entwuerfe)
    if not entwuerfe:
        return dict(stats)
    # 1. ungeputzt: die Hinweise der Textprüfung halten ihn an (A2)
    autopilot.lauf(store, s, konf, jetzt=t0)
    if variante != "aus":
        stats["ungeputzt_wartet_a2"] = sum(any(g.startswith("A2") for g in (autopilot.eintrag(store, d["id"]) or {})
                                               .get("gruende", [])) for d in entwuerfe)
    for d in entwuerfe:
        _sauber(store, store.get_draft(d["id"]))
    autopilot.lauf(store, s, konf, jetzt=t0 + timedelta(minutes=1))
    erster = store.get_draft(entwuerfe[0]["id"])
    anzeige = autopilot.anzeige(store, erster, konf) or {}
    um = (t0 + timedelta(minutes=31)).astimezone(TZ).strftime("%H:%M") if variante != "ruhezeit" else "06:00"
    stats["vorgemerkt"] = sum((autopilot.eintrag(store, d["id"]) or {}).get("zustand") == "vorgemerkt"
                              for d in entwuerfe)
    stats["anzeige_geht_um"] = int(anzeige.get("text", "").startswith(f"geht um {um} automatisch raus"))
    stats["anzeige_wartet"] = int(anzeige.get("text", "").startswith("wartet auf Freigabe:"))

    session, wp = _wp()
    if variante == "mensch":  # in der Wartezeit über das Cockpit speichern (Titel geändert)
        client, token = _cockpit(ctx)
        form = {k: erster.get(k) or "" for k in ("titel", "teaser", "kategorie", "inhalt_html", "seo_titel",
                                                  "meta_beschreibung", "bild_alt", "event_datum", "event_ort",
                                                  "ticket_url")}
        form.update(titel=erster["titel"] + " – mit Programm", schlagworte=", ".join(erster["schlagworte"]),
                    _csrf=token)
        stats["cockpit_gespeichert"] = int(client.post(f"/entwurf/{erster['id']}", data=form).status_code == 302)
    if variante == "anhalten":
        client, token = _cockpit(ctx)
        seite = client.get(f"/entwurf/{erster['id']}").get_data(as_text=True)
        stats["cockpit_zeigt_zeitpunkt"] = int(f"geht um {um} automatisch raus" in seite and "Autopilot anhalten" in seite)
        stats["cockpit_angehalten"] = int(client.post(f"/entwurf/{erster['id']}/autopilot-anhalten",
                                                      data={"_csrf": token}).status_code == 302)
    if variante in ("stopp_autopilot", "stopp_website"):
        kanal = variante.removeprefix("stopp_")
        schalter.setzen(store, kanal, True, wer="abnahme", grund=f"Abnahme: {kanal} angehalten")

    # 2. vor und nach Ablauf der Wartezeit
    _takt(store, s, konf, t0 + timedelta(minutes=4), t0 + timedelta(minutes=28))
    stats["vor_ablauf_freigegeben"] = sum(store.get_draft(d["id"])["status"] == "freigegeben" for d in entwuerfe)
    autopilot.lauf(store, s, konf, jetzt=t0 + timedelta(minutes=31))
    if variante == "ruhezeit":
        _takt(store, s, konf, t0 + timedelta(minutes=34), datetime(2026, 12, 22, 5, 59, tzinfo=TZ))
        stats["in_ruhezeit_freigegeben"] = sum(store.get_draft(d["id"])["status"] == "freigegeben" for d in entwuerfe)
        autopilot.lauf(store, s, konf, jetzt=datetime(2026, 12, 22, 6, 1, tzinfo=TZ))
    _veroeffentlichen(ctx, stats, wp)
    stats["im_stopp_wp"] = len(session.posts) if variante.startswith("stopp_") else 0
    if variante.startswith("stopp_"):
        stats["grund_a7"] = sum(any(g.startswith("A7") for g in (autopilot.eintrag(store, d["id"]) or {})
                                    .get("gruende", [])) for d in entwuerfe)
        schalter.setzen(store, variante.removeprefix("stopp_"), False, wer="abnahme")
        _takt(store, s, konf, t0 + timedelta(minutes=34), t0 + timedelta(minutes=61))  # neu vorgemerkt, wartet
        stats["nach_loesen_sofort_frei"] = sum(store.get_draft(d["id"])["status"] == "freigegeben" for d in entwuerfe)
        autopilot.lauf(store, s, konf, jetzt=t0 + timedelta(minutes=64))   # nach neuer Wartezeit frei
        _veroeffentlichen(ctx, stats, wp)
    if variante in ("heikel", "mensch", "anhalten"):  # auch viel später nicht
        autopilot.lauf(store, s, konf, jetzt=t0 + timedelta(hours=6))
        _veroeffentlichen(ctx, stats, wp)

    stats["wp_posts"] = len(session.posts)
    stats["freigegeben_autopilot"] = len([a for a in repo.aktionen_liste(store, aktion="freigeben", limit=None)
                                          if a["wer"] == "autopilot"])
    zeilen = [a for a in repo.aktionen_liste(store, aktion="freigeben", limit=None) if a["wer"] == "autopilot"]
    stats["protokoll_regeln"] = sum(a["regel_fassung"] == autopilot.REGEL_FASSUNG and a["ausloeser"] == "agent"
                                    and (a["notiz"] or "").startswith("A1–A7 bestanden") for a in zeilen)
    stats["protokoll_website"] = len([a for a in repo.aktionen_liste(store, aktion="veroeffentlicht", kanal="website",
                                                                     limit=None) if a["wer"] == "dienst"])
    zustaende = Counter((autopilot.eintrag(store, d["id"]) or {}).get("zustand", "ohne") for d in entwuerfe)
    for z, n in zustaende.items():
        stats[f"zustand_{z}"] = n
    stats["grund_a3"] = sum(any(g.startswith("A3") for g in (autopilot.eintrag(store, d["id"]) or {})
                                .get("gruende", [])) for d in entwuerfe)
    stats["grund_a6"] = sum(any(g.startswith("A6") for g in (autopilot.eintrag(store, d["id"]) or {})
                                .get("gruende", [])) for d in entwuerfe)
    stats["status_zurueckgestellt"] = sum(store.get_draft(d["id"])["status"] == "zurueckgestellt" for d in entwuerfe)

    if variante == "zurueckziehen":
        client, token = _cockpit(ctx, wp)
        from ..store import now_iso

        post_id = store.get_draft(erster["id"])["wp_post_id"]
        for kanal, status in (("instagram", "karenz"), ("facebook", "veroeffentlicht"), ("whatsapp", "entwurf")):
            store._write("INSERT INTO social_beitraege (wp_post_id, quelle_typ, kanal, status, regel_fassung, "
                         "erkannt_at, aktualisiert) VALUES (?,?,?,?,?,?,?)",
                         (post_id, "beitrag", kanal, status, "1", now_iso(), now_iso()))
        vorher = len(session.posts)
        seite = client.get(f"/entwurf/{erster['id']}").get_data(as_text=True)
        stats["cockpit_knopf_zurueckziehen"] = int("Zurückziehen" in seite)
        client.post(f"/entwurf/{erster['id']}/zurueckziehen", data={"_csrf": token})
        put = session.posts[vorher:]
        stats["wp_put_entwurf"] = int(put == [{"status": "draft"}])
        stats["status_in_wordpress"] = int(store.get_draft(erster["id"])["status"] == "in_wordpress")
        social = {r["kanal"]: r["status"] for r in store.db.execute(
            "SELECT kanal, status FROM social_beitraege WHERE wp_post_id = ?", (post_id,))}
        stats["social_offen_gestoppt"] = sum(social[k] == "gestoppt" for k in ("instagram", "whatsapp"))
        stats["social_veroeffentlicht_bleibt"] = int(social["facebook"] == "veroeffentlicht")
        stats["protokoll_zurueckgezogen"] = len([a for a in repo.aktionen(store, erster["id"])
                                                 if a["aktion"] == "zurueckgezogen" and a["wer"] == WER
                                                 and a["kanal"] == "website"])
    if variante == "aus":
        stats["plan_ohne_autopilot"] = int("autopilot" not in [e.name for e in dienst.plan(s, env={})])
        stats["autopilot_zeilen"] = store.db.execute("SELECT COUNT(*) FROM autopilot").fetchone()[0]
    return dict(stats)
