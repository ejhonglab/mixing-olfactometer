"""The stage that changes sets of septum vials, and washes the needles, by itself (septum_stage.md).

A set is ``stage.rows`` rows of six vials, connected at once.  A tray holds
``stage.sets`` of them and, in front, as many wash rows.  Two steppers:

* one turns a leadscrew that slides the tray on two rails, to bring a set (or
  the wash rows) under the head;
* one, with a gearbox, turns a leadscrew that pushes the head down its two
  posts, so that every needle goes through its septum, and lifts it again.

The head is that of design 2 of septum.py, one needle bar per row, under a
plate.  The outlet tubes go to needle clamps on the carrier tube, as now; the
carrier tube does not move.  A lid on the tray guides the needles and holds
the vials down when the head is lifted.

It stands on the rig's breadboard, or on the table: the posts are the lab's
1/2 in optical posts, in holes of the 1 in grid, and what lies flat on it is
held by feet at holes of that grid.  The large flat parts are cut from sheet
with a laser (``flats``, written as SVG by a build, with cad_build.flat); the
rest is bought, or printed.

**How far this goes.**  Sizes, travels, the fit in ``stage.room_*`` and the
laser-cut plates with their holes are worked out, and checked by a build and
the tests.  The printed parts (needle bars, bridge, bushing blocks, stands,
brackets, the wash block) are drawn as plain shapes without their screws: they
show what is needed and where, and are not ready to print.  Nothing is built
or tested.

Coordinates: x along a row of vials, y along the tray's travel with the middle
of the head at 0, z up from the breadboard.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Compound, Pos
from cad_build.flat import Flat
from cad_build.geom import bent_rod, box, cyl_x, cyl_y, cyl_z

from . import magazine as M
from . import reference as ref
from . import septum as P
from .assembly import PALETTE, Placed
from .params import Params

PALETTE.update({"brass": (0.80, 0.66, 0.35), "print": (0.93, 0.55, 0.20), "sensor": (0.75, 0.15, 0.15), "table": (0.35, 0.37, 0.42)})

LINES = 6  # vials in a row
GRID = 25.4  # of the breadboard's holes
POST_X, POST_R = 4.5 * GRID, 6.35  # the two posts: 9 in apart, 1/2 in thick
BED = 20.0  # 2020 extrusion: under each rail, the head's two spines, and the beam on the posts
RAIL_X = 2.5 * GRID
# MGN12 rail and MGN12H block: rail width and height, top of a block above the
# rail's underside, a block's length and width, and its four M3 holes.
RAIL_W, RAIL_H, BLOCK_H, BLOCK_L, BLOCK_W, BLOCK_HOLES = 12.0, 8.0, 13.0, 45.4, 27.0, 20.0
RISER = 8.0  # printed, on each block: lifts the tray's plate over the leadscrew's nut
TRAY_X = 101.0  # half the length of the tray's plates, along the rows
EDGE = 20.0  # of those plates past the first and last row
POCKET = 20.0  # standoffs under the plate that holds the vials upright
LID_STANDOFF = 35.0  # standoffs from that plate to the lid
STANDOFF_X = 95.0
VIAL_HOLE, NEEDLE_HOLE = 28.0, 3.5
M3, M4, M5 = 3.4, 4.5, 5.5  # clearance holes
AXIS_Z = 22.0  # the tray's leadscrew, and its motor's shaft
KP = (55.0, 13.0, 29.0, 15.0)  # KP08 pillow block: long, wide, high, and the shaft above its foot
NUT_FLANGE, NUT_BODY, NUT_L, NUT_HOLES = 22.0, 10.2, 15.0, 16.0  # T8 nut, and the circle its four M3 screws are on
COLLAR_D, COLLAR_L = 16.0, 8.0  # shaft collar for 8 mm
FLANGE = (48.0, 27.0, 13.0)  # KFL08 flanged bearing: long, wide, thick
SWITCH = (19.8, 10.2, 6.4)  # microswitch SS-5GL: long, high (the way its lever is pressed), thick
MOTOR, MOTOR_L = 42.3, 48.0  # NEMA 17
GEARBOX_D, GEARBOX_L, GEAR_MOTOR_L = 36.0, 27.3, 48.0  # StepperOnline 17HS19-1684S-PG5
COUPLER_D, COUPLER_L = 18.0, 25.0
BEARING_D, BEARING_W = 22.0, 7.0  # 608, as a roller under the tray
ROLLER_X = (30.0, 88.0)
SENSOR_X, SENSOR_Y, MAGNET_D = (35.0, 40.0, 45.0), 25.0, 3.2  # magnets of 1/8 in  # the three Hall switches that read the row
HEAD_X = POST_X + 12.0  # half the head's width
SPINE_END = POST_X - POST_R - 3.0
BRIDGE_X, BRIDGE_T = 11.0, 12.0  # the printed bridge that holds the lift's nut
HEAD_PLATE_Z = P.Z_OUT_HUB + P.HUB_L  # the head's plate lies on the outlet hubs' rims, and pushes them down
WASH_TOP, STRIP = 56.0, 1.5  # a wash block's top above the vials' bottoms, and the silicone strip on it
WELL_R = 8.0
CARRIER_UP, CARRIER_FRONT, CLAMP_PITCH = 225.0, 160.0, 36.0  # the carrier tube: above the vials' bottoms and in front of the head
BACK = 99.0  # behind the tray's sweep: bearing, coupler, bracket and motor
SCREW_EFF, GEAR_EFF, MARGIN = 0.3, 0.8, 1.5  # of a leadscrew and of the gearbox; how much stronger than needed the lift should be
MAX_SETS = 6  # three Hall switches tell seven rows apart


class Geometry:
    """Dimensions of the stage, worked out from ``[stage]`` in params.toml."""

    def __init__(self, p: Params):
        self.p = p
        s = p.stage
        self.rows, self.sets, self.groups = s.rows, s.sets, s.sets + 1
        self.pitch, self.group = s.row_pitch, s.rows * s.row_pitch
        self.t, self.lid_t, self.post = s.sheet, s.lid_sheet, s.post_len
        self.xs = P.vial_x(LINES)
        self.row_dy = [(j - (s.rows - 1) / 2) * s.row_pitch for j in range(s.rows)]  # rows of a set, from its middle
        # heights
        self.zc = BED + BLOCK_H + RISER  # underside of the tray's plate
        self.zb = self.zc + self.t  # the vials' bottoms
        self.z_pocket = self.zb + POCKET
        self.z_lid = self.z_pocket + self.t + LID_STANDOFF
        self.lid_top = self.z_lid + self.lid_t
        self.drop = self.lid_top + 2.0 - (self.zb + P.IN_TIP)  # how far the head is lifted
        self.z_head = self.zb + HEAD_PLATE_Z  # underside of the head's plate, head down
        # the lift's nut is in a bridge high enough that the leadscrew's end, just under it, stays above the lifted plate
        self.z_bridge = self.z_head + self.t + self.drop + 6.0
        # along the travel
        self.length = self.groups * self.group + 2 * EDGE  # of the tray
        self.travel = self.sets * self.group
        self.half = (self.length + self.travel) / 2  # the tray's sweep, either side of the head
        self.rail_len = math.ceil((self.length + self.travel) / 50.0 - 1e-9) * 50.0
        self.half_head = self.group / 2 + 22.0
        self.spine_y = self.group / 2 + 12.0
        self.carrier_y = -(self.group / 2 + CARRIER_FRONT)
        self.carrier_z = self.zb + CARRIER_UP

    # ---- where things are -------------------------------------------------
    def group_y(self, g: int) -> float:
        """Middle of group ``g`` (0 is the wash rows) from the middle of the tray."""
        return (g - self.sets / 2) * self.group

    def carriage_y(self, at: int) -> float:
        """Where the tray's middle is when group ``at`` is under the head."""
        return -self.group_y(at)

    def rows_y(self, g: int) -> list[float]:
        return [self.group_y(g) + dy for dy in self.row_dy]

    def boundaries(self) -> list[float]:
        """Between groups and at both ends, from the tray's middle: where the lid's standoffs are."""
        return [self.group_y(g) - self.group / 2 for g in range(self.groups + 1)]

    def code(self, g: int) -> int:
        """The number the Hall switches read with group ``g`` under the head (0: between rows)."""
        return g + 1

    def magnets(self) -> list[tuple[float, float]]:
        return [(SENSOR_X[k], SENSOR_Y + self.group_y(g)) for g in range(self.groups) for k in range(3) if self.code(g) >> k & 1]

    # ---- size, and whether it fits ---------------------------------------
    def size(self) -> tuple[float, float, float]:
        """Width along the rows, depth along the travel, and height."""
        height = self.post + BED + FLANGE[2] + COLLAR_L + 2.0 + COUPLER_L + 6.0 + GEARBOX_L + GEAR_MOTOR_L
        return 2 * HEAD_X, max(self.rail_len / 2, self.half) + self.half + BACK, height

    def fits(self) -> bool:
        s = self.p.stage
        return all(a <= b + 1e-6 for a, b in zip(self.size(), (s.room_x, s.room_y, s.room_z)))

    # ---- the lift ----------------------------------------------------------
    def lift_need(self) -> float:
        """Newtons to push every needle of a set through its septum at once."""
        return self.rows * LINES * 2 * self.p.stage.needle_force

    def lift_force(self) -> float:
        s = self.p.stage
        return 2 * math.pi * SCREW_EFF * s.lift_torque * s.lift_gear * GEAR_EFF / (s.lift_lead / 1000.0)

    def post_need(self) -> float:
        """The shortest posts that leave room for the head, lifted, under the lower bearing's collar: the nut's screws stand 6.5 mm above the bridge."""
        return self.z_bridge + BRIDGE_T + 6.5 + self.drop + 5.0 + COLLAR_L + FLANGE[2]


