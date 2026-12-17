# test/chichibu — Regression of a flood on a real catchment (Chichibu, 100 m grid), and the settings of derived experiments

> English mirror of test/chichibu/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A regression test that computes a 6-hour flood from uniform rain totalling 100 mm on the Chichibu catchment of the
upper Arakawa (714.9 km²; 100 m grid, 560 × 300) and compares `Log.txt` with the reference. There is no analytical
solution for a flood on real terrain, so what is checked is that the result does not change from the reference (in
every printed digit) and the water balance of the catchment with its outlet closed. The test pins down the
behaviour of the ENC grid on real terrain as a whole, from the collection of hillslope water into the channels and
the flood wave in the channels to the pond at the closed outlet. How the inputs are made is described in
[Geographic information](../../../docs/en/users_guide/geoinfo.md), and the computational settings in
[Shallow water flow computation](../../../docs/en/users_guide/swflow.md).

The serial run agrees with the reference in all 37 rows and all columns to the last digit. The peak discharge at
transect 4 (10.8 km upstream of the outlet along the main stem) is 5,826 m³/s (183 min). The other `param_*.txt`
(44 files) are the settings of the derived experiments of developer.md §68; they have no reference and are not judged.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the catchment, long profile of the main stem, close-up of the profile, rain](figs/setup.webp)

**Figure 1** Setup. (a) Depression-filled elevation (shaded), channel cells (`fn_rw`), main stem (flow line),
transects 1–4 (coloured lines) and probes P1, P2 (dots). Outside the catchment are walls, and the channel cell at the
outlet is closed too. (b) Long profile of the main stem: 57.2 km from the channel cell of transect 1 to the outlet,
following the flow line of the depression-filled elevation (steepest descent over 8 neighbours; Priority-Flood on
flats). The dashed line is the conditioned bed elevation of [test/chichibu_cond](../../chichibu_cond/en/README.md).
(c) Close-up of the profile. Depression filling fills the hollows of the valley floor flat, so the channel gets flat
reaches and steps (304 of the 480 links of the main stem are flat). (d) Rain. The computation holds the triangular
intensity for each minute.

| Item | Value |
|---|---|
| Terrain | Chichibu catchment, 100 m grid 560 × 300 (56 km × 30 km), 71,486 catchment cells. Elevation `Chichibu_100m_filled2.txt` (depression-filled), catchment mask `Chichibu_100m_basin.txt`, channel mask `Chichibu_100m_river_flowline.txt` (moved onto the flow lines of the elevation; 6,515 cells). Origin in the [data_chichibu README](data_chichibu/README.md) |
| Roughness | Hillslopes n = 0.15 (`rn0`), channel cells n = 0.02 (`rn0_rw`) |
| Boundaries | Walls outside the catchment (catchment mask). The outlet is closed too, and no water leaves the catchment |
| Initial | No water |
| Rain | Uniform over the catchment. Triangle of 0 at 0 min, 200 mm/h at 30 min, 0 at 60 min (total 100 mm). The intensity is updated every minute (the default of `dt_prupdate`). No infiltration, interception or evaporation |
| Computation | Dynamic wave (`f_govequation = 0`), Δt = 2.5 s, 6 hours. ENC settings are the defaults (`f_advection_scheme = 3`, `f_opening_dynamic = 3`, `f_advection_donor = 4`, `f_dry_head_cap = 4`, `f_advection_bend = 2`, `f_advection_lateral = 2` and others), changing only `p_adv_upwind_index = 0.1` (default 0.5) and the threshold and minimum depths `dd = dv = 0.1 mm` (default 1 mm) |
| Output | `Log.txt` every 10 minutes (S with all significant digits, plus the column of the maximum unit discharge Q_max). Discharges at transects 1–4 and depths at the two probes every minute, and the depth field every 10 minutes (none of them judged) |

