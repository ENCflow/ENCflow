# river_bank_storage — bank storage during floods (when it matters and when it does not)

English mirror of [examples/river_bank_storage/README.md](../README.md)

When the river stage rises, river water enters the aquifer of the banks, and when the stage falls it returns to the river.
This bank storage holds flood water for a while, recharges groundwater, and decides where the water of bank wells comes
from and what its quality is. This example, on a schematic cross section perpendicular to the channel,

1. compares a one-day flood and a 30-day high stage with the same peak (a short storm flood and a long snowmelt flood),
   aquifers of sandy gravel and of sand, a clogged bank, and a narrow valley with a nearby valley wall, and puts the
   conditions under which bank storage is large and lasts long side by side with those under which it is small and soon
   gone,
2. tags the river water with a water-quality substance and looks at the difference between how far the rise of the water
   table spreads and how far the river water itself enters, and
3. looks at where the water pumped by bank wells after the flood comes from (water stored in the bank, or water drawn in
   from the river).

The values are schematic, chosen to show the phenomena clearly; this is not a reproduction of a real river. The banks are
vertical, and bank slope, the unsaturated zone and overbank flow onto the floodplain are not represented. Because the river
stage is given, the flattening of the flood wave by bank storage is not computed (see "What this model cannot represent"
below).

**Key results** (numbers in "Results" below)

- With the same +3 m peak, the 30-day high stage puts 6 times as much water into the banks as the one-day flood (207 m³
  and 36 m³ per metre of channel in sandy gravel). Half of the bank storage of the one-day flood returns in about a day,
  but the rest returns slowly, and 4 % of the maximum is still left after 120 days. After the 30-day high stage, 23 % is
  left after 120 days.
- In sand, with 1/10 of the hydraulic conductivity, bank storage is about 1/3. Divided by its maximum, the return in a wide
  valley with an open bank is set by the flood duration alone and is almost the same in sandy gravel and in sand.
- The six runs in the wide valley follow the linear theory (in the form of Cooper & Rorabaugh 1963 and Hall & Moench 1972)
  within 2–4 % (the model is larger, because the saturated thickness grows with the rise of the water table). For the
  one-day flood, the fractions left at 10 and 100 times the flood duration are about 15 % and 5 %, close to the 14 % and
  4 % of Cooper & Rorabaugh.
- A clogged bank (leakance of the bed layer λ = 2×10⁻⁵ 1/s) cuts bank storage by 40 % in sandy gravel but only by 15 % in
  sand. It matters when the resistance length of the bank, a = K/λ, is long compared with the distance the rise of the
  water table travels during the flood.
- In a narrow valley with the valley wall at 200 m, bank storage is capped by the capacity of the valley (specific yield ×
  width × stage rise = 120 m³/m; the model reaches 117 m³/m), returns together with the falling stage, and almost nothing
  is left at the end of the flood.
- The rise of the water table reaches 140 m for the one-day flood and 855 m for the 30-day high stage, but the river water
  itself (10 % or more of the groundwater) enters only 15 m and 65 m. What pushes up the water table far away is the
  groundwater that was there before.
- Of the water that returns from the banks to the river, the share of river water is 40 % for the one-day flood (sandy
  gravel) and 90 % for the 30-day high stage. This share changes with the grid and with how the river water mixes with the
  groundwater under the channel cell (halving the grid changes 69 % to 80 % in the narrow valley).
- Pumping 2 m³/day per metre of channel for 90 days from a row of wells 30 m from the bank, 96 % of the pumped volume is
  supplied by the change of the exchange with the river (water drawn in from the river and water that no longer returns to
  it), and the fall of storage in the banks is 4 %. Pumped after the 30-day high stage, the wells take the river water
  stored in the banks, so half of the pumped water is river water (26 % without the flood).

**Contents**

