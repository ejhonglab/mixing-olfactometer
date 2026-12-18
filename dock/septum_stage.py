"""A sketch of a stage that changes sets of septum vials, and washes the needles, by itself.

The head of septum.py (design 2 or 3) is fixed: its needles, the tubes and
the carrier tube never move.  Under it, a tray holds a row of clean, empty
vials (the wash row) and a row of six vials for each set.  Two steppers move
the tray:

* one turns a leadscrew that slides the tray on two rods, to bring a row
  under the needles;
* one lifts the platform those rods are on, which pushes the row's septa
  onto the needles, and lowers it again.

A lid on the tray guides the needles and holds the vials down as the
needles leave.  The tray is loaded on the bench: vials in, lid on.

Design 1 cannot be changed over like this, as each of its outlet needles is
put into its vial by hand.

Like septum.py, this is a sketch to see how it could work: nothing here is
printed, exported or sized, the bought parts are plain shapes, and what holds
the carrier tube is not drawn.  It is drawn for one row of six vials per set.
Coordinates are the cassette's, with the row under the needles where the
cassette's vials are, when the tray is up.
"""

from __future__ import annotations

from dataclasses import dataclass

from cad_build.geom import box, cyl_y, cyl_z

from . import reference as ref
from . import septum as P
from .assembly import Placed

Y, ZB = P.Y, P.ZB

SETS = 3
ROWS = SETS + 1  # with the wash row, which is row 0, in front
ROW_PITCH = 34.0
DROP = P.STROKE + 2.0  # how far the platform comes down to free the needles
POCKET = 17.0  # depth of a vial in the tray, as in a cassette's holder

# The tray, its lid and what they ride on.  Heights are above the bottoms of
# the vials when the tray is up.
TRAY_X = 101.0  # half its length
EDGE = 8.0  # of the tray past its first and last row of vials
TRAY_Z = (-3.0, POCKET)
LID_POST_R, LID_POST_X = 4.0, 95.0
CARRIAGE_Z = (-9.0, -3.0)
ROD_X, ROD_R, AXIS_Z = 70.0, 4.0, -21.0  # the rods the tray slides on, and the leadscrew between them
PLATFORM_X, PLATFORM_Y, PLATFORM_Z = 120.0, 140.0, (-42.0, -36.0)
MOTOR, MOTOR_L = 42.3, 40.0  # NEMA 17
GUIDE_X, GUIDE_Y, GUIDE_R = 108.0, 125.0, 5.0  # the four upright rods the platform slides on
PUSHER = 60.0  # the tube under the platform that the lift's screw turns in
BASE_Z = -202.0  # top of the base plate
UPRIGHT_X = 135.0
BEAM_Z = (200.0, 220.0)
POST_Z0 = 72.0  # the post the head is on ends above the lid


def row_y(r: int, at: int) -> float:
    """Where row ``r`` is when row ``at`` is under the needles."""
    return Y + (r - at) * ROW_PITCH


def _tray_y(at: int) -> tuple[float, float]:
    half = 13.7 + EDGE
    return row_y(0, at) - half, row_y(ROWS - 1, at) + half


def travel() -> float:
    return (ROWS - 1) * ROW_PITCH


# ----------------------------------------------------------------------
# What moves along the rods: the tray with its vials
# ----------------------------------------------------------------------
def tray(at: int, lines: int = 6):
    y0, y1 = _tray_y(at)
    part = box(-TRAY_X, TRAY_X, y0, y1, ZB + TRAY_Z[0], ZB + TRAY_Z[1])
    for r in range(ROWS):
        part -= P._sum(cyl_z(14.0, ZB, ZB + POCKET + 1, x=x, y=row_y(r, at)) for x in P.vial_x(lines))
    return part


def _lid_posts(at: int) -> list[tuple[float, float]]:
    y0, y1 = _tray_y(at)
    return [(s * LID_POST_X, y) for s in (-1, 1) for y in (y0 + 6.0, y1 - 6.0)]


def lid(at: int, lines: int = 6):
    """The plate over every cap, with a funnel for each needle, on four posts with thumb nuts."""
    y0, y1 = _tray_y(at)
    z = ZB + P.Z_PLATE
    part = box(-TRAY_X, TRAY_X, y0, y1, z, z + P.PLATE_T)
    for r in range(ROWS):
        for x in P.vial_x(lines):
            for dy in (P.DY, -P.DY):
                part -= P.funnel(x, row_y(r, at) + dy, z, P.PLATE_T)
    return part


