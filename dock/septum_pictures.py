"""Draw the sketches of septum.py and septum_stage.py (``make sketch``).

    python -m dock.septum_pictures --out out
    python -m dock.septum_pictures --out out --only cuts stage

For each design, the steps of loading a cassette by hand, as one picture and
as an animation that shows a step every few seconds; the same for the stage
of params.toml, which changes sets and washes the needles by itself, with its
laser-cut plates; and cuts that show where the needles end.  They are not part of a build, as they take about half a
minute per pose.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
import time
from pathlib import Path

import numpy as np
from cad_build.geom import box
from cad_render import Mesh, _basis, _font, mesh_of, render, save
from PIL import Image, ImageDraw

from . import assembly as A
from . import septum as P
from . import septum_stage as G
from .params import load
from .pictures import cut_side

ROOT = Path(__file__).resolve().parent.parent
VIEW = (-0.5, 1, -0.45)
SIZE = (1300, 960)
TOP = 120  # pixels above the drawing, for the title and what the step does
SIDE = 285  # and on each side of it, for the callouts
INK = {"ink": (55, 55, 60), "air": (30, 100, 195), "odor": (200, 95, 10)}
STAGE_SIZE = (1800, 1150)  # the stage is much longer than a cassette
SECONDS = 3.5  # each step is shown this long in an animation


def meshes_of(items, tolerance: float = 0.1) -> list[Mesh]:
    return [mesh_of(p.shape, A.PALETTE[p.color], tolerance) for p in items]


class Shot:
    """How a scene is framed, so that every pose of it is drawn at the same place and scale."""

    def __init__(self, poses: list[list[Mesh]], view=VIEW, size=SIZE, top: int = TOP, side: int = SIDE):
        self.view, self.size, self.top = view, size, top
        pts = np.vstack([m.vertices for pose in poses for m in pose])
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        self.right, self.up, _ = _basis(view)
        u, v = corners @ self.right, corners @ self.up
        self.cu, self.cv = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
        self.w, self.h = size[0], size[1] - top
        self.k = min((self.w - 2 * side) / (u.max() - u.min()), (self.h - 24) / (v.max() - v.min()))
        # a mesh without triangles: it is not drawn, but keeps the renderer's frame where this one is
        self.anchor = Mesh(corners, np.zeros((0, 3), dtype=np.int64))

    def px(self, point) -> tuple[float, float]:
        """Where a point of the model is in the finished picture."""
        p = np.asarray(point, float)
        return (float((p @ self.right - self.cu) * self.k + self.w / 2), float(self.h / 2 - (p @ self.up - self.cv) * self.k + self.top))

    def draw(self, meshes: list[Mesh], title: str, text: str, callouts) -> Image.Image:
        img = Image.new("RGB", self.size, "white")
        img.paste(render(meshes + [self.anchor], view_dir=self.view, size=(self.w, self.h), scale=self.k), (0, self.top))
        d = ImageDraw.Draw(img)
        d.text((18, 12), title, fill=(20, 20, 20), font=_font(27))
        d.multiline_text((18, 52), text, fill=(20, 20, 20), font=_font(21), spacing=5)
        _callouts(d, [(t, self.px(p), INK[c]) for t, p, c in callouts], self.size, self.top)
        return img


def _callouts(d: ImageDraw.ImageDraw, marks, size, top: int) -> None:
    """Each text in the margin nearest its point, with a line to the point; texts on a side do not overlap."""
    font = _font(19)
    for left in (True, False):
        mine = sorted((m for m in marks if (m[1][0] < size[0] / 2) == left), key=lambda m: m[1][1])
        placed, y_min = [], top + 6.0
        for text, at, ink in mine:
            x0, y0, x1, y1 = d.multiline_textbbox((0, 0), text, font=font, spacing=3)
            tw, th = x1 - x0, y1 - y0
            y = max(at[1] - th / 2, y_min)
            placed.append([text, at, ink, tw, th, y])
            y_min = y + th + 14
        over = y_min - 14 - (size[1] - 8)  # past the bottom: move the last ones up
        for row in reversed(placed):
            if over <= 0:
                break
            row[5] -= over
        for i in range(len(placed) - 1, 0, -1):
            placed[i - 1][5] = min(placed[i - 1][5], placed[i][5] - placed[i - 1][4] - 14)
        for text, at, ink, tw, th, y in placed:
            x = 14 if left else size[0] - 14 - tw
            d.multiline_text((x, y), text, fill=ink, font=font, spacing=3, align="left" if left else "right")
            d.line([(x + tw + 7 if left else x - 7, y + th / 2 + 3), at], fill=ink, width=2)
            d.ellipse([at[0] - 4, at[1] - 4, at[0] + 4, at[1] + 4], fill=ink)


def sheet(frames: list[Image.Image], columns: int = 2) -> Image.Image:
    w, h = frames[0].size
    rows = (len(frames) + columns - 1) // columns
    out = Image.new("RGB", (columns * w, rows * h), "white")
    d = ImageDraw.Draw(out)
    for k, im in enumerate(frames):
        x, y = (k % columns) * w, (k // columns) * h
        out.paste(im, (x, y))
        d.rectangle([x, y, x + w - 1, y + h - 1], outline=(200, 200, 205))
    return out


def animation(frames: list[Image.Image], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    small = [f.resize((f.width * 3 // 4, f.height * 3 // 4), Image.LANCZOS).quantize(128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    small[0].save(path, save_all=True, append_images=small[1:], duration=[int(SECONDS * 1000)] * (len(small) - 1) + [int(SECONDS * 2000)], loop=0)
    return path


def by_hand(design: int) -> list[Image.Image]:
    """Loading a cassette by hand, one picture per step."""
    steps = P.steps(design)
    poses = [meshes_of(P.items(design, lift=s.lift, plate_lift=s.plate_lift, outlets=s.outlets)) for s in steps]
    shot = Shot(poses)
    return [
        shot.draw(m, P.TITLE[design], f"Step {i + 1} of {len(steps)}. {s.text}", P.callouts(design, s))
        for i, (m, s) in enumerate(zip(poses, steps))
    ]


STAGE_VIEW = (-1.0, 0.75, -0.5)  # from the front and the left, so that the tray's travel shows


def stage(p=None) -> list[Image.Image]:
    """The stage of params.toml going from one set to the next by way of the wash rows, one picture per move."""
    st = G.Geometry(p or load(ROOT / "params.toml"))
    steps = G.steps(st)
    title = f"The stage: {st.rows} row{'s' if st.rows > 1 else ''} of six vials per set, {st.sets} sets and the wash rows"
    poses = [meshes_of(G.items(st, s.at, s.down), 0.12) for s in steps]
    shot = Shot(poses, STAGE_VIEW, STAGE_SIZE, side=330)
    return [shot.draw(m, title, f"Step {i + 1} of {len(steps)}. {s.text}", G.callouts(st, s)) for i, (m, s) in enumerate(zip(poses, steps))]


def plates(p=None, px: float = 2.0) -> Image.Image:
    """The stage's laser-cut plates, side by side, as the SVG files of a build have them."""
    st = G.Geometry(p or load(ROOT / "params.toml"))
    flats, gap, top = G.flats(st), 30.0, 70
    w = sum(f.size[0] for f in flats) + gap * (len(flats) + 1)
    h = max(f.size[1] for f in flats) + 2 * gap
    img = Image.new("RGB", (round(w * px), round(h * px) + top), "white")
    d = ImageDraw.Draw(img)
    d.text((18, 12), "The stage's plates for the laser cutter (out/laser/*.svg): red is cut", fill=(20, 20, 20), font=_font(27))
    x0 = gap
    for f in flats:
        fx = lambda x: (x0 + x - f.x0) * px  # noqa: E731, B023
        fy = lambda y: top + (gap + f.y1 - y) * px  # noqa: E731, B023
        d.rectangle([fx(f.x0), fy(f.y1), fx(f.x1), fy(f.y0)], outline=(220, 30, 30), width=2)
        for x, y, dia in f.holes:
            d.ellipse([fx(x - dia / 2), fy(y + dia / 2), fx(x + dia / 2), fy(y - dia / 2)], outline=(220, 30, 30), width=2)
        for a, b, c, e in f.slots:
            d.rectangle([fx(a), fy(e), fx(b), fy(c)], outline=(220, 30, 30), width=2)
        n = G.flat_count(st, f.name)
        d.text((fx(f.x0), fy(f.y0) + 8), f"{f.name}\n{f.size[0]:.0f} x {f.size[1]:.0f} mm, {f.t:g} mm sheet" + (f", {n} of them" if n > 1 else ""), fill=(40, 40, 40), font=_font(17))
        x0 += f.size[0] + gap
    return img


