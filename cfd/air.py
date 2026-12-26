"""Laminar air flow in a grid, by the lattice Boltzmann method.

Every cell holds 27 numbers: how much air moves to each neighbour in a time step.  A step
moves them, and then lets the stress in each cell relax, at a rate that sets the viscosity.
Everything beyond the stress is made that of a Gaussian (the cumulant collision with all
higher cumulants set to 0: Geier et al. 2015), which stays stable at the low viscosity of air.
Walls are where they are, not where the cells end (Bouzidi et al. 2001).

Speeds in here are in cells per time step, except where noted.
"""

from __future__ import annotations

import numpy as np
import warp as wp

from . import grid
from .grid import Grid

NU = 15.1e-6  # m2/s, of air at 20 C
RHO = 1.2  # kg/m3
THICK = 0.05  # viscosity next to an outlet, in cells^2 per step: swirls die out before they reach it

wp.set_module_options({"enable_backward": False, "max_unroll": 32, "fast_math": True})

vec27 = wp.types.vector(length=27, dtype=wp.float32)
CX, CY, CZ = (vec27(*[float(v) for v in grid.C[:, k]]) for k in range(3))
WEIGHT = vec27(*[float(v) for v in grid.W])
WALL, INFLOW, OUTLET = wp.constant(0), wp.constant(1), wp.constant(2)


@wp.kernel
def turn_back(
    f: wp.array2d(dtype=wp.float32), upstream: wp.array2d(dtype=wp.int32), cells: wp.int32, way: wp.array(dtype=wp.vec3), weight: wp.array(dtype=wp.float32), opposite: wp.array(dtype=wp.int32),
    link_cell: wp.array(dtype=wp.int32), link_q: wp.array(dtype=wp.int32), link_to: wp.array(dtype=wp.int32), link_value: wp.array(dtype=wp.float32), link_place: wp.array(dtype=wp.int32),
):  # fmt: skip
    """What moves into a cell from a wall, an inlet or an outlet.  It is put behind the numbers of the cells in
    ``f``, where ``step`` looks for it."""
    k = wp.tid()
    i, q, to, value = link_cell[k], link_q[k], link_to[k], link_value[k]
    r = opposite[q]
    back = f[r, i]
    come = back
    if to == WALL:  # ``value`` is how far it is, as a fraction of the way to the next cell
        if value >= 0.5:
            come = (back + (2.0 * value - 1.0) * f[q, i]) / (2.0 * value)
        else:
            far = upstream[r, i]
            if far < cells:
                come = 2.0 * value * back + (1.0 - 2.0 * value) * f[r, far]
        wp.atomic_add(f, 0, i, back - come)  # so that a wall gives back all the air that reaches it
    elif to == INFLOW:
        come = back + value
    else:  # at pressure 0
        u = wp.vec3(0.0, 0.0, 0.0)
        for p in range(27):
            u += f[p, i] * way[p]
        along = wp.dot(way[q], u)
        come = 2.0 * weight[q] * (4.5 * along * along - 1.5 * wp.dot(u, u)) - back
    f[q, link_place[k]] = come


@wp.func
def split(m: vec27, o: wp.int32, d: wp.int32) -> vec27:
    """Along one axis: from the mean of 1, x and x^2 to how much moves by 0, +1 and -1."""
    m0, m1, m2 = m[o], m[o + d], m[o + 2 * d]
    n = m
    n[o] = m0 - m2
    n[o + d] = 0.5 * (m2 + m1)
    n[o + 2 * d] = 0.5 * (m2 - m1)
    return n


