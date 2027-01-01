# Numerical diffusion by diagonal-edge fluxes -- how much the eight-direction links smooth the flow sideways, and the countermeasures (supplement to the shallow water chapter)

> English mirror of docs/users_guide/diagonal_diffusion.md. The Japanese file is the master copy.

[Back to the shallow water chapter](swflow.md) | [Back to the user's guide index](../users_guide.md) | [Advection schemes](advection.md)

The ENC grid moves water, momentum and transported substances to the
neighbours through the edges (links) of each cell: four along the axes and
four along the diagonals. Even in a uniform flow along $`x`$, 0.414 of the
flux passes through the axis link and 0.293 through each of the two diagonal
links on either side. The upstream side of a diagonal link is **a cell one
row to the side**, so if the upwind value is carried as it is (first-order
upwind), the receiver gets an average of three cells lined up across the
stream. Even with no cross-stream velocity at all, the cross-stream profiles
of concentration and velocity are smoothed -- this is the subject of this
page, the **numerical diffusion by diagonal-edge fluxes**. A 4-neighbour grid
has no such diffusion in a flow along an axis, but has it in an oblique flow
(§2.3).

This page summarises, for **scalar transport** (the concentrations of
suspended sediment, water quality, the salt-water layer, driftwood and
debris) and for **momentum** (velocity) separately, what this numerical
diffusion does, how large it is, which countermeasures are implemented for
which cases (including the options that were rejected), and what remains as
a limitation. For momentum, the diffusion is not only "too much": because of
the way the diagonal links are arranged there are places where it is "too
little" (the diagonal sub-lattice mode), and places where it becomes
"negative" when the flux through a lateral face disagrees with the mass
(anti-damping). Both are prevented by the treatment of the lateral faces of the
diagonal-edge control volumes (§4.4 and §4.5).

The equations are in [ENC grid and time integration](encgrid.md) §2 and §4
and [Advection schemes](advection.md) §4 and §7, and the detailed design note
on the momentum-conservative formulation is
[docs/advection_design.md](../../advection_design.md) (in Japanese). The
master records of the design and verification are developer.md (§68.36 to
§68.45, §78, §90.2, §90.13; in Japanese) and the READMEs of
[test/tracer](../../../test/tracer/en/README.md) and
[test/sublattice](../../../test/sublattice/en/README.md). The formula of the
crosswind numerical diffusion of momentum (§2.4) is derived on this page
(ENCflow's own derivation), and its numerical check is recorded in
developer.md §68.45. The page is for intermediate to advanced users and
developers; if you compute with the defaults, §1 and §6 are enough.

**Contents**

1. [Key points](#1-key-points)
2. [Mechanism -- diagonal links hand the flow to the side](#2-mechanism----diagonal-links-hand-the-flow-to-the-side)
3. [Effects and countermeasures for scalar transport](#3-effects-and-countermeasures-for-scalar-transport)
4. [Effects and countermeasures for momentum (velocity)](#4-effects-and-countermeasures-for-momentum-velocity)
5. [Energy of the coastal wave field -- the two-link decomposition](#5-energy-of-the-coastal-wave-field----the-two-link-decomposition)
6. [Countermeasures by case and how to choose](#6-countermeasures-by-case-and-how-to-choose)
7. [Related but different phenomena](#7-related-but-different-phenomena)
8. [Verification and where the records are](#8-verification-and-where-the-records-are)

<a id="summary"></a>

## 1. Key points

- **Mechanism**: the eight-direction links send 58.6 % of the flux of a
  flow along an axis to the diagonals, so a first-order upwind receiver gets
  a weighted average of three points across the stream. On square cells the
  crosswind numerical diffusion coefficient is
  $`D_\perp = (p_d/2)\,u\Delta \approx 0.293\,u\Delta`$ ($`p_d`$ =
  `p_diagratio`; §2.2). It depends on the flow direction and is half of that
  at 45° (§2.3).
- **Scalar transport**: with first-order upwind (`f_scalar_scheme = 1`),
  this crosswind diffusion and the longitudinal $`u\Delta(1 - Cr)/2`$ exceed
  the physical dispersion by one to two orders of magnitude and are
  proportional to the grid spacing. The default **link-wise MUSCL
  (`f_scalar_scheme = 3`)** reconstructs diagonal links
  along the diagonal too, so the leading crosswind term vanishes; in
  [test/tracer](../../../test/tracer/en/README.md) the crosswind diffusion
  drops to 1/14. The totals of substances that are only carried by the water
  are unaffected with either scheme. On a bed that moves with suspended
  sediment, however, the diffusion affects how much is scoured and in what
  shape (§3.2).
- **Rearranging the carrying discharge** (the default, `f_scalar_flux = 1`)
  leaves the water computation as it is and gathers only the discharge that
  carries the scalars into the links along the flow. The crosswind numerical
  diffusion becomes zero in flows along an axis and at 45°. In computations
  where the natural mixing across the flow matters, give the dispersion
  yourself (§3.5).
- **Momentum**: only the family of links that are oblique to the flow is
  smoothed across the stream, and the cross-stream profile of the cell
  velocity spreads with a coefficient of $`\approx 0.29\,u\Delta`$ with
  scheme 2 (first-order upwind; the same as first-order upwind for scalars)
  and $`\approx 0.15\,u\Delta`$ with the default scheme 3 (flow along an axis;
  §2.4). This is because the MUSCL of scheme 3 is applied only to the
  flow-direction faces, while the lateral faces stay first-order upwind. On
  practical grids it exceeds the eddy viscosity (the default of the
  zero-equation model) by one to two orders of magnitude, so the spreading of
  the cross-stream profiles of jets, shear layers and longshore currents
  depends on the grid (§4.1 and §4.2).
- **Too little and negative diffusion**: diagonal links connect only cells
  with the same parity of $`i + j`$, so if the control volume is built from
  cells of one parity only, the advection term does not smooth a diagonal
  circulation running in opposite directions on the two parity sub-lattices
  (a checkerboard pattern; §4.4). When the flux through a lateral face is
  larger than the flow of the continuity equation, the exchange of momentum
  produces kinetic energy and blows up in finite time, for example at the edge
  of deep ponded water (§4.5). Both are prevented by the formulation of the
  lateral faces, which does not change the leading term for smooth fields or
  the bore benchmarks.
- The **coastal wave field** carries wave energy with the **two-link
  decomposition**, which splits it between the two grid directions that
  bracket the propagation direction, so propagation along the axes and
  diagonals has no crosswind numerical diffusion (§5).
- The table in §6 lists the countermeasures and defaults for each case and
  what users can do.

<a id="mechanism"></a>

## 2. Mechanism -- diagonal links hand the flow to the side

![Mechanism of the numerical diffusion by diagonal-edge fluxes](../../figs/diagdiff_mech_en.svg)

*(a) Scalar, first-order upwind: even in a flow along $`x`$, the receiver (centre) takes 0.414 from straight upstream and 0.293 from each of the two diagonal upstream cells. This is an average of three points across the stream, and the profile is smoothed. (b) Link-wise MUSCL: diagonal links are also reconstructed along the diagonal, which puts the face value at the link midpoint (◇). For a crosswind-linear profile the weighted sum of the received values equals the central value, and the leading smoothing term vanishes. (c) Momentum control volumes (orange): for the axis edge (left) the flow-face upstream edge is on the same row, and the fluxes of the two diagonal links (dotted) crossing a lateral face cancel, so there is no crosswind exchange. For the diagonal edge (right) the flow-face upstream edge is one row to the side, and the upwind value of the inflow lateral face (the mean of two opposite-parity parallel links) is on the same row and the row on the other side, so crosswind differences are taken in.*

<a id="partition"></a>

### 2.1 Partition of a uniform flow

The ENC grid divides each side of a cell into three parts and assigns the
middle $`(1 - p_d)\Delta`$ to the normal (axis) edge and the two ends of
$`(p_d/2)\Delta`$ to the diagonal edges that wrap around the corners, as
passage widths ([ENC grid and time integration](encgrid.md) §2,
[Passage-width adjustment](passage_width.md) §2). With the default
$`p_d = 2/(2+\sqrt2) \approx 0.586`$, all eight passage widths are
$`0.414\Delta`$. In a uniform flow $`(u, 0)`$ along $`x`$ the normal velocity
of an axis link is $`u`$ and that of a diagonal link is $`u/\sqrt2`$, so the
flux leaving a cell on the $`+x`$ side splits as

```math
\underbrace{(1 - p_d)\,\Delta\,u h}_{\text{axis: } 0.414}
\;+\; 2 \times \underbrace{\frac{p_d}{2}\sqrt2\,\Delta \cdot \frac{u}{\sqrt2}\,h}_{\text{diagonal: } 0.293}
\;=\; \Delta\,u h
```

The total is correctly $`\Delta u h`$, but **58.6 % of the flux goes to the
cells one row to the side**. What leaves along the diagonals and what comes
in along them cancel, so the water budget of a uniform flow is not affected
at all. The effect appears when the transported quantity (concentration,
velocity) varies across the stream.

<a id="scalar-mechanism"></a>

### 2.2 First-order upwind scalars: an average of three points across the stream

Consider a field whose volumetric concentration $`C`$ is uniform in $`x`$
and varies only across the stream in $`y`$, carried with first-order upwind
(face value = value of the upwind cell). Cell $`(i, j)`$ takes 0.414 from
straight upstream $`(i-1, j)`$ and 0.293 from each of the diagonal upstream
cells $`(i-1, j\pm1)`$, and sends its own value $`C_j`$ downstream in the
same proportions (figure (a)), so on square cells
($`\Delta x = \Delta y = \Delta`$)

```math
\frac{\partial C_j}{\partial t}
= \frac{u}{\Delta}\cdot\frac{p_d}{2}\,\bigl(C_{j+1} - 2C_j + C_{j-1}\bigr)
\;\approx\; \frac{p_d}{2}\,u\,\Delta\;\frac{\partial^2 C}{\partial y^2},
\qquad
D_\perp = \frac{p_d}{2}\,u\,\Delta \approx 0.293\,u\,\Delta
```

Even with zero cross-stream velocity, a diffusion with the crosswind
coefficient $`0.293\,u\Delta`$ acts. Along the flow, the longitudinal
numerical diffusion of first-order upwind on any grid,
$`D \approx u\Delta(1 - Cr)/2`$ ($`Cr = u\Delta t/\Delta`$), is added. The
time step of the shallow water computation is set by the Courant condition
of gravity waves, so the $`Cr`$ of scalars is about 0.1 to 0.2, and both the
longitudinal and the crosswind diffusion are in practice **proportional to
the grid spacing**. [test/tracer](../../../test/tracer/en/README.md) measures
both in a straight channel with uniform flow and confirms that they agree with
the theoretical values of the modified equation (4.7 m²/s longitudinal and
2.7 m²/s crosswind at u = 1.0 m/s and Δ = 10 m, against 4.5 and 2.9; the
ratios to the theory are 0.93 to 1.05).

On cells that are longer along the flow ($`\Delta x > \Delta y`$), the crosswind
numerical diffusion falls to
$`D_\perp = (p_d/2)\,u\,\Delta y^2/\Delta x`$. The share of the flux on the
diagonal links stays the same, and the flow moves to the next row fewer times
over the same distance. In trial runs with $`\Delta x`$ = 20 m and 40 m at
$`\Delta y`$ = 10 m, the result was 1.00 times this formula in both. The range
verified for the computation of the flow, and what to watch for, are in
[Advection schemes §4.4.5](advection.md#445-limits-of-the-default-rules) (keep
the aspect ratio within 4).

<a id="orientation"></a>

### 2.3 Dependence on the direction (comparison with the 4-neighbour grid and the two-link decomposition)

![Dependence of the crosswind numerical diffusion coefficient on the direction](../../figs/diagdiff_angle_en.svg)

*(a) Crosswind numerical diffusion coefficient of first-order upwind with a uniform velocity (in units of $`u\Delta`$). φ is the angle from the nearest axis. The three scalar methods are the numerical values of Gaussian-blob advection in [wavefield_plan.md](../../wavefield_plan.md) §6.1 (in Japanese); the momentum points are the jet measurements of this page (developer.md §68.45, converted to the $`c`$ of $`D = c\,|u|\Delta`$). (b) Cross-stream profile after 50 s of a jet along an axis (initial centre velocity 1 m/s, width σ = 10 m, Δ = 1 m, frictionless).*

The crosswind numerical diffusion of first-order upwind is set by the
relation between the flow direction and the grid. The coefficients measured
on a square grid with a uniform velocity (in units of $`u\Delta`$; numerical
computation in [wavefield_plan.md](../../wavefield_plan.md) §6.1, in
Japanese) are:

| Angle from the nearest axis φ | 0° | 10° | 15° | 21° | 22.5° | 30° | 45° |
|---|---:|---:|---:|---:|---:|---:|---:|
| ENC (finite volume on eight links), first-order upwind | 0.293 | 0.312 | 0.308 | 0.293 | 0.287 | 0.249 | 0.146 |
| 4-neighbour grid, first-order upwind | 0 | 0.099 | 0.153 | 0.216 | 0.231 | 0.296 | 0.354 |
| Two-link decomposition, first-order upwind (§5). The rearranged discharge for scalars (§3.5) gives the same | 0 | 0.069 | 0.088 | 0.096 | 0.096 | 0.079 | 0 |

The 4-neighbour grid has no crosswind diffusion in a flow along an axis and
the largest at 45° (the well-known "grid orientation" error). ENC has about
0.29 even in a flow along an axis and half of that at 45°. The dependence on
the direction (the ratio of the largest to the smallest) is smaller than for
the 4-neighbour grid, but **it is not zero in any direction** (for scalars,
rearranging the carrying discharge makes it zero along an axis and at 45°;
§3.5). The diagonal
links of ENC are there to connect one-cell-wide diagonal valleys and to give
the correct conveyance of oblique flows
([Passage-width adjustment](passage_width.md) §6); the price is that they
send part of what is transported to the diagonals even in a flow along an
axis, and that is where this diffusion comes from.

<a id="momentum-mechanism"></a>

### 2.4 Momentum: only the family of links oblique to the flow is smoothed

The ENC momentum equation takes the edge-normal velocity $`u_e`$ as the
unknown, and the momentum-conservative advection term (schemes 2 and 3)
evaluates the fluxes through the faces of a momentum control volume around
each edge ([Advection schemes](advection.md) §4). Take a flow $`u(y)`$ along
$`x`$ (a shear flow that varies across the stream) and look at what the
edges of each family receive (figure (c)).

- **Axis edges (normal $`x`$)**: line $`k`$ runs along $`x`$, so the
  upwind edge of the flow-direction face is on the same row. On the lateral
  faces, the two diagonal links crossing the face (the two diagonals of a
  unit square) carry equal amounts in opposite directions, so the net flux
  through the face is zero and there is no crosswind exchange. This family
  is not smoothed across the stream.
- **Diagonal edges**: line $`k`$ is diagonal, so the upwind edge of the
  flow-direction face is one row to the side. The upwind value of the inflow
  lateral face is the mean of the two opposite-parity parallel links before
  and after the face (on the same row and one row to the other side; §4.4).
  Both are values shifted across the stream, and **after the first-order
  terms of the flow-direction face and the lateral face cancel, the
  second-order terms remain as a diffusion in conservative form**.

For the velocity $`u_d`$ of the diagonal edges, the advection term contains
the numerical diffusion

```math
\frac{\partial u_d}{\partial t}\bigg|_{\text{numerical}}
\approx \frac{\partial}{\partial y}\!\left(D_d\,\frac{\partial u_d}{\partial y}\right),
\qquad
D_d =
\begin{cases}
u\Delta/2 & \text{scheme 2 (flow-direction and lateral faces both first-order upwind)}\\[2pt]
u\Delta/4 & \text{scheme 3 (flow-direction faces MUSCL; where smooth and monotone)}
\end{cases}
```

(square cells; derived on this page). Scheme 3 reconstructs the values on
the flow-direction faces with MUSCL (where smooth, the face value lies midway
between the edges on either side), so the part from the flow-direction faces
disappears and only the part from the first-order lateral faces remains,
which halves it. At extrema (such as the centre line of a jet) the limiter
falls back to first-order upwind, so there it is $`u\Delta/2`$ as in
scheme 2.

The cell velocity is a weighted sum of the axis family and the diagonal
family ($`(1 - p_d)`$ and $`p_d`$; [ENC grid and time integration](encgrid.md)
§4), so the cross-stream profile of the output cell velocity spreads with
$`p_d D_d`$, that is

- $`\approx 0.293\,u\Delta`$ with scheme 2 -- **the same value as
  first-order upwind for scalars**
- $`\approx 0.146\,u\Delta`$ with scheme 3 (default)

In a flow at 45° the roles are swapped: the diagonal family along the flow
has no exchange, and the axis family, oblique to the flow, is smoothed (the
coefficient is $`\approx 0.146\,u\Delta`$ with scheme 2 and
$`\approx 0.073\,u\Delta`$ with scheme 3; half, like first-order upwind for
scalars at 45°).

**Measurement (developer.md §68.45)**: a Gaussian jet with a centre velocity
of 1 m/s and width σ = 10 m was placed in a flat, frictionless closed channel
(Δ = 1 m, depth 1 m), and the spreading of its cross-stream profile (growth
of $`\sigma^2`$) was measured over 50 seconds. There is no physical viscosity
and no friction, so all of the spreading is numerical. Assuming that the
diffusion coefficient is proportional to the local velocity
($`D = c\,u\Delta`$) and converting to $`c`$ gives the values below, 4 to 10 %
below the derived values (because the jet decays during the 40 seconds of the
fit, which lowers the coefficient proportional to the velocity).

| Jet direction | $`c`$ of scheme 2 | $`c`$ of scheme 3 | (Reference) first-order upwind for scalars |
|---|---:|---:|---:|
| 0° (along an axis) | 0.26 (derived 0.293) | 0.14 (derived 0.146) | 0.293 |
| 22.5° | 0.26 | 0.17 | 0.287 |
| 45° (along a diagonal) | 0.13 (derived 0.146) | 0.070 (derived 0.073) | 0.146 |

In 50 seconds the centre velocity at 0° dropped from 1.00 to 0.91 with
scheme 2 and to 0.94 with scheme 3 (figure (b)). At 0°, a calculation that
reduces the update formulas of the two families to one dimension across the
stream reproduces ENCflow's centre velocity within 0.1 % and $`\sigma^2`$
within 0.3 % (a check that the explanation of which family is smoothed is
correct). With a finer grid of Δ = 0.5 m (and half the time step), the
diffusion coefficient becomes 0.52 times with scheme 2 and 0.51 times with
scheme 3, that is, proportional to the grid spacing.

<a id="scalar"></a>

## 3. Effects and countermeasures for scalar transport

<a id="scalar-targets"></a>

### 3.1 What is transported

Column quantities on the surface are carried within the step of the shallow
water computation by a conservative transport kernel (`advect_scalar`) that
uses the same edge fluxes as the continuity equation
([Advection schemes](advection.md) §7). They are the sediment $`h_s`$ of
suspended load and debris flows, the water-quality substances $`c_q`$, the
salt-water layer $`h_{ss}`$ of the two-layer fresh/salt model, driftwood
$`h_d`$ and debris $`h_{bd}`$; `f_scalar_scheme` applies to all of them at
once. Mass is conserved to machine precision, and a uniform concentration
stays uniform.

<a id="scalar-impact"></a>

### 3.2 Effects

- **Local peaks drop, and fronts and plumes widen.** With first-order upwind,
  a clean-water front widens to 370 m (37 cells) in one hour, and a plume
  from a point source spreads to $`\sigma_y \approx 130`$ m 3 km downstream
  (test/tracer, Δ = 10 m). This exceeds the physical dispersion
  (Elder-type longitudinal $`5.9\,h u_* \approx 0.56`$ m²/s and crosswind
  $`0.15\,h u_* \approx 0.014`$ m²/s for $`h`$ = 1 m and $`u_*`$ = 0.094 m/s
  of the same channel) by about 8 times longitudinally and about 190 times
  crosswind.
- **It affects processes decided by peaks or densities.** Quantities
  controlled by local concentrations -- the fluid force including driftwood
  and debris and the judgement of house destruction, the
  concentration-dependent resistance law of debris flows, peak
  concentrations of water quality, the position of the tip of a salt
  wedge -- are decided by a blunted concentration field under first-order
  upwind (switching to MUSCL changes them in the direction of higher peaks;
  developer.md §78).
- **The answer changes with the grid.** The numerical diffusion is
  proportional to the grid spacing, so changing the grid changes the result,
  which makes it no basis for calibration. This is the main reason why the
  default was made MUSCL.
- **Integral quantities of substances that are only carried are unaffected.**
  Totals and total outflow are fixed by conservation and are not affected by
  the numerical diffusion. A front advancing onto dry ground carries the
  concentration of its source as it is, so the longitudinal diffusion acts on
  concentration differences inside the wet area (mixing with clean water,
  point sources, confluences).
- **On a bed that moves with suspended sediment, the scoured volume and its
  shape are affected.** The balance of entrainment and settling depends on the
  sediment concentration in the water. Where the concentration has a step
  across the flow, such as at the edge of a trench or in a trench one cell
  wide, the limiter of MUSCL falls back to first-order upwind (§3.4). Without
  the rearranged discharge (`f_scalar_flux = 0`), sediment picked up in the
  trench goes out to the neighbouring rows and settles there, and the diluted
  water of the trench picks up more than it should, so strips one cell wide
  along the flow keep deepening with rows of deposits on both sides. In a trial with a trench 1 m deep along a uniform flow (depth 3.3 m,
  velocity 1.1 m/s, sand of 0.25 mm, simple formula `f_esform = 1`), where
  nothing should change, a trench one cell (100 m) wide deepened by 3.7 m in
  10 days and 2 m of sand settled on both sides. In trenches 3 and 5 cells
  wide, the rows at the edges deepened by 2.1 to 2.7 m (developer.md §254).
  A finer grid only gives more and narrower strips. Bed load does not do this.
  The default computation rearranges the carrying discharge (§3.5), and the
  change of the trench in the same trial is 0.03 m or less. In flows between
  an axis and 45°, however, part of the mixing remains. If a computation that
  moves the bed with suspended sediment shows deep strips one cell wide along
  the flow with deposits on both sides, suspect this error.

<a id="scalar-muscl"></a>

### 3.3 Countermeasure: link-wise MUSCL (default)

`f_scalar_scheme = 3` (default) reconstructs
the face value along the direction of each link from three points -- upwind
$`c_{up}`$, downwind $`c_{dn}`$ and further upwind $`c_{uu}`$ -- with the
van Leer limiter[^vanleer79].

```math
c_{face} = c_{up} + \tfrac12\,\psi(r)\,(c_{dn} - c_{up}),
\qquad
r = \frac{c_{up} - c_{uu}}{c_{dn} - c_{up}},
\qquad
\psi(r) = \frac{r + |r|}{1 + |r|}
```

The key is that **diagonal links are reconstructed along the diagonal
direction** too (figure (b)). For a crosswind-linear profile, the face value
from a diagonal upstream cell becomes the value at the link midpoint
$`C_{j\pm1/2}`$, the weighted sum of the values received equals the central
value, and the leading term of the crosswind numerical diffusion vanishes.
The same formula is shared with the face values of the flow advection term
(scheme 3).

In the measurement of test/tracer (u = 1.0 m/s, Δ = 10 m; the table of its
README) the ratios to first-order upwind are 1/5 to 1/14 longitudinally and
1/14 for the crosswind $`D_y`$ (2.7 → 0.19 m²/s, $`\sigma_y`$ 3 km downstream
129 → 38 m). No negative concentrations or values above the initial
concentration appear. The kernel costs 2 to 3 times as much per scalar, a few
percent of the whole step. As a property of the limiter, extrema (both ends
of a front, the centre of a plume) fall back to first-order upwind, and the
diffusion left there is most of the remaining longitudinal diffusion.

<a id="scalar-fallback"></a>

### 3.4 Where it falls back to first-order upwind, and transports that stay first-order upwind

**Where MUSCL degenerates to first order.** Faces with inflow from a boundary
face (concentration tables of reach inflows and the like), faces whose
downwind cell is outside the domain, a sea cell or dry, and faces whose
further-upwind cell is invalid, a sea cell or dry stay first-order upwind
(walls, dry beds and prescribed boundaries do not supply concentration
gradients; the same idea as the donor rules of the flow advection term,
[Advection schemes](advection.md) §4.4). Near walls, wet/dry fronts, coasts
and inflow openings, therefore, the first-order upwind diffusion effectively
remains.

**Transports that stay first-order upwind (outside `f_scalar_scheme`).**

- **Advective transport with groundwater, $`c_g`$** (the subsurface mass of
  water quality) is deliberately kept first-order upwind
  ([docs/handoff.md](../../handoff.md) 1l, in Japanese). The pore
  velocity underground is slow, and the ratio $`\Delta x/(2\alpha_L)`$ of the
  first-order numerical diffusion $`D \approx u\Delta x/2`$ to the physical
  longitudinal dispersion $`D_L = \alpha_L u`$ stays within the same order of
  magnitude; and $`c_g`$ has no physical dispersion term, so the first-order
  numerical diffusion stands in for it (introducing MUSCL alone would give
  dispersion-free groundwater and a breakthrough at seepage points steeper
  than reality). The plan is to introduce a parameter that gives the
  dispersivity directly together with MUSCL, in the same piece of work, when
  it becomes necessary.
- The heat flux of the **lava temperature** (`f_lvtemp = 1`) is the lava
  edge flux times the face temperature. Lava flow is a nonlinear diffusion
  equation of lava thickness and follows the same 4-neighbour conservative
  discretisation as the SIA of glaciers ([Lava flow](lavaflow.md),
  [lava_plan.md](../../lava_plan.md) §1 and §3, in Japanese), so it has no
  crosswind diffusion from diagonal edges. First-order upwind, which takes the
  temperature of the donor as the face temperature (`f_lvtemp_scheme = 1`,
  the earlier default), has the properties of 4-neighbour
  first-order upwind (zero along the axes, largest at 45°; §2.3). The
  combination of first-order upwind and the
  donor-limited flux makes the new temperature a convex combination of the
  neighbouring temperatures of the previous time, so no new temperature
  maximum or minimum is created (lava_plan.md §8.7). Viscosity and yield
  stress are exponential functions of temperature and solidification is
  judged by a temperature threshold, so this property guarantees that
  overshoots do not upset those judgements. Measuring the numerical
  diffusion ([test/lava](../../../test/lava/en/README.md) configuration 10)
  shows no crosswind diffusion for a flow along a grid axis and, at 45°,
  $`0.357\,u\Delta`$ as the modified equation predicts (theory
  $`0.354\,u\Delta`$). The diffusion along the flow makes the length of a flow
  that stops as it cools, and the shape of its deposit, depend on the grid
  spacing when the flow is perfectly uniform across (with first-order upwind at
  Δ = 5 m the largest deposit thickness is 3–6 % thinner than on finer grids).
  However, a flow that stops as it cools and is uniform across is unstable: the
  slightest perturbation splits it into channels, and its length then hardly
  depends on the scheme or the grid spacing ("Numerical diffusion of the heat
  advection" in [Lava flow](lavaflow.md), the correction in developer.md §97,
  in Japanese). The default `f_lvtemp_scheme = 3` is
  the same van Leer link-wise MUSCL as the surface scalars, and the crosswind
  diffusivity at 45° becomes $`0.034\,u\Delta`$ (0.09 times first order). The
  new temperature is kept within the range of the neighbouring temperatures,
  so the property of creating no new extremes is kept ("Numerical diffusion
  of the heat advection" in [Lava flow](lavaflow.md), developer.md §97, in
  Japanese).

<a id="scalar-flux"></a>

### 3.5 Countermeasure: rearranging the carrying discharge (f_scalar_flux, default)

MUSCL corrects the values at the faces, but the partition stays the same:
58.6 % of the discharge leaves along the diagonals and the same amount comes
in along them. Where the concentration has a step across the flow (the edges
of a trench, a trench one cell wide, the edges of a plume), the limiter falls
back to first-order upwind, and this exchange with the neighbouring rows turns
into mixing.

The water computation does not need this exchange. Only the difference between
what leaves a cell and what enters it decides the depth, so the discharges of
the links may be rearranged as long as this difference stays the same. For a
uniform flow $`(u, v)`$ ($`u \ge v \ge 0`$, square cells), one axis link with
$`u - v`$ and one diagonal link with $`v`$ give the same budget. In numerical
analysis this distribution is known as the N scheme; among the linear schemes
that create no new maximum or minimum, it has the smallest crosswind numerical
diffusion[^sidilkover95]. It is also the distribution of the two-link
decomposition of the coastal wave field (§5), and its crosswind coefficient is
(φ is the angle from the nearest axis, 0 to 45°)

```math
D_\perp = \tfrac12 \sin\varphi \cos\varphi\,(\cos\varphi - \sin\varphi)\,u\Delta
```

`f_scalar_flux = 1` in `&list_enc` (the default on grids with diagonal links)
rearranges the discharges of the links to this distribution, only in the step
that carries the surface scalars. The discharge of the water computation does
not change. The procedure is ENCflow's
own. For every block of 2 × 2 cells it does the following, in this order.

1. If the two crossing diagonal links flow in the same direction, the smaller
   of the two discharges is moved to the two links along the sides. This is
   done only if, on both of these links, the water surface of the giving cell
   (the surface of the flow in a debris flow) is higher than the ground of the
   receiving one.
2. Half of the flow that enters through an axis link and leaves through a
   perpendicular axis link is moved to the diagonal link that joins the two
   neighbours directly (the other half is moved by the flow through the
   opposite corner cell).
3. Step 2 creates new crossings, so step 1 is done once more.

No step changes the difference between what leaves a cell and what enters it,
or increases the total that leaves. The total amount of the substance is
therefore conserved, a uniform concentration stays uniform, and the condition
on the time step does not become stricter.

[test/scalarflux](../../../test/scalarflux/en/README.md) measures the numerical
diffusion with a cloud of two cells in standard deviation in a uniform flow
(without → with the rearrangement, in units of $`u\Delta`$). The values of
first-order upwind agree with the theory to five decimal places. The values of
MUSCL depend on the size of the cloud.

| Flow direction | Crosswind, first-order upwind | Crosswind, MUSCL | Along the flow, first-order upwind | Along the flow, MUSCL |
|---|---|---|---|---|
| 0° | 0.293 → 0 | 0.059 → 0 | 0.450 → 0.450 | 0.036 → 0.021 |
| 10° | 0.312 → 0.069 | 0.059 → 0.013 | 0.455 → 0.460 | 0.038 → 0.026 |
| 22.5° | 0.287 → 0.096 | 0.048 → 0.016 | 0.475 → 0.508 | 0.044 → 0.047 |
| 35° | 0.218 → 0.058 | 0.031 → 0.008 | 0.501 → 0.589 | 0.052 → 0.076 |
| 45° | 0.146 → 0 | 0.016 → 0 | 0.511 → 0.657 | 0.055 → 0.097 |

In a real river, too, the result comes closer to the measurement. The example
[missouri_dye](../../../examples/missouri_dye/en/README.md#sensitivity) follows a
dye released continuously at one point of a large, gently curving river (about
200 m wide, 2.7 m deep) and compares its spread with measurements down to 10 km.
With the river as on the map, square cells of 8 m and the published value of the
lateral mixing (0.6 h u\*), the standard deviation of the plume is 1.50 times the
measured one without the rearrangement and 1.03 times with it.

For a substance released in a short time, the result comes closer when the
dispersion along the flow is given as well. The example
[canal_tracer](../../../examples/canal_tracer/en/README.md#computations-with-other-dispersion-and-transport)
computes the concentration of a substance released for 1 minute into a straight
canal (about 24 m wide, 1.6 m deep) on cells of 4 m × 2 m and compares it with
measurements. The table gives the peaks at 0.9 to 5.5 km as ratios to the
measured ones.

| [River dispersion](wq.md#river-dispersion-wq_disp_l-wq_disp_t) | Not rearranged | Rearranged |
|---|---|---|
| given (values from the literature) | 0.71 to 1.45 | 0.98 to 1.26 |
| not given | 0.94 to 1.80 | 1.59 to 1.88 |

Without the dispersion, rearranging moves the result away from the
measurement, because the numerical diffusion of the grid had been standing in
for the missing dispersion.

How to use it:

- **It works without any setting.** The default of `f_scalar_flux` is −1
  (auto): 1 on grids with diagonal links (`p_diagratio` > 0, the default) and 0
  on four-neighbour grids (`p_diagratio = 0`).
- On a bed that moves with suspended sediment, the trench of §3.2 no longer
  deepens or fills, along an axis or at 45° (within 0.03 mm in
  test/scalarflux). The width of a trench also depends on the formula of the
  entrainment
  ([river transport formula](sediment.md#river-transport-formula-f_esform--4)).
- The surface scalars (§3.1) are all carried by the same discharge, so it acts
  on water quality, the salt layer, driftwood, debris and the sediment of
  debris flows as well.
- `f_scalar_flux = 0` computes without the rearrangement. Use it to reproduce
  the results of earlier versions and to compare the arrival time of a front in
  an oblique flow (see the limits below). `&list_enc` is read only by
  computations with `fn_enc` in `&list_sysparam`. The line of the log beginning
  with `swflow_enc: f_scalar_flux = 1` (or `= 0`) tells which one was used
  (there is no such line in computations without surface scalars or on
  four-neighbour grids).
- **Coefficients calibrated together with the numerical diffusion of the grid
  need a new calibration.** Dispersion and sediment transport coefficients
  fitted to measurements without the rearrangement contain a share of the extra
  mixing across the flow.
- **Give the natural mixing across the flow yourself if you need it.** With the
  rearrangement, almost no mixing across the flow is left in the computation.
  The mixing by the turbulence of a river is 0.15 to 0.6 times the depth × the
  friction velocity[^fischer79]. At a depth of 3 m and a velocity of 2 m/s, it
  spreads a substance by about 20 m while the water travels 2 km (an estimate),
  which can be left out with cells of 100 m but matters with cells of a few
  metres. Use
  [`susp_disp_t`](sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t)
  for suspended sediment and
  [`wq_disp_t`](wq.md#river-dispersion-wq_disp_l-wq_disp_t) for water
  quality.
- **If you look at the peak and the passage time of a substance released in a
  short time, also give the dispersion along the flow (`wq_disp_l`).** Without
  it the peak comes out too high and the passage too short (table above).
- Only the distribution of the discharge changes, so keep `f_scalar_scheme` at
  its default of 3.
- In the example
  [breach_mississippi](../../../examples/breach_mississippi/en/README.md), where suspended
  sediment moves the bed, the computing time is about 6 % longer than without
  the rearrangement (1 thread). In computations without surface scalars it does
  not change.

Limits:

- In flows that follow neither an axis nor 45°, crosswind numerical diffusion
  remains (up to $`0.096\,u\Delta`$ where the scheme falls back to first-order
  upwind).
- **The numerical diffusion along the flow does not decrease.** In flows near
  45° it increases, as the table shows (1.3 times with first-order upwind,
  1.8 times with MUSCL), because the discharge gathers in the diagonal links,
  which carry it farther in one step. If you discuss the arrival time of a
  concentration front or a length along the flow in an oblique flow, compare
  with a computation without the rearrangement.
- **In a flow that spreads radially, the error does not decrease.** A mound of
  water collapses and spreads over a flat bed, carrying a round patch of a
  substance until its radius has about doubled (a trial). The difference from
  transport without mixing (the sum of the absolute differences ÷ the total)
  is 0.47, 0.28, 0.18 and 0.11 without the rearrangement and 0.45, 0.28, 0.19
  and 0.12 with it, for initial radii of 1.5, 3, 6 and 12 cells. The thin edge
  (one tenth of the concentration) reaches 4–25 % farther at 45° than along
  the axes (1–7 % without the rearrangement). Around a point source of a
  single cell, less arrives at the neighbours along the axes and more at the
  neighbours at 45° ([test/kdpart](../../../test/kdpart/en/README.md#limitations)).
  If you look at concentrations within a few cells of a point source, refine
  the grid.
- Only blocks of wet cells without virtual walls or closed openings are
  rearranged. At the water's edge and around the ends and corners of levees,
  buildings and structures, part of the mixing with the neighbouring rows
  remains. In a trench along a straight virtual wall, none remains
  (developer.md §254).
- The rearrangement does not carry a substance to banks higher than the water
  surface (the condition of step 1). Where a stream one cell wide runs
  obliquely, thin water on the banks crosses it through the diagonal links,
  but the substance of the stream does not climb the banks (stream in
  [test/scalarflux](../../../test/scalarflux/en/README.md)). In turn, on
  terrain with many steps, more places are left without the rearrangement and
  keep the mixing.
- It cannot be used on a grid without diagonal links (`p_diagratio = 0`): the
  default becomes 0 there, and a run with an explicit 1 stops at the start.

<a id="scalar-limits"></a>

### 3.6 Remaining limits and how to use it

- Use the default scheme (3). `f_scalar_scheme = 1` is for reproducing or comparing
  with existing calibrations fitted to the blunted concentration field of
  first-order upwind (switching back to 1 changes processes in which the
  concentration feeds back to the flow in the direction of lower peaks).
- In more than one dimension it is not strictly TVD, and slight clipping of
  extrema or overshoots are possible (none were seen in the measurements).
- If you discuss the shape of plumes a few cells wide or of thin
  concentration fronts, refine the grid and check how the result changes.
  By default, no scalar has a physical dispersion term (horizontal
  dispersion consists only of the numerical diffusion and the advective
  dispersion by the non-uniformity of the flow field). It can be added with
  the [river dispersion](wq.md#river-dispersion-wq_disp_l-wq_disp_t)
  for water quality and the
  [dispersion of suspended sediment](sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t).
- Where the lateral spreading of a deposit is decided by the flow (momentum
  and pressure), as on a debris-flow fan, the numerical diffusion of the
  scalar hardly changes the spreading. In
  [examples/debris_fan](../../../examples/debris_fan/en/README.md), first-order
  upwind without the rearranged discharge (`f_scalar_flux = 0`,
  `f_scalar_scheme = 1`) changes the spreading of the fan by only 0.5 % (what
  changes is the sharpness of the concentration, lowering the largest deposit
  thickness by about 20 %). The 8-neighbour spreading is not proportional to
  the grid spacing either, which also shows that it is not numerical diffusion.

<a id="momentum"></a>

## 4. Effects and countermeasures for momentum (velocity)

<a id="momentum-size"></a>

### 4.1 Magnitude -- comparison with the eddy viscosity

The crosswind numerical diffusion of the default scheme 3 is
$`D \approx 0.15\,|u|\Delta`$ in the profile of the cell velocity (flow
along an axis; 0.07 to 0.17 depending on the direction; §2.4). Compare this
with the physical eddy viscosity that can be added to the momentum equation
([Diffusion term](diffusion.md)). The ratio to the zero-equation model
$`\nu = \alpha u_* h`$ ($`u_* = \sqrt g\,n|u|h^{-1/6}`$, default
$`\alpha = \kappa/6 \approx 0.068`$[^elder59]) is

```math
\frac{D_{\text{numerical}}}{\nu}
\approx \frac{0.15\,\Delta}{\alpha\sqrt g\,n\,h^{5/6}}
```

and does not depend on the velocity. With $`n = 0.03`$ it is about
$`23\,\Delta`$[m] at a depth of 1 m and about $`6\,\Delta`$[m] at 5 m. Even a
1 m grid gives several to tens of times, and a 10 m grid tens to hundreds of
times. Even with the upper end of the measured range for transverse mixing,
$`\alpha = 0.8`$[^fischer79], the numerical diffusion is larger on a 10 m
grid. In other words, **on practical grids the crosswind mixing of momentum
is decided almost entirely by numerical diffusion**. As a real-world
magnitude, the $`\nu`$ of the zero-equation model off examples/tsunami_town
(depth 5 m, 0.1 m/s) was about 0.003 m²/s (in the investigation of the
checkerboard pattern; developer.md §68.36).

<a id="momentum-impact"></a>

### 4.2 Effects -- which flows are affected

It affects the width and the maximum of the profile of flows whose velocity
varies across the stream.

- The spreading and deceleration of **jets** (river mouths, outlets of
  culverts and breaches, jets through openings)
- **Shear layers** (the boundary between a channel and its floodplain, the
  edge of the recirculation zone behind a structure)
- **The cross-shore profile of longshore currents**: by default, without
  mixing by breaking waves, the profile of a longshore current is smoothed by
  the numerical lateral mixing of the advection across diagonal faces, and a
  current of up to a few percent appears at the outer edge of the start of
  breaking ([Coastal wave field](wavefield.md), developer.md §90.5 and
  §90.13). In [test/wfcurrent](../../../test/wfcurrent/en/README.md)
  (Δ = 10 m, maximum current 0.22 m/s) the numerical diffusion is estimated
  at $`\approx 0.3`$ m²/s, and adding the eddy viscosity of breaking waves
  (up to 0.54 m²/s; `wf_break_visc = 1`) changed the maximum current by
  −3.3 % and the spread of the profile by +3.8 %. This is consistent with the
  two being of the same order of magnitude.
  The example of a basin experiment,
  [longshore_lab](../../../examples/longshore_lab/en/README.md#sensitivity)
  (Δ = 0.25 m), compares an alongshore-uniform strip with a run without the
  advection term (`f_govequation = 1`). In a flow that is uniform alongshore
  the advection term should be zero, so the difference is the size of the
  numerical diffusion. The maximum current differs by 2 % with irregular waves
  and by 6 % with regular waves, whose current changes abruptly at the breaker
  point; just offshore of that point the velocity differs by a factor of 2.
  With half the grid spacing (Δ = 0.125 m) the difference in the maximum
  current with regular waves falls to 3 %.
- **Circulation that remains after the waves have passed**: in the example of a
  model bay hit by a tsunami,
  [drifting_ships](../../../examples/drifting_ships/en/README.md#why-too-few-ships-go-out-to-sea-in-case-1)
  (depths of 6–10 cm, velocities of about 0.1 m/s), the circulation that remains
  after the waves end weakens sooner on a coarser grid. The mean flow that
  returns seaward along the side wall is +0.4, −0.4, −1.6 and −3.3 cm/s for Δ = 8,
  4, 2 and 1 cm (positive towards the shore): even its direction changes, and it
  has not converged at 1 cm. Adding
  eddy viscosity to the run with Δ = 4 cm brings it closer to the 8 cm result,
  but the value needed is $`1`$–$`2.4 \times 10^{-3}`$ m²/s (depending on the
  quantity compared), two to four times the difference between the numerical
  diffusion of the two grids estimated with the formula of §4.1,
  $`0.6 \times 10^{-3}`$ m²/s. First-order upwind (scheme 2) does not change the
  4 cm result either. For eddies that remain in an oscillating flow, the grid can
  matter more than the estimate of §4.1 suggests. Do not rely on the formula
  alone; check by changing the grid.

A rule of thumb (an estimate of this page): compare the time
$`T_d = B^2/D`$ in which a profile of width $`B`$ across the stream is
smoothed by numerical diffusion with the time
$`T_f = h^{4/3}/(g n^2 |u|)`$ in which bed friction brings the velocity back
to the local balance. If $`T_f \ll T_d`$, the velocity is decided by the
local gradient and friction, and the effect of numerical diffusion is small.

- Shallow floodplain flow (h = 1 m, n = 0.04, u = 1 m/s, Δ = 10 m, B = 50 m):
  $`T_f \approx 64`$ s, $`T_d \approx 1{,}700`$ s. Friction dominates and the
  effect is small.
- Deep river-mouth or coastal jet (h = 5 m, n = 0.025, u = 0.5 m/s,
  Δ = 20 m, B = 100 m): $`T_f \approx 2{,}800`$ s, $`T_d \approx 6{,}800`$ s.
  Same order of magnitude; it affects the spreading of the jet.

Quantities such as the discharge of a flood, the extent of inundation and
the peak discharge are of the former kind and are hardly affected by the
crosswind numerical diffusion. When you look at the shape of jets or
circulations in deep, low-friction waters (lakes, reservoirs, coasts, deep
channels), check how the result depends on the grid.

<a id="momentum-countermeasures"></a>

### 4.3 Countermeasures and their reach

- **Scheme 3 (default)**: the flow-direction faces are
  reconstructed with MUSCL, so the crosswind numerical diffusion is about half
  of scheme 2 (§2.4). Being conservative, it also gives the correct speed of
  bores and hydraulic jumps ([Advection schemes](advection.md) §5).
- **The lateral faces are first-order upwind in both schemes**
  ([Advection schemes](advection.md) §4.3). The remaining half of the crosswind
  numerical diffusion comes from these faces. As §4.4 and §4.5 show, the
  lateral faces carry both the coupling of the diagonal sub-lattices and the
  consistency with the mass; there is no record of an attempt to raise the
  order of the lateral faces.
- **Adding physical viscosity**: to treat crosswind mixing as physics, add the
  diffusion term (`f_diffusion_term`; [Diffusion term](diffusion.md)) or the
  mixing by breaking waves (`wf_break_visc`; [Coastal wave field](wavefield.md)).
  As §4.1 shows, however, a viscosity smaller than the numerical diffusion
  hardly changes the result. If you want the viscosity to decide the mixing,
  choose a grid spacing at which the viscosity clearly exceeds the numerical
  diffusion $`0.15\,|u|\Delta`$.
- **Refining the grid**: the numerical diffusion is proportional to the grid
  spacing. When you discuss, for example, the spreading of a jet, compare the
  results on two or more grid spacings.

<a id="sublattice"></a>

### 4.4 Too little diffusion -- the diagonal sub-lattice (checkerboard) mode

![Parity sub-lattices](../../figs/advscheme_parity_en.svg)

*Parity sub-lattices (the figure of [advection_design.md](../../advection_design.md) §6, in Japanese). (a) Diagonal links (thin lines) connect only cells with the same parity of $`i + j`$ (same colour); axis links (thick grey) connect the two. (b) Diagonal circulations running in opposite directions on even cells (blue) and odd cells (orange). The axis-edge velocities average to zero on both sides, and the divergence is zero.*

Diagonal links connect only cells with the same parity of $`i + j`$. A
field that superimposes a diagonal circulation on the even cells and an
opposite circulation on the odd cells has zero axis-edge velocity (the mean
of the two sides) and zero divergence, and does not change the water level,
so the pressure term does not act on it and bed friction is its only damping.
If the flow-direction and lateral faces of the control volume of a diagonal
edge are all built from cells and links of the same parity, the advection term
does not act on this mode either. In deep, slow stagnant zones (such as
offshore after the backwash of a tsunami) a checkerboard pattern of velocity
(relative amplitude 0.4 to 0.6) remains and is copied into the deposits of
debris and driftwood, which use a threshold to decide deposition, and into the
maximum fluid force (examples/tsunami_town and timberyard; developer.md §68.36).

**Countermeasure**: the width of the lateral faces of a diagonal edge is set
to the actual spacing of the parallel diagonal links,
$`\Delta x\Delta y/\Delta r`$ ($`\Delta/\sqrt2`$ on square cells), and the
upwind value of the inflow face is the mean of the two **opposite-parity**
parallel links before and after the face (figure in
[advection_design.md](../../advection_design.md) §6.1, in Japanese). In smooth
fields, the position of the upwind value is halved at the same time as the
width, so the leading term $`(\bar u_t - u_e)/W`$ is the same as with
same-parity faces. The crosswind numerical diffusion of §2.4 ($`u\Delta/2`$ and
$`u\Delta/4`$) is also the same. What differs is the sub-lattice mode only: the
opposite-parity links have values of opposite sign, so a damping of
$`|q_t|\cdot 2u_e/W`$ acts.

- [test/sublattice](../../../test/sublattice/en/README.md) (sub-lattice mode
  superimposed on a background gyre): compared with same-parity faces, the
  e-folding time of the damping is 1,094 s → 87 s. The checkerboard in the
  offshore velocity of tsunami_town is 0.43 → 0.01, in its debris deposits
  0.47 → 0.08, and in the driftwood deposits behind the wall of timberyard
  0.22 → 0.04.
- The benchmark values of the Stoker bore, uniform flow and bend loss are the
  same as with same-parity faces (because the leading term for smooth fields
  is the same).
- Options not adopted: a constant viscosity of the diffusion term,
  ν = 0.2 m²/s, also removes the checkerboard, but adds a calibration quantity
  and does not reach stagnant zones where the flow has stopped. Replacing only
  the upwind value with the opposite-parity links while keeping the width
  halved the leading term and broke the bore benchmark (bore position
  −2.95 %).

This is the opposite of the "smoothing too much" problem: **a treatment that
adds lateral coupling only where it is needed and does not increase the
diffusion of smooth fields**.

<a id="anti-diffusion"></a>

### 4.5 Negative diffusion -- lateral-face fluxes that disagree with the mass

The first-order upwind exchange on a lateral face acts as diffusion (damping)
only when the mass flux of the face agrees with the flow that the continuity
equation actually passes through the links crossing that face. In the form
$`du_e/dt = -\sum_f Q_f(\bar u_f - u_e)/(A\bar h)`$, obtained by rewriting the
momentum-conservative advection term in non-conservative form, if the
exchange uses $`f`$ times the actual flow as the face flux, the receiver gets
$`f`$ times the momentum while the mass of the donor decreases only once.
With $`s`$ (> 1) the ratio of the velocities, the kinetic energy of the pair
changes by

```math
\Delta K \propto (s - 1)\left[f - \frac{s + 1}{2}\right] Q\,u_e^2
```

(developer.md §68.42). With $`f = 1`$ it is always a dissipation
$`-\tfrac12 Q(\Delta u)^2 \le 0`$, but with $`f = 2.4`$ kinetic energy **is
created** for every pair with $`s < 3.8`$. Where diagonal links are blocked
by walls, dry ground or the edge of a pond, the lateral-face flux and the
actual flow easily disagree, so they are treated as follows.

| Where | What happens without the treatment | Current treatment | Development record |
|---|---|---|---|
| All lateral faces | If the flux is given by the projection of the cell flux at the face centre, it is non-zero even on faces blocked by the terrain where no water passes, and is amplified by $`1/\bar h`$ in thin control volumes until the run diverges | Use the actual flow of the ENC links crossing the face | §68.21 |
| Faces where only one of the opposite-parity parallel links is valid | The velocity of a shallow bank link rides on a deep crosswise flow and is injected, blowing up in finite time at the edge of deep ponded water. Treating every one-sided face like a wall instead makes the wall rows of a channel between dry banks lose their exchange with the inside and accelerate to 6 m/s in 15 minutes | Use the value of the single link only when its depth is 1/2 to 2 times the depth of the face, and otherwise treat the face like a wall ($`\bar u_t = u_e`$) | §68.37, §68.39 |
| Lateral faces of axis edges whose diagonal links are blocked | Unit-width flux times face length is up to 2.4 times the actual flow, turning the oscillation at the mouth of a side valley opening onto ponded water into anti-damping until it diverges | Divide the sum of the actual flows of the links crossing the face by the face length (exactly equal to unit-width flux times face length in uniform flow) | §68.42 |
| Lateral faces of diagonal edges whose crossing axis links are blocked | The same overestimate (up to 2.4 times) remains | Multiply by the opening ratio of the crossing axis links, $`\varphi = 1 - 0.293 \times`$ (number blocked) | §68.43 |

On the lateral faces of diagonal edges, a disagreement remains with the
default settings. The flow crossing the face is represented by the mean of the
diagonal links that cross it, so there are faces where its sign disagrees with
reality, and an underestimate (dissipative side) on faces where the diagonals
are blocked and the axis is open. It also disagrees with the water balance at a
bore, where the velocity changes within one or two cells, and a bore oblique to
the grid axes lags ([advection schemes](advection.md#445-limits-of-the-default-rules)
§4.4.5). No case that diverged through this path is on record under this
treatment.

With the way of counting that splits the actual flow of the links crossing the
lateral face into exchanges with the control volumes of the parallel edges
(`f_advection_diagonal = 1`; [advection schemes](advection.md#81-values-chosen-for-a-purpose)
§8.1), the flux agrees with the flow of the continuity equation on every face.
Merely adding up the actual flows face by face, as for axis edges, is not used:
it does not match which edge the exchange is with, and the Stoker bore lags by
1.5 to 5 %, which a finer grid does not cure (developer.md §68.43, §251.8).

<a id="momentum-limits"></a>

### 4.6 Remaining properties

- The crosswind numerical diffusion (§2.4) remains as long as the lateral
  faces are first-order upwind. The width of profiles depends on the grid.
- In the unsteady phase of a bore, the velocities of the axis and diagonal
  families separate slightly (7.36 and 7.45 m/s on the plateau of the Stoker
  solution). On the row next to a wall aligned with the grid, combined with
  reassigning the missing diagonal links to the axis, the bore lags by one
  cell; in a channel a few cells wide every row is such a row, and the bore
  comes out about 0.25 % slower (developer.md §68.43).
- The upwind spacing of the lateral faces of diagonal edges is
  $`\Delta/\sqrt2`$, so the Courant number of the crosswise velocity is
  $`\sqrt2\,|v_t|\Delta t/\Delta`$. With the usual Cn ≤ 0.5 this is not a
  problem, but in strong crosswise flows it can become a constraint
  ([advection_design.md](../../advection_design.md) §7, in Japanese).
- The cell velocity in output and probes contains the smoothing of the
  reconstruction in which diagonal edges pick up the values of the next row,
  $`u_c = u + (p_d/4)\Delta^2\,\partial^2 u/\partial y^2`$
  ([ENC grid and time integration](encgrid.md) §4). This is a static
  smoothing that does not accumulate in time, and is separate from the
  numerical diffusion above (in the Gaussian jet of
  [test/diffusion](../../../test/diffusion/en/README.md), the centre looks
  0.14 % smaller at Δ = 1 m).
- Scheme 1 (the former default; non-conservative) has a different mechanism
  with its weighted 3×3 differences, and the formula of §2.4 does not apply
  (in the same jet, the integral of momentum decreased by 1 % in 40 seconds;
  developer.md §68.45).

<a id="wavefield"></a>

## 5. Energy of the coastal wave field -- the two-link decomposition

The coastal wave field ([Coastal wave field explained](wavefield_models.md)
§3) splits the wave energy of each directional bin non-negatively between the
two grid directions (axis and diagonal) that bracket the propagation
direction, and carries it upwind (ENCflow's own discretisation, on the same
idea as D∞[^tarboton97]). Its crosswind numerical diffusion is

```math
D_\perp = \frac{c\,\Delta}{2}\,(\cos\varphi - \sin\varphi)\sin\varphi\cos\varphi
```

**zero for propagation along the axes and diagonals (φ = 0° and 45°)**, with a
maximum of $`0.096\,c\Delta`$ at φ ≈ 21° (the table of §2.3). Carried by a
finite volume that distributes to the eight links by passage width, it would
be $`0.293\,c\Delta`$ even along an axis, and the edges of breakwater
shadows would blur.

This choice was made by comparing prototypes (developer.md §90.2). The width
(10 to 90 %) of the shadow edge in a steady solution with a half-plane
illuminated in a uniform medium was 0.8 to 0.9 cells along the axes and
diagonals with first-order two-link decomposition (effectively sharp), 9.7 to
11.8 cells in the directions between, and 4.6 to 6.0 cells along the axes and
diagonals for an ENC finite volume combined with MUSCL. Adding a higher-order
correction to the two-link decomposition sharpens the oblique directions to
about 3 cells, but in a model without diffraction, sharpening only the shadow
edge gives shadows sharper than the blur of real diffraction (about 220 m at a
distance of 1 km for a period of 8 s and a depth of 10 m), so it was not
adopted. The blur of shadow edges is numerical diffusion, not diffraction
([Coastal wave field](wavefield.md)). The numerical diffusion of refraction in
direction space is a separate problem, kept down by a second-order correction
with a limiter.

<a id="usage"></a>

## 6. Countermeasures by case and how to choose

| Case | What happens | Implemented countermeasure (default) | Remaining limits and what users can do |
|---|---|---|---|
| Fronts, plumes and peaks of water quality, suspended sediment, the salt-water layer, driftwood and debris | First-order upwind diffuses by $`0.293\,u\Delta`$ crosswind and $`u\Delta/2`$ longitudinally; peaks drop and the answer changes with the grid | Link-wise MUSCL (`f_scalar_scheme = 3`; §3.3) | First order at extrema, boundaries, wet/dry fronts and coasts. Check thin structures by refining the grid |
| Edges of trenches and channels on a bed that moves with suspended sediment | The concentration has a step across the flow, so MUSCL falls back to first order, and the mixing with the neighbouring rows keeps scouring strips one cell wide (§3.2) | Rearranging the carrying discharge (`f_scalar_flux = 1`; §3.5) | Up to $`0.096\,u\Delta`$ remains in directions between an axis and 45°. The diffusion along the flow does not decrease |
| Reproducing existing calculations calibrated with first-order upwind | -- | The previous results with `f_scalar_scheme = 1` | Concentration-dependent processes change in the direction of lower peaks |
| Advective transport with groundwater, $`c_g`$ | First-order upwind diffusion | Deliberately kept first order (stands in for physical dispersion; §3.4) | Explicit dispersivity and MUSCL in the same future work |
| Lava temperature | With first-order upwind, 4-neighbour diffusion (no diffusion from diagonal edges; crosswind 0 along the axes and $`0.354\,u\Delta`$ at 45°); the length of a flow that stops as it cools and is uniform across depends on the grid spacing (less so with irregularities; §3.4) | Link-wise MUSCL (`f_lvtemp_scheme = 3`; crosswind 0.09 times first order at 45°, creates no new temperature extrema; §3.4) | The limiter falls back to first order near temperature extrema, so temperature structures a few cells wide are blunted. `f_lvtemp_scheme = 1` (with `lv_diagratio = 0` for the flow) gives the results of the earlier default. The flow is on 8 neighbours by default (`lv_diagratio = 1/3`; §7), with the same MUSCL on the diagonal edges |
| Cross-stream profiles of jets, shear layers and longshore currents (momentum) | The oblique family is smoothed across the stream; $`\approx 0.15\,u\Delta`$ in the cell velocity (scheme 3) | MUSCL on the flow-direction faces (scheme 3; about half of scheme 2; §4.3) | Lateral faces are first order. Physical viscosity acts only when it exceeds the numerical diffusion. Compare by refining the grid |
| Checkerboard pattern in deep, slow stagnant zones | Circulations running oppositely on the parity sub-lattices are not damped | Build the lateral faces from opposite-parity parallel links (§4.4; always on) | -- |
| Lateral faces at walls, pond edges, shelves and diagonally blocked openings | Fluxes that disagree with the mass create kinetic energy and blow up in finite time | Actual-flow flux (axis), opening ratio (diagonal), depth window for one-sided links (§4.5; always on) | Disagreeing signs of the flow; the lag of the bore in wall rows |
| Grid-scale stripes offshore in wave-current coupling (`f_wf_current = 1` with `wf_flow = 2`) | Grid-scale positive feedback between refraction and forcing (a mechanism separate from diagonal numerical diffusion) | Add a small background viscosity in the settings (`f_diffusion_term = 2`, `p_diffusion_nu` ≈ 0.05 m²/s; developer.md §90.20) | A user setting; [Coastal wave field](wavefield.md) |
| Shadow edges of wave energy | Crosswind diffusion of the first-order two-link decomposition in the directions between | Two-link decomposition (§5; zero along the grid directions) | No diffraction. Do not read the blur of shadow edges as diffraction |

**How to choose.**

- Use `f_advection_scheme = 3`, `f_scalar_scheme = 3` and the rearranged
  discharge as they are (all are defaults). If a computation needs the natural
  mixing of a substance across the flow, give it with the dispersion
  coefficients (§3.5). There is no setting that makes the crosswind numerical
  diffusion of the velocity smaller than this; only the grid spacing acts (the 4-neighbour grid with `p_diagratio = 0`
  removes the diffusion along the axes, but it grows in oblique directions and
  the conveyance of oblique flows is lost; §2.3,
  [Passage-width adjustment](passage_width.md)).
- Quantities such as the discharge of a flood, the extent of inundation and
  totals are hardly affected by the crosswind numerical diffusion.
- When you discuss concentration peaks, arrival times of fronts, plume widths,
  the spreading of jets or the profiles of longshore currents, check how the
  result depends on the grid spacing with calculations at different grid spacings.
  The numerical diffusion is proportional to the grid spacing.
- When you add a physical eddy viscosity to the momentum, compare it with the
  numerical diffusion by the ratio of §4.1 before deciding its size. The
  zero-equation model with the default coefficient hardly changes results on
  practical grids.

<a id="related"></a>

## 7. Related but different phenomena

- **Grid-orientation biases of judgements and gradients**: the yield-stop
  judgement (developer.md §28.16), the diffusivity of the glacier SIA
  (§45.1), the destination of avalanche redistribution (§45.2), the yield and
  stop of lava (§51.4), the gravity correction on steep slopes (§91) and the
  steepest slope of hillslopes (§92) would be biased if judged and evaluated
  with per-edge quantities in eight directions; this is not numerical
  diffusion. All are evaluated with the gradient magnitude or D∞.
- **4-neighbour 5-point stencils of diffusion-type processes**: the 5-point
  Laplacian of creep and of the curvature of dry hillslope erosion
  (`creep_diagratio` and `spl_diagratio` = 0, the earlier default) is biased by
  the grid direction at short wavelengths close to
  the grid spacing (not numerical diffusion, but a bias in the direction of the
  discretisation error). The default is the isotropic 9-point stencil with
  `creep_diagratio` and `spl_diagratio` = 1/3
  ([Sediment transport and hillslope processes](sediment.md) §2 and §6, developer.md §96). The flow
  of the glacier SIA and of lava is also on the 8-neighbour 9-point stencil by default
  (`gl_diagratio` and `lv_diagratio` = 1/3, which reassigns blocked diagonal shares
  according to the thickness of the flow;
  [Lava flows](lavaflow.md), [Glaciers](glacier.md), developer.md §99). How the diagonal share d is chosen for each
  process is summarised in [choosing the diagonal share d](diagratio.md).
- **The difference in spreading between 8 and 4 neighbours**: the lateral
  spreading of a debris-flow fan is larger with 8 neighbours on coarse grids,
  but the two agree as the grid is refined. The spreading with 8 neighbours is
  not proportional to the grid spacing and hardly changes when the numerical
  diffusion of the scalar is made stronger, so it is not numerical diffusion
  ([examples/debris_fan](../../../examples/debris_fan/en/README.md)).
- **Reassignment of passage widths**: the rules that hand diagonal passage
  widths blocked by walls or dry banks back to the open directions are a
  matter of conveyance, described in
  [Passage-width adjustment](passage_width.md). The lateral-face fluxes (§4.5),
  however, are problems that arise from the same geometry of "blocked
  diagonal links".
- **The smoothing of the cell-velocity reconstruction** (§4.6) is a smoothing
  in the output that does not accumulate in time.

<a id="verification"></a>

## 8. Verification and where the records are

| Case or record | Content | Key points |
|---|---|---|
| [test/tracer](../../../test/tracer/en/README.md) | Clean-water front and point-source plume in a straight channel with uniform flow | First-order upwind longitudinal $`u\Delta(1 - Cr)/2`$ and crosswind $`0.293\,u\Delta`$ agree with the theory (ratios 0.93 to 1.05). Crosswind 1/14 with MUSCL |
| [test/scalarflux](../../../test/scalarflux/en/README.md) | Clouds in a uniform flow (eight directions), trenches along the flow, a uniform concentration in a complex flow, a stream one cell wide between high banks, a nested grid | With the rearranged discharge (§3.5), the diffusion across and along the flow agrees with the theory of first-order upwind; the bed of the trench stays within 0.03 mm; the matter in the stream is not carried to banks higher than its water surface |
| [test/sublattice](../../../test/sublattice/en/README.md) | One-cell gyre and sub-lattice mode in a frictionless closed tank | e-folding time of the sub-lattice mode 87 s (1,094 s with same-parity faces) |
| [test/dambreak](../../../test/dambreak/en/README.md) | Stoker wet-bed dam break | The treatment of the lateral faces (§4.4 and §4.5) does not change the bore benchmark |
| [test/diffusion](../../../test/diffusion/en/README.md) | Analytical solution of the diffusion term for a Gaussian jet | Size of the reconstruction smoothing (§4.6) |
| [test/wfcurrent](../../../test/wfcurrent/en/README.md) | Longshore current on a beach of uniform slope | Without breaking-wave mixing, the profile is smoothed by numerical lateral mixing (§4.2) |
| [test/wfshadow](../../../test/wfshadow/en/README.md) | Shadow of a breakwater | The two-link decomposition gives sharp shadows along the grid directions (§5) |
| developer.md §68.45 | Derivation of the crosswind numerical diffusion of momentum and the jet measurements | 0°, 22.5°, 45°; Δ = 1 and 0.5 m; schemes 2 and 3 |
| [test/lava](../../../test/lava/en/README.md) configuration 10, developer.md §97 | Sheet flows at 0° and 45° carrying a boundary of lava temperature | Crosswind first-order upwind is 0 at 0° and $`0.357\,u\Delta`$ at 45° (theory 0.354); MUSCL gives 0.09 times first order |
| developer.md §68.36 to §68.43, §78, §90.2, §90.13, §254, §255, §262 | Sub-lattice mode, lateral-face fluxes, MUSCL for scalars, two-link decomposition, lateral mixing of longshore currents, rearranging the discharge that carries scalars | Master records of the history and verification (in Japanese) |

## References

[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and the limiter)
[^elder59]: Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *J. Fluid Mech.*, 5, 544–560. (depth-averaged eddy viscosity $`\kappa u_* h/6`$)
[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press. (measured range of transverse mixing coefficients)
[^sidilkover95]: Sidilkover, D. and Roe, P. L. (1995): Unification of some advection schemes in two dimensions. ICASE Report No. 95-10, NASA CR-195044. <https://ntrs.nasa.gov/citations/19950017045> (the distribution of the N scheme)
[^tarboton97]: Tarboton, D. G. (1997): A new method for the determination of flow directions and upslope areas in grid digital elevation models. *Water Resour. Res.*, 33(2), 309–319. (D∞)
