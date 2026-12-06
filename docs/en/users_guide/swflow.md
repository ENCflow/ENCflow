# Shallow water flow computation (&list_enc and numerical constants)

> English mirror of docs/users_guide/swflow.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Tuning parameters for the core surface water computation (the shallow
water equations on the ENC grid). **The defaults are set so that the
model runs reasonably as is** -- the settings in this chapter are for
accuracy/cost tuning and numerical experiments; in ordinary
computations the only one you may need to touch is the threshold of the
adaptive Runge-Kutta scheme. The equations and the basis of the defaults for
the grid geometry, the continuity equation, the cell-velocity reconstruction,
the terms of the momentum equation, the adaptive Runge-Kutta scheme, the
Courant number and the numerical constants are in
[ENC grid and time integration](encgrid.md); the advection term, the
diffusion term and the non-hydrostatic correction have their own pages.
The meaning of each term of the shallow water equations and the
differences between the dynamic wave, local inertia, the diffusion wave
and the kinematic wave are summarized in the primer
[The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md).

![ENC grid and adaptive Runge-Kutta](../../figs/swflow_enc_en.png)

**(a) ENC grid.** Depth h and ground elevation z are at cell centres.
Edges to the eight surrounding cells (four axis and four diagonal directions)
carry the normal velocity uv and flux per unit width mn. Filled squares mark
axis-edge quantities; open squares mark diagonal-edge quantities. Cell-centre
velocities u, v are reconstructed by combining edge velocities with geometric
weights. p_diagratio controls the allocation of diagonal passage widths;
its default makes the eight passage widths equal ([explanation](encgrid.md) §2 and §4).
The formulation and verification of the grid are in the original paper[^tada26].
What it means to exchange water with the diagonal cells that touch at a corner
is explained in [Eight and four neighbours](connectivity.md).

**(b) STG grid.** This is a [four-neighbour](connectivity.md) staggered grid for legacy comparisons.
Depth and ground elevation are at cell centres (internal arrays D and H).
The x-direction flux per unit width M is on east/west faces (squares), and
the y-direction flux per unit width N is on north/south faces (diamonds).
Output cell velocities u, v are the mean flux on the two opposing faces divided
by cell depth (zero below the threshold depth). Restart, subgrid channels and
levees, and internal hydraulic structures are unsupported in STG.

Panels (a)/(b) are square-cell schematics highlighting the connections and
quantity locations associated with the central cell. **(c) Adaptive Runge-Kutta
decision band.** The explicit candidate flux per unit width is compared with
its previous-step value; edges outside the threshold band are recomputed with
four RK stages. The decision rule, the stages and the Runge statistic are
in [the explanation](encgrid.md) §6.

## Just try it (minimal input)

Everything in this chapter **runs with the defaults** - fn_enc need not be
written. The defaults enable the wet/dry front stabilization
(f_exflux_reduction), the steep-slope gravity correction
(f_gravity_correction) and the adaptive Runge-Kutta (threshold 1.5), a
safe combination for tsunamis, inundation and flood runoff alike.

## Choice of scheme (&list_sysparam)

