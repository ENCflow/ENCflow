# test/tjunction — the depth just upstream of a T-junction of one-cell-wide channels and the one-dimensional momentum theory

> English mirror of test/tjunction/README.md. The Japanese file is the master copy.

[日本語](../README.md)

At a junction where a tributary of the same width enters a one-cell-wide main channel at a right angle, the depth in the
main channel one cell upstream of the junction (the backwater caused by the junction) is compared with the
one-dimensional momentum theory and with the lower bound for a junction that loses no energy. The test shows how much of
the loss needed to accelerate the tributary water in the direction of the main channel is counted by the
momentum-conservative advection term ([Advection schemes](../../../docs/en/users_guide/advection.md)). Six groups, made
of the junction shape (along the grid axes, rotated 45°) and the advection rules (`f_advection_lateral = 0`, `1`, and the
default combination of four values), are computed with three discharge ratios and with dry and wet banks.

With the default combination of four values, the backwater does not depend on the wetness of the banks (the difference
between wet and dry banks is at most 0.006 m), and the position p between the two theories is 0.47–0.57 for the junction
along the axes and 0.81–0.84 for the rotated junction (0.08–0.28 m shallower than the momentum theory).
`f_advection_lateral = 0` counts little loss with dry banks (p is 0.00–0.45 for the junction along the axes and
−0.01–0.00 for the rotated junction), and the difference from wet banks is 0.14–1.09 m.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans of the T-junctions of the two shapes](figs/setup.webp)

**Figure 1** Setup. (a) Junction along the grid axes (80 × 25 cells). The main channel flows east along row 13, and the
tributary flows south along column 40 and enters the main channel at the junction cell J = (40, 13). The blue frames are
the source cells at the upstream ends, the black dots the probes, the thick black line the transect 30 cells below the
junction, and the orange hatching the 5 bank cells where films are placed in the wet-bank configurations. (b) Junction
rotated 45° (100 × 100 cells). The main channel flows southeast along the diagonal, and the tributary flows along a
diagonal from the northeast to the junction cell J = (35, 35).

![Setup: edges around the junction and the control volume of the theory](figs/setup_junction.webp)

**Figure 2** Around the junction. (a), (b) Channel cells and the edges between them (lines joining cell centres). Orange
marks the edges from the last tributary cell to the main channel: one orthogonal and two diagonal for the junction along
the axes, and one normal to the main channel for the rotated junction. The hatched cells are the bank cells where the
configurations with wet banks place the film. (c) Control volume of the theory. The depth one
cell upstream of the junction, J−1, is solved from the computed depth two cells below the junction, J+2.

| Item | Value |
|---|---|
| Domain, grid | junction along the axes 80 × 25 cells, rotated junction 100 × 100 cells. Δx = Δy = 50 m |
| Topography | one-cell-wide main channel and tributary with a bed slope of 0.002. Outside the channels, banks 30 m above the bed (the water does not climb them) |
| Discharge | sources in the upstream end cells of the main channel and the tributary. Raised from 0 over 10 minutes, then constant. 1,000 m³/s below the junction in every configuration |
| Boundaries | the side at the downstream end of the main channel is a free outflow (the west side in the configurations mirrored east–west). The other sides are walls |
| Initial state | dry channels |
| Parameters | n = 0.03, dt = 1 s, the advection term is the default momentum-conservative form + MUSCL |
| Duration | 2 hours (30 minutes for the configurations with changed orientation) |
| Output | 17 probes (J−6 to J+6 on the main channel, 1–4 cells above the junction on the tributary) and the transect 30 cells below the junction every minute |

| Shape | Main channel and tributary | Cell spacing, passage width | Below the junction: unit-width discharge, normal depth, Froude number |
|---|---|---|---|
| Junction along the axes | the main channel flows east along row 13; the tributary flows toward it along rows 1–12 of column 40. The junction cell is (40, 13) | 50 m, 50 m | 20 m²/s, 4.75 m, 0.62 |
| Junction rotated 45° | the main channel follows the diagonal (k, k) toward increasing k; the tributary follows the diagonal (35 + m, 35 − m), m = 1–25, toward it. The junction cell is (35, 35) | 70.7 m, 35.4 m | 28.3 m²/s, 5.85 m, 0.64 |

The passage width of 35.4 m of the rotated junction is the width of a one-cell diagonal channel (the natural diagonal
width $`\Delta x\,\Delta y/\sqrt{\Delta x^2 + \Delta y^2}`$).

