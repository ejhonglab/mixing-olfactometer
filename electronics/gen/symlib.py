"""Symbols from KiCad's libraries: their definitions, flattened so that a
schematic can embed them, and where their pins are."""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sexp import Sym, find, find_all, parse

KICAD_SHARE = Path(os.environ.get("KICAD_SHARE", "/usr/share/kicad"))


@dataclass
class Pin:
    number: str
    name: str
    kind: str  # electrical type
    x: float
    y: float  # symbol coordinates: y is up
    angle: int  # direction the pin points from its end towards the body
    unit: int
    hidden: bool


def _load(lib: str, name: str) -> list:
    path = KICAD_SHARE / "symbols" / f"{lib}.kicad_symdir" / f"{name}.kicad_sym"
    return find(parse(path.read_text()), "symbol")


@lru_cache(maxsize=None)
def definition(lib: str, name: str) -> list:
    """The symbol as it goes into a schematic's ``lib_symbols``."""
    sym = _load(lib, name)
    ext = find(sym, "extends")
    if ext:
        parent = copy.deepcopy(definition(lib, ext[1]))
        own = {p[1]: p for p in find_all(sym, "property")}
        out = [Sym("symbol"), f"{lib}:{name}"]
        seen = set()
        for c in parent[2:]:
            if isinstance(c, list) and c[0] == "property":
                seen.add(c[1])
                out.append(own.get(c[1], c))
            elif isinstance(c, list) and c[0] == "symbol":
                c[1] = name + c[1][len(ext[1]):]
                out.append(c)
            else:
                out.append(c)
        out[2:2] = []
        for k, p in own.items():
            if k not in seen:
                out.append(p)
        return out
    sym = copy.deepcopy(sym)
    sym[1] = f"{lib}:{name}"
    return sym


@lru_cache(maxsize=None)
def pins(lib: str, name: str) -> tuple[Pin, ...]:
    out = []
    for sub in find_all(definition(lib, name), "symbol"):
        unit = int(sub[1].rsplit("_", 2)[1])
        style = int(sub[1].rsplit("_", 2)[2])
        if style > 1:
            continue
        for p in find_all(sub, "pin"):
            at = find(p, "at")
            hide = find(p, "hide")
            out.append(Pin(str(find(p, "number")[1]), str(find(p, "name")[1]), str(p[1]), at[1], at[2], int(at[3]) if len(at) > 3 else 0, unit, bool(hide and hide[1] == "yes")))
    return tuple(out)


def units(lib: str, name: str) -> list[int]:
    return sorted({p.unit for p in pins(lib, name) if p.unit > 0}) or [1]


def prop(lib: str, name: str, key: str) -> str:
    for p in find_all(definition(lib, name), "property"):
        if p[1] == key:
            return str(p[2])
    return ""
