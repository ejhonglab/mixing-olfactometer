"""The simulation in cfd/, on cells that are larger than it normally uses, so that no GPU is
needed.  `python -m cfd --check` compares it with known results more closely."""

import math

import numpy as np
import pytest

pytest.importorskip("warp", reason="only `make mixing` installs it")

import warp as wp

from cfd import cases, checks, grid, odor, solve, summary
from cfd.tube import Bend, Line, Needle, Slice, Tube


def test_flow_in_a_straight_tube():
    speed, drop = checks.straight_tube(flow=500.0, cell=0.42)
    assert speed < 0.03
    assert drop == pytest.approx(1.0, abs=0.08)


@pytest.mark.parametrize("angle", [0.0, 40.0])
def test_unevenness_dies_away_as_theory_says(angle):
    rate, kept = checks.side_to_side(flow=500.0, angle=angle, length=24.0, cell=0.42)
    assert rate == pytest.approx(1.0, abs=0.06)
    assert kept == pytest.approx(1.0, abs=0.002)


def test_a_bend_is_where_it_should_be():
    tube = Tube([Line(10.0, 6.0), Bend(20.0, 90.0, 6.0, toward=90.0), Line(5.0, 4.0)], 1000.0)
    assert tube.end == pytest.approx([30.0, 0.0, 25.0])
    assert tube.axes[:, 0] == pytest.approx([0.0, 0.0, 1.0])
    half = math.sqrt(0.5) * 20.0
    s, r, bore = tube.locate(np.array([10.0 + half, 30.0, 30.0]), np.array([1.0, 0.0, 2.5]), np.array([20.0 - half, 23.0, 23.0]))
    assert s == pytest.approx([10.0 + 5.0 * math.pi, 10.0 + 10.0 * math.pi + 3.0, 0.0])
    assert r[:2] == pytest.approx([1.0, 0.0])
    assert list(bore) == [6.0, 4.0, 0.0]


def test_needles_block_the_tube_and_blow_into_it():
    tube = Tube([Line(20.0, 6.35)], 1800.0, [Needle(5.0, 180, 2.0, True), Needle(10.0, 0, 3.0), Needle(15.0, 90, 3.0)])
    at = lambda x, y, z=0.0: int(tube.label(np.array([x]), np.array([y]), np.array([z]))[0])  # noqa: E731
    wall = 6.35 / 2
    assert at(5.0, -wall + 1.9) == grid.AIR  # inside the open one
    assert at(5.7, -wall + 1.9) == at(10.0, wall - 2.9) == at(15.0, 0.0, wall - 2.9) == grid.SOLID
    assert at(5.0, -wall + 2.0 - 2.6) == grid.INLET + 1
    assert at(5.0, 0.0) == at(10.0, 0.0) == at(15.0, 0.0) == at(15.0, wall - 1.0) == grid.AIR
    g = tube.cells(0.25)
    into = [(g.link_v[k] * grid.C[g.link_q[k]]).sum() * g.dx**2 * 60 for k in ((g.link_to == n) & np.isin(g.link_q, grid.FACES) for n in (0, 1))]
    assert into == pytest.approx([1800.0, 200.0])


def test_an_odor_gets_through_two_pieces_of_tube():
    first = Tube([Line(12.5, 6.35)], 450.0, [Needle(5.0, 90, 1.5, True)], each=50.0)
    after = solve.solve(first, [0.12], [0], cell=2.5 / 6, finer=1)
    end = solve.solve(Tube([Line(15.0, 6.35)], 500.0, before=after.end), [0.12], cell=2.5 / 6, finer=1)
    assert after.steady and end.steady
    inside = after.end.r < 3.1
    for s in (after.end, end.end):
        u = s.u[0] * inside
        assert (s.c[0] * u).sum() / u.sum() == pytest.approx(0.1, rel=0.05)
    a, b = (solve.evenness(s, 0.1)[0] for s in (after.end, end.end))
    assert b.cv < a.cv and b.all_low >= a.all_low - 0.01


def test_as_much_air_leaves_a_cell_as_enters_it():
    tube = Tube([Line(8.0, 6.35)], 1800.0)
    g = tube.cells(0.42)
    given = lambda shift: tube.guess(g) * (1 + 0.1 * np.sin(5 * g.pos[:, :1] + shift))  # noqa: E731  (of which that is not true)

    def left_over(o):
        much = wp.zeros(g.n, dtype=wp.float32, device=o.device)
        wp.launch(odor.excess, g.n, [o.through, much], device=o.device)
        return np.abs(much.numpy()).max()

    o = odor.Odor(g, given(0.0), [0.12], lambda p, inlet: np.ones((1, len(p))))
    before = np.abs(o.much.numpy()).max()
    assert left_over(o) < 1e-3 * before
    later = np.zeros((g.n, 4), np.float32)
    later[:, :3] = given(0.5)
    for _ in range(30):
        o.flow(wp.array(later, dtype=wp.vec4, device=o.device), steps=10)
    assert left_over(o) < 0.01 * before


