"""The checks run on each build: (name, passed, detail)."""

from __future__ import annotations

import math

from cad_build import checks
from cad_build.geom import to_print

from . import assembly as A
from . import flow, parts
from .params import Geometry

PETG_MPA = 15.0  # allowed, about a third of PETG's strength along the layers
HAND_N = 40.0
FAULT_PSI = 20.0  # every port at the supply's pressure


def statics(g: Geometry) -> dict[str, float]:
    """Forces in newtons and stress in MPa, with the dock shut."""
    v, s = g.p.lever, g.p.seal
    seal, fault = g.seal_force, g.pressure_force(FAULT_PSI)
    load = seal + fault
    # lever: torque to push the pins along the slot, plus friction at the pivots
    mu = 0.35
    torque = load * (g.D * math.tan(math.radians(g.lead_deg) + math.atan(mu)) + mu * 3.2)
    # hook: cantilever from the closed end of the slot to the pin
    rest = math.radians(v.travel_deg - g.shut_deg) * (g.D + g.slot_r + v.hook_w / 2)
    stress = load / 2 * (rest + g.slot_r) / (v.arm_t * v.hook_w**2 / 6)
    h, c = s.plate_t / 2, s.oring_cs / 2
    flat = math.pi * (c * c - h * h) / (4 * h)
    cover = (s.oring_id + s.oring_cs) / 2 - flat - g.p.block.port_d / 2
    slack = 2 * g.p.fit.block + g.p.fit.tongue + 0.2
    return {"seal": seal, "fault": fault, "hand": torque / v.handle_radius, "hook": stress, "cover": cover, "slack": slack}


def _hits(found) -> str:
    return ", ".join(f"{a} / {b} ({v:.1f} mm3)" for a, b, v in found[:4]) or "none"


def printed(g: Geometry, meshes: dict):
    out = []
    for name in parts.PART_NAMES:
        shape = parts.part(g, name)
        bad = checks.solid_problems(shape)
        open_edges, odd = checks.edge_counts(meshes[name][1])
        if open_edges or odd:
            bad.append(f"mesh has {open_edges} open and {odd} non-manifold edges")
        o = checks.overhangs(to_print(shape, parts.PRINT_UP[name]))
        if o.bridge_span > 8.0:
            bad.append(f"a flat roof spans {o.bridge_span:.1f} mm")
        out.append((f"{name} prints", not bad, "; ".join(bad) or f"one watertight solid, longest bridge {o.bridge_span:.1f} mm"))
    return out


def clearances(g: Geometry):
    """Nothing runs into anything as the rig half goes on and is locked."""
    out = []
    fixed = A.carrier_half(g) + A.mount(g)
    around = A.vials(g)
    solid = lambda items: [p for p in items if not p.name.startswith("oring")]  # noqa: E731
    rig = solid(A.rig_half(g, g.shut_deg))
    # a thread drawn as a cylinder may share a little volume with its hole
    out.append(("parts of each half fit together", *(lambda f: (not f, _hits(f)))(checks.interferences(fixed, 4.0) + checks.interferences(rig, 4.0))))
    poses = [("shut", g.shut_deg, None), ("open", 0.0, None)]
    poses += [(f"turned {a:.0f} of {g.shut_deg:.0f} degrees", a, None) for a in (g.shut_deg / 4, g.shut_deg / 2, 3 * g.shut_deg / 4)]
    poses += [(f"lifted {z} mm", 0.0, z) for z in (4, 8, 14, 22)]
    for name, turned, lift in poses:
        half = solid(A.rig_half(g, turned, lift))
        found = checks.cross_interferences(half, fixed + around)
        out.append((f"halves clear each other, {name}", not found, f"overlaps: {_hits(found)}"))
    return out


def mechanics(g: Geometry):
    p, s = g.p, statics(g)
    low, high = (1 - (p.seal.plate_t + e) / p.seal.oring_cs for e in (0.1, -0.1))
    holds = math.degrees(math.atan(p.lever.friction_min))
    keys = g.tongue_top - g.skirt_z - p.lever.lift
    return [
        ("O-ring squeeze", low >= 0.12 and high <= 0.32, f"{g.squeeze:.0%}; {low:.0%} to {high:.0%} if the seal plate is 0.1 mm off"),
        ("O-rings surround their ports when the halves are as far off as they can be", s["cover"] > s["slack"], f"{s['cover']:.2f} mm to spare when centred, up to {s['slack']:.2f} mm off"),
        ("lever stays shut by itself", g.lead_deg < holds, f"slot slopes {g.lead_deg:.1f} degrees, friction holds {holds:.1f}"),
        ("lever can take up tolerances", p.lever.overtravel >= 0.5, f"tight at {g.shut_deg:.0f} degrees, {p.lever.travel_deg - g.shut_deg:.0f} more available ({p.lever.overtravel} mm)"),
        ("hand force", s["hand"] < HAND_N, f"about {s['hand']:.0f} N, to hold {s['seal']:.0f} N of O-rings and {s['fault']:.0f} N from {FAULT_PSI:.0f} psi in every port"),
        ("stress in the lever's hooks", s["hook"] < PETG_MPA, f"about {s['hook']:.0f} MPa, allowing {PETG_MPA:.0f}"),
        ("alignment keys engage before the lever has to", keys > 2.0, f"{keys:.1f} mm deep with the lever open"),
    ]


def restrictors(g: Geometry):
    r = g.p.restrictor
    psi = flow.psi_for(r.part, r.slot_flow)
    carrier = r.total_flow - r.slots * r.slot_flow
    return [
        (f"{r.part} orifices suit the supply", 1.0 <= psi <= 10.0, f"{psi:.1f} psi for {r.slot_flow:.0f} mL/min per line (1 to 10 wanted)"),
        ("air is left for the regulator with every slot open", carrier >= 0.1 * r.total_flow, f"{carrier:.0f} of {r.total_flow:.0f} mL/min"),
    ]


def run(g: Geometry, meshes: dict):
    return printed(g, meshes) + clearances(g) + mechanics(g) + restrictors(g)
