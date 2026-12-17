# test/hillsoil — Soil on hillslopes: soil production by weathering and steady hillslopes

> English mirror of test/hillsoil/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case compares bedrock weathering = soil production of the landform module (`f_wthr = 1` in `&list_geomorph`) and the map
`fn_wthr` of multipliers of its production rate with the analytical solution for the soil thickness (W1). The update is the exact
integral of the exponential, so the relative error from the analytical solution is at the level of rounding (at most 1.62e-15;
tolerance 1e-12). It also checks a steady hillslope where uplift, weathering and depth-dependent creep balance (C2): the soil
thickness on the hillslopes agrees with the steady analytical value to 0.12 % and the second difference across the valley with
the steady curvature to 1.1 % (tolerances 1 % and 5 %). The model is described in the chapter
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md) and in §7 of the
[sediment transport supplement](../../../docs/en/users_guide/sediment.md).

The case also checks that input errors (a negative multiplier, `fn_wthr` without `f_wthr`) stop the initialization and that a
restart round trip is byte-identical to the straight run. There is no comparison with a reference; the case is judged by
analytical solutions, conservation, byte identity and the messages of the stops.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: W1 multipliers and initial soil, C2 plan and cross-section](figs/setup.webp)

**Figure 1** Setup. (a) The multiplier m of the production rate in W1 (`wmap.txt`). The □ marks the cell that wthr_bad sets to
−0.5. (b) The initial soil thickness $`s_{d0}`$ of W1 (`sdinit.txt`). (c) Plan of C2. The middle column is the stream and the
shaded band marks the judged rows (j = 7–18). (d) Cross-section of C2. Initially a plateau 0.5 m above the stream bed (soil
0.3 m); the dashed and dotted lines are the steady analytical solutions for W0 = 3U and 6U.

| Item | W1 (weathering map) | C2 (steady hillslope) |
|---|---|---|
| Domain and grid | 8 × 12 cells (Δx = 1 m) | 11 × 24 cells (Δx = 1 m) |
| Terrain | flat plateau at z = 10 m | a stream one cell wide in the middle column i = 6, descending to the south at slope 0.01, with 5 hillslope cells on each side (initially a plateau 0.5 m above the stream bed) |
| Water and boundaries | none (dry plateau) | uniform-flow depth 0.3 m in the stream (lateral inflow 0.336 m³/s into the north cell (6, 1), velocity 1.12 m/s). Free outflow at the south edge (`f_bc_s = 1`), divides (walls) at the east and west edges. The hillslopes stay dry |
| Initial soil | $`s_{d0}`$ = 0.1 ((2i + j) mod 4) (0–0.3 m) | 0.3 m on the hillslopes, 0 in the stream |
| Processes | weathering only | uplift and weathering of the hillslopes (the multiplier map `c2_hill.txt` is used for both `fn_uplift` and `fn_wthr`, 0 in the stream), depth-dependent creep, bed load in the stream (Ashida–Michiue formula) |
| Parameters | W0 = 50 mm/kyr (default), $`s_*`$ = 0.5 m, multiplier m = 0.25 ((i + 4j) mod 9) (0–2) | U = 2e-6 m/s, W0 = 3U and 6U, $`s_*`$ = 0.5 m, D = 2.3817e-5 m²/s, $`H_c`$ = 0.3 m, d50 = 1 cm, $`\tau_{*c}`$ = 0.05, λ = 0.4 |
| Time | Δt = 1 s × 100 steps, landform update every step, morfac 1e10 ($`\Delta t_s`$ = 1e10 s), landform time τ = 1e12 s (about 32 kyr) | Δt = 0.1 s × 125000 steps, landform update every step, morfac 400 ($`\Delta t_s`$ = 40 s; the creep stability limit is 1.26e4 s), τ = 5e6 s |
| Output | state.dat at the end (double precision) | state.dat at the end and Z bil files (single precision) every 5e5 s of τ |

| Configuration | Content | Criteria |
|---|---|---|
| `param_wthr_none.txt` | W1 uniform: no `fn_wthr` (W = W0 in all cells) | 1 |
| `param_wthr_map.txt` | W1 map: the multiplier map `wmap.txt` and the initial soil thickness `sdinit.txt` | 1 |
| `param_wthr_map_rt1.txt` → `param_wthr_map_rt2.txt` | wthr_map saved at 50 s, restored and continued to 100 s (the multiplier map is read again at the restart) | 3 |
| `param_wthr_bad.txt` | a negative multiplier −0.5 in one cell (i = 4, j = 11) (`wmap_bad.txt`) | 2 |
| `param_wthr_nof.txt` | `fn_wthr` given with `f_wthr = 0` (only uplift is switched on to enable landform change) | 2 |
| `param_c2_w3.txt`, `param_c2_w6.txt` | C2: W0 = 3U and 6U (only the production rate differs) | 4 |
| `param_c2s.txt`, `param_c2s_rt1.txt` → `param_c2s_rt2.txt` | a straight run of c2_w3 cut at 1000 s, and a run saved at 500 s and continued | 3 |

