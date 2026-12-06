"""Die WonderDuck mit echter Physik (seit 0.57): Hiwonders MuJoCo-Modell und Lauf-Policy im Physik-Simulator.

`modell/wonderduck_physik.py` lädt und backt Hiwonders Trainingsmodell; hier läuft es im selben Physik-Simulator wie die
Microduck (`PhysicsBackend`, Wohnung, Stürze, Kollisionsmodus), nur mit Hiwonders Profil (`physics.core.wonderduck_profil`)
und Hiwonders Policy `walking` für Gehen, Drehen und Stehen. Hiwonder hat bisher nur diese eine Bewegungs-Policy
veröffentlicht (dazu zwei Steh-Lehrer fürs Training) – Sitzen, Aufheben, Schuss und Kopfstand gibt es deshalb nur im
einfachen Simulator; Knowlin sagt das ehrlich, statt sie mit Pollens Microduck-Policies vorzutäuschen.

Aufstehen und Ruhe: Ohne Hiwonders Aufsteh- und Sitz-Policy kann sie sich in der Physik nicht selbst aufrichten (gemessen
06.12.: die Rampe in die Grundstellung kippt sie auf den Rücken). Ruft der Sturz-Reflex nach dem Stopp-Fenster `init()`,
stellt Knowlin sie deshalb im Simulator dort auf die Füße, wo sie liegt – derselbe Zeitpunkt wie sonst das Aufstehen, nie
während der Not-Aus-Sperre und nie stromlos. „Ruhe“ lässt sie stehen, statt sie zusammensacken zu lassen.

Die Gelenkwinkel kommen hier, anders als im einfachen Simulator, schon in der Ruhelage der WonderDuck (`physik.gelenke_echt`
im Zustand) – die 3D-Ansicht verschiebt sie dann nicht noch einmal.
"""

from __future__ import annotations

from typing import Any

from ..api import DuckState, IntentResult
from ..modell.wonderduck_physik import QUELLE, WonderduckPhysikStore
from ..physics.core import wonderduck_profil
from .physics import PhysicsBackend
from .wonderduck import ART

NUR_EINFACH = ("Mit echter Physik kann die WonderDuck bisher gehen, drehen und stehen – Hiwonder hat nur die Lauf-Policy "
               "veröffentlicht. Sitzen, Aufheben, Schuss und Kopfstand gehen im einfachen Simulator.")


class HiwonderPolicies:
    """Wie `PolicyStore`, aber für Hiwonders Policies aus `wonderduck_rl` (fester Stand, Prüfsummen)."""

    def __init__(self, store: WonderduckPhysikStore) -> None:
        self.store = store

    def roles(self) -> dict[str, dict[str, Any]]:
        p = self.store.policies().get("walk")
        if p is None:
            return {}
        return {"walk": {"pfad": str(p), "eintrag": {"name": "walking", "file": p.name, "action_scale": 1.0,
                                                     "quelle": QUELLE["repo"]}}}

    def eigene(self) -> list[dict[str, Any]]:
        return []                                  # selbst trainierte Policies sind (noch) für die Microduck

    def ready(self) -> bool:
        return self.store.bereit()


class WonderduckPhysik(PhysicsBackend):
    koerper_art = ART

    def __init__(self, store: WonderduckPhysikStore, **kw: Any) -> None:
        super().__init__(HiwonderPolicies(store), profil=wonderduck_profil(), **kw)   # type: ignore[arg-type]

    def eigenschaften(self) -> frozenset[str]:
        return (frozenset({"beine", "kopf", "schnabel", "tiefensensor", "kamera", "mikrofon", "lautsprecher",
                           "simulator", "zuruecksetzen", "stimmbank"}) | {"policies", "physik"})

    def skills(self) -> list[str]:
        return list(self.tricks)                   # nur, was als Policy wirklich da ist

    async def do(self, skill: str) -> IntentResult:
        if skill not in self.tricks:
            return IntentResult(False, NUR_EINFACH)
        return await super().do(skill)

    async def init(self) -> IntentResult:
        if self.fallen and self.powered:          # erst nach dem Stopp-Fenster (Reflex) – nie stromlos
            x, y, yaw = self.x, self.y, self.yaw
            self.core.reset(x, y, yaw)
            for pol in self.policies.values():
                pol.reset()
            self._cmd_ema = None
            self._recover_ok = False
            self._recover_t0 = None
            self.fallen = False
            self.sitting = False
            self.skill = None
            self.enabled = True
            return IntentResult(True, "steht wieder – Hiwonders Aufsteh-Policy fehlt noch, im Simulator setzt Knowlin sie "
                                      "auf die Füße")
        return await super().init()

    async def rest(self) -> IntentResult:
        self.requested = type(self.requested)()
        self.skill = None
        return IntentResult(True, "ruht im Stand – ohne Sitz-Policy lässt Knowlin sie nicht zusammensacken")

    def fassung(self, skill: str) -> dict[str, Any]:
        return {"fassung": f"Hiwonders Policy aus {QUELLE['repo']}"}

    async def reset_gait(self, slot: str = "walk") -> IntentResult:
        self.gait_policy = None
        return IntentResult(True, "wieder Hiwonders Lauf-Policy")

    def state(self) -> DuckState:
        st = super().state()
        st.koerper = ART
        st.physik = {**(st.physik or {}), "gelenke_echt": True, "quelle": QUELLE["repo"]}
        return st
