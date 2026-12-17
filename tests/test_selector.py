import dataclasses
import math

import numpy as np
import pytest
from build123d import Pos
from cad_build import checks
from cad_build.geom import box, to_print

from dock import assembly as A
from dock import build, flow, pictures, report, verify
from dock import dims as D
from dock import rig as R
from dock import frame as F
from dock import magazine as M
from dock import selector as S
from dock import tops as T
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


@pytest.mark.parametrize("overrides", [("spring.free=12",), ("selector.shaft_af=9",), ("tube.force=7",)])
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
    # a tee for every tube but the last of each line, which is the end of the line's own tube
    assert count("branch_") == 30 and count("tee_") - count("tee_rack") == 24 and count("header") == 6
    listed = dict(report.selector_shopping(sg))
    assert next(v for k, v in listed.items() if k.startswith("Barbed tee")) == "24"
    assert any(k.startswith("M3 x 25") and v == "8" for k, v in listed.items())


def test_report(tmp_path):
    p = load()
    text = report.write(Geometry(p), [], tmp_path / "r.md", S.Geometry(p)).read_text()
    assert "## Pinch selector" in text and "| 5 | 300 degrees | set 5 |" in text
    assert "## Magazine" in text and "Later than the set nearest the animal" in text
    assert "5 x 600 mm" in text and "### Filter bar" in text and "`tee_rack`" in text
    assert "### Odor delay" in text and "  carrier_volume_ml_by_cassette_set: {1: " in text and "--cassette-set" in text
    assert "### On the downstairs rig" in text and "under the stage's ring" not in text and "mm under that edge" in text


def test_odor_delay_for_the_olfactometer_software():
    p = load()
    lay = M.Layout(p)
    d = report.odor_delay(p)
    total = report.odor_delay_s(d)
    # one carrier volume per set, least for the set nearest the fly, and each set's place shows
    volumes = d["carrier_volume_ml_by_cassette_set"]
    nearest = max(lay.row_x, key=lay.row_x.get)
    assert sorted(volumes) == sorted(lay.row_x) and min(volumes, key=volumes.get) == nearest
    for s in lay.row_x:
        assert (total[s] - total[nearest]) * 1000 == pytest.approx(lay.carrier_ms(s) - lay.carrier_ms(nearest), abs=0.5)
    # the sum is the time in an outlet tube, in the carrier tube and across the gap to the fly, and what comes before
    gap_ms = p.outlet.gap / lay.carrier_speed * 1000
    assert total[nearest] * 1000 == pytest.approx(d["fixed_s"] * 1000 + lay.outlet_ms + lay.carrier_ms(nearest) + gap_ms, abs=1.0)
    assert d["odor_line_flow_ml_per_min"] == p.restrictor.slot_flow and d["total_flow_ml_per_min"] == p.restrictor.total_flow
    assert 0 < d["fixed_s"] < 0.05
    # a longer tube to the fly adds the same to every set
    far = load(None, ["outlet.reach=300"])
    longer = report.odor_delay_s(report.odor_delay(far))
    more = M.Layout(far).outlet.length - lay.outlet.length  # a little under 100 mm, as the free stretch gets straighter
    assert 90 < more < 100 and {round(longer[s] - total[s], 3) for s in total} == {round(more / lay.carrier_speed, 3)}


def test_selector_adds_little_delay():
    p = load()
    live, dead = flow.selector_volume(p)
    assert 0.5 < live < 2.0 and 0.2 < dead < 1.0
    assert flow.fill_ms(p, live + dead, 1.0) < 10.0
    assert flow.fill_ms(p, 1.0, 2.0) == pytest.approx(2 * flow.fill_ms(p, 1.0, 1.0))


def test_tee_rack_has_a_hole_for_every_tube():
    sg = geometry()
    rack = S.tee_rack(sg)
    y = sg.rack_y - S.RACK_T / 2
    for i, z in enumerate(sg.rack_z):
        for x in sg.bay_x:
            assert not rack.is_inside((x + sg.tube_dx[i], y, z))
            assert rack.is_inside((x + sg.tube_dx[i], y, z + sg.p.tube.od / 2 + 1.0))
    # its arms meet the base's strip only at the ends, clear of the tubes
    assert sg.x0 + sg.p.selector.wall <= sg.bay_x[0] + sg.tube_dx[0] - sg.slot_w / 2
    assert geometry("selector.lines=5").rack_h < sg.rack_h
