# Handoff: exchanging a few vial cassettes automatically

Notes for whoever continues this. **Nothing here is designed, built or tested yet.**
A "cassette" is the 6-vial carrier of the current design. Read [design.md](design.md)
first.

## What was asked

Tom asked whether the current design needs much rework to exchange a few cassettes
automatically, and how to make that. Known so far:

* Tom has a bunch of stepper motors and drivers, maybe not all of the right kind.
* Space inside the recording rigs is somewhat constrained.
* Tom can upload photos of the rigs. None turned up in the repos, but that was only a
  search of `~/src` by file name, 5 folders deep.
* Cassettes switch **between recordings, within one animal**. So the animal is in place,
  and ideally nobody has to do anything in between (now, that gap usually needs manual
  work). The gap should be as short as possible without causing other problems.
* **5 cassettes (30 vials)** is the goal, and 3 would still be useful. All are loaded
  before the animal's first recording.
* Lines are flushed at the end of the day, typically not between recordings.
* **Odors in different cassettes never need to be mixed.** They will be split so that
  this is not required.
* It should support both the 12 and 18-valve systems eventually. **Start with the 12-valve
  one**, and swapping a single group of 6 odors at a time is fine to begin with.
* Earlier requirements still apply: about 5% evenness between lines, constant total
  flow, any mixture (now only within what is connected at once), consistent onsets, each
  filter staying with its vial, no new MFCs, and little added cost per odor.

## Short answer

* Valves, orifices, regulator, MFCs and cassettes: no rework.
* The dock: the O-ring face seal can stay, but the hand lever would be replaced.
* **The vial outlets are the real problem.** The dock only connects the clean air going
  in. Each vial's outlet is a needle and PTFE tube pushed into the carrier tube by hand.
  Exchanging cassettes by machine means either docking those too, with seals that touch
  odor, or leaving the outlets of all cassettes connected.

If only a few cassettes are needed, leave all outlets connected and **do not move the
cassettes at all**: only switch which one gets air. That is option A, and the
recommendation, unless the cassettes do not fit in the rig together.

## First version: one group of 6 lines, on the 12-valve system

The 12-valve system has 11 odor valves, and a cassette has 6 vials. So one group of 6
valves feeds whichever cassette is selected, and **5 valves are left over**. Nothing
requires using them. They could stay closed, or keep the same 5 vials in every recording
(e.g. solvent, or a reference odor), without a selector. Earlier versions of this note
called these "fixed lines", which Tom found unclear, and has not said he wants.

Design for 5 positions, even if the first one built only has 3.

Design the selector as a module for 6 lines. The 18-valve system has 17 odor valves, so it
could later use two modules with 5 valves left over, or a third module with one line
unused.

## Options

### A. Fixed cassettes, with a motorized pinch selector (recommended first)

Split each line after its orifice into one soft tube per cassette. One bar per cassette
pinches its 6 tubes shut, held by springs. A camshaft on one stepper lifts one bar at
a time, with another position where all are shut. For 5 cassettes that is 6 positions.

* One motor, no docking, and only clean air passes the moving part. An unselected vial
  is in the same state as one behind a closed valve now: inlet shut, outlet open to
  the carrier.
* After the orifice there is only the pressure of filter and vial (guessed at 0.3 to
  3 kPa), so the pinch need not hold 8 psi in normal use. A blocked line can reach 8 psi.
* A cam with flats or detents can stay in place unpowered, so the driver can be off
  while recording.
* Needs, per cassette, 6 more branches and 6 more holes in the carrier tube.
* Only odors within one cassette can be mixed, which is fine here.

To work out: pinch force and life of the tubing (measure, do not guess), whether tubes
left pinched for days reopen fully, the added volume and its effect on onsets, whether
that is equal across lines, and contamination from 30 rather than 6 outlets on the
carrier tube, which stay open to it all day. Make all 30 outlet tubes the same length:
at about 4 ms per cm, a 20 cm difference between cassettes would shift onsets by 80 ms.

### B. No mechanism: a valve and orifice per vial

The baseline to beat, even though mixing across cassettes, its main advantage, is not
needed. It has no moving parts near the animal, and switches instantly. Each cassette
beyond the first adds 6 valves (Clippard EV-2M-24-L), 6 orifices, 6 driver channels, and
room on a manifold. For 5 cassettes that is 30 odor valves, or 19 more than the 12-valve
system has; for 3 it is 18, or 7 more. So A probably wins at 5, and 3 is closer. No valve
price is in the repos. Get one, and compare before building A.

### C. A dock head that moves between fixed cassettes

The blue half moves sideways along the row, then down onto one cassette's orange half.
Reuses the current seal, but needs two axes and moving tubes. Only worth it if A's
pinching fails. Undocked inlets must be closed (see below).

### D. Cassettes that move to a fixed dock

Two axes: a stage that carries the cassettes, and a lift that closes the dock. Either
the outlet tubes flex along with the cassettes, which gives up most of the benefit over
A and C, or a second dock is needed for the outlets. Choose this only if cassettes must
be loaded away from the animal, or too many are needed to keep them all near it.

