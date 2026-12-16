"""Add the tracks.  Run with KiCad's Python, after ``layout.py``.

A plain grid router: every supply pad that belongs to an inner plane (GND, VIN)
gets a via next to it, and every other net is routed pad to pad on the two
outer layers, shortest first.  A net that finds no way looks for one through
the tracks of others; those are taken up, it is routed, and they are routed
again.  It knows nothing about signal quality, which is enough here: nothing
on the board is fast, and the few nets that matter (USB, the crystals) are
short because their parts sit next to each other.

KiCad's design rule check is the judge of the result, not this file.
"""

from __future__ import annotations

import heapq
import json
import math
import sys
from array import array
from collections import Counter, deque
from pathlib import Path

import pcbnew

from layout import H, OX, OY, W, at, mm

G = 0.25  # grid, mm
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1
N = NX * NY
CLEAR = 0.2
HALO = CLEAR + 0.1  # around copper: where the middle of a 0.2 mm track of another net may not go
EDGE = 0.6
FREE, BLOCKED = 0, -1
PLANES = {"GND": pcbnew.In1_Cu, "VIN": pcbnew.In2_Cu}
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
# cost of a step along and across each layer's preferred direction, a diagonal, and a via
ALONG, ACROSS, DIAG, VIA_COST = 1.0, 1.3, 1.55, 10.0
THROUGH = 30.0  # extra, per step through another net's track, when looking for what is in the way
DOORWAY = 8.0  # extra, per step across the way out of another net's pin on a chip


def cell(x: float, y: float) -> tuple[int, int]:
    return int(round(x / G)), int(round(y / G))


