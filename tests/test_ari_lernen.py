"""Ari lernt durch Vormachen (seit 0.38.64, Stufe A; Maintainer: „Ari zuerst“, „A, dann B“): Lehrer, Netz, Aufnahme
aus der Laufzeit, Ausprobieren mit Not-Aus, Export für LeRobot."""

import asyncio
import io
import json
import time
import zipfile
from types import SimpleNamespace

import numpy as np
import pytest

from duckpilot import arm_lernen as L
from duckpilot import settings as S


def test_lehrer_schafft_es_bei_zufaelliger_lage():
    a = L.aufgabe("roter Würfel", "linke Kiste")
    beispiele = L.lehrer_beispiele(a, n=8, seed=3)
    assert len(beispiele) == 8
    takt = beispiele[0]["schritte"][0]
    assert len(takt[0]) == L.EIN and len(takt[1]) == L.AUS and len(takt[2]) == len(takt[3]) == 6


def test_netz_lernt_aus_beispielen_und_schafft_es_selbst(tmp_path):
    a = L.aufgabe("blauer Würfel", "rechte Kiste")
    X, Y = L.daten(L.lehrer_beispiele(a, n=20, seed=1))
    netz = L.Netz(0)
    assert netz.lernen(X, Y, epochen=300) < 0.02
    assert L.pruefen(netz, a, n=5, seed=77) >= 4                      # andere Lagen als beim Lernen
    netz.speichern(tmp_path / "netz.npz", {"aufgabe": a["name"]})
    wieder, meta = L.Netz.laden(tmp_path / "netz.npz")
    obs = X[0]
    assert meta["aufgabe"] == a["name"] and np.allclose(wieder(obs), netz(obs))


class _Motorik:
    def __init__(self):
        self.estop_at, self.stopped_at = -1e9, 0.0

    def kontakt(self, _warum):
        pass


def _laufzeit(tmp_path, monkeypatch):
    from duckpilot.backends.so101 import So101Sim

    monkeypatch.setattr(S, "data_dir", lambda: tmp_path)
    sim = So101Sim(realtime=False, seed=2)

    async def wach():
        await sim.connect()
        await sim.init()
    asyncio.run(wach())
    for _ in range(60):
        sim.step(0.05)
    return SimpleNamespace(backend=sim, engine=_Motorik(), alltag=None)


