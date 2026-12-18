"""Check fab/cpl_jlcpcb.csv against JLCPCB's own footprints.

JLCPCB turns each part from the way its footprint is drawn in their library,
which is EasyEDA's, and that often is not the way KiCad draws it.  This reads
the footprint of every part JLCPCB places from EasyEDA, puts it on the board
as the placement file says, and compares where its pads land with where the
board's pads are: pin 1 on pin 1, cathode on cathode, plus on plus.

Run it after ``fab.py``; any Python 3.  It fails if a part is turned wrong
or could not be checked, and says what ``JLC_TURN`` in ``parts.py`` should be.  It writes
``fab/rotation_check.csv``.

The footprints come from the EasyEDA Official Library (https://easyeda.com,
https://lceda.cn), whose copyright belongs to EasyEDA, so they are not in the
repository.  This reads them from ``tools/dl/easyeda``, one file for each
JLCPCB number, and does not fetch them: for a part that is not there it names
the address of its record, to save by hand.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import sexp

API = "https://easyeda.com/api/products/{}/components?version=6.4.19.5"
UNIT = 0.254  # mm: EasyEDA's footprints are in 10 mil
NEAR = 0.4  # mm: how far a pad's middle may be off.  The two libraries' pads differ by up to 0.25; a wrong turn of an 0603 is 1 mm off

# Which end of a KiCad footprint with two pads is pad 1.
KICAD_PAD1 = {"LED_SMD": "K", "Diode_SMD": "K", "Capacitor_SMD:CP_": "A"}
# The same for EasyEDA, from its symbol's pin names: anode or plus is A, cathode or minus is K.
NAMES = {"A": "A", "+": "A", "ANODE": "A", "K": "K", "C": "K", "-": "K", "CATHODE": "K"}
# Parts with no footprint saved here, whose angle was read off JLCPCB's own
# preview of an order instead: the day it was seen to be right.
SEEN = {"C18203137": "2026-12-18"}
# Where the names do not say, from the footprint's drawing.
POLARITY = {
    "C3151829": {"1": "A", "2": "K"},  # ROQANG's electrolytic, not used now: the plus sign and the base's cut corners are at pad 1
}
# EasyEDA's pad number -> KiCad's, where they count differently.
ALIAS = {
    "C6186": {"4": "2"},  # SOT-223: the tab is the output, pad 2 in KiCad
    "C318884": {"1": "1", "2": "1", "3": "2", "4": "2"},  # push button: each contact has two legs, on one side of the body each
}


def turned(p, angle):
    a = math.radians(angle)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


def board_parts(path: Path) -> dict:
    """Reference -> footprint, JLCPCB number and pads [(number, (x, y))], y up as in the placement file."""
    out = {}
    for fp in sexp.find_all(sexp.parse(path.read_text()), "footprint"):
        props = {p[1]: p[2] for p in sexp.find_all(fp, "property")}
        at = sexp.find(fp, "at")
        angle = at[3] if len(at) > 3 else 0
        pads = []
        for pad in sexp.find_all(fp, "pad"):
            x, y = turned((sexp.find(pad, "at")[1], -sexp.find(pad, "at")[2]), angle)
            pads.append((str(pad[1]), (at[1] + x, -at[2] + y)))
        out[props["Reference"]] = {"footprint": fp[1], "lcsc": props.get("LCSC", ""), "pads": pads}
    return out


def easyeda(lcsc: str, cache: Path) -> dict:
    f = cache / f"{lcsc}.json"
    if not f.exists():
        raise LookupError(f"no footprint in electronics/tools/dl/easyeda. Save EasyEDA's record of the part there as {f.name}: {API.format(lcsc)}")
    d = json.loads(f.read_text())["result"]
    names = {}
    for s in d["dataStr"]["shape"]:
        if s.startswith("P~"):
            part = s.split("^^")
            names[part[4].split("~")[4]] = part[3].split("~")[4]
    package = d["packageDetail"]
    head = package["dataStr"]["head"]
    pads = []
    for s in package["dataStr"]["shape"]:
        if s.startswith("PAD~"):
            v = s.split("~")
            pads.append((v[8], ((float(v[2]) - float(head["x"])) * UNIT, -(float(v[3]) - float(head["y"])) * UNIT)))
    return {"name": package["title"], "pads": pads, "names": names}


def numbering(part: dict, e: dict) -> list[dict]:
    """The ways EasyEDA's pad numbers may map to KiCad's: one, or two for a part that may go either way round."""
    same = {n: n for n, _ in e["pads"]}
    if part["lcsc"] in ALIAS:
        return [{**same, **ALIAS[part["lcsc"]]}]
    if len(e["pads"]) != 2:
        return [same]
    swapped = {"1": "2", "2": "1"}
    pad1 = next((v for k, v in KICAD_PAD1.items() if part["footprint"].startswith(k)), None)
    if pad1 is None:
        return [same, swapped]  # resistor, capacitor, ferrite, fuse
    ends = POLARITY.get(part["lcsc"]) or {n: NAMES.get(name.upper()) for n, name in e["names"].items()}
    if sorted(ends.values(), key=str) != ["A", "K"]:
        raise LookupError(f"EasyEDA's pin names {e['names']} do not say which pad is which: read it from the footprint's drawing and add it to POLARITY")
    return [same if ends["1"] == pad1 else swapped]


def off(part: dict, e: dict, x: float, y: float, angle: float) -> float:
    """How far the worst pad of JLCPCB's footprint lands from the board's pad for the same pin, mm."""
    best = math.inf
    for number in numbering(part, e):
        worst = 0.0
        for n, p in e["pads"]:
            q = turned(p, angle)
            there = [math.dist((x + q[0], y + q[1]), at) for m, at in part["pads"] if m == number[n]]
            worst = max(worst, min(there, default=math.inf))
        best = min(best, worst)
    return best


def main(folder: Path) -> int:
    parts = board_parts(folder / "olf_driver.kicad_pcb")
    cache = Path(__file__).resolve().parent.parent / "tools" / "dl" / "easyeda"
    kinds: dict = {}
    for row in csv.DictReader(open(folder / "fab" / "cpl_jlcpcb.csv")):
        part = parts[row["Designator"]]
        x, y, angle = float(row["Mid X"][:-2]), float(row["Mid Y"][:-2]), float(row["Rotation"])
        try:
            e = easyeda(part["lcsc"], cache)
            by = {turn: off(part, e, x, y, angle + turn) for turn in (0, 90, 180, 270)}
        except LookupError as why:  # a part that cannot be checked: say so, and go on with the others
            k = kinds.setdefault((part["lcsc"], part["footprint"].split(":")[1], ""), {"refs": [], "off": 0.0, "more": set(), "why": str(why)})
            k["refs"].append(row["Designator"])
            continue
        k = kinds.setdefault((part["lcsc"], part["footprint"].split(":")[1], e["name"]), {"refs": [], "off": 0.0, "more": set()})
        k["refs"].append(row["Designator"])
        k["off"] = max(k["off"], by[0])
        if by[0] > NEAR:
            k["more"].add(min(by, key=by.get) if min(by.values()) <= NEAR else None)
    bad = 0
    with open(folder / "fab" / "rotation_check.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["LCSC Part #", "Footprint", "JLCPCB's footprint (EasyEDA)", "Parts", "Worst pad off, mm", "Result"])
        for (lcsc, fp, name), k in sorted(kinds.items(), key=lambda kv: kv[1]["refs"][0]):
            if "why" in k and lcsc in SEEN:
                result = f"no footprint here: right in JLCPCB's preview on {SEEN[lcsc]}"
            elif "why" in k:
                result = "NOT CHECKED: " + k["why"]
            elif not k["more"]:
                result = "pads agree"
            elif None in k["more"] or len(k["more"]) > 1:
                result = "PADS DO NOT FIT at any turn: compare the footprints"
            else:
                result = f"TURNED WRONG: add {k['more'].pop()} to JLC_TURN[{lcsc!r}] in parts.py"
            bad += result != "pads agree" and lcsc not in SEEN
            w.writerow([lcsc, fp, name, len(k["refs"]), "" if "why" in k else f"{k['off']:.2f}", result])
            if result != "pads agree" and lcsc not in SEEN:
                print(f"{lcsc} {fp} ({k['refs'][0]}{', ...' if len(k['refs']) > 1 else ''}): {result}")
    n = sum(len(k["refs"]) for k in kinds.values())
    print(f"{n} parts of {len(kinds)} kinds against JLCPCB's footprints: " + (f"{bad} kinds wrong or not checked" if bad else "all pads agree")
          + "".join(f"; {lcsc} by the preview alone" for (lcsc, _, _), k in kinds.items() if "why" in k and lcsc in SEEN))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver")))
