"""Parts placed as in use, for the pictures and the clearance checks."""

from __future__ import annotations

import re
from dataclasses import dataclass

from build123d import Align, Cone, Location, Pos, Rot, Sphere, Torus

from . import frame as F
from . import magazine as M
from . import parts, reference as ref
from . import selector as S
from . import tops as T
from .params import Geometry

PALETTE = {
    "carrier": (0.93, 0.55, 0.20),
    "rig": (0.20, 0.55, 0.80),
    "lever": (0.25, 0.28, 0.33),
    "seal": (0.95, 0.80, 0.25),
    "oring": (0.75, 0.15, 0.15),
    "block": (0.70, 0.75, 0.82),
    "steel": (0.62, 0.64, 0.67),
    "barb": (0.80, 0.66, 0.35),
    "orifice": (0.85, 0.20, 0.45),
    "existing": (0.55, 0.60, 0.55),
    "extrusion": (0.78, 0.80, 0.83),
    "glass": (0.80, 0.90, 0.95),
    "cap": (0.20, 0.21, 0.24),
    "filter": (0.95, 0.95, 0.92),
    "tube": (0.90, 0.93, 0.95),
    "valve": (0.35, 0.37, 0.42),
    "unused": (0.80, 0.81, 0.84),
    "regulator": (0.25, 0.65, 0.40),
    "sensor": (0.55, 0.40, 0.75),
}


@dataclass
class Placed:
    name: str
    shape: object
    color: str
    half: str  # "carrier" or "rig": which one it moves with

    def moved(self, x=0.0, y=0.0, z=0.0) -> "Placed":
        return Placed(self.name, Pos(x, y, z) * self.shape, self.color, self.half)


def _turn(g: Geometry, shape, turned: float):
    """Turn the lever by ``turned`` degrees from open, about its pivot."""
    pivot = Pos(0, 0, g.pivot_z)
    return pivot * Rot(turned, 0, 0) * pivot.inverse() * shape


def carrier_half(g: Geometry, nuts: bool = True) -> list[Placed]:
    out = [Placed("carrier_frame", parts.carrier_frame(g), "carrier", "carrier"), Placed("carrier_block", ref.block(g, 0.0), "block", "carrier")]
    barb = ref.fitting()
    for i, x in enumerate(g.port_x):
        out.append(Placed(f"carrier_barb_{i + 1}", Location((x, 0, 0), (180, 0, 0)) * barb, "barb", "carrier"))
    for s, side in ((-1, "left"), (1, "right")):
        out.append(Placed(f"pin_{side}", ref.shoulder_screw(g, s, g.pin_z), "steel", "carrier"))
        out.append(Placed(f"pin_nut_{side}", ref.nut_x(g, s, g.pin_z), "steel", "carrier"))
        out.append(Placed(f"carrier_screw_{side}", ref.mount_screw(g, s, g.half, 31.75, 11.94), "steel", "carrier"))
    return out


def rig_half(g: Geometry, turned: float, lift: float | None = None) -> list[Placed]:
    """The removable half, with the lever turned from open by ``turned`` degrees.

    Args:
        g: dimensions
        turned: 0 is open, ``g.shut_deg`` is shut
        lift: height above shut; by default where the lever holds it
    """
    lift = g.rig_lift(turned) if lift is None else lift
    z = g.rig_z
    out = [Placed("rig_frame", parts.rig_frame(g), "rig", "rig"), Placed("rig_block", ref.block(g, z), "block", "rig")]
    out.append(Placed("seal_plate", parts.seal_plate(g), "seal", "rig"))
    at_dock = g.p.restrictor.at == "dock"
    top = ref.fitting(at_dock)
    for i, x in enumerate(g.port_x):
        out.append(Placed(f"oring_{i + 1}", ref.oring(g, x, lift < 0.01), "oring", "rig"))
        out.append(Placed(f"rig_barb_{i + 1}", Pos(x, 0, g.rig_top) * top, "orifice" if at_dock else "barb", "rig"))
    y, hz = parts.handle_at(g)
    for s, side in ((-1, "left"), (1, "right")):
        out.append(Placed(f"lever_arm_{side}", _turn(g, parts.lever_arm(g, s), turned), "lever", "rig"))
        out.append(Placed(f"handle_screw_{side}", _turn(g, ref.handle_screw(g, s, y, hz), turned), "steel", "rig"))
        out.append(Placed(f"pivot_{side}", ref.shoulder_screw(g, s, g.pivot_z), "steel", "rig"))
        out.append(Placed(f"pivot_nut_{side}", ref.nut_x(g, s, g.pivot_z), "steel", "rig"))
        out.append(Placed(f"rig_screw_{side}", ref.mount_screw(g, s, g.pivot_z, 25.4, g.half), "steel", "rig"))
    out.append(Placed("handle", _turn(g, parts.handle(g), turned), "lever", "rig"))
    return [p.moved(z=lift) for p in out] if lift else out


