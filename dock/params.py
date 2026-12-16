"""User parameters, loaded from ``params.toml`` and validated, and the
dimensions that follow from them.

All lengths are millimetres, angles degrees.  Coordinates: X along the row of
ports, Z up (the way the halves come apart), +Y back towards the carrier's
aluminum extrusion.  The carrier's block sits on z = 0 and is centred on x = y = 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from cad_build.params import ParamSet, in_range

IN = 25.4


@dataclass
class Block:
    ports: int = 6
    pitch: float = 12.7
    length: float = 101.6
    size: float = 15.875
    mount_x: float = 44.45
    mount_d: float = 5.59
    port_d: float = 4.22


@dataclass
class Seal:
    oring_id: float = 5.28
    oring_cs: float = 1.78
    oring_modulus: float = 2.5
    plate_t: float = 1.4
    grip: float = 0.1


@dataclass
class Lever:
    lift: float = 1.6
    overtravel: float = 0.7
    travel_deg: float = 100.0
    handle_radius: float = 62.0
    handle_open_deg: float = 145.0
    arm_t: float = 8.5
    hook_w: float = 8.0
    friction_min: float = 0.12


@dataclass
class Frame:
    wall: float = 5.0
    end: float = 10.0
    lip: float = 8.0


@dataclass
class Fit:
    block: float = 0.3
    tongue: float = 0.2
    groove: float = 0.1
    pin: float = 0.2


@dataclass
class Restrictor:
    part: str = "M-5"
    at: str = "valve"
    slots: int = 5
    slot_flow: float = 200.0
    total_flow: float = 2000.0
    matched: float = 0.03
    tube_length: float = 500.0


@dataclass
class Printer:
    bed_x: float = 250.0
    bed_y: float = 210.0
    nozzle: float = 0.4


@dataclass
class Params(ParamSet):
    block: Block = field(default_factory=Block)
    seal: Seal = field(default_factory=Seal)
    lever: Lever = field(default_factory=Lever)
    frame: Frame = field(default_factory=Frame)
    fit: Fit = field(default_factory=Fit)
    restrictor: Restrictor = field(default_factory=Restrictor)
    printer: Printer = field(default_factory=Printer)

    def validate(self) -> "Params":
        b, s, v, f = self.block, self.seal, self.lever, self.frame
        in_range("block.ports", b.ports, 2, 12)
        in_range("block.pitch", b.pitch, s.oring_id + 2 * s.oring_cs + 1.5, 40.0)
        in_range("block.size", b.size, 12.0, 30.0)
        in_range("block.length", b.length, (b.ports - 1) * b.pitch + 30.0, 220.0)
        in_range("block.mount_x", b.mount_x, (b.ports - 1) * b.pitch / 2 + 6.0, b.length / 2 - 4.0)
        in_range("seal.plate_t", s.plate_t, 0.5 * s.oring_cs, 0.95 * s.oring_cs)
        in_range("seal.grip", s.grip, 0.0, 0.3)
        in_range("lever.lift", v.lift, s.oring_cs - s.plate_t + 0.4, 4.0)
        in_range("lever.overtravel", v.overtravel, 0.3, 2.0)
        in_range("lever.travel_deg", v.travel_deg, 60.0, 120.0)
        in_range("lever.handle_radius", v.handle_radius, 45.0, 120.0)
        in_range("lever.handle_open_deg", v.handle_open_deg, 120.0, 180.0)
        in_range("lever.arm_t", v.arm_t, 5.0, 9.0)
        in_range("lever.hook_w", v.hook_w, 4.0, 15.0)
        in_range("frame.wall", f.wall, 3.0, 10.0)
        in_range("frame.end", f.end, 9.0, 12.0)
        in_range("frame.lip", f.lip, 4.0, 15.0)
        in_range("fit.block", self.fit.block, 0.0, 1.0)
        in_range("fit.tongue", self.fit.tongue, 0.05, 0.5)
        in_range("fit.pin", self.fit.pin, 0.05, 0.6)
        in_range("restrictor.slots", self.restrictor.slots, 1, 12)
        in_range("restrictor.slot_flow", self.restrictor.slot_flow, 10.0, 500.0)
        in_range("restrictor.total_flow", self.restrictor.total_flow, 100.0, 20000.0)
        if self.restrictor.part not in ("M-4", "M-5", "M-6"):
            raise ValueError(f"restrictor.part = {self.restrictor.part!r} must be M-4, M-5 or M-6")
        if self.restrictor.at not in ("valve", "dock"):
            raise ValueError(f"restrictor.at = {self.restrictor.at!r} must be valve or dock")
        return self


def load(path: str | Path | None = None, overrides: list[str] | None = None) -> Params:
    """Read ``params.toml`` (if given), apply ``section.key=value`` overrides."""
    return Params.load(path, overrides)


# ----------------------------------------------------------------------
# Hardware: 1/4 in shoulder screw (3/8 in shoulder, 10-24 thread) and nut
# ----------------------------------------------------------------------
PIN_R = IN / 4 / 2
PIN_LEN = 3 / 8 * IN
PIN_HEAD_R = 3 / 8 * IN / 2
PIN_HEAD_H = 3 / 16 * IN
PIN_THREAD_LEN = 3 / 8 * IN
THREAD_R = 4.83 / 2  # #10
NUT_AF = 3 / 8 * IN
NUT_H = 1 / 8 * IN


@dataclass
class Geometry:
    """Dimensions the parts share, worked out from :class:`Params`."""

    p: Params

    def __post_init__(self):
        p = self.p
        b, f, v = p.block, p.frame, p.lever
        self.half = b.size / 2
        self.rig_z = b.size + p.seal.plate_t  # underside of the rig half's block when shut
        self.port_x = [(i - (b.ports - 1) / 2) * b.pitch for i in range(b.ports)]
        # frames
        self.x_in = b.length / 2 + p.fit.block
        self.x_out = self.x_in + f.end
        self.y_back = self.half
        self.y_wall = -self.half - 0.1  # inner face of the front walls
        self.y_front = self.y_wall - f.wall
        self.x_lip = (b.ports - 1) * b.pitch / 2 + 6.2  # clear of the outermost barb's hex
        self.rig_top = self.rig_z + b.size
        # The rig half's end walls reach below the seal plate, to carry it.
        self.skirt_z = b.size - 2.4
        self.carrier_top = self.skirt_z - 0.4  # of the carrier's end walls
        # alignment tongues on the carrier half; their widths differ so that it
        # only goes together one way round
        self.tongue_x = (self.x_out - 4.6, self.x_out - 1.0)
        self.tongue_w = {-1: 9.0, +1: 5.5}
        self.tongue_h = 6.2
        self.tongue_top = self.carrier_top + self.tongue_h
        # lever
        # The lever is on the rig half, so that each carrier only needs two pins.
        self.pivot_z = self.rig_z + self.half
        self.pin_z = 6.4
        self.D = self.pivot_z - self.pin_z  # pivot to pin when shut
        self.x_arm = (self.x_out + 0.5, self.x_out + 0.5 + v.arm_t)
        self.slot_r = PIN_R + p.fit.pin
        self.shut_deg = v.travel_deg * v.lift / (v.lift + v.overtravel)
        # O-rings
        self.oring_od = p.seal.oring_id + 2 * p.seal.oring_cs
        self.squeeze = 1 - p.seal.plate_t / p.seal.oring_cs

    def cam_r(self, turned_deg: float) -> float:
        """Pivot to centre of the slot, where the pin is after ``turned_deg``."""
        v = self.p.lever
        return self.D + v.lift - (v.lift + v.overtravel) * turned_deg / v.travel_deg

    def rig_lift(self, turned_deg: float) -> float:
        """Height of the rig half above shut, with the lever turned this far."""
        return max(self.cam_r(turned_deg) - self.D, 0.0)

    @property
    def lead_deg(self) -> float:
        """Steepest angle between the slot and a circle around the pivot."""
        v = self.p.lever
        return math.degrees(math.atan((v.lift + v.overtravel) / math.radians(v.travel_deg) / (self.D - v.overtravel)))

    @property
    def seal_force(self) -> float:
        """Newtons to squeeze every O-ring onto the hard stop (Lindley's formula)."""
        s, d = self.p.seal, self.squeeze
        per_mm = s.oring_modulus * s.oring_cs * (1.25 * d**1.5 + 50 * d**6)
        return per_mm * math.pi * (s.oring_id + s.oring_cs) * self.p.block.ports

    def pressure_force(self, psi: float) -> float:
        """Newtons that push the halves apart with ``psi`` in every port."""
        s = self.p.seal
        return psi * 6.895e-3 * math.pi / 4 * (s.oring_id + s.oring_cs) ** 2 * self.p.block.ports
