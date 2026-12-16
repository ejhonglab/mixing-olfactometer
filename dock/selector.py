"""The pinch selector: lets air through to the vials of one set at a time.

Every line splits into one soft tube per set.  The tubes of a set lie side by
side under a spring-loaded bar, which pinches them shut.  A hexagonal shaft
carries one cam per bar, each turned 60 degrees further than the last, so a
stepper opens one set at a time; in the sixth position every set is shut.

Coordinates: X along the shaft (set 1 at -X, the motor at +X), Y along the
tubes (air comes in at -Y), Z up.  The tubes lie on z = 0 and the shaft is at
z = ``zs``.  Only clean air passes here, and only inside the tubes.

Printed parts:

* ``selector_base``: floor, walls with a window per tube, a bay per bar, and
  the motor's plate.
* ``selector_lid``: holds the springs down.
* ``pinch_bar``: one per set; the shaft passes through it.
* ``cam``: one per set, all the same.
* ``end_bush``: carries the shaft's far end, and the encoder's magnet.
* ``coupler``: joins the shaft to the motor, and shows which set is open.
* ``encoder_cap``: holds the encoder board in front of the magnet.
* ``zero_key``: holds the shaft at exactly one position, to set the encoder's zero.
* ``tee_rack``: stands in front of the tubes' inlets, with a hole for every
  tube, in a row per line.  Each line's tees sit behind its row.
"""

from __future__ import annotations

import dataclasses
import functools
import math

from build123d import Pos, Rot
from cad_build.geom import box, cached_part, cyl_x, cyl_y, cyl_z, hex_z, hexagon, prism_xz, prism_yz, reframe, revolve_rz

from .params import Params

POSITIONS = 6  # of a hexagonal shaft
STEP_DEG = 360.0 / POSITIONS

# M3 hardware
M3_R = 1.7  # clearance hole
M3_NUT_AF, M3_NUT_H = 5.5, 2.4
M3_NUT_CORNER = M3_NUT_AF / math.sqrt(3) + 0.12  # how far a slot has to reach past the screw
M3_HEAD_R, M3_HEAD_H = 2.75, 3.0
M5_R = 2.7

M3_LENGTHS = (6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50)

OPEN_MARGIN = 0.25  # an open bar clears the tube by this much
# the bar's section
NOSE_H, BEAM, ROOF, SIDE, CHANNEL = 2.5, 4.0, 5.0, 3.2, 2.0
EDGE_R = 1.0  # of the edge that pinches
PLAY = 0.6  # between a lobe and the sides and floor of the bar's window
PLATE = 6.0  # the motor's plate
COUPLER_AF = 17.0
FOOT = 22.0  # width of the strip that screws onto a 20 mm extrusion
KEY_T = 5.0
STRIP = 12.0  # in front of the inlets, which the tee rack screws to
RACK_T, RACK_FOOT, RACK_EDGE = 3.0, 5.0, 6.0


def stock_length(need: float) -> int:
    """Shortest M3 screw that is commonly stocked and at least this long."""
    return next(n for n in M3_LENGTHS if n >= need)


