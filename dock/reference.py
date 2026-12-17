"""Simplified models of everything that is bought or already on the rig.

Sizes were measured from the FreeCAD models in the ``11channel_olfactometer``
and ``6channel_quick_disconnect`` repos, moved to this project's coordinates
(see :mod:`dock.params`).  They are for pictures and clearance checks, not for
making anything.
"""

from __future__ import annotations

import math

from build123d import Circle, Plane, Pos, Spline, Torus, mirror, sweep
from cad_build.geom import box, cyl_x, cyl_y, cyl_z, hex_x, hex_y, hex_z, hexagon, prism_xy, prism_yz, revolve_rz

from .params import NUT_AF, NUT_H, PIN_HEAD_H, PIN_HEAD_R, PIN_LEN, PIN_R, PIN_THREAD_LEN, THREAD_R, Geometry

# 10-32 x 1/16 in barb fittings.  The plain one is McMaster 2974K123; the
# orifice (O'Keefe M-5-BR and so on) is 0.530 in long with the same 1/4 in hex.
BARB_HEX = 6.35
BARB_LEN = 8.4  # above the port
TUBE_R = 1.2


# ----------------------------------------------------------------------
# Dock hardware
# ----------------------------------------------------------------------
def block(g: Geometry, z0: float):
    """6-port junction block (5091K61) with its underside at z0."""
    b = g.p.block
    h = b.size / 2
    part = box(-b.length / 2, b.length / 2, -h, h, z0, z0 + b.size)
    for x in g.port_x:
        part -= cyl_z(1.9, z0 - 1, z0 + b.size + 1, x=x)
        part -= revolve_rz([(0, z0 - 0.01), (b.port_d / 2, z0 - 0.01), (1.9, z0 + 0.3), (0, z0 + 0.3)]).moved(Pos(x, 0, 0))
        top = z0 + b.size
        part -= revolve_rz([(0, top + 0.01), (b.port_d / 2, top + 0.01), (1.9, top - 0.3), (0, top - 0.3)]).moved(Pos(x, 0, 0))
    for s in (-1, 1):
        part -= cyl_y(b.mount_d / 2, -h - 1, h + 1, x=s * b.mount_x, z=z0 + h)
    return part


def fitting(orifice: bool = False):
    """Screw-to-barb fitting standing on z = 0, thread down."""
    bore = 0.6
    body = cyl_z(THREAD_R - 0.5, -3.2, 0.0) + hex_z(BARB_HEX, 0.0, 3.2)
    body += revolve_rz([(0, 3.2), (0.95, 3.2), (0.95, 6.4), (1.25, 6.4), (0.85, BARB_LEN), (0, BARB_LEN)])
    if not orifice:
        return body - cyl_z(bore, -4, BARB_LEN + 1)
    # the orifice itself is drawn about four times too wide, to be visible
    body += cyl_z(THREAD_R - 0.5, -5.06, -3.2)
    return body - cyl_z(bore, -6, -1.5) - cyl_z(0.2, -1.6, -0.9) - cyl_z(bore, -1.0, BARB_LEN + 1)


def oring(g: Geometry, x: float, shut: bool):
    """O-ring in the seal plate, squeezed to the plate's thickness if ``shut``."""
    s = g.p.seal
    r, c = (s.oring_id + s.oring_cs) / 2, s.oring_cs / 2
    if not shut:
        return Pos(x, 0, g.p.block.size + s.plate_t / 2) * Torus(r, c)
    h = s.plate_t / 2
    flat = (math.pi * c * c - math.pi * h * h) / (2 * h) / 2  # same area
    pts = [(r + flat + h * math.cos(math.radians(a)), h * math.sin(math.radians(a))) for a in range(-90, 91, 15)]
    pts += [(r - flat - h * math.cos(math.radians(a)), h * math.sin(math.radians(a))) for a in range(90, -91, -15)]
    return Pos(x, 0, g.p.block.size + h) * revolve_rz(pts)


def shoulder_screw(g: Geometry, side: int, z: float):
    x = g.x_out
    part = cyl_x(PIN_R, x, x + PIN_LEN, z=z) + cyl_x(PIN_HEAD_R, x + PIN_LEN, x + PIN_LEN + PIN_HEAD_H, z=z)
    part += cyl_x(THREAD_R, x - PIN_THREAD_LEN, x, z=z)
    part -= hex_x(3.2, x + PIN_LEN + PIN_HEAD_H - 2.5, x + PIN_LEN + PIN_HEAD_H + 1, z=z)
    return part if side > 0 else mirror(part, Plane.YZ)


