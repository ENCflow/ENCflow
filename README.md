# ENCflow

> English mirror of README.ja.md. The Japanese file is the master copy.

[![CI](https://github.com/ENCflow/ENCflow/actions/workflows/ci.yml/badge.svg)](https://github.com/ENCflow/ENCflow/actions/workflows/ci.yml)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.22042847-blue)](https://doi.org/10.5281/zenodo.22042847)

**Solving surface-water phenomena seamlessly on a single grid** —
from river flooding, storm surge, and tsunami run-up to rainfall–runoff,
groundwater, sediment, water quality, snow, glaciers, and landscape
evolution, all in one Fortran program.

ENCflow aims to:

1. **represent the process chains of the Earth's surface as one
   model,**
2. **be a laboratory where whatever catches your interest can be put
   to a numerical experiment right away, and**
3. **make it easier for researchers and students to take a first step
   into the field next door.**

Replacing each field's specialist models is not the goal.

[日本語 README](README.ja.md) /
[Installation](docs/en/install.md) /
[Tutorial](docs/en/tutorial.md) /
[User's Guide](docs/en/users_guide.md) /
[Examples](examples/README.en.md) /
[Verification and validation](docs/en/validation.md) /
[Comparison with other models](docs/en/comparison.md)

---

## What is ENCflow?

ENCflow is a simulation program that computes many processes related to
overland water flow simultaneously on the same raster grid, built
around the two-dimensional shallow water equations. It uses an original
eight-neighborhood connected collocated grid
([Tada, 2026](https://doi.org/10.3178/hrl.25-00052)), in which flow
along all eight directions, including the diagonals, suppresses the
grid-direction-dependent spurious depressions and flow blockages of
conventional four-neighbor rasters (how it works:
[Eight and four neighbours](docs/en/users_guide/connectivity.md)). The name ENC comes from this grid.

Ordinarily, river flooding, catchment hydrology, sediment transport,
water quality, and snow and ice are computed with separate software
packages, passing results from one to the next. ENCflow handles all of
them in a single program with a single input system. Processes you do
not need are simply left unactivated. Each additional configuration
file you drop in makes the model one step smarter.

What it can compute, how it couples several phenomena in one
computation, how the program is built and what it cannot do are
explained on one page,
[Overview of ENCflow](docs/en/users_guide/overview.md), written for
readers from newcomers to the numerical computation of flow to experts
in each field and those who read the program.

ENCflow is also designed to lower the barrier to running a first
computation outside your own field. When a river engineer wants to try
groundwater, a geomorphologist wants to try floods, or a hydrologist
wants to try sediment or water quality, there is no need to learn an
entirely new modeling system. You keep the same grid and the same input
system, and add the processes you need one at a time.

**All you need is a Fortran compiler.** Zero external libraries. The
same source code runs unchanged on a student's laptop, a lab
workstation, or a supercomputer. On a laptop, OpenMP automatically uses
every core; on large machines, hybrid OpenMP×MPI parallelism scales
across nodes.

## Your first simulation in five minutes

```bash
git clone --filter=blob:none https://github.com/ENCflow/ENCflow.git
cd ENCflow/src && make -j4 install
cd ../test/wave && ./Run.sh
```

This takes the whole project at once, with the examples, the test
cases and their result figures (a download of about 300 MB). On a slow
connection you can instead check out only the program and the
documents (a download of a dozen MB or so) and add examples and test
cases later
([Partial checkout (get.sh)](docs/en/partial_checkout.md)). The documents you take can be read on your
own computer without a network connection
([Reading the documents on your own computer](docs/en/reading.md)).

You can also try it without installing anything: a
[Colab notebook](https://colab.research.google.com/github/ENCflow/ENCflow/blob/main/docs/en/colab_quickstart.ipynb)
runs entirely in the browser. If you are a Windows user new to Unix, or
want to start from what folders and "the place where you are" mean, see
[Using ENCflow on Windows](docs/en/windows.md).

The first example is nothing more than a mound of water collapsing and
spreading over a still surface. The input is [a single text file](tutorials/wave/en/param_step1.txt) a few
dozen lines long. From there, the ENCflow way is to grow the model one
line at a time: add rainfall, switch to real terrain, thread a river
channel, add groundwater ([Tutorial](docs/en/tutorial.md)).

## What it can do

Every item uses the same input, the same grid, and the same way of
running, and any combination can be enabled at once. Chains of
phenomena, from rainfall through snowmelt, runoff and erosion to
inundation, interact within a single run. Read only the lines you care
about.

- **River flooding and inundation**: water spilling from rivers and
  spreading over the land, levee breaches, and the effect of operating
  pumps, sluice gates and dams on the flooding.
- **Storm surge and tsunami run-up**: surge and tsunami running up onto
  land, and compound disasters where they coincide with river floods
  and heavy rain. The fate of timber swept away and of debris from
  destroyed houses, and the probability of where ships and cars that
  are swept away end up, can also be estimated.
- **Coastal waves**: wave heights along the coast, including the
  shadows of breakwaters and islands, wave setup and longshore
  currents, the contest between waves and currents at river mouths,
  and beach erosion and recovery.
- **Earthquake tsunamis**: a tsunami from fault motion, from generation
  through propagation to run-up, together with coseismic uplift and
  subsidence and the flooding of lowland. Also waves where dispersion
  matters, such as a tsunami splitting up as it travels up a river, or
  landslide tsunamis.
- **Rainfall–runoff and catchment hydrology**: where the rain goes
  (interception by the canopy, evapotranspiration, infiltration,
  baseflow from groundwater). Also the runoff response of mountain
  hillslopes and the drawdown of groundwater by well pumping.
- **Seawater intrusion and salt wedges**: seawater intruding into and
  retreating from coastal aquifers, freshwater lenses, wells turning
  saline under pumping, and where the seawater that ran up in a storm
  surge or tsunami ends up.
- **Urban pluvial flooding**: flooding when the sewers overflow, from
  inlet uptake through manhole eruption to outfalls and pump stations.
  Also the water in fractured bedrock, karst, tile drains and qanats.
- **Sediment and slope hazards**: riverbed erosion and deposition,
  hillslope erosion and failure, debris flows, the growth and cutoff of
  meanders, and driftwood. The changed terrain changes the flow in
  turn. Hazard maps and the Soil Water Index are included.
- **Volcanic hazards**: sector collapse, pyroclastic flows and lahars
  with their deposits, natural dams forming and breaking, and
  rain-triggered secondary lahars, up to landslide tsunamis where the
  collapsed mass plunges into a lake or the sea.
- **Lava flows**: lava flowing from vents, stopping and solidifying,
  and the rain, floods and sediment that then flow over the new lava
  field.
- **Water quality and mass transport**: runoff and transport of
  pollutant loads, decay and settling, buildup and washoff, sorbing
  substances such as heavy metals, movement through groundwater, and
  mixing in reservoirs. Also for the sanitation risk of sewage eruption
  and the runoff of radionuclides.
- **Snow accumulation and melt**: snowpack and melt that change with
  elevation, snowmelt floods running over frozen ground, and the runout
  and deposits of snow avalanches.
- **Glaciers**: glacier accumulation, flow and melt with meltwater
  runoff, glacial erosion, and the formation of landforms such as
  cirques.
- **Long-term landscape evolution**: landscapes developing over
  millennia through weathering, uplift and repeated runoff events.

Processes you do not use consume no memory or CPU time and need no
settings file. In its minimal configuration, ENCflow is simply a fast,
well-behaved 2-D flood model.

To look up the feature combination and key settings from a phenomenon,
see the [use-case gallery](docs/en/users_guide/usecases.md); set-ups
that chain several processes are in
[examples: Examples of chained processes](examples/README.en.md#examples-of-chained-processes).
[With an AI agent](docs/en/ai_guide.md) you can start by describing the
phenomenon in your own words and having a model case built.

## What it deliberately does not do

ENCflow intentionally stays within the depth-averaged, constant-density,
two-dimensional world. The following are out of scope by design and
belong to specialized models
([comparison](docs/en/comparison.md)).

- **Wave hindcasting and phase-resolving short waves** — neither the
  growth of waves by wind nor computation that follows the water
  surface wave by wave. The coastal waves above are a phase-averaged
  estimate with one representative period, taking the offshore waves as
  given.
- **Pyroclastic surges, eruption plumes, and atmospheric ash
  transport** — compressible, three-dimensional atmospheric phenomena
  outside the shallow-water approximation. If ash-fall deposits are
  given to the terrain and soil layer in preprocessing, the
  rainfall-triggered secondary lahars can be analyzed.
- **Water temperature** — no energy balance is solved, so water
  temperature is not predicted.
- **The dynamics of density currents and stratification** — the
  momentum equations keep a constant density, and vertical structure is
  not resolved. Apart from a sharp-interface approximation of fresh and
  salt water layers, mixing and entrainment, internal bores and
  breaking, and reservoir thermal stratification cannot be reproduced.
- **Individual sewer pipes and operational control** — tracking
  individual pipes, and network analyses involving control structures
  driven by operating rules, belong to 1-D pipe-network models. Urban
  sewers are treated as an areal continuum, so which manhole erupts
  cannot be identified, and systems dominated by a single trunk main
  are not a good fit.
- **Deep groundwater** — the groundwater is a shallow two-layer system
  for runoff analysis. Regional confined aquifers and borehole-scale
  hydraulics are not represented.

## Why choose ENCflow

- **Absolute portability with zero dependencies** — the only
  dependencies are the language standard and the open standards OpenMP
  and MPI. Even GeoTIFF reading and writing and decompression are
  implemented in-house. You will never be defeated by "it won't build."
- **A single source from laptop to supercomputer** — on a single
  machine, OpenMP threading uses all cores with no configuration. On
  workstations and supercomputers, one line in the make configuration
  switches to hybrid OpenMP×MPI, threads within a node and MPI across
  nodes, scaling to large runs with the same input files.
- **Reproducible results** — with the same executable, input, and
  computing environment, bit-identical answers regardless of the number
  of threads or MPI ranks is the rule of ENCflow's parallelization,
  checked by the regression tests. Restarts match uninterrupted runs
  exactly. This directly serves research reproducibility and
  professional accountability.
- **Progressive refinement by design** — start from minimal "it just
  runs" parameters and refine step by step as data becomes available.
  Every feature is built with this philosophy.
- **A gateway to the field next door** — estimate with a simple model
  whether a process matters, and move on to a specialist model of that
  field only once you know it does. ENCflow is also a common ground
  for that first step.
- **Plenty of examples ready to run** — from floods, storm surges and
  tsunamis to sediment, landform change, volcanoes, and snow and ice,
  there are about 90 explained examples, each of which you can run on
  your own machine by following its steps. Besides the set-up and the
  results, their explanations cover comparisons with hydraulic
  experiments and theory, where they disagree, and their limits, so
  they serve as templates for your own cases
  ([examples](examples/README.en.md); by phenomenon, the
  [use-case gallery](docs/en/users_guide/usecases.md)).
- **Simple text input and output** — matrix text, namelists, and CSV,
  plus GeoTIFF for practical work. Pre- and post-process with GIS,
  Python, Excel, whatever you prefer.
- **High affinity with script automation** — because the parameter
  files are plain text, you can generate cases mechanically with sed or
  Python, run them in batch, and diff or aggregate the text outputs,
  all from shell scripts alone. This suits sensitivity analysis,
  calibration, and bulk scenario runs.
- **Advanced automation with AI agents** — the same property extends
  directly to advanced automation by AI, letting AI agents drive case
  generation, execution, verification, and analysis directly. Much of
  the development and verification of ENCflow itself is carried out in
  collaboration with AI agents, and this project is the demonstration.
- **Full source code available** — inspect it, verify it. The
  computational code is written entirely from scratch and contains no
  third-party code; zero dependencies also means a clean, unambiguous
  copyright provenance. Licensed under Apache-2.0, commercial use
  included.
- **Accountable through sources and verification** —
  the sources of each model, governing equation, and parameter are
  cited wherever possible, and simplifications of our own that rest on
  no literature are labelled as such. Behaviour with an analytical
  solution or a conservation law is checked by self-judging
  verification scripts, separately from the regression against
  reference results. How far the results agree with theory, experiments
  and field observations, and where they do not, is listed by field in
  [Verification and validation](docs/en/validation.md). Keeping the state
  in which a third party can trace "why this result" is a basic policy
  alongside full source disclosure ([docs/en/policy.md](docs/en/policy.md)).
- **Sustainability as a project** — everything from the overall map
  ([docs/architecture.md](docs/architecture.md), in Japanese) to the
  reasoning behind each design decision
  ([docs/developer.md](docs/developer.md), in Japanese) is
  documented, and
  the correctness of changes is verified mechanically by the
  regression tests and CI. Because the development knowledge lives in
  the repository itself, combined with the fully open source code,
  development can be continued by third parties even if the current
  developers do not.

## Why not choose ENCflow

- **No GUI, and no integrated pre- and post-processing software** —
  run conditions are given in text files, and pre- and post-processing
  are done with general tools such as GIS and Python. GUIs and tools
  developed by third parties are welcome.
- **No binary distribution or installer** — you build it yourself
  with a Fortran compiler; it is not a one-click installation. On
  Windows, a Unix environment such as WSL is needed.
- **Limits to refining the models** — designed to estimate several
  processes together in planar 2-D, it cannot match the dedicated
  software of each field in solving a single phenomenon in detail
  ([What it deliberately does not do](#what-it-deliberately-does-not-do),
  [comparison with other models](docs/en/comparison.md)).
- **No track record yet** — the record of applications and
  verification that established software has built up over many years
  is worth its weight in gold, and ENCflow does not have it yet. Only a
  few examples compare with field observations; most fields stop at
  laboratory experiments or theory
  ([Verification and validation](docs/en/validation.md)).
- **Free of charge, with no warranty** — provided under Apache-2.0
  without warranty. The current developers do their best to support
  users, but this can be a fatal problem in public-sector work that
  requires guarantees or continued support.

## Requirements

| | Required | Notes |
|---|---|---|
| Fortran compiler | Yes | Tested with gfortran / Intel ifx / NVIDIA / AMD / NEC. OpenMP enabled by default |
| MPI | Optional | Only for hybrid runs across nodes. OpenMPI, MPICH, etc. |
| Other libraries | None | — |

Linux, macOS, and WSL are the assumed platforms. See the
[installation guide](docs/en/install.md). Windows users new to Unix:
start from [Using ENCflow on Windows](docs/en/windows.md). A Colab
notebook that runs in the browser alone is also available.

## Learning to use it

1. [Installation](docs/en/install.md) — a single `make install`
2. [Tutorial](docs/en/tutorial.md) — from the minimal example to real-terrain catchments and making your own case
3. [Overview of ENCflow](docs/en/users_guide/overview.md) — one page on
   what can be computed, how it is solved and checked, and the limits
4. [User's Guide](docs/en/users_guide.md) — reference for every setting
5. [Glossary](docs/en/glossary.md) — short explanations of the words in
   the documents, with the Japanese terms
6. [examples/](examples/README.en.md) — sample configuration files
7. [test/](test/README.en.md) — verified examples, doubling as regression tests
8. [Using ENCflow with AI agents](docs/en/ai_guide.md) — delegating
   case building, execution, and analysis to an AI in the words of the
   phenomenon
9. [Reading the documents on your own computer](docs/en/reading.md) —
   reading the downloaded documents with their tables, figures,
   equations and footnotes (VS Code settings)

When you want algorithm or implementation details that the
documentation does not cover, the quickest route is to have an AI
agent examine the source code for you. The entire computation lives
in the Fortran under `src/`, and the reasons behind every design
decision are documented in
[docs/developer.md](docs/developer.md) (in Japanese), so a question like "which
equation computes X, and where?" can be answered with the actual
code as evidence.

Developers and the curious should head to
[Program structure](docs/en/users_guide/program_structure.md) for how to
read the source code and add a process,
[docs/en/policy.md](docs/en/policy.md) for the project policy,
[docs/architecture.md](docs/architecture.md) for the developers' map of
the architecture, [docs/developer.md](docs/developer.md) for the index of
the records of design decisions and conventions (the map and the records
are in Japanese), and [docs/en/comparison.md](docs/en/comparison.md) for
the comparison with other models.

## Interoperability (BMI)

ENCflow implements the CSDMS [Basic Model Interface (BMI) 2.0](https://bmi.csdms.io/)
and passes the official conformance test bmi-tester. The whole model
becomes a single BMI component that can be controlled from outside
through the standard initialize / update / get_value / set_value calls.

- **Drive it from Python** — no extra tooling beyond numpy. You can pause
  the run at any interval and pull out fields such as water depth, water
  level, and flow speed, so you can render results live while the model
  runs, or sweep through many scenarios from a script.
- **Combine it with other models** — BMI is a common socket adopted by
  models across hydrology, geomorphology, oceanography, snow and ice,
  and beyond, for plugging models into one another, and a door beyond
  ENCflow's own limits. Physics that ENCflow leaves out, such as deep
  three-dimensional groundwater or the growth of waves by wind, can be
  solved together with the specialist model of that field by exchanging
  state; conversely, a continental-scale hydrology model or a
  forecasting system that assimilates observations can call ENCflow as
  its high-resolution flood component.
- **A whole model, or a small part** — ENCflow is a self-contained model
  with many processes, yet a feature that is not enabled costs no memory
  and no CPU, and needs no parameter file of its own. Minimal
  configurations such as shallow water only, or groundwater only, run
  light, so ENCflow also serves as a small component that another model
  calls to supply a process it lacks. This is in the spirit of what CSDMS
  pursues with BMI: composing models from interchangeable parts.
- **The core is untouched** — BMI lives in the optional `bmi/` adapter;
  the regular builds remain dependency-free as before.

See [bmi/README.en.md](bmi/README.en.md) for usage, exposed variables,
and how to reproduce the conformance check, and
[docs/bmi_plan.md](docs/bmi_plan.md), in Japanese, for the design
history and roadmap.

## Who it is for

- **Students and educators** — runs with nothing but a compiler, takes
  a single text file as input, and produces results that plot
  immediately. Suited to hydraulics and hydrology coursework.
- **Researchers** — process interactions such as slope failure leading
  to debris flow, channel blockage and inundation, or weathering
  leading to soil and erosion, in a single model. With all the source
  open, you can add your own equations or processes with the help of AI
  and test them in combination with the existing ones.
- **Practitioners** — inundation analysis, structure operation,
  sediment hazards, and water quality in one input system, with no
  tool-switching between projects, and a direct path to large runs on
  supercomputers.

## License

[Apache License 2.0](LICENSE). Commercial use, modification, and
redistribution are permitted, retaining the copyright notice and
[NOTICE](NOTICE); see LICENSE for details.
In research, please cite both **the ENCflow software version you
used** (every release is archived on
[Zenodo](https://doi.org/10.5281/zenodo.22042847) with a DOI, so you
can cite the exact version) and **the article on the underlying ENC
grid and numerical scheme** ([Tada, 2026](https://doi.org/10.3178/hrl.25-00052),
Hydrological Research Letters). See [CITATION.cff](CITATION.cff) for
the formats. That article covers the base scheme; a model description
paper of ENCflow as a whole (the individual process models and their
coupling) has not been published yet. For what the results have been
compared with and how far they agree, see
[Verification and validation](docs/en/validation.md); for the individual
checks, the [list of verification cases](test/README.en.md); and for the
limits of applicability, the [users guide](docs/en/users_guide.md).
For the use of the ENCflow name and official logos, see the
[ENCflow Name and Trademark Policy](TRADEMARKS.md).

## Development

- Hydraulic Engineering Laboratory, Department of Civil and
  Environmental Engineering, National Defense Academy of Japan
- Hydro-Environmental System Laboratory, Department of Civil
  Engineering, Tohoku University

Questions and consultations are welcome at
[Discussions](https://github.com/ENCflow/ENCflow/discussions);
clear bug reports and feature requests go to
[Issues](https://github.com/ENCflow/ENCflow/issues).
See [CONTRIBUTING](CONTRIBUTING.en.md) for how to write them and the
current policy on code pull requests; when in doubt, Discussions is fine.
For citation in research, see [CITATION.cff](CITATION.cff).
