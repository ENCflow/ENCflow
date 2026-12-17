# test/vzcol — Gravity drainage, conservation, the Kosugi model and steady solutions in one shared VZ reference column

> English mirror of test/vzcol/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the core of vertical unsaturated flow (VZ) runoff (the one-dimensional Richards equation), the
read-out of a zone and its ledger, with one column and one zone. Steady gravity drainage, depth-wise conservation, the Kosugi
model, and the steady and static solutions of columns with a fixed-pressure bottom are compared with analytical solutions and
numerical quadrature; a rerun with a quarter of the time-error tolerances, the area-average mode, cells with zero soil depth
and the trial defaults are compared with control runs. The method is described in the chapter
[Vertical unsaturated flow (VZ) runoff](../../../docs/en/users_guide/vz.md).

The cumulative fluxes of the steady phase agree with $`q_0 t`$ to a relative 1e-15, θ and K of the Kosugi model agree with
Python's erfc to within a relative 2e-15, and the zone quantities agree with the sums of the cell read-outs to a relative 2e-15
or less. The steady solution with a fixed-pressure bottom differs from the quadrature by at most 0.11 mm (tolerance 0.5 mm),
and the cumulative fluxes differ from the rerun with a quarter of the time-error tolerances by 0.026 % (tolerance 0.2 %).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: soil depths in plan, computational columns, the Kosugi model and rainfall](figs/setup.webp)

**Figure 1** Setup. (a) Plan. All cells of the 3 × 8 grid are zone 1, which uses one column and drains out of the system
(`vz_out_kind = 2`; no surface flow occurs). The numbers are soil depths, mixing values on layer faces (0.5 m, 1.0 m, ...) and
values inside layers (0.7375 m, 1.234 m, ...). The 3 dashed cells are set to 0 m in configuration sd0. (b) Computational
columns. The blue lines are the 6 depths where the cumulative drainage D and storage S are written; the short ticks on the
right are the soil depths of the 24 cells (the depths where the column solution is read out). fixed and hydro are columns
whose bottom pressure head is fixed at 0. (c) Effective saturation $`S_e`$ and relative conductivity $`K/K_s`$ of the Kosugi
model. The dotted lines mark ψ where K is 1, 10 and 50 mm/h; the uniform initial $`\psi_0 = -0.324`$ m follows from
$`K(\psi_0) = q_0 = 1`$ mm/h. (d) Rainfall of the base run. During the first hour it is 1 mm/h, equal to $`q_0`$.

| Item | Value |
|---|---|
| Domain | 30 m × 80 m (3 × 8 cells, Δx = Δy = 10 m). All 24 cells are VZ zone 1 (2400 m²) |
| Soil depth | 0.3–2.9 m (mean 1.2818 m; `data_vzcol/sd.txt`) |
| Column | depth L = 3 m, layer thickness Δζ = 2.5 cm (120 layers). Rain flux at the top, free drainage at the bottom |
| Kosugi model | $`K_s`$ = 100 mm/h, $`\theta_s`$ = 0.5, $`\theta_r`$ = 0.1, $`\psi_m`$ = −0.5 m, σ = 1.5 (illustrative values for the test, not a recommendation for any soil) |
| Initial state | steady gravity drainage $`q_0`$ = 1 mm/h (uniform $`\psi_0`$ = −0.32404 m) |
| Rainfall | 1 mm/h from 0 to 60 min, 50 mm/h from 61 to 180 min, 0 from 181 min. The table is interpolated linearly and updated every minute. Total 101.0 mm |
| Time | dt = 5 s, column synchronisation dt_vz = 60 s (every 12 steps), 12 h |
| Time-error tolerances | vz_tol_theta = 1e-3, vz_tol_psi = 1e-3, vz_tol_q = 1e-2 (defaults) |
| Residual budget | vz_mb_rate = 1e-11 m/s (default) |
| Output | column CSV (D and S at depths 0.5, 0.7375, 1.0, 1.234, 2.0 and 2.9 m) and zone CSV every 10 min; profiles at 6 h and 12 h |

