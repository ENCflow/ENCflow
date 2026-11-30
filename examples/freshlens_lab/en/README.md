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
  above the water table ("Reading the results and limits" below).
- Evaluating the equations of the paper's §5.2 with the paper's values puts the central interface of the steady
  state with 1/10 of the rain 0.19 m above the bottom (the paper states 0.15 m). The model (Δx = 0.1 m, 600 hours)
  gives 0.203 m.

## Setup of the experiment and the model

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
| `plot_results.py` | the figures and tables below (with the argument `en`, the English versions in `en/figs/`) |

## Running

```bash
cd examples/freshlens_lab
make            # links to the executables in bin/ and the inputs
make run        # 5 cases (about 3 minutes in total with 1 thread)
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
| How much earlier the model is than the resistance sensors (mean, h) | 1.88 | 1.60 | 1.27 | 1.21 | 1.33 | 1.09 | 0.66 |
| Range (h) | 1.13–2.30 | 1.35–1.91 | 0.98–1.46 | 0.85–1.48 | 1.19–1.45 | 0.90–1.26 | 0.46–0.88 |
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
| Central interface after 4.5 hours (m) | between 0.545 and 0.475 | 0.422 | 0.389 | 0.452 | 0.423 |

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
| Model (Δx = 0.1 m, 600 hours) | 0.203 | 0.8694 |

Evaluating the paper's equations with the values written in the paper (H = 0.85 m, L = 2.2 m, ρs/ρf = 1.03,
N = 1.89×10⁻³ mm/s, K = 1.7×10⁻⁴ m/s) puts the central interface at 0.19 m, which does not match the 0.15 m stated in
the paper (K = 1.5×10⁻⁴ m/s gives 0.15 m; the paper does not show which values it used). The model is within 1.3 cm
(1.9 % of the lens thickness) of the value of the paper's equations, a difference of the size of the grid
discretization ([test/freshlens](../../../test/freshlens/en/README.md) checks this against the solutions of the same
equations for elliptical and circular islands).

## Reading the results and limits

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

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) — settings and accuracy limits of the fresh/salt two-layer model
- [test/freshlens](../../../test/freshlens/en/README.md) — verification of steady freshwater lenses against analytical solutions
- [examples/freshlens_island](../../freshlens_island/en/README.md) — the freshwater lens of an island resembling Tarama and sea-level rise
- developer.md §149 (record of this example)

## References

- Ishida, S., Arita, T., Cao, Y., Tang, C., Shirahata, K., Tsuchihara, T. and Yoshimoto, S. (2016): Laboratory experiment for reproducing freshwater lens in artificial aquifers. *Technical Report of the National Institute for Rural Engineering*, 218, 89–97 (in Japanese). https://doi.org/10.24514/0002001736
- Inouchi, K., Sakamoto, H. and Kakinuma, T. (2000): Steady behavior of coastal and island groundwater in sand model experiments. *Japanese Journal of Limnology*, 61, 1–10 (in Japanese). https://doi.org/10.3739/rikusui.61.1
- Lide, D. R. (ed.): *CRC Handbook of Chemistry and Physics*, Concentrative properties of aqueous solutions (density of sodium chloride solutions: 1.0196 g/cm³ for 3 % at 20 °C). Text not checked.
