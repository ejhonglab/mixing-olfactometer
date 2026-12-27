"""``report.md``: what to buy, how the restrictors and the selector should behave, and the checks."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import assembly as A
from . import flow
from . import frame as F
from . import magazine as M
from . import rig as R
from . import selector as S
from . import tops as T
from . import verify
from .params import Geometry


def shopping(g: Geometry) -> list[tuple[str, str, str]]:
    """(item, how many per rig-side dock, how many per vial carrier)"""
    n, r = g.p.block.ports, g.p.restrictor
    orifices = f"{n}" + ("" if r.at == "valve" else " (instead of barbs)")
    return [
        ("Junction block, 6 ports, 10-32 (McMaster 5091K61); already on the rig", "1", "1"),
        ("Barb fitting, 10-32 x 1/16 in ID tube (McMaster 2974K123); already on the rig", "0" if r.at == "dock" else f"{n}", f"{n}"),
        (f"Orifice, 10-32 x 1/16 in barb (O'Keefe {r.part}-BR brass or {r.part}-SS stainless)", orifices, "0"),
        (f"O-ring -009 ({g.p.seal.oring_id} x {g.p.seal.oring_cs} mm), 50A silicone", f"{n} + spares", "0"),
        ("Shoulder screw, 1/4 in shoulder 3/8 in long, 10-24 thread", "2", "2"),
        ("Nut, 10-24", "4", "2"),
        ("Cap screw, 10-24 x 1 in (handle)", "2", "0"),
        ("Cap screw and nut, 10-32 x 1 in (through the block)", "2", "0"),
        ("Cap screw and nut, 10-32 x 1-1/4 in (through the block and its mount)", "0", "2"),
    ]


FILTERS = ((0.3, 0.3), (1.0, 0.5), (3.0, 0.7))


def split_table(g: Geometry) -> list[str]:
    out = ["| Filter and vial drop at 200 mL/min | Lines within 5%, one MFC and no restrictors | Within 5%, with restrictors and regulator | 95% of lines are within |", "|---|---|---|---|"]
    for kpa, spread in FILTERS:
        without = np.abs(flow.split_errors(g.p, kpa, spread, restrictors=False))
        with_ = np.abs(flow.split_errors(g.p, kpa, spread))
        out.append(f"| {kpa} kPa, varying by {spread:.0%} | {np.mean(without < 0.05):.0%} | {np.mean(with_ < 0.05):.0%} | {np.percentile(with_, 95):.1%} |")
    return out


def selector_shopping(sg: S.Geometry) -> list[tuple[str, str]]:
    """(item, how many) for one selector."""
    p = sg.p
    c, k, e = p.selector, p.spring, p.encoder
    shaft = sg.x1 + 0.7 - (sg.x_socket + 0.3)
    travel = sg.lift + (k.free - sg.installed) + 1.0
    need = verify.MOTOR_MARGIN * sg.peak_torque()
    return [
        ("Printed: `selector_base`, `selector_lid`, `end_bush`, `coupler`, `encoder_cap`, `zero_key`, `tee_rack`", "1 each"),
        ("Printed: `pinch_bar`, `cam`", f"{c.sets} each"),
        (f"Hexagonal steel rod, {c.shaft_af} mm ({c.shaft_af / 25.4:.3g} in) across flats, cut to {shaft:.0f} mm", "1"),
        (f"Compression spring, {k.od} mm outside and {k.free} mm long, {k.rate} N/mm, with at least {travel:.0f} mm of travel (Lee Spring LC 029C 07 M is the one in `params.toml`)", f"{c.sets * k.per_bar}"),
        (f"Soft silicone tube (50A), {p.tube.od} mm OD x {p.tube.bore} mm ID (1/8 x 1/16 in), each long enough to reach from its tee to its cassette", f"{c.lines * c.sets} pieces"),
        ("Barbed tee for 1/16 in ID tube, to split each line (Value Plastics T210, Eldon James T0-1)", f"{c.lines * (c.sets - 1)}"),
        (f"M3 x {A.lid_screw_length(sg)} socket head screw and nut (lid)", f"{2 * len(sg.lid_x)}"),
        (f"M3 x {sg.cap_screw} socket head screw and nut (encoder cap; the heads also hold the board)", "2"),
        (f"M3 x {A.rack_screw_length(sg)} socket head screw and nut (tee rack)", "2"),
        ("M3 x 10 socket head screw (motor)", "4"),
        (f"M3 x {sg.set_screw} set screw and nut (coupler)", "1"),
        ("M5 x 8 screw and T-nut (foot, onto a 20 mm extrusion)", "2"),
        (f"NEMA 17 stepper with a flat on its {p.motor.shaft_d:.0f} mm shaft, holding at least {need:.2f} N m (StepperOnline 17HS19-2004S1 holds 0.59)", "1"),
        ("Stepper driver with step and direction inputs, such as a TMC2209", "1"),
        (f"AS5600 magnetic encoder board, up to {e.board:.0f} mm square, and a {e.magnet_d:.0f} x {e.magnet_t} mm magnet magnetized across its diameter", "1"),
        ("Arduino Nano or Uno, for up to two selectors", "1"),
    ]


def selector_lines(sg: S.Geometry) -> list[str]:
    p = sg.p
    c = p.selector
    lay = M.Layout(p)
    supply = lay.supply_lengths().values()
    live, dead = flow.selector_volume(p, max(supply))
    short = sum(flow.selector_volume(p, min(supply)))
    lines = [
        "", "## Pinch selector", "",
        f"{c.lines} lines to {c.sets} sets: {c.lines * c.sets} tubes, pinched {c.lines} at a time by {c.sets} bars. "
        f"The printed part is {sg.x_end - sg.x0:.0f} x {sg.foot_y + sg.yo + S.STRIP:.0f} x {sg.z_top + sg.lid_t + c.floor:.0f} mm, "
        f"and {sg.x_end - sg.x_cap + p.motor.length:.0f} mm long with its motor and encoder. "
        f"The tee rack stands {p.rack.reach:.0f} mm in front of it, {sg.rack_h:.0f} mm high. "
        "`out/selector.3mf` and `out/tee_rack.3mf` hold one selector.",
        "", "| Position | Shaft at | Open |", "|---|---|---|",
    ]
    for pos in range(S.POSITIONS):
        lines.append(f"| {pos} | {pos * S.STEP_DEG:.0f} degrees | {'set ' + str(pos) if 1 <= pos <= c.sets else 'none'} |")
    lines += ["", "| To buy, for one selector | How many |", "|---|---|"]
    lines += [f"| {a} | {b} |" for a, b in selector_shopping(sg)]
    lines += [
        "",
        f"The springs and the motor follow from `tube.force` = {p.tube.force} N to pinch one tube shut, which is a guess. "
        f"Dry, the cams need up to {sg.peak_torque():.2f} N m, and greased about {sg.peak_torque(verify.GREASED):.2f}.",
        "",
        f"In the magazine, the selector adds up to {live:.1f} mL of tubing between an orifice and its vial, and {dead:.1f} mL of dead ends "
        f"(about {flow.branch_length(p):.0f} mm from tee to bar, and {min(supply):.0f} to {max(supply):.0f} mm on to the filters of a cassette). "
        f"All of it has to reach the pressure in front of the filter before odor moves, which delays an onset by roughly "
        f"{flow.fill_ms(p, live + dead, FILTERS[0][0]):.0f} ms if the filter and vial drop {FILTERS[0][0]} kPa, "
        f"and {flow.fill_ms(p, live + dead, FILTERS[-1][0]):.0f} ms at {FILTERS[-1][0]} kPa: "
        f"{flow.fill_ms(p, live + dead - short, FILTERS[-1][0]):.0f} ms more than for the nearest cassette at that drop. "
        "Within a cassette it is the same for every line, if its tubes are cut to one length.",
    ]
    return lines


def magazine_shopping(p) -> list[tuple[str, str]]:
    """(item, how many) for the frame and what hangs on it, without the selectors."""
    lay = M.Layout(p)
    n, joints = len(lay.places), lay.joints()
    vials = sum(pl.lines for pl in lay.places)
    supply = sum(pl.lines * v for pl, v in zip(lay.places, lay.supply_lengths().values())) / 1000.0
    m5 = 4 * joints + 4 * n + len(F.bed_screws(lay)) + n
    cut = ", ".join(f"{k} x {length} mm" for length, k in lay.cut_list())
    return [
        (f"20 mm aluminum extrusion with 6 mm slots (2020), {sum(b.length for b in lay.bars()) / 1000:.1f} m in all, cut to: {cut}", f"{len(lay.bars())} pieces"),
        ("Corner bracket for 2020 extrusion, two at each joint", f"{2 * joints}"),
        ("M5 x 8 button head screw and M5 T-nut: 2 per bracket, 2 per cradle and hanger, under the tube bed, and one as the stop of each filter bar", f"{m5}"),
        ("M5 hammer-head T-bolt, 16 mm or longer, with a wing nut (holds a filter bar)", f"{n}"),
        ("Printed: `hanger` (on each cassette's post) and `cradle_1` to `cradle_5` (on the frame)", f"{n} and {n}"),
        ("Printed: `filter_bar`, for 6 or 5 vials (build the 5-vial one with `selector.lines=5`)", f"{n}"),
        ("Printed: `tube_bed`", "1"),
        ("Printed: `locator`, screwed to the breadboard with two 1/4-20 screws each", "2"),
        ("Printed: `outlet_guide` (bends the carrier tube's end up at the fly)", "1"),
        ("M3 x 10 socket head screw and nut (holds the carrier tube in the outlet guide)", "1"),
        ("1/4-20 x 3/4 in socket head screw (M6 x 20 for a metric post): the outlet guide onto the end of a 1/2 in post", "1"),
        ("From the rig, as the outlet is held now: a 1/2 in post 2 to 3 in long, a right-angle clamp with thumbscrews for 1/2 in posts, and an upright post in its holder", "1 of each"),
        (f"O-ring -006 ({p.tops.oring_cs} mm thick, 2.90 mm inside), soft silicone or EPDM, one per vial", f"{vials} + spares"),
        ("M3 x 20 socket head screw and nut (clamp the carrier tube in the ends of the tube bed)", "2"),
        (f"PTFE outlet tube, {p.magazine.outlet_bore} mm bore, {lay.outlet_length:.0f} mm each", f"{vials} pieces, {vials * lay.outlet_length / 1000:.1f} m"),
        (f"Soft silicone tube from the selectors to the filters (listed with the selectors: {supply:.0f} m of it is for this)", f"{vials} pieces"),
        (f"PTFE carrier tube, 1/4 in ID x 3/8 in OD, {math.ceil(lay.tube_length / 10) * 10} mm ({lay.tube_x[1] - lay.tube_x[0]:.0f} in the bed, with {vials} holes, and the rest on to the fly)", "1"),
        ("Barbed elbow for 1/4 in ID tube (carrier air into the carrier tube)", "1"),
        ("The dock of this design, with a short piece of extrusion and the block mount of a cassette", "2"),
    ]


def outlet_lines(lay: M.Layout) -> list[str]:
    o, u = lay.outlet, lay.p.outlet
    up = M.UP
    lo, hi = lay.outlet_range()
    xp, zp = F.guide_post(lay)
    ahead = lay.turn_x + o.turn_r - (lay.col + M.WIDTH / 2)
    way = "lower" if o.drop > 0 else "higher"
    ms = lambda mm: mm / lay.carrier_speed * 1000.0  # noqa: E731
    return [
        "", "### Outlet", "",
        f"As drawn, the fly is {u.fly_h:.0f} mm above the table, {u.reach:.0f} mm from the magazine's back side (that of the 5-vial cassettes, with their filter bars) "
        f"and {ahead:.0f} mm ahead of the cassettes on its open end, and the tube's end points up at it at {u.angle:.0f} degrees from {u.gap:.0f} mm away. "
        f"The carrier tube is {lay.tube_z + up:.0f} mm above the table in its bed. From the bed's end it is free for {o.span:.0f} mm: {o.lead:.0f} mm on past the cassettes, "
        f"a quarter turn towards the back at a radius of {o.turn_r:.0f} mm, and {o.run:.0f} mm to the guide, where it is {abs(o.drop):.0f} mm {way} ({o.entry[1] + up:.0f} mm above the table). "
        f"The guide holds it level for {M.GUIDE_IN:.0f} mm, bends it at a radius of {u.bend_r:.0f} mm, and lets it go {u.nose:.0f} mm before its end, which is {o.tip[1] + up:.0f} mm above the table; "
        f"the top of its rim is {o.lip:.1f} mm below the fly. The guide's highest point is {o.fly[1] - F.guide_top(lay):.0f} mm below the fly. "
        f"The fly hangs over a hole in the stage's ring, {u.ring_edge:.0f} mm from its edge: the tube's top passes {lay.under_ring()[0]:.1f} mm under that edge, and the guide {lay.under_ring()[1]:.1f} mm under the ring.",
        "",
        f"The objective's bottom is {u.objective_h:.0f} mm above the table at its highest. Focused on this fly it is {u.working_distance:.0f} mm above the fly, at {u.fly_h + u.working_distance:.0f} mm, "
        f"which leaves {u.objective_h - u.fly_h - u.working_distance:.0f} mm to lift it off the fly.",
        "",
        f"The guide is not on the frame. A 1/2 in post is screwed to its side, {zp + up:.0f} mm above the table and {o.fly[0] - xp:.0f} mm short of the fly, and a clamp on an upright post of the rig holds that post: "
        "its two thumbscrews let the guide go up and down, turn about the upright, slide sideways and tilt. The free stretch of the tube gives way. "
        f"With the magazine where it is drawn, the tube reaches a fly {lo:.0f} to {hi:.0f} mm above the table before that stretch bends more tightly than {u.bend_r:.0f} mm.",
        "",
        f"From the end of the bed to its own end the tube is {o.length:.0f} mm long, which the air passes in {ms(o.length):.0f} ms: "
        f"odor from the set nearest the animal arrives {min(lay.carrier_ms(s) for s in lay.row_x):.0f} ms after it enters the carrier tube. Every {10} mm more adds {ms(10.0):.0f} ms, the same for every odor.",
    ]


AIR_NU = 15.1  # mm2/s, the kinematic viscosity of air at about 20 C


def odor_delay(p) -> dict:
    """The ``odor_delay`` section of the olfactometer software's hardware config, for this magazine.

    ``olf`` adds up ``fixed_s``, the odor line's volume over the flow through an
    open line, and the carrier's volume from a set's needles to the fly over the
    total flow, and saves the sum with each recording.
    """
    lay, r = M.Layout(p), p.restrictor
    area = math.pi / 4 * M.TUBE_BORE**2
    before = sum(flow.selector_volume(p, max(lay.supply_lengths().values())))
    return {
        "fixed_s": round(flow.fill_ms(p, before, FILTERS[1][0]) / 1000.0, 3),
        "odor_line_volume_ml": round(math.pi / 4 * p.magazine.outlet_bore**2 * lay.outlet_length / 1000.0, 3),
        "carrier_volume_ml_by_cassette_set": {
            s: round((lay.tube_x[1] - lay.row_x[s] + lay.outlet.length + p.outlet.gap) * area / 1000.0, 2) for s in sorted(lay.row_x)
        },
        "odor_line_flow_ml_per_min": r.slot_flow,
        "total_flow_ml_per_min": r.total_flow,
    }


def odor_delay_s(section: dict) -> dict[int, float]:
    """Seconds from a valve's command to odor at the fly, for each set, as ``olf`` estimates it."""
    line = section["odor_line_volume_ml"] / section["odor_line_flow_ml_per_min"] * 60.0
    return {s: section["fixed_s"] + line + v / section["total_flow_ml_per_min"] * 60.0 for s, v in section["carrier_volume_ml_by_cassette_set"].items()}


