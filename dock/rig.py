"""Where the magazine can stand on the downstairs two-photon rig.

``[rig]`` in params.toml has the room around the fly, worked out from photos:
the enclosure's walls, the table's front edge, and the microscope's head,
which hangs over the fly from the back.  The magazine is taller than the
head's underside, so it has to stand beside the head or in front of it.

Everything here is seen from above, in mm from the fly: x to the right (seen
from the door), y to the back.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

from . import frame as F
from . import magazine as M

# The 12 x 12 in breadboard that holds the valves now (x0, x1, y0, y1), from the same photos.
BREADBOARD = (-366.0, -56.0, -183.0, 122.0)


@dataclass
class Placement:
    """Where the magazine stands: its footprint on the rig, and what is in its way."""

    box: tuple[float, float, float, float]  # x0, x1, y0, y1
    tube: list[tuple[float, float]]  # the carrier tube's way from the magazine to the fly
    problems: list[str] = field(default_factory=list)

    @property
    def fits(self) -> bool:
        return not self.problems


def free(lay: M.Layout) -> tuple[float, float]:
    """Width of the strip left of the microscope's head, and depth of the
    strip in front of it, that something taller than the head's underside
    can use (with the margin kept on both sides)."""
    r = lay.p.rig
    return r.head_x - r.left_wall - 2 * r.margin, r.head_y - r.front_edge - 2 * r.margin


def size(lay: M.Layout) -> tuple[float, float]:
    """The magazine's length (along its carrier tube) and width, seen from above."""
    x0, x1, y0, y1 = lay.footprint()
    return x1 - x0, y1 - y0


def standing(lay: M.Layout) -> Placement:
    """The magazine as drawn, on the rig: along the left wall, its open end
    towards the door, with the carrier tube turning to the fly."""
    r = lay.p.rig
    x0, x1, y0, y1 = lay.footprint()
    corners = [lay.on_rig(x, y) for x in (x0, x1) for y in (y0, y1)]
    box = (min(c[0] for c in corners), max(c[0] for c in corners), min(c[1] for c in corners), max(c[1] for c in corners))
    pl = Placement(box, [lay.on_rig(x, y) for x, y, _ in F.free_path(lay)] + [(0.0, 0.0)])
    m = r.margin
    for limit, value, what in (
        (r.left_wall + m, box[0], "the left wall"),
        (-(r.right_wall - m), -box[1], "the right wall"),
        (r.front_edge + m, box[2], "the table's front edge"),
        (-(r.back_wall - m), -box[3], "the back wall"),
    ):
        if value < limit - 0.5:
            pl.problems.append(f"{limit - value:.0f} mm too near {what}" if value >= limit - m else f"{limit - m - value:.0f} mm past {what}")
    if lay.overall_height > r.head_z:
        w, d = box[1] - (r.head_x - m), box[3] - (r.head_y - m)
        if w > 0.5 and d > 0.5:
            pl.problems.append(f"{w:.0f} mm too near the microscope's head" if w <= m else f"{w - m:.0f} x {d - m:.0f} mm of it under the microscope's head")
    return pl


def where(lay: M.Layout) -> str:
    """Where the magazine stands, in words."""
    r = lay.p.rig
    x0, x1, y0, y1 = standing(lay).box
    return (
        f"{x0 - r.left_wall:.0f} mm from the left wall and {r.head_x - x1:.0f} mm clear of the microscope's head, "
        f"from {y0:.0f} to {y1:.0f} mm behind the fly, which leaves {r.back_wall - y1:.0f} mm to the back wall"
    )


def lines(lay: M.Layout) -> list[str]:
    """The report's section."""
    r = lay.p.rig
    long, wide = size(lay)
    beside, _ = free(lay)
    pl = standing(lay)
    return [
        "", "### On the downstairs rig", "",
        f"From the photos (`[rig]` in `params.toml`, each number good to about 15 mm): the fly is {-r.left_wall:.0f} mm from the left wall, {r.right_wall:.0f} from the right one, "
        f"{-r.front_edge:.0f} behind the table's front edge and {r.back_wall:.0f} in front of the back wall. The microscope's head hangs over everything from {-r.head_x:.0f} mm left of the fly "
        f"and {-r.head_y:.0f} mm in front of it, {r.head_z:.0f} mm above the table. The magazine is {lay.overall_height:.0f} mm tall, so it cannot stand under the head: "
        f"it stands in the strip beside the head, which is {beside:.0f} mm wide with {r.margin:.0f} mm kept free on each side.",
        "",
        f"Seen from above the magazine is {long:.0f} x {wide:.0f} mm: {lay.size()[0]:.0f} mm of cassettes, and the levers of the two docks on top, which reach past them. "
        f"It stands along the left wall, its open end towards the door and its 5-vial cassettes towards the microscope: {where(lay)}. "
        + ("It fits." if pl.fits else "**It does not fit: " + "; ".join(pl.problems) + ".**")
        + " `docs/rig.png` shows this from above.",
    ]


