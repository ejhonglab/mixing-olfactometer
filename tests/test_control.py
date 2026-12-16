"""The selector's firmware, built for this computer with a simulated motor and
encoder (control/sim), and driven through the host tool."""

import importlib.util
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CONTROL = ROOT / "control"

spec = importlib.util.spec_from_file_location("select_set", CONTROL / "select_set.py")
select_set = importlib.util.module_from_spec(spec)
spec.loader.exec_module(select_set)

pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++ to build the simulator")


@pytest.fixture(scope="session")
def simulator(tmp_path_factory):
    exe = tmp_path_factory.mktemp("sim") / "selector"
    sources = [str(CONTROL / "firmware" / "selector" / "selector.ino"), str(CONTROL / "sim" / "main.cpp")]
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Werror", "-I", str(CONTROL / "sim"), "-x", "c++", *sources, "-o", str(exe)], check=True)
    return exe


class Pipe:
    """The simulator's stdin and stdout, as a serial port."""

    def __init__(self, exe, **env):
        self.process = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ, **{k: str(v) for k, v in env.items()}})

    def write(self, data):
        self.process.stdin.write(data)

    def flush(self):
        self.process.stdin.flush()

    def readline(self):
        return self.process.stdout.readline()

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)

    def turn(self, i, deg):
        """Turn a shaft by hand, as when fitting the zero key."""
        self.write(f"!turn {i} {deg}\n".encode())

    def seconds(self):
        self.write(b"!time\n")
        self.flush()
        return float(self.readline())


@pytest.fixture
def connect(simulator):
    opened = []

    def start(calibrate=True, count=1, **env):
        pipe = Pipe(simulator, **env)
        opened.append(pipe)
        selector = select_set.Selector(pipe)
        assert selector.ready()["fw"] == "1"
        if count != 1:
            selector.set_count(count)
        if calibrate:  # as with the zero key: held at position 0, then at 1
            for i in range(count):
                selector.zero(i)
                pipe.turn(i, 60)
                selector.one(i)
                pipe.turn(i, -60)
        return selector, pipe

    yield start
    for pipe in opened:
        pipe.close()


def test_refuses_to_move_until_calibrated(connect):
    selector, pipe = connect(calibrate=False)
    assert selector.position() is None
    with pytest.raises(select_set.SelectorError, match="not calibrated"):
        selector.select(1)
    selector.zero(0)
    with pytest.raises(select_set.SelectorError, match="not calibrated"):
        selector.select(1)
    with pytest.raises(select_set.SelectorError, match="60 degrees"):
        selector.one(0)  # the shaft was not turned to position 1
    pipe.turn(0, 60)
    selector.one(0)
    assert selector.position() == 1


@pytest.mark.parametrize("env", [{}, {"SIM_OFFSET": 200}, {"SIM_SENSE": -1, "SIM_OFFSET": 359}, {"SIM_MOTOR": -1}, {"SIM_SENSE": -1, "SIM_MOTOR": -1, "SIM_NOISE": 2}])
def test_goes_to_every_position(connect, env):
    """Whichever way the encoder counts and the motor is wired."""
    selector, _ = connect(**env)
    for n in (1, 2, 3, 4, 5, 0, 3, 1, 5, 0):
        selector.select(n)
        status = selector.status()
        assert status["pos"] == str(n)
        off = (float(status["a"]) - 60 * n + 180) % 360 - 180
        assert abs(off) < 1.5


def test_takes_the_short_way_and_a_few_seconds(connect):
    selector, pipe = connect()
    selector.select(1)
    t0 = pipe.seconds()
    selector.select(2)
    t1 = pipe.seconds()
    selector.select(0)  # 120 degrees back, not 240 on
    t2 = pipe.seconds()
    assert 1.0 < t1 - t0 < 2.5 and (t2 - t1) < 2.2 * (t1 - t0)


def test_two_selectors_have_to_agree(connect):
    selector, pipe = connect(count=2, SIM_OFFSET="10,250", SIM_SENSE="1,-1")
    selector.select(4)
    assert selector.status()["a"].count(",") == 1 and selector.position() == 4
    pipe.turn(1, 60)  # someone turned the second one by hand
    assert selector.position() is None
    selector.select(4)
    assert selector.position() == 4


def test_reports_a_motor_that_gets_stuck(connect):
    selector, _ = connect(SIM_STALL="1000,100", count=2)
    selector.select(1)
    with pytest.raises(select_set.SelectorError, match="selector 1: stalled"):
        selector.select(2)
    assert selector.position() is None  # the first one is at 2, the second is not


def test_reports_a_shaft_that_springs_back(connect):
    """As when a bar pushes its cam back once the motor is switched off."""
    selector, _ = connect(SIM_DROOP=8)
    with pytest.raises(select_set.SelectorError, match="did not stay in place"):
        selector.select(1)


def test_rejects_bad_commands(connect):
    selector, _ = connect()
    with pytest.raises(ValueError):
        selector.select(6)
    for text, why in (("g 9", "0 to 5"), ("g", "number"), ("x 1", "unknown"), ("z 3", "no such selector"), ("n 3", "1 or 2")):
        with pytest.raises(select_set.SelectorError, match=why):
            selector.command(text)
    assert selector.position() == 0  # none of that moved it


def test_command_line_needs_a_sensible_request(capsys):
    for argv in (["port", "nonsense"], ["port", "zero"], ["port", "3", "1"]):
        with pytest.raises(SystemExit):
            select_set.main(argv)
    capsys.readouterr()
