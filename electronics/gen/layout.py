"""Put the parts on the board: footprints, nets, outline, planes and labels,
and the tracks that circuit.py lays by hand.

Run with KiCad's Python (it needs ``pcbnew``).  The other tracks are added
afterwards, by ``route.py``.  With ONLY_PLACED=1 only the parts that have a
set place are put on the board, in two seconds, to try tracks laid by hand.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import pcbnew

import circuit
from model import uid
from parts import LOCAL, OWN

FP_DIR = Path(os.environ["KICAD10_FOOTPRINT_DIR"])
OX, OY = 40.0, 40.0  # of the board's corner, on KiCad's page
W, H = circuit.BOARD
HALO = {True: 2.5, False: 0.35}  # free space kept around big parts, and around small ones
VIA = {False: (0.6, 0.3), True: (0.8, 0.4)}  # a via laid by hand, and a wide one: its width and its hole
SUPPLIES = {"GND", "+5V", "+3V3", "VIN", "VVALVE"}


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def at(x: float, y: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def where(item) -> tuple[float, float]:
    p = item.GetPosition()
    return pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY


def courtyard(fp) -> tuple[float, float, float, float]:
    """A footprint's courtyard as it lies now: x0, y0, x1, y1 on the board."""
    box = None
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        poly = fp.GetCourtyard(layer)
        if poly.OutlineCount():
            box = poly.BBox()
            break
    if box is None:
        box = fp.GetBoundingBox(False)
    return (pcbnew.ToMM(box.GetLeft()) - OX, pcbnew.ToMM(box.GetTop()) - OY, pcbnew.ToMM(box.GetRight()) - OX, pcbnew.ToMM(box.GetBottom()) - OY)


def overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Layout:
    def __init__(self, design, out: Path):
        self.d = design
        self.out = out
        self.copied: set[str] = set()
        for old in (out / f"{LOCAL}.pretty").glob("*.kicad_mod"):
            old.unlink()
        (out / "fp-lib-table").write_text(
            f'(fp_lib_table\n\t(version 7)\n\t(lib (name "{LOCAL}") (type "KiCad") (uri "${{KIPRJMOD}}/{LOCAL}.pretty") (options "")'
            ' (descr "KiCad\'s footprints with the holes that the parts ordered need: written by gen/layout.py"))\n)\n'
        )
        self.board = pcbnew.BOARD()
        self.board.SetCopperLayerCount(4)
        self.nets = {}
        shared = design.shared()
        self.full = {name: design.kicad_name(name, shared) for name in design.nets()}
        for name in sorted(design.nets()):
            net = pcbnew.NETINFO_ITEM(self.board, self.full[name])
            self.board.Add(net)
            self.nets[name] = net
        self.fps: dict[str, pcbnew.FOOTPRINT] = {}
        self.rects: list[tuple[tuple, str]] = []
        self.served: dict[tuple[str, str], int] = {}
        self.keep: list[tuple] = []  # where texts are printed and tracks are laid by hand: no part goes there
        self.root = uid("root", design.name)

    # ------------------------------------------------------------------
    def library(self, lib: str, name: str) -> Path:
        """The folder a footprint is read from: KiCad's, or the project's own for a copy with other holes or its own 3D shape."""
        if lib != LOCAL:
            return FP_DIR / f"{lib}.pretty"
        folder = self.out / f"{LOCAL}.pretty"
        if name not in self.copied:
            source, hole, shape = OWN[name]
            fp = pcbnew.FootprintLoad(str(FP_DIR / f"{source}.pretty"), name)
            for pad in fp.Pads():
                if hole and pad.GetDrillSize().x:
                    pad.SetDrillSize(pcbnew.VECTOR2I(mm(hole), mm(hole)))
            if shape:  # in place of a model that KiCad's library does not have
                model = pcbnew.FP_3DMODEL()
                model.m_Filename = f"${{KIPRJMOD}}/shapes/{shape}.wrl"
                fp.Models().clear()
                fp.Models().push_back(model)
            io = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
            folder.mkdir(exist_ok=True)  # a library is a folder of footprint files
            io.FootprintSave(str(folder), fp)
            self.copied.add(name)
        return folder

    def load(self, part):
        lib, name = part.footprint.split(":")
        fp = pcbnew.FootprintLoad(str(self.library(lib, name)), name)
        if fp is None:
            raise ValueError(f"{part.ref}: no footprint {part.footprint}")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(part.ref)
        fp.SetValue(part.value or part.sym)
        fp.SetPath(pcbnew.KIID_PATH(f"/{uid('sheet', part.sheet)}/{uid('sym', part.ref)}"))
        fp.SetSheetname(f"/{self.d.sheets[part.sheet][0]}/")
        fp.SetSheetfile(f"{part.sheet}.kicad_sch")
        fp.SetDNP(part.dnp)
        for key, text in (("LCSC", part.lcsc), ("MPN", part.mpn), ("Note", part.note + (" Solder by hand." if part.hand else ""))):
            if text:
                fp.SetField(key, text)
                fp.GetField(key).SetVisible(False)
        import symlib

        for key in ("Description", "Datasheet"):
            fp.SetField(key, symlib.prop(part.lib, part.sym, key))
            fp.GetField(key).SetVisible(False)
        bare = part.ref.startswith(("H", "JP"))  # a hole, or a bridge of solder: not a part
        fp.SetExcludedFromPosFiles(bool(part.dnp or part.hand or bare))
        fp.SetExcludedFromBOM(bare)
        used = set()
        names = {p.number: p.name for p in part.pins()}
        for pad in fp.Pads():
            n = pad.GetNumber()
            if n in part.nets:
                pad.SetNet(self.nets[part.nets[n]])
                used.add(n)
            elif n in part.nc:  # KiCad gives a pin that is left open a net of its own
                name = f"unconnected-({part.ref}-{names[n]}-Pad{n})" if names[n] else f"unconnected-({part.ref}-Pad{n})"
                net = pcbnew.NETINFO_ITEM(self.board, name)
                self.board.Add(net)
                pad.SetNet(net)
        missing = set(part.nets) - used
        if missing:
            raise ValueError(f"{part.ref}: footprint {name} has no pad {sorted(missing)}")
        fp.Value().SetVisible(False)
        if part.ref in ("J1", "F1"):  # the whole supply current: no thin spokes into the planes
            for pad in fp.Pads():
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        return fp

    def put(self, part, fp, x, y, angle) -> None:
        fp.SetPosition(at(x, y))
        fp.SetOrientationDegrees(angle)
        self.board.Add(fp)
        self.fps[part.ref] = fp
        self.rects.append((courtyard(fp), part.ref))

    def pads_on(self, ref: str, net: str):
        return [p for p in self.fps[ref].Pads() if p.GetNetname() == self.full[net]]

    # ------------------------------------------------------------------
    def target(self, part):
        """The pad a small part should sit next to, or None if it is not placed yet."""
        if part.near:
            ref, net = part.near
            if ref not in self.fps:
                return None
            pads = self.pads_on(ref, net)
            if not pads:
                raise ValueError(f"{part.ref}: {ref} has no pad on {net}")
            n = self.served.get(part.near, 0)
            self.served[part.near] = n + 1
            return pads[n % len(pads)], net
        best = None
        for net in part.nets.values():
            if net in SUPPLIES:
                continue
            for ref, fp in self.fps.items():
                for pad in fp.Pads():
                    if pad.GetNetname() == self.full[net]:
                        score = fp.GetPadCount()
                        if best is None or score > best[0]:
                            best = (score, pad, net)
        return (best[1], best[2]) if best else None

    def near(self, part, fp, pad, net) -> None:
        """Put a small part on the nearest free spot to a pad, with its own pad
        on that net turned towards it."""
        tx, ty = where(pad)
        fp.SetPosition(at(0, 0))
        fp.SetOrientationDegrees(0)
        c = courtyard(fp)
        w, h = c[2] - c[0], c[3] - c[1]
        halo = HALO[False]
        mine = [p for p in fp.Pads() if p.GetNetname() == self.full[net]]
        px, py = where(mine[0]) if mine else (0.0, 0.0)  # of that pad, from the part's middle, unturned
        found = []
        spots = sorted(((dx * 0.5, dy * 0.5) for dx in range(-60, 61) for dy in range(-60, 61)), key=lambda s: s[0] ** 2 + s[1] ** 2)
        for dx, dy in spots:
            x, y = tx + dx, ty + dy
            for angle in (0, 90, 180, 270):
                ww, hh = (w, h) if angle in (0, 180) else (h, w)
                rect = (x - ww / 2 - halo, y - hh / 2 - halo, x + ww / 2 + halo, y + hh / 2 + halo)
                if rect[0] < 1.0 or rect[1] < 1.0 or rect[2] > W - 1.0 or rect[3] > H - 1.0:
                    continue
                if any(overlap(rect, (r[0] - self.margin(ref), r[1] - self.margin(ref), r[2] + self.margin(ref), r[3] + self.margin(ref))) for r, ref in self.rects):
                    continue
                if any(overlap(rect, k) for k in self.keep):
                    continue
                a = math.radians(angle)
                qx = x + px * math.cos(a) + py * math.sin(a)
                qy = y - px * math.sin(a) + py * math.cos(a)
                found.append((math.hypot(qx - tx, qy - ty), x, y, angle))
            if len(found) >= 24:
                break
        if not found:
            raise ValueError(f"no room for {part.ref} near {net}")
        _, x, y, angle = min(found)
        self.put(part, fp, x, y, angle)

    def margin(self, ref: str) -> float:
        return HALO[self.fps[ref].GetPadCount() > 4]

    # ------------------------------------------------------------------
    def place(self) -> None:
        parts = [p for p in self.d.parts.values() if not p.ref.startswith("#")]
        waiting = []
        for p in parts:
            fp = self.load(p)
            if p.pos:
                self.put(p, fp, *p.pos[:3])
            else:
                waiting.append((p, fp))
        self.hand()
        import legend

        self.silk = legend.Silk(self)
        legend.draw(self)  # the connectors' texts, which the small parts then keep off
        if os.environ.get("ONLY_PLACED"):
            return
        # crystals' capacitors and supply capacitors first: they matter most
        waiting.sort(key=lambda pf: (0 if any("XTAL" in n or "OSC" in n for n in pf[0].nets.values()) else 1 if pf[0].near else 2))
        while waiting:
            later = []
            for p, fp in waiting:
                t = self.target(p)
                if t is None:
                    later.append((p, fp))
                else:
                    self.near(p, fp, *t)
            if len(later) == len(waiting):
                raise ValueError("nothing to put these next to: " + ", ".join(p.ref for p, _ in later))
            waiting = later

    # ------------------------------------------------------------------
    def point(self, p, net: str) -> tuple[float, float]:
        """A point of a track laid by hand: (x, y), or the middle of a pad, "U3.8", which must be on the track's net."""
        if not isinstance(p, str):
            return p
        ref, number = p.split(".")
        if ref not in self.fps:
            raise ValueError(f"a track of {net} goes to {p}, which has no set place on the board (pos)")
        pads = [q for q in self.fps[ref].Pads() if q.GetNumber() == number]
        if not pads or pads[0].GetNetname() != self.full[net]:
            raise ValueError(f"a track of {net} goes to {p}, which is " + (f"on {pads[0].GetNetname()}" if pads else "not there"))
        return where(pads[0])

    def hand(self) -> None:
        """Lay the tracks and vias that circuit.py lays by hand.  They are locked, and Freerouting keeps them."""
        for net, layer, width, points in self.d.tracks:
            pts = [self.point(p, net) for p in points]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                if (x0, y0) == (x1, y1):
                    continue
                t = pcbnew.PCB_TRACK(self.board)
                t.SetStart(at(x0, y0))
                t.SetEnd(at(x1, y1))
                t.SetWidth(mm(width))
                t.SetLayer(self.board.GetLayerID(layer))
                t.SetNet(self.nets[net])
                t.SetLocked(True)
                self.board.Add(t)
                if layer == "F.Cu":  # the side the parts are on
                    n = max(1, math.ceil(math.hypot(x1 - x0, y1 - y0) / 0.4))
                    r = width / 2 + 0.3
                    self.keep += [(x - r, y - r, x + r, y + r) for x, y in ((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1))]
        for net, x, y, wide in self.d.vias:
            v = pcbnew.PCB_VIA(self.board)
            v.SetPosition(at(x, y))
            v.SetWidth(pcbnew.F_Cu, mm(VIA[wide][0]))
            v.SetDrill(mm(VIA[wide][1]))
            v.SetNet(self.nets[net])
            v.SetLocked(True)
            self.board.Add(v)
            r = VIA[wide][0] / 2 + 0.3
            self.keep.append((x - r, y - r, x + r, y + r))

    def collisions(self) -> list[str]:
        """The pairs of parts whose courtyards overlap."""
        out = []
        for i, (a, ra) in enumerate(self.rects):
            for b, rb in self.rects[i + 1 :]:
                if overlap(a, b) and self.touching(ra, rb):
                    out.append(f"{ra} and {rb}")
        return out

    def touching(self, a: str, b: str) -> bool:
        """Whether two parts' courtyards overlap, and not only the boxes around them."""
        polys = []
        for ref in (a, b):
            found = [p for p in (self.fps[ref].GetCourtyard(layer) for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd)) if p.OutlineCount()]
            if not found:
                return True
            polys.append(found[0])
        both = pcbnew.SHAPE_POLY_SET(polys[0])
        both.BooleanIntersection(polys[1])
        return both.Area() > 0

    # ------------------------------------------------------------------
    def outline(self) -> None:
        r = 2.0
        corners = [(r, 0, W - r, 0), (W, r, W, H - r), (W - r, H, r, H), (0, H - r, 0, r)]
        for x0, y0, x1, y1 in corners:
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(at(x0, y0))
            s.SetEnd(at(x1, y1))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(mm(0.1))
            self.board.Add(s)
        for cx, cy, a0 in ((r, r, 180), (W - r, r, 270), (W - r, H - r, 0), (r, H - r, 90)):
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            a1 = math.radians(a0 + 90)
            start = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
            mid = (cx + r * math.cos(math.radians(a0 + 45)), cy + r * math.sin(math.radians(a0 + 45)))
            end = (cx + r * math.cos(a1), cy + r * math.sin(a1))
            s.SetArcGeometry(at(*start), at(*mid), at(*end))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(mm(0.1))
            self.board.Add(s)

    def zone(self, net: str, layer: int, inset: float = 0.5, priority: int = 0):
        z = pcbnew.ZONE(self.board)
        z.SetLayer(layer)
        z.SetNet(self.nets[net])
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.5))
        o = z.Outline()
        o.NewOutline()
        for x, y in ((inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset)):
            o.Append(mm(OX + x), mm(OY + y))
        z.SetZoneName(f"{net} {self.board.GetLayerName(layer)}")
        self.board.Add(z)
        return z

    def text(self, s: str, x: float, y: float, size: float = 1.0, angle: float = 0, layer=pcbnew.F_SilkS, justify=None):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(s)
        t.SetPosition(at(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(max(0.15, size * 0.15)))
        t.SetTextAngleDegrees(angle)
        if justify is not None:
            t.SetHorizJustify(justify)
        self.board.Add(t)
        return t


def build(out: Path):
    d = circuit.build()
    lay = Layout(d, out)
    lay.place()
    lay.outline()
    lay.zone("GND", pcbnew.In1_Cu)
    lay.zone("VIN", pcbnew.In2_Cu)
    import legend

    legend.finish(lay)
    pcbnew.SaveBoard(str(out / f"{d.name}.kicad_pcb"), lay.board)
    return lay


if __name__ == "__main__":
    lay = build(Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver"))
    bad = lay.collisions()
    print(f"{len(lay.fps)} footprints placed; {len(bad)} courtyards overlap" + (": " + "; ".join(bad[:20]) if bad else ""))
    if lay.silk.lost:
        print("NO ROOM to print: " + ", ".join(lay.silk.lost))
