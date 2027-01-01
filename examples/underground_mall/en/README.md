# underground_mall — a street flood spreading down stairs and ramps into an underground mall, a subway station and a parking garage

> English mirror of examples/underground_mall/README.md. The Japanese file is the master copy.

[日本語](../README.md)

An example that computes, at the same time, water that overflows from a river and flows along the
streets, drops down the stairs of the mall entrances into an underground mall, down the stairs inside
the station to the ticket-gate floor and the platform of a subway, and down a ramp into an underground
parking garage. The ground and five underground floors are placed side by side on one grid. The example
looks at the following.

- With a flood a few tens of centimetres deep on the streets, how much water enters each underground
  floor, and in which order (the water drops to the lowest floor)
- When the guide values for difficult evacuation by the stairs (a depth of 0.3 m on the ground, a
  discharge of 0.11 m³/s per metre of stair width) are reached
- When the cars on the lower level of the parking garage are flooded and start to float
- The effect of flood barriers at the entrances on the ground, and what happens if only one is missing
- How the results change with the stair-inflow formula (the weir coefficient) and the grid spacing
- What happens when the inflow is larger and underground floors fill up to their ceilings (how the inflow into a
  full floor is stopped, and the limits of that)

The shapes and heights of the blocks, the mall, the station and the garage (including the steps at the entrances
and the hump at the ramp entrance) are schematic values and do not reproduce any particular place.

**Contents**

