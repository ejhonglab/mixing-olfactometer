#!/usr/bin/env python3
"""Build the selector and stage firmware into control/firmware/prebuilt.

For each sketch, writes ``<sketch>-<hash>.hex`` (without bootloader), where
the hash is that of its sources (firmware_hash.py), which is also compiled
in, and the firmware reports as ``src=``. Older hex files of the sketch are
deleted, and ``manifest.json`` says which file is current. A sketch whose hex
for its current hash exists is not built again. Needs arduino-cli with
arduino:avr installed. The olfactometer app uploads these without arduino-cli.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from firmware_hash import FIRMWARE, FQBN, SKETCHES, source_hash  # noqa: E402

PREBUILT = FIRMWARE / "prebuilt"


def compile_sketch(sketch_dir: Path, digest: str, out_dir: Path, arduino_cli: str = "arduino-cli") -> Path:
    """Compile with SOURCE_HASH defined; the path of the hex without bootloader."""
    subprocess.run(
        [arduino_cli, "compile", "--fqbn", FQBN, "--build-property", f"build.extra_flags=-DSOURCE_HASH={digest}", "--output-dir", str(out_dir), str(sketch_dir)],
        check=True,
    )
    return out_dir / f"{sketch_dir.name}.ino.hex"


def build(firmware: Path = FIRMWARE, prebuilt: Path = PREBUILT, compile=compile_sketch) -> dict[str, str]:
    """Build what is not current; the manifest written."""
    prebuilt.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for sketch in SKETCHES:
        digest = source_hash(firmware / sketch)
        name = f"{sketch}-{digest}.hex"
        if not (prebuilt / name).exists():
            with tempfile.TemporaryDirectory() as tmp:
                hex_file = compile(firmware / sketch, digest, Path(tmp))
                shutil.copyfile(hex_file, prebuilt / name)
        for old in prebuilt.glob(f"{sketch}-*.hex"):
            if old.name != name:
                old.unlink()
        manifest[sketch] = name
    (prebuilt / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--arduino-cli", default=os.environ.get("ARDUINO_CLI", "arduino-cli"), help="the arduino-cli to run")
    args = ap.parse_args(argv)
    manifest = build(compile=lambda d, h, o: compile_sketch(d, h, o, args.arduino_cli))
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
