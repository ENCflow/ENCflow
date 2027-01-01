# Advection schemes (supplement to the shallow water chapter)

> English mirror of docs/users_guide/advection.md. The Japanese file is the master copy.

[Back to the shallow water chapter](swflow.md) | [Back to the user's guide index](../users_guide.md)

This page explains how the advection (inertia) term of the momentum equation of the shallow water computation is
discretised. It explains the equations, schemes and rules behind `f_advection_scheme`, `f_advection_donor`,
`f_advection_bend`, `f_advection_lateral` and `f_advection_diagonal` of the [shallow water chapter](swflow.md), in
enough detail to understand what the settings mean.

- The opening section "The default computation in brief" and §1–§4 describe the computation that runs with the default settings.
- §5–§7 compare the properties of the schemes, list the verification cases and describe the scalar transport.
- §8 explains the values other than the defaults, and §9 lists the changes after which results differ from earlier versions.

Related explanations:

- Details of the formulation (control-volume geometry, one-dimensional consistency, the diagonal sub-lattice mode, verification and open issues): [advection_design.md](../../advection_design.md) (Japanese)
- The crosswind numerical diffusion that the fluxes of diagonal edges produce (momentum and scalar transport), and the countermeasures for each case: [Numerical diffusion by diagonal-edge fluxes](diagonal_diffusion.md)
- How the upwind donor is treated when it falls on a thin film on the bank of a one-cell-wide channel oblique to the grid (with figures): [One-cell-wide channels and the upwind donors of the advection term](advection_donor.md)
- The cap on the edge depth climbing onto ground above the water surface (`f_dry_head_cap`): [The cap on the edge depth toward higher ground](dry_head_cap.md)
- Design history and records of the numerical experiments (for developers, in Japanese): docs/developer.md §68, §110, §113, §114

**Contents**

- [The default computation in brief](#the-default-computation-in-brief)
1. [Equations and the role of the advection term](#1-equations-and-the-role-of-the-advection-term)
2. [The ENC grid layout (recap)](#2-the-enc-grid-layout-recap)
3. [Scheme 1: cell-centre gradient (non-conservative; legacy)](#3-scheme-1-cell-centre-gradient-non-conservative-legacy)
4. [Schemes 2 and 3: momentum-conservative form](#4-schemes-2-and-3-momentum-conservative-form)
5. [Properties and choice](#5-properties-and-choice)
6. [Verification cases](#6-verification-cases)
7. [Advection scheme of the scalar transport (f_scalar_scheme)](#7-advection-scheme-of-the-scalar-transport-f_scalar_scheme)
8. [Values other than the defaults](#8-values-other-than-the-defaults)
9. [Changes that altered results (for comparing with earlier versions)](#9-changes-that-altered-results-for-comparing-with-earlier-versions)

## The default computation in brief

The defaults of the settings that concern the advection term are as follows.

| Setting | Default | Role in the default computation | Section |
|---|---:|---|---|
| `f_advection_scheme` | 3 | momentum-conservative form (momentum balance of a control volume around the edge); face velocities by MUSCL (van Leer limiter) | §4.1–§4.3 |
| `f_advection_donor` | 4 | on a flow-direction face, the velocity of the upwind donor is used only for the part of the flow it represents | §4.4.2 |
| `f_advection_bend` | 2 | on a flow-direction face, the part the donor does not represent is built from the water that actually enters the face cell | §4.4.3 |
| `f_advection_lateral` | 2 | on a lateral face, the velocity of the parallel link is used only for the part of the water entering from the side that it represents, and the rest is counted by the junction deficit | §4.4.4 |
| `p_adv_donor_eps` | 0.1 | the ratio $`\varepsilon`$ below which the three rules above regard a quantity as negligible | §4.4.2–§4.4.4 |
| `f_advection_diagonal` | 0 | the water passing the lateral faces of diagonal edges is counted by the mean of the diagonal links that cross the face (1 is another way of counting, for strong bores that travel obliquely) | §4.2, §8.1 |
| `f_inflow_edge` | 0 | edges touching the outer cells of an inflow section have no advection term | §4.4.1 |
| `f_scalar_scheme` | 3 | the face concentrations of the scalar transport (suspended sediment, water quality and so on) also use link-wise MUSCL | §7 |

The three defaults of `f_advection_donor`, `f_advection_bend` and `f_advection_lateral` are meant to be used together
with the default `f_dry_head_cap = 4` of the cap on the edge depth
([The cap on the edge depth toward higher ground](dry_head_cap.md)); §8.2 says what happens when the combination is
broken.

The advection term of each edge is computed at the start of the step in the following order. Edge $`e`$ runs from the
reference cell $`c`$ to the neighbour cell $`n`$, $`u_e`$ is its normal velocity, and line $`k`$ is the line joining
cells $`c`$ and $`n`$.

1. The advection terms $`A_e`$ of all edges are computed together from time-level-$`n`$ values only. The recomputations within the step (adaptive Runge–Kutta) also use these values (§4.5).
2. A control volume (a rectangle of length $`L_k`$ and width $`W_k`$) is taken around the edge, and the mass fluxes $`Q_f`$ through its four faces are determined. The flow-direction faces $`c`$ and $`n`$ use the component of the cell-average discharge along line $`k`$; the lateral faces $`\pm t`$ use the actual discharge of the links crossing the face (§4.2).
3. For each face through which water enters, the velocity $`\bar u_f`$ it carries is determined: on the flow-direction faces by MUSCL from the velocities of the five edges on line $`k`$, on the lateral faces by first-order upwinding from the velocity of the parallel neighbouring link (§4.3). Faces through which water leaves have $`\bar u_f = u_e`$ (no contribution).
4. When that upwind value does not represent the water actually entering through the face (the donor is a wall, a dry cell or a thin film, a deep cell with almost no flow, or a main stream running fast alongside), only the represented part (weight $`w`$) is used, and the rest takes a value built from the water actually entering the face cell (§4.4.2–§4.4.4).
5. Edges touching cells that supply no momentum (sea cells, inflow-section cells) and edges dry on both sides get a zero advection term (§4.4.1).
6. The contributions of the faces are summed into $`A_e`$ (next equation) and added to the update of the momentum equation (§1).

```math
A_e = -\,\frac{\ell_m}{\bar h_e\,L_k\,W_k}\,\sum_f Q_f\,\bigl(\bar u_f - u_e\bigr)
```

The face velocities of step 4 take the following forms on the flow-direction and lateral faces.

```math
\bar u_c = u_e + w\,(\bar u_k - u_e) + (1 - w)\,(\bar u_p - u_e),\qquad
\bar u_t = u_e + w_t\,(u_\parallel - u_e) + (1 - w_t)\,\Delta_\mathrm{join}
```

- $`\bar u_k`$ is the MUSCL value on line $`k`$, $`w`$ the weight with which it is used (§4.4.2), and $`\bar u_p`$ the value built from the water entering the face cell (the path value; §4.4.3). With $`w = 1`$ this is the usual upwind value; when the donor is a wall or a dry cell, $`w = 0`$.
- In the $`1 - w`$ part of a flow-direction face, the amount by which the edge velocity exceeds the speed of the arriving water is also counted as a deceleration (§4.4.3).
- $`u_\parallel`$ is the velocity of the parallel link, $`w_t`$ the weight with which it is used, and $`\Delta_\mathrm{join}`$ the momentum deficit of water joining from another direction (§4.4.4).
- The construction of the weights, the path value and the junction deficit is ENCflow's own.

![Where the rules of the default computation act](../../figs/advection_rules_en.svg)

**Figure: where the rules of the default computation act.** The control volume (orange) of edge e (c → n) and its four faces. When water enters through flow-direction face c, the upwind value is taken from the upstream link on line k (blue); when water enters through lateral face +t, from the parallel link (green). The purple arrows are the water actually entering. Only the part of the entering water that the donor represents is counted with the upwind value, and the rest is built from the entering water (formulas on the right; §4.4.2–§4.4.4).

## 1. Equations and the role of the advection term

ENCflow solves the two-dimensional shallow water equations, the continuity
equation and the momentum equation ($`h`$: depth, $`z`$: ground elevation,
$`\mathbf{u} = (u, v)`$: depth-averaged velocity, $`n`$: Manning's roughness).

```math
\frac{\partial h}{\partial t} + \nabla\cdot(h\mathbf{u}) = 0
```

```math
\frac{\partial \mathbf{u}}{\partial t}
+ \underbrace{(\mathbf{u}\cdot\nabla)\,\mathbf{u}}_{\text{advection}}
= -\,g\,\nabla(z + h)
\;-\; \frac{g\,n^2\,|\mathbf{u}|}{h^{4/3}}\,\mathbf{u}
\;+\;\cdots
```

The right-hand side holds the pressure (water-surface slope) term and the
friction term; drag, diffusion, non-hydrostatic and other terms are added
depending on the settings. The advection term is the term by which the flow
carries its own momentum. It matters wherever the velocity changes in space:
bores, hydraulic jumps, sudden contractions and expansions, bends and
confluences. On gentle hillslopes and in wide-area inundation its
contribution is small, and the local-inertia setting
(`f_govequation = 1`; formerly written "diffusive wave") drops it.
The meaning of each term and the kinds of approximation that drop terms
are in the primer
[The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md).

Combined with the continuity equation, the same momentum equation can also be
written in **conservative form** (as a momentum flux).

```math
\frac{\partial (h\mathbf{u})}{\partial t}
+ \nabla\cdot(h\,\mathbf{u}\otimes\mathbf{u})
= -\,g\,h\,\nabla(z + h) \;-\;\cdots
```

For smooth flow the two forms are the same thing, but **across a
discontinuity (a bore or a hydraulic jump) only the conservative form gives
the correct jump conditions (Rankine–Hugoniot)**. A finite difference of the
non-conservative term $`(\mathbf{u}\cdot\nabla)\mathbf{u}`$ loses momentum
across the discontinuity: the bore lags and oscillations appear behind it.
This is the essential difference between scheme 1 and schemes 2 and 3
(§3, §4).

**The update on the ENC grid.** The ENC grid takes the edge-normal velocity
$`u_e`$ as its unknown. For the edge $`e`$ from the reference cell $`c`$ to its
$`k`$-th neighbour $`n`$ (normal $`\mathbf{n}_k`$, distance between the cell
centres $`L_k`$), the update treats friction semi-implicitly:

```math
u_e^{\,n+1} = \frac{u_e^{\,n} + \left(A_e + G_e\right)\Delta t}{1 - F_e\,\Delta t},
\qquad
G_e = -\,g\,\frac{\eta_n - \eta_c}{L_k}
```

$`G_e`$ is the pressure term from the slope of the water surface
$`\eta = z + h`$, $`F_e \le 0`$ is the friction and drag coefficient, and $`A_e`$
is the subject of this page, the advection term
$`-\left[(\mathbf{u}\cdot\nabla)\mathbf{u}\right]\cdot\mathbf{n}_k`$
evaluated on edge $`e`$. $`A_e`$ is precomputed for every edge at the start of
the step from time-level-$`n`$ quantities only, and it stays at that value
during the recomputation stages of the adaptive Runge–Kutta.

## 2. The ENC grid layout (recap)

As in figure (a) of the [shallow water chapter](swflow.md), depth $`h`$ and
ground elevation $`z`$ sit at the cell centres, and the normal velocity $`uv`$
and the flux per unit width $`mn`$ sit on the edges to the eight surrounding
cells (four axis and four diagonal directions). Three quantities are used in
the explanation of the advection term.

| Symbol | Location | Meaning |
|---|---|---|
| $`u_e`$ (array uv) | edge | normal velocity, positive from the reference cell toward the neighbour |
| $`q_c = (m_c, n_c)`$ (arrays m, n) | cell centre | cell-average flux per unit width; the same definition the continuity equation sees, composed from the edge fluxes $`mn`$ with geometric weights |
| $`\mathbf{u}_c = (u_c, v_c)`$ (arrays u, v) | cell centre | cell velocity, reconstructed from the edge velocities with geometric weights |

The geometry of edge $`k`$ is the distance between the cell centres $`L_k`$
(axis: $`\Delta x`$ or $`\Delta y`$; diagonal:
$`\Delta r = \sqrt{\Delta x^2 + \Delta y^2}`$) and the unit normal
$`\mathbf{n}_k = (n^x_k, n^y_k)`$. Reduced to one dimension, the reconstructed
cell velocity is exactly the mean of the two edges,
$`u_c = (u_{i-1/2} + u_{i+1/2})/2`$, whatever `p_diagratio` is. The
properties of scheme 1 (§3) follow from this fact.

## 3. Scheme 1: cell-centre gradient (non-conservative; legacy)

This scheme is kept to reproduce cases calibrated with older versions (`f_advection_scheme = 1`; §8.2). Use the
default scheme 3 for new computations. Its stencil is panel (a) of the figure in §4.2, and it is computed in three
steps.

**(1) Gradient at the cell centre.** At every wet cell $`c`$, $`\nabla u`$ and
$`\nabla v`$ are weighted averages of the differences to the eight neighbours
(the $`x`$ derivative as an example; $`\delta i_k \in \{-1, 0, 1\}`$ is the
$`i`$ offset of neighbour $`k`$).

```math
\left.\frac{\partial u}{\partial x}\right|_c
\approx \frac{\displaystyle\sum_{k=1}^{8} w_k\,(u_k - u_c)\,\frac{\delta i_k}{\Delta x}}
{\displaystyle\sum_{k=1}^{8} w_k},
\qquad
w_k = w^{x}_k\;\omega_k\;\chi_k
```

$`w^x_k`$ is the geometric weight of the axis and diagonal directions (the
passage-width share), $`\chi_k`$ is 1 when the neighbour is valid and wet and
0 otherwise (dry cells and cells outside the domain are left out of the
difference), and $`\omega_k`$ is the upwind weight.

```math
\omega_k = \max\!\left(1 - \frac{p}{2}\,\bigl(1 - \hat w_k\bigr),\; 0\right),
\qquad
\hat w_k = -\,\frac{\mathbf{u}_c\cdot\mathbf{n}_k}{|\mathbf{u}_c|}\in[-1, 1]
```

$`p`$ is `p_adv_upwind_index` (default 0.5). An upwind neighbour ($`\hat w_k = 1`$) always
has weight 1, a downwind neighbour ($`\hat w_k = -1`$) has weight $`1 - p`$.
$`p = 0`$ is a symmetric central difference, $`p = 1`$ a one-sided (first-order
upwind) difference that ignores the downwind side. The velocity enters as $`u\,\ell_m`$, with the effective inertia
coefficient $`\ell_m`$ derived from the building porosity `gv`
([Geographic information](geoinfo.md)).

**(2) Advection term of the cell.**

```math
\mathbf{T}_c = -\left(
u_c\frac{\partial u}{\partial x} + v_c\frac{\partial u}{\partial y},\;
u_c\frac{\partial v}{\partial x} + v_c\frac{\partial v}{\partial y}
\right)
```

**(3) Projection onto the edge.** The mean of the two cells is projected
onto the normal.

```math
A_e = \tfrac{1}{2}\left(\mathbf{T}_c + \mathbf{T}_n\right)\cdot\mathbf{n}_k
```

Properties (the numbers are in the table of §5):

- It is non-conservative. Because it is not written as a momentum flux, it loses momentum at discontinuities. In the wet-bed dam break (Stoker's analytical solution[^stoker57]) the bore lags, and a 2Δx oscillation behind the bore and a standing hump at the dam site appear. Stronger upwinding ($`p \to 1`$) increases the lag.
- It smooths over five edges. The cell velocity is the mean of the two edges, so the chain "centre → gradient → two-cell mean" is a derivative damped by an extra factor $`\cos^2(\kappa L/2)`$ relative to the compact central difference on the edges, $`(u_{e+1} - u_{e-1})/2L`$ (0.5 at a wavelength of $`4L`$, 0.85 at $`8L`$). The advection term of short waves is halved, so wave forms are smeared whether or not upwinding is used. The effective stencil is the dashed 4×3 cells of figure (a).
- The result on real terrain changes a great deal with the upwind index. With a small index the velocity grows on a fine grid and the computation becomes unstable; with a large index the runoff becomes slower and smaller ([example chichibu_flood](../../../examples/chichibu_flood/en/README.md#treatment-of-the-advection-term)).

## 4. Schemes 2 and 3: momentum-conservative form

### 4.1 Idea: a momentum control volume around the edge

Even on a staggered layout, if a control volume $`\Omega_e`$ is taken around
edge $`e`$ and the conservative momentum equation is integrated over it, the
advection term can be written as the momentum flux through its faces (the
staggered conservative scheme of Stelling & Duinmeijer[^sd03], extended to
the eight directions of the ENC grid).

```math
\frac{d}{dt}\int_{\Omega_e} h\,u\;dA
\;+\;\oint_{\partial\Omega_e} u\,\bigl(h\mathbf{u}\cdot\mathbf{n}\bigr)\,ds
\;=\;\cdots
```

Subtracting $`u_e`$ times the continuity equation over the same volume,

```math
u_e\left[\frac{d}{dt}\int_{\Omega_e} h\;dA
+ \oint_{\partial\Omega_e}\bigl(h\mathbf{u}\cdot\mathbf{n}\bigr)\,ds\right] = 0,
```

gives an equivalent non-conservative expression in terms of the mass flux
$`Q_f`$ through each face $`f`$ (positive outward) and the velocity $`\bar u_f`$
carried through that face.

```math
\boxed{\;
A_e = -\,\frac{1}{\bar h_e\,L_k\,W_k}\,\sum_{f}\,Q_f\,\bigl(\bar u_f - u_e\bigr)
\;}
```

$`\bar h_e`$ is the depth of the control volume and $`L_k W_k`$ its area. This
form has two merits.

- Momentum is conserved discretely. The same mass fluxes $`Q_f`$ as in the continuity equation are used, so when summed over all edges the face fluxes cancel and no momentum is lost across a discontinuity. Without a Riemann solver, bores and hydraulic jumps travel at the correct speed for every Froude number (adopted by SWASH, D-Flow FM and 3Di)[^sd03]. On the ENC grid, only the default way of counting on the lateral faces of diagonal edges does not satisfy this condition exactly, and strong bores oblique to the grid axes therefore lag by up to a few per cent (§4.4.5, §8.1).
- The direction is intuitive. With first-order upwinding ($`\bar u_f`$ = the velocity on the inflow side) an outflow face has $`\bar u_f = u_e`$ and contributes nothing; only the inflow faces pull $`u_e`$ toward the velocity of the water that enters. Nothing flows in from a wall or a dry bed (§4.4 treats faces whose upwind value does not represent the entering water).

### 4.2 Control volume and faces

![Advection stencils and control volumes](../../figs/advection_cv_en.svg)

**Figure: advection stencils and control volumes.** (a) Cell-centre gradients and projection to the edge for scheme 1; (b)(c) axis and diagonal edges for schemes 2 and 3. Orange areas are momentum control volumes and orange markers are the updated edges. Arrows indicate positive flux directions: c → n on the flow-direction faces, outward on the lateral faces. Dotted lines are the links used for the lateral fluxes, and green markers are the parallel links that supply the velocity on inflow (two, before and after the face, for a diagonal edge). For square cells, the control-volume area is one cell for both axis and diagonal edges.

The control volume is a rectangle centred on edge $`e`$: its length along
line $`k`$ is $`L_k`$ (from the centre of cell $`c`$ to the centre of $`n`$) and its
width across is $`W_k`$ (the perpendicular distance to the parallel
neighbouring links).

| Edge | $`L_k`$ | $`W_k`$ | Area $`L_k W_k`$ (square cells) |
|---|---|---|---|
| axis ($`x`$ normal) | $`\Delta x`$ | $`\Delta y`$ | one cell |
| axis ($`y`$ normal) | $`\Delta y`$ | $`\Delta x`$ | one cell |
| diagonal | $`\Delta r`$ | $`\Delta x\Delta y/\Delta r`$ | one cell (c and n are the centres of the flow-direction faces) |

The diagonal links parallel to a diagonal edge are spaced $`\Delta x\Delta y/\Delta r`$ apart across it
($`\Delta x/\sqrt2`$ for square cells), with alternating parity of $`i+j`$; $`W_k`$ is that spacing. A diagonal link
joins only cells of the same parity, so taking the width to the link of the opposite parity, and using the mean of
the two such links as the upwind value of the lateral face, lets the advection term damp even a diagonal circulation
that rotates oppositely on the even and odd sub-lattices (divergence-free, so untouched by the pressure term)
([test/sublattice](../../../test/sublattice/en/README.md)).

There are four faces, with the following mass fluxes ($`Q_f`$ is the flux per
unit width $`q`$ times the length of the face).

- Flow-direction faces $`c`$, $`n`$ (through the cell centres, with normal $`\mathbf{n}_k`$): the cell flux projected onto line $`k`$, $`q_c = m_c\,n^x_k + n_c\,n^y_k`$, and likewise $`q_n`$; $`Q = q\,W_k`$. This is exactly the cell-average flux the ENC continuity equation sees, and in one dimension it equals the "mean of the two edges on the line" of S&D.
- Lateral faces $`\pm t`$ (parallel to line $`k`$): the sum of the actual discharges of the ENC links that cross the face, divided by the face length, $`q_{t\pm}`$ (positive outward); $`Q = q_{t\pm}\,L_k`$.
  - For axis edges it uses the discharge the continuity equation passes through each link (unit-width flux $`mn`$ × passage width × reassignment factor of blocked diagonal openings; see the [ENC grid chapter](encgrid.md) and `f_opening_dynamic`): half of each parallel axis link of c and n (the dotted lines in figure (b)) plus the full diagonal links (±t, +k) of c and (±t, −k) of n. In uniform flow this equals the mean of the edges before and after the face, and a link blocked by terrain or a wall contributes zero.
  - For diagonal edges it is the mean of the unit-width fluxes $`mn`$ of the two diagonal links that cross the face (those leaving c and n across the edge; the dotted lines in figure (c)), multiplied by the open fraction of the two axis links that cross the face (0.29 less per link whose far cell is invalid or dry; 0.41 with both blocked). On cells that are not square, they are combined with the axis links along the short side ("Diagonal edges on cells that are not square" below).
  - The actual discharges are used instead of projecting the cell flux at the face centre so that no flux is counted on faces blocked by terrain where no water actually passes (counting it lets the advection term, amplified by $`1/\bar h_e`$ in a thin control volume, blow up).
- The upwind velocity $`\bar u_{t\pm}`$ of an inflow through a lateral face is the value of the parallel neighbouring edge for axis edges, and for diagonal edges the mean of the two parallel links of the opposite parity before and after the face (on cells that are not square, a mean weighted by the distance from the centre of the face). On a face where only one of the two exists, its value is used only when its depth (the mean of its two end cells) is 1/2 to 2 times $`\bar h_e`$; otherwise the face is treated like a wall, $`\bar u_t = u_e`$.

The implemented expression expands to the following ($`q_c`$ positive from
$`c`$ to $`n`$, $`q_{t\pm}`$ positive outward).

```math
A_e = -\,\frac{\ell_m}{\bar h_e}\left[
\frac{q_n\,(\bar u_n - u_e) - q_c\,(\bar u_c - u_e)}{L_k}
+ \frac{q_{t+}\,(\bar u_{t+} - u_e) + q_{t-}\,(\bar u_{t-} - u_e)}{W_k}
\right],
\qquad
\bar h_e = \max\!\left(\frac{h_c + h_n}{2},\;\frac{dd}{2}\right)
```

$`\bar h_e`$ is taken at time level $`n`$ (ENC solves momentum before
continuity, so $`h^{n+1}`$ is unknown). With sub-grid channels ([Channels](channel.md)) the water volume per unit
area of the cell ($`h \times`$ channel width fraction, or the equivalent depth
when the cross-section σ is active) replaces $`h`$, so that it stays
consistent with $`q`$. $`\ell_m`$ is the same effective inertia coefficient as
in scheme 1.

**Diagonal edges on cells that are not square.** On square cells, the diagonal links that cross a lateral face are normal to
the face, and the midpoints of the two parallel links are at the same distance from the centre of the face. On cells that are
not square ($`\Delta x \ne \Delta y`$), neither holds.

![Links crossing the lateral face of a diagonal edge, and the parallel links, on square and elongated cells](../../../test/rectcell/en/figs/faces.svg)

**Figure: lateral face and links of a diagonal edge.** Control volume of edge c–n (yellow) and its lateral face (thick black; t is the normal). (a) On square cells the diagonal link d′ (blue) crosses the face at a right angle, and the midpoints of the two parallel links (green) are at the same distance from the centre of the face. (b) On elongated cells d′ crosses the face obliquely, and the axis link e along the short side (orange) leaves on the same side. The distances to the two midpoints become $`\Delta x^2/\Delta r`$ and $`\Delta y^2/\Delta r`$.

The flux across the face and the velocity of the entering water are therefore obtained as follows.

```math
q_t = \frac{a}{b}\,\varphi\,\frac{q_{d',c} + q_{d',n}}{2} + \frac{b^2 - a^2}{b\,\Delta r}\,\frac{q_{e,c} + q_{e,n}}{2},
\qquad
\bar u_t = \frac{\Delta y^2\,u_{i} + \Delta x^2\,u_{j}}{\Delta r^2}
```

$`a`$ and $`b`$ are the lengths of the short and the long side of the cell. $`q_{d'}`$ and $`q_e`$ are the unit-width fluxes of the
diagonal link and of the axis link along the short side, and the links leaving c and n on the side of the face are averaged.
$`\varphi`$ is the open fraction above, and $`u_i`$ and $`u_j`$ are the velocities of the parallel links shifted by one column and by one
row. The normal t lies between d′ and e, so the coefficients are never negative. On square cells the coefficients are 1 and 0 and the
weights are 1/2 each, which gives the expressions in the list above. The coefficients and the weights follow from the geometry
alone; there is nothing to tune. The flux is built from the discharges that actually pass so that a blocked link contributes zero
(ENCflow's own; verified in [test/rectcell](../../../test/rectcell/en/README.md)).

There is another way of counting for the lateral faces of diagonal edges (`f_advection_diagonal = 1`). It is meant for
strong bores and hydraulic jumps oblique to the grid axes, and is explained in §8.1.

### 4.3 Face velocities: first-order upwind (scheme 2) and MUSCL (scheme 3)

![Face-value reconstruction and limiter](../../figs/advection_muscl_en.svg)

**Figure: streamwise face reconstruction and limiter.** (a) First-order upwind (2) and MUSCL (3) for inflow through face c. The five edge values are 0.35, 0.45, 0.95, 1.05 and 1.08, giving r = 0.2 and ψ = 1/3 at face c. (b) The van Leer limiter and the references ψ = 0, 1, r. The pale-blue comparison band lies between min(r, 1) and min(2r, 2) for r ≥ 0. Lateral faces use first-order upwinding.

For the flow-direction faces, $`\bar u`$ is taken from the upwind side of
the flow through the face, among the five edge velocities on line $`k`$,
$`u_{mm}, u_m, u_e, u_p, u_{pp}`$ (the markers along line k in control-volume panels (b), (c)).
For face $`c`$:

| Flow through face $`c`$ | upwind $`u_\mathrm{up}`$ | downwind $`u_\mathrm{dn}`$ | further upwind $`u_\mathrm{upup}`$ |
|---|---|---|---|
| $`q_c \ge 0`$ (into the control volume) | $`u_m`$ | $`u_e`$ | $`u_{mm}`$ |
| $`q_c < 0`$ (out of the control volume) | $`u_e`$ | $`u_m`$ | $`u_p`$ |

Face $`n`$ is symmetric. The face value is reconstructed from these three
values.

```math
\bar u =
\begin{cases}
u_\mathrm{up} & \text{scheme 2 (first-order upwind)}\\[4pt]
u_\mathrm{up} + \dfrac{\psi(r)}{2}\,\bigl(u_\mathrm{dn} - u_\mathrm{up}\bigr),
\quad r = \dfrac{u_\mathrm{up} - u_\mathrm{upup}}{u_\mathrm{dn} - u_\mathrm{up}}
& \text{scheme 3 (MUSCL)}
\end{cases}
```

```math
\psi(r) = \frac{r + |r|}{1 + |r|}\quad\text{(van Leer)}
```

The limiter $`\psi`$ is van Leer's[^vanleer79], the curve in figure (b). At $`r = 1`$ (uniform slope)
$`\psi = 1`$ and $`\bar u = (u_\mathrm{up} + u_\mathrm{dn})/2`$ is the
second-order central value; for $`r \le 0`$ (e.g. opposite signs of adjacent slopes)
$`\psi = 0`$ and the face value degrades to first-order upwind. The curve
lies inside Sweby's TVD region[^sweby84], limiting slopes near extrema in accordance
with a one-dimensional TVD design. The pale-blue area is a comparison band
within that region. Schemes 2 and 3 differ in
this one line of the face value only; the rest of the path is shared.

The lateral faces use first-order upwinding: on inflow ($`q_t < 0`$) the
velocity of the parallel neighbouring edge $`u_{t\pm}`$ (green in the control-volume figure),
on outflow $`u_e`$ (no contribution). On both the flow-direction and the lateral faces, when the upwind value does
not represent the water actually entering through the face, the rules of §4.4 apply.

### 4.4 When the upwind value does not represent the entering water (walls, dry cells, boundaries)

The upwind value of §4.3 is the velocity of the donor edge. When the donor cell is a wall, a dry cell or a sea cell,
or is a thin film, a deep cell with almost no flow, or a main stream running fast alongside, that velocity does not
represent the velocity of the water actually entering through the face. Used as it is, it creates acceleration or
deceleration (a brake) that exists only in the computation, with no exchange of water behind it. By default it is
treated by the following rules.

| Section | Target | Rule |
|---|---|---|
| §4.4.1 | cells that supply no momentum, and edges without an advection term | not used as donors; the advection term is set to zero |
| §4.4.2 | the donor of a flow-direction face (`f_advection_donor = 4`) | its velocity is used only for the part of the flow the donor represents (weight $`w`$) |
| §4.4.3 | the part of a flow-direction face the donor does not represent (`f_advection_bend = 2`) | built from the discharge, depth and speed of the water entering the face cell |
| §4.4.4 | lateral faces (`f_advection_lateral = 2`) | the velocity of the parallel link is used only for the part it represents, and the rest is counted by the junction deficit |
| §4.4.5 | limits of the default rules | |

#### 4.4.1 Cells that supply no momentum, and edges without an advection term

| Where | Treatment | Reason |
|---|---|---|
| the donor cell of a flow-direction face is outside the domain, invalid (outside the mask) or dry ($`h < dd`$) | not used as the donor ($`w = 0`$); the value of the face is built from the water actually entering the face cell (§4.4.3) | reading the stored velocity 0 would treat the face as "water with zero velocity flowing in from a wall", creating an artificial head loss at every bend of a one-cell-wide channel ([test/bendloss](../../../test/bendloss/en/README.md)) |
| cells behind a virtual wall face (channel levees, coastal levees, ridges of paddy plots) | counted the same as dry cells, even when wet | so that the velocity of the still water behind the wall does not mix into the momentum of the flow on this side ([test/wallpond](../../../test/wallpond/en/README.md), [test/uniflow](../../../test/uniflow/en/README.md)) |
| sea cells (tide-level boundary; sea mask `fn_sw`) | edges touching sea cells have no advection term ($`A_e = 0`$); on other edges, sea cells are used neither as donors nor as the far donors of MUSCL | the apparent water column `hsea0` and the zero flux bear no relation to the real water column and flux |
| cells with a normal face of an inflow section (including closed corner cells) | the advection terms of the edges touching these cells are set to zero (`f_inflow_edge = 0`) | the prescribed face passes the whole discharge of the section through a normal face of passage width 0.414 dx and lacks the diagonal links outside the frame, so the cell-average discharge is not consistent as a face flux of the control volume |
| the cell beyond the further-upwind edge $`u_\mathrm{upup}`$ of MUSCL is outside the domain or invalid | that face uses first-order upwinding | reading 0 gives $`r \gg 1`$ and $`\psi \to 2`$ (anti-diffusion), and the first edge flowing out of a prescribed boundary blows up |
| edges with an invalid neighbour, zero passage width or dry on both sides; with `f_channel_advection = 0`, edges including a channel cell | $`A_e = 0`$ | the same conditions as the momentum equation ([Channels](channel.md)) |

- Virtual wall faces are determined by the same test as the discharge over the wall (for channel levees, edges whose crest is higher than the ground on both sides; for coastal levees, edges between a cell of the sea-side mask and a land cell with a crest; for the ridges of paddy plots (representation B; [paddy field dams](paddy.md#resolved-plots-b)), the edges on the rim of a plot, including the outlet edge). They count as walls regardless of the water level, even during overtopping (the discharge of a wall edge is given by the weir formula and does not pass through the momentum equation). Breach sites are tested with the effective crest, and a breach opened down to the ground is not counted as a wall. The diagonal edges between land cells that are closed because they would cross a river with levees, one cell wide and joined only at corners ([Channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges)), count as walls too.
- With `f_wall_length = 0` (the earlier treatment), the ridges of paddy plots do not count as walls. Water behind a ridge is then counted like any wet neighbour, and its velocity mixes in. In a trial of uniform flow 1 m deep, still water behind the ridge made the discharge 8 % smaller in the row next to the ridge and 11 % smaller in the row after it than dry ground behind the ridge did.
- Rules that weight by the discharge of links crossing a face (the junction deficit of §4.4.4 and so on) count only the water that actually crosses the wall (overflow), so they apply unchanged with virtual wall faces. This treatment is a convention of ENCflow's own; even for a deeply submerged levee it approximates by not counting the lateral exchange of momentum across the wall ([Channels explained](channel_models.md) §1).
- For the cells of an inflow section, `f_inflow_edge = 1` or `2` can be chosen, for example in computations where the bed right beside or below the inlet moves (§8.1).

#### 4.4.2 Flow-direction face: weight of the donor (f_advection_donor = 4)

The upwind value of flow-direction face $`c`$ is the MUSCL value $`\bar u_k`$ of the upstream link on line $`k`$
(cell $`B`$ → face cell $`c`$). The flux $`F`$ through the face, however, is the whole of the water entering face cell
$`c`$. When almost no water comes from $`B`$ and most of it enters through links in other directions, applying
$`\bar u_k`$ to the whole amount lets the slow velocity of $`B`$ brake the flow. This happens in one-cell-wide channels
oblique to the grid, when $`B`$ is a thin film on the bank, or a shelf covered by water spilled from the channel or
the pool in the corner of a bend (deep, but with almost no flow). The default rule uses $`\bar u_k`$ only for the part
of the flow that the link from $`B`$ represents.

![Weight of the donor on a flow-direction face](../../figs/advection_stream_en.svg)

**Figure: weight of the donor on a flow-direction face.** (a) How the links carrying water into face cell c are classified (axis edge shown; edge e runs from c to n). The link on line k (B → c; blue) has ω = 1. A forward link (purple) has ω = 1 when the link on line k carries enough discharge; otherwise, for water that came along the same channel, it drops to the discharge ratio θ. Orthogonal and backward links (grey) have ω = w₃. (b) A one-cell-wide channel oblique to the grid where B is a deep corner cell with almost no flow (light blue). Most of the water enters through a forward link, so θ ≪ 1 and w is small, and the slow velocity of B is not applied to the whole flow. (c) The ratio of the discharges of the link on line k and a forward link in uniform flow. When the ratio is at least 1/κ = 0.5 (the edge within 61° of the flow direction), θ = 1 and w = 1.

The weight $`w`$ is the flux $`F`$ of the face split into the streams $`F_l`$ of the links $`l`$ entering the face
cell, averaged with the degree $`\omega_l`$ to which each link is represented.

```math
w = \frac{\sum_l \omega_l\,F_l}{\sum_l F_l},\qquad
F_l = g_l\,Q_l + \Bigl(F - \sum_m g_m\,Q_m\Bigr)\,\frac{Q_l}{\sum_m Q_m}
```

$`Q_l`$ is the discharge from link $`l`$ into the face cell, and $`g_l`$ is the geometric factor for the share of that
inflow in the flux of the face (the same weights as those that build the cell-average discharge from the discharges
of the eight links). The second term distributes the part of the face flux on the outflow side in proportion to the
inflows.

```math
\omega_l = \begin{cases}
1 & \text{link on line } k\\
\theta_l + (1-\theta_l)(1-\omega_o)\,w_3 & \text{forward link}\\
w_3 & \text{orthogonal or backward link}
\end{cases},\qquad
\theta_l = \min\left(1,\ \frac{\kappa\,Q_k}{Q_l}\right)
```

- A forward link is a link other than the one on line $`k`$ whose inflow has a component along the edge ($`g_l > 0`$): the two diagonal links for an axis edge, the two axis links for a diagonal edge. $`Q_k`$ is the discharge of the link on line $`k`$, and $`\kappa = 2`$. When the link on line $`k`$ carries at least $`1/\kappa`$ of the discharge of a forward link, it is regarded as representing that flow too ($`\theta_l = 1`$). In uniform flow $`w = 1`$ when the edge is within 61° of the flow direction, so the value of a flow the grid resolves does not change.
- On cells that are not square, the ratio of the discharges $`Q_k/Q_l`$ in $`\theta_l`$ is multiplied by the factor $`0.707\,W_l/(W_k\cos\varphi)`$ before it is compared (ENCflow's own rule; $`W_k`$ and $`W_l`$ are the passage widths of the links in open water, and $`\varphi`$ is the angle between the two links). The passage width and the angle depend on the direction (the passage widths are 0.83 : 3.41 : 0.66 along the long side, along the short side and on the diagonal, on cells with an aspect ratio of 2), and comparing the discharges as they are would count the diagonal links as weak flows even within a uniform flow along the short side. The factor brings the ratio in a uniform flow along link $`l`$ to its value on square cells (0.707 with the default `p_diagratio`). It is 1 when $`l`$ is the link along the long side.
- $`\omega_o`$ is the fraction of the inflow into the source cell of a forward link that entered through links in directions with a component along the edge ($`g > 0`$, including the direction of line $`k`$). Water that has come down the staircase of the same channel ($`\omega_o = 1`$) is not given the slow velocity of the link on line $`k`$, while tributary water from another direction ($`\omega_o = 0`$) is treated like flow entering at right angles.
- $`w_3`$ is a weight that drops below 1 only when the donor $`B`$ carries almost no water and is also thin (next equation; deep stagnant water is not pulled). The mechanism and examples are in [One-cell-wide channels and the upwind donors of the advection term](advection_donor.md).

```math
w_3 = \min\left(1,\ \max\left(\frac{Q_k}{\varepsilon\,Q_\mathrm{max}},\ \frac{h_d}{\varepsilon\,h_c}\right)\right)
```

$`Q_\mathrm{max}`$ is the largest discharge among the links entering the face cell, $`h_d`$ and $`h_c`$ are the depths
of the donor and of the face cell, and $`\varepsilon`$ is `p_adv_donor_eps`.

When the flow being split is negligibly small, $`w`$ is pulled continuously toward $`w_3`$ ($`Q_\mathrm{out}`$ is the
sum of the outflows of the face cell, $`q_f`$ the unit-width discharge of the face, and $`q_e`$ the unit-width
discharge of this edge).

```math
w \leftarrow w_3 + (w - w_3)\,\min\left(1,\ \frac{\sum_l Q_l}{\varepsilon\,Q_\mathrm{out}}\right)\min\left(1,\ \frac{q_f}{\varepsilon\,\lvert q_e\rvert}\right)
```

This keeps the weight from being decided by round-off in face cells with almost no inflow (cells from which water
leaves in all directions, cells with a prescribed discharge) and on faces with almost no discharge (faces of cells
from which water leaves on both sides of the line of the edge), as at the centre or axis of a symmetric flow.
$`\omega_o`$ is pulled toward 1 in the same form when the inflow into the source cell is below $`\varepsilon`$ times
the outflow of that cell. The part where the weight falls short of 1 ($`1 - w`$) is counted with the value of §4.4.3.

#### 4.4.3 Flow-direction face: the value for the part the donor does not represent (f_advection_bend = 2)

A flow-direction face whose donor is a wall or a dry cell ($`w = 0`$) is a face that the flow enters by turning in from
the side. The edge just after a bend of a one-cell-wide channel is the typical case. Setting $`\bar u = u_e`$ there (no
contribution) would give the edge just after the bend none of the momentum of the flow from upstream. In an
accelerating reach (the outlet of a pond, just before a drop) it would send supercritical flow downstream above the
energy head set by the upstream water level, and in a decelerating reach (the foot of a drop) it would lose the
momentum of the falling flow. By default, the $`1 - w`$ part is counted with two terms built from the water actually
entering the face cell.

![The part a flow-direction donor does not represent](../../figs/advection_bend_en.svg)

**Figure: the part a flow-direction donor does not represent.** (a) The edge e just after a bend of a one-cell-wide channel. The upstream cell B on line k is a bank (a wall or a dry cell); the water enters face cell c through link l from below, turns, and leaves through e. The path value is the velocity the entering water would have flowing through the width of e at the depth it arrived with. (b) Deceleration above the speed a of the arriving water (side view). The amount by which the velocity u_e of e exceeds the speed set by the energy head of the arriving water, η_c + a²/2g, is counted as a deceleration.

**Path value.** The velocity the water entering the face cell would have flowing through the width of this edge at
the depth it arrived with.

```math
\bar u_p = u_e + f\left(\sigma\,\frac{f\,Q_\mathrm{in}}{W_e\,\breve h_\mathrm{in}} - u_e\right),\qquad
\breve h_\mathrm{in} = \frac{\sum_l Q_l\,s_l\,h_{e,l}}{\sum_l Q_l\,s_l},\qquad
f = \frac{Q_e}{Q_\mathrm{out}}
```

$`l`$ are the links carrying water into the face cell (other than this edge), and $`Q_l`$, $`s_l`$ and $`h_{e,l}`$
are their discharge, speed and edge depth, with $`Q_\mathrm{in} = \sum_l Q_l`$. $`W_e`$ and $`Q_e`$ are the passage
width and discharge of this edge, $`Q_\mathrm{out}`$ is the total outflow of the face cell, and $`\sigma`$ is +1 when
the positive direction of this edge points out of the face cell and −1 when it points in.

- If the depth does not change along the path, $`\bar u_p = u_e`$, and a bend in uniform flow gets no loss. Where the depth decreases (the flow accelerates), it is smaller than $`u_e`$, and the difference is the inertia the acceleration needs. Where the depth increases (the flow decelerates), it is larger than $`u_e`$, and the momentum from upstream remains.
- The velocities of the inflowing links are not used as they are because the passage widths differ from link to link, so the velocities differ even at the same discharge and depth. In a one-cell-wide channel, after the reassignment of blocked openings, the passage width of a diagonal link is 0.707 times that of an axis link, and its velocity 1.41 times ([Passage-width adjustment](passage_width.md)). Differences in width are not counted as acceleration or deceleration.
- An edge that carries only part of the outflow of the face cell ($`f \ll 1`$, such as an edge spilling from the side of the main channel onto the bank) is close to $`u_e`$.
- On cells that are not square, only the $`f`$ in front of the parentheses (the degree of pulling) is a share of the discharges converted to the same width $`W`$ as in $`c_l`$ below (discharge × $`W`$ ÷ passage width) (specific to ENCflow). With the share of the discharges themselves, only the edges in the direction with a wide passage would be pulled strongly in open water, and the flow would turn at the front of a bore. The $`f`$ inside the parentheses is a share of water, so it uses the discharges themselves.
- When the inflow is below $`\varepsilon`$ times the outflow, the $`f`$ in front of the parentheses is multiplied by $`Q_\mathrm{in}/(\varepsilon Q_\mathrm{out})`$, so that the value joins $`u_e`$ continuously. A face cell with no inflow (a cell fed only by a source or rain, the tip of a receding front) has $`\bar u_p = u_e`$. Conversely, a cell whose outflow is below $`\varepsilon`$ times its inflow (one where water only accumulates) is pulled toward $`u_e`$ by that ratio.
- Inflow from sea cells is not counted in $`Q_\mathrm{in}`$, and the degree of pulling is multiplied by the fraction of the inflow that does not come from sea cells.

When the line of an inflow continues beyond the face cell (the neighbour on the far side of inflow link $`l`$ belongs to
the same water body as the face cell), the momentum of that inflow is carried by the usual upwinding to the edge
further along the same line. So that the same momentum is not added a second time to this edge, along which the flow
turns out, the depth of that inflow is bounded from below by the depth of this edge,
$`h_e = Q_e/(W_e\,\lvert u_e\rvert)`$.

```math
h'_{e,l} = \beta_l\,h_{e,l} + (1-\beta_l)\,\max(h_{e,l},\ h_e),\qquad
\beta_l = 1 - \min\left(1,\ \frac{h_o}{\varepsilon\,h_c}\right)
```

$`h_o`$ is the depth of the neighbour on the far side and $`h_c`$ the depth of the face cell (when the far side is a
wall or a dry cell, $`\beta_l = 1`$ and the depth counts as it is). The part of an inflow deeper than this edge (the
inertia an accelerating bend needs) counts in full, and the shallower part does not. With this treatment, even a
junction pond into which shallow, fast flow drops from a step settles to a steady water surface
([test/brink](../../../test/brink/en/README.md)).

**Deceleration above the speed of the arriving water.** The path value is a velocity determined by the continuity
equation, so what it counts is only the acceleration due to the change of depth along the path. It does not count the
acceleration of inflows from several links merging and leaving faster, nor the acceleration of an edge through which
only part of the outflow leaves. Therefore, on the same face, the amount by which the edge velocity exceeds the "speed
of the arriving water" $`a`$ is counted as a deceleration, with a term in energy-head form.

```math
\Delta\!\left(\frac{\partial u_e}{\partial t}\right) = -\,\mathrm{sign}(u_e)\,(1-w)\,\phi\,\frac{\max(u_e^2 - a^2,\ 0)}{2L_e}
```

```math
a^2 = \frac{\sum_l Q_l\,(s_l\,c_l)^2}{\max\bigl(\sum_l Q_l,\ \varepsilon\,(\sum_l Q_l + Q_\mathrm{un})\bigr)},\qquad
c_l = \max\left(f\,\frac{W_l}{W_e},\ \min\left(1,\ \frac{W_l}{W_e}\right)\right)
```

$`L_e`$ is the length of the control volume, $`W_l`$ the passage width of link $`l`$, $`\phi`$ the fraction of the
inflow that does not come from sea cells, and $`Q_\mathrm{un} = \max(Q_\mathrm{out} - \sum_l Q_l - Q_\mathrm{sea},\ 0)`$
the part of the outflow not supplied by inflow (water released from the storage of the face cell or from rain).

- The path-value term and this term both count "the acceleration of the entering water up to the velocity of this edge", so they are not added together. On each face the one with the larger deceleration is taken (this term when the path-value term is in the accelerating direction). For flow accelerating along a single path (one inflowing link, $`f = 1`$), the path-value term is the larger, so the bends and drops of a one-cell-wide channel are governed by the path value. This term matters in face cells where inflows merge and at edges through which only part of the outflow leaves.
- At steady state an edge with $`w = 0`$ satisfies $`u_e^2 = a^2 + 2g(\eta_\mathrm{up} - \eta_\mathrm{dn})`$ minus friction, and does not exceed the energy of the water that entered. It is a term of the momentum equation, not a cap on the velocity, so it acts as it is in unsteady flows such as long waves and bores.
- When the edge is slower than the arriving water ($`u_e^2 \le a^2`$), nothing is done (the momentum of the entering water does not push the edge).
- $`c_l`$ converts the velocity of link $`l`$ to the passage width of this edge. When this edge is wider, the velocity drops by the width ratio; when it is narrower, the speed-up by the width ratio is counted if the whole flow enters it ($`f = 1`$), and the arrival speed is kept if only a branch of the flow enters it.
- On cells that are not square, $`W_l`$ and $`W_e`$ in $`c_l`$ are widths from which the difference between directions has been removed (ENCflow's own rule). A link in open water has the same width $`\bar W = 0.586\,\Delta x\Delta y/\sqrt{\Delta x^2 + \Delta y^2}`$ in every direction (with the default `p_diagratio`). A link of a one-cell-wide channel with land on both sides has the width of the channel itself, $`N_l`$ ($`\Delta y`$ eastward, $`\Delta x`$ northward, $`\Delta x\Delta y/\sqrt{\Delta x^2 + \Delta y^2}`$ diagonally). For a link closed on one side only, the degree of closure $`\beta`$ (0 to 1) gives a straight-line interpolation between the two ($`W = \bar W + \beta\,(N_l - \bar W)`$). Links narrower than an open link, and channels given a width narrower than the cell ([`fn_width`](channel.md#subgrid-channel-width)), keep their passage width. On square cells, all of these equal the passage width.
- When the inflow is below $`\varepsilon`$ times the supply that does not come from sea cells, $`a`$ approaches 0, and the acceleration of water starting from rest is counted (a cell wetted only by rain, the edge at the outlet of a pond with no inflow).
- This term is not counted for water leaving cells given as boundaries (stage-prescribed cells and the source and sink cells of `&list_bound_source`). That water has flowed in from outside and is not starting from rest (counting it would create a drop of one velocity head just inside an inflowing stage boundary, and would make a cell with a prescribed discharge deeper by one velocity head; [test/stageside](../../../test/stageside/en/README.md)).

Neither the path value nor this term acts on edges without an advection term (§4.4.1), such as edges touching sea cells
and edges on the outer rim of an inflow section.

#### 4.4.4 Lateral face: water entering from the side (f_advection_lateral = 2)

The inflow value of a lateral face is the velocity $`u_\parallel`$ of the parallel neighbouring link (the parallel
link; §4.3). The parallel link is water "flowing next to" the water crossing the face, not the entering water itself.
When the parallel link does not represent the entering water, its velocity is used to a lesser degree, and the rest is
counted by the junction deficit.

![Weight of the lateral face and the junction deficit](../../figs/advection_lateral_en.svg)

**Figure: weight of the lateral face and the junction deficit.** (a) Lateral face +t of axis edge e. The velocity u∥ of the parallel link (green) is used as the velocity of the water crossing the face (purple: half of each axis link beside c and n, and the two diagonal links crossing the face). (b) One end of the parallel link is a thin film on the bank, and the entering water comes from a deep cell. The representativeness R′ is small and u∥ is not used. (c) A channel oblique to the grid and a diagonal edge from channel cell c to corner cell n (light blue; deep, but with almost no flow). The parallel link is a diagonal link of the main stream running alongside (green), and the water crossing the face (purple) comes from a corner cell. The discharge similarity R is small, and the fast velocity of the main stream is not brought in. (d) Water entering from another direction (a tributary) carries only cos θ of the momentum along the edge, so the deficit (1 − cos θ) u_e is counted as a deceleration.

On the faces of an axis edge it has the following form.

```math
\bar u_t = u_e + w_t\,(u_\parallel - u_e) + (1 - w_t)\,\Delta_\mathrm{join},\qquad
w_t = w_\mathrm{dry}\,R'\,R
```

For a diagonal edge, the same weight is applied to each of the two parallel links before and after the face (§4.2),
the results are averaged (on cells that are not square, with the weights of §4.2), and the part that cannot be used is
counted with the same junction deficit. The weight is the product of three factors.

- Dryness $`w_\mathrm{dry} = \min(1,\ h/dd)`$: decided by $`h`$, the shallower of the depths of the two end cells of the parallel link. It is 1 at $`dd`$ and above and 0 when dry, continuous in between (the value does not jump at the moment a film drops below $`dd`$). It is 0 outside the domain, for invalid and sea cells, and behind virtual wall faces.
- Representativeness $`R'`$: when the water of the parallel link is thinner than $`\varepsilon`$ times both the source cell of the entering water and this edge itself, it is regarded as not representing the entering water (a film on a bank wetted by rain). It is 1 when the entering water itself is thin (inflow from a film on the bank) and when this edge itself is thin (the tip of a bore or of run-up).
- Discharge similarity $`R`$: when the unit-width discharge of the parallel link exceeds $`\kappa`$ times the unit-width discharge, along the edge, of the source cell of the entering water, it is reduced by that ratio (the fast velocity of the main stream running alongside is not brought into an edge passing through a corner cell or a pool).

```math
R' = \frac{\sum_l Q_l\,\min\bigl(1,\ h_p/(\varepsilon\,\min(h_{o,l},\ h_e))\bigr)}{\sum_l Q_l},\qquad
R = \frac{\sum_l Q_l\,r_l}{\sum_l Q_l},\qquad
r_l = \min\left(1,\ \kappa\,\frac{b_l^{+} + q_0}{\lvert a_p\rvert + q_0}\right)
```

$`l`$ are the links entering across the face (for an axis edge, half of each axis link beside c and n, and the two
diagonal links crossing the face), $`Q_l`$ their discharge, $`h_p`$ the shallower depth of the two end cells of the
parallel link, $`h_{o,l}`$ the depth of the source cell, and $`h_e`$ the shallower depth of the two end cells of this
edge. $`a_p`$ is the unit-width discharge of the parallel link, $`b_l^{+} = \max(0,\ b_l\,\mathrm{sign}(a_p))`$ the
part of $`b_l`$, the component along the edge of the mean discharge of the source cell, that has the same direction as
$`a_p`$, $`q_0 = \varepsilon\,q_t`$ ($`q_t`$ is the discharge per unit length entering across the face), and
$`\kappa = 2`$.

- $`R`$ reduces only the direction in which the parallel link is faster (the direction in which bringing it in would accelerate the flow). The direction in which the parallel link is slower (a brake) is not reduced, because where the discharge changes abruptly along the flow (the front of a bore), the difference between the discharge of the upstream source cell and that of the parallel link would be counted as "not similar" and the error in the bore position would grow ([test/dambreak](../../../test/dambreak/en/README.md)).
- It is not reduced either when the parallel link flows against this edge (when $`s = q_e\,\mathrm{sign}(a_p)/\lvert a_p\rvert`$ is negative, $`R \leftarrow 1 - (1 - R)\max(0,\ 1 + \kappa s)`$, with $`q_e`$ the unit-width discharge of this edge). The velocity of an opposing parallel link is in the decelerating direction, and reducing it too would stop the advection term from damping a circulation that rotates oppositely on the two parities of the grid ([test/sublattice](../../../test/sublattice/en/README.md)).
- Links whose source is a dry cell or a sea cell count as 1 in both $`R'`$ and $`R`$. Links whose source is a cell given as a boundary (stage-prescribed cell, source cell) count as 1 in $`R`$ (the mean discharge of a given cell has no link for the part entering from outside, so it cannot be compared like an interior cell).
- For a diagonal edge on cells that are not square, the two axis links along the short side also count as links entering across the face (with their discharge multiplied by the coefficient of §4.2). In the junction deficit below, the water entering through these axis links stays neutral (it contributes 0 to $`\Delta_\mathrm{join}`$), because counting it as a deceleration keeps the pond at a confluence in rough terrain oscillating (developer.md §246.8).
- The open fraction multiplied onto the lateral fluxes of diagonal edges (§4.2) also takes the same $`R'`$, using the depth of the cell beyond the axis links crossing the face. An axis link flanking a bank film is not counted as passing the same unit-width discharge as a tributary.

**Junction deficit.** The part the parallel link does not represent is counted for each entering link as follows.

```math
\Delta_\mathrm{join} = -\,u_e\,\frac{\sum_l Q_l\,\omega_X\,(1-\omega_o)\,(1-\cos\theta_l)}{\sum_l Q_l}
```

- $`\omega_X`$ is the degree to which the cell the water enters has flow along the line of this edge. At 0 the flow turning in is itself the flow of the edge (a bend), and the face stays neutral.
- $`\omega_o`$ is the degree to which the source cell has flow in the same direction. At 1 it is an exchange between columns of water flowing side by side, and the face stays neutral (this keeps the property that a staircase of the grid conveys flow like a straight channel). On cells that are not square, the discharges of the links entering the source cell are compared after dividing them by the passage width of the open link. With `f_opening_dynamic = 4`, it is reduced for the water that comes round the corner of a wall (multiplied by $`1 - c`$ with the weight $`c`$ of cutting a corner; [Passage-width adjustment](passage_width.md#corner-rule) §5.4).
- $`\theta_l`$ is the angle between the entering link and the edge. An orthogonal link is 90° ($`\cos\theta = 0`$ = no momentum along the edge; the standard treatment of open-channel junctions[^taylor44]), and a diagonal link crossing the face of an axis edge is 45°. Counting the water of a diagonal link as carrying $`\cos 45^\circ`$ times the momentum of the main-channel velocity is a simplification of ENCflow's own (counting it as zero momentum keeps the junction pond oscillating).

The rules of `f_advection_lateral` take effect only when `f_advection_donor` is 3 or 4 (otherwise it behaves like 0,
and a message says so at start-up).

#### 4.4.5 Limits of the default rules

- Computing time and memory increase. In a computation where rain wets every cell, the computing time is 1.3 to 1.6 times that of the earlier combination of §8.2 (`f_advection_donor = 3`, `f_advection_bend = 1`, `f_advection_lateral = 1`, `f_dry_head_cap = 3`) (it changes with the grid, the terrain, the size of the domain and the number of threads; developer.md §113.7, §114.9). Memory increases by a work array of eight reals per cell (the table of the discharges of the links from each cell to its eight neighbours) and by the stored per-face weights of `f_advection_donor = 4` (eight reals per cell).
- Backwater by corner cells remains. In a staircase one-cell-wide channel, when the inner corner cells are submerged, the channel is 1.9 to 4.9 m deeper than a channel with walls only, and the discharge keeps fluctuating with a standard deviation of 1.5 to 2.9 % of the given discharge ([test/stairbank](../../../test/stairbank/en/README.md)). This is the share needed to accelerate the water that leaves a corner cell slowly and returns to the channel up to the velocity of the main stream: a limit of counting the exchange of momentum between a one-cell-wide channel and the wet cells beside it with rules per link of the grid. In the pools of the 100 m grid of Chichibu the water level is 2.1 to 2.5 m higher than in a channel whose side cells are walls, and the flood peak is 1.6 % lower (in a pool where the flow is slow, the flow section grows when the side cells are submerged, so the correct level should be the same as or lower than that of the walled channel; developer.md §113.8. In a river where the flow is fast, submerged banks can shift the hydraulic jump and make the correct level higher; §260.9).
- At a bend of a one-cell-wide river, when the bank ahead of the flow is submerged, the water level comes out too high and can stay high after the discharge has gone down.
  - **Reason**: once the depth of the cell ahead of the flow exceeds $`\varepsilon`$ times the depth of the bend cell (one tenth by default), the path value (§4.4.3) counts the flow as continuing ahead, however high the bank is ($`\beta_l = 0`$). The momentum that pushes the flow out through the bend disappears, and the water level rises. At the same time, the edge that climbs the bank also carries the momentum of the water that turns downstream, so water keeps climbing the bank even after the river surface has dropped below it.
  - **Size**: in a trial at a pool of the 100 m grid of Chichibu (the bank ahead is 10 m above the pool bed), where the discharge was raised and then brought back, the water level at 4,500 m³/s stayed 3.0 m higher than on the way up (2.0 m with `f_advection_diagonal = 1`, §8.1). In a fine-grid solution whose cells follow the line of the river, the level comes back when the discharge does. Once the bank is submerged (5,000 to 8,000 m³/s), the level in the pool is 8 to 11 m higher than that solution (7 to 10 m with 1; this includes the excess level of the one-cell-wide river that continues from upstream; developer.md §260).
  - **How often it happens**: in a trial over the whole basin on the 100 m grid of Chichibu (1,454 channel cells deeper than 0.5 m), where the discharge was roughly doubled and then brought back, the level stayed more than 0.3 m high at one place (7 cells, 1.1 to 1.5 m). With `f_advection_diagonal = 1` it was one cell (0.31 m). The range of discharges in which two levels remain differs from place to place, so at other discharges it happens at other places.
  - **How to recognise it**: if, around a bend or a pool, the water level while the flood recedes is 1 m or more higher than the level at the same discharge while it rises, this may be happening. Water that has overflowed and is still draining looks the same, so check whether the level stays high when the discharge is held constant for several hours.
  - **What to do**: draw a river about as wide as a cell, or wider, with the [recommended method](channel.md#recommended-method-channel-mask-and-channel-width-together) (a channel mask and a channel width made from the share of each cell's area that the river covers), not as a line of single cells. In a trial that redrew this way a reach of about 8 km containing the same pool, with a river width of 100 m, the largest level left after the discharge came back fell from 3.6 m to 0.2 m, and the excess of the flood level (the mean difference from the fine-grid solution) fell from 2.4 m to 0.8 m.
    For a river 0.5 to 0.7 cells wide, the largest level left was 4.0 to 5.3 m when a channel width was given to a single line of cells along the centreline, and 0.0 to 0.9 m when the channel was made from the covered area (the excess of the flood level remains with both). Computing again with `f_advection_diagonal = 1` can also make it smaller.
- There is no coefficient to match bend losses. When a bend lies just before a drop, the supercritical flow has an energy head 0.4 to 1.4 m lower than in a straight channel, and the hydraulic jump further on stands 1 to 5 cells upstream ([test/brink](../../../test/brink/en/README.md)).
- When supercritical flow runs through a bent one-cell-wide channel, whether a hydraulic jump forms at the corner cell of the bend (deep but hardly flowing) changes with the rule of `f_advection_donor`, and the depth of the cells downstream changes a lot. In Step 7 of the [bmi tutorial](../../../tutorials/bmi/en/README.md) (the 200 m grid of Chichibu with half the roughness), the depth peak at the probe cell is 5.8 m with the defaults (supercritical; Froude number 1.26) and 7.3 m with `f_advection_donor = 3` (subcritical; 0.83), while the peaks of the cross-section discharge differ by 3 % (developer.md §114). Read the depth near a jump as a quantity sensitive to the rules and the grid.
- The backwater of a right-angle junction is smaller than the momentum theory and depends on the grid orientation (0.47 to 0.57 times the theory for junctions along the grid axes, 0.81 to 0.84 times for junctions rotated 45°; [test/tjunction](../../../test/tjunction/en/README.md)). The eight-neighbour grid represents a right-angle junction as a pair of "orthogonal link + diagonal links", and counts the water of the diagonal links as carrying $`\cos 45^\circ`$ times the momentum. Junctions of a narrow tributary into a main channel several cells wide, junctions at angles other than a right angle, and the separation zone downstream of a junction have not been tested. With `f_opening_dynamic = 4` the backwater of junctions along the grid axes becomes 0.97 to 1.00 times the theory (junctions rotated 45° do not change; [Passage width](passage_width.md#corner-rule) §5.4). A trial comparing 3 and 4 at junctions several cells wide is in supplement 3 of the example [confluence_backwater](../../../examples/confluence_backwater/en/README.md).
- The discharge through a narrow opening in a wall (a gate, a breach, a gap between buildings) comes out too large, because water that comes along the wall and goes round the corner of the opening is counted as water flowing side by side with the flow toward the opening ($`\omega_o = 1`$). In reality it has no momentum in the direction of the opening, and the flow inside the opening contracts too little by the inertia that is not counted. There is one more cause, and the discharge coefficient becomes 1.1 times (opening 10 cells wide) to 1.8 times (1 cell) that of a fine-grid solution ([passage-width adjustment](passage_width.md#limits) §7). `f_opening_dynamic = 4` is a rule that corrects both causes together (§5.4 of the same page).
- The depth of a one-cell-wide staircase channel oblique to the grid is 0.94 to 1.27 times the Manning uniform-flow depth even with dry banks (depending on the grid orientation and spacing; this is the difference in the conveyance of the raster staircase itself; [test/wetbank](../../../test/wetbank/en/README.md)).
- In a river or channel with sloping banks that is only a few cells wide, extra resistance acts even on a straight, uniform flow, and the water level comes out too high.
  - **Size**: for uniform flow in a river whose surface is 4 to 5 cells wide, the discharge is 0.75 to 0.92 times the column-by-column Manning formula for a trapezoid with 1:2 banks, and 0.67 to 0.82 times for a V shape. The depth needed to carry the same discharge is 5 to 17 % larger ([test/rivsect](../../../test/rivsect/en/README.md)). The effect is larger in a river with a gentle slope that is deep for its width: in a trial with a river 92 m wide, 7 to 9 m deep and with a slope of 1.2×10⁻⁴ on a 20 m grid, the discharge was 0.56 to 0.87 times and the extra depth 8 to 38 %. In both, the effect is largest when the river runs at about 27° to the grid. It does not occur in a channel with a flat bed along the grid axis or at 45°.
  - **Cause 1: the edge depth on the way in and out**: even with a level surface, the edge depth of the diagonal links between the bank and the middle is the depth of the shallow side from the bank to the middle (`f_hcap_upwind`), and the harmonic mean of the two sides from the middle to the bank (`f_dry_head_cap`). Both are smaller than the mean of the two sides, so less water passes. The difference between the two directions becomes a circulation that does not exist in reality.
  - **Cause 2: momentum lost at the bank**: water that reaches the bank through a diagonal link turns and leaves through another link. The streamwise face of the leaving link has the dry bank or a wall upstream, so it receives almost none of the momentum of the arriving water. Switching off the rules of §4.4 does not remove this.
  - **Example of a real river**: in a trial with a river 92 m wide and about 9 m deep on a 20 m grid (a constant 200 m³/s and 600 m³/s), the water level was 0.6 to 1.3 m higher than a one-dimensional backwater computation (the span includes the way in which that computation obtains the conveyance; the example [ea_2d_benchmark/test7](../../../examples/ea_2d_benchmark/test7/en/README.md#advection-term-in-the-river); developer.md §217).
  - **How to reduce it**: there is a setting for each cause, and they can be combined. Neither is the default, and part of the error remains.
    - **Use the same edge depth in both directions** (`f_hcap_upwind = 3` together with `f_dry_head_cap = 5`; [The cap on the edge depth toward higher ground](dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope) §4.2): this reduces the part of cause 1. For uniform flow in a straight river, the discharge becomes 0.82 to 0.99 times for the trapezoid and 0.79 to 0.93 times for the V shape. In the trial with the real river, the difference from the one-dimensional computation went from 0.6–1.3 m to 0–0.7 m.
    - **Leave out the advection term in the channel cells** (`f_channel_advection = 0`, which needs a bank crest `fn_bank`; [Channels](channel.md#limits-on-coarse-grids)): this removes the part of cause 2. In the same trial, the level was then only 0.1 to 0.35 m higher at 200 m³/s, and at 600 m³/s it lay within the range (0.3 to 0.7 m) over which the one-dimensional computation changes with the way the conveyance is obtained. The slope of the water surface across a bend and the losses at confluences and sudden expansions are then not computed either.
    - **Fit the roughness again**: when you use neither setting, and for the error that remains with them, fit the roughness to the discharge or the water level. The extra resistance changes with the setting and the grid spacing, so fit it again when you change either (the example [canal_tracer](../../../examples/canal_tracer/en/README.md); developer.md §204 and §221).
- A bore that travels obliquely to the grid axes lags. Where the bore crosses the control volume of a diagonal edge, the discharge counted on the lateral faces (§4.2) agrees neither with the water balance of the control volume nor with the discharge counted by the neighbouring control volume (developer.md §251). With `f_advection_diagonal = 1` (§8.1), both the lag and the spurious flow described next become much smaller.
  - **The lag is set by the strength of the bore, and refining the grid does not reduce it.** For a straight bore moving into still water on a level bed, the speed in the slowest direction (about 34° from a grid axis) is lower than the solution: by 0.6 % when the depth behind the bore is 1.5 times the depth ahead, by 1.6 % at 2.5 times, by 3.2 % at 4 times and by 4.2 % at 6 times (test calculations). Along the grid axes the difference from the solution is within 0.4 % at every strength. These are test calculations without the four-stage recomputation of the time integration; in a run with the defaults the recomputation makes the bore faster in every direction (by 1–4 % for a bore moving into still water along a grid axis; [ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there)).
  - **A flow along the front that does not exist in reality appears behind the bore.** Relative to the velocity towards the front, it reaches 2.5 % when the depth behind the bore is 1.5 times the depth ahead, 10 % at 2.5 times and 21 % at 4 times. The same error appears where a flow crosses a hydraulic jump obliquely (relative to the velocity behind the jump, up to 2.5 % at an upstream Froude number of 2 and 14 % at 3). Both are test calculations. For a bore moving into still water, it does not appear along the grid axes or at 45° (verified in [test/obliquebore](../../../test/obliquebore/en/README.md)).
  - **In a circular dam break** (initial depths of 10 m and 1 m, square cells of 2 m), the distance travelled by the bore differs from the solution by +0.9 % along the grid axes and by −4.6 % at 45° ([test/rectcell](../../../test/rectcell/en/README.md)).
  - **What to allow for**: expect the arrival time of a bore or of a flood front to vary by a few per cent with its direction. Behind a strong bore, also expect the direction of the flow to be off by up to 6° (depth behind 2.5 times the depth ahead) to 12° (4 times).
- On cells that are not square ($`\Delta x \ne \Delta y`$), what has been verified is bores, uniform flow oblique to the grid and a one-cell-wide channel with bends (up to an aspect ratio of 4), and a straight river whose bed slopes smoothly across the channel (up to 8). In all of them, the errors are about the same as on square cells ([test/rectcell](../../../test/rectcell/en/README.md)). The rules of §4.4.2 to §4.4.4 that act at confluences and steps have not been compared with theory on elongated cells.
  - **A river with oblique banks carries less water on more elongated cells**: in trial runs of a straight channel 40 m wide and 2 m deep laid obliquely on the grid, the discharge at 30° is 0.89 times the Manning formula on square cells of 4 m. On elongated cells of the same area it is 0.79 times (aspect ratio 2) and 0.75 times (aspect ratio 4) at 30° from the long side, and 0.72 times (aspect ratio 2) and 0.58 times (aspect ratio 4) at 60°. The staircase shape of the banks matters more on such cells.
  - **Give the width of one-cell-wide channels** ([`fn_width`](channel.md#subgrid-channel-width)): without it, a one-cell-wide channel is $`\Delta y`$ wide where it runs east-west and $`\Delta x`$ wide where it runs north-south. On elongated cells, the width of the channel therefore changes abruptly by the aspect ratio wherever the flow turns. In a trial that stretched the steep stepped channel of [test/cascade](../../../test/cascade/en/README.md) (50 m cells) east-west by a factor of 4, the channel narrowed from 200 m to 50 m where it turned from north-south to east-west, and the head of the flow there exceeded the water level of the inflow cell by 35 m (5 m on square cells). With a channel width of 45 m given, it no longer exceeded it.
  - **What to do**: lay the long side along the river, and keep the aspect ratio within 4. Use square cells when the river runs obliquely to the grid, or when the domain includes complicated shapes (urban areas, confluences, sharp bends).
- When stage-prescribed cells or sources are used in place of a still pond (a spring, an outlet), the acceleration from rest of the water flowing out of them is not counted (§4.4.3). To count the acceleration of water flowing out of a pond, include the pond in the domain as computed water. Cells into which structures (culverts, pumps, dams) release water are treated like cells without inflow, and the acceleration from rest is counted (the receiving cell becomes deeper by the velocity head of the outflow).
- $`\kappa = 2`$ and the forms of $`\omega_l`$, $`c_l`$ and $`r_l`$ are not derived from theory (changing $`\kappa`$ within 1 to 2 hardly changes the results). `p_adv_donor_eps` has not been checked outside 0.05 to 0.2 (table in §5).
- On side Neumann boundary faces, `f_advection_donor = 4` and `f_advection_lateral = 2` do not act (both are treated like 0; the rules of `f_advection_bend` do act). Therefore, even in flow uniform along the shore, where the flow changes abruptly (as at the shoreline), tiny alongshore differences spread from the side Neumann edges (in the configuration of [test/wfswash](../../../test/wfswash/en/README.md) with a foreshore gentler than equilibrium, the difference between rows is 1.8e-9 m against a bed change of 0.24 m).
- Using the term in energy-head form (§4.4.3) where the flow contracts strongly is, as we understand it, an idea of the original paper on the momentum-conservative form[^sd03], but it has not been checked against the text (unverified).
- Results near an inlet depend on the treatment of the inflow-section cells (`f_inflow_edge`). It is safer to place the reach to be studied away from the inflow section (§8.1). When the inflow gathers in the middle column of the section, with the default rules it does not spread sideways within the inflow row; it spreads in the next row and loses velocity head there (in a channel 3 columns wide, the energy head of the next rows is 1.2 to 1.9 m lower than that of the inflow row; with `f_advection_donor = 3` or `f_advection_lateral = 1` it spreads within the inflow row, and the drop is 0.4 to 0.9 m; [test/inflowadv](../../../test/inflowadv/en/README.md)).
- The rules of §4.4 do not act on scheme 1.

### 4.5 Time integration, stencil and parallelism

- All inputs are time-level-$`n`$ values (edge velocity $`uv`$, cell fluxes $`m, n`$, depth $`h`$). The term is precomputed for every edge into an array at the start of the step, and the momentum equation only reads it.
- The stencil spans ±2 edges along line $`k`$ and ±1 edge across. With MPI band decomposition the exchange at the start of the step covers $`uv`$ with an edge width of 2 and $`m, n`$ with a cell width of 2 (scheme 1 does not exchange them: no extra communication or memory). Results are bitwise identical for any number of ranks ([Parallel execution](parallel.md)).
- Diagonal edges use the same formula as axis edges. In the one-dimensional uniform-flow limit both update formulas have the same form, preserving the relation $`u_d = u_a\,n^x_k`$ between the diagonal velocity and the projection of the axis velocity.
- The cost relative to scheme 1 is +12–20% for scheme 2 and +19–27% for scheme 3 (five edges on the line plus two lateral edges read per edge, and the exchange at the start of the step; measured without the rules of §4.4; wall-clock of [test/dambreak](../../../test/dambreak/en/README.md), [test/wave](../../../test/wave/en/README.md) and [test/chichibu](../../../test/chichibu/en/README.md)). The share of the rules of §4.4 is in §4.4.5.

## 5. Properties and choice

A comparison of the properties of the three schemes (the records of the numerical experiments are in developer.md §68).

| | Scheme 1 | Scheme 2 | Scheme 3 (default) |
|---|---|---|---|
| Formulation | cell-centre $`(\mathbf{u}\cdot\nabla)\mathbf{u}`$ (non-conservative), two-cell mean | momentum-conservative, first-order upwind face values | momentum-conservative + MUSCL (van Leer) |
| Upwinding | `p_adv_upwind_index` (weak; the two-cell mean is the main cause of smearing) | full first-order upwind | central where smooth, upwind at extrema and discontinuities |
| Bore (Stoker) position error / overshoot behind it | −15.5% / 3.2 m | +0.5% / 0.8 m | +1.2% / 0.003 m |
| Smooth flood wave (1-cell channel, peak at 3.8 km) | 176.5 | 176.5 | 176.5 (all three identical) |
| Spatially varied flow with lateral inflow (depth ratio to the physical solution) | 1.7–2.0 (no momentum sink; supercritical flow turns subcritical) | about the same as 3 | 0.998–1.000 |
| Grid dependence on real terrain (chichibu; conditioned bed, channel roughness 0.04) 200 → 100 → 50 m (peak discharge near the catchment outlet; [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md#treatment-of-the-advection-term)) | depends on the upwind index (0.1: −7%, then the discharge goes up and down violently at 50 m; 0.5: −16% and +3%, one to three tenths below 3; 1.0: −18% and +9%, three to five tenths below 3) | not compared under the default rules | −9% and +12% (near the catchment outlet only the 100 m grid is about 10% lower = a large tributary delivers its flood differently on each grid; developer.md §113.8. The upstream transects almost converge at 100 m and below; the transect in the gorge grows by 19% from 200 to 100 m) |
| Stability | blows up on the 50 m DEM (upwind index 0.1) and in 1–2 cell incised channels | upwinding provides the stability | same |
| Cost (measured without the rules of §4.4) | 1.00 | 1.19 | 1.27 |
| Role | legacy; reproducing existing calibrations (§8.2) | a value to choose instead of 3 (§8.1) | **default**; best for bores, jumps, lateral inflow and stability (the peak discharge on real terrain changes with the grid; row above) |

Sources of the numbers: the bore from [test/dambreak](../../../test/dambreak/en/README.md), the smooth flood
wave, lateral inflow and stepped bed from [test/bendloss](../../../test/bendloss/en/README.md), grid
dependence on real terrain from [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md#treatment-of-the-advection-term),
stability and cost on real terrain from [test/chichibu](../../../test/chichibu/en/README.md),
the agreement on hillslopes from [test/hillslope](../../../test/hillslope/en/README.md) (each README
has the figures, tables and the list of derived cases). The default rules of §4.4 add further computing time (§4.4.5).

**Guidance.**

- Bores, hydraulic jumps, tsunami run-up and other flows with discontinuities: the default (3). When the maximum depth or level or the arrival time of a bore travelling over water matters, add the viscosity that acts only at the front of bores, `f_bore_visc = 1`, together with `f_adaptive_runge = 0` ([ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there)). When the arrival time or the flow direction of a strong bore oblique to the grid axes (depth behind the bore at least twice the depth ahead) matters, add `f_advection_diagonal = 1` (§8.1).
- Rainfall runoff on a real DEM with a channel mask: keep the defaults (3 and the rules of §4.4, `f_opening_dynamic = 3`, `f_dry_head_cap = 4`). Roughness calibrated with scheme 1 needs recalibration.
- Inundation, incised terrain and dam breaks onto a dry bed without a channel mask: keep the defaults.
- A river or canal with sloping banks represented by a few cells across, when the stage matters: keep the defaults of the advection term and use `f_hcap_upwind = 3` together with `f_dry_head_cap = 5` (§4.4.5).
- Smooth hillslope flow, kinematic waves, coarse grids (≥ 500 m): 1 and 3 agree within a few percent. Use 3 for consistency.
- Reproducing cases computed or calibrated with earlier versions: the settings in the table of §9 (the meaning of the values is in §8.2).

**Neighbouring switches that interact with the advection term.** All are
listed in the [shallow water chapter](swflow.md).

- `f_opening_dynamic`: in one-cell-wide channels and along walls the blocked diagonal passage widths make the axis edge velocity about 2.4 times the cell velocity, which amplifies the acceleration and deceleration by the advection term (scheme 3 in particular). Reassigning the blocked shares to the open edges removes this. The default 3 measures blockage above the local plane, so the upslope ground of a uniform slope is not counted as blocking. 4 adds to 3 a rule that closes the diagonal edges cutting the corner of a wall and does not count the momentum of the water going round the corner (for computations with narrow openings in a wall). The idea is in [Passage-width adjustment](passage_width.md).
- `f_dry_head_cap`: the pressure term stops water from climbing onto ground above the water surface, but where the advection term wins, water can leak onto the landside at bore fronts and in incised channels. Capping the edge depth toward high ground by the energy head prevents it. The default 4 caps climbing edges (edges where the bed of the receiver is above the bed of the sender), whether the receiver is dry or wet, counting also the velocity head of the flow entering the sending cell (the time and amount at which channel water starts to spill onto a bank do not depend on the time step), and limits the speed of that entering flow by the mean velocity of the sending cell. The formula of the rule, the other values and the limits are in [The cap on the edge depth toward higher ground](dry_head_cap.md).
- `f_hcap_upwind = 2`: with schemes 2 and 3 the edge depth of the continuity equation, $`h_e = (h_c + h_n)/2`$, is small at the front of a bore, water piles up in the one to three cells behind it, and a numerical spike stands there. With the upwind depth as the edge depth, the spike of a strong bore almost disappears (from 0.85 m to 0.03 m for the bore of [test/dambreak](../../../test/dambreak/en/README.md)), and that of a weak bore falls from 36 % to 10 % of the jump when the bore moves into still water and from 53 % to 7 % when it moves in the direction of a flow of 2 m/s (trials with a jump of 1.3 m). The frontal outflow onto dry beds, however, increases. For a bore that moves up against a flow, the spike only falls from 41 % to 29 % (the same bore in a flow of 1.6 m/s), because there is a second cause: the advection terms have no numerical viscosity where the direction of the flow changes at the front. For bores such as a tsunami running up a river, use the viscosity that acts only at the front, `f_bore_visc = 1` ([ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there)).

### Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| f_advection_scheme | 3 | scheme of the advection term (1: cell-centre gradient, 2: conservative + first-order upwind, 3: conservative + MUSCL) | **verification case** bore position error +1.2% in [test/dambreak](../../../test/dambreak/en/README.md), depth ratio 0.998–1.000 with lateral inflow in [test/bendloss](../../../test/bendloss/en/README.md), grid dependence on real terrain in [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md#treatment-of-the-advection-term) (table above) |
| p_adv_upwind_index | 0.5 | upwinding index of scheme 1 (0: central, 1: first-order upwind) | **empirical** halfway between central and first-order upwind. The bore lag grows with $`p`$ (§3) |
| f_advection_donor | 4 | weight of the donor of a flow-direction face (§4.4.2). 0 and 3 reproduce earlier results (§8.2). 1 and 2 were removed (specifying them stops the run) | **method** the slow velocity of a deep neighbour cell with almost no flow is not applied to the whole discharge of the face (in [test/stairbank](../../../test/stairbank/en/README.md), the two depths at the same discharge and the ups and downs of the discharge in an oblique channel with shelves or corner cells disappear). ENCflow's own |
| p_adv_donor_eps | 0.1 | threshold $`\varepsilon`$ of the rules of §4.4.2–§4.4.4 (whether a ratio of discharges or of depths is negligible) | **empirical** the peak at transect 4 of the 200 m grid of Chichibu changes by −0.3 % at 0.05 and by +0.5 % at 0.2 (§7 of [the explanation](advection_donor.md)). Values outside 0.05–0.2 have not been checked |
| f_advection_bend | 2 | value of a flow-direction face for the part the donor does not represent (§4.4.3). 0 and 1 reproduce earlier results (§8.2) | **method** the edge just after a bend receives the momentum of the flow from upstream ([test/brink](../../../test/brink/en/README.md): in a channel whose link just before the drop is diagonal, the energy head on the apron does not exceed that of the pond; in a channel whose link at the foot of the drop is diagonal, the hydraulic jump stands at the same position as in the straight channel), and the edges of a face cell where inflows merge do not accelerate beyond the energy of the water that entered ([test/stairbank](../../../test/stairbank/en/README.md)). No loss at a bend in uniform flow. ENCflow's own |
| f_advection_lateral | 2 | treatment of the water entering through the lateral faces (§4.4.4). 0 and 1 reproduce earlier results (§8.2). 1 and 2 take effect only when `f_advection_donor` is 3 or 4 | **method** counts the junction loss regardless of the wetness of the banks ([test/tjunction](../../../test/tjunction/en/README.md)), removes the artificial brake by a film on banks wetted by rain ([test/wetbank](../../../test/wetbank/en/README.md)), and does not bring the fast velocity of the main stream alongside into an edge passing through a corner cell or a pool ([test/stairbank](../../../test/stairbank/en/README.md)). ENCflow's own |
| f_advection_diagonal | 0 | how the water passing the lateral faces of diagonal edges is counted (§8.1). 0: the mean of the diagonal links that cross the face; 1: split over the control volumes of the parallel edges. 1 can be used only with `f_advection_scheme` 2 or 3 and `f_govequation = 0` | **method** 1 greatly reduces the lag of strong bores oblique to the grid and the spurious flow along their front ([test/obliquebore](../../../test/obliquebore/en/README.md)). The default is 0 because 1 changes the results of almost every computation and makes some of them worse (§8.1). ENCflow's own |
| f_inflow_edge | 0 | treatment of the edges touching the outer cells of an inflow section (0: the advection terms of all touching edges are zero; 1 and 2 in §8.1) | **method** the discharge of the outer cells is not consistent as a face flux of the control volume (§4.4.1; [test/inflowadv](../../../test/inflowadv/en/README.md)) |
| limiter $`\psi`$ (fixed) | van Leer | flux limiter of scheme 3 | **literature value** van Leer[^vanleer79]; inside Sweby's TVD region (§4.3)[^sweby84] |
| f_scalar_flux | -1 (auto) | share of the discharge that carries the scalars (0: the water discharge as it is, 1: rearranged into the links along the flow, -1: 1 on grids with diagonal links and 0 on four-neighbour grids) | **method** the distribution is that of the N scheme of numerical analysis, the procedure ENCflow's own ([§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)). The lateral numerical diffusion agrees with the theory in [test/scalarflux](../../../test/scalarflux/en/README.md) |
| f_scalar_scheme | 3 | face value of the scalar transport (suspended sediment, water quality, saline layer, driftwood, building debris) (1: first-order upwind, 3: link-wise MUSCL) | **verification case** measured numerical diffusion in [test/tracer](../../../test/tracer/en/README.md) (longitudinal D 1/5–1/14, lateral Dy 1/14; §7). First order is not the default because its numerical diffusion is proportional to the grid spacing |

## 6. Verification cases

The main checks. Unless noted otherwise they use the default settings (numbers and figures in the README of each case).

- [test/dambreak](../../../test/dambreak/en/README.md) — Stoker's wet-bed dam break (flat, frictionless; $`h_l = 10`$ m, $`h_r = 1`$ m). The bore position, the depth and velocity of the intermediate state and the L1 error are compared with the analytical solution (`Check_stoker.py`). Source of the bore row in §5.
- [test/rectcell](../../../test/rectcell/en/README.md) — on cells that are not square (aspect ratios 2 to 8): a plane and a circular dam break, the uniform flow of a river whose bed slopes across the channel, a uniform flow oblique to the grid and a one-cell-wide channel with bends. Checks that the errors of the distance travelled by the bore, of the depth and velocity behind it and of the discharge of the river stay about the same as on square cells, and that a uniform flow meets no extra resistance (§4.2, §4.4.2 to §4.4.4; `Check_rectcell.py`).
- [test/obliquebore](../../../test/obliquebore/en/README.md) — bores travelling at 0 to 45° to a grid axis, and a stationary hydraulic jump that the flow crosses obliquely. Compares the speed of the bore and the spurious flow along its front with Stoker's solution (with a uniform flow added). It verifies `f_advection_diagonal = 1` (§8.1) and shows the errors of the default beside it (`Check_obliquebore.py`).
- [test/bendloss](../../../test/bendloss/en/README.md) — one-cell-wide channels: straight vs. bent (bend loss), stepped beds (dissipation at steps), lateral inflow (physical solution of spatially varied flow).
- [test/brink](../../../test/brink/en/README.md) — free overfall at a pond outlet in a one-cell-wide channel. Compares the pond profile and the supercritical flow on the apron with the 1-D theory (critical flow, gradually varied flow) and the position of the hydraulic jump with the momentum relation, and checks that with the edge just after a bend (§4.4.3) the energy head on the apron does not exceed that of the pond, and that the water surface of a junction pond settles to a steady state (`Check_brink.py`).
- [test/stairbank](../../../test/stairbank/en/README.md) — a one-cell-wide channel oblique to the grid with shelves or corner cells beside it. Checks that the depths agree when the discharge is raised and lowered, that the largest velocity in the domain does not exceed that of a channel with walls only, and the size of the backwater by corner cells (§4.4.2–§4.4.5).
- [test/tjunction](../../../test/tjunction/en/README.md) — T-junction of one-cell-wide channels (a junction along the grid axes and one rotated 45°). The depth in the main channel just upstream of the junction is compared with the one-dimensional momentum theory and the no-loss theory (§4.4.4; `Check_tjunction.py`).
- [test/wetbank](../../../test/wetbank/en/README.md) — a one-cell-wide channel oblique to the grid next to banks thinly wetted by rain. Looks at the extra depth caused by the film on the banks (§4.4.4).
- [test/cascade](../../../test/cascade/en/README.md) — a one-cell-wide channel of steep steps. Checks, in combination with `f_dry_head_cap`, that the head of the flow does not exceed the water level at the upstream end.
- [test/wallpond](../../../test/wallpond/en/README.md) — straight channels with a still pond behind the virtual wall faces of the levees. Checks that the channel level agrees with the runs whose landside behind the walls is dry, whose landside is not computed, and with a resolved levee (§4.4.1; `Check_wallpond.py`).
- [test/stageside](../../../test/stageside/en/README.md) — water flowing into a channel of still water from rows of stage-prescribed cells, sources or sea cells next to side Neumann edges, and water flowing from the channel into sea cells. Checks that the steady state is uniform along the shore (§4.4.3), and, with a collapsing mound of water, that the result does not depend on the orientation of the grid. A beach with a rising and falling sea level also shows the difference made by the two rules that do not act on the boundary faces (§4.4.4).
- [test/sublattice](../../../test/sublattice/en/README.md) — checks that a diagonal circulation rotating oppositely on the even and odd sub-lattices is damped by the advection term (§4.2, §4.4.4).
- [test/inflowadv](../../../test/inflowadv/en/README.md) — treatment of the outer cells of an inflow section (`f_inflow_edge`; §4.4.1, §8.1).
- [test/nest_identity](../../../test/nest_identity/en/README.md), [test/nhcurrent](../../../test/nhcurrent/en/README.md) — non-hydrostatic computations (`f_nonhydrostatic = 1`). That the weights of a symmetric flow are not decided by round-off (the pulling of §4.4.2) is checked by the agreement of the nested parent and child (a circular hump of water), and the treatment of cells given as boundaries (§4.4.3, §4.4.4) by waves on uniform flow in a channel with stage-prescribed cells at both ends.
- [test/hillslope](../../../test/hillslope/en/README.md) — smooth hillslope and V-shaped catchment. Confirms that schemes 1 and 3 agree.
- [test/chichibu](../../../test/chichibu/en/README.md) — real terrain (100 m). The place for grid convergence and comparison with observations.
- [test/wave](../../../test/wave/en/README.md) — spreading of a hump of water at rest (frictionless closed basin). The reference case of the regression tests; shows the sensitivity of the maximum depth and velocity to the scheme (0.1–0.5%) and the preservation of the four-fold symmetry.

**Related examples and tutorials**

- [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md#treatment-of-the-advection-term) — how the flood wave in a real catchment changes with the treatment of the advection term (dropped, scheme 1, default) and with the grid resolution.
- [tutorials/wave](../../../tutorials/wave/en/README.md) / [tutorials/chichibu](../../../tutorials/chichibu/en/README.md) — step-by-step walkthroughs; how to read the sensitivity to the time step and the adaptive Runge–Kutta, and how a real-terrain case is assembled.
- [examples/List_samples/list_enc.txt](../../../examples/List_samples/en/list_enc.txt) — annotated list of every `&list_enc` parameter with its default.

## 7. Advection scheme of the scalar transport (f_scalar_scheme)

The column quantities of suspended sediment, water quality, the salt
layer, driftwood and debris are carried by a conservative transport
kernel (`advect_scalar`) separate from the momentum advection. It is in
flux form, the edge mass flux $`m_e`$ of the same step's continuity
equation times a face volumetric concentration $`c_{face}`$, so mass is
conserved to machine precision and a uniform concentration stays uniform.
The scheme is how the face value is taken.

- f_scalar_scheme = 3 (default): link-wise MUSCL. Along each link the face value is reconstructed from the upwind $`c_{up}`$, downwind $`c_{dn}`$ and further-upwind $`c_{uu}`$ cells: $`c_{face} = c_{up} + \tfrac{1}{2}\psi(r)\,(c_{dn} - c_{up})`$, $`r = (c_{up} - c_{uu})/(c_{dn} - c_{up})`$, ψ = van Leer (the same formula as §4.3). Diagonal links are reconstructed along the diagonal, so for a laterally linear field the face value is the link midpoint value and the 0.414/0.293/0.293 weighted sum at the receiver equals the central value: the leading term of the lateral numerical diffusion disappears too. It falls back to first order when the downwind cell is outside, a sea cell or dry, when the further-upwind cell is invalid or dry, and for inflow from a boundary face (concentration table): walls, dry beds and prescribed boundaries supply no concentration gradient (the reasoning of §4.4).
- f_scalar_scheme = 1: first-order upwind, $`c_{face} = c_{up}`$ (the volumetric concentration of the upwind cell). Longitudinally the numerical diffusion is $`D \approx u\,\Delta x\,(1 - Cr)/2`$ (with the shallow-water dt, Cr = uΔt/Δx is 0.1–0.2, so effectively $`u\Delta x/2`$); laterally, even without lateral flow, the diagonal shares (0.293 each) of the eight-direction links average the two diagonal donors, a three-point smoothing that gives a numerical diffusion $`D_y \approx 0.29\,u\,\Delta y`$.

Measured in [test/tracer](../../../test/tracer/en/README.md) (velocity 1 m/s; longitudinal values at 60 min):

| Quantity | First-order upwind | MUSCL | Ratio |
|---|---:|---:|---:|
| Longitudinal D (Δx 10 m, dt 1 s, Cr 0.10) | 4.7 m²/s | 0.76 m²/s | 0.16 |
| Longitudinal D (Δx 10 m, dt 2 s, Cr 0.20) | 4.2 | 0.31 | 0.07 |
| Longitudinal D (Δx 20 m, dt 2 s, Cr 0.10) | 9.4 | 1.7 | 0.18 |
| Lateral Dy (point-source plume, Δy 10 m) | 2.7 | 0.19 | 0.07 |
| Plume σy 3 km downstream | 128 m | 38 m | |

The remaining longitudinal diffusion is the limiter degrading to first
order at the two ends of the front (extrema). No negative concentrations
or overshoots above 100 % appear (checked in the same case). The kernel
costs 2–3 times more per scalar, a few percent of the step. The default
is 3 because the numerical diffusion of first-order upwind is proportional
to the grid spacing (the lateral part is a product of the diagonal
distribution), and a default whose answer changes with the grid is no
basis for calibration. Processes that feed the concentration back into the
flow (the load criteria of driftwood and building debris, the
concentration-dependent rheology of debris flows, water-quality peaks)
give higher peaks than with first-order upwind. When using calibrated values
fitted with the smeared first-order concentration field, see §8.2.

The runs of the table above carry the scalars with the discharge of the water
computation as it is (`f_scalar_flux = 0`), in order to show the effect of the face
value alone. The default computation rearranges the discharge that carries the
scalars into the links along the flow without changing the water budget
(`f_scalar_flux = 1`). Where the concentration has a step across the flow (the
edges of a trench or a plume), lateral numerical diffusion remains even with
MUSCL; with the rearrangement it is zero in flows along an axis and at 45°. If a
computation needs the natural mixing across the flow, give it with the
dispersion coefficients
([§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)).

Neither setting acts on the transport with the groundwater (it stays first-order
upwind; design and verification in developer.md §78, §255 and §262).

## 8. Values other than the defaults

The values other than the defaults include ones chosen for a purpose and ones for reproducing results of earlier
versions.

### 8.1 Values chosen for a purpose

**Outer cells of an inflow section (`f_inflow_edge`).** The default 0 sets to zero the advection terms of all edges
touching cells with a normal face of an inflow section (§4.4.1). The velocity of an edge without an advection term
tends toward the balance of the water-surface slope and friction, so flow falling from the end of the section into a
lower cell beside it can exceed the velocity that energy conservation allows (in `param_feed` of
[examples/meander](../../../examples/meander/en/README.md), whose inflow cells have a fixed bed under capacity sediment
feeding, the run stops under the default through positive feedback between the scour of the outer cells beside the
section and the jet).

| Value | Edges whose advection term is zero | Added treatment |
|---|---|---|
| 0 (default) | all edges touching inflow cells | — |
| 1 | only the edges from inflow cells toward the inside of the section (normal edges from the inflow face inward, and diagonal edges within the width of the section). Edges along the inflow face (both ends inflow cells) and edges leaving outward from the two ends of the section keep their advection terms | — |
| 2 | the same as 1 | the velocity of the inward edges is capped at the speed allowed by the energy head of the upstream cell, $`\sqrt{2g\max(E_\mathrm{up} - \eta_\mathrm{dn},\ 0)}`$, and the discharge is reduced in the same ratio (Bernoulli limit without losses) |

$`E_\mathrm{up} = \eta + V^2/2g`$ is the energy head of the upstream cell ($`V`$ is its speed and $`\eta`$ its water
level; $`z + h + h_s`$ for debris flows).

- Use 2 for morphodynamic computations where the bed right beside or below the inlet moves, and for narrow inlets (channels a few columns wide between walls) ([test/inflowadv](../../../test/inflowadv/en/README.md)).
- On inward edges without an advection term, a supercritical jet can form just below the inflow in a mildly sloping channel and create energy head (with both 0 and 1). 2 suppresses it. On a steep inflow cell where uniform flow at the discharge of the inflow face is supercritical (the Manning uniform-flow depth is below the critical depth), the supply velocity (the discharge of the inflow face per cell width and depth) is also counted as the upstream speed, so supercritical inflow is not easily throttled. Inflow cells without supply discharge (nodata, or cells closed against a wall corner) are capped by the cell speed only, so the vicinity of a steep inlet can come out about one tenth deeper.
- The limit of 2 acts almost all the time near the inlet. In subcritical uniform inflow, the discharge can keep fluctuating slightly at the threshold of the limit (0.02 % in the configuration of [test/fluxline](../../../test/fluxline/en/README.md)), and during floods the level of the inflow cells can rise, leaving a step to the neighbouring cell downstream (0.2 to 0.3 m in a trial that puts 200 m³/s into a channel 120 m wide with a bed slope of 1/3000, ponded by an estuary barrage).
- With 1 and 2, the inflow has no momentum at the first edge into the section, so it tends to spread sideways. Results near the inlet depend on the chosen rule, so it is safer to place the reach to be studied away from the inflow section.

**Momentum-conservative form with first-order upwinding (`f_advection_scheme = 2`).** It differs from scheme 3 only in
the one line of the face value (§4.3). It can be used instead of 3 in coarse problems that tolerate an overshoot at
the bore front (table of §5). The rules of §4.4 act as in 3.

**Lateral faces of diagonal edges (`f_advection_diagonal`).** Choose 1 when the arrival time and the flow direction of a
strong bore or a hydraulic jump oblique to the grid axes matter. With the default 0 such a bore lags, and a flow along
the front that does not exist in reality appears behind it (§4.4.5). 1 is a way of counting that greatly reduces both.
It can be used with `f_advection_scheme` 2 and 3 and the dynamic wave (`f_govequation = 0`).

*Cause of the error.* The form of §4.1 was derived from the conservative form of momentum by using the water balance of
the control volume (the difference between the water entering and leaving through the faces equals the increase of the
water inside). In addition, the momentum of the whole domain is conserved only when neighbouring control volumes count
the discharge between them with the same value. The default lateral faces of diagonal edges satisfy neither, because the
discharge of the face is estimated from the diagonal links that cross it, and the discharge that actually passes
through the axis links is not added. (The lateral faces of axis edges add up the actual discharge of every link that
crosses the face, so they satisfy both exactly.) In a smooth flow the error becomes small as the grid is refined. At a
bore the values jump within one or two cells, so the error remains however fine the grid is.

![Two ways of counting the water that passes the lateral face of a diagonal edge](../../figs/advection_diagonal_en.svg)

**Figure: two ways of counting the water that passes the lateral face of a diagonal edge.** Square cells; the north-western side of the control volume (orange) of edge e (c → n), which points north-east. (a) The default. The discharge is the mean of the two diagonal links that cross the lateral face (purple), and the velocity of the entering water is the mean of the two parallel links (green). (b) 1. The discharges of the six links that leave c and n towards the north-western side are split into exchanges with the control volumes of three parallel edges (blue, purple, green).

*The formula of 1.* The water carried by the links is split over the control volumes of the parallel edges. The fractions
in figure (b) follow from requiring that the water balance holds in every control volume and that any two control volumes
count the discharge between them with the same value; there is nothing to adjust. (On cells that are not square the
fractions change with the aspect ratio and there is one more partner. The derivation and the general form are in
developer.md §251.4.) For each partner $`p`$ the outflow and the inflow are netted, and with the entering part $`Q_p^{+}`$ (m³/s; 0 for a partner towards which water
leaves) the contribution of the lateral face is as follows.

```math
A_e \;\ni\; \frac{\ell_m}{\bar h_e\,L_k\,W_k}\,\sum_p Q_p^{+}\,\Bigl[\,w_p\,(u_p - u_e) + (1 - w_p)\,\Delta_\mathrm{join}\Bigr],
\qquad
w_p = w_\mathrm{dry}\,R'\,R\,\chi_p\,\chi_e
```

$`u_p`$ is the velocity of the partner edge. $`w_\mathrm{dry}`$, $`R'`$, $`R`$ and $`\Delta_\mathrm{join}`$ are those of §4.4.4, and $`\chi_p`$ and
$`\chi_e`$ are the weights described next.

*Weights for water that only passes through.* The form above regards the water that comes across as having moved with the velocity of the partner
edge. Where a corner cell, a shelf or a pool beside a one-cell-wide channel is under water, this does not hold. The flow over an edge that connects a
channel cell with a cell beside it is weak, yet the main stream passes through the end of its control volume on the channel side.

- **When the partner edge carries the weak flow**: the main stream enters the control volume of the partner through its end and moves across the lateral face to this edge, without flowing over the partner edge. Counting that water as having moved with the slow velocity of the weak flow decelerates the main stream too much, and the water level upstream of the corner rises.
- **When this edge carries the weak flow**: the main stream enters through the lateral face and leaves through the end, without flowing over this edge. Counting the fast velocity of that water as pushing the flow of this edge speeds up the flow from the side cell to the channel, and water circulates between the side cells and the channel and holds back the main stream.

The fraction of the velocity difference that is received is therefore lowered where the flow over an edge is much smaller than the flow that passes
through the end.

![Weights for water that only passes through: the partner edge carries the weak flow, and this edge carries the weak flow](../../figs/advection_through_en.svg)

**Figure: weights for water that only passes through.** A one-cell-wide channel (blue) that shifts by one row, and a corner cell under water (light blue). The purple arrows are the main stream. (a) The partner edge p carries the weak flow from the channel to the corner cell. (b) The edge being computed, e, carries the weak flow from the corner cell to the channel.
(c) The weights as functions of the ratio of the discharges.

```math
\chi_p = \min\left(1,\ \kappa_p\,\frac{\lvert a_p\rvert + q_0}{b_p + q_0}\right)^{4},\qquad
\chi_e = \min\left(1,\ \kappa_e\,\frac{\lvert a_e\rvert + q_0}{b_e + q_0}\right)^{4},\qquad
\kappa_p = 2,\quad \kappa_e = 4
```

- $`a_p`$ and $`a_e`$ are the unit-width discharges of the partner edge and of this edge. $`q_0`$ is the same small value as in §4.4.4.
- $`b_p`$ is the unit-width discharge, along the edge, of the flow entering the control volume of the partner through its end faces, and $`b_e`$ that of the flow leaving the control volume of this edge through its end faces. Both are taken from the mean discharges of the end cells, and the larger of the two ends is used.
- $`b_p`$ and $`b_e`$ count only the part of the component along the edge that exceeds 0.25 times the magnitude of the discharge of the cell. An edge almost at a right angle to the flow (75° or more) carries little water anyway, so it is not regarded as a weak flow.

The weights are a rule of ENCflow's own, and 2, 4, 0.25 and the fourth power are empirical values chosen with trial computations. Without $`\chi_p`$, two depths exist at the same discharge
([test/stairbank](../../../test/stairbank/en/README.md)). With $`\kappa_e`$ at 2, in a river with sloping banks even the edges returning from the shallow bank to deeper water are regarded as weak
flows, and the discharge falls by 5 % (a trial with the configuration of [test/rivsect](../../../test/rivsect/en/README.md)). With 6, the backwater of the edges leading to a pool returns. 4 lies between them, with a
margin of 1.4 to 1.5 times on either side.

$`\chi_p`$, $`\chi_e`$ and $`R`$ act with `f_advection_lateral = 2`, and $`R'`$ and $`\Delta_\mathrm{join}`$ with 1 and 2. On lateral Neumann boundary faces (§4.4.5), $`R'`$, $`R`$ and $`\Delta_\mathrm{join}`$ do not act, and only $`\chi_p`$ and $`\chi_e`$ are applied.

*Rules that change with it.* With 1, two more places change, for axis edges too.

- $`\omega_o`$ of §4.4.4 compares the inflow of the source cell in the same direction with the largest of the inflows and outflows of its eight links (with 0, the largest of the inflows). In a cell that water only leaves, the value no longer depends on an inflow of the size of round-off.
- $`\omega_X`$ of §4.4.4 is 0 when the upstream neighbour on the line of the edge is a wall, a dry cell or a cell behind a virtual wall face (with 0 it can become 1 in a cell without inflow).

*Effect.*

| Quantity | 0 (default) | 1 |
|---|---:|---:|
| spread over the directions of the speed of a strong bore moving into still water (depth behind 4 times the depth ahead; [test/obliquebore](../../../test/obliquebore/en/README.md)) | 3.1 % | 0.4 % |
| spurious flow along the front behind the same bore (largest, relative to the velocity behind it) | 17 % | 0.3 % |
| spread over the directions of the speed of an equally strong bore moving into water that flows along the front (same test) | 7.1 % | 1.5 % |
| error of the velocity along the front behind the same bore (largest, relative to the velocity behind it) | 16 % | 3.0 % |
| distance travelled by the bore of a circular dam break, difference from the solution (square cells of 2 m; configuration of [test/rectcell](../../../test/rectcell/en/README.md)) | −4.6 to +0.9 % | −1.4 to −0.9 % |
| position of a front advancing over a dry bed, difference from the reference solution (laboratory scale, roughness 0.01; [the lag of a flood front](front_lag.md#3-flows-in-which-the-deviation-shows-and-flows-in-which-it-does-not) §3) | −17 % | −3 % |
| computing time (relative to 0) | 1 | almost 1 when most of the water is at rest, about 1.2 when water flows over the whole domain, 1.2 to 1.3 for a mountain catchment under rain |

*What gets worse.* 1 is not the default because it changes the results of almost every computation and because the following get worse.

- **One-cell-wide channels whose corner cells at the bends are under water**: the backwater by the corner cells (§4.4.5) grows a little, from at most 4.9 m to 5.2 m (configuration of [test/stairbank](../../../test/stairbank/en/README.md)).
- **Narrow openings in a wall computed with `f_opening_dynamic = 4`**: the difference of the discharge through the opening from the solution on a fine grid widens from +3 to +6 % to +6 to +10 % (configuration of [test/gateflow](../../../test/gateflow/en/README.md)).
- **Water spreading over a dry bed computed with `f_front_velocity = 1`**: the variation with direction of a front that spreads in a circle grows from 4.5 % to 8.9 % (configuration of [test/dryfront](../../../test/dryfront/en/README.md)). `f_front_velocity = 1` is a rule that makes up for the deficit of the lateral faces, so use one or the other, not both.

For weak bores (depth behind up to 1.5 times the depth ahead) the difference between 0 and 1 is small. It is also small in a flood of a mountain
catchment (configuration of [test/chichibu](../../../test/chichibu/en/README.md): cells of 100 m, 6 hours): the peak discharges at the four transects
differ by 1.3 % or less. Among the cells whose maximum depth is 1 m or more, the maximum depth differs by 2 cm in the median and by less than
17 cm in nine cells out of ten. It differs by more than 1 m in 3 of the 2,761 cells (by at most 1.5 m), where the valley floor, one to two cells wide,
bends sharply or a steep reach falls into a pool (which of 0 and 1 is right there is not known). With a conditioned river bed (configuration of
[test/chichibu_cond](../../../test/chichibu_cond/en/README.md)) the difference is 3 mm in the median, less than 16 cm in nine cells out of ten, and
at most 1.2 m. In such computations, keep the default, which is also faster.

### 8.2 Values that reproduce results of earlier versions

The following values are earlier defaults. Each is described by what it removes from the default computation.

| Value | What it removes from the default | What happens without it |
|---|---|---|
| `f_advection_donor = 3` | the per-stream weights ($`\omega_l`$ of §4.4.2); the weight is $`w = w_3`$ only | when the donor is a deep cell with almost no flow (a shelf, a corner cell, a pool), its slow velocity is applied to the whole flux of the face. In one-cell-wide channels oblique to the grid, the same discharge gets two depths and the discharge goes up and down ([test/stairbank](../../../test/stairbank/en/README.md)) |
| `f_advection_donor = 0` | also the weight $`w_3`$ of 3; wet donors are always used for the whole flux. The dryness $`w_\mathrm{dry}`$ of the lateral faces is 0 or 1 | a thin film on the bank decelerates the main stream, and the discharge jumps at the moment the film drops below $`dd`$ ([One-cell-wide channels and the upwind donors of the advection term](advection_donor.md)) |
| `f_advection_bend = 1` | the deceleration above the speed of the arriving water (§4.4.3) | face cells where inflows merge, and edges through which only part of the outflow leaves, accelerate beyond the energy of the water that entered ([test/stairbank](../../../test/stairbank/en/README.md)) |
| `f_advection_bend = 0` | also the path value; the part the donor does not represent gets $`\bar u = u_e`$ (no contribution) | where a bend coincides with an accelerating or decelerating reach, the edge just after the bend receives no momentum from upstream. Supercritical flow above the energy head of the pond appears beyond the pond outlet, and the hydraulic jump at the foot of a drop disappears ([test/brink](../../../test/brink/en/README.md)) |
| `f_advection_lateral = 1` | the discharge similarity $`R`$ (§4.4.4) | the fast velocity of the main stream alongside is brought into edges passing through corner cells and pools, and a circulation between the corner cells and the channel cells grows ([test/stairbank](../../../test/stairbank/en/README.md)) |
| `f_advection_lateral = 0` | also the representativeness $`R'`$ and the junction deficit; the velocity of the parallel link is used when it is wet, and the face is neutral when it is dry | the slow velocity of a film on banks wetted by rain is applied to the whole water entering from the side, and the channel is decelerated artificially ([test/wetbank](../../../test/wetbank/en/README.md)). The junction loss is counted only when the banks are wet ([test/tjunction](../../../test/tjunction/en/README.md)) |
| `f_advection_scheme = 1` | the momentum-conservative form (scheme 1 of §3; the rules of §4.4 do not act) | the bore lags, and the result on real terrain changes a great deal with the upwind index `p_adv_upwind_index` (§3, §5) |
| `f_scalar_scheme = 1` | the MUSCL of the scalar transport (§7) | the numerical diffusion of the concentration grows in proportion to the grid spacing, and peaks come out lower |

- The defaults of `f_advection_donor`, `f_advection_bend` and `f_advection_lateral` and `f_dry_head_cap = 4` are values used together. To reproduce an earlier version, specify all of the settings in the row of that date in the table of §9 together (restoring only one gives a combination that is not meant to be used).
- Combinations restoring one or two of the values have been checked only in some tests. Adding only `f_advection_donor = 4` to the rules of the earlier values lowers the backwater of a right-angle junction dominated by the tributary to two tenths of the momentum theory, and adding only `f_dry_head_cap = 4` can make the ups and downs of the discharge larger instead. Conversely, specifying only `f_dry_head_cap = 2` and `f_advection_lateral = 0` while keeping the other defaults makes the discharge downstream in a channel of steep steps ([test/cascade](../../../test/cascade/en/README.md)) keep fluctuating with a standard deviation of 600 to 780 m³/s.
- The values 1 and 2 of `f_advection_donor` were removed; specifying them stops the run.

## 9. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the terms covered by this supplement are listed (newest first). "Settings that
reproduce earlier results" state the defaults before that date explicitly; changes with an empty cell cannot be undone
by settings. The history of the defaults of the cap on the edge depth (`f_dry_head_cap`) and of the passage-width
adjustment (`f_opening_dynamic`) is in §7 of [The cap on the edge depth toward higher ground](dry_head_cap.md) and in
§11 of [Passage-width adjustment](passage_width.md). The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-28 | by default, the discharge that carries the scalars is rearranged into the links along the flow (`f_scalar_flux` 0 → -1; §7) | suspended sediment, water quality, the salt layer, driftwood, debris and the sediment of debris flows. The extra mixing across the flow decreases: plumes become narrower, peaks higher, and the deep strips one cell wide along the flow disappear from beds that move with suspended sediment ([§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)). Less salt water enters from the offshore sea mask as well (in runs whose salt water creeps along the bottom with `f_salt_current = 0`; on the terrain that the example [estuary_barrage](../../../examples/estuary_barrage/en/README.md) had at the time, the tip of the salt wedge moves from 2.3–2.7 to 1.0–1.8 km from the mouth). The gullies cut by hillslope erosion are spaced 20–30 % wider (result 4 of the example [badland_storm](../../../examples/badland_storm/en/README.md)). The flow of the water changes only through the moved bed, the deposits and the weight of the salt water. Runs without surface scalars do not change. Dispersion and sediment transport coefficients fitted to measurements need a new calibration | `f_scalar_flux = 0` | §262 |
| 2026-12-27 | the weights of `f_advection_diagonal = 1` for water that only passes through ($`\chi_p`$ and $`\chi_e`$ of §8.1) were corrected. Before, only the side of the partner edge had a weight, the ratio without the fourth power. The side of this edge now has one too, and both are also applied on lateral Neumann boundary faces | only runs that specify `f_advection_diagonal = 1` (results of the default 0 do not change). The extra backwater by corner cells at bends and by pools beside one-cell-wide channels shrinks (in the configuration of [test/stairbank](../../../test/stairbank/en/README.md), the largest excess over the depth of the channel between walls goes from 6.5 to 5.2 m). The errors of bores and hydraulic jumps oblique to the grid change by 0.4 % or less. On a dry bed with little friction, a front advances 1 to 2 % less far | | §259 |
| 2026-12-27 | on cells that are not square (Δx ≠ Δy), the rules that compare the discharges and widths of links (θ_l of §4.4.2, the degree of pulling f and c_l of §4.4.3, and ω_o of §4.4.4) remove the differences between directions, such as that of the passage width | runs with Δx ≠ Δy in which water flows obliquely to the long side (results on square cells do not change). The extra resistance disappears: before, a uniform flow over a flat bed without friction (depth 1 m, velocity 1 m/s, cells with a long side of 10 m) slowed down within 50 s by up to 5 % (aspect ratio 2) and 6 % (aspect ratio 4). The largest lag of the bore of a circular dam break on cells with an aspect ratio of 4 falls from 6.0 % to 3.2 % ([test/rectcell](../../../test/rectcell/en/README.md)). Runs whose roughness was fitted to a water level or a discharge need to be fitted again | | §257 |
| 2026-12-25 | on cells that are not square (Δx ≠ Δy), the flux across the lateral faces of diagonal edges and the weights of the two parallel links follow the aspect ratio of the cells (§4.2; `f_advection_scheme` 2 and 3) | runs with Δx ≠ Δy in which the velocity varies from place to place (results on square cells do not change). On cells long along the flow, bores no longer lag (for an aspect ratio of 4, the error of the distance travelled in 20 s goes from −13 % to −1 %; [test/rectcell](../../../test/rectcell/en/README.md)). In a river whose bed slopes gently across the channel, the extra resistance shrinks and the water level falls. In a channel with steep sloping banks, the part that used to cancel the extra resistance of the banks (§4.4.5) is gone and the discharge falls. Runs whose roughness was fitted to a water level or a discharge need to be fitted again | | §246 |
| 2026-12-25 | diagonal faces outside a lateral Neumann edge (boundary type 3) are read by the advection term (`f_advection_scheme` 2 and 3) from the boundary face of the edge, whatever the direction of the face ([Hydraulics of structures and boundaries](hydraulics.md#5-edge-boundaries) §5) | runs in which the flow near a type 3 edge is not uniform along the edge. Before, the face one cell inside the boundary face was read for some directions of the face, and a run with the rows and columns of the grid exchanged gave a different result. The change is small (in a trial of 24 small runs that combined topography, rivers, levees and the like at random, the depth changed by less than 0.001 mm in 15 runs and by 0.2–7.5 mm in 9 runs; the largest change was at the corner cell where two type 3 edges meet). In a flow that is uniform along the edge, only the rounding digits change (where a shoreline touches a type 3 edge, the cross-shore velocity at the waterline can change by about 10⁻⁴ m/s) | | §239 |
| 2026-12-24 | cells behind the ridges of paddy plots (representation B) are also counted like dry cells in the neighbour tests of the advection term (§4.4.1) | runs with water on both sides of a ridge. Made together with the change of the passage width of rows next to a wall ([passage widths](passage_width.md#changes) §11) | `f_wall_length = 0` (the width used for the discharge over walls and the passage width of rows next to a wall also return to the earlier treatment) | §229 |
| 2026-11-26 | cells behind the virtual wall faces of channel levees and the virtual walls of coastal levees are counted like dry cells in the neighbour tests of the advection term (§4.4.1) | runs with water behind virtual wall faces or virtual walls. The still water behind the walls had decelerated the channel (in a straight two-cell channel the conveying width was 0.92 times the channel width, and in a 45° one-cell staircase channel the level was 0.14 m higher; [test/wallpond](../../../test/wallpond/en/README.md)) | | §134 |
| 2026-11-21 | the defaults `f_advection_donor` 3 → 4, `f_advection_bend` 1 → 2 and `f_advection_lateral` 1 → 2 (together with `f_dry_head_cap` 3 → 4; §4.4.2–§4.4.4) | runs with deep cells beside a one-cell-wide channel oblique to the grid. The two depths at the same discharge and the ups and downs of the discharge disappear ([test/stairbank](../../../test/stairbank/en/README.md)). On the 50 m grid of Chichibu, the discharge of transects that went up and down becomes smooth and the peaks drop. The backwater of a right-angle junction goes from 0.57–0.62 to 0.47–0.57 times the momentum theory (junctions along the grid axes). Computing time 1.3 to 1.6 times | `f_advection_donor = 3`, `f_advection_bend = 1`, `f_advection_lateral = 1`, `f_dry_head_cap = 3` | §113, §114 |
| 2026-11-16 | the default `f_advection_lateral` 0 → 1 (together with `f_dry_head_cap` 2 → 3) | channels next to banks wetted by rain. The artificial deceleration by the film on the banks (up to 17 % more depth in a one-cell-wide channel oblique to the grid) disappears, and the junction loss is counted regardless of the wetness of the banks. Flood waves through oblique channels become faster and larger | `f_advection_donor = 3`, `f_advection_bend = 1`, `f_advection_lateral = 0`, `f_dry_head_cap = 2` | §110.22–§110.32 |
| 2026-11-15 | the default `f_advection_bend` 0 → 1 (§4.4.3) | runs where the flow turns next to walls or dry cells. The edge just after the bend at a pond outlet or a drop receives the momentum from upstream. The catchment peaks of Chichibu change by a few percent, and computing time increases by two to three tenths | `f_advection_donor = 3`, `f_advection_bend = 0`, `f_advection_lateral = 0`, `f_dry_head_cap = 2` | §110.10, §110.18 |
| 2026-11-13 | the default of `f_dry_head_cap` 1 → 2 | §7 of [The cap on the edge depth toward higher ground](dry_head_cap.md) | `f_advection_donor = 3`, `f_advection_bend = 0`, `f_advection_lateral = 0`, `f_dry_head_cap = 1` | §108 |
| 2026-11-09 | the default `f_advection_donor` 0 → 3 ($`w_3`$ of §4.4.2, dryness $`w_\mathrm{dry}`$ of the lateral faces) | runs where a thin film remains on the banks after rain. The deceleration of the main stream by the film and the jump of the discharge at the moment the film drops below $`dd`$ disappear, and flood waves become faster and larger ([One-cell-wide channels and the upwind donors of the advection term](advection_donor.md)) | `f_advection_donor = 0`, `f_advection_bend = 0`, `f_advection_lateral = 0`, `f_dry_head_cap = 1` | §102 |
| 2026-11-01 | the lateral fluxes of diagonal edges are multiplied by the open fraction of the axis links crossing the face (§4.2) | diagonal edges next to walls or dry cells | | §68.43 |
| 2026-10-31 | the lateral fluxes of axis edges use the actual discharge of the links crossing the face (§4.2) | faces where only the axis links are open, such as the rim of a pond. A flux larger than the discharge actually passing was counted, and the run could blow up | | §68.42 |
| 2026-10-24 | the advection terms of the edges touching the outer cells of an inflow section are zero (§4.4.1; `f_inflow_edge = 0` from 2026-10-30) | near the inlet of runs with an inflow section. In straight channels of odd width between walls, a discharge oscillation with a 5-minute period was self-excited | | §68.40 |
| 2026-10-18 | on lateral faces where only one link is valid, the value of that link is used when its depth is 1/2 to 2 times the depth of the face (§4.2) | channels between dry banks. The wall rows lost their exchange with the inside and could accelerate (6 m/s in 15 minutes) | | §68.39 |
| 2026-10-17 | the width of the control volume of diagonal edges is the spacing to the parallel links of the opposite parity, and the mean of those two links is the upwind value of the lateral faces; faces where only one link is valid are treated like a wall (§4.2) | deep, slow stagnant areas. A checkerboard of velocities rotating oppositely on the even and odd sub-lattices (relative amplitude 0.4–0.6) persisted and was imprinted on the deposition tests of debris and driftwood and on the maximum fluid force ([test/sublattice](../../../test/sublattice/en/README.md)). Runs could diverge at the edge of deep ponded water. The values of bores, uniform flow and bend loss do not change | | §68.36, §68.37 |
| 2026-10-13 | the default of `f_scalar_scheme` 1 → 3 (§7) | concentrations of suspended sediment, water quality, the saline layer, driftwood and building debris. Numerical diffusion decreases and peaks come out higher | `f_scalar_scheme = 1` | §78 |
| 2026-10-13 | sea cells are not used as donors of the advection term (§4.4.1) | runs touching the sea. In configurations whose apparent water column `hsea0` differs greatly from the offshore depth, the velocity of sea–land edges became several times that on the land side and could blow up | | §68.35 |
| 2026-10-03 | the default `f_advection_scheme` 1 → 3 (together with `f_opening_dynamic` 0 → 1 and `f_dry_head_cap` 0 → 1) | almost all runs. The bore lag disappears, and the size and grid dependence of flood waves on real terrain change (§5) | `f_advection_scheme = 1`, `f_opening_dynamic = 0`, `f_dry_head_cap = 0` | §68.19, §68.21 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (momentum-conservative advection; adopted by SWASH, D-Flow FM and 3Di)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and the limiter)
[^sweby84]: Sweby, P. K. (1984): High resolution schemes using flux limiters for hyperbolic conservation laws. *SIAM J. Numer. Anal.*, 21, 995–1011. (TVD region)
[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (analytical solution of the wet-bed dam break)
[^taylor44]: Taylor, E. H. (1944): Flow characteristics at rectangular open-channel junctions. *Trans. ASCE*, 109, 893–902. (the treatment that applies the momentum equation to a junction and takes the water entering from the side as carrying no momentum in the direction of the main channel; the original has not been checked; the bibliographic data follow the ASCE Library record and citing papers)
