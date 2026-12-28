# Handoff: exchanging a few vial cassettes automatically

Notes for whoever continues this. **Option A below is now designed, as the pinch
selector and the magazine in [selector.md](selector.md). Nothing is built or tested
yet.** Read
[design.md](design.md) first. "What is designed now" says where the design ended
up, and "Suggested next steps" what to do first. The rest is as it was written
before the design, and still holds unless one of those two says otherwise.

* A **cassette** is the 6-vial carrier of the current design.
* A **set** is everything connected during one recording: on the 12-valve system, two
  cassettes with 11 vials in total (6 + 5), one for each odor valve.

## What was asked

Tom asked whether the current design needs much rework to exchange a few cassettes
automatically, and how to make that. Known so far:

* Tom has steppers and drivers in a variety of sizes, with photos to follow. **Plan with
  standard, suitably sized ones** for now. Tom does not expect this to be a problem.
* Space inside the recording rigs is somewhat constrained. **Assume twice the dimensions
  of a cassette on each side** of the carrier tube for now. See "Space to design for".
  Later: **there is more height than that, about a meter**, particularly in front.
* Start with the rig in `photos/rig.jpg`. Both of its manifolds are in use, but **it can be
  reorganized**.
* Sets switch **between recordings, within one animal**. So the animal is in place,
  and ideally nobody has to do anything in between (now, that gap usually needs manual
  work). The gap should be as short as possible without causing other problems.
* **5 sets is the goal**: 5 recordings, 10 cassettes, up to 55 different odors. 3 sets
  (6 cassettes, 33 vials) would still be useful. All are loaded before the animal's first
  recording.
* The outlet needles of a set's two cassettes now go into the thick PTFE carrier tube in
  two rows, about 90 degrees apart around it and interleaved. Tom expects the layout has to
  change to swap both at once.
* **As few connections by hand as possible**, and not two per vial as now. See "Fewer
  connections by hand".
* **Vials do not stay in the rig, or in a fixed place.** There is not enough space to keep
  all odors in there, so they are loaded for an experiment and stored elsewhere.
* **What is done by hand now, which ideally would all go away:**
  * Outside the rig, per cassette: put in the vials, connect up to 6 luer locks, and slot
    each outlet needle into the clamp.
  * In the rig, per cassette: disconnect the last one (release bar, and pull the 6 needles in
    their clamp out of the carrier tube), take it out of the box, press in the 6 quick
    connects of the next one, and insert its row of 6 needles.
* The filters are **mainly to keep odor out of the tubing and valves**. One big filter just
  after the house air handles most of the cleaning of the supply.
* **Filters should be connected to their vials no longer than needed**, since odor diffuses
  back into them. Now they are put on typically a few minutes before the experiment, and at
  most about an hour. Tom thinks this part of the design should probably be improved too.
* Lines are flushed at the end of the day, typically not between recordings.
* **Odors in different sets never need to be mixed.** They will be split so that
  this is not required.
* It should support both the 12 and 18-valve systems eventually. **Start with the 12-valve
  one**. Swapping only one cassette at a time is fine for a first version, if that helps.
* Earlier requirements still apply: about 5% evenness between lines, constant total
  flow, any mixture (now only within what is connected at once), consistent onsets, each
  filter staying with its vial, no new MFCs, and little added cost per odor.

## Short answer

* Valves, orifices, regulator, MFCs and cassettes: no rework.
* The dock: can stay as it is for loading cassettes by hand, one per place, or be left out
  if a bar joins the filters directly (see "Fewer connections by hand"). Only if a machine
  has to close it (options C and D) would the lever be replaced.
* **The vial outlets are the real problem.** The dock only connects the clean air going
  in. Each vial's outlet is a needle and PTFE tube pushed into the carrier tube by hand.
  Exchanging cassettes by machine means either docking those too, with seals that touch
  odor, or leaving the outlets of all cassettes connected.