def nut_x(g: Geometry, side: int, z: float):
    x0, x1 = sorted((side * (g.x_in + 0.5), side * (g.x_in + 0.5 + NUT_H)))
    pts = [(v, z + u) for u, v in hexagon(NUT_AF)]
    return prism_yz(pts, x0, x1) - cyl_x(THREAD_R, x0 - 1, x1 + 1, z=z)


def mount_screw(g: Geometry, side: int, z: float, length: float, nut_y: float):
    """10-32 screw from the front through a frame and its block, with its nut."""
    x, y = side * g.p.block.mount_x, g.y_front
    part = cyl_y(THREAD_R, y, y + length, x=x, z=z) + cyl_y(4.3, y - 3.0, y, x=x, z=z)
    part -= hex_y(3.9, y - 4, y - 1.0, x=x, z=z)
    return part + hex_y(NUT_AF, nut_y, nut_y + NUT_H, x=x, z=z)


def handle_screw(g: Geometry, side: int, y: float, z: float, length: float = 25.4):
    x = g.x_arm[1]
    part = cyl_x(THREAD_R, x - length, x, y=y, z=z) + cyl_x(4.3, x, x + 3.0, y=y, z=z)
    part -= hex_x(3.2, x + 1.0, x + 4, y=y, z=z)
    return part if side > 0 else mirror(part, Plane.YZ)


# ----------------------------------------------------------------------
# The 6-vial carrier
# ----------------------------------------------------------------------
Z0 = -224.2  # bottom of the carrier's model, below the block
VIAL_Y = -3.76
VIAL_PITCH = 29.4
EXTRUSION_Y = 22.44


def vial_x(n: int = 6) -> list[float]:
    return [(i - (n - 1) / 2) * VIAL_PITCH for i in range(n)]


def extrusion(z0: float, z1: float, y: float = EXTRUSION_Y):
    """20 mm aluminum extrusion, as drawn in the carrier's model."""
    q = [(5, -3.5), (5, 3.5), (7.5, 6), (9, 6), (9, 3), (10, 3), (10, 8.5), (8.5, 10), (3, 10), (3, 9), (6, 9), (6, 7.5), (3.5, 5)]
    q = q[1:]
    pts = q + [(-a, b) for a, b in reversed(q)] + [(-a, -b) for a, b in q] + [(a, -b) for a, b in reversed(q)]
    return prism_xy([(a, b + y) for a, b in pts], z0, z1) - cyl_z(2.25, z0 - 1, z1 + 1, y=y)


def block_mount():
    """The printed plate that already holds the block on the extrusion."""
    part = box(-50.8, 50.8, 7.94, 11.94, 0, 15.88) + box(-23, 23, 11.94, 14.5, 0, 15.88)
    part -= box(-10.2, 10.2, 12.2, 15, -1, 17)
    for s in (-1, 1):
        part -= cyl_y(2.81, 7, 15, x=s * 44.45, z=7.94)
    return part


def vial_holder():
    z0, z1 = Z0 + 12.7, Z0 + 31.2
    part = box(-89.2, 89.2, VIAL_Y - 15.7, VIAL_Y + 15.7, z0, z1)
    for x in vial_x():
        part -= cyl_z(14.0, z0 + 1.5, z1 + 1, x=x, y=VIAL_Y)
    return part


def vial(x: float):
    """Glass, with a shoulder and neck."""
    z = Z0 + 14.2
    return Pos(x, VIAL_Y, z) * revolve_rz([(0, 0), (13.7, 0), (13.7, 39), (10.2, 44), (10.2, 47.1), (0, 47.1)])


def cap(x: float):
    z = Z0 + 14.2
    return cyl_z(12.25, z + 47.13, z + 58.93, x=x, y=VIAL_Y)


