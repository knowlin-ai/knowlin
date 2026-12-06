"""Werkzeug „zubehoer“ (seit 0.47, Zubehör der Microduck): Rollen anklemmen, geduckt fahren, Arena-Rennen und das
NFC-Polaroid („wovon träumt sie?“). Teil von `ToolRunner` (Mixin).

Nur für Körper, deren Profil das Zubehör nennt (`Koerper.zubehoer`) und die es im Simulator können – im Physikmodell
gibt es noch keine Rollen (`fehlt_dem_koerper`). `self.zubehoer_dienst` setzt die Laufzeit (Rennen und Polaroid
laufen über den Server, damit Fenster und Stimme dasselbe zeigen).
"""

from __future__ import annotations

import re
from typing import Any

ZUBEHOER_TOOL = {
    "name": "zubehoer",
    "description": "Zubehör der Microduck (einfacher Simulator): rollen_an / rollen_ab = Rollen an die Füße klemmen "
    "oder abnehmen (nur im Stand; mit Rollen schneller, rollt nach, kein Seitwärts, keine Tricks am Boden); ducken / "
    "aufrichten = geduckt noch schneller fahren; rennen = eine Runde Arena-Rennen durch die Tore mit Zeitmessung "
    "(selbst fahren); polaroid = das NFC-Polaroid zeigt, wovon sie träumt (aus dem Tag). Sag ehrlich, was geklappt hat.",
    "input_schema": {"type": "object", "properties": {
        "aktion": {"type": "string", "enum": ["rollen_an", "rollen_ab", "ducken", "aufrichten", "rennen", "polaroid"]}},
        "required": ["aktion"]},
}

HUT_TOOL = {
    "name": "hut",
    "description": "NFC-Hüte von Reachy Mini (Pollens Zubehörpaket): Mit Hut wird er zur Figur auf dem Hut – Kochmütze = "
    "Chef Bot Appétit, Krone = Queen Antennette, Piratenhut = Captain Circuit; ohne Hut ist er wieder er selbst. "
    "aufsetzen mit hut (koch, krone, pirat), absetzen, oder welcher = was gerade auf dem Kopf ist. Aufsetzen geht nur im "
    "Simulator – am echten Reachy setzt der Mensch den Hut auf.",
    "input_schema": {"type": "object", "properties": {
        "aktion": {"type": "string", "enum": ["aufsetzen", "absetzen", "welcher"]},
        "hut": {"type": "string", "enum": ["koch", "krone", "pirat"]}},
        "required": ["aktion"]},
}
_HUT_WORTE = (("koch", r"koch\w*"), ("krone", r"krone"), ("pirat", r"pirat\w*"))

# Ohne Sprachmodell: kurze, eindeutige Sätze (kein „Rolle“ – das ist der Trick „roulade“)
_BEFEHLE: tuple[tuple[str, str], ...] = (
    (r"\b(rollen|rollschuhe?)\s+(ab|weg|abnehmen|runter)\b|\bnimm\b.*\brollen\b.*\bab\b", "rollen_ab"),
    (r"\b(rollen|rollschuhe?)\s+(an|dran|anklemmen|anlegen)\b|\bfahr\w*\s+rollschuh|\bklemm\w*\b.*\brollen\b", "rollen_an"),
    (r"\b(duck dich|ducken|geduckt)\b", "ducken"),
    (r"\b(richte? dich auf|aufrichten|aufrecht)\b", "aufrichten"),
    (r"\b(arena-?rennen|fahr\w* (ein|das) rennen|rennen fahren|zeitfahren)\b", "rennen"),
    (r"\bpolaroid\b|\bwovon\b.*\bträum", "polaroid"),
)


def hut_befehl(text: str) -> dict[str, Any] | None:
    """„Setz die Krone auf“, „Hut ab“, „welchen Hut hast du auf?“ → Eingabe für `hut`; sonst None."""
    t = " ".join((text or "").lower().split())
    if re.search(r"\bhut\s+ab\b|\b(nimm|setz)\w*\b.*\b(hut|mütze|krone)\b.*\bab\b", t):
        return {"aktion": "absetzen"}
    if re.search(r"\bwelche[nrs]?\s+hut\b|\bwas\s+hast du auf\b", t):
        return {"aktion": "welcher"}
    if re.search(r"\b(setz|zieh)\w*\b.*\bauf\b", t):
        for hut, wort in _HUT_WORTE:
            if re.search(rf"\b{wort}\b|\b{wort}(mütze|hut)\b", t):
                return {"aktion": "aufsetzen", "hut": hut}
    return None


def befehl(text: str) -> str | None:
    t = " ".join((text or "").lower().split())
    for muster, aktion in _BEFEHLE:
        if re.search(muster, t):
            return aktion
    return None


class ZubehoerWerkzeuge:
    def _hut(self, a: dict[str, Any]) -> dict[str, Any]:
        from ..huete import hut_text

        be = self.engine.backend
        aktion = str(a.get("aktion") or "")
        if aktion == "welcher":
            hut = getattr(be, "hut", None)
            return {"ok": True, "text": f"Auf dem Kopf: {hut_text(hut)}", "hut": hut}
        if aktion not in ("aufsetzen", "absetzen"):
            return {"ok": False, "fehler": "aktion: aufsetzen, absetzen oder welcher"}
        r = be.hut_aufsetzen(a.get("hut") if aktion == "aufsetzen" else None)
        return {"ok": r.accepted, "text": r.reason or "", **({} if r.accepted else {"fehler": r.reason})}

    async def _zubehoer(self, a: dict[str, Any]) -> dict[str, Any]:
        aktion = str(a.get("aktion") or "")
        be = self.engine.backend
        if aktion in ("rollen_an", "rollen_ab", "ducken", "aufrichten"):
            an = aktion != "rollen_ab"
            geduckt = {"ducken": True, "aufrichten": False}.get(aktion)
            if geduckt is not None:
                an = bool(getattr(be, "rollen", False))
                if not an:
                    return {"ok": False, "fehler": "Erst die Rollen anklemmen"}
            r = be.rollen_anlegen(an, geduckt)
            return {"ok": r.accepted, "text": r.reason or "", **({} if r.accepted else {"fehler": r.reason})}
        dienst = getattr(self, "zubehoer_dienst", None)
        if dienst is None:
            return {"ok": False, "fehler": "Rennen und Polaroid gibt es nur mit dem Knowlin-Server"}
        if aktion == "rennen":
            return await dienst.rennen_start(selbst=True)
        if aktion == "polaroid":
            return await dienst.polaroid(remote=False)
        return {"ok": False, "fehler": "aktion: rollen_an, rollen_ab, ducken, aufrichten, rennen oder polaroid"}

    async def _zubehoer_befehl(self, text: str) -> dict[str, Any] | None:
        """„Rollen an“, „fahr Rollschuh“, „Arena-Rennen“, „wovon träumst du?“, Hüte (Reachy) → Werkzeug; sonst None."""
        be = self.engine.backend
        hut = hut_befehl(text) if "huete" in be.eigenschaften() else None
        if hut is not None:                             # Reachy Mini mit Hüten (seit 0.59)
            return await self.run("hut", hut)
        aktion = befehl(text)
        if aktion is None:
            return None
        from .. import koerper

        profil = koerper.zu_zustand(getattr(be, "koerper_art", "") or koerper.holen("duckpilot").koerper_zustand)
        if not (profil and "rollen" in profil.zubehoer):   # andere Körper: kein Rollen-Zubehör – der Satz geht weiter
            return None
        return await self.run("zubehoer", {"aktion": aktion})       # im Physikmodell sagt `run`, warum nicht
