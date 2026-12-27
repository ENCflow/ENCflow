# test/tracer — numerical diffusion of scalar transport (first-order upwind and MUSCL)

> English mirror of test/tracer/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In a straight channel with uniform flow, this check measures the numerical diffusion of the computation that carries surface
scalars (here a water-quality substance) and compares it with the theoretical values from the modified equation of
first-order upwind (longitudinal $`D = u\Delta x(1 - Cr)/2`$, transverse $`D_y = 0.293\,u\Delta y`$). It also checks how much the
default per-link MUSCL (`f_scalar_scheme = 3`) reduces it, and that the default rearrangement of the carrying discharges
(`f_scalar_flux = 1`) removes the transverse diffusion. The rearrangement would erase the transverse diffusion to be measured, so
all configurations except the one that checks it run without it (`f_scalar_flux = 0`). The mechanism is described in §7 of
[advection schemes](../../../docs/en/users_guide/advection.md#7-advection-scheme-of-the-scalar-transport-f_scalar_scheme) and §2.2
of [numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-mechanism).

The longitudinal diffusion coefficient of first-order upwind is 1.03–1.07 times the theoretical value and the transverse one
0.93 times (only the 90 min output of the 20 m grid gives 0.89 times, because part of the front has left through the outlet).
MUSCL reduces the longitudinal diffusion to 0.07–0.20 times and the transverse one to 0.07 times that of first-order upwind,
and the concentration does not leave the range 0–100 mg/L. With the rearranged discharges added, the transverse diffusion
becomes 0 and the plume of the point source does not leave the row of the source.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: channels of configurations A and B, how the front spreading is measured, shares entering a receiver](figs/setup.webp)

**Figure 1** Setup. (a) Configuration A. Clean water flows from the north end into a north–south channel filled with water of
100 mg/L, and the spreading of the clean-water front as it moves downstream is measured. (b) Configuration B. In a 610 m wide
channel of clean water, the rate at which a steady plume from a point source spreads sideways is measured (the dashed frame
marks the columns used). (c) How the front spreading is measured: $`\sigma^2`$ is the variance of the increment $`w`$ of the
cross-section mean concentration. (d) Shares of the discharge that a receiving cell takes from the three upstream cells in
first-order upwind.

| Item | Value |
|---|---|
| Channel | straight channel with slope 9e-4 and roughness n = 0.03 (`make_init.py`). Unit discharge 1 m²/s, normal depth 1 m and velocity 1 m/s |
| Configuration A | north–south channel of 3 columns × 600 rows (Δx = Δy = 10 m) and 3 columns × 300 rows (20 m), 6000 m long |
| Boundaries and initial state of A | segment inflow of clean water, 30 m³/s (60 m³/s at 20 m), through the 3 cells of the north edge. Free outflow at the south edge, walls east and west. Initially depth 1 m, concentration 100 mg/L |
| Configuration B | west–east channel of 600 columns × 61 rows (Δx = Δy = 10 m), 6000 m long and 610 m wide |
| Boundaries and initial state of B | clean water, 610 m³/s, through the 61 cells of the west edge. Free outflow at the east edge, walls north and south. Initially depth 1 m, concentration 0. Point source of 10 g/s at cell (50, 31) |
| Advection term of the flow | scheme 1 (`f_advection_scheme = 1`; see the note below) |
| Physical mixing and decay | none (water-quality default) |
| Duration and output | configuration A 90 min, concentration maps every 10 min; configuration B 120 min, once at the end |

There are 9 configurations. `f_scalar_scheme` selects the face value of scalars (1: first-order upwind, 3: per-link MUSCL).
Only the last configuration rearranges the carrying discharges so that neighbouring rows do not mix (`f_scalar_flux = 1`, the
default calculation). The other 8 configurations do not rearrange them (`f_scalar_flux = 0`), in order to measure the transverse
diffusion caused by the share of the diagonal edges.

| Configuration | param | Δx = Δy | dt | `f_scalar_scheme` | Items judged |
|---|---|---|---|---|---|
| A, Δ 10 m, dt 1 s | `param.txt` (regression) | 10 m | 1 s | 1 | 1, 2 |
| A, Δ 10 m, dt 2 s | `param_a10dt2.txt` | 10 m | 2 s | 1 | 2 |
| A, Δ 20 m, dt 2 s | `param_a20.txt` | 20 m | 2 s | 1 | 2 |
| B | `param_b.txt` | 10 m | 1 s | 1 | 3 |
| MUSCL versions of the four | `param_m.txt`, `param_a10dt2_m.txt`, `param_a20_m.txt`, `param_b_m.txt` | same | same | 3 | 4, 5, 6 |
| B, MUSCL + rearranged discharges | `param_b_mf.txt` | 10 m | 1 s | 3 | 7 |

