# missouri_dye — A dye test in a large river (Missouri River, 1967): the spreading across the river computed and compared with the measurements down to 10 km

English mirror of [examples/missouri_dye/README.md](../README.md).

A substance that enters a river at one side or at one point does not mix across the whole river at once. The concentration at a water intake or
a monitoring station downstream depends on which side of the river it is on. How many kilometres the difference lasts depends on how fast the
substance mixes across the river.

In 1967 the U.S. Geological Survey (USGS) released a dye steadily at one point of the Missouri River near Blair, Nebraska, from a bridge, and
measured the concentration by crossing the river at ten sections down to 10 km downstream (Yotsukura et al. 1970). The river bends gently, is
about 200 m wide and 2.7 m deep, and carried about 1000 m³/s.

This example computes the test with two-dimensional shallow-water flow and [water-quality](../../../docs/en/users_guide/wq.md) transport and
compares the spreading across the river with the measurements. The strength of the mixing and the roughness are values from the literature, and
nothing was tuned to the measurements. The value of the mixing in the literature, however, is partly based on this test.

The main results are:

- **Started from the measurement at section 1 (0.5 km), the computed plume stays close to the measured one in spread and position down to 10
  km.** The spread across the river (standard deviation) is 0.81–1.11 times the measured one, and the centre of the plume differs by 5 %
  of the width.
- **The concentrations at the two banks still differ greatly at 10 km.** Relative to the section mean, the measured concentration is 1.11 at
  the left bank and 0.22 at the right bank, a factor of five. The computation gives 1.50 and 0.12, a factor of 12, more than twice the measured one.
- **With the guide value of mixing for straight channels the dye spreads too little.** The peak at 10 km is 2.8 times the measured one, and
  hardly any dye reaches the right bank.
- **The shape of the bed changes the result greatly.** With a flat bed the plume stays near the middle of the river, and the concentration at
  the left bank at 10 km drops to about one sixth of the measured one.
- **The grid spacing matters little.** Whether the cells across the straightened river are 2 or 8 m wide, or the river is solved on square cells of
  8 m without straightening it, the spread is 0.89–1.03 times the measured one. The reason is that the dye is carried by a rearranged discharge that
  does not mix neighbouring rows. When the discharge of the water carries it as it is (`f_scalar_flux = 0`), on the square cells of 8 m the mixing is
  3 to 4 times the given value and the spread 1.50 times the measured one.
- **Some results do not agree.** At the left bank, the computed concentration is much lower than the measured one from 3.6 to 6.8 km below
  the bridge, and 1.3 times the measured one at 10 km. When the run starts from the point on the bridge given in the report, the plume is
  7.5 % of the width too far to the right.

**Contents**

