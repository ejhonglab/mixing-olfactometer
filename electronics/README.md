# Driver board

One board outside the rig that does what the MIC2981 boards, the Arduino Mega,
the selector's Arduino and the stepper drivers do now, on one USB cable. It is
a KiCad 10 project in [olf_driver/](olf_driver/), with the files to order it
from JLCPCB in [olf_driver/fab/](olf_driver/fab/).

**It has not been made or tested, and no person has reviewed it.** The
schematics, the placement and the tracks are written by the scripts in
[gen/](gen/). KiCad's own checks pass: no electrical rule violations, no design
rule violations, nothing unconnected, and the board matches the schematics. That
shows it is consistent, not that it is right. Read "Before ordering" first.

![The board as KiCad draws it with its parts](../docs/driver_board_3d.png)

KiCad's library has no 3D model for the USB socket, the fuse clips, the
self-resetting fuses and the two buttons, so those are missing from the picture
above, and the stepper modules are not plugged in.

![The copper: top in red, bottom in blue](../docs/driver_board.png)

## What is on it

| | |
|---|---|
| Valve controller | ATmega2560, wired and numbered as an Arduino Mega 2560, so the [olfactometer](https://github.com/tom-f-oconnell/olfactometer) firmware and its configs work unchanged |
| 24 valve outputs | Three TBD62783A drivers (what replaced the MIC2981): each output switches the valve supply onto its valve, and the valves share GND, as now. One LED per output |
| Selector controller | ATmega328P, wired as an Arduino Nano, for [control/firmware/selector](../control/firmware/selector) |
| 3 stepper sockets | For TMC2209 "StepStick" modules, each with an encoder input. The firmware handles two selectors so far |
| 2 pressure inputs | For the 0.5 to 4.5 V sensor (SSI P51), on Arduino pins A0 and A1 |
| USB | One cable, four serial ports (FT4232H): valve controller, selector controller, RS-232, RS-485 |
| Flow controllers | Four terminals that share the RS-232 port and carry the supply, like a multi-drop box. **Not checked against your flow controllers yet** |
| Trigger signals | Arduino pins 20 (the firmware's timing input), 21, 18 and 19, on a connector that is not fitted |

It is 160 x 120 mm with four M3 holes, 151 x 111 mm apart. A DIN-rail clip for
those holes is not designed yet.

## Power

* **One supply, 12 to 24 V DC, the voltage of the valves.** It feeds the
  valves, the steppers and the flow controllers' terminals, through a 5 A fuse.
  A TMC2209 module takes 28 V at most.
* **12 V valves work the same way**: feed the board 12 V. Nothing else changes.
  To run the valves from a different voltage than the steppers, cut the bridge
  JP1 and feed them at "VALVE SUPPLY" (connector not fitted).
* **USB powers both controllers, the sensors and the encoders.** So the
  sensors see the same 5 V that the controllers measure against.
* With the supply on and USB unplugged, every valve is off and every stepper
  driver is disabled.

## Connectors

All but USB and the valves are pluggable screw terminals (3.81 mm; the supply
5.08 mm). The pins are printed on the board.

| Connector | Pins |
|---|---|
| 12-24 V IN | +, GND |
| VALVES 1-6, 7-12, 13-18, 19-24 (DB9 sockets) | pins 1 to 6: the six valves, in order. Pins 7 to 9 and the shell: GND, for the valves' other wires |
| SELECTOR 1 to 3 | 1A, 1B (one motor coil), 2A, 2B (the other), GND (shield), 5V, ENC, GND (the encoder) |
| PRESSURE 1, 2 | 5V, IN, GND |
| MFC 1 to 4 | V+ (the supply, each through its own 1.1 A self-resetting fuse), GND, TX (to the controller's RX), RX (from its TX) |
| RS-485 | A, B, GND |
| TRIGGER | GND, D20, D21, D18, D19, 5V |

### Arduino pins

| Valve output | 1 to 17 | 18 to 24 |
|---|---|---|
| Arduino Mega pin | 37 to 53 | 2 to 8 |

Outputs 1 to 18 are the pins the 18-valve rig uses now (37 to 53, and 2).
Pin 13 has an LED, as on a Mega.

| Selector | STEP | DIR | EN (low is on) | Encoder |
|---|---|---|---|---|
| 1 | D2 | D3 | D4 | A0 |
| 2 | D5 | D6 | D7 | A1 |
| 3 | D8 | D9 | D10 | A2 |

The first two are the pins the selector firmware uses already.

### Stepper modules

Plug each module in with its EN pin at the corner marked EN. With the bridges
as made, a TMC2209 runs at 8 microsteps, which is what the firmware expects.
Set the motor current with the module's trimmer. For an A4988 or DRV8825, open
the bridge from the sixth pin to GND and close the one next to it.

## The serial ports

| Port | Linux name ends in | What |
|---|---|---|
| A | `-if00-port0` | Valve controller. Upload and run as an Arduino Mega 2560 |
| B | `-if01-port0` | Selector controller, as an Arduino Nano |
| C | `-if02-port0` | RS-232, to the MFC terminals |
| D | `-if03-port0` | RS-485. It only transmits after TXDEN is turned on in the settings memory |

On Linux they are under `/dev/serial/by-id/`. On Windows they are four COM
ports in this order.

```sh
olf -p /dev/serial/by-id/usb-FTDI_Quad_RS232-HS-if00-port0 -f arduino:avr:mega -u config.yaml
arduino-cli compile --upload --fqbn arduino:avr:nano -p /dev/serial/by-id/usb-FTDI_Quad_RS232-HS-if01-port0 control/firmware/selector
```

`olf` finds a real Arduino Mega by its USB name. This board has a different
one, so it needs `-p` and `-f`.

With two boards on one computer, give each a serial number with FTDI's FT_PROG
(or `ftdi_eeprom`), which writes the settings memory on the board. Until then
both have the same names.

## Bootloaders, once per board

JLCPCB fits blank chips. [flash_bootloaders.sh](flash_bootloaders.sh) burns
both bootloaders with an Arduino you already have (Uno, Nano or Mega) as the
programmer. It prints the six wires to connect, and runs `arduino-cli`:

```sh
electronics/flash_bootloaders.sh /dev/ttyACM0 programmer arduino:avr:uno   # once: make that Uno a programmer
electronics/flash_bootloaders.sh /dev/ttyACM0                              # then both controllers of a board
```

It has not been run on hardware. The commands and fuses are those of the
Arduino Mega 2560 and the Arduino Nano (new bootloader).

## Before ordering

Things the checks cannot show, most important first:

1. **Have someone who lays out boards look at it in KiCad**, the tracks most
   of all. They are laid by an autorouter,
   [Freerouting](https://github.com/freerouting/freerouting), which keeps
   widths and gaps and knows nothing else about the circuit. The tracks I
   would lay again by hand are the short ones that matter: the three crystals'
   (8 to 18 mm, two of the six with two vias) and USB's two (22 and 25 mm,
   with one and two vias, not laid as a pair). They will probably work as they
   are; they are not good practice. The 5 V and 3.3 V tracks are 0.4 mm wide
   where that fits and 0.2 mm elsewhere, which is most of their length.
2. **Through-hole parts against their data sheets.** The footprints are
   KiCad's standard ones; I did not compare them with the parts in
   `fab/by_hand.csv`. Check the fuse clips (two pins 5 mm apart, 20 mm between
   clips), the DB9 sockets (how far they overhang the edge) and the USB socket.
3. **JLCPCB's placement preview.** Their rotation of a few packages differs
   from KiCad's; turn those parts in the preview until pin 1 is right.
4. **The 74AHCT125** (U4, C36365): I could not read whether JLCPCB stocks it.
   Every other number in the parts list was read from jlcpcb.com on 2026-12-16.
5. **Your flow controllers**: see below.

## Ordering

* Board: upload `fab/gerber_jlcpcb.zip`. Four layers, 1.6 mm, 160 x 120 mm.
* Assembly, top side: `fab/bom_jlcpcb.csv` and `fab/cpl_jlcpcb.csv`. 183 parts
  of 33 kinds. The chips come to roughly $35 a board (ATmega2560 $12.70,
  FT4232HL $13.46). Nine kinds are "extended" parts, at about $3 each per order.
  I did not get a quote for the boards or the assembly.
* By hand, or by JLCPCB as through-hole work: the connectors, the fuse clips,
  the socket strips for the stepper modules and the two programming headers,
  in `fab/by_hand.csv`. Also buy the plugs for the terminals (Kangnex
  15EDGK-3.81 in 3, 4 and 8 pins, 2EDGK-5.08 in 2 pins), DB9 cables, a 5 A slow
  5 x 20 mm fuse and the stepper modules.

## Flow controllers: still open

The MFC terminals are generic: supply, GND, and one RS-232 line shared by all
four. Before using them:

* **Tell me the controllers' model, connector and whether they speak RS-232 or
  RS-485**, so that I can check the pins and say which cable to use.
* The olfactometer software looks for flow controllers on every serial port of
  a known USB adapter. On this board two of the four ports are the
  controllers, so it has to be told the port, or changed to pick port C.

## Limits

* A valve output shorted to GND can destroy its driver: the drivers have no
  protection of their own, as the MIC2981 has none. A self-resetting fuse per
  driver (1.1 A) limits what follows.
* The valve controller's programming pins are also valve outputs 14 to 16.
  Switch the supply off while burning its bootloader.
* It has the same 8 KB of memory as a Mega. The firmware's limit on the length
  of a pin sequence is a constant, though (`PinSequence.pin_groups
  max_count:80` in `olf.options`), far below what 8 KB holds. Raising it may be
  all that is needed. I have not tried that.

## Changing it

The KiCad project is a normal one: open `olf_driver/olf_driver.kicad_pro` and
edit. `./build.sh` writes it anew from `gen/` and overwrites such edits, so use
one way or the other.

| | |
|---|---|
| `gen/circuit.py` | The circuit, and where the main parts go on the board |
| `gen/parts.py` | Symbols, footprints and JLCPCB numbers |
| `gen/schematic.py`, `gen/layout.py` | Write the schematics, place the parts |
| `gen/route.py` | Adds the tracks, with Freerouting. Each build gives slightly different tracks |
| `get_freerouting.sh` | Downloads Freerouting 2.6.0 (64-bit Linux, 94 MB) into `tools/`, once |
| `gen/legend.py` | What is printed on the board |
| `gen/fab.py` | The parts lists for JLCPCB |
| `build.sh` | All of it, with KiCad's checks. About two minutes |
| `render.sh` | The two pictures above, from the built board |

`fab/schematic.pdf` has the schematics for reading without KiCad. Every pin
ends in a named label there, rather than in drawn wires.
