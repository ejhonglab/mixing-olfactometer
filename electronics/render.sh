#!/bin/bash
# Draw the pictures of the board in docs/, by KiCad's 3D view:
# driver_board_from_jlc.png, as JLCPCB delivers it, and driver_board_3d.png,
# with the parts that are then soldered by hand.  And driver_board.png, its
# copper.  Run it after build.sh.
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
view=(--quality high --width 1800 --height 1350 --background opaque --perspective --rotate '-35,0,-20' --zoom 0.95 --pan '0,1,0')
"$cli" pcb render "${view[@]}" -o "$here/../docs/driver_board_3d.png" "$board"
# the same view of a copy without the parts that are soldered by hand; it lies beside the board, where its shapes are
python3 "$here/gen/bare.py" "$board" "$here/olf_driver/from_jlc.kicad_pcb"
"$cli" pcb render "${view[@]}" -o "$here/../docs/driver_board_from_jlc.png" "$here/olf_driver/from_jlc.kicad_pcb"
rm -f "$here"/olf_driver/from_jlc.*
# and the copper: top in red, bottom in blue (needs ImageMagick)
tmp="$(mktemp -d)"
"$cli" pcb export svg --layers "B.Cu,F.Cu,F.Silkscreen,Edge.Cuts" --mode-single --page-size-mode 2 \
    --exclude-drawing-sheet -o "$tmp/board.svg" "$board"
convert -density 330 -background white -flatten "$tmp/board.svg" -colors 64 "PNG8:$here/../docs/driver_board.png"
rm -rf "$tmp" "$here"/olf_driver/*.kicad_prl
