"""The tubes from the needles to the fly, and the cases that mixing.md is about."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import numpy as np

from . import solve as S
from .tube import Bend, Line, Needle, Slice, Tube, developed

TOTAL, EACH = 2000.0, 200.0  # mL/min: at the fly, and through each open needle
DIFFUSIVITY = 0.07  # cm2/s in air, of an ester or alcohol of about 6 carbons
RANGE = (0.05, DIFFUSIVITY, 0.12)  # from 1-octanol to acetic acid or ethanol
ENDS = (RANGE[0], RANGE[-1])
DEPTHS = (-1.5, 0.0, 1.5, 3.0, 4.5)  # mm that the needles stick out of the tube's wall, which nobody measured
FACING = (0.0, 1.5, 2.5)  # the same, for two rows that are face to face: deeper, there is hardly a gap left between their ends

BORE = 6.35  # of the carrier tube
PITCH = 5.0  # of the needles in a clamp
FRONT, BACK = 6, 5  # needles on each side
STAGGER = PITCH / 2  # from the first needle on one side to the first on the other
MARGIN = 12.5  # of tube before the first needle and after the last one that is solved together with them

# The rig as it is now, off a photo (within about 10%): a narrower tube is pushed into the end of the carrier tube
RIG_WIDE = 47.0  # from the last needle to that tube
RIG_END = 106.0  # from the last needle to its end
RIG_END_BORE = 4.7625
WAYS = {0.0: "", 90.0: ", across", 180.0: ", back"}  # that it can bend


@dataclass
class Place:
    """The way to the fly, from ``MARGIN`` after the last needle, in pieces that are solved one after the other."""

    name: str
    pieces: list[list[Line | Bend]]

    @property
    def length(self) -> float:
        """From the last needle to the tube's end."""
        return MARGIN + sum(p.length for piece in self.pieces for p in piece)


def rig() -> Place:
    """The rig as it is now."""
    return Place("rig", [[Line(RIG_WIDE - MARGIN, BORE), Line(RIG_END - RIG_WIDE, RIG_END_BORE)]])


def turned(toward: float = 0.0, radius: float = 75.0) -> Place:
    """The rig, if its carrier tube made a quarter turn before the narrower tube.

    Args:
        toward: 0 is away from needles 1 to 6, 180 is back towards them, and 90 is across
    """
    return Place("rig, turned" + WAYS[toward], [[Line(RIG_WIDE - MARGIN, BORE), Bend(radius, 90.0, BORE, toward), Line(10.0, BORE)], [Line(10.0, BORE), Line(RIG_END - RIG_WIDE, RIG_END_BORE)]])


def bowed(toward: float = 0.0, radius: float = 500.0) -> Place:
    """The rig, if its tube is not quite straight, but bowed by about 2 mm.  ``toward`` is as in :func:`turned`."""
    ends, wide = 5.0, RIG_WIDE - MARGIN
    bends = [Bend(radius, math.degrees(length / radius), bore, toward) for length, bore in ((wide - ends, BORE), (RIG_END - RIG_WIDE - ends, RIG_END_BORE))]
    return Place("rig, bowed" + WAYS[toward], [[Line(ends, BORE), *bends, Line(ends, RIG_END_BORE)]])


def straight(length: float, piece: float = 50.0) -> Place:
    """Only more of the carrier tube, until ``length`` mm after the last needle."""
    n = max(round((length - MARGIN) / piece), 1)
    return Place(f"straight {length:g}", [[Line((length - MARGIN) / n, BORE)] for _ in range(n)])


def magazine() -> tuple[Place, Place]:
    """From the set in the magazine that is nearest to the fly, as params.toml has it: for needles 1 to 6, and
    for 7 to 11, which are on the inside of the tube's first bend.  (The second is a mirror image, in which
    those are 1 to 6.)"""
    from dock import magazine as M
    from dock.params import load

    a = M.Layout(load("params.toml"))
    o = a.outlet
    last = max(x for pl in a.places for x, _, _ in a.needles(pl))
    level, nose = a.bed_x[1] - last - MARGIN + o.lead, math.dist(o.straight, o.tip)
    out = []
    for name, toward in (("magazine", 0.0), ("magazine, inside", 180.0)):
        out.append(Place(name, [
            [Line(level - 10.0, BORE)],
            [Line(10.0, BORE), Bend(o.turn_r, 90.0, BORE, toward), Line(20.0, BORE)],
            [Line(o.run + M.GUIDE_IN - 30.0, BORE)],
            [Line(10.0, BORE), Bend(o.bend_r, math.degrees(o.angle), BORE, 90.0), Line(nose, BORE)],
        ]))  # fmt: skip
    return out[0], out[1]


