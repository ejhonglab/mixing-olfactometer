"""A layout sketch: every cassette of up to five sets around one carrier tube,
as a "magazine" that is loaded on the bench and carried to the rig.

It is a study of space and tube lengths, not something to build from: the
frame is only drawn, and how a cassette hangs on it is left open.

Each cassette faces outwards, so that every vial, lever and label can be
reached with the others in place.  The 6-vial cassettes fill the front, the
5-vial ones the back, and what does not fit there goes on the left end.  The
right end stays open: the carrier tube leaves there, and the rows of outlet
needles are reached through it.  Both selectors sit on top.

Coordinates: X along the carrier tube (air flows to +X), Y to the back, Z up
from the bottom of the lowest cassettes.
"""

from __future__ import annotations

import dataclasses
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
LEVER = 42.0  # how far the dock's handle reaches in front of a cassette
CORE = WIDTH / 2 + 2.0  # from the carrier tube to the backs of the front and back cassettes
RAIL = 20.0
TUBE_BORE, TUBE_OD = 6.35, 9.525  # the PTFE carrier tube
CLAMP = (32.0, 21.0, 6.0)  # the needle clamp: along the tube, along the needles, thick
ENDS = 20.0  # of an outlet tube, pushed onto its needles


def _moved(at: Location, point) -> tuple[float, float, float]:
    v = (at * Location(tuple(point))).position
    return (v.X, v.Y, v.Z)


@dataclass
class Place:
    """Where one cassette goes."""

    set: int
    lines: int  # 6 or 5 vials
    face: str  # "front", "back", "left" or "right"
    level: int
    at: Location  # of the cassette's own coordinates (see reference.py)
    row: tuple[float, int] = (0.0, 0)  # x of its row of needles, and the side of the tube (-1 front, 1 back)

    def outlets(self) -> list[tuple[float, float, float]]:
        """Where each vial's outlet tube starts."""
        z = ref.Z0 + 14.2 + 72.0
        return [_moved(self.at, (x + ref.OUT_X, ref.VIAL_Y, z)) for x in ref.vial_x()[: self.lines]]


class Layout:
    """Places, rows on the carrier tube, tube lengths and delays."""

    def __init__(self, p: Params):
        self.p = p
        z, sets = p.magazine, p.selector.sets
        self.pitch = HEIGHT + z.head  # from one level to the next
        self.height = z.levels * self.pitch
        walls = [(level, col) for level in range(z.levels) for col in (0, 1)]
        ends = [(face, level) for face in ("left", "right") for level in range(z.levels)]
        if sets > len(walls) + len(ends) // 2:
            raise ValueError(f"{sets} sets do not fit on {z.levels} level(s): there is room for {len(walls) + len(ends) // 2}")
        self.places: list[Place] = []
        for s in range(1, sets + 1):
            if s <= len(walls):
                level, col = walls[s - 1]
                x = (col - 0.5) * WIDTH
                self.places.append(Place(s, 6, "front", level, Location((x, -CORE - BACK, self._z(level)))))
                self.places.append(Place(s, 5, "back", level, Location((x, CORE + BACK, self._z(level)), (0, 0, 180))))
            else:
                for lines, (face, level) in zip((6, 5), ends[2 * (s - len(walls) - 1) :]):
                    side = -1 if face == "left" else 1
                    self.places.append(Place(s, lines, face, level, Location((side * (WIDTH - FRONT), 0, self._z(level)), (0, 0, side * 90))))
        # rows of needles: both cassettes of a set at one place along the tube,
        # and the sets in the order they stand along it, to keep tubes short
        def mean_x(s):
            pts = [o for pl in self.places if pl.set == s for o in pl.outlets()]
            return sum(o[0] for o in pts) / len(pts)

        order = sorted(range(1, sets + 1), key=mean_x)
        self.row_x = {s: (i - (sets - 1) / 2) * z.row_pitch for i, s in enumerate(order)}
        for pl in self.places:
            side = {"front": -1, "back": 1}.get(pl.face, -1 if pl.lines == 6 else 1)
            pl.row = (self.row_x[pl.set] + (z.needle_pitch / 4) * side, side)
        # level with the middle of all the vials' outlets, which keeps the longest tube short
        heights = [o[2] for pl in self.places for o in pl.outlets()]
        self.tube_z = (min(heights) + max(heights)) / 2
        self.tube_x = (-WIDTH / 2, WIDTH + 30.0)  # where carrier air enters, and where the tube leaves
        self.used_faces = {pl.face for pl in self.places}

    def _z(self, level: int) -> float:
        return level * self.pitch + BELOW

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

    @property
    def carrier_speed(self) -> float:
        """mm/s in the carrier tube, downstream of an open vial."""
        return self.p.restrictor.total_flow / 60.0 * 1000.0 / (math.pi / 4 * TUBE_BORE**2)

    def carrier_ms(self, s: int) -> float:
        """Time from a set's row of needles to where the tube leaves the magazine."""
        return (self.tube_x[1] - self.row_x[s]) / self.carrier_speed * 1000.0

    def size(self, levers: bool = True) -> tuple[float, float, float]:
        """Width, depth and height of everything, with or without the docks' levers."""
        extra = LEVER if levers else 0.0
        x0 = -WIDTH - (extra if "left" in self.used_faces else 0.0)
        x1 = WIDTH + (extra if "right" in self.used_faces else 0.0)
        return x1 - x0, 2 * (CORE + DEPTH + extra), self.height

    def assumed(self) -> tuple[float, float, float]:
        """The space swapping.md assumes: twice a cassette each way, on each side of the tube."""
        return 2 * WIDTH, 4 * DEPTH, 2 * HEIGHT

    def boxes(self) -> list[tuple[str, tuple[float, ...]]]:
        """(name, (x0, x1, y0, y1, z0, z1)) of the room each cassette takes up."""
        out = []
        for pl in self.places:
            corners = [_moved(pl.at, (sx * WIDTH / 2, y, z)) for sx in (-1, 1) for y in (-FRONT, BACK) for z in (-BELOW, ABOVE)]
            lo, hi = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]
            out.append((f"set {pl.set}, {pl.lines} vials", (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])))
        return out

    def overlaps(self) -> list[tuple[str, str]]:
        """Pairs of cassettes that would share space."""
        found, bs = [], self.boxes()
        for i, (a, p) in enumerate(bs):
            for b, q in bs[i + 1 :]:
                if all(p[2 * k] < q[2 * k + 1] - 0.5 and q[2 * k] < p[2 * k + 1] - 0.5 for k in range(3)):
                    found.append((a, b))
        return found

    def selector_at(self, lines: int) -> tuple[Location, S.Geometry]:
        """Where the selector for the 6- or 5-vial cassettes sits, on the top rail of its side."""
        sg = S.Geometry(dataclasses.replace(self.p, selector=dataclasses.replace(self.p.selector, lines=lines)))
        y_foot = (sg.yo + sg.foot_y) / 2
        rail_y = CORE - RAIL / 2
        z = self.height + self.p.selector.floor
        x = -(sg.x0 + sg.x_end) / 2
        if lines == 6:  # at the front, turned so that its foot is at the front and its motor at the left
            return Location((-x, -rail_y + y_foot, z), (0, 0, 180)), sg
        return Location((x, rail_y - y_foot, z)), sg
