"""KiCad's file format: nested lists of atoms.

An atom is a ``Sym`` (written bare), a ``str`` (written in quotes), or a
number.  A list is a Python list whose first item is its name.
"""

from __future__ import annotations

import re


class Sym(str):
    """A bare word, such as ``yes`` or a keyword."""

    __slots__ = ()


_TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
_NUMBER = re.compile(r"^-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"'}


def _unquote(tok: str) -> str:
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(1)), tok[1:-1])


def parse(text: str) -> list:
    stack: list[list] = [[]]
    for m in _TOKEN.finditer(text):
        tok = m.group(0)
        if tok == "(":
            new: list = []
            stack[-1].append(new)
            stack.append(new)
        elif tok == ")":
            stack.pop()
        elif tok[0] == '"':
            stack[-1].append(_unquote(tok))
        elif _NUMBER.match(tok):
            stack[-1].append(float(tok) if any(c in tok for c in ".eE") else int(tok))
        else:
            stack[-1].append(Sym(tok))
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("unbalanced parentheses")
    return stack[0][0]


def _atom(x) -> str:
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, str):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, float):
        s = f"{x:.6f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(x)


def dump(node, depth: int = 0) -> str:
    if not isinstance(node, list):
        return _atom(node)
    flat = "(" + " ".join(dump(c) for c in node) + ")"
    if len(flat) <= 100 and all(not isinstance(c, list) or not any(isinstance(g, list) for g in c) for c in node):
        return flat
    pad = "\t" * (depth + 1)
    head = [dump(c) for c in node if not isinstance(c, list)]
    body = [pad + dump(c, depth + 1) for c in node if isinstance(c, list)]
    return "(" + " ".join(head) + "\n" + "\n".join(body) + "\n" + "\t" * depth + ")"


def find(node: list, name: str) -> list | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == name:
            return c
    return None


def find_all(node: list, name: str) -> list[list]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]


def S(*items) -> list:
    """Build a list, turning the first item into a keyword."""
    return [Sym(items[0]), *items[1:]]
