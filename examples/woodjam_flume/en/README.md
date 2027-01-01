# woodjam_flume — backwater rise caused by a driftwood jam, compared with flume experiments

English mirror of [examples/woodjam_flume/README.md](../README.md).

When driftwood in a river collects at a bridge or a rack, the jam obstructs the flow and the water level upstream goes up (backwater
rise). ENCflow treats the jam as a resistance to the flow (`&list_driftwood`). This example compares the rise set by that resistance
with flume experiments at the Swiss Federal Institute of Technology in Zurich (ETH Zurich).

The experiments were made in flumes at the scales 1/30 and 1/6, and are of the two kinds below. In both, the wood blocks the full width of
the flume.

- **Jams packed as a box**: the wood is packed in the shape of a box, higher than the water. There are 548 tests; in 214 of them, branches
  and leaves are mixed with the logs.
- **Jams formed by arriving wood**: the wood is sent down the flume little by little and collects in front of a rack. There are 41 points; 11
  of them have branches and leaves.

Whether the wood is captured, water passing beside a jam, and scour around it are not compared.

**Summary of the results**:

- **The default coefficients fit jams formed by wood that arrives together with branches and leaves.** Calculated ÷ measured is 0.86 to 1.21.
  However, this rests on only 11 points from 2 experiments. For jams of logs only, without branches and leaves, the calculated rise is too high
  (a median of 1.75 over 30 points).
- **For jams packed as a box, the rise with the default coefficients is too low.** The median of calculated ÷ measured is 0.80 for logs only
  and 0.34 with branches and leaves.
- **Jams packed as a box need a larger drag coefficient.** With the measured packing ratio and a drag coefficient of 1.7 for logs only, or
  1.7 × (1 + 35 × share of branches and leaves) with branches and leaves, the medians are 0.98 and 0.99. In both cases, 89 % of the tests are
  within ±30 %.
