"""WonderDuck mit echter Physik (seit 0.57): Hiwonders Modell backen, Profil im Physik-Kern, Laden mit Prüfsummen."""

import asyncio
import hashlib
import random

import numpy as np
import pytest

mujoco = pytest.importorskip("mujoco")
pytest.importorskip("onnxruntime")
pytest.importorskip("onnx")

from onnx_fixtures import linear_policy  # noqa: E402

from duckpilot.modell import wonderduck_physik as W  # noqa: E402
from duckpilot.physics import core as C  # noqa: E402


def mini_roboter(path):
    """Ein Modell im Aufbau von Hiwonders robot.xml: Freigelenk `root_freejoint`, IMU um 90° gekippt, 14 Gelenke,
    Antriebe in anderer Reihenfolge als die Policy, Kontakt-, Innen- und Darstellungskörper."""
    def koerper(name, tiefe):
        geom = (f'<geom name="{name}_ground_collision" type="box" size="0.01 0.01 0.01" contype="0" conaffinity="0"/>'
                if name in ("left_hip_roll", "right_hip_roll") else "")
        return (f'<body name="{name}" pos="0 0 -{tiefe}"><inertial pos="0 0 0" mass="0.03" diaginertia="1e-5 1e-5 1e-5"/>'
                f'<joint name="{name}" axis="0 1 0" range="-1.5 1.5" damping="0.003" armature="0.0006"/>{geom}'
                f'<geom name="visual_{name}" type="box" size="0.005 0.005 0.005" contype="0" conaffinity="0"/>')

    def bein(seite):
        teile = [f"{seite}_{g}" for g in ("hip_yaw", "hip_roll", "hip_pitch", "knee", "ankle")]
        auf = "".join(koerper(n, 0.015) for n in teile)
        fuss = (f'<geom name="{seite}_foot_contact" type="box" size="0.03 0.015 0.003" pos="0 0 -0.01" '
                'contype="0" conaffinity="0"/>')
        return f'<body name="{seite}_hip" pos="0 {0.03 if seite == "left" else -0.03} -0.02">{auf}{fuss}' + "</body>" * 6

    kopf = "".join(koerper(n, 0.0) for n in ("neck_pitch", "head_pitch", "head_yaw", "head_roll")) + "</body>" * 4
    gelenke = list(W.GELENKE)
    random.Random(3).shuffle(gelenke)
    antriebe = "".join(f'<position name="{g}" joint="{g}" kp="50" forcerange="-1.2 1.2"/>' for g in gelenke)
    path.write_text(f"""<mujoco model="biped_training">
  <compiler angle="radian" autolimits="true" inertiafromgeom="false"/>
  <worldbody>
    <body name="trunk_base" pos="0 0 0.11">
      <freejoint name="root_freejoint"/>
      <inertial pos="0 0 0" mass="0.4" diaginertia="1e-3 1e-3 1e-3"/>
      <geom name="trunk_base_ground_collision" type="box" size="0.04 0.04 0.02" contype="0" conaffinity="0"/>
      <geom name="battery_cell_self_collision" type="box" size="0.01 0.01 0.01" contype="0" conaffinity="0"/>
      <geom name="visual_p_trunk_base_01" type="box" size="0.05 0.05 0.03" contype="0" conaffinity="0"/>
      <body name="imu" quat="0.707106781188 0 -0.707106781185 0"><site name="imu" size="0.002"/></body>
      {bein("left")}{bein("right")}
      <body name="neck" pos="0.02 0 0.03">{kopf}</body>
    </body>
  </worldbody>
  <actuator>{antriebe}</actuator>
  <sensor><gyro name="imu_ang_vel" site="imu"/></sensor>
</mujoco>""", encoding="utf-8")
    return path


