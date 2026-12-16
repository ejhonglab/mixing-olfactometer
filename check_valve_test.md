# Testing whether a check valve can replace a filter

[swapping.md](swapping.md) asks whether a check valve right before each vial
could do the filter's job: keep odor out of the tubing and valves. This is how
to find out. Nothing here has been tried, and the numbers are starting points.

The test answers three questions, in this order:

1. Does the valve disturb the flow? It must open at a low pressure, and at
   nearly the same one for every valve.
2. Does it keep odor from going back up, with nothing but diffusion pushing?
   This is the one that decides, and the one a data sheet does not answer.
3. Does it survive the odors?

## Why it matters

* With five sets loaded before the first recording, the last set waits 2 to 3
  hours with its filters joined to its vials. Now it is an hour at most.
* If a valve can replace the filter, there is no filter to saturate, lean or
  connect, and the cassettes get shorter and less deep. The vial tops, the
  filter bar and the cassettes would be redrawn around it.
* If it only slows diffusion, it could still go between filter and vial, so
  that sets can be loaded early.

## What is needed

| What | Notes |
|---|---|
| Check valves, 6 of each kind | The two in the [README](README.md#for-the-selectors-and-the-magazine). Six, to see how much they differ, and to fill one cassette later |
| A PID (photoionization detector) | The same one as for onset timing. Without one, see "Without a PID" |
| A strong odor the PID reads well | At the highest concentration the lab uses, or neat as the worst case. Ideally a second one that sticks to tubing |
| 8 vials with caps | 2 per kind of valve, 2 with a filter as now, 2 with an open inlet |
| Silicone tube, 1/16 in ID | The selector's tube. About 2 m, cut into 100 mm pieces, each used once |
| Pinch clamps or plugs | To shut the far end of each piece |
| One odor line of a rig | With its orifice, for the flow and pulse checks, and as clean air at 200 mL/min |
| A water column or a syringe, and a beaker | For the leak check |

How a valve goes on a vial is for the lab to decide: the caps are made there.
It needs a cap with an inlet tube or needle in place of the glued filter, and
the valve on it, **as close to the cap as it goes**, pointing into the vial.
The valves have 1/16 in barbs, which fit the selector's tube.

## 1. Flow

**Leak backwards, first, since it takes minutes.** Join the vial side of a
valve to a syringe or a water column, and hold its air side under water. Push
gently, about 1 kPa (10 cm of water), and count bubbles for a minute. Do it in
the position the valve will have on a vial: some close by the weight of a disk.

* No bubbles: go on.
* A steady stream: it will probably not stop diffusion either. Test it anyway
  if it is the only kind there is, since no flow pushes backwards in use.

The Air Logic valve has no rubber seat, and its data sheet allows a leak of up
to about 49 mL/min at 1 psi, so expect bubbles from it.

**Pressure to open, and how much valves differ.** Put each of the six on the
same odor line, after the orifice, with nothing after the valve. Measure the
flow through it, and through the same line with no valve. Flow goes with the
square root of the pressure across the orifice, which drops 56 kPa, so:

| A valve drops this much more than another | Its line flows less by |
|---|---|
| 0.5 kPa | 0.4% |
| 1 kPa | 0.9% |
| 3 kPa | 2.7% |

Lines should be within 5% in all, and the orifices take most of that. **Pass:
the six differ by under 1 kPa**, or under 1% in flow. `olf-line-pressures`
measures the same thing as a pressure, with the regulator's outlet capped.

**Pulses.** With a valve on a vial of odor, and the PID where the animal
would be, give 1 s pulses. Compare with the same vial through a filter:

* onset and rise time,
* the tail after the pulse, since a valve that shuts slowly or flutters shows
  there,
* the first pulse after the line was shut for 3 hours, against the tenth: a
  valve that sticks shows there.

## 2. Diffusion back up

Each vial gets something on its inlet, and above that a 100 mm piece of the
silicone tube, shut at its far end. That is what the selector does to a set
that is not selected. The tube is the trap: silicone takes up odor readily, so
what gets past ends up in it.

| On the inlet | What it shows |
|---|---|
| Check valve, kind 1 | |
| Check valve, kind 2 | |
| Filter, as now | What is accepted now |
| Nothing: the tube goes straight on the inlet | What a filter is exposed to. Also shows that the PID can see the odor at all |
| A tube that was never on a vial, handled the same way | Blank. Silicone and fingers give a signal of their own |

Leave them standing as in a cassette, with the outlets open as they are on the
carrier tube, for:

| How long | Why |
|---|---|
| 1 hour | The longest a filter is joined to its vial now |
| 3 hours | The longest with five sets loaded early |
| 24 hours | To find a slow leak, and for a magazine that stays loaded |

Two vials of each kind, and a fresh piece of tube for every run.

**To read a trap:** take the tube off, push one end onto a line of clean air,
at the same flow every time, and hold the other at the PID's inlet. Record for
two minutes. Take the peak and the area under it, less those of a blank read
just before. Read the blanks and the filter ones first, and the open ones
last, so that the PID's own inlet stays clean for the small signals.

**What the result means:**

| Result | Then |
|---|---|
| Valve at 3 h and 24 h cannot be told from the blank, like the filter | It can replace the filter, as far as a PID can tell. Confirm as below |
| Valve at 3 h is at or below "nothing" at 1 h | It cannot replace the filter, but under a filter it makes loading five sets early no worse than now. swapping.md estimates that this takes a cut to about a third |
| Valve at 3 h is above "nothing" at 1 h | It does not help. Keep the filters, and load sets late, or accept the 3 hours |
| "Nothing" cannot be told from the blank | The test does not work with this odor or PID. Use a stronger odor, a longer tube or more time |

**To confirm, before redrawing anything:** a PID sees less than an animal
does. Run a valve on a strong odor for a day. Then put a clean, empty vial
with a fresh valve on the same supply tube, and give pulses to the PID at its
most sensitive, and then to an animal, against a line that never saw the odor.
This is what a recording would get the day after.

### Without a PID

The leak check and the flow check still work. For diffusion, the last step
above with an animal is then the only sensitive measure the lab has, and it
only says yes or no. A nose on the trap tube finds a valve that fails badly,
not one that passes.

## 3. The odors and the valve

A valve here touches odor, unlike anything else before the vial. So it stays
with its vial, as a filter does, or is cleaned.

* **Polysulfone** (the Air Logic body) is known to craze and crack in ketones,
  esters and aromatic solvents. Vapor over a dilution is much milder than the
  liquid, but look at the valves after the 24 hour run, and leave one on the
  harshest odor the lab uses for a week.
* **The seal** of the Smart Products valve is rubber, which seals better at
  no pressure, but takes up odor and can swell. Viton swells in ketones and
  esters. Ask them which seals they offer, with the lab's list of odors:
  perfluoroelastomer (FFKM) resists nearly all of them, and EPDM resists
  ketones and esters but not terpenes or oils.
* After a week, repeat the leak check and the flow check on the same valve.

## What it settles

* **A valve passes all three:** design a vial top with the valve in it, at the
  same height on every vial. The filter bar then joins valves instead of
  hubs, which is easier, and the cassettes can be redrawn shorter.
* **It only slows diffusion:** keep the filters and the filter bar as designed,
  and add the valve between filter and vial.
* **Neither:** keep the filters. swapping.md describes separate tops closed by
  one lid, and a longer, narrower passage as another way to slow diffusion.
