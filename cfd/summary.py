"""The tables of mixing.md, from what ``python -m cfd --all`` wrote."""

from __future__ import annotations

import csv
import itertools
from pathlib import Path

import numpy as np

from . import cases as K
from .solve import FLY

WORDS = ("place", "end", "opened", "needle", "steady")  # the columns of results.csv that are not numbers
PLACES = {
    "rig": "Rig as it is now", "rig, turned": "Rig with a quarter turn towards or away from a row of needles",
    "rig, turned, across": "Rig with a quarter turn across them", "magazine": "Magazine",
}  # fmt: skip


def group(place: str) -> str:
    """Which of ``PLACES`` it counts as.  Nobody knows how straight the rig's tube is, so all ways to bow it do."""
    return next((p for p in sorted(PLACES, key=len, reverse=True) if place.startswith(p)), place)


def read(out: Path) -> tuple[list[dict], dict[str, np.ndarray]]:
    """The rows of results.csv, and ends.npz."""
    with open(out / "results.csv", newline="") as f:
        rows = [{k: v if k in WORDS else float(v or "nan") for k, v in r.items()} for r in csv.DictReader(f)]
    return rows, dict(np.load(out / "ends.npz"))


def name(row: dict) -> str:
    """Of what a row is about, as in ends.npz: place|needles open|their depth|stagger."""
    return "|".join([row["place"]] + ([row["opened"], f"{float(row['depth']):g}", f"{float(row['stagger']):g}"] if row.get("opened") else []))


def tables(out: Path) -> str:
    """In Markdown: the bounds over all cases, those for each depth of the needles, and what they mean for mixtures."""
    rows, ends = read(out)
    near = f"ithin {FLY:g} mm of "

    def some(place, many, depths=K.DEPTHS + K.FACING):
        return [r for r in rows if r["end"] == "True" and group(r["place"]) == place and len(r["opened"].split()) in many and r["depth"] in depths]

    def bounds(title, many, chosen):
        best, worst = (_span([pick(chosen, key=lambda r: r["high"] - r["low"])], "low", "high") for pick in (min, max))
        usual = " to ".join(f"{np.median([r[k] for r in chosen]):.2f}" for k in ("low", "high"))
        lines.append(f"| {title} | {many} | {best} | {usual} | {worst} | {_span(chosen, 'mid')} | {_span(chosen, 'cv')} |")

    lines = [f"| W{near}the tube's axis | Needles open | Best case | Usually | Worst case | At the axis, in all cases | CV, in all cases |", "|---" * 7 + "|"]
    for place, title in PLACES.items():
        for many, words in (((1,), "1"), ((2, 5), "2 or 5")):
            if some(place, many):
                bounds(title, words, some(place, many))
    for place, where in (("unstirred", "along the wall"), ("unstirred, in the middle", "in the middle")):
        chosen = [r for r in rows if r["place"] == place and 100 <= r["distance"] <= 150]
        if chosen:
            bounds(f"100 to 150 mm of straight tube, if an odor started {where} and nothing stirred it", "", chosen)

    lines += ["", f"W{near}the axis, in all cases with each depth:", "", "| Needles stick out by | Rig as it is now, 1 open | 5 open | With a quarter turn towards or away from a row, 1 open | 5 open |", "|---" * 5 + "|"]
    for d in K.DEPTHS:
        found = [some(place, many, (d,)) for place in ("rig", "rig, turned") for many in ((1,), (5,))]
        lines.append(f"| {d:g} mm | " + " | ".join(_span(f, "low", "high") if f else "" for f in found) + " |")

    lines += ["", f"| | Two odors of a mixture differ by up to, at the axis | w{near}it | An odor in a mixture, over the same one alone, at the axis | w{near}it |", "|---" * 5 + "|"]
    for place, title in PLACES.items():
        apart, over = _mixtures(place, ends)
        if len(apart) and len(over):
            lines.append(f"| {title} | {apart[:, 0].max():.1f} x | {apart[:, 1].max():.1f} x | {over[:, 0].min():.1f} to {over[:, 0].max():.1f} | {over[:, 1].min():.1f} to {over[:, 2].max():.1f} |")
    return "\n".join(lines)


def _span(rows: list[dict], low: str, high: str | None = None) -> str:
    """From the lowest of one column to the highest of another, or of the same."""
    def show(v):
        return (f"{v:.0%}" if v > 0.1 else f"{v:.1%}") if low == "cv" else f"{v:.2f}"

    return f"{show(min(r[low] for r in rows))} to {show(max(r[high or low] for r in rows))}"


def _mixtures(place: str, ends: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """For any two odors in a mixture, the ratio of one to the other at the axis, and the highest at any one point near it;
    and for each odor that was also run alone, how much more of it there is in the mixture: at the axis, and the least and the most near it."""
    apart, over, many = [], [], len(K.ENDS)
    for key, c in ends.items():
        where, opened, *rest = key.split("|")
        needles = opened.split()
        if group(where) != place or len(needles) == 1:
            continue
        r = np.hypot(*np.meshgrid(*[np.linspace(-1, 1, c.shape[1])] * 2, indexing="ij")) * (K.RIG_END_BORE if place.startswith("rig") else K.BORE) / 2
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
