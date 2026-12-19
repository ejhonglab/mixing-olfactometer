"""What is printed on the board: what each connector is, its pins, and the
parts' references.

Nothing is printed over a pad, under a part or across other print: each text
takes the first free place of a list.  The connectors' texts are placed before
the small parts, which then keep off them (``Layout.near``); the references
come last, and take what room is left.
"""

from __future__ import annotations

import math

import pcbnew

import circuit as C
from layout import OX, OY, at, courtyard, mm, overlap, where

L, R, M = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT, pcbnew.GR_TEXT_H_ALIGN_CENTER
W, H = C.BOARD
# JLCPCB prints letters no smaller than these, and nothing nearer to a pad
# (jlcpcb.com/capabilities/pcb-capabilities, "Legend").
SIZE, LINE, PAD = 1.0, 0.15, 0.15
GAP = 0.2  # between one text and the next, or a part's outline
RIM = 0.6  # from the board's edge
CELL = 4.0
PINS = {
    "12-24 V IN": ["+", "GND"],
    "VALVE SUPPLY": ["+", "GND"],
    "MFC": ["V+", "GND", "TX", "RX"],
    "RS-485": ["A", "B", "GND"],
    "PRESSURE": ["5V", "IN", "GND"],
    "TRIGGER": ["GND"] + [f"D{p}" for p, _ in C.TRIGGER_PINS] + ["5V"],
    "STEPPER": ["1A", "1B", "2A", "2B", "GND", "5V", "ENC", "GND"],
    "SENSORS": ["5V", "GND"] + [f"IN{i}" for i in range(1, len(C.SENSOR_PINS) + 1)],
}
STEPS = [k * 0.25 for k in range(13)]


def box_of(item, grow: float = 0.0) -> tuple[float, float, float, float]:
    b = item.GetBoundingBox()
    return (pcbnew.ToMM(b.GetLeft()) - OX - grow, pcbnew.ToMM(b.GetTop()) - OY - grow, pcbnew.ToMM(b.GetRight()) - OX + grow, pcbnew.ToMM(b.GetBottom()) - OY + grow)


def around(x: float, y: float, reach: float = 6.0, step: float = 0.25, wide: float = 1.0):
    """Places near a point, nearest first.  ``wide`` over 1 prefers a move sideways to one up or down."""
    n = int(reach / step)
    spots = [(dx * step, dy * step) for dx in range(-n, n + 1) for dy in range(-n, n + 1)]
    spots.sort(key=lambda s: math.hypot(s[0], s[1] * wide))
    return [(x + dx, y + dy) for dx, dy in spots]