# ----------------------------------------------------------------------
# The magazine
# ----------------------------------------------------------------------
def frame_meshes(lay):
    return {n: checks.print_mesh(to_print(F.part(lay, n), F.PRINT_UP[n])) for n in F.part_names(lay)}


def magazine_results(*overrides):
    p = load(None, list(overrides))
    lay, tg = M.Layout(p), T.Geometry(p)
    tops = {n: checks.print_mesh(to_print(T.part(tg, n), T.PRINT_UP[n])) for n in T.PART_NAMES}
    return verify.run_magazine(Geometry(p), lay, frame_meshes(lay), tg, tops)


@pytest.mark.parametrize(
    "overrides",
    [
        (),
        ("selector.lines=5",),
        ("selector.sets=4", "magazine.levels=3", "magazine.room_h=1200"),
        ("selector.sets=2", "magazine.levels=1", "tops.rim_h=120", "tops.lean=3", "tops.tolerance=1", "tops.tongue=24"),
    ],
)
def test_all_magazine_checks_pass(overrides):
    assert [(name, detail) for name, ok, detail in magazine_results(*overrides) if not ok] == []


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
    # the sets on the right are nearer the animal than those on the left, and the tube starts clear of the end post
    assert min(lay.carrier_ms(s) for s in (1, 3)) > max(lay.carrier_ms(s) for s in (2, 4))
    assert lay.tube_x[0] == pytest.approx(-lay.col + 10.0 + lay.p.magazine.elbow)
    assert min(lay.row_x.values()) - M.CLAMP[0] / 2 > lay.tube_x[0] + lay.bed_end


def test_magazine_tubes_reach():
    lay = M.Layout(load())
    assert max(lay.tube_lengths().values()) <= lay.outlet_length < 400
    # 4 ms per cm, as design.md says
    assert lay.outlet_ms / (lay.outlet_length / 10.0) == pytest.approx(4.0, abs=0.2)
    assert lay.carrier_speed == pytest.approx(1053, abs=5)
    # the rows are in the order that keeps the longest tube shortest
    best = max(lay.tube_lengths().values())
    other = M.Layout(load())
    other.row_x = dict(zip(sorted(other.row_x), sorted(other.row_x.values())))
    for pl in other.places:
        pl.row = (other.row_x[pl.set] + pl.row[0] - lay.row_x[pl.set], pl.row[1])
    assert max(other.tube_lengths().values()) >= best
    # tubes from a selector on top are longest to the lower cassettes
    supply = lay.supply_lengths()
    assert supply[(1, 6)] > supply[(3, 6)] and max(supply.values()) <= lay.supply_length < 1100


def test_magazine_sizes():
    p = load()
    lay = M.Layout(p)
    w, d, h = lay.size(bars=False)
    assert d == pytest.approx(2 * (M.CORE + M.DEPTH)) and h == pytest.approx(lay.top + M.FLOOR + M.RAIL)
    assert lay.size()[1] > d and lay.top > 2 * (M.HEIGHT + p.magazine.head)
    assert lay.overall_height < p.magazine.room_h
    # one level holds two sets, and needs no post on the end
    small = M.Layout(load(None, ["selector.sets=2", "magazine.levels=1"]))
    assert len(small.places) == 4 and small.used_faces == {"front", "back"} and small.overlaps() == []
    assert len(small.posts()) == 4 and any(b.name == "cross_left" for b in small.bars())
    with pytest.raises(ValueError, match="do not fit"):
        M.Layout(load(None, ["selector.sets=3", "magazine.levels=1"]))
    # three levels hold five sets on the front and back alone
    tall = M.Layout(load(None, ["magazine.levels=3"]))
    assert tall.used_faces == {"front", "back"} and tall.outlet_length > lay.outlet_length
    assert result(magazine_results("magazine.room_h=700"), "magazine: fits the height of the rig") is False


