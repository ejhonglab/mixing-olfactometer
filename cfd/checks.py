"""The simulation against results that are known: ``python -m cfd --check`` prints the table in mixing.md."""

from __future__ import annotations

import math

import numpy as np
from scipy.integrate import solve_ivp

from .air import NU, RHO, Air
from .cases import BORE, TOTAL
from .odor import Odor
from .solve import CELL, FAR
from .tube import Bend, Line, Tube, developed, mean_speed

SLOWEST = 4.1605  # how fast an odor on one side of a tube evens out in developed flow, in units of diffusivity / (radius^2 mean speed)


def _friction(flow: float, bore: float) -> float:
    """Pressure drop of a long straight tube, Pa/m."""
    return 32 * NU * RHO * mean_speed(flow, bore) / (bore * 1e-3) ** 2


def straight_tube(flow: float = TOTAL, cell: float = CELL) -> tuple[float, float]:
    """The largest error of a speed, as a share of the highest speed, and the pressure drop over what it should be."""
    tube = Tube([Line(8.0, BORE)], flow)
    g = tube.cells(cell)
    air = Air(g, tube.fastest, 0.8 * tube.guess(g), tube.near_outlet(g))
    air.run(0.12)
    x, r = g.pos[:, 0], np.hypot(g.pos[:, 1], g.pos[:, 2])
    here = np.abs(x - 6.0) < 0.6 * cell
    right = developed(flow, BORE, r[here])[:, None] * (1.0, 0.0, 0.0)
    p = air.pressure()
    drop = (p[np.abs(x - 2.0) < 0.5].mean() - p[np.abs(x - 7.0) < 0.5].mean()) / 5e-3
    return float(np.abs(air.velocity()[here] - right).max() / right.max()), float(drop / _friction(flow, BORE))


def _shape(r: np.ndarray) -> np.ndarray:
    """How that odor varies with r, the distance from the axis over the radius: F'' + F' / r - F / r^2 = -2 SLOWEST (1 - r^2) F."""
    f = solve_ivp(lambda r, f: [f[1], -f[1] / r + f[0] / r**2 - 2 * SLOWEST * (1 - r * r) * f[0]], (1e-3, 1.0), [1e-3, 1.0], dense_output=True, rtol=1e-8)
    if abs(f.y[1, -1]) > 1e-3:
        raise ArithmeticError("some of it goes through the wall: SLOWEST is wrong")
    return f.sol(np.clip(r, 1e-3, 1.0))[0]


def side_to_side(flow: float = TOTAL, angle: float = 0.0, length: float = 50.0, cell: float = FAR, diffusivity: float = 0.12) -> tuple[float, float]:
    """How fast an odor on one side evens out over what theory gives, and how much odor leaves over how much comes in.

    Args:
        angle: of a bend before the straight tube that is looked at, so that the cells do not line up with it
    """
    tube = Tube(([Line(1.0, BORE), Bend(8.0, angle, BORE)] if angle else []) + [Line(length, BORE)], flow)
    g = tube.cells(cell, faces=True)
    radius = BORE / 2
    odor = Odor(g, tube.guess(g), [diffusivity], lambda p, inlet: 1 + 0.5 * p[None, :, 1] / radius)
    odor.settle()
    come, gone = odor.passed()
    x, y, z = ((g.pos - tube.end) @ tube.axes).T
    r = np.hypot(y, z)
    shape = _shape(r / radius) * y / np.maximum(r, 1e-9)
    weight = developed(flow, BORE, r) * shape
    middles = np.arange(8.0 - length, 0.0, 2.0)
    c = odor.c.numpy()[0] - 1
    left = [(c * weight)[here].sum() / (shape * weight)[here].sum() for here in (np.abs(x - m) < 1.0 for m in middles)]
    rate = -np.polyfit(middles * 1e-3, np.log(left), 1)[0] * (radius * 1e-3) ** 2 * mean_speed(flow, BORE) / (diffusivity * 1e-4)
    return float(rate / SLOWEST), float((gone / come)[0])


def widening(reynolds: float = 100.0, cell: float = CELL) -> float:
    """Length of the swirl after a tube suddenly gets twice as wide, in step heights over the Reynolds number in the narrow part."""
    bore, start = BORE / 2, 5.0
    flow = reynolds * NU * math.pi / 4 * bore * 1e-3 * 60e6
    tube = Tube([Line(start, bore), Line(round(0.14 * reynolds * bore / 2 + 12.0), BORE)], flow)
    g = tube.cells(cell)
    air = Air(g, tube.fastest, tube.guess(g), tube.near_outlet(g))
    air.run(0.3)
    off, u = BORE / 2 - np.hypot(g.pos[:, 1], g.pos[:, 2]), air.velocity()[:, 0]
    x, slope = np.arange(start + 1.0, tube.length - 1.0, cell), []
    for a in x:  # how steeply the speed rises from the wall, which is negative in the swirl
        here = (np.abs(g.pos[:, 0] - a) < 0.6 * cell) & (off < 3.2 * cell)
        slope.append(np.linalg.lstsq(np.stack([off[here], off[here] ** 2], axis=1), u[here], rcond=None)[0][0])
    slope = np.array(slope)
    k = np.flatnonzero((slope[:-1] < 0) & (slope[1:] >= 0))[-1]
    return float((x[k] + cell * slope[k] / (slope[k] - slope[k + 1]) - start) / (bore / 2) / reynolds)


def long_bend(dean: float = 92.0, radius: float = 50.0, cell: float = FAR) -> float:
    """Pressure drop far into a bend over that of a straight tube."""
    flow = dean / math.sqrt(BORE / 2 / radius) * NU * math.pi / 4 * BORE * 1e-3 * 60e6
    tube = Tube([Line(5.0, BORE), Bend(radius, 230.0, BORE), Line(3.0, BORE)], flow)
    g = tube.cells(cell)
    air = Air(g, 1.1 * tube.fastest, tube.guess(g), tube.near_outlet(g))
    air.run(0.4)
    p, along = air.pressure(), tube.locate(*g.pos.T)[0]
    at = 5.0 + radius * np.radians(np.arange(130.0, 211.0, 10.0))
    return float(-np.polyfit(at * 1e-3, [p[np.abs(along - a) < 1.0].mean() for a in at], 1)[0] / _friction(flow, BORE))


def table() -> str:
    """In Markdown.  It takes about a minute."""
    speed, drop = straight_tube()
    (along, kept), (across, _) = side_to_side(), side_to_side(angle=40.0)
    ito, white = 21.5 * 92 / (1.56 + math.log10(92)) ** 5.73, 1 / (1 - (1 - (11.6 / 92) ** 0.45) ** 2.2)
    return "\n".join([
        "| What | Here | Should be |", "|---|---|---|",
        f"| Speeds in a long straight tube at 2 L/min | within {speed:.1%} of the highest | |",
        f"| Pressure drop of that tube | {drop:.3f} | 1 |",
        f"| How fast an odor on one side of it evens out | {along:.3f}, or {across:.3f} at 40 degrees to the cells | 1 |",
        f"| Odor that leaves a tube, for each part that enters | {kept:.4f} | 1 |",
        f"| Length of the swirl where a tube gets twice as wide, in step heights over Re, at Re 50, 100 and 200 | {', '.join(f'{widening(re):.4f}' for re in (50.0, 100.0, 200.0))} | 0.0875 |",
        f"| Pressure drop of a long bend at Dean number 92, over that of a straight tube | {long_bend():.3f} | {ito:.3f} (Ito), {white:.3f} (White) |",
    ])  # fmt: skip
