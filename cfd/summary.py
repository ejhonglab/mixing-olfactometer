"""The tables of mixing.md, from what ``python -m cfd --all`` wrote."""

from __future__ import annotations

import csv
import itertools
import math
from pathlib import Path

import numpy as np

from . import cases as K
from .solve import FLY, pid

WORDS = ("place", "end", "opened", "needle", "steady")  # the columns of results.csv that are not numbers
PLACES = {"rig": "Rig as it is now", "rig, turned": "Rig with a quarter turn in its tube", "rig, turned twice": "Rig with two, at a right angle to each other", "magazine": "Magazine"}


def group(place: str) -> str:
    """Which of ``PLACES`` this counts as.  All ways to bow the rig's tube are the rig as it is, as nobody knows how
    straight it is, and a quarter turn can be in any direction."""
    return next((p for p in sorted(PLACES, key=len, reverse=True) if place.startswith(p)), place)


def read(out: Path) -> tuple[list[dict], dict[str, np.ndarray]]:
    """The rows of results.csv, and ends.npz."""
    with open(out / "results.csv", newline="") as f:
        rows = [{k: v if k in WORDS else float(v or "nan") for k, v in r.items()} for r in csv.DictReader(f)]
    return rows, dict(np.load(out / "ends.npz"))


def name(row: dict) -> str:
    """Of what a row is about, as in ends.npz: place|needles open|their depth|stagger|second."""
    return "|".join([row["place"]] + ([row["opened"], *(f"{float(row[k]):g}" for k in ("depth", "stagger", "second"))] if row.get("opened") else []))


def at_the_end(rows: list[dict]) -> list[dict]:
    """Those at the end of a tube with needles, with the ``group`` of each.  Those with a single row of needles are left
    out, as they are only there to compare."""
    return [{**r, "group": group(r["place"])} for r in rows if r["end"] == "True" and not math.isnan(r["second"])]


