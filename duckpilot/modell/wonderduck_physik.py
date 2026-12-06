"""Echte Physik für die WonderDuck (seit 0.57): Hiwonders MuJoCo-Modell und Lauf-Policies, beim ersten Mal geladen.

Seit dem 28.11.2026 liegt `Hiwonder/wonderduck_rl` öffentlich (Code Apache-2.0, Meshes CC BY-NC-SA 4.0, „Credit
Hiwonder“): das Trainingsmodell `robot.xml` mit Kollisionskörpern und die Policies `walking`, `standing` und
`kick_standing` (je 61 Beobachtungen → 14 Aktionen, dieselben Gelenke und Reihenfolge wie Pollens Microduck). Knowlin lädt
von einem festen Stand nur, was die Physik braucht – das Modell, 19 Kollisions-Meshes (≈ 32 MB) und die Lauf-Policy –,
prüft jede Datei per sha256 und backt daraus `physik.xml`:

* nur die Kontaktkörper, mit denen Hiwonder steht und geht (`wonderduck_contact.py`: Boden-Stützen, Füße mit Oberteil,
  drei Innenteile gegeneinander); Darstellungsteile fallen weg, Masse und Trägheit stehen in eigenen `<inertial>`;
* Antriebe in der Reihenfolge der Policy (Hiwonder sortiert nach Gelenken), Freigelenk wie bei der Microduck benannt;
* Hiwonders Servo-Gesetz (`fitted_control.py`, reiner P-Regler mit Motorgegenspannung) als Positionsantrieb genähert:
  Steifigkeit und Dämpfung so, dass Hiwonders Policies im Simulator stehen und geradeaus gehen (gemessen 06.12.:
  0,15 m/s Befehl → 1,1 m in 10 s, 0,3 m/s → 2,3 m; mit Hiwonders `kp=50` ohne Motormodell fiel sie nach 0,2 s).

Das Ergebnis ist eine Bearbeitung von Hiwonders Modell und bleibt auf diesem PC.
"""

from __future__ import annotations

import hashlib
import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

QUELLE = {"repo": "Hiwonder/wonderduck_rl", "commit": "d90e7e32ec22d5eefd4f839e242caf28afb2e513",
          "lizenz": "Code Apache-2.0, Meshes CC BY-NC-SA 4.0 – WonderDuck robot model, © Hiwonder"}
BASIS = "src/mjlab_microduck/wonderduck/"
ROBOTER = BASIS + "robot/wonderduck/"
RAW = f"https://raw.githubusercontent.com/{QUELLE['repo']}/{QUELLE['commit']}/"
SEITE = f"https://github.com/{QUELLE['repo']}/tree/{QUELLE['commit'][:12]}"
MAX_DATEI = 24 * 1024 * 1024
STAND = 1                             # Stand des Backens – ältere physik.xml backt Knowlin neu

# Datei (relativ zu ROBOTER bzw. BASIS) → sha256 am Stand QUELLE["commit"]
MODELL = {"mujoco/robot.xml": "9b407e53f5fff88e7ae99e20111f733944bad95f53f0a116a41153f247021185"}
MESHES = {
    "head_roll__02.stl": "749e009b0434108bda78e4d4902af7f7aa58ef7b807470e7ead41ad06f47d0e9",
    "head_roll__03.stl": "c0d304ec4bf6a269db44f8736790d07c9afeb47e9c4f4ce053c2448aff526658",
    "left_foot_plate.stl": "de35d813f54cc7416688aae9c37d00dff672534f94e1041251eeda2a40181761",
    "left_foot_upper.stl": "f9c334a00da826f6cd751a2744080d40bcd368077831bc32d1369d531bc167f7",
    "left_hip_pitch__05.stl": "fb54bb2c896e0487608ef4bfbcdba178b8b777bee973f282148b215ec0abd19f",
    "left_hip_roll__01.stl": "c89b0ec7f8e1e7767d865591ee57806ea00498c0e79bdf07bb34f605d2944d7d",
    "left_knee__03.stl": "ec1538d2071407779a5847d439494be26269f8a0d8eb5af07106b2165b98677d",
    "mouth__01.stl": "a2c87c7477418fa79ae1d7aefd5b726aef615c472b393e6baaa32bd4e9a307e0",
    "p_trunk_base_06.obj": "6638d371fcaf563c9a3269e63232a1d7d8aa1e810bc96120193e85466368293e",
    "p_trunk_base_09.obj": "0aad5477b769093c02865bfb51c4b49e4d60df2ead159f55de66b9c152e50604",
    "p_trunk_base_11.obj": "e4077d1cb539bca036ba43baf56ccfbc1bcf52dd1b9b0f7f7e57fb2bc0d7fd09",
    "right_full_foot_plate.stl": "83f7aa40982688f4fc0312d7e7d6ba6a9a472036f470c2aafea6ec48ad7482cd",
    "right_full_foot_upper.stl": "3ada01b6875221bd33f03cbaa4aa30c2bbf6a32bb76d246777532b465ca9a4de",
    "right_hip_pitch__05.stl": "3f7e47a72a330edc7f1060fee0907b6b163280798afc171cbf2b0a0b621734ed",
    "right_hip_roll__01.stl": "4bf493060e1d60b8badf054a3ee893c712d20029bca2f49b8a9f005d972618ed",
    "right_knee__03.stl": "c656ab8959368bd55b06e31294ab5f0c5784fb1efb918dd3c9379b2ad0c3849a",
    "trunk_base__04.stl": "dac96ca568f29203151b80dfad4e8cf9ddc6417ddf312887fb8d2e6315144368",
    "trunk_base__05.stl": "ab8a83ee4eee7e8a7d9bcb4a9ba797b0dce0afe00afadbc80d7bd738e19d8db3",
    "trunk_base__06.stl": "cc7c85d578b073b2f22b98f73270439ba58c347b8a10b3b3365f431807f449ad",
}
# Rolle im Physik-Simulator → Policy (relativ zu BASIS „teachers/“) und ihre Prüfsumme. Die beiden anderen Dateien dort
# (`standing`, `kick_standing`) sind Lehrer fürs Training – sie stehen nur und schießen nicht (gemessen 06.12.).
POLICIES = {
    "walk": ("walking.onnx", "017254d6933cce73ca363b6e01cae3775e011f81fe5fed288b1314559f2cf43c"),
}

