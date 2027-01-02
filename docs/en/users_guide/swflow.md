# Shallow water flow computation (&list_enc and numerical constants)

> English mirror of docs/users_guide/swflow.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Tuning parameters for the core surface water computation (the shallow water equations on the ENC grid).
**The defaults are set so that the model runs reasonably as is.** The settings in this chapter are for accuracy/cost
tuning and numerical experiments; ordinary computations need none of them. The settings to change for a particular type of
computation are collected in [Recommended values by pattern](#recommended-values-by-pattern).

The equations and the basis of the defaults are on these explanation pages.

- Grid geometry, continuity equation, cell-velocity reconstruction, terms of the momentum equation, time integration,
  Courant number and numerical constants: [ENC grid and time integration](encgrid.md)
- Advection term: [Advection schemes](advection.md). The rules that act in narrow channels are in
  [One-cell-wide channels and the upwind donors of the advection term](advection_donor.md),
  [The cap on the edge depth toward higher ground](dry_head_cap.md) and [Passage-width adjustment](passage_width.md)
- Diffusion term: [The diffusion term of the momentum equation](diffusion.md)
- Non-hydrostatic correction: [Non-hydrostatic correction](nonhydrostatic.md)
- The lag of fronts advancing over dry ground, and the computations that call for `f_front_velocity`:
  [The lag of a flood front advancing over dry ground](front_lag.md)
- Flow over and down levees, weirs and cliffs made of terrain, and the computations that call for `f_overfall`:
  [Overflow and free overfall](overflow.md)
- The meaning of each term of the shallow water equations and the differences between the dynamic wave, local
  inertia, the diffusion wave and the kinematic wave: the primer
  [The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md)
- How to combine a computation that routes rain (rainfall-runoff), and the roughness used on slopes:
  [Rainfall-runoff chapter](runoff.md)

**Contents**

- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Choice of scheme (&list_sysparam)](#choice-of-scheme-list_sysparam)
- [Numerical constants (&list_sysparam)](#numerical-constants-list_sysparam)
- [Tuning the ENC computation (&list_enc)](#tuning-the-enc-computation-list_enc)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Output and monitoring](#output-and-monitoring)
- [Format examples](#format-examples)
- [Relation to verification](#relation-to-verification)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

![ENC grid and adaptive Runge-Kutta](../../figs/swflow_enc_en.svg)

**(a) ENC grid.** Depth h and ground elevation z are at cell centres. Edges to the eight surrounding cells (four axis
and four diagonal directions) carry the normal velocity uv and flux per unit width mn. Filled squares mark axis-edge
quantities; open squares mark diagonal-edge quantities. Cell-centre velocities u, v are reconstructed by combining edge
velocities with geometric weights. The allocation of the diagonal passage widths is set by p_diagratio, whose default
makes the eight passage widths equal ([ENC grid §2](encgrid.md#2-geometry-of-the-enc-grid)). The formulation and
verification of the grid are in the original paper[^tada26]; what it means to exchange water with the diagonal cells
that touch at a corner is explained in [Eight and four neighbours](connectivity.md).

**(b) STG grid.** This is a [four-neighbour](connectivity.md) staggered grid for legacy comparisons. Depth and ground
elevation are at cell centres (internal arrays D and H). The x-direction flux per unit width M is on east/west faces
(squares), and the y-direction flux per unit width N is on north/south faces (diamonds). Output cell velocities u, v
are the mean flux on the two opposing faces divided by cell depth (zero below the threshold depth). Restart, subgrid
channels and levees, internal hydraulic structures, seawalls, ponds and other features cannot be used in STG
([ENC grid §9](encgrid.md#9-stg-grid-legacy)).

Panels (a)/(b) are square-cell schematics highlighting the connections and quantity locations associated with the
central cell. **(c) Adaptive Runge-Kutta decision band** (with `f_adaptive_runge = 1`; the default 0 does not use it). The
explicit candidate flux per unit width is compared with its previous-step value; edges outside the threshold band are
recomputed with four RK stages. The decision rule, the
stages and the Runge statistic are in [ENC grid §6](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme).

## Just try it (minimal input)

Everything in this chapter **runs with the defaults** - fn_enc need not be
written. The defaults enable the wet/dry front stabilization
(f_exflux_reduction) and the steep-slope gravity correction
(f_gravity_correction), a safe combination for tsunamis, inundation and
flood runoff alike.

## Choice of scheme (&list_sysparam)

| Parameter | Default | Meaning |
|---|---|---|
| f_gridsystem | 0 | grid. 0: ENC grid (default), 1: STG (four-neighbour staggered grid; legacy-compatible, for comparison. Restart, the domain mask, two or more MPI processes and other features cannot be used). → [ENC grid §9](encgrid.md#9-stg-grid-legacy) |
| f_govequation | 0 | governing equations. 0: dynamic wave (all terms; default), 1: local inertia (no advection term), 2: kinematic wave (no advection term and no depth-gradient part of the pressure term). → [primer](shallow_water.md#encflow) |
| f_check_cfl | 1 | monitoring of the Courant number Cn. 1: stop when Cn > 1 (default), 0: monitor only, 2: judge on the advective Cn without the wave speed (the Cn column and output also become the advective Cn). → [ENC grid §7](encgrid.md#7-courant-number-and-time-step) |

- Local inertia (1) and the kinematic wave (2) are for sensitivity experiments and comparison with other models. For
  inundation and runup involving wetting and drying, keep the dynamic wave.
- With 1 and 2 the local term (the time change of the velocity) remains. Some texts and figures of the examples call
  setting 1 the "diffusive wave" (it is the same setting).
- The meaning of the terms, the kinds of approximation and the phenomena they are used for, and the reason the dynamic
  wave is the default are in
  [The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md).

## Numerical constants (&list_sysparam)

| Parameter | Default | Meaning (basis in [ENC grid §8](encgrid.md#8-parameters-and-the-basis-of-their-defaults)) |
|---|---|---|
| dd | 0.001 | threshold depth (m). An edge whose two cells are both below it carries no flux |
| dv | 0.001 | lower bound of the depth used in the friction term (m) |
| vv | 0.01 | lower bound of the velocity used in the friction term (m/s) |
| gg | 9.8 | gravitational acceleration (m/s^2) |
| cm / cd / kk | 2.0 / 1.0 / 1.0 | added-mass coefficient C_a of building clusters, drag coefficient of a single building and correction of the drag coefficient of the group (below 1 for sheltering, above 1 for blockage; 1 is no correction). Used together with gv and bb of the [geographic information](geoinfo.md). → [ENC grid §5](encgrid.md#5-terms-of-the-momentum-equation) |

## Tuning the ENC computation (&list_enc)

Enabled via `fn_enc` (even without it, the core runs with the
defaults). `&list_enc` holds settings of the ENC grid; with the legacy STG grid
(`f_gridsystem = 1`), writing `fn_enc` stops the run at start-up
([ENC grid §9](encgrid.md#9-stg-grid-legacy)).

```
&list_enc
  f_bore_visc = 1                ! viscosity that acts only at the front of bores (for runs that read the depth or the
                                 !   arrival of the bore of a tsunami or a dam failure)
/
```

**Time integration** (details in [§6 of the explanation](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme))

- The default time integration is explicit Euler per edge. The friction is solved with a formula that also counts the
  change of the velocity within the step, so the velocity does not overshoot with a long time step even in thin flow on
  steep slopes ([test/fricstep](../../../test/fricstep/en/README.md)).
- `f_adaptive_runge = 1` uses the **adaptive Runge-Kutta scheme**. Only the edges whose explicit flux per unit width
  leaves the band between 1/thr and thr times the previous-step value (reversals included) are recomputed in four stages.
  The **Runge column** on the screen is the share of recomputed edges. Bores run faster than the solution, and thin flow
  on steep slopes can stall with a long time step, so use it only in computations that reproduce the results of earlier
  versions. The effect of the threshold is demonstrated in
  [tutorial Step 2](../../../tutorials/wave/en/README.md#step-2-setting-enc-parameters).
- The advective terms and the edge depths of the continuity equation are taken at the head of
  the step. As a result, the height of a wave travelling on a current, or of a large-amplitude wave (a solitary wave,
  the leading wave of an undular bore), changes in proportion to the time step. `f_time_center = 1` takes these two at
  the half step and removes that error.
  - Keep the Courant number at 0.5 or below. Above it, a computation of supercritical flow with weak friction can
    diverge and stop (aim at 0.4 or below in supercritical flow; if any step exceeds 0.5, a warning is written to the
    standard error output).
  - The position and height of a bore (hydraulic jump) do not improve.
- At the front of a bore (a step of the depth that travels while staying steep), a numerical **spike**, higher than the
  level behind, stands in one to three cells. In computations that read the
  maximum depth or the arrival of a bore, such as a tsunami running up a river or the failure of a dam, use the viscosity
  that acts only at the front, `f_bore_visc = 1`
  ([§6.5 of the explanation](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there)).

| Parameter | Default | Meaning |
|---|---|---|
| f_adaptive_runge | 0 | adaptive Runge-Kutta. 0: not used (default), 1: only the edges whose flux leaves the decision band are recomputed with four RK stages (the advection term stays at time level n; for computations that reproduce the results of earlier versions). → [ENC grid §6](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme) |
| p_adprunge_thresh | 1.5 | threshold thr of the recomputation of f_adaptive_runge = 1 (1.1 or more; smaller values recompute more edges. Accuracy is better gained by reducing dt). Not used with 0 (writing it gives a warning at the start of the run). → [ENC grid §6](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme) |
| f_time_center | 0 | 1: take the advective terms and the edge depths of the continuity equation at the half step. Needs f_advection_scheme 2 or 3 and f_govequation 0. Keep the Courant number at 0.5 or below. → [ENC grid §6](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme) |

**Flux and stabilization**

| Parameter | Default | Meaning |
|---|---|---|
| f_gravity_correction | 2 | steep-slope correction. 2: effective gravity g cos²θ (Ni et al. 2019[^ni19]) and friction and sediment shear measured from the slope-parallel speed and the bed-normal depth (default), 1: effective gravity only, 0: none, 3: 2 plus a variable gravity g′ in the water-surface gradient term (experimental; [steep-slope page §2.6](steep_slope.md#26-variable-gravity-of-the-water-surface-gradient-term-3-experimental)). → [ENC grid §5](encgrid.md#5-terms-of-the-momentum-equation) |
| f_overfall | 0 | flow over and down steps of the terrain (crests of levees and weirs, edges of cliffs). 1: put a floor under the force that pushes the water out at the edge of a step, and cap the discharge over a one-cell crest with critical flow (needs f_govequation = 0), 0: none (default). → [Overflow and free overfall §3.3](overflow.md#33-f_overfall--1) |
| f_wall_length | 1 | matches the discharge over virtual walls (channel levees, seawalls, paddy ridges) to the weir formula per length of the wall. 1: yes (default), 0: adds the passage widths of the edges in eight directions as they are (1.17 to 1.31 times the length of the wall; for reproducing earlier versions; the [passage width of rows next to a wall](passage_width.md#7-limits-and-known-biases-of-the-adjustment) also returns to the earlier treatment). → [Channel models §1](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges) |
| f_exflux_reduction | 1 | suppression of excessive outflow. Prevents negative depths at fronts advancing over dry ground (keep 1 in computations with dry beds). → [ENC grid §5](encgrid.md#5-terms-of-the-momentum-equation) |
| f_bore_visc | 0 | viscosity that acts only at the front of bores. 1: lowers the numerical spike at the front of a bore (from about 40 % of the jump to 4–14 %). Use it in computations that read the maximum depth or the arrival of a bore (a tsunami running up a river, the failure of a dam); f_adaptive_runge stays at its default 0. Not needed for floods and inundation. Needs f_advection_scheme 2 or 3 and f_govequation 0. → [ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) |
| p_bore_visc | 2 | coefficient of the viscosity of f_bore_visc = 1 (the larger, the lower the spike and the wider the front; normally not changed). → [ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) |
| f_front_velocity | 0 | reduces the lag of a front advancing onto a dry bed. 1: use it for laboratory-scale computations such as reproducing hydraulic experiments, and when looking at arrival times very close to where the water comes out. Keep 0 for field-scale computations (the extent and the arrival times of the inundation hardly change). → [front lag §5](front_lag.md#5-using-encflow); definition: [ENC grid §5.3](encgrid.md#53-flux-and-wetdry-rules) |
| f_hcap_upwind | 1 | edge depth. 1: the mean of both cells capped by the upwind depth (default), 0: the mean of both cells (non-hydrostatic waves without breaking or bores), 2: the upwind depth (required in non-hydrostatic runs with breaking or bores), 3: as 1, with the cap relaxed on deeply submerged slopes (a river with sloping banks represented by a few cells; use together with f_dry_head_cap = 5). → [ENC grid §3](encgrid.md#3-continuity-equation), [edge-depth cap §4.2](dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope), [non-hydrostatic §8](nonhydrostatic.md#8-range-of-validity-and-practical-points) |
| f_friction_fastmath | 0 | table approximation of h^(-4/3) in the friction term. 0: exact (default), 1-5: coarser and faster (relative error 2e-4 to 6 %). → [ENC grid §8](encgrid.md#8-parameters-and-the-basis-of-their-defaults) |
| p_diagratio | 2/(2+sqrt(2)) | share of the passage width given to the diagonal edges; the default makes the eight passage widths equal (normally not changed). → [choosing the diagonal share d](diagratio.md) |

**Advection and diffusion terms**

- The advection (inertia) term, with the default momentum-conservative scheme plus MUSCL (scheme 3), handles bores,
  hydraulic jumps and flood waves on real terrain. Normally it needs no change.
- The diffusion term (horizontal diffusion of momentum by an eddy viscosity) is off by default. It is not needed for
  numerical stability.
- The equations, schemes and stencils are in [Advection schemes](advection.md); the eddy-viscosity models,
  discretisation and stability condition are in [The diffusion term of the momentum equation](diffusion.md).

To just try the diffusion term, one line is enough (zero-equation model; the coefficient follows from the flow and the
roughness).

```
&list_enc
  f_diffusion_term = 2    ! diffusion term (zero-equation model; advection stays at the default)
/
```

**Practical points** (details in [§5 of the advection page](advection.md#5-properties-and-choice) and [§6 of the diffusion page](diffusion.md#6-where-to-use-it-and-cautions))

- **Use the advection term with its defaults.** The default is scheme 3 combined with the rules that act in narrow
  channels (`f_advection_donor = 4`, `f_advection_bend = 2`, `f_advection_lateral = 2`, `f_dry_head_cap = 4`,
  `f_opening_dynamic = 3`). These rules are ENCflow's own; what each one does is in
  ["The default computation in brief" of the advection page](advection.md#the-default-computation-in-brief).
- **The defaults of `f_advection_donor`, `f_advection_bend`, `f_advection_lateral` and `f_dry_head_cap` are values
  meant to be used together.** Changing only one of them gives a combination that is not meant to be used
  ([advection §8.2](advection.md#82-values-that-reproduce-results-of-earlier-versions)).
- **Values chosen for a purpose**: strong bores oblique to the grid axes (`f_advection_diagonal`), the edges near a
  segment inflow (`f_inflow_edge`) and first-order upwind for coarse problems (`f_advection_scheme = 2`) are in
  [advection §8.1](advection.md#81-values-chosen-for-a-purpose); when to change `f_opening_dynamic` (longshore currents along a beach of uniform slope, narrow openings in a wall and others) is in
  [passage-width adjustment §8.1](passage_width.md#81-choosing-the-settings).
- **To reproduce results of earlier versions**, see the last row of "Recommended values by pattern" below.
- **The diffusion term is for** the transverse velocity distribution of channels and circulation in bays.
  - With `f_diffusion_term = 2` no coefficient is needed; the roughness n sets the size of ν (typically
    0.01–0.1 m²/s).
  - The constant viscosity (model 1) requires an explicit `p_diffusion_nu`, kept below the explicit bound
    Δx²/(2.83 dt) (a warning is printed above it).
- **Mass** is conserved exactly whatever the advection and diffusion settings.
- **Cost**: schemes 2 and 3 cost +12–27 % over scheme 1. The rules that act in narrow channels lengthen the computing
  time further in runs with rain ([upwind donors §7](advection_donor.md#7-usage-and-limits)). The diffusion term adds
  no computation when off.
- **Verification cases**: bores [test/dambreak](../../../test/dambreak/en/README.md) (along a grid axis) and
  [test/obliquebore](../../../test/obliquebore/en/README.md) (oblique), bends, steps and lateral inflow
  [test/bendloss](../../../test/bendloss/en/README.md), hillslope flow
  [test/hillslope](../../../test/hillslope/en/README.md), real terrain
  [test/chichibu](../../../test/chichibu/en/README.md). For the diffusion term,
  [test/diffusion](../../../test/diffusion/en/README.md) compares with the analytical solution for the diffusion of a
  Gaussian jet (error below 0.14 %).

| Parameter | Default | Meaning |
|---|---|---|
| f_advection_scheme | 3 | scheme of the advection term. 3: momentum-conservative + MUSCL (default), 2: momentum-conservative, first-order upwind, 1: cell-centre gradient (non-conservative; bores lag; for reproducing earlier versions). → [advection §5](advection.md#5-properties-and-choice) |
| f_advection_donor | 4 | on flow-direction faces, apply the velocity of the upwind donor only to the share of the flow it represents. 4: default, 3 and 0: for reproducing earlier versions (1 and 2 were removed). → [advection §4.4.2](advection.md#442-flow-direction-face-weight-of-the-donor-f_advection_donor--4) |
| f_advection_bend | 2 | on flow-direction faces, build the share the donor does not represent from the water actually entering the face cell (schemes 2 and 3). 2: default, 1 and 0: for reproducing earlier versions. → [advection §4.4.3](advection.md#443-flow-direction-face-the-value-for-the-part-the-donor-does-not-represent-f_advection_bend--2) |
| f_advection_lateral | 2 | on lateral faces, apply the velocity of the parallel link only to the share representing the water entering from the side, and count the rest as the junction deficit (schemes 2 and 3). 2: default, 1 and 0: for reproducing earlier versions. → [advection §4.4.4](advection.md#444-lateral-face-water-entering-from-the-side-f_advection_lateral--2) |
| f_advection_diagonal | 0 | how the water passing the lateral faces of diagonal edges is counted (schemes 2 and 3). 0: by the mean of the diagonal links that cross the face (default), 1: split over the control volumes of the parallel edges (strong bores and hydraulic jumps oblique to the grid axes; changes the results of almost every computation and takes more computing time). → [advection §8.1](advection.md#81-values-chosen-for-a-purpose) |
| f_scalar_scheme | 3 | advection scheme of the scalar transport (suspended sediment, water quality, salt layer, driftwood, debris). 3: link-wise MUSCL (default), 1: first-order upwind (for comparison; large numerical diffusion). → [advection §7](advection.md#7-advection-scheme-of-the-scalar-transport-f_scalar_scheme) |
| f_scalar_flux | -1 | how the discharge that carries the scalars is shared among the links. 1: rearranged into the links along the flow, which suppresses the artificial mixing with the neighbouring rows, 0: the water discharge as it is, -1: automatic (default; 1 on grids with diagonal links, 0 on grids with `p_diagratio = 0`). → [numerical diffusion §3.5](diagonal_diffusion.md#scalar-flux) |
| f_dry_head_cap | 4 | cap the edge depth toward higher ground by the energy head (water surface + velocity head). 4: default (used together with the three values of the advection term), 5: as 4, with the floor on submerged slopes raised to the mean of the two sides (use together with f_hcap_upwind = 3), 0 to 3: for reproducing earlier versions. → [edge-depth cap §2](dry_head_cap.md#2-options) |
| f_opening_dynamic | 3 | reassign the passage width of blocked diagonal openings to the open directions. 3: all edges, with the blockage measured as the rise above the local plane (default). 4: 3 plus a rule that closes the diagonal edges cutting the corner of a wall (narrow openings in a wall; [§5.4](passage_width.md#corner-rule)). Where 0 to 2 and 4 are used → [passage-width adjustment §8.1](passage_width.md#81-choosing-the-settings) |
| f_inflow_edge | 0 | advection term of the edges touching the outer cells of a segment inflow. 0: zero on all of them (default), 1: zero only on the edges into the section, 2: as 1, and the velocity is capped by the energy head (moving beds, narrow inflows). → [advection §8.1](advection.md#81-values-chosen-for-a-purpose) |
| p_adv_upwind_index | 0.5 | upwinding index of scheme 1 only (0: central difference, 1: first-order upwind). → [advection §3](advection.md#3-scheme-1-cell-centre-gradient-non-conservative-legacy) |
| p_adv_donor_eps | 0.1 | the ratio ε below which the rules of f_advection_donor, f_advection_bend and f_advection_lateral treat a quantity as negligible (0 < ε ≤ 1; empirical). → [advection §5](advection.md#parameters-and-the-basis-of-their-defaults) |
| f_diffusion_term | 0 | diffusion term. 0: none (default), 2: zero-equation model ν = ν0 + α·u*·h (recommended), 1: constant viscosity. → [diffusion term §2](diffusion.md#2-eddy-viscosity-models-f_diffusion_term) |
| p_diffusion_nu | -- | ν0 (m²/s). For model 1 a positive value must be given explicitly (unset stops the run); for model 2 an optional background viscosity. → [diffusion term §2](diffusion.md#2-eddy-viscosity-models-f_diffusion_term) |
| p_diffusion_alpha | 0.41/6 | coefficient α of the zero-equation model (default is the Elder type; calibrate within 0.15–0.6 for stronger transverse mixing). → [diffusion term §2](diffusion.md#2-eddy-viscosity-models-f_diffusion_term) |
| wf_break_visc | 0 | coefficient M of the horizontal mixing by wave breaking (0: none; the default of nuhfac of XBeach is 1). Adds ν_w = M h (D/ρ)^(1/3)[^battjes75] to ν. Requires [fn_wavefield](wavefield.md). → [diffusion term §5](diffusion.md#5-shared-use-with-the-breaking-eddy-viscosity) |

**Others**

| Parameter | Default | Meaning |
|---|---|---|
| f_rivermouth_drop | 0 | legacy scheme that forces, on the edges between channel cells (fn_rw) and sea cells (fn_sw), the same critical-flow drop as free outflow. Cannot be combined with the tide fn_tide (the run stops at start-up). Representing river mouths with [tide](tide.md) and [boundary conditions](boundary.md) is recommended |

**Non-hydrostatic correction (research option)**

- The one-layer non-hydrostatic correction is a research option for phenomena in which frequency dispersion (shorter
  waves travel more slowly) is essential: soliton fission and undular bores of tsunamis running up rivers, near-field
  generation of landslide tsunamis, solitary waves in reservoirs.
- Rainfall runoff, flood inundation, storm surges and ordinary long-wave tsunamis do not need it. The default is
  hydrostatic, and when it is off there is no extra computation, memory or communication.
- The equations, the projection algorithm, the active set, breaking, the bottom terms, and the models and literature
  the implementation drew on are in [Non-hydrostatic correction](nonhydrostatic.md).

To just try it, one line is enough (the flat-bed one-layer model, solved on the whole domain).

```
&list_enc
  f_nonhydrostatic = 1    ! one-layer non-hydrostatic correction (everything else at the defaults)
/
```

**Practical points** (details in [§8 of the explanation](nonhydrostatic.md#8-range-of-validity-and-practical-points); what it cannot do and the limits of accuracy in [a subsection of §8](nonhydrostatic.md#what-the-correction-cannot-do-and-limits-of-accuracy))

- **Grid spacing at most half the depth** (Δx ≲ H/2; the verification used H/4–H/8). On a coarser grid the correction
  is buried in the numerical dispersion of the grid and meaningless. The cost is set by this resolution requirement
  rather than by the solver.
- **Make the water body large enough.** The strip within about twice the largest depth of an open edge or of a boundary
  with a prescribed level or discharge stays hydrostatic (the margin). Choose the size so that the wave source and the
  places where you read the waveform lie clear of it. The share of the cells solved non-hydrostatically is printed at the
  start of the run ([Choosing the size of the water body](nonhydrostatic.md#choosing-the-size-of-the-water-body)).
- **Add options step by step as needed.**
  - To limit the cost: `f_nh_adaptive = 1` (solve only where dispersion matters).
  - Breaking waves (run-up on slopes and the like): `f_nh_breaking = 1` and the `f_hcap_upwind = 2` it requires. For
    quantitative run-up add
    `nh_break_visc = 1.44` and friction n ≈ 0.01, and check convergence at Courant ≲ 0.1 and Δx ≲ H/8.
  - Abrupt bathymetry (shelves, submarine landslides): `f_nh_slope = 1`. Near field of landslide tsunamis:
    `f_nh_bottom = 1`.
  - Speed of short waves travelling against a current and of large-amplitude waves (solitary waves, the lead wave of
    undular bores): `f_nh_advection = 1`.
- **Where it degrades to hydrostatic automatically**: depth below nh_hmin, the sea mask, the walls of channel levees
  and seawalls, sub-grid channel width and cross-section, building-occupied cells, breaking cells and their margin,
  the neighbourhood of forced boundaries (nh_bc_margin).
- **Restrictions**: cannot be combined with debris flow (f_debris), or with the two-way exchange
  (f_pd_exchange = 1) or the plot-resolving model (fn_pd_plot) of paddy storage (the run stops at start-up). A nested
  child receives the parent's φ in the band ([Nesting](nest.md), nest_nh; the default).
- **Cost**: solved on the whole domain, 1.1 to 2.5 times the hydrostatic run ([details](nonhydrostatic.md#cost)). With
  the active set the regions of long waves, steady flow and inundation carry no cost.
- **Verification cases**: dispersion relation of standing waves
  [test/nhwave_nh](../../../test/nhwave_nh/en/README.md), solitary wave
  [test/nhsolitary](../../../test/nhsolitary/en/README.md), undular bore
  [test/nhbore](../../../test/nhbore/en/README.md), soliton fission on a shelf
  [test/nhshelf](../../../test/nhshelf/en/README.md), breaking run-up
  [test/nhbreak](../../../test/nhbreak/en/README.md), moving bottom
  [test/nhbottom](../../../test/nhbottom/en/README.md) (the results are summarised in §8 of the explanation).

| Parameter | Default | Meaning (→ points to sections of [Non-hydrostatic correction](nonhydrostatic.md)) |
|---|---|---|
| f_nonhydrostatic | 0 | 0: hydrostatic (default), 1: one-layer non-hydrostatic correction (β = h²/4, projection at the end of the step). → [§2](nonhydrostatic.md#2-equations-of-the-one-layer-non-hydrostatic-model), [§3](nonhydrostatic.md#3-algorithm-projection-at-the-end-of-the-step-fractional-step) |
| nh_hmin | 0.1 | cells shallower than this depth (m) stay hydrostatic; must exceed dd. → [§4](nonhydrostatic.md#4-where-the-correction-degrades-to-hydrostatic-mask) |
| nh_solver | 3 | iterative method. 3: the conjugate gradient method with diagonal preconditioning (default; the BiCGStab method with the bottom-slope terms), 2: the conjugate gradient method without preconditioning (reproduces the results of earlier versions), 1: the Jacobi method (for comparison; slow for Δx ≪ H). → [Solver and iteration counts](nonhydrostatic.md#solver-and-iteration-counts) |
| nh_itmax | 500 | maximum number of iterations (a warning is printed and the run continues when exceeded). The default can be too small for nh_solver = 2 when the shallow water at a shoreline is solved together with deep water. → [Solver and iteration counts](nonhydrostatic.md#solver-and-iteration-counts) |
| nh_tol | 1e-6 | relative convergence criterion |
| nh_bc_margin | 0 | margin kept hydrostatic next to forced boundaries (prescribed stage, reach inflow, free outflow, radiation, lateral Neumann faces) (cells; 0: max(2, ⌈2H/min(Δx,Δy)⌉) from the maximum initial depth H; a restart keeps the width of the first run). → [Choosing the size of the water body](nonhydrostatic.md#choosing-the-size-of-the-water-body) |
| f_nh_adaptive | 0 | active set. 1: solve only on the detected cells plus a margin. → [§5](nonhydrostatic.md#5-active-set-solving-only-where-needed-f_nh_adaptive--1) |
| nh_detector | 1 | detector. 1: dispersion ratio χ (default), 2: absolute form (for comparison). → [§5](nonhydrostatic.md#5-active-set-solving-only-where-needed-f_nh_adaptive--1) |
| nh_chi_on | 0.06 | detection threshold (the level of a 3 % phase-speed difference). → [§5](nonhydrostatic.md#5-active-set-solving-only-where-needed-f_nh_adaptive--1) |
| nh_margin | 0 | width of the margin (cells; 0: max(2, ⌈2H/min(Δx,Δy)⌉) from the maximum depth H of the candidate cells, every step). → [§5](nonhydrostatic.md#5-active-set-solving-only-where-needed-f_nh_adaptive--1) |
| nh_amin | 1e-5 | absolute floor of the detector (m/s²). → [§5](nonhydrostatic.md#5-active-set-solving-only-where-needed-f_nh_adaptive--1) |
| nh_arel | 1e-3 | relative floor of the detector (fraction of the domain maximum). → [§5](nonhydrostatic.md#5-active-set-solving-only-where-needed-f_nh_adaptive--1) |
| f_nh_breaking | 0 | breaking switch. 1: breaking cells and their margin become hydrostatic and dissipate as a bore. Required for breaking waves running up a slope; use with f_hcap_upwind = 2. → [§6](nonhydrostatic.md#6-wave-breaking-f_nh_breaking-nh_break_visc) |
| nh_break_type | 3 | breaking detector. 1: surface rise rate (SWASH type), 2: Froude number, 3: surface slope (default). → [§6](nonhydrostatic.md#6-wave-breaking-f_nh_breaking-nh_break_visc) |
| nh_break_alpha | 0.6 | onset threshold α of detector 1 |
| nh_break_beta | 0.3 | threshold β of detector 1 for cells adjacent to breaking cells |
| nh_break_fr | 0.6 | Froude threshold of detector 2 |
| nh_break_slope | 0.3 | surface-slope threshold of detector 3 |
| nh_break_margin | 0 | hydrostatic margin around breaking cells (cells; 0: max(2, ⌈2H/min(Δx,Δy)⌉) from the maximum depth H of the candidate cells, every step). → [§6](nonhydrostatic.md#6-wave-breaking-f_nh_breaking-nh_break_visc) |
| nh_break_visc | 0 | breaking eddy-viscosity coefficient δ_b² (0: off; 1.44 corresponds to the literature value). Requires f_nh_breaking = 1. Dissipates through the [diffusion term](diffusion.md). → [§6](nonhydrostatic.md#6-wave-breaking-f_nh_breaking-nh_break_visc) |
| f_nh_slope | 0 | bottom-slope terms (Version 2). 1: for waves over slopes, shelves and abrupt bathymetry. → [§7](nonhydrostatic.md#7-bottom-slope-terms-f_nh_slope-moving-bottom-f_nh_bottom-and-advective-terms-of-the-vertical-acceleration-f_nh_advection) |
| f_nh_bottom | 0 | moving-bottom acceleration term. 1: for the near field of landslide tsunamis (one-layer approximation of the Kajiura filter); acts on f_bedslide, fn_bedmotion, morphological change and API updates of z. → [§7](nonhydrostatic.md#7-bottom-slope-terms-f_nh_slope-moving-bottom-f_nh_bottom-and-advective-terms-of-the-vertical-acceleration-f_nh_advection) |
| f_nh_advection | 0 | advective terms of the vertical acceleration. 1: includes the part of the vertical acceleration carried by the flow (flat-bed form); changes the speed of short waves on a current and of large-amplitude waves. → [§7](nonhydrostatic.md#7-bottom-slope-terms-f_nh_slope-moving-bottom-f_nh_bottom-and-advective-terms-of-the-vertical-acceleration-f_nh_advection) |
| nh_adv_gmax | 0.5 | cap on the vertical acceleration made by the advective terms of f_nh_advection = 1 (in multiples of the gravitational acceleration; 0: no cap). → [§7](nonhydrostatic.md#7-bottom-slope-terms-f_nh_slope-moving-bottom-f_nh_bottom-and-advective-terms-of-the-vertical-acceleration-f_nh_advection) |

## Recommended values by pattern

| Type | Recommended settings | Why |
|---|---|---|
| Tsunami / storm-surge run-up | Defaults; f_check_cfl=1 to watch Cn. The sea: for a tsunami, solve it as ordinary cells (sw=0) with a long-wave radiation boundary on the seaward edge ([boundary conditions](boundary.md)); for a storm surge, force the sea level with a sea mask + tide ([tide](tide.md), [geographic information](geoinfo.md)) | The default stabilization handles both the front over dry ground and the reflected waves |
| Steep mountain floods, debris flows | f_gravity_correction=2 (default); dt such that Cn_max stays below about 0.5 | Corrects the slope-direction gravity term and evaluates friction and sediment shear along the slope. Use 1 with a Manning's n calibrated in a horizontally projected model. Sediment is in [landform change](geomorph.md) |
| River low flow, velocity distribution of gentle flow | f_diffusion_term=2 (no coefficient needed) | Flow-scaled eddy viscosity smooths the transverse velocity distribution |
| Urban inundation (building clusters) | Defaults + fn_gv/fn_bb ([geographic information](geoinfo.md)); cm/cd/kk at the defaults | Storage loss and drag are expressed on the geographic side |
| Wide-area / long runs (cost first) | f_friction_fastmath 3-5, f_govequation=1 (local inertia) if needed | Cuts the friction cost. f_govequation=1 leaves the limit on the time step unchanged, so the saving is small (4 % in Step 1 of tutorials/wave). It cannot represent supercritical flow, hydraulic jumps and bores, so not for inundation fronts or tsunamis ([primer](shallow_water.md#encflow)) |
| Accuracy checks, numerical experiments | f_friction_fastmath 0 (default), dt such that Cn_max stays below about 0.5 | Reduce the error in time by reducing dt, and check it against a run with half the dt (how to read the effect of dt is in Steps 1 and 2 of tutorials/wave) |
| Reproducing flume experiments of flows spreading over a dry bed (dam breaks, levee-breach floods) | f_front_velocity=1 (&list_enc), a smaller dt | At laboratory scale the lag of a front advancing by inertia shows in the results. 1 reduces the lag and its dependence on the grid direction, and the remaining lag shrinks as dt is reduced (in a dam break over a dry bed, from −20 % to −3 % when dt is quartered). Floods and inundations at field scale can keep the default ([front lag §5](front_lag.md#5-using-encflow)) |
| Computations in which water crosses levees, weirs or cliffs made of terrain | f_overfall=1 if the crest is one cell long in the flow direction or the step is higher than the grid spacing | The discharge is too large over a one-cell crest and too small over a high step ([Overflow and free overfall §3.2](overflow.md#32-the-default-treatment-of-terrain-steps)) |
| Computations of the discharge over levees and embankments with side slopes, and the water level upstream of them, with the crest represented by three cells or more of terrain | f_gravity_correction=3 (experimental) | The default, 2, also corrects the water over the upstream slope, whose surface is almost level. The discharge of deep overflow comes out 2 to 4 % too small and the upstream level too high. With 3, the discharge of deep overflow, too, agrees with an experiment on a road embankment to about 1 % ([Overflow and free overfall §5.4](overflow.md#54-comparison-with-an-experiment-a-road-embankment)) |
| Bores, hydraulic jumps, tsunami run-up (flows with discontinuities) | default (f_advection_scheme 3) | Momentum-conservative advection loses no momentum across a discontinuity ([advection §5](advection.md#5-properties-and-choice)). When the depth at the front of a bore or its arrival time matters, add the settings of the next row |
| Bores travelling over water (a tsunami running up a river, the reach just below a failed dam or levee), when the maximum depth or level or the arrival time matters | f_bore_visc 1 (&list_enc) | With the default, a numerical spike of about 40 % of the jump (60–80 % for a bore in the direction of the flow) stands in the first one to three cells. With this setting the spike is 4–14 % of the jump and the distance travelled differs by at most 0.3 % ([ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there), [test/borefront](../../../test/borefront/en/README.md)) |
| Strong bores and hydraulic jumps oblique to the grid axes (depth behind at least twice the depth ahead), when the arrival time or the flow direction matters | f_advection_diagonal 1 (&list_enc) | With the default, a bore lags by a few per cent depending on its direction, and a flow along the front that does not exist in reality appears behind it. 1 greatly reduces both. It makes the results worse in narrow openings of a wall computed with f_opening_dynamic 4, and slightly increases the backwater in one-cell-wide channels with corner cells ([advection §8.1](advection.md#81-values-chosen-for-a-purpose), [test/obliquebore](../../../test/obliquebore/en/README.md)) |
| Steep mountain streams and sheet flow on hillslopes (velocity and bed shear stress as in uniform flow) | the default (f_opening_dynamic 3) | The upslope ground of a uniform slope is not counted as a wall, so τ_b of steep, shallow flows agrees with uniform flow within 1 ± 0.5 % (T9 of test/rockinc). Nearly the same as 2 in channels with high banks ([passage-width adjustment §5.3](passage_width.md#53-comparison-of-2-and-3)) |
| Longshore currents along a beach of uniform slope (wave- or wind-driven) | f_opening_dynamic 2 | For a flow along a slope the open diagonal openings carry a friction bias of first order in Δz/h (the longshore current is 5 % weaker at slope 1/80 with Δx = 10 m; test/wfcurrent). The blocking of the upslope openings by 2 cancels it |
| An opening a few cells wide in a wall (a gate, a breach, a gap between buildings) computed from the terrain, without the formula of a structure, when its discharge matters | f_opening_dynamic 4 | A diagonal edge takes a short cut across the corner of the wall, so with the default the discharge through the opening is 1.1 to 1.8 times that of a fine-grid solution. 4 closes this edge and gives 0.96 to 1.06 times for openings of 1 to 8 cells ([passage-width adjustment §5.4](passage_width.md#corner-rule), [test/gateflow](../../../test/gateflow/en/README.md)). Represent the wall by the elevation of cells or by cells outside the domain |
| Reassignment restricted to the channel mask | f_opening_dynamic 1 | Reassigns only on the edges of the channel mask (fn_rw). 2 and 3 work on every edge and also correct the conveyance along walls and in incised channels |
| In a one-cell-wide channel oblique to the grid, the cells beside it (a shelf onto which water has spilled, a pool at the corner of a bend) are deeply wet | the defaults (f_advection_donor 4, f_advection_bend 2, f_advection_lateral 2, f_dry_head_cap 4, used together) | The slow velocity of a neighbour cell that is deep but hardly flowing is not applied to the whole discharge of the face. This prevents two depths at the same discharge and ups and downs of the discharge. The backwater caused by corner cells is less than half as large but remains ([advection §4.4](advection.md#44-when-the-upwind-value-does-not-represent-the-entering-water-walls-dry-cells-boundaries), [test/stairbank](../../../test/stairbank/en/README.md)) |
| A river or canal with sloping banks represented by a few cells across (when the stage matters) | f_hcap_upwind=3, f_dry_head_cap=5 (&list_enc; set both) | With the default, even a straight river gets extra resistance and the stage comes out somewhat high. This setting roughly halves the error (10 to 30 % of the discharge is still missing in a river oblique to the grid). Calibrate the roughness after choosing the setting ([edge-depth cap §4.2](dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope), [test/rivsect](../../../test/rivsect/en/README.md)) |
| Reproducing results of earlier versions | Give every default changed after that version explicitly with the value of that version (restore the three switches of the advection term and f_dry_head_cap together) | The settings for each date are in the tables of [advection §9](advection.md#9-changes-that-altered-results-for-comparing-with-earlier-versions), [edge-depth cap §7](dry_head_cap.md#7-changes-that-altered-results-for-comparing-with-earlier-versions), [passage-width adjustment §11](passage_width.md#11-changes-that-altered-results-for-comparing-with-earlier-versions), [ENC grid §12](encgrid.md#12-changes-that-altered-results-for-comparing-with-earlier-versions) and [channels explained §7](channel_models.md#7-changes-that-altered-results-for-comparing-with-earlier-versions). A roughness calibrated with scheme 1 must be recalibrated for scheme 3 |

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| H / E | f_out_h (default on) / f_out_e | depth (m, pore-area basis) / water level (m) |
| u / v / V | f_out_u / v / vv | components and magnitude of the cell velocity (m/s) |
| m / n / Q / Qd | f_out_m / n / qq / qd | components and magnitude of the unit-width discharge (m²/s) and direction (rad) |
| Fr / Cn | f_out_fr / f_out_cn | Froude / Courant number fields |
| H9999 / Ht9999 / V9999 / Q9999 / Qt9999 / Qd9999 | f_out_hmax (default on) and others | run maxima of depth, speed and discharge, their times (min) and direction |

**Ledgers and log** (budget and numerical health)

- The columns of Log.txt are `time, progress, S(m), Runge, ex_flux, Cn_max, h_max, V_max` (`f_disp_*` selects the
  displayed columns).
  - `S` is the domain-mean storage depth (m). With the gv conversion, it includes pond/dam storage and the tanks of
    [paddy-field storage](paddy.md), and excludes sea cells (`h_max` likewise). With groundwater, snow or glaciers it
    splits into the three columns S_surf / S_grnd / S_total.
  - `Runge` is the fraction of edges recomputed by the adaptive Runge-Kutta (`f_adaptive_runge = 1`; always 0 with the
    default 0), `ex_flux` the count of suppressed excessive outflow fluxes, and `Cn_max` the domain maximum Courant number (`f_disp_qq = 1` adds the largest unit
    discharge `Q_max`).
  - S is the value at the time of the row. The columns from `Runge` on are the largest of the values at each step
    since the previous row (not the value at the time of the row; the maxima go back to 0 each time a row is written).

**Measurements** (probe and transect columns)

- Probes: `z, h, u, v, |V|, q` (+ hg, hs, sd and the water-quality C, cq).
  Transects: `Q, Hmax, Vmax, B` (+ the water-quality L, Lcum). At the end
  `summary.csv` collects Qmax and Hmax of all points and transects
  ([the measurement chapter](record.md)).

**Restart**

- Depth and discharge are in the core state save; the ENC edge quantities
  (velocities, fluxes, dynamic re-assignment of openings) and the values that
  the non-hydrostatic correction carries to the next step are handled
  automatically by the private file `swflow_enc.dat`
  ([Restart](restart.md#agreement-with-an-uninterrupted-run)).

**How to read and check**

- **Time-step health**: reduce dt if any of the following applies ([Courant number and time step](courant.md)).
  - `Cn_max` exceeds 1 (the run stops by default).
  - `Runge` stays above some tens of percent (with `f_adaptive_runge = 1`).
  - `ex_flux` keeps appearing (it is normally 0). When it does, also suspect an oscillating flux at a boundary or a
    structure ([ENC grid §5](encgrid.md#5-terms-of-the-momentum-equation)).
- **Water budget**: in a closed domain without boundary conditions S is
  constant (all significant digits with `f_disp_debug = 1`). If it
  changes, look at boundaries, sea cells, structures and evapotranspiration.
- **Maxima**: the maximum statistics are updated every step, so they differ from
  maxima picked from the `dt_file` frames. Use H9999 for inundation hazard
  maps.

## Format examples

Annotated list of all parameters (with the defaults spelled out):
[examples/List_samples/list_enc.txt](../../../examples/List_samples/en/list_enc.txt).

## Relation to verification

Many of these switches change the computed results. The regression
tests (reference in [test/](../../../test/README.en.md)) were created with the defaults, so compare
results obtained with modified settings against your own baseline.

## What it cannot do, and the limits of accuracy

The assumptions of the equations and the limits of each term are in the explanation pages (in the shallow-water primer,
[the limits of the hydrostatic approximation](shallow_water.md#hydrostatic);
[the limits of the 8-neighbourhood](connectivity.md#5-the-flip-side-of-the-8-neighbourhood-and-its-limits);
[the limits of the rules for one-cell-wide channels](advection_donor.md#7-usage-and-limits);
[the limits of the passage-width adjustment](passage_width.md#7-limits-and-known-biases-of-the-adjustment)). Those that
concern the whole chapter are the following.

- **Nothing outside the hydrostatic and depth-averaged assumptions is represented**: the dispersion of waves shorter than
  20 times the depth, the inside of hydraulic jumps and breaking waves, the vertical profile of the velocity and the
  secondary flow in bends do not appear in the equations ([primer §10](shallow_water.md#hydrostatic)). For waves whose
  essence is dispersion there is the research-grade [non-hydrostatic correction](nonhydrostatic.md).
- **Friction is the Manning law only**: bed friction applies the Manning law of uniform flow also to unsteady flow and to
  sheet flow a few mm deep ([ENC grid §5](encgrid.md#5-terms-of-the-momentum-equation)). The laminar resistance of sheet
  flow is not represented, and the roughness coefficient is a value set by matching observations or experiments.
  The friction of side walls (faces against cells outside the domain or the holes of buildings) is not counted, so the
  flow comes out faster in channels only a few times wider than the depth (the example
  [dambreak_bend](../../../examples/dambreak_bend/en/README.md) compares this with a computation that represents the
  side-wall friction by the roughness of the cells).
- **Thin water does not flow**: edges where the depth on both sides is below the threshold depth `dd`
  (1 mm by default) carry no discharge, so water thinner than that stays where it is until infiltration or
  evapotranspiration reduces it ([ENC grid §8](encgrid.md#8-parameters-and-the-basis-of-their-defaults)).
- **The time step stays as specified, and the accuracy in time is first order**: `dt` does not change during the run, and
  the run stops when the Courant number exceeds 1 ([Courant number and time step §7](courant.md#7-the-base-time-step-of-encflow-is-fixed)).
  The combination of the advection term and the wave terms is first-order accurate in time, so the amplitude of a wave
  travelling on a current grows or decays in proportion to `dt` (for the wave against the current in
  [test/nhcurrent](../../../test/nhcurrent/en/README.md), the part of the decay over 40 m that is due to `dt` is 21 %, and
  11 % with half the `dt`; [ENC grid §6.2](encgrid.md#62-first-order-accuracy-in-time-waves-on-a-current)). Check results
  against a run with half the `dt`.
- **Nothing finer than the grid is resolved**: a diagonal wall one cell thick lets water through, and a single row of cells
  along a diagonal carries only 0.71 cell widths at 45°. In channels about as wide as a cell, details of the advection term
  alone change the flood peak by 10 to 20 % in some cases. Check the grid dependence of results against a run on a finer
  grid.
- **The depth at the front of a bore is too high with the default settings**: a numerical spike, higher than the level
  behind by about 40 % of the jump (60–80 % for a bore in the direction of the flow), stands in the first one to three
  cells. It is also in the output of the maximum depth (`H9999`). A finer grid does not reduce this. With
  `f_bore_visc = 1`, the spike is 4–14 % of the jump ([ENC grid §6.5](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there)).
- **Strong bores oblique to the grid axes lag with the default settings**: when the depth behind the bore is 4 times the
  depth ahead, the bore lags by up to about 3 % depending on its direction (about 7 % when there is a flow along the
  front), and the direction of the flow behind it is off by up to 12°. A finer grid does not reduce this. With
  `f_advection_diagonal = 1` the speeds differ by at most 1.4 %
  ([advection §4.4.5](advection.md#445-limits-of-the-default-rules) and [§8.1](advection.md#81-values-chosen-for-a-purpose)).
- **What has been verified**: the tests against analytic and theoretical solutions cover the dam-break bore
  ([test/dambreak](../../../test/dambreak/en/README.md), [test/obliquebore](../../../test/obliquebore/en/README.md)), kinematic waves on hillslopes and V-shaped catchments
  (hillslope, vshaped), the cross-section of flow in a V-shaped channel (vchannel), the numerical dispersion of standing
  waves in a closed tank (nhwave), waves on a current (nhcurrent) and uniform flow in a channel with buildings (bldgdrag)
  (the tests of each term of the ENC grid are in [ENC grid §11](encgrid.md#11-verification-cases), and all cases in
  [test/README.en.md](../../../test/README.en.md)). Comparisons with measurements of laboratory
  experiments are in the examples [toce_urban](../../../examples/toce_urban/en/README.md) (a flood through a group of
  buildings; the RMSE of the depth in the urban area is about 20 % of the depth),
  [dambreak_bend](../../../examples/dambreak_bend/en/README.md) (a dam-break flow in a channel with a right-angle bend; the
  arrival of the front agrees within 0.11 s, and the bore receding from the bend lags by 0.2 to 0.3 m),
  [tsunami_meander](../../../examples/tsunami_meander/en/README.md) (bores in meandering channels; for the breaking bore
  the cross-section mean wave height is within 4 %, while the undular bore is not matched quantitatively by either the
  hydrostatic or the non-hydrostatic computation) and [monai_valley](../../../examples/monai_valley/en/README.md) (a scale
  model of a tsunami running up a narrow valley; the highest levels are 0.95 to 1.03 times the measured ones, and the run-up at
  the end of the valley depends on the grid: 9 % below the measured mean with a 1.4 cm grid and 4 % above it with 0.35 cm).
  A comparison with the range of the results of other models that solve the
  shallow-water equations (up to 13) is in the example [ea_2d_benchmark](../../../examples/ea_2d_benchmark/en/README.md) (the
  benchmark of two-dimensional models of the UK Environment Agency; the water levels on a flat floodplain and in a valley are
  within the range, and the discharge through a gate 1 m wide is 1.15 times the measured one). Field measurements and records are used
  in the examples [teton_dam](../../../examples/teton_dam/en/README.md) (the flood from a dam failure in the US in 1976; the leading
  edge arrives within 46 minutes of the record at 4 of the 5 places 36 to 115 km downstream, and the peak discharge 115 km downstream
  is 2.0 times the record), [breach_mississippi](../../../examples/breach_mississippi/en/README.md) (discharge through a levee breach
  of a large river, 0.48 times the measured one) and [okushiri_tsunami](../../../examples/okushiri_tsunami/en/README.md) (run-up of
  the 1993 tsunami at 120 points on Okushiri Island; the ratio of measured to computed values has a geometric mean of 1.02 and a
  geometric standard deviation of 1.48). No test or example compares the runoff of a catchment from rain or snowmelt, or a river flood
  without a levee breach or a dam failure, with observations.

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
[^ni19]: Ni, Y., Cao, Z. and Liu, Q. (2019): Mathematical modeling of shallow-water flows on steep slopes. *J. Hydrol. Hydromech.*, 67(3), 252–259. doi:10.2478/johh-2019-0012. (effective gravity $`g\cos^2\theta`$ on steep slopes)
[^battjes75]: Battjes, J. A. (1975) Modeling of turbulence in the surf zone. Proc. Symposium on Modeling Techniques, ASCE, San Francisco, 1050–1061. (Eddy viscosity of wave breaking ν = M h (D/ρ)^{1/3}; the form of the formula follows the nuhfac implementation of XBeach; the original paper has not been checked)
