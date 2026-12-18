import numpy as np
import pytest
from cad_build import checks
from cad_build.geom import box
from cad_render import mesh_of
from PIL import Image

from dock import build
from dock import septum as P
from dock import septum_pictures as D
from dock import septum_stage as G
from dock.params import load

# a needle goes through its septum
MEANT = (("inlet_needles", "septa"), ("outlet_needles", "septa"))


def named(items):
    return {p.name: p.shape for p in items}


def test_sketches_have_room_where_they_are_tight():
    assert all(v > 0.3 for v in P.clearances().values()), P.clearances()


@pytest.mark.parametrize("design", [1, 2, 3])
def test_nothing_collides_at_any_step_by_hand(design):
    steps = P.steps(design)
    assert len(steps) == (4 if design == 1 else 3)
    for s in steps:
        items = P.items(design, lift=s.lift, plate_lift=s.plate_lift, outlets=s.outlets)
        assert checks.interferences(items, 1.0, MEANT) == [], s.text
    it = named(items)  # the last step: connected
    for needles in ("inlet_needles", "outlet_needles"):
        assert checks.overlap_volume(it[needles], it["septa"]) > 1.0  # through every septum


def test_bar_of_design_1_passes_the_outlet_needles():
    # they are in the vials, in front of its own, while it comes down
    for lift in np.linspace(0.0, P.STROKE, 7):
        assert checks.interferences(P.items(1, lift=float(lift)), 1.0, MEANT) == [], lift


@pytest.mark.parametrize("design", [1, 2, 3])
def test_outlets_reach_the_carrier_tube(design):
    it = named(P.items(design))
    tube = it["carrier_tube"].bounding_box()
    ends = it["outlet_needles" if design == 3 else "clamp_needles"].bounding_box()
    if design == 3:  # from below, into the bore
        assert tube.min.Z < ends.max.Z < tube.max.Z - P.M.TUBE_OD / 2
    else:  # from the side
        assert tube.min.Y + P.M.TUBE_OD / 2 < ends.min.Y < tube.max.Y


@pytest.mark.parametrize("design", [1, 2, 3])
def test_lifted_bar_takes_its_needles_out(design):
    it = named(P.items(design, lift=P.STROKE))
    plate_top = it["hold_down"].bounding_box().min.Z + P.PLATE_T
    assert it["inlet_needles"].bounding_box().min.Z > plate_top
    # the outlet needles of design 1 are put in by hand, and stay
    out = checks.overlap_volume(it["outlet_needles"], it["septa"])
    assert (out > 1.0) if design == 1 else (out == 0.0 and it["outlet_needles"].bounding_box().min.Z > plate_top)


def test_lifted_plate_lets_a_vial_out():
    it = named(P.items(2, lift=P.STROKE, plate_lift=P.PLATE_LIFT))
    assert it["hold_down"].bounding_box().min.Z - it["caps"].bounding_box().max.Z > P.HOLDER_DEPTH
    assert it["needle_bar"].bounding_box().max.Z < it["post"].bounding_box().max.Z


def test_unknown_design():
    with pytest.raises(ValueError, match="1, 2 or 3"):
        P.items(4)
    with pytest.raises(ValueError, match="group 3"):
        G.items(stage(sets=2), at=3)
    with pytest.raises(ValueError, match="stage.rows"):
        stage(rows=4)


# ----------------------------------------------------------------------
# The stage
# ----------------------------------------------------------------------
def stage(**changes):
    return G.Geometry(load(None, [f"stage.{k}={v}" for k, v in changes.items()]))


def stage_meant(st):
    """A needle goes through the septum or the wash strip under it; a leadscrew's end is in its coupler; a tube is pushed over its needle."""
    under = [f"septa_{g}_{j}" for g in range(1, st.groups) for j in range(st.rows)] + [f"wash_strip_{j}" for j in range(st.rows)]
    pairs = [(f"{n}_{j}", u) for j in range(st.rows) for n in ("inlet_needles", "outlet_needles") for u in under]
    return pairs + [("row_screw", "row_coupler"), ("lift_screw", "lift_coupler"), ("clamp_needles", "outlet_tubes")]