# Kontaktkörper wie Hiwonders `add_ground_contacts` (Stand und Gehen): Boden-Stützen (Maske 1/3), Innenteile (2/2)
BODEN = ("trunk_base_ground_collision", "left_hip_roll_ground_collision", "right_hip_roll_ground_collision",
         "left_foot_collision", "right_foot_collision", "head_roll_ground_collision", "mouth_ground_collision",
         "head_bottom_ground_collision", "left_knee_self_collision_0", "right_knee_self_collision_0",
         "left_hip_pitch_full_4_collision", "right_hip_pitch_full_4_collision", "trunk_base_self_collision_1",
         "trunk_base_self_collision_2", "left_foot_upper_collision", "right_foot_upper_collision")
INNEN = ("battery_cell_self_collision", "power_board_self_collision", "board_mount_self_collision")
# vollständige Fußplatten (`_select_complete_foot_meshes`)
FUSS = {"left_foot_collision": "c_left_foot_plate", "right_foot_collision": "c_right_full_foot_plate",
        "left_foot_upper_collision": "c_left_foot_upper", "right_foot_upper_collision": "c_right_full_foot_upper"}
GELENKE = ("left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee", "left_ankle", "neck_pitch", "head_pitch",
           "head_yaw", "head_roll", "right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee", "right_ankle")
# Servo als Positionsantrieb: Steifigkeit (Nm/rad), Höchstmoment (Hiwonders Stillstandsmoment kt/R · 7,7 V) und
# Dämpfung zusätzlich zu der der Gelenke – gemessen am 06.12. (siehe oben)
STEIFIGKEIT = 0.8
MOMENT_MAX = 1.0823
DAEMPFUNG = 0.08
# Grundstellung HOME aus den Policies (default_joint_pos, Reihenfolge GELENKE) und Starthöhe des Rumpfs
GRUNDSTELLUNG = (-0.0107378652, -0.073631078, -0.386563152, 0.0, 0.386563152, 0.411106855, 0.349747628, 0.0, 0.0,
                 0.0107378652, 0.073631078, 0.386563152, 0.0, -0.386563152)
START_Z = 0.1118


def offline() -> bool:
    from . import offline as _off

    return _off()


def _fetch(url: str) -> bytes:
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "Knowlin (WonderDuck-Physik)"})
    with urllib.request.urlopen(req, timeout=180) as res:
        return res.read(MAX_DATEI + 1)


