"""Write a copy of the board as JLCPCB delivers it, for ``render.sh`` to draw:
without the 3D models of the parts that are soldered by hand.

``bare.py BOARD COPY``.  A part that is soldered by hand is one that
``layout.py`` left out of the placement file and that is fitted.  Any Python 3.
"""

import re
import sys
from pathlib import Path


def blocks(text: str, head: str, start: int = 0, end: int | None = None):
    """Where each ``(head ...)`` begins and ends in a KiCad file, brackets inside quotes not counted."""
    end = len(text) if end is None else end
    i = start
    while True:
        i = text.find("(" + head, i, end)
        if i < 0:
            return
        if text[i + len(head) + 1] not in " \t\n":  # a longer word that begins the same
            i += 1
            continue
        depth, j, quoted = 0, i, False
        while True:
            c = text[j]
            if quoted:
                j += c == "\\"
                quoted = c != '"'
            elif c == '"':
                quoted = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if not depth:
                    break
            j += 1
        yield i, j + 1
        i = j + 1


def bare(text: str) -> tuple[str, list[str]]:
    out, last, gone = [], 0, []
    for a, b in blocks(text, "footprint"):
        fp = text[a:b]
        attr = re.search(r"\(attr ([^)]*)\)", fp)
        words = attr.group(1).split() if attr else []
        if "exclude_from_pos_files" not in words or "dnp" in words:
            continue
        models = list(blocks(fp, "model"))
        if not models:
            continue
        gone.append(re.search(r'\(property "Reference" "([^"]*)"', fp).group(1))
        for m, n in reversed(models):
            fp = fp[:m] + fp[n:]
        out += [text[last:a], fp]
        last = b
    return "".join(out) + text[last:], gone


if __name__ == "__main__":
    text, gone = bare(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(text)
    print(f"without the {len(gone)} parts that are soldered by hand: " + " ".join(sorted(gone, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0)))))
