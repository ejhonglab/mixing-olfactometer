#!/bin/bash
# Burn the Arduino bootloaders onto a new driver board, with an Arduino you
# already have as the programmer.  Needed once per board: JLCPCB fits blank
# chips.  After this, both controllers take firmware over the board's own USB,
# as an Arduino Mega 2560 and an Arduino Nano do.
#
#   electronics/flash_bootloaders.sh /dev/ttyACM0            # both controllers
#   electronics/flash_bootloaders.sh /dev/ttyACM0 valves     # only the ATmega2560
#   electronics/flash_bootloaders.sh /dev/ttyACM0 selector   # only the ATmega328P
#   electronics/flash_bootloaders.sh /dev/ttyACM0 programmer arduino:avr:uno
#       first: turn the Arduino on that port (here an Uno) into the programmer
#
# The port is always that of the programmer, not of the driver board.
# Needs arduino-cli (https://arduino.github.io/arduino-cli/).
set -euo pipefail

port="${1:?give the serial port of the programmer Arduino, such as /dev/ttyACM0 or COM5}"
what="${2:-both}"
sketch_url="https://raw.githubusercontent.com/arduino/arduino-examples/main/examples/11.ArduinoISP/ArduinoISP/ArduinoISP.ino"

command -v arduino-cli >/dev/null || { echo "arduino-cli is not installed" >&2; exit 1; }
arduino-cli core list | grep -q '^arduino:avr' || arduino-cli core install arduino:avr

wires() {
    cat <<EOF

Connect the programmer to the 6-pin header marked "ISP $1" on the board.
Pin 1 has the square pad; seen from above with pin 1 at the top left:

      1 MISO   2 +5V (leave open)
      3 SCK    4 MOSI
      5 RESET  6 GND

    header pin    Uno or Nano    Mega 2560
    1 MISO        12             50
    3 SCK         13             52
    4 MOSI        11             51
    5 RESET       10             10
    6 GND         GND            GND

* Plug in the board's own USB cable: it powers the chip. Leave header pin 2 open.
* SWITCH OFF THE 12-24 V SUPPLY. The valve controller's programming pins are
  also valve outputs 14 to 16, and those valves would click.
* On the programmer, put a 10 uF capacitor from RESET (+) to GND (-), so that
  it does not reset itself. Not needed while turning it into the programmer.

EOF
    read -r -p "Press Enter when it is connected, or Ctrl-C to stop. "
}

burn() {  # name on the board, fully qualified board name
    wires "$1"
    arduino-cli burn-bootloader -b "$2" -P arduinoasisp -p "$port"
    echo "Bootloader of the $1 controller is in."
}

case "$what" in
programmer)
    board="${3:?give the board the programmer is, such as arduino:avr:uno, arduino:avr:nano or arduino:avr:mega}"
    tmp="$(mktemp -d)"
    mkdir "$tmp/ArduinoISP"
    curl -fsSL "$sketch_url" -o "$tmp/ArduinoISP/ArduinoISP.ino"
    arduino-cli compile --upload -b "$board" -p "$port" "$tmp/ArduinoISP"
    rm -r "$tmp"
    echo "The Arduino on $port is now a programmer. Add the capacitor on its RESET before the next step."
    ;;
valves) burn VALVES arduino:avr:mega:cpu=atmega2560 ;;
selector) burn SELECTOR arduino:avr:nano:cpu=atmega328 ;;
both)
    burn VALVES arduino:avr:mega:cpu=atmega2560
    burn SELECTOR arduino:avr:nano:cpu=atmega328
    ;;
*)
    echo "second argument: valves, selector, both or programmer" >&2
    exit 1
    ;;
esac

cat <<EOF

Now unplug the programmer. The board's USB cable gives four serial ports:
the first is the valve controller (an Arduino Mega 2560) and the second the
selector controller (an Arduino Nano). On Linux:

    ls /dev/serial/by-id/ | grep FTDI      # ...-if00-port0 and ...-if01-port0

If not done yet, write its USB settings (electronics/write_usb_settings.sh).

See electronics/README.md for uploading the firmware. olf-setup-board, of
the olfactometer app, does the USB settings, the bootloaders and the firmware
of both chips in one step.
EOF
