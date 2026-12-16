import dataclasses
import math

import numpy as np
import pytest
from build123d import Pos
from cad_build import checks
from cad_build.geom import box, to_print

from dock import assembly as A
from dock import build, flow, report, verify
from dock import magazine as M
from dock import selector as S
from dock.params import Geometry, load


def geometry(*overrides):
    return S.Geometry(load(None, list(overrides)))


def meshes(sg):
    return {n: checks.print_mesh(to_print(S.part(sg, n), S.PRINT_UP[n])) for n in S.PART_NAMES}


def failures(sg):
    return [(name, detail) for name, ok, detail in verify.run_selector(sg, meshes(sg)) if not ok]


def result(results, name):
    return next(ok for n, ok, _ in results if n == name)


@pytest.mark.parametrize(
    "overrides",
    [
        (),
        ("selector.lines=5",),
        ("selector.sets=3", "spring.rate=3.5", "spring.free=16", "spring.solid=7"),
        ("tube.od=4.0", "tube.bore=2.0", "selector.pitch=7.5", "selector.free_deg=52", "motor.torque=1.3", "motor.face=56.4", "motor.holes=47.1", "motor.pilot_d=38.1", "motor.shaft_d=6.35", "printer.bed_x=300"),
        ("selector.sets=2", "selector.lines=3", "spring.per_bar=1", "encoder.magnet_t=3", "encoder.gap=2.5"),
    ],
)
def test_all_checks_pass(overrides):
    assert failures(geometry(*overrides)) == []


# ----------------------------------------------------------------------
# The cam
# ----------------------------------------------------------------------
def test_each_position_opens_its_own_set():
    sg = geometry()
    for pos in range(S.POSITIONS):
        for off in (-5.9, 0.0, 5.9):
            assert sg.open_set(pos * 60.0 + off) == pos % S.POSITIONS
    assert sg.open_set(30.0) is None  # set 1 is on its way up
    assert sg.open_set(90.0) is None  # sets 1 and 2 are both partly open
    three = geometry("selector.sets=3")
    assert [three.open_set(a) for a in (180.0, 240.0, 300.0)] == [3, 0, 0]


def test_a_bar_lifts_by_what_its_tubes_need():
    sg = geometry()
    assert sg.bar_lift(1, 60.0) == pytest.approx(sg.lift)
    assert sg.gap_shut + sg.lift > sg.p.tube.od
    assert sg.bar_lift(1, 60.0 - sg.p.selector.free_deg) == 0.0
    lifts = [sg.bar_lift(2, a) for a in np.linspace(60.0, 120.0, 40)]
    assert lifts == sorted(lifts) and lifts[0] == 0.0


def test_cam_outline_is_what_the_lift_is_computed_from():
    """The widest point of the drawn outline, in any direction, is cam_radius there."""
    sg = geometry()
    pts = np.array(sg.cam_outline(0.5))
    for deg in (0.0, 5.0, 12.0, 25.0, 40.0, 53.0, 54.0, 70.0, 180.0, -30.0):
        u = np.array([math.sin(math.radians(deg)), math.cos(math.radians(deg))])
        assert (pts @ u).max() == pytest.approx(sg.cam_radius(deg), abs=0.01)
    # convex: a flat bar can touch every point of it
    edges = np.roll(pts, -1, axis=0) - pts
    turn = edges[:, 0] * np.roll(edges, -1, axis=0)[:, 1] - edges[:, 1] * np.roll(edges, -1, axis=0)[:, 0]
    assert (turn <= 1e-9).all() or (turn >= -1e-9).all()


def test_cam_slope_is_the_derivative_of_its_radius():
    sg = geometry()
    for deg in (-50.0, -30.0, -10.0, 0.0, 20.0, 45.0, 100.0):
        numeric = (sg.cam_radius(deg + 0.01) - sg.cam_radius(deg - 0.01)) / math.radians(0.02)
        assert sg.cam_slope(deg) == pytest.approx(numeric, abs=0.01)


