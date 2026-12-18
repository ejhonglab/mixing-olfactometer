"""Draw the sketches of septum.py and septum_stage.py (``make sketch``).

    python -m dock.septum_pictures --out out
    python -m dock.septum_pictures --out out --only cuts stage

For each design, the steps of loading a cassette by hand, as one picture and
as an animation that shows a step every few seconds; the same for the stage
of params.toml, which changes sets and washes the needles by itself, with its
laser-cut plates; and cuts that show where the needles end.  They are not
part of a build, as they take about half a minute per pose.  The framing, the
callouts and the animations are cad-render's.
"""

from __future__ import annotations

import argparse
import dataclasses
import sys
import time
from pathlib import Path

from cad_build.geom import box
import numpy as np
from cad_render import Extent, Mesh, Shot, animation, contact_sheet, draw_callouts, mesh_of, save
from PIL import Image, ImageDraw, ImageFont

from . import assembly as A
from . import septum as P
from . import septum_stage as G
from .params import load
from .pictures import cut_front, cut_side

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


def shot(poses: list[list[Mesh]], view=VIEW, size=SIZE, side: int = SIDE) -> Shot:
    """Frames every pose of a scene alike, with room for the title and the callouts."""
    return Shot(poses, view, size, top=TOP, side=side)


def marks(callouts) -> list:
    """Callouts as septum.py and septum_stage.py give them, with their colours' names turned into colours."""
    return [(text, point, INK[colour]) for text, point, colour in callouts]


def sheet(frames: list[Image.Image], columns: int = 2) -> Image.Image:
    return contact_sheet(frames, columns=columns, frame=True)


def draw_sized(frame: Shot, meshes: list[Mesh], title: str, text: str, notes, extent: Extent) -> Image.Image:
    """As ``frame.draw``, with dimension lines for ``extent`` as well."""
    img = Image.new("RGB", frame.size, "white")
    img.paste(frame.render(meshes, dimensions=[extent]), (0, frame.top))
    d = ImageDraw.Draw(img)
    d.text((18, 12), title, fill=(20, 20, 20), font=ImageFont.load_default(size=27))
    d.multiline_text((18, 52), text, fill=(20, 20, 20), font=ImageFont.load_default(size=21), spacing=5)
    draw_callouts(img, [(t, frame.px(p), c) for t, p, c in marks(notes)], top=frame.top)
    return img


def by_hand(design: int) -> list[Image.Image]:
    """Loading a cassette by hand, one picture per step."""
    steps = P.steps(design)
    poses = [meshes_of(P.items(design, lift=s.lift, plate_lift=s.plate_lift, outlets=s.outlets)) for s in steps]
    frame = shot(poses)
    return [
        frame.draw(m, P.TITLE[design], f"Step {i + 1} of {len(steps)}. {s.text}", marks(P.callouts(design, s)))
        for i, (m, s) in enumerate(zip(poses, steps))
    ]


STAGE_VIEW = (-1.0, 0.75, -0.5)  # from the front and the left, so that the tray's travel shows


def stage(p=None) -> list[Image.Image]:
    """The stage of params.toml going from one set to the next by way of the wash rows, one picture per move."""
    st = G.Geometry(p or load(ROOT / "params.toml"))
    steps = G.steps(st)
    title = f"The stage: {st.rows} row{'s' if st.rows > 1 else ''} of six vials per set, {st.sets} sets and the wash rows"
    poses = [meshes_of(G.items(st, s.at, s.down), 0.12) for s in steps]
    # its size as a build checks it against the room, with space under the drawing for the lines
    w, d, h = st.size()
    front = max(st.rail_len / 2, st.half)
    size = Extent((-w / 2, -front, 0.0), (w / 2, d - front, h))
    room = Mesh(np.array([[-w / 2, -front, -150.0], [w / 2, d - front, h + 20.0]]), np.zeros((0, 3), dtype=np.int64))
    frame = shot(poses + [[room]], STAGE_VIEW, STAGE_SIZE, side=330)
    return [draw_sized(frame, m, title, f"Step {i + 1} of {len(steps)}. {s.text}", G.callouts(st, s), size) for i, (m, s) in enumerate(zip(poses, steps))]