| Parameter | Default | Meaning |
|---|---|---|
| f_gridsystem | 0 | 0: ENC grid (default), 1: STG (staggered grid; legacy-compatible, for comparison only. New features, restart, the domain mask and two or more MPI processes are not supported; a domain mask or two or more processes stop the run at initialization) |
| f_govequation | 0 | Governing equations. 0: dynamic wave (all terms; default), 1: local inertia (no advection term; formerly written "diffusive wave"), 2: kinematic wave (no advection term and no depth-gradient part of the pressure term). With 1 and 2 the local term (the time change of the velocity) remains ([primer](shallow_water.md#encflow)) |
| f_check_cfl | 1 | Courant number monitoring. 0: monitor only (no stop), 1: display the state and stop when Cn > 1 (default), 2: judge and stop on the advective Courant number ignoring the wave speed (the definition of the Cn column and Cn output also switches to the advective Cn) ([explanation](encgrid.md) §7) |

Local inertia (1) and the kinematic wave (2) are for sensitivity
experiments and comparison with other models. For inundation and runup
involving wetting and drying, keep the dynamic wave. Setting 1 was long
called the "diffusive wave", and that wording remains in the text and
figures of the examples. The meaning of the terms, the kinds of
approximation and the phenomena they are used for, and the reason the
dynamic wave is the default are in
[The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md).

## Numerical constants (&list_sysparam)

| Parameter | Default | Meaning (basis in [the explanation](encgrid.md) §8) |
|---|---|---|
| dd | 0.001 | threshold depth (m). An edge whose two cells are both below it carries no flux |
| dv | 0.001 | lower bound of the depth used in the friction term (m) |
| vv | 0.01 | lower bound of the velocity used in the friction term (m/s) |
| gg | 9.8 | gravitational acceleration (m/s^2) |
| cm / cd / kk | 2.0 / 1.0 / 1.0 | added-mass coefficient of building clusters (C_a = inertia coefficient C_M of the Morison equation − 1), drag coefficient of a single building and correction of the drag coefficient of the group (below 1 for sheltering, above 1 for blockage; 1 is no correction); used together with gv/bb of the geographic information ([geographic information chapter](geoinfo.md), [details](encgrid.md) §5) |

## Tuning the ENC computation (&list_enc)

Enabled via `fn_enc` (even without it, the core runs with the
defaults).

```
&list_enc
  p_adprunge_thresh = 1.1        ! threshold of the adaptive Runge-Kutta scheme (1.1 ~)
/
```

**Time integration (adaptive Runge-Kutta)** (details in [§6 of the explanation](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme))

Only the edges whose explicit flux per unit width leaves the band between
1/thr and thr times the previous-step value (reversals included) are
recomputed with four Runge-Kutta stages. The mechanism avoids shrinking dt
for the whole domain because of a few extreme cells; if the **Runge column**
on the screen (share of recomputed edges) reaches tens of percent, reducing
dt is the proper remedy. The effect of the threshold is demonstrated in
[tutorial Step 2](../../../tutorials/wave/en/README.md#step-2-setting-enc-parameters).

The default time integration takes the advective terms and the edge depths of the continuity equation at the head of
the step, so the height of a wave travelling on a current, or of a large-amplitude wave (a solitary wave, the leading
wave of an undular bore), changes in proportion to the time step. `f_time_center = 1` takes these two at the half step
and removes that error. Keep the Courant number at 0.5 or below (above it, a computation of supercritical flow with weak
friction can diverge and stop; aim at 0.4 or below in supercritical flow. If any step exceeds 0.5, a warning is written
to the standard error output). The position and height of a bore (hydraulic
jump) do not improve ([§6 of the explanation](encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme)).

| Parameter | Default | Meaning (details in the § of [the explanation](encgrid.md)) |
|---|---|---|
| f_adaptive_runge | 1 | adaptive Runge-Kutta: only edges whose flux leaves the band are recomputed with four RK stages (the advection term stays at time level n) (§6) |
| p_adprunge_thresh | 1.5 | threshold thr of the recomputation (1.1 or more; smaller values recompute more edges. Accuracy is better gained by reducing dt) (§6) |
| f_time_center | 0 | time centering. 1: take the advective terms and the edge depths of the continuity equation at the half step, by extrapolation from the values of the previous step (the height of waves on a current and of large-amplitude waves no longer changes in proportion to the time step). Needs f_advection_scheme = 2 or 3 and f_govequation = 0. Keep the Courant number at 0.5 or below (a warning is given above it; §6) |

**Flux and stabilization**

| Parameter | Default | Meaning (details in the § of [the explanation](encgrid.md)) |
|---|---|---|
| f_gravity_correction | 2 | steep-slope correction. 0: none, 1: effective gravity g cos²θ (Ni et al. 2019[^ni19]), 2: 1 plus friction and sediment shear from the slope-parallel speed and the bed-normal depth (uniform flow follows the along-slope equations; the default since 2026-11-05). No effect on gentle slopes (§5) |
| f_exflux_reduction | 1 | suppression of excessive outflow. Prevents negative depths at fronts advancing over dry ground (keep on in computations with dry beds) (§5) |
| f_hcap_upwind | 1 | edge depth. 0: mean of both cells (non-hydrostatic cases of dispersive waves without breaking or bores; [non-hydrostatic correction](nonhydrostatic.md) §8), 1: the mean capped by the upwind depth (default), 2: the upwind depth itself (removes the spike at a bore front; required in non-hydrostatic cases with breaking or bores. It increases the outflow onto dry ground, so check ex_flux in inundation runs) (§3, [advection](advection.md) §5) |
| f_friction_fastmath | 0 | table approximation of h^(-4/3) in the friction term. 0: exact (default), 1-5: coarser and faster (relative error 2e-4 to 6%) (§8) |
| p_diagratio | 2/(2+sqrt(2)) | share of the passage width given to the diagonal edges; the default makes the eight passage widths equal (normally no need to change) (§2) |

**Advection and diffusion terms**

The advection (inertia) term, with the default momentum-conservative
scheme plus MUSCL (scheme 3), handles bores, hydraulic jumps and flood
waves on real terrain correctly and normally needs no change. The
diffusion term (horizontal diffusion of momentum by an eddy viscosity) is
off by default and is not needed for numerical stability. The equations,
schemes and stencils are explained in [Advection schemes](advection.md),
the eddy-viscosity models, discretisation and stability condition in
[Diffusion term](diffusion.md).

To just try the diffusion term, one line is enough (zero-equation model;
the coefficient follows from the flow and the roughness).

```
&list_enc
  f_diffusion_term = 2    ! diffusion term (zero-equation model; advection stays at the default)
/
```

**Practical points** (details in [§5 of the advection page](advection.md#5-properties-and-choice) and [§6 of the diffusion page](diffusion.md#6-where-to-use-it-and-cautions))

- **Leave the advection term at the defaults** (scheme 3 +
  `f_opening_dynamic = 3` + `f_dry_head_cap = 4` + `f_advection_donor = 4` +
  `f_advection_bend = 2` + `f_advection_lateral = 2`).
  Only to reproduce cases
  calibrated with older versions use `f_advection_scheme = 1`,
  `f_opening_dynamic = 0`, `f_dry_head_cap = 0` (the defaults before
  2026-10-03; moving to scheme 3 needs a roughness recalibration). The
  default until 2026-10-18, `f_opening_dynamic = 1` (edges of the channel
  mask only), was inactive in incised channels and along walls without a
  mask, so 2 (all edges) became the default (a one-cell channel then
  matches Manning; test/uniflow); on 2026-10-31 the default became 3, which
  does not count the upslope ground of a uniform slope as a wall (the
  velocity and bed shear stress of steep, shallow flows then match uniform
  flow; in channels with high banks it is the same as 2. Cases calibrated
  with the default 2 of 2026-10-18 to 31 are reproduced by setting 2
  explicitly). The idea of the reassignment, how the default came to be 3,
  and its limits are summarized in [Passage-width adjustment](passage_width.md).
  The rule of the cap on the edge depth (`f_dry_head_cap`), the differences
  between its options and its limits are summarized in
  [The cap on the edge depth toward higher ground](dry_head_cap.md).
- **The upwind momentum donors of the advection term default to
  `f_advection_donor = 4`** (changed from 3 on 2026-11-21; 3 was changed from
  0 on 2026-11-09). In raster
  channels about one cell wide that run diagonally or in steps relative to
  the grid, it removes the artificial brake caused by a thin film on a bank
  acting as the momentum donor of the main channel, and the jump of the
  recession limb of the hydrograph when its wet/dry test flips. Physical
  braking by confluences, lateral inflow and the like remains the same as
  with 0. It differs from 0 where the banks of such channels are wetted by
  rain. The mechanism, the difference from 0 in the Chichibu catchment, the
  verification and the limits are summarized in
  [One-cell-wide channels and the upwind donors of the advection term](advection_donor.md).
  The default 4 adds to 3 that the slow velocity of a neighbour cell that is
  deep but hardly flowing (a shelf onto which channel water has spilled, a
  pool at the corner of a bend) is not applied to the whole flux of the face
  (used together with `f_advection_bend = 2`, `f_advection_lateral = 2` and
  `f_dry_head_cap = 4`; [Advection schemes](advection.md) §4.4).
  Note the following:
  - Flood waves become faster and larger than with 0 (in Chichibu the peak
    at transect 4 rises by 21% on the 200 m grid and 18% on the 100 m grid),
    and the Courant number rises. A time step dt that ran through with 0 may
    need to be reduced. Check Cn_max on the screen.
  - To reproduce results computed with the default before 2026-11-09
    (including cases whose roughness was calibrated with 0), add `fn_enc` to
    `&list_sysparam` and set `f_advection_donor = 0` explicitly in
    `&list_enc` (and also restore the defaults of the other switches changed
    since then; "Recommended values by pattern" below).
- **The diffusion term is for** the transverse velocity distribution of
  channels and circulation in bays. With `f_diffusion_term = 2` no
  coefficient is needed; the roughness n sets the size of ν (typically
  0.01–0.1 m²/s). The constant viscosity (model 1) requires an explicit
  `p_diffusion_nu`, kept below the explicit bound Δx²/(2.83 dt) (a warning
  is printed above it).
- **Mass** is conserved exactly whatever the advection and diffusion
  settings. Schemes 2 and 3 cost +12–27% over scheme 1; the diffusion term
  costs nothing when off.
- **Verification cases**: bores [test/dambreak](../../../test/dambreak/en/README.md),
  bends, steps and lateral inflow [test/bendloss](../../../test/bendloss/en/README.md),
  hillslope flow [test/hillslope](../../../test/hillslope/en/README.md), real
  terrain [test/chichibu](../../../test/chichibu/en/README.md); analytical benchmark of the diffusion term
  [test/diffusion](../../../test/diffusion/en/README.md) (diffusion of a Gaussian
  jet, error below 0.14%).

| Parameter | Default | Meaning (details in the § of the explanation pages) |
|---|---|---|
| f_advection_scheme | 3 | scheme of the advection term. 3: momentum-conservative + MUSCL (default), 2: momentum-conservative, first-order upwind, 1: cell-centre gradient (former default; non-conservative, bores lag, no grid convergence on real terrain) ([advection](advection.md) §3–5) |
| f_advection_donor | 4 | 4 (default; changed from 3 on 2026-11-21): as 3, and the face flux is split into the streams of the links entering the face cell, and the velocity of the donor on line k is applied only to the streams that link represents (when the donor is a bank or pool cell that is deep but carries hardly any water, its slow velocity is not applied to the whole face flux; use it together with f_advection_bend = 2, f_advection_lateral = 2 and f_dry_head_cap = 4; ENCflow's own; [test/stairbank](../../../test/stairbank/en/README.md), [Advection schemes](advection.md) §4.4). 3 (changed from 0 on 2026-11-09; the default until 2026-11-21; for reproducing earlier results): only on faces where the real flux of the line-k donor is below p_adv_donor_eps times the largest inflow link of the face cell and the donor is thin (its depth below p_adv_donor_eps times the face cell's depth), pull the upwind value toward the control volume's velocity, and make the wet/dry tests of the lateral faces a continuous weight below dd (removes the artificial brake of a thin bank film acting as donor and the jump of the recession limb when its wet/dry test flips; the dependence on dd almost disappears; the peak becomes faster and larger than with 0; the lateral-inflow, vortex and wall tests stay the same as 0; no channel mask needed). 0: wet cells on line k are used as donors (the default until 2026-11-09; reproduces earlier results; with raster channels oblique to the grid and wet banks it causes an artificial brake; [test/wetbank](../../../test/wetbank/en/README.md)). 1 (donors limited to channel cells on edges between channel cells) and 2 (weighted by the fluxes of all inflow links) were removed (setting them stops the run) ([explanation](advection_donor.md)) |
| f_advection_bend | 2 | upwind value of the momentum-conservative advection (schemes 2 and 3) on a flow-direction face whose upwind donor is a wall or dry (with f_advection_donor = 3 or 4 also a thin film). 2 (default; changed from 1 on 2026-11-21): as 1, and on the same faces the acceleration by which the edge runs faster than the "arrival speed of the water entering the face cell" is counted by an advection term in energy-head form (a cell where inflows merge, or an edge that takes only part of the outflow, does not accelerate beyond the energy of the water that entered; ENCflow's own; [test/stairbank](../../../test/stairbank/en/README.md)). 1 (changed from 0 on 2026-11-15; the default until 2026-11-21; for reproducing earlier results): the velocity the water that actually enters the face cell would have at the width of this edge and at the depth it arrived with (the edge just after a bend receives the acceleration or deceleration for the change of depth along the path; when the line of an inflow continues into the same water body beyond the face cell, the depth of that inflow is counted with a lower bound at the depth of this edge; creates no loss at a bend in uniform flow; no coefficient for tuning the bend loss; the lateral faces are unchanged; ENCflow's own treatment; [test/brink](../../../test/brink/en/README.md)). 0: the velocity u_e of the control volume itself (the default until 2026-11-15; where a bend coincides with a sharp acceleration = the outlet of a pond or just before a drop, the flow accelerates beyond the energy head of the upstream pond, and at the foot of a drop the momentum of the flow that has dropped is lost) ([Advection schemes](advection.md) §4.4) |
| f_advection_lateral | 2 | treatment of water entering through the lateral faces of the momentum-conservative advection (schemes 2 and 3). 2 (default; changed from 1 on 2026-11-21): as 1, and when the unit-width discharge of the parallel link exceeds twice the unit-width discharge, in the direction of the edge, of the cell the entering water comes from, the use of the velocity of the parallel link is reduced by that ratio (the momentum of a fast parallel link is not carried into an edge that slow water enters; takes effect only with f_advection_donor = 3 or 4; ENCflow's own; [test/stairbank](../../../test/stairbank/en/README.md)). 1 (changed from 0 on 2026-11-16; the default until 2026-11-21; for reproducing earlier results): a parallel link that is a film thinner than p_adv_donor_eps times the water entering across the face is not used, and the deficit (1 − cos θ) u_e of momentum in the direction of the edge of water joining the flow along the line of the edge from another direction is counted (the opening fraction of the lateral faces of diagonal edges uses the same test of thinness; the junction loss is counted regardless of the wetness of the banks, and the film on a bank wetted by rain does not brake the channel; the backwater of a right-angle junction is 60–80 % of that of the momentum theory and changes with the grid orientation; takes effect only with f_advection_donor = 3 or 4 (otherwise the same as 0); ENCflow's own treatment; [test/tjunction](../../../test/tjunction/en/README.md), [test/wetbank](../../../test/wetbank/en/README.md)). 0: the velocity of the parallel link (neutral when it is dry; its velocity when it holds a film of at least dd; the default until 2026-11-16; for reproducing earlier results; the junction loss is counted only while the banks are wet, and a channel beside a bank wetted by rain is braked) ([Advection schemes](advection.md) §4.4) |
| f_scalar_scheme | 3 | advection scheme of the scalar transport (suspended sediment, water quality, salt layer, driftwood, debris). 3: link-wise MUSCL (default), 1: first-order upwind (former default; numerical diffusion 3–5 times longitudinally and 14 times laterally; kept for comparison) ([Advection](advection.md) §7) |
| f_dry_head_cap | 4 | cap the edge depth toward high ground by the energy head (water does not climb onto ground above the water surface plus the velocity head). 4 (default; changed from 3 on 2026-11-21): the speed of "the flow entering the sending cell" of 3 is limited from above by the mean velocity of the sending cell projected on the edge (in a one-cell-wide channel oblique to the grid, it keeps water from getting onto a bank ahead of a diagonal link before the water level reaches it; the same as 3 in a uniform flow and in a straight channel; use it together with the three values of the advection term; ENCflow's own; [test/stairbank](../../../test/stairbank/en/README.md)). 3 (changed from 2 on 2026-11-16; the default until 2026-11-21; for reproducing earlier results): cap on climbing edges (edges where the bed of the receiver is above the bed of the sender), whether the receiver is dry or wet, by the energy head that also counts the velocity head of the flow entering the sending cell (for a supercritical flow, up to the specific energy of the critical flow of the same discharge) (the time and amount at which channel water starts to spill onto a bank do not depend on the time step; submerged steps keep the harmonic mean of the depths on both sides as a floor; [test/bankspill](../../../test/bankspill/en/README.md), [test/cascade](../../../test/cascade/en/README.md)). 1: only while the receiving cell is dry, by the velocity head of the edge itself (prevents leaks and blow-ups at bore fronts and in incised channels; inactive at ordinary wet/dry fronts, identical to 0 there; the default until 2026-11-13). 2: as 1, and also cap when the receiver is wet but its bed is above the water level of the sender (channel water below the bank does not climb onto a thinly wet bank or valley wall; the same as 1 where the bed of the receiver is below the water level of the sender; while the water level is just below the bed of the receiver the cap is relaxed to join the two; the default until 2026-11-16; for reproducing earlier results; [test/bankcap](../../../test/bankcap/en/README.md)) ([The cap on the edge depth toward higher ground](dry_head_cap.md)) |
| f_opening_dynamic | 3 | dynamic reassignment of blocked diagonal openings. 3: all edges, with the blockage measured above the local plane (default; changed from 2 on 2026-10-31; the upslope ground of a uniform slope is not counted as a wall; removes the excessive velocity and τ_b of steep, shallow flows; developer.md §68.41, in Japanese), 2: all edges, counting a diagonal neighbour as blocking whenever its ground is above the cell (the default from 2026-10-18 to 31; the same as 3 in channels with high banks), 1: edges between channel cells only (inactive without the channel mask; the default until 2026-10-18), 0: off. Corrects the excessive edge velocity of the ENC grid in one-cell channels and along walls (§5) |
| f_inflow_edge | 0 | treatment of the edges touching the outer cells of a segment inflow. 0: zero advection on all of them (default), 1: zero advection only on the edges into the inflow section (a flow falling sideways from the end of the section creates no energy), 2: as 1, and the velocity of those edges is capped by the energy head of the inflow cell (suppresses a supercritical jet right below the inflow; the cap acts almost always near the inflow). Use 2 when the bed beside or below the inflow moves and for narrow inflows ([Advection](advection.md) §4.4) |
| p_adv_upwind_index | 0.5 | upwinding index of scheme 1 only (0: central difference, 1: first-order upwind) (§3) |
| p_adv_donor_eps | 0.1 | threshold ε of f_advection_donor = 3 or 4 (0 < ε ≤ 1; used for both the flux ratio and the depth ratio; with f_advection_bend = 1 or 2 it is also the threshold below which the value is pulled toward neutral when the inflow into the face cell is less than ε times its outflow, and the threshold that decides whether the cell beyond the face cell on the line of an inflow belongs to the same water body (its depth is at least ε times that of the face cell); with f_advection_donor = 4, f_advection_bend = 2 and f_advection_lateral = 2 it is also the threshold below which a discharge that is split or compared counts as negligible (less than ε times the discharge it is measured against; [Advection schemes](advection.md) §4.4); empirical; the peak at transect 4 of the 200 m grid of Chichibu changes by −1.8 % at 0.05 and by +0.8 % at 0.2; values outside 0.05–0.2 have not been checked) ([explanation](advection_donor.md)) |
| f_diffusion_term | 0 | diffusion term. 0: none (default), 2: zero-equation model ν = ν0 + α·u*·h (recommended), 1: constant viscosity ([diffusion](diffusion.md) §2) |
| p_diffusion_nu | -- | ν0 (m²/s). For model 1 a positive value must be given explicitly (unset is an error stop); for model 2 an optional background viscosity (§2) |
| p_diffusion_alpha | 0.41/6 | coefficient α of the zero-equation model (default is the Elder type; calibrate within 0.15–0.6 for stronger transverse mixing) (§2) |
| wf_break_visc | 0 | coefficient M of the horizontal mixing by wave breaking of the coastal wave field (0: none; 1 = the default of nuhfac of XBeach). Adds ν_w = M h (D/ρ)^(1/3) (Battjes 1975[^battjes75]; D is the roller dissipation) to ν of the diffusion term. Requires fn_wavefield ([diffusion term](diffusion.md) §5, [coastal wave field](wavefield.md)) |

**Others**

| Parameter | Default | Meaning |
|---|---|---|
| f_rivermouth_drop | 0 | legacy scheme that forces, on the edges between channel cells (fn_rw) and sea cells (fn_sw), the same critical-flow drop as free outflow (edge boundary type 1). Meant for a sea without fn_tide (z=0, sea surface fixed at its initial-condition value); combined with the tide fn_tide the run is stopped at initialisation with an error (it would ignore the backwater of high tide). Using [tide](tide.md) + [boundary conditions](boundary.md) is now recommended |

**Non-hydrostatic correction (research option)**

The one-layer non-hydrostatic correction is a research option for
phenomena in which frequency dispersion (shorter waves travel more slowly)
is essential: soliton fission and undular bores of tsunamis running up
rivers, near-field generation of landslide tsunamis, solitary waves in
reservoirs. Rainfall runoff, flood inundation, storm surges and ordinary
long-wave tsunamis do not need it, and the default is hydrostatic (when off
there is no extra computation, memory or communication and the results are
bit-identical to before). The equations, the projection algorithm, the
active set, breaking, the bottom terms, and the models and literature the
implementation drew on are explained on a separate page,
[Non-hydrostatic correction](nonhydrostatic.md).

To just try it, one line is enough (CG solver, whole-domain solve,
flat-bed one-layer model).

```
&list_enc
  f_nonhydrostatic = 1    ! one-layer non-hydrostatic correction (everything else at the defaults)
/
```

**Practical points** (details in [§8 of the explanation](nonhydrostatic.md#8-range-of-validity-and-practical-points))

- **Grid spacing at most half the depth** (Δx ≲ H/2; the verification used
  H/4–H/8). On a coarser grid the correction is buried in the numerical
  dispersion of the grid and meaningless. The cost is set by this
  resolution requirement rather than by the solver.
- **Add options step by step as needed**: `f_nh_adaptive = 1` to limit the
  cost (solve only where dispersion matters). With breaking or bores,
  `f_nh_breaking = 1` + `f_hcap_upwind = 2` (required); for quantitative
  run-up add `nh_break_visc = 1.44` and friction n ≈ 0.01 and check
  convergence at Courant ≲ 0.1 and Δx ≲ H/8. `f_nh_slope = 1` for abrupt
  bathymetry (shelves, submarine landslides), `f_nh_bottom = 1` for the
  near field of landslide tsunamis. `f_nh_advection = 1` to correct the speed
  of short waves travelling against a current and of large-amplitude waves
  (solitary waves, the lead wave of undular bores).
- **Where it degrades to hydrostatic automatically**: depth below nh_hmin,
  the sea mask, levee walls, sub-grid channel width and cross-section,
  building-occupied cells, breaking cells, the neighbourhood of forced
  boundaries (nh_bc_margin).
- **Restrictions**: cannot be combined with debris flow (f_debris). A
  restart is a cold start (the private non-hydrostatic state is not saved).
  A nested child receives the parent's φ in the band
  ([Nesting](nest.md), nest_nh).
- **Cost**: solved on the whole domain, 2–3 times the hydrostatic run
  (10–90 CG iterations per step). With the active set the regions of long
  waves, steady flow and inundation carry no cost.
- **Verification cases**: dispersion relation of standing waves
  [test/nhwave_nh](../../../test/nhwave_nh/en/README.md), solitary wave
  [test/nhsolitary](../../../test/nhsolitary/en/README.md), undular bore
  [test/nhbore](../../../test/nhbore/en/README.md), soliton fission on a shelf
  [test/nhshelf](../../../test/nhshelf/en/README.md), breaking run-up
  [test/nhbreak](../../../test/nhbreak/en/README.md), moving bottom
  [test/nhbottom](../../../test/nhbottom/en/README.md) (the results are
  summarised in §8 of the explanation).

| Parameter | Default | Meaning (details in the § of the [explanation](nonhydrostatic.md)) |
|---|---|---|
| f_nonhydrostatic | 0 | 0: hydrostatic (default), 1: one-layer non-hydrostatic correction (β = h²/4, projection at the end of the step; §2–3) |
| nh_hmin | 0.1 | cells shallower than this depth (m) stay hydrostatic; must exceed dd (§4) |
| nh_solver | 2 | iterative solver. 2: CG (default), 1: Jacobi (for comparison; slow for Δx ≪ H) (§3) |
| nh_itmax | 500 | maximum number of iterations (a warning is printed and the run continues when exceeded) |
| nh_tol | 1e-6 | relative convergence criterion |
| nh_bc_margin | 0 | margin kept hydrostatic next to forced boundaries (prescribed stage, reach inflow, free outflow, radiation); cells, 0: automatic 2H/Δx (§4) |
| f_nh_adaptive | 0 | active set. 1: solve only on the detected cells plus a margin (§5) |
| nh_detector | 1 | detector. 1: dispersion ratio χ (default), 2: absolute form (for comparison) (§5) |
| nh_chi_on | 0.06 | detection threshold (the level of a 3% phase-speed difference) (§5) |
| nh_margin | 0 | width of the margin (cells; 0: automatic 2H/Δx) (§5) |
| nh_amin | 1e-5 | absolute floor of the detector (m/s²) (§5) |
| nh_arel | 1e-3 | relative floor of the detector (fraction of the domain maximum) (§5) |
| f_nh_breaking | 0 | breaking switch. 1: breaking cells and their margin become hydrostatic and dissipate as a bore. Required for breaking waves running up a slope; use with f_hcap_upwind=2 (§6) |
| nh_break_type | 3 | breaking detector. 1: surface rise rate (SWASH type), 2: Froude number, 3: surface slope (default) (§6) |
| nh_break_alpha | 0.6 | onset threshold α of detector 1 |
| nh_break_beta | 0.3 | threshold β of detector 1 for cells adjacent to breaking cells |
| nh_break_fr | 0.6 | Froude threshold of detector 2 |
| nh_break_slope | 0.3 | surface-slope threshold of detector 3 |
| nh_break_margin | 0 | hydrostatic margin around breaking cells (cells; 0: automatic 2H/Δx) (§6) |
| nh_break_visc | 0 | breaking eddy-viscosity coefficient δ_b² (0: off; 1.44 corresponds to the literature value). Dissipates through the [diffusion term](diffusion.md) (§6) |
| f_nh_slope | 0 | bottom-slope terms (Version 2). 1: for waves over slopes, shelves and abrupt bathymetry; about twice the iterations (§7) |
| f_nh_bottom | 0 | moving-bottom acceleration term. 1: for the near field of landslide tsunamis (one-layer approximation of the Kajiura filter); acts on f_bedslide, fn_bedmotion, morphological change and API updates of z (§7) |
| f_nh_advection | 0 | advective terms of the vertical acceleration. 1: includes the part of the vertical acceleration carried by the flow (flat-bed form); changes the speed of short waves on a current and of large-amplitude waves (solitary waves, the lead wave of undular bores) (§7) |
| nh_adv_gmax | 0.5 | cap on the vertical acceleration made by the advective terms of f_nh_advection = 1 (in multiples of the gravitational acceleration; 0: no cap) (§7) |

## Recommended values by pattern

| Type | Recommended settings | Why |
|---|---|---|
| Tsunami / storm-surge run-up | Defaults (p_adprunge_thresh 1.2-1.5); f_check_cfl=1 to watch Cn. How to give the sea: for a tsunami, a solved sea of ordinary cells (sw=0) with a long-wave radiation boundary on the seaward edge ([boundary conditions](boundary.md)); for a storm surge, a sea mask + tide that forces the sea level ([tide](tide.md), [geographic information](geoinfo.md)) | The default stabilization handles both the front over dry ground and the reflected waves |
| Steep mountain floods, debris flows | f_gravity_correction=2 (default); dt such that Cn_max stays below about 0.5 | Corrects the slope-direction gravity term and evaluates friction and sediment shear along the slope. Use 1 with a Manning's n calibrated in a horizontally projected model. Sediment is in [landform change](geomorph.md) |
| River low flow, velocity distribution of gentle flow | f_diffusion_term=2 (no coefficient needed) | Flow-scaled eddy viscosity smooths the transverse velocity distribution |
| Urban inundation (building clusters) | Defaults + fn_gv/fn_bb ([geographic information](geoinfo.md)); cm/cd/kk at the defaults | Storage loss and drag are expressed on the geographic side |
| Wide-area / long runs (cost first) | p_adprunge_thresh 2-3, f_friction_fastmath 3-5, f_govequation=1 (local inertia; no advection term) if needed | Cuts the recomputation rate and the friction cost. f_govequation=1 only skips the computation of the advection term and leaves the limit on the time step unchanged, so the saving is small (4 % in Step 1 of tutorials/wave). It cannot represent the supercritical flow, hydraulic jumps and bores carried by the advection term, so not for inundation fronts or tsunamis ([primer](shallow_water.md#encflow)) |
| Accuracy checks, numerical experiments | p_adprunge_thresh 1.1, f_friction_fastmath 0, dt such that Cn_max stays below about 0.5 | High-accuracy side; a few tens of percent more cost. Reducing dt is more reliable than lowering the threshold (the threshold cannot close the gap between dt 0.01 and 0.05; tutorials/wave Step 2) |
| Bores, hydraulic jumps, tsunami run-up (flows with discontinuities) | default (f_advection_scheme 3) | Momentum-conservative advection: correct bore speed and no oscillations behind the bore. The former default 1 lags the bore and oscillates behind it |
| Steep mountain streams and sheet flow on hillslopes (velocity and bed shear stress as in uniform flow) | the default (f_opening_dynamic 3) | the default 2 of 2026-10-18 to 31 also counted the upslope ground of a uniform slope as a partial wall, and τ_b came out 28 % too large at slope 0.2 with a 1 m grid and 0.3 m depth (T9 of test/rockinc). 3 agrees with uniform flow within 1 ± 0.5 % and is nearly the same as 2 in channels with high banks. Sediment running down steep slopes (landslides, debris flows) travels less far than with 2 |
| Reproducing cases calibrated with the default of 2026-10-18 to 31 | f_opening_dynamic 2 | the former test, which counts a diagonal neighbour as blocking whenever its ground is above the cell. The same as 3 on flat ground, in deep flows and in channels with high banks |
| Longshore currents along a beach of uniform slope (wave- or wind-driven) | f_opening_dynamic 2 | for a flow along a slope the open diagonal openings carry a friction bias of first order in Δz/h (the longshore current is 5 % weaker at slope 1/80 with Δx = 10 m; README of test/wfcurrent), which the blocking of the upslope openings by 2 cancels |
| Deep pooling behind a closed outlet | the defaults | until 2026-10-31, 3 stopped at the edge of the pool in tutorials/chichibu (30 m or more of water pooled at the basin outlet, 200 m grid, dt 6 s) after 5 h, and after 10 h in a 12-hour run. The cause was not f_opening_dynamic but a mass-inconsistent lateral flux of the momentum-conservative advection, fixed the same day (developer.md §68.42). 2 only delays the same growth, so it is not a workaround |
| Reassignment restricted to the channel mask | f_opening_dynamic 1 | the default until 2026-10-18; 2 and 3 correct the conveyance along walls and in incised channels on every edge |
| In a one-cell-wide channel oblique to the grid, the discharge moves up and down, or two depths arise at the same discharge, once the cells beside the channel (a shelf onto which water has spilled, a pool at the corner of a bend) are deeply wet | the defaults (f_advection_donor 4, f_advection_bend 2, f_advection_lateral 2, f_dry_head_cap 4; use the four together; since 2026-11-21) | The default rules until 2026-11-21 (3, 1, 1, 3) apply the slow velocity of a neighbour cell that is deep but hardly flowing to the whole discharge passing the face. The four values apply the velocity of the link on the upstream side of the line only to the streams that link represents, and for the part where no inertia is counted they count the acceleration from the arrival speed of the water in energy-head form. The backwater caused by corner cells is less than half as large but remains. The computation takes 1.3 to 1.6 times as long as with the combination of the old values in a run where rain wets every cell, depending on the run and the number of threads ([Advection schemes](advection.md) §4.4, [test/stairbank](../../../test/stairbank/en/README.md)) |
| Reproducing cases computed or calibrated with the defaults until 2026-11-21 | f_advection_donor 3, f_advection_bend 1, f_advection_lateral 1, f_dry_head_cap 3 (set all four) | The combination of the old values applies the slow velocity of a neighbour cell that is deep but hardly flowing to the whole discharge of the face, and an edge for which no inertia is counted can accelerate beyond the energy of the water that entered. The difference appears in one-cell-wide channels oblique to the grid where the cells beside them (shelves, corner cells, pools) are wet (the ups and downs of the discharge at transect 3 on the 50 m grid of Chichibu, the peak at transect 4 on the 100 m grid; [Advection schemes](advection.md) §4.4). Restoring only one of them gives a combination that is not meant to be used |
| Reproducing cases computed or calibrated with the default until 2026-11-15 | f_advection_bend 0, f_advection_donor 3, f_advection_lateral 0, f_dry_head_cap 2 | 0 makes the flow-direction faces whose upwind side is a wall or dry (the edge just after a bend) neutral (upwind value = u_e). Where the bend coincides with a sharp acceleration (the outlet of a pond, just before a drop) the flow accelerates too much (in a channel whose last link before the drop is diagonal, the energy head on the apron is 9–29 m above that of the pond), and where it coincides with the foot of a drop the momentum of the flow that has dropped is lost ([test/brink](../../../test/brink/en/README.md)). The difference appears in reaches of one-cell-wide raster channels on a fine grid where ponds and drops follow one another. The same as 1 at a bend in uniform flow ([Advection schemes](advection.md) §4.4) |
| Reproducing cases computed or calibrated with the defaults until 2026-11-16 | f_dry_head_cap 2, f_advection_lateral 0, f_advection_donor 3, f_advection_bend 1 | 2 takes the velocity head of the cap from the velocity of the edge itself (the time and amount at which channel water starts to spill onto a bank depend on the time step, and a step in the discharge can appear at the onset of spilling). 0 uses the velocity of the film on a bank wetted by rain as the velocity of water entering through the lateral faces (a channel oblique to the grid is braked and deepens). With 3 and 1 (the defaults until 2026-11-21), flood waves through oblique channels are faster and larger (the peak at the downstream transect of the Chichibu basin is 5–15 % higher and 9–18 min earlier; [Advection schemes](advection.md) §4.4 and [The cap on the edge depth toward higher ground](dry_head_cap.md)) |
| Reproducing cases computed or calibrated with the default until 2026-11-13 | f_dry_head_cap 1, f_advection_donor 3, f_advection_bend 0, f_advection_lateral 0 | 1 caps only while the receiving cell is dry. Toward a wet receiver water climbs even when its bed is above the water level of the sender, so in rain-wetted steep valleys and at run-up fronts the results differ from 2 and 3 (strips of inundation or cells holding water appear on banks and valley walls above the channel water level; [The cap on the edge depth toward higher ground](dry_head_cap.md), [test/bankcap](../../../test/bankcap/en/README.md)) |
| Reproducing cases calibrated with older versions | f_advection_scheme 1, f_opening_dynamic 0, f_dry_head_cap 0 | the defaults before 2026-10-03. Moving to scheme 3 needs a roughness recalibration (the momentum-conservative form resolves the jump losses and the momentum exchange with the valley floor, so it is slower and lower) |

A row for reproducing an earlier default is combined with the rows of the defaults changed after that date
(for the four switches of the advection term, `f_advection_donor`, `f_advection_bend`, `f_advection_lateral` and
`f_dry_head_cap`, the rows from 2026-11-13 to 21 list all four values of that date; restoring only one gives a
combination that is not meant to be used; [Advection schemes](advection.md) §4.4 and §5).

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

- Columns of Log.txt: `time, progress, S(m), Runge, ex_flux, Cn_max, h_max,
  V_max` (with groundwater, snow or glaciers S splits into S_surf / S_grnd
  / S_total; `f_disp_*` selects the displayed columns). S is the
  domain-mean storage depth (m; with the gv conversion, pond/dam
  storage and the tanks of [paddy-field storage](paddy.md), sea cells excluded; `h_max` likewise), `Runge` the fraction of edges recomputed
  by the adaptive Runge-Kutta, `ex_flux` the count of suppressed excessive
  outflow fluxes, `Cn_max` the domain maximum Courant number (`f_disp_qq = 1`
  adds the largest unit discharge `Q_max`). S is the value at the time of the
  row, but the columns from `Runge` on are the largest of the values at each
  step since the previous row (not the value at the time of the row; the
  maxima go back to 0 each time a row is written).

**Measurements** (probe and transect columns)

- Probes: `z, h, u, v, |V|, q` (+ hg, hs, sd and the water-quality C, cq).
  Transects: `Q, Hmax, Vmax, B` (+ the water-quality L, Lcum). At the end
  `summary.csv` collects Qmax and Hmax of all points and transects
  ([the measurement chapter](record.md)).

**Restart**

- Depth and discharge are in the core state save; the ENC edge quantities
  (velocities, fluxes, dynamic re-assignment of openings) are handled
  automatically by the private file `swflow_enc.dat`. The non-hydrostatic
  correction cold-starts at restart.

**How to read and check**

- Time-step health: `Cn_max` must not exceed 1 (the run stops by default),
  `Runge` should not stay above some tens of percent, `ex_flux` should not
  keep appearing (it is normally 0). If any applies, reduce dt ([Courant
  number and time step](courant.md)). When ex_flux keeps appearing, also
  suspect an oscillating flux at a boundary or a structure ([ENC grid and time integration](encgrid.md) §5).
- Water budget: in a closed domain without boundary conditions S is
  constant (all significant digits with `f_disp_debug = 1`). If it
  changes, look at boundaries, sea cells, structures and evapotranspiration.
- The maximum statistics are updated every step, so they differ from
  maxima picked from the `dt_file` frames. Use H9999 for inundation hazard
  maps.

## Format examples

Annotated list of all parameters (with the defaults spelled out):
[examples/List_samples/list_enc.txt](../../../examples/List_samples/en/list_enc.txt).

## Relation to verification

Many of these switches change the computed results. The regression
tests (reference in [test/](../../../test/README.en.md)) were created with the defaults, so compare
results obtained with modified settings against your own baseline.

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
[^ni19]: Ni, Y., Cao, Z. and Liu, Q. (2019): Mathematical modeling of shallow-water flows on steep slopes. *J. Hydrol. Hydromech.*, 67(3), 252–259. doi:10.2478/johh-2019-0012. (effective gravity $`g\cos^2\theta`$ on steep slopes)
[^battjes75]: Battjes, J. A. (1975) Modeling of turbulence in the surf zone. Proc. Symposium on Modeling Techniques, ASCE, San Francisco, 1050–1061. (Eddy viscosity of wave breaking ν = M h (D/ρ)^{1/3}; the form of the formula follows the nuhfac implementation of XBeach; the original paper has not been checked)
