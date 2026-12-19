"""The septum stage's firmware, built for this computer with a simulated tray,
lift, switches and drivers (control/sim/stage.cpp)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

CONTROL = Path(__file__).resolve().parent.parent / "control"

pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++ to build the simulator")


@pytest.fixture(scope="session")
def simulator(tmp_path_factory):
    exe = tmp_path_factory.mktemp("sim") / "stage"
    sources = [str(CONTROL / "firmware" / "stage" / "stage.ino"), str(CONTROL / "sim" / "stage.cpp")]
    subprocess.run(["g++", "-std=c++17", "-O1", "-Wall", "-Werror", "-I", str(CONTROL / "sim"), "-x", "c++", *sources, "-o", str(exe)], check=True)
    return exe


class Stage:
    """The simulator, talked to line by line."""

    def __init__(self, exe, **env):
        self.process = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env={**os.environ, **{k: str(v) for k, v in env.items()}})
        self.ready = self.line()

    def line(self):
        return self.process.stdout.readline().strip()

    def send(self, text):
        self.process.stdin.write(text + "\n")
        self.process.stdin.flush()

    def __call__(self, text):
        """Send a command; its reply."""
        self.send(text)
        return self.line()

    def ok(self, text):
        reply = self(text)
        assert reply.startswith("ok"), f"{text}: {reply}"
        return fields(reply)

    def err(self, text, match):
        reply = self(text)
        assert reply.startswith("err ") and match in reply, f"{text}: {reply}"
        return reply

    def sim(self):
        self.send("!sim")
        values = fields(self.line())
        return {k: v if "," in v else float(v) for k, v in values.items()}

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)


def fields(line):
    return dict(item.split("=", 1) for item in line.split() if "=" in item)


@pytest.fixture
def stage(simulator):
    opened = []

    def start(*settings, **env):
        s = Stage(simulator, **env)
        opened.append(s)
        for item in settings:
            s.ok(f"set {item}")
        return s

    yield start
    for s in opened:
        s.close()


def safe(s):
    """Nothing pushed into an end, the tray never moved with needles in, and the motors are off."""
    sim = s.sim()
    assert sim["crash"] == 0 and sim["unsafe"] == 0 and sim["en"] == "0,0"
    return sim


@pytest.mark.parametrize("env", [{}, {"SIM_TRAY": -0.5, "SIM_HEAD": -0.2}, {"SIM_HEAD": 32.0}, {"SIM_TRAY": 300.0, "SIM_HEAD": 0.0}])
def test_home_lifts_first_then_finds_the_wash_rows(stage, env):
    s = stage(**env)
    assert s.ready.startswith("ok ready") and fields(s.ready)["at"] == "-"
    assert fields(s.ready)["sketch"] == "stage" and fields(s.ready)["src"] == "-"
    state = s.ok("home")
    assert state["at"] == "0" and state["head"] == "up" and state["lost"] == "00"
    sim = safe(s)
    assert abs(sim["tray"] - -1.0) < 0.02 and abs(sim["head"]) < 0.01


def test_each_group_down_and_up(stage):
    s = stage("hall 1", "head_down 1")
    s.ok("home")
    for n in (1, 2, 5, 3, 0, 4, 0):
        state = s.ok(f"go {n}")
        assert state["at"] == str(n) and state["hall"] == str(n + 1)
        assert abs(s.sim()["tray"] - (60 * n - 1)) < 0.02
        assert s.ok("down")["head"] == "down"
        assert abs(s.sim()["head"] - 32.0) < 0.01
        assert s.ok("up")["head"] == "up"
    safe(s)


def test_takes_seconds_not_minutes(stage):
    s = stage()
    s.ok("home")
    s.send("!time")
    t0 = float(s.line())
    s.ok("go 5")
    s.ok("down")
    s.send("!time")
    t1 = float(s.line())
    assert 20 < t1 - t0 < 60  # 300 mm at 20 mm/s, and 32 mm at 2 mm/s


def test_refuses_to_move_before_home_and_the_tray_with_the_head_down(stage):
    s = stage(SIM_HEAD=20.0)
    s.err("go 1", "not homed")
    s.err("down", "not homed")
    assert s.ok("up")["head"] == "up"  # always safe: it lifts until the switch closes
    s.err("go 1", "not homed")
    s.ok("home")
    s.ok("go 2")
    s.ok("down")
    s.err("go 1", "the head is not up")
    s.err("go 9", "no such group")
    s.err("go", "expected a number")
    s.err("jump", "unknown command")
    safe(s)


def test_the_tray_stops_if_the_head_leaves_its_switch(stage):
    s = stage()
    s.ok("home")
    s.send("!open 2")
    s.err("go 3", "the head is not up")
    s.send("!open 0")
    s.ok("go 3")
    safe(s)


def test_lost_steps_of_the_tray_are_caught_coming_home(stage):
    s = stage()
    s.ok("home")
    s.ok("go 4")
    s.send("!push tray -2.0")  # as if it had lost 2 mm of steps on the way out
    s.ok("go 3")
    s.err("go 0", "lost steps: the tray home switch closed 2.00 mm")
    state = s.ok("?")
    assert state["lost"] == "10" and state["at"] == "0"
    assert abs(safe(s)["tray"] - -1.0) < 0.02  # counted from the switch again
    assert s.ok("home")["lost"] == "00"


def test_a_tray_further_out_than_counted_has_to_be_homed_again(stage):
    s = stage()
    s.ok("home")
    s.ok("go 2")
    s.send("!push tray 2.0")
    s.err("go 0", "did not close where counted")
    s.err("go 1", "not homed")
    s.ok("home")
    safe(s)


def test_lost_steps_of_the_lift_are_caught_lifting(stage):
    s = stage()
    s.ok("home")
    s.ok("down")
    s.send("!push lift -1.0")
    s.err("up", "lost steps: the head-up switch closed")
    assert s.ok("?")["lost"] == "01"
    safe(s)


def test_the_head_down_switch_ends_down(stage):
    s = stage("head_down 1", SIM_STROKE=31.8)
    s.ok("home")
    assert s.ok("down")["lift"] == "31.80"
    s.ok("up")
    s.send("!fit 0")  # its wire came off
    s.err("down", "the head-down switch did not close (not connected?)")
    assert safe(s)["head"] <= 32.5  # no further than the travel allows
    s.send("!fit 3")
    s.ok("up")


def test_a_head_down_switch_far_from_the_count_is_an_error(stage):
    s = stage("head_down 1", SIM_STROKE=30.0)
    s.ok("home")
    s.err("down", "the head-down switch closed -2.00 mm from lift_mm")
    assert s.ok("?")["lost"] == "01"


def test_lifts_by_the_travel_at_most(stage):
    """Without its switch the lift cannot find the top: it stops after its travel."""
    s = stage(SIM_HEAD=10.0, SIM_OPEN=2)
    s.err("home", "the head-up switch did not close (not connected?)")
    assert s.sim()["head"] < -3.0 + 0.01  # it went up 33.5 mm, into the top
    s = stage(SIM_HEAD=32.0, SIM_OPEN=2, SIM_FIT=1)
    s.ok("set head_down 1")
    s.err("home", "did not close")
    assert s.sim()["head"] > -1.0  # the head-down switch said where it was: 32.5 mm up at most


def test_hall_switches_have_to_read_the_group(stage):
    s = stage("hall 1", SIM_FIT=0)
    s.err("home", "the Hall switches read no group (not connected?)")
    s = stage("hall 1", SIM_GROUP=61)  # magnets in the wrong places, or a count that is off
    s.ok("home")
    s.ok("go 1")
    s.err("go 4", "the Hall switches read no group")
    s = stage("hall 1", SIM_GROUP=30, SIM_SETS=10)
    s.ok("home")
    s.err("go 1", "between two groups")
    s.err("set sets 7", "6 sets apart at most")


def test_sees_sensors_that_are_not_configured(stage):
    s = stage()
    s.ok("home")
    s.ok("go 3")
    s.ok("down")
    state = s.ok("?")
    assert state["fitted"] == "00"
    assert state["seen"] == "111111"  # all six have read active, so all six are wired


def test_reversed_motors(stage):
    s = stage("tray_reverse 1", "lift_reverse 1", SIM_REV=3)
    s.ok("home")
    s.ok("go 2")
    s.ok("down")
    s.ok("up")
    assert abs(safe(s)["tray"] - 119.0) < 0.02


def test_drivers_are_set_over_the_serial_line(stage):
    s = stage("tray_current 50", "lift_current 60")
    assert fields(s.ready)["drv"] == "ok,ok"
    s.ok("home")
    sim = s.sim()
    assert sim["ms"] == "8,8"
    tray, lift = (int(v) for v in sim["ihold_irun"].split(","))
    assert (tray >> 8) & 31 == 15 and tray & 31 == 7 and (lift >> 8) & 31 == 18


def test_a_driver_that_does_not_answer(stage):
    s = stage(SIM_TMC="1,0", SIM_JP8=0)
    assert fields(s.ready)["drv"] == "ok,-"
    s.ok("home")
    s.ok("down")
    assert abs(s.sim()["head"] - 32.0) < 0.01  # from its pins: 8 microsteps
    s = stage(SIM_TMC="1,0", SIM_HEAD=0.0)
    s.ok("home")
    s.ok("down")
    assert abs(s.sim()["head"] - 8.0) < 0.01  # with JP8 closed: 32 microsteps, so a quarter of the way
    assert s.ok("up")["lost"] == "00"


def test_driver_flags(stage):
    s = stage(SIM_DRV="0xC0,0x1")
    s.ok("home")
    assert s.ok("?")["drv"] == "ola+olb,otpw"
    s.send("!drv 1 2")
    s.err("down", "overheating or a short")
    safe(s)


def test_settings(stage):
    s = stage()
    listed = s.ok("set")
    assert listed["sets"] == "5" and listed["lift_mm"] == "32.000" and listed["tray_steps_per_mm"] == "200.000"
    s.ok("home")
    assert s.ok("set group_mm 30")["group_mm"] == "30.000"
    s.err("go 1", "not homed")  # a change of setting needs a home
    s.err("set group_mm", "set <name> <value>")
    s.err("set bogus 1", "no such setting")
    s.err("set sets 2.5", "whole number")
    s.err("set lift_mm 500", "out of range")
    s.err("set tol_mm x", "expected a number")
    s.ok("defaults")
    assert s.ok("set")["group_mm"] == "60.000"