@dataclass
class Case:
    """Which needles are open, how deep all of them are, and what comes out of them.

    Needles 1 to 6 are on one side of the tube, in the direction of the air, and 7 to 11 on the other.
    """

    opened: tuple[int, ...]
    depth: float
    diffusivity: tuple[float, ...] = (DIFFUSIVITY,)
    stagger: float = STAGGER
    steady: bool = True
    side: np.ndarray | None = None  # of the tube with the needles (see cfd.solve.Solved)
    ends: dict[str, list[Slice]] = field(default_factory=dict)  # for each place: what is there after the needles, and after each piece

    @property
    def name(self) -> str:
        return f"{' '.join(map(str, self.opened))}|{self.depth:g}|{self.stagger:g}"

    def needles(self) -> list[Needle]:
        x = [MARGIN + PITCH * i for i in range(FRONT)] + [MARGIN + self.stagger + PITCH * i for i in range(BACK)]
        return [Needle(x[k], -1 if k < FRONT else 1, self.depth, k + 1 in self.opened) for k in range(FRONT + BACK)]

    def odors(self) -> list[tuple[int, float]]:
        """The needle and the diffusivity of each odor that is followed."""
        return [(n, d) for n in sorted(self.opened) for d in self.diffusivity]

    def run(self, places: list[Place], cell: float = S.CELL, far: float = S.FAR, finer: int = 2, device: str | None = None) -> Case:
        """Find ``side`` and ``ends``.  ``far`` is the size of the cells after the needles, and the other arguments are
        those of :func:`cfd.solve.solve`."""
        which = {n: k for k, n in enumerate(sorted(self.opened))}
        d = [d for _, d in self.odors()]
        first = Tube([Line(2 * MARGIN + PITCH * (FRONT - 1), BORE)], TOTAL - EACH * len(which), self.needles(), EACH)
        near = S.solve(first, d, [which[n] for n, _ in self.odors()], cell, finer, device)
        self.side, self.steady = near.side, near.steady
        for place in places:
            self.ends[place.name] = [near.end]
            for parts in place.pieces:
                s = S.solve(Tube(parts, TOTAL, before=self.ends[place.name][-1]), d, (), far, 1, device)
                self.steady &= s.steady
                self.ends[place.name].append(s.end)
        return self

    def rows(self, places: list[Place]) -> list[dict]:
        """The results, for a table: ``end`` is the tube's end, at the fly."""
        out = []
        for place in places:
            for k, s in enumerate(self.ends[place.name]):
                for (needle, d), e in zip(self.odors(), S.evenness(s, EACH / TOTAL)):
                    far = first_to_end(self.needles()[needle - 1]) + sum(p.length for piece in place.pieces[:k] for p in piece)
                    out.append({"place": place.name, "end": k == len(place.pieces), "opened": " ".join(map(str, self.opened)), "depth": self.depth, "stagger": self.stagger,
                                "needle": needle, "diffusivity": d, "distance": round(far, 1), "steady": self.steady, **{a: round(float(v), 4) for a, v in asdict(e).items()}})  # fmt: skip
        return out


def first_to_end(n: Needle) -> float:
    """From a needle to the end of the piece of tube that has the needles, mm."""
    return 2 * MARGIN + PITCH * (FRONT - 1) - n.x


def unstirred(length: float, middle: bool = False, diffusivity: tuple[float, ...] = RANGE, piece: float = 50.0) -> list[tuple[float, Slice]]:
    """The worst that could be: an odor that starts along one side of a straight tube, or in the ``middle`` of it,
    in as much of the air as a needle gives, and that nothing but diffusion spreads.

    Returns:
        distances, mm, and what is there
    """
    at = np.linspace(-BORE / 2, BORE / 2, 81)
    y, z = np.meshgrid(at, at, indexing="ij")
    r = np.hypot(y, z)
    u = developed(TOTAL, BORE, r)
    off = r if middle else y
    order = np.argsort(off, axis=None)
    edge = np.interp(EACH / TOTAL, np.cumsum(u.flat[order]) / u.sum(), off.flat[order])
    c = np.clip((edge - off) / (at[1] - at[0]) + 0.5, 0, 1)
    c *= EACH / TOTAL * u.sum() / (c * u).sum()
    out = [(0.0, Slice(at, np.stack([u, 0 * u, 0 * u]), np.stack([c] * len(diffusivity)), BORE, TOTAL))]
    for k in range(1, round(length / piece) + 1):
        out.append((k * piece, S.solve(Tube([Line(piece, BORE)], TOTAL, before=out[-1][1]), list(diffusivity), finer=1).end))
    return out


def everything() -> list[tuple[Case, list[Place]]]:
    """All the cases of mixing.md, and the ways to the fly that each is followed along."""
    (outside, inside), long = magazine(), straight(612.5)
    ways, others = [rig(), *(bowed(w) for w in WAYS), turned(), outside], [turned(90.0), turned(180.0), inside]
    out = []
    for depth in DEPTHS:
        out.append((Case((3,), depth, RANGE), ways + others + ([long] if depth in (0.0, 1.5, 4.5) else [])))
        out.append((Case((1, 2, 3, 4, 5), depth, ENDS), ways + others))
        out += [(Case((n,), depth, RANGE), ways) for n in (1, 6)]
        out += [(Case(several, depth, ENDS), ways) for several in ((3, 4), (1, 6), (3, 9), (1, 3, 5, 8, 10))]
    return out + [(Case((3, 8), depth, ENDS, stagger=PITCH), [outside]) for depth in FACING]  # as the magazine has them
