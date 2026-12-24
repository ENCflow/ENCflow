# culvert_flume — discharge and headwater of a box culvert, compared with flume experiments

English mirror of [examples/culvert_flume/README.md](../README.md).

This example compares the discharge law of a box culvert under a road embankment (`&list_struct_culvert`) with flume experiments.
The University of Texas at Austin measured the relation between discharge and headwater on 1:6 models of a culvert 10 ft wide and
6 ft high (3.0 m × 1.8 m). There are six inlet shapes and 223 measurements, 198 of which are used for the comparison.

The comparison covers the discharge at a given headwater and the headwater needed for a given discharge. Outside the range of the
experiments (deeper submergence, long barrels, high tailwater), the results are compared with the discharge coefficients in a manual
of the U.S. Geological Survey (USGS). Blockage by sediment or driftwood, flow over the road and the flow inside the barrel are not
compared.

**Summary of the results**:

- **When the inlet is not submerged, the calculated discharge is somewhat low.** For the vertical headwall with parallel wingwalls,
  the discharge at the same headwater is 6 % lower than measured. For the other shapes it is 3 to 14 % lower, except for the 30°
  skew, where it is 6 % higher. ENCflow takes the discharge from the water level of the cell in front of the inlet. The flow speeds
  up there, so this level is lower than the headwater, and the discharge comes out low.
- **When the inlet is deeply submerged, the calculated discharge is too high.** Above a headwater of 1.5 times the barrel height, it
  is 11 % too high for the vertical headwall with parallel wingwalls and 20 % too high for the 3:1 mitred headwall, and the headwater
  comes out 0.15 to 0.26 barrel heights too low. Flooding upstream is therefore underestimated. For the vertical headwall without
  wingwalls, the mean difference in this range is 0 %. In a short culvert, the flow contracted at the inlet sets the discharge, and
  the discharge law of ENCflow has no formula for this state.
- **With the entrance loss coefficient from a design table, the difference is smaller.** With the value 0.7 for parallel wingwalls
  (the default is 0.5), the mean difference from the measurements for the vertical headwall stays within −6 to +5 % in every range of
  headwater.
- **With deeper submergence the difference grows, and for long barrels it has the opposite sign.** Compared with the USGS
  coefficients at a headwater of 3 to 5 barrel heights, the discharge is 19 to 25 % higher for a short barrel and 6 to 10 % lower for
  a barrel 30 heights long.
