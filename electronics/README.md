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

![The board as JLCPCB delivers it, as KiCad draws it](../docs/driver_board_from_jlc.png)

As JLCPCB delivers it: the 183 parts it places, and bare holes for the rest.

![The same with the parts that are soldered by hand](../docs/driver_board_3d.png)

And with the 21 that are then soldered by hand (`olf_driver/fab/by_hand.csv`):
the connectors, the fuse clips, the socket strips for the stepper modules and
the two programming headers.

KiCad's library has no 3D model for the USB socket, the fuse clips, the
self-resetting fuses (of the flow controllers' ports), the two buttons and the sockets of the stepper modules.
In the pictures those five are plain blocks of the outer sizes in their data
sheets, drawn by `gen/shapes.py`: they show what stands where and how high,
and are not drawings to check a fit against. The fuse is in its clips, the
stepper modules are not plugged in, and the three connectors that are not
fitted (J2, J7, J13) are bare holes.

![The copper: top in red, bottom in blue](../docs/driver_board.png)

## What is on it

| | |
|---|---|
| Valve controller | ATmega2560, wired and numbered as an Arduino Mega 2560, so the [olfactometer](https://github.com/tom-f-oconnell/olfactometer) firmware and its configs work unchanged |
| 24 valve outputs | Three TBD62783A drivers (what replaced the MIC2981): each output switches the valve supply onto its valve, and the valves share GND, as now |
| Valve current | What all the valves draw together, on Arduino pin A2 of the valve controller, so that firmware can tell a valve that is not plugged in. The [olfactometer](https://github.com/tom-f-oconnell/olfactometer#valves-their-supply-and-fuses-driver-board) reads it, untried on a board ([below](#the-valves-current)) |
| Valve fuses | An electronic fuse in the supply of each driver, since a shorted valve or cable would otherwise destroy the driver. Its limit follows the supply, 12 or 24 V, by itself ([below](#the-valves-fuses)) |
| 4 LEDs | Supply, USB, and pin 13 of each controller. One bridge turns them all off ([below](#leds)) |
| Selector controller | ATmega328P, wired as an Arduino Nano, for [control/firmware/selector](../control/firmware/selector) |
| 2 stepper sockets | For TMC2209 "StepStick" modules, each with an encoder input: for two selectors, or for the two axes of the [stage](../septum_stage.md) that changes sets of septum vials |
| 6 sensor inputs | For switches to GND and open-collector Hall switches, each pulled up to 5 V: the stage's home and limit switches and its row sensors. Read by the [stage firmware](../control/README.md), tried only in simulation |
| 2 pressure inputs | For the 0.5 to 4.5 V sensor (SSI P51), on Arduino pins A0 and A1 |
| USB | One cable, four serial ports (FT4232H): valve controller, selector controller, RS-232, RS-485 |
| Flow controllers | Four terminals that share the RS-232 port and carry the supply, like a multi-drop box. Checked against the Alicat manual, not tried. Name the port in the hardware config ([below](#setting-the-port)) |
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

All but USB and the valves are sockets for plug-in terminal blocks (3.81 mm
pitch; the supply 5.08 mm). The wires go into the plug, so the plug decides
whether they are held by a screw or by a spring:
[which plugs to buy](#parts-to-buy-apart-from-the-board). The pins are printed
on the board.

| Connector | Pins |
|---|---|
| 12-24 V IN | +, GND |
| VALVES 1-6, 7-12, 13-18, 19-24 (DB9 sockets) | pins 1 to 6: the six valves, in order. Pins 7 to 9 and the shell: GND, for the valves' other wires |
| STEPPER 1, 2 | 1A, 1B (one motor coil), 2A, 2B (the other), GND (shield), 5V, ENC, GND (the encoder) |
| SENSORS | 5V, GND, IN1 to IN6 |
| PRESSURE 1, 2 | 5V, IN, GND |
| MFC 1 to 4 | RX (from the controller's TX), TX (to its RX), G, V+ (the supply, each through its own 1.1 A self-resetting fuse). [Wire colours](#flow-controllers) |
| RS-485 | A, B, GND |
| TRIGGER | GND, D20, D21, D18, D19, 5V |

### Arduino pins

| Valve output | 1 to 17 | 18 to 24 |
|---|---|---|
| Arduino Mega pin | 37 to 53 | 2 to 8 |

Outputs 1 to 18 are the pins the 18-valve rig uses now (37 to 53, and 2).
Pin 13 has an LED, as on a Mega, and A2 reads the valves' current. A3 and
A8 to A11 read the valves' supply and its fuses. The stage's vacuum valve, which is an
ordinary 24 V valve, is meant for output 24 (pin 8): the board needs nothing
more for it.

### The valves' current

All the valves are fed through one 0.2 ohm resistor (R21), and an amplifier
(U13, INA169) puts the voltage across it on **pin A2 of the valve
controller**: 4 V for each A. A valve that is not plugged in, or whose coil is
broken, draws nothing, so the controller can tell.

| | 24 V valves | 12 V valves |
|---|---|---|
| One valve (0.67 W, as a Clippard EV) | 28 mA: 0.11 V, 23 counts of `analogRead` | 56 mA: 0.22 V, 46 counts |
| Most the pin reads: 1.25 A | 44 valves at once | 22 valves at once |

* **The [olfactometer](https://github.com/tom-f-oconnell/olfactometer#valves-their-supply-and-fuses-driver-board) firmware reads it**, as built for this board
  (`olf` picks that build by the board's serial number): A2 just before each
  trial's valves are switched on and 5 ms after. A rise of under half a valve
  means no valve, and one far above a valve means a short. It is the sum of all valves, so it says which valve only
  when one is switched at a time.
* The reading at no current may be off by up to 4 counts (the amplifier's
  1 mV), the same before and after, so the rise is what counts. The reading
  follows the current within 1 ms. How fast a valve's current rises I did not
  measure.
* The resistor takes 0.1 V from the valves with 18 of them on.
* The fuses behind it and their resistors draw about 1.6 mA all the time,
  which is one count: the same before and after a valve is switched.
* **To do without it**, close the bridge JP15 ("NO SENSE"), which joins the
  resistor's two ends. The six parts (R21 to R23, U13, C46, C47) can then also
  be left off the order.

### The valves' fuses

A valve driver (TBD62783A) has no protection: its data sheet says that a
short to GND destroys it, and each output is rated for 0.5 A. So the supply of
each driver comes through an electronic fuse (U14 to U16, TPS26600), in the
middle of the board. It holds the current of that driver's eight outputs at a
limit, and above about twice the limit it is off within a microsecond. While
the short lasts it heats up, switches itself off, and tries again every half
second, and the driver's eight valves are without supply. It needs no
firmware.

| Supply | Limit | Eight 0.67 W valves draw | Off at once above |
|---|---|---|---|
| Above about 17 V: 24 V valves | 0.31 A | 0.22 A | 0.59 A |
| Below: 12 V valves | 0.62 A | 0.45 A | 1.17 A |

The board sets the limit by the supply's voltage: a transistor (Q4) is on
above about 17 V and holds three others (Q1 to Q3) off, which at 12 V put a
second resistor beside the first at each fuse. Driver 1 has outputs 1 to 8,
driver 2 outputs 9 to 16 and driver 3 outputs 17 to 24, so a cable of six
valves is not one fuse: valves 7 to 12 are on fuses 1 and 2.

**For other valves** the limit can be changed with a soldering iron. It is
12 / R in A, with R in kilo-ohm, for all the resistors that are in circuit at
a fuse side by side: 39 k is fitted, and at 12 V another 39 k.

* **The bridge JP17 ("LIMIT X2")**, closed, gives the double limit at 24 V
  too, at all three fuses: 0.62 A.
* **An empty place for a resistor (0603) beside each fuse**, printed "+1",
  "+2" and "+3" (R51, R56, R61), adds to that fuse's limit at either voltage:
  0.31 A with 39 k, 0.6 A with 20 k, 1 A with 12 k.

Keep the limit a third above what the driver's eight valves draw together.
The fuse itself goes to 2.2 A, but a driver's output is rated for 0.5 A: with
a limit above that, a short at one valve is still cut off within the
microsecond, and then held at more than the output is rated for until the fuse
switches itself off.

What the valve controller can read. The [olfactometer](https://github.com/tom-f-oconnell/olfactometer#valves-their-supply-and-fuses-driver-board) firmware built for this
board reads all of it, and warns about each; it has not run on a board:

| Arduino pin | |
|---|---|
| A3 | The valves' supply, a sixth of it: 24 V reads 4 V (818 counts), 12 V reads 2 V (409) |
| A8, A9, A10 | Low while the fuse of driver 1, 2, 3 limits or is off, and for a moment when the supply comes on. These pins can raise a pin-change interrupt |
| A11 | High while the double limit is on: at 12 V, or with JP17 closed |

With a fuse off, switching that driver's valves off and then on one at a time
finds the valve: the fuse trips again at the shorted one.

* A fuse takes under 0.1 V from the valves (0.15 ohm), and switches off above
  about 33 V, which the supply never is.
* Each fuse has 10 uF in front of it and 0.2 uF behind it, not the other way
  round: what is behind it empties into a short past the fuse.
* None of this is tried. The numbers are from TI's data sheet; the data sheet
  shows one resistor at the limit pin, not a second one that is switched.
  Whether a driver's output stands the microsecond at twice the limit is not
  in its data sheet.

### LEDs

The board has four: supply and USB (green, always on), and pin 13 of each
controller (yellow). The valve outputs have none. **Cut the bridge JP16
("LEDS") and all four stay dark**, for a rig where stray light matters; a blob
of solder closes it again.

The selector controller's pins, numbered as on an Arduino Nano:

| Stepper | STEP | DIR | EN (low is on) | Encoder |
|---|---|---|---|---|
| 1 | D2 | D3 | D4 | A0 |
| 2 | D5 | D6 | D7 | A1 |

These are the pins the selector firmware uses.

| Sensor input | IN1 | IN2 | IN3 | IN4 | IN5 | IN6 |
|---|---|---|---|---|---|---|
| Pin | D8 | D9 | D10 | A3 | A4 | A5 |
| Meant for, on the stage | tray home | head up | head down | row, 1 | row, 2 | row, 4 |

Each input has 10 k to 5 V at the terminal, then 1 k in series and 100 nF to
GND at the controller. So an open input reads high, and a switch or Hall
switch that closes to GND reads low. All six can be read as digital pins.

A header that is not fitted, SPARE, has what is left: 5V, A2, A6, A7, GND.
A2 is also the serial line to the stepper drivers
([below](#the-drivers-serial-line)).
A6 and A7 can only be read as analog inputs.

### Stepper modules

Plug each module in with its EN pin at the corner marked EN. With the bridges
as made, a TMC2209 runs at 8 microsteps, which is what the firmware expects.
Set the motor current with the module's trimmer. For an A4988 or DRV8825, open
the bridge from the sixth pin to GND (JP4, JP10) and the serial line's (JP6,
JP12), and close the one between them (JP5, JP11).

### The drivers' serial line

One line from the selector controller's pin A2 reaches both sockets, through
1 k, with 10 k to 5 V. A TMC2209 talks on a single wire, so the controller
sends and listens on the same pin. Over it, firmware can set a driver's
current and microsteps, read whether a motor is plugged in or the driver is
hot, and set up its stall detection. The [stage firmware](../control/README.md)
uses it to set the drivers' current and microsteps and to read their state
(not tried on a module). The selector firmware leaves the pin alone, and the
modules then run from their pins and trimmer as before.

| Bridge | Driver 1 | Driver 2 | As made | What it does |
|---|---|---|---|---|
| Serial line to the module's fifth pin | JP6 | JP12 | closed | Where a Trinamic TMC2209 SilentStepStick has its PDN_UART pin |
| Serial line to the module's fourth pin | JP7 | JP13 | open | Where a BIGTREETECH TMC2209 has it, as it comes. Close this one for such a module, and open the other |
| MS1 to 5 V | JP2 | JP8 | open | A driver's address on the line is its MS1 and MS2. Close JP8 to make driver 2 number 1, or both drivers answer as number 0 |
| MS2 to 5 V | JP3 | JP9 | open | |

* **With JP8 closed and no firmware that uses the line, driver 2 does not
  run at 8 microsteps** (at 32, by Trinamic's data sheet): MS1 is both.
  Firmware that uses the line sets the microsteps itself.
* The fourth pin has 100 k to GND. On a SilentStepStick it is SPREAD, which
  low leaves the quiet mode on.
* **A driver's DIAG pin**, which goes high at a stall, is on two extra pins
  at the end of a module and not on the socket. To use it, run a wire from
  it to a free input of SENSORS.
* Which pin is which on the modules is from their makers' pages, not from a
  module on the bench.

The stage's two motors are NEMA 17 ones rated for 1.5 to 2 A, one of them
with a 5:1 gearbox. A TMC2209 module runs such a motor at about 1 to 1.2 A
RMS, which is less than its rating and enough here, so the drivers stay as
they are. Set the trimmer for about 1 A RMS, and put the heat sink that comes
with the module on it. This is from the modules' usual ratings, not from a
test.

### Heat sinks

Only the stepper modules need one: stick the heat sink that comes with each
module on it, for a selector's motor as for the stage's. A TMC2209 at about
1 A RMS turns roughly 1 W into heat on a very small board. Leaving the motors
off between moves, as the selectors and the stage both intend, lowers it
further.

Nothing soldered to the board needs one. These are sums from the data sheets,
not measurements:

| Part | Heat at its worst | Why that is little |
|---|---|---|
| A valve driver (U7 to U9) | About 20 mW with all eight valves on at 24 V, 80 mW at 12 V | A 0.67 W valve draws 28 mA (56 mA at 12 V), through 3.25 ohm at most |
| The 3.3 V regulator (U2) | About 0.25 W | It drops 1.7 V at about 150 mA, which warms it by some 25 degrees C at the 90 degrees C per W of its data sheet |
| The resistor that measures the valves' current (R21) | About 0.3 W at 1.25 A | It is a 3 W part |
| A valve driver's fuse (U14 to U16) | About 30 mW with all eight valves on at 12 V. Some W while it holds a short at its limit | 0.15 ohm. In a short it switches itself off at 157 degrees C inside, within a fraction of a second, and tries again half a second after it has cooled |
| The controllers, the USB chip, the serial chips | Tens of mW each | |

The valve drivers' sum is for valves like the present ones. An output is rated
for 0.5 A, but eight loads of, say, 0.3 A on one driver would be over 2 W in
it, which is too much without a second look.

### Wiring the stage

The [stage](../septum_stage.md) is not built, and its
[firmware](../control/README.md) has only run in simulation. This is how the
board is meant to serve it:

| Connector | To |
|---|---|
| STEPPER 1 | The motor that moves the tray. Pins 1 to 4 are its two coils, pin 5 the cable's shield |
| STEPPER 2 | The motor that lifts the head, wired the same way |
| SENSORS, pin 1 (5V) and pin 2 (GND) | Supply of the three Hall switches, and the common wire of the three switches |
| SENSORS, IN1 | Tray home: a switch to GND |
| SENSORS, IN2 and IN3 | Head up and head down: a switch to GND each |
| SENSORS, IN4 to IN6 | Three Hall switches with open-collector outputs, which read the row under the head as a binary number from magnets on the tray |
| VALVES 19-24, pin 6 (output 24) | The vacuum valve of the wash row |

* 5 V on pin 1 comes from USB, through the board's 0.5 A self-resetting fuse.
  Three Hall switches take a few mA each.
* The encoder pins of STEPPER 1 and 2 (5V, ENC, GND) can stay open.
* Eight wires go to the sensors, which is what a network cable has.

## The serial ports

| Port | Linux name ends in | What |
|---|---|---|
| A | `-if00-port0` | Valve controller. Upload and run as an Arduino Mega 2560 |
| B | `-if01-port0` | Selector controller, as an Arduino Nano |
| C | `-if02-port0` | RS-232, to the MFC terminals |
| D | `-if03-port0` | RS-485. It only transmits after TXDEN is turned on in the settings memory |

On Linux they are under `/dev/serial/by-id/`, as
`usb-FTDI_Quad_RS232-HS_OLF0001-if00-port0` and so on for board 1 ([USB
settings](#usb-settings-once-per-board)). On Windows they are four COM ports in
this order.

```sh
olf config.yaml                  # uploads the valve controller's firmware first, if not current
olf-upload --second selector     # the selector controller's: selector or stage firmware
```

`olf-upload` uploads the selector controller's firmware from prebuilt files,
without arduino-cli ([control/README.md](../control/README.md#uploading)). For
development, `arduino-cli compile --upload --fqbn arduino:avr:nano -p
/dev/serial/by-id/usb-FTDI_Quad_RS232-HS_OLF0001-if01-port0
control/firmware/selector` still works.

`olf` finds port A of this board by itself, by its serial number (starting
with OLF), without opening any port. If an Arduino is also connected, pass `-p`
with port A. Before its USB settings are written, the board is only used with
`-p`.

## USB settings, once per board

The USB chip's settings memory holds the board's serial number, `OLF` and 4
digits, which tells `olf` it is a driver board, and turns on TXDEN for the
RS-485 port. Give each board its own number. On Linux,
[write_usb_settings.sh](write_usb_settings.sh) writes them, with `ftdi_eeprom`:

```sh
electronics/write_usb_settings.sh 1      # board 1: serial number OLF0001
```

On Windows, with FTDI's FT_PROG: scan for devices, and on the FT4232H set the
serial number (e.g. `OLF0001`, with automatic serial numbers off), the driver of
all four ports to Virtual COM Port, and port D's hardware to RS485. Then
program it. Windows gives the board new COM port numbers afterwards.

Neither has been run on hardware.

## Bootloaders, once per board

**`olf-setup-board`**, of the [olfactometer](https://github.com/tom-f-oconnell/olfactometer)
app, does this, the [USB settings](#usb-settings-once-per-board) and the
firmware of both chips in one step, without arduino-cli. The scripts here do
the same steps one at a time.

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

1. **Have someone who lays out boards look at it in KiCad.** The tracks
   that matter are laid by hand, in `gen/circuit.py`: 0.9 m of the 7.9 m of
   track, and 80 of the 395 vias. They are locked in KiCad. The rest are laid
   by an autorouter, [Freerouting](https://github.com/freerouting/freerouting),
   which keeps widths and gaps and knows nothing else about the circuit, and
   which leaves the locked ones as they are. By hand:

   | | |
   |---|---|
   | USB's two lines | Side by side on the top layer, over the GND layer, 0.3 mm wide and 0.2 mm apart: about 90 ohm by the usual formula for JLCPCB's standard four layers, not measured. Through the protection chip, with no via. 23 and 21 mm: D+ is 2.2 mm the longer, as it passes between two pins of the socket |
   | The three crystals | 3 to 6.5 mm from the chip's pins, each capacitor 2 mm from its crystal (one 4.6 mm), no via. One of the two lines passes between the crystal's pads |
   | The USB chip's supplies | A capacitor 2 to 3 mm from each of its nine supply pins, and a via into the GND layer under the chip at each GND pin. Its 1.8 V pins are joined under the chip; its 3.3 V pins are fed there on the bottom layer, by a track of their own from the regulator. The resistor of pin 6 is 2.4 mm from it |
   | The two controllers' supplies | A capacitor 2 to 4 mm from each supply pin, those of the analogue side and its reference too |
   | The valves' supply | 2 mm wide from the terminal to the fuse; 1 mm through the resistor that measures the current and on to the three drivers' fuses in the middle of the board, on the bottom layer; 0.6 mm from each fuse to its driver, in lanes beside that. Each fuse's resistors and its own ground are beside it on top. The amplifier's two lines leave the resistor's pads on the inside, apart from the tracks that carry the current |

   What I then looked at on the built board, which KiCad's checks do not
   show. Neither inner layer is cut (a row of vias can make a slot). No via
   has its hole in a pad, where it would draw the solder off the part
   (`gen/route.py` now fails the build on one); 54 vias touch the edge of
   their own pad with their ring. No part's GND pad is more than 7 mm of
   track from its via into the GND layer. The other chips' supply capacitors
   (the valve drivers', the buffer's, the RS-232 and RS-485 chips', the
   settings memory's) are 5 to 9 mm of track from their pins: these chips
   are slow. The 5 V and 3.3 V tracks are 0.3 mm wide throughout, as wide as
   the pads they begin at. The longest run of an input that is read as a
   voltage close beside another line is 10 mm. Those of the autorouter's
   numbers change a little with each build.

   What is left for a person is the autorouter's part: it is untidy, with
   more vias and longer ways than a person would lay, and carries nothing
   fast. And none of this is measured: the board is not made.
2. **Through-hole parts.** The footprints are KiCad's standard ones, drawn
   for other makers' parts than those in `fab/by_hand.csv`. I compared them
   with those parts' data sheets, and with the footprints JLCPCB's library
   (EasyEDA's) has for them: every hole is where the part's pin is, with the
   same pin number. Four kinds of holes were too small, and are now as large
   as the data sheets ask (`HOLE` in `gen/parts.py`; the changed footprints
   are in `olf_driver/olf_driver.pretty`):

   | Part | Its legs | Hole, mm | KiCad's footprint had |
   |---|---|---|---|
   | Fuse clips (C3130) | flat, 1.1 x 0.35 mm, two 4.8 +/- 0.3 mm apart | 1.4, two 5.0 mm apart | 1.05: less than the leg from corner to corner, 1.15 |
   | Socket strips for the stepper modules (C42431840) | 0.64 x 0.4 mm | 1.0 (data sheet: 1.02) | 0.8: 0.05 mm to spare |
   | Terminal blocks, 3.81 mm (C8406, C7245, C7246, C14235) | 0.8 mm wide | 1.4 (data sheet: 1.4) | 1.2 |
   | Terminal blocks, 5.08 mm (C3697) | 1 mm square | 1.6 (data sheet: 1.6) | 1.4: less than the pin from corner to corner |

   The USB socket (C720549) and the DB9 sockets (C75749) have exactly the
   holes their data sheets draw. The data sheet of the fuse clips draws no
   holes: 1.4 mm is the leg from corner to corner and 0.25 mm. How far the
   DB9 sockets overhang the edge is not checked.
3. **JLCPCB's placement preview.** JLCPCB counts a part's angle from the way
   its own footprint of that part is drawn, which for 12 chips here is not
   KiCad's way. `fab/cpl_jlcpcb.csv` has their angles: `gen/jlc_check.py`
   puts JLCPCB's footprint of each of the 183 parts on the board as that file
   says and compares its pads with the board's, pin for pin
   (`fab/rotation_check.csv`). It takes JLCPCB's footprints to be EasyEDA's,
   which JLCPCB does not promise, so it was compared with their preview too:
   on 2026-12-18, with the files as they were before the valves' current
   sensor (commit `846027f`), the preview showed pin 1 of all twelve chips
   then on the board, the plus of the three electrolytic capacitors, and the
   cathodes of the LEDs and of D1, where the board's print marks them. That
   includes the three kinds where the lists that go by the package alone, as
   other KiCad tools use, say otherwise than the part's own footprint:

   | Part | In the file | By the package alone it would be |
   |---|---|---|
   | U3, FT4232HL | KiCad's angle | 270 more |
   | U1, USBLC6-2SC6 | 270 more than KiCad's | 180 more |
   | 100 uF electrolytic | KiCad's angle | 180 more |

   Two parts came after that, and the preview of a second upload that day
   (commit `1f01387`) showed both where the board's print marks them: pin 1
   of U13, the current sensor's amplifier, and the plus of the 100 uF
   capacitors (C1, C56, C58), which are another maker's now
   ([Ordering](#ordering)). `jlc_check.py` has no footprint of that
   capacitor, so for it the preview is all there is. Parts have been moved
   since, to make room for the print, and one chip (U12) turned: that changes
   the angles in the file and not how they are counted, and `jlc_check.py`
   passes for the board as it is. Still, a capacitor like this the wrong way
   round on 24 V bursts: look at the three, and at any part that is changed
   later, in the preview of the order itself. Pin 1, the cathode and the plus
   are marked in the board's print, and the preview draws the plus of each
   capacitor in magenta.
4. **The flow controllers** sharing one port has not been tried. It can be
   tried before ordering: two controllers on one RS-232 adapter, wired as in
   the manual's multiple device drawing, with `flow_controllers_port` set to
   that adapter's port. See [Setting the port](#setting-the-port).

## Ordering

* Board: upload `fab/gerber_jlcpcb.zip`. Four layers, 1.6 mm, 160 x 120 mm.
* Assembly, top side: `fab/bom_jlcpcb.csv` and `fab/cpl_jlcpcb.csv`. 183 parts
  of 42 kinds, all of them ones JLCPCB places in its Economic service: the
  100 uF capacitors were ROQANG's (C3151829), which it places only in the
  Standard service, at $25 more for the setup and with rails on the board.
  They are KNSCHA's 189RV0057 (C18203137) now, of the same size; if that is
  short, ACMECON's RVT1H101M0607 (C22383806) is another that JLCPCB lists for
  both services. The chips come to roughly $41 a board (ATmega2560 $12.70,
  FT4232HL $13.46, the three valve fuses $4.58). At least thirteen kinds are
  "extended" parts, at about $3 each per order: JLCPCB's parts table for an
  upload of 2026-12-18 marks twelve of the 33 kinds the board had then, and
  for five boards priced those 33 at $182 together; the valve fuse is one
  more, and the other four kinds that came with it are "basic". Every number in the parts list was read from
  jlcpcb.com on 2026-12-16 (the four kinds of the valves' current sensor, the
  five of the valve fuses and the 100 uF capacitor on 2026-12-18), and all kinds were in stock then but
  the new capacitor, whose stock I could not read.
  I did not get a quote for the boards or the assembly.
* By hand, or by JLCPCB as through-hole work: the connectors, the fuse clips,
  the socket strips for the stepper modules and the two programming headers,
  in `fab/by_hand.csv` and [below](#soldering-the-rest-by-hand).
* Everything else, which no file in `fab/` lists, is in the next section.

## Soldering the rest by hand

JLCPCB places every surface-mount part. These are left, all with pins through
the board; `fab/by_hand.csv` has the same list, one line for each reference.
The numbers are LCSC's, the shop JLCPCB's parts come from.

| Part | Where | How many | LCSC |
|---|---|---|---|
| Terminal block, 5.08 mm, 2 pins (WJ2EDGRC-5.08-02P) | J1, 12-24 V IN | 1 | C3697 |
| Fuse clip for a 5 x 20 mm fuse | F1: a clip at each end | 2 | C3130 |
| USB B socket (USB-B10-BRW) | J3 | 1 | C720549 |
| Terminal block, 3.81 mm, 3 pins (WJ15EDGRC-3.81-03P) | J5, J6 (PRESSURE 1, 2), J21 (RS-485) | 3 | C8406 |
| Terminal block, 3.81 mm, 4 pins (WJ15EDGRC-3.81-04P) | J17 to J20 (MFC 1 to 4) | 4 | C7245 |
| Terminal block, 3.81 mm, 8 pins (WJ15EDGRC-3.81-8P) | J14, J15 (STEPPER 1, 2), J16 (SENSORS) | 3 | C14235 |
| DB9 socket, right angle (DS1037-09FNAKT74-0CC) | J8 to J11 (VALVES) | 4 | C75749 |
| Pin header, 2 x 3 (B-2100S06P-B110) | J4, J12 (ISP VALVES, ISP SELECTOR) | 2 | C124384 |
| Socket strip, 1 x 8, 8.5 mm high (PM2.54-1X8PM-H85) | A1, A2 (DRIVER 1, 2): two strips each | 4 | C42431840 |

Left off unless wanted:

| Part | Where | What for | LCSC |
|---|---|---|---|
| Terminal block, 5.08 mm, 2 pins, as J1 | J2, VALVE SUPPLY | A supply for the valves apart from the board's: cut bridge JP1 as well | C3697 |
| Terminal block, 3.81 mm, 6 pins (WJ15EDGRC-3.81-06P) | J7, TRIGGER | Arduino pins 20, 21, 18 and 19 of the valve controller | C7246 |
| Pin header, 1 x 5, 2.54 mm | J13, SPARE | The selector controller's spare pins A2, A6 and A7, with 5 V and GND | any |

* The terminal blocks lie on the board with their openings at its edge, and
  the plugs go in from outside. Each reference is printed after its
  connector's name.
* A1 and A2 are sockets, so that a stepper module can be changed. Put the two
  strips on a module's pins while soldering them, and they come out parallel.
* The fuse (5 A slow), the stepper modules and the plugs for the terminal
  blocks are in [the next section](#parts-to-buy-apart-from-the-board).
* I have not soldered one of these boards: this is the list, not a tried
  procedure.

## Parts to buy apart from the board

Prices were read on 2026-12-16, for one piece. LCSC is the shop JLCPCB's
parts come from, and it sells them loose; its prices here are those in
JLCPCB's parts list, and LCSC's own may differ a little. Shipping is not
counted.

### Plugs for the terminals

The board needs three 8-pin plugs (two steppers and the sensors), four 4-pin
(flow controllers), three 3-pin (two pressure sensors, RS-485) and one 2-pin
at 5.08 mm (supply).
Buy one of these sets:

| Plug | 8-pin | 4-pin | 3-pin | 2-pin, 5.08 mm | The set |
|---|---|---|---|---|---|
| **Spring, from LCSC** (recommended): DORABO DB2EKD | [C2924448](https://www.lcsc.com/product-detail/C2924448.html) $1.30 | [C2924444](https://www.lcsc.com/product-detail/C2924444.html) $0.66 | [C2924443](https://www.lcsc.com/product-detail/C2924443.html) $0.55 | [C2926798](https://www.lcsc.com/product-detail/C2926798.html) $0.50 | $8.69 |
| **Spring, from Digi-Key**: Phoenix Contact FK-MCP 1,5/..-ST-3,81 and FKC 2,5/2-ST-5,08 | [1851106](https://www.digikey.com/en/products/detail/phoenix-contact/1851106/267517) $14.77 | [1851067](https://www.digikey.com/en/products/detail/phoenix-contact/1851067/267513) $7.40 | [1851054](https://www.digikey.com/en/products/detail/phoenix-contact/1851054/267512) $5.51 | [1873058](https://www.digikey.com/en/products/detail/phoenix-contact/1873058/267530) $2.34 | $92.78 |
| **Screw, from LCSC**: Kangnex WJ15EDGK and WJ2EDGK | [C14234](https://www.lcsc.com/product-detail/C14234.html) $0.57 | [C7244](https://www.lcsc.com/product-detail/C7244.html) $0.31 | [C8413](https://www.lcsc.com/product-detail/C8413.html) $0.26 | [C71370](https://www.lcsc.com/product-detail/C71370.html) $0.19 | $3.94 |

* The spring plugs are the kind where a wire with a ferrule, or a solid one, is
  pushed in, and a button per wire lets it out again. LCSC's listing of the
  DORABO plug only says "spring connection"; that it has the buttons is how
  this type (15EDGKD) is made, not something I read there.
* **Fit is not proven across makers.** All of these follow the same Phoenix
  Contact pattern, and such clones are routinely mixed, but the sockets on the
  board are Kangnex. To be sure, try one plug first, or take the sockets from
  the plug's maker as well: DORABO DB2ERC-3.81 (8-pin
  [C395716](https://www.lcsc.com/product-detail/C395716.html), $0.33) or
  Phoenix Contact MC 1,5/..-G-3,81.
* Other spring plugs on LCSC: JILN JL15EDGKD (3-pin C415464, 4-pin C415465; no
  8-pin without screw flanges) and Kefa KF2EDGKD (3-pin C441083, 4-pin C441084;
  the 8-pin C441088 was out of stock).
* For the two connectors that are not fitted: the trigger takes a 6-pin plug
  (DORABO [C2924446](https://www.lcsc.com/product-detail/C2924446.html), $1.00,
  or Phoenix Contact
  [1851083](https://www.digikey.com/en/products/result?keywords=1851083),
  $11.05), the separate valve supply a second 2-pin one.

### Spring plugs, or spring terminals soldered to the board?

The other way to get spring terminals is to replace the sockets by terminal
blocks that are soldered in, which JLCPCB lists as "extended" parts. Per board:

| | Sockets | Plugs or blocks | Together |
|---|---|---|---|
| As drawn, with screw plugs | $0.95 | $3.94 | $4.89 |
| As drawn, with spring plugs from LCSC | $0.95 | $8.69 | $9.64 |
| As drawn, with spring plugs from Digi-Key | $0.95 | $92.78 | $93.73 |
| Spring blocks soldered in: Kangnex WJ250B, 3.5 mm (C80057, C8455, C8420), and WJ142R for the supply (C35616) | none | $3.16 | $3.16 |
| The same with JILN JL212V, 3.5 mm (C2962967, C2962963, C2962962) | none | $7.86 | $7.86 |

* So soldered-in blocks save $2 to $6 a board against spring plugs from LCSC.
  Price does not decide this.
* JLCPCB's fees are the same either way: the sockets are extended through-hole
  parts too, four kinds in both cases. Soldered by hand, neither costs a fee.
* With blocks, a cable can no longer be unplugged as a whole, and the board
  has to be laid out again: the blocks are 3.5 mm pitch, because three 8-pin
  blocks at 5.08 mm are longer than the board's edge. Kangnex has no 8-pin
  WJ250B in stock; the price above takes the 10-pin one.
* I did not read from a data sheet how the wire is released on these blocks.

### The rest

| Part | What it is for | Price | How many | Total |
|---|---|---|---|---|
| Stepper module: [TMC2209 SilentStepStick](https://www.digikey.com/en/products/detail/analog-devices-inc-maxim-integrated/TMC2209SILENTSTEPSTICK/10232488) | One per stepper, in the sockets DRIVER 1 and 2: two selectors, or the stage's two axes | $15.44 | 2 | $30.88 |
| Power supply, 24 V 5 A, on a DIN rail: [Mean Well NDR-120-24](https://www.digikey.com/en/products/detail/mean-well-usa-inc/NDR-120-24/7705220) | The board's one supply. 5 A is what the fuse allows | $30.00 | 1 | $30.00 |
| Fuse, 5 A slow, 5 x 20 mm: [Littelfuse 0218005.MXP](https://www.digikey.com/en/products/detail/littelfuse-inc/0218005-MXP/777604) | F1, and a spare | $1.56 | 2 | $3.12 |
| USB cable, A to B, 2 m: [StarTech USB2HAB2M](https://www.digikey.com/en/products/detail/startech-com/USB2HAB2M/21399112) | To the computer | $6.03 | 1 | $6.03 |
| DB9 cable, plug to socket, 6 ft, shielded: [Cinch 30-9506-99](https://www.digikey.com/en/products/detail/cinch-connectivity-solutions/30-9506-99/3830292) | One per six valves, if the cables you have do not fit. Listed as a serial extension, so it should join pin 1 to pin 1; check with a meter | $5.79 | 3 | $17.37 |
| **Total, with the spring plugs from LCSC** ($8.69) | | | | **$96.09** |

Only if needed:

| Part | What it is for | Price |
|---|---|---|
| DB9 plug to screw terminals: [Adafruit 3123](https://www.digikey.com/en/products/detail/adafruit-industries-llc/3123/7241513) | Joins loose valve wires to a DB9 cable's socket, or straight to the board | $2.95 |
| Power supply for 12 V valves, on a DIN rail: [Mean Well HDR-100-12](https://www.digikey.com/en/products/detail/mean-well-usa-inc/HDR-100-12/7703784) | In place of the 24 V one. 7.1 A; the fuse still limits the board to 5 A | $29.80 |
| Desktop supply, 24 V 5 A: [Mean Well GST120A24-P1M](https://www.digikey.com/en/products/result?keywords=GST120A24-P1M) | In place of the DIN-rail one, which has open mains terminals. Its plug is a 5.5 x 2.5 mm barrel: cut it off, or add a jack with terminals | $44.70 |
| Shielded cable, 4 wires of 22 AWG, 100 ft: [Alpha Wire 1294C SL005](https://www.digikey.com/en/products/detail/alpha-wire/1294C-SL005/A1294C-100-ND/3702143) | From the board to each motor, and to each encoder | not read |
| Ferrules for 22 AWG wire, and their crimper | So that stranded wire pushes into a spring plug | not looked up |

* The pressure sensor is in the
  [main README's parts list](../README.md#parts-to-order), and the selectors' motors and
  encoders in [selector.md's](../selector.md#parts-to-order).
* The flow controllers keep the cables they have now.
* For the bootloaders: an Arduino you have, six jumper wires and a 10 µF
  capacitor.
* A DIN-rail clip for the board is still to be designed.

## Flow controllers

From your photos: the controller is an **Alicat MC-500SCCM-D/5M, 5IN**, and
the serial link is **RS-232**, as you thought.

* Alicat's part number decoder gives RS-232 on the 8-pin mini-DIN socket for a
  part number that names no protocol; RS-485 would show as "485" in it.
* The adapter in use, a StarTech ICUSB2324X, is an RS-232 adapter.
* Each controller has a cable of its own to a port of its own, which RS-485
  would not need.

### Wiring one to an MFC terminal

The wire colours are those of Alicat's mini-DIN cable, from the manual's table,
and they match the wires soldered to your DB9 plugs.

| Terminal | Wire | Mini-DIN pin | The controller's |
|---|---|---|---|
| RX | yellow | 5 | RS-232 output |
| TX | red | 3 | RS-232 input |
| G | purple | 8 | ground |
| V+ | blue | 7 | power in |

* Insulate the other four wires (black, brown, orange, green) from each other
  and from everything else. The manual warns that power on pins 1 to 6 can
  destroy the controller.
* Powered through pin 7, a controller no longer needs its wall adapter. Do not
  connect both.
* The manual asks for 12 to 30 V at 250 mA for a controller with a small valve,
  and 24 to 30 V at 750 mA for one with a large valve. The board gives them
  its own supply voltage. So 12 V valves and large-valve controllers do not go
  together. I did not find which valve the MC-500SCCM or your larger ones have.

### Setting the port

All four controllers share the board's RS-232 port, port C. This is the
manual's "Typical Multiple Device (Addressable) Wiring Configuration": each
controller needs its own letter, set on its front panel, and none may be set
to "@". The software's tests use H, I and J, so yours may be set already.

Name port C in the olfactometer's hardware config, so that the software opens
the controllers there and touches no other port (opening the valve or
selector controller's port resets it):

```yaml
flow_controllers_port: /dev/serial/by-id/usb-FTDI_Quad_RS232-HS_OLF0001-if02-port0
```

On Windows, use the third of the board's four COM ports (e.g. `COM7`).
`safe_usb_ids_to_check_for_mfcs` is not needed with it. Nothing of this has
been tried on hardware.

## Limits

* The valve drivers have no protection of their own, as the MIC2981 has none:
  what keeps a valve output shorted to GND from destroying its driver is the
  driver's fuse ([above](#the-valves-fuses)), which is not tried.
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
| `gen/circuit.py` | The circuit, where the main parts go on the board, and the tracks laid by hand: `d.track(net, points...)` and `d.via(net, x, y)`, a point being `(x, y)` in mm from the board's top left corner or a pad, `"U3.8"` |
| `gen/parts.py` | Symbols, footprints and JLCPCB numbers |
| `gen/schematic.py`, `gen/layout.py` | Write the schematics, place the parts and lay the tracks that are laid by hand. `ONLY_PLACED=1` before `layout.py` leaves out the parts without a set place: two seconds, to try a track before KiCad's check |
| `gen/route.py` | Adds the other tracks, with Freerouting, and fails if it changed one laid by hand. Each build gives slightly different tracks |
| `get_freerouting.sh` | Downloads Freerouting 2.6.0 (64-bit Linux, 94 MB) into `tools/`, once |
| `gen/legend.py` | What is printed on the board, and where: each text at the first place that is clear of pads, of parts and of other print, in letters as large as JLCPCB asks (1 mm high, lines of 0.15 mm). The connectors' texts are placed before the small parts, which keep off them. `build.sh` fails if KiCad finds print over print or over a pad |
| `gen/fab.py` | The parts lists for JLCPCB |
| `gen/jlc_check.py` | Checks the angles in the placement file against JLCPCB's footprints. Not part of `build.sh`: it reads the footprints from `tools/dl/easyeda/`, where they have to be saved first, one file for each part number. It names the address of any that is missing |
| `build.sh` | All of it, with KiCad's checks. About two minutes |
| `gen/shapes.py` | Draws the parts KiCad has no 3D model of, as plain blocks, into `olf_driver/shapes/` |
| `render.sh` | The three pictures above, from the built board. `gen/bare.py` writes it the copy of the board without the parts that are soldered by hand |

`fab/schematic.pdf` has the schematics for reading without KiCad. Every pin
ends in a named label there, rather than in drawn wires.
