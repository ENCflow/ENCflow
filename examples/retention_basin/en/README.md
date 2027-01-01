# retention_basin — three ways to let water into the same storage area (floods a retention basin works for and floods it does not)

English mirror of [examples/retention_basin/README.md](../README.md)

Storing flood water on low land along a river lowers the peak downstream. This example takes a storage area of the
same size and the same ground (2.0 km × 0.5 km), changes only the way river water is let into it, and compares how the
peak discharge at a weak section downstream changes.

- Ways of letting water in: no basin / natural storage with no levee (water enters over a natural levee) / open
  levee (kasumi levee; water flows back in through a gap at the downstream end of the levee) / overflow levee (water
  overflows a stretch with a lowered crest; three crest heights)
- Floods: design flood / double peak (the design flood twice, 15 hours apart) / long flood (the same peak with twice
  the volume) / exceeding flood (1.3 times the peak) / small flood

The overflow-levee cases are also compared with a simple storage calculation used in practice (the inflow over the
levee is followed with the Honma formula and the stage–volume relation of the storage area, from the river level in
front of the overflow levee in the run without the basin). The values are schematic, chosen to make the phenomena easy
to see; this is not a reproduction of a particular retention basin.

**Key results** (numbers in "Results" below)

- For the design flood, the overflow levee mid (crest 4.0 m) lowers the peak most (1,497 → 1,264 m³/s at the weak
  section). With the low crest the storage area is nearly full around the peak and the peak falls by 207 m³/s; with the
  high crest the overflow starts late and the peak falls by 155 m³/s. None of the ways of letting water in brings the
  peak down to the capacity of the weak section, 1,200 m³/s (the capacity of this storage area is not enough).
- When the shape of the flood changes, the crest that works best changes. For the long flood, the double peak and the
  exceeding flood the high crest works best (−143, −173 and −198 m³/s), the mid one gives −69, −139 and −132, and the
  low one −35, −91 and −106. With the low and mid crests the storage area fills up in the first half of the flood (it
  fills too early), and the discharge then jumps up.
- Natural storage and the open levee take water from the start of the flood, so they lower the peak of the design and
  larger floods by only 8–56 m³/s. On the other hand, only these two lower the peak of the small flood (900 m³/s; −51
  and −31 m³/s), and each time the storage area stays under water for 22–31 hours. The overflow levees let no water in
  during the small flood.
- A retention basin also delays the danger. For the design flood, the low crest delays the time at which the capacity
  is exceeded from 6.2 to 8.1 hours and shortens the time above it from 5.0 to 3.6 hours. For the exceeding flood the
  delay is 0.8 hours at most, and almost none with the high crest.
- A simple storage calculation that uses the water level of the run without the basin predicts, for the low and mid
  crests, that the storage area fills up before the peak in every flood and does not lower the peak (the 2D runs give
  −35 to −233 m³/s). It leaves out the effect that, as the overflow reduces the discharge downstream, the river level in
  front of the overflow levee falls (for the design flood with the mid crest, the maximum level 34.44 → 33.92 m) and the
  overflow levels off.
- Making the overflow coefficient 0.8 times Honma's changes the peak by only +11 and −14 m³/s (design and exceeding
  floods). With less overflow the river level falls less, the overflow depth increases and the overflow recovers.
- With the overflow levees, the storage area holds water for 37–55 hours from the inflow until it has drained through
  the drain gate. In the double peak, about half of the water is still in the storage area between the two floods (with the mid crest,
  3.0 → 1.5 million m³), and with the low and mid crests the second peak falls less than the first (with the mid crest,
  −233 → −139 m³/s).

**Contents**

