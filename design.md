# Design decisions

## One slot per line, with the restrictor setting the flow

The goal is any mixture of the connected odors, at a constant total flow. A
fixed number of lines ("slots", 5 of 80 mL/min here) is always open: the odors
in the mixture, and solvent vials for the rest. One MFC feeds them all.

With plain tubing the split is decided by the filters, whose pressure drops are
small and differ between vials. An orifice that drops much more than any
filter makes the filters' differences matter little, and since flow through it
goes roughly with the square root of pressure, an error in pressure only
becomes half as large an error in flow.

What is left is how well the orifices match. They are sold with ±0.0005 in on
a 0.004 in hole, so they have to be measured and sorted. `report.md` estimates
the result for the orifice in `params.toml`. The filters' pressure drops in it
are guesses: `olf-line-pressures` (in
[olfactometer](https://github.com/tom-f-oconnell/olfactometer)) measures them, and
with M-4 orifices it needs `-q 80`, because its default flow would take about
22 psi.

## Orifices in the valve manifold, rather than in a plate at the dock

Tubing between a valve and its restrictor stays under pressure when the valve
shuts, and empties through the restrictor. With 500 mm of tubing there, a line
keeps flowing for about a quarter of a second; with the orifice right at the
valve, for a few milliseconds. It also keeps them off the part that is handled.

`restrictor.at = "dock"` puts them in the dock's upper block, which makes that
block the restrictor plate. The thread is the same, so it can be tried either
way with the same parts.

No McMaster part was found for this: nothing with a 10-32 thread and a 0.004 to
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
an orifice its pressure drop hardly matters (roughly 0.1 kPa for 30 cm at
80 mL/min, against 31 kPa). Length matters for timing, about 10 ms per cm, so
keep the tubes short and equal. A loose sleeve over the middle protects a thin
tube without making the ends harder to push onto the needle.

## Not settled

* Strength, O-ring force and hand force are simple estimates. The yellow plate's
  thickness and the fits will need a test print.
* The bought parts are simplified models, measured from the existing FreeCAD
  files. Check the junction block's length and hole spacing on a real one.
* The blue half hangs from its tubing when it is off, as the current quick
  disconnect does. An orange frame screwed to the rack would give it a place to park.
* The yellow plate is held in its grooves by friction only.
