# test/bankhalo — Water levels on both banks equalise over deeply submerged levees, and the result does not depend on the number of ranks when a band boundary crosses the channel

> English mirror of test/bankhalo/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks, in a closed box crossed from north to south by a channel with levees, that the difference between the
water levels on the two banks disappears through flow over the deeply submerged levees. Overflow across a deeply
submerged levee is capped so that it does not overtake the level difference in one step, and the cap reads the
effective plan-area ratio $`a`$ of the cells on both sides of the levee
([channel models](../../../docs/en/users_guide/channel_models.md) §1). `Run_MPI.sh` checks that N ranks give results
byte-identical to one rank when an MPI band boundary crosses the channel
([parallel execution](../../../docs/en/users_guide/parallel.md)).

In both serial configurations the water volume S in the closed box does not change in the 15 digits printed in
Log.txt. The difference between the mean levels of the two banks shrinks in 10 minutes from 50 mm to 0.008 mm
(0.001 mm in the configuration with channel width + section shape σ), and the east bank rises by 23.71 mm to the common
level of 1.47371 m set by the water volume.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and cross-section](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The channel in column 10 runs north–south, and levees (virtual walls) stand between the
channel cells and the cells of both banks. The outer boundary of the box is a wall as well. The solid blue line is the
band boundary for np = 2 and 4 and the dashed orange lines are the band boundaries for np = 4 only; all of them cross
the channel. (b) Cross-section (initial). The levels of 1.50 m on the west bank, 1.475 m in the channel and 1.45 m on the
east bank are about 1 m above the levee crest of 0.5 m, so the levees are deeply submerged. The water of a channel cell is
counted only for the 4 m wide channel inside the cell.

| Item | Value |
|---|---|
| Domain | 200 m × 160 m (20 × 16 cells, Δx = Δy = 10 m), closed box with walls on the outer boundary |
| Channel | column 10 (16 cells from north to south). Bed −1 m, sub-grid channel width W = 4 m, roughness 0.03 |
| Plan-area ratio $`w_f`$ | 0.4 for the channel cells (0.2 at the end rows 1 and 16) and 1 for the bank cells (`A0000.txt` in the results) |
| Banks | ground 0 m, roughness 0.03 |
| Levees | on every edge (diagonals included) between a channel cell and a bank cell. Crest 0.5 m (bank ground + `bank0` = 0.5 m, `f_bank_datum = 1`) |
| Initial state | still water. Levels 1.50 m on the west bank (columns 1–9), 1.475 m in the channel, 1.45 m on the east bank (columns 11–20) |
| Time | Δt = 0.5 s, 10 min |
| Output | maps of water level and depth at the start and after 10 min; `Log.txt` (water volume S) every minute |
| Advection and related rules | defaults (no `&list_enc`) |

| Configuration | Content | $`a`$ of the channel cells after 10 min |
|---|---|---|
| `param.txt` → `result/` | channel width only | 0.4 |
| `param_sect.txt` → `result_sect/` | channel width + section shape σ(h) = (h/D)^0.5 (transition depth D = crest − bed = 1.5 m) | 0.4 × v_h/h = 0.32 |

With np = 2 the bands of the ranks are rows 1–8 and 9–16; with np = 4 each band has 4 rows. On the edges from a cell in
the first row of a band toward the row to the north, the other cell lies in a halo row (a copy of a row of the next
rank). The diagonal edges from a bank cell in the first row of a band to the channel cell to the north-east or
north-west are levee walls, so there the overflow cap reads $`a`$ of the channel cell in the halo row.

## Theory

**Water volume in the closed box.** S in `Log.txt` is the water volume divided by the total area of the valid cells,
expressed as a depth.

```math
S = \frac{1}{N}\sum_{i,j} a_{ij}\,h_{ij},
\qquad
a = g_v\,w_f\,\frac{v_h(h)}{h},
\qquad
w_f = \min\!\left(\frac{W\,L_{ch}}{\Delta x\,\Delta y},\ 1\right)
```

$`L_{ch}`$ is the channel length inside the cell, the sum of half the distances to the neighbouring channel cells
(developer.md §18). It is $`\Delta y`$ for a channel cell in the middle and $`\Delta y/2`$ for an end cell, so the
plan-area ratio is 0.4 and 0.2. $`v_h`$ is the rectangular-equivalent depth (cross-sectional area divided by width):
$`v_h = h`$ in the configuration without the section shape σ, and with σ, for $`h \ge D`$,
([channel models](../../../docs/en/users_guide/channel_models.md) §3)

```math
v_h(h) = h - \frac{m}{m+1}\,D \qquad (h \ge D)
```

The outer boundary is a wall and there is neither rain nor inflow, so S should not change. The initial S is
(144 × 1.50 + 160 × 1.45 + 6.0 × 2.475) / 320 = 1.44640625 m in the width-only configuration; with σ the channel share
becomes 6.0 × 1.975 and S is 1.43703125 m (6.0 is the sum of $`w_f`$ over the 16 channel cells).

**Level after equalisation.** When the water comes to rest, the level in the box equalises to a single value
$`\eta_\infty`$. The channel depth stays above D, so in both configurations a rise $`d\eta`$ of the level adds the volume
$`w_f\,d\eta`$. Conservation of the volume gives

```math
\eta_\infty = \frac{\sum_{i,j} w_{f,ij}\,\eta_{0,ij}}{\sum_{i,j} w_{f,ij}}
= \frac{144 \times 1.50 + 160 \times 1.45 + 6.0 \times 1.475}{304 + 6.0}
= 1.47371\ \mathrm{m}
```

so the east bank rises by 23.71 mm and the west bank falls by 26.29 mm.

**Overflow across a deeply submerged levee.** The unit discharge across a levee follows the Honma weir
formula[^honma40]. With the heights of the levels on both sides above the crest $`h_1 > h_2`$, the submerged-flow
formula applies when $`h_2/h_1 \ge 2/3`$. In this setup $`h_2/h_1`$ is 0.97 or more, so the overflow is submerged
throughout.

```math
q = 0.91\,h_2\sqrt{2g\,(h_1 - h_2)}
```

**Overshoot cap.** The weir formula is an algebraic law without inertia, and its gain $`dq/d\Delta\eta`$ diverges as the
level difference $`\Delta\eta = h_1 - h_2`$ approaches 0. Over a deeply submerged levee the water moved in one step
overtakes the level difference and the flow direction reverses every step, so the discharge is capped as follows
(developer.md §68.29 (C') and §203; a numerical treatment specific to ENCflow).

```math
\lvert q \rvert \le q_{\mathrm{cap}}
= \frac{\lvert \eta_c - \eta_l \rvert\,\Delta x\,\Delta y}{\Delta t\left(\dfrac{b_c}{a_c} + \dfrac{b_l}{a_l}\right)}
```

$`b_c`$ and $`b_l`$ are the lengths of wall bordering the cell, the sum of the lengths carried by its wall edges (for a
straight levee, $`2\Delta y`$ for a channel cell with a wall on both sides and $`\Delta y`$ for a bank cell;
[channel models](../../../docs/en/users_guide/channel_models.md) §1). When every wall edge of both cells carries this
unit discharge, the level difference vanishes exactly in one step. The cap reads $`a`$ of the cells on both sides, so at
a band boundary the N-rank result differs from the one-rank result unless $`a`$ of the cell in the halo row equals the
value held by the owning rank. An estimate with the values of the width-only configuration ($`b_c`$ = 20 m,
$`b_l`$ = 10 m, $`a_c`$ = 0.4, $`a_l`$ = 1) gives a cap of 0.083 m²/s at the initial level difference of 25 mm (between
the channel and a bank), about 1/7 of the 0.62 m²/s of the weir formula. The ratio of the cap to the weir formula
decreases in proportion to $`\sqrt{\Delta\eta}`$, so the discharge across the levees is set by this cap throughout.

**What the results are compared with.** There is no analytic solution for the rate at which the levels equalise. In the
serial runs the case checks a conservation law (S) and the direction of equalisation (the difference between the banks
shrinks and the east bank rises). The treatment at band boundaries is compared with the one-rank result of the same
executable.

| Symbol | Meaning | Unit |
|---|---|---|
| $`S`$, $`N`$ | water volume (as a depth), number of valid cells (320) | m, — |
| $`a`$ | effective plan-area ratio (factor converting depth to volume) | — |
| $`g_v`$ | building porosity (1 in this case) | — |
| $`w_f`$, $`W`$, $`L_{ch}`$ | plan-area ratio of the channel, channel width (4), channel length inside the cell | —, m, m |
| $`h`$, $`v_h`$, $`D`$, $`m`$ | depth, rectangular-equivalent depth, transition depth (1.5), section-shape exponent (0.5) | m, m, m, — |
| $`\eta`$, $`\eta_0`$, $`\eta_\infty`$ | water level, initial level, level after equalisation | m |
| $`h_1`$, $`h_2`$ | heights of the levels on both sides of the levee above the crest (higher side, lower side) | m |
| $`q`$, $`q_{\mathrm{cap}}`$ | unit discharge across the levee, its cap | m²/s |
| $`c`$, $`l`$ | channel cell, bank cell (subscripts) | — |
| $`b_c`$, $`b_l`$ | length of wall bordering the cell (sum of the lengths carried by its wall edges) | m |
| $`\Delta t`$, $`\Delta x`$, $`\Delta y`$ | time step (0.5), grid spacing (10) | s, m |
| $`g`$ | gravitational acceleration (9.8) | m/s² |

## Pass criteria

`Check_bankhalo.py` checks the following three items for each of `result/` and `result_sect/`. $`\bar\eta_W`$ and
$`\bar\eta_E`$ are the mean levels of the west bank (columns 1–9) and the east bank (columns 11–20) over all 16 rows;
subscript 0 is `E0000.txt` (initial) and 1 is `E0001.txt` (after 10 min).

**1. The water volume in the closed box is conserved.** $`S_0`$ and $`S_\mathrm{end}`$ are the first and last rows of
the S column in `Log.txt`.

```math
\lvert S_\mathrm{end} - S_0 \rvert \le 10^{-12}\,\lvert S_0 \rvert
```

**2. The level difference between the banks shrinks to less than half.**

```math
d_1 < 0.5\,d_0,
\qquad
d = \bar\eta_W - \bar\eta_E
```

**3. The level of the east bank rises by more than 5 mm.**

```math
\bar\eta_{E,1} > \bar\eta_{E,0} + 0.005\ \mathrm{m}
```

**Independence of the number of ranks (`Run_MPI.sh`).** Both configurations are run with N ranks (default 2; there are
16 rows, so N ≤ 8) and with one rank (the same executable `encflow_mpi`), and `Log.txt`, `E0001.txt` and `H0001.txt` are
compared byte for byte with `cmp`. Any difference fails. Items 1–3 are also applied to the N-rank results. In the serial
`Run.sh` the halo rows lie outside the domain, so the treatment at band boundaries cannot be checked there.

There is no comparison with a reference.

## Results

![Results: levels on both banks, items 2 and 3, water volume](figs/result.webp)

**Figure 2** Results of the two serial configurations. (a) Level of each column (mean over the 16 rows). The dotted line
is the initial state and the dashed line is the common level set by the volume. (b) Items 2 and 3. The grey bands are the
allowed ranges, and the black ticks mark the rise of the east bank set by the volume. (c) Item 1. S does not change in
the printed digits, so zero is drawn at 1e-17.

| Item | Width only (`result`) | Width + σ (`result_sect`) | Allowed |
|---|---|---|---|
| 1 Water volume S | 1.44640625000000 m (same in all 11 rows) | 1.43703125000000 m (same) | relative 1e-12 |
| 2 Level difference $`d_0 \to d_1`$ | 0.0500 → 0.0000081 m | 0.0500 → −0.0000014 m | $`d_1`$ < 0.025 m |
| 3 Mean level of the east bank | 1.4500 → 1.4737100 m (+23.71 mm) | 1.4500 → 1.4737125 m (+23.71 mm) | more than +5 mm |
| For reference: mean level of the west bank | 1.5000 → 1.4737181 m | 1.5000 → 1.4737111 m | common level 1.47371 m |

- In both configurations the levels of both banks equalise within 0.01 mm to the common level of 1.47371 m set by the
  volume. The rise of the east bank, 23.71 mm, equals the value set by the volume.
- After 10 minutes the water still moves a little. The levels of the cells spread over 1.4734–1.4741 m
  (1.4734–1.4740 m with σ), and the maximum velocity in `Log.txt` is 0.0043 m/s (0.0035 m/s with σ).
- The level maps are written to 0.1 mm, so the values of $`d_1`$, 0.008 and −0.001 mm, are smaller than the output
  digits. They only show that the difference between the bank means has shrunk below the output resolution.
- The allowed ranges of items 2 and 3 (25 mm and 5 mm) are wide compared with the results (0.008 mm or less and
  23.71 mm); they only check the direction of equalisation.

## Limitations

- The rate of equalisation is not judged. In this setup the discharge across the levees is set by the overshoot cap,
  so the rate is set by a numerical cap rather than by the weir formula.
- Over deeply submerged levees, the lateral exchange of momentum across the wall (shear between the channel flow and
  the bank flow) is not counted, which is an approximation
  ([channel models](../../../docs/en/users_guide/channel_models.md) §1). This case is a flow toward still water and does
  not examine the effect of that approximation.
- The effect of the overshoot cap itself (that the flow direction stops reversing every step) is examined by
  `param_lev5_s3.txt` in test/chichibu (developer.md §68.29).
- In the σ configuration too, the channel depth stays above the transition depth D, and the section shape only changes
  $`a`$ through $`v_h/h`$. The treatment of depths below D is not exercised.
- The halo exchange of $`a`$ changed by the porosity feedback of building collapse (`m_bldgdebris`) is a treatment of the
  same kind but is not checked by this case (developer.md §128).
- There is only one grid, one time step and one levee height.

## How to run

```
make
./Run.sh            # serial (a few seconds for the two configurations)
./Run_MPI.sh 2      # MPI (byte comparison of N ranks with one rank; N up to 8)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

There is no comparison with a reference. Pass or fail is decided by `Check_bankhalo.py` (items 1–3) and by the byte
comparison in `Run_MPI.sh`.

| File | Content |
|---|---|
| `make_bankhalo.py` | makes the inputs (ground `bh_z.txt`, channel mask `bh_rw.txt`, channel width `bh_w.txt`, initial level `bh_e.txt`); shares its constants with `Fig.py` |
| `param.txt`, `param_sect.txt` | parameters of the two configurations |
| `Run.sh` | generates the inputs, runs the two configurations serially, items 1–3 |
| `Run_MPI.sh [N]` | runs with N ranks and one rank and compares `Log.txt`, `E0001.txt` and `H0001.txt` byte for byte; items 1–3 too |
| `Check_bankhalo.py` | items 1–3 |
| `Fig.py` | Figures 1 and 2 |
| `result/`, `result_sect/` | results. `Run_MPI.sh` writes the one-rank results to `result_np1/` and `result_sect_np1/` |

## Related documents

- [Channels](../../../docs/en/users_guide/channel.md) — specifying levees (virtual walls), sub-grid channel width and
  section shape
- [Channel models](../../../docs/en/users_guide/channel_models.md) §1 (levees and the overflow overshoot cap), §2
  (sub-grid channel width), §3 (section shape)
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §1 — the Honma formula
- [Parallel execution](../../../docs/en/users_guide/parallel.md) — band decomposition and halos
- developer.md §128 (halo rows of the effective plan-area ratio $`a`$), §68.29 and §203 (overflow overshoot cap), §18
  (plan-area ratio)
- [test/wallpond](../../wallpond/en/README.md) — a pond behind a virtual wall and the advection term

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
