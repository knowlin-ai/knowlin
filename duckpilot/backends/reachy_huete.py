"""Hut auf Reachys Kopf (seit 0.59): Simulator per Knopf und Sprache, am Gerät über Pollens NFC-Leser.

Hüte, Figuren und Erkennung stehen in `duckpilot/huete.py` (auch das Gehirn braucht sie).
"""

from __future__ import annotations

from typing import Any

from ..api import IntentResult
from ..huete import ABFRAGE_S, FREMD, HUETE, hut_aus_tag, hut_text  # noqa: F401 – für reachy.py


class HutMixin:
    """Hut auf Reachys Kopf. Im Simulator setzt ihn `hut_aufsetzen`, am Gerät meldet ihn Pollens Leser."""

    hut: str | None = None
    hut_von_hand: bool = True          # Simulator: Knopf und Sprache; am Gerät nur der Leser

    def hut_aufsetzen(self, hut: str | None) -> IntentResult:
        if not self.hut_von_hand:
            return IntentResult(False, "Den Hut setzt du ihm auf – ich sehe nur, welcher auf dem Kopf ist.")
        if hut is not None and hut not in HUETE:
            return IntentResult(False, "Diesen Hut kenne ich nicht – es gibt Kochmütze, Krone und Piratenhut.")
        if hut == self.hut:
            return IntentResult(True, f"{HUETE[hut]['name']} ist schon auf" if hut else "Kein Hut auf")
        self._hut_wechseln(hut)
        return IntentResult(True, hut_text(hut) if hut else "Hut ab – wieder ich selbst")

    def _hut_wechseln(self, hut: str | None) -> None:
        vorher, self.hut = self.hut, hut
        if vorher != hut:
            self.emit("hut", hut=hut, figur=HUETE[hut]["figur"] if hut in HUETE else None,   # type: ignore[attr-defined]
                      message=hut_text(hut) if hut else "Hut ab")

    def hut_zubehoer(self) -> dict[str, Any]:
        return {"hut": self.hut} if self.hut else {}