class Geometry:
    """Dimensions of the selector, worked out from :class:`Params`."""

    def __init__(self, p: Params):
        self.p = p
        t, c, k, m, e = p.tube, p.selector, p.spring, p.motor, p.encoder
        # the tube
        self.wall2 = t.od - t.bore  # both walls together
        self.gap_shut = self.wall2 * (1 - t.squeeze)
        self.gap_stop = self.wall2 * (1 - t.max_squeeze)
        self.gap_open = t.od + OPEN_MARGIN
        self.lift = self.gap_open - self.gap_shut
        self.flat_w = math.pi * t.bore / 2 + self.wall2  # width of a tube pinched flat
        self.slot_w = self.flat_w + 0.4
        self.rib_w = c.pitch - self.slot_w
        self.win_h = t.od + 0.6
        # the cam: a round part of radius rb, and a lobe that reaches R
        self.rise = self.lift + c.clearance
        self.flank = c.free_deg - c.dwell_deg / 2  # degrees from the end of the dwell to the round part
        self.R = c.lobe_r + self.rise / (1 - math.cos(math.radians(self.flank)))
        self.rb = self.R - self.rise
        self.corner = c.shaft_af / math.sqrt(3) + c.shaft_fit
        self.af_slide = c.shaft_af + 2 * c.shaft_fit  # cams slide on
        self.af_tight = c.shaft_af + c.shaft_fit  # bush and coupler are pushed on
        # how far a cam can turn on the shaft: a corner moves until it meets a flat
        self.play_deg = math.degrees(c.shaft_fit / (c.shaft_af / math.sqrt(3) * math.sin(math.radians(30))))
        self.rj = self.rb - 0.4  # journals
        if self.rj - self.corner < 1.8:
            raise ValueError(f"the cam is only {self.rj - self.corner:.1f} mm thick around the shaft: use a thinner shaft, or a smaller selector.free_deg")
        # along the shaft
        self.bay = c.lines * c.pitch
        self.group = self.bay + c.partition
        self.length = c.sets * self.bay + (c.sets - 1) * c.partition + 2 * c.wall
        self.x0, self.x1 = -self.length / 2, self.length / 2
        self.bay_x = [self.x0 + c.wall + self.bay / 2 + i * self.group for i in range(c.sets)]
        self.partition_x = [x + self.group / 2 for x in self.bay_x[:-1]]
        self.tube_dx = [(i - (c.lines - 1) / 2) * c.pitch for i in range(c.lines)]
        # the bar's section, measured up from its pinching edge
        self.win_w = 2 * (self.R + PLAY)
        self.bar_floor = NOSE_H + BEAM
        self.bar_roof = self.bar_floor + self.rb + c.clearance + self.R + PLAY  # the face a cam lifts
        self.bar_top = self.bar_roof + ROOF
        self.bar_d = self.win_w + 2 * SIDE
        self.bar_w = self.bay - 0.5
        # heights in the base, with the bars pinching
        self.zs = self.gap_shut + self.bar_floor + self.R + PLAY
        self.z_bar_top = self.gap_shut + self.bar_top
        self.yi = self.bar_d / 2 + 0.25
        self.yo = self.yi + c.wall
        self.z_top = self.z_bar_top + CHANNEL + self.lift + 1.5
        # springs
        self.preload = c.lines * t.force * k.margin / k.per_bar  # N each, bar pinching
        self.installed = k.free - self.preload / k.rate
        self.z_seat = self.z_bar_top + self.installed
        self.pocket = self.z_seat - self.z_top
        if self.pocket < 3.0:
            raise ValueError(f"the springs would be {self.installed:.1f} mm long when installed, too short to reach the lid: use longer or stiffer ones")
        self.lid_t = max(self.pocket + 3.0, 6.0)
        self.spring_dx = [0.0] if k.per_bar == 1 else [-self.bay / 4, self.bay / 4]
        # lid screws: along both long walls
        n = max(2, round(self.length / 60.0) + 1)
        reach = self.length / 2 - c.wall - 5.0
        self.lid_x = [-reach + 2 * reach * i / (n - 1) for i in range(n)]
        self.lid_y = self.yi + c.wall / 2 + 0.5  # leaves a skin between the nuts and the bars
        self.z_nut = self.z_top - 10.0
        # motor end
        self.gap = m.shaft_len - PLATE + 3.5  # between the end wall and the motor's plate
        self.x_plate = self.x1 + self.gap
        # the coupler's set screw ends on the flat of the motor's shaft, below its surface
        self.set_screw = max(n for n in (3, 4, 5, 6, 8) if n <= COUPLER_AF / 2 - (m.shaft_d / 2 - m.flat))
        self.x_end = self.x_plate + PLATE
        self.y_plate = max(m.face / 2, self.yo)
        self.z_plate = self.zs + m.face / 2
        # encoder end, going outwards (-X) from the end wall
        self.r_boss = e.magnet_d / 2 + 1.6
        self.x_socket = self.x0 - 1.3  # where the shaft ends in the bush
        self.x_magnet = self.x_socket - 1.6 - (e.magnet_t + 0.1)  # outer face of the magnet
        self.x_board = self.x_magnet - e.gap - e.chip_h  # face of the board that carries the chip
        self.x_cap = self.x_board - e.board_t
        self.cap_y = e.board / 2 + 6.5
        self.cap_z = e.board / 2 + 2.5
        self.cap_screw_y = e.board / 2 + 1.75
        if self.cap_y > self.yo:
            raise ValueError("the encoder board is wider than the selector")
        # the cap's screws end in nuts inside the end wall
        cap_t = self.x0 - self.x_cap
        self.cap_screw = stock_length(cap_t + 3.4)
        if self.cap_screw - cap_t > c.wall - 0.6:
            raise ValueError("no stock screw fits the encoder cap: change selector.wall or the encoder's sizes")
        self.x_cap_nut = self.x_cap + self.cap_screw - 0.4 - M3_NUT_H / 2
        # the tee rack: a row of holes per line, one above the other
        k = p.rack
        self.rack_y = -(self.yo + k.reach)  # face of its plate that looks at the selector
        self.rack_z = [RACK_EDGE + i * k.level for i in range(c.lines)]
        self.rack_h = self.rack_z[-1] + RACK_EDGE
        self.rack_x = (self.x0 + c.wall / 2, self.x1 - c.wall / 2)  # its screws
        self.rack_screw_y = -self.yo - STRIP / 2
        # foot
        self.foot_y = self.yo + FOOT
        self.foot_x = (self.x0 + 4.0, self.x1 + self.gap / 2)

    # ------------------------------------------------------------------
    # The cam
    # ------------------------------------------------------------------
    def cam_radius(self, deg: float) -> float:
        """How far the cam reaches towards a flat bar, ``deg`` from the middle of its lobe."""
        c = self.p.selector
        a = abs((deg + 180.0) % 360.0 - 180.0) - c.dwell_deg / 2
        if a <= 0:
            return self.R
        if a >= self.flank:
            return self.rb
        return (self.R - c.lobe_r) * math.cos(math.radians(a)) + c.lobe_r

    def cam_slope(self, deg: float) -> float:
        """Change of :meth:`cam_radius` per radian turned (mm); also how far
        off the shaft's axis the cam touches the bar."""
        c = self.p.selector
        d = (deg + 180.0) % 360.0 - 180.0
        a = abs(d) - c.dwell_deg / 2
        if a <= 0 or a >= self.flank:
            return 0.0
        return -math.copysign((self.R - c.lobe_r) * math.sin(math.radians(a)), d)

    def cam_outline(self, step: float = 2.0) -> list[tuple[float, float]]:
        """(y, z) points around the cam, with its lobe pointing up."""
        c = self.p.selector
        half, pts = c.dwell_deg / 2, []
        n = int(round(360.0 / step))
        angles = sorted({-180.0 + 360.0 * i / n for i in range(n)} | {s * a for s in (-1, 1) for a in (half, half + self.flank)})
        for d in angles:
            u = (math.sin(math.radians(d)), math.cos(math.radians(d)))
            a = abs(d) - half
            if a <= 0:
                pts.append((self.R * u[0], self.R * u[1]))
            elif a < self.flank:
                e = math.radians(math.copysign(half, d))
                cy, cz = (self.R - c.lobe_r) * math.sin(e), (self.R - c.lobe_r) * math.cos(e)
                pts.append((cy + c.lobe_r * u[0], cz + c.lobe_r * u[1]))
            else:
                pts.append((self.rb * u[0], self.rb * u[1]))
        return pts

    def lobe_deg(self, n: int) -> float:
        """Shaft angle at which set ``n`` (1 to sets) is open; 0 shuts every set."""
        return n * STEP_DEG

    def bar_lift(self, n: int, shaft_deg: float) -> float:
        """Height of set ``n``'s bar above where it pinches, with the shaft at ``shaft_deg``."""
        return max(self.cam_radius(shaft_deg - self.lobe_deg(n)) - self.rb - self.p.selector.clearance, 0.0)

    def open_set(self, shaft_deg: float) -> int | None:
        """The set that is fully open, 0 if all are fully shut, None in between."""
        lifts = [self.bar_lift(n, shaft_deg) for n in range(1, self.p.selector.sets + 1)]
        up = [n for n, v in enumerate(lifts, start=1) if v > 0]
        if not up:
            return 0
        return up[0] if len(up) == 1 and lifts[up[0] - 1] > self.lift - 1e-9 else None

    # ------------------------------------------------------------------
    # Forces
    # ------------------------------------------------------------------
    def spring_force(self, lift: float = 0.0) -> float:
        """Newtons from all the springs of one bar, lifted this far."""
        k = self.p.spring
        return k.per_bar * k.rate * (k.free - self.installed + lift)

    def torque(self, shaft_deg: float, friction: float | None = None) -> float:
        """N m needed to turn the shaft forwards (towards higher angles) here.

        Each lifted bar pushes back with its springs, off the shaft's axis by
        the cam's slope, and rubs on the cam.  The tubes' own spring, which
        helps at the start of a lift, is left out.  Negative: the bars push
        the shaft on.
        """
        mu = self.p.selector.friction if friction is None else friction
        total = 0.0
        for n in range(1, self.p.selector.sets + 1):
            lift = self.bar_lift(n, shaft_deg)
            if lift <= 0:
                continue
            d = shaft_deg - self.lobe_deg(n)
            force = self.spring_force(lift) * (1 + 0.4 * mu)  # the bar also rubs on its guides
            total += force * (self.cam_slope(d) + mu * self.cam_radius(d))
        return total / 1000.0

    def peak_torque(self, friction: float | None = None) -> float:
        return max(abs(self.torque(d / 4.0, friction)) for d in range(0, 4 * 360))