def test_frame():
    lay = M.Layout(load())
    bars = lay.bars()
    assert len(bars) == 18 and lay.bar_overlaps() == [] and lay.joints() == 26
    assert sum(k for _, k in lay.cut_list()) == len(bars) and lay.cut_list()[0] == (600, 5)
    assert 8.0 < lay.mass() < 15.0
    # every post stands on a base bar and carries a top bar
    for x, y in lay.posts():
        assert any(b.name.startswith("base") and b.box[0] < x < b.box[1] and b.box[2] < y < b.box[3] for b in bars)
    # the bed's top is the table the needle clamps slide on, under the carrier tube's needles
    assert lay.spine_top + M.BED_T == pytest.approx(lay.tube_z - M.CLAMP_UNDER)
    assert len(F.fences(lay)) == 4 and len(F.part_names(lay)) == 9
    assert F.part_names(M.Layout(load(None, ["selector.sets=3"]))) == ("hanger", "cradle_1", "cradle_2", "cradle_3", "tube_bed", "locator", "outlet_guide")


def test_outlet_points_at_the_fly():
    p = load()
    lay = M.Layout(p)
    o, u = lay.outlet, p.outlet
    # the tube's end is the gap away from the fly, below it, and its last stretch points at it
    assert math.dist(o.tip, o.fly) == pytest.approx(u.gap)
    assert o.fly[1] + M.UP == pytest.approx(u.fly_h) and o.fly[0] == pytest.approx(lay.col + M.WIDTH / 2 + u.reach)
    for a, b in ((o.straight, o.mouth), (o.mouth, o.tip), (o.tip, o.fly)):
        assert math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) == pytest.approx(u.angle)
    assert math.dist(o.mouth, o.tip) == pytest.approx(u.nose)
    # the bend is an arc of the radius asked for, level where it starts
    centre = (o.bend[0], o.bend[1] + u.bend_r)
    assert math.dist(centre, o.straight) == pytest.approx(u.bend_r) and o.entry[1] == pytest.approx(o.bend[1])
    # it starts where the bed ends, and the delays count the whole tube
    assert o.leave == pytest.approx((lay.bed_x[1], lay.tube_z)) and o.span > 100
    assert lay.tube_length == pytest.approx(lay.tube_x[1] - lay.tube_x[0] + o.length)
    assert 200 < o.length < 260 and min(lay.carrier_ms(s) for s in lay.row_x) == pytest.approx((lay.bed_x[1] - max(lay.row_x.values()) + o.length) / lay.carrier_speed * 1000)
    # both rigs measured have about 11 in under the objective: the fly as drawn is below that, and within reach
    lo, hi = lay.outlet_range()
    assert lo < u.fly_h < 279 < hi
    # the fly is a working distance under the objective, which can still be lifted 5 to 10 mm off it or more
    assert u.objective_h == 279 and u.objective_h - u.working_distance - u.fly_h >= 10


def test_outlet_guide():
    lay = M.Layout(load())
    o = lay.outlet
    guide = F.outlet_guide(lay)
    box_ = guide.bounding_box()
    # it holds the tube from where it is level to a nose short of its end, and stays under the fly
    assert box_.min.X == pytest.approx(o.entry[0]) and o.mouth[0] < box_.max.X < o.tip[0]
    assert box_.max.Z == pytest.approx(F.guide_top(lay)) and box_.max.Z < o.fly[1] - 5.0
    # the tube goes through, with a little room
    tube = F.outlet_tube(lay)
    assert (guide & tube) is None or (guide & tube).volume < 1.0
    assert tube.volume == pytest.approx(math.pi / 4 * M.TUBE_OD**2 * o.length, rel=0.02)
    # the post's screw is under the tube, clear of it
    xp, zp = F.guide_post(lay)
    assert o.entry[0] < xp < o.bend[0] and zp + F.POST_HEAD_R < o.entry[1] - M.TUBE_OD / 2 - 2.0
    # printed on its side: about as tall as the tube is thick, with walls
    printed = to_print(guide, F.PRINT_UP["outlet_guide"])
    assert printed.bounding_box().size.Z == pytest.approx(F.GUIDE_Y[1] - F.GUIDE_Y[0]) and max(verify.roof_spans(printed)) < 8.0


