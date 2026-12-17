#!/bin/bash
# Draw the pictures of the board in docs/: driver_board_3d.png, with its parts,
# by KiCad's 3D view, and driver_board.png, its copper.  Run it after build.sh.
#
# Needs KiCad 10, found as in build.sh.  The 3D models of the parts are taken
# from KICAD10_3DMODEL_DIR if that is set; otherwise the ones this board uses
# are downloaded from KiCad's library into tools/3dmodels/ (6 MB, not in git).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
if [ -n "${KICAD_ROOT:-}" ]; then
    cli="$KICAD_ROOT/bin/kicad-cli"; share="$KICAD_ROOT/share/kicad"
else
    cli="$(command -v kicad-cli)"; share="${KICAD_SHARE:-/usr/share/kicad}"
fi
export KICAD_CONFIG_HOME="${KICAD_CONFIG_HOME:-$here/tools/kicad_config}"
export KICAD10_FOOTPRINT_DIR="${KICAD10_FOOTPRINT_DIR:-$share/footprints}"
board="$here/olf_driver/olf_driver.kicad_pcb"
if [ -z "${KICAD10_3DMODEL_DIR:-}" ]; then
    export KICAD10_3DMODEL_DIR="$here/tools/3dmodels"
    python3 "$here/gen/models.py" "$board" "$KICAD10_3DMODEL_DIR"
fi
"$cli" pcb render --quality high --width 1800 --height 1350 --background opaque --perspective \
    --rotate '-35,0,-20' --zoom 0.95 --pan '0,1,0' -o "$here/../docs/driver_board_3d.png" "$board"
# and the copper: top in red, bottom in blue (needs ImageMagick)
tmp="$(mktemp -d)"
"$cli" pcb export svg --layers "B.Cu,F.Cu,F.Silkscreen,Edge.Cuts" --mode-single --page-size-mode 2 \
    --exclude-drawing-sheet -o "$tmp/board.svg" "$board"
convert -density 330 -background white -flatten "$tmp/board.svg" -colors 64 "PNG8:$here/../docs/driver_board.png"
rm -rf "$tmp" "$here"/olf_driver/*.kicad_prl
