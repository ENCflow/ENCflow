# freshlens_island — the freshwater lens of an island modelled on Tarama Island, and a mock experiment of sea-level rise

English mirror of [examples/freshlens_island/README.md](../README.md)

Under islands of Ryukyu limestone, fresh water recharged by rain floats on seawater as a **freshwater lens**, which is
the water source of the island. This example computes the freshwater lens of an elliptical island modelled on Tarama
Island (Okinawa Prefecture, Japan) with the fresh and salt water layers (`fn_salt`,
[the salt-water chapter of the users guide](../../../docs/en/users_guide/salt.md)), and

1. compares it, over the ranges of hydraulic conductivity and recharge in the literature, with the observed fresh-salt
   boundary (the surface of electrical conductivity 2,000 mS/m; Ishida et al. 2010), and
2. starting from the same island, tries how the lens changes when the sea level rises by +0.5 m and +1.0 m, on three
   hypothetical islands with different coasts and aquifer bases (a **mock experiment that cannot be validated**).

It is not the real topography but a simple island: an ellipse fitted to the coastline, a uniform aquifer and constant
recharge. What this simplification gets right and what it does not are shown together with the results.

The two freshwater-lens examples divide the work. This example is the **island and future part**: it looks at the
freshwater lens as the water resource of an island and at its response to sea-level rise. How a freshwater lens forms
(the Ghyben–Herzberg relation by which fresh water floats on salt water, the balance between rain and the outflow to
the sea, and how ENCflow represents them) is summarized in "How a freshwater lens forms, and how ENCflow represents it"
of the laboratory example [freshlens_lab](../../freshlens_lab/en/README.md) (the **mechanism part**) and is not
repeated here. "From the tank to the island", the first part of the results, sets the lenses of the two examples side
by side on the same scale.

**Key results** (the numbers are under "Results" below)

- The lenses of the laboratory tank (2.2 m) and of the island modelled on Tarama Island (5.7 km) fall on the same curve
  √(1 − r²) when the distance is divided by the half-width and the depth by the central depth. How fast they form also
  agrees until half of the lens has formed (0.71 T and 0.66 T) when time is divided by a time scale T (the time for the
  lens to form if all the rain stayed: 33 hours for the tank, 2.2 years for the island). In terms of the Dupuit
  approximation and the Ghyben–Herzberg relation, the tank is a scale model of the island.
- With hydraulic conductivity and recharge in the middle of the literature values (not chosen to fit the observations),
  the difference from the observed 2,000 mS/m surface is +0.02 m on average over 19 points, with an RMS of 1.5 m. The
  model is 1.4–2.9 m too shallow at the centre of the island and 1.2–2.8 m too deep at the southeastern, eastern and
  southwestern margins. The observed lens is deep at the centre with its centre shifted to the north, and with a
  symmetric ellipse and a uniform aquifer this difference of shape does not go away whatever values are chosen (the best
  fit of the exact solution of the ellipse gives an RMS of 1.48 m).
- At both ends of the literature ranges of hydraulic conductivity and recharge, the interface lies 6.1 m deeper or
  2.1 m shallower on average. The uncertainty of the values alone changes the depth of the interface at the centre by
  a factor of 2.5.
- When the sea level is raised by +0.5 or +1.0 m, the lens of an island with a cliff coast and a coastline that does
  not move just rises with the sea and its fresh-water volume hardly changes (+0.3 % at most), it increases slightly on
  an island with a shallow impermeable base (+2.3 %, +3.5 %), and on a low island where land below sea level becomes
  sea it falls to 67 % and 26 % while the area falls to 80 % and 43 %. What decides the difference is whether the
  coastline retreats and whether the water table can rise with the sea (a mock experiment that cannot be validated).

**Contents**

