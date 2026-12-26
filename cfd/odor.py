"""How odors spread in a flow that is known, by finite volumes on cubic cells.

An odor is carried through each face of a cell by the air that passes it (third order, with
Koren's limiter), and diffuses through it.  Odors do not change the flow or each other, so
any number of them can be solved at once.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import warp as wp
from warp.optim.linear import LinearOperator, cg

from . import grid
from .grid import FACES, Grid

wp.set_module_options({"enable_backward": False, "fast_math": True})

# What is on the other side of a face, if it is not a cell.  At -3 - m, it is face m of all those at inlets.
SHUT, EXIT = wp.constant(-1), wp.constant(-2)
CFL = wp.constant(wp.float32(0.6))  # the longest step moves this much of what is in a cell out of it
vec6, ivec6 = (wp.types.vector(length=6, dtype=t) for t in (wp.float32, wp.int32))


@wp.kernel
def average(u: wp.array(dtype=wp.vec4), scale: wp.float32, beyond: wp.array2d(dtype=wp.int32), blown: wp.array(dtype=wp.float32), through: wp.array2d(dtype=wp.float32)):
    """Speed through each of the six faces of a cell, positive if it is along the axis."""
    k, i = wp.tid()
    j = beyond[k, i]
    a = k // 2
    if j >= 0:
        through[k, i] = 0.5 * scale * (u[i][a] + u[j][a])
    elif j == EXIT:
        through[k, i] = scale * u[i][a]
    elif j == SHUT:
        through[k, i] = 0.0
    else:
        through[k, i] = blown[-3 - j]


@wp.kernel
def excess(through: wp.array2d(dtype=wp.float32), out: wp.array(dtype=wp.float32)):
    """How much more enters a cell than leaves it."""
    i = wp.tid()
    out[i] = through[0, i] - through[1, i] + through[2, i] - through[3, i] + through[4, i] - through[5, i]


@wp.kernel
def laplacian(x: wp.array(dtype=wp.float32), y: wp.array(dtype=wp.float32), z: wp.array(dtype=wp.float32), alpha: wp.float32, beta: wp.float32, beyond: wp.array2d(dtype=wp.int32)):
    """z = alpha A x + beta y, where A x is what flows out of each cell if x is a pressure."""
    i = wp.tid()
    s = wp.float32(0.0)
    for k in range(6):
        j = beyond[k, i]
        if j >= 0:
            s += x[i] - x[j]
        elif j == EXIT:
            s += 2.0 * x[i]
    r = alpha * s
    if beta != 0.0:
        r += beta * y[i]
    z[i] = r


@wp.kernel
def relax(p: wp.array(dtype=wp.float32), much: wp.array(dtype=wp.float32), beyond: wp.array2d(dtype=wp.int32), after: wp.array(dtype=wp.float32)):
    """One step towards the pressure that drives ``much`` out of each cell."""
    i = wp.tid()
    s, faces = wp.float32(0.0), wp.float32(0.0)
    for k in range(6):
        j = beyond[k, i]
        if j >= 0:
            s += p[j]
            faces += 1.0
        elif j == EXIT:
            faces += 2.0
    after[i] = p[i] + 0.85 * ((much[i] + s) / faces - p[i])


@wp.kernel
def push(p: wp.array(dtype=wp.float32), beyond: wp.array2d(dtype=wp.int32), through: wp.array2d(dtype=wp.float32)):
    """Add the flow that a pressure makes."""
    k, i = wp.tid()
    j = beyond[k, i]
    way = 2.0 * wp.float32(k % 2) - 1.0
    if j >= 0:
        through[k, i] += way * (p[i] - p[j])
    elif j == EXIT:
        through[k, i] += way * 2.0 * p[i]


@wp.func
def carried(behind: wp.float32, here: wp.float32, ahead: wp.float32) -> wp.float32:
    """The concentration at the face between ``here`` and ``ahead``, for air that comes from ``behind``."""
    d, e = here - behind, ahead - here
    if d * e <= 0.0:
        return here
    d, e = wp.abs(d), wp.abs(e)
    return here + 0.5 * wp.sign(ahead - here) * wp.min(wp.min(2.0 * e, 2.0 * d), (d + 2.0 * e) / 3.0)


@wp.kernel
def spread(
    old: wp.array2d(dtype=wp.float32),
    c: wp.array2d(dtype=wp.float32),
    after: wp.array2d(dtype=wp.float32),
    beyond: wp.array2d(dtype=wp.int32),
    through: wp.array2d(dtype=wp.float32),
    given: wp.array2d(dtype=wp.float32),
    diffusion: wp.array(dtype=wp.float32),
    dt: wp.float32,
    part: wp.float32,
):
    """From ``old`` on by ``part`` of a time step, at the rates that ``c`` gives.  If ``dt`` is 0, each cell takes
    the longest step that it can: that is not how it goes in time, but it ends the same, and sooner."""
    i = wp.tid()
    next, behind, into = ivec6(), ivec6(), vec6()  # for each face: the cell there, the one that air in it comes from before that, and the air that it brings
    left_over, leaves, open = wp.float32(0.0), wp.float32(0.0), wp.float32(0.0)
    for k in range(6):
        j = beyond[k, i]
        next[k] = j
        if j != SHUT:
            v = (1.0 - 2.0 * wp.float32(k % 2)) * through[k, i]
            into[k] = v
            left_over += v
            leaves += wp.max(-v, 0.0)
            if j >= 0:
                open += 1.0
                if v > 0.0:
                    behind[k] = beyond[k, j]
                else:
                    behind[k] = beyond[k ^ 1, i]
    for s in range(c.shape[0]):
        here, d = c[s, i], diffusion[s]
        gain = -left_over * here
        for k in range(6):
            j, v = next[k], into[k]
            if j >= 0:
                there = c[s, j]
                gain += d * (there - here)
                if v > 0.0:
                    before = there
                    if behind[k] >= 0:
                        before = c[s, behind[k]]
                    gain += v * carried(before, there, here)
                else:
                    before = here
                    if behind[k] >= 0:
                        before = c[s, behind[k]]
                    gain += v * carried(before, here, there)
            elif j == EXIT:
                gain += v * here
            elif j < EXIT:
                gain += v * given[s, -3 - j]
        t = dt
        if dt == 0.0:
            t = CFL / (leaves + open * d)
        after[s, i] = old[s, i] + part * t * gain


@wp.kernel
def furthest(a: wp.array2d(dtype=wp.float32), b: wp.array2d(dtype=wp.float32), top: wp.array(dtype=wp.float32)):
    s, i = wp.tid()
    d = wp.abs(a[s, i] - b[s, i])
    if d > top[0]:
        wp.atomic_max(top, 0, d)


class Odor:
    """The concentrations of some odors in one flow, which start at 0.

    Args:
        g: the cells
        velocity: (n, 3), m/s
        diffusivity: of each odor, cm2/s
        given: gives the concentrations (odors, m) that an inlet blows in, for the
            points (m, 3) at the inlets and the numbers (m,) of their inlets
        device: of Warp
    """

    def __init__(self, g: Grid, velocity: np.ndarray, diffusivity: list[float], given: Callable, device: str | None = None):
        self.g, self.device = g, wp.get_device(device)
        beyond = np.stack([g.upstream[q] for q in FACES])
        k, i = np.nonzero(beyond < 0)
        link = -1 - beyond[k, i]
        to = g.link_to[link]
        blown = to >= 0
        code = np.where(to == grid.WALL, SHUT, EXIT)
        code[blown] = -3 - np.arange(blown.sum())
        beyond[k, i] = code

        def array(a, dtype=wp.float32):
            return wp.array(np.asarray(a, np.int32 if dtype is wp.int32 else np.float32), dtype=dtype, device=self.device)

        self.beyond = array(beyond, wp.int32)
        self.blown = array(g.link_v[link[blown], k[blown] // 2])
        self.given = array(given(g.pos[i[blown]], to[blown]))
        self.diffusion = array(np.asarray(diffusivity) * 1e-4 / (g.dx * 1e-3))  # m/s
        self.c, self.half, self.new = (wp.zeros((len(diffusivity), g.n), dtype=wp.float32, device=self.device) for _ in range(3))
        self.through = wp.zeros((6, g.n), dtype=wp.float32, device=self.device)
        self.much, self.p, self.p_new = (wp.zeros(g.n, dtype=wp.float32, device=self.device) for _ in range(3))
        u = np.zeros((g.n, 4))
        u[:, :3] = velocity
        self.flow(array(u, wp.vec4))

    def flow(self, u: wp.array, scale: float = 1.0, steps: int = 0) -> None:
        """Change the flow to ``scale`` times ``u``, in m/s, plus the least that lets as much air leave every cell as
        enters it: otherwise some odor would get lost.  If ``steps`` is not 0, only come closer to that by as many
        steps, which is enough if the flow has hardly changed since the last time."""
        n = self.g.n
        wp.launch(average, (6, n), [u, scale, self.beyond, self.blown, self.through], device=self.device)
        wp.launch(excess, n, [self.through, self.much], device=self.device)

        def apply(x, y, z, alpha, beta):
            wp.launch(laplacian, n, [x, y, z, alpha, beta, self.beyond], device=self.device)

        for _ in range(steps):
            wp.launch(relax, n, [self.p, self.much, self.beyond, self.p_new], device=self.device)
            self.p, self.p_new = self.p_new, self.p
        if not steps:
            cg(LinearOperator((n, n), wp.float32, self.device, apply), self.much, self.p, tol=1e-5, maxiter=5000, check_every=50)
        wp.launch(push, (6, n), [self.p, self.beyond, self.through], device=self.device)

    def step(self, seconds: float = 0.0) -> None:
        """On by this long; or, if 0, as far as possible towards the steady state."""
        dt = seconds / (self.g.dx * 1e-3)
        for c, new, part in ((self.c, self.half, 0.5), (self.half, self.new, 1.0)):  # the midpoint rule: with one stage, the third order scheme never settles
            wp.launch(spread, self.g.n, [self.c, c, new, self.beyond, self.through, self.given, self.diffusion, dt, part], device=self.device)
        self.c, self.new = self.new, self.c

    def settle(self, limit: float = 3e-4, every: int = 250, most: int = 40000) -> None:
        """Go on until no concentration changes by more than ``limit`` in ``every`` steps.  The limiter can keep a few
        cells flickering by a little more than that, so also stop once the changes are small and no longer get smaller."""
        lowest, since = np.inf, 0
        for _ in range(0, most, every):
            before = wp.clone(self.c)
            for _ in range(every):
                self.step()
            top = wp.zeros(1, dtype=wp.float32, device=self.device)
            wp.launch(furthest, self.c.shape, [self.c, before, top], device=self.device)
            change = float(top.numpy()[0])
            since = 0 if change < 0.9 * lowest else since + 1
            lowest = min(lowest, change)
            if change < limit or (since >= 4 and change < 10 * limit):
                return
        raise RuntimeError("the odors did not settle")

    def passed(self) -> tuple[np.ndarray, np.ndarray]:
        """How much of each odor comes in, and how much leaves (in the same units)."""
        beyond, through, c = self.beyond.numpy(), self.through.numpy().astype(float), self.c.numpy()
        through *= (1 - 2 * (np.arange(6) % 2))[:, None]
        k, i = np.nonzero(beyond <= -3)
        come = self.given.numpy()[:, -3 - beyond[k, i]] @ through[k, i]
        k, i = np.nonzero(beyond == EXIT)
        return come, -c[:, i] @ through[k, i]
