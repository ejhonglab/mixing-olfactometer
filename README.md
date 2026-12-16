# mixing-olfactometer

A lever-operated dock that connects all six lines of a 6-vial carrier at once,
a matched flow restrictor for every line, so that flow splits evenly between
whichever odors are open, and a motorized selector that lets the same valves
serve several sets of vials, one after the other. It is a demo design for the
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

One selector serves one cassette of each set: 6 lines for the 6-vial cassettes,
and a second one, built with `selector.lines=5`, for the others.

To change sets, shut every odor valve, then:

```sh
control/select_set.py /dev/ttyUSB0 3
```

That takes a second or two per set passed, and fails unless both selectors
report the set asked for. [control/README.md](control/README.md) has the wiring,
the firmware and the calibration.

![Ten cassettes around one carrier tube](docs/magazine.png)

The last picture is only a sketch of how ten cassettes (five sets) could stand
around one carrier tube, as a frame that is loaded on the bench and carried to
the rig. Every cassette faces outwards, and the selectors sit on top.
`out/report.md` has its size, the length of the outlet tubes and the delays that
follow. [swapping.md](swapping.md) says what it assumes and what is still open.

## Parts to order

This is for the restrictors only, which work with the current quick disconnects.
The dock and the selector can come later; `out/report.md` lists their parts.

Both MFCs feed the valve blocks, and a regulator at the far end holds the blocks
at about 8 psi. Every open odor line then gets 200 mL/min, however many are
open, and the air that leaves through the regulator is the carrier flow.

A "system" is a set of valves with its own pair of MFCs. The 18-valve system is
a 12-valve and a 6-valve block fed together. Parts the rigs already have are not
listed.