@pytest.mark.parametrize(
    "overrides, check",
    [
        (("outlet.reach=80",), "outlet: the tube reaches the fly's height"),
        (("outlet.fly_h=200",), "outlet: the tube reaches the fly's height"),
        (("outlet.angle=30", "outlet.gap=8"), "outlet: the tube's end stays under the fly's foil"),
        (("outlet.angle=20", "outlet.nose=5", "outlet.gap=14"), "outlet: the guide stays under the fly's stage"),
        (("outlet.nose=15",), "outlet: the guide stays under the fly's stage"),
        (("outlet.ring_below=20",), "outlet: the guide stays under the fly's stage"),
        (("outlet.angle=30", "outlet.gap=12"), "outlet: the tube passes under the stage's ring"),
        (("outlet.ring_edge=20",), "outlet: the tube passes under the stage's ring"),
        (("outlet.fly_h=275",), "outlet: the objective can be lifted off the fly"),
        (("outlet.objective_h=262",), "outlet: the objective can be lifted off the fly"),
    ],
)
def test_outlet_checks_notice(overrides, check):
    lay = M.Layout(load(None, list(overrides)))
    assert result(verify.outlet(lay), check) is False


@pytest.mark.parametrize("overrides", [("outlet.fly_h=270",), ("outlet.fly_h=245",), ("outlet.angle=45",), ("outlet.angle=30", "outlet.gap=12", "outlet.nose=38", "outlet.ring_edge=45"), ("outlet.bend_r=80", "outlet.reach=260")])
def test_outlet_as_the_rig_asks(overrides):
    lay = M.Layout(load(None, list(overrides)))
    assert [(n, d) for n, ok, d in verify.outlet(lay) if not ok] == []
    guide = F.outlet_guide(lay)
    assert len(guide.solids()) == 1 and checks.solid_problems(guide) == []


def test_cradles_differ_only_by_their_number():
    lay = M.Layout(load())
    one, four = F.cradle(lay, 1), F.cradle(lay, 4)
    assert one.volume != pytest.approx(four.volume, abs=0.5)
    assert one.bounding_box().size.Z == pytest.approx(M.HANG_LEN + F.STOP + M.TAB)
    # what is between a cassette's post and the frame's
    assert F.Y_POST - F.Y0 == pytest.approx(M.STANDOFF)


def test_frame_plate_holds_every_copy():
    p = load()
    lay = M.Layout(p)
    m = frame_meshes(lay)
    at = build.frame_plate(Geometry(p), lay, m)
    assert len(at["hanger"]) == 10 and all(len(at[f"cradle_{n}"]) == 2 for n in range(1, 6)) and len(at["locator"]) == 2
    assert build.GUIDE not in at and F.count(lay, build.GUIDE) == 1


def test_selectors_sit_on_the_top_rails():
    lay = M.Layout(load())
    for lines in (6, 5):
        at, sg = lay.selector_at(lines)
        assert sg.p.selector.lines == lines
        foot = at * Pos((sg.x0 + sg.x_end) / 2, (sg.yo + sg.foot_y) / 2, -sg.p.selector.floor)
        assert abs(foot.position.X) < 1e-6 and foot.position.Z == pytest.approx(lay.top)
        assert abs(foot.position.Y) == pytest.approx(M.RAIL_Y)