The pattern of the multiplier map shifts with a period of 9 rows, so criterion 1 detects rows shifted in the MPI band
distribution. The cell with the negative multiplier lies in the band of the last rows (the last rank for np = 4). The constants are
kept in pairs in `make_init.py`, `param*.txt` and `Check_hillsoil.py`. Change them together.

## Theory

**Soil production and the analytical solution (W1).** Weathering keeps the ground height z and increases the soil thickness
$`s_d`$, lowering the bedrock surface $`z - s_d`$. The production rate is the exponential law that slows as the soil
thickens[^heimsath97], multiplied by the multiplier m of each cell.

```math
\frac{d s_d}{dt} = W\,e^{-s_d/s_*},
\qquad
W = W_0\,m(i,j)
```

With $`u = e^{s_d/s_*}`$, $`du/dt = W/s_*`$, so u grows in proportion to time. The ENCflow update is the propagator of this exact
solution: each update increases u by exactly $`W\Delta t_s/s_*`$, so the result agrees with the analytical solution to rounding
whatever the time step.

```math
s_d^{\,n+1} = s_d^{\,n} + s_*\ln\!\left(1 + \frac{W\,\Delta t_s}{s_*}\,e^{-s_d^{\,n}/s_*}\right)
\quad\Longrightarrow\quad
s_d^{\mathrm{ana}}(\tau) = s_*\ln\!\left(e^{s_{d0}/s_*} + \frac{W\,\tau}{s_*}\right)
```

A cell with multiplier 0 stays exactly unchanged because $`\ln 1 = 0`$ (a cell such as the bedrock of a stream, where the
bedrock surface should be lowered by fluvial incision instead of weathering). In W1, $`W_0`$ = 50 mm/kyr = 1.584e-12 m/s and
τ = 1e12 s, so $`W_0\tau`$ = 1.584 m.

**Steady hillslope (C2).** The hillslopes rise with the bedrock by uplift U, weathering makes soil, and depth-dependent
creep[^johnstone15] carries the soil to the stream. Uplift moves z, weathering moves $`s_d`$, and creep moves z and $`s_d`$ by the
same amount, so the ground height and the bedrock surface follow the equations below. H is the soil thickness of the supplying
cell of an edge.

```math
\frac{\partial z}{\partial \tau} = U - \nabla\cdot\mathbf{q},
\qquad
\frac{\partial (z - s_d)}{\partial \tau} = U - W_0\,e^{-H/s_*},
\qquad
\mathbf{q} = -D\left(1 - e^{-H/H_c}\right)\nabla z
```

At steady state the bedrock surface does not move ($`W_0 e^{-H/s_*} = U`$), so the soil thickness is a uniform $`H_{ss}`$, and z
does not move ($`\nabla\cdot\mathbf{q} = U`$), so the curvature across the valley is constant.

```math
H_{ss} = s_*\ln\frac{W_0}{U},
\qquad
\nabla^2 z = -\frac{U}{D_{\mathrm{eff}}},
\qquad
D_{\mathrm{eff}} = D\left(1 - e^{-H_{ss}/H_c}\right)
```

With the stream (fixed bed) as the base level and the divides (walls, zero flux) at the east and west edges as the ends of the
hillslopes, the height of the k-th cell from the stream is given below. The discrete second difference is also exactly
$`-U\Delta x^2/D_{\mathrm{eff}}`$ (the same at the divide cell with the mirror image $`\zeta_{L+1} = \zeta_L`$).

```math
\zeta_k - \zeta_0 = \frac{U\,\Delta x^2}{D_{\mathrm{eff}}}\left(k L - \frac{k(k-1)}{2}\right),
\qquad
k = 1, \dots, L
```

