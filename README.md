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
