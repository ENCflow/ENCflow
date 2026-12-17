# test/dbonset — check that rest and onset of motion under the yield, the steep-slope gravity correction and the slope of the slope-stability test do not depend on the slope direction

> English mirror of test/dbonset/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks that, under the yield of the mixture flow (`f_debris = 1` of `&list_geomorph`; debris flows,
avalanches, pyroclastic flows and the like) with the Coulomb friction of `f_dbres = 1`, a layer laid over the whole
of a uniform slope stays at rest if the slope $`G`$ is smaller than the yield slope $`\mu`$, and otherwise slides
following the analytical solution of a rigid sliding block, $`V = g_e(G-\mu)t`$, for every combination of the
downslope direction (0°, 22.5° and 45° from the x axis of the grid) and the 8- or 4-neighbour stencil. On the same
slopes it also checks that the effective gravity of the steep-slope gravity correction, $`g_e = g\cos^2\theta`$, and
the steepest slope (D∞) used for the safety factor of the slope-stability test do not depend on the direction.
Pass or fail is decided by the self-check `Check_dbonset.py`, not by comparison with a reference. The explanation
is in the users guide: [mixture flows](../../../docs/en/users_guide/massflow.md) §2 (rest and onset of motion),
§3 (steepest slope) and §4 (slope-stability test), and [the steep-slope gravity
correction](../../../docs/en/users_guide/steep_slope.md).

The 12 runs with a slope of 0.9 times the yield slope all stay at rest. In the 24 runs at 1.1 and 1.3 times, the
interior speed is 0.9965–1.0017 times the analytical solution, and the differences between directions and stencils
are within the output precision (0.0001 m/s). In all 9 safety-factor runs every interior cell equals
$`\tan\phi_s/G`$ to the output precision.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of a uniform slope 60 m square enclosed by walls with the checked interiors, the edges of the 8- and 4-neighbour stencils, and a section along the slope with the layer, drive and yield](figs/setup.webp)

**Figure 1** (a) Plan. A uniform slope enclosed by walls on all four sides; the contours are the elevation of the
run with slope 1.1 $`\mu`$ and downslope direction 22.5°. The arrows are the three downslope directions, the pale
yellow area is the interior used for the flow checks (18 m or more from the walls, 24 × 24 cells), and the dotted
line is the interior used for the safety-factor check (58 × 58 cells without the edge row). (b) The edges of a cell.
A downslope direction of 22.5° is neither parallel nor normal to any edge of either stencil. (c) Section along the
slope. The drive of the slope $`g_e G`$ and the yield at the bed $`a_y = g_e\mu`$ act on a layer 1 m thick.

| Item | Value |
|---|---|
| Domain and grid | 60 m × 60 m, 60 × 60 cells (Δx = 1 m). 8 neighbours (`p_diagratio = 0.5857864376`) and 4 neighbours (`p_diagratio = 0`) |
| Terrain | A uniform slope $`z = 100 - G\,(x\cos\theta + y\sin\theta)`$. Slope $`G`$ = 0.9, 1.1 and 1.3 $`\mu`$, downslope direction $`\theta`$ = 0°, 22.5° and 45° (`make_init.py` writes `d_<slope>/z.txt`) |
| Boundaries | Walls on all four sides (closed boundaries) |
| Layer | A failure depth $`D`$ = 1 m over the whole area (`fn_dbinit`). `db_reltime = 0` fluidizes it at the start and `db_relsat = 1` fills the pores with water (mixture concentration $`C = C_*`$ = 0.6; water 0.4 m, sediment 0.6 m) |
| Flow law | `f_dbed = 0` (no exchange with the bed; $`C`$ is kept), `f_dbres = 1` (`db_phi = 35`°, $`s`$ = 1.65), Manning roughness 0.01, `f_dbstop = 0`, `db_vstop = 0.05` m/s |
| Gravity correction | `f_gravity_correction = 0` (none) and 1 (effective gravity $`g\cos^2\theta`$; names end in `_gc`) |
| Time | dt = 0.0005 s, 2 s. Output at 0 s and 2 s (u, v, Hs and so on); the final state is saved to `save_<case>/state.dat` |
| Safety-factor runs | On the same slopes (8 neighbours): `f_slide = 2` (evaluation only, no fluidization), `slide_c = 0`, `slide_phi = 30`°, no groundwater, soil depth 1 m (`sd.txt`). No layer is laid and nothing flows. dt = 0.1 s, 1 s. The safety factor is written out (`f_out_fs = 1`) |

