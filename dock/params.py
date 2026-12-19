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
class Tube:
    od: float = 3.18
    bore: float = 1.59
    force: float = 3.0
    squeeze: float = 0.15
    max_squeeze: float = 0.30


@dataclass
class Selector:
    lines: int = 6
    sets: int = 5
    pitch: float = 6.0
    partition: float = 3.0
    wall: float = 7.0
    floor: float = 5.0
    dwell_deg: float = 12.0
    free_deg: float = 54.0
    clearance: float = 0.5
    lobe_r: float = 1.0
    friction: float = 0.25
    shaft_af: float = 6.35
    shaft_fit: float = 0.1


@dataclass
class Spring:
    rate: float = 2.75
    free: float = 19.05
    solid: float = 7.32
    od: float = 6.1
    per_bar: int = 2
    margin: float = 1.5


@dataclass
class Motor:
    face: float = 42.3
    holes: float = 31.0
    pilot_d: float = 22.0
    shaft_d: float = 5.0
    shaft_len: float = 24.0
    flat: float = 0.5
    length: float = 48.0
    torque: float = 0.59


@dataclass
class Encoder:
    board: float = 23.0
    board_t: float = 1.6
    chip_h: float = 1.5
    magnet_d: float = 6.0
    magnet_t: float = 2.5
    gap: float = 1.5


@dataclass
class Magazine:
    levels: int = 2
    head: float = 60.0
    row_pitch: float = 36.0
    needle_pitch: float = 5.0
    outlet_bore: float = 1.3
    slack: float = 1.15
    gap: float = 2.0
    elbow: float = 30.0
    room_h: float = 1000.0


@dataclass
class Outlet:
    fly_h: float = 257.0
    objective_h: float = 279.0
    working_distance: float = 2.0
    ring_below: float = 14.0
    ring_edge: float = 30.0
    reach: float = 165.0
    turn_r: float = 75.0
    angle: float = 40.0
    gap: float = 10.0
    bend_r: float = 50.0
    nose: float = 28.0


@dataclass
class Rig:
    left_wall: float = -427.0
    right_wall: float = 325.0
    front_edge: float = -228.0
    back_wall: float = 622.0
    head_x: float = -136.0
    head_y: float = -32.0
    head_z: float = 370.0
    ring_d: float = 130.0
    ring_hole: float = 70.0
    ring_t: float = 9.5
    ring_x: float = 6.0
    ring_y: float = -23.0
    post_x0: float = 148.0
    post_x1: float = 216.0
    post_y0: float = -18.0
    post_y1: float = 52.0
    margin: float = 15.0


@dataclass
class Tops:
    rim_h: float = 168.0
    rim_d: float = 7.0
    lean: float = 4.0
    tolerance: float = 1.5
    force: float = 1.5
    oring_cs: float = 1.78
    tongue: float = 28.0
    tongue_t: float = 1.2


@dataclass
class Rack:
    level: float = 7.0
    reach: float = 27.0


@dataclass
class Stage:
    rows: int = 2
    sets: int = 5
    row_pitch: float = 30.0
    room_x: float = 260.0
    room_y: float = 850.0
    room_z: float = 1000.0
    post_len: float = 304.8
    needle_force: float = 5.0
    lift_torque: float = 0.25
    lift_gear: float = 5.18
    lift_lead: float = 2.0
    row_lead: float = 8.0
    sheet: float = 6.35
    lid_sheet: float = 3.175
    laser_x: float = 609.6
    laser_y: float = 304.8


