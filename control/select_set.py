#!/usr/bin/env python3
"""Open one set of vials with the pinch selector, and check that it did.

    select_set.py /dev/ttyUSB0 3         open set 3 (0 shuts every set)
    select_set.py /dev/ttyUSB0 status    where the selectors are
    select_set.py /dev/ttyUSB0 count 2   two selectors are connected
    select_set.py /dev/ttyUSB0 zero 0    selector 0 is held at position 0 by its key
    select_set.py /dev/ttyUSB0 one 0     selector 0 is held at position 1 by its key

It exits with an error unless every selector reports the position asked for,
so that a script can refuse to start a recording with the wrong vials.  Only
move the selector with every odor valve shut.

Needs pyserial (``pip install pyserial``).  From Python::

    from select_set import Selector
    with Selector.open("/dev/ttyUSB0") as selector:
        selector.select(3)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from firmware_hash import FIRMWARE, source_hash  # noqa: E402

POSITIONS = 6


class SelectorError(RuntimeError):
    """The selector did not do, or could not confirm, what was asked."""


class Selector:
    """Talks to the firmware in ``control/firmware/selector``.

    Args:
        stream: anything with ``write(bytes)`` and ``readline() -> bytes``,
            such as an open ``serial.Serial``
    """

    def __init__(self, stream):
        self.stream = stream

    @classmethod
    def open(cls, port: str, timeout: float = 60.0) -> "Selector":
        """Open a serial port, and wait for the Arduino to start (it resets when the port opens)."""
        import serial

        selector = cls(serial.Serial(port, 115200, timeout=timeout))
        selector.ready()
        return selector

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        close = getattr(self.stream, "close", None)
        if close:
            close()

    def _reply(self) -> dict[str, str]:
        line = self.stream.readline().decode("ascii", "replace").strip()
        if not line:
            raise SelectorError("no answer from the selector")
        if not line.startswith("ok"):
            raise SelectorError(line[4:] if line.startswith("err ") else f"unexpected answer: {line}")
        return dict(item.split("=", 1) for item in line.split() if "=" in item)

    def ready(self) -> dict[str, str]:
        """Read the line the firmware sends when it starts, and check that it is the selector's.

        Raises SelectorError if the chip runs other firmware (such as the
        stage's), and warns if it was built from other sources than these.
        """
        reply = self._reply()
        sketch = reply.get("sketch")
        if sketch is not None and sketch != "selector":
            raise SelectorError(f"this chip runs the {sketch} firmware, not the selector's: upload it with `olf-upload --second selector`")
        src = reply.get("src")
        if src not in (None, "-") and src != source_hash(FIRMWARE / "selector"):
            print(
                f"warning: the selector's firmware (src={src}) was not built from these sources; to update it: olf-upload --second selector",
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

    def position(self) -> int | None:
        """0 to 5 if every selector is at that position, else None."""
        pos = self.status()["pos"]
        return None if pos == "-" else int(pos)

    def select(self, n: int) -> None:
        """Open set ``n`` (0 shuts every set).  Raises unless every selector confirms it."""
        if not 0 <= n < POSITIONS:
            raise ValueError(f"set {n}: must be 0 to {POSITIONS - 1}")
        got = self.command(f"g {n}").get("pos")
        if got != str(n):
            raise SelectorError(f"asked for set {n}, but the selector reports {got}")

    def set_count(self, count: int) -> None:
        self.command(f"n {count}")

    def zero(self, i: int) -> None:
        """Selector ``i`` is held at position 0 by its key."""
        self.command(f"z {i}")

    def one(self, i: int) -> None:
        """Selector ``i`` is held at position 1 by its key."""
        self.command(f"o {i}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("port", help="serial port of the selector's Arduino, e.g. /dev/ttyUSB0")
    ap.add_argument("what", help="0 to 5, status, count, zero or one")
    ap.add_argument("value", nargs="?", type=int, help="for count: 1 or 2; for zero and one: which selector, 0 or 1")
    args = ap.parse_args(argv)
    needs_value = args.what in ("count", "zero", "one")
    if needs_value != (args.value is not None) or not (needs_value or args.what == "status" or args.what.isdigit()):
        ap.error("see the examples in --help")
    try:
        with Selector.open(args.port) as selector:
            if args.what == "status":
                print(" ".join(f"{k}={v}" for k, v in selector.status().items()))
            elif args.what == "count":
                selector.set_count(args.value)
            elif args.what == "zero":
                selector.zero(args.value)
            elif args.what == "one":
                selector.one(args.value)
            else:
                selector.select(int(args.what))
                print(f"set {args.what} is open" if int(args.what) else "every set is shut")
    except (SelectorError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
