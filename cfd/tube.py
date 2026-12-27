"""A piece of the carrier tube: straight stretches, bends, changes of bore, and the needles that blow odors into it.

It starts at the origin and heads along +x.  What leaves one piece, a :class:`Slice`,
can come into the next, which is then solved by itself: in laminar flow this far from
standing still, nothing downstream changes what happens upstream.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import grid
from .grid import Grid

TAIL = 8.0  # of tube, added after the end, so that how the air leaves the simulation does not matter
LEAD = 2.5  # of each open needle, before its tip
NEEDLE_OD, NEEDLE_ID = 1.651, 1.194  # 16 gauge


@dataclass
class Line:
    length: float
    bore: float


@dataclass
class Bend:
    """``toward`` is where it turns to: 0 is +y and 90 is +z, if everything before it was straight."""

    radius: float
    degrees: float
    bore: float
    toward: float = 0.0

    @property
    def length(self) -> float:
        return self.radius * math.radians(self.degrees)


@dataclass
class Needle:
    """A needle that comes in at a right angle to the tube.

    ``around`` is the side that it comes in from, in degrees: 0 is +y and 90 is +z.
    ``depth`` is how far it sticks out of the tube's wall.  If that is negative, it
    ends that far inside the hole it goes through, which is as wide as the needle.
    """

    x: float
    around: float
    depth: float
    open: bool = False

    @property
    def side(self) -> tuple[float, float]:
        """y and z of a step from the tube's axis towards where it comes in."""
        return round(math.cos(math.radians(self.around)), 12), round(math.sin(math.radians(self.around)), 12)


@dataclass
class Slice:
    """What passes a cross-section of a tube, at a square of points ``at`` x ``at`` around its axis."""

    at: np.ndarray  # (n,), mm
    u: np.ndarray  # (3, n, n), m/s: along the tube, y and z
    c: np.ndarray  # (odors, n, n)
    bore: float
    flow: float

    @property
    def r(self) -> np.ndarray:
        return np.hypot(*np.meshgrid(self.at, self.at, indexing="ij"))

    def between(self, y: np.ndarray, z: np.ndarray, values: np.ndarray) -> np.ndarray:
        """Interpolate ``values`` (k, n, n), i.e. ``u`` or ``c``, to other points."""
        h = self.at[1] - self.at[0]
        i, j = (np.clip((v - self.at[0]) / h, 0, len(self.at) - 1.001) for v in (y, z))
        a, b = i.astype(int), j.astype(int)
        s, t = i - a, j - b
        near, far = values[:, a, b] * (1 - s) + values[:, a + 1, b] * s, values[:, a, b + 1] * (1 - s) + values[:, a + 1, b + 1] * s
        return near * (1 - t) + far * t


def mean_speed(flow: float, bore: float) -> float:
    """m/s."""
    return flow / 60 / (math.pi / 4 * bore**2)


def developed(flow: float, bore: float, r: np.ndarray) -> np.ndarray:
    """Speed (m/s) at a distance ``r`` from the axis, long after the start of a tube."""
    return np.maximum(2 * mean_speed(flow, bore) * (1 - (2 * r / bore) ** 2), 0.0)