def with_stage(p: Params, **changes) -> Params:
    import dataclasses

    return dataclasses.replace(p, stage=dataclasses.replace(p.stage, **changes))


def options(p: Params) -> dict[int, int]:
    """For each number of rows, the most sets that fit the room (0: none)."""
    out = {}
    for rows in (1, 2, 3):
        fit = [sets for sets in range(1, MAX_SETS + 1) if Geometry(with_stage(p, rows=rows, sets=sets)).fits()]
        out[rows] = max(fit, default=0)
    return out


def _n(n: int, what: str) -> str:
    return f"{n} {what}{'' if n == 1 else 's'}"


def fit_text(st: Geometry) -> str:
    """What the stage needs and what there is, and, if it does not fit, what would."""
    s = st.p.stage
    w, d, h = st.size()
    text = f"{_n(s.rows, 'row')} of six and {_n(s.sets, 'set')}, with the wash rows: {w:.0f} x {d:.0f} mm and {h:.0f} mm high, in {s.room_x:.0f} x {s.room_y:.0f} x {s.room_z:.0f}"
    if st.fits():
        return text
    over = [f"{n} by {a - b:.0f} mm" for n, a, b in zip(("too wide", "too long", "too high"), st.size(), (s.room_x, s.room_y, s.room_z)) if a > b + 1e-6]
    opts = options(st.p)
    would = [f"{_n(r, 'row')} with up to {_n(n, 'set')}" for r, n in opts.items() if n]
    if not would:
        return f"{text}: {', '.join(over)}. No number of rows and sets fits this room: stage.room_x has to be at least {w:.0f} and stage.room_z {h:.0f}"
    here = f"with {_n(s.rows, 'row')}, at most {_n(opts[s.rows], 'set')}" if opts[s.rows] else f"{_n(s.rows, 'row')} of six do not fit with any number of sets"
    return f"{text}: {', '.join(over)}. What fits: {'; '.join(would)} ({here}). Each set adds {2 * st.group:.0f} mm to the length"


# ----------------------------------------------------------------------
# The laser-cut plates
# ----------------------------------------------------------------------
def _standoffs(st: Geometry) -> list[tuple[float, float]]:
    return [(s * STANDOFF_X, y) for y in st.boundaries() for s in (-1, 1)]


def _blocks(st: Geometry) -> list[tuple[float, float]]:
    return [(sx * RAIL_X, sy * (st.length / 2 - 30.0)) for sx in (-1, 1) for sy in (-1, 1)]


def carriage_plate(st: Geometry) -> Flat:
    """The tray's floor: the vials stand on it.  It is screwed to the four blocks' risers and to the leadscrew's nut, and carries the magnets that number the rows."""
    holes = [(x + dx, y + dy, M3) for x, y in _blocks(st) for dx in (-10, 10) for dy in (-10, 10)]
    holes += [(x, y, M4) for x, y in _standoffs(st)]
    holes += [(-10.0, 0.0, M3), (10.0, 0.0, M3)]
    holes += [(x, y, MAGNET_D) for x, y in st.magnets()]
    return Flat("stage_tray_floor", -TRAY_X, TRAY_X, -st.length / 2, st.length / 2, st.t, st.zc, holes, note=f"{st.t:g} mm sheet. The {MAGNET_D:g} mm holes take magnets, glued in flush, all with the same pole down")


def pocket_plate(st: Geometry) -> Flat:
    """Holds the vials upright, and has an opening for each wash block."""
    holes = [(x, y, VIAL_HOLE) for g in range(1, st.groups) for y in st.rows_y(g) for x in st.xs]
    holes += [(x, y, M4) for x, y in _standoffs(st)]
    slots = [(-88.0, 88.0, y - 13.8, y + 13.8) for y in st.rows_y(0)]
    return Flat("stage_tray_holes", -TRAY_X, TRAY_X, -st.length / 2, st.length / 2, st.t, st.z_pocket, holes, slots, f"{st.t:g} mm sheet. Thin between holes: acetal or plywood rather than acrylic")


