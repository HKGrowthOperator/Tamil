"""Redeploy mitten in der Arbeit: nichts bleibt liegen, kein Versuch geht verloren, kein Schritt fehlt."""

import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest

from news_radar.store import Store
from news_radar.workflow import jobs, repo


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "radar.sqlite") as st:
        yield st


def _story(store):
    return repo.story_anlegen(store, typ="news", titel="Tamilischer Chor in Köln", kategorie="community")


def test_abschluss_und_folgeschritte_gelten_nur_zusammen(store, monkeypatch):
    jobs.einreihen(store, _story(store), "recherche")
    job = jobs.naechster(store, "worker-0@a")
    with monkeypatch.context() as m:
        m.setattr(jobs, "einreihen", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt))
        with pytest.raises(KeyboardInterrupt):
            jobs.abschliessen(store, job, [("gate", {})])
    assert [j["status"] for j in jobs.liste(store)] == ["laeuft"]
    assert jobs.abschliessen(store, job, [("gate", {})])
    assert {(j["schritt"], j["status"]) for j in jobs.liste(store)} == {("recherche", "fertig"), ("gate", "offen")}
    assert not jobs.abschliessen(store, job, [("gate", {"runde": 2})]) and len(jobs.liste(store)) == 2


def test_freigeben_nur_die_eigenen(store):
    for _ in range(2):
        jobs.einreihen(store, _story(store), "recherche")
    alt, neu = jobs.naechster(store, "worker-0@alt"), jobs.naechster(store, "worker-0@neu")
    assert jobs.freigeben(store, "alt") == 1
    stand = {j["id"]: (j["status"], j["versuche"]) for j in jobs.liste(store)}
    assert stand == {alt["id"]: ("offen", 0), neu["id"]: ("laeuft", 1)}


def test_sigterm_gibt_laufende_jobs_sofort_zurueck(store, tmp_path):
    jobs.einreihen(store, _story(store), "recherche")
    programm = textwrap.dedent(f"""
        import time, pathlib
        from news_radar.config import load_settings
        from news_radar.workflow import orchestrator
        s = load_settings(); s.data_dir = pathlib.Path({str(tmp_path)!r})
        orchestrator.SCHRITTE["recherche"] = lambda ctx, job: time.sleep(60) or []
        orchestrator.worker(s, parallel=2, client_factory=lambda: object())
    """)
    p = subprocess.Popen([sys.executable, "-c", programm], env={**os.environ, "PYTHONPATH": os.getcwd()})
    try:
        ende = time.monotonic() + 20
        while jobs.liste(store)[0]["status"] != "laeuft" and time.monotonic() < ende:
            time.sleep(0.1)
        p.send_signal(signal.SIGTERM)
        p.wait(timeout=10)
    finally:
        p.kill()
    job = jobs.liste(store)[0]
    assert (job["status"], job["versuche"], job["fehler"]) == ("offen", 0, "Dienst neu gestartet")


def test_dreimal_abgebrochen_steht_auch_an_der_story(store):
    sid = _story(store)
    jobs.einreihen(store, sid, "recherche")
    for _ in range(3):
        assert repo.story(store, sid)["status"] != "fehler"
        jobs.naechster(store, "w")
        store._write("UPDATE workflow_jobs SET deadline = '2000-01-01'")
        jobs.aufraeumen(store)
    assert jobs.liste(store)[0]["status"] == "tot" and repo.story(store, sid)["status"] == "fehler"