# The input needle goes into the cap 6 mm off centre, and the outlet needle on
# the other side.
IN_X, OUT_X = 6.0, -6.0
# The filter is a 3 mL syringe of charcoal, its tip on the hub of that needle;
# a second needle through the syringe's stopper has its hub on top, 168 mm
# above the vial's bottom (read off the calipers in the photos of December 2026).
FILTER_TOP = Z0 + 14.2 + 145.0  # the top of the syringe
IN_TOP = Z0 + 14.2 + 180.0  # the hub's rim is 12 below this


def needles(x: float, tip: bool = True):
    """The needle into the vial, and the hub on top of the filter (with the
    needle that the 11-channel model has there, if ``tip``)."""
    z = Z0 + 14.2
    part = cyl_z(0.83, z + 34, z + 60, x=x + IN_X, y=VIAL_Y) + cyl_z(2.8, z + 60, z + 77, x=x + IN_X, y=VIAL_Y)
    part += cyl_z(2.8, FILTER_TOP, IN_TOP - 12, x=x + IN_X, y=VIAL_Y)
    if tip:
        part += cyl_z(0.83, IN_TOP - 12, IN_TOP, x=x + IN_X, y=VIAL_Y)
    return part


def outlet_needle(x: float):
    z = Z0 + 14.2
    return cyl_z(0.83, z + 34, z + 72, x=x + OUT_X, y=VIAL_Y)


def air_filter(x: float):
    z = Z0 + 14.2
    c = x + IN_X
    barrel = cyl_z(2.2, z + 77, z + 82, x=c, y=VIAL_Y) + cyl_z(5.5, z + 82, FILTER_TOP - 2.0, x=c, y=VIAL_Y)
    return barrel + box(c - 12.0, c + 12.0, VIAL_Y - 6.5, VIAL_Y + 6.5, FILTER_TOP - 2.0, FILTER_TOP)  # with its flange


def tube(points, start, end, r: float = TUBE_R):
    """Round tube along a spline, leaving and arriving in the given directions."""
    path = Spline(*points, tangents=(start, end))
    return sweep(Plane(origin=points[0], z_dir=start) * Circle(r), path=path)


def carrier_tube(g: Geometry, i: int):
    """From a barb under the carrier's block down to the needle of vial i."""
    x0, x1 = g.port_x[i], vial_x()[i] + IN_X
    return tube([(x0, 0, -4.0), (x1, VIAL_Y, IN_TOP - 6)], (0, 0, -1), (0, 0, -1))


# ----------------------------------------------------------------------
# Valve manifold (Clippard 15482-12): 12 valves, outlets in two rows of six
# ----------------------------------------------------------------------
MAN_L, MAN_W, MAN_H = 141.66, 22.2, 15.88
MAN_PORT_X = [11.27 + 23.8 * i - MAN_L / 2 for i in range(6)]
MAN_ROW = 7.95 / 2
MAN_AXIS = 11.1  # height of the supply bore and its 1/8 NPT end ports


def manifold(g: Geometry, z: float, y: float):
    """Outlet ports facing down at height z, one row in front and one behind."""
    part = box(-MAN_L / 2, MAN_L / 2, y - MAN_H / 2, y + MAN_H / 2, z, z + MAN_W)
    part -= cyl_x(4.28, -MAN_L / 2 - 1, MAN_L / 2 + 1, y=y, z=z + MAN_AXIS)
    for x in MAN_PORT_X:
        for s in (-1, 1):
            part -= cyl_z(1.9, z - 1, z + 6, x=x, y=y + s * MAN_ROW)
    return part


def valve(x: float, side: int, z: float, y: float):
    """One valve, on the front (-1) or back (1) of the manifold."""
    a, b = sorted((y + side * (MAN_H / 2), y + side * (MAN_H / 2 + 43.6)))
    return cyl_y(11.0, a, b, x=x, z=z + MAN_AXIS)


def plug():
    """10-32 plug standing on z = 0, thread down."""
    return cyl_z(THREAD_R - 0.5, -3.2, 0.0) + hex_z(7.94, 0.0, 4.0)


# What screws into the manifold's ends.  Only sketches: none has been measured.
def _barb_x(x0: float, x1: float, y: float, z: float, r: float):
    """Barb fitting along X, its hex at x0 and its open end at x1."""
    s = 1 if x1 > x0 else -1
    a, b = sorted((x0, x0 + s * 6))
    c, d = sorted((x0, x1))
    return hex_x(12.7, a, b, y=y, z=z) + cyl_x(r, c, d, y=y, z=z)