def lid(st: Geometry) -> Flat:
    """Over every cap: a hole for each needle.  It holds the vials and wash blocks down when the head is lifted."""
    holes = [(x, y + dy, NEEDLE_HOLE) for g in range(st.groups) for y in st.rows_y(g) for x in st.xs for dy in (P.DY, -P.DY)]
    holes += [(x, y, M4) for x, y in _standoffs(st)]
    return Flat("stage_lid", -TRAY_X, TRAY_X, -st.length / 2, st.length / 2, st.lid_t, st.z_lid, holes, note=f"{st.lid_t:g} mm sheet. Countersink the needle holes from above by hand, to lead the needles in")


def head_plate(st: Geometry) -> Flat:
    """The needle bars hang under it, and it pushes the outlet needles' hubs down."""
    holes = [(s * POST_X, 0.0, 2 * POST_R + 1.5) for s in (-1, 1)]
    for dy in st.row_dy:
        holes += [(x, dy - P.DY, 2 * P.HUB_R) for x in st.xs]  # a fitting comes up through it; the hub's rim does not
        holes += [(x, dy + P.DY, 2 * P.IN_TUBE_R + 1.6) for x in st.xs]  # an inlet tube
        holes += [(x, dy - P.DY, M3) for x in P._webs(LINES)]  # screws into the bar
    holes += [(sx * x, sy * st.spine_y, M5) for x in (40.0, 90.0) for sx in (-1, 1) for sy in (-1, 1)]
    holes += [(sx * (SPINE_END + 6.0), sy * (st.half_head - 7.0), M4) for sx in (-1, 1) for sy in (-1, 1)]
    return Flat("stage_head_plate", -HEAD_X, HEAD_X, -st.half_head, st.half_head, st.t, st.z_head, holes, note=f"{st.t:g} mm sheet")


def wash_clamp(st: Geometry) -> Flat:
    """Holds a strip of silicone sheet on a wash block: the needles go through the strip."""
    holes = [(x, 0.0, 12.0) for x in st.xs] + [(x, 0.0, M3) for x in (0.0, -29.4, 29.4, -58.8, 58.8, -83.0, 83.0)]
    return Flat("stage_wash_clamp", -87.5, 87.5, -13.5, 13.5, st.lid_t, st.zb + WASH_TOP + STRIP, holes, note=f"{st.lid_t:g} mm sheet, {st.rows} of them")


def flats(st: Geometry) -> list[Flat]:
    """Every plate to cut, where it is with the tray in the middle of its travel and the head down."""
    return [carriage_plate(st), pocket_plate(st), lid(st), head_plate(st), wash_clamp(st)]


def flat_count(st: Geometry, name: str) -> int:
    return st.rows if name == "stage_wash_clamp" else 1