def failed(st):
    return [(name, detail) for name, ok, detail in G.checks(st) if not ok]


@pytest.mark.parametrize("rows,sets", [(2, 5), (1, 1), (1, 6), (2, 2), (3, 3)])
def test_stage_passes_its_checks(rows, sets):
    st = stage(rows=rows, sets=sets)
    assert failed(st) == []
    assert all(v > 0.3 for v in G.clearances(st).values()), G.clearances(st)
    assert st.length + st.travel <= st.rail_len < st.length + st.travel + 50


def test_params_file_is_the_default_stage():
    assert load(build.ROOT / "params.toml").stage == load(None).stage


def test_stage_that_does_not_fit_says_what_would():
    name, detail = failed(stage(rows=3, sets=5))[0]
    assert name == "stage: fits its room"
    assert "too long by" in detail and "3 rows with up to 3 sets" in detail and "2 rows with up to 5 sets" in detail and "at most 3 sets" in detail
    # a room that is too narrow for any
    name, detail = failed(stage(room_x=200))[0]
    assert "too wide by" in detail and "No number of rows and sets fits" in detail
    # one that only takes a single row
    name, detail = failed(stage(rows=2, sets=5, room_y=300))[0]
    assert "What fits: 1 row with up to 2 sets (2 rows of six do not fit with any number of sets)" in detail
    assert G.options(load(None)) == {1: 6, 2: 5, 3: 3}


def test_stage_size_follows_rows_and_sets():
    w, d, h = stage(rows=2, sets=5).size()
    for rows, sets in ((1, 5), (2, 4)):
        w2, d2, h2 = stage(rows=rows, sets=sets).size()
        assert (w2, h2) == (w, h) and d2 < d
    # each further set adds a group to the tray and one to its travel
    assert stage(rows=2, sets=5).half - stage(rows=2, sets=4).half == pytest.approx(60.0)


def test_weak_lift_and_short_posts_are_noticed():
    assert [n for n, _ in failed(stage(rows=3, sets=3, lift_gear=1.0, needle_force=10))] == ["stage: the lift is strong enough"]
    assert [n for n, _ in failed(stage(post_len=275.0))] == ["stage: nothing is in the way of what moves", "stage: the posts are long enough"]
    assert [n for n, _ in failed(stage(laser_x=300, laser_y=200))] == ["stage: the plates fit the laser's bed"]


@pytest.mark.parametrize("rows", [1, 2, 3])
def test_stage_collides_nowhere(rows):
    st = stage(rows=rows, sets=2)
    for at, down in ((1, True), (0, True), (2, False)):
        items = G.items(st, at, down)
        assert checks.interferences(items, 1.0, stage_meant(st)) == [], (at, down)


@pytest.mark.parametrize("rows", [1, 3])
def test_head_reaches_the_group_under_it_and_no_other(rows):
    st = stage(rows=rows, sets=2)
    for at in range(st.groups):
        it = named(G.items(st, at, True))
        under = [f"wash_strip_{j}" for j in range(rows)] if at == 0 else [f"septa_{at}_{j}" for j in range(rows)]
        for j in range(rows):
            for needles in (f"inlet_needles_{j}", f"outlet_needles_{j}"):
                hit = [n for n in it if n.startswith(("septa_", "wash_strip_")) and checks.overlap_volume(it[needles], it[n]) > 0.5]
                assert hit == [under[j]], (at, needles)
    it = named(G.items(st, 1, False))  # lifted: clear of the lid, so that the tray may move
    assert min(it[n].bounding_box().min.Z for n in it if "needles_" in n and not n.startswith("clamp")) > it["lid"].bounding_box().max.Z + 1.0