- [What happens at real retention basins and open levees](#what-happens-at-real-retention-basins-and-open-levees)
- [Mechanisms needed](#mechanisms-needed)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Related documents](#related-documents)

## What happens at real retention basins and open levees

- **Retention basins and overflow levees**: a retention basin stores part of a flood on low land along the river to
  lower the downstream peak. Many retention basins in Japan let water in only when the river level exceeds the crest of
  an overflow levee, a stretch of levee with a lowered crest, and return it to the river through drain gates after the
  flood. In ordinary times they are used as farmland, parks and so on. The Tsurumi River multipurpose retention basin
  (Yokohama) has a total storage of about 3.9 million m³; in Typhoon Hagibis (2019) inflow began at about 8:50 on
  12 October (MLIT Keihin River Office).
- **Open levees (kasumi levees)**: an open levee is a discontinuous levee with a gap in an embanked stretch, where the
  levee downstream of the gap is extended landward so that it overlaps the levee upstream of the gap (MLIT). In a flood,
  water flows back in through the gap and is stored temporarily behind the levee, and water that overflowed upstream
  returns to the river through the gap (MLIT Hokuriku Regional Development Bureau).
- **Natural storage, and losing it**: low land along a river stores flood water temporarily even without levees. The
  2021 river-basin flood management laws (the amendment of the Specified Urban River Inundation Countermeasures Act)
  created a system that designates such land as "storage function conservation areas" and requires notification of
  filling and similar works (MLIT). In the example [confluence_backwater](../../confluence_backwater/en/README.md),
  raising the tributary levees keeps in the river the water that had been stored on the protected land, and the maximum
  discharge of the main river below the confluence increases.
- **Overflow of an overflow levee**: the discharge over an overflow levee depends on the shape of the crest, on the
  sideways overflow along the river (side overflow), and on submergence by the water level in the basin. The coefficient
  of side weirs changes with the Froude number of the river flow (Subramanya & Awasthy 1972), and at real retention
  basins the size of the overflow levee is sometimes set by hydraulic model tests.

## Mechanisms needed

| Real phenomenon | Representation in ENCflow | Settings |
|---|---|---|
| River flood | Shallow water flow (the river is resolved on the grid; 100 m wide, slope 1/1000, roughness 0.03). Flood discharge at the upstream end, water level of the normal depth at the downstream end | `&list_bound_inflow`, `&list_bound_stage` |
| Levees and natural levees between the river and the storage area | Virtual levee walls on the south bank of the channel cells (`fn_rw`). The crest is a distribution of absolute elevation, changed for each way of letting water in | `fn_bank`, `f_bank_datum = 2` |
| Overflow over an overflow levee or a natural levee | The part above the crest overflows into the storage area by the Honma weir formula (free and submerged). Coefficient `bank_cw` (default Honma's 0.35) | `fn_bank`, `bank_cw` |
| Backflow through the gap of an open levee | No wall along the gap (the flow between the channel cells and the cells of the storage area is solved by the shallow water equations) | `fn_bank` (−999 at the gap) |
| Spreading of water in the storage area | Shallow water flow (the ground of the storage area is bed + 1.5 m with the same slope as the river; roughness 0.05) | `fn_z`, `fn_rn` |
| Drain gate | Two culverts (4 m wide, 2.5 m high) from the downstream end of the storage area to the river. A flap stops backflow from the river | `&list_struct_culvert`, `culv_flap = 1` |
| Surrounding levees and hillsides | Outside the domain mask (walls) | `fn_mask` |

## Geometry and settings

![Layout and the ways of letting water in](figs/setup.png)

The settings drawn only from the inputs written by make_inputs.py (not results). (a) Plan. South of the river (100 m
wide, flowing from west to east) lies the storage area (x = 2.0–4.0 km, 0.5 km wide). The overflow levee is at
x = 2.2–2.8 km, the gap of the open levee is the downstream 150 m, and the drain gate is at the downstream end. The weak
section is at x = 6 km, where the discharges are compared. (b) Crest between the river and the storage area (height
above the bed). Dashed lines are the normal depths at the peak of the design flood and at the capacity of the weak
section (1,200 m³/s).

| Item | Value | Source / basis |
|---|---|---|
| Grid | Δx = 50 m, 240 columns × 12 rows (river 2 rows = 100 m wide, storage area 10 rows = 500 m). Outside the domain mask around them | Assumed |
| River | Bed slope 1/1000 (bed 20 m at the east end), roughness 0.03. Normal depth 4.30 m for 1,200 m³/s and 4.92 m for 1,500 m³/s | Assumed |
| Storage area | x = 2.0–4.0 km, 0.5 km wide (1.0 km²). Ground at bed + 1.5 m (falling east with the same slope as the river), roughness 0.05 | Assumed |
| Levee | Crest = bed + 7 m (never overtopped). Only the south bank facing the storage area changes with the way of letting water in | Assumed |
| Ways of letting water in | Natural storage: bed + 3 m along the 2 km of the storage area (bankfull about 660 m³/s) / open levee: a gap along the downstream 150 m / overflow levee: the crest along x = 2.2–2.8 km (600 m) at bed (x = 2.5 km) + 3.8, 4.0 and 4.3 m (horizontal) | Assumed |
| Drain gate | Two culverts (4 m wide, 2.5 m high, 40 m long, with flaps) from two cells at the downstream end of the storage area to the river | Assumed |
| Floods | Base flow 200 m³/s. From 2 hours, Q = 200 + (Qp − 200)(τ/tp)³ exp(3(1 − τ/tp)). Design flood Qp = 1,500 m³/s, tp = 6 h; long flood tp = 12 h; double peak = the design flood twice, 15 hours apart; exceeding flood 1,950 m³/s; small flood 900 m³/s | Assumed |
| Downstream end | x = 12 km. Water level of the normal depth for the inflow delayed by 40 minutes (6 km from the weak section; the backwater from the difference to the discharge lowered by the basin is about 1 cm at the weak section) | Assumed |
| Weak section | x = 6 km. Capacity 1,200 m³/s (the danger is judged by the time during which a larger discharge flows; overtopping itself is not computed) | Assumed |
| Time step | 2 s. 60 hours are computed | Stability of the shallow water flow |

There are 32 cases. They are named `<flood>_<way>` (30 cases), plus `design_mid_cw` and `exceed_mid_cw`, in which the
coefficient of the overflow levee (mid) is 0.28 (0.8 times Honma's). For a grid check, there are two runs of the design
flood without the basin and with the overflow levee mid on Δx = 25 m (4 river rows, time step 1 s; `fine_design_none`
and `fine_design_mid`).

| File | Contents |
|---|---|
| `make_inputs.py` | Writes the ground elevation, roughness, domain mask, channel mask, crest for each way, and the discharge and level series (`data/`), and the settings of the 32 cases (`runs/param_<case>.txt`) (called by make). With the argument `fine`, the inputs of the grid check (`data_fine/`) and the settings of its two runs |
| `run_cases.sh` | Runs the 32 cases (called by make run) |
| `plot_results.py` | Figures and tables (with the argument `en`, the English versions into `en/figs/`) |

## How to run

```bash
cd examples/retention_basin
make                # links to the executables in bin/, inputs and settings
make run            # the 32 runs (4 at a time, one thread each; 3–4 minutes per run on one thread; finished cases are skipped)
make fine           # the two runs of the grid check (Δx = 25 m; about 30 minutes per run on one thread)
make figs           # figures and tables
```

## Results

### Flood hydrographs and storage in the storage area

![Discharge at the weak section](figs/hydro.png)

Discharge at the weak section (x = 6 km). The dotted line is the capacity of 1,200 m³/s. In the overflow-levee cases
(green, yellow, pink), the rise of the discharge stops and levels off when the overflow starts, and rises again when the
storage area is full. In the exceeding flood, the storage area fills up at about 9 hours with every crest, and the
discharge jumps up. Natural storage (blue) levels off at the bankfull discharge (about 660 m³/s) where water goes over the
natural levee, but the storage area soon fills and has almost no effect around the peak.

![Storage in the storage area](figs/storage.png)

Storage volume in the storage area (from the depth distribution every 30 minutes). Natural storage and the open levee
start filling earlier than the overflow levees in every flood. After the flood, with natural storage the water below
the natural levee (bed + 3 m) drains slowly through the drain gate, and with the open levee it drains quickly through
the gap.

### Peak reduction, and the change of the way that works best

![Peak reduction](figs/peaks.png)

Table 1 Peak discharge at the weak section, m³/s (difference from the run without the basin in parentheses)

| Flood | No basin | Natural storage | Open levee | Overflow levee, low (3.8 m) | Overflow levee, mid (4.0 m) | Overflow levee, high (4.3 m) |
|---|---:|---:|---:|---:|---:|---:|
| Small flood | 898 | 847 (−51) | 868 (−31) | 896 (−2) | 898 (+0) | 898 (+0) |
| Design flood | 1497 | 1459 (−38) | 1449 (−48) | 1290 (−207) | 1264 (−233) | 1342 (−155) |
| Long flood | 1499 | 1491 (−8) | 1488 (−11) | 1464 (−35) | 1430 (−69) | 1356 (−143) |
| Double peak | 1528 | 1495 (−34) | 1483 (−46) | 1438 (−91) | 1390 (−139) | 1356 (−173) |
| Exceeding flood | 1946 | 1904 (−42) | 1890 (−56) | 1840 (−106) | 1815 (−132) | 1749 (−198) |

- Which crest height is good changes with the size and shape of the flood. The crest that suits the design flood (mid)
  fills in the first half of floods with more volume (the long and exceeding floods), and a higher crest can use the
  remaining capacity for the peak.
- The values for the double peak are the peak of the second flood (1,528 m³/s). The reduction of the first peak is the
  same as for the design flood (−207, −233 and −155 with the low, mid and high crests), but before the second flood
  (18 hours) water remains in the storage area (1.6, 1.5 and 1.0 million m³), and the second peak falls by −91, −139 and
  −173.

Table 2 Time at which the discharge at the weak section exceeds the capacity of 1,200 m³/s, h (total time above it, h,
in parentheses)

| Flood | No basin | Natural storage | Open levee | Overflow levee, low (3.8 m) | Overflow levee, mid (4.0 m) | Overflow levee, high (4.3 m) |
|---|---:|---:|---:|---:|---:|---:|
| Small flood | never | never | never | never | never | never |
| Design flood | 6.2 (5.0) | 7.1 (4.7) | 7.0 (4.7) | 8.1 (3.6) | 6.8 (4.1) | 6.3 (4.7) |
| Long flood | 10.0 (10.1) | 10.9 (9.8) | 10.8 (9.8) | 12.4 (8.3) | 11.2 (9.5) | 10.2 (10.5) |
| Double peak | 6.2 (10.3) | 7.1 (9.8) | 7.0 (9.8) | 8.1 (8.5) | 6.8 (9.2) | 6.3 (10.2) |
| Exceeding flood | 5.4 (7.4) | 6.2 (7.2) | 6.0 (7.3) | 6.0 (7.4) | 5.7 (7.7) | 5.4 (7.8) |

- The low crest, even where it is not the crest that lowers the peak most, delays the danger most (1.9 hours for the
  design flood, 2.3 hours for the long flood), because it takes water from the first half of the flood. Only in the
  exceeding flood is the delay of natural storage (0.8 hours) longer than that of the low crest (0.6 hours).
- In the exceeding flood, the time above the capacity hardly shortens even with the basin, and with the high crest it
  becomes 0.4 hours longer. After the peak, the water stored in the storage area returns to the river over the overflow
  levee (which overflows in the reverse direction when the river level falls) and through the drain gate, and the
  discharge after the peak becomes higher than without the basin (10–20 hours in the figure).

Table 3 Maximum storage in the storage area, million m³ (storage at the time of the peak at the weak section in
parentheses), and the time with water in the storage area, h

| Flood | Natural storage | Open levee | Overflow levee, low (3.8 m) | Overflow levee, mid (4.0 m) | Overflow levee, high (4.3 m) |
|---|---:|---:|---:|---:|---:|
| Small flood | 1.44 (1.43), 31 h | 1.15 (1.14), 22 h | 0.01 (0.01), 13 h | 0.00 (0.00), 0 h | 0.00 (0.00), 0 h |
| Design flood | 2.97 (2.97), 35 h | 2.42 (2.42), 25 h | 3.40 (3.39), 42 h | 3.00 (2.33), 42 h | 1.87 (0.90), 37 h |
| Long flood | 3.04 (3.04), 44 h | 2.51 (2.51), 45 h | 3.78 (3.78), 50 h | 3.71 (3.71), 49 h | 3.09 (2.58), 47 h |
| Double peak | 3.04 (3.04), 50 h | 2.49 (2.49), 40 h | 3.72 (3.72), 55 h | 3.61 (3.61), 54 h | 2.73 (1.88), 54 h |
| Exceeding flood | 3.86 (3.86), 36 h | 3.25 (3.24), 26 h | 4.51 (4.50), 44 h | 4.46 (4.46), 44 h | 4.34 (4.33), 44 h |

- "Time with water" is the number of 30-minute outputs in which the storage exceeds 10,000 m³. Even in the small flood,
  the storage areas of natural storage and the open levee stay under water for about a day (for farmland, frequent
  inundation).
- The overflow-levee cases that have already reached their maximum storage at the time of the peak at the weak section
  (value in parentheses nearly equal to the maximum) used up the storage area before the peak (the low crest in every
  flood from the design flood up, the mid crest in the long flood, the double peak and the exceeding flood, and the high
  crest in the exceeding flood).

### Difference from a simple storage calculation

Table 4 Simple storage calculation and 2D runs for the overflow levees: peak discharge at the weak section, m³/s /
maximum storage in the storage area, million m³

| Flood | Low, storage calc. | Low, 2D | Mid, storage calc. | Mid, 2D | High, storage calc. | High, 2D |
|---|---:|---:|---:|---:|---:|---:|
| Small flood | 898 / 0.00 | 896 / 0.01 | 898 / 0.00 | 898 / 0.00 | 898 / 0.00 | 898 / 0.00 |
| Design flood | 1497 / 3.94 | 1290 / 3.40 | 1497 / 3.94 | 1264 / 3.00 | 1457 / 3.84 | 1342 / 1.87 |
| Long flood | 1499 / 3.94 | 1464 / 3.78 | 1499 / 3.94 | 1430 / 3.71 | 1499 / 3.94 | 1356 / 3.09 |
| Double peak | 1528 / 4.00 | 1438 / 3.72 | 1528 / 4.00 | 1390 / 3.61 | 1528 / 4.00 | 1356 / 2.73 |
| Exceeding flood | 1946 / 4.78 | 1840 / 4.51 | 1946 / 4.78 | 1815 / 4.46 | 1946 / 4.78 | 1749 / 4.34 |

The simple storage calculation uses the river level in front of the overflow levee in the run without the basin (probe
1), follows the level of the storage area (stage–volume from the ground elevation, horizontal water surface) every
minute with the overflow of the Honma formula over the 600 m overflow levee, and subtracts the overflow from the
discharge at the weak section (of the run without the basin) (`practical` in plot_results.py).

- For the low and mid crests, the simple calculation predicts that in every flood the storage area fills up before the
  peak and the peak is not lowered. In the 2D runs, the river level in front of the overflow levee falls when the
  overflow starts (maximum level for the design flood: 34.44 m without the basin, 33.94 m low, 33.92 m mid, 34.11 m
  high), the overflow depth decreases and the storage area fills slowly, so room remains around the peak.
- The maximum storage of the simple calculation is 0.2–2.0 million m³ larger than in the 2D runs (it fills the storage
  area too early). As long as the level in front of the overflow levee is taken from the run without the basin, the
  overflow is overestimated, an error in the direction of underestimating the effect of the basin (predicting that it
  does not work).

### Overflow coefficient and grid

Table 5 Sensitivity to the overflow coefficient (overflow levee mid): peak discharge at the weak section, m³/s /
maximum storage in the storage area, million m³

| Flood | Coefficient 0.35 (Honma) | Coefficient 0.28 |
|---|---:|---:|
| Design flood | 1264 / 3.00 | 1275 / 2.78 |
| Exceeding flood | 1815 / 4.46 | 1801 / 4.43 |

- Making the coefficient 20 % smaller changes the peak by only +11 and −14 m³/s. With less overflow, the level in front
  of the overflow levee falls less and the overflow depth increases, which makes up for the decrease of the overflow
  (the river level adjusts the overflow). A simple calculation that uses the level without the basin has no such
  adjustment, so the difference of the coefficient goes directly into the overflow.
- The Froude number of the river flow in front of the overflow levee is 0.42–0.45 at the peak without the basin, and the
  coefficient of the side-weir formula of Subramanya & Awasthy (1972) (in the Honma form) is about 0.35
  ([hydraulic laws](../../../docs/en/users_guide/hydraulics.md) §1).

Table 6 Grid check (design flood; make fine): peak discharge at the weak section, m³/s (maximum river level in front of
the overflow levee, m; maximum storage in the storage area, million m³)

| Grid | No basin | Overflow levee, mid | Peak reduction |
|---|---:|---:|---:|
| Δx = 50 m (main) | 1497 (34.44) | 1264 (33.92, 3.00) | 233 |
| Δx = 25 m | 1497 (34.43) | 1267 (33.91, 2.97) | 230 |

- Halving the grid changes the peak reduction from 233 to 230 m³/s and the maximum storage from 3.00 to 2.97 million m³,
  a difference of about 1 %. Representing the river with two rows (Δx = 50 m) is enough for this comparison.

## What this model cannot represent (differences from the real phenomena)

- **Formula of the overflow at an overflow levee**: the overflow is computed for each edge by the Honma formula for
  frontal overflow. The effect of the speed of the river flow on side overflow, the shape of the crest, and the local
  rise and fall of the water surface in front of the overflow levee can only be changed uniformly by the coefficient
  `bank_cw`.
- **Gate operation**: operation of an inlet gate of a retention basin based on forecasts (opening before the peak,
  draining in advance) cannot be represented. The opening rule of culverts (`culv_gate_rule`) is only a polyline of
  the water level at a reference cell.
- **Structure inside the storage area**: inner levees, small dikes, drainage channels and farm plots inside the
  storage area, and damage to crops by the inundation, are not represented.
- **Overtopping and breaching at the weak section**: the weak section is judged only by the discharge; overtopping,
  breaching and inundation of the protected land are not computed (example
  [levee_breach](../../levee_breach/en/README.md)).
- **Sediment**: deposition of sediment in the storage area and the loss of capacity by it are not computed.

## Related documents

- [docs/en/users_guide/channel.md](../../../docs/en/users_guide/channel.md) — virtual levee walls and the overflow coefficient `bank_cw`
- [docs/en/users_guide/hydraulics.md](../../../docs/en/users_guide/hydraulics.md) — the Honma formula and the side-weir coefficient (§1), culverts (§2)
- [docs/en/users_guide/structure.md](../../../docs/en/users_guide/structure.md) — culverts and flaps
- [docs/en/users_guide/usecases.md](../../../docs/en/users_guide/usecases.md) — use cases (retention basins, open and overflow levees)
- [examples/confluence_backwater](../../confluence_backwater/en/README.md) — an example where the protected land acted as a retention basin
- [examples/levee_breach](../../levee_breach/en/README.md) — breaching by overtopping and inundation of the protected land
- developer.md §162 (record of this example, in Japanese)

## References

- MLIT: River glossary, "kasumi levee" (in Japanese). https://www.mlit.go.jp/river/pamphlet_jirei/kasen/jiten/yougo/05_06.htm (the definition of the open levee checked)
- MLIT Hokuriku Regional Development Bureau, Toyama River and National Highway Office: Effects of open levees (in Japanese). https://www.hrr.mlit.go.jp/toyama/common/old/k004siryo/kasumikouka.pdf (the description of temporary storage through the gap and of returning flood water to the channel checked)
- MLIT Kanto Regional Development Bureau, Keihin River Office: press release (Tsurumi River multipurpose retention basin; in Japanese). https://www.ktr.mlit.go.jp/kisha/kisha_01696.pdf (that inflow began at about 8:50 on 12 October in Typhoon No. 19 of 2019 checked; the total storage of about 3.9 million m³ is from the office's 2023 release)
- MLIT: Outline of the act amending the Specified Urban River Inundation Countermeasures Act and others (the river-basin flood management laws, Act No. 31 of 2021; in Japanese) (the creation of storage function conservation areas checked)
- Subramanya, K. and Awasthy, S. C. (1972): Spatially varied flow over side-weirs. *Journal of the Hydraulics Division*, ASCE, 98(HY1), 1–10. doi:10.1061/JYCEAJ.0003188 (bibliographic data and the presentation of the formula in secondary sources checked)
