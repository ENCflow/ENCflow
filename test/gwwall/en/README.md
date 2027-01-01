# test/gwwall — Thin cutoff wall against theory: tidal response, steady flow, overflow and the salt wedge

> English mirror of test/gwwall/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A wall that is much thinner than the grid spacing, such as the cutoff wall of a subsurface dam or a sheet-pile wall, can be placed on
the faces between cells with a leakance (hydraulic conductivity of the wall ÷ its thickness) and a crest elevation (the
**thin cutoff wall**, `f_gwwall = 1`). This test compares the tidal response across the wall, the steady flow through the
wall, the flow over the crest, and the stopping of a salt wedge with theory. On the inland side of the wall the amplitude
of the tidal response is within 0.52 % and its lag within 0.019 hours of the theory, and the steady water table is within
0.0003 m of the exact solutions. The equations are in
[groundwater models §10](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1) and the settings in
the [groundwater chapter](../../../docs/en/users_guide/gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall).

The comparisons are with periodic solutions, exact steady solutions and the water balance, not with observations (for
observations see the example [subsurface_dam](../../../examples/subsurface_dam/en/README.md)). There is no reference; pass
or fail is decided by the check `Check_gwwall.py`.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Set-up: sections and plan of the configurations](figs/setup.svg)

**Figure 1** Set-up. The orange line is the cutoff wall (dotted: the part above the crest, where there is no wall). (a)
Tidal response. The wall stands 45 m from the centre of the cell whose level is prescribed. (b) Steady flow between two
fixed levels. (c) Flow in plan. Left: a wall parallel to the flow; right: a wall on the staircase boundary at 45°. (d)
Storage and overflow after a wall is built in an aquifer with recharge. (e) Tidal response of an aquifer filled with salt
water. (f) A wall in the lower half of a coastal aquifer with recharge, while sea water enters.

There are nine configurations; fill starts from the final state of fill0. Each configuration places strips three columns
wide, separated by cells outside the domain, side by side in one grid and computes them together, changing only the wall
(plan and none have two regions in plan view; bed and fill have one strip).

| Configuration | Grid, time | Flow | Wall | Criteria |
|---|---|---|---|---|
| tide | Δ = 10 m, Δt = 31.05 s, 8 M2 cycles | M2 tide of ±0.2 m (12.42 h). Aquifer base at −40 m | strip 1: leaky, λ = 2.5e-6 1/s (K/λ = 400 m); strip 2: impervious; strip 3: no wall | 1 |
| steady | Δ = 5 m, Δt = 20 s, 3.5 days | levels fixed at 12 m and 8 m, 60 m apart | strip 1: λ = 1e-5 1/s (K/λ = 100 m); strip 2: impervious, crest 10 m; strip 3: λ = 1e-5 1/s, crest 10 m; strip 4: no wall; strip 5: strip 1 along x | 2 |
| bed | as steady | one strip of steady | at the 12-m end the leakance form of the streambed exchange (K/λ_b = 50 m) and a wall with λ = 1e-5 1/s coincide | 2 |
| plan | Δ = 5 m, Δt = 20 s, 2.3 days | a rectangle with levels fixed at 12 m and 8 m, and the same rotated by 45° | rectangle: impervious wall parallel to the flow; rotated rectangle: λ = 1e-5 1/s on the staircase boundary in the middle | 3 |
| fill0, fill | Δ = 10 m, Δt = 100 s, 93 and 58 days | 300 m long, level fixed at 5 m, recharge W = 1e-7 m/s | fill0: none; fill: impervious, crest 8 m, 95 m from the end | 4 |
| none | as plan, 11 hours | as plan (on the way from the initial level of 10 m) | on the boundaries of plan, an impervious wall with its crest at −1 m, below the aquifer base (0 m) = no face has a wall | 7 |
| salt | Δ = 10 m, Δt = 31.05 s, 8 M2 cycles | sea level ±0.2 m. The whole aquifer is salt water, base at −20 m | strip 1: λ = 1e-5 1/s (K/λ = 100 m) on the coastline; strip 2: impervious at 50 m; strip 3: no wall; strip 4: impervious at 50 m, crest −10 m | 5 |
| barrier | Δ = 5 m, Δt = 15 s, 23 days | recharge W = 8e-7 m/s, 150 m long, base at −20 m. Fresh water at the start | strip 1: impervious, 25 m from the coastline, crest −10 m; strip 2: no wall | 6 |

