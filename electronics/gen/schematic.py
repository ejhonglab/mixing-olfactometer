"""Write the design as KiCad schematics: a root sheet and one file per sheet.

Every pin gets a short wire that ends in a label (or a power symbol), so nets
join by name.  That is plainer than drawn wires, but it cannot go wrong, and
each sheet keeps a part next to what it belongs to.
"""

from __future__ import annotations

import math
from pathlib import Path

import symlib
from model import Design, Part, uid
from sexp import S, Sym, dump

VERSION = 20260306
STUB = 2.54
POWER = {"GND": ("power", "GND"), "+5V": ("power", "+5V"), "+3V3": ("power", "+3V3")}
# rotation of a power symbol for a wire that leaves the pin towards (dx, dy), y down
_GND_ROT = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}
_UP_ROT = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}
YES, NO = Sym("yes"), Sym("no")


def _rot(x: float, y: float, angle: int) -> tuple[float, float]:
    """Library coordinates (y up) turned anticlockwise, as sheet offsets (y down)."""
    a = math.radians(angle)
    rx = x * math.cos(a) - y * math.sin(a)
    ry = x * math.sin(a) + y * math.cos(a)
    return round(rx, 4), round(-ry, 4)


UNIT_PITCH = 12 * 2.54  # between the units of a part that is drawn in several pieces


def unit_at(part: Part, unit: int) -> tuple[float, float]:
    return round(part.at[0] + (max(unit, 1) - 1) * UNIT_PITCH, 4), part.at[1]


def pin_end(part: Part, pin) -> tuple[float, float, tuple[int, int]]:
    """Where a pin connects, and the direction (dx, dy) away from the body."""
    x0, y0 = unit_at(part, pin.unit)
    dx, dy = _rot(pin.x, pin.y, part.angle)
    a = math.radians(pin.angle + part.angle)
    out = (-round(math.cos(a)), round(math.sin(a)))
    return round(x0 + dx, 4), round(y0 + dy, 4), out


def _font(size: float = 1.27, *more):
    return S("effects", S("font", S("size", size, size)), *more)


def _prop(name: str, value: str, x: float, y: float, hide: bool = False, angle: int = 0, justify: str | None = None):
    eff = _font(1.27, *([S("justify", Sym(justify))] if justify else []))
    out = S("property", name, value, S("at", x, y, angle))
    if hide:
        out.append(S("hide", YES))
    out.append(eff)
    return out


def _label(kind: str, net: str, x: float, y: float, out: tuple[int, int], key: str):
    angle = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[out]
    just = "left" if angle in (0, 90) else "right"
    if kind == "global":
        return S("global_label", net, S("shape", Sym("passive")), S("at", x, y, angle), _font(1.27, S("justify", Sym(just))), S("uuid", uid("gl", key)))
    return S("label", net, S("at", x, y, angle), _font(1.27, S("justify", Sym(just), Sym("bottom"))), S("uuid", uid("ll", key)))


def _wire(x0, y0, x1, y1, key):
    return S("wire", S("pts", S("xy", x0, y0), S("xy", x1, y1)), S("stroke", S("width", 0), S("type", Sym("default"))), S("uuid", uid("w", key)))


