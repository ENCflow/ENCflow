# test/curvature — Curvature term for a mixture flowing over a concave arc, against a steady 1-D solution

> English mirror of test/curvature/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The steady flow of a mixture over a concave circular arc of a slope is computed without and with the curvature term
(`f_dbcurv`), and the mixture depth averaged over all rows is compared with the numerical solution of a steady
one-dimensional ordinary differential equation (ODE). The curvature term adds the centrifugal acceleration due to the
terrain curvature to the load normal to the bed and so raises the yield friction
([Mixture flows](../../../docs/en/users_guide/massflow.md) §2).

On the straight slopes, the depth averaged over all rows matches the Voellmy uniform-flow depth within 0.5 % in both
configurations. On the arc, the window mean matches the ODE within 0.6 %, and the thickening by the curvature term
(window mean 0.0103 m) is 1.02 times the ODE difference (0.0101 m). The criteria look only at the mean of all rows.
On slope A, near the inflow, the depths of the rows differ by up to 69 %.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: long section, shape of the arc, plan and the curvature factor](figs/setup.webp)

**Figure 1** Setup. (a) Long section. A straight slope A, a concave arc of radius 80 m and a straight slope B follow
one another, and the arc is tangent to both slopes. Windows A, C and B are the measurement windows used by the
criteria. (b) Shape of the arc (equal scales). The flow on the arc feels the centrifugal acceleration
$`a_c = u_s^2/R`$, which adds to the load normal to the bed. (c) Plan. The mixture enters through the 8 west cells of
a strip 8 m wide and leaves freely at the east end. (d) Curvature factor $`F`$, evaluated on the steady ODE solution
with the curvature term, integrated from the start of window A (x = 30 m). It is 1.46 at the start of the arc, 1.08
at its end and 1 on the straight slopes.

| Item | Value |
|---|---|
| Domain | 220 m × 8 m (220 × 8 cells, Δx = Δy = 1 m) |
| Terrain | slope A (tanθ = 1.0, x ≤ 60 m) → concave arc (R = 80 m, x = 60–93.58 m) → slope B (tanθ = 0.3); z = 0 at the east end x = 220 m. `make_init.py` writes `zinit.txt` |
| Inflow | segment inflow on the 8 west cells: water Q = 16 m³/s and sediment-to-water volume ratio `inflow_cs = 0.8`. Unit mixture discharge q_m = 16 × 1.8 / 8 = 3.6 m²/s, concentration 0.8/1.8 = 0.444 |
| Boundaries | free outflow on the east edge (`f_bc_e = 1`); walls on the north and south edges |
| Flow law | `f_debris = 1`, `f_dbed = 0` (no exchange with the bed: equivalent fluid), `f_dbres = 4` (Voellmy, μ = 0.2, ξ = 500 m/s²), `db_vstop = 0.05` m/s |
| Steep-slope correction | `f_gravity_correction = 1` (effective gravity g cos²θ; resistance kept in the horizontal form; the default is 2) |
| Neighbours | `p_diagratio = 0` (4 neighbours, to keep testing the 4-neighbour path) |
| Initial state | dry slope (no flow) |
| Run time | dt = 0.02 s, 80 s. The final state is written to `state.dat` in `save_off/` and `save_on/` |
| Measurement windows | A: x = 30–55 m, C: x = 65–93.58 m (from 5 m below the start of the arc to its end), B: x = 150–210 m. Mean over all 8 rows of the columns whose cell centres lie in the window |

There are two configurations, identical except for `f_dbcurv` and the save directory.

| Configuration | `f_dbcurv` | Final state | Items judged |
|---|---|---|---|
| off | 0 (no curvature term; control) | `save_off/state.dat` | 1, 2, 3 |
| on | 1 (with the curvature term) | `save_on/state.dat` | 1, 2, 3 |
| difference of off and on | — | — | 2′, 4 |

## Theory