- [Test and data](#test-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings](#settings)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Guide for use in other rivers](#guide-for-use-in-other-rivers)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Test and data

![Map of the river with the water depth, the ten sections, and the depth and velocity at the two sections with current-meter measurements: measured and computed](figs/setup.webp)

- **River**: The Missouri River near Blair, Nebraska. It bends gently to the left for about 5.6 km below the bridge and then to
  the right, and the deep part of the channel (the thalweg) moves from the right-bank side to the left-bank side. The water surface
  is 155–224 m wide at the ten sections. At the two sections with current-meter measurements, the mean depth is 3.0 m and 2.4 m, and
  the mean velocity is 1.75 m/s at both.
- **Dye release**: On 17 November 1967, from 10:40 to 14:20, a 15.1 % solution of rhodamine BA dripped into the river from a vessel on
  the bridge at a constant 13.05 mL/s. That is about 2 g of dye per second.
- **Sampling**: It started at 11:00 at 0.52 km downstream (section 1) and ended at 15:09 at 10.05 km downstream (section 10). A boat
  crossed the river, and at least 20 samples per section were dipped from the water surface with bottles. Each section was crossed
  only once.
- **Flow measurements**: Three days and two days before, the velocity and depth were measured with a current meter at two sections,
  305 m above and 5.3 km below the bridge. The discharge was 34,500 cfs (977 m³/s) and 33,700 cfs (954 m³/s). The water-surface slope
  is 0.0002.

`data_yotsukura1970/` holds the values copied from the tables and figures of the report (Yotsukura et al. 1970).

| File | Contents |
|---|---|
| `concentration.csv` | Concentration at the ten sections with the distance from the left bank (245 points; the report gives no value for 2 of them) |
| `sections.csv` | Distance from the bridge, width of the water surface, and recovery ratio of the dye at the ten sections |
| `hydraulics.csv` | Discharge, width, area, mean velocity and mean depth at the two sections with current-meter measurements |
| `profiles.csv` | Depth and velocity across those two sections (read from a figure) |
| `centerline.csv` | Centerline of the river (read from the map in a figure) |

The following decisions were made in handling the data.

- **Concentrations are compared after dividing by the section mean.** About 40 % of the dye was lost over the 10 km. Part of it was
  lost in the river and part stuck to the sampling bottles; the shares are not known. The computed dye is not lost, so the comparison
  uses the shape of the distribution across the section, not the absolute concentration.
- **Accuracy of the measurement**: The calibration error of the concentration is about ±5 %. Because each section was crossed only
  once, the difference between an instantaneous value and the time average adds to it. The report states that many points probably
  differ by considerably more than 5 percent. The scatter of the measured points is not an error of the computation.
- **Values read from figures**: The depth and velocity distributions were read from the points of a figure. Integrating them gives an
  area and a discharge 0.3–2.1 % larger than the values in the table.

## How the input is made

`make_init.py` writes the input of each grid to `input_<grid>/` and the settings of each case to `param_<case>.txt`. `param.txt` is the
annotated settings file of the case `bridge`.

- **The river is straightened.** x is the distance along the flow from the bridge and y is the direction across the river. A grid of
  16 m along the flow × 4 m across (679 × 60 cells) covers the river from 305 m above the bridge to 500 m below section 10. When the
  flow follows a grid axis, the numerical diffusion across the flow is small ([Sensitivity](#sensitivity)). The secondary currents of a
  bend cannot be resolved by a depth-averaged computation in any case, and are represented by the mixing coefficient.
- **The riverbed is built from the two measured sections**, with the same assumptions as the computation in the report. The depth
  shapes of the two sections are assigned as in the table below and connected linearly. The depths are stretched so that the area
  matches the linearly connected areas of the two sections. The actual riverbed was not surveyed, so this assignment is an assumption.

  | Place | Bend | Depth shape |
  |---|---|---|
  | Bridge to section 5 | To the left | Section above the bridge (deep on the right-bank side) |
  | 5.3 km below the bridge | Between the bends | Section measured there (without the shallow 21 m at the left bank) |
  | Midway between sections 8 and 9 | Start of the bend to the right | Mirror image of the section 5.3 km below the bridge |
  | Section 10 | To the right | Mirror image of the section above the bridge (deep on the left-bank side) |

- **Width and water surface**: The width is the measured value at the ten sections. The bed elevation is the depth subtracted from a
  straight water surface with a slope of 0.0002.
- **Upstream end**: The discharge of 977 m³/s is distributed over the cells in the shape of the measured velocity and depth
  (inflow boundary).
- **Downstream end**: Stage-specified cells hold the water level of the surface with a slope of 0.0002.

## Settings

The depth-averaged concentration $`C`$ is solved in two dimensions together with the flow. The mixing across the river is given by
`wq_disp_t` = $`\alpha_T`$ of the [river dispersion](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t)
([explanation of the water-quality models](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing)).

```math
\frac{\partial (hC)}{\partial t} + \nabla\!\cdot(\boldsymbol{q}\,C)
 = \nabla\!\cdot\left(\alpha_T\,h\,u_*\,h\,\nabla C\right),
\qquad h\,u_* = \sqrt{g}\,n\,V\,h^{5/6}
```

- **Roughness**: Manning's n = 0.015. The report gives this value for a plane sand bed in this river (0.020 for a dune bed). The water
  had cooled by the time of the dye test and the bed was plane. Nothing was tuned to the water level or the velocity.
- **Mixing across the river**: $`\alpha_T`$ = 0.6, the guide value for gently curving natural rivers (Fischer et al. 1979). The
  computation in the report of this test also arrived at this value, and it is one of the sources of the guide value, so this is not
  an independent prediction. What this example checks is whether ENCflow, given the value in the literature, reproduces the measured
  distributions.
- **Mixing along the flow**: Not used. It has no effect on the steady distribution of a dye released at a constant rate.
- **Discharge that carries the dye**: The default rearrangement
  ([explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)). Without changing the computed water, it carries the dye
  without the part of the discharge that only goes back and forth between neighbouring rows, which suppresses the numerical diffusion across
  the flow. For comparison, `plan8_flux0` alone carries the dye by the discharge of the water as it is (`f_scalar_flux = 0` in `&list_enc`).
- **Transport scheme**: The default link-wise MUSCL (`f_scalar_scheme = 3`).
- **Edge depth on sloping banks**: `f_hcap_upwind = 3` and `f_dry_head_cap = 5` are used together. They reduce the extra resistance near the
  banks ([cap of the edge depth,
  §4.2](../../../docs/en/users_guide/dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)).
- **Time**: The time step is 0.3 s. The run covers 3 hours from the start of the release, and the concentration at the last time is used.
    The difference from 2 hours is 1 % of the peak concentration or less at every section, so the distribution has settled (2 % or less in
  the other cases, except `plan8_flux0`, which still changes by 3 % at section 10).

### Two ways to put in the dye

- **From one point on the bridge** (`bridge`): The dye goes into the one cell 61 m (200 ft) from the right bank, as the report states.
- **From the distribution measured at section 1** (`sec1`): The dye goes into nine cells at section 1, 0.52 km downstream, in the
  shape of the measured concentration × discharge. The computation in the report starts in the same way, because the dye is not fully
  mixed over the depth between the bridge and section 1, which a depth-averaged computation cannot represent.

### Auxiliary solution that separates the causes of a difference

`streamtube.py` divides the river into 400 stream tubes of equal discharge and solves only the mixing between them (coordinates of the
cumulative discharge; Yotsukura and Sayre 1976). The flow is the result of the ENCflow computation. It has no numerical diffusion of a
grid and is used for two purposes.

- What the distribution looks like when only the given coefficient 0.6 mixes the dye.
- Which coefficient the distribution of a grid computation corresponds to (**mixing at work**). It is the given coefficient plus the
  numerical diffusion of the grid.

`python3 streamtube.py` compares it with the analytical solution of a point source in a straight uniform channel. The difference in the
peak concentration is 1.2 % at 0.5 km and 0.1 % at 10 km.

## How to run

```bash
cd examples/missouri_dye
make                                    # links to the executables; input and settings (make_init.py)
OMP_NUM_THREADS=1 make -j4 run          # the four cases bridge, sec1, straight and nomix, side by side
make figs tables                        # figures (Japanese and English) and tables
OMP_NUM_THREADS=1 make -j4 sens         # five sensitivity cases (optional)
OMP_NUM_THREADS=4 make fine             # three more: cells of 2 m across, and two with the river as on the map (optional)
```

On a computer with four cores, `run` takes about 70 minutes, `sens` about 60 minutes, and `fine` about 65 minutes.

The results go to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the finished cases for the figures
and tables. The measured values in `data_yotsukura1970/` are part of the example, so the report need not be downloaded again.

## Results

The values in the tables are copied from the output of `python3 plot_results.py tables`. Concentrations are divided by the section mean.

### Flow

- **The slope of the water surface** is 0.000205 (measured 0.0002). The water level differs from the assumed straight surface by −0.14 to 0.00 m.
  The discharge and the slope of this river agree without fitting the roughness.
- **The velocity 5.3 km below the bridge** (panel (f) of the figure in [Test and data](#test-and-data)) has a mean of 1.84 m/s over 17 points
  (measured 1.79 m/s), and the points differ by 0.22 m/s (root mean square). Across the river it is flatter than measured: 1.4–1.7 times
  the measured velocity near the left bank (27-45 m) and 0.91–0.99 times in the fastest part (137-184 m).

### How the dye spreads

![Concentration seen from above: the run started from the point on the bridge and the run started from the measurement at section 1; the circles are the measurements](figs/plume.webp)

The plume starts on the right-bank side. Past about 5 km, where the bend of the river changes, it moves to the left-bank side together with the
deep part of the channel (the thalweg). The computation agrees with the measurement where the colour of the circles matches the colour
around them.

![Distribution of the concentration across the river at sections 1-10: measured and computed](figs/profiles.svg)

The blue line at section 1 is the input itself, set from the measurement. The computed results begin at section 2.

**Table 1 Position and spread of the plume** (measured / run started from section 1, `sec1` / run started from the bridge, `bridge`)

| Section | Distance from the bridge (km) | Centre of the plume, distance from the left bank ÷ width (%) | Standard deviation (m) |
|---|---|---|---|
| 1 | 0.52 | 59 / 59 / 67 | 6 / 5 / 10 |
| 2 | 1.13 | 65 / 58 / 66 | 12 / 11 / 15 |
| 3 | 1.75 | 57 / 58 / 67 | 16 / 14 / 17 |
| 4 | 2.66 | 62 / 57 / 66 | 15 / 17 / 20 |
| 5 | 3.61 | 52 / 57 / 66 | 24 / 20 / 24 |
| 6 | 4.72 | 58 / 51 / 61 | 35 / 29 / 34 |
| 7 | 5.71 | 50 / 45 / 57 | 37 / 30 / 35 |
| 8 | 6.83 | 40 / 39 / 51 | 40 / 33 / 40 |
| 9 | 8.44 | 39 / 33 / 46 | 37 / 33 / 42 |
| 10 | 10.05 | 36 / 29 / 43 | 34 / 31 / 39 |

The centre of the plume is the centroid of the concentration, and the standard deviation is the spread around it.

- **Started from section 1, both the spread and the position are close to the measurement.** The standard deviation at sections 2-10 is
  0.81–1.11 times the measured one (0.89 times on average), and the centre differs by 5 % of the width (root mean square). The measured
  centre moves left and right by 5 to 10 % of the width from one of sections 2-6 to the next, probably because it includes the scatter of a
  single crossing. At sections 9 and 10 the computed centre is 6 % of the width closer to the left bank than the measured one.
- **Started from the point on the bridge, the plume is too far to the right, by 7.5 % of the width on average.** At section 1 the computed centre
  is 16 m closer to the right bank than the measured one, and the difference persists downstream. In this computed flow, the position in the
  report, "200 feet from the west bridge pier", and the measurement at section 1 do not agree. Whether this comes from the assumed bed, the flow
  around the piers or a misread position cannot be determined.

### Concentration at the banks

![Changes with distance: position of the centre of the plume, spread across the river, and concentration at the banks](figs/spread.svg)

**Table 2 Concentration ÷ section mean** (measured / `sec1` / `bridge`)

| Section | Distance from the bridge (km) | Peak | Left bank | Right bank |
|---|---|---|---|---|
| 1 | 0.52 | 18.71 / 16.32 / 8.45 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 2 | 1.13 | 7.97 / 7.84 / 5.91 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 3 | 1.75 | 5.84 / 6.00 / 4.88 | 0.00 / 0.00 / 0.00 | 0.03 / 0.00 / 0.01 |
| 4 | 2.66 | 5.70 / 4.65 / 3.89 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.08 |
| 5 | 3.61 | 3.97 / 3.83 / 3.21 | 0.09 / 0.00 / 0.00 | 0.00 / 0.01 / 0.27 |
| 6 | 4.72 | 3.68 / 3.28 / 2.59 | 0.15 / 0.00 / 0.00 | 0.04 / 0.05 / 0.41 |
| 7 | 5.71 | 2.78 / 2.96 / 2.29 | 0.36 / 0.00 / 0.00 | 0.24 / 0.07 / 0.45 |
| 8 | 6.83 | 2.43 / 2.71 / 2.05 | 0.33 / 0.02 / 0.00 | 0.32 / 0.09 / 0.47 |
| 9 | 8.44 | 2.26 / 2.64 / 1.89 | 0.70 / 0.43 / 0.13 | 0.22 / 0.11 / 0.50 |
| 10 | 10.05 | 1.87 / 2.26 / 1.66 | 1.11 / 1.50 / 0.67 | 0.22 / 0.12 / 0.52 |

- **The concentrations at the two banks still differ by a factor of five at 10 km (measured).** `sec1` gives 1.21, 1.34 and 0.56 times the
  measured peak, left-bank and right-bank concentrations there, and its two banks differ by a factor of 12. The guide value for the
  distance to nearly complete mixing across a river is $`0.1\,u W^2/\varepsilon_t`$ for a substance released at the centre (Fischer et al.
  1979), about 60 km in this river. For a release at a bank it is four times as long.
- **A substance released at a bank stays on that side even longer.** If the same dye were released at the right bank at the bridge (auxiliary
  solution, $`0.6\,h\,u_*`$), the concentration at 10 km would be 1.8 times the section mean at the right bank and 0.04 times at the left
  bank. The concentration at a water intake therefore depends strongly on whether the outfall is on the same bank.
- **The concentration at the left bank at 10 km is too high, 1.3 times the measured one.** It does not change much with the grid:
  it is 1.35–1.56 times the section mean on all of them ([Table 3](#sensitivity)). An auxiliary solution with the
  velocity assumed in the report also gives 2.0 times (a trial). With a flat bed it drops to 0.19 times (`flat`). The measured value, 1.11,
  lies in between. The bed at section 10 was not measured, so the assumed shape may be deeper on the left-bank side than the real one (a
  conjecture).
- **The dye reaches the left bank farther downstream than measured.** From 3.6 to 6.8 km the measured concentration at the left bank is 0.09 to
  0.36 times the section mean, but it is 0.02 times or less in `sec1`. In trials with the auxiliary solution, raising the mixing to
  $`0.9\,h\,u_*`$, or using the velocity assumed in the report, left the left bank at 0.02 times or less down to 5.7 km. The computation in the
  report is also lower than the measurement near the left bank at sections 6 and 7 (figure 9). The left bank is the inside of the bend down to
  5.6 km below the bridge, so the secondary current, which carries the water near the bed towards the inside, may have brought the dye to the
  left bank earlier (a conjecture).
- **The peak is close to the measured one in the first 5 km and too high farther downstream.** It is 0.82–1.03 times the measured one at
  sections 2-6 and 1.06–1.21 times at sections 7-10.
  The two also differ in kind: the measurement is a single sample of the surface water, and the computation is an average over time and depth.

### Changing the strength of the mixing

These runs start from section 1 and differ only in the mixing coefficient.

| Case | Input mixing ÷ (h u*) | Standard deviation, ratio to the measurement | Peak at 10 km | Left bank at 10 km | Right bank at 10 km |
|---|---|---|---|---|---|
| (measured) | - | 1 | 1.87 | 1.11 | 0.22 |
| `sec1` | 0.6 (guide value for gently curving rivers) | 0.89 | 2.26 | 1.50 | 0.12 |
| `straight` | 0.15 (guide value for straight channels) | 0.47 | 5.13 | 0.31 | 0.00 |
| `nomix` | 0 (only the numerical diffusion of the grid) | 0.25 | 12.95 | 0.00 | 0.00 |

- **With the guide value for straight channels the dye spreads too little.** The peak at 10 km is 2.8 times the measured one, and hardly any dye
  reaches the right bank.
- **Without a mixing coefficient (`nomix`), the dye hardly mixes across the river.** Only the numerical diffusion of the grid is then at
  work, $`0.01`$ to $`0.02\,h\,u_*`$, and the peak at 10 km is 6.9 times the measured one.
- **The strength that fits the measurement best is $`0.49`$ to $`0.74\,h\,u_*`$.** These are the values at which the standard deviation of the
  auxiliary solution fits the measurement at sections 2-10: 0.74 when started from section 1 and 0.49 when started from the bridge. The value
  0.6 in the literature lies in this range.
- **Even within the range of the guide value, the concentration at the far bank changes greatly.** The guide value for gently curving rivers,
  0.6, has a range of ±50 %. With 0.3, 0.6 and 0.9 in the auxiliary solution, the concentration at 10 km is 0.01, 0.12 and 0.32 times the
  section mean at the right bank and 1.04, 1.52 and 1.48 times at the left bank (measured: 0.22 and 1.11).

## Sensitivity

These runs change one condition of `sec1` at a time.

**Table 3 Runs with one condition changed** (the centre of the plume and the standard deviation are compared with the measurement at sections 2-10;
the concentrations at 10 km are divided by the section mean)

| Case | Change | Difference in the centre (% of the width) | Standard deviation, ratio | Mixing at work ÷ (h u*) (1-4 km / 5-10 km) | Peak at 10 km | Left bank | Right bank |
|---|---|---|---|---|---|---|---|
| (measured) | - | - | 1 | - | 1.87 | 1.11 | 0.22 |
| `sec1` | (base) | 5.1 | 0.89 | 0.59 / 0.59 | 2.26 | 1.50 | 0.12 |
| `flat` | Flat bed (no thalweg) | 9.6 | 0.86 | 0.62 / 0.61 | 2.16 | 0.19 | 0.09 |
| `rough` | Roughness 0.020 (dune bed) | 4.1 | 1.07 | 0.59 / 0.59 | 1.78 | 1.34 | 0.30 |
| `visc` | Mixing of momentum across the flow (eddy viscosity 0.6 h u*) | 4.8 | 0.90 | 0.59 / 0.60 | 2.21 | 1.38 | 0.13 |
| `coarse` | Cells of 32 m × 8 m | 4.7 | 0.91 | 0.61 / 0.61 | 2.22 | 1.36 | 0.14 |
| `long` | Cells of 32 m × 4 m | 5.3 | 0.90 | 0.59 / 0.59 | 2.29 | 1.56 | 0.12 |
| `fine` | Cells of 16 m × 2 m | 5.3 | 0.89 | 0.59 / 0.60 | 2.29 | 1.55 | 0.12 |
| `plan8` | River not straightened, square cells of 8 m | 4.1 | 1.03 | 0.94 / 0.74 | 1.91 | 1.35 | 0.18 |
| `plan8_flux0` | `plan8` with the dye carried by the discharge of the water as it is (`f_scalar_flux = 0`) | 5.2 | 1.50 | 2.53 / 1.70 | 1.30 | 1.30 | 0.62 |

- **The shape of the bed matters most.** With a flat bed (`flat`), the plume stays near the middle of the river, and the concentration at the
  left bank at 10 km is about one sixth of the measured one (0.19 times the section mean). The ratio of the standard deviation is 0.86, so
  the strength of the spreading hardly changes. Where the thalweg crosses to the left bank, the flow carries the plume with it.
- **The roughness acts on both the water level and the mixing.** With 0.020 (`rough`), the water surface is up to 0.40 m higher than assumed and
  its slope is 0.000245, away from the measured 0.0002. The mixing across the river is proportional to the shear velocity, so it becomes
  stronger: the ratio of the standard deviation grows from 0.89 to 1.07, and the concentration at the right bank at 10 km from 0.12 to
  0.30.
- **The mixing of momentum across the flow changes the result little** (`visc`). The concentration at the left bank at 10 km only changes from
  1.50 to 1.38 times the section mean. The velocity near the left bank also stays higher than measured.
- **On the straightened river, the grid spacing does not matter.** Neither longer cells of 32 m along the flow (`long`) nor cells 2 m (`fine`) or 8 m
  (`coarse`) wide across it change the mixing at work, which is nearly the given 0.6 (0.59–0.61), and the spread is 0.89–0.91 times the
  measured one. The flow follows an axis of the grid, so with the rearranged discharge that carries the dye hardly any numerical diffusion
  across the flow remains ([explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)).
- **On square cells of 8 m without straightening the river (`plan8`), the result is also close to the measurement.** Where the flow is oblique to
  the axes of the grid, some numerical diffusion remains, and the mixing at work is 1.6 and 1.2 times the given value (0.94 and
  0.74). The spread is 1.03 times the measured one and the peak at 10 km 1.02 times.
- **When the discharge of the water carries the dye as it is on the same grid (`plan8_flux0`), the dye mixes too fast.** The part of the
  discharge that only goes back and forth between neighbouring rows spreads the dye across the river, and the mixing at work is 3 to 4 times
  the given value (2.53 and 1.70). The spread is 1.50 times the measured one, and the concentrations at the two banks at
  10 km differ only by a factor of 2.1 (measured: five). The left bank at 5 to 6 km comes closer to the measurement, but the right bank and
  the peak move away from it.

![Spread across the river and mixing at work for different grid spacings](figs/grid.svg)

**Aspect ratio of the cells and the water level**: cells that are longer along the flow hardly change the water level.

**Table 4 Shape of the cells and head loss** (from 1.0 to 9.5 km; the last column is the ratio to the loss of the Manning formula with the depth
at each point across the river)

| Case | Cell (along the flow × across) | Aspect ratio | Head loss (m) | Ratio to the Manning formula |
|---|---|---:|---:|---:|
| `plan8` | 8 m × 8 m | 1 | 1.72 | 1.08 |
| `coarse` | 32 m × 8 m | 4 | 1.71 | 1.04 |
| `sec1` | 16 m × 4 m | 4 | 1.70 | 1.04 |
| `long` | 32 m × 4 m | 8 | 1.70 | 1.03 |
| `fine` | 16 m × 2 m | 8 | 1.69 | 1.03 |

On every grid the head loss is 1.01–1.08 times that of the Manning formula, and it does not grow with the aspect ratio, up to 8. The part
above 1 comes from streams of different velocity that mix across the river. In `plan8`, where the ratio is largest, the river flows obliquely
to the axes of the grid and its banks are stepped.

## Guide for use in other rivers

- **Can the river be straightened?** When you want the spreading across the river, and the river is a single channel that bends gently, you
  can straighten it into coordinates along the river and use cells that are longer along the flow. The number of cells is a fraction of that of
  a square grid. This does not suit rivers divided by islands, floods that spill onto the floodplain, or bends whose radius is only a few
  river widths (the two bends in this reach have radii of 3.2 to 3.6 km, about 17 river widths).
- **Grid spacing across the river**: Choose a size at which the numerical diffusion alone does not reach the guide value of the mixing. The guide
  is up to about 100 n times the depth (n is the Manning roughness; 3 times for n = 0.030 and 1.5 times for 0.015;
  [explanation §7.3](../../../docs/en/users_guide/wq_models.md#73-how-to-use-it)). The square cells of 8 m in this example are 3 times the
  depth, twice the guide. The numerical diffusion added 23 to 57 % to the given value. On a grid that follows the river, the flow
  follows an axis of the grid and hardly any numerical diffusion is added: even with cells of 32 m × 8 m (3 times the depth across the river),
  it was 2 % or less.
- **Aspect ratio of the cells**: Keep cells that are longer along the river within an aspect ratio of 4
  ([Advection schemes §4.4.5](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules)). In this river, even a ratio of 8
  hardly changed the slope of the water surface or the spreading of the dye ([Tables 3 and 4](#sensitivity)). Use square cells for urban areas,
  confluences and sharp bends.
- **Compute a range of the mixing coefficient**: The guide value for gently curving rivers, $`0.6\,h\,u_*`$, has a range of ±50 %, and the
  concentration at the bank opposite to the release changes several times over within it
  ([Changing the strength of the mixing](#changing-the-strength-of-the-mixing)). When a decision depends on the result, compute both ends of
  the range.
- **Rivers with sharp bends mix faster**: In another reach of the Missouri River, which consists mainly of one large, severe bend (sinuosity
  2.1), the measured value is $`3.3\,h\,u_*`$ (Sayre and Yeh 1973, quoted in Lau 1981). The sinuosity of the reach of this example is 1.1.
- **Survey the bed**: Where the thalweg crosses to the other bank, the flow carries the plume of the substance with it. In the run with a flat
  bed, the concentration at the left bank at 10 km was about one sixth of the measured one ([Sensitivity](#sensitivity)). For the
  concentration at a bank, as at a water intake, use surveyed sections, at least one for each bend.

## What this model cannot represent, and the limits of accuracy

- **The bed is an assumption from two measured sections.** The report of this test gives no depths for the other sections. The position of the
  plume and the concentration at the banks change with the shape of the bed (`flat` in [Sensitivity](#sensitivity)).
- **The secondary currents of bends are not resolved.** The flow is averaged over the depth, so the mixing by secondary currents is included in
  the mixing coefficient. The strength of the mixing is one value for the whole river and cannot differ from bend to bend. The report
  considers that the coefficient may vary by about 100 % within this reach.
- **$`0.6\,h\,u_*`$ is not an independent prediction.** The guide value for gently curving rivers is partly based on this test. The example
  shows that the value in the literature gives distributions close to the measurements. It does not show that the mixing of an unmeasured
  river can be predicted.
- **The absolute concentration is not verified.** The mean concentration measured at sections 2-10 is 0.56–0.85 times the computed one,
  because dye was lost in the river and in the sampling bottles. The computation includes no loss.
- **A small shift of the plume changes the concentration at a bank greatly.** At 10 km the computed centre of the plume is only 6 % of the
  width closer to the left bank than the measured one, but the concentration at the left bank is 1.3 times the measured one. The shape of the
  bed sets the position of the plume, so the error can be larger in a river whose bed was not surveyed (with a flat bed, the concentration was
  about one sixth of the measured one).
- **The reach before the dye is mixed over the depth cannot be represented.** At section 1, the amount of dye worked out from the samples at the
  water surface is 1.34 times the amount released, probably because the dye was still concentrated near the surface. The depth-averaged
  computation assumes that the dye is mixed over the depth from the start.
- **The velocity near the banks is higher than measured**: 1.4–1.7 times near the left bank 5.3 km below the bridge. The arrival of a
  substance that travels along a bank is therefore computed too early.
- **Only the steady distribution of a substance released at a constant rate was checked.** For the arrival time and peak of a substance
  released in a short time, the example [canal_tracer](../../canal_tracer/en/README.md) makes the comparison in a straight canal.

## Source and terms of use of the data

The CSV files in `data_yotsukura1970/` hold values copied from the tables and figures of the following report. It is a publication of the
U.S. Geological Survey (USGS) and is [not subject to copyright](https://www.usgs.gov/faqs/are-usgs-reportspublications-copyrighted).
Cite the source when you use the data.

- Yotsukura, N., Fischer, H. B. and Sayre, W. W. (1970): *Measurement of mixing characteristics of the Missouri River between Sioux City,
  Iowa, and Plattsmouth, Nebraska*. U.S. Geological Survey Water-Supply Paper 1899-G. <https://pubs.usgs.gov/wsp/1899g/report.pdf>
  (hydraulic data of table 2, concentrations of table 6, map of figure 4, velocity and depth of figure 5)

The values keep the original units (feet, feet per second, ppb), and `make_init.py` and `plot_results.py` convert them.

## References

- Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*.
  Academic Press. (transverse mixing coefficient, and guide values for the distance to complete mixing across a river)
- Lau, Y. L. (1981): *Dispersion coefficient for natural streams*. National Water Research Institute, Environment Canada (manuscript).
  <https://publications.gc.ca/collections/collection_2021/eccc/en36-539/En36-539-89-1981-eng.pdf> (measured sinuosity and transverse mixing
  coefficients; the value for the reach with a severe bend is that of Sayre and Yeh 1973, quoted there)
- Yotsukura, N. and Sayre, W. W. (1976): Transverse mixing in natural channels. *Water Resources Research*, 12(4), 695-704.
  <https://doi.org/10.1029/WR012i004p00695> (the equation of transverse mixing in the coordinate of the cumulative discharge)

## Related documents

- [The advection-dispersion equation: advection, diffusion and dispersion](../../../docs/en/users_guide/advection_dispersion.md)
  (primer: the kinds of spreading and the three stages of mixing)
- [River dispersion in the water-quality chapter](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t)
  (how to use `wq_disp_l` and `wq_disp_t`)
- [Horizontal mixing in the explanation of the water-quality models](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing)
  (how mixing works, guide values, numerical diffusion of the grid)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (section inflow and stage-specified cells)
- [Example spill_intake](../../spill_intake/en/README.md) (a spill into a synthetic river: when and how concentrated it reaches a water
  intake, and how long the intake must stop)
- [Example canal_tracer](../../canal_tracer/en/README.md) (a tracer experiment in a straight canal: arrival and peak of a short release)
