import pytest
from cad_build import checks

from dock import septum as P

# a needle goes through its septum, and the outlet needles of design 3 through the carrier tube's wall
MEANT = (("inlet_needles", "septa"), ("outlet_needles", "septa"), ("outlet_needles", "carrier_tube"))


def named(items):
    return {p.name: p.shape for p in items}


def test_sketch_has_room_where_it_is_tight():
    assert all(v > 0.3 for v in P.clearances().values()), P.clearances()


@pytest.mark.parametrize("design", [1, 2, 3])
def test_nothing_collides_with_the_needles_in(design):
    items = P.items(design)
    assert checks.interferences(items, 1.0, MEANT) == []
    it = named(items)
    for needles in ("inlet_needles", "outlet_needles"):
        assert checks.overlap_volume(it[needles], it["septa"]) > 1.0  # through every septum
    if design == 3:
        assert checks.overlap_volume(it["outlet_needles"], it["carrier_tube"]) > 1.0  # and into the carrier tube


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
    caps = it["caps"].bounding_box().max.Z
    assert it["hold_down"].bounding_box().min.Z - caps > P.HOLDER_DEPTH
    assert it["needle_bar"].bounding_box().max.Z < it["post"].bounding_box().max.Z


def test_unknown_design():
    with pytest.raises(ValueError, match="1, 2 or 3"):
        P.items(4)
