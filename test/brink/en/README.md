# test/brink — Free overfall at a pond outlet, and the upwind value on the edge just after a bend (f_advection_bend)

> English mirror of test/brink/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A verification case that compares, in a one-cell-wide channel, the water-surface profile of flow dropping from a level pond
over a step, and the position of the hydraulic jump in a pond below a drop, with 1-D open-channel theory (critical flow at the
brink, gradually varied flow profiles, conservation of momentum across the jump). It also checks that the upwind value on the
edge just after a bend in the momentum-conserving advection (`f_advection_bend` in `&list_enc`;
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4) gives the flow no energy head above the pond where the
channel shifts by one row diagonally, leaves the uniform-flow depth unchanged, and keeps the water surface of junction ponds
steady.

In the straight channel the pond depth is within ±1.2 % of theory 125 m or more upstream of the brink, and the apron is 4 to
10 % deeper than the lossless theory. When the channel shifts diagonally just before the brink, with 0 the energy head on the
apron is 8.6 to 29.5 m above the pond; with 1 and the default 2 it is 2.5 to 3.5 m below the pond. The jump in the pond
below a drop forms 50 to 112 m (1 to 2 cells) upstream of theory even in the straight channel. In the junction pond where
the main stream enters straight, 0 combined with `f_advection_lateral = 0` on the lateral faces keeps oscillating with a
range of 0.45 to 1.47 m under a constant inflow (1 and 2 are steady).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: profiles of the brink channel and of the channel with a pond below the drop, plans of the diagonal shifts](figs/setup.webp)

**Figure 1** Setup of the one-cell-wide channels. (a) Profile of the brink channel (straight, st). Blue is the theoretical
surface at stage 2 (unit discharge of the sources 80 m²/s), the dots are the positions where items 2 and 7 compare the pond
depth, and the thick line is the transect (the column of the second apron cell). (b) Profile of the channel with a pond below
the drop (straight, ps) and the theoretical jump position at stage 2. (c)–(f) Plans of the places where the channel shifts by
one row diagonally (north up). The orange arrow is the diagonal link; dg and pb shift just before the drop, pf just after the
foot cell of the drop.

![Setup: plans of the uniform-flow channels and the junction ponds](figs/setup_wide.webp)

**Figure 2** Setup of the uniform-flow channels and the junction ponds. (a) One-cell-wide channel of alternating east and
north-east links (sr). The black outline is the reach of items 10 and 11. (b) West end of the straight channel two cells
wide (wd). A diagonal link along the bank has a wall upwind on its line. (c)(d) Junction ponds (jp, jt). A–D are the pond
cells (A is the head of the dead-end bay), W the west channel, M the main channel, the thick line the transect, and S and N
in jp are shelves 9 m and 6 m above the pond. In jp the main stream enters D diagonally from the south-west; in jt it enters
D straight from the south and turns east at B, where it meets the bank.

| Item | Value |
|---|---|
| Grid | Δx = 50 m (100 m for the junction ponds). Brink channel 39 × 12, channel with a pond below the drop 51 × 12, sr 80 × 39, wd 80 × 8, junction ponds 18 × 13 cells |
| Brink channel | level pond (bed 20 m, 20 cells) → 3 m drop → level apron (5 cells) → outflow reach of slope 2 % (12 cells) |
| Channel with a pond below the drop | upper pond (12 cells) → 3 m drop → level lower pond (20 cells) → 3 m drop → apron (5 cells) → outflow reach |
| Uniform-flow channels | slope 0.005 along the path. sr alternates east and north-east links; wd is straight, two cells wide in rows 4 and 5 |
| Junction ponds | level pond (bed 100 m). The west channel (slope 0.2) drops 15 m into A, the main channel (slope 0.1) drops 36 m into D, and the outlet turns diagonally twice from C via E and F and drops 26 m |
| Banks, roughness | the banks are dry ground at bed + 200 m (+ 300 m for the junction ponds), so no water leaves the channel. n = 0.02 (0.03 for sr and wd) |
| Inflow | brink and pond-below-drop channels: sources in the two upstream cells of the pond, 2,000, 4,000 and 6,000 m³/s (unit discharge 40, 80 and 120 m²/s). Junction ponds: sources of 60, 130 and 250 m³/s (west) and 150, 450 and 450 m³/s (main). Each stage ramps up over 10 min and is held for 30 min. sr: section inflow of 200 m³/s at the west end; wd: 400 m³/s into the two west-end cells |
| Boundaries, initial state | free outflow at the east edge, walls on the other edges. Initially dry |
| Time step, duration | brink and pond-below-drop channels 0.75 s and 120 min, junction ponds 2.5 s and 120 min, sr and wd 2.0 s and 75 min |
| Output | probes (every channel cell; for the junction ponds A–F and the last cell of each channel) and the transect discharge every 60 s (5 s for the junction ponds). For sr and wd, the depth map at 75 min |

