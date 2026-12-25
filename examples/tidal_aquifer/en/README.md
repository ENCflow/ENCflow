# tidal_aquifer — tidal response of a coastal aquifer, and the cutoff wall of a subsurface dam

English mirror of [examples/tidal_aquifer/README.md](../README.md)

The water level of a well near the coast rises and falls with the tide. In the southwestern islands of Japan there are
**subsurface dams** that store groundwater behind a cutoff wall built in the ground, and for the
saltwater-intrusion-barrier type, which stops seawater from entering, the function of the wall is monitored through the
tidal response of wells on both sides of it. This example, on a schematic cross-section and plan modelled on a coastal
aquifer of Ryukyu limestone,

1. compares how the tide propagates into the aquifer with the analytic solution and obtains the hydraulic properties
   back by the tidal method,
2. looks at the tidal response across a cutoff wall (reflection at the wall, periods when the fresh water flows over the
   crest and periods when it does not, and a wall with a gap), and
3. looks at the salt water left inland of a cutoff wall built in an aquifer that is already salinized.

The values are schematic, chosen to make the phenomena easy to see; it does not reproduce a real subsurface dam. The
cutoff wall is taken as a wall that passes no water at all. The example that gives the wall a leakage and compares the
relation between the tidal response and the hydraulic conductivity of the wall with field observations is
[subsurface_dam](../../subsurface_dam/en/README.md).

**Key results** (the numbers are under "Results" below)

- In the aquifer without a wall, the tidal amplitude decays exponentially inland and the phase lag grows in proportion
  to the distance, following the Jacob–Ferris solution. The diffusivity obtained from the amplitude ratio and the phase
  difference of two wells agrees with the model value to about 1 %. The amplitude itself, however, comes out 3 % smaller
  than the solution near the coast.
- Seaward of the wall, the oscillation reflected at the wall is superposed and the amplitude becomes 1.8 times that
  without a wall. Obtaining the diffusivity with the formulas for an aquifer without reflection gives +41 % from the
  amplitude and −26 % from the phase, and the two values disagree.
- While fresh water flows over the crest, a small tidal response appears at the inland well even with an intact wall
  (amplitude ratio 0.013–0.015). When dry-season pumping lowers the level below the crest, the ratio becomes 0. This
  corresponds to why periods without overflow are used to assess the function of the wall.
- With a 60 m gap at the centre of the wall, the amplitude ratio is 0.50 for the well pair in front of the gap and 0.020
  (inland amplitude 1 mm) for a pair 200 m away. A well pair detects the gap only within about 200 m of it.
- When a wall is built in a salinized aquifer, 30 % of the inland salt water remains after 10 years (10 % without the
  wall). Still, close to 70 % is pushed above the crest and crosses the wall. Without `f_salt_sill = 1`, which keeps the
  salt water below the crest from crossing the wall, the salt surface next to the wall falls to 2.4 m below the crest.
- The wall in the model passes no water at all, so the hydraulic conductivity of the wall cannot be obtained from the
  amplitude ratio (Shirahata et al. 2024) in this example (the example that gives the wall a leakage is
  [subsurface_dam](../../subsurface_dam/en/README.md)).

**Contents**

