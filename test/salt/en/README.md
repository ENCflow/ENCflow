# test/salt — Schematic experiments of the fresh/salt two-layer model: a lock exchange, the hand-over of salt water between the surface and the subsurface, and salt water stopped by a wall

> English mirror of test/salt/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A check of the basic rules of the fresh/salt two-layer model, which treats fresh water and salt water as two layers of
different density (`fn_salt`; [the fresh/salt two-layer chapter](../../../docs/en/users_guide/salt.md) and
[its explanation](../../../docs/en/users_guide/salt_models.md)), with schematic experiments that have an analytical final
state. `Run.sh` runs eight experiments: the lock exchange A of the surface salt layer (regression against the reference),
the fresh/salt split of the surface–subsurface hand-over C1–C4 (`Check_exch.py`), and the salt flow along the bed and
virtual walls D1 and D2 (`Check_wall.py`). The equilibrium of seawater intrusion B is an experiment run by hand
(`Run_sea.sh`).

The final states of C1, D1 and D2 agree with the analytical values to double-precision rounding (relative 8.3e-16 or
less), and in C2 and C3 at least 99.99 % of the water that seeps into the hollow is salt water. The salt-water volume of the
closed domain is kept to within relative 3.3e-15 in C4 and decreases by only 1.3e-5 and 2.4e-7 in C2 and C3 (the surface
consistency clamp). At 600 s the salt layer of A is still sloshing as an internal wave about the analytical final value
10/21 m (0.20–0.81 m). Log.txt, which the regression compares, has no salt-water column, so the salt layer is not judged
automatically (the speed at which salt water advances, and the wedge in balance with a river flow, are judged by
[test/saltwedge](../../saltwedge/en/README.md)).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans and sections of the nine configurations](figs/setup.webp)

**Figure 1** Setup. (a)(b) A: the 10 western columns of a flat closed pool (depth 1 m) are made entirely salt and the
partition is removed. The dashed line is the analytical interface of the final state. (c) C1: a uniform pool (the bottom
0.4 m salt) infiltrates into an empty soil layer. (d) C2, C3: groundwater from an aquifer that is entirely salt seeps out
into the hollow at the foot of a slope. (e) C4a, C4b: only the lower 40 % of the aquifer is salt, and 0.3 m of fresh
surface water infiltrates into the empty upper part. (f) D1, D2: a wall with its crest at +2 m separates salt water on the
western land from fresh water in the east; the water surface is level. (g) B: seawater enters an empty aquifer in contact
with the sea (not run by `Run.sh`).

| Item | Value |
|---|---|
| Grid | ENC grid. Closed walls on all four sides (in B the western column is sea) |
| Density | $`\rho_f`$ = 1000 kg/m³, $`\rho_s`$ = 1025 kg/m³ ($`\varepsilon`$ = 0.025) |
| Surface salt layer | `f_salt_surf = 1` (A, C, D). The salt flow along the bed is the form with inertia (`f_salt_current = 1`, the default). Interface roughness `salt_ni` = 0.025 in A, the default 0.01 elsewhere. Sub-cycle limit `salt_nsubmax` = 500 in A, the default 200 elsewhere |
| Subsurface salt zone | `f_salt_gw = 1` (B, C). Lateral flow of the soil layer `f_gwlateral = 1` (nonlinear Boussinesq), specific yield $`s_y`$ = 0.2 |
| Split of the exchange | `f_salt_exch = 1` (C1–C4a), `= 2` (C4b) |
| Output | A: H, Hss, E in result/ (0, 300, 600 s), Log.txt, ledger salt.csv. C, D: the final state saved in double precision to `save_exch_*/` and `save_wall_*/` (`f_state_save = 1`) |

