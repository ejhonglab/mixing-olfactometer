"""A sketch of vials with septa, pierced by needles on a bar (septum_vials.md).

It shows how the three ways of connecting such vials would look on a 6-vial
cassette, with the parts of that note's test 1: open-top caps with a septum,
and Hamilton needles of 2 in with metal hubs.  Nothing here is printed or
exported, and nothing is sized for strength.  A hub lies in a slot that is
open to the front, under a strip that is screwed on over its rim; what pushes
the bar down by hand (a lever or a screw) is not worked out.  Sizes that were
not measured are marked as guesses.

1. Inlet needles in a bar; every odor keeps its own outlet needle and tube.
2. Both needles in the bar, with outlet tubes of equal length.
3. Outlet needles that end in the carrier tube, which the bar carries.

In all three, a bar slides on the cassette's post as the filter bar does, and
a plate over the caps holds the vials down when the needles are pulled out.
Clean air and what carries it are drawn blue, odor and what carries it orange.
In 1 and 2 the outlet tubes end as they do now: on needles in a clamp, pushed
into the side of the carrier tube.  Where that tube is drawn, above the
cassette, is arbitrary, and the outlet tubes are drawn shorter than their
300 mm.  Modelled in the cassette's coordinates (reference.py).

``steps`` lists what is moved to load a cassette, and septum_pictures.py draws
them (``make sketch``).
"""

from __future__ import annotations

import functools
from dataclasses import dataclass

from build123d import Pos
from cad_build.geom import box, cyl_x, cyl_y, cyl_z, prism_yz, revolve_rz

from . import assembly as A
from . import magazine as M
from . import reference as ref
from .assembly import Placed

A.PALETTE.update({
    "septum": (0.85, 0.40, 0.32),
    "liquid": (0.95, 0.85, 0.45),
    "white_cap": (0.95, 0.95, 0.92),
    "needle_bar": (0.95, 0.80, 0.25),
    "keeper": (0.80, 0.62, 0.15),
    "hold_down": (0.55, 0.72, 0.58),
    "air": (0.22, 0.50, 0.85),
    "wash": (0.55, 0.78, 0.95),
    "odor": (0.93, 0.50, 0.15),
})

ZB = ref.Z0 + 14.2  # the vials' bottoms; heights below are above this
Y = ref.VIAL_Y

# The vial (as reference.vial, but hollow) and its cap: Wheaton W240844,
# 22-400, with a septum of 1.5 mm.  The hole in the cap is a guess.
WALL = 1.2
NECK_R = 7.8  # inside
GLASS_TOP = 55.9
CAP_R, CAP_Z0, CAP_Z1 = 12.25, 47.13, 58.93  # as reference.cap
CAP_TOP = 1.5  # plastic over the septum
HOLE_D = 12.0  # GUESS: measure a cap
SEPTUM_R, SEPTUM_T = 11.0, 1.5
LIQUID = 4.0  # depth of 2 mL

# The needles: Hamilton, metal hub, 2 in (90018 and 90020, or 7729-10 and -09).
# The inlet one is behind the vial's middle, towards the post, and the outlet
# one in front, where a hand and the outlet tubes can get at it.
DY = 4.0
OD = {18: 1.27, 20: 0.91, 22: 0.72}
IN_GAUGE, OUT_GAUGE = 20, 18
NEEDLE = 50.8
HUB_R, HUB_L, RIM_R, RIM = 3.2, 13.0, 3.9, 2.0  # GUESS: measure a hub
FITTING_R, FITTING_L = 2.8, 12.0  # male luer to a barb, on each hub
IN_TIP = 34.0  # where the needle of a top ends now (reference.needles)
OUT_TIP = 50.0  # 4 mm under the septum
IN_TUBE_R, OUT_TUBE_R = 1.6, 1.2

