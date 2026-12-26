# How evenly odors are mixed at the fly

A simulation of the air from the needles to the end of the carrier tube (`cfd/`), to
find the best and the worst that a fly can get. It is for 2 L/min in all and 200 mL/min
through each open needle. **Nothing here was measured**, but it is
[quick to test with a PID](#testing-it).

## The answer

* **On the rig as it is now, an odor that is open alone is poorly mixed.** It mostly
  stays on one side of the tube, so what a fly gets depends on where it is, to within a
  millimeter: usually 0.4 to 1.5 times what perfect mixing would give, and at worst
  almost nothing or three times that. A tube that is bowed by 2 mm is enough to bring the
  odor to the axis, or to keep it away from there.
* **Several open needles mix better, but not reliably**, above all if they stick out by
  3 mm or more.
* **One quarter turn of the tube would help a lot**, if it is towards or away from one of
  the rows of needles, and not across them. The rig has none now.
* **The magazine mixes well**, as its tube has two bends.

The table has the lowest and the highest concentration that a fly could get within 1 mm
of the tube's axis. 1 is what perfect mixing would give: a tenth of what comes out of the
needle. CV is the standard deviation over all the air in the tube, over the mean.

| Within 1 mm of the tube's axis | Needles open | Best case | Usually | Worst case | At the axis, in all cases | CV, in all cases |
|---|---|---|---|---|---|---|
| Rig as it is now | 1 | 1.08 to 1.27 | 0.37 to 1.49 | 0.16 to 2.90 | 0.08 to 2.39 | 17% to 102% |
| Rig as it is now | 2 or 5 | 0.97 to 0.99 | 0.81 to 1.21 | 0.11 to 2.76 | 0.13 to 2.39 | 0.9% to 96% |
| Rig with a quarter turn towards or away from a row of needles | 1 | 0.98 to 1.03 | 0.88 to 1.11 | 0.70 to 1.34 | 0.71 to 1.25 | 1.7% to 24% |
| Rig with a quarter turn towards or away from a row of needles | 2 or 5 | 1.00 to 1.00 | 0.97 to 1.04 | 0.71 to 1.32 | 0.69 to 1.25 | 0.1% to 22% |
| Rig with a quarter turn across them | 1 | 0.91 to 1.12 | 0.72 to 1.33 | 0.34 to 1.58 | 0.82 to 1.14 | 7.9% to 45% |
| Rig with a quarter turn across them | 2 or 5 | 1.00 to 1.01 | 0.97 to 1.04 | 0.64 to 1.44 | 0.97 to 1.16 | 0.2% to 29% |
| Magazine | 1 | 0.99 to 1.01 | 0.93 to 1.08 | 0.80 to 1.24 | 0.98 to 1.03 | 0.6% to 14% |
| Magazine | 2 or 5 | 1.00 to 1.00 | 0.98 to 1.02 | 0.83 to 1.21 | 0.97 to 1.10 | 0.0% to 12% |
| 100 to 150 mm of straight tube, if an odor started along the wall and nothing stirred it |  | 0.00 to 1.37 | 0.04 to 1.70 | 0.06 to 1.79 | 0.13 to 0.80 | 76% to 153% |
| 100 to 150 mm of straight tube, if an odor started in the middle and nothing stirred it |  | 1.20 to 1.46 | 1.62 to 2.59 | 1.91 to 4.03 | 1.42 to 3.70 | 22% to 108% |

The cases differ in what is not known, or can change: how far the needles stick into the
tube, which ones are open, how fast the odor diffuses, and, on the rig, whether its tube
is straight or bowed by 2 mm. The best and the worst are those with the least and the
most between the two concentrations, and "usually" has the medians of each.

The lowest and the highest over all cases, by how far the needles stick out (-1.5 mm is a
needle that ends that far inside its hole):

| Needles stick out by | Rig as it is now, 1 open | 5 open | With a quarter turn towards or away from a row, 1 open | 5 open |
|---|---|---|---|---|
| -1.5 mm | 0.06 to 1.83 | 0.51 to 1.56 | 0.75 to 1.20 | 0.87 to 1.11 |
| 0 mm | 0.12 to 1.65 | 0.66 to 1.45 | 0.82 to 1.14 | 0.92 to 1.09 |
| 1.5 mm | 0.07 to 1.74 | 0.48 to 1.60 | 0.73 to 1.23 | 0.89 to 1.18 |
| 3 mm | 0.10 to 2.20 | 0.06 to 1.95 | 0.70 to 1.31 | 0.77 to 1.24 |
| 4.5 mm | 0.02 to 2.94 | 0.07 to 2.05 | 0.67 to 1.35 | 0.65 to 1.26 |

![An odor across the end of the tube, for five depths of the needles](docs/mixing_fly.png)

## Why

* **The air is laminar**: the Reynolds number is about 440 in the carrier tube and 240
  in a needle, so nothing stirs it but the jets from the needles and bends.
* **A jet crosses the tube and piles up on the other side.** How far it gets depends on
  how deep the needle is, and on the needles after it, which are obstacles.
* **After that only diffusion is left, and it is slow.** In a straight tube, what is
  left of the unevenness halves every 250 mm, for an odor that diffuses at 0.07 cm²/s
  (150 mm at 0.12, 350 mm at 0.05). A wider or narrower tube does not change that.
* **A bend stirs.** The fast air in the middle of the tube is thrown outwards, and
  returns along the walls, in two swirls side by side. They carry an odor from one side
  of the tube to the other if the tube bends towards one of those sides. If it bends
  across, each swirl keeps to its own side, and the odor stays where it is.

![An odor in the tube, seen from the side](docs/mixing_jets.png)

![Unevenness against distance](docs/mixing_distance.png)

## Mixtures

The odors of a mixture do not all go the same way, so their proportions depend on where
the fly is. The other open needles also stir an odor, so there can be more or less of it
at the fly than when it is open alone, although as much comes out of its needle:

| | Two odors of a mixture differ by up to, at the axis | within 1 mm of it | An odor in a mixture, over the same one alone, at the axis | within 1 mm of it |
|---|---|---|---|---|
| Rig as it is now | 9.7 x | 34.5 x | 0.5 to 3.8 | 0.4 to 13.6 |
| Rig with a quarter turn towards or away from a row of needles | 1.8 x | 1.9 x | 0.9 to 1.3 | 0.8 to 1.4 |
| Rig with a quarter turn across them | 1.1 x | 1.6 x | 0.9 to 1.4 | 0.7 to 2.3 |
| Magazine | 1.1 x | 1.4 x | 1.0 to 1.1 | 0.9 to 1.2 |

On the rig as it is now, this can look like a mixture effect in an experiment that
compares a mixture with its components.

## What would help

* **A quarter turn in the tube**, between the needles and the narrower tube, towards or
  away from one of the rows of needles. An odor that is open alone then gets to 0.67 to
  1.35 within 1 mm of the axis, and usually to 0.88 to 1.11. Turning across the rows does
  much less: 0.34 to 1.58. With a radius of 75 mm, a turn adds 138 mm of tube, and so
  0.13 s to the odor's delay.
* **Five open lines at all times**, with solvent vials for the rest, as in
  [the fallback in design.md](design.md#the-fallback-always-five-lines-open), if the
  needles stick out by at most 1.5 mm: 0.48 to 1.60. If they stick out further, it can
  be as bad as 0.06 to 2.05.
* **More straight tube** helps too, but it takes a lot: 600 mm of it, instead of 106, does
  about as much as the quarter turn.

A static mixer was not simulated. It would add surfaces that odors stick to.

## What is assumed

* **The needles' depth** in the tube is not known: -1.5 (ends inside its hole) to
  4.5 mm. `dock/septum.py` draws 1.5 mm. All are 16 gauge, 5 mm apart, and
  perpendicular to the tube.
* **The rig's lengths are off a photo**, within about 10%: 47 mm from the last needle to
  the narrower tube (4.76 mm bore), and 106 mm to its end. The septum stage keeps this
  tube as it is. The magazine's are those of `params.toml`, from the set nearest to the
  fly; the farthest set is 170 mm further away.
* **The two rows of needles are staggered** by 2.5 mm, in the magazine too.
  `dock/magazine.py` has them exactly face to face there, which mixes about as well: 0.90
  to 1.11 with two facing needles open.
* **The rig's tube is straight, or bowed by 2 mm** over its length, towards a row of
  needles or across it. The quarter turn is one of 75 mm radius, right before the
  narrower tube.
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

With only needle 3 open, cells of 3/4 of the size, around the needles or after them, gave
the same CV to within 8%, and the same concentrations near the axis to within 0.07, at
every depth, on the rig and with a quarter turn. Letting the air settle for longer
changed nothing.

**A single case with several open needles is much less certain**, as their jets are close
to an instability, where little decides which way they go. With needles 1 to 5 open and
1.5 mm deep, CVs on the rig changed by -30% to +70% on finer cells. The bounds over all
cases are a better guide there than any one of them.

In 13 of the 43 cases (and in some more on the finer cells) the flow never becomes quite
steady. For those, the results are means over 0.1 s, and what a fly gets flickers around
them.

## Testing it

Open one odor, and hold a PID at three spots at the end of the tube: on its axis, and
1.5 mm from there towards each row of needles. If odors are well mixed, all three read
the same. In the simulation, the highest reading is this many times the lowest:

| | Range | Usually |
|---|---|---|
| Rig as it is now | 1.3 to 400 | 3.2 |
| Rig with a quarter turn towards or away from a row of needles | 1.05 to 2.0 | 1.3 |
| Magazine | 1.02 to 1.5 | 1.15 |

This is for a PID that draws in the air within 0.5 mm of its needle, 0.1 to 0.2 L/min.
A PID reads the mean of all that it draws in, so use its lowest pump speed: at 0.5 to 0.9
L/min, the rig as it is now would usually give 2.4 instead of 3.2. It is worth trying
needles from both rows, as a bowed tube can make one of them look fine.

Looking into the tube from its end should show how far the needles stick out.

## Running it

```sh
make mixing                                          # all of the above
make mixing ARGS="--open 3 --depth 1.5"              # one case, on the rig as it is now
make mixing ARGS="--open 1,2,3 --place turned"       # three open needles, with a quarter turn
make mixing ARGS="--check"                           # against known results
```

All of it takes about 50 minutes on an RTX 3060, and one case about a minute. It needs
an NVIDIA GPU; without one it also runs, but very slowly. The first run installs
[Warp](https://github.com/NVIDIA/warp) and Matplotlib into `venv`. Sizes, flows and the
list of cases are in `cfd/cases.py`, and `out/mixing/results.csv` has every result.

The flow is found with the lattice Boltzmann method (27 directions, cumulant collision:
[Geier et al. 2015](https://doi.org/10.1016/j.camwa.2015.05.001)) on cells of 0.21 to
0.25 mm, and then the odors in that flow with finite volumes, on cells of 0.1 mm near the
needles. If the flow does not become steady, both are computed together and averaged over
0.1 s. The tube is solved in pieces, each of which starts with what leaves the one before.
