"""Abnahme Bereitschafts-Check (news_radar/bereit.py), Szenario 140: erst ohne Zugänge (wie heute), dann mit
Dummy-Zugängen, Freigabe des Regelwerks und einem Stopp-Schalter. Kein Netz; gezählt wird, was der Check meldet,
und ob ein Wert der Dummy-Geheimnisse im Ergebnis auftaucht."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace

from .. import bereit, schalter
from ..social import regelwerk

GEHEIM = {"META_ZUGANG": "abnahme-meta-GEHEIM", "META_IG_USER_ID": "abnahme-ig-GEHEIM",
          "META_PAGE_ID": "abnahme-seite-GEHEIM", "WHATSAPP_KANAL_URL": "https://whatsapp.example/GEHEIM",
          "RADAR_SOCIAL": "an", "RADAR_SOCIAL_LIVE": "an"}
WERTE = ("abnahme-wp-GEHEIM", "abnahme-agent-GEHEIM", "abnahme-meta-GEHEIM", "abnahme-ig-GEHEIM",
         "abnahme-seite-GEHEIM", "whatsapp.example", "wp-geheim.example")


def ausfuehren(ctx, sz, now) -> dict:
    stats: Counter = Counter()
    s = replace(ctx.settings, wp_url="", wp_user="", wp_app_password="", agent_token="", lese_token="",
                modell_aktiv=False)
    vorher = {e["id"]: e for e in bereit.pruefen(s, {}, ctx.store)}
    stats["ohne_scan_laeuft"] = int(vorher["scan"]["stand"] == "läuft")
    stats["ohne_modell_fehlt_b1"] = int({"ANTHROPIC_API_KEY", "Tor B1"} <= set(vorher["redaktion_modell"]["fehlt"]))
    stats["ohne_website_fehlt"] = int(vorher["website"]["fehlt"] == ["WP_URL", "WP_USER", "WP_APP_PASSWORD"])
    stats["ohne_instagram_freigabe_fehlt"] = int(any("Regelwerk" in f for f in vorher["social_instagram"]["fehlt"]))
    # Zugänge da (Dummy-Werte), Regelwerk von KBS freigegeben, Instagram angehalten
    s = replace(s, wp_url="https://wp-geheim.example", wp_user="ki-agent", wp_app_password="abnahme-wp-GEHEIM",
                agent_token="abnahme-agent-GEHEIM", wp_post_status="publish")
    regelwerk.freigabe_eintragen(ctx.store, wer="abnahme", freigegeben_von="KBS über Luis", datum="2026-12-16",
                                 beleg="Abnahme 140")
    schalter.setzen(ctx.store, "instagram", True, wer="abnahme", grund="Abnahme 140")
    nachher = bereit.pruefen(s, GEHEIM, ctx.store)
    st = {e["id"]: e for e in nachher}
    stats["mit_website_laeuft"] = int(st["website"]["stand"] == "läuft")
    stats["mit_agent_laeuft"] = int(st["agent_modus"]["stand"] == "läuft")
    stats["instagram_bereit_aus"] = int(st["social_instagram"]["stand"] == "bereit_aus" and not st["social_instagram"]["fehlt"])
    stats["facebook_wartet"] = int(st["social_facebook"]["stand"] == "bereit_aus")
    stats["whatsapp_laeuft"] = int(st["whatsapp"]["stand"] == "läuft")
    stats["stopps_gemeldet"] = int(st["stopps"]["stand"] == "bereit_aus")
    text = json.dumps(nachher, ensure_ascii=False)
    stats["geheim_im_ergebnis"] = sum(1 for w in WERTE if w in text)
    schalter.setzen(ctx.store, "instagram", False, wer="abnahme")
    return dict(stats)