def mount(g: Geometry) -> list[Placed]:
    """What the carrier's block already sits on."""
    return [
        Placed("block_mount", ref.block_mount(), "existing", "carrier"),
        Placed("extrusion", ref.extrusion(ref.Z0 + 12.7, 25.87), "extrusion", "carrier"),
    ]


def vials(g: Geometry) -> list[Placed]:
    """The rest of the carrier, with its vials and tubing."""
    out = [Placed("vial_holder", ref.vial_holder(), "existing", "carrier")]
    for i, x in enumerate(ref.vial_x()):
        n = i + 1
        out += [
            Placed(f"vial_{n}", ref.vial(x), "glass", "carrier"),
            Placed(f"cap_{n}", ref.cap(x), "cap", "carrier"),
            Placed(f"needles_{n}", ref.needles(x), "steel", "carrier"),
            Placed(f"outlet_needle_{n}", ref.outlet_needle(x), "steel", "carrier"),
            Placed(f"filter_{n}", ref.air_filter(x), "filter", "carrier"),
        ]
        if i < g.p.block.ports:
            out.append(Placed(f"carrier_tube_{n}", ref.carrier_tube(g, i), "tube", "carrier"))
    return out


MANIFOLD_Z = 135.0
# Which valve is drawn as the normally open one: (index along X, row).  It is
# unplugged, and its outlet is capped.
NORMALLY_OPEN = (5, 1)


def valve_manifold(g: Geometry, lift: float = 0.0, tubes: bool = True, ends: bool = True) -> list[Placed]:
    """A 12-valve manifold above the dock, its front row feeding this dock.

    Args:
        g: dimensions
        lift: height of the dock's upper half above shut
        tubes: include the tubing to the dock
        ends: include the air inlet, pressure sensor and regulator
    """
    z, y = MANIFOLD_Z, ref.MAN_ROW
    at_valve = g.p.restrictor.at == "valve"
    out = [Placed("manifold", ref.manifold(g, z, y), "block", "fixed")]
    if ends:
        colors = {"regulator": "regulator", "sensor": "sensor"}
        for name, shape in (ref.supply_end(z, y) | ref.regulator_end(z, y)).items():
            out.append(Placed(name, shape, colors.get(name, "barb"), "fixed"))
    fit = ref.fitting(at_valve)
    for i, x in enumerate(ref.MAN_PORT_X):
        for row in (-1, 1):
            n, at = f"{i + 1}{'f' if row < 0 else 'b'}", Location((x, y + row * ref.MAN_ROW, z), (180, 0, 0))
            unused = (i, row) == NORMALLY_OPEN
            out.append(Placed(f"valve_{n}", ref.valve(x, row, z, y), "unused" if unused else "valve", "fixed"))
            if unused:
                out.append(Placed("outlet_plug", at * ref.plug(), "steel", "fixed"))
            else:
                out.append(Placed(f"valve_fitting_{n}", at * fit, "orifice" if at_valve else "barb", "fixed"))
        if tubes and i < g.p.block.ports:
            x1 = g.port_x[i]
            pts = [(x, 0.0, z - 4.0), (x1, 0.0, g.rig_top + lift + 4.0)]
            out.append(Placed(f"rig_tube_{i + 1}", ref.tube(pts, (0, 0, -1), (0, 0, -1)), "tube", "fixed"))
    return out