| Part | What it is for | Price | How many | 12-valve | 18-valve | Both |
|---|---|---|---|---|---|---|
| Orifice, 0.0051 in, 10-32 to 1/16 in barb: [O'Keefe M-5-BR](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-5-br) | Replaces the barb in every odor valve outlet | quote | see below | 30 | 50 | 50 |
| Back-pressure regulator, **0.5 to 10 psi range**: [McMaster 99045K11](https://www.mcmaster.com/product/99045K11) | Far end of a valve block, in place of the plug | ~$36.00 [^1] | 1 per system | 1 | 1 | 2 |
| Nipple, 1/8 NPT male: [McMaster 50785K151](https://www.mcmaster.com/product/50785K151) | Joins the regulator to the block | ~$1.15 [^1] | 1 per system | 1 | 1 | 2 |
| Barb, 1/8 NPT male to 1/4 in ID tube, pack of 10: [McMaster 5116K145](https://www.mcmaster.com/product/5116K145) | Regulator outlet to the carrier line | not found | 1 pack | 1 | 1 | 1 |
| Y, 1/8 in ID tube, pack of 10: [McMaster 5463K113](https://www.mcmaster.com/product/5463K113) | Joins the outlets of the two MFCs | not found | 1 pack | 1 | 1 | 1 |
| Plug with gasket, 10-32, pack of 10: [McMaster 5483T15](https://www.mcmaster.com/product/5483T15) | Caps the normally open valve's outlet | not found | 1 pack | 1 | 1 | 1 |
| Pressure sensor, 0 to 15 psi: [SSI P51-15-G-UB-I36-4.5V-000-000](https://www.digikey.com/en/products/detail/amphenol-ssi-technologies/P51-15-G-UB-I36-4-5V-000-000/1665766) | Shows whether the pressure holds; read by the Arduino ([wiring](https://github.com/tom-f-oconnell/olfactometer#pressure-sensor)) | $98.06 | 1 per system | 1 | 1 | 2 |
| Tee, 1/8 NPT, two female ends and one male: [Parker VS2225P-2](https://zoro.com/parker-brass-street-tee-fnpt-x-mnpt-x-fnpt-18-pipe-size-vs2225p-2/i/G4582103) | Fits the sensor at the air inlet if there is only one valve block ([McMaster 9171K31](https://www.mcmaster.com/product/9171K31) also fits, but is $41.62) | $4.95 | 1 per system with one block | 1 | 0 | 1 |
| **Total of the prices above** |  |  |  | **$140.16** | **$135.21** | **$275.37** |

[^1]: Price of a similar part, as McMaster's could not be read:
    [regulator](https://www.smcpneumatics.com/RVMW-5300-Series_c_2139.html),
    [nipple](https://www.zoro.com/parker-18-mnpt-x-34-tbe-brass-close-pipe-nipple-vs215pn-2/i/G4556666/).

For any other setup, before shipping and tax:

```
total = $135.21 x systems
      + $4.95 x systems with only one valve block
      + orifice price x orifices bought
      + one pack each of barbs, Ys and plugs
```

**How many orifices:** one is fitted per odor valve, which is every valve except
the normally open one: 11, 17 or 28. If O'Keefe can supply matched groups, buy
those plus about 3 spares. If not, buy the number in the table, measure them, and
[use the ones that match](#restrictors), which should then be within about ±3% (an estimate).
O'Keefe takes no returns, so first check that their threads are not longer than
the valve block's outlets are deep.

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
| Orifice, 0.011 in: [O'Keefe M-11-BR](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-11-br) | quote | 2 |
| Orifice, 0.0122 in: [O'Keefe M-12-BR](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-12-br) | quote | 2 |

Each system uses one of these, whichever keeps the pressure closer to the same
with the odor lines open and shut. The odor MFC has to supply 1 L/min.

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
(upper pictures) or in the dock's upper block (lower pictures).

The normally open valve (light gray) does not get one: it is unplugged, and its
outlet capped. The regulator (green) and pressure sensor (purple) go on the
manifold's ends. They are only sketched, and any valve may be the normally open one.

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

Print everything in `out/selector.3mf` in PETG, without supports, with 0.2 mm
layers. It holds one selector. `out/report.md` lists what else it needs: a
hexagonal steel rod, springs, tubing, tees, screws, a stepper and an encoder.

![Every part of the selector, pulled apart](docs/selector_exploded.png)

1. Push an M3 nut into each slot in the outside of the long walls, and into
   the two in the sides of the end wall at the encoder's end.
2. Thread a tube through each window in the front wall and out of the one
   behind it. This has to be done before the bars go in.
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

Each line then needs one tee less than there are sets: its tube from the valve
runs past them, and each branch is one of the tubes under a bar, which goes on
to its vial.

## Changing the design

`make` needs Python 3.12 to 3.14, `make` and `git`. The first run installs the
CAD tools into `venv`; after that, it only builds if something changed.

```sh
make                                        # build everything into out/ (about 10 minutes)
make ARGS="--no-previews"                   # skip the pictures (about 30 seconds)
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
| `magazine.levels`, `.head` | 2, 60 | Levels of cassettes in the layout sketch, and the room above each |

A build writes STL and STEP files, a PrusaSlicer plate for the dock and one for
the selector, `report.md` and the pictures to `out/`. It fails if any check
does: parts that run into each other anywhere along the lever's travel or as the
selector's shaft turns, O-ring squeeze, hand force, stress, more than one set
open at a time, a motor that is too weak, and so on.

## Development

`make setup` installs the tools without building. The caching, checks and
geometry helpers are in [cad-build](https://github.com/tom-f-oconnell/cad-build),
and the pictures are drawn by
[cad-render](https://github.com/tom-f-oconnell/cad-render).
[design.md](design.md) explains why the dock, the restrictors and the selector are
the way they are. [swapping.md](swapping.md) has the notes that led to the
selector, and what is still to find out. `control/` holds the selector's firmware
and the command that selects a set; `make test` also runs the firmware on this
computer, against a simulated motor and encoder (it needs `g++`).

```sh
make test
```