The advection term of the flow uses scheme 1 (cell-centred gradient) to keep the flow uniform: segment inflow combined with
the momentum-conserving advection (schemes 2 and 3) excites a discharge oscillation in a straight channel
([handoff 00a](../../../docs/handoff/00a.md)). This is independent of the scalar scheme.

## Theory

**Longitudinal: the modified equation of first-order upwind.** When the advection of a concentration $`C`$ at velocity $`u`$ is
solved with first-order upwind and forward Euler, the leading error left by a Taylor expansion is a diffusion term (the
modified equation[^warming74]).

```math
\frac{\partial C}{\partial t} + u\,\frac{\partial C}{\partial x} = D\,\frac{\partial^2 C}{\partial x^2} + \cdots,
\qquad
D = \frac{u\,\Delta x}{2}\,(1 - Cr),
\qquad
Cr = \frac{u\,\Delta t}{\Delta x}
```

The shallow-water time step is set by the Courant condition of gravity waves, so the scalar $`Cr`$ is about 0.1–0.2 and $`D`$ is
in effect proportional to the grid spacing. The clean-water front (a step) smooths into the solution of the diffusion
equation, and the increment of the cross-section mean concentration $`w = \partial f/\partial x`$ is a normal distribution with
variance $`2Dt`$.

```math
f = \frac{C}{C_0} = \frac{1}{2}\,\mathrm{erfc}\!\left(-\frac{x - ut}{\sqrt{4Dt}}\right),
\qquad
\sigma^2 = 2Dt
\quad\Longrightarrow\quad
D = \frac{\sigma^2}{2t}
```

**Transverse: the split onto diagonal edges.** The ENC grid divides each cell side into three parts, assigning the middle
$`1 - p_d`$ to the axis edge and $`p_d/2`$ at each end to the diagonal edges[^tada26]. Even for uniform flow in $`x`$, the
receiving cell $`j`$ takes 0.414 of the discharge from directly upstream and 0.293 from each of the two diagonal upstream cells
(Figure 1 (d)), so it receives a three-point average across the flow
(§2.2 of [numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-mechanism)).

```math
\frac{\partial C_j}{\partial t} = \frac{u}{\Delta y}\,\frac{p_d}{2}\,(C_{j+1} - 2C_j + C_{j-1})
\approx D_y\,\frac{\partial^2 C}{\partial y^2},
\qquad
D_y = \frac{p_d}{2}\,u\,\Delta y \approx 0.293\,u\,\Delta y
```

With the default $`p_d = 2/(2 + \sqrt2)`$, $`D_y`$ is 0.65 times the longitudinal $`D`$ ($`Cr`$ = 0.1). In the steady plume of a
point source, the transverse variance grows in proportion to the distance downstream $`x`$.

```math
\sigma_y^2(x) = \sigma_{y0}^2 + \frac{2D_y}{u}\,x
\quad\Longrightarrow\quad
D_y = \frac{u}{2}\,\frac{d\sigma_y^2}{dx}
```

**Per-link MUSCL.** Along each link, the face value is built from three points — upwind $`c_{up}`$, downwind $`c_{dn}`$ and
further upwind $`c_{uu}`$ — with the van Leer limiter[^vanleer79]. Diagonal links are also reconstructed along their diagonal
direction, so for a concentration linear across the flow the weighted sum received by the receiver equals the middle value and
the leading term of the transverse diffusion vanishes. At extrema (the two ends of a front, the centre of a plume) the limiter
falls back to first-order upwind, and diffusion remains there. This arrangement is ENCflow's own (developer.md §78).

```math
c_{face} = c_{up} + \tfrac12\,\psi(r)\,(c_{dn} - c_{up}),
\qquad
r = \frac{c_{up} - c_{uu}}{c_{dn} - c_{up}},
\qquad
\psi(r) = \frac{r + |r|}{1 + |r|}
```

**Rearranging the carrying discharges.** The transverse diffusion above does not come from the choice of the face value but
from giving part of the discharge to the diagonal links. `f_scalar_flux = 1` (the default) redistributes only the discharges that carry the
scalars, without changing the water budget of any cell. For uniform flow along a grid axis everything moves to the axial
links, so $`D_y`$ = 0. The theory and the check for oblique flow are in [test/scalarflux](../../scalarflux/en/README.md).

