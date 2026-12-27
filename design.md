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
It should also usually mix a single odor better, as the other lines' air stirs the
carrier tube, but not in every case ([mixing.md](mixing.md)).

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

## The outlet at the fly

The carrier tube has to end under the fly, pointing up at about 40 degrees,
and the fly is only 10 to 30 mm higher than the tube is in the magazine. The
ways to get there:

* **Bend the end of the tube up, in a printed guide.** Chosen. The air only
  touches PTFE, the angle and the radius are set by the print, and the rest of
  the tube stays level.
* An elbow fitting. It adds a second material and edges where odor can stay.
* Tilting the whole tube, as on the rigs now. Over the length of the bed, 30
  degrees is about 100 mm of height, which the cassettes around it do not leave.
* Standing the magazine lower. It already stands on the table.

The guide is carried by a post of the rig and not by the magazine. The rigs
line the outlet up with the fly by moving a breadboard and two thumbscrews,
and a 10 kg magazine on locators cannot be nudged like that. The free stretch
of tube between the two takes up the difference. Held level at both ends and
offset by d over a length L, it bends no tighter than L squared over 6 d: a
30 mm drop over 117 mm is a 76 mm radius.

This bend and the quarter turn before it also mix the odors, which a straight tube
of the same length hardly does ([mixing.md](mixing.md)).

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

### A rack for the tees

* Each line needs one tee less than there are sets, 24 for a selector of six
  lines. They are too small to hold by themselves (a 1/16 in tee is 13 mm
  long), so the rack holds the tubes instead: a plate in front of the inlets,
  with a hole for every tube, in one row per line. A tee is pushed onto its
  tube behind the plate and cannot come through.
* The rows are one above the other, so each line's tees and the pieces of tube
  between them run straight along the back of its row, clear of the others.
* A printed manifold would save the tees, but its small barbs would have to be
  airtight, and a leak after the orifice takes odor flow away. A bought manifold
  with 10-32 ports holds several mL per line.

### The magazine

All cassettes hang on one frame, which is loaded on the bench and carried to
the rig (`dock/magazine.py`, `dock/frame.py`):

* Every cassette faces outwards, in one layer, so each vial and row of needles
  can be reached with the others in place. Two deep, the back row could only be
  loaded first.
* Two levels give four places on the front and four on the back, and the fifth
  set goes on one end, out past the others. The other end stays open for the
  carrier tube. Three
  levels would hold five sets on the front and back alone, and fit a rig with a
  meter of height (`magazine.levels=3`), but the outlet tubes get longer, and
  those carry odor. So the height is used for the selectors and docks instead.
* The frame is 20 mm extrusion with bought corner brackets: a post behind each
  column of cassettes, and one behind those on the end. Only the parts that
  touch a cassette or a tube are printed.
* The frame is as narrow as it can be: 237 mm with the filter bars. The
  downstairs rig has a strip about 290 mm wide between its left wall and the
  microscope's head, and nowhere else for something 810 mm tall. So the front
  and back posts stand 20 mm apart, against the bar under the carrier tube. A
  first version had them 126 mm apart, with the end cassettes between the
  rows, and was 323 mm wide.
* Posts that close to the tube leave no room for a needle clamp beside them.
  The rows of needles skip the posts, and the bed is notched around them.
* On that rig the fly is not in line with the magazine, so the carrier tube
  turns a quarter circle past the open end. That is 140 mm more tube, and
  about 0.13 s more delay.
* A cassette hangs by a dovetail on the back of its own post, in a cradle on
  the frame's post. Both are plain extrusions of one section, printed standing
  up, so the dovetail's faces are smooth and the load is across the layers
  only in the screws' counterbores. The cradle carries its set's number, since
  a cassette in the wrong place means mislabeled odors.
* Both cassettes of a set meet the carrier tube at the same place, on opposite
  sides. Their clamps are 2.5 mm apart along the tube, so that the needles
  alternate and cannot touch. The tube lies on a bed whose top is the table the
  clamps slide on, with a fence between rows, so a row goes in straight next to
  nine others.
* The post behind the end cassettes stands in the middle, where the carrier
  tube would otherwise start. The rows are ordered to keep the longest outlet
  tube as short as it can be: 300 mm.
* The sets differ in onset by their place along the tube, by up to about
  160 ms, which has to be measured and corrected for.
* The selectors are on top, so tubes to the lower cassettes are almost a meter
  long. That is clean air before the filters, and adds up to about 25 ms before
  an odor starts to move (`report.md`), which differs between cassettes by up
  to 9 ms.
* The existing lever dock joins the magazine to the valves: two of them,
  whatever the number of sets. The cassettes' own blocks are not used.

### The filter bar

It replaces the luer lock of each vial, which is the connection that had to be
made by hand most often:

* The seal is an O-ring on the end of each tube, pressed onto the rim of the
  hub on top of a filter. A luer taper would seal better, but it wedges: lifting
  a bar of six tapers would lift the vials with it. Only clean air passes here,
  so a soft seal is acceptable.
* Each seal has its own leaf spring, printed as part of the bar, since filters
  glued into caps by hand will not be equally high. A spring is bent 3 mm by a
  hub of nominal height, so 1.5 mm either way changes the force by half. The
  springs are long and thin enough to stay below about 1% strain.
* The force is low, 1.5 N, because that is what a PETG spring of this size
  gives without creeping, and a filter only drops a few kPa. A blocked line
  lifts its seal at about 40 kPa and vents, rather than reach the full 8 psi.
* A funnel around each seal catches a hub that leans by up to 4 mm.
* **All of this rests on the shape of the filters' tops, which was not
  measured.** It is a first piece to print and try on one cassette.

## Not settled

* How evenly odors are mixed when they reach the fly. A simulation says poorly on the
  rig as it is now, and well with a bend in the tube, but nothing was measured
  ([mixing.md](mixing.md)).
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
  after days of being pinched. The firmware has only run against a simulation.
* The filter bar: the height, diameter and lean of the filters' hubs are
  guesses, and so is whether an O-ring seals on their rims with 1 to 2 N.
  Syringe flanges may also be in the way of the part that slides on the post.
* The magazine: the frame's stiffness was not calculated, only its size, and
  two brackets per joint are assumed to do. Whether 11 kg and 0.8 m can be
  carried into the rig past what is there. A cassette hangs from the top of its
  post only, so its lower end can swing a few mm.
* Where the selectors' driver, Arduino and cables go, and a cover that keeps
  the driver's LEDs dark.
