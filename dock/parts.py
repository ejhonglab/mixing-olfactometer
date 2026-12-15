"""The printed parts, modelled where they sit when the dock is shut.

* ``carrier_frame``: screws to the block on a vial carrier, and has two pins.
* ``rig_frame``: screws to the block on the rig's tubing, and has the lever.
  Grooves in it carry the seal plate.
* ``seal_plate``: holds one O-ring around each port, and sets their squeeze.
* ``lever_arm`` (a mirrored pair) and ``handle``: one lever, with a spiral slot
  at each end that pulls the carrier's pins up.

None of them has to be airtight: gas only touches the metal blocks and the
O-rings between them.
"""

from __future__ import annotations

import dataclasses
import math

from build123d import Axis, Plane, Pos, chamfer, mirror
from cad_build.geom import box, cached_part, cyl_x, cyl_y, cyl_z, hexagon, prism_yz

from .params import NUT_AF, NUT_H, PIN_R, THREAD_R, Geometry

cached = cached_part(key=lambda g: dataclasses.astuple(g.p))

SLOT = 0.4  # clearance across a nut's flats, total
BAR_AF = 15.0  # handle, across flats
SOCKET = 3.0  # how deep the handle sits in the arms


def _hex_x(af, x0, x1, y, z):
    """Hexagon along X with corners at +-y, which print as 60 degree roofs."""
    return prism_yz([(y + v, z + u) for u, v in hexagon(af)], x0, x1)


def _xbox(side, x0, x1, *rest):
    """Box between distances x0 and x1 from the middle, on one side."""
    a, b = sorted((side * x0, side * x1))
    return box(a, b, *rest)


def _pin_hole(g: Geometry, side: int, z: float):
    """Hole for a shoulder screw's thread, with a pocket for its nut on the inside."""
    x0, x1 = sorted((side * (g.x_in - 0.1), side * (g.x_out + 0.1)))
    n0, n1 = sorted((side * (g.x_in - 0.1), side * (g.x_in + NUT_H + 0.6)))
    return cyl_x(THREAD_R + 0.2, x0, x1, 0.0, z) + _hex_x(NUT_AF + SLOT, n0, n1, 0.0, z)


def _mount_holes(g: Geometry, z: float):
    b = g.p.block
    holes = [cyl_y(b.mount_d / 2, g.y_front - 1, g.y_wall + 1, x=s * b.mount_x, z=z) for s in (-1, 1)]
    return holes[0] + holes[1]


