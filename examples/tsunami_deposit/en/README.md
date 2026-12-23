# tsunami_deposit — An idealized coastal section where a tsunami erodes the beach and the seabed and leaves sand and mud on the plain, with and without a coastal levee and a coastal forest

English mirror of [examples/tsunami_deposit/README.md](../README.md).

This example computes a section one row wide from the open sea to the inland end of a plain. A tsunami about 7 m high at
the shoreline crosses a sandy coast and runs up the plain, carrying sand from the beach, the beach ridge and the seabed and
mud from the seabed offshore. Four conditions combine the presence and the absence of a coastal levee and a coastal forest,
and the amounts and the extents of the sand and the mud left on the plain are compared. The sand is bedload plus suspended
load, the mud is a water-quality substance (settling and wash-off), and both move in the same run.

It does not reproduce a real coast. The section and the tsunami are assumptions, chosen to be of the size of the plains
behind sandy beaches that the tsunami of the 2011 Tohoku earthquake inundated. Published data of the deposits at Odaka,
Minamisoma City, Fukushima (Mitra et al. 2024) are drawn in the figure to show the order of magnitude of the thickness.
Comparing the method with the measurements of a flume experiment is the task of
[tsunami_dune](../../tsunami_dune/en/README.md).

**Summary of the results**

- **On the coast without protection, sand is deposited up to 3 km inland.** The tsunami inundates 4.3 km, and leaves
  121 m³/m of sand in total on the plain (farther than 480 m from the shoreline). The mean thickness 0.5 to 2 km from the
  shoreline is about 6 cm. The sand comes from the beach and the beach ridge, not from the seabed.
- **The coastal levee reduces the sand on the plain to 18 %.** Although the tsunami overtops the levee (crest 6.2 m) by about
  2.5 m, the levee reduces the water entering the plain to a little over 20 %.
- **The coastal forest reduces the sand only if its floor is not eroded.** The forest (300 m wide) shortens the inundation by
  only 9 %, but it reduces the sand on the plain to 47 to 50 % if undergrowth and roots protect its floor. On a floor of bare
  sand the turbulence around the trunks erodes sand that is carried to the plain, and the sand on the plain is 75 to 110 %,
  hardly less than without the forest. A forest behind the levee also raises the 18 % of the levee alone to 28 % if its floor
  is bare sand.
- **The settings of the sand computation also spread the amounts by a factor of 3.5 and the ratios by a factor of 1.6 to 2.2.**
  Over three settings the sand on the unprotected coast ranges from 82 to 290 m³/m, and the ratio from 14 to 21 % for the
  levee, 38 to 64 % for the forest (with a floor that is not eroded) and 7 to 15 % for both.
- **The offshore mud is thin and does not reach the inundation limit.** The mud from the seabed is about 0.2 mm thick on
  the plain. The mud layer at Odaka (0.2 to 13.5 cm) is of another order. Most of the mud in the field is thought to be soil
  eroded from the land by the tsunami, which this computation does not include.

The levee does not break and the trees do not fall in this computation, so both effects are overestimated for a tsunami
that breaks them. [tsunami_treeloss](../../tsunami_treeloss/en/README.md) computes trees that fall and are carried away.

**Contents**

