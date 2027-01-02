"""Abnahmetest T5 (Vertrag B5): Werbebuchung mit erfolgreichem und mit fehlgeschlagenem Checkout. Stripe ist nachgestellt;
Einzelheiten der Buchung prüft test_werbung.py."""

import secrets

import requests
from test_werbung import _zur_zahlung, wb  # noqa: F401 – Fixture


def _meldung(b: dict, art: str) -> dict:
    return {"id": "evt_test_" + secrets.token_hex(6), "type": f"checkout.session.{art}",
            "data": {"object": {"id": b["stripe_session"], "client_reference_id": b["nummer"], "payment_status": "unpaid"}}}


def test_t5_erfolgreicher_checkout(wb):  # noqa: F811
    s = requests.Session()
    b = _zur_zahlung(wb, s)
    wb.stripe_bezahlt(b["stripe_session"])
    assert wb.webhook(wb.bezahlt_meldung(b)).json()["ergebnis"] == "bezahlt"
    html = s.get(f"{wb.seite}?wb=rueckkehr&nummer={b['nummer']}&session_id={b['stripe_session']}", timeout=30).text
    assert "bezahlt, in Prüfung" in html and len(wb.tage("sidebar")) == 7


def test_t5_abgelehnte_zahlung_gibt_die_tage_frei_und_erlaubt_eine_neue_buchung(wb):  # noqa: F811
    """Lastschrift oder Überweisung, die Stripe erst später ablehnt: nichts erscheint, die Tage sind wieder buchbar."""
    s = requests.Session()
    b = _zur_zahlung(wb, s)
    assert wb.webhook(_meldung(b, "async_payment_failed")).status_code == 200
    stand = wb.buchung(b["nummer"])
    assert stand["zahlung"] == "fehlgeschlagen" and stand["pruefung"] != "freigegeben" and wb.tage("sidebar") == []
    zweite = _zur_zahlung(wb, requests.Session())
    assert zweite["nummer"] != b["nummer"] and len(wb.tage("sidebar")) == 7