def test_evenness():
    at = np.arange(-30, 31) / 10
    y, _ = np.meshgrid(at, at, indexing="ij")
    u = np.stack([np.ones_like(y), 0 * y, 0 * y])
    even, half = solve.evenness(Slice(at, u, np.stack([0 * y + 0.1, 0.2 * (y > 0) + 0.1 * (y == 0)]), 6.0, 2000.0), 0.1)
    assert (even.mid, even.low, even.high, even.cv) == pytest.approx((1.0, 1.0, 1.0, 0.0))
    assert (half.mid, half.low, half.high) == pytest.approx((1.0, 0.0, 2.0))
    assert half.cv == pytest.approx(1.0, abs=0.03)


def test_tables(tmp_path):
    n, (few, many) = 11, (len(cases.ENDS), len(cases.RANGE))
    flat = lambda *c: np.array([np.full((n, n), v) for v in c for _ in range(few if len(c) > 1 else many)])  # noqa: E731
    one_side = 0.05 * (1 + np.linspace(-1, 1, n)[:, None] * np.ones((many, n, n)))
    np.savez(tmp_path / "ends.npz", **{"rig|3|0|2.5|90": flat(0.05), "rig, bowed 90|3|0|2.5|90": one_side, "rig|3 4|0|2.5|90": flat(0.1, 0.2), "side|3|0|2.5|90": one_side[0]})
    with open(tmp_path / "results.csv", "w") as f:
        f.write("place,end,opened,depth,stagger,second,needle,diffusivity,distance,steady,mid,low,high,all_low,all_high,cv\n")
        for way, second, mid, low, high in (("rig", 90, 0.5, 0.4, 0.8), ('"rig, bowed 90"', 90, 0.7, 0.3, 1.0), ("rig", "nan", 9, 9, 9)):
            f.write(f"{way},True,3,0,2.5,{second},3,0.07,120,True,{mid},{low},{high},0.1,2.0,0.05\n")
        f.write("rig,False,3,0,2.5,90,3,0.07,30,True,9,9,9,9,9,9\n")  # not at the end of the tube
    found = summary.tables(tmp_path)
    assert "| Rig as it is now | 1 | 0.40 to 0.80 | 0.35 to 0.90 | 0.30 to 1.00 | 0.50 to 0.70 | 5.0% to 5.0% |" in found["bounds"]
    assert "| Rig as it is now | 2.0 x | 2.0 x | 2.00 to 2.0 | 2.00 to 2.00 | 2.00 to 2.0 |" in found["mixtures"]
    assert "| 0 mm | makes no difference |  | 0.40 to 0.80, CV 5% |  |" in found["row"]
    assert "| Rig as it is now | 1.00 to 3.5 | 2.24 | 50% of cases | 1.00 to 2 | 1.52 | 50% of cases |" in found["pid"]


def test_a_pid_reads_the_air_around_it():
    n = 101
    c = np.linspace(0, 2, n)[None, :, None] * np.ones((1, n, n))  # from 0 on one side to 2 on the other
    axis, near, far, *across = solve.pid(c, 4.0, 0.05)[:, 0]
    assert (axis, *across) == pytest.approx((1.0,) * 3, abs=0.01)
    assert (near, far) == pytest.approx((0.33, 1.67), abs=0.06)  # 1.5 mm from the axis, where there is a bit more air on the inside
    assert solve.pid(c, 4.0, 1.0) == pytest.approx(1.0)  # it draws in everything


def test_every_place_has_a_group():
    found = {place.name: summary.group(place.name) for _, places in cases.everything() for place in places}
    assert found["rig, bowed 270"] == "rig" and found["rig, turned 135"] == "rig, turned" and found["magazine, inside"] == "magazine"
    assert {group for name, group in found.items() if not name.startswith("straight")} == set(summary.PLACES)


def test_places():
    assert cases.rig().length == pytest.approx(cases.RIG_END)
    assert cases.straight(300.0).length == pytest.approx(300.0)
    outside, inside = cases.magazine()
    assert 380 < outside.length < 400  # to the fly, from the set nearest to it
    assert outside.length == inside.length
    assert len({n.x for n in cases.Case((3,), 1.5).needles()}) == cases.FRONT + cases.BACK
    assert len(cases.Case((3,), 1.5, second=math.nan).needles()) == cases.FRONT
    assert cases.turned().length < cases.twice().length
