#!/usr/bin/env python3
"""Run one olfactometer config per set of vials, selecting each set first.

    run_sets.py /dev/ttyUSB0 configs/                 every config in the folder
    run_sets.py /dev/ttyUSB0 odors_2.yaml odors_4.yaml
    run_sets.py /dev/ttyUSB0 configs/ -- -y           what follows -- is passed to olf
    run_sets.py /dev/ttyUSB0 --flush                  olf-flush on every set in turn
    run_sets.py /dev/ttyUSB0 --flush --sets 1,2,3 -- -n 4

A config runs on the set its file name ends in: ``odors_3.yaml`` on set 3.
That is the number by which ``olf`` orders the configs of a folder, so a
folder of five configs is five recordings, one per set.  ``--sets`` gives
the sets instead, in the order of the configs.

Before each config, the selector opens its set, and the config only starts if
every selector confirms it.  ``olf`` then waits for Enter, as usual, unless it
is passed ``-y``.  After the last one, every set is shut again (not with
``--leave-open``).  If a config fails or is interrupted, nothing more is run
and the selector is left where it is, since a valve may still be open: shut
the valves, then run ``select_set.py PORT 0``.

``olf`` shuts every odor valve when a config ends, which is what the selector
needs to move.  Do not move it by other means while a config runs.

``olf`` is told the set with ``--cassette-set``, so that the odor delay it
saves with the recording is that of this set's place on the carrier tube.
``--no-cassette-set`` leaves that out, for an ``olf`` that does not know it.

Needs pyserial, and the olfactometer software on the PATH.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

from select_set import POSITIONS, Selector, SelectorError

SUFFIXES = (".yaml", ".yml", ".json")


def set_of(config: Path, most: int = POSITIONS - 1) -> int:
    """The set a config runs on: the number its name ends in, 1 to ``most``."""
    tail = config.stem.rsplit("_", 1)[-1]
    if not tail.isdigit() or not 1 <= int(tail) <= most:
        raise ValueError(f"{config.name}: its name has to end in _1 to _{most}, the set it runs on (or pass --sets)")
    return int(tail)


def jobs(configs: list[str], sets: list[int] | None = None, most: int = POSITIONS - 1) -> list[tuple[int, Path]]:
    """(set, config) in the order to run them.

    Args:
        configs: config files, or one folder of them
        sets: the set of each config, in the order given (for a folder: sorted
            by the numbers their names end in); by default those numbers
        most: the highest set there is
    """
    paths = [Path(c) for c in configs]
    if len(paths) == 1 and paths[0].is_dir():
        paths = [f for f in paths[0].iterdir() if f.suffix in SUFFIXES]
        for f in paths:
            if not f.stem.rsplit("_", 1)[-1].isdigit():
                raise ValueError(f"{f.name}: its name has to end in a number, as olf asks of the configs in a folder")
        paths.sort(key=lambda f: int(f.stem.rsplit("_", 1)[-1]))
    if not paths:
        raise ValueError("no configs to run")
    missing = [str(f) for f in paths if not f.is_file()]
    if missing:
        raise ValueError(f"not a file: {', '.join(missing)}")
    if sets is None:
        sets = [set_of(f, most) for f in paths]
    if len(sets) != len(paths):
        raise ValueError(f"{len(paths)} configs, but {len(sets)} sets")
    for n in sets:
        if not 1 <= n <= most:
            raise ValueError(f"set {n}: must be 1 to {most}")
    return list(zip(sets, paths))


def call(command: list[str]) -> int:
    """Run a command, and wait for it."""
    return subprocess.call(command)


def run(selector: Selector, todo: list[tuple[int, list[str]]], runner=call, leave_open: bool = False, say=print) -> int:
    """Select each set and run its command; stop at the first that fails.

    Args:
        selector: the selectors
        todo: (set, command) in order
        runner: called with each command; returns its exit code
        leave_open: do not shut every set after the last command
        say: called with a line of progress

    Returns:
        The exit code of the command that failed, or 0.

    Raises:
        SelectorError: a set could not be opened, or shut at the end.  Nothing
            is run on a set that was not confirmed.  If a command fails or is
            interrupted, the selector stays where it is.
    """
    for n, command in todo:
        selector.select(n)
        say(f"set {n} is open: {shlex.join(command)}")
        code = runner(command)
        if code:
            say(f"stopped: that exited with {code}. Set {n} is still open")
            return code
    if not leave_open:
        selector.select(0)
        say("every set is shut")
    return 0


def told(n: int, leave_out: bool = False) -> list[str]:
    """What tells ``olf`` which set is open, for the odor delay it saves."""
    return [] if leave_out else ["--cassette-set", str(n)]


def parse_sets(text: str) -> list[int]:
    try:
        return [int(v) for v in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError("numbers separated by commas, such as 1,2,3") from None


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    extra = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1 :]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog="Arguments after -- are passed on to olf, or to olf-flush.")
    ap.add_argument("port", help="serial port of the selector's Arduino, e.g. /dev/ttyUSB0")
    ap.add_argument("configs", nargs="*", help="config files, or one folder of them")
    ap.add_argument("--sets", type=parse_sets, help="the set for each config, or the sets to flush (by default 1 to 5)")
    ap.add_argument("--flush", action="store_true", help="run olf-flush on each set, instead of configs")
    ap.add_argument("--olf", default="olf", help="the command that runs a config (default: olf)")
    ap.add_argument("--olf-flush", default="olf-flush", help="the command that flushes (default: olf-flush)")
    ap.add_argument("--leave-open", action="store_true", help="do not shut every set at the end")
    ap.add_argument("--no-cassette-set", action="store_true", help="do not pass --cassette-set to olf (for an olf that does not take it)")
    ap.add_argument("--dry-run", action="store_true", help="only print what would be run")
    args = ap.parse_args(argv)
    try:
        if args.flush:
            if args.configs:
                ap.error("--flush takes no configs")
            sets = args.sets or list(range(1, POSITIONS))
            if any(not 1 <= n < POSITIONS for n in sets):
                raise ValueError(f"--sets: each must be 1 to {POSITIONS - 1}")
            todo = [(n, shlex.split(args.olf_flush) + extra) for n in sets]
        else:
            todo = [(n, shlex.split(args.olf) + told(n, args.no_cassette_set) + extra + [str(f)]) for n, f in jobs(args.configs, args.sets)]
        if args.dry_run:
            for n, command in todo:
                print(f"set {n}: {shlex.join(command)}")
            return 0
        with Selector.open(args.port) as selector:
            return run(selector, todo, leave_open=args.leave_open)
    except (SelectorError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted: the selector is where it was. Shut the valves before moving it", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