@dataclass
class Params(ParamSet):
    block: Block = field(default_factory=Block)
    seal: Seal = field(default_factory=Seal)
    lever: Lever = field(default_factory=Lever)
    frame: Frame = field(default_factory=Frame)
    fit: Fit = field(default_factory=Fit)
    restrictor: Restrictor = field(default_factory=Restrictor)
    printer: Printer = field(default_factory=Printer)
    tube: Tube = field(default_factory=Tube)
    selector: Selector = field(default_factory=Selector)
    spring: Spring = field(default_factory=Spring)
    motor: Motor = field(default_factory=Motor)
    encoder: Encoder = field(default_factory=Encoder)
    magazine: Magazine = field(default_factory=Magazine)
    outlet: Outlet = field(default_factory=Outlet)
    rig: Rig = field(default_factory=Rig)
    tops: Tops = field(default_factory=Tops)
    rack: Rack = field(default_factory=Rack)
    stage: Stage = field(default_factory=Stage)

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
        self._validate_selector()
        return self

    def _validate_selector(self) -> None:
        t, c, k, m, e, z = self.tube, self.selector, self.spring, self.motor, self.encoder, self.magazine
        in_range("tube.od", t.od, 2.0, 8.0)
        in_range("tube.bore", t.bore, 0.5, t.od - 0.8)
        in_range("tube.force", t.force, 0.2, 30.0)
        in_range("tube.squeeze", t.squeeze, 0.0, 0.3)
        in_range("tube.max_squeeze", t.max_squeeze, t.squeeze + 0.05, 0.6)
        in_range("selector.lines", c.lines, 1, 8)
        # a hexagonal shaft has six positions, and one of them shuts every set
        in_range("selector.sets", c.sets, 2, 5)
        in_range("selector.pitch", c.pitch, math.pi * t.bore / 2 + t.od - t.bore + 1.4, 12.0)
        in_range("selector.partition", c.partition, 2.4, 6.0)
        in_range("selector.wall", c.wall, 6.6, 10.0)
        in_range("selector.floor", c.floor, 4.0, 10.0)
        in_range("selector.dwell_deg", c.dwell_deg, 6.0, 20.0)
        in_range("selector.free_deg", c.free_deg, 40.0, 60.0 - c.dwell_deg / 2)
        in_range("selector.clearance", c.clearance, 0.3, 1.5)
        in_range("selector.lobe_r", c.lobe_r, 0.5, 3.0)
        in_range("selector.friction", c.friction, 0.05, 0.6)
        in_range("selector.shaft_af", c.shaft_af, 5.0, 10.0)
        in_range("selector.shaft_fit", c.shaft_fit, 0.05, 0.4)
        in_range("spring.rate", k.rate, 0.3, 20.0)
        in_range("spring.od", k.od, 3.0, 8.0)
        in_range("spring.per_bar", k.per_bar, 1, 2)
        in_range("spring.margin", k.margin, 1.0, 4.0)
        in_range("spring.solid", k.solid, 2.0, k.free - 2.0)
        in_range("motor.face", m.face, 35.0, 60.0)
        in_range("motor.holes", m.holes, 20.0, m.face - 6.0)
        in_range("motor.pilot_d", m.pilot_d, 2 * (c.shaft_af / math.sqrt(3) + 4.5), m.holes)
        in_range("motor.shaft_d", m.shaft_d, 4.0, 6.35)
        in_range("motor.shaft_len", m.shaft_len, 18.0, 30.0)
        in_range("motor.flat", m.flat, 0.0, 1.0)
        in_range("encoder.board", e.board, 15.0, 26.0)
        in_range("encoder.magnet_d", e.magnet_d, 4.0, 8.0)
        in_range("encoder.gap", e.gap, 0.5, 3.0)
        in_range("magazine.levels", z.levels, 1, 3)
        in_range("magazine.head", z.head, 0.0, 150.0)
        in_range("magazine.row_pitch", z.row_pitch, 25.0, 80.0)
        in_range("magazine.outlet_bore", z.outlet_bore, 0.5, 3.0)
        in_range("magazine.slack", z.slack, 1.0, 2.0)
        in_range("magazine.gap", z.gap, 0.5, 20.0)
        in_range("magazine.elbow", z.elbow, 15.0, 80.0)
        in_range("magazine.room_h", z.room_h, 300.0, 3000.0)
        u = self.outlet
        in_range("outlet.fly_h", u.fly_h, 100.0, 600.0)
        in_range("outlet.objective_h", u.objective_h, 100.0, 700.0)
        in_range("outlet.working_distance", u.working_distance, 0.3, 15.0)
        in_range("outlet.ring_below", u.ring_below, 0.0, 40.0)
        in_range("outlet.ring_edge", u.ring_edge, 10.0, 100.0)
        r = self.rig
        if not r.left_wall < r.head_x < 0 < r.right_wall or not r.front_edge < r.head_y <= 0 < r.back_wall:
            raise ValueError("[rig] is measured from the fly: the walls are around it, and the microscope's head reaches over it from the back")
        in_range("rig.head_z", r.head_z, 200.0, 1000.0)
        in_range("rig.ring_d", r.ring_d, 60.0, 300.0)
        in_range("rig.ring_hole", r.ring_hole, 20.0, r.ring_d - 20.0)
        in_range("rig.margin", r.margin, 0.0, 50.0)
        in_range("outlet.reach", u.reach, 60.0, 600.0)
        in_range("outlet.turn_r", u.turn_r, 20.0, 300.0)
        in_range("outlet.angle", u.angle, 15.0, 60.0)
        in_range("outlet.gap", u.gap, 2.0, 40.0)
        in_range("outlet.bend_r", u.bend_r, 20.0, 150.0)
        in_range("outlet.nose", u.nose, 5.0, 40.0)
        o, y = self.tops, self.rack
        in_range("tops.rim_h", o.rim_h, 80.0, 200.0)
        in_range("tops.rim_d", o.rim_d, 5.5, 9.0)
        in_range("tops.lean", o.lean, 1.0, 5.0)
        in_range("tops.tolerance", o.tolerance, 0.5, 3.0)
        in_range("tops.force", o.force, 0.5, 5.0)
        in_range("tops.oring_cs", o.oring_cs, 1.0, 2.7)
        in_range("tops.tongue", o.tongue, 15.0, 40.0)
        in_range("tops.tongue_t", o.tongue_t, 0.8, 2.4)
        in_range("rack.level", y.level, t.od + 2.5, 12.0)
        in_range("rack.reach", y.reach, 20.0, 50.0)
        g = self.stage
        in_range("stage.rows", g.rows, 1, 3)  # of six vials: 18 valves have 17 odors
        in_range("stage.sets", g.sets, 1, 6)  # with the wash rows, seven numbers that three sensors can tell apart
        in_range("stage.row_pitch", g.row_pitch, 29.5, 45.0)
        in_range("stage.room_x", g.room_x, 100.0, 3000.0)
        in_range("stage.room_y", g.room_y, 100.0, 3000.0)
        in_range("stage.room_z", g.room_z, 100.0, 3000.0)
        in_range("stage.post_len", g.post_len, 150.0, 600.0)
        in_range("stage.needle_force", g.needle_force, 0.5, 30.0)
        in_range("stage.lift_torque", g.lift_torque, 0.05, 2.0)
        in_range("stage.lift_gear", g.lift_gear, 1.0, 30.0)
        in_range("stage.lift_lead", g.lift_lead, 1.0, 8.0)
        in_range("stage.row_lead", g.row_lead, 1.0, 8.0)
        in_range("stage.sheet", g.sheet, 4.0, 10.0)
        in_range("stage.lid_sheet", g.lid_sheet, 2.0, 6.0)
        in_range("stage.laser_x", g.laser_x, 100.0, 2000.0)
        in_range("stage.laser_y", g.laser_y, 100.0, 2000.0)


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