def labels(g: Geometry, *names: str) -> dict[str, str]:
    """What the pictures write next to these items, with the sizes of their fittings.

    Args:
        g: dimensions
        *names: of placed items; those that end in a number or a side, like
            ``valve_2f`` or ``pin_left``, share the text of the others of their kind
    """
    orifice, barb = f"Orifice fitting ({g.p.restrictor.part}-BR)\n10-32 male,\nbarb for 1/16 in ID tube", "Barb fitting\n10-32 male,\nbarb for 1/16 in ID tube"
    at_valve = g.p.restrictor.at == "valve"
    text = {
        "sensor": "Pressure sensor\n1/8 NPT male",
        "tee": "Tee\n1/8 NPT male to valve block,\n1/8 NPT female to sensor\nand to inlet barb",
        "inlet_barb": "Air inlet barb, from the MFCs\n1/8 NPT male,\nbarb for 1/8 in ID tube",
        "manifold": "Valve block\nends: 1/8 NPT female,\noutlets: 10-32 female",
        "valve": "Odor valve (normally closed)\n10-32 male stud",
        "valve_{}{}".format(NORMALLY_OPEN[0] + 1, "f" if NORMALLY_OPEN[1] < 0 else "b"): "Normally open valve\n(unplugged)\n10-32 male stud",
        "valve_fitting": orifice if at_valve else barb,
        "outlet_plug": "Plug with gasket\n10-32 male",
        "nipple": "Nipple\n1/8 NPT male, both ends",
        "regulator": "Back-pressure regulator\n1/8 NPT female, in and out",
        "carrier_barb": "Carrier air outlet barb\n1/8 NPT male,\nbarb for 1/4 in ID tube",
        "rig_tube": "Odor line tube\n1/16 in ID",
        "carrier_tube": "Tube to the filter\n1/16 in ID",
        "rig_frame": "Dock, upper half\n(lifts off with the tubes)",
        "carrier_frame": "Dock, lower half\n(stays with the vials)",
        "rig_block": "Upper junction block\n10-32 female ports",
        "carrier_block": "Lower junction block\n10-32 female ports",
        "rig_barb": barb if at_valve else orifice,
        "dock_barb": barb,
        "oring": "O-ring in the seal plate,\none per line",
        "seal_plate": "Seal plate,\nholds the O-rings",
        "handle": "Lever",
        "lever_arm": "Lever arm",
        "handle_screw": "Cap screw for the handle\n10-24 x 1 in",
        "pivot": "Shoulder screw, lever's pivot\n1/4 in shoulder, 10-24 thread",
        "pin": "Shoulder screw, pulled by lever\n1/4 in shoulder, 10-24 thread",
        "pivot_nut": "Nut, 10-24",
        "pin_nut": "Nut, 10-24",
        "rig_screw": "Cap screw and nut\n10-32 x 1 in",
        "carrier_screw": "Cap screw and nut\n10-32 x 1-1/4 in",
        "needles": "Needle hub\n(female luer)",
        "filter": "Charcoal filter\n(3 mL syringe)",
        "outlet_needle": "Outlet needle,\nto the carrier tube",
        "vial": "Odor vial",
        "vial_holder": "Vial holder",
        "extrusion": "20 mm extrusion",
    }
    out = {}
    for name in names:
        kind = re.sub(r"_(\d+[fb]?|left|right)$", "", name)
        # the lower block's barbs are carrier_barb_1 and so on, but carrier_barb is the regulator's
        kind = "dock_barb" if kind == "carrier_barb" and kind != name else kind
        out[name] = text.get(name) or text[kind]
    return out


# ----------------------------------------------------------------------
# The pinch selector
# ----------------------------------------------------------------------
PALETTE.update({
    "base": (0.20, 0.55, 0.80),
    "lid": (0.55, 0.75, 0.90),
    "bar": (0.95, 0.80, 0.25),
    "cam": (0.75, 0.15, 0.15),
    "coupler": (0.93, 0.93, 0.90),
    "encoder": (0.93, 0.55, 0.20),
    "board": (0.25, 0.50, 0.35),
    "key": (0.30, 0.70, 0.45),
    "soft": (0.93, 0.90, 0.80),
    "spring": (0.45, 0.50, 0.58),
    "motor": (0.20, 0.21, 0.24),
    "rack": (0.45, 0.62, 0.78),
    "hanger": (0.93, 0.55, 0.20),
    "cradle": (0.20, 0.55, 0.80),
    "filter_bar": (0.95, 0.80, 0.25),
    "bed": (0.30, 0.70, 0.45),
    "guide": (0.93, 0.55, 0.20),
})