# ----------------------------------------------------------------------
# The picture, from above
# ----------------------------------------------------------------------
INK, FAINT = (40, 40, 45), (205, 205, 210)
BAD, GOOD = (200, 50, 40), (30, 110, 60)


def plan(lay: M.Layout, scale: float = 1.25) -> Image.Image:
    """The rig from above, with the magazine where it stands."""
    r = lay.p.rig
    pl = standing(lay)
    left = min(r.left_wall, pl.box[0])  # a footprint may reach past the wall
    pad, side = 70, 520
    w = int((r.right_wall - left) * scale) + 2 * pad + side
    h = int((r.back_wall - r.front_edge) * scale) + 2 * pad + 40
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    font, small, bold = ImageFont.load_default(size=17), ImageFont.load_default(size=14), ImageFont.load_default(size=21)

    def at(x, y):
        return (pad + (x - left) * scale, pad + 40 + (r.back_wall - y) * scale)

    def rect(box, **kw):
        (xa, ya), (xb, yb) = at(box[0], box[3]), at(box[1], box[2])
        d.rectangle([xa, ya, xb, yb], **kw)

    def dashed(p, q, fill, width=2, dash=10):
        n = max(int(((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5 / dash), 1)
        for i in range(0, n, 2):
            a = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
            b = (p[0] + (q[0] - p[0]) * min(i + 1, n) / n, p[1] + (q[1] - p[1]) * min(i + 1, n) / n)
            d.line([a, b], fill=fill, width=width)

    def outline(box, fill, width=3, dash=None):
        c = [at(box[0], box[2]), at(box[1], box[2]), at(box[1], box[3]), at(box[0], box[3])]
        for p, q in zip(c, c[1:] + c[:1]):
            dashed(p, q, fill, width, dash) if dash else d.line([p, q], fill=fill, width=width)

    d.text((pad, 14), "The downstairs rig from above, in mm from the fly (worked out from photos: good to about 15 mm)", fill=INK, font=bold)
    table = (r.left_wall, r.right_wall, r.front_edge, r.back_wall)
    rect(table, fill=(244, 244, 246))
    for x in range(int(-(-r.left_wall // 100)) * 100, int(r.right_wall), 100):
        d.line([at(x, r.front_edge), at(x, r.back_wall)], fill=FAINT)
        d.text((at(x, r.front_edge)[0] - 12, at(x, r.front_edge)[1] + 6), f"{x}", fill=(120, 120, 125), font=small)
    for y in range(int(-(-r.front_edge // 100)) * 100, int(r.back_wall), 100):
        d.line([at(r.left_wall, y), at(r.right_wall, y)], fill=FAINT)
        d.text((at(r.left_wall, y)[0] - 44, at(r.left_wall, y)[1] - 8), f"{y}", fill=(120, 120, 125), font=small)
    # the head: nothing taller than its underside fits under it
    head = (r.head_x, r.right_wall, r.head_y, r.back_wall)
    rect(head, fill=(214, 216, 226))
    (hx, hy), (hx1, hy1) = at(head[0], head[3]), at(head[1], head[2])
    for k in range(int(hx - (hy1 - hy)), int(hx1), 22):
        a, b = (max(k, hx), hy + max(hx - k, 0)), (min(k + (hy1 - hy), hx1), hy + min(hy1 - hy, hx1 - k))
        if a[0] < b[0]:
            d.line([a, b], fill=(190, 192, 205), width=1)
    d.text((hx + 12, hy + 14), "microscope head", fill=INK, font=font)
    d.text((hx + 12, hy + 36), f"underside {r.head_z:.0f} mm above the table", fill=INK, font=small)
    # the walls, and the open front
    for p, q in ((at(r.left_wall, r.front_edge), at(r.left_wall, r.back_wall)), (at(r.left_wall, r.back_wall), at(r.right_wall, r.back_wall)), (at(r.right_wall, r.back_wall), at(r.right_wall, r.front_edge))):
        d.line([p, q], fill=INK, width=5)
    dashed(at(r.left_wall, r.front_edge), at(r.right_wall, r.front_edge), INK, 3)
    d.text((at(0, r.front_edge)[0] - 150, at(0, r.front_edge)[1] + 26), "front edge of the table (the door)", fill=INK, font=font)
    # what stands there now
    outline(BREADBOARD, (130, 130, 135), 2, dash=8)
    d.text((at(BREADBOARD[0], BREADBOARD[2])[0] + 6, at(BREADBOARD[0], BREADBOARD[2])[1] - 22), "breadboard with the valves now", fill=(110, 110, 115), font=small)
    rect((r.post_x0, r.post_x1, r.post_y0, r.post_y1), fill=(150, 60, 55))
    d.text((at(r.post_x0, r.post_y0)[0] - 8, at(r.post_x0, r.post_y0)[1] + 4), "stage's post", fill=INK, font=small)
    cx, cy = at(r.ring_x, r.ring_y)
    for dia, fill in ((r.ring_d, (60, 60, 66)), (r.ring_hole, (236, 236, 240))):
        k = dia / 2 * scale
        d.ellipse([cx - k, cy - k, cx + k, cy + k], fill=fill)
    fx, fy = at(0, 0)
    d.ellipse([fx - 6, fy - 6, fx + 6, fy + 6], fill=(220, 30, 30))
    d.text((fx + 10, fy - 26), "fly", fill=(180, 20, 20), font=font)
    # the magazine, where it stands
    beside, _ = free(lay)
    strip = (r.left_wall + r.margin, r.head_x - r.margin, r.front_edge + r.margin, r.back_wall - r.margin)
    outline(strip, (120, 150, 130), 2, dash=7)
    sx, sy = at(strip[0], strip[3])
    d.text((sx + 8, sy + 8), f"free beside the head: {beside:.0f} mm wide", fill=(90, 120, 100), font=small)
    color = GOOD if pl.fits else BAD
    rect(pl.box, fill=(222, 238, 226) if pl.fits else (246, 222, 218))
    # the cassettes' part of the footprint, and the frame's posts, to tell its ends apart
    x0, x1, _, _ = lay.footprint()
    cx0, cx1 = x1 - lay.size()[0] - (x1 - max(lay.col + M.WIDTH / 2, M.RAIL_LEN / 2)), max(lay.col + M.WIDTH / 2, M.RAIL_LEN / 2)
    a, b = lay.on_rig(cx0, lay.footprint()[2]), lay.on_rig(cx1, lay.footprint()[3])
    outline((min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])), color, 1, dash=5)
    for px, py in lay.posts():
        qx, qy = lay.on_rig(px, py)
        rect((qx - 10, qx + 10, qy - 10, qy + 10), fill=(150, 152, 160))
    outline(pl.box, color, 3)
    pts = [at(*p) for p in pl.tube]
    d.line(pts, fill=(60, 110, 190), width=max(2, int(M.TUBE_OD * scale)))
    lx, ly = at(pl.box[0], pl.box[3])
    d.text((lx + 8, ly + 8), "magazine", fill=color, font=bold)
    d.text((lx + 8, ly + 34), f"{size(lay)[0]:.0f} x {size(lay)[1]:.0f} mm, {lay.overall_height:.0f} mm tall", fill=INK, font=small)
    ox, oy = at(pl.box[0], pl.box[2])
    d.text((ox + 8, oy - 24), "open end", fill=INK, font=small)
    tx, ty = pts[len(pts) // 2]
    d.text((tx + 14, ty + 16), "carrier tube", fill=(60, 110, 190), font=small)
    kx, key_y = w - side + 10, pad + 60
    notes = [
        ("The magazine, as drawn", font),
        (f"  {pl.box[0] - r.left_wall:.0f} mm from the left wall", small),
        (f"  {r.head_x - pl.box[1]:.0f} mm clear of the microscope's head", small),
        (f"  from {pl.box[2]:.0f} to {pl.box[3]:.0f} mm behind the fly", small),
        (f"  {r.back_wall - pl.box[3]:.0f} mm to the back wall", small),
        ("", small),
        ("fits" if pl.fits else "DOES NOT FIT:", font),
        *[(f"  {t}", small) for t in pl.problems],
        ("", small),
        (f"The carrier tube: {lay.outlet.length:.0f} mm from the", small),
        ("magazine's bed to its end at the fly", small),
    ]
    for k, (text, f) in enumerate(notes):
        d.text((kx, key_y + 22 * k), text, fill=(GOOD if text == "fits" else BAD if text.startswith("DOES") else INK), font=f)
    return img