class Sheet:
    def __init__(self, design: Design, key: str, root_uuid: str):
        self.d, self.key = design, key
        self.uuid = uid("sheet", key)  # of the sheet symbol on the root sheet
        self.path = f"/{root_uuid}/{self.uuid}"
        self.items: list = []
        self.libs: dict[str, list] = {}
        self.power_count = 0
        self.drawn: set = set()
        self.segments: list = []

    def _use(self, lib: str, sym: str) -> None:
        self.libs.setdefault(f"{lib}:{sym}", symlib.definition(lib, sym))

    def _symbol(self, lib, sym, ref, value, x, y, angle, footprint="", fields=None, on_board=True, dnp=False, key="", unit=1, in_bom=True, in_pos=True):
        self._use(lib, sym)
        pins = [p for p in symlib.pins(lib, sym) if p.unit in (0, unit)]
        xs = [x + _rot(p.x, p.y, angle)[0] for p in pins] or [x]
        ys = [y + _rot(p.x, p.y, angle)[1] for p in pins] or [y]
        power = ref.startswith("#")
        two = len(pins) == 2 and not power
        lying = two and abs(xs[0] - xs[1]) > abs(ys[0] - ys[1])
        # where the reference and value should appear, from the symbol's origin
        if power:
            ref_off, val_off = (0.0, 0.0), ((0.0, 3.6) if "GND" in value else (0.0, -3.3))
            if angle in (90, 270):
                val_off = (4.0 if (angle == 90) == ("GND" in value) else -4.0, 0.0)
        elif lying:
            ref_off, val_off = (0.0, -2.3), (0.0, 2.6)
        elif two:
            ref_off, val_off = (4.0, -1.0), (4.0, 1.3)
        else:
            ref_off, val_off = (min(xs) - x + 6.0, min(ys) - y - 3.2), (min(xs) - x + 6.0, max(ys) - y + 3.6)

        def field(name, text, off, hide=False):
            # KiCad turns a field's offset and angle with its symbol, so undo that here
            a = math.radians(angle)
            sx = off[0] * math.cos(a) - off[1] * math.sin(a)
            sy = off[0] * math.sin(a) + off[1] * math.cos(a)
            return _prop(name, text, round(x + sx, 3), round(y + sy, 3), hide=hide, angle=90 if angle in (90, 270) else 0)

        node = S(
            "symbol",
            S("lib_id", f"{lib}:{sym}"),
            S("at", x, y, angle),
            S("unit", unit),
            S("exclude_from_sim", NO),
            S("in_bom", YES if on_board and not power and in_bom else NO),
            S("on_board", YES if on_board else NO),
            S("in_pos_files", YES if on_board and in_pos else NO),
            S("dnp", YES if dnp else NO),
            S("uuid", uid("sym", key or ref) if unit == 1 else uid("sym", key or ref, unit)),
            field("Reference", ref, ref_off, hide=power),
            field("Value", value, val_off, hide=sym == "PWR_FLAG"),
            _prop("Footprint", footprint, x, y, hide=True),
            _prop("Datasheet", symlib.prop(lib, sym, "Datasheet") if not power else "", x, y, hide=True),
            _prop("Description", symlib.prop(lib, sym, "Description"), x, y, hide=True),
        )
        for k, v in (fields or {}).items():
            if v:
                node.append(_prop(k, v, x, y, hide=True))
        for p in pins:
            node.append(S("pin", p.number, S("uuid", uid("pin", key or ref, p.number))))
        node.append(S("instances", S("project", self.d.name, S("path", self.path, S("reference", ref), S("unit", unit)))))
        self.items.append(node)

    def _power(self, net: str, x: float, y: float, out: tuple[int, int], key: str) -> None:
        lib, sym = POWER[net]
        self.power_count += 1
        rot = (_GND_ROT if net == "GND" else _UP_ROT)[out]
        self._symbol(lib, sym, f"#PWR{self.key[:3].upper()}{self.power_count:03d}", net, x, y, rot, on_board=False, key=f"pwr/{key}")

    def part(self, p: Part, shared: set[str]) -> None:
        virtual = p.ref.startswith("#")
        fields = {} if virtual else {"LCSC": p.lcsc, "MPN": p.mpn, "Note": p.note + (" Solder by hand." if p.hand else "")}
        for unit in symlib.units(p.lib, p.sym):
            self._symbol(p.lib, p.sym, p.ref, p.value, *unit_at(p, unit), p.angle, p.footprint, fields, on_board=not virtual, dnp=p.dnp, unit=unit,
                         in_bom=not p.ref.startswith(("H", "JP")), in_pos=not (p.dnp or p.hand or p.ref.startswith(("H", "JP"))))
        for pin in p.pins():
            x, y, out = pin_end(p, pin)
            key = f"{p.ref}/{pin.number}"
            if pin.number in p.nc:
                self.items.append(S("no_connect", S("at", x, y), S("uuid", uid("nc", key))))
                continue
            net = p.nets[pin.number]
            length = p.stub.get(pin.number, STUB)
            ex, ey = round(x + out[0] * length, 4), round(y + out[1] * length, 4)
            if (x, y, ex, ey, net) in self.drawn:  # pins stacked on one another
                continue
            self.drawn.add((x, y, ex, ey, net))
            self.segments.append((x, y, ex, ey, net, key))
            self.items.append(_wire(x, y, ex, ey, key))
            if pin.number in p.quiet:
                continue
            if net in POWER:
                self._power(net, ex, ey, out, key)
            else:
                self.items.append(_label("global" if net in shared else "local", net, ex, ey, out, key))

    def shorts(self) -> list[str]:
        """Wires of different nets that touch: a mistake in where parts were put."""
        bad = []
        for i, (ax, ay, bx, by, net, key) in enumerate(self.segments):
            for cx, cy, dx, dy, other, okey in self.segments[i + 1 :]:
                if other == net:
                    continue
                for px, py, (qx, qy, rx, ry) in ((ax, ay, (cx, cy, dx, dy)), (bx, by, (cx, cy, dx, dy)), (cx, cy, (ax, ay, bx, by)), (dx, dy, (ax, ay, bx, by))):
                    on_x = abs(py - qy) < 1e-6 and abs(py - ry) < 1e-6 and min(qx, rx) - 1e-6 <= px <= max(qx, rx) + 1e-6
                    on_y = abs(px - qx) < 1e-6 and abs(px - rx) < 1e-6 and min(qy, ry) - 1e-6 <= py <= max(qy, ry) + 1e-6
                    if on_x or on_y:
                        bad.append(f"sheet {self.key}: {key} ({net}) touches {okey} ({other})")
                        break
        return bad

    def text(self, x: float, y: float, text: str, size: float) -> None:
        self.items.append(S("text", text, S("exclude_from_sim", NO), S("at", x, y, 0), S("effects", S("font", S("size", size, size)), S("justify", Sym("left"), Sym("bottom"))), S("uuid", uid("text", self.key, x, y))))

    def tree(self, page: int, date: str, rev: str):
        title, paper = self.d.sheets[self.key]
        return S(
            "kicad_sch",
            S("version", VERSION),
            S("generator", "olf_driver_gen"),
            S("generator_version", "10.0"),
            S("uuid", uid("file", self.key)),
            S("paper", paper),
            S("title_block", S("title", f"{self.d.title}: {title}"), S("date", date), S("rev", rev)),
            S("lib_symbols", *self.libs.values()),
            *self.items,
            S("embedded_fonts", NO),
        )


