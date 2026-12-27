# test/fluvroute — Routing bed load along the edge water fluxes (fluv_route): agreement with the former scheme in uniform flow, no checkerboard growth, and volume conservation

> English mirror of test/fluvroute/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case tests the option that changes how bed load is split over the 8 directions: from the geometric passage widths
(the former `fluv_route = 0`) to a split that follows the shallow-water edge water fluxes (`fluv_route = 1`). It compares
the bed change of the two splits in a flow that is uniform across the channel, compares the 2-cell checkerboard
oscillation of the bed in a steep valley whose inflow is uneven across, and checks that a closed box conserves the
sediment volume. The rules are in "Distribution of the bed load over the 8 directions" in
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md) and in §3 of
[the sediment transport supplement](../../../docs/en/users_guide/sediment.md).

In the uniform flow, the difference between the 60-minute bed changes is 3.0e-4 m in the stretch without the inlet and
the downstream end (the bed change itself is 1.1 mm on average). In the steep valley, the rms of the 2nd difference of the
valley floor after 2 hours, in the stretch without the inlet and the downstream end, is 0.0422 m with the former split and
0.0018 m with the split along the edge water fluxes. Near the two ends, the per-column rms reaches 0.10 m on the inlet side
and 0.03 m on the downstream side even with the split along the edge water fluxes. The closed box conserves the sediment
volume to a relative 4.2e-13.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: channel with uniform flow, steep valley, valley cross-section and closed box](figs/setup.webp)

**Figure 1** Setup. (a) uni0 and uni1. A channel of slope 0.01 whose floor spans the full width. The north and south
edges are lateral Neumann (the same channel continues outside), so the flow is uniform across. The dashed frame marks the
columns compared in check 1. (b) cross0 and cross1. A steep valley with a 7-cell floor and 31° walls; the inflow is
distributed by conveyance (it gathers towards the valley centre). The dashed frame marks the floor where check 2 takes the
rms. (c) Cross-section of cross. The floor falls towards the centre with a cross slope of 0.01, and the walls carry no
soil. (d) box1. A depth step collapses over a flat movable bed in a box with walls on all 4 edges.

| Item | uni0, uni1 | cross0, cross1 | box1 |
|---|---|---|---|
| Domain | 1200 m × 180 m (60 × 9 cells, Δx = 20 m) | 2000 m × 300 m (100 × 15 cells, Δx = 20 m) | 400 m × 200 m (40 × 20 cells, Δx = 10 m) |
| Terrain | flat floor of slope 0.01 | slope 0.01; a 7-cell floor (rows 5–11, cross slope 0.01 towards the centre) and walls rising 12 m per cell (31°) | flat (z = 10 m) |
| Roughness | n = 0.035 | n = 0.035 | n = 0.025 |
| Soil thickness | 2 m | floor 2 m, walls 0 | 1 m |
| Boundaries | Q = 180 m³/s from all 9 cells of the west edge (split equally), free outflow on the east edge, lateral Neumann on the north and south edges | Q = 200 m³/s from the 7 floor cells of the west edge (by conveyance), free outflow on the east edge, walls on the north and south edges | walls on all 4 edges |
| Initial state | depth 0.66 m | depth 0.5 m (all cells) | 2 m in the west half, 0.5 m in the east half |
| Bed load | MPM (`f_qbform = 2`), d50 = 2 cm, τ*c = 0.047, capacity feed | as uni + bed-slope direction correction (`fluv_slope = 1`) | Ashida–Michiue (`f_qbform = 1`), d50 = 2 mm, bed-slope and secondary-flow direction corrections (`fluv_slope = 1`, `f_secflow = 1`) |
| Time | Δt = 0.5 s, morphology updated every 1 s, 60 min | Δt = 0.5 s, morphology updated every 1 s, 2 hours | Δt = 0.1 s, updated every step, 5 min |
| Output | depth and bed maps every 30 min | the same | at the end |

There are 5 configurations. The digit is the value of `fluv_route`; `cross0` refers to `param_cross0.txt` and
`result_cross0/`.

| Configuration | `fluv_route` | Check |
|---|---|---|
| uni0, uni1 | 0, 1 | 1 |
| cross0, cross1 | 0, 1 | 2 |
| box1 | 1 | 3 |

## Theory

**The two splits.** The bed-load flux $`G_k`$ of edge $`k`$ is the bed-load rate per unit width $`q_b`$ (the MPM
formula[^mpm48] or the Ashida–Michiue formula[^ashida72]), computed from the hydraulics averaged over the two cells and
split over the 8 directions. The former split multiplies the projection $`\hat d_k`$ of the transport direction
(including the direction corrections) on the edge normal by the geometric passage width $`w_k`$. `fluv_route = 1` makes
the advective part proportional to the shallow-water edge water flux $`Q_k`$ (the flux the continuity equation used) and
splits only the direction-correction part by the geometric passage widths (specific to ENCflow; developer.md §152.3).

