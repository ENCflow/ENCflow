# test/vegloss — Trees washed out and overturned (fn_vegloss)

> English mirror of test/vegloss/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification of the loss of trees (`fn_vegloss`, `&list_vegloss`): trees that lose the support of their roots where the floor
of the forest is scoured, and trees overturned by the force of the flow. Five channels one cell wide show that the trees are
lost where and when the formulas of the root depth, the root strength and the moment of the flow say, and that the loss is
passed on correctly to the flow, the sand and the driftwood. The sources of the formulas and how to prepare the input are in
the chapter [Trees washed out and overturned](../../../docs/en/users_guide/vegloss.md).

In the channel where the moment is 1/1.02 of the root strength the trees stand in all 80 cells; in the channel with 1/0.98 all
are overturned. The times of loss by scour agree within one step (5 s) with the times computed from the recorded bed, depth
and speed, and the volume handed over to the driftwood equals the formula (280 m³). This verifies that the program contains
the formulas correctly. It does not compare the rule itself, that the root strength falls in proportion to the scour, with
experiments or real trees (see Limitations).

**Contents**

- [Set-up](#set-up)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Set-up

![Set-up: plan of the five channels and the rule by which the trees are lost](figs/setup.svg)

**Fig. 1** Set-up. (a) Plan of channels A to E, one cell wide, separated by dry ground that only divides the flows. The tree
marks are schematic. (b) The rule by which the trees are lost.

| Item | Channels (moment, moment0, scour, turb) | Subsidence of the ground (sub) |
|---|---|---|
| Domain, grid | 550 m × 5000 m (11 × 100 cells of 50 m) | the same |
| Ground | five channels with a slope of 0.002 and dry ground between them (+5 m) | the same |
| Flow | from still water 0.9 m deep; the inflow rises from 0.9 times to the uniform-flow discharge in 20 minutes. Uniform depth 1 m, roughness 0.03 | no water |
| Boundaries | inflow in the north; at the south end the stage of the uniform depth (scour: free outflow) | closed on all sides |
| Time | dt = 5 s, 8 hours (scour: 4 hours) | dt = 5 s, 2 minutes; the ground subsides by 1 m within 1 minute |

The trees of each channel. "Ratio" is the moment of the uniform flow divided by the root strength.

| Configuration | A | B | C | D | E |
|---|---|---|---|---|---|
| moment (`f_vegsub = 1`), moment0 (`f_vegsub = 0`) | stems reaching above the water (C_D a = 0.1 1/m), ratio 1/1.02 | the same trees as A, ratio 1/0.98 | two layers (0.1 up to 0.6 m, 0.15 1/m above), ratio 0.5 | submerged trees 0.5 m high (0.4 1/m), ratio 0.5 | the same trees as A, no root strength given |
| scour | sparse trees (0.025 1/m), root depth 0.3 m | root depth 0.3 m and a root strength with ratio 0.6 | root strength only, ratio 0.7 | drag only | no trees |
| turb | 0.1 stems/m², 0.2 m thick ($`c_t`$ = 0.0042), standing | the same trees as A, overturned at the start | 0.3 stems/m², 0.3 m thick ($`c_t`$ = 0.0152), standing | the same trees as C, overturned at the start | no trees |

The root strength and the root depth are given only in rows 11 to 90 (scour: 3 to 60), away from the ends where the flow is not
uniform. The root strength is chosen so that the rule acts in this flow, 2 to 96 N·m per tree, far less than that of real trees
(1 to 3 × 10⁴ N·m for a trunk 20 cm thick). The configuration scour also computes suspended sand of 0.2 mm (Itakura and
Kishi) and the driftwood module; water without sand enters and scours the bed from the upstream end. The initial standing wood
is 0.01 m³/m² everywhere. The share of the drag left by lost trees, $`r_b`$, is 0.2 in all configurations.

## Theory

The moment at the foot of one tree is the drag of each layer of the tree integrated with the height above the foot as the arm.

```math
M = \frac{\rho\,U_v^2}{2N}\sum_k (C_D a)_k\,\frac{\min(h, z_k)^2 - z_{k-1}^2}{2}
```

The speed that meets the tree, $`U_v`$, is the depth-mean speed $`U`$ where the stems reach above the water and with
`f_vegsub = 0`. For submerged trees with `f_vegsub = 1` it is the uniform speed up to the height of the plants of Baptist et
al.[^baptist07]

```math
U_v = \frac{U}{1 + \dfrac{\sqrt g}{\kappa}\,\ln\dfrac{h}{h_v}\,\sqrt{\dfrac{n^2}{h^{1/3}} + \dfrac{D}{2g}}},
\qquad
D = \sum_k (C_D a)_k (z_k - z_{k-1})
```

All the trees of a cell are lost when the scour $`\Delta z = \max(0, z_{ref} - z)`$ reaches the root depth, or when the moment
exceeds the remaining root strength.

```math
\Delta z \ge D_{root}
\quad\text{or}\quad
M > M_c\left(1 - \frac{\Delta z}{D_{root}}\right)
```

In a cell that lost its trees the drag $`(C_D a)_k`$ becomes $`r_b`$ times, the coefficient of the stem-wake turbulence
$`c_t`$ becomes $`r_b^{2/3}`$ times, and the share $`1 - r_b`$ of the standing wood goes to the driftwood. The reference level
$`z_{ref}`$ is the ground level at the start and moves with the displacement of a prescribed ground motion.

`Check_vegloss.py` builds these without the functions of `src/`. The uniform depth is the solution of
$`g S = g n^2 U^2/h^{4/3} + R\,U^2`$ ($`R`$: coefficient of the drag of the trees), and the concentration is the equilibrium
value in uniform flow (the formula of [test/vegturb](../../vegturb/en/README.md), with $`c_t r_b^{2/3}`$ in the channels that lost
their trees).

| Symbol | Meaning | Unit |
|---|---|---|
| $`U`$, $`h`$, $`S`$, $`n`$ | depth-mean speed, depth, bed slope, Manning roughness | m/s, m, —, s/m^(1/3) |
| $`(C_D a)_k`$, $`z_k`$, $`h_v`$ | drag coefficient × projected area density and top of layer $`k`$ of the trees, height of the trees | 1/m, m, m |
| $`N`$, $`M_c`$, $`D_{root}`$ | trees per area (`vl_ntree`), moment that overturns one tree (`vl_mcrit`), root depth (`vl_droot`) | 1/m², N·m, m |
| $`\Delta z`$, $`z_{ref}`$ | scour, reference level | m |
| $`r_b`$ | share of the drag left in place by lost trees (`vl_resid`) | — |
| $`c_t`$ | coefficient of the stem-wake turbulence (`fn_vegturb`) | — |
| $`\rho`$, $`g`$, $`\kappa`$ | density of water (1000), gravity (9.8), von Kármán constant (0.41) | kg/m³, m/s², — |

## Criteria

**0. Uniform flow** (moment, moment0, turb; rows 40 to 60). $`h_n`$ and $`U_n`$ are the uniform flow with the trees after the
loss in the channels that lost them and with the original trees in the others.

```math
\max\left(\left|\frac{h}{h_n} - 1\right|,\ \left|\frac{U}{U_n} - 1\right|\right) \le 2 \times 10^{-5}
```

**1. Where the trees are overturned** (moment, moment0). The trees stand in all 80 cells with a root strength in A, C and D, are
lost in all 80 in B, and E and the other cells are marked as not managed (−1).

**2. Ratio of the moment** (moment, moment0). The maximum over the run of the moment divided by the remaining root strength
(`Vm9999`), $`r`$, agrees in A, C and D with the value $`r_n`$ of the uniform flow, $`|r/r_n - 1| \le 10^{-3}`$, and is at least
1 in B.

**3. Time of the loss** (scour). For each lost cell, the step found by putting the record of every step (bed, depth, speed)
into the formulas above and the step at which the lost area in `vegloss.csv` grows differ by at most 1. The trees of C stand
although the bed is scoured.

**4. Driftwood** (scour). The standing wood keeps its initial value where the trees stand and is $`r_b`$ times that where they
are lost (within 10⁻¹⁵ m). The volume handed over equals $`(1 - r_b)`$ × standing wood × lost area, and standing plus released
wood equals the initial wood, both within 10⁻⁶ relative.

**5. Equilibrium concentration** (turb; rows 40 to 60 of the five channels).

```math
\max\left|\frac{h_s}{h\,C_{eq}} - 1\right| \le 2 \times 10^{-5}
```

**6. Subsidence of the ground** (sub). No tree is lost when the ground subsides by 1 m, more than the root depth of 0.3 m, and
the reference level stays equal to the ground.

`Run.sh` also shows that scour saved after 2 hours and restarted gives four save files that are byte-identical to the run
without a stop, and that nine invalid settings stop at the start with a message. There is no comparison with a reference.

## Results

![Results: moment ratio along the channels, paths in the plane of scour and moment, suspended sand, judged values and limits](figs/result.svg)

**Fig. 2** (a) Largest moment ratio in moment. (b) Paths of the cells recorded every step in scour; the first 20 minutes are left
out. (c) Suspended sand in turb. (d) Judged values and limits.

| Item | Result | Judgement |
|---|---|---|
| 0. Deviation from uniform flow (moment and moment0; turb) | 1.1e-5; 2.6e-6 | pass |
| 1. Cells with standing trees (of 80; A, B, C, D) | 80, 0, 80, 80 in both configurations | pass |
| 2. Moment ratio, moment (A, C, D) | 6.2e-8, 1.8e-6, 3.0e-4 | pass |
| 2. Moment ratio, moment0 (A, C, D) | 6.2e-8, 1.8e-6, 9.1e-5 | pass |
| 2. Ratio in B at the time of the loss | 1.000 to 1.142 | pass |
| 3. Difference of the time of loss (6 cells of A, 8 cells of B) | 1 step, 0 steps | pass |
| 3. C (root strength only) | stands although scoured by 1.09 m (largest ratio 0.87) | pass |
| 4. Standing wood; volume handed over; balance | difference 0; 280.000 m³ (formula 280); 27500.000 m³ (initial 27500) | pass |
| 5. Equilibrium concentration (A to E) | 1.6e-7, 7.4e-8, 6.0e-7, 1.2e-7, 5.8e-9 | pass |
| 6. Subsidence of 1 m | trees stand in all 400 cells | pass |

- **Overturning spreads to the neighbours.** In B of moment, when the discharge comes close to the uniform value the trees of one
  cell fall, the drag there drops to 0.2 times, the flow speeds up and the next cell exceeds its root strength too. The 80 cells
  fall one after another within about 20 minutes. The ratio at the time of the loss scatters up to 1.14 because the wave from the
  neighbour's fall raises the moment for a short time.
- **Scoured trees fall in a weaker flow.** In B of scour the moment is only 0.58 times the root strength, yet the trees fall when
  the bed is scoured by 0.42 times the root depth (0.13 m), earlier than in A, which has only the root depth (0.3 m): 1475 s and
  3280 s in the first cell. The small peaks on the path of B in Fig. 2(b) are waves coming down each time trees upstream are lost.
- **Losing the trees does not calm the sand at once.** In turb the part of the stem wakes drops to 0.34 times in the channels that
  lost their trees, but the speed rises 1.4 to 1.8 times. The concentration falls only slightly with sparse trees (1.24 to
  1.19 %) and rises with dense trees (1.20 to 1.50 %). The channel without trees has 0.74 %.

## Limitations

- This verifies that the program contains the formulas correctly. That the root strength falls in proportion to the scour and
  that all the trees of a cell are lost at once are simplifications of ENCflow; they have not been compared with the way real
  trees fall. The root strength used here is also far smaller than that of real trees.
- The flow is slow and in one direction. The impact and inertia forces of a tsunami front or a bore on the trees are not in the
  formula and are not examined here.
- The scour is a uniform lowering of the bed by water that enters without sand. Local scour around the trunks is not computed.
- The drag and the volume handed over are examined only for the loss of all the trees of a cell (in ENCflow the trees of a cell are
  lost at once).

## Running

```
make
./Run.sh            # serial (5 configurations, 2 restart runs, 9 stop checks; about 40 s on 4 cores)
./Run_MPI.sh 2      # MPI (N ranks, default 2)
python3 Fig.py      # draws Figs. 1 and 2 in figs/ (python3 Fig.py en: English, in en/figs/)
```

`Check_vegloss.py` judges the results (numpy is needed). `Run.sh` runs the configurations at the same time with one thread each,
as many as there are cores, and copies the final states to `save_<configuration>_serial/`. `Run_MPI.sh` also compares the save
files of the MPI runs with them byte by byte.

| File | Content |
|---|---|
| `make_init.py` | writes the ground, the depth, the layers of the trees and the maps of root strength and root depth; shares sizes and formulas with `Check_vegloss.py` and `Fig.py` |
| `param_moment.txt` and 4 more | parameters of the configurations |
| `Run.sh`, `Run_MPI.sh` | input, runs, judgement, checks of the restart and of the stops |
| `Check_vegloss.py` | judgement (items 0 to 6) |
| `Fig.py` | Figs. 1 and 2 |

## Related documents

- [Trees washed out and overturned](../../../docs/en/users_guide/vegloss.md) — sources of the formulas, how to choose root strength and depth, limits
- [Drag of trees and forests](../../../docs/en/users_guide/vegetation.md) — layers of trees and the drag `fn_vegdrag1`
- developer.md §207 (the loss of trees and this test; in Japanese)
- [test/vegdrag](../../vegdrag/en/README.md) (drag of trees), [test/vegturb](../../vegturb/en/README.md) (stem-wake turbulence),
  [test/driftwood](../../driftwood/en/README.md) (driftwood)
- Examples [tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md) (a tsunami scours the floor of a coastal forest, and trees
  fall and are washed away) and [tsunami_deposit](../../../examples/tsunami_deposit/en/README.md) (sand moved by a tsunami on a beach with
  a coastal forest)

## References

[^baptist07]: Baptist, M. J., Babovic, V., Rodríguez Uthurburu, J., Keijzer, M., Uittenbogaard, R. E., Mynett, A. and Verwey, A. (2007): On inducing equations for vegetation resistance. *Journal of Hydraulic Research*, 45(4), 435–450. (The paper itself was not checked; the formula was checked with the Delft3D-FLOW manual and Vargas-Luna 2016.)