In every configuration the hydraulic conductivity is K = 1e-3 m/s and the specific yield Sy = 0.1. The Green-Ampt
infiltration capacity is 1 m/s, so that the refilling of the prescribed-level cells and the recharge are done within the
step. The strips called "no wall" have a crest below the base of the aquifer on the wall faces: the wall code is run and
must have no effect. The surface water of the fixed-level cells is kept still by a threshold depth `dd` larger than its
depth.

## Theory

**Factor of the wall.** On a face with a wall the Darcy flow between the two cells is multiplied by a factor $`F`$. Of the
saturated zone on the side with the higher head, the share $`r`$ above the crest flows as without a wall, and the rest
flows through the aquifer and the wall in series.

```math
F = r + (1 - r)\,\frac{\lambda}{\lambda + K/d_\perp},
\qquad
r = \max\left(0,\ \frac{H_u - z_c}{H_u - z_b}\right),
\qquad
\lambda = \frac{K_w}{t_w}
```

The resistance of the wall expressed as a length of aquifer is $`a = K/\lambda`$. Representing a thin wall by its leakance
alone is the same as in the Horizontal-Flow Barrier package of MODFLOW[^hsieh93]. Splitting the cross-section at the crest and
adding the two flows follows a reservoir model of a subsurface dam[^yoshimoto13].

**Periodic solution (tide, salt).** If the amplitude is small compared with the thickness of the aquifer, the complex
amplitude $`\hat h`$ of the level (level = $`\mathrm{Im}(\hat h e^{i\omega t})`$) obeys the following equation. At the wall
the flow is continuous and the level jumps in proportion to $`a`$. The inland end is closed.

```math
\frac{d^2 \hat h}{dx^2} = \mu^2\,\hat h,
\qquad
\mu = (1 + i)\sqrt{\frac{\omega\,S_y}{2\,K\,b}},
\qquad
-\frac{d\hat h}{dx}\Big|_{x_w} = \frac{\hat h(x_w^-) - \hat h(x_w^+)}{a}
```

The decay length $`1/\mathrm{Re}\,\mu`$ is 75.5 m in tide and 54.0 m in salt (in salt the conductivity is
$`1 + \varepsilon`$ times larger because of the density). If the level just seaward of the wall equals the sea level, the
amplitude ratio at the inland face is $`1/\lvert 1 + \mu a \rvert`$. For a wall whose crest is below the mean level (strip 4
of salt) $`F = r = 0.5`$, so $`a = \Delta(1/r - 1) = 10`$ m.

**Steady solution (steady, bed).** The flow $`q`$ is the same everywhere, and the square of the level is a straight line.

```math
q = \frac{K\,(h_1^2 - h_2^2)}{2\,(L + a)}\quad(\text{no crest}),
\qquad
q = \frac{K\,(h_1^2 - h_2^2)}{2\,(L + a + K/\lambda_b)}\quad(\text{bed})
```

For the strips with a crest, $`q`$ is found numerically so that the levels $`h_u`$ and $`h_d`$ of the cells on the two
sides of the wall satisfy $`K (h_u^2 - h_d^2) F(h_u)/(2\Delta) = q`$.

**Plan (plan).** A wall parallel to the flow must not change the flow. On a staircase boundary at 45° the total length of
the faces is $`\sqrt 2`$ times the length of the wall, and in the eight-direction scheme the diagonal links cross the faces
too, so the flow through the wall is $`(2 - d)/\sqrt 2 = 1.179`$ times that of a straight wall ($`d`$ = `gw_diagratio` =
1/3).

