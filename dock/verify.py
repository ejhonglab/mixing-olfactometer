"""The checks run on each build: (name, passed, detail)."""

from __future__ import annotations

import math

from cad_build import checks
from cad_build.geom import to_print

from . import assembly as A
from . import flow, parts
from . import frame as F
from . import magazine as M
from . import rig as R
from . import selector as S
from . import tops as T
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


def printed_parts(names, shape_of, up, meshes: dict, bed):
    """Each part is one watertight solid that prints without support and fits the bed."""
    out = []
    for name in names:
        shape = to_print(shape_of(name), up[name])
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


def selector_printed(sg: S.Geometry, meshes: dict):
    return printed_parts(S.PART_NAMES, lambda n: S.part(sg, n), S.PRINT_UP, meshes, sg.p.printer)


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
        ("tee rack's holes are apart", min(c.pitch, p.rack.level) - t.od - 0.4 >= 2.0, f"{c.lines} rows of {c.sets} holes for {t.od} mm tubes, {c.pitch} mm apart sideways and {p.rack.level} mm upwards; {p.rack.reach} mm from the selector"),
    ]


def _boxes(items) -> list[tuple[float, ...]]:
    """(x0, x1, y0, y1, z0, z1) around each of a group of placed shapes."""
    out = []
    for it in items:
        b = it.shape.bounding_box()
        out.append((b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z))
    return out


def _apart(p, q, gap: float = 0.5) -> bool:
    return any(p[2 * k] >= q[2 * k + 1] - gap or q[2 * k] >= p[2 * k + 1] - gap for k in range(3))


def magazine(g: Geometry, lay: Layout):
    z = lay.p.magazine
    hit = lay.overlaps()
    lengths, supply = lay.tube_lengths(), lay.supply_lengths()
    # every cradle has a post behind it
    posts = [b for b in lay.bars() if b.name.startswith("post")]
    loose = []
    for pl in lay.places:
        x, y, zc = M._moved(pl.at, (0.0, F.Y_POST + 1.0, F.Z1))
        if not any(b.box[0] < x < b.box[1] and b.box[2] < y < b.box[3] and b.box[4] < zc + M.TAB <= b.box[5] for b in posts):
            loose.append(f"set {pl.set}, {pl.lines} vials")
    # a hanger sits in its cradle, and comes out upwards
    pl = lay.places[0]
    hanger, cradle = (A.Placed(n, f, "", "") for n, f in (("hanger", F.hanger(lay)), ("cradle", F.cradle(lay, pl.set))))
    stuck = checks.interferences([hanger, cradle], 0.05) + checks.interferences([hanger.moved(z=M.HANG_LEN / 2), cradle], 0.05)
    held = checks.interferences([hanger.moved(y=-2.0), cradle], 0.05)
    # what stands on the frame: selectors, docks and the rails
    groups = {name: _boxes(items) for name, items in A.on_top(g, lay).items()}
    names = list(groups)
    meet = lambda ps, qs: any(not _apart(p, q) for p in ps for q in qs)  # noqa: E731
    clash = [f"{a} / {b}" for i, a in enumerate(names) for b in names[i + 1 :] if meet(groups[a], groups[b])]
    stubs = {"dock for 6": "dock_stub_left", "dock for 5": "dock_stub_right"}  # a dock is screwed to its own
    clash += [f"{a} / {b.name}" for a in names for b in lay.bars() if b.box[5] > lay.top + 0.01 and stubs.get(a) != b.name and meet(groups[a], [b.box])]
    high = lay.overall_height
    w, d, _ = lay.size()
    bars = lay.bar_overlaps()
    stands = R.standing(lay)
    return outlet(lay) + [
        ("magazine: cassettes clear each other and the frame", not hit, ", ".join(f"{a} / {b}" for a, b in hit) or f"{len(lay.places)} cassettes on the {', '.join(sorted(lay.used_faces))}"),
        ("magazine: the frame's bars clear each other", not bars, ", ".join(f"{a} / {b}" for a, b in bars) or f"{len(lay.bars())} pieces, {lay.joints()} joints"),
        ("magazine: every cassette has a post to hang on", not loose, ", ".join(loose) or f"{len(posts)} posts, each cradle {M.STANDOFF:.1f} mm thick with its hanger"),
        ("magazine: a hanger fits its cradle, and only comes out upwards", not stuck and bool(held), f"overlaps: {_hits(stuck)}; pulled forwards it meets the cradle"),
        ("magazine: room to lift a cassette off", z.head >= M.HANG_LEN + 10.0, f"it is lifted {M.HANG_LEN:.0f} mm, and there are {z.head:.0f} mm above it"),
        ("magazine: needle clamps have room side by side", z.row_pitch >= M.CLAMP[0] + 2.0, f"{M.CLAMP[0]:.0f} mm clamps every {z.row_pitch:.0f} mm, with a fence between"),
        ("magazine: selectors and docks clear each other", not clash, ", ".join(clash) or "two selectors with their tee racks, and two docks on their posts"),
        ("magazine: outlet tubes are not too long", lay.outlet_length <= 500.0, f"{lay.outlet_length:.0f} mm reaches every vial ({min(lengths.values()):.0f} to {max(lengths.values()):.0f} mm needed), {lay.outlet_ms:.0f} ms"),
        ("magazine: stands beside the microscope's head", stands.fits, "; ".join(stands.problems) or R.where(lay)),
        ("magazine: fits the height of the rig", high <= z.room_h, f"{high:.0f} mm to the top of the docks, of {z.room_h:.0f} mm; {w:.0f} mm wide and {d:.0f} mm deep"),
        ("magazine: can be carried", lay.mass() <= 15.0, f"roughly {lay.mass():.0f} kg loaded; tubes from the selectors are {min(supply.values()):.0f} to {max(supply.values()):.0f} mm long"),
    ]


