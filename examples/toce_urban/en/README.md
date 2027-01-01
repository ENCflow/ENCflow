# toce_urban — A flume experiment of a flood flowing through an idealised city (Testa et al. 2007) computed and compared with the depth gauges (dependence on grid spacing and grid orientation, coarse grids with the buildings as porosity)

> English mirror of examples/toce_urban/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This example computes the experiment of Testa et al. (2007; EU project IMPACT), in which concrete blocks 15 cm on a
side were placed in an aligned or a staggered layout in a 1:100 model of the Toce River valley (CESI, Milan), and a
pump suddenly filled a feeding tank at the upstream end to flood the "city". The results are compared with the
measurements of 10 depth gauges. A strong hydraulic jump forms in front of the buildings and the flow inside the city
is a mix of oblique waves and reflections, so the experiment is often used to validate models of urban flooding
(Simons et al. 2014, Costabile et al. 2017, Xia et al. 2017, Mustafa and Szydłowski 2021 and others).
The example uses the published original data (topography, building positions, pump discharge and gauge records) as
they are, computes **the 12 experiments** (2 topographies × 2 building layouts × 3 inflows), and, for the two
experiments with the original topography and the Low inflow that the literature computes, checks how much the
results change with **the grid spacing** (10, 5, 2.5 and 1.25 cm) and **the grid orientation** (0°, 22.5°, 45° and −8°
to the rows of buildings). It also checks the effect of **the diffusion term** of the momentum equations, and how well
the results match when the buildings are not resolved on coarse grids (10, 17.5 and 35 cm) but represented by **the
building porosity and size**.

**Summary of the results** (base: 2.5 cm grid with the sides of the buildings along the grid):

- **The depths in the city match about as well as the published shallow-water computations.** Over the 12
  experiments, the mean RMSE of the eight gauges in the city (P3 to P10) is 0.74 to 1.32 cm (about 20 % of the depth).
  For the three experiments computed in the literature it is 0.88, 1.05 and 1.32 cm, in the same band as the published
  shallow-water computations (0.72 to 1.5 cm) and smaller than the diffusive-wave computations (1.20 to 2.9 cm). The
  gauges that are hard to match (P5 at a crossing in the aligned layout, P6 and P8 around building 13 in the staggered
  layout) are the same as in the published computations.
- **Grid spacing**: with at least 3 cells per side of a building (5 cm grid), the error against the measurements does not
  depend on the grid. With 1 to 2 cells (10 cm), the error of the staggered layout grows by 30 % and the jump in front
  of the first buildings comes out too low. The computations on 2.5 cm and 1.25 cm still differ by 0.25 to 0.30 cm in the
  gauge series (about 5 % of the depth).
- **Grid orientation**: rotating the rows of buildings by 22.5°, 45° or −8° to the grid does not change the error
  against the measurements. The computations differ from each other by 0.18 to 0.31 cm, about the same as the change
  from a 5 cm to a 2.5 cm grid. With the eight neighbours of the ENC grid, the dependence on the orientation is about
  40 % of that with four neighbours (no diagonal edges).
- **What does not match**: P2, just downstream of the inlet, is 1.2 to 1.8 times deeper than measured with every way of
  giving the inflow (the published computations match it; the reason is not known). The front reaches the city 0.2 to
  1.1 s early (the published computations are also early). Delaying the inflow by an assumed storage of the feeding
  tank (area 1 to 2 m²) removes the difference of the arrival and reduces the RMSE in the city by 20 to 30 %.
- **Diffusion term**: the eddy viscosity of the recommended zero-equation model is an order of magnitude smaller than
  the numerical diffusion of the advection term in this experiment, and the results hardly change (0.02 cm in the gauge
  series). A constant eddy viscosity several times the numerical diffusion (0.01 m²/s) changes them by 0.4 to 0.75 cm,
  but the match improves in the staggered layout and worsens in the aligned layout, so it does not improve
  systematically.
- **Coarse grids with the buildings as porosity**: on a 35 cm grid, the spacing of the rows of buildings (1/180 of the
  cells of the 2.5 cm grid), representing the buildings by the building porosity and size with the default drag
  coefficients gives maximum depths in the city 16 to 30 % too low. With four times the default drag (C_D = 2 and a
  blockage correction k = 2), the error against the measurements is 0.94 cm (aligned) and 0.98 cm (staggered), about the
  same as the computations that resolve the buildings (0.88 and 1.05 cm). The jump in front of the first buildings
  stays low, however, and the difference between the aligned and staggered layouts is not represented. When a building
  is about the size of a cell (17.5 cm), porosity matches better than holes in the aligned layout, and in the staggered
  layout with twice the drag.


**Contents**