- [What happens in real rivers and banks](#what-happens-in-real-rivers-and-banks)
- [Mechanisms needed to reproduce it](#mechanisms-needed-to-reproduce-it)
- [Geometry and setup](#geometry-and-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Notes](#notes)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)
- [Related documents](#related-documents)

## What happens in real rivers and banks

- **Bank storage and its slow return**: Cooper & Rorabaugh (1963) derived analytical solutions for the groundwater heads,
  the flow into the banks and the bank storage caused by a change of the river stage (a flood wave), and showed that in a
  semi-infinite aquifer the groundwater flow and the bank storage decline very slowly after the flood wave has passed,
  the bank storage being as much as 14 % of the maximum at 10 times the duration of the flood wave and 4 % at 100 times.
  Hall & Moench (1972) treated the case of a semipervious layer on the bank with the convolution equation.
- **Bank shape and the unsaturated zone**: Doble et al. (2012) compared cross sections with vertical and sloping banks using
  a model that solves the surface and the subsurface together. They showed that sloping banks increase the infiltration
  rate into the bank by 98 % and the bank storage by 40 %, that the conventional analytical approximations cannot be used
  to estimate bank storage when the bank is gentler than 60°, and that including the unsaturated zone makes the peak of
  the return flow smaller. Under the conditions of the Fitzroy River in Western Australia, it may take more than 3.5 years
  for half of the bank storage to return to the river after a single flood 12 m high.
- **How pressure and river water travel differently**: Welch et al. (2013) derived an analytical solution for the distance
  and time over which solutes enter an aquifer after a rise of the river stage, and showed that the ratio of the travel
  times of solutes and pressure is set by the ratio of the volume of water in the aquifer before the stage rise to the
  volume added by the rise, independent of hydraulic conductivity. In a flood of the Cockburn River, Australia, river
  water and groundwater mixed over 25 m from the bank. Because the returning water keeps the character of river water,
  chemical base-flow separation can attribute 8 % or 25 % of the streamflow to groundwater depending on the choice of the
  groundwater end member (McCallum et al. 2010).
- **Long high stages**: Ishii & Nakao (1981) noted that earlier studies of bank storage, which dealt with single floods,
  looked at a phenomenon within about 100 m of the channel lasting a few hours to a day, and, considering that in rivers of
  Hokkaido, where the stage stays high for more than a month in the snowmelt season, the effect should reach farther and
  last longer, studied the seasonal variation of the river stage and the groundwater runoff in the middle reach of the
  Tokachi River. They showed that groundwater runoff is delayed during the high stage and that the delay spreads from the
  river to more distant parts of the aquifer as the high stage lasts longer, and, from tritium concentrations, that river
  water hardly enters the phreatic groundwater.
- **Basin flood management**: Harada (2025) treated flood routing with the channel coupled to the permeable layer of the
  banks, for a layer of semi-infinite and of finite extent, and showed that if the ground of the riverside is sandy and
  gravelly, the flood flow may be reduced enough by riverbank seepage storage.

## Mechanisms needed to reproduce it

![Schematic of the mechanisms](figs/mechanism.png)

A schematic of real bank storage (not a model result; the scale is exaggerated). (a) At normal stage the water table of the
bank matches the river stage. (b) When the stage rises in a flood, river water enters the bank. The rise of the water table
spreads far, but the river water itself (light blue) stays near the bank. (c) When the stage falls, the bank water returns
to the river and the mound of the water table spreads into the valley. The return is slow and the storage lasts long.
(d) A bank well pumps the water returning to the river and water drawn in from the river.

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Change of the river stage (flood) | Time series of the level of a stage cell (a cosine flood wave as a polyline) | `&list_bound_stage` (`stage_cell`, `fn_stage_val`) |
| Water exchange between river and bank (through the bank) | A bank resistance added in series to the groundwater flow between the subsurface of the channel cell and the bank cell (leakance form; the effective bank is at the centre of the channel cell) | channel mask `fn_rw`, `f_gwbed = 2`, `gwbed_leak_1d` (leakance λ), `gwbed_k_mmh` (hydraulic conductivity of the bed layer K_b) |
| Connection between the groundwater under the bed and the river | When saturated, the subsurface of the channel cell includes the surface water depth in its total head and follows the river stage; a deficit is filled through the bed layer | `f_gwvertical = 2` (Green-Ampt) + `f_gwbed = 2` |
| Groundwater flow in the aquifer (spreading of the rise of the water table) | Lateral groundwater flow (one unconfined layer, nonlinear Boussinesq with the Dupuit approximation) | `f_gwlateral = 1`, `gw_ksh_mmh` (hydraulic conductivity), `sy0` (specific yield) |
| Valley wall | Edge of the section (no flow) | number of bank rows (`VALLEYS` in gen_case.py) |
| Bank wells | Time series of pumping from cells | `f_gwpump = 1`, `gwp_cell`, `gwp_val` |
| Where the river water goes | The river water is tagged with a water-quality substance carried with infiltration, lateral groundwater flow, exfiltration and pumping (complete mixing within a cell) | `&list_wq` (`wq_stage_conc`, `f_wq_infil = 1`) |
| Initial state in equilibrium | A state computed at normal stage is saved and used as the initial state of the clogged runs | `f_state_save = 1`, `f_state_restore = 2` |

## Geometry and setup

![Setup](figs/setup.png)

The setup, drawn only from the inputs written by gen_case.py (not a model result). (a) The section near the channel
(0–300 m). The northernmost row is the channel (a stage cell; bed 19 m, normal stage 20 m), and south of it is the aquifer
of the bank (surface 25 m, base 0 m). The initial water table is 20 m; the wide valley extends to 3000 m (the end is a
groundwater divide) and the narrow valley to 200 m (the end is the valley wall). The row of wells is 30 m from the centre
of the channel cell. (b) River stage. The stage stays normal for the first 10 days and the flood is given from day 10. Grey
is the pumping period (days 40–130).

| Item | Value | Source / basis |
|---|---|---|
| Section | One column perpendicular to the channel (Δy = 5 m). One channel cell + 600 bank rows (3000 m; wide valley) or 40 rows (200 m; narrow valley) | assumed |
| Aquifer | Banks: base 0 m, surface 25 m, initial water table 20 m (saturated thickness 20 m). Channel cell: bed 19 m, base −1 m (20 m thick when saturated; idealization of a channel penetrating the aquifer) | assumed |
| Hydraulic conductivity K | sandy gravel 1×10⁻³ m/s, sand 1×10⁻⁴ m/s | assumed (two grounds differing by an order of magnitude) |
| Specific yield | 0.2 | assumed |
| Flood | Cosine wave from the normal stage of 20 m to a peak of +3 m. One day (a short storm flood) and 30 days (a long snowmelt flood) | assumed. The point of Ishii & Nakao (1981) about rivers whose stage stays high for more than a month in the snowmelt season |
| Open bank | Leakance λ = 100 1/day (resistance length of the bank a = K/λ: 0.86 m in sandy gravel, 0.09 m in sand; practically no resistance), K_b = 1×10⁻² m/s | assumed |
| Clogged bank | K_b = 1×10⁻⁵ m/s, thickness of the bed layer M = 0.5 m (λ = K_b/M = 2×10⁻⁵ 1/s, a = 50 m in sandy gravel, 5 m in sand) | assumed. Within the typical K_b of a clogged sand bed, 1–100 mm/h (groundwater chapter of the users guide) |
| Pumping | A row of wells 30 m from the centre of the channel cell, 2 m³/day per metre of channel (10 m³/day per cell). 30–120 days after the start of the flood | assumed |
| Tag of river water | River water 1000 mg/L (no decay or sorption). Initial groundwater 0 | — |
| Time step | 20 s (5 s for the run on the halved grid) | stability limit of lateral groundwater flow (30 s for Δy = 5 m, 7.5 s for 2.5 m) |

There are 11 runs. The flood is given from day 10, and every run continues to day 130.

| Run | Contents |
|---|---|
| `gravel_1d` | sandy gravel, one-day flood, open bank, wide valley (base case) |
| `gravel_30d` | sandy gravel, 30-day high stage |
| `sand_1d`, `sand_30d` | sand (1/10 of K), one-day flood and 30-day high stage |
| `gravel_1d_clog`, `sand_1d_clog` | one-day flood with a clogged bank, starting from the saved state of `spinup` |
| `gravel_30d_narrow` | 30-day high stage in a narrow valley with the valley wall at 200 m |
| `gravel_30d_narrow_fine` | `gravel_30d_narrow` on a grid halved (Δy = 2.5 m) |
| `gravel_30d_pump` | `gravel_30d` with bank pumping from 30 days after the start of the flood |
| `gravel_pump_noflood` | the same pumping without a flood |
| `spinup` | makes the initial state of the two clogged runs (open bank, one day at normal stage) |

| File | Contents |
|---|---|
| `gen_case.py` | writes the ground elevation, soil depth and channel mask (three valleys) and the time series of the river stage (one day, 30 days, no flood) to `data/` (called by make) |
| `param_*.txt` | the 11 runs above |
| `plot_setup.py` | the schematic and setup figures above (drawn only from the inputs; usable before running; the argument `en` gives the English version) |
| `plot_results.py` | the result figures and tables below (with the argument `en`, the English version to `en/figs/`) |

## How to run

```bash
cd examples/river_bank_storage
make                      # links to the executables in bin/ and the inputs
python3 plot_setup.py     # schematic and setup figures (can be drawn before running)
make -j4 run              # the 11 runs (about 4 minutes with 4 in parallel, about 15 minutes one at a time)
python3 plot_results.py   # result figures and tables
```

`gravel_1d_clog` and `sand_1d_clog` start from the saved state of `spinup` (make copies the saved state before running
them).

## Results

Quantities are volumes per metre of channel (m³/m) and times from the start of the flood (day 10). Bank storage is the
increase of the subsurface storage of the bank cells from day 10 (the channel cell is not included), and river water is the
amount of the tag substance converted to a volume.

### Size and return of bank storage

![Bank storage over time](figs/storage.png)

Bank storage for (a) the one-day flood and (b) the 30-day high stage. The thin dotted lines are the linear theory (the form
of Hall & Moench for a semi-infinite aquifer and a semipervious bank; see the paragraph below), and the grey area is the rise
of the river stage (right scale). The maximum of bank storage comes after the peak of the stage (0.5 day for the one-day
flood, 15 days for the 30-day high stage), when the stage starts to fall below the water table near the bank. (c) The return
of bank storage divided by its maximum (the horizontal axis is the time after the maximum, logarithmic). In a wide valley
with an open bank, the curves of sandy gravel and sand almost coincide, and the return is set by the flood duration. With a
clogged bank (sandy gravel) the return is also slower, and the narrow valley has returned everything about 20 days after the
maximum.

| Run | Max bank storage (m³/m) | Time of max (d) | To half (d) | Left at 120 d | Reach of the rise of the water table (m) | Reach of river water (m) | River water in the return |
|---|---:|---:|---:|---:|---:|---:|---:|
| `gravel_1d` | 35.7 | 0.6 | 0.8 | 4 % | 140 | 15 | 40 % |
| `gravel_30d` | 207.3 | 20.1 | 18.5 | 23 % | 855 | 65 | 89 % |
| `sand_1d` | 10.6 | 0.8 | 0.8 | 4 % | 55 | 5 | 13 % |
| `sand_30d` | 64.7 | 20.1 | 19.0 | 24 % | 270 | 20 | 64 % |
| `gravel_1d_clog` | 21.6 | 0.8 | 1.8 | 7 % | 155 | 10 | 27 % |
| `sand_1d_clog` | 9.0 | 0.8 | 1.0 | 5 % | 50 | 5 | 11 % |
| `gravel_30d_narrow` | 116.6 | 16.4 | 7.8 | 0 % | 200 | 35 | 69 % |
| `gravel_30d_narrow_fine` | 116.7 | 16.4 | 7.8 | 0 % | 200 | 32 | 80 % |

"To half" is the number of days from the time of the maximum, and "Left at 120 d" is the bank storage 120 days after the start
of the flood divided by its maximum. Distances are measured from the centre of the channel cell (the bank face is at 2.5 m)
and are the farthest cell, at the time of maximum bank storage, where the rise of the water table is 10 % or more of its
maximum and where river water is 10 % or more of the groundwater (read at cell centres, so in steps of 5 m). "River water in
the return" is the fall of river water in the banks as a share of the fall of bank storage over the 60 days after the
maximum.

- **Flood duration**: With the same peak stage, bank storage of the 30-day high stage is 5.8 times (sandy gravel) and 6.1
  times (sand) that of the one-day flood. Bank storage of the one-day flood falls to 69 % of the maximum (24.5 m³/m) after a
  day, but the later return is slow: 15 % is left on day 10, at 10 times the flood duration, and 5 % on day 100, at 100
  times. This is close to the 14 % and 4 % that Cooper & Rorabaugh (1963) showed for a semi-infinite aquifer.
- **Ground**: Bank storage in sand (1/10 of K) is 1/3.4 (one-day flood) and 1/3.2 (30-day high stage) of that in sandy
  gravel. In the linear theory, bank storage with a bank without resistance is proportional to the square root of the
  diffusivity D = Kb/Sy, giving a factor of √10 = 3.2, and the model is close to this.
- **Clogging**: The clogged bank cuts bank storage by 40 % in sandy gravel (35.7 → 21.6 m³/m) but only by 15 % in sand
  (10.6 → 9.0 m³/m). Compared with the distance the rise of the water table travels in one day, √(Dτ) (93 m in sandy
  gravel, 29 m in sand), the resistance length of the bank a = K/λ (50 m in sandy gravel, 5 m in sand) is of the same order
  in sandy gravel and short in sand. The clogged bank also slows the return: in sandy gravel the time to half grows from
  0.8 to 1.8 days.
- **Valley width**: Bank storage in the narrow valley (200 m) is 117 m³/m, capped by the capacity of the valley (specific
  yield 0.2 × width 200 m × stage rise 3 m = 120 m³/m). The time for the water table to rise to the back of the valley
  (about L²/D = 4.6 days) is shorter than the 30-day high stage, so the water table almost follows the river stage and
  returns together with the falling stage. While 23 % is left after 120 days in the wide valley, the narrow valley has
  returned almost everything by the end of the flood (day 30).

**Comparison with the linear theory**: The six runs in the wide valley are compared with the unit-step response of a
semi-infinite aquifer (D = Kb/Sy, b = 20 m and constant) with a semipervious bank (a = K/λ), convolved with the cosine rise
of the stage (the same form as test/gwbank; the effective bank is at the centre of the channel cell, and the integral runs
from the edge of the channel cell outward to match the bank storage of the model).

| Run | Max bank storage (model / theory) | Largest deviation (of the theoretical maximum) | Bank storage at 120 d (model / theory) |
|---|---:|---:|---:|
| `gravel_1d` | 35.71 / 34.64 m³/m (+3.1 %) | 3.1 % | 1.51 / 1.44 m³/m |
| `gravel_30d` | 207.25 / 199.81 m³/m (+3.7 %) | 3.7 % | 48.44 / 46.11 m³/m |
| `sand_1d` | 10.61 / 10.38 m³/m (+2.2 %) | 2.2 % | 0.47 / 0.46 m³/m |
| `sand_30d` | 64.71 / 62.51 m³/m (+3.5 %) | 3.5 % | 15.28 / 14.58 m³/m |
| `gravel_1d_clog` | 21.58 / 21.17 m³/m (+1.9 %) | 2.3 % | 1.46 / 1.44 m³/m |
| `sand_1d_clog` | 8.97 / 8.79 m³/m (+2.0 %) | 3.2 % | 0.47 / 0.46 m³/m |

In every run the time of the maximum agrees with the theory within the output interval (3 hours). The model is 2–4 %
larger than the theory in every run. The theory takes the transmissivity as constant with the initial saturated thickness
of 20 m, while in the model the saturated thickness grows by the rise of the water table (up to 3 m near the bank) and the
aquifer passes water more easily (estimated with half the rise, 1.5 m: √(21.5/20) − 1 = 3.7 %).

### Rise of the water table and how far river water reaches

![Profiles of the rise of the water table and of the fraction of river water](figs/profiles.png)

The rise of the water table (left) and the fraction of river water in the groundwater (right; the horizontal axis is 1/10
of the left one) for the one-day flood (top) and the 30-day high stage (bottom) in sandy gravel. For the one-day flood, the
water table rises by 0.1 m or more out to 145 m at 0.5 day, and by day 2 the water near the bank has returned to the river,
leaving a low mound that spreads into the valley (0.25 m at 160 m). For the 30-day high stage, a rise of 0.1 m or more
reaches 805 m on day 15, and on day 30 the profile, with a mound at 420 m (0.83 m), spreads beyond 1500 m. River water, in
contrast, enters only a few tens of metres.

- The ratio of the reach of the rise of the water table to that of river water is 13 for the 30-day high stage (65 m and
  855 m in sandy gravel, 20 m and 270 m in sand), almost the same for both grounds. This is the same trend as the result of
  Welch et al. (2013) that the ratio of how solutes and pressure travel does not depend on hydraulic conductivity.
- If the river water in the banks at the time of maximum bank storage were pushed in without mixing (volume ÷ specific
  yield ÷ saturated thickness), it would reach 8 m (one day) and 50 m (30 days) in sandy gravel. The model's "reach of river
  water" (10 % or more), 15 m and 65 m, is farther: complete mixing within cells and the numerical diffusion of transport
  spread the front of the river water.
- River water stays in the banks after the rise of the water table is gone. For the one-day flood in sandy gravel, bank
  storage falls to 1.5 m³/m by day 120, but 8.9 m³/m of river water is left in the banks. In the narrow valley, 20 m³/m of
  river water is left on day 120, when bank storage has returned to 0. This example starts from a river and groundwater in
  balance (a river that neither gains from nor loses to the groundwater), so there is no flow that pushes the remaining
  river water back to the river.
- The share of river water in the returning water is low for the one-day flood: 40 % (sandy gravel) and 13 % (sand). River
  water first mixes with the groundwater under the channel cell (5 m wide and 20 m thick, 20 m³ per metre of channel)
  before entering the banks, so for a short flood much of the water entering the banks is the groundwater that was there
  before. Halving the grid changes 69 % to 80 % in the narrow valley, and the river water left on day 120 from 20 m³/m to
  15.6 m³/m. The share of river water and the amount left depend strongly on the grid and on how the channel cell is
  represented (see "Notes" below).

### Pumping after the flood

![Pumping after the flood](figs/pumping.png)

(a) Bank storage. When pumping starts after the 30-day high stage (30 days after the start of the flood; dashed), bank
storage falls below that of the run without pumping (solid), but the difference on day 120 is 7 m³/m. With pumping
without a flood (grey dashed), the fall of storage in the banks is also 7 m³/m. (b) Totals from the start of pumping. The
black line is the water pumped (180 m³/m in 90 days), the coloured solid lines are the river water in the pumped water, and
the dotted lines are the net inflow from the river into the banks (increase of bank storage + water pumped).

| Run | Change of bank storage | Water pumped | of which river water | Net inflow from the river |
|---|---:|---:|---:|---:|
| `gravel_30d_pump` | −93.9 m³/m | 180 m³/m | 89.6 m³/m (50 %) | +86.1 m³/m |
| `gravel_pump_noflood` | −7.0 m³/m | 180 m³/m | 46.1 m³/m (26 %) | +173.0 m³/m |
| `gravel_30d` (no pumping) | −86.9 m³/m | 0 | — | −86.9 m³/m |

(the 90 days from 30 to 120 days after the start of the flood)

- Without the flood, 96 % of the pumped water (173 m³/m) enters from the river, and storage in the banks falls by 4 %
  (7 m³/m). The water table at the wells falls by only 3.5 cm (matching the steady drawdown of a line of wells along the
  bank, Qd/T = 2 m²/day × 30 m ÷ 1728 m²/day = 3.5 cm).
- Pumped after the flood, bank water keeps returning to the river for about 35 days after pumping starts (the net inflow is
  negative; −17 m³/m on day 12), and only then is river water drawn in. The wells take the 86.9 m³/m that would have
  returned to the river without pumping and draw in another 86.1 m³/m from the river. The change of the exchange with the
  river caused by pumping (86.1 − (−86.9) = 173.0 m³/m) equals the 173.0 m³/m without the flood: the effects of the flood
  and of pumping almost superpose.
- River water is 50 % of the pumped water after the flood and 26 % without the flood. After the flood the wells take river
  water that the flood put into the banks; without the flood, river water needs time to travel the 30 m to the wells (3 %
  or less of the well water until day 30 of pumping). By day 90, river water is 3/4 of the well water in both cases.

## What this model cannot represent (differences from the real phenomena)

- **Vertical banks, and a channel that penetrates the aquifer**: bank slope and partial penetration (flow passing under the
  channel) are not represented. Doble et al. (2012) showed that sloping banks increase the infiltration rate into the bank
  and the bank storage.
- **No unsaturated zone**: a rise or fall of the water table turns directly into storage through the specific yield, with no
  delayed drainage of the unsaturated zone and no capillary effects. Doble et al. (2012) report that including the
  unsaturated zone makes the peak of the return flow smaller.
- **No overbank flow onto the floodplain**: the surface of the banks is higher than the flood stage, and recharge by
  infiltration from a flooded floodplain is not included (ENCflow can compute it with surface flow and infiltration, but it
  is outside this example).
- **No feedback on the flood wave**: because the river stage is given, the flattening of the flood wave by the water entering
  and leaving the banks (evaluated by Harada 2025 in the context of basin flood management) is not computed. In a run that
  solves the river flow, the exchange with the banks feeds back on the water in the channel.
- **Starts from a river and groundwater in balance**: there is no groundwater flow of a river fed by groundwater (gaining
  river) or of a river leaking to the ground (losing river). In a gaining river, the river water left in the banks returns
  to the river with the base flow.
- **Uniform aquifer and constant clogging**: there is no layering or heterogeneity of the aquifer. The degree of clogging is
  constant through the flood, without the scouring of the bed or the deposition of fines in floods.
- **The tag of river water mixes completely within a cell**: no physics of dispersion (mixing length) is included. How far
  river water reaches and the composition are set by the grid spacing and the numerical diffusion of transport. Decay and
  sorption of substances (such as the removal of nitrate in the banks) are not treated.
- **A single-column section**: groundwater flow along the river, meanders and channel shape, and the travel of the flood
  wave down the river are not represented.

## Notes

- **Distances from the centre of the channel cell**: the leakance form exchanges water by the difference between the head at
  the centre of the channel cell and the head of the bank cell, so the effective bank is at the centre of the channel cell.
  The reach of the rise of the water table and of river water is measured from the centre of the channel cell (the bank
  face is at 2.5 m; [test/gwbank](../../../test/gwbank/en/README.md)).
- **Bank storage is the increase from day 10**: the stage stays normal for the first 10 days, and bank storage is the
  increase from the subsurface storage on day 10. With an open bank the subsurface of the channel cell fills from the river
  right away, and the deficit left in the banks on day 10 is 0.001 m³/m or less.
- **The clogged runs start from a saved state**: gw_sat0 is uniform over the domain, so the subsurface of the channel cell
  starts unsaturated (water table 15 m). With a clogged bed it takes a few hours to fill, during which bank water drains
  into the channel cell; a deficit of 0.2–0.4 m³/m (about 2 % of the maximum bank storage) is still left in the banks on
  day 10 and returns over tens of days, increasing bank storage spuriously. The equilibrium state after one day with an open
  bank (`spinup`) is therefore saved and used as the initial state with `f_state_restore = 2`. gw_sat0 is not used when a
  run starts from a saved state.
- **The resistance length of the clogged sand equals the grid**: a = 5 m in `sand_1d_clog` equals the grid (5 m) and is
  shorter than the guide in the users guide (a at least 4 times the grid), so a discretization error of the leakance form
  remains. The deviation from the linear theory (up to 3.2 %) is only about 1 % larger than for `sand_1d` (2.2 %).
- **The share of river water depends on the grid**: the reach of river water, the composition of the returning water and the
  amount left in the banks change with the grid spacing and with the mixing with the groundwater under the channel cell (Δy
  wide and 20 m thick). In `gravel_30d_narrow_fine`, on the halved grid, bank storage changes by only 0.1 %, while the
  share of river water in the returning water changes from 69 % to 80 % and the river water left on day 120 from 20 m³/m to
  15.6 m³/m. Read the numbers as indications of the trend, and refine the grid to check before discussing compositions.
- **Times of the maximum resolve 3 hours**: distributions are output every 3 hours, so the time of the maximum and the days
  to half are in steps of 0.125 day.
- **Time step**: from the stability limit of lateral groundwater flow (30 s for Δy = 5 m, 7.5 s for 2.5 m), dt = 20 s
  (5 s for the run on the halved grid).

## Entry points for sensitivity experiments

- `gw_ksh_mmh` (hydraulic conductivity) and `sy0` (specific yield): the diffusivity D = Kb/Sy, the size of bank storage
  (proportional to √D for a bank without resistance), and the reach of the rise of the water table √(Dτ).
- `FLOODS` (flood duration) and `H0` (stage rise) in gen_case.py: the size and the return of bank storage. Making H0 large
  compared with the saturated thickness increases the deviation from the linear theory (from the growth of the saturated
  thickness).
- `gwbed_leak_1d` (leakance λ) and `gwbed_k_mmh` (K_b): whether clogging matters, through the ratio of the resistance length
  of the bank a = K/λ to √(Dτ).
- `VALLEYS` (valley width) in gen_case.py: when bank storage is capped by the capacity of the valley (the ratio of L²/D to the
  flood duration).
- `gwp_cell` (well position) and `gwp_val` (pumping rate and timing): the share of river water in the pumped water and how
  much is drawn in from the river.
- `dy` (grid): how the reach of river water and the composition of the returning water depend on the grid (add a valley to
  gen_case.py and compare, as `gravel_30d_narrow_fine` does).

## Related documents

- [docs/en/users_guide/gwflow.md](../../../docs/en/users_guide/gwflow.md) — groundwater (leakance form of streambed exchange f_gwbed = 2, lateral flow, pumping)
- [docs/en/users_guide/gwflow_models.md](../../../docs/en/users_guide/gwflow_models.md) — equations of streambed exchange and the correspondence to MODFLOW RIV and to the solution of Hall & Moench
- [docs/en/users_guide/restart.md](../../../docs/en/users_guide/restart.md) — using a saved state as the initial state (f_state_restore = 2)
- [docs/en/users_guide/wq.md](../../../docs/en/users_guide/wq.md) — water quality (concentration of stage cells wq_stage_conc, carrying with infiltration f_wq_infil)
- [test/gwbank](../../../test/gwbank/en/README.md) — verification of bank storage during floods against the analytical solutions (Cooper & Rorabaugh, Hall & Moench)
- [test/gwbed](../../../test/gwbed/en/README.md) — verification of streambed exchange (limit form, leakance form)
- [examples/estuary_barrage](../../estuary_barrage/en/README.md) — the saltwater wedge of a tidal river and salt water from the bed into the aquifer (with a comparison for a clogged bed)
- developer.md §157 and §158 (records of the leakance form and of this example; Japanese only)

## References

- Cooper, H. H., Jr., Rorabaugh, M. I. (1963): Ground-water movements and bank storage due to flood stages in surface
  streams. U.S. Geological Survey Water-Supply Paper 1536-J, 343–366. https://pubs.usgs.gov/publication/wsp1536J (abstract
  and introduction (p. 343–344) checked)
- Hall, F. R., Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water
  Resources Research*, 8(2), 487–493. (bibliographic data and abstract only checked)
- Doble, R., Brunner, P., McCallum, J., Cook, P. G. (2012): An analysis of river bank slope and unsaturated flow effects on
  bank storage. *Ground Water*, 50(1), 77–86. https://doi.org/10.1111/j.1745-6584.2011.00821.x (abstract only checked)
- Welch, C., Cook, P. G., Harrington, G. A., Robinson, N. I. (2013): Propagation of solutes and pressure into aquifers
  following river stage rise. *Water Resources Research*, 49(9), 5246–5259. https://doi.org/10.1002/wrcr.20408 (abstract
  only checked)
- McCallum, J. L., Cook, P. G., Brunner, P., Berhane, D. (2010): Solute dynamics during bank storage flows and implications
  for chemical base flow separation. *Water Resources Research*, 46, W07541. https://doi.org/10.1029/2009WR008539 (abstract
  only checked)
- Ishii, Y., Nakao, K. (1981): Control of groundwater runoff by a seasonal variation in the river stage. *Geophysical
  Bulletin of Hokkaido University*, 40, 31–45 (in Japanese with English abstract). https://doi.org/10.14943/gbhu.40.31
  (abstract and introduction, p. 31–32, checked)
- Harada, M. (2025): Modeling the stream-aquifer interaction during flood and evaluating the flood flow reduction through
  riverbank seepage storage. *Japanese Journal of JSCE*, 81(3), 24-00126 (in Japanese). https://doi.org/10.2208/jscejj.24-00126
  (abstract only checked)
