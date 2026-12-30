# bmi/ — CSDMS Basic Model Interface (BMI 2.0) adapter

[日本語 README](README.md)

This is the **standard interface for operating ENCflow from Python or
from other models**. The whole of ENCflow becomes a single BMI
component: through the common calls initialize / update / get_value /
set_value you can pause the run at any point, pull out the model state,
and feed forcings in from outside. A multi-level nesting run (fn_nest) is
also one component, with the grids told apart by BMI grid ids. It passes
the official CSDMS conformance test (bmi-tester), for a single grid and
for a nested system alike.

BMI is an optional feature. The regular builds (encflow / encflow_mpi)
do not depend on this directory and keep working with no external
libraries, as always. Using BMI adds only numpy on the Python side
(the BMI specification file is bundled here; no CMake or other tooling
is needed).

## Quick start (from Python)

If you are new to this, start with the
[BMI tutorial](../tutorials/bmi/en/README.md) (tutorials/bmi), which goes in
seven steps from setting up Python to set_value. This page is its reference.

```sh
cd bmi && make        # builds libencflow_bmi.so (and ../src on first run)
```

```python
import sys; sys.path.insert(0, "path/to/ENCflow/bmi/python")
from encflow import ENCflow, VAR_DEPTH

with ENCflow("param.txt") as model:          # any normal case works as-is
    interval = max(round(600.0 / model.time_step), 1) * model.time_step
    # Round about 10 minutes to a positive integer multiple of model dt.
    while model.time < model.end_time:
        target = min(model.time + interval, model.end_time)
        model.update_until(target)
        h = model.get2d(VAR_DEPTH)               # water depth, (ny, nx) numpy array
        print(model.time, h.max())
```

Parameter files, input data, and result output are exactly the same as
in a standalone run (BMI only adds a control handle — the dt_file
outputs and Log.txt are still written as usual).

A [sample](python/live_view.py) that renders the evolving depth map and
depth time series while the model runs (plotting also requires Matplotlib):

```sh
cd test/chichibu
python3 ../../bmi/python/live_view.py param.txt --probe 479 36
python3 ../../bmi/python/live_view.py param.txt --save frames   # PNG frames (headless)
```

The display interval is `--interval` in seconds. If omitted, the sample
uses `dt_file` or `dt_file_c` read from the parameter file, falling back
to `20 * dt` if neither can be read. It rounds the interval to a positive
integer multiple of `dt`. A target passed to `update_until` must be an
integer number of `dt` steps from the current time and must not exceed
the end time.

### Python alternates computation and visualization

![Control flow between Python and ENCflow through BMI](../docs/figs/bmi_control_en.svg)

**Figure 1 — Control flow for computation and live visualization.** Python
initializes the model and draws the initial state, then retrieves depth
and refreshes the display after `update_until(target)` returns. Here `z`
stands for elevation (`VAR_ELEVATION`) and `h` for depth (`VAR_DEPTH`).
`dt` is the model step, `--interval` the display interval, and `dt_file`
the regular result-file output interval.
[SVG](../docs/figs/bmi_control_en.svg).

This is the synchronous call sequence in [live_view.py](python/live_view.py):
Python waits for computation to finish before drawing. The sample reads
the elevation background once at the start, then updates the depth map
and depth time series at each display time. The time series shows depth
at the cell selected by `--probe i j`, or the domain maximum depth at
that time if no probe is specified (it does not show discharge). To
update the background in a case with changing terrain, add elevation
retrieval and the corresponding plot update inside the driver's loop.

The display reads in-memory arrays through BMI and does not need to
reload result files. Regular file output continues during model steps
under its normal settings. The display interval can match `dt_file`,
but plotting itself is independent of the file-output time window and
file numbering. Inputs for the sample commands above are in
[test/chichibu](../test/chichibu/en/README.md).

### Combining BMI with parameter-file access