| Configuration | Channel | f_advection_bend | Items |
|---|---|---|---|
| st0, st1 | straight brink | 0, 1 | 1–4 (st0), 5 (st1) |
| dg1, dg0 | shifts diagonally by one row just before the brink | 1, 0 | 6–8 (dg1), 9 (dg0; record) |
| sr0, sr1 | uniform-flow channel of alternating east and north-east links | 0, 1 | 10, 11 |
| ps1 | pond below the drop, straight | 1 | 12–14 |
| pf1, pf0 | same, shifts diagonally by one row just after the foot cell | 1, 0 | 15 (pf1), 16 (pf0; record) |
| pb1, pb0 | same, shifts diagonally by one row just before the first drop | 1, 0 | 17 (pb1), 18 (pb0; record) |
| wd0, wd1 | straight uniform-flow channel two cells wide | 0, 1 | 19 |
| jp0, jp1 | junction pond, main stream entering diagonally | 0, 1 | 20 (jp0), 21 (jp1) |
| jt0, jt1 | junction pond, main stream entering straight | 0 (with `f_advection_lateral = 0`), 1 | 22 (jt0; record), 23 (jt1) |

The table shows the old group (17 configurations), which sets the other three advection switches to the old combination of
values (`f_advection_donor = 3`, `f_advection_lateral = 1`, `f_dry_head_cap = 3`). The new group (17 configurations) uses
the default four-value combination (4, 2, 4): the 0 configurations add an n to the name (`st0n`, `dg0n`, `sr0n`, `pf0n`,
`pb0n`, `wd0n`, `jp0n`, `jt0n`) and the 1 configurations replace the 1 with 2 (`st2`, `dg2`, `sr2`, `ps2`, `pf2`, `pb2`,
`wd2`, `jp2`, `jt2`; `f_advection_bend = 2`). Every configuration sets all four switches explicitly (none relies on the
defaults). Items 9, 16, 18 and 22 of the 0 configurations record the behaviour of 0; 9 and 16 also confirm that items 6 and
15 can tell the difference. `make_brink.py` writes the input topography.

## Theory

**Brink and the profiles of the pond and the apron.** In 1-D steady flow in a wide rectangular section, flow of unit
discharge $`q`$ passes the critical depth at the brink; the level pond carries a drawdown profile (H2) upstream of the brink,
and the apron carries supercritical flow decelerated by friction from just below the brink (H3)[^chow59].

```math
h_c = \left(\frac{q^2}{g}\right)^{1/3},\qquad
\frac{dh}{dx} = \frac{-S_f}{1 - \mathrm{Fr}^2},\qquad
S_f = \frac{n^2 q^2}{h^{10/3}},\qquad
\mathrm{Fr} = \frac{q}{h\sqrt{g h}}
```

$`x`$ points downstream. The supercritical flow on the apron starts, just below the brink, from the depth whose specific
energy above the bed is $`1.5\,h_c + \Delta z`$ ($`\Delta z`$ is the drop; no loss at the brink). The energy head

```math
E = z_b + h + \frac{(q/h)^2}{2g}
```

decreases along the flow by friction and never increases. `make_brink.py` integrates these numerically and gives the
theoretical depths $`h_\mathrm{H2}`$ and $`h_\mathrm{H3}`$ at the cell centres. For the channel two cells wide (wd) the
theory is the Manning normal depth $`h_n = (q\,n/\sqrt{S})^{3/5}`$ = 1.37347 m[^chow59].

**Jump position.** In the pond below a drop, a hydraulic jump forms between the supercritical flow from the foot (H3) and
the subcritical flow extending upstream from the second drop (H2). Momentum is conserved across the jump, so the theoretical
jump position $`x_{j,\mathrm{th}}`$ is where the momentum functions (specific force per unit width) of the two sides are
equal[^chow59].