def write(design: Design, out: Path, date: str, rev: str) -> None:
    root_uuid = uid("root", design.name)
    shared = design.shared()

    sheets = {k: Sheet(design, k, root_uuid) for k in design.sheets}
    for p in design.parts.values():
        sheets[p.sheet].part(p, shared)
    for key, x, y, text, size in design.texts:
        if key != "root":
            sheets[key].text(x, y, text, size)

    problems = [b for sh in sheets.values() for b in sh.shorts()]
    if problems:
        raise ValueError("wires of different nets touch:\n  " + "\n  ".join(problems))

    root_items = []
    for i, (key, (title, _)) in enumerate(design.sheets.items()):
        x, y = 30.0 + (i % 3) * 70.0, 50.0 + (i // 3) * 45.0
        root_items.append(
            S(
                "sheet",
                S("at", x, y),
                S("size", 55, 25),
                S("exclude_from_sim", NO),
                S("in_bom", YES),
                S("on_board", YES),
                S("dnp", NO),
                S("stroke", S("width", 0.15), S("type", Sym("solid"))),
                S("fill", S("color", 0, 0, 0, 0.0)),
                S("uuid", sheets[key].uuid),
                S("property", "Sheetname", title, S("at", x, y - 0.8, 0), _font(1.5, S("justify", Sym("left"), Sym("bottom")))),
                S("property", "Sheetfile", f"{key}.kicad_sch", S("at", x, y + 25.8, 0), _font(1.27, S("justify", Sym("left"), Sym("top")))),
                S("instances", S("project", design.name, S("path", f"/{root_uuid}", S("page", str(i + 2))))),
            )
        )
        sheets[key].page = i + 2
    for key, x, y, text, size in design.texts:
        if key == "root":
            root_items.append(S("text", text, S("exclude_from_sim", NO), S("at", x, y, 0), S("effects", S("font", S("size", size, size)), S("justify", Sym("left"), Sym("bottom"))), S("uuid", uid("text", "root", x, y))))
    root = S(
        "kicad_sch",
        S("version", VERSION),
        S("generator", "olf_driver_gen"),
        S("generator_version", "10.0"),
        S("uuid", root_uuid),
        S("paper", "A4"),
        S("title_block", S("title", design.title), S("date", date), S("rev", rev)),
        S("lib_symbols"),
        *root_items,
        S("sheet_instances", S("path", "/", S("page", "1"))),
        S("embedded_fonts", NO),
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{design.name}.kicad_sch").write_text(dump(root) + "\n")
    for key, sh in sheets.items():
        (out / f"{key}.kicad_sch").write_text(dump(sh.tree(sh.page, date, rev)) + "\n")
