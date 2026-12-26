"""python -m cfd: how evenly an odor is mixed into the air that reaches the fly (mixing.md)."""

from __future__ import annotations

import argparse
from pathlib import Path

from . import cases as K
from .solve import FLY


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m cfd", description=__doc__)
    p.add_argument("--open", default="3", help="needles that are open: 1 to 6 are on one side, in the direction of the air, and 7 to 11 on the other (default: %(default)s)")
    p.add_argument("--depth", type=float, default=1.5, help="mm that the needles stick out of the tube's wall; negative if they end inside it (default: %(default)s)")
    p.add_argument("--place", default="rig", help="rig (as it is now), bowed (its tube, by 2 mm), turned (it has a quarter turn), magazine, or mm of straight tube after the last needle (default: %(default)s)")
    p.add_argument("--diffusivity", type=float, default=K.DIFFUSIVITY, help="of the odors in air, cm2/s (default: %(default)s)")
    p.add_argument("--device", help="of Warp: cuda:0, or cpu, which is very slow (default: the GPU, if there is one)")
    p.add_argument("--all", action="store_true", help="run every case of mixing.md instead (about 50 minutes), and draw its pictures and print its tables")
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
        print(summary.tables(a.out))
        return
    place = {"rig": K.rig, "bowed": K.bowed, "turned": K.turned, "magazine": lambda: K.magazine()[0]}.get(a.place, lambda: K.straight(float(a.place)))()
    case = K.Case(tuple(int(n) for n in a.open.split(",")), a.depth, (a.diffusivity,)).run([place], device=a.device)
    print(f"1 is what perfect mixing would give.  The flow is {'steady' if case.steady else 'not steady: these are averages over time'}.\n")
    print(f"| Needle | mm to the end | At the tube's axis | Within {FLY:g} mm of it | Anywhere | CV |\n|---|---|---|---|---|---|")
    for r in case.rows([place]):
        if r["end"]:
            print(f"| {r['needle']} | {r['distance']:.0f} | {r['mid']:.2f} | {r['low']:.2f} to {r['high']:.2f} | {r['all_low']:.2f} to {r['all_high']:.2f} | {r['cv']:.0%} |")


if __name__ == "__main__":
    main()