| Configuration | param (script that runs it) | Domain and grid | Topography and aquifer | Initial state | Time | Criteria |
|---|---|---|---|---|---|---|
| A | `param.txt` (`Run.sh`) | 42 × 42 m, 21 × 21 (Δx = 2 m) | Flat z = 0. No subsurface | Depth 1 m, the 10 western columns entirely salt (`hss0.txt`) | dt 0.1 s, 600 s | 1 |
| C1 | `param_exch_in.txt` (`Run_exch.sh`) | 80 × 80 m, 8 × 8 (Δx = 10 m) | Flat z = 0, soil depth 1.5 m (capacity 0.3 m), Green-Ampt $`K_{sv}`$ 3600 mm/h, $`\psi_f`$ = 0 | Of the 1 m depth, the bottom 0.4 m is salt. The aquifer is empty | dt 1 s, 600 s | 2 |
| C2 | `param_exch_out.txt` (same) | 40 × 16 m, 20 × 8 (Δx = 2 m) | Slope z = 1 → 0 m (x = 0–34 m) and hollow z = −0.5 m (x = 34–40 m), aquifer base −1 m, $`K_{sv}`$ 360 mm/h, lateral $`K_{sh}`$ = 0.01 m/s | Dry surface. The aquifer is entirely salt up to 80 % of capacity (`hgs0_slope.txt`) | dt 0.5 s, 7200 s | 3, 4 |
| C3 | `param_exch_dtg.txt` (same) | Same as C2 | Same as C2 | Same as C2 | Same as C2 with groundwater update interval `dt_gwflow` = 2 s | 3, 4 |
| C4a | `param_exch_mix1.txt` (same) | Same as C2 | Same as C2 | Uniform fresh surface water 0.3 m. The lower 40 % of the aquifer salt (`hgs0_slope_half.txt`) | Same as C2 | 5 |
| C4b | `param_exch_mix2.txt` (same) | Same as C2 | Same as C2 | Same as C4a (`f_salt_exch = 2`) | Same as C2 | 5 |
| D1 | `param_wall_bank.txt` (`Run_wall.sh`) | 12 × 8 m, 6 × 4 (Δx = 2 m) | Western 3 columns z = 0, eastern 3 columns a channel at z = −3 m (`rw_wall.txt`), levee `bank0` = 2 m (above the landside ground) | Water level 1.2 m, the western water entirely salt | dt 0.1 s, 600 s | 6 |
| D2 | `param_wall_sea.txt` (same) | Same as D1 | Eastern 3 columns sea side (`seaside_wall.txt`), seawall `seawall0` = 2 m (absolute elevation) | Same as D1 | Same as D1 | 6 |
| B | `param_sea.txt` (`Run_sea.sh`; not run by `Run.sh`) | 24 × 16 m, 12 × 8 (Δx = 2 m) | Land z = 1 m, soil depth 3 m (base −2 m), the western column sea (`sw.txt`), $`K_{sh}`$ = 0.01 m/s | Dry land, empty aquifer. Tide fixed at 0.5 m (`hsea0` = 1 m) | dt 0.25 s, 40,000 s | 7 |

## Theory

**Lock exchange (A).** The surface salt layer leaves the total depth $`h`$ moved by the shallow-water flow unchanged and
moves only the part $`h_{ss}`$ inside it (explanation §3, §4). The salt water that creeps along the bed is accelerated by
the difference of the salt driving head $`\Phi_s`$ and slowed by a Manning-type friction at the interface (roughness
`salt_ni`). It is an exchange flow in which as much fresh water returns above as salt water enters below, so $`h`$ does not
change (basic equations and the upper limit of the exchanged discharge: explanation §4).

```math
\Phi_s = (z + h) + \varepsilon\,(z + h_{ss})
```

The final state in which $`\Phi_s`$ is uniform in a flat closed domain is a uniform salt layer, whose thickness is the
salt-water volume divided by the area.

```math
H_{ss}^{\infty} = \frac{1}{N}\sum_{i=1}^{N} h_{ss,i}^{0} = \frac{10 \times 21 \times 1\ \mathrm{m}}{21 \times 21} = \frac{10}{21}\ \mathrm{m} = 0.476190\ \mathrm{m},
\qquad H = 1\ \mathrm{m}
```

The salt flow has inertia, so the salt layer overshoots this final state and comes to rest while travelling to and fro
between the western and eastern walls as an internal wave. Once the wave is small, its period is the time in which a long
internal wave of speed $`c`$ crosses the pool of width $`L`$ and returns ($`h_1`$ and $`h_2`$ are the thicknesses of the
fresh water above and the salt water below).

```math
c = \sqrt{\varepsilon g\,\frac{h_1 h_2}{h_1 + h_2}} = \sqrt{0.025 \times 9.8 \times \frac{0.524 \times 0.476}{1}} = 0.247\ \mathrm{m/s},
\qquad
T = \frac{2L}{c} = \frac{2 \times 42}{0.247} = 340\ \mathrm{s}
```

