import dataclasses
import math

import numpy as np
import pytest
from cad_build import checks
from cad_build.geom import to_print

from dock import assembly as A
from dock import build, flow, parts, report, verify
from dock.params import Geometry, load


def geometry(*overrides):
    return Geometry(load(None, list(overrides)))


def meshes(g):
    return {n: checks.print_mesh(to_print(parts.part(g, n), parts.PRINT_UP[n])) for n in parts.PART_NAMES}


def failures(g):
    return [(name, detail) for name, ok, detail in verify.run(g, meshes(g)) if not ok]


def solid(items):
    return [p for p in items if not p.name.startswith("oring")]


def test_params_file_loads():
    load(build.ROOT / "params.toml")  # known names, values in range


@pytest.mark.parametrize(
    "overrides",
    [
        (),
        ("restrictor.at=dock", "restrictor.part=M-4", "restrictor.slot_flow=80"),
        ("lever.handle_radius=80", "lever.handle_open_deg=160", "lever.hook_w=10"),
        ("block.ports=8", "block.length=127", "block.mount_x=57.15"),
        ("seal.oring_modulus=5.5", "lever.hook_w=14", "lever.travel_deg=110"),
    ],
)
def test_all_checks_pass(overrides):
    assert failures(geometry(*overrides)) == []


def test_clearance_check_notices_a_jammed_lever():
    g = geometry()
    fixed = A.carrier_half(g)
    # turned shut without the rig half coming down: the slot runs into the pins
    stuck = checks.cross_interferences(solid(A.rig_half(g, g.shut_deg, 1.6)), fixed)
    assert {(a, b) for a, b, _ in stuck} >= {("lever_arm_left", "pin_left"), ("lever_arm_right", "pin_right")}
    # and shut, it cannot be lifted off
    held = checks.cross_interferences(solid(A.rig_half(g, g.shut_deg, 8.0)), fixed)
    assert ("lever_arm_left", "pin_left") in {(a, b) for a, b, _ in held}


def test_only_goes_on_one_way_round():
    from build123d import Rot

    g = geometry()
    turned = [dataclasses.replace(p, shape=Rot(0, 0, 180) * p.shape) for p in A.rig_half(g, 0.0) if p.name == "rig_frame"]
    assert checks.cross_interferences(turned, [p for p in A.carrier_half(g) if p.name == "carrier_frame"])


def test_lever_path():
    g = geometry()
    assert g.cam_r(g.shut_deg) == pytest.approx(g.D)
    lifts = [g.rig_lift(a) for a in np.linspace(0, g.shut_deg, 8)]
    assert lifts == sorted(lifts, reverse=True) and lifts[0] == pytest.approx(g.p.lever.lift) and lifts[-1] == pytest.approx(0)


def test_plate_fits_and_parts_do_not_touch():
    g = geometry()
    m = meshes(g)
    at = build.plate(g, m)
    boxes = []
    for n, (v, _) in m.items():
        lo, hi = v.min(axis=0)[:2] + at[n], v.max(axis=0)[:2] + at[n]
        assert (lo > 0).all() and hi[0] < g.p.printer.bed_x and hi[1] < g.p.printer.bed_y
        boxes.append((lo, hi))
    for i, (a0, a1) in enumerate(boxes):
        for b0, b1 in boxes[i + 1 :]:
            assert (a1 < b0).any() or (b1 < a0).any()
    with pytest.raises(ValueError, match="bed depth"):
        build.plate(geometry("printer.bed_y=120"), m)


@pytest.mark.parametrize("override", ["seal.plate_t=1.9", "restrictor.part=M-7", "restrictor.at=vial", "block.pitch=8", "lever.lift=0.5"])
def test_unusable_parameters(override):
    with pytest.raises(ValueError):
        load(None, [override])


# ----------------------------------------------------------------------
def test_flow_follows_the_catalogue():
    for part, scfh in flow.TABLE.items():
        for psi, q in zip(flow.PSIG, scfh):
            assert flow.flow_at(part, psi) == pytest.approx(q * flow.SCFH)
            assert flow.psi_for(part, q * flow.SCFH) == pytest.approx(psi, rel=1e-6)
    assert flow.psi_for("M-4", 80) == pytest.approx(4.5, abs=0.1)


