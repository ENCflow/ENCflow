# test/bmi_nest — A nested system handled as one model through BMI: the values of each grid match the identity and the stand-alone run

> English mirror of test/bmi_nest/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This acceptance test handles a nested computation (root and child) as a single component of
[BMI](../../../bmi/README.en.md#variables-and-grids-of-a-nested-system) and checks that the values of each grid can be read
and set through the grid id (grid 0 = root, grid 1 = child) and the variable names with `~grid1`. With 1:1 self-nesting (the
same property as [test/nest_identity](../../nest_identity/en/README.md)), the child interior is bit-identical to the same
cells of the root, and the two-way root is bit-identical to the stand-alone run. A wrong grid, a wrong row order or a shifted
position shows up mechanically as a mismatch of values. The test does not compare with an analytical solution. For nesting
itself see [Nesting](../../../docs/en/users_guide/nest.md).

The depth and speed of the child interior (13,225 cells) taken through BMI are bit-identical to the footprint on the root at
every one of the 160 steps (a check of how BMI addresses the grids), and the final depth and Log.txt of the root agree with
the stand-alone run (a check of the identity of the computation; in the Python nested run, the run with a same-value set
midway and the static-driver run). The band at the edge of the child differs from the root, by at most 0.2076 m in the output
files. bmi-tester (the CSDMS conformance test) is skipped where it is not installed.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: the two grids seen through BMI and the steps of Run.sh](figs/setup.webp)

**Figure 1** Grids and steps. (a) The two grids in BMI coordinates (origin = south-west corner, row 0 of `get2d` = south
edge) and the depth at t = 0. Grid 0 is a closed tank of 100 m square (walls on all four sides) with a cosine-shaped mound of
radius 15 m and height 1 m at the centre. Grid 1 is a 121 × 121 child lying cell on cell over parent cells 133..253; its
origin is 132 cells (34.2857 m) from the origin of the parent. The 3 cells at the edge of the child (outside the dashes) are
the band; they are replaced with the parent's values at the start of every step and are left out of the comparison. (b) The
steps of Run.sh. A, B and C are initialized in turn by `test_nest.py` in one process. The right of each row is what is
compared.

| Item | Value |
|---|---|
| Origin | `param.txt` of test/wave (`param_single.txt` differs only in the output directory) |
| Domain, grid (grid 0) | 100 m × 100 m, 385 × 385 cells (Δx = Δy = 100/385 = 0.2597 m) |
| Child (grid 1) | 121 × 121 cells. Child cell (1, 1) = parent cell (133, 133) (j counted from the north); ratio r = r_t = 1 (same Δx, Δt) |
| Band | 3 cells at the edge (the automatic value of `nest_nb = 0`; the stencil width of advection scheme 3) |
| Nesting | parent → child: water level and edge quantities (`nest_bc = 2`); child → parent: wet-aware average (`nest_fb = 2`; a copy for r = 1) |
| Terrain, roughness | Flat (z = 0), n = 0 |
| Boundaries | Walls on all four sides of the root |
| Initial state | Root: still water 1 m + mound (`f_user_routine = "wave_hump"`). Child: `hinit_child.txt` (A writes the footprint of the root depth at t = 0 with 17 digits) |
| Δt, duration | 0.05 s × 160 steps = 8 s |
| Output | H and E every 1 s, Log.txt every 0.5 s (for the root and the child each) |
| BMI variables | 12 outputs and 4 inputs per grid (24 and 8 in total). Child names end the object part with `~grid1` (e.g. `surface_water~grid1__depth`) |

