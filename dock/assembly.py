"""Parts placed as in use, for the pictures and the clearance checks."""

from __future__ import annotations

from dataclasses import dataclass

from build123d import Location, Pos, Rot

from . import magazine as M
from . import parts, reference as ref
from . import selector as S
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
})


def lid_screw_length(sg) -> int:
    """Shortest stock M3 screw that reaches through the lid and its nut."""
    return S.stock_length(sg.lid_t + (sg.z_top - sg.z_nut) + S.M3_NUT_H / 2)


def selector(sg, shaft_deg: float = 0.0, tubes: bool = True, hardware: bool = True, lid: bool = True, key: bool = False) -> list[Placed]:
    """Everything in one selector, with its shaft at ``shaft_deg``.

    ``half`` is "fixed", "shaft" (turns) or "bar" (slides up and down).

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
                out.append(Placed(f"tube_{n}_{i}", Pos(x + dx, 0, 0) * ref.pinch_tube(sg, sg.gap_shut + up), "soft", "tube"))
        if hardware and lid:
            for i, dx in enumerate(sg.spring_dx, start=1):
                out.append(Placed(f"spring_{n}_{i}", Pos(x + dx, 0, 0) * ref.spring(sg, up), "spring", "bar"))
    if key:
        out.append(Placed("zero_key", S.zero_key(sg), "key", "fixed"))
    if not hardware:
        return out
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
# The magazine (a layout sketch)
# ----------------------------------------------------------------------
def cassette(g: Geometry, lines: int) -> list[Placed]:
    """A loaded cassette, drawn with as few solids as will do."""
    xs = ref.vial_x()[:lines]
    add = lambda shapes: S._sum(list(shapes))  # noqa: E731
    return [
        Placed("holder", ref.vial_holder() + ref.block_mount(), "existing", ""),
        Placed("post", ref.extrusion(ref.Z0 + 12.7, 25.87), "extrusion", ""),
        Placed("block", ref.block(g, 0.0), "block", ""),
        Placed("vials", add(ref.vial(x) for x in xs), "glass", ""),
        Placed("caps", add(ref.cap(x) for x in xs), "cap", ""),
        Placed("filters", add(ref.air_filter(x) + ref.needles(x) for x in xs), "filter", ""),
    ]


def magazine(g: Geometry, layout: M.Layout) -> list[Placed]:
    out = []
    drawn = {n: cassette(g, n) for n in (6, 5)}
    for pl in layout.places:
        out += [Placed(f"set{pl.set}_{pl.lines}_{c.name}", pl.at * c.shape, c.color, "") for c in drawn[pl.lines]]
        x, side = pl.row
        along, deep, thick = M.CLAMP
        y0, y1 = sorted((side * M.TUBE_OD / 2, side * (M.TUBE_OD / 2 + deep)))
        out.append(Placed(f"clamp_{pl.set}_{pl.lines}", ref.box(x - along / 2, x + along / 2, y0, y1, layout.tube_z - thick / 2, layout.tube_z + thick / 2), "lever", ""))
    x0, x1 = layout.tube_x
    out.append(Placed("carrier_tube", ref.cyl_x(M.TUBE_OD / 2, x0 - 30, x1, z=layout.tube_z) - ref.cyl_x(M.TUBE_BORE / 2, x0 - 31, x1 + 1, z=layout.tube_z), "tube", ""))
    # the frame: a post inside each corner, and a rail along each side at the top of every level
    y, xp = M.CORE - M.RAIL / 2, M.WIDTH - M.DEPTH - M.RAIL / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(Placed(f"post_{sx}_{sy}", ref.box(sx * xp - 10, sx * xp + 10, sy * y - 10, sy * y + 10, 0, layout.height - M.RAIL), "extrusion", ""))
    for level in range(1, layout.p.magazine.levels + 1):
        top = level * layout.pitch - (0.0 if level == layout.p.magazine.levels else 2.0)
        for sy in (-1, 1):
            out.append(Placed(f"rail_{level}_{sy}", ref.rail(-M.WIDTH, M.WIDTH, sy * y, top), "extrusion", ""))
    for lines in (6, 5):
        at, sg = layout.selector_at(lines)
        keep = ("selector_base", "selector_lid", "encoder_cap", "coupler", "motor")
        out += [Placed(f"selector{lines}_{it.name}", at * it.shape, it.color, "") for it in selector(sg, 0.0, tubes=False) if it.name in keep]
    return out
