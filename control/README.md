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
| `sim/` | Stand-ins for the Arduino's functions, to test the sketch without hardware |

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
encoder. It also has six sensor inputs, on D8 to D10 and A3 to A5, which the
sketch does not use.

## Uploading

Open `firmware/selector/selector.ino` in the Arduino IDE and upload it, or:

```sh
arduino-cli compile --upload --fqbn arduino:avr:nano -p /dev/ttyUSB0 control/firmware/selector
```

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
  [the report](../README.md#the-magazine) prints). An `olf` without that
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