**Comparison with physical dispersion.** The friction velocity of this channel is $`u_* = \sqrt{ghS}`$ = 0.094 m/s. The
longitudinal dispersion coefficient of open channels $`5.93\,h u_*`$[^elder59] is 0.56 m²/s and the transverse mixing
coefficient $`0.15\,h u_*`$[^fischer79] is 0.014 m²/s; the numerical diffusion of first-order upwind (4.5 m²/s, 2.9 m²/s) is 8 and
200 times these.

| Symbol | Meaning | Unit |
|---|---|---|
| $`C`$, $`C_0`$ | concentration and the initial concentration of configuration A (100) | mg/L |
| $`f`$, $`w`$ | cross-section mean $`C/C_0`$ and its increment along the flow | — |
| $`u`$, $`h`$ | velocity and depth (1 and 1) | m/s, m |
| $`\Delta x`$, $`\Delta y`$, $`\Delta t`$ | grid spacing and time step | m, s |
| $`Cr`$ | Courant number | — |
| $`D`$, $`D_y`$ | longitudinal and transverse diffusion coefficients | m²/s |
| $`\sigma^2`$, $`\sigma_y^2`$ | front spreading and transverse variance of the plume | m² |
| $`p_d`$ | share of a side given to the diagonal edges (`p_diagratio`, default 0.586) | — |
| $`c_{up}`$, $`c_{dn}`$, $`c_{uu}`$, $`c_{face}`$ | upwind, downwind and further-upwind concentrations of a link, and the face value | mg/L |
| $`\psi`$, $`r`$ | van Leer limiter and the ratio of gradients | — |
| $`u_*`$, $`S`$, $`g`$ | friction velocity, slope (9e-4), gravitational acceleration (9.8) | m/s, —, m/s² |

## Pass criteria

`Run.sh` makes seven judgements, and the case passes when all of them hold. Items 2–7 are `Check_tracer.py`.