**Hand-over between the surface and the subsurface (C1–C4).** The groundwater computation decides the amounts of
infiltration and seepage, and the two-layer model splits them into fresh and salt water (an ENCflow-specific
simplification; explanation §7, developer.md §47.5 and §47.9). Of the infiltration $`q^{\mathrm{in}}`$ in one step, the
salt water at the bottom, which touches the bed, enters first (`f_salt_exch = 1` and `2`).

```math
q_s^{\mathrm{in}} = \min\left(q^{\mathrm{in}},\ h_{ss}\right)
```

Of the seepage $`q^{\mathrm{out}}`$, the salt water is taken after the fresh water at the top of the aquifer with
`f_salt_exch = 1` (salt only for what the fresh water cannot supply), and at the salt fraction before the seepage with
`= 2` ($`h_g`$ and $`h_{gs}`$ are the values before the seepage).

```math
q_s^{\mathrm{out},1} = \max\left(0,\ q^{\mathrm{out}} - (h_g - h_{gs})\right),
\qquad
q_s^{\mathrm{out},2} = q^{\mathrm{out}}\,\frac{h_{gs}}{h_g}
```

Their difference is $`(h_g - q^{\mathrm{out}})(h_g - h_{gs})/h_g \ge 0`$, so one seepage releases as much salt water or
more with 2, and the same when the aquifer has no fresh water ($`h_{gs} = h_g`$).

**Final state of C1.** It is uniform with no flow, so infiltration stops at the aquifer capacity $`s_d s_y`$ = 1.5 × 0.2 =
0.3 m, taken first from the bottom salt water of 0.4 m.

```math
H = h_0 - s_d s_y = 0.7\ \mathrm{m},
\quad
H_{ss} = h_{ss}^{0} - s_d s_y = 0.1\ \mathrm{m},
\quad
H_g = H_{gs} = s_d s_y = 0.3\ \mathrm{m}
```

**What C2–C4 look at.** The aquifer of C2 and C3 is entirely salt, so with either rule the water that seeps into the hollow
is salt water ($`H_{ss}/H \to 1`$; 0 with `f_salt_exch = 0`, which does no split). C4 has fresh water on top, and the salt
fraction of the water in the hollow should be larger with the mixing ratio of C4b. The salt-water volume of the closed
domain is kept.

```math
V_s = \sum_{i} \left(h_{ss,i} + h_{gs,i}\right) = \mathrm{const.}
```

The salt-water volume is kept because the flow of the subsurface salt zone is evaluated on the same state (a copy) as the
total lateral flow just before it, and the composition of the outgoing water is that of the upstream cell (explanation §5,
developer.md §47.7). Where the total falls below the salt water, the salt water is trimmed (the consistency clamp
$`h_{ss} \le h`$, $`h_{gs} \le h_g`$), and the trimmed amount is counted in `lost_surf_m3` and `lost_gw_m3` of the ledger
salt.csv (explanation §10). The dry test and the limiter of overshoot use the same saturated-thickness unit
$`b = h_{gs}/s_y`$ as the lateral flow (developer.md §47.2). The weight $`\varepsilon h_{ss}`$ of the salt water collected
in the hollow enters the groundwater head (explanation §8, developer.md §151).

**Sill of the wall (D1, D2).** What crosses an edge along the bed is only the part of the upstream salt
water above the sill $`z_{\mathrm{sill}}`$ (the higher ground of the two sides, and the crest of a levee or seawall) (an
ENCflow rule; explanation §4, developer.md §47.8).

```math
h_u' = \max\left(0,\ h_{ss,u} - \max(0,\ z_{\mathrm{sill}} - z_u)\right),
\qquad
z_{\mathrm{sill}} = \max\left(z_u,\ z_d,\ z_{\mathrm{crest}}\right)
```

In D, $`h_{ss,u} - (z_{\mathrm{crest}} - z_u)`$ = 1.2 − 2 < 0, so the salt water does not cross, and the water surface is
level, so the shallow-water flow does not move either. The final state is the initial one: $`H_{ss}`$ = 1.2 m on the land,
0 on the other side, and $`H`$ 1.2 m on the land and 4.2 m on the other side.

**Equilibrium of seawater intrusion (B).** The driving head of the subsurface salt zone is $`\Phi_s = \eta + \varepsilon\zeta`$,
and $`(1+\varepsilon)\eta_{sea}`$ in a sea cell (the two-zone Dupuit approximation with a sharp interface[^bear79]; the same
equations as MODFLOW SWI2[^bakker13]; explanation §1, §6). Without fresh water $`\zeta = \eta`$, so the equilibrium is the
state in which the water level equals the tide. It is the Ghyben–Herzberg relation without fresh water (the degenerate
form).