def test_aufnahme_aus_dem_vormachen_lernen_ausprobieren_export(tmp_path, monkeypatch):
    from duckpilot import arm_schule
    from duckpilot.arm_schule import ArmSchule

    rt = _laufzeit(tmp_path, monkeypatch)
    schule = ArmSchule(rt)
    assert schule.grund() is None and "linke Kiste" in schule.status()["wahl"]["kisten"]
    assert schule.aufgabe_setzen("roter Würfel", "linke Kiste")["ok"]
    assert not schule.aufgabe_setzen("lila Würfel", "linke Kiste")["ok"]

    async def vormachen():
        """Ein Mensch macht vor – hier spielt der Lehrer die Hand, wie `Runtime._mentor_hand` es täte."""
        assert schule.aufnehmen()["ok"]
        lehrer = L.Lehrer()
        for _ in range(80):
            obs = L.beobachtung(rt.backend.gelenke, rt.backend.werkbank, schule.aufgabe)
            ziel = lehrer(obs)
            if (await rt.backend.nachmachen(ziel)).accepted:
                rt._mentor_ziel = (time.monotonic(), ziel)
            for _ in range(3):
                rt.backend.step(L.SCHRITT_S / 3)
            await asyncio.sleep(L.SCHRITT_S)
            if schule.taetigkeit is None:
                break
    asyncio.run(vormachen())
    assert schule.status()["beispiele"] == 1, schule.meldung
    gespeichert = json.loads((tmp_path / "ari_lernen" / "beispiele.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert gespeichert["von"] == "mensch" and len(gespeichert["schritte"]) >= arm_schule.MIN_TAKTE

    # Lernen (klein, damit der Test schnell bleibt)
    monkeypatch.setattr(arm_schule, "LEHRER_N", 12)
    monkeypatch.setattr(arm_schule, "VERSUCHE", 3)

    async def lernen():
        assert schule.lernen(True)["ok"]
        assert not schule.ausprobieren()["ok"]                          # beschäftigt
        while schule.taetigkeit == "lernen":
            await asyncio.sleep(0.2)
    asyncio.run(lernen())
    g = schule.status()["gelernt"]
    assert g and g["mensch"] == 1 and g["lehrer"] == 12 and g["geschafft"] >= 2, schule.meldung
    assert ArmSchule(rt).status()["gelernt"]["takte"] == g["takte"]      # liegt auf der Platte

    # Ausprobieren in der laufenden App – der Not-Aus beendet es sofort
    async def probieren():
        schule.neu_legen()
        assert schule.ausprobieren()["ok"]
        await asyncio.sleep(0.4)
        rt.engine.estop_at = time.monotonic()
        await asyncio.sleep(0.4)
    asyncio.run(probieren())
    assert schule.taetigkeit is None and schule.meldung == "Angehalten."

    # Export für LeRobot
    daten, name = schule.export()
    assert name == "ari-roter-linke-lerobot.zip"
    z = zipfile.ZipFile(io.BytesIO(daten))
    assert {"episoden.jsonl", "meta/info.json", "meta/tasks.jsonl", "nach_lerobot.py", "LIESMICH.md"} <= set(z.namelist())
    info = json.loads(z.read("meta/info.json"))
    assert info["robot_type"] == "so101_follower" and info["features"]["action"]["names"][0] == "shoulder_pan.pos"
    assert info["total_episodes"] == 13
    ep = json.loads(z.read("episoden.jsonl").decode().splitlines()[0])
    assert len(ep["takte"][0]["state"]) == 6 and len(ep["takte"][0]["env"]) == L.EIN
    compile(z.read("nach_lerobot.py").decode(), "nach_lerobot.py", "exec")

    # Kamerabilder (seit 0.58): Ansicht je Takt gemerkt, Bilder kommen aus dem Browser, Export nimmt sie mit
    ans = schule.ansichten()
    assert len(ans) == 1 and not ans[0]["fertig"] and ans[0]["takte"] == len(gespeichert["schritte"])
    assert len(ans[0]["ansicht"][0]["j"]) == len(rt.backend.state().display_joints)
    assert {d["name"] for d in ans[0]["ansicht"][0]["wb"]["dinge"]} >= {"roter Würfel"}
    assert schule.export(mit_bildern=True) is None                      # noch keine Bilder
    jpg = b"\xff\xd8\xff\xe0" + b"x" * 20 + b"\xff\xd9"
    bid = ans[0]["id"]
    for falsch in ((bid, 0, "seite", jpg), (bid, 0, "oben", b"kein jpeg"), ("12345678901", 0, "oben", jpg),
                   (bid, ans[0]["takte"], "oben", jpg), ("../x", 0, "oben", jpg)):
        with pytest.raises(ValueError):
            schule.bild_speichern(*falsch)
    for t in range(ans[0]["takte"]):
        for k in ("oben", "greifer"):
            schule.bild_speichern(bid, t, k, jpg)
    assert schule.ansichten()[0]["fertig"]
    daten, name = schule.export(mit_bildern=True)
    assert name == "ari-roter-linke-lerobot-bilder.zip"
    z = zipfile.ZipFile(io.BytesIO(daten))
    info = json.loads(z.read("meta/info.json"))
    assert info["total_episodes"] == 1                                   # nur deine Beispiele mit Bildern
    assert info["features"]["observation.images.oben"]["shape"] == [120, 160, 3]
    ep = json.loads(z.read("episoden.jsonl").decode().splitlines()[0])
    assert ep["takte"][0]["bilder"] == {"oben": "bilder/ep000/0000_oben.jpg", "greifer": "bilder/ep000/0000_greifer.jpg"}
    assert z.read("bilder/ep000/0000_greifer.jpg") == jpg
    assert "observation.images." in z.read("nach_lerobot.py").decode()


def test_nur_im_simulator_und_nur_am_pc(tmp_path, monkeypatch):
    """Am echten Arm kennt Knowlin die Lage der Würfel nicht; vom Handy aus gibt es das Lernen nicht."""
    from duckpilot import remote
    from duckpilot.arm_schule import NUR_SIM, ArmSchule

    monkeypatch.setattr(S, "data_dir", lambda: tmp_path)
    schule = ArmSchule(SimpleNamespace(backend=object(), engine=_Motorik()))
    assert schule.grund() == NUR_SIM and schule.status()["grund"] == NUR_SIM
    for tun in (schule.aufnehmen, schule.lernen, schule.ausprobieren, schule.neu_legen):
        assert not tun()["ok"]
    assert schule.export() is None
    assert any(p.search("/api/ari_lernen") for _, p in remote.PC_ONLY)
    assert any(p.search("/api/ari_lernen/export") for _, p in remote.PC_ONLY)


def test_vormachen_knopf_schickt_kein_leeres_werkzeug():
    """Fund beim Prüfen (15.11.): Der Knopf „Vormachen“ steht bei den Schnellbefehlen, hat aber kein `data-tool` – der
    gemeinsame Klick-Handler schickte trotzdem `tool` ohne Namen, im Gespräch stand „unbekanntes Werkzeug None“."""
    import re
    from pathlib import Path

    static = Path(__file__).resolve().parents[1] / "duckpilot" / "server" / "static"
    html = (static / "index.html").read_text(encoding="utf-8")
    eigene = [b for b in re.findall(r"<div class=\"quick[^>]*>(.*?)</div>", html, re.S)
              for b in re.findall(r"<button[^>]*>", b) if "data-tool" not in b and "data-chat" not in b]
    assert any('id="vormachen-btn"' in b for b in eigene)
    js = (static / "app.js").read_text(encoding="utf-8")
    assert re.search(r"if \(b\.dataset\.tool\) send\(\{ type: 'tool'", js)


def test_meldungen_sind_richtig_gebeugt():
    from duckpilot.arm_schule import kiste_dativ, wuerfel_akk, wuerfel_nom

    assert wuerfel_nom("roter Würfel") == "der rote Würfel" and wuerfel_akk("grüner Würfel") == "den grünen Würfel"
    assert kiste_dativ("linke Kiste") == "der linken Kiste"


def test_ari_fuehren_ohne_kamera_zaehlt_fuer_die_aufnahme(tmp_path, monkeypatch):
    """Seit 0.60: Maus, Finger oder Quest-Controller schicken das Ziel direkt – derselbe Weg wie die Hand."""
    from duckpilot.server.runtime import Runtime

    rt = _laufzeit(tmp_path, monkeypatch)
    gesendet = []

    async def broadcast(m):
        gesendet.append(m)

    rt.alltag = SimpleNamespace(touch=lambda: None)
    rt.broadcast = broadcast
    rt.mentor_vorgemacht = lambda: {}
    msg = {"type": "ari_fuehren", "quelle": "maus", "x": 0.22, "y": 0.06, "z": 0.08, "zu": False}
    asyncio.run(Runtime._mentor_hand(rt, msg))
    assert rt._mentor_ziel[1] == {"x": 0.22, "y": 0.06, "z": 0.08, "greifer": 45.0}
    for _ in range(40):
        rt.backend.step(0.05)
    from duckpilot import arm_kinematik as K
    spitze = K.spitze(rt.backend.gelenke)[0]
    assert abs(spitze[0] - 0.22) < 0.02 and abs(spitze[1] - 0.06) < 0.02
    # Kaputtes Ziel: nichts passiert
    rt._mentor_zuletzt = 0.0
    asyncio.run(Runtime._mentor_hand(rt, {"type": "ari_fuehren", "x": "x"}))
    assert rt._mentor_ziel[1]["x"] == 0.22