**1. Agreement with the reference** (`param.txt` only; `../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of
`result/Log.txt` and `result/wq.csv` is compared with the number at the same position in `reference/`, and every printed digit
must agree (ULP = 0). $`a`$ is the run value, $`b`$ the reference value and $`q`$ the last printed digit of that number. All
columns are compared, including the Runge column of Log.txt.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

**2. Longitudinal diffusion agrees with the theory** (the three first-order configurations of A). Every 10-minute output from
30 minutes on ($`t \ge`$ 1790 s) whose front lies wholly inside the channel ($`\sum w \ge 0.9`$) is checked. $`f_k`$ is the
cross-section mean concentration of row $`k`$ divided by 100, and $`x_k = k\,\Delta x`$ is the position of the row boundary.

```math
w_k = \max(f_{k+1} - f_k,\ 0),
\qquad
x_f = \frac{\sum w_k x_k}{\sum w_k},
\qquad
\sigma^2 = \frac{\sum w_k (x_k - x_f)^2}{\sum w_k}
```

```math
u = \frac{x_f}{t},
\qquad
D = \frac{\sigma^2}{2t},
\qquad
\left| \frac{D}{u\,\Delta x\,(1 - Cr)/2} - 1 \right| \le 0.20
```

**3. Transverse diffusion agrees with the theory** (first-order configuration B). In the last output (120 min), the transverse
variance $`\sigma_y^2`$ of the concentration is computed for each of the 300 columns 200–3190 m below the source (i = 70–369),
and the slope of a linear fit against the distance downstream is taken. The velocity $`u`$ is the discharge 610 m³/s divided by
the width 610 m and by the mean depth of the column about 1 km below the source.

```math
D_y = \frac{u}{2}\,\frac{d\sigma_y^2}{dx},
\qquad
\left| \frac{D_y}{0.293\,u\,\Delta y} - 1 \right| \le 0.20
```

**4. MUSCL reduces the longitudinal diffusion** (the three MUSCL configurations of A). At the 30, 60 and 90 minute outputs, the
same $`\sigma^2`$ as in item 2 is computed.

```math
\frac{\sigma^2_{\mathrm{MUSCL}}}{\sigma^2_{\mathrm{1st}}} \le 0.5
```

**5. MUSCL reduces the transverse diffusion** (MUSCL configuration B). The same $`D_y`$ as in item 3 is computed, and the
concentration must have no negative value.

```math
\frac{D_{y,\mathrm{MUSCL}}}{D_{y,\mathrm{1st}}} \le 0.2,
\qquad
\min C \ge 0
```

**6. The MUSCL concentration stays in the initial range** (the three MUSCL configurations of A). Every cell of every output
from 10 to 90 minutes satisfies:

```math
0 \le C \le 100\,(1 + 10^{-9})
```

**7. Rearranging the discharges removes the transverse diffusion** (configuration B with MUSCL and rearranged discharges). The
same $`D_y`$ as in item 3 is computed, and the concentration must have no negative value.

```math
\frac{\left| D_y \right|}{0.293\,u\,\Delta y} \le 10^{-3},
\qquad
\min C \ge 0
```

## Results

![Results: fronts, ratios to the theory, transverse variance, MUSCL ratios](figs/tracer.webp)

**Figure 2** (a) Fronts of configuration A (Δ 10 m, dt 1 s) at 30, 60 and 90 minutes. The dashed lines are the erfc shape drawn
with the measured velocity and the theoretical $`D`$. (b) Ratio of the first-order diffusion coefficient to the theory. The grey
band is the tolerance of items 2 and 3. (c) Growth of the transverse variance in configuration B. The grey area is ±20 % of the
theoretical slope (drawn through the fitted line at the middle of the range). With the rearranged discharges the variance does
not grow (the green line lies on the horizontal axis). (d) Ratio of the MUSCL diffusion coefficient to
first-order upwind. The grey areas are the tolerances of items 4 and 5.

| Configuration (first order) | Cr | D (30, 60, 90 min) | Theory | D / theory | Judgement |
|---|---:|---|---|---|---|
| A, Δ 10 m, dt 1 s | 0.10 | 4.77, 4.68, 4.65 m²/s | 4.48–4.50 m²/s | 1.03–1.06 | pass (item 2) |
| A, Δ 10 m, dt 2 s | 0.20 | 4.26, 4.18, 4.21 m²/s | 3.98–4.00 m²/s | 1.04–1.07 | pass (item 2) |
| A, Δ 20 m, dt 2 s | 0.10 | 9.57, 9.39, 8.01 m²/s | 8.96–9.00 m²/s | 0.89–1.07 | pass (item 2) |
| B (transverse, 120 min) | — | Dy 2.72 m²/s | 2.93 m²/s | 0.93 | pass (item 3) |

| Configuration (MUSCL) | D (30, 60, 90 min) | Ratio to first order | Concentration range | Judgement |
|---|---|---|---|---|
| A, Δ 10 m, dt 1 s | 0.85, 0.76, 0.76 m²/s | 0.18, 0.16, 0.16 | 0–100.0000 mg/L | pass (items 4, 6) |
| A, Δ 10 m, dt 2 s | 0.40, 0.31, 0.28 m²/s | 0.09, 0.07, 0.07 | 0–100.0000 mg/L | pass (items 4, 6) |
| A, Δ 20 m, dt 2 s | 1.91, 1.66, 1.63 m²/s | 0.20, 0.18, 0.20 | 0–100.0000 mg/L | pass (items 4, 6) |
| B (transverse, 120 min) | Dy 0.19 m²/s | 0.07 | minimum 0 | pass (item 5) |
| B (transverse, 120 min), rearranged discharges | Dy 0 | 0 | minimum 0 | pass (item 7) |

The `Log.txt` and `wq.csv` of `param.txt` are identical to the reference (item 1).

- The longitudinal diffusion is proportional to the grid spacing (about 4.7 m²/s at Δ 10 m and 9.4 m²/s at 20 m). Doubling dt
  makes it smaller by the factor $`1 - Cr`$. In one hour the front width $`2\sigma`$ reaches 370 m (37 cells).
- The measured $`D`$ is 3–7 % larger than the theory, and the ratio approaches 1 with time (Δ 10 m, dt 1 s: from 1.06 at
  30 minutes to 1.03 at 90 minutes). The cause has not been isolated.
- The ratio 0.89 of Δ 20 m at 90 minutes arises because part of the front has left through the outlet. $`f`$ in the outlet row
  is 0.955: 4.5 % of the front is outside the channel, which makes the measured variance smaller. The condition
  $`\sum w \ge 0.9`$ of item 2 holds, so this output is judged.
- Across the flow there is diffusion of 0.93 times the theory even without any transverse velocity, and the plume spreads to
  $`\sigma_y`$ = 128 m (13 cells) 3 km below the source (133 m when estimated from the theoretical $`D_y`$ alone).
- With MUSCL the plume stays within $`\sigma_y`$ = 38 m 3 km downstream. The concentration neither falls below 0 nor exceeds
  100 mg/L. The longitudinal ratio is smallest at Δ 10 m, dt 2 s (0.07) and largest at Δ 20 m (0.20).
- With the rearranged discharges the substance flows only in the row of the source (row 31), and the concentration of the
  other rows stays 0. A plume in a real river spreads by turbulence, so in the default calculation the transverse mixing is
  given by `wq_disp_t`.
- The tolerances (±20 %, and 0.5 and 0.2 for MUSCL) are wider than the measured deviations (up to 11 % for first-order upwind,
  0.20 for MUSCL). A change of a few percent is not detected by these judgements.

## Limitations

- The flow is only along a grid axis. For oblique flow the transverse numerical diffusion changes
  (§2.3 of [numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md#orientation)).
- The flow is uniform and physical mixing (`wq_diff`) is not used. The check of horizontal mixing is in
  [test/wqsalt](../../wqsalt/en/README.md).
- Numerical diffusion remains with MUSCL as well (longitudinal 0.3–1.9 m²/s; transverse 0.19 m²/s without the rearrangement).
  This transverse value is 14 times the physical value (0.014 m²/s). Rearranging the discharges removes only the transverse part
  and does not reduce the longitudinal one (it leaves it unchanged for flow along the grid). To look closely at peak concentrations or arrival
  times of fronts, refine the grid.
  Integral quantities such as the total mass are fixed by conservation with either scheme.
- Transport carried with groundwater remains first-order upwind and is outside this check.
- Only `param.txt` (configuration A, Δ 10 m, dt 1 s, first-order upwind) is compared with the reference. The other 8
  configurations are seen only by items 2–7.

## How to run

```
make                # links to the executables and the inputs z_*.txt, inflow_b.txt (make_init.py)
./Run.sh            # serial (9 configurations, about 10 minutes or less). Compares param.txt with the reference, runs the 9 configurations and judges items 2–7
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

`Run_MPI.sh N` runs only `param.txt` with N ranks and compares `Log.txt` and `wq.csv` with the same serial reference under the
same condition (ULP = 0, all columns). It does not call `Check_tracer.py`.
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.
The reference is recreated with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md).