Configuration names are `<group prefix><discharge ratio>_<banks>`. The discharge ratios are `m800`, `m500` and `m200`
(main channel and tributary 800 and 200, 500 and 500, 200 and 800 m³/s), and the banks are `dry` (dry banks) and `wet`
(wet banks). The wet-bank configurations place sources of 0.05 m³/s each in 5 bank cells around the junction cell (the two
beside the mouth of the tributary and the three on the opposite bank of the main channel) to wet the banks with thin
films (0.03 % of the discharge).

| Group prefix | Shape | Advection rules | Checks |
|---|---|---|---|
| (none) | junction along the axes | `f_advection_lateral = 0` | 1–4 (5 and 6 recorded) |
| `l1_` | junction along the axes | `f_advection_lateral = 1` | 1–6, and 7 for the configurations with changed orientation |
| `c4_` | junction along the axes | combination of four values (default) | 1–6, and 7 for the configurations with changed orientation |
| `r_` | junction rotated 45° | `f_advection_lateral = 0` | 1–4 (5 and 6 recorded) |
| `rl1_` | junction rotated 45° | `f_advection_lateral = 1` | 1–6, and 7 for the configurations with changed orientation |
| `rc4_` | junction rotated 45° | combination of four values (default) | 1–6, and 7 for the configurations with changed orientation |

The combination of four values is `f_advection_donor = 4`, `f_advection_bend = 2`, `f_advection_lateral = 2`,
`f_dry_head_cap = 4`. The groups with `f_advection_lateral = 0` and `1` set the other three to `f_advection_donor = 3`,
`f_advection_bend = 1`, `f_dry_head_cap = 3`. Every group states all four switches (none depends on the defaults). In
addition, `l1_m500_wet`, `rl1_m500_wet`, `c4_m500_wet` and `rc4_m500_wet` are mirrored east–west (`_mx`), north–south
(`_my`) and both (`_xy`), and these 12 configurations are computed up to 30 minutes. There are 48 configurations in all.

## Theory

**The equations compared.** The depth $`h_1`$ of the main channel one cell upstream of the junction (J−1) is solved from
the computed depth $`h_3`$ two cells below the junction (J+2). For a rectangular section per unit width, with the water of
the tributary entering at a right angle carrying no momentum in the direction of the main channel, the momentum equation
is

```math
\frac{h_1^2}{2} + \frac{q_1^2}{g h_1} + \int_0^L (S_0 - S_f)\,h\,dx = \frac{h_3^2}{2} + \frac{q_3^2}{g h_3}
```

The $`h_1`$ solved from it is $`h_M`$ (the momentum theory). Applying the momentum equation to an open-channel junction
with the water entering from the side carrying no momentum in the direction of the main channel follows
Taylor[^taylor44] (experiments on a right-angle equal-width junction: Hsu et al.[^hsu98]). If the junction loses no
energy,

```math
h_1 + \frac{q_1^2}{2 g h_1^2} = h_3 + \frac{q_3^2}{2 g h_3^2} + h_f - S_0 L,
\qquad
h_f = \int_0^L S_f\,dx,
\qquad
S_f = \frac{n^2 q^2}{h^{10/3}}
```

and the $`h_1`$ solved from it is $`h_E`$ (the no-loss theory; a lower bound). Both take the subcritical root. The reach
is the 3 cells from J−1 to J+2 ($`L = 3\,\Delta s`$), and the integrals of the bed slope and friction use the trapezoidal
rule with the computed depths (means over the last 10 minutes) at J−1, J, J+1 and J+2. The unit-width discharge is
$`q_1`$ at J−1, $`(q_1 + q_3)/2`$ at the junction cell J, and $`q_3`$ at J+1 and J+2. Adding the bed slope and friction
terms over the junction reach and integrating them with the computed depths is a simplification of this test.

**The position between the theories.** Where the computed depth $`h`$ at J−1 lies between the two theories is expressed by

```math
p = \frac{h - h_E}{h_M - h_E}
```

$`p = 0`$ is a flow with no loss at the junction, and $`p = 1`$ the momentum theory.

**The junction on the grid, and the advection rules.** The eight-neighbour grid represents a right-angle junction by a set
of "orthogonal links + diagonal links" (Figure 2). The loss at the junction is set on the lateral faces of the advection
term (the faces through which water enters the line of an edge from the side) by how much the velocity $`\bar u_t`$ of
the water entering from the side is reduced from the edge velocity $`u_e`$
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4).

