"""The magazine: every cassette of up to five sets around one carrier tube, on
a frame that is loaded on the bench and carried to the rig.

Each cassette faces outwards, so that every vial and label can be reached with
the others in place.  The 6-vial cassettes fill the front, the 5-vial ones the
back, and what does not fit there goes on the left end.  The right end stays
open: the carrier tube leaves there.  Both selectors sit on top, with the two
docks that join the magazine to the valves.

Past the open end the carrier tube goes on to the fly, and ends in a printed
guide that bends it upwards (:class:`Outlet`).  That guide is not on the frame:
a post of the rig holds it, so that it can be lined up with the fly.

The frame is 20 mm aluminum extrusion.  :mod:`dock.frame` has the printed
parts that go on it, and :func:`Layout.bars` the pieces to cut.

Coordinates: X along the carrier tube (air flows to +X), Y to the back, Z up
from the bottom of the lowest cassettes.
"""

from __future__ import annotations

import dataclasses
import itertools
import math
from dataclasses import dataclass

from build123d import Location

from . import reference as ref
from . import selector as S
from .params import Params

# The cassette, from its model (reference.py): width, and how far it reaches
# from the middle of its block to the front, back, bottom and top.
WIDTH = 178.4
FRONT = -(ref.VIAL_Y - 15.7)
BACK = ref.EXTRUSION_Y + 10.0
BELOW = -(ref.Z0 + 12.7)
ABOVE = 25.87
HEIGHT = BELOW + ABOVE
DEPTH = FRONT + BACK
CORE = WIDTH / 2 + 2.0  # from the carrier tube to the backs of the front and back cassettes
RAIL = 20.0  # the extrusion
TUBE_BORE, TUBE_OD = 6.35, 9.525  # the PTFE carrier tube
CLAMP = (32.0, 21.0, 8.6)  # the needle clamp: along the tube, along the needles, thick
CLAMP_UNDER = 4.0  # from the needles to the underside of their clamp
ENDS = 20.0  # of an outlet tube, pushed onto its needles

# How a cassette hangs (frame.py): from the back of its post to the frame's post.
HANG_PLATE, DOVETAIL, CRADLE_FLOOR, HANG_FIT = 5.0, 7.0, 6.0, 0.3
STANDOFF = HANG_PLATE + DOVETAIL + HANG_FIT + CRADLE_FLOOR
HANG_LEN = 40.0  # a cassette is lifted this far to take it off
TAB = 22.0  # of a cradle, above the cassette's post: its screw and the set's number

FLOOR = 2.0  # between the lowest cassettes and the base
UP = FLOOR + RAIL  # from the table to the bottom of the lowest cassettes, where z is 0
BED_T = 6.0  # the plate under the carrier tube
RAIL_Y = 90.0  # of the selectors' rails, from the middle
RAIL_LEN = 300.0
STUB = 110.0  # the short posts that carry the docks
KG_PER_M = 0.5  # of 20 mm extrusion
KG_CASSETTE = 0.55  # a loaded cassette (a guess)
KG_SELECTOR = 0.7  # with its motor
BAR_ROOT = 6.0  # of a filter bar, in front of its springs (tops.py)
GUIDE_IN, GUIDE_OUT = 40.0, 10.0  # of the outlet guide: straight before the bend, and straight again after it
GUIDE_WALL = 3.5  # its plastic around the tube


def _moved(at: Location, point) -> tuple[float, float, float]:
    v = (at * Location(tuple(point))).position
    return (v.X, v.Y, v.Z)


