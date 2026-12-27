"""The printed parts of the magazine's frame (see :mod:`dock.magazine`).

* ``hanger``: screws to the back of a cassette's post, and ends in a dovetail.
* ``cradle_1`` to ``cradle_5``: screw to the frame's posts; a hanger drops into
  one from above.  The number is the set whose cassette goes there.
* ``tube_bed``: carries the carrier tube on the bar under it, and is the table
  that the needle clamps slide on, with a fence between each two.  It is
  notched where the frame's posts stand against that bar.
* ``locator``: two of them, screwed to the rig's breadboard, take the ends of
  the frame's base, so that it comes back to the same place.
* ``outlet_guide``: the carrier tube is pushed through it, which bends the
  tube's end upwards.  It is screwed to the end of a 1/2 in post, which a
  clamp on one of the rig's posts holds.

The hanger and cradles are modelled in the coordinates of the cassette that
hangs there (reference.py), the tube bed where it sits in the magazine, the
outlet guide in the upright plane through the fly (``Layout.outlet_at`` puts
it in the magazine), and the locator with the end of its bar at the origin.
"""

from __future__ import annotations

import dataclasses
import math

from build123d import Circle, Line, Plane, Polygon, Spline, ThreePointArc, sweep
from cad_build.geom import box, cached_part, cyl_x, cyl_y, cyl_z, hex_y, prism_xy, prism_xz

from . import magazine as M
from . import selector as S

M5_R = 2.75  # clearance hole
M5_HEAD_R, M5_HEAD_H = 4.9, 3.0  # room for a button head
M5_UNDER = 3.0  # plastic under the head of an M5 x 8, which leaves 5 mm for the nut in the slot
HANG_W = 34.0
NECK, WIDE = 8.0, 12.0  # half widths of the dovetail, at the plate and at its face
PLAY = 0.25  # around the dovetail
STOP = 10.0  # the block that closes the cradle below
SCREW_IN = 9.0  # hanger's screws, from its ends
LOCATOR_WALL = 6.0
INCH = 25.4
GUIDE_FIT = 0.25  # around the tube in the outlet guide, which it is pushed through
GUIDE_Y = (-(M.TUBE_OD / 2 + GUIDE_FIT) * math.sqrt(2) - 2.0, M.TUBE_OD / 2 + M.GUIDE_WALL)  # the hole has a ridge on one side
GUIDE_SCREW = 10.0  # the screw that holds the tube, from where the tube enters the guide
GUIDE_BOSS = 8.0  # plastic over the tube there, for that screw and its nut
POST_R = INCH / 4  # the post that carries the guide
POST_TAB = 24.0  # of the guide, under the tube: where the post is screwed on
POST_SCREW_R, POST_HEAD_R = 3.4, 5.3  # 1/4-20 (or M6) socket head screw into the end of the post
POST_UNDER = 8.0  # plastic under its head: a 3/4 in (or 20 mm) screw then goes 11 mm into the post

cached = cached_part(key=lambda lay: dataclasses.astuple(lay.p))

# y, from the cassette's block: back of its post, of the hanger's plate, of the
# dovetail, front of the cradle's floor, and the face of the frame's post
Y0 = M.BACK
Y_PLATE = Y0 + M.HANG_PLATE
Y_DOVE = Y_PLATE + M.DOVETAIL
Y_FLOOR = Y_DOVE + M.HANG_FIT
Y_POST = Y_FLOOR + M.CRADLE_FLOOR
Z1 = M.ABOVE  # top of the cassette's post
Z0 = Z1 - M.HANG_LEN


def _m5(y_head: float, y_end: float, z: float, y_open: float):
    """Hole along Y for an M5 screw whose head rests at ``y_head``, with room for the head back to ``y_open``."""
    a, b = sorted((y_open, y_head))
    return cyl_y(M5_R, min(y_head, y_end) - 1, max(y_head, y_end) + 1, z=z) + cyl_y(M5_HEAD_R, a, b, z=z)