```math
G_k^{(0)} = q_b\,\hat d_k\,w_k,
\qquad
G_k^{(1)} = \frac{q_b}{q_w}\,Q_k + q_b\left(\hat d_k - \frac{u_e}{|\mathbf{V}|_e}\right) w_k,
\qquad
q_w = h_e\,|\mathbf{V}|_e
```

In both cases the bed moves by the Exner equation[^exner25] $`(1 - \lambda)\,A\,\Delta z = -\Delta t \sum_k G_k`$.

**Agreement in uniform flow.** In a uniform flow (depth and velocity the same everywhere), the edge water flux is proportional to the projection
of the flow direction and the passage width (when the diagonal passage width of the shallow-water flow `p_diagratio` and
that of the bed load `fluv_diagratio` have the same default value). The two splits then give the same flux, and the bed
change should agree (check 1).

```math
Q_k = q_w\,\frac{u_e}{|\mathbf{V}|_e}\,w_k
\quad\Longrightarrow\quad
G_k^{(1)} = q_b\,\frac{u_e}{|\mathbf{V}|_e}\,w_k + q_b\left(\hat d_k - \frac{u_e}{|\mathbf{V}|_e}\right) w_k = G_k^{(0)}
```

The uni flow is Manning uniform flow[^chow59] with discharge per unit width $`q`$ = 1 m²/s, depth $`h_n`$ = 0.53 m and
Froude number 0.82.

**Checkerboard oscillation.** On the ENC grid the diagonal edges join cells of the same parity. The 8-direction flow can
gather water into a chain of deep cells joined diagonally, but the former split does not look at which edge the water
passes, so it sends the bed load of the flow gathered in the chain through the axial edges to the shallow cells beside
it, where it deposits. The deep chain grows deeper in a positive feedback, and a 2-cell oscillation of the bed grows
(developer.md §152.3). With the split along the edge water fluxes, the sand passes the edges the water passes, so this
feedback should not occur. There is no analytical solution, so check 2 compares the results of the two splits and looks at
the reproduction of this property. The size of the oscillation is measured by the rms of the 2nd difference
$`a_{i,j}`$ along the flow. A 2-cell component of amplitude $`\delta`$ gives $`a = \pm 2\delta`$, and a smooth (straight)
long profile gives $`a = 0`$.

```math
a_{i,j} = z_{i,j} - \frac{z_{i-1,j} + z_{i+1,j}}{2},
\qquad
r = \sqrt{\frac{1}{N}\sum_{i,j} a_{i,j}^2}
```

**Volume conservation.** No sediment enters or leaves the closed box, so the sum of the bed heights does not change (the
cell area is constant).

