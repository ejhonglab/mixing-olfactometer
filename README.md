# mixing-olfactometer

A lever-operated dock that connects all six lines of a 6-vial carrier at once,
and a matched flow restrictor for every line, so that flow splits evenly
between whichever odors are open. It is a demo design for the olfactometer in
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

## Parts to order

This is for the restrictors only, which work with the current quick disconnects.
The dock can come later; `out/report.md` lists its parts.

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

## Changing the design

`make` needs Python 3.12 to 3.14, `make` and `git`. The first run installs the
CAD tools into `venv`; after that, it only builds if something changed.

```sh
make                                        # build everything into out/ (about 5 minutes)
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

A build writes STL and STEP files, a PrusaSlicer plate, `report.md` and the
pictures to `out/`. It fails if any check does: parts that run into each other
anywhere along the lever's travel, O-ring squeeze, hand force, stress and so on.

## Development

`make setup` installs the tools without building. The caching, checks and
geometry helpers are in [cad-build](https://github.com/tom-f-oconnell/cad-build),
and the pictures are drawn by
[cad-render](https://github.com/tom-f-oconnell/cad-render).
[design.md](design.md) explains why the dock and restrictors are the way they are.
[swapping.md](swapping.md) has notes on exchanging vials automatically, which is not
designed yet.

```sh
make test
```