For W0 = 3U, $`H_{ss}`$ = 0.549 m and $`U/D_{\mathrm{eff}}`$ = 0.100 1/m (heights above the stream 0.5–1.5 m); for 6U, 0.896 m
and 0.0884 1/m (0.44–1.33 m). The thicker the soil, the more effective the creep and the lower the hillslope. The landform time
5e6 s is about 8 times the relaxation time of the slowest mode of the hillslope, $`4\ell^2/(\pi^2 D_{\mathrm{eff}})`$ ≈ 6e5 s
(ℓ is the 5.5 m from the centre of the stream cell to the divide).

**Sediment budget (C2).** Uplift raises z only in the $`N_{\mathrm{hill}}`$ = 240 hillslope cells, and sediment leaves as bed load
through the open boundary at the south edge. The ledger of the open boundaries (developer.md §89.12) counts the solid volume
$`V_{\mathrm{out}}`$ that left; multiply by $`1/(1-\lambda)`$ to convert it to bulk volume.

```math
\sum_{i,j}(z - z_0)\,\Delta x^2 = U\,\tau\,N_{\mathrm{hill}}\,\Delta x^2 - \frac{V_{\mathrm{out}}}{1-\lambda}
```

The stream cells are a fixed bed with neither uplift nor weathering, so their bedrock surface $`z - s_d`$ stays at the initial
ground height. The soil in the stream is the soil delivered by creep, and the bed load carries it south.

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$, $`z_0`$ | ground height, initial ground height | m |
| $`s_d`$, $`s_{d0}`$, $`s_d^{\mathrm{ana}}`$ | soil thickness, initial soil thickness, analytical soil thickness | m |
| $`W_0`$, $`W`$ | production rate on bare rock `wthr_p0`, production rate times the multiplier | m/s |
| $`m`$ | multiplier of the production rate `fn_wthr` | — |
| $`s_*`$ | decay depth of the production `wthr_sdstar` | m |
| $`U`$ | uplift rate `uplift0` | m/s |
| $`D`$, $`D_{\mathrm{eff}}`$ | creep diffusivity `creep_d`, its steady effective value | m²/s |
| $`H`$, $`H_c`$, $`H_{ss}`$ | soil thickness of the supplying cell of an edge, decay thickness `creep_hstar`, steady soil thickness | m |
| $`\mathbf{q}`$ | creep flux (bulk volume) | m²/s |
| $`\zeta_k`$ | z along the cross-section of a row (k counts cells from the stream; $`\zeta_0`$ is the stream cell) | m |
| $`L`$ | number of hillslope cells on one side (5) | — |
| $`\tau`$, $`\Delta t_s`$ | landform time, time step of the landform update (morfac × Δt) | s |
| $`\Delta x`$ | grid spacing (1) | m |
| $`N_{\mathrm{hill}}`$ | number of hillslope cells (10 × 24) | — |
| $`V_{\mathrm{out}}`$ | net solid volume of bed load that left through the open boundaries | m³ |
| $`\lambda`$ | porosity `fluv_porosity` (0.4) | — |

## Pass criteria

`Run.sh` runs the 9 configurations, checks that the 2 configurations with input errors stop, then runs
`Check_hillsoil.py wthr` (criterion 1), `Check_hillsoil.py c2` (criterion 4) and the byte comparisons (criterion 3), and prints
`=== hillsoil verification PASS ===` when all pass.

**1. The analytical solution of weathering is matched** (wthr_none, wthr_map). The check reads $`s_d`$ and z from
`save_<config>/state.dat` and compares them, in the cells with multiplier m > 0, with the analytical solution at
τ = round(tt/Δt) × Δt × morfac = 1e12 s.

```math
\max_{m(i,j)>0}\frac{\left|s_d - s_d^{\mathrm{ana}}\right|}{s_d^{\mathrm{ana}}} < 10^{-12}
```

It also requires that z equals the initial 10 m exactly in all cells (the number of changed cells is 0) and that $`s_d`$ equals
$`s_{d0}`$ exactly in the cells with multiplier 0 (the 11 cells of wthr_map).

**2. Input errors stop the run** (wthr_bad, wthr_nof). The exit code of `encflow` is not 0 and `Screen_<config>.log` contains
"fn_wthr must be >= 0" (wthr_bad) or "fn_wthr requires f_wthr=1" (wthr_nof).

**3. A restart round trip matches the straight run** (wthr_map, c2s). The continued result `save_<config>_rt/state.dat` is
byte-identical (`cmp`) to `save_<config>/state.dat` of the straight run.

**4. Steady hillslope** (c2_w3, c2_w6). The items (a)–(e) below hold. Items (b) and (c) are taken over rows j = 7–18 (the middle
half, away from the boundary layers of the walls at the north and south ends), in the hillslope cells k = 1–5 on both sides of
the stream.