# Designs 1 and 2: the carrier tube with the needle clamp the lab uses now
# (6channel_quick_disconnect), drawn above the cassette and a little in front,
# where it hides nothing.
CARRIER_Y, CARRIER_Z = Y - 55.0, 225.0
CLAMP_NEEDLE_R = 0.83  # 16 gauge
CLAMP_PITCH = 5.0
CLAMP_GAP = 2.0  # from the carrier tube to the clamp
CLAMP_TAIL = 8.0  # of a needle behind its clamp, with the tube pushed over it

# Design 3: a plain 18 gauge tube from the headspace into the carrier tube.
# 70 mm, not the note's 60, so that the carrier tube clears the inlet hubs'
# fittings.
CARRIER_NEEDLE = 70.0
INTO_BORE = 1.5

# The bar and the plate (sketched)
TIER = 9.0  # of plastic under a row of hubs' rims
KEEPER = 2.5  # the strip over the rims, which pushes the needles down
FRONT = 5.5  # of a tier, in front of its hubs
SADDLE_T, LIP = 4.0, 3.0
PLATE_T, PLATE_GAP = 3.0, 1.0  # the plate that holds the vials down, and its distance from the caps
GUIDE_R = 1.6  # its holes for the needles
Y_BACK = ref.EXTRUSION_Y - 10.0 - 0.3  # against the front of the cassette's post
POST_TOP = 190.0

Z_IN_HUB = IN_TIP + NEEDLE
Z_OUT_HUB = OUT_TIP + NEEDLE
Z_PLATE = CAP_Z1 + PLATE_GAP
# How far the bar is lifted to take the needles out of the vials and the plate,
# and the plate to take out a vial (its holder is 17 mm deep).
STROKE = Z_PLATE + PLATE_T + 1.0 - IN_TIP
PLATE_LIFT = 22.0
HOLDER_DEPTH = 17.0  # of a vial in its holder (reference.vial_holder)
Z_CARRIER = OUT_TIP + CARRIER_NEEDLE - INTO_BORE + M.TUBE_BORE / 2


def _sum(shapes):
    return functools.reduce(lambda a, b: a + b, list(shapes))


def vial_x(lines: int = 6) -> list[float]:
    return ref.vial_x()[:lines]


def _span(lines: int) -> tuple[float, float]:
    xs = vial_x(lines)
    return xs[0] - 13.0, xs[-1] + 13.0


def _webs(lines: int) -> list[float]:
    """Where a bar has plastic between its two rows: between vials, but not at the saddle's bolt, and at both ends."""
    xs = vial_x(lines)
    x0, x1 = _span(lines)
    return [x0 + 1.5, x1 - 1.5] + [m for m in ((a + b) / 2 for a, b in zip(xs, xs[1:])) if abs(m) > 8.0]


# ----------------------------------------------------------------------
# Bought parts
# ----------------------------------------------------------------------
def glass(x: float, y: float = Y):
    outer = [(0, 0), (13.7, 0), (13.7, 39), (10.2, 44), (10.2, GLASS_TOP)]
    inner = [(NECK_R, GLASS_TOP), (NECK_R, 44.5), (13.7 - WALL, 39.5), (13.7 - WALL, WALL + 0.3), (0, WALL + 0.3)]
    return Pos(x, y, ZB) * revolve_rz(outer + inner)


def liquid(x: float, y: float = Y):
    return cyl_z(13.7 - WALL - 0.05, ZB + WALL + 0.35, ZB + WALL + 0.3 + LIQUID, x=x, y=y)


def cap(x: float, y: float = Y):
    """An open-top cap: a ring with a hole over the septum."""
    r = SEPTUM_R + 0.1
    z = CAP_Z1 - CAP_TOP
    return Pos(x, y, ZB) * revolve_rz([(CAP_R, CAP_Z0), (CAP_R, CAP_Z1), (HOLE_D / 2, CAP_Z1), (HOLE_D / 2, z), (r, z), (r, CAP_Z0)])


def septum(x: float, y: float = Y):
    z = ZB + CAP_Z1 - CAP_TOP
    return cyl_z(SEPTUM_R, z - SEPTUM_T, z, x=x, y=y)