@dataclass
class Tube:
    """One piece.

    Args:
        parts: Lines and Bends; the first and the last have to be Lines
        flow: mL/min that comes in at the start
        needles: all on the first part, open or not
        each: mL/min through each open needle
        before: what comes in at the start; otherwise that is clean air, in developed flow
    """

    parts: list[Line | Bend]
    flow: float
    needles: list[Needle] = field(default_factory=list)
    each: float = 200.0
    before: Slice | None = None

    def __post_init__(self):
        self.opened = [n for n in self.needles if n.open]
        self.total = self.flow + self.each * len(self.opened)
        self.bore = self.parts[-1].bore
        self.length = sum(p.length for p in self.parts)
        # Each part's start, its place along the tube, and its axes in the columns of a matrix: along the tube, and then
        # towards the middle of the bend
        self.legs = []
        start, axes, s = np.zeros(3), np.eye(3), 0.0
        for p in self.parts:
            if isinstance(p, Line):
                self.legs.append((p, s, start, axes))
                start = start + axes[:, 0] * p.length
            else:
                w, a = math.radians(p.toward), math.radians(p.degrees)
                along, inward = axes[:, 0], math.cos(w) * axes[:, 1] + math.sin(w) * axes[:, 2]
                self.legs.append((p, s, start, np.stack([along, inward, np.cross(along, inward)], axis=1)))
                start = start + p.radius * (math.sin(a) * along + (1 - math.cos(a)) * inward)
                axes = _turn(np.cross(along, inward), a) @ axes
            s += p.length
        self.end, self.axes = start, axes
        self.tail = TAIL

    @property
    def fastest(self) -> float:
        """About the highest speed in it, m/s."""
        narrow = min(p.bore for p in self.parts)
        v = 2 * mean_speed(self.total, narrow)
        if self.before is not None:
            v = max(v, np.linalg.norm(self.before.u, axis=0).max() * (self.before.bore / narrow) ** 2)
        return 1.05 * max(v, 2 * mean_speed(self.each, NEEDLE_ID) if self.opened else 0.0)

    def locate(self, x, y, z) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """For each point, how far it is along the tube and from its axis, and the bore there: 0 if the point is not in the tube."""
        along, off, bore = np.zeros(np.shape(x)), np.full(np.shape(x), np.inf), np.zeros(np.shape(x))
        for p, s, start, axes in self.legs:
            a, b, c = (axes[0, k] * (x - start[0]) + axes[1, k] * (y - start[1]) + axes[2, k] * (z - start[2]) for k in range(3))
            if isinstance(p, Line):
                r = np.hypot(b, c)
                here = (a >= (0 if s else -np.inf)) & (a < (np.inf if p is self.parts[-1] else p.length))
            else:
                a, r = np.mod(np.arctan2(a, p.radius - b), 2 * np.pi) * p.radius, np.hypot(np.hypot(a, p.radius - b) - p.radius, c)
                here = a < p.length
            here &= (r < p.bore / 2) & (r < off)
            along, off, bore = np.where(here, s + a, along), np.where(here, r, off), np.where(here, p.bore, bore)
        return along, off, bore

    def label(self, x, y, z) -> np.ndarray:
        """What is at each point, for :func:`cfd.grid.build`.  Inlet 0 is the start, and 1 + k the k-th open needle."""
        s, _, bore = self.locate(x, y, z)
        out = np.where(bore > 0, np.where(s < 0, grid.INLET, np.where(s > self.length + self.tail, grid.OUTLET, grid.AIR)), grid.SOLID)
        wall = self.parts[0].bore / 2
        k = 0
        for n in self.needles:
            a, b = n.side
            off = (x - n.x) ** 2 + (a * z - b * y) ** 2
            deep = wall - (a * y + b * z)  # from the wall that the needle comes through
            hole = off < (NEEDLE_OD / 2) ** 2
            out = np.where(hole & (deep < n.depth), grid.SOLID, out)
            if n.open:
                k += 1
                out = np.where(hole & (deep >= n.depth) & (deep < 0.5 * wall), grid.AIR, out)
                out = np.where((off < (NEEDLE_ID / 2) ** 2) & (deep < n.depth), np.where(deep > n.depth - LEAD, grid.AIR, grid.INLET + k), out)
        return out

    def inlets(self) -> list[grid.Inlet]:
        def start(p):
            if self.before is not None:
                return self.before.between(p[:, 1], p[:, 2], self.before.u).T
            return developed(self.flow, self.parts[0].bore, np.hypot(p[:, 1], p[:, 2]))[:, None] * (1.0, 0.0, 0.0)

        def jet(n):
            a, b = n.side
            return lambda p: developed(self.each, NEEDLE_ID, np.hypot(p[:, 0] - n.x, a * p[:, 2] - b * p[:, 1]))[:, None] * (0.0, -a, -b)

        return [grid.Inlet(start, self.flow)] + [grid.Inlet(jet(n), self.each) for n in self.opened]

    def cells(self, dx: float, faces: bool = False) -> Grid:
        """Cut it into cells of ``dx`` mm (``faces`` is for :func:`cfd.grid.build`)."""
        w = np.linspace(0, 1, 91)[:, None]
        path = [np.zeros((1, 3)), (self.end + TAIL * self.axes[:, 0])[None]]
        for p, _, start, axes in self.legs:
            if isinstance(p, Bend):
                a = w * math.radians(p.degrees)
                path.append(start + p.radius * (np.sin(a) * axes[:, 0] + (1 - np.cos(a)) * axes[:, 1]))
        path = np.concatenate(path)
        room = max(p.bore for p in self.parts) / 2 + max([LEAD - n.depth for n in self.opened] + [0.0]) + 2 * dx
        lo, hi = np.floor((path.min(axis=0) - room) / dx) * dx, np.ceil((path.max(axis=0) + room) / dx) * dx
        if path[:, 0].min() >= 0:
            lo[0] = 0.0
        for k in range(3):  # a tube that ends along an axis, further out than the rest of it, ends between two layers of cells
            way, last = self.axes[k, 0], path[1, k]
            if way > 1 - 1e-9 and last >= path[:, k].max():
                hi[k] = np.floor(last / dx + 1e-6) * dx
                self.tail = hi[k] - self.end[k]
            elif way < -1 + 1e-9 and last <= path[:, k].min():
                lo[k] = np.ceil(last / dx - 1e-6) * dx
                self.tail = self.end[k] - lo[k]
        return grid.build(self.label, lo, hi, dx, self.inlets(), faces)

    def guess(self, g: Grid) -> np.ndarray:
        """(n, 3), m/s: developed flow everywhere, of all that has come in so far."""
        s, r, bore = self.locate(*g.pos.T)
        flow = self.flow + self.each * sum((s > n.x).astype(float) for n in self.opened)
        u = np.zeros((g.n, 3))
        for p, first, _, axes in self.legs:
            here = np.flatnonzero((bore > 0) & (s >= (first if first else -np.inf)) & (s < (np.inf if p is self.parts[-1] else first + p.length)))
            a = (s[here] - first) / p.radius if isinstance(p, Bend) else np.zeros(len(here))
            way = np.cos(a)[:, None] * axes[:, 0] + np.sin(a)[:, None] * axes[:, 1]
            u[here] = developed(np.broadcast_to(flow, s.shape)[here], p.bore, r[here])[:, None] * way
        return u

    def near_outlet(self, g: Grid) -> np.ndarray:
        """(n,), True in the second half of the tail."""
        return self.locate(*g.pos.T)[0] > self.length + TAIL / 2

    def given(self, odors: list[int]):
        """For :class:`cfd.odor.Odor`: odor k comes out of open needle ``odors[k]``, or, if there are no needles, is that of ``before``."""

        def at(p, inlet):
            if not odors:
                return self.before.between(p[:, 1], p[:, 2], self.before.c)
            return np.array([inlet == 1 + k for k in odors], float)

        return at

    def cut(self, g: Grid, u: np.ndarray, c: np.ndarray, points: int = 81) -> Slice:
        """The cross-section at its end.

        Args:
            u: (n, 3), m/s
            c: (odors, n)
            points: along each side of the square
        """
        at = np.linspace(-self.bore / 2, self.bore / 2, points)
        y, z = np.meshgrid(at, at, indexing="ij")
        p = self.end + y[..., None] * self.axes[:, 1] + z[..., None] * self.axes[:, 2]
        values, air = grid.sample(g, np.concatenate([u.T, c]), p.reshape(-1, 3))
        values, air = values.reshape(-1, points, points), air.reshape(points, points)
        return Slice(at, np.einsum("ji,jkl->ikl", self.axes, values[:3]), np.divide(values[3:], air, out=np.zeros_like(values[3:]), where=air > 1e-6), self.bore, self.total)

    def side(self, g: Grid, c: np.ndarray, per_mm: int = 16) -> np.ndarray:
        """The odors in the first part, in its x-y plane: (odors, y, x), with y from one wall to the other, and nan in needles."""
        half = self.parts[0].bore / 2
        y, x = np.meshgrid(np.linspace(-half, half, round(2 * half * per_mm)), np.linspace(0, self.parts[0].length, round(self.parts[0].length * per_mm)), indexing="ij")
        solid = self.label(x, y, 0 * x) == grid.SOLID
        for n in self.opened:  # further back in a needle than where the air starts it is the same as there
            a, b = n.side
            start = a * (half - n.depth + LEAD - g.dx)
            y = np.where((b == 0) & (np.abs(x - n.x) < NEEDLE_ID / 2) & (a * (y - start) > 0), start, y)
        values, air = grid.sample(g, c, np.stack([x, y, 0 * x], axis=-1).reshape(-1, 3))
        return np.where(solid, np.nan, np.divide(values, air, out=np.zeros_like(values), where=air > 1e-6).reshape(-1, *x.shape))


def _turn(axis: np.ndarray, angle: float) -> np.ndarray:
    """Matrix that rotates around a unit vector."""
    k = np.cross(np.eye(3), axis)
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k