- `f_advection_lateral = 0` uses the velocity of the parallel link (the neighbouring edge parallel to the edge) and makes
  it neutral ($`\bar u_t = u_e`$) when both of its end cells are dry. With dry banks it counts no loss, and with wet banks
  it uses the slow velocity of the films on the banks.
- `f_advection_lateral = 1` does not let a parallel link with a film thin compared with the entering water represent it,
  and counts the part not represented by the deficit of the formula below for each entering link $`l`$.
- The combination of four values, in addition to 1, reduces the use of a parallel link whose discharge differs greatly from
  the source of the entering water, and applies the velocity of a deep, slow neighbouring cell only to the part of the flow
  its link represents.

```math
\bar u_l - u_e = -\,\omega_X\,(1 - \omega_o)\,(1 - \cos\theta_l)\,u_e
```

$`\theta_l`$ is the angle between the link and the edge: an orthogonal link has $`\cos\theta_l = 0`$ (no momentum in the
direction of the edge = Taylor's treatment), and a diagonal link crossing the face of an axis edge has 45°. $`\omega_X`$
and $`\omega_o`$ are the degrees to which the destination cell and the source cell have a flow along the line of the edge
(they keep bends, and exchanges between rows of water flowing side by side, neutral). This construction is ENCflow's own
(developer.md §110.25 and §113).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_1`$ | depth of the main channel one cell upstream of the junction, J−1 (solved by the theory) | m |
| $`h_3`$ | computed depth two cells below the junction, J+2 | m |
| $`q_1`$ | unit-width discharge of the main channel upstream, $`Q_1/B`$ | m²/s |
| $`q_3`$ | unit-width discharge below the junction, $`(Q_1 + Q_2)/B`$ | m²/s |
| $`Q_1, Q_2`$ | discharges of the main channel and the tributary | m³/s |
| $`B`$ | passage width of the one-cell-wide channel (50 m, 35.4 m) | m |
| $`\Delta s`$ | cell spacing along the main channel (50 m, 70.7 m) | m |
| $`L`$ | length of the reach, $`3\,\Delta s`$ | m |
| $`S_0`$ | bed slope (0.002) | − |
| $`S_f`$ | friction slope | − |
| $`h_f`$ | friction loss over the reach | m |
| $`n`$ | Manning roughness coefficient (0.03) | s/m^(1/3) |
| $`g`$ | gravitational acceleration (the executable's default 9.8) | m/s² |
| $`h_M, h_E`$ | $`h_1`$ of the momentum theory and of the no-loss theory | m |
| $`h`$ | computed depth at J−1 (mean over the last 10 minutes) | m |
| $`p`$ | position between the two theories | − |
| $`u_e, \bar u_t, \bar u_l`$ | edge velocity, velocity of the water entering from the side on a lateral face, velocity of the water entering through link $`l`$ | m/s |

## Pass criteria

`Check_tjunction.py` judges. The depth $`\bar h`$ is the mean of the probe records (every minute) from 110 to 120 minutes.
The tolerances $`\epsilon_1`$ and $`\epsilon_2`$ are 0.03 m and $`2 \times 10^{-3}`$ in the groups with
`f_advection_lateral = 1` and with the combination of four values, and 0.05 m and $`10^{-2}`$ in the groups with
`f_advection_lateral = 0` (with 0, the rotated junction with wet banks has a backwater 1 m higher and does not finish
filling the reach upstream in 2 hours). Items 1–4 are judged in all groups, and items 5 and 6 in the groups with
`f_advection_lateral = 1` and with the combination of four values; in the groups with 0 they are recorded (the limit of 0).

**1. Steady.** The range of the depth from 110 minutes to the end at the 17 probes $`k`$:

```math
\max_{k}\left[\max_{t \ge 110\,\mathrm{min}} h_k(t) - \min_{t \ge 110\,\mathrm{min}} h_k(t)\right] < \epsilon_1
```

**2. Mass balance.** The discharge $`Q_\mathrm{tr}`$ of the last record of the transect 30 cells below the junction, against
the sum of the given discharges:

```math
\left|\frac{\lvert Q_\mathrm{tr}\rvert}{Q_1 + Q_2 + N_f\,q_f} - 1\right| < \epsilon_2
```

$`N_f\,q_f`$ is the sources of the films in the wet-bank configurations ($`5 \times 0.05`$ m³/s; 0 for dry banks).

**3. Uniform flow downstream.** The depth six cells below the junction:

```math
\left|\frac{\bar h_{J+6}}{h_n} - 1\right| < 0.01,
\qquad
h_n = \left(\frac{n\,q_3}{\sqrt{S_0}}\right)^{3/5}
```

**4. The junction does not gain energy.** The depth at J−1 does not fall below the no-loss theory.

```math
\bar h_{J-1} - h_E > -0.03\ \mathrm{m}
```

**5. The backwater does not depend on the wetness of the banks.** Over the three discharge ratios:

```math
\max\left|\bar h_{J-1}^{\mathrm{wet}} - \bar h_{J-1}^{\mathrm{dry}}\right| < 0.02\ \mathrm{m}
```

**6. Position within the theory.** In all 6 configurations with dry and wet banks:

```math
p_\mathrm{lo} \le p \le p_\mathrm{hi}
```

| Group | Junction along the axes | Rotated junction |
|---|---|---|
| `f_advection_lateral = 1` | 0.5–0.7 | 0.7–0.95 |
| combination of four values | 0.4–0.7 | 0.7–0.95 |

**7. Independent of the grid orientation.** The depths at 30 minutes at the 17 probes of the 12 configurations with
changed orientation, against the values of the base orientation at the same time:

```math
\max_{k}\left|h_k^{\mathrm{ori}}(30\,\mathrm{min}) - h_k^{\mathrm{base}}(30\,\mathrm{min})\right| < 5 \times 10^{-6}\ \mathrm{m}
```

If the last record of a configuration with changed orientation is not at 30 minutes, it fails. The probe records have
digits down to $`10^{-5}`$ m, so this tolerance requires the recorded values to agree.

## Results

![Results: position between the theories and the effect of the bank films](figs/result.webp)

**Figure 3** (a), (b) Position p between the theories. For each group the three discharge ratios (main channel and
tributary, m³/s) are placed side by side, with dry and wet banks. The grey band is the range of check 6 (not judged in the
groups with `f_advection_lateral = 0`). "lateral" on the horizontal axis is `f_advection_lateral`. (c) Depth at J−1 with
wet banks minus that with dry banks. The grey band is the range of check 5, ±0.02 m.

Values of the checks for each group (item 5 gives the values for the three discharge ratios, item 6 the range over the
6 configurations; items 5 and 6 of the groups with `f_advection_lateral = 0` are records).

| Group | 1. Largest range (m) | 2. Largest relative mass difference | 3. Largest relative difference at J+6 | 4. Smallest $`\bar h_{J-1} - h_E`$ (m) | 5. Wet − dry (m) | 6. Position p |
|---|---|---|---|---|---|---|
| (none) | 0.011 | 2.6 × 10⁻⁵ | 1.5 × 10⁻⁴ | +0.002 | +0.507, +0.450, +0.349 | 0.00–1.63 |
| `l1_` | 0.012 | 4.6 × 10⁻⁵ | 1.6 × 10⁻⁴ | +0.194 | +0.003, +0.001, +0.000 | 0.57–0.62 |
| `c4_` | 0.008 | 2.7 × 10⁻⁵ | 1.5 × 10⁻⁴ | +0.162 | +0.004, +0.003, +0.003 | 0.47–0.57 |
| `r_` | 0.027 | 6.1 × 10⁻³ | 3.2 × 10⁻³ | −0.007 | +0.137, +0.681, +1.090 | −0.01–1.36 |
| `rl1_` | 0.000 | 1.2 × 10⁻⁴ | 6.4 × 10⁻⁴ | +0.365 | +0.003, +0.005, +0.006 | 0.81–0.84 |
| `rc4_` | 0.000 | 1.2 × 10⁻⁴ | 6.4 × 10⁻⁴ | +0.365 | +0.003, +0.005, +0.006 | 0.81–0.84 |

Depth at J−1 (mean over 110–120 minutes) and the theories. The theoretical values are those of the configurations with dry
banks (in the configurations with wet banks they differ, by as much as the depth at J+2 differs, by up to 0.05 m in the
groups with `f_advection_lateral = 0` and by 0.0012 m or less in the other groups; p uses the theory of each configuration).

| Group | Main, tributary (m³/s) | $`h_E`$ / $`h_M`$ (m) | Dry banks h (m), p | Wet banks h (m), p |
|---|---|---|---|---|
| (none) | 800, 200 | 5.062 / 5.406 | 5.064, 0.00 | 5.571, 1.63 |
| (none) | 500, 500 | 5.332 / 5.887 | 5.480, 0.27 | 5.930, 1.10 |
| (none) | 200, 800 | 5.458 / 6.100 | 5.746, 0.45 | 6.095, 0.99 |
| `l1_` | 800, 200 | 5.044 / 5.385 | 5.239, 0.57 | 5.241, 0.58 |
| `l1_` | 500, 500 | 5.325 / 5.875 | 5.665, 0.62 | 5.666, 0.62 |
| `l1_` | 200, 800 | 5.456 / 6.094 | 5.843, 0.61 | 5.844, 0.61 |
| `c4_` | 800, 200 | 5.054 / 5.396 | 5.215, 0.47 | 5.219, 0.48 |
| `c4_` | 500, 500 | 5.335 / 5.889 | 5.617, 0.51 | 5.620, 0.51 |
| `c4_` | 200, 800 | 5.466 / 6.109 | 5.833, 0.57 | 5.835, 0.57 |
| `r_` | 800, 200 | 6.290 / 6.743 | 6.283, −0.01 | 6.420, 0.32 |
| `r_` | 500, 500 | 6.657 / 7.384 | 6.659, 0.00 | 7.339, 0.99 |
| `r_` | 200, 800 | 6.822 / 7.663 | 6.822, −0.00 | 7.912, 1.36 |
| `rl1_` | 800, 200 | 6.268 / 6.719 | 6.633, 0.81 | 6.636, 0.82 |
| `rl1_` | 500, 500 | 6.643 / 7.360 | 7.239, 0.83 | 7.244, 0.84 |
| `rl1_` | 200, 800 | 6.813 / 7.640 | 7.504, 0.84 | 7.509, 0.84 |
| `rc4_` | 800, 200 | 6.268 / 6.719 | 6.633, 0.81 | 6.636, 0.82 |
| `rc4_` | 500, 500 | 6.643 / 7.360 | 7.239, 0.83 | 7.244, 0.84 |
| `rc4_` | 200, 800 | 6.813 / 7.640 | 7.504, 0.84 | 7.509, 0.84 |

![Results: depth along the main channel and the theories](figs/result_profile.webp)

**Figure 4** Depth along the main channel (mean over 110–120 minutes) for equal discharges of the main channel and the
tributary (500 and 500 m³/s). The vertical segment at J−1 runs from the no-loss theory $`h_E`$ to the momentum theory
$`h_M`$, and the dashed line is the normal depth below the junction. Top: junction along the axes; bottom: rotated
junction.

- **With the default combination of four values, the backwater does not depend on the wetness of the banks** (item 5).
  The difference in depth at J−1 between wet and dry banks is +0.003 to +0.004 m for the junction along the axes and
  +0.003 to +0.006 m for the rotated junction.
- **The backwater lies between the two theories, toward the momentum theory** (item 6). The position p is 0.47–0.57 for
  the junction along the axes and 0.81–0.84 for the rotated junction, and the depth at J−1 is shallower than the momentum
  theory by 0.18–0.28 m for the junction along the axes and 0.08–0.14 m for the rotated junction. p differs by about 0.3
  with the grid orientation (the first limitation).
- **What sets the values of the junction along the axes is `f_advection_bend = 2`.** In runs that add the four values
  one at a time (outside the configurations of this test; developer.md §113.5), `f_advection_bend = 2` alone gives the
  same depths as the four values (p = 0.47, 0.51, 0.57), while `f_advection_donor = 4` alone lowers p of the
  tributary-dominant junction to 0.22. For the rotated junction, the depths over 110–120 minutes with the combination of four
  values agree with those of the `f_advection_lateral = 1` group within $`10^{-5}`$ m (during the rise they differ by up
  to 0.01 m).
- **With `f_advection_lateral = 0`, the backwater changes greatly with the wetness of the banks** (recorded). p with dry
  banks is 0.00–0.45 for the junction along the axes and −0.01–0.00 for the rotated junction, and with wet banks it is
  0.32–1.63, beyond the momentum theory in some configurations. With dry banks at the rotated junction, the depth at J−1
  is up to 0.007 m below the no-loss theory (within the tolerance of −0.03 m of item 4).
- **The rotated junction with `f_advection_lateral = 0` and wet banks does not become fully steady in 2 hours.**
  `r_m200_wet` has a range of 0.027 m over the last 10 minutes, and the transect discharge is 0.6 % less than the sum of
  the imposed discharges, so water is still being stored upstream of the transect (within the tolerances of 0.05 m and
  1 % of items 1 and 2 for this group).
- **The flow below is uniform and mass balances** (items 2 and 3). In the groups with `f_advection_lateral = 1` and the
  combination of four values, the relative difference of the transect discharge is 1.2 × 10⁻⁴ or less, and the relative
  difference between the depth six cells below the junction and the normal depth is 6.4 × 10⁻⁴ or less.
- **The results do not depend on the grid orientation** (item 7). The depths at 30 minutes of the 12 configurations mirrored
  east–west, north–south and both agree with those of the base orientation in every recorded digit (difference 0).

## Limitations

- **The backwater with 1 and with the combination of four values is smaller than the momentum theory and depends on the
  grid orientation.** At the junction along the axes, water also crosses from the last tributary cell to the cell
  downstream on the main channel through a diagonal link, and that water is counted as carrying cos 45° times the
  velocity of the main channel in momentum (the deficit is (1 − cos 45°) times). At the rotated junction, the tributary
  water enters only through the orthogonal link. Counting the water of the diagonal link as carrying no momentum brings
  the result closer to the theory, but the pond at the junction keeps oscillating, so it is not adopted (developer.md
  §110.23 and §110.25).
- The theory is one-dimensional. It does not include the separation zone and contraction below the junction, the water
  surface profile of the tributary, or the effect of the junction angle. Junctions that are not at a right angle are not
  checked.
- Only one-cell-wide channels are examined. A junction where a narrow tributary enters a main channel several cells wide
  needs another test.
- Items 5 and 6 of the groups with 0 are not judged, so a pass of the groups with 0 does not mean that the level at the
  junction is correct.
- The ranges of check 6 are not theoretical values but regression ranges set with a margin over the present values.

## How to run

```bash
make
./Run.sh          # serial (about 8 minutes for the 48 configurations)
./Run_MPI.sh 2    # MPI (with np = 2, the band boundary lies between the main channel and the mouth of the tributary of the junction along the axes)
python3 Fig.py    # draws Figures 1–4 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_tjunction.py` judges pass or fail.

| File | Contents |
|---|---|
| `make_tjunction.py` | generation of the topography (4 orientations × 2 shapes) and the constants. Shared with `Check_tjunction.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of the 48 configurations (the output of `python3 make_tjunction.py param <configuration>`) |
| `Run.sh`, `Run_MPI.sh` | input generation, runs of the 48 configurations, checks |
| `Check_tjunction.py` | checks 1–7 |
| `Fig.py` | Figures 1–4 |
| `result_<configuration>/` | results (probe depths in `probes/`, transect discharges in `fluxes/`) |

## Related documents

- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the treatment of the water entering from the side on lateral faces, and the combination of four values
- [One-cell-wide channels and the upwind donors of the advection term](../../../docs/en/users_guide/advection_donor.md) — banks wetted by rain and the loss at a junction
- [Measurement](../../../docs/en/users_guide/record.md) — probes and transects
- developer.md §110.23 (comparison of the options), §110.25 (implementation of the lateral-face rule), §113.5 (adding the checks of the combination of four values)
- [test/wetbank](../../wetbank/en/README.md) — banks wetted by rain and the depth of a one-cell-wide channel oblique to the grid
- [test/stairbank](../../stairbank/en/README.md) — a one-cell-wide channel oblique to the grid with higher cells beside it
- [test/bendloss](../../bendloss/en/README.md) — lateral inflow and the loss at a bend

## References

[^taylor44]: Taylor, E. H. (1944): Flow characteristics at rectangular open-channel junctions. *Trans. ASCE*, 109, 893–902. (the treatment that applies the momentum equation to a junction and takes the water entering from the side as carrying no momentum in the direction of the main channel; the original has not been checked; the bibliographic data follow the ASCE Library record and citing papers; some citations give the last page as 912)

[^hsu98]: Hsu, C.-C., Wu, F.-S., Lee, W.-J. (1998): Flow at 90° equal-width open-channel junction. *Journal of Hydraulic Engineering*, 124(2), 186–191. (experiments on a right-angle equal-width junction; the original has not been checked)
