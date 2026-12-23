# test/wqwash — Buildup and washoff of the surface pool, and the components of the pool

> English mirror of test/wqwash/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check tests whether the amount of the surface buildup pool of
[water quality](../../../docs/en/users_guide/wq.md#surface-buildup--washoff-nonlinear-l-q) (the substance that accumulates
between rains and is washed off by rain and flow; `wq_bd*`, `wq_wash_*`) changes as the exact solution of its equations. For
`wq_pool_frac`, which splits the pool into components that wash off at different rates, it also tests whether the result of
one run is the sum of separate runs, one per component. Eight runs, each of which takes out one of the raindrop term, the
shear term, the buildup and the settling back into the pool, are compared with exact solutions, with the solution of ordinary
differential equations and with the mass ledger. Save and restart, and the stops for wrong settings, are checked as well.

The amount of the pool agrees with the exact solution to within 10⁻⁷ of the initial amount. One run with two components
agrees with the sum of the two separate runs to 2.0×10⁻⁸ for the pool and to 1.6×10⁻⁶ for the amount that flowed out. Only
the concentration of the water differs, by 0.8 % of its maximum, because the limiter of the advection scheme is not
proportional to the concentration. As an unfavourable point, washoff stops in cells whose depth is at or below `dd` (1 mm by
default). In the row at the upstream edge, where the depth falls to 0.5 mm during the weak rain, 8 % of the initial amount
remains in excess of the theory.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the paved plane, cross section of the two channels, schematic of the closed water body](figs/setup.svg)

**Figure 1** Setup. (a) The paved plane for the raindrop term. The initial pool is 0, 100 and 300 kg/ha in three zones from
the west. (b) Cross section of the two channels for the shear term. The bed shear stress τ exceeds the critical value τc only
in the northern channel, 1.0 m deep. (c) The closed water body for the settling back into the pool.

| Configuration | Input | What is checked | Grid and terrain | Duration |
|---|---|---|---|---|
| rain | `param_rain.txt` | Raindrop term. Two components (12 % at 500 /m, 88 % at 60 /m) | 18 × 24 cells (Δx = 5 m), slope of 0.005 to the south, free outflow at the south edge | 30 min, Δt = 1 s |
| raina, rainb | `param_raina.txt`, `param_rainb.txt` | The two components of rain in two separate runs | same | same |
| rain1 | `param_rain1.txt` | Raindrop term. One component (60 /m). `dd` at its default of 1 mm | same | same |
| shear | `param_shear.txt` | Shear term. Two components (2×10⁻³ /s and 2×10⁻⁴ /s, τc = 4 N/m²) | 40 × 9 cells (Δx = 10 m), slope of 0.001 to the east, two channels of 4 rows (uniform flow 1.0 m and 0.3 m deep) | 60 min, Δt = 1 s |
| build | `param_build.txt` | Buildup with an upper limit. Two components. The rate is 5 in the northern half and 10 kg/ha/day in the southern half, the limit 50 kg/ha | 12 × 8 cells (Δx = 10 m), dry flat plane | 20 days, Δt = 600 s |
| buildlin | `param_buildlin.txt` | Buildup without a limit. One component, 5 kg/ha/day | same | same |
| settle | `param_settle.txt` | Settled substance returning to the pool (2 m/day), washoff by rain (two components) and decay (half-life of 2 days) | 10 × 8 cells (Δx = 10 m), closed water body 0.5 m deep | 24 h, Δt = 10 s |

- The rain is 60, 20 and 100 mm/h for about 10 minutes each (29 mm in total) in the four rain runs, and 10 mm/h from 12 h on
  in settle.
- The four rain runs start with 2 mm of water. Washoff works in cells with water, and this makes all cells wash off from the
  start. rain, raina and rainb set `dd` to 0.1 mm so that the thin flow at the upstream edge also counts as water.
- The pool of shear is placed only in columns 11–30, away from the two ends where the stage is prescribed.
- The initial pool of build is 0, 20 and 80 kg/ha in three zones from the west. The eastern zone starts above the limit.

## Theory

Let $`B_k`$ be the amount of component $`k`$ of the pool, $`f_k`$ its fraction (they sum to 1) and $`B_0`$ the initial total.
Each component is washed off with its own coefficients.

```math
\frac{dB_k}{dt} = -\left[k_{r,k}\,P + k_{f,k}\,\max\!\left(\frac{\tau}{\tau_c} - 1,\ 0\right)\right] B_k,
\qquad B_k(0) = f_k B_0
```

$`P`$ is the rain intensity, $`k_{r,k}`$ the raindrop coefficient, $`k_{f,k}`$ the shear coefficient and $`\tau_c`$ the critical
shear stress. As the coefficients do not change in time, the total depends only on the accumulated rain $`R`$ and the
accumulated excess of the shear $`I`$, not on the rain intensity or on how the flow changes.

