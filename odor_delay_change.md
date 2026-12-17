# Handoff: save an estimated odor delay in the generated YAML

A task for the [olfactometer](https://github.com/tom-f-oconnell/olfactometer)
repo, written for whoever does it. What changes in this repo afterwards is at
the end.

The change is in the Python that runs on the computer. The firmware, the
protobuf messages and the timing of the valves do not change: this only adds
metadata for the analysis.

Line numbers below are those of commit `aaf02d1` (2026-12-17) of that repo.

## Why

Odor reaches the fly some time after its valve opens: the air has to push the
odor through the vial's outlet tube, and then along the carrier tube. In the
[magazine](README.md#the-magazine) of this repo that is about 0.4 to 0.55 s,
and it is not the same for every recording. The five sets of cassettes put
their needles into the carrier tube at five places, 36 mm apart, so the set
furthest from the fly is 137 ms later than the nearest. It also changes with
the flows, and with how long the tube to the fly is on each rig.

The analysis reads the YAML that `olf` writes for each recording (for the
timing, the odors and the pins). The estimate should be in that file, so the
analysis can shift onsets by it without knowing anything about the rig.

## What writes YAML today

Only `olf`, and only when its config has a `generator:` line.
`check_need_to_preprocess_config` (`olf.py`, line 218) merges the hardware
config into the generator's input (line 334), calls the generator (line 371),
adds the flow setpoints (line 377), and writes the result with
`config_io.write_timestamped_config` (line 418). The result is one dict, or a
list of dicts when the odors do not fit on the valves at once.

Every generator goes through that one function: `basic`,
`pair_concentration_grid`, and a generator given as a path to a `.py` file. So
one step there covers them all, and no generator has to change.

The other commands (`olf-test-valves`, `olf-one-valve`, `olf-flush`,
`olf-line-pressures`, `olf-match-orifices`) build a dict and run it without
writing YAML. They need nothing. If one of them saves its config one day, it
should call the same function.

`olf-retry`, and `olf` given a YAML that was already generated, run that file
as it is. The estimate saved in it stays.

## The estimate

```
delay = fixed + odor line volume / odor flow + carrier volume / total flow
```

| Part | What it is |
|---|---|
| fixed | From the valve's command to flow in the odor line: the valve opening, and the tubing before the vial coming up to pressure |
| odor line volume | Inside of the tube from the vial to where it joins the carrier stream. Passed at the flow through one open odor line |
| carrier volume | Inside of the carrier tube from where the odor joins it to the animal. Passed at the total flow, since downstream of the open line the carrier carries everything. With sets, there is one volume per set |

Volumes in mL and flows in mL/min, so each term is `volume / flow * 60` in
seconds.

It is a plug-flow estimate: the mean time the air takes. The flow in both
tubes is laminar (Reynolds numbers of about 440 and 220 here), so the air in
the middle of a tube moves at up to twice the mean. The first odor can arrive
after as little as half the carrier time, and the rise is spread over a
similar time. So save the parts as well as the sum, and name the method in
the output, so the analysis can weigh the parts differently once someone has
measured the real onset with a PID.

## The hardware config

A new optional section. All of it describes the rig, so it belongs with the
pins.

```yaml
odor_delay:
  # s from the valve's command to flow in the odor line
  fixed_s: 0.02
  # mL from a vial to the carrier stream
  odor_line_volume_ml: 0.451
  # mL of carrier stream from where the odor joins it to the animal.
  # Either one value...
  #carrier_volume_ml: 8.47
  # ...or one per set of cassettes, where sets join the carrier at
  # different places
  carrier_volume_ml_by_cassette_set: {1: 13.03, 2: 9.61, 3: 11.89, 4: 8.47, 5: 10.75}
  # mL/min through one open odor line, where orifices fix it whatever the
  # flow controllers are set to. Leave out if the odor flow controller's
  # setpoint is the flow through the open line
  odor_line_flow_ml_per_min: 200
  # mL/min at the animal, used only if the experiment's config has no
  # total_flow_ml_per_min (flows set by hand)
  total_flow_ml_per_min: 2000
```

The numbers are those of the magazine as drawn now (commit `2453894` of this
repo): every outlet tube is 340 mm of 1.3 mm bore, the carrier tube has a
6.35 mm bore and is 257 to 401 mm long from a set's needles to its end, and
10 mm of open air to the fly are counted as if they were tube. `fixed_s` is a
placeholder: this repo's report gives 3 to 25 ms for the pressure to build,
and the valve's own opening time comes on top. Expect all of them to change
once a rig is built.

Rules:

* Exactly one of `carrier_volume_ml` and `carrier_volume_ml_by_cassette_set`.
* `fixed_s` defaults to 0. The two volumes are required.
* All numbers are 0 or more, and flows are more than 0. The keys of the
  by-set dict are whole numbers from 1 up.
* An unknown key in the section is an error, so that a typo does not
  silently drop a term.
* Add `odor_delay` to `common.hardware_specific_keys`
  (`generators/common.py`, line 104), so an experiment's config cannot
  define it too. Validate the section in `validate_hardware_dict` (line 326).
* A hardware config without the section works as now, and nothing is added
  to the output.

## Which flows

* **Odor line flow:** `odor_delay.odor_line_flow_ml_per_min` if the hardware
  config has it. Otherwise the experiment's `odor_flow_ml_per_min`
  (`flow.odor_flow_key`, `flow.py` line 612).

  The first has to win. With orifices and a back-pressure regulator, as in
  this repo, each open line gets what its orifice passes (200 mL/min), and
  the flow controllers' setpoints only add up to the total.
* **Total flow:** the experiment's `total_flow_ml_per_min`
  (`flow.total_flow_key`) if it has one, otherwise
  `odor_delay.total_flow_ml_per_min`.
* If either flow cannot be found, print one warning that says which key is
  missing, and save no estimate. Do not stop the run for it.

The generators write the same setpoints for every trial, so there is one
estimate per generated file.

## Which set

Where the hardware config has `carrier_volume_ml_by_cassette_set`, `olf` has
to be told which set is open. It cannot find out itself for now: the
selectors have their own controller, `control/run_sets.py` of this repo holds
that controller's port open while `olf` runs, and opening that port again
would reset it.

Two ways to say it, which must agree if both are given:

* `--cassette-set N` on the command line of `olf`. This is what
  `run_sets.py` will pass, since it has just had the selectors confirm the
  set.
* `cassette_set: N` at the top level of the experiment's config, for someone
  running `olf` by hand.

To get it there: add the option in `main_cli` (`cli_entry_points.py`, line
20), and give `main` (`olf.py`, line 1094) and `config_iter` (line 981) a
`cassette_set=None` argument, passed on to `check_need_to_preprocess_config`.
It must be a named argument of `main`, as `hardware_config` is: everything
else in `kwargs` goes to `run`, which would not know it.

Cases:

| Hardware config has | Set given | Result |
|---|---|---|
| one `carrier_volume_ml` | no | The estimate |
| one `carrier_volume_ml` | yes | Error: this rig has no sets |
| volumes by set | yes, and it is one of the keys | The estimate for that set |
| volumes by set | yes, but not one of the keys | Error, naming the sets there are |
| volumes by set | no | A warning, and the estimate for every set (see below). The run goes on |
| no `odor_delay` | yes | Error: the set would be ignored |

A generator that returns a list of configs gets the same set for each.

Also check the set when `olf` runs a YAML that was generated earlier. If
`--cassette-set` is given and the file has `odor_delay.cassette_set`, and
they differ, stop before anything runs: the file was made for another set.
`run` loads the dict at line 465, and `validation.validate_config_dict`
(`validation.py`, line 310) is a natural place. This needs `cassette_set` to
reach `run` after all, or the check to happen in `config_iter`.

## The output

A top-level `odor_delay` dict in each generated config. `config_io.load_dict`
(line 123) already ignores keys the firmware's message does not have, so
loading and running such a file needs no change.

With the hardware section above, `--cassette-set 4`, and an experiment config
with `total_flow_ml_per_min: 2000`:

```yaml
odor_delay:
  total_s: 0.409
  cassette_set: 4
  fixed_s: 0.02
  odor_line_s: 0.135
  carrier_s: 0.254
  odor_line_flow_ml_per_min: 200
  total_flow_ml_per_min: 2000
  method: plug flow
```

* `total_s` is what the analysis reads: seconds from the start of a pulse to
  odor at the animal.
* `cassette_set` is only there on rigs with sets.
* The flows are the ones used, wherever they came from.
* Round the times to the millisecond.

Without a set, on a rig that has them, leave out `total_s`, `carrier_s` and
`cassette_set`, and save both by set instead, so that the analysis can still
use the file if it knows the set some other way:

```yaml
odor_delay:
  total_s_by_cassette_set: {1: 0.546, 2: 0.444, 3: 0.512, 4: 0.409, 5: 0.478}
  carrier_s_by_cassette_set: {1: 0.391, 2: 0.288, 3: 0.357, 4: 0.254, 5: 0.323}
  fixed_s: 0.02
  odor_line_s: 0.135
  odor_line_flow_ml_per_min: 200
  total_flow_ml_per_min: 2000
  method: plug flow
```

## Where the code goes

One function, called in `check_need_to_preprocess_config` after the flow
setpoints are added (the `try` block that ends at line 385) and before anything is saved or
returned. It takes what `flow.generate_flow_setpoint_sequence` (`flow.py`,
line 614) takes, and the set, and handles a dict or a list of dicts the same
way that function does at its end:

```python
generated_config = delay.add_odor_delay(generator_yaml_dict, hardware_yaml_dict,
    generated_config, cassette_set=cassette_set
)
```

Put it in a module of its own (`olfactometer/delay.py`), with the arithmetic
in a function that needs no config dicts, so the analysis can import it to
recompute with other numbers. The key names should be constants there, as
`flow.py` and `pressure.py` do for theirs.

It runs before the `save_generator_output: False` branch (line 389), so a
config that is not saved gets the estimate too.

## What it does not cover

Say these in the README, where the new section is described:

* **CO2 from `co2_pin`** has its own valve and tube. The estimate is for the
  odor lines.
* **Several valves open on one manifold without orifices.** They share the
  odor flow, so each line is slower than estimated. Mixes of one line per
  manifold (`air_mix`) are fine: each line gets its own controller's flow.
* **Hand-written configs** have no generator, so nothing is added.
* **The pulse's end.** Odor stops arriving one delay after the valve shuts
  only roughly: the line keeps flowing while its pressure falls.

## Tests

In the style of `tests/test_flow.py`: plain functions and dicts, no hardware.

1. The arithmetic, against the two examples above, to within a millisecond
   (one of the values falls on a half).
2. Each source of each flow, and the warning when one is missing.
3. Each row of the table of cases.
4. Each validation rule of the hardware section.
5. `cassette_set` in the config and on the command line: agreeing,
   disagreeing, and one alone.
6. A generator that returns a list: every config has the estimate.
7. A hardware config without the section: the generated config is what it
   was before, key for key.
8. A generated config goes through `config_io.write_yaml` and
   `config_io.load` unchanged, and `run(..., try_parse=True)` accepts it.
9. A generated YAML made for set 3 is refused with `--cassette-set 4`.

## In this repo

Done already, so the names above are relied on here. If one has to change,
change it here too:

* `control/run_sets.py` puts `--cassette-set N` in each `olf` command it
  builds (not in `olf-flush`). `--no-cassette-set` leaves it out, for an
  `olf` that does not take it yet.
* The report (`out/report.md`, "Odor delay") prints the `odor_delay` section
  for the hardware config, worked out from the drawing by
  `dock.report.odor_delay`. Its `fixed_s` is only the time for the pressure to
  build, 0.008 s, not the 0.02 of the examples above.
* `README.md` and `control/README.md` say that the delay is saved with each
  recording.

Left to do: delete this note once the change is in.