def odor_delay_lines(p) -> list[str]:
    d = odor_delay(p)
    total = odor_delay_s(d)
    first, last = min(total, key=total.get), max(total, key=total.get)
    by_set = ", ".join(f"{s}: {v:.2f}" for s, v in d["carrier_volume_ml_by_cassette_set"].items())
    lay = M.Layout(p)
    bore = p.magazine.outlet_bore
    re_carrier = lay.carrier_speed * M.TUBE_BORE / AIR_NU
    re_line = p.restrictor.slot_flow / 60.0 * 1000.0 / (math.pi / 4 * bore**2) * bore / AIR_NU
    return [
        "", "### Odor delay", "",
        "`olf` saves an estimate of the time from a valve's command to odor at the fly in the YAML of each recording (`odor_delay`), "
        "if its hardware config has the section below and it is told the set that is open (`--cassette-set`, which `control/run_sets.py` passes). "
        "This is the section for the magazine as drawn. Copy it again when `[outlet]`, a tube or a flow changes.",
        "",
        "```yaml",
        "odor_delay:",
        "  # s for the tubing before a vial to reach its pressure, if filter and vial",
        f"  # drop {FILTERS[1][0]} kPa. The valve's own opening time is not in it: add it",
        f"  fixed_s: {d['fixed_s']}",
        f"  # mL in an outlet tube ({lay_text(p)})",
        f"  odor_line_volume_ml: {d['odor_line_volume_ml']}",
        "  # mL in the carrier tube from each set's needles to the fly, with the",
        f"  # {p.outlet.gap:.0f} mm of open air at its end counted as tube",
        f"  carrier_volume_ml_by_cassette_set: {{{by_set}}}",
        "  # mL/min through an open odor line, which its orifice sets",
        f"  odor_line_flow_ml_per_min: {d['odor_line_flow_ml_per_min']:.0f}",
        "  # mL/min at the fly, used if a config gives no total flow",
        f"  total_flow_ml_per_min: {d['total_flow_ml_per_min']:.0f}",
        "```",
        "",
        f"With these, the estimate is {total[first]:.2f} s for set {first} and {total[last]:.2f} s for set {last}. "
        "It is the mean time the air takes. "
        + (
            f"The flow in both tubes is laminar (Reynolds numbers of about {re_carrier:.0f} and {re_line:.0f}), so the air in the middle of a tube moves at up to twice that speed: "
            "the first odor can arrive after as little as half the time in the carrier tube, and the rise is spread over a similar time. "
            if max(re_carrier, re_line) < 2000
            else ""
        )
        + "Measure it with a PID before relying on it.",
    ]