def supply_end(z: float, y: float) -> dict:
    """Left end: a tee, with the air inlet in line and the pressure sensor on top."""
    x, zc = -MAN_L / 2, z + MAN_AXIS
    tee = cyl_x(5.0, x - 8, x, y=y, z=zc) + box(x - 24, x - 8, y - 7, y + 7, zc - 7, zc + 11)
    sensor = cyl_z(5.0, zc + 11, zc + 15, x=x - 16, y=y) + hex_z(19.0, zc + 15, zc + 22).moved(Pos(x - 16, y, 0))
    sensor += cyl_z(9.0, zc + 22, zc + 48, x=x - 16, y=y)
    return {"tee": tee, "inlet_barb": _barb_x(x - 24, x - 42, y, zc, 2.2), "sensor": sensor}


def regulator_end(z: float, y: float) -> dict:
    """Right end: nipple, back-pressure regulator, and the barb of the carrier line."""
    x, zc = MAN_L / 2, z + MAN_AXIS
    body = cyl_z(13.0, zc - 9, zc + 18, x=x + 18, y=y) + cyl_z(9.0, zc + 18, zc + 36, x=x + 18, y=y)
    return {"nipple": cyl_x(5.0, x, x + 8, y=y, z=zc), "regulator": body, "carrier_barb": _barb_x(x + 30, x + 54, y, zc, 3.6)}


# ----------------------------------------------------------------------
# The pinch selector (see :mod:`dock.selector` for its coordinates).  ``sg`` is
# a :class:`dock.selector.Geometry`.
# ----------------------------------------------------------------------
def hex_shaft(sg):
    """The steel shaft, on its own axis, from the bush to the coupler."""
    af = sg.p.selector.shaft_af
    return prism_yz([(v, u) for u, v in hexagon(af)], sg.x_socket + 0.3, sg.x1 + 0.7)


def spring(sg, lift: float = 0.0):
    """One spring at x = y = 0, with its bar lifted this far."""
    od = sg.p.spring.od
    z0, z1 = sg.z_bar_top + lift, sg.z_seat
    return cyl_z(od / 2, z0, z1) - cyl_z(od / 2 - 0.8, z0 - 1, z1 + 1)


def pinch_tube(sg, gap: float, reach: float = 34.0, reach_in: float | None = None):
    """A tube along Y at x = 0, lying on z = 0, squeezed to ``gap`` under the bar.

    It reaches ``reach`` from the shaft at its outlet, and ``reach_in`` at its inlet."""
    t = sg.p.tube
    r = t.od / 2
    gap = min(gap, t.od)
    # as wide as it has to be for its wall to stay as long as it is
    w = t.od + (sg.flat_w - t.od) * (t.od - gap) / (t.od - sg.wall2)
    part = cyl_y(r, -(reach if reach_in is None else reach_in), -4.0, z=r) + cyl_y(r, 4.0, reach, z=r)
    return part + box(-w / 2, w / 2, -4.0, 4.0, 0.0, gap)


def nema17(sg):
    """The stepper on the selector's plate, with its shaft on the selector's axis."""
    m, zs = sg.p.motor, sg.zs
    h = m.face / 2
    body = box(sg.x_end, sg.x_end + m.length, -h, h, zs - h, zs + h)
    body += cyl_x(m.pilot_d / 2, sg.x_end - 2.0, sg.x_end, z=zs)
    for sy in (-1, 1):
        for sz in (-1, 1):
            body -= cyl_x(1.5, sg.x_end - 1, sg.x_end + 4.5, y=sy * m.holes / 2, z=zs + sz * m.holes / 2)
    shaft = cyl_x(m.shaft_d / 2, sg.x_end - m.shaft_len, sg.x_end - 2.0, z=zs)
    if m.flat > 0:  # below, with the selector's shaft at 0 degrees
        shaft -= box(sg.x_end - m.shaft_len - 1, sg.x_end - 5.0, -m.shaft_d, m.shaft_d, zs - m.shaft_d, zs - m.shaft_d / 2 + m.flat)
    return body, shaft


def encoder_board(sg):
    """AS5600 board in the cap, its chip facing the magnet."""
    e, zs = sg.p.encoder, sg.zs
    b = e.board / 2
    board = box(sg.x_cap, sg.x_board, -b, b, zs - b, zs + b)
    return board + box(sg.x_board, sg.x_board + e.chip_h, -2.5, 2.5, zs - 2.0, zs + 2.0)