def test_torque():
    sg = geometry()
    # without friction, springs give back what lifting them took
    work = sum(sg.torque(d / 10.0, 0.0) for d in range(3600)) * math.radians(0.1)
    assert work == pytest.approx(0.0, abs=1e-3)
    # nothing to hold, with a set open or with all shut
    assert sg.torque(60.0, 0.0) == 0.0 and sg.torque(0.0) == 0.0
    assert sg.peak_torque(0.0) < sg.peak_torque(0.12) < sg.peak_torque()
    assert geometry("tube.force=4.5").peak_torque() > 1.3 * sg.peak_torque()


def test_springs_follow_from_the_force_to_pinch_a_tube():
    sg = geometry()
    p = sg.p
    assert sg.spring_force() == pytest.approx(p.selector.lines * p.tube.force * p.spring.margin)
    assert sg.spring_force(sg.lift) == pytest.approx(sg.spring_force() + p.spring.per_bar * p.spring.rate * sg.lift)
    assert geometry("tube.force=4").installed < sg.installed


# ----------------------------------------------------------------------
# Checks notice what they are there for
# ----------------------------------------------------------------------
def test_notices_a_weak_motor_and_loose_cams():
    weak = verify.selector_mechanics(geometry("motor.torque=0.4"))
    assert not result(weak, "motor is strong enough")
    loose = verify.selector_mechanics(geometry("selector.shaft_fit=0.2"))
    assert not result(loose, "cams can be off by their play on the shaft")
    short = verify.selector_mechanics(geometry("spring.solid=12"))
    assert not result(short, "springs have travel left with a bar up")


def test_clearance_check_notices_a_bar_that_did_not_lift():
    sg = geometry()
    items = {p.name: p for p in A.selector(sg, 60.0, tubes=False, hardware=False)}
    stuck = dataclasses.replace(items["pinch_bar_1"], shape=Pos(0, 0, -sg.lift) * items["pinch_bar_1"].shape)
    assert checks.cross_interferences([items["cam_1"]], [stuck])
    assert not checks.cross_interferences([items["cam_1"]], [items["pinch_bar_1"]])
    assert not checks.cross_interferences([items["cam_2"]], [items["pinch_bar_2"]])


def test_zero_key_fits_at_every_position_and_nowhere_else():
    sg = geometry()
    for deg, fits in ((0.0, True), (60.0, True), (300.0, True), (10.0, False), (30.0, False)):
        items = {p.name: p for p in A.selector(sg, deg, tubes=False, hardware=False, key=True)}
        assert bool(checks.cross_interferences([items["zero_key"]], [items["coupler"]], 0.5)) != fits


def test_roofs_are_measured_one_by_one():
    plate = box(0, 60, 0, 30, 0, 10)
    for x in (10, 30, 50):  # three pockets open below... as seen once turned over
        plate -= box(x - 3, x + 3, 5, 25, -1, 4)
    assert verify.roof_spans(plate) == pytest.approx([6.0, 6.0, 6.0])
    assert checks.overhangs(plate).bridge_span > verify.BRIDGE  # the stock check takes them for one


@pytest.mark.parametrize(
    "override",
    ["selector.sets=6", "selector.free_deg=58", "selector.pitch=5", "tube.max_squeeze=0.1", "selector.wall=5", "encoder.gap=4", "motor.shaft_d=8"],
)
def test_unusable_parameters(override):
    with pytest.raises(ValueError):
        load(None, [override])


@pytest.mark.parametrize("overrides", [("spring.free=12",), ("selector.shaft_af=9",), ("tube.force=6",)])
def test_unusable_geometry(overrides):
    with pytest.raises(ValueError):
        geometry(*overrides)


# ----------------------------------------------------------------------
def test_plate_holds_every_copy():
    sg = geometry()
    m = meshes(sg)
    at = build.selector_plate(sg, m)
    assert len(at["pinch_bar"]) == len(at["cam"]) == 5 and len(at["selector_base"]) == 1
    boxes = []
    for n, places in at.items():
        v = m[n][0]
        for xy in places:
            lo, hi = v.min(axis=0)[:2] + xy, v.max(axis=0)[:2] + xy
            assert (lo > 0).all() and hi[0] < sg.p.printer.bed_x and hi[1] < sg.p.printer.bed_y
            boxes.append((lo, hi))
    for i, (a0, a1) in enumerate(boxes):
        for b0, b1 in boxes[i + 1 :]:
            assert (a1 < b0).any() or (b1 < a0).any()