**Voellmy law for the equivalent fluid.** With `f_dbed = 0` there is no exchange with the bed, and the mixture, in
which the water $`h`$ and the sediment thickness $`h_s`$ move with the same velocity, flows as a single fluid of depth
$`h_t = h + h_s`$. The resisting deceleration is the sum of a yield term and a term in the square of the velocity
[^voellmy55].

```math
a_f = g_e\,\mu\,F + \frac{g_e\,u^2}{\xi\,h_t},
\qquad
g_e = \frac{g}{1 + z'^2} = g\cos^2\theta
```

$`g_e`$ is the effective gravity on steep slopes[^ni19], and $`F`$ is the curvature factor (1 without the curvature
term). With `f_gravity_correction = 1` this formula is used with the horizontal velocity $`u`$ and the vertical depth
$`h_t`$ as they are ([Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.3).

**Uniform flow on a straight slope.** With a constant gradient $`\tan\theta = -z'`$ and $`F = 1`$, the downslope
component of gravity balances the resistance in uniform flow. With the unit discharge $`q_m = u\,h_t`$ this fixes the
uniform-flow depth.

```math
g_e\tan\theta = g_e\,\mu + \frac{g_e\,q_m^2}{\xi\,h_n^3}
\quad\Longrightarrow\quad
h_n = \left(\frac{q_m^2}{\xi\,(\tan\theta - \mu)}\right)^{1/3}
```

With the values of this test, $`h_{nA} = 0.3188`$ m ($`u = 11.29`$ m/s) and $`h_{nB} = 0.6376`$ m ($`u = 5.65`$ m/s).
$`g_e`$ cancels from both sides, so this uniform-flow depth does not depend on the $`\cos^2\theta`$ correction. With
the default `f_gravity_correction = 2` the resistance is re-evaluated with quantities along the slope, and the
uniform-flow depth changes ([test/volcano](../../volcano/en/README.md),
[test/dbslope](../../dbslope/en/README.md)).

**Curvature term.** The centrifugal acceleration $`a_c`$ due to the terrain curvature is added to the load normal to
the bed, and the yield term is multiplied by a factor. This is the same treatment as the curvature term that Fischer
et al. added to RAMMS[^fischer12].

```math
F = \max\!\left(0,\ 1 + \frac{a_c}{g_n}\right),
\qquad
a_c = \frac{u^2\,z''}{\sqrt{1 + z'^2}},
\qquad
g_n = \sqrt{g\,g_e} = g\cos\theta
```

On the arc $`z'' = 1/(R\cos^3\theta)`$, so $`a_c = u_s^2/R`$ ($`u_s = u/\cos\theta`$ is the speed along the slope),
which is exactly the centrifugal acceleration of Figure 1 (b). At the start of the arc in this test,
$`a_c = 3.19`$ m/s² and $`F = 1.46`$. In two dimensions $`\mathbf{u}^{\mathsf T}\mathbf{H}\mathbf{u}`$
($`\mathbf{H}`$ is the Hessian of $`z`$, from 3×3 central differences) replaces $`u^2 z''`$. The factor multiplies
only the yield term, not the term in the square of the velocity (the same treatment as RAMMS[^christen10]). At the
start of the arc the yield term $`\mu = 0.2`$ stands against a velocity-squared term $`u^2/(\xi h_t)`$ of 0.80. The
factor 1.46 multiplies only the yield term, which is 2 tenths of the resistance, so the total resistance rises by only
9 %.

**Steady 1-D ODE.** In a steady flow uniform across the strip, $`q_m = u\,h_t`$ is constant, and the momentum
equation (pressure, advection, gravity and resistance) becomes the following ordinary differential equation.

```math
\left(g_e - \frac{u^2}{h_t}\right)\frac{dh_t}{dx}
= g_e\,(-z' - \mu F) - \frac{g_e\,u^2}{\xi\,h_t},
\qquad
u = \frac{q_m}{h_t}
```

The flow is supercritical everywhere (the Froude number $`u/\sqrt{g_e h_t}`$ is 9.03 for the uniform flow on slope A
and 2.36 on slope B). Nothing propagates upstream, so the ODE starts at the beginning of window A, x = 30 m, with
$`h_t = h_{nA}`$ and is integrated downstream with the classical fourth-order Runge–Kutta method in steps of 0.01 m
(`ode_profile` in `Check_curvature.py`). There is no analytic solution; the computation is compared with this 1-D
solution, obtained independently of ENCflow. Two solutions, without and with the curvature term, are each compared
with the computation of the same configuration.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_t`$ | mixture depth (sum of the water $`h`$ and the sediment thickness $`h_s`$) | m |
| $`u`$ | horizontal velocity | m/s |
| $`u_s`$ | speed along the slope $`u/\cos\theta`$ | m/s |
| $`q_m`$ | unit mixture discharge (3.6) | m²/s |
| $`z'`$, $`z''`$ | first and second derivatives of the terrain | —, 1/m |
| $`\theta`$ | slope angle | — |
| $`R`$ | radius of the arc (80) | m |
| $`\mu`$ | Voellmy friction coefficient (0.2) | — |
| $`\xi`$ | Voellmy turbulence coefficient (500) | m/s² |
| $`g`$ | gravitational acceleration (the executable's default 9.8) | m/s² |
| $`g_e`$, $`g_n`$ | effective gravity $`g\cos^2\theta`$, gravity normal to the bed $`g\cos\theta`$ | m/s² |
| $`a_c`$ | centrifugal acceleration | m/s² |
| $`F`$ | factor on the yield term | — |
| $`h_{nA}`$, $`h_{nB}`$ | Voellmy uniform-flow depths on slopes A and B | m |
| $`a_f`$ | resisting deceleration | m/s² |

## Pass criteria

`Check_curvature.py` reads $`h_t = h + h_s`$ from `state.dat` of the final state (80 s), averages it over all 8 rows
to $`\bar h_t(x)`$ and averages that over the columns whose cell centres lie in a window ($`\langle h_t\rangle_A`$ and
so on). The window mean of the ODE, $`\langle h_{\mathrm{ode}}\rangle_C`$, is the mean of the ODE solution taken at the
same cell centres (the 29 columns of window C, x = 65.5–93.5 m). The test passes when every item passes.

**1. Uniform flow on slope A** (off, on).

```math
\frac{\lvert\langle h_t\rangle_A - h_{nA}\rvert}{h_{nA}} < 0.05
```

**2. Uniform flow on slope B** (off, on) and **2′. the curvature term vanishes on a straight slope**.

```math
\frac{\lvert\langle h_t\rangle_B - h_{nB}\rvert}{h_{nB}} < 0.05,
\qquad
\frac{\lvert\langle h_t\rangle_B^{\mathrm{on}} - \langle h_t\rangle_B^{\mathrm{off}}\rvert}{h_{nB}} < 0.01
```

**3. The flow on the arc matches the ODE** (off, on; each against the ODE of the same configuration).

```math
\frac{\lvert\langle h_t\rangle_C - \langle h_{\mathrm{ode}}\rangle_C\rvert}{\langle h_{\mathrm{ode}}\rangle_C} < 0.10
```

**4. The effect of the curvature term matches the ODE**.

```math
0.7 \le r \le 1.4,
\qquad
r = \frac{\langle h_t\rangle_C^{\mathrm{on}} - \langle h_t\rangle_C^{\mathrm{off}}}
         {\langle h_{\mathrm{ode}}\rangle_C^{\mathrm{on}} - \langle h_{\mathrm{ode}}\rangle_C^{\mathrm{off}}}
```

Window C lies on the arc because the curvature term acts there. Below the arc, the discharge keeps redistributing
between the rows.

## Results

![Results: full long profile, around the arc, thickening and judged values](figs/profile.webp)

**Figure 2** Final state (80 s). (a) Mixture depth along the whole strip. Coloured lines: mean of all rows; light
blue band: minimum to maximum over the rows in off; black lines: steady ODE. The grey bands are the tolerances of
items 1 and 2 (uniform-flow depth ±5 %). (b) Close-up around the arc (dots: mean of all rows). (c) Thickening by the
curvature term (on − off). Thick lines: window C means; grey band: tolerance of item 4 (0.7–1.4 times the ODE window
mean). (d) Judged values and tolerances (log scale). The open circle is a reference value that is not judged (row
spread in window A).

| Item | Computed | Reference | Deviation | Tolerance | Verdict |
|---|---|---|---|---|---|
| 1 window A (off, on) | 0.3172 m, 0.3172 m | $`h_{nA}`$ = 0.3188 m | 0.50 %, 0.50 % | 5 % | pass |
| 2 window B (off, on) | 0.6375 m, 0.6375 m | $`h_{nB}`$ = 0.6376 m | 0.02 %, 0.02 % | 5 % | pass |
| 2′ window B, on − off | 1.7e-5 m | 0 | 0.0026 % (the log prints 0.00 %) | 1 % | pass |
| 3 window C (off) | 0.3878 m | ODE 0.3858 m | 0.51 % | 10 % | pass |
| 3 window C (on) | 0.3981 m | ODE 0.3960 m | 0.54 % | 10 % | pass |
| 4 thickening in window C | 0.0103 m | ODE 0.0101 m | r = 1.02 | 0.7–1.4 | pass |

- Straight slopes: the mean of all rows in window A is 0.50 % thinner than the uniform-flow depth in both
  configurations (the cause has not been isolated). In window B it is within 0.02 %. The difference between on and
  off in window B is 0.0026 %, so the curvature term vanishes on a straight slope.
- On the arc: the ENCflow transition rises about 0.4 m upstream of the ODE. The depth halfway between the uniform
  depths A and B (0.478 m) is reached at x = 92.70 m (off) and 91.31 m (on) in ENCflow, and at 93.11 m and 91.70 m
  in the ODE.
  - In window C, ENCflow is 0.51 % and 0.54 % thicker than the ODE mainly because of this shift. With the ODE moved
    0.4 m upstream and taken at the same cell centres, ENCflow is instead 0.08 % and 0.07 % thinner.
  - ENCflow − ODE at the cell centres ranges from −0.0013 to +0.0047 m. The positive maximum (x = 93.5 m) nearly
    equals the product of the 0.4 m shift and the slope of the transition, 0.011 m/m (0.0044 m).
- Thickening: in the window C mean, 0.0103 m in ENCflow and 0.0101 m in the ODE (ratio 1.02), 2.7 % and 2.6 % of the
  depth in off.
  - The maximum is 0.0152 m at x = 92.5 m in ENCflow and 0.0154 m at the end of the arc (x = 93.58 m) in the ODE.
  - Below the arc the thickening decays: both give 0.0019 m at x = 120.5 m and 1e-4 m at x = 150.5 m. ENCflow and
    the ODE decay along the same curve.
- Row spread (an unfavourable result): on slope A the depths of the rows are not equal. In off, the difference
  between the largest and smallest row in a column, relative to the row mean, peaks at 69 % at x = 21.5 m; for the
  row means over window A it is 22 % (0.289–0.360 m, symmetric between north and south).
  - The spread decays downstream: 16 % at x = 65.5 m, 0.7 % at x = 85.5 m and 0.02 % or less below x = 135 m. The
    spread of the row means is 5 % in window C and 0.002 % in window B.
  - The criteria look only at the mean of all rows, so this spread does not enter the verdict (the open circle in
    Figure 2 (d)). The cause has not been isolated.

## Limitations

- Only a one-dimensional concave arc along the flow is tested. Curvature across the flow (valley floors, bends) and
  convex terrain ($`F < 1`$; lift-off with $`F = 0`$) are not.
- Only the combination of `f_gravity_correction = 1`, 4 neighbours and the Voellmy law (`f_dbres = 4`) is tested. The
  curvature term with the default `f_gravity_correction = 2` (resistance along the slope) or with the other resistance
  laws (1–3) is not tested here. With the default 8 directions, a calculation not included in Run.sh passes every item
  (window A 0.26 %, window C 0.77 % and 0.78 %, ratio 1.01). `f_dbres = 5` does not depend on the normal stress, so
  its combination with `f_dbcurv = 1` stops at initialisation (developer.md §28.10).
- Only steady flow is tested. Unsteady flows from a released mass are not compared: a deforming mass dissipates
  energy through the deceleration of its front and the piling up behind it and cannot be compared with a point-mass
  solution (developer.md §28.10).
- The effect of the curvature term is about 3 % of the depth, and the tolerance 0.7–1.4 catches errors larger than
  3–4 tenths of the effect (sign, order of magnitude, or the wrong term multiplied).
- The criteria use the mean of all rows; the row spread on slope A does not enter the verdict. The development from
  the inflow to the start of window A is not compared either.

## How to run

```
make
./Run.sh            # serial (two runs, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2)
python3 Fig.py      # Figures 1 and 2 into figs/ (python3 Fig.py en writes the English ones into en/figs/)
```

There is no comparison with a reference. `Check_curvature.py` decides pass or fail. `Run.sh` copies the final states
to `save_off_serial/` and `save_on_serial/`, and `Run_MPI.sh` compares the MPI `save_*/state.dat` byte for byte with
these serial results (in the default build a mismatch fails the run; in a `make OPT=fast` build it only warns;
developer.md §172.2).

| File | Contents |
|---|---|
| `make_init.py` | writes the terrain `zinit.txt`; shares the constants of the slopes and the arc with `Check_curvature.py` and `Fig.py` |
| `param_off.txt`, `param_on.txt` | without and with the curvature term (identical except for `f_dbcurv` and the save directory) |
| `Run.sh`, `Run_MPI.sh` | terrain generation, the two runs, the check |
| `Check_curvature.py` | the criteria (items 1–4) and the integration of the steady ODE |
| `Fig.py` | Figures 1 and 2 (uses the constants and functions of `Check_curvature.py`) |
| `save_off/`, `save_on/` | `state.dat` of the final state (used by the check and the figures) |
| `result/` | output; both runs write to the same directory, so the output of on, which runs second, remains |

## Related documents

- [Mixture flows](../../../docs/en/users_guide/massflow.md) §2 — the Voellmy law and the curvature term
- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.3 — uniform flow with
  `f_gravity_correction` 1 and 2
- developer.md §28.10 (formulation of the curvature term and the design of this test), §28.11 (the yield stop test
  and the row spread on slope B)
- [test/volcano](../../volcano/en/README.md) (Voellmy uniform flow), [test/dbslope](../../dbslope/en/README.md)
  (uniform flow with steep-slope corrections 1 and 2), [test/dbonset](../../dbonset/en/README.md) (rest and onset
  by the yield term)

## References

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^ni19]: Ni, Y., Cao, Z. and Liu, Q. (2019): Mathematical modeling of shallow-water flows on steep slopes. *J. Hydrol. Hydromech.*, 67(3), 252–259. doi:10.2478/johh-2019-0012. (effective gravity $`g\cos^2\theta`$ on steep slopes)
[^fischer12]: Fischer, J.-T., Kowalski, J. and Pudasaini, S. P. (2012): Topographic curvature effects in applied avalanche modeling. *Cold Reg. Sci. Technol.*, 74–75, 21–30.
[^christen10]: Christen, M., Kowalski, J. and Bartelt, P. (2010): RAMMS: Numerical simulation of dense snow avalanches in three-dimensional terrain. *Cold Reg. Sci. Technol.*, 63, 1–14.