- [What happens in real coastal aquifers and subsurface dams](#what-happens-in-real-coastal-aquifers-and-subsurface-dams)
- [Mechanisms needed to reproduce it](#mechanisms-needed-to-reproduce-it)
- [Geometry and setup](#geometry-and-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Notes](#notes)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)
- [Related documents](#related-documents)

## What happens in real coastal aquifers and subsurface dams

- **Well levels rising and falling with the tide**: in an aquifer facing the sea, the tide of the sea passes into the
  groundwater, and the level of a well near the coast rises and falls with the period of the tide. The oscillation
  becomes smaller and later inland. Ferris (1951), using the fact that the decay and the lag are set by the ratio of the
  transmissivity to the storage coefficient of the aquifer (the solution of Jacob 1950), summarized a method to obtain
  the transmissivity from the amplitude ratio and the time lag of wells (the tidal method).
- **Subsurface dams in the southwestern islands**: a subsurface dam is a facility that builds a vertical wall in the
  ground, stops the flow of groundwater and stores groundwater in the pores of the ground (BRAIN 2023). In the
  southwestern islands, permeable strata are widespread and rivers do not form, so some areas have to seek their sources
  of agricultural water in groundwater (Shirahata et al. 2024), and in the Okinawa and Amami regions subsurface dams
  holding several million tonnes of water are used as sources of agricultural water (BRAIN 2023). On Miyako Island,
  subsurface dams were built by the national irrigation and drainage project "Miyako" from 1987 (MAFF 2019), and two more,
  the Nakahara and Hora subsurface dams, are being built now (national irrigation and drainage project "Miyako-Irabu",
  planned for FY2009–FY2028; MAFF 2024). The ground of Miyako Island consists of Ryukyu limestone (the aquifer) over the
  impermeable mudstone of the Shimajiri Group, and the cutoff wall of the Hora subsurface dam is a row of soil-cement
  columns 0.55 m in diameter built down into the mudstone at depths of 23–26 m (Terui et al. 2025).
- **Monitoring the cutoff wall**: the wall is underground, and its state cannot be checked by seeing or touching it
  (BRAIN 2023). NARO developed a method to monitor the function of the wall continuously by comparing the tidal
  response of well levels on the seaward and inland sides of the wall. The amplitudes are obtained from records of a
  fixed length in periods when the water level is below the crest and does not overflow, and if the amplitude ratio
  (inland / seaward) is larger than in the intact state, the function may be impaired (NARO 2023). In observations, the
  inland well behind a normal wall showed no tidal response, while where a horizontal borehole that keeps a coastal
  spring flowing passes through the wall, the tidal response reached the inland side too. Without the reflection at the
  face of the wall, the hydraulic conductivity of the wall obtained from the amplitude ratio came out more than an order
  of magnitude too small (Shirahata et al. 2024).
- **Salt water left in the reservoir**: at the saltwater-intrusion-barrier subsurface dam studied by Shirahata et al.
  (2024), the managers grasp the distribution of the salt water left deep in the reservoir at construction by periodic
  surveys and operate the dam while checking the function of the wall. At the Komesu subsurface dam (Itoman, Okinawa),
  the distribution of the residual saltwater mass had not spread more than ten years after the wall was closed, a rise
  of electrical conductivity along the wall during rainfall was captured, and it is inferred that the residual salt
  water is pushed up during overflow (Yoshimoto et al. 2015).

## Mechanisms needed to reproduce it

![Schematic of the mechanisms](figs/mechanism.png)

Schematic of a real coastal aquifer and subsurface dam (not a model result; the scale is exaggerated). (a) The tide
passes from the sea into the aquifer; the range of the water table narrows inland and its peaks come later. Below the
coast, seawater creeps along the base of the aquifer as a saltwater wedge. (b) A saltwater-intrusion-barrier subsurface
dam. The cutoff wall is built down into the impermeable mudstone and stops the wedge. In the wet season the inland fresh
water flows over the crest (overflow), and the top of the salt water left in the reservoir tilts upward toward the wall;
the part pushed above the crest spills over. (c)–(e) Tidal response of two wells across the wall. With an intact wall
and no overflow the inland well hardly oscillates; during overflow a small oscillation passes through the layer of water
over the crest; near a gap in the wall the inland well also oscillates strongly.

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Variation of the sea level | The level of the sea cells follows the tide time series (a sine of the M2 constituent as a polyline of 36 points per cycle) | `fn_tide` (`&list_tide`, `titype = 2`), sea mask `fn_sw` (`f_masktype = 2`) |
| Exchange of water between the sea and the aquifer (the tide passes into the groundwater) | The subsurface sea boundary of the fresh and salt water layers. A sea cell is a prescribed head that is salt water from the base of the land cell up to the tide level; salt water moves both ways, fresh water only leaves the land | `fn_salt` (`&list_salt`), `f_salt_gw = 1` |
| Groundwater flow in the aquifer | Lateral groundwater flow (a single unconfined layer, nonlinear Boussinesq with the Dupuit approximation) | `f_gwlateral = 1`, `gw_ksh_mmh` (hydraulic conductivity), `sy0` (specific yield) |
| The boundary between fresh and salt water (saltwater wedge, remaining salt water) | The subsurface salt zone of the fresh and salt water layers (sharp interface; thickness of salt water and the buoyancy term) | `f_salt_gw = 1`, `salt_rhos`, initial salt water `fn_salt_hgs0` |
| Recharge by rain | All the rain goes underground in the same step (infiltration capacity much larger than the rain) | `&list_precip` (`prval`), `f_gwvertical = 2`, `gw_ksv_mmh` |
| A cutoff wall built down into the mudstone | The aquifer base of the wall column is raised to the crest (no water passes below the crest) | soil depth `fn_sd` (the wall column is "ground − crest") |
| Salt water below the crest does not cross the wall | The sill at a step in the aquifer base (acts on the salt zone only) | `f_salt_sill = 1` |
| Pumping from the reservoir | Withdrawal from a group of cells (the total amount is given) | `f_gwpump = 1`, `fn_gwp_cell`, `gwp_q0` |
| Continuing from the wet season into the dry season | Branching by restarting from a saved state | `f_state_save = 1`, `f_state_restore = 2` |

## Geometry and setup

![Setup](figs/setup.png)

The setup of the runs, drawn only from the input written by gen_case.py (not a model result). (a) Cross-section. The two
western columns are sea, followed by 2000 m of land with the ground at +5 m and the aquifer base at −15 m. In the runs
with the wall, the aquifer base of the column 300–320 m from the coast is raised to the crest at +1.0 m. The well pair
across the wall is at the cell centres 10 m from the wall, and the dry-season pumping is the band 500–1500 m from the
coast. (b) Plan. The run with a 60 m (3-row) gap at the centre of the wall (plan_gap); the intact-wall run (plan_intact)
has no gap. (c) The tide input (first 2 cycles).

| Item | Value | Source and basis |
|---|---|---|
| Ground | Flat terrace at +5 m (the coast is a cliff), aquifer base −15 m | Assumed. The ground of Miyako Island consists of Ryukyu limestone (the aquifer) over the mudstone of the Shimajiri Group (impermeable), and the cutoff wall is built down into the mudstone (Terui et al. 2025) |
| Hydraulic conductivity K | 1×10⁻² m/s | Lower side of the pumping tests 1.05–2.91×10⁻² m/s and tidal responses 0.72–2.7×10⁻² m/s on Tarama Island (the sources of [freshlens_island](../../freshlens_island/en/README.md)) |
| Specific yield | 0.2 | 12–26 % on Tarama Island (same) |
| Recharge | 800 mm/year (the wet-season runs) | Close to the 820 mm/year of the numerical model of Tarama Island (same) |
| Tide | M2 constituent (period 12.42 h), amplitude 0.5 m | Assumed |
| Seawater | 1025 kg/m³ | — |
| Cutoff wall | The column 300–320 m from the coast, crest +1.0 m | Assumed. The crest is higher than high tide and the mean sea level, so the wall works both as a saltwater-intrusion barrier and as a storage dam |
| Grid | Δx = 20 m. The section has 2000 m of land (the east end is a groundwater divide); the plan has 600 m of land × 1220 m along the coast | — |

The cutoff wall is represented by raising the aquifer base of the wall column to the crest (the soil depth fn_sd is set
to "ground − crest"; nothing passes below the crest). A real cutoff wall is a row of soil-cement columns 0.55 m in
diameter (Terui et al. 2025), while in the model it is a wall one cell (20 m) wide. The rule `f_salt_sill = 1`, which
keeps the salt water below the crest from crossing the wall (fresh and salt water layers;
[the salt-water chapter of the users guide](../../../docs/en/users_guide/salt.md)), is used.

There are 10 runs:

| Run | Content |
|---|---|
| `natural` | No wall. A saltwater wedge forms in 6 years from fresh water with the water table at 0 m (fixed sea level) |
| `natural_tide` | From `natural` after 6 years, 30 days with the tide |
| `dam` | With the wall. 6 years from fresh water with the water table at 0 m (salt water enters only seaward of the wall) |
| `dam_wet` | From `dam` after 6 years, 30 days with the tide and continued recharge (a period when the inland fresh water flows over the crest) |
| `dam_dry` | From `dam` after 6 years, 120 days with the tide, no recharge and pumping equal to 5 mm/day over the band 500–1500 m from the coast (dry season) |
| `plan_intact`・`plan_gap` | Plan. An intact wall and a wall with a 60 m gap at the centre. To look only at the tidal signal, the aquifer is salt water over its full thickness with no recharge |
| `salinized_nodam`・`salinized_dam`・`salinized_dam_nosill` | At first, salt water up to sea level over the whole land (a salinized aquifer). 10 years without the wall, with the wall (`f_salt_sill = 1`) and with the wall (`f_salt_sill = 0`) |

| File | Content |
|---|---|
| `gen_case.py` | Writes the topography, soil depth, sea mask, initial salt water, pumping cells and the `&list_tide` of the tide to `data/` (called by make) |
| `param_*.txt` | The 10 runs above |
| `plot_setup.py` | The schematic and setup figures above (drawn from the input only; usable before running; with `en`, the English version) |
| `plot_results.py` | The result figures and tables below (with the argument `en`, the English version to `en/figs/`) |

## How to run

```bash
cd examples/tidal_aquifer
make                      # links to the executable in bin/ and the input
python3 plot_setup.py     # schematic and setup figures (can be drawn before running)
make -j4 run              # the 10 runs (about 20 minutes with 4 in parallel, about 1 hour one at a time)
python3 plot_results.py
```

`natural_tide` starts from the saved state of `natural`, and `dam_wet` and `dam_dry` from that of `dam` (make copies the
saved state before running them).

## Results

### Well levels over time

![Well levels over time](figs/wells.png)

(a) Levels of the sea and the wells in the aquifer without a wall, over 2 cycles from day 29 of the tide. The well
amplitude is 0.40 m (80 % of the sea) at 20 m from the centre of the sea cell, 0.19 m at 100 m, 0.07 m at 200 m and
0.03 m at 300 m, smaller inland, and the peaks come later. The mean level is higher inland because of the recharge.
(b)–(e) In the dry season of the aquifer with the wall (`dam_dry`), the oscillation of the two wells across the wall
(10 m from the wall) after removing the mean and a linear trend (the drawdown by pumping). The seaward well rises and
falls by ±5 cm whether or not the water overflows. The inland well rises and falls by about ±0.5 mm on day 3, while the
fresh water flows over the crest (about 2 hours later than the seaward well), and does not oscillate at all on day 30,
after the overflow has stopped.

### Aquifer without a wall: the saltwater wedge and the tidal method

![Saltwater wedge and tidal response of the aquifer without a wall](figs/natural.png)

(a) After 6 years the saltwater wedge almost coincides with the Dupuit–Ghyben–Herzberg solution for a strip with
recharge (Strack 1976; with the coast at the centre of the sea cell and the divide at the east end). The toe of the
wedge is 670 m from the west edge of the land (solution 671 m), the water table differs from the solution by 0.01 m or
less and the fresh-salt interface by 0.1 m or less.

| Distance from the west edge of the land | 110 m | 310 m | 510 m | East end |
|---|---:|---:|---:|---:|
| Water table (solution) | 0.172 m (0.170) | 0.271 m (0.271) | 0.336 m (0.335) | 0.521 m (0.520) |
| Interface (solution) | −6.88 m (−6.80) | −10.88 m (−10.82) | −13.47 m (−13.42) | — |

(b)(c) Amplitude and phase lag from fitting a mean, a linear trend and sines of M2 and twice its frequency to the water
level of each cell over the last 4 cycles of the 30 days with the tide. Measured from the centre of the sea cell, the
amplitude decays exponentially and the phase lag grows in proportion to the distance, following the Jacob–Ferris
solution h = A e^(−kx) sin(ωt − kx), k = √(ω/2D) (D is the 0.769 m²/s of the paragraph below; why the centre of the sea
cell is the coast is explained in [test/gwtide](../../../test/gwtide/en/README.md)). The amplitude, however, is 3 %
smaller than the solution near the coast (0.401 m at the first land cell, solution 0.413 m), and the difference shrinks
inland (1.3 % at 600 m from the centre of the sea cell). In an aquifer of salt water over its full thickness
(test/gwtide) the difference is within 0.6 %, so it appears to come from the exchange at the sea boundary when the top
of the coastal cell holds fresh water (only salt water enters the land from the sea, and fresh water only leaves the
land).

**Tidal method**: from the amplitude ratio and the phase difference of two wells (distance Δx), the diffusivity D is
obtained by D = ωΔx² / (2 (ln(A₁/A₂))²) and D = ωΔx² / (2 Δφ²), and converted to the hydraulic conductivity by
K = D·Sy / b.

| Well pair (from the centre of the sea cell) | Amplitude | Phase difference | D (from amplitude) | D (from phase) | K (b = 15 m) |
|---|---|---:|---:|---:|---:|
| 60 m, 160 m | 0.274 m, 0.106 m | 0.954 rad | 0.773 m²/s | 0.772 m²/s | 1.03×10⁻² m/s |
| 120 m, 320 m | 0.155 m, 0.023 m | 1.905 rad | 0.771 m²/s | 0.774 m²/s | 1.03×10⁻² m/s |
| 220 m, 420 m | 0.060 m, 0.009 m | 1.902 rad | 0.769 m²/s | 0.777 m²/s | 1.03–1.04×10⁻² m/s |

The values from the amplitude and from the phase agree to about 1 %, and K comes out 3–4 % larger than the given
1×10⁻² m/s. This is because the thickness below sea level, 15 m, is used for b in the formula. With the fresh and salt
water layers, the diffusivity where salt water is present is K(b + εb_s)/Sy (b is the saturated thickness, b_s the
thickness of salt water, ε = 0.025), and in the wedge, where the Ghyben–Herzberg relation holds,
b + εb_s = (1 + ε) × 15 m, so D = 0.769 m²/s. The values of the tidal method agree with it to about 1 %.

### Tidal response across the wall (section)

![Aquifer with a cutoff wall and the tidal response across the wall](figs/dam.png)

(a) After 6 years, the water table of the reservoir is 1.113 m next to the wall, 1.255 m at 1000 m and 1.331 m at the
east end, and fresh water flows over the crest +1.0 m to the seaward side (overflow). Salt water is only on the seaward
side of the wall, and the interface next to the wall is at −10.45 m. No salt water enters inland of the wall.

(b) Amplitude during the overflow (`dam_wet`). The amplitude seaward of the wall follows the solution of a finite aquifer
closed at the face of the wall, h = A Re[cosh(κ(L−x))/cosh(κL) e^(iωt)] (κ = (1+i)k, L from the centre of the sea cell to
the face of the wall), and is 4.96 cm next to the wall (3.7 % smaller than the solution 5.15 cm; the difference near the
coast above remains as it is). This is 1.8 times the 2.78 cm at the same place in the run without a wall: the
oscillation reflected at the wall is superposed. The amplitude at the inland
well is 0.76 mm (amplitude ratio 0.015): the tide passes slightly through the thin layer of water flowing over the
crest.

**Tidal method without the reflection**: applying the formulas for an aquifer without reflection to a well pair seaward
of the wall (100 m and 260 m from the centre of the sea cell) gives D = 1.09 m²/s from the amplitude (+41 % of the
0.77 m²/s obtained in the run without a wall) and 0.57 m²/s from the phase (−26 %). The superposed reflection shifts the
decay of the amplitude and the growth of the phase lag away from the relation for an aquifer without reflection. In an
aquifer without reflection the values from the amplitude and from the phase agree (the table above), so a disagreement
between the two is itself a sign of the reflection.

(c)(d) Mean water level and amplitude ratio for every 2 cycles (about 1 day) in the dry season (`dam_dry`; recharge
stopped, pumping equal to 5 mm/day from 60,000 m² between 500 and 1500 m from the coast):

| Days of the dry season | 0.5 d | 5.7 d | 10.9 d | 16.0 d | 31.6 d | 83.3 d | 118.5 d |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mean level at the inland well | 1.107 m | 1.042 m | 1.003 m | 0.946 m | 0.722 m | −0.049 m | −0.573 m |
| Amplitude at the seaward well | 5.19 cm | 5.01 cm | 5.03 cm | 5.04 cm | 5.03 cm | 5.03 cm | 5.03 cm |
| Amplitude ratio (inland / seaward) | 0.013 | 0.0059 | 0.0003 | 0.0001 | 0.0000 | 0.0000 | 0.0000 |

Until about day 12, when the inland level falls below the crest, the amplitude ratio is not 0 even though the wall is
intact. It falls from 0.013 at first as the layer of water over the crest gets thinner, and becomes 0 when the overflow
stops. The amplitude ratio during the overflow is decided by the thickness of the overflowing layer, not by the function
of the wall, and cannot be used to assess the permeability of the wall. This corresponds to why the NARO method
analyses "periods when the water level is below the crest and does not overflow". The wall in the model passes no
water, so the ratio after the overflow stops is 0 (with a real wall it is a small value depending on its permeability).

This pumping is a large assumption: the inland level falls below sea level around day 80 and reaches −0.57 m on day 120.
The wall in the model passes no water below the crest, so no salt water enters even when the reservoir falls below sea
level. With a real wall, this is a condition in which salt water can enter through the slight permeability.

### A wall with a gap (plan)

![Tidal amplitude in the plan](figs/plan.png)

With the intact wall (a), the amplitude inland of the wall is 0. The crest +1.0 m is higher than high tide +0.5 m and the
wall in the model passes no water, so no tide at all reaches the inland side (a real wall passes a little water, so the
inland amplitude is small but not 0; see "Reading the results and limitations" below). The amplitude at the seaward well
(10 m from the wall) is 5.2 cm.

With a gap of 60 m (3 cells) at the centre of the wall (b), the tide spreads inland from the gap in a half circle. The
amplitude ratio (inland / seaward) of the wells on both sides of the wall changes with the distance from the gap (c):

| Distance from the centre of the gap | 0 m | 40 m | 100 m | 200 m | 400 m |
|---|---:|---:|---:|---:|---:|
| Amplitude at the seaward well | 3.4 cm | 4.1 cm | 4.9 cm | 5.2 cm | 5.2 cm |
| Amplitude at the inland well | 17.0 mm | 11.0 mm | 3.8 mm | 1.0 mm | 0.1 mm |
| Amplitude ratio | 0.50 | 0.27 | 0.078 | 0.020 | 0.0019 |

The inland amplitude falls below 1 mm (a guide to the resolution of a water-level logger; the observations of Shirahata
et al. 2024 have a resolution of 1 mm) beyond 200 m from the gap. A well pair detects the gap only when it is within
about 200 m of the gap; a pair farther away gives an amplitude ratio that cannot be told apart from an intact wall. The
ratio levels off near 600 m because of the edge of the model domain (a closed boundary). The range depends on the width
of the gap, the diffusivity of the aquifer and the distance between the wells and the wall; the values here are one
example for this setting.

### A wall built in a salinized aquifer

![The salinized aquifer after 10 years and the volume of inland salt water](figs/salinized.png)

An aquifer that is at first salt water up to sea level over the whole land receives a recharge of 800 mm/year for 10
years. The volume of salt water inland of the wall position (320 m from the west edge of the land) falls to the
following fractions of the initial volume (c):

| Run | 1 year | 2 years | 5 years | 10 years | Decrease in year 10 |
|---|---:|---:|---:|---:|---:|
| No wall | 78.6 % | 61.3 % | 31.0 % | 12.0 % | 2.3 % / year |
| Wall (`f_salt_sill = 1`) | 86.3 % | 71.0 % | 46.0 % | 31.9 % | 1.6 % / year |
| Wall (`f_salt_sill = 0`) | 85.9 % | 70.2 % | 44.4 % | 29.6 % | 1.7 % / year |

Without the wall, the salt water returns toward the natural saltwater wedge (which keeps 2.5 % of the initial volume in
this range). With the wall, the salt water below the crest cannot cross the wall, and 30 % remains after 10 years.
Still, close to 70 % crosses the wall in 10 years. When fresh water flows over the crest, the surface of the remaining
salt water tilts upward toward the wall (at rest with a uniform Φs = η + εζ, by 1/ε = 40 times the difference of the
freshwater head η), and the part pushed above the crest crosses the wall (b). After 10 years the salt surface next to
the wall is at +1.01 m, touching the crest, and falls inland to −10.9 m at 1000 m. This is the same mechanism as the
rise of electrical conductivity along the cutoff wall during rainfall observed at the Komesu subsurface dam by
Yoshimoto et al. (2015) (the push-up of residual salt water during overflow). How fast the remaining salt water drains,
however, changes greatly with the recharge, the hydraulic conductivity, the thickness of the aquifer and how long the
overflow lasts; this example gives values under the assumption of constant recharge.

With `f_salt_sill = 0`, the salt surface next to the wall after 10 years is at −1.43 m, 2.4 m below the crest. This is
the salt water below the crest that crossed the wall in proportion to the composition, and the inland salt water falls
by 2.3 % of the initial volume more than with `f_salt_sill = 1`.

## What this model cannot represent (differences from the real phenomena)

- **The wall passes no water at all**: the wall is represented by "raising the aquifer base of the wall column to the
  crest", so it is impermeable below the crest. A real cutoff wall passes a little water (about 6×10⁻⁹–1×10⁻⁸ m/s for the
  normal wall of the subsurface dam studied by Shirahata et al. 2024), and a small tidal response appears inland even
  when the water does not flow over the crest. The NARO method obtains the hydraulic conductivity of the wall from this
  amplitude ratio (Shirahata et al. 2024 obtained it again with the reflection at the wall) and detects a loss of
  function by comparison with the intact state. In this example the amplitude ratio is 0 or is decided only by the
  gap in the wall, so **the hydraulic conductivity of the wall cannot be calculated from the amplitude ratio**. The
  leakage of a wall can be given with the
  [thin cutoff wall](../../../docs/en/users_guide/gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) (f_gwwall = 1).
  The example that uses it for a comparison with observations is [subsurface_dam](../../subsurface_dam/en/README.md).
- **The wall is one cell wide**: a real wall is a row of soil-cement columns 0.55 m in diameter (Hora subsurface dam on
  Miyako Island; Terui et al. 2025), while in the model it is a wall Δx = 20 m wide. The amplitude seaward of the wall is
  read at the centre of the cell 10 m from the wall.
- **A schematic section and plan with a uniform aquifer**: the cavities of the Ryukyu limestone, the unevenness of the
  hydraulic conductivity and the relief of the aquifer base (mudstone) are not included. The tide is a sine of the M2
  constituent only, without the diurnal inequality or the spring-neap cycle.
- **Fresh and salt water meet at a sharp interface**: the fresh and salt water layers do not represent the mixing zone
  and compute the thickness of salt water, not the concentration of salt. They cannot be compared directly with the
  distribution of observed electrical conductivity.
- **Dupuit approximation**: vertical flow is ignored, so the flow near the coast and near the crest of the wall is an
  approximation. The resistance to the flow over the wall is decided by the saturated thickness above the crest in the
  wall cell (developer.md §154.2).
- **The initial condition of the salinized aquifer is assumed**: "salt water up to sea level over the whole land" is not
  the natural saltwater wedge before the wall is built. A wall represented by raising the aquifer base cannot be added in
  the middle of a run (the soil depth is restored from the saved state), so a run with the wall from the start is used
  instead. How fast the inland salt
  water drains changes greatly with the recharge, the hydraulic conductivity and the thickness of the aquifer.
- **The plan runs are salt water over the full thickness**: to look only at the tidal signal, the two plan runs use an
  aquifer of salt water over its full thickness with no recharge. The process of salt water entering through the gap in a
  plan with a freshwater lens is not computed.

## Notes

- **Distances from the centre of the sea cell**: the sea boundary exchanges water by the difference between the head at
  the centre of the sea cell and the head of the land cell, so the distances for the tidal solutions and the tidal
  method are measured from the centre of the sea cell, half a cell (10 m) offshore of the west edge of the land
  ([test/gwtide](../../../test/gwtide/en/README.md)).
- **Amplitude and phase by fitting**: a mean, a linear trend and sines of M2 and twice its frequency are fitted to the
  level of each cell by least squares. When the mean level is moving, as in the dry season, leaving out the linear trend
  shifts the amplitude and phase. In a window of 2 cycles a sine also correlates with a linear trend, so the mean, the
  trend and the sines are fitted together.
- **Start-up of the tide**: the tide is applied from the start of the branch runs, so the first 1–2 days include the
  start-up. The amplitudes of `natural_tide` and `dam_wet` are read over the last 4 cycles. The first window (0.5 days)
  of the amplitude-ratio table of `dam_dry` includes the start-up, and the well-level figure uses a window from day 3.
- **Number of tide points**: the tide is the polyline of `&list_tide` (`titype = 2`), and `tival` takes up to 9999
  points. With 36 points per cycle this covers up to 143 days, so the dry-season run is 120 days.
- **Time step**: `dt = 41.4` s satisfies the stability condition of the subsurface salt zone (58.5 s or less in this
  setting) and divides 1242 s (1/36 cycle), the interval of the tide points and of the output.
- **Saved states for the branches**: `natural_tide`, `dam_wet` and `dam_dry` start after the saved state of the
  original run is copied to the save directory named after the branch (make does this). The save directory and the
  directory read are the same, so without the copy the original saved state would be overwritten when the branch ends.
- **`f_salt_sill` requires `f_salt_gw = 1`**: the default is 0. Runs with the wall use 1.

## Entry points for sensitivity experiments

- `gw_ksh_mmh` (hydraulic conductivity), `sy0` (specific yield): the diffusivity D = K(1+ε)b/Sy obtained by the tidal
  method, and the decay of the amplitude.
- `WALL_X` (position of the wall) and `CREST` (crest) in gen_case.py: the amplitude seaward of the wall and the error of
  the tidal method without the reflection, and the thickness of the overflowing layer (also change the values of the
  same names in plot_results.py).
- `GAP` (number of missing rows in the wall) in gen_case.py: how far a well pair detects the gap.
- `AMP` (tidal amplitude) in gen_case.py: when the amplitude is large compared with the aquifer thickness, the inland
  mean level rises (nonlin of test/gwtide).
- `prval` (recharge), `gwp_q0` (pumping): when the overflow stops, and how fast the salt water drains from a salinized
  aquifer.
- `f_salt_sill` (0, 1): whether the salt water below the crest crosses the wall.

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) — fresh and salt water layers (the sea boundary, and the sill of the cutoff wall `f_salt_sill`)
- [test/gwtide](../../../test/gwtide/en/README.md) — verification against the analytic solutions of the tidal response (semi-infinite aquifer, closed aquifer, cutoff wall, rise of the mean water table)
- [test/gwsill](../../../test/gwsill/en/README.md) — verification that the salt water below the crest of a cutoff wall does not cross the wall
- [examples/subsurface_dam](../../subsurface_dam/en/README.md) — the tide across a cutoff wall that leaks, compared with observations at a subsurface dam in Okinawa
- [examples/freshlens_island](../../freshlens_island/en/README.md) — the freshwater lens of an island of Ryukyu limestone
- developer.md §154 and §155 (the records of this example and of the sill of the cutoff wall)

## References

- NARO Institute for Rural Engineering (2023): A method to monitor the function of coastal subsurface dams by analysing
  the tidal response of groundwater levels (in Japanese). In *Selected practical new technologies for agricultural and
  rural development (2023)*, p. 110. https://www.naro.go.jp/org/nire/jituyo2023/all/pdf/03-02-19.pdf
- BRAIN (Bio-oriented Technology Research Advancement Institution) (2023): Development of techniques to evaluate the
  function of subsurface-dam cutoff walls by tidal-response analysis of groundwater levels and groundwater dating (in
  Japanese; research leader K. Shirahata, NARO Institute for Rural Engineering, and others). Introduction of research
  2023, Research Program on Development of Innovative Technology (applied research stage).
  https://www.naro.go.jp/brain/innovation/results/files/2023_results_ouyo-18.pdf
- MAFF (Ministry of Agriculture, Forestry and Fisheries) (2019): Mid-term evaluation FY2019, national irrigation and
  drainage project "Miyako-Irabu" (Okinawa General Bureau) (in Japanese).
  https://www.maff.go.jp/j/nousin/noukei/jigyouhyouka/R1-2/attach/pdf/r1kityuu-12.pdf
- MAFF (2024): Mid-term evaluation FY2024, national irrigation and drainage project "Miyako-Irabu" (Okinawa General
  Bureau) (in Japanese). https://www.maff.go.jp/j/nousin/noukei/jigyouhyouka/R06-2/attach/pdf/r6kityuu-9.pdf
- Shirahata, K., Fukumoto, Y. and Yoshimoto, S. (2024): An attempt to develop of a method for estimating the hydraulic
  conductivity of subsurface barrier wall considering the reflection of groundwater tidal response (in Japanese).
  Abstracts of the 2024 (73rd) Annual Meeting of the Japanese Society of Irrigation, Drainage and Rural Engineering,
  [8-38]. https://soil.en.a.u-tokyo.ac.jp/jsidre/search/PDFs/24/[8-38].pdf
- Yoshimoto, S., Tsuchihara, T., Shirahata, K. and Ishida, S. (2015): Distribution and behavior of residual saltwater
  masses in the reservoir of a subsurface dam for preventing saltwater intrusion in a Ryukyu limestone aquifer (in
  Japanese; title translated for this example). *Journal of the Japanese Society of Soil Physics*, 131, 37–43.
  https://doi.org/10.34467/jssoilphysics.131.0_37 (abstract only)
- Terui, T., Hagiwara, Y., Adachi, Y. and Fukushima, S. (2025): Stratum distinction technique using vibration
  measurement in the subsurface dam construction (in Japanese). Abstracts of the 2025 (74th) Annual Meeting of the
  Japanese Society of Irrigation, Drainage and Rural Engineering, [4-34].
  https://soil.en.a.u-tokyo.ac.jp/jsidre/search/PDFs/25/[4-34].pdf
- Nawa, N. and Miyazaki, K. (2009): The analysis of saltwater intrusion through Komesu underground dam and water quality
  management for salinity. *Paddy and Water Environment*, 7(2), 71–82. https://doi.org/10.1007/s10333-009-0154-1
  (bibliographic data only; cited by Shirahata et al. 2024)
- Jacob, C. E. (1950): Flow of ground water. Chapter 5 in Rouse, H. (ed.), *Engineering Hydraulics*. John Wiley and Sons,
  New York. (Not read; cited by Ferris 1951)
- Ferris, J. G. (1951): Cyclic fluctuations of water level as a basis for determining aquifer transmissibility. Paper for
  the General Assembly of the International Union of Geodesy and Geophysics in Brussels (August 1951). Checked in the
  version distributed by the U.S. Geological Survey in 1952 (https://pubs.usgs.gov/publication/70133368)
- Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers.
  *Water Resources Research*, 12(6), 1165–1174.
- The sources of the hydraulic conductivity, specific yield and recharge are in the references of
  [freshlens_island](../../freshlens_island/en/README.md)