def test_assembly_has_what_the_report_lists():
    sg = geometry()
    names = [p.name for p in A.selector(sg, 0.0)]
    count = lambda prefix: sum(n.startswith(prefix) for n in names)  # noqa: E731
    assert count("pinch_bar") == count("cam_") == 5 and count("tube_") == 30 and count("spring") == 10
    assert count("lid_screw") == count("lid_nut") == 2 * len(sg.lid_x)
    listed = dict(report.selector_shopping(sg))
    assert listed["Barbed tee for 1/16 in ID tube, to split each line"] == "24"
    assert any(k.startswith("M3 x 25") and v == "8" for k, v in listed.items())


def test_report(tmp_path):
    p = load()
    text = report.write(Geometry(p), [], tmp_path / "r.md", S.Geometry(p)).read_text()
    assert "## Pinch selector" in text and "| 5 | 300 degrees | set 5 |" in text
    assert "## Magazine" in text and "Later than the set nearest the animal" in text


def test_selector_adds_little_delay():
    p = load()
    live, dead = flow.selector_volume(p)
    assert 0.5 < live < 2.0 and 0.2 < dead < 1.0
    assert flow.fill_ms(p, live + dead, 1.0) < 10.0
    assert flow.fill_ms(p, 1.0, 2.0) == pytest.approx(2 * flow.fill_ms(p, 1.0, 1.0))


# ----------------------------------------------------------------------
# The magazine
# ----------------------------------------------------------------------
def test_magazine_places_every_cassette():
    lay = M.Layout(load())
    assert sorted((pl.set, pl.lines) for pl in lay.places) == [(s, n) for s in range(1, 6) for n in (5, 6)]
    assert lay.overlaps() == []
    assert {pl.face for pl in lay.places if pl.set == 5} == {"left"}
    # both cassettes of a set meet the carrier tube at the same place, on opposite sides
    for s in range(1, 6):
        (xa, sa), (xb, sb) = [pl.row for pl in lay.places if pl.set == s]
        assert abs(xa - xb) < lay.p.magazine.needle_pitch and sa == -sb
    assert len(set(lay.row_x.values())) == 5
    # sets on the left are further from the animal
    assert lay.carrier_ms(5) > lay.carrier_ms(1) > lay.carrier_ms(2)


def test_magazine_tubes_reach():
    lay = M.Layout(load())
    assert max(lay.tube_lengths().values()) <= lay.outlet_length < 400
    # 4 ms per cm, as design.md says
    assert lay.outlet_ms / (lay.outlet_length / 10.0) == pytest.approx(4.0, abs=0.2)
    assert lay.carrier_speed == pytest.approx(1053, abs=5)


def test_magazine_sizes():
    lay = M.Layout(load())
    w, d, h = lay.size(levers=False)
    assert (w, h) == pytest.approx((2 * M.WIDTH, 2 * (M.HEIGHT + 60.0)))
    assert lay.size()[0] == pytest.approx(w + M.LEVER)  # levers only on the end that is used
    small = M.Layout(load(None, ["selector.sets=3", "magazine.levels=1"]))
    assert len(small.places) == 6 and small.used_faces == {"front", "back", "left", "right"} and small.overlaps() == []
    with pytest.raises(ValueError, match="do not fit"):
        M.Layout(load(None, ["selector.sets=4", "magazine.levels=1"]))


def test_selectors_sit_on_the_top_rails():
    lay = M.Layout(load())
    for lines in (6, 5):
        at, sg = lay.selector_at(lines)
        assert sg.p.selector.lines == lines
        foot = at * Pos((sg.x0 + sg.x_end) / 2, (sg.yo + sg.foot_y) / 2, -sg.p.selector.floor)
        assert abs(foot.position.X) < 1e-6 and foot.position.Z == pytest.approx(lay.height)
        assert abs(foot.position.Y) == pytest.approx(M.CORE - M.RAIL / 2)
