# Handoff: several flow controllers on one serial port

A task for the [olfactometer](https://github.com/tom-f-oconnell/olfactometer)
repo, written for whoever does it. Nothing in this repo has to change, apart
from one section of `electronics/README.md` when it is done (see the end).

The change is in the Python that runs on the computer
(`olfactometer/flow.py`), not in the Arduino firmware.

Line numbers below are those of commit `497381c` (2026-12-16) of that repo.

## Why

The [driver board](electronics/README.md) has one USB cable and four serial
ports on it. One of the four is an RS-232 port, and all the Alicat flow
controllers hang on that one port together, each answering to its own letter.
Alicat's manual calls this the "Multiple Device (Addressable) Wiring
Configuration". Today each controller has a port of its own, on a 4-port
USB adapter.

The software cannot use the board's port as it is, for two reasons.

**1. It stops looking at a port once it has found one controller there.**
`find_port_for_controller_address` (line 59) goes through the serial ports
looking for the controller with a given letter, and skips ports that already
have one:

```python
for port in ports:
    if port.device in _address2port.values():   # line 98
        continue
```

So the first controller is found on the shared port, and every other one
raises `FlowHardwareNotFound`.

**2. It would open the board's other ports while looking.** Ports are tried
if their USB vendor and product numbers are in the hardware config's
`safe_usb_ids_to_check_for_mfcs` (line 104). The board's four ports are one
chip, an FT4232H, so they share one pair of numbers (0x0403, 0x6011, unless
the chip's settings memory is changed). The other three ports are:

| Port | What is on it | What opening and writing to it does |
|---|---|---|
| A | Valve controller (an Arduino Mega in all but name) | Opening it resets the controller, as on any Arduino. Every valve closes |
| B | Selector controller (as an Arduino Nano) | The same: it resets, and the steppers switch off |
| C | **RS-232, the flow controllers** | |
| D | RS-485, nothing on it so far | Nothing |

I have not seen the reset happen: the board is not built. It follows from the
circuit, where the port's DTR line resets the chip, as on an Arduino. That
search runs when `olf` starts, so it would reset the valve controller that
`olf` is about to use, or is already talking to.

The setpoints' other way of naming a controller, `port:` in place of
`address:`, does not help: it keys each controller by its port
(`open_alicat_controller`, line 192), so two cannot share one.

## What is already fine

* **The Alicat library shares a port.** `alicat/serial.py` of the fork that
  `setup.py` installs keeps one `serial.Serial` per port in
  `FlowMeter.open_ports`, counts the objects that use it, and closes it with
  the last one. Two `FlowController`s with different letters on one port
  work, and so does `FlowController.is_connected` on a port that is already
  open. Each command starts with the letter, and only that controller answers.
* Everything after opening (`set_flow_setpoints`, the pressure readings in
  `line_pressure.py`, `restore_initial_setpoints`) uses the dict of opened
  controllers and does not care which port each is on. It is all in one
  thread, so commands on a shared port cannot interleave.
* The read timeout (`read_timeout_s`, 0.1 s) is given to `serial.Serial` when a
  port is first opened. Later controllers on that port get the same one.

## What to do

**A. Let the search find several letters on one port.** Take out the skip at
line 98. So that rigs with one controller per port do not get slower, order
the ports to try: the port remembered for this letter from the last run
(`_last_port`, as now), then ports on which another controller was just found,
then the rest. Asking a port for a letter that is not there costs about 0.6 s
(six timeouts of 0.1 s, see the comment at line 49).

**B. Let a config say which port the flow controllers are on, and open no
other.** With the board, searching is the wrong tool: the port is known, and
its neighbours must not be touched. Suggested: a hardware config key, for
example

```yaml
flow_controller_port: /dev/serial/by-id/usb-FTDI_Quad_RS232-HS-if02-port0
```

(or `COM7` on Windows). When it is set, every letter is opened on that port,
`find_port_for_controller_address` is not called, and
`safe_usb_ids_to_check_for_mfcs` is not needed. The key has to travel the way
`safe_usb_ids_key` does: from the hardware config into each generated config
(`generate_flow_setpoint_sequence`, lines 670 and 703) and from there into
`open_alicat_controllers` (line 278). Take the name and the place from what
the repo's maintainer prefers; the behaviour is what matters.

Do both. A alone leaves the resets; B alone leaves the search broken for
anyone who wires a shared port to an ordinary adapter.

**C. Tests.** The repo's tests run against a simulated Arduino and simulated
flow controllers (`tests/test_line_pressure.py` has the fakes, and patches
`flow.open_alicat_controllers`). The search itself has no test yet. Add one
that replaces `serial.tools.list_ports.comports` and
`FlowController.is_connected`, and checks that:

* two letters on one port are both found, and map to that port;
* with one controller per port, each is still found, on its own port;
* with the port named in the config, no other port is opened or asked;
* a letter that is nowhere still raises `FlowHardwareNotFound`.

`flow.py` keeps state in module globals (`_address2port`, `_whitelist_ports`,
and the cache file from `_last_address2port_cache_fname`), which tests must
reset or redirect.

**D. Say it in that repo's README**, where the hardware config is described.

## Done when

* The new tests pass, and the old ones still do.
* A config with setpoints for two or more letters, and the port named, opens
  them all on that port without opening any other serial port.
* An existing config for a rig with one controller per port runs as before.

## Facts about the hardware

* **The flow controllers** are Alicat MC series (the one photographed is an
  MC-500SCCM-D/5M, 5IN). They speak RS-232 at 19200 baud, on an 8-pin mini-DIN
  socket: pin 3 receives, pin 5 sends, pin 8 is ground.
* **On a shared line each controller needs its own letter**, set on its front
  panel, and none may be set to "@", which makes it send readings without
  being asked. The software's tests use H, I and J, so the lab's controllers
  may have distinct letters already. Check before the first run.
* **The board's port C** is wired as the manual's drawing: the computer's
  transmit line goes to every controller's pin 3, and every controller's pin
  5 goes to the computer's receive line.
* **Its name.** On Linux the four ports are under `/dev/serial/by-id/`, and
  end in `-if00-port0` to `-if03-port0`; C is `-if02-port0`. On Windows they
  are four COM ports in that order. How pyserial tells them apart on Windows
  (for a check that the named port really is port C) I have not looked up.

## Not tried, and not part of this

* None of this has run on hardware. The board does not exist yet, and a
  shared line can be tried without it: an RS-232 adapter, and the manual's
  wiring with two controllers.
* `olf` finds its Arduino through `arduino-cli`, which will not recognise the
  board's port A as an Arduino. Passing the port with `-p` works around that,
  and is what `electronics/README.md` tells people to do. Making that
  automatic is a separate job.
* Flow controllers on the board's RS-485 port.

## Afterwards, in this repo

In `electronics/README.md`, the section "Flow controllers" has a part "What
has to change first". Replace it by how to set the port in the hardware
config, and change the two places that point to it ("What is on it" and
"Before ordering").