```math
(1+\varepsilon)\,\eta = (1+\varepsilon)\,\eta_{sea}
\ \Rightarrow\
\eta = \zeta = \eta_{sea} = 0.5\ \mathrm{m},
\qquad
H_g = H_{gs} = s_y\,(\eta_{sea} - z_b) = 0.2 \times 2.5 = 0.5\ \mathrm{m}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ / H | Surface water depth (total of fresh and salt) | m |
| $`h_{ss}`$ / Hss | Thickness of the salt layer at the bottom of the surface water | m |
| $`h_g`$ / Hg, $`h_{gs}`$ / Hgs | Subsurface storage of the soil layer (total) and its bottom salt water (both as column depth) | m |
| $`z`$, $`z_b = z - s_d`$ | Ground elevation, aquifer base | m |
| $`s_d`$, $`s_y`$ | Soil depth, specific yield | m, — |
| $`\eta`$, $`\zeta`$ | Water table, elevation of the subsurface interface | m |
| $`\varepsilon`$ | Density-difference ratio $`(\rho_s - \rho_f)/\rho_f`$ | — |
| $`\Phi_s`$ | Driving head of the salt water | m |
| $`L`$, $`c`$, $`T`$ | West–east width of the pool, speed of a long internal wave, period of its return trip | m, m/s, s |
| $`q^{\mathrm{in}}`$, $`q^{\mathrm{out}}`$ | Infiltration and seepage in one step (subscript s for the salt part) | m |
| $`z_{\mathrm{sill}}`$, $`z_{\mathrm{crest}}`$ | Sill of the edge, crest of the wall | m |
| $`\eta_{sea}`$ | Tide level | m |
| $`V_s`$ | Salt-water volume of the closed domain (sum of column depths) | m |

## Pass criteria

**1. Regression of A.** `Compare_ref.sh`, called at the end of `Run.sh` and `Run_MPI.sh`, compares `result/Log.txt` with
`reference/Log.txt`. Every number, including the Runge column (column 4), must agree to the last printed digit
(`ULP = 0`, `RTOL = 0`). `param.txt` must also be the same as the reference. The columns of Log.txt are the mean depth S
(total of fresh and salt), Runge, ex_flux, Cn_max, h_max and V_max; there is no salt-water column. This item checks that
the total of the shallow-water flow does not move; it does not judge the salt layer.

**2. Analytical final state of C1** (`Check_exch.py`; all 64 cells).

```math
\frac{\max_i \lvert a_i - a^{\mathrm{ex}} \rvert}{a^{\mathrm{ex}}} < 10^{-12},
\qquad
(a,\ a^{\mathrm{ex}}) = (h,\ 0.7),\ (h_{ss},\ 0.1),\ (h_g,\ 0.3),\ (h_{gs},\ 0.3),\ (h_{ss} + h_{gs},\ 0.4)
```

**3. The water in the hollow of C2 and C3 is salt water.** The hollow P is the cells with z < −0.25 m (the 3 columns × 8
rows at z = −0.5 m = 24 cells).

```math
\frac{\sum_{i \in P} h_{ss,i}}{\sum_{i \in P} h_i} \ge 0.99
```

**4. Salt-water volume of C2 and C3.** The initial salt water $`h_{gs}^{0}`$ is `data_salt/hgs0_slope.txt` (sum 34.56 m).

```math
\left\lvert \frac{\sum_i \left(h_{ss,i} + h_{gs,i}\right)}{\sum_i h_{gs,i}^{0}} - 1 \right\rvert < 10^{-3}
```

**5. C4a and C4b.** With the initial salt water `data_salt/hgs0_slope_half.txt` (sum 17.28 m), the quantity of item 4 must
be below $`10^{-9}`$ (both), and the salt fractions of the water in the hollow must be ordered as follows.

```math
\left(\frac{\sum_{P} h_{ss}}{\sum_{P} h}\right)_{\mathrm{C4b}} > \left(\frac{\sum_{P} h_{ss}}{\sum_{P} h}\right)_{\mathrm{C4a}}
```

**6. Analytical final state of D1 and D2** (`Check_wall.py`). The land L is the cells with z > −1 m, the other side R
the cells with z < −1 m.

```math
\frac{\max_{L} \lvert h_{ss} - 1.2 \rvert}{1.2} < 10^{-12},
\quad
\max_{R} \lvert h_{ss} \rvert < 10^{-12}\ \mathrm{m},
\quad
\frac{\max\left(\max_{L} \lvert h - 1.2 \rvert,\ \max_{R} \lvert h - 4.2 \rvert\right)}{1.2} < 10^{-12}
```

The values of C and D are read from the double-precision saved states (`save_*/state.dat`, `saltwater.dat`).

**7. Consistency of the diagonal share in B** (`Run_sea.sh`; not run by `Run.sh` or the CI). After B, a run of the same
input with `salt_diagratio = 0.0` added must stop (non-zero exit status), and its screen output must contain
`salt_diagratio` and `differs from gw_diagratio` (the salt zone shares the passage widths with the lateral flow of the soil
layer, so a value different from `gw_diagratio` stops as a mismatch; developer.md §98, in Japanese). The equilibrium values
of B are not judged.

## Results

![Results: salt-layer thickness of A, the column of C1, and all checked values](figs/salt.webp)

**Figure 2** (a) West–east profile of the salt-layer thickness of A (row mean). The salt layer travels to and fro as an
internal wave about the analytical final value (dashed): at 300 s the tilt is changing over, and at 600 s the salt water has
moved to the eastern side. (b) Mean of all cells of C1, with the surface stacked upwards and the subsurface downwards as
column depth. All 0.3 m that infiltrated is salt water. (c) Checked values of C1–C4, D1 and D2 (dots) and the tolerances
(grey bands; the vertical line is the limit). Zero is shown with an open dot.

![Results: sections of C2–C4 at 7200 s and the salt water in the hollow](figs/salt_exch.webp)

**Figure 3** (a) Section of C2 at 7200 s. The aquifer stays entirely salt, and the 0.2549 m of water collected in the hollow
is almost entirely salt as well. C3 is the same within 0.1 mm. (b) Sections of C4a and C4b. The water surface rises to
0.344 m and floods the lower slope too. The top of the salt water in the hollow (dashed) is within 1 mm of the bottom in
both. (c) Salt fraction of the water in the hollow: C2, C3 and the tolerance at the top, C4a and C4b at the bottom. (d) Volume
of the surface salt layer (salt.csv); C4a and C4b, orders of magnitude smaller, are in the small panel inside.

| Configuration | Checked quantity | Computed | Tolerance | Result |
|---|---|---|---|---|
| A | Log.txt against the reference | All columns identical at all times (S = 1.00000000000000, h_max 1.0000, V_max 0.0000) | ULP = 0 | pass |
| A | Hss at 600 s (not judged) | 0.202 m at the western end to 0.807 m at the eastern end, mean 0.476190 m (analytical final value 0.476190 m) | — | — |
| C1 | Relative errors of H, Hss, Hg, Hgs, Hss + Hgs | 0, 8.3e-16, 1.9e-16, 1.9e-16, 1.4e-16 | < 1e-12 | pass |
| C2 | Hss/H of the hollow | 0.99993 (H 0.2549 m) | ≥ 0.99 | pass |
| C2 | Salt-volume ratio − 1 | −1.3e-5 (34.56 → 34.559555 m) | absolute value < 1e-3 | pass |
| C3 | Hss/H of the hollow | 1.00000 (1.4e-6 below 1; H 0.2550 m) | ≥ 0.99 | pass |
| C3 | Salt-volume ratio − 1 | −2.4e-7 (34.56 → 34.559992 m) | absolute value < 1e-3 | pass |
| C4a | Salt-volume ratio − 1, Hss/H of the hollow | absolute value 4.4e-16, 0 | < 1e-9 | pass |
| C4b | Same | absolute value 3.3e-15, 0.0010 | < 1e-9, C4b > C4a | pass |
| D1, D2 | Hss on the land, Hss on the other side, H | 0, 0, 0 | < 1e-12 | pass |

- A: the salt layer travels widely to and fro about the final state and has not come to rest by 600 s. H stays 1.0000 m in
  every cell at every output, and the surface salt volume `vol_surf_m3` of the ledger is 840.00000 m³ in all 11 records. The
  salt layer is seen in the figure and the ledger; there is no automatic judgement (criterion 1).
- C1 is the analytical final state within double-precision rounding. The 0.3 m that infiltrated enters from the bottom salt
  water first, and Hgs equals Hg.
- C2 and C3 lose a little salt-water volume. The lost volume (C2 1.8e-3 m³, C3 3.3e-5 m³, out of an initial 138.24 m³) equals
  `lost_surf_m3` of the ledger (the surface consistency clamp). In C3, 83 % of it occurs in the first 300 s, when seepage
  starts into the dry hollow; in C2 only 16 % does, and the rest is lost little by little after the hollow is flooded. This
  configuration has no evapotranspiration or abstraction, and the process that triggers the clamp has not been isolated.
- C4: the hollow of the criteria is only the 3 columns at z = −0.5 m, while the lower 6 columns of the slope (x = 22–34 m)
  are flooded too. In C4a, the fresh water in the upper part of the aquifer supplies all of the seepage, and no salt water
  reaches the surface. In C4b, 0.39 m³ of salt water seeps out by 7200 s and 0.31 m³ infiltrates back from the bottom
  (`seep_m3` and `infil_m3` of the ledger). Hss is 0.8 mm in the hollow (0.844 m deep) and less than 1e-3 mm on the flooded
  slope. The surface salt volume is still growing at 7200 s (Figure 3 (d)); it is not a steady state.
- D1 and D2 stay at the initial state to all digits (land Hss 1.2 m, other side 0, H 1.2 and 4.2 m).

**Calculations not in Run.sh.**

- A continued to 4 hours: half the range of Hss at the western end falls from 0.33 m around 600 s to 0.09 m after 1 hour,
  0.04 m after 2 hours and 0.01 m after 4 hours, approaching the analytical final value. Once the wave is small its period is
  340 s, the same as the 340 s of the theory. There are no measurements to compare the rate of decay with.
- A in the earlier form (`f_salt_current = 0`, a diffusive form without inertia): the salt water spreads without travelling
  back, and Hss at 600 s is 0.4762 m in every cell (the analytical final value to the 0.1 mm of the output).
- B (`Run_sea.sh`): Hg = Hgs = 0.5000 m in every land cell at 40,000 s (developer.md §47.7 and §16.6, in Japanese).
- Without the transfer of blocked diagonal shares of the lateral groundwater flow (`f_gw_opening = 0`; the default is 1):
  the loss of the salt-water volume grows to 2.6e-5 (relative) in C2 and 5.3e-7 in C3. Hss/H of the hollow is 0.9998 in C2,
  1.0000 in C3, 0 in C4a and 0.0009 in C4b. The conductance of the aquifer along the walls changes, and so does the depth of
  the water in the hollow, from 0.2549 m to 0.2495 m (C2).
- Values of the surface-flow rules: Hss/H of the hollow in C4a is 0 with every value tried. In C4b (0.0010 with the defaults)
  it is 0.0003 with `f_scalar_flux = 0`, 0.0009 with `f_advection_donor = 3`, 0.0004 with `f_advection_lateral = 1`, 0.0009
  with `f_advection_bend = 1`, 0.0010 with `f_dry_head_cap = 3`, 0.0003 with these four flow rules together, and 0.0003 with
  the pair `f_dry_head_cap = 2`, `f_advection_lateral = 0`. The rules change this quantity by a factor of about 4, so the
  criteria look only at conservation and the order.
- MPI: the output (for C and D also the saved state in double precision) is byte-identical to the serial run for A and
  C1–C4 on 1, 2 and 4 ranks and for D1 and D2 (4 cells north to south) on 1 and 2 ranks. A saved at 300 s and restarted,
  serially or on 1, 2 or 4 ranks, ends in the same state as the uninterrupted run.

## Limitations

- The regression of A does not look at the salt water. The salt layer and the salt-water volume are checked only in the
  figure and the ledger.
- The surface salt layer does not represent the dissipation of breaking internal waves or the mixing of the layers (brackish
  water). How fast the sloshing decays is set by the interface roughness `salt_ni` and by the numerical term that damps
  cell-to-cell waves, and it is not compared with measurements (the speed of advance and the length of a wedge are compared
  with theory in [test/saltwedge](../../saltwedge/en/README.md); for real rivers the roughness is calibrated with
  observations; "Cautions" in [the fresh/salt two-layer chapter](../../../docs/en/users_guide/salt.md)).
- The split of the exchange is an ENCflow-specific simplification: `f_salt_exch = 1` is the upper bound of the salinisation
  just below the bed, `2` the lower bound. C4 judges only the order; the values themselves depend on the surface-flow rules
  and on the transient state after 2 hours.
- The salt-water volume is not kept where the consistency clamp acts (explanation §10). The decrease in C2 and C3 is an
  example.
- D covers only the static case with the interface below the crest. The case with the interface above the crest and the
  lowering of the crest by a breach (not followed by the salt flow along the bed) are not checked.
- B and the `salt_diagratio` check are not run by `Run.sh` or the CI. The Ghyben–Herzberg relation with fresh water is
  checked in [test/freshlens](../../freshlens/en/README.md), the propagation of the tide in
  [test/gwtide](../../gwtide/en/README.md), the step of the aquifer base in [test/gwsill](../../gwsill/en/README.md), and the
  closure of the ledger and the value of each path in [test/saltledger](../../saltledger/en/README.md).

## How to run

```
make
./Run.sh          # regression of A → C1–C4 (Check_exch.py) → D1, D2 (Check_wall.py); about 11 s of CPU on 1 thread
./Run_MPI.sh 2    # regression of A with MPI (np = 2); ULP = 0 against the serial reference
./Run_sea.sh      # B and the salt_diagratio check (not run by Run.sh; writes result_sea/)
python3 Fig.py    # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

