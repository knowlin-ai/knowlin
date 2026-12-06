"""Start bleibt schlank: numpy wird erst beim ersten Rechnen geladen (0.59)."""

import subprocess
import sys
import textwrap


def test_numpy_nicht_beim_start(tmp_path):
    code = textwrap.dedent(f"""
        import sys
        from duckpilot.config import load
        from duckpilot.server.app import Runtime, create_app
        from fastapi.testclient import TestClient
        rt = Runtime(load(memory_path={str(tmp_path / 'm.json')!r}))
        with TestClient(create_app(rt)) as c:
            c.get('/api/ari_lernen')
        print('numpy' in sys.modules)
    """)
    env = {"XDG_DATA_HOME": str(tmp_path), "DUCKPILOT_SETTINGS": str(tmp_path / "s.json"),
           "DUCKPILOT_OFFLINE": "1", "PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120, env=env)
    assert r.returncode == 0, r.stderr[-2000:]
    assert r.stdout.strip().endswith("False")


def test_spaeter_laden_ersetzt_sich():
    from duckpilot.spaeter_laden import numpy_spaeter
    ns: dict = {}
    ns["np"] = numpy_spaeter(ns)
    assert ns["np"].zeros(2).shape == (2,)
    import numpy
    assert ns["np"] is numpy


def test_kinematik_rechnet_noch():
    from duckpilot import arm_kinematik as K
    assert K.rahmen is not None
    assert len(K._kette()) == len(K.KETTE)