```math
M(h) = \frac{q^2}{g h} + \frac{h^2}{2},\qquad
M\bigl(h_\mathrm{H3}(x_{j,\mathrm{th}})\bigr) = M\bigl(h_\mathrm{H2}(x_{j,\mathrm{th}})\bigr)
```

With the given discharges it lies 154, 306 and 458 m from the foot (Figure 1 (b) shows the 306 m of stage 2); with the transect discharge at the end of each stage it lies 154, 307 and 459 m. The model jump position
$`x_j`$ is where the Froude number, linearly interpolated between the cell centres of the lower pond, equals 1 (measured from
the first drop). It is 0 if the foot cell is subcritical, and "none" if the flow stays supercritical to the end of the lower
pond.

**Upwind value on the edge just after a bend.** The momentum-conserving advection (schemes 2 and 3) takes the velocity
$`\bar u`$ on the face where flow enters the control volume of an edge from the edge one step upstream on the same line. A
face whose upstream cell (the donor) is a wall or dry is one where the flow turns in from the side (the edge just after a
bend). `f_advection_bend = 0` sets this face to $`\bar u = u_e`$ (the velocity of the control volume itself). It makes no
loss in a bend where the velocity does not change along the path, but where the bend coincides with an acceleration (a pond
outlet, just before a brink) the velocity rises until the water-surface slope balances friction, and at a deceleration (the
foot of a drop) the momentum of the falling flow is lost. 1 (and the default 2) builds the following path value from the
water that actually flows into the face cell (specific to ENCflow; developer.md §110.10).

```math
\bar u = u_e + f\left(\sigma\,\frac{f\,Q_\mathrm{in}}{W_e\,\breve h_\mathrm{in}} - u_e\right),\qquad
\breve h_\mathrm{in} = \frac{\sum_l Q_l\,s_l\,h_{e,l}}{\sum_l Q_l\,s_l},\qquad
f = \frac{Q_e}{Q_\mathrm{out}}
```