```math
\sum_{\mathrm{cells}} (z - z_0) = 0
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`G_k^{(0)}`$, $`G_k^{(1)}`$ | bed-load flux of edge $`k`$ (`fluv_route` = 0, 1) | m³/s |
| $`q_b`$, $`q_w`$ | bed-load rate per unit width at the edge (solid volume), water flux per unit width at the edge | m²/s |
| $`Q_k`$ | shallow-water flux of edge $`k`$ | m³/s |
| $`\hat d_k`$ | projection of the transport direction (with the direction corrections) on the edge normal | — |
| $`u_e`$, $`\mathbf{V}_e`$, $`h_e`$ | normal velocity, velocity vector and depth at the edge | m/s, m/s, m |
| $`w_k`$ | geometric passage width of edge $`k`$ | m |
| $`\lambda`$, $`A`$, $`\Delta t`$ | bed porosity (0.4), cell area, morphological time step | —, m², s |
| $`q`$, $`h_n`$ | discharge per unit width of uni (1), uniform-flow depth | m²/s, m |
| $`z`$, $`z_0`$ | bed elevation, initial elevation | m |
| $`a_{i,j}`$, $`r`$, $`N`$ | 2nd difference along the flow, its rms, number of cells in the rms | m, m, — |
| $`\delta`$ | amplitude of the 2-cell component | m |

## Pass criteria

$`\Delta z^{(r)}`$ is the 60-minute bed change of configuration uni*r* (`Z0002.txt` − `Z0000.txt`; the output has 4
decimals), and $`z`$ is the bed output (for cross the 2-hour `Z0004.txt`, for box1 the end save `save_box1/state.dat`).

**1. In uniform flow the bed changes of the two splits agree** (uni0, uni1). Over columns 21–55 (without the inlet
transient and the downstream end) and all 9 rows, the largest difference and the mean size of either bed change (near
equilibrium) must be small.

```math
\max_{i = 21..55,\ j = 1..9} \left|\Delta z^{(1)}_{i,j} - \Delta z^{(0)}_{i,j}\right| < 10^{-3}\ \mathrm{m},
\qquad
\max_{r = 0, 1}\ \frac{1}{9 \times 35}\sum_{i = 21}^{55}\sum_{j = 1}^{9} \left|\Delta z^{(r)}_{i,j}\right| < 5 \times 10^{-3}\ \mathrm{m}
```

**2. In the steep valley the oscillation does not grow with the split along the edge water fluxes and grows with the
former split** (cross0, cross1). $`r`$ is the rms of the 2nd difference over floor rows 5–11 and columns 5–89. The two
thresholds are regression bounds for reproducing the property.

```math
r^{(1)} < 0.005\ \mathrm{m},
\qquad
r^{(0)} > 0.02\ \mathrm{m}
```

**3. The closed box conserves the sediment volume, and the sediment moves** (box1).

```math
\left|\sum (z - z_0)\right| < 10^{-10}\sum \left|z - z_0\right|,
\qquad
\max \left|z - z_0\right| > 10^{-3}\ \mathrm{m}
```

## Results

![Results: bed change in the steep valley and rms of the 2nd difference](figs/result_cross.webp)

**Figure 2** Steep valley (cross). (a)(b) Bed change after 2 hours. The check-2 rms window lies between the dashed lines.
With the former split (a), a checkerboard pattern grows downstream of the inlet and just upstream of the downstream end.
(c) rms of the 2nd difference per column (7 floor rows; log scale). The yellow band is the check-2 window; the two ends
outside it are drawn too. (d) Window rms in time. The check uses the 2-hour value.

![Results: bed change in uniform flow, difference between the two splits, and bed change in the closed box](figs/result_uni_box.webp)

**Figure 3** (a) 60-minute bed change of uni (mean of the 9 rows). The yellow band is the check-1 window. (b) Difference
between the two splits (largest of the 9 rows per column; log scale). The grey band is the check-1 tolerance. Differences
smaller than the output rounding (1e-4 m) become 0 and are drawn at the bottom. (c) Bed change of box1 after 5 minutes.

| Check | Configurations | Value | Result |
|---|---|---|---|
| 1 | uni0, uni1 | largest difference 3.0e-4 m (columns 21–55), mean size of the bed change 0.0011, 0.0011 m | pass |
| 2 | cross0, cross1 | rms 0.0422 m (0), 0.0018 m (1) | pass |
| 3 | box1 | $`\sum (z - z_0)`$ = −4.9e-13 m (relative 4.2e-13 to the sum of absolute values, 1.180 m), largest change 0.0042 m | pass |

- Outside the check-1 window of uni, the difference between the two splits is larger: up to 2.3e-2 m near the inlet
  (columns 2–5) and 7.9e-3 m at the downstream end (column 60) (Figure 3 (b)). Near the inlet there is the transient of the
  capacity feed; the bed rises by up to 0.019 m in the mean of the 9 rows (column 4) and by 0.063 m (0) and 0.086 m (1) in
  single cells. Inside the window, both fall by 0.0011 m on average.
- The capacity feed of uni supplies 2798.46 and 2789.77 m³, and the net outflow through the open boundaries
  (out − in) is −170.26 and −186.07 m³ (screen output; negative means deposited in the domain).
- The oscillation of the former split (cross0) lies in about 220 m from the inlet (columns 2–11; per-column rms
  0.03–0.22 m) and in about 120 m before the downstream end (columns 95–99; 0.03–0.23 m); the floor between them is smooth
  (Figure 2 (c)). Columns 5–11 give 99.9 % of the sum of squares of the window rms. The window rms keeps growing:
  0.0015, 0.0085, 0.0228 and 0.0422 m every 30 minutes.
- With the split along the edge water fluxes (cross1), the 2nd difference is also larger at the two ends outside the
  window: 0.04–0.10 m in columns 2–4 just below the inlet and 0.008–0.03 m in columns 92–99 before the downstream end.
  Before the downstream end, the bed falls in 2-cell steps, and the two edge rows of the floor are scoured by 0.25 m. The
  window rms also grows slowly: 0.0008, 0.0012, 0.0014 and 0.0018 m. The check looks only at the 2-hour window value.
- Besides the oscillation, the two splits change the cross shape of the floor and the sediment budget (not checked). At
  x = 390 m (column 20), the centre row rises by 0.18 m with 0 and 0.05 m with 1, and the two edge rows of the floor fall by
  0.16 m and 0.08 m. The net outflow through the open boundaries is 730.30 m³ and 1985.30 m³ (capacity feed 5545.15 m³ and
  5359.94 m³; screen output), and the mean change of the floor is −0.0043 m and −0.0118 m.
- The depth in the uni window is 0.506 m (0) and 0.505 m (1), 5 % shallower than the Manning uniform depth of 0.53 m.
  This case looks only at the difference between the two splits, so this is not checked (the uniform-flow depth is
  checked by [test/uniflow](../../uniflow/en/README.md)).

## Limitations

- Only the advective part follows the edge water fluxes; the bed-slope and secondary-flow direction corrections are split
  by the geometric passage widths as before.
- Agreement in uniform flow holds only when `fluv_diagratio` and `p_diagratio` have the same value. With different values,
  the advective part of `fluv_route = 1` follows the water split (`p_diagratio`).
- The biases of the two splits in flows whose depth changes from place to place (0 makes sand drift toward the deep side
  where the depth varies across the flow; 1 carries less sand where the depth increases along the flow) are not examined
  here. Their magnitudes are given under "Distribution of the bed load over the 8 directions" in
  [sediment and landform change](../../../docs/en/users_guide/geomorph.md#bedload-f_fluvial).
- It cannot be combined with wave-driven bed load (`f_wfsed = 1`): bed load carried by waves does not follow the water
  flux, so the run stops at initialisation.
- The default is the former 0. Making 1 the default changes the results of every test and example that uses bed load, so
  the switch is to be considered together with rerunning the bed-load examples (developer.md §152.3, handoff 00av).
- Check 2 looks at the reproduction of a property, not at a comparison with a theoretical solution. The thresholds are
  regression bounds for one grid, discharge and grain size, and runs longer than 2 hours are not examined.
- The check-2 window leaves out 4 columns on the inlet side and 11 columns on the downstream side. Even with
  `fluv_route = 1`, the 2nd difference at these two ends is 4–55 times the window value, and the bed before the downstream
  end falls in 2-cell steps (see Results). The suppression of the oscillation by `fluv_route = 1` is confirmed only in the
  window without the two ends.
- MPI: a calculation outside Run.sh (developer.md §152.3 and §152.5): with np = 1 to 4, state.dat of
  all 5 configurations was byte-identical to the serial run. When ranks × threads exceed the number of cores of the
  machine, the computation slows down until it looks stopped
  ([troubleshooting in the installation guide](../../../docs/en/install.md#7-troubleshooting)).
- box1 uses only `fluv_route = 1`. Volume conservation of the former split is checked by
  [test/fluvial](../../fluvial/en/README.md).

## How to run

```
make
./Run.sh            # serial (5 runs; about 2 minutes or less on 1 thread)
./Run_MPI.sh 2      # MPI (the same checks and bit-identity with the serial save; keep ranks x OMP_NUM_THREADS <= cores)
python3 Fig.py      # draws Figures 1–3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no comparison with a reference. `Check_fluvroute.py` decides pass or fail. `Run.sh` copies the saves to
`save_<configuration>_serial/`, and `Run_MPI.sh` checks that the MPI `save_<configuration>/state.dat` is byte-identical
to it. The nightly CI (.github/workflows/nightly.yml) runs `./Run.sh` and `./Run_MPI.sh 2` in separate jobs. The MPI job
has no serial saves, so it looks only at the checks.

| File | Contents |
|---|---|
| `make_init.py` | generates the terrain, soil thickness, initial depth and inflow cells; shares its constants with `Check_fluvroute.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of each configuration (5) |
| `Run.sh`, `Run_MPI.sh` | input generation, the 5 runs, checks |
| `Check_fluvroute.py` | checks 1–3 |
| `Fig.py` | Figures 1–3 |
| `Screen_<configuration>.log` | screen output of each configuration (the lines of the capacity feed and of the net outflow through the open boundaries) |
| `result_<configuration>/`, `save_<configuration>/` | results and the end save |

## Related documents

- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the `fluv_route` parameter and "Distribution of the bed load over the 8 directions"
- [The sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3 — transport formulas, edge fluxes, the Exner equation
- developer.md §152.3 (formula, implementation, tests, why it is not the default)
- [test/fluvial](../../fluvial/en/README.md), [test/bedmix](../../bedmix/en/README.md) (mixed-size bed load), [test/uniflow](../../uniflow/en/README.md)

## References

[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow, and subcritical and supercritical flow by the Froude number)
