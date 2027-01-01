# test/gwwidth — Water handed between the subsurface and the surface on cells with a subgrid channel width

> English mirror of test/gwwidth/README.md. The Japanese file is the master copy.

[日本語](../README.md)

On a cell with a [subgrid channel width](../../../docs/en/users_guide/channel.md#subgrid-channel-width) (`fn_width`),
the surface water depth sits on the channel's plan area inside the cell (the plan-area fraction $`w_{\mathrm{frac}}`$),
while the subsurface storage sits on the whole cell. This conservation test checks that the transfers between the two
(seepage, infiltration, inflow to and surcharge from the conduit layer, evapotranspiration) keep the water volume, using
the total water of a closed valley, the rain total, a control without the channel width, the concentration of a tracer
carried by the rain, and the evapotranspiration total. It also checks that the water of a
[pond](../../../docs/en/users_guide/geoinfo.md#ponds) (`fn_rscap`) placed on a channel-width cell sits on the channel's
plan area. The conversion rules are in the
[groundwater chapter](../../../docs/en/users_guide/gwflow.md) and developer.md §26.1, §26.4, §27.1 and §218.

After the rain none of the 14 digits of the total water in Log.txt moves in 3 configurations, the final total
matches the rain total to a relative $`2 \times 10^{-8}`$, and it matches the control without the width to a relative
$`2 \times 10^{-13}`$. The concentration of the tracer carried by the rain stays at 1 mg/L on every cell deeper than 1 mm
at every time (seepage, no width, conduit layer), and the evapotranspiration matches PET × area × time to a relative
$`4 \times 10^{-16}`$. Adding ponds changes neither the total water nor the evapotranspiration (the totals differ by a
relative $`1 \times 10^{-13}`$). Log.txt and wq.csv of param.txt must match the reference bit for bit; `Check_gwwidth.py`
decides the rest.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and volume conversion of the closed valley](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A closed valley of 12 × 8 cells; the shade shows the ground elevation. Column 10 is a
channel 2 m wide, and the light-blue strip is drawn to the width's scale. The channel ends at the centres of the north
and south end cells, so the channel length $`L_{ch}`$ inside an end cell is 5 m. The square is the land outfall of
param_gwc.txt, and the circles are the ponds of param_pond.txt. (b) Cross-section (columns 6–12). The rain soaks into the 0.5 m soil, the lateral groundwater flow
gathers it toward the valley, and it seeps out of the filled column 10 into the channel. The hatched part of column 10 is
the land part that is not in the model: surface water exists only inside the 2 m channel. (c) Volume conversion on a
channel-width cell. The subsurface storage change $`\Delta h_g`$ is over the cell area and the surface depth change
$`\Delta h`$ over the channel area, so the same volume gives $`\Delta h = \Delta h_g / w_{\mathrm{frac}}`$ (the two boxes
have the same area).

| Item | Value |
|---|---|
| Domain | 12 × 8 cells (Δx = Δy = 10 m, total area of the valid cells $`A_{\mathrm{dom}}`$ = 9600 m²). Closed walls on all four sides (no outflow) |
| Topography | A V-shaped valley running east–west (`data_gwwidth/z.txt`). The ground falls at 5 % from 4.5 m at the west end to 0 m in column 10; columns 11 and 12 to the east are at 0.5 and 1.0 m. Uniform north–south |
| Channel | Column 10 is the channel mask (`rw.txt`), width W = 2 m (`width.txt`). $`w_{\mathrm{frac}}`$ is 0.2 on the 6 middle cells and 0.1 on the north and south end cells (channel length 5 m) |
| Soil | 0.5 m thick, specific yield 0.1 (subsurface capacity 0.05 m) |
| Infiltration | Green-Ampt, infiltration capacity 200 mm/h (all rain infiltrates until the soil is full) |
| Groundwater | Lateral hydraulic conductivity 36000 mm/h (1e-2 m/s; it gathers in the valley within hours) |
| Ponds | Configuration 5 only. Storage limit depth 1.5 m (`rscap.txt`) on 5 cells of column 10 (rows 1 and 3–6). A middle cell holds 30 m³ and the end cell 15 m³, 135 m³ in total |
| Roughness | n = 0.05 |
| Water quality | Rain concentration 1 mg/L (in param_gwc.txt the water coming out of the conduit is also 1 mg/L) |
| Time | dt = 0.5 s |
| Output | Log.txt every 30 min (the S columns with all significant digits, `f_disp_debug = 1`), wq.csv and evap.csv every 10 min, depth and concentration maps (bil, float32) every hour |

There are 5 configurations. The rain intensity is given by the `prval` series (constant until 60 min, 0 at 61 min), and
the totals are the values of the wq.csv ledger.

| Configuration | Parameter file | Difference | Rain | Time | Criteria |
|---|---|---|---|---|---|
| 1 | `param.txt` | Channel width 2 m, Green-Ampt + lateral flow (seepage on the valley floor) | 50 mm/h, total 50.826 mm | 6 h | regression, 1, 2, 4, 5 |
| 2 | `param_nowidth.txt` | Configuration 1 without the channel width only (column 10 is a full-cell channel; conversion factor 1) | same as configuration 1 | 6 h | 1, 3 |
| 3 | `param_gwc.txt` | Impervious surface. Water flows through the inlets of all cells (1 per cell) into the conduit continuum layer (capacity 0.01 m, crown = ground surface, no lateral conveyance) and surcharges when full. A land outfall ($`C_d A`$ = 0.05 m²) on the south end cell of column 10 | 20 mm/h, total 20.331 mm | 4 h | 1, 2, 4, 5 |
| 4 | `param_evap.txt` | Configuration 1 without the lateral flow, with a constant potential evapotranspiration PET of 48 mm/day (2 mm/h). The soil fills within the first hour and the remaining rain ponds in the valley | 50 mm/h for 2 hours, total 100.826 mm | 4 h | 5, 6, 7 |
| 5 | `param_pond.txt` | Configuration 4 with ponds in the channel | same as configuration 4 | 4 h | 3, 5, 6, 7 |

## Theory

**Plan-area fraction.** The plan-area fraction of a channel-width cell follows from the width $`W`$ and the channel
length inside the cell $`L_{ch}`$ (the sum of half the distances to the neighbouring channel cells; developer.md §18).
On a middle cell of a straight channel $`L_{ch} = \Delta`$ and $`w_{\mathrm{frac}} = W/\Delta`$; on an end cell, with a
channel neighbour on one side only, $`L_{ch} = \Delta/2`$.

```math
w_{\mathrm{frac}} = \min\!\left(\frac{W\,L_{ch}}{A},\ 1\right),
\qquad
L_{ch} = \sum_{k \in \mathrm{channel}} \frac{d_k}{2}
```

**Volume conversion.** On a channel-width cell the surface depth $`h`$ sits on the channel area
$`g_v\,w_{\mathrm{frac}}\,A`$, and the subsurface storage (layer 1's $`h_g`$, the conduit layer's $`h_{gc}`$) on the cell
area $`A`$. Handing a volume $`\Delta V`$ between them gives

```math
\Delta V = g_v\,w_{\mathrm{frac}}\,A\,\Delta h = A\,\Delta h_g
```

so subsurface → surface (seepage, surcharge, land outfall) is $`\Delta h = \Delta h_g/(g_v\,w_{\mathrm{frac}})`$ and
surface → subsurface (infiltration, inlet inflow) is $`\Delta h_g = g_v\,w_{\mathrm{frac}}\,\Delta h`$. This valley has no
building porosity, $`g_v = 1`$, so seeping water raises the channel depth by 5 times its thickness on the middle cells
and 10 times on the end cells. Without the conversion the seeping water would shrink to $`w_{\mathrm{frac}}`$ of its
volume and the rest (80 % on the middle cells) would be lost; inflow to the conduit would instead put
$`1/w_{\mathrm{frac}}`$ times the volume taken from the surface into the conduit, creating water. The formula is volume
conservation itself and relies on no literature. The design of a channel-width cell without a land part outside the
channel is ENCflow's own ([channel models explained](../../../docs/en/users_guide/channel_models.md) §2).

**Conservation.** The domain is closed, so after the rain stops the total water $`S_{\mathrm{total}}`$ (Log.txt; the
volume of surface and subsurface water divided by $`A_{\mathrm{dom}}`$) is constant and finally equals the rain total
$`P`$. The rain concentration is $`C_r`$ = 1 mg/L = 1 g/m³, so the rain input of the ledger $`M_{\mathrm{rain}}`$ [g]
(`in_rain_g` in wq.csv) is the rain volume [m³].

```math
S_{\mathrm{total}}(t) = P = \frac{M_{\mathrm{rain}}}{C_r\,A_{\mathrm{dom}}}
\qquad (t \ge 1.5\ \mathrm{h})
```

Configuration 2 without the channel width receives the same rain, so its final total equals that of configuration 1
(the split between surface and subsurface changes with the channel's shape and is not compared).

**Rain tracer.** With the rain and the water coming out of the conduit at 1 mg/L, water and solute move in the same
proportion along every path (infiltration, subsurface flow, seepage, conduit), so the surface concentration stays 1. The
solute transfers are converted with the ratio of the cell area to the channel area, so if only the water conversion were
missing, the seeping water would look $`1/w_{\mathrm{frac}}`$ times as concentrated (5 times on the middle cells). The
water-quality ledger (wq.csv) closes as inputs minus removal to the conduit equal the mass present.

```math
M_{\mathrm{rain}} + M_{\mathrm{gwc,in}} - M_{\mathrm{gwc,out}}
= M_{\mathrm{surface}} + M_{\mathrm{gw}} + M_{\mathrm{pool}} + M_{\mathrm{dam}} + M_{\mathrm{rs}}
```

**Evapotranspiration.** Each step the demand $`PET\,\Delta t`$ is taken from surface water → storage → groundwater in this
order. Surface water evaporates over its water-surface area (subtract $`w = \min(h,\ PET\,\Delta t)`$ from the depth), and
the demand passed to the next stage is reduced by the volume actually removed $`\Delta V_h`$ divided by $`g_v A`$
([rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §3). On a channel-width cell
$`\Delta V_h/(g_v A) = w\,w_{\mathrm{frac}}`$, and the land part outside the channel (80 % on the middle cells, 90 % on the
end cells) evaporates from groundwater. Taking the land part's evapotranspiration from the groundwater shared by the cell
is ENCflow's own simplification. If every cell has enough water, the demand is fully met and

```math
E(t) - E(t_0) = PET\,A_{\mathrm{dom}}\,(t - t_0),
\qquad
E_{\mathrm{rest}} = PET\,\Delta t - \frac{\Delta V_h}{g_v A}
```

Evaporation leaves the solute behind, so the water balance is $`S_{\mathrm{total}} + E/A_{\mathrm{dom}} = P`$ and the ledger
closes as above.

**Ponds.** A pond takes in the surface water that reaches it, up to the storage limit depth, and keeps it apart from the
surface. On a channel-width cell the storage depth $`h_{rs}`$ is also a quantity over the channel area, so the stored
volume is $`g_v\,w_{\mathrm{frac}}\,A\,h_{rs}`$. A pond only moves water, so the total water does not change and equals that
of configuration 4 without ponds. Evapotranspiration is taken from surface water → pond → groundwater in this order, and
the pond stage also reduces the demand by the volume it removed before passing it to the groundwater. On a channel-width
cell with enough water in all three stages, the stages carry the shares

```math
w_{\mathrm{frac}} + w_{\mathrm{frac}}\,(1 - w_{\mathrm{frac}}) + (1 - w_{\mathrm{frac}})^2 = 1
```

(surface water, pond and groundwater, in this order). The split changes but the sum is 1, so the evapotranspiration total
stays $`PET\,A_{\mathrm{dom}}\,t`$. Counting $`h_{rs}`$ without the share of the width gives too much total water, and if the
pond stage used up the demand, the groundwater's part would not evaporate.

| Symbol | Meaning | Unit |
|---|---|---|
| $`A`$, $`A_{\mathrm{dom}}`$ | Cell area (100 m²), total area of the valid cells (9600 m²) | m² |
| $`W`$, $`\Delta`$ | Channel width (2 m), grid spacing (10 m) | m |
| $`L_{ch}`$, $`d_k`$ | Channel length inside the cell, distance to the neighbouring channel cell $`k`$ (Δ orthogonal, √2 Δ diagonal) | m |
| $`w_{\mathrm{frac}}`$ | Plan-area fraction of the channel (0.2, 0.1 on the end cells; 1 without a width) | — |
| $`g_v`$ | Building porosity (1 in this valley) | — |
| $`h`$ | Surface water depth (on a channel-width cell, the depth inside the channel) | m |
| $`h_g`$, $`h_{gc}`$ | Layer-1 subsurface storage, conduit-layer storage (depth per cell area) | m |
| $`h_{rs}`$ | Pond storage depth (per channel area on a channel-width cell) | m |
| $`S_{\mathrm{total}}`$ | Domain mean of surface and subsurface water (column 5 of Log.txt) | m |
| $`P`$ | Domain mean of the rain total | m |
| $`C_r`$ | Rain concentration (1 mg/L = 1 g/m³) | g/m³ |
| $`M`$ | Ledger masses (wq.csv: `in_rain_g`, `in_gwc_g`, `to_gwc_g`, `mass_*_g`) | g |
| $`PET`$ | Potential evapotranspiration (48 mm/day) | m/s |
| $`E`$ | Cumulative evapotranspiration volume (`ev_total_m3` in evap.csv) | m³ |

## Pass criteria

**Regression** (configuration 1). `result/Log.txt` and `result/wq.csv` are compared with `reference/` by
Compare_ref.sh, and every number must match with ULP = 0 (identical to the last printed digit).

`Check_gwwidth.py` judges the following (relative deviations).

**1. Conservation after the rain** (configurations 1, 2, 3). Over the Log.txt rows at or after 1.5 h (at least 3 rows),
the deviation from the first such row $`t_1`$.

```math
\max_{t \ge 1.5\ \mathrm{h}} \frac{\bigl| S_{\mathrm{total}}(t) - S_{\mathrm{total}}(t_1) \bigr|}{S_{\mathrm{total}}(t_1)} \le 10^{-10}
```

**2. Final total = rain total** (configurations 1, 3). $`P`$ is `in_rain_g` of the last wq.csv row divided by
$`A_{\mathrm{dom}}`$.

```math
\frac{\bigl| S_{\mathrm{total}}(t_{\mathrm{end}}) - P \bigr|}{P} \le 10^{-6}
```

**3. Match with the control** (configuration 1 with the channel width against configuration 2 without it; configuration 5
with ponds against configuration 4 without them). The total of the last Log.txt row is compared with that of the control
(configuration 2 or 4), $`S_{\mathrm{total}}^{(c)}`$.

```math
\frac{\bigl| S_{\mathrm{total}}(t_{\mathrm{end}}) - S_{\mathrm{total}}^{(c)}(t_{\mathrm{end}}) \bigr|}{S_{\mathrm{total}}^{(c)}(t_{\mathrm{end}})} \le 10^{-10}
```

**4. Concentration = 1 mg/L** (configurations 1, 2 and 3). On every cell deeper than 1 mm (at least one) of every map
(hourly and the last step; the map of maxima is left out). 1 mm is the default of the threshold depth `dd`; cells with a depth
of `dd` or less are not checked, because their concentration is written as 0.

```math
1 - 10^{-5} \le C \le 1 + 10^{-5}\ \mathrm{mg/L}
\qquad (h > 10^{-3}\ \mathrm{m})
```

**5. Ledger closure** (configurations 1, 3, 4, 5). On every wq.csv row with a positive input.

```math
\max_{\mathrm{rows}} \frac{\bigl| M_{\mathrm{rain}} + M_{\mathrm{gwc,in}} - M_{\mathrm{gwc,out}} - \sum M_{\mathrm{mass}} \bigr|}{M_{\mathrm{rain}} + M_{\mathrm{gwc,in}}} \le 10^{-6}
```

**6. Evapotranspiration = PET × area × time** (configurations 4 and 5). Over the evap.csv records at or after $`t_0`$ = 0.5 h
(at least 3), the increment from $`t_0`$ is compared at each record.

```math
\max_{t > t_0} \frac{\bigl| E(t) - E(t_0) - PET\,A_{\mathrm{dom}}\,(t - t_0) \bigr|}{PET\,A_{\mathrm{dom}}\,(t - t_0)} \le 10^{-6}
```

**7. Total + evapotranspiration = rain total** (configurations 4 and 5). At the last row.

```math
\frac{\bigl| S_{\mathrm{total}}(t_{\mathrm{end}}) + E(t_{\mathrm{end}})/A_{\mathrm{dom}} - P \bigr|}{P} \le 10^{-6}
```

The tolerance $`10^{-6}`$ matches the output precision of wq.csv and evap.csv (8 significant digits). The $`10^{-5}`$
of criterion 4 leaves room for the rounding of other builds where the default build gives a deviation of 0. The first 0.5 h is excluded because at the start
of the rain the subsurface of the channel cells may still be empty and unable to meet the demand for some steps.

## Results

![Results: total water, valley-floor water surface, evapotranspiration and judged values](figs/result.webp)

**Figure 2** Results. (a) Total water $`S_{\mathrm{total}}`$ and the rain totals (dashed). The lines with and without the
width overlap. Configuration 4 decreases by the evapotranspiration, and total + evapotranspiration (pink dashed) stays at
the rain total. Configuration 5 with ponds (green circles) overlaps configuration 4. (b) Water surface on the valley floor
(row mean; cells deeper than 5 mm). With the width, the depth in column 10 is the depth inside the 2 m channel, and the
water that does not fit fills columns 9 and 11 on both banks. (c) Cumulative evapotranspiration of configuration 4 and its
split between surface water and groundwater (at the lower right, the split of configuration 5 at 4 h). (d) Judged values
and tolerances (log axis; items with a value of 0 sit at the left edge).

| Criterion | Configuration 1 | Configuration 2 | Configuration 3 | Configuration 4 | Configuration 5 | Tolerance |
|---|---|---|---|---|---|---|
| Regression (Log.txt, wq.csv) | identical | — | — | — | — | ULP = 0 |
| 1 Conservation after the rain | 0 | 0 | 0 | — | — | 1e-10 |
| 2 Final total = rain total | 6.83e-9 | — | 1.71e-8 | — | — | 1e-6 |
| 3 Match with the control | 1.97e-13 | (control of configuration 1) | — | (control of configuration 5) | 1.08e-13 | 1e-10 |
| 4 Deviation of the concentration from 1 mg/L | 0 (7 maps) | 0 (7 maps) | 0 (5 maps) | — | — | 1e-5 |
| 5 Ledger closure | 2.05e-8 | — | 3.28e-8 | 1.03e-8 | 1.56e-8 | 1e-6 |
| 6 Evapotranspiration = PET × area × time | — | — | — | 4.16e-16 (21 records) | 4.16e-16 (21 records) | 1e-6 |
| 7 Total + evapotranspiration = rain total | — | — | — | 3.44e-9 | 3.44e-9 | 1e-6 |
| Final total $`S_{\mathrm{total}}`$ (m) | 0.0508263889 | 0.0508263889 | 0.0203305556 | 0.0928263889 | 0.0928263889 | |
| Rain total $`P`$ (m) | 0.0508263885 | 0.0508263885 | 0.0203305552 | 0.1008263885 | 0.1008263885 | |

- All criteria pass. The deviations of criteria 2 and 7 (relative 1e-8 or so) come from taking the rain total from the
  8 significant digits of wq.csv. After the rain none of the 14 digits of the total water in Log.txt moves in any
  configuration.
- The surface water volume at 6 h, summed from the depth map times $`w_{\mathrm{frac}} A`$, is 306.62 m³ and matches the
  surface water in Log.txt (31.9 mm × 9600 m²). Configurations 1 and 2 have the same total but a different split between
  surface and subsurface (31.9 mm surface and 18.9 mm subsurface against 34.6 mm surface and 16.2 mm subsurface). The
  seepage still continues at 6 h and the valley-floor water surface is still rising. Neither the split nor the seepage
  rate is judged.
- The concentration does not move from 1 mg/L on any map (deviation 0). The substance of the rain reaches the surface
  before the infiltration, like the rain water, and the lateral groundwater flow carries the water that soaked in during
  the step together with its substance, so the substance moves in the same proportion as the water (developer.md
  §30.13). If this order breaks, the surface concentration comes out high during the rain and the seeping water low (the
  deviation is proportional to the time step).
- In configuration 3 the water returned from the conduit to the surface (surcharge and land outfall; `in_gwc_g` in
  wq.csv) is $`8.5 \times 10^{-3}`$ m³ by 4 h, 0.004 % of the rain (195 m³). Most of the 80.1 m³ that entered the conduit
  stays there, so this configuration mainly checks the conversion in the surface → conduit direction. The conversion of
  the return direction is checked only weakly, in proportion to the small returned volume.
- The evapotranspiration of configuration 4 matches PET × area × time from the first record (10 min), with no shortfall
  even in the first 30 minutes that criterion 6 excludes. The amount taken from surface water equals PET times the
  water-surface area of the wet cells: in the first hour of rain only the channel water surface
  (Σ $`w_{\mathrm{frac}} A`$ = 140 m²); from 1.2 to 2.2 h, while water ponds on the slopes, everything except the land
  part of the channel cells (660 m²); after 2.7 h, when the rain has stopped and the slope water has drained to the valley,
  columns 9 and 11 plus the channel (1740 m²). The rest is taken from groundwater (Figure 2 (c)).
- The ponds of configuration 5 fill up before 2 h, and the storage at 4 h is 135.0 m³ in the 5 cells, equal to the
  capacity. The surface water in Log.txt equals the sum of the volumes counted from the storage (pond) and depth maps
  (434.2 m³). The evaporation from the ponds is 0.584 m³ over 4 h, equal to 4 hours of PET over the theoretical share
  Σ $`w_{\mathrm{frac}}(1 - w_{\mathrm{frac}})\,A`$ = 73 m², and the amount taken from groundwater decreases by that much. The
  total water and the evapotranspiration total are the same as in configuration 4.
- The shares of the three stages are a simplification that does not see that the storage lies below the water surface.
  Even when channel water covers a full pond, part of the demand of the land part outside the channel is taken from the
  pond. The total does not change, but the split between pond and groundwater differs from reality by this treatment
  ([rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §3).

## Limitations

- Only the rectangular subgrid channel is checked. Transfers on cells with a cross-section shape (sigma law) are checked
  in [test/gwsect](../../gwsect/en/README.md), and the conversion with building porosity $`g_v`$ (developer.md §26.4) in
  gw and dbgw of [test/gvsed](../../gvsed/en/README.md).
- The conversions of layer 2 (weathered bedrock), the two-layer fresh–salt water and the pore water released from the
  soil by morphological change (the paths listed in developer.md §26.1) are not exercised by this valley.
- What is checked is the conservation of water and solute, not the accuracy of the seepage rate or the valley-floor
  level. A channel-width cell has no land part, so the rain on the whole cell enters the channel and the land part
  neither floods nor ponds ([channel chapter](../../../docs/en/users_guide/channel.md#subgrid-channel-width)).
- There is only one straight channel; $`L_{ch}`$ of diagonal or bending channels is not exercised.
- The evapotranspiration uses a constant PET and no soil-dryness reduction (`evap_hglim`).
- The ponds are checked only with enough water (every stage can meet its demand). The storage of dams and lakes evaporates
  in the same stage, but it cannot be placed on channel-width cells.
- `Run_MPI.sh` runs only configuration 1 (regression and criteria 1, 2, 4, 5). The MPI agreement of configurations 2–5
  is not checked automatically (compare the Log.txt of an MPI run directly with the serial result).

## How to run

```bash
make
./Run.sh          # 5 configurations; about 30 s on 1 thread
./Run_MPI.sh 2    # configuration 1 on 2 ranks (ULP = 0 against the serial reference; criteria 1, 2, 4, 5)
python3 Fig.py    # figures (figs/); python3 Fig.py en for the English figures (en/figs/)
```

`Run.sh` runs configuration 1 and compares it with the reference (regression), then runs configurations 2–5 and judges
criteria 1–7 with `Check_gwwidth.py`. It stops at the first failure.
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.

| File | Content |
|---|---|
| `Run.sh` | Regression of configuration 1 (FILES = Log.txt, wq.csv; ULP = 0) and criteria 1, 2, 4, 5; runs and judges configurations 2–5 |
| `Run_MPI.sh` | Runs configuration 1 with MPI and compares it with the serial reference (ULP = 0). Criteria 1, 2, 4, 5 |
| `Check_gwwidth.py` | The criteria (`conserve`, `rain`, `match`, `conc`, `ledger`, `evap`, `evbal`) |
| `Fig.py` | Figures 1 and 2 (reads the result files and computes the judged values with the same formulas as `Check_gwwidth.py`) |
| `param.txt`, `param_nowidth.txt`, `param_gwc.txt`, `param_evap.txt`, `param_pond.txt` | Configurations 1–5 |
| `data_gwwidth/` | Ground elevation `z.txt`, channel mask `rw.txt`, channel width `width.txt`, land outfall `outfall.txt`, storage limit depth of the ponds `rscap.txt` |
| `reference/` | Log.txt and wq.csv of configuration 1 (the regression baseline) |

## Related documents

- [Channel chapter: subgrid channel width](../../../docs/en/users_guide/channel.md#subgrid-channel-width) (exchange with
  the subsurface), [channel models explained](../../../docs/en/users_guide/channel_models.md) §2
- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md) (combined use with building porosity and the transfer
  conversion)
- [Topography and grid chapter: ponds](../../../docs/en/users_guide/geoinfo.md#ponds) (the capacity on a cell with a
  channel width)
- [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §3 (the evapotranspiration
  stages and channel-width cells)
- [Water quality chapter](../../../docs/en/users_guide/wq.md) (the wq.csv ledger)
- developer.md §18 (plan-area fraction of the subgrid channel width), developer.md §26.1 (volume conversion of transfers
  from subsurface storage to surface water), developer.md §26.4 (building porosity), developer.md §27.1
  (evapotranspiration on channel-width and cross-section cells), developer.md §218 (ponds on channel-width cells)
- [test/gwsect](../../gwsect/en/README.md) (cells with a sigma cross-section), [test/gvsed](../../gvsed/en/README.md)
  (cells with building porosity)