```math
B(t) = B_0 \sum_k f_k \exp\left(-k_{r,k} R - k_{f,k} I\right),
\qquad
R = \int P\,dt,
\qquad
I = \int \max\!\left(\frac{\tau}{\tau_c} - 1,\ 0\right) dt
```

The bed shear stress is $`\tau = \rho g n^2 V^2 / h^{1/3}`$ from the Manning formula, and $`\tau = \rho g h S`$ in uniform flow
($`S`$ is the slope).

The buildup is of the saturating type with a rate $`r`$ and an upper limit $`B_{\max}`$. When the pool is split into
components, both the rate and the limit are split by the fractions. The time constant $`B_{\max}/r`$ is then the same for every
component, so the total follows the same equation as without the split. A pool that starts above the limit does not change.

```math
\frac{dB}{dt} = r\left(1 - \frac{B}{B_{\max}}\right)
\quad\Rightarrow\quad
B = B_{\max} - (B_{\max} - B_0)\,e^{-r t / B_{\max}},
\qquad
B = B_0 + r t\ \ \text{(no limit)}
```

When the settled substance returns to the pool (`f_wq_settle = 1`), it is split into the components by the fractions
$`f_k`$ (a simplification of ENCflow's own; the substance in the water does not keep the components apart). In still water, the
amount in the water column $`S`$ (g/m²) and $`B_k`$ follow coupled ordinary differential equations ($`v_s`$ is the settling
velocity, $`h`$ the depth and $`k`$ the decay coefficient).

```math
\frac{dS}{dt} = -\frac{v_s}{h} S - k S + \sum_k k_{r,k} P B_k,
\qquad
\frac{dB_k}{dt} = f_k \frac{v_s}{h} S - k B_k - k_{r,k} P B_k,
\qquad
h = h_0 + R(t)
```

## Pass criteria

`Check_wqwash.py` (theory and ledger), `restart_check.sh` (restart), `Run.sh` (wrong settings) and `Run_MPI.sh` (parallel)
judge the results. $`B_0`$ is the maximum of the initial pool (300 kg/ha).

| | Configuration | Criterion |
|---|---|---|
| 1 | rain1 | \|B − theory\| ≤ 10⁻⁶ B₀ in all cells except the row at the upstream edge, at 6 times |
| 2 | rain | \|B − theory\| ≤ 10⁻⁶ B₀ in all cells at 6 times. The amount of each component (wq.csv) agrees with the theory to within 10⁻⁶ of its initial value at 61 times |
| 3 | rain and raina + rainb | Difference of the pool ≤ 10⁻⁶ B₀, of the concentration ≤ 0.02 of its maximum, of the amount that left at the south edge ≤ 10⁻⁴ of it |
| 4 | shear | \|τ/(ρghS) − 1\| ≤ 0.04. In the northern channel, starting from the I obtained from B at 20 min, the difference from the theory with the computed τ is ≤ 10⁻⁶ B₀ at 8 times from 25 to 60 min. Change of B in the southern channel ≤ 10⁻⁶ B₀ |
| 5 | build, buildlin | \|B − theory\| ≤ 10⁻⁶ B_max at 10 times. Change in the zone that starts above the limit ≤ 10⁻⁶ B_max |
| 6 | settle | Difference of the water column and the two components from the solution of the ordinary differential equations (fourth-order Runge–Kutta) ≤ 10⁻³ of the initial amount at 145 times |
| 7 | the 8 runs | Difference between the initial amount + inputs − outputs and what remains ≤ 10⁻⁶ of the total. Difference between the sum of the components and the pool ≤ 10⁻⁶ of it |
| 8 | rain | The final state (state.dat, swflow_enc.dat, wq.dat) of a run saved and restarted at 15 min is byte-identical to the straight run. A restart with a different number of components stops |
| 9 | 6 wrong settings | They stop at the start and give the reason (fractions that do not sum to 1, a negative fraction, a number of coefficients that differs from the number of components (more, fewer), no washoff coefficient, combination with the precipitate `wq_csat`) |
| 10 | the 8 runs | The output files of N ranks are byte-identical to those of 1 rank and of the serial run |

The comparison of shear starts at 20 min to leave out the washoff before the flow, which starts slowly, becomes steady.

## Results

![Comparison with theory: fraction left against the accumulated rain, washoff by shear, buildup, settling back](figs/result.svg)

**Figure 2** Points are the computation, lines the theory. (a) Raindrop term. The points follow one curve against the
accumulated rain even though the intensity changes on the way. The open symbols are the row at the upstream edge of rain1, in
which `dd` is the default 1 mm and washoff stops during the weak rain. (b) Shear term. (c) Buildup. (d) Settling back and
decay. During the first 12 hours the substance settles into the pool; when the rain starts, the fast component returns to the
water first.

| Criterion | Quantity | Value | Limit |
|---|---|---|---|
| 1 | Pool of rain1 against the theory | 1.7×10⁻⁸ B₀ | 10⁻⁶ |
| 2 | Pool of rain, and amount of each component, against the theory | 2.4×10⁻⁸ B₀, 3.8×10⁻⁸ | 10⁻⁶ |
| 3 | One run against the sum of two runs: pool, concentration, amount that flowed out | 2.0×10⁻⁸ B₀, 8.0×10⁻³ of the maximum, 1.6×10⁻⁶ | 10⁻⁶, 0.02, 10⁻⁴ |
| 4 | τ against uniform flow, pool of the northern channel against the theory, change in the southern channel | 0.020, 6.2×10⁻⁸ B₀, 0 | 0.04, 10⁻⁶, 10⁻⁶ |
| 5 | Pool of build and buildlin against the theory | 3.8×10⁻⁸ B_max, 0 | 10⁻⁶ |
| 6 | Water column, fast and slow components against the solution of the ordinary differential equations | 1.6×10⁻⁴, 1.6×10⁻⁵, 1.4×10⁻⁴ | 10⁻³ |
| 7 | Closure of the ledger, sum of the components | 3.6×10⁻⁸, 4.9×10⁻⁸ | 10⁻⁶ |

- The differences of the pool in criteria 1–5 and those of criterion 7 are of the size of the rounding of the output
  (single precision in the fields, 8 digits in the ledger). The difference of criterion 6 comes from computing washoff,
  decay and settling one after another within a step (10 s). The reasons for the differences of the concentration
  (criterion 3) and of τ (criterion 4) are given under [Limitations](#limitations).
- The fraction left at the end is 15.1 % in rain, 17.2 % in rain1 (without the row at the upstream edge) and 32 % in the
  northern channel of shear.
- The restart (criterion 8) and the wrong settings (criterion 9) all behave as expected. In parallel (criterion 10), 1, 2 and
  4 ranks are byte-identical to the serial run.

![Outflow: rain and outflow over time, and concentration of the outflow (one run, sum of two runs, one component)](figs/result_outlet.svg)

**Figure 3** Outflow of rain. (a) Rain, and the discharge through the transect near the south edge (divided by the area). (b)
Concentration of the water that passes the transect. The single run with two components (line) and the sum of the two separate
runs (points) coincide. With two components, the first peak of the concentration is 1.3 times that with one component.

## Limitations

- **This check only confirms that the equations are computed as written.** Whether the equations and the coefficients fit
  real washoff is the subject of the [street_washoff example](../../../examples/street_washoff/en/README.md), which compares
  them with an experiment on a full-scale street.
- **Washoff stops in cells whose depth is at or below `dd`.** With the default of 1 mm, the depth of the row at the upstream
  edge falls to 0.5 mm during the rain of 20 mm/h, and in that row alone 7.8 % of the initial amount remains in excess of the
  theory. For thin flow such as on a paved surface, set `dd` (and `dv`) smaller.
- **The difference in concentration between one run and the sum of two runs does not become 0.** The limiter of the default
  advection scheme (MUSCL) is not proportional to the concentration. With `f_scalar_scheme = 1` (first-order upwind) the
  difference is 10⁻⁷ of the maximum. The amount of the pool agrees with either scheme.
- The fractions of the components are uniform in space. The settled substance returns with the same fractions, so when
  washoff and settling repeat, the settled part gets some of the fast component again.
- The flow for the shear term is only uniform flow in straight channels. The difference of 2 % from the uniform-flow formula
  arises because the flow in a channel 400 m long with prescribed stages at both ends does not become completely uniform. The
  theory of the washoff in criterion 4 uses the computed τ.
- Cells with a sub-grid channel width, a porosity of houses or trees, and combinations with dams or sewers are not checked.

## How to run

```bash
make                 # links to encflow / encflow_mpi
./Run.sh             # serial. About 30 seconds
./Run_MPI.sh 2       # MPI (N <= 4)
python3 Fig.py       # figures (needs numpy and matplotlib; English versions: python3 Fig.py en)
```

`Run.sh` makes the input fields (`data_wqwash/`) with `make_wqwash.py`. The conditions used in the theory are also in this
file, and `Check_wqwash.py` and `Fig.py` read them.

## Related documents

- [Surface buildup + washoff in the water quality chapter](../../../docs/en/users_guide/wq.md#surface-buildup--washoff-nonlinear-l-q) (parameters and use)
- [Surface buildup and washoff in the explanation of the water quality model](../../../docs/en/users_guide/wq_models.md#5-surface-buildup-and-washoff) (equations and sources of the coefficients)
- [The street_washoff example](../../../examples/street_washoff/en/README.md) (comparison with an experiment on a full-scale street; one and two components)
- [test/wqsalt](../../wqsalt/en/README.md) (check of `wq_csat` and `wq_kdis`, which use the pool for the precipitate)
- [Development record §206](../../../docs/developer/206.md) (in Japanese)