cached = cached_part(key=lambda g: dataclasses.astuple(g.p))


def _sum(shapes):
    return functools.reduce(lambda a, b: a + b, shapes)


def _hex_x(af: float, x0: float, x1: float):
    """Hexagonal prism along X, with a flat on top and one below."""
    return prism_yz([(v, u) for u, v in hexagon(af)], x0, x1)


def _rev_x(profile_rx: list[tuple[float, float]]):
    """Solid of revolution about X, from a closed (radius, x) profile."""
    return reframe(revolve_rz(profile_rx), (0, 1, 0), (1, 0, 0))


_SEGMENTS = {1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg", 0: "abcdef"}


def digit(n: int, h: float = 6.0) -> list[tuple[float, float, float, float]]:
    """A digit as rectangles (u0, u1, v0, v1) around the origin, u to the right and v up."""
    w, t = h * 0.5, h * 0.16
    seg = {
        "a": (0, w, h - t, h), "g": (0, w, (h - t) / 2, (h + t) / 2), "d": (0, w, 0, t),
        "f": (0, t, h / 2, h), "e": (0, t, 0, h / 2), "b": (w - t, w, h / 2, h), "c": (w - t, w, 0, h / 2),
    }
    return [(u0 - w / 2, u1 - w / 2, v0 - h / 2, v1 - h / 2) for u0, u1, v0, v1 in (seg[s] for s in _SEGMENTS[n])]


def _nut_slot_y(x: float, z: float, y_from: float, y_to: float):
    """Slot for an M3 nut on a vertical screw, pushed in along Y from ``y_from``."""
    w = (M3_NUT_AF + 0.3) / 2
    a, b = sorted((y_from, y_to))
    return box(x - w, x + w, a, b, z - M3_NUT_H / 2 - 0.2, z + M3_NUT_H / 2 + 0.2)


# ----------------------------------------------------------------------
# Base and lid
# ----------------------------------------------------------------------
@cached
def selector_base(g: Geometry):
    p = g.p
    c, m = p.selector, p.motor
    top, zs = g.z_top, g.zs
    body = box(g.x0, g.x_end, -g.yo, g.yo, -c.floor, 0)
    body += box(g.x0, g.x_end, g.yo, g.foot_y, -c.floor, 0)
    # a strip in front of the inlets, with a nut under each end for the tee rack
    body += box(g.x0, g.x1, -g.yo - STRIP, -g.yo, -c.floor, 0)
    for x in g.rack_x:
        body -= cyl_z(M3_R, -c.floor - 1, 1, x=x, y=g.rack_screw_y)
        body -= hex_z(M3_NUT_AF + 0.3, -c.floor - 1, -c.floor + M3_NUT_H + 0.2, x=x, y=g.rack_screw_y)
    for s in (-1, 1):
        y0, y1 = sorted((s * g.yi, s * g.yo))
        body += box(g.x0, g.x1, y0, y1, 0, top)
    body += box(g.x0, g.x0 + c.wall, -g.yi, g.yi, 0, top) + box(g.x1 - c.wall, g.x1, -g.yi, g.yi, 0, top)
    # one bay: ribs between the tubes, which the bar lands on if a tube gives way
    half = g.bay / 2
    ribs = [box(-half, -half + g.rib_w / 2, -g.yi, g.yi, 0, g.gap_stop), box(half - g.rib_w / 2, half, -g.yi, g.yi, 0, g.gap_stop)]
    ribs += [box(x - g.rib_w / 2, x + g.rib_w / 2, -g.yi, g.yi, 0, g.gap_stop) for x in (a + c.pitch / 2 for a in g.tube_dx[:-1])]
    ribs = _sum(ribs)
    windows = _sum([box(x - g.slot_w / 2, x + g.slot_w / 2, -g.yo - 1, g.yo + 1, 0, g.win_h) for x in g.tube_dx])
    # U-shaped cradle that a cam's journal drops into
    cradle = box(-c.partition / 2 - 0.3, c.partition / 2 + 0.01, -g.rj - 0.2, g.rj + 0.2, zs, top + 1) + cyl_x(g.rj + 0.2, -c.partition / 2 - 0.3, c.partition / 2 + 0.01, z=zs)
    for x in g.bay_x:
        body += Pos(x, 0, 0) * ribs
    for x in g.partition_x:
        body += box(x - c.partition / 2, x + c.partition / 2, -g.yi, g.yi, 0, top)
    for x in g.bay_x:
        body -= Pos(x, 0, 0) * windows
    for x in g.partition_x:
        body -= box(x - c.partition / 2 - 1, x + c.partition / 2 + 1, -g.rj - 0.2, g.rj + 0.2, zs, top + 1)
        body -= cyl_x(g.rj + 0.2, x - c.partition / 2 - 1, x + c.partition / 2 + 1, z=zs)
    # the first cam's journal rests in a pocket in the end wall
    body -= Pos(g.x0 + c.wall - c.partition / 2, 0, 0) * cradle
    body -= cyl_x(g.rj + 0.2, g.x0 - 1, g.x1 + 1, z=zs)
    # lid screws: a hole from the top, and a slot for the nut from outside
    for x in g.lid_x:
        for s in (-1, 1):
            body -= cyl_z(M3_R, g.z_nut - 6.0, top + 1, x=x, y=s * g.lid_y)
            body -= _nut_slot_y(x, g.z_nut, s * (g.yo + 1), s * (g.lid_y - M3_NUT_CORNER))
    # encoder cap screws, with their nuts pushed in from the sides
    xn = g.x_cap_nut
    for s in (-1, 1):
        y = s * g.cap_screw_y
        body -= cyl_x(M3_R, g.x0 - 1, g.x_cap + g.cap_screw + 0.3, y=y, z=zs)
        a, b = sorted((s * (g.yo + 1), y - s * M3_NUT_CORNER))
        body -= box(xn - M3_NUT_H / 2 - 0.2, xn + M3_NUT_H / 2 + 0.2, a, b, zs - (M3_NUT_AF + 0.3) / 2, zs + (M3_NUT_AF + 0.3) / 2)
    # the motor's plate
    yp = g.y_plate
    if yp > g.yo:
        body += box(g.x1, g.x_end, -yp, yp, -c.floor, 0)
    body += box(g.x_plate, g.x_end, -yp, yp, 0, g.z_plate)
    for s in (-1, 1):  # gussets, outside the screws
        a, b = sorted((s * (yp - 2.2), s * yp))
        body += prism_xz([(g.x_plate - 12, 0), (g.x_plate, 0), (g.x_plate, 12)], a, b)
    body -= cyl_x(m.pilot_d / 2 + 0.2, g.x_plate - 1, g.x_end + 1, z=zs)
    h = m.holes / 2
    for sy in (-1, 1):
        for sz in (-1, 1):
            body -= cyl_x(M3_R, g.x_plate - 1, g.x_end + 1, y=sy * h, z=zs + sz * h)
        low = zs - h - M3_HEAD_R - 0.6  # room for the heads of the lower screws
        if low < 0:
            body -= box(g.x_plate - M3_HEAD_H - 2.5, g.x_plate + 0.01, sy * h - M3_HEAD_R - 0.6, sy * h + M3_HEAD_R + 0.6, low, 0.01)
    # foot: M5 screws into the extrusion below
    for x in g.foot_x:
        body -= cyl_z(M5_R, -c.floor - 1, 1, x=x, y=(g.yo + g.foot_y) / 2)
    # set numbers on the front wall
    zc = top - 7.0
    for n, x in enumerate(g.bay_x, start=1):
        for u0, u1, v0, v1 in digit(n):
            body -= box(x + u0, x + u1, -g.yo - 1, -g.yo + 0.6, zc + v0, zc + v1)
    return body


@cached
def selector_lid(g: Geometry):
    c, k = g.p.selector, g.p.spring
    top = g.z_top
    lid = box(g.x0, g.x1, -g.yo, g.yo, top, top + g.lid_t)
    # tongues that close the cradles above the journals
    low = g.zs + g.rj + 0.3
    for x in g.partition_x:
        lid += box(x - c.partition / 2 + 0.2, x + c.partition / 2 - 0.2, -g.rj, g.rj, low, top)
    lid += box(g.x0 + c.wall - c.partition, g.x0 + c.wall - 0.2, -g.rj, g.rj, low, top)
    for x in g.bay_x:
        for dx in g.spring_dx:
            lid -= cyl_z(k.od / 2 + 0.3, top - 1, g.z_seat, x=x + dx)
    for x in g.lid_x:
        for s in (-1, 1):
            lid -= cyl_z(M3_R, top - 1, top + g.lid_t + 1, x=x, y=s * g.lid_y)
    return lid


# ----------------------------------------------------------------------
# Bar and cam
# ----------------------------------------------------------------------
def bar_outline(g: Geometry) -> list[tuple[float, float]]:
    """(y, z) around the bar, z measured up from its pinching edge."""
    k = g.p.spring
    d, top = g.bar_d / 2, g.bar_top
    ci, co = k.od / 2 + 0.4, k.od / 2 + 2.0
    r = EDGE_R
    arc = [(r * math.cos(math.radians(a)), r + r * math.sin(math.radians(a))) for a in range(210, 331, 15)]
    yn = arc[-1][0] + (NOSE_H - arc[-1][1]) * math.tan(math.radians(30))
    return (
        [(-d, NOSE_H), (-yn, NOSE_H)] + arc + [(yn, NOSE_H), (d, NOSE_H), (d, top)]
        + [(co, top), (co, top + CHANNEL), (ci, top + CHANNEL), (ci, top), (-ci, top), (-ci, top + CHANNEL), (-co, top + CHANNEL), (-co, top), (-d, top)]
    )


@cached
def pinch_bar(g: Geometry):
    """One bar, where it pinches, in a bay centred on x = 0."""
    w, f, r, cut = g.win_w / 2, g.bar_floor, g.bar_roof, 1.5
    bar = prism_yz(bar_outline(g), -g.bar_w / 2, g.bar_w / 2)
    window = [(-w + cut, f), (w - cut, f), (w, f + cut), (w, r - cut), (w - cut, r), (-w + cut, r), (-w, r - cut), (-w, f + cut)]
    bar -= prism_yz(window, -g.bar_w / 2 - 1, g.bar_w / 2 + 1)
    return Pos(0, 0, g.gap_shut) * bar


@cached
def cam(g: Geometry):
    """One cam on the shaft's axis, lobe up, for a bay centred on x = 0.

    Its journal reaches into the wall on the -X side.
    """
    c = g.p.selector
    half = g.bay / 2
    part = prism_yz(g.cam_outline(), -half + 0.3, half - 0.3)
    part += cyl_x(g.rj, -half - c.partition + 0.3, -half + 0.3)
    # a groove on the journal, on the lobe's side, to set the cam by when the shaft goes in
    part -= box(-half - c.partition, -half + 0.3, -0.8, 0.8, g.rj - 0.7, g.rj + 1)
    return part - _hex_x(g.af_slide, -half - c.partition, half)


# ----------------------------------------------------------------------
# Ends of the shaft
# ----------------------------------------------------------------------
@cached
def end_bush(g: Geometry):
    """On the shaft's axis: turns in the end wall, and holds the magnet."""
    c, e = g.p.selector, g.p.encoder
    xa = g.x0 + c.wall - c.partition - 0.3  # inner end
    xc = g.x0 - 1.0  # where it narrows
    xb = xc - (g.rj - g.r_boss)
    part = _rev_x([(0, xa), (g.rj, xa), (g.rj, xc), (g.r_boss, xb), (g.r_boss, g.x_magnet), (0, g.x_magnet)])
    part -= _hex_x(g.af_tight, g.x_socket, xa + 1)
    return part - cyl_x(e.magnet_d / 2 + 0.05, g.x_magnet - 1, g.x_magnet + e.magnet_t + 0.1)


def coupler_span(g: Geometry) -> tuple[float, float, float, float]:
    """x of the coupler's nose, of the start and end of its body, and of its screw."""
    return g.x1 - g.p.selector.wall + 0.3, g.x1 + 0.5, g.x_plate - 0.5, g.x_plate - 6.0


@cached
def coupler(g: Geometry):
    """On the shaft's axis, with the shaft at 0 degrees: "0" is on top.

    The motor's shaft goes in from +X, with its flat down and a screw on it.
    """
    c, m = g.p.selector, g.p.motor
    xn, xa, xb, xscrew = coupler_span(g)
    part = cyl_x(g.rj, xn, xa + 0.01) + _hex_x(COUPLER_AF, xa, xb)
    part -= _hex_x(g.af_tight, xn - 1, g.x1 + 1.0)
    # the motor's shaft: round, with a flat below
    r = m.shaft_d / 2 + 0.12
    zf = -(m.shaft_d / 2 - m.flat) - 0.12
    a0 = math.degrees(math.asin(max(zf / r, -1.0)))
    bore = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in [a0 + (180 - 2 * a0) * i / 40 for i in range(41)]]
    part -= prism_yz(bore, g.x1 + 3.0, xb + 1)
    # its screw comes up from below, through a nut pushed in from the motor's end
    near = m.shaft_d / 2 + 1.9
    part -= cyl_z(M3_R - 0.05, -COUPLER_AF / 2 - 1, zf + 0.5, x=xscrew)
    w = (M3_NUT_AF + 0.3) / 2
    part -= box(xscrew - M3_NUT_CORNER, xb + 1, -w, w, -near - M3_NUT_H - 0.4, -near)
    # the set that is open, on whichever face is up
    xd = xa + 5.0
    for n in range(POSITIONS):
        cut = _sum([box(xd + u0, xd + u1, v0, v1, COUPLER_AF / 2 - 0.6, COUPLER_AF / 2 + 1) for u0, u1, v0, v1 in digit(n)])
        part -= Rot(-n * STEP_DEG, 0, 0) * cut
    return part


