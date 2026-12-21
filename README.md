# mixing-olfactometer

A lever-operated dock that connects all six lines of a 6-vial carrier at once,
a matched flow restrictor for every line, so that flow splits evenly between
whichever odors are open, a motorized selector that lets the same valves
serve several sets of vials, one after the other, and a frame that holds all of
those vials around one carrier tube. It is a demo design for the
olfactometer in
[11channel_olfactometer](https://github.com/ejhonglab/11channel_olfactometer):
it reuses that carrier, its junction blocks and its valve manifold.
**Nothing here has been printed or tested yet.**

![Carrier, dock and valve manifold](docs/whole.png)

## Using the dock

![Four steps of closing the dock](docs/steps.png)

1. Lift the handle all the way up.
2. Lower the blue half onto the orange one. It only fits one way round.
3. Push the handle down until it stops. All six lines are now sealed.

To swap carriers, shut the valves, lift the handle, and lift the blue half off.
Lifting the handle also pushes the halves apart. The vials, their filters and
their outlet tubes stay with the carrier.

## Swapping sets of vials

![The pinch selector](docs/selector.png)

After its valve and orifice, each odor line splits into one soft tube per set of
vials. The pinch selector keeps the tubes of every set but one pinched shut. So
the same valves reach up to five sets, one at a time, and nothing has to be
connected by hand between recordings: all vials are loaded before the first one.
Only clean air passes the selector, and only inside tubing. The vials' outlets
all stay on the carrier tube, as the outlet of a vial behind a shut valve does now.

![A bar that pinches, one that is lifted, the row of bars, and the coupler](docs/selector_inside.png)

* Each set has a bar that two springs push onto its tubes.
* A hexagonal shaft passes through all the bars, with one cam per bar, each
  turned 60 degrees further than the last. So a stepper lifts one bar at a time,
  and in the sixth position every set is shut.
* A magnetic encoder on the far end of the shaft tells where it really is.
* The motor is off except while it moves: a set stays open, or shut, by itself.
* The number on top of the coupler is the set that is open.
* Each line's tees sit behind a plate in front of the selector, one row per line.

One selector serves one cassette of each set: 6 lines for the 6-vial cassettes,
and a second one, built with `selector.lines=5`, for the others.

To change sets, shut every odor valve, then:

```sh
control/select_set.py /dev/ttyUSB0 3
```

That takes a second or two per set passed, and fails unless both selectors
report the set asked for. To run one config of the olfactometer software per
set, each on its own set:

```sh
control/run_sets.py /dev/ttyUSB0 configs/
```

A [driver board](electronics/README.md) for the valves, the selectors'
steppers and the pressure sensors, on one USB cable, is drawn in
`electronics/`. It is not made or tested yet.

![The driver board, as KiCad draws it](docs/driver_board_3d.png)

[control/README.md](control/README.md) has the wiring, the firmware, the
calibration and both commands.

### The magazine

![Ten cassettes around one carrier tube](docs/magazine.png)

All ten cassettes of five sets hang on one frame of 20 mm extrusion, around the
carrier tube, with both selectors on top. It is loaded on the bench and carried
to the rig, where two docks join it to the valves. It is narrow and long, to
stand beside the microscope's head on the [downstairs rig](#on-the-downstairs-rig):
its cassettes take up 431 x 237 mm, and the levers of the docks on top make it
476 mm long. It is 810 mm high with its docks, for a rig with about a meter of
height, and weighs roughly 11 kg loaded.

![The frame without cassettes](docs/frame.png)

* Every cassette faces outwards: 6-vial ones on the front, 5-vial ones on the
  back, and the last set on one end, out past the others. The other end is
  open, for the carrier tube.
* The frame is only as wide as two cassettes back to back. Its front and back
  posts stand 20 mm apart, with the bar under the carrier tube between them,
  so the rows of needles are next to the posts and not beside them, and the
  bed is notched around the posts.
* A cassette hangs by a dovetail on the back of its post, which drops into a
  cradle with its set's number. Lift it 40 mm to take it off.
* The carrier tube (white) lies on a printed bed (green) between the two levels.
  The bed is also the table that each row of outlet needles slides on, with a
  fence between rows. The black blocks on it are the needle clamps the lab uses
  now, one per cassette, drawn as plain boxes. No tubing is drawn.
* Two locators (also green) on the rig's breadboard take the ends of the
  frame's base, so that the magazine comes back to the same place.
* Past the open end the carrier tube turns a quarter circle towards the back,
  to the fly, and ends in the guide (orange) that bends it up: see
  [the outlet](#the-outlet).

![A cassette on its cradle, and its filter bar](docs/cassette.png)

**The filter bar** replaces the luer lock on each vial: one bar per cassette
presses a tube onto the top of every filter at once. Each tube ends in an
O-ring, a printed leaf spring presses it onto the rim of the filter's hub, and
a funnel around it catches a hub that leans. The bar slides on the cassette's
post and is held down by one wing nut. Print one and try it on a cassette
first.

A filter is a 3 mL syringe of charcoal on a needle through the vial's cap, and
the hub is that of a second needle through the syringe's stopper. From the
photos of December 2026 its rim is 168 mm above the vial's bottom and 7 to 8 mm
across (`[tops]` in `params.toml`). **The filter in those photos leans: its hub
is about 14 mm off the vial's middle.** A funnel catches a hub that is up to
4 mm off, and 6 mm is the most that fits between two vials. So either the
syringes are held upright (a comb over their barrels, or a shorter needle that
seats the syringe on the cap), or each is guided into its funnel by hand as
the bar comes down. How much the rims' heights differ is still a guess
(`tops.tolerance`, 1.5 mm).

To load a cassette: put in the vials, hang it on its cradle, push the bar down
onto the filters and tighten its wing nut, and push the row of outlet needles
into the carrier tube. In the rig: slide the frame into its locators, shut the
two docks, and connect the carrier air and the selectors' cable. The carrier
tube's end stays in its guide at the fly.

`out/report.md` has the frame's cut list, every count, the tube lengths and the
delays that follow from them. [swapping.md](swapping.md) says what is still open.

**The delays are saved with each recording.** Odor reaches the fly about 0.5 to
0.7 s after its valve opens, and up to 159 ms later from one set than from
another, as their needles are at different places along the carrier tube. The
olfactometer software estimates this and writes it into the YAML of each
recording (`odor_delay`), for the analysis to shift onsets by. It needs a
version of that software from 17 December 2026 or later, which has the
`--cassette-set` option. For that, copy
the `odor_delay` section that the report prints ("Odor delay") into the
software's hardware config, and run recordings with `control/run_sets.py`,
which tells `olf` the set that is open. It is an estimate from tube volumes and
flows, not a measurement.

### The outlet

![The carrier tube's end at the fly, and its guide](docs/outlet.png)

The fly's antennae are below the foil it is mounted in, so the odor has to come
from below, pointing up at about 40 degrees. The carrier tube lies level in the
magazine, 244 mm above the table, and the fly is only a little higher: 257 mm
on the downstairs rig, worked out from photos. It cannot be much higher
anywhere, as the objective's bottom is about 11 in (279 mm) above the table at
its highest, on the downstairs rig and on the upstairs left one. The fly is
one working distance (2 to 3 mm) below the objective, and the objective needs
another 5 to 10 mm to be lifted off it. So the tube stays level almost to the
fly, and is bent up over its last 80 mm. The fly is not in line with the
magazine, which stands beside the microscope's head: past the magazine's open
end the tube turns a quarter circle, at a radius of 75 mm, and comes to the
fly from the left, as the tube on the rig does now.

* **The guide** (orange) is one printed part. The tube is pushed through it,
  which bends it at a set radius, and a screw on top holds it. Nothing is
  added to the air's way: it is the same PTFE tube from the first vial to its
  end.
* **It is held as the outlet is held now**: by a 1/2 in post in a right-angle
  clamp on an upright post, all from the rig. The post is screwed to the
  guide's side. The clamp's two thumbscrews let the guide go up and down, turn
  about the upright, slide sideways and tilt; moving the upright's base does
  the rest. So it is lined up with the fly, not the magazine. The post goes
  on the guide's flat side; for the other side, mirror the part in the slicer.
* **Between the magazine and the guide the tube is free**, and gives way. As
  drawn that is 259 mm: 41 mm on past the cassettes, the turn, and 100 mm to
  the guide. The tube goes down 30 mm on the way.
* **The tube comes up through the stage.** The fly's holder is a strip of
  1/8 in acrylic on magnets 1/8 in thick, which stand on the stage: a black
  ring about 130 mm across and 3/8 in thick, with a hole of about 70 mm. The
  fly hangs over the hole. The tube's last 28 mm stick out of the guide and
  pass under the edge of the hole with 5 mm to spare; the guide stays outside
  the hole, 4 mm under the ring. The post and clamp are lower still, 89 mm
  short of the fly.
* **It cannot be much flatter than 37 degrees** on this stage, with the fly
  30 mm from the hole's edge: a flatter tube meets the ring's underside. With
  the fly over the middle of the hole (35 mm), 35 degrees clears.

`[outlet]` in `params.toml` has the fly's height, the objective's, the stage's
ring, the distance from the magazine's side, the radius of the turn, the angle,
the gap between the tube's end and the fly, and the radius of the bend. A build
fails if the tube cannot get there, if it or the guide would meet the ring, or
if the objective could not be lifted 5 mm off the fly. As drawn (fly at 257 mm,
165 mm from the magazine's side, 40 degrees, 10 mm away, bent at 50 mm) the
tube is 374 mm long past its bed, which adds 355 ms to every odor's delay
alike: about 10 ms for every 10 mm. That is 140 mm and 133 ms more than a
magazine in line with the fly would need, which this rig has no room for.

Not known yet. Neither needs more than a piece of the tube:

* **How tightly the tube bends.** Sellers of this size of PTFE tube give
  19 to 110 mm as the tightest radius, and the guide assumes 50 mm
  (`outlet.bend_r`). To try it, bend a piece of the tube an eighth of a turn
  around a drinks can (66 mm across, which is a tighter bend than the guide's)
  and look at it. If it stays round, or only a little oval, 50 mm is safe. If
  a crease or a flat spot jumps in, it has kinked: try a wider thing (a 4 in
  pipe or a roll of tape) and put the radius that works in `outlet.bend_r`,
  or warm the tube with a heat gun and bend it first. At 80 mm the tube enters
  the guide 7 mm lower, which the free stretch allows.
* **Whether the tube pushes through the bend by hand.** The hole is 0.25 mm
  wider than the tube all round. Printing the guide (85 x 57 x 17 mm) and pushing
  the tube through answers this and the last point at once.

### On the downstairs rig

![The downstairs rig from above, and where the magazine stands](docs/rig.png)

The magazine stands along the left wall, beside the microscope's head, with
its open end towards the door. The picture is to scale, from above, with the
objective as far back and to the right as it goes.

The numbers are worked out from photos of December 2026: the table's holes,
1 in apart, give the camera's place in two photos from above, and things seen
in both are then found in three dimensions. Each should be good to about
15 mm. They are `[rig]` in `params.toml`, in mm from the fly.

| | |
|---|---|
| Fly to the left wall, and to the right one | 427 and 325 mm |
| Fly to the table's front edge, and to the back wall | 228 and 622 mm |
| Microscope's head | Hangs over everything from 136 mm left of the fly and 32 mm in front of it, 370 mm above the table |
| Fly above the table | 257 mm |
| Stage | A ring 130 mm across with a 70 mm hole, on a post 150 to 215 mm to the fly's right |

The magazine is 810 mm tall, so it cannot stand under the head. That leaves a
strip beside the head, 261 mm wide once 15 mm are kept free on each side. The
magazine is 237 mm wide, and stands in it:

| | |
|---|---|
| To the left wall | 25 mm |
| To the microscope's head | 29 mm |
| Its open end | 40 mm behind the fly (with the lever of the dock on top; its cassettes end 85 mm behind) |
| Its far end | 516 mm behind the fly, which leaves 106 mm to the back wall |

A build fails if it comes nearer than 15 mm to a wall or to the head. With
`outlet.reach` (165 mm, from the magazine's side to the fly) it can be moved
10 mm to the left or 14 mm to the right. `out/report.md` has the same numbers,
and a build redraws the picture.

What this takes on the rig:

* **The breadboard that holds the valves now has to go**, and so does whatever
  stands along the left wall behind it, up to 106 mm from the back wall. In
  the photos that is where the cables come in.
* **The 6-vial cassettes face the wall**, 25 mm from it, so the magazine is
  loaded on the bench, as planned. It goes in from the door, along the wall.
* **The margins are small** against numbers that are good to 15 mm. Measure
  from the left wall to the microscope's head before cutting extrusion: the
  magazine needs 237 mm, and there should be about 290.
* **The carrier tube is 140 mm longer** than in line, for the turn. Odor
  reaches the fly 0.52 to 0.68 s after its valve opens, about 0.13 s later
  than before.
* The upright post that carries the guide stands under the microscope's head,
  left of the stage, where the head is 370 mm above the table.

## Parts to order

The first table is for the restrictors only, which work with the current quick
disconnects. The dock, the selectors and the magazine can come later: the parts
[for the docks](#for-the-docks) and
[for the selectors and the magazine](#for-the-selectors-and-the-magazine) are below.

Both MFCs feed the valve blocks, and a regulator at the far end holds the blocks
at about 8 psi. Every open odor line then gets 200 mL/min, however many are
open, and the air that leaves through the regulator is the carrier flow.

A "system" is a set of valves with its own pair of MFCs. The 18-valve system is
a 12-valve and a 6-valve block fed together. Parts the rigs already have are not
listed.

| Part | What it is for | Price | How many | 12-valve | 18-valve | Both |
|---|---|---|---|---|---|---|
| Orifice, 0.0051 in, 10-32 to 1/16 in barb: [O'Keefe M-5-BR](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-5-br) | Replaces the barb in every odor valve outlet | $13.10 for 30, $12.21 for 50 | see below | 30 | 50 | 50 |
| Back-pressure regulator, **0.5 to 10 psi range**: [McMaster 99045K11](https://www.mcmaster.com/product/99045K11) | Far end of a valve block, in place of the plug | ~$36.00 [^1] | 1 per system | 1 | 1 | 2 |
| The same regulator, **0.5 to 30 psi range** | To test against the other one, [see below](#which-regulator) | ~$34.20 [^1] | 1 | 1 | 1 | 1 |
| Nipple, 1/8 NPT male: [McMaster 50785K151](https://www.mcmaster.com/product/50785K151) | Joins the regulator to the block | ~$1.15 [^1] | 1 per system | 1 | 1 | 2 |
| Barb, 1/8 NPT male to 1/4 in ID tube, pack of 10: [McMaster 5116K145](https://www.mcmaster.com/product/5116K145) | Regulator outlet to the carrier line | not found | 1 pack | 1 | 1 | 1 |
| Y, 1/8 in ID tube, pack of 10: [McMaster 5463K113](https://www.mcmaster.com/product/5463K113) | Joins the outlets of the two MFCs | not found | 1 pack | 1 | 1 | 1 |
| Plug with gasket, 10-32, pack of 10: [McMaster 5483T15](https://www.mcmaster.com/product/5483T15) | Caps the normally open valve's outlet | not found | 1 pack | 1 | 1 | 1 |
| Pressure sensor, 0 to 15 psi: [SSI P51-15-G-UB-I36-4.5V-000-000](https://www.digikey.com/en/products/detail/amphenol-ssi-technologies/P51-15-G-UB-I36-4-5V-000-000/1665766) | Shows whether the pressure holds; read by the Arduino ([wiring](https://github.com/tom-f-oconnell/olfactometer#pressure-sensor)) | $98.06 | 1 per system | 1 | 1 | 2 |
| Tee, 1/8 NPT, two female ends and one male: [Parker VS2225P-2](https://zoro.com/parker-brass-street-tee-fnpt-x-mnpt-x-fnpt-18-pipe-size-vs2225p-2/i/G4582103) | Fits the sensor at the air inlet if there is only one valve block ([McMaster 9171K31](https://www.mcmaster.com/product/9171K31) also fits, but is $41.62) | $4.95 | 1 per system with one block | 1 | 0 | 1 |
| **Total of the prices above** |  |  |  | **$567.36** | **$779.91** | **$920.07** |

[^1]: Price of a similar part, as McMaster's could not be read:
    [regulator, 10 psi](https://www.smcpneumatics.com/RVMW-5300-Series_c_2139.html),
    [regulator, 30 psi](https://ocpneumatics.com/airtrol-relief-valve-w-1-8port-rv-5300-30-w-k/),
    [nipple](https://www.zoro.com/parker-18-mnpt-x-34-tbe-brass-close-pipe-nipple-vs215pn-2/i/G4556666/).

For any other setup, before shipping and tax:

```
total = $135.21 x systems
      + $4.95 x systems with only one valve block
      + $34.20 for one 30 psi regulator
      + orifices: $17.95 each for 20, $13.10 for 30, $12.21 for 50
      + one pack each of barbs, Ys and plugs
```

**How many orifices:** one is fitted per odor valve, which is every valve except
the normally open one: 11, 17 or 28. Buy the number in the table, measure them, and
[use the ones that match](#restrictors). Estimated from O'Keefe's typical ±9% within a
batch, the flows of a group should then typically be within this much of its middle, not
counting errors in measuring them:

| Bought | Best 11 | Best 17 | Both groups |
|---|---|---|---|
| 20 | ±1.6 to 3.2% | ±3.5 to 6.4% | not enough |
| 30 | ±0.9 to 1.9% | ±1.9 to 3.7% | ±2.4 to 4.0% |
| 50 | ±0.5 to 1.0% | ±1.0 to 2.0% | ±1.0 to 2.0% |

O'Keefe can also match them to 2%, for $100 each plus a $450 setup charge. Prices are from
their quote of December 2026. They take 6 to 8 weeks to make, and shipping from Connecticut
is extra.

**Before ordering them**, check that the valve block's outlets are deeper than their
0.155 in threads, as O'Keefe takes no returns. If not, a 0.031 in nylon gasket (Clippard
11761-4) or two in place of their seal should make up for it.

<a name="which-regulator"></a>
**Which regulator:** the orifices should need about 8.2 psi, but up to about 10 if a batch
flows 9% less than usual, and 12 at the limit of their tolerance. The 10 psi one should
repeat more closely (±0.1 rather than ±0.3 psi, going by a similar one). Once the orifices are
measured, use it if they need less than about 9 psi, and the 30 psi one if not. Two systems
may then need a second 30 psi one. Stay under 15 psi, the limit of the sensor.

**Only if the regulator's rubber seals add a smell:** a charcoal filter after it,
1 per system ([Whatman Carbon Cap 75, 6704-7500](https://tischscientific.com/whatman/filtration-devices-capsule-filters-carbon-cap-6704-7500),
$204.95). It has 1/2 in barbs, so it also needs reducers, and no flow rating was found.

### If the regulator does not work out

The fallback always opens five lines at once: the odors, and solvent vials for
the rest. It uses the same M-5-BR orifices and sensor, but not the regulator,
nipple, barb, Y, plug or tee. The normally open valve stays in use, and needs a
larger orifice:

| Part | Price | How many |
|---|---|---|
| Orifice, 0.011 in: [O'Keefe M-11-BR](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-11-br) | not quoted yet | 2 |
| Orifice, 0.0122 in: [O'Keefe M-12-BR](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-12-br) | not quoted yet | 2 |

Each system uses one of these, whichever keeps the pressure closer to the same
with the odor lines open and shut. The odor MFC has to supply 1 L/min.

### For the docks

Nothing else here needs a dock. The restrictors and a selector work with the
quick disconnects the rigs have now. The magazine is drawn with two docks, so
that it comes off the valves with two levers. Without them, its 11 lines are
joined by hand each time it is carried in.

A dock joins two of the junction blocks the rigs already use, so little is new.
None of this was priced. `out/report.md` has the same list.

| Part | What it is for | Half on the rig (blue) | Half that comes off (orange) | Two docks, for a magazine |
|---|---|---|---|---|
| Junction block, 6 ports, 10-32: [McMaster 5091K61](https://www.mcmaster.com/product/5091K61) | One in each half. The cassettes have them, and a magazine frees ten, as its cassettes do not use theirs | 1 | 1 | 4 |
| Barb, 10-32 to 1/16 in ID tube: [McMaster 2974K123](https://www.mcmaster.com/product/2974K123) | In those blocks already. The half on the rig takes orifices instead, if they go in the dock and not in the valve manifold | 6 | 6 | 24 |
| O-ring -009 (5.28 x 1.78 mm), 50A silicone | The seals. **The only part that is new to the rigs, other than screws** | 6 + spares | 0 | 12 + spares |
| Shoulder screw, 1/4 in shoulder, 3/8 in long, 10-24 thread | The lever's pivots, and the pins it pulls on | 2 | 2 | 8 |
| Nut, 10-24 | For those, and the handle | 4 | 2 | 12 |
| Cap screw, 10-24 x 1 in | The handle | 2 | 0 | 4 |
| Cap screw and nut, 10-32 x 1 in | Through the block | 2 | 0 | 4 |
| Cap screw and nut, 10-32 x 1-1/4 in | Through the block and its mount | 0 | 2 | 4 |
| Printed parts, in `out/dock.3mf` | Both halves, the lever and the seal plate | | | print it twice |

### For the selectors and the magazine

For two selectors (6 and 5 lines) and a magazine of five sets. `out/report.md`
has every count, also for other sizes. Prices were read on 2026-12-16, without
shipping; "about" marks one that was only seen in search results. Screws,
nuts and the PTFE tubes are not listed: the rigs use them already, or any
hardware supplier has them. The two docks' parts are [above](#for-the-docks).

| Part | What it is for | Price | How many | Total |
|---|---|---|---|---|
| Hex bar, 1/4 in, 12L14 steel, 12 in: [Speedy Metals](https://www.speedymetals.com/p-207-14-hex-cold-finished-12l14.aspx) | Selector shaft, cut to 208 mm (6 lines) and 178 mm (5 lines) | $1.24 | 2 | $2.48 |
| Compression spring: [Lee Spring LC 029C 07 M](https://www.leespring.com/product/compression-spring-lc029c07m-music-wire) | Two per pinch bar. **Order after measuring `tube.force`** | $4.84 (20 to 49) | 20 | $96.80 |
| NEMA 17 stepper, 0.59 N m, 5 mm shaft with flat: [StepperOnline 17HS19-2004S1](https://www.omc-stepperonline.com/nema-17-bipolar-59ncm-84oz-in-2a-42x48mm-4-wires-w-1m-cable-connector-17hs19-2004s1) | One per selector, if none of the lab's is strong enough | about $9.62 | 2 | about $19.24 |
| Stepper driver: [TMC2209 SilentStepStick](https://www.digikey.com/en/products/detail/analog-devices-inc-maxim-integrated/TMC2209SILENTSTEPSTICK/10232488) | One per selector | $15.44 | 2 | $30.88 |
| AS5600 encoder board, 23 x 23 mm, with its magnet (many sellers; no US listing could be read) | One per selector. [Adafruit 6357](https://www.digikey.com/en/products/detail/adafruit-industries-llc/6357/26832926) ($5.95) has the same pins, but check its size against `encoder.board` | about $7 | 2 | about $14 |
| Magnet, 6 x 2.5 mm, magnetized across: [Radial Magnets 8995](https://www.digikey.com/en/products/detail/radial-magnets-inc/8995/5126077) | Only if the board comes without one | $0.40 | 2 | $0.80 |
| [Arduino Nano](https://www.digikey.com/en/products/detail/arduino/A000005/2638989) | Runs both selectors | $25.70 | 1 | $25.70 |
| Power supply, 12 V 3 A: [Pololu 1774](https://www.pololu.com/product/1774) | Motors | $21.95 | 1 | $21.95 |
| Silicone tube, 1/16 in ID x 1/8 in OD, 50A: [US Plastic 56948](https://www.usplastic.com/catalog/item.aspx?itemid=23884) | Everything after the tees: about 43 m | $0.64 per ft, less 10% | 160 ft | $92.16 |
| Barbed tee, 1/16 in: [US Plastic 65629](https://www.usplastic.com/catalog/item.aspx?itemid=114560) (Eldon James T0-1-200PP) | Four per line | $0.79 | 44 | $34.76 |
| 20 x 20 mm extrusion, 610 mm: [Adafruit 1221](https://www.adafruit.com/products/1221) | The frame: 5.5 m, cut from ten pieces | $7.50 | 10 | $75.00 |
| 20 corner brackets, 40 M5 x 8 screws and 40 T-nuts: [VXB](https://vxb.com/products/pack-of-20-aluminum-profile-2020-series-corner-bra) | 56 brackets and 165 screws with nuts are needed: five screws and nuts more than four packs hold | $18.94 | 4 | $75.76 |
| Barbed elbow, 1/4 in: [US Plastic 64406](https://www.usplastic.com/catalog/item.aspx?itemid=35010) | Carrier air into the carrier tube | $1.06 | 1 | $1.06 |
| **Total** | | | | **about $491** |

Not found with a readable price: -006 O-rings (55, soft silicone or EPDM), M5
T-bolts with wing nuts (10), and the smaller screws.

**To do without a top made per odor**: [septum_vials.md](septum_vials.md)
discusses stock vials with a septum, pierced by needles on the rig. It has
sketches of three ways to do it, step by step (`dock/septum.py`, drawn by
`make sketch`), the tests that would decide between them, and the parts for
the first test. [septum_stage.md](septum_stage.md) is a stage that connects 6,
12 or 18 such vials at once, changes sets with two steppers, and washes the
needles (`[stage]` in `params.toml`, `dock/septum_stage.py`): its sizes, its
laser-cut plates, and its parts with prices. A build checks that it fits.

**To test whether a check valve can replace a filter**: [check_valve_test.md](check_valve_test.md) says how, and what else it takes. Six of each:

| Part | Notes | Price |
|---|---|---|
| [Air Logic F2804401B80](https://www.industrialspec.com/shop/brands/f2804401b80.html), 1/16 in barbs | Opens below 0.03 psi. Polysulfone with an acetal disk and no rubber, but it may leak backwards (up to about 49 mL/min at 1 psi), so it may not stop diffusion | $6.63 |
| [Smart Products series 500](https://smartproducts.com/check_valves_series_500_miniature.php), #500 with 1/16 in barbs | Ask for a PVDF body, the 0.09 psi spring, and which seals they offer for the lab's odors (Viton swells in ketones and esters) | quote |

## Making one

Print everything in `out/dock.3mf` in PETG, without supports, with 0.2 mm
layers. It holds one blue half and one orange half; each further vial carrier
only needs another `out/stl/carrier_frame.stl`. `out/report.md` has the
shopping list, per dock and per carrier.

![Every part, pulled apart](docs/exploded.png)

1. Push the nuts into the pockets on the inside of both frames.
2. Slide each frame onto its junction block, and screw it on from the front. On
   the carrier, the screws also go through the mount that already holds the block.
3. Screw two shoulder screws into the orange frame.
4. Put the arms on the blue frame with the other two, with the hooks to the
   front, then fit the handle between them.
5. Press an O-ring into each hole of the yellow plate, and slide it into the
   blue half from behind. Push on its front edge to get it out again.

### Restrictors

The restrictors are orifices in an ordinary 10-32 to 1/16" barb fitting
([O'Keefe Controls type M](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-5-br)),
which screw in where the plain barbs are now. They go in the valve manifold
(first two pictures) or in the dock's upper block (last two).

The normally open valve (light gray) does not get one: it is unplugged, and its
outlet capped. The regulator (green) and pressure sensor (purple) go on the
manifold's ends. They are only sketched, and any valve may be the normally open one.
The pictures give the size of each fitting. That of the air inlet's barb is assumed
from the Y before it, so check it on the rig.

![Orifices in the valve manifold or in the dock](docs/restrictors.png)

As sold, their holes vary by up to 10% in diameter, so measure them and use the
ones that match. `olf-match-orifices` (in
[olfactometer](https://github.com/tom-f-oconnell/olfactometer)) does this with
the valve manifold and the odor flow controller, before the regulator is added:
it says which orifice to screw in where, measures them, and lists the best set.

### Selector

**First measure how hard a tube has to be pinched** (`tube.force` in
`params.toml`, now a guess of 3 N): the springs, the lid and the motor all follow
from it. [swapping.md](swapping.md) says how.

Print everything in `out/selector.3mf` and `out/tee_rack.3mf` in PETG, without
supports, with 0.2 mm layers. They hold one selector. `out/report.md` lists
what else it needs: a hexagonal steel rod, springs, tubing, tees, screws, a
stepper and an encoder.

![Every part of the selector, pulled apart](docs/selector_exploded.png)

1. Push an M3 nut into each slot in the outside of the long walls, and into
   the two in the sides of the end wall at the encoder's end.
2. Push a tube through each hole of the tee rack, from the side its arms are
   on, then through its window in the front wall and out of the one behind it.
   The rack's rows are the lines, numbered on its other side, and each group
   of windows is a set. This has to be done before the bars go in.
3. Grease the cams' lobes a little. Put a cam into each bar, with its round end
   sticking out towards the encoder's end, and lower each bar into a bay, onto
   its tubes. The round ends drop into the notches in the walls.
4. Push the magnet into the end bush and the bush into the end wall, from
   outside. Lay the encoder board in the cap, chip towards the magnet, and
   screw the cap on: the heads of its two screws hold the board.
5. Push the shaft in from the motor's end, through its plate. Before it enters
   a cam, turn that cam until the groove on its round end is on top. Once it is
   through, turn the shaft by one flat, its top going towards the back (where
   the foot is), before the next cam. Push its end into the bush.
6. Bar 1 is now the one that is lifted. Push the coupler on through the hole in
   the plate, with **1** on top. Check it: with 2 on top, bar 2 has to be the
   lifted one, and with 0 none.
7. Screw the motor onto the plate, its shaft in the coupler and the flat of its
   shaft towards the coupler's set screw. Tighten that screw.
8. Stand two springs on each bar, put the lid on, and screw it down.
9. Screw the foot onto a 20 mm extrusion, and calibrate the encoder
   ([control/README.md](control/README.md)).

10. Screw the tee rack onto the strip in front of the windows, with a nut
    under each end. Behind it, push each tube of a row onto the branch of a
    tee, and join the tees of that row with short pieces of tube. The last
    tube of a row needs no tee: it is the end of the row. The line from the
    valve goes on the first tee.

### Magazine

Print `out/magazine.3mf` (hangers, cradles, the tube bed and two locators),
`out/outlet_guide.3mf`, and
`out/filter_bars.3mf` as often as needed: it holds three bars, and each
cassette needs one. Build with `selector.lines=5` for the bars and the selector
of the 5-vial cassettes. `out/report.md` has the cut list, the heights and the
positions of the holes in the carrier tube.

![The frame's printed parts on the print bed](docs/magazine_plate.png)

1. Cut the extrusion. Join it with two corner brackets at each joint: the two
   base bars with the tie between them, and a short bar out to the end; the
   four posts on the base bars, 20 mm apart front to back, and the post on the
   end; the two bars across the tops of the four posts, a short bar from there
   to the top of the post on the end, and the three rails.
2. Fit the bar under the carrier tube between the front and back posts, from
   the post on the end to past the posts at the open end.
3. Screw a cradle onto each post for each level, set numbers as in the
   picture, and a hanger onto the back of each cassette's post, level with
   its top. All take M5 x 8 screws into T-nuts.
4. Screw the tube bed onto the bar under the carrier tube. Drill the carrier
   tube's holes with the drill guide of `6channel_quick_disconnect`, lay the
   tube in the bed with its holes to the sides, and close the bed's two
   end blocks on it.
5. Stand the selectors on the outer rails, their tee racks towards the middle,
   and the lower halves of the two docks on short posts at the ends of the
   middle rail.
6. Run a tube from each dock port to its row of tees, and from each pinched
   tube to its cassette's place. Cut the tubes of one cassette to one length.
7. For each cassette, push its tubes through the holes of a filter bar from
   above until 3 mm show, and roll an O-ring onto each end. Put a stop screw
   in the front of the cassette's post at the height the report gives. The bar
   goes on with a T-bolt and wing nut, and rests on that screw.
8. Screw the locators to the breadboard, around the back ends of the base bars.
9. For the outlet: slide an M3 nut into the slot in the guide's flat side, and
   put an M3 x 10 screw in from the top, without tightening it. Screw the end
   of a 1/2 in post onto that side with a 1/4-20 x 3/4 in screw (M6 x 20 for a
   metric post) through the hole under the tube. Push the carrier tube's end
   through the guide until 15 mm show, and tighten the M3 screw until the tube
   no longer slides. Hold the post in a right-angle clamp on an upright post
   next to the fly's holder, and move it until the tube points at the fly from
   about 10 mm away, with its rim below the foil.

## Changing the design

`make` needs Python 3.12 to 3.14, `make` and `git`. The first run installs the
CAD tools into `venv`; after that, it only builds if something changed.

```sh
make                                        # build everything into out/ (about 15 minutes)
make ARGS="--no-previews"                   # skip the pictures (under a minute)
make ARGS="--set lever.handle_radius=80"    # change one value for one build
make docs                                   # also update the pictures on this page
```

Edit `params.toml` to change a value for good. The ones you are most likely to
change:

| Parameter | Default | |
|---|---|---|
| `restrictor.part` | M-5 | Smaller holes split more evenly but need more pressure: `report.md` has both |
| `restrictor.at` | valve | `dock` moves the orifices into the dock's upper block |
| `restrictor.slots`, `.slot_flow` | 5, 200 | Most lines open at once, and mL/min through each |
| `restrictor.total_flow` | 2000 | mL/min from both MFCs together |
| `seal.plate_t` | 1.4 | Thickness of the yellow plate, which sets how far the O-rings are squeezed |
| `fit.*` | | Clearances, if parts come out too tight or too loose |
| `lever.handle_radius` | 62 | Length of the lever |
| `selector.lines`, `.sets` | 6, 5 | Tubes per set, and sets (at most 5) |
| `tube.force` | 3 | Newtons to pinch one tube shut: a guess, to be measured |
| `spring.*` | | The springs you bought; `spring.margin` is how much harder they push than needed |
| `motor.torque` | 0.59 | Holding torque of the stepper, N m |
| `magazine.levels`, `.head` | 2, 60 | Levels of cassettes in the magazine, and the room above each |
| `magazine.room_h` | 1000 | Height available in the rig; a check fails if the magazine is taller |
| `tops.rim_h`, `.rim_d`, `.lean`, `.tolerance` | 168, 7, 4, 1.5 | The filters' hubs, for the filter bar: the first two from photos, the others guesses |
| `outlet.fly_h`, `.ring_below`, `.ring_edge` | 257, 14, 30 | The fly's height, and the stage's ring it hangs over, from photos |
| `outlet.reach`, `.turn_r` | 165, 75 | From the magazine's side to the fly, and the radius of the carrier tube's turn: they set where the magazine stands |
| `[rig]` | | The room around the fly on the downstairs rig, from photos |
| `rack.level`, `.reach` | 7, 27 | Tee rack: distance between rows, and from the selector |

A build writes STL and STEP files, PrusaSlicer plates for the dock, the
selector, the magazine and the filter bars, `report.md` and the pictures to
`out/`. It fails if any check does: parts that run into each other anywhere
along the lever's travel or as the selector's shaft turns, O-ring squeeze, hand
force, stress, more than one set open at a time, a motor that is too weak, a
magazine that is too tall, and so on.

## Development

`make setup` installs the tools without building. The caching, checks and
geometry helpers are in [cad-build](https://github.com/tom-f-oconnell/cad-build),
and the pictures are drawn by
[cad-render](https://github.com/tom-f-oconnell/cad-render). Each picture has
dimension lines for the size of what it shows along x, y and z (in the
magazine's pictures: without the tube to the fly, and with it). Views with
parts pulled apart have none.
[design.md](design.md) explains why the dock, the restrictors and the selector are
the way they are. [swapping.md](swapping.md) has the notes that led to the
selector, and what is still to find out. `control/` holds the selector's firmware
and the commands that select a set and run a config per set; `make test` also
runs the firmware on this computer, against a simulated motor and encoder (it
needs `g++`).

```sh
make test
```