def test_split():
    same = flow.split_errors(load(None, ["restrictor.matched=0"]), 1.0, 0.0, runs=5)
    assert np.abs(same).max() < 1e-6

    p = load()
    with_, without = flow.split_errors(p, 1.0, 0.5), flow.split_errors(p, 1.0, 0.5, restrictors=False)
    assert with_.mean() == pytest.approx(0, abs=1e-6)
    assert with_.std() < 0.2 * without.std()


def test_pressure_window():
    low, high = flow.psi_window(load(), 0.05)
    assert low < flow.psi_for("M-5", 200) < high
    assert high - low == pytest.approx(1.7, abs=0.2)


def test_normally_open_valve_has_no_orifice():
    items = {p.name: p for p in A.valve_manifold(geometry(), tubes=False)}
    assert sum(p.color == "orifice" for p in items.values()) == 11
    assert sum(p.color == "unused" for p in items.values()) == 1
    assert {"outlet_plug", "regulator", "sensor"} <= set(items)


def test_notices_too_little_carrier():
    assert [ok for _, ok, _ in verify.restrictors(geometry("restrictor.slots=10"))] == [True, False]


def test_tail_is_stored_gas():
    p = load()
    litres = (flow.PORT_VOLUME + math.pi / 4 * 1.59**2 * 0.5) * flow.psi_for("M-5", 200) * 6.895 / 101.3
    assert flow.tail_ms(p, "dock") == pytest.approx(litres / (200 / 60) * 1000)
    assert flow.tail_ms(p, "valve") < 10 < flow.tail_ms(p, "dock")


def test_report(tmp_path):
    g = geometry("restrictor.at=dock")
    text = report.write(g, [("a check", False, "why")], tmp_path / "r.md").read_text()
    assert "| **FAIL** | a check | why |" in text and "M-5-BR" in text


def test_labels_point_at_what_can_be_seen():
    """A label's line ends on its part, and a hidden part cannot be labeled."""
    from build123d import Box, Pos

    from dock import pictures

    items = [A.Placed("vial_1", Pos(-30, 0, 0) * Box(20, 20, 20), "glass", ""), A.Placed("sensor", Pos(30, 0, 0) * Box(20, 20, 20), "sensor", "")]
    items.append(A.Placed("tee", Pos(30, 0, 0) * Box(5, 5, 5), "barb", ""))  # inside the sensor
    kw = dict(view_dir=(0, 1, 0), size=(400, 300), dimensions=None)
    made = [pictures.mesh_of(p.shape, A.PALETTE[p.color]) for p in items]
    at = pictures.visible_points([p.name for p in items], made, ["vial_1", "sensor"], **kw)
    assert at["vial_1"][0] < 130 and at["sensor"][0] > 270 and all(abs(y - 150) < 5 for _, y in at.values())
    with pytest.raises(ValueError, match="tee cannot be seen"):
        pictures.visible_points([p.name for p in items], made, ["tee"], **kw)
    img = pictures.draw(items, (0, 1, 0), (400, 300), labels=A.labels(geometry(), "vial_1", "sensor"), title="Title")
    assert img.size == (400 + 2 * pictures.SIDE, 350)


@pytest.mark.parametrize("at", ["valve", "dock"])
def test_labels_name_the_fitting_that_is_there(at):
    said = A.labels(geometry(f'restrictor.at={at}'), "valve_fitting_1f", "rig_barb_1", "carrier_barb_1", "carrier_barb", "valve_1f", "valve_6b")
    assert ("Orifice" in said["valve_fitting_1f"], "Orifice" in said["rig_barb_1"]) == (at == "valve", at == "dock")
    assert "10-32" in said["carrier_barb_1"] and "1/8 NPT" in said["carrier_barb"]
    assert "normally closed" in said["valve_1f"] and "Normally open" in said["valve_6b"]