@dataclass
class Place:
    """Where one cassette goes."""

    set: int
    lines: int  # 6 or 5 vials
    face: str  # "front", "back" or "left"
    level: int
    at: Location  # of the cassette's own coordinates (see reference.py)
    row: tuple[float, int] = (0.0, 0)  # x of its row of needles, and the side of the tube (-1 front, 1 back)

    def outlets(self) -> list[tuple[float, float, float]]:
        """Where each vial's outlet tube starts."""
        z = ref.Z0 + 14.2 + 72.0
        return [_moved(self.at, (x + ref.OUT_X, ref.VIAL_Y, z)) for x in ref.vial_x()[: self.lines]]

    def inlets(self, rim_h: float) -> list[tuple[float, float, float]]:
        """The top of each vial's filter, where its air comes in."""
        z = ref.Z0 + 14.2 + rim_h
        return [_moved(self.at, (x + ref.IN_X, ref.VIAL_Y, z)) for x in ref.vial_x()[: self.lines]]


@dataclass
class Outlet:
    """The carrier tube's way from the bed to the fly: (x, z) in the plane y = 0.

    It leaves the bed level, is free up to the guide, where it is level again
    (higher or lower than in the bed, as the fly's height asks), and the guide
    bends it up by ``angle``.  The last ``nose`` of it sticks out of the guide.
    This is the guide as drawn; on the rig it is moved and tilted until the
    tube points at the fly, and the free stretch gives way.
    """

    leave: tuple[float, float]  # the end of the bed
    entry: tuple[float, float]  # into the guide
    bend: tuple[float, float]  # where the bend starts
    straight: tuple[float, float]  # where it ends
    mouth: tuple[float, float]  # out of the guide
    tip: tuple[float, float]  # the tube's end
    fly: tuple[float, float]
    angle: float  # radians
    bend_r: float

    @property
    def span(self) -> float:
        """Of the free stretch, along the carrier tube."""
        return self.entry[0] - self.leave[0]

    @property
    def drop(self) -> float:
        """How much lower the tube is in the guide than in the bed (negative: higher)."""
        return self.leave[1] - self.entry[1]

    @property
    def span_r(self) -> float:
        """Tightest radius of the free stretch, held level at both ends (a beam's S)."""
        return math.inf if abs(self.drop) < 1e-9 else self.span**2 / (6 * abs(self.drop))

    @property
    def length(self) -> float:
        """Tube from the end of the bed to its own end."""
        free = self.span * (1 + 0.6 * (self.drop / self.span) ** 2) if self.span > 0 else 0.0
        return free + (self.bend[0] - self.entry[0]) + self.bend_r * self.angle + math.dist(self.straight, self.tip)

    @property
    def lip(self) -> float:
        """How far the highest point of the tube's end is below the fly."""
        return self.fly[1] - self.tip[1] - TUBE_OD / 2 * math.cos(self.angle)


@dataclass
class Bar:
    """One piece of extrusion: its name, direction ("x", "y" or "z") and the box it fills."""

    name: str
    axis: str
    box: tuple[float, float, float, float, float, float]

    @property
    def length(self) -> float:
        i = "xyz".index(self.axis)
        return self.box[2 * i + 1] - self.box[2 * i]