def test_only_the_head_and_the_tray_move():
    st = stage(rows=2, sets=2)
    a, b = named(G.items(st, 1, True)), named(G.items(st, 2, False))
    box = lambda s: s.bounding_box()  # noqa: E731
    moved_y = {n for n in a if abs(box(a[n]).min.Y - box(b[n]).min.Y) > 0.01}
    moved_z = {n for n in a if abs(box(a[n]).min.Z - box(b[n]).min.Z) > 0.01}
    # the tray and what is on it only move along the rails, by one group
    assert {"tray_floor", "tray_holes", "lid", "blocks", "row_nut", "magnets", "wash_block_0", "vials_1_0"} <= moved_y and not moved_y & moved_z - {"outlet_tubes"}
    assert box(a["lid"]).min.Y - box(b["lid"]).min.Y == pytest.approx(st.group)
    # the head only moves up and down, by the lift
    assert {"head_plate", "spines", "bridge", "lift_nut", "lift_nut_screws", "bushing_blocks", "needle_bar_0", "inlet_needles_1", "outlet_needles_0", "inlet_tubes_0"} <= moved_z
    assert box(b["head_plate"]).min.Z - box(a["head_plate"]).min.Z == pytest.approx(st.drop)
    # the carrier tube, its clamps, both motors and both leadscrews stay where they are
    still = set(a) - moved_y - moved_z
    assert {"carrier_tube", "clamps", "clamp_needles", "posts", "beam", "rails", "row_motor", "lift_motor", "row_screw", "lift_screw", "lift_bearings", "lift_collars", "rollers"} <= still
    # and so do all six sensors, while the magnets ride on the tray
    assert {"row_sensors", "row_sensor_holder", "home_switch", "home_switch_post", "head_switches", "head_switch_clamps"} <= still and "magnets" in moved_y


def test_switches_are_pressed_where_they_should_be():
    st = stage(rows=2, sets=2)
    box = lambda s: s.bounding_box()  # noqa: E731
    gap = G.SWITCH[1] + 1.7  # from a switch's far side to the tip of its lever, which is what gets pressed
    # tray home: the lever is at the back edge of the tray's floor with the wash rows under the head, and clear of it otherwise
    home = named(G.items(st, 0, False))
    assert box(home["home_switch"]).min.Y == pytest.approx(box(home["tray_floor"]).max.Y)
    assert box(home["home_switch"]).min.Z < st.zc + st.t / 2 < box(home["home_switch"]).max.Z
    away = named(G.items(st, 1, False))
    assert box(away["home_switch"]).min.Y - box(away["tray_floor"]).max.Y == pytest.approx(st.group)
    # head up: the upper switch's lever is on the block's top; head down: the lower one's is under the plate
    up, down = named(G.items(st, 1, False)), named(G.items(st, 1, True))
    sw = box(up["head_switches"])
    assert sw.max.Z - gap == pytest.approx(box(up["bushing_blocks"]).max.Z) and sw.min.Z + gap < box(up["head_plate"]).min.Z - 20
    assert sw.min.Z + gap == pytest.approx(box(down["head_plate"]).min.Z) and sw.max.Z - gap > box(down["bushing_blocks"]).max.Z + 20
    # the Hall switches are 1.2 mm under the magnets, and a magnet is over the middle one for group 2 (number 2 is its bit)
    it = named(G.items(st, 1, True))
    assert box(it["magnets"]).min.Z - box(it["row_sensors"]).max.Z == pytest.approx(1.2)
    assert any(abs(m.center().X - G.SENSOR_X[1]) < 0.01 and abs(m.center().Y - G.SENSOR_Y) < 0.01 for m in it["magnets"].solids())


