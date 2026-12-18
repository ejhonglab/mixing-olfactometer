"""Build everything into ``out/``: STL, STEP, the print plates, the drawings
for the laser cutter, the report and the pictures.  Exits with an error if a
check fails.

    python -m dock.build --set lever.handle_radius=70 --no-previews
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from build123d import export_step
from cad_build import checks, threemf
from cad_build.geom import to_print

from . import frame as F
from . import parts, report, verify
from . import magazine as M
from . import selector as S
from . import septum_stage as stage
from . import tops as T
from .params import Geometry, load

ROOT = Path(__file__).resolve().parent.parent
GAP = 6.0
# Solid where the load is; everything else comes from your own profile.
SETTINGS = {"perimeters": "4", "fill_density": "40%"}


def plate_copies(g, meshes: dict, copies: dict[str, int] | None = None) -> dict[str, list[tuple[float, float]]]:
    """Centre of every copy of each part on the print bed, in rows, deepest first."""
    bed_x, bed_y = g.p.printer.bed_x, g.p.printer.bed_y
    copies = copies or {}
    size = {n: v.max(axis=0) - v.min(axis=0) for n, (v, _) in meshes.items()}
    at, x, y, row = {n: [] for n in size}, GAP, GAP, 0.0
    for n in sorted(size, key=lambda n: -size[n][1]):
        w, d = float(size[n][0]), float(size[n][1])
        for _ in range(copies.get(n, 1)):
            if x + w + GAP > bed_x:
                x, y, row = GAP, y + row + GAP, 0.0
            at[n].append((x + w / 2, y + d / 2))
            x, row = x + w + GAP, max(row, d)
    if y + row + GAP > bed_y:
        raise ValueError(f"the parts need {y + row + GAP:.0f} mm of bed depth, and there are {bed_y:.0f}")
    return at


def plate(g: Geometry, meshes: dict) -> dict[str, tuple[float, float]]:
    """Centre of each of the dock's parts on the print bed."""
    return {n: at[0] for n, at in plate_copies(g, meshes).items()}


OWN_PLATE = ("tee_rack",)  # too long to share the selector's plate


def selector_plate(sg: S.Geometry, meshes: dict) -> dict[str, list[tuple[float, float]]]:
    """Centre of every part of one selector on the print bed, but for the tee rack."""
    return plate_copies(sg, {n: m for n, m in meshes.items() if n not in OWN_PLATE}, {n: S.count(sg, n) for n in meshes})


BAR_COPIES = 3  # filter bars on one plate
GUIDE = "outlet_guide"  # printed by itself: one per rig, and it changes with the rig


def frame_plate(g, lay: M.Layout, meshes: dict) -> dict[str, list[tuple[float, float]]]:
    """Centre of every printed part of the magazine's frame on the print bed, but for the outlet guide."""
    return plate_copies(g, {n: m for n, m in meshes.items() if n != GUIDE}, {n: F.count(lay, n) for n in meshes})


def export(names, shape_of, up, out: Path) -> dict:
    """Write STL and STEP of each part, in its print pose; return the meshes."""
    meshes = {}
    for name in names:
        shape = to_print(shape_of(name), up[name])
        meshes[name] = checks.print_mesh(shape)
        checks.write_stl(out / "stl" / f"{name}.stl", *meshes[name], header="mixing-olfactometer binary STL")
        export_step(shape, str(out / "step" / f"{name}.step"))
    return meshes


def write_plate(path: Path, meshes: dict, at: dict) -> None:
    threemf.write(path, [threemf.PlateObject(n, *meshes[n], at[n], SETTINGS) for n in at])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--params", default=str(ROOT / "params.toml"))
    ap.add_argument("--set", action="append", default=[], metavar="section.key=value")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--no-previews", action="store_true", help="skip the pictures, which take most of the time")
    args = ap.parse_args(argv)

    t0 = time.time()
    g = Geometry(load(args.params if Path(args.params).exists() else None, args.set))
    sg = S.Geometry(g.p)
    out = Path(args.out)
    (out / "stl").mkdir(parents=True, exist_ok=True)
    (out / "step").mkdir(exist_ok=True)

    lay, tg = M.Layout(g.p), T.Geometry(g.p)

    print("parts ...", flush=True)
    meshes = export(parts.PART_NAMES, lambda n: parts.part(g, n), parts.PRINT_UP, out)
    at = plate(g, meshes)
    write_plate(out / "dock.3mf", meshes, {n: [at[n]] for n in meshes})
    selector_meshes = export(S.PART_NAMES, lambda n: S.part(sg, n), S.PRINT_UP, out)
    selector_at = selector_plate(sg, selector_meshes)
    write_plate(out / "selector.3mf", selector_meshes, selector_at)
    write_plate(out / "tee_rack.3mf", selector_meshes, plate_copies(sg, {n: selector_meshes[n] for n in OWN_PLATE}))
    frame_meshes = export(F.part_names(lay), lambda n: F.part(lay, n), F.PRINT_UP, out)
    frame_at = frame_plate(g, lay, frame_meshes)
    write_plate(out / "magazine.3mf", frame_meshes, frame_at)
    write_plate(out / "outlet_guide.3mf", frame_meshes, plate_copies(g, {GUIDE: frame_meshes[GUIDE]}))
    tops_meshes = export(T.PART_NAMES, lambda n: T.part(tg, n), T.PRINT_UP, out)
    tops_at = plate_copies(g, tops_meshes, {"filter_bar": BAR_COPIES})
    write_plate(out / "filter_bars.3mf", tops_meshes, tops_at)

    st = stage.Geometry(g.p)
    for flat in stage.flats(st):  # the stage's plates, for the laser cutter
        flat.write(out / "laser")

    print("checks ...", flush=True)
    results = verify.run(g, meshes) + verify.run_selector(sg, selector_meshes) + verify.run_magazine(g, lay, frame_meshes, tg, tops_meshes)
    results += stage.checks(st)
    report.write(g, results, out / "report.md", sg, st)

    if not args.no_previews:
        from . import pictures

        print("pictures ...", flush=True)
        pictures.draw_all(g, at, out, sg, selector_at, frame_at)

    for name, ok, detail in results:
        print(f"  [{'ok' if ok else 'FAIL'}] {name}: {detail}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"{failed or 'no'} check{'' if failed == 1 else 's'} failed; wrote {out} in {time.time() - t0:.0f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