class Layout:
    """Places, frame, rows on the carrier tube, tube lengths and delays."""

    def __init__(self, p: Params):
        self.p = p
        z, sets = p.magazine, p.selector.sets
        self.pitch = HEIGHT + z.head  # from one level to the next
        self.height = z.levels * self.pitch
        self.col = (WIDTH + z.gap) / 2  # of a column of cassettes, and of the posts they hang on
        walls = [(level, col) for level in range(z.levels) for col in (0, 1)]
        ends = z.levels // 2  # both cassettes of a set, one above the other, on the left end
        if sets > len(walls) + ends:
            raise ValueError(f"{sets} sets do not fit on {z.levels} level(s): there is room for {len(walls) + ends}")
        self.x_end = -(self.col + RAIL / 2 + STANDOFF + BACK)  # of the cassettes on the end
        self.places: list[Place] = []
        for s in range(1, sets + 1):
            if s <= len(walls):
                level, col = walls[s - 1]
                x = (2 * col - 1) * self.col
                self.places.append(Place(s, 6, "front", level, Location((x, -CORE - BACK, self._z(level)))))
                self.places.append(Place(s, 5, "back", level, Location((x, CORE + BACK, self._z(level)), (0, 0, 180))))
            else:
                first = 2 * (s - len(walls) - 1)
                for lines, level in zip((6, 5), (first, first + 1)):
                    self.places.append(Place(s, lines, "left", level, Location((self.x_end, 0, self._z(level)), (0, 0, -90))))
        self.used_faces = {pl.face for pl in self.places}
        # the frame's posts: one behind each column of cassettes, and one behind those on the end
        self.post_y = CORE - STANDOFF - RAIL / 2
        self.post_top = math.ceil((self.height + FLOOR) / 10.0) * 10.0 - FLOOR
        self.top = self.post_top + 2 * RAIL  # of the rails the selectors stand on
        # level with the middle of all the vials' outlets, which keeps the longest tube short
        heights = [o[2] for pl in self.places for o in pl.outlets()]
        self.tube_z = (min(heights) + max(heights)) / 2
        self.spine_top = self.tube_z - CLAMP_UNDER - BED_T
        # rows of needles: both cassettes of a set at one place along the tube,
        # in the order that keeps the longest outlet tube shortest.  The tube
        # starts next to the post on the end, after an elbow.
        self.tube_start = -self.col + RAIL / 2 + z.elbow
        first = self.tube_start + self.bed_end + z.row_pitch / 2

        def rows(order):
            self.row_x = {s: first + i * z.row_pitch for i, s in enumerate(order)}
            for pl in self.places:
                side = {"front": -1, "back": 1}.get(pl.face, -1 if pl.lines == 6 else 1)
                pl.row = (self.row_x[pl.set] + (z.needle_pitch / 4) * side, side)
            lengths = self.tube_lengths().values()
            return max(lengths), sum(lengths)

        rows(min(itertools.permutations(range(1, sets + 1)), key=rows))
        self.bed_x = (self.tube_start, first + (sets - 1) * z.row_pitch + z.row_pitch / 2 + self.bed_end)
        self.tube_x = self.tube_start, self.bed_x[1]  # where carrier air enters, and where the tube leaves the bed
        self.outlet = self._outlet()

    bed_end = 12.0  # the blocks at both ends of the bed, which clamp the tube

    def _z(self, level: int) -> float:
        return level * self.pitch + BELOW

    def _outlet(self) -> Outlet:
        """Worked back from the fly: the tube's end, the bend, and the level stretch before it."""
        u = self.p.outlet
        a, r = math.radians(u.angle), u.bend_r
        c, s = math.cos(a), math.sin(a)
        back = lambda p, d: (p[0] - d * c, p[1] - d * s)  # noqa: E731
        fly = (self.col + WIDTH / 2 + u.reach, u.fly_h - UP)
        tip = back(fly, u.gap)
        mouth = back(tip, u.nose)
        straight = back(mouth, GUIDE_OUT)
        bend = (straight[0] - r * s, straight[1] - r * (1 - c))
        return Outlet((self.bed_x[1], self.tube_z), (bend[0] - GUIDE_IN, bend[1]), bend, straight, mouth, tip, fly, a, r)

    def under_ring(self) -> tuple[float, float]:
        """Room under the stage's ring for the tube and for its guide, in mm.

        The fly hangs over a hole in the ring, and the tube comes up through
        the hole.  The first number is from the ring's underside down to the
        tube's top, at the edge of the hole.  The second is the same for the
        guide, wherever it is under the ring (negative: they collide).
        """
        o, u = self.outlet, self.p.outlet
        c, s = math.cos(o.angle), math.sin(o.angle)

        def depth(radius: float, half: float) -> float:
            # of the top of a bar ``half`` thick around the tube's last stretch, below the fly, this far from it
            along = (radius - half * s) / c
            return along * s - half * c

        half = TUBE_OD / 2 + GUIDE_WALL
        mouth = (u.gap + u.nose) * c + half * s  # where the guide's top starts, from the fly
        boss = o.fly[1] - (o.entry[1] + TUBE_OD / 2 + 8.0)  # the block the tube enters by (frame.GUIDE_BOSS)
        guide = min(depth(max(u.ring_edge, mouth), half), boss)
        return depth(u.ring_edge, TUBE_OD / 2) - u.ring_below, guide - u.ring_below

    def outlet_range(self) -> tuple[float, float]:
        """Lowest and highest fly, above the table, that the tube reaches with this angle,
        gap and distance: beyond them its free stretch would bend more tightly than ``bend_r``."""
        o = self.outlet
        give = o.span**2 / (6 * o.bend_r) if o.span > 0 else 0.0
        mid = o.fly[1] + o.drop + UP  # the fly's height with the tube as high in the guide as in the bed
        return mid - give, mid + give

    # ------------------------------------------------------------------
    # The frame
    # ------------------------------------------------------------------
    def posts(self) -> list[tuple[float, float]]:
        """(x, y) of each post."""
        out = [(sx * self.col, sy * self.post_y) for sx in (-1, 1) for sy in (-1, 1)]
        return out + ([(-self.col, 0.0)] if "left" in self.used_faces else [])

    def bars(self) -> list[Bar]:
        """Every piece of extrusion in the frame."""
        h, c, py = RAIL / 2, self.col, self.post_y
        base_y = CORE + DEPTH
        out = []
        for name, x in (("left", -c), ("right", c)):
            out.append(Bar(f"base_{name}", "y", (x - h, x + h, -base_y, base_y, -FLOOR - RAIL, -FLOOR)))
            out.append(Bar(f"top_{name}", "y", (x - h, x + h, -RAIL_Y - h, RAIL_Y + h, self.post_top, self.post_top + RAIL)))
        for name, y in (("front", -py + RAIL), ("back", py - RAIL)):
            out.append(Bar(f"base_tie_{name}", "x", (-c + h, c - h, y - h, y + h, -FLOOR - RAIL, -FLOOR)))
        for i, (x, y) in enumerate(self.posts()):
            name = "end" if y == 0 else f"{'left' if x < 0 else 'right'}_{'front' if y < 0 else 'back'}"
            out.append(Bar(f"post_{name}", "z", (x - h, x + h, y - h, y + h, -FLOOR, self.post_top)))
        for name, y in (("front", -RAIL_Y), ("middle", 0.0), ("back", RAIL_Y)):
            out.append(Bar(f"rail_{name}", "x", (-RAIL_LEN / 2, RAIL_LEN / 2, y - h, y + h, self.top - RAIL, self.top)))
        # under the carrier tube: a bar from the post on the end (or a second
        # cross bar), lying on a cross bar between the right posts
        zs = self.spine_top
        x0 = -c + h if "left" in self.used_faces else -c - h
        out.append(Bar("spine", "x", (x0, max(self.bed_x[1], c + h), -h, h, zs - RAIL, zs)))
        out.append(Bar("cross_right", "y", (c - h, c + h, -py + h, py - h, zs - 2 * RAIL, zs - RAIL)))
        if "left" not in self.used_faces:
            out.append(Bar("cross_left", "y", (-c - h, -c + h, -py + h, py - h, zs - 2 * RAIL, zs - RAIL)))
        for name, s in (("left", -1), ("right", 1)):
            x = s * (RAIL_LEN / 2 - h)
            out.append(Bar(f"dock_stub_{name}", "z", (x - h, x + h, -h, h, self.top, self.top + STUB)))
        return out

    def cut_list(self) -> list[tuple[int, int]]:
        """(length in mm, how many) of the extrusion to cut, longest first."""
        count: dict[int, int] = {}
        for b in self.bars():
            n = math.ceil(b.length - 1e-6)
            count[n] = count.get(n, 0) + 1
        return sorted(count.items(), reverse=True)

    def joints(self) -> int:
        """Places where one bar lies against another."""
        bars, n = self.bars(), 0
        for i, a in enumerate(bars):
            for b in bars[i + 1 :]:
                shared = [min(a.box[2 * k + 1], b.box[2 * k + 1]) - max(a.box[2 * k], b.box[2 * k]) for k in range(3)]
                if sorted(abs(v) < 0.01 for v in shared) == [False, False, True] and min(v for v in shared if abs(v) >= 0.01) > 1.0:
                    n += 1
        return n

    def bar_overlaps(self) -> list[tuple[str, str]]:
        """Pairs of bars that would share space."""
        bars, found = self.bars(), []
        for i, a in enumerate(bars):
            found += [(a.name, b.name) for b in bars[i + 1 :] if all(a.box[2 * k] < b.box[2 * k + 1] - 0.01 and b.box[2 * k] < a.box[2 * k + 1] - 0.01 for k in range(3))]
        return found

    def mass(self) -> float:
        """Roughly, in kg, loaded."""
        metal = sum(b.length for b in self.bars()) / 1000.0 * KG_PER_M
        return metal + len(self.places) * KG_CASSETTE + 2 * KG_SELECTOR + 1.0

    # ------------------------------------------------------------------
    # Tubes
    # ------------------------------------------------------------------
    def needles(self, pl: Place) -> list[tuple[float, float, float]]:
        """Where each of a cassette's outlet needles enters the carrier tube."""
        x0, side = pl.row
        d = self.p.magazine.needle_pitch
        return [(x0 + (i - (pl.lines - 1) / 2) * d, side * TUBE_OD / 2, self.tube_z) for i in range(pl.lines)]

    def tube_lengths(self) -> dict[tuple[int, int], float]:
        """Shortest outlet tube that reaches, for every (set, lines) cassette."""
        out = {}
        for pl in self.places:
            reach = max(math.dist(a, (b[0], b[1] + pl.row[1] * CLAMP[1], b[2])) for a, b in zip(pl.outlets(), self.needles(pl)))
            out[(pl.set, pl.lines)] = reach * self.p.magazine.slack + ENDS
        return out

    @property
    def outlet_length(self) -> float:
        """One length for every outlet tube, rounded up to 10 mm."""
        return math.ceil(max(self.tube_lengths().values()) / 10.0) * 10.0

    @property
    def outlet_ms(self) -> float:
        """Time for odor to pass an outlet tube."""
        r = self.p.restrictor
        return math.pi / 4 * self.p.magazine.outlet_bore**2 * self.outlet_length / 1000.0 / (r.slot_flow / 60.0) * 1000.0

    def supply_lengths(self) -> dict[tuple[int, int], float]:
        """Shortest tube from a selector to a cassette's filters, for every (set, lines) cassette.

        It runs along the frame rather than straight, so the three distances are added.
        """
        out = {}
        for pl in self.places:
            at, sg = self.selector_at(pl.lines)
            x = sg.bay_x[pl.set - 1]
            reach = 0.0
            for dx, b in zip(sg.tube_dx, pl.inlets(self.p.tops.rim_h)):
                a = _moved(at, (x + dx, sg.yo, 0.0))
                reach = max(reach, sum(abs(u - v) for u, v in zip(a, b)))
            out[(pl.set, pl.lines)] = reach * self.p.magazine.slack
        return out

    @property
    def supply_length(self) -> float:
        """One length for every tube from a selector to a filter, rounded up to 10 mm."""
        return math.ceil(max(self.supply_lengths().values()) / 10.0) * 10.0

    @property
    def carrier_speed(self) -> float:
        """mm/s in the carrier tube, downstream of an open vial."""
        return self.p.restrictor.total_flow / 60.0 * 1000.0 / (math.pi / 4 * TUBE_BORE**2)

    @property
    def tube_length(self) -> float:
        """The carrier tube, from where its air comes in to its end at the fly."""
        return self.tube_x[1] - self.tube_x[0] + self.outlet.length

    def carrier_ms(self, s: int) -> float:
        """Time from a set's row of needles to the end of the tube, at the fly."""
        return (self.tube_x[1] - self.row_x[s] + self.outlet.length) / self.carrier_speed * 1000.0

    # ------------------------------------------------------------------
    # Sizes
    # ------------------------------------------------------------------
    def size(self, bars: bool = True) -> tuple[float, float, float]:
        """Width, depth and height of the frame with its cassettes, with or
        without the filter bars that reach in front of them.  The height is
        from the floor to the rails the selectors stand on."""
        extra = max(self.p.tops.tongue + BAR_ROOT - ref.VIAL_Y - FRONT, 0.0) if bars else 0.0
        x0 = self.x_end - FRONT - extra if "left" in self.used_faces else -self.col - WIDTH / 2
        x1 = max(self.col + WIDTH / 2, RAIL_LEN / 2)
        return x1 - x0, 2 * (CORE + DEPTH + extra), self.top + FLOOR + RAIL

    def footprint(self) -> tuple[float, float, float, float]:
        """x0, x1, y0, y1 of everything on the frame, seen from above: the
        cassettes with their filter bars, and on top the two docks, whose
        levers reach past both ends when shut."""
        long, wide, _ = self.size()
        x1 = max(self.col + WIDTH / 2, RAIL_LEN / 2)
        lever = RAIL_LEN / 2 - RAIL / 2 + ref.EXTRUSION_Y + 0.825 * self.p.lever.handle_radius + 11.0  # a dock's place, and its lever
        return min(x1 - long, -lever), max(x1, lever), -wide / 2, wide / 2

    @property
    def overall_height(self) -> float:
        """From the floor to the top of the docks, where the tubes from the valves arrive."""
        return self.top + FLOOR + RAIL + STUB + 40.0

    def boxes(self) -> list[tuple[str, tuple[float, ...]]]:
        """(name, (x0, x1, y0, y1, z0, z1)) of the room each cassette takes up."""
        out = []
        for pl in self.places:
            corners = [_moved(pl.at, (sx * WIDTH / 2, y, z)) for sx in (-1, 1) for y in (-FRONT, BACK) for z in (-BELOW, ABOVE)]
            lo, hi = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]
            out.append((f"set {pl.set}, {pl.lines} vials", (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])))
        return out

    def overlaps(self) -> list[tuple[str, str]]:
        """Pairs of cassettes, or a cassette and a bar of the frame, that would share space."""
        found, bs = [], self.boxes()
        hit = lambda p, q: all(p[2 * k] < q[2 * k + 1] - 0.5 and q[2 * k] < p[2 * k + 1] - 0.5 for k in range(3))  # noqa: E731
        for i, (a, p) in enumerate(bs):
            found += [(a, b) for b, q in bs[i + 1 :] if hit(p, q)]
            found += [(a, bar.name) for bar in self.bars() if hit(p, bar.box)]
        return found

    def selector_at(self, lines: int) -> tuple[Location, S.Geometry]:
        """Where the selector for the 6- or 5-vial cassettes sits, on the top rail of its side."""
        sg = S.Geometry(dataclasses.replace(self.p, selector=dataclasses.replace(self.p.selector, lines=lines)))
        y_foot = (sg.yo + sg.foot_y) / 2
        z = self.top + self.p.selector.floor
        x = -(sg.x0 + sg.x_end) / 2
        if lines == 6:  # at the front, turned so that its foot is at the front and its motor at the left
            return Location((-x, -RAIL_Y + y_foot, z), (0, 0, 180)), sg
        return Location((x, RAIL_Y - y_foot, z)), sg

    def dock_at(self, lines: int) -> Location:
        """Where the lower half of the dock for the 6- or 5-vial lines sits, on its short post."""
        s = -1 if lines == 6 else 1
        x = s * (RAIL_LEN / 2 - RAIL / 2 + ref.EXTRUSION_Y)
        return Location((x, 0, self.top + STUB - ABOVE), (0, 0, s * 90))
