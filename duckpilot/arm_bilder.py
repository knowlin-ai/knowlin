"""Kamerabilder zu Aris Beispielen (seit 0.58, wie die zwei Kameras bei Hiwonders SO-ARM101: am Greifer und oben).

Beim Aufnehmen merkt sich Knowlin je Takt, was die 3D-Ansicht dafür braucht (`ansicht`: Gelenkwinkel der Anzeige und die
Werkbank). Die Bilder selbst rendert der Browser nachträglich mit genau dieser Lage aus beiden Kameras (`ari_bilder.js`)
und schickt sie als kleine JPEGs; sie liegen unter `data_dir()/ari_lernen/bilder/<id>/<takt>_<kamera>.jpg`. Der Export
für LeRobot nimmt sie als `observation.images.oben` und `observation.images.greifer` auf (`arm_export.py`).

Es sind Bilder aus dem Simulator – Würfel, Kisten, der Arm, die Werkbank. Keine Kamera des PCs, keine Personen.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

KAMERAS = ("oben", "greifer")
BREITE, HOEHE = 160, 120           # klein wie bei vielen LeRobot-Datensätzen für den Anfang
MAX_JPG = 200_000
_ID = re.compile(r"\d{10,16}")


def ansicht(be: Any) -> dict[str, Any]:
    """Was die 3D-Ansicht für einen Takt braucht: Gelenkwinkel der Anzeige und die Werkbank ohne Spiel und Felder."""
    st = be.state()
    wb = be.werkbank.als_dict()
    return {"j": [round(float(v), 4) for v in st.display_joints],
            "wb": {"dinge": [{k: d[k] for k in ("name", "farbe", "x", "y", "z") if k in d} for d in wb["dinge"]],
                   "kisten": wb["kisten"], "haelt": wb["haelt"], "wuerfel": wb["wuerfel"]}}


def ist_jpeg(daten: bytes) -> bool:
    return len(daten) <= MAX_JPG and daten[:3] == b"\xff\xd8\xff" and daten[-2:] == b"\xff\xd9"


class Bilderablage:
    def __init__(self, ordner: Path) -> None:
        self.ordner = ordner / "bilder"

    def _pfad(self, bid: str, takt: int, kamera: str) -> Path:
        if not _ID.fullmatch(str(bid)) or kamera not in KAMERAS or not 0 <= int(takt) < 10_000:
            raise ValueError("Ungültiges Bild")
        return self.ordner / str(bid) / f"{int(takt):04d}_{kamera}.jpg"

    def speichern(self, bid: str, takt: int, kamera: str, daten: bytes) -> None:
        if not ist_jpeg(daten):
            raise ValueError("Kein JPEG (oder zu groß)")
        pfad = self._pfad(bid, takt, kamera)
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_bytes(daten)

    def vollstaendig(self, bid: str, takte: int) -> bool:
        try:
            return takte > 0 and all(self._pfad(bid, t, k).exists() for t in range(takte) for k in KAMERAS)
        except ValueError:
            return False

    def laden(self, bid: str, takte: int) -> list[dict[str, bytes]]:
        return [{k: self._pfad(bid, t, k).read_bytes() for k in KAMERAS} for t in range(takte)]