def plates(p=None, px: float = 2.0) -> Image.Image:
    """The stage's laser-cut plates, side by side, as the SVG files of a build have them."""
    st = G.Geometry(p or load(ROOT / "params.toml"))
    flats, gap, top = G.flats(st), 30.0, 70
    w = sum(f.size[0] for f in flats) + gap * (len(flats) + 1)
    h = max(f.size[1] for f in flats) + 2 * gap
    img = Image.new("RGB", (round(w * px), round(h * px) + top), "white")
    d = ImageDraw.Draw(img)
    d.text((18, 12), "The stage's plates for the laser cutter (out/laser/*.svg): red is cut", fill=(20, 20, 20), font=ImageFont.load_default(size=27))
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
        d.text((fx(f.x0), fy(f.y0) + 8), f"{f.name}\n{f.size[0]:.0f} x {f.size[1]:.0f} mm, {f.t:g} mm sheet" + (f", {n} of them" if n > 1 else ""), fill=(40, 40, 40), font=ImageFont.load_default(size=17))
        x0 += f.size[0] + gap
    return img


def lift(p=None) -> Image.Image:
    """The stage's lift, cut through the middle of the head: what the leadscrew hangs from, and what it turns in.  Head down, and head up."""
    st = G.Geometry(p or load(ROOT / "params.toml"))
    wanted = ("posts", "beam", "lift_", "bridge", "spines", "head_plate", "bushing_blocks", "needle_bar_", "inlet_", "outlet_needles_", "outlet_fittings_", "lid", "head_switch")
    low, top = st.lid_top - 6.0, st.size()[2]
    poses, notes = [], []
    for down in (True, False):
        up = 0.0 if down else st.drop
        items = [i for i in G.items(st, 1, down) if i.name.startswith(wanted)]
        poses.append(meshes_of(cut_front(items, 0.0, (low, top + 5.0), (-G.HEAD_X - 12.0, G.HEAD_X + 12.0)), 0.05))
        nut_top = st.z_bridge + G.BRIDGE_T + up
        notes.append([
            ("stepper with a 5:1 gearbox", (-G.MOTOR / 2, 0, top - G.GEAR_MOTOR_L / 2), "ink"),
            ("coupler: gearbox shaft\nto leadscrew", (-G.COUPLER_D / 2, 0, G._lift_z(st)[0] + G.COUPLER_L / 2), "ink"),
            ("beam of 20 mm extrusion,\nscrewed to the posts' tops", (-70.0, 0, st.post + G.BED / 2), "ink"),
            ("two flanged bearings (KFL08), under\nand on the beam: keep it upright", (-24.0, 0, st.post - 6.5), "ink"),
            ("collar outside each bearing: the lower\none takes the needles' push", (G.COLLAR_D / 2, 0, st.post - G.FLANGE[2] - G.COLLAR_L / 2), "odor"),
            ("leadscrew T8, 2 mm lead:\nit turns, and does not move", (4.0, 0, (st.post - 13.0 + nut_top + 3.5) / 2), "odor"),
            ("brass nut: its flange lies on the\nbridge, held by four M3 screws", (G.NUT_FLANGE / 2, 0, nut_top + 1.7), "odor"),
            ("bridge, printed: stands on the\nhead's two spines", (G.BRIDGE_X, 0, st.z_bridge + G.BRIDGE_T / 2 + up), "ink"),
            ("the leadscrew's end is free:\nonly the nut steadies it", (-4.0, 0, st.z_bridge - 2.0), "odor"),
            ("spine of 20 mm extrusion\n(the one behind)", (-60.0, st.spine_y, st.z_head + st.t + G.BED / 2 + up), "ink"),
            ("head's plate, with the\nneedle bars under it", (60.0, 0, st.z_head + st.t / 2 + up), "ink"),
            ("block with a sleeve bearing,\non a 1/2 in post", (G.POST_X - 6.0, 0, st.z_head + st.t + 20.0 + up), "ink"),
        ])
    frame = shot(poses, (0, 1, 0), (1300, 960), side=300)
    title = "The stage's lift, cut through the middle of the head"
    texts = ("Head down: the needles are in. The nut is at the leadscrew's end.", f"Head up by {st.drop:.0f} mm: the nut has climbed the leadscrew, whose end is now between the bridge's feet, 3 mm above the plate.")
    return sheet([frame.draw(m, title, t, marks(n)) for m, t, n in zip(poses, texts, notes)])