Pass or fail is judged by `Compare_ref.sh` for A (comparison with the reference), `Check_exch.py` for C and
`Check_wall.py` for D, and becomes the exit status of `Run.sh`. The CI runs `./Run.sh` (serial) and `./Run_MPI.sh 2` on
every push, and the nightly CI also runs it in the full serial regression, with MPI np = 1, 2, 4 (the regression of A) and
in the `-fcheck=all` debug build (bit-identity of serial and np = 2). `Fig.py` reads the results of `Run.sh` (`result/`,
`save_exch_*/`, `save_wall_*/`, `result_exch_*/salt.csv`). It does not draw the results of B.

| File | Contents |
|---|---|
| `Run.sh`, `Run_MPI.sh` | Run and regression of A (`ULP = 0`, all columns). `Run.sh` then runs `Run_exch.sh` and `Run_wall.sh` |
| `Run_exch.sh`, `Check_exch.py` | The 5 runs of C1–C4 and criteria 2–5 |
| `Run_wall.sh`, `Check_wall.py` | The runs of D1 and D2 and criterion 6 |
| `Run_sea.sh` | The run of B and criterion 7 |
| `param*.txt` | The nine configurations |
| `data_salt/` | Initial salt water (`hss0.txt`, `hss0_wall.txt`, `hgs0_slope.txt`, `hgs0_slope_half.txt`), topography and soil depth (`z_slope.txt`, `sd_slope.txt`, `z_wall.txt`), masks (`sw.txt`, `rw_wall.txt`, `seaside_wall.txt`) |
| `reference/` | Log.txt and param.txt of A |
| `Fig.py` | Figures 1–3 |