- **With a large time step, the discharge drops without a warning.** The volume moved in one time step has a cap. In this flume, a
  time step of 0.1 s instead of 0.04 s raises the headwater by up to 0.23 barrel heights. [Sensitivity](#sensitivity) gives a rule for
  the time step at which the cap does not act.

**Contents**

- [Experiments and data](#experiments-and-data)
- [Setup of the calculation](#setup-of-the-calculation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Choosing the coefficients](#choosing-the-coefficients)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Experiments and data

![Section and plan of the calculated flume, and the six inlet shapes of the experiments](figs/setup.svg)

The experiments used an outdoor rectangular channel (5 ft wide, 110 ft long, with a nearly horizontal bed) and painted wooden models
(Charbeneau et al. 2004). The model is a single box culvert, 5/3 ft (0.508 m) wide and 1 ft (0.305 m) high.

- **Discharge**: measured with a sharp-crested weir downstream. Its difference from the discharge measured with a tank has a standard
  deviation of 2 %. Readings were taken at least 30 minutes after a change of discharge.
- **Headwater**: the mean depth from six Pitot tubes 5 ft and 9 ft upstream of the inlet, plus the velocity head. This example calls
  it HW and gives it divided by the barrel height D.
- **State of flow**: in all measurements, the inlet shape and the headwater alone set the discharge (inlet control).

Table 1. Inlet shapes. Beside the wingwalls there are embankment slopes (3:1 or 6:1) of the same length as the wingwalls.

| Inlet shape | Above the opening | Wingwalls | Barrel length | Points compared | Range of HW/D |
|---|---|---|---|---|---|
| Vertical headwall (no wingwalls) | vertical wall | none | not stated | 18 | 0.84–2.07 |
| Vertical headwall (parallel wingwalls) | vertical wall | parallel to the flow, 3 ft | 1 ft | 52 | 0.42–1.88 |
| 3:1 mitred headwall | 3:1 slope | parallel to the flow, 3 ft | 3 ft | 43 | 0.38–1.98 |
| 6:1 mitred headwall | low curb | parallel to the flow, 6 ft | not stated | 27 | 0.58–1.31 |
| 6:1 mitred headwall (15° flare) | low curb | flared by 15°, 6 ft | not stated | 24 | 0.49–1.23 |
| 3:1 mitred headwall (30° skew) | 3:1 slope | parallel, 3 ft (the whole model at 30° to the channel) | 3 ft | 34 | 0.37–1.36 |

The first row is from Figure 4.13 of the 2002 report (Charbeneau et al. 2002), the others from the tables in the appendix of the 2004
report. Some of the measurements are treated separately.

- **For the vertical headwall with parallel wingwalls, the comparison uses the 52 points of July and August 2003.** In the 15 points
  of May, the headwater is 5 to 22 % lower than in July and August at the same discharge, and 8 points exceed the theoretical limit
  (the discharge without loss or contraction), by a factor of up to 1.33. The report gives no explanation. The 9 points of June are 1
  to 8 % lower. Both groups are shown in the figure.
- **One point of the 6:1 mitred headwall (15° flare) is left out.** It was measured on 3 August 2004, with a depth of 0.472 ft at
  0.474 ft³/s. Its discharge is only 0.32 times that of the curve in the report.
- **At the 3:1 mitred headwall, a vortex forms under deep submergence.** The measurements with and without a plate that stops the
  vortex are both used. The plate changes the headwater by −0.05 to +0.12 barrel heights.
- The effect of the safety grate (pipe runners) at the inlet is not examined. The values without the grate are used.

## Setup of the calculation

| Item | Value |
|---|---|
| Flume | 1.524 m wide, horizontal bed. Only 6.1 m upstream and 3.0 m downstream of the culvert are calculated |
| Grid | 19 × 3 cells, 0.508 m wide (the width of the opening) |
| Time step | 0.04 s |
| Discharge | raised in steps of 120 s at the upstream end: 32 steps from 0.01 to 0.32 m³/s and 8 more up to 0.64 m³/s |
| Downstream end | an empty drain (`stage_eta = -999`). The outlet of the culvert is not submerged |
| Embankment | a column of raised cells (no overflow) |
| Culvert | 0.508 m wide, 0.305 m high, 0.305 m long. The weir coefficient 0.35 and the entrance loss coefficient 0.5 are the defaults |
| Roughness coefficient | 0.0125 in the barrel and in the flume |

- The mean over the last 30 seconds of a step is the value for that discharge. In the steps of 0.03 m³/s and more, the discharge of the
  culvert differs from the inflow by 0.6 % at most. There are two exceptions. The fine grid `free_g9` takes long to calculate and has
  steps of 60 seconds, and its discharge is up to 10 % below the inflow in the steps of low discharge. For the long barrel
  (`free_long`), it is 4 % below the inflow in the step of the highest discharge. All cases are compared with the measurements by the
  discharge of the culvert. Steps of 60 seconds change the discharge at the same headwater by 1.5 % at most (a trial with the base
  grid).
- The calculation does not distinguish the inlet shapes: all of them are compared with the same coefficients. Only the barrel length
  is changed to 3 ft (0.914 m) for the 3:1 and 6:1 shapes (`free_l3`).
- With a flume as long as in the experiments (72 ft upstream, 37 ft downstream), the headwater changes by 0.0001 barrel heights.
- The roughness coefficient is the value of an indoor concrete channel of the same laboratory, given in the 2002 report. The reports
  give no value for the wooden models. In a barrel 1 ft long, the friction loss is 4 % of the entrance loss and has little effect.

The discharge of the culvert follows from the water level $`h`$ of the cell in front of the inlet (the reference cell). The level is
measured from the bottom of the barrel, and this is the form for an outlet that is not submerged
([explanation](../../../docs/en/users_guide/hydraulics.md#2-culverts-sluices)).

```math
Q_w = C B \sqrt{2g}\,h^{3/2},\qquad
Q_p = BD\sqrt{\frac{2g}{1 + c_e + f_L}\left(h - \frac{d_c + D}{2}\right)}
```

While $`h`$ is below the barrel height $`D`$, the discharge is $`Q_w`$, a flow with a free surface (a weir). From $`D`$ on, it is the
smaller of $`Q_w`$ and $`Q_p`$, the discharge of a full barrel. $`B`$ is the barrel width, $`C`$ the weir coefficient (`culv_cw`),
$`c_e`$ the entrance loss coefficient (`culv_ce`), $`f_L`$ the friction loss of the barrel and $`d_c`$ the critical depth (at most
$`D`$).

In every case, the target discharge in the discharge ledger agrees with these formulas (or with the cap described under
[Sensitivity](#sensitivity), where it acts) to a relative difference of 1e-7. The differences from the measurements below come from the
form and the coefficients of the formulas and from the level of the reference cell.

## How to run

```bash
cd examples/culvert_flume
make              # link to the executable, input and settings (make_init.py)
make run          # the base case free (about 20 s)
make -j4 sens     # the 9 cases for the sensitivity and other comparisons (about 1 min, four at a time)
make figs         # figures (Japanese and English) and tables (English)
```

The grid is small, so each case runs on one thread. The results go to `result_<case>/` and the screen output to `Screen_<case>.log`.
The discharge is in `result_<case>/structures/culvert0001.csv` and the depths are in `result_<case>/probes/`. `plot_results.py` uses
only the cases that have finished.

## Results

The numbers are copied from the tables that `plot_results.py` prints. The discharge is given as $`Q^* = Q/(BD\sqrt{gD})`$, that is,
divided by the size of the barrel.

- **Difference of discharge**: calculated discharge ÷ measured discharge − 1 at the same headwater. Positive values mean that the
  calculation passes more water.
- **Difference of headwater**: calculated HW − measured HW at the same discharge, divided by the barrel height. Positive values mean
  that the calculated headwater is higher.

### Vertical headwall (parallel wingwalls)

![Vertical headwall with parallel wingwalls: discharge against headwater, and the difference of discharge at the same headwater](figs/rating.svg)

Table 2. Difference from the measurements (means over ranges of headwater). 0.5 and 0.7 are the entrance loss coefficients.

| HW/D | Points | Discharge: 0.5 (default) | Discharge: 0.7 | Headwater: 0.5 (default) | Headwater: 0.7 |
|---|---|---|---|---|---|
| below 1 | 19 | −6 % | −6 % | +0.03 | +0.03 |
| 1–1.25 | 8 | −3 % | −6 % | +0.03 | +0.06 |
| 1.25–1.5 | 10 | +4 % | −2 % | −0.04 | +0.02 |
| 1.5–1.88 | 15 | +11 % | +5 % | −0.15 | −0.07 |

- **Without submergence, the difference comes from the level of the reference cell.** The weir coefficient that fits the measurements
  is 0.352, almost the same as the default 0.35. The level of the reference cell, however, is about 5 % lower than the specific energy
  upstream because the flow speeds up, and the discharge falls with the power 1.5 of the level.
- **The deeper the submergence, the more the discharge is overestimated.** The sign changes near a headwater of 1.25 barrel heights,
  and at 1.88 the discharge is 15 % too high. The reason is given below in
  [Why the discharge is too high under deep submergence](#why-the-discharge-is-too-high-under-deep-submergence).
- **The entrance loss coefficient 0.7 acts only when the inlet is submerged.** The formula for an unsubmerged inlet does not contain
  it.
- At full size (1.8 m high), 0.15 barrel heights are 0.28 m.

### Inlet shapes

![Discharge against headwater for the six inlet shapes. The numbers are the mean differences of discharge in each range of headwater](figs/shapes.svg)

Table 3. Difference of discharge for each inlet shape (default coefficients, means over ranges of headwater). "–" marks ranges without
measurements.

| Inlet shape | HW/D below 1 | 1–1.25 | 1.25–1.5 | 1.5 and above |
|---|---|---|---|---|
| Vertical headwall (no wingwalls) | −14 % | −9 % | −6 % | 0 % |
| Vertical headwall (parallel wingwalls) | −6 % | −3 % | +4 % | +11 % |
| 3:1 mitred headwall | −3 % | −2 % | +9 % | +20 % |
| 6:1 mitred headwall | −4 % | −2 % | 0 % (1 point) | – |
| 6:1 mitred headwall (15° flare) | −6 % | −7 % | – | – |
| 3:1 mitred headwall (30° skew) | +6 % | +11 % | +18 % | – |

- **The measured discharge depends strongly on the inlet shape.** At the same headwater, the vertical headwall without wingwalls passes
  the most water and the 30° skew the least. The calculation uses the same coefficients for all shapes, so the effect of the shape
  appears directly in the difference.
- **For the skewed inlet, the discharge is too high even without submergence.** The weir coefficient that fits the measurements is
  0.31, lower than the default 0.35.
- **The difference is largest for the 3:1 mitred headwall under deep submergence.** The headwater comes out 0.26 barrel heights too low
  on average.

### Why the discharge is too high under deep submergence

When a short culvert with a horizontal bed is deeply submerged, the flow separates at the upper edge of the opening and contracts, and
it runs through the barrel with a free surface. The contracted section sets the discharge, so the length of the barrel and the tailwater
have no effect. This is inlet control. The report describes the discharge in this state with the following formula.

```math
Q^* = C_d\sqrt{2\left(\frac{HW}{D} - C_c\right)}
```

For the vertical headwall with parallel wingwalls, $`C_d`$ = 0.571 and $`C_c`$ = 0.624. $`Q_p`$ of ENCflow is the formula for a full
barrel. Under deep submergence it has the same form, with $`C_d`$ = 0.81 and $`C_c`$ = 1 (default coefficients, 1 ft long). The higher
the headwater, the less the difference in $`C_c`$ matters, and the calculation with its larger $`C_d`$ passes more water.

### Deeper submergence, long barrels and submerged outlets

![Comparison with the coefficients of the USGS manual: outlet not submerged, and tailwater raised](figs/usgs.svg)

The USGS manual (Bodhaine 1968) divides the flow through culverts into six types and tabulates discharge coefficients determined in
laboratory experiments. The values compared here are calculated with the formulas and coefficients of the manual. They are not
measurements.

Table 4. Difference from the discharge calculated with the USGS coefficients (calculated ÷ USGS − 1, at the same depth upstream).

| Culvert, and the entrance loss coefficient of the calculation | Depth upstream 1.5 D | 2 D | 3 D | 4 D | 5 D |
|---|---|---|---|---|---|
| Short barrel (inlet control), no wingwalls, 0.5 | +2 % | +10 % | +19 % | +20 % | +21 % |
| Short barrel (inlet control), parallel wingwalls, 0.7 | +5 % | +15 % | +23 % | +24 % | +25 % |
| Barrel 30 D long (full), no wingwalls, 0.5 | −24 % | −17 % | −10 % | −8 % | −6 % |

- **The USGS coefficients also agree with the Texas measurements.** At HW/D of 1.5 and more, the measured discharges are higher than
  those with the USGS coefficients by only 2 % on average with parallel wingwalls and 7 % without wingwalls.
- **For a short barrel, the discharge is too high even with the entrance loss coefficient from the design table.** With parallel
  wingwalls, at the discharge for which the USGS coefficients give a headwater of 3 D, the calculated headwater is 2.35 D.
- **For a long barrel, the discharge is too low.** The level at the outlet is treated differently. Under deep submergence, the
  calculation puts it at the top of the barrel and the manual at 0.65 D on average.
- **When the tailwater is above the top of the barrel, the discharge at the same difference of level is 5 to 10 % lower.** The headwater
  comes out 0.02 D too high at 0.10 m³/s and 0.06 to 0.09 D too high at 0.25 m³/s.
- **Inlet control is not limited to short barrels.** According to Figure 15 of the manual, a culvert with a square-edged inlet and a
  horizontal bed is under inlet control up to a length of about 10 barrel heights, and flows full when it is longer. With a bed slope
  above 0.6 %, it is under inlet control even at a length of 35 barrel heights.

## Sensitivity

![Effect of the grid and the terrain on the discharge, and the headwater with a large time step](figs/sens.svg)

Table 5. Difference of discharge from the measurements for the vertical headwall (parallel wingwalls), with changed settings (means over
ranges of headwater).

| Case | Changed setting | HW/D below 1 | 1–1.25 | 1.25–1.5 | 1.5–1.88 |
|---|---|---|---|---|---|
| `free` | base case | −6 % | −3 % | +4 % | +11 % |
| `free_g1` | cells 1.52 m wide (the flume is 1 cell wide) | −2 % | +2 % | +7 % | +14 % |
| `free_g9` | cells 0.17 m wide (the opening is 3 cells wide) | −9 % | −6 % | +1 % | +9 % |
| `free_bank` | embankment slopes beside the wingwalls in the terrain | −9 % | −7 % | +1 % | +9 % |
| `free_ce07` | entrance loss coefficient 0.7 | −6 % | −6 % | −2 % | +5 % |
| `free_dt` | time step 0.1 s | −7 % | −13 % | −10 % | −2 % |

- **The grid and the terrain change the discharge by −5 to +5 %.** They change how far the level of the reference cell drops. The larger
  the cell, the slower the flow in it, and the closer the discharge is to that of the formulas with the headwater.
- **With a large time step, the cap per time step acts.** ENCflow limits the volume moved in one time step to half the volume that would
  level the water on the two sides. With a time step of 0.1 s, the cap acts in the steps of 0.09 m³/s and more, and the discharge at the
  same headwater drops by up to 13 %.

With one cell of area $`A`$ on each side, the cap does not act on a discharge $`Q`$ at a difference of level $`\Delta\eta`$ if the time
step satisfies the following condition.

```math
\Delta t \le \frac{A\,\Delta\eta}{4\,Q}
```

For example, with 10 m cells and a difference of level of 0.5 m, 15 m³/s need a time step of 0.83 s or less. There is no warning when
the cap acts. Calculate $`A\,\Delta\eta/(4\Delta t)`$ from `ref_in` and `ref_out` in the ledger (the levels of the two reference cells)
and check that `Q` is not equal to it. To raise the cap, reduce the time step or use more cells on both sides.

## Choosing the coefficients

Table 6. Entrance loss coefficients from a design table (Texas Department of Transportation), and the coefficients with which ENCflow
gives the discharge of the curves in the reports. The four columns on the right are calculated backwards from the discharge law, with HW
as the level of the reference cell. "–" marks ranges without measurements.

| Inlet shape | Design table | `culv_cw` | `culv_ce` (HW/D 1.25) | `culv_ce` (1.5) | `culv_ce` (1.75) |
|---|---|---|---|---|---|
| Vertical headwall (no wingwalls) | 0.5 | 0.385 | 0.36 | 0.41 | 0.54 |
| Vertical headwall (parallel wingwalls) | 0.7 | 0.352 | 0.74 | 0.84 | 1.02 |
| 3:1 mitred headwall | 0.7 | 0.346 | 0.95 | 1.12 | 1.37 |
| 6:1 mitred headwall | 0.7 | 0.337 | 0.67 | – | – |
| 6:1 mitred headwall (15° flare) | 0.5 | 0.345 | 0.52 | – | – |
| 3:1 mitred headwall (30° skew) | 0.7 | 0.309 | 1.27 | – | – |

- **Start with the design value for the inlet shape.** At a headwater of 1.25 D in Table 6, the design values for the vertical headwalls
  and the 6:1 shapes are close to the values that fit the measurements. Use 0.7 for wingwalls parallel to the flow, 0.5 for wingwalls
  flared by 10 to 25 degrees or no wingwalls, 0.4 for a flare of 30 to 75 degrees, and 0.2 for a rounded or bevelled upper edge.
- **For the 3:1 mitred headwall and the skewed inlet, larger values than the design values fit.** For the skewed inlet, the weir
  coefficient `culv_cw` also has to be lowered to 0.31.
- **No single value fits a short culvert under deep submergence.** The higher the headwater, the larger the value that fits. Choose it for
  the range of headwater that matters. An increased value stands in for inlet control, so it underestimates the discharge when the
  tailwater is above the top of the barrel.
- **Do not increase the entrance loss coefficient for a long culvert.** The discharge of a full barrel is lower than that with the USGS
  coefficients even with the default value.

## What this model cannot represent, and the limits of accuracy

- **There is no formula for deeply submerged flow under inlet control.** For short culverts with a headwater above 1.5 barrel heights,
  the discharge is overestimated and flooding upstream is underestimated.
- **The measurements compared are steady flows in 1:6 models only.** Flows with a changing level, as in a flood, and full-size culverts
  are not compared.
- **Long barrels and submerged outlets are compared with the USGS coefficients, not with measurements.** The errors of the experiments
  behind the coefficients are not included.
- **Only a single box culvert with a horizontal bed is compared.** Sloping barrels, circular pipes and several barrels side by side are
  not checked.
- **Vortices and the intake of air at the inlet are not treated.** With and without a vortex, the measured headwater differs by up to
  0.12 barrel heights.
- **The calculation solves the flow only in the flume on the two sides of the culvert.** The culvert takes the discharge from the levels
  of the cells on both sides and moves the water. It does not give the depth and velocity in the barrel or the momentum of the jet at the
  outlet.

## Sources and terms of use of the data

- `data_texas/tables_a1_a5.csv`: the 205 points of Tables A.1 to A.5 in Appendix A of the 2004 report. Values and units are as printed.
- `data_texas/fig413_2002.csv`: the 18 points of single-barrel culverts in Figure 4.13 of the 2002 report. The report has no table of
  them, so they were read from the coordinates of the points in the figure.

Both reports were prepared by the Center for Transportation Research, The University of Texas at Austin, for the Texas Department of
Transportation in cooperation with the Federal Highway Administration, and are published on the web. Their documentation pages state that
there are no restrictions on distribution. The Center holds the copyright, and this example contains only the numbers from the tables and
the figure. The USGS manual is a publication of the U.S. government; its coefficients are in `plot_results.py`.

## References

- Bodhaine, G. L. (1968): Measurement of peak discharge at culverts by indirect methods. *Techniques of Water-Resources
  Investigations of the United States Geological Survey*, Book 3, Chapter A3. https://pubs.usgs.gov/twri/twri3-a3/
- Charbeneau, R. J., Henderson, A. D., Murdock, R. C. and Sherman, L. C. (2002): Hydraulics of channel expansions leading to
  low-head culverts. Research Report 2109-1 (FHWA/TX-03/2109-1), Center for Transportation Research, The University of Texas at
  Austin. https://library.ctr.utexas.edu/ctr-publications/2109-1.pdf
- Charbeneau, R. J., Benson, K. S. and Trub, J. D. (2004): Evaluation of hydraulic effects of culvert safety end treatments.
  Technical Report 0-2109-2 (FHWA/TX-06/0-2109-2), Center for Transportation Research, The University of Texas at Austin.
  https://library.ctr.utexas.edu/ctr-publications/0-2109-2.pdf
- Texas Department of Transportation: *Hydraulic Design Manual*, Chapter 8, Section 3, Energy Balance at Inlet, Table 8-5
  (Entrance Loss Coefficients). https://www.txdot.gov/manuals/des/hyd/chapter-8--culverts/section-3--hydraulic-operation-of-culverts/energy-balance-at-inlet.html
  (accessed 24 December 2026; the table follows Table 4-1 of AASHTO, *Highway Drainage Manual Guidelines*, 4th ed.)

## Related documents

- [Structures: culverts](../../../docs/en/users_guide/structure.md#culverts-list_struct_culvert) (settings, output, what is not possible)
- [Explanation: the discharge law of culverts](../../../docs/en/users_guide/hydraulics.md#2-culverts-sluices)
  (formulas and the basis of the coefficients)
- [Verification case test/culvert](../../../test/culvert/en/README.md) (test that the discharge law is calculated as written)
- [List of the examples](../../README.en.md)
