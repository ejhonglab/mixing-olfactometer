"""Write the schematics and the project file.  Any Python 3; needs KICAD_SHARE."""

import json
import os
import sys
from pathlib import Path

import circuit
import schematic

# Track widths and gaps, in mm.  JLCPCB makes 0.09 mm on four layers; these
# are well inside that.  Where a track of its class's width does not fit, the
# router may lay it at the board's minimum width, 0.2 mm (see route.py).  It
# then lays the rest of that net as narrow, so the supplies' class is no wider
# than the pads their tracks begin at, and they come out at that width throughout.
CLASSES = {
    "Default": {"track_width": 0.2, "clearance": 0.2, "via_diameter": 0.6, "via_drill": 0.3},
    "Short": {"track_width": 0.2, "clearance": 0.2, "via_diameter": 0.6, "via_drill": 0.3},  # crystals and USB: the router lays these first
    "Supply": {"track_width": 0.3, "clearance": 0.2, "via_diameter": 0.6, "via_drill": 0.3},  # 5 V and 3.3 V: under 0.5 A; as wide as the chips' pads
    "Feed": {"track_width": 0.4, "clearance": 0.2, "via_diameter": 0.8, "via_drill": 0.4},  # to one valve driver: under 0.5 A
    "Power": {"track_width": 0.8, "clearance": 0.2, "via_diameter": 0.8, "via_drill": 0.4},  # motors, flow controllers, all valves: under 1.5 A
    "Input": {"track_width": 2.0, "clearance": 0.2, "via_diameter": 0.8, "via_drill": 0.4},  # from the supply terminal to the fuse
    "Plane": {"track_width": 0.4, "clearance": 0.2, "via_diameter": 0.8, "via_drill": 0.4},  # GND and the supply, which have a layer each
}


def project(d, out: Path) -> None:
    pro = json.loads((Path(os.environ["KICAD_SHARE"]) / "template" / "kicad.kicad_pro").read_text())
    pro["meta"]["filename"] = f"{d.name}.kicad_pro"
    base = {"bus_width": 12, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "wire_width": 6}
    pro["net_settings"] = {
        "classes": [{**base, "name": name, "priority": i if name != "Default" else 2147483647, **vals} for i, (name, vals) in enumerate(CLASSES.items())],
        "meta": {"version": 4},
        "net_colors": None,
        "netclass_assignments": None,
        "netclass_patterns": [{"netclass": cls, "pattern": d.kicad_name(net)} for net, cls in sorted(d.classes.items())],
    }
    rules = pro["board"]["design_settings"].setdefault("rules", {})
    rules.update({"min_clearance": 0.15, "min_track_width": 0.2, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3, "min_via_annular_width": 0.1,
                  "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25, "min_silk_clearance": 0.15,
                  "min_text_height": 1.0, "min_text_thickness": 0.15, "solder_mask_to_copper_clearance": 0.0, "use_height_for_length_calcs": True})
    # What JLCPCB prints: letters 1 mm high of 0.15 mm lines, 0.15 mm from pads.  legend.py keeps the texts apart, and
    # these two checks hold it to that.  Connectors on the edges have their outlines drawn past it: not a fault.
    pro["board"]["design_settings"].setdefault("rule_severities", {}).update(
        {"silk_edge_clearance": "ignore", "silk_overlap": "error", "silk_over_copper": "error"})
    (out / f"{d.name}.kicad_pro").write_text(json.dumps(pro, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver")
    d = circuit.build()
    bad = d.check()
    for b_ in bad:
        print("PROBLEM:", b_)
    schematic.write(d, out, "2026-12-16", "A")
    project(d, out)
    print(f"{len([p for p in d.parts.values() if not p.ref.startswith('#')])} parts, {len(d.nets())} nets, {len(bad)} problems")