def funnel(x: float, y: float, z: float, thick: float):
    """What to cut from a plate of ``thick`` whose underside is at ``z``, for a needle to find its way through."""
    return Pos(x, y, z) * revolve_rz([(0, -0.1), (GUIDE_R, -0.1), (GUIDE_R, thick - 1.2), (GUIDE_R + 1.2, thick + 0.1), (0, thick + 0.1)])


def needle(x: float, y: float, tip: float, gauge: int):
    """A needle with a metal hub, its tip ``tip`` above the vial's bottom."""
    z = ZB + tip + NEEDLE
    return cyl_z(OD[gauge] / 2, ZB + tip, z + 0.5, x=x, y=y) + cyl_z(HUB_R, z, z + HUB_L, x=x, y=y) + cyl_z(RIM_R, z + HUB_L - RIM, z + HUB_L, x=x, y=y)


def fitting(x: float, y: float, tip: float):
    z = ZB + tip + NEEDLE + HUB_L
    return cyl_z(FITTING_R, z, z + FITTING_L, x=x, y=y)


def inlet_tube(x: float, length: float = 45.0):
    """The soft tube from the selector, of which only the end is drawn."""
    z = ZB + Z_IN_HUB + HUB_L + FITTING_L
    return cyl_z(IN_TUBE_R, z, z + length, x=x, y=Y + DY)


def clamp_x(lines: int = 6) -> list[float]:
    """Where the clamp's needles are along the carrier tube."""
    return [(i - (lines - 1) / 2) * CLAMP_PITCH for i in range(lines)]


def _clamp_y() -> tuple[float, float]:
    y = CARRIER_Y + M.TUBE_OD / 2 + CLAMP_GAP
    return y, y + M.CLAMP[1]


def clamp(lines: int = 6):
    along, _, thick = M.CLAMP
    y0, y1 = _clamp_y()
    z = ZB + CARRIER_Z
    part = box(-along / 2, along / 2, y0, y1, z - thick / 2, z + thick / 2)
    return part - _sum(cyl_y(CLAMP_NEEDLE_R + 0.05, y0 - 1, y1 + 1, x=x, z=z) for x in clamp_x(lines))


def clamp_needle(x: float):
    """A needle of the clamp, from inside the carrier tube's bore to behind the clamp."""
    return cyl_y(CLAMP_NEEDLE_R, CARRIER_Y + M.TUBE_BORE / 2 - INTO_BORE, _clamp_y()[1] + CLAMP_TAIL, x=x, z=ZB + CARRIER_Z)


def side_carrier(lines: int = 6):
    """The carrier tube of designs 1 and 2, with a hole in its side for each needle of the clamp."""
    z = ZB + CARRIER_Z
    part = cyl_x(M.TUBE_OD / 2, -70.0, 140.0, y=CARRIER_Y, z=z) - cyl_x(M.TUBE_BORE / 2, -71.0, 141.0, y=CARRIER_Y, z=z)
    return part - _sum(cyl_y(CLAMP_NEEDLE_R + 0.05, CARRIER_Y, CARRIER_Y + M.TUBE_OD, x=x, z=z) for x in clamp_x(lines))


def outlet_tube(x: float, to_x: float, up: float = 0.0):
    """An odor's PTFE tube, from the fitting on its outlet needle (lifted by ``up``) to its needle in the clamp."""
    start = (x, Y - DY, ZB + Z_OUT_HUB + HUB_L + FITTING_L + up)
    end = (to_x, _clamp_y()[1], ZB + CARRIER_Z)
    return ref.tube([start, end], (0, 0, 1), (0, -1, 0), OUT_TUBE_R) - cyl_y(CLAMP_NEEDLE_R, end[1] - 1, end[1] + CLAMP_TAIL + 1, x=to_x, z=end[2])