@cached
def hanger(lay: M.Layout):
    part = box(-HANG_W / 2, HANG_W / 2, Y0, Y_PLATE, Z0, Z1)
    part += prism_xy([(-NECK, Y_PLATE), (NECK, Y_PLATE), (WIDE, Y_DOVE), (-WIDE, Y_DOVE)], Z0, Z1)
    for z in (Z0 + SCREW_IN, Z1 - SCREW_IN):
        part -= _m5(Y0 + M5_UNDER, Y0, z, Y_DOVE + 1)
    return part


@cached
def cradle(lay: M.Layout, n: int):
    """For the cassette of set ``n``."""
    w = HANG_W / 2
    part = box(-w, w, Y_PLATE + M.HANG_FIT, Y_POST, Z0 - STOP, Z1) + box(-w, w, Y_FLOOR, Y_POST, Z1, Z1 + M.TAB)
    grow = M.HANG_FIT * (WIDE - NECK) / M.DOVETAIL
    for extra, z in ((PLAY, Z0), (PLAY + 1.0, Z1 - 4.0)):  # wider at the top, to start it
        a, b = NECK + extra, WIDE + extra + grow
        part -= prism_xy([(-a, Y_PLATE), (a, Y_PLATE), (b, Y_FLOOR), (-b, Y_FLOOR)], z, Z1 + 1)
    part -= _m5(Y_POST - M5_UNDER, Y_POST, Z0 - STOP / 2, Y_PLATE - 1)
    part -= _m5(Y_POST - M5_UNDER, Y_POST, Z1 + 6.0, Y_FLOOR - 1)
    zc = Z1 + 16.0
    for u0, u1, v0, v1 in S.digit(n, 7.0):
        part -= box(u0, u1, Y_FLOOR - 1, Y_FLOOR + 0.6, zc + v0, zc + v1)
    return part


def bed_screws(lay: M.Layout) -> list[float]:
    x0, x1 = lay.bed_x
    return [x0 + 30.0, (x0 + x1) / 2, x1 - 30.0]


def fences(lay: M.Layout) -> list[float]:
    """x of the fences between the rows of needles (two rows with a post between them need none).
    Those in front and at the back are ``lay.aside`` from there, as the clamps are."""
    xs = sorted(lay.row_x.values())
    return [(a + b) / 2 for a, b in zip(xs, xs[1:]) if b - a < lay.p.magazine.row_pitch + 1.0]


@cached
def tube_bed(lay: M.Layout):
    x0, x1 = lay.bed_x
    r, z0 = M.TUBE_OD / 2, lay.spine_top
    top, zt = z0 + M.BED_T, lay.tube_z
    w = r + M.CLAMP[1] + 2.0
    part = box(x0, x1, -w, w, z0, top)
    zp = zt + r + 3.4  # the screw that closes each end block on the tube
    for a, b in ((x0, x0 + lay.bed_end), (x1 - lay.bed_end, x1)):
        part += box(a, b, -M.RAIL / 2, M.RAIL / 2, top, zp + 3.6)
        part -= box(a - 1, b + 1, -0.75, 0.75, zt, zp + 4.6)
        xm = (a + b) / 2
        part -= cyl_y(S.M3_R, -M.RAIL / 2 - 1, M.RAIL / 2 + 1, x=xm, z=zp)
        part -= hex_y(S.M3_NUT_AF + 0.3, M.RAIL / 2 - 2.6, M.RAIL / 2 + 1, x=xm, z=zp)
    for x in fences(lay):
        for s in (-1, 1):
            a, b = sorted((s * (r + 1.5), s * w))
            xs = x + s * lay.aside
            part += box(xs - 1.0, xs + 1.0, a, b, top, top + 5.0)
    part -= cyl_x(r + 0.1, x0 - 1, x1 + 1, z=zt)
    for a, b in lay.post_zones():  # the posts stand against the bar that the bed lies on
        for s in (-1, 1):
            c, d = sorted((s * (M.RAIL / 2 - 0.5), s * (w + 1)))
            part -= box(a, b, c, d, z0 - 1, top + 6.0)
    for x in bed_screws(lay):
        part -= cyl_z(M5_R, z0 - 1, top + 1, x=x) + cyl_z(M5_HEAD_R, z0 + M5_UNDER, top + 1, x=x)
    return part


