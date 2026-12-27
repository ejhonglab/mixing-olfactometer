"""The pictures of mixing.md, from what ``python -m cfd --all`` wrote."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from . import cases as K
from .solve import FLY
from .summary import at_the_end, bore, read

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, SOFT, GRID, AXIS, STEEL = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#8f8f8f"
RELATIVE = LinearSegmentedColormap.from_list("relative", ["#257de0", "#efefef", "#ec4647"])  # 0, 1 and 2 times what perfect mixing gives
RELATIVE.set_bad(STEEL)
BLUES = {0.0: "#84b9f3", 1.5: "#257de0", 4.5: "#0e3d7e"}
RIG, MAGAZINE = "#f47230", "#00b894"
STYLE = {
    "font.family": "sans-serif", "font.size": 9.5, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "xtick.major.size": 0, "ytick.major.size": 0, "ytick.minor.size": 0, "savefig.dpi": 160,
}  # fmt: skip


def _key(place: str, opened: str, depth: float) -> str:
    return f"{place}|{opened}|{depth:g}|{K.STAGGER:g}|{K.OPPOSITE if place == 'magazine' else K.SECOND:g}"


def _scale(fig, box) -> None:
    """The colors' meaning."""
    a = fig.add_axes(box)
    a.imshow(np.linspace(0, 2, 200)[None], cmap=RELATIVE, vmin=0, vmax=2, aspect="auto", extent=(0, 2, 0, 1))
    a.set_yticks([])
    a.set_xticks([0, 1, 2], ["none", "as if perfectly mixed", "twice that or more"])
    a.spines[:].set_visible(False)


def _depth(d: float) -> str:
    return f"{d:g} mm deep" if d > 0 else ("flush with the wall" if d == 0 else f"ends {-d:g} mm inside its hole")


def jets(ends: dict[str, np.ndarray]) -> plt.Figure:
    """The odor of needle 3, seen from the side, for every depth."""
    x0, x1, wide = -8.0, 27.5, 8.2  # mm from the open needle; inches
    left, right, title, foot = 0.02, 0.98, 0.27, 0.75
    tall = (right - left) * wide * K.BORE / (x1 - x0)
    height = len(K.DEPTHS) * (tall + title) + foot
    fig = plt.figure(figsize=(wide, height))
    needle = K.MARGIN + 2 * K.PITCH
    for i, d in enumerate(K.DEPTHS):
        a = fig.add_axes([left, 1 - (i + 1) * (tall + title) / height, right - left, tall / height])
        c = ends[_key("side", "3", d)] / (K.EACH / K.TOTAL)
        a.imshow(c, cmap=RELATIVE, vmin=0, vmax=2, origin="lower", aspect="auto", extent=(-needle, 2 * K.MARGIN + (K.FRONT - 1) * K.PITCH - needle, -K.BORE / 2, K.BORE / 2), interpolation="bilinear")
        a.set_xlim(x0, x1)
        a.set_yticks([])
        a.spines[["left", "right"]].set_visible(False)
        a.set_title(f"Needle {_depth(d)}", loc="left", fontsize=9.5, color=INK, pad=3)
        a.set_xticks([0, 10, 20], ["open needle", "10 mm", "20 mm after it"] if i == len(K.DEPTHS) - 1 else [""] * 3)
    _scale(fig, [0.30, 0.25 / height, 0.40, 0.12 / height])
    return fig


