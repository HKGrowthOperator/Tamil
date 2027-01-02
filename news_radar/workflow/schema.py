"""Datenbank-Migrationen über PRAGMA user_version.

Version 1 ist das bisherige Schema (store.SCHEMA + ADDED_COLUMNS). Jede weitere Version ist eine Liste von
SQL-Anweisungen; ALTER TABLE … ADD COLUMN wird übersprungen, wenn die Spalte schon existiert.
"""

from __future__ import annotations

import sqlite3

V2 = [
    """CREATE TABLE IF NOT EXISTS http_cache (
        url TEXT PRIMARY KEY, etag TEXT, last_modified TEXT, updated_at TEXT)""",
    "ALTER TABLE source_status ADD COLUMN ok_count INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE source_status ADD COLUMN err_count INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE drafts ADD COLUMN story_id INTEGER",
    """CREATE TABLE IF NOT EXISTS stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        typ TEXT NOT NULL,                      -- news | event | kino | dossier | uebersicht
        status TEXT NOT NULL DEFAULT 'neu',
        titel TEXT, kategorie TEXT, ort TEXT, region TEXT,
        sensibel INTEGER NOT NULL DEFAULT 0,
        schluessel TEXT,                        -- Event-/Kino-Schlüssel fürs Clustering
        prioritaet INTEGER NOT NULL DEFAULT 0,
        laenge TEXT,                            -- kurz | normal | lang
        relevanz INTEGER, begruendung TEXT,
        notiz TEXT,
        erstellt TEXT NOT NULL, aktualisiert TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS stories_status ON stories(status, aktualisiert DESC)",
    "CREATE INDEX IF NOT EXISTS stories_schluessel ON stories(schluessel)",
    """CREATE TABLE IF NOT EXISTS source_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        story_id INTEGER NOT NULL,
        doc_key TEXT NOT NULL,                  -- Q1, Q2 … (stabil je Story, so zitieren die Claims)
        url TEXT, url_norm TEXT, uid TEXT,
        publisher TEXT, quelle TEXT,            -- Verlag / Eintrag im Quellen-Register
        published_at TEXT, retrieved_at TEXT, language TEXT,
        rights TEXT,                            -- frei | zitat | lizenz | unbekannt
        primaer INTEGER NOT NULL DEFAULT 0,
        art TEXT NOT NULL DEFAULT 'zusammenfassung', -- volltext | zusammenfassung | hinweis | daten | redaktion
        titel TEXT, text TEXT, text_sha256 TEXT, auszug TEXT,
        UNIQUE(story_id, doc_key), UNIQUE(story_id, url_norm))""",
    "CREATE INDEX IF NOT EXISTS source_documents_url ON source_documents(url_norm)",
    "CREATE INDEX IF NOT EXISTS source_documents_uid ON source_documents(uid)",
    """CREATE TABLE IF NOT EXISTS claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        story_id INTEGER NOT NULL,
        claim_key TEXT NOT NULL,                -- C1, C2 …
        aussage TEXT NOT NULL, art TEXT, kern INTEGER NOT NULL DEFAULT 0,
        quellen TEXT NOT NULL DEFAULT '[]',     -- JSON-Liste von doc_keys
        support TEXT NOT NULL DEFAULT 'offen',  -- bestaetigt | einzelquelle | unbestaetigt | widerspruch | offen
        confidence REAL, fundstelle TEXT, erstellt TEXT,
        UNIQUE(story_id, claim_key))""",
    """CREATE TABLE IF NOT EXISTS workflow_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        story_id INTEGER,
        schritt TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'offen',   -- offen | laeuft | fertig | tot | wartet_budget
        prio INTEGER NOT NULL DEFAULT 0,
        versuche INTEGER NOT NULL DEFAULT 0,
        naechster_versuch TEXT NOT NULL,
        deadline TEXT,
        idempotenz_key TEXT UNIQUE,
        payload TEXT NOT NULL DEFAULT '{}',
        fehler TEXT, worker TEXT,
        erstellt TEXT NOT NULL, aktualisiert TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS jobs_faellig ON workflow_jobs(status, prio DESC, naechster_versuch)",
    """CREATE TABLE IF NOT EXISTS article_versions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        story_id INTEGER, draft_id INTEGER,
        rolle TEXT NOT NULL, von TEXT, hash TEXT NOT NULL, inhalt TEXT NOT NULL, erstellt TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS versions_story ON article_versions(story_id, id)",
    """CREATE TABLE IF NOT EXISTS assets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        datei TEXT NOT NULL, sha256 TEXT,
        herkunft TEXT NOT NULL,                 -- archiv | quelle | stock | pool | ki | karte | upload
        rechteinhaber TEXT, lizenz TEXT, umfang TEXT, attribution TEXT, ablauf TEXT, quelle_url TEXT,
        ki INTEGER NOT NULL DEFAULT 0,
        story_id INTEGER, draft_id INTEGER, erstellt TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS assets_datei ON assets(datei)",
    """CREATE TABLE IF NOT EXISTS agent_usage (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL, story_id INTEGER, job_id INTEGER, rolle TEXT NOT NULL,
        provider TEXT NOT NULL DEFAULT 'anthropic',
        modell_angefragt TEXT, modell TEXT, prompt_version TEXT,
        input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0,
        cache_write_5m INTEGER NOT NULL DEFAULT 0, cache_write_1h INTEGER NOT NULL DEFAULT 0,
        cache_read INTEGER NOT NULL DEFAULT 0, bilder INTEGER NOT NULL DEFAULT 0,
        iterationen INTEGER NOT NULL DEFAULT 1,
        kosten_usd REAL NOT NULL DEFAULT 0, preis_version TEXT,
        status TEXT NOT NULL,                   -- ok | abgelehnt | abgeschnitten | fehler | budget
        latenz_ms INTEGER, request_id TEXT, fehler TEXT)""",
    "CREATE INDEX IF NOT EXISTS agent_usage_ts ON agent_usage(ts)",
    "CREATE INDEX IF NOT EXISTS agent_usage_story ON agent_usage(story_id)",
    """CREATE TABLE IF NOT EXISTS budget_reservierungen (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, rolle TEXT, betrag REAL NOT NULL, story_id INTEGER)""",
    """CREATE TABLE IF NOT EXISTS editorial_actions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL, wer TEXT, aktion TEXT NOT NULL,
        draft_id INTEGER, story_id INTEGER, fassung_hash TEXT, wp_post_id INTEGER, notiz TEXT)""",
    "CREATE INDEX IF NOT EXISTS actions_draft ON editorial_actions(draft_id, id)",
    """CREATE TABLE IF NOT EXISTS users (
        name TEXT PRIMARY KEY, passwort_hash TEXT NOT NULL,
        rolle TEXT NOT NULL DEFAULT 'redaktion',  -- redaktion | admin
        aktiv INTEGER NOT NULL DEFAULT 1, erstellt TEXT NOT NULL, letzter_login TEXT)""",
]