def lay_text(p) -> str:
    lay = M.Layout(p)
    return f"{lay.outlet_length:.0f} mm of {p.magazine.outlet_bore} mm bore"


def magazine_lines(p) -> list[str]:
    lay, tg = M.Layout(p), T.Geometry(p)
    w, d, h = lay.size(bars=False)
    wl, dl, _ = lay.size()
    first = min(lay.carrier_ms(s) for s in lay.row_x)
    sg = S.Geometry(p)
    lo, hi = tg.force
    lines = [
        "", "## Magazine", "",
        f"{len(lay.places)} cassettes in {p.magazine.levels} level(s), on the {', '.join(sorted(lay.used_faces))} of the frame: "
        f"{w:.0f} x {d:.0f} mm (width along the carrier tube, depth), or {wl:.0f} x {dl:.0f} mm with the filter bars, and {h:.0f} mm from the floor to the rails on top. "
        f"The selectors stand {sg.z_top + sg.lid_t + p.selector.floor:.0f} mm above those, and the docks reach {lay.overall_height:.0f} mm: "
        f"the rig is taken to have {p.magazine.room_h:.0f} mm. Loaded, it weighs roughly {lay.mass():.0f} kg. "
        "`out/magazine.3mf` holds the frame's printed parts, and `out/filter_bars.3mf` three filter bars.",
        "", "| To buy or print, for the magazine without its selectors | How many |", "|---|---|",
    ]
    lines += [f"| {a} | {b} |" for a, b in magazine_shopping(p)]
    lines += [
        "",
        f"Every outlet tube is {lay.outlet_length:.0f} mm long ({p.magazine.outlet_bore} mm bore), which odor passes in about {lay.outlet_ms:.0f} ms. "
        f"The carrier tube is {lay.tube_z:.0f} mm above the bottom of the lowest cassettes, and air in it moves at {lay.carrier_speed / 1000:.2f} m/s. "
        "Onsets differ between sets by how far along the carrier tube their needles are (x, towards the animal):",
        "", "| Set | Its cassettes hang | Row of needles at | Later than the set nearest the animal | Tubes from the selectors, 6 and 5 vials |", "|---|---|---|---|---|",
    ]
    supply = lay.supply_lengths()
    level = lambda n: "lower" if n == 0 else "upper" if n == p.magazine.levels - 1 else "middle"  # noqa: E731
    for s in sorted(lay.row_x):
        six, five = (next(pl for pl in lay.places if pl.set == s and pl.lines == n) for n in (6, 5))
        if six.face == "left":
            where = f"on the end: 6 vials {level(six.level)}, 5 vials {level(five.level)}"
        else:
            where = f"front and back, {level(six.level)} level, {'left' if six.at.position.X < 0 else 'right'} seen from the front"
        lines.append(f"| {s} | {where} | {lay.row_x[s]:+.0f} mm | {lay.carrier_ms(s) - first:.0f} ms | {math.ceil(supply[(s, 6)] / 10) * 10} and {math.ceil(supply[(s, 5)] / 10) * 10} mm |")
    up = M.FLOOR + M.RAIL  # from the floor to the bottom of the lowest cassettes
    cradles = sorted({round(pl.at.position.Z + F.Z0 - F.STOP + up) for pl in lay.places})
    rows = ", ".join(f"set {s} at {lay.row_x[s] - lay.tube_x[0]:.0f}" for s in sorted(lay.row_x, key=lay.row_x.get))
    lines += [
        "",
        f"Heights above the floor: lower ends of the cradles at {' and '.join(str(v) for v in cradles)} mm, "
        f"top of the bar under the carrier tube at {lay.spine_top + up:.0f} mm (it is screwed to the posts on both sides of it), "
        f"top of the posts at {lay.post_top + up:.0f} mm. The posts are {2 * lay.col:.0f} mm apart along the carrier tube and {2 * lay.post_y:.0f} mm across it, centre to centre. "
        f"The carrier tube starts {p.magazine.elbow:.0f} mm from the post on the end. Along it from there, the middle of each set's holes: {rows} mm. "
        f"Its two rows are on opposite sides, each drilled with the guide for {M.CLAMP_PLACES} holes: the front one, for 6 vials, with the guide's middle {lay.aside} mm before that place, "
        f"and the back one, for 5 vials, {lay.aside} mm after it and without the hole nearest the animal. So needles from the two sides alternate, {2 * lay.aside} mm apart.",
        *outlet_lines(lay),
        *odor_delay_lines(p),
        *R.lines(lay),
        "", "### Filter bar", "",
        f"One per cassette. Its {tg.lines} leaf springs are {tg.width:.1f} mm wide, {p.tops.tongue:.0f} mm long and {p.tops.tongue_t} mm thick, "
        f"and press each O-ring onto its hub with {lo:.2f} to {hi:.2f} N when the hubs' rims are within {p.tops.tolerance} mm of {p.tops.rim_h:.0f} mm above the vials' bottoms. "
        f"Its stop screw goes on the front of the cassette's post, with the top of its head {-tg.z_stop:.1f} mm below the underside of where the block is "
        f"({M.BELOW - 1.5 + tg.z_stop:.1f} mm above the floor of the vials' pockets). "
        f"The rim heights, their diameter ({p.tops.rim_d} mm) and how far hubs lean ({p.tops.lean} mm) are guesses: measure them first.",
    ]
    return lines


