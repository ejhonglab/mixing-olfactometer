"""python -m cfd: how evenly an odor is mixed into the air that reaches the fly (mixing.md)."""

from __future__ import annotations

import argparse
from pathlib import Path

from . import cases as K
from .solve import CELL, FAR, FLY, pid


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m cfd", description=__doc__)
    p.add_argument("--open", default="3", help="needles that are open: 1 to 6 are one row, in the direction of the air, and 7 to 11 the other (default: %(default)s)")
    p.add_argument("--depth", type=float, default=1.5, help="mm that the needles stick out of the tube's wall; negative if they end inside it (default: %(default)s)")
    p.add_argument("--second", type=float, help="degrees around the tube from the first row of needles to the second; nan if there is no second one (default: 90, or 180 for the magazine)")
    p.add_argument("--place", default="rig", help="rig (as it is now), bowed (its tube, by 2 mm), turned (it has a quarter turn), twice (it has two), magazine, or mm of straight tube after the last needle (default: %(default)s)")
    p.add_argument("--toward", type=float, default=0.0, help="where that tube is bowed or turned to: needles 1 to 6 blow towards 0 degrees, and on the rig 7 to 11 towards 270 (default: %(default)s)")
    p.add_argument("--wide", type=float, default=K.RIG_WIDE, help="mm from the last needle to the narrower tube at the end of the rig's (default: %(default)s)")
    p.add_argument("--end", type=float, default=K.RIG_END, help="mm from the last needle to the end of that tube, which slides (default: %(default)s)")
    p.add_argument("--diffusivity", type=float, default=K.DIFFUSIVITY, help="of the odors in air, cm2/s (default: %(default)s)")
    p.add_argument("--pid", type=float, default=K.PIDS[-1], help="mL/min that your PID draws in, to print what it should read (default: %(default)s, the least that a miniPID 200B does)")
    p.add_argument("--cells", type=int, default=round(2.5 / CELL), help="in 2.5 mm: 16 or 20 is more exact, above all if needles stick out by 3 mm or more, but takes several times as long (default: %(default)s)")
    p.add_argument("--device", help="of Warp: cuda:0, or cpu, which is very slow (default: the GPU, if there is one)")
    p.add_argument("--all", action="store_true", help="run every case of mixing.md instead (about 2 hours), and draw its pictures and print its tables")
    p.add_argument("--check", action="store_true", help="compare the simulation with results that are known instead")
    p.add_argument("--more", action="store_true", help="like --all, but keep the results that are there, and only run the cases that are missing")
    p.add_argument("--jobs", type=int, default=2, help="cases to run at the same time, with --all (default: %(default)s)")
    p.add_argument("--out", type=Path, default=Path("out/mixing"), help="where --all writes (default: %(default)s)")
    a = p.parse_args()
    if a.check:
        from . import checks

        print(checks.table())
        return
    if a.all or a.more:
        from . import batch, pictures, summary

        batch.run_all(a.out, a.jobs, a.more)
        pictures.draw(a.out)
        print("\n\n".join(summary.tables(a.out).values()))
        return
    place = {"rig": lambda: K.rig(a.wide, a.end), "bowed": lambda: K.bowed(a.toward), "turned": lambda: K.turned(a.toward), "twice": K.twice, "magazine": lambda: K.magazine()[0]}.get(a.place, lambda: K.straight(float(a.place)))()
    second = (K.OPPOSITE if a.place == "magazine" else K.SECOND) if a.second is None else a.second
    case = K.Case(tuple(int(n) for n in a.open.split(",")), a.depth, (a.diffusivity,), second=second).run([place], 2.5 / a.cells, FAR * 2.5 / CELL / a.cells, device=a.device)
    print(f"1 is what perfect mixing would give.  The flow is {'steady' if case.steady else 'not steady: these are averages over time'}.\n")
    print(f"| Needle | mm to the end | At the tube's axis | Within {FLY:g} mm of it | Anywhere | CV |\n|---|---|---|---|---|---|")
    for r in case.rows([place]):
        if r["end"]:
            print(f"| {r['needle']} | {r['distance']:.0f} | {r['mid']:.2f} | {r['low']:.2f} to {r['high']:.2f} | {r['all_low']:.2f} to {r['all_high']:.2f} | {r['cv']:.0%} |")
    print(f"\nWhat a PID that draws in {a.pid:g} mL/min should read there, on the axis, and 1.5 mm from it towards each side (needles 7 to 11 come in at 90 degrees on the rig):\n")
    print("| Needle | Axis | 180 degrees, where needles 1 to 6 come in | 0 | 90 | 270 | Highest / lowest |\n|" + "---|" * 7)
    end = case.ends[place.name][-1]
    for (needle, _), read in zip(case.odors(), (pid(end.c, end.bore, a.pid / K.TOTAL) / (K.EACH / K.TOTAL)).T):
        print(f"| {needle} | " + " | ".join(f"{v:.2f}" for v in read) + f" | {read.max() / read.min():.1f} |")


if __name__ == "__main__":
    main()