# ----------------------------------------------------------------------
# Bought and printed parts, as plain shapes
# ----------------------------------------------------------------------
def _nut_holes(axis: str, at: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    """Where a nut's four screws are, on its flange's face at ``at``."""
    x, y, z = at
    k = NUT_HOLES / 2 / math.sqrt(2)
    return [(x + a * k, y, z + b * k) if axis == "y" else (x + a * k, y + b * k, z) for a in (-1, 1) for b in (-1, 1)]


def _nut(axis: str, at: tuple[float, float, float]):
    """A T8 nut with its flange at ``at``: along y the body points to +y, and along z it hangs down from the flange."""
    x, y, z = at
    if axis == "y":
        part = cyl_y(NUT_FLANGE / 2, y, y + 3.5, x=x, z=z) + cyl_y(NUT_BODY / 2, y + 3.5, y + NUT_L, x=x, z=z) - cyl_y(4.1, y - 1, y + NUT_L + 1, x=x, z=z)
        return part - P._sum(cyl_y(M3 / 2, y - 1, y + 4.5, x=hx, z=hz) for hx, _, hz in _nut_holes(axis, at))
    part = cyl_z(NUT_FLANGE / 2, z, z + 3.5, x=x, y=y) + cyl_z(NUT_BODY / 2, z - NUT_L + 3.5, z, x=x, y=y) - cyl_z(4.1, z - NUT_L, z + 4.5, x=x, y=y)
    return part - P._sum(cyl_z(M3 / 2, z - 1, z + 4.5, x=hx, y=hy) for hx, hy, _ in _nut_holes(axis, at))


def _nut_screws(axis: str, at: tuple[float, float, float], into: float = 8.0):
    """The four M3 screws of a nut: heads on the flange, threads ``into`` the printed part behind it."""
    out = []
    for hx, hy, hz in _nut_holes(axis, at):
        if axis == "y":  # the flange is on the part's +y face
            out.append(cyl_y(1.5, hy - into, hy + 3.5, x=hx, z=hz) + cyl_y(2.75, hy + 3.5, hy + 6.5, x=hx, z=hz))
        else:  # the flange is on top of the part
            out.append(cyl_z(1.5, hz - into, hz + 3.5, x=hx, y=hy) + cyl_z(2.75, hz + 3.5, hz + 6.5, x=hx, y=hy))
    return P._sum(out)


def _screw_holes(axis: str, at: tuple[float, float, float], into: float = 8.0):
    """What a printed part gives up for a nut's screws (heat-set inserts, or the screws' own threads)."""
    if axis == "y":
        return P._sum(cyl_y(1.5, hy - into - 0.5, hy + 0.1, x=hx, z=hz) for hx, hy, hz in _nut_holes(axis, at))
    return P._sum(cyl_z(1.5, hz - into - 0.5, hz + 0.1, x=hx, y=hy) for hx, hy, hz in _nut_holes(axis, at))


def table(st: Geometry):
    """The breadboard under it, drawn a little larger than the stage."""
    w, d, _ = st.size()
    front = max(st.rail_len / 2, st.half)
    return box(-w / 2 - 20.0, w / 2 + 20.0, -front - 20.0, d - front + 20.0, -12.7, 0.0)


def rail_beds(st: Geometry):
    return P._sum(box(s * RAIL_X - BED / 2, s * RAIL_X + BED / 2, -st.rail_len / 2, st.rail_len / 2, 0.0, BED) for s in (-1, 1))


def rails(st: Geometry):
    return P._sum(box(s * RAIL_X - RAIL_W / 2, s * RAIL_X + RAIL_W / 2, -st.rail_len / 2, st.rail_len / 2, BED, BED + RAIL_H) for s in (-1, 1))


def blocks(st: Geometry):
    return P._sum(box(x - BLOCK_W / 2, x + BLOCK_W / 2, y - BLOCK_L / 2, y + BLOCK_L / 2, BED + RAIL_H + 0.5, BED + BLOCK_H) for x, y in _blocks(st))


def risers(st: Geometry):
    return P._sum(box(x - BLOCK_W / 2, x + BLOCK_W / 2, y - BLOCK_L / 2, y + BLOCK_L / 2, BED + BLOCK_H, st.zc) for x, y in _blocks(st))


ROW_NUT = (0.0, 8.0, AXIS_Z)  # the flange of the tray's nut, on the back of its bracket, from the tray's middle


def row_nut_bracket(st: Geometry):
    part = box(-14.0, 14.0, -8.0, 8.0, AXIS_Z - 13.0, st.zc) - cyl_y(NUT_BODY / 2 + 0.2, -9.0, 9.0, z=AXIS_Z)
    return part - _screw_holes("y", ROW_NUT, 7.0)


def _pillow(y: float):
    long, wide, high, centre = KP
    foot = AXIS_Z - centre
    stand = box(-long / 2, long / 2, y - wide / 2, y + wide / 2, 0.0, foot)
    return stand, box(-long / 2, long / 2, y - wide / 2, y + wide / 2, foot, foot + high) - cyl_y(4.1, y - wide, y + wide, z=AXIS_Z)


def row_bearings_y(st: Geometry) -> tuple[float, float]:
    return -(st.travel / 2 + 30.0), st.half + 12.5


def row_screw(st: Geometry):
    front, _ = row_bearings_y(st)
    return cyl_y(4.0, front - 10.0, st.half + 33.0, z=AXIS_Z)


def row_screw_length(st: Geometry) -> float:
    return st.half + 33.0 - (row_bearings_y(st)[0] - 10.0)


def row_drive(st: Geometry) -> dict:
    """Behind the tray's sweep: the coupler, the motor's bracket and the motor."""
    y, h = st.half, MOTOR / 2
    return {
        "row_coupler": cyl_y(COUPLER_D / 2, y + 21.0, y + 21.0 + COUPLER_L, z=AXIS_Z) - cyl_y(4.0, y + 20.0, y + 33.0, z=AXIS_Z),
        "row_motor_bracket": box(-h - 4.0, h + 4.0, y + 46.0, y + 51.0, 0.0, AXIS_Z + h + 2.0) - cyl_y(11.5, y + 45.0, y + 52.0, z=AXIS_Z),
        "row_motor": box(-h, h, y + 51.0, y + 51.0 + MOTOR_L, AXIS_Z - h, AXIS_Z + h),
    }


def rollers(st: Geometry):
    """Four bearings under the tray, below the head: they take the push of the needles, so that the rails only guide."""
    z = st.zc - BEARING_D / 2
    wheels = P._sum(cyl_x(BEARING_D / 2, s * x - BEARING_W / 2, s * x + BEARING_W / 2, z=z) for x in ROLLER_X for s in (-1, 1))
    stands = []
    for x in ROLLER_X:
        for s in (-1, 1):
            c = s * x
            stands += [box(c - 9.0, c + 9.0, -12.0, 12.0, 0.0, 5.0), box(c - 9.0, c - BEARING_W / 2 - 0.5, -8.0, 8.0, 5.0, z + 5.0), box(c + BEARING_W / 2 + 0.5, c + 9.0, -8.0, 8.0, 5.0, z + 5.0)]
    return wheels, P._sum(stands)


def row_sensors(st: Geometry):
    """Three Hall switches under the tray's floor, 1.2 mm from the magnets in it, on a printed holder.

    The holder stands on the breadboard between a roller and a rail, and is
    held by one screw in the hole of the grid that is nearest."""
    x0, x1 = SENSOR_X[0] - 4.0, SENSOR_X[-1] + 4.0
    hole = (1.5 * GRID, 2 * GRID)
    holder = box(x0, x1, SENSOR_Y - 5.0, hole[1] + 9.0, 0.0, 6.0) + box(x0, x1, SENSOR_Y - 5.0, SENSOR_Y + 5.0, 6.0, st.zc - 4.0)
    holder -= cyl_z(3.4, -1, 7, x=hole[0], y=hole[1])
    chips = P._sum(box(x - 2.05, x + 2.05, SENSOR_Y - 0.75, SENSOR_Y + 0.75, st.zc - 4.0, st.zc - 1.2) for x in SENSOR_X)
    screw = cyl_z(3.1, 0.0, 6.0, x=hole[0], y=hole[1]) + cyl_z(4.8, 6.0, 12.0, x=hole[0], y=hole[1])  # 1/4-20, into the breadboard
    return holder, chips, screw


def _switch(x0: float, y0: float, z0: float, long: str, press: str, toward: int):
    """A microswitch with its lever, its body's low corner at (x0, y0, z0).

    Args:
        long: the axis its body is long along ("x" or "y").
        press: the axis its lever is pressed along ("y" or "z").
        toward: +1 if the lever is on the body's high side along ``press``, -1 if on its low side.
    """
    size = {long: SWITCH[0], press: SWITCH[1]}
    size[({"x", "y", "z"} - set(size)).pop()] = SWITCH[2]
    lo = {"x": x0, "y": y0, "z": z0}
    hi = {k: lo[k] + size[k] for k in lo}
    body = box(lo["x"], hi["x"], lo["y"], hi["y"], lo["z"], hi["z"])
    a, b = (hi[press] + 1.2, hi[press] + 1.7) if toward > 0 else (lo[press] - 1.7, lo[press] - 1.2)
    lev = dict(lo), dict(hi)
    lev[0][press], lev[1][press] = a, b
    return body + box(lev[0]["x"], lev[1]["x"], lev[0]["y"], lev[1]["y"], lev[0]["z"], lev[1]["z"])


def home_switch(st: Geometry):
    """A microswitch that the back edge of the tray's floor presses, with the wash rows under the head, and the printed post it is on."""
    x0, y = -TRAY_X + 2.0, st.half + 1.7  # the lever stands 1.7 mm off its body; pressed, it is flush
    z = st.zc + st.t / 2 - SWITCH[2] / 2
    switch = _switch(x0, y, z, "x", "y", -1)
    post = box(x0, x0 + SWITCH[0], y, y + SWITCH[1] + 6.0, 0.0, z) + box(x0, x0 + SWITCH[0], y + SWITCH[1], y + SWITCH[1] + 6.0, z, z + SWITCH[2])
    return switch, post


HEAD_SWITCH_Y = 14.0  # of the head's two switches, behind the post they are on


def head_switches(st: Geometry):
    """Two microswitches beside a post.  The head's block on that post presses the upper one from below when the
    head is up, and the head's plate presses the lower one from above when the head is down.  Each is on a printed
    clamp around the post."""
    x = POST_X - SWITCH[2] / 2
    top = st.z_head + st.t + 30.0 + st.drop  # of the block, head up
    up = _switch(x, HEAD_SWITCH_Y, top + 1.7, "y", "z", -1)
    down = _switch(x, HEAD_SWITCH_Y, st.z_head - 1.7 - SWITCH[1], "y", "z", 1)

    def clamp(z0: float, z1: float, zs: float):
        part = box(POST_X - 11.0, POST_X + 11.0, -11.0, HEAD_SWITCH_Y + SWITCH[0], z0, z1) - cyl_z(POST_R + 0.1, z0 - 1, z1 + 1, x=POST_X)
        return part - box(x - 0.2, x + SWITCH[2] + 0.2, HEAD_SWITCH_Y - 0.5, HEAD_SWITCH_Y + SWITCH[0] + 1, zs - 0.2, zs + SWITCH[1] + 0.2)

    clamps = clamp(top + 1.7 + 4.0, top + 1.7 + SWITCH[1] + 6.0, top + 1.7) + clamp(st.z_head - 1.7 - SWITCH[1] - 6.0, st.z_head - 1.7 - 4.0, st.z_head - 1.7 - SWITCH[1])
    return up + down, clamps


def posts(st: Geometry):
    return P._sum(cyl_z(POST_R, 0.0, st.post, x=s * POST_X) for s in (-1, 1))


def beam(st: Geometry):
    return box(-POST_X - 10.0, POST_X + 10.0, -BED / 2, BED / 2, st.post, st.post + BED) - cyl_z(5.0, st.post - 1, st.post + BED + 1)


def lift_bearings(st: Geometry):
    """Two flanged bearings (KFL08), one under the beam and one on it.  Together they keep the leadscrew upright."""
    long, wide, thick = FLANGE
    one = lambda z: box(-long / 2, long / 2, -wide / 2, wide / 2, z, z + thick) - cyl_z(4.1, z - 1, z + thick + 1)  # noqa: E731
    return one(st.post - thick) + one(st.post + BED)


def lift_collars(st: Geometry):
    """A collar on the leadscrew outside each bearing.  The lower one takes the push of the needles, the upper one the head's weight."""
    low, high = st.post - FLANGE[2], st.post + BED + FLANGE[2]
    return (cyl_z(COLLAR_D / 2, low - COLLAR_L, low) + cyl_z(COLLAR_D / 2, high, high + COLLAR_L)) - cyl_z(4.0, low - COLLAR_L - 1, high + COLLAR_L + 1)


def _lift_z(st: Geometry) -> tuple[float, float]:
    """Underside of the coupler, and top of the bracket that carries the gearbox."""
    z = st.post + BED + FLANGE[2] + COLLAR_L + 2.0
    return z, z + COUPLER_L + 2.0 + 4.0


def lift_drive(st: Geometry) -> dict:
    h, w = MOTOR / 2, FLANGE[0] / 2 + 1.0  # the bracket stands on the beam, astride the upper bearing
    z0 = st.post + BED
    zc, top = _lift_z(st)
    bracket = box(-w - 4.0, w + 4.0, -h, h, z0, top) - box(-w, w, -h - 1, h + 1, z0 - 1, top - 4.0) - cyl_z(11.5, top - 5.0, top + 1.0)
    return {
        "lift_screw": cyl_z(4.0, st.z_bridge - 3.0, zc + 12.0),
        "lift_coupler": cyl_z(COUPLER_D / 2, zc, zc + COUPLER_L) - cyl_z(4.0, zc - 1.0, zc + 12.0),
        "lift_bracket": bracket,
        "lift_gearbox": cyl_z(GEARBOX_D / 2, top, top + GEARBOX_L),
        "lift_motor": box(-h, h, -h, h, top + GEARBOX_L, top + GEARBOX_L + GEAR_MOTOR_L),
    }


def lift_screw_length(st: Geometry) -> float:
    return _lift_z(st)[0] + 12.0 - (st.z_bridge - 3.0)


def spines(st: Geometry):
    z = st.z_head + st.t
    return P._sum(box(-SPINE_END, SPINE_END, s * st.spine_y - BED / 2, s * st.spine_y + BED / 2, z, z + BED) for s in (-1, 1))


def bridge(st: Geometry):
    """Printed, standing on the two spines: it holds the lift's nut."""
    y = st.spine_y + BED / 2
    part = box(-BRIDGE_X, BRIDGE_X, -y, y, st.z_bridge, st.z_bridge + BRIDGE_T) - cyl_z(NUT_BODY / 2 + 0.2, st.z_bridge - 1, st.z_bridge + BRIDGE_T + 1)
    part -= _screw_holes("z", (0.0, 0.0, st.z_bridge + BRIDGE_T))
    return part + P._sum(box(-BRIDGE_X, BRIDGE_X, s * st.spine_y - BED / 2, s * st.spine_y + BED / 2, st.z_head + st.t + BED, st.z_bridge) for s in (-1, 1))


def bushing_blocks(st: Geometry):
    """Printed, at both ends of the spines: each slides on a post."""
    z = st.z_head + st.t
    one = lambda s: box(*sorted((s * SPINE_END, s * HEAD_X)), -st.half_head, st.half_head, z, z + 30.0) - cyl_z(POST_R + 0.1, z - 1, z + 31.0, x=s * POST_X)  # noqa: E731
    return one(-1) + one(1)


def hangers(st: Geometry, dy: float):
    """Between a needle bar and the head's plate, where the screws are: as thick as a hub's rim."""
    z = st.zb + P.Z_OUT_HUB + P.HUB_L - P.RIM
    y = dy - P.DY
    return P._sum(box(x - 4.0, x + 4.0, y - P.FRONT, y + P.HUB_R + 1.2, z, st.z_head) for x in P._webs(LINES))


def wash_block(st: Geometry, y: float):
    """Printed: six wells in place of six vials, joined by a channel along its bottom to a barb at one end, for the vacuum."""
    z = st.zb
    part = box(-87.5, 87.5, y - 13.5, y + 13.5, z, z + WASH_TOP)
    part -= P._sum(cyl_z(WELL_R, z + 10.0, z + WASH_TOP + 1, x=x, y=y) + cyl_z(1.5, z + 6.0, z + 11.0, x=x, y=y) for x in st.xs)
    part -= cyl_x(2.0, st.xs[0], 88.0, y=y, z=z + 6.0)
    return part


def wash_barb(st: Geometry, y: float):
    return cyl_x(2.4, 87.5, 99.0, y=y, z=st.zb + 6.0) - cyl_x(1.2, 87.0, 100.0, y=y, z=st.zb + 6.0)


def wash_strip(st: Geometry, y: float):
    return box(-87.5, 87.5, y - 13.5, y + 13.5, st.zb + WASH_TOP, st.zb + WASH_TOP + STRIP)


def standoffs(st: Geometry):
    out = []
    for x, y in _standoffs(st):
        out += [cyl_z(3.5, st.zb, st.z_pocket, x=x, y=y), cyl_z(3.5, st.z_pocket + st.t, st.z_lid, x=x, y=y), cyl_z(6.0, st.lid_top, st.lid_top + 6.0, x=x, y=y)]
    return P._sum(out)


def magnets(st: Geometry):
    return P._sum(cyl_z(MAGNET_D / 2 - 0.02, st.zc, st.zc + 3.0, x=x, y=y) for x, y in st.magnets())


# ---- the carrier tube, with a needle clamp for each row ------------------
def clamp_x(st: Geometry) -> list[float]:
    return [(k - (st.rows - 1) / 2) * CLAMP_PITCH for k in range(st.rows)]


def _clamp_at(st: Geometry, x0: float) -> Pos:
    return Pos(x0, st.carrier_y - P.CARRIER_Y, st.carrier_z - (P.ZB + P.CARRIER_Z))


def carrier(st: Geometry):
    y, z = st.carrier_y, st.carrier_z
    part = cyl_x(M.TUBE_OD / 2, -80.0, 150.0, y=y, z=z) - cyl_x(M.TUBE_BORE / 2, -81.0, 151.0, y=y, z=z)
    return part - P._sum(cyl_y(P.CLAMP_NEEDLE_R + 0.05, y, y + M.TUBE_OD, x=x0 + n, z=z) for x0 in clamp_x(st) for n in P.clamp_x(LINES))


def outlet_path(st: Geometry, j: int, i: int, lift: float) -> list[tuple[float, float, float]]:
    """Vial ``i`` of row ``j``: up between the spines to above the bridge, forward over the front spine, across to its
    place in the row's clamp, and onto its needle there.  Rows further back pass over those in front."""
    x, n = st.xs[i], clamp_x(st)[j] + P.clamp_x(LINES)[i]
    y = st.row_dy[j] - P.DY
    z = st.z_bridge + BRIDGE_T + 3.5 + 8.0 + lift + 6.0 * j
    back = st.carrier_y + P._clamp_y()[1] - P.CARRIER_Y
    return [(x, y, st.zb + P.Z_OUT_HUB + P.HUB_L + P.FITTING_L + lift), (x, y, z), (x, -(st.spine_y + BED / 2 + 8.0), z), (n, back + 25.0, st.carrier_z), (n, back, st.carrier_z)]


def outlet_tubes(st: Geometry, lift: float):
    """Every outlet tube, drawn in straight pieces (they are soft, and 300 mm long)."""
    out = []
    for j in range(st.rows):
        for i in range(LINES):
            out += bent_rod(outlet_path(st, j, i, lift), P.OUT_TUBE_R).solids()
    return Compound(children=out)  # not fused: they may touch where they come together


# ----------------------------------------------------------------------
# Placed as in use
# ----------------------------------------------------------------------
def items(st: Geometry, at: int = 0, down: bool = False) -> list[Placed]:
    """The stage with group ``at`` (0: the wash rows) under the head, and the head down (needles in) or lifted."""
    if not 0 <= at < st.groups:
        raise ValueError(f"group {at}: 0 (the wash rows) to {st.groups - 1}")
    lift = 0.0 if down else st.drop
    cy = st.carriage_y(at)
    stand_k, block_k = zip(*(_pillow(y) for y in row_bearings_y(st)))
    wheels, wheel_stands = rollers(st)
    holder, chips, holder_screw = row_sensors(st)
    home, home_post = home_switch(st)
    head_sw, head_clamps = head_switches(st)
    still = [
        Placed("table", table(st), "table", ""),
        Placed("rail_beds", rail_beds(st), "extrusion", ""),
        Placed("rails", rails(st), "steel", ""),
        Placed("posts", posts(st), "steel", ""),
        Placed("beam", beam(st), "extrusion", ""),
        Placed("lift_bearings", lift_bearings(st), "lever", ""),
        Placed("lift_collars", lift_collars(st), "brass", ""),
        Placed("row_screw", row_screw(st), "steel", ""),
        Placed("row_bearings", P._sum(block_k), "lever", ""),
        Placed("row_bearing_stands", P._sum(stand_k), "print", ""),
        Placed("rollers", wheels, "steel", ""),
        Placed("roller_stands", wheel_stands, "print", ""),
        Placed("row_sensor_holder", holder, "print", ""),
        Placed("row_sensor_screw", holder_screw, "steel", ""),
        Placed("row_sensors", chips, "sensor", ""),
        Placed("home_switch", home, "sensor", ""),
        Placed("home_switch_post", home_post, "print", ""),
        Placed("head_switches", head_sw, "sensor", ""),
        Placed("head_switch_clamps", head_clamps, "print", ""),
        Placed("carrier_tube", carrier(st), "odor", ""),
        Placed("clamps", P._sum(_clamp_at(st, x0) * P.clamp(LINES) for x0 in clamp_x(st)), "lever", ""),
        Placed("clamp_needles", P._sum(_clamp_at(st, x0) * P.clamp_needle(n) for x0 in clamp_x(st) for n in P.clamp_x(LINES)), "steel", ""),
        Placed("outlet_tubes", outlet_tubes(st, lift), "odor", ""),
    ]
    colors = {"row_coupler": "steel", "row_motor_bracket": "print", "row_motor": "motor", "lift_screw": "steel", "lift_coupler": "steel", "lift_bracket": "print", "lift_gearbox": "steel", "lift_motor": "motor"}
    still += [Placed(n, shape, colors[n], "") for n, shape in {**row_drive(st), **lift_drive(st)}.items()]

    head = [
        Placed("head_plate", head_plate(st).solid(), "hold_down", ""),
        Placed("spines", spines(st), "extrusion", ""),
        Placed("bridge", bridge(st), "print", ""),
        Placed("lift_nut", _nut("z", (0.0, 0.0, st.z_bridge + BRIDGE_T)), "brass", ""),
        Placed("lift_nut_screws", _nut_screws("z", (0.0, 0.0, st.z_bridge + BRIDGE_T)), "steel", ""),
        Placed("bushing_blocks", bushing_blocks(st), "print", ""),
    ]
    for j, dy in enumerate(st.row_dy):
        to_row = Pos(0, dy - P.Y, st.zb - P.ZB)
        for part in P.head(2, LINES, saddle=False):
            if part.name == "outlet_keeper":  # the head's plate does that
                continue
            shape = to_row * part.shape
            if part.name == "needle_bar":
                shape = shape + hangers(st, dy)
            head.append(Placed(f"{part.name}_{j}", shape, part.color, ""))

    tray = [
        Placed("blocks", blocks(st), "steel", ""),
        Placed("risers", risers(st), "print", ""),
        Placed("row_nut_bracket", row_nut_bracket(st), "print", ""),
        Placed("row_nut", _nut("y", ROW_NUT), "brass", ""),
        Placed("row_nut_screws", _nut_screws("y", ROW_NUT, 7.0), "steel", ""),
        Placed("tray_floor", carriage_plate(st).solid(), "existing", ""),
        Placed("tray_holes", pocket_plate(st).solid(), "existing", ""),
        Placed("lid", lid(st).solid(), "hold_down", ""),
        Placed("standoffs", standoffs(st), "steel", ""),
        Placed("magnets", magnets(st), "sensor", ""),
    ]
    up = Pos(0, 0, st.zb - P.ZB)
    for j, y in enumerate(st.rows_y(0)):
        tray += [
            Placed(f"wash_block_{j}", wash_block(st, y), "wash", ""),
            Placed(f"wash_barb_{j}", wash_barb(st, y), "brass", ""),
            Placed(f"wash_strip_{j}", wash_strip(st, y), "septum", ""),
            Placed(f"wash_clamp_{j}", wash_clamp(st).moved(dy=y).solid(), "hold_down", ""),
        ]
    for g in range(1, st.groups):
        for j, y in enumerate(st.rows_y(g)):
            tray += [Placed(part.name, up * part.shape, part.color, "") for part in P.row(LINES, y, f"_{g}_{j}")]
    return still + [p.moved(z=lift) for p in head] + [p.moved(y=cy) for p in tray]


@dataclass(frozen=True)
class Step:
    """One pose of changing sets: what was just done, the group under the head, and whether the head is down."""

    text: str
    at: int
    down: bool


def steps(st: Geometry, before: int = 1, after: int = 2) -> list[Step]:
    """From a recording of set ``before`` to one of set ``after``, by way of the wash rows: six moves of two steppers, so seven poses."""
    after = min(after, st.sets)
    n = st.rows * LINES
    return [
        Step(f"Recording set {before}: the head is down, and its {2 * n} needles are in the set's {n} vials.\nAir goes in through an inlet needle, and odor out through the outlet needle beside it.", before, True),
        Step(f"All valves shut. The lift's stepper raises the head {st.drop:.0f} mm.\nThe lid holds the vials down, and each septum shuts behind its needles.", before, False),
        Step(f"The tray's stepper moves it {abs(before) * st.group:.0f} mm: the wash rows are under the head.", 0, False),
        Step("The head comes down: every needle is in a well of a wash block. The vacuum valve opens, and the odor\nvalves a few at a time: clean air from each inlet needle, and back through each outlet tube, leaves by the vacuum.", 0, True),
        Step("All valves shut again, and the head goes up.", 0, False),
        Step(f"The tray moves {abs(after) * st.group:.0f} mm, to set {after}.", after, False),
        Step(f"The head comes down: set {after} is connected. The carrier tube has not moved, and nothing was done by hand.", after, True),
    ]


def callouts(st: Geometry, step: Step) -> list[tuple[str, tuple[float, float, float], str]]:
    """What to point out in a picture of ``step``: a text, the point it is about, and its colour."""
    lift = 0.0 if step.down else st.drop
    cy = st.carriage_y(step.at)
    return [
        ("inlets: clean air in,\na tube per valve", (st.xs[-1], st.row_dy[-1] + P.DY, st.zb + P.Z_IN_HUB + P.HUB_L + P.FITTING_L + 40.0 + lift), "air"),
        ("outlets: odor out, a tube per vial\nto a needle clamp", (st.xs[0], st.row_dy[0] - P.DY, st.zb + P.Z_OUT_HUB + P.HUB_L + P.FITTING_L / 2 + lift), "odor"),
        ("carrier tube, to the fly: fixed", (150.0, st.carrier_y, st.carrier_z), "odor"),
        ("head: a needle bar per row, under\na plate that slides on two posts", (HEAD_X, 0.0, st.z_head + st.t + 15.0 + lift), "ink"),
        ("lift: stepper with a gearbox, and\na leadscrew that pushes the head down", (MOTOR / 2, 0.0, _lift_z(st)[1] + GEARBOX_L + GEAR_MOTOR_L / 2), "ink"),
        ("wash rows: wells on house vacuum,\nunder a strip of silicone", (-87.5, cy + st.rows_y(0)[0], st.zb + WASH_TOP - 15.0), "air"),
        (f"sets 1 to {st.sets}: {st.rows} row{'s' if st.rows > 1 else ''} of six vials each", (TRAY_X, cy + st.group_y(st.sets), st.z_pocket + st.t / 2), "ink"),
        ("lid: a hole per needle,\nholds the vials down", (TRAY_X, cy + st.group_y(max(st.sets - 1, 0)), st.lid_top), "ink"),
        ("tray's stepper and leadscrew", (MOTOR / 2, st.half + 51.0 + MOTOR_L / 2, AXIS_Z), "ink"),
        ("rails on 20 mm extrusion,\non the breadboard", (-RAIL_X - BED / 2, -st.rail_len / 2 + 10.0, BED / 2), "ink"),
        ("1/2 in posts, in the\nbreadboard's holes", (-POST_X, 0.0, st.post - 30.0), "ink"),
    ]


def clearances(st: Geometry) -> dict[str, float]:
    """mm to spare where the stage is tight; all have to be positive."""
    return {
        "needle tips above the lid, head up": st.zb + P.IN_TIP + st.drop - st.lid_top,
        "lid above the wash blocks' clamps": st.z_lid - (st.zb + WASH_TOP + STRIP + st.lid_t),
        "lid above the caps": st.z_lid - (st.zb + P.CAP_Z1),
        "needle bars above the lid's thumb nuts": st.zb + P.Z_IN_HUB + P.HUB_L - P.RIM - P.TIER - (st.lid_top + 6.0),
        "posts beside the tray": POST_X - POST_R - TRAY_X,
        "tray's floor above the leadscrew's bearing": st.zc - (AXIS_Z - KP[3] + KP[2]),
        "tray's floor above the leadscrew's nut": st.zc - (AXIS_Z + NUT_FLANGE / 2),
        "tray's motor above the breadboard": AXIS_Z - MOTOR / 2,
        "rows of vials apart": st.pitch - VIAL_HOLE,
        "posts longer than the lifted head needs": st.post - st.post_need(),
        "head's switches below the lower bearing's collar": st.post - FLANGE[2] - COLLAR_L - (st.z_head + st.t + 30.0 + st.drop + 1.7 + SWITCH[1] + 6.0),
    }


def checks(st: Geometry) -> list[tuple[str, bool, str]]:
    """What a build checks: (name, passed, detail)."""
    s = st.p.stage
    tight = {k: v for k, v in clearances(st).items() if v <= 0.3}
    need, have = st.lift_need(), st.lift_force()
    large = [f"{f.name} ({f.size[0]:.0f} x {f.size[1]:.0f} mm)" for f in flats(st) if not f.fits(s.laser_x, s.laser_y)]
    webs = [f"{f.name}: {p}" for f in flats(st) for p in f.problems()[:2]]
    sizes = ", ".join(f"{f.name} {f.size[0]:.0f} x {f.size[1]:.0f}" for f in flats(st))
    return [
        ("stage: fits its room", st.fits(), fit_text(st)),
        ("stage: nothing is in the way of what moves", not tight, "; ".join(f"{k}: {v:.1f} mm" for k, v in tight.items()) or f"the head is lifted {st.drop:.0f} mm and the tray moves {st.travel:.0f} mm; least room: " + ", ".join(f"{k} {v:.1f} mm" for k, v in sorted(clearances(st).items(), key=lambda kv: kv[1])[:3])),
        ("stage: the posts are long enough", st.post >= st.post_need(), f"{st.post:.0f} mm posts, and the lifted head needs {st.post_need():.0f}"),
        ("stage: the lift is strong enough", have >= MARGIN * need, f"{need:.0f} N to push {st.rows * LINES * 2} needles at {s.needle_force:g} N each (a guess); the leadscrew gives about {have:.0f} N, and {MARGIN:g} times the need is wanted"),
        ("stage: every row has its own number", st.groups <= 7, f"{st.groups} groups of rows, numbered 1 to {st.groups} by {len(st.magnets())} magnets and three Hall switches"),
        ("stage: the plates fit the laser's bed", not large, ", ".join(large) + f" do not fit {s.laser_x:.0f} x {s.laser_y:.0f} mm" if large else f"{sizes}, on a bed of {s.laser_x:.0f} x {s.laser_y:.0f} mm"),
        ("stage: the plates' holes leave sheet between them", not webs, "; ".join(webs) or "at least 0.8 mm between any two openings, and to the edge"),
    ]


def shopping(st: Geometry) -> list[tuple[str, str]]:
    """(what, how many or how long), for the stage as set in params.toml."""
    n = st.rows * LINES
    posts_n = len(_standoffs(st))
    return [
        ("Linear rail MGN12 with two MGN12H blocks", f"2, {st.rail_len:.0f} mm long"),
        ("Extrusion, 20 x 20 mm: under the rails", f"2, {st.rail_len:.0f} mm"),
        ("Extrusion, 20 x 20 mm: the head's spines, and the beam on the posts", f"2 of {2 * SPINE_END:.0f} mm, 1 of {2 * POST_X + 20:.0f} mm"),
        ("Post, 1/2 in (Thorlabs TR series), at least this long", f"2, {st.post_need():.0f} mm ({st.post:.0f} as set)"),
        (f"Leadscrew T8, lead {st.p.stage.row_lead:g} mm, with nut: the tray's", f"1, {math.ceil(row_screw_length(st) / 50) * 50:.0f} mm (cut to {row_screw_length(st):.0f})"),
        (f"Leadscrew T8, lead {st.p.stage.lift_lead:g} mm, with nut: the lift's", f"1, {math.ceil(lift_screw_length(st) / 50) * 50:.0f} mm (cut to {lift_screw_length(st):.0f})"),
        ("Stepper NEMA 17: the tray's", "1"),
        (f"Stepper NEMA 17 with a planetary gearbox of about {st.p.stage.lift_gear:g}:1: the lift's", "1"),
        ("Coupler, 5 to 8 mm and 8 to 8 mm", "1 each"),
        ("Pillow block KP08 (tray's leadscrew), flanged bearing KFL08 (lift's)", "2, 2"),
        ("Shaft collar for 8 mm (lift's leadscrew, outside each bearing)", "2"),
        ("Screw M3 x 12 (the two nuts' flanges)", "8"),
        ("Bearing 608, as rollers under the tray", "4"),
        ("Standoff M4, male-female, 20 mm and 35 mm; thumb nut M4", f"{posts_n} of each"),
        ("Microswitch (tray home, head up, head down)", "3"),
        ("Hall switch, and 3 mm magnets", f"3, {len(st.magnets())}"),
        ("Needles with hubs, 18 gauge (outlets) and 20 gauge (inlets), and a male luer to barb fitting for each", f"{n} of each gauge, {2 * n} fittings"),
        ("Needle clamp, as now, on the carrier tube", f"{st.rows}"),
        ("Vials with septum caps", f"{n * st.sets}"),
        (f"Laser-cut, {st.t:g} mm sheet: tray floor, tray holes, head plate", "1 each"),
        (f"Laser-cut, {st.lid_t:g} mm sheet: lid; wash clamp", f"1; {st.rows}"),
        ("Printed: needle bar and strip over its inlet hubs; wash block", f"{st.rows} of each"),
        ("Printed: bridge, 2 bushing blocks, 4 risers, nut bracket, 2 roller stands, 2 bearing stands, 2 motor brackets, sensor holder, switch brackets, feet for the extrusions", "1 set"),
        ("Silicone sheet 1.5 mm, in strips of 175 x 27 mm", f"{st.rows}"),
        ("Vacuum: valve, flow meter with needle valve, filter, tube and barbs (septum_stage.md)", "1 set"),
    ]


def report_lines(st: Geometry) -> list[str]:
    w, d, h = st.size()
    lines = [
        "", "## The stage for vials with septa", "",
        f"`[stage]` in `params.toml`: {fit_text(st)}. The tray is {st.length:.0f} mm long and moves {st.travel:.0f} mm, {st.group:.0f} mm from one set to the next. "
        f"The head is lifted {st.drop:.0f} mm. See [septum_stage.md](../septum_stage.md).",
        "", "| For the stage | How many |", "|---|---|",
    ]
    lines += [f"| {a} | {b} |" for a, b in shopping(st)]
    lines += ["", "| Plate to cut (`out/laser/`) | Size | Sheet | How many | Notes |", "|---|---|---|---|---|"]
    lines += [f"| `{f.name}.svg` | {f.size[0]:.0f} x {f.size[1]:.0f} mm | {f.t:g} mm | {flat_count(st, f.name)} | {f.note.split('. ', 1)[1] if '. ' in f.note else ''} |" for f in flats(st)]
    opts = options(st.p)
    lines += ["", f"What fits {st.p.stage.room_x:.0f} x {st.p.stage.room_y:.0f} x {st.p.stage.room_z:.0f} mm: " + "; ".join(f"{_n(r, 'row')} of six with up to {_n(n, 'set')}" if n else f"{_n(r, 'row')}: none" for r, n in opts.items()) + "."]
    return lines
