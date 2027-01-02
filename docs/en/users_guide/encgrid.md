# ENC grid and time integration (supplement to the shallow water chapter)

> English mirror of docs/users_guide/encgrid.md. The Japanese file is the master copy.

[Back to the shallow water chapter](swflow.md) | [Back to the user's guide index](../users_guide.md)

This page explains the parts of the shallow water chapter
([swflow.md](swflow.md)) other than the advection term, the diffusion term
and the non-hydrostatic correction: the geometry of the ENC grid, the
continuity equation, the reconstruction of the cell velocity, the pressure,
friction and drag terms of the momentum equation, the time integration
(how the friction is solved, adaptive Runge-Kutta and time centering), the
viscosity at the front of bores, the Courant number and the numerical constants, with equations and the
basis of the default values. The
advection term is in [Advection schemes](advection.md), the diffusion term in
[Diffusion term](diffusion.md) and the non-hydrostatic correction in
[Non-hydrostatic correction](nonhydrostatic.md). The implementation is in
`src/m_swflow_enc.f90` (`init_weights`, `calc_kth_momentum`,
`calc_kth_flux`, `continuous`, `time_center`), `src/m_swflow_enc_diff.f90`
(`bore_visc`) and `src/m_ffactor.f90`.
Figure 1 shows the order of the computation in one step and the section that
explains each part.

![Order of the computation in one step and the sections that explain it](../../figs/encgrid_step_en.svg)

**Figure 1:** Order of the computation in one step (shallow-water part; flow chart). The right column gives the section
of this page, or the related page, that explains each step. Steps 2–5 are done edge by edge. Step 4 exists only with
`f_adaptive_runge = 1` (the default is 0) and solves steps 2 and 3 again in four stages on the edges whose discharge
changed abruptly from the previous step. The Runge column on the screen counts step 4, and the ex_flux column counts the outflow reductions of steps 5 and 7. Processes of other
chapters, such as the advection of sediment and water quality, are left out.

**Contents**

1. [Equations](#1-equations)
2. [Geometry of the ENC grid](#2-geometry-of-the-enc-grid)
3. [Continuity equation](#3-continuity-equation)
4. [Reconstruction of the cell velocity](#4-reconstruction-of-the-cell-velocity)
5. [Terms of the momentum equation](#5-terms-of-the-momentum-equation)
6. [Time integration and the adaptive Runge-Kutta scheme](#6-time-integration-and-the-adaptive-runge-kutta-scheme)
7. [Courant number and time step](#7-courant-number-and-time-step)
8. [Parameters and the basis of their defaults](#8-parameters-and-the-basis-of-their-defaults)
9. [STG grid (legacy)](#9-stg-grid-legacy)
10. [Parameters](#10-parameters)
11. [Verification cases](#11-verification-cases)
12. [Changes that altered results (for comparing with earlier versions)](#12-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Equations

The shallow water equations for the depth $`h`$, the bed elevation $`z`$ and
the water level $`\eta = z + h`$ are solved with $`h`$ at the cell centres
and the normal velocity $`u_n`$ on the lines (edges) joining the cells.

```math
\frac{\partial h}{\partial t} + \nabla\cdot(h\mathbf{u}) = 0,
\qquad
\frac{\partial u_n}{\partial t}
 = -g\frac{\partial \eta}{\partial s}
   - \frac{g n^2 |\mathbf{V}|}{h^{4/3}}u_n
   + A_n + D_n
```

$`s`$ is the coordinate along the edge, $`n`$ the Manning roughness,
$`|\mathbf{V}|`$ the speed, and $`A_n`$, $`D_n`$ the advection and
diffusion terms in the edge-normal direction. Keeping the momentum equation
**only for the edge-normal components** and building the cell velocity
vector by the reconstruction of §4 is what characterises the ENC
(Eight-Neighbour Connected) grid[^tada26]. It extends to eight directions the
"cell-centred depth, face flux" arrangement of the finite-difference flood
models that are standard in Japan[^iwasa80], and it belongs to the same
family as the conservative staggered schemes[^sd03].

The physical meaning of each term and the basics of the approximations
that drop terms (local inertia, diffusion wave, kinematic wave) are in the
primer
[The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md).

## 2. Geometry of the ENC grid

![Passage widths of the ENC grid and the cell-velocity reconstruction](../../figs/encgrid_geometry_en.svg)

**Figure 2:** Passage widths of the ENC grid and the cell-velocity reconstruction (schematic; square cell, default
$`p_d`$). (a) One side of the cell is divided: the middle $`(1 - p_d)\Delta`$ goes to the normal edge and the end parts
$`(p_d/2)\Delta`$ each to the two diagonal edges. (b) The weights of the normal velocity of each edge when the cell
velocity $`u`$ is built. With the default $`p_d`$ all six are 0.207, and the north and south edges do not enter $`u`$
(§4).

Cell $`(i, j)`$ is joined by edges to its four axis neighbours and four
diagonal neighbours $`k = 1\ldots 8`$. The edge length $`\Delta s_k`$ is
$`\Delta x`$ or $`\Delta y`$ on the axes and
$`\Delta r = \sqrt{\Delta x^2 + \Delta y^2}`$ on the diagonals. Each edge
carries a **passage width** $`L_k`$ for its flux, and one side of the cell is
shared between one normal edge and two diagonal edges (Figure 2 (a))[^tada26].

```math
L_{\text{axis}} = (1 - p_d)\,\Delta,
\qquad
L_{\text{diag}} = \frac{p_d}{2}\sqrt{2}\,\Delta,
\qquad
(1 - p_d) + 2\cdot\frac{p_d}{2} = 1
```

$`p_d`$ is `p_diagratio`: on a square cell a share $`p_d`$ of each side
goes to the two diagonal edges and the rest to the normal edge. **The
default $`p_d = 2/(2+\sqrt 2) \approx 0.586`$ is the value that makes the
eight passage widths equal** (the normal width $`(1 - p_d)\Delta`$ and the
diagonal width $`p_d\Delta/\sqrt 2`$ are both
$`\Delta/(1+\sqrt 2) \approx 0.414\Delta`$). The widths add up to
$`8 \times 0.414\Delta = 3.31\Delta`$ rather than the perimeter
$`4\Delta`$, but the reconstruction of §4 returns the velocity exactly for
an isotropic flow (its weights sum to 1), so the conveyance is neither
short nor in excess. $`p_d = 0`$ gives a [four-neighbour grid](connectivity.md) (the diagonal
edges have zero width and are left out of the momentum equation) and
$`p_d = 1`$ a grid with diagonals only. For $`\Delta x \ne \Delta y`$ the
share $`p_d`$ is applied on the shorter side and scaled by
$`(\Delta_{\min}/\Delta_{\max})^2`$ on the longer side (`init_weights`).

**The share and the reassignment.** The share $`p_d`$ sets, in every cell, how each
side is divided between the normal edge and the two diagonal edges. Where all eight
directions around a cell are open, these are the passage widths as they stand. Where
some directions are blocked -- by walls, high dry banks, the edge of the computational
domain and the like -- the part given to the blocked directions is handed back to the
open edges that share the same side, up to the natural width (the side length
$`\Delta`$ on the axes, $`0.707\Delta`$ on the diagonals) (reassignment;
`f_opening_dynamic`, `f_bank_opening`). The conveyance of a one-cell-wide channel
blocked on both banks is therefore set by the natural width, whatever $`p_d`$ is. The
value of $`p_d`$ makes a difference mainly in the properties of places open all around
(the direction bias of the error, the time-step limit, crosswind numerical diffusion)
and in the conveyance of partly blocked places. How to choose $`p_d`$ is in
[choosing the diagonal share d](diagratio.md); the rules of the reassignment and how
blockage is measured are in [Passage-width adjustment](passage_width.md).

**Terminology.** This guide calls $`L_k`$ the **passage width** (通過幅 in the
Japanese version). The original paper[^tada26] regards the cell as a virtual
octagon with its corners cut off, calls $`L_k`$ the length of its sides (side
length), and $`L_{k,x}`$, $`L_{k,y}`$ their projections onto the x and y axes
(the diagonal sides are the cut corners, whose projections are the end parts
$`(p_d/2)\Delta`$). The passage width is a quantity the grid assigns to the
fluxes, kept apart from physical widths such as the channel width and the
water-surface width and from the effective flow width of river engineering
practice (the physical side uses the terms conveyance and conveyance ratio).

The passage widths are narrowed afterwards by sub-grid channel widths and
levee walls ([channels](channel.md)). The building porosity $`g_v`$
([geographic information](geoinfo.md)) does not narrow the passage widths;
it enters the storage in the continuity equation (§3) and the coefficients
of the momentum equation (§5). The weights $`L_k/\Delta s_k`$ of
the nine-point Laplacian of the diffusion term come from the same widths,
and [Diffusion term](diffusion.md) §3 shows that they give a consistent
Laplacian for any $`p_d`$.

## 3. Continuity equation

The depth of a cell is updated with the fluxes per unit width $`q_k`$
(positive outward) through the eight edges; $`g_v`$ is the plan porosity
after removing buildings (default 1) and $`\phi_k`$ the passage ratio of the
edge (the part not blocked by buildings; below).

```math
h^{n+1}_{i,j} = h^n_{i,j}
 - \frac{\Delta t}{g_v\,\Delta x\,\Delta y}\sum_{k=1}^{8} L_k\,q_k,
\qquad
q_k = u_{n,k}\,h_{e,k}\,\phi_k
```

$`h_{e,k}`$ is the edge depth: the mean of the two cells, capped by the
upwind depth (`f_hcap_upwind`) and by the energy head towards high ground
(`f_dry_head_cap`); the rules are in [Advection schemes](advection.md) §5 and
in [The cap on the edge depth toward higher ground](dry_head_cap.md).
The two caps also act on deeply submerged bank slopes, so the edge depth
between the bank and the middle of a river is smaller than the mean of the two
cells for flow in either direction (for the limits, see
[Advection schemes](advection.md#445-limits-of-the-default-rules) §4.4.5;
`f_hcap_upwind = 3` together with `f_dry_head_cap = 5` makes it the mean of the
two cells, [The cap on the edge depth toward higher ground](dry_head_cap.md)
§4.2).
The upwind side is decided by the direction of the new velocity of the step
(friction does not change the direction, so the direction is fixed by the sign
of $`u^n + (A_n + D_n + G)\Delta t'`$ before the friction is evaluated; §5,
developer.md §95).
An edge whose two cells are both below the threshold depth $`d_d`$ (`dd`)
carries no flux. Mass is conserved exactly in this form: each flux
$`q_k`$ is computed once per edge and used with opposite signs by its two
cells.

**Building porosity and the passage ratio of an edge.** The momentum equation (§5)
is written for the velocity $`u_n`$ in the pores between buildings, so the flux
through an edge is the velocity in the pores × the depth × the width not blocked by
buildings (Figure 3 (a)). The passage ratio $`\phi_k`$ of an edge is the harmonic mean of the
porosities of the two cells, $`2\,g_{v,c}\,g_{v,n}/(g_{v,c} + g_{v,n})`$, and is 1 in
runs without `fn_gv` (a single porosity without direction: a simplified version,
built from the cell values, of the anisotropic models that give an edge porosity
edge by edge (Sanders et al.[^sanders08])). In uniform flow with a uniform porosity,
the discharge is $`g_v`$ times that of ground without buildings. The harmonic mean
almost closes an edge leading to a cell almost covered by buildings ($`g_v`$ close to
the lower limit `min_gv`), which keeps storage and flux in balance (Figure 3 (b)).

![Building porosity and the passage ratio of an edge](../../figs/encgrid_porosity_en.svg)

**Figure 3:** Building porosity and the passage ratio of an edge. (a) The edge between cell c without buildings and
cell n with a porosity of 0.3 (schematic; the layout of the buildings only matches the share of the area). The velocity
$`u_n`$ is the velocity in the voids between buildings, and the flux of the edge is this times the depth and the passage
ratio. (b) The passage ratio against the porosity of the neighbouring cell (values of the formula). The solid lines are
the harmonic mean used here, the dashed lines the arithmetic mean for comparison. As the porosity of the neighbour
approaches the lower limit `min_gv`, the harmonic mean almost closes the edge, while the arithmetic mean leaves it about
half open.

Where the passage ratio is applied and where it is not:

- Boundary faces of the grid frame: the flux through free-outflow and radiation faces is multiplied by the porosity of
  the cell itself, and the flux through lateral-Neumann faces by the harmonic mean with the mirror cell (the same
  formula as an interior face).
- It is not applied to the boundary-inflow faces (the prescribed discharge enters as given), nor to the discharges
  given by the overflow formulas of levees, seawalls and paddy bunds.
- The reconstruction of the cell velocity (§4), the friction and the drag use the velocity in the pores, and the
  output cell fluxes M, N are fluxes per unit total width including the passage ratio.
- The edge discharge of bed load in the landform model is multiplied by the same passage ratio
  ([sediment](sediment.md) §1).

Uniform flow in a porous channel is compared with the theoretical value in
[test/bldgdrag](../../../test/bldgdrag/en/README.md) (the basis of the passage
ratio is in developer.md §148).

## 4. Reconstruction of the cell velocity

The cell-centre velocity $`(u, v)`$ is the average over the left/right
(bottom/top) sides of the edge-normal velocities weighted by the passage
widths.

```math
u_{i,j} = \frac{1}{2}\sum_{k:\,n_{k,x}\ne 0}\frac{\ell^{y}_k}{n_{k,x}}\,u_{n,k},
\qquad
v_{i,j} = \frac{1}{2}\sum_{k:\,n_{k,y}\ne 0}\frac{\ell^{x}_k}{n_{k,y}}\,u_{n,k}
```

$`(n_{k,x}, n_{k,y})`$ is the unit normal of edge $`k`$ and $`\ell^{y}_k`$
the share of the side length projected on the $`y`$ axis ($`1 - p_d`$ for a
normal edge, $`p_d/2`$ for a diagonal; the weights are in Figure 2 (b)).

- For a uniform flow $`(u, 0)`$ the normal components are $`\pm u`$ on the east/west edges and $`\pm u/\sqrt 2`$ on
  the diagonals, and the weights sum to exactly 1, so $`u_{i,j} = u`$.
- When the velocity varies across the rows, the diagonal edges sample the neighbouring rows and the reconstruction
  contains a second-order smoothing $`u_c = u + (p_d/4)\Delta^2\,\partial^2 u/\partial y^2 + \cdots`$. This quantity
  appears in the output and the probes; in the Gaussian jet of [test/diffusion](../../../test/diffusion/en/README.md)
  the centre velocity reads 0.14% low at $`\Delta x = 1`$ m (this is not an error of the diffusion term).
- Where the depth varies across the flow, the direction of $`(u, v)`$ is tilted toward the deep side of the direction of
  the discharge $`(m, n)`$. The depth of an edge that leads from a shallow cell to a deep cell is capped by the depth of
  the shallow side (`f_hcap_upwind = 1`, §3), so the same discharge gives a larger velocity, and when only the velocities
  are combined, a component toward the deep side remains. In a trial with a straight river along the grid (60 m wide, a
  parabolic section 2 m deep in the middle, 5 m grid) the discharge followed the river, but the velocity was tilted
  toward the middle by 0.3–1.5° in the 3 rows next to the middle and by 3–8° in the 3 rows next to the bank. With the
  pair `f_hcap_upwind = 3` and `f_dry_head_cap = 5` the tilt is 25–60 % of this. To look closely at the direction of the
  flow, use the direction of the discharge (the flow direction Qd, `f_out_qd`, or the components `f_out_m`, `f_out_n`). The effect on the direction of the bed load
  is described under "Distribution of the bed load over the 8 directions" in
  [sediment and landform change](geomorph.md#bedload-f_fluvial).
- This smoothing does not accumulate in time. It is separate from the crosswind numerical diffusion that diagonal
  edges produce through advection ([Numerical diffusion by diagonal-edge fluxes](diagonal_diffusion.md)).

The speed $`|\mathbf{V}| = \sqrt{u^2 + v^2}`$ is used by
the friction and drag terms and by the upwind decisions of the advection.

## 5. Terms of the momentum equation

The normal velocity of edge $`k`$ (joining the centre cell $`c`$ and the
neighbour $`n`$) is updated with each term evaluated on the edge (the
advection and diffusion terms are the values computed at the start of the step;
with time centering the advection term is the value extrapolated half a step
ahead, §6.3):

```math
u^{n+1} = \frac{r\,u^n + \left(A_n + D_n + G\right)\Delta t'}
               {r - F\,\Delta t'},
\qquad
\Delta t' = \frac{\Delta t}{\lambda_m}
```

$`r \ge 1`$ is a coefficient that counts the friction of the part by which the velocity changes
within the step (§6.1; the formula above is the form for a force in the direction of the flow).
With $`r = 1`$ it becomes the widely used semi-implicit form, in which the velocity at the start of
the step sets the friction. `f_adaptive_runge = 1` uses the form with $`r = 1`$ and solves the edges
whose discharge changed abruptly again in four stages that divide the time step $`\Delta t'`$ (§6.1).
$`\lambda_m = g_v + (1 - g_v)\,c_m`$ is the effective inertia
coefficient including the added mass of buildings (1 without buildings). $`c_m`$ is the
added-mass coefficient $`C_a`$, the coefficient on the left-hand side of the single-porosity
equation $`(g_v + C_a(1 - g_v))\,D\mathbf U/Dt = \ldots`$. It corresponds to the inertia
coefficient $`C_M`$ of the Morison equation[^morison50] minus 1, the part of the pressure force
due to the acceleration of the fluid (the Froude–Krylov force, already contained in the pressure
term $`G`$): $`C_a = C_M - 1`$. For an isolated circular cylinder in potential flow
$`C_a = 1`$[^newman77]. With $`c_m = 1`$, $`\lambda_m \equiv 1`$.

The coefficients of the terms are made edge values from the values of the two cells as follows (`calc_kth_flux`).

| Quantity | Edge value | Used by |
|---|---|---|
| roughness $`n_e`$ | mean of the two cells | friction term $`F`$ (§5.2) |
| speed $`\lvert\mathbf V\rvert_e`$ | the larger of the mean of the two cells and the lower bound $`v_v`$ | friction and drag terms |
| porosity $`g_v`$ | arithmetic mean of the two cells | pressure term $`G`$, friction and drag terms |
| building size $`B`$ | mean of the two cells ($`10^{10}`$ m when neither cell has buildings) | drag term |
| effective inertia coefficient $`\lambda_m`$ | mean of the two cells | time step $`\Delta t'`$ |
| edge depth $`h_e`$ | mean of the two cells, capped by the upstream depth and by the energy head towards high ground (§3, §5.3) | flux $`q`$ |
| friction depth $`h_f`$ | $`\max(h_e, d_v)`$ (with $`h_e`$ after the upstream cap only) | friction term |
| passage ratio $`\phi_k`$ | harmonic mean of the porosities of the two cells (§3) | flux $`q`$ |

### 5.1 Pressure and bed-slope term and the gravity correction

The pressure and bed-slope term $`G`$ multiplies the water-level difference divided by the distance by an effective
gravity $`g_e`$.

```math
G = -\,g_e\,g_v\,\frac{\eta_n - \eta_c}{\Delta s_k},
\qquad
g_e = g\cos^2\theta = \frac{g}{1 + |\nabla z|_k^2},
\qquad
|\nabla z|_k^2 = \left(\frac{z_n - z_c}{\Delta s_k}\right)^2 + \left(\overline{\nabla z}\cdot\mathbf{t}_k\right)^2
```

The $`\cos^2\theta`$ correction (`f_gravity_correction = 1` and 2; the default is 2) is the formulation of Ni
et al.[^ni19] that removes the over-estimate of the driving force by the horizontally projected shallow water
equations on steep slopes. The formulation, the stencils (which cells' ground is used for which edge), a comparison
with published models and the limits (the difference between horizontal and slope-parallel velocity, deep water over a
steep bed) are in [Steep-slope gravity correction](steep_slope.md); the main points are:

- It reduces the driving force by 3% at a slope angle $`\theta`$ of 10° and by 25% at 30°. On gentle slopes
  $`g_e \approx g`$ and nothing changes.
- $`\theta`$ is the inclination of the ground (the angle of the steepest slope) and does not depend on the direction of
  the edge. $`|\nabla z|_k^2`$ is taken from the slope in the normal direction of the edge (the difference across the
  edge) and the ground slope of the two cells $`\overline{\nabla z}`$ (the mean of the minmod of the differences to the
  two neighbours along each axis) projected onto the tangent $`\mathbf{t}_k`$ of the edge, because with the slope in
  the normal direction alone $`g_e`$ comes out large on edges oblique to the slope
  ([θ in two dimensions](steep_slope.md#25-two-dimensions-θ-is-the-inclination-of-the-ground-a-field-quantity),
  [effective gravity of an edge](steep_slope.md#33-effective-gravity-of-an-edge-correct_ge)). The minmod is exact
  on a plane and takes the gentler side at a break between a valley floor and its walls, so the slope of the walls does
  not enter the cells of the floor.
- With 1, $`g_e`$ also multiplies the friction term (§5.2), so it cancels in uniform flow: the depth and velocity of
  uniform flow are the same as without the correction (the classical horizontally projected Manning formula). The
  correction acts on the unsteady part (acceleration and start of motion, wave speed).
- With 2 (the default) the friction is also made consistent with the along-slope equations. The bed shear stress is
  evaluated with the Manning law from the slope-parallel speed
  $`|\mathbf V_s| = |\mathbf V|\sqrt{1 + (\hat{\mathbf V}\cdot\nabla z)^2}`$ and the bed-normal depth $`h\cos\theta`$
  (Chow[^chow59]; with $`g`$, not $`g_e`$), and the coefficient of the friction term becomes
  $`F = -\,g\,g_v\,n_e^2\,|\mathbf V_s|_e/(h_f\cos\theta)^{4/3}`$ ($`\hat{\mathbf V}`$ is the direction of the mean
  velocity of the two cells; $`\nabla z`$ and $`\cos\theta`$ come from the mean of the ground gradients of the two
  cells, i.e. the field gradient). Uniform flow then follows $`h\cos\theta = (n^2 q^2/\sin\theta)^{3/10}`$ ($`q`$ is
  the horizontal unit discharge): for the same discharge the depth is larger and the velocity smaller than with 1 (the
  vertical depth is 1.21 times larger on a 30° slope, the size of the error of the classical horizontal-coordinate
  equations shown by Van Emelen et al.[^ve14];
  [uniform flow and friction](steep_slope.md#23-uniform-flow-and-friction-the-difference-between-1-and-2)). The
  dimensionless shear stress of sediment transport and erosion is evaluated with the same speed and depth
  ([sediment transport supplement](sediment.md) §1). On a step of a single edge (walls, kerbs, steps in the DEM) the
  field gradient is nearly zero, so the friction and the sediment shear are treated as with 1 there (the hydraulics of
  a step lie outside the shallow-water assumptions; [properties](steep_slope.md#36-properties)).
- A Manning's $`n`$ taken from measurements in mild-slope channels is a value for slope-parallel quantities, so it is
  used with 2; set 1 when $`n`$ was calibrated with a horizontally projected model
  ([choosing a value](steep_slope.md#7-choosing-a-value-and-the-parameter)). The test is
  [test/slopefric](../../../test/slopefric/en/README.md).

### 5.2 Friction and building drag

**Friction term $`F`$.** The friction of the Manning law is put in the denominator of the update (the along-slope form of
`f_gravity_correction = 2` is in §5.1).

```math
F = -\,g_e\,g_v\,\frac{n_e^2\,|\mathbf{V}|_e}{h_f^{4/3}},
\qquad
h_f = \max(h_e,\,d_v),\quad
|\mathbf{V}|_e = \max\!\left(\tfrac{|\mathbf{V}|_c + |\mathbf{V}|_n}{2},\,v_v\right)
```

Putting the friction in the denominator, as the classical flood models
do[^iwasa80], is the standard way to keep the friction from changing the sign
of the velocity in shallow water with strong friction, whatever the time
step. $`|\mathbf{V}|_e`$ is the value at the start of the step, so the
friction of the part by which the velocity changes within the step is counted
by the coefficient $`r`$ of §6.1. $`d_v`$ (`dv`) is the lower bound of the
depth used by the friction and $`v_v`$ (`vv`) the lower bound of the speed (§8).

**Drag of buildings.** In cells with a building occupancy $`1 - g_v`$ and a
mean building size $`B`$ (`gv` and `bb` of the geographic information) a
drag is added to the denominator of the update in the same way as the friction.

```math
F_{\text{bldg}} = -\,\frac{k\,C_D}{2}\,\frac{1 - g_v}{B}\,|\mathbf{V}|_e
```

With $`(1 - g_v)/B^2`$ buildings per unit area and a submerged frontal area $`B\,h`$
per building, the drag per unit area is
$`\tfrac12\rho\,C_D\,(1 - g_v)(h/B)\,|\mathbf V|\mathbf V`$. The velocity equation divides
this by the mass of the water column $`\rho h`$, so the coefficient does not contain
the depth. Its ratio to the bed friction is proportional to $`h^{4/3}`$, so the building
drag dominates in deeper flow. A run without the mean building size `fn_bb` uses
$`B = 10^{10}`$ m, so the drag is negligible (the void ratio $`g_v`$ acts on the storage,
on the coefficients of the pressure and friction terms and on the effective inertia
coefficient $`\lambda_m`$). Uniform flow including this term is compared with the
theoretical value in [test/bldgdrag](../../../test/bldgdrag/en/README.md).

$`C_D`$ (`cd`, default 1.0) is the drag coefficient of a single building,
$`k`$ (`kk`, default 1.0 = no correction) a **correction of the drag
coefficient of the group**, and $`c_m`$ (`cm`, default 2.0) the added-mass
coefficient $`C_a`$ (start of §5). $`k`$ is not a separate term added to the drag but a factor on
it, and only the product $`k\,C_D`$ (the effective drag coefficient of the building cluster)
affects the computation. A building in a group that lies in the wake of an
upstream building receives less drag than it would alone (sheltering,
$`k < 1`$); when buildings stand densely and the flow between them speeds up,
the drag expressed with the mean velocity is larger than for a single
building (blockage, $`k > 1`$). Which one wins depends on the layout and the
density, so the default is 1, no correction (developer.md §148.1). These
are **empirical defaults** within the range of published values; calibrate
them together with the roughness when reproducing urban inundation
([geographic information](geoinfo.md)). In a comparison with a flume
experiment ("Coarse grids with the buildings as porosity" in
[examples/toce_urban](../../../examples/toce_urban/en/README.md)), a dense layout
whose buildings block 40 % of the cross-section of a street, represented on a
grid as coarse as the spacing of the rows of buildings, comes close to the
computation that resolves the buildings with a drag larger than the default.

The default 2.0 of `cm` is inherited from the original program, and there is no record of
whether it was meant as $`C_a`$ or as $`C_M`$ (the typical $`C_M`$ of a circular cylinder is
about 2; if the value was meant as $`C_M`$, the pressure force is counted twice). It matters
only where the flow accelerates strongly. In the tsunami run-up example
[examples/tsunami_town](../../../examples/tsunami_town/en/README.md) (tsunami +4 m, seawall +2 m),
`cm` = 1 changes the maximum and mean inundation depths in the town from 4.74 and 3.09 m to 4.26
and 2.77 m, and the debris carried offshore from 12,661 m³ to 3,889 m³. The difference from the
measurements in the flood flume computation ([examples/toce_urban](../../../examples/toce_urban/en/README.md),
35 cm grid) hardly changes (aligned 1.03 → 1.02 cm, staggered 1.58 → 1.56 cm). The default stays
2.0 until validation data of building clusters in strongly accelerating flows decide it
(developer.md §148.5).

### 5.3 Flux and wet/dry rules

The updated velocity is multiplied by the edge depth and the passage ratio to give the flux $`q = u_n h_e \phi_k`$
(§3).

- On edges climbing to a cell with a higher bed, $`h_e`$ is capped by the part of the energy head of the sender above
  the bed of the receiver, $`\eta_c + v_h - z_n`$ (`f_dry_head_cap`). The default 4 also counts, in the velocity head
  $`v_h`$, the flow entering the sending cell, and keeps the harmonic mean of the depths on both sides as a floor on
  submerged steps. The differences between the options are in
  [The cap on the edge depth toward higher ground](dry_head_cap.md#2-options).
- An edge whose sender is completely dry gets $`u_n = q = 0`$.

When the outflow of one step would use up the water of the cell (`f_exflux_reduction = 1`, default), the outflow is
reduced in two steps.

1. Per edge: the flux of the edge is scaled by $`\max(h_c - d_d, 0)/\Delta h_c`$ ($`\Delta h_c`$ is the drop in depth
   from the outflow through that edge alone).
2. Per cell: a check per edge cannot catch outflow through several edges at once, so when the continuity equation is
   solved the total outflow $`O`$ of each cell is also computed, and if a cell has $`O`$ reaching its water $`h_c`$,
   all its outflowing edges are scaled by the same ratio $`\max(h_c - d_d, 0)/O`$ and the continuity equation is
   solved again (the same result as scaling first and solving once; the ratio of the upwind cell is used, so both
   sides of an edge see the same value and mass is conserved).

The flow computation therefore does not create negative depths (processes that change the depth after the flow
computation, such as infiltration, evapotranspiration or a boundary water level, are separate). The
**ex_flux column** on the screen counts the events of 1 and 2 and is normally 0. When it keeps appearing, some flow
tries to use up the water of a cell within one step (a time step that is too large, an oscillating flux of a
structure, and so on; developer.md §94).

**A front advancing over a dry bed, and a drop into an empty cell (limits of accuracy).** In the following two cases
the flux comes out smaller than theory (Figure 4; the test setups and numbers are in developer.md §191.5, §191.6 and
§194).

![A front advancing over a dry bed, and a drop into an empty cell](../../figs/encgrid_front_en.svg)

**Figure 4:** A front advancing over a dry bed, and a drop into an empty cell. (a) Depth 1 s after a dam break over a
horizontal, frictionless dry bed (computed values; the channel along the grid axis of
[test/dryfront](../../../test/dryfront/en/README.md)). ▼ marks the front (the tip with a depth of 1 mm or more).
(b) Control volumes of a diagonal edge reaching out to the front and of an axis edge (default; schematic; for the
shape of the control volume see [advection schemes](advection.md#42-control-volume-and-faces) §4.2). (c) Front edges
whose velocity `f_front_velocity = 1` replaces, and edges to a bank that it does not replace (schematic). (d) Cell
below a drop and the edge depth (side view; schematic; the ratios are from the test in developer.md §191.6).

- A front advancing over a dry bed lags behind the theoretical solution and advances as a bore. In a dam break over a
  frictionless dry bed the front advances only about two thirds as far as in theory, and a finer grid or time step
  does not change this (Figure 4 (a)). This is because a diagonal edge reaching out to the front hardly receives the
  momentum coming in through the lateral faces of its control volume, and accelerates only about half as much as an
  axis edge (Figure 4 (b)). The lag is larger along the grid axes, and a cylinder of water spreads as a square. It
  shows in the results for a front advancing by inertia at laboratory scale, and hardly at all in floods and
  inundations at field scale, where friction takes effect
  ([The lag of a flood front advancing over dry ground](front_lag.md)).
- `f_front_velocity = 1` starts the velocity of a front edge (an edge with only one of its two cells below `dd`) from
  the velocity of the wet cell projected onto the edge direction, without the advection term. It does so only when
  the projection points to the dry side and is faster than the edge velocity, and the neighbour that the velocity of
  the cell points to (of the 8 directions, the one with the largest inner product with the velocity) is dry
  (Figure 4 (c); a simplification of ENCflow's own; used with advection schemes 2 and 3 and the dynamic wave, and not
  with `f_dry_head_cap = 2`). The lag and its dependence on direction become smaller, but a step remains at the tip
  and the front still lags (Figure 4 (a); the lag shrinks with a smaller time step), and a front spreading sideways
  to the flow, such as water spreading to the bank beside a channel, behaves as with `= 0`.
- `f_advection_diagonal = 1` of the advection term ([advection schemes](advection.md#81-values-chosen-for-a-purpose)
  §8.1) reduces the shortfall of the momentum coming in through the lateral faces in Figure 4 (b) itself, so it, too,
  makes the lag of the front and its dependence on direction smaller. Use either it or `f_front_velocity = 1`, not
  both ([The lag of a flood front advancing over dry ground](front_lag.md) §4 and §5).
- When the cell below a drop is empty, the flux over the drop is about 40 % of the critical flow. This is because the
  edge depth (the average of the depths of the two cells) is half the upwind depth; once water collects below the
  drop, the flux returns to the critical flow (Figure 4 (d)). `f_hcap_upwind = 2` passes the critical flow, but it
  also makes flood waves faster and sharper ([advection schemes](advection.md#5-properties-and-choice)). For the
  caution about placing always-empty prescribed-level cells on ground lower than their surroundings, see
  [boundary conditions](boundary.md#prescribed-water-level-cells-list_bound_stage).

## 6. Time integration and the adaptive Runge-Kutta scheme

The default time integration is explicit Euler per edge, and the friction is solved with a formula that also counts the
change of the velocity within the step. An option solves only the edges whose discharge changed abruptly again with a
four-stage Runge-Kutta scheme (`f_adaptive_runge = 1`; §6.1). In either form the amplitude of waves travelling on a
current carries an error proportional to the time step (§6.2). The time centering
(`f_time_center = 1`) is the option that removes this error (§6.3, §6.4). The computational spike at the front of a bore
is lowered with a viscosity that acts only there (`f_bore_visc = 1`; §6.5).

![The three forms of the time integration](../../figs/encgrid_time_en.svg)

**Figure 5:** The three forms of the time integration (schematic; the positions of the values are schematic).
(a) Default: the pressure term $`G`$ and the friction term $`F`$ use the depth at time $`n`$, and the continuity
equation takes its flux from the new velocity $`u^{n+1}`$ (forward-backward). (b) Adaptive Runge-Kutta
(`f_adaptive_runge = 1`): stage $`l`$ advances the velocity at time $`n`$ by $`\Delta t/a_l`$ and uses the provisional
depths of the previous stage in the pressure and friction terms. (c) Time centering: the advection term $`A`$ and the cell depths that form the edge depth
are extrapolated half a step ahead from the present and the previous step.

### 6.1 Explicit Euler and the adaptive Runge-Kutta scheme

**The default form (`f_adaptive_runge = 0`).** It is explicit Euler per edge, with the pressure, advection and
diffusion terms evaluated at time $`n`$. Friction grows with the square of the velocity, so in a step in which the
velocity changes much, as when water starts to move, it becomes many times larger on the way. If the velocity at the
start of the step alone sets the friction ($`r = 1`$ in the formula of §5), water at rest accelerates almost without
friction, and in the next step the velocity, now too large, slows it down too much. With thin water, a steep slope and a
long time step this swing goes on for many steps.

ENCflow therefore uses the exact solution of a flow in one direction. With the acceleration due to the forces other than
friction, $`a = A_n + D_n + G`$, and the coefficient of the resistance proportional to the square of the speed,
$`K = -F/|\mathbf V|_e`$ (friction, building drag and so on), both taken as constant during the step,

```math
\frac{du}{dt} = a - K\,\lvert u\rvert\,u,
\qquad
U = \sqrt{\frac{|a|}{K}},
\qquad
T = \frac{1}{\sqrt{|a|\,K}}
```

where $`U`$ is the velocity at which force and friction balance and $`T`$ the time scale on which the flow approaches the
balance. When the force is in the direction of the flow, the solution is a formula with $`\tanh(\Delta t'/T)`$. Replacing
$`\tanh x`$ with $`x/\sqrt{1 + x^2}`$ gives the following formula, which needs only a square root (the replacement, and
the treatment of a force against the flow, are our own; developer.md §283.25).

```math
u^{n+1} =
\begin{cases}
\dfrac{r\,u^n + a\,\Delta t'}{r - F\,\Delta t'},
\quad r = \sqrt{1 + K\Delta t' \cdot |a|\,\Delta t'}
 & (a\,u^n \ge 0)\\[2ex]
\dfrac{u^n + a\,\Delta t'}{r - F\,\Delta t'},
\quad r = \sqrt{1 + K\Delta t' \cdot \max\left(|a|\,\Delta t' - |u^n|,\ 0\right)}
 & (a\,u^n < 0)
\end{cases}
```

The lower formula is for a force against the flow. If the direction does not change within the step, the flow only slows
down and $`r = 1`$. If it does, $`r`$ counts only the part by which the water accelerates after it has stopped.

- **Steady flow does not depend on the time step.** At the velocity of the balance, $`u^{n+1} = u^n`$ for any $`r`$.
- **No overshoot remains.** For a flow 4 mm deep on a slope of 0.5, the velocity agrees with uniform flow within 0.2 % from
  the third step after rest, even with a time step 495 times $`T`$ ([test/fricstep](../../../test/fricstep/en/README.md)).
  The form with $`r = 1`$ alternates between a velocity many times that of uniform flow and water that hardly moves.
- Each edge is solved as a flow in one direction, so an edge oblique to the flow exceeds the velocity of the balance in the
  first step after rest only. The cell velocity, put together from the edges in eight directions, is then 1.06 to 1.10 times
  that of uniform flow (the same test).
- Resistance that is not proportional to the square of the velocity (such as the yield stress of a debris flow) is not
  counted in $`r`$; it is only added to $`F`$ in the denominator. In runs coupled with waves the friction acts on the
  velocity without the transport of the waves (the Eulerian velocity).

**Adaptive Runge-Kutta (`f_adaptive_runge = 1`).** Four stages on every edge would cost four times as much, so this option
recomputes **only the edges whose discharge changed abruptly** in four stages, using the depths on the way through the
step. The friction is semi-implicit, with $`r = 1`$. The stages are the low-storage
Runge-Kutta scheme of Jameson, Schmidt and Turkel[^jst81]: stage $`l`$
advances the time-level-$`n`$ velocity by $`\Delta t'/a_l`$
($`a_l`$ = 4, 3, 2, 1), and at each stage the provisional depths of the
two cells (the inflow and outflow during $`\Delta t/a_l`$: the new flux on
the edge itself, the previous-step fluxes on the other edges) and
$`|\mathbf{V}|`$ are updated and used by the pressure and friction terms (Figure 5 (b)).
The advection term is not updated inside the stages (proportional and
affine updates were evaluated and rejected; developer.md §68.19, §68.23).

**Decision rule.** The explicit candidate $`q_{\text{new}}`$ is compared
with the previous-step $`q_{\text{old}}`$ using the threshold $`\theta`$
(`p_adprunge_thresh`):

```math
\text{recompute} \iff
\begin{cases}
 q_{\text{new}}/q_{\text{old}} < 1/\theta \ \text{or}\ > \theta
   & (q_{\text{old}} \ne 0)\\
 q_{\text{new}} \ne 0 & (q_{\text{old}} = 0)
\end{cases}
```

(a sign reversal gives a negative ratio and is included; the decision band is drawn in panel (c) of the figure at the
top of [the shallow water chapter](swflow.md)). Levee-wall edges
are not tested because their flux is replaced by the weir flux later. The
**Runge column** on the screen is the maximum over the display interval of
$`100 \times`$ (recomputed edges) / (valid cells × 4). In runs that start
with a velocity, the initialisation builds $`q = u_n h_e`$ together with
the edge velocity so that the decision of the first step is consistent
(developer.md §7).

**Basis of the threshold.** $`\theta = 1.5`$ is an empirical
value from [tutorial Step 2](../../../tutorials/wave/en/README.md#step-2-setting-enc-parameters):
in the wave tank, $`\theta = 1.1`$ does not bring the wave form closer to
the result with half the time step, it only raises the recomputation
rate. Specify 1.1 or more; below
that the band is so narrow that almost every edge is recomputed. It is not
used with `f_adaptive_runge = 0` (a settings file that writes only the
threshold gets a warning at the start of the run).

**Which to use.** Keep the default 0 in ordinary runs. The recomputation pushes one side of an edge with an abrupt change
with a different depth, so the total momentum changes. It brings the following errors.

- Bores advancing into still water or against a flow run 2 to 4 % faster than the solution (table of §6.5). This matters
  for the arrival time of a tsunami going up a river or of the wave of a dam failure.
- Thin flow on a steep slope can stall at a velocity of 0 with a long time step. In trial computations with weak rain on a
  slope with cells 100 m wide and n = 0.03, this happened at slopes of 0.2 or more with time steps of 45 to 60 s or more
  ([test/fricstep](../../../test/fricstep/en/README.md)).

Use 1 to reproduce the results of earlier versions (§12).

**Margin of the time step.** The longest time step that runs without stopping can be shorter with the default than with 1.
In trial computations with a bore running along a channel one cell wide, it was about 20 % shorter (both limits lie above a
Courant number of 0.5; for a flood on real terrain they were the same). If a run with a long time step stops, shorten the
step so that the Courant number is 0.5 or less (§7), or use the viscosity at the front of bores, `f_bore_visc = 1` (§6.5).

**Sea cells and prescribed-level cells (only with `f_adaptive_runge = 1`).** The stages also move the provisional
depth of cells whose level is given from outside (sea cells and
prescribed-level cells) with their in- and outflow. These depths should not
move, so only the recomputed edges feel a force from a level difference that
does not exist, and the velocity in the column next to these cells can become
uneven (a defect; for the symptoms see the
[tide chapter](tide.md#constraints-and-notes), for the proposed correction
[handoff 00el](../../handoff/00el.md)). It does not happen with the default 0.

### 6.2 First-order accuracy in time (waves on a current)

The pressure term and the continuity equation form a pair in which the depth is advanced with the new velocity
(forward-backward; Figure 5 (a)), and this pair keeps the amplitude of a wave. The advection term is entered explicitly
with its time-level-$`n`$ value, so the combination of the advection term with the wave terms is first-order accurate
in time. For a small-amplitude wave on a uniform current $`U_0`$ (angular frequency $`\omega`$ seen from the ground,
wavenumber $`k`$; $`k > 0`$ for a wave travelling with the current and $`k < 0`$ for a wave travelling against it), the
amplitude changes at the following rate per unit time (linear analysis in one dimension on a flat bed; own derivation,
developer.md §165.5).

```math
r = \frac{\Delta t}{2}\,\omega\,U_0\,k
```

A wave travelling with the current is amplified ($`r > 0`$) and a wave travelling against it is damped. The amplitude
changes by a factor $`e^{\pi U_0 k \Delta t}`$ per period. The numerical diffusion of the advection scheme and the
damping by friction come on top of this. In the hydrostatic opposing-current configuration of
[test/nhcurrent](../../../test/nhcurrent/en/README.md) ($`U_0`$ = 0.5 m/s, wavelength 5.9 m, $`\Delta t`$ = 0.02 s) the
amplitude falls by 39 % over 40 m of travel, and by 33 % with half the $`\Delta t`$ (the part the formula attributes
to the time step falls from 21 % to 11 %).

- Because the error is proportional to $`\Delta t`$, a computation that needs the height of waves on a current should be
  compared with a run at half the $`\Delta t`$, or use the time centering (§6.3).
- The same error acts in the amplifying direction on waves whose own particle velocity is large, such as a solitary
  wave or the leading wave of an undular bore (Figure 6 (b)(c); [Non-hydrostatic correction](nonhydrostatic.md) §8).
- The four-stage recomputation (`f_adaptive_runge = 1`; §6.1) does not change this property either, because it applies
  only to edges whose discharge changed abruptly and does not update the advection term inside the stages.

### 6.3 Time centering

The time centering (`f_time_center = 1`) takes the advection term, and the edge depth that makes the flux of the
continuity equation, at the half step ahead, which removes the error proportional to the time step of §6.2 (the default
is 0, the form of §6.1). The half-step values are extrapolated from the present and the previous step (Figure 5 (c)).
$`A`$ is the advection term of an edge and $`h`$ the depth of a cell.

```math
A^{n+1/2} = A^{n} + \tfrac{1}{2}\left(A^{n} - A^{n-1}\right),
\qquad
h^{n+1/2} = \max\!\left(h^{n} + \tfrac{1}{2}\left(h^{n} - h^{n-1}\right),\ \tfrac{1}{2}\,h^{n}\right)
```

The formula for the advection term is the second-order Adams–Bashforth method[^durran10]. The extrapolation of the
depth, its lower bound (the depth at the end of the step is never negative, so the half-step depth is not below half
the present depth) and its use for the edge depth (the mean of the two cells and the upstream cap of `f_hcap_upwind`;
used for the flux and the friction term) are our own.

- Not extrapolated: the advection term of an edge whose two cells were dry at the present or the previous step (the
  term was not computed there; an edge that has just been wetted keeps the default form for one step), the depth of a
  dry cell, and the first step of a run.
- Unchanged: the pressure term, the diffusion term, the cap of the edge depth towards a dry bed, the discharges of
  levees and structures, and the provisional depths of the stages of the four-stage recomputation (developer.md §166).

In the linear analysis of a small-amplitude wave on a uniform current the parts of the rate of change of the amplitude
of first and second order in $`\Delta t`$ vanish (own derivation). Figure 6 and the table below give the wave heights of
runs with different time steps. The time-centered values change with the time step much less than the default form,
and come close to the values of the default form extrapolated to a time step of 0.

![Time step and wave height](../../figs/encgrid_dtwave_en.svg)

**Figure 6:** Time step and wave height (computed values). The default form (blue) changes in proportion to the time
step, and the time centering (orange) hardly changes. The open circles are the default form extrapolated to a time
step of 0. (a) The factor of the amplitude over 40 m of travel in the non-hydrostatic configurations of
[test/nhcurrent](../../../test/nhcurrent/en/README.md). (b) The crest height at 60 s of the solitary wave with
a/H = 0.28 in [test/nhsolitary](../../../test/nhsolitary/en/README.md) (relative to the initial height). (c) The height
at 90 s of the leading wave of the undular bore with a/H = 0.2 in [test/nhbore](../../../test/nhbore/en/README.md)
(relative to the step).

| Wave | default form, $`\Delta t`$ = 0.02 s | 0.01 s | 0.005 s | default form extrapolated to a time step of 0 | time-centered, 0.02 s | time-centered, 0.01 s |
|---|---:|---:|---:|---:|---:|---:|
| travelling with the current (factor of the amplitude) | 1.025 | 0.950 | — | 0.880 | 0.880 | 0.880 |
| travelling against the current (factor of the amplitude) | 0.459 | 0.555 | — | 0.671 | 0.671 | 0.672 |
| solitary wave (crest height / initial height) | 1.101 | 1.020 | 0.984 | 0.948 | 0.944 | 0.947 |
| undular bore (height of the leading wave / step) | 2.573 | 2.283 | 2.174 | 2.065 | 2.030 | 2.056 |

For the waves on a current the extrapolation uses the values at two time steps,
$`A(0) = A(\Delta t/2)^2/A(\Delta t)`$ (for a factor of the amplitude exponential in the time step); for the solitary
wave and the undular bore it is a straight line through the two finest time steps (a quadratic fitted to the three time
steps gives 0.951 and 2.089).

### 6.4 Notes on using the time centering

The largest Courant number at which the time centering is stable is lower than for the default form, and depends on
the Froude number and on how the edge depth is taken (Figure 7).

![Largest stable Courant number of the time centering](../../figs/encgrid_tcstab_en.svg)

**Figure 7:** Largest Courant number at which the time centering is stable, against the Froude number (values of a
linear analysis: one dimension, uniform flow, no friction, MUSCL advection; own). It is the limit below which the growth
of one step stays at $`1 + 10^{-6}`$ or less. With the upstream depth as the edge depth (`f_hcap_upwind = 2`) it does
not fall below 0.5, but with the mean of the two cells (`f_hcap_upwind = 0`) it falls below 0.5 in supercritical flow
with Froude numbers above 8. The default `f_hcap_upwind = 1` switches between the two edge by edge, so it is outside
this analysis.

Note the following when using the time centering.

- <strong>Keep the Courant number at 0.5 or less (§7).</strong> Beyond the limit the time centering becomes unstable
  much faster than the default form (with `f_hcap_upwind = 2`, a Froude number of 1 and a Courant number of 0.8, the
  amplification factor of one step is 1.44 against 1.05 for the default form). A single place with fast flow is
  enough to make the run unstable there.
  - The program counts the steps at whose start the largest Courant number of the domain (the same quantity as the Cn
    column on the screen) exceeds 0.5, and reports on the standard error output, in `WARNING` lines, the first such
    step once and, at the end of the run, the number of such steps and the largest value
    (`Courant number 0.581 exceeds 0.500 at t = 0.031 s`, `Courant number exceeded 0.500 in 256 steps (max 0.582)`).
    The run is not stopped. When the warning appears, reduce the time step.
  - The threshold of the warning is the single value 0.5 and does not look at the Froude number or at how the edge
    depth is taken, so under conditions whose limit is below 0.5 (fast supercritical flow with `f_hcap_upwind = 0`)
    the run can become unstable without the warning. With `f_check_cfl = 2` the Cn column excludes the wave speed, so
    the limit can be exceeded without the warning (a note is printed at start-up). In nested runs the steps are counted
    and reported grid by grid (the lines do not carry the number of the grid). The count is per run: a restarted run
    counts the steps after the restart.
  - In a run of a layer accelerating down a frictionless 30° slope (the bump configuration of
    [test/steepwave](../../../test/steepwave/en/README.md) extended to 12 s with 1.5 times the time step; Froude numbers
    of 9–12) the velocity diverges and the run stops 2.4–2.7 s (330–360 steps) after the Courant number
    exceeds 0.5 (with any of the three ways of taking the edge depth). The default form does not stop in the same run,
    but its result is useless: it carries waves two cells long, its crest has grown to twice the theory at a Courant
    number of 0.56, and at 0.75–0.81 the waves are 0.75–4.2 m high on a layer 1 m thick. With a time step for which
    the Courant number ends at 0.54 the time-centered run also reaches the end (developer.md §166.6). In supercritical
    flow with weak friction there is no margin at exactly 0.5, so aim at 0.4 or less and do not use
    `f_hcap_upwind = 0`.
  - Where friction is strong, no disturbance may appear even above 0.5. In the real-terrain flood of
    [test/chichibu](../../../test/chichibu/en/README.md) (roughness coefficient 0.15) the Courant number reaches 0.76 in
    cells of supercritical flow with Froude numbers of 4–5 (depths of 1.4–3.0 m, velocities of 17–25 m/s; at most
    18 cells exceed 0.5), yet the time-centered run gives almost the same result as the default form (the largest
    difference of the depth in the outputs every 10 minutes is 0.16 m or less, and once 0.74 m in a cell 8.8 m deep;
    developer.md §166.5). Do not rely on this: keep to 0.5 or less.
- <strong>The spatial error remains.</strong> The time centering removes the error proportional to the time step. Where
  this error of the default form (which makes waves travelling with the flow grow) has been cancelling the numerical
  diffusion of the advection and of the edge depth, the time-centered run looks farther from the theory on the same
  grid and time step. The height of the two crests into which a 1 cm bump on the layer of the slope above splits (bump
  of test/steepwave; Froude number 7.6 at 6 s) is 5.0 mm in theory; the default form gives 5.2, 4.0 and 3.7 mm with
  $`\Delta t`$ = 0.005, 0.0025 and 0.00125 s, changing with the time step, and the time centering gives 3.4 mm whatever
  the time step. With half the grid spacing the time centering gives 4.0 mm (the speed at which the crests separate
  is within ±2 % of the thin-layer formula in every run; developer.md §166.6).
- <strong>Bores are not improved.</strong> In [test/dambreak](../../../test/dambreak/en/README.md), with the time step
  of the regression, the difference from Stoker's solution changes from +1.23 % to −1.85 % in the position of the bore
  and from −1.45 % to +1.31 % in the middle depth: the sign reverses and a similar size remains (the spike at the
  front of the bore falls from 0.86 m to 0.31 m). At a discontinuity the extrapolation does not have second-order
  accuracy. For the position of bores and the spike, use the viscosity that acts only at their front (§6.5).
- `f_advection_scheme = 2` or `3` (the momentum-conserving advection term) and the dynamic wave
  (`f_govequation = 0`) are required. Other combinations stop at initialization. The legacy STG grid does not have it.
- The values of the previous step are saved in the restart files only when the flag is on. A restarted run agrees
  with an uninterrupted one ([Restart](restart.md)).
- It adds 2 arrays of the size of the cells and 1 array of the size of the edges (4 components), and one sweep over
  the cells and one over the edges per step. The computing time (1 thread) rises by 3.5 % in test/wave. In
  test/dambreak, in the non-hydrostatic test/nhwave and in test/chichibu (a catchment with wetting and drying), the
  rise is smaller than the scatter of the measurement (±1 to 3 %) and cannot be seen (developer.md §166.6).
- What has been checked:
  - Dependence on the time step: linear waves on a uniform current (test/nhcurrent, and the small hydrostatic hump of
    [test/timecenter](../../../test/timecenter/en/README.md)) and the wave heights of solitary waves (test/nhsolitary)
    and undular bores (test/nhbore).
  - Wetting and drying, restart and parallel runs: test/timecenter checks that a time-centered dam-break run with
    wetting and drying agrees with its reference, with a run saved and restarted on the way and with MPI runs, and
    that it conserves the water volume (it is not a comparison with an analytical solution).
  - Combinations with other features: checked only in that the 134 existing verification cases, run with the time
    centering (129 of them have a configuration that meets its conditions), end without runtime errors or divergence
    and pass their checks; their accuracy against the time step has not been checked.
  - Two checks did not pass, neither of them because of an instability (developer.md §166.5, §201.13): one check of
    test/steepwave (the crests become low and flat and their positions are picked wrongly from the rounded output) and
    one configuration of test/taupart (the sand that moved only during the start-up in the default form no longer moves,
    and the line that the check reads from the screen output is not written).

### 6.5 The spike at the front of a bore, and a viscosity that acts only there

**The spike at the front of a bore.** A [bore](coastal_waves.md#a4-bores-and-trains-of-waves) (a step in the depth that
travels while it stays steep) appears after a dam break, just after a levee breach, and where a tsunami goes up a river.
On a grid, the step becomes a ramp of 1 to 3 cells. If the ramp stays too steep, the depth in the first 1 to 3 cells
jumps above the water level behind it (Figure 8 (a)). Here this is called the **spike**. It is not a real wave but an error
made by the numerical method. The finite-difference method that is standard in tsunami computations shows the same thing:
where the front of the wave steepens, oscillations of a short period appear and make the tsunami look higher than it
is[^futagi23].

- **A finer grid does not lower it.** In trial computations of a bore with a jump of 1.3 m on cells of 20, 10 and 5 m, the
  spike was about 40 % of the jump on every grid. Only its width shrank in proportion to the cell size.
- **It goes straight into results that use the largest depth or the highest water level.** The water level behind the bore
  is hardly affected.

![The spike at the front of a bore, and a viscosity that acts only there](../../figs/encgrid_bore_en.svg)

**Figure 8:** The spike at the front of a bore, and a viscosity that acts only there (computed values; the bore that goes
up against a flow of 1.6 m/s in [test/borefront](../../../test/borefront/en/README.md), cells of 10 m). (a) Depth after
160 s. The symbols are cells and the dashed line is the Stoker solution. (b) Size of the viscosity that holds the flow.
The numerical viscosity of the advection term (orange) vanishes where the velocity is zero. Blue is the viscosity of
`f_bore_visc = 1` described below, which exists only at the front of the bore.

**Why the spike appears.** In a real steep bore, the eddies and the foam at the front take away momentum and energy. In a
computation on a grid, the viscosity that the error of the method produces (**numerical viscosity**) plays this part. The
spike rises when there is not enough of it at the front.

- Taking the advection term from the upstream side of the flow adds a numerical viscosity proportional to the speed of the
  flow ($`|u|\Delta x/2`$ for first-order upwind differences). When the bore goes up against a flow, the flow turns around
  at the front and the velocity is zero somewhere in between, so there is no viscosity there (Figure 8 (b)). This is common
  to the methods that take only the advection term from the upstream side[^herbin21].
- If the amount of water that passes between cells is computed from the mean of the two depths, the outflow from a deep
  cell to a shallow cell is underestimated, and water piles up just behind the front.

The first is the main cause for a bore that goes up against a flow, and the second for a bore that travels with the flow.
In trial computations that took the amount of water from the upstream depth, the spike fell from 38 % to 31 % of the jump
for the bore against a flow of 1.6 m/s, and from 56 % to 7 % for the bore with a flow of 2 m/s.

**Artificial viscosity.** This is a way to add the missing viscosity only where it is needed. It was devised in the 1940s
for the computation of shock waves and is still in use[^morgan21][^margolin22]. A quantity of the same form as a pressure
is added only where the flow is being compressed, with a size proportional to the square of the rate of compression. It is
small in smooth flow and large at the front of the step, so the step always spreads over a ramp of a few cells.

**The viscosity of ENCflow (`f_bore_visc = 1`).** The cells at the front of the bore receive a quantity $`Q`$ (m³/s²) of
the same form as a pressure, and its difference from the next cell pushes the flow on the edge (the default is 0, none).

```math
Q = h\,\nu\,(-\nabla\cdot\mathbf{u}),
\qquad
\nu = \min\!\left(c\,\Delta x\,\Delta y\,\frac{1}{h}\frac{\partial h}{\partial t},\ \nu_{\max}\right),
\qquad
\left.\frac{\partial u_n}{\partial t}\right|_{Q} = -\frac{Q_n - Q_c}{\bar h\,\Delta s_k}
```

$`c`$ is the coefficient `p_bore_visc`, $`\bar h`$ the mean of the two depths and $`\Delta s_k`$ the distance between the
cell centres. $`Q`$ is placed only in cells where **the depth is rising** ($`\partial h/\partial t > 0`$) **and the flow
is converging** ($`\nabla\cdot\mathbf{u} < 0`$). Choosing the cells by the product of the two is our own.

- **Its size is about that of the squared form of the artificial viscosity.** At the front of a bore, the relative rate of
  rise of the depth $`(\partial h/\partial t)/h`$ is about the same as the rate of convergence of the flow
  $`-\nabla\cdot\mathbf{u}`$.
- **It is zero in steady flow.** The product contains the rate of rise, so the viscosity does not act where the flow
  converges but the depth does not change, as in hydraulic jumps and confluences. The settled depth of a flow over a hump
  differs by only 0.3 mm with and without the viscosity (test/borefront).
- **It does not change the total momentum.** The flow is pushed by the difference of $`Q`$ between neighbouring cells, so
  the push and the push back cancel. The speed of the bore and the depth behind it keep their theoretical values.
- **Cells without it**: the cells of a front that advances over a dry bed (a cell with a neighbour whose depth is below
  `dd` and whose ground is lower than the water surface of the cell), the cells of the sea mask, and the cells whose depth
  is below `dd`. It is also left out in the first step of the computation, because the rate of rise is not known. The rules
  of §5.3 decide how the front over a dry bed advances.
- **The upper limit $`\nu_{\max}`$** is half of the viscosity that the explicit method can compute stably (our own). For
  square cells and the default $`p_d`$ it takes the following form with the Courant number $`C_n`$ (§7). It is lower for a
  longer time step and for a larger Courant number.

```math
\nu_{\max} = \frac{(1 - C_n^2)\,\Delta x^2}{4\,\Delta t}
```

**Do not combine it with the four-stage recomputation.** `f_adaptive_runge = 1`, which recomputes only the edges whose
discharge changed abruptly (§6.1), increases the momentum of a bore. Only the recomputed edges take the pressure from the depth
half a step ahead, so the push on the leading cells and the push back no longer balance. Bores that travel into still
water or against a flow then run 2 to 4 % faster than the solution (table below). If the two are combined, a line at the
start of the run recommends the default 0.

| Flow of the water ahead of the bore | Quantity | Default | With the viscosity | Four-stage recomputation |
|---|---|---:|---:|---:|
| Against it at 1.6 m/s | spike (% of the jump) | 38 | 4.5 | 41 |
| | error of the front position (m) | +0.3 | +0.6 | +23.2 |
| Still | spike (% of the jump) | 44 | 6.1 | 36 |
| | error of the front position (m) | −4.1 | +0.1 | +47.7 |
| With it at 2 m/s | spike (% of the jump) | 56 | 9.1 | 53 |
| | error of the front position (m) | −7.4 | −1.1 | 0.0 |
| With it at 4 m/s | spike (% of the jump) | 81 | 13.7 | 71 |
| | error of the front position (m) | −13.3 | −2.6 | −0.5 |

These are the values of test/borefront (a jump of 1.29 m, cells of 10 m, a time step of 0.5 s). The error of the position
is the difference from the solution after 160 s (positive when the bore is ahead). In that time the bore travels 1,129 m
relative to the water ahead. In a flow in the direction of the bore the position with the four-stage recomputation agrees
with the solution only because the part that the recomputation speeds up and the part that the spike slows down cancel.

**How to use it.**

```
&list_enc
  f_bore_visc = 1                ! viscosity that acts only at the front of bores (f_adaptive_runge stays at its default 0)
/
```

- **Runs that use it**: runs in which a bore travels over water and the largest depth, the highest water level or the
  arrival of the bore is read, such as a tsunami going up a river, the reach downstream just after a dam break or a levee
  breach, and the sudden operation of a gate. In the example
  [estuary_compound](../../../examples/estuary_compound/en/README.md), for the tsunami that goes up a river in flood, the
  highest water level 2 to 5 km upstream fell by 0.45 to 0.59 m and agreed with another numerical method within 0.05 m.
- **Runs that do not need it**: runs in which the depth changes smoothly, such as river floods, inundation, overland flow
  and tides. There is hardly a place where it acts, and without bores there is nothing to gain.
- **For a bore oblique to the grid**, also use `f_advection_diagonal = 1`
  ([Advection schemes](advection.md#81-values-chosen-for-a-purpose) §8.1). For the strong bores of
  [test/obliquebore](../../../test/obliquebore/en/README.md), the error in the speed, which depends on the direction, goes
  from −6.6 to +0.2 % with the defaults to −2.4 to +0.4 % with this viscosity, and to −0.5 to 0.0 % when
  `f_advection_diagonal = 1` is used as well (trial computations).
- **To lower the spike further**, use a shorter time step (with a flow of 4 m/s in the direction of the bore, half the time
  step lowers it from 13.7 % to 8.9 %) or, for bores over water, combine it with `f_hcap_upwind = 2` or
  `f_time_center = 1`. The 6.1 % of the bore into still water becomes 0.9 % (trial computation) and 2.4 %. Use the time
  centering at a Courant number of 0.5 or less (§6.4).
- **Leave the coefficient `p_bore_visc` at its default 2.** With 1, about twice the spike remains (10 to 16 %). With 4 it is
  about half (2 to 5 %), but the front spreads over 3.4 cells and smooth waves are damped more as well (trial computations
  with flows of −1.6 to +2 m/s).
- **Conditions**: `f_advection_scheme = 2` or `3`, and the dynamic wave (`f_govequation = 0`). Other combinations stop at
  the start. The legacy STG grid does not have it. It adds 2 arrays with one value per cell, and 1 %
  to the computing time in the configuration of test/chichibu.
- **Restart**: the depth of the previous step is saved in the restart files, so a restarted run agrees with an
  uninterrupted one ([Restart](restart.md)). When a run saved without the viscosity is restarted with it, the viscosity is
  left out of the first step only.

**Limitations.**

- **A spike of 4 to 14 % of the jump remains.** It is higher when the flow is faster in the direction of the bore and when
  the time step is longer.
- **The front spreads over 2.4 to 2.9 cells** (between the places where the depth reaches 10 % and 90 % of the jump; 1.1 to
  1.7 cells without the viscosity).
- **On a coarse grid, short waves are damped more than they should be.** A standing wave with an amplitude of 5 % of the
  depth loses 3.6, 1.0 and 0.3 % in 4 periods when one wavelength has 20, 40 and 80 cells (test/borefront, and trial
  computations that change its grid). The formula of the estimate is in the README of test/borefront. In a flood of a
  mountain catchment (trial computation with the configuration of test/chichibu), the peak discharge at the four sections
  fell by 1 to 2 %.
- **The position of a front that spreads over a dry bed can change as well** (a dam break onto a bed without
  friction; trial computations with the configuration of [test/dryfront](../../../test/dryfront/en/README.md)). With
  `f_front_velocity = 1` (§5.3), for a front that spreads in a
  circle the difference in radius between the directions grows from 6.0 to 9.0 % of the distance travelled.
- **The longest usable time step hardly changes.** In a fast flow that spreads over a dry bed, the advection term in the
  very thin water behind the front sets the limit of the time step, with or without the viscosity. In trial computations
  with four configurations of [test/gateflow](../../../test/gateflow/en/README.md), the longest time step that ran without
  stopping was 0.95 to 1.2 times that of the defaults. If a run that has little margin with the defaults stops once the
  viscosity is on, use a shorter time step.
- **The waves that line up at the front of a real weak bore are not represented.** When the Froude number of the bore is
  below about 1.3, the front of a real bore splits into several waves, and the first one stands above the water level
  behind. These waves need a computation with dispersion ([Non-hydrostatic correction](nonhydrostatic.md) §2, §8).

## 7. Courant number and time step

The **Cn column** on the screen is the maximum over the cells of

```math
C_n = \frac{|\mathbf{V}| + \sqrt{g h}}{\min(\Delta x, \Delta y)}\,\Delta t
```

(with `f_check_cfl = 2` the advective Courant number without the wave
speed $`\sqrt{gh}`$). The stability condition $`C_n \le 1`$ of explicit
schemes[^cfl] is a necessary condition; in computations with wet/dry
fronts, bores and steep slopes choose dt so that $`C_n \le 0.5`$ (the
default `f_check_cfl = 1` stops the run at $`C_n > 1`$). With the time
centering (`f_time_center = 1`) keep $`C_n \le 0.5`$ in every computation (if any
step exceeds 0.5, a warning is written to the standard error output; §6.4). The diagonal
distance $`\Delta r`$ is longer than the axis distance, so the axes decide
the stability. With the diffusion term there is the separate condition
$`\nu \le \Delta x^2/(2.83\,\Delta t)`$ ([Diffusion term](diffusion.md) §4).
For the basics of the Courant number and the procedure for estimating dt see
[Courant number and how to choose the time step](courant.md); for the design
decisions behind the fixed step and the mainly explicit method see the
[time-step design policy](timestep_policy.md).

## 8. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default). The entries here are the numerical constants of
&list_sysparam; the method flags of &list_enc are in §10, and the basis of the flags of advection,
diffusion and the non-hydrostatic correction is on the pages [Advection](advection.md),
[Diffusion](diffusion.md) and [Non-hydrostatic correction](nonhydrostatic.md).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| dd | 0.001 m | threshold depth; an edge with both cells below it carries no flux; depth left by the ex_flux reduction | **numerical** 1 mm is empirical. Larger values stop thin fronts and increase the outflow reduction; smaller values compute more thin tongues, raising the cost and the sensitivity to friction |
| dv | 0.001 m | lower bound of the depth $`h_f`$ in the friction term | **numerical** bounds the divergence of $`h^{-4/3}`$. Keep it comparable to dd |
| vv | 0.01 m/s | lower bound of the velocity in the friction term | **numerical** a small value that keeps the friction of water at rest from being 0. By default the formula of §6.1 limits the acceleration in the first step of motion (with `f_adaptive_runge = 1`, this lower bound alone does) |
| gg | 9.8 m/s² | gravitational acceleration | **customary value** rounded standard gravity 9.80665 |
| cm / cd / kk | 2.0 / 1.0 / 1.0 | added-mass coefficient, drag coefficient of a single building and correction of the drag coefficient of the group (§5.2; kk = 1 is no correction) | **empirical** placeholders within published ranges; calibrate with the roughness for urban inundation |

**Where to look when revising the defaults**

- Revisit dd, dv and vv against the grid spacing and the depth scale of
  the problem. For thin hillslope sheet flow (millimetres) keep dd at
  1 mm; for coastal inundation of metres, raising it to a few mm–1 cm
  changes little and makes the run cheaper. After a change, check the
  sensitivity on a simple case such as [test/wave](../../../test/wave/en/README.md).
- For the building coefficients cm, cd and kk, experimental and numerical
  studies of building-cluster resistance report added mass 1–2 and drag
  1–2. Move them together with the roughness while comparing with
  observed urban inundation (the direction of the group correction kk, and the
  meaning of cm, the basis of its default and the flows where it matters, are in §5.2).

**Fast friction (`f_friction_fastmath` of &list_enc).** The evaluation of $`h^{-4/3}`$
is replaced by a table equally spaced in $`\log h`$ between $`d_d`$ and 30 m
(256, 128, 64, 32 and 16 points for levels 1 to 5), piecewise linear in
each interval (split at its midpoint). Level 0 (default) is the exact
power; the maximum relative error of the table in $`h^{-4/3}`$ is
$`2\times10^{-4}`$, $`3\times10^{-3}`$ and 6% for levels 1, 3 and 5. The
references of the regression tests are made with level 0, so compare with
the same level.

## 9. STG grid (legacy)

`f_gridsystem = 1` is a four-neighbour staggered grid with the depth at
the cell centres and the $`x`$ and $`y`$ fluxes per unit width on the
east/west and north/south faces, the classical finite-difference
arrangement[^iwasa80]. It is kept for comparison with the ENC grid and does
not support restart, sub-grid channels, internal structures, the
non-hydrostatic correction or the newer advection schemes. The following
settings stop the run at initialization, so that it does not silently compute
something different.

- The domain mask (when `f_masktype > 0` leaves cells outside the domain): STG decides where to compute from the land
  cells of the sea mask (`fn_sw`) and never reads the domain mask (without the stop it would compute outside the mask).
- Seawalls and ponds: STG has neither the crest of a seawall nor the storage of a pond (without the stop it would
  compute as if there were no seawall or pond).
- The ENC settings file (`fn_enc`; the `&list_enc` that selects the non-hydrostatic correction and the advection
  schemes): STG never reads `&list_enc` (without the stop the settings would have no effect).
- The channel settings file (`fn_channel`; the levee, the channel width, the cross-section shape, the breach and the
  channel advection term): the STG computation reads none of them (without the stop the settings would have no effect).
- Two or more MPI processes: STG does not exchange halos between bands (without the stop it would lose water at the
  band boundaries).

[test/stg](../../../test/stg/en/README.md) checks the operation without a mask
on one process (the conservation of the continuity equation) and that these
settings stop the run.

The drag of buildings (§5.2) has the coefficient $`k\,C_D`$ in STG, twice the
$`k\,C_D/2`$ of ENC. With the same `cd`, `kk` and `fn_bb`, the building drag is
twice as large in STG (multiplying the pressure and friction terms by $`g_v`$ and
using $`\lambda_m`$ for the inertia are the same as in ENC). STG keeps its formula for
compatibility (for the difference from earlier versions of STG caused by the change of
the default of `kk`, see §12). The continuity equation of STG does not multiply the
edge flux by a porosity (the form with the passage ratio $`\phi_k`$ of §3 set to 1).

## 10. Parameters

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| p_diagratio | 2/(2+√2) | share $`p_d`$ of the passage width given to the diagonal edges (§2) | **method** the choice that makes the eight widths equal (the conveyance of a one-cell-wide channel without reassignment does not depend on direction, and the gravity-wave time-step limit is in its largest range); the isotropy of the error is best at 1/3, and the trade-offs between criteria are in [choosing the diagonal share d](diagratio.md); 0 gives a four-neighbour grid; the value must be at least 0 and less than 1 (1 would leave the edges along the grid axes without width, and the run stops at start-up) |
| f_gravity_correction | 2 | steep-slope correction (§5.1). 0: none, 1: effective gravity $`g\cos^2\theta`$, 2: 1 plus friction and sediment shear from the slope-parallel speed and the bed-normal depth, 3: 2 plus a variable gravity $`g'`$ in the water-surface gradient term (experimental; [Steep-slope gravity correction](steep_slope.md) §2.6) | **literature value** Ni et al.[^ni19]; uniform flow of 2 from Chow[^chow59] and Van Emelen et al.[^ve14]; $`g'`$ of 3 from Yuan et al. (2016); no effect on gentle slopes |
| f_exflux_reduction | 1 | suppression of excessive outflow (§5.3) | **method** prevents negative depths at dry-bed fronts; keep on with dry beds |
| f_front_velocity | 0 | velocity of the edges of a front advancing onto a dry bed (§5.3). 1: while the water of the wet cell heads to the dry side, start from the velocity of that cell projected onto the edge direction | **method** a simplification of our own; reduces the lag of the front and its dependence on the grid direction (a lag remains and shrinks in proportion to the time step); needs advection scheme 2 or 3 and the dynamic wave, and cannot be used with `f_dry_head_cap = 2` |
| f_hcap_upwind | 1 | upwind cap of the edge depth (§3) | **method** 1: mean capped by the upwind depth. 2: the upwind depth itself = continuity of the conservative scheme[^sd03]; use 2 with bores and breaking, and 0 (the two-sided mean) for non-breaking dispersive waves with the non-hydrostatic correction. 3: as 1, relaxed on deeply submerged slopes (original to ENCflow; use together with `f_dry_head_cap = 5`; [The cap on the edge depth toward higher ground](dry_head_cap.md) §4.2) |
| f_friction_fastmath | 0 | table approximation of the friction (§8) | **numerical** 0: exact; the regression tests use 0 |
| f_adaptive_runge | 0 | adaptive Runge-Kutta (§6.1). 0: not used (the friction is solved with a formula that also counts the change of the velocity within the step), 1: recompute in four stages only the edges whose discharge changed abruptly (semi-implicit friction) | **method** the friction formula of 0 is our own. 1 is a four-stage RK[^jst81]; it makes bores faster, and thin flow on steep slopes can stall with a long time step, so use it only to reproduce the results of earlier versions |
| p_adprunge_thresh | 1.5 | threshold $`\theta`$ of the recomputation (§6.1; used only with `f_adaptive_runge = 1`) | **empirical** checked in tutorials/wave Step 2; 1.1 or more |
| f_time_center | 0 | time centering (§6.3). 1: the advection term and the edge depths of the continuity equation at the half step ahead | **method** the advection term by the second-order Adams–Bashforth method[^durran10], the extrapolation of the depth is our own. Removes the change of the amplitude proportional to the time step of waves on a current and of large waves. Use at a Courant number of 0.5 or less (a warning is given above it). Bores are not improved |
| f_bore_visc | 0 | viscosity that acts only at the front of bores (§6.5). 1: placed in the cells where the depth is rising and the flow is converging. Needs advection scheme 2 or 3 and the dynamic wave | **method** the idea of the artificial viscosity of shock computations[^margolin22]. The choice of where it acts and the upper limit are our own |
| p_bore_visc | 2 | its coefficient $`c`$ (a larger value gives a lower spike and a wider front; positive) | **empirical** from trial computations that compared 1 to 4 (§6.5). The same as a coefficient often used for the artificial viscosity |
| f_check_cfl | 1 | monitoring of the Courant number (§7) | **method** 0: monitoring only; 1: stop at $`C_n > 1`$; 2: the same check with the advective Courant number without the wave speed (the Cn column is also the advective one) |
| dd, dv, vv, gg, cm, cd, kk | §8 | numerical constants (&list_sysparam) | **numerical** table of §8 |

The parameters of the advection term, the diffusion term and the
non-hydrostatic correction are in the tables of their own pages.

## 11. Verification cases

| Case | Content | Point |
|---|---|---|
| [tutorials/wave](../../../tutorials/wave/en/README.md) | waves in a tank (Steps 1-2) | effect of dt and of the threshold $`\theta`$; reading the Runge and Cn columns |
| [test/fricstep](../../../test/fricstep/en/README.md) | start of flow and thin flow on a uniform slope, and rain on a steep slope | the friction formula (§6.1) follows the exact solution from rest, from a flow up the slope and from a flow that is too fast, and does not overshoot with a long time step |
| [test/wave](../../../test/wave/en/README.md) | basic regression case | bit reproduction of the default settings (np = 1, 2, 4) |
| [test/dambreak](../../../test/dambreak/en/README.md) | Stoker's dam-break solution | bore position and intermediate depth within 1.5 % of the analytical solution at the time step of the regression (they change with the time step; §6.4) |
| [test/obliquebore](../../../test/obliquebore/en/README.md) | bores travelling at 0 to 45° to a grid axis, and an oblique hydraulic jump | with the default the speed of the bore varies with the direction (by 2.0 to 7.1 %); with `f_advection_diagonal = 1` of the advection term it varies by 0.3 to 1.5 % ([advection schemes](advection.md#81-values-chosen-for-a-purpose) §8.1) |
| [test/dryfront](../../../test/dryfront/en/README.md) | dam break on a dry flat bed (Ritter's solution) and a spreading cylinder of water | with `f_front_velocity = 1` the depth distribution and the centroid are within 3 % of the theory, and the front does not depend on direction; size of the front lag (30 % with the default 0) (§5.3) |
| [test/chichibu](../../../test/chichibu/en/README.md) | flood on real terrain | grid convergence and MPI agreement of the default settings |
| [test/diffusion](../../../test/diffusion/en/README.md) | Gaussian jet | size of the smoothing $`(p_d/4)\Delta^2 u''`$ of the velocity reconstruction (§4) and the consistency of the initial flux (§6.1) |
| [test/nhwave](../../../test/nhwave/en/README.md) | standing waves in a closed tank | numerical dispersion of the hydrostatic ENC below 1% |
| [test/nhcurrent](../../../test/nhcurrent/en/README.md) | linear waves on a uniform current | the change of the amplitude proportional to the time step matches the linear analysis, and disappears with the time centering (`f_time_center = 1`) (§6.2, §6.3) |
| [test/timecenter](../../../test/timecenter/en/README.md) | a dam break with the time centering on, and a small hump on a uniform current | the run with wetting and drying agrees with its reference, with a restarted run and with MPI runs; the crest height does not depend on the time step; a Courant number above 0.5 gives the warning (§6.3, §6.4) |
| [test/borefront](../../../test/borefront/en/README.md) | bores carried by a uniform flow, a steady flow over a hump, a small standing wave | with `f_bore_visc = 1` the spike is 4 to 14 % of the jump (33 to 81 % without), and the front is within 0.3 cells of the solution after 160 s. The steady depth does not change (§6.5) |
| [test/bldgdrag](../../../test/bldgdrag/en/README.md) | uniform flow in a channel with buildings | depth and velocity of the uniform flow including the building drag match the theoretical values (§5.2) |

## 12. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the terms covered by this supplement are listed (newest first). The
development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2027-01-02 | the default of `f_adaptive_runge` from 1 to 0 (§6.1). The friction of 0 is solved with a formula that also counts the change of the velocity within the step | almost every run other than steady flow. Floods change little (in trial computations of a flood on real terrain, the peak discharge changed by about 0.1 %). For a bore advancing into still water, the position after 1,129 m of travel changes from 48 m ahead of the solution to 4 m behind it, and the spike at the front becomes higher, from 36 % to 44 % of the jump. Thin flow on steep slopes no longer stalls with a long time step. Writing `f_adaptive_runge = 1` reproduces the earlier results (except runs that use `inflow_dist` = 1 or 2; [Hydraulic structures](hydraulics.md) §8). Runs that already wrote 0 change by the friction formula alone | §283.25 |
| 2026-11-29 | the default of `kk` of the building drag from 0.5 to 1 (no correction) (§5.2) | the default building drag of runs with `fn_gv` and `fn_bb` doubles in both ENC and STG. Earlier STG results are reproduced with `kk = 0.5` | §148.1 |
| 2026-11-28 | the edge flux is multiplied by the passage ratio $`\phi_k`$ (the harmonic mean of the porosities on the two sides) (§3; 1 before) | ENC runs with `fn_gv`. A porous cell passed the same amount of water at the same velocity as ground without buildings | §148 |
| 2026-11-12 | the depth is removed from the coefficient of the building drag term (correction of a dimensional error) (§5.2) | ENC runs with `fn_gv` and `fn_bb`. Before, the drag was multiplied by the depth in metres, so it was weaker below 1 m depth and stronger above (in uniform flow with slope 0.002, porosity 0.7 and building size 10 m, the depth for q = 3 m²/s was 5.01 m; now 2.48 m). In deep, fast flows the velocity and the fluid force came out small (in a trial run of tsunami_town with a building size of 10 m added, the mean of the maximum hV² of building cells was 2.14 m³/s²; now 3.80 m³/s²) | §107 |
| 2026-11-05 | the default of `f_gravity_correction` from 1 to 2 (§5.1) | friction and sediment shear on steep slopes. The vertical depth of uniform flow is 1.21 times larger on a 30° slope. No change on gentle slopes | §93 |
| 2026-11-04 | the slope in the effective gravity $`g_e`$ from the difference normal to the edge alone to the field gradient including the tangential component (§5.1) | steep slopes with `f_gravity_correction` of 1 or more. $`g_e`$ came out large on edges oblique to the slope (up to +16 % at a slope of 0.4) | §91 |
| 2026-10-12 | the initialisation builds the flux of the previous step $`q = u_n h_e`$ together with the edge velocity (§6.1) | the first step of runs that start with a velocity. The adaptive Runge-Kutta scheme recomputed nearly all edges with a velocity, and a one-time deceleration entered | §7 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
[^iwasa80]: Iwasa, Y., Inoue, K. and Mizutori, M. (1980): A study on the numerical analysis of the hydraulics of inundation flows (title translated; in Japanese). *Annuals of the Disaster Prevention Research Institute, Kyoto University*, 23 B-2, 305–317. (cell-centred depth / face-flux arrangement and the semi-implicit friction)
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (conservative staggered scheme; upwind depth in the continuity equation)
[^morison50]: Morison, J. R., O'Brien, M. P., Johnson, J. W. and Schaaf, S. A. (1950): The force exerted by surface waves on piles. *Petroleum Transactions, AIME*, 189, 149–154. (the force on piles written with an inertia coefficient $`C_M`$ and a drag coefficient)
[^newman77]: Newman, J. N. (1977): *Marine Hydrodynamics*. MIT Press, Cambridge, MA. (the added mass of a circular cylinder in potential flow equals the displaced mass, $`C_a = 1`$)
[^sanders08]: Sanders, B. F., Schubert, J. E. and Gallegos, H. A. (2008): Integral formulation of shallow-water equations with anisotropic porosity for urban flood modeling. *J. Hydrol.*, 362, 19–38. doi:10.1016/j.jhydrol.2008.08.009
[^ni19]: Ni, Y., Cao, Z. and Liu, Q. (2019): Mathematical modeling of shallow-water flows on steep slopes. *J. Hydrol. Hydromech.*, 67(3), 252–259. doi:10.2478/johh-2019-0012. (effective gravity $`g\cos^2\theta`$ on steep slopes)
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (uniform flow in steep channels: Manning law with the bed-normal depth and the sine of the slope)
[^ve14]: Van Emelen, S., Zech, Y. and Soares-Frazão, S. (2014): Limitations of the shallow water assumptions for problems involving steep slopes: Application to a dike overtopping test case. In: Schleiss et al. (Eds.), *River Flow 2014*, Taylor & Francis, London, 1669–1677. (classical and modified shallow water equations in slope and horizontal coordinates compared; uniform flow differs above 10°)
[^jst81]: Jameson, A., Schmidt, W. and Turkel, E. (1981): Numerical solution of the Euler equations by finite volume methods using Runge–Kutta time stepping schemes. AIAA Paper 81-1259. (four-stage low-storage Runge–Kutta with coefficients 1/4, 1/3, 1/2, 1)
[^cfl]: Courant, R., Friedrichs, K. and Lewy, H. (1928): Über die partiellen Differenzengleichungen der mathematischen Physik. *Math. Ann.*, 100, 32–74.
[^durran10]: Durran, D. R. (2010): *Numerical Methods for Fluid Dynamics: With Applications to Geophysics*, 2nd ed. Springer, New York. (the second-order Adams–Bashforth method and its stability)
[^futagi23]: Futagi, K., Koba, M. and Yuhi, M. (2023): Characteristics and influence of the numerical instability on finite-difference analysis of tsunamis based on nonlinear shallow water theory. *Japanese Journal of JSCE* (in Japanese), 79(18), 23-18012. doi:10.2208/jscejj.23-18012. (the numerical viscosity of the standard finite-difference method is proportional to the speed of the flow, and oscillations of a short period appear when the front of the wave steepens)
[^herbin21]: Herbin, R., Latché, J.-C., Nasseri, Y. and Therme, N. (2021): A consistent quasi-second order staggered scheme for the two-dimensional shallow water equations. arXiv:2111.09726. (the numerical diffusion is set by the velocity of the water and does not arise where the water is at rest; a term that suppresses the oscillations that appear there)
[^morgan21]: Morgan, N. R. and Archer, B. J. (2021): On the origins of Lagrangian hydrodynamic methods. arXiv:2103.06249. (the origin of the idea of artificial viscosity and of the form proportional to the square of the rate of compression, and the practice of turning it off where the flow expands. The paper that published it in 1950, von Neumann and Richtmyer, *J. Appl. Phys.*, 21, 232–237, has not been checked)
[^margolin22]: Margolin, L. G. and Lloyd-Ronning, N. M. (2022): Artificial viscosity — then and now. arXiv:2202.11084. (review of artificial viscosity: coefficients in common use and the width over which a shock spreads)
