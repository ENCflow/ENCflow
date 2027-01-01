# Coastal wave field (fn_wavefield)

> English mirror of docs/users_guide/wavefield.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

This feature computes the height and direction of coastal short-period waves (wind sea
and swell) on the same grid and in the same time evolution as the shallow water flow.
Offshore waves (height, period, direction of travel, directional spreading) enter from
the outer sides of the domain, and the model computes shoaling (the change of wave
height with depth), refraction (bending towards shallower water), breaking, bottom
friction and the shadows behind breakwaters and islands. The kinds of waves, the water level and
the currents that breaking waves make, and their overlap with floods, storm surges and tsunamis
are explained in the primer [Waves and currents on the coast](coastal_waves.md). How waves carry
sand, and how to choose the features for it, is explained in the primer [Sediment on coasts and
at river mouths](coastal_sediment.md).

**Contents**

- [Wave field or wave-driven longshore transport (fn_wave)](#wave-field-or-wave-driven-longshore-transport-fn_wave)
- [Trying it out (minimal input)](#trying-it-out-minimal-input)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Key points of the wave field settings](#key-points-of-the-wave-field-settings)
- [Action on the flow (wf_flow)](#action-on-the-flow-wf_flow)
- [Change of waves by currents (f_wf_current)](#change-of-waves-by-currents-f_wf_current)
- [Action on sediment (f_wfsed)](#action-on-sediment-f_wfsed)
- [Parameters](#parameters)
- [Output and checks](#output-and-checks)
- [Scope and restrictions on combinations](#scope-and-restrictions-on-combinations)
- [Tests and examples](#tests-and-examples)

The waves are **phase-averaged** (the rise and fall of the water surface wave by wave
is not resolved; the distribution of wave energy is), with **one representative
period** and the direction of travel split into **N_θ directional bins**: a rough
estimate. Frequency spreading, wind growth, nonlinear wave–wave interactions and
diffraction are not treated, and reflection is limited to full reflection at the outer sides
([reflecting sides](#reflecting-sides-wf_bc_side--3)).

Depending on the settings, the wave field also acts on the flow and on sediment. All
of these default to 0 (no action).

| Action | Parameter that enables it | What it represents |
|---|---|---|
| [Action on the flow](#action-on-the-flow-wf_flow) | `wf_flow` (&list_wavefield) | Wave setup (a rise of the mean water level near the shoreline), longshore currents, undertow |
| [Change of waves by currents](#change-of-waves-by-currents-f_wf_current) | `f_wf_current` (&list_wavefield) | Waves on river mouths, tidal currents and rip currents (Doppler shift, refraction by currents, blocking of propagation up a river) |
| [Action on sediment](#action-on-sediment-f_wfsed) | `f_wfsed` (&list_geomorph) | Stirring and transport of sediment by waves (longshore transport, beach erosion and recovery) |
| [Swash-zone transport](#swash-zone-transport-f_wfswash) | `f_wfswash` (&list_geomorph) | Piling up of sand above the shoreline and erosion of the foreshore (empirical formulas) |

With `wf_flow = 0`, `f_wfsed = 0` and the horizontal mixing by wave breaking of the shallow water
flow (`wf_break_visc` of `&list_enc`) at its default 0, the shallow water and bed results are the
same whether or not `fn_wavefield` is written.

The governing equations, numerical methods and basis of the defaults, the distinction
between the other models it draws on (XBeach, SnapWave and others) and the parts
original to ENCflow, and the references are in
[Coastal wave field explained](wavefield_models.md).

## Wave field or wave-driven longshore transport (fn_wave)

"Wave-driven longshore transport" (`fn_wave`) in the
[sediment and landform change chapter](geomorph.md#wave-driven-longshore-transport-fn_wave) is a
separate feature that does not solve the waves and gives the longshore transport in the shoreline
band from the offshore waves with a CERC-type formula. The two treat waves at different levels of
detail, and neither one covers the other.

| | Coastal wave field (this chapter) | Wave-driven longshore transport (`fn_wave`) |
|---|---|---|
| Waves | Solves the distribution of wave height and direction (shoaling, refraction, breaking, shadows; no diffraction) | Not solved. The transport rate comes from the offshore waves and the shoreline orientation taken from the depth gradient |
| Action on the flow | Setup, longshore currents, undertow (`wf_flow`); usable without landform change | None |
| Action on sediment | Stirring and transport (longshore transport, beach erosion and recovery; `f_wfsed`), swash-zone transport (`f_wfswash`) | Longshore transport in the shoreline band only (rides the bed-load path; `f_fluvial = 1` is required) |
| Basis of the transport rate | Derived from the processes. On the straight coast of test/wfsed about 1.6 times CERC. The decay and growth of shoreline undulations (the instability under high-angle waves) is untested | The CERC rate itself. The decay and growth of shoreline undulations agree with linear theory (Ashton & Murray 2006; test/wave_shore) |
| Suited to | Wave height and shadows, wave-driven water level and currents, beach erosion and recovery, waves and currents at river mouths, spreading of mud | Long-term landforms where the only effect of the waves is carrying sand along the shoreline (delta planform, spits, shoreline smoothing) |
| Cost | Memory for the directional bins (about 0.64 kB per cell with 40 bins in double precision) and iterations; adjusted with the update interval `dt_wave` | Little added, since the waves are not solved |

The longshore transport of fn_wave cannot be combined with the sediment transport of the wave field
(`f_wfsed`) or with the wave-driven flow (`wf_flow` ≥ 1) (the run stops at the start: the CERC rate
already includes the transport by the wave-driven longshore current, so the same transport would be
counted twice). With the same river, sediment supply and waves, the two give different shorelines
(stages 4 and 5 of [examples/delta](../../../examples/delta/en/README.md): with fn_wave the front of the
sand platform becomes a straight line nearly parallel to the wave crests, and a spit grows from its
downdrift end; with f_wfsed the sand first moves to the downdrift side, neither such a front nor a spit
forms, and the emerged land is only 29 % of that with fn_wave). The land formed with f_wfsed depends on
the coefficients of the swash-zone transport, so when discussing the shoreline planform, read it
alongside the fn_wave result.

## Trying it out (minimal input)

Specify `fn_wavefield` in `&list_sysparam` (`"-"` means the same parameter file) and write the
incident sides and the offshore waves in `&list_wavefield`.

```
&list_sysparam
  fn_wavefield = '-'
/
&list_wavefield
  wf_bc_side = 1, 0, 2, 2   ! type of the sides W, E, N, S (0 absorbing / 1 incident / 2 lateral Neumann / 3 reflecting / 4 periodic)
  wf_hm0 = 1.5              ! offshore wave height (m; significant wave height H_m0 for random waves)
  wf_trep = 8.0             ! representative period (s)
  wf_dir = 0.0              ! direction of travel (deg; counterclockwise from the x axis = east, north = 90)
  wf_spread = 20.0          ! directional spreading sigma_theta (deg)
/
```

All that is needed is **an incident side** and **the offshore waves** (`wf_hm0`,
`wf_trep`, `wf_dir`).

**The direction is the direction the waves travel to** (not the direction they come
from). It is measured counterclockwise from the x axis (east): a wave travelling north
is 90°, one travelling west is 180°. This is the same convention as `wave_dir` in the
[sediment and morphology chapter](geomorph.md). From an angle θ_n in the nautical
convention of SWAN, XBeach and others (the coming-from direction measured clockwise from
north), convert with θ = 270° − θ_n (on a grid whose x axis points east; a wave coming
from the west has θ_n = 270° and θ = 0°). Adding or subtracting 180° alone does not give
the right angle.

**The period is a single representative period.** `wf_trep` (and the period column of
`wf_val`) is used as is for σ = 2π/T in the dispersion relation. For random waves the
default interpretation is to give the energy period T_m−1,0. If only the peak period
T_p is known, T_m−1,0 ≈ T_p/1.1 is a guide for a single-peaked spectrum (EurOtop 2018).

**Steps**

1. **Make the offshore a "solved sea".** Give the sea-bed topography in z and fill it
   with water by the initial water level (e.g. `f_htype = 2`; [initial conditions](initial.md)).
   **Waves do not pass through a band of sea-mask cells (sw)** (these are boundary
   cells that carry the tide level and are not computed by the shallow water flow
   either; [tide and sea level](tide.md)). If no cell along the incident sides is a wave
   cell at the start, a warning is printed.
2. **Make the offshore side incident (1).** For a fairly straight coast, make the left
   and right sides that cross the coast **lateral Neumann (2)**. Neumann treats the sea
   as continuing alongshore in the same way beyond the boundary, so no false shadow
   appears near the left and right sides. With absorbing (0), the waves that should
   enter obliquely from outside are missing and a shadow appears near the side (use it
   for sides with no sea outside, such as the back of a closed bay). Make sides that return
   the waves like a mirror, such as the side walls of a basin or the line of symmetry between
   rip currents, reflecting (3) ([reflecting sides](#reflecting-sides-wf_bc_side--3)). For a coast
   with a width along the shore, in runs where differences along the shore grow, as with bars and
   collapsing cliffs, make the north and south sides periodic (4) ([periodic lateral sides](#making-the-lateral-sides-periodic-f_bc--4)).
   The landward side can be anything.
3. **Start with the default number of bins and breaking coefficients**, look at the
   results (Wh, Wa) and change them only if needed.
4. **Check the results.** Look at the distributions Wh (wave height) and Wa (mean
   direction), and check that the imbalance (residual of the budget) in the ledger
   `result/wavefield.csv` is small ([output and checks](#output-and-checks)).

![The wave field in plan view: types of sides, lateral Neumann against absorbing, the direction convention, and the cells waves pass through](../../figs/wavefield_plan_en.svg)

(a) shows, in plan view, what the wave field computes on a straight coast of the same form as the
input example above (offshore to the west, land to the east). The white lines are wave crests (for
illustration; line width = wave height) and the navy arrows are wave rays, normal to the crests.
Waves entering obliquely from the offshore side grow in height as the water gets shallower
(shoaling), turn so that their crests follow the depth contours (refraction) and lose height in the
surf zone; a breakwater casts a shadow behind it.

(b) compares the types of the sides crossing the coast. Lateral Neumann (2) treats the same sea as
continuing outside the side, so waves entering obliquely from outside still arrive and the field
stays uniform alongshore. Absorbing (0) removes the waves that should enter from outside, leaving a
false shadow near the side (an example on a uniform depth without breaking, computed with rays for
each direction). (c) is the direction convention: `wf_dir` and the output Wa give the direction of
travel counterclockwise from the x axis (east). The y components of the output are positive to the
south, the opposite of the direction convention. (d) shows the cells waves pass through (wave
cells) and the cells they do not; the rules are in
"[Cells waves pass through and cells they do not](#cells-waves-pass-through-and-cells-they-do-not)"
below.

## Recommended values by pattern

| Use | Configuration | What to look at |
|---|---|---|
| Wave height on a beach, position of the surf zone | `wf_mode = 2` (quasi-steady; default), fixed offshore waves | Wh (height), Wb (breaking dissipation; `f_wf_outdiag = 1`) |
| Shadow behind a breakwater or an island | As above, default spreading 20° | Wh, Wa (mean direction) |
| Time-varying wave climate (preparing for morphology) | Series in `wf_val`, update interval `dt_wave`, `wf_clock = 1` for morphological time | `wavefield.csv` (ledger per update) |
| Arrival of a wave front (advanced together with a tsunami or flood) | `wf_mode = 1` (unsteady), `f_wf_init = 0` | Time change of Wh |
| Wave setup and longshore currents | `wf_flow = 2`; the left and right sides that cross the coast lateral Neumann for both waves and flow (`wf_bc_side` = 2, `f_bc_*` = 3), or the north and south sides periodic (4 for both) | E (water level), u, v (velocity), Wfx, Wfy (force) |
| Waves on river mouths, tidal currents and rip currents (blocking, steepening) | `f_wf_current = 1` (also `wf_flow = 2` for two-way coupling of waves and flow) | Wh, Wa, blocked in the ledger |
| Longshore transport, beach erosion and recovery (bed change) | `wf_flow = 2` and `f_wfsed = 1` added to the bed load and suspended load of fn_geomorph | Z (bed level), Qby, Qsy (longshore transport; `f_wf_outdiag = 1`) |
| Land building, rise of the shoreline (deltas, beach berms) | The row above plus the swash-zone transport `f_wfswash = 1` and the equilibrium foreshore slope `wfswash_tanbe` | Z |

**Notes by purpose**

- **To look at longshore currents**: give a directional spreading (default 20°;
  unidirectional waves with zero spreading refract too slowly and produce a false
  alongshore force offshore of the surf zone; to compare with a basin experiment with
  unidirectional waves, keep the spreading at 0 and raise the number of bins to about
  `wf_ntheta = 240`: [examples/longshore_lab](../../../examples/longshore_lab/en/README.md)).
  The current takes time to balance the wave force, so run at least three times the time
  it needs at the depth you want to look at
  ([explanation](wavefield_models.md#67-time-and-distance-for-a-longshore-current-to-balance-the-wave-force)).
  The cross-shore distribution of the longshore current can be smoothed with the horizontal mixing by wave breaking
  `wf_break_visc` (&list_enc; its strength is a calibration quantity;
  [horizontal mixing by wave breaking](#horizontal-mixing-by-wave-breaking-wf_break_visc-of-list_enc)).
- **To combine the change of waves by currents with the wave-driven flow**
  (`f_wf_current = 1` and `wf_flow = 2`): add a small background viscosity
  (`f_diffusion_term = 2`, `p_diffusion_nu` = 0.05 m²/s or so;
  [grid-scale stripes offshore and background viscosity](#grid-scale-stripes-offshore-and-background-viscosity-with-wf_flow)),
  and shorten the update interval to about `dt_wave = 60`
  ([interval at which the waves are solved again, and numerical swaying](#interval-at-which-the-waves-are-solved-again-and-numerical-swaying-with-wf_flow)).
- **To combine with morphology**: use the quasi-steady mode (default) and match the update
  interval `dt_wave` to how fast the wave climate changes. To give the offshore wave series
  in morphological time, use `wf_clock = 1` (MORFAC; [sediment and morphology](geomorph.md)).
- **To match beach erosion and recovery**: calibrate the coefficients of the onshore
  velocity `wfsed_facsk` and `wfsed_facas`
  ([calibrating beach erosion and recovery](#calibrating-beach-erosion-and-recovery)).
- **To look at land building or the rise of the shoreline**: add the swash-zone transport
  `f_wfswash = 1`, give the equilibrium foreshore slope `wfswash_tanbe` from observations at
  the site, and leave a margin in the time step `dt`
  ([swash-zone transport](#swash-zone-transport-f_wfswash)).
- **Steep beaches**: breaking with `wf_break = 2` (Janssen & Battjes 2007) corrects the
  overestimated dissipation on steep beaches.
- **Beds with large friction such as reefs**: give the bottom friction `wf_fw` (default
  0 = none; it can be more than an order of magnitude larger than the friction coefficient
  of the flow).

## Key points of the wave field settings

### Types of sides

Each outer side is one of the following (`wf_bc_side`, in the order of the sides W, E, N, S).

| Type | Waves entering from outside the side | Use |
|---|---|---|
| 1 incident | The offshore waves | Offshore side |
| 2 lateral Neumann | The same waves as the cell inside the side (the same sea continues outside) | Left and right sides crossing the coast |
| 3 reflecting | The waves of the cell at the position folded back across the side (the image), in the mirrored direction | Side walls of a basin, lines of symmetry |
| 4 periodic | The waves that left through the opposite side (only for the pair of the north and south sides) | Part of a coast that continues for a long way ([periodic lateral sides](#making-the-lateral-sides-periodic-f_bc--4)) |
| 0 absorbing | None | Sides with no sea outside, landward sides |

Outgoing waves leave freely through any type of side except reflecting and periodic sides. At corners the
type is chosen with the priority incident > lateral Neumann > absorbing, so even at the corner
between an incident side and a lateral Neumann side the alongshore-uniform solution of a
straight coast stays intact. Corners with a reflecting side are described in the next section. A
periodic side has no corners at its ends; only the type of the west and east sides acts there.

### Reflecting sides (wf_bc_side = 3)

A reflecting side returns all the waves that leave across it to the position folded back across
the side, in the mirrored direction (specular reflection with a reflection coefficient of 1). The
value of the virtual sender outside the side is taken from the cell at the position folded back
across the side (the image), in the bin of the mirrored direction (θ → −θ on the north and south
sides, θ → 180° − θ on the east and west sides; the method of images. The mechanism is in the
[explanation](wavefield_models.md#44-boundaries-and-wave-cells)).

- **Use**: side walls of a basin, and lines of symmetry of a symmetric bathymetry or between rip
  currents in a row (to halve the domain). The left and right sides of a coast where the same sea
  continues outside stay lateral Neumann (2).
- **Make the flow side a wall (`f_bc_*` = 0; default).** If the flow boundary of a reflecting
  side is not a wall, a warning is printed at the start (the run continues).
- **Corners**: at a corner of two reflecting sides the value of the image folded back across both
  sides is used. At a corner of a reflecting side and a side of another type, the type of the
  remaining side (incident, lateral Neumann, absorbing) is applied to the direction folded back
  across the reflecting side.
- **Directional bins**: N_θ is a multiple of 8, so mirrored directions are bin centres too. At the
  start the model checks that the decomposition of each bin corresponds to that of its mirrored bin
  (the links with a positive rate correspond) and stops if not (a safeguard against rounding; if it
  stops, change `wf_ntheta` or the grid spacing).
- **The differences for refraction, force and the current acting on the waves** also take the
  values outside a reflecting side from the image (depth, S_xx and S_yy unchanged; S_xy and the
  velocity component normal to the side change sign).
- **Ledger**: what a reflecting side returns is not counted as boundary inflow or outflow; it is
  written in the ledger column reflected ([output and checks](#output-and-checks)).

Only full reflection is represented: reflection coefficients (partial reflection), diffuse
reflection and reflection at structures or at the edge of land are not handled (land, dry cells
and structures inside the domain absorb waves). The model is phase-averaged, so incident
and reflected waves are added as energy, and the nodes and antinodes of the standing wave are not
represented (in front of a fully reflecting vertical wall the wave height ranges from 0 to 2 times
the incident one if phases are resolved; Dean & Dalrymple 1991. This model gives the mean, √2
times). **A wall of the flow is not a mirror line**: halving the domain by symmetry in a run
coupled with the flow does not reproduce the whole domain ([waves and flow](#waves-and-flow)).

### Cells waves pass through and cells they do not

The cells in which waves are computed (**wave cells**) are the cells inside the domain (x > 0)
that are neither sea-mask cells (sw) nor absorbing cells and whose depth exceeds `wf_hmin`.
Waves heading towards land, dry cells, sea cells or absorbing cells are absorbed (no
reflection; absorbed in the ledger).

- **Sub-grid channel width / cross-section cells** and **cells with a building porosity gv < 1**
  are also treated as absorbing cells. The numbers of both kinds of cells are printed at the start
  (dry cells are counted too). The porosity gv can change in time, so it is checked at every update.
- Waves do not slip through a one-cell-thick diagonal breakwater whose cells touch only at
  corners (a diagonal does not pass waves when both cells beside it are cells that waves do not
  pass through; a rule deliberately different from the shallow water flow, which passes water
  through a one-cell-wide diagonal channel).
- The virtual walls that stand on edges ([seawalls](geoinfo.md#seawall), channel levees and the
  like) stop only the flow; waves pass through them. Represent a breakwater that is to block
  waves by the ground elevation. A partition that does not block waves in the first place, such
  as a thin plate set along the direction of the waves, can be represented by such a wall
  ([examples/longshore_lab](../../../examples/longshore_lab/en/README.md)).

### Quasi-steady and unsteady

- **Quasi-steady (`wf_mode = 2`; default)**: the steady solution is computed every `dt_wave`
  (iterating from the previous solution; convergence criterion `wf_tol`, maximum number of
  iterations `wf_itmax`). It is meant for uses in which conditions change over times longer
  than the wave travel time, such as morphological computations. If a message says that it did
  not converge, look at residual (the last residual of that update) in the ledger. If it is close
  to `wf_tol` and the wave height and the in column of the ledger have not changed much from the
  previous update, raise `wf_itmax`. If the residual stays large and the wave height sticks to
  the breaking limit, the iteration is diverging, and raising `wf_itmax` does not help
  ([Cost and convergence](#cost-and-convergence)).
- **Unsteady (`wf_mode = 1`)**: advanced every step with the physical time step. The wave front
  travels at the group velocity, and after a long enough time it reaches the same steady
  solution as the quasi-steady mode. Use it to advance together with a tsunami or flood; to
  start from calm, set `f_wf_init = 0`. It is solved at every step, so it can be heavier than
  the shallow water flow itself.

Both give bit-identical results regardless of the number of MPI ranks and threads.

### Number of directional bins and accuracy

The refraction error decreases in proportion to the bin width. For waves entering a beach of
slope 1/80 with parallel depth contours at 30°, the deviation of the mean direction from
Snell's law down to 1 m depth was 1.5° with N_θ = 40 (default) and 0.6° with N_θ = 80, and the
deviation of the wave height 0.5% and 0.3% (refr in test/wfshoal).

The shadows of waves travelling along an axis or a diagonal of the grid come out sharp, but in
the directions between them the edges of shadows are smeared by numerical diffusion. This is not
real diffraction (waves bending into a shadow).

### Choosing breaking and bottom friction

- Breaking of **random waves** (`wf_wavetype = 1`; default) is probabilistic; choose
  `wf_break = 1` (Baldock et al. 1998; default) or `2` (Janssen & Battjes 2007; corrects the
  overestimated dissipation on steep beaches). Start with the default coefficients `wf_gamma`,
  `wf_alpha` and `wf_gammax`.
- **Regular waves** (`wf_wavetype = 2`) have only saturated breaking, which removes the part of
  the wave height above γ times the depth; they are for verification against theoretical
  solutions. Waves that have started breaking do not go on breaking and decaying where the water
  deepens, so the wave height in the trough behind a longshore bar comes out too high (1.0–1.8
  times the measurement in a basin experiment with regular waves;
  [examples/rip_current_lab](../../../examples/rip_current_lab/en/README.md)). The steepening of the
  waves just before they break (nonlinear shoaling) is not represented either, so the wave height
  near the breaker point comes out too low (up to 17 % below the measurement;
  [examples/longshore_lab](../../../examples/longshore_lab/en/README.md)).
- The **bottom friction** `wf_fw` defaults to 0 (none).

The formulas are in the [explanation](wavefield_models.md#5-breaking-bottom-friction-and-the-limit).

## Action on the flow (wf_flow)

With `wf_flow` set to 1 or 2, the wave field acts on the shallow water flow and produces
**wave setup (a rise of the mean water level near the shoreline), set-down offshore,
and longshore currents**. With the default 0 it does not act on the flow (the shallow
water results are the same whether or not `fn_wavefield` is written. The horizontal mixing by
wave breaking `wf_break_visc` below is a separate switch and also acts with `wf_flow = 0`).

```
&list_wavefield
  ...
  wf_flow = 2              ! 0 no action (default) / 1 force / 2 force + GLM + wave-current friction
/
&list_bound_edge
  f_bc_n = 3               ! the left and right sides that cross the coast are lateral Neumann (longshore currents pass through)
  f_bc_s = 3
/
```

**Which to use.** Use **2** to look at longshore currents, rip currents or the
interaction with river flow. It includes the mass carried by the waves (Stokes
transport) and its return flow (the offshore-directed flow near the bed), and the bed
friction enhanced by the wave orbital velocity. 1 is a simplified form that adds only
the gradient of the radiation stress as a force (the same treatment as the classical
theory of setup); the friction is then determined by the current velocity alone. With 1
the friction of a flow close to rest is weak and the oscillation at the start lasts long
(see "Ramp-up of the force" below).

The wave-driven flow cannot be combined with the longshore transport of fn_wave (CERC type;
[sediment and landform change](geomorph.md#wave-driven-longshore-transport-fn_wave)); the run stops at
the start. The CERC transport already includes the transport by the wave-driven longshore current, so
the bed load that this current carries would be counted twice. To combine the wave-driven flow with
sediment transport, use the [action on sediment](#action-on-sediment-f_wfsed) (`f_wfsed`).

The wave force (the gradient of the radiation stress) raises and lowers the mean water level,
and the breaking of obliquely incident waves becomes an alongshore force that drives the
longshore current. With `wf_flow = 2` the shallow water velocity is read as the Lagrangian mean
velocity (the mass transport of water), and the flow at the bed (the Eulerian velocity = velocity
− Stokes transport) represents the return flow (how to read the output velocities is in
[output and checks](#output-and-checks)). The formulas are in the
[explanation](wavefield_models.md#6-action-on-the-flow-wf_flow).

![Wave height, dissipation, mean water level and longshore current in a cross-shore section, the vertical structure in the surf zone and the velocity carrying sand](../../figs/wavefield_profile_en.svg)

(a) is a schematic cross-shore section (vertically exaggerated). The solid line is the water surface
at one instant and the dashed lines are the envelope of the wave height H_m0 solved by the model: the
phase-averaged wave field solves this envelope (the wave energy), not the individual waves. (b)–(e)
are an illustration, not an ENCflow result: the steady 1-D balance for waves of H_m0 = 1.5 m,
T = 8 s and direction 20° on a 1/80 beach, solved with the formulas and defaults of the explanation.

The wave height first grows by shoaling and then decreases by breaking ((b)); the energy of the
broken waves passes through the roller and is dissipated slightly further shoreward ((c)). The mean
water level falls slightly offshore of the surf zone (set-down) and rises towards the shoreline
(set-up; (d)). The breaking of obliquely incident waves drives a longshore current, and the roller
moves its peak shoreward ((e)).

(f) is the idea behind `wf_flow = 2`: the shallow water velocity (output u, v) is the Lagrangian
mean velocity, the mass transport of water, which is nearly 0 on a closed beach. The mass carried
onshore above the trough by the waves and the roller (the Stokes transport) is returned by an
offshore flow near the bed (the undertow). (g) is the velocity carrying sand in the
[action on sediment](#action-on-sediment-f_wfsed): the sum of the undertow and the onshore velocity
due to wave skewness and asymmetry. The swash zone above the shoreline is not solved by the
phase-averaged wave field; [swash-zone transport](#swash-zone-transport-f_wfswash) (`f_wfswash`)
handles it with empirical formulas.

### Roller (f_wf_roller, wf_beta)

The energy of breaking waves is first transferred to the surface vortex on the wave front (the
roller) and then dissipated. Because the roller stores the momentum of breaking for a while and
releases it further shoreward, **the maxima of the force, the setup and the longshore current move
shoreward of the breaker point**. It is enabled by default (`f_wf_roller = 1`, dissipation
coefficient `wf_beta = 0.1`).

### Ramp-up of the force (wf_tramp)

The quasi-steady wave field is at full strength over the whole domain at the start, so
the suddenly applied force excites an oscillation near the shoreline (a seiche). During
`wf_tramp` (default 100 s), the force and the Stokes transport are increased linearly from 0.
The ramp is counted from the origin t0 of the time axis, so a restart
(`f_state_restore = 1`) continues it. When a saved state is used as the initial condition
(`f_state_restore = 2`), the ramp starts again on the new time axis, so set `wf_tramp = 0`
to continue from a state that is already in balance.

### Horizontal mixing by wave breaking (wf_break_visc of list_enc)

Breaking turbulence also mixes momentum laterally and smooths the cross-shore distribution of
the longshore current. A positive `wf_break_visc` in the `&list_enc` of the shallow water flow
(default 0 = none) adds the eddy viscosity computed by the wave field at every update,
ν_w = M h (D/ρ)^{1/3} (of the Battjes 1975 type; M = `wf_break_visc`, D is the breaking
dissipation, or the roller dissipation with the roller), to ν of the
[diffusion term](diffusion.md) (the diffusion term is computed even with
`f_diffusion_term = 0`). It acts whatever `wf_flow` is. M = 1 is the XBeach default, and the
strength of the mixing is a calibration quantity.

ν_w peaks in the surf zone (0.54 m²/s on the beach of test/wfcurrent), lowers the peak of the
longshore current and spreads its distribution across the shore (the peak drops by 3.2% on the same
beach). The distribution can be checked with the output `Wnu` (`f_wf_outdiag = 1`). For regular
waves (`wf_wavetype = 2`) without the roller (`f_wf_roller = 0` or `wf_flow = 0`) the breaking
dissipation is not computed, so ν_w is 0 (a warning is printed at the start).

### Lateral boundaries (f_bc = 3)

Make the left and right sides that cross the coast **lateral Neumann for the waves
(`wf_bc_side` = 2) and lateral Neumann for the flow (`f_bc_*` = 3; [boundary
conditions](boundary.md))**. The lateral Neumann boundary of the flow treats the same coast
as continuing beyond the boundary, and the longshore current passes through the side
(with a wall the longshore current is blocked and a false circulation forms at the side).
On a coast that is uniform alongshore the boundary rows have the same solution as the
interior rows (in test/wfcurrent all rows agree to 0.06–0.10% of the maximum velocity).
Sediment is treated the same way: suspended load (and other scalars such as water quality and
salt water) and bed load have zero gradient at the side (a coast that is uniform alongshore
stays uniform as the bed changes; test/wfsed).

The outside is treated as the same coast and topography continuing, so place the sides on a
stretch where the flow, the topography and the waves are as uniform alongshore as possible, and
keep the area of interest well away from the sides. When the flow near a side is non-uniform
alongshore (near a river mouth, a delta or a structure, with the change of waves by currents
`f_wf_current = 1`, or with bed changes), a flow that has started to enter through the side is not
pushed back; it can keep entering and raise the water level ([limits in the boundary-condition
chapter](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)). param_wfsed.txt of
examples/delta makes the north and south sides walls for the flow, like the wave case it is
compared with (the flow along the shore turns offshore at the walls).

When differences along the shore grow during the run, as with bars, rip currents and collapsing
cliffs, use the periodic sides described next.

### Making the lateral sides periodic (f_bc = 4)

For a coast that has a width along the shore, in runs where differences along the shore grow, make the
north and south sides **periodic for both the waves and the flow (north and south of `wf_bc_side` = 4,
`f_bc_n = f_bc_s = 4`)**. Waves, flow and sand that leave in the south enter in the north, so nothing is
cut off at a side and no water keeps entering through it. Place the grid with the shore running
north-south, and add copies of the 3 opposite rows at both ends of the grid data ([periodic boundary in the
boundary-condition chapter](boundary.md#periodic-boundary-f_bc_n--f_bc_s--4)).

```
&list_bound_edge
  f_bc_w = 2                ! offshore side
  f_bc_n = 4
  f_bc_s = 4
/
&list_wavefield
  wf_bc_side = 1, 0, 4, 4   ! north and south are 4 for the waves as well
  …
/
```

The type of the lateral sides changes the amount of sand lost in a storm considerably. The table gives, for trials
in which waves normal to the shore act for 14 hours on a strip of beach 4 cells (20 m) wide, the sand lost from the
part shallower than 3 m (per metre of shore).

| Lateral sides of the flow | Storm with 2 m waves | Same, bumps of ±5 cm on the initial bed | Storm with 3 m waves | Same, bumps of ±5 cm |
|---|---|---|---|---|
| (for comparison) section one cell wide | 32 m³ | — | 110 m³ | — |
| Periodic (4) | 33 m³ | 34 m³ | 111 m³ | 114 m³ |
| Walls (0) | 34 m³ | 42 m³ | 291 m³ | 307 m³ |
| Lateral Neumann (3) | 32 m³ | 24 m³ | 144 m³ (water keeps entering from the side part way through) | stops after 3 hours |

With walls, a seaward flow of about 1 m/s forms along the walls and carries too much sand away. The run does not stop
and the level stays calm, so the results give no hint of it. With long-wave radiation (2), the water that the waves have
piled up near the shore escapes sideways and carries sand away: 118 m³ in the first 7 hours of the storm with 2 m waves
(17 m³ on a strip one cell wide). When only the shape of the cross-shore section matters, a strip one cell wide (with
walls on the lateral sides) is enough.

A periodic run represents a coast on which the same strip is repeated along the shore without end. The spacing of bars and
rip currents is limited to the length of the strip divided by whole numbers, so make the strip long and check the result
with a different length ([limits](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)).

## Change of waves by currents (f_wf_current)

With `f_wf_current = 1`, the shallow water flow (river flow, tidal currents, rip currents,
longshore currents, tsunami currents) changes the waves. On an opposing current (one that
faces the waves) the wavelength shortens and the wave height grows, and on a strong opposing
current the waves can no longer advance against the flow (**blocking**). On a following current
the wavelength lengthens and the wave height decreases. Where the current speed varies in space
the wave direction also turns (refraction by currents). This represents a river-mouth jet that
stops offshore waves from propagating up the river, and the steepening of waves on rip and tidal
currents.

```
&list_wavefield
  ...
  f_wf_current = 1         ! 0 none (default) / 1 action of the current on the waves
/
```

Combined with the wave-driven flow (`wf_flow`), waves and flow are coupled both ways (the
longshore current changes the waves, and those waves drive the longshore current). The velocity
used is the velocity of the shallow water flow itself (with `wf_flow = 2` the Lagrangian mean
velocity). The energy of blocked waves is recorded as blocked in the ledger `wavefield.csv` and
removed. The formulas are in the
[explanation](wavefield_models.md#7-change-of-waves-by-currents-f_wf_current).

### Grid-scale stripes offshore and background viscosity (with wf_flow)

When the change of waves by currents is combined with the wave-driven flow (`wf_flow = 2`),
oblique stripes three to four cells long (in velocity, wave height and force) can grow with time
in the quiet water offshore. They grow even without bed change (stripes in the current refract
the waves, stripes in the wave height make stripes in the force, and those strengthen the current
stripes: a positive feedback; the mechanism is in the
[explanation](wavefield_models.md#73-mechanism-of-the-grid-scale-stripes-offshore)).

A small background viscosity stops them: add a background viscosity to the zero-equation model
of the [diffusion term](diffusion.md) (`f_diffusion_term = 2` and `p_diffusion_nu` = 0.05 m²/s
or so in `&list_enc`). In wfsed of examples/delta (depth 2 m, period 6 s, Δx = 5 m) the stripes
of the offshore velocity (rms of the deviation from the 3×3 mean), which more than double in
3 hours, stay constant with ν0 = 0.05, while the velocity near the shoreline and the maximum of
the river-mouth jet hardly change (−1%). Whether the stripes grow also
depends on the interval at which the waves are solved again. When the run was continued until the
delta had grown (15 hours of hydraulic time), no stripes appeared with `dt_wave = 60`, while with 600
weak stripes (up to 0.04 m/s in velocity) appeared in the quiet water from about 9 hours. In long runs,
check that no stripes have appeared in the velocity field.

### Interval at which the waves are solved again, and numerical swaying (with wf_flow)

When waves and flow act on each other both ways, make the update interval `dt_wave` shorter than
its default of 3600 s (about 60 s as a guide). In the quasi-steady mode the waves are solved with the
flow at the time of the update, and the same force then pushes the flow until the next update. When
the interval is long, the flow overshoots under that force, the waves change a lot at the next update,
and waves and flow swing to and fro from one update to the next.

In the example [estuary_compound](../../../examples/estuary_compound/en/README.md#checks-with-changed-settings)
(waves against the jet of a river mouth, Δx = 10 m), with `dt_wave = 300` the water level at the mouth
swayed with a period of 10 minutes, twice the interval, growing towards the end of the run (range
0.09 m), and eddies that do not exist in reality lined up beside the jet. With `dt_wave = 60` the run
settled in about 40 minutes, and the range over the last 20 minutes was 0.002 m. Although the interval
is 1/5, the total number of iterations was only 1.2 times as large, because once the flow has settled an
update ends after a few iterations. On a 20 m grid the swaying stayed at 0.006 m even with 300 s.

Before reading values, check that the time series of the water level or the velocity shows no swaying
with a period of twice `dt_wave`.

### Cost and convergence

With a current, the dispersion relation and the decomposition of the transport are recomputed
for each cell and bin at every update, and quantities per bin are held. The memory of the wave
field becomes about 3.6 times as large (in double precision, 42 bytes are added to the 16 bytes per
directional bin per cell: from about 0.64 kB to about 2.3 kB per cell with N_θ = 40). In the unsteady
mode (`wf_mode = 1`) they are recomputed at every step, which is expensive. Near blocking the
quasi-steady iteration converges slowly (about 2000 iterations for the river-mouth jet of
test/wfdoppler and about 7000 for its blocked channel). If it is only slow, raising `wf_itmax`
lets it converge.

When waves on an opposing current are computed for a long time, the quasi-steady iteration can
diverge. Extending the opposing-current configuration of test/wfdoppler (regular waves running
against a current of 0.37 to 0.69 m/s) from 3,600 s to 14,400 s, the update at 4,200 s reaches
the iteration limit and stops with a residual of 1.3e-2, the in column of the ledger grows about
1,700-fold and the wave height reaches the breaking limit γh, and the solution stays there from
then on. It also happens with the current defaults, and the cause has not been investigated
([handoff 00ab](../../handoff/00ab.md)). Raising `wf_itmax` does not help then. Check residual and
in for the updates whose iter reached `wf_itmax` in the ledger, and the output Wh.

## Action on sediment (f_wfsed)

Adding `f_wfsed = 1` of `&list_geomorph` to the bed load (`f_fluvial`) and suspended load
(`f_suspend`) of [sediment and morphology](geomorph.md) lets the wave field move sediment. The
orbital motion of the waves stirs the sand on the bed (increasing the pick-up and bed load), and
the wave-driven flow (longshore current, undertow) and the onshore velocity of wave skewness and
asymmetry carry it. Longshore transport (sand moving along the shoreline), beach erosion (sand
carried offshore by the undertow of high waves) and recovery (sand carried onshore by the
asymmetry of low waves) are computed in the same time evolution as the morphology.

```
&list_geomorph
  f_fluvial = 1             ! bed load (stirred with the grain size fluv_d50)
  f_suspend = 1             ! suspended load (stirred with the grain size susp_d50)
  f_wfsed = 1               ! stirring and transport by the wave field
  !wfsed_facsk = 0.1        ! skewness coefficient f_Sk (default 0.1; 0 removes the skewness term of the onshore velocity)
  !wfsed_facas = 0.1        ! asymmetry coefficient f_As (default 0.1)
  !f_wfsed_turb = 1         ! stirring by the turbulence of wave breaking (default 0 = none)
/
```

`fn_wavefield` is required. The basic use is together with the wave-driven flow
(`wf_flow = 2`; the longshore current and the undertow carry the sand. With `wf_flow = 0` the
waves drive no flow, and only the stirring and the onshore velocity act). It cannot be used
together with [the longshore transport of fn_wave](geomorph.md) (CERC type; the run stops at
the start so that the same transport is not counted twice), nor with debris flow (`f_debris`),
bedrock incision (`f_rockinc`), mixed grain sizes (`f_bedmix`), the resistance partition
`f_taupart = 2`, the step cap `fluv_stepcap = 1` or the 8-direction distribution of the bed load
`fluv_route = 1` (the run stops at the start; the reasons are in
[sediment and morphology](geomorph.md#stirring-and-transport-by-the-coastal-wave-field-f_wfsed); when `fluv_route` is not
written, it becomes 0 automatically).

- **Stirring**: the orbital velocity of the waves at the bed raises the dimensionless shear
  stress of the bed load formula and of the equilibrium concentration of suspended load to the
  combined wave–current bed shear stress (its maximum within the wave period), including the
  threshold. Without waves the formula is the same as with `f_wfsed = 0`.
- **Stirring by the turbulence of wave breaking** (`f_wfsed_turb = 1`; default 0 = none):
  strengthens the stirring near the shoreline, where breaking turbulence reaches the bed (on the
  beach of test/wfsed the longshore transport grows by about 1.9%; the values per cell are in the
  [explanation](wavefield_models.md#82-stirring-by-the-turbulence-of-wave-breaking-f_wfsed_turb)). The
  near-bed turbulence can be checked with the output `Wkb` (`f_wf_outdiag = 1`). For regular waves
  (`wf_wavetype = 2`) without the roller, the breaking dissipation is not computed, so it has no
  effect, and a warning is printed at the start.
- **Transport**: the sand is carried by the Eulerian mean velocity of the wave-driven flow, i.e.
  without the Stokes transport (the offshore undertow in the surf zone), and by the onshore
  velocity u_a of wave skewness and asymmetry.

The formulas are in the [explanation](wavefield_models.md#8-action-on-sediment-f_wfsed).

### Calibrating beach erosion and recovery

Beach erosion and recovery are decided by the balance between the offshore undertow and the
onshore velocity. With high waves the undertow wins and sand is carried offshore (a bar forms);
with low waves and long-period swell the onshore velocity wins offshore of the surf zone and sand
returns onshore (storm and calm of test/wfsed; the balance is sketched in (g) of the cross-shore
figure in [action on the flow](#action-on-the-flow-wf_flow)). Which one wins is sensitive to the skewness and
asymmetry coefficients `wfsed_facsk` and `wfsed_facas` (default 0.1), so these two are the
calibration parameters when the morphological change is to be matched. With the default of 0.1,
sand can keep being lost even in the usual waves after a storm. In a trial calculation, a beach
profile of 0.2 mm sand was exposed to a storm with waves 3 m high for 1 day and then to waves 1 m
high for 10 days; the sand returned to its original amount with both coefficients set to 0.2
(only the amount returns; ridges remain on the bed. [Primer](coastal_sediment.md#encflow)).

### Output of longshore transport and comparison with CERC

With `f_wf_outdiag = 1`, the estimate of bed load Qbx, Qby, the suspended transport Qsx, Qsy
(transport of solid volume per unit width, m²/s; directions as the velocities u, v) and the
onshore velocity Wua (m/s) are written. Integrating the alongshore component across the shore
gives the longshore transport rate. On the straight coast of test/wfsed (H_m0 = 1 m, T = 8 s,
20°) it is about 1.6 times CERC (Komar & Inman 1970) — the same order (both the CERC
coefficient and the coefficients of the process-based transport are calibrated quantities).

Make the left and right sides of a straight coast lateral Neumann (`f_bc_*` = 3), as for the
waves and the flow (zero gradient for sediment too; [lateral boundaries](#lateral-boundaries-f_bc--3)).

### Swash-zone transport (f_wfswash)

The phase-averaged wave field stops before the shoreline (wave cells have a depth of at least
`wf_hmin`) and has no swash flow, so the transport above has no process that piles up the sand
of the shallows above the shoreline (to the height the swash reaches). Adding `f_wfswash = 1` of
`&list_geomorph` gives empirical formulas for the net transport integrated over one swash cycle
on the shoreline faces (between a wet cell and a dry cell on higher ground).

```
&list_geomorph
  f_fluvial = 1
  f_wfsed = 1
  f_wfswash = 1             ! swash-zone transport
  wfswash_tanbe = 0.1       ! equilibrium foreshore slope tanβ_e (required)
  !wfswash_kc = 1.6e-3      ! cross-shore transport coefficient K_c (default 1.6e-3)
  !wfswash_kl = 1.6e-3      ! longshore transport coefficient K_l (default = K_c; 0 = no longshore transport)
  !wfswash_phim = 30.0      ! friction angle of a moving grain φ_m (deg) (default 30)
/
```

`f_wfsed = 1` and bed load `f_fluvial = 1` are required (the fluxes ride the same face-flux
mechanism as bed load). The rise of the water level at the shoreline (setup) is assumed to be
resolved by the flow, so combine it with the wave-driven flow `wf_flow = 2` (or 1) (with
`wf_flow = 0` the runup limit is lower by the setup, and a warning is printed at the start). It
cannot be combined with bedrock incision (`f_rockinc`).

**What happens.**

- **Cross-shore**: if the foreshore is milder than the equilibrium slope `wfswash_tanbe`, sand
  piles up to the height the swash reaches (a berm); if steeper, the foreshore is cut back. At
  the equilibrium slope nothing moves (the formula of Larson et al. 2004).
- **Longshore**: the swash of obliquely incident waves carries sand along the shoreline (the
  formula of Larson & Wamsley 2007). There is no longshore transport if the mean wave direction
  is 80° or more from the shoreline normal.
- **Height of the swash**: up to the swash excursion (the formula of Stockdon et al. 2006),
  which is set by the incident wave height and period and the foreshore slope, above the water
  level of the shoreline cell (which includes the setup resolved by the flow). Deposits do not
  exceed this height.
- **How the waves reach**: on shorelines that waves hardly reach, such as the lee of a delta or
  inside a channel, the swash is reduced according to the nearby wave height. Nothing moves on
  shorelines without wave cells nearby, or in front of a cliff or seawall higher than the runup.

![Swash-zone transport: build-up when the foreshore is milder than the equilibrium slope and erosion when it is steeper, and the placement of the cross-shore and longshore fluxes in plan view](../../figs/wavefield_swash_en.svg)

(a) and (b) are schematic sections across the shoreline (vertically exaggerated). w is the shoreline
cell (a wet cell) and d its neighbouring dry cell with higher ground; the cross-shore flux q_c is
placed only on the face between w and d. If the foreshore slope tanβ is milder than the equilibrium
slope tanβ_e the flux is onshore and builds up d ((a)); if steeper, it is offshore, cutting d and
filling w ((b)). The deposit does not rise above the runup limit η + R, and the dry cells beyond d
do not change even within the swash zone. (c) shows the placement in plan view. The cross-shore flux
is placed on each face of the shoreline staircase, and the longshore flux runs along the band of
shoreline cells, one cell wide. Neither is placed in front of a cliff the swash does not reach, and
the exposure E is found from the wave cells within ±2 cells of the shoreline cell.

The formulas, coefficients and mapping to the grid are in the
[explanation](wavefield_models.md#9-swash-zone-transport-f_wfswash).

**Notes on use.**

- The foreshore slope is a central difference over two cells, so it is averaged more on coarser
  grids. The cross-shore transport is placed only on the shoreline faces, so the sand piles up on
  the one dry cell next to the shoreline (a berm), and the dry cells beyond do not change. The same
  holds on fine grids where the swash zone (width = height of the swash / foreshore slope) spans
  several cells: there is no transport between dry cells.
- The longshore transport integrates the swash zone only up to one cell width (min(Δx, Δy)). On
  fine grids where the swash zone is wider than one cell it is smaller than the longshore
  transport of the whole swash zone (for a swash zone 5.4 m wide, about 40 % with Δx = Δy = 1 m and
  about 70 % with 2 m).
- The equilibrium slope tanβ_e is given by the user (it depends on the grain size and the waves,
  steeper for coarser sand; basically give it from observations of the foreshore slope at the
  site). The default coefficient K_c is calibrated on field observations of fine sand (0.18 mm).
- The bed updates change the water level at the shoreline, so small long waves leave the
  shoreline. If the Courant number in the deep water offshore is close to 1, they can grow at the
  offshore boundary and stop the run (in test/wfswash it happened at 0.88 and was stable at
  0.44). Leave a margin in the time step `dt`.
- The amounts moved are printed at the end (solid volume moved onto the dry foreshore, volume
  moved off it, and the sum of the absolute volumes the longshore flux passed through faces; per
  rank).
- Example: wfsed of [examples/delta](../../../examples/delta/en/README.md) ("Stage 5" in its
  README). The swash-zone transport makes the emerged land about 1.5 times larger (at 1500 hours of
  landform time) and piles the land up to the height the swash reaches (the edges of the land are
  ragged at the scale of one cell).

## Parameters

The parameters of `&list_wavefield`.

| Parameter | Default | Meaning |
|---|---|---|
| `f_wavefield` | 1 | 0 disables it temporarily while keeping it written |
| `wf_ntheta` | 40 | Number of directional bins (a multiple of 8, 8–360). Bin width 360°/N_θ (default 9°). The axis and diagonal directions lie on bin centres |
| `wf_mode` | 2 | 1: unsteady (advanced every step in physical time) / 2: quasi-steady (the steady solution is computed every `dt_wave`) |
| `dt_wave` | 3600 s | Update interval of the quasi-steady mode (rounded to an integer multiple of the time step `dt`). Shorten it to about 60 s when waves and flow act on each other both ways ([reason](#interval-at-which-the-waves-are-solved-again-and-numerical-swaying-with-wf_flow)) |
| `wf_itmax` | 4 max(nx, ny) | Maximum number of quasi-steady iterations |
| `wf_tol` | 1e-4 | Convergence criterion of the quasi-steady mode: the maximum change of wave height in one iteration / the offshore wave height (H_rms for random waves) |
| `f_wf_init` | 1 | 1: compute the quasi-steady solution at the start / 0: start from calm (no waves) |
| `wf_bc_side(1:4)` | 0, 0, 0, 0 | Type of the sides W, E, N, S. 0 absorbing / 1 incident / 2 lateral Neumann / 3 reflecting ([reflecting sides](#reflecting-sides-wf_bc_side--3)) / 4 periodic (only the pair of the north and south sides; [periodic lateral sides](#making-the-lateral-sides-periodic-f_bc--4)). **At least one incident side is required** |
| `wf_wavetype` | 1 | 1: random waves (height H_m0, probabilistic breaking) / 2: regular waves (height H, saturated breaking H ≤ γh; for verification) |
| `wf_hm0`, `wf_trep`, `wf_dir` | — | Offshore waves (fixed values; required when `wf_val` is not used). `wf_trep` is the representative period (interpreted as T_m−1,0 for random waves) |
| `wf_spread` | 20° (0° for regular waves) | Directional spreading σθ (0 = unidirectional; upper limit 48.8° = uniform over the half plane) |
| `wf_val(1:5, k)` | — | Time series of offshore waves: time (min), height (m), period (s), direction (deg), spreading (deg). Linear interpolation between rows (the direction is interpolated the short way). Rows that omit the spreading use the default |
| `wf_clock` | 0 | Clock of the series 0: hydraulic time / 1: morphological time (MORFAC times; [sediment and morphology](geomorph.md)) |
| `wf_break` | 1 | Breaking 1: Baldock et al. (1998) / 2: Janssen & Battjes (2007) (random waves only) |
| `wf_gamma` | 0.78 | Breaker index γ |
| `wf_alpha` | 1.0 | Dissipation coefficient α of breaking (random waves) |
| `wf_gammax` | 0.6 | Depth limit H_rms ≤ γmax h (random waves) |
| `wf_fw` | 0 | Bottom friction factor f_w (0 = no friction) |
| `wf_hmin` | 0.1 m | Minimum depth of a wave cell |
| `f_wf_outdiag` | 0 | 1: also write the distributions of the bottom orbital velocity Wu and the breaking dissipation Wb (with `wf_flow` ≥ 1 also the wave force Wfx, Wfy, with `wf_flow = 2` the Stokes transport Wsx, Wsy, and with the roller solved the roller Wr) |
| `wf_flow` | 0 | Action on the flow. 0: none / 1: wave force only / 2: wave force + GLM Stokes transport + wave–current bed friction (recommended). [Action on the flow](#action-on-the-flow-wf_flow) |
| `f_wf_roller` | 1 | 1: solve the energy balance of the roller (with `wf_flow` ≥ 1) |
| `wf_beta` | 0.1 | Dissipation coefficient β of the roller |
| `wf_tramp` | 100 s | Ramp-up time of the force (linear from 0 to 1 times from the origin of the time axis). 0 for no ramp |
| `f_wf_current` | 0 | 1: action of the current on the waves (Doppler shift, refraction and transport by the current, blocking). [Change of waves by currents](#change-of-waves-by-currents-f_wf_current) |

Most defaults are printed on screen with `(default)` when they are adopted (the defaults of
`f_wf_init`, `wf_bc_side`, `wf_wavetype`, `f_wf_outdiag` and `wf_clock` are not printed). The basis
of the defaults is in the [explanation](wavefield_models.md#10-parameters-and-the-basis-of-their-defaults).
The parameters of the action on sediment and of the swash-zone transport
(`&list_geomorph`) are in the [table of the sediment and morphology chapter](geomorph.md#stirring-and-transport-by-the-coastal-wave-field-f_wfsed).

## Output and checks

**Distributions** (at each output time; [input/output formats](io.md))

| Symbol | Content | Unit |
|---|---|---|
| Wh | Wave height (H_m0 for random waves, H for regular waves) | m |
| Wa | Mean direction (direction of travel, counterclockwise from the x axis; −9999 in cells without waves) | deg |
| Wu | Bottom orbital velocity u_rms = H_rms σ/(2√2 sinh kh) (the XBeach definition). `f_wf_outdiag = 1` | m/s |
| Wb | Breaking dissipation D_w (random waves). `f_wf_outdiag = 1` | W/m² |
| Wfx, Wfy | Wave force F = −∇·S (cell centres; including the roller). `wf_flow` ≥ 1 and `f_wf_outdiag = 1` | N/m² |
| Wsx, Wsy | Stokes transport velocity u^S. `wf_flow = 2` and `f_wf_outdiag = 1` | m/s |
| Wr | Roller energy E_r. `wf_flow` ≥ 1, `f_wf_roller = 1` and `f_wf_outdiag = 1` | J/m² |
| Qbx, Qby | Estimate of the bed load transport (solid volume per unit width; `f_wfsed = 1` and `f_fluvial = 1` of fn_geomorph). `f_wf_outdiag = 1` | m²/s |
| Qsx, Qsy | Suspended transport hs·u_s (likewise, `f_suspend = 1`). `f_wf_outdiag = 1` | m²/s |
| Wua | Onshore transport velocity u_a of wave skewness and asymmetry (positive along the mean wave direction; `f_wfsed = 1` with `wfsed_facsk` or `wfsed_facas` positive). `f_wf_outdiag = 1` | m/s |
| Wnu | Eddy viscosity ν_w of the horizontal mixing by wave breaking (`wf_break_visc` > 0 of &list_enc). `f_wf_outdiag = 1` | m²/s |
| Wkb | Near-bed turbulence energy k_b (`f_wfsed_turb = 1` of fn_geomorph). `f_wf_outdiag = 1`. Wu is then u_rms without turbulence | m²/s² |

Qbx, Qby, Qsx and Qsy are computed at each bed update (`dt_geomorph`). From the start of the run to the first
update (normally only in the output at the start time) they are 0, also when the run starts from a saved state.

**The y components (Wfy, Wsy, Qby, Qsy) have the same sign convention as the velocity v (the
direction of increasing row index = south is positive).** Note that this is opposite to
the convention of the wave direction (north positive). With `wf_flow = 2` the velocities
u and v are the Lagrangian mean velocity u^L; the flow at the bed (the Eulerian velocity)
is u − Wsx, v − Wsy (during the ramp-up `wf_tramp`, Wsx and Wsy multiplied by the ramp factor
are subtracted).

**Ledger** `result/wavefield.csv`. The quasi-steady mode writes the rates at convergence
(W) at every update; the unsteady mode writes cumulative amounts (J) at every recording
interval (`dt_recrd`).

| Column | Content |
|---|---|
| iter, residual (quasi-steady) / nsub (unsteady) | Number of iterations and the last residual / number of substeps |
| H_bc, T_bc, dir_bc | Offshore waves at that time |
| in, out | Inflow from and outflow to the boundaries (including the exchange through lateral Neumann sides; excluding what reflecting sides return) |
| absorbed | Energy lost towards land, dry and absorbing cells |
| breaking, friction | Dissipation by breaking and bottom friction |
| limit | Energy removed by the limit (H_rms ≤ γmax h for random waves, saturation for regular waves) |
| dry | Energy removed from cells whose depth fell to `wf_hmin` or less (amount, J) |
| trunc | Numerical truncation (the amount added by setting negative values to 0; normally 0 or of round-off size) |
| imbalance, storage | Residual of the budget, storage of the wave field (Σ E A) |
| blocked (`f_wf_current = 1`) | The part removed by blocking |
| reflected (when there is a reflecting side) | What the reflecting sides return. Reflection moves energy within the domain, so it does not enter the imbalance. The diagonal flux at a corner that crosses a reflecting side and a non-reflecting side is counted in out |

With `f_wf_current = 1` the ledger amounts are wave action × ω (the same as energy without a
current). The quasi-steady imbalance is the rate of change of storage in the last iteration and
approaches 0 as `wf_tol` is reduced. The unsteady imbalance is (change of storage) −
(net input) and is of round-off size. A large value indicates a defect; please report it.

## Scope and restrictions on combinations

### Representing waves and the domain

- **Phase-averaged with one representative period.** Diffraction, frequency spreading, wind
  growth and nonlinear wave–wave interactions are not treated. The smearing of shadow edges is
  numerical diffusion, not diffraction. Reflection is limited to full reflection at the
  reflecting outer sides; structures and the edge of land absorb waves.
- **Unidirectional waves with zero spreading (including regular waves) refract more slowly
  than Snell's law** (with N_θ = 40 and 20° incidence the direction at the breaker point is
  about 1.5° too large). The alongshore radiation stress S_xy is sensitive to the direction,
  so a false alongshore force appears offshore of the surf zone (about 5% of the force in
  the surf zone; about 1% with a spreading of 20°). Its size varies with the waves: in an example
  with regular waves in a basin it is 11 % with 40 bins and 2 % with 240 bins
  ([examples/longshore_lab](../../../examples/longshore_lab/en/README.md)). To look at longshore
  currents, give a directional spreading or increase the number of bins.
- **Sea-mask cells (sw) are outside the wave domain.** Represent the offshore by ordinary
  cells with sea-bed topography and place the incident boundary on the outer sides.
- Cells with a building porosity gv < 1 and sub-grid channel width / cross-section cells
  absorb waves.
- **A lateral Neumann side** treats the same coast as continuing outside. If the topography
  changes alongshore near a side, or a structure touches a side, keep the area of interest
  well away from the sides ([lateral boundaries](#lateral-boundaries-f_bc--3)). In runs where
  differences along the shore grow on the way, use periodic sides
  ([periodic lateral sides](#making-the-lateral-sides-periodic-f_bc--4)).

### Waves and flow

- **Lateral mixing by breaking waves (eddy viscosity) is not included by default.** By
  default the distribution of the longshore current is thought to be smoothed by the numerical
  lateral mixing of the advection through the ENC diagonal faces (the current at the outer edge
  where breaking begins is stronger than in the closed form; test/wfcurrent does not isolate the
  cause). Wave-induced mixing can be added with `wf_break_visc` (&list_enc; of the Battjes 1975
  type; [horizontal mixing by wave breaking](#horizontal-mixing-by-wave-breaking-wf_break_visc-of-list_enc)).
  The strength M of the mixing is a calibration quantity.
- **A longshore current along a uniform slope comes out weaker with the default opening
  redistribution `f_opening_dynamic = 3`** (on the beach of test/wfcurrent it differs from the
  closed form by 6.3 to 7.7 %, within 1 % with 2; the longshore transport of test/wfsed is about
  3 % smaller than with 2). It is a bias of the friction of diagonal openings, and its cause and a
  remedy are unresolved ([known biases of the passage-width adjustment](passage_width.md#7-limits-and-known-biases-of-the-adjustment)).
  The beach of test/wfcurrent, examples/delta and examples/longshore_lab set 2 explicitly.
- **The longshore current seaward of the surf zone can come out too strong and too wide**: when an
  experiment with irregular waves in a large basin is computed as an endless beach, the maximum
  velocity is 1.03 times the measured one but lies 2 m farther offshore, and at the outer edge of
  the surf zone the velocity is 2.4 times the measured one. When the end walls, the baffles
  between the wavemakers and the pumps of the basin are included, the velocity there is almost the
  same as measured, but the pumped flow sets it, so this does not show that the longshore current
  obtained from the waves is right ([examples/longshore_lab](../../../examples/longshore_lab/en/README.md)).
- **Blocked waves are only removed as wave action**; reflection at the blocking point
  (conversion to short waves) is not represented. With one representative period, blocking
  happens to all the energy at once (real waves are blocked from the short components of the
  spectrum). Breaking by the steepening before the blocking point is represented.
- Even when the current changes in time, the angular frequency ω of the offshore waves is kept
  constant (the change of ω by the time variation of the current is not included).
- **At abrupt changes of the current** (near sources, at the edges of jets), unidirectional
  waves spread by a few % into the neighbouring bins through refraction by the current
  (numerical diffusion of the first-order upwind scheme in direction space; it decreases with
  the square of the bin width).
- **Represent side walls and lines of symmetry for the waves by reflecting sides (3).** With a
  lateral Neumann side, waves heading for the side (including those refracted by the current)
  leave the domain, and the wave height and the force near a line of symmetry come out too small
  (up to 15 % lower wave height over the symmetric bathymetry of test/wfreflect).
- **A wall of the flow is not a mirror line.** Over a symmetric bathymetry, the half domain whose
  line of symmetry is a wall for the flow and a reflecting side for the waves reproduces the wave
  field of the north half of the whole domain, but after 600 s of coupling with the flow its
  velocity differs from the whole by 11–19 % rms (19–32 % even with the wave force frozen at the
  start; test/wfreflect. Probably because the ENC wall closes the diagonal edges that cross the
  line). Solve runs coupled with the flow on the whole domain, or estimate the difference of the
  half domain before using it (the comparisons with a domain three times as wide alongshore in
  [examples/rip_current](../../../examples/rip_current/en/README.md) and with the full width of the
  basin in [examples/rip_current_lab](../../../examples/rip_current_lab/en/README.md)).

### Waves and sediment

- **By default the stirring is by the orbital velocity at the bed only** (pick-up by
  breaking-induced turbulence can be added with `f_wfsed_turb = 1`). There is no horizontal
  diffusion of suspended load. There is one representative grain size each for bed load and
  suspended load.
- **Transport in the swash zone is by empirical formulas.** The phase-averaged waves stop before
  the shoreline, so transport in the swash zone is added with `f_wfswash = 1`
  ([swash-zone transport](#swash-zone-transport-f_wfswash)). By default (0) there is no process
  that piles up the sand of the shallows above the shoreline, so sand stays in the shallows and
  hardly becomes land. Dune slumping is the angle-of-repose collapse `f_repose`.
- **The balance that decides between beach erosion and recovery is sensitive to the coefficients
  f_Sk and f_As** (calibration quantities). The parameterization of wave skewness and asymmetry
  behind the onshore velocity (Ruessink et al. 2012) is based on field observations on beaches with
  bed slopes milder than 1/30, and its use on steeper beds is not advised. It may underestimate the
  skewness for swell that is narrow in direction.
- **When only a cross-shore profile is computed, make it one cell wide.** With a width of several
  cells along the shore, small differences between neighbouring cells grow along the shore. If the
  lateral sides of the flow are lateral Neumann, water can keep entering through them once the bed and
  the flow differ between the rows, raise the level and stop the run (in a trial calculation with a
  width of 4 cells, a storm with waves 3 m high and bumps of ±5 cm on the initial bed, the level rose
  by 18 m and the run stopped after a little more than 3 hours;
  [primer](coastal_sediment.md#encflow)). With walls on the lateral sides the run goes on, but in a
  strong storm too much sand is removed. When the strip has to be wider, make the north and south
  sides periodic ([periodic lateral sides](#making-the-lateral-sides-periodic-f_bc--4)).
- **The suspended sediment leaving a very shallow cell is limited to what the cell holds.** Suspended
  sediment is carried by the Eulerian mean velocity, so where a shallow cell touches a deep one,
  sediment can leave the shallow cell against the direction of the water, and in one step more than
  the cell holds (for example when collapsed sand suddenly makes the water's edge shallow). When it
  would exceed that amount, it is reduced to it. The total does not change
  ([explanation](wavefield_models.md#84-form-of-the-suspended-and-bed-load-transport) §8.4). The
  number of reductions is in the message `… was limited to what the cell holds in N cell-steps` at
  the end. The volume concentration of suspended sediment also tends to be high in such cells, and
  when it exceeds 0.1 that count is reported too. The formulas for suspended sediment assume a thin
  concentration, so in runs with large counts pillars of sand one cell wide and deep holes can form at
  the water's edge. Do not read the bed around those cells
  ([dense suspended sediment](sediment.md#dense-suspended-sediment-susp_cmax)).

### Settings that cannot be combined

The following combinations stop the run at the start.

- The STG grid or nesting.
- The longshore transport of fn_wave (CERC type) with the wave-driven flow (`wf_flow` ≥ 1) or with
  the action on sediment (`f_wfsed`), so that the same transport is not counted twice.
- The action on sediment (`f_wfsed`) with debris flow, bedrock incision, mixed grain sizes, the
  resistance partition `f_taupart = 2`, `fluv_stepcap = 1` or `fluv_route = 1`
  ([action on sediment](#action-on-sediment-f_wfsed)).
- The swash-zone transport (`f_wfswash`) with bedrock incision or mixed grain sizes.
- A periodic side (`wf_bc_side` = 4) on only one of the north and south sides, or without periodic
  sides of the flow (`f_bc_n = f_bc_s = 4`). It cannot be used on the west and east sides.

### Cost and convergence of the iteration

- The model holds N_θ planes, and one update is N_θ scalar transports plus a tridiagonal solve
  per cell. One quasi-steady solution takes a few hundred iterations (367 iterations, about 2 s
  for 100 × 100 cells and 40 bins with `wf_tol` = 1e-6, 1/100 of the default, and 4 threads).
  Solving every step in the unsteady mode can be heavier than the shallow water flow itself.
- **With the change of waves by currents (`f_wf_current = 1`), computing waves on an opposing
  current for a long time can make the quasi-steady iteration diverge** (the wave height sticks to
  the breaking limit; the cause has not been investigated; [cost and convergence](#cost-and-convergence)).

## Tests and examples

- [test/wfshoal](../../../test/wfshoal/en/README.md): shoaling, refraction and breaking on a
  beach profile, arrival of the front in the unsteady mode and closure of the ledger (compared
  with linear theory, Snell's law and independently written dissipation formulas).
- [test/wfshadow](../../../test/wfshadow/en/README.md): shadows of a breakwater and of an
  enclosure of diagonal walls.
- [test/wfreflect](../../../test/wfreflect/en/README.md): reflecting sides (agreement with a sweep
  solution and the analytical solution of a vertical wall, no energy lost by reflection, agreement
  of half of a symmetric domain with the whole, the difference when coupled with the flow).
- [test/wfcurrent](../../../test/wfcurrent/en/README.md): action on the flow (setup, longshore
  current, return flow, roller, horizontal mixing by wave breaking, lateral Neumann sides).
- [test/wfdoppler](../../../test/wfdoppler/en/README.md): change of waves by currents (opposing
  and following currents, blocking, river-mouth jet).
- [test/wfsed](../../../test/wfsed/en/README.md): action on sediment (stirring, longshore
  transport compared with CERC, beach erosion and recovery, conservation of sediment, stirring by
  breaking turbulence).
- [test/periodic](../../../test/periodic/en/README.md): periodic sides (the longshore current of oblique
  waves and the movement of the sand do not depend on the place of the seam; a uniform coast agrees
  with the run with lateral Neumann sides).
- [test/wfswash](../../../test/wfswash/en/README.md): swash-zone transport (agreement with the
  formulas, equilibrium slope, runup limit, in front of a cliff).
- [examples/delta](../../../examples/delta/en/README.md): a river delta exposed to waves, whose
  landform develops with longshore transport and swash-zone transport (wfsed).
- [examples/rip_current](../../../examples/rip_current/en/README.md): rip currents in a channel cut
  through a longshore bar and in the embayment of a wavy shoreline, compared between one-way and
  two-way wave–current coupling.
- [examples/rip_current_lab](../../../examples/rip_current_lab/en/README.md): basin experiments on a
  barred beach with rip channels (Haller et al. 2002) computed with regular waves; the rip speed,
  wave height, mean water level, flux and longshore velocity are compared with the measurements.
- [examples/longshore_lab](../../../examples/longshore_lab/en/README.md): large-basin experiments on the
  longshore current driven by oblique waves (Hamilton and Ebersole 2001), computed both as an endless
  beach and as the whole basin whose pumps recirculate the flow; the longshore current, wave height
  and mean water level are compared with the measurements.
- [examples/estuary_compound](../../../examples/estuary_compound/en/README.md): a flood, a storm surge
  and high waves overlapped at one river mouth: waves against the flow of the flood, waves entering a
  river deepened by the surge, the rise of the water level at the mouth, and the swaying caused by the
  interval at which the waves are solved again.
- Format examples: [examples/List_samples/en/list_wavefield.txt](../../../examples/List_samples/en/list_wavefield.txt)
- For test/wfshoal, wfshadow, wfreflect, wfcurrent, wfdoppler and wfsed, the CI (nightly) checks that the
  results with MPI np = 1, 2 and 4 are bit-identical to the serial reference. test/wfswash only
  checks agreement with MPI np = 1 (np ≤ 4). Among the examples, the whole-basin computation of
  longshore_lab (its first 60 s) and the computation of estuary_compound on a 20 m grid (its first
  5 minutes) were confirmed to be byte-identical to the serial run with np = 2 and 4; the MPI results of
  the others (delta, rip_current, rip_current_lab) are not checked.
  The details of what each case checks are in the
  [explanation](wavefield_models.md#11-verification-cases).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Coastal wave field explained](wavefield_models.md#references).
