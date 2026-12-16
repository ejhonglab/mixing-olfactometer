"""``report.md``: what to buy, how the restrictors should behave, and the checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from . import flow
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


def write(g: Geometry, results, path: Path) -> Path:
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
        "", "## Checks", "", "| | Check | Result |", "|---|---|---|",
    ]
    lines += [f"| {'ok' if ok else '**FAIL**'} | {name} | {detail} |" for name, ok, detail in results]
    path.write_text("\n".join(lines) + "\n")
    return path