- [Section and tsunami](#section-and-tsunami)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Spread by the settings and sensitivity](#spread-by-the-settings-and-sensitivity)
- [Using it with other conditions](#using-it-with-other-conditions)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Section and tsunami

![Domain and initial water level, and the sand, the levee and the forest around the coast](figs/setup.svg)

Panel (a) shows the whole domain and the initial water level, and (b) the surroundings of the coast. x is the distance
from the shoreline, positive landward. Elevations are relative to the still water level.

| Part | Ground | Thickness of erodible sand |
|---|---|---|
| Offshore (x = −62 to −6 km) | flat seabed 30 m deep | 5 m |
| Offshore slope (−6 to 0 km) | slope 1/200 | 5 m |
| Beach (0 to 60 m) | elevation 0 → 3 m | 3 m |
| Beach ridge (60 to 180 m) | elevation 3 m, falling to 2 m on the landward side | 3 m |
| Sandy ground behind it (180 to 480 m) | elevation 2 → 1.5 m | 1 m |
| Plain (480 m to 6 km) | rising with a slope of 1/2000 from 1.5 m at x = 300 m | 0 (land without sand, such as paddy fields) |

- **Tsunami**: a hump of water 8 m high and 20.6 km long is placed offshore and released. It splits into two waves of half
  the height (4 m), one of which travels to the coast. It is a long wave whose surge lasts about 20 minutes. There is no
  leading drawdown and no following wave.
- **Offshore end**: the wave that travels offshore leaves through the west side (long-wave radiation condition). On a grid
  one row wide, however, that side reflects 40 % of the wave height
  ([hydraulics](../../../docs/en/users_guide/hydraulics.md#5-edge-boundaries)). The offshore end is therefore placed at x = −62 km, so
  that the reflected wave does not reach the coast within the 90 minutes of the run.
- **Coastal levee**: a wall with a crest elevation of 6.2 m stands at the top of the beach (x = 60 m; `fn_seaside` and
  `fn_seawall`). The flow over the crest follows the weir formula.
- **Coastal forest**: x = 150 to 450 m has a drag of the trees per unit volume of $`C_D a`$ = 0.025 1/m (`fn_vegdrag1`). The
  assumption corresponds to trunks 0.2 m in diameter, 0.1 trees per m² and a drag coefficient of 1.25. The trees are taken
  to be higher than the tsunami, so the flow never passes over the crowns. The base computation assumes a forest whose floor
  is protected by undergrowth and roots, so that the sand hardly moves, and leaves out the sand moved by the turbulence around
  the trunks. Runs with it are compared in
  [Spread by the settings and sensitivity](#spread-by-the-settings-and-sensitivity).

## Settings of the computation

The grid is one row wide with 20 m cells, the time step is 0.4 s and the run covers 90 minutes. Manning's n is 0.025 at sea
and 0.030 on land.

**Sand** (`&list_geomorph` in `param.txt`):

| Quantity | Value | Basis |
|---|---|---|
| Grain size | 0.2 mm | assumed fine beach sand |
| Settling velocity | 2.5 cm/s | Rubey's formula (`susp_wf = 0`) |
| Bedload | Ashida-Michiue formula, critical Shields number 0.05, correction for the bed slope | coefficients not calibrated |
| Pickup of suspended sand | Itakura-Kishi formula (`f_esform = 2`) | coefficients not calibrated |
| Grain roughness | 0.012 (`sed_rn`) | value for the friction of 0.2 mm grains ([sediment transport](../../../docs/en/users_guide/sediment.md)) |
| Settling coefficient | 1 (default; concentration uniform over the depth) | the `_beta` runs take it from the vertical profile of the concentration (`f_suspbeta = 1`) |

The flow roughness of 0.025 to 0.030 includes the resistance of ground irregularities and grass. Only the part acting on the
surface of the grains moves them, so the shear on the sand is computed with the grain roughness. Without this setting
(`_def`) more than twice as much sand moves.

**Mud** (`&list_wq`; one kind of flocculated cohesive mud):

| Quantity | Value | Basis |
|---|---|---|
| Initial amount | 5 kg/m² (seabed at x < −500 m) | assumption; 1 cm thick with a dry density of 500 kg/m³ |
| Settling velocity | 0.5 mm/s (`wq_vs = 43.2` m/day) | assumed for flocculated mud |
| Shear stress at the start of motion | 1.0 N/m² (`wq_wash_tauc`) | middle of the typical 0.1 to 5 N/m² of unconsolidated mud (Winterwerp et al. 2012) |
| Erosion coefficient M | 1×10⁻⁴ kg/m²/s (`wq_wash_kf = 2e-5`) | middle of the typical 0.01 to 0.5×10⁻³ kg/m²/s of the same paper |

The wash-off rate is $`k_f\,B\,(\tau/\tau_c - 1)`$ (B is the mud on the bed). While the mud keeps its initial amount this
equals the erosion formula of cohesive mud $`E = M(\tau/\tau_c - 1)`$ with $`M = k_f B`$. As the mud decreases the rate
decreases in proportion ([water quality](../../../docs/en/users_guide/wq_models.md)).

The cases combine four conditions of the coast and three sand settings.

| Condition of the coast | Name | Sand setting | Suffix |
|---|---|---|---|
| No protection | `none` | base (grain roughness 0.012, settling coefficient 1) | none |
| Coastal levee | `levee` | base + settling coefficient from the vertical profile | `_beta` |
| Coastal forest | `forest` | defaults (surface roughness, settling coefficient 1) | `_def` |
| Levee + forest | `both` | | |

## How to run

```bash
cd examples/tsunami_deposit
make                # links to the executables, inputs and settings
make -j4 run        # 4 conditions of the coast x 3 sand settings (12 cases)
make -j4 sens       # sensitivity (19 cases)
make figs           # figures (Japanese and English) and tables
```

The grid is one row wide, so each case runs on one thread and `-j` cases run side by side. On a computer with four cores
and four cases side by side, `make run` takes about 10 minutes and `make sens` about 25 minutes (17 of them for the four
cases on the 10 m grid). For a single case use `./encflow param.txt` (no protection) or, for example,
`./encflow param_both.txt`. `make figs` needs numpy and matplotlib.

## Results

### Flow

![Maximum water level and velocity, and depth and velocity on the plain over time](figs/flow.svg)

| Condition | Maximum level at the shoreline (m) | Arrival at x = 600 m (min) | Maximum depth at x = 600 m (m) | Maximum velocity there (m/s) | Inundation distance (km) |
|---|---:|---:|---:|---:|---:|
| No protection | 7.5 | 14.8 | 4.0 | 4.8 | 4.3 |
| Levee | 8.7 | 16.4 | 1.8 | 3.2 | 2.7 |
| Forest | 7.8 | 15.3 | 3.4 | 4.0 | 3.9 |
| Levee + forest | 8.7 | 16.9 | 1.8 | 2.8 | 2.7 |

- The **levee** raises the water level in front of it by 1.3 m and lets only the flow 2.5 m deep above the crest pass. The
  water passing x = 600 m inland is 1,150 m³/m against 4,920 m³/m without protection. The levee also stops the return flow,
  so about 1 m of water stays on the plain.
- The **forest** raises the level in front of the trees and reduces the depth and the velocity on the plain by about 15 %.
  The water passing x = 600 m inland is 3,680 m³/m (75 % of that without protection), and the inundation distance is 9 %
  shorter.
- Behind the levee, the forest reduces the velocity on the plain by another 13 % but does not change the inundation
  distance.

### Deposited sand

![Thickness of the deposited sand, and mud from the seabed left on land](figs/deposits.svg)

Panel (a) is the thickness of the sand (logarithmic axis). The ground seaward of the dotted line (x = 480 m) is sandy from
the beginning.

| Condition | Sand on the plain (m³/m) | Relative to no protection | Mean thickness (cm) 0.5–1 / 1–2 / 2–3 km | Limit of 5 mm (km) | Ratio to the inundation distance |
|---|---:|---:|---|---:|---:|
| No protection | 121 | 100 % | 5.5 / 6.0 / 2.9 | 3.3 | 0.77 |
| Levee | 21 | 18 % | 2.9 / 0.6 / 0 | 1.5 | 0.55 |
| Forest | 57 | 47 % | 2.3 / 3.1 / 1.3 | 2.8 | 0.72 |
| Levee + forest | 12 | 10 % | 1.4 / 0.5 / 0 | 1.4 | 0.53 |

The amounts are bulk volumes including the pores, per metre of coast.

- **The sand ends before the inundation limit.** Without protection it reaches 77 % of the inundation distance. Abe et al.
  (2012) report for the Sendai Plain in 2011 that the sand of 5 mm or more ended within 3 km (57 to 76 %) on the transects
  where the inundation distance exceeded 2.5 km.
- **The forest reduces the sand more than the water.** When the velocity drops, the pickup drops more. The erosion of the
  beach ridge in front of the trees also decreases (figure below). Kusumoto et al. (2020) report for a computation of the
  Sendai Plain in 2011 that the forest reduced the volumes of deposition and erosion of fine to medium sand to 57 to 83 %
  of those without it. The 47 % of this example is a stronger effect.

### Where the sand comes from

![Net change of the sand in each part of the section](figs/budget.svg)

Positive values are net deposition and negative values net erosion.

- **Without protection**, the ground from the beach to the sandy ground behind the ridge loses 167 m³/m (up to 1.6 m of
  erosion). Sand equal to three quarters of it settles on the plain and the rest returns to the sea with the backflow. The
  seabed gains sand on balance. The deposits on the Sendai Plain within about 1 km of the shoreline are also attributed
  mostly to the erosion of the beach and the dunes (Szczuciński et al. 2012).
- **With the levee**, the ridge on its landward side is eroded by 0.25 m at most and sand accumulates on the beach on the
  seaward side. Landward of the levee, 31 m³/m of sand is deposited on the plain and the sandy ground together: 19 m³/m comes
  from the eroded ridge behind the levee and 12 m³/m was carried over the levee from the seaward side.
- **With the forest**, the beach and the ridge lose 59 m³/m, against 157 m³/m without protection. The sandy ground in and
  around the trees gains slightly.

### Sand and mud at the front of the tsunami

![Concentration of suspended sand and mud on land over time](figs/xt.webp)

The horizontal axis is the distance, the vertical axis the time, and the black line the edge of the water. The sand (top
row) gathers just behind the front of the tsunami and advances inland with it. The maximum concentration is about 3 % by
volume. When the flow weakens at 25 to 35 minutes, the sand settles all the way inland at about the same time. The dense
band around the shoreline is sand eroded by the return flow.

The mud (bottom row) lags behind the edge of the water. The water that was at the coast at first contains no mud, and the
water with mud picked up offshore (x < −500 m) comes after it.

### Mud

| Condition | Mud left on land (kg/m) | Mean thickness (mm) 0–1 / 1–2 / 2–3 km |
|---|---:|---|
| No protection | 152 | 0.17 / 0.11 / 0.02 |
| Levee | 23 | 0.05 / 0 / 0 |
| Forest | 150 | 0.20 / 0.09 / 0.005 |
| Levee + forest | 23 | 0.05 / 0 / 0 |

The thickness is converted with an assumed dry density of 500 kg/m³.

- The amount of mud follows the amount of sea water that enters the land. The levee reduces it to 15 % and the forest hardly
  changes it.
- **This computation cannot explain the mud layers in the field.** The mud layer at Odaka is 0.2 to 13.5 cm thick (Mitra et
  al. 2024). On the Sendai Plain most of the mud is reported to come from soil such as paddy soil eroded by the tsunami, with
  few marine diatoms (Szczuciński et al. 2012; Takashimizu et al. 2012). To add the soil of the land as a source of mud, give
  amounts on the plain as well in the map of `fn_wq_bd0`.

### Comparison with the deposits of 2011

The crosses in panel (a) of the figure of the deposits are the sand thicknesses at 23 points at Odaka. Their total for x >
480 m is 91 m³/m, of the same order as the 121 m³/m of the computation without protection. The limit of 5 mm is at 2.5 km,
0.87 times the inundation distance of 2.8 km.

This comparison only confirms the order of magnitude. The tsunami at Odaka is estimated to have been faster than in this
example, and most of the levees were destroyed or damaged (Mitra et al. 2024). The terrain and the grain size also differ, so
agreement or disagreement cannot be used to choose the settings of the computation.

## Spread by the settings and sensitivity

![Sand on the plain and its ratio for the three sand settings](figs/settings.svg)

| Sand setting | Sand on the plain (m³/m) none / levee / forest / both | Relative to no protection (%) levee / forest / both |
|---|---|---|
| Base (grain roughness) | 121 / 21 / 57 / 12 | 18 / 47 / 10 |
| `_beta` (base + settling coefficient from the vertical profile) | 82 / 11 / 32 / 6 | 14 / 38 / 7 |
| `_def` (defaults) | 290 / 62 / 185 / 45 | 21 / 64 / 15 |

- **The settings decide the amounts.** Using the grain roughness or not changes them by a factor of 2.4, and the settling
  coefficient by a factor of 1.5. In the comparison with the flume experiment
  ([tsunami_dune](../../tsunami_dune/en/README.md)) the sand carried inland also differs by a factor of 4 to 5 between the
  choices of the pickup formula and the settling coefficient, and none of them can be called the right one.
- **The order of the ratios does not depend on the settings.** To judge the effect of a levee or a forest, use the ratio
  within one setting rather than the amounts. The ratios have a spread too (38 to 64 % for the forest), so read them from
  runs with several sand settings side by side.

**The floor of the coastal forest**: with the shear that the turbulence around the trunks adds to the sand
([turbulence in the wakes of stems](../../../docs/en/users_guide/sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb),
`fn_vegturb`, coefficient $`c_t`$ = 0.0042), the result depends strongly on how well the floor is protected (hollow symbols in the
figure). The ratio is relative to the run without protection with the same sand setting.

| Forest floor | Case | Sand on the plain (m³/m) | Ratio | Deepest erosion in the forest, without the cells at its ends (m) |
|---|---|---:|---:|---:|
| without the turbulence (base) | `forest` | 57 | 47 % | 0.03 |
| with the turbulence, floor not eroded | `forest_turb_floor` | 60 | 50 % | 0 |
| with the turbulence, floor of bare sand | `forest_turb` | 134 | 110 % | 0.41 |
| same, coefficient of the turbulence one third | `forest_turb3` | 91 | 75 % | 0.18 |
| same, sand setting `_beta` | `forest_beta_turb` | 83 | 101 % | 0.36 |
| same, sand setting `_def` | `forest_def_turb` | 217 | 75 % | 0.97 |
| levee + forest, floor of bare sand | `both_turb` | 34 | 28 % | 0.22 |

- **A forest floor of bare sand becomes a new source of the sand on the plain.** 67 m³/m of sand leaves the forest, and a mean
  of 12 cm settles just landward of it (0.5 to 1 km; 5.5 cm without protection). Farther than 2 km inland the deposit is half
  of that without protection, because the flow is weaker.
- **The same happens in a forest behind the levee.** The 18 % of the levee alone rises to 28 % if the floor is bare sand.
- **A real coastal forest lies between the two.** This example has no method to compute how well undergrowth, litter and roots
  protect the sand, so compute both the protected floor and the bare sand and read the results as a range.

The next table lists runs that each change one of the other items (`make sens`). The ratio is relative to the sand on the
plain without protection (121 m³/m).

| Changed item | Cases | Sand on the plain (m³/m) | Ratio |
|---|---|---:|---:|
| Crest of the levee 6.2 m → 5.2 / 7.2 m | `levee_h52`, `levee_h72` | 42 / 7 | 34 % / 6 % (18 % with 6.2 m) |
| Width of the forest 300 m → 150 / 600 m | `forest_w150`, `forest_w600` | 80 / 41 | 66 % / 33 % (47 % with 300 m) |
| Drag of the forest $`C_D a`$ 0.025 1/m → 0.0125 / 0.05 1/m | `forest_n05`, `forest_n2` | 77 / 37 | 64 % / 30 % (47 % with 0.025) |
| Grain size 0.2 mm → 0.3 mm (no protection) | `none_g03` | 63 | 52 % |
| Grid 20 m → 10 m (4 conditions) | `none_dx10` and others | 121 / 21 / 57 / 12 | 100 / 18 / 47 / 10 % |

- **The effect of the levee depends strongly on the crest height.** The sand on the plain doubles when the crest is 1 m
  lower and falls to one third when it is 1 m higher. The height of the tsunami is uncertain too, so read the result from
  runs with several differences between the crest and the tsunami.
- **The effect of the forest depends on the product of its width and the density of the trees.** Halving the width or the
  density gives nearly the same ratio, 66 % and 64 %. Doubling them gives 33 % and 30 %. The ratio falls in the 57 to 83 %
  of Kusumoto et al. (2020) when one of the two is halved.
- **With a grain size of 0.3 mm the amount of sand is halved.** The sand settles faster, and the limit of 5 mm also moves
  from 3.3 km to 2.8 km.
- **The amount of mud follows the erosion coefficient M.** With M at 1/10 the mud left on land is 17 kg/m, and with M five
  times as large it is 573 kg/m (152 kg/m in the base setting; `none_mlo`, `none_mhi`). Even then the thickest place has
  only 0.8 mm, less than the mud layer at Odaka (2 mm or more).
- **The 10 m grid changes the sand on the plain by only 1 %.** With a time step of 0.1 s instead of 0.4 s, the sand on
  the plain and the water that stays behind the levee also change by less than 1 % in the case with the levee (a trial).

## Using it with other conditions

- For a **real section**, make `z.txt` (ground elevation), `sd.txt` (thickness of erodible sand) and `rn.txt` (roughness)
  from surveys and maps. A section one row wide does not include spreading along the coast or flow gathering in valleys and
  channels. For coasts with bays or river mouths use a two-dimensional grid (the same settings with a larger `ny` and
  two-dimensional maps).
- If the **waveform of the tsunami** is known, give the offshore level as a time series at cells with a prescribed level
  (`&list_bound_stage`) instead of the hump of water. These cells also reflect the waves that return from the coast, so place
  them so far away that the run ends before the reflected waves reach the coast, or use the boundary of a
  [nested grid](../../../docs/en/users_guide/nest.md) (`nest_bc = 3`), which lets the returning waves pass
  ([limits of the boundary conditions](../../../docs/en/users_guide/boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- To consider the **failure of the levee**, compare with the run without it and treat the difference as the range of the
  result.
- The **value for the forest** follows from the product of the trunk diameter, the number of trees and the drag coefficient
  ([geographic information](../../../docs/en/users_guide/geoinfo.md#drag-of-trees-and-forests)). If the forest floor is bare
  sand, give `fn_vegturb` as well, as in `forest_turb`. To see whether the trees fall, use the
  [loss of trees by scour and overturning](../../../docs/en/users_guide/vegloss.md) (`fn_vegloss`).

## What this model cannot represent and the limits of accuracy

- **The levee does not break.** Scour of its landward toe by the overtopping flow is not included either. For a tsunami that
  breaks the levee the effect is smaller than in this computation.
- **Only suspended sand is carried over the levee.** The bedload, which moves along the ground, stops at the face of the levee
  ([geographic information](../../../docs/en/users_guide/geoinfo.md#seawall)). Sand that piles up in front of the levee into a
  ramp to the crest and passes over it is not represented. In this example the sand deposited on the beach in front of the
  levee is 10 cm thick on average (24 cm with `_def`) and does not reach the crest, which is 3.7 m above the ground. Even in a
  computation that lets the bedload pass the face of the levee, the sand on the plain differs by 0.02 % or less.
- **The velocity is too small in the two cells next to the levee.** On a grid one row wide the discharge over the levee agrees
  with the formula, but the velocity in the cells on both sides of the levee is 0.5 to 0.6 of that on a grid without diagonal
  edges (`p_diagratio = 0`; trial in a flat channel). The erosion at the landward toe of the levee is therefore too shallow
  (1 cm with the base setting, 35 cm with `_def`). With `f_wall_length = 0` of `&list_enc`, which on this grid leaves the
  discharge over the levee unchanged, the velocity is right and the erosion of the toe becomes 11 cm and 65 cm. The sand on
  the plain differs by 2 % or less.
- **The ratio for the forest depends on whether its floor is eroded.** The formula for the turbulence in the wakes of the trunks
  was made from flume experiments with arrays of cylinders (Tanino and Nepf 2008; converted into a shear by Tseng and Tinoco
  2021). In this forest it makes the shear on the sand, with the base setting, 4 to 6 times as large at depths of 1 to 5 m. It
  has not been tested on a floor with undergrowth, litter and roots, and the computation does not tell how well the sand is
  protected. Do not apply the ratio of 47 % to a coast whose forest floor is bare sand.
- **None of the runs leaves a thick layer of sand inside the forest.** On a transect of the Sendai Plain in 2011 the deposit
  was thickest in the coastal forest, with about 30 cm of sand (Richmond et al. 2012). In this example the mean inside the forest
  is a deposit of 1 to 3 cm in the base computation and, in the opposite direction, an erosion of 24 cm for the bare sand with
  the turbulence of the trunks. The terrain and the tsunami differ, so the two cannot be compared directly, but neither the
  tendency nor the order of magnitude agrees.
- **The trees do not fall, and they are not washed away when the forest floor is scoured.** The binding of sand by roots is
  not included either. The largest moment at the foot of one tree ($`\frac{1}{4}\rho C_D d\,U^2 h^2`$, with d the trunk diameter)
  is 13 kN·m at the seaward end and 9 kN·m at the landward end of the forest without the levee, and 2 kN·m behind the levee. A
  tree with a diameter of 20 cm is uprooted at 31 kN·m on average and 10 kN·m as the lower bound of pull-down tests (River
  Environment Research Institute 2012). An average tree remains, and trees with shallow roots would fall in the seaward half of
  the forest. Scour of the floor also weakens the support of the roots; with `_def` the seaward end of the forest is scoured by
  about 1 m. [tsunami_treeloss](../../tsunami_treeloss/en/README.md) computes trees that fall and are carried away, and how this
  changes the flow.
- **The amount of sand changes several-fold with the settings.** When you use absolute values, give the spread of runs with
  different sand settings as well.
- **A single grain size**: fining toward the land and graded bedding do not appear.
- **Mud and sand move independently.** Mud covering and protecting sand, and sand moving less easily when mixed with mud, are
  not included. The soil of the land is not eroded.
- **The changed terrain affects the following waves**, but this example has only one wave. With successive waves as in 2011,
  the deposits are eroded again.
- **Uniform along the coast**: flow concentrating at gaps of the levee or in channels cannot be represented.

## Source and terms of use of the data

`data_odaka/odaka_thickness.csv` contains the distances from the shoreline and the sums of the volumes of the six grain-size
classes (thicknesses) copied from `odaka_increased_class_edit3.csv` of Mitra, Naruse and Abe (2021) (Zenodo,
doi:10.5281/zenodo.4764153). The data are published under the MIT License (`data_odaka/LICENSE_odaka.txt`). The distances and
the inundation limit (2,818 m) are the values of the paper (CC BY 4.0).

## References

- Mitra, R., Naruse, H. and Abe, T. (2024): Understanding flow characteristics from tsunami deposits at Odaka, Joban
  Coast, using a deep neural network (DNN) inverse model, *Natural Hazards and Earth System Sciences*, 24, 429–444.
  doi:[10.5194/nhess-24-429-2024](https://doi.org/10.5194/nhess-24-429-2024)
- Mitra, R., Naruse, H. and Abe, T. (2021): Odaka_DNN_inverse_2011_tsunami, Zenodo.
  doi:[10.5281/zenodo.4764153](https://doi.org/10.5281/zenodo.4764153)
- Abe, T., Goto, K. and Sugawara, D. (2012): Relationship between the maximum extent of tsunami sand and the inundation
  limit of the 2011 Tohoku-oki tsunami on the Sendai Plain, Japan, *Sedimentary Geology*, 282, 142–150.
  doi:[10.1016/j.sedgeo.2012.05.004](https://doi.org/10.1016/j.sedgeo.2012.05.004)
- River Environment Research Institute (2012): 河川植生管理論 (river vegetation management), Report No. 31, pp. 52, 61–62
  (in Japanese).
- Kusumoto, S., Imai, K., Gusman, A. R. and Satake, K. (2020): Reduction effect of tsunami sediment transport by a
  coastal forest: Numerical simulation of the 2011 Tohoku tsunami on the Sendai Plain, Japan, *Sedimentary Geology*, 407,
  105740. doi:[10.1016/j.sedgeo.2020.105740](https://doi.org/10.1016/j.sedgeo.2020.105740)
- Richmond, B., Szczuciński, W., Chagué-Goff, C., Goto, K., Sugawara, D., Witter, R., Tappin, D. R., Jaffe, B., Fujino,
  S., Nishimura, Y. and Goff, J. (2012): Erosion, deposition and landscape change on the Sendai coastal plain, Japan,
  resulting from the March 11, 2011 Tohoku-oki tsunami, *Sedimentary Geology*, 282, 27–39.
  doi:[10.1016/j.sedgeo.2012.08.005](https://doi.org/10.1016/j.sedgeo.2012.08.005) (checked in the abstract)
- Szczuciński, W., Kokociński, M., Rzeszewski, M., Chagué-Goff, C., Cachão, M., Goto, K. and Sugawara, D. (2012):
  Sediment sources and sedimentation processes of 2011 Tohoku-oki tsunami deposits on the Sendai Plain, Japan — Insights
  from diatoms, nannoliths and grain size distribution, *Sedimentary Geology*, 282, 40–56.
  doi:[10.1016/j.sedgeo.2012.07.019](https://doi.org/10.1016/j.sedgeo.2012.07.019)
- Takashimizu, Y., Urabe, A., Suzuki, K. and Sato, Y. (2012): Deposition by the 2011 Tohoku-oki tsunami on coastal
  lowland controlled by beach ridges near Sendai, Japan, *Sedimentary Geology*, 282, 124–141.
  doi:[10.1016/j.sedgeo.2012.07.004](https://doi.org/10.1016/j.sedgeo.2012.07.004)
- Tanino, Y. and Nepf, H. M. (2008): Lateral dispersion in random cylinder arrays at high Reynolds number, *Journal of
  Fluid Mechanics*, 600, 339–371. (Quoted from Tseng and Tinoco 2021)
- Tseng, C.-Y. and Tinoco, R. O. (2021): A two-layer turbulence-based model to predict suspended sediment concentration in
  flows with aquatic vegetation, *Geophysical Research Letters*, 48(3), e2020GL091255.
  doi:[10.1029/2020GL091255](https://doi.org/10.1029/2020GL091255)
- Winterwerp, J. C., van Kesteren, W. G. M., van Prooijen, B. and Jacobs, W. (2012): A conceptual framework for shear
  flow–induced erosion of soft cohesive sediment beds, *Journal of Geophysical Research*, 117, C10020.
  doi:[10.1029/2012JC008072](https://doi.org/10.1029/2012JC008072)

## Related documents

- [Applications of sediment and terrain change](../../../docs/en/users_guide/geomorph_applications.md) (how to set up a
  computation of tsunami deposits)
- [Sediment transport](../../../docs/en/users_guide/sediment.md) (the grain roughness `sed_rn` and the settling coefficient
  `f_suspbeta`)
- [Water quality](../../../docs/en/users_guide/wq_models.md) (settling and wash-off)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) (coastal levees, drag of trees and forests)
- [tsunami_dune](../../tsunami_dune/en/README.md) (comparison with a large-flume experiment of a coast with a dune)
- [tsunami_harbor](../../tsunami_harbor/en/README.md) (flume experiment of a tsunami in a harbor and the bed changes)
- [tsunami_treeloss](../../tsunami_treeloss/en/README.md) (a tsunami overturns the trees of a coastal forest and washes them away)
- [tsunami_mangrove](../../tsunami_mangrove/en/README.md) (a coastal forest weakening a tsunami)
