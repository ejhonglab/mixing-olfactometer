# A stage that changes sets of septum vials, and washes the needles

[septum_vials.md](septum_vials.md) asks whether stock vials with septa could
replace the tops made per odor. This is the machine that would make use of
them: it connects a set of 6, 12 or 18 vials at once, changes to the next set
by itself, and washes the needles in between. It would replace the pinch
selector and the magazine.

**Nothing here is built or tested, and no person has reviewed it.** What is
worked out, and checked by a build: its sizes and travels, whether it fits
the room given, and the laser-cut plates with their holes. The printed parts
are drawn as plain shapes without their screws, and are not ready to print.
The firmware has only run in simulation. Prices are from search results of December 2026, and
most were not read on the seller's own page.

![The stage going from set 1 to set 2 by way of the wash rows](docs/septum_stage.gif)

[All steps in one picture](docs/septum_stage.png). Clean air and what carries
it are blue, odor and what carries it orange.

## What it is

* **A set** is 1, 2 or 3 rows of six vials, connected at once: `stage.rows`
  in `params.toml`. Two rows are the 12-valve system's 11 odors, and three
  the 18-valve system's 17.
* **A tray** holds `stage.sets` sets and, in front, as many wash rows. It
  rides on two rails, and a stepper with a leadscrew moves it, one set at a
  time, under the head.
* **The head** is that of design 2: a needle bar per row, each with six inlet
  and six outlet needles, under one plate. It slides on two posts. A second
  stepper, with a gearbox and a leadscrew, pushes it down, so that every
  needle goes through its septum, and lifts it 32 mm to free the tray.
* **A lid** on the tray has a hole for each needle. It holds the vials down
  when the needles are pulled out. The tray is loaded on the bench: vials in,
  lid on.
* **The outlet tubes go to needle clamps on the carrier tube, as now**, one
  clamp per row. The carrier tube does not move, and neither does its end at
  the fly. The tubes bend by 32 mm with the head.
* **It stands on the breadboard, or the table.** The two posts are the lab's
  1/2 in optical posts, 9 in apart in holes of the 1 in grid. The rails lie
  on 20 mm extrusion, held by printed feet at holes of the grid.
* **Large flat parts are cut with a laser**: a build writes them to
  `out/laser/` as SVG. The rest is bought or printed.

Changing from one set to the next is six moves, with every valve shut: head
up, tray to the wash rows, head down, flush, head up, tray to the next set,
head down.

## What changed from the first sketch, and why

The first sketch had a fixed head and a tray that was lifted to it. This one
moves the head instead:

* **The tray can then ride on the table.** Lifting a platform with the tray,
  its rails and their stepper took four upright rods and a tall stack under
  it, and the platform would have tipped as the tray moved off its middle.
* **The push of the needles has a short way round.** It goes from the
  leadscrew through the head into the vials, and through the tray's floor
  into four rollers on the table, right under the head. The rails only guide.
* **Most of it is low**: the tray's top is 110 mm above the table. Only the
  head's two posts and the lift on them reach 454 mm.
* **What it gives up:** the outlet tubes now bend by 32 mm with the head, as
  they do when a cassette is loaded by hand. With design 3 the carrier tube
  would have to move, which is one reason this stage is drawn for design 2
  only ([septum_vials.md](septum_vials.md), "Choosing between the designs").

## Sizes, and what fits

`[stage]` in `params.toml` has the number of rows and sets, and the room
there is: `room_x` along the rows, `room_y` along the tray's travel, and
`room_z`. **A build fails if the stage is larger**, and says which numbers
of rows and sets would fit. As set, the room is the strip beside the
microscope's head on the downstairs rig, 260 x 850 mm.

| Rows of six | Sets | Tray | Travel | Stage, on the table | Fits 260 x 850 mm |
|---|---|---|---|---|---|
| 1 | 2 | 130 mm | 60 mm | 253 x 294 mm | yes |
| 1 | 6 | 250 mm | 180 mm | 253 x 539 mm | yes |
| **2** | **5** | **400 mm** | **300 mm** | **253 x 799 mm** | **yes (as set)** |
| 3 | 3 | 400 mm | 270 mm | 253 x 784 mm | yes |
| 3 | 4 | 490 mm | 360 mm | 253 x 949 mm | no: 99 mm too long |
| 3 | 5 | 580 mm | 450 mm | 253 x 1139 mm | no |

