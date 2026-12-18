"""The circuit as data: parts, their pins and the nets they are on.

``schematic.py`` and ``layout.py`` both read this, so the schematic and the
board cannot disagree.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

import symlib

NAMESPACE = uuid.UUID("6f1d2a0e-8f0b-4c55-9a53-0c6e5d1f7a10")


def uid(*parts) -> str:
    """The same id for the same name on every run, so files change little."""
    return str(uuid.uuid5(NAMESPACE, "/".join(str(p) for p in parts)))


@dataclass
class Part:
    ref: str
    lib: str
    sym: str
    value: str
    footprint: str
    sheet: str
    at: tuple[float, float]  # on its schematic sheet, mm
    angle: int = 0
    lcsc: str = ""  # JLCPCB / LCSC part number
    mpn: str = ""  # manufacturer's part number
    dnp: bool = False  # not fitted
    hand: bool = False  # soldered by hand, not placed by JLCPCB
    note: str = ""
    nets: dict[str, str] = field(default_factory=dict)  # pin number -> net
    nc: set[str] = field(default_factory=set)  # pin numbers left open on purpose
    stub: dict[str, float] = field(default_factory=dict)  # pin number -> length of its wire on the schematic
    quiet: set[str] = field(default_factory=set)  # pin numbers whose wire gets no label
    pos: tuple | None = None  # on the board: x, y and angle of the footprint's origin
    near: tuple[str, str] | None = None  # or: next to this part's pins on this net (reference, net)

    @property
    def lib_id(self) -> str:
        return f"{self.lib}:{self.sym}"

    def pins(self):
        return symlib.pins(self.lib, self.sym)

    def _numbers(self, key) -> list[str]:
        key = str(key)
        by_name = [p.number for p in self.pins() if p.name == key]
        if by_name:
            return by_name
        if any(p.number == key for p in self.pins()):
            return [key]
        raise KeyError(f"{self.ref} ({self.sym}) has no pin {key!r}")

    def __setitem__(self, key, net: str) -> None:
        """Connect a pin, by name or number.  A name shared by several pins
        (such as GND) connects them all."""
        for n in self._numbers(key):
            if n in self.nets and self.nets[n] != net:
                raise ValueError(f"{self.ref} pin {n} is already on {self.nets[n]}, not {net}")
            self.nets[n] = net

    def connect(self, **pins: str) -> "Part":
        for k, net in pins.items():
            self[k] = net
        return self

    def open(self, *keys) -> "Part":
        for k in keys:
            self.nc.update(self._numbers(k))
        return self

    def open_rest(self) -> "Part":
        """Mark every pin not connected so far as left open on purpose."""
        self.nc.update(p.number for p in self.pins() if p.number not in self.nets)
        return self


class Design:
    def __init__(self, name: str, title: str):
        self.name, self.title = name, title
        self.parts: dict[str, Part] = {}
        self.sheets: dict[str, tuple[str, str]] = {}  # key -> (title, paper)
        self.texts: list[tuple[str, float, float, str, float]] = []  # sheet, x, y, text, size
        self.classes: dict[str, str] = {}  # net -> net class
        self.tracks: list[tuple[str, str, float, list]] = []  # laid by hand: net, layer, width, its points
        self.vias: list[tuple[str, float, float, bool]] = []  # and the vias laid by hand: net, x, y, wide
        self._counts: dict[str, int] = {}

    def sheet(self, key: str, title: str, paper: str = "A3") -> None:
        self.sheets[key] = (title, paper)

    def text(self, sheet: str, x: float, y: float, text: str, size: float = 2.5) -> None:
        self.texts.append((sheet, x, y, text, size))

    def add(self, prefix: str, lib_id: str, value: str, footprint: str, sheet: str, at, angle: int = 0, **kw) -> Part:
        """Add a part.  ``prefix`` is a whole reference ("U1") or only its
        letters ("R"), which are then numbered in order."""
        if prefix[-1].isdigit():
            ref = prefix
        else:
            while True:
                self._counts[prefix] = self._counts.get(prefix, 0) + 1
                ref = f"{prefix}{self._counts[prefix]}"
                if ref not in self.parts:
                    break
        if ref in self.parts:
            raise ValueError(f"{ref} used twice")
        lib, sym = lib_id.split(":")
        part = Part(ref, lib, sym, value, footprint, sheet, tuple(at), angle, **kw)
        self.parts[ref] = part
        return part

    def track(self, net: str, *points, width: float = 0.3, layer: str = "F.Cu") -> None:
        """Lay a track by hand, through these points on the board: each (x, y), or a pad as "U3.8".
        Freerouting, which lays all other tracks, leaves it as it is."""
        self.tracks.append((net, layer, width, list(points)))

    def via(self, net: str, x: float, y: float, wide: bool = False) -> None:
        """A via laid by hand.  ``wide`` for one that carries the current of the valves."""
        self.vias.append((net, x, y, wide))

    def nets(self) -> dict[str, list[tuple[str, str]]]:
        out: dict[str, list[tuple[str, str]]] = {}
        for p in self.parts.values():
            for n, net in p.nets.items():
                out.setdefault(net, []).append((p.ref, n))
        return out

    def shared(self) -> set[str]:
        """Nets that are on more than one sheet: they get global labels."""
        return {n for n, pins in self.nets().items() if len({self.parts[ref].sheet for ref, _ in pins}) > 1}

    def kicad_name(self, net: str, shared: set[str] | None = None) -> str:
        """The name KiCad gives the net: one that stays on a sheet carries the sheet's name."""
        shared = self.shared() if shared is None else shared
        if net in shared or net in ("GND", "+5V", "+3V3"):
            return net
        sheet = self.parts[self.nets()[net][0][0]].sheet
        return f"/{self.sheets[sheet][0]}/{net}"

    def check(self) -> list[str]:
        """Problems that need no KiCad to find."""
        bad = []
        for p in self.parts.values():
            for pin in p.pins():
                if pin.number not in p.nets and pin.number not in p.nc:
                    bad.append(f"{p.ref} pin {pin.number} ({pin.name}) is neither connected nor marked open")
                if pin.number in p.nets and pin.number in p.nc:
                    bad.append(f"{p.ref} pin {pin.number} is both connected and marked open")
        for net, pins in self.nets().items():
            if len(pins) < 2:
                bad.append(f"net {net} only reaches {pins[0][0]} pin {pins[0][1]}")
        return bad
