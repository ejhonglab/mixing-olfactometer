"""Parts placed as in use, for the pictures and the clearance checks."""

from __future__ import annotations

from dataclasses import dataclass

from build123d import Location, Pos, Rot

from . import parts, reference as ref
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