There are 9 configurations. For all but the base run, only the differences from the base run are listed.

| Configuration | Difference from the base run | Checked items |
|---|---|---|
| base (`param.txt`) | — | 1, 2 |
| fixed | depth 1 m, layer thickness 1 cm, bottom ψ = 0 (`f_vz_bottom = 2`), 10 mm/h at the top for 10 days, initially uniform ψ = −0.5 m. dt = 60 s, dt_vz = 3600 s, soil depth 0.5 m | 3 |
| tight | time-error tolerances divided by 4 (2.5e-4, 2.5e-4, 2.5e-3) | 4 |
| avg | `f_vz_rain = 1` (area average of the rain on the cells that use the column). Uniform rain | 5 |
| sd0 | soil depth replaced by `sd_zero.txt` (3 cells of 0 m) | 6 |
| hydro | depth 0.5 m, layer thickness 2.5 cm, bottom ψ = 0, initially hydrostatic with the water table at the bottom (`vz_wt0 = 0.5`), no rain for 1 day | 7 |
| dflt, tyx | dflt has no `&list_vz_column` (trial defaults); tyx gives the same values explicitly | 8 |
| partial | only $`K_s`$ of the Kosugi parameters is given | 9 (must stop) |

## Theory

**Richards equation.** With the depth ζ measured downwards from the surface and the flux f positive downwards, the column
solves the following equations. The top boundary is the rainfall at the ground given as a flux; the bottom is free drainage
(unit hydraulic gradient, $`f = K(\psi)`$).

```math
\frac{\partial \theta(\psi)}{\partial t} = -\frac{\partial f}{\partial \zeta}, \qquad f = K(\psi)\left(1 - \frac{\partial \psi}{\partial \zeta}\right)
```