def test_backen_behaelt_kontakte_ordnet_antriebe_und_naehert_den_servo(tmp_path):
    (tmp_path / "mujoco").mkdir()
    src = mini_roboter(tmp_path / "mujoco" / "robot.xml")
    out = W.bake(src, tmp_path / "physik" / "physik.xml")
    m = mujoco.MjModel.from_xml_path(str(tmp_path / "physik" / "physik.xml"))
    namen = {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, i) for i in range(m.ngeom)}
    assert "trunk_base_ground_collision" in namen and "battery_cell_self_collision" in namen
    assert not any(n.startswith("visual_") or n.endswith("_contact") for n in namen)     # nur Hiwonders Kontaktkörper
    assert [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)] == list(C.ACTUATORS)
    assert mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "trunk_base_freejoint") >= 0
    assert np.allclose(m.actuator_gainprm[:, 0], W.STEIFIGKEIT) and np.allclose(m.actuator_forcerange[:, 1], W.MOMENT_MAX)
    j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "left_knee")
    assert abs(m.dof_damping[m.jnt_dofadr[j]] - (0.003 + W.DAEMPFUNG)) < 1e-6
    g = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "trunk_base_ground_collision")
    assert (m.geom_contype[g], m.geom_conaffinity[g]) == (1, 3)
    assert out["nu"] == 14
    assert "(Stand 1)" in (tmp_path / "physik" / "physik.xml").read_text()[:600]


def profil(xml):
    return C.Profil("test", lambda: xml, np.array(W.GRUNDSTELLUNG, np.float32), 0.11, lowpass=False,
                    gyro_im_rumpf=True, verzug=True, bam=False)


def test_profil_dreht_die_imu_in_den_rumpf_und_verzoegert_die_ziele(tmp_path):
    (tmp_path / "mujoco").mkdir()
    W.bake(mini_roboter(tmp_path / "mujoco" / "robot.xml"), tmp_path / "physik.xml")
    core = C.PhysicsCore(None, profil=profil(tmp_path / "physik.xml"))
    assert np.allclose(core.pose, W.GRUNDSTELLUNG) and core.lowpass is False and core.bam is None
    # Rumpf dreht sich um seine Hochachse: die gekippte IMU misst das auf ihrer x-Achse, die Policy bekommt z
    core.data.qvel[core.root_v + 3:core.root_v + 6] = [0.0, 0.0, 1.0]
    mujoco.mj_forward(core.model, core.data)
    roh = core.data.sensordata[core.gyro_adr:core.gyro_adr + 3]
    assert abs(abs(roh[0]) - 1.0) < 1e-3
    assert np.allclose(core.observation(C.Command())[:3], [0, 0, 1.0], atol=1e-3)
    # Servo-Verzug: die Ziele eines Takts wirken erst im nächsten
    core.reset()
    core.set_policy(C.Policy(linear_policy(tmp_path / "p.onnx", weight=np.zeros((61, 14), np.float32),
                                           bias=np.full(14, 0.1, np.float32))))
    core.control_step(C.Command())
    assert np.allclose(core.data.ctrl, core.pose)                    # erster Takt: noch die Grundstellung
    core.control_step(C.Command())
    assert np.allclose(core.data.ctrl, core.pose + 0.1)              # jetzt das Ziel des ersten Takts


def test_microduck_profil_bleibt_wie_bisher():
    p = C.MICRODUCK
    assert p.lowpass and not p.gyro_im_rumpf and not p.verzug and p.bam
    assert np.allclose(p.pose, C.DEFAULT_POSE) and p.start_z == C.START_Z


def test_laden_prueft_jede_datei_und_bricht_bei_falscher_pruefsumme_ab(tmp_path, monkeypatch):
    monkeypatch.delenv("DUCKPILOT_OFFLINE", raising=False)
    geholt = []

    def fetch(url):
        geholt.append(url)
        return b"nicht hiwonders datei"

    st = W.WonderduckPhysikStore(tmp_path, fetch=fetch)
    assert not st.bereit() and st.missing()
    with pytest.raises(ValueError, match="Prüfsumme"):
        st.ensure()
    assert geholt == [W.RAW + W.ROBOTER + "mujoco/robot.xml"]          # beim ersten Fehler Schluss
    assert all(u.startswith(f"https://raw.githubusercontent.com/Hiwonder/wonderduck_rl/{W.QUELLE['commit']}/")
               for u in geholt)
    assert not (tmp_path / "hiwonder-modell" / "wonderduck" / "physik" / "mujoco" / "robot.xml").exists()


