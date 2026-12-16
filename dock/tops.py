"""The filter bar: joins the air lines to all the filters of one cassette at once.

Each line's tube ends in an O-ring, which a printed leaf spring presses onto
the rim of the hub on top of a filter.  A funnel around each seal catches a
hub that leans.  The bar slides on the front of the cassette's post, and a
T-bolt with a wing nut holds it down on a stop screw.  Only clean air passes
here.

It is one printed part, modelled in the cassette's coordinates (reference.py),
unloaded, at the height where it is held down.  The sizes of the filters it
rests on are guesses (``[tops]`` in params.toml): it is a first piece to test
on one cassette.
"""

from __future__ import annotations

import dataclasses
import math

from build123d import Pos
from cad_build.geom import arc_pts, box, cached_part, cyl_y, cyl_z, prism_xy, prism_yz, revolve_rz

from . import reference as ref
from .magazine import BAR_ROOT as ROOT  # the beam the springs grow from
from .params import Params

E_PETG = 2000.0  # MPa
STRAIN = 0.012  # most the leaf springs are bent, as a fraction, when a hub is as high as it gets
SQUEEZE = 0.15  # of the O-ring, at the nominal force
PLATE, RIB = 2.4, 8.0  # thickness of the plate, and depth of its ribs and bosses
SLOT = 1.2  # around each spring
CEILING = 1.6  # plastic between a spring's top and its O-ring
SADDLE_T, SADDLE_H, LIP = 4.0, 34.0, 3.0
M5_R = 2.75
ATM_KPA = 101.3


class Geometry:
    """Dimensions of the bar, worked out from :class:`Params`."""

    def __init__(self, p: Params):
        self.p = p
        o, t = p.tops, p.tube
        self.lines = p.selector.lines
        self.hub_x = [x + ref.IN_X for x in ref.vial_x()[: self.lines]]
        self.y = ref.VIAL_Y
        self.z_rim = ref.Z0 + 14.2 + o.rim_h
        # the seal: an O-ring rolled onto the tube
        self.seal_d = t.od + o.oring_cs  # where it touches the rim
        self.pocket_r = (max(o.rim_d, t.od + 2 * o.oring_cs) + 0.6) / 2
        self.pocket = 0.65 * o.oring_cs
        self.mouth_r = self.pocket_r + o.lean
        self.boss_r = self.mouth_r + 1.2
        self.depth = o.tongue_t + CEILING + self.pocket + o.lean  # of a boss, below the top
        # the spring: bent twice the tolerance by a hub of nominal height
        self.bend = 2 * o.tolerance
        self.width = o.force * 4 * o.tongue**3 / (E_PETG * o.tongue_t**3 * self.bend)
        room = ref.VIAL_PITCH - 2 * SLOT - 3.0
        if not 6.0 <= self.width <= min(room, 2 * self.boss_r):
            raise ValueError(f"the filter bar's springs would be {self.width:.1f} mm wide (6 to {min(room, 2 * self.boss_r):.1f} fit): change tops.tongue or tops.tongue_t")
        if 2 * (self.boss_r + SLOT) > ref.VIAL_PITCH - 3.0:
            raise ValueError("the funnels do not fit between the vials: use a smaller tops.lean or tops.rim_d")
        self.rate = o.force / self.bend  # N/mm
        self.strain = 3 * o.tongue_t * (self.bend + o.tolerance) / (2 * o.tongue**2)
        self.force = (self.rate * (self.bend - o.tolerance), self.rate * (self.bend + o.tolerance))
        # heights: an unloaded spring's O-ring seat is ``bend`` below where a hub holds it
        self.z_top = self.z_rim + (1 - SQUEEZE) * o.oring_cs - self.bend + o.tongue_t + CEILING
        # outline
        self.y_root = self.y - o.tongue
        self.y_front = self.y_root - ROOT
        self.y_back = ref.EXTRUSION_Y - 10.0 - 0.3  # against the front of the cassette's post
        edge = self.boss_r + SLOT + 4.0
        self.x0, self.x1 = self.hub_x[0] - edge, self.hub_x[-1] + edge
        self.z_bolt = self.z_top - SADDLE_H + 12.0
        self.z_stop = self.z_top - SADDLE_H  # underside of the saddle, which rests on the stop screw's head

    def lifts_at(self) -> float:
        """kPa in a line at which the seal that is pressed least lets go."""
        return self.force[0] / (math.pi / 4 * self.seal_d**2) * 1000.0


cached = cached_part(key=lambda g: dataclasses.astuple(g.p))


@cached
def filter_bar(g: Geometry, loaded: bool = False):
    """The bar as printed, or (``loaded``) with every spring bent by a hub of nominal height."""
    o, t = g.p.tops, g.p.tube
    up = g.bend if loaded else 0.0
    top, half = g.z_top, g.width / 2
    part = box(g.x0, g.x1, g.y_front, g.y_back, top - PLATE, top)
    # ribs: around the edge, and between the springs
    part += box(g.x0, g.x1, g.y_front, g.y_root, top - RIB, top) + box(g.x0, g.x1, g.y_back - 4.0, g.y_back, top - RIB, top)
    webs = [g.x0 + 1.5, g.x1 - 1.5] + [(a + b) / 2 for a, b in zip(g.hub_x, g.hub_x[1:])]
    for x in webs:
        part += box(x - 1.5, x + 1.5, g.y_front, g.y_back, top - RIB, top)
    for x in g.hub_x:
        gap = [(x - half - SLOT, g.y_root), (x + half + SLOT, g.y_root), (x + half + SLOT, g.y)] + arc_pts(x, g.y, g.boss_r + SLOT, 0, 180)[1:-1] + [(x - half - SLOT, g.y)]
        part -= prism_xy(gap, top - RIB - 1, top + 1) + cyl_z(g.boss_r + SLOT, top - RIB - 1, top + 1, x=x, y=g.y)
        part += prism_yz([(g.y_root - 0.01, top - o.tongue_t), (g.y_root - 0.01, top), (g.y, top + up), (g.y, top + up - o.tongue_t)], x - half, x + half)
        boss = cyl_z(g.boss_r, top - g.depth, top)
        z0 = top - g.depth
        boss -= revolve_rz([(0, z0 - 0.01), (g.mouth_r, z0 - 0.01), (g.pocket_r, z0 + o.lean), (g.pocket_r, z0 + o.lean + g.pocket), (0, z0 + o.lean + g.pocket)])
        boss -= cyl_z(t.od / 2 - 0.1, z0, top + 1)
        part += Pos(x, g.y, up) * boss
    # the saddle, on the front of the cassette's post
    w = 10.0 + 0.3
    part += box(-w - LIP, w + LIP, g.y_back - SADDLE_T, g.y_back, top - SADDLE_H, top)
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w + LIP)))
        part += box(a, b, g.y_back, g.y_back + 6.0, top - SADDLE_H, top)
    part -= cyl_y(M5_R, g.y_back - SADDLE_T - 1, g.y_back + 1, z=g.z_bolt)
    return part


PRINT_UP = {"filter_bar": (0, 0, -1)}
PART_NAMES = tuple(PRINT_UP)


def part(g: Geometry, name: str):
    return {"filter_bar": filter_bar}[name](g)
