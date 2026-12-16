"""``report.md``: what to buy, how the restrictors and the selector should behave, and the checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import assembly as A
from . import flow
from . import magazine as M
from . import selector as S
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
        ("Printed: `selector_base`, `selector_lid`, `end_bush`, `coupler`, `encoder_cap`, `zero_key`", "1 each"),
        ("Printed: `pinch_bar`, `cam`", f"{c.sets} each"),
        (f"Hexagonal steel rod, {c.shaft_af} mm ({c.shaft_af / 25.4:.3g} in) across flats, cut to {shaft:.0f} mm", "1"),
        (f"Compression spring, about {k.od:.0f} mm outside and {k.free:.0f} mm long, {k.rate} N/mm, with at least {travel:.0f} mm of travel", f"{c.sets * k.per_bar}"),
        (f"Soft silicone tube (50A), {p.tube.od} mm OD x {p.tube.bore} mm ID (1/8 x 1/16 in), each long enough to reach from its tee to its cassette", f"{c.lines * c.sets} pieces"),
        ("Barbed tee for 1/16 in ID tube, to split each line", f"{c.lines * (c.sets - 1)}"),
        (f"M3 x {A.lid_screw_length(sg)} socket head screw and nut (lid)", f"{2 * len(sg.lid_x)}"),
        (f"M3 x {sg.cap_screw} socket head screw and nut (encoder cap; the heads also hold the board)", "2"),
        ("M3 x 10 socket head screw (motor)", "4"),
        (f"M3 x {sg.set_screw} set screw and nut (coupler)", "1"),
        ("M5 screw and T-nut (foot, onto a 20 mm extrusion)", "2"),
        (f"NEMA 17 stepper with a flat on its {p.motor.shaft_d:.0f} mm shaft, holding at least {need:.2f} N m", "1"),
        ("Stepper driver with step and direction inputs, such as a TMC2209", "1"),
        (f"AS5600 magnetic encoder board, up to {e.board:.0f} mm square, and a {e.magnet_d:.0f} x {e.magnet_t} mm magnet magnetized across its diameter", "1"),
        ("Arduino Nano or Uno, for up to two selectors", "1"),
    ]


def selector_lines(sg: S.Geometry) -> list[str]:
    p = sg.p
    c, r = p.selector, p.restrictor
    live, dead = flow.selector_volume(p)
    lines = [
        "", "## Pinch selector", "",
        f"{c.lines} lines to {c.sets} sets: {c.lines * c.sets} tubes, pinched {c.lines} at a time by {c.sets} bars. "
        f"The printed part is {sg.x_end - sg.x0:.0f} x {sg.foot_y + sg.yo:.0f} x {sg.z_top + sg.lid_t + c.floor:.0f} mm, "
        f"and {sg.x_end - sg.x_cap + p.motor.length:.0f} mm long with its motor and encoder. `out/selector.3mf` holds one selector.",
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
        f"The selector adds about {live:.1f} mL of tubing between an orifice and its vial, and {dead:.1f} mL of dead ends "
        f"(with {flow.BRANCH:.0f} mm from tee to bar and {flow.TO_CASSETTE:.0f} mm on to the cassette, both guesses). "
        f"All of it has to reach the pressure in front of the filter before odor moves, which delays an onset by roughly "
        f"{flow.fill_ms(p, live + dead, FILTERS[0][0]):.0f} ms if the filter and vial drop {FILTERS[0][0]} kPa, "
        f"and {flow.fill_ms(p, live + dead, FILTERS[-1][0]):.0f} ms at {FILTERS[-1][0]} kPa. It is the same for every line.",
    ]
    return lines


def magazine_lines(p) -> list[str]:
    lay = M.Layout(p)
    w, d, h = lay.size(levers=False)
    wl, dl, _ = lay.size()
    aw, ad, ah = lay.assumed()
    first = min(lay.carrier_ms(s) for s in lay.row_x)
    lines = [
        "", "## Magazine (a layout sketch)", "",
        f"{len(lay.places)} cassettes in {p.magazine.levels} level(s), on the {', '.join(sorted(lay.used_faces))} of a frame: "
        f"{w:.0f} x {d:.0f} x {h:.0f} mm (width along the carrier tube, depth, height), or {wl:.0f} x {dl:.0f} mm with the docks' levers. "
        f"Both selectors add about {S.Geometry(p).z_top + S.Geometry(p).lid_t + p.selector.floor:.0f} mm on top. "
        f"swapping.md assumed {aw:.0f} x {ad:.0f} x {ah:.0f} mm plus the gap between the two sides: "
        f"this needs {d - ad:.0f} mm of gap, and {h - ah:.0f} mm more height, since each level has {p.magazine.head:.0f} mm above its cassettes for connectors and tubing.",
        "",
        f"Every outlet tube is {lay.outlet_length:.0f} mm long ({p.magazine.outlet_bore} mm bore), which odor passes in about {lay.outlet_ms:.0f} ms. "
        f"The carrier tube is at {lay.tube_z:.0f} mm, and air in it moves at {lay.carrier_speed / 1000:.2f} m/s. "
        "Onsets differ between sets by how far along the carrier tube their needles are (x, towards the animal):",
        "", "| Set | Row of needles at | Later than the set nearest the animal |", "|---|---|---|",
    ]
    for s in sorted(lay.row_x):
        lines.append(f"| {s} | {lay.row_x[s]:+.0f} mm | {lay.carrier_ms(s) - first:.0f} ms |")
    return lines


def write(g: Geometry, results, path: Path, sg: S.Geometry | None = None) -> Path:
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
    lines += ["", "## Checks", "", "| | Check | Result |", "|---|---|---|"]
    lines += [f"| {'ok' if ok else '**FAIL**'} | {name} | {detail} |" for name, ok, detail in results]
    path.write_text("\n".join(lines) + "\n")
    return path
