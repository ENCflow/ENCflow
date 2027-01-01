# test/gwsect — Water handed between the surface and the subsurface or water sources on cells with a cross-section shape σ

> English mirror of test/gwsect/README.md. The Japanese file is the master copy.

[日本語](../README.md)

On a cell with a [cross-section shape (sigma law)](../../../docs/en/users_guide/channel.md#cross-section-shape-sigma-law)
(`p_sect_m`), the surface water depth $`h`$ is the depth of the water level, and the volume is proportional to the
rectangular-equivalent depth $`v_h(h)`$. This conservation test checks that the volume is kept when modules outside the
shallow-water flow (infiltration and seepage of the groundwater, the conduit layer, snowmelt) add water to or remove it
from the surface. It lays a σ channel over the same closed valley as [test/gwwidth](../../gwwidth/en/README.md) and uses
the total water, the rain total, the concentration of a tracer carried by the rain, and the evapotranspiration total.
The transfer rules are in [channel models explained](../../../docs/en/users_guide/channel_models.md) §3 and
developer.md §26.2 and §27.1.

After the rain (from the start for snowmelt) the total water stays constant to a relative $`2 \times 10^{-12}`$ in
4 configurations, and the final total matches the rain total to a relative $`2 \times 10^{-8}`$. The concentration of
the tracer carried by the rain stays at 1 mg/L on every cell deeper than 1 mm at every time (seepage, no width, conduit layer), and the
increase of the evapotranspiration from 0.5 h matches PET × area × time to a relative $`6.3 \times 10^{-8}`$ (σ + channel width; the
digits of evap.csv) and $`4.2 \times 10^{-16}`$ (σ only). Log.txt and wq.csv of param.txt must match the reference bit
for bit; `Check_gwsect.py` decides the rest.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section, σ sections and rectangular-equivalent depth of the closed valley](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A closed valley of 12 × 8 cells; column 10 is the σ channel (the light-blue strip is the
2 m channel width; in the 2 configurations without the width, the whole width of column 10 is the channel). The square
is the land outfall of param_gwc.txt. (b) Cross-section (columns 6–12). Column 10 is cut 0.5 m below the ground
elevation (`depth_rw`), and that depth is the transition depth D of σ. The rain soaks into the soil, the lateral
groundwater flow gathers it toward the valley, and it seeps out into the channel. (c) Sections of column 10 (vertical
exaggeration). Water of depth h = 0.3 m is drawn in the 2 m wide σ section and in the full-cell σ section without the
width. The surface width is $`W\,\sigma(h)`$, and the dashed line is the rectangle of the same area (height $`v_h`$).
(d) Rectangular-equivalent depth $`v_h(h)`$. When $`\Delta v`$ is added to the surface, adding it as a volume gives the
depth $`v_h^{-1}(v_h(h) + \Delta v)`$ (①), while adding $`\Delta v`$ to the depth increases the volume by only about
$`\sigma(h)\,\Delta v`$ (②).

| Item | Value |
|---|---|
| Domain | 12 × 8 cells (Δx = Δy = 10 m, total area of the active cells $`A_{\mathrm{dom}}`$ = 9600 m²). Closed walls on all four sides (no outflow) |
| Terrain | The same east–west V-shaped valley as test/gwwidth (`data_gwsect/z.txt`). The channel in column 10 is cut 0.5 m deep (`depth_rw` = 0.5; the channel bed is at −0.5 m) |
| Channel | Column 10 is the channel mask (`rw.txt`). Cross-section shape $`\sigma(h) = (h/D)^{0.5}`$ (`p_sect_m` = 0.5, D = `depth_rw` = 0.5 m). In the configurations with the channel width W = 2 m (`width.txt`), $`w_{\mathrm{frac}}`$ is 0.2 in the middle 6 cells and 0.1 in the north and south end cells |
| Soil | 0.5 m thick, specific yield 0.1 (subsurface capacity 0.05 m; configurations 1, 2, 5, 6 that use Green-Ampt) |
| Infiltration | Green-Ampt, infiltration capacity 200 mm/h (all rain infiltrates until the soil is full) |
| Groundwater | Lateral hydraulic conductivity 36000 mm/h (configurations 1 and 2) |
| Roughness | n = 0.05 |
| Water quality | Rain concentration 1 mg/L (in configuration 3 the water leaving the conduit for the surface is also 1 mg/L) |
| Time | dt = 0.5 s |
| Output | Log.txt every 30 minutes (the S columns at full precision; `f_disp_debug = 1`), wq.csv and evap.csv every 10 minutes, maps of depth, concentration and others (bil, float32) every hour |

There are 6 configurations. The rain intensity is given as a `prval` time series (constant, then 0 within 1 minute);
the totals are the values in the wq.csv ledger.

| Configuration | Settings file | Difference | Water | Duration | Criteria |
|---|---|---|---|---|---|
| 1 | `param.txt` | σ + channel width 2 m, Green-Ampt + lateral flow (seepage on the valley floor) | Rain 50 mm/h for 1 hour, total 50.826 mm | 6 h | Regression, 1, 2, 3, 4 |
| 2 | `param_nowidth.txt` | Configuration 1 without the channel width (σ is a full-cell section) | Same as configuration 1 | 6 h | 1, 2, 3, 4 |
| 3 | `param_gwc.txt` | σ + channel width. Impervious ground. Water enters the conduit continuum layer (capacity 0.01 m, conduit crown = ground, no lateral conveyance) from the inlets of every cell (1 per cell) and surcharges when full. A land outfall ($`C_d A`$ = 0.05 m²) in the south end cell of column 10 | Rain 20 mm/h for 1 hour, total 20.331 mm | 4 h | 1, 2, 3, 4 |
| 4 | `param_snow.txt` | σ + channel width. Impervious ground and no groundwater. The initial snowpack of every cell melts at an air temperature of 10 ℃ with a degree-day factor of 20 mm/℃/day (gone after 2.4 h) | Initial snowpack 20 mm | 6 h | 1 (from the start) |
| 5 | `param_evap.txt` | σ + channel width. Green-Ampt without lateral flow, and a constant potential evapotranspiration PET of 48 mm/day (2 mm/h). The soil fills in the first hour and the rest of the rain ponds in the valley | Rain 50 mm/h for 2 hours, total 100.826 mm | 4 h | 4, 5, 6 |
| 6 | `param_evap_nowidth.txt` | Configuration 5 without the channel width | Same as configuration 5 | 4 h | 4, 5, 6 |

## Theory

**Cross-section shape σ.** The surface width of a σ cell is $`\sigma(h)`$ times the channel width (the grid spacing when
there is no channel width). The rectangular-equivalent depth $`v_h`$, the cross-section area divided by the width, is the
integral of $`\sigma`$, and the surface water volume of the cell is $`g_v\,w_{\mathrm{frac}}\,A\,v_h(h)`$
([channel models explained](../../../docs/en/users_guide/channel_models.md) §3). $`m = 0`$ is a rectangle and 0.5 a
parabola-like section; at $`h \ge D`$ the section becomes rectangular. The H map is the depth of the water level $`h`$.

```math
\sigma(h) = \min\!\left( \left(\frac{h}{D}\right)^{m},\ 1 \right),
\qquad
v_h(h) = \int_0^h \sigma\,dh' =
\begin{cases}
\dfrac{D}{m+1}\left(\dfrac{h}{D}\right)^{m+1} & (h < D)\\[8pt]
h - \dfrac{m}{m+1}\,D & (h \ge D)
\end{cases}
```

**Adding and removing by volume.** Modules outside the shallow-water flow add or remove the surface water of a σ cell
in $`v_h`$, not in depth. When subsurface storage $`\Delta h_g`$ (per cell plan area) or melted snow is added to the
surface, the rectangular-equivalent depth on the channel's plan area $`\Delta v = \Delta h_g/(g_v\,w_{\mathrm{frac}})`$ is
added and the depth is recomputed. Infiltration decides its amount as a drop of the water level $`\Delta h`$
(infiltration over the wetted width) and hands the volume actually removed to the subsurface.

```math
h' = v_h^{-1}\!\left( v_h(h) + \Delta v \right),
\qquad
\Delta h_g = g_v\,w_{\mathrm{frac}} \left( v_h(h) - v_h(h - \Delta h) \right)
```

Adding $`\Delta v`$ to the depth directly would increase the volume by only about $`\sigma(h)\,\Delta v`$ (almost all of
it vanishes in a dry channel with $`\sigma \approx 0`$); putting $`\Delta h\,w_{\mathrm{frac}}\,v_h/h`$ into the
subsurface on infiltration would hand only $`1/(m+1)`$ of the removed volume (when shallower than D); and the inflow to
the conduit would create water instead. The limit of the equalization with the conduit layer is an approximation
linearized at the current depth, assuming that the surface level moves $`1/\sigma(h)`$ times the volume (the volume
handed over is exact). These treatments are ENCflow's own.

**Conservation.** The domain is closed, so after the rain stops the total water $`S_{\mathrm{total}}`$ (Log.txt; the
volume of the surface water, the subsurface water and the snowpack divided by $`A_{\mathrm{dom}}`$) is constant and
finally equals the rain total $`P`$. Because the rain concentration is $`C_r`$ = 1 g/m³, the rain input of the ledger
$`M_{\mathrm{rain}}`$ [g] is the rain volume [m³]. In the snowmelt configuration 4, the sum of the snowpack and the
surface water is constant from the start.

```math
S_{\mathrm{total}}(t) = P = \frac{M_{\mathrm{rain}}}{C_r\,A_{\mathrm{dom}}}\quad (t \ge 1.5\ \mathrm{h}),
\qquad
S_{\mathrm{total}}(t) = \mathrm{SWE}_0\quad (\text{configuration 4, }t \ge 0)
```

**Rain tracer.** With the rain and the water leaving the conduit both at 1 mg/L, the surface concentration stays 1.
When infiltration or inlet inflow moves the substance in the same proportion as the water, the fraction is the ratio
$`\Delta v/(v_h(h) + \Delta v)`$ of the moved volume $`\Delta v`$ and the remaining volume $`v_h(h)`$. Taking the
fraction from the water level would shift the concentration of the infiltrating water by a factor $`1/(m+1)`$ and the
surface concentration would leave 1. As in test/gwwidth, the water-quality ledger (wq.csv) gives the input minus the
removal to the conduit equal to the substance present.

```math
M_{\mathrm{rain}} + M_{\mathrm{gwc,in}} - M_{\mathrm{gwc,out}}
= M_{\mathrm{surface}} + M_{\mathrm{gw}} + M_{\mathrm{pool}} + M_{\mathrm{dam}} + M_{\mathrm{rs}}
```

**Evapotranspiration.** Surface water evaporates over the area of its water surface: $`w = \min(h,\ PET\,\Delta t)`$ is
taken from the depth, and the demand passed on to the next stages (storage, groundwater) decreases by the volume
actually removed divided by $`g_v A`$
([rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §3). On a σ cell the banks
outside the current surface width, and the land part of a channel-width cell, evaporate from the storage and groundwater
shared by the cell (from the groundwater in this valley). This is a simplification of ENCflow's own. When every cell
has enough water, the demand is met in full.

```math
E_{\mathrm{rest}} = PET\,\Delta t - w_{\mathrm{frac}} \left( v_h(h) - v_h(h - w) \right),
\qquad
E(t) - E(t_0) = PET\,A_{\mathrm{dom}}\,(t - t_0)
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ | Surface water depth (on a σ cell, the depth of the water level; the H map) | m |
| $`D`$, $`m`$ | Transition depth (= cut depth 0.5 m), shape exponent (0.5) | m, — |
| $`\sigma`$ | Surface-width ratio | — |
| $`v_h`$ | Rectangular-equivalent depth (cross-section area ÷ width) | m |
| $`\Delta v`$ | Rectangular-equivalent depth of the water added or moved (per channel plan area) | m |
| $`A`$, $`A_{\mathrm{dom}}`$ | Cell area (100 m²), total area of the active cells (9600 m²) | m² |
| $`W`$, $`w_{\mathrm{frac}}`$ | Channel width (2 m), channel plan-area fraction (0.2, 0.1 in the end cells; 1 without the channel width) | m, — |
| $`g_v`$ | Building porosity (1 in this valley) | — |
| $`h_g`$ | Subsurface storage (depth per cell plan area) | m |
| $`S_{\mathrm{total}}`$ | Domain mean of the surface water, the subsurface water and the snowpack (column 5 of Log.txt) | m |
| $`P`$, $`\mathrm{SWE}_0`$ | Domain mean of the rain total, initial snow water equivalent (20 mm) | m |
| $`C_r`$ | Rain concentration (1 mg/L = 1 g/m³) | g/m³ |
| $`M`$ | Substance in the ledger (wq.csv: rain input `in_rain_g`, conduit to surface `in_gwc_g`, surface to conduit `to_gwc_g`, present `mass_*_g`) | g |
| $`PET`$ | Potential evapotranspiration (48 mm/day) | m/s |
| $`E`$ | Cumulative evapotranspiration volume (`ev_total_m3` of evap.csv) | m³ |

## Pass criteria

**Regression** (configuration 1). Compare `result/Log.txt` and `result/wq.csv` with `reference/` by Compare_ref.sh;
every number must match with ULP = 0 (identical to the last printed digit).

The criteria of `Check_gwsect.py` (relative deviations) are as follows.

**1. Conservation of the total water** (configurations 1, 2, 3 from $`t_0`$ = 1.5 h; configuration 4 from 0 h). Over the
Log.txt rows at or after $`t_0`$ (at least 3 rows), the deviation from the first row $`t_1`$.

```math
\max_{t \ge t_0} \frac{\bigl| S_{\mathrm{total}}(t) - S_{\mathrm{total}}(t_1) \bigr|}{S_{\mathrm{total}}(t_1)} \le 10^{-10}
```

**2. Final total = rain total** (configurations 1, 2, 3). $`P`$ is `in_rain_g` of the last wq.csv row divided by
$`A_{\mathrm{dom}}`$.

```math
\frac{\bigl| S_{\mathrm{total}}(t_{\mathrm{end}}) - P \bigr|}{P} \le 10^{-6}
```

**3. Concentration = 1 mg/L** (configurations 1, 2 and 3). On every cell deeper than 1 mm (at least one) of every map
(hourly and the last step; the map of maxima is left out). 1 mm is the default of the threshold depth `dd`; cells with a depth
of `dd` or less are not checked, because their concentration is written as 0.

```math
1 - 10^{-5} \le C \le 1 + 10^{-5}\ \mathrm{mg/L}
\qquad (h > 10^{-3}\ \mathrm{m})
```

**4. Ledger closure** (configurations 1, 2, 3, 5, 6). On every wq.csv row with a positive input.

```math
\max_{\mathrm{rows}} \frac{\bigl| M_{\mathrm{rain}} + M_{\mathrm{gwc,in}} - M_{\mathrm{gwc,out}} - \sum M_{\mathrm{mass}} \bigr|}{M_{\mathrm{rain}} + M_{\mathrm{gwc,in}}} \le 10^{-6}
```

**5. Evapotranspiration = PET × area × time** (configurations 5 and 6). Over the evap.csv records at or after
$`t_0`$ = 0.5 h (at least 3), the increase from $`t_0`$ is compared at every record.

```math
\max_{t > t_0} \frac{\bigl| E(t) - E(t_0) - PET\,A_{\mathrm{dom}}\,(t - t_0) \bigr|}{PET\,A_{\mathrm{dom}}\,(t - t_0)} \le 10^{-6}
```

**6. Total + evapotranspiration = rain total** (configurations 5 and 6). At the last row.

```math
\frac{\bigl| S_{\mathrm{total}}(t_{\mathrm{end}}) + E(t_{\mathrm{end}})/A_{\mathrm{dom}} - P \bigr|}{P} \le 10^{-6}
```

The tolerance $`10^{-6}`$ fits the output digits of wq.csv and evap.csv (8 significant digits). The $`10^{-5}`$ of
criterion 3 leaves room for the rounding of other builds where the default build gives a deviation of 0. The first 0.5 h is excluded because, at the beginning of the rain, the subsurface of the channel cells is
still empty and some steps cannot meet the demand.

## Results

![Results: total water, valley-floor water surface, evapotranspiration and criterion values](figs/result.webp)

**Figure 2** Results. (a) Total water $`S_{\mathrm{total}}`$ and the rain totals (dashed). The lines of σ + channel width
and σ only overlap. The total water of the snowmelt run stays at 20 mm from the start, and its surface water (dotted)
grows until 2.4 h. (b) Valley-floor water surface (row mean; cells deeper than 5 mm). The ground of column 10 is the
channel bed (−0.5 m), and the dotted line is the height h = D. (c) Cumulative evapotranspiration of configurations 5
and 6 and its split into surface water and groundwater. (d) Criterion values and tolerances (log axis; items with the
value 0 sit at the left edge).

| Criterion | Configuration 1 | Configuration 2 | Configuration 3 | Configuration 4 | Configuration 5 | Configuration 6 | Tolerance |
|---|---|---|---|---|---|---|---|
| Regression (Log.txt, wq.csv) | Identical | — | — | — | — | — | ULP = 0 |
| 1 Conservation of the total water | 7.87e-13 | 1.18e-12 | 0 | 1.50e-12 | — | — | 1e-10 |
| 2 Final total = rain total | 6.83e-9 | 6.83e-9 | 1.71e-8 | — | — | — | 1e-6 |
| 3 Deviation of the concentration from 1 mg/L | 0 (7 maps) | 0 (7 maps) | 0 (5 maps) | — | — | — | 1e-5 |
| 4 Ledger closure | 2.08e-8 | 2.05e-8 | 3.94e-8 | — | 1.13e-8 | 1.87e-8 | 1e-6 |
| 5 Evapotranspiration = PET × area × time | — | — | — | — | 6.25e-8 | 4.16e-16 | 1e-6 |
| 6 Total + evapotranspiration = rain total | — | — | — | — | 3.24e-9 | 3.44e-9 | 1e-6 |
| Final total water $`S_{\mathrm{total}}`$ (m) | 0.0508263889 | 0.0508263889 | 0.0203305556 | 0.0200000000 | 0.0928263948 | 0.0928263889 | |

- Every criterion passes. The deviations of criteria 2 and 6 (about 1e-8 relative) come from taking the rain total from
  the 8 significant digits of wq.csv. In configuration 4, only the 14th decimal of Log.txt moves from 0.02 m (at most
  $`3 \times 10^{-14}`$ m).
- At the judged times, the surface water volume, summed as $`v_h(h)`$ times A0000 ($`w_{\mathrm{frac}}`$) times the area
  in the channel column and the depth times the area elsewhere, equals the surface water of Log.txt (310.42, 373.02,
  115.00 and 192.00 m³ in configurations 1–4). The channel depth h = 1.111 m of configuration 1 is 0.945 m as a
  rectangular-equivalent depth.
- In configurations 1 and 4 the water overflowing the channel ponds in columns 9 and 11 on both banks; in configuration 2
  (σ over the full cell) and configuration 3 the water stays inside column 10 (Figure 2 (b)).
- The concentration does not move from 1 mg/L on any map (deviation 0). The substance of the rain reaches the surface
  before the infiltration, like the rain water, and the lateral groundwater flow carries the water that soaked in during
  the step together with its substance, so the substance moves in the same proportion as the water (developer.md
  §30.13). In configuration 3, the 80.19 m³ of water that entered the conduit (80.18 m³ staying in the conduit and
  0.014 m³ returned to the surface) carries the same 80.19 g of substance. The cells deeper than 1 mm are the 8 channel cells on every
  map in configuration 2; in configuration 3 the 80 cells during the rain (1 h) become the 8 channel cells from 3 h on.
- The water that returned from the conduit to the surface in configuration 3 (surcharge and the land outfall;
  `in_gwc_g` of wq.csv) is $`1.4 \times 10^{-2}`$ m³ in 4 h, 0.007 % of the rain (195 m³). Most of the 80.1 m³ that
  entered the conduit stays there, so the direction tested strongly is surface → conduit.
- The evapotranspiration of configuration 5 (σ + channel width) is $`5.7 \times 10^{-5}`$ m³ (relative
  $`1.8 \times 10^{-5}`$) short of PET × area × time in the first 10-minute record, and the shortfall does not grow
  afterwards. Criterion 5 excludes this first shortfall, and its value $`6.25 \times 10^{-8}`$
  ($`2 \times 10^{-7}`$ m³ against the 10-minute increase of 3.2 m³) comes from rounding to the 8 significant digits of
  evap.csv. Configuration 6 (σ only) matches from the first record.

## Limitations

- Only one cross-section shape is tested, $`m`$ = 0.5 and D = 0.5 m; triangle-like sections ($`m`$ = 1) and others are
  not exercised. The channel is only cut into the ground; cells where the levee crest sets D, or where a moving bed
  changes D, are not exercised.
- σ cells that hold water from the start are not exercised (the initial depth is treated as rectangular-equivalent, a
  known compromise; developer.md §26.2).
- The other modules that use the same adding and removing (pore water of landform change, soil buried by lava, the VZ
  exit, glacier meltwater, the saltwater layer, the change of porosity by building destruction) do not run in this
  valley.
- What is checked is the conservation of water and substance, not the rate of infiltration (set by the drop of the water
  level) or the accuracy of the approximate equalization limit of the conduit layer.
- The conversion on channel-width cells itself (a rectangular channel) is checked by
  [test/gwwidth](../../gwwidth/en/README.md).
- `Run_MPI.sh` runs only configuration 1 (regression and criteria 1–4). The MPI agreement of configurations 2–6 is not
  checked automatically (compare the Log.txt of an MPI run directly with the serial result).

## How to run

```bash
make
./Run.sh          # 6 configurations. About 20 seconds or less on 1 thread
./Run_MPI.sh 2    # configuration 1 on 2 ranks (ULP = 0 against the serial reference; criteria 1–4)
python3 Fig.py    # figures (figs/). python3 Fig.py en draws the English figures (en/figs/)
```

`Run.sh` runs configuration 1 and compares it with the reference (regression), then runs configurations 2–6 and judges
criteria 1–6 with `Check_gwsect.py`. It stops at the first failure.
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.

| File | Contents |
|---|---|
| `Run.sh` | Regression of configuration 1 (FILES = Log.txt, wq.csv, ULP = 0) and criteria 1–4; runs and judges configurations 2–6 |
| `Run_MPI.sh` | Runs configuration 1 with MPI and compares it with the serial reference (ULP = 0). Criteria 1–4 |
| `Check_gwsect.py` | Criteria (`conserve`, `rain`, `conc`, `ledger`, `evap`, `evbal`) |
| `Fig.py` | Figures 1 and 2 (reads the result files and computes the criterion values with the same formulas as `Check_gwsect.py`) |
| `param.txt`, `param_nowidth.txt`, `param_gwc.txt`, `param_snow.txt`, `param_evap.txt`, `param_evap_nowidth.txt` | Configurations 1–6 |
| `data_gwsect/` | Ground elevation `z.txt`, channel mask `rw.txt`, channel width `width.txt`, land outfall `outfall.txt` |
| `reference/` | Log.txt and wq.csv of configuration 1 (the regression reference) |

## Related documents

- [Channel chapter: cross-section shape (sigma law)](../../../docs/en/users_guide/channel.md#cross-section-shape-sigma-law),
  [channel models explained](../../../docs/en/users_guide/channel_models.md) §3
- [Channel chapter: subgrid channel width](../../../docs/en/users_guide/channel.md#subgrid-channel-width),
  [groundwater chapter](../../../docs/en/users_guide/gwflow.md)
- [Rainfall and meteorology chapter](../../../docs/en/users_guide/forcing.md) (snowpack and snowmelt,
  evapotranspiration), [rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §3
  (the evapotranspiration stages)
- [Water quality chapter](../../../docs/en/users_guide/wq.md) (the wq.csv ledger)
- developer.md §26 (formulation of the cross-section shape σ), developer.md §26.2 (transfers between σ cells and the
  modules outside the shallow-water flow), developer.md §27.1 (evapotranspiration on channel-width and cross-section
  shape cells)
- [test/gwwidth](../../gwwidth/en/README.md) (cells with a rectangular subgrid channel width)
