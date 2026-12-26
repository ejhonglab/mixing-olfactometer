"""How evenly odors are mixed into the carrier air when they reach the fly (mixing.md).

The air is laminar everywhere (Re about 440 in the carrier tube, 240 in a needle), so it can
be computed directly, with no model of turbulence.  The tube is cut into cubic cells
(:mod:`cfd.grid`).  In them, the flow is found with the lattice Boltzmann method
(:mod:`cfd.air`), and then how the odors spread in that flow, with finite volumes
(:mod:`cfd.odor`).  A long tube is solved one piece after the other (:mod:`cfd.tube`,
:mod:`cfd.solve`).  :mod:`cfd.cases` has the tubes and the cases of mixing.md, and
:mod:`cfd.checks` compares the simulation with results that are known.

Everything runs on an NVIDIA GPU with Warp, or, much more slowly, on the CPU.
Lengths are in mm, flows in mL/min, speeds in m/s, and diffusivities in cm2/s.
"""
