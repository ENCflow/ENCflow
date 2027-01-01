> English mirror of docs/tutorial.md. The Japanese file is the master copy.

# ENCflow Tutorials

This is a guide for learning how to use ENCflow step by step, with
runnable examples. Each tutorial is self-contained in a directory
under [tutorials/](../../tutorials/en/README.md), and you work through it by
typing the commands yourself while reading the README inside. For
prerequisites, see the [installation guide](install.md) (all the
computation needs is a single Fortran compiler; visualization of the
results uses gnuplot, and the 3D visualization in chichibu uses
ParaView -- see section 2 of the same guide for installing them). If
folders (directories) and "the place where you are" are new to you,
first read sections 2 and 4 of [Using ENCflow on Windows](windows.md)
(useful even if you do not use Windows).

**Contents**

- [Tutorial list](#tutorial-list)
- [Learning path](#learning-path)
- [Roles of the directories](#roles-of-the-directories)
- [What to read next](#what-to-read-next)

## Tutorial list

| # | Case | What you learn |
|---|---|---|
| 1 | [wave -- waves spreading over still water](../../tutorials/wave/en/README.md) | First run and reading the output / structure of the parameter file / time step and accuracy, the adaptive Runge-Kutta method / boundary conditions / the nature of walls on the ENC grid |
| 2 | [chichibu -- rain falling on a real-terrain catchment](../../tutorials/chichibu/en/README.md) | Real terrain data (DEM, masks) and depression removal / GeoTIFF input and output / channel mask and roughness / recording (probes, transects) / rainfall interception, subsurface infiltration and the water balance / boundary conditions at the catchment outlet / 3D visualization (animation) with ParaView |
| 3 | [new_case -- making your own case](../../tutorials/new_case/en/README.md) | Making your own place (work/) / copying a similar case and running it as it is / changing one setting and comparing with the previous results / the settings to replace when you replace the terrain / checking with a map and by hand / what to prepare when you compute real land / reading the errors |
| 4 | [bmi -- driving ENCflow from Python](../../tutorials/bmi/en/README.md) | Introduction to BMI (CSDMS Basic Model Interface). Setting up Python (uv and others) / start and finish / advancing time / reading the state and array orientation / plotting with Matplotlib and live display / supplying rain from outside (set) / overriding the roughness coefficient |

**We ask everyone to try 1 and 2.** **When you are ready to start your own
computation, go on to 3 (new_case).** Starting from a copy of a tutorial,
you practise the procedure up to changing the settings, replacing the
terrain and checking the results. **4 (bmi) is unnecessary for most
people**: read it only if you want to couple ENCflow with other models or
programs, or to read and write state variables and parameters from outside
while the computation is running (it uses Python, but it starts from setting
up the environment so that you can try it without being a Python user; the
computation itself is the same Fortran ENCflow as in 1 and 2). Further tutorials (channel
refinement, long runs and restart, etc.) will be added over time. Beyond these, the configuration sample
collection in [examples/](../../examples/README.en.md) and the verified examples
in [test/](../../test/README.en.md) are useful references. After chichibu, you can go on to the example
[examples/chichibu_flood](../../examples/chichibu_flood/en/README.md), which changes the way the terrain is given,
the rainfall losses, the grid resolution and the computational method on the same catchment and reads the
differences in the results.

## Learning path

Not everyone needs to understand every field. Only the following three
are required; they teach the principles (enabling features with
fn_\*, writing the parameter file, running and reading the output).

1. [tutorials/wave](../../tutorials/wave/en/README.md) Steps 1–3 — first run, the parameter file, time step, boundary conditions
2. [tutorials/chichibu](../../tutorials/chichibu/en/README.md) — real terrain data, rainfall, recording, water balance
3. [User's guide Part I](users_guide.md) — skeleton, the fn_\* principle, reading a parameter file

If you first want to see what ENCflow can compute and how it couples several
phenomena, read [Overview of ENCflow](users_guide/overview.md) (a primer,
written so that newcomers to the numerical computation of flow can follow it).
If the Courant number (the `Cn_max` column) and the choice of the time step
`dt` in Step 1 of wave puzzle you, read
[Courant number and how to choose the time step](users_guide/courant.md)
(a primer for newcomers to the numerical computation of flow).
If words that appear in the tutorials and examples, such as "dynamic
wave", "diffusion wave", "kinematic wave" and "advection term", puzzle
you, read
[The shallow water equations and the dynamic, diffusion and kinematic waves](users_guide/shallow_water.md)
(also a primer: the meaning of each term of the equations and why ENCflow
uses the dynamic wave by default).
If words such as "8-neighbour", "4-neighbour", "8-connected" and
"4-connected" puzzle you, read [Eight and four neighbours](users_guide/connectivity.md)
(also a primer: what it means that the ENC grid exchanges water with cells
that touch at a corner as well, and the spurious depressions that many other
models make in valleys oblique to the grid).
If words that appear in the examples with rain, such as "runoff",
"infiltration", "saturated area", "storage function method" and "equivalent
roughness", puzzle you, read
[How rain becomes runoff, and how models represent it](users_guide/runoff_guide.md)
(also a primer: the paths by which rain becomes river water, and how to
choose a model).
If words that appear in the water-quality examples, such as "advection",
"diffusion", "dispersion" and "numerical diffusion", puzzle you, read
[The advection-dispersion equation: advection, diffusion and dispersion](users_guide/advection_dispersion.md)
(also a primer: how a substance that entered a river or a lake spreads, and
how the computation handles it).
If words that appear in the examples on sediment and landform change, such as
"bed load", "suspended load", "debris flow" and "longshore drift", puzzle you,
or if you do not know which feature to use, read
[A guide map to sediment and landform change](users_guide/geomorph_guide.md)
(also a primer: the phenomena from the mountains to the sea and how to choose
the features; it leads on to five primers, one per family of phenomena).
Any other word can be looked up in the [glossary](glossary.md), which lists, field
by field, a short explanation and a link to the page with the details.

To assemble your own case, follow the procedure of
[tutorials/new_case](../../tutorials/new_case/en/README.md) and begin by copying
a similar case. For how to write the settings, the "just try it (minimal input)" sections
of [Geographic information](users_guide/geoinfo.md),
[Initial conditions](users_guide/initial.md),
[Boundary conditions](users_guide/boundary.md) and
[Rainfall and meteorology](users_guide/forcing.md) are where to start.

Beyond that, read **only the chapters of the fields you are interested
in**. The chapter pages give priority to "getting a run going casually":
read them in the order "overview → just try it → recommended values by
pattern → the sections you need". If you want more, go on to the
**explanation pages** that hang under each chapter (theory, equations,
the basis of the defaults, detailed settings).

| Field (chapter page) | Explanation pages |
|---|---|
| [Time management](users_guide/time.md) | [Courant number and how to choose the time step](users_guide/courant.md) (primer), [Time-step design policy](users_guide/timestep_policy.md) |
| [Nesting](users_guide/nest.md) | [Nesting explained](users_guide/nest_models.md) |
| [Parallel execution](users_guide/parallel.md) | [Ranks, threads and core binding](users_guide/parallel_run.md) |
| [Shallow water computation](users_guide/swflow.md) | [The shallow water equations and the dynamic, diffusion and kinematic waves](users_guide/shallow_water.md) (primer), [Eight and four neighbours](users_guide/connectivity.md) (primer), [ENC grid and time integration](users_guide/encgrid.md), [Choosing the diagonal share d](users_guide/diagratio.md), [Passage-width adjustment](users_guide/passage_width.md), [Steep-slope gravity correction](users_guide/steep_slope.md), [Overflow and free overfall](users_guide/overflow.md), [Advection](users_guide/advection.md), [One-cell-wide channels and the upwind donors of the advection term](users_guide/advection_donor.md), [The cap on the edge depth toward higher ground](users_guide/dry_head_cap.md), [The lag of a flood front advancing over dry ground](users_guide/front_lag.md), [Numerical diffusion by diagonal-edge fluxes](users_guide/diagonal_diffusion.md), [Non-hydrostatic correction](users_guide/nonhydrostatic.md), [Diffusion](users_guide/diffusion.md) |
| [Geographic information](users_guide/geoinfo.md) | [Choosing the drag of trees and forests](users_guide/vegetation.md) |
| [Coastal wave field](users_guide/wavefield.md) | [Waves and currents on the coast](users_guide/coastal_waves.md) (primer), [Coastal wave field explained](users_guide/wavefield_models.md) |
| [Structures](users_guide/structure.md), [Boundary conditions](users_guide/boundary.md), [Channels](users_guide/channel.md) | [Hydraulic laws of structures and boundaries](users_guide/hydraulics.md) |
| [Channels](users_guide/channel.md) | [Channels explained](users_guide/channel_models.md) |
| [Rainfall-runoff](users_guide/runoff.md) | [How rain becomes runoff, and how models represent it](users_guide/runoff_guide.md) (primer) |
| [Rainfall and meteorology](users_guide/forcing.md) | [Rainfall and meteorology models](users_guide/forcing_models.md) |
| [Groundwater](users_guide/gwflow.md) | [Groundwater models](users_guide/gwflow_models.md) |
| [Fresh and salt water layers](users_guide/salt.md) | [Fresh and salt water models](users_guide/salt_models.md) |
| [Sediment and landform change](users_guide/geomorph.md) | [A guide map to sediment and landform change](users_guide/geomorph_guide.md) (primer), [Sediment carried by rivers and the change of the bed](users_guide/river_sediment.md) (primer), [Bars, meanders and the collapse of banks and levees](users_guide/river_banks.md) (primer), [Slope failures and debris flows](users_guide/debris_flow.md) (primer), [Sediment on coasts and at river mouths](users_guide/coastal_sediment.md) (primer), [Erosion of slopes and landforms over long times](users_guide/landscape.md) (primer), [Sediment transport, hillslope and long-term processes](users_guide/sediment.md), [Debris flow, slope failure and moving bed layer](users_guide/massflow.md), [Applications of sediment and landform change](users_guide/geomorph_applications.md) |
| [Driftwood](users_guide/driftwood.md), [Building destruction and debris](users_guide/bldgdebris.md) | [Driftwood models](users_guide/driftwood_models.md), [Building destruction and debris models](users_guide/bldgdebris_models.md) |
| [Where drifting objects go](users_guide/drifters.md) | [Where drifting objects go, explained](users_guide/drift_prediction.md) |
| [Prescribed bed motion](users_guide/bedmotion.md) | [Prescribed bed motion explained](users_guide/bedmotion_models.md) |
| [Water quality](users_guide/wq.md) | [The advection-dispersion equation: advection, diffusion and dispersion](users_guide/advection_dispersion.md) (primer), [Water-quality models](users_guide/wq_models.md) |

Your reason for using ENCflow may be that you want to **chain several
processes in one run** (rainfall → runoff → sediment → channel; tsunami
→ house destruction → debris; eruption → lava field → secondary
flooding, and so on). Use the [use-case gallery](users_guide/usecases.md) to find the
feature combination for a phenomenon and combine the relevant chapters.
Specialised features such as nesting and the non-hydrostatic correction
can wait until you need them.

[test/](../../test/README.en.md) and [examples/](../../examples/README.en.md) are not teaching
material for beginners, so look at them after the chapters, as needed. The
tests show how each feature is verified (against analytical solutions
and conservation laws); the examples show namelist samples and set-ups
that combine several processes.

## Roles of the directories

The three easily confused directories are used as follows.

- **tutorials/** -- for learning. Hands-on tutorials you work through
  while reading an explanatory document (README).
- **examples/** -- a collection of sample configuration files.
  Model namelist configurations for each feature
  (`examples/List_samples/`) and examples with real data.
- **test/** -- regression tests for development. They come with
  automatic comparison against reference values and carry no
  explanations aimed at learners.

Make your own cases in **work/**, not inside these three, so that your
files do not get mixed with the files that were there from the start
(`work/` is your own place, which git does not track). You practise how to
make them in [tutorial 3](../../tutorials/new_case/en/README.md).

```text
~/ENCflow/
├── tutorials/          for learning
│   ├── wave/           for tutorial 1, move here and work
│   ├── chichibu/       for tutorial 2, move here and work
│   └── new_case/       explains tutorial 3; you work in work/ below
├── examples/           sample configuration files and examples with real data
├── test/               regression tests for development
│   ├── wave/           the same name as tutorials/wave, but another case
│   └── chichibu/       the same name as tutorials/chichibu, but another case
└── work/               where you make your own cases (not there at first; make it with mkdir)
```

Directories with the same name are in two places, so after you move with
`cd`, check the place with `pwd` and the contents with `ls`
([Move around, checking where you are](windows.md#4-move-around-checking-where-you-are)).

## What to read next

- [User's guide](users_guide.md) -- the reference for configuration
  and execution (Part I big picture, Part II cross-cutting features,
  Part III feature reference with explanation pages)
- [Verification and validation](validation.md) -- how far the results
  agree with theory, experiments and field observations, and where they
  do not
- [Comparison with other models](comparison.md) -- where ENCflow
  stands
- [developer.md](../developer.md) (in Japanese) -- design philosophy
  and development conventions (for those joining development)
