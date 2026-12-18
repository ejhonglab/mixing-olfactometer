"""Files for JLCPCB from the finished board: the parts list (BOM), where each
part goes (CPL), and the list of what is soldered by hand.

The angles in the CPL are JLCPCB's, not KiCad's: see ``JLC_TURN`` in
``parts.py``, and ``jlc_check.py``, which checks them.

Run after ``kicad-cli pcb export pos``; any Python 3.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import circuit
from parts import JLC_TURN


def main(folder: Path) -> None:
    d = circuit.build()
    parts = [p for p in d.parts.values() if not p.ref.startswith(("#", "H", "JP"))]
    placed = [p for p in parts if not p.dnp and not p.hand]
    fab = folder / "fab"
    fab.mkdir(exist_ok=True)

    def package(p):
        return p.footprint.split(":")[1]

    groups: dict = {}
    for p in placed:
        groups.setdefault((p.lcsc, p.value, package(p)), []).append(p.ref)
    with open(fab / "bom_jlcpcb.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (lcsc, value, fp), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([value, ",".join(refs), fp, lcsc])

    pos = {row["Ref"]: row for row in csv.DictReader(open(fab / "pos_kicad.csv"))}
    with open(fab / "cpl_jlcpcb.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for p in placed:
            r = pos[p.ref]
            if p.lcsc not in JLC_TURN:
                raise SystemExit(f"{p.ref}: no entry for {p.lcsc} in JLC_TURN of parts.py. Add 0 and run jlc_check.py")
            angle = (float(r["Rot"]) + JLC_TURN[p.lcsc]) % 360  # KiCad's angle to JLCPCB's
            w.writerow([p.ref, f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm", "Top", f"{angle:.0f}"])

    by_hand: dict = {}
    for p in parts:
        if p.hand or p.dnp:
            by_hand.setdefault((p.value, p.mpn, p.lcsc, package(p), p.dnp), []).append(p.ref)
    with open(fab / "by_hand.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["What", "Part", "JLCPCB / LCSC number", "Footprint", "References", "How many", "Fitted"])
        for (value, mpn, lcsc, fp, dnp), refs in sorted(by_hand.items(), key=lambda kv: kv[1][0]):
            w.writerow([value, mpn, lcsc, fp, " ".join(refs), len(refs), "no: only if wanted" if dnp else "yes"])
    kinds = len({k[0] for k in groups})
    print(f"{len(placed)} parts placed by JLCPCB, of {kinds} kinds; {sum(len(r) for r in by_hand.values())} by hand or left out")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver"))