- [What happens on the real island](#what-happens-on-the-real-island)
- [What the island scale adds (mechanisms needed to reproduce it)](#what-the-island-scale-adds-mechanisms-needed-to-reproduce-it)
- [Geometry and setup](#geometry-and-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [Why Tsuken Island was not compared](#why-tsuken-island-was-not-compared)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Notes](#notes)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)
- [Related documents](#related-documents)

## What happens on the real island

- **The water source of the island**: Tarama Island (Okinawa Prefecture; area 19.75 km²) consists of terraces 10–15 m
  above sea level and old dunes in the north (around 30 m), and receives about 2,000 mm of precipitation a year
  (Ishida et al. 2010). The base of the Ryukyu limestone lies at −40 to −50 m (Yamada et al. 2009); above it floats a
  freshwater lens formed by recharge from rain, which is the water source of the island.
- **The lens seen through observations**: Ishida et al. (2010) measured the electrical conductivity at depth in 7
  observation wells (November 2008) and estimated it at 12 existing wells from an electromagnetic survey. Around the
  fresh-salt boundary lies a mixing zone 5–10 m thick, and the 2,000 mS/m surface, midway between seawater and fresh
  water, is in its middle. The water below 200 mS/m, a guide for water usable for irrigation (the definition of fresh
  water in Ishida et al. 2011 and 2013), is the upper part of the lens, with a volume of about 6.8 million m³ (Ishida et
  al. 2011).
- **A skewed shape**: the observed lens is pointed, deep at the centre and shallow at the margins, with its centre
  shifted to the north (northwest). The higher recharge potential under the old dunes in the north (Ishida et al. 2010)
  and the smaller hydraulic conductivity in the north (a difference of 3 to 4 times between places, from the tidal
  response; Shirahata et al. 2019) are named as factors consistent with the shift.
- **Changes over time**: typhoon rain temporarily thickens the lens by about 1.6 m, and the groundwater level at the
  centre of the island moves up and down by a few centimetres with the tide (Ishida et al. 2013).
- **Sea-level rise**: the likely range of the global mean sea-level rise in 2100 (relative to 1995–2014) in the IPCC
  Sixth Assessment Report is 0.44–0.76 m under SSP2-4.5 and 0.63–1.01 m under SSP5-8.5 (IPCC 2021). How coastal
  groundwater changes with sea-level rise is said to differ greatly depending on whether the water table can rise with
  the sea (a type set by recharge) or is capped by topography and the like (Werner and Simmons 2009; Michael et al.
  2013).

## What the island scale adds (mechanisms needed to reproduce it)

![What a real island adds, and the types of response to sea-level rise](figs/island.png)

A schematic (not model results; scales exaggerated). How a freshwater lens forms is explained with the schematic of
[freshlens_lab](../../freshlens_lab/en/README.md), so this figure shows only what a real island adds and the types of
response to sea-level rise. (a) The lens of a real island has a mixing zone in which the electrical conductivity
changes continuously from fresh to salt water, and it is shifted to the north by the unevenness of recharge and
hydraulic conductivity. In an observation well the electrical conductivity increases with depth; this example compares
with the 2,000 mS/m surface in the middle. (b)–(d) When the sea level is raised, the lens of the cliff-coast island rises
with the sea, the lens of the shallow-base island, which was cut by the base, gains thickness, and on the low island
the coastline retreats and the water table reaches the ground near the coast.

| Real island | How this example treats it | Settings |
|---|---|---|
| Shape of the island | an ellipse fitted to the coastline (Δx = 200 m) | gen_case.py, `fn_sw` (sea mask outside the island) |
| Aquifer of Ryukyu limestone and the impermeable base below it | a uniform aquifer with a flat base (−45 m; −8 m for the shallow-base island) | `fn_sd`, `gw_ksh_mmh`, `sy0` |
| Recharge (precipitation minus evapotranspiration) | constant recharge (given as rain, all of it put into the ground within the same step) | `prval`, `f_gwvertical = 2` |
| Mixing zone | not represented (sharp interface); compared with the observed 2,000 mS/m surface | — |
| Unevenness of recharge and hydraulic conductivity (shift to the north) | not represented (uniform) | — |
| Sea level | a constant tide level (no tide) | `titype = 1`, `ti0` |
| Sea-level rise | the cliff-coast and shallow-base islands restart from a saved state with the sea level raised; the low island gets a sea mask for each sea level and starts salt over its full depth | `f_state_save`, `f_state_restore = 2`, `ti0`, `fn_sw` |
| Groundwater emerging on the low island | flows to the sea as surface shallow-water flow (seepage) | `dt` (500 s for the Courant number of the shallow-water flow) |

## Geometry and setup

![The grid of the elliptical island with the observation points, and the three islands of the sea-level-rise mock experiment](figs/setup.png)

The setup drawn only from the inputs of gen_case.py and the positions of the observation points (not model results).
(a) The elliptical island modelled on Tarama Island, with the observation wells and existing wells of Ishida et al.
(2010). (b) East-west sections of the cliff-coast island (the base island modelled on Tarama Island) and the
shallow-base island. (c) The ground of the low island and the land that remains at each sea level.

| Item | Value | Source and basis |
|---|---|---|
| Shape of the island | Ellipse with semi-axes 2843 m (east-west) × 2055 m (north-south), area 18.4 km² | Ellipse fitted to the coastline in Fig. 3 of Ishida et al. (2010) (read for this example; the real island is 19.75 km²) |
| Grid | Δx = 200 m (33 × 25 cells, 461 land cells) | Short semi-axis of the ellipse / Δx ≈ 10 |
| Ground elevation | A flat terrace at 12 m (cliffs at the coast) | The terrace is 10–15 m above sea level, the old dunes in the north around 30 m (Ishida et al. 2010). Well above the water table, so it does not affect the lens |
| Base of the aquifer | −45 m (base of the Ryukyu limestone) | The base lies at −40 to −50 m (Yamada et al. 2009), −38 m near observation well 19T4 (Ishida et al. 2013) |
| Hydraulic conductivity K | 2×10⁻² m/s (base), 1×10⁻² and 3×10⁻² (range) | Pumping tests 1.05–2.91×10⁻² m/s (Yamada et al. 2009), tidal response 0.72–2.7×10⁻² m/s (Shirahata et al. 2019) |
| Effective porosity | 0.17 | 12–26 %, mean 17.1 % (Yamada et al. 2009) |
| Recharge | 500 mm/year (base), 400 and 820 mm/year (range) | Water balance of about 1×10⁷ m³/year (Shirahata and Nagata 2009, as cited by Yoshimoto et al. 2016) divided by the area of the island; 400 is a guide to the lower bound of the long-term mean recharge rate (about 20 % of the precipitation; Shirahata 2025); 820 is the value of the numerical model of Tajima et al. (2022). Precipitation is about 2,000 mm/year (Ishida et al. 2010) |
| Seawater | 1025 kg/m³, sea level 0 m (no tide) | — |
| Initial state and period | Salt over the full depth up to sea level, then 60 years (output every year) | Until the salt-water volume settles (on the island modelled on Tarama Island the change in the last 10 years is at most 0.05 % of the change over 60 years) |

Rain is put into the ground with Green-Ampt of a large infiltration capacity and given as recharge (the precipitation
minus evapotranspiration is given directly; evapotranspiration is not computed). On the island modelled on Tarama
Island and on the cliff-coast and shallow-base islands the surface stays dry, so the time step is set by the stability
condition of the lateral groundwater flow (450–2100 s). On the low island with a raised sea level, the water table
reaches the ground near the coast and seepage less than 1 cm deep flows to the sea, so the three runs of the low island
use 500 s to keep the Courant number of that shallow-water flow below 1.

The three (hypothetical) islands of the sea-level-rise mock experiment:

| Island | Topography | Base of the aquifer | How the sea level is raised |
|---|---|---|---|
| Cliff coast (cliff) | The same as the base island modelled on Tarama Island | −45 m | From the state of the base island after 60 years, raise the sea at once by +0.5 or +1.0 m and run 60 years (restart from the saved state; the coastline does not move) |
| Shallow base (shallow) | The same | −8 m (the bottom of the lens reaches the base) | Likewise, from the state of the −8 m island after 60 years |
| Low island (low) | The ground rises from 0.3 m at the coast to 2.3 m at the centre | −45 m | Land below sea level becomes sea (80 % of the area remains at +0.5 m, 43 % at +1.0 m); for each sea level, run 60 years from an aquifer that is salt over its full depth |

The likely range of the global mean sea-level rise in 2100 (relative to 1995–2014) in the IPCC Sixth Assessment Report
is 0.44–0.76 m under SSP2-4.5 and 0.63–1.01 m under SSP5-8.5 (IPCC 2021; the values were checked against the summary by
the Hong Kong Observatory). The +0.5 m and +1.0 m of this example are guided by these numbers, and the example looks
at the response to a sea level raised at once, not to a sea level rising over time.

| File | Contents |
|---|---|
| `gen_case.py` | Writes the topography, soil thickness, sea mask and initial salt water to `data/` (called by make) |
| `param_tarama.txt` | The island modelled on Tarama Island (base). Saves the final state |
| `param_tarama_thick.txt`, `param_tarama_thin.txt` | The pairs within the literature ranges that make the lens thicker or thinner (K = 1×10⁻² with 820 mm/year, 3×10⁻² with 400 mm/year) |
| `param_cliff_050.txt`, `param_cliff_100.txt` | Cliff-coast island with sea level +0.5 and +1.0 m (from the saved state of param_tarama) |
| `param_shallow_000.txt`, `_050`, `_100` | Shallow-base island with sea level 0, +0.5 and +1.0 m |
| `param_low_000.txt`, `_050`, `_100` | Low island with sea level 0, +0.5 and +1.0 m |
| `obs/tarama_ec2000.csv` | Depth of the electrical conductivity 2,000 mS/m at 7 observation wells and 12 existing wells on Tarama Island (Tables 2 and 5 of Ishida et al. 2010), with the positions read from Fig. 3 |
| `plot_setup.py` | The schematic and setup figures above (drawn only from the inputs and the positions of the observation points; can be used before running; with the argument `en`, the English versions) |
| `plot_results.py` | The figures and tables of the results below (with the argument `en`, the English versions go to `en/figs/`); the figure of "From the tank to the island" also reads the results of freshlens_lab |

## How to run

```bash
cd examples/freshlens_island
make                       # links to the executables in bin/ and the inputs
python3 plot_setup.py en   # schematic and setup figures (can be drawn before running)
make -j4 run               # 11 runs (about 40 minutes with 4 in parallel, about 2.5 hours with 1)
(cd ../freshlens_lab && make && make run)   # the laboratory example used in "From the tank to the island" (2–3 minutes)
python3 plot_results.py en
```

The runs cover 60 years (output every year), so the time column on the screen and in Log.txt shows `***` once it passes
1,000 hours (a limitation of the display only; follow the progress in the % column).

## Results

### From the tank to the island

![The freshwater lenses of the tank and the island overlaid on common scales of size and time](figs/scale.png)

The steady state with 1/10 of the rain of the laboratory example [freshlens_lab](../../freshlens_lab/en/README.md) (a
tank 2.2 m between the partitions) and the freshwater lens of the island modelled on Tarama Island (5.7 km east-west),
overlaid on common scales of size and time. (a) When the distance from the centre is divided by the half-width and the
interface depth (below the reservoir level or the sea) by the central depth, the tank and both the east-west and
north-south axes of the island fall on the same curve √(1 − r²). (b) The fraction of salt water pushed out over time,
starting from salt water over the full thickness. Time is divided by T, the time it would take, if all the rain stayed,
to reach the final amount of salt water pushed out.

| | Tank (freshlens_lab) | Island (this example) |
|---|---:|---:|
| Half-width L | 1.1 m | 2,843 m (east-west), 2,055 m (north-south) |
| Recharge R | 6.8 mm/h | 500 mm/year |
| Hydraulic conductivity K | 1.7×10⁻⁴ m/s | 2×10⁻² m/s |
| ε (density of the salt water) | 0.03 (1030 kg/m³) | 0.025 (1025 kg/m³) |
| Effective porosity | 0.42 | 0.17 |
| Central interface depth: equation | 0.660 m (strip island) | 9.26 m (elliptical island) |
| Central interface depth: model | 0.652 m | 9.46 m |
| Departure from the curve √(1 − r²) (maximum for r ≤ 0.8) | 0.001 | 0.018 (east-west), 0.048 (north-south) |
| Central fresh-water thickness ÷ half-width | 0.61 | 0.006 (with the effective half-width) |
| Time scale T | 33 hours | 2.2 years |
| Times at which 50 %, 90 % and 99 % of the salt water has been pushed out | 0.71, 2.5, 9.5 T | 0.66, 1.9, 5.1 T |
| Period of the run | 600 hours (18 T) | 60 years (27 T) |

(The equation is d₀ = L √(R / (K ε (1 + ε))). For an elliptical island, L is the effective half-width
1 / √(1/A² + 1/B²) = 1,666 m (the exact solution of the elliptical island).)

- **Why the shapes agree**: in the solution of the Dupuit approximation with the Ghyben–Herzberg relation, the size L,
  the ratio of recharge to hydraulic conductivity R/K and the density difference ε enter only the central depth d₀, and
  the shape is set by √(1 − r²) alone (the mechanism is in "How a freshwater lens forms, and how ENCflow represents it"
  of [freshlens_lab](../../freshlens_lab/en/README.md)). The island is 1,500 times larger than the tank (by the effective
  half-width), but √(R/K) is 1/120, so the central depth is only 1,500 × 1/120 × 1.1 (the difference of ε) ≈ 14 times
  larger. The island model's centre is 0.2 m deeper than the equation because the effective position of the staircase
  coastline lies outside the ellipse ("The island modelled on Tarama Island compared with the observations" below).
- **How fast it forms**: T is almost equal to the time the rain takes to fill the fresh water of the lens (fresh-water
  volume ÷ (recharge × land area): 34 hours for the tank, 2.3 years for the island); in other words, effective
  porosity × mean lens thickness ÷ recharge. At first almost all the rain stays, along the dotted line; as the lens
  grows, the outflow to the sea increases and the curve levels off. Half of the salt water is pushed out at 0.71 T in the
  tank and 0.66 T on the island; the lens of the modelled island is half formed in 1.5 years and 90 % formed in about
  4 years.
- **The difference in the later stage**: later on, the tank approaches more slowly. Salt water is pushed out through
  the salt-water layer beneath the lens, and at the centre of the tank the layer left under the steady lens is only
  0.2 m (0.3 times the lens depth), harder to pass through than on the island (36 m, 3.8 times). In a trial run with the
  bottom of the tank 2 m lower (`sd0` 3.05, `salt_hgs0` 1.197 and `dt` 1.0 in param_steady), the steady central depth
  hardly changes (0.654 m), and the times for 50 % and 90 % become 0.63 and 1.85 T, close to the island (0.66 and
  1.92 T; 99 % is reached at 7.0 T, still later than the island's 5.1 T).
- **What changes with scale**: the central fresh-water thickness divided by the half-width is 0.61 for the tank and
  0.006 for the island; the island's lens is 100 times flatter and meets the premise of the Dupuit approximation (thin
  compared with its horizontal extent) much better. The error from vertical flow that stood out in the tank becomes small
  on the island ("What this model cannot represent" of [freshlens_lab](../../freshlens_lab/en/README.md)). Conversely,
  the transition zone of the tank is a few centimetres (the 30–40 minutes the resistance takes to change from the
  salt-water to the fresh-water value × the front speed of 0.11 m/h), about a tenth of the lens, while the mixing zone
  of the island is 5–10 m, half to about the same as the central lens thickness (about 10 m). Represented by a sharp
  interface, the answer depends on which surface of electrical conductivity it is compared with (this example uses the
  2,000 mS/m surface in the middle). The unevenness of recharge and hydraulic conductivity also matters on the island
  ("What this model cannot represent" below).

### The island modelled on Tarama Island compared with the observations

![The interface after 60 years and the observed 2,000 mS/m surface](figs/tarama.png)

The left panel shows the elevation of the interface against the elliptical radius (0 = centre, 1 = coast). The small
dots are the land cells of the model (circles = base pair, ▼ = thick side, ▲ = thin side), the band is the exact
solution over the literature ranges of hydraulic conductivity and recharge (the Dupuit–Ghyben–Herzberg solution of an
elliptical island; Strack's single potential), the dashed line is the exact solution of the base pair, the red dots
are the observation wells and the white dots the existing wells (estimated from the electromagnetic survey), all for
the 2,000 mS/m surface. The right panel shows the fresh-water thickness of the base pair with the observed depth of the
2,000 mS/m surface (m below sea level) written at each point.

Elevation of the 2,000 mS/m surface at the observation wells, and the model interface in the cell at that position (m):

| Well | Elliptical radius | Observed | Base | Thick side | Thin side |
|---|---:|---:|---:|---:|---:|
| 19T4 | 0.16 | −10.92 | −9.39 | −17.00 | −6.86 |
| 18T1 | 0.30 | −10.37 | −8.98 | −16.25 | −6.56 |
| 18T2 | 0.47 | −8.66 | −8.34 | −15.10 | −6.10 |
| 20T3 | 0.51 | −8.23 | −8.25 | −14.93 | −6.03 |
| 19T7 | 0.55 | −7.56 | −7.81 | −14.14 | −5.71 |
| 19T10 | 0.61 | −4.95 | −7.64 | −13.82 | −5.58 |
| 19T8 | 0.76 | −4.44 | −6.16 | −11.16 | −4.50 |

| Model − observed (m): mean, RMS | Base | Thick side | Thin side |
|---|---:|---:|---:|
| 7 observation wells | −0.21, 1.45 | −6.75, 6.81 | +1.97, 2.57 |
| 12 existing wells (estimated from the electromagnetic survey) | +0.15, 1.57 | −5.78, 5.88 | +2.12, 2.77 |
| 19 points | +0.02, 1.53 | −6.14, 6.24 | +2.07, 2.70 |

(A positive value means that the model interface is shallower than observed.)

- The base pair (middle values of the literature, not chosen to fit the observations) has on average the same depth as
  observed at the 19 points (difference +0.02 m), but the point-by-point difference has an RMS of 1.5 m. At the centre
  of the island (observation wells 19T4 and 18T1, wells 306 and 106) the model is 1.4–2.9 m too shallow, also 2.3 m too
  shallow at the northern well 102, and 1.2–2.8 m too deep near the southeastern, eastern and southwestern coasts
  (19T10, 19T8, 403, 405) and at 302 in the northwest. The observed lens is more pointed, deep at the centre and shallow
  at the margins, with its centre shifted to the north.
- This difference does not go away by choosing other values. Even when the ratio of recharge to hydraulic conductivity
  in the exact solution of the same ellipse is chosen to fit the 19 points best (a ratio 13 % larger than the base
  pair), the RMS is 1.48 m, hardly different from the 1.55 m of the exact solution of the base pair. It is a difference
  of shape caused by the simplification to a symmetric ellipse and a uniform aquifer.
- At both ends of the literature ranges the model departs from the observations. The thick side (K = 1×10⁻² m/s,
  820 mm/year) puts the interface 6.1 m deeper on average, and the thin side (3×10⁻², 400) 2.1 m shallower. The ranges
  of hydraulic conductivity and recharge in the literature alone make the depth of the interface at the centre differ
  by a factor of 2.5, from 6.8 to 16.8 m (exact solution).
- The model compared with the exact solution of the same ellipse: the interface at the centre is 0.15–0.35 m deeper in
  the model (+2 % in lens thickness), and the fresh-water volume (effective porosity × the sum of the fresh-water
  thickness) is 7 % larger (21.2 million m³ for the base pair against 19.8 million m³ for the exact solution evaluated
  at the centres of the land cells). This is because the effective position of the staircase coastline lies outside
  the ellipse, the same finding as in [test/freshlens](../../../test/freshlens/en/README.md).
- The salt-water volume has settled after 60 years (the change in the last 10 years is 0.01–0.05 % of the change over
  60 years). In the cells next to the sea, 100,000–200,000 m³ of salt water per year goes in and out (1.3 % of the
  recharge; the net is zero), a characteristic of the discretization in which the sea boundary and the lateral flow of the salt zone
  evaluate the head of the same cell at different moments ("Limits" in [the subsurface sea boundary of the fresh and salt water models](../../../docs/en/users_guide/salt_models.md#6-subsurface-sea-boundary)).

### The mock experiment of sea-level rise

![Fresh-water volume after 60 years with sea level 0, +0.5 and +1.0 m, and north-south sections through the centre of the island](figs/slr.png)

The left panel shows the fresh-water volume after 60 years (ratio to sea level 0 m); the three panels on the right are
north-south sections through the centre of the island (the fresh water at sea level 0 m is filled, and the interface
and water table at +1.0 m are drawn as dashed lines).

| Island | Sea level | Island area (km²) | Fresh-water volume (million m³) | Ratio to 0 m | Ratio, exact solution of the same shape | Water table at the centre (m) | Interface at the centre (m) |
|---|---|---:|---:|---:|---:|---:|---:|
| Cliff coast | 0 m | 18.44 | 21.22 | 1 | 1 | 0.236 | −9.46 |
| | +0.5 m | 18.44 | 21.27 | 1.002 | 1.000 | 0.737 | −8.98 |
| | +1.0 m | 18.44 | 21.27 | 1.003 | 1.000 | 1.237 | −8.48 |
| Shallow base | 0 m | 18.44 | 20.47 | 1 | 1 | 0.238 | −8.00 (base) |
| | +0.5 m | 18.44 | 20.93 | 1.023 | 1.017 | 0.738 | −8.00 (base) |
| | +1.0 m | 18.44 | 21.19 | 1.035 | 1.025 | 1.237 | −8.00 (base) |
| Low island | 0 m | 18.44 | 21.22 | 1 | 1 | 0.236 | −9.46 |
| | +0.5 m | 14.84 | 14.22 | 0.670 | 0.729 | 0.705 | −7.69 |
| | +1.0 m | 7.96 | 5.46 | 0.257 | 0.276 | 1.150 | −4.98 |

(The fresh-water volume is effective porosity × the sum of the fresh-water thickness. The exact solution is the
Dupuit–Ghyben–Herzberg solution of an elliptical island; for the low island it is taken for the ellipse of the land that
remains.)

- **Cliff-coast island**: the whole lens rises with the sea, and the fresh-water volume hardly changes (+0.2 %, +0.3 %).
  If the coastline and the recharge do not change and the interface does not reach the base of the aquifer, the shape
  of the lens in the exact solution does not depend on the sea level either. This is an island set by recharge, whose
  water table can rise with the sea (flux-controlled in Werner and Simmons 2009, recharge-limited in Michael et al.
  2013).
- **Shallow-base island**: as the sea rises, the thickness of aquifer available to fresh water (sea level − base)
  increases and the range where the base cuts the lens narrows, so the fresh-water volume increases slightly (+2.3 %,
  +3.5 %; +1.7 % and +2.5 % in the exact solution). This holds where the ground is high and the water table can rise
  freely.
- **Low island**: land below sea level becomes sea, and with the island area reduced to 80 % and 43 %, the fresh-water
  volume falls to 67 % and 26 %. It falls more than the area because the lens also becomes thinner with the size of the
  island (in the exact solution the volume is proportional to the cube of the size of the island: 73 % and 28 %). On
  low land at the coast the water table reaches the ground and seepage flows to the sea (34 cells at +0.5 m, 26 cells
  at +1.0 m), so the water table is capped by the topography (topography-limited in Michael et al. 2013). The modelled
  ratio is smaller than the exact one, presumably because of this cap (the exact solution does not consider the height
  of the ground).

![Fresh-water volume over time after the sea level is raised at once](figs/slr_time.png)

- **Change over time**: when the sea level is raised at once, the water table of the cliff-coast and shallow-base
  islands rises by the full amount within the first year (the output interval), the interface of the cliff-coast
  island rises by about 90 % of that amount, and the rest catches up over decades (the fresh-water volume changes by less
  than 1 %). On the shallow-base island the fresh water increases to +3.0 % and +5.2 % in the first year, then decreases
  slowly over decades and is still changing a little after 60 years (the change of the salt-water volume in the last 10
  years is 0.5 % of the change over 60 years). The lens adjusts to a new sea level much faster than the decades the sea
  takes to rise by some tens of centimetres, so within this simplification a comparison of steady states for each sea
  level is a guide to the response to a slowly rising sea.

## Why Tsuken Island was not compared

For the freshwater lens of Tsuken Island (Uruma City, area 1.9 km²) there is one report on groundwater development
with collecting wells (Kishi et al. 1998), and the extent (600 m north-south × 200 m east-west, about 97,000 m³) and
thickness of the lens are given only in figures. Mudstone of the Shimajiri Group crops out in the southwest of the
island, the Ryukyu limestone is at most about 20 m thick, and its base (with a point at −16.5 m) dips to the east with a
shallow valley, so the shape of the lens is set by the topography of the base (bounded by the base on the west side and
by brackish water on the east, a "freshwater prism"). The hydraulic conductivity from pumping tests is 10⁻³ to
10⁻⁴ m/s, and the effective porosity and recharge (800 mm/year) are assumed values. A look-alike island with an
ellipse and a uniform aquifer can produce neither this shape nor numbers to compare, so no quantitative comparison was
made. The depth of the base (−16.5 m) was used only as a guide for placing the "shallow-base island" of the
sea-level-rise mock experiment (the base of −8 m in the example was chosen so that the bottom of the lens for the
hydraulic conductivity and recharge of Tarama Island reaches the base; it is not a value of Tsuken Island).

## What this model cannot represent (differences from the real phenomena)

- **Sharp interface and the observed definition**: the interface of the model is a boundary at which salt and fresh
  water do not mix. On Tarama Island a mixing zone 5–10 m thick lies around the fresh-salt boundary (Ishida et al.
  2010), and the range below 200 mS/m, a guide for water usable for irrigation (the definition of fresh water in Ishida
  et al. 2011 and 2013; the upper part of the lens), lies a few metres shallower than the 2,000 mS/m surface (midway
  between seawater and fresh water; the middle of the mixing zone). This example compares with the 2,000 mS/m surface.
  It cannot be compared with the volume of fresh water below 200 mS/m (about 6.8 million m³; Ishida et al. 2011). Tajima et al. (2022) showed that the lens volume of an analytic solution of the same type is
  about six times that of a numerical model that resolves the mixing.
- **Uniform aquifer**: the centre of the real lens is shifted slightly to the north (northwest). Ishida et al. (2010)
  point to the higher recharge potential under the old dunes about 30 m high in the north, and Shirahata et al. (2019)
  to the smaller hydraulic conductivity in the north (a difference of 3 to 4 times between places, from the tidal
  response), as factors consistent with the shift. The hydraulic conductivity from pumping tests also differs widely
  between places: 8.8×10⁻² m/s in the west, 2.5×10⁻⁴ in the north and 8.0×10⁻³ in the east (Nagata et al. 1988, as
  cited by Ishida et al. 2010). An elliptical, uniform island can only produce a symmetric lens.
- **Discretization error**: with Δx = 200 m (1/10 of the short semi-axis) the lens thickness has an error of a few
  percent (in [test/freshlens](../../../test/freshlens/en/README.md), the circular island at the same grid ratio differs
  from Strack's solution by −2.75 % in the gradient of Φ).
- **Constant recharge**: seasonal and year-to-year differences in rain, the temporary thickening of the lens by
  typhoon rain (about 1.6 m in Ishida et al. 2013), evapotranspiration and land use are not represented. Neither is the
  tide (the tidal amplitude of the groundwater level at the centre of the island is a few centimetres; Ishida et al.
  2013).
- **The sea-level rise is a mock experiment raised at once**: the real sea level rises over decades, with changes in
  recharge and pumping during that time. Seawater infiltrating from storm-surge overtopping, the widening of the
  transition zone and changes of evapotranspiration are not handled. The low island, whose coastline moves, is a
  comparison of steady states computed from a fully salt aquifer for each sea level (because when restarting from a
  saved state with a changed sea mask, the newly created sea cells do not get the water column of the sea; developer.md
  sec. 149).
- **Seepage on the coast of the low island**: on the low island with a raised sea level, the water table reaches the
  ground in the land cells at the coast, and the seepage flows to the sea as shallow-water flow. The head of these cells
  includes the ponded depth, and the inland interface follows the Ghyben–Herzberg relation (mean −0.003 m, at most
  0.004 m; the cells next to the sea are within 0.07 m with the head that includes the ponded depth). Measured with the
  water table derived from the output Hg, the cells next to the sea seem up to 0.5 m off, because at the time of output
  the cell is slightly below full and the ponded depth is not part of the head (a difference in how it is measured).

## Notes

- **Comparison with the observation points**: the positions of the observation points were read from Fig. 3 of
  Ishida et al. (2010), and the model is compared using the value of the cell containing each position (Δx = 200 m).
  The elliptical radius is the square root of the sum of squares of the east-west and north-south positions of a point,
  each divided by the semi-axis of the ellipse.
- **Fresh-water volume**: effective porosity × the sum of the fresh-water thickness, counted over the land cells
  including those next to the sea.
- **Branches of the sea-level rise**: +0.5 and +1.0 m of the cliff-coast island start from the saved state of the
  island modelled on Tarama Island (tarama) after 60 years, and +0.5 and +1.0 m of the shallow-base island from the
  saved state of the run at sea level 0 m (shallow_000) after 60 years (make copies the saved states). The low island is
  computed for 60 years from an aquifer that is salt over its full depth for each sea level, because when restarting
  from a saved state with a changed sea mask, the newly created sea cells do not get the water column of the sea
  (developer.md sec. 149).
- **Time step**: the islands whose surface stays dry use 450–2100 s by the stability condition of the lateral
  groundwater flow; the three runs of the low island, where the water table reaches the ground, use 500 s for the
  Courant number of the shallow-water flow.
- **The figure of "From the tank to the island"** reads the steady state with 1/10 of the rain (result_steady) of the
  laboratory example freshlens_lab, so run that example first. If it has not been run, only this figure is skipped. The
  fraction of salt water pushed out comes from the salt-water ledger salt.csv, interpolated linearly between records
  (1 year = 0.44 T on the island, 5 hours = 0.15 T in the tank).

## Entry points for sensitivity experiments

- `gw_ksh_mmh` (hydraulic conductivity) and `prval` (recharge): the depth of the steady lens is proportional to
  √(recharge ÷ hydraulic conductivity) (param_tarama_thick and thin are the two ends of the literature ranges).
- `A` and `B` of gen_case.py (the semi-axes of the ellipse): the depth of the steady lens is proportional to the size
  of the island ("From the tank to the island").
- `sy0` (effective porosity): the shape of the steady lens does not change; only how fast it forms does.
- `VARIANTS` (the base of the aquifer) and `SEALEVELS` (the sea level) of gen_case.py and the ground of the low island:
  the types of response to sea-level rise.
- `salt_rhos` (density of seawater): the depth of the lens is proportional to 1/ε.

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) — settings and accuracy limits of the fresh and salt water layers
- [test/freshlens](../../../test/freshlens/en/README.md) — verification against the analytic solutions of the steady freshwater lens
- [examples/freshlens_lab](../../freshlens_lab/en/README.md) — comparison with a laboratory experiment (Ishida et al. 2016) (the mechanism part: how a freshwater lens forms and how ENCflow represents it)
- developer.md sec. 149 (the record of this example; Japanese only)

## References

- Ishida, S., Tsuchihara, T., Yoshimoto, S., Minakawa, H., Masumoto, T. and Imaizumi, M. (2010): Shape of the freshwater lens on Tarama Island, Okinawa Prefecture (in Japanese). *Technical Report of the National Institute for Rural Engineering*, 210, 1–9. https://doi.org/10.24514/0002001387
- Ishida, S. et al. (2011): Estimation of the freshwater lens volume on Tarama Island, Okinawa Prefecture (in Japanese). *Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering*, 79(3), 157–168. https://doi.org/10.11408/jsidre.79.157 (abstract only checked)
- Ishida, S., Yoshimoto, S., Shirahata, K., Tsuchihara, T. and Imaizumi, M. (2013): A method for monitoring the dynamics of a freshwater lens by continuous measurement of electrical conductivity at depth (in Japanese). *Technical Report of the National Institute for Rural Engineering*, 214, 163–173. https://doi.org/10.24514/0002001675
- Yamada et al. (2009): The Quaternary Ryukyu Group on Tarama Island and its hydrogeological features (in Japanese). *Abstracts of the Annual Meeting of the Geological Society of Japan*, 2009, O-91.
- Shirahata, K., Yoshimoto, S., Tsuchihara, T. and Ishida, S. (2019): Estimation of hydraulic constants of a coastal aquifer by the tidal response method combined with a frequency separation optimized for the dominant tides (in Japanese). *Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering*, 87(1), I_51–I_60.
- Yoshimoto, S., Asai, K., Tsuchihara, T., Shirahata, K. and Ishida, S. (2016): Estimation of groundwater residence time in a freshwater lens in an area of Ryukyu limestone (in Japanese). *Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering*, 84(2), I_159–I_174. https://doi.org/10.11408/jsidre.84.I_159
- Shirahata, K. (2025): Understanding of the recharge characteristics of freshwater-lens groundwater resource by multiple-depth continuous EC observations (in Japanese). *Abstracts of the 2025 Annual Meeting of the Japanese Society of Irrigation, Drainage and Rural Engineering*, [2-2], 101–102.
- Tajima, S., Liu, J. and Tokunaga, T. (2022): Estimating freshwater lens volume in highly permeable aquifers. *Hydrological Research Letters*, 16(1), 12–17. https://doi.org/10.3178/hrl.16.12
- Kishi, K., Hamatani, D., Nagata, J., Haraguchi, Y. and Kusumoto, M. (1998): Groundwater development from a freshwater lens with collecting wells on Tsuken Island, Okinawa Prefecture (in Japanese). *Journal of the Japan Society of Engineering Geology*, 39(3), 298–305. https://doi.org/10.5110/jjseg.39.298
- IPCC (2021): Summary for Policymakers. In: *Climate Change 2021: The Physical Science Basis*. Contribution of Working Group I to the Sixth Assessment Report (range of sea-level rise in B.5.3; the values were checked against the summary by the Hong Kong Observatory, https://www.hko.gov.hk/en/climate_change/proj_global_sea_level.htm; the report text itself was not checked).
- Werner, A. D. and Simmons, C. T. (2009): Impact of sea-level rise on sea water intrusion in coastal aquifers. *Ground Water*, 47(2), 197–204. (abstract only checked)
- Michael, H. A., Russoniello, C. J. and Byron, L. A. (2013): Global assessment of vulnerability to sea-level rise in topography-limited and recharge-limited coastal groundwater systems. *Water Resources Research*, 49(4), 2228–2240. (abstract only checked)
