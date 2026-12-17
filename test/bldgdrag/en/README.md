# test/bldgdrag — Uniform flow in a channel with buildings (building drag term and edge passage ratio)

> English mirror of test/bldgdrag/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A constant discharge flows down a straight channel given the building void ratio `fn_gv` and the mean building size
`fn_bb`, and the depth and velocity of the uniform flow are compared with the solution of the steady balance of the
momentum equation (theoretical values). The test checks the building drag term and the edge passage ratio that
multiplies the edge flux ([ENC grid](../../../docs/en/users_guide/encgrid.md) §3 and §5).

There are three configurations: a shallow flow dominated by bed friction and two deep flows dominated by building
drag. In all three, the depth and velocity of every row in the measurement window agree with the theoretical values
within 1e-4 (the tolerance is 0.5 %). The uniform flows of a formula that multiplies the drag coefficient by the depth
and of a continuity equation that does not multiply the edge flux by the void ratio differ from the theoretical values
by 9.7 % or more, so this test separates them. The uniform depth without drag (void ratio only) is 15 % or more
shallower than the theoretical value and fails both items 4 and 5.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and the share of resistance in each configuration](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Dry ground 12 m above the bed lines a 2000 m long channel. Buildings are placed uniformly
over the whole channel (the void ratio gv and the mean size B are given per cell), the discharge enters at the west
end, and the east end is a free outflow. (b) Cross-section. Buildings are sub-grid obstacles occupying 1 − gv of the
cell area; the columns in the figure are schematic. The depth is the theoretical uniform depth $`h_u`$. (c) Share of
the resistance in uniform flow for the three configurations (theoretical values solved from the constants of
`make_init.py`). Bed friction makes up 57 % in shallow, and building drag 94 to 95 % in deep and dense.

| Item | Value |
|---|---|
| Domain | 2000 m × 60 m (400 × 12 cells, Δx = Δy = 5 m) |
| Channel | width W = 4 cells (20 m); rows 5 to 8 in the middle of the domain |
| Bed slope S | 0.01 (higher in the west) |
| Roughness n | 0.03 |
| Banks | dry ground 12 m above the channel bed (no buildings; gv = 1) |
| Buildings | void ratio gv in the channel cells (`fn_gv`), mean size B in all cells (`fn_bb`); values in the table below |
| Discharge | reach inflow at the west end, Q = q W Δx (8, 120 and 80 m³/s for shallow, deep and dense) |
| Downstream end | free outflow at the east edge |
| Initial depth | 1 m over the whole channel |
| Duration | shallow 90 min (outputs at 45 and 90 min), deep and dense 120 min (outputs at 60 and 120 min); the last output is judged |
| Measurement window | x = 300 to 900 m (away from the inflow and from the drawdown near the outlet) |

| Configuration | gv | B (m) | `cd` | `kk` | q (m²/s) | $`h_u`$ (m) | $`V_u`$ (m/s) | Manning depth without buildings (m) | depth without drag $`h_0`$ (m) | drag / friction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shallow | 0.7 | 10 | 1.0 | 1.0 | 0.4 | 0.410 | 1.394 | 0.280 | 0.347 | 0.74 |
| deep | 0.7 | 10 | 1.0 | 1.0 | 6.0 | 4.131 | 2.075 | 1.423 | 1.762 | 16 |
| dense | 0.5 | 20 | 2.0 | 0.5 | 4.0 | 4.146 | 1.929 | 1.116 | 1.691 | 19 |

shallow and deep use the defaults of `cd` and `kk` and so check the defaults. dense changes the void ratio, the
building size, the drag coefficient and the group correction, and checks how each coefficient enters. "drag / friction"
is the ratio of the building drag coefficient to the bed friction coefficient at the uniform depth. Pass criteria 1 to 5
are the same for all configurations.

## Theory

**Momentum equation in cells with buildings.** In the equation for the edge-normal velocity $`u`$, written for the
velocity in the voids between buildings, the pressure term and bed friction carry the void ratio $`g_v`$, and building
drag is added ([ENC grid](../../../docs/en/users_guide/encgrid.md) §5).

```math
\lambda_m\frac{\partial u}{\partial t}
 = -\,g_v\,g\,\frac{\partial \eta}{\partial s}
   - \left[\,g_v\,\frac{g\,n^2}{h^{4/3}} + \frac{k\,C_D}{2}\,\frac{1 - g_v}{B}\right]\lvert\mathbf{V}\rvert\,u
```

With $`(1 - g_v)/B^2`$ buildings per unit area and a submerged frontal area $`B\,h`$ per building, the drag per unit
area is $`\tfrac12\rho\,C_D\,(1 - g_v)(h/B)\,\lvert\mathbf V\rvert\mathbf V`$. The velocity equation divides it by the
mass of the water column $`\rho h`$, so the drag coefficient does not contain the depth. $`k`$ (`kk`) is the group
correction of the drag coefficient; only the product $`k\,C_D`$ matters. The ratio of drag to bed friction grows as
$`h^{4/3}`$, so building drag dominates deeper flows. This form of the discretisation is ENCflow's, and the derivation
is in §5 of the ENC grid chapter.

**Edge passage ratio.** The edge flux is the velocity in the voids × the edge depth × the edge passage ratio. The
passage ratio is the harmonic mean of the void ratios of the two cells, $`2\,g_{v,c}\,g_{v,n}/(g_{v,c} + g_{v,n})`$,
which equals $`g_v`$ for a uniform void ratio (a single, direction-free void ratio; a simplified version, built from
cell values, of the anisotropic model that gives a porosity to each edge[^sanders08]). The flux through the free-outflow
face at the east edge is also multiplied by the void ratio of its cell, while the reach inflow (a given discharge) is
not ([ENC grid](../../../docs/en/users_guide/encgrid.md) §3).

**Balance of uniform flow.** In uniform flow down a channel of slope $`S`$, $`\partial\eta/\partial s = -S`$ and the
time derivative vanishes. With the discharge per unit total width $`q = g_v V h`$,

```math
g_v\,g\,S = \left[\,g_v\,\frac{g\,n^2}{h^{4/3}} + \frac{k\,C_D}{2}\,\frac{1 - g_v}{B}\right]V^2,
\qquad
V = \frac{q}{g_v\,h}
```

is solved for the theoretical uniform depth $`h_u`$ and velocity $`V_u`$ (`uniform_depth` in `make_init.py`; bisection).
Without buildings ($`g_v = 1`$, no drag) this returns to the Manning uniform depth[^chow59].

```math
h_m = \left(\frac{q\,n}{\sqrt{S}}\right)^{3/5}
```

Friction in the two-dimensional shallow-water equations acts on the bed only, so the depth is used instead of the
hydraulic radius.

Removing only the drag ($`C_D = 0`$) leaves the Manning formula for the flow in the voids, and the uniform depth is

```math
h_0 = \left(\frac{q\,n}{g_v\,\sqrt{S}}\right)^{3/5} = g_v^{-3/5}\,h_m
```

(`nodrag_depth` in `make_init.py`). The void ratio alone already makes the depth larger than $`h_m`$ (1.24 times for
$`g_v`$ = 0.7 and 1.52 times for 0.5), and the building drag makes it larger still. Item 5 compares with this $`h_0`$.

| Symbol | Meaning | Unit |
|---|---|---|
| $`u`$, $`V`$ | edge-normal velocity, speed (values in the voids between buildings) | m/s |
| $`h`$, $`\eta`$ | depth, water level | m |
| $`h_u`$, $`V_u`$ | theoretical uniform depth and velocity | m, m/s |
| $`h_m`$ | Manning uniform depth of a channel without buildings | m |
| $`h_0`$ | uniform depth without drag (void ratio only) | m |
| $`q`$ | discharge per unit total width | m²/s |
| $`g_v`$ | building void ratio (`fn_gv`) | — |
| $`B`$ | mean building size (`fn_bb`) | m |
| $`C_D`$, $`k`$ | drag coefficient of one building (`cd`), group correction of the drag coefficient (`kk`) | — |
| $`\lambda_m`$ | effective inertia coefficient $`g_v + (1 - g_v)c_m`$ (no effect in uniform flow) | — |
| $`S`$, $`n`$, $`g`$ | bed slope (0.01), Manning roughness (0.03), gravity (9.8) | —, s/m^(1/3), m/s² |

## Pass criteria

For each configuration `Check_bldgdrag.py` reads the last two outputs (`H0001` and `H0002`, `V0002`) and averages them
over the 120 columns of the measurement window (x = 300 to 900 m) for each channel row $`j`$ (5 to 8), giving
$`\bar h_j`$ and $`\bar V_j`$. Each item is judged by the following inequality.

**1. Steady state.** In all channel cells of the window, the depths of the last two outputs differ by less than 1 mm
(the output resolution is 0.1 mm).

```math
\max_{i,j}\left\lvert h^{(2)}_{i,j} - h^{(1)}_{i,j}\right\rvert < 10^{-3}\ \mathrm{m}
```

**2. Uniform flow.** The water-surface slope, from the difference between the first and last columns of the window of
the water surface = bed + row-mean depth, agrees with the bed slope.

```math
\left\lvert\frac{S_w}{S} - 1\right\rvert < 0.02,
\qquad
S_w = \frac{\eta_{\mathrm{first}} - \eta_{\mathrm{last}}}{119\,\Delta x}
```

**3. Cross-section discharge.** The sum over rows of $`g_v\,\bar V_j\,\bar h_j`$ agrees with the inflow.

```math
\left\lvert\frac{\sum_j g_v\,\bar V_j\,\bar h_j\,\Delta y}{q\,W\,\Delta x} - 1\right\rvert < 10^{-3}
```

**4. Agreement with the theoretical uniform flow.** In every row the depth and the velocity agree with the
theoretical values within 0.5 %.

```math
\max_j\left\lvert\frac{\bar h_j}{h_u} - 1\right\rvert < 0.005,
\qquad
\max_j\left\lvert\frac{\bar V_j}{V_u} - 1\right\rvert < 0.005
```

**5. Building drag is effective.** The depth $`\bar h`$ averaged over the 4 rows exceeds the uniform depth without drag
(void ratio only) $`h_0`$ by more than half of the theoretical increase $`h_u - h_0`$. Without drag the left-hand side
is 0.

```math
\frac{\bar h - h_0}{h_u - h_0} > 0.5
```

When all 5 items pass in all 3 configurations, the script prints `=== bldgdrag checks PASS ===`, and `Run.sh` ends with
exit code 0.

## Results

![Results: longitudinal profile, row deviations in the window and comparison with wrong formulas](figs/result.webp)

**Figure 2** Last output. (a) Longitudinal profile of the depth averaged over the 4 channel rows, divided by the
theoretical uniform depth. The grey band is the tolerance of item 4 and the yellow area the measurement window.
(b) Deviation from the theoretical values of the row means in the window. (c) Uniform depth divided by $`h_u`$ (log
scale). Besides the computation, the panel shows the Manning depth of a channel without buildings, the uniform depths of
the two wrong formulas, and the uniform depth without drag (void ratio only) (all theoretical values solved with the
constants of `make_init.py`; not computed). The dashed lines are the lower limits of item 5,
$`h_0 + 0.5\,(h_u - h_0)`$.

| Configuration | steady difference (m) | $`S_w/S`$ | discharge / Q | $`\bar h/h_u`$ | $`\bar V/V_u`$ | largest row deviation (h, V) | $`(\bar h - h_0)/(h_u - h_0)`$ | Result |
|---|---:|---:|---:|---:|---:|---|---:|---|
| shallow | 0 | 1.000 | 0.99992 | 1.0000 | 0.9999 | 0.0000, 0.0001 | 1.000 | pass |
| deep | 1.0e-4 | 1.000 | 1.00000 | 1.0000 | 1.0000 | 0.0000, 0.0000 | 1.000 | pass |
| dense | 2.0e-4 | 1.000 | 1.00001 | 1.0000 | 1.0000 | 0.0000, 0.0001 | 1.000 | pass |

- In all three configurations the depth and velocity of every row in the window agree with the theoretical values
  within 1e-4 (1/50 of the tolerance 0.005). The cross-section discharge agrees with the inflow within 1e-4.
- The depth differences between the two outputs of deep and dense (1 to 2e-4 m) are 1 to 2 units of the last printed
  digit.
- The water surface falls towards the free outflow at the downstream end (Figure 2 (a)). In deep and dense the depth is
  more than 0.5 % below the theoretical value downstream of x ≈ 1450 to 1480 m, and 0.72 and 0.68 times it in the last
  cell. The drop beyond 0.1 % starts at x ≈ 1200 to 1250 m and does not reach the measurement window (up to 900 m).
  shallow hardly falls (1.001 times in the last cell).
- Near the inflow, the depth of the first cell is 0.988 (shallow) and 1.017 (dense) times the theoretical value, and
  returns within 0.1 % within 60 m.
- Uniform depths of the formulas compared (theoretical values; computation not in Run.sh; in the order shallow, deep,
  dense):
  - The wrong formula that multiplies the drag coefficient by the depth (developer.md §107) gives 0.903, 3.89 and 3.94
    times $`h_u`$, and the wrong continuity equation that does not multiply the edge flux by the void ratio
    (developer.md §148) gives 0.777, 0.712 and 0.517 times. Both fall far outside the tolerance of item 4.
  - The Manning depth with no buildings at all is 0.684, 0.344 and 0.269 times, which also fails item 5.
  - The uniform depth without drag (void ratio only) $`h_0`$ is 0.847, 0.427 and 0.408 times; the value of item 5 is
    then 0, so it fails. The lower limits of item 5 are 1.09, 1.67 and 1.73 times $`h_0`$ (0.923, 0.713 and 0.704 times
    $`h_u`$); even in shallow, where the drag has the smallest effect ($`h_u/h_0`$ = 1.18), the limit lies 9 % deeper than
    $`h_0`$.
- If item 4 passes, item 5 also passes. Item 5 is a check that, when item 4 fails, separates whether the drag has no
  effect (a value near 0) or the cause is something else. It does not necessarily detect other errors (in deep, the
  wrong continuity equation that does not multiply the edge flux by the void ratio gives 0.497 and nearly coincides
  with the dashed lower limit in Figure 2 (c)).

## Limitations

- Only the balance of steady uniform flow is checked. Accelerating and decelerating flows, where the effective inertia
  coefficient $`\lambda_m`$ (added mass) matters, are not checked.
- The void ratio is uniform in the channel, and no flow crosses an edge between cells of different void ratios (harmonic
  mean); the edges between the channel and the banks carry no flow because the banks are dry. Flow across changes of
  the void ratio is seen in the example [examples/toce_urban](../../../examples/toce_urban/en/README.md) (comparison
  with a laboratory experiment).
- The validity of the drag coefficients of building groups themselves (comparison with real urban flows) is out of
  scope. `cd` and `kk` are empirical defaults within the range of literature values and are calibrated together with
  the roughness when reproducing urban floods ([ENC grid](../../../docs/en/users_guide/encgrid.md) §8).
- The channel runs along the x axis only.
- The drawdown at the downstream end is kept outside the measurement window, and the treatment of the free-outflow face
  itself is not judged.

## How to run

```
make
./Run.sh            # serial (3 configurations; about 7 minutes or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2); judged by the same Check_bldgdrag.py
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference. `Check_bldgdrag.py` judges pass or fail against the theoretical values.
`Run_MPI.sh` runs the 3 configurations on N ranks and applies the same checks; it does not compare bytes with the serial
results. The nightly CI (verify-serial in `nightly.yml`) runs `Run.sh` serially and judges by its exit code.

| File | Contents |
|---|---|
| `make_init.py` | generates the ground, initial depth, void ratio and building size, and the theoretical values (`uniform_depth`, `manning_depth`, `nodrag_depth`); shares the configuration constants with `Check_bldgdrag.py` and `Fig.py` |
| `param_shallow.txt`, `param_deep.txt`, `param_dense.txt` | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | input generation, runs of the 3 configurations, checks |
| `Check_bldgdrag.py` | checks (items 1 to 5) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | results; the checks use the 2nd and 3rd H outputs (`H0001`, `H0002`) and `V0002` |

## Related documents

- [ENC grid](../../../docs/en/users_guide/encgrid.md) §3 (building void ratio and edge passage ratio), §5 (building drag term), §8 (defaults of the coefficients)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md#drag-of-building-clusters-urban-inundation) — how to give the drag of building clusters
- developer.md §107 (dimension of the drag coefficient), §148 (edge passage ratio), §148.1 (default of `kk`)
- [test/uniflow](../../uniflow/en/README.md) (uniform flow in a channel of the same shape without buildings), [test/gvchange](../../gvchange/en/README.md) (procedure that changes the void ratio), [test/bldgdebris](../../bldgdebris/en/README.md) (building destruction and void-ratio feedback)

## References

[^sanders08]: Sanders, B. F., Schubert, J. E. and Gallegos, H. A. (2008): Integral formulation of shallow-water equations with anisotropic porosity for urban flood modeling. *J. Hydrol.*, 362, 19–38. doi:10.1016/j.jhydrol.2008.08.009
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Uniform flow by the Manning formula.)
