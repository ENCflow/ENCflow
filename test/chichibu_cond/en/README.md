# test/chichibu_cond — Regression of a flood on a real catchment (Chichibu, 100 m grid) with the conditioned bed elevation and channel roughness 0.04

> English mirror of test/chichibu_cond/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A regression test with the same catchment, rain and computational settings as [test/chichibu](../../chichibu/en/README.md),
in which only two inputs (the elevation and the roughness of the channel cells) are replaced with the kind of inputs
used from Step 2 of the tutorial [tutorials/chichibu](../../../tutorials/chichibu/en/README.md) on. `Log.txt` is compared
with the reference (in every printed digit), and the water balance of the closed catchment is checked.
How the bed is conditioned is described in the [data README](../../chichibu/en/data_chichibu/README.md), and the channel
roughness in the chapter [Channels](../../../docs/en/users_guide/channel.md).

The serial run agrees with the reference in all 37 rows and all columns to the last digit. With the conditioned bed
the flood wave becomes faster and larger even though the channel roughness is doubled: the peak at transect 3 is
1.34 times that of test/chichibu (6,481 m³/s) and arrives 10 minutes earlier.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the bed lowering, long profile of the main stem, valley cross-sections at the transects](figs/setup.webp)

**Figure 1** Input differences from test/chichibu. (a) How much the elevation of the channel cells is lowered
(depression-filled elevation − conditioned elevation). The clusters of grey squares are the cells kept flat where the surface
looks like water (395.0 m and 519.8 m), the coloured lines are transects 1–4 and the dots the probes. (b) Long profile
of the main stem (the flow line of the depression-filled elevation; 57.2 km). The flat reaches and steps of the
depression-filled elevation become a bed that descends downstream in the conditioned elevation. (c1)–(c4) Valley
cross-sections at the transects (±8 cells along each transect). The hatched cell is the channel cell, the only cell
whose elevation differs.

| Item | Value |
|---|---|
| Terrain | The same catchment as test/chichibu (100 m grid 560 × 300, 71,486 catchment cells). Elevation `Chichibu_100m_cond.txt` (conditioned bed). The catchment mask and the channel mask (`Chichibu_100m_river_flowline.txt`, 6,515 cells) are the same. The data are read from test/chichibu (`dir_data = "../chichibu/data_chichibu"`) |
| Roughness | Hillslopes n = 0.15 (`rn0`), channel cells n = 0.04 (`rn0_rw`) |
| Boundaries | Walls outside the catchment (catchment mask). The outlet is closed too, and no water leaves the catchment |
| Initial | No water |
| Rain | Uniform over the catchment. Triangle of 0 at 0 min, 200 mm/h at 30 min, 0 at 60 min (total 100 mm). The intensity is updated every minute. No infiltration, interception or evaporation |
| Computation | Dynamic wave (`f_govequation = 0`), Δt = 2.5 s, 6 hours. ENC settings as in test/chichibu (defaults, with `p_adv_upwind_index = 0.1` and `dd = dv = 0.1 mm`) |
| Output | `Log.txt` every 10 minutes (S with all significant digits). Discharges at transects 1–4 and depths at the two probes, the same as test/chichibu, every minute, and the depth field every 10 minutes (none of them judged) |

**Differences from test/chichibu.** The active settings of `param.txt` differ in these three lines only (`dir_data`
shares the data; the set of data read is the same).

| Setting | test/chichibu | This case |
|---|---|---|
| `fn_z` (elevation) | `Chichibu_100m_filled2.txt` (depression-filled) | `Chichibu_100m_cond.txt` (bed conditioned in the channel cells only) |
| `rn0_rw` (roughness of the channel cells) | 0.02 | 0.04 |
| `dir_data` | `data_chichibu` | `../chichibu/data_chichibu` |

**Difference 1: elevation of the channel cells.** `Chichibu_100m_cond.txt` rebuilds only the channel cells (6,515) of
the depression-filled elevation, fitted to the valley floor of a 10 m grid elevation of the same catchment. The
elevation outside the channel cells is the same. The procedure is
([data README](../../chichibu/en/data_chichibu/README.md)):

1. Reference elevation: for each 100 m cell, the minimum (valley-floor height) of the 10 m grid elevation (depression-filled) inside it.
2. Set each channel cell to the lower of the reference and the depression-filled elevation.
3. From upstream to downstream, take the lower of this and the height of the inflowing cell with the largest drainage area (cutting the bumps where a cell misses the valley floor).
4. From downstream to upstream, raise cells lower than their downstream neighbour to its height.
5. Turn the remaining flat reaches into a uniform slope down to the foot of the step downstream.