An outlet dock would need:

* PTFE, FEP-coated or similar seals. The silicone O-rings used now would absorb odor.
* As little volume as possible after the seal, since all cassettes share it. Test it
  for carry-over between cassettes.
* Short, equal tubes: design.md estimates 4 ms of delay per cm.

### In C and D, undocked cassettes must be closed

If an outlet stays connected while its inlet is open, carrier air can flow backward
through the vial and filter, and release odor into the room. If both are open, the vial
just evaporates into the rig. Use a parking seal or check valves. A avoids this.

## Numbers from the current design

From the CAD code and `out/report.md`. All are models or estimates, not measurements.

| | |
|---|---|
| Cassette, vial holder only | 178 x 31 mm |
| Cassette depth, with its 20 mm extrusion | about 52 mm |
| Cassette height, vials to top of the block | about 240 mm |
| Vial pitch, port pitch | 29.4 mm, 12.7 mm |
| Force to hold the dock shut | 76 N for O-rings, + 32 N if every port is at 20 psi |
| Lift to clear the dock | about 1.6 mm to free the seal; checked up to 22 mm |

One behind the other, at 52 mm each, 3 cassettes take roughly 180 x 160 mm of floor and 5
take 180 x 260 mm, before any mechanism. A shared frame instead of an extrusion each
might get 5 into about 180 x 180 mm (35 mm each). Whether that fits is the first thing to find out from the photos.

For C or D, do not just put a motor on the lever: its 16 N at 62 mm is about 1 N m,
likely more than a typical NEMA 17 gives directly. A fine leadscrew is better: 108 N on a
2 mm lead at 25% efficiency needs about 0.14 N m, and it holds without power. Drive
both ends of the block together, or it will tilt. Keep the yellow plate as the hard stop,
so that the motor does not set the O-ring squeeze.

## Electronics and software

* Use a separate microcontroller for the stepper. The olfactometer's Arduino resets at
  the end of each run, and times valves in busy-wait loops.
* Only move between recordings, with all odor valves shut, then disable the driver:
  chopping noise, heat and vibration could affect recordings.
* In A, no flush should be needed after a move: only clean air passes the selector, and
  the carrier keeps flowing. So the gap could be as short as the move itself. Aim for a few
  seconds, and measure whether odor carries over. An outlet dock (D) may need a flush.
* The animal stays in place during a move, so keep vibration and noise low: move slowly,
  with microstepping, and do not mount the mechanism on anything that holds the animal or
  the objective. Check that a move does not shift the field of view.
* Home against a switch at power-up, and confirm each position with a sensor. If it is
  not confirmed, refuse to start: a wrong cassette means mislabeled odors.
* In [olfactometer](https://github.com/tom-f-oconnell/olfactometer), `main` in
  `olfactometer/olf.py` already runs several configs in turn, and generators can split
  odors over several when there are more than valves. One config per cassette fits that. It
  needs a cassette name in each config, and a step before `run` that selects it. `run`
  waits for Enter before each config, unless `olf` is passed `-y`.
* `olf-flush`, for the end of the day, opens each valve in turn. It would need to repeat
  that for every cassette, so will take up to 5 times as long, but could run unattended.
* Starting each recording in the imaging software may be another manual step to automate.
* With the regulator, the manifold pressure hardly shows a blocked or missing line, so
  `olf`'s pressure check can not confirm that a cassette is connected.
* `~/src/choice/arduino/` has old stepper code by Tom: `stepper_test/`, and `loader/`,
  which drives motorized rotary selectors (200 steps/rev, 8x microstepping).

## Still to find out from Tom

Tom will get back with the photos.

1. What has to be done by hand between recordings now, other than changing vials? Does
   anything else limit how short the gap can be?
2. Should the 5 leftover valves do anything? Not needed to start: assume they are unused.
3. Photos: the space around the current vials from the front, side and above, with a
   ruler in view; the carrier tube and where it ends at the animal; anything that moves
   or must stay reachable (objective, stage, doors, light shielding).
4. A photo of the labels on the steppers and drivers, and which power supplies there are.

## Suggested next steps

1. Get the answers and photos, and check whether 5 cassettes fit, or else 3, side by
   side or one behind the other.
2. Price B against A for that number of vials. If B is affordable and fits, stop there.
3. For A, test one line on the bench before any CAD: an orifice, a Y, two soft tubes, and
   a clamp. Measure the force to close at 8 psi, leakage, and flow after a few days pinched.
4. Check onset timing with and without the extra branches, ideally with a PID
   (photoionization detector) if the lab has one.
5. Then add the selector to this repo: sizes in `params.toml` and `dock/params.py`, parts
   in `dock/parts.py`, bought parts in `dock/reference.py`, checks in `dock/verify.py`,
   and tests in `tests/test_dock.py`. `make` builds it, `make test` runs the tests.

The restrictors and regulator have not been tested on a rig either. Settle those first,
since every option builds on them.