* **The length is what grows.** The tray is as long as its rows, and travels
  as far as its sets are long, so each further set adds two rows' worth: 60,
  120 or 180 mm. Behind the tray's sweep are 99 mm of bearing, coupler and
  motor.
* **Three rows fit with three sets**, not five. For five sets of 17 odors
  the room would have to be 1140 mm long, or the tray changed by hand halfway.
* **The width is the same for all**: 253 mm, set by the posts 9 in apart.
* **Six sets at most**: three Hall switches tell seven groups of rows apart.
* `out/report.md` has these numbers for the stage as set, and every length
  to buy or cut.

## The lift

![The lift, cut through the middle of the head, with the head down and up](docs/septum_stage_lift.png)

* **The leadscrew hangs from the beam.** A coupler joins it to the gearbox's
  shaft above the beam. Two flanged bearings hold it, one under the beam and
  one on it, with a shaft collar outside each. It turns, and does not move up
  or down.
* **The collars take the force.** Pushing the head down pushes the leadscrew
  up, which the lower collar passes to the lower bearing. The upper collar
  carries the head when it is lifted.
* **Two bearings, because one lets a shaft tilt.** A flanged bearing of this
  kind aligns itself. Two of them, 33 mm apart, keep the leadscrew upright.
* **A brass nut on the head is what it turns in.** The nut's flange lies on
  a printed bridge, which stands on the head's two spines, and four M3
  screws go through the flange into the bridge. Pushing the head down
  presses the flange onto the bridge; lifting it pulls on those screws.
* **The leadscrew's lower end is free.** With the head down it ends 3 mm
  below the nut. With the head up, the nut has climbed 32 mm, and the end is
  between the bridge's feet, 3 mm above the head's plate.
* **Force.** `stage.needle_force` is a guess of 5 N per needle, which test 1
  of septum_vials.md measures. All of a set's needles are counted as if
  pushed at once: 120 N for two rows, 180 N for three.
* **The motor has a gearbox**, 5.18:1. At about 1 A, with a leadscrew of 2 mm
  lead, it gives roughly 1 kN, so three rows would still do at 15 N per
  needle. A plain NEMA 17 gives about 240 N, which is too little for three
  rows with a margin of one half. A build checks this.
* **1 kN is more than the plates take.** The firmware has to stop at the
  head-down switch, and the driver's current should be set as low as works.
* **The leadscrew's push goes into a flanged bearing** under the beam. The
  gearbox's own shaft only takes 50 N along its axis.
* **Both leadscrews hold without power**, so the motors can be off while
  recording.

## The wash rows, and the vacuum

A wash row is a printed block in the place of six vials, with six wells. A
strip of silicone sheet over the wells, under a laser-cut clamp, is what the
needles go through. A channel along the block's bottom joins the wells to a
barb at one end, for the vacuum.

![The plates to cut](docs/septum_stage_plates.png)

**How it is connected**, from the tray to the wall:

1. A barb on each wash block (10-32 to 1/8 in), and tees that join the blocks.
2. About half a metre of soft 1/8 in tube, which follows the tray.
3. A disposable in-line filter. The valve's hole is 0.6 mm, and Clippard asks
   for 40 micron filtering; crumbs of silicone would block it.
4. **The valve: Clippard EV-2-24**, two-way, normally closed, 24 V, with
   10-32 ports. It is the in-line version of the odor valves (EV-2M-24), so
   it runs from valve output 24 of the driver board, or a spare channel now.
   Older Clippard catalogs rate it for vacuum (28 in Hg); the present data
   sheet does not say.
5. A flow meter with a needle valve (Dwyer RMA-26-SSV, 0.5 to 5 L/min), to
   set how much the vacuum draws.
6. House vacuum.

**What flows, with the head down in the wash rows:**

* **Vacuum valve open:** each open odor valve blows 200 mL/min of clean air
  down its inlet needle into a well. Carrier air is pulled backwards through
  every outlet tube and needle into its well. All of it leaves by the
  vacuum, and none goes to the fly.
* **Set the draw to about 1.5 L/min.** With five odor valves open (1 L/min),
  0.5 L/min comes back through the outlet tubes: about 40 mL/min each for
  twelve, which changes a tube's volume twice a second. The carrier tube
  still passes 0.5 L/min to the fly. Drawing more than the carrier flow
  would pull room air in at the fly's end.