| Group | Name (example) | Number | Difference | Checks |
|---|---|---|---|---|
| Yield, no correction | `r1p1_t22p5_n8` (1.1 $`\mu`$, 22.5°, 8 neighbours) | 18 | $`G`$ 3 × $`\theta`$ 3 × stencil 2, `f_gravity_correction = 0` | (1)–(4) |
| Yield, correction | `r1p1_t22p5_n8_gc` | 18 | the same set with `f_gravity_correction = 1` | (1)–(4) |
| Safety factor | `r1p1_t22p5_fs` | 9 | $`G`$ 3 × $`\theta`$ 3, `f_slide = 2` | (5) |

## Theory

**Rigid sliding block.** Away from the walls the layer is uniform, with no depth gradient and no advection, so it
slides down the slope as one body. The equation for the downslope speed $`V`$ and its solution from rest are

```math
\frac{dV}{dt} = g_e\,G - a_y,\qquad a_y = g_e\,\mu,\qquad \mu = \tan\phi\,\frac{sC}{1+sC}
```

```math
V(t) = \begin{cases} 0 & (G \le \mu) \\ g_e\,(G-\mu)\,t & (G > \mu) \end{cases}
```

where $`g_e`$ is $`g`$ without the correction (`f_gravity_correction = 0`) and $`g\cos^2\theta = g/(1+G^2)`$ with it
(= 1). $`a_y`$ is the deceleration of the Coulomb friction at the bed due to the submerged weight of the solids. With
$`\phi`$ = 35°, $`s`$ = 1.65 and $`C`$ = 0.6, $`\mu`$ = 0.3483, and the speed after 2 s is 0.6828 m/s (1.1 $`\mu`$)
and 2.0483 m/s (1.3 $`\mu`$) without the correction, and 0.5953 m/s and 1.6997 m/s with it. Because the same
$`g_e`$ multiplies both the drive and the yield, the threshold $`G = \mu`$ between rest and onset does not depend on
the correction. The Manning resistance $`g n^2 V^2/h_t^{4/3}`$ is not in the analytical solution (with roughness 0.01
it lowers the speed at 1.3 $`\mu`$ after 2 s by 0.14 %; see the results).

**The rest check and the grid direction.** On a slow edge (the mean speed of the two cells is below `db_vstop`) the
velocity is set to 0 if the magnitude of the drive is $`a_y`$ or less. The magnitude of the drive combines the drive
normal to the edge (advection and gravity; the edge difference) and the component of the flow-surface gradient (the
mean of the two cells) projected on the edge tangent. If only the normal drive were compared, an edge at angle
$`\alpha`$ to the downslope direction would see a drive of only $`g_e G\cos\alpha`$, oblique edges would be stopped
even with $`G > \mu`$, and the onset would change with the slope direction and the stencil (developer.md §28.16).
This check tells the two apart.

