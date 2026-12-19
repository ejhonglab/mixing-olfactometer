#!/usr/bin/env python3
"""Run one olfactometer config per set of septum vials, washing the needles before each.

    run_stage.py /dev/ttyUSB1 configs/                 every config in the folder
    run_stage.py /dev/ttyUSB1 odors_2.yaml odors_4.yaml
    run_stage.py /dev/ttyUSB1 configs/ -- -y           what follows -- is passed to olf
    run_stage.py /dev/ttyUSB1 --flush                  olf-flush through every set in turn
    run_stage.py /dev/ttyUSB1 --wash-only              wash the needles, and leave them in the wash rows

The port is the stage's (the driver board's port B). A config runs on the set
its file name ends in, as with run_sets.py; ``--sets`` gives the sets instead.

The stage is homed first. Then, for each config: the tray goes to the wash
rows, the head goes down, the wash command runs (by default ``olf-flush
--at-once 5 --vacuum -n 1``: the odor valves five at a time, with the vacuum
valve open, so the flush is drawn backwards out of the needles), and the head
comes up; the tray goes to the set, the head goes down, and ``olf`` runs the
config. After the last, the needles are washed again and left down in the wash
rows.

**Lost steps.** The lift's count is checked when the head comes up, and the
tray's each time it comes home to the wash rows, which it does after every
recording. If either was off, the recording just made may have had the wrong
vials or depth: it is named, and nothing more is run.

If a command fails or is interrupted, nothing more is run and the stage is
left where it is (the head may be down): shut the valves, then
``stage.py PORT up``.

Needs pyserial, and the olfactometer software on the PATH.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys

from run_sets import jobs, parse_sets, told
from stage import Stage, StageError

WASH = "olf-flush --at-once 5 --vacuum -n 1"
MOST_SETS = 20  # the firmware's limit on its sets setting


class LostSteps(StageError):
    """A switch closed away from the count after a recording: it may have been at the wrong place."""


def call(command: list[str]) -> int:
    """Run a command, and wait for it."""
    return subprocess.call(command)


def run(stage: Stage, todo: list[tuple[int, list[str]]], wash: list[str] | None = None, runner=call, say=print) -> int:
    """Home, then wash and run each command with its set's needles in; stop at the first that fails.

    Args:
        stage: the stage, as just opened (so not homed)
        todo: (set, command) in order
        wash: the command run with the needles in the wash rows before each
            set and after the last; None to only bring the tray home between
            sets (which still checks its count)
        runner: called with each command; returns its exit code
        say: called with a line of progress

    Returns:
        The exit code of the command that failed, or 0.

    Raises:
        StageError: the stage did not do what was asked.  LostSteps if that
            was found just after a recording, which may then have been at the
            wrong place.
    """
    stage.home()
    say("homed: the head is up, over the wash rows")
    last = None  # (set, command) of the recording just made

    def checked(move):
        try:
            return move()
        except StageError as e:
            if last and e.lost:
                n, command = last
                raise LostSteps(f"{e}. The recording on set {n} ({shlex.join(command)}) may have been at the wrong place") from e
            raise

    def wash_needles() -> int:
        checked(lambda: stage.go(0))
        if wash is None:
            return 0
        stage.down()
        say(f"washing: {shlex.join(wash)}")
        code = runner(wash)
        if code:
            say(f"stopped: the wash exited with {code}. The needles are down in the wash rows")
        return code

    for n, command in todo:
        code = wash_needles()
        if code:
            return code
        last = None
        stage.up()
        stage.go(n)
        stage.down()
        say(f"set {n}, needles in: {shlex.join(command)}")
        code = runner(command)
        if code:
            say(f"stopped: that exited with {code}. The needles are still down in set {n}")
            return code
        last = (n, command)
        checked(stage.up)
    code = wash_needles()
    if not code:
        say("done: the needles are down in the wash rows" if wash else "done: the head is up, over the wash rows")
    return code


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    extra = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1 :]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog="Arguments after -- are passed on to olf, or to olf-flush with --flush.")
    ap.add_argument("port", help="serial port of the stage's controller, e.g. /dev/ttyUSB1")
    ap.add_argument("configs", nargs="*", help="config files, or one folder of them")
    ap.add_argument("--sets", type=parse_sets, help="the set for each config, or the sets to flush (by default all)")
    ap.add_argument("--flush", action="store_true", help="run olf-flush through each set, instead of configs")
    ap.add_argument("--wash-only", action="store_true", help="only wash the needles")
    ap.add_argument("--wash", default=WASH, help=f"the command that washes the needles (default: {WASH})")
    ap.add_argument("--no-wash", action="store_true", help="do not wash: only bring the tray home between sets")
    ap.add_argument("--olf", default="olf", help="the command that runs a config (default: olf)")
    ap.add_argument("--olf-flush", default="olf-flush", help="the command that flushes with --flush (default: olf-flush)")
    ap.add_argument("--no-cassette-set", action="store_true", help="do not pass --cassette-set to olf (for an olf that does not take it)")
    ap.add_argument("--dry-run", action="store_true", help="only print what would be run")
    args = ap.parse_args(argv)
    if (args.flush or args.wash_only) and args.configs:
        ap.error("--flush and --wash-only take no configs")
    if args.wash_only and (args.flush or args.no_wash or args.sets):
        ap.error("--wash-only goes with none of --flush, --no-wash and --sets")
    wash = None if args.no_wash else shlex.split(args.wash)
    try:
        todo, flush_all = [], False
        if args.flush:
            todo = [(n, shlex.split(args.olf_flush) + extra) for n in args.sets or []]
            flush_all = not args.sets
            if any(not 1 <= n <= MOST_SETS for n, _ in todo):
                raise ValueError(f"--sets: each must be 1 to {MOST_SETS}")
        elif not args.wash_only:
            todo = [(n, shlex.split(args.olf) + told(n, args.no_cassette_set) + extra + [str(f)]) for n, f in jobs(args.configs, args.sets, MOST_SETS)]
        if args.dry_run:
            if flush_all:
                print(f"each set the stage holds: {shlex.join(shlex.split(args.olf_flush) + extra)}")
            for n, command in todo:
                print(f"set {n}: {shlex.join(command)}")
            print(f"wash before each set and after the last: {shlex.join(wash) if wash else '(none)'}")
            return 0
        with Stage.open(args.port) as stage:
            sets = stage.sets()
            if flush_all:
                todo = [(n, shlex.split(args.olf_flush) + extra) for n in range(1, sets + 1)]
            beyond = sorted({n for n, _ in todo if n > sets})
            if beyond:
                raise ValueError(f"the stage holds {sets} sets (its sets setting), so there is no set {', '.join(map(str, beyond))}")
            return run(stage, todo, wash)
    except LostSteps as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (StageError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted: the stage is where it was, and the head may be down. Shut the valves, then: stage.py PORT up", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
