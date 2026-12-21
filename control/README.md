# Controlling the pinch selector

An Arduino of its own turns the selector's stepper and checks, with a magnetic
encoder on the far end of the shaft, that the set asked for is the one that is
open. It is separate from the olfactometer's Arduino, which resets after each run
and is busy timing valves.

**The firmware has not been compiled for an Arduino or run on one.** It has only
been built for a computer, with a simulated motor and encoder, by `make test`.

| | |
|---|---|
| `firmware/selector/selector.ino` | The Arduino sketch, for one or two selectors |
| `select_set.py` | Asks for a set from a computer; a command and a small Python class |
| `run_sets.py` | Runs one olfactometer config per set, or a flush of every set, selecting each set first |
| `firmware/stage/stage.ino` | The sketch for the [septum stage](#the-septum-stage), in place of the selector's |
| `sim/` | Stand-ins for the Arduino's functions, to test the sketches without hardware |

## Wiring

Per selector: a NEMA 17 stepper, a driver with step and direction inputs (such as
a TMC2209 or A4988), and an AS5600 encoder board. One Arduino Nano or Uno serves
both selectors.

| | Selector 0 | Selector 1 |
|---|---|---|
| Driver STEP | D2 | D5 |
| Driver DIR | D3 | D6 |
| Driver EN (low is on) | D4 | D7 |
| Encoder OUT | A0 | A1 |

* Encoder: VCC to 5 V (check that the board takes 5 V), GND, and its DIR pin to
  GND, as it must not float. OUT has to be the chip's analog output, which is how
  it comes: 0 V to VCC over one turn.
* Driver: 8 microsteps, and the current the motor is rated for. Its motor supply
  is separate from the Arduino's 5 V.
* Either way round works for the motor's coils and for the magnet: the sketch
  finds out which way the motor turns, and calibration tells it which way the
  encoder counts.
* Keep the Arduino and drivers outside the box, as the valve drivers are, with a
  shielded cable to each motor. Cover any LED that ends up inside.

If your driver or pins differ, change the constants at the top of the sketch.

The [driver board](../electronics/README.md) has all of this on it, wired to
these pins: its selector controller is the Arduino, with sockets for the
drivers and a terminal block per selector (STEPPER 1 and 2) for the motor and
encoder. It also has six sensor inputs, on D8 to D10 and A3 to A5, which only
the stage's sketch uses.

## Uploading

The [olfactometer](https://github.com/tom-f-oconnell/olfactometer) app
uploads this firmware, or the stage's, to the driver board's second chip
without arduino-cli, from the prebuilt files in `firmware/prebuilt/`:

```sh
olf-upload --second selector      # or: olf-upload --second stage
olf-setup-board                   # a new board: USB settings, bootloaders, and the firmware of both chips
```

For development, the Arduino IDE or arduino-cli still work, here on an
Arduino of its own:

```sh
arduino-cli compile --upload --fqbn arduino:avr:nano -p /dev/ttyUSB0 control/firmware/selector
```

The firmware reports which sketch it is and the hash of the sources it was
built from (`sketch=selector src=...`; `src=-` from the IDE).
`select_set.py` refuses a chip that runs the stage's firmware, and warns if
the selector's is not built from the sources here.
`build_firmware.py` builds `firmware/prebuilt/` (with arduino-cli), and does
so by itself on GitHub whenever a sketch changes.

## Calibrating, once

`select_set.py` needs pyserial (`pip install pyserial`). With two selectors,
first say so:

```sh
control/select_set.py /dev/ttyUSB0 count 2
```

Then for each selector (0, and 1 if there is one). The motor is not powered
between moves, so the shaft can be turned by its coupler, by hand or with a
17 mm wrench:

1. Turn the coupler until **0** is on top, and slide the zero key in from the
   front, around the coupler. It only goes in when the shaft is at a position.
2. `control/select_set.py /dev/ttyUSB0 zero 0`
3. Pull the key out, turn the coupler to **1**, and slide the key in again.
4. `control/select_set.py /dev/ttyUSB0 one 0`
5. **Take the key out.**

The second step is how the sketch learns which way the encoder counts. It
refuses if the shaft is not 60 degrees from where it was zeroed. The result is
kept in the Arduino, so this is only needed again if the magnet, the bush or
the Arduino is changed.

## Selecting a set

```sh
control/select_set.py /dev/ttyUSB0 3         # open set 3
control/select_set.py /dev/ttyUSB0 0         # shut every set
control/select_set.py /dev/ttyUSB0 status
```

It turns each selector the short way round, at about 60 degrees per second, then
switches the motor off and reads the encoder again. It prints an error and
exits with a failure unless every selector is within 3 degrees of the position
asked for: if a motor stalls, a shaft springs back, two selectors disagree, or
one was never calibrated. **Only select a set while every odor valve is shut**:
on the way from one set to the next, both are partly open.

The number on top of the coupler is the set that is open.

### With the olfactometer software

[olfactometer](https://github.com/tom-f-oconnell/olfactometer) runs one config
file per recording. `run_sets.py` runs one config per set, and opens each set
first:

```sh
control/run_sets.py /dev/ttyUSB0 configs/                 # every config in the folder
control/run_sets.py /dev/ttyUSB0 odors_2.yaml odors_4.yaml
control/run_sets.py /dev/ttyUSB0 configs/ -- -y           # what follows -- goes to olf
control/run_sets.py /dev/ttyUSB0 configs/ --dry-run       # only print what would run
```

* A config runs on the set its file name ends in: `odors_3.yaml` on set 3. That
  is the number `olf` already orders the configs of a folder by. `--sets 2,4`
  gives the sets instead, in the order of the configs.
* A config only starts if every selector confirms its set. `olf` then waits for
  Enter, as usual, unless it gets `-y`.
* After the last config, every set is shut. If a config fails or is
  interrupted, nothing more runs and the selector stays where it is, since a
  valve may still be open: shut the valves, then select 0.
* It relies on `olf` shutting every valve when a config ends. **Check that on
  the rig before relying on it.**
* Each `olf` is told its set with `--cassette-set`. The sets' needles are at
  different places along the carrier tube, so odor from each arrives at a
  different time, and `olf` saves its estimate of that delay in the YAML of
  the recording (`odor_delay`, from the section of the hardware config that
  [the report](../selector.md#the-magazine) prints). An `olf` without that
  option stops at once with "unrecognized arguments": update it, or pass
  `--no-cassette-set`.

To flush at the end of the day, every set in turn (about 22 minutes each with
`olf-flush`'s defaults):

```sh
control/run_sets.py /dev/ttyUSB0 --flush
control/run_sets.py /dev/ttyUSB0 --flush --sets 1,2,3 -- -n 4
```

## Serial commands

115200 baud, one command per line. Every answer is one line that starts with
`ok` or `err`.

| | |
|---|---|
| `?` | `ok pos=3 a=180.2,179.8 cal=1,1 n=2 fw=1`: the position all selectors agree on (`-` if they do not, or if one is between positions), each angle, whether each is calibrated, and how many there are |
| `g 3` | Go to position 3, and answer as `?` does, or with `err` and the reason |
| `z 0` | Selector 0 is held at position 0 |
| `o 0` | Selector 0 is held at position 1 |
| `n 2` | Two selectors are connected |

## The septum stage

`firmware/stage/stage.ino` runs the [septum stage](../septum_stage.md) from the
driver board's selector controller (port B), in place of the selector sketch.
**It has only run in simulation** (`tests/test_stage.py`); no stage is built.
It compiles for a Nano to about 15 of its 30 kB of flash, and 346 bytes of its 2 kB of RAM.

```sh
olf-upload --second stage        # with the olfactometer app, no arduino-cli needed
arduino-cli compile --upload --fqbn arduino:avr:nano -p <port B> control/firmware/stage   # for development
```

Wiring is that of [Wiring the stage](../electronics/README.md#wiring-the-stage):
the tray's motor on STEPPER 1, the lift's on STEPPER 2, tray home on IN1, head
up on IN2, head down on IN3, the Hall switches on IN4 to IN6 (IN4 is bit 1).
Close JP8, so that the lift's driver answers on the serial line as number 1.

### Commands

115200 baud, one per line; each answer is one line, starting `ok` or `err`.
Nothing moves until asked, and the motors are only powered while they move.

| | |
|---|---|
| `?` | `ok at=2 head=down tray=119.00 lift=32.00 lost=00 in=001110 seen=111110 hall=3 fitted=00 drv=ok,ok fw=1`, as below |
| `home` | Lift until IN2 closes, then move the tray until IN1 closes, and count from both. Needed after power-up and after `set` |
| `go 3` | Bring set 3 under the head (`go 0`: the wash rows). Refused unless the head is up |
| `down`, `up` | Lower the head (needles in), lift it. `up` works before `home` too |
| `set` | List the settings. `set lift_mm 31.5` changes one, kept in EEPROM |
| `defaults` | The settings as made |

`control/stage.py PORT home`, `go 3`, `down`, `up`, `status`, `set` sends one
from the command line and fails unless the stage confirms it. Opening the port
restarts the controller, so `go` and `down` home first.

### Running a set of recordings

`run_stage.py` runs one `olf` config per set, as `run_sets.py` does with the
selector, and washes the needles before each:

```sh
control/run_stage.py /dev/ttyUSB1 configs/                 # every config in the folder
control/run_stage.py /dev/ttyUSB1 configs/ -- -y           # what follows -- goes to olf
control/run_stage.py /dev/ttyUSB1 --flush                  # olf-flush through every set
control/run_stage.py /dev/ttyUSB1 --wash-only
control/run_stage.py /dev/ttyUSB1 configs/ --dry-run       # only print what would run
```

* It homes, then for each config: tray to the wash rows, head down, wash, head
  up, tray to the set, head down, `olf --cassette-set N`, head up. After the
  last it washes again and leaves the needles down in the wash rows.
* The wash is `olf-flush --at-once 5 --vacuum -n 1` (change it with `--wash`,
  or `--no-wash`): the odor valves five at a time for 15 s, each group with the
  vacuum valve. That needs `vacuum_pin: 8` (valve output 24) in the olfactometer's
  hardware config. How long a wash has to be is not known yet (test 2 of
  [septum_vials.md](../septum_vials.md)).
* **Lost steps after a recording stop the run**, naming that recording: it may
  have had the wrong vials, or the needles at the wrong depth. The lift is
  checked as the head comes up, and the tray as it comes home to the wash rows,
  after every recording, with or without a wash. It exits with 2.
* A config runs on the set its file name ends in, or `--sets`, up to the
  stage's `sets` setting. If anything fails or is interrupted, nothing more
  runs and the stage stays where it is: shut the valves, then
  `control/stage.py PORT up`.

In the status line: `at`, the group under the head by the count (`-` between
groups); `head`, up, down or `-`; `tray` and `lift`, mm from where IN1 and IN2
close; `lost`, tray and lift, 1 if its switch closed away from the count since
the last `home`; `in`, IN1 to IN6 now (1 is active); `seen`, the inputs that
have been active since power-up; `hall`, what the Hall switches read; `fitted`,
the head-down and Hall settings; `drv`, each driver's state, `-` if it does not
answer, or flags of its DRV_STATUS: `otpw`, `ot` (hot, too hot), `s2ga`,
`s2gb`, `s2vsa`, `s2vsb` (shorts), `ola`, `olb` (no motor, read during the last
move).

### What it checks

* **The tray only moves while IN2 says the head is up**, checked at each step.
* **Lost steps**: when the head comes up, IN2 has to close within `tol_mm`
  (0.5) of the count, and IN1 when the tray comes home with `go 0`. If one
  closes early, the command fails with `lost steps`, `lost` stays set until the
  next `home`, and counting starts from the switch again. If it does not close
  where it should, the move stops there and fails.
* **The lift's travel is limited by the count**: `down` goes `lift_mm` and no
  further (with the head-down switch, `tol_mm` further at most). Before `home`
  the head's place is not known, so `up` and `home` lift at most `lift_mm` +
  `tol_mm` + 1 mm, or `lift_mm` + `tol_mm` if the head-down switch is fitted and
  closed. **Without a working IN2 that pushes into the top**, so check it first.
* **A switch stuck closed**: IN1 and IN2 have to open within 3 and 1 mm of
  leaving them.
* **Drivers**: before each move the sketch sets each driver's microsteps (8),
  its current (`tray_current`, `lift_current`, percent of what its trimmer
  sets: the lift's is lower, as it can push 1 kN), and reads its state during
  the move. A driver that is hot or shorted stops the move. **A move fails if
  its driver does not answer** (after three tries): the motor supply is off,
  JP8 is open, or the serial line's bridge is the wrong one for the module.
  Without that check, the lift would run from its pins at 32 microsteps (with
  JP8 closed), a quarter of the way it counts. For modules without the serial
  line (A4988, DRV8825), `set drivers 0`: each then runs from its pins, and
  its steps per mm have to match its microstep pins.

### Optional sensors: configured, and what is detected

An input that is not wired reads the same as a switch that is open, so
whether the head-down switch and the Hall switches are fitted is a setting:
`set head_down 1`, `set hall 1`. What the sketch can tell:

* **Fitted, but not wired or broken**: `down` fails if IN3 does not close
  within `tol_mm` past `lift_mm` ("not connected?"); after each tray move the
  Hall switches have to read the group asked for, and read nothing means
  "not connected?".
* **Wired, but not set as fitted**: `seen` shows each input that has ever been
  active, so after a `down` and a few moves the wired ones show 1.
* **Misplaced**: IN3 closing more than `tol_mm` from `lift_mm`; the Hall
  switches reading a group where the count says it is between two groups,
  or another group than asked for.

### Settings

| Name | As made | |
|---|---|---|
| `tray_steps_per_mm`, `lift_steps_per_mm` | 200, 4145.5 | 8 microsteps; 8 mm lead; 5.18:1 gearbox and 2 mm lead |
| `group_mm` | 60 | Between groups of rows: `stage.rows` x `stage.row_pitch` |
| `home_mm` | 1 | How far past where IN1 closes the wash rows are under the head |
| `lift_mm` | 32 | Head up (IN2) to down: how far the head is lifted (32 mm as `params.toml` is set) |
| `tol_mm` | 0.5 | How far from the count a switch may close |
| `tray_mm_s`, `lift_mm_s` | 20, 2 | Speeds |
| `sets` | 5 | `stage.sets` |
| `head_down`, `hall` | 0, 0 | Which optional sensors are fitted |
| `drivers` | 1 | Both drivers have to answer on the serial line; 0 for modules without it |
| `tray_reverse`, `lift_reverse` | 0, 0 | 1 if the motor turns the other way (DIR high: away from home, and down) |
| `tray_current`, `lift_current` | 100, 60 | Percent; the lift's is a guess, to lower until it still goes down |

Not written yet: a script like `run_sets.py` that washes, changes sets and runs
`olf` for each (septum_stage.md, "Control").