* **Open the odor valves five at a time.** The regulator's 2 L/min are
  enough for ten lines at most (design.md).
* **Vacuum valve shut:** the wells are joined, so air from the open inlets
  leaves through all the outlet tubes into the carrier tube. That flushes the
  outlets forwards, faster, and past the fly. Either can be used, or one
  after the other.
* **Between recordings the head can stay down in the wash rows**, with the
  vacuum on: the needles are then shut off from the room and swept.

Not known: whether flushing backwards cleans better than forwards, and how
long either takes. Test 2 of septum_vials.md measures it, with a wash block
in place of the clean vial. The valve's flow under vacuum (about 3 L/min at
most, by its hole) is my estimate.

## Parts to buy

For the stage as set: 2 rows of six, 5 sets. Counts and lengths are those of
`out/report.md`, which follows `params.toml`.

| Part | What for | Source and price | How many | Sum |
|---|---|---|---|---|
| Linear rail MGN12 with a long block (MGN12H), 700 mm | The tray rides on two, with two blocks each | [RobotDigg](https://www.robotdigg.com/product/766): $32 for 600 mm with one block; 700 mm not priced | 2 | about $64 |
| Spare MGN12H block | The second block of each rail | [KB-3D](https://kb-3d.com/store/motion/1201-8387-kb3d-linear-rail-carriage-spare-multiple-types.html) $13.99 | 2 | $27.98 |
| Extrusion, 20 x 20 mm | Under the rails (2 of 700 mm), the head's spines (2 of 210 mm), the beam (249 mm) | [Vevor](https://www.vevor.com/s/1000-mm-2020-aluminum-extrusion) $66.90 for ten of 1 m; the lab may have it | 2.1 m | |
| T-nuts M5 for it, 100 | | [ZYLtech](https://www.zyltech.com/100x-zyltech-hammer-nuts-t-slot-for-2020-aluminum-extrusion-m4-or-m5/) $9.95 | 1 | $9.95 |
| Post, 1/2 in, 12 in long: Thorlabs TR12 | The head slides on two. 270 mm is the least | [Thorlabs](https://www.thorlabs.com/thorproduct.cfm?partnumber=TR12) $13.70; the lab has them | 2 | $27.40 |
| Sleeve bearing for a 1/2 in shaft, 1 in long, 5: igus RSI-0810-16 | In the head's two blocks, on the posts | [Zoro](https://zoro.com/igus-sleeve-bearing-12-idx1-in-l-pk5-rsi-0810-16/i/G2486416) $10.29 | 1 | $10.29 |
| Stepper NEMA 17, 2 A: 17HS19-2004S1 | Moves the tray | [StepperOnline](https://www.omc-stepperonline.com/nema-17-bipolar-59ncm-84oz-in-2a-42x48mm-4-wires-w-1m-cable-connector-17hs19-2004s1) $9.62 | 1 | $9.62 |
| Stepper NEMA 17 with a 5.18:1 planetary gearbox: 17HS19-1684S-PG5 | Lifts the head | [StepperOnline](https://www.omc-stepperonline.com/nema-17-stepper-motor-bipolar-l-48mm-w-gear-ratio-5-1-planetary-gearbox-17hs19-1684s-pg5) $28.86 | 1 | $28.86 |
| Leadscrew T8, lead 8 mm, with brass nut, 600 mm | The tray's | [ZYLtech](https://www.zyltech.com/8mm-t8x8-lead-screw-trapezoidal-acme-w-regular-brass-nut-pre-cut-lengths-150mm-2000mm/): $4.95 to $49.95 by length | 1 | |
| Leadscrew T8, lead 2 mm, with brass nut, 150 mm | The lift's | [ZYLtech](https://www.zyltech.com/8mm-t8x2-trapezoidal-acme-lead-screw-w-brass-nut-pre-cut-lengths-150mm-2000mm/): the same range | 1 | |
| Coupler, 5 to 8 mm and 8 to 8 mm | Motor to leadscrew | StepperOnline [ST-FC04](https://www.omc-stepperonline.com/5mm-8mm-flexible-coupling-18x25mm-cnc-stepper-motor-shaft-coupler-st-fc04), [ST-FC08](https://www.omc-stepperonline.com/8mm-8mm-flexible-coupling-18x25mm-cnc-stepper-motor-shaft-coupler-st-fc08) $1.27 | 1 each | $2.54 |
| Pillow block for 8 mm: KP08 | Both ends of the tray's leadscrew | [Digi-Key](https://www.digikey.com/en/products/detail/olimex-ltd/BEARING-KP08/21662076) $1.49 | 2 | $2.98 |
| Flanged bearing for 8 mm: KFL08 | Under the beam and on it: hold the lift's leadscrew | [Digi-Key](https://www.digikey.com/en/products/detail/olimex-ltd/BEARING-KFL08/21662462) $1.50 | 2 | $3.00 |
| Shaft collar, 8 mm, 2 | On the lift's leadscrew, outside each bearing: they take its push and the head's weight | [goBILDA](https://www.gobilda.com/2920-series-steel-set-screw-collar-8mm-bore-2-pack/) $4.99 | 1 | $4.99 |
| Ball bearing 8 x 22 x 7 mm (608), 2 | Rollers under the tray, below the head | [goBILDA](https://www.gobilda.com/1600-series-non-flanged-ball-bearing-8mm-id-x-22mm-od-7mm-thickness-2-pack/) $3.99 | 2 | $7.98 |
| Standoff M4, male-female, 20 mm: Keystone 24353 | Under the plate that holds the vials | [Digi-Key](https://www.digikey.com/en/products/detail/keystone-electronics/24353/1532148) $0.86 at 10 | 14 | $12.04 |
| Standoff M4, male-female, 35 mm | From that plate to the lid | not found | 14 | |
| Thumb nut M4: Essentra 08M040070TNB | Holds the lid | Digi-Key 145-08M040070TNB-ND, $0.43 | 14 | $6.02 |
| Clear cast acrylic, 1/4 in, 12 x 24 in: McMaster 8560K355 | Tray floor and head plate, from one sheet | [McMaster](https://www.mcmaster.com/product/8560K355/): price not read; $25.36 for 12 x 12 in, so about $50 | 1 | about $50 |
| Black Delrin (acetal), 1/4 in, 12 x 24 in: McMaster 8575K215 | Tray holes | [McMaster](https://www.mcmaster.com/product/8575K215/): price not read; [8575K115](https://www.mcmaster.com/product/8575K115/), 12 x 12 in, is $50.16, so about $95 | 1 | about $95 |
| Clear cast acrylic, 1/8 in, 12 x 24 in: McMaster 8560K257 | Lid and wash clamps, from one sheet | [Fisher](https://www.fishersci.com/shop/products/acrylic-sheet-12x24x1-8/NC1890130) resells it at $36.45 | 1 | $36.45 |
| Microswitch with lever: SS-5GL | Tray home, head up, head down | [Digi-Key](https://www.digikey.com/en/products/detail/omron-electronics-inc-emc-div/SS-5GL/272367) $2.09 | 3 | $6.27 |
| Hall switch, open drain: Allegro A1120EUA-T | Read the row's number | Digi-Key $1.35 | 3 | $4.05 |
| Magnet, 1/8 x 1/16 in, 10: K&J D21 | In the tray's floor: nine as set | [K&J](https://kjmagnetics.com/proddetail.asp?prod=d21) $1.32 | 1 | $1.32 |
| Stepper driver module TMC2209 | One per stepper, on the driver board | [electronics/README.md](electronics/README.md) | 2 | there |
| RJ45 to screw terminals: SchmalzTech ST-RJ45-R-MIN | On the stage, for the six sensors; a network cable goes to the board | [Digi-Key](https://www.digikey.com/en/products/detail/schmalztech-llc/ST-RJ45-R-MIN/15198971) $10.99 | 1 | $10.99 |
| Shielded cable, 4 wires of 22 AWG | To each motor | not found at a sensible price | 2 | |
| Valve, two-way, normally closed, 24 V: Clippard EV-2-24 | The vacuum | [AHE](https://aheinfo.com/product/clippard-ev-2-24-elec-valve) $25.90, [Wilson](https://www.wilson-company.com/product/ev-2-24/2-way-wire-leads-side-radial-valve-ev-series) $49.46 | 1 | $25.90 |
| Flow meter with needle valve, 0.5 to 5 L/min: Dwyer RMA-26-SSV | Sets the vacuum's draw | [Transcat](https://transcat.com/dwyer-instruments-rma-26-ssv-rma-26-ssv) $78.25 | 1 | $78.25 |
| In-line filter, 1/8 in barbs, 10 micron, 5 | Before the valve | [Skycraft](https://skycraftsurplus.com/products/in-line-filter-10-micron-1-8-inch-hose-barbs-5-piece.html) $6.95 | 1 | $6.95 |
| Silicone tube, 1/8 in bore, 10 ft | The vacuum line | [US Plastic](https://www.usplastic.com/catalog/item.aspx?itemid=36283) $9.70 | 1 | $9.70 |
| Barb, 10-32 to 1/8 in tube, 10: Clippard 11752-1-PKG | Wash blocks and valve | [Clippard](https://www.clippard.com/part/11752-1-PKG): price not shown | 1 | |
| Tee for 1/8 in tube, 10: McMaster 2808K166 | Joins the wash blocks | [McMaster](https://www.mcmaster.com/product/2808K166): price not read | 1 | |
| Silicone sheet, 1/16 in, 12 x 12 in: McMaster 5787T11 | The strips over the wells | [McMaster](https://www.mcmaster.com/product/5787T11/): price not read | 1 | |
| Needles, 18 gauge, 2 in, 6: Hamilton 90018 | Outlets | [Hamilton](https://www.hamiltoncompany.com/laboratory-products/needles/90018) $71.00 | 2 | $142.00 |
| Needles, 20 gauge, 2 in, 6: Hamilton 90020 | Inlets | [Hamilton](https://www.hamiltoncompany.com/needles/90020): not found | 2 | |
| Male luer lock to 1/16 in barb, 10: McMaster 51525K141 | One on every needle's hub | [McMaster](https://www.mcmaster.com/product/51525K141/): price not read | 3 | |
| Caps with septa, 100: Wheaton W240844 | One per vial, 60 as set | [Thomas Scientific](https://www.thomassci.com/Laboratory-Supplies/Caps/_/Polypropylene-Open-Top-Screw-Caps) $192.80 | 1 | $192.80 |
| **Sum of the prices found** | | | | **about $875** |

* **About $540 of that is the stage itself**, $180 of it the three sheets;
  the rest is needles and caps, which test 1 buys anyway. A dozen kinds of part have no price here.
* **Have already:** posts, needle clamps, the carrier tube, tubing, and
  probably the extrusion.
* **A first test with one row and two sets** needs rails of 200 mm, a 200 mm
  leadscrew, 8 standoffs of each kind, 12 needles and 12 vials. Everything
  else is the same, and stays in use when rows are added.
* **Hall switches and light.** Nothing in the box lights up: the row is read
  by magnets, and the limits by switches. An optical sensor's infrared LED
  may be seen by the microscope's detectors.

## Parts to cut

`make` writes these to `out/laser/`, at full size in mm, for the stage as
set. Red lines are cuts. A build fails if one does not fit the laser's bed
(`stage.laser_x`, `stage.laser_y`: 12 x 24 in, the sheets bought; set it to
the lab's if that is smaller), or if two holes are closer than 0.8 mm.

| File | Size as set | Sheet | What it is |
|---|---|---|---|
| `stage_tray_floor.svg` | 202 x 400 mm | A: 1/4 in acrylic | The vials stand on it. Holes for the four blocks, the leadscrew's nut, the standoffs, and the magnets that number the rows |
| `stage_head_plate.svg` | 253 x 104 mm | A | The needle bars hang under it, and it presses the outlet hubs down. Holes for the fittings, the inlet tubes and the posts |
| `stage_tray_holes.svg` | 202 x 400 mm | B: 1/4 in acetal | Holds the vials upright, 20 mm above the floor, with an opening for each wash block |
| `stage_lid.svg` | 202 x 400 mm | C: 1/8 in acrylic | A 3.5 mm hole per needle. Countersink them from above by hand |
| `stage_wash_clamp.svg` | 175 x 27 mm | C | Holds a silicone strip on a wash block. One per row |

* **Three sheets of 12 x 24 in.** Two 202 x 400 mm plates do not fit on one
  sheet either way, so each large plate has its own. The rest of A, 305 x
  210 mm at one end, takes the head plate, and the rest of C, a strip 103 mm
  wide, the two wash clamps, with 5 cm or more to spare around each. The
  tray's plates are 400 mm long at most, for every number of rows and sets
  that fits the room.
* **Why acrylic:** it cuts cleanly, is flat, and lets the vials be seen
  through the lid. Cast rather than extruded: it cracks less around holes.
* **Why acetal for the tray holes:** there is only 1.4 mm of sheet between
  two vials' holes, which acrylic cracks at. Acetal bends instead, cuts
  cleanly on a CO2 laser, and takes up little odor. It gives off
  formaldehyde as it is cut, so check that the lab's laser allows it. If not,
  1/4 in baltic birch plywood, which McMaster does not sell, is $6.95 for
  12 x 24 in at [OnlineMetals](https://www.onlinemetals.com/en/buy/0-25-inch-baltic-birch-plywood/pid/mp-00041688);
  wood takes up odor, which matters if a vial leaks.
* **Thickness:** `stage.sheet` and `stage.lid_sheet` are the sheets' 6.35
  and 3.175 mm. Cast acrylic may be up to 0.7 mm off: measure the sheets, set
  these, and build again. At the thinnest McMaster allows, the lid is 0.3 mm
  above the wash clamps, and the build says so.

A laser's cut is 0.1 to 0.2 mm wide, so holes come out that much larger. The
holes for vials (28.0 mm) and for needles assume the sizes in septum.py, of
which the cap's and the vials' are not measured yet.

## Parts to print

Drawn as plain shapes only (`dock/septum_stage.py`); each still has to be
designed with its screws before it is printed:

* a **needle bar** per row, and the strip over its inlet hubs (septum.py);
* a **wash block** per row;
* the **bridge** that holds the lift's nut, and the two **blocks** that slide
  on the posts, each with a sleeve bearing;
* four **risers** on the rails' blocks, and the **bracket** of the tray's nut;
* two **roller stands**, two **stands** under the pillow blocks, and a
  **bracket** for each motor;
* the **holder** of the Hall switches, the **brackets** of the three
  switches, and **feet** that hold the extrusions to the breadboard.

## Electronics

The [driver board](electronics/README.md) is changed for it, in the
generator, and rebuilt (KiCad's checks pass; it is still not made or tested):

* **The drivers stay.** A TMC2209 module runs these motors at about 1 A,
  which is enough: the lift has its gearbox.
* **Two stepper sockets instead of three**, STEPPER 1 (tray) and 2 (lift).
  They also still serve two pinch selectors.
* **A serial line to both drivers**, from the controller's pin A2, to set
  their current and read their state.
* **A connector SENSORS** where the third socket's was: 5 V, GND, and six
  inputs with pull-ups, for switches to GND and open-drain Hall switches.

| Input | Sensor | Reads low when |
|---|---|---|
| IN1 | Microswitch at the back of the rails | The tray is at home: the wash rows under the head |
| IN2 | Microswitch on a post | The head is up, and the tray may move |
| IN3 | Microswitch on a post | The head is down: the needles are in |
| IN4 to IN6 | Three Hall switches under the tray's floor | A magnet is over it. Together they give the group under the head: 1 for the wash rows, 2 for set 1, and so on; 0 between groups |

One network cable carries all eight wires to a small terminal board on the
stage. The vacuum valve is on valve output 24.

### Where the sensors are

![The Hall switches under the tray, the home switch behind it, and the two switches on a post](docs/septum_stage_sensors.png)

* **Row: three Hall switches** on a printed holder, which one screw holds in
  a hole of the breadboard. They are under the tray's floor, 25 mm behind the
  middle of the head, between a roller and the right rail, side by side
  across the tray. **Magnets** of 1/8 in are glued into holes of the laser-cut
  floor, 1.2 mm over the switches: for each group of rows, one for every 1 in
  its number written in binary.
* **Tray home: a microswitch** on a printed post at the back left. The back
  edge of the tray's floor presses its lever when the wash rows are under
  the head.
* **Head up and head down: two microswitches** on printed clamps around the
  right post. The head's block on that post presses the upper one from below
  when the head is up. The head's plate presses the lower one from above
  when the head is down.

### Which of them are needed

Two of the six. The rest check that nothing went wrong, and can wait.

* **Positions come from counting steps**, from the two switches that mark a
  home. A leadscrew does not slip, a step of the tray is 0.005 mm, and the
  rows are 30 mm apart by how the plates are cut. So there is no need to
  find both ends and divide, or for a sensor per row.
* **How exact it has to be: about 1 mm.** A needle has to find its 3.5 mm
  hole in the lid, which leaves 1.1 mm either way, and the septum under it is
  wider than that. In depth, a few mm do not matter. Steps are 200 times
  finer.
* **Head up is needed.** The tray must not move with needles in vials, and at
  power-up the head may be down. Lifting until this switch closes is always
  safe.
* **Tray home is needed**, as the place to count from after power-up. With
  an 8 mm lead the tray can be pushed by hand when the motors are off.
* **Head down, and the three Hall switches with their magnets, can be left
  out.** What they catch is a lost step, or a count that started from the
  wrong place. The firmware can catch the same a little later: the head
  comes back up after each recording, and the tray comes home to the wash
  rows at each change of sets, so each switch should close at the count
  expected, and the recording is flagged if it does not. The Hall switches
  would say so before a recording, and they cost $6. Their holes in the
  tray's floor can stay empty, and the board keeps the inputs.
* **Sensing the motor's current instead of switches: not worth it here.**
  No new chip is needed: the TMC2209 on the modules detects a stall. It
  takes a serial line to each driver, which the board now has, the driver's
  DIAG pin wired to a free sensor input, firmware for both, and tuning. It
  works from the motor's speed, so not when it is slow. And it finds an end
  by running into it: the lift can push about 1 kN through its gearbox,
  which is no way to find the top. For the tray (about 70 N) it would work,
  and replace a $2 switch.
* **The serial line is on the board for what else it gives**
  ([electronics/README.md](electronics/README.md), "The drivers' serial
  line"): the firmware sets each motor's current, which the lift wants low,
  and sees an unplugged motor or a hot driver.

## Control

**The firmware is written**, [control/firmware/stage](control/firmware/stage/stage.ino),
and tested only in simulation: its commands, settings and checks are in
[control/README.md](control/README.md#the-septum-stage). It does what this
list asks. What it has to do:

* **Firmware on the board's second controller**, in place of the selector's:
  `home`, `go N` (0 for the wash rows), `down`, `up`, and a status line.
* **Never move the tray unless IN2 says the head is up.** At power-up the
  head may be down, with needles in vials: lift first, then find home.
* **Count steps from the two home switches**, and check them on the way
  back: IN2 has to close within a few steps of the count when the head comes
  up, and IN1 when the tray comes home to the wash rows. If not, steps were
  lost, and the recording before is flagged. A wrong row means mislabeled
  odors, as with the selector.
* **If the Hall switches are fitted**, they must give the group asked for
  after each move of the tray, or the command fails. **If the head-down
  switch is fitted**, `down` ends at IN3 and fails if it does not close.
* **A script like `control/run_sets.py`**, now [`control/run_stage.py`](control/README.md#running-a-set-of-recordings): for each set, wash (go 0, down,
  vacuum on, flush the valves five at a time, up), go to the set, down, run
  its `olf` config. It tells `olf` the set, for the delay it saves.
* **Motors off while recording.**

## Plan

1. **Test 1 of septum_vials.md**, by hand: caps, needles, the force per
   needle and the hole in the cap. Put them in `stage.needle_force` and
   `septum.py`.
2. **Test 2**, carry-over, with the outlet tubes as they would be here. It
   decides whether design 2 can be used at all.
3. **Design and print one needle bar**, and try it under a head plate on the
   lift alone: posts, beam, gearbox motor and leadscrew, over a cassette on
   the bench. Measure the force, and see that twelve needles find their holes.
4. **Build the tray for one row and two sets**:
   `make ARGS="--set stage.rows=1 --set stage.sets=2"` writes its plates.
   Rails, leadscrew, rollers, lid.
5. **Sensors and firmware**, on the driver board or on an Arduino with two
   drivers until the board is made.
6. **A wash block and the vacuum line**, and test 2 again with it.
7. **Then two rows**, and as many sets as the rig takes.

## What is open

* Everything in "Parts to print".
* **How well the lid's plain holes lead twelve to thirty-six needles in.**
  The posts' bearings and the rails set how well they line up.
* **Whether needles as long as these stay straight.** A head built to last
  would use plain needle tubing fixed in the bar, as said in septum_vials.md.
* **Where it stands on a rig**, and where the carrier tube and its clamps
  are held. It is 799 mm long as set, which is nearly all of the strip
  beside the microscope's head.
* **Onsets.** Every vial has the same 300 mm of outlet tube, and the rows'
  clamps are 36 mm apart on the carrier tube, as in the magazine. The
  `odor_delay` section of the report is still the magazine's.
* **The wash blocks' material.** Printed plastic takes up odor. It is
  downstream of everything while the vacuum is on, but not while the head
  rests in it with the vacuum off.
