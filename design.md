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
blocked one quietly gets less. `olf-line-pressures --regulator` finds blocked lines
before an experiment, with nothing to change on the rig: it uses a flow low enough
that the regulator stays shut. The carrier air also passes the regulator's rubber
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