**Direction of the effective gravity.** The $`\cos^2\theta`$ of the correction is a field quantity of the
inclination $`\theta`$ of the ground (the steepest slope); on an edge, $`\tan^2\theta`$ is taken from the gradient
normal to the edge and the component of the mean ground gradient of the two cells projected on the edge tangent
([the steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.5 and §3.3). Taken from the
normal gradient alone, $`g_e`$ would come out too large on edges oblique to the slope (developer.md §91).

**Safety factor of the slope-stability test.** With cohesion $`c'`$ = 0 and no groundwater ($`h_w`$ = 0), the
safety factor of an infinite slope is

```math
F_s = \frac{c' + (\gamma_t s_d - \gamma_w h_w)\cos^2\theta\,\tan\phi_s}{\gamma_t s_d\sin\theta\cos\theta}
    = \frac{\tan\phi_s}{\tan\theta}
```

$`\tan\theta`$ is the D∞[^tarboton97] steepest slope (the largest in-plane downslope gradient of the 8 triangular
facets made by the cell, one axial neighbour and the diagonal neighbour next to it), which is $`\tan\theta = G`$ on a
plane in any direction. With $`\phi_s`$ = 30°, $`F_s`$ = 1.8416 (0.9 $`\mu`$), 1.5067 (1.1 $`\mu`$) and 1.2749
(1.3 $`\mu`$). If the steepest slope were taken as the maximum of the 8 directional gradients, it would be
$`G\cos 22.5°`$ at 22.5°, and $`F_s`$ would come out 8.2 % (= 1/cos 22.5° − 1) too large (developer.md §92).

**Semi-implicit yield and the time step.** The yield enters the denominator of the update of the edge velocity
(written without the Manning and other terms):

```math
u^{n+1} = \frac{u^n + \Delta t\,F^n}{1 + \Delta t\,a_y/\max(\lvert\mathbf{V}^n\rvert,\ v_v)}
```

$`F`$ is the drive of advection and gravity and $`v_v`$ is the lower limit of the friction speed, `vv` (default
0.01 m/s). While the layer accelerates, $`\lvert\mathbf{V}^n\rvert`$ in the denominator is smaller than the new
speed, so the friction acts too strongly (a delay proportional to the time step); right after the onset, while
$`\lvert\mathbf{V}\rvert < v_v`$, it acts too weakly (too fast). Both are discretization errors absent from the
analytical solution, and with dt = 0.0005 s their sum is well below the tolerance (see the results).

| Symbol | Meaning | Unit |
|---|---|---|
| $`G`$ | slope (steepest slope $`\tan\theta`$) | — |
| $`\theta`$ | inclination of the ground (the angle in a run name is the downslope azimuth, a different thing) | rad |
| $`\mu`$ | yield slope $`a_y/g_e`$ | — |
| $`a_y`$ | yield deceleration | m/s² |
| $`g`$, $`g_e`$ | gravitational acceleration (9.8), effective gravity | m/s² |
| $`\phi`$, $`s`$, $`C`$ | internal friction angle (35°), submerged specific gravity of the grains (1.65), mixture concentration (0.6) | —, —, — |
| $`V`$, $`T`$ | downslope speed, time of the check (2 s) | m/s, s |
| $`F_s`$, $`\phi_s`$ | safety factor, shear resistance angle (30°) | —, ° |
| $`c'`$, $`\gamma_t`$, $`\gamma_w`$, $`s_d`$, $`h_w`$ | effective cohesion, unit weight of the soil, unit weight of water, soil depth, groundwater thickness | Pa, N/m³, N/m³, m, m |
| $`v_v`$ | lower limit of the friction speed (`vv`) | m/s |

## Pass criteria

`Check_dbonset.py` judges (1)–(4) from the velocities of the interior at a distance of MARGIN = 18 m or more from
the walls (24 × 24 cells) in the last output (`u0001.txt`, `v0001.txt`) of each yield run, and (5) from the interior without
the edge row (FS_MARGIN = 1 m; 58 × 58 cells) of the last output (`Fs0001.txt`) of each safety-factor run. The speed
$`\lvert\mathbf{V}\rvert`$ is $`\sqrt{u^2+v^2}`$ of each cell, $`\bar V`$ is the interior mean and
$`V_{ref} = g_e(G-\mu)T`$.

**1. Rest** (the 12 runs with $`G = 0.9\mu`$). The largest interior speed is 0.

```math
\max \lvert\mathbf{V}\rvert = 0
```

**2. Speed** (the 24 runs with $`G = 1.1\mu`$ and $`1.3\mu`$; also for 3 and 4). The mean interior speed is within
1.5 % of the analytical solution.

```math
\left\lvert \frac{\bar V}{V_{ref}} - 1 \right\rvert \le 0.015
```

**3. Uniformity**. The whole layer slides as one body.

```math
\frac{\max\lvert\mathbf{V}\rvert - \min\lvert\mathbf{V}\rvert}{\bar V} \le 0.01
```

**4. Direction**. The direction of the mean interior velocity, $`\mathrm{atan2}(-\bar v, \bar u)`$ (v in the output
is positive southward), is within 0.5° of the downslope direction $`\theta`$.

**5. Safety factor** (9 runs). The smallest $`F_{s,\min}`$ and largest $`F_{s,\max}`$ interior safety factors are
within 0.1 % of $`\tan\phi_s/G`$.

```math
\max\left(\left\lvert \frac{F_{s,\min}}{\tan\phi_s/G} - 1 \right\rvert,\ \left\lvert \frac{F_{s,\max}}{\tan\phi_s/G} - 1 \right\rvert\right) \le 10^{-3}
```

The output is printed with 4 decimals, and the tolerances are large enough for that precision. If all hold, the
script prints `=== dbonset PASS ===` and exits with code 0.

## Results

![Results: interior speed after 2 s against the analytical solution, deviation from it with the tolerance, the speed field with the checked interior, and the deviation of the safety factor with the tolerance](figs/result.webp)

**Figure 2** (a) Mean interior speed after 2 s and the analytical solution of a rigid sliding block. Each point holds
6 runs (3 directions × 2 stencils) on top of each other. (b) Deviation from the analytical solution (check (2)) and
the tolerance ±1.5 % (grey). (c) Speed after 2 s for 1.3 $`\mu`$, 22.5°, 8 neighbours. The disturbance at the walls
does not reach the checked interior (black frame). (d) Deviation of the smallest and largest interior safety factors
from $`\tan\phi_s/G`$ (check (5)) and the tolerance ±0.1 %.

| Group | $`G/\mu`$ | $`V_{ref}`$ (m/s) | $`\bar V`$ (m/s) | $`\bar V/V_{ref}`$ | Direction error | Uniformity |
|---|---|---|---|---|---|---|
| No correction and correction | 0.9 | 0 | 0 (largest interior speed 0 in all 12 runs) | — | — | — |
| No correction | 1.1 | 0.6828 | 0.6825 | 0.9996 | < 0.005° | ≤ 1.5 × 10⁻⁴ |
| No correction | 1.3 | 2.0483 | 2.0411–2.0412 | 0.9965 | < 0.005° | ≤ 4.9 × 10⁻⁵ |
| Correction | 1.1 | 0.5953 | 0.5963–0.5964 | 1.0016–1.0017 | < 0.005° | 0 |
| Correction | 1.3 | 1.6997 | 1.6957–1.6958 | 0.9976–0.9977 | < 0.005° | 0 |

| $`G/\mu`$ | $`\tan\phi_s/G`$ | Interior $`F_s`$ (0°, 22.5°, 45°) |
|---|---|---|
| 0.9 | 1.8416 | 1.8416 (every cell in all 3 runs) |
| 1.1 | 1.5067 | 1.5067 (likewise) |
| 1.3 | 1.2749 | 1.2749 (likewise) |

- **Independent of direction and stencil.** Speed, direction and uniformity agree to the output precision
  (0.0001 m/s) over the 3 downslope directions and the 2 stencils. The range of $`\bar V`$ in the table (0.0001 m/s)
  is the difference between the 45° runs and the 0° and 22.5° runs. $`\bar V/V_{ref}`$ is the ratio of the mean of
  the speeds computed from u and v of each interior cell (the printed values) to the analytical solution.
- **Deviation from the analytical solution.** Without the correction it is −0.04 % (1.1 $`\mu`$) and −0.35 %
  (1.3 $`\mu`$), with it +0.16 to 0.17 % and −0.23 to 0.24 %, a quarter of the tolerance of 1.5 % or less. Its
  make-up was confirmed by runs with other time steps and other lower limits `vv` of the friction speed (not in
  Run.sh; table below). For 1.1 $`\mu`$, 0°, 8 neighbours without the correction, the ratio is smaller for larger time
  steps and larger for larger `vv`, and the 0.9996 at dt = 0.0005 s and `vv` = 0.01 m/s includes the cancellation of
  the two errors of the theory section (delay and too fast). With roughness 0.001 instead of 0.01, the ratio at
  1.3 $`\mu`$ goes from 0.9965 to 0.9979 (the Manning resistance accounts for 0.14 %).

| Time step dt (s) | 0.01 | 0.002 | 0.001 | 0.0005 | 0.00025 | 0.0005 | 0.0005 | 0.00025 |
|---|---|---|---|---|---|---|---|---|
| `vv` (m/s) | 0.01 | 0.01 | 0.01 | 0.01 | 0.01 | 0.005 | 0.02 | 0.005 |
| $`\bar V/V_{ref}`$ (1.1 $`\mu`$, no correction) | 0.800 | 0.967 | 0.989 | 0.9996 | 1.005 | 0.992 | 1.012 | 0.999 |

  In the same runs, 1.1 $`\mu`$ with the correction gives 1.007 at dt = 0.00025 s, and 1.3 $`\mu`$ gives 0.9989
  without and 1.0000 with the correction. With the time steps of ordinary runs (of the order of 0.01 s), the onset
  is delayed by about as much as in this table.
- **Disturbance at the walls.** At the walls the layer is pushed against them (downstream), pulls away from them
  (upstream) and flows along them (sides), which disturbs the flow. The cells whose speed differs from the interior
  mean by 0.1 % or more reach up to 15.5 m from the walls after 2 s (1.1 $`\mu`$, 0°). The checked interior (18 m or
  more from the walls) lies inside that.
- **Safety factor at the walls.** In the edge row left out of the check, the neighbours beyond the closed walls are
  not candidates for the gradient, so only the component along the downslope wall remains and the safety factor
  comes out larger (1.1 $`\mu`$, 22.5°: north row 1.6309, east column 3.9373; 45°: 2.1308). Cells with no downslope
  candidate at all (the east column at 0°, the north-east corner at 22.5° and 45°) are −1 (not evaluated).

## Limitations

- Only the rigid sliding of a uniform layer on a uniform slope is checked. Changes of the layer thickness, curved
  terrain and the process of stopping and depositing (`f_dbstop`) are not (the uniform flow of the resistance laws is
  in [test/dbslope](../../dbslope/en/README.md), the grid dependence of a fan in
  [examples/debris_fan](../../../examples/debris_fan/en/README.md)).
- The analytical solution contains neither the Manning resistance nor the discretization errors of the
  semi-implicit yield. Because the agreement at dt = 0.0005 s includes the cancellation of two errors, other time
  steps deviate more from the analytical solution (table of the results; 20 % slow at dt = 0.01 s).
- Of the gravity corrections only 1 (effective gravity alone) is checked. The default 2 (which adds the factors of
  the resistance along the slope) is checked by [test/slopefric](../../slopefric/en/README.md) and test/dbslope.
- The safety factor is checked only on planes with $`c'`$ = 0 and no groundwater. The terms of cohesion,
  groundwater and seepage force and the D∞ approximation on curved slopes are not checked. The edge row is not
  checked.
- The check is made at the single time of 2 s; the time evolution (speed growing in proportion to time) is not
  checked.

## How to run

```bash
make
./Run.sh          # generate inputs → run the 45 runs → Check_dbonset.py (table of values and PASS/FAIL). About 13 min or less with 1 thread
./Run_MPI.sh 2    # MPI (N ranks, default 2): run the 45 runs → Check_dbonset.py → compare state.dat with the serial runs
python3 Fig.py    # figures (figs/setup.webp, figs/result.webp; English version with python3 Fig.py en)
```

`Check_dbonset.py` decides pass or fail; there is no reference. `./Run.sh` copies each `save_<case>/` to
`save_<case>_serial/` after the run, and `./Run_MPI.sh` compares the MPI `save_<case>/state.dat` with it byte by byte
(in the default build a mismatch fails the run; in a `make OPT=fast` build it is only a warning and the exit code is the
verdict of `Check_dbonset.py`; developer.md §172.2).

| File | Contents |
|---|---|
| `make_init.py` | writes the inputs `d_<slope>/` of all runs (z.txt, dbinit.txt, sd.txt; shared with and without the gravity correction) and the settings `p_<case>.txt` (argument `list` prints the run names). Its constants pair with `Check_dbonset.py` |
| `Check_dbonset.py` | checks (1)–(5) (argument `table` also prints the table of values) |
| `Fig.py` | setup and result figures |
| `result_<case>/` | output (`u0001.txt`, `v0001.txt`, `Fs0001.txt` and so on) and `Log.txt` |
| `save_<case>/state.dat` | final state (`save_<case>_serial/` is the copy made by Run.sh) |
| `Screen.log` | screen output of all runs |

## Related documents

- [Mixture flows](../../../docs/en/users_guide/massflow.md) — the resistance laws `f_dbres` and rest and onset of motion (§2), the steepest slope (§3), the slope-stability test `f_slide` (§4)
- [The steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) — formulation of the effective gravity $`g\cos^2\theta`$ (§2) and its discretization (§3), the values of this check (§4)
- developer.md §28.16 (the rest check of the yield uses the magnitude of the drive), §28.11 (the slow-speed test uses the speed of the edge), §91 (the $`\cos^2\theta`$ of the gravity correction from the magnitude of the ground gradient), §92 (the steepest slope of the slope-stability test and others by D∞)
- A self-check of the same type: [test/curvature](../../curvature/en/README.md)
- Uniform flow of the resistance laws: [test/dbslope](../../dbslope/en/README.md)

## References

[^tarboton97]: Tarboton, D. G. (1997): A new method for the determination of flow directions and upslope areas in grid digital elevation models. *Water Resour. Res.*, 33(2), 309–319.
