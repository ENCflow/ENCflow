# pumping_test — groundwater drawdown by a pumped well, compared with three pumping tests

English mirror of [examples/pumping_test/README.md](../README.md).

When a well keeps pumping groundwater, the water table goes down around it in the shape of a funnel. A pumping test pumps at a fixed rate
and measures how the water level in observation wells around the pumped well goes down. It is made to find how easily the aquifer lets water
through (hydraulic conductivity K) and the share of water that drains out when the water table goes down (specific yield Sy).

This example compares the drawdown calculated with the lateral groundwater flow (`f_gwlateral = 1`) and the well pumping (`f_gwpump = 1`) of
ENCflow with three pumping tests whose records are printed in reports of the U.S. Geological Survey (USGS). All three were made in unconfined
aquifers (aquifers not covered by a layer that keeps water out) of sand and gravel.

- **Wichita (Kansas)**: the part of the aquifer filled with water (the saturated zone) is 8 m thick. The well reaches the bottom. The
  comparison covers 18 days of pumping.
- **Grand Island (Nebraska)**: the saturated zone is 30 m thick, and the well reaches only the upper third. The comparison covers 2 days of
  pumping and the recovery of the water level after the pump was stopped.
- **Cape Cod (Massachusetts)**: the saturated zone is 51 m thick, and the well takes water from 4 to 18 m below the water table. The
  comparison covers 3 days of pumping.

**Summary of the results**:

- **At the end of pumping (after 2 to 18 days), the drawdown agrees fairly well some distance away from the well.** With the K and Sy found by the
  analysis of the tests, calculated ÷ measured is 0.82 to 1.08 (observation wells at a distance of half the thickness of the saturated zone or
  more, except the 2 farthest ones, where the drawdown is less than 5 cm). However, part of this agreement is to be expected, because K and Sy
  were found from the same tests.
- **For the first one to several days of pumping, the drawdown is too small.** Calculated ÷ measured is 0.08 to 0.80 on average from 3 to 6 hours,
  depending on the distance from the well, and still 0.68 to 0.94 on average from 1 to 2 days. Real water keeps draining for some time after the
  water table has gone down. ENCflow assumes that all of it drains at the moment the water table goes down.
- **When the well reaches only part of the aquifer, the drawdown near it is too small.** At Cape Cod, the observation wells closer than half the
  thickness give 0.63 to 0.89.
- **The water level in the well cell is higher than in the real well.** With a formula that corrects it to the radius of the real well, the
  level agrees with the measured one within 1 % for the well at Wichita, which reaches the bottom. For the two wells that reach only part of the
  aquifer, the measured drawdown is 2.5 to 3 times the corrected value.
- **When K is found in another way, the results can change a great deal.** With K from laboratory tests at Wichita, the drawdown is 1.7 to
  2.4 times the measured one, and the well cell runs dry on the way.
- **After the pump is stopped, the water level recovers more slowly than measured.** One day later, the remaining drawdown is 1.15 to 1.41 times
  the measured one (Grand Island).

**Contents**