# V3: serverseitige Sitzungen – Sperren, Rollenwechsel und Abmelden wirken sofort, auch auf kopierte Cookies
V3 = [
    """CREATE TABLE IF NOT EXISTS sitzungen (
        id TEXT PRIMARY KEY, nutzer TEXT NOT NULL,
        konto TEXT NOT NULL,  -- db (Tabelle users) | env (WEB_USER aus der .env)
        erstellt TEXT NOT NULL, ablauf TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS sitzungen_nutzer ON sitzungen(nutzer)",
]

# V4: Cockpit-Grundlage (Vertrag B1.1, §8) – Stopp-Schalter je Kanal, Läufe des Dienstes für die Zeitplan-Ansicht,
# Protokoll mit Gegenstand, Kanal, Fassung der Regel und Auslöser. Bestehende Zeilen behalten ihre Werte (NULL = alt).
V4 = [
    """CREATE TABLE IF NOT EXISTS schalter (
        kanal TEXT PRIMARY KEY,                 -- alles | redaktion | website | eingang | verzeichnis | instagram …
        gestoppt INTEGER NOT NULL DEFAULT 0,
        grund TEXT, wer TEXT, seit TEXT)""",
    """CREATE TABLE IF NOT EXISTS dienst_laeufe (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        aufgabe TEXT NOT NULL, start TEXT NOT NULL, ende TEXT,
        ergebnis TEXT)                          -- ok | fehler (Code n) | timeout | abgebrochen | angehalten (Kanal)""",
    "CREATE INDEX IF NOT EXISTS dienst_laeufe_aufgabe ON dienst_laeufe(aufgabe, id)",
    "ALTER TABLE editorial_actions ADD COLUMN gegenstand_typ TEXT",   # entwurf | story | job | nutzer | schalter
    "ALTER TABLE editorial_actions ADD COLUMN gegenstand_id TEXT",
    "ALTER TABLE editorial_actions ADD COLUMN kanal TEXT",
    "ALTER TABLE editorial_actions ADD COLUMN regel_fassung TEXT",
    "ALTER TABLE editorial_actions ADD COLUMN ausloeser TEXT",        # person | dienst | agent
    "CREATE INDEX IF NOT EXISTS actions_ts ON editorial_actions(ts)",
]

# Nachtrag (Rückblick): Storys aus einem Vorschlag mit Quellen statt aus dem Scan; das Ereignisdatum reist bis zur
# Veröffentlichung mit (Entwurf → Plugin-Feld „datum“). Bestehende Zeilen bekommen Herkunft „radar“.
V5 = [
    "ALTER TABLE stories ADD COLUMN herkunft TEXT NOT NULL DEFAULT 'radar'",   # radar | nachtrag
    "ALTER TABLE stories ADD COLUMN ereignis_datum TEXT",                      # JJJJ-MM-TT (nur Nachtrag)
    "ALTER TABLE stories ADD COLUMN vorschlag TEXT",                           # JSON: Hinweise aus dem Vorschlag
    "ALTER TABLE drafts ADD COLUMN herkunft TEXT NOT NULL DEFAULT 'radar'",
    "ALTER TABLE drafts ADD COLUMN ereignis_datum TEXT",
    "CREATE INDEX IF NOT EXISTS stories_herkunft ON stories(herkunft, ereignis_datum)",
    "CREATE INDEX IF NOT EXISTS drafts_herkunft ON drafts(herkunft, created_at)",
]

# Stand eines Entwurfs: zählt bei jeder Änderung am Inhalt (Text, Bild, Nachweis …) hoch. Die Freigabe im Cockpit
# greift nur, wenn der Stand noch der ist, den die Seite gezeigt hat (Bedingung im selben UPDATE).
DRAFT_INHALT = ('typ', 'quelle_name', 'quelle_url', 'quelle_datum', 'quelle_sprache', 'weitere_quellen', 'quelle_bild', 'relevanz', 'begruendung', 'dach_bezug', 'ort', 'kategorie', 'titel', 'teaser', 'inhalt_html', 'schlagworte', 'seo_titel', 'meta_beschreibung', 'bild_datei', 'bild_credit', 'bild_alt', 'bild_suchbegriff', 'bild_origin', 'bild_thema', 'bild_prompt', 'event_datum', 'event_ort', 'ticket_url', 'fakten_json', 'hinweise', 'story_id', 'herkunft', 'ereignis_datum')
V6 = [
    "ALTER TABLE drafts ADD COLUMN stand INTEGER NOT NULL DEFAULT 0",
    "CREATE TRIGGER IF NOT EXISTS drafts_stand AFTER UPDATE OF " + ", ".join(DRAFT_INHALT) + " ON drafts "
    "BEGIN UPDATE drafts SET stand = stand + 1 WHERE id = NEW.id; END",
]
# Letzter Abruf mit Teilausfall: zählt für den Takt (interval_minutes) wie last_ok, ohne als Erfolg zu gelten
V7 = ["ALTER TABLE source_status ADD COLUMN last_try TEXT"]
# F4 (Spezifikation datenmodell.md §15): Social-Beiträge je WordPress-Beitrag und Kanal (höchstens einmal, R7),
# Startmarke gegen den Altbestand (R9) und die Fassungen des Regelwerks (Fassung 1 steht in social/regelwerk.toml).
V8 = [
    """CREATE TABLE IF NOT EXISTS social_beitraege (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wp_post_id INTEGER NOT NULL,
        quelle_typ TEXT NOT NULL,               -- beitrag | termin
        kanal TEXT NOT NULL,                    -- instagram | facebook | whatsapp
        status TEXT NOT NULL,                   -- von_hand | karenz | gestoppt | geplant | wird_gesendet | unklar |
                                                -- veroeffentlicht | trocken | pausiert | verworfen | entwurf | gepostet
        regel_fassung TEXT NOT NULL,
        regelpruefung TEXT NOT NULL DEFAULT '{}', -- JSON je Regel: ergebnis (erfuellt | verletzt | unklar), grund
        titel TEXT, rubrik TEXT, quelle_datum TEXT, event_datum TEXT,
        text TEXT NOT NULL DEFAULT '', hashtags TEXT NOT NULL DEFAULT '[]', link TEXT NOT NULL DEFAULT '',
        bild_datei TEXT, bild_art TEXT,         -- foto | karte
        asset_id INTEGER, ki_hinweis INTEGER NOT NULL DEFAULT 0, bild_url TEXT,
        karenz_bis TEXT, geplant_fuer TEXT, wartet_grund TEXT, sende_at TEXT,
        container_id TEXT, container_at TEXT, versuche INTEGER NOT NULL DEFAULT 0,
        modus TEXT, nutzlast TEXT,              -- trocken | live; Aufrufe an Meta ohne Zugangsdaten
        veroeffentlicht_at TEXT, meta_id TEXT, meta_link TEXT, fehler TEXT,
        gepostet_von TEXT, gepostet_at TEXT, entschieden_von TEXT, entscheidung TEXT,
        erkannt_at TEXT NOT NULL, aktualisiert TEXT NOT NULL,
        UNIQUE(wp_post_id, kanal))""",
    "CREATE INDEX IF NOT EXISTS social_status ON social_beitraege(kanal, status)",
    "CREATE INDEX IF NOT EXISTS social_sende ON social_beitraege(kanal, sende_at)",
    "CREATE TABLE IF NOT EXISTS social_stand (schluessel TEXT PRIMARY KEY, wert TEXT, gesetzt TEXT)",
    """CREATE TABLE IF NOT EXISTS social_regelwerk (
        fassung INTEGER PRIMARY KEY, inhalt TEXT NOT NULL, erstellt TEXT NOT NULL, von TEXT NOT NULL,
        freigegeben_von TEXT, freigegeben_at TEXT)""",
]
# V9: Lizenz-Datensatz je Bild (docs/spezifikation/bilder-und-lizenzen.md, Abschnitt 3.1). `umfang` bleibt die Spalte
# aus V2, gilt ab jetzt als kommagetrennte Menge aus website, social, print (`lizenz.umfang_text`); Altbestand mit
# Freitext gilt als unvollständig, bis die Nachführung oder die Redaktion den Datensatz ergänzt.
V9 = [
    "ALTER TABLE assets ADD COLUMN urheber TEXT",
    "ALTER TABLE assets ADD COLUMN lizenz_kuerzel TEXT",      # Positivliste lizenz.KUERZEL (eigen, cc-by-4.0 …)
    "ALTER TABLE assets ADD COLUMN lizenz_url TEXT",
    "ALTER TABLE assets ADD COLUMN bild_url TEXT",            # Adresse der abgerufenen Bilddatei
    "ALTER TABLE assets ADD COLUMN bearbeitung TEXT",         # keine | zugeschnitten | eingepasst | Logo-Leiste | KI-Hinweis
    "ALTER TABLE assets ADD COLUMN beleg TEXT",               # wie die Lizenz geprüft wurde (Abruf, Register, Datei)
    "ALTER TABLE assets ADD COLUMN geprueft_von TEXT",        # dienst | agent:<name> | Benutzername
    "ALTER TABLE assets ADD COLUMN geprueft_am TEXT",
    "ALTER TABLE assets ADD COLUMN ki_modell TEXT",
    "ALTER TABLE assets ADD COLUMN prompt_hash TEXT",
    "ALTER TABLE assets ADD COLUMN alt TEXT",
    "ALTER TABLE assets ADD COLUMN fokus TEXT",               # x,y in Prozent
    "CREATE INDEX IF NOT EXISTS assets_draft ON assets(draft_id, datei)",
]
# V11: Eingang (Festlegung F1) – abgeholte Einsendungen der Website mit Status, Hinweisen des Agenten, Entwurf und
# Notiz der Redaktion; `wp_status` ist der zuletzt von WordPress bestätigte Status (Abgleich nach unklarem Ausgang).
# Personendaten (name, email, telefon) nur hier; Löschung 90 Tage nach Abschluss, Spam nach 7 Tagen, auf der Website
# nicht mehr vorhanden (wp_status „fehlt“) nach 30 Tagen (eingang.loeschen). `entwurf` hält JSON {"regeln": Entwurf aus
# den Feldern, "modell": geprüfter Vorschlag oder null}; `wp_status` kann zusätzlich „abgewiesen“ (dauerhafte 4xx) sein.
# 10 bleibt frei (die Recherche braucht keine Migration); V12 holt V8 und V9 für frühe V11-Datenbanken nach.
V11 = [
    """CREATE TABLE IF NOT EXISTS einsendungen (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wp_id INTEGER NOT NULL UNIQUE,          -- id auf der Website (Cursor)
        vorgangsnummer TEXT NOT NULL UNIQUE,    -- T261113-K7M3Q
        art TEXT NOT NULL,                      -- event | beitrag | kooperation | werbung | kontakt
        status TEXT NOT NULL DEFAULT 'abgeholt',-- abgeholt | vorbereitet | uebernommen | erledigt | abgelehnt | spam
        wp_status TEXT,                         -- zuletzt bestätigt: eingegangen | abgeholt | Abschluss | fehlt
        eingang_at TEXT, abgeholt_at TEXT NOT NULL, vorbereitet_at TEXT, abgeschlossen_at TEXT,
        name TEXT, email TEXT, telefon TEXT,
        einwilligung INTEGER NOT NULL DEFAULT 0, einwilligung_fassung TEXT,
        felder TEXT NOT NULL DEFAULT '{}',      -- JSON je Art
        bild TEXT,                              -- JSON: typ, groesse, sha256, recht_bestaetigt (ohne Datei)
        zusammenfassung TEXT,
        hinweise TEXT NOT NULL DEFAULT '[]',    -- JSON-Liste
        dublette_von TEXT,                      -- story:12 | entwurf:5 | einsendung:T…
        entwurf TEXT,                           -- JSON: titel, teaser, absaetze, quelle (regeln | modell)
        entwurf_id INTEGER,                     -- Entwurf nach „übernehmen“
        notiz TEXT, bearbeitet_von TEXT,
        versuche INTEGER NOT NULL DEFAULT 0,
        aktualisiert TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS einsendungen_status ON einsendungen(status, eingang_at)",
    "CREATE TABLE IF NOT EXISTS eingang_stand (schluessel TEXT PRIMARY KEY, wert TEXT)",  # Cursor der Abholung
]
# V12: Datenbanken, die V11 vor V8 und V9 bekommen haben (Eingang-Zweig bis 5aab944, user_version 11), holen Social
# und Lizenzen nach. Alles idempotent: CREATE … IF NOT EXISTS, ADD COLUMN wird übersprungen, wenn die Spalte da ist.
V12 = [*V8, *V9]
# V13: Verzeichnis (Festlegung F2, datenmodell.md §13) – abgeholte Verzeichnis-Einsendungen mit den Befunden der
# Website (`regeln`), der Prüfung des Agenten (`pruefung`), dem gelesenen Eintrag für alt/neu (`alt`, `alt_stand`) und
# der Entscheidung. Personendaten (einsender_name, einsender_email, anmerkung) nur hier; Löschung 90 Tage nach Eingang
# wie auf der Website (verzeichnis.loeschen). `wp_status` ist der zuletzt von WordPress bestätigte Status.
V13 = [
    """CREATE TABLE IF NOT EXISTS verzeichnis_einsendungen (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wp_id INTEGER NOT NULL UNIQUE,          -- id auf der Website (Cursor)
        vorgangsnummer TEXT NOT NULL UNIQUE,    -- V261114-K7M3Q
        typ TEXT NOT NULL,                      -- neu | aenderung | entfernen
        eintrag_id INTEGER NOT NULL DEFAULT 0,  -- betroffener Eintrag (Änderung, Entfernen; nach Freigabe auch neu)
        status TEXT NOT NULL DEFAULT 'abgeholt',-- abgeholt | geprueft | freigegeben | abgelehnt
        wp_status TEXT,                         -- zuletzt bestätigt: neu | geprueft | freigegeben | abgelehnt | fehlt
        eingang_at TEXT, abgeholt_at TEXT NOT NULL, geprueft_at TEXT, abgeschlossen_at TEXT,
        einsender_name TEXT, einsender_email TEXT, berechtigung TEXT,
        einwilligung INTEGER NOT NULL DEFAULT 0, einwilligung_fassung TEXT,
        felder TEXT NOT NULL DEFAULT '{}',      -- JSON je Feld {wert, oeffentlich}
        anmerkung TEXT,
        regeln TEXT NOT NULL DEFAULT '{}',      -- JSON: Befunde der Website (fehlt, formfehler, dubletten)
        pruefung TEXT,                          -- JSON: Prüfung des Agenten (wie an WordPress gemeldet)
        alt TEXT, alt_stand TEXT, alt_status TEXT, -- gelesener Eintrag (Felder JSON), Prüfsumme, Status
        entscheidung TEXT,                      -- JSON: Aktion, Felder, wer
        hinweise TEXT NOT NULL DEFAULT '[]',    -- JSON-Liste: Vermerke aus dem Abgleich mit der Website
        bearbeitet_von TEXT, versuche INTEGER NOT NULL DEFAULT 0,
        aktualisiert TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS vz_einsendungen_status ON verzeichnis_einsendungen(status, eingang_at)",
    "CREATE TABLE IF NOT EXISTS verzeichnis_stand (schluessel TEXT PRIMARY KEY, wert TEXT)",  # Cursor der Abholung
]
# V14: Originalmaße des Bildes im Lizenz-Datensatz (Übergabe 6b, 6e e): Breite und Höhe der Datei, wie der Radar sie
# abgerufen bzw. erzeugt hat (nach EXIF-Drehung), vor dem Zuschnitt auf 1200×675. Daran erkennt das Theme
# „zugeschnitten“. Leer, wo der Radar die Maße nicht kennt (Altbestand).
V14 = [
    "ALTER TABLE assets ADD COLUMN original_breite INTEGER",
    "ALTER TABLE assets ADD COLUMN original_hoehe INTEGER",
]
# V15: Post-Paket je Social-Zeile (Übergabe Abschnitt 1 und 2): JSON {form, bilder[{rolle, nr, datei, groesse,
# automatisch}], hinweis}. Instagram trägt Feed, bei langen Beiträgen die Karussell-Folien und die Story (beide nur von
# Hand, Regelwerk Fassung 1), WhatsApp das Kanalbild.
V15 = [
    "ALTER TABLE social_beitraege ADD COLUMN paket TEXT",
]
# V16: Index für die Tagesgrenze der KI-Bilder (RADAR_KI_BILDER_TAG, bilder.ki_bilder_heute zählt je Herkunft und
# Erstellzeit, auch in der Schreibtransaktion des Wegs „symbolbild“). Nur additiv.
V16 = [
    "CREATE INDEX IF NOT EXISTS assets_herkunft_erstellt ON assets(herkunft, erstellt)",
]
# V17: Autopilot (Festlegung Autopilot, Ja von Luis 18.12.2026): je Entwurf der Stand der Selbst-Freigabe – vorgemerkt
# („geht um HH:MM automatisch raus“), wartet (Gründe A1–A7), freigegeben, beim Menschen – und die Startmarke (Entwürfe
# bis zu dieser Nummer sind Altbestand und bleiben von Hand). Nur additiv.
V17 = [
    """CREATE TABLE IF NOT EXISTS autopilot (
        draft_id INTEGER PRIMARY KEY,
        zustand TEXT NOT NULL,                  -- vorgemerkt | wartet | freigegeben | beim_menschen
        stand INTEGER,                          -- Stand des Entwurfs beim Vormerken
        faellig_at TEXT,                        -- geht um … automatisch raus (UTC)
        gruende TEXT NOT NULL DEFAULT '[]',     -- JSON: verletzte Regeln („wartet auf Freigabe: …“)
        regel_fassung TEXT,
        geprueft_at TEXT NOT NULL,
        vorgemerkt_at TEXT,
        freigegeben_at TEXT)""",
    "CREATE INDEX IF NOT EXISTS autopilot_zustand ON autopilot(zustand, faellig_at)",
    "CREATE TABLE IF NOT EXISTS autopilot_stand (schluessel TEXT PRIMARY KEY, wert TEXT, gesetzt TEXT)",
]
# V18: Fundspeicher (Person, 28.12.2026: „jeden Fund festhalten“): Meldungen, die am Tageslimit keine Story wurden, samt der
# ganzen Meldung (JSON), damit sie an einem späteren Tag drankommen. Nur additiv.
V18 = [
    """CREATE TABLE IF NOT EXISTS funde (
        uid TEXT PRIMARY KEY,
        art TEXT NOT NULL,                      -- tageslimit | grauzone
        status TEXT NOT NULL DEFAULT 'offen',   -- offen | erledigt (verarbeitet, siehe seen) | abgelaufen
        titel TEXT, url TEXT, quelle TEXT, kind TEXT NOT NULL,
        veroeffentlicht TEXT NOT NULL,          -- UTC
        meldung TEXT NOT NULL,                  -- NewsItem als JSON
        erstellt TEXT NOT NULL, aktualisiert TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS funde_status ON funde(status, veroeffentlicht)",
]
# V19: Zustand des Betriebs (Störung der Modell-API, Lebenszeichen des Workers) und Meldungen des Wächters. Nur additiv.
V19 = [
    "CREATE TABLE IF NOT EXISTS zustand (schluessel TEXT PRIMARY KEY, wert TEXT NOT NULL, gesetzt TEXT NOT NULL)",
    """CREATE TABLE IF NOT EXISTS waechter_meldungen (
        id TEXT PRIMARY KEY,                    -- Kennung des Problems (waechter.py), je Problem eine Zeile
        stufe TEXT NOT NULL,                    -- stillstand | warnung
        titel TEXT NOT NULL, text TEXT NOT NULL, handgriff TEXT NOT NULL DEFAULT '',
        seit TEXT NOT NULL, zuletzt TEXT NOT NULL,
        gemeldet TEXT,                          -- letzte zugestellte Nachricht an den Webhook
        behoben TEXT)""",
]
# V20: Startseite des Verlags zu einem Treffer von Google News (agents/verlag.py sucht dort den Originalartikel).
V20 = ["ALTER TABLE source_documents ADD COLUMN verlag_url TEXT NOT NULL DEFAULT ''"]
# V21: Was in Artikeln steht, deren Überschrift kein Stichwort nennt (agents/fundstelle.py); 14 Tage aufbewahrt.
V21 = ["CREATE TABLE IF NOT EXISTS fundstellen (uid TEXT PRIMARY KEY, url TEXT NOT NULL, anriss TEXT NOT NULL, "
       "ts TEXT NOT NULL)",
       # „Gibt es zu dieser Story schon einen Beitrag?“ – ohne Index nach einem Jahr 3 Sekunden je Quellenseite
       "CREATE INDEX IF NOT EXISTS drafts_story ON drafts(story_id)"]
# Verstummte Quellen (01.01.2027): wann zuletzt wirklich etwas kam und seit wann wir die Quelle abrufen
V22 = ["ALTER TABLE source_status ADD COLUMN last_treffer TEXT", "ALTER TABLE source_status ADD COLUMN erster_ok TEXT",
       "UPDATE source_status SET last_treffer = last_ok WHERE last_count > 0"]
# V23: je weiterer Quelle einer Aussage ihr eigenes wörtliches Stück (JSON, factcheck.support)
V23 = ["ALTER TABLE claims ADD COLUMN weitere_fundstellen TEXT"]
MIGRATIONS: dict[int, list[str]] = {2: V2, 3: V3, 4: V4, 5: V5, 6: V6, 7: V7, 8: V8, 9: V9, 11: V11, 12: V12, 13: V13,
                                    14: V14, 15: V15, 16: V16, 17: V17, 18: V18, 19: V19,
                                    20: V20, 21: V21, 22: V22, 23: V23}
LATEST = max(MIGRATIONS)


def _columns(db: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in db.execute(f"PRAGMA table_info({table})")}


def _version(db: sqlite3.Connection) -> int:
    return db.execute("PRAGMA user_version").fetchone()[0] or 1


def apply(db: sqlite3.Connection) -> int:
    """Wendet alle ausstehenden Migrationen an und gibt die neue Version zurück.

    Jede Version läuft in einer Schreibtransaktion (BEGIN IMMEDIATE) und liest die Version darin neu: Starten Cockpit,
    Worker und Scan gleichzeitig, migriert genau einer, die anderen warten (busy_timeout) und finden nichts mehr zu tun.
    """
    version = _version(db)
    for target in sorted(v for v in MIGRATIONS if v > version):
        if db.in_transaction:
            db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            if _version(db) >= target:  # ein anderer Prozess war schneller
                db.commit()
                version = _version(db)
                continue
            for sql in MIGRATIONS[target]:
                stripped = " ".join(sql.split())
                if stripped.upper().startswith("ALTER TABLE") and " ADD COLUMN " in stripped.upper():
                    parts = stripped.split()
                    table, column = parts[2], parts[5]
                    if column in _columns(db, table):
                        continue
                db.execute(sql)
            db.execute(f"PRAGMA user_version = {int(target)}")
            db.commit()
        except BaseException:
            db.rollback()
            raise
        version = target
    return version
