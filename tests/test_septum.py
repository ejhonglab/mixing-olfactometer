import numpy as np
import pytest
from cad_build import checks
from cad_build.geom import box
from cad_render import mesh_of

from dock import septum as P
from dock import septum_pictures as D
from dock import septum_stage as G

# a needle goes through its septum
MEANT = (("inlet_needles", "septa"), ("outlet_needles", "septa"))


def named(items):
    return {p.name: p.shape for p in items}


def test_sketches_have_room_where_they_are_tight():
    assert all(v > 0.3 for v in P.clearances().values()), P.clearances()
    assert all(v > 0.3 for v in G.clearances().values()), G.clearances()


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
    with pytest.raises(ValueError, match="only 2 and 3"):
        G.items(1)
    with pytest.raises(ValueError, match="row 4"):
        G.items(2, at=G.ROWS)


# ----------------------------------------------------------------------
# The stage
# ----------------------------------------------------------------------
def stage_meant():
    rows = [(n, f"septa_{r}") for r in range(G.ROWS) for n in ("inlet_needles", "outlet_needles")]
    # a motor's shaft is in its coupler, or in the end of its leadscrew
    return rows + [("lift_motor", "lift_screw"), ("row_motor", "rods")]


@pytest.mark.parametrize("design,at", [(2, 0), (2, 1), (2, 2), (2, 3), (3, 1)])
def test_stage_collides_nowhere(design, at):
    for up in (True, False):
        items = G.items(design, at, up)
        assert checks.interferences(items, 1.0, stage_meant()) == [], (at, up)
        it = named(items)
        through = [checks.overlap_volume(it[n], it[f"septa_{r}"]) for n in ("inlet_needles", "outlet_needles") for r in range(G.ROWS)]
        if up:  # every needle is in the row under it, and in no other
            assert sorted(i for i, v in enumerate(through) if v > 1.0) == [at, G.ROWS + at]
        else:  # and free of the lid, so that the tray may move
            assert max(through) == 0.0
            assert min(it[n].bounding_box().min.Z for n in ("inlet_needles", "outlet_needles")) > it["lid"].bounding_box().max.Z


def test_only_the_tray_and_platform_move():
    a, b = named(G.items(2, 1, True)), named(G.items(2, 3, False))
    still = [n for n in a if a[n].bounding_box().min.Z == pytest.approx(b[n].bounding_box().min.Z) and a[n].bounding_box().min.Y == pytest.approx(b[n].bounding_box().min.Y)]
    # the head, its tubes and the carrier tube are among what stays put
    assert {"needle_bar", "inlet_needles", "outlet_needles", "inlet_tubes", "outlet_tubes", "carrier_tube", "clamp", "frame", "base", "lift_motor"} <= set(still)
    assert not {"tray", "lid", "platform", "rods", "row_motor", "vials_0", "vials_2"} & set(still)
    # the platform's stepper lifts the other one, but not the other way round
    assert a["row_motor"].bounding_box().min.Z - b["row_motor"].bounding_box().min.Z == pytest.approx(G.DROP)
    assert a["row_motor"].bounding_box().min.Y == pytest.approx(b["row_motor"].bounding_box().min.Y)


def test_change_of_sets_goes_by_the_wash_row():
    steps = G.steps(1, 2)
    assert [(s.at, s.up) for s in steps] == [(1, True), (1, False), (0, False), (0, True), (2, False), (2, True)]
    # the tray only moves along its rods while it is down
    assert all(not a.up or not b.up or a.at == b.at for a, b in zip(steps, steps[1:]))
    assert named(G.items(2, 0, True))["caps_0"].bounding_box().min.Y == pytest.approx(named(P.items(2))["caps"].bounding_box().min.Y)


# ----------------------------------------------------------------------
# The pictures
# ----------------------------------------------------------------------
def test_callouts_point_at_the_model():
    block = [mesh_of(box(0, 100, 0, 40, 0, 60))]
    shot = D.Shot([block], size=(500, 400), top=60, side=110)
    assert len(shot.anchor.triangles) == 0
    assert shot.px((50, 20, 30)) == pytest.approx((250, 60 + 170))
    marks = [("one", (0, 0, 60), "air"), ("two\nlines", (0, 0, 55), "odor"), ("three", (100, 40, 0), "ink")]
    img = np.asarray(shot.draw(block, "Title", "What is done", marks))
    assert img.shape == (400, 500, 3)
    for colour in D.INK.values():  # each text and its line are there, in its colour
        assert (img == np.array(colour)).all(axis=2).sum() > 50
    corners = [shot.px(p) for p in ((0, 0, 0), (100, 40, 60), (0, 40, 60), (100, 0, 0))]
    assert all(110 <= x <= 390 and 60 <= y <= 400 for x, y in corners)  # the drawing leaves the margins free


def near(shape, point, margin: float = 4.0) -> bool:
    b = shape.bounding_box()
    return all(lo - margin <= v <= hi + margin for v, lo, hi in zip(point, (b.min.X, b.min.Y, b.min.Z), (b.max.X, b.max.Y, b.max.Z)))


def test_every_callout_is_near_something_drawn():
    for design in (1, 2, 3):
        for s in P.steps(design):
            items = P.items(design, lift=s.lift, plate_lift=s.plate_lift, outlets=s.outlets)
            for text, point, _ in P.callouts(design, s):
                assert any(near(p.shape, point) for p in items), (design, s.text, text)
    for design, s in [(2, s) for s in G.steps()] + [(3, G.steps()[0])]:
        items = G.items(design, s.at, s.up)
        for text, point, _ in G.callouts(design, s):
            assert any(near(p.shape, point) for p in items), (design, s.text, text)
