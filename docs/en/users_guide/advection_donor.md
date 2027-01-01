# One-cell-wide channels and the upwind donors of the advection term (f_advection_donor)

> English mirror of docs/users_guide/advection_donor.md. The Japanese file is the master copy.

[Advection schemes](advection.md) | [Shallow water chapter](swflow.md) | [User's guide index](../users_guide.md)

This page explains the artificial braking that occurs when a narrow channel (about one cell wide) flows on a
two-dimensional grid and the upwind value of the advection term lands on a thin film on the bank, and the countermeasure
(`f_advection_donor` of `&list_enc`). The equations and the control volumes of the advection term are in
[Advection schemes §4](advection.md#4-schemes-2-and-3-momentum-conservative-form); the records of the design and the
numerical experiments (for developers) are in docs/developer.md §102 (in Japanese).

**Key points**

- When slow water really mixes into the main flow, the main flow slows down (confluences, lateral inflow, water
  returning from an inundated valley floor). This is physical braking, and the advection term represents it.
- Where a channel bends relative to the grid, the link from which the upstream velocity is read can land on a thin film
  on the bank that carries almost no water. Without a countermeasure, that slow velocity is applied to the whole
  discharge of the main flow and becomes a deceleration that does not happen in reality (a brake that exists only in the
  computation; §2, §3).
- The default `f_advection_donor = 4` stacks two rules on the upwind donor of a flow-direction face. Both are ENCflow's
  own rules, and neither uses a channel mask.
  - Treat a donor that is thin and carries almost no water (a film on the bank) as neutral (weight $`w_3`$). This is
    the rule that `f_advection_donor = 3` uses alone; below it is called "the rule of 3". It is explained in §4 of this
    page, together with the part that makes the dry test of lateral faces continuous.
  - Use the velocity of a donor that is deep but hardly flowing (a shelf onto which channel water has spilled, a pool at
    the corner of a bend) only for the share of the flow it represents
    → [Advection schemes §4.4.2](advection.md#442-flow-direction-face-weight-of-the-donor-f_advection_donor--4)
- The settings that reproduce results computed with the defaults of earlier versions (0 and 3) are in the tables of
  [Advection schemes §8.2](advection.md#82-values-that-reproduce-results-of-earlier-versions) and
  [§9](advection.md#9-changes-that-altered-results-for-comparing-with-earlier-versions).

**Contents**

1. [Scope of this page -- why narrow channels are a problem](#1-scope-of-this-page----why-narrow-channels-are-a-problem)
2. [Physical and artificial braking](#2-physical-and-artificial-braking)
3. [Jumps at the wet/dry switch](#3-jumps-at-the-wetdry-switch)
4. [The rule that treats thin donors as neutral (the rule of 3; the base of the default 4)](#4-the-rule-that-treats-thin-donors-as-neutral-the-rule-of-3-the-base-of-the-default-4)
5. [Example: the Chichibu catchment (200 m grid)](#5-example-the-chichibu-catchment-200-m-grid)
6. [How it is verified](#6-how-it-is-verified)
7. [Usage and limits](#7-usage-and-limits)
- [Related documents](#related-documents)

## 1. Scope of this page -- why narrow channels are a problem

- The discretization of the advection term uses the velocities of nearby edges on the upstream side of the flow (upwind
  values). When a channel runs straight along the grid, the upstream edges are inside the channel too. When a channel
  bends or runs obliquely to the grid (a staircase on the raster), an upstream edge can land on the bank.
- Without a countermeasure, the resolution of the channel as seen by the advection term is not the resolution of the
  terrain data (one cell) but the size of the range from which the advection term reads values (the stencil: 5 edges
  along the flow and 3 rows across). This is because the momentum budget of a one-cell-wide channel gets mixed with the
  flow of the bank cells in that range.
- On a fine grid that represents the channel width with many cells, the places where an upstream edge lands on the bank
  become relatively fewer and the effect becomes smaller. It decreases only slowly, however. In the check with straight
  channels oblique to the grid (§6), when a 100 m wide channel at 22.5° is represented with 1, 2 and 4 cells, the excess
  depth due to banks wetted by rain is 20, 17 and 11 % with 0 (no countermeasure).
- This problem is not limited to the eight neighbours of the ENC grid. On four-neighbour structured grids and on
  unstructured grids it can arise in the same form as long as the advection term uses the velocities of nearby edges or
  cells (a general argument; not checked for individual models).

Instead of coupling a separate one-dimensional channel model, ENCflow runs a one-cell-wide channel as it is in the
two-dimensional computation with the advection term ([ENC grid](encgrid.md)). It therefore has mechanisms that reflect
in the advection term from which cell to which cell water actually flows within the stencil.

- Walls and dry cells supply no momentum
  ([Advection schemes §4.4.1](advection.md#441-cells-that-supply-no-momentum-and-edges-without-an-advection-term)).
- The flux through a lateral face is counted with the discharges of the links that actually cross the face
  ([Advection schemes §4.2](advection.md#42-control-volume-and-faces)).
- The rules for the upwind donor of flow-direction faces (this page and
  [Advection schemes §4.4.2](advection.md#442-flow-direction-face-weight-of-the-donor-f_advection_donor--4)) and for the
  water entering lateral faces from the side
  ([Advection schemes §4.4.4](advection.md#444-lateral-face-water-entering-from-the-side-f_advection_lateral--2)).
- The transfer of blocked openings and the adjustment of the conveyance of one-cell-wide channels
  ([Passage-width adjustment](passage_width.md)).

With these, the computation gets close to one that uses the resolution of the terrain data as fully as possible. Some
artificial braking, however, has not been removed (§7).

## 2. Physical and artificial braking

The advection term (momentum-conservative form;
[Advection schemes §4](advection.md#4-schemes-2-and-3-momentum-conservative-form)) takes a strip-shaped control volume
around edge e and counts the momentum carried by the water that enters and leaves through its faces. If the velocity of
the water entering through a face (the upwind value) is slower than the edge's own velocity $`u_e`$, the flow at e slows
down.

**Physical braking.** When slow water really enters the main flow -- the water of a tributary (which has almost no
momentum in the direction of the main river) mixes in at a confluence, rain on a hillslope enters from the side, water on
an inundated valley floor or a floodplain returns to the main flow -- the main flow slows down. This is momentum
conservation itself, and the advection term of ENCflow includes it (the depth of a channel with lateral inflow is 0.998
to 1.000 times the theory of spatially varied flow; [test/bendloss](../../../test/bendloss/en/README.md)). The momentum
exchanged by turbulent shear at the boundary of a compound section without water entering or leaving belongs to the
diffusion term, not the advection term (`f_diffusion_term`; disabled by default; [Diffusion term](diffusion.md)).

**Artificial braking.** Figure 1 (a) shows a one-cell-wide channel running obliquely to the grid (a staircase on the
raster).

- The mass flux $`q_c`$ through the upstream face c of the control volume of edge e (between cells c and n) is counted
  as all the water entering cell c. Most of it is the main flow entering from the cell at the lower left through a
  diagonal link.
- The velocity that this water carries (the upwind value) is taken from the velocity $`u_m`$ of the upstream link
  B → c on line k, which has the same direction as e.
- At a corner of the staircase B is a bank cell, and the slow velocity (almost 0) of the thin film left after the rain
  is applied to the whole discharge of the main flow. Although almost no water enters from B, the main flow is braked
  strongly. It is a brake that exists only in the computation, with no exchange of water.

![Momentum budget of a narrow channel](../../figs/advection_donor_cells_en.svg)

**Figure 1:** (a) A film on the bank becomes the donor on line k (artificial braking). (b) B at the same position holds
deep valley-floor water that really flows into c (physical braking). The orange frame is the control volume of edge e,
the green mark is the velocity $`u_m`$ of the upstream link on line k, and the orange mark is the velocity $`u_e`$ of
the edge.

For a real-terrain example, see Chichibu in §5. At the entrance of a flat reach (a pond) created by depression filling,
a bank cell 27 m above the pond (keeping a 1–4 mm film after the rain) supplies the upwind value, and with 0 a
water-surface step of 1.16 m forms within one cell in the pond at 180 min (Figure 3 (b)).

## 3. Jumps at the wet/dry switch

- The film on the bank decreases slowly after the rain and at some point falls below the threshold depth dd (default
  1 mm). With 0 (no countermeasure), a film below dd is treated as "dry" and drops out of the donors; the brake is
  released at once and the water held back is let go. This is the jump on the recession limb of the hydrograph (on
  transect 4 of the 200 m grid of Chichibu in §5, +217 m³/s and +147 m³/s within 2 minutes at 275 and 285 min;
  Figure 3 (a)).
- The jumps are frequent in the recession because after the rain the films on the hillslopes and banks all decrease
  slowly together and fall below dd one after another in many places.
- Making dd smaller removes the jumps, but only delays the release to later in the computation; the brake stays (and so
  does the held-back peak; §5).
- This structure, in which the wet/dry test of thin water acts as a switch for the computation of the deep flow next to
  it, can arise in two-dimensional models in general where the wet/dry threshold enters the choice of the upwind value
  (a general argument; not checked for individual models).

## 4. The rule that treats thin donors as neutral (the rule of 3; the base of the default 4)

**Flow-direction faces.** For the upstream link on line k, two ratios are examined:

- the ratio of the discharge $`Q_k`$ that the link really carries into the face cell to the largest discharge
  $`Q_\mathrm{max}`$ among the links entering the face cell
- the ratio of the depth $`h_d`$ of the donor cell to the depth $`h_c`$ of the face cell

If either is ε (`p_adv_donor_eps`, default 0.1) or more, the upwind value $`\bar u_k`$ on line k is used as is, as a
real donor (the same value as 0). Only when both are below ε (the donor carries almost no water and is thin) is the
upwind value moved toward a neutral value.

```math
\bar u = u_e + w_3\,(\bar u_k - u_e),\qquad
w_3 = \min\left(1,\ \max\left(\frac{Q_k}{\varepsilon\,Q_\mathrm{max}},\ \frac{h_d}{\varepsilon\,h_c}\right)\right)
```

- $`w_3 = 0`$ is the neutral treatment that regards the entering water as moving at the same speed as the control
  volume; it neither decelerates nor accelerates. $`w_3`$ changes continuously with the discharge and the depth, so
  there is no jump at the moment of switching either.
- The neutral value is not the velocity of the water of other links itself (such as the velocity of the main flow
  entering through a diagonal link). The equation above is written as moving toward $`u_e`$, but with
  `f_advection_bend` 1 or 2 (default 2) the value is moved toward a value built from the path of the water that actually
  flows into the face cell (the same as $`u_e`$ when the depth does not change along the path; $`u_e`$ with 0)
  → [Advection schemes §4.4.3](advection.md#443-flow-direction-face-the-value-for-the-part-the-donor-does-not-represent-f_advection_bend--2)
- The default 4 uses this $`w_3`$ as part of the weights per inflowing flow of the face (such as the flow entering
  through orthogonal or backward links)
  → [Advection schemes §4.4.2](advection.md#442-flow-direction-face-weight-of-the-donor-f_advection_donor--4)

**Why the depth condition.** When judged by the discharge ratio alone, in the stagnant water of flat reaches created by
depression filling (deep but with little inflow), the ratio went back and forth across ε, the weight switched between
0 and 1, and the reach oscillated with a period of 2 to 3 minutes (a computation on the 100 m grid of Chichibu with
50 m wide subgrid channels). Deep stagnant water is treated as a real donor.

**Lateral faces.** The velocity of the water entering from the side is taken from the neighbouring parallel link. The
test of whether the cells at both ends of that link are wet (depth dd or more) is replaced by a weight min(1, h/dd) that
weakens the effect in proportion to the depth below dd ($`w_\mathrm{dry}`$ of
[Advection schemes §4.4.4](advection.md#444-lateral-face-water-entering-from-the-side-f_advection_lateral--2)). With 0
the weight jumps from 1 to 0 at the moment the film falls below dd; with 3 and 4 the link drops out gradually as the
film thins. For depths of dd or more the value is the same as with 0.

![The tests of 3 and 4](../../figs/advection_donor_rule_en.svg)

**Figure 2:** (a) The weight $`w_3`$ of a flow-direction face. The closer to white, the more the value is moved toward
neutral; outside the blue line (either ratio ε or more) the upwind value on line k is used as is. (b) The weight of the
parallel link on a lateral face. The dashed line is 0 (switching from 1 to 0 at dd), and the solid line is 3 and 4.

The test is not "channel or not" but "carries water or is deep", so no channel mask is used. As in Figure 1 (b), water
on a valley floor or a floodplain remains a real donor if it is deep or really flows in. The method is ENCflow's
**own** (developer.md §102, in Japanese).

## 5. Example: the Chichibu catchment (200 m grid)

- **Setting.** Take Step 3 of the [Chichibu tutorial](../../../tutorials/chichibu/en/README.md) (the Chichibu
  catchment of the upper Arakawa, 200 m grid, rain with a total of 100 mm (peak 200 mm/h, 1 hour), no losses), and
  replace the ground elevation with the depression-filled elevation (`Chichibu_200m_filled.tif`) and the roughness of
  the channels with 0.02. The flat reaches created by depression filling make the effect of the films on the banks
  clearly visible.
- **Sets compared.** Figure 3 and the first five rows of the table below use, apart from what the table states, the
  default set of earlier versions for the other switches of the advection term (`f_advection_bend = 1`,
  `f_advection_lateral = 1`, `f_dry_head_cap = 3`) (with 0, the value 1 of `f_advection_lateral` is also treated like 0).
  The last row uses the four values of the default (`f_advection_donor = 4`, `f_advection_bend = 2`,
  `f_advection_lateral = 2`, `f_dry_head_cap = 4`).

![Difference between 0 and 3 in Chichibu](../../figs/advection_donor_chichibu_en.svg)

**Figure 3:** (a) Hydrograph at transect 4 (the main river near the catchment outlet). (b) Water level of the main river
near the entrance of a flat reach (a pond) created by depression filling, just upstream of transect 4. Both use the
default set of earlier versions for the other switches of the advection term.

| Computation | Peak at transect 4 |
|---|---|
| 0 | 5,437 m³/s (178 min) |
| 0, dd and dv at 1/10 (0.0001 m) | 5,264 m³/s (177 min) |
| 3 | 6,960 m³/s (142 min) |
| 3 with `f_advection_lateral = 0` | 6,339 m³/s (154 min) |
| 0 and 3 with `f_advection_bend = 0` | 5,439 and 6,876 m³/s (178 and 140 min) |
| Default (4, 2, 2, 4) | 6,908 m³/s (140 min) |

- **0.** Jumps appear on the recession limb at 275 and 285 min. At the pond entrance the film on the bank (1.9 mm at
  180 min) becomes the donor on line k and creates a water-surface step of 1.16 m in the pond that holds the water back.
  After the film falls below dd (0.9 mm at 300 min) the step is released. The moment of release is the jump at 275 min.
  With dd and dv at 1/10 the jumps do not appear, but the holding back remains.
- **3.** There are no jumps, and no step forms. Because the artificial braking along the main river is removed, the peak
  is 28 % larger and 36 min earlier than with 0 (+26 % on the 100 m grid;
  [test/chichibu](../../../test/chichibu/en/README.md)). The difference in the peak when dd is made 1/10 is under
  1 m³/s, against 173 m³/s with 0. Halving the time step from 6 s to 3 s leaves the peak the same within 0.1 %.
- **Breakdown.** The difference between 0 and 3 also contains the share by which `f_advection_lateral = 1`, which acts
  only with 3, removes the lateral-face braking due to wet banks. Even with 3 and `f_advection_lateral = 0`, the peak is
  17 % larger and 24 min earlier than with 0. The share of `f_advection_bend` is small: with `f_advection_bend = 0` for
  both, 3 is 26 % larger than 0.
- **Default.** The peak is 0.7 % smaller and 2 min earlier than with the set of 3 (transects 1 to 3 differ by 0.9 % or
  less). The difference in the peak when dd is made 1/10 is under 1 m³/s, and with a time step of 3 s it is within
  0.1 %.

To reproduce, in `param_step3.txt` of tutorials/chichibu change `fn_z` to `"Chichibu_200m_filled.tif"` and `rn0_rw` to
0.02, and add `fn_enc = "-"` to `&list_sysparam`.

- For the computations of Figure 3, add the following `&list_enc` (for 3, set `f_advection_donor = 3`).
- For the default, do not add `&list_enc`.
- For the dd comparison, also add `dd = 0.0001` and `dv = 0.0001` to `&list_sysparam`.

```
&list_enc
  f_advection_donor = 0      ! 3 for the computation of 3
  f_advection_bend = 1       ! these three lines: the default set of earlier versions
  f_advection_lateral = 1
  f_dry_head_cap = 3
/
```

This catchment has no comparison with observations, and whether the results of 3 or of the default are closer to
reality has not been checked. What is removed is the type of braking known to be artificial in checks with a correct
answer (§6).

## 6. How it is verified

- **A check with a correct answer ([test/wetbank](../../../test/wetbank/en/README.md)).** The banks of straight
  channels oblique to the grid (one-cell-wide staircases on the raster) are wetted by rain. Physically, rain falling on
  the banks only slightly increases the discharge of the channel, and the depth of the channel should change only by
  that amount. The excess depth E after subtracting the increase due to the rain inflow (theory 0) is 0.2 % for every
  configuration in the channel along the grid. In the oblique channels it is 10 to 51 % with 0, 2 to 13 % with 4 and
  `f_advection_lateral = 0`, and 0.5 to 2.0 % with the default (Figure 4). In every geometry the default is the same as
  0 or closer to the theory than 0.
- **Checks that physical braking remains.** The channel with lateral inflow (0.998 to 1.000 times the theory of
  spatially varied flow), the bend and the zigzag channels of [test/bendloss](../../../test/bendloss/en/README.md), and
  [test/dambreak](../../../test/dambreak/en/README.md) (Stoker's analytic solution of a dam break). Wet fronts and
  donors in the main flow carry water or are deep, so the rule of 3 uses the same value as 0. The errors of the bore
  position and of the depth of the intermediate state in dambreak are +1.23 % and −1.45 % with the default, and +1.25 %
  and −1.45 % with 0 (other switches at their defaults).
- **Other checks.** test/sublattice, test/uniflow, test/inflowadv, test/dbonset and test/sedfeed pass with the default.
- **Parallel.** The serial and MPI (np = 1, 2, 4) results agree bit for bit.
- **Real terrain.** On the 200, 100 and 50 m grids of Chichibu it has been confirmed that the rule of 3 removes the
  jumps on the recession limb and makes the results almost independent of dd (§5; the dd dependence with the four values
  of the default has been checked on the 200 m grid).

![Results of test/wetbank](../../figs/advection_donor_wetbank_en.svg)

**Figure 4:** The excess depth E of test/wetbank. The five groups on the left vary the orientation of the
one-cell-wide channel; the four on the right vary the grid spacing and the number of cells representing the channel.
The three bars are 0, 4 with `f_advection_lateral = 0`, and the default (4, 2, 2, 4); in all of them
`f_advection_bend` and `f_dry_head_cap` are at their defaults.

## 7. Usage and limits

**Usage**

- **The default works as is.** No setting is needed. The threshold `p_adv_donor_eps` (default 0.1) is empirical. With
  the four values of the default, the peak at transect 4 in the setting of §5 becomes 0.3 % smaller with 0.05 and 0.5 %
  larger with 0.2 (transects 1 to 3 within 0.6 %). Values outside 0.05 to 0.2 have not been checked.
- **Reproducing results of earlier versions.** Results computed with the defaults of earlier versions (0 and 3),
  including cases whose roughness was calibrated in that version, are reproduced by setting that version's set of four
  switches together in `&list_enc` (restoring only one gives a combination that is not meant to be used). The sets are
  in the table of [Advection schemes §9](advection.md#9-changes-that-altered-results-for-comparing-with-earlier-versions).
- **Faster flow.** Compared with 0, flood waves become faster and larger, and the Courant number rises too. A time step
  that ran to the end with 0 may need to be lowered (in a computation on the 200 m grid of Chichibu with 50 m wide
  subgrid channels, changing 0 to 3 needed dt 6 s → 4 s). Check Cn_max on the screen.
- **Computing time.** Compared with 0, the default set of earlier versions (3, 1, 1, 3) takes about 30 % longer (200 m
  grid of Chichibu), and the default takes a further 1.3 to 1.6 times that in computations with rain (it changes with
  the computation and the number of threads) → [Advection schemes §4.4.5](advection.md#445-limits-of-the-default-rules)

**Limits**

- **Lateral-face braking is handled by `f_advection_lateral`.** On lateral faces the rule of 3 changes only the weight
  of films thinner than dd. The default `f_advection_lateral = 2` separates the artificial braking, in which the slow
  velocity of a bank wetted by a film of dd or more is applied to the water entering from the side, from the physical
  braking, in which momentum is diluted at a confluence
  → [Advection schemes §4.4.4](advection.md#444-lateral-face-water-entering-from-the-side-f_advection_lateral--2).
  With `f_advection_donor = 0`, `f_advection_lateral` is also treated like 0, and the depths of oblique channels and
  ponds and the water level upstream of a confluence change with how wet the banks are (rain or not, dd)
  ([test/wetbank](../../../test/wetbank/en/README.md), [test/tjunction](../../../test/tjunction/en/README.md)).
- **Limits that remain with the default.** Backwater by corner cells remains, there is no coefficient to match bend
  losses, and the backwater of a right-angle junction is smaller than the momentum theory and depends on the grid
  orientation → [Advection schemes §4.4.5](advection.md#445-limits-of-the-default-rules)
- **Films thinner than dd are also counted according to their thickness.** Therefore, in bent channels whose banks are
  wetted by rain, the water level of the bend cells changes slightly from 0. In the polyline channel of test/bendloss
  with 2 mm/h of rain on the floodplain, comparing 0 and 3 with `f_advection_bend = 1`, `f_advection_lateral = 0` and
  `f_dry_head_cap = 2`, bend 1 goes from 1.46 to 1.64 m and bends 2–4 from 1.73 to 1.65 m (0 with dd divided by 10
  gives 2.02 m; the mean depth of the reach does not change; developer.md §110.20, in Japanese).
- **Wobbles caused by the terrain.** In flat reaches created by depression filling and in subgrid channels narrower than
  the cell, small wobbles due to hydraulic jumps and seiches can appear. Some appear with 0 too, and some become more
  visible through the small dissipation of the rule of 3. The cause is the terrain, not the wet/dry switch, so treat the
  terrain first
  (["Conditioning the bed elevation" in the Chichibu tutorial](../../../tutorials/chichibu/en/README.md#conditioning-the-bed-elevation)).
- **Faces where it does not apply.** The rules of 3 and 4 are not applied to the boundary faces of lateral Neumann
  sides (the same value as 0; [Advection schemes §4.4.5](advection.md#445-limits-of-the-default-rules)). The
  local-inertia setting (`f_govequation = 1`) has no advection term, so it is not affected.
- **Removed values.** 1 (donors limited to channel cells on edges between channel cells) and 2 (an average weighted by
  the discharges of all inflow links) are removed values; setting them stops the run. Most of the effect of 1 is
  contained in the rule of 3, and 2 had the side effect of carrying the momentum of passing flow into other places
  (developer.md §102, in Japanese).

## Related documents

- [Advection schemes](advection.md) -- control volumes and face fluxes (§4), the default rules for donors and lateral
  faces (§4.4), reproducing earlier versions (§8.2, §9)
- [Passage-width adjustment](passage_width.md) -- conveyance of one-cell-wide channels
- [ENC grid](encgrid.md)
- Checks: [test/wetbank](../../../test/wetbank/en/README.md),
  [test/bendloss](../../../test/bendloss/en/README.md),
  [test/tjunction](../../../test/tjunction/en/README.md),
  [test/chichibu](../../../test/chichibu/en/README.md)
- docs/developer.md §102 (records of the design, prototypes and verification of the rule of 3), §110, §113 and §114
  (the lateral-face rules and the four values of the default) (in Japanese)

## References

- Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative
  scheme for every Froude number in rapidly varied shallow water flows.
  *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (Basis of the
  momentum-conservative advection term; the treatment of the upwind donors is
  ENCflow's own.)