(a) Steadiness. The largest change over all cells between the last two outputs (Z bil at τ = 4.5e6 s and 5e6 s;
Δτ = 1250 × 400 = 5e5 s).

```math
\frac{\max_{i,j}\left|z(5\times10^{6}) - z(4.5\times10^{6})\right|}{U\,\Delta\tau} < 0.01
```

(b) Soil thickness and (c) second difference across the valley, from the double-precision values of `save_<config>/state.dat`;
$`\zeta_0`$ is the stream cell and $`\zeta_{L+1} = \zeta_L`$.

```math
\max\left|\frac{s_d}{H_{ss}} - 1\right| < 0.01,
\qquad
\max\left|\frac{\zeta_{k+1} - 2\zeta_k + \zeta_{k-1}}{-U\Delta x^2/D_{\mathrm{eff}}} - 1\right| < 0.05
```

(d) Sediment budget. $`V_{\mathrm{out}}`$ is the value of the last "net bed load out through open boundaries (out - in)" line in
`Screen_<config>.log`. The net $`\sum (z - z_0)`$ is the small difference between uplift and outflow, and it would magnify the
rounding of the 10 printed digits of the ledger, so the difference is divided by the uplifted volume.

```math
\frac{\left|\sum (z - z_0)\,\Delta x^2 - \left(U\tau N_{\mathrm{hill}}\Delta x^2 - V_{\mathrm{out}}/(1-\lambda)\right)\right|}{U\tau N_{\mathrm{hill}}\Delta x^2} < 10^{-8}
```

(e) Bedrock surface of the stream, over all rows of the stream column i = 6.

```math
\max_j\left|(z - s_d) - z_0\right| < 10^{-9}\ \mathrm{m}
```

## Results

![Results: final soil thickness of W1 and the judged values](figs/result_w1.webp)

**Figure 2** Results of W1 (τ = 1e12 s). (a) Final soil thickness against the multiplier m. The lines are the analytical solutions
for each initial soil thickness 0–0.3 m, and the □ marks the configuration without `fn_wthr` (multiplier 1). (b) The judged
values (relative error per cell, log scale). The grey range is the tolerance; cells with an error of exactly 0 are drawn on the
dotted line at the bottom.

![Results: C2 cross-section, approach to steady state, deviations of soil thickness and curvature per row](figs/result_c2.webp)

**Figure 3** Results of C2 (τ = 5e6 s). (a) Heights above the stream in row 12 and the analytical solution (dashed). (b) The largest
change of z between outputs divided by U Δτ (only the last interval is judged). (c)(d) The largest relative difference of the
soil thickness and of the second difference across the valley from the analytical values, per row. The shaded band marks the
judged rows and the dashed line the tolerance.

| Configuration | Judged values | Verdict |
|---|---|---|
| wthr_none | largest relative error 6.22e-16, changed z in 0 cells | pass |
| wthr_map | largest relative error 1.62e-15, changed z in 0 cells, changed $`s_d`$ in 0 of the 11 cells with multiplier 0 | pass |
| wthr_bad, wthr_nof | stop with "fn_wthr must be >= 0" and "fn_wthr requires f_wthr=1" | pass |
| restart round trips (wthr_map, c2s) | state.dat byte-identical | pass |

| Quantity | W0 = 3U (c2_w3) | W0 = 6U (c2_w6) | Tolerance |
|---|---:|---:|---:|
| $`H_{ss}`$, $`U/D_{\mathrm{eff}}`$ | 0.5493 m, 0.1000 1/m | 0.8959 m, 0.0884 1/m | — |
| (a) steadiness | 1.18e-3 | 2.02e-4 | 0.01 |
| (b) soil thickness | 1.19e-3 | 1.68e-4 | 0.01 |
| (c) second difference | 9.40e-3 | 1.07e-2 | 0.05 |
| (d) $`\sum (z - z_0)\,\Delta x^2`$ | 146.2036 m³ | 115.8793 m³ | — |
| (d) outflow $`V_{\mathrm{out}}`$ (solid) | 1352.2778 m³ | 1370.4724 m³ | — |
| (d) budget difference / uplift 2400 m³ | 6.7e-11 | 2.8e-10 | 1e-8 |
| (e) change of the stream bedrock surface | 6.1e-13 m | 6.6e-13 m | 1e-9 m |
| heights in row 12 (k = 1–5) | 0.4987, 0.8983, 1.1979, 1.3976, 1.4974 m | 0.4412, 0.7948, 1.0600, 1.2368, 1.3252 m | — |
| analytical values at the same cells | 0.5000, 0.9000, 1.2000, 1.4000, 1.5000 m | 0.4422, 0.7959, 1.0613, 1.2381, 1.3266 m | — |