@cached
def locator(lay: M.Layout):
    """Open towards -Y: the end of a base bar slides in until it meets the back wall."""
    h = M.RAIL / 2 + 0.3
    wall, deep, tall = LOCATOR_WALL, 32.0, M.RAIL
    out = INCH + 3.4 + 6.0
    part = box(-h - wall, h + wall, -deep, wall, 0, tall) + box(-out, out, -deep, wall, 0, 6.0)
    part -= box(-h, h, -deep - 1, 0, -1, tall + 1)
    part -= prism_xy([(-h, -deep + 10), (-h - 4, -deep - 1), (h + 4, -deep - 1), (h, -deep + 10)], -1, tall + 1)
    for s in (-1, 1):  # slots, since the base's bars are not a whole number of inches apart
        for x in (INCH - 2.0, INCH, INCH + 2.0):
            part -= cyl_z(3.4, -1, 7, x=s * x, y=-deep / 2 + wall / 2)
    return part


def _xz(p) -> tuple[float, float, float]:
    return (p[0], 0.0, p[1])


def _bend(o: M.Outlet, start, end, r: float, teardrop: bool = False):
    """A round bar of radius ``r`` along the outlet's way through its guide, from ``start`` to ``end``.

    ``teardrop`` adds a ridge along the side that is up when the guide is
    printed, so that the hole it leaves has no flat roof.
    """
    half = o.angle / 2
    mid = (o.bend[0] + o.bend_r * math.sin(half), o.bend[1] + o.bend_r * (1 - math.cos(half)))
    path = Line(_xz(start), _xz(o.bend)) + ThreePointArc(_xz(o.bend), _xz(mid), _xz(o.straight)) + Line(_xz(o.straight), _xz(end))
    shape = Circle(r)
    if teardrop:
        d = r / math.sqrt(2)
        shape += Polygon((-2 * d, 0), (-d, d), (-d, -d), align=None)
    return sweep(Plane(origin=_xz(start), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * shape, path=path)


def free_path(lay: M.Layout, n: int = 6) -> list[tuple[float, float, float]]:
    """Points along the middle of the carrier tube's free stretch, in the
    magazine: from the end of the bed on past the cassettes, around the turn,
    and to the guide, coming down (or up) evenly on the way."""
    o = lay.outlet
    x0, xt, r = lay.bed_x[1], lay.turn_x, o.turn_r
    flat = [(x0, 0.0), (xt, 0.0)] if o.lead > 1.0 else [(x0, 0.0)]
    flat += [(xt + r * math.sin(a), r * (1 - math.cos(a))) for a in (math.pi / 2 * i / n for i in range(1, n + 1))]
    flat.append((xt + r, o.entry[0]))
    gone, out = 0.0, []
    for i, (x, y) in enumerate(flat):
        gone += math.dist(flat[i - 1], (x, y)) if i else 0.0
        out.append((x, y, gone))
    return [(x, y, lay.tube_z - o.drop * d / gone) for x, y, d in out]


def outlet_run(lay: M.Layout, r: float = M.TUBE_OD / 2):
    """The last free stretch of the carrier tube, from its turn to the guide,
    and on through the guide to its end: in the guide's plane, as a solid bar."""
    o = lay.outlet
    start = (o.turn_r, lay.free_z(o.lead + o.turn_r * math.pi / 2))
    free = sweep(Plane(origin=_xz(start), z_dir=(1, 0, 0)) * Circle(r), path=Spline(_xz(start), _xz(o.entry), tangents=((1, 0, 0), (1, 0, 0))))
    return free + _bend(o, o.entry, o.tip, r)


def outlet_tube(lay: M.Layout, r: float = M.TUBE_OD / 2):
    """The carrier tube from the end of the bed to its end at the fly, in the magazine, as a solid bar (for the pictures)."""
    o = lay.outlet
    pts = free_path(lay)
    free = sweep(Plane(origin=pts[0], z_dir=(1, 0, 0)) * Circle(r), path=Spline(*pts, tangents=((1, 0, 0), (0, 1, 0))))
    return free + lay.outlet_at * _bend(o, o.entry, o.tip, r)


def guide_post(lay: M.Layout) -> tuple[float, float]:
    """(s, z) of the post that carries the outlet guide, in the guide's plane.  The guide turns about it."""
    o = lay.outlet
    return o.entry[0] + M.GUIDE_IN / 2, o.entry[1] - M.TUBE_OD / 2 - M.GUIDE_WALL - POST_TAB / 2


def guide_top(lay: M.Layout) -> float:
    """z of the highest point of the outlet guide: over the screw that holds the tube, or at the tube's way out."""
    o, hb = lay.outlet, M.TUBE_OD / 2 + M.GUIDE_WALL
    return max(o.entry[1] + M.TUBE_OD / 2 + GUIDE_BOSS, o.mouth[1] + hb * math.cos(o.angle))


@cached
def outlet_guide(lay: M.Layout):
    """In its own plane (x is s).  Printed lying on the side the post goes on, so the tube's way is a level hole."""
    o = lay.outlet
    r, hb = M.TUBE_OD / 2, M.TUBE_OD / 2 + M.GUIDE_WALL
    y0, y1 = GUIDE_Y
    (xe, zl), xa = o.entry, o.bend[0]
    # around the level stretch, with room above for the screw that holds the tube, and a tab below for the post
    z1 = zl + r + GUIDE_BOSS
    part = box(xe, xa, y0, y1, zl - hb - POST_TAB, z1)
    # around the bend and the straight stretch after it
    cx, cz = xa, zl + o.bend_r
    n = max(2, int(math.degrees(o.angle) / 2) + 1)
    turn = [o.angle * i / (n - 1) for i in range(n)]
    side = lambda rr: [(cx + rr * math.sin(a), cz - rr * math.cos(a)) for a in turn]  # noqa: E731
    nx, nz = math.sin(o.angle), -math.cos(o.angle)
    mouth = [(o.mouth[0] + hb * nx, o.mouth[1] + hb * nz), (o.mouth[0] - hb * nx, o.mouth[1] - hb * nz)]
    part += prism_xz([(xa - 1.0, zl - hb), *side(o.bend_r + hb), *mouth, *reversed(side(o.bend_r - hb)), (xa - 1.0, zl + hb)], y0, y1)
    # the tube, and the screw that holds it: its nut slides in from the side the part is printed on
    back = (xe - 1.0, zl)
    ahead = (o.mouth[0] + math.cos(o.angle), o.mouth[1] + math.sin(o.angle))
    part -= _bend(o, back, ahead, r + GUIDE_FIT, teardrop=True)
    xs, zn = xe + GUIDE_SCREW, zl + r + 1.6
    w = (S.M3_NUT_AF + 0.3) / 2
    part -= cyl_z(S.M3_R, zl, z1 + 1, x=xs) + box(xs - w, xs + w, -S.M3_NUT_CORNER, y1 + 1, zn, zn + S.M3_NUT_H + 0.4)
    # the post: its end lies against the side the part is printed on, and a screw through the tab goes into it
    xp, zp = guide_post(lay)
    part -= cyl_y(POST_SCREW_R, y0 - 1, y1 + 1, x=xp, z=zp) + cyl_y(POST_HEAD_R, y0 - 1, y1 - POST_UNDER, x=xp, z=zp)
    return part


CRADLES = tuple(f"cradle_{n}" for n in range(1, 6))
PRINT_UP = {"hanger": (0, 0, 1), **{n: (0, 0, 1) for n in CRADLES}, "tube_bed": (0, 0, 1), "locator": (0, 0, 1), "outlet_guide": (0, -1, 0)}


def part_names(lay: M.Layout) -> tuple[str, ...]:
    used = {f"cradle_{pl.set}" for pl in lay.places}
    return tuple(n for n in PRINT_UP if not n.startswith("cradle") or n in used)


def count(lay: M.Layout, name: str) -> int:
    """How many of a part one magazine needs."""
    if name == "hanger":
        return len(lay.places)
    return 2 if name.startswith("cradle") or name == "locator" else 1


def part(lay: M.Layout, name: str):
    if name.startswith("cradle"):
        return cradle(lay, int(name[-1]))
    return {"hanger": hanger, "tube_bed": tube_bed, "locator": locator, "outlet_guide": outlet_guide}[name](lay)
