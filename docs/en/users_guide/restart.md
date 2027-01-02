# Suspend and Restart

> English mirror of docs/users_guide/restart.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

State save and restore let you run a long computation in segments or start
several scenarios from a spun-up state. Set the directory and restore mode
in `&list_sysparam`.

| Parameter | Default | Meaning |
|---|---|---|
| f_state_save | 0 | 1: save the state to dir_save during finalization |
| f_state_restore | 0 | 0: no restore / 1: continue the same time axis / 2: use the saved state on a new time axis |
| dir_save | "save" | directory used for saving and restoring |

**Contents**

- [Saved contents and the two restore modes](#saved-contents-and-the-two-restore-modes)
- [Restarting (f_state_restore = 1)](#restarting-f_state_restore--1)
- [Using as an initial condition (f_state_restore = 2)](#using-as-an-initial-condition-f_state_restore--2)
- [Statistics and restrictions shared by both modes](#statistics-and-restrictions-shared-by-both-modes)
- [Tests and examples](#tests-and-examples)

## Saved contents and the two restore modes

Both modes restore **the shared fields, the ENC dynamics, and the module
state included in the save**. Mode 2 is not limited to depth and terrain.

| File | Saved contents |
|---|---|
| `state.dat` | Six shared fields: `h, z, hrs, hg, sd, hs` (depth, terrain, storage, sediment, etc.) |
| `swflow_enc.dat` | Edge velocity `uv` and discharge `mn`; when active, the dynamic allocation and conveyance tables, the advective terms and depths of the previous step for the time centering (`f_time_center = 1`), the depths of the previous step for the viscosity at the front of bores (`f_bore_visc = 1`), and the values that the nonhydrostatic correction (`f_nonhydrostatic = 1`) carries to the next step |
| Private files for individual features | State saved by groundwater, snow, driftwood, building debris, and other features |
| `save_info.txt` | Format version, grid counts, real precision, field count, saved time `t`, step `it`, output counter `ifn`, `t0`, and `dt` |

Derived quantities, including cell velocities and discharges, are recomputed
from the restored state. Arrays use zero-suppressing lossless compression.
Not every working array or history is saved; statistics and exceptions for
specific features are described below.

![State save and the two restore modes](../../figs/restart_modes_en.svg)

Figure: (a) The saving run writes its state to `dir_save` during finalization.
The saved files feed either (b) mode 1, continuing the time axis, or (c) mode 2,
branching into scenarios A and B. `t_s` is `t` in `save_info.txt`, the actual
saved time. These are schematic timelines, not numerical results. Mode 1
continues the saved step and output counters; mode 2 starts both counters at
zero on a new time axis. **In either mode, `0000` is this run’s initial state.**
Maxima and cumulative cell discharge are not saved; they are recomputed within
the run.

## Restarting (f_state_restore = 1)

Continue from the saved step on **the same time axis**, `t = t0 + dt × it`.
Set `f_state_restore = 1` in the original parameters and extend `tt` beyond
the saved time. The implementation requires `ceiling((tt - t0) / dt)` to
exceed the saved step `it`. `tt` remains the end time on that axis, not an
additional duration.

```
  f_state_save = 1          ! saving-side run: save to save/ at the end
```
```
  f_state_restore = 1       ! restarting-side run: continue from save/
  tt = 172800.0             ! (extend the end time if prolonging)
  dir_result = "result2"    ! keep apart from the results of the previous interval (in the same directory, the earlier rows of the list and the records are lost)
```

- Keep `t0` and `dt` as at save time; mismatches stop the run. Also retain
  `date0_c`, the inputs, physical settings, and output intervals.
- The saved `it` and `ifn` are retained. Regular distributed outputs continue
  the numbering and correspond to an uninterrupted run if output settings
  are unchanged. `0000` is a fixed initial-state slot; after restart it
  contains the state at the saved time.
- With `f_state_save = 1` in the restarted run, finalization saves again to
  the same `dir_save`. Advance `tt` for each save–restart–save cycle.
- The sea cells of the sea mask ([tide](tide.md)) restore `z` and `h` from
  `state.dat`, and the initial application of the tide is skipped (the
  saved state is authoritative). The tide update phase is based on the
  absolute step number, so after restart the tide is updated at the same
  steps as in an uninterrupted run and the round trip is bitwise identical.

### Continuing a run that was ended early

A run that was [ended early with the signal file](io.md#ending-a-run-early) can be continued if it was started with
`f_state_save = 1`. Change only the following two lines of the settings file and start again. Leave `tt` as it is.

```
  f_state_restore = 1       ! continue from the state at the early end
  dir_result = "result2"    ! keep it apart from the results of the first part
```

The run goes on from the step after the early end to the original end time `tt`. The continued run can be ended early and
continued again in the same way (change `dir_result` each time).

The distributions of the maxima (`H9999` etc.) are kept for each part separately. For the maximum of the whole, take the
larger value in each cell. For text distributions the following command does this (an example that makes `H9999_all.txt` from
the `H9999.txt` of `result/` and `result2/`; type it on one line).

```bash
paste result/H9999.txt result2/H9999.txt | awk '{n = NF/2; for (i = 1; i <= n; i++) printf "%s%s", ($i > $(i+n) ? $i : $(i+n)), (i < n ? " " : "\n")}' > H9999_all.txt
```

For GeoTIFF and bil distributions, the raster calculator of a GIS does the same. For the times of the maxima (`Ht9999` etc.),
use the value of the part that has the larger maximum. The maxima in `summary.csv` are those of each part as well.

### Agreement with an uninterrupted run

Mode 1 is designed for bitwise agreement with an uninterrupted run when using
the same executable, real precision, computing environment, grid, inputs, and
physical settings, in a configuration whose required state is saved and
restored. See [Parallel Execution](parallel.md) for comparisons between builds
with different compiler or optimization settings. This is not an unconditional
claim about statistics, entire logs, or every combination of features.

- Enabling dynamic allocation or dynamic conveyance only at restore time
  rebuilds the tables from the restored depth and may change the last digits
  of derived quantities.
- The nonhydrostatic correction (`f_nonhydrostatic = 1`) saves the width of the
  hydrostatic margin along forced boundaries and the values carried to the next
  step (listed in the [explanation of the
  correction](nonhydrostatic.md#restrictions-restart-and-nesting)) and reads
  them on restart (the run agrees with an uninterrupted run; configuration 4 of
  [test/nhbottom](../../../test/nhbottom/en/README.md) checks it). With
  `nh_bc_margin = 0` (the default), which makes the width automatic, the
  restarted run also uses the width that the first run set from its largest
  depth at the start. When the run starts from a saved state without these
  values (saved by a hydrostatic run, or by an earlier version), a message
  appears on the screen. The width is then set from the largest depth of the
  saved state, and the other values start as in the first step of a run, so the
  run does not agree with an uninterrupted run.
- Two-way nesting (`nest_fb` = 1 to 3) replaces the depth and velocity of the
  cells of the parent grid by averages of the child grid. The replaced
  velocities are not saved but rebuilt from the edge velocities at the start of
  a restart, so the run differs slightly from an uninterrupted run (saving
  `param_root_r3t3.txt` of
  [examples/nest_reflect](../../../examples/nest_reflect/en/README.md), in which
  a Gaussian wave spreads over water 1 m deep, at 4 s and restarting changed the
  depth of the parent grid at 8 s by up to 0.09 mm). One-way nesting
  (`nest_fb = 0`) agrees ([nesting](nest.md)).
- The longshore transport by waves (`f_wave_longshore = 1`, the default of
  landform change with `fn_wave`) saves the exposure to the waves (how far the
  offshore waves reach) in `geomorph_wave.dat` and reads it on restart (the run
  agrees with an uninterrupted run). When the run starts from a saved state
  without this file (saved by a run without the longshore transport, or by an
  earlier version), a message appears on the screen and the exposure starts from
  0. The transport is too small until the exposure has spread to the shore by one
  cell per landform update ([landform
  change](geomorph.md#wave-driven-longshore-transport-fn_wave)).
- The crest of levees, the elevation to which a breach lowers the crest and the
  datum of the depth of the section shape are built again at the start of a
  restart from the input (`fn_z` and the settings of the levee and the
  incision), not from the saved ground. They are values that do not change when
  the ground moves during a run, so the run agrees with an uninterrupted run
  (the floor of an edge breached down to the ground is the present ground, so it
  continues from the saved ground).
  The depth of the prescribed water level cells is not set again from the
  stage; the run continues from the saved value (both are checked in
  [test/wallflow](../../../test/wallflow/en/README.md)).
- The time centering, `f_time_center = 1`, saves the advective terms and the
  depths of the previous step and reads them on restart (the run agrees with
  an uninterrupted run). Restarting with `f_time_center = 1` from a state
  saved with `f_time_center = 0` finds no values of the previous step, so the
  first restored step is computed without the extrapolation
  ([ENC grid and time integration](encgrid.md) §6).
- The viscosity that acts only at the front of bores, `f_bore_visc = 1`, saves
  the depths of the previous step and reads them on restart (the run agrees
  with an uninterrupted run; when the time centering is used too, both share
  the same depths). Restarting with `f_bore_visc = 1` from a state saved with
  `f_bore_visc = 0` finds no depths of the previous step, so the first
  restored step is computed without the viscosity and a message says so on the
  screen (checked in
  [test/borefront](../../../test/borefront/en/README.md)).
- In a configuration where the reference level of the long-wave radiation
  boundary (type 2) is derived automatically from the initial level
  (`bc_eta_*` unspecified and f_htype 0, 1 or 3), the restarted run derives
  the reference again from the restored state (the level of the boundary
  cells at the saved time). If a wave was crossing the boundary at the
  saved time, the reference shifts and the radiation after restart does
  not agree with an uninterrupted run. When agreement is required, give
  `bc_eta_*` explicitly or use f_htype=2 (e0 as the reference)
  ([boundary conditions](boundary.md)).
- Precipitation (`prtype` = 1 or 2) is built every `dt_prupdate` and keeps
  the same value until the next update. The precipitation field is not
  saved, so it is built again at the start of a restart at the time of the
  last update (the run agrees even when the saved time is not an update
  boundary). The factor of the elevation gradient of precipitation
  (`f_prec_lapse = 1` in `&list_meteo`), however, is applied with the
  elevation at the time it is built again (the ice surface when there is a
  glacier). When a glacier or morphodynamics has changed the elevation
  since the last update, the precipitation after the restart differs from
  an uninterrupted run (saving the setting of configuration 3 of
  [test/glacier](../../../test/glacier/en/README.md) at 12 hours and
  restarting changes S_total at the end of the run (24 hours) by a relative
  5 × 10⁻⁵; with `f_prec_lapse = 0` the runs agree, which configuration 8
  of the same test checks).
- The temperature methods of evapotranspiration (`f_evmodel` = 3 or 4)
  build the potential evapotranspiration for a whole day at the start of
  each calendar day. The value for the day of the restart is built again at
  the start of the restart. The temperature is evaluated at the start of
  that day, but the elevation used by the temperature lapse rate
  (`f_temp_lapse = 1`) is the one at the time of the restart. When
  morphodynamics has changed the elevation between the start of that day
  and the restart, the evapotranspiration of that day differs from an
  uninterrupted run.

The basis is [developer.md](../../developer.md) §7, §69.14 and §166, together with
`m_state.f90`, `m_swflow_enc.f90`, and `m_swflow_enc_nh.f90`.

## Using as an initial condition (f_state_restore = 2)

Restore the same set of saved files and start with **`it = 0` and `ifn = 0`**
at a new `t0` and calendar `date0_c`. `dt` may also change. Unlike mode 1,
this mode does not check the new `t0`, `dt`, or end step against the saved
axis. A typical use is branching after spin-up:

1. Let the fields settle under normal river discharge, for example, and save.
2. Read those saved files as the initial state for each of scenarios A and B.
3. Run each scenario with its new time axis and forcing.

Time-series forcing, such as tide, boundary inflow, and rain, is **read again
using the new time axis**. Align the forcing at scenario start with the
restored state; large discrepancies can cause initial disturbances. The
sea cells of the sea mask are restored with `z` and `h` of the saved time
and are replaced at the first tide-update step of the new time axis (the
first step whose number is a multiple of dt_tiupdate/dt; the first step itself
only if dt_tiupdate ≤ dt) (the sea in the starting-state outputs `H0000` and `E0000`
still carries the tide of the saved time). Mode 2
provides initial conditions and does not promise exact agreement with an
uninterrupted run. The values of the previous step for the time centering
(`f_time_center = 1`) and for the viscosity at the front of bores
(`f_bore_visc = 1`) are not read, and the first step is computed without the
extrapolation and without the viscosity.

The types of the side boundaries (`f_bc_w`, `f_bc_e`, `f_bc_n`, `f_bc_s`; see
[boundary conditions](boundary.md)) can also change in the new run. The
velocities and discharges left on boundary faces that were open when the state
was saved and are closed in the new run, such as the faces out of a side that
has become a wall, are set to 0 right after they are read.

When using `bedmotion`, mode 2 also starts its applied-displacement history
from zero. Set the reference for the new displacement series so that it does
not reapply displacement already present in the saved terrain.

The crest of levees, the elevation to which a breach lowers the crest and the
datum of the depth of the section shape are set by the input (`fn_z` and the settings of the levee and
the incision) also in mode 2, not by the inherited ground. If the ground around the levees moved much during the
spin-up and is to be the datum, use the ground elevation at the end of the
spin-up, `Z9998` (written with `f_out_z = 1`), as `fn_z` of the new run. The
incision (`depth_rw`, `fn_depth_rw`) is already part of `Z9998`, so remove it
to avoid incising twice (this cannot be used in runs without levees whose
section depth is set by the incision).

When a state saved with a process that carries the solids of the flow h_s
(`f_suspend`, `f_debris`) is read by a landform-change configuration without such
a process, the restored h_s is deposited on the bed in place (both modes; for
alternating debris-flow event runs and long-term flood runs;
[landform change chapter](geomorph.md#rock-erosion-by-debris-flows-rock_kdb)). In a
mixed-size configuration (`f_bedmix`), a state saved with the debris-flow coupling (it
holds the column of each class of the solids of the flow) is deposited with that
composition (with `f_suspend` enabled, class 1 stays in the flow). For a state without
the per-class columns the composition of what would be deposited cannot be decided, so
the run stops at initialization.

Use a separate `dir_result` for each scenario. If saving again, also give each
scenario its own copy of `dir_save`. The save destination is the load source,
so a new save must not overwrite the original branching state needed by the
other scenario.

## Statistics and restrictions shared by both modes

**Maximum statistics (such as the H9999 family) and cumulative cell discharge
`qcum` are not saved.** They are recomputed within the restored run; maxima
also include its initial restored state. `9999` describes that run, not the
whole computation from before the save. Post-process outputs from all intervals
when whole-run statistics are needed
([how to combine the maxima](#continuing-a-run-that-was-ended-early)).

**Use a separate `dir_result` for each interval.** A restart with the same
`dir_result` empties `FILENUMBER.csv`, `Log.txt` and the record CSV files
(probes, transects and so on) at its start and writes them anew, so the rows of
the previous interval are lost. The distributions with fixed numbers such as
`0000`, `9998` and `9999` and `summary.csv` are replaced by those of the new run
as well. Only the distributions whose numbers continue (such as `H0001` in
mode 1) remain.

Restore checks the format version, grid counts, real precision, and field
count, and checks for the required private files. **These checks do not detect
every different case with the same grid counts, or establish that grid
locations and inputs match.** The user must keep the case and settings
consistent. The soil depth sd is taken from the saved state; changing the
geoinfo sd at restart has no effect. Restoring a save that has no soil layer
(made with groundwater disabled) into a run with groundwater or landform
change enabled stops.

State restore supports ENC. The legacy STG scheme stops when
`f_state_restore > 0`. Thread and MPI rank counts may change under the
reproducibility conditions above and in [Parallel Execution](parallel.md).

## Tests and examples

- [test/stopfile](../../../test/stopfile/en/README.md): a run that was ended early with the signal file and then continued agrees with an uninterrupted run, and the maximum depth and speed are the larger of the two parts (serial and MPI).
- [test/nest_identity](../../../test/nest_identity/en/README.md): the `restart` configuration saves and resumes parent/child grids, checking identity after restart and log agreement with an uninterrupted run.
- [test/driftwood](../../../test/driftwood/en/README.md) and [test/bldgdebris](../../../test/bldgdebris/en/README.md): byte comparison of saved states from a split run (`param_rt1.txt` → `param_rt2.txt`) and an uninterrupted run, including module-private state.
- [test/drifters](../../../test/drifters/en/README.md): for the probabilities of where drifting objects go, runs saved and restarted while ships are aground and while they are reaching a zone are compared byte for byte with the saved state of the straight runs. A configuration that saves a warm-up of the flow alone and adds the drifting objects at the start of the next run (`param_fork.txt`) is included.
- [test/wqbound](../../../test/wqbound/en/README.md): byte comparison of saved states between a run restarted at 1800 s and an uninterrupted run, in configurations that use the water-quality inflow concentration and the boundary concentration of water-level cells (constant and time series). A configuration saved and restarted while its stage time series is changing (at 3900 s) is compared the same way (serial only).
- [test/prmap](../../../test/prmap/en/README.md) and [test/sfzone](../../../test/sfzone/en/README.md): a restart in the middle of a frame of rainfall maps (prtype = 3; also with the fixed interception rate of rainfall interception), restarts of a uniform series (prtype = 1) and of a map × factor (prtype = 2) saved between two updates of `dt_prupdate`, and a restart while the canopy storage of the initial-loss interception is filling, checking that the output after the restart agrees with the uninterrupted run. They also check that a restart stops at its start when the save lacks the canopy storage file (`intercept_initloss.dat`).
- [test/lake](../../../test/lake/en/README.md): lakes whose surfaces are given by the lake-number raster (`fn_dam_map`) and joined to the lateral groundwater flow by forcing the groundwater head to the lake level (`dam_gw`) are saved and restarted at 6 h, while a lake level is still rising, checking that the lake records, Log.txt and the maps after the restart agree with the uninterrupted run.
- [test/wallflow](../../../test/wallflow/en/README.md): byte comparison of saved states between an uninterrupted run and a run saved at 30 s, after the ground has moved, and restarted, for a configuration with a breach, prescribed water level cells, bed load and infiltration (`restart_breach`) and for one that raises the bed of a river with a section shape above the levee crest and returns it (`restart_sect`) (serial and MPI).
- [test/wave_shore](../../../test/wave_shore/en/README.md): the longshore transport by waves is saved and restarted after the direction of the waves has changed, while the shadows of an island and of a submerged bar are moving, and the saved state is compared byte for byte with that of the straight run (serial and MPI). It also checks that a run started from a saved state without the exposure shows the message and runs to its end.
- [test/glacier](../../../test/glacier/en/README.md): a cone with snow, firnification, avalanches, SIA flow, sliding and erosion on (configuration 8, without the elevation gradient of precipitation) is saved and restarted on the boundary of a glacier update (12 h) and between updates (12.5 h), checking that the saved state at 24 h and Log.txt agree byte for byte with the uninterrupted run (serial and MPI).
- [examples/teton_dam](../../../examples/teton_dam/en/README.md#stages-of-a-computation): an example that saves the state after a warm-up with the rivers only and reads it at the start of the flood (`f_state_restore = 2`). Two stages with different time steps are then joined through a saved state as well.