# ----------------------------------------------------------------------
# The filter bar
# ----------------------------------------------------------------------
def test_filter_bar_springs():
    tg = T.Geometry(load())
    o = tg.p.tops
    # a leaf spring: force = E b t^3 / (4 L^3) x deflection
    assert T.E_PETG * tg.width * o.tongue_t**3 / (4 * o.tongue**3) * tg.bend == pytest.approx(o.force)
    assert tg.force == pytest.approx((o.force / 2, 1.5 * o.force))
    stiff = T.Geometry(load(None, ["tops.tongue_t=1.1"]))
    assert stiff.width > tg.width and stiff.strain < tg.strain
    # unloaded, a seat is below where a hub of nominal height holds it
    seat = tg.z_top - o.tongue_t - T.CEILING
    assert seat == pytest.approx(tg.z_rim + (1 - T.SQUEEZE) * o.oring_cs - tg.bend)
    assert len(T.Geometry(load(None, ["selector.lines=5"])).hub_x) == 5


def test_filter_bar_checks_notice_springs_bent_too_far():
    results = verify.filter_bar(T.Geometry(load(None, ["tops.tolerance=2.5"])))
    assert result(results, "filter bar: springs are not bent too far") is False
    assert result(verify.filter_bar(T.Geometry(load())), "filter bar: springs are not bent too far") is True


@pytest.mark.parametrize("overrides", [("tops.force=3.5",), ("tops.tongue=18", "tops.tongue_t=2.0"), ("tops.force=0.5", "tops.tongue=20")])
def test_unusable_filter_bar(overrides):
    with pytest.raises(ValueError):
        T.Geometry(load(None, list(overrides)))


def test_loaded_bar_only_moves_its_springs():
    tg = T.Geometry(load())
    free, loaded = T.filter_bar(tg), T.filter_bar(tg, loaded=True)
    assert loaded.bounding_box().max.Z == pytest.approx(free.bounding_box().max.Z + tg.bend)
    assert loaded.bounding_box().min.Z == pytest.approx(free.bounding_box().min.Z)


def test_stage_ring_sets_how_the_tube_gets_to_the_fly():
    """The fly hangs over a hole in the stage's ring: the tube and its guide have to pass under the ring's edge."""
    p = load()
    lay = M.Layout(p)
    tube, guide = lay.under_ring()
    assert 2 < guide < tube < 10
    # a steeper tube is lower where it passes the edge, and so is one that has further to the edge
    assert M.Layout(load(None, ["outlet.angle=45"])).under_ring()[0] > tube > M.Layout(load(None, ["outlet.angle=37"])).under_ring()[0]
    assert M.Layout(load(None, ["outlet.ring_edge=35"])).under_ring()[0] > tube
    # a thicker stage leaves less by as much
    assert M.Layout(load(None, ["outlet.ring_below=16"])).under_ring() == pytest.approx((tube - 2, guide - 2))
    # the scene shows the ring, with the fly over its hole and the foil above it
    scene = {pl.name: pl.shape for pl in A.rig(lay)}
    ring, foil = scene["stage_ring"].bounding_box(), scene["fly_holder"].bounding_box()
    xf, zf = lay.outlet.fly
    assert ring.max.Z == pytest.approx(zf - p.outlet.ring_below + p.rig.ring_t) and foil.min.Z == pytest.approx(zf)
    assert ring.size.X == pytest.approx(p.rig.ring_d, abs=0.1) and ring.min.X < xf - p.outlet.ring_edge < xf < ring.max.X
    for part in ("outlet_guide", "outlet_tube"):
        shape = F.outlet_guide(lay) if part == "outlet_guide" else F.outlet_tube(lay)
        assert checks.overlap_volume(shape, scene["stage_ring"]) < 1.0 and checks.overlap_volume(shape, scene["fly_holder"]) < 1.0, part


