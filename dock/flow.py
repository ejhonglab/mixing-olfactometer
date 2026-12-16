"""Estimates of pressure, flow split and delay for the line restrictors.

Orifice data are O'Keefe Controls' catalogue tables for air at room
temperature, discharging to atmosphere.
"""

from __future__ import annotations

import math

import numpy as np

from .params import Params

SCFH = 471.9  # mL/min
PSI = 6.895  # kPa
ATM = 101.3  # kPa

PSIG = (1, 5, 10, 15, 20, 25, 30)
#: SCFH at each pressure in PSIG
TABLE = {
    "M-4": (0.075, 0.18, 0.25, 0.30, 0.40, 0.47, 0.53),
    "M-5": (0.136, 0.33, 0.47, 0.59, 0.70, 0.82, 0.92),
    "M-6": (0.182, 0.45, 0.65, 0.82, 0.97, 1.12),
}
HOLE_IN = {"M-4": 0.0039, "M-5": 0.0051, "M-6": 0.0059}

TUBE_BORE = 1.59  # mm, the 1/16 in ID tubing between valves and dock
PORT_VOLUME = 0.02  # mL between a valve's seat and a fitting in its outlet


def _logs(part: str):
    sccm = [q * SCFH for q in TABLE[part]]
    return np.log(PSIG[: len(sccm)]), np.log(sccm)


def flow_at(part: str, psi):
    """mL/min through one orifice at ``psi`` gauge; beyond the table, extrapolated."""
    x, y = _logs(part)
    lx = np.log(np.maximum(psi, 1e-6))
    inside = np.interp(lx, x, y)
    low = y[0] + (lx - x[0]) * (y[1] - y[0]) / (x[1] - x[0])
    high = y[-1] + (lx - x[-1]) * (y[-1] - y[-2]) / (x[-1] - x[-2])
    return np.exp(np.where(lx < x[0], low, np.where(lx > x[-1], high, inside)))


def psi_for(part: str, sccm: float) -> float:
    """Pressure (psi gauge) that pushes ``sccm`` mL/min through one orifice."""
    lo, hi = 1e-3, 500.0
    for _ in range(80):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if flow_at(part, mid) < sccm else (lo, mid)
    return math.sqrt(lo * hi)


def split_errors(p: Params, filter_kpa: float, filter_spread: float, restrictors: bool = True, runs: int = 400) -> np.ndarray:
    """Relative error of each line's flow, for random sets of lines.

    With restrictors, the regulator holds one pressure for every set, chosen so
    that the average line gets ``slot_flow``.  Without, an MFC's fixed flow is
    split between the lines of a set.

    Args:
        p: parameters (part, number of lines, flow, matching)
        filter_kpa: typical pressure drop of a filter and vial at 200 mL/min
        filter_spread: its variation between lines (fraction, one sigma)
        restrictors: False for the filters alone, as on the rig today
        runs: number of random sets

    Returns:
        runs x slots array
    """
    r = p.restrictor
    rng = np.random.default_rng(0)
    c = np.exp(rng.normal(0.0, r.matched, (runs, r.slots)))
    # filters are laminar: drop proportional to flow
    k = filter_kpa / 200.0 * np.exp(rng.normal(0.0, filter_spread, (runs, r.slots)))
    if not restrictors:
        q = 1 / k
        return q / q.mean(axis=1, keepdims=True) - 1

    def flows(kpa):
        """Flow of each line with ``kpa`` (runs x 1) across orifice and filter."""
        lo, hi = np.zeros_like(k), np.broadcast_to(kpa, k.shape).copy()
        for _ in range(45):  # bisect the pressure between orifice and filter
            mid = (lo + hi) / 2
            more = c * flow_at(r.part, (kpa - mid) / PSI) > mid / k
            lo, hi = np.where(more, mid, lo), np.where(more, hi, mid)
        return lo / k

    lo, hi = 0.01, 400.0
    for _ in range(40):  # set the regulator
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if flows(mid).mean() < r.slot_flow else (lo, mid)
    return flows(hi) / r.slot_flow - 1


def psi_window(p: Params, error: float) -> tuple[float, float]:
    """Pressures between which an orifice's flow is within ``error`` of ``slot_flow``."""
    r = p.restrictor
    return psi_for(r.part, r.slot_flow * (1 - error)), psi_for(r.part, r.slot_flow * (1 + error))


def tail_ms(p: Params, at: str | None = None) -> float:
    """Roughly how long a line keeps flowing after its valve shuts.

    Gas stored under pressure between the valve and the orifice has to leak out
    through the orifice.  Milliseconds, at the rate it had with the valve open.
    """
    r = p.restrictor
    volume = PORT_VOLUME
    if (at or r.at) == "dock":
        volume += math.pi / 4 * TUBE_BORE**2 * r.tube_length / 1000.0
    stored = volume * psi_for(r.part, r.slot_flow) * PSI / ATM
    return stored / (r.slot_flow / 60.0) * 1000.0


# ----------------------------------------------------------------------
# The pinch selector
# ----------------------------------------------------------------------
TO_CASSETTE = 300.0  # mm of tube from the selector on to a cassette, if nothing else is known


def branch_length(p: Params) -> float:
    """mm of tube from a line's tee, behind the tee rack, to where it is pinched."""
    rise = (p.selector.lines - 1) * p.rack.level / 2  # of a row in the middle of the rack
    return 1.2 * math.hypot(p.rack.reach, rise) + p.selector.wall + 20.0


def selector_volume(p: Params, to_cassette: float = TO_CASSETTE) -> tuple[float, float]:
    """mL the selector adds between an orifice and its vial: (in the path, in dead ends).

    A line runs past one tee per set, each ``pitch * lines + partition`` further
    on, and the branches of the sets that are shut are dead ends.  The lengths
    are rough.

    Args:
        p: parameters
        to_cassette: mm of tube from the selector on to the filter
    """
    c = p.selector
    per_mm = math.pi / 4 * TUBE_BORE**2 / 1000.0
    header = (c.sets - 1) * (c.lines * c.pitch + c.partition)
    branch = branch_length(p)
    return (header + branch + to_cassette) * per_mm, (c.sets - 1) * branch * per_mm


def fill_ms(p: Params, volume: float, filter_kpa: float) -> float:
    """Roughly how much later an odor starts because ``volume`` mL more has to
    reach the pressure in front of the filter (``filter_kpa``) first."""
    return volume * filter_kpa / ATM / (p.restrictor.slot_flow / 60.0) * 1000.0