def lid_screw_length(sg) -> int:
    """Shortest stock M3 screw that reaches through the lid and its nut."""
    return S.stock_length(sg.lid_t + (sg.z_top - sg.z_nut) + S.M3_NUT_H / 2)


def rack_screw_length(sg) -> int:
    """Shortest stock M3 screw that reaches from the tee rack's arm into the nut under the base."""
    return S.stock_length(S.RACK_FOOT + sg.p.selector.floor - 1.0)


def selector(sg, shaft_deg: float = 0.0, tubes: bool = True, hardware: bool = True, lid: bool = True, key: bool = False) -> list[Placed]:
    """Everything in one selector, with its shaft at ``shaft_deg``.

    ``half`` is "fixed", "shaft" (turns), "bar" (slides up and down) or "tube"
    (the tubes and their tees, which are not checked for clearance).

    Args:
        sg: selector dimensions
        shaft_deg: 0 shuts every set, 60 opens set 1, 120 set 2 and so on
        tubes: include the pinched tubes
        hardware: include the motor, encoder, springs, screws and nuts
        lid: include the lid, with its springs and screws
        key: include the zero key, around the coupler
    """
    c = sg.p.selector
    axis, turn = Pos(0, 0, sg.zs), Rot(shaft_deg, 0, 0)
    out = [Placed("selector_base", S.selector_base(sg), "base", "fixed"), Placed("encoder_cap", S.encoder_cap(sg), "encoder", "fixed")]
    out.append(Placed("tee_rack", S.tee_rack(sg), "rack", "fixed"))
    if lid:
        out.append(Placed("selector_lid", S.selector_lid(sg), "lid", "fixed"))
    for name, shape, color in (("hex_shaft", ref.hex_shaft(sg), "steel"), ("end_bush", S.end_bush(sg), "coupler"), ("coupler", S.coupler(sg), "coupler")):
        out.append(Placed(name, axis * turn * shape, color, "shaft"))
    for n, x in enumerate(sg.bay_x, start=1):
        up = sg.bar_lift(n, shaft_deg)
        out.append(Placed(f"cam_{n}", axis * turn * Rot(-sg.lobe_deg(n), 0, 0) * Pos(x, 0, 0) * S.cam(sg), "cam", "shaft"))
        out.append(Placed(f"pinch_bar_{n}", Pos(x, 0, up) * S.pinch_bar(sg), "bar", "bar"))
        if tubes:
            for i, dx in enumerate(sg.tube_dx, start=1):
                out.append(Placed(f"tube_{n}_{i}", Pos(x + dx, 0, 0) * ref.pinch_tube(sg, sg.gap_shut + up, reach_in=sg.yo + 2.0), "soft", "tube"))
                out.append(Placed(f"branch_{n}_{i}", ref.branch(sg, x + dx, sg.rack_z[i - 1]), "soft", "tube"))
                if n < c.sets:  # the last branch is the end of the line's own tube
                    out.append(Placed(f"tee_{n}_{i}", ref.tee(sg, x + dx, sg.rack_z[i - 1]), "coupler", "tube"))
        if hardware and lid:
            for i, dx in enumerate(sg.spring_dx, start=1):
                out.append(Placed(f"spring_{n}_{i}", Pos(x + dx, 0, 0) * ref.spring(sg, up), "spring", "bar"))
    if tubes:
        out += [Placed(f"header_{i + 1}", ref.header(sg, i), "soft", "tube") for i in range(c.lines)]
    if key:
        out.append(Placed("zero_key", S.zero_key(sg), "key", "fixed"))
    if not hardware:
        return out
    for x, side in zip(sg.rack_x, ("left", "right")):
        out.append(Placed(f"rack_screw_{side}", Pos(x, sg.rack_screw_y, S.RACK_FOOT) * ref.m3_screw(rack_screw_length(sg)), "steel", "fixed"))
        out.append(Placed(f"rack_nut_{side}", Pos(x, sg.rack_screw_y, -c.floor + S.M3_NUT_H / 2) * ref.m3_nut(), "steel", "fixed"))
    body, shaft = ref.nema17(sg)
    out += [Placed("motor", body, "motor", "fixed"), Placed("motor_shaft", axis * turn * axis.inverse() * shaft, "steel", "shaft")]
    out += [Placed("encoder_board", ref.encoder_board(sg), "board", "fixed"), Placed("magnet", axis * turn * ref.magnet(sg), "steel", "shaft")]
    nut = ref.m3_nut()
    if lid:
        screw = ref.m3_screw(lid_screw_length(sg))
        for i, x in enumerate(sg.lid_x, start=1):
            for s, side in ((-1, "front"), (1, "back")):
                out.append(Placed(f"lid_screw_{i}_{side}", Pos(x, s * sg.lid_y, sg.z_top + sg.lid_t) * screw, "steel", "fixed"))
                out.append(Placed(f"lid_nut_{i}_{side}", Pos(x, s * sg.lid_y, sg.z_nut) * nut, "steel", "fixed"))
    for s, side in ((-1, "front"), (1, "back")):
        out.append(Placed(f"cap_screw_{side}", Pos(sg.x_cap, s * sg.cap_screw_y, sg.zs) * Rot(0, -90, 0) * ref.m3_screw(sg.cap_screw), "steel", "fixed"))
        out.append(Placed(f"cap_nut_{side}", Pos(sg.x_cap_nut, s * sg.cap_screw_y, sg.zs) * Rot(0, 90, 0) * nut, "steel", "fixed"))
    h = sg.p.motor.holes / 2
    for sy in (-1, 1):
        for sz in (-1, 1):
            name = f"motor_screw_{'front' if sy < 0 else 'back'}_{'low' if sz < 0 else 'high'}"
            out.append(Placed(name, Pos(sg.x_plate, sy * h, sg.zs + sz * h) * Rot(0, -90, 0) * ref.m3_screw(S.PLATE + 3.5), "steel", "fixed"))
    xscrew = S.coupler_span(sg)[3]
    m = sg.p.motor
    grub = Pos(xscrew, 0, -m.shaft_d / 2 + m.flat - sg.set_screw) * ref.m3_set_screw(sg.set_screw)
    out.append(Placed("coupler_screw", axis * turn * grub, "steel", "shaft"))
    out.append(Placed("coupler_nut", axis * turn * Pos(xscrew, 0, -sg.p.motor.shaft_d / 2 - 1.9 - S.M3_NUT_H / 2 - 0.2) * Rot(0, 0, 90) * nut, "steel", "shaft"))
    return out