def outlet(lay: Layout):
    """The fly under the objective, and the carrier tube's end at it, as drawn.  On the rig the guide is moved until it points at the fly."""
    o, u = lay.outlet, lay.p.outlet
    lo, hi = lay.outlet_range()
    under = o.fly[1] - F.guide_top(lay)
    tube, guide = lay.under_ring()
    focused = u.fly_h + u.working_distance  # the objective's bottom, focused on the fly
    lift = u.objective_h - focused
    way = "down" if o.drop > 0 else "up"
    return [
        ("outlet: the objective can be lifted off the fly", lift >= 5.0,
         f"focused on a fly {u.fly_h:.0f} mm above the table, the objective's bottom is at {focused:.0f} mm and goes {lift:.0f} mm higher, to {u.objective_h:.0f} (5 to 10 mm are wanted)"),
        ("outlet: the tube reaches the fly's height", o.lead >= 0.0 and o.run >= 40.0 and o.turn_r >= u.bend_r and o.span_r >= u.bend_r,
         f"past the cassettes it turns towards the fly at a radius of {o.turn_r:.0f} mm, and has {o.run:.0f} mm more to the guide (40 are needed); "
         f"over those {o.span:.0f} mm it goes {abs(o.drop):.0f} mm {way}, which alone would bend it no tighter than {min(o.span_r, 9999):.0f} mm (the tube takes {u.bend_r:.0f}); "
         f"so placed, it reaches a fly {lo:.0f} to {hi:.0f} mm above the table, and this one is at {u.fly_h:.0f}"),
        ("outlet: the tube's end stays under the fly's foil", o.lip >= 1.0,
         f"{u.gap:.0f} mm from the fly at {u.angle:.0f} degrees, the top of its rim is {o.lip:.1f} mm below the fly"),
        ("outlet: the tube passes under the stage's ring", tube >= 2.0,
         f"the fly is over a hole in the ring, {u.ring_edge:.0f} mm from its edge, and the ring's underside is {u.ring_below:.0f} mm below the fly: the tube's top passes {tube:.1f} mm under that edge"),
        ("outlet: the guide stays under the fly's stage", under >= 5.0 and guide >= 3.0,
         f"its highest point is {under:.0f} mm below the fly, and under the ring it is {guide:.1f} mm below the ring's underside; it ends {math.dist(o.mouth, o.fly):.0f} mm from the fly"),
    ]


def filter_bar(tg: T.Geometry):
    o = tg.p.tops
    lo, hi = tg.force
    half = (M.WIDTH + tg.p.magazine.gap) / 2
    over, short = max(tg.x1 - half, -half - tg.x0, 0.0), max(half - tg.x1, tg.x0 + half)
    return [
        ("filter bar: springs are not bent too far", tg.strain <= T.STRAIN + 1e-9, f"{tg.strain:.1%} with a hub {o.tolerance} mm higher than the rest, allowing {T.STRAIN:.1%}; each is {tg.width:.1f} x {o.tongue_t} mm and {o.tongue:.0f} mm long"),
        ("filter bar: every seal is pressed on", lo >= 0.5, f"{lo:.2f} to {hi:.2f} N as hubs differ by {o.tolerance} mm either way; {o.force} N on one of nominal height"),
        ("filter bar: seals hold in normal use", tg.lifts_at() >= 5 * 3.0, f"the one pressed least lets go at about {tg.lifts_at():.0f} kPa, and a filter and vial drop up to about 3; a blocked line (56 kPa) vents there"),
        ("filter bar: clears the one on the next cassette", tg.x1 - tg.x0 <= 2 * half - 2.0, f"{tg.x1 - tg.x0:.0f} mm long, with cassettes every {2 * half:.0f}; it reaches {over:.1f} mm past its own on one side, and stops {short:.1f} mm short on the other; funnels catch a hub up to {o.lean} mm off"),
    ]


def run_selector(sg: S.Geometry, meshes: dict):
    return selector_printed(sg, meshes) + selector_clearances(sg) + selector_mechanics(sg)


def run_magazine(g: Geometry, lay: Layout, frame_meshes: dict, tg: T.Geometry, tops_meshes: dict):
    bed = lay.p.printer
    out = printed_parts(F.part_names(lay), lambda n: F.part(lay, n), F.PRINT_UP, frame_meshes, bed)
    out += printed_parts(T.PART_NAMES, lambda n: T.part(tg, n), T.PRINT_UP, tops_meshes, bed)
    return out + magazine(g, lay) + filter_bar(tg)