The first term in the parentheses is "the velocity the part of the inflow that turns onto this edge would have if it flowed
across the width of this edge at its inflow depth". If the depth does not change along the path, $`\bar u = u_e`$ (the same
as 0: no loss in a uniform-flow bend); where the depth decreases (acceleration) it is smaller than $`u_e`$ (the inertia the
acceleration needs), and where the depth increases (deceleration) it is larger (the momentum from upstream). The velocity of
the inflowing link is not used directly, because a diagonal link passes 0.707 times the width of an axis link and carries
1.41 times the velocity even in uniform flow (items 10 and 11). An edge that carries only part of the outflow of the face
cell ($`f \ll 1`$) is nearly the same as 0; faces whose inflow is less than $`\varepsilon`$ times the outflow, and inflow
from sea cells, are treated as in [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4.

**When the inflow line continues.** When the line of the inflow continues past the face cell (the neighbour on the far side
of inflow link $`l`$ belongs to the same water body as the face cell), the ordinary upwind carries the momentum of that
inflow to the next edge on the same line. To avoid adding the same momentum again to this edge, which turns away, the inflow
depth is bounded from below by this edge's depth $`h_e = Q_e/(W_e\,\lvert u_e\rvert)`$ (developer.md §110.16).

```math
h'_{e,l} = \beta_l\,h_{e,l} + (1-\beta_l)\max(h_{e,l},\,h_e),\qquad
\beta_l = 1 - \min\!\left(1,\ \frac{h_o}{\varepsilon\,h_f}\right)
```

In a one-cell-wide channel the line of the inflow ends at a wall, so $`\beta_l = 1`$ and the formula above applies unchanged.
This treatment matters for water surfaces two or more cells wide: the junction ponds (items 20–23; in the channel two cells
wide only near the outflow end).

**Acceleration from the speed of the arriving water (2).** On top of the rule of 1, 2 counts, with an advection term in
energy-head-conserving form, the acceleration by which the edge velocity exceeds the speed of the arriving water on the same
face (the acceleration of several inflows merging and leaving fast; specific to ENCflow; the formula is in
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4, developer.md §113.1 and §113.9).

**What is compared.** Theory exists for the straight channels (items 1–4, 12–14) and for uniform flow in the channel two
cells wide (item 19). The diagonally shifting channels are checked by the energy head not exceeding that of the pond the flow
leaves (items 6, 17) and by comparison with the straight channel (item 15); the channel of alternating links and the
junction ponds by comparing 0 with 1 and by settling to a steady state (items 10, 11, 20–23).

| Symbol | Meaning | Unit |
|---|---|---|
| $`q`$ | unit discharge (transect discharge ÷ Δx) | m²/s |
| $`h`$, $`h_c`$, $`h_n`$ | depth, critical depth, normal depth | m |
| $`h_\mathrm{H2}`$, $`h_\mathrm{H3}`$ | theoretical depths of the pond drawdown and of the supercritical flow on the apron and in the lower pond (cell centres) | m |
| $`z_b`$, $`\Delta z`$, $`E`$ | bed, drop (3 m), energy head | m |
| $`S_f`$, $`S`$, $`n`$ | friction slope, bed slope, Manning roughness coefficient | —, —, $`\mathrm{s\,m^{-1/3}}`$ |
| $`\mathrm{Fr}`$, $`M`$ | Froude number, momentum function | —, m² |
| $`x_j`$, $`x_{j,\mathrm{th}}`$ | model and theoretical jump positions (from the first drop) | m |
| $`u_e`$, $`\bar u`$, $`\sigma`$ | edge velocity, upwind value on the inflow face, +1 if the positive direction of this edge points out of the face cell and −1 if into it | m/s, m/s, — |
| $`Q_l`$, $`s_l`$, $`h_{e,l}`$ | discharge, speed and edge depth of a link flowing into the face cell | m³/s, m/s, m |
| $`Q_e`$, $`W_e`$, $`Q_\mathrm{out}`$ | discharge and passing width of this edge, total outflow of the face cell | m³/s, m, m³/s |
| $`h_o`$, $`h_f`$, $`\varepsilon`$ | depth of the neighbour on the far side of the inflow line, depth of the face cell, `p_adv_donor_eps` (default 0.1) | m, m, — |

## Pass criteria

The verdict is given by `Check_brink.py` (argument `old` for the old group, `new` for the new group); there is no
comparison with a reference (Compare_ref.sh). Items 1–4, 6–9 and 12–18 use the probe depth $`h`$ and the transect discharge
$`Q`$ ($`q = Q/\Delta x`$) at the end of each of the three stages (the records nearest 40, 80 and 120 min); the theoretical
depth of the $`k`$-th apron or lower-pond cell is the value at $`(k - 0.5)\,\Delta x`$ from the drop. Items 10, 11 and 19 use
the depth map at 75 min, and items 20–23 the mean $`\bar h`$ and range $`R`$ (maximum − minimum) of the depth in the four
pond cells A–D over the last 10 min of each stage (30–40, 70–80 and 110–120 min).

| Item | Configuration | Criterion |
|---|---|---|
| 1 | st0 | against the source discharge $`Q_\mathrm{in}`$: $`\lvert Q/Q_\mathrm{in} - 1\rvert \le 0.015`$ |
| 2 | st0 | pond depth: $`\lvert h/h_\mathrm{H2} - 1\rvert \le 0.02`$ (125, 225, 475 and 725 m upstream of the brink), $`\le 0.04`$ (75 m upstream) |
| 3 | st0 | apron cells 1–4: $`0.95 \le h/h_\mathrm{H3} \le 1.12`$ |
| 4 | st0 | same: $`\mathrm{Fr} > 1.2`$ |
| 5 | st1 | all probes, all records: $`\lvert h - h_\mathrm{st0}\rvert \le 10^{-9}`$ m |
| 6 | dg1 | apron cells 1–4: $`E - E_\mathrm{pond} \le 0.2`$ m ($`E_\mathrm{pond}`$ at the cell 475 m upstream of the brink) |
| 7 | dg1 | pond depth: $`\lvert h/h_\mathrm{H2} - 1\rvert \le 0.06`$ (125, 225, 475 and 725 m upstream) |
| 8 | dg1 | apron cells 1–4: $`1.00 \le h/h_\mathrm{H3} \le 1.30`$, $`\mathrm{Fr} > 1.1`$ |
| 9 | dg0 | first apron cell: $`E - E_\mathrm{pond} > 5`$ m |
| 10 | sr0, sr1 | mean depth of path cells 33–64: $`\lvert \bar h_1/\bar h_0 - 1\rvert \le 0.01`$ |
| 11 | sr1 | same reach: $`(h_\mathrm{max} - h_\mathrm{min})/\bar h \le 0.04`$ |
| 12 | ps1 | jump position: $`-150 \le x_j - x_{j,\mathrm{th}} \le 25`$ m |
| 13 | ps1 | from 3 cells below the jump cell to cell 18 of the lower pond (125 m upstream of the second drop): $`\lvert h/h_\mathrm{H2} - 1\rvert \le 0.02`$ |
| 14 | ps1 | foot cell: $`0.95 \le h/h_\mathrm{H3} \le 1.18`$, $`\mathrm{Fr} > 1`$ |
| 15 | pf1 | against ps1: $`\lvert x_j - x_{j,\mathrm{ps1}}\rvert \le 50`$ m, foot cell $`\lvert h/h_\mathrm{ps1} - 1\rvert \le 0.05`$, from the first cell of item 13 to the end of the lower pond $`\le 0.015`$, upper-pond columns 5–12 $`\le 0.01`$ |
| 16 | pf0 | foot cell subcritical ($`x_j = 0`$) and $`h/h_\mathrm{ps1} > 1.5`$ |
| 17 | pb1 | lower-pond cells 1–4: $`E - E_\mathrm{up} \le 0.2`$ m ($`E_\mathrm{up}`$ at the cell 325 m upstream of the first drop); the jump lies in the lower pond and $`x_j \le x_{j,\mathrm{ps1}} + 50`$ m |
| 18 | pb0 | no jump in the lower pond, or $`x_j - x_{j,\mathrm{ps1}} > 250`$ m |
| 19 | wd0, wd1 | mean depth of rows 4–5, columns 33–64: $`\lvert \bar h/h_n - 1\rvert \le 0.002`$ (0 and 1), $`\lvert \bar h_1/\bar h_0 - 1\rvert \le 10^{-4}`$ |
| 20 | jp0 | mean transect discharge against the total source discharge: $`\lvert \bar Q/(Q_W + Q_M) - 1\rvert \le 0.015`$; A–D $`R \le 0.05`$ m |
| 21 | jp1 | A–D $`R \le 0.05`$ m, $`\lvert \bar h - \bar h_\mathrm{jp0}\rvert \le 0.10`$ m |
| 22 | jt0 | at A $`R > 0.3`$ m |
| 23 | jt1 | A–D $`R \le 0.10`$ m |

The new group is judged on the same items, reading each 0 configuration as the one with an n added and each 1
configuration as the 2 configuration. The limits are the same except for item 21, which is 0.20 m (the acceleration of the
two merging inflows leaving the pond outlet fast, which the energy-form term of 2 counts; an upper limit with a margin over
the present values). None of the limits is derived from theory; they allow for the loss at the brink, the bend loss and the
width of the numerical jump.

## Results

The 34 runs of `Run.sh` pass all 23 items in both groups ("PASS" for both the old and the new group).

![Results: water level and energy head in the brink channel, ratios to theory, lower-pond depth, jump position](figs/result.webp)

**Figure 3** Results of the one-cell-wide channels. (a) Water level in the brink channel at the end of stage 2 (80 min) and
the 1-D theory. (b) Energy head from the pond to the apron (difference from the cell 475 m upstream of the brink). Grey is
the allowance of item 6, the dashed line the lower limit of item 9. (c) st0 depth / theory − 1 (items 2, 3; grey: allowance).
(d) Depth / theory − 1 for dg1 (solid) and dg2 of the new group (dashed, open markers) (items 7, 8). (e) Depth in the lower
pond at the end of stage 2 and the 1-D theory including the jump. (f) Jump position (grey: allowance of item 12; open markers:
pf2 and pb2 of the new group; pb0, with no jump in the lower pond, is drawn at 1,000 m).

![Results: depth in the uniform-flow channels, depth time series and ranges in the junction ponds](figs/result_wide.webp)

**Figure 4** Results of the uniform-flow channels and the junction ponds. (a) Depth at 75 min (80 cells along the path; wd
is the mean of its two cells). Grey is the reach of items 10, 11 and 19, the dashed line the normal depth of wd. (b)(c) Depth
at A, the head of the bay, over time (grey: last 10 min of each stage, where the range is taken). (d) Largest depth range in
the four pond cells (log axis; the dashed lines are the thresholds of items 20–23).

| Item | Old group (in stage order) | New group |
|---|---|---|
| 1 discharge ÷ source − 1 | −0.12, +0.04, +0.74 % | same |
| 2 pond depth ÷ theory − 1 | 75 m upstream −0.1, −1.5, −2.8 %; 125 to 725 m upstream −0.7 to +1.2 % | same |
| 3 apron depth ÷ theory | 1.08–1.10, 1.06, 1.04–1.05 | same |
| 4 apron Froude number | 1.50 to 1.90 | same |
| 5 st1 − st0 depth | 0 | 0 |
| 6 dg1 apron − pond energy head | −2.6 to −3.3, −2.5 to −3.1, −2.5 to −3.0 m | −2.8 to −3.5, −2.9 to −3.4, −2.9 to −3.3 m |
| 7 dg1 pond depth ÷ theory − 1 | −2.3 to −0.2, −3.5 to −0.5, −4.2 to −0.6 % | +0.9 to +2.1, +0.4 to +1.5, −0.3 to +1.4 % |
| 8 dg1 apron depth ÷ theory, Froude number | 1.21–1.25, 1.17–1.20, 1.16–1.18; 1.27 to 1.62 | 1.24–1.28, 1.22–1.24, 1.20–1.23; 1.21 to 1.56 |
| 9 dg0 first apron cell − pond energy head | +8.6, +19.5, +29.5 m | same |
| 10 sr1 ÷ sr0 mean depth − 1 | −0.31 % (1.5191 m and 1.5238 m) | same |
| 11 sr1 depth range ÷ mean | 2.3 % (sr0: 2.9 %) | 2.3 % |
| 12 ps1 jump position (theory) | 104 m (154 m), 218 m (307 m), 347 m (459 m) | same |
| 13 ps1 below the jump ÷ theory − 1 | +0.3 to +1.1, +0.1 to +0.5, −1.2 to +0.3 % | same |
| 14 ps1 foot depth ÷ theory, Froude number | 1.14, 1.05, 1.04; 1.78, 1.75, 1.65 | same |
| 15 pf1 jump position (difference from ps1), pf1 ÷ ps1 depth − 1 | 125 m (+21 m), 213 m (−5 m), 328 m (−19 m); foot +2.9, +2.5, +1.7 %, below the jump within 0.6 %, upper pond within 0.2 % | same |
| 16 pf0 foot depth (ps1) | 7.84 m (3.73 m), 11.59 m (5.98 m), 14.61 m (8.14 m); subcritical | same |
| 17 pb1 lower − upper pond energy head, jump position | −3.3 to −2.5, −3.3 to −2.5, −3.3 to −2.6 m; 47, 61, 74 m | −3.4 to −2.6, −3.4 to −2.6, −3.3 to −2.6 m; 39, 44, 47 m |
| 18 pb0 jump position | 636 m, none, none | same |
| 19 wd depth ÷ normal depth − 1 | +0.003 % (1.37350 m); difference between 0 and 1: 0 | same |
| 20 jp0 discharge difference, largest range | −0.01, 0.00, 0.00 %; 0.000 m | −0.01, 0.00, 0.00 %; 0.001 m or less |
| 21 jp1 largest range, difference from jp0 | 0.001 m or less; +0.03 to +0.04, +0.03 to +0.06, +0.05 to +0.07 m | 0.001 m or less; +0.06 to +0.07, +0.05 to +0.13, +0.09 to +0.15 m |
| 22 jt0 range at A | 0.51, 0.73, 1.47 m | 0.45, 0.78, 1.31 m |
| 23 jt1 largest range | 0.011, 0.000, 0.000 m | 0.005, 0.000, 0.000 m |

- **The straight channel agrees with theory.** The apron is deeper than the lossless theory by the head lost at the brink
  (the energy head of the first apron cell is 0.6 to 0.9 m below theory). st0n and st2 of the new group give the same depths
  (a cell whose discharge is given by a source is, like a stage-boundary cell, not counted as water starting from rest;
  developer.md §113.9).
- **The cell just before the brink is not judged.** Its depth is 0.63 to 0.70 times the critical depth, and the 1-D energy
  head from this depth and the transect discharge is 1.5, 1.7 and 2.0 m above the pond (Figure 3 (b); +0.6 m for dg1). The
  1-D formula assumes hydrostatic pressure and does not apply just above the brink, where the streamlines curve.
- **With 0 the diagonal channel creates energy head.** In dg0 the diagonal edge and the brink edge after it have a wall
  upstream, so their advection term is 0 and the velocity is set by the balance of the water-surface slope and friction
  (depth 2.1 to 4.0 m and velocity 19 to 30 m/s on the first apron cell; pond depth 225 m upstream of the brink 4 to 7 %
  shallower than theory). With 1 (dg1) the apron is 0.4 to 1.1 m deeper than in the straight channel and the energy head is
  0.4 to 1.4 m lower (the bend loss).
- **In the straight channel with a pond below the drop, the jump forms 1 to 2 cells upstream of theory.** Because of the head
  lost at the brink the supercritical flow at the foot is 4 to 14 % deeper (slower) than theory, and the numerical jump is 3
  to 4 cells wide.
- **With 1 and 2, a diagonal shift just after the foot gives the same profile as the straight channel.** With 0 (pf0) the
  edge just after the bend at the foot receives none of the momentum of the falling flow: the foot cell becomes subcritical
  and mounds 0.06 to 0.20 m above the next cell, and the supercritical reach disappears. The first drop is also drowned: the
  depth of the cell before the drop becomes 5.1, 8.7 and 11.8 m (3.5, 5.9 and 8.0 m in the straight channel).
- **With a diagonal shift just before the drop, even 1 and 2 do not reproduce the straight channel.** The bend loss weakens
  the supercritical flow and the jump forms 57 to 300 m upstream of its position in the straight channel. With 0 (pb0) the
  supercritical flow that gained energy head at the bend sweeps the jump away (to 636 m, or out of the lower pond).
- **The uniform-flow depth does not change between 0 and 1 or 2.** In sr the depth alternates between 1.50 and 1.55 m on the
  east and north-east links, and the mean is 11 % deeper than the normal depth of a straight channel (1.373 m; this test has
  no theory for the normal depth of this channel). In wd the depth rises over about the last 8 cells towards the free-outflow
  boundary at the east end (1.43 m in the last cell), and the first 6 cells of sr are the rise from the section inflow (both
  outside the judged reach).
- **With 1 and 2 the junction ponds settle to a steady state.** The shallow, fast inflow dropping into A, the head of the bay,
  continues through A to B on the same line, and the ordinary upwind carries its momentum to the A–B edge. The path value
  bounds the depth of an inflow whose line continues from below by the edge depth, so it does not add the same momentum again
  to the edge leaving A diagonally for D (which has a wall upwind). Without this treatment the same pond keeps oscillating with
  a range of 0.6 m (period 100 to 130 s), or the depth at the head of the bay drops 0.7 m below 0 (computations of
  developer.md §110.15).
- **With 0 some pond shapes never settle.** jt0 keeps oscillating in all three stages with a range of 0.51 to 1.47 m (period
  80 to 115 s), and jt0n with 0.45 to 1.31 m (period 90 to 125 s). The inflow is constant, so the oscillation is made by the
  computation. With 0 and the lateral faces at 1, stages 1 and 3 still oscillate (range at A 0.30 and 0.81 m; 0.00 m in stage
  2; computation of developer.md §110.32).
- **The junction-pond depths depend on the combination.** Even with 0 the depth at the head of the bay is 0.21 to 0.78 m below
  B (the momentum of the falling flow turns into a rise of the water surface from the head of the bay towards the pond). In
  jt2 of the new group A is 3.08 m at 120 min, 0.47 m shallower than the 3.55 m of jt1 in the old group. jt1 of the old group
  is 0.04 to 0.38 m shallower with `f_advection_lateral = 1` on the lateral faces than with 0 (A at stage 2 3.58 → 3.30 m, D
  3.07 → 2.74 m, oscillation at the end of stage 1 0.04 → 0.01 m; the pond entered diagonally differs by −0.01 to +0.04 m;
  computations of developer.md §110.32). This test has no theory to say which is right.

## Limitations

- The test covers only one-cell-wide channels, the two pond shapes and uniform flow two cells wide. In 2-D flow along a wall,
  1 and 2 act on faces with a wall upwind and an inflow. The pond depth and oscillation when the banks are wet with a thin film
  (developer.md §110.15) are not part of this test.
- The theory is 1-D, steady and hydrostatic; it does not cover the curved flow just above the brink, the eddies and air
  entrainment inside the jump, or the length of the jump.
- There is no coefficient to tune the bend loss. A bend just before the brink produces supercritical flow with an energy
  head 0.4 to 1.4 m below that of the straight channel, and the jump downstream forms 1 to 6 cells upstream of the straight
  channel's.
- 1 and 2 change only the inflow faces of the flow-direction faces. The lateral faces (the treatment of slow flow on wet banks
  and the junction loss) are handled by `f_advection_lateral`
  ([One-cell-wide channels and the upwind donors of the advection term](../../../docs/en/users_guide/advection_donor.md) §7,
  [test/tjunction](../../tjunction/en/README.md), [test/wetbank](../../wetbank/en/README.md)).
- The junction ponds and the channel of alternating links have no theory for the depth; what is checked is whether they
  settle to a steady state and the difference between 0 and 1 or 2. The limits are not derived from theory either.
- Only the values at the end of each stage are judged (the last 10 min for the junction ponds), not the water surface while
  the discharge rises. The runs with other lateral-face settings and without the treatment for a continuing inflow line are
  not in Run.sh, so they are not checked on every run.
- `Run_MPI.sh` runs the same 34 configurations on N ranks and applies the same checks; it does not compare bit for bit with
  the serial results.

## How to run

```bash
make
./Run.sh            # serial (34 runs, about 70 s)
./Run_MPI.sh 2      # MPI (N ranks)
python3 Fig.py      # figures (figs/); python3 Fig.py en draws the English figures (en/figs/)
```

`Run.sh` writes nine topographies (`br_z_<shape>.txt`) with `make_brink.py`, runs the 17 configurations of each of the old
and new groups, and then judges them with `Check_brink.py old` and `Check_brink.py new`. There is no comparison with a
reference; `Check_brink.py` alone decides the verdict. `Run_MPI.sh N` runs the same 34 configurations with the same checks.
The brink and pond-below-drop configurations have 12 rows, so the band boundary of np = 2 touches the channel row (the path
value reads the 8 links of the face cell from the halo), and in the junction-pond configurations (13 rows) the band boundary
passes through the pond rows.

| File | Contents |
|---|---|
| `make_brink.py` | topography generation (`python3 make_brink.py z <shape>`) and constants, numerical integration of the theoretical profiles and jump position |
| `param_<configuration>.txt` | parameters of the 34 configurations (17 in the old group, 17 in the new group) |
| `Check_brink.py` | checks (items 1–23; the argument `old` or `new` selects the group) |
| `Fig.py` | Figures 1–4 |
| `result_<configuration>/probes/probe*.csv` | probes (every channel cell in the brink and pond-below-drop channels; probes 1–4 are A–D in the junction ponds) |
| `result_<configuration>/fluxes/flux0001.csv` | transect discharge |
| `result_<configuration>/H0001.txt` | depth map (for sr and wd at 75 min, used by items 10, 11 and 19) |

## Related documents

- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — treatment of walls and dry cells, `f_advection_bend`, the four-value combination
- [One-cell-wide channels and the upwind donors of the advection term](../../../docs/en/users_guide/advection_donor.md) §7 — the lateral faces
- developer.md §110.10 (implementing the inertia of the edge just after a bend), §110.12 (the configurations with a pond below
  the drop), §110.14 to §110.16 (the oscillation of the junction ponds and the treatment for a continuing inflow line), §110.32
  (switching the default of the lateral faces, with the old/new comparison of this test), §113.1 (the four values), §113.9
  (fixes to the rules of the four values), §114.3 (the new group added with the switch of the defaults, and the 0.20 m
  limit of item 21)
- [test/bendloss](../../bendloss/en/README.md) — loss at bends in uniform flow in a one-cell-wide zigzag channel
- [test/tjunction](../../tjunction/en/README.md), [test/wetbank](../../wetbank/en/README.md) — tests of the lateral-face rules
- [test/stairbank](../../stairbank/en/README.md) — diagonal channels with step and corner cells, and the four-value combination
- [test/cascade](../../cascade/en/README.md), [test/chutepool](../../chutepool/en/README.md) — steep stepped channels and supercritical flow below a drop

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Critical flow and gradually varied flow profiles, the momentum function of the hydraulic jump, Manning uniform flow; original not checked)
