"""The selector's firmware, built for this computer with a simulated motor and
encoder (control/sim), and driven through the host tool."""

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CONTROL = ROOT / "control"


def load(name):
    spec = importlib.util.spec_from_file_location(name, CONTROL / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # run_sets imports select_set by name
    spec.loader.exec_module(module)
    return module


select_set = load("select_set")
run_sets = load("run_sets")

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


# ----------------------------------------------------------------------
# One config per set
# ----------------------------------------------------------------------
def test_a_config_runs_on_the_set_its_name_ends_in(tmp_path):
    for name in ("odors_3.yaml", "odors_1.yaml", "odors_10.txt", "odors_2.json"):
        (tmp_path / name).write_text("")
    assert [(n, f.name) for n, f in run_sets.jobs([str(tmp_path)])] == [(1, "odors_1.yaml"), (2, "odors_2.json"), (3, "odors_3.yaml")]
    files = [str(tmp_path / "odors_3.yaml"), str(tmp_path / "odors_1.yaml")]
    assert [n for n, _ in run_sets.jobs(files)] == [3, 1]
    assert [n for n, _ in run_sets.jobs(files, [5, 4])] == [5, 4]
    (tmp_path / "odors_7.yaml").write_text("")
    for configs, sets, why in (
        ([str(tmp_path)], None, "_1 to _5"), (files, [1], "2 configs, but 1 sets"), (files, [0, 6], "must be 1 to 5"),
        ([str(tmp_path / "none_1.yaml")], None, "not a file"), ([], None, "no configs"),
    ):
        with pytest.raises(ValueError, match=why):
            run_sets.jobs(configs, sets)


def test_each_command_runs_with_its_set_open(connect):
    selector, _ = connect(count=2)
    seen = []
    runner = lambda command: seen.append((command[-1], selector.position())) or 0  # noqa: E731
    lines = []
    assert run_sets.run(selector, [(2, ["olf", "a_2.yaml"]), (5, ["olf", "a_5.yaml"])], runner, say=lines.append) == 0
    assert seen == [("a_2.yaml", 2), ("a_5.yaml", 5)]
    assert selector.position() == 0 and lines[-1] == "every set is shut"
    assert run_sets.run(selector, [(3, ["olf-flush"])], runner, leave_open=True, say=lines.append) == 0
    assert selector.position() == 3


def test_stops_at_a_command_that_fails_and_leaves_the_selector(connect):
    selector, _ = connect()
    seen = []
    runner = lambda command: seen.append(command[-1]) or (3 if command[-1] == "b" else 0)  # noqa: E731
    assert run_sets.run(selector, [(1, ["a"]), (2, ["b"]), (3, ["c"])], runner, say=lambda line: None) == 3
    assert seen == ["a", "b"] and selector.position() == 2


def test_runs_nothing_on_a_set_that_is_not_confirmed(connect):
    selector, _ = connect(SIM_STALL=1)
    seen = []
    with pytest.raises(select_set.SelectorError):
        run_sets.run(selector, [(2, ["a"])], lambda command: seen.append(command) or 0, say=lambda line: None)
    assert seen == []


def test_dry_run_lists_the_commands(tmp_path, capsys):
    (tmp_path / "x_2.yaml").write_text("")
    assert run_sets.main(["port", str(tmp_path), "--dry-run", "--", "-y"]) == 0
    assert capsys.readouterr().out.strip() == f"set 2: olf --cassette-set 2 -y {tmp_path / 'x_2.yaml'}"
    # the set told to olf is the one that is opened, also when --sets gives it
    assert run_sets.main(["port", str(tmp_path / "x_2.yaml"), "--sets", "5", "--dry-run"]) == 0
    assert capsys.readouterr().out.strip() == f"set 5: olf --cassette-set 5 {tmp_path / 'x_2.yaml'}"
    assert run_sets.main(["port", str(tmp_path), "--dry-run", "--no-cassette-set"]) == 0
    assert capsys.readouterr().out.strip() == f"set 2: olf {tmp_path / 'x_2.yaml'}"
    assert run_sets.main(["port", "--flush", "--sets", "1,3", "--dry-run", "--", "-n", "4"]) == 0
    assert capsys.readouterr().out.splitlines() == ["set 1: olf-flush -n 4", "set 3: olf-flush -n 4"]
    assert run_sets.main(["port", str(tmp_path / "x_9.yaml"), "--dry-run"]) == 1
    assert run_sets.main(["port", "--flush", "--sets", "7", "--dry-run"]) == 1
    capsys.readouterr()