**Settings of the derived experiments.** `param_*.txt` are the settings of the experiments of developer.md §68 and
others. None has a reference; running `./encflow param_xxx.txt` writes to `result_xxx/` (each file sets `dir_result`).
The differences from `param.txt` are in the table. All of them use the original channel masks (for 100 m the 9,582
cells of `Chichibu_100m_river.txt`, for the other grids `*_river.txt` of each grid, and for `param500r_*` only
`Chichibu_500m_river_from100m.txt`) and `f_gravity_correction = 1`. Settings not written take the current defaults,
so at 100, 200 and 500 m even the files with `base` in their name run with the default dynamic reassignment of
blocked openings (`f_opening_dynamic = 3`; developer.md §68.41) (only the 50 m `param50_base_*` have no opening
correction). `_s1` and `_s3` in the names are `f_advection_scheme` 1 and 3, and `_noadv` means no advection term
(`f_govequation = 1`).

| Group | Files | Difference from `param.txt` | Record |
|---|---|---|---|
| Advection (100 m) | `param_base_{noadv,s1,s3}.txt` | No advection, scheme 1, scheme 3 | §68.12, §68.13 |
| Extent of the reassignment | `param_dyn_{noadv,s1,s3}.txt`, `param_dyn2_{s1,s3}.txt` | `f_opening_dynamic` = 1 (edges between channel cells), 2 (all edges) | §68.14, §68.38 |
| Advection donor | `param_dyn_s3_donor3.txt` | `f_opening_dynamic = 1`, `f_advection_donor = 3` (the donor rule before the default 4) | §102 |
| Cap on edge depth | `param_cap.txt` | `f_dry_head_cap = 1` | §68.16, §108 |
| 50 m grid | `param50_{base,dyn}_{s1,s3}.txt`, `param50_dyn_noadv.txt` | `data_chichibu_50m` (1120 × 600), Δt = 1.25 s. base has `f_opening_dynamic = 0`, dyn 1 | §68.18 |
| 200 m grid | `param200_{base,dyn}_{s1,s3}.txt`, `param200_dyn_noadv.txt` | Data of tutorials/chichibu (280 × 150), Δt = 5 s. dyn has `f_opening_dynamic = 1` | §68.18 |
| 500 m grid | `param500_{base,dyn}_{s1,s3}.txt`, `param500r_{base,dyn}_{s1,s3}.txt` | `data_chichibu_500m` (112 × 60), Δt = 12.5 s. dyn has `f_opening_dynamic = 1`. r is a channel mask gathered from the 100 m channel network | §68.18 |
| Channel width (no walls) | `param_w{50,100}_{s1,s3}.txt`, `param200_w{50,100}_s3.txt` | `fn_width` of `&list_channel` (uniform 50 or 100 m). At 200 m, `data_chichibu_200m` and `f_opening_dynamic = 1` | §68.12, §68.24, §68.38 |
| Levees of zero height | `param_lev0_{s1,s3}.txt`, `param_lev0{a0,a2,d0}_s1.txt`, `param_lev1_{s1,s3}.txt`, `param_lev5_s3.txt` | `bank0 = 0` (5 m for lev5), `f_bank_datum = 1` (0 for d0), `f_bank_aggr = 1` (0 for a0, 2 for a2), `f_bank_opening = 0` (1 for lev1 and lev5). lev5 also puts probes at the two cells near the outlet (479, 36), (480, 36) and records every 2.5 s | §68.12, §68.25, §68.29 |
| Transects along the main stem | `param_reach_{s1,s3}.txt` (`record_reach.txt`, `path_mainstem.csv`) | 11 transects along the main stem plus one at the position of transect 4 (12 in all; no probes), `f_opening_dynamic = 1` | §68.17 |

## Theory

**What is compared.** The main comparison is with the reference `Log.txt` (made after a person checked the result).
There is no analytical solution for a flood on real terrain. Separately, the domain-average storage S can be checked
by the water balance below.

**Water balance.** Outside the catchment are walls, the outlet is closed too, and there is no infiltration or
evaporation, so all the rain that falls on the catchment stays in it.