def lid_posts(at: int):
    z = ZB + P.Z_PLATE
    return P._sum(cyl_z(LID_POST_R, ZB + TRAY_Z[1], z, x=x, y=y) + cyl_z(6.0, z + P.PLATE_T, z + P.PLATE_T + 5.0, x=x, y=y) for x, y in _lid_posts(at))


def carriage(at: int):
    """The plate under the tray, with its four bearings on the rods and the leadscrew's nut."""
    y0, y1 = _tray_y(at)
    part = box(-ROD_X - 15.0, ROD_X + 15.0, y0, y1, ZB + CARRIAGE_Z[0], ZB + CARRIAGE_Z[1])
    low = ZB + AXIS_Z - 12.0
    for y in (y0 + 5.0, y1 - 35.0):
        for x in (-ROD_X, ROD_X):
            part += box(x - 12.0, x + 12.0, y, y + 30.0, low, ZB + CARRIAGE_Z[0]) - cyl_y(ROD_R, y - 1, y + 31, x=x, z=ZB + AXIS_Z)
    ym = (y0 + y1) / 2
    return part + box(-12.0, 12.0, ym - 10.0, ym + 10.0, low, ZB + CARRIAGE_Z[0]) - cyl_y(ROD_R, ym - 11, ym + 11, z=ZB + AXIS_Z)


# ----------------------------------------------------------------------
# What the lift raises and lowers: the platform, with the rods and their stepper
# ----------------------------------------------------------------------
def platform():
    part = box(-PLATFORM_X, PLATFORM_X, Y - PLATFORM_Y, Y + PLATFORM_Y, ZB + PLATFORM_Z[0], ZB + PLATFORM_Z[1])
    for y in (Y - PLATFORM_Y, Y + PLATFORM_Y - 8.0):  # the blocks that hold the ends of the rods
        part += box(-ROD_X - 15.0, ROD_X + 15.0, y, y + 8.0, ZB + PLATFORM_Z[1], ZB + CARRIAGE_Z[0])
    for x in (-GUIDE_X, GUIDE_X):  # bushings on the upright rods
        for y in (Y - GUIDE_Y, Y + GUIDE_Y):
            part += cyl_z(9.5, ZB + PLATFORM_Z[0] - 20.0, ZB + PLATFORM_Z[1], x=x, y=y)
            part -= cyl_z(GUIDE_R, ZB + PLATFORM_Z[0] - 21.0, ZB + PLATFORM_Z[1] + 1, x=x, y=y)
    part -= P._sum(cyl_y(ROD_R, Y - PLATFORM_Y - 1, Y + PLATFORM_Y + 1, x=x, z=ZB + AXIS_Z) for x in (-ROD_X, 0.0, ROD_X))
    z = ZB + PLATFORM_Z[0]
    return part + cyl_z(10.0, z - PUSHER, z, y=Y) + cyl_z(14.0, z - PUSHER, z - PUSHER + 4.0, y=Y) - cyl_z(4.5, z - PUSHER - 1, z - 2.0, y=Y)


def rods():
    """The two rods the tray slides on, and the leadscrew between them."""
    y0, y1 = Y - PLATFORM_Y, Y + PLATFORM_Y
    return P._sum(cyl_y(ROD_R, y0, y1, x=x, z=ZB + AXIS_Z) for x in (-ROD_X, 0.0, ROD_X))


def _motor(along_y: bool, x: float, y: float, z: float):
    """A NEMA 17 with its shaft: its mounting face at the point given, the shaft pointing to -y or up."""
    h = MOTOR / 2
    if along_y:
        return box(x - h, x + h, y, y + MOTOR_L, z - h, z + h) + cyl_y(11.0, y - 2.0, y, x=x, z=z) + cyl_y(2.5, y - 20.0, y, x=x, z=z)
    return box(x - h, x + h, y - h, y + h, z - MOTOR_L, z) + cyl_z(11.0, z, z + 2.0, x=x, y=y) + cyl_z(2.5, z, z + 20.0, x=x, y=y)