- W1 agrees with the analytical solution to rounding (Figure 2). In the configuration without `fn_wthr`, 24 of the 96 cells have
  an error of exactly 0. The final soil thickness is 0.714–0.804 m for the uniform rate and 0 (a cell with multiplier 0 and
  initial soil 0) to 1.029 m for the map.
- The heights in row 12 of C2 are 0.0010–0.0026 m below the analytical values (0.1–0.3 % relative), and the surface still rises
  at 1.18e-3 times U (3U) and 2.02e-4 times U (6U). The change between outputs shrinks by a factor of about 0.53 (3U) and about
  0.44 (6U) per interval (5e5 s) (Figure 3 (b)).
- The soil on the hillslopes is slightly thicker than $`H_{ss}`$ (relative +3.4e-4 to +1.2e-3 for 3U, +7.6e-5 to +1.7e-4 for 6U),
  and the deviation is almost the same in all rows, including the rows at the north and south ends (Figure 3 (c)), so it is not an
  effect of the north and south boundaries. Its relation to not yet fully reaching steady state (previous item) has not been isolated.
- Within the judged rows, the deviation of the second difference is largest in the cell next to the stream (k = 1) of row 7 (the
  north end of the judged rows): 9.40e-3 (3U) and 1.07e-2 (6U). It grows towards the north and south ends; in row 1 at the north
  end, which is not judged, it is 5.72e-2 (3U) and 6.48e-2 (6U), beyond the tolerance 0.05 (row 24 at the south end: 4.12e-2 and
  4.64e-2). `Check_hillsoil.py` judges only the middle half to avoid this boundary layer (Figure 3 (d)).
- The east and west hillslopes are symmetric to rounding (largest difference of z between corresponding east and west cells
  3.6e-15 m).
- The soil in the stream thickens downstream from 7.8e-4 m at the north end to 1.9e-2 m at the south end, and the ground height of
  the stream rises by that amount, but the bedrock surface moves by only 6.1e-13 m (3U) (fixed bed).
- At the end the warning `fluvial supply limiter (soil depth) fired in 1014962 cell-updates` (3U; 1014394 for 6U) is printed. It
  counts the supply limiter, which lets no cell release more than its soil thickness in one update, and the count is 3 % of all
  cell updates (264 cells × 125000 updates). The bed-load capacity of the stream is 1.83e-3 m²/s from a uniform-flow estimate
  ($`\tau_*`$ = 0.18, Ashida–Michiue formula[^ashida72]), 6 times the supply from the hillslopes (2.88e-4 m³/s of solids even at the
  outlet), so the stream is supply-limited with thin soil, and most of the counts are likely in the stream cells (no per-cell count
  is output, so this has not been isolated). The count 81034 of c2s equals 41137 + 39897 of the first and second halves of the restart.
- Runs not included in Run.sh (records in developer.md §89.13 and §89.15): with a landform time step $`\Delta t_s`$ = 100 s
  (morfac 1000), the `fluv_dzmax` limit of the bed load in the stream acts 540,000 times, a thin cover accumulates and the foot of
  the hillslopes collapses (at 40 s the limit does not act). The path without `fn_wthr` gives a state.dat byte-identical to an
  executable that has no `fn_wthr`, and a map of all 1 one byte-identical to the unspecified case (-O2; the language standard does
  not guarantee this, so it is not part of the check).

## Limitations

- W1 checks only the update of soil production, on a flat plateau with neither water nor transport. The production function is
  only the exponential law that slows as the soil thickens; this case does not check whether the values of $`W_0`$ and $`s_*`$
  suit a given region.
- C2 compares only the steady state with the analytical solution, not the landform on the way to it. The analytical solution is a
  one-dimensional solution across the valley, and only the middle half of the rows (7–18) is judged. The rows at the north and
  south ends exceed the tolerance of the second difference (5.72e-2 and 6.48e-2 in row 1).
- The values compress time for the check (U is about 6 × 10⁴ times the default uplift0 = 1 mm/yr, W0 = 3U and 6U), and a change of
  steadiness 1.18e-3 (3U) remains at the end. Coupling of hillslopes and a stream on realistic time scales is shown in
  [examples/mountain_valley](../../../examples/mountain_valley/en/README.md).