# ----------------------------------------------------------------------
# The magazine
# ----------------------------------------------------------------------
def cassette(g: Geometry, lines: int, bar: bool = True) -> list[Placed]:
    """A loaded cassette as it hangs in the magazine, drawn with as few solids
    as will do: without its block, which is not used there, and with its
    hanger and filter bar."""
    xs = ref.vial_x()[:lines]
    add = lambda shapes: S._sum(list(shapes))  # noqa: E731
    out = [
        Placed("holder", ref.vial_holder(), "existing", ""),
        Placed("post", ref.extrusion(ref.Z0 + 12.7, 25.87), "extrusion", ""),
        Placed("vials", add(ref.vial(x) for x in xs), "glass", ""),
        Placed("caps", add(ref.cap(x) for x in xs), "cap", ""),
        Placed("filters", add(ref.air_filter(x) + ref.needles(x, tip=False) for x in xs), "filter", ""),
        Placed("outlet_needles", add(ref.outlet_needle(x) for x in xs), "steel", ""),
    ]
    if bar:
        tg = bar_geometry(g, lines)
        out.append(Placed("filter_bar", T.filter_bar(tg, loaded=True), "filter_bar", ""))
        o, t = g.p.tops, g.p.tube
        zo = tg.z_rim + (1 - T.SQUEEZE) * o.oring_cs / 2
        out.append(Placed("bar_orings", add(Pos(x, tg.y, zo) * Torus(tg.seal_d / 2, o.oring_cs / 2) for x in tg.hub_x), "oring", ""))
        out.append(Placed("bar_tubes", add(ref.cyl_z(t.od / 2, tg.z_rim + 0.5, tg.z_top + 25.0, x=x, y=tg.y) for x in tg.hub_x), "soft", ""))
        out += bar_hardware(tg)
    return out