@wp.func
def gaussian(p: wp.float32, u: wp.float32, v: wp.float32, w: wp.float32, sxx: wp.float32, syy: wp.float32, szz: wp.float32, sxy: wp.float32, sxz: wp.float32, syz: wp.float32) -> vec27:
    """The 27 numbers, less their weights, of air with pressure ``p`` / 3 and velocity (u, v, w), whose molecules' velocities have covariance s."""
    a, b, c = sxx + u * u, syy + v * v, szz + w * w
    m210, m201 = a * v + 2.0 * u * sxy, a * w + 2.0 * u * sxz
    m120, m021 = b * u + 2.0 * v * sxy, b * w + 2.0 * v * syz
    m102, m012 = c * u + 2.0 * w * sxz, c * v + 2.0 * w * syz
    m111 = u * v * w + u * syz + v * sxz + w * sxy
    m220 = a * b + 2.0 * sxy * sxy + 4.0 * u * v * sxy
    m202 = a * c + 2.0 * sxz * sxz + 4.0 * u * w * sxz
    m022 = b * c + 2.0 * syz * syz + 4.0 * v * w * syz
    m211 = a * (v * w + syz) + 2.0 * u * (v * sxz + w * sxy) + 2.0 * sxy * sxz
    m121 = b * (u * w + sxz) + 2.0 * v * (u * syz + w * sxy) + 2.0 * sxy * syz
    m112 = c * (u * v + sxy) + 2.0 * w * (u * syz + v * sxz) + 2.0 * sxz * syz
    m221 = w * m220 + 2.0 * (sxz * m120 + syz * m210)
    m212 = v * m202 + 2.0 * (sxy * m102 + syz * m201)
    m122 = u * m022 + 2.0 * (sxy * m012 + sxz * m021)
    m222 = w * m221 + szz * m220 + 2.0 * (sxz * m121 + syz * m211)
    # number 9 i + 3 j + k is the mean of x^i y^j z^k
    m = vec27(
        1.0, w, c, v, v * w + syz, m012, b, m021, m022,
        u, u * w + sxz, m102, u * v + sxy, m111, m112, m120, m121, m122,
        a, m201, m202, m210, m211, m212, m220, m221, m222,
    )  # fmt: skip
    for k in range(9):
        m = split(m, 3 * k, 1)
    for i in range(3):
        for k in range(3):
            m = split(m, 9 * i + k, 3)
    for k in range(9):
        m = split(m, k, 9)
    return m + (p - 1.0) * WEIGHT


@wp.kernel
def step(f: wp.array2d(dtype=wp.float32), after: wp.array2d(dtype=wp.float32), upstream: wp.array2d(dtype=wp.int32), keep: wp.array(dtype=wp.float32)):
    """Move what arrives from every neighbour here, then collide."""
    i = wp.tid()
    h = vec27()
    for q in range(27):
        h[q] = f[q, upstream[q, i]]
    p, u, v, w = wp.float32(0.0), wp.float32(0.0), wp.float32(0.0), wp.float32(0.0)
    xx, yy, zz = wp.float32(0.0), wp.float32(0.0), wp.float32(0.0)
    xy, xz, yz = wp.float32(0.0), wp.float32(0.0), wp.float32(0.0)
    for q in range(27):
        p += h[q]
        u += CX[q] * h[q]
        v += CY[q] * h[q]
        w += CZ[q] * h[q]
        xx += CX[q] * CX[q] * h[q]
        yy += CY[q] * CY[q] * h[q]
        zz += CZ[q] * CZ[q] * h[q]
        xy += CX[q] * CY[q] * h[q]
        xz += CX[q] * CZ[q] * h[q]
        yz += CY[q] * CZ[q] * h[q]
    # the stress is what the spread of velocities has beyond that of air at rest; ``keep`` of it is left
    xx, yy, zz = xx - u * u, yy - v * v, zz - w * w
    mean = (xx + yy + zz) / 3.0
    k = keep[i]
    rest = 1.0 / 3.0
    h = gaussian(p, u, v, w, rest + k * (xx - mean), rest + k * (yy - mean), rest + k * (zz - mean), k * (xy - u * v), k * (xz - u * w), k * (yz - v * w))
    for q in range(27):
        after[q, i] = h[q]


@wp.kernel
def fill(f: wp.array2d(dtype=wp.float32), start: wp.array(dtype=wp.vec4)):
    i = wp.tid()
    rest = 1.0 / 3.0
    h = gaussian(start[i][3], start[i][0], start[i][1], start[i][2], rest, rest, rest, 0.0, 0.0, 0.0)
    for q in range(27):
        f[q, i] = h[q]


@wp.kernel
def moments(f: wp.array2d(dtype=wp.float32), out: wp.array(dtype=wp.vec4)):
    """Velocity and three times the pressure, of which a collision changes neither."""
    i = wp.tid()
    p, u, v, w = wp.float32(0.0), wp.float32(0.0), wp.float32(0.0), wp.float32(0.0)
    for q in range(27):
        p += f[q, i]
        u += CX[q] * f[q, i]
        v += CY[q] * f[q, i]
        w += CZ[q] * f[q, i]
    out[i] = wp.vec4(u, v, w, p)


@wp.kernel
def furthest(a: wp.array(dtype=wp.vec4), b: wp.array(dtype=wp.vec4), top: wp.array(dtype=wp.float32)):
    """The largest difference between two velocities at the same place."""
    i = wp.tid()
    d = a[i] - b[i]
    s = wp.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    if s > top[0]:
        wp.atomic_max(top, 0, s)