```math
S(t) = \frac{1}{N}\sum_{c=1}^{N} h_c(t) = P(t) = \int_0^t I(t')\,dt',
\qquad
P(T) = \frac{1}{2} I_{max} T = 100\ \mathrm{mm}
```

**Intensity held for each minute.** The computation evaluates the rainfall intensity $`I(t)`$ every minute
($`\Delta t_p`$) at the end time $`t_n + \Delta t`$ of the updating step and holds it until the next update. On the
rising side of the triangle this value is below the average over the interval, so the cumulative rain lags slightly
behind the integral of the triangle. On the falling side it runs slightly ahead, and the two cancel exactly at one
hour. At the minute marks $`t_k`$ the difference is (the same formula as [test/chichibu_icmap](../../chichibu_icmap/en/README.md))

```math
S(t_k) - P(t_k) = -\left(\frac{\Delta t_p}{2} - \Delta t\right)\left|\frac{dI}{dt}\right|\min(t_k,\ T - t_k)
```

−1.53 mm at 30 minutes, −0.51 mm at 10 and 50 minutes, and 0 from one hour on.

**Propagation of the flood (no solution to compare with).** Rain on the hillslopes collects into the channels by
hillslope flow and goes down the channels as a flood wave. The shape of the discharge at the transects is set by the
hillslope and channel roughness, the long profile of the channels (steps and flat reaches) and the representation of
the channels (a raster one cell wide), and this case has neither an analytical solution nor observations. The outlet
is closed, so the water that reaches it accumulates as a pond, and the pond level backs up the main stem.

| Symbol | Meaning | Unit |
|---|---|---|
| $`S`$ | Domain-average storage (average depth of the active cells; S of `Log.txt`) | m |
| $`N`$, $`h_c`$ | Number of active cells (71,486) and depth of cell $`c`$ | —, m |
| $`P`$, $`I`$ | Cumulative rain and rainfall intensity ($`I_{max}`$ = 200 mm/h) | mm, mm/h |
| $`\Delta t_p`$, $`\Delta t`$ | Rain update interval (60 s) and time step (2.5 s) | s |
| $`T`$ | Rain duration (60 minutes) | s |

## Pass criteria

`Run.sh` compares each number in `result/Log.txt` with the number at the same position in `reference/Log.txt`. $`a`$ is
the computed value, $`b`$ the reference value, and $`q`$ the last printed digit of the number ($`10^{-14}`$ m for S, $`10^{-4}`$ m for
h_max, 0.1 % for Runge, and so on). The test passes if every number satisfies the condition below (ULP = 0, RTOL = 0:
all printed digits agree) and the non-numeric items (such as the time) and the numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

If `param.txt` differs from `reference/param.txt`, the comparison is refused as impossible. `Run_MPI.sh N` compares an
N-rank computation (default 2) with the same serial reference under the same condition. The water balance (Theory) and
the records at the transects and probes are not part of the judgement of `Run.sh`. The derived experiments are not
judged.

## Results

![Results: the judged values of Log.txt with the reference, the residual of the water balance, the difference from the reference](figs/result_log.webp)

**Figure 2** The judged values of `Log.txt`. Open markers are the reference, dots and lines the computation. (a)
Domain-average storage S and rain P. (b) Difference between S and P; the line is the prediction from the intensity held
for each minute. (c)–(g) Maxima within the 10 minutes before each row (depth, velocity, unit discharge, Courant number,
and the share of edges recomputed by the adaptive Runge–Kutta scheme). (h) Largest difference from the reference for each column (in units of the
last printed digit). The grey band is the tolerance (no difference).

![Results: maximum depth over 6 hours, discharges at the transects, depths at the probes, water surface along the main stem](figs/chichibu.webp)

**Figure 3** Extent of the flood and discharges (records not judged). (a) Maximum depth over 6 hours (H9999). (b)
Discharges at transects 1–4. (c) Depths at the probes. (d) Water surface along the main stem from 30 km downstream to
the outlet. The dotted line is the maximum level and the coloured lines the levels at 2, 4 and 6 hours.