def carrier_needle(x: float):
    return cyl_z(OD[OUT_GAUGE] / 2, ZB + OUT_TIP, ZB + OUT_TIP + CARRIER_NEEDLE, x=x, y=Y - DY)


def carrier_tube(lines: int):
    """The carrier tube of design 3, over the vials, with a hole underneath for each outlet needle."""
    x0, x1 = _span(lines)
    y, z = Y - DY, ZB + Z_CARRIER
    part = cyl_x(M.TUBE_OD / 2, x0 - 25.0, x1 + 60.0, y=y, z=z) - cyl_x(M.TUBE_BORE / 2, x0 - 26.0, x1 + 61.0, y=y, z=z)
    return part - _sum(cyl_z(OD[OUT_GAUGE] / 2 + 0.05, z - M.TUBE_OD, z, x=x, y=y) for x in vial_x(lines))


# ----------------------------------------------------------------------
# Sketched parts
# ----------------------------------------------------------------------
def _saddle(z: tuple[float, float, float]):
    """On the front of the cassette's post, as the filter bar's: from z[0] to z[1], with its bolt at z[2]."""
    w = 10.0 + 0.3
    z0, z1 = ZB + z[0], ZB + z[1]
    part = box(-w - LIP, w + LIP, Y_BACK - SADDLE_T, Y_BACK, z0, z1)
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w + LIP)))
        part += box(a, b, Y_BACK, Y_BACK + 6.0, z0, z1)
    return part - cyl_y(2.75, Y_BACK - SADDLE_T - 1, Y_BACK + 1, z=ZB + z[2])


def bolt(z: tuple[float, float, float]):
    """The T-bolt and wing nut that lock a saddle."""
    y = Y_BACK - SADDLE_T
    return cyl_y(2.5, y - 9.0, Y_BACK + 4.0, z=ZB + z[2]) + box(-6.0, 6.0, y - 9.0, y - 5.0, ZB + z[2] - 3.0, ZB + z[2] + 3.0)


def _slot(x: float, y: float, r: float, z0: float, z1: float):
    """A slot for a hub or its fitting, open to the front: a needle goes in from there, and the
    bar of design 1 can pass the outlet needles that stand in front of its own."""
    return cyl_z(r, z0, z1, x=x, y=y) + box(x - r, x + r, y - FRONT - 1, y, z0, z1)


def _tier(lines: int, y: float, y_back: float, hub: float):
    """Plastic under the rims of a row of hubs, which lifts the needles."""
    x0, x1 = _span(lines)
    z = ZB + hub
    part = box(x0, x1, y - FRONT, y_back, z + HUB_L - RIM - TIER, z + HUB_L - RIM)
    return part - _sum(_slot(x, y, HUB_R + 0.2, z - 1, z + HUB_L) for x in vial_x(lines))


def keeper(lines: int, y: float, hub: float):
    """The strip over a row of hubs' rims, which pushes the needles down."""
    x0, x1 = _span(lines)
    z = ZB + hub + HUB_L
    part = box(x0, x1, y - FRONT, y + FRONT, z, z + KEEPER)
    return part - _sum(_slot(x, y, FITTING_R + 0.3, z - 1, z + KEEPER + 1) for x in vial_x(lines))


# The saddles: bottom, top, and where the bolt is.  The bar's bolt is above
# the strip over the inlet hubs.
Z_KEPT = Z_IN_HUB + HUB_L + KEEPER
BAR_Z = (Z_IN_HUB - 6.0, Z_KEPT + 16.0, Z_KEPT + 6.0)
PLATE_Z = (Z_PLATE, Z_PLATE + 16.0, Z_PLATE + 11.0)