def bar_geometry(g: Geometry, lines: int) -> T.Geometry:
    import dataclasses

    return T.Geometry(dataclasses.replace(g.p, selector=dataclasses.replace(g.p.selector, lines=lines)))


def bar_hardware(tg: T.Geometry) -> list[Placed]:
    """The T-bolt and wing nut that hold a filter bar, and the screw it rests on."""
    y = tg.y_back
    bolt = ref.cyl_y(2.5, y - T.SADDLE_T - 9.0, y + 4.0, z=tg.z_bolt) + ref.box(-6.0, 6.0, y - T.SADDLE_T - 9.0, y - T.SADDLE_T - 5.0, tg.z_bolt - 3.0, tg.z_bolt + 3.0)
    stop = ref.cyl_y(4.75, y - 2.75, y + 0.3, z=tg.z_stop - 4.75) + ref.cyl_y(2.5, y, y + 5.0, z=tg.z_stop - 4.75)
    return [Placed("bar_bolt", bolt, "steel", ""), Placed("bar_stop", stop, "steel", "")]


def hang(lay: M.Layout, pl: M.Place) -> list[Placed]:
    """The hanger on a cassette, and the cradle it sits in, where the cassette of ``pl`` hangs."""
    return [Placed("hanger", pl.at * F.hanger(lay), "hanger", ""), Placed("cradle", pl.at * F.cradle(lay, pl.set), "cradle", "")]


def frame(lay: M.Layout) -> list[Placed]:
    """The frame's extrusion, the bed under the carrier tube, that tube with its guide at the fly, and the locators."""
    out = [Placed(b.name, ref.bar(b), "extrusion", "") for b in lay.bars()]
    out.append(Placed("tube_bed", F.tube_bed(lay), "bed", ""))
    x0, x1 = lay.tube_x
    out.append(Placed("carrier_tube", ref.cyl_x(M.TUBE_OD / 2, x0, x1, z=lay.tube_z) - ref.cyl_x(M.TUBE_BORE / 2, x0 - 1, x1 + 1, z=lay.tube_z), "tube", ""))
    out.append(Placed("outlet_tube", F.outlet_tube(lay), "tube", ""))
    out.append(Placed("outlet_guide", lay.outlet_at * F.outlet_guide(lay), "guide", ""))
    y = M.CORE + M.DEPTH
    for name, s in (("left", -1), ("right", 1)):
        out.append(Placed(f"locator_{name}", Pos(s * lay.col, y, -M.FLOOR - M.RAIL) * F.locator(lay), "bed", ""))
    return out


OBJECTIVE = (17.0, 3.5, 14.0, 75.0)  # radius of the one drawn, radius of its front, length of its taper, and its whole length
FOIL = (97.0, 30.0, F.INCH / 8)  # the fly's holder: an acrylic strip (its width is a guess), on magnets as thick as it is


