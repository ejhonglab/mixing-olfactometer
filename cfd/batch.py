"""Runs all the cases of mixing.md, some at a time.  (Not in __main__, where worker processes could not find it.)"""

from __future__ import annotations

import csv
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from . import cases as K
from . import summary
from .solve import evenness


def _run(k: int, where: list[str]) -> tuple[list[dict], dict[str, np.ndarray]]:
    """One case, along the ways to the fly with these names: its rows of results.csv, and what ends.npz has of it."""
    case, places = K.everything()[k]
    places = [p for p in places if p.name in where]
    case.run(places)
    ends = {f"{place}|{case.name}": s[-1].c.astype(np.float32) for place, s in case.ends.items()}
    if len(case.opened) == 1:
        ends[f"side|{case.name}"] = case.side[case.diffusivity.index(K.DIFFUSIVITY)]
    return case.rows(places), ends


def _unstirred(name: str, length: float) -> tuple[list[dict], dict]:
    """The same, if nothing but diffusion spreads the odor."""
    return [{"place": name, "diffusivity": d, "distance": far, **{a: round(float(v), 4) for a, v in vars(e).items()}}
            for far, s in K.unstirred(length, "middle" in name) for d, e in zip(K.RANGE, evenness(s, K.EACH / K.TOTAL))], {}  # fmt: skip


def run_all(out: Path, jobs: int, more: bool) -> None:
    """Run every case, or only what ``out`` has no results of.  results.csv, and ends.npz with what the pictures
    show, are written again after each."""
    alone = {"unstirred": 600.0, "unstirred, in the middle": 150.0}  # and how far each is followed, mm
    rows, ends = summary.read(out) if more and (out / "results.csv").exists() else ([], {})
    out.mkdir(parents=True, exist_ok=True)
    order, failed, t = {}, [], time.time()
    with ProcessPoolExecutor(jobs, multiprocessing.get_context("spawn")) as pool:
        doing = {}
        for k, (case, places) in enumerate(K.everything()):
            order.update({f"{p.name}|{case.name}": len(order) + i for i, p in enumerate(places)})
            missing = [p.name for p in places if f"{p.name}|{case.name}" not in ends]
            if missing:
                doing[pool.submit(_run, k, missing)] = case.name
        for name, length in alone.items():
            order[name] = len(order)
            if name not in {r["place"] for r in rows}:
                doing[pool.submit(_unstirred, name, length)] = name
        for i, f in enumerate(as_completed(doing), 1):
            if f.exception():
                failed.append(f"{doing[f]}: {f.exception()!r}")
                continue
            some, new = f.result()
            rows = sorted(rows + some, key=lambda r: order[summary.name(r)])
            ends.update(new)
            with open(out / "results.csv", "w", newline="") as csv_file:
                w = csv.DictWriter(csv_file, max(rows, key=len))
                w.writeheader()
                w.writerows(rows)
            np.savez_compressed(out / "ends.npz", **ends)
            print(f"{i} of {len(doing)} after {(time.time() - t) / 60:.0f} min: {doing[f]}", flush=True)
    if failed:
        raise SystemExit("\n".join(["These cases failed, and --more runs only them again:", *failed]))
