# Sediment transport, hillslope and long-term processes (supplement to the sediment chapter)

> English mirror of docs/users_guide/sediment.md. The Japanese file is the master copy.

[Back to the sediment chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | Primers: [river sediment](river_sediment.md), [bars and banks](river_banks.md), [coasts and river mouths](coastal_sediment.md), [slopes and long times](landscape.md)

This page gives the equations and the basis of the default values for the
processes of the [sediment and landform chapter](geomorph.md) that move
sediment with the flow or shape hillslopes over long times: hillslope
creep, bedload (including wave-driven longshore transport), suspended sediment, hillslope
erosion, dry-slope erosion (including rockfall and talus), bedrock weathering and uplift, and the
acceleration of morphological time.
Debris flows, slope failure and the moving bed layer are in
[Debris flow, slope failure and moving bed layer](massflow.md). The
implementation is in `src/m_geomorph*.f90` (one submodule per process).
Explanatory figures and graphs of the equations are mostly in the sections of the chapter (each section links to the
chapter's figures); this page has the figures of the bed update by bed load, the transport formulas and the
equilibrium concentration, the ratio of the effective shear stress, the layers and the hiding function of mixed grain
sizes, and the adaptation length of suspended sediment.

**Contents**

1. [Common framework](#1-common-framework)
2. [Hillslope creep (f_creep)](#2-hillslope-creep-f_creep)
3. [Bedload (f_fluvial)](#3-bedload-f_fluvial)
4. [Suspended sediment (f_suspend)](#4-suspended-sediment-f_suspend)
5. [Hillslope erosion (f_wash)](#5-hillslope-erosion-f_wash)
6. [Dry-slope erosion (f_splash)](#6-dry-slope-erosion-f_splash)
7. [Bedrock weathering and uplift (f_wthr / f_uplift)](#7-bedrock-weathering-and-uplift-f_wthr--f_uplift)
8. [Parameters and the basis of their defaults](#8-parameters-and-the-basis-of-their-defaults)
9. [Verification cases](#9-verification-cases)
10. [Changes that altered results (for comparing with earlier versions)](#10-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Common framework

**State variables.** The bed elevation $`z`$, the thickness of the erodible
soil layer $`s_d`$ (`sd`; the base $`z - s_d`$ is the bedrock surface) and
the sediment in the water column expressed as a column thickness of solid
volume, $`h_s`$ (`hs`). When the bed moves by $`\Delta z`$, $`s_d`$ moves by
the same $`\Delta z`$ (**co-moving update**), so the bedrock surface never
moves by erosion or deposition. With `morfac` = 1 the processes that move sediment (bed load, suspended load,
hillslope erosion, creep) keep the total solid $`\sum h_s + (1-\lambda)\sum(z - z_0)`$ to machine precision
(apart from what crosses open boundaries and sea cells; $`\lambda`$ is the bed porosity `fluv_porosity`). With
`morfac` > 1 it is not kept, because the exchange of suspended load and hillslope erosion accelerates only the bed
side (see "Acceleration of morphological time" below). The figure of the update of the state variables and of where
the sediment goes is at [the start of the chapter](geomorph.md).

**Cells with a building porosity (fn_gv).** The water depth $`h`$ and the sediment in the flow $`h_s`$ are
columns in the voids between the buildings (thicknesses per unit void area), so the volumes in a cell are
$`h\,g_v A`$ and $`h_s\,g_v A`$ ([ENC grid](encgrid.md) §3). The ground elevation $`z`$ and the soil depth
$`s_d`$ are treated as cell means. The edge discharge of bed load (including the wave-driven longshore transport)
is multiplied by the same edge passage ratio $`\phi_k`$ as the water (the harmonic mean of the porosities of the
two cells; the own cell's porosity on free-outflow faces of the grid frame). An exchange between the flow and the
bed (entrainment and settling of suspended load, slope erosion, erosion and deposition of debris flow, hand-over to
the moving bottom layer, settling into the paddy tanks) moves the ground by the thickness obtained by spreading the
moved solids $`\Delta h_s\,g_v A`$ over the whole cell, including under the buildings:
$`\Delta z = -\mathrm{morfac}\,g_v\,\Delta h_s/(1-\lambda)`$. Conversely, a soil layer that enters the flow by
a landslide or an instantaneous fluidisation becomes a column $`1/g_v`$ times its cell-mean thickness. In this way
the total solids $`\sum h_s g_v + (1-\lambda)\sum(z - z_0)`$ are kept (with `morfac` = 1;
[test/gvsed](../../../test/gvsed/en/README.md)). This is a simplification in which the ground under the
buildings is eroded and buried at the same height as the voids (a choice of ENCflow); buildings being buried or
undermined, and the resulting damage, are not represented. Creep, dry slope erosion, bank erosion, rockfall,
bedrock incision and weathering do not see the buildings. The pore-water exchange of debris flow coupled with
the groundwater model (`f_dbwet = 2`, `3`) exchanges with the subsurface storage (per unit cell area) through the
cell-mean change of the bed, and the surface side uses the same volume-matching conversion as the exchange
between the groundwater model and the surface ([groundwater](gwflow.md)). Unless the bed load is multiplied by the
passage ratio and the bed side of an exchange by $`g_v`$, the total solids are not conserved in house cells
(developer.md §148.4; differences from earlier versions in [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)).

**Acceleration of morphological time (MORFAC).** The landform is updated
every $`n = \mathrm{NINT}(\texttt{dt\_geomorph}/\Delta t)`$ steps and the
processes receive the effective time step

```math
\Delta t_s = n\,\Delta t\,\cdot\,\texttt{morfac}
```

while the hydraulic clock is not accelerated. This is the MORFAC method
standard in coastal and river morphodynamics[^roelvink06]: one run
represents `morfac` repetitions of the same hydraulic event. All processes
share one `morfac` (different factors per process would break the
simultaneity of hillslope supply and channel deposition); the suspended
load and the hillslope erosion evaluate the exchange with the water column
with the unaccelerated $`\Delta t_w = n\Delta t`$ and apply `morfac` to the
bed side only. The figure of the update times and of where the acceleration applies is in
[run control in the chapter](geomorph.md#run-control-common-to-all-processes).

**Dimensionless shear stress.** Bedload, suspended load and hillslope
erosion share the bed shear stress closed with the Manning law,
$`\tau = \rho g n^2 |\mathbf{V}|^2/h^{1/3}`$, made dimensionless with the
grain size $`d`$ and the submerged specific gravity $`s`$ (`fluv_sgrav`,
default 1.65):

```math
\tau_* = \frac{\tau}{\rho\, s\, g\, d} = \frac{n^2 |\mathbf{V}|^2}{s\, d\, h^{1/3}}
```

(gravity cancels). The critical value $`\tau_{*c}`$ = 0.05 is the
representative value of the Shields curve[^shields36] for coarse sand to
gravel.

With `f_gravity_correction = 2` (the default of &list_enc; [ENC grid](encgrid.md) §5) the
dimensionless shear stress is evaluated from the slope-parallel speed
$`|\mathbf V_s| = |\mathbf V|\sqrt{1 + (\hat{\mathbf V}\cdot\nabla z)^2}`$ and the bed-normal
depth $`h\cos\theta`$, $`\tau_* = n^2 |\mathbf V_s|^2/(s\, d\, (h\cos\theta)^{1/3})`$ (bedload,
suspended load, hillslope erosion, bedrock incision and bank erosion; the same
bed shear stress as the friction of the momentum equation, and
$`\tau = \rho g\, h\cos\theta\,\sin\theta`$ in uniform flow on a slope). `f_gravity_correction = 1` keeps the
horizontal velocity and the vertical depth, which over-estimates the
shear stress of uniform flow on a 30° slope by a factor of 1.11 for the same
discharge (the difference for which Van Emelen et al. 2014 found the bed-normal
depth necessary above 10°; developer.md §93; the change of the default is in the table of
[steep-slope gravity correction](steep_slope.md) §8).

**Boundary with the sea mask.** The terrain is not updated on the sea
cells of the sea mask (fn_sw), and bedload, creep and the moving bed layer
do not cross the edges against sea cells (a wall). Suspended sediment and
the solid fraction of debris flows disappear outside the system once they
leave into a sea cell (inflow from the sea is clear water). Represent any
area where the sea bottom must be solved as ordinary cells + an initial
water level rather than with the sea mask ("The sea mask and the fate of
sediment" in [Sediment and landform change](geomorph.md)).

## 2. Hillslope creep (f_creep)

```math
\frac{\partial z}{\partial t} = D\,\nabla^2 z,
\qquad
D\,\Delta t_s\left(\frac{1}{\Delta x^2} + \frac{1}{\Delta y^2}\right) \le \frac{1}{2}
```

The classical linear-diffusion model of soil creep[^culling60], solved
explicitly with conservative edge fluxes (by default on the 8-neighbour
9-point stencil below). The inequality is the explicit stability condition
of the four-neighbour five-point Laplacian (the condition of the 9-point
stencil is given below), checked at initialisation. Only $`z`$ is updated and $`s_d`$ is left unchanged (this is
not a model that transports a soil layer of finite thickness), so creep
acts even where $`s_d = 0`$ and moves the soil base too. The default
$`D`$ = 0.005 m²/yr (the input is in m²/s: 1.6e-10) is the middle of the published range of hillslope
diffusivities, 0.001 to 0.05 m²/yr[^fernandes97]. It is a quantity of
morphological time, to be read together with `morfac`. The figure of the depth-dependent coefficient and the
stability condition is in [hillslope creep in the chapter](geomorph.md#hillslope-creep-f_creep).
Verification: [test/creep](../../../test/creep/en/README.md) (the diffusion of a Gaussian hill compared with the
analytical solution, maximum error 2.0e-4 m; a run with `morfac` = 2 over half the time also agrees with the
analytical solution to 1.0e-4 m).

**8-neighbour 9-point stencil (`creep_diagratio`, default 1/3)**: the 5-point Laplacian
(`creep_diagratio = 0`) is
biased by the grid direction at short wavelengths close to the grid spacing Δ (the
difference between the decay rates at 45° and 0° for the same wavenumber is
+2.6 % at a wavelength of 8Δ and +11 % at 4Δ). With `creep_diagratio = d` the
creep is solved on the 8-neighbour 9-point stencil that gives the axis edges a
share $`(1 - d)`$ and the diagonal edges a share $`d/2`$ of the passage width (the same
partition rule as the shallow water flow and the lateral groundwater flow; the
coefficient of $`\nabla^2`$ is exactly 1 for any $`d`$). With $`d = 1/3`$ the leading
discretisation error $`(\Delta^2/12)(f_{xxxx} + 6d\,f_{xxyy} + f_{yyyy})`$ becomes
$`(\Delta^2/12)\nabla^4 f`$ and no longer depends on the grid direction (an isotropic
9-point Laplacian[^patra06]; the difference is +0.05 % at 8Δ and +0.9 % at 4Δ; for a
comparison with the d of other processes, see [choosing the diagonal share d](diagratio.md)). In cells
next to walls (outside the domain, sea cells), the blocked diagonal shares are
reassigned to the axis edge crossing the same interface (the same rule as
`f_gw_opening` of the groundwater; without it, the diffusivity parallel to a wall
would be $`1 - d/2`$ times, and $`1 - d`$ times in a one-cell-wide strip). The explicit
stability condition is checked at initialisation as the positivity condition from the
sum of the coefficients of a cell ($`\Delta t_s \le 0.3\,\Delta^2/D`$ for $`d = 1/3`$, against
$`0.25\,\Delta^2/D`$ for the 5-point stencil). What becomes isotropic is the direction of
the error, not its size (at the centre of a well-resolved hill it can be larger than
with the 5-point stencil). Verification: [test/stencil9](../../../test/stencil9/en/README.md)
(on a hill with σ = 2Δ, the difference between the axis-side and diagonal cells at the
same distance goes from −1.92 % to −0.03 %; the decay in strips one and three cells
wide agrees with the exact discrete solution to round-off; 7.5e-4 m against the
analytical solution for a well-resolved hill). The default is 1/3
(developer.md §96; the change of the default is in [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)).

**Depth-dependent creep (`creep_hstar` > 0)**:

```math
\mathbf{q} = -D\left(1 - e^{-H/H_c}\right)\nabla z,
\qquad
\frac{\partial z}{\partial t} = \frac{\partial s_d}{\partial t} = -\nabla\cdot\mathbf{q}
```

Only the soil layer moves. $`H`$ is the soil depth $`s_d`$ of the supplying
(higher) cell of each edge and $`H_c`$ is the transport decay depth
(`creep_hstar`). It expresses transport proportional to both slope and soil
depth[^johnstone15] in the same form $`K H_* (1 - e^{-H/H_*})`$ as Landlab's
DepthDependentDiffuser; reading $`D = K H_*`$, it reduces to the linear
diffusion above in the limit of a thick soil ($`H \gg H_c`$) (the meaning of
$`D`$ = `creep_d` is unchanged). Because $`z`$ and $`s_d`$ move by the same
amount, the bedrock surface $`z - s_d`$ does not change, and nothing is
carried out of bare rock ($`s_d = 0`$). Evaluating $`H`$ in the supplying cell
and passing the flux, converted to solid volume, through the supply limiter
shared with bedload (a cell never gives more than its soil depth in one
update) are discretisation choices of this model. The effective diffusivity
does not exceed $`D`$, so the stability condition is the same as above.
Verification: the four depth-dependent creep configurations of
[test/creep](../../../test/creep/en/README.md) (agreement with linear diffusion to round-off under a thick soil,
the bedrock surface $`z - s_d`$ unchanged, conservation of the total soil, $`s_d \ge 0`$, no change on bare rock).
Configuration C2 of [test/hillsoil](../../../test/hillsoil/en/README.md) compares the steady hillslope combined with
soil production and uplift (§7) with the analytical solution (soil depth 0.12 %, curvature 1.1 %), and the coupling
with a stream at the foot of the slope is in [examples/mountain_valley](../../../examples/mountain_valley/en/README.md).

## 3. Bedload (f_fluvial)

The transport formula of the sediment carried along the bed (bed load), the bed update, the direction correction,
banks, fixation, the effective shear stress and the resistance partition, mixed grain sizes and wave-driven longshore
transport. The figures of the bank and bend mechanisms, of how the transverse slope in bends and the partition formula
behave, and of fixation are in [bedload in the chapter](geomorph.md#bedload-f_fluvial).

### Bed-load formula

On each edge the dimensionless transport rate
$`q_{b*}`$ is computed from $`\tau_*`$ evaluated with the two-cell means of velocity, depth and roughness, and scaled to
$`q_b = q_{b*}\sqrt{s\,g\,d_{50}^3}`$ (solid volume per unit width).

```math
q_{b*} = 17\,\tau_*^{3/2}\left(1 - \frac{\tau_{*c}}{\tau_*}\right)\left(1 - \sqrt{\frac{\tau_{*c}}{\tau_*}}\right)
\quad(\texttt{f\_qbform} = 1,\ \text{Ashida–Michiue}),
\qquad
q_{b*} = 8\,(\tau_* - \tau_{*c})^{3/2}
\quad(\texttt{f\_qbform} = 2,\ \text{MPM})
```

The Ashida–Michiue formula[^ashida72] is the standard of river-bed
computations in Japan and the Meyer-Peter & Müller formula[^mpm48] the
most used one internationally; both vanish for $`\tau_* \le \tau_{*c}`$. The
edge transport distributes the advective part along the water edge flux $`Q_{w,k}`$ of the shallow-water solver,
$`Q_k = (q_b/q_{w,e})\,Q_{w,k} + q_b\,(\text{projection of the direction corrections})\,L_k`$
($`q_{w,e}`$ is the mean of the sizes of the discharge per unit width of the cells on the two sides, and $`L_k`$ is the
passage width of [ENC grid](encgrid.md) §2; the direction corrections are the secondary-flow and bed-slope terms below).
With `fluv_route = 0`, and for the wave-driven bed load (`f_wfsed = 1`), it is the projection of the flow direction on the
edge normal, $`u_e/|\mathbf{V}|_e`$, times the passage width, $`Q_k = q_b\,(u_e/|\mathbf{V}|_e)\,L_k`$. In a flow where depth
and velocity are the same everywhere, the distribution of the water over the edges equals the passage widths $`L_k`$, so both
give the same transport. Where the depth changes from place to place, they differ as follows.

- In the default form (`fluv_route = 1`) the sand follows the direction of the discharge. Because $`q_{w,e}`$ equals the actual
  discharge per unit width, the amount of sand carried in a flow that is uniform across is the same as with `fluv_route = 0`
  even where the depth changes along the flow. Without the bed-slope term, a sand front that advances into deep water advances
  unevenly from row to row.
- With `fluv_route = 0` the direction of $`\mathbf{V}`$ is tilted toward the deep side of the direction of the discharge
  ([ENC grid](encgrid.md#4-reconstruction-of-the-cell-velocity) §4), so the sand also drifts toward the deep side. When the
  8-direction flow gathers water into a diagonal chain of deep cells, sand is sent through the axis edges to the shallow cells
  beside it, and a checkerboard bed oscillation with a two-cell period grows in steep rivers (developer.md §152.3;
  [test/fluvroute](../../../test/fluvroute/en/README.md)).

The magnitudes are given under "Distribution of the bed load over the 8 directions" in
[sediment and landform change](geomorph.md#bedload-f_fluvial). The
adaptation length of bedload is taken as short compared with the grid, so
the equilibrium transport is used directly (suspended load, with its long
adaptation length, is handled by a transport equation instead).

The original Ashida–Michiue formula[^ashida72] (eq. (23)) uses the
effective shear stress $`\tau_{*e}`$ in the leading $`\tau_*^{3/2}`$ (the part
without the form drag of bedforms; eq. (11) of the original:
$`U/u_{*e} = 6.0 + 5.75\log_{10}\{R/(d(1+2\tau_*))\}`$) and keeps the total
$`\tau_*`$ and $`u_*`$ in the two threshold factors. ENCflow uses the form
with $`\tau_{*e} = \tau_*`$, which corresponds to $`u_{*e} = u_*`$ that the
original takes for flat beds and antidunes (the upper regime). In the
regime of ripples and dunes (the lower regime) it overestimates the
transport. The original form is [`f_taupart = 2`](#effective-shear-stress-f_taupart--2), and
`fluv_taufac` is a simple substitute that passes the transport formula a fixed fraction of the total-resistance
$`\tau_*`$, and [`sed_rn`](#grain-roughness-sed_rn) gives the roughness of the grains separately from the n of the flow.

![Bedload formulas and equilibrium concentration](../../figs/sediment_laws_en.svg)

Panel (a) shows the two formulas ($`\tau_{*c}`$ = 0.05); panel (b) is the
equilibrium concentration of [the debris-flow page](massflow.md) §3.

### Bed update (Exner equation)

The bed moves with the balance of the transport (Exner's bed continuity equation[^exner25]).

```math
(1 - \lambda)\frac{\partial z}{\partial t} = -\nabla\cdot\mathbf{q}_b
\quad\Longrightarrow\quad
\Delta z_{i,j} = -\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{k=1}^{8} Q_k
```

![Bed update by bed load: the balance of one cell, the four stages that prevent overshoot, and the boundary faces](../../figs/sediment_exner_en.svg)

$`Q_k`$ is the solid-volume discharge through edge $`k`$ (positive outward), and $`z`$ and $`s_d`$ move by the same
$`\Delta z`$ (panel (a)). Bed load rolls on the bed surface: a dry cell never supplies it, and it is never carried onto
ground above the water surface of the supplying cell (a bank face; developer.md §84.2). Numerical overshoot is
prevented by four stages applied in this order (panel (b)).

1. **Soil limit per edge**: an edge never erodes more than the soil depth $`s_d`$ of its upwind cell.
2. **Change limit per edge**: the bed change that one edge causes in its upwind cell in one update is limited by
   `fluv_dzmax` (default 0.05 m; the analogue of a Courant condition for bed waves). The change of a cell is the sum
   over several edges and can exceed this value. The number of limited edges is reported at the end.
3. **Supply limiter per cell**: where the outflows through several edges together exceed the soil depth of a
   cell, all the edges whose upwind cell it is are scaled down by the same factor. The sediment volume stays exactly
   conserved, and the number of limited cells is reported at the end.
4. **Clipping at the bedrock surface**: whatever still crosses the bedrock surface by round-off is clipped at the
   end, and the lost volume is reported (normally 0).

(1) and (2) reduce the discharge itself, so what leaves through one side of an edge still equals what enters on the
other side. The boundary faces are treated as follows (panel (c)).

- **Free-outflow and radiation open boundaries**: the outflow is at capacity, from the hydraulics of the inner cell.
  The inflow is 0 by default (no feed) and at capacity with `fluv_bcfeed = 1` (the supply through the inflow face
  equals the net outflow of the inflow cell times `fluv_bcfeed_fac`; factor 1 fixes the bed of the inlet).
  The outflow faces include the [corrections of the direction](#direction-of-transport-bend-correction) (the bed-slope
  term `fluv_slope` and the secondary flow `f_secflow`) in the same form as the edges inside. There is no cell outside, so the bed
  slope is taken between the last cell and the cell one inside in the direction normal to the boundary (the bed is assumed to
  continue outside with the same slope; specific to ENCflow; 0 if that cell holds no water). In a steep river of uniform slope that
  crosses the edge at a right angle, the bed does not move up to the outlet (check 6 of
  [test/fluvroute](../../../test/fluvroute/en/README.md)).
- **The bed near a free-outflow edge**: do not read it. A free-outflow edge does not fix the height of the bed. In a gentle river
  with a Froude number below 0.54, the water leaves at the speed of a free overfall, so the flow speeds up before the edge and the
  bed there is scoured and falls. In a trial with gravel rivers (10 mm, equilibrium feed, dimensionless shear stress 0.18, 1 km
  long), the bed at the downstream end fell in a little over 8 days (morphological time) by 0.5 m on a slope of 1/200, 2.4 m on
  1/500 and 2.6 m on 1/1000. In a steep river, a velocity at the outlet that differs only slightly from that upstream is enough
  for sand to keep piling up, or for the bed to keep eroding. In a trial where a river narrower than a cell (`fn_width`) leaves
  obliquely, the velocity in the last cell is 2 % lower than upstream (it can carry 8 % less sand), and without the direction
  corrections 0.7 m (slope 1/100) and 1.0 m (1/50) of sand settled in 20 hours of bed time. Choose the domain so that the river
  crosses the edge at a right angle, and in a river whose downstream water level is known, prescribe that level
  ([boundary conditions](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- **Faces of an inflow segment** (the normal faces of the inflow cells and, on a wall edge, the diagonal faces opened
  for the segment): they let no water out, so no bed load flows out through them either (developer.md §19.12).
  Besides the capacity feed above, an inflow segment can be fed with a bed-load discharge series `inflow_qb` (a source
  to the bed of the inflow cells) and the equilibrium-concentration feed `inflow_cs_eq` of the suspended sediment
  ([boundary conditions](boundary.md)). In a river narrower than a cell (`fn_width`), the inflow face opens over the full cell
  width, so the velocity in the inflow cell is lower than downstream, and the bed just below it is scoured. In a trial with a 4 m
  wide river on 10 m cells, the scour reached 0.45 m in 20 hours of bed time and fell to 1 cm 50 cells downstream
  ([test/fluvroute](../../../test/fluvroute/en/README.md)). Do not read the bed near the inflow either.
- **Side-Neumann edges**: the bed load also has a zero gradient; the face takes the flux of the edge one cell inward
  along the edge normal (no feed; [boundary conditions](boundary.md#edge-boundaries-list_bound_edge)). It is 0 on the
  faces crossed by a levee or seawall. A grid with only one cell in the normal direction has no such edge, so the run stops
  at start-up.
- **Walls, the virtual walls of levees, and sea cells**: no bed load passes. This holds for the levees of channels
  (`fn_bank`, `bank0`), seawalls (coastal levees; `fn_seawall`, `seawall0`) and the edges of the levees and outlets of
  resolved plots of [paddy-field storage](paddy.md) alike: the water that flows over the crest carries only suspended
  sediment (sea cells in §1; verified by [test/wallsed](../../../test/wallsed/en/README.md); for the difference from
  earlier versions at seawalls see [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)). The
  exception is a breach of a channel levee that has failed down to the ground: bed load, bank erosion and the sediment transport
  by waves pass there for the part that is open ([channels explained](channel_models.md) §4).

**Cap on climbing steps (`fluv_stepcap`).** Because the edge hydraulics are two-cell averages, an edge between a deep
pool and a shallow, fast cell on a step higher than half the pool depth (such as the crest of a dam or weir) gives the
pool bed a larger shear than it has. With `fluv_stepcap = 1`, on edges where the flow climbs such a step, the edge
shear is capped at the value computed from the supplying cell's own velocity and depth, so gravel on the pool bed does
not climb the step face (the threshold of half the supplying depth is ENCflow's own choice; it also acts on thin flows
climbing onto the edge of a deposit, so the default is 0; developer.md §152.2). The step is judged from the difference
in bed level between the two cells of the edge, so on a smooth slope a diagonal edge, whose cells are farther apart,
counts as a step at 1/√2 of the slope of an axis edge (a vertical step is judged the same in every direction). The error
of the averaging also grows with the difference between the two cells, so this difference is left as it is
(developer.md §197.8).

Verification: [test/fluvial](../../../test/fluvial/en/README.md) (under a wave spreading from a collapsing water mound
in a closed domain, the sediment volume and the co-moving update of $`z`$ and $`s_d`$ are kept to round-off),
[test/bankface](../../../test/bankface/en/README.md) (in a dam-break flow in a straight channel with dry banks, the bank
ground does not move, and the sediment volume is kept to round-off even with only 0.5 mm of soil, where the supply
limiter acts), [test/sedfeed](../../../test/sedfeed/en/README.md) (the inlet cell is lowered by 0.443 m without feed, by 0
with the capacity feed at factor 1 and by 0.392 m at 0.5; the ledgers of the feed and of the outflow through the open
boundary close to round-off, and no bed load leaves through the faces of the inflow segment),
[test/sedinflow](../../../test/sedinflow/en/README.md) (the total sediment put in through the concentration or the
sediment discharge of an inflow segment agrees with the total solid of the domain to round-off).

### Direction of transport (bend correction)

By default the
direction is the depth-averaged flow direction $`\hat{\mathbf t}`$. With
`fluv_slope = 1` and `f_secflow = 1` it becomes

```math
\mathbf{q}_b = q_b\left(\hat{\mathbf t} + r\,\hat{\mathbf n} - \gamma\nabla z\right),\qquad
\gamma = \sqrt{\frac{\tau_{*c}}{\mu_s\mu_k\tau_*}},\qquad
r = N_* h\,\kappa
```

where $`\hat{\mathbf n}`$ is the left normal of the flow direction and
$`\kappa`$ the streamline curvature of the depth-averaged velocity field
(positive for a left turn; $`\kappa\hat{\mathbf n}`$ points to the centre of
curvature, so $`r\hat{\mathbf n}`$ always points to the inside of the bend).
$`\gamma\nabla z`$ is the transport down the slope (Hasegawa 1981 type[^hasegawa81][^hasegawa89], the
same form as the bed-slope correction of Nays2DH) and $`r\hat{\mathbf n}`$
the effect of the near-bed secondary flow pointing to the inside of the
bend (equilibrium secondary flow of the Engelund type). The secondary flow
carries sediment to the inner bank and the slope term brings it back down
the transverse slope that forms; the balance gives a cross section with a
deep outer and a shallow inner side,
$`\partial z/\partial n \approx r/\gamma`$. The curvature is evaluated only in cells whose four
neighbours are all wet ($`r = 0`$ along banks and boundary columns), and
bank-face steps are excluded from $`\nabla z`$. The coefficients
$`\mu_s = 1.0, \mu_k = 0.45`$ (Asahi et al. 2013[^asahi13] eq. (22), Hasegawa 1984) and $`N_* = 7.0`$ (Engelund 1974[^engelund74]) are the defaults (literature check in §84.12).
Verification: [test/bendsed](../../../test/bendsed/en/README.md) (in a 90° bend, with the correction the mean bed change
on the outer-bank side ends 0.078 m below that on the inner-bank side; without it, it ends 0.006 m above).

**Saturation in sharp bends (sec_sat).** $`r = N_* h\kappa`$ is a linear relation for gently curved flows (small
$`h\kappa`$). In sharp bends, where the ratio of the depth to the radius of curvature is large, the secondary flow changes
the vertical profile of the main flow and so weakens itself; it does not grow in proportion to $`h\kappa`$, and in very
sharp bends it levels off (saturation of the secondary flow[^blanckaert09]). `sec_rmax` only clips $`|r|`$. `sec_sat = 1`
multiplies $`r`$ by the nonlinear correction of Blanckaert and de Vriend[^bdv10] (it acts on both the bed-load direction
and the [secondary-flow transport of suspended sediment](#secondary-flow-transport-of-suspended-sediment-susp_secflow) of
§4).

```math
r = f(\beta)\,N_* h\,\kappa,\qquad
\beta = C_f^{-0.275}\left(h|\kappa|\right)^{1/2}\left(\alpha_U + 1\right)^{1/4},\qquad
f(\beta) = \left[1 + \left(\frac{\beta}{\beta_s}\right)^{m}\right]^{-2/m}
```

$`C_f = g\,n^2/h^{1/3}`$ is the friction coefficient and $`\alpha_U = (R/U)\,\partial U/\partial n`$ the relative gradient
of the speed $`U`$ toward the outside $`n`$ of the bend ($`R = 1/|\kappa|`$; 1 for a forced vortex, −1 for a free vortex;
$`\alpha_s`$ in that paper). $`\partial U/\partial n`$ comes from central differences of $`U`$ between cells. $`\beta`$ is the
bend parameter of eq. (16) of the paper. $`f(\beta)`$ is our own formula, fitted with $`\beta_s`$ = 0.765 and $`m`$ = 4.5 to
32 points read off curve 2 of Fig. 2b of the paper (the correction of the direction of the bed shear stress: the solution
of the nonlinear model of Blanckaert and de Vriend 2003 divided by the linear solution of de Vriend 1977); it differs
from the points by at most 0.020 (3.8 % relative). $`f`$ is 0.94 at $`\beta`$ = 0.5, 0.52 at 1 and 0.15 at 2, and
approaches $`(\beta_s/\beta)^2`$ at large $`\beta`$ (the secondary flow levels off at a value independent of $`h/R`$). The
curve and the points read off are in Figure 1 (e) of [test/secsusp](../../../test/secsusp/en/README.md). The clip by
`sec_rmax` is applied after the correction. For $`\alpha_U < -1`$ no correction is applied ($`\beta`$ = 0), and in cells
with roughness $`n`$ = 0, $`f`$ = 0.

What it cannot do and the limits of accuracy:

- $`f(\beta)`$ is our own fit to points read off a figure. In the paper the two corrections, of the momentum transport by
  the secondary flow and of the bed shear stress, almost collapse on one curve; ENCflow uses the shear-stress correction
  (curve 2) both for the bed-load direction and for the transport of suspended sediment (the use for suspended sediment
  is our own choice).
- The paper's correction is a ratio to the linear solution of de Vriend; ENCflow applies it to the $`r`$ of the Engelund
  expression ($`N_*`$ = 7.0; our own choice).
- The lag with which the secondary flow develops and decays behind the curvature at the entrance and exit of a bend
  (eqs. (19) and (20) of the paper) is not included.
- The correction is a formula derived from flows in curved channels. The only use in an eddy is one flume experiment
  of a harbor (mov_lin_ssec_sat of the example
  [tsunami_harbor](../../../examples/tsunami_harbor/en/README.md#sensitivity): adding the correction to the
  secondary-flow transport of suspended sediment brings the deposition at the centre of the eddy close to the
  measurement), and the strength of the secondary flow itself has not been compared.
- The slope correction $`\gamma\nabla z`$ changes the direction of bed load only and does not act on suspended sediment. In
  flows with much suspended load little widens a channel, and it tends to become narrow and deep
  ([an example](geomorph.md#what-it-cannot-do-and-the-limits-of-accuracy)). The tendency is common in depth-averaged
  two-dimensional models, and many computations are reported to damp the excessive incision by making the slope effect
  stronger than it really is[^baar19].
- The verification goes through the secondary-flow transport of suspended sediment (the sat configuration of
  [test/secsusp](../../../test/secsusp/en/README.md): the amount that crossed the judged circles is 1.002–1.051 times
  the theory with the correction (1.002–1.004 times with half the grid spacing), and 0.44–0.63 times that of the
  configuration without it). The bed-load direction uses
  the same $`r`$, and the bed-load test ([test/bendsed](../../../test/bendsed/en/README.md)) has no configuration with the
  correction.

### Bank retreat and collapse

A bank face (a neighbouring cell b whose
ground is at or above the water surface $`z_w + h_w`$ of a wet cell w)
retreats with `f_berode = 1` at

```math
E_b = K_b\,\max\!\left(\frac{\tau_{*w}}{\tau_{*c,b}} - 1,\,0\right)^{m},\qquad
Q_{b\to w} = (1-\lambda)\,E_b\,h_w\,L_k
```

($`\tau_{*w}`$ is the dimensionless shear stress of the toe cell, $`h_w`$
the submerged bank height, equal to the toe depth, and $`L_k`$ the passage
width). The eroded volume is deposited on the toe cell and carried on by
the bed load (applied as an edge flux through the same conservative path;
the soil-depth supply limiter also bounds the erodible layer of the bank).
The angle-of-repose avalanching of `f_repose = 1` moves, per update, a
height $`\mathrm{relax}\cdot e/16`$ from the higher to the lower cell
for the part $`e`$ of the height difference between neighbours that exceeds
$`\tan\phi_r \cdot d_k`$ (a conservative relaxation that does not
overshoot with eight directions at once; one sweep per update).
Verification: [test/berode](../../../test/berode/en/README.md) (a dam-break flow in a straight channel: the volume
is conserved, and doubling K_b makes the volume lost from the banks 1.996 times larger),
[test/repose](../../../test/repose/en/README.md) (a 45° sand pile relaxes to the angle of repose of 30°, conserving the
volume).

**Self-protection of the bank by slump blocks.** A cohesive bank fails in
blocks once pool scour makes the bank face higher than a critical height, and
the fallen blocks cover the toe and stop bank erosion until the flow has
carried them away (Asahi et al. 2013; Parker et al. 2011[^parker11]). This is represented
by the **bank mode** `rf_bank = 1` of [rockfall and talus](geomorph.md#rockfall-and-talus-f_rockfall)
`f_rockfall` together with `berode_hcover` (developer.md §84.17): the part of a
bank face (a step above the water surface of the receiving cell; submerged steps,
i.e. pool walls, are excluded) that exceeds the critical height `rf_hc` collapses
into talus ht at the toe, the talus is removed by the outflow of bed load, bank
erosion and avalanching, and at a toe with talus ht the shear stress reaching the
bank face is reduced by (1 − ht/h_cover)⁺. With fixation (`f_fixation`) the
critical height rises to H_c (1 + c_τ,b a) with the fixation degree of the source
cell. H_c is a structural quantity for the bank material (a guide: the initial bank
height plus the pool scour at which failure should start), h_cover the block size
(tens of centimetres to a metre). Combined with avalanching (`f_repose`), choose H_c below
$`\tan\phi_r\,\Delta x`$ (the condition for the window version and the startup warning are under "Combined with
avalanching" in [rockfall and talus](#rockfall-and-talus-f_rockfall)). Above that the bank face never reaches H_c and no
slump blocks occur (in examples/meander, with an angle of repose of 35° and Δx = 2 m, this is 1.40 m, and H_c = 1.5 m
gives none; developer.md §197.9). Verification: slump and slump0 in
[test/berode](../../../test/berode/en/README.md) (covering the toe with the talus of slump blocks makes the bank erosion
0.004 times that without shielding) and rep35 and rep60 (combined with avalanching); example: param_cohesive_slump.txt in
[examples/meander](../../../examples/meander/en/README.md).

### Fixation (f_fixation)

Bed load deposits only up to the water surface of the supplying cell, so under a constant discharge the inner-bank bar
stays submerged and the channel only widens instead of migrating. `f_fixation = 1` represents the establishment of
vegetation and the like on cells exposed at low flow ($`h \le d_d`$) by the cell fixation degree $`a \in [0, 1]`$
(output `Fx0001…`). While the cell is dry, $`a`$ approaches 1 as

```math
a \leftarrow 1 - (1 - a)\,e^{-\Delta t_m / T_\mathrm{fix}}
```

($`T_\mathrm{fix}`$ = `fix_tfix`; $`\Delta t_m`$ is the morphological update interval, morfac included).

- **Where it acts**: in the threshold and the transport formula of the bed load supplied by that cell, and in the
  bank erosion of that cell as the bank, $`\tau_{*c}`$ is replaced by $`\tau_{*c}(1 + c_\tau a)`$ (`fix_ctau`). The
  $`a`$ of the receiving side is not used, so deposition onto a fixed surface is not hindered. The effect on banks
  can be separated from the bed with `fix_ctau_bank` (roots stiffen the surface layer but hardly protect the bank toe
  from scour, so a value below the bed $`c_\tau`$, e.g. 0.5 to 1). It does not act on the angle-of-repose avalanching.
- **Suspended sediment** (with `f_suspend`): only the entrainment term is reduced by the same ratio
  ($`\tau_{*c,s}(1 + c_\tau a)`$ for the excess-shear form, $`C_{eq}/(1 + c_\tau a)`$ for Itakura–Kishi), and
  settling is unchanged. Fines supplied during floods settle on the fixed bars (the path that raises a bar to
  floodplain level). Where the flow toward the bar is weak, what carries suspended sediment onto the bar is the transverse
  mixing. The default computation contains almost none of it
  ([rearranged carrying discharge](diagonal_diffusion.md#scalar-flux)), so when the thickness deposited on a bar or the width of
  the low-flow channel matters, give the natural mixing with
  [`susp_disp_t`](#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t). Without the rearrangement (`f_scalar_flux = 0`),
  the mixing by a numerical error carries the sand ([effects of numerical diffusion](diagonal_diffusion.md#scalar-impact)): it
  deposits 6 mm and 0.6 mm in the two inner rows of the bar of test/fixation, and 0.2 mm or less is left once it is removed. In
  the example [meander](../../../examples/meander/en/README.md), where suspended sediment settles near the banks and narrows the
  channel, the low-flow width after 100 hours of landform time is 13.5 m with the natural mixing (`susp_disp_t = 0.6`), 15.2 m
  without it, and 12.3 m when the discharge is not rearranged and the error is left in (no natural mixing).
- **Roughness** (`fix_cn` > 0): the Manning n of the flow friction becomes $`n(1 + c_n a)`$, which slows the flow and
  traps more fines (the form drag of vegetation; the $`\tau_*`$ of the sediment keeps the original n). Typical Manning
  n of vegetation are 0.03 to 0.035 for grass and 0.05 to 0.15 for floodplains with brush or trees, which corresponds
  to $`c_n`$ = 1 to 3 (the default is 0 pending a literature check).
- **Reset**: while submerged, $`a`$ returns to 0 once the cumulative erosion below the fixation surface (the ground
  level when the cell was last dry, pushed up by deposition) exceeds `fix_dzreset` (default 0.1 m), so nothing becomes
  permanently unerodible. The subsidence or uplift of a [prescribed bed motion](bedmotion.md) is not counted as erosion
  (the fixation surface moves with the ground). With a strong fixation the erosion of a submerged bar never reaches this threshold, and an
  exposed bar becomes permanent in practice. Then add a decay while submerged with `fix_tdec` (while wet,
  $`a \leftarrow a\,e^{-\Delta t_m/T_\mathrm{dec}}`$: die-back of vegetation, softening of the surface layer; a
  $`T_\mathrm{dec}`$ longer than the duration of a flood keeps the fixation through short floods).
- **What it leaves alone**: elevations and volumes are untouched.

Use it with an inflow series that alternates floods and low flows (param_fix.txt in
[examples/meander](../../../examples/meander/en/README.md); with suspended sediment param_fixsusp.txt). Restart in
`geomorph_fixation.dat` (the dynamic roughness is rebuilt from $`a`$ and not saved).
Verification: [test/fixation](../../../test/fixation/en/README.md) (the growth of the fixation degree and its decay
while submerged agree with the analytical solution to round-off; in the 20 minutes of a
flood the bar without fixation loses 2.5 mm on average, while not a single cell of the fixed bar is eroded).

### Effective shear stress (f_taupart = 2)

The effective shear stress is separated with eq. (11) of Ashida and Michiue. As noted in the
[bed-load formula](#bed-load-formula), the default Ashida–Michiue formula also uses the total shear stress $`\tau_*`$ in the
leading term, so it overestimates the transport when Manning's n includes form drag of bedforms,
bars or vegetation. `f_taupart = 2` obtains the effective friction velocity $`u_{*e}`$ from eq. (11)
of the original[^ashida72] and replaces only the leading $`\tau_*^{3/2}`$ of eq. (23) (eq. (32) for
mixed sizes) with $`\tau_{*e}^{3/2}`$. The two threshold factors keep the total $`\tau_*`$.

```math
\frac{U}{u_{*e}} = 6.0 + 5.75\log_{10}\frac{h}{d\,(1+2\tau_*)},\qquad
\tau_{*e} = \frac{u_{*e}^2}{s g d},\qquad
q_b = 17\,\tau_{*e}^{3/2}\Bigl(1-\frac{\tau_{*c}}{\tau_*}\Bigr)\Bigl(1-\frac{u_{*c}}{u_*}\Bigr)\sqrt{s g d^3}
```

Eq. (11) is the log law $`U/u_{*e} = 6.0 + 5.75\log_{10}(R/k_s)`$ (eq. (7) of the original) with
an equivalent roughness that includes the layer of moving grains, $`k_s = d(1 + \alpha\tau_*)`$ with
$`\alpha = 2`$ (eq. (9)). The model is depth-averaged in 2D, so the hydraulic radius R is taken as
the depth h. $`u_*`$ comes from the Manning closure ($`u_*^2 = g n^2 U^2 / h^{1/3}`$), so the transport
is the default formula times $`(u_{*e}/u_*)^3 = \{h^{1/3}/(g n^2 D^2)\}^{3/2}`$, where D is the right-hand
side of eq. (11). This is the same form as eq. (24) of the original.

![Ratio of the effective shear stress: n_e, the resistance of eq. (11) read as a Manning n, and the factor applied to the transport](../../figs/sediment_taupart_en.svg)

Reading the resistance of eq. (11) as a Manning n, $`n_e = h^{1/6}/(\sqrt{g}\,D)`$, the ratio can be written as
$`(u_{*e}/u_*)^3 = \min\{1,\ (n_e/n)^3\}`$ (a rewriting by ENCflow for explanation, not a symbol of the original).
$`n_e`$ is set by the grain size and the depth (panel (a)), and if the given n is twice $`n_e`$ the transport is 1/8
(panel (b)).

- **Cap**: where $`u_{*e}`$ exceeds $`u_*`$, $`u_{*e} = u_*`$ is used. These are places where the
  resistance of eq. (11) is larger than the given n, that is, flat beds without form drag; the
  original also takes $`u_{*e} = u_*`$ for flat beds and antidunes (the upper regime; eq. (38)).
  Places shallower than about 0.09 times the equivalent roughness, where D is zero or negative, are
  treated the same way.
- **Mixed sizes**: d in eq. (11) is the mean size of the exchange layer $`d_m`$ (the mean of the two
  cells of the edge), and the same $`(u_{*e}/u_*)^3`$ multiplies all size classes. The original is
  written for uniform sand and does not say how $`u_{*e}`$ is obtained for mixtures; this is ENCflow's
  choice, following eq. (10) of the original, which expresses the equivalent roughness by $`d_m`$.
- **Where it applies**: the bed-load capacity (interior edges and open-boundary faces, for a single
  size and for mixed sizes; the capacity feed follows from them). The direction coefficient γ, the
  threshold of fixation, the bank-retreat law (an excess-shear ratio whose coefficient is set with the
  total shear) and the equilibrium concentration of suspended load keep the total shear.
- **Combinations**: it works only with the Ashida–Michiue formula (`f_qbform = 1`). Combining it with
  MPM (whose original has a different correction, the ripple factor), with `fluv_taufac` ≠ 1 or `sed_rn` (a double
  separation), with the wave-field sediment `f_wfsed` (eq. (11) does not cover the combined
  wave–current shear) or with bedrock incision `f_rockinc` (bedrock streams are the domain of
  `f_taupart = 1`) stops the run at initialization. No new parameter is needed.
- **Size of the effect** (trial calculation for uniform flow): on a sand bed with n about twice the
  grain roughness (the settings of the meander and delta examples) the transport becomes 0.1–0.25
  times the default, on a gravel bed 0.4–0.65 times. In the shallow sand–gravel model
  [examples/joganji_flume](../../../examples/joganji_flume/en/README.md) (depth 2–5 cm, mean size
  1–4 mm, n = 0.035) it is 0.05–0.15 times, which cannot explain the measured sediment budget
  ("Shear stress" in the example's README). The existing examples set the speed of morphological
  change without $`\tau_{*e}`$, so it is not the default.
- **Limits**: the bedform regime and the resistance itself are not predicted (n is an input); the
  difference between the given n and eq. (11) is taken as form drag. Eq. (11) was built for sand beds;
  in gravelly flows shallower than about 10 times D84 it underestimates the grain resistance
  (overestimates the form drag) and errs on the side of a too small $`\tau_{*e}`$. The partition for
  that range is `f_taupart = 1`
  ([resistance partition on steep gravel beds](#resistance-partition-on-steep-gravel-beds-f_taupart--1)). The default behaviour that a cell with a higher n from a
  roughness distribution (land use, for example) has more transport almost disappears for the leading
  term ($`\tau_{*e}`$ is set almost by the velocity and the depth; the threshold factors keep the total
  $`\tau_*`$).
- **Verification**: te and te_cap of [test/taupart](../../../test/taupart/en/README.md) (in uniform flow in
  a steep channel, the transport through the open boundary agrees with eqs. (11) and (23) within
  ±0.5 %; the cap, the stops on the combinations and the bit-identical MPI runs). The record is
  developer.md §121.

### Resistance partition on steep gravel beds (f_taupart = 1)

The resistance of macro-roughness is separated. In gravel and boulder streams whose depth is less than
7–10 times the grain size D84, form drag and spill drag of boulders and steps
take most of the total resistance. Transport formulas that use the
total-resistance $`\tau_*`$ as it is are known to overestimate the transport in steep
streams by orders of magnitude (up to two to three)[^nitsche11]. From 2890
field measurements, Rickenmann & Recking[^rickenmann11] proposed a
partitioning that reduces the slope by the ratio of the small-scale-roughness
base level resistance $`\sqrt{8/f_0} = 6.5\,(h/D_{84})^{1/6}`$ to the total
resistance that grows as the relative depth decreases (Ferguson's
equation[^ferguson07]
$`\sqrt{8/f_{\rm tot}} = a_1 a_2 (h/D_{84})/\sqrt{a_1^2 + a_2^2 (h/D_{84})^{5/3}}`$,
$`a_1 = 6.5`$, $`a_2 = 2.5`$): $`S_{\rm red}/S = (f_0/f_{\rm tot})^{e/2}`$. Nitsche et
al.[^nitsche11] compared five partitioning approaches in 13 Swiss streams
(slopes 2–19 %) and report that this one ($`e`$ = 1.5) performed best: the
transport, overestimated by up to two orders of magnitude without correction,
came to 1.0 times the measurement in the median over all streams (88 % of
the events within a factor of 3), and they recommend it as a practical method
when no detailed roughness information is available. `f_taupart = 1`
multiplies the $`\tau_*`$ passed to the transport formula by this factor
(developer.md §89.30, docs/mountain_stream_plan.md §14).

- **Form**: the factor is
  $`\varphi(h) = (f_0/f_{\rm tot})^{e/2} = \{1 + (a_1/a_2)^2 (h/D_{84})^{-5/3}\}^{-e/2}`$; it depends only on the
  relative depth $`h/D_{84}`$ (not on the user's Manning n). It is computed from
  the depth at each edge (the depth of the cell for open-boundary faces and for
  the cover capacity of bedrock incision). For $`h/D_{84}`$ = 0.5, 1, 2, 5, 10 and
  20 it is 0.10, 0.22, 0.43, 0.75, 0.90 and 0.97. The threshold $`\tau_{*c}`$
  keeps the grain value, and the factor is applied to both the Ashida–Michiue
  and the MPM formula (Nitsche et al. note that the ratio by which reducing the
  slope lowers the transport is nearly the same for different formulas).
  $`D_{84}`$ is given by `fluv_d84` (m); 0 (default) uses $`2.2\,D_{50}`$ (the median
  ratio Rickenmann & Recking used to fill missing data). With mixed grain sizes
  (f_bedmix) and no `fluv_d84`, the $`D_{84}`$ of the exchange-layer composition is computed
  for each cell (the cumulative fraction is taken to reach $`F_1 + \dots + F_k`$ at the size of
  class k, and the two classes around 0.84 are interpolated linearly in the logarithm of the
  size). The edge value is the mean of the two cells, as for the $`d_m`$ of the hiding function,
  and the bank toe uses a constant, the $`D_{84}`$ of the domain-mean initial exchange-layer
  composition. The exponent $`e`$ is
  `taupart_e` (default 1.5, the value of Nitsche et al.; Rickenmann & Recking
  give 1.33–2). The form that reduces by the ratio of the base level resistance
  to the Manning n, $`(n_0/n)^{e}`$ ($`1/n_0 = 20.4/D_{84}^{1/6}`$), is not used:
  with a constant n it does not change with the relative depth and the result
  follows the choice of n.
- **Where it applies**: everywhere the bed-load capacity is used: all paths of
  the bed-load Exner module (internal edges, open-boundary faces, capacity
  feed), the $`\tau_*`$ of the toe cell in bank erosion (`f_berode`), and the cover
  capacity of bedrock incision (`f_rockinc`; the driver of abrasion and the
  drainage rate of the thin layer). It is not applied to the plucking stress
  $`\tau_b`$ (the `rock_kp` law) nor to the stress of bedrock erosion by debris
  flows: the partitioning was validated for bed-load predictions, a bare rock
  surface has no gravel-bed macro-roughness, and $`k_p`$ is calibrated with the
  total shear stress.
- **Size of the effect**: in the bedrock_cover example (depth 0.3 m,
  D84 ≈ 22 mm, h/D84 ≈ 14) the factor is 0.94 and little changes. In shallow
  flows over boulder beds (h/D84 = 1–3) it is 0.2–0.6, and the transport drops
  further the closer it is to the threshold.
- **Exclusivity and caveats**: combining it with `fluv_taufac` ≠ 1 or `sed_rn` stops the
  run (to prevent a double separation); the effective shear stress $`\tau_{*e}`$
  (`f_taupart = 2`) is the other value of the same selector, so the two are exclusive. Rickenmann & Recking
  caution that applied to high-concentration flows without boulders (sheet
  flow) it makes the transport implausibly small[^rickenmann11]. In thin flows
  (h/D84 < 0.5) the factor drops below 0.1 and bed load almost stops, so
  configurations that use bed load for sheet flow on hillslopes change a lot
  with and without the partitioning. The default is off.
- **Verification**: [test/taupart](../../../test/taupart/en/README.md). In uniform
  flow in a steep (0.05) channel one cell wide, the steady bed-load rate
  obtained from the ledger of bed load that left through the open eastern
  boundary agrees within ±0.5 % with the capacity evaluated from the depth and
  velocity of the outlet cell with the transport formula including the factor
  (h/D84 = 8.6, 4.3, 1.0 and 0.25 below the threshold; Ashida–Michiue and MPM).
  When off it is bit-identical, and for MPI Run_MPI.sh compares the Log.txt of d19 and
  te byte by byte with the serial run.
- **Related item on the flow side**: a constant grain-based Manning n
  overestimates the velocity greatly on shallow gravel and boulder beds
  (3–4.5 times in the median when shallower than D84[^rickenmann11]). Making
  Ferguson's equation[^ferguson07], whose resistance follows the relative
  depth, a resistance-law option is a candidate, but it affects the whole flow
  and is deferred as a separate item (docs/mountain_stream_plan.md §14.6, item 8).

### Grain roughness (sed_rn)

Besides the friction on the surface of the grains, the resistance of a flow (Manning's n) includes the drag of the shapes on
the bed: ripples, dunes, vegetation, structures. The sand is moved by the friction on the grains, so the $`\tau_*`$ of the
sediment transport is evaluated without the form drag. One way is to obtain the effective friction velocity from a log law
([effective shear stress](#effective-shear-stress-f_taupart--2)), another to use a ratio to the total resistance, and a
third to give a roughness of the grains $`n_s`$ separately from the n of the flow. In computations of tsunami sediment
transport, the friction velocity that moves the sand has been evaluated with a grain roughness different from the Manning
n that includes the resistance of the large-scale roughness of the ground (Yamashita et al. 2022[^yamashita22]).

With `sed_rn` > 0, the $`\tau_*`$ of the sediment transport is evaluated with $`n_s`$ = `sed_rn` (one value for the domain)
instead of n.

```math
\tau_* = \frac{\min(n,\,n_s)^2\,|\mathbf{V}|^2}{s\,d\,h^{1/3}}
```

- **Where it applies**: everywhere the bed-load capacity is used (interior edges, faces of open boundaries, capacity feed,
  bank-foot cells of `f_berode`, the cover capacity of the bedrock incision `f_rockinc`, the current shear of the
  wave-driven bed load `f_wfsed`), and the entrainment and the equilibrium feed (`inflow_cs_eq`, §4) of suspended
  sediment. It also applies to the test that selects the size classes that move as bed load when debris flow is combined
  with mixed grain sizes.
- **Where it does not apply**: the resistance of the flow keeps n. The hillslope erosion `f_wash` (§5) and the $`\tau_b`$ of
  plucking in the bedrock incision (§7) are not changed, because their coefficients are set with the shear stress of the
  total resistance. The $`u_*`$ that sets the vertical mixing of the suspended sediment
  ([settling coefficient](#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta) and
  [secondary-flow transport](#secondary-flow-transport-of-suspended-sediment-susp_secflow) in §4) represents the
  turbulence of the whole flow and is evaluated with n.
- **Cells with n below $`n_s`$**: n is kept. This is an original safeguard so that the friction on the grains does not
  exceed the total resistance of the flow.

Usage:

- With a uniform roughness, the result is the same as with the constant ratio `fluv_taufac` = $`(n_s/n)^2`$. In a run whose
  roughness varies in space (a tsunami or a flood over the seabed, a beach, farmland and woodland in one domain), the
  ratio varies too, and `sed_rn` is the setting to use. It also removes the property that cells with a large roughness get
  a large total-resistance $`\tau_*`$ and hence more transport (the shear on the sand depends only on the velocity and the
  depth).
- Estimate the value from the grain size and give it directly (it is not computed from the grain size automatically). A
  guide to the roughness of the grains is the Manning–Strickler formula $`n_s = k_s^{1/6}/(7.66\sqrt{g})`$ with the
  equivalent roughness $`k_s = 2.5\,d_{50}`$ (Yamashita et al. 2022[^yamashita22] estimate the n of a flume experiment with
  0.2 mm sand with it): 0.0117 for 0.2 mm, 0.0137 for 0.5 mm, 0.0154 for 1 mm.
- It cannot be combined with `fluv_taufac` ≠ 1 or `f_taupart` (the shear would be partitioned twice; the run stops at the
  start).

What it cannot do, and limits of accuracy:

- The form drag itself (the growth of ripples and dunes, its change with depth) is not predicted. The difference between
  the given n and $`n_s`$ is taken as the form drag.
- There is one value, so it does not follow a grain size that varies in space. With mixed grain sizes, all size classes
  use the same $`n_s`$.
- It does not suit gravel and boulder beds whose depth is only a few grain sizes (the share that acts on the transport
  varies with the relative depth; use `f_taupart = 1`).
- In a run over a flat sand bed whose n is close to the roughness of the grains (such as a model experiment in a smooth
  flume), there is no resistance to remove, and giving it has no purpose.

Verification: [test/suspbeta](../../../test/suspbeta/en/README.md) (in three channels with different roughness, the
equilibrium concentration of suspended sediment agrees with the formula evaluated with $`\min(n, n_s)`$ within 3.2e-6; in
a pool with uniform roughness, bed load, bank erosion and abrasion of the bedrock are the same as with
`fluv_taufac` = $`(n_s/n)^2`$ within 5.6e-16 m).

### Turbulence in the wakes of stems (fn_vegturb)

Inside a forest the drag of the trees slows the flow, and the shear by the friction of the bed becomes smaller. The
turbulence of the vortices behind the stems, on the other hand, moves the sand of the bed. Flume experiments with arrays of
cylinders that emerge from the water have shown that the stem turbulence affects both the onset of sand motion and the
entrainment of suspended sediment, and that the bed load follows the combined energy of the turbulence of the bed friction
and of the stem wakes (summary in Tseng and Tinoco 2021[^tseng21]). A forest protects the sand or lets it be scoured,
depending on which of the two wins: slowing the flow or moving the sand.

The energy of the wake turbulence $`k_t`$ (per unit mass) has been estimated from the volume fraction of the stems $`\phi`$
and the drag coefficient $`C_D`$ (formula of Tanino and Nepf 2008[^tanino08jfm], as given in Eq. (25) of [^tseng21]). N is
the number of stems per unit area, $`d_t`$ the stem diameter and U the velocity. When 0.19 times the turbulent energy is
taken as the square of the shear velocity (Eq. (27) of [^tseng21]), the square of the shear velocity that acts on the sand
is the part of the bed friction plus a part proportional to the square of the velocity.

```math
u_{*s}^2 = \frac{g\,n_s^2\,U^2}{h^{1/3}} + c_t\,U^2,
\qquad
c_t = 0.19\,\frac{k_t}{U^2} = 0.19 \times 1.2\left[\frac{C_D\,\phi}{(1 - \phi)\,\pi/2}\right]^{2/3},
\qquad
\phi = \frac{\pi}{4} N d_t^2
```

In ENCflow, a map of the coefficient $`c_t`$ (dimensionless, 0 or larger) given as `fn_vegturb` adds the part of the
turbulence to the $`\tau_*`$ that moves the sand.

```math
\Delta\tau_* = \frac{c_t\,|\mathbf{V}|^2}{s\,g\,d}
```

- **Where it applies**: bed load (internal edges and open-boundary faces; single and mixed grain sizes) and the entrainment
  of suspended sediment (§4). At an edge, both $`c_t`$ and the velocity are the means of the cells on its two sides; at an
  edge where `fluv_stepcap = 1` caps the shear on a climbing step, the part of the turbulence is capped by the value of the
  supplying cell as well. The correction for the shear along the slope (§1) is applied to the sum with the friction part.
- **Where it does not apply**: the resistance of the flow does not change (give the drag of the trees separately with
  `fn_vegdrag1` of [vegetation drag](vegetation.md)). It is not added at the toe of eroding banks, in the capacity used for
  the abrasion of bedrock incision, in the feed at equilibrium concentration (`inflow_cs_eq`), in the test of which size
  classes can move in a debris flow, or in hillslope wash `f_wash` (§5). The $`u_*`$ that sets the vertical mixing of
  suspended sediment (the [settling coefficient](#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta) of §4)
  uses the flow roughness alone.
- **Relation to other settings**: `sed_rn`, `fluv_taufac` and `f_taupart = 1` act on the friction part only and leave the
  part of the turbulence unchanged. It cannot be combined with `f_taupart = 2` (which multiplies the transport itself) or
  with the sediment of the wave field `f_wfsed` (the run stops at the start). In cells that lost their trees by
  [Trees washed out and overturned](vegloss.md) (`fn_vegloss`), $`c_t`$ becomes smaller as well.

Usage:

- Make the raster of $`c_t`$ in pre-processing. Use the same N, $`d_t`$ and $`C_D`$ as for the drag $`C_D a`$
  ($`a = N d_t`$) of the trees ([steps from stand data](vegetation.md#2-making-c_da-from-stand-data)). Cells without trees
  are 0.
- Give it together with the drag of the trees. A run with the drag alone protects the sand of the forest floor too much. With
  the turbulence alone the velocity does not drop and too much sand moves (a warning appears at the start).
- The table gives a guide to the values. The two columns on the right are the shear including the turbulence relative to the
  friction part computed with a grain roughness of 0.012 (ratio at the same velocity; computed for this guide).

| Forest | N (stems/m²) | $`d_t`$ (m) | $`C_D`$ | $`\phi`$ | $`c_t`$ | depth 1 m | depth 3 m |
|---|---:|---:|---:|---:|---:|---:|---:|
| coastal forest of the example [tsunami_deposit](../../../examples/tsunami_deposit/en/README.md) | 0.1 | 0.2 | 1.25 | 0.0031 | 0.0042 | 4.0 | 5.3 |
| Japanese black pine coastal forest (50 years old; [stand data](vegetation.md#9-typical-values)) | 0.3 | 0.15 | 1.0 | 0.0053 | 0.0051 | 4.6 | 6.3 |
| dense forest of thick trees (channel C of [test/vegturb](../../../test/vegturb/en/README.md)) | 0.3 | 0.3 | 1.25 | 0.021 | 0.0152 | 11.8 | 16.6 |

- Where the forest floor is protected by grass, litter and roots and cannot be scoured, set the soil depth `sd` to 0 (only
  deposited sand moves). When it is not known whether the floor is bare sand or protected, compute both and read them as a
  range. In the coastal section of the example, the reduction of the sand on the lowland by the forest depends strongly on
  this difference ([tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)).

What it cannot do, and limits of accuracy:

- The formula was made from steady-flow flume experiments with arrays of thin cylinders; its range is a stem Re > 120 and a
  ratio of diameter to spacing < 0.56. Using it for stems some tens of centimetres thick and for the unsteady flow of a
  tsunami or a flood is an extrapolation. Vary the coefficient $`c_t`$ and check the range of the results.
- It is a formula for stems that emerge from the water. It does not suit submerged forests or grass. The turbulence of the
  layers of branches, leaves and prop roots is not included either (the formula uses only the stem diameter).
- The local scour by the vortices around the foot of the stems (horseshoe vortices) is not included. The original paper adds
  this part as a third term.
- The erosion and deposition in the one or two rows at the edge of a forest are set by the grid spacing, because the drag of the
  trees and the turbulence of the stems change within one cell. In the example
  [tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md) the rows at the edge were scoured about twice as deep as
  those around them, and with half the grid spacing the same rows, counted in cells, were affected. Read the depth of the scour a few
  rows inside the edge.
- The effect of the turbulence that strengthens the vertical mixing and slows the settling of suspended sediment is not
  included, nor is the binding of sand by roots.

Verification: [test/vegturb](../../../test/vegturb/en/README.md) (in a channel without trees and two channels with a forest,
the equilibrium concentration of suspended sediment agrees with the formula above within 2.4e-7 and the bed change by bed
load within 5.4e-7, including flow up a step and mixed grain sizes; it does not compare the formula of the coefficient itself
with experiments).

### Mixed grain sizes (f_bedmix)

The bed load is split into size classes $`k = 1..N`$ (grain size $`d_k`$, $`N`$ = 2 to 8) and the bed
composition is kept in one exchange layer and one substrate (Hirano type[^hirano71]). Its scope is an
exception to basic policy 6; there is no stratigraphy, and only the finest class is linked to the suspended
load (the design document is docs/mixed_sediment_plan.md).

![Mixed grain sizes: the interface rule of the exchange layer and the substrate (Hirano type) and the hiding function](../../figs/sediment_bedmix_en.svg)

Panel (a) shows how the layers and their compositions are kept and the interface rule in erosion and deposition;
panel (b) is the hiding function ("Transport rate" below).

- **State**: the exchange-layer composition $`F_k`$ (thickness $`L_e = \min(L_a, s_d)`$) and the substrate
  composition $`f_k`$ (thickness $`s_d - L_e`$). $`s_d`$ is the soil-layer (mobile-layer) thickness and
  moves together with $`z`$ as for a single size. The mean grain size of the exchange layer
  $`d_m = \sum_k F_k d_k`$ is the output Dm.
- **Transport rate**: the Shields number uses the same Manning closure and corrections as for a single size,
  $`\tau_{*k} = n^2 V^2 / (s d_k h^{1/3})`$. The critical value includes the hiding function (modified
  Egiazaroff[^egiazaroff65], Ashida and Michiue[^ashida72] eq. (31)): $`\tau_{*ck} = \tau_{*cm} \xi_k`$ with
  $`\xi_k = 0.85\, d_m/d_k`$ ($`d_k/d_m < 0.4`$) and
  $`\xi_k = \{\log_{10} 19 / \log_{10}(19 d_k/d_m)\}^2`$ ($`d_k/d_m \ge 0.4`$). The original eq. (31) is written
  for $`\tau_{ck}/\tau_{cm}`$; $`\xi_k`$ is its dimensionless form ($`d_m/d_k`$ times it). $`\tau_{*cm}`$ is
  fluv_tausc (default 0.05, the value Ashida and Michiue use for the mean size of a sand–gravel mixture). The rate
  has the form of their eq. (32), $`q_k = F_k\, \Phi(\tau_{*k}, \tau_{*ck}) \sqrt{s g d_k^3}`$ ($`\Phi`$ is the
  formula of f_qbform; taking the effective shear velocity equal to the shear velocity is the same simplification
  as for a single size). $`F_k`$ is taken from the supplying (upwind) cell; the $`d_m`$ of the hiding function is the mean
  of the two cells (the other cell if one side is bedrock or a fixed bed).
- **Direction of transport**: the coefficient of the bed-slope term becomes
  $`\gamma_k = (\mu_s \mu_k)^{-1/2} \sqrt{\tau_{*ck}/\tau_{*k}}`$ per class (the secondary-flow term is
  common). Coarser classes move down a transverse slope more easily, which gives sorting in the direction of
  coarse material on the outer bank and fine material on the inner bank of a bend (not tested
  quantitatively).
- **Exchange layer and substrate (Hirano equation)**:
  $`(1-\lambda)[\partial (L_e F_k)/\partial t + f_{Ik}\, \partial (z - L_e)/\partial t] = -\nabla \cdot \mathbf{q}_k`$.
  The interface composition $`f_{Ik}`$ is that of the substrate when the interface goes down and that of the
  exchange layer when it goes up. The substrate is one uniform mixture, and deposits are mixed into it. If the
  soil layer is thinner than the exchange layer, the exchange layer is the whole soil layer; when sediment
  deposits on a cell with zero soil depth, the exchange layer is made with the composition of the
  incoming sediment.
- **Discretization**: the single-size framework (edge fluxes → supply limiter → divergence) is applied per
  class. The outflow through each edge is capped by the amount in the supplying exchange layer,
  $`L_e F_k`$ (the class version of the single-size mobile-layer clamp), and the total outflow of each class
  from a cell is scaled down so that it does not exceed $`L_e F_k`$ either (the condition that the explicit
  scheme does not create negative fractions). The cap on bed change fluv_dzmax applies to the sum over the
  classes. The fluxes of bank erosion and repose collapse are split into classes with the composition of the
  supplying cell's exchange layer.
- **Link to the suspended load** (`f_suspend = 1`): class 1 (size $`d_1`$ = susp_d50) becomes the suspended
  load and also moves as bed load (bed load and suspended load are added as separate modes of transport; the
  transition of the split between them is not treated). The exchange with the bed is the equation of
  [§4](#4-suspended-sediment-f_suspend) with the equilibrium concentration multiplied by the exchange-layer
  fraction, $`\Delta h_s = w_f (F_1 C_{eq} - \beta C)\,\Delta t_w`$, where $`F_1`$ is the availability of
  pickup (the same idea as the $`\min(1, s_f/\min(L_a, s_d))`$ of the fines ledger f_bedfines; ENCflow's choice). The
  equilibrium-concentration feed of an inflow reach (`inflow_cs_eq`) is also multiplied by the $`F_1`$ of the
  exchange layer of the inflow cell (so that the inflow is in balance with the bed). One
  pickup takes at most the class-1 content of the exchange layer, $`(1-\lambda) L_e F_1/\mathrm{morfac}`$, and
  settling at most the suspended amount. The bed change $`\Delta z = -\mathrm{morfac}\,\Delta h_s/(1-\lambda)`$
  updates the exchange layer and the substrate by the Hirano equation as an exchange of class 1 only (when
  pickup lowers the interface the substrate composition comes in; when settling raises it, it rises with the
  exchange-layer composition). What is left suspended on a cell that dries also goes into class 1 of the
  exchange layer. The ledger puts what went to the suspended load (pickup − settling) into the class-1 bed
  balance, checks that it and the balance of the suspended load (stock Σ h_s × gv × wfrac × A and the inflow
  and outflow through open boundaries) close separately, and counts the exchange on both the bed side and the
  suspended side to check that they agree.
- **Other processes carried by edge fluxes**: depth-dependent creep (`creep_hstar` > 0) and wave-driven
  longshore transport (`f_wave_longshore`) split the total flux into classes with the composition of the
  supplying cell's exchange layer, as bank erosion and repose collapse do (equal mobility). Neither formula
  depends on grain size, so the landform change is the same as for a single grain size as long as one outflow
  does not exceed the content of the exchange layer. Representing the composition of the creeping soil by the
  exchange layer is a simplification. Rockfall and talus (`f_rockfall`) are carried with the composition
  removed from the top of the supplying column, in the order exchange layer → substrate → bedrock, and are not
  capped by the exchange-layer thickness (a collapse does not select grain sizes; ENCflow's choice). When only
  the soil layer collapses (`rf_bedrock = 0`) the supply is limited to the soil depth (as for a single
  size); with bedrock collapse (`rf_bedrock = 1`) the composition of the debris from bedrock is given by
  `rf_frac` (given data). The receiver deposits with the incoming composition (the Hirano interface rule), and
  the talus thickness is handled as for a single size. The balance of each class includes what bedrock added to
  the soil layer and what fell into sea cells. The swash transport (`f_wfswash`) stays stopped, because the wave
  stirring it requires (`f_wfsed`) is not available for mixed-size bed load yet.
- **Coupling with debris flow** (`f_debris = 1`): the solids of the flow $`h_s`$ are held as one column per
  class, $`h_{s,k}`$ ($`\sum_k h_{s,k} = h_s`$), and the shallow-water flow carries the columns one by one
  with the same transport equation as $`h_s`$. The ground elevation, the soil depth and the total $`h_s`$ are
  moved by the single-size procedures, and the debris-flow formulas (equilibrium concentration, resistance, rates of
  erosion and deposition) keep the representative size `db_d50` (ENCflow's choice). By default the exchange does not
  select grain sizes[^tnh90][^tny91]. Erosion (exchange $`\Delta h_s > 0`$) removes the thickness
  $`e = \Delta h_s/(1-\lambda)`$ from the top of the column, $`t_1 = \min(e, L_e)`$ from the exchange layer
  and the rest, $`t_2 = e - t_1`$, from the substrate, and puts it into the flow with that composition,
  $`(t_1 F_k + t_2 f_k)/e`$ (not capped by the exchange-layer thickness, as for rockfall). Deposition
  ($`\Delta h_s < 0`$, including the return of everything on dry cells and the low-speed coagulation) goes into the
  exchange layer with the composition of the flow in that cell, $`h_{s,k}/h_s`$ (and on to the substrate by the Hirano
  interface rule), and fluidisation (the slope-stability test `f_slide` and the instantaneous release `fn_dbinit`)
  enters the flow with the composition of the column over the fluidised thickness. With `f_dbsel` = 1 and
  2[^tinis00][^tnsk01], which limit the erosion of the Takahashi–Nakagawa laws (`f_dbed = 3`) to the movable size
  classes, let $`K_3 = \sum_{\rm movable} F_k`$ be the sum of the fractions of the movable classes in the exchange
  layer: the amount of class $`k`$ that enters the flow is $`K_3 F_k \Delta h_s`$ (1; the total is
  $`K_3^2 \Delta h_s`$) or $`F_k \Delta h_s`$ (2; the total is $`K_3 \Delta h_s`$), and 0 for the immobile classes.
  Only the movable classes of the exchange layer are removed (in proportion to their fractions), at most $`L_e K_3`$
  in one update (a limit of ENCflow). The composition of sediment entering through a boundary is given data
  (`inflow_csfrac`, `fn_inflow_csfrac`). The sources, the criterion for the movable classes, the mechanism by which
  surface coarsening stops the erosion, and where the width of the grain-size distribution matters and where it does
  not are on [the mass-flow page](massflow.md#coupling-with-mixed-grain-sizes-f_bedmix). The ledger
  counts the amount of each class that went from the bed to the flow on both the bed side and the flow
  side, and adds the stock of the flow (Σ h_{s,k} × gv × wfrac × A) and the exchange with the outside, to
  confirm that the bed and the flow each close separately (the same counting as in the suspended-load ledger;
  in cells with a building porosity gv < 1 the bed side also multiplies the exchange by gv and spreads it over
  the whole cell, so the two sides agree; §1).
- **Default exchange-layer thickness**: twice the $`D_{90}`$ of the initial (domain-mean) exchange-layer
  composition. The guidance in the literature is 1 to 2 times the $`D_{90}`$ of the surface layer[^parker04]; the
  default is its upper end (Parker 2008[^parker08] treats the factor as an order-one calibration value, and
  Hirano[^hirano71] used 1 cm, about the largest grain size). A thicker layer is more robust against the
  explicit-step limit and ill-posedness, and makes the armouring response slower. These are guidelines
  for gravel beds; for sand beds with dunes, there is a practice of relating the exchange-layer thickness
  to the dune height, as the depth mixed by passing dunes[^chavarrias19]. With a large landform acceleration
  (morfac) the per-class supply limiter fires often with the default thickness (in trial runs of the
  examples meander, meander_cutoff and delta, 5 cm made it fire 1/11 to 1/37 as often).
- **Limits of accuracy**: (1) the results depend on the exchange-layer thickness $`L_a`$ (an empirical,
  numerical parameter). (2) The Hirano active-layer equations can lose hyperbolicity (become ill-posed), for
  example when the bed degrades into a finer substrate, and oscillations are then known to grow faster as the
  grid is refined[^ribberink87][^stecca14][^chavarrias18]. This can occur on bimodal sand–gravel beds. The
  signs are a two-cell oscillation of the exchange-layer composition and results that change when the grid is
  refined. (3) No more than the content of the exchange layer moves in one update (also for depth-dependent
  creep and longshore transport; not for rockfall), so coarse updates hold the outflow back. If the end count "class supply limiter" is large, shorten dt_geomorph or thicken L_a.
  (4) The $`d_m`$ of the hiding function is the mean of two cells, so it is smeared by one cell where the
  composition changes abruptly. (5) The toe shear stress of the bank-erosion law is evaluated with a
  representative size (the domain-mean $`d_m`$ of the initial exchange layer). (6) Grain-size-dependent flow
  roughness and abrasion are not treated. Only class 1 is suspended (classes 2 and above are not), and the
  bed load and the suspended load of class 1 are added. (7) Coupled with debris flow, by default the way the debris
  flow moves and its rate of erosion do not depend on the width of the grain-size distribution (what
  matters is `db_d50`; with `f_dbsel`, which limits the erosion to the movable classes, the classes larger
  than the flow depth and those below the critical shear stress restrain the erosion, but the erosion by
  thin flows shallower than the grain size is underestimated). The difference between grain sizes matters for the bed load that moves the same bed
  and for where the sediment ends up. In a flow whose shear stress is far above the threshold of every
  class (during the breach of a landslide dam, for example) the bed load too carries all the classes almost
  in proportion to the composition, so giving a width hardly changes the results
  ([the mass-flow page](massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)). The accumulation of boulders
  at the front (grain-size sorting inside the flow) and the effect of fines becoming part of the
  interstitial fluid and raising the concentration are not represented. (8) Sediment deposited thickly (a
  debris-flow deposit, for example) is mixed uniformly with the existing substrate, leaving the thickness
  of the exchange layer (there is no stratigraphy; on bedrock the deposit keeps its own composition).
  (9) Coupled with debris flow the column of each class is carried separately, so where the composition of
  the flow varies in space the MUSCL limiter acts differently from carrying $`h_s`$ as one field (0.3 % of
  the landform change in a configuration of test/dbmix; with a uniform composition the two agree within
  round-off, and with first-order upwind, `f_scalar_scheme = 1`, they agree whatever the composition).
- **Verification** ([test/bedmix](../../../test/bedmix/en/README.md); the values are in the README):
  - Equal-size limit: a mixture with all classes set to the same size agrees with the single-size bed to round-off and its
    composition does not change. The configurations coupled with suspended load, with D84 of the resistance partition taken
    from the composition, with collapse (soil only, bedrock, into sea cells) and depth-dependent creep (a 0.5, 2 and 8 mm
    mixture) and with longshore transport (a 0.25, 0.5 and 1 mm mixture) also give a ground elevation that agrees with the
    single-size run to round-off. With D84 from the composition, the first step is bit-identical to a run given the D84 of
    the initial composition as a fixed value, and the two part as the composition changes.
  - Comparison with formulas: the lowering by static armouring without feed matches the theoretical
    $`L_a F_0/(1 - f_{\rm sub})`$, the decay rate of the fine fraction is 0.16 % smaller than the rate of the one-cell
    formula, and the outflow of each class is 1.0002 times eqs. (31) and (32). The debris that bedrock collapse adds to the
    soil equals the bedrock lowering × `rf_frac`.
  - Balances: the residual of each class balance (including what went to the suspended load, what the bedrock produced
    and what fell into sea cells) is 1e-15 to 1e-14 of the stock; the suspended balance closes too, and the exchange
    counted on the bed side and on the suspended side agrees (also in a configuration with rows of a 0.6 m channel width).
    The capacity feed fixes the bed and the composition of the inlet even when the per-class supply limiter fires there,
    and with the equilibrium-concentration feed of suspended sediment the class-1 fraction of the inflow cells hardly
    changes (0.0074 in 160 s).
  - Restart and parallel runs: a restart is bit-identical. For MPI, Run_MPI.sh compares np = 2 byte by byte with the
    serial run (the records in developer.md §123.7 and §152.5 have np = 1 to 4 byte-identical).
  - Flume experiment: in the comparison with the NILIM 1/100 movable-bed model of the Joganji River (case 2-1;
    [examples/joganji_flume](../../../examples/joganji_flume/en/README.md)), the area where the change exceeds 5 mm and
    the eroded volume are close to the measurements (a single size gives too much), while the location of the change
    (point-wise correlation 0.1 to 0.2) and the distribution of the surface grain size do not match: the computed surface
    loses its fines and becomes too coarse.
  - With debris flow ([test/dbmix](../../../test/dbmix/en/README.md)): with all classes of the same size and a uniform
    composition the run agrees with single-size debris flow plus bed load to round-off, and with different classes (of
    the same size) in the exchange layer and the substrate it agrees to round-off with the first-order upwind scheme
    (MUSCL gives a difference of 0.29 % of the bed change). When the run is carried on until the debris flow stops, the
    flow computation amplifies the round-off differences: the height of the deposit differs by at most 40 µm with the default
    routing of the bed load (`fluv_route = 1`) and by 0.1 to 2 cm with `fluv_route = 0` (this does not come from the treatment
    of the size classes). The per-class balances (bed and flow) close, and the per-class
    totals counted from conservation agree with the initial totals (including the configurations with fluidisation by the
    slope-stability check and with the Takahashi–Nakagawa law). The composition of a fully fluidised soil block,
    $`\{L_a A + (D - L_a) B\}/D`$, is kept everywhere in the flow and in the deposit, and after fluidising the upper half
    the exchange layer of the remaining soil takes the substrate composition. The class ratios of sediment fed through the
    boundary match the given composition in the inflow, the outflow and the deposit, and an inflow with a composition
    series matches the sum of the fractions over the steps. With `f_dbsel`, the class larger than the flow depth (1 m)
    never enters the flow, the surface fraction follows $`F(0) + f \Delta/L_a`$, and the erosion depth does not exceed the
    bound $`(1 - F(0)) L_a/f`$ = 14 mm. The erosion of one step agrees to round-off with $`K_3^2`$ times (`f_dbsel = 1`)
    and $`K_3`$ times (`f_dbsel = 2`) the size-blind formula, and where all classes can move the run is bit-identical to
    the size-blind run. A restart is bit-identical, and restoring into a configuration without debris flow (alternating
    runs) keeps the per-class totals. For MPI, Run_MPI.sh compares np = 2 byte by byte with the serial run.

### Wave-driven longshore transport (fn_wave)

Reasons and verification for the smoothing length, the shadowing by submerged bars and the river-mouth rule of [wave-driven longshore transport in the chapter](geomorph.md#wave-driven-longshore-transport-fn_wave) (the steps of one landform update and the figure are in the chapter).

**Give the smoothing length `wave_lsm`** (the default 0 is the kernel of cell
radius 2). Under high-angle waves (incidence above about 42°, the angle where the
formula shape $`\cos^{1.2}\alpha\,\sin\alpha`$ peaks) the shoreline roughness grows, which is physical, but the only length that selects
the growing wavelength is the smoothing cut-off, so the cell-radius kernel lines
up bars at the grid spacing. With σ given as a length of 2Δx or more the cut-off
no longer depends on the grid and the straight-shoreline linear theory is
roughly reproduced ([test/wave_shore](../../../test/wave_shore/en/README.md): with σ = 2Δx the low-angle decay rate is 1.03 and
the high-angle growth rate 0.80 of theory, the latter slowing to 0.56 in the second
2.5 h; grid-scale power 27 % → 5 %). Use
2Δx up to about a quarter of the surf-zone width W_b. Irregularities shorter than
σ are smoothed by the local slope term (coefficient β = `wave_bslp`, default 5; ENCflow's
own). It adds $`\beta\lvert q\rvert\nabla(h - h_s)`$ ($`h_s`$ is the smoothed depth) to the
longshore flux q and pushes sand to places deeper than their surroundings. The side to push to
does not depend on the direction of the drift, so a coast mirrored east to west gives the
mirror image (checked in test/wave_shore; for the difference from earlier versions see
[§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)). The gradient is
taken between the two neighbouring cells, so the term does not act on bumps in every other cell
(a wavelength of two cells). Bumps of this width remain on the shallow platform of a delta, where
sediment accumulates fast (in stage 4 of the example [delta](../../../examples/delta/en/README.md)
the rms difference from the surrounding mean is 0.2–0.4 m).

**Shadowing by submerged bars (`f_wave_shadow`)** reduces longshore transport
on the beach in the lee of a bar (mouth bar, lobe, breakwater). A wave that has
crossed a bar with crest depth h_c keeps at most γh_c, so the flux of the whole
lee column (inner beach included) is reduced by (h_c/h_trough)^{5/2}
(shallow-water energy flux ∝ H^{5/2}; the transmission treatment of a
breakwater in one-line models). Diffraction is not represented, so sand piles at
the updrift edge of the lee rather than at its centre, and the downdrift side
erodes. In the submerged breakwater case of test/wave_shore the bed change at
the lee centre drops to 0.23 times, the deposition at the updrift edge rises 2.3× and the
downdrift erosion 2.5×. The test uses the depth steps of the grid, so bars and
holes shorter than σ also shadow weakly (developer.md §84.15).

**`wave_vmax` is required at river mouths with a mobile bed**: once the
river's flow depth exceeds h_b the channel itself becomes a wave source,
longshore transport acts on bars and riffles inside the channel and the run
diverges ("Notes" in examples/delta/README.md). With `wave_vmax` set, cells
whose speed exceeds it are neither a source nor surf zone, so waves do not
enter the channel. Put the value between the river's flow speed and the speed
on the shoreline band (check the V output; e.g. 0.5 for 0.9 m/s in the channel
and 0.1 m/s on the delta front). During a flood the speed rises in front of
the mouth too, so waves pause there and resume at low flow. Verification:
[test/wave_river](../../../test/wave_river/en/README.md) (after 5 hours of bed change, the bed of the channel with the
rule differs from the run without waves by at most 0.0097 m, 0.004 of the 2.17 m difference without the rule; waves
still act on the sea side).

## 4. Suspended sediment (f_suspend)

**Transport.** The concentration $`C = h_s/h`$ is the solid volume per
water volume; the water-column advection is done inside the shallow water
step with the same edge fluxes as the water (the scheme is
`f_scalar_scheme` of [the advection explanation](advection.md) §7, by default
the link-wise MUSCL; a uniform concentration stays uniform by construction). By default the discharge that carries
the sand is rearranged into the links along the flow (`f_scalar_flux`;
[§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)). Without the rearrangement, a numerical
error that mixes sand with the neighbouring rows scours trenches along the flow more than it should. The exchange with the bed is
evaluated per cell at the landform update:

```math
\Delta h_s = w_f\left(C_{eq} - \beta\,C\right)\Delta t_w,
\qquad
\Delta z = -\frac{\texttt{morfac}}{1-\lambda}\,\Delta h_s
```

The first term is the entrainment $`E = w_f C_{eq}`$, the second the
settling $`D = w_f\,\beta\,C`$ (near-bed concentration factor $`\beta`$ =
`susp_beta`, default 1; [`f_suspbeta = 1`](#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta) varies it
with the strength of the flow). In dry cells ($`h \le d_d`$) all suspended sediment
returns to the bed. In channel cells with a cross-section shape σ the
exchange is multiplied by the wetted-width fraction $`\sigma(h)`$.
Combined with the two-way mode of [paddy-field storage](paddy.md) (`f_pd_exchange = 1`), the suspended sediment of the
water entering the paddy tanks from the surface (backflow through the outlets, filling over the levees) is deposited on
the bed of the cell with the same conversion (an original simplification; the water leaving the tanks is clear).

**Equilibrium concentration.** `f_esform` selects the formula. `f_esform` = 1 is the simple calibration
form $`C_{eq} = \texttt{susp\_esa}\,(\tau_*/\tau_{*c} - 1)`$, `f_esform` = 2 the Itakura–Kishi entrainment
formula[^itakura80], `f_esform` = 3 a pickup function for fast flows
([the subsection below](#pickup-in-fast-flows-f_esform--3)), and `f_esform` = 4 a sediment transport formula for rivers
([the one after it](#river-transport-formula-f_esform--4)). The Itakura–Kishi formula is

```math
C_{eq} = \frac{\max(q_{su}, 0)}{w_f},
\qquad
q_{su} = K\left[\frac{\alpha_*}{s+1}\,\frac{s\,g\,d}{u_*}\,\Omega - w_f\right],
\qquad
\Omega = \frac{\tau_*}{B_*}\,\frac{e^{-a'^2}}{\sqrt{\pi}\,\mathrm{erfc}(a')} + \frac{\tau_*}{B_*\eta_0} - 1,
\quad a' = \frac{B_*}{\tau_*} - \frac{1}{\eta_0}
```

$`K`$ = 0.008, $`\alpha_*`$ = 0.14, $`B_*`$ = 0.143 and $`\eta_0`$ = 0.5 are the
constants of the original formula and $`u_* = \sqrt{\tau_* s g d}`$.

For sand, choose from 2 to 4, which need no calibration. Use 4 for rivers and the breaches of their levees. For shallow,
fast flows such as tsunamis, use 3 and 4 and read the range of the two results. Use 1 for mud and for computations
calibrated to measurements.

**Settling velocity.** With `susp_wf` = 0 it is derived from the grain size
with Rubey's formula[^rubey33]:

```math
w_f = \left[\sqrt{\frac{2}{3} + \frac{36\nu^2}{s g d^3}} - \sqrt{\frac{36\nu^2}{s g d^3}}\right]\sqrt{s g d},
\qquad \nu = 10^{-6}\ \mathrm{m^2/s}
```

Rubey's formula does not apply to clay and silt flocs; for mud give the
effective settling velocity in `susp_wf` directly and read the simple form
$`E = w_f\,\texttt{esa}\,(\tau_*/\tau_{*c} - 1)`$ as the Partheniades erosion
law[^partheniades65] $`E = M(\tau/\tau_{ce} - 1)`$, calibrating `susp_esa`
and `susp_tausc`. The figure of how the settling velocity and the equilibrium-concentration formulas behave is in
[suspended sediment in the chapter](geomorph.md#suspended-sediment-f_suspend).

**Defaults.** `susp_d50` = 0.2 mm is fine sand, the representative grain
size of suspended load; `susp_esa` = 1e-4 is the coefficient of the simple
form, which has no published value (**empirical**;
[test/suspend](../../../test/suspend/en/README.md) also runs with this value, but does not calibrate it).
Verification: in the same test the total solid is conserved to round-off with `f_esform` = 1 and 2, the
equilibrium concentration in a uniform-flow channel agrees with the formula within 1.4e-6 and 1.5e-6, and the decay
rate of the adaptation agrees with the discretised prediction within 1.5e-5 and 3e-6.
With mixed grain sizes (f_bedmix), `susp_d50` is the size of class 1 and
pickup is multiplied by the class-1 fraction of the exchange layer
([mixed grain sizes in §3](#mixed-grain-sizes-f_bedmix)).

![Adaptation length of suspended sediment: distance to approach the equilibrium, L = q/(β w_f)](../../figs/sediment_adapt_en.svg)

Solving the exchange above in steady uniform flow, the concentration approaches the equilibrium $`C_{eq}/\beta`$
over the distance $`L = q/(\beta w_f)`$ ($`q = hV`$) (panel (a); configurations 3
and 4 of [test/suspend](../../../test/suspend/en/README.md) compare with the discretised prediction of this decay). $`L`$ does not depend on the entrainment
formula and is set by the settling velocity. Panel (b) plots $`L`$ against the grain size for $`q`$ = 1 m²/s: tens
of metres for fine sand, close to a grid spacing, and kilometres for silt and mud flocs, so mud travels far from where
it was entrained before it settles. The curves evaluate the expressions for illustrative values; they are not
computed results.

### Pickup in fast flows (f_esform = 3)

Most pickup formulas were made from channel experiments with velocities up to about 1.5 m/s. The flows of tsunamis and dike
breaches reach 2 to 6 m/s, and at these velocities a sand bed moves in several layers at once instead of grain by grain.
The dense sand near the bed damps the turbulence, and water drawn into the bed, which loosens as it shears, tightens the
sand, so the pickup does not grow as much as a formula for slow flows extended to these velocities. From experiments in a
pipe, in which water at 1.5 to 6 m/s eroded sand beds with grain sizes of 0.05 to 0.56 mm, van Rijn et al.
(2019)[^vanrijn19] gave the pickup function of van Rijn (1984)[^vanrijn84] multiplied by a damping $`f_D`$ in strong flows
(their eq. (5)).

```math
\frac{E}{\rho_s} = \alpha\,\sqrt{s g d}\;D_*^{0.3}\,f_D\left(\frac{\tau_*' - \tau_{*c}}{\tau_{*c}}\right)^{1.5},
\qquad
D_* = d\left(\frac{s g}{\nu^2}\right)^{1/3},
\qquad
f_D = \min\left(1,\ \frac{1}{\tau_*'}\right)
```

$`E`$ is the mass of sand leaving the bed per unit area and time, $`\rho_s`$ the density of the sand and $`\alpha`$ =
0.00033. $`\tau_*'`$ is the Shields number for the roughness of the grains, not the value from the whole flow resistance.
For $`\tau_*'`$ ≤ 1 the function is that of 1984 itself (experiments at 0.5 to 1.5 m/s with grain sizes of 0.1 to 1.5 mm),
which grows with the cube of the velocity. For $`\tau_*'`$ > 1 the growth weakens to a proportional one.

`f_esform` = 3 is this function. With $`C_{eq} = E/(\rho_s w_f)`$ the entrainment $`w_f C_{eq}`$ of the exchange equals
$`E/\rho_s`$. The coefficient $`\alpha`$ is given with `susp_esa` (the original 3.3e-4 if omitted) and the critical value
$`\tau_{*c}`$ with `susp_tausc`. Fixation (`f_fixation`) raises the critical value, as in the simple formula.

Usage:

- **Give the grain roughness.** $`\tau_*'`$ is the value for the roughness of the grains, so where the roughness of the flow
  contains the irregularities of the ground or the resistance of grass, give [`sed_rn`](#grain-roughness-sed_rn) (about
  0.012 for 0.2 mm sand). Without it the $`\tau_*`$ of the flow roughness is used as it is and the pickup comes out too
  large. It is not needed where the roughness of the flow is close to that of the grains, as in an experiment in a smooth
  channel.
- **Take the settling coefficient from the vertical profile.** The function is a gross pickup, obtained by adding the sand
  settling with the concentration near the bed back to the lowering of the bed. Combine it with `f_suspbeta = 1` (next
  subsection), which also settles the sand with the concentration near the bed. With the default $`\beta`$ = 1 the settling
  is too small and too much sand stays in suspension.
- Read the critical value from the Shields curve for the grain size (about 0.05 for 0.2 mm sand). Because of the form
  $`(\tau_*'/\tau_{*c} - 1)^{1.5}`$, doubling the critical value reduces the pickup to about one third.
- For 0.2 mm sand the equilibrium concentration is 11 to 23 times that of the Itakura–Kishi formula at the same
  $`\tau_*`$ ($`\tau_*`$ = 1 to 5; [figure in the chapter](geomorph.md#suspended-sediment-f_suspend), panel (b)).
  $`\alpha`$ has a range of ±30 % (original paper); add computations over this range to the result.

What it cannot do, and limits of accuracy:

- It is a function for beds of dense sand without clay, with a porosity of 0.40 ± 0.03. Loosely deposited sand erodes faster
  and beds with clay more slowly.
- In the experiments of the original paper it agrees with most of the measurements within a factor of 2, but for fine sand
  of 0.05 to 0.125 mm it gives about half of them. The measurements themselves have errors of 20 to 70 %.
- It depends on the bed shear stress of a uniform flow. The turbulence at the front of a bore and the vertical motion of
  flow falling over a dune or a levee are not included.
- Used without fitting in a flume experiment of a tsunami (example
  [tsunami_dune](../../../examples/tsunami_dune/en/README.md)), it gives 0.9 to 1.0 times the measured concentration and 80
  to 90 % of the scour behind the dune, but 1.5 to 2.6 times the sand carried inland in six of the nine experiments and 1.1
  to 1.9 times the dune erosion: too much. The Itakura–Kishi formula, on the contrary, gives too little (10 to 30 % of the
  concentration and 20 % of the scour or less).
- Used without fitting in a hydraulic experiment of a tsunami entering a harbor (mov_vr_beta of the example
  [tsunami_harbor](../../../examples/tsunami_harbor/en/README.md#sensitivity); grain size 0.08 mm), it gives 1.1 times the
  measured eroded volume, 0.8 times the deposited volume and 1.0 times the deposition in the harbor (the Itakura–Kishi
  formula with the same settling coefficient: 0.8, 0.6 and 0.7 times). The scour at the tips of the breakwaters and the
  deposition at the centre of the eddy agree with neither.
- **In deep rivers the sand concentration comes out about 100 times the measured one.** In the Mississippi River during
  the 1993 flood (Thebes, 11 m deep, mean velocity 2.2 to 2.5 m/s), the sand in the measured suspended sediment was 0.07 to
  0.22 g/L in the mean of the cross-section (calculated from the values of four days in Table 2 of Holmes 1996[^holmes96]). Applied
  to the same depth and velocity (a trial with `sed_rn` and `f_suspbeta = 1`), this formula gives an equilibrium concentration of
  13 to 21 g/L for the median size of the bed sand, 0.45 mm (60 to 300 times the measurements), and 81 to 109 g/L for 0.2 mm. The likely reason is that the pickup of
  the formula is the value at the surface of the bed, where most of the sand settles again within a thin dense layer just above
  the bed. The concentration profile of `f_suspbeta` does not represent this layer and overestimates the sand spread over the
  whole depth. In shallow flows, such as the tsunami experiments above, the difference is not noticeable. For rivers and the
  breaches of their levees use `f_esform = 4` (next subsection).
- Combined with the wave-driven sediment (`f_wfsed`), $`\tau_*'`$ includes the part of the waves. The function was made from
  experiments without waves, and the accuracy of this combination has not been checked.

Verification: [test/suspbeta](../../../test/suspbeta/en/README.md) (the equilibrium concentration in three channels with
uniform flow agrees with the formula within 4.5e-6 both with and without the damping, and also with mixed grain sizes). The
combination with fixation is in [test/fixation](../../../test/fixation/en/README.md).

### River transport formula (f_esform = 4)

In rivers, the suspended sediment that passes through a width of 1 m in one second, $`q_s`$, has been measured widely. In a
flow that has reached equilibrium the depth-mean concentration is $`C_e = q_s/(U h)`$ ($`U`$ is the depth-mean velocity and
$`h`$ the depth), so a transport formula fitted to river measurements gives the equilibrium concentration without an
assumption on the concentration near the bed or on the vertical profile. The simple formula of van Rijn[^vanrijnsimple] was
fitted to measurements in rivers and estuaries and uses only the velocity, the depth and the grain size (in flows without
waves).

```math
q_s = \alpha\,U\,d\,M^{2.4}\,D_*^{-0.6},
\qquad
M = \frac{U - U_{cr}}{\sqrt{s g d}},
\qquad
U_{cr} =
\begin{cases}
0.19\,d^{0.1}\log_{10}(2h/d) & (d \le 0.5\ \mathrm{mm})\\[2pt]
8.5\,d^{0.6}\log_{10}(2h/d) & (d > 0.5\ \mathrm{mm})
\end{cases}
```

$`d`$ is the median size of the sand and $`U_{cr}`$ the velocity at which it begins to move (the numbers are for $`d`$ and
$`h`$ in m and velocities in m/s). In this form of $`U_{cr}`$ the 90 % size is taken as $`2d`$, as in the original document.
$`\alpha`$ is 0.012.

`f_esform` = 4 is this formula. The entrainment is $`E = w_f\,\beta\,C_e`$, so the concentration that balances the settling
$`w_f\,\beta\,C`$ is $`C_e`$ whatever the settling coefficient β (`susp_beta`, `f_suspbeta`). β only decides the distance
over which the flow approaches the equilibrium. The coefficient $`\alpha`$ can be changed with `susp_esa` (0.012 if omitted).
The value of $`\log_{10}`$ is not allowed below 1 (where the depth is less than 5 grain sizes; original to ENCflow).

Usage:

- **Use it for rivers and the breaches of their levees.** It differs from the pickup formulas (2 and 3) in three ways.

  - It also carries sand in slow flows. $`U_{cr}`$ is around 0.4 m/s for 0.25 mm sand. With the grain roughness, the
    Itakura–Kishi formula is zero for 0.25 mm sand below about 1.6 m/s at a depth of 3 m and about 2.1 m/s at 13 m. The
    neighbours of a trench where the flow gathers are then not eroded, and the trench does not widen
    ([limits in the chapter](geomorph.md#what-it-cannot-do-and-the-limits-of-accuracy)).
  - The choice of the grain size does not change the result greatly.
  - In a large river it is closer to the measured concentration than the other formulas. Equilibrium concentrations at the
    depth and velocity of the Mississippi River measurements above (a trial, in g/L; 2 and 3 with the grain roughness, 3 also
    with `f_suspbeta = 1`):

  | Grain size | Measured (sand only) | `f_esform` = 2 | `f_esform` = 3 | `f_esform` = 4 |
  |---|---|---|---|---|
  | 0.45 mm (median size of the bed sand) | 0.07 to 0.22 | 0 | 13 to 21 | 0.45 to 0.61 |
  | 0.25 mm | — | 0.9 to 2.0 | 46 to 71 | 0.72 to 0.98 |
  | 0.2 mm | — | 3.5 to 5.4 | 81 to 109 | 0.86 to 1.2 |

- **The scoured volume and width depend less on the choice of the grid.** In a trial of 10 days of flow through a breach onto
  flat sand with this formula and the default rearrangement of the discharge that carries the sand
  ([§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)), changing the direction of the grid (axis,
  45°) and the grid spacing (100 m, 50 m) changed the scoured volume by only 1 % and the width by 5 %. With the Itakura–Kishi
  formula and without the rearrangement (`f_scalar_flux = 0`) the volume differed by a factor of 1.4 (developer.md §254).
- It needs no roughness. The grain roughness `sed_rn` and the critical value `susp_tausc` are not used in this formula.
- Fixation (`f_fixation`) multiplies $`C_e`$ by $`1/(1 + c_\tau a)`$, as with the Itakura–Kishi formula. The correction for the
  shear along the slope is applied by converting it to the velocity that gives the same shear. It can also be used with mixed
  grain sizes and with the equilibrium feed (`inflow_cs_eq = 1`).

What it cannot do, and limits of accuracy:

- The original document compares the formula with measurements at depths of 1 to 11 m, grain sizes of 0.2 to 0.4 mm and
  velocities up to about 2.4 m/s. Outside this range it is an extrapolation. The original document gives 0.008 to 0.012 as the range of the
  coefficient. For sand finer than 0.1 mm the result is somewhat too small. A warning is given at the start if the grain size
  is outside 0.1 to 2 mm. It cannot be used for mud.
- In the river above it gives 3 to 9 times the mean of the measurements (0.13 g/L). It is closer than the other formulas, but
  its accuracy is still about an order of magnitude.
- An example outside the range: in a trial without fitting in the flume experiment of a tsunami (example
  [tsunami_dune](../../../examples/tsunami_dune/en/README.md); depths of 0.1 to 0.5 m, velocities of 2 to 4 m/s), the
  concentration was 0.63 to 0.91 times and the scour behind the dune 0.98 to 1.05 times the measurements, while the erosion of
  the dune (1.2 to 2.2 times) and the sand carried inland (1.3 to 2.3 times in six of the nine experiments) were too large.
- It is not a formula made from measured pickup. The entrainment is worked back from the equilibrium concentration and the
  settling, so where the flow strengthens suddenly, the rate of entrainment depends on the choice of β.
- In long computations of scour on uneven ground, deep strips one or two cells wide appear within a widely scoured area,
  because the erosion of underwater slopes from the side is not computed
  ([example breach_mississippi](../../../examples/breach_mississippi/en/README.md)).
- The thinner the water, the lower $`U_{cr}`$ is (for sand of 0.25 mm, 0.36 m/s at a depth of 3 m and 0.11 m/s at 3 mm), so
  sand is entrained even at the tip of the water that has just wetted the ground. In cells so shallow that the fraction settled
  in one update, $`w_f\beta\Delta t/h`$, exceeds 1, the concentration can rise far above the equilibrium
  ([because the exchange is updated explicitly](#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta)).
  The warning that the volume fraction exceeded 0.1 can come from these thin tips alone (comparing the map output `Hs`
  (`f_out_hs`) with the depth shows where). In the example breach_mississippi, the fraction exceeds 1 in 32 to 79 % of the wet
  cells with sand, but they carry only 0.4 to 4 % of the sand.
- It cannot be combined with the wave-driven sediment (`f_wfsed`) or the turbulence in the wake of trunks (`fn_vegturb`); the
  run stops at the start.

Verification: [test/suspbeta](../../../test/suspbeta/en/README.md) (the equilibrium concentration in three channels with
uniform flow agrees with the formula within 5.1e-6, also with mixed grain sizes and with the equilibrium feed; the transport
agrees with the worked example of the original document).

### Settling coefficient and the vertical concentration profile (f_suspbeta)

The amount of suspended sediment is expressed by its depth-mean concentration $`C`$, but the sand that settles to the bed is
that of the concentration just above it, $`c_b`$. In a steady uniform flow in which the settling balances the upward
diffusion by turbulence, the concentration increases towards the bed; if the vertical diffusivity $`k_z`$ is uniform over the
depth, the profile is the exponential $`c = c_b\,e^{-w_f z/k_z}`$ (eq. (8) of Fujii et al. 2009[^fujii09]). Its depth mean
gives the ratio of the concentration at the bed to the depth-mean concentration

```math
\beta = \frac{c_b}{C} = \frac{a}{1 - e^{-a}},
\qquad
a = \frac{w_f\,h}{k_z}
```

(eq. (10) of the same paper). The stronger the flow and the finer the sand, the closer it is to 1 ($`a \to 0`$, uniform over
the depth); as the flow weakens it grows and approaches $`a`$ (the sand gathers in a thin layer just above the bed). The curve
and the profiles are in Figures 1 (c) and 2 (a) of [test/suspbeta](../../../test/suspbeta/en/README.md).

By default $`\beta`$ is the constant `susp_beta` (= 1). With `f_suspbeta = 1` it is evaluated with the formula above in every
cell at every exchange with the bed. The vertical diffusivity is $`k_z = c_k\,\kappa_K\,u_*\,h`$ (eq. (9) of Fujii et al. 2009;
$`c_k`$ = `susp_ck`, default 0.2; $`\kappa_K`$ = 0.4 is the von Kármán constant), so $`a = w_f/(c_k\,\kappa_K\,u_*)`$, with the
friction velocity from the flow roughness n, $`u_* = \sqrt{g}\,n\,|\mathbf V|/h^{1/6}`$ (the
[grain roughness](#grain-roughness-sed_rn) `sed_rn` and the correction for the shear along the slope are not applied). For
$`u_* \to 0`$, $`a`$ is capped at 1e6 (original; it avoids an overflow). The profile is the one used by the secondary-flow
transport in the next subsection.

Usage:

- The entrainment $`E = w_f C_{eq}`$ does not change; only the settling $`D = w_f\,\beta\,C`$ increases (with the river
  transport formula, `f_esform = 4`, the entrainment is also multiplied by β and the equilibrium concentration does not
  change). The equilibrium
  depth-mean concentration falls to $`C_{eq}/\beta`$ and the distance of approach to it to $`q/(\beta w_f)`$, so where the flow
  weakens (the far end of a tsunami run-up, a river entering a lake or the sea, a floodplain) the sand is deposited
  sooner. For the default fine sand, 0.2 mm ($`w_f`$ = 2.5 cm/s), $`\beta`$ is 1.6 at $`u_*`$ = 0.3 m/s, 3.3 at 0.1 m/s and 10 at
  0.03 m/s. For mud flocs it is small: even at $`u_*`$ = 0.03 m/s it is 1.2 for $`w_f`$ = 1 mm/s and 1.02 for 0.1 mm/s.
- Combine it with the Itakura–Kishi formula (`f_esform = 2`), the van Rijn pickup function (`f_esform = 3`) or the river
  transport formula (`f_esform = 4`). If the
  `susp_esa` of the simple formula (`f_esform = 1`) keeps a value calibrated with the default $`\beta`$ = 1, the equilibrium depth-mean concentration falls to $`1/\beta`$ of it, so
  calibrate it again.
- The equilibrium feed (`inflow_cs_eq = 1`) supplies $`C_{eq}/\beta`$ of the inflow cell (it does not divide by a constant
  `susp_beta`; with the river transport formula it supplies $`C_e`$).
- It cannot be combined with `susp_beta` ≠ 1 or with the wave-driven sediment `f_wfsed` (the profile does not include the
  vertical mixing by waves); the run stops at the start. It can be combined with mixed grain sizes, the bookkeeping of
  the fines, the secondary-flow transport and `susp_cmax`.

What it cannot do, and limits of accuracy:

- The equilibrium profile is assumed at once. In reality, after the flow weakens it takes about the time in which the sand
  falls through the depth, $`h/w_f`$ (40 s for fine sand in 1 m of water), until the dense layer near the bed has formed.
  Where the flow stops suddenly (the end of a backwash, behind a bore) the settling is overestimated, and the suspended
  sediment of a cell with zero velocity settles completely at the next exchange.
- The profile with a vertical diffusivity uniform over the depth and $`c_k`$ = 0.2 is the form used in a computation of a
  tsunami experiment in a harbour. It has not been checked against measured concentration profiles of tsunamis or
  rivers.
- The exchange is updated explicitly. In cells where the fraction settled in one update, $`w_f\beta\Delta t/h`$, exceeds 1
  (thin flows), the concentration swings around the equilibrium; above 2, entrainment and complete settling alternate
  at every exchange (the total solid is conserved).
- It does not apply to the settling of the particulate phase in [water quality](wq_models.md) (`wq_kd`), which keeps the
  settling velocity $`w_f`$.

Verification: [test/suspbeta](../../../test/suspbeta/en/README.md) (in uniform-flow channels, the equilibrium
concentration at 27 points agrees with the value of the formula within 5.1e-6 and the decay rate of the adaptation with the
discretised prediction within 3.7e-4; in a closed box the total solid is conserved to round-off).

### Dispersion of suspended sediment (susp_disp_l, susp_disp_t)

A depth-mean computation loses the mixing by which turbulence spreads the sand across the flow, and the dispersion by which
the difference in velocity between the surface and the bed spreads it along the flow. Both can be added with a diffusivity
proportional to the depth × the friction velocity, $`h u_*`$. The typical strengths and their sources are the same as for
water quality ([§7.1 of the water-quality explanation](wq_models.md#7-horizontal-mixing)): across the flow 0.15 to 0.24
times in a straight channel and 0.6 times in a gently curving river, along the flow 5.93 times.

Write in `susp_disp_t` (across the flow) and `susp_disp_l` (along the flow) how many times $`h u_*`$ to use. Nothing is added
if they are omitted. With `susp_disp_t` alone the strength is the same in all directions. The computation, the faces that
pass no substance and the treatment of the upper limit set by the time step are the same as for the
[dispersion of water quality](wq.md#river-dispersion-wq_disp_l-wq_disp_t).

Usage:

- Use it in the default computation (`f_scalar_flux` is 1;
  [§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)). With `f_scalar_flux = 0` the numerical
  diffusion of the grid is far larger, and the value you give does not show in the result (49 times the given value in a test
  with cells of 10 m).
- It matters in computations where the mixing reaches farther than a cell. The width reached in a time $`t`$ is
  $`\sqrt{2 D_T t}`$, about 20 m while the water travels 2 km in a river 3 m deep flowing at 2 m/s. It matters for rivers with
  cells of a few metres and for the deposits at the edges of sandbars and vegetation, and can be left out with cells of 100 m.
- `susp_disp_l` matters for the spreading, ahead and behind, of turbid water that flows in for a short time. It hardly affects
  the shape of the bed.

The limits are those of the dispersion of water quality (one pair of values for the whole domain; a large `susp_disp_l` for a
river one cell wide also acts on the floodplain). In strongly curved rivers the mixing across the flow is larger than these
values. The directed transport that carries sand towards the inside of a bend is not mixing; use the
[secondary-flow transport](#secondary-flow-transport-of-suspended-sediment-susp_secflow) for it.

Verification: [test/scalarflux](../../../test/scalarflux/en/README.md) (the spreading across the flow of extra sand released in
the middle of a uniform-flow channel is 0.9995 times the theory). The part along the flow is checked with water quality, which
uses the same computation, in [test/wqdisp](../../../test/wqdisp/en/README.md).

### Secondary-flow transport of suspended sediment (susp_secflow)

By default suspended sediment moves with the depth-mean velocity, and the effect of the secondary flow in bends and
eddies, where the flow near the bed turns toward the inside, is not included. With `susp_secflow = 1`, suspended
sediment moves with the depth-mean velocity $`\mathbf u = (u, v)`$ plus a velocity $`\mathbf u_d`$.

```math
\mathbf u_d = \alpha_s\,r\,(-v,\ u),
\qquad
r = N_*\,h\,\kappa,
\qquad
\alpha_s = 1 - 2\left(\frac{1}{a} - \frac{1}{e^{a} - 1}\right),
\qquad
a = \frac{w_f}{c_k\,\kappa_K\,u_*}
```

$`r`$ is the same near-bed transverse velocity ratio as in [direction of transport](#direction-of-transport-bend-correction)
in §3, with the same coefficients `sec_nstar`, `sec_rmax` and `sec_vmin` (it can be used without `f_secflow`).
$`(-v, u)`$ is the velocity rotated 90° to the left, so $`\mathbf u_d`$ points to the inside of the bend or eddy whichever
way the flow turns.

$`\alpha_s`$ takes the vertical concentration profile as the equilibrium exponential profile $`c \propto e^{-a z/h}`$ with
a vertical diffusivity $`k_z = c_k\,\kappa_K\,u_*\,h`$ (Fujii et al. 2009[^fujii09], eqs. (8)–(10); $`c_k`$ =
`susp_ck`, default 0.2; $`\kappa_K`$ = 0.4 is the von Kármán constant) and the vertical profile of the secondary flow
as a straight line from $`rU`$ at the bed to $`-rU`$ at the surface (our own simplification); it is the depth integral
of their product, the transverse transport, divided by $`r\,U\,C\,h`$ ($`U = |\mathbf u|`$, $`C`$ the depth-mean
concentration). The secondary flow has a zero depth mean, so it carries no sediment whose concentration is uniform in
the vertical ($`a \to 0`$, $`\alpha_s \to 0`$), and the more the suspended sediment gathers at the bed
($`a \to \infty`$), the more it rides on the near-bed flow ($`\alpha_s \to 1`$). The friction velocity is the Manning
one, $`u_* = \sqrt{g\,n^2\,U^2/h^{1/3}}`$ (without the correction for shear along a slope). The velocity
$`\mathbf u_d`$ is computed from the depth and velocity at the start of each step and added to the edge fluxes of the
suspended-sediment advection as the mean of the two cells. The transport stays conservative, so the total solids are
conserved. When the amount leaving a cell in one step would exceed what the cell holds, it is reduced to that amount
(the same limit as in §8.4 of the
[wave field explanation](wavefield_models.md#84-form-of-the-suspended-and-bed-load-transport)).

What it cannot do and the limits of accuracy:

- It is an equilibrium model. It does not represent the lag with which the secondary flow grows at the entry of a bend
  and decays at its exit, nor a vertical concentration profile out of equilibrium.
- $`r = N_*\,h\,\kappa`$ is an equilibrium relation for gently curved flows (small $`h\,\kappa`$). Where the curvature
  is large, as in an eddy, $`|r|`$ reaches the upper limit `sec_rmax`, and the secondary flow may be overestimated. The
  saturation correction for sharp bends (`sec_sat = 1`; [direction of transport](#direction-of-transport-bend-correction)
  in §3) weakens it, but the correction is a formula derived from flows in curved channels, and its only use in an eddy
  is one flume experiment of a harbor (next item).
- In a closed eddy, the suspended sediment keeps being gathered towards the centre. The horizontal diffusion of the
  concentration of the suspended sediment is not computed, and the model assumes a dilute concentration. By default the
  concentration has no upper limit, and a warning at the end of the run reports a volume fraction above 0.1 (see
  [dense suspended sediment](#dense-suspended-sediment-susp_cmax) below). In a flume experiment of a harbor (the
  sensitivity case of the example [tsunami_harbor](../../../examples/tsunami_harbor/en/README.md#sensitivity)), the volume
  concentration rose to 0.96 in a few cells at the centre of the eddy and settled at once, and the bed rose above the
  water surface (the measurement shows a deposit of about 1 cm). With the saturation correction added, the volume
  concentration stayed below 0.1 (at most 0.07 in the 10 s outputs), and the deposition in the middle of the harbor
  became 0.85 cm (measured 0.73 cm). The coefficients stay at their defaults and are not fitted to this experiment.
- The straight vertical profile of the secondary flow is a simplification, and the values of $`\alpha_s`$ have not been
  compared with experiments or observations.
- The curvature is evaluated only in cells whose four neighbours are all wet, so $`\mathbf u_d = 0`$ in cells touching
  a wall, a bank or the waterline.
- Numerical diffusion of the advection acts against the secondary-flow transport. Use the default MUSCL
  (`f_scalar_scheme = 3`). With first-order upwind (`f_scalar_scheme = 1`) the computed amount on the judged circles
  of the verification below drops to 0.87–0.91 times the theory.
- It cannot be combined with mixed grain sizes (`f_bedmix`), wave-field sediment (`f_wfsed`) or nesting (`fn_nest`)
  (the run stops at the start).

Verification: [test/secsusp](../../../test/secsusp/en/README.md) (in a rotating flow in an annular channel, the amount
that crossed circles of radius 14–15 m, at least 2 m from the walls, inward in 300 s is 0.989–0.996 times the theory
($`c_k`$ = 0.2) and 0.993–0.999 times ($`c_k`$ = 0.8); without the transport it is at most 0.2 % of the theory, and the
residual of the total solids is of order 1e-16 m³. On circles near the walls it is smaller than the theory: 0.43 times
1 m from the inner wall). Without rearranging the discharges carried by the flow velocity (`f_scalar_flux = 0`) it stays
the same, 0.993–1.000 times. The configuration with the saturation correction is described under
[direction of transport](#direction-of-transport-bend-correction) in §3.

### Dense suspended sediment (susp_cmax)

The exchange equation and the transport assume a dilute concentration at which the suspended sediment does not affect
the flow or the settling. As the concentration rises, the particles hinder each other and settle more slowly
($`w_f(1 - \phi)^{4.65}`$ of Richardson and Zaki[^rz54]: 39 % slower at a volume fraction $`\phi`$ = 0.1), and the
density of the flow changes; neither is computed. Therefore, if the volume fraction $`\phi = h_s/(h + h_s)`$ before the
exchange with the bed exceeds 0.1 in any cell update, a warning at the end of the run reports the number of such
updates with the maximum value and its time (0.1 is our own guideline).

`susp_cmax` sets an upper limit $`c_{max}`$ on $`\phi`$. At each exchange with the bed, the part of $`h_s`$ after the
exchange above $`c_{max}\,h/(1 - c_{max})`$ is moved to the bed on the spot (the same treatment as cmax in XBeach[^xbeach];
the XBeach default is 0.1). The number of cell updates in which this happened is reported as a warning at the end of the
run. The value must satisfy $`0 < c_{max} \le 1 - \lambda`$ ($`\lambda`$ = `fluv_porosity`); by default there is no limit.

What it cannot do and the limits of accuracy:

- The limit is a simple treatment that settles the excess on the spot; it does not represent the slower settling, the
  density effects or high-concentration flows (for debris flows and mudflows see
  [debris flow, slope failure and moving bed layer](massflow.md)).
- The limit acts only at the exchange with the bed (every `idt_geomorph` steps), and the volume fraction can exceed it
  during the advection of suspended sediment.
- The limit hides errors of the mechanism that raised the concentration (such as the strength of the secondary-flow
  transport). When the warning appears or the limit acts, first check what raises the concentration (the grid, the
  coefficients, the saturation correction).
- With mixed grain sizes (`f_bedmix`) the limit cannot be used (the run stops at the start), and the warning does not
  appear.

Verification: the cap configuration of [test/secsusp](../../../test/secsusp/en/README.md) (the limit of 0.002 acts only
in the cells in front of the inner wall, the volume fraction stays at or below the limit in all 31 outputs, and the
amount that crosses the judged circles agrees with the configuration without the limit to within 0.11 %; the residual of
the total solids is of order 1e-16 m³). The 0.1 warning has no verification case; it is seen to appear in mov_lin_ssec
of the example [tsunami_harbor](../../../examples/tsunami_harbor/en/README.md#sensitivity) (the volume fraction at the
centre of the eddy rises to 0.96).

## 5. Hillslope erosion (f_wash)

Wet ($`h > d_d`$) cells outside channels ($`r_w = 0`$) release sediment by
raindrop and sheet erosion into the suspended load $`h_s`$ (`f_suspend` is
required).

```math
E = k_r\,P + k_f\,\max\!\left(\frac{\tau_*}{\tau_{*c}} - 1,\ 0\right)
\qquad[\mathrm{m/s},\ \text{solid volume}]
```

$`P`$ is the rainfall intensity reaching the ground, $`k_r`$ (`wash_kr`,
dimensionless) the detached volume per rainfall and $`k_f`$ (`wash_kf`, m/s)
the coefficient of sheet erosion linear in the excess shear, with
$`\tau_*`$ evaluated with the suspended grain size. It is a USLE-type
empirical law written with the grid variables; the defaults 0.01 and
1e-5 m/s (when neither is given; giving only one sets the other to 0) are the values of
[test/wash](../../../test/wash/en/README.md) (**empirical, to be calibrated**). The detached volume is subtracted from
$`z`$ and $`s_d`$ co-movingly and erosion stops at $`s_d = 0`$ (exposed
bedrock). Outside channels the entrainment $`E`$ of the suspended load and
the $`k_f`$ term overlap conceptually; when both are used, manage the
overlap through the calibration.
Combined with [paddy-field storage](paddy.md) (`fn_paddy`), the rain on paddy fields falls into the paddy tanks (the ponded
water on the fields), so the raindrop term $`k_r P`$ is multiplied by "1 − paddy area fraction" (the sheet erosion term
stays over the whole cell).
Verification: [test/wash](../../../test/wash/en/README.md) (a water mound collapses in a closed domain under rain: the
residual of the total solid is 0 and the co-moving update of $`z`$ and $`s_d`$ agrees to round-off).

**Width scale (`wet_lw`).** Sheet erosion and entrainment are both
proportional to $`\tau_*`$, and the positive feedback that erodes only the
one cell where the flow has gathered has no length scale, so the width and
spacing of gullies are set by the grid spacing. When `wet_lw` $`= \ell_w`$
is given, the detachment depth $`e_j`$ evaluated per cell is spread with a
Gaussian kernel $`K`$ of standard deviation $`\ell_w`$ before it is applied
to the bed ($`\Delta z_i = -\sum_j K_{ij}\,e_j`$; the kernel is symmetric and
the shares that would fall outside the domain or on sea cells are returned
to the source cell, so $`\sum_i \Delta z_i = -\sum_j e_j`$). Where the soil layer of a receiving cell is thinner
than the depth handed to it, the shortfall is not eroded but lost, and its volume is reported at the end (when it
is 0 the total solid is conserved). The depth is subtracted whatever the height of the receiving cell and even where
water has ponded and the flow has stopped, so low cells at the foot of a cliff can be cut deeper than their
surroundings (the pits next to the sea in result 5 of
[examples/badland_storm](../../../examples/badland_storm/en/README.md)). The suspended sediment $`h_s`$ enters the source cell $`j`$.
$`\ell_w`$ is the width of the rills (flow paths), approximated as a fixed
value independent of discharge. The figure of where it acts (sharing with dry-slope erosion and channels), the detachment rate and the shape of
the kernel is in [hillslope erosion in the chapter](geomorph.md#hillslope-erosion-f_wash).
Verification: [test/wetlw](../../../test/wetlw/en/README.md) (with `wet_lw = 3 m` the grid-scale roughness of the
erosion depth is 0.178 times that without `wet_lw` and the total erosion 1.002 times, and the total solid is
conserved).

## 6. Dry-slope erosion (f_splash)

Valley formation on highly permeable slopes without surface flow
(badlands, cliffs of pyroclastic cones) is parameterised as a sub-grid
process acting on dry ($`h \le d_d`$) cells outside channels. This erosion
law (including the hollow amplification and the correlation length of the
curvature) is an **original formulation** by the ENCflow developer and has
not been published as a paper. The papers cited below are sources for the
phenomena the law aims to represent and for the theory it is compared with;
the form of the equation and its coefficients were not derived from them.

```math
E = P\left[k_r\,(1 + c_a\,\kappa) + k_t\,(1 + c_b\,\kappa)\,S^{h}\right],
\qquad
\kappa = \max(\nabla^2 z, 0),
\qquad
\Delta z = -\frac{E\,\Delta t_s}{1-\lambda}
```

$`E`$ is the erosion rate as a solid volume. The slope $`S`$ is, by default (`spl_sgrad = 1`), the largest downhill
slope to the 8 neighbours (steepest descent; a cell on a ridge crest is also eroded by the slopes on both sides), and
with `spl_sgrad = 0` the central-difference $`|\nabla z|`$.
The first term is raindrop splash (active on a plateau too), the second
the slope-dependent erosion by grain aggregates rolled by raindrops
[^trottet25] and by sub-grid rills; the positive feedback in concave
terrain ($`\kappa > 0`$; `spl_ca`, `spl_cb`) grows valleys. The detached
sediment cannot be carried without flow, so it is **exported out of the
system** (the total is reported at the end) and $`z`$, $`s_d`$ are reduced
co-movingly. Combined with [paddy-field storage](paddy.md) (`fn_paddy`), the rain on paddy fields falls into the paddy
tanks, so $`E`$ is multiplied by "1 − paddy area fraction". Figures of where the terms act, the positive feedback of
valleys, the length of the valley spacing and the strata are in
[dry-slope erosion in the chapter](geomorph.md#dry-slope-erosion-f_splash).

**Valley spacing (`spl_lc`).** A concavity feedback without smoothing grows fastest at the
shortest wavelength (the infinite-wavenumber problem of Smith &
Bretherton[^smith72]): with the curvature taken on the grid (`spl_lc` = 0)
the valley spacing sticks to 2-3 grid cells. Adding a diffusion term only
decides whether perturbations grow at all and selects no spacing, since both
amplification and diffusion scale with $`k^2`$ (creep does not select the spacing,
but it can be added to round the ridges;
[examples/badland_round](../../../examples/badland_round/en/README.md)). When the curvature is taken from $`z`$ smoothed over a
correlation length $`\ell`$ (`spl_lc`, the collection scale of the sub-grid
rills), the growth rate of a perturbation

```math
\sigma(k) = D_a\,k^2\,e^{-\ell^2 k^2/2},\qquad
D_a = \frac{P\,k_t\,c_b\,S^{h}}{1-\lambda}
```

has a maximum at the finite wavenumber $`k^* = \sqrt{2}/\ell`$, so the
valley spacing $`\lambda^* = 2\pi\ell/\sqrt{2} \approx 4.4\,\ell`$ is set
by $`\ell`$ alone (where Perron et al.'s $`\lambda \propto \sqrt{K_s/K}`$
[^perron09] sets the spacing by the ratio of amplification to diffusion,
here the smoothing scale itself sets it). The curvature at a V-shaped valley floor is also bounded by
$`\sim 2S/\ell`$ (the speed of the deep-valley stage, where the walls
steepen to one-cell steps, still depends on the grid through $`S`$;
[examples/badland](../../../examples/badland/en/README.md)). Verification is
[test/splashlc](../../../test/splashlc/en/README.md) (of perturbations with wavelengths 4 m and 20 m on a cliff edge, the
4 m one grows ×6.91, faster than the 20 m one (×1.97), with the curvature on the grid; with ℓ = 2 m the 20 m one grows
×2.59 and the 4 m one shrinks to ×0.67).

**Base level, safety valve, saturation and strata.** `spl_zbase` is the erosion base level (the sea level when the
cliff foot is the sea) and `spl_dzmax` a safety valve. With `spl_ksat` the $`\kappa`$ in the
amplification is replaced by the effective curvature
$`\tilde\kappa = \kappa/(1 + \kappa/\kappa_s)`$, which saturates the amplification
at strong hollows (the foot of a cliff) at $`1 + c\,\kappa_s`$ (the spacing selection
of the linear stage is unchanged; verification:
[test/splashsat](../../../test/splashsat/en/README.md), where in a parabolic valley of constant curvature the erosion
depth agrees with the analytical 0.9 mm to the printed digit, against 1.2 mm without saturation). A table of horizontal
strata `spl_strata` (bottom elevation and erodibility factor per layer) multiplies
$`E`$ by the factor of the layer in which the cell's surface elevation lies
(banded hard/soft beds, benches, cap rock; a layer with factor 0 does not
erode; verification: [test/splashstrata](../../../test/splashstrata/en/README.md), where the erosion depth of 3 layers
and 5 column classes agrees with the analytical solution to the printed digit).

**9-point curvature (`spl_diagratio`).** With the 5-point Laplacian of the curvature $`\kappa`$ (and of the smoothing
kernel of `spl_lc`; `spl_diagratio = 0`), the $`\kappa`$ of grid-scale
valleys is biased by the grid direction. The default `spl_diagratio = 1/3` is the
isotropic 9-point stencil (the
same partition rule as `creep_diagratio` of the creep; invalid neighbours are mirrored
by the cell's own value, the same convention as the 5-point stencil), and on a hill with
σ = 2Δ the difference in $`\kappa`$ between the axis-side and diagonal cells at the same
distance goes from −8.4 % to −0.27 % (with ℓ = 2 m, from +3.3 % to +0.13 %;
[test/stencil9](../../../test/stencil9/en/README.md); developer.md §96; for the change of the default see the table in
[§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)).

**Defaults and verification.** The defaults $`k_r`$ = 0.0005 and $`k_t`$ = 0.05 (when neither is given; giving only one
sets the other to 0) are the medians of the tests (**empirical**). Verification is
[test/splash](../../../test/splash/en/README.md) (the erosion depth agrees with the
analytical form $`\Delta z = P(k_r + k_t S)T/(1-\lambda)`$ without amplification to the printed digit (0.1 mm), and the
exported volume agrees to 5 digits with the prediction that re-evaluates the slope at each update; `Run.sh`
checks the erosion depth of every cell against that prediction within the rounding of the print, and does not
check the exported volume) and
[test/splashslide](../../../test/splashslide/en/README.md) (contrast of a cohesive and a loose cliff: the relief index
taken on the columns of the initial cliff-face band grows ×1.24 on the cohesive cliff, while on the loose cliff the soil
layer fails and it stays at ×0.98). The full reasoning and trials are in
docs/splash_plan.md.

### Rockfall and talus (f_rockfall)

The rules of [rockfall and talus in the chapter](geomorph.md#rockfall-and-talus-f_rockfall) in detail (the figure drawing the rules with grid columns is in the chapter).

The cliffs of cap-rock mesas and buttes retreat with a vertical free face
because the undercut cap collapses and the fallen debris forms a talus that
protects the weak layer at the foot. A raster (one z per cell) cannot hold an
overhang, so three rules approximate the process (developer.md sec. 48.7):

1. **Collapse**: the part of the height difference between neighbouring cells
   (the free-face height) that exceeds the critical height `rf_hc` is moved from
   the high to the low cell with the same numerical form as the angle-of-repose
   avalanching (relax x excess / 2 / 8 per update; conservative). With a window
   radius `rf_rc` the free-face height is the drop measured with a window of radius r_c, and the excess over H_c
   (capped by the excess of that edge over the talus repose angle) is moved on
   edges steeper than the talus angle. The whole face then takes part even on a
   fine grid where the cliff spans several cells, and the critical height no
   longer depends on dx. Whether collapse happens, however, depends on how steep the section made by other
   processes such as dry erosion is, and when that steepness depends on the grid, the amount and form of collapse
   also change with the grid (in [examples/mesa](../../../examples/mesa/en/README.md) the section with Δx = 4 m is
   gentle and only the initial cliff collapses).

   **How the free-face height is measured (`rf_iso`)**: the default (`rf_iso` = 2) measures independently of the
   slope aspect. The window version takes as the free-face height $`H_w`$ the largest drop to the cells inside the disc
   of radius r_c ($`d_m \le r_c`$; $`d_m`$ is the distance to the cell) and to $`N_p = 8\max(4, n)`$ points spaced evenly
   on the circle of radius r_c (the height of a point is bilinearly interpolated from the 4 cells around it;
   $`n = \lceil r_c/\Delta x \rceil`$) (our own simplification; developer.md sec. 197.11). The neighbour version makes the
   critical height of an edge proportional to the edge length ($`H_c\,d_k/\Delta x`$; diagonal $`H_c\sqrt{2}`$). Both
   make the critical slope of a plane slope exactly $`H_c/r_c`$ (neighbour version $`H_c/\Delta x`$) along the axes and
   the diagonals (developer.md sec. 197). The remaining dependence on direction is that the critical slope comes out
   larger on slopes facing in between: for the window version by at most $`1/\cos(\pi/N_p)`$ times between the point
   directions (0.5 % or less), for the neighbour version by at most 8 %. Since the window version reads nothing beyond
   r_c, it does not read a slope descending diagonally too high even on a convex shoulder that steepens outward, and on
   the plateau with a convex shoulder in [test/rockfall](../../../test/rockfall/en/README.md) the upper contours of the
   collapsed plateau differ by at most 0.16 m with direction. On curved terrain some dependence on direction remains:
   the final slope of a conical hill is 0.976–1.000 (r_c = Δx), 0.959–1.044 (3Δx) and 0.986–1.000 (8Δx) times the
   critical slope. On a section with the foot of a cliff (where the steep face turns into the gentler slope below)
   at the distance r_c, the points on the circle lie on grid points along the axes and are read without interpolation,
   while along the diagonals they are interpolated and come out higher, so the drop along the diagonals can be read
   about 1 % smaller (about 1 % at the edge where the drop is close to H_c, on an axisymmetric surface with the section
   of the shoulder of rc2 in [examples/mesa](../../../examples/mesa/en/README.md)). The collapse takes about 1.2 to 1.3
   times as long to compute as with 1.

   With `rf_iso` = 1 the window version takes as $`H_w`$ the largest drop to a window cell m multiplied by
   $`\min(1, r_c/d_m)`$ (the half-width of the window is n; our own simplification; developer.md sec. 197). This converts
   the drop to a cell farther than r_c to the distance r_c with the slope to that cell, measuring the drop on the circle
   of radius r_c in the directions of the window cells. The neighbour version is the same as 2. On a plane slope the
   critical slope is the same as with 2 along the axes and the diagonals, and comes out larger between the directions of
   the window cells by at most 8 % for n = 1, 3 % for n = 2, 1.3 % for n = 3 and under 1 % for n ≥ 4. On slopes that are
   not planar, the spacing of the window cells (steps of Δx up to the distance r_c along the axes, steps of √2Δx up to
   √2 r_c at the window corners along the diagonals) also makes a difference with direction. On a convex shoulder that
   steepens outward, the converted drop to a cell farther than r_c exceeds the drop at the distance r_c (the chord to the
   cell passes below the section), so a slope descending diagonally, where the window reaches its corners, is read
   higher (on the plateau with a convex shoulder in test/rockfall, the upper contours of the collapsed plateau lie
   0.76–0.97 m further in along the diagonals than along the axes). Conversely, on a section whose drop levels off at
   the foot of a cliff exactly r_c away, the axis direction, which has a cell exactly r_c away, takes the maximum and the
   diagonal direction reads 1 to 2 % less. The final slope of a conical hill is 0.984–1.024 (r_c = Δx), 0.948–1.028
   (3Δx) and 0.938–1.000 (8Δx) times the critical slope. In runs where the shape splits depending on whether collapse
   continues or stops right at H_c, such differences can grow into a bias along the grid axes. In rc2 of
   [examples/mesa](../../../examples/mesa/en/README.md), with 1 collapse stops on the four diagonals and the cap rock
   becomes a star. With 2 it stays close to a circle in most directions, but steps where collapse stopped remain on the
   diagonals and retreat fast (two of them cut in by 8.6×10⁷ s), so the split into a shoulder that keeps collapsing and
   a step where it stopped remains.

   If the window version is given r_c smaller than Δx, the step to the neighbouring cell is taken as a uniform slope over
   Δx and converted to r_c (`rf_iso` = 1 and 2), so the critical step becomes $`H_c\,\Delta x/r_c`$ (to measure the
   step to the neighbouring cell itself, use the neighbour version, `rf_rc` = 0). The legacy measure, `rf_iso` = 0,
   takes the drop to the lowest point of a square window of half-width n = nint(r_c/Δx) cells in the window version and
   the same critical height H_c in all 8 directions in the neighbour version, and reads a slope descending diagonally
   √2 times higher (the lowest point of a square window lies on the corner side of the window, and the step across a
   diagonal edge is √2 times larger). The critical slope on the diagonal is then 1/√2 of that on the axis, and a
   conical hill collapses into a square pyramid (to compare with earlier versions, see
   [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)).
2. **Talus**: the volume arriving at the low cell is booked as talus thickness
   `ht` (output `Ht0001...`). Edges whose donor cell is talus-covered also move the
   excess over the talus repose angle `rf_phi` (only the talus itself).
3. **Protection**: the dry-slope erosion `f_splash` of a talus-covered cell
   (ht > 0) is multiplied by `rf_ftalus` (> 0), and the detached depth is taken from
   the talus first (the material below is exposed once the talus is gone). Fallen
   debris is taken to cover the cell it lands on. Talus spreads at its repose angle
   only where it is at least `rf_hmin` thick.

The removal rate of the talus (`rf_ftalus` x dry erosion) controls the cliff
retreat rate (talus-limited retreat).

4. **Supported-face mode (`rf_fface` >= 0; requires the window `rf_rc` > 0)**: under
   rule 1 the whole face only sheds the excess of H_w over H_c and relaxes to the
   repose angle, so even strong protection turns the plateau into a talus cone and
   no vertical cliff survives. The supported-face mode changes two things.
   (a) A cell whose foot (the cell beyond a drop steeper than the talus angle) is
   covered by talus (ht >= `rf_hmin`, or a collapsing column) is a "talus-supported
   face": its dry erosion E is multiplied by `rf_fface` (0 = it does not erode; the
   flag is from the previous update; it replaces the strata factor). (b) The collapse
   becomes a **column collapse**: a column starts at the top of the face (a cell with
   no step higher than H_c above it) when H_w > H_c and falls until it is level with
   its lower neighbours (the full drop; at most tan(phi_t) x dist / 32 per edge and
   update, the amount the receiving talus can pass on). A column whose foot is a
   collapsing column waits, so the face retreats one column at a time and stays
   vertical, and the bedrock of a fallen column is buried as a shelf at the level of
   the talus top. Collapse stops once the talus is thick enough that H_w <= H_c and
   resumes when dry erosion (`rf_ftalus`) removes the talus: the talus removal rate
   controls the retreat rate, and in steady state retreat rate x cliff height ~
   talus removal rate x talus width. The collapsing-column flags are part of the
   private file `geomorph_rockfall.dat` (restored automatically).
5. **Undercut collapse (`rf_uc` > 0; requires the supported-face mode)**: a real cap
   falls because the weak layer beneath it is cut back (undercut), not because of the
   face height. A foot cell (a land cell with a step steeper than the talus angle
   above it) remembers the bedrock depth u removed by dry erosion since it was last
   buried by rockfall debris (talus loss is not counted; u is reset when the cell is no
   longer a foot), and a column at the top of the face also falls when its foot has
   u >= u_c (in addition to H_w > H_c), but only when the foot is weaker than the
   column (its `spl_strata` erodibility factor is larger); a slope of one material is
   not affected (`spl_strata` is required). While the debris covers the foot the edge is
   protected; once the talus is removed and the bedrock is cut back by u_c the next
   column falls, so the cycle is talus-limited without tuning H_c to the face height.
   u is also part of the private file.

**Combined with avalanching.** Avalanching (`f_repose`) keeps the steps to neighbouring cells no larger than
$`\tan\phi_r\,d_k`$ on slopes whose source cells have soil (as long as it relaxes them faster than the flow or other processes
cut them). With a critical slope of rockfall at or above that, hardly any rockfall occurs there. Rockfall needs the
following in the adjacent version (`rf_rc` = 0; the earlier measure `rf_iso` = 0 compares diagonal steps with H_c, so
the denominator is $`\sqrt{\Delta x^2 + \Delta y^2}`$).

```math
\frac{H_c}{\min(\Delta x,\ \Delta y)} < \tan\phi_r
```

The window version (`rf_rc` > 0) and the supported-face mode move only edges steeper than the talus angle of repose
$`\phi_t`$ (`rf_phi`), so they need both of the following. The second is a guide: it can be off by up to 8 % because the
window measures drops differently from the steps between the 8 neighbours that avalanching relaxes (with `rf_iso` = 0,
the distance to the corner of the square window $`n\sqrt{\Delta x^2 + \Delta y^2}`$ replaces $`r_c`$).

```math
\phi_r > \phi_t,
\qquad
\frac{H_c}{r_c} < \tan\phi_r
```

For a setting that does not meet this, a warning is printed at startup (`WARNING: geomorph: … rockfall hardly occurs on
them …`; the computation does not change). Rockfall then occurs only at steps that exceed the limit from the start and
at steps cut faster than avalanching relaxes them. No warning is printed with undercut collapse (`rf_uc` > 0), which also
starts when the toe is cut, nor with bedrock collapse (`rf_bedrock` = 1), which also occurs at bedrock steps that
avalanching does not move (developer.md §197.10). Verification: rep35 and rep60 in
[test/berode](../../../test/berode/en/README.md) (in the bank mode, the steps cut by the flow are removed only by
avalanching with an angle of repose of 35° and only by rockfall with 60°).

Verification is [test/rockfall](../../../test/rockfall/en/README.md) (a plateau without flowing water, in 8
configurations: the rule variants (standard, window, supported face, undercut, sea cells, bedrock) and the dissolution of
talus. The collapsed volume is conserved (to round-off in the land-only configurations; what leaves to the sea or out of
the system agrees with the ledgers), the final free-face height is at most the critical height (the excess left by the
unfinished relaxation is 0.1 mm in the standard, 4.4 mm in the window and 4.0 mm in the sea-cell variant), and the
dissolution of talus agrees with the analytical value to the printed digit. In 6 configurations that collapse a conical
hill, the slope with `rf_iso` = 1 and 2 is within 1 % of the critical slope both along the axis and along the diagonal, and
with the legacy measure the diagonal is 1/√2 of it. In 2 configurations of an axisymmetric plateau with a convex shoulder,
the upper contours with `rf_iso` = 1 retreat 0.76–0.97 m further along the diagonals, and with `rf_iso` = 2 they differ by
at most 0.16 m with direction); the example is
[examples/mesa](../../../examples/mesa/en/README.md) (cliff retreat of mesas and buttes with a cap rock).

## 7. Bedrock weathering and uplift (f_wthr / f_uplift)

**Soil production.** Weathering keeps $`z`$ and thickens $`s_d`$ (the
bedrock surface descends) following an exponential law that slows with
soil depth[^heimsath97]:

```math
\frac{d s_d}{dt} = W_0\,e^{-s_d/s_*}
\quad\Longrightarrow\quad
s_d^{\,n+1} = s_d + s_*\ln\!\left(1 + \frac{W_0\,\Delta t_s}{s_*}\,e^{-s_d/s_*}\right)
```

The update is the propagator of the exact solution of the ordinary
differential equation, so it is unconditionally stable for any `morfac`.
$`W_0`$ (`wthr_p0`, default 50 mm/kyr) is the middle of the bare-rock soil
production rates 0.01 to 0.1 mm/yr and $`s_*`$ (`wthr_sdstar`, default
0.5 m) a representative decay depth. With `fn_wthr`, the rate becomes
$`W_0 f_w`$ with a cell-wise multiplier distribution (differences in
lithology; cells with multiplier 0 do not weather. Use it where the bedrock
surface should be lowered by fluvial incision rather than by weathering,
such as the bedrock of mountain streams). The multiplier acts on the
production rate only; the decay depth $`s_*`$ is common to the whole domain.

**Uplift.** $`z \mathrel{+}= U\,\Delta t_s`$ ($`s_d`$ unchanged: the bedrock
rises as a rigid body). $`U`$ (`uplift0`, default 1 mm/yr) is the lower end
of the representative values of orogenic belts; negative values are
subsidence. Sea-mask cells are the base level and are excluded. With
`fn_uplift`, the rate becomes $`U f_u`$ with a cell-wise multiplier
distribution (0 at the outlet cells fixes the base level, negative values
lower it; differential uplift of fault blocks can also be given).
Long-term landscape evolution is meant to be run as "representative
hydrology repeated × MORFAC × restart chains", the CAESAR-Lisflood style
[^coulthard13] (developer.md §32).

The figure of the balance of soil production and uplift (whose crossing gives the steady soil depth) is in
[hillslope creep in the chapter](geomorph.md#hillslope-creep-f_creep). Verification is
[test/hillsoil](../../../test/hillsoil/en/README.md) (soil production with a uniform and a distributed (`fn_wthr`) rate
agrees with the analytical solutions to round-off, and cells with multiplier 0 do not change; the steady hillslope of
uplift, weathering and depth-dependent creep is in §2).

### Limestone dissolution (f_dissol)

**Chemical denudation.** Limestone dissolving in water is the counterpart
of weathering (it lowers $`z`$ and keeps $`s_d`$) and is proportional to
the water entering the rock[^white84][^gabrovsek09]:

```math
\frac{dz}{dt} = -\,k_d\, f_{\rm sol}\,(q_{\rm r} + f_{\rm sink}\, q_{\rm sink}),
\qquad k_d = \frac{c_{\rm eq}}{\rho_{\rm r}}
```

$`q_{\rm r}`$ is the diffuse recharge flux (infiltration, `dissol_src = 1`,
rainfall on the ground, `dissol_src = 2`, or infiltration plus the runoff
generated on bare rock $`f_{\rm surf}\, f_b\,(P - I)`$, `dissol_src = 3`,
the recharge to the rock = exchange from the soil or layer 2 into the conduit
layer, `dissol_src = 4` (zero where the conduit-layer head is above the soil head), or that plus
the runoff, `dissol_src = 5`, with $`f_b = \max(0, 1 - s_d/s_{\rm surf})`$ the bare-rock factor), $`q_{\rm sink}`$ the inflow
flux into the sinks (inlets) of the conduit continuum layer
(`dissol_sink = 1`) and $`f_{\rm sol}`$ the soluble fraction of the cell
(`fn_dissol`). One geomorphic update dissolves
$`w = k_d f_{\rm sol} F \cdot \texttt{morfac}`$ from the water $`F`$ (m)
accumulated over the update interval, and leaves the insoluble residue
fraction $`f_{\rm res}`$ (`dissol_fres`) in the soil:
$`z \leftarrow z - (1 - f_{\rm res}) w`$,
$`s_d \leftarrow s_d + f_{\rm res} w`$. In a cell with talus (talus thickness $`h_t`$ > 0 of `f_rockfall`) the talus is
dissolved first by $`\min(h_t, w)`$, lowering $`z`$ and $`s_d`$ by $`(1 - f_{\rm res})\min(h_t, w)`$, and the rest of
$`w`$ follows the rule above. Local and linear, hence unconditionally stable. Figures of the water amount, the update
of $`z`$ and $`s_d`$ and the lateral dissolution are in
[limestone dissolution in the chapter](geomorph.md#limestone-dissolution-f_dissol).

**Choosing the water amount (dissol_src).** The water amount is one of five sources. `dissol_src = 1` (default) is the
**infiltration** of the groundwater module (vertical exchange of the bucket
or Green-Ampt model) and needs `fn_gwflow`. `dissol_src = 2` is the
**rainfall on the ground** (after interception), a maximum-denudation model
that works without groundwater (evapotranspiration is not subtracted).
`dissol_src = 3` is **infiltration plus the runoff generated on bare rock**:
in cells whose soil is thinner than `dissol_sdsurf`, the runoff (rain minus
infiltration) also spends `dissol_fsurf` of its capacity on that rock face
(dissolution of bare slopes and tower faces; water arriving from upstream
is taken as saturated and not counted). `dissol_src = 4` is the **recharge
to the rock** (the exchange from the soil or layer 2 into the conduit
continuum layer; requires `f_gwconduit = 1` and `gwc_leak_layer > 0`): where
the conduit head is above the head of the soil (bedrock surface + soil water /
specific yield) there is no recharge and dissolution stops. However, where
rain accumulates in a thick soil so that its head stays above the conduit,
dissolution continues even when the bedrock surface is below the water table
(in param_base.txt of examples/tower_karst the bedrock under 24 m of residue
dissolved to 24 m below the water table). There is no mechanism yet that makes
the water table the base level of a corrosion plain ("no dissolution in the
saturated zone"). `dissol_src = 5` adds the runoff on
bare rock (the same term as 3: the rain minus the infiltration; for the difference from earlier
versions see [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)). Infiltration (1 and 3) counts the water that
entered the soil, so where the soil keeps thickening (residue of talus, for
example) the added capacity keeps infiltration going and the pits have no bottom (the
larger morfac, the more so); use 4 or 5 whenever a conduit layer is present.

**Lateral dissolution** (`dissol_lat` = $`p`$). Of the capacity $`W_w`$ of
a ponded cell w, the share $`p`$ goes to the land cells n among its 8
neighbours whose floor is above the water surface $`e_w`$ (rock walls), in
proportion to the contact width $`L_k`$ (Δx on the axes, Δx·2/(2+√2) on
the diagonals), and $`1-p`$ to the floor (a cell without walls gives
everything to the floor):

```math
\Delta z_n = -\,f_{{\rm sol},n}\, p\, W_w \frac{L_k}{\sum_{m\in{\rm walls}(w)} L_m},
\qquad \Delta z_w = -\,f_{{\rm sol},w}(1-p)\,W_w
```

The total capacity is unchanged (a partition) and wall retreat is
represented by lowering the wall cell. $`p`$ is the ratio of floor to wall
dissolution; with `dissol_lat = −1` it is set per cell from the wetted-area
ratio $`p_w = h_w \sum L / (h_w \sum L + \Delta x \Delta y)`$ (recommended:
deeper ponding gives the walls a larger share). A fixed value should follow
the ratio of ponding depth to grid spacing (about 0.8 for h = 5 m, Δx = 10 m).

**Dependence on the wall direction.** On the grid an oblique wall is a staircase, and more ponded cells touch it per
unit wall length than touch a wall along the grid axes (cells that touch it only at a corner also give a share), so
oblique walls retreat faster. For straight walls turned 7.5 to 45° from the axes, the capacity given per unit wall
length is 1.05 to 1.09 times that of a wall along the axes (automatic mode, ponding 0.1 times the grid spacing), 1.07 to
1.16 times (1 times) and 1.11 to 1.31 times (5 times); with a fixed value it is 1.13 to 1.43 times at any depth. A round
depression widens faster along the diagonals, and a round tower thins faster from the diagonals. Neither another
weight for the diagonal contact width nor a direction-independent estimate of the wall length removes the difference
when the ponding is deeper than the grid spacing (a limit of sharing out per ponded cell; developer.md §197.8). Allow for
this difference where the ponding gets deeper than the grid spacing.

$`c_{\rm eq}`$ (`dissol_ceq`, default 100 mg/L as CaCO₃) is the
**effective dissolution capacity**: the equilibrium solubility minus the
concentration already carried by the inflowing water, i.e. the mass of
rock dissolved by 1 m³ of water. The carbonate equilibrium is not solved;
soil CO₂ and temperature are folded into this single value (50 to 80 for
rain on bare rock, 100 to 300 mg/L under a soil cover). With
$`\rho_{\rm r}`$ (`dissol_rho`, default 2500 kg/m³) this gives
$`k_d`$ = 4×10⁻⁵ m/m, i.e. 40 mm/kyr for a recharge of 1 m/yr, inside the
published range of karst denudation rates of 20 to 100 mm/kyr
[^gabrovsek09]. Water always dissolves its full $`c_{\rm eq}`$
(undersaturated, constant rate), so the decay of dissolution by
saturation along the flow path is not represented. Conduit (cave) growth
is a separate, not yet implemented stage (docs/karst_plan.md §5).

Verification is [test/dissol](../../../test/dissol/en/README.md) (10 configurations covering the water sources 1 to 5,
sinks, lateral dissolution, residue, the cap and the soluble fraction: the ground elevation agrees with the analytical
values to the rounding of the single-precision output, except a relative 1.2e-6 in configuration E, where the ponding
depth changes during the run and shifts the share of the walls; a restart saved in the middle of an update interval
continues byte-identically to the uninterrupted run).

### Bedrock incision by flowing water (f_rockinc)

**Plucking, abrasion and cover.** The bedrock surface $`R = z - s_d`$ is
lowered by plucking by the flow and by abrasion by the transported gravel
(the tools effect), and the mobile layer $`H = s_d`$ suppresses the incision
through the exposure $`e^{-H/H_*}`$:

```math
\tau_b = \frac{\rho_w g n^2 |V|^2}{h_e^{1/3}},\qquad
E_{p0} = f_r\,k_p \max\!\left(\frac{\tau_b}{\tau_c} - 1,\ 0\right)^{m},\qquad
E_{a0} = f_r\,\beta\,q_c\,F_s(H)
```

```math
\frac{dR}{dt} = -(E_{p0} + E_{a0})\,e^{-H/H_*},\qquad \frac{dH}{dt} = E_{p0}\,e^{-H/H_*}
```

$`\tau_b`$ uses the same Manning closure as bedload
($`h_e = \max(h, d_v)`$), and $`f_r`$ is the erodibility multiplier
(`fn_rock`). The plucking term writes the excess-shear-stress form
$`E = k_e(\tau_b - \tau_c)^m`$ of the type that expresses the erosion rate of
bedrock channels by the bed shear stress[^howard83] in ratio form with
$`k_p = k_e \tau_c^m`$, so $`k_p`$ is "the incision rate of bare rock at
$`\tau_b = 2\tau_c`$" (m/s). The linear form with the threshold subtracted
(the default $`m = 1`$) is the same as the bedrock channel incision of
Tucker & Slingerland[^tucker97], who take the linear dependence from
Howard & Kerby (the source of the form with the threshold subtracted inside
the power for $`m \ne 1`$ has not been checked). Expressing the cover as an
exponential of the layer thickness is the same as in SPACE[^shobe17] and
Landlab's GravelBedrockEroder. The plucked rock becomes a mobile layer of the
same thickness ($`z`$ is unchanged), and bulking is absorbed into $`k_p`$
(the same 1:1 conversion as weathering; **our own simplification**). In the
abrasion term, $`q_c`$ is the bedload capacity of the cell (solid transport
rate per unit width), and $`q_c F_s`$ is the bedload leaving the cell, taken
as the amount of gravel striking the bed (the same form as "abrasion = β ×
transport rate × exposure" of GravelBedrockEroder). Making abrasion
proportional to the actual transport rate × exposure with a $`\beta`$ that does
not depend on the shear stress is also the same as the law of Chatanantavet &
Parker (2009)[^chatanantavet09], $`E = \beta|\mathbf{q}_b|(1 - P_c)`$, used in the two-dimensional
bedrock–alluvial channel model of Inoue et al.[^inoue16]; the difference is the
form of the cover fraction (linear in the alluvial thickness,
$`P_c = \eta_a/L_a`$, in that model; exponential in ENCflow). The abraded material
leaves the system as fines ($`z`$ is lowered) and is not added to the cover. Figures of plucking, abrasion, cover,
thin-layer transport and rock erosion by debris flows are in
[bedrock incision in the chapter](geomorph.md#bedrock-incision-by-flowing-water-f_rockinc).

**Thin-layer transport.** The edge flux of bedload is multiplied by the
availability $`F_s = 1 - e^{-H/H_*}`$ of the supplying cell. In a steady
state with a uniform capacity $`q_c`$ and a constant transport rate
$`q_s`$, $`F_s = q_s/q_c`$, and the exposure is $`1 - q_s/q_c`$, i.e. it
agrees with the cover written as a supply ratio[^sklar04][^turowski07], and
the incision rate by abrasion becomes the hump $`E = \beta q_s (1 - q_s/q_c)`$
(largest at $`q_s/q_c = 1/2`$, and 0 with full cover at 1 and above). This is
the saltation–abrasion model of Sklar and Dietrich[^sklar04][^sklar06] (tools $`Q_s`$ ×
a cover linear in the supply ratio, $`1 - Q_s/Q_c`$) without the factor
from the saltation trajectories, $`(\tau_*/\tau_{*c} - 1)^{-1/2}`$ (impact rate
and energy), and its suspension-threshold factor, which in their classification is the parabolic "tools and cover"
type (Whipple & Tucker 2002[^whipple02] with $`n = 1`$). Matching it with the final form
of that model (eq. (24a) of 2004) gives a guide for the abrasion coefficient,

```math
\beta \approx \frac{0.08\,R_b\,g\,\rho_s\,Y}{k_v\,\sigma_T^2}\left(\frac{\tau_*}{\tau_{*c}} - 1\right)^{-1/2}
```

($`R_b`$ = submerged specific gravity, $`\rho_s`$ = sediment density, $`Y`$ = elastic
modulus of the rock, $`\sigma_T`$ = tensile strength of the rock;
$`k_v \approx 10^{12}`$ is their value with $`Y`$ and $`\sigma_T`$ in MPa; the transport
stage is evaluated for the representative flood and the suspension factor is
dropped). At their reference site (South Fork Eel River; $`\sigma_T`$ = 7 MPa,
$`Y`$ = 5 × 10⁴ MPa, $`\tau_*/\tau_{*c}`$ = 1.7) it is about 4–5 × 10⁻⁶ /m, and
$`\beta`$ is inversely proportional to $`\sigma_T^2`$ (about 50 times larger for a soft
rock with a tensile strength of 1 MPa). The
idea of setting the cover by the ratio of the alluvial thickness to the bed
relief[^zhang15] is written as a closure that uses the same $`H_*`$ for the
exposure and the availability; this combination and the dimensional form are
**our own** (docs/mountain_stream_plan.md §4.3). The steady state in which
the plucked rock joins the transport downstream follows from solving
$`q_i = q_{i-1} + (1-\lambda)\Delta x\,E_{p0}(1 - q_i/q_c)`$ cell by cell
(T3 of [test/rockinc](../../../test/rockinc/en/README.md)).

**Time integration.** The hydraulics are frozen at the start of an update
and the exposure is integrated exactly:

```math
H^{n+1} = H^n + B_p,\qquad
B_p = H_*\ln\!\left(1 + \frac{E_{p0}\,\Delta t_s}{H_*}\,e^{-H^n/H_*}\right),\qquad
B_a = \frac{E_{a0}}{E_{p0}}\,B_p
```

(the same form as the weathering propagator; $`F_s`$ of the abrasion is frozen
at its value at the start of the update, and with $`E_{p0} = 0`$,
$`B_a = E_{a0}\,\Delta t_s\,e^{-H^n/H_*}`$). Changing the update interval
or `morfac` gives the same result, and it is unconditionally stable. The
outflow from a thin layer is explicit, with the time scale
$`H_*(1-\lambda)\Delta x / q_c`$.

Verification is [test/rockinc](../../../test/rockinc/en/README.md) (the analytic self-cover solution, the quasi-steady
cover, the hump of abrasion, conservation in a closed box and the steady long profile under uplift; numbers in
[§9](#9-verification-cases)) and the examples [examples/bedrock_cover](../../../examples/bedrock_cover/en/README.md)
(three models of the cover effect) and [examples/mountain_valley](../../../examples/mountain_valley/en/README.md)
(coupled hillslopes and stream of a V-shaped valley).

**Bias of τ_b on steep slopes.** In the uniform-flow test (T9 of
[test/rockinc](../../../test/rockinc/en/README.md); 5 cells wide, Δx = 1 m,
depth 0.3 m), the ratio of τ_b computed from the cell velocity to the uniform-flow
balance $`\rho g h\cos\theta\sin\theta`$ (the uniform flow on a slope of §1) is 1.0000 to 1.0001 at the channel centre
and 0.9999 at the wall column at slopes 0.01 to 0.2 with the default
`f_opening_dynamic = 3` (blockage measured above the local plane).
`f_opening_dynamic = 2` (an option of the [passage-width adjustment](passage_width.md); the change of the default is in
the table of its [§11](passage_width.md#11-changes-that-altered-results-for-comparing-with-earlier-versions)) counts the
upslope ground of a uniform slope as a partial wall and speeds up the flow, so τ_b at the channel centre comes out 1.4 %
larger at slope 0.01, 7 % at 0.05, 14 % at 0.1 and 28 % at 0.2 (the effect grows with grid spacing × slope
relative to the depth; in channels with high banks 2 and 3 are nearly the same).
If you set 2 explicitly, calibrate
`rock_kp` and `rock_tauc` (and the transport rate) including this bias.

**Rock erosion by debris flows (rock_kdb).** In debris-flow event runs
(`f_debris = 1`), `f_rockinc` uses only this term (set the flowing-water terms `rock_kp` and `rock_beta` to 0; the
incision by flowing water belongs to the flood runs; `rock_kdb` > 0 without `f_debris` stops the run), and the
quasi-static driving stress of the flowing mixture erodes the rock:

```math
\tau_d = \rho_w (1 + sC)\,g_e\,h_t \tan\theta_f,\qquad
E_{d0} = f_r\,k_d \max\!\left(\frac{\tau_d}{\tau_{cd}} - 1,\ 0\right)^{m_d},\qquad
\frac{dR}{dt} = -E_{d0}\,e^{-H/H_*},\qquad \frac{dH}{dt} = E_{d0}\,e^{-H/H_*}
```

$`h_t = h + h_s`$ is the mixture flow depth, $`C`$ the volumetric concentration
of the mixture, $`\theta_f`$ the bed slope in the flow direction (downslope only;
in each cell a one-sided difference to the downstream neighbour in the flow
direction, because with a central difference a two-cell undulation does not show
in the slope and the flow, shallower over the bumps, leaves them uneroded so that
steps grow; developer.md §89.23 and §89.24, in Japanese)
and $`g_e`$ the effective gravity of the momentum equation
($`g\cos^2\theta = g/(1 + |\nabla z|^2)`$, where $`\theta`$ is the inclination
of the ground and $`|\nabla z|`$ the magnitude of the ground slope of the cell,
the minmod of the differences to the two neighbours along each axis; $`g`$ with
`f_gravity_correction = 0`; $`g\cos^2\theta_f`$ from the slope in the flow
direction would overestimate it in cells where the flow crosses the slope
obliquely; developer.md §91, in Japanese). In steady uniform
flow $`\tau_d`$ equals
the basal shear of the resistance law, whichever resistance law is chosen. Only
cells with a dense mixture ($`C \ge c_{\min}`$ = `db_cmin`) that is moving
($`|V| \ge v_{stop}`$ = `db_vstop`) erode, and the product enters the mobile layer
1:1 like plucking ($`z`$ unchanged). Whether the flow entrains it or it stays as
cover is decided by the erosion–deposition formula. The time integration uses the
same propagator as plucking, with $`H`$ after the erosion–deposition step.

That debris flows are the main agent of bedrock lowering in steep valleys is shown
by the slope–area relation[^stock03] and erosion-pin measurements[^stock05]. The
mechanism is thought to be particle impacts. From field observations that the
rock is lowered mainly by the removal of fracture-bounded blocks by boulder
impacts, Stock & Dietrich[^stock06] proposed, as a hypothesis, a law that makes
the lowering by one debris flow proportional to "the length $`L`$ of the coarse
front × the solid inertial normal stress of particle impacts
$`\cos\theta\,C\rho_s D^2 (u/h)^2`$ ÷ the rock resistance" (the long-term lowering
rate is this times the debris-flow frequency; the authors themselves state that
the debris-flow dynamics are parameterized crudely and that a validated law is far
off). Rotating-drum experiments[^hsu08] also support inertial stresses and impacts
at the front. Erosion sensors buried in a fan channel of the Illgraben,
Switzerland, also showed that the sediment bed was eroded stepwise within 20 s of
the front's arrival, starting before the flow depth and the stresses peaked[^berger11]. The single-layer mixture does not resolve the bouldery front where
the impacts concentrate, so the excess form of the quasi-static stress, which was
robust in the single-event comparison (docs/mountain_stream_plan.md §12.4, in
Japanese), was adopted. Turned into a rate for event runs, the inertial-stress law,
whose lowering per event is proportional to the front length × the stress, scales
with the cube of the velocity and the inverse square of the flow depth, so it
depends on the velocity even more strongly than the option that was most sensitive
to thin layers and to the choice of the resistance law in that comparison (a rate
proportional to the inertial stress itself). It belongs to the
family of erosion laws in flow depth and slope[^mcguire23]; the form and the
combination of coefficients are **our own**. In the same comparison, a threshold of
1 kPa concentrated the erosion in the reaches steeper than about 0.2. The
observation that a deposit about 5 cm thick shields the bed from impacts[^mccoy13]
is a guide for $`H_*`$.

Verification is [test/dbrock](../../../test/dbrock/en/README.md) (in a steep channel with a steady mixture, the cover
thickness agrees with the analytic self-cover solution to round-off; in a closed box, the total solid of a debris flow is
kept to round-off and agrees with the ledger to the printed digits; through alternating runs of flood → debris flow →
flood and a restart from an intermediate save, the cumulative incision continues), and the example is
[examples/debris_bedrock](../../../examples/debris_bedrock/en/README.md) (erosion by one debris flow, and the steady
slope of a stream by frequency).

## 8. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| dt_geomorph / morfac | 0 / 1 | update interval (s) / acceleration of morphological time (§1) | **method** MORFAC method[^roelvink06]; 1 for event runs |
| creep_d | 1.6e-10 m²/s (= 0.005 m²/yr) | creep diffusivity $`D`$ (input in m²/s; §2) | **literature value** middle of the published range 0.001–0.05 m²/yr[^fernandes97] |
| creep_hstar | 0 (linear diffusion) | decay depth $`H_c`$ of depth-dependent creep (m) (§2) | **calibration value** no standard value. Does not affect the result under a thick soil |
| creep_diagratio | 1/3 (8-neighbour 9-point) | diagonal share $`d`$ (§2) | **method** 1/3 gives the 9-point stencil whose leading discretisation error is isotropic[^patra06] ([test/stencil9](../../../test/stencil9/en/README.md)). 0 is the 4-neighbour 5-point stencil (developer.md §96; for the change of the default see [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)) |
| f_qbform | 1 | bedload formula (§3) | **method** 1: Ashida–Michiue[^ashida72], 2: MPM[^mpm48] |
| fluv_d50 | 0.01 m | representative grain size of bedload (§3) | **empirical** a medium gravel between sand beds (0.5 mm) and mountain gravel beds (5 cm). Guides for sand and gravel beds are in [recommended values by pattern in the chapter](geomorph.md#recommended-values-by-pattern) |
| fluv_tausc / susp_tausc / wash_tausc | 0.05 | critical dimensionless shear stress (§1) | **literature value** representative value of the Shields curve for coarse sand to gravel[^shields36]; Ashida–Michiue[^ashida72] also use 0.05 for the mean grain size of a mixed bed (eq. (31)) |
| sed_rn | 0 (not used) | grain roughness $`n_s`$ (§3) | **given** estimate it from the grain size (0.0117 for 0.2 mm with the Manning–Strickler formula and $`k_s = 2.5\,d_{50}`$). Using a grain roughness different from the n of the flow follows Yamashita et al. 2022[^yamashita22]; $`\min(n, n_s)`$ is original |
| fn_vegturb | none | map of the coefficient $`c_t`$ of the turbulence in the wakes of stems (§3) | **given** from the stem density, the stem diameter and the drag coefficient. Formula of Tanino and Nepf 2008[^tanino08jfm], conversion to shear of Tseng and Tinoco 2021[^tseng21] |
| fluv_porosity / fluv_sgrav | 0.4 / 1.65 | bed porosity / submerged specific gravity | **customary value** standard values of sand and gravel |
| fluv_dzmax | 0.05 m | limit of the bed change per edge and update (§3) | **numerical** safety valve (Courant condition of bed waves) |
| fluv_bcfeed | 0 | feeding at open boundaries (§3) | **method** 0: no feeding, 1: capacity feeding (net outflow of the inflow cell times the factor) |
| fluv_bcfeed_fac | 1.0 | factor of the capacity feed | 1 = fixed inlet bed, 0 = no feed |
| f_esform | 1 | formula of the equilibrium concentration (pickup) (§4) | **method** 1: simple (calibration), 2: Itakura–Kishi[^itakura80], 3: van Rijn pickup function (with damping in strong flows)[^vanrijn19], 4: river transport formula (simple formula of van Rijn; recommended for rivers and levee breaches)[^vanrijnsimple] |
| susp_d50 / susp_wf | 0.2 mm / 0 | grain size / settling velocity | **customary value** fine sand / **derived** 0 uses the Rubey formula[^rubey33] |
| susp_beta | 1.0 | near-bed concentration factor $`\beta`$ | **method** 1 = vertically uniform approximation |
| f_suspbeta | 0 | how $`\beta`$ is set (§4) | **method** 0: the constant `susp_beta`; 1: from the exponential vertical profile of the concentration (eqs. (8)–(10) of Fujii et al. 2009[^fujii09]) |
| susp_esa | 1e-4 (f_esform = 1), 3.3e-4 (f_esform = 3), 0.012 (f_esform = 4) | coefficient of the simple form; $`\alpha`$ of the pickup function and of the river transport formula (§4) | **empirical** no published value for the simple form ([test/suspend](../../../test/suspend/en/README.md) also runs with this value; it is not calibrated) / **literature value** eq. (5) of van Rijn et al. 2019[^vanrijn19] (±30 %), eq. (6.3a) of the simple formula of van Rijn[^vanrijnsimple] (0.008 to 0.012) |
| susp_secflow | 0 | secondary-flow transport of suspended sediment (§4) | **method** 0: none, 1: equilibrium (the coefficient $`\alpha_s`$ comes from the exponential concentration profile and a straight profile of the secondary flow; the straight line is our own simplification) |
| susp_ck | 0.2 | $`c_k`$ of the vertical diffusivity $`k_z = c_k\,\kappa_K\,u_*\,h`$ (§4; shared by `f_suspbeta` and `susp_secflow`) | **literature value** eq. (9) of Fujii et al. 2009[^fujii09] (following Fujii et al. 1998) |
| sec_sat | 0 | Saturation correction of the secondary flow in sharp bends (§3; bed-load direction and secondary-flow transport of suspended sediment) | **method** 0: none, 1: multiplies $`r`$ by the correction $`f(\beta)`$ of Blanckaert and de Vriend 2010[^bdv10] ($`f`$ is our own fit to curve 2 of Fig. 2b) |
| susp_disp_l / susp_disp_t | none | dispersion of suspended sediment along the flow / mixing across the flow ÷ $`h u_*`$ (§4) | **literature value** the same typical values as for water quality (5.93 along the flow, 0.15 to 0.6 across it; [§7.1 of the water-quality explanation](wq_models.md#7-horizontal-mixing)) |
| susp_cmax | none | Upper limit of the volume fraction of suspended sediment (§4) | **method** the excess is moved to the bed at each exchange (the same treatment as cmax in XBeach[^xbeach]; the XBeach default is 0.1). With none there is no limit, and a volume fraction above 0.1 gives a warning (our own guideline) |
| f_bedfines / fines_la / fines_frac0 | 0 / required / 0 | ledger of fines in the bed ([chapter](geomorph.md#ledger-of-fines-in-the-bed-f_bedfines)) | **method** two-component stock. L_a is a numerical mixing thickness (a few cm to 0.1 m); the fraction is a given |
| f_bedmix / bmix_d / bmix_frac0 | 0 / required / required (either this or `fn_bmix`) | size classes and initial exchange-layer fractions of mixed grain sizes (§3) | **given** grain-size distribution of the bed material (bed-material surveys and the like) |
| bmix_la | twice the D90 of the initial composition | exchange-layer thickness $`L_a`$ (§3) | **literature** upper end of the guidance of 1 to 2 times the surface $`D_{90}`$[^parker04]. It also has a numerical role (robustness against ill-posedness) |
| bmix_hiding | 1 | hiding function (§3) | **literature** modified Egiazaroff[^egiazaroff65] (Ashida and Michiue[^ashida72] eq. (31)) |
| inflow_csfrac / fn_inflow_csfrac | none (required when sediment enters in the coupled run) | class composition of sediment entering through a boundary when mixed grain sizes and debris flow are combined (§3) | **given data** grain-size distribution of the inflowing sediment (constant or a series) |
| wash_kr / wash_kf | 0.01 / 1e-5 m/s | raindrop / sheet erosion coefficients (§5; the defaults apply when neither is given) | **empirical** values of [test/wash](../../../test/wash/en/README.md); to be calibrated |
| wet_lw | 0 m | correlation length $`\ell_w`$ of the lateral spreading of the detachment depth (§5) | **given** 0 = off. A guide is the width of the rills (flow paths); with Δx ≤ ℓ_w/2 the dense gully network disappears, but between grids of 1 m and 0.5 m the mean lowering still differs by 20 % and the maximum incision by 40 % (result 5 of [examples/badland_storm](../../../examples/badland_storm/en/README.md); [test/wetlw](../../../test/wetlw/en/README.md) uses one grid and checks that grid-scale roughness is smoothed) |
| spl_kr / spl_kt / spl_h | 5e-4 / 0.05 / 1 | dry-erosion coefficients and slope exponent (§6; the kr and kt defaults apply when neither is given) | **empirical** medians of the tests |
| spl_ca / spl_cb | 0 / 0 m | concavity amplification lengths | **given** 0 = no amplification; a few to tens of metres to grow valleys |
| spl_dzmax | 0 | erosion limit per update | **numerical** 0 = off; safety valve against runaway |
| spl_lc | 0 m | correlation length $`\ell`$ of the curvature | **given** 0 = curvature on the grid (grid-dependent spacing); about one fifth of the valley spacing ([examples/badland](../../../examples/badland/en/README.md)) |
| spl_zbase | none | erosion base level | **given** the sea level when the cliff foot is the sea |
| spl_ksat | 0 | saturation curvature $`\kappa_s`$ of the amplification | **given** 0 = no saturation; 0.05-0.2 1/m keeps benches at the foot of cliffs ([examples/mesa](../../../examples/mesa/en/README.md)) |
| spl_diagratio | 1/3 (9-point) | diagonal share $`d`$ of the curvature and the smoothing kernel | **method** 1/3 gives the isotropic 9-point stencil ([test/stencil9](../../../test/stencil9/en/README.md)). 0 is the 5-point stencil (developer.md §96; for the change of the default see [§10](#10-changes-that-altered-results-for-comparing-with-earlier-versions)) |
| spl_strata | none | table of horizontal strata (bottom elevation, erodibility factor) | **given** hard/soft contrast of the stratigraphy; factor 0 = cap rock |
| wthr_p0 / wthr_sdstar | 50 mm/kyr / 0.5 m | soil production rate / decay depth (§7) | **literature value** middle of the published range of the Heimsath function[^heimsath97] |
| fn_wthr | none (1 everywhere) | distribution of the multiplier of the soil production rate | **given** differences in lithology, cells without weathering (0; the bedrock of mountain streams, for example) |
| uplift0 | 1 mm/yr | uplift rate | **customary value** lower end of orogenic belts |
| fn_uplift | none (1 everywhere) | distribution of the uplift multiplier | **given** fixed (0) or falling (negative) base level, fault blocks |
| dissol_ceq / dissol_rho | 100 mg/L / 2500 kg/m³ | effective dissolution capacity / rock density (§7) | **literature value** representative CaCO₃ concentration of recharge in limestone areas[^white84] and the density of limestone. k_d = 4e-5 m/m, i.e. 40 mm/kyr for a recharge of 1 m/yr (published range 20-100)[^gabrovsek09] |
| dissol_src / dissol_sink | 1 / 0 | water source / sink term | **method** 1: infiltration, 2: rainfall on the ground, 3: infiltration + runoff on bare rock, 4: recharge to the rock (exchange into the conduit layer; zero where the conduit head is above the soil head), 5: 4 + runoff. The sink term is the inlet inflow of the conduit continuum layer |
| dissol_fsurf / dissol_sdsurf | 0.3 / 0.1 m | capacity ratio of the runoff in the surface source / soil depth counted as bare rock | **literature value** ratio of rain on bare rock (50-80 mg/L) to recharge under soil (100-300) / **numerical setting** |
| dissol_dzmax | 0 | cap on the dissolution per cell and update | **numerical setting** 0 = off. A safety valve of the fluv_dzmax type (the excess is discarded as saturation) |
| dissol_fsink / dissol_fres | 1.0 / 0 | capacity ratio of the sink inflow / residue fraction | **empirical value** to be calibrated / **given** 0 = no residue |
| dissol_lat | 0 | share p of lateral dissolution | **method** 0 = floor only, −1 = automatic from the wetted-area ratio (recommended). A fixed value follows the ratio of ponding depth to grid spacing |
| rock_kp / rock_tauc | 0 (no plucking) / none | plucking rate coefficient (m/s) / threshold (Pa) (bedrock incision of §7) | **calibration value** no standard value. k_p is the incision rate of bare rock at τ_b = 2τ_c |
| rock_m | 1 | plucking exponent | **conventional value** linear (same as berode_m of bank erosion) |
| rock_beta | 0 (no abrasion) | abrasion coefficient β (1/m) | **calibration value** no standard value. The largest incision rate by abrasion (cover fraction 1/2) is β q_c / 4. A guide is the match with the model of Sklar & Dietrich[^sklar04] in §7 (about 4–5 × 10⁻⁶ /m at their reference site, inversely proportional to the square of the rock tensile strength). Inoue et al.[^inoue16] used β ≈ 0.001 /m from a field experiment in the Ishikari River and 0.0001 /m to reproduce a flume experiment |
| rock_hstar | none | cover length H* | **given** a measure of the relief of the bedrock surface and the grain size (a few cm to tens of cm). Shared by the exposure and the availability |
| rock_kdb / rock_taucdb | 0 (no debris-flow term) / none | rate coefficient (m/s) / threshold (Pa) of rock erosion by debris flows. Required with `f_debris = 1` (set the flowing-water terms to 0) | **calibrated** no standard values. k_d is the lowering rate of bare rock at τ_d = 2τ_cd. A lowering of mm to cm per debris flow is a guide[^stock05][^mccoy13] |
| rock_mdb | 1 | exponent of the debris-flow term | **conventional** linear (same as rock_m) |
| fn_rock | none (1 everywhere) | erodibility multiplier of the bedrock | **given** lithological contrast. 0 = not eroded |

**Where to look when revising the defaults**

- Grain size (d50), porosity and specific gravity come directly from
  bed-material surveys (sieve analysis); read the critical Shields stress
  from the Shields curve[^shields36] at the grain Reynolds number
  (0.03–0.06 for sand to gravel).
- Choose the bedload formula and its coefficients from measured transport
  rates when available; otherwise Ashida–Michiue[^ashida72] is customary
  for sand–gravel beds and MPM[^mpm48] for coarse gravel.
- Creep, soil production and uplift are long-term quantities: take them
  from cosmogenic-nuclide erosion and soil-production studies[^heimsath97]
  and from regional uplift rates (levelling, dated terraces).
- Sheet and dry erosion coefficients have no universal value; calibrate
  them on sediment-yield observations (turbidity, reservoir sedimentation)
  or on the measured landform change of past events.

## 9. Verification cases

| Case | Content | Point |
|---|---|---|
| [test/creep](../../../test/creep/en/README.md) | diffusion of a Gaussian hill | maximum error 2.0e-4 m, morfac equivalence. Depth-dependent creep: bedrock surface unchanged, soil conserved, no change on bare rock |
| [test/stencil9](../../../test/stencil9/en/README.md) | isotropy of the 9-point creep and curvature, and the reassignment at walls | the grid-direction difference on a hill with σ = 2Δ goes from −1.92 % to −0.03 % for the creep and from −8.4 % to −0.27 % for the curvature (+3.3 % to +0.13 % with ℓ = 2 m). The decay in strips agrees with the exact discrete solution to round-off |
| [test/fluvial](../../../test/fluvial/en/README.md) | bed change under a collapsing water mound in a closed domain | sediment volume and co-moving update of z and s_d kept to round-off |
| [test/bankface](../../../test/bankface/en/README.md) | dam-break flow in a straight channel with dry banks (bed-load cut-off at bank faces and the supply limiter) | the bank ground does not move (z − z0 = 0); sediment volume kept to round-off (also with 0.5 mm of soil, where the supply limiter acts) |
| [test/sedinflow](../../../test/sedinflow/en/README.md) | sediment supplied through the boundary | the inflow total and the total solid in the domain agree to round-off |
| [test/sedfeed](../../../test/sedfeed/en/README.md) | three ways of feeding an inflow segment (capacity feed, bed-load discharge, equilibrium concentration of suspended load) | the inlet cell is lowered by 0.443 m without feed, 0 with the capacity feed at factor 1 and 0.392 m at 0.5; the ledgers of the feed and of the outflow through the open boundary close to round-off; inflowing suspended load 1.0010 of the equilibrium concentration |
| [test/fluvroute](../../../test/fluvroute/en/README.md) | routing of bed load to the edges (fluv_route) | in uniform flow the two routings differ by at most 0.1 mm (mean bed change 1.2 mm); in a channel whose depth grows from 1.7 m to 5.7 m, the sand that reaches the bed below the step differs by 0.6 % (3 % from the theory based on the uniform-flow transport rate); in a straight channel of parabolic cross-section the sand moved sideways (rms) is 0.0502 m with 0 and 0.0055 m with 1; the checkerboard oscillation (rms of the second difference) in a steep valley is 0.0422 m with 0 and 0.0033 m with 1; the bed of steep straight channels moves by 1.1 cm or less (4.4 cm or less with 0) up to the free-outflow edge in 20 hours of bed time (in a river narrower than a cell, the downstream half); volume kept to round-off in a closed box |
| [test/bendsed](../../../test/bendsed/en/README.md) | bed change in a 90° bend (bend correction) | with the correction the bed change on the outer side is 0.078 m lower than on the inner side (0.006 m higher without it); left-right mirror symmetry; dry banks unchanged |
| [test/berode](../../../test/berode/en/README.md) | bank erosion by a dam-break flow in a straight channel (coupled with fixation and slump blocks) | volume conserved; doubling K_b gives 1.996 times the bank loss; fixation applied to the banks gives 1.3e-4 times, and talus covering the foot 0.004 times |
| [test/repose](../../../test/repose/en/README.md) | angle-of-repose collapse of a sand pile | a 45° pile relaxes to the repose angle of 30° with the volume conserved |
| [test/fixation](../../../test/fixation/en/README.md) | growth and decay of the fixation degree and erosion of a bar (f_fixation) | fixation degree agrees with the analytical solution to round-off; in 20 minutes of a flood the bar without fixation loses 2.5 mm on average, while not a single cell of the fixed bar is eroded; lowering the ground uniformly by 0.2 m leaves the fixation degree and the bed change equal to those of the run without the subsidence |
| [test/taupart](../../../test/taupart/en/README.md) | effective shear stress and resistance partition in uniform flow in a steep channel (f_taupart) | the steady transport through the open boundary within ±0.5 % of the capacity by the formula (h/D84 = 8.6, 4.3, 1.0; Ashida-Michiue and MPM), 0 below the threshold (h/D84 = 0.25) |
| [test/bedmix](../../../test/bedmix/en/README.md) | mixed grain sizes (f_bedmix) | single-size limit (to round-off), lowering by static armouring and decay rate of the fines (0.16 %), outflow by eqs. (31) and (32) (within 0.03 %), balance of each class (1e-15 to 1e-14 of the stock) |
| [test/dbmix](../../../test/dbmix/en/README.md) | debris flow with mixed grain sizes (f_debris + f_bedmix) | single-size limit (to round-off), balance of each class 1.3e-12 m³, composition of fluidised and inflowing sediment agrees with the formula and the given data to round-off, totals conserved in alternating runs |
| [examples/joganji_flume](../../../examples/joganji_flume/en/README.md) | mixed grain sizes against a published model experiment (NILIM, Joganji River at 1/100, case 2-1) | area changed and eroded volume close to the measurement (a single size changes too much), correlation of the locations 0.1 to 0.2, the surface coarsens too much |
| [test/wave_shore](../../../test/wave_shore/en/README.md) | longshore transport on a straight shoreline and shadowing by a submerged breakwater (fn_wave) | with σ = 2Δx the low-angle decay rate is 1.03 and the high-angle growth rate 0.80 of the linear theory (0.56 in the second 2.5 h); bed change at the centre of the breakwater shadow 0.23 times |
| [test/wave_river](../../../test/wave_river/en/README.md) | mobile bed of a river mouth and waves (wave_vmax) | with the rule the channel bed differs from the run without waves by at most 0.0097 m (0.004 of the 2.17 m difference without the rule); waves still act on the sea side (13.0 m³) |
| [test/suspend](../../../test/suspend/en/README.md) | two equilibrium formulas; equilibrium and adaptation in a uniform channel | total solid conserved to round-off; equilibrium concentration within 1.4e-6 and 1.5e-6 of the formula; decay rate of adaptation within 1.5e-5 and 3e-6 of the discrete prediction |
| [test/scalarflux](../../../test/scalarflux/en/README.md) | rearranging the discharge that carries the sand (f_scalar_flux), the dispersion of suspended sediment (susp_disp_t) (§4) | the bed of a trench along the flow stays within 0.03 mm (without the rearrangement it deepens by 0.08 to 0.12 m in 3 minutes); the strength of the mixing across the flow is 0.9995 times the theory |
| [test/suspbeta](../../../test/suspbeta/en/README.md) | the settling coefficient from the vertical concentration profile (f_suspbeta), the van Rijn pickup function (f_esform = 3), the river transport formula (f_esform = 4) and the grain roughness (sed_rn) (§3, §4) | the equilibrium concentration at 27 points in uniform-flow channels agrees with the formula within 5.1e-6 and the decay rate of the adaptation with the discretised prediction within 3.7e-4; residual of the total solid in a closed box 1.7e-18 m·cell; with a uniform roughness sed_rn and fluv_taufac give the same result within 5.6e-16 m |
| [test/vegturb](../../../test/vegturb/en/README.md) | the shear that the turbulence in the wakes of stems adds to the sand (fn_vegturb) (§3) | the equilibrium concentration at 12 points in uniform-flow channels agrees with the formula within 2.4e-7 and the bed change by bed load within 5.4e-7; residual of the total sand in a pool 1.1e-14 m·cell |
| [test/secsusp](../../../test/secsusp/en/README.md) | secondary-flow transport of suspended sediment in a rotating flow in an annular channel, with the saturation correction for sharp bends and the volume-fraction limit (§3, §4) | the amount that crossed circles at least 2 m from the walls inward is 0.989–0.999 times the theory (1.002–1.051 times with the correction), 0.993–1.000 times without rearranging the carrying discharges (1.001–1.039 times with the correction), at most 0.2 % without the transport, agreement with the reversed rotation to 8e-8, the amount crossing the circles within 0.11 % when the limit of 0.002 acts, residual of the total solids of order 1e-16 m³ |
| [test/bedfines](../../../test/bedfines/en/README.md) | ledger of fines in the bed (f_bedfines): a dam break in a closed box and a straight channel fed with sediment | with 100 % fines every byte of the saved files matches the run without the ledger; in the closed box the residual of the total solids is 1.1e-16 m³ and that of the fines 2.6e-13 m³; a purely coarse bed produces no suspended load; the stock of supplied fines equals the deposit to within 3.2e-13 m; with capacity feed the bed elevation and the stock at the inlet do not move |
| [test/gvsed](../../../test/gvsed/en/README.md) | sediment exchange in cells with a building porosity (fn_gv): suspended load, slope erosion, debris flow, bed load, mixed grain sizes | total solid and total water kept to round-off (3.9e-7 m·cell in the configuration exchanging water with groundwater), the bed side and the flow side of the mixed-size ledgers agree to all digits, np = 1, 2, 4 identical |
| [test/wash](../../../test/wash/en/README.md) | hillslope erosion under a water mound collapsing in a closed domain with rain | residual of the total solid 0; co-moving update of z and s_d to round-off |
| [test/wetlw](../../../test/wetlw/en/README.md) | lateral spreading of the detached depth (wet_lw) | grid-scale roughness of the erosion depth 0.178 times that without wet_lw, total erosion 1.002 times, total solid conserved |
| [test/splash](../../../test/splash/en/README.md) | dry erosion on a slope with a break | erosion depth agrees with the analytical form to the printed digit (0.1 mm; checked in every cell); exported volume agrees with the prediction to 5 digits (not checked) |
| [test/splashlc](../../../test/splashlc/en/README.md) | growth of perturbations with wavelengths 4 m and 20 m on a cliff edge (spl_lc) | with the curvature on the grid the 4 m one grows ×6.91, faster than the 20 m one (×1.97); with ℓ = 2 m the 20 m one grows ×2.59 and the 4 m one shrinks to ×0.67 |
| [test/splashsat](../../../test/splashsat/en/README.md) | saturated form in a parabolic valley of constant curvature (spl_ksat) | erosion depth agrees with the analytical 0.9 mm to the printed digit (1.2 mm without saturation) |
| [test/splashstrata](../../../test/splashstrata/en/README.md) | erodibility factors of horizontal strata (spl_strata) | the erosion depth of 3 layers and 5 column classes agrees with the analytical solution to the printed digit; a layer with factor 0 does not erode |
| [test/splashslide](../../../test/splashslide/en/README.md) | cohesive / loose cliff | ratio of the relief index on the columns of the initial cliff-face band ×1.24 / ×0.98 (on the loose cliff the soil layer fails, the bedrock cliff remains and no valleys grow) |
| [examples/badland](../../../examples/badland/en/README.md) | valley formation on a plateau edge | valleys grow from the cliff edge with zero surface flow |
| [test/rockfall](../../../test/rockfall/en/README.md) | rule variants of collapse and talus on a plateau, dissolution of talus, and collapse of a cone and of a plateau with a convex shoulder (f_rockfall, rf_iso) | volume conserved (what leaves to the sea or out of the system agrees with the ledgers); the final free-face height is at most the critical height (excess left by the relaxation at most 4.4 mm); dissolution of talus agrees with the analytical value to the printed digit; the slope of the cone with rf_iso = 1 and 2 is within 1 % of the critical slope along the axes and the diagonals; the upper contours of the plateau with a convex shoulder differ by at most 0.16 m with direction with rf_iso = 2 (with 1 the diagonals lie 0.76–0.97 m further in) |
| [test/hillsoil](../../../test/hillsoil/en/README.md) | soil production by weathering and steady hillslopes | agrees with the analytical solutions with a uniform and a distributed (fn_wthr) rate to round-off, cells with multiplier 0 unchanged. On the steady hillslope of uplift, weathering and depth-dependent creep, the soil depth within 0.12 % of H_ss and the cross-slope curvature within 1.1 % of −U/D_eff |
| [test/dissol](../../../test/dissol/en/README.md) | limestone dissolution (water sources 1 to 5, sinks, lateral dissolution, residue, cap, soluble fraction) | ground elevation of 10 configurations agrees with the analytical values to the rounding of the single-precision output (relative 1.2e-6 in configuration E, where the ponding depth changes); a restart continues byte-identically |
| [test/rockinc](../../../test/rockinc/en/README.md) | bedrock incision by flowing water | analytic self-cover solution to the rounding of the single-precision output, quasi-steady cover 4.0e-4, hump of abrasion 1.3e-4, solid, mobile layer and cumulative incision in a closed box agree with the ledgers to the printed digits, steady slope under uplift within 2.2 % of the quasi-analytic solution (within 1.5 % with a supply at the valley head) with the sediment budget closing to the printed digits, τ_b of steep uniform flow 1.0000 to 1.0001 times the balance |
| [test/dbrock](../../../test/dbrock/en/README.md) | rock erosion by debris flows (rock_kdb) | analytic self-cover solution to round-off; total solid in a closed box kept to round-off and agreeing with the ledger to the printed digits; cumulative incision continues through alternating runs and a restart |
| [examples/bedrock_cover](../../../examples/bedrock_cover/en/README.md) | cover effect in bedrock channels | steady incision rates of the 3 models within 2.2 % of the theory, constant versus pulsed supply with the same total, initial cover, retreat of a step |
| [examples/mountain_valley](../../../examples/mountain_valley/en/README.md) | coupled hillslopes and stream of a V-shaped valley | steady hillslopes within 0.15 % of the prediction for the hillslopes alone, stream slope within 0.4 % of the stream-only equation with the hillslope supply added; response to a base-level fall; with pulses of the same mean supply an abrasion-only stream is 1.40 times as steep |

## 10. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the processes explained here are listed (newest first). "Settings that
reproduce earlier results" state the defaults before that date explicitly; changes with an empty cell cannot be undone
by settings. Changes on the shallow-water side (`f_gravity_correction`, which evaluates the shear of sediment
transport along the slope, `f_opening_dynamic`, which sets how blockage is measured, and others) are in the tables of
[steep-slope gravity correction](steep_slope.md) §8 and [passage-width adjustment](passage_width.md) §11. Changes to
the sediment of the coastal wave field (`f_wfsed`), and the limit on the outgoing suspended load, which also applies to
the secondary-flow transport (`susp_secflow`), are in the table of the [wave field explanation](wavefield_models.md)
§13. The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2027-01-01 | The exposure of the wave-driven longshore transport (`fn_wave`), which shows how far the offshore waves reach, is part of the saved state and is read back on restart (§3) | Runs with the longshore transport that were restarted from a saved state. Until then the exposure started from 0 at every restart, and the transport was too small until it had spread to the shore again (with the longshore-transport settings of test/bedmix, one restart changed the bed by up to 1.1–3.5 cm; now the run agrees with an uninterrupted one). Runs that are not restarted do not change | No setting. Deleting `geomorph_wave.dat` from the saved state before the restart gives the earlier result | §84.27 |
| 2026-12-29 | With `fluv_route = 0`, the sand that leaves through free-outflow and radiation edges is also reduced by the factor of the river width, as on the edges inside (§3) | Runs with `fluv_route = 0` (also when it is chosen automatically for the wave-driven bed load `f_wfsed = 1`) in which a river narrower than a cell (`fn_width`) leaves through these edges. Until then the sand left over the full width of the cell, and the outlet kept eroding (in the channel 4 m wide of test/fluvroute, down to the bottom of the soil layer at 5 m in 20 hours of bed time; now 4.4 cm). Runs with the default, 1, do not change | | §152.15 |
| 2026-12-28 | The local slope term (`wave_bslp`) of the wave-driven longshore transport (`fn_wave`) smooths irregularities smaller than the smoothing length whichever way the sand moves (§3) | Runs with `wave_lsm` > 0 and `wave_bslp` > 0 (the default) that have places where the sand moves to the left as seen facing the sea. Until then the term made irregularities grow there (in a trial calculation of a straight beach under offshore waves 1 m high for half a day, the bed, which should hardly change, changed by up to 2.3 m; now by 0.33 m, close to the 0.36 m when the sand moves to the right). In stage 4 of the example delta, the front of the sand platform became straight (until about 1200 h), a spit grew from its northern end, and the area of the land at 1500 h changed from 31.2 to 20.6×10³ m². Runs with `wave_lsm = 0` do not change | | §264 |
| 2026-12-27 | The sand that leaves through free-outflow and radiation edges also includes the corrections of the direction of the bed load (the bed-slope term `fluv_slope` and the secondary flow `f_secflow`) (§3) | Runs that use one of the corrections and lose sand through these edges. Until then less sand passed the outlet than the edges inside, and in a steep river (a Froude number above 0.54) whose sand is close to the capacity a deposit kept growing at the downstream end (in the four steep channels of test/fluvroute 0.13–0.61 m in 20 hours of bed time; now 1.1 cm or less). Runs without the corrections do not change | | §152.14 |
| 2026-12-27 | The default distribution of the bed load over the 8 directions follows the water discharge (default of `fluv_route` 0 → −1 = automatic, which is 1, and 0 only with the wave-driven bed load `f_wfsed = 1`; §3) | Runs with bed load (`f_fluvial = 1`) except those with `f_wfsed = 1`. Until then sand drifted toward the deep side where the depth varies across the flow (in the straight channel of test/fluvroute the rms of the lateral redistribution in 1 hour was 0.0502 m; now 0.0055 m), and a checkerboard oscillation could grow in steep rivers. In runs without the bed-slope term it is better to add `fluv_slope = 1` as well | `fluv_route = 0` | §152.10 |
| 2026-12-27 | With `fluv_route = 1`, which distributes the bed load along the water flux, the discharge per unit width q_w that divides the sand of an edge is the mean of the sizes of the discharge per unit width of the cells on the two sides (§3) | Runs with `fluv_route = 1`. Until then the divisor was the mean depth of the two sides × their mean velocity, which carried less sand where the depth increases along the flow and made the bed upstream of a step wavy with a two-cell period (in the channel with a step of test/fluvroute, the sand that reached the bed below the step was 0.935 times that with `fluv_route = 0`; it is 0.994 times now). No change in a flow of uniform depth and velocity | | §152.9 |
| 2026-12-24 | The fixation surface of inner bars (`f_fixation`) moves with the displacement of the prescribed bed motion (`fn_bedmotion`) (§3) | Runs that combine the fixation with a prescribed bed motion in which submerged cells subside by more than `fix_dzreset` (default 0.1 m). Until then the subsidence was counted as erosion, and the fixation degree of submerged fixed cells returned to 0 although nothing had been eroded (in configuration sub of test/fixation the fixation degree of the submerged bar was 0; now its mean is 0.838, as in the run without the subsidence). Dry cells and uplifts do not change | | §219 |
| 2026-12-23 | At the edges of a seawall (`fn_seawall`, `seawall0`), sediment that moves along the bed (bed load, bank erosion, longshore and swash-zone transport by waves) stops, as at the levees of channels (§3) | Runs that combine a seawall with these processes. Until then the sediment passed the wall by the same formula as without a wall wherever the water level was above the ground behind the wall, even with no water flowing over the crest (in the bed-load configuration of test/wallsed the sediment on the landward side grew by 131 m³; now by 0). In the example tsunami_deposit, where a tsunami overtops the levee, the sand deposited on the lowland differs by 0.2 % or less | | §207 |
| 2026-12-20 | The default way of measuring the free-face height in the window version of rockfall becomes the drop within the disc of radius r_c (default of `rf_iso` 1 → 2; rule 1 of [Rockfall and talus](#rockfall-and-talus-f_rockfall)) | Runs with the window version (`rf_rc` > 0) of rockfall (`f_rockfall`). Before, the drops to the window cells were converted to the distance r_c, and on a convex shoulder that steepens outward a slope descending diagonally read too high (on the plateau with a convex shoulder of test/rockfall, the upper contours of the collapsed plateau lie 0.76–0.97 m further in along the diagonals than along the axes; with the disc they differ by at most 0.16 m with direction). On the window version of the plateau of test/rockfall, the volume moved by rockfall goes from 2358.92 to 2371.45 m³ and the plateau top (z ≥ 9.5 m) from 225 to 221 cells. The neighbour version (`rf_rc` = 0) does not change | `rf_iso = 1` | §197.12 |
| 2026-12-18 | The default way of measuring the free-face height of rockfall becomes the one independent of the slope aspect (default of `rf_iso` 0 → 1; rule 1 of [Rockfall and talus](#rockfall-and-talus-f_rockfall)) | Runs with rockfall (`f_rockfall`). Before, a slope descending diagonally read √2 times higher, and rockfall stopped on the diagonals at 1/√2 of the slope on the axes (a conical hill collapsed into a square pyramid; on the cones of test/rockfall the final diagonal slope goes from 0.705 to 1.000 times the critical slope). Diagonal edges collapse less (on the standard plateau of test/rockfall the volume moved by rockfall goes from 546.47 to 527.47 m³). Combined with avalanching (`f_repose`), rockfall with H_c at or above tan φ_r·Δx (for the window version, about tan φ_r·r_c or above) hardly occurs any more (before, it occurred on diagonal steps; the slump-block configuration of examples/meander lowered H_c from 1.5 to 1.2 m) | `rf_iso = 0` | §197 |
| 2026-12-17 | The runoff in the water source `dissol_src = 5` of limestone dissolution (recharge to the rock + runoff on bare rock) is the rain minus the infiltration, as in `dissol_src = 3` (§7) | Runs with `dissol_src = 5`, in cells whose soil is thinner than `dissol_sdsurf` (bare rock). Before, the runoff was the rain minus the recharge to the rock, which overestimated the runoff where the recharge was smaller than the infiltration and underestimated it where it was larger (in configuration J of test/dissol, a dissolved thickness of 5.2e-4 m where it is 4.6e-4 m). Runs with `dissol_src` 1 to 4 do not change | | §86.9 |
| 2026-12-05 | The erosion depth of dry-slope erosion (`f_splash`) is capped again by the soil depth at the time it is applied (cells whose soil a slope failure or debris flow reduced in the same update; §6) | Runs that combine `f_splash` with `f_debris` (including `f_slide`). Before, erosion could cut below the bedrock surface, leaving cells with negative soil depth and negative groundwater storage (in configuration l of test/splashslide, 31 cells with negative soil depth, the lowest −4.8 mm; now 0. The discharge out of the system goes from 35.72 to 8.22 m³) | | §48.9 |
| 2026-12-05 | The availability of fines in the ledger of fines in the bed (`f_bedfines`) is $`f = \min(1,\ s_f/\min(L_a, s_d))`$ (the exchange layer is capped at the soil depth; [ledger of fines in the bed in the chapter](geomorph.md#ledger-of-fines-in-the-bed-f_bedfines)) | Runs with `f_bedfines`, in cells whose soil is thinner than the exchange-layer thickness $`L_a`$ (thin soil on a non-erodible base, deposits on soil of depth 0). Before, $`s_f/L_a`$ made the availability for erosion and entrainment smaller than the composition, and fines stayed behind (in the feed run of test/bedfines, the fines deposited on the columns of soil depth 0 reached 3.58 mm even at the outlet column; now 0.8–3.4 μm). Cells whose soil is at least $`L_a`$ do not change | | §84.20 |
| 2026-11-29 | In cells with a building porosity (`fn_gv`), the edge flux of bed load is multiplied by the passage ratio of the edge, and the exchange between the flow and the bed by $`g_v`$ (§1) | Landform change in runs with a building porosity. Before, the total solids were not conserved in house cells | | §148.4 |
| 2026-11-05 | The default diagonal share of hillslope creep and of the curvature of dry-slope erosion goes from 0 to 1/3 (4-neighbour 5-point → 8-neighbour 9-point; §2, §6) | The grid-direction bias at short wavelengths close to the grid spacing disappears (on a hill with σ = 2Δ, the difference between the axis-side and diagonal cells at the same distance goes from −1.92 % to −0.03 % for the creep and from −8.4 % to −0.27 % for the κ of dry-slope erosion) | `creep_diagratio = 0`, `spl_diagratio = 0` | §96 |
| 2026-11-04 | The effective gravity $`g_e`$ in the driving stress of bedrock erosion by debris flows (`rock_kdb`) is taken from the magnitude of the ground slope instead of the slope in the flow direction (§7) | Bedrock erosion by debris flows that cross a slope obliquely. Before, $`g_e`$ was overestimated (+7 % at slope 0.4 with the flow 45° off the downhill direction). Runs with `f_gravity_correction = 0`, and uniform slopes with the flow along the steepest slope, are unchanged | | §91 |
| 2026-11-03 | Bed load does not leave through the faces of a section inflow (the normal face of the inflow cell, and the diagonal face opened on a wall side for the inflow section; §3) | Runs that combine a section inflow with bed load and a fixed supply (`inflow_qb`) or no supply. Before, when the flow in the inflow cell swung sideways, bed load left the domain through faces that carry no water (in the tidedom run of stage 7 of example delta, the net outflow through the open boundaries went from 15,041 to 567 m³, and the share of the supply kept in the domain from 69 % to 99 %) | | §19.12 |
| 2026-10-27 | Hillslope creep no longer counts the bed-load outflow through open boundaries a second time (creep carries no sediment out of the domain; §2) | Runs that combine creep with bed load and open boundaries. Before, the boundary cells were dug out (in the channel without supply of test/sedfeed, the eastern end cell by 19.8 m at 300 s and 110 m at 1800 s, whatever the creep coefficient) | | §19.10 |
| 2026-10-27 | In MPI parallel runs, the ground elevation and soil depth at band boundaries are exchanged after the processes that move the ground and before creep and bed load, which read the neighbouring ground | Runs with MPI on 2 or more processes that combine creep with a process that moves the ground before it (bed load, suspended sediment, sheet wash, debris flows, dry-slope erosion and others), or debris flows with bed load. Before, edges at band boundaries mixed values from before and after the update, the sediment volume was not conserved (Σ(z − z0) = 2.5e-5 m·cell with 2 processes in a closed box with bed load and creep), and the results depended on the number of processes (in a mountain stream with debris flows and bed load, the ground elevation with 4 processes differed from 1 process by up to 3.8 mm). Serial results do not change | | §19.9, §28.13 |
| 2026-10-19 | The slope $`S`$ of dry-slope erosion is taken as the maximum downhill gradient to the 8 neighbours (steepest descent) instead of the central difference (default 1 of `spl_sgrad`; table in [dry-slope erosion in the chapter](geomorph.md#dry-slope-erosion-f_splash)) | Runs with dry-slope erosion. With the central difference the two sides cancel at the crest of a ridge, and 1-cell-wide ridges were left uneroded (in the main case of the badland example, the share of the ridge lines that are 1 cell wide went from 56 % to 0 %). Self-formation of valleys and their spacing are unchanged | `spl_sgrad = 0` | §48.4 |
| 2026-10-18 | The supply through the inflow face of capacity feeding at open boundaries (`fluv_bcfeed = 1`) is the net outflow of the inflow cell × `fluv_bcfeed_fac`, instead of the capacity transport from the shear of the inflow cell itself (with factor 1 the bed at the inlet is fixed; §3) | Runs with `fluv_bcfeed = 1`. Before, the positive feedback of bed rise → smaller depth → larger velocity and supply could make the inlet oscillate and diverge (±4 m at the inlet after t = 360 s in the straight channel of test/sedfeed). Example meander was oversupplied (+0.8 m in the inlet reach) | | §84.9 |
| 2026-10-17 | In bed load, when the total outflow from a cell exceeds its soil, the discharge on all edges leaving the cell is scaled by the same factor. Dry cells supply nothing, and nothing is carried onto ground higher than the water surface of the supplying cell (bank faces; §3) | Bed-load runs in which cells with thin soil send sediment out through several edges, and runs with dry, high banks. Before, the sediment of the outflow in excess of the soil was lost (0.032 and 0.080 m³ in trial runs of test/fluvial with soil 1 mm and 0.5 mm thick), and dry bank cells were eroded or received deposits (up to 3.9 cm on dry cells 2 m higher on both banks of a channel 10 cells wide) | | §84.1, §84.2 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^roelvink06]: Roelvink, J. A. (2006): Coastal morphodynamic evolution techniques. *Coastal Eng.*, 53, 277–287. (MORFAC)
[^shields36]: Shields, A. (1936): Anwendung der Ähnlichkeitsmechanik und der Turbulenzforschung auf die Geschiebebewegung. Mitt. Preuss. Versuchsanst. Wasserbau Schiffbau, 26, Berlin.
[^culling60]: Culling, W. E. H. (1960): Analytical theory of erosion. *J. Geol.*, 68, 336–344. (linear diffusion of hillslopes)
[^fernandes97]: Fernandes, N. F. and Dietrich, W. E. (1997): Hillslope evolution by diffusive processes: The timescale for equilibrium adjustments. *Water Resour. Res.*, 33, 1307–1318. (range of diffusivities)
[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129 (stencils whose lowest-order discretisation error is isotropic; checked against the bibliographic record and abstract. That the ENC partition rule gives d = 1/3 follows from the modified equation in developer.md §96)
[^johnstone15]: Johnstone, S. A. and Hilley, G. E. (2015): Lithologic control on the form of soil-mantled hillslopes. *Geology*, 43(1), 83–86. doi:10.1130/G36052.1 (checked against the abstract: when transport scales with both slope and soil depth, rock type shows up in the form of soil-mantled hillslopes. The form of the equation and the doi follow the description of Landlab's DepthDependentDiffuser)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^tinis00]: Takahashi, T., Inoue, M., Nakagawa, H. and Satofuka, Y. (2000): Prediction of sediment runoff from a mountain watershed. *Annual Journal of Hydraulic Engineering, JSCE*, 44, 717–722 (in Japanese). doi:10.2208/prohe.44.717 (The ratio of movable coarse particles K3, eq. (19); the erosion rate of each size class i_sbk = i_sb0 K3 f_bLk C*L, eq. (21); the text states that i_sb0 K3 is the bulk erosion velocity.)
[^tnsk01]: Takahashi, T., Nakagawa, H., Satofuka, Y. and Kawaike, K. (2001): Flood and sediment disasters triggered by 1999 rainfall in Venezuela; A river restoration plan for an alluvial fan. *Journal of Natural Disaster Science*, 23(2), 65–82. <https://jsnds.sakura.ne.jp/jnds/23_2_2.pdf> (Flow regimes by the water-surface slope, eqs. (10) to (12); the critical shear stress of the bed-load regime, eqs. (13) to (17); the erosion rate of each size class, eq. (26); the bulk erosion rate, eq. (31).)
[^tnh90]: Takahashi, T., Nakagawa, H. and Harada, T. (1990): Prediction of debris flow generated by erosion of steep well-graded sediment mixture bed. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 33 B-2, 443–456 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72271> (the erosion of a steep sediment bed does not select grain sizes = §1; fine particles raise the density of the interstitial fluid and thereby the equilibrium concentration = eq. (11); the division into fine and coarse particles = eqs. (12) to (18). Checked against the published text.)
[^tny91]: Takahashi, T., Nakagawa, H. and Yamashiki, Y. (1991): Formation and erosion of debris fan that is composed of sediment mixtures. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 34 B-2, 355–372 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72336> (continuity equation of the coarse particles = eq. (6); erosion and deposition velocities and resistance with the mean grain size over the whole flow depth d_L = eqs. (16) to (18) and (29); grain-size sorting with the flow depth divided into layers = eqs. (23) to (26); the erosion of the fan computed with a single mean grain size, with the armour coat named as the open issue = §2.3 and conclusion 6. Checked against the published text.)
[^hirano71]: Hirano, M. (1971): River-bed degradation with armoring. *Proc. JSCE*, 195, 55–65 (in Japanese; the Japanese title begins with the word "Armoring"). doi:10.2208/jscej1969.1971.195_55 (the exchange-layer concept and the continuity equations per class; uses an exchange-layer thickness of 1 cm, about the largest grain size)
[^egiazaroff65]: Egiazaroff, I. V. (1965): Calculation of nonuniform sediment concentrations. *J. Hydraul. Div. ASCE*, 91(HY4), 225–247. doi:10.1061/JYCEAJ.0001277 (the original hiding function; ENCflow uses the modified form of Ashida and Michiue 1972, eq. (31). The original text has not been seen; the bibliographic data follow the Crossref record)
[^parker04]: Parker, G. (2004): *1D Sediment Transport Morphodynamics with Applications to Rivers and Turbidity Currents*. e-book, Chapter 17, Aggradation and degradation of rivers transporting gravel mixtures. https://hydrolab.illinois.edu/people/parkerg/morphodynamics_e-book.htm (exchange-layer thickness $`L_a = n_a D_{s90}`$ with $`n_a`$ in the range 1 to 2; $`D_{s90}`$ is the D90 of the surface layer. The page gives no year; it is usually cited as 2004)
[^parker08]: Parker, G. (2008): Transport of gravel and sediment mixtures. In: García, M. H. (ed.) *Sedimentation Engineering: Processes, Measurements, Modeling, and Practice*, ASCE Manuals and Reports on Engineering Practice No. 110, ch. 3, 165–251. doi:10.1061/9780784408148.ch03 ($`L_a = n_a D_{90}`$ with $`n_a`$ an order-one calibration value; checked in the author's public draft, the wording of the published version has not been checked)
[^ribberink87]: Ribberink, J. S. (1987): *Mathematical modelling of one-dimensional morphological changes in rivers with non-uniform sediment*. Doctoral thesis, Delft University of Technology (Communications on Hydraulic and Geotechnical Engineering, Report No. 87-2). https://resolver.tudelft.nl/uuid:bdfc1519-a71d-4752-83f7-3ebf1bb890e9 (ill-posedness of the exchange-layer equations)
[^stecca14]: Stecca, G., Siviglia, A. and Blom, A. (2014): Mathematical analysis of the Saint-Venant-Hirano model for mixed-sediment morphodynamics. *Water Resour. Res.*, 50(10), 7563–7589. doi:10.1002/2014WR015251
[^chavarrias18]: Chavarrías, V., Stecca, G. and Blom, A. (2018): Ill-posedness in modeling mixed sediment river morphodynamics. *Adv. Water Resour.*, 114, 219–235. doi:10.1016/j.advwatres.2018.02.011
[^chavarrias19]: Chavarrías, V., Arkesteijn, L. and Blom, A. (2019): A well-posed alternative to the Hirano active layer model for rivers with mixed-size sediment. *J. Geophys. Res. Earth Surf.*, 124(11), 2491–2520. doi:10.1029/2019JF005081 (§2.1: the active layer thickness is the range covering most (e.g. 95 %) of the probability density of the bed elevation, and in a model that does not resolve bedforms it is related to the bedform height)
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
[^rickenmann11]: Rickenmann, D. and Recking, A. (2011): Evaluation of flow resistance in gravel-bed rivers through a large field data set. *Water Resour. Res.*, 47, W07538. doi:10.1029/2010WR009793 (base level resistance eq. (23); resistance partitioning and bed load eq. (32))
[^ferguson07]: Ferguson, R. (2007): Flow resistance equations for gravel- and boulder-bed streams. *Water Resour. Res.*, 43, W05427. doi:10.1029/2006WR005422 (from the reference list and eq. (10a) of Rickenmann & Recking 2011; the paper itself not read)
[^nitsche11]: Nitsche, M., Rickenmann, D., Turowski, J. M., Badoux, A. and Kirchner, J. W. (2011): Evaluation of bedload transport predictions using flow resistance equations to account for macro-roughness in steep mountain streams. *Water Resour. Res.*, 47, W08513. doi:10.1029/2011WR010645 (comparison of five partitioning approaches; the Rickenmann & Recking approach is eqs. (15)–(18), the slope reduction eq. (26), e = 1.5)
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
[^itakura80]: Itakura, T. and Kishi, T. (1980): Open channel flow with suspended sediments. *J. Hydraul. Div. ASCE*, 106(HY8), 1325–1343. (implemented in the form of eqs. (3)–(5) of chapter 4 of the iRIC textbook "Practical river hydraulics")
[^vanrijn84]: van Rijn, L. C. (1984): Sediment pick-up functions. *J. Hydraul. Eng.*, 110(10), 1494–1502. doi:[10.1061/(ASCE)0733-9429(1984)110:10(1494)](https://doi.org/10.1061/%28ASCE%290733-9429%281984%29110%3A10%281494%29) (the formula and its range follow van Rijn et al. 2019; the original text has not been checked)
[^vanrijn19]: van Rijn, L. C., Bisschop, R. and van Rhee, C. (2019): Modified sediment pick-up function. *J. Hydraul. Eng.*, 145(1), 06018017. doi:[10.1061/(ASCE)HY.1943-7900.0001549](https://doi.org/10.1061/%28ASCE%29HY.1943-7900.0001549)
[^vanrijnsimple]: van Rijn, L. C.: Simple general formulae for sand transport in rivers, estuaries and coastal waters. <https://www.leovanrijn-sediment.com/papers/Formulaesandtransport.pdf> (critical velocity, eq. (3.5); suspended transport, eq. (6.3a). The original paper is van Rijn 2007, *J. Hydraul. Eng.*, 133(6), 668–689)
[^holmes96]: Holmes, R. R., Jr. (1996): Sediment transport in the lower Missouri and the central Mississippi Rivers, June 26 through September 14, 1993. *U.S. Geological Survey Circular*, 1120-I. <https://pubs.usgs.gov/publication/cir1120I> (measurements of suspended sediment and bed sand during the 1993 flood)
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
[^partheniades65]: Partheniades, E. (1965): Erosion and deposition of cohesive soils. *J. Hydraul. Div. ASCE*, 91(HY1), 105–139.
[^blanckaert09]: Blanckaert, K. (2009): Saturation of curvature-induced secondary flow, energy losses, and turbulence in sharp open-channel bends: Laboratory experiments, analysis, and modeling. *J. Geophys. Res.*, 114, F03015. doi:10.1029/2008JF001137 (In sharp bends the secondary flow does not grow in proportion to the curvature but levels off: "saturation". As summarised by Blanckaert and de Vriend (2010); the paper itself not checked)
[^bdv10]: Blanckaert, K. and de Vriend, H. J. (2010): Meander dynamics: A nonlinear model without curvature restrictions for flow in open-channel bends. *J. Geophys. Res.*, 115, F04011. doi:10.1029/2009JF001301 ($`\alpha_s`$ of eq. (15) ($`\alpha_U`$ in this page), the bend parameter $`\beta`$ of eq. (16), and the nonlinear correction of eqs. (17), (18) and Fig. 2b (the solution of the model of Blanckaert and de Vriend 2003 divided by the linear solution of de Vriend 1977). The values of curve 2 are read off the figure. developer.md §183)
[^baar19]: Baar, A. W., Boechat Albernaz, M., van Dijk, W. M. and Kleinhans, M. G. (2019): Critical dependence of morphodynamic models of fluvial and tidal systems on empirical downslope sediment transport. *Nat. Commun.*, 10, 4903. doi:10.1038/s41467-019-12753-x (how the strength of the slope effect relates to the grid and to the depth of channels)
[^rz54]: Richardson, J. F. and Zaki, W. N. (1954): Sedimentation and fluidisation: Part I. *Trans. Inst. Chem. Eng.*, 32, 35–53. (Settling velocity $`w = w_0 (1 - C)^{4.65}`$ (at small particle Reynolds numbers); the paper itself not checked)
[^xbeach]: XBeach documentation, Input parameters (https://xbeach.readthedocs.io/en/latest/input_parameters.html): cmax (upper limit on the sediment concentration; default 0.1)
[^yamashita22]: Yamashita, K., Yamazaki, Y., Bai, Y., Takahashi, T., Imamura, F. and Cheung, K. F. (2022): Modeling of sediment transport in rapidly-varying flow for coastal morphological changes caused by tsunamis. *Marine Geology*, 449, 106823. doi:10.1016/j.margeo.2022.106823 (the friction velocity that moves the sand uses a grain roughness coefficient $`n_s`$ different from Manning's n; the n = 0.01 of a flume experiment with 0.2 mm sand is estimated as $`k_s^{1/6}/(7.66\sqrt{g})`$ with $`k_s = 2.5\,d_{50}`$)
[^tanino08jfm]: Tanino, Y. and Nepf, H. M. (2008): Lateral dispersion in random cylinder arrays at high Reynolds number. *Journal of Fluid Mechanics*, 600, 339–371. (formula cited from Eq. (25) of [^tseng21])
[^tseng21]: Tseng, C.-Y. and Tinoco, R. O. (2021): A two-layer turbulence-based model to predict suspended sediment concentration in flows with aquatic vegetation. *Geophysical Research Letters*, 48(3), e2020GL091255. doi:10.1029/2020GL091255 (Eqs. (25) and (27) and the summary of studies on stem turbulence; checked against the authors' accepted manuscript)
[^fujii09]: Fujii, N., Ikeno, M., Sakakiyama, T., Matsuyama, M., Takao, M. and Mukohara, T. (2009): Hydraulic experiment on flow and topography change in harbor due to tsunami and its numerical simulation. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1), 291–295 (in Japanese). doi:10.2208/kaigan.65.291 (Eq. (8) is the exponential concentration profile, and eq. (9) the vertical diffusivity $`k_z = \kappa u_* (h + \eta) c_k`$ with $`c_k`$ = 0.2, following Fujii et al. 1998. The printed eq. (10) lacks $`k_z`$ in the denominator; by dimensions it reads as the near-bed concentration $`a\,\bar C/(1 - e^{-a})`$. developer.md §182)
[^trottet25]: Trottet, B., Noto, D., Jerolmack, D. J. and Ulloa, H. N. (2025): Sandball genesis from raindrops. *Proc. Natl. Acad. Sci. USA*, 122(52), e2519392122. (grain aggregates rolled by raindrops)
[^smith72]: Smith, T. R. and Bretherton, F. P. (1972): Stability and the conservation of mass in drainage basin evolution. *Water Resour. Res.*, 8, 1506–1529.
[^perron09]: Perron, J. T., Kirchner, J. W. and Dietrich, W. E. (2009): Formation of evenly spaced ridges and valleys. *Nature*, 460, 502–505.
[^heimsath97]: Heimsath, A. M., Dietrich, W. E., Nishiizumi, K. and Finkel, R. C. (1997): The soil production function and landscape equilibrium. *Nature*, 388, 358–361.
[^coulthard13]: Coulthard, T. J., Neal, J. C., Bates, P. D., Ramirez, J., de Almeida, G. A. M. and Hancock, G. R. (2013): Integrating the LISFLOOD-FP 2D hydrodynamic model with the CAESAR model: implications for modelling landscape evolution. *Earth Surf. Process. Landforms*, 38, 1897–1906.
[^white84]: White, W. B. (1984): Rate processes: chemical kinetics and karst landform development. In: La Fleur, R. G. (ed.) *Groundwater as a Geomorphic Agent*, Allen & Unwin, 227–248. (maximum denudation rate D = (P − E) c_eq/ρ)
[^gabrovsek09]: Gabrovšek, F. (2009): On concepts and methods for the estimation of dissolutional denudation rates in karst areas. *Geomorphology*, 106, 9–14.
[^howard83]: Howard, A. D. and Kerby, G. (1983): Channel changes in badlands. *Geol. Soc. Am. Bull.*, 94, 739–752. (Erosion rate of bedrock channels expressed by the bed shear stress during floods; checked against the abstract)
[^tucker97]: Tucker, G. E. and Slingerland, R. (1997): Drainage basin responses to climate change. *Water Resour. Res.*, 33(8), 2031–2047. doi:10.1029/97WR00409 (bedrock channel incision $`\partial h_b/\partial t = -k_t(\tau - \tau_c)`$ = equation (15), page 2035. The paper credits the idea that incision is proportional to the bed shear stress (or some power thereof) to Howard & Kerby (1983) and Howard (1994), and takes the linear dependence from Howard & Kerby (1983); checked in the text of the published version)
[^shobe17]: Shobe, C. M., Tucker, G. E. and Barnhart, K. R. (2017): The SPACE 1.0 model. *Geosci. Model Dev.*, 10, 4577–4604. doi:10.5194/gmd-10-4577-2017 (the exponential cover form checked in the Landlab source)
[^sklar04]: Sklar, L. S. and Dietrich, W. E. (2004): A mechanistic model for river incision into bedrock by saltating bed load. *Water Resour. Res.*, 40, W06301. doi:10.1029/2003WR002496 (saltation–abrasion model eqs. (1) and (24a), linear cover assumption eq. (7), rock strength coefficient k_v Table 4, reference site values Table 3)
[^sklar06]: Sklar, L. S. and Dietrich, W. E. (2006): The role of sediment in controlling steady-state bedrock channel slope: Implications of the saltation–abrasion incision model. *Geomorphology*, 82, 58–83. doi:10.1016/j.geomorph.2005.08.019 (saltation–abrasion model eq. (1), model classification eq. (20) and Table 2, components of steady-state slope eqs. (32)–(34), intermittency eqs. (13)–(19))
[^turowski07]: Turowski, J. M., Lague, D. and Hovius, N. (2007): Cover effect in bedrock abrasion. *J. Geophys. Res.*, 112, F04006. doi:10.1029/2006JF000697
[^zhang15]: Zhang, L., Parker, G., Stark, C. P., Inoue, T., Viparelli, E., Fu, X. and Izumi, N. (2015): Macro-roughness model of bedrock–alluvial river morphodynamics. *Earth Surf. Dynam.*, 3, 113–138. doi:10.5194/esurf-3-113-2015 (checked against the abstract)
[^inoue16]: Inoue, T., Iwasaki, T., Parker, G., Shimizu, Y., Izumi, N., Stark, C. P. and Funaki, J. (2016): Numerical simulation of effects of sediment supply on bedrock channel morphology. *J. Hydraul. Eng.*, 142(7), 04016014. doi:10.1061/(ASCE)HY.1943-7900.0001124 (abrasion law eq. (16), cover fraction eq. (17), transverse bedload eq. (12))
[^stock03]: Stock, J. D. and Dietrich, W. E. (2003): Valley incision by debris flows: Evidence of a topographic signature. *Water Resour. Res.*, 39(4), 1089. doi:10.1029/2001WR001057 (checked against the abstract: the inverse power law between slope and area rarely extends to slopes steeper than 0.03 to 0.10)
[^stock05]: Stock, J. D., Montgomery, D. R., Collins, B. D., Dietrich, W. E. and Sklar, L. S. (2005): Field measurements of incision rates following bedrock exposure: Implications for process controls on the long profiles of valleys cut by rivers and debris flows. *Geol. Soc. Am. Bull.*, 117(1–2), 174–194. doi:10.1130/B25560.1 (checked against the abstract: erosion pins in valleys of weak rock show up to cm/yr; in debris-flow valleys the episodic debris flows are the main agent)
[^stock06]: Stock, J. D. and Dietrich, W. E. (2006): Erosion of steepland valleys by debris flows. *Geol. Soc. Am. Bull.*, 118(9/10), 1125–1148. doi:10.1130/B25902.1 (inertial normal stress eqs. (5) and (11); erosion law eqs. (14), (15) and (18))
[^hsu08]: Hsu, L., Dietrich, W. E. and Sklar, L. S. (2008): Experimental study of bedrock erosion by granular flows. *J. Geophys. Res.*, 113, F02001. doi:10.1029/2007JF000778 (checked against the abstract and secondary accounts)
[^berger11]: Berger, C., McArdell, B. W. and Schlunegger, F. (2011): Direct measurement of channel erosion by debris flows, Illgraben, Switzerland. *J. Geophys. Res.*, 116, F01002. doi:10.1029/2010JF001722 (direct measurement of the timing and depth of erosion of a sediment bed)
[^mccoy13]: McCoy, S. W., Tucker, G. E., Kean, J. W. and Coe, J. A. (2013): Field measurement of basal forces generated by erosive debris flows. *J. Geophys. Res. Earth Surf.*, 118, 589–602. doi:10.1002/jgrf.20041 (checked against the abstract: the bedrock floor was lowered by 36 to 64 mm over the observation period; a deposit about 5 cm thick shields the bed from impacts)
[^mcguire23]: McGuire, L. A., McCoy, S. W., Marc, O., Struble, W. and Barnhart, K. R. (2023): Steady-state forms of channel profiles shaped by debris flow and fluvial processes. *Earth Surf. Dynam.*, 11(6), 1117–1143. doi:10.5194/esurf-11-1117-2023 (checked against the abstract: a family of erosion laws in flow depth and slope)
[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (Eq. (22) attributes the μs, μk of the transverse-slope correction to Hasegawa (1984), and the notation table states μs = 1.0, μk = 0.45; eq. (18) states N* = 7.0 [Engelund 1974]. Checked in developer.md §84.12)
[^hasegawa81]: Hasegawa, K. (1981): Bank-erosion discharge based on a non-equilibrium theory. *Proceedings of the Japan Society of Civil Engineers*, 316, 37–50 (in Japanese). doi:10.2208/jscej1969.1981.316_37 (the steady solution for the motion of a grain on a slope, eq. (19) tan γ̄ = −tan θ/{μk √(μ* T*)} (γ̄: direction of the grain motion measured from the flow direction, θ: transverse slope angle, T* = τ*/(τ*c cos θ) (eq. (8)), μ* = μs/μk (eq. (9))), can be written tan γ̄ = −tan θ √(τ*c cos θ/(μs μk τ*)), which has the same form as the transverse-slope correction γ for cos θ ≈ 1. §84.23)
[^hasegawa89]: Hasegawa, K. (1989): Universal bank erosion coefficient for meandering rivers. *J. Hydraul. Eng.*, 115(6), 744–765. (T = √(τ*c/(μs μk τ*0)) in eq. (6) has the same form as the transverse-slope correction γ; the paper attributes the equation to Hasegawa (1981) and uses μs = 1.0, μk = 0.7 for its order-of-magnitude estimate. §84.12)
[^engelund74]: Engelund, F. (1974): Flow and bed topography in channel bends. *J. Hydraul. Div. ASCE*, 100(HY11), 1631–1648. (Cited by Asahi et al. (2013) as the source of the secondary-flow coefficient N* = 7.0; the paper itself not checked)
[^chatanantavet09]: Chatanantavet, P. and Parker, G. (2009): Physically based modeling of bedrock incision by abrasion, plucking, and macroabrasion. *J. Geophys. Res.*, 114, F04018. doi:10.1029/2008JF001044 (source of the abrasion law used by Inoue et al. (2016); the paper itself not checked)
[^whipple02]: Whipple, K. X. and Tucker, G. E. (2002): Implications of sediment-flux-dependent river incision models for landscape evolution. *J. Geophys. Res.*, 107. doi:10.1029/2000JB000044 (cited for the classification of Sklar & Dietrich (2004); the paper itself not checked)
[^parker11]: Parker, G., Shimizu, Y., Wilkerson, G. V., Eke, E. C., Abad, J. D., Lauer, J. W., Paola, C., Dietrich, W. E. and Voller, V. R. (2011): A new framework for modeling the migration of meandering rivers. *Earth Surf. Process. Landforms*, 36(1), 70–86. (A framework that treats the migration of the eroding bank and of the depositing bank with separate relations; checked against the abstract)