@cached
def encoder_cap(g: Geometry):
    c, e = g.p.selector, g.p.encoder
    zs = g.zs
    cap = box(g.x_cap, g.x0, -g.cap_y, g.cap_y, zs - g.cap_z, zs + g.cap_z)
    r0, r1 = g.rj + 0.3, g.r_boss + 0.5
    xc = g.x0 - 1.0
    hole = _rev_x([(0, g.x0 + 1), (r0, g.x0 + 1), (r0, xc), (r1, xc - (r0 - r1)), (r1, g.x_cap - 1), (0, g.x_cap - 1)])
    cap -= Pos(0, 0, zs) * hole
    b = e.board / 2 + 0.2
    cap -= box(g.x_cap - 1, g.x_board, -b, b, zs - b, zs + b)
    for s in (-1, 1):
        cap -= cyl_x(M3_R, g.x_cap - 1, g.x0 + 1, y=s * g.cap_screw_y, z=zs)
    return cap


@cached
def zero_key(g: Geometry):
    """Slides in from the front, around the coupler; it only fits at a position."""
    zs, af = g.zs, COUPLER_AF
    xa = coupler_span(g)[1] + 11.0
    y0, y1, y2 = -af / math.sqrt(3) - 7.5, -af / math.sqrt(3) - 1.5, af / 2
    top = zs + af / 2 + 0.1 + 5.0
    outline = [(y0, 0), (y2, 0), (y2, zs - af / 2 - 0.1), (y1, zs - af / 2 - 0.1), (y1, zs + af / 2 + 0.1), (y2, zs + af / 2 + 0.1), (y2, top), (y0, top)]
    return prism_yz(outline, xa, xa + KEY_T)