def _cut(items, x0: float, x1: float, keep) -> list[Mesh]:
    out = []
    for p in cut_side(items, x0, x1):
        common = p.shape & keep
        if common is not None and common.solids():
            out.append(dataclasses.replace(p, shape=common))
    return meshes_of(out, 0.03)


def cuts() -> Image.Image:
    """Where the needles end: in a vial, in the carrier tube's side (1 and 2), and in the carrier tube above a vial (3)."""
    size, side, across = (1000, 960), 250, (1, 0, 0)
    x = P.vial_x()[3]
    yi, yo, zb = P.Y + P.DY, P.Y - P.DY, P.ZB
    z_sep = zb + P.CAP_Z1 - P.CAP_TOP - P.SEPTUM_T / 2
    panels = []

    m = _cut(P.items(2), x, x + 14.5, box(-200, 200, -32, 30, zb - 3, zb + P.Z_OUT_HUB + P.HUB_L + P.FITTING_L + 18))
    marks = [
        ("inlet needle: clean air in,\nto low in the headspace", (x, yi, zb + P.IN_TIP + 2.0), "air"),
        ("from a valve", (x, yi, zb + P.Z_IN_HUB + P.HUB_L + P.FITTING_L + 12.0), "air"),
        ("outlet needle: odor out,\nfrom just under the septum", (x, yo, zb + P.OUT_TIP + 1.0), "odor"),
        ("to the carrier tube", (x, yo, zb + P.Z_OUT_HUB + P.HUB_L + P.FITTING_L + 8.0), "odor"),
        ("septum, in an open-top cap", (x, P.Y - P.SEPTUM_R + 1.0, z_sep), "ink"),
        ("plate", (x, P.Y - 12.5, zb + P.Z_PLATE + P.PLATE_T / 2), "ink"),
        ("bar", (x, P.Y_BACK - 2.0, zb + P.Z_IN_HUB + 6.0), "ink"),
        ("odor in oil or water", (x, P.Y + 11.0, zb + P.WALL + 2.0), "ink"),
    ]
    panels.append(Shot([m], across, size, side=side).draw(m, "A vial, cut through its middle (1 and 2)", "Both needles go through the septum, 8 mm apart.\nThe post is to the left, and the front to the right.", marks))

    xn = P.clamp_x()[3]
    y0, y1 = P._clamp_y()
    cz = zb + P.CARRIER_Z
    m = _cut(P.items(2), xn, xn + 2.4, box(-200, 200, P.CARRIER_Y - 8.0, y1 + 10.0, cz - 11.0, cz + 11.0))
    marks = [
        ("carrier tube, cut across:\nair flows along it to the fly", (xn, P.CARRIER_Y - 3.9, cz + 2.0), "odor"),
        ("the needle's end, in the bore", (xn, P.CARRIER_Y + 2.2, cz), "odor"),
        ("needle clamp", (xn, (y0 + y1) / 2, cz - 4.0), "ink"),
        ("an odor's outlet tube,\npushed over its needle", (xn, y1 + 6.0, cz + 1.3), "odor"),
    ]
    panels.append(Shot([m], across, size, side=275).draw(m, "Outlets into the carrier tube, as now (1 and 2)", "Each outlet tube ends on a needle. A clamp holds six of them,\nand pushes them through holes in the tube's side.", marks))

    zc = zb + P.Z_CARRIER
    m = _cut(P.items(3), x, x + 14.5, box(-200, 200, -32, 30, zb + 30.0, zc + 30.0))
    marks = [
        ("carrier tube, cut across:\nair flows along it to the fly", (x, yo - 4.0, zc + 1.5), "odor"),
        ("outlet needle: odor out, from\nunder the septum straight up\ninto the carrier tube's bore", (x, yo, zb + P.Z_IN_HUB - 12.0), "odor"),
        ("inlet needle: clean air in", (x, yi, zb + P.IN_TIP + 6.0), "air"),
        ("from a valve", (x, yi, zb + P.Z_IN_HUB + P.HUB_L + P.FITTING_L + 16.0), "air"),
        ("arm of the bar, which\ncarries the carrier tube", (x, yo - 7.0, zc - 10.0), "ink"),
        ("septum", (x, P.Y - P.SEPTUM_R + 1.0, z_sep), "ink"),
    ]
    panels.append(Shot([m], across, size, side=side).draw(m, "Outlets into the carrier tube in design 3", "The carrier tube lies over the row of vials. A plain needle for each vial\nis fixed in a hole in its underside, and goes through the septum.", marks))
    return sheet(panels, 3)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--only", nargs="+", default=["1", "2", "3", "stage", "cuts"], choices=["1", "2", "3", "stage", "cuts"])
    args = ap.parse_args(argv)
    out, t0 = Path(args.out), time.time()
    for name in args.only:
        if name == "cuts":
            files = [save(cuts(), out / "septum_cuts.png")]
        elif name == "stage":
            frames = stage()
            files = [save(sheet(frames), out / "septum_stage.png"), animation(frames, out / "septum_stage.gif"), save(plates(), out / "septum_stage_plates.png")]
        else:
            frames = by_hand(int(name))
            files = [save(sheet(frames), out / f"septum_{name}.png"), animation(frames, out / f"septum_{name}.gif")]
        print("  " + ", ".join(f.name for f in files) + f" ({time.time() - t0:.0f} s)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