The discretisation is finite volume (mean water content of the layers and fluxes at the faces) with backward Euler, and the
residual of the conservative form written with differences of water content is used for convergence (the mixed form of
Celia et al.[^celia1990]; the finite-volume formulation is ENCflow's own). The internal time step is chosen by solving one
step of δt and two steps of δt/2 from the same state, and accepting the finer result when the differences in water content,
pressure head and the cumulative fluxes at all faces are within the tolerances.

**Kosugi model.** The retention and conductivity curves are equations (7), (14) and (20) of Kosugi[^kosugi1996] (the
two-parameter form that saturates at ψ = 0; θ = θs and K = Ks for ψ ≥ 0). Q is the upper-tail probability of the standard
normal distribution.

```math
x = \frac{\ln|\psi| - \ln|\psi_m|}{\sigma},\quad
Q(x) = \tfrac12\mathrm{erfc}\!\left(\frac{x}{\sqrt2}\right),\quad
S_e = Q(x),\quad
\theta = \theta_r + (\theta_s - \theta_r)\,S_e,\quad
K = K_s\,S_e^{1/2}\,Q(x+\sigma)^2
```

Equation (21) of the same paper gives the relative conductivity from the effective saturation without ψ. When the output
pairs of θ and K satisfy it, θ and K were computed from the same ψ, which is confirmed independently of the ψ path.

```math
\frac{K}{K_s} = S_e^{1/2}\left\{Q\!\left[Q^{-1}(S_e) + \sigma\right]\right\}^2
```

**Steady gravity drainage.** When ψ is uniform and $`K(\psi_0) = q_0`$, $`\partial\psi/\partial\zeta = 0`$, the flux is $`q_0`$ at
every depth and the water content does not change. During the first hour, when the rain at the top equals $`q_0`$, this is
the exact solution.

```math
f(\zeta, t) = K(\psi_0) = q_0, \qquad F(\zeta, t) = q_0\,t, \qquad \frac{\partial\theta}{\partial t} = 0
\qquad (t \le 3600\ \mathrm{s})
```

**Read-out of a zone and depth-wise conservation.** When the soil depth $`d_i`$ of cell i lies between the faces $`\zeta_j`$
and $`\zeta_{j+1}`$, drainage and storage are read with the same coefficients. A cell with zero soil depth is read at the
surface face, so its drainage is the rain at the top $`F_0`$ and its storage is 0.

```math
\alpha_i = \frac{d_i - \zeta_j}{\Delta\zeta}, \qquad D_i = (1-\alpha_i)\,F_j + \alpha_i\,F_{j+1}, \qquad S_i = (1-\alpha_i)\,B_j + \alpha_i\,B_{j+1}, \qquad B_j = \int_0^{\zeta_j} \theta\,d\zeta
```

If each layer conserves water, the quantities read with the same coefficients also satisfy the following. The departure from
the equality is the residual of the non-linear iteration, whose budget is $`r_{\mathrm{mb}}`$ × elapsed time. The zone
quantities are the area-weighted sums $`V_D = \sum_i A_i D_i`$ and $`V_S = \sum_i A_i S_i`$, aggregated with depth weights built
at initialisation.

```math
S_i(t) - S_i(t_1) = \left[F_0(t) - F_0(t_1)\right] - \left[D_i(t) - D_i(t_1)\right]
```

**Ledger.** S_total in the Log includes the VZ storage as a column equivalent divided by the number of cells. For a zone that
drains out of the system, S_total is the initial value plus the rain minus the outflow $`V_{\mathrm{ext}}`$ divided by the total
area.

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + F_0(t) - \frac{V_{\mathrm{ext}}(t)}{A_{\mathrm{tot}}}
```

**Steady solution with a fixed-pressure bottom.** With the bottom pressure head fixed at 0 and a constant flux q at the top,
f = q at every depth in the steady state. The flux equation gives an ordinary differential equation for ψ. It has no closed
form, so it is integrated upwards from ζ = L with RK4 and compared with the computation. Near the top the state is uniform
with $`K(\psi) = q`$ (ψ = −0.102 m for 10 mm/h), and ψ rises to 0 towards the bottom.

```math
q = K(\psi)\left(1 - \frac{d\psi}{d\zeta}\right) \quad\Longrightarrow\quad \frac{d\psi}{d\zeta} = 1 - \frac{q}{K(\psi)}, \qquad \psi(L) = 0
```

**Static hydrostatic solution.** In a column with bottom ψ = 0, the hydrostatic state with the water table at the bottom has
$`\partial\psi/\partial\zeta = 1`$ and zero flux. Without rain it stays unchanged.

```math
\psi(\zeta) = \zeta - d_{\mathrm{wt}} \quad\Longrightarrow\quad f = K(\psi)\,(1 - 1) = 0
```

**Configurations without an analytical solution.** The time error (tight) is judged by the difference from a rerun with a
quarter of the tolerances. With uniform rain, the area-average mode (avg) should give the same input as the strict mode (which
checks that the rain on all cells agrees and uses it), apart from the rounding of the sum behind the average. The trial
defaults (dflt) should be bit-identical to a run that gives the same values explicitly (tyx). The default Kosugi parameters
are the Tatsunokuchi-yama (TY) set of Table 2 of Tani[^tani2023] ($`K_s`$ = 180 mm/h, θs = 0.370, θr = 0.230, ψm = −0.200 m,
σ = 1.60); the initial state is $`q_0`$ = 0.1 mm/h and the column is 10 m deep with 2.5 cm layers.

| Symbol | Meaning | Unit |
|---|---|---|
| ζ | depth downwards from the surface | m |
| ψ | pressure head (negative when unsaturated) | m |
| θ | volumetric water content | — |
| f | downward flux | m/s |
| $`K`$, $`K_s`$ | hydraulic conductivity and saturated conductivity (100 mm/h) | m/s |
| $`\theta_s`$, $`\theta_r`$ | saturated and residual water content (0.5, 0.1) | — |
| $`\psi_m`$ | pressure head where $`S_e`$ = 0.5 (−0.5) | m |
| σ | standard deviation of the distribution of ln(−ψ) (1.5) | — |
| $`S_e`$ | effective saturation $`(\theta-\theta_r)/(\theta_s-\theta_r)`$ | — |
| $`q_0`$, $`\psi_0`$ | flux of the initial steady drainage (1 mm/h) and its pressure head | m/s, m |
| $`F_0`$, $`F_j`$ | cumulative flux at the top and at face j | m |
| $`D_i`$, $`S_i`$, $`d_i`$ | cumulative drainage, storage and soil depth of cell i | m |
| $`B_j`$ | integral of θ down to depth $`\zeta_j`$ | m |
| $`A_i`$, $`A_{\mathrm{tot}}`$ | cell area (100) and total area (2400) | m² |
| $`V_D`$, $`V_S`$, $`V_{\mathrm{ext}}`$ | cumulative drainage, storage and outflow from the system of the zone | m³ |
| q, L | top flux of fixed (10 mm/h) and column depth (1) | m/s, m |
| $`d_{\mathrm{wt}}`$ | depth of the water table in hydro (0.5) | m |
| $`r_{\mathrm{mb}}`$ | budget of the non-linear residual, vz_mb_rate (1e-11) | m/s |

## Pass criteria

`Run.sh` performs the following 9 items in order, and the test passes when all are met. $`t_k`$ are the record times of the
CSV files (every 600 s in the base run) and $`t_1`$ is the first record (600 s).

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number in `Log.txt`, `vz_zone.csv` and
`vz_column.csv` of `result/` is compared with the number at the same position in the same file of `reference/`. All columns are
compared, including column 6 of `Log.txt` (Runge) and the budget residual `residual` of `vz_zone.csv`. $`a`$ is the
computed value, $`b`$ the reference value and $`\delta`$ the last printed digit of that number; with `ULP=0` and `RTOL=0`, every
number must agree in all digits. If `param.txt` differs from `reference/param.txt`, the comparison is reported as impossible
and stops.

```math
\mathrm{round}\!\left(\frac{|a - b|}{\delta}\right) \le 0
```

The contents of `vz_zone.csv` and `vz_column.csv` are also checked by items 2–8.

**2. Analytical properties of the base run** (`Check_vzcol.py base`). (a) For the records of the steady phase
($`t_k \le 3600`$ s), X is $`F_0`$, the cumulative flux at the bottom and $`D_d`$ at the 6 depths; $`S_d`$ is the storage at the
6 depths.

```math
\max_{k,\,X} \frac{\left| X(t_k) - q_0 t_k \right|}{q_0 t_k} < 10^{-9}, \qquad \max_{k,\,d} \left| S_d(t_k) - S_d(t_1) \right| < 10^{-12}\ \mathrm{m}
```

(b) For all records from the second one and the 6 depths, the departure from depth-wise conservation stays within the
residual budget.

```math
\max_{k,\,d}
\frac{\left| \left[S_d(t_k) - S_d(t_1)\right] - \left[F_0(t_k) - F_0(t_1)\right] + \left[D_d(t_k) - D_d(t_1)\right] \right|}
{r_{\mathrm{mb}}\,(t_k - t_1) + 10^{-12}} \le 1
```

(c) There are at least 2 profile files (6 h and 12 h), and in all their layers θ and K agree with the Kosugi values
$`\theta_{\mathrm{K}}(\psi)`$ and $`K_{\mathrm{K}}(\psi)`$ computed with Python's `math.erfc`. Equation (21) is checked in the
layers where $`S_e`$ made from the output θ satisfies $`10^{-6} < S_e < 1 - 10^{-6}`$ ($`Q^{-1}`$ is the inverse function of
`statistics.NormalDist`).

```math
\max \frac{\left| \theta - \theta_{\mathrm{K}}(\psi) \right|}{\theta_{\mathrm{K}}(\psi)} < 10^{-12}, \qquad \max \frac{\left| K - K_{\mathrm{K}}(\psi) \right|}{K_{\mathrm{K}}(\psi)} < 10^{-10}, \qquad \max \frac{\left| K/K_s - S_e^{1/2}\{Q[Q^{-1}(S_e)+\sigma]\}^2 \right|}{K/K_s} < 10^{-8}
```

(d) At 6 h and 12 h, the area sums of the quantities read from the profile at the soil depth of each cell agree with the
aggregated zone values. The balance residual R (residual in `vz_zone.csv`;
$`R = V_S - V_{S0} - V_{\mathrm{in}} + V_D - V_{\mathrm{corr}}`$) stays within the budget in all records.

```math
\frac{\left| \sum_i A_i S_i - V_S \right|}{V_S} < 10^{-12}, \qquad \frac{\left| \sum_i A_i D_i - V_D \right|}{V_D} < 10^{-11}, \qquad \max_k \frac{\left| R(t_k) \right|}{r_{\mathrm{mb}}\,t_k\,A_{\mathrm{tot}} + 10^{-9}\,V_{\mathrm{in}}(t_k)} \le 1
```

(e) $`F_0`$ agrees with the rain $`P(t)`$ built independently from the rainfall table (the value is updated at t = 0 and at the
steps that are multiples of 60 s and used until the next update), and S_total of the Log (the rows every 30 min, except
t = 0) agrees with the ledger equation.

```math
\max_k \frac{\left| F_0(t_k) - P(t_k) \right|}{P(t_k)} < 10^{-12}, \qquad \max_k \left| S_{\mathrm{total}}(t_k) - S_{\mathrm{total}}(0) - F_0(t_k) + \frac{V_{\mathrm{ext}}(t_k)}{A_{\mathrm{tot}}} \right|
< 5\times10^{-14} + r_{\mathrm{mb}} \times 43200\ \mathrm{s}
```

**3. Steady solution with a fixed-pressure bottom** (fixed). In all layers of the profile after 10 days (layer centres
$`\zeta_j`$), ψ agrees with the quadrature, and the bottom flux between the last 2 records (1 hour) agrees with the top flux.
The quadrature takes 400 RK4 steps from ζ = L to $`\zeta_j`$.

```math
\max_j \left| \psi_j - \psi_{\mathrm{RK4}}(\zeta_j) \right| < 5\times10^{-4}\ \mathrm{m}, \qquad \frac{\left| f_b - q \right|}{q} < 10^{-6}, \qquad f_b = \frac{F_{\mathrm{bottom}}(t_N) - F_{\mathrm{bottom}}(t_{N-1})}{t_N - t_{N-1}}
```

**4. Time convergence** (tight). The number of records is the same, and for each of $`D_d`$ at the 6 depths, $`F_0`$ and the
cumulative flux at the bottom, the largest difference from the base run divided by the largest value of that quantity in the
base run stays within the tolerance.

```math
\max_{X,\,k} \frac{\left| X^{\mathrm{base}}(t_k) - X^{\mathrm{tight}}(t_k) \right|}{\max_k \left| X^{\mathrm{base}}(t_k) \right|}
\le 2\times10^{-3}
```

**5. Area-average mode** (avg). The same formula as item 4 with a tolerance of $`10^{-12}`$.

**6. Cells with zero soil depth** (sd0). Cells with zero soil depth exist (3 cells), and the 3 inequalities of item 2(d) hold
with the soil depths of `sd_zero.txt`.

**7. Static hydrostatic solution** (hydro). In all layers of the profile after 1 day,
$`\left|\psi - (\zeta - d_{\mathrm{wt}})\right| < 10^{-12}`$ m, and the absolute cumulative flux at every face is below
$`10^{-12}`$ m. In all records of `vz_column.csv`, $`F_0`$ is exactly 0 and the absolute cumulative flux at the bottom is below
$`10^{-12}`$ m.

**8. Trial defaults** (dflt, tyx). The screen of dflt shows the 6 adopted items (from
`vz: vz_ks_mmh(1) = 180.0000 mm/h (default)` to `vz: vz_q0_mmh(1) = 0.1000 mm/h (default)`) and the line
`uses the trial Kosugi set`. 5 files (`Log.txt`, `vz_zone.csv`, `vz_column.csv` and the 2 profiles) are byte-identical to
those of tyx.

**9. A partial set stops** (partial). `encflow` stops with a non-zero exit code, and the screen shows
`give all five Kosugi parameters`.

`Run_MPI.sh N` compares `Log.txt` and the 2 CSV files of the base run on N ranks (default 2; N ≤ 4 because there are 8 rows)
with the serial reference under the same condition (ULP = 0), evaluates item 2, also compares the 2 CSV files byte for byte with
a 1-rank run of the same binary, and runs avg with MPI to evaluate item 5.

## Results

![Results: drainage rates at the output depths, profiles, steady and static solutions of the fixed-pressure columns](figs/result.webp)

**Figure 2** (a) Drainage rates at the output depths (10-min differences of the cumulative drainage) and rain. The dashed line
is the theoretical value $`q_0`$ of the steady phase. (b) Pressure-head profiles of the base run. The dashed line is the
uniform initial $`\psi_0`$. (c) Columns with a fixed-pressure bottom: fixed computed (dots) and the quadrature (solid line),
hydro computed (squares) and the static solution ψ = ζ − 0.5 (dashed line). (d) Differences between the computations and the
solutions in (c). The grey band is the tolerance of item 3.

![Check values: value divided by the tolerance](figs/result_checks.webp)

**Figure 3** Check values printed by `Check_vzcol.py`, divided by their tolerances (log scale). The grey band is the pass
range, and open circles are items whose value is 0. The budget-ratio items (2(b), the residual of 2(d) and the residual of
6) are ratios already.

| Item | Check value | Tolerance |
|---|---|---|
| 1. reference (Log.txt, 2 CSV files) | all numbers agree (identical) | ULP = 0 |
| 2(a) cumulative fluxes and storage change of the steady phase | relative 9.76e-16, 0 m | 1e-9, 1e-12 m |
| 2(b) depth-wise conservation | budget ratio 2.38e-4 | 1 |
| 2(c) θ, K and eq. (21) of the Kosugi model | relative 4.44e-16, 1.44e-15, 3.15e-15 | 1e-12, 1e-10, 1e-8 |
| 2(d) zone storage and drainage (6 h / 12 h) | relative 1.29e-15, 1.89e-16 / 1.94e-16, 4.30e-16 | 1e-12, 1e-11 |
| 2(d) zone balance residual | budget ratio 2.31e-5 | 1 |
| 2(e) rain at the top, S_total ledger | relative 3.07e-14, 9.10e-12 m | 1e-12, 4.3e-7 m |
| 3. ψ and bottom flux of fixed | 1.13e-4 m, relative 2.30e-14 | 5e-4 m, 1e-6 |
| 4. difference from tight | relative 2.56e-4 | 2e-3 |
| 5. difference from avg | relative 1.25e-14 | 1e-12 |
| 6. storage, drainage (6 h / 12 h) and residual of sd0 | 6.41e-16, 5.95e-16 / 1.12e-16, 1.35e-15, budget ratio 4.27e-5 | 1e-12, 1e-11, 1 |
| 7. ψ and cumulative fluxes of hydro | 5.55e-17 m, 1.56e-17 m | 1e-12 m, 1e-12 m |
| 8. trial defaults | 6 lines shown and 5 files byte-identical | identical |
| 9. partial set | stops with the reason | stop |

- Of the 101.0 mm of rain, 55.1 mm has left the zone out of the system by 12 h, and the remaining 45.9 mm is stored in the
  column (S_total from 0.4429 m to 0.4888 m). The balance residual at 12 h is 2.1e-8 m³ (8.8e-12 m as a column equivalent),
  and the ledger error (9.1e-12 m in item 2(e)) is of the size of this residual.
- The drainage rate peaks at 49.4 mm/h at 3.0 h at depth 0.5 m, 14.0 mm/h at 4.8 h at 1.0 m and 8.9 mm/h at 7.2 h at 1.234 m
  (Figure 2 (a)). The front (the deepest layer that departs from $`\psi_0`$ by 1 mm or more) is at 1.41 m at 6 h and at 2.06 m
  at 12 h (Figure 2 (b)).
- The drainage at depth 2.0 m has just begun to rise, to 1.13 mm/h at the end of the 12 h, and at 2.9 m and at the column
  bottom (3 m) it stays at $`q_0`$ for the whole 12 h. Item 2(b) at these 2 depths and the read-out of the 4 cells deeper than
  2.2 m do not include the passage of the front.
- The storage change of the steady phase is exactly 0, and the cumulative fluxes agree with $`q_0 t`$ to the size of rounding
  errors.
- The difference of fixed from the quadrature is largest, 0.113 mm, at ζ = 0.905 m near the bottom (Figure 2 (d)). It is the
  discretisation error of the 1 cm layers and the arithmetic mean of the face conductivity (the default `f_vz_kface = 1`)
  where ψ rises quickly to 0. It uses 23 % of the tolerance, the smallest margin among the items. With the harmonic mean
  (`f_vz_kface = 2`) the difference drops to 1.7e-5 m (developer.md §87.3; not run in this test).
- The difference from the rerun with a quarter of the time-error tolerances is 0.026 % (13 % of the tolerance).

## Limitations

- There is one column and one zone. Zone outlets (distribution to receiving cells), several columns and zones, shared
  columns, and save and restart are checked in [test/vzzone](../../vzzone/en/README.md).
- The Kosugi parameters are illustrative values for the test. The plausibility of the soil properties and the reproduction
  of the cases of the original paper are seen in [examples/vz_tani2023](../../../examples/vz_tani2023/en/README.md).
- The response to changing rain (time and size of the drainage peaks, propagation of the front) has no analytical solution.
  It is checked only by conservation and by the difference from the rerun with a quarter of the tolerances. The time
  integration error is not compared with an exact solution.
- For the column with free drainage at the bottom, only the exact solution of the steady phase (rain = $`q_0`$) is compared.
  Free drainage after the front reaches the bottom is not part of the 12 h computation.
- The regression covers `Log.txt`, `vz_zone.csv` and `vz_column.csv`. The reference holds the values of the default build
  (`OPT = strict` in `make.inc`) run with gfortran 13.3 and glibc 2.39 (Ubuntu 24.04); the results of gfortran 14.2 in the
  same environment agree with it in every digit. The `erfc` used for the effective saturation is a function of the math
  library (libm), and the rounding of its last bit changes with the glibc version (between 2.39 and 2.43, the values differ by
  1 to 3 units of the last bit for about 20 % of the arguments from −6 to 6).
  With glibc 2.43 (Ubuntu 26.04; the same whether built with gfortran 15.2 or running the gfortran 13.3 executable), 4 values
  of `Log.txt` differ by 1 quantum (relative 2e-14) and the values of the CSV files by relative 8.3e-14 or less (the budget
  residual `residual`, which is close to 0, by 3.0e-12 m³ or less in absolute terms), and the comparison of `Run.sh` FAILs.
  Allowing 1 quantum with `ULP=1` does not make the CSV files pass: written with 16 digits, they differ by up to hundreds of
  quanta (by many orders of magnitude more for the residual `residual` close to 0), and the tolerance does not apply at the
  end of each row of `vz_column.csv`, where a value and the integer columns follow each other without spaces. With
  `FILES=Log.txt ULP=1 ./Run.sh`, which limits the comparison to `Log.txt`, the comparison and all checks of `Check_vzcol.py`
  pass. `-Ofast` builds (`make OPT=fast`) are not compared with the reference (developer.md §169).
- The tolerances assume double precision. In a single-precision build, the rounding of input values and the printed digits
  of the Log make `Check_vzcol.py` fail (not a defect of the model; developer.md §87.3).

## How to run

```
make
./Run.sh            # serial (9 runs and the checks in under 1 min). Compares Log.txt and the 2 CSV files with the reference (ULP = 0) and evaluates items 2–9
./Run_MPI.sh 2      # MPI (N ranks; N ≤ 4 because there are 8 rows)
python3 Fig.py      # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

The reference is remade with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md). The
CI on every push (`ci.yml`) runs it serially and with MPI on 2 ranks, and the nightly CI (`nightly.yml`) runs it serially,
with MPI on 1, 2 and 4 ranks and in a `-fcheck=all` build.

