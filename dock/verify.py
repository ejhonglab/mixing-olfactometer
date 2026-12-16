"""The checks run on each build: (name, passed, detail)."""

from __future__ import annotations

import math

from cad_build import checks
from cad_build.geom import to_print

from . import assembly as A
from . import flow, parts
from . import selector as S
from .magazine import Layout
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


# ----------------------------------------------------------------------
# The pinch selector
# ----------------------------------------------------------------------
BRIDGE = 8.0  # longest flat roof to print without support
MOTOR_MARGIN = 2.0  # holding torque over what the cams need
ENCODER_DEG = 1.5  # error of the encoder and of a step, together
GREASED = 0.12


def roof_spans(shape, tolerance: float = 0.05) -> list[float]:
    """Distance each flat roof of a part has to bridge, in its print pose (z up).

    Unlike ``checks.overhangs``, which takes all roofs at one height together,
    this measures each roof by itself, so that a row of small windows is not
    taken for one wide one.
    """
    import numpy as np
    from cad_render import tessellate
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    v, t = checks.welded(*tessellate(shape, tolerance, 0.2), 1e-4)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    ok = area > 1e-12
    t, n, area = t[ok], n[ok] / (2 * area[ok, None]), area[ok]
    roof = (-n[:, 2] > 0.999) & (v[t][:, :, 2].mean(axis=1) > v[:, 2].min() + 0.02)
    t, area = t[roof], area[roof]
    if not len(t):
        return []
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    _, label = connected_components(coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(v), len(v))), directed=False)
    spans = []
    for one in np.unique(label[t[:, 0]]):
        here = label[t[:, 0]] == one
        if area[here].sum() >= 1.0:  # smaller ones are ledges, not roofs
            pts = v[t[here]].reshape(-1, 3)[:, :2]
            spans.append(float(np.min(pts.max(axis=0) - pts.min(axis=0))))
    return sorted(spans, reverse=True)


def selector_printed(sg: S.Geometry, meshes: dict):
    out = []
    bed = sg.p.printer
    for name in S.PART_NAMES:
        shape = to_print(S.part(sg, name), S.PRINT_UP[name])
        bad = checks.solid_problems(shape)
        open_edges, odd = checks.edge_counts(meshes[name][1])
        if open_edges or odd:
            bad.append(f"mesh has {open_edges} open and {odd} non-manifold edges")
        span = max(roof_spans(shape), default=0.0)
        if span > BRIDGE:
            bad.append(f"a flat roof spans {span:.1f} mm")
        size = meshes[name][0].max(axis=0) - meshes[name][0].min(axis=0)
        if size[0] + 12 > bed.bed_x or size[1] + 12 > bed.bed_y:
            bad.append(f"{size[0]:.0f} x {size[1]:.0f} mm does not fit the printer's bed")
        out.append((f"{name} prints", not bad, "; ".join(bad) or f"one watertight solid, longest bridge {span:.1f} mm"))
    return out


def selector_poses(sg: S.Geometry) -> list[tuple[str, float]]:
    """Shaft angles worth checking: shut, a set open, and on the way between."""
    step, last = S.STEP_DEG, sg.p.selector.sets * S.STEP_DEG
    return [
        ("all sets shut", 0.0), ("set 1 opening", step * 0.6), ("set 1 open", step), ("between sets 1 and 2", step * 1.5),
        ("last set open", last), ("last set closing", last + step * 0.4),
    ]


def selector_clearances(sg: S.Geometry):
    """Nothing in the selector runs into anything else, wherever the shaft is."""
    out = []
    solid = lambda items: [p for p in items if p.half != "tube"]  # noqa: E731
    items = solid(A.selector(sg, 0.0, key=True))
    fixed = [p for p in items if p.half == "fixed"]
    found = checks.interferences(fixed, 0.05) + checks.interferences([p for p in items if p.half != "fixed"], 0.05)
    out.append(("selector's parts fit together", not found, _hits(found)))
    for name, deg in selector_poses(sg):
        items = solid(A.selector(sg, deg, key=deg == 0.0))  # the zero key fits with the shaft at a position
        fixed = [p for p in items if p.half == "fixed"]
        moving = [p for p in items if p.half != "fixed"]
        found = checks.cross_interferences(moving, fixed) + checks.interferences(moving, 0.05)
        out.append((f"shaft and bars clear the rest, {name}", not found, f"overlaps: {_hits(found)}"))
    key = [p for p in A.selector(sg, S.STEP_DEG / 2, hardware=False, key=True) if p.name in ("zero_key", "coupler")]
    out.append(("zero key only fits at a position", bool(checks.interferences(key, 0.5)), "it runs into the coupler half way between two"))
    return out