def row_motor():
    """The stepper that moves the tray, behind the platform, on the end of the leadscrew."""
    return _motor(True, 0.0, Y + PLATFORM_Y + 6.0, ZB + AXIS_Z)


# ----------------------------------------------------------------------
# What stands still: base, lift, frame and head
# ----------------------------------------------------------------------
def base():
    return box(-UPRIGHT_X - 15.0, UPRIGHT_X + 15.0, Y - PLATFORM_Y - 10.0, Y + PLATFORM_Y + 55.0, ZB + BASE_Z - 8.0, ZB + BASE_Z)


def lift_motor():
    return _motor(False, 0.0, Y, ZB + BASE_Z + MOTOR_L)


def lift_screw():
    """The lift's leadscrew and its coupler: it stays below the platform even when that is down."""
    z0 = ZB + BASE_Z + MOTOR_L + 2.0
    top = ZB + PLATFORM_Z[0] - DROP - 4.0
    return cyl_z(9.5, z0, z0 + 22.0, y=Y) + cyl_z(4.0, z0 + 22.0, top, y=Y)


def guide_rods():
    return P._sum(cyl_z(GUIDE_R, ZB + BASE_Z, ZB + PLATFORM_Z[1] + 16.0, x=x, y=y) for x in (-GUIDE_X, GUIDE_X) for y in (Y - GUIDE_Y, Y + GUIDE_Y))


def frame():
    """Two uprights and a beam of 20 mm extrusion, drawn as plain bars, and the short post the head is on."""
    y = ref.EXTRUSION_Y
    part = box(-UPRIGHT_X - 10.0, UPRIGHT_X + 10.0, y - 10.0, y + 10.0, ZB + BEAM_Z[0], ZB + BEAM_Z[1])
    for x in (-UPRIGHT_X, UPRIGHT_X):
        part += box(x - 10.0, x + 10.0, y - 10.0, y + 10.0, ZB + BASE_Z, ZB + BEAM_Z[0])
    return part


# ----------------------------------------------------------------------
# Placed as in use
# ----------------------------------------------------------------------
def items(design: int, at: int = 1, up: bool = True, lines: int = 6) -> list[Placed]:
    """The stage with the head of ``design`` (2 or 3), row ``at`` under the needles, and the tray up or down."""
    if design not in (2, 3):
        raise ValueError(f"design {design}: only 2 and 3 have all their needles on the head")
    if not 0 <= at < ROWS:
        raise ValueError(f"row {at}: 0 (the wash row) to {ROWS - 1}")
    still = [
        Placed("base", base(), "extrusion", ""),
        Placed("frame", frame(), "extrusion", ""),
        Placed("post", ref.extrusion(ZB + POST_Z0, ZB + BEAM_Z[0]), "extrusion", ""),
        Placed("lift_motor", lift_motor(), "motor", ""),
        Placed("lift_screw", lift_screw(), "steel", ""),
        Placed("guide_rods", guide_rods(), "steel", ""),
    ] + P.head(design, lines)
    if design == 2:
        still += [Placed("carrier_tube", P.side_carrier(lines), "odor", "")] + P.outlet_lines(lines)
    lifted = [
        Placed("platform", platform(), "base", ""),
        Placed("rods", rods(), "steel", ""),
        Placed("row_motor", row_motor(), "motor", ""),
        Placed("carriage", carriage(at), "lever", ""),
        Placed("tray", tray(at, lines), "existing", ""),
        Placed("lid", lid(at, lines), "hold_down", ""),
        Placed("lid_posts", lid_posts(at), "steel", ""),
    ]
    for r in range(ROWS):
        lifted += P.row(lines, row_y(r, at), f"_{r}", wash=r == 0)
    return still + [p.moved(z=0.0 if up else -DROP) for p in lifted]


@dataclass(frozen=True)
class Step:
    """One pose of changing sets: what was just done, the row under the needles, and whether the tray is up."""

    text: str
    at: int
    up: bool