Use BMI variables and queries alongside ENCflow-specific run settings
as outlined below. BMI does not categorically prohibit exposing
parameters: ENCflow exposes Manning's coefficient through `get` / `set`.
However, [BMI 2.0's standard functions](https://bmi.csdms.io/en/stable/bmi.spec.html)
include neither a generic API for reading or writing arbitrary items
in a model's namelist nor `set_time_step` / `set_end_time`.

| Purpose | Route | ENCflow example |
| --- | --- | --- |
| Read the initialized model's state or settings | Exposed BMI variables and dedicated queries | `get2d` for depth and roughness, `model.time_step` for the step size, `model.end_time` for the end time |
| Reuse input settings that are not exposed through BMI | Read the parameter file directly | `live_view.py` reads `dt_file` / `dt_file_c` as the starting value for its display interval |
| Change conditions or output directories for the next run | Generate a configuration file before initialization | Set `dt`, `tt`, `dir_result`, etc. and pass the file to `ENCflow("param_run.txt")` |
| Exchange fields during a run | BMI `set` for variables whose acceptance conditions are met | Apply precipitation, depth or roughness on the next step (Figure 2) |

**Reading settings.** The [`read_dt_file` helper in live_view.py](python/live_view.py)
reads entries such as `dt_file = 3600` or `dt_file_c = "10 min"`, converting
them to seconds. This reuses explicitly written input values for the
display settings. It does not parse the complete Fortran namelist or
resolve omitted settings and model defaults. If no value can be read,
the sample uses `20 * dt` as described above. For information with a
BMI query, such as the time step, end time and grid metadata, query the
initialized model.

**Writing settings.** Python can choose experiment conditions, substitute
the desired items in a template containing a complete existing case,
and write a separate parameter file before initialization. For example,
filling in `dt` and `tt` allows repeated runs with different conditions.
An implemented example is [`make_param` in test_set_value.py](python/test_set_value.py).
It reads `param.txt` from [test/wave](../test/wave/en/README.md), changes `dir_result`
for each run and, where needed, adds `fn_precip` and a rainfall namelist.
It then passes the generated file to `ENCflow(...)`.

ENCflow reads these run settings during initialization. Editing `dt`,
`tt`, `dt_file`, etc. in the file after computation starts does not
reload them into the running model. Generating a configuration file
**prepares conditions for the next initialization**; it does not replace
an in-run `set`. Finalizing one model and initializing another is also
distinct from preserving state through save/restart. To carry the state
forward, follow the [save/restart procedure](../docs/en/users_guide/restart.md).

## Exposed variables (get / set)

| CSDMS Standard Name | Quantity | Units | set (external supply) |
| --- | --- | --- | --- |
| `surface_water__depth` | water depth | m | Allowed (**replacement**, not addition; velocities are left unchanged) |
| `land_surface__elevation` | elevation | m | Allowed **only when geomorph, glacier, lavaflow and bedmotion are all disabled**. Water depth is preserved and the water level follows. Sea cells are not touched |
| `atmosphere_water__precipitation_leq-volume_flux` | precipitation rate | m/s | Allowed **only when the case sets no precipitation in its parameters**. Persists as a forcing until the next set |
| `surface_water__elevation` | water level (= elevation + depth) | m | No (get only) |
| `surface_water_flow__speed` | flow speed (magnitude) | m/s | No (get only) |
| `surface_water_flow__unit_width_volume_flow_rate` | unit-width discharge (magnitude) | m²/s | No (get only) |
| `surface_water__x_component_of_velocity` | x (eastward) velocity component | m/s | No (get only) |
| `surface_water__y_component_of_velocity` | y (northward) velocity component | m/s | No (get only) |
| `surface_water__time_max_of_depth` | maximum depth over the run | m | No (get only) |
| `surface_water_flow__time_max_of_speed` | maximum speed over the run | m/s | No (get only) |
| `surface_water_flow__time_max_of_unit_width_volume_flow_rate` | maximum unit-width discharge over the run | m²/s | No (get only) |
| `land_surface_water_flow__manning_n_parameter` | roughness coefficient (Manning's n) | s/m^(1/3) | Allowed (**parameter override**; persists until the next set; whole valid domain, including channel cells set by rn0_rw; ENC grid system only; not saved, so set again after a restart) |

These twelve variables exist in every case and can all be read with get
(the velocity components are cell-centered derived quantities composed
from the internal edge-based fields, in the conventional orientation
x = east, y = north). The first three and the roughness can also be set; a set value is
applied at the start of the next update. The "only when" conditions come from one
principle — **each quantity has a single source** (file forcing and
external supply are never combined) — and a set that violates them
returns an error (BMI_FAILURE). In Python:
`model.set(name, array)` (flattened standard form below, or a 2-D
(ny, nx) array).

### When external inputs take effect

![Application timing and persistence of external BMI inputs](../docs/figs/bmi_exchange_en.svg)

**Figure 2 — When externally prepared values are applied.** Neither `get`
nor `set` advances model time. `set` stages values, which are applied on
that grid's next step before computing its physical processes. A `get`
immediately after `set` returns the field before application. A `get`
after `update` includes the physical evolution during that step, so a
state variable need not equal the supplied value.
[SVG](../docs/figs/bmi_exchange_en.svg).

- **Precipitation rate `pre`** persists as a forcing until the next
  `set`. To stop it, set a zero array. External precipitation cannot
  be combined with parameter-driven precipitation (internal `prtype != 0`).
- **Depth `h`, elevation `z`, subsurface storage `hg` and snow water
  equivalent `swe`** are replaced once in valid land cells. This neither
  adds the supplied values nor holds them fixed at every step. See the
  variable tables for acceptance conditions, including conflicting
  terrain processes and the subsurface vertical model.
- **Manning's coefficient `rn`** overrides the coefficient in all valid
  cells, including channel and sea cells, and persists until the next
  `set`. It is accepted only for the ENC grid system and is not included
  in save files, so supply it again after restarting.

`get` / `get2d` return copies, not references to the model's internal
arrays. Editing a NumPy array alone does not affect the model: `set`
and a subsequent model step are required. When `update_until` advances
several steps, staged state values are still replaced only once, on the
first step. In a nested system, application occurs on the target grid's
next step.

See the [Python wrapper](python/encflow.py), [BMI adapter](bmi_encflow.f90)
and [acceptance/application logic in m_main](../src/m_main.f90).
Verification examples include [test_set_value.py](python/test_set_value.py)
using [test/wave](../test/wave/en/README.md) for precipitation equivalence and
state/roughness settings, [test/bmi_vars](../test/bmi_vars/en/README.md) for
feature-dependent variables, and [test/bmi_nest](../test/bmi_nest/en/README.md)
for multiple grids.

### Overriding roughness (calibration, time-varying roughness)

Roughness is a parameter, not a state, so a set **replaces it and
persists** (developer.md §77). This allows parameter searches without
rewriting files, and lets a driver update roughness from cumulative
discharge, terrain change or seasonal vegetation with a rule of its own
(the model holds no such rule). The field currently in effect is
available with get, so "get → modify → set" is the basic pattern.

```python
from encflow import ENCflow, VAR_MANNING_N, VAR_UNIT_DISCHARGE
with ENCflow("param.txt") as m:
    rn = m.get2d(VAR_MANNING_N)          # input values (rn0 / fn_rn / rn0_rw applied)
    m.set(VAR_MANNING_N, rn * 1.2)       # +20 % everywhere (applied at the first update)
    while m.time < m.end_time:
        m.update()
        if m.time % 3600 < m.time_step:  # hourly update from unit discharge, as an example
            qq = m.get2d(VAR_UNIT_DISCHARGE)
            m.set(VAR_MANNING_N, rn * (1.0 + 0.5 * (qq > 1.0)))
```

### Feature-dependent variables (present only when the feature is enabled)

The following variables are listed **only in cases (grids, in a nested
system) where the process that produces them is enabled**. In other cases
they do not appear in `get_output_var_names`, and get / set / metadata
queries return the same error as for an unknown name (so that "no snow"
and "no snow model" are distinguishable; no zero field is returned, and a
disabled feature costs no memory or time). In Python, `model.has(name)`
tells whether a variable exists.

| CSDMS Standard Name | Quantity | Units | Exists when | set |
| --- | --- | --- | --- | --- |
| `soil_water__leq-depth` | subsurface storage (layer 1, column-equivalent) | m | fn_gwflow (groundwater module enabled) | Allowed (**replacement**) with any vertical model: the bucket, Green-Ampt or none (lateral only). Green-Ampt takes the cumulative infiltration to be this storage itself, so the replaced value sets the infiltration capacity of the next step |
| `snowpack__liquid-equivalent_depth` | snow water equivalent | m | fn_snow | Allowed (**replacement**) |
| `soil__thickness` | soil thickness | m | a feature that uses it (lateral / Green-Ampt groundwater, geomorph) | No (get only) |
| `surface_water_sediment~suspended__volume-per-area` | suspended sediment (volume per unit area) | m | suspended-sediment transport of geomorph | No (get only) |
| `surface_water_solute__mass_concentration` | volume-averaged solute concentration | mg/L | fn_wq | No (get only) |
| `glacier_ice__thickness` | ice thickness | m | fn_glacier | No (get only) |
| `lava__thickness` | lava thickness | m | fn_lavaflow | No (get only) |

Setting the subsurface storage or the snow water equivalent has the same
"data-assimilation-style replacement" semantics as setting the depth
(not addition; applied once to land cells at the start of the next
update; negative values are an error). Being listed as an input (=
existing) and being accepted by set (= the conditions above) are
separate: a rejected set returns an error. The acceptance test is
[test/bmi_vars](../test/bmi_vars/en/README.md).

**Choosing the exchange interval**: get/set copy whole fields, so
exchange at the **time scale of the quantity being exchanged** (minutes
for rainfall), not at every model time step. Exchanging too finely is
merely wasteful; exchanging too coarsely becomes a coupling error.

### Dam (reservoir) quantities and external operation

In a case with dams or lakes (`&list_struct_dam`;
[Structures](../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam)),
you can get the quantities of each dam, and you can set a target release
for the dams declared as externally operated (`f_dam_mode = 6`)
(developer.md §133). This is the entry for deciding the release in the
caller's program instead of with a rule of the model. Rules that remember
an earlier state (such as a limit on how fast the release may rise or
fall), rules that use forecasts, and coupling with other models cannot be
expressed by the built-in operating rules, so they are written on the
caller's side.

The dam quantities sit on the **point grid of the dams**, whose nodes are
the representative points of the dams.

- The grid type is "unstructured" (nodes only, no edges or faces). The
  grid id equals the number of raster grids (1 without nesting).
- The values are 1-D in the order of the dam numbers (size = number of
  dams). Node k is dam number k of `&list_struct_dam`.
- The node coordinates (`get_grid_x` / `get_grid_y`) are the center of the
  first cell of the capture set (for an additional release work,
  `dam_lake`, the first release cell). They are in the same coordinate
  system as the raster grids (measured from the lower-left corner of the
  origin, x east and y north).
- Only the dams of the root grid are exposed. The dams of nested child
  grids are not supported (they are not listed).

| CSDMS Standard Name | Quantity | Units | Exists when | set |
| --- | --- | --- | --- | --- |
| `reservoir_water_surface__elevation` | reservoir level | m | there is a dam or lake | No (get only) |
| `reservoir_water__volume` | storage volume | m³ | same | No (get only) |
| `reservoir_water~incoming__volume_flow_rate` | inflow (what the capture set absorbed) | m³/s | same | No (get only) |
| `reservoir_water~outgoing__volume_flow_rate` | release (the actual release, without the spill) | m³/s | same | No (get only) |
| `reservoir_water~spilled__volume_flow_rate` | spill (forced release above the surcharge) | m³/s | same | No (get only) |
| `reservoir_water~outgoing~target__volume_flow_rate` | target release | m³/s | there is an externally operated dam | Allowed (only the elements of externally operated dams; persists until the next set) |

- The inflow, release and spill are the mean flow rates of the last step
  completed at that moment, the same quantities as Qin, Qout and Qspill in
  the dam CSV (`result/dams/dam000n.csv`). They are 0 right after
  initialize.
- For an additional release work (`dam_lake`), the level and volume are
  those of the referenced lake, and the inflow is 0. For a level-held lake
  (no release cells), the level is the fixed level, the volume 0 and the
  inflow the vanishing volume.

**Target release** (`VAR_RESERVOIR_TARGET`)

- It is in the input list only when at least one dam is externally
  operated. The array you set covers all dams; the elements of dams that
  are not externally operated are ignored (those dams release by their own
  rule). get returns the current target for externally operated dams and
  the rule release of the previous step for the other dams.
- The target is an instruction that persists until the next set, and it
  acts on the release from the step of the next update (treated like the
  precipitation, as a persistent forcing). A get right after a set returns
  the value set. Until the first set, the dam releases `dam_q0` (0 when
  omitted). Because the target persists, a set is needed only when the
  decision changes.
- The actual release is limited to the part of the storage of that step
  (inflow included) above the dead storage. What exceeds the surcharge
  becomes a forced spill (the emergency-release ramp is not applied).
  Check with the release (`VAR_RESERVOIR_OUTFLOW`) whether the target was
  met. A target that is too large never creates water.
- A negative value is an error (BMI_FAILURE; BmiError in Python), and the
  target stays unchanged.
- The target is not saved; saving it is the caller's responsibility. To
  operate across a restart, the caller saves the target and the state of its
  controller (such as the target of the previous step) and sets the target
  again right after the restart (until it is set, the dam releases
  `dam_q0`). Run with `encflow` without BMI, the dam releases the constant
  `dam_q0` (a `note:` is printed at startup).

```python
import numpy as np
from encflow import (ENCflow, VAR_RESERVOIR_VOLUME, VAR_RESERVOIR_INFLOW,
                     VAR_RESERVOIR_OUTFLOW, VAR_RESERVOIR_TARGET)
with ENCflow("param.txt") as m:
    print(m.ndam, m.dam_xy())                    # number of dams and their points (x, y)
    v0 = m.get(VAR_RESERVOIR_VOLUME)             # 1-D in the order of the dam numbers
    while m.time < m.end_time:
        q = m.get(VAR_RESERVOIR_INFLOW) + (m.get(VAR_RESERVOIR_VOLUME) - v0) / 1800.0
        m.set(VAR_RESERVOIR_TARGET, np.clip(q, 0.0, 2.0))   # acts only on externally operated dams
        m.update()
        q_real = m.get(VAR_RESERVOIR_OUTFLOW)    # actual release (below the target at the dead storage)
```

The sample controller [python/dam_control.py](python/dam_control.py) adds
a cap on the release and a limit on its rate of change (it remembers the
target of the previous step) to this, and it can also be used as a command
(`python3 ../../bmi/python/dam_control.py param.txt --csv out.csv`). It is
a sample and does not represent the operating rules of an actual dam. How
the release given from outside was decided is not kept in the outputs of
ENCflow, so keep the program of the rule together with the results. The
acceptance test is [test/bmi_dam](../test/bmi_dam/en/README.md).

### Sample for drifting bodies

[python/drift_bodies.py](python/drift_bodies.py) is a sample that moves
rectangular bodies such as boxes and debris, one by one, in the flow of
ENCflow (developer.md §258). The debris and driftwood features of ENCflow
itself carry objects as an amount per cell and do not treat the position,
orientation and collisions of each object. When these are needed, the
bodies are moved outside the model.

```sh
python3 ../../bmi/python/drift_bodies.py param.txt bodies.csv --fixed fixed.csv --reaction --csv drift.csv
```

| Argument | Meaning |
| --- | --- |
| `param.txt` | An ENCflow case. No setting for the bodies is needed |
| `bodies.csv` | List of the moving bodies. The first line holds the column names `name,x,y,angle,length,width,mass` (name, coordinates of the centre in m, direction of the length in degrees counterclockwise from east, length and width in m, mass in kg). With the extra columns `cd,cm,mu` (drag, inertia and bed friction coefficients) they can differ from body to body |
| `--fixed` | List of rectangles that do not move (buildings, quays, walls), with the columns `x,y,angle,length,width`. With an extra column `open` set to 1, a rectangle stops the bodies but lets the water through, like a pier on piles |
| `--reaction` | Returns the drag on the bodies to the flow, as an increment of the roughness of the cells under them (ENC grid only) |
| `--csv` | Output file (`drift.csv` when omitted): time, name, position, orientation, velocity and spin, velocity and depth of the water under the body, and the share of the weight carried by the bed (the last three are not computed yet at time 0, where they are written as 0, 0 and 1) |
| `--every` | Output interval (s; 0.5 when omitted) |

The coordinates are those of the BMI grid (origin at the lower-left corner
of the domain, or real coordinates with georeferencing). After each step of
ENCflow, the sample gets the depth, velocity and ground level, and solves
the translation and rotation of the bodies from the drag, the slopes of the
water surface and of the ground, the bed friction and the contact between
bodies. The equations, the sources of the coefficients and the
simplifications of its own are written at the top of the script. With
`from drift_bodies import run` the same computation can be called from a
program.

- **Only the rectangles of `--fixed` stop a body.** Masks, steps in the
  ground level and the edge of the grid do not (a body that leaves the grid
  is no longer computed). For something that also stops the water, such as a
  building, give the same shape through the mask or the ground level too.
- **Let the rectangles that also stop the water cover the centres of all the
  dry cells along the wall.** A cell whose centre is outside a rectangle, or
  exactly on its face, counts as shallow bed. When part of a hull lies over
  such a cell, the bed is taken to carry part of the weight even of a ship
  afloat in deep water, and friction may hold the ship at the wall. Move the
  face of the rectangle slightly towards the water (0.1 mm is enough) and
  close the gaps at the corners (see `make_init.py` of
  [examples/drifting_ships](../examples/drifting_ships/en/README.md)).
- **Choose the coefficients for the objects at hand.** The defaults (drag
  1.5, inertia 1.75, bed friction 0.3) are values from research on tsunami
  debris. For ships, use the sample in the next section. What vehicles need,
  such as the buoyancy until the water enters the cabin and the friction of
  the tyres, is not included.
- **The reaction is an approximation.** Only the drag is returned, and the
  volume occupied by the bodies is not counted. For a body that is held
  still against the water (such as a box stopped by a wall), part of the
  force is counted twice, because the surface slope made by the returned
  drag also pushes the body. Because the reaction overwrites the roughness,
  it cannot be combined with features that change the roughness during the
  run.

The comparison with theory is [test/bmi_drift](../test/bmi_drift/en/README.md),
and the comparison with the boxes of a wave-basin experiment is in
[examples/tsunami_debris](../examples/tsunami_debris/en/README.md#moving-the-boxes-one-by-one-bmi).

### Sample for drifting and moored ships

[python/drift_ships.py](python/drift_ships.py) extends the sample above to
ships (developer.md §261). It adds forces that depend on the heading of the
ship and on the depth, mooring lines (stretch, tension, parting), and the
force of the wind. Ships and boxes can be mixed in one run.

```sh
python3 ../../bmi/python/drift_ships.py param.txt ships.csv --fixed pier.csv --lines lines.csv --csv drift.csv --tension tension.csv
```

It can also put many trials, with different starting points and
coefficients, into one run of the flow, and write maps of the share of the
trials in which a ship passes.

```sh
python3 ../../bmi/python/drift_ships.py param.txt ships.csv --fixed pier.csv --wind 15,270 --trials 100 --map drift
```

| Argument | Meaning |
| --- | --- |
| `ships.csv` | List of the ships, with the columns `name,x,y,angle,length,width,mass,draft` (angle is the heading of the bow, draft is in m). A row with `box` in the column `kind` is a box of the sample above. For a ship that feels the wind, give `side,front` (areas above the water, seen from the side and from the front, in m²). The other columns, for changing the coefficients and so on, are at the top of the script |
| `--fixed` | List of rectangles that do not move, with the same columns as in the sample above |
| `--lines` | List of the mooring lines, with the columns `ship,x,y,bx,by,curve,strength` (name of the ship, coordinates of the bollard in m, fairlead as seen from midship in m, type of the line or a CSV of stretch and tension, strength of one line in N). The columns `number` (number of lines), `t0` (initial tension), `release` (time at which the line is cast off) and `z,bz` (heights of the bollard and of the fairlead) can be added, among others |
| `--wind` | Wind speed at a height of 10 m (m/s) and the direction it blows from (degrees; north = 0, east = 90), written like `15,270`. For a wind that changes in time, a CSV with the columns `t,speed,from` (t in seconds) |
| `--trials` | Number of trials. In each trial the values are changed with random numbers within the columns `spread` (radius for the starting point, m), `turn` (range of the heading, ± degrees) and `vary` (relative range of the drag, the added mass, the force of the wind and the bed friction coefficient) of `ships.csv`. The ships are named "name/number of the trial". `--seed` is the seed of the random numbers |
| `--map` | Share maps `<name>_pass.bil` (share of the trials in which a ship passed over the cell) and `<name>_stop.bil` (share of the trials in which a ship lay aground and at rest there at the end; aground = the bed carries more than 0.1 % of its weight), in the format of the output of ENCflow, with `.hdr` files |
| `--csv` | Output of the motion of the ships and boxes (`drift.csv` when omitted), with the same columns as in the sample above |
| `--tension` | Output of the line tensions (`tension.csv` when omitted): time, ship, line, tension of one line (N), and whether it has parted |
| `--reaction`, `--every` | Same as in the sample above. `--reaction` cannot be used with `--trials` |

The forces of the flow on a ship are the drag, split into the longitudinal
part (along the heading) and the lateral part, a moment that turns the ship
broadside to the flow, and the added mass. They follow the formulas in the
design criteria of the U.S. Department of Defense for moorings and for piers
(UFC 4-159-03 and UFC 4-152-01), and depend on the length, width, draft and
displacement of the ship and on the depth. The closer the ratio of draft to
depth is to 1, the larger the lateral force. The tension of a line follows
from its stretch curve. A line loaded beyond its strength parts, and a ship
that has lost its lines drifts with the flow. When the depth becomes smaller
than the draft, the ship touches the bed and is stopped by the friction.
The force of the wind follows from the areas above the water, by the
formulas of the same design criteria.

- **The tensions of the lines are not a conservative estimate.** In a test on
  a model ship moored to a pier, they were 0.5 to 0.9 times the measured ones
  when the flow came obliquely or from the side. To study a mooring, also run
  the case with a larger value in the column `cd` (lateral drag coefficient)
  of `ships.csv`.
- **Compute a moored ship without `--reaction`.** With it, part of the force
  is counted twice. A run without it leaves out the increase of the force by
  a ship that blocks a narrow channel.
- **The force formulas have a range of application.** They are for wide
  water and a flow of 1.5 m/s or less. A tsunami that enters a harbour can be
  faster than this.
- **A single run cannot tell where a drifting ship will end up.** A small
  difference in the initial position or heading changes the destination.
  Compute many trials with `--trials` and look at the shares. The shares
  contain only the scatter due to the values that were changed, not the
  errors of the computed flow or of the force formulas themselves. The
  ideas behind this, and guide values for the ranges and the number of
  trials, are in
  [where drifting objects go, explained](../docs/en/users_guide/drift_prediction.md).
  If only a map of the probability of the destinations is needed, ENCflow
  alone can compute it without Python
  ([Where drifting objects go](../docs/en/users_guide/drifters.md)).
- **Where drifting ships go depends on the size of the grid.** Ships are
  carried by the eddies near breakwaters and shores and by the flow along the
  shore, and both come out too weak on a coarse grid. Comparing water levels
  with measurements does not reveal this. Also run the case with the grid
  halved, and confirm that the destinations do not change
  ([example](../examples/drifting_ships/en/README.md#why-too-few-ships-go-out-to-sea-in-case-1)).
- **In a run with many trials, ships of different trials do not collide.**
  Ships of the same trial do. No trial includes the effect of the ships on
  the flow.
- **Not computed**: rudder and propeller, capsizing, flooding and sinking,
  motion by short waves, currents and waves raised by the wind, the reaction
  of fenders (they are treated as a hard wall), and the weight of the lines.

The comparison with theory and with worked examples of the design criteria
is [test/bmi_drift](../test/bmi_drift/en/README.md). Two examples compare the
sample with model tests: a ship moored to a pier
([examples/moored_ship](../examples/moored_ship/en/README.md)) and a group of
ships in a bay carried away by a tsunami
([examples/drifting_ships](../examples/drifting_ships/en/README.md)).

### Variables and grids of a nested system

A case whose root parameter file has `fn_nest` (docs/users_guide/nest.md)
becomes one component with all its grids. `update` is one step of the
root (the children sub-step inside it) and the time is the root's. Grids
are distinguished by **grid id**: grid 0 is the root and grid k is line
k+1 of the nest list. A variable on a non-root grid carries the qualifier
`~grid<k>` at the end of the object part of its name (within the CSDMS
Standard Names grammar):

| root (grid 0) | grid 2 |
| --- | --- |
| `surface_water__depth` | `surface_water~grid2__depth` |
| `atmosphere_water__precipitation_leq-volume_flux` | `atmosphere_water~grid2__precipitation_leq-volume_flux` |

The input/output variable lists grow with the number of grids (per grid,
the 12 always-present outputs and 4 inputs plus the variables of the
features enabled on that grid). get / set have the same conditions and semantics
on every grid; a set is applied at the start of that grid's next step.
In Python, `var_on_grid(VAR_DEPTH, 2)` builds the name, `model.grids`
lists the grid ids, `model.shape_of(k)` / `spacing_of(k)` /
`origin_of(k)` describe a grid, and `get / get2d / set` infer the grid
from the name. The origin of a child grid is derived from its parent's
origin and alignment when no georeferencing is given, so all grids are
self-described in the root's coordinate system (origin + index × spacing
places a child on its parent).

## Array and grid conventions

- Arrays are flattened 1-D as the BMI specification requires, with
  **element 0 at the south-west corner and rows running south to
  north** (consistent with the grid origin at the lower-left corner and
  positive spacing). They map one-to-one onto Landlab RasterModelGrid
  node arrays with no transformation.
- Python's `get2d()` returns (ny, nx) with row 0 in the south (use
  `origin='lower'` in matplotlib for a map-oriented display).
- Grids are uniform_rectilinear (grid 0 only without nesting, one per
  grid in a nested system), shape in [ny, nx] order. For cases with
  georeferencing (hdr), real coordinates appear in the origin (a nested
  child's origin is derived from its parent). A case with dams adds the
  point grid of the dams (unstructured, nodes only;
  [Dams](#dam-reservoir-quantities-and-external-operation)).
- References (get_value_ptr) and the unstructured-grid queries on the
  raster grids (get_grid_x, edges, faces and so on) are not supported
  (they return BMI_FAILURE / NotImplementedError, as the BMI specification
  permits).

![ENCflow cell addresses, BMI array ordering and map orientation](../docs/figs/bmi_arrays_en.svg)

**Figure 3 — Following the same cell through internal addresses, arrays
and a map.** The example has 4 columns and 3 rows; the numbers identify
cells. Internal `j=1` is in the north, while BMI array row 0 is in the
south. The BMI adapter reverses the row order, and Python's `get2d`
reshapes the data to `(ny, nx)`. `imshow(..., origin="lower")` puts row 0
at the bottom to produce a north-up map. The orange cell `(i,j)=(3,1)`
corresponds to `h[2,2]`, or element 10 of the flat array.
[SVG](../docs/figs/bmi_arrays_en.svg).

For a one-based internal cell address `(i,j)`, the zero-based NumPy
index is `h[ny-j, i-1]`, and the flat index is `(ny-j)*nx + (i-1)`.
The `--probe` option in [live_view.py](python/live_view.py) uses this
mapping too. Do not manually flip the result of `get2d`. Pass arrays
in this same orientation to `set` (the Python wrapper flattens them in
row-major C order).

## Using with MPI

```sh
cd bmi && make clean && make MODE=mpi      # → test driver test_encflow_bmi_mpi
mpirun -np 4 ./test_encflow_bmi_mpi param.txt
```

- update / update_until / get / set are **called by all ranks
  together**. The global array returned by get, and the array given to
  set, are **valid on rank 0 only** (arrays on other ranks are not
  referenced).
- If MPI has already been initialized by the caller (mpi4py etc.),
  ENCflow neither takes it over nor finalizes it.
- The shared library for Python is currently serial only; with MPI,
  BMI is used from Fortran (the driver above is an example).

## Verification tools

| Tool | Purpose |
| --- | --- |
| `test_encflow_bmi [param] [set]` | Test driver that runs a case to completion through BMI (results match a standalone run; with `set`, also checks that a same-value set is harmless) |
| [python/test_set_value.py](python/test_set_value.py) | Equivalence tests for set_value (file forcing versus external supply; unchanged results for same-value h, z and rn; effect of a changed rn; run in [test/wave](../test/wave/en/README.md)) |
| [python/test_vars.py](python/test_vars.py) | Acceptance test of feature-dependent variables (variable lists, values, re-initialize, set of hg / swe (same-value invariance, effect of a different value) and its acceptance rules; run in [test/bmi_vars](../test/bmi_vars/en/README.md). `Run.sh` also runs the static driver and bmi-tester) |
| [python/test_nest.py](python/test_nest.py) | Acceptance test of multi-grid exposure (grid information, variable lists, 1:1 self-nesting identity, re-initialize, same-value set; run in [test/bmi_nest](../test/bmi_nest/en/README.md). `Run.sh` also runs the static driver and bmi-tester) |
| [python/test_dam.py](python/test_dam.py) | Acceptance test of the dam quantities and external operation (point grid of the dams, a release given from outside matching a time-series dam on every row, the sample controller, a set for dams not in external operation being ignored, get agreeing with the CSV, volume conservation, re-initialize; run in [test/bmi_dam](../test/bmi_dam/en/README.md). `Run.sh` also runs the sample, the static driver and bmi-tester) |
| [test/bmi_drift](../test/bmi_drift/en/README.md) | Comparison of the [sample for drifting bodies](#sample-for-drifting-bodies) and the [sample for ships](#sample-for-drifting-and-moored-ships) with theory (lag behind the flow, friction, water pressure, spin, collision, reaction, forces on a ship, mooring lines). `Run.sh` runs it all |
| `python/check_bmi.sh` | Runs the official CSDMS conformance test, bmi-tester (list the input files the parameter file refers to after it) |

To reproduce the conformance check:

```sh
pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'
cd test/wave
../../bmi/python/check_bmi.sh param.txt
cd ../bmi_nest && ./Run.sh          # nested system (acceptance test + bmi-tester)
```

## Files

| File | Role |
| --- | --- |
| `vendor/bmi.f90` | The BMI 2.0 specification (bundled from CSDMS bmi-fortran; MIT — see `vendor/LICENSE` and NOTICE) |
| `bmi_encflow.f90` | The adapter itself (use this module to call BMI from Fortran) |
| `bmi_encflow_c.f90` | C-compatible symbol layer (the shared-library entry) |
| `python/encflow.py` | Python wrapper: the `ENCflow` class (use this for everyday work) |
| `python/encflow_bmi.py` | bmipy-conformant class `EncflowBmi` (for bmi-tester and pymt-style tools) |
| `python/live_view.py` | Live visualization sample |
| `python/dam_control.py` | Sample of the external operation of dams (a controller that keeps the level; [Dams](#dam-reservoir-quantities-and-external-operation)) |
| `python/drift_bodies.py` | Sample for drifting rectangular bodies ([Sample for drifting bodies](#sample-for-drifting-bodies)) |
| `python/drift_ships.py` | Sample for drifting and moored ships ([Sample for drifting and moored ships](#sample-for-drifting-and-moored-ships)) |
| `python/test_set_value.py`, `python/test_nest.py`, `python/test_vars.py`, `python/test_dam.py` | Acceptance tests (above) |

## Limitations and notes

- One model per process (two independent ENCflow instances cannot
  coexist; a nested system is one model with all its grids.
  Re-initializing after finalize works in serial).
- The grid functions of the shared library's C interface
  (`encflow_bmi_get_grid_shape` etc.) take the grid id as their first
  argument (changed 2026-10-10; irrelevant when going through the Python
  wrapper).
- Runs through the shared library (.so) may not match a standalone run
  down to the last bit, because the compilation conditions differ (the
  physical outputs agree to the printed precision). For verification
  that needs strict bit reproducibility, use the static
  `test_encflow_bmi` driver.
- Only the dams of the root grid are exposed (the dams of nested child
  grids are not supported). The target release of the external operation
  is not saved, so saving it and setting it again after a restart are the
  caller's responsibility
  ([Dams](#dam-reservoir-quantities-and-external-operation) above).

## For developers

The three figures on this page are generated by
[fig_bmi.py](../docs/figs/guide/fig_bmi.py). From the repository root, run
`python docs/figs/make_guide_figs.py bmi` to rebuild the Japanese and English
PNG/SVG assets (requires Matplotlib, NumPy and a Japanese font).

The design history and roadmap are in
[docs/bmi_plan.md](../docs/bmi_plan.md) (in Japanese), and the
authoritative records of decisions and verification are in
[docs/developer.md](../docs/developer.md) Secs. 53–60, 73 (multiple grids),
76 (dynamic variable lists and feature-dependent variables),
77 (roughness overrides) and 133 (dam quantities and external
operation), in Japanese.
