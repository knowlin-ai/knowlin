"""numpy erst beim ersten Gebrauch laden (seit 0.59, Maintainer: Start schneller).

Auf Windows kostete das erste `import numpy` beim Start etwa 4–5 s (Protokoll vom 28.11.). Beim Start braucht Knowlin
numpy nicht – erst beim Lernen, Backen oder Rechnen am Arm. Module, die es oben importieren würden, schreiben stattdessen

    np = numpy_spaeter(globals())

Beim ersten Zugriff (`np.array`) lädt das numpy und ersetzt sich im Modul selbst durch das echte – danach gibt es keinen
Umweg mehr, auch nicht in schnellen Schleifen. Typangaben wie `np.ndarray` stören nicht (`from __future__ import
annotations`).
"""

from __future__ import annotations

from typing import Any


class _Spaeter:
    def __init__(self, modul: dict[str, Any], name: str) -> None:
        self._modul = modul
        self._name = name

    def __getattr__(self, attr: str) -> Any:
        import numpy

        self._modul[self._name] = numpy
        return getattr(numpy, attr)


def numpy_spaeter(modul: dict[str, Any], name: str = "np") -> Any:
    return _Spaeter(modul, name)
