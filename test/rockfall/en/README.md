# test/rockfall — Conservation and rules of rockfall and talus (f_rockfall)

> English mirror of test/rockfall/README.md. The Japanese file is the master copy.

[日本語](../README.md)

On a vertical plateau standing on a plain, with no flowing water, **rockfall and talus** `f_rockfall` acts, and the case
checks the conservation of the collapsed volume, the height of the free face at the end (at most the critical height
H_c), the talus balance, and the co-update of the ground elevation z and the soil thickness sd. Eight configurations run
on the same plateau: the variants of the rules (standard, window, support, undercut, sea cells, bedrock) and talus
dissolution combined with limestone dissolution `f_dissol`. Further configurations check that the way of measuring the
height of the free face, `rf_iso`, does not depend on the direction of the slope: six cones on a plain (the slope at which
rockfall stops) and two axisymmetric plateaus with a convex shoulder (the radius of the contours of the collapsed rim).
The rules are ENCflow's own raster approximation; the references are conservation laws, the inequalities that the rules
must satisfy at the end, the analytical solution of talus dissolution, the slope at which the rules stop on a planar
slope, and the radius of the contours, which on axisymmetric terrain should not depend on direction. The formulas and their use are in the user's guide,
[Rockfall and talus](../../../docs/en/users_guide/geomorph.md#rockfall-and-talus-f_rockfall) and
[its explanation](../../../docs/en/users_guide/sediment.md#rockfall-and-talus-f_rockfall).

The volume is conserved to rounding (at most 6.5e-13 m³), and talus dissolution matches the analytical solution to the
printed digits of the output (7e-5 m). The height difference at the end slightly exceeds H_c because the relaxation has
not fully converged (standard 4.0001 m, window 4.0044 m, sea 4.0040 m), and the criteria allow margins of 1e-3, 1e-2 and
1e-2 m respectively. On the cones, the disc measure (`rf_iso` = 2, the default) and the isotropic measure (`rf_iso` = 1)
give final slopes along the axes and the diagonals that agree with the critical slope within 0.8 %, while the legacy
measure (`rf_iso` = 0) gives 1/√2 of it along the diagonals (0.705, 0.706), and the contours bulge towards the diagonals.
In the directions in between, which are not judged, the isotropic adjacent version is 5.2 % steeper at 22.5° and the disc
is 2.4 % gentler at 33.75°. On the plateau with a convex shoulder, the upper contours of `rf_iso` = 1 retreat
0.76–0.97 m further inward along the diagonals than along the axes (converting the drop to a cell farther than $`r_c`$
overestimates the drop on a convex shoulder), while with `rf_iso` = 2 the difference between the judged directions is
within 0.16 m (at most 0.30 m in the directions in between).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the plateau, initial section along the middle row, layers and rain of the undercut version](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The four sides of the 41 × 41 cells are walls; in the middle stands a plateau 10 m high
(21 × 21 cells, x, y = 10–31 m), surrounded by a plain (z = 0). The hatching marks the sea cells (x < 10 m) used only in
the sea version, and the dashed line is the middle row (y = 20.5 m) where Figure 4 takes its sections. (b) Initial
section along the middle row. The free face of 10 m exceeds the critical height $`H_c`$ = 4 m, so the edge collapses. The
sloping dashed line is the angle of repose of the talus, 35° (slope 0.70), and the bar above the plateau is the width of
the window of the window version (7 cells). The soil sd₀ = 20 m is thicker than the plateau, so the whole column can
move. (c) Undercut version. The top 2 m of the plateau (z ≥ 8 m) is a cap with erodibility ×0.1 over a soft layer (×1),
and dry erosion under rain of 10 mm/h (all of which infiltrates) wears down the plain. With $`H_c`$ = 15 m, the face does
not collapse because of its height.

| Item | Value |
|---|---|
| Domain, grid | 41 m × 41 m, 41 × 41 cells (Δx = Δy = 1 m). Closed domain with walls on all four sides |
| Terrain | `make_init.py`: the 21 × 21 cells whose centres lie within 10 m of the centre form a plateau z = 10 m (vertical free face); elsewhere z = 0 |
| Water | none (h0 = 0). Only the undercut version has rain, which all infiltrates, so no surface flow appears |
| Soil | sd0 = 20 m (0 in the bedrock version and talus dissolution: `sd_zero.txt` written by `make_init.py --sdzero`) |
| Rockfall | `rf_hc` = 4 m, `rf_phi` = 35°, `rf_relax` = 0.5, `rf_hmin` = 0.01 m and `rf_iso` = 2 (both default; the height of the free face is measured independent of the slope aspect, in the window version as the drop within the disc of radius $`r_c`$), `fluv_dzmax` = 0.5 m, `fluv_porosity` = 0.4 |
| Time | dt = 0.1 s, terrain update every step (`dt_geomorph` = 0, `morfac` = 1), 60 s = 600 updates (exceptions in the table below) |
| Output | `save*/state.dat` (final z and sd, double precision), `result*/Z9998.txt`, `Sd9998.txt`, `Ht9998.txt` (final z, sd and talus thickness ht, 4 decimals), `Screen*.log` (ledgers) |

| Configuration | Difference from the standard | Criteria |
|---|---|---|
| standard `param.txt` | − | (1)–(4) |
| bedrock `param_bed.txt` | soil 0, `rf_bedrock` = 1 (bedrock collapses; no supply cap by sd) | (1)–(3), (4'), (8) |
| window `param_rc.txt` | `rf_rc` = 3 m (disc of radius 3 m, within a 7 × 7-cell window) | (1)–(4); (2) uses the drop within the disc |
| support `param_face.txt` | window + `rf_fface` = 0 (column collapse), 150 s = 1500 updates | (1)–(4), (6) |
| undercut `param_uc.txt` | support + `rf_uc` = 0.5 m, `rf_hc` = 15 m, `rf_ftalus` = 1, dry erosion `f_splash` (`spl_kr` = 0.1, `spl_kt` = 0.05, `spl_h` = 1.5, `spl_dzmax` = 0.2 m), `spl_strata` (z ≥ 0: 1, z ≥ 8 m: 0.1), rain 10 mm/h (Green-Ampt 36 mm/h), `morfac` = 1e4, 500 s = 5000 updates | (1)–(4), (6), (7); (1) uses the export ledger |
| sea `param_sea.txt` | x < 10 m are sea cells (`zinit_sea.txt`, `sw_sea.txt` written by `make_init.py --sea`) | (1)–(5); (1) uses the ledger of export to the sea |
| talus dissolution stage 0 `param_talus0.txt` | bedrock + `f_dissol` (rain 0, so nothing dissolves; builds and saves the talus) | − |
| talus dissolution stage 1 `param_talus1.txt` | restart from stage 0, 60 s = 600 updates, uniform rain 100 mm/h, `morfac` = 1e7, `dissol_ceq` = 100 mg/L, `dissol_fres` = 0.2, rockfall frozen (`rf_hc` = 1000 m, `rf_relax` = 1e-6) | T1–T4 |

**Cones (`rf_iso`).** That the slope at which rockfall stops does not depend on the direction of the slope is checked
with a cone in the middle of a plain of 81 × 81 cells (Δx = Δy = 1 m; `zcone.txt` written by `make_init.py --cone`;
height 40 m, slope 2 (63°), apex at the centre of the middle cell). The critical slope $`S_C = H_c/r_c`$ ($`H_c/\Delta x`$
for the adjacent version) is 1 (45°) in every configuration, half the initial slope. There is no water and no rain
(h0 = 0); the soil sd0 = 50 m is thicker than the cone, so all of it can move. The talus angle of repose is 35°,
`rf_relax` = 1, `fluv_dzmax` = 0.5 m, dt = 0.1 s, the terrain is updated every step, and the run is 500 s = 5000 updates.

![Setup: section through the apex of the cone, and how the height of the free face is measured](figs/setup_cone.svg)

**Figure 2** Setup of the cones. (a) Initial section along the row through the apex. The lines at the upper left are the
slopes expected at the end: the solid line is the critical slope $`S_C`$ = 1 (45°), the dashed line the talus angle of
repose 35° (slope 0.70). (b) Measuring the height of the free face of the central cell c with a 3 × 3-cell window on a
planar slope going down to the north-east (dashed: contours). The legacy measure is the drop to the lowest point in the
window, so it reads the drop to the corner cell m at $`\sqrt{2}\,r_c`$ and measures a slope down the diagonal
$`\sqrt{2}`$ times higher. The isotropic measure multiplies the drop by $`\min(1, r_c/d_m)`$ and reads the drop at the
point on the circle of radius $`r_c`$ (●).

| Configuration | How the height of the free face is measured | `rf_hc` | `rf_rc` | `rf_iso` | Criteria |
|---|---|---|---|---|---|
| `param_cone.txt` | isotropic window (3 × 3 cells) | 1 m | 1 m | 1 | C1, C2 (isotropic) |
| `param_cone_sq.txt` | legacy window (lowest point of 3 × 3 cells) | 1 m | 1 m | 0 | C1, C2 (legacy) |
| `param_cone_adj.txt` | isotropic adjacent version (threshold $`H_c\sqrt{2}`$ on diagonal edges) | 1 m | 0 | 1 | C1, C2 (isotropic) |
| `param_cone_adjsq.txt` | legacy adjacent version (threshold $`H_c`$ in all 8 directions) | 1 m | 0 | 0 | C1, C2 (legacy) |
| `param_cone_rc14.txt` | isotropic window (half-width ⌈1.4⌉ = 2 cells = 5 × 5 cells) | 1.4 m | 1.4 m | 1 | C1, C2 (isotropic) |
| `param_cone_disc.txt` | disc (the cells within the disc of radius $`r_c`$ and 32 points on the circle) | 1 m | 1 m | 2 | C1, C2 (isotropic) |

**Plateau with a curved section (`rf_iso` = 2).** The difference between directions that the conversion of the drops to
the window cells produces on a non-planar section is checked on an axisymmetric plateau in the middle of a plain of
81 × 81 cells (Δx = Δy = 1 m; `zshoulder.txt` made by `make_init.py --shoulder`; the centre is the centre of the middle
cell). Out to 10 m from the centre the plateau has a flat top 20 m high; from 10 to 18 m a convex shoulder drops 4 m as a
parabola (slope from 0 to 1); beyond it a cliff of slope 2.5 (68°) reaches the plain 24.4 m from the centre. Rockfall
uses the window version with `rf_hc` = 10 m and `rf_rc` = 8 m (a window of 17 × 17 cells; critical slope $`S_C`$ = 1.25),
so the shoulder is as wide as $`r_c`$. The talus angle of repose is 35°, `rf_relax` = 1, `fluv_dzmax` = 0.5 m and soil
sd0 = 50 m; there is no water or rain, and with dt = 0.1 s and a landform update every step the run lasts 200 s = 2000
updates (after 4000 updates the final ground elevation is the same to the 4 printed decimals).

![Setup: section of the axisymmetric plateau, and how the drop measured by a cell on the initial terrain depends on direction](figs/setup_shoulder.svg)

**Figure 3** Setup of the plateau with a curved section. (a) Initial section along the row through the centre (right
half). The dashed line is the continuous formula, and the dots are the initial positions of the judged contours (19.5,
19 and 18 m). (b) On the initial terrain (continuous formula), the drop $`H_w`$ that a cell at distance R from the centre
in the direction θ measures with the window. Solid lines are `rf_iso` = 1 and dashed lines `rf_iso` = 2. With
`rf_iso` = 1 the drop grows from the axis to the diagonal, 7.41 → 10.41 m at R = 11 m and 8.91 → 12.05 m at R = 12 m, and
exceeds $`H_c`$ = 10 m only towards the diagonal. With `rf_iso` = 2 it is 6.44, 8.75 and 10.94 m in every direction.

| Configuration | How the height of the free face is measured | `rf_iso` | Criteria |
|---|---|---|---|
| `param_shoulder.txt` | isotropic window (17 × 17 cells) | 1 | S1, S2 (`rf_iso` = 1) |
| `param_shoulder_disc.txt` | disc (the cells within the disc of radius 8 m and 64 points on the circle) | 2 | S1, S2 (`rf_iso` = 2) |

## Theory

All rules are ENCflow's own raster approximation (a cell holds a single z, so overhangs cannot be represented; see the
explanation in the user's guide and developer.md §48.7).

**Rockfall (rule 1).** The height difference between neighbouring cells is taken as the height of the free face, and the
part above the critical height moves from the higher to the lower side. The critical height is proportional to the edge
length $`L_e`$: $`H_c`$ across an axis edge and $`\sqrt{2}\,H_c`$ across a diagonal edge (see "Isotropic measure" below;
with `rf_iso` = 0 it is $`H_c`$ in all 8 directions). For each edge e to the 8 neighbours, the height $`\delta_e`$ moved in
one update has the same numerical form as angle-of-repose collapse `f_repose`.

```math
\delta_e = \min\left(\frac{r}{16}\,e_e,\ \delta_{\max}\right),
\qquad
e_e = \left(d_e - H_c\,\frac{L_e}{\Delta x}\right)^{+},
\qquad
d_e = z_{\rm hi} - z_{\rm lo}
```

z and sd of the higher side go down by $`\delta_e`$, and z and sd of the lower side go up by the same amount
(conservative form; $`(x)^{+} = \max(x, 0)`$). Even with all 8 directions acting at once, the total for one cell is at
most $`r/2`$ of the largest excess, so nothing overshoots. The excess shrinks by a fixed fraction per update (geometric
convergence), so a small excess remains after a finite number of updates.

**Talus (rule 2).** The volume moved to the lower side is stored as the talus thickness $`h_t`$, and outflow takes from
the talus first. An edge whose higher side carries at least $`h_{\min}`$ of talus also moves the part above the angle of
repose (at most 1/8 of the talus thickness per edge).

```math
\delta_e^{\rm t} = \min\left(\frac{r}{16}\left(d_e - L_e\tan\phi\right),\ \frac{h_t}{8}\right)
\qquad \left(h_t \ge h_{\min},\ d_e > L_e\tan\phi\right)
```

Where both rock and talus act on an edge, the larger move is used. The talus spreads on a slope $`\tan\phi`$ = 0.700.

**Window version (`rf_rc` > 0).** With the step rule, a cliff split into steps of a few cells does not collapse because no
single step reaches $`H_c`$ (the critical height depends on Δx). The window version takes as the height of the free face
the drop $`H_w`$ measured with a window of radius $`r_c`$ (the default expression is under "Disc measure" below; here
$`r_c`$ = 3 m, a disc of radius 3 m within a 7 × 7-cell window), and moves the excess across edges steeper than the angle of repose (capped by that
edge's excess over the angle of repose).

```math
e_e = \min\left(H_w - H_c,\ d_e - L_e\tan\phi\right)
\qquad \left(H_w > H_c,\ d_e > L_e\tan\phi\right)
```

**Isotropic measure (`rf_iso` = 1).** The window version weights the drop to each cell m of a window of
half-width $`n = \lceil r_c/\min(\Delta x, \Delta y)\rceil`$ to convert it to the distance $`r_c`$, and takes the maximum
(developer.md §197). When a planar slope of gradient S goes down in the direction θ (measured from the x axis), rockfall
stops at the slope $`S_{\rm crit}`$ below.

```math
H_w = \max_m\,(z_c - z_m)\,\min\left(1,\ \frac{r_c}{d_m}\right),
\qquad
S_{\rm crit}(\theta) = \frac{S_C}{h(\theta)},
\qquad
h(\theta) = \max_m\,\cos(\varphi_m - \theta)\,\frac{\min(d_m,\ r_c)}{r_c},
\qquad
S_C = \frac{H_c}{r_c}
```

$`d_m`$ and $`\varphi_m`$ are the distance and the direction of the centre of cell m seen from c. Along the axes and the
diagonals the window contains a cell with $`d_m \ge r_c`$, so h = 1 and rockfall stops exactly at $`S_C`$. In between,
h < 1 and the slope where it stops is steeper than $`S_C`$ by at most 8.2 % (n = 1, θ = 22.5°), 2.7 % (n = 2), 1.3 %
(n = 3) and less than 1 % (n ≥ 4). The half-width is rounded up so that the window also contains cells at a distance of
at least $`r_c`$ along the axes (if a window with $`r_c`$ = 1.4 m were rounded to n = 1, it could measure drops only up to
Δx along the axes, and on a planar slope rockfall would stop at 1.4 $`S_C`$ there). The adjacent version makes the
critical height proportional to the edge length (rule 1) and has the same h as the window with n = 1 and $`r_c`$ = Δx.

**Legacy measure (`rf_iso` = 0).** The window version takes the drop to the lowest point in a square window of half-width
$`n = \mathrm{nint}(r_c/\Delta x)`$ cells, $`H_w = z_{\rm hi} - \min_{\rm window} z`$, and the adjacent version uses the
critical height $`H_c`$ in all 8 directions. Since the window is a square, a planar slope gives
$`H_w = S\,n\,\Delta x\,(\lvert\cos\theta\rvert + \lvert\sin\theta\rvert)`$, and a slope down the diagonal (θ = 45°)
reads $`\sqrt{2}`$ times higher than one down an axis (the adjacent version behaves the same). Rockfall stops at

```math
S_{\rm crit}(\theta) = \frac{S_C}{\lvert\cos\theta\rvert + \lvert\sin\theta\rvert}
```

(for $`r_c = n\,\Delta x`$; for the adjacent version read Δx for $`r_c`$), which is $`S_C/\sqrt{2}`$ = 0.707 $`S_C`$ along
the diagonals. With either measure, a cone at the end has a face at the slope $`S_{\rm crit}`$ in its upper part and
talus at the slope 0.70 at its foot.

**Disc measure (`rf_iso` = 2, the default).** The window version takes as the height of the free face the largest drop within the
disc of radius $`r_c`$: the largest of the drops to the cells within the disc ($`d_m \le r_c`$) and the drops to
$`N_p`$ points equally spaced on the circle of radius $`r_c`$ (the height $`\hat z`$ of a point is the bilinear
interpolation of the 4 cells around it) (developer.md §197.11).

```math
H_w = \max\left(\max_{d_m \le r_c}\,(z_c - z_m),\ \max_k\,\bigl(z_c - \hat z(\mathbf{x}_c + r_c\,\mathbf{e}_k)\bigr)\right),
\qquad
\mathbf{e}_k = (\cos\alpha_k,\ \sin\alpha_k),
\qquad
\alpha_k = \frac{2\pi k}{N_p},
\qquad
N_p = 8\max(4,\ n)
```

Bilinear interpolation represents a plane exactly, so on a planar slope $`H_w = S\,r_c \max_k \cos(\alpha_k - \theta)`$, and
rockfall stops at the slope $`S_C/\max_k \cos(\alpha_k - \theta)`$: exactly $`S_C`$ along the axes and the diagonals, and
between the directions of the points at most $`1/\cos(\pi/N_p)`$ times steeper (0.48 % for the 32 points of n = 1, 0.12 %
for the 64 points of n = 8). The adjacent version (`rf_rc` = 0) is the same as with `rf_iso` = 1.

**The difference on a convex shoulder.** On a section that steepens outwards (a convex shoulder), the converted drop
$`(z_c - z_m)\,r_c/d_m`$ to a cell m farther than $`r_c`$ is larger than the drop at the distance $`r_c`$ (the chord from c
to m passes below the section). The farthest cells of the window of `rf_iso` = 1 are at the distance $`r_c`$ along the
axes, but reach $`\sqrt{2}\,r_c`$ along the diagonals, so on a convex shoulder going down diagonally it measures a larger
height of the free face. On the initial plateau, a cell 11 m from the centre measures 7.41 m along the axes and 10.41 m
along the diagonals (Figure 3(b)), and only the diagonal direction exceeds $`H_c`$ = 10 m and collapses. `rf_iso` = 2 reads
nothing outside the disc, so on axisymmetric terrain it measures the same drop in every direction (6.44 m), the plateau
should collapse axisymmetrically, and the upper contours should be circles.

**Support mode (`rf_fface` ≥ 0).** Collapse becomes the fall of a column. At the top of a face (a cell with no step higher
than the critical height $`H_c L_e/\Delta x`$ above it), a column with $`H_w > H_c`$ starts to fall and drops until it reaches the height of a lower
neighbour. The move per edge and update is $`\min(r\,d_e/16,\ L_e\tan\phi/32)`$ (what the receiving talus can carry
away). Columns fall one at a time, the bedrock of a fallen column is buried as a shelf at the height of the top of the
talus, and the collapse stops when the talus has grown thick enough that $`H_w \le H_c`$. Bedrock faces without talus stay
steeper than the angle of repose.

**Undercut collapse (`rf_uc` > 0).** The bedrock at the foot (a land cell with a step steeper than the angle of repose
above it) remembers the depth $`u`$ removed by dry erosion since it was last buried (arrival of debris), and the column at
the top of the face also falls when $`u \ge u_c`$, but only when the foot is softer than the column (the `spl_strata`
multiplier of the foot > that of the column). Here $`H_c`$ = 15 m is higher than the 10 m face, so every column collapse
starts by undercutting.

**Sea cells and bedrock.** Edges whose higher side is land and lower side a sea cell (`fn_sw`) also collapse, and the z of
the sea cell does not change. The fallen part leaves the system and is booked in the ledger "rockfall exported to sea
cells" (the limit of a sea cliff whose talus the waves remove). In the bedrock version (`rf_bedrock` = 1), bedrock with
soil sd ≤ 0 can also be the higher side, and the supply cap by sd is not used. The higher side lowers z and takes sd and
talus from the top first (stopping at 0; the rest comes from bedrock), and the receiver gains the same amount in z, sd
and talus. In the standard configuration sd0 = 20 m is thicker than the plateau, so the cap never acts; hence the z of the
bedrock version equals the standard one, and sd, which starts from soil 0, holds only the fallen debris, i.e. equals the
talus $`h_t`$.

**Conservation and balance.** A move adds and removes the same amount on the two sides of an edge, so in land-only
configurations $`\sum (z - z_0) = 0`$ holds to rounding, and since z and sd are updated by the same amount,
$`s_d - s_{d0} = z - z_0`$. A cell with net deposition rises only through arriving talus, so $`h_t \ge (z - z_0)^{+}`$. In
the undercut version the material detached by dry erosion (solid volume $`V_s`$) leaves the system, so
$`\sum (z - z_0) = -V_s/(1 - \lambda)`$; in the sea version the loss of land volume equals the export to the sea
$`V_{\rm sea}`$.

**Talus dissolution.** A dissolution depth w first dissolves the talus if there is any (lowering sd and z by the part
without the residue fraction $`f_{\rm res}`$), and the rest goes to bedrock (z goes down and the residue is added to sd;
developer.md §86.7). The total depth dissolved uniformly in stage 1 is

```math
W = k_d\,P\,\Delta t\,M\,N = 4\times10^{-5} \times \frac{0.1}{3600} \times 0.1 \times 10^{7} \times 600 = 0.6667\ \mathrm{m}
```

with $`k_d = c_{\rm eq}/\rho_r`$ = 100 mg/L ÷ 2500 kg/m³ = 4e-5. With rockfall frozen, the end of stage 1 follows from the
end of stage 0 (subscript 0) as

```math
h_{t1} = \max\left(h_{t0} - W,\ 0\right),
\qquad
z_1 = z_0 - (1 - f_{\rm res})\,W,
\qquad
s_{d1} = s_{d0} - (1 - f_{\rm res})\min\left(h_{t0},\ W\right) + f_{\rm res}\max\left(W - h_{t0},\ 0\right)
```

The surface goes down by $`(1 - f_{\rm res})\,W`$ = 0.5333 m with or without talus.

**Lowering of the plain in the undercut version.** The flat plain has steepest-descent slope S = 0 and zero curvature, so
dry erosion is a uniform lowering by the raindrop term alone (a derived value not used by the criteria; the results
section compares it with the output).

```math
\Delta z = -\frac{k_r\,P\,\Delta t\,M\,N}{1 - \lambda} = -\frac{0.1 \times (0.01/3600) \times 0.1 \times 10^{4} \times 5000}{0.6} = -2.3148\ \mathrm{m}
```

On the plateau the cap multiplier 0.1 applies, giving −0.2315 m (final 9.7685 m).

| Symbol | Meaning | Unit |
|---|---|---|
| $`z,\ z_0`$ | ground elevation, initial ground elevation | m |
| $`s_d,\ s_{d0}`$ | soil thickness, initial soil thickness | m |
| $`h_t`$ | talus thickness (output Ht) | m |
| $`d_e,\ L_e`$ | height difference across the edge, centre distance (axis 1 m, diagonal √2 m) | m |
| $`H_c,\ H_w`$ | critical height (`rf_hc`; the value across an axis edge), drop measured with the window | m |
| $`r,\ \delta_{\max}`$ | relaxation rate (`rf_relax`), cap of the move per edge and update (`fluv_dzmax`) | −, m |
| $`\phi,\ h_{\min}`$ | angle of repose of the talus (`rf_phi`), minimum thickness that moves at the angle of repose (`rf_hmin`) | °, m |
| $`u,\ u_c`$ | undercut depth at the foot, critical undercut (`rf_uc`) | m |
| $`V_s,\ V_{\rm sea},\ \lambda`$ | export by dry erosion (solid), export to the sea (bulk), porosity (`fluv_porosity`) | m³, m³, − |
| $`W,\ k_d,\ f_{\rm res}`$ | total dissolved depth, dissolution coefficient, residue fraction (`dissol_fres`) | m, −, − |
| $`P,\ \Delta t,\ M,\ N,\ k_r`$ | rainfall intensity, time step, `morfac`, number of updates, raindrop erosion coefficient (`spl_kr`) | m/s, s, −, −, − |
| $`S_C,\ S_{\rm crit},\ r_c`$ | critical slope $`H_c/r_c`$, slope at which rockfall stops, radius over which the height of the free face is measured (`rf_rc`) | −, −, m |
| $`\theta,\ d_m,\ \varphi_m,\ n`$ | direction in which the slope goes down, distance and direction to cell m, half-width of the window (cells) | °, m, °, − |
| $`\alpha_k,\ N_p,\ \hat z`$ | direction of a point on the circle, number of points, height by bilinear interpolation of the 4 cells around it | °, −, m |
| $`R,\ r(\theta)`$ | distance from the centre of the plateau, radius of a contour along the ray in the direction θ | m, m |

## Pass criteria

`Check_rockfall.py` reads z and sd from `save*/state.dat` (double precision), ht from `result*/Ht9998.txt` (4 decimals)
and the initial `zinit.txt` (`zinit_sea.txt` in the sea version), takes sd0 = 20 m, and checks the following. All sums are
over all cells (1 cell = 1 m²).

- **(1) Volume conservation.** $`\lvert \sum (z - z_0) \rvert < 10^{-9}`$ m³. In the sea version $`\lvert V_{\rm land} - V_{\rm sea} \rvert \le 10^{-4}\max(V_{\rm sea}, 1)`$
  ($`V_{\rm land} = -\sum_{\rm land} (z - z_0)`$; $`V_{\rm sea}`$ is the sum of all lines "exported to sea cells" in `Screen_sea.log`).
  In the undercut version $`\lvert \sum (z - z_0) + V_s/(1 - \lambda) \rvert \le 10^{-4}\max(V_s/(1 - \lambda), 1)`$
  ($`V_s`$ is the sum of "splash exported sediment volume" in `Screen_uc.log`, λ = 0.4).
- **(2) Height difference at the end.** In the standard, bedrock and sea versions, the largest difference to the 8
  neighbours over all cells, divided by the ratio of the edge length, satisfies
  $`\max \lvert z_k - z_i \rvert\,\Delta x/L_e \le H_c + \epsilon`$ with ε = 1e-3 m (1e-2 m in the sea version, where the
  steps facing the sea have no talus to support them and relax slowly). In the window version, the cells with an edge
  steeper than the angle of repose ($`z_i - z_k > L\tan\phi`$) satisfy $`\max H_w \le H_c + 10^{-2}`$ m ($`H_w`$ is the
  expression of the disc measure, with the 28 cells within the disc of radius 3 m and 32 points on the circle). The support and undercut versions use the same expression as the
  window version, limited to cells with no neighbour higher than the critical height $`H_c L_e/\Delta x`$ above them
  (columns that can start to fall; $`H_c`$ = 15 m in the undercut version). A run with `rf_iso` = 1 is checked by passing
  `iso=1` to `Check_rockfall.py`, which converts the drops to the cells of the window (7 × 7 cells), and a run with
  `rf_iso` = 0 by passing `iso=0`, which uses the legacy measure (steps not multiplied by $`\Delta x/L_e`$, and the drop to
  the lowest point in a square window; ε = 5e-2 m in the sea version).
- **(3) Talus balance.** In every cell $`h_t - (z - z_0)^{+} \ge -2\times10^{-4}`$ m (ht is output with 4 decimals), and
  $`\sum h_t > 0`$.
- **(4) Co-update.** $`\max \lvert (s_d - 20) - (z - z_0) \rvert < 10^{-10}`$ m. The bedrock version replaces it with (4') $`\max \lvert s_d - h_t \rvert < 2\times10^{-4}`$ m
  and adds (8): the difference from z in the standard `save/state.dat` satisfies $`\max \lvert z - z_{\rm std} \rvert \le 10^{-12}`$ m
  (0 with the default build; with an `-Ofast` build (`make OPT=fast`) the different form of the expressions shows in
  the last digit).
- **(5) Sea cells unchanged** (sea version). $`\max \lvert z - z_0 \rvert = 0`$ over the sea cells (exactly 0).
- **(6) Bedrock face** (support and undercut versions). The largest slope to the 8 neighbours from a cell without talus
  ($`h_t = 0`$) satisfies $`\max (z_i - z_k)/L > \tan 35^\circ = 0.700`$ (a face steeper than the angle of repose remains).
- **(7) Undercut** (undercut version). The sum of the ledger "columns started by undercut" is > 0, and the number of
  plateau-top cells ($`z \ge 9.5`$ m) is smaller than initially.
- **Talus dissolution** (`Check_talus.py`). Uses Z, Sd and Ht9998.txt of `result_talus0/` → `result_talus1/`, with
  W = 0.6666667 m, $`f_{\rm res}`$ = 0.2 and tolerance 3e-4 m (3 times the printed digit 1e-4 m). T1
  $`\max \lvert h_{t1} - \max(h_{t0} - W, 0) \rvert`$, T2 $`\max \lvert (z_1 - z_0) + (1 - f_{\rm res})W \rvert`$ and T3
  $`\max \lvert s_{d1} - s_{d1}^{\rm ana} \rvert`$ (the theoretical expression) are all below 3e-4 m, and T4: there is at
  least one cell where the talus runs out ($`0 < h_{t0} < W`$) and at least one where it remains ($`h_{t0} > W`$).
- **Cones** (`Check_cone.py`). Reads the final z of `save_cone*/state.dat` (double precision) and the initial
  `zcone.txt`. C1 volume conservation: $`\lvert \sum (z - z_0) \rvert < 10^{-8}`$ m³. C2 slope: the radii $`r_1, r_2`$ of
  the contours 6 m and 14 m below the apex height $`z_{\rm top}`$ are found by bilinear interpolation along rays from the
  centre of the apex cell, and the slope is $`s = 8/(r_2 - r_1)`$. For the mean $`s_{\rm ax}`$ of the 4 axis rays and the
  mean $`s_{\rm dg}`$ of the 4 diagonal rays, `rf_iso` = 1 and 2 require $`\lvert s_{\rm ax}/S_C - 1 \rvert \le 0.03`$ and
  $`\lvert s_{\rm dg}/S_C - 1 \rvert \le 0.03`$; `rf_iso` = 0 requires $`\lvert s_{\rm dg}/(S_C/\sqrt{2}) - 1 \rvert \le 0.03`$
  and $`s_{\rm ax}/s_{\rm dg} \ge 1.25`$ ($`\sqrt{2}`$ = 1.41 on a planar slope). The tolerance 0.03 covers the remaining
  relaxation and the interpolation of the contours. The slope in the 22.5° directions is only shown, not judged.
- **Plateau with a curved section** (`Check_shoulder.py`). Reads the final z of `save_shoulder*/state.dat` (double
  precision) and the initial `zshoulder.txt`. S1 volume conservation: $`\lvert \sum (z - z_0) \rvert < 10^{-8}`$ m³. S2
  upper contours: the radius r(θ) from the centre of the plateau of the contours 19.5, 19 and 18 m (on the convex shoulder;
  initial radii 12.8, 14.0 and 15.6 m) is found by bilinear interpolation along rays as in C2, and averaged over the 4 axis
  rays, the 8 rays at 22.5° and the 4 diagonal rays. `rf_iso` = 2 requires, for each contour,
  $`\max(\lvert r(22.5^\circ) - r(0^\circ) \rvert,\ \lvert r(45^\circ) - r(0^\circ) \rvert) \le 0.25`$ m (the tolerance
  covers the scatter of the position of a contour on a steep step). `rf_iso` = 1 requires
  $`r(0^\circ) - r(45^\circ) \ge 0.5`$ m, which keeps the unfavourable result, too much collapse along the diagonals, as a
  criterion (if a change of the measure removes this difference, the criterion and this README are to be revisited).

There is no comparison with a reference (no regression). ./Run.sh exits with 0 when all fifteen checks pass.

## Results

![Results: final sections along the middle row for each configuration, and talus thickness before and after dissolution](figs/rockfall.webp)

**Figure 4** (a)–(e) Final sections along the middle row (y = 20.5 m). Grey is the ground (z − ht), yellow the talus ht,
the dashed line the initial terrain, and the numbers are values of the output Z9998 (m). (a) Standard: the edge cell drops
to a step at 6.03 m, and the talus spreads at the foot with slope 0.70. (b) Window: the edge is cut back over 4 cells and
the talus is thick. (c) Support: the bedrock of the fallen columns forms a staircase of shelves buried in talus. (d)
Undercut: the plain goes down uniformly by 2.31 m, the outer row of columns has fallen, and steps at 3.40 m and 8.52 m
remain; the talus is almost entirely eroded. (e) Sea: the edge facing the sea to the west (blue) has no talus and becomes
steps at 4.0 m and 8.0 m (the east side is as in the standard). (f) Talus dissolution: talus thickness of all cells before
and after dissolution against the theory $`\max(h_{t0} - W, 0)`$. Talus thinner than W runs out, and thicker talus loses
W.

| Configuration | (1) volume (m³) | (2) height difference (m) | (3) min (m) / Σht / Σ(z − z0)⁺ (m³) | (4) co-update (m) | other criteria |
|---|---|---:|---|---|---|
| standard | 4.252e-13 | 4.000143 | −4.99e-05 / 322.93 / 322.93 | 6.040e-14 | − |
| bedrock | 4.252e-13 | 4.000143 | −4.99e-05 / 322.93 / 322.93 | (4') 4.993e-05 | (8) 0 |
| window | 6.458e-13 | 4.004406 | −4.94e-05 / 782.67 / 782.03 | 7.017e-14 | − |
| support | 3.741e-14 | 3.772988 | −4.92e-05 / 1117.20 / 1065.78 | 1.099e-13 | (6) 1.281 |
| undercut | −3261.41843 = −3261.41843 | 10.205456 | 0.00e+00 / 7.33 / 0.00 | 2.029e-12 | (6) 5.597, (7) 80 columns, 441 → 289 cells |
| sea | 165.58358 = 165.58358 | 4.004000 | −4.99e-05 / 236.80 / 236.80 | 6.040e-14 | (5) 0 |

| Talus dissolution | Computed | Criterion |
|---|---:|---|
| T1 talus dissolves first | 6.67e-05 m | < 3e-4 m |
| T2 surface lowering | 6.66e-05 m | < 3e-4 m |
| T3 soil balance | 6.66e-05 m | < 3e-4 m |
| T4 cells where talus runs out / remains | 92 / 172 | both > 0 |

- The volume of the four land-only configurations is conserved to rounding (at most 6.5e-13 m³), and the co-update of z
  and sd holds to at most 2.0e-12 m (undercut version). The volume moved according to the ledger "rockfall moved" (bulk
  volume summed over all moves, including talus moving again) is 527.47 m³ (standard), 2371.45 m³ (window), 3815.68 m³
  (support), 864.03 m³ (undercut) and 597.69 m³ (sea), and the `fluv_dzmax` cap acts 0 times in every configuration.
- The minimum in (3) is negative (−5.0e-5 m) because ht is rounded in the output. In the support version Σht exceeds
  Σ(z − z0)⁺ by 51 m³: part of the talus lies on shelves (fallen columns) below the initial surface. In the undercut
  version the whole domain is eroded below its initial height, and the remaining talus is 7.33 m³.
- In the standard version the middle row runs plateau 10 m → edge rock 6.03 m → top of the talus 2.03 m (difference
  4.00 m = $`H_c`$) → 1.32 → 0.62 m, with talus slope 0.70 (= tan 35°). The plateau top (z ≥ 9.5 m) shrinks from 441
  to 361 cells, and the largest talus thickness is 2.03 m (derived values from Z and Ht9998). The z of the bedrock version
  equals the standard one to the last digit ((8): 0 m).
- In the window version the edge is cut into 4 steps at 9.83, 7.44, 6.74 and 5.83 m, the talus reaches 3.44 m and the
  plateau top keeps 221 cells. $`\max H_w`$ exceeds $`H_c`$ by 4.4e-3 m and uses nearly half of the tolerance 1e-2 m
  (relaxation capped by the excess over the angle of repose converges slowly).
- The support version forms a staircase of shelves at 9.55, 8.25, 7.54, 5.86 and 4.77 m (the last is rock at 4.0 m under
  0.77 m of talus), and the talus spreads with slope 0.70 out to x = 4 m, up to 4.07 m thick. $`\max H_w`$ = 3.77 m is
  below $`H_c`$, which shows that the columns stopped as the talus thickened. The largest slope of a bedrock face without
  talus is 1.281, steeper than the angle of repose. The sequence of shelf heights agrees with the record in developer.md
  §48.7 (a staircase 4.8 → 5.9 → 7.5 m, converged after 1500 updates).
- In the undercut version the 80 columns of the outer ring of the plateau (21 × 4 − 4) fell by undercutting. The plain is
  uniformly at −2.3148 m and the plateau top at 9.7685 m, equal to the raindrop-only theory (−2.314815 m, 9.768519 m) to
  the printed digits (derived values). The edge is not a vertical face but a steep face with steps: the fallen columns at
  3.40 m, the row inside them at 8.52 m (the rill term acts at the steep edge and erodes it even with the cap
  multiplier), then 9.72 m (the largest slope of a face without talus is 5.6). The 8.52 m row also has z < 9.5 m, so the
  plateau top in (7) loses two rows and keeps 289 cells (17 × 17). The talus (erodibility ×1) is almost entirely eroded,
  at most 0.14 m.
- On the west edge of the sea version the steps are 4.0 and 8.0 m, no talus remains, and 165.58 m³ went into the sea. The
  final height difference 4.0040 m exceeds $`H_c`$ by 0.004 m and uses less than half of the tolerance 1e-2 m. The steps
  facing the sea have no talus to support them, so they relax slowly, and the relaxation does not finish within 60 s
  (running the same configuration for 120 s and 240 s gives 4.0001 m and 4.0000 m, and the volume into the sea stops at
  165.73 m³; runs not in Run.sh).
- In talus dissolution T1–T3 agree to the printed digits (6.7e-5 m); the talus ran out in 92 cells and remained in 172.
  The ledger of dissolved rock, 1120.66667 m³, equals W × 1681 cells, and its talus part, 165.22113 m³, agrees with
  $`\sum \min(h_{t0}, W)`$ = 165.2199 m³ computed from the printed ht₀ (derived values).

![Results: final contours of the cones, and the slope in each direction](figs/cone.svg)

**Figure 5** Final cones. (a)–(f) Contours of each configuration (2, 6, …, 22 m) and, for each contour, the circle at its
radius along the axes (dashed). With the isotropic measure, (a), (c) and (e), and the disc, (f), the contours follow the
circles; with the legacy measure, (b) and (d), they are close to squares bulging towards the diagonals. (g) Final slope
(6–14 m below the apex; mean of the 8 symmetric directions) against the direction θ in which the slope goes down. The
black lines are the theory for a planar slope (dashed: legacy; solid and dotted: isotropic measure with window
half-widths 1 and 2; dash-dotted: disc), and the grey band is the tolerance of the isotropic criterion.

| Configuration | apex (m) | C1 Σ(z − z0) (m³) | slope/$`S_C`$ axis | 22.5° | diagonal | C2 |
|---|---:|---:|---:|---:|---:|---|
| isotropic window $`r_c`$ = 1 m | 23.89 | 2.9e-11 | 1.000 | 1.005 | 1.000 | axis 0.000, diagonal 0.000 ≤ 0.03 |
| legacy window $`r_c`$ = 1 m | 20.90 | 3.8e-11 | 0.929 | 0.766 | 0.705 | diagonal 0.003 ≤ 0.03, axis/diagonal 1.317 ≥ 1.25 |
| isotropic adjacent version | 24.30 | −2.2e-12 | 1.008 | 1.052 | 0.999 | axis 0.008, diagonal 0.001 ≤ 0.03 |
| legacy adjacent version | 21.22 | 3.4e-11 | 0.946 | 0.807 | 0.706 | diagonal 0.002 ≤ 0.03, axis/diagonal 1.341 ≥ 1.25 |
| isotropic window $`r_c`$ = 1.4 m | 23.89 | −4.6e-12 | 1.000 | 0.982 | 1.000 | axis 0.000, diagonal 0.000 ≤ 0.03 |
| disc $`r_c`$ = 1 m | 23.82 | 3.5e-11 | 1.000 | 0.979 | 0.996 | axis 0.000, diagonal 0.004 ≤ 0.03 |

- In the three isotropic configurations and the disc, the final slopes along the axes and the diagonals agree with $`S_C`$ within
  0.8 %, and the contours follow the circles. Along the row through the apex, the isotropic window ($`r_c`$ = 1 m) has a
  face of slope 1.00 from the apex at 23.89 m down to 7.89 m, and below it talus of slope 0.70 that reaches the plain
  28 m from the apex. The diagonals have the same two slopes (values derived from state.dat).
- In the two legacy configurations, the slope along the diagonals agrees with $`S_C/\sqrt{2}`$ = 0.707 within 0.3 %, and
  the contours bulge towards the diagonals (more material collapses, and the apex is 3 m lower). Along the axes, 0.929 and
  0.946 are lower than $`S_C`$ of the planar-slope theory, so the criterion only looks at the ratio axis/diagonal
  (≥ 1.25). On a cone, a cell that has started to collapse towards a diagonal also sends material across its axis edges.
- In the directions in between, which are not judged (Figure 5(g)), the slope of the isotropic windows is 0.984–1.024
  for $`r_c`$ = 1 m and 0.977–1.001 for $`r_c`$ = 1.4 m. This is closer to $`S_C`$ than the planar-slope theory (at most
  1.082 for half-width 1 and 1.027 for half-width 2), and some directions are below it (the contours of a cone are
  curved, so the drops to the window cells are larger than on a plane). The isotropic adjacent version is 1.031–1.052
  at 15–37.5° and steepens as the half-width-1 theory does. The two legacy configurations differ from the theory
  1/(cos θ + sin θ) by at most 0.05 at 22.5–45°, and by −0.07 to +0.06 near the axes (0–15°). The disc is 0.976–0.999:
  opposite to the planar-slope theory (1–1.005), it is up to 2.4 % (33.75°) gentler than $`S_C`$. The face of a cone at
  the end is not planar but set by where the relaxation stops, and this case does not separate the reasons. On the cones
  the bias of the disc between directions is not clearly smaller than that of the window of half-width 1.
- The volume is conserved to rounding (at most 3.8e-11 m³ for 81 × 81 cells and 5000 updates).

![Results: final contours and sections of the axisymmetric plateau, and how the radius of the upper contours depends on direction](figs/shoulder.svg)

**Figure 6** End of the plateau with a curved section (2000 updates). (a), (b) Contours (bold: the judged 19.5, 19 and
18 m; thin: 2, 6, 10 and 14 m) and the circles at the axis radius of the judged contours (dashed). With `rf_iso` = 1 the
upper contours are close to a square indented along the diagonals; with `rf_iso` = 2 they are circles. (c) Final z
against the distance r from the centre (mean of the 4 rays along the axes and along the diagonals). Along the axes the
two configurations nearly coincide. (d) Radius of the upper contours relative to the axis, r(θ) − r(0°) (mean over the
directions symmetric to θ). The grey band is the tolerance for `rf_iso` = 2, the dashed line the criterion for
`rf_iso` = 1; the judged directions are 0°, 22.5° and 45°.

| Configuration | S1 Σ(z − z0) (m³) | radius (m) 19.5 m: axis, 22.5°, diagonal | 19 m | 18 m | S2 |
|---|---:|---|---|---|---|
| `rf_iso` = 1 | 8.5e-12 | 12.20, 11.39, 11.24 | 12.60, 11.88, 11.64 | 13.20, 12.47, 12.44 | r(0°) − r(45°) 0.97, 0.97, 0.76 ≥ 0.5 |
| `rf_iso` = 2 | 1.4e-11 | 12.20, 12.18, 12.21 | 12.60, 12.62, 12.76 | 13.20, 13.20, 13.19 | largest difference 0.02, 0.16, 0.01 ≤ 0.25 |
| initial | − | 12.80, 12.80, 12.82 | 14.00, 13.98, 13.98 | 15.64, 15.64, 15.65 | − |

- Along the axes the two configurations have nearly the same section (Figure 6(c)). The initial top and shoulder remain
  out to 12 m from the centre; beyond come a steep step from 19.8 m down to 16 m at 12–14 m, a talus bench, a second step
  from 10.3 m down to 6.0 m at 20–22 m, and talus of slope 0.70 that reaches the plain about 30 m from the centre (values
  derived from state.dat).
- With `rf_iso` = 1 the upper step along the diagonals lies about 1 m inside its position along the axes. The radius of
  the contours relative to the axis is −0.73 to −0.82 m at 22.5°, −0.76 to −0.97 m along the diagonals, and largest,
  −0.86 to −1.08 m, at 36.6–39.4°. The volume lowered below the initial terrain is 2239.86 m³, 4.9 % more than the
  2134.48 m³ of `rf_iso` = 2, and the area with z ≥ 18 m is 501 m², smaller than the 553 m² of `rf_iso` = 2 (initially
  777 m²; derived values). The ledger "rockfall moved" (total bulk volume moved) is 19 448.71 m³ and 17 940.31 m³, and
  the `fluv_dzmax` cap acts 0 times in both.
- With `rf_iso` = 2 the radius of the upper contours differs by at most 0.16 m (19 m, diagonal) in the three judged
  directions. In the directions in between, which are not judged (Figure 6(d)), the difference is −0.04 to +0.30 m, and
  one point, 19.5 m at 28.1°, exceeds the tolerance 0.25 m. The 19.5 m contour lies at the top edge of the steep step
  (where it meets the gentle surface of the remaining shoulder, slope about 0.3), and the boundary between collapsed and
  remaining cells follows the rows of grid cells, so a small shift of the boundary moves the radius by about 0.3 m from
  one direction to another.
- The contours of the lower step and the talus lie further out along the diagonals than along the axes with both
  measures (the mean radius of the 4 diagonal rays minus that of the 4 axis rays is 0.44, 0.62 and 0.62 m with `rf_iso`
  = 1 and 0.36, 0.53 and 0.53 m with `rf_iso` = 2 at the 12, 4 and 1 m contours; not judged). Since it does not depend
  on the measure, it is a dependence on direction outside the measure of the free-face height (the spreading of the
  talus at its angle of repose, for example); this test does not separate the cause.
- The volume is conserved to rounding (8.5e-12 and 1.4e-11 m³).

## Limitations

- The rules are ENCflow's own raster approximation and do not resolve overhangs, rock strength or the time scale of
  collapse. The criteria are conservation laws and consequences of the rules (inequalities at the end); nothing is
  compared with the shape of real cliffs or the amount of real talus.
- Only the final state is checked. The course of collapse (the order in which columns fall, how fast the talus spreads,
  the number of updates the support mode needs to converge) and the amount, speed and edge shape of the retreat in the
  undercut version are not checked ((7) only looks at a decrease in the cell count). The uniform lowering of the plain is
  also a derived value outside the criteria.
- (2) allows for the remaining relaxation (1e-3, 1e-2 m). The window and sea versions exceed $`H_c`$ by 4.4e-3 m and
  4.0e-3 m, and the sea version checks a state in the middle of the relaxation.
- (3), (4') and talus dissolution are judged on output with 4 decimals, so they do not distinguish differences below
  1e-4 m. (8) allows the last-digit difference of an `-Ofast` build (2.7e-15 m) with 1e-12 m.
- The grid is only Δx = 1 m, so this case does not check that the critical height of the window version is independent
  of Δx (a comparison of Δx = 1 and 4 m in examples/mesa is recorded in developer.md §48.7). Sea cells with a tide
  (`fn_tide`), the bank mode `rf_bank` and mixed grain sizes `rf_frac` are not covered (rockfall with mixed grain sizes:
  [test/bedmix](../../bedmix/en/README.md)).
- Talus dissolution is checked with rockfall frozen. Without freezing, the remaining relaxation of stage 0 (0.016 m³)
  mixes in at 1.7–3.3e-4 m, and T3 exceeds the tolerance 3e-4 m (a run not in Run.sh; the decision to freeze is recorded
  in developer.md §86.7). Soil that is not talus (residue, soil) does not dissolve.
- The cones are judged only along the axes and the diagonals (the directions in which, by the planar-slope theory, the
  isotropic measure stops exactly at $`S_C`$). The bias in the directions in between (at most 8.2 % for the window of
  half-width 1 and the adjacent version) is only shown in Figure 5(g), not judged; neither are the shape of the contours
  (the foot of the talus is close to an octagon, for example) and the axis slope of the legacy measure (5–7 % below
  $`S_C`$).
- There is one cone on a plain, the grid is Δx = Δy = 1 m, and $`r_c`$/Δx is 1 or 1.4 only. $`r_c`$ smaller than Δx
  (where the step limit becomes $`H_c\,\Delta x/r_c`$), grids with Δx ≠ Δy, and combinations with the support, undercut,
  sea and bedrock versions are not covered. In cones with larger windows (runs not in Run.sh; developer.md §197.11), the
  final slope (in the same 13 directions as Figure 5(g)) is 0.948–1.028 times $`S_C`$ with `rf_iso` = 1 and 0.959–1.044
  times with `rf_iso` = 2 at $`r_c`$ = 3 m (both steeper along the axes), and 0.938–1.000 times with `rf_iso` = 1 and
  0.986–1.000 times with `rf_iso` = 2 at $`r_c`$ = 8 m. The disc at $`r_c`$ = 1.4 m gives 0.980–1.002 times.
- The plateau with a curved section has one section (a convex shoulder as wide as $`r_c`$) on one grid, and only the
  three upper contours in three directions are judged. The scatter in the directions in between (at most 0.30 m with
  `rf_iso` = 2) is only shown in Figure 6(d). Whether `rf_iso` = 2 is direction-independent on other sections (concave
  slopes, overlapping steps) or combined with the support and undercut versions is not checked.
- Without the serial copies (`*_serial/`), ./Run_MPI.sh skips the comparison with a WARNING and only runs the checks.
  Run it after ./Run.sh.

## How to run

```bash
make
./Run.sh          # runs the 16 configurations in turn and checks them with Check_rockfall.py (6 times), Check_talus.py, Check_cone.py (6 times) and Check_shoulder.py (2 times) (about 55 s elapsed)
./Run_MPI.sh 2    # MPI (N ranks): the same checks and a byte comparison with the serial copies
python3 Fig.py    # figs/setup.webp, setup_cone.svg, setup_shoulder.svg, rockfall.webp, cone.svg, shoulder.svg (argument en: English version in en/figs/)
```

`Check_rockfall.py`, `Check_talus.py`, `Check_cone.py` and `Check_shoulder.py` decide pass/fail. After the checks,
Run.sh copies `save/`, `save_bed/`, `save_rc/`, `save_face/`, `save_uc/`, `save_sea/`, `save_cone*/` and `save_shoulder*/`
to `*_serial/`, and `result_talus1/` to `result_talus1_serial/`. Run_MPI.sh runs the same configurations on N ranks, applies the same checks, and compares
`state.dat` (also `geomorph_rockfall.dat` for the support and undercut versions; Z, Sd and Ht9998.txt for talus
dissolution) with the serial copies by `cmp`. Fig.py reads the initial terrain, Z and Ht9998 in `result*/`,
`Screen_sea.log`, and `state.dat` in `save_cone*/` and `save_shoulder*/`, so run it after ./Run.sh.

| File | Contents |
|---|---|
| `make_init.py` | initial terrain `zinit.txt` (`--sea`: `zinit_sea.txt`, `sw_sea.txt`; `--sdzero`: `sd_zero.txt`; `--cone`: `zcone.txt`; `--shoulder`: `zshoulder.txt`), run every time by Run.sh |
| `param*.txt` | the 16 configurations (configuration tables) |
| `Run.sh` / `Run_MPI.sh` | run and check |
| `Check_rockfall.py` / `Check_talus.py` / `Check_cone.py` / `Check_shoulder.py` | criteria (1)–(8) / criteria T1–T4 of talus dissolution / criteria C1 and C2 of the cones / criteria S1 and S2 of the plateau with a curved section |
| `Fig.py` | draws Figures 1–6 |
| `result*/` | ground elevation, soil thickness and talus thickness (Z, Sd, Ht; 0000 initial, 9998 final) |
| `save*/` | final `state.dat` and the private `geomorph_rockfall.dat` (talus thickness; column state and u for the support and undercut versions). `_serial` are the copies made by Run.sh |
| `Screen*.log` | screen output of each configuration (ledgers "rockfall moved", "exported to sea cells", "columns started by undercut" and others) |

## Related documents

- User's guide: [Rockfall and talus](../../../docs/en/users_guide/geomorph.md#rockfall-and-talus-f_rockfall) (parameters
  and rules), [its explanation](../../../docs/en/users_guide/sediment.md#rockfall-and-talus-f_rockfall) (rules 1–5 in
  detail), [Limestone dissolution](../../../docs/en/users_guide/geomorph.md#limestone-dissolution-f_dissol) (talus
  dissolves first)
- developer.md §48.7 (design, trials and verification of rockfall and talus), §197 (`rf_iso`, measuring the height of
  the free face independently of direction; the disc measure and the plateau with a curved section in §197.11, and the switch of the default to the disc
  in §197.12), §86.7 (talus dissolution), §84.4 (angle-of-repose collapse, same numerical
  form) (in Japanese)
- [test/repose](../../repose/en/README.md) (angle-of-repose collapse), [test/bedmix](../../bedmix/en/README.md) (rockfall
  with mixed grain sizes on the same plateau), [test/dissol](../../dissol/en/README.md) (limestone dissolution)
- Working examples: [examples/mesa](../../../examples/mesa/en/README.md) (retreat of a caprock cliff and its talus; window,
  support and undercut versions), [examples/tower_karst](../../../examples/tower_karst/en/README.md) (bedrock collapse and
  talus dissolution)

## References

The rules of rockfall and talus and of talus dissolution in this case are ENCflow's own formulation, and the expressions
compared are the rules themselves and conservation laws. The sources of the dissolution coefficients (`dissol_ceq`,
`dissol_rho`) are in
[limestone dissolution in the explanation](../../../docs/en/users_guide/sediment.md#limestone-dissolution-f_dissol).
