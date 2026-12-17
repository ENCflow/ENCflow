# test/bmi_dam — BMI exposure of dam quantities and the set of the target release under external operation (f_dam_mode = 6)

> English mirror of test/bmi_dam/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Through BMI you can get the level, storage volume, inflow, release and spill of the dams (`&list_struct_dam`), and you can set
a target release for the dams declared as externally operated (`f_dam_mode = 6`)
([bmi/README.en.md, "Dam (reservoir) quantities and external operation"](../../../bmi/README.en.md#dam-reservoir-quantities-and-external-operation);
["External operation (mode 6)" in the structures chapter](../../../docs/en/users_guide/structure.md#external-operation-mode-6)).
With four dams, this case checks the following: the variable lists and the point grid of the dams; that the CSV of a dam given
the same release from outside matches, on every row, that of a dam releasing by its rule; that a dam can be operated with the
sample controller; that a set for a dam not in external operation is ignored; and that the water volume is conserved in a
closed system.

In this run all steps of Run.sh pass (bmi-tester is not installed, so it was skipped). The CSV of dam 2, given a stepped
release through BMI, matches dam 1 on all 121 rows. The level of dam 3, operated with the sample controller (limit on the
change of the target 4e-4 m³/s/s), departs from 104 m by at most 0.0508 m (tolerance 0.10 m). The volume error of the closed
system is 1.6e-13 m.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: four capture cells and the pond, the shared HV table, the order of Run.sh, inflow and rule releases](figs/setup.webp)

**Figure 1** (a) Plan. Four isolated capture cells (the reservoirs of the dams) sit in column i = 2 and receive the same
inflow from internal sources. The releases go, as the dashed arrows show, to the outlet cells in the pond. The pond is a closed
area with walls on all four sides. (b) The HV table shared by the four dams (a polyline of level and volume) and the initial
levels. (c) The order of the steps of Run.sh, what each run sets for the dams, and where the results go. (d) Inflow (the same
for all four dams) and the rule releases (the release series of dam 1 and the constant release of dam 4).

| Item | Value |
|---|---|
| Domain and grid | 24 × 10 cells, Δx = Δy = 10 m, ENC grid. Flat (z = 0), roughness coefficient 0.03 |
| Capture cells | One cell each at j = 2, 4, 6, 8 (j counted from the north) in column i = 2. The 8 neighbours are outside the domain (mask 0), so no flow is exchanged |
| Pond | 20 × 10 cells at i = 5–24, walls on all four sides. The outlet cells are at i = 10, in the row of each dam |
| Inflow | The same internal source in the four capture cells: a triangle from 0.2 m³/s to 1.7 m³/s at 60 min and back to 0.2 m³/s at 120 min |
| HV | For all four dams the polyline (100 m, 0), (105 m, 2.0e4 m³), (112 m, 6.0e4 m³). Minimum level 100 m, surcharge 112 m |
| Initial state | The pond is dry. Levels of 104 m for dams 1–3 (V = 16000 m³) and 103 m for dam 4 (V = 12000 m³) |
| Duration | Δt = 1 s, 7200 s (2 hours) |
| Output | Dam CSV (dams/dam000k.csv in the result folder) every 60 s, Log.txt every 600 s (f_disp_debug = 1 prints S with all digits). Each step has its own result folder (table below) |

| Dam | Operation | Checks |
|---|---|---|
| 1 | Release series (`f_dam_mode = 4`; steps of 0.3 m³/s, 0.6 m³/s from 20 min and 0.4 m³/s from 60 min) | Reference for dam 2. The 999 set for it is ignored (D) |
| 2 | External operation (`f_dam_mode = 6`, `dam_q0 = 0.3`) | test_dam.py sets the same release as dam 1 at every step, and the CSV matches dam 1 on every row (B) |
| 3 | External operation (`f_dam_mode = 6`, `dam_q0 = 0.2`) | Operated with the sample controller: change of the target, cap, level, release = target (C) |
| 4 | Constant-release method (`f_dam_mode = 1`, `dam_q0 = 0.5`, restricted level `dam_hlim = 103`) | The 999 set for it is ignored (D) |

| Step | Set for the dams | What remains |
|---|---|---|
| 1. `test_dam.py` | Dam 2: the same stepped release as dam 1; dam 3: the target of the sample controller (τ = 1800 s, cap 2 m³/s, change limit 4e-4 m³/s/s); dams 1, 4: 999 | `result/` (the run of checks A–E), `Screen_test.log` (the checks on screen). `wrk_param_rule.txt` and `result_rule/` of F |
| 2. `dam_control.py wrk_param_control.txt --csv wrk_dam_control.csv` | For all dams, the target of the sample controller (τ = 1800 s, cap 2 m³/s, change limit 1e-3 m³/s/s; it acts on dams 2, 3) | `result_control/`, `wrk_dam_control.csv` (every 1 s), `Screen_control.log` |
| 3. Static driver `test_encflow_bmi wrk_param_driver.txt` | At every step, for all dams, max(0, Qin + (V − V0)/1800 s) (it acts on dams 2, 3) | `result_driver/`, `Screen_driver.log` |
| 4. `encflow` (without BMI) | — | `Screen_bad.log`, `wrk_param_bad.txt` (the second setting) |
| 5. bmi-tester (if installed) | — | — |

`wrk_param_control.txt` and `wrk_param_driver.txt` of steps 2 and 3 are param.txt with only `dir_result` changed to
`result_control` and `result_driver`; Run.sh writes them. No step overwrites the `result/` of test_dam.py.

## Theory

**Handling of the target release.** The target release acts only on externally operated dams and persists until the next set.
A value set acts on the release from the step of the next update, and until the first set the dam releases `dam_q0`. The array
you set covers all dams; the elements of dams not in external operation are ignored (those dams release by their own rule). get
returns the current target for externally operated dams and the rule release of the previous step for the other dams. The
actual release is limited to the part of the storage of that step above the dead storage (below the minimum level), and what
exceeds the surcharge becomes a forced spill. A negative target is an error, and the target stays unchanged
([bmi/README.en.md](../../../bmi/README.en.md#dam-reservoir-quantities-and-external-operation)).

**Equivalence of external operation.** Dam 1 releases the release series by itself, and before each update test_dam.py sets
the value of the same series for dam 2 (the value at the end time of that step; at the exact time of a step change, the later
value, matching how the model reads a series). The two reservoirs have the same inflow and the same HV table, and the capture
cells are isolated, so no pond water comes back; if the releases are the same, every row of the CSVs should match.

**Sample controller.** `LevelController` in bmi/python/dam_control.py computes the release that brings the storage back to the
target $`V_0`$ (the initial storage), and applies a cap and a limit on the change from the target of the previous step (a
history).

```math
q^{*} = Q_{\mathrm{in}} + \frac{V - V_0}{\tau},\qquad
\tilde q = \min\left(\max(q^{*},\ 0),\ q_{\max}\right),\qquad
q^{n} = \max\left(0,\ \min\left(\max(\tilde q,\ q^{n-1} - r\,\Delta t),\ q^{n-1} + r\,\Delta t\right)\right)
```

$`Q_{\mathrm{in}}`$ and $`V`$ are the values from get (the quantities of the last completed step). The formula is placed as a
sample and is not an operating rule from the literature (ENCflow's own; developer.md §133.3). The inflow rises by 1.5 m³/s in
60 min, a rate of 1.5/3600 = 4.17e-4 m³/s/s. To hold the storage, the target has to follow the inflow at this rate; the limit
of check C, $`r`$ = 4e-4 m³/s/s, is smaller, so the limit keeps acting during the flood (the rule that uses a history is
exercised). With the default of the dam_control.py command, $`r`$ = 1e-3 m³/s/s, the target follows the inflow, and the limit
acts only in the first few tens of steps. The static driver sets $`\max(0, q^{*})`$ without limits at every step.

**Volume of the closed system.** The S of Log.txt is the mean depth over the 204 valid cells, and the reservoir storage (the
storage of the capture cells) is added separately from h. The pond is closed and water enters only from the internal sources,
so

```math
S(t)\,A = V_{\mathrm{tot}}(0) + \sum_{k=1}^{t/\Delta t} 4\,Q_{\mathrm{src}}(k\,\Delta t)\,\Delta t,\qquad
A = 204 \times 100\ \mathrm{m^2},\qquad V_{\mathrm{tot}}(0) = 3 \times 16000 + 12000 = 60000\ \mathrm{m^3}
```

($`Q_{\mathrm{src}}`$ is the polyline of the internal source; the sum takes its value at the end time of each step,
$`k\,\Delta t`$). This formula checks that the releases given from outside neither add nor remove water.

| Symbol | Meaning | Unit |
|---|---|---|
| $`V`$, $`V_0`$ | Storage, initial storage (the target of the control) | m³ |
| $`H`$ | Reservoir level (from $`V`$ through the HV polyline) | m |
| $`Q_{\mathrm{in}}`$ | Inflow (what the capture cell absorbed; mean of the last completed step) | m³/s |
| $`Q_{\mathrm{src}}`$ | Discharge of the internal source | m³/s |
| $`q^{n}`$, $`q^{*}`$ | Target release, target before the limits | m³/s |
| $`\tau`$ | Time constant of the control, 1800 s | s |
| $`q_{\max}`$ | Cap on the target, 2 m³/s | m³/s |
| $`r`$ | Limit on the change of the target (4e-4 in check C, 1e-3 in the command) | m³/s/s |
| $`\Delta t`$ | Time step, 1 s | s |
| $`S`$, $`A`$ | Conserved-quantity column of Log.txt (mean depth), total area of the valid cells | m, m² |

## Pass criteria

Run.sh checks with `../Scripts/Check_mode.sh serial` that the build is serial (this also makes the `encflow` link), builds the
shared library and the static driver with `make -s -C ../../bmi`, and then runs the following in order. If any of them fails,
it stops with FAIL. There is no comparison with a reference (Compare_ref.sh).

1. `python3 ../../bmi/python/test_dam.py` satisfies all of A–F below (its screen output is kept in Screen_test.log).
2. `dam_control.py wrk_param_control.txt --csv wrk_dam_control.csv` finishes, and the levels (4 decimals) on the two screen
   lines "dam 2: final level" and "dam 3: final level" satisfy $`\lvert H - 104\rvert \le 0.10`$ m.
3. The static driver `../../bmi/test_encflow_bmi wrk_param_driver.txt` ends with exit code 0 (see "Static driver" below).
4. `encflow` stops at start-up with a nonzero exit code both with the setting that adds `dam_tadashigaki(2) = 110.0` to dam 2
   and with the setting `dam_q0(3) = -0.1`, and the screen shows "dam_tadashigaki of dam 2 does not apply to f_dam_mode=6" and
   "dam_q0 of dam 3 (mode 6: the release until a target is set from outside) must be >= 0", respectively.
5. If bmi-tester is installed, `../../bmi/python/check_bmi.sh param.txt data_bmi_dam/mask.txt data_bmi_dam/z.txt` passes.
   If not, it is skipped and does not count toward the verdict.

**A (right after initialize).** The output list has the five dam quantities (level, storage, inflow, release, spill) and the
target release, and the input list has only the target release (none of the five quantities). The point grid of the dams is
"unstructured", the number of dams = 4, and the five quantities are on this grid. The node coordinates match the centers of
the capture cells (15, 85), (15, 65), (15, 45), (15, 25) m, the initial levels match [104, 104, 104, 103] m, the targets match
[0, 0.3, 0.2, 0] m³/s (the rule release 0 for dams not in external operation), and all inflows are exactly 0. A match is judged
with numpy's allclose (rtol = 0) as $`\lvert a - b\rvert \le a_{\mathrm{tol}}`$ ($`a_{\mathrm{tol}}`$ = 1e-9 for the
coordinates and 1e-12 for the levels and targets). A set of the negative target [0, −0.1, 0.2, 0] raises BmiError, a set of an
array of length 2 raises BmiError or ValueError, and the targets are unchanged after the rejections (the same allclose).

**B (equivalence of external operation).** Before each update [999, $`Q_1(t + \Delta t)`$, $`q_3`$, 999] is set over 2 hours
($`Q_1`$ is the stepped release of dam 1 and $`q_3`$ the target of the controller of C), and dam0001.csv and dam0002.csv are
equal in shape and in every value.

**C (sample controller; dam 3).** With $`\tau`$ = 1800 s, $`q_{\max}`$ = 2 m³/s, $`r`$ = 4e-4 m³/s/s and $`q^{0}`$ =
0.2 m³/s, the targets $`q^{n}`$ of the 7200 steps ($`n`$ = 1–7200) satisfy

```math
\Delta q^{n} = \lvert q^{n} - q^{n-1}\rvert,\qquad
\max_n \Delta q^{n} \le r\,\Delta t + 10^{-12},\qquad
\max_n q^{n} \le q_{\max} + 10^{-12},\qquad
\#\left\{ n : \lvert \Delta q^{n} - r\,\Delta t\rvert \le 10^{-8} + 10^{-5}\,r\,\Delta t \right\} \ge 3600
```

(the last condition uses the default tolerance of numpy's isclose, and 3600 is half the number of steps). On the rows of
dam0003.csv with t > 0 (every 60 s), $`\max\lvert H_3 - 104\rvert \le 0.10`$ m, and at the same 120 times the release from get
differs from the target by $`\lvert Q_{\mathrm{out},3} - q\rvert \le 10^{-9}`$ m³/s.

**D (dams not in external operation).** On the CSV rows with t > 0, the maximum release of dam 1 is at most 0.6 + 1.5e-4 m³/s
and that of dam 4 at most 0.5 + 1.5e-4 m³/s (the 999 that was set has no effect).

**E (get against the CSV; volume conservation).** At 120 times every 60 s, the largest difference between get and the CSV in
the level, inflow, release and spill of the four dams is at most 1.5e-4, and for the storage
$`\lvert V_{\mathrm{get}} - V_{\mathrm{CSV}}\rvert \le 10^{-6}\max(1, \lvert V_{\mathrm{CSV}}\rvert)`$. On the rows of
Log.txt (every 600 s, t = 0 included)

```math
\max_t \left\lvert S(t) - \frac{V_{\mathrm{tot}}(0) + \sum_{k=1}^{t/\Delta t} 4\,Q_{\mathrm{src}}(k\,\Delta t)\,\Delta t}{A}\right\rvert \le 10^{-9}\ \mathrm{m}
```

**F (re-initialize).** When the setting with dams 2 and 3 in mode 1 (wrk_param_rule.txt) is opened in the same process,
`has` is false for the target release and it is not in the input list, the five quantities remain with 4 dams, and a set of
the target raises BmiError.

**Static driver (test_bmi.f90 in Fortran).** The queries of the units and grid of each output variable succeed, the size of
grid 0 = the product of its shape, the nbytes of h = 8 × size, and the queries of the time information succeed. On the point
grid of the dams (grid 1), the node count = size, there are no edges or faces, the get of the node coordinates succeeds, and the
five quantities have nbytes = 8 × 4 and their get succeeds. 11 misuses return BMI_FAILURE (the shape query of the dam grid,
2 queries of a nonexistent grid, the set of a negative target, the get and set of an unknown name, the get and the sets of h
and pre with a wrong size, update_until into the past, and update after the end). Before every step it sets
$`\max(0, Q_{\mathrm{in}} + (V - V_0)/1800)`$ into the target array (all dams; the elements of dams not in external operation
are ignored), runs to the end, and finally checks $`\max\lvert u_x\rvert \le (1 + 10^{-12})\max V_{\mathrm{flow}}`$
($`V_{\mathrm{flow}}`$ is the flow speed).

## Results

![Results: inflow, releases and levels of the test_dam.py run, inflow and releases of the command run, and the levels of dams 2 and 3 relative to 104 m](figs/result.webp)

**Figure 2** (a) Inflow and releases of the test_dam.py run (step 1; the CSVs in result/dams/, every 60 s). Dam 2 (dashed) has
the same values as dam 1 (check B), and dam 3 releases the targets of the sample controller, lagging the inflow because of the
change limit (check C). Dams 1 and 4, which are set to 999, release by their rules (check D). (b) Reservoir levels of the same
run. The grey band is the tolerance of check C, 104 m ± 0.10 m (dam 3), and the dot is the largest deviation of dam 3.
(c) Inflow and releases of the dam_control.py command run (step 2; every 1 s). The dotted lines are the targets sent to dams 1
and 4, which are ignored. The releases of dams 2 and 3 follow their targets and lie almost on the inflow. (d) Levels of dams 2
and 3 relative to 104 m (mm). The lines are the command run and the × marks the static driver run (step 3; result_driver/dams/;
dams 2 and 3 have the same values; converted from the storage in the CSV with the 100–105 m segment of the HV table). The values
of step 1 in the table below are copied from Screen_test.log.

| Check | Quantity | This run | Tolerance |
|---|---|---|---|
| A | Variable lists, dam point grid, initial values, rejections | Pass (the grid is unstructured with 4 nodes; the coordinates and initial values differ by 0) | coordinates 1e-9, levels and targets 1e-12 |
| B | dam0001.csv and dam0002.csv | All 121 rows identical | Every row identical |
| C | Steps in which the change of the target hit the limit | 7199 / 7200 | At least 3600 |
| C | Largest departure of the level of dam 3 from 104 m | 0.0508 m | 0.10 m |
| C | Change of the target, maximum target, release − target | Pass | 4e-4 m³/s + 1e-12, 2 m³/s + 1e-12, 1e-9 m³/s |
| D | Maximum release of dams 1 and 4 | Pass (dam 1 at most 0.6, dam 4 at most 0.5) | 0.6 + 1.5e-4, 0.5 + 1.5e-4 m³/s |
| E | Largest difference between get and the CSV (level, flows) | 5.0e-5 | 1.5e-4 |
| E | Volume error of the closed system (S in the Log) | 1.6e-13 m | 1e-9 m |
| F | Re-initialize with a setting without externally operated dams | Pass | — |
| Step 2 | Final levels of dams 2 and 3 (command run) | 103.9998 m, 103.9999 m | 104 ± 0.10 m |
| Step 3 | Static driver | 5 input and 18 output variables, 2 grids (4 nodes on the dam grid), all checks passed | Exit code 0 |
| Step 4 | Two settings that do not fit | Both stop with the expected message | Stop and message |
| Step 5 | bmi-tester | Skipped because it is not installed | Pass if installed |

- The limit of check C, 4e-4 m³/s/s, is smaller than the rise of the inflow, 4.17e-4 m³/s/s, so the target cannot follow the
  inflow. The limit is hit in 7199 of the 7200 steps, and the largest level departure, 0.0508 m, is about half the tolerance of
  0.10 m.
- In the command run (limit 1e-3 m³/s/s) the limit is hit only in the first 72 steps for dam 2 and the first 5 steps for dam 3;
  after that the target changes by 4.16e-4 to 5.6e-4 m³/s per step (median 4.17e-4), in step with the rise of the inflow. For
  dam 2 the initial target of 0.3 m³/s exceeds the inflow (0 in the first step, about 0.2 m³/s from the next), so the level drops
  by 0.93 mm by 69 s and recovers slowly with the time constant of 1800 s (−0.64 to +0.03 mm after 600 s). Dam 3 stays within
  −0.14 to +0.16 mm. The final departures are −0.16 mm and −0.14 mm; against the tolerance of ±100 mm the margin is large, and
  the check of this step does not discriminate controller errors finely (values counted from wrk_dam_control.csv; a computation
  not included in Run.sh).
- In the static driver run the CSVs of dams 2 and 3 are identical on every row (the same target is set from the first step, so
  `dam_q0` has no effect). The level departure converted from the storage is −0.14 to +0.17 mm (from the CSVs in result_driver/dams/; a computation
  not included in Run.sh).
- Dams 1 and 4 ignore the targets sent to them. In the command run the targets for dams 1 and 4 rise to the cap of 2 m³/s, but
  the releases stay at 0.3–0.6 m³/s for dam 1 and 0–0.5 m³/s for dam 4. The level of dam 1 first drops to 103.9969 m and then
  rises to at most 104.9119 m (final 104.8999 m), and dam 4 rises from 103 m to at most 103.864 m (final 103.837 m). The CSVs of
  dams 1 and 4 are identical on every row in the three runs and agree with the levels every 1 s of the command run within
  5e-5 m (the rounding of the 4 decimals of the CSV; values read from result*/dams/ and wrk_dam_control.csv; a computation not
  included in Run.sh).
- In the Log.txt of the static driver run (result_driver/), too, the volume error of the closed system is 1.3e-13 m (computed
  with the same formula as E; a computation not included in Run.sh). S rises from 2.94117647058824 m to 4.28235294117660 m.
- The coordinates, initial levels and targets of A match the expected values with a difference of 0 (max |d| in
  Screen_test.log). B compares at the printed digits of the CSV (4 decimals for levels and flows, 8 significant digits for the
  storage). The level and "release = target" of C are examined only at the 120 times every 60 s.
  The get–CSV difference of 5.0e-5 in E is the rounding width of the 4 decimals of the CSV.
- The levels of the three runs stay within 103–104.92 m and reach neither the surcharge (112 m) nor the dead storage (100 m or
  below). Cases where the release falls short of the target or a forced spill occurs are not exercised (the spill in the CSVs of
  all three runs is 0; values read from the files; a computation not included in Run.sh).
- bmi-tester is not installed in this environment, and the conformance test was skipped.

## Limitations

- Externally operated dams hitting the dead storage or the surcharge (an actual release below the target, a forced spill) are
  not checked.
- Only dams of the root grid can be operated from outside; dams of nested child grids are not exposed. Mode 6 of an additional
  release work (`dam_lake`) is not checked in this case either.
- The target release is not saved, so for operation across a restart the caller saves the target and the state of its
  controller and sets them again. This case does not check a restart.
- The caller can base its decisions only on the dam quantities of the last completed step. Water put into the capture cells by
  the internal sources enters the inflow one step late (in the command run the inflow of the first step is 0; the same holds for
  direct rainfall on the capture zone; developer.md §133.5).
- The sample controller is not an operating rule of a real dam. How a release given from outside was decided is not kept in the
  output of ENCflow, so keep the program of the rule together with the results.
- Serial only (the shared library that Python loads exists only as a serial build). MPI is checked by hand with the procedure
  under "How to run" below.
- The operating rules themselves (modes 1–5) are verified by [test/damops](../../damops/en/README.md).

## How to run

```
make                # make the link to encflow (Check_mode.sh in Run.sh also makes it)
./Run.sh            # serial only: build bmi/, test_dam.py, dam_control.py, static driver, stop checks, bmi-tester (if installed); about 1 minute or less
python3 Fig.py      # draw Figures 1 and 2 into figs/ (English: python3 Fig.py en into en/figs/)
```

To run bmi-tester, install it with `pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'`. There is no comparison with
a reference; the verdict comes from the checks of test_dam.py, the level check in Run.sh, and the exit codes of the static
driver and the stop checks. The per-push CI (ci.yml) does not run this case; the nightly CI (the bmi job of nightly.yml)
installs bmi-tester and then runs `./Run.sh`. The input data in data_bmi_dam/ can be regenerated with `python3 make_data.py`.

There is no Run_MPI.sh. MPI is checked by hand: after `./Run.sh`, build with `cd bmi && make clean && make MODE=mpi`, run in
this directory with a setting that changes only the result folder, and see that result_mpi/dams/*.csv and result_mpi/Log.txt
match the results of the serial static driver of Run.sh (result_driver/).

```
sed "s/dir_result = 'result'/dir_result = 'result_mpi'/" param.txt > wrk_param_mpi.txt
mpirun -np N ../../bmi/test_encflow_bmi_mpi wrk_param_mpi.txt
```

| File | Contents |
|---|---|
| `Run.sh` | Runs the build, the tests and the stop checks |
| `param.txt` | Setting of the four dams |
| `make_data.py`, `data_bmi_dam/` | Script that makes the mask and the topography, and its output |
| `Fig.py` | Figures 1 and 2 |
| `result/`, `Screen_test.log` | Results and screen output (the check lines) of the test_dam.py run (checks A–E). The dam CSVs are in `result/dams/` |
| `wrk_param_control.txt`, `result_control/` | Setting of the command run (param.txt with only `dir_result` changed) and its results |
| `wrk_dam_control.csv`, `Screen_control.log` | Level, inflow, release and target every 1 s in the command run, and the printed final levels |
| `wrk_param_driver.txt`, `result_driver/`, `Screen_driver.log` | Setting, results and screen output (variable lists, grid information, checks) of the static driver run |
| `wrk_param_rule.txt`, `result_rule/` | Setting of F (dams 2 and 3 in mode 1) and the output of its initialize |
| `wrk_param_bad.txt`, `Screen_bad.log` | Setting of the stop check (the second one) and its screen output |
| `../../bmi/python/test_dam.py` | The checks themselves (A–F) |
| `../../bmi/python/dam_control.py` | Sample controller (also usable as a command) |
| `../../bmi/test_bmi.f90` | Static driver `test_encflow_bmi` |
| `../../bmi/python/check_bmi.sh` | Runs bmi-tester |

## Related documents

- ["Dam (reservoir) quantities and external operation"](../../../bmi/README.en.md#dam-reservoir-quantities-and-external-operation) in bmi/README.en.md
- "Dams and lakes" in [Structures](../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam) (operating modes, [external operation (mode 6)](../../../docs/en/users_guide/structure.md#external-operation-mode-6))
- developer.md §133 (BMI exposure of dam quantities and external operation), §132 (extension of the dam operating rules)
- [test/damops](../../damops/en/README.md) (operating rules), [test/bmi_vars](../../bmi_vars/en/README.md) (feature-dependent variables), [test/bmi_nest](../../bmi_nest/en/README.md) (grids of a nested system)