def _crop(items, keep) -> list:
    out = []
    for i in items:
        common = i.shape & keep
        if common is not None and common.solids():
            out.append(dataclasses.replace(i, shape=common))
    return out


def sensors(p=None) -> Image.Image:
    """Where the stage's six sensors are: three Hall switches under the tray, a switch at its home, and two on a post for the head."""
    st = G.Geometry(p or load(ROOT / "params.toml"))
    size, panels = (1300, 960), []
    zc = st.zc

    # 1. the Hall switches, cut along the tray's travel through the middle one, with set 2 over them
    at = min(2, st.sets)
    x = G.SENSOR_X[1]
    names = ("table", "tray_floor", "tray_holes", "magnets", "row_sensor", "vials_", "rail", "blocks", "risers")
    keep = box(x - 0.01, x + 30.0, G.SENSOR_Y - 75.0, G.SENSOR_Y + 75.0, -8.0, st.z_pocket + st.t + 4.0)
    m = meshes_of(_crop([i for i in G.items(st, at, False) if i.name.startswith(names)], keep), 0.03)
    notes = [
        ("Hall switch: three of them,\nside by side across the tray", (x, G.SENSOR_Y, zc - 2.6), "odor"),
        ("printed holder, on the breadboard\nbetween a roller and a rail", (x, G.SENSOR_Y - 5.0, zc / 2), "ink"),
        ("one screw into a hole\nof the breadboard", (x, 2 * G.GRID, 9.0), "ink"),
        ("magnet in the tray's floor, 1.2 mm\nover its switch: this group's number", (x, G.SENSOR_Y, zc + 1.5), "odor"),
        ("the next group's magnets:\none group of rows further", (x, G.SENSOR_Y + st.group, zc + 1.5), "odor"),
        ("tray's floor (the vials stand on it)", (x, G.SENSOR_Y - 60.0, zc + st.t / 2), "ink"),
        ("breadboard", (x, G.SENSOR_Y + 60.0, -4.0), "ink"),
    ]
    text = f"Cut along the tray's travel. Each group of rows has magnets over up to three switches: its number in binary.\nHere set {at} (number {st.code(at)}) is under the head. The switches read 0 between groups."
    panels.append(shot([m], (1, 0, 0), size, side=320).draw(m, "Row sensors: Hall switches under the tray's floor", text, marks(notes)))

    # 2. the home switch, from behind, with the wash rows under the head
    names = ("table", "rail", "tray_floor", "tray_holes", "lid", "standoffs", "home_switch", "row_screw", "row_bearing", "row_coupler", "row_motor", "blocks", "risers", "wash_", "vials_")
    keep = box(-G.TRAY_X - 30.0, 40.0, st.half - 70.0, st.half + G.BACK + 15.0, -12.7, st.lid_top + 8.0)
    m = meshes_of(_crop([i for i in G.items(st, 0, False) if i.name.startswith(names)], keep), 0.06)
    sx, sy, sz = -G.TRAY_X + 2.0 + G.SWITCH[0] / 2, st.half + 1.7, zc + st.t / 2
    notes = [
        ("microswitch: its lever is pressed by\nthe back edge of the tray's floor", (sx, sy + G.SWITCH[1] / 2, sz + G.SWITCH[2] / 2), "odor"),
        ("printed post, on the breadboard", (sx, sy + G.SWITCH[1], zc / 2), "ink"),
        ("tray, at home: the wash rows\nare under the head", (-G.TRAY_X + 30.0, st.half - 20.0, st.lid_top), "ink"),
        ("tray's leadscrew, its bearing,\ncoupler and stepper", (0.0, st.half + 30.0, G.AXIS_Z + 9.0), "ink"),
        ("rail, on 20 mm extrusion", (-G.RAIL_X, st.half + 30.0 if st.rail_len / 2 > st.half + 30.0 else st.half - 2.0, G.BED + G.RAIL_H), "ink"),
    ]
    text = "Seen from behind, with the wash rows under the head. This is where the tray is found\nafter power-up, and where it is between recordings."
    panels.append(shot([m], (0.8, -1.0, -0.6), size, side=320).draw(m, "Tray home: a microswitch behind the tray", text, marks(notes)))

    # 3 and 4. the head's two switches, cut just in front of them, with the head down and up
    names = ("posts", "head_switch", "bushing_blocks", "head_plate", "spines", "lid", "tray_floor", "tray_holes", "needle_bar_", "beam", "lift_bearings", "lift_collars")
    top = st.z_head + st.t + 30.0 + st.drop
    keep = box(G.POST_X - 60.0, G.HEAD_X + 14.0, G.HEAD_SWITCH_Y + 0.5, 300.0, st.lid_top - 12.0, top + 40.0)
    poses, both = [], []
    for down in (True, False):
        up = 0.0 if down else st.drop
        poses.append(meshes_of(_crop([i for i in G.items(st, 1, down) if i.name.startswith(names)], keep), 0.04))
        both.append([
            ("head up: the block's top\npresses this switch's lever", (G.POST_X, G.HEAD_SWITCH_Y, top + 1.7 + G.SWITCH[1] / 2), "odor"),
            ("head down: the plate's underside\npresses this one's", (G.POST_X, G.HEAD_SWITCH_Y, st.z_head - 1.7 - G.SWITCH[1] / 2), "odor"),
            ("printed clamps around the post\n(the post is in front of this cut)", (G.POST_X + 8.0, G.HEAD_SWITCH_Y, top + 1.7 + G.SWITCH[1] + 3.0), "ink"),
            ("head's block, which slides\non the post", (G.POST_X - 6.0, G.HEAD_SWITCH_Y, st.z_head + st.t + 15.0 + up), "ink"),
            ("head's plate", (G.POST_X - 40.0, G.HEAD_SWITCH_Y, st.z_head + st.t / 2 + up), "ink"),
            ("tray's lid", (G.POST_X - 30.0, G.HEAD_SWITCH_Y, st.lid_top - 1.5), "ink"),
        ])
    frame = shot(poses, (0, 1, 0), size, side=320)
    title = "Head up, head down: two microswitches on a post"
    texts = ("Head down, needles in: the lower switch is pressed. Cut just in front of the switches, beside the right post.", f"Head up by {st.drop:.0f} mm: the upper switch is pressed, and the tray may move.")
    panels += [frame.draw(m, title, t, marks(n)) for m, t, n in zip(poses, texts, both)]
    return sheet(panels)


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
    notes = [
        ("inlet needle: clean air in,\nto low in the headspace", (x, yi, zb + P.IN_TIP + 2.0), "air"),
        ("from a valve", (x, yi, zb + P.Z_IN_HUB + P.HUB_L + P.FITTING_L + 12.0), "air"),
        ("outlet needle: odor out,\nfrom just under the septum", (x, yo, zb + P.OUT_TIP + 1.0), "odor"),
        ("to the carrier tube", (x, yo, zb + P.Z_OUT_HUB + P.HUB_L + P.FITTING_L + 8.0), "odor"),
        ("septum, in an open-top cap", (x, P.Y - P.SEPTUM_R + 1.0, z_sep), "ink"),
        ("plate", (x, P.Y - 12.5, zb + P.Z_PLATE + P.PLATE_T / 2), "ink"),
        ("bar", (x, P.Y_BACK - 2.0, zb + P.Z_IN_HUB + 6.0), "ink"),
        ("odor in oil or water", (x, P.Y + 11.0, zb + P.WALL + 2.0), "ink"),
    ]
    panels.append(shot([m], across, size, side=side).draw(m, "A vial, cut through its middle (1 and 2)", "Both needles go through the septum, 8 mm apart.\nThe post is to the left, and the front to the right.", marks(notes)))

    xn = P.clamp_x()[3]
    y0, y1 = P._clamp_y()
    cz = zb + P.CARRIER_Z
    m = _cut(P.items(2), xn, xn + 2.4, box(-200, 200, P.CARRIER_Y - 8.0, y1 + 10.0, cz - 11.0, cz + 11.0))
    notes = [
        ("carrier tube, cut across:\nair flows along it to the fly", (xn, P.CARRIER_Y - 3.9, cz + 2.0), "odor"),
        ("the needle's end, in the bore", (xn, P.CARRIER_Y + 2.2, cz), "odor"),
        ("needle clamp", (xn, (y0 + y1) / 2, cz - 4.0), "ink"),
        ("an odor's outlet tube,\npushed over its needle", (xn, y1 + 6.0, cz + 1.3), "odor"),
    ]
    panels.append(shot([m], across, size, side=275).draw(m, "Outlets into the carrier tube, as now (1 and 2)", "Each outlet tube ends on a needle. A clamp holds six of them,\nand pushes them through holes in the tube's side.", marks(notes)))

    zc = zb + P.Z_CARRIER
    m = _cut(P.items(3), x, x + 14.5, box(-200, 200, -32, 30, zb + 30.0, zc + 30.0))
    notes = [
        ("carrier tube, cut across:\nair flows along it to the fly", (x, yo - 4.0, zc + 1.5), "odor"),
        ("outlet needle: odor out, from\nunder the septum straight up\ninto the carrier tube's bore", (x, yo, zb + P.Z_IN_HUB - 12.0), "odor"),
        ("inlet needle: clean air in", (x, yi, zb + P.IN_TIP + 6.0), "air"),
        ("from a valve", (x, yi, zb + P.Z_IN_HUB + P.HUB_L + P.FITTING_L + 16.0), "air"),
        ("arm of the bar, which\ncarries the carrier tube", (x, yo - 7.0, zc - 10.0), "ink"),
        ("septum", (x, P.Y - P.SEPTUM_R + 1.0, z_sep), "ink"),
    ]
    panels.append(shot([m], across, size, side=side).draw(m, "Outlets into the carrier tube in design 3", "The carrier tube lies over the row of vials. A plain needle for each vial\nis fixed in a hole in its underside, and goes through the septum.", marks(notes)))
    return sheet(panels, 3)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--only", nargs="+", default=["1", "2", "3", "stage", "lift", "sensors", "cuts"], choices=["1", "2", "3", "stage", "lift", "sensors", "cuts"])
    args = ap.parse_args(argv)
    out, t0 = Path(args.out), time.time()
    for name in args.only:
        if name == "cuts":
            files = [save(cuts(), out / "septum_cuts.png")]
        elif name == "lift":
            files = [save(lift(), out / "septum_stage_lift.png")]
        elif name == "sensors":
            files = [save(sensors(), out / "septum_stage_sensors.png")]
        elif name == "stage":
            frames = stage()
            files = [save(sheet(frames), out / "septum_stage.png"), animation(frames, out / "septum_stage.gif", seconds=SECONDS, scale=0.75), save(plates(), out / "septum_stage_plates.png")]
        else:
            frames = by_hand(int(name))
            files = [save(sheet(frames), out / f"septum_{name}.png"), animation(frames, out / f"septum_{name}.gif", seconds=SECONDS, scale=0.75)]
        print("  " + ", ".join(f.name for f in files) + f" ({time.time() - t0:.0f} s)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