| File | Contents |
|---|---|
| `make_init.py` | makes the ground levels `z_a10.txt`, `z_a20.txt`, `z_b.txt` and the inflow cells `inflow_b.txt` of configuration B (slope 9e-4) |
| `param*.txt` | parameters of the 9 configurations (table above) |
| `Run.sh`, `Run_MPI.sh` | run and judgements (items 1–7 serial, item 1 with MPI) |
| `Check_tracer.py` | items 2–7 (writes the result tables to standard output) |
| `reference/` | the `Log.txt`, `wq.csv` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result*/` | results (`result` is `param.txt`; maps of concentration C and depth H) |

## Related documents

- [Advection schemes](../../../docs/en/users_guide/advection.md) §7 — `f_scalar_scheme` and the MUSCL face value
- [Numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) §2, §3 — transverse diffusion from the diagonal split, its effects and countermeasures
- [Water-quality models](../../../docs/en/users_guide/wq_models.md) §1 — state variables and transport (size of the numerical diffusion)
- developer.md §78 (design of the per-link MUSCL and the decision to make it the default), §255 (rearranging the carrying
  discharges), §261 (the decision to make the rearrangement the default)
- [test/scalarflux](../../scalarflux/en/README.md) (rearranging the discharges, and the numerical diffusion of oblique flow)
- [test/wqsalt](../../wqsalt/en/README.md) (horizontal mixing)

## References

[^warming74]: Warming, R. F. and Hyett, B. J. (1974): The modified equation approach to the stability and accuracy analysis of finite-difference methods. *J. Comput. Phys.*, 14(2), 159–179. doi:10.1016/0021-9991(74)90011-4. (the modified equation; numerical diffusion $`u\Delta x(1 - Cr)/2`$ of first-order upwind)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: eight-neighbourhood connected collocated grid and the allocation of passage widths)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and limiters)
[^elder59]: Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *J. Fluid Mech.*, 5, 544–560. (longitudinal dispersion coefficient of open channels $`5.93\,h u_*`$)
[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press. (typical transverse mixing coefficient $`0.15\,h u_*`$ in straight channels)
