# How evenly odors are mixed at the fly

A simulation of the air from the needles to the end of the carrier tube (`cfd/`), to
find the best and the worst that a fly can get. It is for 2 L/min in all and 200 mL/min
through each open needle. **Nothing here was measured**, but it is
[quick to test with a PID](#testing-it).

## The answer

* **On the rig as it is now, an odor that is open alone is poorly mixed**, whichever needle
  it comes from. It mostly stays on one side of the tube, so what a fly gets depends on
  where it is, to within a millimeter: usually 0.36 to 1.51 times what perfect mixing would
  give, and at worst almost nothing or 2.8 times that. A tube that is bowed by 2 mm
  is enough to bring the odor to the axis, or to keep it away from there.
* **Several open needles mix better, but not reliably**: usually 0.78 to 1.20, but at
  worst about as badly as one.
* **A quarter turn of the tube would help a lot**, in any direction, and **a second one at a
  right angle to it** would mix well. The rig has none now. The magazine's tube has two
  bends, and mixes well too.

The table has the lowest and the highest concentration that a fly could get within 1 mm
of the tube's axis. 1 is what perfect mixing would give: a tenth of what comes out of the
needle. CV is the standard deviation over all the air in the tube, over the mean.

| Within 1 mm of the tube's axis | Needles open | Best case | Usually | Worst case | At the axis, in all cases | CV, in all cases |
|---|---|---|---|---|---|---|
| Rig as it is now | 1 | 0.99 to 1.29 | 0.36 to 1.51 | 0.14 to 2.68 | 0.20 to 1.95 | 15% to 87% |
| Rig as it is now | 2 or 5 | 0.99 to 1.02 | 0.78 to 1.20 | 0.05 to 2.56 | 0.20 to 2.07 | 0.9% to 84% |
| Rig with a quarter turn in its tube | 1 | 0.95 to 1.02 | 0.82 to 1.17 | 0.56 to 1.55 | 0.73 to 1.15 | 2.6% to 36% |
| Rig with a quarter turn in its tube | 2 or 5 | 1.00 to 1.00 | 0.95 to 1.06 | 0.39 to 1.56 | 0.82 to 1.20 | 0.1% to 41% |
| Rig with two, at a right angle to each other | 1 | 0.99 to 1.00 | 0.92 to 1.04 | 0.81 to 1.13 | 0.87 to 1.00 | 0.7% to 13% |
| Rig with two, at a right angle to each other | 2 or 5 | 1.00 to 1.00 | 0.99 to 1.01 | 0.83 to 1.20 | 0.92 to 1.08 | 0.0% to 13% |
| Magazine | 1 | 0.99 to 1.01 | 0.93 to 1.08 | 0.80 to 1.24 | 0.98 to 1.03 | 0.6% to 14% |
| Magazine | 2 or 5 | 1.00 to 1.00 | 0.98 to 1.02 | 0.83 to 1.21 | 0.97 to 1.10 | 0.0% to 12% |
| 100 to 150 mm of straight tube, if an odor started along the wall and nothing stirred it |  | 0.00 to 1.37 | 0.04 to 1.70 | 0.06 to 1.79 | 0.13 to 0.80 | 76% to 153% |
| 100 to 150 mm of straight tube, if an odor started in the middle and nothing stirred it |  | 1.20 to 1.46 | 1.62 to 2.59 | 1.91 to 4.03 | 1.42 to 3.70 | 22% to 108% |

The cases differ in what is not known, or can change: how far the needles stick into the
tube, which ones are open, how fast the odor diffuses, and, on the rig, whether its tube
is straight or bowed by 2 mm. The best and the worst are those with the least and the
most between the two concentrations, and "usually" has the medians of each. With several
needles open, the real spread is probably somewhat larger than here
([why](#how-far-to-trust-it)).

The lowest and the highest over all cases, by how far the needles stick out (-1.5 mm is a
needle that ends that far inside its hole):

| Needles stick out by | Rig as it is now, 1 open | 5 open | With a quarter turn, 1 open | 5 open | With two, 1 open | 5 open |
|---|---|---|---|---|---|---|
| -1.5 mm | 0.06 to 1.83 | 0.33 to 1.87 | 0.64 to 1.43 | 0.69 to 1.30 | 0.81 to 1.13 | 0.95 to 1.05 |
| 0 mm | 0.12 to 1.65 | 0.51 to 1.52 | 0.78 to 1.30 | 0.76 to 1.20 | 0.87 to 1.09 | 0.92 to 1.06 |
| 1.5 mm | 0.07 to 1.77 | 0.33 to 1.68 | 0.58 to 1.40 | 0.74 to 1.27 | 0.84 to 1.08 | 0.92 to 1.08 |
| 3 mm | 0.11 to 2.72 | 0.15 to 2.62 | 0.52 to 1.55 | 0.58 to 1.45 | 0.80 to 1.11 | 0.84 to 1.19 |
| 4.5 mm | 0.01 to 2.76 | 0.28 to 1.82 | 0.47 to 1.45 | 0.75 to 1.34 | 0.83 to 1.11 | 0.91 to 1.11 |

![An odor across the end of the tube, for five depths of the needles](docs/mixing_fly.png)

## Which needle, and what the second row does

An odor that is open alone, in a straight tube:

| Needles stick out by | Other row | Needle 1, furthest from the fly | Needle 3 | Needle 6, closest to it |
|---|---|---|---|---|
| -1.5 mm | makes no difference | 0.25 to 1.49, CV 49% | 0.23 to 1.53, CV 51% | 0.19 to 1.61, CV 53% |
| 0 mm | makes no difference | 0.36 to 1.39, CV 39% | 0.34 to 1.42, CV 40% | 0.30 to 1.48, CV 42% |
| 1.5 mm | none | 0.41 to 1.37, CV 32% | 0.37 to 1.41, CV 38% | 0.29 to 1.56, CV 50% |
| 1.5 mm | yes | 0.28 to 1.54, CV 43% | 0.30 to 1.60, CV 52% | 0.32 to 1.61, CV 43% |
| 3 mm | none | 0.30 to 1.59, CV 54% | 0.24 to 1.62, CV 59% | 0.24 to 1.77, CV 68% |
| 3 mm | yes | 0.18 to 1.95, CV 71% | 0.23 to 1.89, CV 66% | 0.50 to 1.10, CV 39% |
| 4.5 mm | none | 0.27 to 1.73, CV 66% | 0.19 to 1.85, CV 74% | 0.15 to 1.81, CV 70% |
| 4.5 mm | yes | 0.43 to 1.56, CV 40% | 0.43 to 1.11, CV 39% | 0.39 to 2.46, CV 77% |

* **If the needles do not stick out**, those that are shut are not in the way. All needles of
  a row then do about the same, as the last one has only 25 mm less of tube to the fly,
  and a second row makes no difference.
* **If they stick out, and there is one row**, the needle furthest from the fly mixes best,
  and the closest one worst or nearly so, as shut needles after an open one stir its odor.
  But none of them mixes well.
* **If they stick out, and there is a second row**, there is no such order: which needle does
  best depends on how far they stick out, and is less certain
  ([why](#how-far-to-trust-it)).
* **The angle between the rows** hardly changes how well an odor mixes, but where it goes. It
  ends up across from its own needle if there is one row, if the rows are opposite each
  other, or if the needles do not stick out. If they do, and the rows are 90 degrees apart,
  the shut needles of the other row push it aside as well.

## The narrower tube at the end

The last part of the rig's tube is a narrower one that slides in it: 3/16 in inside, with a
wall of 1/32 in (McMaster 5239K12 in 5033K33, by the
[bill of materials](https://github.com/ejhonglab/11channel_olfactometer)). All numbers for
the rig have it. **The step down to it does not mix the odors.** It squeezes the same
pattern into three quarters of the width, so the odor is as uneven as before, but changes
more from one millimeter to the next. Sliding the tube in or out matters little, as that
only makes the way to the fly shorter or longer:

| Needle 3 open, needles stick out by 1.5 mm | Within 1 mm of the axis | CV |
|---|---|---|
| As it is: the step 47 mm after the last needle, and the end at 106 mm | 0.30 to 1.60 | 52% |
| Without the narrower tube | 0.44 to 1.49 | 53% |
| Pushed in by 25 mm | 0.23 to 1.64 | 55% |
| Pulled out by 25 mm | 0.36 to 1.55 | 49% |

It is much the same for needles 1 and 6, and at the other depths. The step changes the CV by
5% at most, but makes the range within 1 mm of the axis wider, usually by 20%. Sliding
the tube by 25 mm changes the CV by about 10%, or by up to a third if the needles stick out
by 4.5 mm.

## Why

* **The air is laminar**: the Reynolds number is about 440 in the carrier tube and 240
  in a needle, so nothing stirs it but the jets from the needles and bends.
* **A jet crosses the tube and piles up on the other side.** How far it gets depends on
  how deep the needle is, and on the needles after it, which are obstacles.
* **After that only diffusion is left, and it is slow.** In a straight tube, what is
  left of the unevenness halves every 250 mm, for an odor that diffuses at 0.07 cm²/s
  (150 mm at 0.12, 350 mm at 0.05), as long as it is a matter of one side of the tube
  against the other. Finer patterns, as some needles that stick out by 4.5 mm make them,
  even out almost three times as fast. A wider or narrower tube does not change that.
* **A bend stirs.** The fast air in the middle of the tube is thrown outwards, and
  returns along the walls, in two swirls side by side. They carry an odor from one side
  of the tube to the other if the tube bends towards one of those sides. If it bends
  across, each swirl keeps to its own side, and the odor stays where it is. So a second
  turn, at a right angle to the first, helps an odor that the first one did not.

![An odor in the tube, seen from the side](docs/mixing_jets.png)

![Unevenness against distance](docs/mixing_distance.png)

## Mixtures

The odors of a mixture do not all go the same way, so their proportions depend on where
the fly is. The other open needles also stir an odor, so there can be more or less of it
at the fly than when it is open alone, although as much comes out of its needle:

| | Two odors of a mixture differ by up to, at the axis | within 1 mm of the axis | An odor in a mixture, over the same one alone, at the axis | in half of all cases | within 1 mm of the axis |
|---|---|---|---|---|---|
| Rig as it is now | 6.8 x | 29.9 x | 0.13 to 10.0 | 0.87 to 1.33 | 0.04 to 24.4 |
| Rig with a quarter turn in its tube | 1.4 x | 3.5 x | 0.77 to 1.3 | 0.97 to 1.04 | 0.37 to 1.9 |
| Rig with two, at a right angle to each other | 1.1 x | 1.3 x | 0.99 to 1.2 | 1.01 to 1.04 | 0.85 to 1.3 |
| Magazine | 1.1 x | 1.4 x | 0.97 to 1.1 | 0.99 to 1.00 | 0.85 to 1.2 |

On the rig as it is now, this can look like a mixture effect in an experiment that
compares a mixture with its components.

## What would help

* **A quarter turn in the tube**, between the needles and the narrower tube: an odor that is
  open alone then gets to 0.47 to 1.55 within 1 mm of the axis, and usually to 0.82 to 1.17.
  The direction matters little: in line with the needle it is 0.58 to 1.40, across it
  0.47 to 1.55, and midway 0.48 to 1.42. With a radius of 75 mm, a turn adds 138 mm of
  tube, and so 0.13 s to the odor's delay.
* **Two quarter turns**, the second at a right angle to the first: 0.80 to 1.13, and usually
  0.92 to 1.04, for either row.
* **Five open lines at all times**, with solvent vials for the rest, as in
  [the fallback in design.md](design.md#the-fallback-always-five-lines-open), help as a
  rule, but not at worst. It is usually 0.83 to 1.15, and at worst 0.33 to 1.87
  if the needles stick out by at most 1.5 mm, or 0.15 to 2.62 if they stick out further.
* **More straight tube** helps too, but it takes a lot: 600 mm of it, instead of 106, does
  about as much as one quarter turn.

A static mixer was not simulated. It would add surfaces that odors stick to.

## What is assumed

* **The needles' depth** in the tube is not known: -1.5 (ends inside its hole) to
  4.5 mm. `dock/septum.py` draws 1.5 mm. All are 16 gauge, 5 mm apart, and
  perpendicular to the tube.
* **The rig's lengths are off a photo**, within about 10%: 47 mm from the last needle to
  the narrower tube, and 106 mm to its end. The septum stage keeps this tube as it is.
  The magazine's are those of `params.toml`, from the set nearest to the fly; the farthest
  set is 170 mm further away.
* **On the rig, the rows of needles are 90 degrees apart** around the tube, with 6 and 5
  needles, and the second row 2.5 mm further along, so that they alternate.
* **In the magazine, they are opposite each other**, and also alternate. If they were
  drilled exactly face to face, it would mix about as well (0.90 to 1.11 with two facing
  needles open), but needles deeper than about 3.2 mm would touch.
* **The rig's tube is straight, or bowed by 2 mm** over its length, towards or away from
  either row. The quarter turn is one of 75 mm radius, right before the narrower tube.
* **Clean air comes in smoothly**, as from a long straight tube.
* **Diffusivities of 0.05 to 0.12 cm²/s**, from 1-octanol to acetic acid or ethanol
  ([Tang et al. 2015](https://acp.copernicus.org/articles/15/5585/2015/)). The pictures
  are for 0.07, as of an ester or alcohol of about 6 carbons.
* **The odor has been on for a while.** How quickly it starts and stops at the fly is
  another question, and so is what sticks to the tube's wall.
* **The simulation ends at the tube's end**, about 10 mm before the fly. That takes the
  air 3 to 10 ms, in which odor diffuses by 0.2 to 0.4 mm, and room air does not get to
  the middle of the stream.

## How far to trust it

How deep the needles are, and how straight the tube is, matter more than the errors of
the simulation. `make mixing ARGS="--check"` compares it with results that are known:

| What | Here | Should be |
|---|---|---|
| Speeds in a long straight tube at 2 L/min | within 0.3% of the highest | |
| Pressure drop of that tube | 1.015 | 1 |
| How fast an odor on one side of it evens out | 0.974, or 1.006 at 40 degrees to the cells | 1 |
| Odor that leaves a tube, for each part that enters | 1.0000 | 1 |
| Length of the swirl where a tube gets twice as wide, in step heights over Re, at Re 50, 100 and 200 | 0.0876, 0.0871, 0.0871 | 0.0875 |
| Pressure drop of a long bend at Dean number 92, over that of a straight tube | 1.502 | 1.452 (Ito), 1.498 (White) |

The first four are theory for laminar flow. The swirl is from
[Selvam et al.](https://arxiv.org/abs/1602.07151), and the bend from the formulas in
[De Amicis et al.](https://re.public.polimi.it/retrieve/e0c31c0d-6f66-4599-e053-1705fe0aef77/Experimental%20and%20numerical%20study%20of%20the%20laminar%20flow%20in%20helically%20coiled%20pipes_11311-861372_Cammi.pdf)

**With one needle open**, cells of 0.75 of the size gave these instead of the numbers above,
on the straight rig:

| Needles stick out by | Other row | Needle 1 | Needle 3 | Needle 6 |
|---|---|---|---|---|
| 1.5 mm | none | 0.41 to 1.40, CV 38% | | 0.32 to 1.58, CV 52% |
| 1.5 mm | yes | 0.34 to 1.52, CV 43% | 0.25 to 1.47, CV 46% | 0.29 to 1.64, CV 44% |
| 3 mm | none | 0.46 to 1.50, CV 44% | | 0.32 to 1.76, CV 66% |
| 3 mm | yes | 0.19 to 2.34, CV 76% | 0.29 to 2.23, CV 68% | 0.40 to 1.08, CV 43% |
| 4.5 mm | yes | 0.67 to 1.05, CV 15% | 0.29 to 1.36, CV 42% | 0.26 to 2.07, CV 74% |

So the unevenness holds, but where the odor ends up can shift, and with it the numbers
near the axis: by up to 0.15 if needles stick out by 1.5 mm, and by 0.4 if they stick out
further. The odor of needle 1 at 4.5 mm passes ten others that are in its way, and is the
least certain: five sizes of cells gave CVs of 15% to 40%. On the rig, it would then also
matter by how much each needle is off. With a quarter turn, needle 3 had a CV of 8%, 15%
and 11% at 1.5, 3 and 4.5 mm, instead of 7%, 11% and 11%. Letting the air settle for longer
changed nothing.

**With several open needles, the real spread is probably somewhat larger than in the
tables.** Their jets are close to an instability, where little decides which way they go,
and finer cells mixed most of them less well. On the straight rig, within 1 mm of the axis:

| Open | Needles stick out by | Cells as for the tables | Cells of 0.75 of the size |
|---|---|---|---|
| 1, 2, 3, 4, 5 | 1.5 mm | 0.52 to 1.44, CV usually 13% | 0.44 to 1.55, CV usually 16% |
| 1, 3, 5, 8, 10 | 1.5 mm | 0.45 to 1.62, CV usually 10% | 0.40 to 1.83, CV usually 17% |
| 3, 9 | 0 mm | 0.54 to 1.71, CV usually 26% | 0.52 to 2.09, CV usually 27% |
| 1, 3, 5, 8, 10 | 0 mm | 0.58 to 1.52, CV usually 12% | 0.36 to 2.16, CV usually 12% |
| 1, 2, 3, 4, 5 | 3 mm | 0.28 to 2.29, CV usually 20% | 0.21 to 2.14, CV usually 18% |
| 3, 9 | 3 mm | 0.25 to 2.40, CV usually 57% | 0.20 to 2.01, CV usually 53% |
| 1, 3, 5, 8, 10 | 4.5 mm | 0.51 to 1.82, CV usually 19% | 0.24 to 2.11, CV usually 33% |

In 24 of the 97 cases (and in some more on the finer cells) the flow never becomes quite
steady. For those, the results are means over 0.1 s, and what a fly gets flickers around
them.

## Testing it

If an odor is well mixed, a PID reads the same anywhere across the end of the tube. In the
simulation of the rig as it is now, it does not. This needs a PID, something that moves
it in steps of 0.5 mm, and about an hour.

1. **See how far the needles stick out**, by looking into the end of the tube, and lay a
   ruler along the tube to see how far it is bowed. (`--wide` and `--end` are the mm from
   the last needle to the narrower tube and to its end, if they are not 47 and 106.) Then
   `make mixing ARGS="--open 3 --depth 1.5 --pid 900"` prints what to expect: here for
   needle 3, needles that stick out by 1.5 mm, and a PID that draws in 900 mL/min.
   If they stick out by 3 mm or more, compare only how much the readings below differ,
   and not where the highest is.
2. **Make the PID draw in as little as possible**, as it reads the mean of all the air that
   it draws in. A miniPID 200B takes
   [900 mL/min at its lowest speed](https://aurorascientific.com/products/neuroscience/minipid/),
   almost half of what is in the tube, and a 200C
   [300](https://aurorascientific.com/products/neuroscience/200c-minipid/). A tee in front
   of it helps too: a thin needle in the tube, and clean air through a valve for the rest.
3. **Open one odor**, at the usual flows, and leave it on. Hold the PID's needle about 3 mm
   inside the end of the tube, so that it draws in no air from the room.
4. **Read it at five spots**: on the axis, and 1.5 mm from there towards and away from each
   row of needles. Go back to the axis after each one, as a vial runs down.
5. **Repeat that** for the first, a middle and the last needle of each row, with the same vial.
6. **Then put a meter of coiled tube** (two loops, 15 cm wide) between the needles and the
   end, and repeat one needle. In the simulation, the five are then within 3% of each
   other. If they still differ, it is not because of the mixing.

The highest of the five readings over the lowest, in the simulation, with one odor open:

| Highest reading over the lowest, if the PID draws in | 300 mL/min | Usually | At least 1.5 in | 900 mL/min | Usually | At least 1.5 in |
|---|---|---|---|---|---|---|
| Rig as it is now | 1.42 to 18 | 3.13 | 99% of cases | 1.14 to 5 | 1.87 | 78% of cases |
| Rig with a quarter turn in its tube | 1.05 to 2.7 | 1.34 | 27% of cases | 1.03 to 1.9 | 1.20 | 9% of cases |
| Rig with two, at a right angle to each other | 1.02 to 1.4 | 1.11 | 0% of cases | 1.01 to 1.2 | 1.06 | 0% of cases |
| Magazine | 1.02 to 1.4 | 1.14 | 0% of cases | 1.01 to 1.3 | 1.09 | 0% of cases |

So if most needles are within 1.2 without the coil, the rig mixes better than this
document says. **Reading only on the axis would not show it**: a PID that draws in 900
mL/min there is within 20% of perfect mixing in 64% of the cases on the rig as it is
now, and one that draws in 300 mL/min in 43%.

**Without a PID**, smoke shows where the air of one needle goes: blow it through that
needle into a spare piece of clear tube with the same needles, and look at the tube's end
in a dark room, with a sheet of light across it. Smoke hardly diffuses, so it looks less
mixed than an odor would be.

## Running it

```sh
make mixing                                          # all of the above
make mixing ARGS="--open 3 --depth 1.5"              # one case, on the rig as it is now, and what a PID should read
make mixing ARGS="--open 1,2,3 --place turned"       # three open needles, with a quarter turn
make mixing ARGS="--check"                           # against known results
```

All of it takes about 2 hours on an RTX 3060, and one case one or two minutes. It needs
an NVIDIA GPU; without one it also runs, but very slowly. The first run installs
[Warp](https://github.com/NVIDIA/warp) and Matplotlib into `venv`. Sizes, flows and the
list of cases are in `cfd/cases.py`, and `out/mixing/results.csv` has every result.

The flow is found with the lattice Boltzmann method (27 directions, cumulant collision:
[Geier et al. 2015](https://doi.org/10.1016/j.camwa.2015.05.001)) on cells of 0.21 to
0.25 mm, and then the odors in that flow with finite volumes, on cells of 0.1 mm near the
needles. If the flow does not become steady, both are computed together and averaged over
0.1 s. The tube is solved in pieces, each of which starts with what leaves the one before.