class Router:
    def __init__(self, board, classes: dict[str, dict], net_class: dict[str, str]):
        self.board = board
        self.classes, self.net_class = classes, net_class
        self.own = [array("i", [FREE]) * N for _ in LAYERS]
        self.copper = [bytearray(N) for _ in LAYERS]
        self.no_via = bytearray(N)
        self.door = array("i", [0]) * N  # in front of a chip's pin: the net that pin is on
        self.failed: list[str] = []
        self.fan_failed: dict[int, str] = {}
        self.fixed: set[int] = set()
        self.fixed_names: set[str] = set()
        self.tag = None
        self.length = 0.0
        self.tracks: list[tuple] = []
        self.via_list: list[tuple] = []
        for j in range(NY):
            for i in range(NX):
                if i * G < EDGE or j * G < EDGE or i * G > W - EDGE or j * G > H - EDGE:
                    for layer in (0, 1):
                        self.own[layer][j * NX + i] = BLOCKED
        self.pads = []  # (net code, name, x, y, layers, cells)
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                self._pad(pad)
        for layer, x0, y0, x1, y1, code in self._halos:
            self._mark(layer, x0 - HALO, y0 - HALO, x1 + HALO, y1 + HALO, code, False)
        self.base = ([array("i", a) for a in self.own], [bytearray(c) for c in self.copper], bytearray(self.no_via))
        self.code = {p[1]: p[0] for p in self.pads}

    def rebuild(self, drop: set[str]) -> None:
        """Start again from the bare board, and lay every track but those of the nets in ``drop``."""
        self.own = [array("i", a) for a in self.base[0]]
        self.copper = [bytearray(c) for c in self.base[1]]
        self.no_via = bytearray(self.base[2])
        tracks, vias = self.tracks, self.via_list
        self.tracks, self.via_list, self.length = [], [], 0.0
        for t in tracks:
            net, layer, xa, ya, xb, yb, width, tag = t
            if (tag if tag is not None else net) not in drop:
                self.tracks.append(t)
                self.length += math.hypot(xb - xa, yb - ya)
                self._occupy_segment(layer, xa, ya, xb, yb, self.code[net], width / 2)
        for v in vias:
            if (v[5] if v[5] is not None else v[0]) not in drop:
                self._via(*v)

    def base_ok(self, layer: int, i: int, j: int, code: int, reach: int) -> bool:
        """As ``ok``, but on the board without tracks."""
        own = self.base[0][layer]
        for jj in range(j - reach, j + reach + 1):
            for ii in range(i - reach, i + reach + 1):
                if not (0 <= ii < NX and 0 <= jj < NY):
                    return False
                v = own[jj * NX + ii]
                if v != FREE and v != code:
                    return False
        return True

    # ------------------------------------------------------------------
    def width(self, net: str) -> float:
        return self.classes[self.net_class.get(net, "Default")]["track_width"]

    def via_size(self, net: str) -> tuple[float, float]:
        if getattr(self, "small_via", False):
            return 0.6, 0.3
        c = self.classes[self.net_class.get(net, "Default")]
        return c["via_diameter"], c["via_drill"]

    def _cells(self, x0, y0, x1, y1):
        i0, j0 = max(0, math.ceil(x0 / G - 1e-9)), max(0, math.ceil(y0 / G - 1e-9))
        i1, j1 = min(NX - 1, math.floor(x1 / G + 1e-9)), min(NY - 1, math.floor(y1 / G + 1e-9))
        return [(i, j) for j in range(j0, j1 + 1) for i in range(i0, i1 + 1)]

    def _mark(self, layer, x0, y0, x1, y1, code, copper: bool) -> None:
        own, cop = self.own[layer], self.copper[layer]
        for i, j in self._cells(x0, y0, x1, y1):
            k = j * NX + i
            if copper:
                own[k] = code if own[k] in (FREE, code) or not cop[k] else BLOCKED
                cop[k] = 1
            elif own[k] == FREE:
                own[k] = code
            elif own[k] != code and not cop[k]:
                own[k] = BLOCKED

    def _pad(self, pad) -> None:
        if not hasattr(self, "_halos"):
            self._halos = []
        box = pad.GetBoundingBox()
        x0, y0 = pcbnew.ToMM(box.GetLeft()) - OX, pcbnew.ToMM(box.GetTop()) - OY
        x1, y1 = pcbnew.ToMM(box.GetRight()) - OX, pcbnew.ToMM(box.GetBottom()) - OY
        p = pad.GetPosition()
        x, y = pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY
        code = pad.GetNetCode()
        through = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or code <= 0:
            d = pcbnew.ToMM(max(pad.GetDrillSize().x, pad.GetDrillSize().y)) / 2 if through else 0
            x0, y0, x1, y1 = min(x0, x - d), min(y0, y - d), max(x1, x + d), max(y1, y + d)
            for layer in ((0, 1) if through else (0,)):
                self._mark(layer, x0 - HALO - 0.1, y0 - HALO - 0.1, x1 + HALO + 0.1, y1 + HALO + 0.1, BLOCKED, True)
            return
        layers = (0, 1) if through else ((0,) if pad.IsOnLayer(pcbnew.F_Cu) else (1,))
        for layer in layers:
            self._mark(layer, x0, y0, x1, y1, code, True)
            self._halos.append((layer, x0, y0, x1, y1, code))
        for i, j in self._cells(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5):  # no vias in or right at pads
            self.no_via[j * NX + i] = 1
        cells = self._cells(x0, y0, x1, y1) or [cell(x, y)]
        fp = pad.GetParentFootprint()
        c = fp.GetPosition()
        home = (pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY) if fp.GetPadCount() > 8 else None
        if home and not through:  # the 1.5 mm straight out of a chip's pin
            dx, dy = x - home[0], y - home[1]
            if abs(dx) > abs(dy):
                xa, xb = (x1, x1 + 1.5) if dx > 0 else (x0 - 1.5, x0)
                way = self._cells(xa, y - 0.13, xb, y + 0.13)
            else:
                ya, yb = (y1, y1 + 1.5) if dy > 0 else (y0 - 1.5, y0)
                way = self._cells(x - 0.13, ya, x + 0.13, yb)
            for i, j in way:
                self.door[j * NX + i] = code
        self.pads.append((code, pad.GetNetname(), x, y, layers, cells, min(x1 - x0, y1 - y0), home))

    # ------------------------------------------------------------------
    def ok(self, layer: int, i: int, j: int, code: int, reach: int) -> bool:
        own = self.own[layer]
        if reach == 0:
            v = own[j * NX + i]
            return v == FREE or v == code
        for jj in range(j - reach, j + reach + 1):
            for ii in range(i - reach, i + reach + 1):
                if not (0 <= ii < NX and 0 <= jj < NY):
                    return False
                v = own[jj * NX + ii]
                if v != FREE and v != code:
                    return False
        return True

    def via_ok(self, i: int, j: int, code: int, reach: int) -> bool:
        if self.no_via[j * NX + i]:
            return False
        return self.ok(0, i, j, code, reach) and self.ok(1, i, j, code, reach)

    def lay_track(self, net, code, layer, pts, width) -> None:
        """A run of grid points (or exact ends) on one layer."""
        simple = [pts[0]]
        for a, b in zip(pts[1:], pts[2:] + [None]):
            if b is None:
                simple.append(a)
                break
            p = simple[-1]
            turn = (a[0] - p[0]) * (b[1] - a[1]) - (a[1] - p[1]) * (b[0] - a[0])
            ahead = (a[0] - p[0]) * (b[0] - a[0]) + (a[1] - p[1]) * (b[1] - a[1])
            if abs(turn) > 1e-9 or ahead <= 0:  # a corner, or a step back: keep the point
                simple.append(a)
        if len(simple) == 1:
            return
        for (xa, ya), (xb, yb) in zip(simple, simple[1:]):
            if abs(xa - xb) < 1e-6 and abs(ya - yb) < 1e-6:
                continue
            self.tracks.append((net, layer, xa, ya, xb, yb, width, self.tag))
            self.length += math.hypot(xb - xa, yb - ya)
            self._occupy_segment(layer, xa, ya, xb, yb, code, width / 2)

    def _occupy_segment(self, layer, xa, ya, xb, yb, code, hw) -> None:
        n = max(1, int(math.hypot(xb - xa, yb - ya) / (G / 2)))
        own, cop = self.own[layer], self.copper[layer]
        r_cop, r_halo = hw, hw + HALO
        seen = set()
        for s in range(n + 1):
            x, y = xa + (xb - xa) * s / n, ya + (yb - ya) * s / n
            for i, j in self._cells(x - r_halo, y - r_halo, x + r_halo, y + r_halo):
                if (i, j) in seen:
                    continue
                d = math.hypot(i * G - x, j * G - y)
                if d > r_halo + 1e-9:
                    continue
                k = j * NX + i
                if d <= r_cop + 1e-9:
                    seen.add((i, j))
                    cop[k] = 1
                    own[k] = code if own[k] in (FREE, code) else own[k]
                elif own[k] == FREE:
                    own[k] = code
                elif own[k] != code and not cop[k]:
                    own[k] = BLOCKED

    def lay_via(self, net, code, x, y) -> None:
        dia, drill = self.via_size(net)
        self._via(net, x, y, dia, drill, self.tag)

    def _via(self, net, x, y, dia, drill, tag) -> None:
        code = self.code[net]
        self.via_list.append((net, x, y, dia, drill, tag))
        for layer in (0, 1):
            self._occupy_segment(layer, x, y, x, y, code, dia / 2)
        for i, j in self._cells(x - dia / 2 - 0.45, y - dia / 2 - 0.45, x + dia / 2 + 0.45, y + dia / 2 + 0.45):
            self.no_via[j * NX + i] = 1  # keeps the holes of two vias apart

    # ------------------------------------------------------------------
    def search(self, code, starts: dict, goals: set, target, reach: int, via_reach: int, through: bool = False, limit: int = 600000):
        """Cheapest path from any start (layer, i, j) to any goal.  Returns the list of nodes.
        With ``through``, tracks of other nets can be crossed, at a price."""
        tx, ty = target
        best = {}
        heap = []
        for s in starts:
            best[s] = 0.0
            heapq.heappush(heap, (0.0, 0.0, s, None))
        came = {}
        done = set()
        count = 0
        while heap:
            f, gcost, node, prev = heapq.heappop(heap)
            if node in done:
                continue
            done.add(node)
            came[node] = prev
            if node in goals:
                path = [node]
                while came[path[-1]] is not None:
                    path.append(came[path[-1]])
                return path[::-1]
            count += 1
            if count > limit:
                return None
            layer, i, j = node
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                ii, jj = i + di, j + dj
                if not (0 <= ii < NX and 0 <= jj < NY):
                    continue
                nxt = (layer, ii, jj)
                if nxt in done:
                    continue
                extra = 0.0
                if nxt not in goals and nxt not in starts and not self.ok(layer, ii, jj, code, reach):
                    if not (through and self.base_ok(layer, ii, jj, code, reach)) or self.own[layer][jj * NX + ii] in self.fixed:
                        continue
                    extra = THROUGH
                if di and dj:
                    if not (self.ok(layer, ii, j, code, 0) and self.ok(layer, i, jj, code, 0)):
                        if not (through and self.base_ok(layer, ii, j, code, 0) and self.base_ok(layer, i, jj, code, 0)):
                            continue
                        extra = THROUGH
                    step = DIAG
                else:
                    step = ALONG if (di != 0) == (layer == 0) else ACROSS
                if layer == 0:
                    owner = self.door[jj * NX + ii]
                    if owner and owner != code:
                        extra += DOORWAY
                g2 = gcost + step + extra
                if g2 < best.get(nxt, 1e18):
                    best[nxt] = g2
                    dx, dy = abs(ii * G - tx) / G, abs(jj * G - ty) / G
                    h = max(dx, dy) + 0.4 * min(dx, dy)
                    heapq.heappush(heap, (g2 + h, g2, nxt, node))
            other = (1 - layer, i, j)
            free = self.via_ok(i, j, code, via_reach) or other in starts
            forced = not free and through and not self.base[2][j * NX + i] and self.base_ok(0, i, j, code, via_reach) and self.base_ok(1, i, j, code, via_reach)
            if other not in done and (free or forced):
                g2 = gcost + VIA_COST + (2 * THROUGH if forced else 0.0)
                if g2 < best.get(other, 1e18):
                    best[other] = g2
                    dx, dy = abs(i * G - tx) / G, abs(j * G - ty) / G
                    heapq.heappush(heap, (g2 + max(dx, dy) + 0.4 * min(dx, dy), g2, other, node))
        return None

    def lay_path(self, net, code, path, width, ends) -> None:
        """Tracks and vias along a path.  ``ends`` maps a node to the exact pad middle it starts or ends on."""
        runs, run = [], [path[0]]
        for node in path[1:]:
            if node[0] != run[-1][0]:
                runs.append(run)
                self.lay_via(net, code, node[1] * G, node[2] * G)
                run = [node]
            else:
                run.append(node)
        runs.append(run)
        for n, run in enumerate(runs):
            pts = [(i * G, j * G) for _, i, j in run]
            if n == 0 and path[0] in ends:
                pts.insert(0, ends[path[0]])
            if n == len(runs) - 1 and path[-1] in ends:
                pts.append(ends[path[-1]])
            self.lay_track(net, code, run[0][0], pts, width)

    def reaches(self, width: float) -> tuple[int, int]:
        hw = width / 2
        return (0 if hw <= 0.101 else math.ceil((hw - 0.1) / G - 1e-9)), 1

    # ------------------------------------------------------------------
    def fanout(self, plane_nets) -> None:
        """A via next to every surface pad of the nets that have a plane."""
        self.plane_pads = [n for n, pad in enumerate(self.pads) if pad[1] in plane_nets and len(pad[4]) == 1]
        for n in self.plane_pads:
            self.fan(n)

    def fan(self, n: int) -> bool:
        code, name, x, y, layers, cells, small, home = self.pads[n]
        width = 0.4 if home is None else 0.2  # thin from a chip's pin, to pass its neighbours
        self.small_via = small < 0.7  # and a small via, so that the neighbours can still get out
        self.tag = ("fan", n)
        dia, _ = self.via_size(name)
        reach, _ = self.reaches(width)
        via_reach = max(1, math.ceil((dia / 2 - 0.1) / G - 1e-9))
        starts = {(layers[0], i, j): 0 for i, j in cells}
        found = self._nearest_via_spot(code, starts, layers[0], reach, via_reach, home)
        if found is None:
            self.fan_failed[n] = f"{name}: no room for a via at ({x:.1f}, {y:.1f})"
        else:
            self.fan_failed.pop(n, None)
            self.lay_path(name, code, found, width, {s: (x, y) for s in starts})
            _, i, j = found[-1]
            self.lay_via(name, code, i * G, j * G)
        self.small_via, self.tag = False, None
        return found is not None

    def _nearest_via_spot(self, code, starts, layer, reach, via_reach, home=None, limit=9000):
        """``home`` is the middle of a chip: its supply pins get their vias under it, out of the way of its other pins."""

        def pull(i, j):
            return 0.0 if home is None else 0.7 * math.hypot(i * G - home[0], j * G - home[1]) / G

        heap = [(0.0, s, None) for s in starts]
        heapq.heapify(heap)
        came, n = {}, 0
        while heap:
            gcost, node, prev = heapq.heappop(heap)
            if node in came:
                continue
            came[node] = prev
            _, i, j = node
            if node not in starts and self.via_ok(i, j, code, via_reach):
                path = [node]
                while came[path[-1]] is not None:
                    path.append(came[path[-1]])
                return path[::-1]
            n += 1
            if n > limit:
                return None
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ii, jj = i + di, j + dj
                nxt = (layer, ii, jj)
                if 0 <= ii < NX and 0 <= jj < NY and nxt not in came and (nxt in starts or self.ok(layer, ii, jj, code, reach)):
                    heapq.heappush(heap, (gcost + 1.0 + pull(ii, jj) - pull(i, j), nxt, node))
        return None

    def route_net(self, name: str, through: bool = False):
        """Join the pads of a net.  Returns how many joins found no way.
        With ``through`` nothing is laid: it returns the nodes where the way goes through other nets' tracks."""
        pads = self.by_net[name]
        code = pads[0][0]
        width = self.width(name)
        reach, _ = self.reaches(width)
        dia, _ = self.via_size(name)
        via_reach = max(1, math.ceil((dia / 2 - 0.1) / G - 1e-9))
        tree: dict = {}
        ends: dict = {}
        blocked, missed = [], 0

        def add(pad):
            for layer in pad[4]:
                for i, j in pad[5]:
                    tree[(layer, i, j)] = 0
                    ends[(layer, i, j)] = (pad[2], pad[3])

        todo = sorted(pads, key=lambda p: (p[2], p[3]))
        first = todo.pop(0)
        add(first)
        joined = [first]
        while todo:
            # the pad nearest to anything already joined
            nxt = min(todo, key=lambda p: min(abs(p[2] - q[2]) + abs(p[3] - q[3]) for q in joined))
            todo.remove(nxt)
            goals = {(layer, i, j) for layer in nxt[4] for i, j in nxt[5]}
            path = self.search(code, tree, goals, (nxt[2], nxt[3]), reach, via_reach, through)
            if path is None:
                missed += 1
                if not through:
                    self.failed.append(f"{name}: ({nxt[2]:.1f}, {nxt[3]:.1f})")
            elif through:
                blocked += [n for n in path if n not in tree and n not in goals and not self.ok(n[0], n[1], n[2], code, reach)]
                blocked += [n for a_, n in zip(path, path[1:]) if a_[0] != n[0] and not self.via_ok(n[1], n[2], code, via_reach)]
            else:
                self.lay_path(name, code, path, width, {**ends, **{g_: (nxt[2], nxt[3]) for g_ in goals}})
            for node in path or ():
                tree[node] = 0
            add(nxt)
            joined.append(nxt)
        return blocked if through else missed

    def near(self, nodes, reach_mm: float = 1.0, fans: bool = False) -> set:
        """The nets with a track or via close to any of these nodes, and the plane vias (as their tags)."""
        pts = {(i * G, j * G) for _, i, j in nodes}
        if not pts:
            return set()
        x0, x1 = min(p[0] for p in pts) - reach_mm, max(p[0] for p in pts) + reach_mm
        y0, y1 = min(p[1] for p in pts) - reach_mm, max(p[1] for p in pts) + reach_mm
        out = set()
        for net, layer, xa, ya, xb, yb, width, tag in self.tracks:
            if tag is not None and fans:
                net = tag
            elif tag is not None:
                continue
            if net in out or max(xa, xb) < x0 or min(xa, xb) > x1 or max(ya, yb) < y0 or min(ya, yb) > y1:
                continue
            dx, dy = xb - xa, yb - ya
            ll = dx * dx + dy * dy
            for px, py in pts:
                s = 0.0 if ll == 0 else max(0.0, min(1.0, ((px - xa) * dx + (py - ya) * dy) / ll))
                if math.hypot(px - xa - s * dx, py - ya - s * dy) < reach_mm + width / 2:
                    out.add(net)
                    break
        for net, x, y, dia, _, tag in self.via_list:
            net = tag if tag is not None and fans else net
            if (tag is None or fans) and net not in out and any(math.hypot(px - x, py - y) < reach_mm + dia / 2 for px, py in pts):
                out.add(net)
        return out

    def critical(self, keys) -> None:
        """Lay the nets that must be short (crystals, USB) before any other signal, while
        the straight way is free.  They stay: nothing takes them up again."""
        self.by_net = {}
        for pad in self.pads:
            if pad[1] and not pad[1].startswith("unconnected-") and pad[1] not in PLANES:
                self.by_net.setdefault(pad[1], []).append(pad)
        self.by_net = {n: p for n, p in self.by_net.items() if len(p) > 1}
        self.first = sorted(n for n in self.by_net if any(k in n for k in keys))
        for n in self.first:
            self.route_net(n)
        self.fixed = {self.by_net[n][0][0] for n in self.first}

    def route_all(self, budget: int = 400) -> None:
        # the big supply nets are laid next and stay as well
        self.fixed |= {p[0][0] for n, p in self.by_net.items() if self.net_class.get(n) == "Supply" and len(p) >= 6}
        fixed_names = self.fixed_names = {n for n, p in self.by_net.items() if p[0][0] in self.fixed}

        def span(n):
            xs, ys = [p[2] for p in self.by_net[n]], [p[3] for p in self.by_net[n]]
            return (max(xs) - min(xs)) + (max(ys) - min(ys))

        # supplies first: they are the ones that matter next to a chip, and signals find a way around them
        supply = lambda n: 0 if self.net_class.get(n) in ("Supply", "Feed", "Power", "Input") else 1  # noqa: E731
        queue = deque()
        for n in sorted((n for n in self.by_net if n not in self.first), key=lambda n: (supply(n), span(n))):
            if self.route_net(n):
                queue.append(n)
        print(f"first pass: {len(queue)} nets without a way", flush=True)
        self.failed = []
        tries = Counter()
        hard = set()
        while queue and budget > 0:
            budget -= 1
            net = queue.popleft()
            tries[net] += 1
            self.rebuild({net})
            blocked = self.route_net(net, through=True)
            victims = self.near(blocked) - {net} - fixed_names
            self.rebuild({net} | victims)
            if self.route_net(net):
                hard.add(net)
            else:
                hard.discard(net)
            for v in victims:
                if isinstance(v, tuple):  # a plane via: find it a new place
                    self.fan(v[1])
            for v in sorted((v for v in victims if not isinstance(v, tuple)), key=span):
                if self.route_net(v):
                    if tries[v] < 6:
                        queue.append(v)
                    else:
                        hard.add(v)
            self.failed = []
            print(f"  {net.split('/')[-1]}: took up {len(victims)}, {len(queue)} waiting", flush=True)
        for _ in range(5):
            self.settle(span)
            if not self.fan_failed:
                break
            # a supply pad without a via: clear a way to one, then lay again what was in it
            for n in list(self.fan_failed):
                if self.fan(n) or self.fan_join(n):
                    continue
                victims = self.near(self.fan_join(n, through=True)) - self.fixed_names
                self.rebuild(victims)
                if not self.fan(n):
                    self.fan_join(n)
                for v in sorted(victims, key=span):
                    self.route_net(v)
        self.failed = [net for net in self.by_net if self.unjoined(net)]

    def settle(self, span) -> None:
        """What is still apart is shut in by the vias of supply pads: move those as well."""
        for round_ in range(10):
            left = [n for n in sorted(self.by_net, key=span, reverse=round_ % 2 == 1) if self.unjoined(n)]
            if not left:
                break
            for net in left:
                self.rebuild({net})
                if not self.route_net(net):
                    continue
                self.rebuild({net})
                victims = self.near(self.route_net(net, through=True), fans=True) - {net} - self.fixed_names
                self.rebuild({net} | victims)
                self.route_net(net)
                for v in sorted(v for v in victims if isinstance(v, tuple)):
                    if not self.fan(v[1]):
                        self.fan_join(v[1])
                for v in sorted((v for v in victims if not isinstance(v, tuple)), key=span):
                    self.route_net(v)
                print(f"  {net.split('/')[-1]}: took up {len(victims)}, with vias of supply pads", flush=True)

    def fan_join(self, n: int, through: bool = False):
        """A plane pad that found no room for a via of its own: a track to a nearby via of its net.
        With ``through`` nothing is laid: it returns where other nets' tracks are in the way."""
        code, name, x, y, layers, cells, small, home = self.pads[n]
        vias = sorted((v for v in self.via_list if v[0] == name), key=lambda v: abs(v[1] - x) + abs(v[2] - y))[:8]
        if not vias:
            return [] if through else False
        starts = {(layers[0], i, j): 0 for i, j in cells}
        goals = {(layer, *cell(v[1], v[2])) for v in vias for layer in (0, 1)}
        path = self.search(code, starts, goals, (vias[0][1], vias[0][2]), 0, 1, through)
        if through:
            return [nd for nd in path or () if nd not in starts and nd not in goals and not self.ok(nd[0], nd[1], nd[2], code, 0)]
        if path:
            self.tag = ("fan", n)
            self.lay_path(name, code, path, 0.2, {s: (x, y) for s in starts})
            self.tag = None
            self.fan_failed.pop(n, None)
        return bool(path)

    def prune(self) -> int:
        """Take away track ends that lead nowhere (a step out of a pad and no further)."""
        gone = 0
        while True:
            ends: dict = {}
            for k, (net, layer, xa, ya, xb, yb, w, tag) in enumerate(self.tracks):
                for x, y in ((xa, ya), (xb, yb)):
                    ends.setdefault((net, layer, round(x, 3), round(y, 3)), []).append(k)
            vias = {(v[0], round(v[1], 3), round(v[2], 3)) for v in self.via_list}
            drop = set()
            for k, (net, layer, xa, ya, xb, yb, w, tag) in enumerate(self.tracks):
                for x, y in ((xa, ya), (xb, yb)):
                    key = (net, layer, round(x, 3), round(y, 3))
                    if len(ends[key]) > 1 or (net, key[2], key[3]) in vias:
                        continue
                    if any(q[1] == net and layer in q[4] and q[2] - 0.01 <= x <= q[2] + 0.01 and q[3] - 0.01 <= y <= q[3] + 0.01 for q in self.pads):
                        continue
                    # an end on the middle of another track of its net is fine too
                    if any(o != k and n2 == net and l2 == layer and self._on(x, y, a_, b_, c_, d_) for o, (n2, l2, a_, b_, c_, d_, _, _) in enumerate(self.tracks)):
                        continue
                    drop.add(k)
            if not drop:
                return gone
            gone += len(drop)
            self.tracks = [t_ for k, t_ in enumerate(self.tracks) if k not in drop]

    def split_junctions(self) -> int:
        """Where a track ends on the middle of another of its net, cut that one there, so that KiCad sees them joined."""
        groups: dict = {}
        for t_ in self.tracks:
            groups.setdefault((t_[0], t_[1]), []).append(t_)
        out, cuts = [], 0
        for tracks in groups.values():
            pts = {(round(x, 4), round(y, 4)) for t_ in tracks for x, y in ((t_[2], t_[3]), (t_[4], t_[5]))}
            for net, layer, xa, ya, xb, yb, w, tag in tracks:
                inside = sorted((((x - xa) ** 2 + (y - ya) ** 2), x, y) for x, y in pts if (x, y) not in ((round(xa, 4), round(ya, 4)), (round(xb, 4), round(yb, 4))) and self._on(x, y, xa, ya, xb, yb))
                last = (xa, ya)
                for _, x, y in inside:
                    out.append((net, layer, last[0], last[1], x, y, w, tag))
                    last = (x, y)
                    cuts += 1
                out.append((net, layer, last[0], last[1], xb, yb, w, tag))
        self.tracks = out
        return cuts

    @staticmethod
    def _on(x, y, xa, ya, xb, yb) -> bool:
        dx, dy = xb - xa, yb - ya
        ll = dx * dx + dy * dy
        if ll == 0:
            return False
        s = ((x - xa) * dx + (y - ya) * dy) / ll
        return 0.0 <= s <= 1.0 and math.hypot(x - xa - s * dx, y - ya - s * dy) < 1e-3

    def unjoined(self, net: str) -> bool:
        """Whether the tracks of a net leave any of its pads apart (by walking them)."""
        pads = self.by_net[net]
        groups = [{(layer, i, j) for layer in p[4] for i, j in p[5]} for p in pads]
        nodes = []  # each track or via as a set of cells it touches
        for n_, layer, xa, ya, xb, yb, w, tag in self.tracks:
            if n_ == net and tag is None:
                steps = max(1, int(math.hypot(xb - xa, yb - ya) / (G / 2)))
                nodes.append({(layer, *cell(xa + (xb - xa) * s / steps, ya + (yb - ya) * s / steps)) for s in range(steps + 1)})
        for n_, x, y, dia, drill, tag in self.via_list:
            if n_ == net and tag is None:
                nodes.append({(0, *cell(x, y)), (1, *cell(x, y))})
        sets = groups + nodes
        parent = list(range(len(sets)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for a in range(len(sets)):
            for b in range(a + 1, len(sets)):
                if find(a) != find(b) and not sets[a].isdisjoint(sets[b]):
                    parent[find(a)] = find(b)
        return len({find(a) for a in range(len(groups))}) > 1


def commit(board, r: Router) -> None:
    """Put a finished routing on the board."""
    for net, layer, xa, ya, xb, yb, width, _ in r.tracks:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(at(xa, ya))
        t.SetEnd(at(xb, yb))
        t.SetWidth(mm(width))
        t.SetLayer(LAYERS[layer])
        t.SetNet(board.FindNet(net))
        board.Add(t)
    for net, x, y, dia, drill, _ in r.via_list:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(at(x, y))
        v.SetWidth(pcbnew.F_Cu, mm(dia))
        v.SetDrill(mm(drill))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(board.FindNet(net))
        board.Add(v)


def main(folder: Path) -> None:
    pro = json.loads((folder / "olf_driver.kicad_pro").read_text())
    classes = {c["name"]: c for c in pro["net_settings"]["classes"]}
    net_class = {p["pattern"]: p["netclass"] for p in pro["net_settings"]["netclass_patterns"]}
    board = pcbnew.LoadBoard(str(folder / "olf_driver.kicad_pcb"))
    if board.GetTracks():
        raise SystemExit("this board has tracks already: run layout.py first")
    best = Router(board, classes, net_class)
    best.fanout(set(PLANES))
    best.critical(("XTAL", "OSC", "USB_D", "EE_"))  # the last: three short nets in a tight corner
    best.route_all()
    for n in best.first:
        length = sum(math.hypot(t[4] - t[2], t[5] - t[3]) for t in best.tracks if t[0] == n)
        print(f"  {n.split('/')[-1]}: {length:.1f} mm, {sum(1 for v in best.via_list if v[0] == n)} vias")
    best.split_junctions()
    pruned = best.prune()
    print(f"{best.length:.0f} mm of track, {len(best.via_list)} vias, {pruned} loose ends removed, {len(best.failed) + len(best.fan_failed)} joins not made", flush=True)
    commit(board, best)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(str(folder / "olf_driver.kicad_pcb"), board)
    for f in (list(best.fan_failed.values()) + best.failed)[:60]:
        print("  not routed:", f)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver"))