def bake(robot_xml: Path, dest: Path) -> dict[str, Any]:
    """Hiwonders robot.xml → dest (nur Kontaktkörper, Antriebe in Policy-Reihenfolge). Meshes relativ zu dest."""
    import mujoco

    spec = mujoco.MjSpec.from_file(str(robot_xml))
    behalten = 0
    for g in list(spec.geoms):
        if g.name in BODEN:
            g.contype, g.conaffinity, g.priority = 1, 3, 1
        elif g.name in INNEN:
            g.contype, g.conaffinity, g.priority = 2, 2, 0
        else:
            spec.delete(g)
            continue
        g.condim = 3
        g.friction[0] = 1.0
        g.material = ""
        if g.name in FUSS:
            g.meshname = FUSS[g.name]
        behalten += 1
    used = {g.meshname for g in spec.geoms if g.type == mujoco.mjtGeom.mjGEOM_MESH}
    for m in list(spec.meshes):
        if m.name not in used:
            spec.delete(m)
    for liste in (spec.materials, spec.textures):
        for x in list(liste):
            spec.delete(x)
    for j in spec.joints:
        if j.name == "root_freejoint":
            j.name = "trunk_base_freejoint"
    root = ET.fromstring(spec.to_xml())          # löst ../meshes noch relativ zu robot.xml auf
    comp = root.find("compiler")
    if comp is None:
        raise ValueError("WonderDuck-Modell: <compiler> fehlt")
    comp.set("meshdir", "meshes")               # neben physik.xml
    comp.set("inertiafromgeom", "auto")         # Ball und Würfel des Kollisionsmodus brauchen Trägheit aus der Form
    act = root.find("actuator")
    if act is None or sorted(a.get("name") for a in act) != sorted(GELENKE):
        raise ValueError("WonderDuck-Modell: unerwartete Antriebe")
    reihe = sorted(list(act), key=lambda a: GELENKE.index(a.get("name")))
    for a in list(act):
        act.remove(a)
    for a in reihe:
        a.set("gainprm", f"{STEIFIGKEIT}")
        a.set("biasprm", f"0 {-STEIFIGKEIT} 0")
        a.set("forcerange", f"{-MOMENT_MAX} {MOMENT_MAX}")
        act.append(a)
    for j in root.iter("joint"):
        if j.get("type") != "free":
            j.set("damping", f"{float(j.get('damping') or 0) + DAEMPFUNG:.6f}")
    head = ("<!-- WonderDuck, Hiwonder (github.com/Hiwonder/wonderduck_rl, Stand " + QUELLE["commit"][:12] + "). "
            f"Code Apache-2.0, Meshes CC BY-NC-SA 4.0, Credit Hiwonder. Für Knowlin aufbereitet (Stand {STAND}): "
            "nur Kontaktkörper, Servo als Positionsantrieb genähert, Trägheit unverändert. -->\n")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".teil")
    tmp.write_text(head + ET.tostring(root, encoding="unicode"), encoding="utf-8")
    model = mujoco.MjModel.from_xml_path(str(tmp))
    tmp.replace(dest)
    return {"koerper": behalten, "meshes": len(used), "nu": int(model.nu),
            "masse": round(float(model.body_subtreemass[1]), 3)}


class WonderduckPhysikStore:
    """Hiwonders Physik-Modell und Policies im Datenordner (`hiwonder-modell/wonderduck/physik`)."""

    def __init__(self, root: Path, fetch: Callable[[str], bytes] | None = None) -> None:
        self.dir = root / "hiwonder-modell" / "wonderduck" / "physik"
        self.fetch = fetch or _fetch
        self.job: dict[str, Any] = {}

    def physik_path(self) -> Path | None:
        p = self.dir / "physik.xml"
        if not p.exists():
            return None
        try:
            kopf = p.read_text(encoding="utf-8")[:600]
        except OSError:
            return None
        return p if f"(Stand {STAND})" in kopf else None

    def policies(self) -> dict[str, Path]:
        return {rolle: self.dir / "policies" / datei for rolle, (datei, _) in POLICIES.items()
                if (self.dir / "policies" / datei).exists()}

    def bereit(self) -> bool:
        return self.physik_path() is not None and "walk" in self.policies()

    def missing(self) -> bool:
        import importlib.util

        return not offline() and importlib.util.find_spec("mujoco") is not None and not self.bereit()

    def status(self) -> dict[str, Any]:
        try:
            when = (self.dir / "geladen.txt").read_text(encoding="utf-8").strip()
        except OSError:
            when = None
        return {"bereit": self.bereit(), "geladen": when, "quelle": SEITE, "rollen": sorted(self.policies()),
                "job": self.job}

    def _hole(self, pfad: str, sha: str, ziel: Path) -> None:
        if ziel.exists() and hashlib.sha256(ziel.read_bytes()).hexdigest() == sha:
            return
        data = self.fetch(RAW + pfad)
        if len(data) > MAX_DATEI or hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f"WonderDuck-Physik: Prüfsumme von {Path(pfad).name} passt nicht – Laden abgebrochen")
        ziel.parent.mkdir(parents=True, exist_ok=True)
        tmp = ziel.with_name(ziel.name + ".teil")
        tmp.write_bytes(data)
        tmp.replace(ziel)

    def ensure(self, progress: Callable[[str], None] | None = None, force: bool = False) -> dict[str, Any]:
        if not force and self.bereit():
            return {}
        if offline():
            raise RuntimeError("Offline-Modus (DUCKPILOT_OFFLINE) – Hiwonders Physik wird nicht geladen")
        if progress:
            progress("lade Hiwonders Physik-Modell und Policies von GitHub (etwa 35 MB) …")
        for datei, sha in MODELL.items():                 # mujoco/robot.xml – sucht seine Meshes in ../meshes
            self._hole(ROBOTER + datei, sha, self.dir / datei)
        for datei, sha in MESHES.items():
            self._hole(ROBOTER + "meshes/" + datei, sha, self.dir / "meshes" / datei)
        for datei, sha in POLICIES.values():
            self._hole(BASIS + "teachers/" + datei, sha, self.dir / "policies" / datei)
        if progress:
            progress("baue Hiwonders Modell für die Physik …")
        out = bake(self.dir / "mujoco" / "robot.xml", self.dir / "physik.xml")
        (self.dir / "geladen.txt").write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
        (self.dir / "quelle.json").write_text(json.dumps(QUELLE, ensure_ascii=False), encoding="utf-8")
        return out


def store() -> WonderduckPhysikStore:
    from .. import settings as S

    return WonderduckPhysikStore(S.settings_path().parent)
