"""Claude.call() mit dem echten Anthropic-SDK, aber ohne Netz: Der Transport antwortet wie die API. Alle anderen Tests
ersetzen den Client ganz; ein Parameter, den das SDK nicht mehr kennt, fiele sonst erst beim ersten echten Beitrag auf."""

import json

import pytest

anthropic = pytest.importorskip("anthropic")
httpx2 = pytest.importorskip("httpx2")

from news_radar.config import load_settings  # noqa: E402
from news_radar.store import Store  # noqa: E402
from news_radar.workflow import models, stoerung  # noqa: E402
from news_radar.workflow.providers import EFFORT, MAX_TOKENS, Claude, schema_fuer  # noqa: E402

# Was die Schnittstelle für feste Antwortformen annimmt; Längen- und Zahlengrenzen lehnt sie ab
ERLAUBT = {"type", "properties", "required", "additionalProperties", "items", "enum", "const", "description", "$defs",
           "$ref", "anyOf"}
ERGEBNISSE = [models.SignalErgebnis, models.ClusterErgebnis, models.RechercheErgebnis, models.FaktencheckErgebnis,
              models.TextErgebnis, models.LektoratErgebnis, models.SeoErgebnis, models.StoryPruefung,
              models.EntwurfPruefung]


@pytest.fixture
def settings(tmp_path):
    s = load_settings()
    s.data_dir = tmp_path
    return s


def _nachricht(**neu):
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "stop_reason": "end_turn",
            "stop_sequence": None, "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                                               {"type": "text", "text": json.dumps({"entscheidungen": []})}],
            "usage": {"input_tokens": 1000, "output_tokens": 100, "cache_creation_input_tokens": 0,
                      "cache_read_input_tokens": 0}, **neu}


def _claude(settings, store, antworten):
    gesehen = []

    def transport(request):
        gesehen.append((request, json.loads(request.content)))
        status, koerper = antworten[min(len(gesehen), len(antworten)) - 1]
        return httpx2.Response(status, json=koerper, headers={"request-id": "req_1"})

    client = anthropic.Anthropic(api_key="test", max_retries=0, timeout=600, http_client=anthropic.DefaultHttpxClient(
        transport=httpx2.MockTransport(transport)))
    return Claude(settings, store, client=client), gesehen


def _fehler(status, art, text):
    return status, {"type": "error", "error": {"type": art, "message": text}}


def test_jede_rolle_geht_durch_das_echte_sdk(settings):
    with Store(settings.db_path) as store:
        claude, gesehen = _claude(settings, store, [(200, _nachricht())])
        for rolle in EFFORT:
            a = claude.call(rolle, "System", "Daten", models.ClusterErgebnis)
            assert a.ok and a.kosten_usd > 0, rolle
            request, k = gesehen[-1]
            assert k["model"] == settings.modell_fuer(rolle) and k["max_tokens"] == MAX_TOKENS[rolle]
            assert not {"temperature", "top_p", "top_k", "tools", "thinking"} & k.keys()
            ersatz = not k["model"].startswith("claude-haiku")
            assert (k.get("fallbacks") == "default") is ersatz
            assert ("server-side-fallback" in request.headers.get("anthropic-beta", "")) is ersatz
        assert claude.call("text", "S", "U", models.ClusterErgebnis, max_tokens=32000).ok  # ohne „Streaming nötig“


def test_schemas_ohne_abgelehnte_schluesselwoerter():
    def pruefen(node, pfad):
        if isinstance(node, list):
            for n in node:
                pruefen(n, pfad)
        elif isinstance(node, dict):
            for k, v in node.items():
                namen = pfad and pfad[-1] in ("properties", "$defs")
                assert namen or k in ERLAUBT, f"{'/'.join(pfad)}: {k}"
                pruefen(v, [*pfad, "" if namen else k])
            if node.get("type") == "object":
                assert node.get("additionalProperties") is False, pfad  # ein freies dict käme leer zurück

    for modell in ERGEBNISSE:
        pruefen(schema_fuer(modell, "x"), [modell.__name__])


def test_antworten_ohne_ergebnis(settings):
    with Store(settings.db_path) as store:
        claude, _ = _claude(settings, store, [
            (200, _nachricht(stop_reason="schema_enforcement_failed")),
            (200, _nachricht(stop_reason="refusal", content=[], stop_details={
                "type": "refusal", "category": "cyber", "explanation": "…"})),
            (200, _nachricht(stop_reason="max_tokens"))])
        status = [claude.call("cluster", "S", "U", models.ClusterErgebnis) for _ in range(3)]
        assert [a.status for a in status] == ["ungueltig", "abgelehnt", "abgeschnitten"]
        assert "cyber" in status[1].hinweis


@pytest.mark.parametrize("antwort,art", [
    (_fehler(401, "authentication_error", "invalid x-api-key"), "zugang"),
    (_fehler(400, "invalid_request_error", "Your credit balance is too low to access the Anthropic API."), "zugang"),
    (_fehler(404, "not_found_error", "model: claude-x"), "zugang"),
    (_fehler(429, "rate_limit_error", "langsamer"), "ueberlast"),
    (_fehler(529, "overloaded_error", "Overloaded"), "ueberlast")])
def test_echte_fehlerklassen_pausieren(settings, antwort, art):
    with Store(settings.db_path) as store:
        claude, _ = _claude(settings, store, [antwort])
        with pytest.raises(stoerung.ApiStoerung) as e:
            claude.call("cluster", "S", "U", models.ClusterErgebnis)
        assert e.value.art == art


def test_reihenweise_ungueltige_anfragen_pausieren_statt_storys_zu_verbrauchen(settings):
    with Store(settings.db_path) as store:
        claude, gesehen = _claude(settings, store, [_fehler(400, "invalid_request_error", "effort: unknown field")])
        for job in (1, 1):  # dieselbe Aufgabe: liegt vielleicht nur an ihr
            with pytest.raises(anthropic.BadRequestError):
                claude.call("recherche", "S", "U", models.ClusterErgebnis, job_id=job)
        with pytest.raises(stoerung.ApiStoerung) as e:
            claude.call("recherche", "S", "U", models.ClusterErgebnis, job_id=2)
        assert e.value.art == "zugang" and "effort: unknown field" in str(e.value)
        with pytest.raises(stoerung.ApiStoerung):
            claude.call("recherche", "S", "U", models.ClusterErgebnis, job_id=3)
        assert len(gesehen) == 3  # in der Pause geht nichts hinaus
