#!/usr/bin/env python3
"""Move the septum stage, and check that it did.

    stage.py /dev/ttyUSB1 status        where everything is
    stage.py /dev/ttyUSB1 home          lift the head, then find the tray's home
    stage.py /dev/ttyUSB1 go 3          set 3 under the head (0: the wash rows)
    stage.py /dev/ttyUSB1 down          needles in
    stage.py /dev/ttyUSB1 up            needles out
    stage.py /dev/ttyUSB1 set           the settings; "set lift_mm 31.5" changes one

The port is the driver board's port B. Opening it restarts the controller,
which then has to ``home`` before ``go`` or ``down`` (so each call here that
moves the tray homes first). It exits with an error if the stage does not
confirm what was asked.

Needs pyserial (``pip install pyserial``).  From Python::

    from stage import Stage
    with Stage.open("/dev/ttyUSB1") as stage:
        stage.home()
        stage.go(3)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from firmware_hash import FIRMWARE, source_hash  # noqa: E402


class StageError(RuntimeError):
    """The stage did not do, or could not confirm, what was asked."""

    @property
    def lost(self) -> bool:
        """A switch closed away from where counted: the stage was not where it said."""
        text = str(self)
        return text.startswith("lost steps") or "steps lost" in text


class Stage:
    """Talks to the firmware in ``control/firmware/stage``.

    Args:
        stream: anything with ``write(bytes)`` and ``readline() -> bytes``,
            such as an open ``serial.Serial``
    """

    def __init__(self, stream):
        self.stream = stream

    @classmethod
    def open(cls, port: str, timeout: float = 120.0) -> "Stage":
        """Open a serial port, and wait for the controller to start (it restarts when the port opens)."""
        import serial

        stage = cls(serial.Serial(port, 115200, timeout=timeout))
        stage.ready()
        return stage

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        close = getattr(self.stream, "close", None)
        if close:
            close()

    def _reply(self) -> dict[str, str]:
        line = self.stream.readline().decode("ascii", "replace").strip()
        if not line:
            raise StageError("no answer from the stage")
        if not line.startswith("ok"):
            raise StageError(line[4:] if line.startswith("err ") else f"unexpected answer: {line}")
        return dict(item.split("=", 1) for item in line.split() if "=" in item)

    def ready(self) -> dict[str, str]:
        """Read the line the firmware sends when it starts, and check that it is the stage's.

        Raises StageError if the chip runs other firmware (such as the
        selector's), and warns if it was built from other sources than these.
        """
        reply = self._reply()
        sketch = reply.get("sketch")
        if sketch != "stage":
            raise StageError(f"this chip runs the {sketch or 'unknown'} firmware, not the stage's: upload it with `olf-upload --second stage`")
        src = reply.get("src")
        if src not in (None, "-") and src != source_hash(FIRMWARE / "stage"):
            print(
                f"warning: the stage's firmware (src={src}) was not built from these sources; to update it: olf-upload --second stage",
                file=sys.stderr,
            )
        return reply

    def command(self, text: str) -> dict[str, str]:
        """Send one command; the ``key=value`` items of its answer."""
        self.stream.write(text.encode("ascii") + b"\n")
        flush = getattr(self.stream, "flush", None)
        if flush:
            flush()
        return self._reply()

    def status(self) -> dict[str, str]:
        return self.command("?")

    def settings(self) -> dict[str, str]:
        return self.command("set")

    def sets(self) -> int:
        """How many sets the tray holds (the ``sets`` setting)."""
        return int(self.settings()["sets"])

    def home(self) -> dict[str, str]:
        """Lift the head, then find the tray's home: the wash rows under the head."""
        state = self.command("home")
        if state.get("at") != "0" or state.get("head") != "up":
            raise StageError(f"homed, but the stage reports at={state.get('at')} head={state.get('head')}")
        return state

    def go(self, n: int) -> dict[str, str]:
        """Bring group ``n`` under the head (0: the wash rows).  Raises unless the stage confirms it."""
        state = self.command(f"go {n}")
        if state.get("at") != str(n):
            raise StageError(f"asked for group {n}, but the stage reports {state.get('at')}")
        return state

    def down(self) -> dict[str, str]:
        state = self.command("down")
        if state.get("head") != "down":
            raise StageError(f"lowered the head, but the stage reports head={state.get('head')}")
        return state

    def up(self) -> dict[str, str]:
        state = self.command("up")
        if state.get("head") != "up":
            raise StageError(f"lifted the head, but the stage reports head={state.get('head')}")
        return state


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("port", help="serial port of the stage's controller (the driver board's port B)")
    ap.add_argument("what", choices=("status", "home", "go", "down", "up", "set"))
    ap.add_argument("values", nargs="*", help="for go: the group; for set: a name and a value")
    args = ap.parse_args(argv)
    if args.what == "go" and (len(args.values) != 1 or not args.values[0].isdigit()):
        ap.error("go takes one group: 0 for the wash rows, 1 and up for the sets")
    if args.what == "set" and len(args.values) not in (0, 2):
        ap.error("set takes no values (to list them), or a name and a value")
    if args.what not in ("go", "set") and args.values:
        ap.error(f"{args.what} takes no values")
    try:
        with Stage.open(args.port) as stage:
            if args.what == "status":
                state = stage.status()
            elif args.what == "set":
                state = stage.command(" ".join(["set", *args.values]))
            elif args.what == "up":
                state = stage.up()
            else:
                state = stage.home()
                if args.what == "go":
                    state = stage.go(int(args.values[0]))
                elif args.what == "down":
                    state = stage.down()
            print(" ".join(f"{k}={v}" for k, v in state.items()))
    except (StageError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