def maps(ends: dict[str, np.ndarray], rows: list[dict]) -> plt.Figure:
    """The odor of needle 3 across the end of the tube, for every depth and each way to the fly."""
    ways = (
        ("rig", "Rig as it is now:\n{:.0f} mm after\nthis needle"),
        ("rig, turned 135", "Quarter turn,\nmidway between\nthe two rows"),
        ("rig, turned twice", "Two quarter turns,\nat a right angle\nto each other"),
        ("magazine", "Magazine, with\ntwo bends:\n{:.0f} mm after it"),
    )  # fmt: skip
    size, step = 1.23, 1.53  # inches: the picture of the wider tube, and from row to row
    wide, height = 8.2, 1.41 + step * len(ways)
    fig = plt.figure(figsize=(wide, height))
    found = {(r["place"], r["depth"]): r for r in at_the_end(rows) if r["opened"] == "3" and r["diffusivity"] == K.DIFFUSIVITY}
    fig.text(0.012, 1 - 0.28 / height, "The end of the tube. This needle came in from the left, and on the rig the other row from the top.\nCircle: 1 mm around the axis, where the fly may be. Under each: the lowest and the highest in it.", va="center", color=SOFT)
    for k, (place, name) in enumerate(ways):
        end = bore(place)
        middle = height - 1.58 - step * k
        for i, d in enumerate(K.DEPTHS):
            x = 2.12 + 1.35 * i
            a = fig.add_axes([(x - size / 2) / wide, (middle - size / 2) / height, size / wide, size / height])
            c = ends[_key(place, "3", d)][K.RANGE.index(K.DIFFUSIVITY)] / (K.EACH / K.TOTAL)
            t = np.linspace(-1, 1, len(c))
            c = np.where(np.hypot(*np.meshgrid(t, t, indexing="ij")) < 0.99, c, np.nan)
            a.imshow(c.T, cmap=RELATIVE.with_extremes(bad="#ffffff"), vmin=0, vmax=2, origin="lower", extent=(-end / 2, end / 2, -end / 2, end / 2), interpolation="bilinear")
            a.add_patch(plt.Circle((0, 0), FLY, fill=False, color=INK, lw=1.0))
            a.set(xlim=(-K.BORE / 2, K.BORE / 2), ylim=(-K.BORE / 2, K.BORE / 2))
            a.axis("off")
            r = found[place, d]
            fig.text(x / wide, (middle - size / 2 * end / K.BORE - 0.11) / height, f"{r['low']:.2f} to {r['high']:.2f}", ha="center", va="center")
            if k == 0:
                fig.text(x / wide, (middle + 0.76) / height, {-1.5: "Needle ends\ninside its hole", 0.0: "Flush with\nthe wall"}.get(d, f"{d:g} mm\ndeep"), ha="center", va="center", color=SOFT, linespacing=1.15)
        fig.text(0.012, middle / height, name.format(found[place, 1.5]["distance"]), va="center")
    _scale(fig, [0.30, 0.30 / height, 0.40, 0.12 / height])
    return fig


def distance(rows: list[dict]) -> plt.Figure:
    """How uneven an odor is, by how far it has come."""
    fig, a = plt.subplots(figsize=(8.2, 4.6))
    fig.subplots_adjust(left=0.085, right=0.80, top=0.97, bottom=0.11)
    mine = [r for r in rows if r["diffusivity"] == K.DIFFUSIVITY]
    a.set_yscale("log")
    a.set(xlim=(0, 600), ylim=(0.01, 2.2))
    ticks = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2]
    a.set_yticks(ticks, [f"{t:.0%}" for t in ticks])
    a.minorticks_off()
    a.grid(axis="y", color=GRID, lw=0.8)
    a.set_axisbelow(True)
    a.spines[["top", "right", "left"]].set_visible(False)

    lines = [(SOFT, "nothing stirs the odor", [r for r in mine if r["place"] == "unstirred" and r["distance"] > 0])]
    lines += [(color, "needle " + _depth(d).replace("with the wall", "with\nthe wall"), [r for r in mine if r["place"].startswith("straight") and r["depth"] == d]) for d, color in BLUES.items()]
    beside = {"xytext": (9, 0), "textcoords": "offset points", "va": "center", "linespacing": 1.1, "annotation_clip": False}
    for color, name, chosen in lines:
        x, y = [r["distance"] for r in chosen], [r["cv"] for r in chosen]
        a.plot(x, y, color=color, lw=2, solid_capstyle="round", solid_joinstyle="round")
        a.annotate(name, (600, np.exp(np.interp(600, x, np.log(y)))), **beside)
    a.annotate("Straight tube, if", (600, 0.39), color=SOFT, **beside)

    ended = [r for r in at_the_end(mine) if " " not in r["opened"]]
    for place, name, color, aside, at in (  # with where the name goes
        ("rig", "Rig as it is now", RIG, 0, (72, 0.205)),
        ("rig, turned", "Rig with a\nquarter turn", RIG, 0, (196, 0.043)),
        ("rig, turned twice", "Rig with\ntwo turns", RIG, -5, (320, 0.035)),
        ("magazine", "Magazine", MAGAZINE, 5, (420, 0.024)),
    ):  # fmt: skip
        chosen = [r for r in ended if r["group"] == place]
        x = np.mean([r["distance"] for r in chosen]) + aside
        a.plot([x, x], [min(r["cv"] for r in chosen), max(r["cv"] for r in chosen)], color=color, lw=6, solid_capstyle="round", zorder=4)
        a.text(*at, name, va="center", linespacing=1.1)
    a.set_xlabel("mm of tube after the needle")
    a.set_ylabel("Unevenness across the tube (standard deviation / mean)")
    return fig


def draw(out: Path) -> None:
    """Draw what is in results.csv and ends.npz in ``out``, and write the pictures there."""
    rows, ends = read(out)
    with plt.rc_context(STYLE):
        for name, fig in (("mixing_jets", jets(ends)), ("mixing_fly", maps(ends, rows)), ("mixing_distance", distance(rows))):
            fig.savefig(out / f"{name}.png")
            plt.close(fig)
