"""NFC-Hüte für Reachy Mini (0.59): Simulator per Knopf und Sprache, am Gerät über Pollens Leser."""

import asyncio
from types import SimpleNamespace

from duckpilot.backends.reachy import ReachyMiniDaemon, ReachyMiniSim
from duckpilot.brain.tools_zubehoer import hut_befehl
from duckpilot.huete import FREMD, HUETE, hut_aus_tag, hut_prompt
from duckpilot.server.routes.zubehoer import ZubehoerDienst


def test_drei_huete_mit_pollens_figuren():
    assert {h["figur"] for h in HUETE.values()} == {"Chef Bot Appétit", "Queen Antennette", "Captain Circuit"}


def test_tag_erkennen_und_fremde_karten_vergessen():
    assert hut_aus_tag(None) is None
    assert hut_aus_tag({"present": False}) is None
    assert hut_aus_tag({"present": True, "content": "personality: Queen Antennette"}) == "krone"
    assert hut_aus_tag({"present": True, "records": [{"kind": "text", "value": "captain circuit"}]}) == "pirat"
    # Bank- oder Fahrkarte: nur „fremd“, keine Seriennummer, kein Inhalt
    fremd = hut_aus_tag({"present": True, "uid": "04A1B2C3", "content": "irgendwas"})
    assert fremd == FREMD


def test_simulator_hut_auf_und_ab():
    sim = ReachyMiniSim(realtime=False, seed=1)
    assert "huete" in sim.eigenschaften()
    assert sim.state().zubehoer == {}
    assert not sim.hut_aufsetzen("zylinder").accepted
    r = sim.hut_aufsetzen("koch")
    assert r.accepted and "Chef Bot Appétit" in r.reason
    assert sim.state().zubehoer == {"hut": "koch"}
    assert "Chef Bot Appétit" in hut_prompt(sim.state().zubehoer)
    assert "Sicherheitsregeln" in hut_prompt(sim.state().zubehoer)
    assert sim.hut_aufsetzen(None).accepted
    assert sim.state().zubehoer == {} and hut_prompt({}) == ""


def test_echter_reachy_hut_setzt_der_mensch_auf():
    be = ReachyMiniDaemon()
    assert "huete" not in be.eigenschaften()              # ohne Leser keine Hüte
    assert not be.hut_aufsetzen("krone").accepted

    async def rufen(methode, pfad, body=None):
        if pfad == "/api/nfc/status":
            return {"connected": True, "enabled": True}
        return {"present": True, "uid": "04AABBCC", "content": "Captain Circuit"}

    be._rufen = rufen
    asyncio.run(be._hut_lesen())
    assert "huete" in be.eigenschaften()
    assert be.state().zubehoer == {"hut": "pirat"}

    async def ohne_leser(methode, pfad, body=None):
        raise OSError("503")

    be._rufen = ohne_leser
    asyncio.run(be._hut_lesen())
    assert "huete" not in be.eigenschaften() and be.state().zubehoer == {}


def test_saetze_ohne_sprachmodell():
    assert hut_befehl("Setz die Krone auf") == {"aktion": "aufsetzen", "hut": "krone"}
    assert hut_befehl("Hut ab") == {"aktion": "absetzen"}
    assert hut_befehl("welchen Hut hast du auf?") == {"aktion": "welcher"}
    assert hut_befehl("setz dich auf das Sofa") is None


def test_zubehoer_seite_zeigt_huete_nur_reachy():
    sim = ReachyMiniSim(realtime=False, seed=1)
    d = ZubehoerDienst.__new__(ZubehoerDienst)
    d.rt = SimpleNamespace(backend=sim)
    h = d.huete()
    assert h["von_hand"] and [x["id"] for x in h["liste"]] == ["koch", "krone", "pirat"]
    r = d.hut("pirat")
    assert r["ok"] and r["huete"]["hut"] == "pirat"
    assert d.hut(None)["huete"]["hut"] is None
