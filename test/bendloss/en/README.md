# test/bendloss — Isolating the artificial loss at 90° bends of a one-cell-wide channel, and spatially varied flow in a channel with lateral inflow

> English mirror of test/bendloss/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This experimental case checks that the 90° bends of a one-cell-wide raster channel produce no artificial head loss, by
comparing the channel with a straight channel of the same length and the same slope. It also compares the steady depth
of a one-cell-wide channel receiving lateral inflow from side slopes with the solution of the ordinary differential
equation of spatially varied flow[^chow59], and judges whether it lies within ±2 %
([advection schemes](../../../docs/en/users_guide/advection.md),
[passage-width adjustment](../../../docs/en/users_guide/passage_width.md)).

In the bend configuration of `./Run.sh` (advection scheme 1), the reach-mean depths of the zigzag channel agree with the
straight channel within 0.0001 m, and the head loss per bend is 0.000 m. The bend cells have a local rise of the depth
to 1.946 m (normal depth 1.373 m). The depth of the channels with lateral inflow (scheme 3) is 0.998–1.000 times the
theory at 1, 2 and 3 km.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: straight channel, zigzag channel and the edges of the ENC grid](figs/setup.webp)

**Figure 1** Setup of the bend experiment. (a) Straight channel. Of the 5 rows only the middle one is the channel; the
others are inactive cells (walls). Yellow marks the cells averaged per reach. (b) Zigzag channel. Five straight reaches of
80 cells are joined east → south → east → south → east, with four 90° bends. The length and the bed slope along the
channel are the same as in the straight channel. (c) The 8 edges of a cell of the ENC grid. In a one-cell-wide channel
the diagonal edges toward inactive cells (dotted with ×) carry no flow.

| Item | Value |
|---|---|
| Channel | one cell wide (Δx = 10 m), 400 cells long (4 km), bed slope along the channel S = 0.005, n = 0.03 |
| Straight / zigzag | `param_straight.txt` (400 × 5 cells) / `param_zigzag.txt` (240 × 164 cells; 4 bends) |
| Outside the channel | inactive cells (mask 0; walls) |
| Inflow and outflow | section inflow Q = 40 m³/s at the first cell on the west edge (constant from t = 0; unit discharge q = 4 m²/s). The last cell is a free outflow on the east edge |
| Initial state | depth 1.4 m, at rest |
| Time | Δt = 0.5 s, 2 hours (the flow becomes steady). Maps of depth and discharge every hour |
| `&list_enc` | `f_advection_scheme = 1`, `f_hcap_upwind = 1`. Everything else at the defaults (the reassignment of blocked openings `f_opening_dynamic = 3` and others) |

![Setup: channel with lateral inflow](figs/setup_lateral.webp)

**Figure 2** Setup of the lateral-inflow experiment. (a) Plan of the one-sided lateral inflow (lat1r). A side slope lies
south of the channel in row 3; rain runs down the slope and enters the channel from the side. Rows 1 and 2 are inactive
cells. Black dots are the judged positions. (b) Cross-sections. The two-sided lateral inflow (lat2r) has side slopes
north and south of the channel in row 11. The side slopes start 5 m above the bed and rise outward at 2 %.

| Item | Value |
|---|---|
| Channel | one-cell-wide channel (channel mask), 400 cells (4 km), Δx = Δy = 10 m, bed slope S₀ = 0.02, channel n = 0.03 |
| One-sided / two-sided | `param_lat1r_s3.txt` (13 × 400 cells; channel in row 3, rows 1 and 2 inactive) / `param_lat2r_s3.txt` (21 × 400 cells; channel in row 11) |
| Side slopes | from bed + 5 m rising outward at 2 %. n = 0.3 (weakens the lateral jets) |
| Rain | 1,440 mm/h on all cells (constant from t = 0) |
| Inflow and outflow | section inflow 40 m³/s at the westernmost channel cell. The east edge is a free outflow |
| Initial state | dry |
| Time | Δt = 0.25 s, 1 hour. Maps of depth and discharge every 30 minutes |
| `&list_enc` | `f_advection_scheme = 3`, `f_gravity_correction = 0`, `f_hcap_upwind = 1`, `f_opening_dynamic = 1`, `f_dry_head_cap = 1` |