**Judgement.** `Run.sh` prints `PASS: result/Log.txt (identical)` and the test passes. The numbers in the 7 columns
(S, Runge, ex_flux, Cn_max, h_max, V_max, Q_max) of the 37 rows agree with the reference in all digits (Figure 2 (h);
the difference is 0 digits).

| Item | Value |
|---|---|
| Difference from the reference | 0 digits in all 7 columns of the 37 rows (tolerance 0 digits) |
| S (from 1 hour on) | Constant at 0.10000000000000 m (100 mm) |
| Difference between S − P and the prediction from the intensity held for each minute | At most 4.8 × 10⁻¹² mm (the last printed digit of S is 10⁻¹¹ mm) |
| Largest Cn_max | 0.764 (1 h 40 min) |
| Largest V_max and Q_max | 25.4 m/s and 68.9 m²/s (both at 1 h 40 min) |
| Runge | 98.6 % at 10 min, 2.0 % at 20 min, 0.1 % or less from 1 hour on, 0.0 % from 2 h 10 min on |
| ex_flux | 0 in all rows |

**Water balance.** S differs from the rain P only by the effect of holding the intensity for each minute up to 1 hour
(−1.53 mm at 30 min), and afterwards S is constant at 100 mm (Figure 2 (a), (b)). No water enters or leaves the closed
catchment, and even the effect of how the rain is applied is accounted for. Runge reaches 98.6 % in the first
10 minutes but is 2.0 % at 20 min and 0.1 % or less from 1 hour on, so it does not stay high (guidance on the time step
in "How to read and check" of [Shallow water flow computation](../../../docs/en/users_guide/swflow.md)).

**Propagation of the flood.** The discharge peaks grow and come later from upstream to downstream (Figure 3 (b)). The
largest depths at the probes are 1.05 m at P1 (50 min) and 1.78 m at P2 (57 min), 20–27 minutes after the peak of the
rain (30 min).

| Transect | Position s on the main stem | Peak discharge | Time of the peak |
|---|---|---|---|
| 1 | 0.00 km | 1,182 m³/s | 50 min |
| 2 | 6.07 km | 2,962 m³/s | 57 min |
| 3 | 17.44 km | 4,827 m³/s | 92 min |
| 4 | 46.46 km (10.8 km upstream of the outlet) | 5,826 m³/s | 183 min |

**Pond at the closed outlet.** A pond forms in the outlet channel cells (479, 35)–(479, 37) (three cells at the same
height, 107.40 m), and its depth keeps rising until 6 hours, to 34.18 m (level 141.58 m). From 3 hours on, h_max is the
depth of this pond. The pond level at 2, 4 and 6 hours is 119.3, 138.0 and 141.6 m, and it reaches up the main stem to
s = 52.0, 44.3 and 44.1 km (Figure 3 (d)). The pond level exceeds the bed at transect 4 (136.71 m) at 230 min, after the
peak at transect 4 (183 min). The later part of the recession at transect 4 is discharge inside the backwater of the
pond.

**Flat reaches of depression filling.** h_max has a hump of 15.7 m at 1.5 hours. It is the depth of flood water held in
the reach upstream of transect 3 that depression filling made flat (s = 14.3–16.9 km, 22 cells at 394.64 m). Flat
reaches of the depression-filled elevation dam the flood wave and hold deep water. With the conditioned bed
([test/chichibu_cond](../../chichibu_cond/en/README.md)), this reach is a bed falling downstream.

## Limitations

- The flood discharges and depths are not checked against observations. The comparison with the reference detects
  that the result changed; it does not show that the result is right.
- Only the 10-minute rows of `Log.txt` (domain averages and maxima) are judged. The records at the transects and probes
  and the depth fields are not compared, so local changes that do not show in the maxima are missed.