def needle_bar(design: int, lines: int = 6, saddle: bool = True):
    """The bar that carries the needles: one row of hubs, two, or one and the carrier tube.

    Without its ``saddle`` it is as deep behind the inlet needles as in front
    of them, to hang under a plate next to other bars (septum_stage.py)."""
    low = ZB + Z_IN_HUB + HUB_L - RIM - TIER
    y_in = Y + DY - FRONT  # the front of the inlet hubs' row
    part = _tier(lines, Y + DY, Y_BACK if saddle else Y + DY + FRONT, Z_IN_HUB)
    if saddle:
        part += _saddle(BAR_Z)
    if design == 2:  # a second row, in front and higher, for the outlet needles' hubs
        y = Y - DY
        x0, x1 = _span(lines)
        z = ZB + Z_OUT_HUB + HUB_L - RIM
        front = box(x0, x1, y - FRONT, y + HUB_R + 1.2, z - TIER, z)
        part += front - _sum(_slot(x, y, HUB_R + 0.2, z - HUB_L, z + RIM) for x in vial_x(lines))
        part += _sum(box(x - 1.5, x + 1.5, y - FRONT, y_in + 0.01, low, z - TIER + 0.01) for x in _webs(lines))
    if design == 3:  # arms that carry the carrier tube, around the strip over the inlet hubs
        y, z = Y - DY, ZB + Z_CARRIER
        r = M.TUBE_OD / 2
        over = ZB + Z_KEPT + 1.0
        arm = [(y - r - 4.0, low), (y_in + 0.01, low), (y_in + 0.01, over), (y + r + 4.0, over), (y + r + 4.0, z + r + 4.0), (y - r - 4.0, z + r + 4.0)]
        part += _sum(prism_yz(arm, x - 2.0, x + 2.0) for x in _webs(lines)) - cyl_x(r + 0.15, -500, 500, y=y, z=z)
    return part


def hold_down(lines: int = 6):
    """The plate over the caps: it guides the needles, and holds the vials down as they leave."""
    x0, x1 = _span(lines)
    z = ZB + Z_PLATE
    part = box(x0, x1, Y - 12.5, Y_BACK, z, z + PLATE_T)
    for x in vial_x(lines):
        for y in (Y + DY, Y - DY):  # a funnel for each needle
            part -= funnel(x, y, z, PLATE_T)
    return part + _saddle(PLATE_Z)


# ----------------------------------------------------------------------
# Placed as in use
# ----------------------------------------------------------------------
def row(lines: int = 6, y: float = Y, name: str = "", wash: bool = False) -> list[Placed]:
    """A row of capped vials at ``y``: of odors, or (``wash``) clean and empty, to flush the needles in."""
    xs = vial_x(lines)
    out = [
        Placed(f"vials{name}", _sum(glass(x, y) for x in xs), "glass", ""),
        Placed(f"caps{name}", _sum(cap(x, y) for x in xs), "wash" if wash else "white_cap", ""),
        Placed(f"septa{name}", _sum(septum(x, y) for x in xs), "septum", ""),
    ]
    return out if wash else out + [Placed(f"liquid{name}", _sum(liquid(x, y) for x in xs), "liquid", "")]


def head(design: int, lines: int = 6, saddle: bool = True) -> list[Placed]:
    """The bar and everything it carries, where its needles are in the vials."""
    if design not in (1, 2, 3):
        raise ValueError(f"design {design}: 1, 2 or 3")
    xs = vial_x(lines)
    yi, yo = Y + DY, Y - DY
    out = [Placed("needle_bar", needle_bar(design, lines, saddle), "needle_bar", "")]
    if saddle:
        out.append(Placed("needle_bar_bolt", bolt(BAR_Z), "steel", ""))
    out += [
        Placed("inlet_keeper", keeper(lines, yi, Z_IN_HUB), "keeper", ""),
        Placed("inlet_needles", _sum(needle(x, yi, IN_TIP, IN_GAUGE) for x in xs), "steel", ""),
        Placed("inlet_fittings", _sum(fitting(x, yi, IN_TIP) for x in xs), "air", ""),
        Placed("inlet_tubes", _sum(inlet_tube(x) for x in xs), "air", ""),
    ]
    if design == 2:
        out += outlet_needles(lines) + [Placed("outlet_keeper", keeper(lines, yo, Z_OUT_HUB), "keeper", "")]
    if design == 3:
        out += [Placed("outlet_needles", _sum(carrier_needle(x) for x in xs), "steel", ""), Placed("carrier_tube", carrier_tube(lines), "odor", "")]
    return out