def test_laden_mit_passenden_dateien_backt_und_ist_bereit(tmp_path, monkeypatch):
    monkeypatch.delenv("DUCKPILOT_OFFLINE", raising=False)
    (tmp_path / "q" / "mujoco").mkdir(parents=True)
    xml = mini_roboter(tmp_path / "q" / "mujoco" / "robot.xml").read_bytes()
    onnx = linear_policy(tmp_path / "q" / "walking.onnx").read_bytes()
    monkeypatch.setattr(W, "MODELL", {"mujoco/robot.xml": hashlib.sha256(xml).hexdigest()})
    monkeypatch.setattr(W, "MESHES", {})
    monkeypatch.setattr(W, "POLICIES", {"walk": ("walking.onnx", hashlib.sha256(onnx).hexdigest())})
    st = W.WonderduckPhysikStore(tmp_path, fetch=lambda url: xml if url.endswith("robot.xml") else onnx)
    out = st.ensure()
    assert out["nu"] == 14 and st.bereit() and not st.missing() and st.policies()["walk"].exists()
    assert st.ensure() == {}                                          # einmal genügt


def test_physik_backend_der_wonderduck_geht_und_sagt_ehrlich_was_fehlt(tmp_path, monkeypatch):
    from duckpilot.api import Twist
    from duckpilot.backends.wonderduck_physik import NUR_EINFACH, WonderduckPhysik

    (tmp_path / "q" / "mujoco").mkdir(parents=True)
    xml = mini_roboter(tmp_path / "q" / "mujoco" / "robot.xml").read_bytes()
    onnx = linear_policy(tmp_path / "q" / "walking.onnx").read_bytes()
    monkeypatch.setattr(W, "MODELL", {"mujoco/robot.xml": hashlib.sha256(xml).hexdigest()})
    monkeypatch.setattr(W, "MESHES", {})
    monkeypatch.setattr(W, "POLICIES", {"walk": ("walking.onnx", hashlib.sha256(onnx).hexdigest())})
    monkeypatch.delenv("DUCKPILOT_OFFLINE", raising=False)
    st = W.WonderduckPhysikStore(tmp_path, fetch=lambda url: xml if url.endswith("robot.xml") else onnx)
    st.ensure()
    monkeypatch.setattr(W, "store", lambda: st)

    async def go():
        b = WonderduckPhysik(st, realtime=False)
        await b.connect()
        await b.move(Twist(0.1, 0, 0))
        b.step(0.1)
        s = b.state()
        assert s.koerper == "wonderduck" and s.physik["gelenke_echt"] and s.physik["policy"] == "walk"
        assert b.skills() == [] and "physik" in b.eigenschaften()
        res = await b.do("headstand")
        assert not res.accepted and res.reason == NUR_EINFACH
        # Ruhe: bleibt stehen und unter Strom (keine Sitz-Policy – sie soll nicht zusammensacken)
        assert (await b.rest()).accepted and b.state().powered
        # liegt sie: stromlos bleibt sie liegen; mit Strom (Reflex nach dem Stopp-Fenster) stellt Knowlin sie hin
        await b.relax()
        b.fallen = True
        assert not (await b.init()).accepted and b.fallen
        b.powered = True
        res = await b.init()
        assert res.accepted and not b.fallen and "Aufsteh-Policy" in res.reason
        await b.close()

    asyncio.run(go())


def test_ohne_geladenes_modell_startet_der_einfache_simulator_mit_grund(monkeypatch, tmp_path):
    from duckpilot import backends as B
    from duckpilot.backends.wonderduck import WonderduckSim

    monkeypatch.setattr(W, "store", lambda: W.WonderduckPhysikStore(tmp_path))
    cfg = type("C", (), {"backend": "sim", "sim_physik": True})()
    sim = B.baue_wonderduck(cfg)
    assert isinstance(sim, WonderduckSim) and "geladen" in sim.physics_problem