- [The three tests](#the-three-tests)
- [Setup of the calculation](#setup-of-the-calculation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity: the specific yield and the grid spacing](#sensitivity-the-specific-yield-and-the-grid-spacing)
- [Choosing K and Sy](#choosing-k-and-sy)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## The three tests

![Sections of the aquifers and wells of the three tests](figs/setup.svg)

Table 1. The three pumping tests.

| Item | Wichita | Grand Island | Cape Cod |
|---|---|---|---|
| Date | November 1937 | July 1931 | August 1990 |
| Aquifer | sand and gravel of a river | sand and gravel of a river | sand and gravel carried by the meltwater of a glacier |
| Initial thickness of the saturated zone b | 8.2 m | 30.5 m | 51.5 m |
| Pumping rate | 63.1 L/s | 34.1 L/s | 20.2 L/s |
| Length of pumping | about 19 days (compared up to day 18) | 48 hours | 72 hours |
| Pumped well | reaches the bottom | reaches the upper 35 % | takes water from 4 to 18 m below the water table |
| Observation wells compared (distance from the well) | 6 (15–58 m) | 12 (4–276 m) | 20 (6–69 m) |
| Record after the pump was stopped | none | 27 hours | not compared (not used in the analysis of the source either) |
| Source | Wenzel (1942) | Wenzel (1936, 1942) | Moench et al. (2001) |

- **Drawdown**: how far the water level has gone down from the level before pumping. The records of the sources have a step of 0.01 ft (3 mm).
- **Observation well not compared**: at Grand Island there is another observation well 0.8 m from the pumped well. In the calculation it falls in
  the same cell as the pumped well, so it is not compared.
- **Depth of the measurement**: each observation well at Cape Cod measures the water pressure at its own depth (thick lines in the figure). The
  calculated water level does not depend on the depth, so observation wells at the same distance are compared with the same calculated value.
- **Changes of the water level that have nothing to do with the test**: in the records of Cape Cod, the source has already subtracted a decline of
  the water level that was going on over a wide area.

Table 2. K and Sy used in the calculation.

| Test | Set | K (m/s) | K (mm/h) | Sy | How it was found |
|---|---|---|---|---|---|
| Wichita | `test` | 2.71 × 10⁻³ | 9762 | 0.30 | pumping test; method of Theis, corrected for the thinning of the aquifer (Jacob 1963) |
| Wichita | `other` | 1.17 × 10⁻³ | 4193 | 0.27 | laboratory tests; mean of the samples taken when wells were drilled (Wenzel 1942) |
| Grand Island | `test` | 4.70 × 10⁻⁴ | 1693 | 0.217 | pumping test; K by the method of Thiem, Sy by the method of Theis (Wenzel 1936, 1942) |
| Grand Island | `pen` | 8.68 × 10⁻⁴ | 3124 | 0.18 | pumping test; corrected for the well reaching only part of the aquifer (Jacob 1963) |
| Grand Island | `other` | 5.66 × 10⁻⁴ | 2037 | 0.245 | laboratory tests (Wenzel 1936) |
| Cape Cod | `test` | 1.18 × 10⁻³ | 4263 | 0.266 | pumping test; three-dimensional analytical model (Moench et al. 2001) |
| Cape Cod | `other` | 1.23 × 10⁻³ | 4428 | 0.26 | K from a flowmeter in wells (Hess et al. 1992), Sy from a table of values for sand (Johnson 1967) |

- **`test` is found from the same test as the record it is compared with.** For the accuracy to expect at a place without a test, look at `other`.
- **K of the set `test` at Grand Island is an apparent value.** When a well reaches only part of the aquifer, the water has to converge on a short
  section, and the drawdown becomes larger. K found without taking this into account is smaller than that of the aquifer. The corrected K of
  `pen` is 1.85 times as large.
- **The values of `test` at Cape Cod take into account the depth of the intake of the well, the difference in conductivity between directions,
  and the water that drains late.** With these values, the model of the source fits the records with a standard deviation of 4 mm.
- **Sy from laboratory tests**: the porosity of the sample minus the share of water that the sand retains (moisture equivalent).
- **Thickness at Cape Cod**: the 51.5 m in Table 1 was found by the analysis of the test, together with K and Sy of `test`. `other` uses 48.8 m
  (160 ft), which comes from geological surveys.

## Setup of the calculation

The well is placed in one cell at the centre, with a uniform, horizontal aquifer around it. There is no rain, surface water, evapotranspiration
or groundwater flow before the pumping.

Table 3. Setup of the calculation.

| Item | Wichita | Grand Island | Cape Cod |
|---|---|---|---|
| Grid spacing | 20 m | 10 m | 10 m |
| Area calculated | 1.62 km square | 1.01 km square | 1.01 km square |
| Soil depth `sd0` | 14.2 m | 33.5 m | 57.3 m |
| Initial saturation `gw_sat0` | 0.576 | 0.909 | 0.899 |
| Time step (`test`) | 300 s | 180 s | 50 s |
| Time calculated | 18 days | 75 hours | 73 hours |

- **Aquifer**: one soil layer (`sd0`) stands for everything from the ground surface to the bottom of the aquifer. The initial saturation
  `gw_sat0` is b ÷ `sd0`.
- **Edges of the area**: walls without flow. They are 500 m or more from the well, so their effect on the drawdown at the observation wells
  compared is 0.5 mm or less (estimated by placing the same well beyond each wall in its stead).
- **Reading the drawdown**: b − `hg` ÷ `sy0`, from the amount of groundwater `hg` at the probes.
- **Time step**: its upper limit is $`0.15\,S_y\,\Delta x^2/(K\,s_{d0})`$, where $`s_{d0}`$ is `sd0`. It becomes shorter as the aquifer gets
  thicker, lets water through more easily, and the cells get smaller.

**The equation solved.** The water level $`h`$, measured from the bottom of the aquifer, follows the equation below. The term with the pumping
rate $`Q`$ is present only in the well cell.

```math
S_y\frac{\partial h}{\partial t} = \frac{\partial}{\partial x}\left(K h\,\frac{\partial h}{\partial x}\right)
+ \frac{\partial}{\partial y}\left(K h\,\frac{\partial h}{\partial y}\right) - \frac{Q}{\Delta x^2}
```

This equation makes two assumptions.

1. The share Sy of the water drains out at the moment the water table goes down.
2. The flow in the aquifer is horizontal, and the water pressure is set by the water level alone (Dupuit assumption).

**Comparison with the theory.** This equation has a solution: the analytical solution of Theis (1935) with a correction for the thinning of the
aquifer (Jacob 1963). At the positions and times of the observation wells compared, the calculation is 0.97 to 1.02 times the theory (1.00 on
average). This holds from 1 hour after the start of pumping, where the drawdown is 2 cm or more. The differences from the measurements shown below
therefore come not from errors of the calculation but from the two assumptions and the values of K and Sy.

**Water level in the well cell.** The water level in the cell with the well corresponds to that in a well of radius 0.163 Δx
([derivation](../../../docs/en/users_guide/gwflow_models.md#7-well-pumping-f_gwpump--1)). The level $`h_w`$ in the real well (radius $`r_w`$)
follows from the level $`h_c`$ in the well cell by the formula below. Both are measured from the bottom of the aquifer.

```math
h_w^2 = h_c^2 - \frac{Q}{\pi K}\ln\frac{0.163\,\Delta x}{r_w}
```

This formula holds for a well that reaches the bottom of the aquifer and has no loss where the water enters it.

## How to run

```bash
cd examples/pumping_test
make              # links to the executables, and the settings (make_init.py)
make -j4 run      # all the sets (13 runs; about 2.5 minutes, four at a time)
make figs         # figures (Japanese and English) and tables (English)
```

- For a single set, use `make -j4 test` (about 1 minute). The sets are `test`, `other` and `pen`, and `sy` and `dx` for the sensitivity.
- For a single run (`test` at Grand Island), use `./encflow param.txt` (about 10 seconds; the results go to `result/`). `param.txt` is the
  template that explains the settings (in Japanese).
- The results are the CSV files in `runs/<set>/<run>/result/probes/`. They hold the values of every cell from the well cell to 300 m in the x
  direction.
- `plot_results.py` draws the figures once all the runs have finished. It prints the tables for the runs that have finished.

## Results

The numbers are copied from the tables printed by `plot_results.py`. A ratio is calculated ÷ measured drawdown. Below 1, the calculated drawdown
is too small.

### Drawdown at the end of pumping

![Distance from the well and drawdown at the end of pumping, for the three tests](figs/profile.svg)

Table 4. Smallest and largest ratio at the end of pumping. The number of observation wells is in brackets. The distances are grouped by their
ratio to the initial thickness b of the saturated zone.

| Test | Set | less than 0.5 b | 0.5–2 b | 2 b or more |
|---|---|---|---|---|
| Wichita | `test` | – | 1.00–1.08 (2) | 0.99–1.07 (4) |
| Grand Island | `test` | 0.94–0.96 (2) | 0.92–0.98 (3) | 0.44–0.98 (7) |
| Cape Cod | `test` | 0.63–0.89 (9) | 0.85–1.08 (11) | – |
| Grand Island | `pen` | 0.56–0.59 (2) | 0.62–0.66 (3) | 0.74–1.12 (7) |
| Wichita | `other` | – | 2.17–2.35 (2) | 1.73–1.95 (4) |
| Grand Island | `other` | 0.78–0.81 (2) | 0.78–0.82 (3) | 0.43–0.85 (7) |
| Cape Cod | `other` | 0.64–0.90 (9) | 0.87–1.10 (11) | – |

- **Wichita (`test`) agrees at every observation well.** This test comes close to the two assumptions. The well reaches the bottom, so the flow is
  nearly horizontal. Pumping went on for 18 days, so the water that drains late no longer matters much.
- **Grand Island (`test`) gives 0.92 to 0.98 up to 108 m, and 0.44 to 0.88 farther away.** Far from the well the drawdown has only just begun, and
  the effect of the water that drains late is still there. The difference is about 2 cm. The open circles are observation wells in three other
  directions (not included in the ratios).
- **Cape Cod (`test`) gives a smaller drawdown the closer the observation well is.** The difference is largest at the observation well 6 m away
  that measures the water pressure at the same depth as the intake of the well (0.63). ENCflow does not represent the flow that converges on the
  intake from above and below as well. The three-dimensional model of the source fits the records with the same K and Sy, so the values of K and Sy
  are not the cause of the difference.
- **With the corrected K (`pen`), the drawdown agrees far from the well and is too small near it.** The ratio is 0.88 to 1.12 at the 6 wells
  farther away than 3.5 times the thickness, and 0.56 to 0.74 at the 6 wells closer than that. With the apparent K (`test`), it is the other way
  round: the drawdown agrees near the well.
- **The effect of a well that reaches only part of the aquifer is not always limited to its vicinity.** It is said to reach up to 2 times the
  thickness when the conductivity is the same horizontally and vertically, and up to 8 times when the horizontal one is 16 times as large. For
  Grand Island, this ratio was estimated at about 16 (Jacob 1963).

### Drawdown over time

![Drawdown over time at observation wells at different distances, for the three tests](figs/time.svg)

![Calculated ÷ measured over time, for all the observation wells](figs/ratio.svg)

Table 5. Mean ratio over time (`test`). Times are counted from the start of pumping.

| Test | Distance | 1–3 hours | 3–6 hours | 6–12 hours | 12–24 hours | 1–2 days | 2–4 days | 4–8 days | 8–18 days |
|---|---|---|---|---|---|---|---|---|---|
| Wichita | 0.5–2 b | – | – | – | 0.79 | 0.84 | 0.89 | 0.94 | 1.01 |
| Wichita | 2 b or more | – | – | – | 0.68 | 0.76 | 0.82 | 0.90 | 1.00 |
| Grand Island | less than 0.5 b | 0.72 | 0.78 | 0.82 | 0.87 | 0.94 | – | – | – |
| Grand Island | 0.5–2 b | 0.39 | 0.57 | 0.70 | 0.80 | 0.91 | – | – | – |
| Grand Island | 2 b or more | 0.03 | 0.08 | 0.23 | 0.39 | 0.68 | – | – | – |
| Cape Cod | less than 0.5 b | 0.63 | 0.67 | 0.68 | 0.70 | 0.73 | 0.76 | – | – |
| Cape Cod | 0.5–2 b | 0.70 | 0.80 | 0.85 | 0.88 | 0.91 | 0.94 | – | – |

- **At the beginning of pumping, the drawdown is too small.** The sand above the lowered water table does not lose all its water at once. At
  Grand Island, the apparent specific yield, found from the volume over which the water table went down and the amount pumped, grows from 9 % at
  6 hours to 16 % at 24 hours and 20 % at 48 hours (Wenzel 1936). In the calculation, 22 % drains from the start, so the water level goes down
  only a little.
- **The difference shrinks with time.** It shrinks first close to the well, and takes longer the farther away the observation well is. How many days
  it takes also depends on the aquifer. At distances of 0.5 to 2 b, the mean from 1 to 2 days is 0.84 to 0.91, but at Wichita it takes about 8
  days until the ratio reaches 0.9 at all 6 observation wells.
- **The source points out the same thing.** The report on Cape Cod writes that the common assumption of water draining at once leads to large
  differences between measured and calculated drawdown at intermediate times (1 to 1000 minutes in this test; Moench et al. 2001).

### Recovery after the pump is stopped

![Pumping and recovery, and the effect of the specific yield, at Grand Island](figs/recovery.svg)

Table 6. Ratio of the drawdown remaining after the pump was stopped (Grand Island; (a) in the figure).

| Distance from the well | `test`, after 1 hour | after 6 hours | after 12 hours | after 24 hours | `pen`, after 24 hours |
|---|---|---|---|---|---|
| 8 m | 1.19 | 1.22 | 1.30 | 1.41 | 0.76 |
| 35 m | 1.09 | 1.19 | 1.25 | 1.39 | 0.77 |
| 70 m | 1.03 | 1.20 | 1.28 | 1.38 | 0.80 |
| 131 m | 0.92 | 1.05 | 1.21 | 1.29 | 0.89 |
| 184 m | 0.85 | 0.90 | 1.03 | 1.15 | 1.00 |

- **The measured water level recovers faster.** From this record, Jacob (1963) estimated the storage coefficient during the recovery (which
  corresponds to Sy here) at 1/1.29 of that during pumping. The rising water table traps air bubbles, for example, so that less water goes in than
  drained out. Sy of ENCflow is the same for a falling and a rising water table.
- **The value of K matters as well.** With `pen`, where K is larger, the recovery is faster, and the ratio after 1 day is 0.76 to 1.00.

### Water level in the pumped well

Table 7. Drawdown in the pumped well at the end of pumping (`test`). "Corrected" is the drawdown corrected to the radius of the real well with the
formula above.

| Test | Well | Radius of the well | Well cell | Corrected | Measured | Corrected ÷ measured |
|---|---|---|---|---|---|---|
| Wichita | reaches the bottom | 0.36 m | 2.74 m | 4.55 m | 4.57 m | 1.00 |
| Grand Island | reaches the upper 35 % | 0.30 m | 1.79 m | 2.47 m | 6.10 m | 0.41 |
| Cape Cod | takes water from 4 to 18 m below the water table | 0.10 m | 0.29 m | 0.43 m | 1.33 m | 0.33 |

- **The drawdown of the well cell is 0.2 to 0.6 times that of the real well.** Do not read it as the water level in the well.
- **For the well that reaches the bottom, the corrected value agrees with the measurement.**
- **For the wells that reach only part of the aquifer, even the corrected value is too small.** At Grand Island, the loss where the water passes
  the holes in the wall of the well was large too. The level inside the well is reported to have been about 3 m lower than just outside it
  (Wenzel 1942).

### K and Sy found in other ways

The ratios are in the rows `other` of Table 4.

- **Wichita**: K from the laboratory tests is 0.43 times that from the analysis of the pumping test. The drawdown is 1.7 to 2.4 times the measured
  one, and the well cell runs dry after 114 hours. From then on only the water that flows in from around the well can be pumped, and the amount
  pumped in 18 days is 90 % of the given pumping rate. By the formula above, a well with the real radius would run dry after about 2 hours. In the
  real test, the same rate was pumped for 19 days.
- **Grand Island**: K from the laboratory tests is 1.2 times that from the analysis of the pumping test (`test`). The drawdown is 10 to 20 %
  smaller than with `test`.
- **Cape Cod**: K from the flowmeter is 1.04 times as large, and the results are almost the same.

## Sensitivity: the specific yield and the grid spacing

### Specific yield

Table 8. Ratio with different values of the specific yield (Grand Island; mean of the 8 wells at 18 to 184 m, of 6 wells after 3 hours). K is that of
`test`.

| Since the start of pumping | Sy = 0.092 | Sy = 0.161 | Sy = 0.217 (`test`) |
|---|---|---|---|
| 3 hours | 0.74 | 0.40 | 0.29 |
| 6 hours | 0.81 | 0.43 | 0.31 |
| 12 hours | 1.13 | 0.64 | 0.47 |
| 24 hours | 1.44 | 0.94 | 0.73 |
| 48 hours | 1.52 | 1.10 | 0.91 |

0.092 and 0.161 are the apparent specific yields that Wenzel (1936) found for 6 and 24 hours. No single Sy fits all the times ((b) in the figure
above). **Choose it to suit the length of time you want to look at.**

### Grid spacing

![Effect of the grid spacing, compared with the theory](figs/grid.svg)

Table 9. Drawdown with different grid spacings (`test` at Grand Island). The four columns on the right are calculated ÷ theory for the cell 80 m from the
well.

| Grid spacing | Drawdown of the well cell (after 47 hours) | After 3 hours | After 8 hours | After 24 hours | After 47 hours |
|---|---|---|---|---|---|
| 5 m | 2.06 m | 0.99 | 0.99 | 1.00 | 1.00 |
| 10 m | 1.78 m | 0.97 | 0.99 | 0.99 | 1.00 |
| 20 m | 1.51 m | 0.94 | 0.97 | 0.99 | 0.99 |
| 40 m | 1.23 m | 1.08 | 0.90 | 0.97 | 0.99 |
| 80 m | 0.94 m | 1.15 | 0.74 | 0.87 | 0.95 |

- **After 2 days, even cells of 80 m give a drawdown only 5 to 7 % smaller than the theory** (80 to 240 m from the well).
- **At the beginning of pumping, the coarser the grid, the larger the error.** With cells of 80 m, the drawdown falls to 0.74 times the theory after 7
  to 8 hours, and it takes about 29 hours to come back to 0.9 times. To look at changes shorter than a day, use cells of a quarter of the distance
  you want to look at or smaller (here, cells of 20 m are off by 6 % after 3 hours).
- **The drawdown of the well cell changes by a factor of more than 2 with the grid spacing.** This is because it corresponds to the level in a well of
  radius 0.163 Δx. Plotted at that radius, it falls almost on the line of the theory in (a) of the figure for every grid spacing.

## Choosing K and Sy

Table 10. What you want to see, and how to choose K and Sy.

| What you want to see | K | Sy |
|---|---|---|
| Groundwater over a wide area, water levels away from the well | Value from a pumping test in a well that reaches the bottom. From a well that reaches only part of the aquifer, the value corrected for that | Share of water that drains over a long time (0.2 to 0.3 for the three aquifers of sand and gravel) |
| Drawdown near a well that reaches only part of the aquifer | Uncorrected value from a test in the same well | the same |
| Changes over the first hours to days of pumping | as in the two rows above | A smaller value (at Grand Island, 0.09 for 6 hours, 0.16 for 24 hours and 0.20 for 48 hours) |

- **Do not leave the defaults as they are.** The default of `gw_ksh_mmh` (360 mm/h) is meant for the soil on hillslopes. K of the three aquifers is 5 to
  27 times as large. The default of the soil depth `sd0` (1 m) is too thin for an aquifer as well.
- **Without a pumping test, give K a range.** In this example, K from laboratory tests and a flowmeter was 0.43 to 1.2 times that from the analysis
  of the pumping tests. Run the calculation with twice and with half the K as well, and look at the range of the results.
- **Check with the water level in the real well whether it can pump the planned amount.** The real well can run dry even when the well cell does not
  (`other` at Wichita). Correct the level with the formula in "Setup of the calculation", and leave a further margin when the well reaches only part
  of the aquifer.

## What this model cannot represent, and the limits of accuracy

- **The comparison covers a limited range.** It is only one well pumped for 2 to 18 days in unconfined aquifers of sand and gravel. Several wells and
  changes over seasons or years are not compared. In aquifers that let less water through, the water drains more slowly, so the difference at the
  beginning of pumping is expected to be larger (Moench et al. 2001).
- **Water that drains late is not represented.** For the first one to several days of pumping, the drawdown is too small.
- **The fast response of the water pressure is not represented either.** The drawdown in the first few minutes comes from the slight expansion of the
  water and compression of the sand (elastic storage).
- **Vertical flow is not represented.** When the well reaches only part of the aquifer, the drawdown near it is too small. This is noticeable up to half
  the thickness of the saturated zone at Cape Cod, and beyond 2 times the thickness with the corrected K at Grand Island. Differences of the water
  pressure with depth do not appear either.
- **The diameter of the well, the section it takes water from, and the well loss are not represented.**
- **Sy is the same for a rising and a falling water table.** The recovery after the pump is stopped comes out too slow.
- **Confined aquifers (covered by a layer that keeps water out) are outside the scope.**
- **The aquifer is taken as uniform, without groundwater flow before the pumping.** At Wichita, the measured drawdown at the same distance differs by 6 to
  7 % between the upstream and the downstream side.

## Source and terms of use of the data

The values in `data_usgs/` were copied from tables in reports of the USGS. Works of the USGS are in the public domain in the United States
([explanation by the USGS](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)). The units are those of the sources
(ft, minutes).

Table 11. Data files. The heads of the files give the sources and explain the columns (in Japanese).

| File | Content | Source |
|---|---|---|
| `wichita.csv` | daily drawdown in 6 observation wells | WSP 887, table on page 144 |
| `grand_island.csv` | record of pumping and recovery in 13 observation wells | WSP 887, records on pages 151–155 and 176 |
| `grand_island_48h.csv` | drawdown at the end of pumping (4 lines of wells) | WSP 679-A, table 9 |
| `cape_cod.csv` | record of 20 observation wells and the pumped well | PP 1629, table A of appendix II |
| `wells.csv` | positions of the observation wells and the sections where they measure the pressure | WSP 887, table 3 of WSP 679-A, table 2 of PP 1629 |
| `pumped_wells.csv` | radius and drawdown of the pumped wells | WSP 887, tables on pages 149–150; PP 1629 |

- **Values corrected**: two values that look like misprints were corrected. The value of well 2N at Wichita on day 17 is printed as 5.56 ft, but was taken
  as 4.56 ft from the days before and after (4.53 ft and 4.58 ft). The time 1:19 p.m. on July 30 for well 5 at Grand Island was taken as 2:19 p.m. from
  the order of the times before and after it.
- **Values left out**: those before pumping (all 0) and the first 7 points of the pumped well at Cape Cod (not used in the analysis of the source either).
- **Two observation wells at Cape Cod (F385-032 and F376-037)**: after about 1000 minutes, their drawdown is 3 to 9 mm smaller. The source puts this down
  to the pumped water, which was led to a pit nearby and seeped into the ground there. The values were not corrected.

## References

- Wenzel, L. K. (1936): The Thiem method for determining permeability of water-bearing materials and its application to the determination of
  specific yield. *U.S. Geological Survey Water-Supply Paper* 679-A. https://pubs.usgs.gov/wsp/0679a/report.pdf
- Wenzel, L. K. (1942): Methods for determining permeability of water-bearing materials, with special reference to discharging-well methods.
  *U.S. Geological Survey Water-Supply Paper* 887. https://pubs.usgs.gov/wsp/0887/report.pdf
- Jacob, C. E. (1963): Determining the permeability of water-table aquifers (pages 245–271), Correction of drawdowns caused by a pumped well tapping
  less than the full thickness of an aquifer (pages 272–282), and The recovery method for determining the coefficient of transmissibility
  (pages 283–292). In: Bentall, R. (comp.), Methods of determining permeability, transmissibility and drawdown. *U.S. Geological Survey Water-Supply
  Paper* 1536-I. https://pubs.usgs.gov/wsp/1536i/report.pdf
- Moench, A. F., Garabedian, S. P. and LeBlanc, D. R. (2001): Estimation of hydraulic parameters from an unconfined aquifer test conducted in a
  glacial outwash deposit, Cape Cod, Massachusetts. *U.S. Geological Survey Professional Paper* 1629. https://doi.org/10.3133/pp1629
- Johnson, A. I. (1967): Specific yield — compilation of specific yields for various materials. *U.S. Geological Survey Water-Supply Paper* 1662-D.
  https://pubs.usgs.gov/wsp/1662d/report.pdf
- Hess, K. M., Wolf, S. H. and Celia, M. A. (1992): Large-scale natural gradient tracer test in sand and gravel, Cape Cod, Massachusetts,
  3. Hydraulic conductivity variability and calculated macrodispersivities. *Water Resour. Res.*, 28(8), 2011–2027. (Its text has not been read; the
  value is taken from Moench et al. 2001.)
- Theis, C. V. (1935): The relation between the lowering of the piezometric surface and the rate and duration of discharge of a well using
  ground-water storage. *Trans. Am. Geophys. Union*, 16, 519–524. (Its text has not been read; the formula is taken from Wenzel 1942 and Jacob 1963.)

## Related documents

- [Groundwater: well pumping](../../../docs/en/users_guide/gwflow.md#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump) (settings,
  how to read the water level in the well cell, limits)
- [Groundwater models explained](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) (equation of the lateral flow,
  derivation of the level in the well cell)
- [Verification case test/pump](../../../test/pump/en/README.md) (checks the amount by which the storage goes down with pumping)
- [Verification case test/gwlateral](../../../test/gwlateral/en/README.md) (checks the lateral flow against theory)
- [Example qanat](../../qanat/en/README.md) (pumping wells reduce the outflow of a qanat)
- [List of the examples](../../README.en.md)
