# test/saltwedge — a salt wedge arrested by a river, compared with the theory of two-layer flow

> English mirror of test/saltwedge/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks that the surface salt layer of the fresh and salt water layers (`fn_salt`) dives under the fresh water of a
river at its mouth and comes to rest in balance with the river flow. In a river of uniform width and depth, the thickness of
the fresh water left at the mouth and the length and shape of the wedge are compared with the theory of two-layer flow. It
also checks the speed of salt water advancing in still water (lock exchange), and that a fast enough flow pushes the salt
water out of the river. The equations are in
[§4 of the explanation of the fresh and salt water models](../../../docs/en/users_guide/salt_models.md#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom).

With the sea mask at the mouth, the thickness of the fresh water at the mouth agrees with the theory within 1 % (−1.0 % in the
river at 45°), and the wedge comes out 1.5–1.7 cells longer than the theory (about 90 m with cells of 60 m: 3 % for a wedge
2.6 km long, but 21 % for one of 0.45 km). When the sea outside the mouth is computed too, the fresh water in the cell at the
mouth is 5.5 % thinner than the theory and the wedge 2.5 % longer. Salt water in still water advances at 80 % of the speed of
the theory without friction.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limits](#limits)
- [Running](#running)
- [Related documents](#related-documents)

## Setup

![Layout: section, cells around the mouth, lock exchange](figs/setup.svg)

**Figure 1** Layout. (a) Section. The water of the river, supplied at the upstream end, flows out to the sea, and below it the
salt water that entered from the sea remains in the shape of a wedge. (b) The cells around the mouth. The land on both sides
of the river is not computed. (c) Lock exchange. The southern half of a closed channel is filled with salt water and the
northern half with fresh water, and they are released at time 0.

| Item | Value |
|---|---|
| River | width 120 m (127 m for the river at 45°), depth 4 m, flat bed (elevation −4 m), bed roughness 0.025. Length 3.9 km in case q150, 1.5 km for discharges of 250 m³/s and more, 2.4 km otherwise |
| Sea | 2 rows of sea mask. Constant tide level of 0 m. Apparent depth of the sea cells `hsea0` = 4 m |
| Inflow | fresh water at a constant discharge into the cells at the upstream end (`&list_bound_inflow`, distributed evenly over the cells, `inflow_dist = 0`) |
| Salt water | default settings (`f_salt_current = 1`, `salt_ni` = 0.01, `salt_alpha` = 1). ε = 0.025. No subsurface salt water |
| Lock exchange | closed channel of 2 columns × 100 rows (Δx = 20 m), depth 4 m |

There are 12 river cases. The discharges are per 120 m of river width.

| Case | Discharge (m³/s) | Grid | What it checks |
|---|---:|---|---|
| q150, q200, q250 | 150, 200, 250 | cells of 60 m, river 2 cells wide | thickness of the fresh water, length and shape for different discharges |
| full | 200 | same | started from a river full of salt water, the wedge stops at the same place |
| wide | 200 | cells of 120 m, river 1 cell wide | a coarse grid |
| diag | 200 | cells of 60 m, river at 45° (3 diagonals) | a river oblique to the axes of the grid |
| offshore | 200 | 480 m of sea, 600 m wide, computed outside the mouth, with the sea mask beyond it | position of the sea mask |
| sway | 250 | same as q250 | a flow in which the water surface of the river keeps swaying sideways (the inflows of the left and right cells rise and fall by 0.3 % in opposite directions with a constant sum; the period is the natural period of the sway across the river, 38 s) |
| expel | 500 | same as q250, started from a river full of salt water | a fast flow that pushes the salt water out |
| old | 200 | same as q200 | the diffusive form (`f_salt_current = 0`, `salt_ni` = 0.025) |
| rt1, rt2 | 200 | same as q200 | saved after 5 hours (rt1), restarted and run to 12 hours (rt2) |

The settings of the river cases are in `param_river.txt` (case q200); `make_saltwedge.py` rewrites some of its lines for the
other cases. The settings of the lock exchange are in `param_lock.txt`.

## Theory

Fresh water flows at the discharge $`q`$ per unit width in a river of uniform width and depth $`H`$ with a flat bed, above
salt water at rest.

**Thickness of the fresh water left at the mouth.** Where the river opens to the sea, the two-layer flow passes through its
critical state (composite Froude number 1)[^armi86]. With the salt water at rest, this is the same as an internal Froude
number of 1 in the fresh layer, and the discharge sets the thickness $`h_{1c}`$ of the fresh water.

```math
h_{1c} = \left(\frac{q^2}{g'}\right)^{1/3},\qquad g' = \varepsilon g
```

When $`h_{1c}`$ exceeds the depth ($`F_0 = q / (H\sqrt{g'H}) > 1`$), the salt water cannot enter the river.

**Shape and length of the wedge.** The friction at the interface with the flowing fresh water and the slope of the water
surface push the salt water at rest downstream, and the slope of the interface balances them. With the thickness of the salt
water $`h_2`$ and the distance $`X`$ from the mouth, positive upstream,

```math
-\varepsilon\,\frac{dh_2}{dX} = \left(\frac{q}{H}\right)^2\left[\frac{n_i^2}{h_2^{4/3}} + \frac{n^2}{H^{4/3}}\right],
\qquad h_2(0) = H - h_{1c}
```

The first term on the right is the friction at the interface (roughness $`n_i`$) and the second the slope of the water surface
of the river (roughness of the bed, $`n`$). The distance at which $`h_2 = 0`$ is the length $`L`$ of the wedge. The equation
follows from the condition that the salt water stands still in the equations of the program, so this test checks that they are
solved correctly. Whether the length agrees with real river mouths is a separate question ([Limits](#limits)).

**Salt water advancing in still water.** When a gate between salt water and fresh water is removed, the salt water advances
along the bed and the fresh water along the surface, in opposite directions. In an ideal flow that loses no energy both fronts
move at $`0.5\sqrt{g'H}`$, and each layer is half the depth thick[^benjamin68]. Experiments give values a few percent
lower[^shin04].

| Symbol | Meaning | Unit |
|---|---|---|
| $`q`$ | discharge per metre of river width | m²/s |
| $`H`$ | depth (the computed value in the cell at the mouth is used) | m |
| $`h_1`$, $`h_2`$ | thickness of the fresh and salt water ($`h_1 + h_2 = H`$) | m |
| $`h_{1c}`$ | thickness of the fresh water left at the mouth | m |
| $`\varepsilon`$ | relative density difference (ρs − ρf)/ρf (0.025) | — |
| $`g'`$ | $`\varepsilon g`$ = 0.245 | m/s² |
| $`F_0`$ | internal Froude number of the full depth without salt water | — |
| $`n`$, $`n_i`$ | Manning roughness of the bed and of the interface (0.025, 0.01) | s/m^(1/3) |
| $`X`$, $`L`$ | distance from the mouth, positive upstream; length of the wedge | m |
| $`\Delta s`$ | distance to the centre of the next cell along the flow (√2 Δx in the river at 45°) | m |

## Criteria

`Check_saltwedge.py` averages the depth H and the thickness Hss of the salt water in the last output over each cross section of
the river. The computed length of the wedge is the distance from the mouth to where the salt water becomes thinner than
0.02 m.

| Criterion | Cases | Condition |
|---|---|---|
| (1) Fresh water left at the mouth | q150, q200, q250, full | within ±1 % of $`h_{1c}`$ |
| | wide, diag | within ±2 % of $`h_{1c}`$ |
| | offshore | −8 to 0 % of $`h_{1c}`$ |
| (2) Length of the wedge | q150, q200, q250, full, wide, diag | theory ±2 $`\Delta s`$ |
| | offshore | theory integrated from the computed thickness of the fresh water at the mouth, ±2 $`\Delta s`$ |
| (3) Shape of the wedge | q150, q200, q250 | where the salt water is 1 m thick or more, within 0.02 m of the theory moved half a cell upstream |
| (4) At rest | q150, q200, q250, full, wide, diag, offshore | change of the thickness of the salt water in the last hour of 1 mm or less |
| (5) Independent of the start | full | thickness of the salt water within 1 mm of q200 |
| (6) Robust against a swaying water surface | sway | the depths of the left and right cells differ by 3 mm or more, and the length of the wedge is within ±5 % of q250 |
| (7) Pushed out | expel | 1 m³ of salt water or less left in the river after 4 hours |
| (8) Diffusive form | old | no salt water enters the river |
| (9) Restart | rt2 | H and Hss at 12 hours identical byte by byte to q200, which ran without interruption |
| (10) Speed of the fronts | lock | salt water at the bed and fresh water at the surface at 0.36–0.44 √(g′H) |
| (11) Volume of the salt water | lock | constant in the ledger within a relative 2×10⁻⁷ |
| (12) Balance of the ledger | all | change of the volume of the salt water = inflow − outflow − loss (difference at most 10⁻⁶ of the largest term) |

In criterion (1), the range for offshore is wide on one side because the critical section of the flow moves a little offshore
when the sea outside the mouth is computed too, which makes the fresh water in the cell at the mouth thinner than
$`h_{1c}`$. In criterion (3) the theory is moved by half a cell because the thickness $`h_{1c}`$ appears at the centre of the
cell at the mouth and not at the edge of the mouth.

There is no comparison with a reference. `Run_MPI.sh N` applies the same criteria, runs all the cases with np = 1 as well, and
checks that the output files are identical byte by byte.

## Results

![Results: shape of the wedges, other grids and boundary, movement of the tip, lock exchange](figs/saltwedge.svg)

**Figure 2** (a) Shape of the arrested wedge for different discharges (after 12 hours; q150 after 24 hours). (b) The same
discharge with other grids, another direction of the river and another position of the sea mask. (c) Length of the wedge over
time. Started from a river of fresh water or from one full of salt water, it stops at the same place. (d) Lock exchange. The
triangles mark the fronts of the theory without friction.

**Arrested wedges.**

| Case | Fresh water at the mouth (m) | $`h_{1c}`$ (m) | Difference | Length of the wedge (m) | Theory (m) | Difference |
|---|---:|---:|---:|---:|---:|---:|
| q150 | 1.854 | 1.854 | −0.0 % | 2,668 | 2,580 | +1.5 Δs |
| q200 | 2.245 | 2.247 | −0.1 % | 1,140 | 1,047 | +1.5 Δs |
| q250 | 2.604 | 2.607 | −0.1 % | 549 | 454 | +1.6 Δs |
| full | 2.245 | 2.247 | −0.1 % | 1,140 | 1,047 | +1.5 Δs |
| wide (Δs = 120 m) | 2.246 | 2.247 | −0.0 % | 1,243 | 1,050 | +1.6 Δs |
| diag (Δs = 85 m) | 2.224 | 2.247 | −1.0 % | 1,194 | 1,047 | +1.7 Δs |
| offshore | 2.122 | 2.247 | −5.5 % | 1,168 | 1,168 (from the computed fresh water) | −0.0 Δs |

- **The wedges are about 1.5 cells too long** for two reasons. The thickness $`h_{1c}`$ appears at the centre of the cell at
  the mouth and not at the edge of the mouth, which moves the whole shape half a cell upstream. The remaining cell or so is the
  thin, steep tip spreading over the width of a cell. Compared with the theory moved by half a cell, the difference is
  0.003–0.008 m where the salt water is 1 m thick or more (criterion 3).
- **Position of the sea mask**: moving it 480 m offshore changes the length of the wedge only from 1,140 m to 1,168 m
  (+2.5 %). The limit of the flow at the mouth sets the thickness of the fresh water, so its thickness offshore does not have
  to be given.
- **Swaying water surface**: in sway the depths of the two cells across the river keep differing by up to 8 mm, but the wedge
  is 541 m long, only −1.4 % from q250, which does not sway. The difference grows with the sway ([limits](#limits)).
- **Start**: full, started from a river full of salt water, has the same shape as q200 within 0.06 mm after 12 hours.
- **Pushed out**: a flow of $`F_0`$ = 1.05 pushes all 780,000 m³ of salt water that filled the river out within 4 hours.
- **Diffusive form** (old): no salt water enters the river, because no flow along the bottom acts between the river and the
  sea mask.

**Lock exchange.** The speed of the fronts (mean from 10 to 30 minutes) is 0.397 m/s (0.401 √(g′H)) for the salt water at the
bed and 0.398 m/s (0.402 √(g′H)) for the fresh water at the surface, 80 % of the 0.495 m/s of the theory without friction. The
layers between the two fronts are half the depth (2 m) thick, as in the theory. Waves of ±0.4 m remain in the 3–4 cells just
behind the fronts. The volume of the salt water stays at 160,000 m³.

**Restart and ledger.** The run saved after 5 hours and restarted is identical byte by byte to the uninterrupted run. The
ledger closes within 7×10⁻⁸ of the largest term in all cases.

## Limits

- The theory integrates the condition that the salt water stands still in the equations of the program. Whether the roughness
  $`n_i`$ of the interface fits real river mouths has not been checked here. The length of the wedge varies strongly with
  $`n_i`$ (for the conditions of q200, the length of the theory is 304 m with $`n_i`$ = 0.025). Calibrate it on the observed
  position of the tip ([§11 of the explanation](../../../docs/en/users_guide/salt_models.md#11-using-encflow)).
- For a wedge only a few cells long, the 1.5 cells at the tip are a large relative difference.
- When the water surface of the river sways strongly from side to side, the wedge gets shorter. In trials with the change of the
  inflows of sway raised to 1, 2, 5 and 10 %, the depths of the left and right cells differed by up to 24, 48, 118 and 233 mm, and
  the wedge was 3, 8, 17 and 5 % shorter.
- Only rivers at 0° and 45° are tested. In rivers at angles in between, the banks form steps that narrow the passage width (at
  15–35°, to 0.84–0.85 of the river width when the river is one cell wide and 0.94–0.96 when it is three; §4 of the
  explanation).
- The salt water being pushed out (expel) is tested only in a river along the grid. In a river at 45° that is 3 cells wide, a
  flow of $`F_0`$ = 1.05 still leaves 0.47 m of salt water in the cell at the mouth, and flows of 1.15 or more leave at most
  0.02 m (none in a river at 45° that is one cell wide; trials outside this case).
- There is no tide, no change of width or bed, and no mixing of the layers. A river mouth with a tide is in the example
  [estuary_barrage](../../../examples/estuary_barrage/en/README.md) (not a comparison with observations).

## Running

```bash
make            # link to encflow (after building src/)
./Run.sh        # 13 runs and the checks (about 10 seconds with 4 cores)
./Run_MPI.sh 4  # runs with 4 ranks, and the agreement with np = 1
python3 Fig.py en  # figures with English labels
```

`make_saltwedge.py` writes the input (`data_saltwedge/` and `wrk_param_*.txt`) on every run.

## Related documents

- [Fresh and salt water layers](../../../docs/en/users_guide/salt.md) — the settings
- [§4 of the explanation of the fresh and salt water models](../../../docs/en/users_guide/salt_models.md#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom) — theory of the salt wedge and the equations of the surface salt layer
- [test/salt](../../salt/en/README.md), [test/saltledger](../../saltledger/en/README.md) — exchange of fresh and salt water, and the ledger of the salt-water volume
- docs/developer.md §266 (in Japanese) — records of the design and the trial runs

[^armi86]: Armi, L. and Farmer, D. M. (1986): Maximal two-layer exchange through a contraction with barotropic net flow. *Journal of Fluid Mechanics*, 164, 27–51. https://doi.org/10.1017/S0022112086002458 (only the abstract was checked)
[^benjamin68]: Benjamin, T. B. (1968): Gravity currents and related phenomena. *Journal of Fluid Mechanics*, 31(2), 209–248. https://doi.org/10.1017/S0022112068000133 (the text was not checked; the speed of the front follows the description in [^shin04])
[^shin04]: Shin, J. O., Dalziel, S. B. and Linden, P. F. (2004): Gravity currents produced by lock exchange. *Journal of Fluid Mechanics*, 521, 1–34. https://doi.org/10.1017/S002211200400165X (only the abstract was checked)
