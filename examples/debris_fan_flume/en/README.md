# debris_fan_flume — A fan built by a debris flow of mixed-size sediment and its erosion by clear water (a flume experiment)

> English mirror of examples/debris_fan_flume/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This example computes the flume experiment of Takahashi, Nakagawa and Yamashiki (1991). Water supplied to an
18° flume erodes a bed of mixed-size sediment and becomes a debris flow, which builds a fan on a 5° board
attached to the flume outlet (the formation stage). Clear water is then run from the flume for 10 minutes and
erodes the fan (the erosion stage).

It uses the combination of ENCflow's debris-flow model (`f_debris`) and mixed grain sizes (`f_bedmix`). In
the combination the solids of the flow are carried as one column per size class, and the composition of
what is exchanged with the bed is tracked. The debris-flow formulas themselves keep a single representative
grain size, and by default the exchange with the bed does not select grain sizes. The erosion by the
debris-flow law alone can be limited, with the selector `f_dbsel`, to the size classes the flow can move
([the mass-flow page](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
The aim of the example is to show, next to a published experiment, what this combination can compute and
what it cannot.

**Summary of the results**

- **Formation stage**: the discharge at the flume outlet (2.1 to 2.9 L/s as 4 s means, 3.5 to 4.9 times the
  water supply) and the solids concentration (0.47) fall within the range of the experiment. The length of
  the fan (85 cm) is also close to the experiment. The fan is wider than in the experiment (half-width 50 cm
  against 38 cm) and its apex is too thick (9 cm against 5 to 6 cm).
- **In the formation stage the mixed-size and the single-size runs are almost the same.** The exchange of a
  debris flow does not select grain sizes, so the deposit of the fan has the composition of the material
  everywhere (mean 3.0 mm). The grain-size distribution inside the deposit of the experiment (coarse grains
  in the lower part, large stones at the front) cannot be represented.
- **In the erosion stage the result depends strongly on which formula carries the sediment, and neither
  choice matches the experiment.**
  - With the debris-flow laws left on, the channel is cut down to the surface of the board (the base) in 5 to
    7 minutes. This is the same for mixed sizes and for a single size (the erosion by the debris-flow laws
    does not select grain sizes and is not restrained by a surface that has become coarse). The computation
    of the paper (a single mean grain size) is also cut down to the base, and the authors name this as a
    point that does not match the experiment.
  - After switching to a configuration without debris flow and computing with bed load alone, only a channel
    5 to 10 cm wide cuts the rise at the apex, the erosion is weak (in 10 minutes 3 % of the fan with mixed
    sizes and 8 % with a single size), and the fan is not cut as in the experiment. In this configuration the
    effect of mixed grain sizes appears: the surface of the eroded cells coarsens to a mean of 5.4 mm, the
    fines are carried out of the fan and deposited there (mean 1.6 mm), and the eroded volume is 0.39 times
    that of the single size.
  - With the debris-flow laws left on and the erosion limited to the movable classes (`f_dbsel` = 1, 2), the
    surface coarsens (mean 5.5 mm), the erosion is restrained and the base is not exposed. It is restrained
    too much, however. The volume of the thick part of the fan (above a thickness of 2 cm) decreases by
    1.9 L in the reading of the experiment's figure, but only by 0.7 L with `f_dbsel = 2`, and it increases by
    0.4 L with `f_dbsel = 1` (a decrease of 1.8 L without the selection). The flow over the fan (mean flow
    depth about 2 mm) is shallower than the coarse classes (4.5 and 8 mm), so the flow-depth criterion treats
    them as immobile.
- The erosion of the experiment (channels form, the base is not exposed, the fan extends about 30 cm
  downstream) lies between these runs.

**Contents**

- [The experiment](#the-experiment)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent, and limits of accuracy](#what-this-model-cannot-represent-and-limits-of-accuracy)
- [Related documents](#related-documents)

## The experiment

The experiment is that of §3 of Takahashi, Nakagawa and Yamashiki (1991)[^tny91]. The flume and the material
are those of experiment 2 of the preceding paper (Takahashi, Nakagawa and Harada 1990[^tnh90]).

- **Flume**: rectangular section, 10 cm wide, slope 18°. A 3 m reach, 5.5 to 8.5 m from the downstream end,
  is covered with 10 cm of the material and saturated with water.
- **Formation**: 600 cc/s of water is supplied from upstream for 20 seconds and generates a debris flow. It
  runs out onto a flat board attached to the downstream end of the flume (longitudinal slope 5°; the
  material is glued to its surface as roughness) and builds a fan.
- **Erosion**: after the fan has formed, clear water at 300 cc/s is run from the flume for 10 minutes.
- **Material**: a mixture of five silica sands; mean grain size 3.04 mm, maximum 11 mm, √(d84/d16) = 6.12.
- **Measurements**: time series of the discharge, the solids concentration and the mean grain size at the
  downstream end of the flume (six repetitions), contours of the fan thickness, vertical distributions of
  the mean grain size inside the deposit (nine points), and contours of the thickness 0, 2 and 10 minutes
  into the erosion.

The paper has no tables; the values this example compares with are read from the figures of the published
version (a scan). The readings are approximate, with an uncertainty of about ±5 cm in lengths and about
±0.3 L/s in discharges (the values are collected at the head of `plot_results.py`).

## Settings of the computation

![Setup](figs/setup.webp)

(a) Long profile along the flume axis. (b) Plan around the flume outlet (5 cm grid). (c) Grain sizes of the
material (the five classes of the runs and the mean grain size used in the single-size runs).

- **Domain and grid**: 10 m × 1.4 m, grid spacing 5 cm (as in the paper's fan computation; 200 × 28 cells),
  time step 0.004 s. x is the horizontal distance down the flume, and the flume outlet is at x = 8.3 m.
  Lengths along the slope are converted to horizontal distances (times cos 18° in the flume). The flume is
  two cells wide and the cells outside its width are outside the domain (side walls).
- **Sediment reach**: soil thickness (vertical) 10.5 cm = 10 cm normal to the bed. The rest of the flume bed
  and the board are rigid and cannot be eroded (sediment deposited on them can).
- **Board**: 1.7 m long in the flow direction, 1.4 m wide, free outflow on three sides.
- **Debris flow**: the stony type of Takahashi and Nakagawa (1991) (`f_dbed = 3`, `f_dbres = 3`). The
  representative grain size 3.04 mm, the internal friction angle 35° (tanφ = 0.70), the concentration of the
  deposit 0.65 and the erosion coefficient of a saturated bed δe = 0.0007 are the values of the paper. The 5°
  of the board is in the range of the bedload-like collective flow (`f_dbimm = 1`). The material is saturated
  (`f_dbwet = 1`, `db_satbed = 1`).
- **Mixed grain sizes**: five classes of 0.17, 0.55, 1.4, 4.5 and 8.0 mm (fractions 0.18, 0.17, 0.22, 0.25,
  0.18; mean 3.0 mm), exchange-layer thickness 8 mm. Bed load uses the Ashida–Michiue formula with the
  modified Egiazaroff hiding function; its direction includes the bed-slope term (`fluv_slope = 1`).
- **Erosion stage**: the state at the end of the formation stage is the initial condition
  (`f_state_restore = 2`). The bed-load-only cases restore it into a configuration without debris flow; the
  solids left in the flow are then deposited on the bed in place with their composition.
- **Selector that limits the erosion to the movable classes** (`f_dbsel`; the default 0 does not select
  grain sizes): where the flow-surface slope exceeds 0.03 (the slope of the board is 0.087 and that of the
  flume 0.32), only the classes whose grain size is not larger than the flow depth are eroded; at or below
  0.03, only the classes above the critical shear stress of the bed load. With K3 the sum of the surface
  fractions of the movable classes, `1` multiplies the erosion rate of each class by K3 (as printed in the
  equations of the original papers[^tinis00][^tnsk01]; the lowering of the bed is multiplied by K3²), and
  `2` leaves the erosion rate of each class unchanged (the lowering of the bed is multiplied by K3).

The following values are not given in the paper and were chosen for this example.

- **Size of the board** (1.7 m × 1.4 m), larger than the area shown in the figures of the experiment and of
  the computation.
- **Upstream end of the flume**: the bed upstream of the sediment reach is a rigid floor at the level of the
  sediment surface (so that the supplied water does not fall over a step).
- **Roughness**: Manning's n = 0.018 (a guide value for a roughness of 3 mm grains), uniform over the rigid
  flume bed and the board.
- **Size classes**: the grain sizes were read from the five steps of the grain-size curve of the preceding
  paper (its Fig. 10), and the fractions were chosen so that the mean grain size is close to 3.04 mm.
- **Deposition coefficient**: `db_deltd = 0.5`. ENCflow's deposition formula has the form of Takahashi and
  Nakagawa (1991, Shin-Sabo)[^tn91], which differs from eq. (17) of the paper (Annuals; δd = 1.0, p = 2/3).
  Between 0.05 and 1 the discharge at the outlet and the shape of the fan hardly change ("Sensitivity"
  below).

Eleven cases are computed. `param.txt` (case `form`) is the annotated template, and `make_init.py` writes
`param_<case>.txt` of the other cases by replacing lines.

| Stage | Case | Content | Computed time |
|---|---|---|---|
| Formation | `form` | mixed sizes (5 classes) | 40 s (water for 20 s) |
| | `form_single` | single size 3.04 mm | 40 s |
| | `form_dx25` | mixed sizes, 2.5 cm grid | 40 s |
| | `form_sel1`, `form_sel2` | mixed sizes, erosion limited to the movable classes (`f_dbsel` = 1, 2) | 40 s |
| Erosion | `ero` | continues `form`; mixed sizes, bed load only (restored into a configuration without debris flow) | 10 min |
| | `ero_single` | continues `form_single`; single size, bed load only | 10 min |
| | `ero_debris` | continues `form`; mixed sizes, debris-flow laws left on | 10 min |
| | `ero_debris_single` | continues `form_single`; single size, debris-flow laws left on | 10 min |
| | `ero_sel1`, `ero_sel2` | continue `form`; mixed sizes, debris-flow laws left on, erosion limited to the movable classes (`f_dbsel` = 1, 2) | 10 min |

## How to run

```bash
cd examples/debris_fan_flume
make                     # links, and the inputs and settings of all cases (make_init.py)
make run                 # computes the 11 cases in order (about 1 hour in total on one thread)
python3 plot_results.py  # the figures (figs/) and the tables (argument en writes the English versions to en/figs/; setup.webp can be drawn before the runs)
```

The six erosion cases read the saves of the formation cases (`save_form/`, `save_form_single/`), so the
formation cases are computed first (the order of `make run`). For a single case, `./encflow param.txt` (case
`form`).

## Results

### Formation: discharge and solids concentration at the flume outlet

![Discharge and solids concentration at the flume outlet](figs/outlet.svg)

(a) Discharge at the flume outlet (water + sediment). Thick lines are 2 s moving means and the thin line is
the 0.1 s series of case `form`. Grey: range of the points of the six experiments; black lines: computation
of the paper (solid = mixture with grain-size sorting, dashed = uniform sand). (b) Volume concentration of
solids.

| | Front arrival (s) | Discharge 0–4 s | 4–8 s | 8–12 s (L/s) | Maximum of the 2 s mean (L/s) | Concentration | Solids through the outlet (L, solid) |
|---|---|---|---|---|---|---|---|
| `form` (mixed sizes) | 11.6 | 2.42 | 2.91 | 2.07 | 3.31 | 0.47 | 16.9 |
| `form_single` (single size) | 11.6 | 2.54 | 2.62 | 1.98 | 3.24 | 0.47 | 16.9 |
| `form_dx25` (2.5 cm grid) | 11.8 | 2.20 | 2.11 | 1.98 | 2.51 | 0.45 | 14.9 |
| `form_sel1` (`f_dbsel = 1`) | 11.6 | 2.47 | 2.83 | 1.99 | 3.19 | 0.46 | 17.2 |
| `form_sel2` (`f_dbsel = 2`) | 11.4 | 2.34 | 2.70 | 2.12 | 3.40 | 0.47 | 17.2 |
| Experiment (read from the figures) | — | 1.2–3.4 (range of the points, 0–12 s) | | | — | 0.40–0.50 | — |
| Computation of the paper (same) | — | mixture 2.4 → 1.6, uniform 1.6–1.8 | | | mixture 2.4 | 0.42–0.45 | — |

Times are counted from the arrival of the front at the outlet.

- The discharge is 3.5 to 4.9 times the water supply (0.6 L/s) and falls within the range of the
  experimental points. It is larger than the paper's computation for uniform sand (2.7 times) and close to
  that for the mixture (4 times), but for a different reason: in the paper's mixture computation the peak
  grows because large stones gather at the front. ENCflow has no such mechanism.
- The 0.1 s discharge pulsates between 0 and 10 L/s (the thin, steep flow breaks into a train of waves; the
  thin line in the figure). The comparison uses the 2 s mean.
- The solids concentration, 0.47, is within the range of the experiment. Of the material (19.5 L of solids),
  17 L pass the outlet within the 40 s.
- The difference between the mixed-size and the single-size runs is within the variation of the pulsation.
- Limiting the erosion to the movable classes (`form_sel1`, `form_sel2`) hardly changes the formation stage.
  The flow depth of the debris flow in the flume (a few centimetres) exceeds the coarsest class (8 mm), so
  almost all classes are movable. The shape of the fan is also nearly the same (deposit 21.9 and 22.3 L,
  maximum thickness 8.4 and 8.7 cm, length 80 cm, half-width 55 cm).

### Formation: shape of the fan

![Deposit thickness at the end of the formation stage](figs/fan.webp)

Deposit thickness at the end of the formation stage (40 s). The blue lines mark the downstream end of the
zero-thickness contour of the experiment (85 cm) and its largest half-width (38 cm). Right: thickness along
the axis.

| | Deposit (L, bulk) | Maximum thickness (cm) | Length (cm) | Half-width (cm) |
|---|---|---|---|---|
| `form` (mixed sizes) | 21.6 | 8.6 | 85 | 50 |
| `form_single` (single size) | 22.2 | 8.8 | 80 | 55 |
| `form_dx25` (2.5 cm grid) | 20.2 | 9.0 | 80 | 53 |
| Experiment (read from Fig. 8) | — | 5–6 | 85 | 38 |
| Computation of the paper (same) | — | 5–6 | 100 | 40 |

The length and the half-width are the distance to the downstream end of the 5 mm thickness contour and its
largest half-width.

- The length is close to the experiment, the width is 1.3 to 1.4 times and the apex thickness 1.4 to 1.8
  times that of the experiment. The computed fan piles up thickly in front of the outlet and also spreads
  sideways. In the experiment and in the paper's computation a rise (mound) forms a little downstream of the
  outlet.
- In the mixed-size run the surface mean grain size of the deposit is 2.96 to 3.00 mm everywhere on the fan
  (that of the material). In the experiment coarse grains lie in the lower part of the deposit, grains near
  the mean size in the upper part, and large stones gather along the front edge (Fig. 9 of the paper). This
  comes from grain-size sorting inside the flow and cannot be represented by this combination.
- With the 2.5 cm grid the apex is thicker still (9.0 cm) and the fan shorter (80 cm). A dependence on the
  grid remains.

### Erosion: clear water for 10 minutes

![Deposit thickness in the erosion stage](figs/erosion.webp)

Deposit thickness 0, 2 and 10 minutes after the clear water (300 cc/s) starts. Top = mixed sizes, bed load
only; middle = single size, bed load only; bottom = mixed sizes with the debris-flow laws left on.

![Time series of the erosion stage and the surface mean grain size](figs/armour.webp)

(a) Volume of the cells on the board that are lower than at the start. (b) Area stripped to the base (cells
that were at least 1 cm thick at the start and are thinner than 2 mm). (c) Surface mean grain size (solid =
eroded cells, dashed = new deposit outside the fan). (d) Surface mean grain size after 10 minutes in the
mixed-size, bed-load-only case.

| | Eroded volume (L) 2 min | 5 min | 10 min | Stripped area (cm²) 10 min | Thinnest point (cm) | Sediment left in the flume (L) 0 → 10 min |
|---|---|---|---|---|---|---|
| `ero` (mixed sizes, bed load only) | 0.01 | 0.14 | 0.72 | 0 | 1.95 | 6.9 → 1.1 |
| `ero_single` (single size, bed load only) | 0.01 | 0.56 | 1.84 | 0 | 1.44 | 6.3 → 0.0 |
| `ero_debris` (mixed sizes, debris-flow laws on) | 0.95 | 2.64 | 4.11 | 725 | 0 | 4.2 → 0.1 |
| `ero_debris_single` (single size, same) | 1.05 | 2.58 | 4.80 | 400 | 0 | 3.6 → 0.0 |

Volumes are bulk (including pores). "Thinnest point" is the minimum thickness after 10 minutes inside the
initial 2 cm thickness contour.

- **In the first minutes** the sediment left in the flume (3.6 to 6.9 L) is washed out and deposited on the
  apex. The paper also reports that in the first ten-odd seconds the sediment inside the flume flowed out and
  covered the fan. In the bed-load-only runs the apex rises to 11 to 12 cm within 2 to 3 minutes.
- **With the debris-flow laws left on** (bottom row): the clear water carries sediment while spreading
  thinly over the fan, and within 2 minutes a thin deposit reaches the end of the board (160 cm). After
  5 to 7 minutes a channel is cut down to the base along the axis, and after 10 minutes 400 to 725 cm² are
  exposed. The mixed-size fan is eroded about as much as the single-size one (4.1 and 4.8 L): the erosion by
  the debris-flow laws takes the top of the column without selecting grain sizes, so the change of the
  surface grain size does not act on it. In
  the paper's computation (a bed-load formula with a single mean grain size) the channel is also cut almost
  down to the base.
- **Bed load only** (top and middle rows): the erosion is weak, 0.7 L (mixed sizes) and 1.8 L (single size) in
  10 minutes, 3 and 8 % of the fan when the clear water starts (23 L). In both runs a channel 5 to 10 cm wide
  cuts the rise at the apex along the axis from the outlet, and the bed in front of the outlet is lowered by 7
  cm, but the base is not exposed (2.0 and 1.4 cm are left at the bottom of the channel). With a single size
  the sand cut out is deposited as a lobe in front of the channel, and the fan extends 35 cm farther
  downstream. With mixed sizes the channel ends 30 cm from the outlet; beyond it the water spreads over the
  fan, and fine sediment is deposited thinly outside the fan.
- **Effect of mixed grain sizes** (the bed-load-only case): the surface mean grain size of the eroded cells
  coarsens to 4.2 mm after 4 minutes and 5.4 mm after 10 minutes (at most 5.9 mm). The new deposit outside
  the fan has 1.6 mm. The sediment that left the board was 0.05 to 0.10 L (solid) of each of the three fine
  classes, 0.0001 L of the 4.5 mm class and none of the 8 mm class. The process in which fine grains leave and
  coarse grains stay (armouring) is computed, and it reduces the eroded volume to 0.39 times that of the single
  size.
- **Experiment** (Fig. 10 and the text of the paper): the channel divides at a central rise made of coarse
  material and forms an island, and the water runs mainly on one side. After about 6 minutes the island
  becomes indistinct, gentle erosion then proceeds over the whole central part, and the shape hardly changes
  any more. After 10 minutes the fan has extended about 30 cm downstream (the downstream end of the
  zero-thickness contour is near 115 cm). No exposure of the base is drawn. The authors attribute the
  excessive cutting of their computation to the fact that "in reality the erosion is restrained by the
  effect of mixed grain sizes" (our translation).

The experiment lies between the two pairs of runs. With the debris-flow laws left on the channel is cut down
to the base, and with bed load alone the fan is hardly eroded except for a narrow channel. In ENCflow's
default combination the transport by a sediment-laden flow on a gentle slope (the bedload-like collective
flow) is covered by the debris-flow laws and the transport by grain size (armouring) by the bed-load formula,
and the debris-flow laws do not select grain sizes. The selector that puts a grain-size criterion into the
erosion by the debris-flow law is `f_dbsel`, below.

### Erosion: limiting the erosion by the debris-flow law to the movable classes (f_dbsel)

![The erosion stage with f_dbsel, and the comparison with the reading of the experiment's Fig. 10](figs/select.webp)

Top: deposit thickness after 10 minutes of clear water with the debris-flow laws left on. (a) no selection
(`ero_debris`), (b) `f_dbsel = 1` (`ero_sel1`), (c) `f_dbsel = 2` (`ero_sel2`). Bottom: (d) the ratio of the
area at least that thick after 10 minutes to the area at the start (black: read from Fig. 10 of the
experiment), (e) the change in 10 minutes of the volume above a thickness of 2 cm, (f) the surface mean
grain size of `ero_sel1` after 10 minutes. The three cases start from the same fan (the end of `form`).

| | Eroded volume (L) at 2 min | 5 min | 10 min | Area stripped to the base (cm²) at 10 min | Surface mean grain size of the eroded cells (mm) at 10 min | Maximum thickness (cm) 0 → 10 min |
|---|---|---|---|---|---|---|
| `ero_debris` (no selection) | 0.95 | 2.64 | 4.11 | 725 | 3.6 | 8.6 → 7.5 |
| `ero_sel1` (`f_dbsel = 1`) | 0.19 | 0.43 | 0.90 | 0 | 5.6 | 8.6 → 8.1 |
| `ero_sel2` (`f_dbsel = 2`) | 0.47 | 0.93 | 1.58 | 0 | 5.5 | 8.6 → 7.8 |
| `ero` (bed load only) | 0.01 | 0.14 | 0.72 | 0 | 5.4 | 9.1 → 11.5 |

The areas inside the thickness contours were estimated from Fig. 10 of the experiment (the contours at 0 and
10 minutes) for comparison. The readings are rough, with an uncertainty of about ±15 %. The computed fan is
thicker and wider than the experiment from the start ("Shape of the fan" above), so what is compared is the
direction and the proportion of the change.

| | Area inside the edge of the deposit (cm²) 0 → 10 min | At least 2 cm thick | At least 4 cm thick | Volume above 2 cm (L) 0 → 10 min | Change (L) |
|---|---|---|---|---|---|
| Experiment (read from Fig. 10) | 6100 → 10500 | 2900 → 3100 | 1400 → 700 | 5.5 → 3.6 | −1.9 |
| `ero_debris` (no selection) | 7375 → 8375 | 3950 → 4050 | 1950 → 1550 | 8.9 → 7.1 | −1.8 |
| `ero_sel1` (`f_dbsel = 1`) | 7375 → 9600 | 3950 → 4875 | 1950 → 1925 | 8.9 → 9.3 | +0.4 |
| `ero_sel2` (`f_dbsel = 2`) | 7375 → 9075 | 3950 → 4525 | 1950 → 1650 | 8.9 → 8.2 | −0.7 |
| `ero` (bed load only) | 7500 → 8550 | 4100 → 4825 | 2100 → 2525 | 9.7 → 12.8 | +3.1 |

The "edge of the deposit" of the computation is the 5 mm thickness line. The initial values of the
bed-load-only case differ because the solids left in the flow are deposited in place when the state is
restored into the configuration without debris flow.

- **The base is no longer exposed.** Without the selection the channel is cut down to the base from 5 minutes
  on and 725 cm² are exposed at 10 minutes; with `f_dbsel` = 1 and 2 nothing is exposed. The surface of the
  eroded cells coarsens to a mean of 5.5 to 5.6 mm (maximum 6.9 to 7.2 mm), and the coarse classes (4.5 and 8
  mm) cover the surface where the water runs ((f)). The experiment does not show an exposed base either.
- **The erosion of the thick part of the fan is weaker than in the experiment.** The volume above a thickness
  of 2 cm decreases by 1.9 L in the experiment, but only by 0.7 L with `f_dbsel = 2`, and with `f_dbsel = 1`
  it increases by 0.4 L, because more sediment washed out of the flume settles there than is eroded (a
  decrease of 1.8 L without the selection). In the experiment the area at least 4 cm thick is halved; it is
  0.85 times with `f_dbsel = 2` and almost unchanged with `f_dbsel = 1`. The thin spreading of the fan
  downstream (the area inside the edge of the deposit) is 1.1 to 1.3 times in the three cases, less than the
  1.7 times of the experiment.
- **The reason it is too weak** is the flow-depth criterion. The flow depth over the fan is 1.5 to 1.9 mm
  on average (from the outputs every minute, the mean over the wet cells is 1.2 to 3.9 mm and the maximum 5 to
  17 mm), and in nine tenths of the wet cells the flow is shallower than the two coarse classes (4.5 and
  8 mm, 43 % of the material). There only the three fine classes are movable, and as the erosion proceeds
  the coarse classes increase at the surface and the erosion weakens. In the experiment the
  thick part of the fan was cut (Fig. 10), so the coarse grains were carried as well. The assumption that
  "the largest particle the flow can move has the same diameter as the flow depth" was used for computing
  the sediment runoff of river channels in a catchment[^tinis00][^tnsk01]; it is too severe for the flow
  over the fan of a flume experiment, which is only about as deep as the grains.
- **The difference between `f_dbsel` = 1 and 2**: with 1 the erosion in 10 minutes is smaller (0.90 against
  1.58 L), and more of the thick part of the fan remains. With 1 the lowering of the bed is proportional to
  the square of K3, so it restrains the erosion more strongly than 2 as the surface coarsens. 2 is the closer
  one to the experiment, and it is also the recommended form ([the mass-flow page](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
- **The difference from the bed-load-only run**: because the debris-flow laws are on, the sediment left in the
  flume is carried on instead of piling up at the apex (the maximum thickness does not grow; it grows to 11.5
  cm with bed load alone) and the fan spreads downstream. In this respect the run comes closer to the
  experiment.

In summary, `f_dbsel` corrects the point that "with the debris-flow laws left on the channel is cut down to
the base", but it does not reproduce the amount of erosion of this experiment. Without the selection the
decrease of the volume of the thick part is close to the experiment, but the channel is cut down to the
base.

### Sensitivity

Runs of the formation stage (single size, 5 cm grid) in which one setting at a time was changed (they are
not among the cases of `make_init.py`; they can be computed by changing the values in
`param_form_single.txt`).

| What was changed | Discharge 0–4, 4–8, 8–12 s (L/s) | Deposit (L) | Maximum thickness (cm) | Length (cm) | Half-width (cm) |
|---|---|---|---|---|---|
| base (`form_single`) | 2.54, 2.62, 1.98 | 22.2 | 8.8 | 80 | 55 |
| `db_deltd` = 0.05 | 2.51, 2.79, 2.03 | 21.8 | 8.5 | 80 | 55 |
| `db_deltd` = 1.0 | 2.55, 2.56, 1.97 | 21.9 | 8.7 | 80 | 55 |
| `db_immexp` = 1 | 2.64, 2.36, 2.00 | 21.7 | 8.7 | 80 | 50 |
| `rn0` = 0.010 | 2.33, 1.76, 2.12 | 20.3 | 7.6 | 85 | 50 |
| `rn0` = 0.025 | 3.23, 2.36, 1.18 | 23.0 | 8.9 | 80 | 55 |
| `db_delte` = 0.003 | 5.30, 1.79, 2.32 | 27.8 | 7.1 | 95 | 60 |

The deposition coefficient, the exponent of the resistance of the bedload-like collective flow and the
roughness hardly change the shape of the fan (the roughness changes the time course of the discharge a
little). With the erosion coefficient δe = 0.003 (the value the preceding paper used for the same material)
the debris flow develops faster and the discharge at the front more than doubles. That the apex is too
thick and the fan too wide does not change with any of these settings.

## What this model cannot represent, and limits of accuracy

- **Grain-size sorting inside the flow**: the gathering of large stones at the front and the grain-size
  distribution inside the deposit (Figs. 3 and 9 of the paper) cannot be represented. The composition of the
  solids of the flow is only carried passively; there is no vertical motion of grains within the flow depth.
- **The debris-flow formulas have one representative grain size**: the grain size in the formulas of
  resistance, erosion and deposition stays `db_d50` when the composition of the flow changes.
- **By default armouring does not restrain the erosion by the debris-flow laws**: to compute the coarsening
  by the flow of water after a debris flow, either restore the state into a configuration without debris
  flow and compute with bed load alone (`ero` in this example; the transport by a sediment-laden flow on a
  gentle slope is then not included), or limit the erosion by the debris-flow law to the movable classes
  (`f_dbsel`; `ero_sel1` and `ero_sel2` in this example).
- **`f_dbsel` underestimates the erosion by thin flows**: in a flow shallower than a grain size that class is
  treated as immobile. In the erosion stage of this example the volume of the thick part of the fan decreases
  0.4 times as much as in the experiment with `2` and does not decrease with `1`. The result also depends on
  the form of the criterion (1 or 2) and on the exchange-layer thickness.
- **The water is shallower than the grains**: in the erosion stage the flow on the board has a mean depth of
  1 to 2 mm over the wet cells and at most 0.4 to 1.7 cm (the grains are 3 mm on average and 8 mm in the largest
  class). This is outside the assumptions of the shallow-water equations and of the bed-load formulas.
- **Suspension of fines**: the 0.17 mm class is in reality carried in suspension. In this example it moves
  as bed load (the suspended load `f_suspend` is exclusive with debris flow).
- **Position of the channel**: the settings are symmetric about the axis, but the channel and the deposit in
  front of it shift to one side (growth from round-off differences). The paper also reports that the channel
  swung left and right and often ended up on one side. The side has no meaning.
- **Shape of the fan**: too wide, and too thick at the apex. This does not change with the 2.5 cm grid.
- **One substrate layer**: there is no vertical stratigraphy of the deposit. Deposited sediment is mixed
  uniformly with the substrate, leaving the thickness of the exchange layer.
- **Readings**: the values of the experiment and of the paper's computation are approximate readings from
  the figures, and the six experiments themselves scatter widely.

## References

[^tny91]: Takahashi, T., Nakagawa, H. and Yamashiki, Y. (1991): Formation and erosion of debris fan that is composed of sediment mixtures. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 34 B-2, 355–372 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72336> (Conditions of the experiment, §3.1 to 3.3; discharge and concentration at the flume outlet, Figs. 1 and 2; shape of the fan, Fig. 8; grain sizes inside the deposit, Fig. 9; experiment and computation of the erosion, Figs. 10 and 11. Checked against the text and figures of the published version.)
[^tnh90]: Takahashi, T., Nakagawa, H. and Harada, T. (1990): Prediction of debris flow generated by erosion of steep well-graded sediment mixture bed. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 33 B-2, 443–456 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72271> (Experiment 2 with the same flume and material = its Fig. 9 and the grain-size curve of its Fig. 10. Checked against the text and figures of the published version.)
[^tn91]: Takahashi, T. and Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. *J. Jpn. Soc. Erosion Control Eng.* (Shin-Sabo), 44(3), 12–19 (in Japanese). (The formulas of ENCflow's `f_dbed = 3` and `f_dbres = 3`.)
[^tinis00]: Takahashi, T., Inoue, M., Nakagawa, H. and Satofuka, Y. (2000): Prediction of sediment runoff from a mountain watershed. *Annual Journal of Hydraulic Engineering, JSCE*, 44, 717–722 (in Japanese). doi:10.2208/prohe.44.717 (Erosion rate by size class, eqs. (19) to (21). Checked against the published text.)
[^tnsk01]: Takahashi, T., Nakagawa, H., Satofuka, Y. and Kawaike, K. (2001): Flood and sediment disasters triggered by 1999 rainfall in Venezuela; A river restoration plan for an alluvial fan. *Journal of Natural Disaster Science*, 23(2), 65–82. <https://jsnds.sakura.ne.jp/jnds/23_2_2.pdf> (Flow regimes and the erosion rate by size class, eqs. (10) to (12) and (26). Checked against the published text.)

## Related documents

- [Slope failures and debris flows](../../../docs/en/users_guide/debris_flow.md) (primer: the concentration and speed of debris flows, and where they stop)
- [Debris flow, slope failure and the moving bed layer](../../../docs/en/users_guide/massflow.md) (coupling with mixed grain sizes, the Takahashi–Nakagawa laws)
- [Sediment transport](../../../docs/en/users_guide/sediment.md#mixed-grain-sizes-f_bedmix) (formulas and limits of mixed grain sizes)
- Verification [test/dbmix](../../../test/dbmix/en/README.md) (conservation in the combination, agreement with the single size, and the selector that limits the erosion to the movable classes)
- Examples [debris_fan](../../debris_fan/en/README.md) (a debris-flow fan at field scale; grid dependence) and
  [joganji_flume](../../joganji_flume/en/README.md) (mixed-size bed load against a movable-bed model experiment)
