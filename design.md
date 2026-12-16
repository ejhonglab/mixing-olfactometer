# Design decisions

## Constant pressure, with an orifice per line setting the flow

The goal is any mixture of the connected odors, at a constant total flow,
without having to keep the number of open lines constant.

Both MFCs feed the valve manifold together, at 2 L/min. A back-pressure
regulator at its far end holds it at about 8 psi, and the regulator's outlet is
the carrier line. Each open line then gets 200 mL/min through its orifice,
whatever else is open, and the regulator passes the rest:

| Odors open | Per odor | Carrier | Total |
|---|---|---|---|
| 0 | | 2.0 L/min | 2.0 L/min |
| 1 | 200 mL/min | 1.8 | 2.0 |
| 5 | 200 mL/min | 1.0 | 2.0 |

So an odor is diluted 10 times, alone or in a mixture. The normally open valve
has nothing left to do: it is unplugged, and its outlet capped.

With plain tubing the flow of a line is decided by its filter, whose pressure
drop is small and differs between vials. An orifice that drops much more than
any filter makes those differences matter little, and since flow through it goes
roughly with the square root of pressure, an error in pressure only becomes half
as large an error in flow. The regulator has to hold 7.4 to 9.0 psi to keep
the flow within 5%, or 7.8 to 8.6 psi for 2.5%.

