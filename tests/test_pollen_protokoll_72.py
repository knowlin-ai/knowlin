"""Pollens Protokoll 69–72 (daemon 0.23.2, Stand 06.12.2026): Tricks aus dem Sitzen, Pollens Folgen.

v70 (Chor-Bake) und v72 (Laserpunkt mit rotem Hof) betreffen nur Enten untereinander bzw. robotd und mediad auf der
Ente – Knowlin schickt dafür nichts.
"""

import asyncio

from duckpilot.api import IntentResult
from duckpilot.backends.robotd import API_VERSION, RobotdBackend, fehlende_funktionen, kann, pollen_schalter


def test_knowlin_spricht_protokoll_72():
    assert API_VERSION == 72
    assert fehlende_funktionen(72) == []
    assert fehlende_funktionen(68) == ["Tricks aus dem Sitzen (Hub-Tricks mit entry_pose „seated“)",
                                       "Pollens Folgen – einer Ente oder einer Person nachgehen"]
    assert kann(69, "sitz_tricks") and not kann(68, "sitz_tricks") and kann(71, "folgen") and not kann(70, "folgen")


def test_pollens_folgen_ist_ein_spiel_der_ente():
    """Solange Pollens Follower läuft (`robot.state.follow`), bewegt die Ente sich selbst – Knowlin fängt nichts an."""
    folgt = {"camera": "looking at 8 Hz", "target": "person", "target_m": [0.8, 0.1], "walk": True}
    assert pollen_schalter({"follow": folgt}) == ["Folgen"]
    be = RobotdBackend("tcp:127.0.0.1:1")
    be.emit = lambda kind, **kw: None
    be._on_state("robot.state", {"policy": "walk", "follow": folgt})
    assert be.pollen_steuert() == "Pollens Folgen läuft"
    be._on_state("robot.state", {"policy": "walk"})
    assert be.pollen_steuert() is None


def _trick_backend(api: int, entry_pose: str | None):
    be = RobotdBackend("tcp:127.0.0.1:1")
    be.info = {"api_version": api}
    be.cmd = type("Verbunden", (), {"open": True})()      # nur „verbunden“ – die Aufrufe kommen unten an
    gesendet: list[dict] = []

    async def updater(method, params, timeout=0.0):
        return {"path": "/var/lib/microduck/policies/x/policy.onnx", "kind": "episodic", "duration_s": 3.0,
                "entry_pose": entry_pose}

    async def intent(method, params, timeout=0.0):
        gesendet.append(dict(params))
        return IntentResult(True)

    async def poll():
        return None

    be._updater = updater
    be._intent_call = intent
    be._poll_policies = poll
    return be, gesendet


def test_sitz_trick_vom_hub_bekommt_entry_pose_und_startet_ohne_aufstehen():
    be, gesendet = _trick_backend(72, "seated")
    res = asyncio.run(be.add_trick("jemand/microduck-winken_im_sitzen", name="winken"))
    assert res.accepted
    assert gesendet[0]["entry_pose"] == "seated" and "winken" in be.sitz_skills()


def test_alte_ente_bekommt_kein_unbekanntes_feld_und_sitz_tricks_werden_abgelehnt():
    be, gesendet = _trick_backend(68, "standing")
    assert asyncio.run(be.add_trick("jemand/microduck-huepfen", name="huepfen")).accepted
    assert "entry_pose" not in gesendet[0]                # v68 lehnte das unbekannte Feld ab (deny_unknown_fields)
    be, gesendet = _trick_backend(68, "seated")
    res = asyncio.run(be.add_trick("jemand/microduck-winken", name="winken"))
    assert not res.accepted and "Protokoll 69" in res.reason and gesendet == []


def test_werkzeug_steht_fuer_einen_sitz_trick_nicht_auf():
    from helpers import make, run_for

    from duckpilot.brain.tools import ToolRunner

    async def go():
        sim, eng = await make()
        sim.extra_skills["winken"] = 1.0
        sim.sitz_skills = lambda: {"winken"}
        sim.sitting = True
        out = await ToolRunner(eng).run("skill", {"name": "winken"})
        await run_for(sim, eng, 0.5)
        assert "stand dafür selbst auf" not in str(out)
        assert sim.state().sitting                       # bleibt sitzen – der Trick startet aus dem Sitz
        await eng.close()

    asyncio.run(go())