class Silk:
    """What lies where on the top of the board, and the texts put between."""

    def __init__(self, lay):
        self.lay = lay
        self.cells: dict[tuple[int, int], list] = {}
        self.seen: set[str] = set()
        self.lost: list[str] = []
        self.tails: dict[str, tuple] = {}  # reference -> the place kept for it after its part's name
        self.update()

    def add(self, box, kind: str, owner: str = "") -> None:
        for i in range(int(box[0] // CELL), int(box[2] // CELL) + 1):
            for j in range(int(box[1] // CELL), int(box[3] // CELL) + 1):
                self.cells.setdefault((i, j), []).append((box, kind, owner))

    def update(self) -> None:
        """Take in the parts placed since the last time."""
        for ref, fp in self.lay.fps.items():
            if ref in self.seen:
                continue
            self.seen.add(ref)
            self.add(courtyard(fp), "part", ref)
            for pad in fp.Pads():
                self.add(box_of(pad, PAD + 0.01), "pad", ref)
            for g in fp.GraphicalItems():
                if g.GetLayer() == pcbnew.F_SilkS:
                    self.add(box_of(g, PAD + 0.01), "print", ref)

    def free(self, box, inside: str = "") -> bool:
        """Whether a text may lie here.  ``inside`` names a part it may lie under: a socket's module."""
        if box[0] < RIM or box[1] < RIM or box[2] > W - RIM or box[3] > H - RIM:
            return False
        for i in range(int(box[0] // CELL), int(box[2] // CELL) + 1):
            for j in range(int(box[1] // CELL), int(box[3] // CELL) + 1):
                for other, kind, owner in self.cells.get((i, j), ()):
                    if overlap(box, other) and not (kind == "part" and owner == inside):
                        return False
        return True

    @staticmethod
    def reach(t) -> tuple[float, float, float, float]:
        """How far a text reaches from its position: left, up, right, down (the first two negative)."""
        b, p = t.GetEffectiveTextShape().BBox(), t.GetPosition()
        return tuple(pcbnew.ToMM(v) for v in (b.GetLeft() - p.x, b.GetTop() - p.y, b.GetRight() - p.x, b.GetBottom() - p.y))

    def fits(self, t, spots, inside: str = ""):
        """The first of the spots (x, y and perhaps an angle) at which a text is free, and its box there."""
        reach = {}
        for spot in spots:
            angle = spot[2] if len(spot) > 2 else 0
            if angle not in reach:
                t.SetTextAngleDegrees(angle)
                reach[angle] = self.reach(t)
            r = reach[angle]
            box = (spot[0] + r[0], spot[1] + r[1], spot[0] + r[2], spot[1] + r[3])
            if self.free(box, inside):
                return (spot[0], spot[1], angle), box
        return None, None

    def fix(self, t, spot, box) -> None:
        """Print a text here.  With no text, only keep the room."""
        if t is not None:
            t.SetTextAngleDegrees(spot[2])
            t.SetPosition(at(spot[0], spot[1]))
        self.add(tuple(v + d for v, d in zip(box, (-GAP, -GAP, GAP, GAP))), "text")
        self.lay.keep.append(box)

    def label(self, s: str, spots, size: float = SIZE, justify=M, inside: str = "", tail: str = "", under: bool = False):
        """Print a text at the first free spot.  ``tail`` is the reference of
        the part it names, which is to follow it (or lie under it): room is
        kept for that too.  If there is no room the text is left off, and listed."""
        t = self.lay.text(s, 0, 0, size, justify=justify)
        probe = self.lay.text(tail or "X", 0, 0, SIZE)
        reach = {}
        for spot in spots:
            angle = spot[2] if len(spot) > 2 else 0
            if angle not in reach:
                t.SetTextAngleDegrees(angle)
                probe.SetTextAngleDegrees(angle)
                reach[angle] = self.reach(t), self.reach(probe)
            r, e = reach[angle]
            box = (spot[0] + r[0], spot[1] + r[1], spot[0] + r[2], spot[1] + r[3])
            if not self.free(box, inside):
                continue
            if tail:
                mx, my = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                if under:
                    x, y = mx, box[3] + 0.4 - e[1]
                elif angle:  # upright: it reads upwards
                    x, y = mx - (e[0] + e[2]) / 2, box[1] - 0.7 - e[3]
                elif justify == R:  # it ends at its connector, so the reference goes in front
                    x, y = box[0] - 0.7 - e[2], my - (e[1] + e[3]) / 2
                else:
                    x, y = box[2] + 0.7 - e[0], my - (e[1] + e[3]) / 2
                after = (x + e[0], y + e[1], x + e[2], y + e[3])
                if not self.free(after, inside):
                    continue
                self.tails[tail] = (x, y, angle)
                self.fix(None, None, after)
            self.fix(t, (spot[0], spot[1], angle), box)
            break
        else:
            self.lay.board.Remove(t)
            self.lost.append(f"{s} at {spots[0][0]:.0f}, {spots[0][1]:.0f}")
        self.lay.board.Remove(probe)

    def row(self, labels, shifts, justify=M, inside: str = "") -> list:
        """Print the names of a connector's pins, all moved from their pins by the same shift if one fits them all."""
        texts = [(self.lay.text(s, 0, 0, SIZE, justify=justify), x, y) for s, x, y in labels]
        for dx, dy in shifts:
            found = [self.fits(t, [(x + dx, y + dy)], inside) for t, x, y in texts]
            if all(spot for spot, _ in found):
                break
        else:  # each as near as it can be
            found = [self.fits(t, [(x + dx, y + dy) for dx, dy in shifts], inside) for t, x, y in texts]
        boxes = []
        for (t, x, y), (spot, box) in zip(texts, found):
            if spot is None:
                self.lay.board.Remove(t)
                self.lost.append(f"{t.GetText()} at {x:.0f}, {y:.0f}")
            else:
                self.fix(t, spot, box)
                boxes.append(box)
        if len(boxes) > 1:  # and nothing else between them, or in line with them
            u = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
            along = 0 if u[2] - u[0] > u[3] - u[1] else 1
            u[along] -= 2.0
            u[along + 2] += 2.0
            self.add(tuple(u), "text")
        return boxes

    def crowded(self, box, ref: str, gap: float) -> bool:
        """Whether a reference here would be as near to another part as to its own."""
        near = (box[0] - gap - 0.3, box[1] - gap - 0.3, box[2] + gap + 0.3, box[3] + gap + 0.3)
        for i in range(int(near[0] // CELL), int(near[2] // CELL) + 1):
            for j in range(int(near[1] // CELL), int(near[3] // CELL) + 1):
                for other, kind, owner in self.cells.get((i, j), ()):
                    if kind == "part" and owner != ref and overlap(near, other):
                        return True
        return False

    def reference(self, ref: str, fp) -> None:
        """A part's reference: in the place kept after its name if that is printed, or else
        next to the part, above it if there is room, and nearer to it than to others."""
        r = fp.Reference()
        r.SetVisible(True)
        r.SetKeepUpright(False)
        r.SetHorizJustify(M)
        r.SetTextSize(pcbnew.VECTOR2I(mm(SIZE), mm(SIZE)))
        r.SetTextThickness(mm(LINE))
        if ref in self.tails:
            x, y, angle = self.tails[ref]
            r.SetTextAngleDegrees(angle)
            r.SetPosition(at(x, y))
            return
        c = courtyard(fp)
        cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        reach = {}
        for angle in (0, 90):
            r.SetTextAngleDegrees(angle)
            reach[angle] = self.reach(r)
        spots = []
        for angle in (0, 90):
            e = reach[angle]
            turned = 0.4 if angle else 0.0
            xs = [cx + d * 0.25 for d in range(-int((cx - c[0] + 2) / 0.25), int((c[2] - cx + 2) / 0.25) + 1)]
            ys = [cy + d * 0.25 for d in range(-int((cy - c[1] + 2) / 0.25), int((c[3] - cy + 2) / 0.25) + 1)]
            for k in range(11):
                g = 0.15 + 0.25 * k
                for x in xs:  # above and below
                    spots.append((2 * g + 0.4 * abs(x - cx) + turned, g, x, c[1] - g - e[3], angle))
                    spots.append((2 * g + 0.4 * abs(x - cx) + turned + 0.1, g, x, c[3] + g - e[1], angle))
                for y in ys:  # right and left
                    spots.append((2 * g + 0.4 * abs(y - cy) + turned + 0.1, g, c[2] + g - e[0], y, angle))
                    spots.append((2 * g + 0.4 * abs(y - cy) + turned + 0.15, g, c[0] - g - e[2], y, angle))
        spots.sort()
        best = None
        for cost, g, x, y, angle in spots:
            if best and cost >= best[0]:
                break
            e = reach[angle]
            box = (x + e[0], y + e[1], x + e[2], y + e[3])
            if self.free(box):
                cost += 1.0 if self.crowded(box, ref, g) else 0.0
                if best is None or cost < best[0]:
                    best = (cost, (x, y, angle), box)
        if best is None:
            r.SetVisible(False)
            self.lost.append(ref)
        else:
            self.fix(r, best[1], best[2])


def connector(s: Silk, fp, name: str, key: str) -> None:
    """A terminal block on an edge: a name for each pin, in a row along the block, and the block's name."""
    pads = sorted(fp.Pads(), key=lambda p: int(p.GetNumber()))
    xs, ys = [where(p)[0] for p in pads], [where(p)[1] for p in pads]
    c = courtyard(fp)
    ref = fp.GetReference()
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    along = sorted((my + k * 0.5 for k in range(-24, 25)), key=lambda y: abs(y - my))  # for a name that stands upright beside the pins' names
    if max(ys) < 12:  # on the top edge: the pins' names below it, the block's name below those
        boxes = s.row([(label, x, c[3] + 0.9) for label, x in zip(PINS[key], xs)], [(0, d) for d in STEPS])
        low = max(b[3] for b in boxes) if boxes else c[3]
        s.label(name, [p for p in around(mx, low + 0.85, 9.0, wide=3.0) if p[1] > low + 0.8], tail=ref)
    elif min(xs) > W - 12:  # right edge: the pins' names to the left, the block's name above them or upright beside them
        boxes = s.row([(label, c[0] - 0.3, y) for label, y in zip(PINS[key], ys)], [(-d, 0) for d in STEPS], justify=R)
        far = min(b[0] for b in boxes) if boxes else c[0]
        above = [(c[0] - 0.3, min(ys) - 3.0 - d) for d in STEPS[:5]]
        beside = [(far - 1.0 - d, y, 90) for d in STEPS[:5] for y in along]
        s.label(name, above + beside, justify=R, tail=ref)
    else:  # left edge
        boxes = s.row([(label, c[2] + 0.3, y) for label, y in zip(PINS[key], ys)], [(d, 0) for d in STEPS], justify=L)
        far = max(b[2] for b in boxes) if boxes else c[2]
        above = [(1.0, c[1] - 0.9 - d) for d in STEPS[:5]]
        beside = [(far + 1.0 + d, y, 90) for d in STEPS[:5] for y in along]
        s.label(name, above + beside, justify=L, tail=ref)


def draw(lay) -> None:
    """The texts that belong to the parts with a set place.  Run it before the small parts are placed."""
    s = lay.silk
    # in the open middle of the lower half, which only the valves' tracks cross: not where the chips' small parts want to be
    s.label("Olfactometer driver board  rev A", [(84.0, 96.0 + d) for d in STEPS], 1.5, justify=L)
    s.label("github.com/ejhonglab/mixing-olfactometer", [(84.0, 98.3 + d) for d in STEPS], justify=L)
    for part in lay.d.parts.values():
        fp = lay.fps.get(part.ref)
        if fp is None:
            continue
        name = part.value
        key = next((k for k in PINS if name.startswith(k)), None)
        c = courtyard(fp)
        pads = sorted(fp.Pads(), key=lambda p: int(p.GetNumber()) if p.GetNumber().isdigit() else 99)
        if key:
            connector(s, fp, name, key)
        elif name.startswith("VALVES"):
            xs = [where(p)[0] for p in pads if p.GetNumber().isdigit()]
            s.label(name + "  (7-9 GND)", [((min(xs) + max(xs)) / 2, c[1] - 0.9 - d) for d in STEPS], tail=part.ref)
        elif name.startswith("DRIVER"):  # between the rows of the socket: seen until the module is in
            by = {p.GetNumber(): where(p) for p in pads}
            mx = (by["1"][0] + by["16"][0]) / 2
            s.label(name.replace(" socket", ""), [(mx, (by["1"][1] + by["8"][1]) / 2)], 1.2, inside=part.ref, tail=part.ref, under=True)
            for n, label in (("9", "EN"), ("8", "VM"), ("16", "DIR"), ("1", "GND")):
                x, y = by[n]
                side = 1 if mx > x else -1
                s.row([(label, x + side * 1.6, y)], [(side * d, 0) for d in STEPS], justify=L if side > 0 else R, inside=part.ref)
        elif name.startswith("ISP"):
            x, y = where(pads[0])
            s.label("ISP " + ("VALVES" if name.endswith("V") else "SELECTOR"), around(x + 1.27, c[1] - 0.9, wide=3.0), tail=part.ref)
        elif name == "RESET":
            s.label("RESET", around(where(fp)[0], c[3] + 0.9), tail=part.ref)
        elif name == "USB B":
            s.label("USB", around((c[0] + c[2]) / 2, c[3] + 0.9), tail=part.ref)
    s.label("PWR", around(29.5, 30.9))
    s.label("USB", around(32.0, 39.0))
    s.label("LEDS", around(C.LED_BRIDGE[0], C.LED_BRIDGE[1] + 2.2))
    c = courtyard(lay.fps["JP15"])
    s.label("NO SENSE", around((c[0] + c[2]) / 2, c[3] + 0.9))
    c = courtyard(lay.fps["JP17"])
    s.label("LIMIT X2", around((c[0] + c[2]) / 2, c[3] + 0.9))
    # the three places left empty for a resistor that raises a fuse's limit
    for n, ref in enumerate(sorted((p.ref for p in lay.d.parts.values() if p.value == C.PART["r_slot"][1]), key=lambda r: int(r[1:])), 1):
        c = courtyard(lay.fps[ref])
        s.label(f"+{n}", around(c[2] + 1.2, (c[1] + c[3]) / 2, wide=0.5))


def finish(lay) -> None:
    """The references.  Run it when all parts are placed."""
    s = lay.silk
    s.update()
    shown = [ref for ref in lay.fps if not (ref[0] in "CRD" and ref[1:].isdigit() or ref.startswith(("FB", "H")))]
    for ref, fp in lay.fps.items():
        fp.Reference().SetVisible(False)
    # the bridges first: they are small, and the board is set up by them
    for ref in sorted(shown, key=lambda ref: (not ref.startswith("JP"), courtyard(lay.fps[ref])[2] - courtyard(lay.fps[ref])[0])):
        s.reference(ref, lay.fps[ref])