- The stream is a fixed bed without uplift, weathering or incision and serves only as the base level of the hillslopes. Incision
  and the steady slope of the stream are checked in [test/rockinc](../../rockinc/en/README.md).
- The time step of the landform update is limited not by the creep stability limit (1.26e4 s) but by the bed load in the stream
  (collapse at $`\Delta t_s`$ = 100 s; a run not included in Run.sh).
- The supply limiter reports only the total count at the end, not where it acted.

## How to run

```
make
./Run.sh            # serial (11 configurations, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2; after Run.sh)
python3 Fig.py      # draws Figures 1–3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no comparison with a reference. `Check_hillsoil.py` (analytical solutions, conservation), `cmp` (restart round trips)
and a search for the stop messages decide pass or fail. `Run_MPI.sh` runs the same 11 configurations on N ranks with the same
criteria and compares state.dat byte by byte with `save_*_serial` left by `Run.sh` (wthr_none, wthr_map, c2_w3, c2_w6). It checks
that all ranks stop even if only the rank holding the negative multiplier detects it, and that the flow and bed load of the C2
stream cross the band interfaces. The input files are included and made by `make_init.py` (regenerate them only when you change
them, e.g. `python3 make_init.py wmap > wmap.txt`).

| File | Content |
|---|---|
| `param_wthr_*.txt` | the 6 configurations of W1 (uniform, map, first and second halves of the restart, 2 input errors) |
| `param_c2_*.txt`, `param_c2s*.txt` | the 2 configurations of C2 and the 3 configurations of the restart round trip |
| `make_init.py` | input generation (W1 multipliers, negative multiplier, initial soil; C2 terrain, initial depth, soil thickness, hillslope multipliers; `c2q` prints the uniform-flow velocity and discharge of the stream) |
| `wmap.txt`, `wmap_bad.txt`, `sdinit.txt` | inputs of W1 |
| `c2_z.txt`, `c2_h.txt`, `c2_sd.txt`, `c2_hill.txt` | inputs of C2 |
| `Run.sh`, `Run_MPI.sh` | runs and checks. `Run.sh` copies save_wthr_none, save_wthr_map, save_c2_w3 and save_c2_w6 to `save_*_serial` |
| `Check_hillsoil.py` | criterion 1 (`wthr`) and criterion 4 (`c2`) |
| `Fig.py` | Figures 1–3 |
| `save_*/state.dat` | final state (z and $`s_d`$ in double precision; read by the checks and the figures) |
| `result_c2_*/Z*.bil` | ground height of C2 every 1250 s (single precision; read by the steadiness check and the figures) |
| `Screen_*.log` | console output; the check reads the line of the bed-load ledger of the open boundaries for C2 |

## Related documents

- "Long-term landform evolution (f_wthr / f_uplift)" in [Sediment and landform change](../../../docs/en/users_guide/geomorph.md)
  — `f_wthr`, `wthr_p0`, `wthr_sdstar`, `fn_wthr`, `f_uplift`, `uplift0`, `fn_uplift`. "Hillslope creep (f_creep)" in the same
  chapter — `creep_hstar` and the steady hillslope
- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §7 — the soil production function and uplift. §2 —
  depth-dependent creep
- developer.md §89.12 (ledger of bed load through open boundaries), §89.13 (map of the soil production rate fn_wthr), §89.15
  (steady hillslope of C2) (in Japanese)
- [docs/mountain_stream_plan.md](../../../docs/mountain_stream_plan.md) §11.3 (in Japanese) — verify hillslopes and the stream
  separately before combining them (C1–C4)
- [test/creep](../../creep/en/README.md) (depth-dependent creep), [test/rockinc](../../rockinc/en/README.md) (C1: steady slope
  of the stream),
  [examples/mountain_valley](../../../examples/mountain_valley/en/README.md) (C3: coupled hillslopes and stream)

## References

[^heimsath97]: Heimsath, A. M., Dietrich, W. E., Nishiizumi, K. and Finkel, R. C. (1997): The soil production function and landscape equilibrium. *Nature*, 388, 358–361.
[^johnstone15]: Johnstone, S. A. and Hilley, G. E. (2015): Lithologic control on the form of soil-mantled hillslopes. *Geology*, 43(1), 83–86. doi:10.1130/G36052.1 (checked against the abstract: when transport scales with both slope and soil depth, rock type shows up in the form of soil-mantled hillslopes. The form of the equation and the doi follow the description of Landlab's DepthDependentDiffuser)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