def outlet_needles(lines: int = 6) -> list[Placed]:
    """The needles with hubs that take odor out of the vials, in designs 1 and 2."""
    xs = vial_x(lines)
    return [
        Placed("outlet_needles", _sum(needle(x, Y - DY, OUT_TIP, OUT_GAUGE) for x in xs), "steel", ""),
        Placed("outlet_fittings", _sum(fitting(x, Y - DY, OUT_TIP) for x in xs), "odor", ""),
    ]


def outlet_lines(lines: int = 6, up: float = 0.0) -> list[Placed]:
    """From the outlet needles (lifted by ``up``) to the carrier tube, in designs 1 and 2: tubes, and the clamp with its needles."""
    return [
        Placed("outlet_tubes", _sum(outlet_tube(x, n, up) for x, n in zip(vial_x(lines), clamp_x(lines))), "odor", ""),
        Placed("clamp", clamp(lines), "lever", ""),
        Placed("clamp_needles", _sum(clamp_needle(n) for n in clamp_x(lines)), "steel", ""),
    ]


def items(design: int, lines: int = 6, lift: float = 0.0, plate_lift: float = 0.0, outlets: bool = True) -> list[Placed]:
    """A cassette of septum vials with the bar of ``design`` (1, 2 or 3), moved by hand.

    Args:
        lift: how far the bar is above where its needles are in the vials
        plate_lift: how far the plate over the caps is lifted, and the bar with it
        outlets: in design 1, whether the odors' own outlet needles, tubes and
            clamp are there yet
    """
    up = lift + plate_lift
    bar = [p.moved(z=up) for p in head(design, lines)]
    plate = [Placed("hold_down", hold_down(lines), "hold_down", ""), Placed("hold_down_bolt", bolt(PLATE_Z), "steel", "")]
    still = [Placed("holder", ref.vial_holder(), "existing", ""), Placed("post", ref.extrusion(ref.Z0 + 12.7, ZB + POST_TOP), "extrusion", "")] + row(lines)
    if design != 3:
        still.append(Placed("carrier_tube", side_carrier(lines), "odor", ""))
        if design == 1 and outlets:  # put in by hand, and not lifted with the bar
            still += outlet_needles(lines) + outlet_lines(lines)
        if design == 2:
            still += outlet_lines(lines, up)
    return still + [p.moved(z=plate_lift) for p in plate] + bar


# ----------------------------------------------------------------------
# What is moved to load a cassette
# ----------------------------------------------------------------------
TITLE = {
    1: "Design 1: inlet needles in a bar, and an outlet needle and tube per odor",
    2: "Design 2: inlet and outlet needles in the bar",
    3: "Design 3: outlet needles that end in the carrier tube, which the bar carries",
}


@dataclass(frozen=True)
class Step:
    """One pose of loading a cassette: what was just done, and where things are (arguments of ``items``)."""

    text: str
    lift: float = 0.0
    plate_lift: float = 0.0
    outlets: bool = True


def steps(design: int) -> list[Step]:
    """Loading a cassette, from open to connected.  Unloading is the same backwards."""
    opened = {
        1: "Bar and plate are up. Put in the six vials, capped, with septa.",
        2: "Bar and plate are up. Put in the six vials, capped, with septa.\nThe outlet tubes and their clamp stay on the rig.",
        3: "Bar and plate are up, and the carrier tube with them.\nPut in the six vials, capped, with septa.",
    }[design]
    down = {
        1: "Push the bar down: the six inlet needles go through the septa at once.",
        2: "Push the bar down: all twelve needles go through the septa at once.",
        3: "Push the bar down: the inlet needles, and the outlet needles\nin the carrier tube, go through the septa at once.",
    }[design]
    out = [Step(opened, STROKE, PLATE_LIFT, False), Step("Lower the plate onto the caps, and lock it.", STROKE, 0.0, False)]
    if design == 1:
        out.append(Step("By hand, as now: each odor's outlet needle through its septum (six),\nand the clamp with their other ends into the carrier tube.", STROKE))
    return out + [Step(down)]