The recommendation is option A: leave all outlets connected and **do not move the
cassettes at all**, only switch which set gets air. The open question is whether 55 vials
fit close enough to the animal. If they do not, see "If they do not fit".

## What is designed now

* **The pinch selector** (`dock/selector.py`, pictures in [selector.md](selector.md)): option A,
  for one cassette of each set. It is built from `params.toml` for 6 or 5 lines
  and 2 to 5 sets, and a build checks it: nothing collides as the shaft turns,
  only one set is open at a position, the springs and the motor are strong enough.
  A rack in front of it holds each line's tees.
* **Its control** (`control/`): firmware for a separate Arduino, `select_set.py`,
  which opens a set and fails unless the encoders confirm it, and `run_sets.py`,
  which runs one `olf` config per set, or `olf-flush` on every set. The firmware
  has only run on a computer, against a simulated motor and encoder.
* **The magazine** (`dock/magazine.py`, `dock/frame.py`): a frame of 20 mm
  extrusion that holds ten cassettes, the carrier tube, both selectors and the
  lower halves of two docks. Printed hangers and cradles hold the cassettes, a
  printed bed holds the carrier tube and guides the needle clamps, and two
  locators on the breadboard bring it back to the same place.
* **The filter bar** (`dock/tops.py`): one per cassette, in place of the luer
  locks. It follows "Fewer connections by hand" below, with an O-ring on each
  filter's hub rather than a slip tip. Its sizes are guesses about the filters.