class Air:
    """The flow in a grid, which starts as ``start`` and can then be run on.

    Args:
        g: the cells
        fastest: highest speed that is expected, m/s
        start: (n, 3), m/s
        near_outlet: (n,), True where the air is made more viscous, next to an outlet
        courant: how far the fastest air moves in a time step, in cells
        device: of Warp, e.g. "cpu"; the GPU if there is one
    """

    def __init__(self, g: Grid, fastest: float, start: np.ndarray, near_outlet: np.ndarray, courant: float = 0.25, device: str | None = None):
        self.g, self.device = g, wp.get_device(device)
        self.dt = courant * g.dx * 1e-3 / fastest  # s
        self.scale = g.dx * 1e-3 / self.dt  # m/s for each cell per step
        nu = NU * self.dt / (g.dx * 1e-3) ** 2
        nu = np.where(near_outlet, max(nu, THICK), nu)
        out, wall = g.link_to == grid.OUT, g.link_to == grid.WALL
        blown = 6 * grid.W[g.link_q] * (g.link_v / self.scale * grid.C[g.link_q]).sum(axis=1)
        first = np.zeros((g.n, 4))
        first[:, :3] = start / self.scale

        def array(a, dtype):
            return wp.array(np.asarray(a, np.int32 if dtype is wp.int32 else np.float32), dtype=dtype, device=self.device)

        self.keep = array(1 - 1 / (3 * nu + 0.5), wp.float32)
        # Links get places behind the cells, counted for each direction by itself
        place, upstream = np.zeros(len(g.link_q), int), np.stack([g.upstream[q] for q in range(27)])
        for q in range(27):
            mine = np.flatnonzero(g.link_q == q)
            place[mine] = g.n + np.arange(len(mine))
            upstream[q, g.link_cell[mine]] = place[mine]
        self.upstream = array(upstream, wp.int32)
        self.links = [
            array(grid.C, wp.vec3), array(grid.W, wp.float32), array(grid.OPPOSITE, wp.int32),
            array(g.link_cell, wp.int32), array(g.link_q, wp.int32), array(np.where(out, OUTLET, np.where(wall, WALL, INFLOW)), wp.int32),
            array(np.where(out, 0.0, np.where(wall, g.link_v[:, 0], blown)), wp.float32), array(place, wp.int32),
        ]  # fmt: skip
        self.f, self.new = (wp.zeros((27, max(place.max() + 1, g.n)), dtype=wp.float32, device=self.device) for _ in range(2))
        self.now = wp.zeros(g.n, dtype=wp.vec4, device=self.device)
        self.time = 0.0  # s
        wp.launch(fill, g.n, [self.f, array(first, wp.vec4)], device=self.device)

    def run(self, seconds: float) -> None:
        """For this long, or for one step if that is longer."""
        for _ in range(max(round(seconds / self.dt), 1)):
            wp.launch(turn_back, len(self.g.link_q), [self.f, self.upstream, self.g.n, *self.links], device=self.device)
            wp.launch(step, self.g.n, [self.f, self.new, self.upstream, self.keep], device=self.device)
            self.f, self.new = self.new, self.f
            self.time += self.dt

    def settle(self, limit: float = 0.002, every: float = 0.004, least: float = 0.1, longest: float = 0.4) -> bool:
        """Run until no speed changes by more than ``limit`` m/s in ``every`` seconds, but for ``least`` seconds, as a
        flow can seem steady for a while and then change.  False if it takes longer than ``longest``."""
        old = wp.clone(self.state())
        while self.time < longest:
            self.run(every)
            top = wp.zeros(1, dtype=wp.float32, device=self.device)
            wp.launch(furthest, self.g.n, [self.state(), old, top], device=self.device)
            change = float(top.numpy()[0]) * self.scale
            if not np.isfinite(change):
                raise FloatingPointError("the flow blew up: use smaller cells")
            if change < limit and self.time >= least:
                return True
            wp.copy(old, self.now)
        return False

    def state(self) -> wp.array:
        """Velocity, in cells per step, and three times the pressure, on the device."""
        wp.launch(moments, self.g.n, [self.f, self.now], device=self.device)
        return self.now

    def velocity(self) -> np.ndarray:
        """(n, 3), m/s."""
        return self.state().numpy()[:, :3].astype(float) * self.scale

    def pressure(self) -> np.ndarray:
        """(n,), Pa."""
        return self.state().numpy()[:, 3].astype(float) * RHO * self.scale**2 / 3
