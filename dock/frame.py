"""The printed parts of the magazine's frame (see :mod:`dock.magazine`).

* ``hanger``: screws to the back of a cassette's post, and ends in a dovetail.
* ``cradle_1`` to ``cradle_5``: screw to the frame's posts; a hanger drops into
  one from above.  The number is the set whose cassette goes there.
* ``tube_bed``: carries the carrier tube on the bar under it, and is the table
  that the needle clamps slide on, with a fence between each two.
* ``locator``: two of them, screwed to the rig's breadboard, take the ends of
  the frame's base, so that it comes back to the same place.

The hanger and cradles are modelled in the coordinates of the cassette that
hangs there (reference.py), the tube bed where it sits in the magazine, and the
locator with the end of its bar at the origin.
"""

from __future__ import annotations

import dataclasses

from cad_build.geom import box, cached_part, cyl_x, cyl_y, cyl_z, hex_y, prism_xy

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
    """x of the fences between the rows of needles."""
    xs = sorted(lay.row_x.values())
    return [(a + b) / 2 for a, b in zip(xs, xs[1:])]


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
            part += box(x - 1.0, x + 1.0, a, b, top, top + 5.0)
    part -= cyl_x(r + 0.1, x0 - 1, x1 + 1, z=zt)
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


CRADLES = tuple(f"cradle_{n}" for n in range(1, 6))
PRINT_UP = {"hanger": (0, 0, 1), **{n: (0, 0, 1) for n in CRADLES}, "tube_bed": (0, 0, 1), "locator": (0, 0, 1)}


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
    return {"hanger": hanger, "tube_bed": tube_bed, "locator": locator}[name](lay)
