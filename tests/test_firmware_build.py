"""control/build_firmware.py, the source hash, and how select_set.py checks the firmware it talks to."""

import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

CONTROL = Path(__file__).resolve().parent.parent / "control"


def load(name):
    spec = importlib.util.spec_from_file_location(name, CONTROL / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


firmware_hash = load("firmware_hash")
build_firmware = load("build_firmware")
select_set = load("select_set")


def sketch(root, name, text="void setup() {}\nvoid loop() {}\n", extra=None):
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.ino").write_bytes(text.encode())
    for rel, content in (extra or {}).items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(content)
    return d


def test_hash_follows_content_and_names_but_not_line_ends(tmp_path):
    a = sketch(tmp_path / "a", "selector", extra={"sub/x.h": b"int x;\n"})
    b = sketch(tmp_path / "b", "selector", "void setup() {}\r\nvoid loop() {}\r\n", extra={"sub/x.h": b"int x;\r\n"})
    h = firmware_hash.source_hash(a)
    assert len(h) == 16 and int(h, 16) >= 0
    assert firmware_hash.source_hash(b) == h
    assert firmware_hash.source_hash(a) == h  # stable
    assert firmware_hash.source_hash(a, "arduino:avr:uno") != h
    (a / "sub" / "x.h").rename(a / "sub" / "y.h")
    assert firmware_hash.source_hash(a) != h
    (a / "sub" / "y.h").write_bytes(b"int y;\n")
    assert firmware_hash.source_hash(a) != h


def test_hash_by_the_contract(tmp_path):
    import hashlib

    d = sketch(tmp_path, "stage", "x\r\ny\n", extra={"a.h": b"h"})
    expect = hashlib.sha256(b"a.h\0h\0" + b"stage.ino\0x\ny\n\0" + b"arduino:avr:nano").hexdigest()[:16]
    assert firmware_hash.source_hash(d) == expect


def test_builds_what_is_not_current_and_writes_the_manifest(tmp_path):
    firmware, prebuilt = tmp_path / "firmware", tmp_path / "firmware" / "prebuilt"
    for name in ("selector", "stage"):
        sketch(firmware, name)
    built = []

    def fake_compile(sketch_dir, digest, out_dir):
        built.append((sketch_dir.name, digest))
        hex_file = out_dir / f"{sketch_dir.name}.ino.hex"
        hex_file.write_text(f":00000001FF {digest}\n")
        return hex_file

    prebuilt.mkdir(parents=True)
    (prebuilt / "stage-0000000000000000.hex").write_text("old")
    manifest = build_firmware.build(firmware, prebuilt, fake_compile)
    h = {n: firmware_hash.source_hash(firmware / n) for n in ("selector", "stage")}
    assert manifest == {"selector": f"selector-{h['selector']}.hex", "stage": f"stage-{h['stage']}.hex"}
    text = (prebuilt / "manifest.json").read_text()
    assert text == json.dumps(manifest, indent=2, sort_keys=True) + "\n" and text.endswith("}\n")
    assert sorted(p.name for p in prebuilt.iterdir()) == sorted(["manifest.json", *manifest.values()])
    assert (prebuilt / manifest["stage"]).read_text().strip().endswith(h["stage"])
    assert len(built) == 2
    build_firmware.build(firmware, prebuilt, fake_compile)
    assert len(built) == 2  # current: nothing built
    (firmware / "stage" / "stage.ino").write_text("changed")
    manifest = build_firmware.build(firmware, prebuilt, fake_compile)
    assert len(built) == 3 and built[-1][0] == "stage"
    assert len(list(prebuilt.glob("stage-*.hex"))) == 1


def test_the_committed_prebuilt_firmware_is_listed():
    prebuilt = CONTROL / "firmware" / "prebuilt"
    manifest = json.loads((prebuilt / "manifest.json").read_text())
    assert set(manifest) == {"selector", "stage"}
    for name in manifest.values():
        assert (prebuilt / name).is_file()


class Stream:
    def __init__(self, line):
        self.out = io.BytesIO((line + "\n").encode())

    def readline(self):
        return self.out.readline()


def test_selector_checks_which_firmware_it_talks_to(capsys):
    current = firmware_hash.source_hash(CONTROL / "firmware" / "selector")
    base = "ok ready pos=- a=0.0 cal=0 n=1 fw=1"
    for line in (base, f"{base} sketch=selector src=-", f"{base} sketch=selector src={current}"):
        assert select_set.Selector(Stream(line)).ready()["fw"] == "1"
        assert capsys.readouterr().err == ""
    select_set.Selector(Stream(f"{base} sketch=selector src=0123456789abcdef")).ready()
    assert "olf-upload --second selector" in capsys.readouterr().err
    with pytest.raises(select_set.SelectorError, match="stage firmware"):
        select_set.Selector(Stream("ok ready at=- head=- fw=1 sketch=stage src=-")).ready()
