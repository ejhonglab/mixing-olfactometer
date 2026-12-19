from pathlib import Path
import subprocess

import pytest

CONTROL = Path(__file__).resolve().parent.parent / "control"


@pytest.fixture(scope="session")
def simulator(tmp_path_factory):
    """The septum stage's firmware, built for this computer with a simulated tray,
    lift, switches and drivers (control/sim/stage.cpp)."""
    exe = tmp_path_factory.mktemp("sim") / "stage"
    sources = [str(CONTROL / "firmware" / "stage" / "stage.ino"), str(CONTROL / "sim" / "stage.cpp")]
    subprocess.run(["g++", "-std=c++17", "-O1", "-Wall", "-Werror", "-I", str(CONTROL / "sim"), "-x", "c++", *sources, "-o", str(exe)], check=True)
    return exe