`Run.sh` makes `param_lat1r_s3.txt` and `param_lat2r_s3.txt` from `param_lat1r_s1.txt` and `param_lat2r_s1.txt` by
setting the scheme to 3. The channel flow is supercritical (Froude number 1.6 at 3 km).

## Theory

**Uniform flow.** The Manning normal depth and velocity of the channel of the bend experiment are as follows[^chow59].
The depth of the straight channel should take this value.

```math
h_n = \left(\frac{q\,n}{\sqrt{S}}\right)^{3/5} = 1.373\ \mathrm{m},
\qquad
u_n = \frac{q}{h_n} = 2.912\ \mathrm{m/s},
\qquad
\frac{u_n^2}{2g} = 0.433\ \mathrm{m},
\qquad
Fr = 0.79
```

**Passage width of a one-cell-wide channel.** On a side of a cell of the ENC grid[^tada26], the axis edge takes the
middle $`0.414\Delta`$ and the diagonal edges take the rest. In a one-cell-wide channel the diagonal edges point to
inactive cells, so without adjustment the same discharge passes through a width of $`0.414\Delta`$: the edge velocity
becomes 2.4 times the cell velocity and the normal depth becomes 30 % deeper than the Manning value (1.789 m;
[passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §3.1). The default reassignment
(`f_opening_dynamic = 3`) gives the blocked diagonal share of the passage width back to the axis edge of the same side,
so the passage width becomes $`\Delta`$ and the depth takes the Manning value.

**How the bend loss is measured.** The straight and zigzag channels have the same length, bed slope along the channel and
discharge. If a bend produces a head loss, the flow is subcritical (Fr = 0.79), so the water surface of the zigzag
channel rises upstream of the bend, and the more upstream a reach is, the deeper it is than the straight channel. With
$`dh_r`$ the difference between the mean depths over the middle 40 cells of reach $`r`$ ($`r`$ = 1–5), the head loss
and loss coefficient of bend $`r`$ are

```math
dh_r = \bar h_{\mathrm{zig},r} - \bar h_{\mathrm{str},r},
\qquad
\Delta H_r = dh_r - dh_{r+1},
\qquad
K_r = \frac{\Delta H_r}{u_n^2/2g}
```

A real 90° bend has a loss due to its shape, but the bends of a raster channel are often a by-product of representing a
smooth river that runs obliquely to the grid. ENCflow aims at bends that produce no loss ($`K_r = 0`$; developer.md
§68.8; a target set by ENCflow).

**Channel with lateral inflow (spatially varied flow).** The steady water-surface profile of a channel receiving lateral
inflow $`q_L`$ without momentum along the channel is given by the following ordinary differential equation[^chow59].

```math
\frac{dh}{dx} = \frac{S_0 - S_f - c\,\dfrac{Q\,q_L}{g A^2}}{1 - Fr^2},
\qquad
S_f = \frac{n^2 Q^2}{B^2 h^{10/3}},
\qquad
Fr^2 = \frac{Q^2}{g B^2 h^3},
\qquad
A = B\,h
```

$`c = 2`$ is the case in which the lateral inflow has no momentum along the channel (the water that enters is
accelerated to the channel velocity), which is the physics of this case. $`c = 1`$ is the case in which the lateral
inflow joins at the channel velocity, compared for reference. The friction slope is the wide-channel form with the
hydraulic radius replaced by the depth, the same as the shallow-water friction. The discharge is
$`Q(x) = Q(x_0) + q_L (x - x_0)`$, and rain falls on the side slopes and on the channel cell, so

```math
q_L = P\,(L_s + B)
```

This is 0.044 m²/s for the one-sided lat1r with a side-slope width $`L_s`$ = 100 m, and 0.084 m²/s for the two-sided
lat2r with 200 m. The flow is supercritical, so the equation is integrated downstream (fourth-order Runge–Kutta) from the
normal depth $`h(x_0) = (Q(x_0)\,n/(B\sqrt{S_0}))^{3/5}`$ at $`x_0`$ = 205 m.

| Symbol | Meaning | Unit |
|---|---|---|
| $`q`$, $`Q`$ | unit discharge (4), discharge | m²/s, m³/s |
| $`n`$, $`S`$, $`S_0`$ | Manning roughness coefficient (0.03), bed slope of the bend experiment (0.005), bed slope of the lateral-inflow experiment (0.02) | s/m^(1/3), —, — |
| $`h`$, $`h_n`$, $`u_n`$ | depth, normal depth, normal-flow velocity | m, m, m/s |
| $`\bar h_{\mathrm{str},r}`$, $`\bar h_{\mathrm{zig},r}`$ | mean depth over the middle 40 cells of reach $`r`$, straight and zigzag | m |
| $`\Delta H_r`$, $`K_r`$ | head loss and loss coefficient of bend $`r`$ | m, — |
| $`\Delta`$ | grid spacing (10) | m |
| $`q_L`$, $`P`$, $`L_s`$ | lateral inflow (per unit length), rain (1,440 mm/h), side-slope width | m²/s, m/s, m |
| $`B`$, $`A`$ | channel width (10), cross-sectional area | m, m² |
| $`S_f`$, $`Fr`$ | friction slope, Froude number | —, — |
| $`c`$ | coefficient of the momentum of the lateral inflow (2: no momentum, 1: joining at the channel velocity) | — |
| $`g`$ | gravitational acceleration (9.8) | m/s² |

## Pass criteria

Pass or fail is decided by the lateral-inflow experiment alone. `Check_lateral.py <lat1r|lat2r> _s3 --tol 0.02`
compares the depth $`h_\mathrm{ENC}`$ of the channel row in the last output (1 hour) with the theoretical depth
$`h_{c=2}`$ integrated with $`c = 2`$ from the normal depth at $`x_0`$. The lateral inflow $`q_L`$ is the slope of a
straight line fitted to the computed discharge $`Q = m\,\Delta y`$ over $`x`$ = 205–3,795 m (columns 21–380).

**1, 2. The depth of the channel with lateral inflow matches the theory within ±2 %** (1: lat1r, 2: lat2r).

```math
\left\lvert \frac{h_\mathrm{ENC}(x_m)}{h_{c=2}(x_m)} - 1 \right\rvert \le 0.02,
\qquad
x_m = 1005,\ 2005,\ 3005\ \mathrm{m}
```

On failure `Check_lateral.py` returns exit code 1 and `Run.sh` stops.

**Display only (not judged).** `Check_bendloss.py` reads the depth of the last output (2 hours) of the straight and
zigzag channels at the cells on the path, and displays the mean $`\bar h_r`$ over the middle 40 cells of reach $`r`$
(cells 21–60 of the reach), $`\Delta H_r`$ and $`K_r`$ for each bend, and the mean depth over 200–3,000 m along the
channel (bend cells included). `Check_lateral.py` also displays the relative errors against the $`c = 2`$ and $`c = 1`$
solutions integrated from the computed depth at $`x_0`$.

There is no comparison with a reference.

## Results

![Results: depth along the bends, depth with lateral inflow, judged depth ratio](figs/bendloss.webp)

**Figure 3** (a) Steady depth along the channel in the bend experiment (scheme 1). Yellow marks the averaging ranges and
dotted lines the bends. (b) Channel depth in the lateral-inflow experiment with the theory ($`c = 2`$; solid black) and
the reference ($`c = 1`$; dashed grey). Yellow is the fitting and integration window and the dots are the judged
positions. (c) Judged depth ratio. The grey band is the allowed range.

| Reach | Straight $`\bar h_r`$ | Zigzag $`\bar h_r`$ | $`dh_r`$ |
|---|---|---|---|
| 1–4 | 1.3735 m | 1.3736 m | +0.0001 m |
| 5 | 1.3735 m | 1.3735 m | 0.0000 m |

- The depth of the straight channel is 1.3735 m and agrees with the Manning normal depth of 1.373 m.
- The head loss at bends 1–4 is 0.000 m for every bend ($`K_r`$ = 0.00).
- The depth in a bend cell is 1.946 m, 0.57 m deeper than the normal depth. The upstream neighbour has 1.638 m and the
  downstream neighbour 1.690 m, and the rise reaches about 6 cells upstream (1.389 m) and 4 cells downstream (1.384 m)
  of the bend. The mean depth over 200–3,000 m along the channel includes these rises and is 1.389 m against 1.373 m for
  the straight channel.

| Lateral-inflow experiment | lat1r (one side) | lat2r (both sides) |
|---|---|---|
| Fitted $`q_L`$ | 0.0440 m²/s | 0.0840 m²/s |
| Discharge $`Q`$ ($`x_0`$ → 3,795 m) | 47.0 → 204.9 m³/s | 53.1 → 354.5 m³/s |
| Computed depth (1, 2, 3 km) | 1.461 / 1.881 / 2.244 m | 1.904 / 2.590 / 3.165 m |
| Theoretical depth $`c = 2`$ | 1.463 / 1.884 / 2.248 m | 1.905 / 2.592 / 3.170 m |
| Judged depth ratio | 0.999 / 0.999 / 0.998 | 1.000 / 0.999 / 0.999 |
| Froude number at 3 km | 1.62 | 1.64 |
| For reference: mean relative error against the solutions integrated from the computed depth at $`x_0`$ ($`c = 2`$ / $`c = 1`$) | −0.13 % / +2.54 % | −0.08 % / +4.63 % |

- Items 1 and 2 both pass. The largest difference from the theory is 0.15 %.
- The fitted lateral inflow $`q_L`$ matches the 0.044 and 0.084 m²/s estimated from the rain.
- The $`c = 1`$ solution is 2.4–2.8 % (lat1r) and 4.1–4.9 % (lat2r) shallower than $`c = 2`$ at 1, 2 and 3 km, outside
  the ±2 % tolerance. The check therefore distinguishes the two treatments of the momentum of the lateral inflow. For
  lat1r the margin is 0.4–0.8 %.
- The computed depth at $`x_0`$ is deeper than the normal depth (1.052 m against 0.998 m for lat1r, 1.187 m against
  1.074 m for lat2r): the effect of the inflow end remains there. The flow is supercritical, so it approaches the
  theoretical curve downstream, and at 1 km the difference is 0.1 % or less.

## Limitations

- By default `Run.sh` runs the bend experiment with scheme 1 (the former default); the default scheme 3 is run with
  `./Run.sh _s3`. Neither is judged; only the head loss is displayed. With scheme 3 the head loss at the four bends is
  also 0.000 m (K = 0.00), and the largest depth in the domain is 1.416 m (1.946 m with scheme 1; values of `./Run.sh _s3`).
- The local rise of the depth in the bend cells (0.57 m with scheme 1) is not judged. When looking at the onset of
  overtopping or overflow at bends, read the results with this rise in mind.
- Real shape losses at bends are not represented (as targeted above). A loss can only be put in through the roughness.
- The `&list_enc` of the lateral-inflow experiment differs from the defaults (`f_gravity_correction = 0`,
  `f_opening_dynamic = 1`, `f_dry_head_cap = 1`). The theory uses horizontal Manning friction, so
  `f_gravity_correction = 0` is set explicitly. With the default 2, in lat1r, where one side is inactive cells, the
  lateral gradient of the channel cell is taken from the difference on the valid side alone and counted as 0.5, the
  friction becomes about 1.45 times larger, and the depth ratio becomes 1.118 (lat2r, with side slopes on both sides,
  stays at 1.000; [steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §6).
- The lateral-inflow experiment covers supercritical flow (Froude number 1.6) only. Lateral inflow into a subcritical
  channel is not checked.
- With advection scheme 1 the depth of the channels with lateral inflow departs far from the theory (1.7–2.6 times in
  the record of developer.md §68.17).

## How to run

```
make
./Run.sh            # serial (about 6 minutes): straight and zigzag (scheme 1) and the two lateral-inflow channels (scheme 3)
./Run.sh _s3        # bend experiment with scheme 3 (_h2: f_hcap_upwind = 2, _s3h2: both; the lateral-inflow channels run too)
python3 Fig.py      # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

There is no comparison with a reference. Pass or fail is decided by the exit code of `Check_lateral.py --tol 0.02`
(items 1 and 2). `Fig.py` reads the results of `./Run.sh` without arguments (`result_straight/`, `result_zigzag/`,
`result_lat1r_s3/`, `result_lat2r_s3/`).

| File | Content |
|---|---|
| `Make_channel.py` | terrain, mask and table of the cells on the path `path_*.csv` for the bend experiment (and terrain for the other experiments; see its header) |
| `Make_lateral.py` | terrain, channel mask and mask of the lateral-inflow experiment (and `param_lat1_s*.txt`, `param_lat2_s*.txt`) |
| `param_straight.txt`, `param_zigzag.txt` | bend experiment |
| `param_lat1r_s1.txt`, `param_lat2r_s1.txt` | lateral-inflow experiment (`Run.sh` makes the `_s3` versions with scheme 3) |
| `Run.sh [suffix ...]` | terrain generation, runs, `Check_bendloss.py` (display) and `Check_lateral.py` (judged) |
| `Check_bendloss.py` | display of the reach-mean depths and the head loss at bends |
| `Check_lateral.py` | comparison with the theory of spatially varied flow (items 1 and 2) |
| `Fig.py` | Figures 1–3 |

### Experiments not run by Run.sh

The following experiments are not run by `Run.sh` and are not judged. The terrain is made with
`Make_channel.py <kind>` and a case is run with `./encflow <param>` (the `_s3` versions are made from `_s1` with
`sed 's/f_advection_scheme = 1/f_advection_scheme = 3/; s/_s1/_s3/'`). The results are recorded in the sections of
developer.md.

| Parameters | What they show | Record |
|---|---|---|
| `param_straight_wave.txt`, `param_wave_*` (terrain `straight`, `wave10`, `wave2`) | attenuation of a flood wave (40 → 200 → 40 m³/s) in a one-cell-wide channel, compared across schemes, levees, opening correction and dynamic reassignment. Without reassignment the peak of scheme 3 attenuates much more; with reassignment the two schemes agree | §68.8, §68.13, §68.14 |
| `param_zz_*` (terrain `zigzagw`) | the zigzag channel compared across combinations of levees, opening correction, dynamic reassignment and rain on the side slopes | §68.13, §68.14, §68.17 |
| `param_width.txt`, `param_zigzagw.txt` (terrain `width`, `zigzagw`) | normal depth of a channel with sub-grid channel width compared with the Manning value per channel width | §68.9, §68.11, §68.32 |
| `param_diag*.txt` (terrain `diag`, `diagw[W]`, `diagwe[W]`) | a diagonal one-cell-wide channel. Without reassignment the normal depth is 17 % deeper; with the default reassignment it takes the Manning value. `diagwe` leaves through the east edge while still diagonal | §68.11, §68.26, §68.30, §68.44 |
| `param_sectvar.txt` (`bank_sectvar.txt`) | uniform flow in a channel whose transition depth D of the section shape σ changes downstream | §68.28 |
| `param_lat1_s*`, `param_lat2_s*`, `param_lat1r_noadv.txt` | other configurations of the lateral-inflow channel (side-slope roughness 0.03, no advection term) | §68.17 |
| `param_steep_s1.txt`, `param_sbreak_s1.txt` | flood waves in a steep (0.03) channel and at a break in slope | §68.17 |
| `param_stair*_dyn_*` | flood waves over a stepped bed, checking that the advection term carries the dissipation at the steps | §68.20 |

## Related documents

- [Advection schemes](../../../docs/en/users_guide/advection.md) — schemes 1 and 3 and the treatment of bends and lateral
  inflow
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §3.1 — passage width of a one-cell-wide channel
  and reassignment
- [Channels](../../../docs/en/users_guide/channel.md), [channel models](../../../docs/en/users_guide/channel_models.md) —
  sub-grid channel width and opening correction
- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §6 — friction factor in a channel with
  inactive cells on one side
- developer.md §68.8 (bend loss), §68.17 (momentum of lateral inflow), §68.13, §68.14 (opening correction and dynamic
  reassignment), §68.38, §68.41 (default of the reassignment)
- [test/uniflow](../../uniflow/en/README.md) — uniform flow in a wide channel and a one-cell-wide channel
- [test/brink](../../brink/en/README.md) — treatment of the edge just after a bend, and the free overfall at a pond outlet

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow, and spatially varied flow (Chapter 12))
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the split of passage widths)