- **The rise differs several times over with the way the jam forms and the share of branches and leaves.** In an estimate for the same amount
  of logs in a river 3 m deep, it ranges from 0.6 m to 5.8 m ([Choosing the coefficients](#choosing-the-coefficients)).
- **The measurements scatter as well.** When a box is packed again under the same conditions, the rise differs by a standard deviation of 13 %,
  and by a factor of up to 1.76.
- **Take care when you set the amount of wood from the dimensions of a jam.** When a cell is as wide as the jam is long, or wider, including the
  wood stacked above the water makes the rise 1.5 to 1.9 times as large on average. With only the wood below the water surface, the difference
  is 3 to 5 % on average.

**Contents**

- [Experiments and data](#experiments-and-data)
- [Setup of the calculation](#setup-of-the-calculation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity: the grid and the placement of the wood](#sensitivity-the-grid-and-the-placement-of-the-wood)
- [Choosing the coefficients](#choosing-the-coefficients)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Experiments and data

![Section of the calculated flume, and how the tests are arranged](figs/setup.svg)

Both kinds of experiments are those of Schalko (2018).

### Jams packed as a box

The values are published on [Zenodo](https://zenodo.org/records/2640932). Two rows of vertical bars (racks) stand across the flume, and logs
without branches are packed between them in the shape of a box. The jam fills the full width of the flume and is high enough not to be
overtopped (about 0.4 m at the scale 1/30). The procedure is as follows.

1. Let water flow without the jam and measure the depth h₀.
2. Pack the wood between the racks.
3. Let the same discharge flow and measure the depth h upstream of the jam. The rise is Δh = h − h₀.
4. Repeat with another discharge or depth. The tests with one jam (mostly 4 to 9) are called a series.

Table 1. Range of the tests with jams packed as a box.

| Flume | Wood | Number of tests | h₀ (m) | Froude number F₀ | Length LA (m) | Diameter d (mm) | Bulk factor a | Branches and leaves FM |
|---|---|---|---|---|---|---|---|---|
| Scale 1/30 (0.4 m wide) | logs only | 286 | 0.05–0.15 | 0.19–1.40 | 0.05–0.20 | 2.3–15 | 2.35–5.89 | – |
| Scale 1/30 (0.4 m wide) | with branches and leaves | 124 | 0.05–0.10 | 0.19–1.39 | 0.10–0.20 | 7–13 | 2.50–4.33 | 2.2–7.9 % |
| Scale 1/6 (1.5 m wide) | logs only | 48 | 0.18–0.44 | 0.23–0.27 | 0.50 | 35–65 | 2.75–4.27 | – |
| Scale 1/6 (1.5 m wide) | with branches and leaves | 90 | 0.18–0.44 | 0.23–0.27 | 0.50 | 35–65 | 2.75–4.27 | 2.5–16.8 % |

- **Froude number F₀**: the value of the flow before the wood was added (velocity ÷ √(gravitational acceleration × h₀)).
- **Bulk factor a**: apparent volume of the jam ÷ solid volume of the logs. The smaller it is, the denser the packing. Its inverse,
  φ = 1/a, is the packing ratio of ENCflow (`dw_jamphi`).
- **Diameter d**: mean diameter of the logs.
- **Branches and leaves FM**: volume of branches and leaves ÷ solid volume of the logs. A plastic fir tree was used at the scale 1/30,
  real willow and fir branches at 1/6. The values of a and d are those before the branches and leaves were added.

In field surveys of wood deposited by floods, a is 2 to 5 and the share of branches and leaves is 3 to 15 % (both as cited in Schalko
2018). The experiments cover most of this range.

The errors of the measurements are ±10 % for a, ±0.3 mm for the depth gauge and ±1 % for the discharge. In 8 tests at the scale 1/30,
the depth upstream was slightly larger than the height of the jam (0.44 m at most). In the calculation, water does not flow over the jam.

### Jams formed by arriving wood

The wood is released over the full width of the flume, 10 % of the total at a time, and collects in front of the rack. The depth upstream is
measured each time. The bed does not move. The total amount of wood, as the solid volume of the logs, is 0.0056 m³ at the scale 1/30 and
0.24 m³ at 1/6.

Table 2. Experiments with jams formed by arriving wood.

| Name | Flume | Wood | Froude number F₀ | h₀ (m) | Diameter d (mm) | Number of points |
|---|---|---|---|---|---|---|
| NB1 | Scale 1/6 | logs only | 0.27 | 0.44 | 35 | 10 |
| NB5 | Scale 1/6 | with branches and leaves (FM = 16 %; fir branches) | 0.27 | 0.44 | 35 | 1 |
| NB7 | Scale 1/30 | logs only | 0.30 | 0.10 | 7 | 2 |
| NB8 | Scale 1/30 | logs only | 0.60 | 0.10 | 7 | 8 |
| NB9 | Scale 1/30 | logs only | 1.41 | 0.10 | 7 | 10 |
| NB10 | Scale 1/30 | with branches and leaves (FM = 8 %; plastic fir tree) | 0.60 | 0.10 | 7 | 10 |

- **How the jam forms**: the wood is first caught at the rack near the water surface. The water then passes quickly below it and pulls the wood
  that arrives later down towards the bed. Once the section is blocked, further wood spreads upstream on the surface like a carpet (as
  described by Schalko 2018).
- **Where the values come from**: no table has been published, so the rise was read from the coordinates of the points in a figure of the
  thesis. For NB5 only, it is the value given in the text, after all the wood was added.
- **Range of the amount of wood**: the figure shows the points up to the amount that causes most of the rise. For NB7 and NB8, these are only the
  first 2 and 8 of the 10 additions of wood.
- **Repeatability**: in experiments repeated 3 times under the same conditions, the relative standard error of the rise is 5 to 13 %.

## Setup of the calculation

One test is calculated as a narrow flume that is one cell wide. Up to 30 tests are placed side by side, separated by rows that are left
out of the calculation, and solved in one run (panel (b) of the figure above).

Table 3. Setup of the calculation for jams packed as a box.

| Item | Scale 1/30 | Scale 1/6 |
|---|---|---|
| Grid spacing | 0.01 m | 0.05 m |
| Length upstream and downstream of the jam | 0.3 m each | 1.5 m each |
| Time step | 0.002 s | 0.006 s |
| Simulated time | 20 s (40 s for the set `fine`) | 36 s (72 s for the set `fine`) |
| Upstream end | constant inflow, the discharge per unit width of the test | same |
| Downstream end | water level kept at the bed + h₀ | same |
| Manning's n | 0.010 (assumed) | same |
| Bed slope | the value that gives the depth h₀ without the jam (the slope in the experiments is not stated) | same |

- **How the jam is made**: the cells of the jam are capture cells (`fn_dwtrap`) with a capture ratio of 1, and hold standing wood
  (`fn_dwstock`) equal to the solid volume of the jam. In the first seconds, the standing wood turns into driftwood, is captured
  completely on the spot, and becomes a jam that does not move.
- **Length of the jam**: the wood is placed in one cell fewer than the length LA corresponds to (the volume is unchanged). The resistance
  acts at the edges on both sides of the cells that hold wood, so the length over which it acts then equals LA
  ([Sensitivity](#sensitivity-the-grid-and-the-placement-of-the-wood)).
- **Depth upstream**: read 5 cells upstream of the jam (0.05 m at the scale 1/30, 0.25 m at 1/6), as the mean of the last 4 outputs. The
  range of the 4 values is within 1.9 % of the rise.
- **Effect of Manning's n**: values from 0.005 to 0.015 change the rise by 0.2 % at most (a trial with 3 series).

**For jams formed by arriving wood** (the set `nat`), neither the length nor the shape of the jam is given. Only the amount of wood collected so
far is given, in one cell that is 0.25 m wide at the scale 1/30 and 1.25 m at 1/6. Both correspond to 7.5 m at full size. This is how wood is
treated when it is captured in the cell of a bridge during the calculation of a flood. Each addition of wood is one point, calculated until the
flow is steady.

Table 4. Choice of the coefficients. The diameter `dw_dlog` is that of the test in every set.

| Set | Drag coefficient `dw_jamcd` | Packing ratio `dw_jamphi` | Tests calculated |
|---|---|---|---|
| `def` | 1.0 (default) | 0.3 (default) | all boxes |
| `phi` | 1.0 | 1/a | all boxes |
| `cd` | 1.7 | 0.3 | all boxes |
| `fit` | 1.7 | 1/a | all boxes |
| `fine` | 1.7(1 + 35 FM) | 1/a | boxes with branches and leaves |
| `grid` | 1.7 | 1/a | 2 series of boxes, with other grid spacings and placements of the wood |
| `nat` | 1.0 (default) | 0.3 (default) | all jams formed by arriving wood |

The values 1.7 and 35 were chosen to fit the tests with boxes. In the formula for the rise by Follett et al. (2020), 1.7 roughly corresponds
to a drag coefficient of 1 for a cylinder (√3 ≈ 1.73 when the water downstream is shallow enough;
[explanation](../../../docs/en/users_guide/driftwood_models.md#6-capture-and-jamming-at-structures)). The value 35 is ENCflow's own.

**The equation being solved.** In a jam that fills the depth, the drag coefficient per unit length, $`\kappa_0\varphi`$, is constant. In
steady flow, the depth upstream of the jam, $`h_1`$, follows from

```math
\frac{g}{3}\left(h_1^3 - h_2^3\right) - q^2\ln\frac{h_1}{h_2} = \kappa_0\varphi\,q^2 L_A,
\qquad \kappa_0\varphi = \frac{2\,C_D\,\varphi}{\pi\,d\,(1-\varphi)^3}
```

where $`q`$ is the discharge per unit width, $`L_A`$ the length LA of the jam, and $`h_2`$ the depth at its downstream end, which is the
larger of h₀ and the critical depth. $`C_D`$ is the drag coefficient and $`\varphi`$ the packing ratio.

In the runs of `nat`, the wood is not enough to fill the depth, and the drag coefficient per unit length is proportional to the amount of wood ÷
the depth. The equation then becomes the following. $`V_s/B`$ is the solid volume of the wood per unit width of the flume.

```math
\frac{g}{4}\left(h_1^4 - h_2^4\right) - q^2\left(h_1 - h_2\right) = \kappa_0\,q^2\,\frac{V_s}{B}
```

The calculated depth upstream agrees with the first equation within −1.5 to +0.8 % (the three sets with a packing ratio of 1/a), and with the
second within 0 to +5.5 % (`nat`; the jam is represented by a single cell). The differences from the experiments shown below therefore come mainly
from the form of the equations and their coefficients.

With the resistance of the jam switched off (`f_dwjam = 0`), the depth differs from h₀ by no more than about 1 mm in the 491 tests with
F₀ below 1. In the 57 tests with F₀ above 1, it is 4 to 18 mm larger, because the flow does not reach the speed for h₀ between the upstream
end and the jam. With the jam in place, the flow upstream turns slow (subcritical) and its depth is set from the downstream end of the jam,
so the compared values are not affected.

## How to run

```bash
cd examples/woodjam_flume
make              # links to the executables, input and settings (make_init.py)
make -j4 run      # all the sets (196 runs; about 6 minutes, four at a time)
make figs         # figures (Japanese and English) and tables (English)
```

- For a single set, use `make -j4 fit` (a little over a minute).
- For a single series (7 tests at the scale 1/30), use `./encflow param.txt` (a few seconds; the results go to `result/`). `param.txt` is the
  template that explains the settings (in Japanese).
- The results are the depths in `runs/<set>/<run>/result/` (`H*.bil`). `runs/<set>/<run>/rows.csv` tells which row is which test.
- `plot_results.py` draws the figures once all the sets have finished. It prints the tables for the sets that have finished.

## Results

The numbers are copied from the tables printed by `plot_results.py`. The ratio is calculated Δh ÷ measured Δh. Below 1, the rise is
underestimated.

### Boxes: comparison of the choices of the coefficients

![Calculated and measured rise for three choices of the coefficients, all the tests](figs/scatter.svg)

Table 5. Median of the ratio, its 10–90 % range, and share of the tests within ±30 %.

| Coefficients | Logs only (334 tests) | ±30 % | With branches and leaves (214 tests) | ±30 % |
|---|---|---|---|---|
| Defaults (C_D = 1.0, φ = 0.3) | 0.80 (0.42–1.13) | 59 % | 0.34 (0.19–0.59) | 3 % |
| C_D = 1.0, φ = 1/a | 0.72 (0.48–0.90) | 53 % | 0.31 (0.19–0.54) | 0 % |
| C_D = 1.7, φ = 0.3 | 1.09 (0.61–1.47) | 63 % | 0.51 (0.29–0.83) | 23 % |
| C_D = 1.7, φ = 1/a | 0.98 (0.71–1.19) | 89 % | 0.47 (0.29–0.72) | 14 % |
| C_D = 1.7(1 + 35 FM), φ = 1/a | – | – | 0.99 (0.72–1.23) | 89 % |
| Design equation of Schalko (2018) | 1.06 (0.87–1.35) | 87 % | 1.00 (0.80–1.20) | 98 % |

- **Knowing the packing ratio reduces the scatter.** With the same drag coefficient of 1.7, the ratio scatters over 0.61–1.47 when the
  packing ratio is fixed at 0.3, and over 0.71–1.19 with the values of the experiments.
- **For logs only, one drag coefficient fits about as well as the design equation.** The design equation,
  $`\Delta h/h_0 = 5.4\,F_0\,(L_A/d)^{1/3}(1 + 9\,FM)/a^{4/3}`$, was fitted to these experiments with separate exponents for the length, the
  diameter, the packing and the branches and leaves. For the tests with branches and leaves, the design equation fits better.

### Boxes: logs only

![Rise against the Froude number for four jams with different packing and diameter](figs/logs.svg)

Table 6. Comparison by condition. The "C_D that fits" is the drag coefficient with which the equation above returns the measured depth
(φ = 1/a; median and 10–90 % range). The two columns on the right give the median of the ratio.

| Condition | Number of tests | C_D that fits | Defaults | C_D = 1.7, φ = 1/a |
|---|---|---|---|---|
| All | 334 | 1.76 (1.22–2.87) | 0.80 | 0.98 |
| Dense (a below 2.8) | 37 | 2.66 (1.68–3.81) | 0.38 | 0.80 |
| a = 2.8–3.6 | 137 | 1.86 (1.37–2.89) | 0.67 | 0.95 |
| a = 3.6–4.2 | 99 | 1.49 (1.01–2.19) | 0.94 | 1.06 |
| Loose (a = 4.2 or more) | 61 | 1.77 (1.16–2.51) | 0.97 | 0.98 |
| Thin logs at the scale 1/30 (below 3 mm) | 30 | 1.09 (0.94–2.05) | 1.13 | 1.22 |
| Thick logs at the scale 1/30 (11.5 mm or more) | 46 | 2.51 (1.69–4.52) | 0.66 | 0.79 |
| F₀ below 0.3 | 147 | 1.97 (1.37–3.23) | 0.62 | 0.89 |
| F₀ of 1 or more | 53 | 1.44 (1.11–2.04) | 0.95 | 1.06 |

- **The rise with the defaults is especially low for dense jams.** Taking a jam with a packing ratio of 0.4 as one of 0.3 cuts the resistance
  by more than half. For loose jams with a of 3.6 or more, the medians are 0.94 to 0.97.
- **The form of the equation also differs slightly from the experiments.** For dense jams and thick logs, the resistance in the experiments
  is larger than in the equation; for thin logs it is smaller. Even with 1.7, the rise comes out about 20 % too low for dense jams and thick
  logs, and about 20 % too high for thin logs.
- **Part of the scatter is that of the experiments.** Between jams packed again under the same conditions, the rise differs by a standard
  deviation of 13 %. The scatter of calculated ÷ measured is 22 %.

### Boxes: the water surface inside the jam

![Depth along the flume around the jam, with the three measured depths](figs/profile.svg)

- **The calculated water surface falls almost to the downstream level at the downstream end of the jam.** In the experiments, the depth hj
  there is still high, and about half of the difference between h and h₀ remains (a median of 46 % in the 167 tests with logs only in which hj
  was measured). The rest of the drop occurs where the water leaves the jam.
- **A calculation of the depth-averaged flow cannot represent this drop.** The drag coefficient of 1.7 includes its effect. If the measured
  hj is used as the depth at the downstream end, the drag coefficient that fits the same 167 tests goes down from 2.10 to 1.34.
- Even where the depth upstream agrees, the depth and velocity inside the jam differ from the experiments.

### Boxes: with branches and leaves

![Rise against the share of branches and leaves, and the drag coefficient that fits the measurements](figs/fine.svg)

Table 7. Comparison by the share of branches and leaves. The two columns on the right give the median of the ratio.

| Branches and leaves FM | Flume | Number of tests | C_D that fits | 1.7(1 + 35 FM) | C_D = 1.7 | C_D = 1.7(1 + 35 FM) |
|---|---|---|---|---|---|---|
| 2.2–2.6 % | 1/30 | 51 | 3.48 (2.45–6.31) | 3.1 | 0.62 | 0.94 |
| 2.5 % | 1/6 | 5 | 2.49 (2.14–2.88) | 3.2 | 0.78 | 1.17 |
| 4.5–5.3 % | 1/30 | 41 | 5.15 (3.11–8.44) | 4.6 | 0.48 | 0.93 |
| 5.1–5.6 % | 1/6 | 25 | 4.57 (3.18–6.69) | 4.9 | 0.49 | 1.03 |
| 6.7–7.9 % | 1/30 | 32 | 7.78 (4.58–11.94) | 6.0 | 0.39 | 0.85 |
| 10.2–11.2 % | 1/6 | 35 | 6.45 (4.96–8.82) | 8.0 | 0.44 | 1.12 |
| 15.2–16.8 % | 1/6 | 25 | 9.82 (6.65–12.63) | 11.3 | 0.32 | 1.09 |

- **A small amount of branches and leaves adds a lot of resistance.** Even when their volume is only 5 % of that of the logs, the drag
  coefficient that fits is about 3 times that for logs only.
- **1.7(1 + 35 FM) corresponds to treating the branches and leaves as thin rods.** The formula follows if rods with 1/35 of the diameter of
  the logs obstruct the flow with the same drag coefficient as the logs. This view is ENCflow's own; the value does not come from measured
  sizes of branches and leaves.
- **The fitted value depends on the kind of branches and leaves.** At a similar share, the tests at the scale 1/30, with plastic branches,
  fit a larger drag coefficient. With this formula, the rise comes out somewhat low at the scale 1/30 (median 0.91) and somewhat high at 1/6
  (1.10).

### Jams formed by arriving wood: the amount of wood and the rise

![Rise against the amount of wood collected, for four conditions](figs/natural.svg)

Table 8. Comparison for jams formed by arriving wood: median, and smallest to largest value. The "C_D that fits" is for a packing ratio of 0.3,
the default. The "coefficients fitted to the boxes" are C_D = 1.7(1 + 35 FM) and φ = 1/a, calculated with the equation above (the bulk factor a
was not measured, so the estimate of the thesis, a = 5 − 1.35 F₀, is used).

| Experiment | F₀ | Branches and leaves | Number of points | Ratio (defaults) | C_D that fits | Ratio (coefficients fitted to the boxes) |
|---|---|---|---|---|---|---|
| NB7 | 0.30 | – | 2 | 2.90 (2.47–3.33) | 0.26 (0.20–0.32) | 3.28 (2.83–3.72) |
| NB1 | 0.27 | – | 10 | 2.23 (1.47–2.46) | 0.32 (0.26–0.64) | 2.48 (1.72–2.69) |
| NB8 | 0.60 | – | 8 | 1.68 (1.41–1.92) | 0.34 (0.24–0.54) | 1.80 (1.58–2.02) |
| NB9 | 1.41 | – | 10 | 1.69 (1.40–1.80) | 0.23 (0.20–0.36) | 1.98 (1.71–2.04) |
| All with logs only | 0.27–1.41 | – | 30 | 1.75 (1.40–3.33) | 0.29 (0.20–0.64) | 1.98 (1.58–3.72) |
| NB10 | 0.60 | 8 % | 10 | 1.03 (0.86–1.21) | 1.04 (0.71–1.50) | 1.82 (1.63–2.00) |
| NB5 | 0.27 | 16 % | 1 | 0.95 | 1.13 | 2.44 |

- **The default coefficients fit jams with branches and leaves.** The ratio is 0.86 to 1.21 for the 10 points with 8 % of branches and leaves, and
  0.95 for the 1 point with 16 %.
- **For logs only, even the default coefficients give too high a rise.** The ratio is especially large in NB7 and NB1, where the flow is slow. The
  drag coefficient that fits is about 0.3. With 0.3, the ratio of the equation to the measurements has a median of 1.01 (0.50–1.39), and 90 % of the
  points are within ±30 %.
- **With the coefficients fitted to the boxes, the rise comes out about twice as high.** A jam formed by arriving wood keeps places where water
  passes easily, so the same amount of wood raises the water less than a box. ENCflow assumes that the wood is spread evenly over the whole depth
  and does not represent this difference.
- **The more wood there is, the higher the calculation is compared with the experiment.** In NB8, when the wood increases from 10 % to 80 % of the
  total, the rise becomes 1.9 times as large in the experiment and 2.6 times in the calculation. In the experiment, the first wood blocks the section
  of the flow and raises the water strongly, while the wood that arrives later attaches to the upstream side of the jam and adds little to the rise
  (as explained by Schalko 2018).
- **Branches and leaves add a lot of resistance.** Between NB8 and NB10, which have the same flow, 8 % of branches and leaves makes the drag
  coefficient that fits about 3 times as large.

## Sensitivity: the grid and the placement of the wood

Table 9. Change of the rise when the grid spacing and the placement of the wood are changed for a box 0.1 m long (difference from the base setup;
mean of 7 tests for the dense and 9 tests for the loose jam).

| Grid spacing | Number of cells with wood | Wood given | Dense (a = 2.50) | Loose (a = 4.27) |
|---|---|---|---|---|
| 0.01 m (base) | 9 | all | – | – |
| 0.005 m | 19 | all | −0.1 % | 0.0 % |
| 0.02 m | 4 | all | +0.5 % | +0.3 % |
| 0.05 m | 1 | all | +3.8 % | +2.4 % |
| 0.01 m | 10 | all | +5.3 % | +5.9 % |
| 0.1 m | 1 | all | +47 % | +51 % |
| 0.1 m | 1 | only below the water surface | +4.7 % | +2.9 % |
| 0.2 m | 1 | all | +72 % | +93 % |
| 0.2 m | 1 | only below the water surface | +4.7 % | +3.1 % |

- **The resistance of a jam that fills the depth is set by its length.** Once the amount of wood in a cell ÷ the depth reaches the packing
  ratio, more wood does not add resistance. The resistance acts at the edges on both sides of the cells that hold wood, so wood in
  N cells gives a length of N + 1 cells. Placing it in one cell fewer gives the right length.
- **When a cell is as wide as the jam is long, or wider, the resistance is set by the amount of wood.** If the wood stacked above
  the water is included, it is counted as obstructing the flow, and the rise comes out too large. Give only the wood below the water
  surface. Estimate it with the depth after the water has risen upstream (this table uses the mean depth inside the jam from the equation
  above).

## Choosing the coefficients

The coefficient that fits differs greatly with the way the jam forms. Choose it from Table 10 to suit the purpose of the calculation.

- **To calculate how wood collects during a flood**: start with the default coefficients. Wood deposited by floods contains 3 to 15 % of branches
  and leaves ([Experiments and data](#experiments-and-data)).
- **To estimate the largest rise that can occur**: assume that the jam is packed without gaps over the full width and to above the water surface,
  and use the values for a box.

Table 10. Guide values of the coefficients for the way the jam forms. The three columns on the right are estimates from the equations for a river
with a discharge per unit width of 6 m²/s and a depth of 3 m (F₀ = 0.37), in which 2.7 m³ of logs with a diameter of 0.3 m collect per metre of
width. For a box, this corresponds to a jam 3 m long with a packing ratio of 0.3 (the 2.7 m³ do not include the logs stacked above the original
depth).

| How the jam forms | Branches and leaves | Drag coefficient `dw_jamcd` | Packing ratio `dw_jamphi` | Depth upstream | Rise | Rise by the design equation |
|---|---|---|---|---|---|---|
| arriving wood | 0 % | 0.3 | 0.3 (default) | 3.6 m | 0.6 m | – |
| arriving wood | 8–16 % | 1.0 (default) | 0.3 (default) | 4.3 m | 1.3 m | – |
| packed as a box | 0 % | 1.7 | 1/a | 5.2 m | 2.2 m | 2.6 m |
| packed as a box | 5 % | 4.7 | 1/a | 6.9 m | 3.9 m | 3.7 m |
| packed as a box | 10 % | 7.7 | 1/a | 8.0 m | 5.0 m | 4.9 m |
| packed as a box | 15 % | 10.6 | 1/a | 8.8 m | 5.8 m | 6.1 m |

- **Allow for a range.** Even for logs only, the drag coefficient that fits scatters from 1.2 to 2.9 for boxes (10–90 % range) and from 0.2 to 0.6
  for jams formed by arriving wood.
- **Packing ratio `dw_jamphi`**: give 1/a together with the values for a box. If it is not known, vary it over the range of the field surveys
  (a = 2 to 5, φ = 0.2 to 0.5) and look at the spread of the results. The drag coefficients for arriving wood go together with a packing ratio
  of 0.3.
- **Diameter of the logs `dw_dlog`**: give the mean diameter of the logs in the jam.
- **The rise is smaller when the sand of the bed can be scoured as well.** This is a result of the same study in a flume with a sand bed
  (Schalko 2018). It is not compared in this example.
- **The coefficients for a box are too large for a jam that blocks only part of the width of a cell.** An example is wood caught at a single
  bridge pier, where water passes at the sides.
- **`dw_jamcd` is one value for the whole calculation.** It also acts on the loss of a jam at the inlet of a culvert (`culv_jam = 1`), which
  these experiments cannot check.

## What this model cannot represent, and the limits of accuracy

- **The comparison covers only jams that block the full width.** Jams with water passing at the sides have not been checked. Formulas of this kind
  are meant for jams that block the full width, and it has been reported that they strongly overestimate the rise at a single bridge pier (Panici
  and de Almeida 2026).
- **For jams formed by arriving wood, there are few points and few conditions.** Those with branches and leaves are only 11 points from 2
  experiments. The rack spans the full width and the bed does not move. Bridges, and beds whose sand can be scoured, are not compared. The amount of
  wood, too, goes only up to the amount that causes most of the rise. When more wood collects, the calculated rise is expected to be too high by a
  larger margin.
- **The process by which the wood collects is not compared.** How much wood is caught, what shape the jam takes and when it breaks up are outside
  the scope of this example. For the jams formed by arriving wood too, the amount collected is given.
- **The depth and velocity inside the jam do not agree with the experiments.** The drop where the water leaves the jam cannot be represented.
- **The effect of branches and leaves is lumped into one coefficient.** Their thickness, shape and packing are not distinguished. The values
  have been checked up to a share of 17 %.
- **The comparison goes up to the scale 1/6.** It does not include jams of full size.
- **Only steady flow is compared.** The rise while the discharge changes, as in a flood, has not been checked.

## Source and terms of use of the data

`data_eth/tests.csv` was copied from the [table published on Zenodo](https://zenodo.org/records/2640932) (Schalko 2018,
doi:10.5281/zenodo.2640932). The terms of use are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Of the 574 rows, the 548 with a
value for the rise were selected and written with 6 significant digits. The values are unchanged. The head of the file explains the columns
(in Japanese). The numbers of the series are those of the published table and differ in part from those in the thesis.

`data_eth/natural.csv` (jams formed by arriving wood) holds values that the author of this example read from the measurements plotted in Figure 5.45
of the thesis (Schalko 2018). It contains neither the figure nor the text of the thesis.

- **How the values were read**: the figure in the PDF of the thesis is made of vector graphics, so the coordinates of the centres of the points were
  extracted and scaled with the length of the axes. The reading error is within 0.01 in Δh/h₀. The values also agree within 0.02 with 7 values
  given in the text of the thesis.
- **Amount of wood**: calculated by dividing the total in a table of the thesis by the number of additions. It agrees within 10 % with the amount
  obtained from the horizontal axis of the figure.
- **Use**: the values are used to compare the results shown in the figure of the thesis, with the source stated. They are not a copy of the figure
  itself. The licence of this example does not extend to the copyright of the thesis.

## References

- Schalko, I. (2018): Modeling hazards related to large wood in rivers. *VAW-Mitteilungen*, 249, ETH Zürich.
  https://doi.org/10.3929/ethz-b-000293084 (method of the experiments, design equation, experiments
  with jams formed by arriving wood, values cited from field surveys)
- Schalko, I., Schmocker, L., Weitbrecht, V. and Boes, R. M. (2018): Backwater rise due to large wood accumulations.
  *J. Hydraul. Eng.*, 144(9), 04018056. (The paper on the same experiments. Its text has not been read; the content is taken from the thesis
  above.)
- Follett, E., Schalko, I. and Nepf, H. (2020): Momentum and energy predict the backwater rise generated by a large wood jam.
  *Geophys. Res. Lett.*, 47(17), e2020GL089346. (Its text has not been read; the formula is taken from the next paper.)
- Follett, E., Beven, K., Hankin, B., Mindham, D. and Chappell, N. (2024): The importance of retention times in Natural Flood Management
  interventions. *Proc. IAHS*, 385, 197–201. https://doi.org/10.5194/piahs-385-197-2024 (equations (3) and (4))
- Panici, D. and de Almeida, G. A. M. (2026): Modelling backwater increase from large wood accumulations at single bridge piers.
  *J. Fluid Mech.*, 1048, A41. https://doi.org/10.1017/jfm.2026.12378

## Related documents

- [Driftwood: capture and jamming at structures](../../../docs/en/users_guide/driftwood.md#capture-and-jamming-at-structures-fn_dwtrap)
  (settings, coefficients, limits)
- [Driftwood models explained](../../../docs/en/users_guide/driftwood_models.md#6-capture-and-jamming-at-structures) (derivation of the drag
  of the jam)
- [Example bridge_wood_jam](../../bridge_wood_jam/en/README.md) (a jam at a bridge raises the water, which then flows around the bridge)
- [Verification case test/driftwood](../../../test/driftwood/en/README.md) (checks that the drag of the jam is calculated as the formula says)
- [List of the examples](../../README.en.md)