* **Parts with sources and prices**, in [selector.md](selector.md#parts-to-order), and two check
  valves to test in place of filters, in the [README](README.md#for-trying-other-vials).

Where it differs from the notes below:

* **No home switch.** An absolute magnetic encoder on each shaft gives the
  position at power-up, and after every move. It does not see a bar that fails
  to come down (design.md).
* **A motor per selector**, and the firmware checks that both agree. One shaft
  for both would be 380 mm long.
* **All cassettes face outwards**, in one layer: 6-vial ones on the front, 5-vial
  ones on the back, and the fifth set on one end. Two deep, the back row could
  not be reached.
* **It uses the height.** Two levels of cassettes, the selectors and the docks
  come to 810 mm, of the meter there is. It is 431 mm long and 237 mm wide with
  the filter bars (476 mm with the docks' levers on top), so the two sides are
  97 mm apart, and weighs roughly 11 kg. It is that narrow to stand beside the
  microscope's head (selector.md, "On the downstairs rig").
  Three levels (`magazine.levels=3`) would free the end, but make the outlet
  tubes longer.
* **Fewer sets do not save a level.** One level holds two sets. Three or four
  sets need two levels, and then leave the end free.
* **Sets differ in onset** by where their needles are along the carrier tube: up
  to 159 ms between the first and last of five rows. Outlet tubes
  are 300 mm, about 119 ms, for every vial. The olfactometer software saves its
  estimate of the whole delay with each recording (selector.md, "The magazine").
* **The cassettes' blocks and a dock per cassette are not used.** A cassette's
  tubes come straight from the selector to its filter bar. Two docks join the
  whole magazine to the valves.
* **A magazine holds its cassettes' vials in place, not the vials of a day.**
  Cassettes are still loaded with vials one by one, on the bench.

Not designed: a top that replaces the glued filter (lid, check valve), which
waits for the check valve test, and where the selectors' electronics go.
[septum_vials.md](septum_vials.md) discusses stock vials with a septum,
pierced by needles on the rig, as a way to make no tops at all.

## What the photos show

Tom sent photos of a rig, an empty cassette, vials, needle clamps, and the electronics of
the 18-valve rig, which is upstairs. They are only on Tom's computer, in `photos/` in this
repo's folder, and not in git, since the repo is public. All sizes here are read off the
photos, so measure before relying on them.

**The rig to start with** (`rig.jpg`)

* It has **two 12-valve manifolds**, both in use. Each seems to have 11 normally closed
  valves (yellow caps) and one normally open (bare metal). With all 22 odor valves, **two
  sets would need no selector at all**. But `dual_manifold2.yaml` and `single_manifold2.yaml`
  each use only 12 valve pins, so count the driver channels first.
* Everything stands on a black breadboard, about 12 in (305 mm) wide going by the 1 in hole
  spacing of the table. The enclosure's opening is not much wider.
* The carrier tube is clamped to a horizontal post, parallel to the front edge, above
  about the middle of the breadboard. One row of 6 holes is visible in its side.
* One manifold is at the left end of the tube, and the other behind it. So the free floor is
  mainly in front of the tube, and there is hardly any behind it.
* There seems to be a lot of free height above.
* The walls are metal mesh. Tom's boxes are mainly to keep light out. One has mesh to also
  block electrical noise, but electrical recordings have hardly been done at the same time,
  if ever. So **noise from a stepper is not a main concern**, but the box must stay dark:
  cover any LEDs on boards inside it, and make new doors light-tight.

**The cassette and vials** (`cassette.jpg`, `vials.jpg`)

* The filters are 5 mL syringe barrels with black filling, glued into the vial caps. They
  lean, differently on each vial, and their flanges are wide. The CAD model draws a much
  slimmer, upright filter. So the depth of a loaded cassette is more than the model's, and
  the 35 mm spacing guessed below is probably too tight. Measure a loaded one.
* The block's tubes end in luer locks, which go on the needle at the top of each filter.
  They have to be connected by hand for each vial, as well as the outlets.
* Later: the vials are scintillation vials, and air goes in and out of each filter through
  a 16 gauge needle. The bottom of the upper needle's plastic hub is flush with the top of
  the syringe. The lower one's is about flush with the top of the vial's cap, or a couple
  of mm above it, because of the adhesive. So what a filter bar seals on is the hub of a
  needle, a female luer, which stands a hub's length above the syringe.
* The cassette is labeled with a number, and its places with valve pins.

**The needle clamps** (`needle_clamps.jpg`, and on the tubes in `vials.jpg`) are as in the
`6channel_quick_disconnect` repo.

**Electronics of the upstairs, 18-valve rig** (`upstairs_*.jpg`)

* Three MIC2981/82 chips of 8 channels and three DB9 cables, so 24 channels. Ribbons go to
  Arduino pins 37-44 and 45-52, and a third to 2-8. `single_config_yang.yaml` uses 37-53
  and 2, which is 18. So
  **about 6 channels (pins 3-8) seem to be spare**. Check with a meter that they reach the
  third cable before relying on it.
* One thin red wire from pin 53 crosses the board, and where it ends is hidden.
* The analog pins seem free, for the pressure sensor.
* The photos do not show how much space there is around the vials.

The electronics are outside the enclosure, with cables passing through its wall.
The stepper's driver and controller can probably go there too, which keeps most of their
noise outside. The motor cable should then be shielded.

## Layout, with both cassettes of a set swapped at once

With option A, the two cassettes of a set need not be near each other, since only tubing
decides what belongs to a set. So the carrier tube can stay in the middle:

* All the 6-vial cassettes go on one side of it, and all the 5-vial ones on the other. Set
  1 is the first on each side, and so on.
* Each side has its own selector, of 6 and 5 lines, next to its cassettes. Either one
  shaft turns both, or each has a motor and the software checks that they agree.
* For a first version, build only the 6-line selector, and leave the other side as it is.
* The 18-valve system has 17 odor valves, so it would take three such selectors.

Design for 5 positions, even if the first one built has fewer.

**Onset times need care.** Two things add up, and should be about equal for every vial:

* Outlet tubing: about 4 ms per cm (design.md). Make all 55 the same length.
* Where the needle enters the carrier tube: at 2 L/min in its 1/4 in bore, air moves about
  1 m/s, so 10 cm further from the animal is about 95 ms later. Keep the rows of holes
  close together, and measure the delay for each set.

## No loading steps in the rig

Option A removes the steps between recordings, but if cassettes are loaded one at a time, the
same steps are still needed 10 times before the first one. **So try to make everything after
the valves one removable unit**, a "magazine", that is loaded outside the rig:

* It holds all the cassettes, the selectors, and the carrier tube with all outlet needles.
  The clamps are then inserted at the bench, with good access, rather than in the box.
* The only connections in the rig are the 11 air lines, the carrier air, the stepper's plug,
  and the end of the carrier tube at the animal. The **lever dock of the current design**
  suits the air lines: two of them, for 6 and 5 lines, however many sets there are.
* It slides onto a rail or pins, so that the carrier tube's end returns to the same place.
  The thinner tube that slides inside its end now can stay, to adjust the distance.
* A second magazine could be loaded while the first is in use.

Check early whether it is too big or heavy: at the space assumed below, both sides together
are over 200 mm deep, plus the tube between them, 356 mm wide and 480 mm high. The opening of
the box should not be a problem: Tom's box is custom, made of aluminum extrusion and
cardboard, and **can be changed as needed**. So a door or rails for the magazine can be
part of the design. It still must not bump the animal's setup. If one unit does not work, make one magazine per side, or per level, each with its own piece of carrier tube
or with needle rows that go in together.

## Fewer connections by hand

Tom sees it as a flaw that each vial needs two connections. Now they are:

* **Outlets:** already pushed into the carrier tube 6 at once, by the clamp in the
  `6channel_quick_disconnect` repo. Each needle still has to be snapped into the clamp first,
  but its clamp top can stay on it for good. Keep this, and build on it.
* **Air in:** one luer lock per vial, between the cassette's block and the filter. **This is
  the one to get rid of**: 55 of them for 5 sets.

The aim is two actions per cassette and none per vial, so 20 for 5 sets:

1. **Join all 6 filters at once.** Each filter has a luer hub on top. Try a bar with 6 plain
   luer slip tips, that pushes into all 6 hubs together, in place of the luer locks:
   * The filters lean, so a comb on the cassette has to hold the hubs upright and in line.
   * Let each tip move a little, and give it a funnel, to allow for hubs at different heights.
   * Only clean air passes here, so O-rings or soft seals are fine too, if slip tips leak or
     need too much force. Test on one cassette of existing vials before any other rework.
   * If the bar's 6 tubes go straight to the selector, the bar is the only inlet connection,
     and the cassette needs neither its block nor a dock. Otherwise, the dock is a third
     action per cassette.
2. **Outlets with the clamp, as now.** A guide on the carrier tube could help it go in
   straight, next to 9 others.
3. **Later, perhaps both with one lever.** Harder, as the outlet tubes have to be short and
   of equal length.

Since vials are loaded for each experiment, what counts is the work to load and unload one.
Random assignment of odors to pins, as the `basic` generator in olfactometer does, then
costs nothing extra.

## Keeping odor out of the filters, and whether they are needed

A filter is open to its vial through a needle for as long as the two are joined. As a rough
idea, a 21 gauge needle 25 mm long (a guess, check the real ones) lets through about as much
odor per day as 5 mL of the vial's headspace holds. Wider or shorter is worse.

Now they are joined for an hour at most before use. **Loading all 5 sets before the first
recording makes this worse**: a recording takes about 30 minutes, 45 at most, so the last
set would wait 2 to 3 hours for the four before it, plus gaps and loading. By the rough
number above, 3 hours is about 0.6 mL of headspace, against 0.2 mL for one hour. So a
check valve or passage that cuts diffusion to about a third would match the worst case now.
To replace the filters, it would have to do much better than that.

**Could check valves replace the filters?** The filters are there mostly to stop odor from
going back up. A check valve right before each vial might do that instead, and then there
would be no filter to saturate, lean, or connect. Cassettes could also be shorter and less
deep, which would help most with the space.

* It must open at a low pressure, the same for every line. Small differences matter little
  next to the orifice's 56 kPa.
* It touches odor, so its material matters, and it should stay with its odor or be cleaned.
* It has to seal well against diffusion with hardly any pressure to hold it shut, which many
  do not. **Test it**: leave one on a strong odor for a day, then check the air side with a
  PID, against a filter and against nothing. [check_valve_test.md](check_valve_test.md)
  says how.
* The selector already helps. Tubes of unselected sets are pinched shut, so odor from them
  can only reach as far as the selector, not the valves. The tubing after the selector
  would still see different odors from day to day. One small filter per line just before the
  selector could protect the valves further.

If that fails, keep one filter per odor, as follows.

**With filters: separate tops, closed by one lid per cassette.** This would replace the
glued caps, and could make the connections above part of the same action:

* Each odor has its own top, with its filter, a short passage into the vial, and the outlet
  tube and needle. So a filter still only ever sees one odor. Tops are made in a jig, so all
  filters are upright and equally high.
* In storage, the vial has a plain cap, and its top is kept apart from it, as the filters
  are now.
* To load: uncap 6 vials, put them and their tops in the cassette, and close the lid. It
  presses all 6 tops onto the vials' rims, and the 6 air inlets onto the filters.
* To unload: open the lid, and put the plain caps back on.
* The seal at the rim touches odor, so it has to be PTFE-faced or similar, as in vial caps.
  Check the force it needs for 6 vials at once, and that it seals at the pressure there.

This is more to develop than a bar for the existing vials. The bar is still worth testing
first, since the lid needs the same joint to the filters.

**To limit diffusion while loaded,** which the lid does not:

* A check valve between filter and vial, as above.
* Or a longer, narrower passage, as long as its pressure drop stays small too.
* Loading sets just before they are needed would also work, but needs someone there.

The pinch selector does not help the filters: it shuts the tube before them, not after.

## Options

### A. Fixed cassettes, with a motorized pinch selector (designed: see selector.md)

Split each line after its orifice into one soft tube per set. One bar per set pinches its
tubes shut, held by springs. A camshaft turned by a stepper lifts one bar at a time, with
another position where all are shut. For 5 sets that is 6 positions, and 55 pinched tubes
in all (30 on one side, 25 on the other).

* One or two motors, no docking, and only clean air passes the moving part. An unselected
  vial is in the same state as one behind a closed valve now: inlet shut, outlet open to
  the carrier.
* After the orifice there is only the pressure of filter and vial (guessed at 0.3 to
  3 kPa), so the pinch need not hold 8 psi in normal use. A blocked line can reach 8 psi.
* A cam with flats or detents can stay in place unpowered, so the driver can be off
  while recording.
* Needs, per added set, 11 more branches and 11 more holes in the carrier tube.
* Only odors within one set can be mixed, which is fine here.

To work out: pinch force and life of the tubing (measure, do not guess), whether tubes
left pinched for days reopen fully, the added volume and its effect on onsets, whether
that is equal across lines, and contamination from 55 rather than 11 outlets on the
carrier tube, which stay open to it all day. `out/report.md` now estimates the added
volume (up to about 2.8 mL in the magazine, where the tubes to the lower cassettes
are almost a meter long) and what it does to onsets (3 to 25 ms, the same for every
line of a cassette). The rest still has to be measured.

### B. No mechanism: a valve and orifice per vial

The baseline to beat, even though mixing across sets, its main advantage, is not
needed. It has no moving parts near the animal, and switches instantly. Each added set
needs 11 more valves (Clippard EV-2M-24-L), orifices and driver channels, and room on
manifolds: 44 more of each for 5 sets, or 22 for 3 (fewer if a second manifold is there
already). 55 valves would also take most of an Arduino Mega's 70 pins. So A very likely
wins, but no valve price is in the repos to confirm it.

### C. A dock head that moves between fixed cassettes

The blue half moves sideways along the row, then down onto one cassette's orange half.
Reuses the current seal, but needs two axes and moving tubes. Only worth it if A's
pinching fails. Undocked inlets must be closed (see below).

### D. Cassettes that move to a fixed dock

Two axes: a stage that carries the cassettes, and a lift that closes the dock. Either
the outlet tubes flex along with the cassettes, which gives up most of the benefit over
A and C, or a second dock is needed for the outlets. Choose this only if cassettes must
be loaded away from the animal, or if they can not all be kept near it. With two cassettes
per set, it would have to move and dock both at once.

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

Floor space, with cassettes one behind the other **on each side** of the carrier tube, and
before any mechanism:

| | As they are (52 mm each) | On a shared frame (35 mm each, a guess) |
|---|---|---|
| 5 sets | 2 areas of 180 x 260 mm | 2 areas of 180 x 180 mm |
| 3 sets | 2 areas of 180 x 160 mm | 2 areas of 180 x 110 mm |

### Space to design for

Until Tom measures, assume twice each dimension of a cassette on each side of the carrier
tube (confirmed), and try to fit the assembly in that. With the model's sizes, that is
about **356 x 104 x 480 mm** (width, depth, height) per side:

* That is 8 places: 2 wide, 2 deep and 2 high. 5 sets need 5 per side, which leaves 3 for
  the selector, tubing, and room to reach in.
* It is tight. The real filters need more depth than the model's, and lower cassettes have
  to be loaded under the upper ones. Consider having each level slide out.
* Since then: about a meter of height is free. The magazine as designed is 810 mm high.
* The two sides are in front of and behind the carrier tube, so the rear manifold has to
  move. Two cassettes side by side are also wider than the breadboard (about 305 mm).

### If they do not fit

* Stack cassettes in two or more levels (each is about 240 mm tall now, plus room to reach
  in), or build fewer sets.
* Put them further away, with longer outlet tubes of equal length. 50 cm delays every
  odor by about 200 ms, which can be corrected for if it is the same for all. Longer
  tubes also hold on to more odor, so check onset sharpness and carry-over.
* Use smaller vials, if Tom agrees.
* Only then option D.

For C or D, do not just put a motor on the lever: its 16 N at 62 mm is about 1 N m,
likely more than a typical NEMA 17 gives directly. A fine leadscrew is better: 108 N on a
2 mm lead at 25% efficiency needs about 0.14 N m, and it holds without power. Drive
both ends of the block together, or it will tilt. Keep the yellow plate as the hard stop,
so that the motor does not set the O-ring squeeze.

## Electronics and software

* Assume a NEMA 17 stepper per selector, and a quiet microstepping driver such as a TMC2209,
  on its own supply. Pick the motor's length, and any gearing, once the force to open one
  bar is measured. Keep the mount standard, so one of Tom's can be used.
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
* Home against a switch at power-up, and confirm each position with a sensor, on both
  sides. If it is not confirmed, refuse to start: a wrong set means mislabeled odors.
  (Done with an absolute encoder per shaft instead of a switch: `control/`.)
* In [olfactometer](https://github.com/tom-f-oconnell/olfactometer), `main` in
  `olfactometer/olf.py` already runs several configs in turn, and generators can split
  odors over several when there are more than valves. One config per set fits that. It
  needs a set name in each config, and a step before `run` that selects it. `run`
  waits for Enter before each config, unless `olf` is passed `-y`.
  (`control/run_sets.py` now does this from outside: the set is the number a
  config's file name ends in.)
* `olf-flush`, for the end of the day, opens each valve in turn, about 22 minutes for 11
  valves by default. It would need to repeat that for every set: almost 2 hours for 5.
  It could run unattended, or be sped up by opening several valves at once.
* Starting each recording in the imaging software may be another manual step to automate.
* With the regulator, the manifold pressure hardly shows a blocked or missing line, so
  `olf`'s pressure check can not confirm that a set is connected.
* `~/src/choice/arduino/` has old stepper code by Tom: `stepper_test/`, and `loader/`,
  which drives motorized rotary selectors (200 steps/rev, 8x microstepping).

## Still to find out from Tom

1. What has to be done by hand between recordings now, other than changing vials? Does
   anything else limit how short the gap can be?
2. Could the vials be smaller, or the outlet tubes longer, if 55 do not fit? Could
   cassettes be outside the enclosure?
3. Measurements, before building: the real free space, and a cassette loaded with vials.
4. A photo of the rig with vials connected, as used, and where the carrier tube ends at the
   animal. What must stay reachable, or moves?
5. Which steppers, drivers and power supplies there are. Not needed to start.

## Suggested next steps

1. **Measure the force to pinch a tube**, before printing a selector. Print one
   `pinch_bar`, lay a piece of the silicone tube on something flat and hard, and
   stand the bar's edge across it. Feed the tube 8 psi, with its far end under
   water, and load the bar until the bubbles stop: with weights, or by pressing
   it down on a kitchen scale. Put that force in `tube.force`, and the springs
   that can be bought in `[spring]`. Leave one pinched for a few days, and check
   that it still seals and opens again.
2. Print a selector with `make ARGS="--set selector.sets=2"`, which is quick, to
   check the fits: bars slide in their bays, cams on the shaft, the bush and the
   coupler are tight on it, the zero key goes in. Turn it by hand with a 17 mm
   wrench on the coupler, and measure the torque with a weight on the wrench.
3. Compile the firmware for an Arduino, calibrate, and run it. Check that it
   reports a stall when the shaft is held. Then one full selector on one line of
   a rig, with a flow meter after it: flow with each set open, and none with all
   shut.
4. Check onset timing with and without the extra branches, and for each row of
   needles on the carrier tube, ideally with a PID (photoionization detector) if
   the lab has one. Check carry-over with 55 outlets on the tube.
5. **Measure the filters, then test one filter bar on one cassette**, before
   anything else of the magazine: the height of the hubs' rims above the vials'
   bottoms and how much it varies, the rims' diameter, and how far hubs lean.
   Put those in `[tops]`, print one `filter_bar`, and check for leaks with soapy
   water at 8 psi behind an orifice. If O-rings do not seal on the rims, try
   male luer slip tips in the same bar (ISM CIMLSA-116-PP), which will need
   something to hold the vials down when the bar is lifted.
6. Measure the rig: whether 370 x 325 x 810 mm and 11 kg can be carried in, and
   where it would stand. Then print one hanger and cradle to check the fit on
   real extrusion, and build the frame. The first selector can be used without
   it, as these notes suggest: on the 6-vial side only, with the cassettes
   where there is room.
7. Test whether a check valve can replace the filter, with the two in the
   README, as [check_valve_test.md](check_valve_test.md) describes. The shape
   of the vials' tops, and so of the cassettes, depends on it. If one works,
   the filter bar's job becomes easier too: valves can be made equally high.
8. With the olfactometer software: `control/run_sets.py` runs a config per set
   and flushes every set, without changes to `olf`. Check on a rig that `olf`
   leaves every valve shut between configs, and when it is interrupted.
9. Get a valve price, to confirm that B costs too much.

To change the design: sizes are in `params.toml` and `dock/params.py`, parts in
`dock/selector.py`, `dock/frame.py` and `dock/tops.py`, the layout in
`dock/magazine.py`, bought parts in `dock/reference.py`, checks in `dock/verify.py`,
and tests in `tests/test_selector.py` and `tests/test_control.py`. `make` builds it,
`make test` runs the tests.

The restrictors and regulator have not been tested on a rig either. Settle those first,
since every option builds on them.