def tables(out: Path) -> dict[str, str]:
    """In Markdown: the bounds over all cases, those for each depth of the needles, how the needles of a row differ, what it
    means for mixtures, and what a PID should read."""
    rows, ends = read(out)
    found = at_the_end(rows)
    near = f"ithin {FLY:g} mm of the "

    def some(place, many, depths=K.DEPTHS + K.FACING):
        return [r for r in found if r["group"] == place and len(r["opened"].split()) in many and r["depth"] in depths]

    def bounds(title, many, chosen):
        best, worst = (_span([pick(chosen, key=lambda r: r["high"] - r["low"])], "low", "high") for pick in (min, max))
        usual = " to ".join(f"{np.median([r[k] for r in chosen]):.2f}" for k in ("low", "high"))
        return f"| {title} | {many} | {best} | {usual} | {worst} | {_span(chosen, 'mid')} | {_span(chosen, 'cv')} |"

    lines = [f"| W{near}tube's axis | Needles open | Best case | Usually | Worst case | At the axis, in all cases | CV, in all cases |", "|---" * 7 + "|"]
    lines += [bounds(title, words, some(place, many)) for place, title in PLACES.items() for many, words in (((1,), "1"), ((2, 5), "2 or 5")) if some(place, many)]
    for place, where in (("unstirred", "along the wall"), ("unstirred, in the middle", "in the middle")):
        chosen = [r for r in rows if r["place"] == place and 100 <= r["distance"] <= 150]
        if chosen:
            lines.append(bounds(f"100 to 150 mm of straight tube, if an odor started {where} and nothing stirred it", "", chosen))

    by_depth = ["| Needles stick out by | Rig as it is now, 1 open | 5 open | With a quarter turn, 1 open | 5 open | With two, 1 open | 5 open |", "|---" * 7 + "|"]
    for d in K.DEPTHS:
        chosen = [some(place, many, (d,)) for place in ("rig", "rig, turned", "rig, turned twice") for many in ((1,), (5,))]
        by_depth.append(f"| {d:g} mm | " + " | ".join(_span(c, "low", "high") if c else "" for c in chosen) + " |")

    in_row = ["| Needles stick out by | Other row | Needle 1, furthest from the fly | Needle 3 | Needle 6, closest to it |", "|---" * 5 + "|"]
    for d in K.DEPTHS:
        for second, words in ((math.nan, "none"), (K.SECOND, "yes")) if d > 0 else ((K.SECOND, "makes no difference"),):
            chosen = [next((r for r in rows if name(r) == f"rig|{n}|{d:g}|{K.STAGGER:g}|{second:g}" and r["end"] == "True" and r["diffusivity"] == K.DIFFUSIVITY), None) for n in (1, 3, 6)]
            in_row.append(f"| {d:g} mm | {words} | " + " | ".join(f"{r['low']:.2f} to {r['high']:.2f}, CV {r['cv']:.0%}" if r else "" for r in chosen) + " |")

    mixtures = [f"| | Two odors of a mixture differ by up to, at the axis | w{near}axis | An odor in a mixture, over the same one alone, at the axis | in half of all cases | w{near}axis |", "|---" * 6 + "|"]
    for place, title in PLACES.items():
        apart, over = _mixtures(place, ends)
        if len(apart) and len(over):
            mixtures.append(f"| {title} | {apart[:, 0].max():.1f} x | {apart[:, 1].max():.1f} x | {over[:, 0].min():.2f} to {over[:, 0].max():.1f} | {np.percentile(over[:, 0], 25):.2f} to {np.percentile(over[:, 0], 75):.2f} | {over[:, 1].min():.2f} to {over[:, 2].max():.1f} |")

    readings = ["| Highest reading over the lowest, if the PID draws in | " + " | ".join(f"{draw:g} mL/min | Usually | At least 1.5 in" for draw in K.PIDS) + " |", "|---" * (1 + 3 * len(K.PIDS)) + "|"]
    for place, title in PLACES.items():
        cells = []
        for draw in K.PIDS:
            read_there = [pid(c, bore(k), draw / K.TOTAL) for k, c in ends.items() if group(k.split("|")[0]) == place and " " not in k.split("|")[1] and not k.endswith("|nan")]
            over = np.concatenate([r.max(axis=0) / np.maximum(r.min(axis=0), 1e-4) for r in read_there]) if read_there else np.array([])
            cells += [f"{over.min():.2f} to {over.max():.2g}", f"{np.median(over):.2f}", f"{(over >= 1.5).mean():.0%} of cases"] if len(over) else []
        if cells:
            readings.append(f"| {title} | " + " | ".join(cells) + " |")
    return {"bounds": "\n".join(lines), "depths": "\n".join(by_depth), "row": "\n".join(in_row), "mixtures": "\n".join(mixtures), "pid": "\n".join(readings)}


def bore(place: str) -> float:
    """At the tube's end, mm."""
    return K.RIG_END_BORE if place.startswith("rig") else K.BORE


def _span(rows: list[dict], low: str, high: str | None = None) -> str:
    """From the lowest of one column to the highest of another, or of the same."""
    def show(v):
        return (f"{v:.0%}" if v > 0.1 else f"{v:.1%}") if low == "cv" else f"{v:.2f}"

    return f"{show(min(r[low] for r in rows))} to {show(max(r[high or low] for r in rows))}"


def _mixtures(place: str, ends: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """For any two odors in a mixture, the ratio of one to the other at the axis, and the highest at any one point near it;
    and for each odor that was also run alone, how much more of it there is in the mixture: at the axis, and the least and the most near it.

    Args:
        place: one of ``PLACES``
    """
    apart, over, many = [], [], len(K.ENDS)
    for key, c in ends.items():
        where, opened, *rest = key.split("|")
        needles = opened.split()
        if len(needles) < 2 or where == "side" or group(where) != place:
            continue
        r = np.hypot(*np.meshgrid(*[np.linspace(-1, 1, c.shape[1])] * 2, indexing="ij")) * bore(where) / 2
        mid, near = c[:, r < 0.5].mean(axis=1), c[:, r < FLY]
        for i, j in itertools.permutations(range(len(c)), 2):
            if i // many != j // many:
                apart.append((mid[i] / mid[j], (near[i] / near[j]).max()))
        for i in range(len(c)):
            alone = ends.get("|".join([where, needles[i // many], *rest]))
            if alone is not None:
                one = alone[K.RANGE.index(K.ENDS[i % many])]
                more = near[i] / one[r < FLY]
                over.append((mid[i] / one[r < 0.5].mean(), more.min(), more.max()))
    return np.array(apart), np.array(over)
