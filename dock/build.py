"""Build everything into ``out/``: STL, STEP, the print plate, the report and
the pictures.  Exits with an error if a check fails.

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

from . import parts, report, verify
from .params import Geometry, load

ROOT = Path(__file__).resolve().parent.parent
GAP = 6.0
# Solid where the load is; everything else comes from your own profile.
SETTINGS = {"perimeters": "4", "fill_density": "40%"}


def plate(g: Geometry, meshes: dict) -> dict[str, tuple[float, float]]:
    """Centre of each part on the print bed, in rows, deepest first."""
    bed_x, bed_y = g.p.printer.bed_x, g.p.printer.bed_y
    size = {n: v.max(axis=0) - v.min(axis=0) for n, (v, _) in meshes.items()}
    at, x, y, row = {}, GAP, GAP, 0.0
    for n in sorted(size, key=lambda n: -size[n][1]):
        w, d = float(size[n][0]), float(size[n][1])
        if x + w + GAP > bed_x:
            x, y, row = GAP, y + row + GAP, 0.0
        at[n] = (x + w / 2, y + d / 2)
        x, row = x + w + GAP, max(row, d)
    if y + row + GAP > bed_y:
        raise ValueError(f"the parts need {y + row + GAP:.0f} mm of bed depth, and there are {bed_y:.0f}")
    return at


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--params", default=str(ROOT / "params.toml"))
    ap.add_argument("--set", action="append", default=[], metavar="section.key=value")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--no-previews", action="store_true", help="skip the pictures, which take most of the time")
    args = ap.parse_args(argv)

    t0 = time.time()
    g = Geometry(load(args.params if Path(args.params).exists() else None, args.set))
    out = Path(args.out)
    (out / "stl").mkdir(parents=True, exist_ok=True)
    (out / "step").mkdir(exist_ok=True)

    print("parts ...", flush=True)
    meshes = {}
    for name in parts.PART_NAMES:
        shape = to_print(parts.part(g, name), parts.PRINT_UP[name])
        meshes[name] = checks.print_mesh(shape)
        checks.write_stl(out / "stl" / f"{name}.stl", *meshes[name], header="mixing-olfactometer binary STL")
        export_step(shape, str(out / "step" / f"{name}.step"))
    at = plate(g, meshes)
    threemf.write(out / "dock.3mf", [threemf.PlateObject(n, *meshes[n], [at[n]], SETTINGS) for n in meshes])

    print("checks ...", flush=True)
    results = verify.run(g, meshes)
    report.write(g, results, out / "report.md")

    if not args.no_previews:
        from . import pictures

        print("pictures ...", flush=True)
        pictures.draw_all(g, at, out)

    for name, ok, detail in results:
        print(f"  [{'ok' if ok else 'FAIL'}] {name}: {detail}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"{failed or 'no'} check{'' if failed == 1 else 's'} failed; wrote {out} in {time.time() - t0:.0f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
