# test/volcano — Voellmy uniform flow and constant-yield-stress run-out in the equivalent-fluid mode

> English mirror of test/volcano/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This is a test of the equivalent fluid that exchanges no sediment with the bed (`f_debris = 1`, `f_dbed = 0`), the
setting used for rough estimates of pyroclastic flows and debris avalanches. Configuration 1 compares the Voellmy
uniform-flow depth on a uniform slope with the analytic solution; configuration 2 checks the run-out, deposition and
stopping of a mass with a constant yield stress $`\tau_y`$ against conservation laws and qualitative conditions. The
formulas are in [Mixture flows](../../../docs/en/users_guide/massflow.md) §2.

In configuration 1 (with the default 8 directions) the mean over the measurement window matches the analytic solution
to a relative 3.7e-5, and the water and solid ledgers close within 1.2e-11 m·cell. In configuration 2 the solid ledger
closes within 2e-11 m·cell and 99.4 % of the released solids are fixed to the bed by 90 s. The mass stops mostly on the
slope; the deposit placed on the flat beyond the slope break is 3.8 % of the total. Configuration 2 has no analytic
solution.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: long section and plan of configuration 1, plan and long section of configuration 2](figs/setup.webp)

**Figure 1** Setup. (a) Long section of configuration 1. The mixture enters at the west end of a uniform slope. The
east edge is a wall, so the flow ponds at the east end. (b) Plan of configuration 1: a strip 8 m wide with the
default 8 directions. (c) Plan of configuration 2. A failure depth of 2 m is given on 66 cells of a slope
with gradient 0.4 and is fluidised at t = 1 s. East of x = 30 m the ground is flat. (d) Long section of
configuration 2 along the middle row of the release. The fluidised mass becomes a mixture of water $`\lambda D`$ and
solids $`(1-\lambda)D`$.

| Item | Configuration 1: Voellmy uniform flow (`param.txt`) | Configuration 2: τ_y run-out (`param_ty.txt`) |
|---|---|---|
| Domain | 150 m × 8 m (150 × 8 cells, Δx = 1 m) | 60 m × 20 m (60 × 20 cells, Δx = 1 m) |
| Terrain | uniform slope tanθ = 0.2, z = 0.1 m at the east end (`make_init.py z`) | `slope_break`: slope tanθ = 0.4, flat (z = 0) from x = 30 m |
| Supply | segment inflow on the 8 west cells: water Q = 4 m³/s, sediment-to-water volume ratio cs = 0.8; unit mixture discharge q_m = 4 × 1.8 / 8 = 0.9 m²/s | failure depth D = 2 m (66 cells, i = 5–15, j = 8–13; `make_init.py db`) fluidised at t = 1 s (`fn_dbinit`, `db_relsat = 1`) |
| Resistance law | Voellmy (`f_dbres = 4`) μ = 0.1, ξ = 200 m/s² | constant yield stress (`f_dbres = 5`) τ_y = 4000 Pa with Manning n = 0.03 |
| Stopping | none | slow sediment fixed to the bed (`f_dbstop = 1`, `db_vstop` = `db_wstop` = 0.05 m/s) |
| Neighbours | default (8 directions) | same |
| Steep-slope correction | `f_gravity_correction = 2` (default) | same |
| Boundaries | walls on the north, south and east edges | walls on all four edges |
| Porosity | λ = 0.4 (C* = 0.6) | same |
| Run time | dt = 0.02 s, 120 s | dt = 0.02 s, 90 s |
| Output | final state `save/state.dat` | final state `save_ty/state.dat` |

| Configuration | What is checked | Items judged |
|---|---|---|
| 1 | analytic uniform-flow depth, uniformity of the flow, concentration, water and solid ledgers | 1, 2, 3 |
| 2 | solid ledger, lowering of the release and arrival on the flat, stopping | 1, 2, 3 |

## Theory

**Equivalent fluid.** With `f_dbed = 0` there is no exchange with the bed, and the water $`h`$ and the sediment
thickness $`h_s`$ move with the same velocity. The depth, concentration and density of the mixture are as follows
(default `fluv_sgrav` $`s = 1.65`$).

```math
h_t = h + h_s,
\qquad
C = \frac{h_s}{h + h_s},
\qquad
\frac{\rho_m}{\rho} = 1 + sC
```

