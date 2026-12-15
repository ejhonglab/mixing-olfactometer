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
([O'Keefe Controls type M](https://catalog.okeefecontrols.com/item/precision-metal-orifices-barb-connections/precision-metal-orifices-adapter-barb-x-10-32-unf/m-4-br)),
which screw in where the plain barbs are now. They go in the valve manifold
(upper pictures) or in the dock's upper block (lower pictures).

![Orifices in the valve manifold or in the dock](docs/restrictors.png)

Buy more than you need, measure the flow through each at one pressure, and use
the ones that match: as sold, their holes vary by more than 10% in diameter.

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
| `restrictor.part` | M-4 | Smaller holes split more evenly but need more pressure: `report.md` has both |
| `restrictor.at` | valve | `dock` moves the orifices into the dock's upper block |
| `restrictor.slots`, `.slot_flow` | 5, 80 | Lines open at once, and mL/min through each |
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

```sh
make test
```
