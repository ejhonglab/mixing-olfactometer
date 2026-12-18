"""Add the tracks, with Freerouting.  Run with KiCad's Python, after ``layout.py``.

The board goes out as a Specctra file, Freerouting (an autorouter that KiCad
users have long used, https://github.com/freerouting/freerouting) lays the
tracks on the two outer layers, and what it returns is read back in.  GND and
the supply have an inner layer each; Freerouting gives their pads vias.

Freerouting is found through FREEROUTING (its launcher, or its .jar file), in
``../tools/freerouting`` where ``get_freerouting.sh`` puts it, or on the PATH.
It runs without a window, serves nothing and sends no usage data.

Each build lays the tracks a little differently (lengths and the number of
vias change by a few percent): layout.py writes the parts in another order
every time, and Freerouting's result depends on that order.  KiCad's design
rule check is the judge of each result, not this file, which only refuses one
where a track that carries current came out narrow.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "tools"
PASSES = 100
MARGIN = 10  # micrometres, added to every clearance Freerouting is given
WIDE = ("Feed", "Power", "Input")  # classes whose tracks carry current: none may come out narrower


def freerouting() -> list[str]:
    for found in (os.environ.get("FREEROUTING"), TOOLS / "freerouting" / "bin" / "freerouting", shutil.which("freerouting")):
        if found and Path(found).is_file():
            return ["java", "-jar", str(found)] if str(found).endswith(".jar") else [str(found)]
    raise SystemExit("Freerouting not found: run electronics/get_freerouting.sh, or set FREEROUTING to its launcher or .jar file")


def route(folder: Path, name: str, work: Path) -> Path:
    """Run Freerouting on the Specctra file in ``work``.  Returns the session file it wrote."""
    ses = work / f"{name}.ses"
    ses.unlink(missing_ok=True)
    args = [
        "--gui.enabled=false",
        "--api_server.enabled=false",
        "--usage_and_diagnostic_data.disable_analytics=true",
        f"--user_data_path={work / 'freerouting'}",
        # the project and the board tell it what a Specctra file cannot: the narrowest track, and how the planes join their pads
        "-de", "+".join(str(f) for f in (work / f"{name}.dsn", folder / f"{name}.kicad_pro", folder / f"{name}.kicad_pcb")),
        "-do", str(ses),
        "--router.layers.routable=true,false,false,true",  # the inner layers stay whole
        f"--router.autorouter.max_passes={PASSES}",
        "--router.autorouter.priority_net_classes=Short,Input,Power,Feed",  # first, while the straight and the wide ways are free
        *shlex.split(os.environ.get("FREEROUTING_ARGS", "")),
    ]
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env["JAVA_TOOL_OPTIONS"] = (env.get("JAVA_TOOL_OPTIONS", "") + " -Djava.awt.headless=true").strip()
    log = work / "freerouting.log"
    with log.open("w") as out:
        done = subprocess.run(freerouting() + args, stdout=out, stderr=subprocess.STDOUT, env=env)
    lines = log.read_text().splitlines()
    for line in lines:
        if "stage completed" in line or "Step slide" in line:
            print("  " + line.split("] ", 1)[-1][:150])
    if done.returncode or not ses.is_file():
        raise SystemExit(f"Freerouting failed; see {log}\n" + "\n".join(lines[-5:]))
    return ses


def report(board, folder: Path, name: str) -> list[str]:
    """Print what was laid.  Returns what is wrong with it."""
    pro = json.loads((folder / f"{name}.kicad_pro").read_text())["net_settings"]
    cls = {p["pattern"]: p["netclass"] for p in pro["netclass_patterns"]}
    want = {c["name"]: c["track_width"] for c in pro["classes"]}
    length, vias, thin = Counter(), Counter(), defaultdict(float)
    for t in board.GetTracks():
        net = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            vias[net] += 1
            continue
        mm = pcbnew.ToMM(t.GetLength())
        length[net] += mm
        if pcbnew.ToMM(t.GetWidth()) < want[cls.get(net, "Default")] - 1e-6:
            thin[net] += mm
    print(f"{sum(length.values()):.0f} mm of track, {sum(vias.values())} vias")
    for net in sorted(n for n in length if cls.get(n) == "Short"):
        print(f"  {net.split('/')[-1]}: {length[net]:.1f} mm, {vias[net]} vias")
    by_class = defaultdict(list)
    for net, mm in thin.items():
        by_class[cls.get(net, "Default")].append(f"{net.split('/')[-1]} {mm:.0f} mm")
    for c, nets in sorted(by_class.items()):
        print(f"  narrower than the {want[c]} mm of class {c}: " + ", ".join(sorted(nets)))
    board.BuildConnectivity()
    bad = [f"class {c} has narrow tracks: " + ", ".join(sorted(by_class[c])) for c in WIDE if c in by_class]
    open_ = board.GetConnectivity().GetUnconnectedCount(True)
    if open_:
        bad.append(f"{open_} joins not made")
    return bad


def main(folder: Path, name: str = "olf_driver") -> None:
    pcb = folder / f"{name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    if board.GetTracks():
        raise SystemExit("this board has tracks already: run layout.py first")
    work = TOOLS / "work"
    work.mkdir(parents=True, exist_ok=True)
    dsn = work / f"{name}.dsn"
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit(f"could not write {dsn}")
    # Freerouting takes a rounded pad for a slightly smaller shape than KiCad does, and a track
    # passed one 0.0025 mm too close.  Ask it for that much more than KiCad will check, and some.
    text, n = re.subn(r"\(clearance (\d+)\)", lambda m: f"(clearance {int(m.group(1)) + MARGIN})", dsn.read_text())
    if not n:
        raise SystemExit(f"{dsn}: no clearances found to widen")
    dsn.write_text(text)
    ses = route(folder, name, work)
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise SystemExit(f"could not read {ses}")
    # Freerouting now and then returns a track of no length, which joins nothing and which KiCad reports as a loose end
    empty = [t for t in board.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetStart() == t.GetEnd()]
    for t in empty:
        board.Remove(t)
    if empty:
        print(f"  {len(empty)} tracks of no length removed")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    bad = report(board, folder, name)
    pcbnew.SaveBoard(str(pcb), board)
    if bad:
        raise SystemExit("\n".join("PROBLEM: " + b for b in bad))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "../olf_driver"))
