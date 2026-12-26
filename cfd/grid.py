"""Turns a shape into the list of cubic cells that are full of air, and what each borders on."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

SOLID, AIR, OUTLET = 0, 1, 2
INLET = 10  # inlet k is labelled INLET + k
WALL, OUT = -1, -2  # what a link leads to, if not to an inlet (which is its number) or another cell

# The 27 directions in which air moves from a cell to its neighbours, and their weights.
# Direction (x, y, z) is number 9 e(x) + 3 e(y) + e(z), with e = 0 for no step, 1 for +1 and 2 for -1.
STEPS = (0, 1, -1)
C = np.array([(a, b, c) for a in STEPS for b in STEPS for c in STEPS])
W = np.array([8 / 27, 2 / 27, 1 / 54, 1 / 216])[np.abs(C).sum(axis=1)]


def _number(step) -> int:
    return int(np.flatnonzero((C == step).all(axis=1))[0])


OPPOSITE = np.array([_number(-c) for c in C])
FACES = tuple(_number(c) for c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))


@dataclass
class Inlet:
    """Air that is blown in: ``velocity`` gives m/s (n, 3) at points (n, 3) in mm, and ``flow`` is the mL/min in all."""

    velocity: Callable
    flow: float


@dataclass
class Grid:
    """The cells of ``dx`` mm that are full of air.

    ``upstream[q]`` has, for each cell, the cell that air moving in direction q
    comes from, or -1 - m where that is no cell but link m.
    """

    dx: float
    pos: np.ndarray  # (n, 3), mm: the middle of each cell
    ijk: np.ndarray  # (n, 3): its place, counted in cells
    upstream: dict[int, np.ndarray]
    link_cell: np.ndarray  # the cell that a link belongs to
    link_q: np.ndarray  # the direction that comes in through it
    link_to: np.ndarray  # an inlet's number, WALL or OUT
    link_v: np.ndarray  # (m, 3): m/s at an inlet; the first is how far a wall is, as a fraction of the way to the next cell
    inlets: list[Inlet] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.pos)


def build(label: Callable, lo, hi, dx: float, inlets: list[Inlet], faces: bool = False) -> Grid:
    """Cut a shape into cells.

    Args:
        label: gives SOLID, AIR, OUTLET or INLET + k for arrays x, y and z of points, in mm
        lo: lowest corner of a box around all of the air
        hi: its highest corner, a whole number of cells from ``lo``
        dx: size of a cell, mm
        inlets: what is blown in through each INLET + k
        faces: only look for neighbours across faces, which is quicker, and enough for :mod:`cfd.odor`
    """
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    size = np.round((hi - lo) / dx).astype(int) + 2  # with a layer around it
    axes = [lo[k] + (np.arange(size[k]) - 0.5) * dx for k in range(3)]
    labels = np.empty(tuple(size), np.int8)
    for i in range(0, size[0], 64):
        labels[i : i + 64] = label(*np.meshgrid(axes[0][i : i + 64], axes[1], axes[2], indexing="ij"))
    ijk = np.argwhere(labels == AIR)
    if (ijk == 0).any() or (ijk == size - 1).any():
        raise ValueError("there is air at the edge of the box")
    index = np.full(tuple(size), -1, np.int32)
    index[tuple(ijk.T)] = np.arange(len(ijk))
    pos = np.stack([axes[k][ijk[:, k]] for k in range(3)], axis=1)
    by_wall = np.zeros(len(ijk), bool)
    for q in FACES:
        by_wall |= labels[tuple((ijk - C[q]).T)] == SOLID
    by_wall = np.flatnonzero(by_wall)

    upstream = {} if faces else {0: np.arange(len(ijk), dtype=np.int32)}
    found, m = [], 0
    for q in FACES if faces else range(1, 27):
        at = tuple((ijk - C[q]).T)
        cells, there = index[at].copy(), labels[at]
        # a wall can be thinner than the distance to the next cell
        there[by_wall[(there[by_wall] != SOLID) & (label(*(pos[by_wall] - 0.5 * dx * C[q]).T) == SOLID)]] = SOLID
        s = np.flatnonzero(there != AIR)
        cells[s] = -1 - np.arange(m, m + len(s))
        m += len(s)
        upstream[q] = cells
        to = np.where(there[s] >= INLET, there[s].astype(int) - INLET, np.where(there[s] == OUTLET, OUT, WALL))
        v = np.zeros((len(s), 3))
        if not faces:
            w = to == WALL
            v[w, 0] = _to_wall(label, pos[s[w]], -dx * C[q])
        for k, inlet in enumerate(inlets):
            v[to == k] = inlet.velocity(pos[s[to == k]] - 0.5 * dx * C[q])
        found.append((s, np.full(len(s), q), to, v))
    cell, way, to, v = (np.concatenate(a) for a in zip(*found))
    g = Grid(dx, pos, ijk, upstream, cell, way, to, v, inlets)
    _rescale(g)
    return g


def _to_wall(label: Callable, start: np.ndarray, way: np.ndarray) -> np.ndarray:
    """How far along ``way`` (0 to 1) the wall is from each point of ``start``."""
    lo, hi = np.zeros(len(start)), np.ones(len(start))
    if len(start):
        hi[label(*(start + 0.5 * way).T) == SOLID] = 0.5  # there may be air again behind a thin wall
    for _ in range(10):
        mid = (lo + hi) / 2
        solid = label(*(start + mid[:, None] * way).T) == SOLID
        lo, hi = np.where(solid, lo, mid), np.where(solid, mid, hi)
    return (lo + hi) / 2


def _rescale(g: Grid) -> None:
    """Make the flow through the faces at each inlet exactly what it should be: a circle made of squares is not quite a circle."""
    for k, inlet in enumerate(g.inlets):
        here = g.link_to == k
        face = here & np.isin(g.link_q, FACES)
        got = (g.link_v[face] * C[g.link_q[face]]).sum() * g.dx**2 * 60.0  # m/s times mm2 is mL/s
        g.link_v[here] *= inlet.flow / got


def sample(g: Grid, values: np.ndarray, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Interpolate between cells.

    Args:
        values: (k, n), k numbers for each cell
        points: (m, 3), mm

    Returns:
        (k, m), as if ``values`` were 0 in walls, and (m,), how much of each point's
        surroundings is air (0 to 1): divide by it where ``values`` does not stop at a wall
    """
    near = np.flatnonzero(((g.pos > points.min(axis=0) - 2 * g.dx) & (g.pos < points.max(axis=0) + 2 * g.dx)).all(axis=1))
    first = g.ijk[near].min(axis=0)
    size = g.ijk[near].max(axis=0) - first + 1
    index = np.full(tuple(size), -1, np.int64)
    index[tuple((g.ijk[near] - first).T)] = near
    at = (points - (g.pos[near[0]] - (g.ijk[near[0]] - first) * g.dx)) / g.dx
    corner = np.floor(at).astype(int)
    part = at - corner
    out, air = np.zeros((len(values), len(points))), np.zeros(len(points))
    for step in np.ndindex(2, 2, 2):
        k = corner + step
        inside = np.flatnonzero(((k >= 0) & (k < size)).all(axis=1))
        cell = index[tuple(k[inside].T)]
        inside, cell = inside[cell >= 0], cell[cell >= 0]
        weight = np.where(np.array(step) == 1, part[inside], 1 - part[inside]).prod(axis=1)
        out[:, inside] += weight * values[:, cell]
        air[inside] += weight
    return out, air