| Run | Parameters | What it does | What is compared |
|---|---|---|---|
| A | `param_single.txt` | Stand-alone run through BMI, 160 steps | Baseline: final depth $`h_A`$ and Log.txt. Writes the initial depth of the child |
| B | `param_root.txt` (`nest.txt`, `param_child.txt`) | Nested run through BMI, 160 steps | Grid information, variable lists, misuse. Child interior = root footprint at every step. At the end root = A |
| C | `param_root.txt` | Re-initialize, same-value set at step 80 | At the end root = A |
| Static driver | `param_single.txt`, `param_root.txt` | Run to the end with `test_encflow_bmi` | Root Log.txt = stand-alone Log.txt |
| bmi-tester | `param_root.txt` and others | `check_bmi.sh` | Pass or fail of the conformance test (only when installed) |

## Theory

**What is compared.** Write the array of variable v on grid k taken with `get2d` as $`G_k(v)`$ (size
$`n_{yk} \times n_{xk}`$, row 0 = south). Child cell (1, 1) lies on parent cell $`(i_0, j_0)`$, and ENCflow counts j from
the north, so row r and column c of the child correspond to row $`r + r_0`$ and column $`c + c_0`$ of the root (counting
from 0).

```math
r_0 = n_{y0} - (j_0 - 1) - n_{y1} = 132, \qquad c_0 = i_0 - 1 = 132
```

With 1:1 self-nesting, a child cell outside the band does the same operations as the same cell of the root (next
paragraph), so the following should hold at every step.

```math
G_1(v)\left[r,\ c\right] = G_0(v)\left[r + r_0,\ c + c_0\right], \qquad n_b \le r < n_{y1} - n_b, \quad n_b \le c < n_{x1} - n_b, \quad v \in \left\{h,\ \lvert \boldsymbol{u} \rvert\right\}
```

For the grid information, the test checks that the origin of the child (its south-west corner) follows from the origin of the
root and the alignment.

```math
y_{0,1} = y_{0,0} + r_0\,\Delta y, \qquad x_{0,1} = x_{0,0} + c_0\,\Delta x \qquad \left(= 132 \times 0.2597\ \mathrm{m} = 34.2857\ \mathrm{m}\right)
```

**Why the child interior matches the root.** Within one root step ENCflow goes "one root step → replace the child band with
the parent's values at $`t^n`$ → one child step → replace the root footprint with the child interior (two-way)"
(`nest_advance` in src/m_main.f90). If the band width $`n_b`$ is at least the stencil width, the values read by one step of
the child interior are the values of the same cells of the root, so the results are bit-identical too. The two-way
replacement with r = 1 copies the same values, so the root follows the same sequence as the stand-alone run without nesting.
The argument of this identity and the rule for the band width are in the theory section of
[test/nest_identity](../../nest_identity/en/README.md).

**What the per-step comparison looks at.** With two-way nesting and r = 1, at the end of each root step the root footprint
is replaced with the values of the child interior (a copy). So the child interior and the root footprint taken through BMI
right after update agree by construction as long as BMI addresses the grids correctly. What this comparison finds is a wrong
grid, a wrong row order or a shifted footprint in BMI. Whether the child computes the same values as the root in its interior
is decided by whether the root agrees with the stand-alone run (the final depth and Log.txt), because the child values are
copied into the root at every step.