def test_lift_has_two_bearings_with_a_collar_outside_each_and_a_screwed_nut():
    st = stage()
    it = named(G.items(st, 1, True))
    box = lambda s: s.bounding_box()  # noqa: E731
    bearings, collars = sorted(it["lift_bearings"].solids(), key=lambda s: s.center().Z), sorted(it["lift_collars"].solids(), key=lambda s: s.center().Z)
    assert len(bearings) == 2 and len(collars) == 2
    assert box(bearings[0]).max.Z == pytest.approx(st.post) and box(bearings[1]).min.Z == pytest.approx(st.post + G.BED)  # under the beam, and on it
    assert box(collars[0]).max.Z == pytest.approx(box(bearings[0]).min.Z) and box(collars[1]).min.Z == pytest.approx(box(bearings[1]).max.Z)
    assert box(it["lift_coupler"]).min.Z > box(collars[1]).max.Z and box(it["lift_screw"]).max.Z > box(it["lift_coupler"]).min.Z
    # four screws through each nut's flange into the printed part behind it
    for screws, nut, part in (("lift_nut_screws", "lift_nut", "bridge"), ("row_nut_screws", "row_nut", "row_nut_bracket")):
        assert len(it[screws].solids()) == 4
        assert checks.overlap_volume(it[screws], it[nut]) < 0.5 and checks.overlap_volume(it[screws], it[part]) < 0.5
    assert box(it["lift_nut_screws"]).min.Z < box(it["bridge"]).max.Z - 5 and box(it["lift_nut_screws"]).max.Z > box(it["lift_nut"]).max.Z
    # lifted, the nut's screws stay under the lower collar
    up = named(G.items(st, 1, False))
    assert box(up["lift_nut_screws"]).max.Z < box(collars[0]).min.Z - 4


def test_every_group_of_rows_has_its_own_number():
    st = stage(rows=2, sets=6)
    plate = G.carriage_plate(st)
    magnets = {(round(x, 3), round(y, 3)) for x, y, d in plate.holes if d == G.MAGNET_D}
    assert len(magnets) == len(st.magnets())
    seen = []
    for g in range(st.groups):  # with group g under the head, which switches have a magnet over them
        cy = st.carriage_y(g)
        seen.append(sum(1 << k for k, x in enumerate(G.SENSOR_X) if (round(x, 3), round(G.SENSOR_Y - cy, 3)) in magnets))
    assert seen == [st.code(g) for g in range(st.groups)] == [1, 2, 3, 4, 5, 6, 7]
    # between groups no magnet is over a switch
    cy = (st.carriage_y(0) + st.carriage_y(1)) / 2
    assert not any((round(x, 3), round(G.SENSOR_Y - cy, 3)) in magnets for x in G.SENSOR_X)


@pytest.mark.parametrize("rows,sets", [(1, 1), (2, 5), (3, 3)])
def test_plates_for_the_laser(rows, sets, tmp_path):
    import xml.etree.ElementTree as ET

    st = stage(rows=rows, sets=sets)
    flats = {f.name: f for f in G.flats(st)}
    assert set(flats) == {"stage_tray_floor", "stage_tray_holes", "stage_lid", "stage_head_plate", "stage_wash_clamp"}
    n = rows * 6
    assert sum(d == G.VIAL_HOLE for _, _, d in flats["stage_tray_holes"].holes) == n * sets and len(flats["stage_tray_holes"].slots) == rows
    assert sum(d == G.NEEDLE_HOLE for _, _, d in flats["stage_lid"].holes) == 2 * n * (sets + 1)
    for f in flats.values():
        assert f.problems() == []
        root = ET.parse(f.write(tmp_path)).getroot()
        ns = "{http://www.w3.org/2000/svg}"
        assert root.get("width") == f"{f.size[0]:.3f}mm" and root.get("viewBox") == f"0 0 {f.size[0]:.3f} {f.size[1]:.3f}"
        assert len(root.findall(f"{ns}circle")) == len(f.holes) and len(root.findall(f"{ns}rect")) == 1 + len(f.slots)
        for c in root.findall(f"{ns}circle"):  # every hole is inside the plate
            assert 0 < float(c.get("cx")) < f.size[0] and 0 < float(c.get("cy")) < f.size[1]
        area = f.size[0] * f.size[1] - sum(3.141592653589793 * d * d / 4 for _, _, d in f.holes) - sum((b - a) * (e - c) for a, b, c, e in f.slots)
        assert f.solid().volume == pytest.approx(area * f.t, rel=1e-3)
    # a needle's hole in the lid is over its vial, and over a hole in the head's plate when that group is under the head
    lid, head = flats["stage_lid"], flats["stage_head_plate"]
    cy = st.carriage_y(1)
    over = {(round(x, 2), round(y + cy, 2)) for x, y, d in lid.holes if d == G.NEEDLE_HOLE}
    assert {(round(x, 2), round(y, 2)) for x, y, d in head.holes if d in (2 * P.HUB_R, 2 * P.IN_TUBE_R + 1.6)} <= over


