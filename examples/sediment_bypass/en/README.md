# sediment_bypass — reducing reservoir sedimentation with a sediment bypass tunnel

English mirror of examples/sediment_bypass/README.md

[日本語](../README.md)

A sediment bypass tunnel (SBT) takes in flood water and sediment at the upstream end of a reservoir and carries them
through a tunnel outside the reservoir to the river below the dam. By keeping the sediment out of the reservoir, it slows
the loss of the volume available to store water (reservoir sedimentation). This example places a diversion weir and a
tunnel, as terrain, in a schematic valley with a dam, and compares five years of sedimentation in a reservoir with and
without an SBT. It computes both years in which every flood stays within the capacity of the tunnel and years that
include a big flood exceeding it, to show when the bypass works and when it does not.

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of any particular dam. How
sediment builds up in a reservoir without a bypass (the shape and advance of the delta, the trapping of fine sediment) is
treated in detail in [part 1 of reservoir_sediment](../../reservoir_sediment/en/sedimentation.md). The valley, sediment and flood settings of
this example are taken from that example.

**Contents**

- [How sediment bypassing works](#how-sediment-bypassing-works)
- [Mechanisms needed](#mechanisms-needed)
- [Geometry and settings](#geometry-and-settings)
- [Cases](#cases)
- [Five years of sedimentation compared](#five-years-of-sedimentation-compared)
- [Checks of the tunnel flow and the sediment budget](#checks-of-the-tunnel-flow-and-the-sediment-budget)
- [The one-cell-wide intake](#the-one-cell-wide-intake)
- [Limitations and accuracy](#limitations-and-accuracy)
- [How to run](#how-to-run)

## How sediment bypassing works

- **Layout**: a diversion weir is placed at the upstream end of the reservoir (where the reservoir water does not reach
  and the flow is fast), and water is taken into the tunnel through an intake beside it. The tunnel runs through the
  mountain and comes out below the dam. It is used only during floods, and passes the sediment-laden flood water outside
  the reservoir in one go.
- **Flow**: the tunnel is built to run as an open channel (not full), and its steep slope and fast flow carry gravel
  through as well.
- **Limits**: in floods larger than the tunnel can carry, the rest of the water overflows the diversion weir into the
  reservoir, and the sediment it carries settles there. Abrasion of the tunnel invert by gravel is a major maintenance
  problem.

What is written here is a general description. This example does not use the dimensions of any real facility.

How a river carries sediment and how the sediment fills a reservoir are explained from the beginning in the primer
[River sediment and bed change](../../../docs/en/users_guide/river_sediment.md).

## Mechanisms needed

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Floods carry gravel along the bed and deposit it at the upstream end of the reservoir where the flow slows | Bed load (MPM formula) and the bed continuity equation. The original bed does not erode (soil depth 0); only deposited sediment moves | `f_fluvial = 1`, `f_qbform = 2`, `fn_sd` |
| Silt is carried in suspension and settles deep in the reservoir | Advection of the suspended sediment concentration (carried by discharges that do not mix it with the neighbouring rows) with entrainment and settling, and the ledger of bed fines | `f_suspend = 1`, `f_bedfines = 1`, `inflow_cs`, `f_scalar_flux = 1` |
| Diversion weir and dam | Represented as terrain (two columns each; the crest of the dam's spillway is the normal water level). Structures (weirs, gates) carry no sediment, so they are not used | `fn_z` |
| Tunnel | A roofless trench one cell (10 m) wide cut into the ridge outside the valley. Its floor does not erode. Water and sediment flow by the same equations as in the valley | `fn_z`, `fn_sd` |
| Gravel rolls down the delta front; gravel on the bottom of a deep reservoir does not climb the face of the dam | Correction of the transport direction by the bed slope, angle-of-repose avalanching, cap on the shear for up-steps, distribution of bed load along the water discharge | `fluv_slope = 1`, `f_repose = 1`, `fluv_stepcap = 1`, `fluv_route = 1` |
| Years of terrain change | Morphological factor (hydraulics in real time, only the terrain change multiplied by 100) | `morfac = 100` |

Cutting the tunnel into the terrain as a trench is a simplification of this example (our own). Because the tunnel is
solved on the same raster as the valley, the gravel flowing through it and the deposition and erosion inside it are
computed directly. Culverts (structures) carry only water and do not represent the delay in a pipe several kilometres
long, so they are not used ([structures](../../../docs/en/users_guide/structure.md)).

## Geometry and settings

![Setup](figs/setup.webp)

(a) Terrain and the initial pool (blue: depth). The orange dashed line is the tunnel. (b) Long profile along the valley
centre line and the tunnel invert.

- **Domain and grid**: 3,500 m × 260 m, grid spacing 10 m (350 × 26 cells), time step 0.25 s. x points down the valley.
- **Valley and dam**: bed slope 1/100, valley floor 100 m wide, valley walls at 31°. The dam is two columns at
  x = 2,980–3,000 m with its crest at 126 m (26 m above the bed at the dam), and has a free-overflow spillway 40 m wide in
  the middle (crest 120 m = normal water level). The reservoir is 2 km long and holds 2.37 million m³.
- **Diversion weir**: two columns at the upstream end of the reservoir (x = 1,000–1,020 m, where the original bed meets
  the normal water level), with its crest 6 m above the bed.
- **Tunnel**: enters northward from the left bank just upstream of the weir (x = 985 m), runs east through the ridge outside
  the valley (y = 125–135 m), and returns to the valley 200 m below the dam (x = 3,195 m). It is 10 m wide, 2,380 m long,
  with a slope of 1/107 (invert 120.05 m at the intake and 97.95 m at the outlet, each level with the valley bed there).
  Its floor does not erode. The surrounding ridge stands 32 m above the bed and water does not overtop it.
- **Floods and sediment**: a representative flood of 200 m³/s lasts 10 days a year; with a morphological factor of 100,
  one year is computed in 2.4 hours. Gravel (10 mm) enters at the upstream end at 0.2 m³/s, and silt (30 μm, settling
  velocity 0.8 mm/s) at a volume concentration of 0.05 % (0.1 m³/s). That is 430,000 m³ a year as bulk volume
  (porosity 0.4).
- **Initial state**: the reservoir at the normal water level of 120 m; the river upstream of the weir, the tunnel and the
  river below the dam start dry. The east edge of the domain is a free outflow; the other edges are walls.
- **Time step and terrain update**: the terrain is updated every step (`dt_geomorph = 0.25`), and the limit on the bed
  change per edge per update, `fluv_dzmax`, is 0.2 m (default 0.05 m; the reason is in
  [the one-cell-wide intake](#the-one-cell-wide-intake)).

## Cases

| Case | Settings | Content |
|---|---|---|
| `bypass` | param.txt | With SBT. Each year, the representative flood of 200 m³/s for 10 days |
| `nobypass` | param_nobypass.txt | Without SBT (the same valley and dam with neither weir nor tunnel). Floods as in `bypass` |
| `bypass_flood` | param_bypass_flood.txt | With SBT. Each year 8 days at 200 m³/s and 2 days of a big flood of 500 m³/s exceeding the tunnel capacity (sediment feed 0.45 m³/s; about the 0.9 power of discharge by MPM) |
| `nobypass_flood` | param_nobypass_flood.txt | Without SBT. Floods as in `bypass_flood` |

Every case covers 5 years (12 hours of flow).

## Five years of sedimentation compared

![Bed change](figs/plan.webp)

Bed change after 5 years (red: deposition). Brown line: diversion weir; black line: dam; orange dashed line: tunnel.

![Capacity and discharge](figs/capacity.svg)

(a) Reservoir capacity below the normal water level. (b) Discharge splitting between the tunnel and the reservoir at
x = 1,495 m (the two cases with SBT).

![Long profile](figs/profile.svg)

Bed along the valley centre line after 5 years.

| Case | Capacity after 5 years | Deposit in the reservoir (weir to dam) | Deposit in the river upstream of the weir | Water through the tunnel (years 2–5) | Sediment leaving the domain |
|---|---|---|---|---|---|
| `nobypass` | 58 % | 1.45 million m³ (67 % of supply) | 0.14 million m³ (7 %) | — | 26 % |
| `bypass` | 100 % | 0 | 0.14 million m³ (6 %) | 100 % | 93 % |
| `nobypass_flood` | 52 % | 1.71 million m³ (65 %) | 0.15 million m³ (6 %) | — | 29 % |
| `bypass_flood` | 90 % | 0.27 million m³ (10 %) | 0.14 million m³ (5 %) | 85 % | 84 % |

Deposits are bulk volumes (porosity 0.4); percentages are relative to the bulk volume of sediment supplied over the 5
years (2.16 million m³ for `bypass` and `nobypass`, 2.63 million m³ for the two cases with big floods). The sediment that
passes through the reservoir without SBT and leaves the domain is mainly silt overflowing the spillway.

- **When every flood is within the tunnel capacity (`bypass`)**: all of the 200 m³/s enters the tunnel, and neither water
  nor sediment enters the reservoir. The reservoir capacity does not decrease in 5 years. Without SBT, 42 % of the
  capacity is lost in the same 5 years (a delta advances from the upstream end of the reservoir, its front reaching
  x = 2,200 m in 5 years). This is the result of floods always staying within the tunnel capacity, and is the upper end of
  what an SBT can do.
- **With big floods exceeding the capacity (`bypass_flood`)**: during the big flood of 500 m³/s the tunnel carries about
  275 m³/s, and the rest overflows the diversion weir into the reservoir (190–265 m³/s in the records of the transect at
  x = 1,495 m). The sediment brought by the two days of big flood builds a delta at the upstream end of the reservoir
  (front at x = 1,600 m after 5 years), and the capacity decreases by 10 % in 5 years. Without SBT it decreases by 48 %
  over the same 5 years, so the deposit in the reservoir falls from 1.71 to 0.27 million m³, about one sixth. The big
  flood takes up 20 % of the flood days of a year, but water enters the reservoir almost only on those days.
- **In front of the diversion weir**: the pool in front of the weir fills with gravel to just below the crest (0.2–0.5 m
  below it) by the middle of the first year. After that, gravel flows over the filled forebay into the tunnel. The
  deposit in the river upstream of the weir (about 4 m at 100 m upstream of the weir, about 0.8 m at 500 m) is almost the
  same as the deposit at the upstream end of the reservoir without SBT. The SBT reduces the sedimentation inside the
  reservoir, but not the rise of the river bed upstream of it.
- **Below the dam**: the gravel leaving the tunnel outlet runs straight down the 1/100 river below and hardly deposits there
  (the river below is only 300 m long and its original bed does not erode). To look at bed changes downstream, take a
  longer reach below the dam.

## Checks of the tunnel flow and the sediment budget

- **Uniform flow in the tunnel**: in the middle of the tunnel (probe 3, x = 1,995 m), the depth after 5 years is 3.283 m
  and the velocity 6.093 m/s. This agrees with Manning uniform flow (unit discharge 20 m²/s, roughness 0.035, slope
  0.00932, wide rectangular section without wall friction): 3.282 m and 6.093 m/s (Froude number 1.07). Only 2,000 m³
  deposits on the tunnel floor in 5 years; the 200 m³/s flow carries all the incoming gravel through.
- **Sediment budget**: in `bypass`, the gravel leaving through the east edge of the domain is 1.296 million m³ (bulk). The
  silt supply of 0.720 million m³ passes the reservoir almost entirely, giving 2.016 million m³ in total. This agrees with
  "supply 2.160 million m³ − deposit in the domain 0.148 million m³" = 2.012 million m³ (the difference of 4,000 m³ comes
  from assuming that all the silt passes; part of the silt settles in the domain).
- **Water budget**: from the second year on, the discharge below the dam and the tunnel outlet (transect 3) equals the
  inflow, 200.0 m³/s, and the conserved quantity S in Log.txt stays almost constant (2.837 m; it changes by 0.3 mm from the end
  of the second year to the end of the fifth).

## The one-cell-wide intake

With `fluv_dzmax` left at its default of 0.05 m and the terrain updated every 1 s, the intake cell of the tunnel (the
second cell through the valley wall) fills up to the crest of the diversion weir within the first year. After that, the
discharge entering the tunnel keeps falling, down to 27 m³/s at the end of the year.

This is not physics but a consequence of a limit in the bed-load computation. Gravel gathers in the intake cell through
several edges on the valley side (axial and diagonal), while only one edge, into the tunnel, carries it away.
`fluv_dzmax` caps the amount of bed one edge can move in one update, so once that single outgoing edge reaches the cap the
cell cannot pass on what gathers and fills up. The filled surface forms a step at the angle of repose (30°) against the
next cell in the tunnel (bed update in the [sediment transport notes](../../../docs/en/users_guide/sediment.md)).

This example uses `dt_geomorph = 0.25` (every step) and `fluv_dzmax = 0.2` so that the cap does not act at the intake.
A one-year computation with `dt_geomorph = 1.0` and `fluv_dzmax = 0.5` instead also kept the tunnel discharge at
200 m³/s without filling the intake, with almost the same results. When a computation gathers sediment into a
one-cell-wide channel, check the bed of the intake cell and the count in the warning "fluvial dzmax clip fired".

**The discharge entering the intake is on the large side.** The water coming down the valley rounds the corner of the
valley wall in front of the diversion weir into the one-cell-wide intake. With the default adjustment of the passage
widths, a short cut across that corner remains, and the discharge of such a narrow opening comes out large
([Passage width](../../../docs/en/users_guide/passage_width.md#corner-rule) §5.4). Adding the corner rule for walls
(`f_opening_dynamic = 4` in `&list_enc`; the default is 3) to `bypass_flood` (`make corner`) changes the results as
follows.

| `bypass_flood` | Discharge into the tunnel in the big flood | Discharge into the reservoir (x = 1,495 m) | Capacity after 5 years | Deposit in the reservoir (weir to dam) | Deposit in the river upstream of the weir | Water through the tunnel (years 2–5) | Sediment leaving the domain |
|---|---|---|---|---|---|---|---|
| Default (3) | about 275 m³/s | 190–265 m³/s | 90 % | 0.27 million m³ (10 %) | 0.14 million m³ (5 %) | 85 % | 84 % |
| Corner rule (4) | about 260 m³/s | 210–275 m³/s | 89 % | 0.31 million m³ (12 %) | 0.15 million m³ (6 %) | 83 % | 82 % |

The discharge entering the tunnel in the big flood falls by a few percent, and that much more water and sediment enter the
reservoir. After 5 years the deposit in the reservoir is a little over 10 % larger and the capacity 1 percentage point
smaller, which does not change the conclusion against the reservoir without SBT (deposit 1.71 million m³, capacity 52 %).

## Limitations and accuracy

- **No pressurized flow**: the tunnel is a roofless trench, so flow filling the tunnel and pressurized flow at the intake
  are not represented. The discharge entering the tunnel is set, as an open channel, by the water levels at the intake
  and the diversion weir. In floods beyond the capacity, the real intake discharge can be smaller than in this computation.
- **No wall friction**: being depth-averaged in the plane, the model has friction on the floor only. The resistance of the
  side walls of a 10 m wide tunnel is missing, so the velocity is on the high side. The roughness is the valley value of
  0.035, not that of a concrete lining.
- **No abrasion of the tunnel floor**: the floor is treated as a non-erodible surface, so abrasion by gravel is not
  computed.
- **Tunnel width of one cell**: the tunnel width is set by the grid spacing. A 5 m wide tunnel needs a 5 m grid (four
  times the cells and half the time step). The discharge entering the intake is on the large side
  ([The one-cell-wide intake](#the-one-cell-wide-intake)). The bends of the tunnel are the right-angled corners of the
  raster, and bend losses are not represented.
- **Operation and flood shape**: the opening and closing of an intake gate, ordinary low flows, and the rise and recession
  of floods are not included. Floods have only two constant discharges. The effect of an SBT changes greatly with the
  distribution of flood sizes and frequencies (the difference between `bypass` and `bypass_flood`).
- **Phenomena in the reservoir**: plunging of turbid water (density currents), stratification and sorting by grain size are
  not represented (single-size gravel and silt). The delta front is set by the angle of repose and is steeper than
  observed ([limits of reservoir_sediment](../../reservoir_sediment/en/sedimentation.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- **Morphological factor**: with morfac = 100, short changes within a flood (how fast the forebay fills) are stretched 100
  times in time.

## How to run

```bash
cd examples/sediment_bypass
make            # link to the executable in bin/, and the inputs and settings (make_init.py)
make run        # compute the 4 cases (make -j2 run runs two at a time)
make corner     # bypass_flood with the corner rule for walls ("The one-cell-wide intake"; optional)
make figs       # draw the figures (python3 plot_results.py and python3 plot_results.py en)
python3 plot_results.py   # figures and the numbers for the tables in the README (standard output)
```

One case takes 55–100 minutes on one thread and 40–60 minutes on two (a guide for the machine this example was made on).

The weir height (`WEIR_H`), the position and slope of the tunnel (`X_IN`, `X_OUT`, `Y_T`), and the size and duration of
the big flood (`Q_BIG`, `QB_BIG`, `BIG_MIN`) can be changed at the top of make_init.py. After changing them, recompute
from `make clean`.
