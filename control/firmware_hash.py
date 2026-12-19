"""The hash of a sketch's sources, which its firmware reports as ``src=``.

Shared by build_firmware.py, which compiles it into the firmware, and
select_set.py, which compares it with what the firmware reports.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

FQBN = "arduino:avr:nano"
SKETCHES = ("selector", "stage")
FIRMWARE = Path(__file__).resolve().parent / "firmware"


def source_hash(sketch_dir: str | Path, fqbn: str = FQBN) -> str:
    """First 16 hex digits of the sha256 of every file under ``sketch_dir``.

    Each file adds its path relative to the sketch, a NUL, its bytes with CRLF
    made LF, and a NUL, in order of path; then the board's FQBN.
    """
    root = Path(sketch_dir)
    digest = hashlib.sha256()
    files = sorted((p.relative_to(root).as_posix(), p) for p in root.rglob("*") if p.is_file())
    for rel, path in files:
        digest.update(rel.encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    digest.update(fqbn.encode())
    return digest.hexdigest()[:16]
