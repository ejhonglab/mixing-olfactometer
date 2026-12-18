"""Flat parts to cut from sheet with a laser: an outline with round holes and
rectangular openings, as a solid for the pictures and checks and as an SVG
drawing for the cutter.

A drawing is in millimetres at full size, with the part's lower left corner at
(0, 0).  Everything in it is a line to cut along, 0.1 mm wide and red, which
is what most cutters' software takes as a cut.  Holes are drawn at their
nominal size: a laser's cut is 0.1 to 0.2 mm wide, so they come out that much
larger, and a part that much smaller.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from build123d import Circle, Pos, Rectangle, extrude


@dataclass
class Flat:
    """A rectangular plate lying flat: x0..x1 by y0..y1, ``t`` thick, its underside at ``z``."""

    name: str
    x0: float
    x1: float
    y0: float
    y1: float
    t: float
    z: float = 0.0
    holes: list[tuple[float, float, float]] = field(default_factory=list)  # x, y, diameter
    slots: list[tuple[float, float, float, float]] = field(default_factory=list)  # x0, x1, y0, y1
    note: str = ""  # what to cut it from, and anything to do by hand

    @property
    def size(self) -> tuple[float, float]:
        return self.x1 - self.x0, self.y1 - self.y0

    def solid(self):
        w, d = self.size
        sk = Pos((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2) * Rectangle(w, d)
        cuts = [Pos(x, y) * Circle(dia / 2) for x, y, dia in self.holes]
        cuts += [Pos((a + b) / 2, (c + e) / 2) * Rectangle(b - a, e - c) for a, b, c, e in self.slots]
        if cuts:
            sk -= cuts
        return Pos(0, 0, self.z) * extrude(sk, self.t)

    def moved(self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> "Flat":
        return Flat(
            self.name, self.x0 + dx, self.x1 + dx, self.y0 + dy, self.y1 + dy, self.t, self.z + dz,
            [(x + dx, y + dy, dia) for x, y, dia in self.holes], [(a + dx, b + dx, c + dy, e + dy) for a, b, c, e in self.slots], self.note,
        )

    def problems(self, web: float = 0.8) -> list[str]:
        """Openings that leave less than ``web`` of sheet between them, or to the edge."""
        boxes = [(x - d / 2, x + d / 2, y - d / 2, y + d / 2, f"hole of {d:g} at ({x:.1f}, {y:.1f})", (x, y, d / 2)) for x, y, d in self.holes]
        boxes += [(a, b, c, e, f"opening at ({(a + b) / 2:.1f}, {(c + e) / 2:.1f})", None) for a, b, c, e in self.slots]
        out = []
        for a, b, c, e, what, _ in boxes:
            if a < self.x0 + web or b > self.x1 - web or c < self.y0 + web or e > self.y1 - web:
                out.append(f"{what} is within {web} mm of the edge")
        for i, p in enumerate(boxes):
            for q in boxes[i + 1 :]:
                if p[0] >= q[1] + web or q[0] >= p[1] + web or p[2] >= q[3] + web or q[2] >= p[3] + web:
                    continue
                if p[5] and q[5]:  # two round holes: by their centres
                    if ((p[5][0] - q[5][0]) ** 2 + (p[5][1] - q[5][1]) ** 2) ** 0.5 >= p[5][2] + q[5][2] + web:
                        continue
                elif p[5] or q[5]:  # a round hole and an opening: by the nearest point of the opening
                    (cx, cy, r), o = (p[5], q) if p[5] else (q[5], p)
                    nx, ny = min(max(cx, o[0]), o[1]), min(max(cy, o[2]), o[3])
                    if ((cx - nx) ** 2 + (cy - ny) ** 2) ** 0.5 >= r + web:
                        continue
                out.append(f"{p[4]} and {q[4]} are less than {web} mm apart")
        return out

    def svg(self) -> str:
        w, d = self.size
        fx = lambda x: x - self.x0  # noqa: E731
        fy = lambda y: self.y1 - y  # noqa: E731  (SVG's y points down)
        cut = 'fill="none" stroke="#ff0000" stroke-width="0.1"'
        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{d:.3f}mm" viewBox="0 0 {w:.3f} {d:.3f}">',
            f"<title>{self.name}: {w:g} x {d:g} mm, {self.t:g} mm sheet</title>",
            f'<rect x="0" y="0" width="{w:.3f}" height="{d:.3f}" {cut}/>',
        ]
        out += [f'<circle cx="{fx(x):.3f}" cy="{fy(y):.3f}" r="{dia / 2:.3f}" {cut}/>' for x, y, dia in self.holes]
        out += [f'<rect x="{fx(a):.3f}" y="{fy(e):.3f}" width="{b - a:.3f}" height="{e - c:.3f}" {cut}/>' for a, b, c, e in self.slots]
        return "\n".join(out + ["</svg>", ""])

    def write(self, folder: Path) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{self.name}.svg"
        path.write_text(self.svg())
        return path