- [What happens in underground flooding](#what-happens-in-underground-flooding)
- [Mechanisms needed and how this example represents them](#mechanisms-needed-and-how-this-example-represents-them)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomenon)](#what-this-model-cannot-represent-differences-from-the-real-phenomenon)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)

![Floors stacked over the same place](figs/stack.png)

Water depth of the base case at 30 and 90 minutes. From the top: the ground, parking level P1, the mall,
parking level P2, the ticket-gate floor and the platform. The spacing of the floors is not proportional
to the real heights (they would hide one another). At 30 minutes the streets on the ground are flooded, and
about 0.2 m of water covers the whole floor of the mall and of the ticket-gate floor. At 90 minutes the water on the ground
has receded, and the water underground is collected on the lowest floor (the platform and the tracks) and
on the lower parking level P2.

## What happens in underground flooding

- **Flooding on the ground flows into the underground**: in Fukuoka in June 1999 and July 2003, the Mikasa
  River overflowed, and water flowed into building basements, the station premises and the underground
  mall around the low-lying JR Hakata Station. In 1999 a restaurant worker on the first basement floor of a
  building could not escape in time and died. In July of the same year, in Nishi-Ochiai, Shinjuku, Tokyo,
  a person who went down to check the basement of a building died (Japan Building Disaster Prevention
  Association 2004).
- **The inflow is set at the entrance**: the volume of water flowing down stairs into the underground is
  nearly set by the overflow depth at the entrance (the top of the stairs), and has been represented by weir
  formulas (the step-drop formula, the Honma formula) (Takahashi et al. 1990; Toda et al. 2004). A full-scale
  stair experiment also confirmed that the step-drop formula represents the inflow (Ishigaki et al. 2005).
- **Water drops to the lowest floor**: water that has entered the underground goes down the stairs inside
  the station and collects from the lowest floor (the platform and the tracks) upwards (Toda et al. 2004).
- **Evacuation becomes difficult first on the stairs**: in the full-scale stair experiment, climbing the
  stairs became difficult when the depth on the ground exceeded 0.3 m for men and 0.2 m for women (Ishigaki
  et al. 2005). The national notice says that safe evacuation is checked by whether evacuation can be
  completed before the depth near the exits and on the evacuation routes reaches 30 cm and the discharge per
  metre of stair width reaches 0.11 m³/s (MLIT Notice No. 871, 2015).
- **Cars in an underground parking garage**: in tests with real cars, both a passenger car and an SUV drove
  through a road 30 cm deep, but at 60 cm the engine of the sedan stopped (JAF 2010a). The rear wheels of a
  sedan started to float at 60 cm, and the doors of the floating car could not be opened from inside (JAF
  2014). Even when no water entered the car, a depth of 70–80 cm outside was the limit for escaping from the
  driver's seat (Baba et al. 2010; the door sill of the sedan in that experiment was 32 cm above the ground).

## Mechanisms needed and how this example represents them

| Mechanism | Representation |
|---|---|
| Flooding on the ground (flow on the streets) | Shallow-water flow (buildings outside the region mask). River water given as a discharge at the north end of two streets (segment inflow) |
| Flow on each underground floor | Each floor is solved directly as shallow-water cells. The six floors are placed at separate locations of one grid, with cells outside the region mask between them (floors side by side; "Joining several floors" in [internal hydraulic structures](../../../docs/en/users_guide/structure.md#joining-several-floors-underground-malls-and-parking-garages)) |
| Inflow down the stairs | Culverts (Honma weir formula on the depth above the crest of the entrance). When the water level of the lower floor exceeds the crest, submerged overflow and reverse flow |
| Ramps of the parking garage | The ramp is placed as cells inside the block of the lower floor; only the hump at the entrance is joined by a culvert |
| A lower floor filled up to its ceiling | Gate rule of the stair and ramp culverts (opening 1 → 0 as the level of the lower floor rises from 0.1 m below its ceiling to the ceiling; for the ramps, the level at a cell on the flat floor of the lower floor). No more water enters a full floor, and the water collects on the floor above |
| Inflow at each entrance | Flow ledger of the structures `result_<case>/structures/culvert000n.csv` |

![Model setup](figs/setup.png)

(a) is the single grid that is computed. Each floor is built on the same plan (200 m east–west × 140 m
north–south), and only the part in use is cut out and placed. (b) shows the floor and ceiling heights of
each floor, and (c)–(h) the plan of each floor with the entrances (▼) and exits (○) of the stairs and
ramps and the parking stalls (■).

## Geometry and settings

**Grid and time**: Δx = 2 m, 232 × 70 cells (6,728 active cells). dt = 0.1 s, 2 hours. Fields every
minute, flow ledger every 30 seconds. Roughness coefficient 0.015 (pavement and floors).

**Floors**

| Floor | Floor level (m) | Ceiling (m) | Shape |
|---|---|---|---|
| Ground G | +0.15 to −0.13 (1/500 down from north to south) | — | An east–west avenue (30 m wide) and two north–south streets (20 m wide). Buildings outside the region mask |
| Mall B1 | −6.0 | −3.0 | A passage under the avenue (14 m wide) with shops on both sides (8 m deep, partition walls every 16 m), passages under the north–south streets (12 m wide) and a central plaza |
| Ticket-gate floor (concourse) B2 | −11.0 | −7.5 | 60 m × 30 m |
| Platform B3 | −16.0 (tracks −17.0 to −17.5) | −12.0 | An island platform 100 m long and 10 m wide with tracks on both sides. The tracks continue into tunnels that go down 1/100 to the east and west outside the station |
| Parking P1 | −3.6 | −1.0 | 52 m × 42 m (28 stalls). A ramp (6 m wide, 24 m long) down from the east street |
| Parking P2 | −7.2 | −4.6 | 52 m × 42 m (40 stalls). A ramp (6 m wide, 24 m long) down from P1 |

**Entrances of the stairs and ramps** (13 culverts; `&list_struct_culvert` of `param.txt`)

| Name | Floors joined | Width (m) | Crest of the entrance |
|---|---|---|---|
| E1–E6 | ground → mall (mall entrances) | 3, 3, 2, 2, 2, 2 | ground + 0.15 m |
| E7 | ground → ticket-gate floor (subway entrance) | 3 | ground + 0.30 m |
| S1, S2 | mall plaza → ticket-gate floor | 4 | mall floor (no step) |
| S3, S4 | ticket-gate floor → platform | 3 | ticket-gate floor (no step) |
| R1 | ground → top of the P1 ramp | 6 | ground + 0.15 m (hump) |
| R2 | P1 → top of the P2 ramp | 6 | P1 floor (no step) |

The height of the openings is 2.5 m for stairs and 2.2 m for ramps; the water never reaches it, so the
inflow is always set by the free-surface weir formula.

The entrances of the stairs and ramps have a gate rule that closes when the floor below has filled up to its
ceiling (`culv_gate_rule` turns the opening from 1 to 0 as the reference level rises from 0.1 m below the ceiling
to the ceiling). The 0.1 m makes the gate open and close smoothly; it is our own choice. For the stairs, the
reference level is the level at the outlet's representative cell, on the lower floor (`culv_gate_ref = 1`). For
the ramps, the representative cell of the outlet is at the top of the ramp, higher than the ceiling of the floor
below, so the reference is the level at a cell on the flat floor of the lower floor (`culv_gate_ref = 2` and
`culv_gate_cell`; for R1 a cell of P1 and for R2 a cell of P2, about 15 m from the foot of the ramp).

**Inflow from the river**: each of the two streets at the north end (20 m wide) receives a discharge that
rises to 12 m³/s in 15 minutes, stays for 30 minutes and returns to 0 in 30 minutes (75,600 m³ in total for
the two). The south end is a free outflow.

**Cases** (`gen_data.py` writes the settings from `param.txt`)

| Case | Difference |
|---|---|
| base | base (no measures) |
| barrier | flood barriers 0.6 m high at all entrances on the ground (E1–E7, R1) (crest of the entrance = ground + 0.6 m) |
| gap | as barrier, but E3 has no barrier |
| cwhigh | weir coefficient `culv_cw` = 0.385 for the stairs (E1–E7, S1–S4) (step-drop formula μ = 0.544) |
| cwlow | likewise 0.29 (the value fitted to the NILIM formula at overflow depths of 0.2–0.3 m) |
| big | inflow from the river tripled (36 m³/s; an example in which underground floors reach their ceilings) |
| bigopen | as big, but without the gate rule of the stairs and ramps (for comparison with a run that does not represent ceilings) |
| 1m | Δx = 1 m (dt = 0.05 s; to check the dependence on the grid) |

## How to run

```bash
cd examples/underground_mall
make              # links to the executables, inputs (data_2m/, data_1m/) and the settings of each case
make run          # the seven cases with Δx = 2 m (about 6 minutes for the base case with 4 threads)
make fine         # the base case with Δx = 1 m (about 45 minutes with 4 threads)
python3 plot_results.py      # figures in figs/ and the numbers of the tables below (argument en for the English figures in en/figs/)
```

## Results

### Order in which water enters the underground (base case)

![Maximum depth on each floor](figs/maps.png)

Maximum water depth on each floor in the base case. The streets on the ground reach 0.3–0.4 m, the mall and the
ticket-gate floor around 0.3 m, and the water collects on the lowest floor, the platform and the tracks (up to
2.25 m), and on the lower parking level P2 (up to 0.71 m).

![Depth in front of the entrances, discharge down the stairs, and volume on each floor](figs/inflow.png)

(a) is the depth on the street in front of the entrances (the representative cell of each entrance), (b) the
discharge per metre of width down the stairs and ramps (flow ledger), and (c) the volume held on each floor (the
cumulative volumes of the ledger, in minus out).

- The river water reaches the entrances on the ground in 1.5–5 minutes. The depth in front of the entrances reaches
  0.29–0.40 m in about 15 minutes and stays nearly constant until 45 minutes, when the inflow from the river starts
  to decrease. The ground falls 1/500 from north to south, so the depth in front of the entrances on the south side
  of the avenue (E3, E4, E7) is about 5 cm greater than on the north side (E1, E2), and the difference in the depth
  above the crest of the entrances becomes a difference in discharge (per metre of width, 0.19 m³/s at E3 and
  0.11 m³/s at E6).
- The water that entered the underground from the ground is 7,081 m³, 9 % of the 75,600 m³ that came from the river
  (the rest leaves at the south end). The water that enters the mall drops down the station stairs S1 and S2 to the
  ticket-gate floor, and further down S3 and S4 to the platform. The volume on the mall peaks at 1,988 m³ at
  49 minutes and decreases to 309 m³ after 2 hours, when 74 % of the underground water (5,250 m³) is on the lowest
  floor, the platform B3.
- The floor of the mall is flat, so the water dropping down the stairs spreads quickly over the whole floor, and the
  passages and the shops share nearly one water level (0.21 m at 30 minutes). The maximum depth in the mall is
  0.28 m.
- The 1,407 m³ that entered down the parking ramp R1 flows over the floor of the upper level P1, drops down the ramp
  R2 between the levels, and almost all of it collects on the lower level P2 (20 m³ remain on P1).

### Evacuation criteria and cars (base case)

![Time during which the evacuation criteria are exceeded, and depth at the parking stalls](figs/evac.png)

(a) shows when the evacuation criteria (a depth of 0.3 m, a discharge of 0.11 m³/s per metre of stair width) are
exceeded. The top eight rows are the street in front of the entrances, the bottom three the depth at the foot of the
stairs on the underground floors (any of the exit cells). (b) is the mean depth at the parking stalls (28 cars on P1,
40 on P2).

- The depth in front of the entrances exceeds 0.3 m at seven places other than R1 at 11–15.5 minutes (7.5–11.5 minutes
  after the water arrives) and stays above it until 49–60 minutes. The discharge down the stairs exceeds
  0.11 m³/s per metre at E1–E5 from 12.5–18 minutes until 48–57.5 minutes (not at E6, nor at E7 with its higher step).
- The criteria are reached later on the underground floors: the depth at the foot of the stairs exceeds 0.3 m on the
  ticket-gate floor B2 from 39 to 63 minutes, and on the platform B3 from 67 minutes to the end of the run. It does
  not on the mall B1. The top of the stairs leading up to the ground exceeds the criteria about 25 minutes before the
  underground floors become deep.
- The mean depth at the stalls on the lower parking level P2 exceeds 0.3 m (near the door sill of a car) at 41 minutes
  and 0.6 m (a sedan starts to float) at 64 minutes, and is 0.71 m after 2 hours. On the upper level P1 it peaks at
  0.15 m. The water entering down the ramp collects on the lower level, so the cars on the lower level are flooded
  first and deeper. After the inflow from the river has ended (75 minutes), the water on P2 does not recede unless it
  is drained.

### Effect of flood barriers (barrier, gap)

![Differences by flood barriers, stair formula and grid](figs/cases.png)

(a) is the volume underground after 2 hours with its breakdown by floor, and (b) the volume underground over time.

- With flood barriers 0.6 m high at all entrances on the ground (barrier), the maximum depth on the ground is 0.45 m
  (0.38–0.45 m in front of the entrances), the barriers are not overtopped, and no water enters the underground.
- If only E3 has no barrier (gap), 1,285 m³ enters the underground. That is 18 % of the underground water of the base
  case, but the inflow through E3 is 18 % larger than in the base case (1,089 m³): with the other entrances closed,
  the street water no longer drains into the underground there, and the depth in front of E3 rises from 0.40 m to
  0.43 m. The water that enters goes from the mall down the station stairs, and 79 % of it (1,014 m³) collects on the
  platform and the tracks (up to 0.78 m deep on the tracks). With one barrier missing, the flooding of the lowest floor
  is not prevented.

### Differences by the stair formula and the grid (cwhigh, cwlow, 1m)

Panel (b) of the figure is the volume underground over time.

- With the weir coefficient of the stairs fitted to the step-drop formula (0.385, 10 % larger than the Honma
  formula), the volume underground after 2 hours is 7,474 m³, 6 % more than in the base case; with 0.29, close to
  the NILIM formula (17 % smaller), it is 6,363 m³, 10 % less. The change is smaller than the change of the
  coefficient: with a larger coefficient more water drains into the underground and the depth in front of the
  entrances falls, and with a smaller one it rises (in front of E3, 0.393 m and 0.403 m against 0.396 m in the base
  case).
- The water on the lowest floor, the platform B3, is 5,698 m³ (+9 %) and 4,414 m³ (−16 %), and the depth at the foot
  of the stairs exceeds 0.3 m at 62 and 82 minutes (67 minutes in the base case), a spread of 20 minutes.
- Of the evacuation criteria, the time when the depth in front of the entrances exceeds 0.3 m is almost the same in
  the three cases, but the number of entrances where the discharge down the stairs exceeds 0.11 m³/s per metre
  changes: 5 (base), 6 (cwhigh) and 3 (cwlow). The discharge criterion depends on the choice of the inflow formula.
- With a 1 m grid (1m), the volume underground after 2 hours is 6,931 m³, 2 % less than with the 2 m grid. The depth
  at the representative cell of the entrances (the first cell of the intake cell set) becomes 3–6 mm smaller, and the
  discharge per metre of width 2–3 % smaller (with smaller cells the representative cell lies closer to the edge of the
  entrance and feels the water surface falling towards the entrance). The times when the evacuation criteria are
  exceeded differ by 0.5 minutes or less. In this example, the difference due to the grid is smaller than that due to
  the stair formula.

### When a ceiling is reached (big, bigopen)

![Highest water level on each floor and its ceiling](figs/floors.png)

Highest water level on each floor (solid: base case; dashed: case big with three times the river inflow; dotted: case
bigopen, big without the gate rule of the stairs and ramps). The grey band is above the ceiling.

- In the base case no floor reaches its ceiling (the closest is the parking level P2, 1.89 m below its ceiling).
- With three times the inflow (big), the maximum depth on the ground becomes 0.78 m and 27,751 m³ enters the
  underground. The platform B3 reaches its ceiling at 64 minutes, the station stairs S3 and S4 close, and no more water
  enters it (the water on the platform is 16,043 m³, about the same as its capacity up to the ceiling, 16,036 m³). The
  water after that collects on the concourse B2, which fills up to a depth of 3.3 m (0.2 m below its ceiling).
- Without the gate rule (bigopen), the inflow down the stairs continues after the platform has reached its ceiling; the
  water level on the platform rises to 1.5 m above its ceiling (0.5 m above the floor of the concourse), and only 912 m³
  collects on the concourse. The total volume entering the underground is the same, and the roughly 5,000 m³ piled up
  above the ceiling is water that in reality would collect on the concourse. Without the gate rule, the flooding of the
  floors above is greatly underestimated.
- On the lower parking level P2 the level reaches 0.1 m below the ceiling at 71 minutes, the ramp R2 starts to close
  (with a cell on the floor of P2 as the reference), and the level stops at the ceiling (0.4 cm below it on average
  after 2 hours; in bigopen, without the gate rule, it rises to 5 cm above the ceiling). The 104 m³ that does not
  enter P2 collects on the upper level P1, whose level rises by 5 cm. The mean depth at the stalls exceeds 0.6 m at
  27 minutes, and the cars are submerged up to the ceiling.

### Notes for reading the results

- **A few centimetres in front of an entrance change its discharge**: the inflow through each entrance is set by
  0.1–0.25 m of depth above the crest of the entrance. A difference of a few centimetres in front of the entrances,
  caused by the 1/500 slope of the ground, made the discharge per metre of width differ by a factor of 1.8 between E3
  and E6. In a real town, the inflow through each entrance cannot be trusted unless the ground and the step heights in
  front of the entrances are measured and given.
- **The depth on the platform depends on the length of the tunnels**: the tracks are included only up to tunnels of
  48 m on each side of the station. After 2 hours in the base case, 44 % of the water on the platform B3 (2,329 m³) is
  in these tunnels. In reality the water also flows along the tunnels to the neighbouring stations, so the depth on
  the platform changes with the length of tunnel included.
- **The water surface in the mall is flat**: shop doors, fire shutters and the openings in the partitions are not
  represented, so the water that enters the mall spreads quickly over the whole floor with a flat surface. Places
  that become deeper in front of doors, and closed shops that water does not enter, are not represented.

## What this model cannot represent (differences from the real phenomenon)

- **Ceilings and the flow after a floor is full**: the shallow-water flow does not know about ceilings, so the
  inflow into a full floor is stopped by the gate rule that closes at the ceiling. The pressurized flow inside a
  full floor (flow pushed through it to another exit, or pushed back up the stairs) and the air trapped in the
  high parts under the ceiling are not represented. The closing follows the level at a single cell, so while the
  water surface is not flat, other places slightly exceed the ceiling (up to 1 cm on the platform and P2 in case
  big). Pond models of underground malls represent the storage above the ceiling by a narrow slot (Inoue et al.
  2002).
- **Flow on and below the stairs**: the stairs are only the weir formula at the entrance; the depth and
  velocity on the stairs (the difficulty of evacuation) are not computed (estimate them in post-processing
  from the discharge per metre of width). Water that drops down the stairs is added to the exit cells
  without momentum.
- **Spread of the inflow formulas**: the stair-inflow formulas of the literature differ from the Honma
  formula by about −27 to +18 % ([explanation of the hydraulic laws for structures and
  boundaries](../../../docs/en/users_guide/hydraulics.md#2-culverts-sluices) §2).
- **Operation of doors, shutters and barriers**: shop doors, fire shutters and the time to install flood
  barriers (20–30 minutes by hand; MLIT 2002) are not represented. The barriers are assumed to be in place
  from the start of the computation.
- **Air, sewers and rain**: air trapped underground, drainage pumps and sumps underground, sewers and rain
  on the ground and underground are not included.
- **Movement of people and cars**: the movement of evacuating people and the movement and drifting of cars
  are not represented. The cars are only judged by the depth at the parking stalls.
- **Coordinates**: the underground floors are not at their geographic positions, so their coordinates do
  not match the geography (specify measurements on underground floors by cell indices).

## Starting points for sensitivity experiments

- Size and duration of the inflow from the river (`inflow_val` in `param.txt`).
- Height of the step and of the flood barriers at the entrances (`culv_zin`; `step` and `BARRIER` in
  `gen_data.py`).
- Weir coefficient (`culv_cw`) and width (`culv_width`) of the stairs.
- How far below the ceiling the gate rule starts to close (`culv_gate_rule` in `param.txt`; 0.1 m; change `GATE_BAND` in
  `gen_data.py` to match), and the reference cells of the ramps (`culv_gate_cell`; change `GATE_PT` in `gen_data.py`
  to match).
- Position and number of the stairs and ramps (`LINKS` in `gen_data.py`). Shape of each floor (`cell`).
- Drainage pumps underground: a `&list_struct_pump` from cells of the lowest floor to cells on the ground
  (or out of the domain).

## References

- Takahashi, T., Nakagawa, H. and Nomura, I. (1990): Simulation method on inundation in an underground
  space due to intrusion of overland flood flows (in Japanese: 洪水氾濫に伴う地下街浸水のシミュレーション).
  *Disaster Prevention Research Institute Annuals*, Kyoto University, 33(B-2), 427–442.
  http://hdl.handle.net/2433/72272
- Inoue, K., Toda, K., Kawaike, K., Kuriyama, K. and Oyagi, R. (2002): Analysis of the inundation process in
  underground spaces (in Japanese: 地下空間における浸水過程の解析について). *Disaster Prevention Research
  Institute Annuals*, Kyoto University, 45(B), 173–184. http://hdl.handle.net/2433/129080
- Toda, K., Oyagi, R., Inoue, K. and Mabata, S. (2004): Inundation process in underground space during urban
  floods (in Japanese: 都市水害時の地下空間の浸水過程について). *Disaster Prevention Research Institute
  Annuals*, Kyoto University, 47(B), 293–302. http://hdl.handle.net/2433/129236
- Ishigaki, T., Toda, K., Baba, Y., Inoue, K., Nakagawa, H., Yoshida, Y. and Tagawa, H. (2005): Hydraulic
  experiments on evacuation from underground spaces with full-scale models of stairs and doors (in Japanese:
  実物大階段およびドア模型を用いた地下空間からの避難に関する水理実験). *Disaster Prevention Research
  Institute Annuals*, Kyoto University, 48(B), 639–646. http://hdl.handle.net/2433/26543
- Baba, Y., Ishigaki, T. and Toda, K. (2010): Difficulty of evacuation from a submerged car (in Japanese:
  水没した自動車からの避難の難しさ). *Disaster Prevention Research Institute Annuals*, Kyoto University,
  53(B), 553–560. http://hdl.handle.net/2433/129372
- Committee on flood measures for underground spaces (2002): Guideline and commentary on flood measures for
  underground spaces (in Japanese: 地下空間における浸水対策ガイドライン 同解説). Ministry of Land,
  Infrastructure, Transport and Tourism.
  https://www.mlit.go.jp/river/basic_info/jigyo_keikaku/saigai/tisiki/chika/pdf/honpen.pdf
- Japan Building Disaster Prevention Association (2004): Guide to preparing evacuation plans for underground
  malls and similar spaces during flooding, draft (in Japanese: 地下街等浸水時避難計画策定の手引き(案)).
  https://www.mlit.go.jp/river/shishin_guideline/bousai/saigai/tisiki/sinsui_tebiki/
- MLIT Notice No. 871 (2015): Notice on the method of confirming the safe evacuation of users of
  underground malls and similar spaces during storm-water flooding (in Japanese: 雨水出水時における地下街等の
  利用者の安全な避難を確認する方法を定める告示). https://www.mlit.go.jp/river/suibou/pdf/howto_escape.pdf
- JAF (2010a): Driving test on a flooded road (JAF user test; in Japanese: 冠水路走行テスト).
  https://jaf.or.jp/common/safety-drive/car-learning/user-test/disaster/waterway-driving
- JAF (2010b): Submersion test (JAF user test; in Japanese: 水没テスト).
  https://jaf.or.jp/common/safety-drive/car-learning/user-test/disaster/submerge-test
- JAF (2014): Up to what depth can a door be opened? (JAF user test; in Japanese: 水深何 cm までドアは開くのか?).
  https://jaf.or.jp/common/safety-drive/car-learning/user-test/disaster/door