## Related documents

- [Fresh/salt two-layer model](../../../docs/en/users_guide/salt.md) (settings, ledger salt.csv, cautions) and
  [its explanation](../../../docs/en/users_guide/salt_models.md) (§1 basic equations, §3 total and the part inside it,
  §4 surface salt layer, §5 subsurface salt zone, §6 sea boundary, §7 exchange between the surface and the subsurface,
  §8 weight of the ponded salt layer, §10 salt-water volume)
- developer.md §47 (§47.2 unit of the guards, §47.3 verification record, §47.5 split of the exchange, §47.7 state and
  composition used for the salt zone, §47.8 sill of the gravity current, §47.9 mixing ratio), §16.3 (derived experiment of
  seawater drawn in by well pumping), §16.6, §98, §114.4, §151, §266 (the form of the bottom flow with inertia) (in
  Japanese), [docs/swi_plan.md](../../../docs/swi_plan.md) (in Japanese)
- [test/saltwedge](../../saltwedge/en/README.md) (speed of advance and length of a wedge),
  [test/saltledger](../../saltledger/en/README.md), [test/freshlens](../../freshlens/en/README.md),
  [test/gwtide](../../gwtide/en/README.md), [test/gwsill](../../gwsill/en/README.md), example
  [estuary_barrage](../../../examples/estuary_barrage/en/README.md) (the range between f_salt_exch = 1 and 2)

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (Sharp-interface approximation and the Ghyben–Herzberg relation)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46. (A practical implementation of the two-zone sharp-interface method)