def test_rig_says_where_the_magazine_can_stand():
    p = load()
    lay = M.Layout(p)
    beside, before = R.free(lay)
    assert beside == pytest.approx(p.rig.head_x - p.rig.left_wall - 2 * p.rig.margin) and 150 < before < beside < 300
    long, wide = R.size(lay)
    x0, x1, y0, y1 = lay.footprint()
    # the docks' levers on top reach past the cassettes at both ends
    assert long == pytest.approx(x1 - x0) and long > lay.size()[0] + 50 and wide == pytest.approx(lay.size()[1]) and x0 == pytest.approx(-x1)
    found = {pl.name.split(",")[0]: pl for pl in R.placements(lay)}
    assert len(found) == 4 and not any(pl.fits for pl in found.values())  # as drawn, it fits nowhere beside the fly
    as_drawn = found["in line with the fly from the left"]
    assert as_drawn.box[1] == pytest.approx(-p.outlet.reach + x1 - (lay.col + M.WIDTH / 2)) and as_drawn.box[1] - as_drawn.box[0] == pytest.approx(long)
    assert as_drawn.problems == [f"{p.rig.left_wall + p.rig.margin - as_drawn.box[0]:.0f} mm past the left wall"]
    turned = found["turned"]
    assert turned.box[1] - turned.box[0] == pytest.approx(wide) and "under the microscope's head" in turned.problems[0]
    # a rig with the room for it takes it, and a head that is high enough is in nobody's way
    wider = M.Layout(load(None, ["rig.left_wall=-800"]))
    assert [pl.fits for pl in R.placements(wider)][:3] == [True, False, True]
    assert all("head" not in " ".join(pl.problems) for pl in R.placements(M.Layout(load(None, ["rig.head_z=900"]))))
    text = "\n".join(R.lines(lay))
    assert "### On the downstairs rig" in text and "| Turned, along the left wall | no: " in text and f"no wider than {beside:.0f} mm" in text
    img = R.plan(lay)
    assert img.size[0] > 1200 and img.size[1] > 900
    with pytest.raises(ValueError, match="measured from the fly"):
        load(None, ["rig.head_x=50"])


def test_dimension_lines():
    import cad_render as cr
    from build123d import Box, Pos

    body, arm = cr.mesh_of(Box(120, 60, 200), (0.9, 0.5, 0.2)), cr.mesh_of(Pos(110, 0, 20) * Box(100, 12, 12), (0.9, 0.5, 0.2))
    right, up, _ = D.basis((0, 1, 0))
    points = np.vstack([body.vertices, arm.vertices])
    lines, notes = D.dimension_lines([D.extent_of([body]), D.extent_of([arm], "x", "arm")], points, right, up)
    assert [ln["text"] for ln in lines] == ["x 120", "z 200", "arm x 100"] and notes == [("y 60", "(along the view)")]
    x, z, arm_x = lines
    assert x["normal"] == pytest.approx([0, -1]) and abs(z["normal"][0]) == pytest.approx(1)  # below, and beside
    assert x["out"] == pytest.approx(0) and z["out"] == pytest.approx(100) and (x["level"], arm_x["level"]) == (0, 1)
    plain = D.render([body, arm], [], (0, 1, 0), (400, 300))
    with_lines = D.render([body, arm], [D.extent_of([body, arm])], (0, 1, 0), (400, 300))
    orange = lambda img: (np.asarray(img).astype(int).max(axis=2) - np.asarray(img).astype(int).min(axis=2) > 60).sum()  # noqa: E731
    assert with_lines.size == (400, 300) and 0 < orange(with_lines) < orange(plain)  # drawn smaller, to make room
    # the pictures: everything, only what stays put (and the rest named), or nothing
    items = [A.Placed("bed", Box(100, 100, 2), "extrusion", ""), A.Placed("part", Pos(0, 0, 11) * Box(20, 30, 20), "lever", "")]
    seen = []
    real = D.render
    try:
        D.render = lambda meshes, extents, view, size: seen.append(extents) or real(meshes, extents, view, size)
        pictures.draw(items, size=(300, 240))
        pictures.draw(items, size=(300, 240), dims=pictures.not_named("bed"), rest=None)
        pictures.draw(items, size=(300, 240), dims=pictures.not_named("bed"), rest="with bed")
        pictures.draw(items, size=(300, 240), dims=False)
    finally:
        D.render = real
    assert [len(e) for e in seen] == [1, 1, 2, 0]
    assert seen[0][0].hi[0] - seen[0][0].lo[0] == pytest.approx(100) and seen[1][0].hi[0] - seen[1][0].lo[0] == pytest.approx(20)
    assert (seen[2][1].label, seen[2][1].axes) == ("with bed", "xyz")