def rig(lay: M.Layout) -> list[Placed]:
    """What is around the outlet on the rig, for the pictures: the fly in its holder under the
    objective, and the posts and clamp that carry the guide (1/2 in posts, as the rigs have).
    In the guide's plane (x is s): ``lay.outlet_at`` puts it in the magazine."""
    o = lay.outlet
    (xf, zf), (xp, zp), y1, r = o.fly, F.guide_post(lay), F.GUIDE_Y[1], F.POST_R
    table = -M.UP
    yv, xv = y1 + 45.0, xp - 2 * r - 3.0  # the upright post stands beside the tube, behind the one on the guide
    u, g = lay.p.outlet, lay.p.rig
    # the fly hangs under the foil, over the hole in the stage's ring; the hole's edge nearest the tube is ring_edge away
    xr = xf - u.ring_edge + g.ring_hole / 2
    z_ring = zf - u.ring_below
    ring = ref.cyl_z(g.ring_d / 2, z_ring, z_ring + g.ring_t, x=xr) - ref.cyl_z(g.ring_hole / 2, z_ring - 1, z_ring + g.ring_t + 1, x=xr)
    long, wide, thick = FOIL
    plate = ref.box(xf - long / 2, xf + long / 2, -wide / 2, wide / 2, zf, zf + thick) - ref.cyl_z(1.5, zf - 1, zf + thick + 1, x=xf)
    magnets = [ref.cyl_z(F.INCH / 8, z_ring + g.ring_t, zf, x=xf + sx * (long / 2 - 8.0)) for sx in (-1, 1) if abs(xf + sx * (long / 2 - 8.0) - xr) > g.ring_hole / 2 + 4.0]
    ro, rt, taper, long = OBJECTIVE
    zo = zf + lay.p.outlet.working_distance
    objective = Pos(xf, 0, zo) * Cone(rt, ro, taper, align=(Align.CENTER, Align.CENTER, Align.MIN)) + ref.cyl_z(ro, zo + taper, zo + long, x=xf)
    return [
        Placed("fly", Pos(xf, 0, zf - 1.5) * Sphere(2.0), "oring", ""),
        Placed("fly_holder", plate, "tube", ""),
        Placed("stage_ring", ring, "lever", ""),
        *[Placed(f"holder_magnet_{i}", m, "lever", "") for i, m in enumerate(magnets)],
        Placed("objective", objective, "steel", ""),
        Placed("guide_post", ref.cyl_y(r, y1, y1 + 75.0, x=xp, z=zp), "steel", ""),
        Placed("guide_clamp", ref.box(xv - r - 6.0, xp + r + 6.0, yv - 12.7, yv + 12.7, zp - 12.7, zp + 12.7), "lever", ""),
        Placed("upright_post", ref.cyl_z(r, table + 40.0, zp + 30.0, x=xv, y=yv), "steel", ""),
        Placed("post_holder", ref.cyl_z(12.7, table, table + 76.0, x=xv, y=yv), "lever", ""),
    ]


def clamps(lay: M.Layout) -> list[Placed]:
    """The needle clamps, each a block on the bed."""
    out = []
    along, deep, thick = M.CLAMP
    z0 = lay.tube_z - M.CLAMP_UNDER
    for pl in lay.places:
        x, side = pl.row
        y0, y1 = sorted((side * (M.TUBE_OD / 2 + 0.5), side * (M.TUBE_OD / 2 + 0.5 + deep)))
        out.append(Placed(f"clamp_{pl.set}_{pl.lines}", ref.box(x - along / 2 + 0.5, x + along / 2 - 0.5, y0, y1, z0, z0 + thick), "lever", ""))
    return out


def on_top(g: Geometry, lay: M.Layout) -> dict[str, list[Placed]]:
    """Both selectors and both docks, by name, where they sit on the frame."""
    out = {}
    for lines in (6, 5):
        at, sg = lay.selector_at(lines)
        keep = ("selector_base", "selector_lid", "encoder_cap", "coupler", "motor", "tee_rack")
        out[f"selector for {lines}"] = [Placed(f"selector{lines}_{it.name}", at * it.shape, it.color, "") for it in selector(sg, 0.0, tubes=False) if it.name in keep]
        at = lay.dock_at(lines)
        dock = [it for it in carrier_half(g) + rig_half(g, g.shut_deg) if not it.name.startswith("oring")] + [Placed("block_mount", ref.block_mount(), "existing", "")]
        out[f"dock for {lines}"] = [Placed(f"dock{lines}_{it.name}", at * it.shape, it.color, "") for it in dock]
    return out


def magazine(g: Geometry, lay: M.Layout) -> list[Placed]:
    out = frame(lay) + clamps(lay)
    drawn = {n: cassette(g, n) for n in (6, 5)}
    for pl in lay.places:
        out += [Placed(f"set{pl.set}_{pl.lines}_{c.name}", pl.at * c.shape, c.color, "") for c in drawn[pl.lines]]
        out += [Placed(f"set{pl.set}_{pl.lines}_{c.name}", c.shape, c.color, "") for c in hang(lay, pl)]
    for items in on_top(g, lay).values():
        out += items
    return out
