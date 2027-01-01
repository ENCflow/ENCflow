# Trees washed out and overturned (fn_vegloss)

> English mirror of docs/users_guide/vegloss.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

This module estimates how trees are washed out where a flood or a tsunami scours the floor of a forest, and how they are
overturned by the force of the flow, with the **share of standing trees** in each cell. In a cell that lost its trees the
[drag of trees and forests](geoinfo.md#drag-of-trees-and-forests) and the shear that the
[turbulence in the wakes of stems](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb) adds to the sand become smaller,
and with the [driftwood](driftwood.md) module the volume of the wood goes to the driftwood. The aim is not to follow the fall of
single trees but to estimate over an area where in the forest, when and for which of the two reasons trees are lost, and how
the flow changes afterwards.

Without `fn_vegloss` trees never fall and their drag does not change during the run.

**Contents**

- [What is computed](#what-is-computed)
- [Enabling and settings](#enabling-and-settings)
- [Choosing the root strength and the root depth](#choosing-the-root-strength-and-the-root-depth)
- [Output and checks](#output-and-checks)
- [Reading the results](#reading-the-results)
- [Combinations and constraints](#combinations-and-constraints)
- [Tests and examples](#tests-and-examples)
- [What it cannot do and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

## What is computed

At every step two conditions are examined in each cell whose trees are managed. If one of them holds, **all** the trees of the
cell are lost.

- **Washed out by scour**: the ground has been scoured by the root depth $`D_{root}`$ or more below its level at the start.
- **Overturned by the flow**: the moment $`M`$ at the foot of one tree exceeds the remaining root strength.

```math
\Delta z = \max(0,\ z_{ref} - z) \ge D_{root}
\quad\text{or}\quad
M > M_c\,\max\left(0,\ 1 - \frac{\Delta z}{D_{root}}\right)
```

```math
M = \frac{\rho\,U_v^2}{2N}\sum_k (C_D a)_k\,\frac{\min(h, z_k)^2 - z_{k-1}^2}{2}
```

![Moment at the foot of one tree, and the condition of the loss in the plane of scour and moment](../../figs/vegloss_criteria_en.svg)

$`M_c`$ is the moment that overturns one tree (N·m), $`N`$ the number of trees per area (1/m²), $`(C_D a)_k`$ and $`z_k`$ the
density of the drag and the top of the [layers of the trees](vegetation.md#1-what-it-represents), $`h`$ the depth and
$`\rho`$ the density of water (1000 kg/m³). The moment is the same drag as that of the trees and forests on the flow, summed with
the height above the foot as the arm. $`U_v`$ is the speed that meets the tree: the depth-mean speed where the stems reach
above the water. For submerged trees with `f_vegsub = 1` it is the uniform speed up to the height of the trees assumed by the
[formula of Baptist et al.](vegetation.md#6-submerged-vegetation), which is lower than the depth mean.

In a cell that lost its trees the following change. $`r_b`$ is the share of the drag that lost trees leave in place
(`vl_resid`).

| What changes | After the loss |
|---|---|
| Drag of trees and forests, $`(C_D a)_k`$ | $`r_b`$ times |
| Coefficient of the stem-wake turbulence, $`c_t`$ (`fn_vegturb`) | $`r_b^{2/3}`$ times |
| Standing wood (`fn_driftwood`) | the share $`1 - r_b`$ goes to the floating driftwood in the same step |

Lost trees do not come back (regrowth is not computed).

**Sources, and what is ENCflow's own**: the view that roots are pulled out either by the force of the flow alone or after the
ground is scoured and the support of the roots has weakened follows Edmaier et al.[^edmaier11], and removing the drag of
the plants where the bed is scoured to the root depth follows Caponi and Siviglia[^caponi18]. That the root strength falls in
proportion to the scour and that all the trees of a cell are lost at once are simplifications of ENCflow.

## Enabling and settings

In a computation with the [drag of trees and forests](geoinfo.md#drag-of-trees-and-forests) (`fn_vegdrag1`), give
`fn_vegloss` in `&list_sysparam`. The root strength (`vl_mcrit`) and the root depth (`vl_droot`) can also be used alone; only
what is given is examined.

```
&list_sysparam
  fn_vegloss = '-'            ! read &list_vegloss from the same file
  f_out_vgs = 1               ! share of standing trees Vs and largest moment ratio of the run Vm
/
&list_vegloss
  vl_mcrit = 3.0e4            ! moment that overturns one tree (N m)
  vl_ntree = 0.1              ! number of trees per area (1/m2)
  vl_droot = 0.5              ! root depth (m)
/
```

| Parameter | Default | Meaning |
|---|---|---|
| f_vegloss | 1 | 0 switches the module off while the file stays in place |
| vl_mcrit | — | uniform moment $`M_c`$ that overturns one tree (N·m); exclusive with fn_vl_mcrit |
| fn_vl_mcrit | — | map of the same quantity (matrix format as the ground); overturning is not examined in cells with 0 |
| vl_ntree | — | uniform number of trees per area $`N`$ (1/m²), needed with $`M_c`$; exclusive with fn_vl_ntree |
| fn_vl_ntree | — | map of the same quantity; overturning is not examined in cells with 0 |
| vl_droot | — | uniform root depth $`D_{root}`$ (m); exclusive with fn_vl_droot |
| fn_vl_droot | — | map of the same quantity; scour is not examined in cells with 0 |
| vl_resid | 0.2 | share $`r_b`$ of the drag that lost trees leave in place (0 to 1). 0: carried away without a trace; 1: the drag does not change |

- **Managed cells** are land cells where the drag of trees is above 0 and the root strength (with the number of trees) or
  the root depth is above 0. The trees of the other cells are never lost. Exclude trees that shall stay, or that are not to be
  examined, with 0 in the maps.
- Use the same number of trees per area as in the [stand data from which $`C_D a`$ was made](vegetation.md#2-making-c_da-from-stand-data).
  The moment depends on $`C_D a / N`$ (the drag per tree), so a mismatch shifts the force on one tree.
- A uniform value together with a map, a negative value, a uniform value of 0 or less, and settings without any cell to examine
  stop at the start with the reason.
- The [annotated sample](../../../examples/List_samples/en/list_vegloss.txt) lists all items.

## Choosing the root strength and the root depth

**Root strength $`M_c`$.** The smaller of the moments for uprooting (the tree tips over with its roots) and for breaking the
trunk. In pull-down tests the uprooting moment is proportional to the square of the diameter at breast height $`d`$ (cm),
$`M_c = \alpha d^2`$. In the tests of the former Japanese Ministry of Construction the mean of $`\alpha`$ is 76.4 and the lower
bound 24.5 (N·m/cm²) (as cited in the guide on vegetation in rivers[^shokusei12]).

| Diameter at breast height (cm) | 10 | 15 | 20 | 30 | 40 |
|---|---|---|---|---|---|
| $`M_c`$, mean (kN·m) | 7.6 | 17 | 31 | 69 | 122 |
| $`M_c`$, lower bound (kN·m) | 2.5 | 5.5 | 9.8 | 22 | 39 |
| Unit discharge that overturns the tree $`q_c`$, mean strength (m²/s) | 16 | 19 | 22 | 27 | 31 |
| Unit discharge that overturns the tree $`q_c`$, lower bound (m²/s) | 9 | 11 | 13 | 15 | 18 |

The last two rows give the unit discharge $`q = Uh`$ at which the moment of the flow reaches $`M_c`$ (trees with a bare trunk,
$`C_D`$ = 1.25; computed for this guide). While a bare trunk reaches above the water the moment is
$`M = \rho\,C_D d\,(Uh)^2/4`$, so only the unit discharge decides whether the tree falls, whatever the speed and the depth. For a
tree 20 cm thick it is 5.1 kN·m at 3 m/s × 3 m (9 m²/s) and 36 kN·m at 6 m/s × 4 m (24 m²/s). Trees whose branches and leaves
are in the water fall at a smaller $`q`$.

- **Trees of the same diameter differ in root strength from place to place.** In a survey of the Sendai Plain after the tsunami
  of 2011, trees where the groundwater was less than about 1 m deep were uprooted and carried away regardless of their size
  (Watanabe et al.[^watanabe14]). Give shallow-rooted places a smaller $`M_c`$ than the formula of the diameter and a smaller
  $`D_{root}`$.
- **The difference in diameter also shows in the damage by one tsunami.** In a national forest on the coast of Soma City
  (tsunami height estimated at 10–12 m), on the higher ground where the trees were not washed away, nearly all trees of
  40 cm or more in diameter were unharmed, about 40 % of those of 20–40 cm were uprooted or otherwise damaged, and all of
  those under 20 cm were (Yumoto and Mori[^yumoto11]).
- Compute with both the mean and the lower bound, and read the results as a range.

**Root depth $`D_{root}`$.** The thickness of the rooted soil that holds the tree; when the bed is scoured this far the tree is
taken to be washed out. It depends on the groundwater level, on hard layers and on the species, so use a survey of the depth
of the root plates if there is one. In the survey in Soma City mentioned above, the vertical roots were 40–80 cm deep where
trees had been uprooted or broken[^yumoto11]. Without a survey, vary it between 0.3 and 1 m and look at the range of the results
(the range is an assumption of this guide; the default of the root depth `dw_droot` in the driftwood chapter is 0.5 m).

**Remaining drag $`r_b`$.** The default of 0.2 is from Tanaka[^tanaka12], who found for the coastal forests of the Sendai
Plain in 2011 that lowering the drag coefficient of broken trees from 1.0 to 0.2 agrees with the inundation marks. In the same
survey most of the broken trees stayed inside the forest, and the large pieces of driftwood came from scoured ground behind the
sea wall and on the down-slopes of the dunes. Use a value close to 0 where the ground is scoured and trees are carried away with
their roots.

## Output and checks

- **Maps** (`f_out_vgs = 1`): `Vs0001…` is the share of standing trees (1: standing, 0: lost, −1: not managed). If the root
  strength is given, the largest ratio over the run of the moment to the remaining root strength, `Vm9999`, is also written.
  In a cell that lost its trees it is the ratio at the time of the loss.
- **Diagnostics** `result/vegloss.csv` (every `dt_recrd`):

| Column | Meaning |
|---|---|
| time_s | time (s) |
| standing_m2 | area where the trees stand (m²) |
| lost_scour_m2 | area lost by scour, accumulated from the start of the run (m²) |
| lost_overturn_m2 | area lost by overturning, accumulated from the start of the run (m²) |

- **Message at the end**: `vegloss: trees stand on … m2; lost by scour on … m2 and by overturning on … m2 in this run`
- **Ledger of the driftwood**: the volume handed over is in the last column of `result/driftwood.csv`, `rec_veg_m3`
  (accumulated).
- **Restart**: the state is saved in `vegloss.dat`. A restarted run takes over the share of standing trees and the reference
  level from which the scour is measured. The accumulated areas and `Vm9999` count from the restart.

## Reading the results

- **Overturning tends to happen over a wide part of the forest at once.** When the trees of one cell fall, the drag drops,
  the flow there speeds up and the moment in the neighbouring cells grows. In a forest with one root strength the line
  between standing and falling is therefore sharp, and a small change of the root strength or of the discharge can change the
  result a lot. Where `Vm9999` is between 0.7 and 1 over a wide area, repeat the computation over the range of the root strength
  and read the results together. Close to that line the share of the trees that remain also changes with the grid spacing, and which
  trees stay cannot be predicted (on the protected floor of the
  [tsunami_treeloss example](../../../examples/tsunami_treeloss/en/README.md) 56, 32 and 26 % remain on grids of 10, 5 and
  2.5 m).
- **Whether the floor is scoured decides how trees fall in a weak flow.** A tree scoured by half of its root depth falls at half
  the moment. With the drag of the trees but without the turbulence of the stem wakes (`fn_vegturb`) the floor of the
  forest is hardly scoured, and too few trees are lost.
- **If the floor is scoured, the duration of the strong flow also decides the result.** The scour grows with time, so a low
  wave that lasts long enough also topples the trees. On the floor of bare sand of the same example half of the
  trees were lost after 10 minutes with an incoming wave of 5.9 m, and after 17 minutes with one of 5.1 m. Vary the duration
  as well as the height of the wave.
- **While the trees are falling, the flow is stronger downstream of the gaps**, because it gathers there. In the same example
  the flow behind the forest was locally faster for some minutes than without a forest. Look at the map, not at the mean, for
  the largest values behind the forest.
- **With both the root strength and the root depth given, the recorded cause is almost always overturning.** As the scour
  approaches the root depth the remaining root strength approaches 0, so the trees fall even in a weak flow before the bed is
  scoured down to the root depth. To see how much the scour matters, look at the difference from a run without `vl_droot` (a root
  strength that does not drop with the scour), not at the value of `lost_scour_m2`.
- **When estimating the effect of a forest, put the computation next to one in which the trees never fall.** The difference
  between a run with the loss of trees and one with `f_vegloss = 0` is the effect of losing them.

## Combinations and constraints

- The **drag of trees and forests** (`fn_vegdrag1`) is needed. The module works on the ENC grid only (the staggered grid
  stops at the start).
- The **scour** is the lowering of the ground by [Sediment and landform change](geomorph.md) or any other module; the cause is
  not distinguished. Without a sediment computation only overturning takes place. On a floor of bare sand use the module
  together with the [turbulence in the wakes of stems](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb). With `morfac`
  above 1 the time until the trees are washed out shrinks as well.
- With the **driftwood** module (`fn_driftwood`) give the standing wood (`fn_dwstock`) of the same forest. In managed cells the
  release rules of the driftwood module (`dw_wrec`, `dw_droot`) do not act; the conditions of this chapter are the only cause.
  In the other cells the rules of the driftwood module act as before, and the drag stays even after the wood is released.
  The capture of driftwood by forests or structures (`fn_dwtrap`) does not change when trees are lost.
- **Prescribed ground motion** (`fn_bedmotion`): in the subsidence or uplift of an earthquake the trees move with the ground, so
  it does not count as scour.
- Cells of the **sea mask** are not examined.
- The results are identical to the last bit for any number of MPI ranks and threads.

## Tests and examples

- [test/vegloss](../../../test/vegloss/en/README.md): compares where and when trees are lost with the formulas of the root depth,
  the root strength and the moment. It also examines the drag, the stem-wake turbulence and the handing over of the wood
  after the loss, the subsidence of the ground and the restart.
- [examples/tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md): an idealized two-dimensional computation of a
  tsunami that scours the floor of a coastal forest, topples its trees and carries them away. It varies the wave height, the
  state of the forest floor, the strength and depth of the roots, the remaining drag and the grid to show the range of the
  results.

## What it cannot do and the limits of accuracy

- **The formulas in the program are verified, but the way trees fall has not been compared with experiments or field data.** The
  accuracy of the two simplifications, a root strength that falls in proportion to the scour and the loss of all the trees of a
  cell at once, is not known.
- **Scatter among trees**: within a cell all trees have the same size and strength. A course in which only the strong trees
  remain, or in which trees fall one by one and open a path, cannot be represented below the size of a cell. A map of $`M_c`$
  that varies from cell to cell represents the scatter to some degree.
- **Local scour around the trunks** is not computed. Trees that fall because only their foot is deeply scoured are missed.
- **The binding of the soil by roots and undergrowth** is not included, nor is the change of the soil after the trees are lost.
  Represent a protected floor that is not scoured with a soil depth `sd` of 0.
- **Impact and buoyancy**: the force at the moment when the front of a tsunami or a bore hits, the force of driftwood or debris
  that hits the trees, and the buoyancy of the submerged soil and root plate are not included. If needed, lower $`M_c`$ to see
  their effect. In a [debris flow](geomorph.md) the depth of the mixture is used, but the density stays that of water, so the
  force is underestimated.
- **After the fall**: the direction of fallen trees, their piling up and their getting caught are not followed; the share $`r_b`$
  of the drag is simply taken to remain. Trees that have become driftwood do not knock down trees downstream.
- Trees felled by **wind** are outside the scope.

## References

[^edmaier11]: Edmaier, K., Burlando, P. and Perona, P. (2011): Mechanisms of vegetation uprooting by flow in alluvial non-cohesive sediment. *Hydrology and Earth System Sciences*, 15(5), 1615–1627. doi:10.5194/hess-15-1615-2011
[^caponi18]: Caponi, F. and Siviglia, A. (2018): Numerical modeling of plant root controls on gravel bed river morphodynamics. *Geophysical Research Letters*, 45(17), 9013–9023. doi:10.1029/2018GL078696
[^shokusei12]: River Environment Research Institute (2012): 河川植生管理論 (river vegetation management). Report No. 31. (In Japanese.) (Values of $`\alpha`$ from pull-down tests; the tests of the former Ministry of Construction are cited from this report.)
[^watanabe14]: Watanabe, K., Ebina, H., Furukawa, K., Horigome, H., Otsuki, K., Ueno, M., Miyashita, T. and Sakamoto, T. (2014): Relationship of coastal forest damage in the Sendai Plain caused by the 2011 off the pacific coast of Tohoku Earthquake Tsunami between depth of groundwater and tree size. *Journal of the Japanese Society of Coastal Forest*, 13(1), 7–14 (in Japanese). doi:10.60398/kaiganrin.13.1_7 (survey of the coastal forests of the Sendai Plain after the tsunami of 2011)
[^yumoto11]: Yumoto and Mori (Iwaki District Forest Office, Kanto Regional Forest Office): Report on the damage of coastal disaster-prevention forests by the Great East Japan Earthquake (abstract of a presentation, in Japanese; survey of the Osu national forest in Soma City in 2011). https://www.rinya.maff.go.jp/kanto/koho/event/pdf/kadai6.pdf
[^tanaka12]: Tanaka, N. (2012): Effectiveness and limitations of coastal forest in large tsunami: Conditions of Japanese pine trees on coastal sand dunes in tsunami caused by Great East Japan Earthquake. *Journal of Japan Society of Civil Engineers, Ser. B1 (Hydraulic Engineering)*, 68(4), II_7–II_15. doi:10.2208/jscejhe.68.II_7 (coastal forests of the Sendai Plain in 2011, drag coefficient of 0.2 for broken trees)