def write(g: Geometry, results, path: Path, sg: S.Geometry | None = None, st=None) -> Path:
    r = g.p.restrictor
    psi = flow.psi_for(r.part, r.slot_flow)
    low, high = flow.psi_window(g.p, 0.05)
    lines = ["# Build report", "", "## To buy", "", "| Item | Per dock on the rig | Per vial carrier |", "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in shopping(g)]
    lines += [
        "", "## Restrictors", "",
        f"{r.part} ({flow.HOLE_IN[r.part]} in hole), {'in the valve manifold' if r.at == 'valve' else 'in the dock'}, for every valve but the normally open one, whose outlet is plugged. "
        f"Set the back-pressure regulator to about {psi:.1f} psi ({psi * flow.PSI:.0f} kPa) for {r.slot_flow:.0f} mL/min per open line. "
        f"It has to hold {low:.1f} to {high:.1f} psi to keep that within 5%. "
        "The README lists the parts for this.",
        "",
        f"With 0 to {r.slots} lines open, the carrier flow is {r.total_flow:.0f} to {r.total_flow - r.slots * r.slot_flow:.0f} mL/min, and the total stays {r.total_flow:.0f}.",
        "",
        f"Estimated flow of each line, at a steady pressure and with the orifices matched to {r.matched:.0%} (one standard deviation). "
        "The filters' real pressure drops have not been measured; the rows are guesses that span what is likely.",
        "", *split_table(g), "",
        f"After a valve shuts, its line keeps flowing for about {flow.tail_ms(g.p, 'valve'):.0f} ms with the orifices in the valve manifold, "
        f"or {flow.tail_ms(g.p, 'dock'):.0f} ms with them in the dock ({r.tube_length:.0f} mm of tubing stays under pressure).",
    ]
    if sg is not None:
        lines += selector_lines(sg) + magazine_lines(sg.p)
    if st is not None:
        from . import septum_stage

        lines += septum_stage.report_lines(st)
    lines += ["", "## Checks", "", "| | Check | Result |", "|---|---|---|"]
    lines += [f"| {'ok' if ok else '**FAIL**'} | {name} | {detail} |" for name, ok, detail in results]
    path.write_text("\n".join(lines) + "\n")
    return path