**When a set takes effect.** A BMI `set` keeps the values and applies them at the start of the next step of that grid, before
the physical processes ([bmi/README.en.md](../../../bmi/README.en.md#when-external-inputs-take-effect)). The start of the next
child step comes after the band has been replaced with the parent's values. When C sets the child depth to the same values,
the band cells go back to the child's own values at the time of the set instead of the parent's values just written
(Results).

**What it is compared with.** There is no analytical solution. The baseline is the stand-alone run of the same build (A and
the stand-alone run of the static driver), and every comparison is bit for bit.

| Symbol | Meaning | Unit |
|---|---|---|
| $`G_k(v)`$ | 2-D array of variable v on grid k (`get2d`; row 0 = south) | depends on the variable |
| $`n_{x0}, n_{y0}`$ | Number of root cells (385, 385) | — |
| $`n_{x1}, n_{y1}`$ | Number of child cells (121, 121) | — |
| $`i_0, j_0`$ | Parent cell on which child cell (1, 1) lies (133, 133; j counted from the north) | — |
| $`r_0, c_0`$ | Row and column offsets of the footprint (132, 132; counting from 0) | — |
| $`n_b`$ | Band width (3) | cells |
| $`x_{0,k}, y_{0,k}`$ | Origin of grid k (south-west corner) | m |
| $`\Delta x, \Delta y`$ | Grid spacing (0.2597) | m |
| $`h`$, $`\lvert \boldsymbol{u} \rvert`$ | Depth, flow speed (`surface_water_flow__speed`) | m, m/s |
| $`h_A`$ | Final depth of A | m |

## Pass criteria

Run.sh checks that the build is serial (`../Scripts/Check_mode.sh serial`), builds bmi/ (`make -s -C ../../bmi`), removes
`hinit_child.txt` and `result_*`, then performs 1 to 3 below in order and prints `=== bmi_nest PASS ===` when all pass. If
any fails it prints FAIL and ends with a non-zero code.

1. `python3 ../../bmi/python/test_nest.py` ends with 0. All its checks are exact (ULP 0).
   - A: `grids == [0]`, and no name carries `~grid`.
   - Grid information of B: `grids == [0, 1]`, shapes (385, 385) and (121, 121), child size 14,641, child spacing equal to the
     root's.
   - Variable lists of B: 24 outputs and 8 inputs, `surface_water~grid1__depth` among the outputs, `var_grid` returns grid 0
     and grid 1.
   - Misuse in B: get of `surface_water~grid2__depth` (no such grid), `surface_water~grid__depth` (no number) and
     `no_such__variable` raises BmiError; setting the child depth with an array of the root size raises ValueError or
     BmiError; setting a negative depth raises BmiError.
   - Every step of B (160 times): h and speed of the child interior agree with the root footprint by `np.array_equal` (the
     formula below).
   - End of B: the root depth agrees with $`h_A`$, and `result_root/Log.txt` agrees with `result_single/Log.txt` in every
     line.
   - C: at step 80 (t = 4.0 s) get the child depth and the root elevation and set the same arrays; the final root depth
     agrees with $`h_A`$ and Log.txt agrees with A in every line.
2. The static driver `../../bmi/test_encflow_bmi` ends with 0 for `param_single.txt` and `param_root.txt` (the driver's own
   checks: on every grid size = product of the shape and `nbytes` = 8 × size, misuse returns BMI_FAILURE, and at the end the
   largest absolute x component of velocity is at most $`1 + 10^{-12}`$ times the largest speed), and
   `cmp -s result_single/Log.txt result_root/Log.txt` reports identity.
3. When `bmi_tester` and `bmipy` can be imported, `../../bmi/python/check_bmi.sh param_root.txt nest.txt param_child.txt
   hinit_child.txt` ends with 0. Otherwise it prints `bmi-tester not installed; conformance test skipped` and skips (not
   counted in pass or fail).

**Per-step formula of B and the tolerance of the origin.** The comparison of the child interior (every step of B in item 1)
and the check of the origin (grid information of B in item 1) are as follows. Only the origin has a tolerance of
$`10^{-9}`$ m to allow for floating-point arithmetic.

```math
G_1(v)\left[n_b{:}\,n_{y1}-n_b,\ n_b{:}\,n_{x1}-n_b\right] \equiv G_0(v)\left[r_0+n_b{:}\,r_0+n_{y1}-n_b,\ c_0+n_b{:}\,c_0+n_{x1}-n_b\right], \qquad
\left\lvert y_{0,1} - \left(y_{0,0} + r_0 \Delta y\right) \right\rvert \le 10^{-9}, \quad \left\lvert x_{0,1} - \left(x_{0,0} + c_0 \Delta x\right) \right\rvert \le 10^{-9}
```

Here $`\equiv`$ means bit identity of all elements, and the index ranges are Python slices (the end excluded). The child band
(3 cells at the edge) is not compared. C compares only the root, not the child.

## Results

![Results: h_max in Log.txt, distribution of the difference between child and root, and the largest difference per output](figs/result.webp)

**Figure 2** What was compared (from the result files of the static-driver runs). (a) h_max in Log.txt (the maximum over each
0.5 s interval). The line is the stand-alone run, the circles the nested root and the squares the nested child. The root
agrees with the stand-alone run in every line. h_max of the child is the maximum over the child grid including the band, and
from t = 2.5 to 6.5 s it exceeds the maximum over the whole root (values of band cells). From t = 7 s the maximum of the root
lies outside the child, and the child value is smaller. (b) The depth difference between the child and the root footprint at
the output with the largest band difference (t = 5 s): the 16 × 16 cells of the north-west corner containing the cell of the
largest difference. Only the outermost cell differs; the interior is 0. (c) The largest difference per output: the child band
(line), the child interior (squares), and all cells of the root against the stand-alone run (×). H has 4 decimals, so the
resolution of the differences seen in the files is 1e-4 m (the criteria compare the values in memory bit for bit).

| What was checked | Value | Verdict |
|---|---|---|
| A: stand-alone run | t = 8.0 s, largest depth 1.208421 m. `hinit_child.txt` is 121 × 121 | baseline |
| B: grid information | `grids = [0, 1]`, (385, 385) and (121, 121), spacing 0.2597 m, child origin (34.2857, 34.2857) m | pass |
| B: variable lists | 24 outputs and 8 inputs, `surface_water~grid1__depth` on grid 1 | pass |
| B: misuse | all 5 raise an exception | pass |
| B: identity at every step | at all 160 steps, depth and speed of the 13,225 interior cells of the child = root footprint | pass |
| B: root = stand-alone | final depth bit-identical, the 18 lines of Log.txt agree | pass |
| C: same-value set | final root depth and Log.txt agree with the stand-alone run | pass |
| Static driver | root Log.txt = stand-alone Log.txt (`cmp`) | pass |
| bmi-tester | not installed in this environment; skipped | — |

- Everything passes, and Run.sh prints `=== bmi_nest PASS ===`.
- Not only Log.txt but all 25 result files of the root that have the same name as a file of the stand-alone run, including
  H, E, X, Z and FILENUMBER.csv, are byte-identical to it (`python3 Fig.py` counts them; Run.sh compares only Log.txt).
- The child band differs from the root. The largest difference seen in the output files is 0.2076 m (t = 5 s, the
  north-west corner cell); the difference gathers in the outermost cell, and the second and third cells differ by 1e-4 m or
  less. The band is replaced with the parent's values at the start of every step, so this difference does not enter the
  interior computation (the root agrees with the stand-alone run). h_max in the Log.txt of the child includes the band; its
  largest value from t = 2.5 s is 1.4455 m (t = 4.5 s; root 1.2205 m). The band replacement volume in the screen output is
  −3.0973E+02 m³ (sum) and 3.1541E+02 m³ (sum of absolute values).
- The child of C is not the same as the child of B. In the t = 4.5 s row of the child's Log.txt, h_max is 1.5360 m (B:
  1.4455 m) and Cn_max 0.8156 (B: 0.8107), and the sum of the band replacement volume becomes −3.1426E+02 m³. S at t = 4.5 s
  and the other rows are the same as in B. h_max and Cn_max in Log.txt are maxima over the display interval, so the
  difference lasts only a short time after the set. As in the theory section, the set of the child depth is applied after the
  band has been replaced, and for one step the band advances from the child's own values of the previous step. In a
  computation not included in Run.sh, a nested run with the same same-value set compared at every step gives a largest band
  difference of 0.3277 m at the step after the set (step 81; 0.2116 m without the set), and from step 82 on the values are
  back to those without the set. The child interior is copied into the root at every step, so the agreement of the root of C
  with the stand-alone run (the criterion) shows that this band difference did not enter the interior computation either.
  The criterion of C looks only at the root, so the band difference itself is not judged.
- The screen output of the static driver (`Screen_root.log`) also shows the shape, spacing and origin of the two grids and
  the grid of each of the 24 output variables.

## Limitations

- The test checks only that BMI tells the grids apart and that the results agree with the stand-alone run of the same build.
  It does not check physical accuracy ([test/wave](../../wave/en/README.md),
  [test/nest_identity](../../nest_identity/en/README.md), [examples/nest_reflect](../../../examples/nest_reflect/en/README.md)).
- The configuration is one child with ratio 1:1. The BMI of children with interpolation (ratio 3, 5, ...), of systems with
  two or more children, and of systems with grandchildren is not checked. Neither is the exposure of feature-dependent
  variables (groundwater, snow, ...) on child grids (single grid: [test/bmi_vars](../../bmi_vars/en/README.md)). Dams on child
  grids are not exposed through BMI ([bmi/README.en.md](../../../bmi/README.en.md)).
- The only sets checked are same-value sets of the child depth and the root elevation. Sets of different values (data
  assimilation, for example) and sets of precipitation and roughness are not checked. After a set of the child depth, the
  band cells advance for that step from the set values instead of the parent's values.
- Serial only (the shared library for Python is a serial build). The BMI of a nested system with MPI is checked with
  `test_encflow_bmi_mpi` ([bmi/README.en.md](../../../bmi/README.en.md)).
- bmi-tester runs only when it has been installed with pip. A pass in an environment without it does not include bmi-tester.
- A run through the shared library may not be bit-identical to a stand-alone run because of different compile conditions
  ([bmi/README.en.md](../../../bmi/README.en.md)). The comparisons of this test are made within the same shared library (A
  against B and C) and within the same static driver (stand-alone against nested).

## How to run

```
./Run.sh            # serial only: builds bmi/, test_nest.py, static driver, bmi-tester if installed; about 5 minutes or less
python3 Fig.py      # draw Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

There is no Makefile in the case directory (Run.sh calls `make -s -C ../../bmi`). To run bmi-tester, install it with
`pip install bmi-tester bmipy 'pytest<8' 'gimli.units==0.3.*'`. There is no comparison with a reference; pass or fail is
decided by the checks of `test_nest.py` and the `cmp` in Run.sh. There is no Run_MPI.sh. The test is not run in the per-push
CI (ci.yml); the nightly CI (the bmi job of nightly.yml) installs bmi-tester and runs `./Run.sh`.

| File | Contents |
|---|---|
| `Run.sh` | Builds, tests and compares in one go |
| `param_single.txt` | Stand-alone run (no nesting) |
| `param_root.txt`, `nest.txt`, `param_child.txt` | Root, grid list and child of the nest |
| `Fig.py` | Figures 1 and 2 |
| `hinit_child.txt` | Initial depth of the child written by A (Run.sh recreates it) |
| `result_single/`, `result_root/`, `result_child/` | Results of the static-driver runs (they overwrite the results of the test_nest.py runs) |
| `Screen_single.log`, `Screen_root.log` | Screen output of the static driver (grid information, variable lists) |
| `../../bmi/python/test_nest.py` | The body of the checks (A, B, C) |
| `../../bmi/test_bmi.f90` | Static driver `test_encflow_bmi` |
| `../../bmi/python/check_bmi.sh` | Runs bmi-tester |

## Related documents

- [BMI](../../../bmi/README.en.md) — variables and grids of a nested system, when external inputs take effect, array order
- [Nesting](../../../docs/en/users_guide/nest.md) — the section "Using it from BMI"
- developer.md §73 (multi-grid exposure through BMI: decisions and pitfalls on grid ids, qualified names and re-initialize)
- [test/nest_identity](../../nest_identity/en/README.md) (the argument of the 1:1 identity and its configurations),
  [test/nest_twin](../../nest_twin/en/README.md) (two instances in one process),
  [test/bmi_vars](../../bmi_vars/en/README.md), [test/bmi_dam](../../bmi_dam/en/README.md)
