# test/drifters — the probability map of where drifting objects go, against analytical solutions, hand calculations and shares of the discharge

> English mirror of test/drifters/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks that the function that gives the destination of ships, cars and containers as a probability distribution (`fn_drifters`;
see the [chapter on drifting objects](../../../docs/en/users_guide/drifters.md)) behaves as the equations of the model say: the objects
move and spread with the water, stop where the water is shallower than their draft, start again when it becomes deeper, cannot cross a
shallow overflow, and reach a zone with the right probability at the right time. Runs of six small water areas are compared with
analytical solutions, hand calculations and shares of the discharge.

In a uniform flow the rate of the spreading agrees with the theory to 7 digits, and in a still pool the distribution becomes proportional
to the depth, only where the water is deeper than the draft. The times of grounding and refloating agree with the hand calculation within
23 seconds in a tide of 2 hours. The probability of reaching each of the two exits of a channel that divides equals the share of the
discharge to 6 digits, and the distribution of the arrival time 500 m downstream is within 0.014 of the analytical solution, as a
probability. The test checks only that the model, in which the objects are assumed to move at the speed of the water, is solved
correctly. Whether it agrees with where real ships go is the subject of the
[example drifting_ships](../../../examples/drifting_ships/en/README.md).

**Contents**

- [Configurations](#configurations)
- [Theory](#theory)
- [Checks](#checks)
- [Results](#results)
- [Limitations](#limitations)
- [Run](#run)
- [Related documents](#related-documents)

## Configurations

![Layout: cloud in a uniform flow, still pool, tidal flat, channel with two zones, overflowed channels, channel that divides](figs/setup.svg)

**Figure 1** The six water areas. (a) cloud: a round cloud in a uniform flow at 22.5° to the grid. (b) pool: section of a still pool whose
depth varies from place to place. A shoal divides it into a west and an east pool. (c) flat: a tidal flat where the tide goes out and comes
back, and a higher land. (d) chan: a straight channel with two zones downstream. The thin line in the south is a channel narrower than a
cell. (e) weir: section of two channels with an overflow. (f) fork: a channel that divides into two.

| Configuration | Input | What it checks | Grid | Duration |
|---|---|---|---|---|
| cloud | `param_cloud.txt` | Movement and spreading. Group 1 has the default spreading (20 times friction velocity × depth), group 2 none, group 3 a constant coefficient of 3 m²/s; group 4 is 5 ships placed by coordinates with a radius of 40 m | 95 × 94, 10 m × 8 m | 80 s, Δt = 0.8 s |
| cloudup | made by rewriting cloud | The same run with the 1st-order upwind scheme (`f_scalar_scheme = 1`), to isolate the rate of the spreading | as above | as above |
| pool | `param_pool.txt` | Spreading in still water, and places shallower than the draft. Drafts of 1 m and 0.5 m, shoal 0.7 m deep | 24 × 16, 10 m × 8 m | 9000 s, Δt = 0.5 s |
| flat | `param_flat.txt` | Grounding and refloating. Ships with a draft of 1 m, and cars on the land that float in 0.4 m of water | 90 × 8, 5 m | 3 h, Δt = 0.5 s |
| chan | `param_chan.txt` | Probability and time of reaching a zone; conditions for starting to move (time, speed, depth). Also a channel 2 m wide, narrower than a cell, and starts inside a zone | 240 × 10, 5 m | 1600 s, Δt = 0.5 s |
| weir | `param_weir.txt` | Overflow of a ridge of the ground and of the levee of a river (virtual wall). Overflow depth 0.6 m, drafts of 0.1 m and 0.8 m | 60 × 9, 5 m | 3000 s, Δt = 0.4 s |
| fork | `param_fork.txt` | Probability of taking each of two channels with different widths and roughness | 80 × 20, 5 m | 1200 s, Δt = 0.5 s |
| forkspin | made by rewriting fork | Only the flow of fork, computed for 40 minutes and saved (fork starts from this flow) | as above | 2400 s |

- cloud, chan and fork are flows 2 m deep at 1 m/s with a roughness of 0.03 (friction velocity × depth = 0.167 m²/s, and 20 times this is
  3.35 m²/s). cloud uses the kinematic wave as the flow equation, which keeps the flow uniform everywhere. Only the south channel of fork
  has a roughness of 0.05.
- The initial cloud of cloud is a normal distribution with a standard deviation of 25 m, which stands for where one ship may be. In chan and
  fork the ships are placed uniformly in one column across the channel.
- The southernmost row of chan is a channel 2 m wide, narrower than a cell of 5 m (`fn_width`). Its depth and speed are the same as in the wide
  channel, so it can be compared with the same analytical solution.
- The pool is 1.2–3.8 m deep, with a place 0.3 m deep and one dry cell (an island) in the west pool. Group 1 is placed in the west pool in
  proportion to the depth. Groups 2 and 3 are placed in the same cell of the west pool and differ only in the draft. The spreading of group
  4 has the default form, in proportion to the friction velocity.
- In flat, the water level at the open side goes down from 2.0 m to 0.5 m and back in 2 hours, and then up to 3.0 m in one more hour. The land
  is 2.3 m high. The ships are placed 60–120 m from the shore, and another group near the open side (330–380 m from the shore). The 40 cars on
  the land are placed with a map of the number of cars per cell.
- In weir, the water level downstream is kept 0.1 m below the crest.
- In fork, 200 m³/s wells up in equal parts in the 20 cells of the upstream end, and the ships are placed uniformly in the same 20 cells.

## Theory

**Equation of the model.** For each group, the density $`N`$ of the ships afloat (ships/m²) is carried by the depth-averaged velocity
$`\boldsymbol{u}`$ and spread with the coefficient $`K`$. $`h`$ is the depth, $`u_*`$ the friction velocity, $`n`$ the roughness, $`V`$ the speed,
$`\alpha`$ is `df_disp` and $`K_0`$ is `df_diff`. The ships in a cell whose depth falls below the draft run aground and stop, and they move
again when it becomes deeper. A boundary between cells lets no ship pass when the higher of the two water surfaces is less than the draft
above the higher of the ground and walls there.

```math
\frac{\partial N}{\partial t} + \nabla\cdot(N\boldsymbol{u}) = \nabla\cdot\left(K h\,\nabla\frac{N}{h}\right),
\qquad
K = \alpha\,u_* h + K_0,
\qquad
u_* h = \sqrt{g}\,n\,V\,h^{5/6}
```

**Movement and spreading (cloud).** In a uniform flow the centre of the cloud moves at the speed of the water, and the variance grows by
$`2Kt`$ in every direction. The numerical diffusion of the advection is added in the run, but with the 1st-order upwind scheme it cancels in the
difference of the variances between a group with spreading and the group without.

**Still pool (pool).** If the water does not move, $`N/h`$ finally becomes uniform: the probability of being in a cell is proportional to its
depth. The ships can reach only the cells connected through places deeper than the draft.

**Tidal flat (flat).** If the level changes slowly and the water surface is horizontal everywhere, the volume of water $`\xi h`$ between the shore
and a ship at the distance $`\xi`$ does not change. With the initial distance $`\xi_0`$ and the initial depth $`h_0`$, the ship is at
$`\xi = \xi_0 h_0 / h(t)`$. It runs aground when the depth becomes equal to the draft, at $`\xi_0 h_0`$ ÷ draft.

**First arrival (chan).** In a one-dimensional flow of speed $`u`$, the probability of having arrived by the time $`t`$ in a zone at the distance
$`L`$ is the analytical solution of advection and diffusion (inverse Gaussian distribution). $`\Phi`$ is the cumulative standard normal
distribution. The expected time spent in a column that has been passed is the width of the column ÷ the speed.

```math
P(t) = \Phi\!\left(\frac{ut - L}{\sqrt{2Kt}}\right) + e^{uL/K}\,\Phi\!\left(-\frac{ut + L}{\sqrt{2Kt}}\right)
```

**Overflow (weir).** The water is 0.6 m deep above the crest, so ships with a draft of 0.1 m cross it and ships with a draft of 0.8 m do not.

**Channel that divides (fork).** If the ships are placed in proportion to the inflow, the density integrated over time ÷ the depth has the same
value everywhere (number of ships ÷ discharge), because in a steady flow a uniform concentration is a solution of the equation of advection
and diffusion. The probability of reaching each exit is therefore the share of the discharge, whatever the strength of the spreading. With
the 1st-order upwind scheme this also holds for the equations on the grid.

## Checks

The checks are made by `Check_drifters.py` (theory and ledger), `restart_check.sh` (restart), `Run.sh` (wrong settings) and `Run_MPI.sh`
(parallel runs).

| | Configuration | Check |
|---|---|---|
| 1 | cloud, cloudup | Difference between the movement of the centre and speed × time ≤ 0.2 m (over a movement of 80 m) |
| 2 | cloudup | Rate of the spreading of groups 1 and 3 is 1 ± 10⁻³ times K, along and across the flow; growth of the covariance ≤ 10⁻³ K |
| 3 | cloud | Growth of the variance ÷ 2Kt of groups 1 and 3 is 1 ± 0.03 (default scheme, including the numerical diffusion) |
| 4 | cloud | Group 4: the sum is 5 (1 ± 10⁻⁶ times), the centre is within 0.01 m of the given coordinates, and the variance is 1 ± 0.05 times the value given by R²/4 and the grid spacing |
| 5 | pool | Change of the distribution of group 1 ≤ 10⁻⁵ of its largest value |
| 6 | pool | The final distribution is proportional to the depth (1 ± 10⁻³ times), in the west pool for group 2 and in both pools for group 3, and exactly 0 in the other cells. Group 4 does not move |
| 7 | flat | Times of grounding, of refloating, of the cars on the land starting to float, and of half of the ships near the open side having left: ±60 s of the hand calculation |
| 8 | flat | Distance of the grounded ships from the shore: mean within ±3 m of the hand calculation, standard deviation 1 ± 0.05 times. Mean when the tide is back: ±3 m of the start |
| 9 | chan | Share that has arrived in zone 1 (in the wide channel and in the channel 2 m wide), and share that is in zone 2: ±0.02 of the analytical solution at every time |
| 10 | chan | The group that starts 200 s later agrees with group 1 shifted by 200 s (±0.005). The group that starts at 0.5 m/s is identical to group 1. The group that needs 1.5 m/s and the group with a draft of 2.5 m do not move. The two groups that start inside the zone where their drift ends arrive completely when they start to move |
| 11 | chan | Expected time spent in the columns that the ships have passed is 1 ± 0.01 times the width of the column ÷ the speed. For the group afloat in the channel 2 m wide, the map adds up to 1 (1 ± 5×10⁻⁷ times) and the centre has moved speed × time ±0.2 m |
| 12 | weir | At least 99 % of the ships with a draft of 0.1 m cross. The ships with a draft of 0.8 m are exactly 0 on the other side |
| 13 | fork | Difference between the probability of reaching each exit and the share of the discharge ≤ 10⁻⁵ |
| 14 | 7 runs | Afloat + aground + waiting + left the domain + arrived = number of ships (1 ± 5×10⁻⁷ times). No negative value. The final shares on the screen agree with the last record of `drifters.csv` to the digits shown (0.1 %) |
| 15 | flat, chan | The final state (`state.dat`, `swflow_enc.dat`, `drifters.dat`), `drifters.csv` and the final shares on the screen of a run saved and restarted on the way are byte-identical to the straight run |
| | chan | A restart that changes the zone after arrivals stops. When a run without drifting objects saves its state, the earlier `drifters.dat` disappears, and objects added later start from their starting points |
| 16 | 9 wrong settings | Stop at the start with the reason (no draft, no starting point, starting point given in two ways, "stops on arrival" without zones, negative coefficient, coefficient too large for the time step, and so on). A zone on prescribed-stage cells gives a warning |
| 17 | 8 runs | Output files of N ranks are byte-identical to 1 rank and to the serial run |

## Results

![Growth of the variance, distribution in the pool, grounding and refloating, distribution of the arrival time, overflow, probabilities at the division](figs/result.svg)

**Figure 2** Runs (colours) and theory (black broken lines). (a) Growth of the variance of group 1 of cloud. (b) pool: probability of being
in a cell after 9000 seconds and the depth of the cell. (c) flat: share of the ships aground, of the cars that have not moved yet, and of the ships
that have left on the open side. The vertical broken lines are the times of the hand calculation. (d) chan: probability of having arrived in zone 1
and of being in zone 2. The circles are the channel 2 m wide. (e) weir: share that has crossed and left downstream. (f) fork: probability of having
reached the exits and the shares of the discharge.

| Check | Quantity | Value | Tolerance |
|---|---|---|---|
| 1 | Difference of the centre of the cloud | 0.11 m | 0.2 m |
| 2 | Difference of the rate of the spreading (K = 3.347 m²/s and 3 m²/s) | 6.8×10⁻⁸ times | 10⁻³ |
| 3 | Growth of the variance ÷ 2Kt: group 1 along and across the flow, group 3 likewise | 1.007 and 1.013, 1.012 and 1.015 | 1 ± 0.03 |
| 4 | Group 4: sum, variances (R²/4 = 400 m²; 407 m² with the contribution of the grid spacing added) | 5.000000 ships, 410 m² and 407 m² | 10⁻⁶, 5 % |
| 5 | Change of group 1 of pool | 1.7×10⁻⁷ times | 10⁻⁵ |
| 6 | Difference from the distribution in proportion to the depth: group 2, group 3 | 3.6×10⁻⁷ times, 2.2×10⁻⁴ times | 10⁻³ |
| 7 | Grounding (hand calculation 2189 s), refloating (5011 s) | 2205 s, 4995 s | ±60 s |
| | Cars on the land start to float (9472 s), half of the ships near the open side have left (862 s) | 9495 s, 868 s | ±60 s |
| 8 | Distance of the grounded ships: mean (180 m), standard deviation (34.6 m) | 180.1 m, 36.4 m | ±3 m, 5 % |
| | Mean when the tide is back (start 90 m) | 90.5 m | ±3 m |
| 9 | Largest difference from the analytical solution: share arrived in zone 1, share in zone 2 | 0.013 (0.014 in the channel 2 m wide), 0.016 | 0.02 |
| 10 | Difference between the group that starts 200 s later and group 1 | 1.4×10⁻³ | 5×10⁻³ |
| 11 | Expected time spent in a column (theory 5 s) | 4.997–4.999 s | 1 % |
| | Group in the channel 2 m wide: sum of the map, movement of the centre in 100 s (theory 100 m) | 1.0000000, 99.85 m | 5×10⁻⁷, 0.2 m |
| 12 | Share of the ships with a draft of 0.1 m that crossed: ridge, levee | 100.0 %, 100.0 % | at least 99 % |
| | Ships with a draft of 0.8 m that crossed | 0 | 0 |
| 13 | Probability of reaching the north exit (share of the discharge 0.429956) | 0.429957 | ±10⁻⁵ |
| 14 | Balance of the number of ships | 1.0×10⁻⁷ times | 5×10⁻⁷ |

- Group 3 of check 6 keeps a difference because it takes time for the two pools to mix over the shoal. The difference falls to about 1/18 every
  3000 seconds.
- The differences of check 9 in the wide channel fall to 0.009 and 0.007 when the time step is halved. The rest comes from the grid spacing (5 m)
  and from the width of the column in which the ships are placed.
- The restart (check 15) and the wrong settings (check 16) are all as expected. The parallel runs (check 17) with 1, 2 and 4 ranks are
  byte-identical to the serial run.

![Depth and final distribution in the still pool, and the cloud in the channel that divides](figs/result_map.webp)

**Figure 3** Maps of the probability of being in a cell. (a) Depth of the pool and starting point. (b), (c) After 9000 seconds. The ships with a
draft of 1.0 m cannot go east of the shoal, those with a draft of 0.5 m spread over both pools. In both cases the probability is higher where the
water is deeper. (d)–(f) fork after 100, 200 and 300 seconds. The cells in grey are not computed.

## Limitations

- **The test checks only that the equations of the model are solved correctly.** It does not check whether the assumptions agree with reality: that
  ships move at the speed of the water, the default strength of the spreading, and that a grounded ship does not slide over the bed.
- **Ships that have crossed a crest can stop in the thin flow below it.** If the downstream side of weir is changed to a dry bed and the overflow depth
  is reduced to 0.3 m, the flow down the ridge becomes as thin as 0.06 m and all the ships with a draft of 0.1 m run aground there. This follows from
  the equations of the model, but a real ship or car carried by its momentum does not necessarily stop there.
- **The hand calculation of the tidal flat is an approximation that takes the water surface as horizontal everywhere.** The differences in the times
  of grounding and refloating (16 s) include the delay of the tide coming in from the open side.
- The spreading is compared with the theory only in uniform flow and still water. For flows whose depth and speed vary from place to place, the test
  checks the balance of the number of ships and the probabilities at the division.

## Run

```bash
make                 # links to encflow / encflow_mpi
./Run.sh             # serial, about 2.5 minutes
./Run_MPI.sh 2       # MPI (up to 4 ranks)
python3 Fig.py en    # figures (needs numpy and matplotlib; without "en" for the Japanese version)
```

The input distributions (`data_drifters/`) are written by `make_drifters.py`, which `Run.sh` calls. This file also holds the shape of the water areas and the
conditions of the flows, and `Check_drifters.py` and `Fig.py` read them. The settings of cloudup and forkspin (`wrk_param_*.txt`) are made by `cases.sh`
from the original settings.

## Related documents

- [Chapter on drifting objects](../../../docs/en/users_guide/drifters.md) (parameters and usage)
- [Where drifting objects go](../../../docs/en/users_guide/drift_prediction.md) (why the answer is a probability, equations, basis of the
  coefficient of the spreading)
- [Example drifting_ships](../../../examples/drifting_ships/en/README.md) (comparison with an experiment with model ships in a bay)
- [test/wqdisp](../../wqdisp/en/README.md) (spreading of water quality), [test/bldgdebris](../../bldgdebris/en/README.md) (debris),
  [test/bmi_drift](../../bmi_drift/en/README.md) (sample that moves ships and boxes one by one)
- [Development record §267](../../../docs/developer/267.md) (Japanese)