What is left is how well the orifices match. They are sold with ±0.0005 in on
a 0.005 in hole, so they have to be measured and sorted. `report.md` estimates
the result for the orifice in `params.toml`. The filters' pressure drops in it
are guesses: `olf-line-pressures` (in
[olfactometer](https://github.com/tom-f-oconnell/olfactometer)) measures them, but
only with the regulator's outlet capped, so that all the air goes through the line.

What this gives up: no MFC forces the flow through a line any more, so a partly
blocked one quietly gets less. The carrier air also passes the regulator's rubber
seals, which may call for a charcoal filter after it.

### The fallback: always five lines open

If the regulator does not hold the pressure well enough, one MFC can feed 1 L/min
to a fixed number of open lines instead: the odors, and solvent vials for the
rest. The orifices are the same, but the normally open valve then carries all of
that flow between pulses. It needs a larger one, M-11 or M-12, and has to switch
together with the odor valves. The other MFC supplies the carrier, also 1 L/min.

A needle valve in the regulator's place is cheaper, but the flow per odor would
fall from 200 mL/min with one line open to about 140 with five.

## Orifices in the valve manifold, rather than in a plate at the dock

Tubing between a valve and its restrictor stays under pressure when the valve
shuts, and empties through the restrictor. With 500 mm of tubing there, a line
keeps flowing for about 0.17 s; with the orifice right at the
valve, for a few milliseconds. It also keeps them off the part that is handled.

`restrictor.at = "dock"` puts them in the dock's upper block, which makes that
block the restrictor plate. The thread is the same, so it can be tried either
way with the same parts.

No McMaster part was found for the orifices: nothing with a 10-32 thread and a 0.004 to
0.006 in orifice.

## The seal

O-rings seal one metal junction block against the other. The printed parts hold
and squeeze, but none has to be airtight, flat or smooth.

The yellow plate is the hard stop. It is thinner than the O-rings by the wanted
squeeze, so pushing harder on the lever does not squeeze them further, and all
six get the same.

## The lever

* It is on the rig's half, so that a carrier, of which there are many, only
  needs one printed part and two shoulder screws.
* The slots are spirals, shallow enough that friction holds them at any angle.
  That makes it tight wherever the tolerances happen to put the end, rather than
  at one fixed angle as with an over-centre latch.
* The inner wall of the slot pushes the halves apart when opening, so that
  nobody pulls on the tubing.
* The alignment keys are upright at the back and sloped at the front. They print
  without support, and only fit one way round, so lines cannot be swapped.

## Outlet tubing

The thin PTFE tube after a vial, pushed over a 16 gauge needle, can stay. Behind
an orifice its pressure drop hardly matters (roughly 0.3 kPa for 30 cm at
200 mL/min, against 56 kPa). Length matters for timing, about 4 ms per cm, so
keep the tubes short and equal. A loose sleeve over the middle protects a thin
tube without making the ends harder to push onto the needle.

## Swapping sets: pinched tubes, rather than cassettes that move

[swapping.md](swapping.md) compares the ways to exchange cassettes by machine.
The one that is designed here leaves every cassette where it is, with its
outlets on the carrier tube, and only switches which set gets air:

* Each line splits after its orifice into one soft tube per set, and a bar per
  set pinches its tubes shut. Nothing docks or undocks, the vials' outlets are
  not touched, and the moving part only meets clean air, through a tube's wall.
* A vial of a set that is shut is in the state a vial behind a shut valve is in
  now: inlet closed, outlet open to the carrier.
* The orifice is before the split, so a pinched tube only has to hold the
  pressure of filter and vial, and the evenness between lines is not affected:
  an open tube's drop is small next to the orifice's.
* Only odors within a set can be mixed.

### The cams

* The shaft is hexagonal, so every cam is the same part, put on one flat further
  round than the last, and cannot slip. Six flats are five sets and a position
  that shuts them all.
* Each bar is a closed frame around the shaft, and its cam lifts it by the
  inside of its top. The pinching edge, the springs and the cam are then all in
  one plane, and the bar is one section that prints standing on its end.
* A cam against a flat face has to be convex, which fixes its shape: the round
  part, and a lobe whose top is an arc around the shaft, joined by straight
  flanks. With only 60 degrees between positions it is as gentle as it can be.
  Most of the torque is needed at the start of a lift, where the flank is
  steepest. Friction adds about a third to that, and more while the bar of the
  set before is still up on its cam.
* On the arc, a bar pushes straight at the shaft and does not turn it. So a set
  stays open with the motor off, anywhere within 6 degrees of its position,
  which also covers the play of the cams on the shaft (about 3 degrees).
* On the way from one set to the next, both are partly open. That is why the
  selector may only move with every odor valve shut.

### Springs set the force, and ribs limit it

* Springs, not the cam, pinch the tubes, so the force does not depend on print
  tolerances or on how far the tube has worn. It is `tube.force` times
  `spring.margin`, and the lid's height follows from the springs in `params.toml`.
* Ribs between the tubes stop a bar before it can squeeze them to less than 70%
  of their two walls, which should help tubes that stay pinched for days.
* The lid takes the force of every spring, all the time. Its screws go into
  steel nuts in the walls, every 60 mm or so.

### An encoder that knows where the shaft is at power-up

* A magnet on the far end of the shaft, read by an AS5600, gives the angle
  without homing: homing would have to turn the shaft, and open sets, to find
  out where it is. At the far end, it also shows that the whole shaft turned.
* Its analog output goes to the Arduino, so two selectors need no I2C addresses.
* The zero key holds the coupler at a position, against the floor, to within
  about a degree. Holding it at 0 and then at 1 gives the encoder's zero and
  which way it counts.
* The encoder shows where the cams are, not whether a bar came down again. A
  bar that sticks up would leave a second set open. Springs that push with
  27 N per bar make that unlikely, and a switch per bar could be added if it
  happens.

### What is estimated

* The force to pinch a tube shut (3 N) is a guess, and so are the friction of
  cam on bar (0.25 dry) and the volumes of tubing in `report.md`.
* The motor is asked to hold twice the torque the cams need dry: 0.54 N m, which
  is a strong NEMA 17. Greased cams, or weaker springs once the tube's force is
  known, would do with a common 0.4 N m one.

### The magazine

It is a sketch (`dock/magazine.py`), to see whether ten cassettes fit near one
carrier tube and what that does to delays:

* Every cassette faces outwards, in one layer, so each vial, lever and row of
  needles can be reached with the others in place. Two deep would fit the space
  assumed in swapping.md better, but the back row could only be loaded first,
  and the dock's lever needs the room in front of a cassette.
* That gives four places on the front and four on the back in two levels, and
  the fifth set goes on one end. The other end stays open, for the carrier tube
  and for a hand to reach the needle clamps.
* A level needs room above its cassettes for the connectors, which is why two
  levels come to 595 mm rather than the 475 mm assumed.
* Both cassettes of a set meet the carrier tube at the same place, on opposite
  sides, as now. The sets differ in onset by their place along the tube, by up
  to about 140 ms, which has to be measured and corrected for.

## Not settled

* Whether the cheap regulator holds its pressure at 1 to 2 L/min, and how fast it
  responds when valves switch. It can be tested with the MFCs alone, by stepping
  their total from 2 down to 1 L/min.
* The olfactometer software's config generator does not allow mixtures within one
  manifold.
* The software can read the pressure sensor, and warns about odor lines that need
  unusual pressure. But the regulator hides most of that: with the pressure held,
  a missing vial or blocked line hardly changes it. Detecting those would need a
  flow measurement.
* The regulator, sensor and tee in the pictures are only sketches. Which valve is
  the normally open one is arbitrary there.
* Strength, O-ring force and hand force are simple estimates. The yellow plate's
  thickness and the fits will need a test print.
* The bought parts are simplified models, measured from the existing FreeCAD
  files. Check the junction block's length and hole spacing on a real one.
* The blue half hangs from its tubing when it is off, as the current quick
  disconnect does. An orange frame screwed to the rack would give it a place to park.
* The yellow plate is held in its grooves by friction only.
* The selector: whether silicone tubes seal at the force assumed, and open again
  after days of being pinched. How to hold the 24 tees of a selector, which now
  just hang in the tubing. The firmware has only run against a simulation.
* The magazine: how a cassette hangs on the frame, how the frame goes into the
  rig and comes back to the same place, and whether there is room for it at all.
