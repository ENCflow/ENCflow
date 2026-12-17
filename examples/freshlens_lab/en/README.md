# freshlens_lab — comparison with a laboratory experiment of a freshwater lens (Ishida et al. 2016)

English mirror of [examples/freshlens_lab/README.md](../README.md)

Ishida et al. (2016) kept the salt-water reservoirs on both sides of an artificial aquifer of Toyoura sand (2.2 m
between the partitions, 0.8 m deep, 1.05 m high) at a level of 0.85 m, let rain fall on it at 68 mm/h for
4.5 hours, and measured how fresh water spread by pushing the salt water aside, with resistance sensors (360 points)
and the EC of sampled water. This example computes that tank with the subsurface salt zone of the fresh/salt
two-layer model (`fn_salt`, [the salt chapter of the users guide](../../../docs/en/users_guide/salt.md)) and compares
the times at which fresh water reached the height of each sensor with Tables 2 and 4 of the paper. It also runs to
the steady state the estimate of the paper's §5.2, "with 1/10 of the rain the lens becomes steady", and compares it
with the paper's equations.

The two freshwater-lens examples divide the work. This example is the **mechanism part**: it explains how a
freshwater lens forms and how ENCflow represents it, with a tank of visible size ("How a freshwater lens forms, and how
ENCflow represents it" below). The freshwater lens as the water resource of an island, and sea-level rise, are the
subject of [freshlens_island](../../freshlens_island/en/README.md) (the **island and future part**). The figure that
sets the tank's lens and the island's lens side by side on the same scale is in "From the tank to the island" of the
island example.

**Main points of the comparison**

- In the central column (G) the fresh-water zone descends at 0.113 m/h in the model against 0.112 m/h observed
  (0.103–0.125 m/h for an effective porosity of 0.38–0.46).
- The model brings fresh water to each height earlier than the resistance sensors (Table 4): by 0.7 hours on average
  in the central column, more in columns nearer a partition, and by 1.9 hours in the column 0.1 m from the partition
  (A). The observed front is lens-shaped, deepening first in the middle, but the model's front descends almost flat
  and uniform, so the agreement gets worse towards the edges.
- Water sampled in the central column (Table 2; taken through holes in the side wall) turned fresh at the same time
  as the model or earlier (the point at 0.40 m was fresh at 3:30; the model does not reach it within 4.5 hours), so
  the model falls between the two kinds of observation.
- **This is not a reproduction (validation) of the tank experiment.** The vertically integrated Dupuit approximation
  does not represent the vertical flow in a tank whose width and depth are of similar size, nor the capillary fringe
  above the water table ("What this model cannot represent" below).
- Evaluating the equations of the paper's §5.2 with the paper's values puts the central interface of the steady
  state with 1/10 of the rain 0.19 m above the bottom (the paper states 0.15 m). The model (Δx = 0.1 m, 600 hours)
  gives 0.198 m.

**Contents**

- [What happens in the tank](#what-happens-in-the-tank)
- [How a freshwater lens forms, and how ENCflow represents it](#how-a-freshwater-lens-forms-and-how-encflow-represents-it)
- [Geometry and setup](#geometry-and-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Notes](#notes)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)
- [Related documents](#related-documents)

## What happens in the tank

- **Rain collects on top of the salt water**: the artificial aquifer of Toyoura sand is connected on both sides to
  salt-water reservoirs, and the sand is at first full of salt water up to 0.85 m. Rain falling from above soaks into
  the sand and collects on top of the salt water as lighter fresh water (Ishida et al. 2016).
- **The fresh-water front descends and salt water is pushed out**: as fresh water accumulates, the boundary between
  fresh and salt water descends, and salt water is pushed out through the lower part of the partitions into the
  reservoirs. The fresh-water zone in the central column (G) descended at 0.112 m/h, and after 3–4 hours the boundary
  was lens-shaped, slightly lower in the middle.
- **Capillary fringe above the water table**: the sand above the reservoir level also holds salt water drawn up by
  capillarity at first. The rain first pushes out that salt water before entering the saturated zone; the sensors at
  0.855–0.945 m turned fresh at 0:40–1:40.
- **How it was measured**: resistance sensors (360 points, every 10 minutes) and the EC of sampled water (every 30
  minutes). A resistance of 1×10⁵ Ω, about 100 times that of the salt water, marks the side that has turned almost
  fresh. An EC of 2,000 mS/m, a little under half that of the salt water, is in the middle of the mixed boundary.
- **With weaker rain the lens becomes steady**: the paper estimated that with the experiment's rain the middle of the
  tank fills with fresh water in the steady state, and that with 1/10 of the rain a freshwater lens forms whose central
  interface is 0.15 m above the bottom (the equations of Inouchi et al. 2000; §5.2 of the paper).

## How a freshwater lens forms, and how ENCflow represents it

![Schematic of how a freshwater lens forms](figs/mechanism.png)

A schematic (not model results; scales exaggerated).

- **(a) Fresh water floats on salt water**: where fresh and salt water are connected, the pressures at the same depth
  balance, so where the water table is h above sea level, the boundary between fresh and salt water (the interface)
  is h / ε below sea level (the Ghyben–Herzberg relation; ε = density of salt water / density of fresh water − 1).
  This is 40 times for seawater (1025 kg/m³) and 50 times for the 3 % salt solution of this tank (1020 kg/m³).
- **(b) Rain builds the lens**: from the water table raised by the rain, fresh water flows out towards the coast, and
  in the steady state the rain balances the outflow to the sea. Combining (a) with the Dupuit approximation, which
  takes the horizontal flow as uniform over the vertical, the interface depth of the lens of a strip island of width
  2L is proportional to √(1 − (x/L)²) of the distance x from the centre, and the central depth is
  d₀ = L √(R / (K ε (1 + ε))) (R recharge, K hydraulic conductivity; the same as the equation of Inouchi et al. 2000).
  With 1/10 of the rain in this tank d₀ = 0.66 m, which corresponds to the central interface of the paper's equations,
  0.19 m above the bottom. With the size, recharge and hydraulic conductivity of an island, the same equation gives the
  depth of the island's lens ("From the tank to the island" in [freshlens_island](../../freshlens_island/en/README.md)).
- **(c) ENCflow cells**: the fresh/salt two-layer model keeps only two thicknesses per cell, of fresh and of salt
  water (sharp interface), and takes the horizontal flow within each layer as uniform (Dupuit approximation). The salt
  water is moved by adding a buoyancy term for the salt part to the flow of the whole groundwater; the sea cells are
  prescribed heads at the tide level, salt water flows both ways between the sea and the aquifer, and fresh water only
  flows out to the sea (design in [the explanation of the fresh/salt two-layer model](../../../docs/en/users_guide/salt_models.md)).
- **(d) This tank**: the rain lowers the fresh-water front, and salt water is pushed out through the lower part of the
  partitions.

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Groundwater flow in the sand | lateral groundwater flow (nonlinear Boussinesq, Dupuit approximation) | `f_gwlateral = 1`, `gw_ksh_mmh` (K), `sy0` (effective porosity) |
| Boundary between fresh and salt water (front, lens) | the subsurface salt zone of the fresh/salt two-layer model (sharp interface; thickness of the salt water and the buoyancy term) | `fn_salt`, `f_salt_gw = 1`, `salt_rhos` |
| Salt-water reservoirs with a fixed level | the rows at both ends as the sea mask, tide level fixed at 0.85 m | `fn_sw` (`f_masktype = 2`), `titype = 1`, `ti0` |
| Salt water filling the sand at first | salt water throughout up to 0.85 m | `salt_hgs0` (0.85 m × effective porosity) |
| Rain falling from above | Green-Ampt with a very large infiltration capacity puts the rain into the ground within the same step | `prval`, `f_gwvertical = 2`, `gw_ksv_mmh` |
| Distribution over the height of the tank | only the two thicknesses of fresh and salt water per cell (no vertical distribution, no capillary fringe) | — |

## Geometry and setup

![The tank, the sensors and the model grid](figs/setup.png)

The setup drawn only from the inputs of gen_case.py and the positions in the paper's tables (not model results).
(a) The artificial aquifer with the sensors and sampling points (symmetric, so only the columns A–G on one side are
compared). (b) The model grid. The vertical section of the tank is represented by a plan-view strip: the rows run
across the width of the tank and the columns along its depth.

| Item | Experiment (paper) | Model |
|---|---|---|
| Artificial aquifer | Toyoura sand, 2.2 m × 0.8 m, 1.05 m high. Hydraulic conductivity 1.7×10⁻⁴ m/s (constant-head permeability test) | plan-view strip 2.2 m × 0.8 m (Δx = 0.05 m, 43 land rows × 16 columns). Soil depth 1.05 m, base = 0 m. K = 1.7×10⁻⁴ m/s |
| Effective porosity | not stated | 0.42 (our own assumption, the middle of the porosity of loosely to densely packed Toyoura sand); sensitivity 0.38 and 0.46 |
| Salt water | 3 % sodium chloride solution (EC about 4,400 mS/m) | density 1020 kg/m³ (3 % NaCl solution at 20 °C); sensitivity 1030 (the value of the calculation in the paper's §5.2) |
| Salt-water reservoirs | both sides, level kept at 0.85 m | one row at each end as the sea mask, tide level fixed at 0.85 m. The partitions are at the centres of the sea cells |
| Initial state | salt water fully infiltrated from the reservoirs | salt water throughout up to 0.85 m. Empty above the water table (the capillary fringe is not represented) |
| Rain | 68 mm/h for 4.5 hours (cotton on the surface) | 68 mm/h for 4.5 hours. Green-Ampt with a very large infiltration capacity puts it into the ground within the same step |
| Measurements | resistance sensors (columns A–M, every 10 minutes), EC of sampled water (every 30 minutes) | maps of the interface ζ = Hgs / effective porosity every minute (column mean without the corner columns) |

The vertical section of the tank is represented by a plan-view two-dimensional strip (rows across the tank, columns
along its depth). The computation is almost the same in each column (along the depth), and the vertical distribution
in the tank is represented only by the thicknesses of the two layers of fresh and salt water in each cell (sharp
interface).

| File | Contents |
|---|---|
| `gen_case.py` | writes the sea mask (the rows at both ends are the salt-water reservoirs) to `data/` (called by make) |
| `param_lab.txt` | base case reproducing the experiment (effective porosity 0.42, salt water 1020 kg/m³) |
| `param_lab_n38.txt`, `param_lab_n46.txt` | sensitivity cases with effective porosity 0.38 and 0.46 |
| `param_lab_r1030.txt` | sensitivity case with a salt-water density of 1030 kg/m³ |
| `param_steady.txt` | 1/10 of the rain (6.8 mm/h) of the paper's §5.2 for 600 hours, to the steady state (coarse grid, Δx = 0.1 m) |
| `obs/table4_resistance.csv`, `obs/table2_ec.csv` | Table 4 (times when the resistance exceeded 1×10⁵ Ω) and Tables 1 and 2 (positions and EC of the sampled water) of the paper, transcribed |
| `plot_setup.py` | the schematic and setup figures above (drawn only from the inputs and the positions of the observations; can be used before running; with the argument `en`, the English versions) |
| `plot_results.py` | the figures and tables of the results below (with the argument `en`, the English versions in `en/figs/`) |

## How to run

```bash
cd examples/freshlens_lab
make                       # links to the executables in bin/ and the inputs
python3 plot_setup.py en   # schematic and setup figures (can be drawn before running)
make run                   # 5 cases (2–3 minutes in total with 1 thread)
python3 plot_results.py en
```

## Results

### Times at which fresh water arrived

![Times at which fresh water arrived (by column)](figs/arrival.png)

For each of the columns A–G (0.1–1.1 m from the partition; G is the centre), the times at which fresh water
reached each height. Red dots are the times when the resistance exceeded 1×10⁵ Ω (Table 4); squares are the times of
the first sample whose EC fell below 2,000 mS/m, with a horizontal line from the previous sample (the water turned
fresh somewhere in that interval). The blue line is the model (effective porosity 0.42) and the light band the
range for 0.38–0.46. The dashed line is the reservoir level; the sensors above it are at first in the salt water of
the capillary fringe (the model does not represent anything above the water table, so only the part below the
dashed line is compared).

| Column (distance from the partition) | A (0.1 m) | B (0.2 m) | C (0.3 m) | D (0.5 m) | E (0.7 m) | F (0.9 m) | G (1.1 m) |
|---|---:|---:|---:|---:|---:|---:|---:|
| How much earlier the model is than the resistance sensors (mean, h) | 1.88 | 1.61 | 1.27 | 1.21 | 1.33 | 1.09 | 0.66 |
| Range (h) | 1.13–2.30 | 1.35–1.91 | 0.99–1.46 | 0.86–1.48 | 1.19–1.46 | 0.90–1.27 | 0.46–0.88 |
| Number of sensors compared | 6 | 7 | 8 | 8 | 8 | 8 | 6 |

| Sampling point (Table 2) | Position (x, height) | Observed: interval in which EC fell below 2,000 | Model |
|---|---|---|---:|
| G-2 | 1.104, 0.700 m | 1:00–1:30 | 1:34 |
| G-3 | 1.104, 0.550 m | 2:00–2:30 | 2:58 |
| G-4 | 1.104, 0.400 m | 3:00–3:30 | not reached (4.5 hours) |
| E-2 | 0.814, 0.775 m | 1:30–2:00 | 0:55 |
| E-3 | 0.775, 0.577 m | 3:30–4:00 | 2:39 |
| C-2 | 0.342, 0.700 m | 1:30–2:00 | 1:19 |
| C-3 | 0.342, 0.550 m | 3:30–4:00 | 2:42 |
| B-2 | 0.192, 0.775 m | 1:30–2:00 | 0:38 |
| B-3 | 0.163, 0.577 m | 4:00–4:30 | 2:15 |

For the sensors at 0.825–0.545 m in the central column G, the speed at which the fresh-water zone descends (least
squares of time and height) is:

| | Observed (Table 4) | Model 0.42 | Model 0.38 | Model 0.46 | Model 0.42, salt water 1030 |
|---|---:|---:|---:|---:|---:|
| Descent rate (m/h) | 0.112 | 0.113 | 0.125 | 0.103 | 0.112 |
| Central interface after 4.5 hours (m) | between 0.545 and 0.475 | 0.422 | 0.388 | 0.451 | 0.422 |

### Sections

![Sections after 1 to 4 hours](figs/section.png)

The model's fresh-water zone (light blue) and salt-water zone (grey blue), overlaid with the lowest sensor already
fresh (▼) and the highest sensor still saline (△) in each column (Table 4; drawn symmetrically about the centre).
The observed boundary lies between ▼ and △. After 1 hour the model's fresh water already reaches down to 0.75 m,
while the observed sensors at 0.825 m are still saline. The model's interface is almost flat and slightly lower near
the partitions (salt water drains to the reservoirs there first); the observed boundary is lens-shaped after 3–4
hours, slightly lower in the middle.

### Steady state of the paper's §5.2 (rain 6.8 mm/h)

![Steady state with 1/10 of the rain](figs/steady.png)

The paper estimated that with the experiment's rain the middle of the tank fills with fresh water in the steady state,
and that with 1/10 of the rain a freshwater lens forms whose central interface is 0.15 m above the bottom (the
equations of Inouchi et al. 2000 with the Dupuit approximation and the Ghyben–Herzberg relation; equations (1)–(7) of
the paper).

| Central value (x = 1.1 m) | Interface (m) | Water table (m) |
|---|---:|---:|
| Equations (5)–(7) of the paper with the paper's values | 0.190 | 0.8698 |
| Value stated in the paper | 0.15 | — |
| Model (Δx = 0.1 m, 600 hours) | 0.198 | 0.8695 |

Evaluating the paper's equations with the values written in the paper (H = 0.85 m, L = 2.2 m, ρs/ρf = 1.03,
N = 1.89×10⁻³ mm/s, K = 1.7×10⁻⁴ m/s) puts the central interface at 0.19 m, which does not match the 0.15 m stated in
the paper (K = 1.5×10⁻⁴ m/s gives 0.15 m; the paper does not show which values it used). The model is within 0.8 cm
(1.2 % of the lens thickness) of the value of the paper's equations, a difference of the size of the grid
discretization ([test/freshlens](../../../test/freshlens/en/README.md) checks this against the solutions of the same
equations for elliptical and circular islands).

### At the size of an island

The shape of this steady lens falls on the same curve √(1 − r²), against the distance divided by the half-width, as
the lens of the island modelled on Tarama Island (half-width 2,843 m). When time is divided by "the time it would take,
if all the rain stayed, to reach the amount of salt water pushed out", how fast it forms also agrees until half of the
lens has formed (later on the tank is slower, because the salt-water layer left under its lens is thinner). The figure
and the numbers are in "From the tank to the island" of [freshlens_island](../../freshlens_island/en/README.md).

## What this model cannot represent (differences from the real phenomena)

- **No vertical flow**: the model is the vertically integrated Dupuit approximation (horizontal flow uniform within
  each layer, hydrostatic pressure). In this tank half the width (1.1 m) and the depth (0.85 m) are of similar size;
  near a partition rainwater leaves through the upper part of the partition along short paths, while salt water is
  pushed out through the lower part. The model can divide the flow only in proportion to the thicknesses of fresh and
  salt water in a cell, so fresh water accumulates near the partitions too, and the front descends almost flat over
  the whole tank. This is why the columns near the edges are earlier than observed. On real islands (a few kilometres
  wide with lenses tens of metres thick) the error of this approximation is smaller.
- **No capillary fringe above the water table**: in the experiment the sensors above the reservoir level (0.855–0.945 m)
  were also saline at first and turned fresh at 0:40–1:40. The rain first pushes out the salt water held above the
  water table before entering the saturated zone. The model puts the rain directly into the saturated zone and is
  earlier by that amount (about 0.5–1 hour in the central column). This delay is not put into the model (by delaying
  the start of the rain), since its size would have to be fitted to the observations, which would mean fitting the
  very times being compared.
- **Sharp interface and the definitions of the measurements**: the model's interface is an unmixed boundary between
  salt and fresh water, whereas in reality there is a mixed transition zone. A resistance of 1×10⁵ Ω, 100 times that of
  the salt water (about 10³ Ω), marks the side that is almost fresh. An EC of 2,000 mS/m, a little under half the EC of
  the salt water, is in the middle of the transition zone. In the example of the paper's Table 3, the resistance takes
  30–40 minutes to rise from 10³ to 10⁵ Ω. Since the difference from the model depends on which observation is used,
  both are shown.
- **The central column was sampled from the side wall**: G-1 to G-4 had no sampling tubes and were sampled directly
  through holes in the side wall. The paper notes that G-4 (0.40 m) turned fresh at 3:30 while the resistance sensors
  (0.25 m from the side wall) reached only 0.545 m, and suggests that the concentration distribution near the side
  wall may have differed from that in the middle.
- **The effective porosity is not given**: the paper does not state it, and the model was run for 0.38–0.46. The
  descent rate changes roughly in proportion to rainfall / effective porosity, but the differences above lie outside
  this range. The density of the salt water (1020 or 1030) has almost no effect at this rainfall.
- Among the model's columns, those at the corners where a side wall of the tank (an end of its depth) meets a
  reservoir have, as a property of the discretization, 5/6 of the transmissivity of the exchange at the sea boundary
  (see the findings of [test/freshlens](../../../test/freshlens/en/README.md)). The column means leave out two such
  columns on each side.

## Notes

- **Reading the interface and the water table**: the height of the interface (above the bottom) is Hgs ÷ effective
  porosity and the water table Hg ÷ effective porosity. The column means leave out the corner columns where a side
  wall of the tank meets a reservoir (two on each side; the last item of "What this model cannot represent" above).
- **Times at which fresh water arrived**: the maps are output every minute, and the time when the interface passed
  below the height of a sensor is interpolated linearly between outputs.
- **Only below the water table is compared**: the model does not represent the capillary fringe above the water
  table, so the sensors above the reservoir level of 0.85 m are not compared.
- **Time step**: the reproduction of the experiment (Δx = 0.05 m) uses dt = 0.5 s and the steady state (Δx = 0.1 m)
  dt = 3 s, each within the stability condition of the lateral groundwater flow (0.87 s and 3.5 s or less). When
  refining the grid, make dt smaller too.
- **The steady run uses a coarse grid**: to keep the 600-hour run short, the steady run uses the Δx = 0.1 m grid
  (data/sw_tank10.txt).

## Entry points for sensitivity experiments

- `sy0` (effective porosity): the front descends at a speed roughly proportional to rainfall ÷ effective porosity
  (param_lab_n38, n46).
- `salt_rhos` (density of the salt water): hardly affects the front at this rainfall, but the depth of the steady
  lens depends on it through 1/ε (param_lab_r1030).
- `prval` (rain intensity): with 1/10 of the experiment's rain the lens becomes steady (param_steady). The depth of the
  steady lens is proportional to √(rain ÷ hydraulic conductivity).
- `gw_ksh_mmh` (hydraulic conductivity): the depth of the steady lens. The 0.15 m stated in the paper corresponds to
  K = 1.5×10⁻⁴ m/s (the steady-state section above).
- `sd0` (soil depth; the depth of the bottom of the tank): the steady lens does not change as long as it does not reach
  the bottom, but the later stage of its formation does (with the bottom 2 m lower it approaches the island; "From the
  tank to the island" of [freshlens_island](../../freshlens_island/en/README.md)). When lowering the bottom, adjust the
  initial salt water `salt_hgs0` and `dt` too.
- The grid of gen_case.py (the numbers of columns and rows passed to `write`) and `dx` of the param: checking the
  effect of the discretization.

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) — settings and accuracy limits of the fresh/salt two-layer model
- [test/freshlens](../../../test/freshlens/en/README.md) — verification of steady freshwater lenses against analytical solutions
- [examples/freshlens_island](../../freshlens_island/en/README.md) — the freshwater lens of an island resembling Tarama and sea-level rise (the island and future part; "From the tank to the island")
- developer.md §149 (record of this example)

## References

- Ishida, S., Arita, T., Cao, Y., Tang, C., Shirahata, K., Tsuchihara, T. and Yoshimoto, S. (2016): Laboratory experiment for reproducing freshwater lens in artificial aquifers. *Technical Report of the National Institute for Rural Engineering*, 218, 89–97 (in Japanese). https://doi.org/10.24514/0002001736
- Inouchi, K., Sakamoto, H. and Kakinuma, T. (2000): Steady behavior of coastal and island groundwater in sand model experiments. *Japanese Journal of Limnology*, 61, 1–10 (in Japanese). https://doi.org/10.3739/rikusui.61.1
- Lide, D. R. (ed.): *CRC Handbook of Chemistry and Physics*, Concentrative properties of aqueous solutions (density of sodium chloride solutions: 1.0196 g/cm³ for 3 % at 20 °C). Text not checked.