@cached
def tee_rack(g: Geometry):
    c, t = g.p.selector, g.p.tube
    y = g.rack_y
    part = box(g.x0, g.x1, y - RACK_T, y, 0, g.rack_h)
    for a, b in ((g.x0, g.x0 + c.wall), (g.x1 - c.wall, g.x1)):  # arms that reach the strip, clear of the tubes
        part += box(a, b, y, -g.yo - 0.3, 0, RACK_FOOT)
        part += prism_yz([(y, RACK_FOOT), (y, min(g.rack_h, 25.0)), (y + 14.0, RACK_FOOT)], a, b)
    for x in g.rack_x:
        part -= cyl_z(M3_R, -1, RACK_FOOT + 1, x=x, y=g.rack_screw_y)
    for i, z in enumerate(g.rack_z):
        for x in g.bay_x:
            part -= cyl_y(t.od / 2 + 0.2, y - RACK_T - 1, y + 1, x=x + g.tube_dx[i], z=z)
        # the line's number, next to its first hole
        xd = g.bay_x[0] + g.tube_dx[i] - 5.0
        for u0, u1, v0, v1 in digit(i + 1, 4.5):
            part -= box(xd + u0, xd + u1, y - RACK_T - 1, y - RACK_T + 0.4, z + v0, z + v1)
    return part


# Which way is up on the printer, for the pose the parts are modelled in.
PRINT_UP = {
    "selector_base": (0, 0, 1),
    "selector_lid": (0, 0, -1),
    "pinch_bar": (1, 0, 0),
    "cam": (-1, 0, 0),
    "end_bush": (-1, 0, 0),
    "coupler": (-1, 0, 0),
    "encoder_cap": (-1, 0, 0),
    "zero_key": (1, 0, 0),
    "tee_rack": (0, 1, 0),
}
PART_NAMES = tuple(PRINT_UP)
_BUILD = {
    "selector_base": selector_base, "selector_lid": selector_lid, "pinch_bar": pinch_bar, "cam": cam,
    "end_bush": end_bush, "coupler": coupler, "encoder_cap": encoder_cap, "zero_key": zero_key,
    "tee_rack": tee_rack,
}


def count(g: Geometry, name: str) -> int:
    """How many of a part one selector needs."""
    return g.p.selector.sets if name in ("pinch_bar", "cam") else 1


def part(g: Geometry, name: str):
    return _BUILD[name](g)
