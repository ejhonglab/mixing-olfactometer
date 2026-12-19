"""control/run_stage.py and control/stage.py, driving the septum stage's firmware
built for this computer (control/sim/stage.cpp)."""

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

CONTROL = Path(__file__).resolve().parent.parent / "control"


def load(name):
    spec = importlib.util.spec_from_file_location(name, CONTROL / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # run_stage imports run_sets and stage by name
    spec.loader.exec_module(module)
    return module


load("select_set")
load("run_sets")
stage_py = load("stage")
run_stage = load("run_stage")

needs_gxx = pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++ to build the simulator")


class Simulated:
    """The simulator as a serial port: write(bytes), readline() -> bytes."""

    def __init__(self, exe, **env):
        self.process = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ, **{k: str(v) for k, v in env.items()}})

    def write(self, data):
        self.process.stdin.write(data)
        self.process.stdin.flush()

    def readline(self):
        return self.process.stdout.readline()

    def sim(self):
        """Where the simulated tray and head really are (mm)."""
        self.write(b"!sim\n")
        line = self.readline().decode()
        values = dict(item.split("=", 1) for item in line.split() if "=" in item)
        return {k: float(values[k]) for k in ("tray", "head")}

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)


@pytest.fixture
def connect(simulator):
    opened = []

    def start(**env):
        port = Simulated(simulator, **env)
        opened.append(port)
        stage = stage_py.Stage(port)
        stage.ready()
        return stage, port

    yield start
    for port in opened:
        port.close()


def where(port):
    """The group under the head (0 the wash rows, by the simulator's 60 mm
    between groups, 1 mm past home) and whether the needles are in."""
    sim = port.sim()
    group = (sim["tray"] + 1.0) / 60.0
    assert abs(group - round(group)) < 0.001
    return round(group), abs(sim["head"] - 32.0) < 0.01


@needs_gxx
def test_washes_then_runs_each_set_with_its_needles_in(connect):
    stage, port = connect(SIM_TRAY=200, SIM_HEAD=20)
    seen = []

    def runner(command):
        seen.append((command[0], where(port)))
        return 0

    lines = []
    todo = [(2, ["olf", "a_2.yaml"]), (5, ["olf", "a_5.yaml"])]
    assert run_stage.run(stage, todo, ["wash"], runner, say=lines.append) == 0
    assert seen == [("wash", (0, True)), ("olf", (2, True)), ("wash", (0, True)), ("olf", (5, True)), ("wash", (0, True))]
    assert where(port) == (0, True)
    assert lines[-1] == "done: the needles are down in the wash rows"


@needs_gxx
def test_without_a_wash_the_tray_still_comes_home_between_sets(connect):
    stage, port = connect()
    seen = []
    assert run_stage.run(stage, [(1, ["a"]), (3, ["b"])], None, lambda c: seen.append(where(port)) or 0, say=lambda line: None) == 0
    assert seen == [(1, True), (3, True)]
    assert where(port) == (0, False)


@needs_gxx
@pytest.mark.parametrize("push", ["tray 4", "tray -4", "lift 2"])
def test_lost_steps_during_a_recording_name_it_and_stop(connect, push):
    stage, port = connect()
    seen = []

    def runner(command):
        seen.append(command)
        if command == ["olf", "a_2.yaml"]:
            port.write(f"!push {push}\n".encode())
        return 0

    with pytest.raises(run_stage.LostSteps, match=r"recording on set 2 \(olf a_2.yaml\) may have been at the wrong place"):
        run_stage.run(stage, [(1, ["olf", "a_1.yaml"]), (2, ["olf", "a_2.yaml"]), (3, ["olf", "a_3.yaml"])], ["wash"], runner, say=lambda line: None)
    assert ["olf", "a_3.yaml"] not in seen


@needs_gxx
def test_stops_at_a_command_that_fails_with_the_needles_left_in(connect):
    stage, port = connect()
    lines = []
    assert run_stage.run(stage, [(1, ["a"]), (2, ["b"])], ["wash"], lambda c: 3 if c == ["a"] else 0, say=lines.append) == 3
    assert where(port) == (1, True)
    assert "still down in set 1" in lines[-1]
    stage, port = connect()
    assert run_stage.run(stage, [(1, ["a"])], ["wash"], lambda c: 4 if c == ["wash"] else 0, say=lines.append) == 4
    assert where(port) == (0, True)


@needs_gxx
def test_a_driver_that_does_not_answer_stops_before_anything_runs(connect):
    stage, port = connect(SIM_TMC="1,0")
    seen = []
    with pytest.raises(stage_py.StageError, match="lift's driver does not answer"):
        run_stage.run(stage, [(1, ["a"])], ["wash"], lambda c: seen.append(c) or 0, say=lambda line: None)
    assert seen == []


class Lines:
    def __init__(self, *lines):
        self.lines = [line.encode() + b"\n" for line in lines]

    def write(self, data):
        pass

    def readline(self):
        return self.lines.pop(0) if self.lines else b""


def test_refuses_other_firmware():
    with pytest.raises(stage_py.StageError, match="selector firmware"):
        stage_py.Stage(Lines("ok ready pos=- fw=1 sketch=selector src=-")).ready()
    with pytest.raises(stage_py.StageError, match="unknown firmware"):
        stage_py.Stage(Lines("ok ready pos=- fw=1")).ready()


def test_warns_of_firmware_from_other_sources(capsys):
    stage_py.Stage(Lines("ok ready at=- fw=1 sketch=stage src=0123456789abcdef")).ready()
    assert "olf-upload --second stage" in capsys.readouterr().err


def test_lost_steps_are_told_apart():
    assert stage_py.StageError("lost steps: the tray home switch closed 1.00 mm from where counted").lost
    assert stage_py.StageError("the head-up switch did not close where counted (steps lost, or the switch is broken)").lost
    assert not stage_py.StageError("the head-up switch did not close (not connected?)").lost


def test_dry_run(tmp_path, capsys):
    for name in ("x_1.yaml", "x_7.yaml"):
        (tmp_path / name).write_text("")
    assert run_stage.main(["port", str(tmp_path), "--dry-run", "--", "-y"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == f"set 1: olf --cassette-set 1 -y {tmp_path / 'x_1.yaml'}"
    assert out[1].startswith("set 7: ")
    assert out[2] == f"wash before each set and after the last: {run_stage.WASH}"
    assert run_stage.main(["port", "--flush", "--dry-run", "--no-wash"]) == 0
    assert capsys.readouterr().out.splitlines() == ["each set the stage holds: olf-flush", "wash before each set and after the last: (none)"]
    assert run_stage.main(["port", "--wash-only", "--dry-run"]) == 0
    assert run_stage.main(["port", "--flush", "--sets", "21", "--dry-run"]) == 1
    with pytest.raises(SystemExit):
        run_stage.main(["port", str(tmp_path), "--wash-only"])
