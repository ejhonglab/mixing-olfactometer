"""Draw the parts that KiCad's library of 3D models does not have.

``shapes.py FOLDER`` writes one VRML file for each into FOLDER/shapes, which
the footprints of those parts name (``parts.SHAPE``, ``layout.py``).  They are
plain blocks and rods of the outer sizes in the parts' data sheets, enough to
show what stands where and how high: not drawings to check a fit against.
Any Python 3.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

TIN, NICKEL, BRASS, GOLD = (0.80, 0.80, 0.78), (0.72, 0.72, 0.74), (0.80, 0.66, 0.30), (0.85, 0.70, 0.25)
BLACK, WHITE, DARK, GLASS = (0.08, 0.08, 0.08), (0.92, 0.92, 0.90), (0.20, 0.20, 0.22), (0.85, 0.92, 0.95)


class Shape:
    """Solids in the footprint's own coordinates, mm: x to the right, y down the board, z up from it."""

    def __init__(self):
        self.solids: list[tuple] = []  # colour, how clear, points, faces, whether round

    def box(self, x0, x1, y0, y1, z0, z1, colour, clear: float = 0.0) -> None:
        a, b = sorted((-y0, -y1))  # KiCad's models have y up the board
        pts = [(x, y, z) for z in (z0, z1) for x, y in ((x0, a), (x1, a), (x1, b), (x0, b))]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.solids.append((colour, clear, pts, faces, False))

    def rod(self, axis: str, lo: float, hi: float, u: float, v: float, d: float, colour, clear: float = 0.0, sides: int = 32) -> None:
        """A round rod of diameter d from lo to hi along x or z.  Its middle is at (y, z) for one along x, at (x, y) for one along z."""
        ring = [(d / 2 * math.cos(2 * math.pi * k / sides), d / 2 * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
        if axis == "x":
            pts = [(w, -u + p, v + q) for w in (lo, hi) for p, q in ring]
        else:
            pts = [(u + p, -v + q, w) for w in (lo, hi) for p, q in ring]
        faces = [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)]
        faces += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
        self.solids.append((colour, clear, pts, faces, True))

    def vrml(self) -> str:
        out = ["#VRML V2.0 utf8", "# written by electronics/gen/shapes.py: a plain shape of the part's outer sizes"]
        for colour, clear, pts, faces, round_ in self.solids:
            out.append(
                "Shape {\n"
                f"  appearance Appearance {{ material Material {{ diffuseColor {colour[0]} {colour[1]} {colour[2]} specularColor 0.3 0.3 0.3 shininess 0.4 transparency {clear} }} }}\n"
                "  geometry IndexedFaceSet {\n"
                f"    creaseAngle {1.0 if round_ else 0.0}\n"
                # KiCad reads a VRML file in units of 0.1 inch
                "    coord Coordinate { point [ " + ", ".join(" ".join(f"{c / 2.54:.5f}" for c in p) for p in pts) + " ] }\n"
                "    coordIndex [ " + " ".join(" ".join(map(str, f)) + " -1" for f in faces) + " ]\n"
                "  }\n}"
            )
        return "\n".join(out) + "\n"


def fuse_1812() -> Shape:
    """Self-resetting fuse SMD1812B110TF/33: 4.55 x 3.24 mm, up to 2 mm high, ends of 0.4 mm."""
    s = Shape()
    s.box(-1.87, 1.87, -1.62, 1.62, 0.05, 1.35, (0.12, 0.22, 0.14))
    for side in (-1, 1):
        x = sorted((side * 1.87, side * 2.275))
        s.box(*x, -1.64, 1.64, 0.0, 1.40, TIN)
    return s


def button() -> Shape:
    """Push button XKB TS-1187A-B-A-B: 5.1 mm square and 1.5 mm high with its button of 2 mm, legs 6.5 mm across."""
    s = Shape()
    s.box(-2.55, 2.55, -2.55, 2.55, 0.0, 0.9, NICKEL)
    s.rod("z", 0.9, 1.5, 0.0, 0.0, 2.0, BRASS)
    for x in (-1, 1):
        for y in (-1.85, 1.85):
            s.box(*sorted((x * 2.5, x * 3.25)), y - 0.25, y + 0.25, 0.0, 0.3, TIN)
    return s


def usb_b() -> Shape:
    """USB B socket XunPu USB-B10-BRW: 12.0 wide, 16.3 deep, 10.9 high; its face 10.35 mm in front of the shell's legs."""
    s = Shape()
    front, mid = 4.71 + 10.35, (-4.77 + 7.27) / 2
    s.box(front - 16.3, front, mid - 6.0, mid + 6.0, 0.0, 10.9, NICKEL)
    s.box(front, front + 0.03, mid - 4.3, mid + 4.3, 1.6, 9.6, DARK)  # the opening
    s.box(front, front + 0.06, mid - 2.8, mid + 2.8, 4.1, 7.1, WHITE)  # and the tongue in it
    return s


def fuse_clips() -> Shape:
    """Two clips for a 5 x 20 mm fuse (XC 9A.520SWG1: 7.2 mm wide, 9 mm high), with the fuse in them."""
    s = Shape()
    for x in (2.5, 17.5):
        s.box(x - 2.9, x + 2.9, -3.6, 3.6, 0.0, 0.35, TIN)
        for y in (-1, 1):
            s.box(x - 2.9, x + 2.9, *sorted((y * 2.6, y * 2.95)), 0.35, 9.0, TIN)
    for lo, hi in ((0.0, 5.0), (15.0, 20.0)):
        s.rod("x", lo, hi, 0.0, 4.6, 5.2, NICKEL)
    s.rod("x", 5.0, 15.0, 0.0, 4.6, 4.6, GLASS, clear=0.6)
    s.rod("x", 5.0, 15.0, 0.0, 4.6, 0.3, TIN)  # the wire
    return s


def socket_strips() -> Shape:
    """Two socket strips of 8 for a stepper module (PM2.54-1X8PM-H85: 20.8 x 2.5 mm, 8.5 mm high), 12.7 mm apart."""
    s = Shape()
    for x in (0.0, 12.7):
        s.box(x - 1.25, x + 1.25, -1.27 - 0.25, 7 * 2.54 + 1.27 + 0.25, 0.0, 8.5, BLACK)
        for k in range(8):
            s.box(x - 0.5, x + 0.5, k * 2.54 - 0.5, k * 2.54 + 0.5, 8.5, 8.53, GOLD)
    return s


SHAPES = {"fuse_1812": fuse_1812, "button": button, "usb_b": usb_b, "fuse_clips": fuse_clips, "socket_strips": socket_strips}


def main(out: Path) -> None:
    folder = out / "shapes"
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.wrl"):
        old.unlink()
    for name, draw in SHAPES.items():
        (folder / f"{name}.wrl").write_text(draw().vrml())
    print(f"{len(SHAPES)} shapes of parts drawn in {folder.name}/")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver"))