def test_flat_notices_holes_that_are_too_close():
    from cad_build.flat import Flat

    f = Flat("x", 0, 50, 0, 30, 3.0, holes=[(10, 10, 6), (16.5, 10, 6), (49, 15, 3)], slots=[(20, 30, 5, 12)])
    text = " ".join(f.problems())
    assert "hole of 6 at (10.0, 10.0) and hole of 6 at (16.5, 10.0)" in text and "hole of 3 at (49.0, 15.0) is within" in text and "opening" in text
    assert Flat("y", 0, 50, 0, 30, 3.0, holes=[(10, 10, 6), (20, 10, 6)]).problems() == []


def test_change_of_sets_goes_by_the_wash_rows():
    st = stage(rows=2, sets=3)
    steps = G.steps(st, 1, 2)
    assert [(s.at, s.down) for s in steps] == [(1, True), (1, False), (0, False), (0, True), (0, False), (2, False), (2, True)]
    # the tray only moves while the head is up
    assert all(a.at == b.at or (not a.down and not b.down) for a, b in zip(steps, steps[1:]))
    assert G.steps(stage(sets=1))[-1].at == 1  # with one set, back to it


# ----------------------------------------------------------------------
# The pictures
# ----------------------------------------------------------------------
def test_step_pictures_have_their_title_and_callouts():
    block = [mesh_of(box(0, 100, 0, 40, 0, 60))]
    frame = D.shot([block], size=(500, 400), side=110)
    assert frame.px((50, 20, 30)) == pytest.approx((250, D.TOP + (400 - D.TOP) / 2))
    notes = [("one", (0, 0, 60), "air"), ("two\nlines", (0, 0, 55), "odor"), ("three", (100, 40, 0), "ink")]
    img = np.asarray(frame.draw(block, "Title", "What is done", D.marks(notes)))
    assert img.shape == (400, 500, 3)
    for colour in D.INK.values():  # each text and its line are there, in its colour
        assert (img == np.array(colour)).all(axis=2).sum() > 50
    assert D.sheet([Image.fromarray(img)] * 3).size == (1000, 800)
    # every colour that the sketches' callouts name is one the pictures have
    used = {c for d in (1, 2, 3) for s in P.steps(d) for _, _, c in P.callouts(d, s)} | {c for _, _, c in G.callouts(stage(), G.steps(stage())[0])}
    assert used <= set(D.INK)


def test_plates_picture_shows_every_plate():
    st = stage(rows=1, sets=1)
    img = D.plates(st.p, px=1.0)
    assert img.width == pytest.approx(sum(f.size[0] for f in G.flats(st)) + 30 * 6, abs=1) and img.height > max(f.size[1] for f in G.flats(st))
    assert (np.asarray(img) == np.array((220, 30, 30))).all(axis=2).sum() > 1000  # the cut lines


def near(shape, point, margin: float = 4.0) -> bool:
    b = shape.bounding_box()
    return all(lo - margin <= v <= hi + margin for v, lo, hi in zip(point, (b.min.X, b.min.Y, b.min.Z), (b.max.X, b.max.Y, b.max.Z)))


def test_every_callout_is_near_something_drawn():
    for design in (1, 2, 3):
        for s in P.steps(design):
            items = P.items(design, lift=s.lift, plate_lift=s.plate_lift, outlets=s.outlets)
            for text, point, _ in P.callouts(design, s):
                assert any(near(p.shape, point) for p in items), (design, s.text, text)
    st = stage(rows=2, sets=2)
    for s in G.steps(st):
        items = G.items(st, s.at, s.down)
        for text, point, _ in G.callouts(st, s):
            assert any(near(p.shape, point) for p in items), (s.text, text)
