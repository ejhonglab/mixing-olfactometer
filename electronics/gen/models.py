"""Fetch the 3D models that the board's footprints name, for ``render.sh``.

``models.py BOARD FOLDER`` downloads into FOLDER, from KiCad's library of 3D
models (https://gitlab.com/kicad/libraries/kicad-packages3D), every model the
board uses that is not there yet.  The parts that library has no model of
have shapes of the board's own instead (``shapes.py``), which need no
download.  Any Python 3.
"""

import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SOURCE = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/"


def fetch(board: Path, folder: Path) -> None:
    names = sorted(set(re.findall(r'\(model "\$\{KICAD\d+_3DMODEL_DIR\}/([^"]*)"', board.read_text())))
    missing = []
    for name in names:
        file = folder / name
        if file.is_file():
            continue
        try:
            request = urllib.request.Request(SOURCE + urllib.parse.quote(name), headers={"User-Agent": "curl/8"})
            data = urllib.request.urlopen(request, timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            missing.append(name)
            continue
        if not data.startswith(b"ISO-10303"):
            raise SystemExit(f"{name}: what came is not a STEP file")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    print(f"{len(names) - len(missing)} of {len(names)} models; not in KiCad's library: " + (", ".join(Path(m).stem for m in missing) or "none"))


if __name__ == "__main__":
    fetch(Path(sys.argv[1]), Path(sys.argv[2]))