The sediment of the segment inflow is given as a volume ratio $`c_s`$ to the water, so the mixture enters with a
concentration of $`c_s/(1+c_s) = 0.444`$. Without exchange it keeps this concentration. In a closed domain the
amounts of water and solids are each conserved (sums over the cells; the cell area is 1 m², hence the unit m·cell).

```math
\sum h = Q\,t_t,
\qquad
\sum h_s + (1-\lambda)\sum (z - z_0) = c_s\,Q\,t_t
```

**Voellmy uniform flow (configuration 1).** The resisting deceleration is the sum of a yield term and a term in the
square of the velocity[^voellmy55]. With the default `f_gravity_correction = 2`, the resistance is evaluated with the
speed along the slope $`V_s`$ and the thickness normal to the bed. Uniform flow on a uniform slope then follows the
along-slope equation used by RAMMS[^christen10].

```math
V_s^2 = \xi\,h_t\cos\theta\,(\sin\theta - \mu\cos\theta)
```

Written with the horizontal velocity $`V`$ and the vertical depth $`h_t`$, the velocity-squared term carries a factor
$`1/\cos^4\theta`$, and the unit discharge $`q_m = V h_t`$ fixes the uniform-flow depth. $`g_e = g\cos^2\theta`$ is
the effective gravity on steep slopes[^ni19].

```math
g_e\tan\theta = g_e\,\mu + \frac{g_e\,V^2}{\xi\cos^4\theta\;h_t}
\quad\Longrightarrow\quad
h_{\mathrm{ana}} = \left(\frac{q_m^2}{\xi\cos^4\theta\,(\tan\theta - \mu)}\right)^{1/3}
```

With the values of this test, $`h_{\mathrm{ana}} = 0.3525`$ m and $`V = 2.553`$ m/s ($`V_s = 2.604`$ m/s). The
horizontal form of `f_gravity_correction` 0 and 1 (without $`\cos^4\theta`$) gives 0.3434 m, and the ratio of the two
is $`(1+\tan^2\theta)^{2/3} = 1.0265`$. The tolerance of 1 % is narrow enough to tell this 2.65 % difference apart.
The flow is supercritical (Froude number $`V/\sqrt{g_e h_t} = 1.40`$), and nothing downstream affects the flow
upstream.

**Constant yield stress (configuration 2).** A yield term inversely proportional to the depth, of the same form as in
VolcFlow[^kelfoun05], is combined with a Manning term.

```math
a_y = \frac{\tau_y}{\rho_m\,h_t}
```

Fluidisation turns the soil layer of failure depth $`D`$ into a mixture: $`h_s \mathrel{+}= (1-\lambda)D`$,
$`h \mathrel{+}= \lambda r_{\mathrm{sat}} D`$ and $`z \mathrel{-}= D`$
([Mixture flows](../../../docs/en/users_guide/massflow.md) §4). With $`r_{\mathrm{sat}} = 1`$, $`h_t = D = 2`$ m,
$`C = C_* = 0.6`$ and $`\rho_m = 1990`$ kg/m³. For the bed slope alone to move a layer parallel to the slope, the
driving $`g\sin\theta\cos\theta`$ must exceed $`a_y`$, which gives the smallest thickness that can move (from the rest
test, for flow along the steepest direction).

```math
h_y = \frac{\tau_y}{\rho_m\,g\sin\theta\cos\theta} = 0.59\ \mathrm{m}
\qquad (\tan\theta = 0.4,\ C = 0.6)
```

