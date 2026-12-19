#!/bin/bash
# Rebuild the driver board from electronics/gen: schematics, placement,
# tracks, checks and the files for JLCPCB.  About two minutes.
#
# Needs KiCad 10.  Set KICAD_ROOT if kicad-cli is not on the PATH, for example
# to an unpacked AppImage (the folder that has bin/ and share/kicad/).
# The tracks are laid by Freerouting: run ./get_freerouting.sh once, or set
# FREEROUTING to its launcher or .jar file.
#
# The result in olf_driver/ is a normal KiCad project.  If you change it in
# KiCad, do not run this again: it writes every file anew.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [ -n "${KICAD_ROOT:-}" ]; then
    cli="$KICAD_ROOT/bin/kicad-cli"; kpy="$KICAD_ROOT/bin/python3.11"; share="$KICAD_ROOT/share/kicad"
else
    cli="$(command -v kicad-cli)"; kpy="${KICAD_PYTHON:-python3}"; share="${KICAD_SHARE:-/usr/share/kicad}"
fi
export KICAD_SHARE="$share"
export KICAD10_SYMBOL_DIR="${KICAD10_SYMBOL_DIR:-$share/symbols}"
export KICAD10_FOOTPRINT_DIR="${KICAD10_FOOTPRINT_DIR:-$share/footprints}"
# Settings of KiCad for this build alone, with the standard libraries listed,
# whatever is or is not set up for KiCad on this computer.
if [ -z "${KICAD_CONFIG_HOME:-}" ]; then
    export KICAD_CONFIG_HOME="$here/tools/kicad_config"
    cfg="$KICAD_CONFIG_HOME/$("$cli" version | cut -d. -f1,2)"
    mkdir -p "$cfg"
    cp "$share/template/sym-lib-table" "$share/template/fp-lib-table" "$cfg/"
fi
out="$here/olf_driver"
cd "$here/gen"
python3 build.py "$out"                 # schematics and project file
python3 shapes.py "$out"                # 3D shapes of the parts KiCad has no model of
"$kpy" layout.py "$out"                 # parts on the board
"$kpy" route.py "$out"                  # tracks, by Freerouting
cd "$out"
"$cli" sch erc --severity-all --exit-code-violations -o fab/erc.rpt olf_driver.kicad_sch
"$cli" pcb drc --schematic-parity --severity-all --exit-code-violations -o fab/drc.rpt olf_driver.kicad_pcb
rm -rf fab/gerber && mkdir -p fab/gerber
"$cli" pcb export gerbers -o fab/gerber/ --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts olf_driver.kicad_pcb
"$cli" pcb export drill -o fab/gerber/ --format excellon --excellon-units mm olf_driver.kicad_pcb
"$cli" pcb export pos -o fab/pos_kicad.csv --format csv --units mm --side front olf_driver.kicad_pcb
"$cli" sch export pdf -o fab/schematic.pdf olf_driver.kicad_sch
(cd fab && rm -f gerber_jlcpcb.zip && zip -q -j gerber_jlcpcb.zip gerber/*)
cd "$here/gen" && python3 fab.py "$out"