- [The experiment and the data](#the-experiment-and-the-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Grid spacing](#grid-spacing)
- [Grid orientation](#grid-orientation)
- [Diffusion term](#diffusion-term)
- [Coarse grids with the buildings as porosity](#coarse-grids-with-the-buildings-as-porosity)
- [What this model cannot represent, and limits of accuracy](#what-this-model-cannot-represent-and-limits-of-accuracy)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)
- [Source of the data and terms of use](#source-of-the-data-and-terms-of-use)

![Layout of the experiment and inflow hydrographs](figs/setup.png)

## The experiment and the data

- **The model**: the upstream 5 m of a 1:100 concrete model (50 m long) of the Toce River valley. The buildings are
  concrete cubes 15 cm on a side, spaced 0.35 m apart (streets 0.20 m wide), and the rows are tilted by −8.0° to
  the X axis of the original data. There are four combinations of topography and layout (figure above).

  | Configuration | Topography | Buildings |
  |---|---|---|
  | Original, aligned (OA) | the original valley (with a meandering river bed) | 4 rows × 5 = 20 buildings |
  | Original, staggered (OS) | same | the lines of buildings 6 to 10 and 16 to 20 shifted across the valley by half a spacing (0.175 m), buildings 10 and 20 removed: 18 buildings |
  | Modified, aligned (MA) | two masonry side walls (0.3 m high) placed in the valley and the river bed filled | aligned without 1, 6, 11 and 16: 16 buildings |
  | Modified, staggered (MS) | same | staggered without 1, 6, 11 and 16: 14 buildings |

- **Inflow**: a pump fills the feeding tank at the upstream end, and the water overflowing the tank runs into the
  valley. Each configuration has three inflow intensities (Low, Medium, High; peaks of 96 to 184 L/s on the original
  topography and 53 to 111 L/s on the modified one), High being the strongest that does not overtop the front
  buildings. The pump discharge was recorded ((c) and (d) in the figure above). The paper states that the pump
  discharge can be taken as the inflow to the valley (except at the very beginning, when the tank level rises by a
  few centimetres).
- **Measurements**: 10 electrical conductivity gauges (P1 to P10, positions in Table 2 of the paper) recorded the
  depth every 0.2 s from 0 to 60 s. P1 is inside the feeding tank, P2 at the entrance of the valley, P3 and P4 in
  front of the first row of buildings, P5 to P9 among the buildings (P6 to P9 around building 13), and P10 at the
  downstream end of the city. The valley is initially dry (a thin film from a previous run may remain).
- **Roughness**: the Manning coefficient n = 0.0162 recommended by the experimental team (Section 6.4 of the paper).
- **Data used by this example** (`data_testa/`, made from the original data by `extract_testa.py`; source and terms
  of use at the end):

  | File | Contents |
  |---|---|
  | `SHORT_TOCE_ORI.DAT.gz` | original topography (X Y Z at 5 cm spacing, 13741 points; the original file gzipped) |
  | `SHORT_TOCE_MOD.DAT.gz` | modified topography (river bed filled and extended upstream; 9928 points). The side walls are not included |
  | `Houses_aligned.dat`, `House_staggered.dat` | the four corners of each building (20 aligned, 18 staggered; original files) |
  | `OA_Low.csv` to `MS_High.csv` | time (s), pump discharge (L/s) and depth (cm) at P1 to P10 of the 12 experiments (Excel values rounded to 4 decimals) |
  | `Readme.txt` | terms of use of the original data (original file) |

  The coordinates of the ends of the side walls (Table 1 of the paper) and of the gauges (Table 2) are written in
  `make_init.py`.

## How the input is made

`make_init.py` writes, for each case, the grid input (`input_<configuration>_dx<grid>_r<orientation>/`) and the
settings (`param_<case>.txt`).

- **Grid and orientation**: square cells. The coordinates of the original data are rotated by α = φ − θb into grid
  coordinates (θb = −8.0° is the angle of the rows of buildings in the original data, φ the angle of the rows to the
  grid). The base is φ = 0° (the sides of the buildings along the grid), with the origin placed so that the sides of
  the buildings lie on cell boundaries. The spacing 0.35 m and the half spacing 0.175 m are multiples of 2.5 cm and
  1.25 cm, so on these two grids every building of both layouts is exactly 6 × 6 or 12 × 12 cells. On the 5 cm grid the
  buildings of the shifted rows of the staggered layout are also 3 × 3 cells (the origin is shifted by 1 mm so that no
  side falls on cell centres), and on the 10 cm grid a building is 1, 2 or 4 cells (1 to 2 cells per side).
- **Elevation**: bilinear interpolation of the original data (points at 5 cm spacing) to the cell centres. On the
  original topography, cells higher than 7.95 m (the high ground on both sides of the valley) are excluded from the
  domain. In the computation water only reaches cells up to 7.83 m.
- **Buildings**: cells whose centre lies inside a building are excluded from the domain (holes; the walls of the
  buildings are staircases of the grid). The buildings are not overtopped.
- **Side walls** (modified topography): the domain is the area between the two walls, plus the area of the
  topography data downstream of the line joining the downstream ends of the walls (the walls are staircases of the
  grid).
- **Inflow**: the inflow section is the line joining the upstream ends of the side walls (on the original
  topography it is the upstream edge of the topography data), and the inflow direction is −23.4°, normal to the
  section (−23.5° in the paper). A strip 0.2 m wide is placed upstream of the section (the inlet strip), and the pump
  discharge (negative values set to 0) is added uniformly to the cells of the strip (`&list_bound_source`). The
  elevation of the strip is the elevation just downstream of the section, extended upstream unchanged, so there is no
  step between the strip and the valley. The water flows from the strip over the section into the valley, normal to
  the section. On the original topography the strip is limited to the low part of the valley (where the elevation of
  the section is less than its lowest value + 0.2 m; 2.7 m long; on the modified topography the 1.845 m between
  the side walls).
- **Downstream end**: a band 5 cm wide at the downstream end of the topography data (on the modified topography also
  the left and right edges downstream of the side walls) is made of stage cells with a water level of −999 m (free
  outlets). The downstream end is more than 1.5 m downstream of P10. The valley slope there is about 1.4 %, and
  uniform flow with roughness 0.0162 at depths of 3 to 8 cm is supercritical with Froude numbers of 1.3 to 1.5, so the
  treatment of the downstream end hardly affects the gauges (Section 6.3 of the paper also recommends a free outflow).
- **Gauges**: probes record the value of a cell (no interpolation), so probes are placed at the centres of the four
  cells around each gauge that are inside the domain, and the post-processing averages them with bilinear weights
  (weights in `input_*/probes.csv`). For P1 (inside the feeding tank), the water level of the cell with the lowest
  elevation in the most upstream row of the inlet strip is recorded, and its height above the lowest elevation of the
  inflow section is compared with the rise of the tank level (the measurement takes the initial level as 0).

What the paper does not state is set as follows.

- **Feeding tank**: its shape and size are unknown. The inlet strip has almost none of the storage that goes with
  the rise of the tank level (a few to 14 cm), and the pump discharge enters the valley directly (as recommended in
  the paper). How the overflow from the tank is distributed along the section is set by the elevation profile of the
  section.
- **A step at the inlet**: when the feeding tank was represented as a deep tank (bottom 0.3 m below the section), on
  the 2.5 cm grid the water surface dropped 0.2 m across the single edge between the tank and the section, and the
  tank level rose to three times the height of the weir formula ("What this model cannot represent, and limits of
  accuracy"). The inlet is therefore a strip without a step.
- **Downstream of the side walls**: the topography data of the modified topography are cut at Y = 4.8 to 8.4 m.
  Water reaching these edges downstream of the walls leaves through free outlets (the real valley is wider).

## Settings of the computation

| Case | Configuration | Inflow | Grid | Orientation φ | Input |
|---|---|---|---|---|---|
| `oa_l` to `ms_h` (12) | OA, OS, MA, MS | l, m, h = Low, Medium, High | 2.5 cm | 0° | `param.txt` (`ma_h`), `param_<case>.txt` |
| `oa_l_dx10`, `_dx5`, `_dx1p25` | OA, OS | Low | 10, 5, 1.25 cm | 0° | same |
| `oa_l_r22p5`, `_r45`, `_rdtm` | OA, OS | Low | 2.5 cm | 22.5°, 45°, −8.0° (axes of the original data) | same |
| `oa_l_4nb`, `_r45_4nb` | OA, OS | Low | 2.5 cm | 0°, 45°; four-neighbour control (`p_diagratio = 0`) | same |
| `oa_l_rin`, `_rin_qin` | OA, OS | Low | 2.5 cm | 15.4° (grid x axis = inflow direction); `_qin` uses a boundary inflow on the west edge instead of the inlet strip | same |
| `oa_l_ta1`, `_ta2` | OA, OS | Low (storage of a feeding tank of 1 or 2 m² subtracted) | 2.5 cm | 0° | same |
| `oa_l_dfz`, `_dfc` | OA, OS | Low | 2.5 cm | 0°; diffusion term (`dfz` = zero-equation model, `dfc` = constant eddy viscosity of 0.01 m²/s) | same |
| `oa_l_dx10_pv`, `_dx17p5_pv`, `_dx35_pv` | OA, OS | Low | 10, 17.5, 35 cm | 0°; buildings as building porosity and size (`fn_gv`, `fn_bb`). `_dg2`, `_dg4` make the drag of the buildings 2 or 4 times the default | same |
| `oa_l_dx17p5`, `_dx35_bare` | OA, OS | Low | 17.5, 35 cm | 0°; on 17.5 cm the buildings are holes of one cell, on 35 cm there are no buildings (for comparison with porosity) | same |

| Item | Value | Reason |
|---|---|---|
| Duration | 0 to 60 s | same as the measurements. t = 0 is the start of the record; the pump starts at 2 to 8 s |
| Time step | 0.16 Δx (0.004 s at 2.5 cm) | the maximum Courant number is about 0.4 |
| Roughness | n = 0.0162 (everywhere) | Section 6.4 of the paper. No friction on the building walls |
| Initial condition | everything dry | Section 6.1 of the paper |
| Output | gauges every 0.2 s, depth maps every 1 s (until 30 s), maximum depth and velocity | |

Everything else is the default (the dynamic-wave shallow water equations, momentum-conservative advection, no
diffusion term).

## How to run

```bash
cd examples/toce_urban
make              # links to the executable, and the input and settings of all cases (make_init.py)
make run          # the 12 experiments (2.5 cm grid, 0°)
make figs         # figures and tables (Japanese and English)
make sens         # 46 cases: grid spacings and orientations, four neighbours, inflows, diffusion, porosity (optional)
```

On a 4-core computer with 4 threads, a case on the modified topography takes 3 to 4 minutes and a case on the original
topography about 5 minutes; the 12 experiments took about 50 minutes in total. The 46 cases of `make sens` take about
3.5 hours, including the two 1.25 cm cases (38 to 41 minutes each); the 18 coarse cases with porosity take about
2 minutes together.

To rebuild `data_testa/` from the original data, obtain Supplemental Information 1 of Mustafa and Szydłowski (2021)
(`peerj-09-11667-s001.zip`) and run `python3 extract_testa.py peerj-09-11667-s001.zip` (needs `xlrd`; not needed for
the computation and the figures).

## Results

The numbers are copied from the tables printed by `python3 plot_results.py` (Tables 1 to 8).

### Metrics

- **RMSE**: root-mean-square error (cm) at the measurement times (every 0.2 s) from 0 to 60 s. Negative measured depths
  (noise before the arrival) are read as 0 (appendix of the paper).
- **Relative error**: Σ|measured − computed| / Σ measured × 100 (%) (equation 21 of Simons et al. 2014).
- **Error of the maximum depth**: (computed maximum − measured maximum) / measured maximum × 100 (%). The measured
  maximum is the raw value, including spikes of noise.
- **Arrival**: the first time the depth reaches 1 cm (s). Difference = computed − measured (negative: the computation
  is early).
- Following the literature (Costabile et al. 2017, Mustafa and Szydłowski 2021), the mean over the eight gauges in the
  city, P3 to P10, is the main metric.

### The 12 experiments

![Gauges P2 to P10 of the four configurations with the High inflow](figs/high.png)

| Configuration | Inflow | Mean RMSE P3-P10 (cm) | Mean absolute error of the maximum depth (%) | Mean arrival difference (s) | Maximum of P2 (computed / measured) |
|---|---|---|---|---|---|
| Original, aligned | Low, Medium, High | 0.88, 0.93, 1.11 | 16.5, 16.6, 14.8 | −0.98, −0.47, −0.65 | 1.74, 1.73, 1.84 times |
| Original, staggered | same | 1.05, 1.29, 1.32 | 14.4, 13.3, 11.1 | −1.07, −1.03, −0.68 | 1.69, 1.51, 1.42 times |
| Modified, aligned | same | 0.74, 0.88, 1.00 | 13.3, 17.9, 19.2 | −0.65, −0.38, −0.15 | 1.42, 1.33, 1.24 times |
| Modified, staggered | same | 0.74, 0.94, 1.09 | 14.8, 11.9, 15.4 | −0.75, −0.60, −0.37 | 1.40, 1.32, 1.25 times |

- **Gauges in the city**: over the 12 experiments, the mean RMSE of P3 to P10 is 0.74 to 1.32 cm and the mean
  absolute error of the maximum depth is 11 to 19 %. The RMSE grows with the inflow, but relative to the depth (the
  mean relative error of P3 to P10, 17 to 21 %) it hardly changes. The rise of the hydraulic jump in front of the
  buildings, and the size and the shape in time of the depths inside the city, are reproduced in every
  configuration.
- **Gauges that are hard to match**: P5 in the aligned layout (the centre of a crossing of four streets) has a maximum
  depth 31 to 81 % too large. P8 in the staggered layouts (beside building 13) is 16 to 41 % too small, and P6 of the
  original topography with the staggered layout (in front of building 13) is 13 to 15 % too small. On the modified
  topography, P3 and P4 (the jump in front of the first buildings) are 9 to 23 % too small. Simons et al. (2014) also
  over-predict P5 (relative error 51.6 %), and Xia et al. (2017) also under-predict P6 and P8.
- **Recession**: averaged after 30 s, the depth at P3, P7 and P8 is 0.6 to 0.9 times the measurement in most
  experiments (P2 and P5 of the aligned layout are too large).
- **Arrival**: the front reaches the city 0.2 to 1.1 s earlier than measured (mean of P3 to P10), about 1 s for the
  original topography with the Low inflow.
- **P2 (entrance of the valley)**: the computation is 1.24 to 1.84 times deeper than the measurement, with an RMSE of
  1.1 to 5.5 cm ("What this model cannot represent, and limits of accuracy").

### Comparison with published computations

![Gauges P2 to P10 with the original topography and the Low inflow](figs/low.png)

For the experiments computed in the literature (original topography, Low inflow, aligned and staggered, and the
staggered layout with the High inflow), the same metrics are compared. The grids, the representation of the
buildings and the inflow differ between the studies (see the note below the table).

| Experiment | Metric | ENCflow (2.5 cm) | Literature |
|---|---|---|---|
| Original, aligned, Low | mean RMSE P3-P10 (cm) | 0.88 | Costabile et al.: 1.11 (shallow water), 1.20 (diffusive wave); Mustafa and Szydłowski: 0.72 |
| | mean absolute and mean error of the maximum depth (%) | 16.5, −1.3 | Costabile et al.: 17.2, −0.5 (shallow water); 24.3, −19.2 (diffusive wave) |
| | mean relative error P3-P10 (%) | 19.5 | Simons et al.: 18.0 |
| Original, staggered, Low | mean RMSE P3-P10 (cm) | 1.05 | Costabile et al.: 0.84 (shallow water), 1.59 (diffusive wave); Mustafa and Szydłowski: 0.80; Xia et al.: 1.10 (from the figure) |
| | mean absolute and mean error of the maximum depth (%) | 14.4, −6.8 | Costabile et al.: 13.6, −5.5 (shallow water); 32.8, −31.2 (diffusive wave) |
| | mean arrival difference P3-P10 (s) | −1.07 | Xia et al.: −1.25 (from the figure) |
| Original, staggered, High | mean RMSE P3-P10 (cm) | 1.32 | Costabile et al.: 1.5 (shallow water), 2.9 (diffusive wave) |
| | mean absolute and mean error of the maximum depth (%) | 11.1, −7.2 | Costabile et al.: 14.2, +1.8 (shallow water); 29.2, −31.2 (diffusive wave) |

Note: Simons et al. (2014) used 30192 triangles with a mean size of 5 cm (HLLC finite volumes, second order),
Costabile et al. (2017) 15223 triangles (sides of 5 cm in the city; Roe-type finite volumes for the shallow water
equations), Xia et al. (2017) a 2.5 cm square grid (axes of the original data; buildings as ground raised by 0.15 m;
HLLC, first order), and Mustafa and Szydłowski (2021) HEC-RAS 2D on a 1 cm grid (buildings as raised ground). The
values of Xia et al. are computed from the lines of Fig. 19 of the paper, read from the vector paths of the PDF, with
the time shifted by 0.28 s so that the measured line of the figure coincides with `data_testa/`. The values per gauge
are in Table 2 of `plot_results.py`.

- The metrics of the gauges in the city fall in the same band as the published shallow-water computations. Every
  metric is smaller than for the diffusive-wave computation (the approximation without inertia; Costabile et al.).
- Gauge by gauge, the places that match and those that do not are similar to the published computations. For the
  original topography, aligned, Low, the relative error of Simons et al. is smaller at P3, P4, P7, P8 and P10, and that
  of ENCflow at P5, P6 and P9 (P5: Simons et al. 51.6 %, ENCflow 27.1 %).
- The early arrival is common to computations that prescribe the discharge (Xia et al. are 0.5 to 1.7 s early at P3
  to P10, and Mustafa and Szydłowski also write that the arrival is early because of the inflow boundary condition).
- At P2, unlike the published computations (read from the figures, the maximum of Simons et al. is 7.7 cm and that of
  Xia et al. 7.3 cm, against measurements of 6.9 and 7.1 cm), ENCflow gives 12.0 cm.

### Inlet (P1)

![Tank level P1 and the water level of the inlet strip](figs/inlet.png)

- **Modified topography**: the water level of the inlet strip follows the shape of the rise of the tank level (P1),
  with a maximum 14 to 24 % higher (Low 9.5 cm against 8.0 cm measured, High 12.6 cm against 10.4 cm). After 15 s the
  difference is about 0.5 cm. Around the maximum, the flow over the edge of the strip needs a head about 20 % higher than
  the critical-flow weir formula (a discharge coefficient of about 0.75 times).
- **Original topography**: the level of the strip stays 4 to 7 cm above the measurement (mean after 15 s 4.4 to
  7.1 cm). The inflow section has a 4.5 cm deep notch of the river bed, and the computation takes the bottom of the
  notch as the reference. If the zero of the measurement ("level with the inlet section" in the paper) was the height of
  the surrounding bed instead of the notch, the difference would be 0 to 3 cm.

### How the inflow is given

![Inflow with the storage of the feeding tank](figs/tank.png)

The two experiments with the original topography and the Low inflow were computed with other ways of giving the
inflow (`make sens`).

| Inflow | Aligned: vs measured (cm) | Aligned: arrival difference (s) | Aligned: maximum of P2 (cm) | Staggered: vs measured (cm) | Staggered: arrival difference (s) | Staggered: maximum of P2 (cm) |
|---|---|---|---|---|---|---|
| Inlet strip (base) | 0.88 | −0.98 | 12.0 | 1.05 | −1.07 | 12.0 |
| Inlet strip, grid x axis along the inflow (`rin`) | 0.93 | −0.98 | 11.3 | 1.06 | −1.05 | 11.5 |
| Boundary inflow on the west edge, same grid (`rin_qin`) | 1.01 | −1.42 | 10.9 | 1.10 | −1.50 | 10.7 |
| Inlet strip, storage of a 1 m² tank (`ta1`) | 0.70 | −0.25 | 11.8 | 0.85 | −0.20 | 11.8 |
| Inlet strip, storage of a 2 m² tank (`ta2`) | 0.61 | +0.55 | 11.5 | 0.79 | +0.60 | 11.5 |

The measured maximum of P2 is 6.9 cm (aligned) and 7.1 cm (staggered).

- **Boundary inflow**: with the grid x axis along the inflow direction (−23.4°), the inflow section lies on the west
  edge of the grid, so the inflow can be given with ENCflow's boundary inflow (`&list_bound_inflow`; an inflow with
  momentum, distributed uniformly along the section). P2 becomes 0.4 to 0.8 cm shallower but stays 1.5 times the
  measurement. The arrival becomes 0.4 s earlier, and the error in the city grows by 0.04 to 0.08 cm.
- **Storage of the feeding tank**: assuming a tank area A, the rate of rise of the measured tank level (P1; 2 s moving
  mean) times A is subtracted from the pump discharge (`_ta<A>` in `make_init.py`). The inflow is delayed during the
  rise and increases slightly during the recession. The arrival difference changes from −0.98 s to −0.25 s (1 m²) and
  +0.55 s (2 m²) in the aligned layout, and from −1.07 s to −0.20 s and +0.60 s in the staggered layout, so it matches
  the measurements for a tank area between 1 and 2 m². The error in the city also falls, from 0.88 to 0.70 and 0.61 cm
  (aligned) and from 1.05 to 0.85 and 0.79 cm (staggered): 20 to 30 % of the RMSE of the base computation comes from the
  shift of the arrival. The maximum depths fall slightly (mean error from −1 to −6 and −8 % aligned, from −7 to −10 and
  −12 % staggered), and P2 hardly changes (12.0 to 11.8 and 11.5 cm).

### Depth maps

![Depth maps with the original topography and the Low inflow](figs/maps.png)

When the front reaches the city (12 s), a hydraulic jump forms in front of the first row of buildings and moves slowly
upstream (15 s and 25 s). Inside the city, shallow shadows form behind the buildings, and with the staggered layout
water also accumulates in front of the second row. The river bed on the left (north) of the valley carries a flow that
goes around the city and brings water downstream before the city does (as in Section 7 of the paper).

## Grid spacing

![Grid spacings of 10, 5, 2.5 and 1.25 cm](figs/grid.png)

The two experiments with the original topography and the Low inflow, aligned and staggered, were computed with the
sides of the buildings along the grid, at grid spacings of 10, 5, 2.5 and 1.25 cm. A side of a building (15 cm) is
1 to 2, 3, 6 and 12 cells, and a street (20 cm) 2, 4, 8 and 16 cells. The bars on the right show the mean RMSE of P3 to
P10 against the measurements (dark bars) and against the 2.5 cm computation (light bars; the RMSE between the gauge
series).

| Grid | Aligned: vs measured (cm) | Aligned: vs 2.5 cm (cm) | Staggered: vs measured (cm) | Staggered: vs 2.5 cm (cm) | Valid cells (original topography) | Run time |
|---|---|---|---|---|---|---|
| 10 cm | 0.86 | 0.62 | 1.36 | 0.84 | 2,520 | 7 s |
| 5 cm | 0.87 | 0.29 | 1.03 | 0.32 | 10,100 | 43 s |
| 2.5 cm (base) | 0.88 | — | 1.05 | — | 40,400 | 4.7 min |
| 1.25 cm | 0.90 | 0.25 | 1.08 | 0.30 | 161,600 | 38 to 41 min |

Run times are for a 4-core computer with 4 threads (halving the spacing gives 4 times the cells and half the time
step, about 8 times the time).

- **With at least 3 cells per side of a building (5 cm), the error against the measurements does not depend on the
  grid** (aligned 0.86 to 0.90 cm, staggered 1.03 to 1.08 cm). With 1 to 2 cells per side (10 cm), the error of the
  staggered layout grows to 1.36 cm, and the maximum depths are 21 % smaller on average over P3 to P10 (lower than the
  2.5 cm computation by 3.9 cm at P5 and 1.4 cm at P6). In the aligned layout the streets run straight along the flow,
  so the RMSE does not grow, but the maximum of the jump in front of the first buildings (P4) is 3.3 cm lower than
  measured.
- **The jump in front of the first buildings gets higher as the grid is refined**: the maximum of P4 in the aligned
  layout is 7.9, 9.5, 10.4 and 11.0 cm at 10, 5, 2.5 and 1.25 cm (11.1 cm measured), and in the staggered layout 7.8,
  9.4, 10.3 and 10.8 cm (10.5 cm measured).
- **The difference between computations shrinks only slowly with refinement**: in the aligned layout it is 0.58 cm
  from 10 to 5 cm, 0.29 cm from 5 to 2.5 cm and 0.25 cm from 2.5 to 1.25 cm (mean RMSE between the gauge series; 0.61, 0.32
  and 0.30 cm in the staggered layout). Small shifts of the positions of jumps and fronts remain in the differences of
  the series, so read the solution of the 2.5 cm grid as having a band of 0.25 to 0.30 cm (about 5 % of the depth) in
  the gauge series. This band is well below
  the error against the measurements (0.9 to 1.1 cm), and refining the grid does not reduce that error (it is set by
  factors that do not depend on the grid, such as the inlet and the local three-dimensional flow).


## Grid orientation

![Grid orientations 0°, 22.5°, 45° and −8°](figs/orient.png)

The two experiments with the original topography and the Low inflow, aligned and staggered, were also computed on the
2.5 cm grid with the rows of buildings rotated by 22.5° and 45° to the grid, and on a grid along the axes of the
original data (buildings at −8.0° to the grid). The top row shows the grid around buildings 12 to 14. At 0° every
building is a square of 6 × 6 cells; at the other orientations the walls of the buildings and the streets become
staircases of the grid, and the number of cells of one building changes to 34 to 37 (22.5°), 32 to 40 (45°) and 35 to
37 (−8°) (36 cells on average). The bars on the right show the mean RMSE of P3 to P10 against the measurements (dark
bars) and against the 0° computation (light bars; the RMSE between the gauge series of the two computations).

| Orientation | Aligned: vs measured (cm) | Aligned: vs 0° (cm) | Staggered: vs measured (cm) | Staggered: vs 0° (cm) |
|---|---|---|---|---|
| 0° (base) | 0.88 | — | 1.05 | — |
| 22.5° | 0.92 | 0.30 | 1.04 | 0.31 |
| 45° | 0.92 | 0.19 | 1.05 | 0.19 |
| −8° (axes of the original data) | 0.88 | 0.18 | 1.01 | 0.23 |

- **The error against the measurements does not depend on the orientation of the grid** (aligned 0.88 to 0.92 cm,
  staggered 1.01 to 1.05 cm). The arrival differences also agree within 0.15 s.
- **The computations differ from each other by 0.18 to 0.31 cm**, at most 0.6 cm at a single gauge (P4, staggered,
  22.5°). This is about the same as the change from a 5 cm to a 2.5 cm grid (0.29 and 0.32 cm; "Grid spacing"): the
  dependence on the grid orientation stays within the size of the discretisation error of the grid spacing.

### Eight and four neighbours

![Eight and four neighbours at 0° and 45°](figs/neighbors.png)

ENCflow's ENC grid connects each cell to its neighbours in eight directions
([explanation of the ENC grid](../../../docs/en/users_guide/encgrid.md)). It is compared with four neighbours, without
the diagonal edges (`p_diagratio = 0`). The light bars are the differences of 8 neighbours at 45° and of 4 neighbours
at 0° from 8 neighbours at 0°, and of 4 neighbours at 45° from 4 neighbours at 0°.

| | Aligned: vs measured (cm) | Aligned: vs the compared run (cm) | Staggered: vs measured (cm) | Staggered: vs the compared run (cm) |
|---|---|---|---|---|
| 8 neighbours, 0° (base) | 0.88 | — | 1.05 | — |
| 8 neighbours, 45° | 0.92 | 0.19 (vs 8 neighbours, 0°) | 1.05 | 0.19 (vs 8 neighbours, 0°) |
| 4 neighbours, 0° | 0.92 | 0.29 (vs 8 neighbours, 0°) | 1.04 | 0.20 (vs 8 neighbours, 0°) |
| 4 neighbours, 45° | 0.94 | 0.53 (vs 4 neighbours, 0°) | 0.96 | 0.45 (vs 4 neighbours, 0°) |

- **Rotating the grid by 45° changes the result by 0.19 cm with eight neighbours and by 0.45 to 0.53 cm with four.**
  With eight neighbours the flow along streets that are oblique to the grid is passed directly by the diagonal edges,
  so the dependence on the orientation is about 40 % of that with four neighbours. With four neighbours at 45° the
  difference at a single gauge reaches 1.0 cm (P4).
- The error against the measurements hardly changes with four neighbours (0.92 to 0.96 cm). In this experiment it is
  set by other factors larger than the properties of the grid (the inlet, the local three-dimensional flow).


## Diffusion term

![No diffusion, zero-equation model and constant eddy viscosity](figs/diffusion.png)

The two experiments with the original topography and the Low inflow, aligned and staggered, were computed on the 2.5 cm
grid with the diffusion term of the momentum equations (horizontal diffusion of momentum by an eddy viscosity;
[diffusion term](../../../docs/en/users_guide/diffusion.md)) (`make sens`). The base computation has no diffusion term,
as by default.

- **Zero-equation model** (`_dfz`; `f_diffusion_term = 2`): the eddy viscosity is set from the bottom friction,
  ν = α u* h (α = κ/6 ≈ 0.068; Elder 1959). This is the recommended setting when the diffusion term is used. In the
  flow of this experiment (depth 2 to 10 cm, velocity 0.5 to 1.5 m/s, n = 0.0162), ν ≈ 0.7 to 8 × 10⁻⁴ m²/s (an
  estimate from the formula).
- **Constant eddy viscosity of 0.01 m²/s** (`_dfc`; `f_diffusion_term = 1`): a deliberately large value, 2 to 5 times
  the transverse numerical diffusion of the diagonal edges of the advection term (≈ 0.15|u|Δ = 0.002 to 0.006 m²/s;
  [numerical diffusion of diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md)), and 20 % of the
  stability limit of the explicit scheme, Δx²/(2.83 Δt) = 0.055 m²/s.

| Diffusion term | Aligned: vs measured (cm) | Aligned: vs none (cm) | Aligned: error of max. depth (%) | Staggered: vs measured (cm) | Staggered: vs none (cm) | Staggered: error of max. depth (%) |
|---|---|---|---|---|---|---|
| None (base) | 0.88 | — | −1 | 1.05 | — | −7 |
| Zero-equation model | 0.88 | 0.02 | −1 | 1.04 | 0.02 | −7 |
| Constant eddy viscosity 0.01 m²/s | 1.04 | 0.75 | +12 | 0.89 | 0.44 | −5 |

- **With the zero-equation model the results hardly change**: the gauge series differ by 0.02 cm (0.04 cm at most),
  less than a tenth of the change when the grid spacing is halved (0.25 to 0.30 cm). The maps of the maximum depth
  differ by 0.3 mm on average over the cells. The eddy viscosity is only 1/3 to 1/80 of the numerical diffusion of the
  advection term (the same caution as in §6 of the [diffusion term](../../../docs/en/users_guide/diffusion.md) page).
- **An eddy viscosity several times the numerical diffusion (0.01 m²/s) changes the results, but does not improve the
  match systematically**: the velocities are smoothed (the mean of the map of the maximum velocity goes from 0.95 to
  0.98 m/s to 0.85 to 0.86 m/s) and the gauge series change by 0.4 to 0.75 cm. In the staggered layout P6 and P8 around
  building 13 match better and the error against the measurements falls from 1.05 to 0.89 cm; in the aligned layout the
  maximum of P5 at the crossing rises to 7.1 cm (3.8 cm measured) and the error grows from 0.88 to 1.04 cm. The
  excess at P2, just downstream of the inlet, falls from 12.0 to 10.5 cm but stays 1.5 times the measurements (6.9 and
  7.1 cm). The arrival is 0.2 to 0.3 s later.
- The accuracy of reproducing this experiment is not set by the diffusion term. The three-dimensional flow around the
  buildings (separation, eddies, the inside of the jumps) cannot be represented by a depth-averaged eddy viscosity
  ("What this model cannot represent, and limits of accuracy").

## Coarse grids with the buildings as porosity

![Coarse grids with the buildings as porosity and size](figs/porosity.png)

Representing the buildings as holes (cells outside the domain) needs at least 3 cells per side of a building (a grid of
5 cm or finer; "Grid spacing"). On coarser grids, the buildings can be represented by the building porosity `fn_gv` of
the geographic information (the fraction of the cell not covered by buildings) and the mean building size `fn_bb`
("Drag of building clusters" in [Geographic information](../../../docs/en/users_guide/geoinfo.md),
[ENC grid](../../../docs/en/users_guide/encgrid.md) §3 and §5). The porosity multiplies the storage of the cell (the
continuity equation) and the coefficients of the pressure and friction terms, and the edge flux is multiplied by the
passage ratio of the edge (the harmonic mean of the porosities of the two cells). The drag of the buildings
$`(k\,C_D/2)(1 - g_v)|\mathbf{V}|/B`$ and an added mass (coefficient $`c_m`$) are added.

The two experiments with the original topography and the Low inflow, aligned and staggered, were computed with the
sides of the buildings along the grid on the following grids (`make sens`). The porosity is computed from the area of
overlap of the outline of each building with the square of each cell (`_pv` in `make_init.py`), and the building size
is B = 0.15 m.

- **10 cm**: a building spans 2 × 2 to 3 × 3 cells. Some cells are almost covered by a building (gv ≈ 0).
- **17.5 cm**: every building lies inside one cell (gv = 0.26). A street is about one cell.
- **35 cm** (the spacing of the rows of buildings): every building lies inside one cell (gv = 0.82), and a cell in the
  city holds one building and the streets around it.

The building drag acts through the product of the drag coefficient of a single building C_D (`cd`) and the
correction of the drag coefficient of the group k (`kk`; below 1 for sheltering, above 1 for blockage)
([ENC grid](../../../docs/en/users_guide/encgrid.md) §5). It was compared at the default (C_D = 1.0, k = 1.0 = no
correction), twice the default (C_D = 2.0, the value for a square prism; Hoerner 1965) and four times (C_D = 2.0,
k = 2.0, a correction for blockage) (`_dg2`, `_dg4`). The computations are also compared with the buildings as holes on
the same grid (on 17.5 cm, each building is a hole of one cell) and without buildings (35 cm; `_bare`). The error of
the maximum depth is the mean (with sign) of the errors (%) of P3 to P10.

| Grid and buildings | Valid cells | Aligned: vs measured (cm) | Aligned: vs 2.5 cm (cm) | Aligned: error of max. depth (%) | Staggered: vs measured (cm) | Staggered: vs 2.5 cm (cm) | Staggered: error of max. depth (%) |
|---|---|---|---|---|---|---|---|
| 2.5 cm, holes (base) | 40,400 | 0.88 | — | −1 | 1.05 | — | −7 |
| 10 cm, holes | 2,520 | 0.86 | 0.62 | −10 | 1.36 | 0.84 | −21 |
| 10 cm, porosity | 2,560 | 0.86 | 0.49 | 0 | 1.08 | 0.57 | −16 |
| 10 cm, porosity, drag ×2 | 2,560 | 0.88 | 0.53 | +2 | 1.02 | 0.52 | −14 |
| 17.5 cm, holes | 840 | 1.16 | 0.86 | −15 | 1.48 | 1.04 | −23 |
| 17.5 cm, porosity | 860 | 0.97 | 0.70 | −15 | 1.58 | 1.12 | −30 |
| 17.5 cm, porosity, drag ×2 | 860 | 0.88 | 0.61 | −8 | 1.36 | 0.91 | −24 |
| 35 cm, no buildings | 220 | 1.54 | 1.56 | −39 | 2.24 | 1.89 | −47 |
| 35 cm, porosity | 220 | 1.03 | 0.98 | −16 | 1.58 | 1.28 | −30 |
| 35 cm, porosity, drag ×2 | 220 | 0.96 | 0.96 | −6 | 1.27 | 1.09 | −23 |
| 35 cm, porosity, drag ×4 | 220 | 0.94 | 1.08 | +3 | 0.98 | 1.00 | −15 |

With 1 thread, a run takes about 1 s on 35 cm, 4 s on 17.5 cm and 20 s on 10 cm.

- **On the 35 cm grid, porosity matches better than no buildings, and with a larger drag it comes as close as the
  computation that resolves the buildings.** With the default drag, the maximum depths in the city come out 16 %
  (aligned) and 30 % (staggered) too low. A larger drag raises the depths: with four times the default, the error
  against the measurements is 0.94 cm (aligned) and 0.98 cm (staggered), about the same as the 2.5 cm computation with
  the buildings as holes (0.88 and 1.05 cm). The number of cells is 1/180 of the 2.5 cm grid.
- **The drag coefficients need calibration.** The defaults are placeholder values within the range of the literature
  ([ENC grid](../../../docs/en/users_guide/encgrid.md) §5 and §8) and are too small for this dense group of buildings
  (the buildings cover 18 % of a cell and block 43 % of the cross-section of a street). Blocking 43 % of the
  cross-section makes the velocity beside a building 1.75 times the mean and the drag about 3 times larger, so the group
  correction k is above 1 (blockage; our own estimate). The coefficient that fits differs between the layouts: with
  four times the default, the maximum depths of the aligned layout slightly exceed the measurements (+3 %), while those
  of the staggered layout are still 15 % low.
- **The difference between the aligned and staggered layouts is not represented.** The porosity has no direction, so
  on the 35 cm grid the aligned (20 buildings) and staggered (18 buildings) layouts differ only in the number of
  buildings and in the cells at the edge of the city. With porosity, the mean maximum depth of P3 to P10 is about the
  same for the aligned and staggered layouts (5.7 and 5.5 cm with drag ×4), and the deeper water of the staggered
  layout seen in the measurements (6.1 and 6.9 cm) and in the 2.5 cm computation with holes (5.9 and 6.4 cm) does not
  appear. A flow that passes more easily in some directions is represented by anisotropic porosity models that change
  the passage width edge by edge (Sanders et al. 2008), which ENCflow does not have (ENCflow builds the passage ratio of
  an edge from the porosities of the two cells).
- **The jump in front of the first buildings (P3, P4) stays low, averaged over a 35 cm cell**: the maximum of P4 in the
  aligned layout is 6.8 cm even with drag ×4 (11.1 cm measured).
- **When a building is about the size of a cell (17.5 cm), porosity matches better than holes in the aligned layout**
  (0.97 cm against 1.16 cm; 0.88 cm with drag ×2), **and in the staggered layout with twice the drag** (1.36 cm against
  1.48 cm; 1.58 cm with the default drag). The flux through the edges leading to a building cell (gv = 0.26) is
  throttled by the passage ratio (0.41 on an edge to a street cell).
- **On 10 cm, porosity matches as well as holes or slightly better** (staggered 1.08 cm against 1.36 cm; against the
  2.5 cm computation with holes, 0.57 cm against 0.84 cm). A porosity computed from the area of overlap keeps the area of
  the buildings exactly, while holes are rounded to 10 cm staircases. The edges leading to a cell almost covered by a
  building (gv ≈ 0; ENCflow raises it to the lower limit `min_gv` = 0.001) have a passage ratio of almost 0 and are
  nearly closed, so the depth in such a cell stays within the range of the other cells (maximum depth 0.16 m or less in
  every cell).
- **On coarse grids the inlet strip is wider** (at least 2 cells: 1.04 m² on 17.5 cm and 2.08 m² on 35 cm, against
  0.63 m² on 2.5 cm). The storage of the strip delays the inflow, and the difference of the arrival on 35 cm is −0.3 to
  +0.3 s (−1.0 and −1.1 s on 2.5 cm; the same direction as the storage of the feeding tank in "How the inflow is
  given"). It does not affect comparisons on the same grid (holes or no buildings against porosity).

## What this model cannot represent, and limits of accuracy

- **Near the inlet (P2)**: at P2, the entrance of the valley, the computation is 1.2 to 1.8 times deeper than the
  measurement. In the computation the inflowing water gathers in the low part just downstream of the inflow section
  (the groove of the river bed on the original topography, the side of the left wall on the modified one), where P2
  is. Changing the inflow (the inlet strip, or a boundary inflow with momentum from the grid frame; "How the inflow is
  given") hardly changes the maximum of P2: 10.9 to 12.0 cm (original, aligned, Low; 6.9 cm measured). The published
  computations that prescribe the discharge match P2 within 2 to 12 %, and the reason for the difference is not known.
  The effect on the gauges in the city is small: the mean RMSE of P3 to P10 changes by 0.13 cm at most between the
  ways of giving the inflow.
- **Arrival**: the pump discharge enters the valley directly, so the storage of the feeding tank while its level rises
  (the caution in the paper) is missing, and the front reaches the city 0.2 to 1.1 s early. When the rate of rise of the
  measured tank level (P1) times an assumed tank area is subtracted from the discharge, the difference of the arrival
  disappears (−0.2 s with a 1 m² tank and +0.6 s with 2 m²; "How the inflow is given"). The size of the tank is unknown, so the base computation keeps the pump discharge as
  recommended in the paper.
- **Recession**: after 30 s, the depths at many gauges are 10 to 30 % lower than measured. Including the storage of the
  tank hardly changes this ("How the inflow is given").
- **Water level of the inlet strip (P1)**: the flow over the edge of the strip needs a head about 20 % higher than the
  critical-flow weir formula. The comparison with the tank level is a guide only (on the original topography, the
  height of the zero of the measurement is not clear).
- **Flow over a step**: when the feeding tank was represented as a deep tank with its bottom 0.3 m below the inflow
  section (the step is a single edge on the 2.5 cm grid), the tank level rose to three times the height given by the
  weir formula. ENCflow can give too small a discharge over a high resolved step, which is why the inlet is a strip
  without a step.
- **Local flow**: the maximum depths of P5 at the centre of a crossing (aligned layout) and of P6 and P8 around building
  13 (staggered layout) are off by 15 to 80 %. The three-dimensional flow around the buildings (separation, eddies, the
  inside of the jump) and friction on the building walls are not included. Adding a depth-averaged eddy viscosity (the
  diffusion term) does not reduce these differences systematically ("Diffusion term"). The published shallow-water
  computations are also off at the same gauges.
- **Noise of the measurements**: the records have spikes of noise of 0.5 to 1 cm, and the raw maximum reads that much
  higher (the errors of the maximum depth include this noise).
- **Grid**: with 2 cells or fewer per side of a building (10 cm grid), the jump in front of the buildings and the depths
  next to the buildings come out too low. The solution on the 2.5 cm grid also has a band of 0.25 to 0.30 cm in the gauge
  series (the change when the spacing is halved), and the dependence on the grid orientation (0.2 to 0.3 cm) is about the
  same. The buildings are staircases of the grid, and details of the flow along their walls (separation at the
  corners and so on) are set by the grid spacing.
- **Coarse grids with the buildings as porosity**: the porosity has no direction, so differences in how easily water
  passes through a layout (aligned or staggered) are not represented. The passage ratio of an edge is built from the
  porosities of the two cells, so where on the edge a building blocks the flow is not represented either. Phenomena of
  the size of a building, such as the jump in front of it, are averaged over a cell and come out too low. The drag
  coefficients of the buildings are calibration quantities that depend on the density and layout of the buildings, and
  the defaults (C_D = 1.0, k = 1.0) are too small for this dense group of buildings ("Coarse grids with the buildings as
  porosity"). When a building is about the size of a cell (17.5 cm, staggered), holes match better with the default
  drag.
- **Downstream of the side walls on the modified topography**: the topography data are cut at Y = 4.8 to 8.4 m, and
  water downstream of the walls leaves at those edges. The gauges are inside the walls and the flow is supercritical,
  so the effect is thought to be small (not checked).
- **Scale of the model**: the experiment is a 1:100 model with depths of 1 to 14 cm. In the thin flow at the front,
  surface tension and viscosity act differently from the prototype. The roughness 0.0162 is that of the concrete of the
  model, not of a real city.

## Starting points for sensitivity experiments

- `python3 make_init.py <case name>` writes the input and `param_<case name>.txt` for any combination of the name, and
  `./encflow param_<case name>.txt` computes it. Examples: `ms_h_dx1p25_r45` (modified, staggered, High; 1.25 cm; 45°),
  `os_l_dx5_4nb` (5 cm with four neighbours), `oa_h_ta1p5` (tank storage of 1.5 m²), `oa_h_rin_qin` (boundary inflow),
  `ms_h_dx35_pv_dg4` (modified, staggered, High with porosity on 35 cm, drag ×4), `os_l_dx70_pv` (porosity on 70 cm),
  `oa_l_dx5_dfz` (diffusion term on 5 cm).
- `INLET_W` (width of the inlet strip), `Z_CROP` (height removed on the original topography), `RN` (roughness),
  `SINK_W` (width of the band of free outlets), `BB_PV` (building size of the porosity cases) and `NU_DFC` (eddy
  viscosity of `_dfc`) in `make_init.py`. The drag coefficients of the buildings `cd`, `kk` and the added-mass
  coefficient `cm` go in `&list_sysparam` of `param_<case>.txt`.
- `dt` in `param.txt` (the time step; `DT_PER_DX` in make_init.py is its ratio to the grid spacing).



## Source of the data and terms of use

The files in `data_testa/` were made from the following data.

- Source: the data on the DVD-ROM attached to Testa, G., Zuccalà, D., Alcrudo, F., Mulet, J. and Soares-Frazão, S.
  (2007): Flash flood flow experiment in a simplified urban district. *J. Hydraul. Res.*, 45(sup1), 37–44.
  doi:10.1080/00221686.2007.9521831 (2 topography files, 2 building files and 4 Excel workbooks).
- Where to obtain it: the same data, together with the original `Readme.txt`, are in Supplemental Information 1
  (doi:10.7717/peerj.11667/supp-1) of Mustafa, A. and Szydłowski, M. (2021): Application of different building
  representation techniques in HEC-RAS 2-D for urban flood modeling using the Toce River experimental case. *PeerJ*,
  9, e11667. doi:10.7717/peerj.11667 (the article is CC BY 4.0). They were obtained on 2026-11-28 through the
  supplementary-files API of Europe PMC
  (<https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8256810/supplementaryFiles>, which returns the supplementary
  files of the article as a zip; the SHA-256 of `peerj-09-11667-s001.zip` is
  3f7d9a582fe42bd9587e487c31f2f1a6e150ca131c2885811b0f2eba177b81fa).
- Terms of use (the original `Readme.txt`): the data are free of use, provided that the work done by the authors to
  produce, collect and summarise the data sets is properly acknowledged. Any use should cite Testa et al. (2007).
- Processing: the two topography files are only gzipped, the building files and `Readme.txt` are unchanged, and the
  12 sheets of the Excel workbooks are written as CSV with values rounded to 4 decimals (finer than the resolution of
  the measurements). The procedure is `extract_testa.py`.

## References

- Testa, G., Zuccalà, D., Alcrudo, F., Mulet, J. and Soares-Frazão, S. (2007): Flash flood flow experiment in a simplified
  urban district. *J. Hydraul. Res.*, 45(sup1), 37–44. doi:10.1080/00221686.2007.9521831
- Simons, F., Busse, T., Hou, J., Özgen, I. and Hinkelmann, R. (2014): A model for overland flow and associated processes
  within the Hydroinformatics Modelling System. *J. Hydroinform.*, 16(2), 375–391. doi:10.2166/hydro.2013.173
- Costabile, P., Costanzo, C. and Macchione, F. (2017): Performances and limitations of the diffusive approximation of the
  2-d shallow water equations for flood simulation in urban and rural areas. *Appl. Numer. Math.*, 116, 141–156.
  doi:10.1016/j.apnum.2016.07.003
- Xia, X., Liang, Q., Ming, X. and Hou, J. (2017): An efficient and stable hydrodynamic model with novel source term
  discretization schemes for overland flow and flood simulations. *Water Resour. Res.*, 53, 3730–3759.
  doi:10.1002/2016WR020055
- Mustafa, A. and Szydłowski, M. (2021): Application of different building representation techniques in HEC-RAS 2-D for
  urban flood modeling using the Toce River experimental case. *PeerJ*, 9, e11667. doi:10.7717/peerj.11667
- Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *J. Fluid Mech.*, 5, 544–560.
  doi:10.1017/S0022112059000374
- Sanders, B. F., Schubert, J. E. and Gallegos, H. A. (2008): Integral formulation of shallow-water equations with
  anisotropic porosity for urban flood modeling. *J. Hydrol.*, 362, 19–38. doi:10.1016/j.jhydrol.2008.08.009
- Hoerner, S. F. (1965): *Fluid-Dynamic Drag*. Published by the author, Midland Park, NJ. (Cited as the source of the
  typical drag coefficient C_D ≈ 2 of a square prism; the table in the book was not checked.)