Stopping with `f_dbstop = 1` fixes the sediment above the equilibrium concentration to the bed at the rate
$`w_{\mathrm{stop}}`$ (`db_wstop`) in cells slower than $`v_{\mathrm{stop}}`$ (`db_vstop`). With `f_dbed = 0` the
equilibrium concentration is taken as 0, so all the sediment of slow cells goes to the bed (a numerical closure, not a
formula from the literature). There is no analytic solution for the run-out distance or the shape of the deposit, so
configuration 2 is judged by conservation laws and qualitative conditions.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_s`$, $`h_t`$ | water depth, sediment thickness, mixture depth | m |
| $`C`$, $`C_*`$ | volume concentration of the mixture, solid concentration of the deposit $`1-\lambda`$ | — |
| $`c_s`$ | sediment-to-water volume ratio of the segment inflow (0.8) | — |
| $`\rho`$, $`\rho_m`$ | densities of water and of the mixture | kg/m³ |
| $`s`$ | submerged specific gravity of the grains (1.65) | — |
| $`\lambda`$ | porosity of the deposit (0.4) | — |
| $`Q`$, $`t_t`$ | water discharge of the inflow (4), run time (120) | m³/s, s |
| $`q_m`$ | unit mixture discharge (0.9) | m²/s |
| $`V`$, $`V_s`$ | horizontal velocity, speed along the slope | m/s |
| $`\theta`$ | slope angle | — |
| $`\mu`$, $`\xi`$ | Voellmy friction coefficient (0.1) and turbulence coefficient (200) | —, m/s² |
| $`g`$, $`g_e`$ | gravitational acceleration, effective gravity $`g\cos^2\theta`$ | m/s² |
| $`\tau_y`$ | yield stress (4000) | Pa |
| $`a_y`$ | yield deceleration | m/s² |
| $`D`$, $`r_{\mathrm{sat}}`$ | failure depth (2), saturation of the mass (1) | m, — |
| $`h_y`$ | smallest thickness that the bed slope alone can move | m |
| $`z_0`$ | initial ground level | m |

## Pass criteria

`Check_volcano.py <save> voellmy|tauy` reads `state.dat` of the final state and judges each item with the inequalities
below. Sums run over all cells. A configuration passes when all of its items pass, and `Run.sh` passes when both do.

**Configuration 1, item 1: water ledger.** $`Q\,t_t = 480`$ m·cell.

```math
\left|\sum h - Q\,t_t\right| < 10^{-9}
```

**Configuration 1, item 2: solid ledger.** $`c_s\,Q\,t_t = 384`$ m·cell.

```math
\left|\sum h_s + (1-\lambda)\sum (z - z_0) - c_s\,Q\,t_t\right| < 10^{-9}
```

**Configuration 1, item 3: analytic solution, uniformity and concentration.** The measurement window is the 320 cells
(40 columns × 8 rows) whose cell centres lie in x = 60–100 m. $`\langle h_t\rangle`$ is their mean, $`\sigma`$ their
standard deviation, and $`C_w = \sum h_s / \sum h_t`$ the concentration of the window. The window avoids the
development just after the inflow and the pond at the east end.

```math
\frac{\lvert\langle h_t\rangle - h_{\mathrm{ana}}\rvert}{h_{\mathrm{ana}}} < 0.01,
\qquad
\frac{\sigma}{\langle h_t\rangle} < 0.05,
\qquad
\left|C_w - \frac{c_s}{1+c_s}\right| < 0.02
```

**Configuration 2, item 1: solid ledger.** Fluidisation and stopping both move solids between the bed and the flow.

```math
\left|\sum h_s + (1-\lambda)\sum (z - z_0)\right| < 10^{-9}
```

**Configuration 2, item 2: lowering of the release and arrival on the flat.** The left-hand side runs over the 66
release cells, the right-hand side over the cells with centres at x ≥ 30 m.

```math
\min_{\mathrm{release}} (z - z_0) < -1\ \mathrm{m},
\qquad
\max_{x \ge 30\,\mathrm{m}} (z - z_0) > 0.01\ \mathrm{m}
```

**Configuration 2, item 3: stopping.** The solids still in the flow are less than 3 tenths of the released solids,
$`(1-\lambda)D\,N = 79.2`$ m·cell ($`N = 66`$).

```math
\frac{\sum h_s}{(1-\lambda)\,D\,N} < 0.3
```

## Results

![Results of configuration 1: long profile of the depth, close-up, concentration and judged values](figs/voellmy.webp)

**Figure 2** State of configuration 1 at 120 s. (a) Mixture depth along the whole slope (mean of all rows). The pond at
the east end does not reach the window. (b) Close-up. The grey band is the tolerance of item 3 (analytic ±1 %); the
dashed line is the uniform-flow depth of the horizontal form of `f_gravity_correction` 0 and 1. (c) Concentration.
(d) Judged values divided by their limits (log scale; below 1 passes). The concentration deviation is smaller than the
left end of the axis and is shown at the left end.

![Results of configuration 2: terrain change, remaining sediment, long section and judged values](figs/tauy.webp)

**Figure 3** State of configuration 2 at 90 s. (a) Terrain change (red: deposit, blue: lowering; dotted box: release;
dashed line: slope break). (b) Sediment still in the flow, $`h_s`$. (c) Long section along the 2 middle rows of the
release (mean). (d) Judged values divided by their limits. Item 2 is plotted as $`1/\lvert\min (z-z_0)\rvert`$ and
$`0.01/\max (z-z_0)`$; both pass below 1.

| Configuration, item | Computed | Tolerance | Verdict |
|---|---|---|---|
| 1, item 1 water ledger | −1.1e-11 m·cell | 1e-9 | pass |
| 1, item 2 solid ledger | −8.1e-12 m·cell | 1e-9 | pass |
| 1, item 3 window mean | 0.352499 m (analytic 0.352512 m, relative 3.7e-5) | 1 % | pass |
| 1, item 3 coefficient of variation | 9.8e-5 (row means 0.352492–0.352511 m) | 0.05 | pass |
| 1, item 3 concentration | 0.444 (deviation 2e-15) | 0.02 | pass |
| 2, item 1 solid ledger | 1.5e-11 m·cell | 1e-9 | pass |
| 2, item 2 largest lowering of the release | −1.587 m | < −1 m | pass |
| 2, item 2 largest deposit on the flat | 0.442 m (x = 30.5 m) | > 0.01 m | pass |
| 2, item 3 fraction of solids left | 0.0056 (the log prints 0.006) | 0.3 | pass |

- In configuration 1 the depth oscillates about the analytic value right after the inflow (+1.1 % at x = 1.5 m, and
  the minimum 0.3459 m, −1.9 %, at x = 3.5 m), and stays within 0.1 % of it from x = 11.5 m to 116.5 m. The window
  means of the 8 rows are 0.352492–0.352511 m; the rows differ by 0.005 % of the analytic value.
  - The wall at the east end makes the flow pond there: east of x = 117.5 m the depth exceeds the analytic value by
    more than 1 %, reaching 3.64 m at the east end.
  - The concentration stays at the inflow value 0.444. Only the easternmost column has 0.430–0.434.
- In configuration 1, although `f_dbed = 0`, the ground rises by about 1 mm in 1194 of the 1200 cells (maximum
  1.27 mm, 0.63 m·cell of solids, 0.17 % of the solids that entered). The solid ledger closes with this included.
  The step that returns the sediment of dry cells (h ≤ `dd` = 1 mm) to the bed also acts with `f_dbed = 0`, and the
  largest thickness it can place, 0.8 × 1 mm / 0.6 = 1.33 mm, is larger than the observed maximum. When it was placed
  has not been checked.
- In configuration 2 the release is lowered by 1.01 m on average and 1.587 m at most. The largest deposit is 0.710 m
  just below the release (x = 15.5 m), and most of the deposit lies on the slope (Figure 3 (c)).
  - Of the deposit volume (the sum of the ground rise), 65.6 m³, the flat holds 2.52 m³ (3.8 %). The deposit on the
    flat is 0.442 m in its first column (x = 30.5 m) and 0.088 m in the next, and a few mm beyond.
- At 90 s, 99.4 % of the sediment is fixed to the bed. The sediment left in the flow is a thin layer of at most
  4.0 mm, with 408 cells above 0.1 mm (x = 13.5–51.5 m) (Figure 3 (b)). All of the released water, 52.8 m·cell,
  remains and still flows (largest velocity 0.85 m/s at 90 s, from the log).
- The limits of items 2 and 3 of configuration 2 are loose (a deposit of 1 cm for arrival, 3 tenths for stopping), and
  neither the run-out distance nor the shape of the deposit is judged.

## Limitations

- Configuration 1 covers only one-dimensional uniform flow on a uniform slope. The Voellmy law on curved terrain is
  tested in [test/curvature](../../curvature/en/README.md), and the five resistance laws with corrections 1 and 2 on a
  30° slope in [test/dbslope](../../dbslope/en/README.md).
- Configuration 1 is compared with the default 8 directions; the 4-neighbour path (`p_diagratio = 0`) is tested by
  [test/curvature](../../curvature/en/README.md). In a calculation not included in Run.sh, configuration 1 run
  serially with 4 neighbours gives a window mean of 0.352511 m (−2.3e-6 from the analytic solution) and row means of
  0.352509–0.352515 m, and passes items 1–3.
- Configuration 2 has no analytic solution; the run-out distance, the deposit thickness and the stopping time are not
  compared with any reference. Items 2 and 3 are loose conditions that only show that run-out, arrival and stopping
  happened.
- The water of configuration 2 is not judged (the released water still flows at 90 s). Entrainment along the path
  (`f_dbed = 4`) is tested in [test/avalanche](../../avalanche/en/README.md).
- The MPI band decomposition needs at least 2 rows per rank, so configuration 1 is 8 rows wide (developer.md §28.8).
- The runout and deposition of configuration 2 are sensitive to rounding. With an `-Ofast` build (`OPT = fast` in
  `make.inc`), the largest deposit on the flat is 0.438 m (0.442 m with the default build), the thickest sediment left in
  the flow at 90 s 5.2 mm (4.0 mm) and the largest velocity at 90 s 0.89 m/s (0.85 m/s). The criteria pass with both
  builds.

## How to run

```
make
./Run.sh            # serial (two runs, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2)
python3 Fig.py      # Figures 1–3 into figs/ (python3 Fig.py en writes the English ones into en/figs/)
```

There is no comparison with a reference. `Check_volcano.py` decides pass or fail. `Run.sh` copies the final states to
`save_serial/` and `save_ty_serial/`, and `Run_MPI.sh` compares the MPI `save/state.dat` and `save_ty/state.dat` byte
for byte with these serial results (in the default build a mismatch fails the run; in a `make OPT=fast` build it only
warns; developer.md §172.2).

| File | Contents |
|---|---|
| `param.txt` | configuration 1 (Voellmy uniform flow) |
| `param_ty.txt` | configuration 2 (τ_y run-out) |
| `make_init.py` | `z`: uniform slope `zinit.txt`; `db`: failure-depth map `dbinit.txt` |
| `Run.sh`, `Run_MPI.sh` | input generation, the two runs, the check |
| `Check_volcano.py` | the criteria (items 1–3 of configurations 1 and 2); holds its constants in pairs with `param*.txt` and `make_init.py` |
| `Fig.py` | Figures 1–3 (uses the constants and the reader of `Check_volcano.py`) |
| `save/`, `save_ty/` | `state.dat` of the final states (used by the check and the figures) |
| `result/` | output; both runs write to the same directory, so the output of configuration 2, which runs second, remains |

## Related documents

- [Mixture flows](../../../docs/en/users_guide/massflow.md) §2 (resistance laws and stopping), §4 (instantaneous
  fluidisation)
- [Applications of sediment and landform change](../../../docs/en/users_guide/geomorph_applications.md) §3 — setting
  up the equivalent fluid for volcanic flows
- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.3 — uniform flow with corrections 1
  and 2
- developer.md §28.8 (equivalent-fluid mode), §101 (evaluating the mixture-flow resistance laws along the slope),
  §28.11 (the yield stop test)
- [test/curvature](../../curvature/en/README.md), [test/dbslope](../../dbslope/en/README.md),
  [test/avalanche](../../avalanche/en/README.md)

## References

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^christen10]: Christen, M., Kowalski, J. and Bartelt, P. (2010): RAMMS: Numerical simulation of dense snow avalanches in three-dimensional terrain. *Cold Reg. Sci. Technol.*, 63, 1–14.
[^ni19]: Ni, Y., Cao, Z. and Liu, Q. (2019): Mathematical modeling of shallow-water flows on steep slopes. *J. Hydrol. Hydromech.*, 67(3), 252–259. doi:10.2478/johh-2019-0012. (effective gravity $`g\cos^2\theta`$ on steep slopes)
[^kelfoun05]: Kelfoun, K. and Druitt, T. H. (2005): Numerical modeling of the emplacement of Socompa rock avalanche, Chile. *J. Geophys. Res.*, 110, B12202. (VolcFlow)