_SEGMENTS = {1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg", 0: "abcdef"}


def _numbers(g: Geometry, z: float, h: float = 6.0, depth: float = 0.6):
    """Port numbers to cut into a front wall, as boxes so that no font is needed."""
    w, t = h * 0.5, h * 0.16
    seg = {
        "a": (0, w, h - t, h), "g": (0, w, (h - t) / 2, (h + t) / 2), "d": (0, w, 0, t),
        "f": (0, t, h / 2, h), "e": (0, t, 0, h / 2), "b": (w - t, w, h / 2, h), "c": (w - t, w, 0, h / 2),
    }
    out = None
    for i, px in enumerate(g.port_x):
        text = str(i + 1)
        x = px - (len(text) * w + (len(text) - 1) * t * 1.5) / 2
        for ch in text:
            for s in _SEGMENTS[int(ch)]:
                u0, u1, v0, v1 = seg[s]
                b = box(x + u0, x + u1, g.y_front - 1, g.y_front + depth, z + v0 - h / 2, z + v1 - h / 2)
                out = b if out is None else out + b
            x += w + 1.5 * t
    return out


def _tongue(g: Geometry, side: int, gap: float = 0.0):
    """Alignment key: upright at the back, 45 degrees at the front.

    The slope lets it print without support, finds its place from several
    millimetres off, and only fits one way round.
    """
    w = g.tongue_w[side] / 2 + gap
    z0, z1 = g.carrier_top, g.tongue_top + 2 * gap
    front = -w - g.tongue_h + 0.8 * gap
    x0, x1 = sorted((side * (g.tongue_x[0] - gap), side * (g.tongue_x[1] + gap)))
    return prism_yz([(front - 1.0, z0 - 1.0), (w, z0 - 1.0), (w, z1 - 1.0), (w - 1.0, z1), (front + z1 - z0, z1)], x0, x1)


# ----------------------------------------------------------------------
# Frames and seal plate
# ----------------------------------------------------------------------
@cached
def carrier_frame(g: Geometry):
    f = g.p.frame
    body = box(-g.x_out, g.x_out, g.y_front, g.y_wall, -f.lip, g.carrier_top)
    body += box(-g.x_in, g.x_in, g.y_front, g.y_wall, 0, g.p.block.size - 0.3)
    for s in (-1, 1):
        body += _xbox(s, g.x_in, g.x_out, g.y_front, g.y_back, -f.lip, g.carrier_top)
        body += _xbox(s, g.x_lip, g.x_out, g.y_front, g.y_back, -f.lip, 0.0)
    body = chamfer(body.edges().filter_by(Axis.X).group_by(Axis.Y)[0], 1.0)
    for s in (-1, 1):
        body += _tongue(g, s)
        body -= _pin_hole(g, s, g.pin_z)
    return body - _mount_holes(g, g.half) - _numbers(g, g.half - f.lip / 2)


@cached
def rig_frame(g: Geometry):
    p, f = g.p, g.p.frame
    top = g.rig_top + f.lip
    body = box(-g.x_out, g.x_out, g.y_front, g.y_wall, g.rig_z, top)
    for s in (-1, 1):
        body += _xbox(s, g.x_in, g.x_out, g.y_front, g.y_back, g.skirt_z, top)
        body += _xbox(s, g.x_lip, g.x_out, g.y_front, g.y_back, g.rig_top, top)
    body = chamfer(body.edges().filter_by(Axis.X).group_by(Axis.Y)[0], 1.0)
    c = p.fit.groove
    # grooves, open at the back, that the seal plate slides into
    body -= box(-g.x_in - 2.5, g.x_in + 2.5, g.y_wall, g.y_back + 1, p.block.size - c, g.rig_z + c)
    for s in (-1, 1):
        body -= _tongue(g, s, p.fit.tongue)
        body -= _pin_hole(g, s, g.pivot_z)
    return body - _mount_holes(g, g.pivot_z) - _numbers(g, g.pivot_z + f.lip / 2)


@cached
def seal_plate(g: Geometry):
    p = g.p
    b, t = p.block.size, p.seal.plate_t
    x = g.x_in + 2.5 - 0.2
    plate = box(-x, x, g.y_wall + 0.1, g.y_back, b, b + t)
    # shows between the front walls; push here to slide the plate out
    plate += box(-g.x_lip, g.x_lip, g.y_front + 0.5, 0, b, b + t)
    for px in g.port_x:
        plate -= cyl_z((g.oring_od - p.seal.grip) / 2, b - 1, b + t + 1, x=px)
    return plate


# ----------------------------------------------------------------------
# Lever
# ----------------------------------------------------------------------
def _spiral(g: Geometry, offset: float, turned0: float, turned1: float, n: int = 60):
    """(y, z) points ``offset`` outside the slot's centre line, in the open lever.

    The pin is always straight below the pivot, so once the lever has turned by
    ``a`` the pin is at -90 - a degrees in the lever.
    """
    pts = []
    for i in range(n + 1):
        a = turned0 + (turned1 - turned0) * i / n
        r = g.cam_r(a) + offset
        pts.append((r * math.cos(math.radians(-90 - a)), r * math.sin(math.radians(-90 - a))))
    return pts


def handle_at(g: Geometry, turned_deg: float = 0.0) -> tuple[float, float]:
    """(y, z) of the handle with the lever turned by ``turned_deg`` from open."""
    v = g.p.lever
    a = math.radians(v.handle_open_deg + turned_deg)
    return v.handle_radius * math.cos(a), g.pivot_z + v.handle_radius * math.sin(a)


@cached
def lever_arm(g: Geometry, side: int = 1):
    """One arm, with the lever open; ``side`` is +1 or -1 for the end it is at."""
    if side < 0:
        return mirror(lever_arm(g, 1), Plane.YZ)
    v = g.p.lever
    x0, x1 = g.x_arm
    rs = g.slot_r
    end = v.travel_deg + math.degrees(rs / (g.D - v.overtravel))
    tip = math.degrees((rs + 0.8) / g.cam_r(0))  # where the hook starts, beside the mouth
    body = prism_yz([(0.0, 0.0)] + _spiral(g, rs + v.hook_w, tip, end + 30.0), x0, x1)
    body += prism_yz([(0.0, 0.0)] + _spiral(g, -rs, -12.0, end), x0, x1)
    body += cyl_x(11.0, x0, x1)
    # arm out to the handle
    a = math.radians(v.handle_open_deg)
    hy, hz = v.handle_radius * math.cos(a), v.handle_radius * math.sin(a)
    ny, nz, r = -math.sin(a), math.cos(a), 11.0
    body += prism_yz([(r * ny, r * nz), (hy + r * ny, hz + r * nz), (hy - r * ny, hz - r * nz), (-r * ny, -r * nz)], x0, x1)
    body += cyl_x(r, x0, x1, hy, hz)
    # slot: between two spirals, round at its end
    body -= prism_yz(_spiral(g, rs, -5.0, v.travel_deg) + _spiral(g, -rs, v.travel_deg, -5.0), x0 - 1, x1 + 1)
    y, z = _spiral(g, 0.0, v.travel_deg, v.travel_deg, 1)[0]
    body -= cyl_x(rs, x0 - 1, x1 + 1, y, z)
    # mouth, straight down and wider at the bottom
    r0, low, w = g.cam_r(0), g.cam_r(0) + rs + v.hook_w + 5, rs + 0.4
    body -= prism_yz([(-w, -r0), (-w, -r0 - rs), (-w - 4, -low), (w + 9, -low), (w + 9, -r0)], x0 - 1, x1 + 1)
    body -= cyl_x(PIN_R + g.p.fit.pin, x0 - 1, x1 + 1)
    body -= cyl_x(THREAD_R + 0.2, x0 - 1, x1 + 1, hy, hz)
    body -= _hex_x(BAR_AF + SLOT, x0 - 1, x0 + SOCKET, hy, hz)
    return Pos(0, 0, g.pivot_z) * body


@cached
def handle(g: Geometry):
    """Hexagonal bar between the two arms, with the lever open."""
    y, z = handle_at(g)
    x = g.x_arm[0] + SOCKET - 0.2
    bar = _hex_x(BAR_AF, -x, x, y, z)
    for s in (-1, 1):
        a, b = sorted((s * (x - 22), s * (x + 1)))
        bar -= cyl_x(THREAD_R + 0.2, a, b, y, z)
        # slot from above for a nut
        n0, n1 = sorted((s * (x - 12 - NUT_H - 0.5), s * (x - 12)))
        w = (NUT_AF + SLOT) / 2
        bar -= box(n0, n1, y - w, y + w, z - NUT_AF / math.sqrt(3) - 0.2, z + BAR_AF)
    return bar


# Which way is up on the printer, for the pose the parts are modelled in.
PRINT_UP = {
    "carrier_frame": (0, 1, 0),
    "rig_frame": (0, 1, 0),
    "seal_plate": (0, 0, 1),
    "lever_arm_left": (1, 0, 0),
    "lever_arm_right": (-1, 0, 0),
    "handle": (0, 0, 1),
}
PART_NAMES = tuple(PRINT_UP)


def part(g: Geometry, name: str):
    build = {
        "carrier_frame": carrier_frame,
        "rig_frame": rig_frame,
        "seal_plate": seal_plate,
        "lever_arm_left": lambda g: lever_arm(g, -1),
        "lever_arm_right": lever_arm,
        "handle": handle,
    }
    return build[name](g)