def magnet(sg):
    """On the shaft's axis, in the end of the bush."""
    e = sg.p.encoder
    return cyl_x(e.magnet_d / 2, sg.x_magnet, sg.x_magnet + e.magnet_t)


def m3_screw(length: float):
    """Socket head screw pointing down, the underside of its head on z = 0."""
    return cyl_z(1.5, -length, 0.0) + cyl_z(2.75, 0.0, 3.0) - hex_z(2.5, 1.0, 4.0)


def m3_set_screw(length: float):
    """Headless screw pointing up, its lower end on z = 0."""
    return cyl_z(1.5, 0.0, length) - hex_z(1.5, -1, 2.0)


def m3_nut():
    """Nut on a vertical screw, centred on the origin."""
    return hex_z(5.5, -1.2, 1.2) - cyl_z(1.5, -2, 2)


# box and the cylinders are also used through this module by assembly.py
def rail(x0: float, x1: float, y: float, z_top: float):
    """20 mm extrusion along X, drawn as a plain bar with its slot on top."""
    return box(x0, x1, y - 10, y + 10, z_top - 20, z_top) - box(x0 - 1, x1 + 1, y - 3.1, y + 3.1, z_top - 6, z_top + 1)


def tee(sg, x: float, z: float):
    """A barbed tee behind the tee rack, its branch in the hole at (x, z).
    Sizes from the drawing of Value Plastics T210."""
    y = sg.rack_y - 3.0 - 4.5
    return cyl_x(1.4, x - 6.3, x + 6.3, y=y, z=z) + cyl_y(1.4, y, y + 4.0, x=x, z=z) + box(x - 2.0, x + 2.0, y - 2.0, y + 2.0, z - 2.0, z + 2.0)


def header(sg, i: int):
    """The tube of line i behind the tee rack, from its first branch to its last."""
    x0, x1 = sg.bay_x[0] + sg.tube_dx[i], sg.bay_x[-1] + sg.tube_dx[i]
    y, z, r = sg.rack_y - 3.0 - 4.5, sg.rack_z[i], sg.p.tube.od / 2
    return cyl_x(r, x0 - 40.0, x1, y=y, z=z)


def branch(sg, x: float, z: float):
    """The tube from a hole in the tee rack down to its window in the selector."""
    r = sg.p.tube.od / 2
    return tube([(x, sg.rack_y - 6.0, z), (x, -sg.yo - 2.0, r)], (0, 1, 0), (0, 1, 0), r)


def bar(b):
    """A piece of 20 mm extrusion (a :class:`dock.magazine.Bar`), drawn with a groove along each side."""
    x0, x1, y0, y1, z0, z1 = b.box
    part = box(*b.box)
    g, d = 3.1, 1.5
    if b.axis == "x":
        ym, zm = (y0 + y1) / 2, (z0 + z1) / 2
        cuts = [(x0 - 1, x1 + 1, ym - g, ym + g, z1 - d, z1 + 1), (x0 - 1, x1 + 1, ym - g, ym + g, z0 - 1, z0 + d), (x0 - 1, x1 + 1, y0 - 1, y0 + d, zm - g, zm + g), (x0 - 1, x1 + 1, y1 - d, y1 + 1, zm - g, zm + g)]
    elif b.axis == "y":
        xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
        cuts = [(xm - g, xm + g, y0 - 1, y1 + 1, z1 - d, z1 + 1), (xm - g, xm + g, y0 - 1, y1 + 1, z0 - 1, z0 + d), (x0 - 1, x0 + d, y0 - 1, y1 + 1, zm - g, zm + g), (x1 - d, x1 + 1, y0 - 1, y1 + 1, zm - g, zm + g)]
    else:
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        cuts = [(xm - g, xm + g, y0 - 1, y0 + d, z0 - 1, z1 + 1), (xm - g, xm + g, y1 - d, y1 + 1, z0 - 1, z1 + 1), (x0 - 1, x0 + d, ym - g, ym + g, z0 - 1, z1 + 1), (x1 - d, x1 + 1, ym - g, ym + g, z0 - 1, z1 + 1)]
    for c in cuts:
        part -= box(*c)
    return part