def steps(before: int = 1, after: int = 2) -> list[Step]:
    """From a recording of set ``before`` to one of set ``after``, by way of the wash row: six moves of two steppers."""
    mm = abs(before) * ROW_PITCH
    return [
        Step(f"Recording set {before}: its row is up on the needles.\nAir goes in through an inlet needle, and odor out through the outlet needle beside it.", before, True),
        Step(f"All valves shut. Stepper 2 lowers the platform {DROP:.0f} mm.\nThe lid holds the vials down, and each septum shuts behind its needles.", before, False),
        Step(f"Stepper 1 moves the tray {mm:.0f} mm: the wash row is under the needles.", 0, False),
        Step("Stepper 2 lifts it: every needle is in a clean, empty vial. All valves open for a few\nminutes, so clean air goes in through each inlet needle and out through its outlet needle.", 0, True),
        Step(f"Valves shut, platform down, and stepper 1 moves the tray to set {after}.", after, False),
        Step(f"Stepper 2 lifts it: set {after} is connected. No tube has moved, and nothing was done by hand.", after, True),
    ]


def callouts(design: int, step: Step, lines: int = 6) -> list[tuple[str, tuple[float, float, float], str]]:
    """What to point out in a picture of ``step``: a text, the point it is about, and its colour."""
    dz = 0.0 if step.up else -DROP
    xs = P.vial_x(lines)
    lid_z = ZB + P.Z_PLATE + P.PLATE_T + dz
    out = [
        ("head: fixed, with all the needles", (P._span(lines)[1], P.Y_BACK - 4.0, ZB + P.Z_IN_HUB + 4.0), "ink"),
        ("inlets: clean air in", (xs[-1], Y + P.DY, ZB + P.Z_IN_HUB + P.HUB_L + P.FITTING_L + 40.0), "air"),
        ("wash row: clean, empty vials", (xs[0] - P.CAP_R, row_y(0, step.at), lid_z - 8.0), "air"),
        (f"sets 1 to {SETS}: a row of vials each", (TRAY_X, row_y(1, step.at), ZB + POCKET / 2 + dz), "ink"),
        ("lid: guides the needles,\nholds the vials down", (TRAY_X, row_y(ROWS - 1, step.at), lid_z), "ink"),
        ("stepper 1, behind: moves the tray\nalong its rods, to a row", (ROD_X, Y + PLATFORM_Y, ZB + AXIS_Z + dz), "ink"),
        ("stepper 2: lifts the platform,\nand the tray onto the needles", (-MOTOR / 2, Y - MOTOR / 2, ZB + BASE_Z + MOTOR_L / 2), "ink"),
        ("platform, on four upright rods", (-PLATFORM_X, Y - PLATFORM_Y, ZB + PLATFORM_Z[1] + dz), "ink"),
    ]
    if design == 2:
        out += [
            ("outlets: odor out, by tubes that\nstay on the rig", (xs[0], Y - P.DY, ZB + P.Z_OUT_HUB + P.HUB_L + P.FITTING_L / 2), "odor"),
            ("carrier tube, to the fly", (140.0, P.CARRIER_Y, ZB + P.CARRIER_Z), "odor"),
        ]
    else:
        out += [
            ("outlets: odor out, straight up\ninto the carrier tube", (xs[0], Y - P.DY, ZB + P.Z_IN_HUB), "odor"),
            ("carrier tube, to the fly", (P._span(lines)[1] + 60.0, Y - P.DY, ZB + P.Z_CARRIER), "odor"),
        ]
    return out


def clearances() -> dict[str, float]:
    """mm to spare where this sketch is tight; all have to be positive."""
    return {
        "needle tips above the lid, tray down": DROP - (P.Z_PLATE + P.PLATE_T - P.IN_TIP),
        "rows apart": ROW_PITCH - 2 * 14.0,
        "tray inside the platform's ends": PLATFORM_Y - 8.0 - (travel() + 13.7 + EDGE),
        "tray beside the upright rods": GUIDE_X - GUIDE_R - TRAY_X,
        "platform beside the frame's uprights": UPRIGHT_X - 10.0 - PLATFORM_X,
        "head's post above the lid's thumb nuts": POST_Z0 - (P.Z_PLATE + P.PLATE_T + 5.0),
        "lift's screw below the platform, tray down": 4.0,
        "lift's screw still in its tube, tray up": (PLATFORM_Z[0] - DROP - 4.0) - (PLATFORM_Z[0] - PUSHER + 4.0),
        "pusher tube above the coupler, tray down": (PLATFORM_Z[0] - DROP - PUSHER) - (BASE_Z + MOTOR_L + 24.0),
    }