**Storage and overflow (fill).** On the inland side of the impervious wall ($`L_u`$ = 210 m) all the recharge is stored
until the level reaches the crest. Afterwards the flow becomes steady, with the inland recharge passing over the crest, and
the seaward side returns to the levels before the wall was built.

```math
\frac{dV}{dt} = W L_u,
\qquad
\frac{K\,(h_u^2 - h_d^2)}{2\,\Delta}\cdot\frac{h_u - z_c}{h_u} = W L_u
```

**Salt wedge (barrier).** Where there is no wall, the interface is the steady solution with the Dupuit approximation and the
Ghyben–Herzberg relation. At the wall only the fresh water above the crest flows.

```math
\frac{K\,(1 + 1/\varepsilon)\,(\eta_{i+1}^2 - \eta_i^2)}{2\,\Delta} = q_i,
\qquad
\zeta = -\frac{\eta}{\varepsilon},
\qquad
q = K\left(D + \frac{\eta_u + \eta_d}{2}\right)\frac{\eta_u - \eta_d}{\Delta}\cdot\frac{\eta_u - z_c}{D + \eta_u}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`K`$, $`S_y`$, $`b`$ | hydraulic conductivity (1e-3) and specific yield (0.1) of the aquifer, saturated thickness (tide 40, salt 20) | m/s, —, m |
| $`K_w`$, $`t_w`$, $`\lambda`$ | hydraulic conductivity, thickness and leakance of the wall | m/s, m, 1/s |
| $`a`$ | resistance of the wall as a length of aquifer, $`K/\lambda`$ | m |
| $`F`$, $`r`$ | flow factor of a face with a wall; share of the upstream saturated zone above the crest | — |
| $`H_u`$, $`z_c`$, $`z_b`$ | upstream water table; elevation of the crest; elevation of the aquifer base (the higher of the two sides) | m |
| $`d_\perp`$, $`\Delta`$ | distance between the centres of the two cells at the face, normal to the face; grid spacing | m |
| $`\hat h`$, $`\omega`$, $`\mu`$ | complex amplitude of the level; angular frequency; complex decay rate | m, 1/s, 1/m |
| $`h_1`$, $`h_2`$, $`L`$ | fixed levels (12, 8) and their distance (60) | m |
| $`h_u`$, $`h_d`$ | levels of the cells upstream and downstream of the wall (from the base) | m |
| $`\lambda_b`$ | leakance of the streambed (2e-5) | 1/s |
| $`W`$, $`L_u`$, $`V`$ | recharge; length inland of the wall (210); inland storage | m/s, m, m² |
| $`\eta`$, $`\zeta`$, $`\varepsilon`$, $`D`$ | water table; elevation of the interface; relative density difference (0.025); depth of the aquifer base below sea level (20) | m, m, —, m |

## Pass criteria

`Check_gwwall.py` reads the maps of groundwater storage Hg*.bil (salt water: Hgs*.bil), divides them by $`S_y`$ to obtain
levels, and compares them.

**1. Tidal response** (tide). The complex amplitude $`\hat H_j`$ (mean of the three columns), fitted to the last four cycles
with a sine and a cosine of 12.42 hours, is compared with the solution $`\hat h_j`$ ($`A`$ = 0.2 m is the tidal amplitude).
The lag difference $`\delta t_j`$ is the phase difference expressed in time. On the inland side the cells whose solution is
at least 2 % of the amplitude just inland of the wall are compared.

```math
\text{sea side}:\ \max_j\frac{\lvert \hat H_j - \hat h_j \rvert}{A} \le 0.005,
\qquad
\text{inland}:\ \max_j\left\lvert \frac{\lvert \hat H_j \rvert}{\lvert \hat h_j \rvert} - 1 \right\rvert \le 0.02,\ \ \max_j \lvert \delta t_j \rvert \le 0.05\ \mathrm{h}
```

Inland of the impervious wall the check is $`\max_j \lvert \hat H_j \rvert / A \le 10^{-6}`$ (no movement).

**2. Steady flow** (steady, bed). The levels of all cells differ by at most 1e-4 m in steady and 1e-3 m in bed (except the
channel cells of bed; see the results). In steady the change of level over the last output interval must also be at most
1e-5 m.

**3. Flow in plan** (plan). In the region with the wall parallel to the flow the levels are within 1e-4 m of the steady
solution without a wall. For the 45° wall, $`h^2/2`$ of the central band is fitted with a straight line on each side and
extended to the wall, and the effective leakance $`\lambda_e`$ obtained from the flow and the jump is compared.

```math
\left\lvert \frac{\lambda_e/\lambda}{(2 - d)/\sqrt 2} - 1 \right\rvert \le 0.03
```

**4. Storage and overflow** (fill0, fill). The levels before the wall is built and in the steady overflow are within 5e-4 m
of the solutions. The restarted run begins from the saved levels (within 1e-6 m), and until the level inland of the wall
reaches the crest the increase of storage equals the accumulated recharge ($`t_c`$ is the last output time before the crest
is reached).

```math
\max_{t \le t_c} \frac{\lvert V(t) - V(0) - W L_u t \rvert}{W L_u t_c} \le 10^{-5}
```

**5. Tidal response of the salt-water aquifer** (salt). The same quantities as in 1, with 0.01 on the sea side and 2 % and
0.05 hours inland. In the solution the conductance between the sea cells and the land is $`(3 - d)/3`$ times that of a wide
coast, the mean over the three columns, because one diagonal link is missing in the columns at the edges of a strip. In
every output the difference between the groundwater storage and the salt-water storage must be
$`\lvert Hg - Hgs \rvert \le 10^{-6}`$ m (the aquifer stays all salt).

**6. Salt wedge** (barrier). The elevation of the interface is within 1.0 m (5 % of the depth of the aquifer) of the
solution seaward of the wall and, in the strip without a wall, up to the toe of the wedge. The step of the level at the
wall is within 2 % of the solution. The salt-water storage inland of the wall is 0 in every cell.

**7. Faces without a wall** (none). Where the crest is at or below the aquifer base there must be no wall. Every Hg*.bil is
identical, byte by byte, to that of the same set-up with `f_gwwall = 0`. So that the comparison is not one between two runs
without flow, the level must also move by at least 0.5 m outside the cells with a prescribed level.

None of the configurations is compared with a reference (no regression test).

## Results

![Results: amplitude ratio and phase lag of the tidal response](figs/tide.svg)

**Figure 2** Tidal response (points = model, lines = theory, orange dotted line = wall). (a)(b) tide. On the sea side the
amplitude grows by reflection at the wall. Just inland of the leaky wall the amplitude falls from 0.51 times the tide
(without a wall) to 0.10 times, and the lag grows by 0.9 hours. (c)(d) salt. The wall on the coastline (strip 1) adds a
resistance between the sea and the aquifer.

![Results: steady levels, 45° wall, storage and overflow, salt wedge](figs/flow.svg)

**Figure 3** (a) Water table of steady. (b) $`h^2/2`$ on the two sides of the 45° wall of plan. The slope of the lines is
the flow and the jump at the wall its resistance. (c) Levels on the two sides of the wall of fill. The crest is reached
after 26 days, and the overflow begins. (d) Steady levels before the wall and during the overflow. (e)(f) Water table and
interface of barrier. Inland of the wall the interface is down at the base of the aquifer.

| Configuration | Quantity | Model | Tolerance | Result |
|---|---|---:|---:|---|
| tide | 1. complex amplitude, sea side (relative to the tide) | 0.0011 | 0.005 | pass |
| tide | 1. amplitude and lag inland: leaky wall | 0.36 %, 0.010 h | 2 %, 0.05 h | pass |
| tide | 1. the same: no wall | 0.24 %, 0.002 h | 2 %, 0.05 h | pass |
| tide | 1. amplitude inland of the impervious wall | 9e-16 | 1e-6 | pass |
| steady | 2. level (5 strips) | 5.5e-7 m | 1e-4 m | pass |
| bed | 2. level | 2.3e-4 m | 1e-3 m | pass |
| plan | 3. level with the wall parallel to the flow | 5.5e-7 m | 1e-4 m | pass |
| plan | 3. leakance ratio of the 45° wall | 1.1791 (expected 1.1785) | 3 % | pass |
| fill0 | 4. level before the wall | 1.0e-4 m | 5e-4 m | pass |
| fill | 4. increase of storage against recharge | 1.2e-7 | 1e-5 | pass |
| fill | 4. level in the steady overflow | 1.3e-4 m | 5e-4 m | pass |
| salt | 5. complex amplitude, sea side | 0.0056 | 0.01 | pass |
| salt | 5. amplitude and lag inland (largest of strips 1, 3 and 4) | 0.52 %, 0.019 h | 2 %, 0.05 h | pass |
| salt | 5. groundwater storage minus salt-water storage | 0 m | 1e-6 m | pass |
| barrier | 6. interface: seaward of the wall, without a wall | 0.37 m, 0.36 m | 1.0 m | pass |
| barrier | 6. step of the level at the wall | 0.0482 m (solution 0.0481 m) | 2 % | pass |
| barrier | 6. largest salt-water storage inland of the wall | 0 m | 0 m | pass |
| none | 7. number of maps that differ from the run with `f_gwwall = 0` | 0 (of 5; the level moves by up to 1.83 m) | 0 | pass |

- **The resistance of the wall shows directly in the flow**: in steady the flow falls from 6.67e-4 m²/s without a wall to
  2.50e-4 m²/s with a wall of K/λ = 100 m (as if the 60-m aquifer were 160 m long). Even with an impervious wall
  4.07e-4 m²/s flows over a crest at 10 m.
- **With the resistance of a riverbed on the same face the two act in series**: the flow of bed is 1.904e-4 m²/s, equal to
  the solution for an aquifer 60 + 100 + 50 m long. The output level of the channel cells is taken after the lateral flow has
  lowered it by $`q\,\Delta t/(S_y \Delta)`$ = 8 mm from the refilled value, so those cells are left out of the comparison.
- **The overflow balances at a level 0.095 m above the crest** (fill). While the storage fills, no water reaches the seaward
  side of the wall and its level falls by 0.36 m; it recovers when the overflow begins.
- **A 45° wall leaks 18 % more**, because the faces of the staircase boundary are longer than the wall. To match the leakage
  of an oblique wall, divide the leakance by $`\cos\theta + (1 - d)\sin\theta`$ ($`\theta`$: angle between the wall and a
  grid axis, up to 45°).
- **An unfavourable point: the salt-water configurations deviate just as much without a wall.** The amplitude difference of
  salt (0.5 %) is largest in strip 3, which has no wall. This error is proportional to the time step with which the sea
  level is applied, and it is kept small by a time step below half of the stability limit. The interface of barrier is up
  to 0.37 m deeper than the solution, and 0.36 m deeper in the strip without a wall. The reason is the smaller conductance
  to the sea cells in the columns at the edges of a strip (the missing link of criterion 5): with it, the level of the first
  land cell in the solution rises from 0.171 m to 0.182 m, close to the 0.179 m of the model.

## Limitations

- **The resistance of the flow over the crest depends on the grid spacing**: the additional resistance of the flow that is
  squeezed from the full thickness of the aquifer into the gap above the crest is represented by the length of one cell,
  $`\Delta(1/r - 1)`$. It agrees with the solution of the flow in a vertical section only for a particular Δ
  ([groundwater models §10](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1)). This test
  compares with the solution of the discrete equations, so it does not judge this approximation.
- **The wall stores no water**: storage inside the wall and the time for a pressure change to cross it are not represented.
- **Only the soil layer is affected**: the flow in the weathered-bedrock layer (layer 2) and in the conduit continuum passes
  the wall freely.
- **Not tested**: rectangular cells, walls whose crest or leakance changes along the wall, oblique walls other than 45°, salt
  water flowing over the crest together with fresh water, and the amount of dissolved substances passing the wall.
- **No comparison with observations here**: the comparison with an observed tidal response is in the example
  [subsurface_dam](../../../examples/subsurface_dam/en/README.md).

## How to run

```
make
./Run.sh            # serial (10 runs and 8 checks, about 40 seconds)
./Run_MPI.sh 2      # MPI (N ranks, default 2; the shortest strip has 13 rows, so N ≤ 6)
python3 Fig.py en   # draws Figures 1 to 3 in en/figs/ (Japanese labels in figs/ without "en")
```

There is no reference; pass or fail is decided by `Check_gwwall.py` (the exit code of Run.sh). `Run_MPI.sh` runs the same
checks and also compares the maps (Hg*.bil, Hgs*.bil) and Log.txt byte by byte with a run of the same binary at np = 1 (the
band boundaries cross the flow through the wall, the 45° wall and the wall parallel to the flow). The nightly CI runs the
serial case and MPI (np = 2). `Check_gwwall.py` runs on the CI machines, so it uses only the standard library.

| File | Content |
|---|---|
| `make_input.py` | writes the maps of each configuration (mask, ground, soil depth, wall numbers, leakance, crest) and the level series into data_gwwall/. Called at the start of Run.sh and Run_MPI.sh |
| `param_<configuration>.txt` | parameters of the 9 configurations. `wrk_param_off.txt`, the counterpart of criterion 7, is made from `param_none.txt` by Run.sh |
| `Run.sh`, `Run_MPI.sh` | input generation, 10 runs, checks |
| `Check_gwwall.py` | criteria 1 to 7; also computes the theory |
| `Fig.py` | Figures 1 to 3 (reads the results and computes the solutions as the check does) |
| `result_<configuration>/` | results (maps such as Hg*.bil, FILENUMBER.csv, Log.txt) |

## Related documents

- [Groundwater models §10](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1) — equations, and
  the accuracy for oblique walls and for the flow over the crest
- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) — `f_gwwall`,
  `gwwall_leak_1d`, `gwwall_crest`, the number map
- [Chapter on the two-layer salt model](../../../docs/en/users_guide/salt.md#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill) — when to represent a cutoff wall by raising
  the aquifer base of a column of cells instead
- developer.md §235 (record of this feature and test, in Japanese)
- [test/gwbed](../../gwbed/en/README.md), [test/gwbank](../../gwbank/en/README.md) (leakance form of the streambed exchange),
  [test/gwtide](../../gwtide/en/README.md) (tidal response), [test/gwsill](../../gwsill/en/README.md) (salt water inland of
  a cutoff wall made by raising the base)
- Example [subsurface_dam](../../../examples/subsurface_dam/en/README.md) (the tidal response across the cutoff wall of a
  subsurface dam compared with observations)

## References

[^hsieh93]: Hsieh, P. A. and Freckleton, J. R. (1993): Documentation of a computer program to simulate horizontal-flow barriers using the U.S. Geological Survey's modular three-dimensional finite-difference ground-water flow model. U.S. Geological Survey Open-File Report 92-477. <https://pubs.usgs.gov/of/1992/0477/report.pdf> (full text checked: a thin barrier is represented by its hydraulic conductivity divided by its width)

[^yoshimoto13]: Yoshimoto, S. (2013): Dynamics of groundwater nitrates in limestone aquifer of the southern Okinawa Island. *Bulletin of the National Institute for Rural Engineering* (Japan), 52, 59–110. <https://doi.org/10.24514/00002251> (full text checked: Eq. (23) splits the cross-section at the crest and adds the two flows)