def selector_mechanics(sg: S.Geometry):
    p = sg.p
    c, t, k = p.selector, p.tube, p.spring
    # one set open at a time, with the shaft anywhere in the dwell of each position
    wrong = []
    for pos in range(S.POSITIONS):
        for off in (-c.dwell_deg / 2, 0.0, c.dwell_deg / 2):
            want = pos if pos <= c.sets else 0
            if sg.open_set(pos * S.STEP_DEG + off * 0.999) != want:
                wrong.append(f"position {pos} at {off:+.0f} degrees")
    slack = c.dwell_deg / 2 - sg.play_deg - ENCODER_DEG
    shut, lifted = sg.spring_force(0.0), sg.spring_force(sg.lift)
    short = sg.installed - sg.lift
    dry, greased = sg.peak_torque(), sg.peak_torque(GREASED)
    # past the dwell a bar pushes its cam on; friction holds it while the slope is below friction x radius
    hold = 0.0
    while hold < sg.flank and abs(sg.cam_slope(c.dwell_deg / 2 + hold + 0.1)) < c.friction * sg.cam_radius(c.dwell_deg / 2 + hold + 0.1):
        hold += 0.1
    screws = 2 * len(sg.lid_x)
    load = (c.sets * shut + lifted - shut) / screws
    return [
        ("an open set's tubes are free", sg.gap_open > t.od and sg.gap_stop < sg.gap_shut, f"bars lift {sg.lift:.2f} mm: from a {sg.gap_shut:.2f} mm gap to {sg.gap_open:.2f} mm, around {t.od} mm tubes; ribs stop a bar at {sg.gap_stop:.2f} mm"),
        ("one set is open at a time", not wrong, "; ".join(wrong) or f"anywhere within {c.dwell_deg / 2:.0f} degrees of each position; a bar is down again {c.free_deg:.0f} degrees from its own, so two sets are partly open on the way from one to the next"),
        ("cams can be off by their play on the shaft", slack >= 0, f"play of {sg.play_deg:.1f} degrees and {ENCODER_DEG} of encoder and step error leave {slack:.1f} of the {c.dwell_deg / 2:.0f} degrees"),
        ("cam is thick enough around the shaft", sg.rj - sg.corner >= 1.8, f"{sg.rj - sg.corner:.1f} mm at the journal; lobe reaches {sg.R:.1f} mm, round part {sg.rb:.1f} mm"),
        ("springs pinch hard enough", shut >= c.lines * t.force * k.margin - 1e-6, f"{shut:.0f} N per bar, {shut / c.lines:.1f} N per tube: {k.margin} times the {t.force} N assumed; {lifted:.0f} N with the bar up"),
        ("springs have travel left with a bar up", short >= k.solid + 1.0, f"{sg.installed:.1f} mm long pinching, {short:.1f} up, solid at {k.solid}"),
        ("springs are held by the lid", sg.pocket >= 3.0, f"{sg.pocket:.1f} mm deep in a {sg.lid_t:.1f} mm lid"),
        ("motor is strong enough", p.motor.torque >= MOTOR_MARGIN * dry, f"cams need up to {dry:.2f} N m dry (friction {c.friction}), {greased:.2f} greased ({GREASED}); the motor holds {p.motor.torque}, and {MOTOR_MARGIN:.0f} times the need is asked for"),
        ("a set stays open with the motor off", sg.cam_slope(c.dwell_deg / 2 * 0.99) == 0.0 and hold >= 2.0, f"no torque within {c.dwell_deg / 2:.0f} degrees of a position; friction holds for {hold:.0f} more"),
        ("lid screws", load < 100.0, f"{screws} M3 x {A.lid_screw_length(sg):.0f}, about {load:.0f} N each"),
        ("motor's screws can be reached", sg.gap >= 20.0, f"{sg.gap:.1f} mm between the end wall and the motor's plate"),
    ]


def magazine(layout: Layout):
    hit = layout.overlaps()
    lengths = layout.tube_lengths()
    return [
        ("magazine: cassettes clear each other", not hit, ", ".join(f"{a} / {b}" for a, b in hit) or f"{len(layout.places)} cassettes on {len(layout.used_faces)} faces"),
        ("magazine: outlet tubes are not too long", layout.outlet_length <= 500.0, f"{layout.outlet_length:.0f} mm reaches every vial ({min(lengths.values()):.0f} to {max(lengths.values()):.0f} mm needed), {layout.outlet_ms:.0f} ms"),
    ]


def run_selector(sg: S.Geometry, meshes: dict):
    return selector_printed(sg, meshes) + selector_clearances(sg) + selector_mechanics(sg) + magazine(Layout(sg.p))
