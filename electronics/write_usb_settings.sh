#!/bin/bash
# Write the settings memory of a new driver board's USB chip (FT4232H): its
# serial number, OLF and 4 digits, by which olf finds the board (and tells it
# from 4-port RS-232 adapters with the same chip), and TXDEN for the RS-485
# port (D). Once per board. Linux only: on Windows, use FT_PROG (see
# electronics/README.md).
#
#   electronics/write_usb_settings.sh 1     # serial number OLF0001
#
# Give each board its own number. Only the board's USB cable is needed.
# Needs ftdi_eeprom (Debian / Ubuntu: sudo apt install ftdi-eeprom).
set -euo pipefail

n="${1:?give the board its number, such as 1 (serial number OLF0001)}"
serial="$(printf 'OLF%04d' "$((10#$n))")"

command -v ftdi_eeprom >/dev/null || {
    echo "ftdi_eeprom is not installed (Debian / Ubuntu: sudo apt install ftdi-eeprom)" >&2
    exit 1
}

# FT4232H chips with no serial number yet (a new board), or one already
# starting with OLF (to renumber a board). Others, such as RS-232 adapters, are
# left alone.
found=()
for d in /sys/bus/usb/devices/*; do
    [ -f "$d/idVendor" ] || continue
    [ "$(cat "$d/idVendor"):$(cat "$d/idProduct")" = "0403:6011" ] || continue
    s="$(cat "$d/serial" 2>/dev/null || true)"
    case "$s" in
    ""|OLF*) found+=("$(printf '%03d/%03d' "$(cat "$d/busnum")" "$(cat "$d/devnum")") ${s:-(none)}") ;;
    esac
done

if [ "${#found[@]}" -ne 1 ]; then
    echo "Found ${#found[@]} FT4232H chips with no serial number or one starting with OLF." >&2
    echo "Plug in only the one board to set up." >&2
    printf '  USB bus/device %s\n' "${found[@]}" >&2
    exit 1
fi
dev="${found[0]%% *}"
old="${found[0]#* }"

conf="$(mktemp -d)"
trap 'rm -r "$conf"' EXIT
# Manufacturer and product are the chip's defaults, so only the serial number
# is added to the names under /dev/serial/by-id/.
cat > "$conf/board.conf" <<EOF
vendor_id=0x0403
product_id=0x6011
manufacturer="FTDI"
product="Quad RS232-HS"
serial="$serial"
use_serial=true
eeprom_type=0x56
self_powered=false
max_power=500
remote_wakeup=false
cha_vcp=true
chb_vcp=true
chc_vcp=true
chd_vcp=true
chd_rs485=true
filename="$conf/board.bin"
EOF

echo "Board at USB bus/device $dev, serial number $old -> $serial, and TXDEN on for port D."
read -r -p "Press Enter to write it, or Ctrl-C to stop. "
# Root, to take the chip from the serial port driver while writing.
sudo ftdi_eeprom --device "d:$dev" --flash-eeprom "$conf/board.conf"

cat <<EOF

Done. Unplug the board's USB cable and plug it back in. Then, on Linux:

    ls /dev/serial/by-id/ | grep $serial      # ...-if00-port0 to -if03-port0
EOF