- The outlet is closed, so the backwater of the pond changes the flow in the downstream reach including transect 4
  (Results). A practical computation puts a free-outflow or stage boundary at the outlet
  ([Boundary conditions](../../../docs/en/users_guide/boundary.md)).
- The depression-filled elevation leaves flat reaches and steps in the channels. This bed has many places where the
  flow changes abruptly, which makes it good at detecting regressions, but it delays the flood wave and makes the
  downstream peak depend strongly on the grid. Under the conditions of the example
  [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md), the peak at transect 4 differs between the
  200 m and 100 m grids by about 30 % with the depression-filled elevation and about 10 % with the conditioned bed (the
  effect of the conditioned bed). The regression with the conditioned bed is
  [test/chichibu_cond](../../chichibu_cond/en/README.md).
- The derived experiments are not judged. The values in the records of developer.md were computed with the code and
  defaults of that time; running them with the current code does not give the same values (settings not written take
  the current defaults). The conclusions of the records (scheme 1 diverges in velocity at 50 m while scheme 3
  converges from 100 to 50 m, §68.18; walled natural banks become rough, so use the wall-less width for natural banks,
  §68.24, §68.29) rest on the computations of that time.

## How to run

```
make
./Run.sh                      # serial (about 25 min of CPU on one thread); compares Log.txt with the reference (ULP = 0)
./Run_MPI.sh 2                # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py                # draw Figures 1-3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
./encflow param_dyn_s3.txt    # example of a derived experiment (writes result_dyn_s3/; not judged)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the result (absolute rule 1 of CLAUDE.md).
The CI on every push does not run this case because of its run time; the nightly CI runs it serial, with MPI (np = 1,
2, 4) and with the `-fcheck=all` build.

| File | Content |
|---|---|
| `param.txt` | Parameters of the regression case |
| `param_*.txt`, `param50_*.txt`, `param200_*.txt`, `param500*.txt` | Settings of the derived experiments (44 files; table in Setup) |
| `Run.sh`, `Run_MPI.sh` | Run and compare with the reference |
| `reference/` | The `Log.txt` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (the setup from the inputs, the results from `result/` and `reference/Log.txt`) |
| `data_chichibu/`, `data_chichibu_50m/`, `data_chichibu_200m/`, `data_chichibu_500m/` | Elevations, catchment masks, channel masks and channel widths of the 100, 50, 200 and 500 m grids |
| `record_reach.txt`, `path_mainstem.csv` | `&list_record` of 11 transects along the main stem (the same as transects 1–11 of `param_reach_*`), and the cells of the main stem of the original channel mask (364 cells, 42.5 km) |
| `Plot_chichibu_flux.plt`, `Plot_chichibu_map.plt`, `Plot_flux.plt` | View the results with gnuplot (transect discharges, depth and velocity fields) |
| `result/` | Results (`Log.txt`, depths every 10 minutes, `probes/`, `fluxes/`) |

## Related documents

- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — elevation, catchment mask and channel mask inputs
- [Channels](../../../docs/en/users_guide/channel.md) — channel mask and channel roughness, subgrid channel width and levees (derived experiments)
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the columns of `Log.txt` (definition of S) and the ENC settings
- [Advection schemes](../../../docs/en/users_guide/advection.md), [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md), [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) — the default ENC settings
- [tutorials/chichibu](../../../tutorials/chichibu/en/README.md) — the tutorial on the same catchment with a 200 m grid
- [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md) — an example on the same catchment comparing how the terrain is given, the grid and the treatment of advection
- [test/chichibu_cond](../../chichibu_cond/en/README.md) (regression with the conditioned bed and channel roughness 0.04), [test/chichibu_icmap](../../chichibu_icmap/en/README.md) (regression on the same catchment checking the distribution of an interception-ratio field)
- developer.md §68 (records on advection and opening correction in raster channels: §68.12–§68.18, §68.24, §68.25, §68.29), §109 (moving the channel mask onto the flow lines), §111 (conditioned elevation)
