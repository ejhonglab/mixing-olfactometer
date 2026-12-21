"""The pictures a build draws."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
from build123d import Pos
from cad_build.geom import box, to_print
from cad_render import Mesh, contact_sheet, draw_callouts, extent_of, mesh_of, render, save
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import assembly as A
from . import frame as F
from . import magazine as M
from . import parts
from . import reference as ref
from . import rig as R
from . import selector as S
from . import tops as T
from .params import Geometry

FRONT = (-0.55, 1.0, -0.45)
SIDE = 400  # pixels added on each side of a picture for its labels
LABEL_PX = 25
LABEL_INK = (25, 45, 120)


def draw(items, view=FRONT, size=(1000, 800), tolerance=0.08, dims=True, rest: str | None = "all", labels: dict | None = None, title: str = ""):
    """A picture of ``items``, with dimension lines for their size along x, y and z.

    Args:
        dims: True to dimension everything drawn, False for no lines (a view
            whose parts are pulled apart has no size worth giving), or a
            function of an item's name that says whether it belongs to what is
            dimensioned (the part that stays put).
        rest: with a function for ``dims``, the name under which everything
            drawn is dimensioned too, along the axes where that is larger; or
            None to leave it out.
        labels: what to write next to the drawing, by the name of the item it
            points to.  The picture gets ``SIDE`` wider on both sides for them.
        title: written above a labeled picture
    """
    meshes = [mesh_of(p.shape, A.PALETTE[p.color], tolerance) for p in items]
    extents = []
    if dims is True:
        extents = [extent_of(meshes)]
    elif dims:
        kept = [m for m, p in zip(meshes, items) if dims(p.name)]
        extents = [extent_of(kept)]
        if rest is not None:
            every = extent_of(meshes, label=rest)
            every.axes = "".join(a for i, a in enumerate("xyz") if (every.hi[i] - every.lo[i]) - (extents[0].hi[i] - extents[0].lo[i]) > 1.0)
            if every.axes:
                extents.append(every)
    img = render(meshes, view_dir=view, size=size, dimensions=extents or None)
    if not labels:
        return img
    top = 50 if title else 0
    at = visible_points([p.name for p in items], meshes, list(labels), view_dir=view, size=size, dimensions=extents or None)
    out = Image.new("RGB", (size[0] + 2 * SIDE, size[1] + top), "white")
    out.paste(img, (SIDE, top))
    marks = [(text, (at[name][0] + SIDE, at[name][1] + top), LABEL_INK) for name, text in labels.items()]
    # a white edge around the labels' lines, which would not show on dark parts
    lines = Image.new("RGB", out.size, "white")
    draw_callouts(lines, marks, top=top, font_px=LABEL_PX)
    out.paste("white", mask=lines.convert("L").point(lambda v: 255 * (v < 250)).filter(ImageFilter.MaxFilter(5)))
    draw_callouts(out, marks, top=top, font_px=LABEL_PX)
    if title:
        ImageDraw.Draw(out).text((14, 10), title, fill=(20, 20, 20), font=ImageFont.load_default(size=28))
    return out


def visible_points(names: list[str], meshes: list[Mesh], wanted: list[str], **kw) -> dict[str, tuple[float, float]]:
    """A pixel on each wanted item, well inside the part of it that can be seen.

    Args:
        names: of the item each mesh belongs to
        wanted: names of the items to find
        **kw: as the picture was rendered with

    Raises:
        ValueError: if a wanted item is missing or hidden
    """
    # Shading scales a colour, so the ratio of green to red still tells the items apart.
    code = {n: (i + 1) / (len(wanted) + 1) for i, n in enumerate(wanted)}
    coded = [Mesh(m.vertices, m.triangles, (1.0, code[n], 0.0) if n in code else (0.0, 0.0, 1.0)) for n, m in zip(names, meshes)]
    r, g, b = np.moveaxis(np.asarray(render(coded, supersample=1, **kw)).astype(float), 2, 0)
    item = np.where((r > 90) & (b < 10), np.round(g / np.maximum(r, 1) * (len(wanted) + 1)), 0)
    out = {}
    for i, name in enumerate(wanted):
        seen = np.pad(item == i + 1, 1)
        if not seen.any():
            raise ValueError(f"{name} cannot be seen, so it cannot be labeled")
        while True:  # peel off its edge until nothing would be left
            less = seen[1:-1, 1:-1] & seen[:-2, 1:-1] & seen[2:, 1:-1] & seen[1:-1, :-2] & seen[1:-1, 2:]
            if not less.any():
                break
            seen = np.pad(less, 1)
        pts = np.argwhere(seen) - 1
        y, x = pts[np.argmin(((pts - pts.mean(axis=0)) ** 2).sum(axis=1))]
        out[name] = (float(x), float(y))
    return out


def not_named(*names: str):
    """For ``draw(dims=...)``: everything but the items whose names start with one of these."""
    return lambda name: not name.startswith(names)


def cut_front(items, y: float, zlim=None, xlim=None):
    """Solid section: what is left behind the plane at ``y``."""
    z0, z1 = zlim or (-1000, 1000)
    x0, x1 = xlim or (-1000, 1000)
    keep = box(x0, x1, y, 1000, z0, z1)
    out = []
    for p in items:
        common = p.shape & keep
        solids = common.solids() if common is not None else []
        out += [dataclasses.replace(p, shape=s) for s in solids]
    return out


def whole(g: Geometry):
    items = A.carrier_half(g) + A.mount(g) + A.vials(g) + A.rig_half(g, g.shut_deg) + A.valve_manifold(g)
    labels = A.labels(
        g, "sensor", "tee", "inlet_barb", "valve_2f", "manifold", "nipple", "regulator", "carrier_barb", "rig_tube_1", "rig_frame", "carrier_frame",
        "handle", "carrier_tube_6", "needles_6", "filter_6", "outlet_needle_1", "vial_1", "vial_holder", "extrusion",
        *(["valve_fitting_6f"] if g.p.restrictor.at == "valve" else []),
    )
    return draw(items, (-0.5, 1, -0.3), (1100, 1500), labels=labels)


def steps(g: Geometry):
    """Lowering the rig half on, and shutting the lever."""
    still = A.carrier_half(g) + A.mount(g)
    short = box(-200, 200, -200, 200, -45, 200)  # leave out the long extrusion
    still = [dataclasses.replace(p, shape=p.shape & short) if p.name == "extrusion" else p for p in still]
    poses = [("1. Lower it on, lever up", 0.0, 34.0), ("2. Resting on the ramps", 0.0, None), ("3. Push the lever down", g.shut_deg / 2, None), ("4. Shut", g.shut_deg, None)]
    return contact_sheet([draw(still + A.rig_half(g, t, z)) for _, t, z in poses], [n for n, _, _ in poses], 2)


def section(g: Geometry):
    """Through the middle of the ports, dock shut."""
    items = A.carrier_half(g) + A.mount(g) + A.rig_half(g, g.shut_deg)
    labels = A.labels(
        g, "rig_barb_1", "rig_block", "oring_1", "carrier_block", "carrier_barb_1",
        "rig_frame", "lever_arm_left", "pivot_right", "pin_right", "carrier_frame", "rig_screw_right", "carrier_screw_right",
    )
    return draw(cut_front(items, 0.0, (-12, 60)), (0, 1, 0), (1500, 760), 0.03, labels=labels)


def restrictors(g: Geometry):
    """Both places the orifices can go, each from outside and cut through."""
    views = []
    cut = "cut through the ports (orifice drawn wider than it is)"
    for at, where in (("valve", "In the valve block"), ("dock", "In the dock's upper block")):
        gg = A.Geometry(dataclasses.replace(g.p, restrictor=dataclasses.replace(g.p.restrictor, at=at)))
        if at == "valve":
            items, view, side, lim = A.valve_manifold(gg, tubes=False), (-0.4, 1, 0.75), 75, (A.MANIFOLD_Z - 12, 1000)
            inside = A.valve_manifold(gg, tubes=False, ends=False)
            outer = ("sensor", "tee", "inlet_barb", "valve_1f", "valve_6b", "outlet_plug", "manifold", "valve_fitting_3f", "nipple", "regulator", "carrier_barb")
            inner = ("manifold", "valve_fitting_1f", "outlet_plug")
        else:
            items, view, side, lim = A.rig_half(gg, gg.shut_deg) + A.carrier_half(gg) + A.mount(gg), (-0.4, 1, -0.9), 48, (-12, 60)
            short = box(-200, 200, -200, 200, -30, 200)
            items = [dataclasses.replace(p, shape=p.shape & short) if p.name == "extrusion" else p for p in items]
            inside = items
            outer = ("rig_frame", "carrier_frame", "rig_block", "rig_barb_2", "handle", "extrusion")
            inner = ("rig_block", "carrier_block", "rig_barb_1", "carrier_barb_1", "oring_1")
        views.append(draw(items, view, (1000, 720), labels=A.labels(gg, *outer), title=where + (", from below" if at == "valve" else "")))
        views.append(draw(cut_front(inside, 0.0, lim, (-side, side)), (0, 1, 0), (1000, 720), 0.02, labels=A.labels(gg, *inner), title=f"{where}, {cut}"))
    return contact_sheet(views, columns=1, frame=True)


def exploded(g: Geometry):
    """Every part of the dock, pulled apart."""
    shift = {
        "rig_frame": (0, -45, 100), "rig_block": (0, 0, 100), "seal_plate": (0, 0, 62), "handle": (0, -50, 75),
        "carrier_frame": (0, -45, 0), "carrier_block": (0, 0, 0),
    }
    out = []
    for p in A.carrier_half(g) + A.rig_half(g, 0.0):
        s = -1 if p.name.endswith("left") else 1
        if p.name in shift:
            d = shift[p.name]
        elif p.name.startswith("oring"):
            d = (0, 0, 48)
        elif p.name.startswith("rig_barb"):
            d = (0, 0, 118)
        elif p.name.startswith("carrier_barb"):
            d = (0, 0, -16)
        elif p.name.startswith("lever_arm"):
            d = (s * 40, -50, 75)
        elif p.name.startswith("handle_screw"):
            d = (s * 70, -50, 75)
        elif p.name.startswith("pivot_nut"):
            d = (s * 14, -45, 100)
        elif p.name.startswith("pivot"):
            d = (s * 45, -45, 100)
        elif p.name.startswith("pin_nut"):
            d = (s * 14, -45, 0)
        elif p.name.startswith("pin"):
            d = (s * 25, -45, 0)
        elif p.name.startswith("rig_screw"):
            d = (0, -75, 100)
        else:  # carrier screws
            d = (0, -75, 0)
        out.append(p.moved(*d))
    labels = A.labels(
        g, "rig_barb_1", "rig_block", "rig_frame", "handle_screw_left", "lever_arm_left", "pivot_right", "pivot_nut_right", "seal_plate", "oring_6",
        "carrier_block", "carrier_frame", "pin_left", "pin_nut_right", "carrier_screw_left",
    )
    return draw(out, FRONT, (1300, 1100), dims=False, labels=labels | {"handle": "Lever's handle"})


def print_plate(g: Geometry, positions: dict):
    colors = {"carrier_frame": "carrier", "rig_frame": "rig", "seal_plate": "seal"}
    items = [
        A.Placed(n, Pos(x, y, 0) * to_print(parts.part(g, n), parts.PRINT_UP[n]), colors.get(n, "lever"), "") for n, (x, y) in positions.items()
    ]
    bed = A.Placed("bed", box(0, g.p.printer.bed_x, 0, g.p.printer.bed_y, -2, 0), "extrusion", "")
    return draw([bed] + items, (-0.4, 1, -1.3), (1000, 750), dims=not_named("bed"), rest=None)


# ----------------------------------------------------------------------
# The pinch selector
# ----------------------------------------------------------------------
def cut_side(items, x0: float, x1: float = 1000.0):
    """Solid section: what is between the planes at ``x0`` and ``x1``."""
    keep = box(x0, x1, -1000, 1000, -1000, 1000)
    out = []
    for p in items:
        common = p.shape & keep
        solids = common.solids() if common is not None else []
        out += [dataclasses.replace(p, shape=s) for s in solids]
    return out


def _on_rail(sg: S.Geometry) -> list[A.Placed]:
    y = (sg.yo + sg.foot_y) / 2
    return [A.Placed("rail", ref.rail(sg.x_cap - 15, sg.x_end + sg.p.motor.length + 15, y, -sg.p.selector.floor), "extrusion", "fixed")]


def selector_whole(sg: S.Geometry):
    """One selector on its rail, with set 1 open."""
    return draw(A.selector(sg, S.STEP_DEG) + _on_rail(sg), (-0.5, 1, -0.5), (1500, 800), dims=not_named("rail"), rest=None)


def selector_inside(sg: S.Geometry):
    """How it works: a bar that pinches, one that is lifted, the row of bars, and the motor's end."""
    items = A.selector(sg, S.STEP_DEG)
    views = []
    for n, label in ((2, "Set 2 is shut: springs push its bar onto the tubes"), (1, "Set 1 is open: its cam has lifted the bar")):
        x = sg.bay_x[n - 1] + sg.tube_dx[len(sg.tube_dx) // 2]
        views.append((draw(cut_side(items, x, x + 12.0), (1, 0, 0), (1000, 800), 0.03), label))
    lifted = cut_side([p for p in items if not p.name.startswith(("selector_lid", "lid_", "spring"))], sg.x0 - 30, sg.bay_x[1] + sg.bay / 2)
    views.append((draw(lifted, (-0.45, 1, -0.9), (1000, 800)), "Without the lid: a bar for each set, and the cams between the walls"))
    end = cut_side(A.selector(sg, S.STEP_DEG, key=True), sg.x1 - 5.0, sg.x_end + 8.0)
    views.append((draw(end, (-0.45, 0.7, -1.0), (1000, 800), 0.03), "The number on top is the open set; the key (green) holds the shaft to set the encoder"))
    return contact_sheet([v for v, _ in views], [n for _, n in views], 2)


def selector_exploded(sg: S.Geometry):
    """Every part of one selector, pulled apart."""
    out = []
    for p in A.selector(sg, 0.0, tubes=False):
        n = p.name
        if n.startswith(("selector_lid", "lid_screw")):
            d = (0, 0, 95)
        elif n == "tee_rack":
            d = (0, -125, -25)
        elif n.startswith("rack_screw"):
            d = (0, -125, 5)
        elif n.startswith("rack_nut"):
            d = (0, 0, -20)
        elif n.startswith("spring"):
            d = (0, 0, 62)
        elif n.startswith("pinch_bar"):
            d = (0, 0, 38)
        elif n.startswith("lid_nut"):
            d = (0, -22 if n.endswith("front") else 22, 0)
        elif n == "encoder_cap":
            d = (-28, -75, 0)
        elif n.startswith(("encoder_board", "cap_screw")):
            d = (-48, -75, 0)
        elif n.startswith("cap_nut"):
            d = (0, -22 if n.endswith("front") else 22, 0)
        elif n in ("motor", "motor_shaft"):
            d = (42, 0, 0)
        elif n.startswith("motor_screw"):
            d = (-12, 0, 0)
        elif n in ("end_bush", "magnet"):
            d = (-14, -75, 0)
        elif n in ("coupler", "coupler_screw", "coupler_nut"):
            d = (14, -75, 0)
        elif p.half == "shaft":  # cams and shaft, in front
            d = (0, -75, 0)
        else:
            d = (0, 0, 0)
        out.append(p.moved(*d))
    return draw(out, (-0.5, 1, -0.75), (1600, 1100), dims=False)


def selector_plate(sg: S.Geometry, positions: dict):
    colors = {"selector_base": "base", "selector_lid": "lid", "pinch_bar": "bar", "cam": "cam", "encoder_cap": "encoder", "zero_key": "key"}
    items = []
    for n, places in positions.items():
        shape = to_print(S.part(sg, n), S.PRINT_UP[n])
        items += [A.Placed(n, Pos(x, y, 0) * shape, colors.get(n, "coupler"), "") for x, y in places]
    bed = A.Placed("bed", box(0, sg.p.printer.bed_x, 0, sg.p.printer.bed_y, -2, 0), "extrusion", "")
    return draw([bed] + items, (-0.4, 1, -1.3), (1000, 750), dims=not_named("bed"), rest=None)


def magazine(g: Geometry):
    """The whole magazine, from the open end and from the end that holds the last set."""
    items = A.magazine(g, M.Layout(g.p))
    fixed = not_named("outlet_tube", "outlet_guide")  # the tube to the fly and its guide stick out, and are held by the rig
    views = [draw(items, (-0.75, 1, -0.5), (1100, 1400), 0.15, fixed, "with outlet"), draw(items, (1, 0.35, -0.4), (1100, 1400), 0.15, fixed, "with outlet")]
    labels = ["The 6-vial cassettes are on the front; the carrier tube leaves by the open end", "The other end holds both cassettes of the last set; selectors and docks are on top"]
    return contact_sheet(views, labels, 2)


def frame(g: Geometry):
    """The frame without its cassettes: posts with cradles, the bed under the carrier tube, and the locators."""
    lay = M.Layout(g.p)
    items = A.frame(lay) + A.clamps(lay)
    for pl in lay.places:
        items.append(A.hang(lay, pl)[1])
    return draw(items, (-0.75, 1, -0.5), (1100, 1300), 0.12, not_named("outlet_tube", "outlet_guide"), "with outlet")


def outlet(g: Geometry):
    """The carrier tube's end at the fly: from the side and from above, and the guide by itself."""
    lay = M.Layout(g.p)
    o = lay.outlet
    # in the guide's own plane: the tube after its turn, the guide, and what the rig has there
    run = A.Placed("outlet_tube", F.outlet_run(lay), "tube", "")
    guide = A.Placed("outlet_guide", F.outlet_guide(lay), "guide", "")
    table = A.Placed("table", box(o.turn_r - 20.0, o.fly[0] + 110.0, -150, 150, -M.UP - 6.0, -M.UP), "extrusion", "")
    scene = [run, guide] + A.rig(lay) + [table]
    # from above, in the magazine: the open end of the frame, the turn, and the fly
    low = box(-M.RAIL, 1000, -1000, 1000, -1000, o.fly[1] + 20.0)
    near = [dataclasses.replace(p, shape=p.shape & low) for p in A.frame(lay) + A.clamps(lay) if not p.name.startswith("locator")]
    near = [p for p in near if p.shape is not None and p.shape.solids()]
    above = near + [dataclasses.replace(p, shape=lay.outlet_at * p.shape) for p in A.rig(lay) if p.name in ("fly", "stage_ring", "fly_holder")]
    alone = [guide, A.Placed("outlet_tube", run.shape & box(o.entry[0] - 25.0, 1000, -50, 50, -1000, 1000), "tube", "")]
    views = [
        (draw(scene, (0, 1, 0), (1500, 1000), 0.05), "From the side: after its turn the tube runs to the guide (orange), on a post of the rig, which bends it up at the fly (red, under the objective)"),
        (draw(above, (0, 0, -1), (1500, 1000), 0.08, dims=False), "From above: past the cassettes on the open end, the tube turns a quarter circle towards the fly, which hangs over the hole in the stage's ring"),
        (draw(alone, (0.3, 1, -0.35), (1500, 1000), 0.03, not_named("outlet_tube"), None), "The guide: the tube is pushed through, and the screw on top holds it; the hole below is for the screw into the post"),
        (draw(alone, (-0.3, -1, -0.35), (1500, 1000), 0.03, not_named("outlet_tube"), None), "From the other side: this face lies on the printer's bed, the post goes against it, and the nut of the screw on top slides in here"),
    ]
    return contact_sheet([v for v, _ in views], [n for _, n in views], 2)


def cassette(g: Geometry):
    """How a cassette hangs, and how its filter bar meets the filters."""
    lay = M.Layout(g.p)
    tg = A.bar_geometry(g, 6)
    hung = A.cassette(g, 6) + [A.Placed("hanger", F.hanger(lay), "hanger", "")]
    post = A.Placed("frame_post", box(-10, 10, F.Y_POST, F.Y_POST + 20, F.Z0 - 150, F.Z1 + 60), "extrusion", "")
    fixed = [A.Placed("cradle", F.cradle(lay, 1), "cradle", ""), post]
    x = tg.hub_x[3]
    cut = cut_side(hung, x, x + 12.0)
    near = box(-200, 200, -60, 40, tg.z_rim - 60, tg.z_top + 12)
    cut = [dataclasses.replace(p, shape=p.shape & near) for p in cut if (p.shape & near) is not None and (p.shape & near).solids()]
    views = [
        (draw(hung + fixed, (-0.5, 1, -0.45), (1000, 1100)), "A cassette on its cradle, with the filter bar down"),
        (draw([p.moved(z=M.HANG_LEN + 8.0) for p in hung] + fixed, (0.75, -1, -0.5), (1000, 1100), dims=False), "From behind, lifted off: the hanger (orange) drops into the cradle (blue)"),
        (draw(cut, (1, 0, 0), (1000, 1100), 0.03), "Cut through one spring of the bar: the tube's O-ring (red) on the rim of a filter's hub"),
        (draw([A.Placed("filter_bar", T.filter_bar(tg), "filter_bar", "")], (-0.4, 0.8, 1.0), (1000, 1100), 0.04), "The filter bar from below: a leaf spring and a funnel for each vial"),
    ]
    return contact_sheet([v for v, _ in views], [n for _, n in views], 2)


def frame_plate(g: Geometry, positions: dict):
    lay = M.Layout(g.p)
    items = []
    for n, places in positions.items():
        shape = to_print(F.part(lay, n), F.PRINT_UP[n])
        color = "hanger" if n == "hanger" else "cradle" if n.startswith("cradle") else "guide" if n == "outlet_guide" else "bed"
        items += [A.Placed(n, Pos(x, y, 0) * shape, color, "") for x, y in places]
    bed = A.Placed("bed", box(0, g.p.printer.bed_x, 0, g.p.printer.bed_y, -2, 0), "extrusion", "")
    return draw([bed] + items, (-0.4, 1, -1.3), (1000, 750), dims=not_named("bed"), rest=None)


def draw_all(g: Geometry, positions: dict, out: Path, sg: S.Geometry | None = None, selector_positions: dict | None = None, frame_positions: dict | None = None) -> list[Path]:
    pictures = [
        ("whole", whole), ("steps", steps), ("section", section), ("restrictors", restrictors), ("exploded", exploded),
        ("plate", lambda g: print_plate(g, positions)),
    ]
    if sg is not None:
        pictures += [
            ("selector", lambda g: selector_whole(sg)), ("selector_inside", lambda g: selector_inside(sg)),
            ("selector_exploded", lambda g: selector_exploded(sg)), ("selector_plate", lambda g: selector_plate(sg, selector_positions)),
            ("magazine", magazine), ("frame", frame), ("outlet", outlet), ("rig", lambda g: R.plan(M.Layout(g.p))), ("cassette", cassette), ("magazine_plate", lambda g: frame_plate(g, frame_positions)),
        ]
    files = []
    for name, make in pictures:
        files.append(save(make(g), out / f"{name}.png"))
        print(f"  {name}.png", flush=True)
    return files