def callouts(design: int, step: Step, lines: int = 6) -> list[tuple[str, tuple[float, float, float], str]]:
    """What to point out in a picture of ``step``: a text, the point it is about, and its colour."""
    xs = vial_x(lines)
    up = step.lift + step.plate_lift
    yi, yo = Y + DY, Y - DY
    x0, x1 = _span(lines)
    out = [
        ("inlets: clean air in,\none tube per valve", (xs[-1], yi, ZB + Z_IN_HUB + HUB_L + FITTING_L + 40.0 + up), "air"),
        ("bar, on the post", (x1, Y_BACK - 4.0, ZB + Z_IN_HUB + HUB_L - RIM - TIER / 2 + up), "ink"),
        ("plate: guides the needles,\nholds the vials down", (x1, Y, ZB + Z_PLATE + PLATE_T / 2 + step.plate_lift), "ink"),
        ("caps with septa", (xs[0] - CAP_R, Y, ZB + (CAP_Z0 + CAP_Z1) / 2), "ink"),
    ]
    if design == 3:
        out += [
            ("outlets: odor out, a needle\nstraight up into the carrier tube", (xs[0], yo, ZB + Z_IN_HUB + up), "odor"),
            ("carrier tube, to the fly", (x1 + 60.0, yo, ZB + Z_CARRIER + up), "odor"),
        ]
        return out
    out.append(("carrier tube, to the fly", (140.0, CARRIER_Y, ZB + CARRIER_Z), "odor"))
    if design == 2 or step.outlets:
        hub = ZB + Z_OUT_HUB + HUB_L + FITTING_L / 2 + (up if design == 2 else 0.0)
        own = "each odor's own" if design == 1 else "stay on the rig"
        out += [
            (f"outlets: odor out, a needle\nand a tube per vial ({own})", (xs[0], yo, hub), "odor"),
            ("needle clamp, as now:\nsix needles into the tube's side", (-M.CLAMP[0] / 2, _clamp_y()[0] + 5.0, ZB + CARRIER_Z), "ink"),
        ]
    return out


def clearances() -> dict[str, float]:
    """mm to spare where this sketch is tight; all have to be positive."""
    r_in, r_out = OD[IN_GAUGE] / 2, OD[OUT_GAUGE] / 2
    return {
        "needle to the edge of the cap's hole": HOLE_D / 2 - DY - max(r_in, r_out),
        "outlet needle to the inlet hubs' row": 2 * DY - FRONT - r_out,
        "inlet fitting to the outlet hubs' row": 2 * DY - (HUB_R + 1.2) - FITTING_R,
        "inlet needle's tip above the liquid": IN_TIP - WALL - 0.3 - LIQUID,
        "outlet needle's tip under the septum": CAP_Z1 - CAP_TOP - SEPTUM_T - OUT_TIP,
        "inlet tube to the strip over the outlet hubs": 2 * DY - FRONT - IN_TUBE_R,
        "carrier tube above the inlet fittings": Z_CARRIER - M.TUBE_OD / 2 - (Z_IN_HUB + HUB_L + FITTING_L),
        "carrier tube to the inlet tubes": 2 * DY - M.TUBE_OD / 2 - IN_TUBE_R,
        "bar's saddle above the plate's": BAR_Z[0] - PLATE_Z[1],
        "post above the lifted bar": POST_TOP - (BAR_Z[1] + STROKE + PLATE_LIFT),
        "lifted plate above a vial taken out of its holder": PLATE_LIFT - PLATE_GAP - HOLDER_DEPTH,
    }