The 86 cells at the two places where the 10 m elevation looks like a water surface (a reservoir at 395.0 m and a reach
at 519.8 m that looks like the upstream side of a dam) are flat at those heights. The connections of the channel cells
(the flow lines) are taken from the depression-filled elevation and are the same in both cases.

| Item | Value |
|---|---|
| Channel cells lowered | 6,478 (median 22.0 m, max 76.9 m) |
| Channel cells raised | 9 (the water surface at 519.8 m; max 1.78 m) |
| Links at the same height as the downstream cell | 1,294 → 86 over all channel cells ([data README](../../chichibu/en/data_chichibu/README.md)); 304 → 18 on the 480 links of the main stem |

The bed becomes the valley-floor height inside the cell instead of the cell-average elevation, so the channel cells are
cut deeper than the cells beside them (Figure 1 (c)).

**Difference 2: roughness of the channel cells.** `rn0_rw` goes from 0.02 to 0.04. 0.04 is the lower end of the Manning
n guide for mountain streams, 0.04–0.06 ([Recommended values by pattern](../../../docs/en/users_guide/channel.md#recommended-values-by-pattern)
in the channel chapter; conventional values[^chow59]), and the same value as in the tutorial. The hillslope roughness
(0.15) is the same.

## Theory

**What is compared.** The reference `Log.txt` and the water balance of the closed catchment. There is neither an
analytical solution nor observations for the flood on real terrain, so which way the two input differences change the
flow is only estimated from the uniform-flow relation below.

**Water balance.** The outside of the catchment and the outlet are walls, and there is no infiltration or evaporation,
so all the rain stays in the catchment. Holding the intensity for each minute shifts the storage slightly from the
integral of the triangle until one hour (derivation in the theory section of [test/chichibu](../../chichibu/en/README.md)).

```math
S(t_k) - P(t_k) = -\left(\frac{\Delta t_p}{2} - \Delta t\right)\left|\frac{dI}{dt}\right|\min(t_k,\ T - t_k)\quad (t_k \le T),
\qquad
S(t) = P(T) = \frac{1}{2} I_{max} T = 100\ \mathrm{mm}\quad (t \ge T)
```

**Effect of the roughness and the bed.** For uniform flow in a wide channel of width $`B`$ (Manning formula), doubling
the roughness at the same discharge $`Q`$ and slope $`S_0`$ multiplies the depth by $`2^{3/5}`$ and the velocity by
$`2^{-3/5}`$[^chow59].

```math
Q = \frac{1}{n} B\, h^{5/3} S_0^{1/2}
\quad\Rightarrow\quad
\frac{h(n = 0.04)}{h(n = 0.02)} = 2^{3/5} = 1.52,
\qquad
\frac{u(n = 0.04)}{u(n = 0.02)} = 2^{-3/5} = 0.66
```

The roughness alone makes the flood wave slower and smaller. On the other hand, the channel of the depression-filled
elevation has reaches of zero slope (304 of the 480 links of the main stem), where water ponds above the steps
and the wave is delayed. Conditioning the bed makes the slope descend steadily downstream, so the wave becomes faster.
Which effect wins is found by the computation (Results).

| Symbol | Meaning | Unit |
|---|---|---|
| $`S`$ | Domain-average storage (S of `Log.txt`) | m |
| $`P`$, $`I`$ | Cumulative rain and rainfall intensity ($`I_{max}`$ = 200 mm/h) | mm, mm/h |
| $`\Delta t_p`$, $`\Delta t`$, $`T`$ | Rain update interval (60 s), time step (2.5 s), rain duration (60 minutes) | s |
| $`Q`$, $`B`$ | Discharge and width of the channel | m³/s, m |
| $`h`$, $`u`$ | Depth and velocity in the channel | m, m/s |
| $`n`$, $`S_0`$ | Manning roughness coefficient and bed slope | s/m^(1/3), — |

## Pass criteria

`Run.sh` compares each number in `result/Log.txt` with the number at the same position in `reference/Log.txt`. $`a`$ is
the computed value, $`b`$ the reference value, and $`q`$ the last printed digit of the number ($`10^{-14}`$ m for S, $`10^{-4}`$ m for
h_max, 0.1 % for Runge, and so on). The test passes if every number satisfies the condition below (ULP = 0, RTOL = 0:
all printed digits agree) and the non-numeric items (such as the time) and the numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

If `param.txt` differs from `reference/param.txt`, the comparison is refused as impossible. `Run_MPI.sh N` compares an
N-rank computation (default 2) with the same serial reference under the same condition. The water balance and the
records at the transects and probes are not judged.

## Results

![Results: the judged values of Log.txt with the reference, the residual of the water balance, the difference from the reference](figs/result_log.webp)

**Figure 2** The judged values of `Log.txt`. Open markers are the reference, dots and lines the computation. (a)
Domain-average storage S and rain P. (b) Difference between S and P; the line is the prediction from the intensity held
for each minute. (c)–(g) Maxima within the 10 minutes before each row (depth, velocity, unit discharge, Courant number,
and the share of recomputed edges). (h) Largest difference from the reference for each column (in units of the last printed digit).
The grey band is the tolerance (no difference).

![Results: maximum depth over 6 hours, discharges at the transects, depths at the probes, water surface along the main stem](figs/chichibu_cond.webp)

**Figure 3** Extent of the flood and discharges (records not judged). (a) Maximum depth over 6 hours. (b) Discharges
at transects 1–4. (c) Depths at the probes. In (b) and (c), solid lines are this case and dashed lines test/chichibu. (d) Water
surface along the main stem from 30 km downstream to the outlet. The dotted line is the maximum level and the coloured
lines the levels at 2, 4 and 6 hours.

**Judgement.** `Run.sh` prints `PASS: result/Log.txt (identical)` and the test passes. The numbers in the 7 columns
(S, Runge, ex_flux, Cn_max, h_max, V_max, Q_max) of the 37 rows agree with the reference in all digits (Figure 2 (h);
the difference is 0 digits). S is constant at 0.10000000000000 m (100 mm) from 1 hour on, and up to 1 hour the
difference between S − P and the prediction from the intensity held for each minute is at most 4.8 × 10⁻¹² mm (the
last printed digit of S is 10⁻¹¹ mm). ex_flux is 0 in all rows.

| Item | This case | test/chichibu |
|---|---|---|
| Largest Cn_max | 0.649 (1 h 10 min) | 0.764 (1 h 40 min) |
| Largest V_max | 20.9 m/s (1 h 10 min) | 25.4 m/s (1 h 40 min) |
| Largest Q_max | 94.4 m²/s (1 h 30 min) | 68.9 m²/s (1 h 40 min) |
| Runge | 99.1 % at 10 min, 2.4 % at 20 min, 0.1 % or less from 1 hour on | 98.6 % at 10 min, 2.0 % at 20 min, 0.1 % or less from 1 hour on |
| Pond at the outlet (6 hours) | Depth 36.41 m, level 140.21 m (bed 103.80 m) | Depth 34.18 m, level 141.58 m (bed 107.40 m) |

**Propagation of the flood.** Even with the channel roughness doubled, the conditioned bed makes the flood wave faster
and larger (Figure 3 (b)). The difference is largest at transect 3, where the peak is 1.34 times larger and 10 minutes
earlier. In test/chichibu, a reach made flat by depression filling (s = 14.3–16.9 km) upstream of transect 3 holds the
flood; in this case it is a bed falling downstream. Transect 4 is only 2 % larger and 2 minutes earlier.

| Transect | Position s on the main stem | This case | test/chichibu | Ratio of the peaks |
|---|---|---|---|---|
| 1 | 0.00 km | 1,196 m³/s, 48 min | 1,182 m³/s, 50 min | 1.01 |
| 2 | 6.07 km | 3,132 m³/s, 54 min | 2,962 m³/s, 57 min | 1.06 |
| 3 | 17.44 km | 6,481 m³/s, 82 min | 4,827 m³/s, 92 min | 1.34 |
| 4 | 46.46 km | 5,923 m³/s, 181 min | 5,826 m³/s, 183 min | 1.02 |

**Depths at the probes.** The largest depths are 1.81 m at P1 (48 min) and 3.87 m at P2 (54 min), 1.72 and 2.17 times
those of test/chichibu (1.05 m, 1.78 m; Figure 3 (c)). For the same discharge the roughness alone gives 1.52 times
(Theory); we take the larger remainder to come from the channel cells being cut deeper than the cells beside them, so
that the flow gathers in the channel cells (Figure 1 (c); this test does not separate the two).

**Pond at the closed outlet.** The level of the pond in the outlet channel cells (479, 35)–(479, 37) (three cells at the
same height, 103.80 m) is 119.1, 137.7 and 140.2 m at 2, 4 and 6 hours, and it reaches up the main stem to s = 50.7, 44.1
and 44.0 km (Figure 3 (d)). The pond level exceeds the bed at transect 4 (127.73 m) at 170 min, which, unlike
test/chichibu (230 min), is before the peak at transect 4 (181 min). In a comparison with a computation with the outlet
open (record of developer.md §114.7; this test does not run it), the pond affects transect 4 from 163 min and lowers the
discharge by up to 492 m³/s (22 %), but the peak changes by only 0.1 %. To check this with the outlet open, add
`fn_boundary = "-"` to `&list_sysparam` and append the following to `param.txt` (it turns the two outlet channel cells
into stage cells held at a level below the bed, that is, a free drain).

```
&list_bound_stage
  stage_cell(:,1,1) = 479, 36
  stage_cell(:,2,1) = 479, 37
  stage_eta(1) = 100.0
/
```

## Limitations

- The flood discharges and depths are not checked against observations. Which of the two inputs is closer to reality is
  unknown. The comparison with the reference detects that the result changed; it does not show that the result is
  right.
- Only the 10-minute rows of `Log.txt` (domain averages and maxima) are judged. The records at the transects and probes
  and the depth fields are not compared.
- The outlet is closed, so the backwater of the pond at the outlet changes the flow at transect 4 (Results). A practical
  computation puts a stage or free-outflow boundary at the outlet ([Boundary conditions](../../../docs/en/users_guide/boundary.md)).
- The channel is a raster one cell wide, and the roughness is uniform (0.04) over the whole network. When a computation
  includes channels of different types from mountain streams to lowland rivers, give the roughness of each channel cell
  as a field ([Recommended values by pattern](../../../docs/en/users_guide/channel.md#recommended-values-by-pattern) in the
  channel chapter).
- The 10 m grid elevation used to condition the bed is not in the repository, and there is no utility that performs the
  procedure ([data README](../../chichibu/en/data_chichibu/README.md)).

## How to run

```
make
./Run.sh          # serial (about 25 min of CPU on one thread); compares Log.txt with the reference (ULP = 0)
./Run_MPI.sh 2    # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py    # draw Figures 1-3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the result (absolute rule 1 of CLAUDE.md).
The CI on every push does not run this case because of its run time; the nightly CI runs it serial, with MPI (np = 1,
2, 4) and with the `-fcheck=all` build. The dashed lines of Figure 3 are drawn only when `result/` of test/chichibu
exists.

| File | Content |
|---|---|
| `param.txt` | Parameters (the data are read from `../chichibu/data_chichibu`) |
| `Run.sh`, `Run_MPI.sh` | Run and compare with the reference |
| `reference/` | The `Log.txt` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (the setup from the two elevations and `param.txt`, the results from `result/`, `reference/Log.txt` and `../chichibu/result/`; the drawing functions of `../chichibu/Fig.py` are used) |
| `result/` | Results (`Log.txt`, depths every 10 minutes, `probes/`, `fluxes/`) |

## Related documents

- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — elevation, catchment mask and channel mask inputs
- [Channels](../../../docs/en/users_guide/channel.md) — channel mask and channel roughness (recommended values by pattern)
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the columns of `Log.txt` and the ENC settings
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — stage cells that open the outlet
- [tutorials/chichibu](../../../tutorials/chichibu/en/README.md) — the tutorial on the same catchment with a 200 m grid (Step 2 explains the conditioned bed)
- [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md) — an example on the same catchment comparing how the terrain is given, the grid and the treatment of advection (the effect of conditioning the bed)
- [test/chichibu](../../chichibu/en/README.md) (regression with the depression-filled elevation and channel roughness 0.02, and the settings of the derived experiments), [test/chichibu_icmap](../../chichibu_icmap/en/README.md) (regression on the same catchment checking the distribution of an interception-ratio field)
- developer.md §111 (conditioned elevation: the procedure in §111.13 and §111.16, the design of this case in §111.19 and §111.20), §114.7 (comparison with a computation with the outlet open)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning formula and tables of Manning's n)