| File | Contents |
|---|---|
| `param.txt` | parameters of the base run (items 1, 2) |
| `param_fixed.txt` and 7 more | parameters of each configuration (fixed, tight, avg, sd0, hydro, dflt, tyx, partial) |
| `data_vzcol/` | soil depths (`sd.txt`, `sd_zero.txt`) and zone numbers (`zone.txt`; all cells 1) |
| `Run.sh`, `Run_MPI.sh` | runs, comparison with the reference (item 1) and items 2–9 |
| `Check_vzcol.py` | items 2–8 (standard library only) |
| `reference/` | `Log.txt`, `vz_zone.csv`, `vz_column.csv` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (Figure 3 collects the values by running the functions of `Check_vzcol.py`) |
| `result/`, `result_<configuration>/` | results (`Log.txt`, `vz_column.csv`, `vz_zone.csv`, profiles `vzprof_1_*.csv`) |
| `Screen_<configuration>.log` | screen output of each configuration (read by items 8 and 9) |

## Related documents

- [Vertical unsaturated flow (VZ) runoff](../../../docs/en/users_guide/vz.md) — how it works, read-out of zones, output, parameters and the basis of their defaults
- developer.md §87.2 (implementation), §87.3 (verification), §87.6 (check against the original Kosugi paper), §87.7 (trial defaults),
  §10 (the last digit of `-Ofast` builds and the compiler version), §169 (the default build and the reference), §172.8 (the
  comparison range of the reference)
- [test/vzzone](../../vzzone/en/README.md) — zones, shared columns, outlets, save and restart
- [examples/vz_tani2023](../../../examples/vz_tani2023/en/README.md) — reproduction of the cases of Tani (2023)

## References

[^tani2023]: Tani, M. (2023): Reevaluating the runoff mechanisms of small mountainous catchments by applying a new storm-runoff model based on the vertical unsaturated flow (in Japanese with English abstract). *Journal of Japan Society of Hydrology and Water Resources*, 36(1), 20–51. doi:10.3178/jjshwr.36.1741 (the VZ runoff model; the trial defaults are the Tatsunokuchi-yama soil of Table 2)
[^kosugi1996]: Kosugi, K. (1996): Lognormal distribution model for unsaturated soil hydraulic properties. *Water Resources Research*, 32(9), 2697–2703. doi:10.1029/96WR01776 (equations (7), (8), (14), (20) and (21))
[^celia1990]: Celia, M. A., Bouloutas, E. T. and Zarba, R. L. (1990): A general mass-conservative numerical solution for the unsaturated flow equation. *Water Resources Research*, 26(7), 1483–1496. doi:10.1029/WR026i007p01483
