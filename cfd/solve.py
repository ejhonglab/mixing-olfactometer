"""The flow and then the odors, in one piece of tube after the other; and how even the result is."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import warp as wp

from .air import Air
from .grid import sample
from .odor import Odor
from .tube import Slice, Tube, mean_speed

CELL = 2.5 / 12  # mm: needles are multiples of 2.5 mm apart, so all of them get the same cells
FAR = 0.25  # mm: the same, for tubes without needles
FLY = 1.0  # mm: how far from the tube's axis the fly's antennae may be
ASKEW = 0.1  # how much faster the air is at first on one side of the tube than in the middle, or else it could stay symmetric where real air would not
SPOTS = ((0.0, 0.0), (-1.5, 0.0), (1.5, 0.0), (0.0, 1.5), (0.0, -1.5))  # y and z, mm: where to hold a PID, on the axis and at 180, 0, 90 and 270 degrees


@dataclass
class Evenness:
    """An odor in a cross-section, where 1 is what perfect mixing would give."""

    mid: float  # mean within 0.5 mm of the axis
    low: float  # lowest and highest within ``FLY`` of the axis
    high: float
    all_low: float  # and anywhere
    all_high: float
    cv: float  # standard deviation over all the air that passes


@dataclass
class Solved:
    """One piece of tube: what leaves it, the odors seen from the side, and whether the flow is steady."""

    end: Slice
    side: np.ndarray  # (odors, y, x), in the plane of the first row of needles; nan in walls
    steady: bool


def solve(tube: Tube, diffusivity: list[float], odors: list[int] = (), cell: float = CELL, finer: int = 2, device: str | None = None) -> Solved:
    """Find the flow in a piece of tube, and then where the odors go in it.

    Args:
        diffusivity: of each odor, cm2/s
        odors: for each odor, which of the open needles it comes from; none if they come in with ``tube.before``
        cell: size of the cells for the flow, mm
        finer: the cells for the odors are this many times smaller, if the flow is steady.  If it
            is not, odors and flow are computed together, in the same cells, and averaged over 0.1 s
        device: of Warp
    """
    g = tube.cells(cell)
    askew = 1 + ASKEW * np.clip(g.pos[:, 1:] @ [[0.5], [0.87]] / (tube.parts[0].bore / 2), -1, 1)  # not along a row of needles
    air = Air(g, tube.fastest, tube.guess(g) * askew, tube.near_outlet(g), device=device)
    if not air.settle(longest=max(0.4, 5e-3 * tube.length / mean_speed(tube.total, tube.parts[0].bore))):
        u, c = _average(tube, g, air, diffusivity, odors, device)
        end = tube.cut(g, u, c)
        if np.abs(mean(end) / (mean(tube.before) if tube.before else tube.each / tube.total) - 1).max() > 0.03:
            raise ArithmeticError("some odor got lost, or came out of nothing")
        return Solved(end, tube.side(g, c), False)
    u = air.velocity()
    del air  # its memory is needed for the finer cells
    if finer > 1:
        fine = tube.cells(cell / finer, faces=True)
        u = sample(g, u.T, fine.pos)[0].T
        g = fine
    odor = Odor(g, u, diffusivity, tube.given(list(odors)), device)
    odor.settle()
    c = odor.c.numpy()
    return Solved(tube.cut(g, u, c), tube.side(g, c), True)


@wp.kernel
def add_flow(u: wp.array(dtype=wp.vec4), total: wp.array(dtype=wp.vec4)):
    i = wp.tid()
    total[i] += u[i]


@wp.kernel
def add_odor(c: wp.array2d(dtype=wp.float32), total: wp.array2d(dtype=wp.float32)):
    s, i = wp.tid()
    total[s, i] += c[s, i]


BALANCE = 10  # steps towards a balanced flow, in each step in time


def _average(tube, g, air, diffusivity, odors, device, over: float = 0.1) -> tuple[np.ndarray, np.ndarray]:
    """Let the odors fill the tube, and then average flow and odors over the next ``over`` seconds."""
    fill = 3e-3 * tube.length / mean_speed(tube.total, tube.parts[0].bore)
    odor = Odor(g, air.velocity(), diffusivity, tube.given(list(odors)), device)
    u, c, n = wp.zeros_like(air.now), wp.zeros_like(odor.c), 0
    for k in range(round((fill + over) / air.dt)):
        air.run(air.dt)
        odor.flow(air.state(), air.scale, steps=BALANCE)
        odor.step(air.dt)
        if k * air.dt >= fill and k % 10 == 0:
            wp.launch(add_flow, g.n, [air.now, u], device=air.device)
            wp.launch(add_odor, c.shape, [odor.c, c], device=air.device)
            n += 1
    return u.numpy()[:, :3].astype(float) * air.scale / n, c.numpy() / n


def mean(s: Slice) -> np.ndarray:
    """Of each odor, over all the air that passes a cross-section."""
    u = np.maximum(s.u[0], 0) * (s.r < s.bore / 2)
    return (s.c * u).sum(axis=(1, 2)) / u.sum()


def pid(c: np.ndarray, bore: float, share: float) -> np.ndarray:
    """What a PID would read at each of ``SPOTS``: (spots, odors).  It draws in the air that is the closest to it.

    Args:
        c: (odors, n, n), of a cross-section, up to the wall of a tube with this ``bore``
        share: how much of the tube's air it draws in, from 0 to 1
    """
    y, z = (v.ravel() for v in np.meshgrid(*[np.linspace(-bore / 2, bore / 2, c.shape[1])] * 2, indexing="ij"))
    flow = np.maximum(1 - (y**2 + z**2) / (bore / 2) ** 2, 0)
    out = []
    for a, b in SPOTS:
        near = np.argsort(np.hypot(y - a, z - b))
        near = near[: np.searchsorted(np.cumsum(flow[near]), share * flow.sum()) + 1]
        out.append(c.reshape(len(c), -1)[:, near] @ flow[near] / flow[near].sum())
    return np.array(out)


def evenness(s: Slice, mixed: float) -> list[Evenness]:
    """Of each odor in a cross-section, for the concentration ``mixed`` that perfect mixing would give."""
    r = s.r
    inside, fly = r < s.bore / 2, r < FLY
    u = np.maximum(s.u[0], 0) * inside
    out = []
    for c, m in zip(s.c / mixed, mean(s) / mixed):
        cv = np.sqrt(((c - m) ** 2 * u).sum() / u.sum()) / m
        out.append(Evenness(c[r < 0.5].mean(), c[fly].min(), c[fly].max(), c[inside].min(), c[inside].max(), cv))
    return out
