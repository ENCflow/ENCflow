# estuary_barrage — an estuary barrage, the salt wedge and salinization of the surrounding ground

> English mirror of examples/estuary_barrage/README.md. The Japanese file is the master copy.

[日本語](../README.md)

An example comparing, on idealised terrain in horizontal 2D, how (1) the
**salt wedge** travelling up a tidal river and (2) the **salt water entering
the surrounding aquifer** through the river bed differ with and without an
estuary barrage. It combines the
[fresh and salt water layers](../../../docs/en/users_guide/salt.md) (fn_salt),
[groundwater](../../../docs/en/users_guide/gwflow.md) (fn_gwflow) and the
[tide](../../../docs/en/users_guide/tide.md) (fn_tide). A comparison with a
clogged river bed is included. The values are schematic, chosen to make the
phenomena visible, and are not representative of a real river.

**Contents**

- [What happens in a real estuary](#what-happens-in-a-real-estuary)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from real phenomena)](#what-this-model-cannot-represent-differences-from-real-phenomena)
- [Notes](#notes)

## What happens in a real estuary

- **Salt wedge**: seawater is about 2.5 % denser than river water. When the
  river discharge is low (low-flow and drought seasons), seawater travels up
  along the river bed as a wedge beneath the fresh water flowing out to sea at
  the surface. The tide moves the water level and the flow back and forth, and
  the tip of the wedge moves with it. When a flood raises the discharge, the
  wedge is pushed back. The weaker the tide, the more sharply the fresh and salt
  layers are separated (salt-wedge type); in estuaries with strong tides the
  layers mix into brackish water.
- **Salt damage**: salt water that has travelled upstream makes irrigation and
  water-supply intakes unusable. Salt water seeping through the bed and banks
  also salinizes the groundwater along the river.
- **Clogging of the river bed**: fine particles deposited on the river bed
  often clog it, forming a layer that passes water less easily than the gravel
  below (hydraulic conductivity 1 to 3 orders of magnitude lower). The degree of
  clogging changes how much water and salt water are exchanged between the
  river and the groundwater.
- **Estuary barrage**: a barrage near the mouth stops the salt water from
  travelling upstream and turns the upstream reach into a fresh-water pool (in
  normal operation the gates are closed and water overflows them; during floods
  the gates are opened to pass the flood). The upstream water level rises, so
  the groundwater along the river is recharged by fresh water seeping through
  the bed.
- **Subsurface path**: the barrage stops the river water, but the aquifer is
  continuous beneath it. Seawater also intrudes underground from the coast. The
  depth of the fresh–salt interface is about 40 times the freshwater head above
  sea level (the Ghyben–Herzberg relation; the reciprocal of the 2.5 % density
  difference).

## Mechanisms needed for the reproduction

![Schematic of the mechanisms](figs/mechanism.png)

Schematic (scales exaggerated). (a) No barrage: the salt wedge travels
upstream, and salt water seeping through the bed sinks to the bottom of the
aquifer and spreads. (b) With barrage: the wedge stops at the barrage and fresh
water infiltrates upstream; the aquifer is continuous under the barrage.
(c)(d) Across the river: with the tide, the river level and the bank
groundwater level swap order, so infiltration and seepage alternate.

The mechanisms at work in this example and the settings that carry them:

| Real phenomenon | Mechanism in the model | Setting |
|---|---|---|
| River fresh water flows to the sea; the tide moves the flow back and forth | Shallow-water flow (depth-averaged). The tide level is imposed in the sea, the river discharge enters at the upstream end | fn_tide (M2 tide), segment inflow |
| Seawater travels up along the river bed | Surface salt layer (the thickness of salt water at the bottom of the water depth). It moves by an exchange flow, in which the bottom pressure difference from the density difference drives salt water up along the bed while the same volume of fresh water leaves toward the sea above it (with inertia, never beyond the limit of a two-layer flow, and acting toward the sea mask too), and by being carried by the depth-averaged flow | `f_salt_surf = 1`, `f_salt_current = 1` (default) |
| The barrage stops the salt water | The barrage is a step in the terrain (crest +1.0 m > high water +0.6 m). Overflow goes downstream only, and bottom salt water can cross only the part that reaches above the crest | step in the ground elevation z |
| Salt water seeps through the bed, groundwater seeps out | Infiltration through the bed (Green-Ampt) takes the bottom salt water touching the bed first. Water overflowing the aquifer leaves from the upper fresh water first. Infiltration when the river level is above the bank groundwater at high tide, seepage when below at low tide | `f_salt_exch = 1` (default), `f_gwvertical = 2` |
| Infiltrated salt water spreads in the ground | Salt water in the aquifer is at the bottom (denser, it sinks) and flows sideways driven by the density difference and the groundwater gradient | `f_salt_gw = 1`, `f_gwlateral = 1` |
| Seawater intrudes underground from the coast | The aquifer under the sea is filled with salt water and flows landward from below the sea floor | `fn_salt_hgs0` |
| The aquifer is continuous under the barrage | The aquifer is continuous at the barrage too (no special setting needed). Whether salt water passes under the barrage depends on the difference in groundwater head between its two sides | — |
| Clogging of the river bed (comparison cases) | River-bed exchange capacity: the infiltration capacity of river cells is replaced by k_bed, and the aquifer flow between the river and the banks is throttled by the same cap (salt water too) | `f_gwbed = 1`, `fn_rw` (river mask) |

Turning off the exchange between the bed and the ground (row 4;
`f_salt_exch = 0`) treats water infiltrating through the bed and water seeping
out as fresh, so salt water from the river does not enter the ground. This
example also computes that case to compare how much of the salinization of the
ground comes via the river.

## Geometry and settings

![Settings](figs/setup.png)

Left: terrain (red = barrage). Right: longitudinal section along the river
centre.

3.6 km × 0.96 km, dx = dy = 40 m (90 × 24 cells). Upstream is west, the sea
is east.

| x (km) | Column i | Contents |
|---|---|---|
| 0–3.0 | 1–75 | Land (ground elevation +3 m) and the river (120 m wide = rows 11–13, bed +1 → −4 m, slope about 1/600) |
| 3.0–3.48 | 76–87 | Solved sea (5 m deep; initially entirely salt water, `fn_salt_hss0`) |
| 3.48–3.6 | 88–90 | Sea mask (all-salt boundary forcing the tide; its water column is 5 m, the same as the solved sea) |

- **River bed**: it reaches sea level 2.4 km from the mouth and lies above it
  farther upstream. Even at high tide the salt water cannot go beyond 2.7 km from
  the mouth (bed +0.6 m). In this terrain both the height of the bed and the river
  discharge set the length of the wedge.
- **Barrage**: the three river cells 500 m from the mouth (i = 63; bed −3.2 m)
  are given terrain with a crest at +1.0 m. This corresponds to an estuary barrage in
  normal operation with its gates closed and overflowing. The river upstream of
  the barrage is ponded (starting from an initial water level of +1.2 m).
- **Tide**: M2 (period 12.42 hours), amplitude 0.6 m (`data/tide.txt`,
  generated by gen_data.py).
- **River discharge**: into the western end of the river, a flood of
  200 m³/s for the first 1.5 days, lowered to a normal 20 m³/s on day 2 and
  constant thereafter (low-flow season = the wedge travels upstream). The normal
  depth upstream is about 1.0 m and 0.25 m, respectively.
- **Groundwater**: layer 1 (aquifer bottom −10 m, soil-layer thickness =
  ground elevation + 10 m, specific yield 0.2). Vertical: Green-Ampt
  (K_sv = 1e-4 m/s, the same for the river bed); lateral: nonlinear
  Boussinesq (K_sh = 1e-2 m/s, sand with gravel; a value chosen so that the
  change in the bank aquifer is visible within 20 days — in an aquifer of
  1e-4 to 1e-3 m/s the same change takes years).
- **Initial state of the aquifer**: there is no input that gives the initial
  subsurface storage as a map (only the uniform initial saturation
  `gw_sat0`), so the land aquifer starts empty and is filled
  with fresh water by uniform rain of 50 mm/h for the first 42 hours and the
  river water of the flood (during this time the tip of the wedge is 0.2–1.1 km
  from the mouth). The aquifer under the sea is initially entirely salt
  (`fn_salt_hgs0`).
- dt = 3 s, 20 days. About 12 minutes per case (gfortran, 4 threads).

| Case | Settings file | Barrage | f_salt_exch (exchange of salt water between the bed / ground surface and the aquifer) |
|---|---|---|---|
| No barrage | param_nobarrage.txt | none | 1 (default: infiltration takes the bottom salt water first, seepage the upper fresh water first) |
| Barrage | param_barrage.txt | yes | 1 |
| No barrage, no exchange | param_nobarrage_off.txt | none | 0 (exchanged water treated as fresh = comparison with salinization via the river turned off) |
| Barrage, no exchange | param_barrage_off.txt | yes | 0 |
| No barrage, seepage by mixing ratio | param_nobarrage_mix.txt | none | 2 (seeping water mixed in the aquifer's salt fraction = lower-bound estimate) |
| Barrage, seepage by mixing ratio | param_barrage_mix.txt | yes | 2 |
| No barrage, clogged river bed | param_nobarrage_clog.txt | none | 1, with river-bed exchange capacity k_bed = 1e-6 m/s (two orders below the surrounding infiltration capacity 1e-4 m/s) |
| Barrage, clogged river bed | param_barrage_clog.txt | yes | 1, the same |

The common settings (shallow water, boundaries, rain, groundwater) are
collected in param_common.txt, and each param points to the same file with
fn_enc, fn_boundary, fn_precip and fn_gwflow. The two clogged-bed cases read
the groundwater settings from param_gwflow_clog.txt (the same values plus the
river-bed exchange capacity) and use the river mask data/rw.txt.

## How to run

```
cd examples/estuary_barrage
make                       # links and data/ (gen_data.py)
make run                   # the eight cases in turn (about 12 minutes each)
python3 plot_results.py en # en/figs/*.png and the table (without en: figs/, Japanese labels)
```

## Results

![Plan view](figs/plan.png)

Plan view after 20 days. From left: no bed salt exchange, with exchange,
clogged river bed. Warm colours = salt fraction of the aquifer thickness
Hgs/(sd·sy), blue = bottom salt layer in the river (Hss > 0.05 m; it hides the
aquifer below), green line = barrage.

![Longitudinal section](figs/profile.png)

Longitudinal section along the river centre after 20 days
(f_salt_exch = 1). Red = salt water in the aquifer, dark blue = bottom salt
layer in the river, light blue = fresh water in the river.

![Cross-section](figs/cross.png)

Cross-section across the river after 20 days (no barrage, 1.5 km from the
mouth). With an open bed the salt water spreads along the bottom of the bank
aquifer; with a clogged bed it stays right below the river. The time shown is close to
low tide: the tip of the wedge is just upstream of the section (1.56 km from the
mouth), and the salt water on the river bed in the section is only about 0.2 m thick
(the tip moves back and forth between 1.5 and 2.2 km with the tide).

![Time series](figs/series.png)

Left: salt in the aquifer landward of the mouth (x < 3 km) (dotted = the
lower-bound estimate with seepage split by mixing ratio, dash-dot = clogged
river bed). Right: distance of
the salt-wedge tip (the most upstream cell on the river centre line with
Hss > 0.05 m) from the mouth. Values every 3 hours; they swing with the tidal
phase. Grey = the preliminary flood-and-rain stage.

| Case | Salt in the aquifer (10³ m³) | Distance of the salt front below the bed (fraction 0.5) from the mouth (km) | Salt fraction below the bed upstream of the barrage site | Salt fraction within 80 m of the banks in the same reach | Wedge tip (last 2 days, km from mouth) | Bottom salt in the river (mean over the last 2 days, 10³ m³) |
|---|---:|---:|---:|---:|---:|---:|
| No barrage, no exchange | 68 | — (coast only) | 0.000 | 0.000 | 1.48–2.24 | 442 |
| No barrage | 1,195 | 2.20 | 0.677 | 0.313 | 1.48–2.24 | 441 |
| No barrage, seepage by mixing ratio | 859 | 2.00 | 0.459 | 0.211 | 1.48–2.24 | 441 |
| Barrage, no exchange | 61 | — (coast only) | 0.000 | 0.000 | 0.48 (barrage) | 181 |
| Barrage | 270 | 0.48 (barrage) | 0.000 | 0.000 | 0.48 (barrage) | 181 |
| Barrage, seepage by mixing ratio | 202 | 0.44 | 0.000 | 0.000 | 0.48 (barrage) | 181 |
| No barrage, clogged river bed | 475 | 1.80 | 0.516 | 0.000 | 1.48–2.24 | 442 |
| Barrage, clogged river bed | 220 | 0.44 | 0.004 | 0.000 | 0.48 (barrage) | 181 |

(The table is printed by `python3 plot_results.py`.)

- **Salt wedge**: without a barrage the wedge reaches 1.5–2.2 km from the mouth and
  moves back and forth with the tide. It stops short of 2.4 km, where the river bed
  rises above sea level. At the mouth the river water leaves in a layer 0.45 m thick
  on top of the salt water (0.48 m from the limit of the two-layer flow;
  [§4 of the page on the fresh/salt two-layer model](../../../docs/en/users_guide/salt_models.md#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)).
  With the barrage it stops just downstream of the barrage
  (overflow goes downstream only, and the bottom salt water does not reach the
  crest).
- **Salinization not via the river**: with the exchange of salt water between
  the bed / ground surface and the aquifer turned off (no exchange), the salt in
  the aquifer is only what intrudes underground from the coast, and it hardly
  changes with the barrage (68 / 61 ×10³ m³).
- **Salinization via the river**: with the exchange, 1,195 ×10³ m³ without the
  barrage and 270 ×10³ m³ with it. Over the last 5 days it grows by 35 ×10³ m³
  a day without the barrage and by 3 ×10³ m³ a day with it. Without the
  barrage the aquifer below the bed covered by the wedge becomes entirely salt
  up to 2.0 km from the mouth, and in that reach nearly half of the aquifer within
  80 m of the banks becomes salt (the salt spreads 160–280 m into the banks).
  This is because at every high tide the bottom salt water seeps through the
  bed and, being denser, sinks to the bottom of the aquifer and spreads
  sideways.
- **Upstream of the barrage**: with the barrage salinization stays within the
  500 m downstream of it, and upstream the groundwater head rises with the fresh
  infiltration. The aquifer is continuous under the barrage, but the salt water
  does not pass upstream: the difference in water level across the barrage
  (1.1 m on average) is much larger than the head added by the weight of the
  salt water in the ground (0.17 m for a thickness of 7 m), so the groundwater
  under the barrage flows downstream. Where this difference is small, the salt
  water does pass under the barrage (see "Clogged river bed" below).
- **Range of the estimate**: the model treats salt water seeping through the
  bed as sinking to the bottom of the aquifer at once (default). Salt water that
  enters at high tide therefore does not return at low tide, and salinization
  right below the bed comes out on the high side (upper bound). Computing the
  opposite extreme, where seeping water leaves mixed in the aquifer's salt
  fraction (f_salt_exch = 2), gives 859 ×10³ m³ without the barrage and
  202 ×10³ m³ with it, 25–28 % lower.
  This is because more of the salt water that enters at high tide returns to the
  river at low tide. The effect of the barrage (a little over 20 % of the value without
  it) is nearly the same at both ends of the range.
- **Clogged river bed**: with the river-bed exchange capacity two orders below
  the surrounding infiltration capacity (1e-6 m/s), the salt in the aquifer
  falls from 1,195 to 475 ×10³ m³ without the barrage and from 270 to
  220 ×10³ m³ with it. The salt water does enter the aquifer
  right below the river (salt fraction below the bed upstream of the barrage
  site 0.52) but hardly spreads into the bank aquifer (below 0.001 within 80 m
  of the banks). Both the seepage through the bed and the flow from below the
  river to the banks are limited by the same capacity, so after 20 days the
  ground along the river is still fresh. The salt wedge itself is not
  affected by the clogging (its tip is at 1.5–2.2 km, the same as with the open bed).
  With the barrage, the impounded water hardly recharges the groundwater, and
  the water table in the banks upstream of the barrage falls day by day to +0.2 to
  +0.4 m after 20 days (+1.0 to +1.1 m with the open bed). The head that pushes
  downstream approaches the head added by the weight of the salt water (0.17 m), and
  the salt water starts to pass under the barrage along the bottom of the aquifer:
  after 20 days it reaches 0.12 km upstream (where it is at least 10 cm thick).
  Depending on the state of the bed, a barrage alone does not stop the underground path.
- **The first days**: the salt in the aquifer rises sharply on the first day because
  salt water flows into the land aquifer, which starts empty, from the aquifer under the
  sea and through the bed near the mouth. As rain and river water fill the aquifer, the
  salt water is pushed back to the sea and its volume falls until day 2 to 5. The
  differences between the cases show in the growth after that.

## What this model cannot represent (differences from real phenomena)

- **Mixing of the layers**: the vertical is represented by the thicknesses of
  two layers, fresh and salt, with an always sharp interface. Mixing at the
  interface (generation of brackish water) and the vertical velocity profile in
  real estuaries are not solved. The position of the wedge tip changes with the
  friction coefficient of the salt layer (salt_ni) and the share of the salt
  layer carried by the flow (salt_alpha), so applying it to a real river needs
  calibration against observations (in a 10-day run without the barrage, raising
  salt_ni from the default 0.01 to 0.025 moves the tip from 1.5–2.2 km back to
  1.4–2.1 km and lowers the salt in the aquifer from 826 to 750 ×10³ m³).
- **Subsurface transition zone**: in real aquifers dispersion creates a
  transition zone of finite width between fresh and salt water, and dense salt
  water sinks in fingers (fingering). Here the salt water moves to the bottom of
  the aquifer at once and there is no transition zone. Where there is no net
  infiltration, salt water on the river bed does not enter the aquifer.
- **Offshore boundary**: the cells of the offshore sea mask are given
  a water column at the tide level that is all salt water, without the upper
  layer of fresh river water spreading offshore. Salt water creeps in along the
  bottom from the mask, so the computed sea stays filled with salt water (97 % of
  its water over the last 2 days), and the river water spreads over the surface in a
  layer 0.14 m thick and leaves. In a 10-day run with the sea mask placed directly
  outside the mouth, the tip of the wedge is at the same 1.5–2.2 km and the salt in
  the aquifer is 836 ×10³ m³, almost the same as with the settings of this example
  (826 ×10³ m³). The return of fresh water stored along the coast into the mouth with
  the tide is not represented.
- **Compressed time**: the lateral hydraulic conductivity of 1e-2 m/s is a value
  for seeing the change within 20 days. In typical aquifers (1e-4 to
  1e-3 m/s) the same spreading takes years.
- **The river-bed exchange capacity is a given value**: the degree of clogging
  (k_bed) is a given to be determined from permeability tests of the bed or
  from observations of the water-level difference and flow between the river
  and the groundwater; 1e-6 m/s in this example is a schematic value. Changes of
  the clogging layer over time (scouring by floods, redeposition of fines) are
  not represented.
- **Gate operation**: the crest is fixed; opening the gates during floods is not
  represented.

## Notes

- **Give the barrage as terrain**: give the crest of a barrage across the river
  as a step in the ground elevation (the virtual walls of levees and seawalls
  can stand only between a river and the protected land or between sea and
  land, and cannot be used for a structure across the river). If the crest is
  lower than high water, the flow over it from the sea side to upstream at high
  tide carries salt water (it is carried with the depth-averaged fraction of
  salt water, so the salt layer below the crest is counted as having crossed
  too).
- Culverts, gates and other structures
  ([structures](../../../docs/en/users_guide/structure.md)) carry only water by
  default (`f_salt_struct = 0`) and leave the salt water on the intake side.
  For runs in which pumping stations or sluices carry salt water, give
  `f_salt_struct = 1` (bottom salt water first)
  ([fresh/salt two layers](../../../docs/en/users_guide/salt.md#transfer-of-salt-water-by-structures-f_salt_struct)).
  This example uses no structures.
