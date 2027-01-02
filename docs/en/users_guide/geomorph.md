# Sediment and Landform Change (&list_geomorph)

> English mirror of docs/users_guide/geomorph.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Handles sediment transport and terrain evolution. Enable it with `fn_geomorph`
and select processes in `&list_geomorph`. **Compatible processes can be
superposed**, but suspended sediment (`f_suspend`) and debris flow (`f_debris`)
cannot be combined. Terrain and soil updates feed back into the flow; different
processes change different state variables.
The equations, the basis of the defaults and the references are in two
supplements: [Sediment transport, hillslope and long-term processes](sediment.md)
(creep, bedload, suspended load, hillslope erosion, dry-slope erosion, rockfall and talus,
longshore transport, weathering/uplift, bedrock incision, dissolution, MORFAC) and
[Debris flow, slope failure and moving bed layer](massflow.md) (resistance
laws, erosion/deposition laws, triggering, bed layer). Setups by phenomenon (tsunami deposits, river-mouth deltas, volcanic
flows, lahars, snow avalanches, sabo facilities, natural dams) are on the [applications page](geomorph_applications.md).

If sediment computations are new to you, first read [A guide map to sediment and landform change](geomorph_guide.md)
(primer). Its tables lead from the phenomenon you want to see to the processes to use. Five primers explain from the
beginning how the phenomena work: [River sediment and bed change](river_sediment.md), [Bars, meanders, banks and
levees](river_banks.md), [Slope failures and debris flows](debris_flow.md), [Sediment on coasts and at river
mouths](coastal_sediment.md) and [Erosion of slopes and landforms over long times](landscape.md).

**Contents**

- [Run control (common to all processes)](#run-control-common-to-all-processes)
- [Representing the sea and where sediment goes (common to all processes)](#representing-the-sea-and-where-sediment-goes-common-to-all-processes)
- [Hillslope creep (f_creep)](#hillslope-creep-f_creep)
- [Bedload (f_fluvial)](#bedload-f_fluvial)
- [Suspended sediment (f_suspend)](#suspended-sediment-f_suspend)
- [Hillslope erosion (f_wash)](#hillslope-erosion-f_wash)
- [Dry-slope erosion (f_splash)](#dry-slope-erosion-f_splash)
- [Debris flow / landslide (f_debris / fn_dbinit / f_slide)](#debris-flow--landslide-f_debris--fn_dbinit--f_slide)
- [Rockfall and talus (f_rockfall)](#rockfall-and-talus-f_rockfall)
- [Moving bed layer / landslide tsunami (f_bedslide)](#moving-bed-layer--landslide-tsunami-f_bedslide)
- [Wave-driven longshore transport (fn_wave)](#wave-driven-longshore-transport-fn_wave)
- [Stirring and transport by the coastal wave field (f_wfsed)](#stirring-and-transport-by-the-coastal-wave-field-f_wfsed)
- [Long-term landform evolution (f_wthr / f_uplift)](#long-term-landform-evolution-f_wthr--f_uplift)
- [Bedrock incision by flowing water (f_rockinc)](#bedrock-incision-by-flowing-water-f_rockinc)
- [Limestone dissolution (f_dissol)](#limestone-dissolution-f_dissol)
- [Output and monitoring](#output-and-monitoring)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

| Process | Flag | Content |
|---|---|---|
| Hillslope creep | f_creep | Linear diffusion of elevation z; by default soil depth sd is not updated (creep_hstar > 0 gives depth-dependent creep that moves only the soil layer) |
| Bedload | f_fluvial | Erosion and deposition from sediment-flux balance (Exner equation) |
| Suspended sediment | f_suspend | Advection of sediment column hs and bed exchange (entrainment / settling) |
| Hillslope erosion | f_wash | Rain / sheet erosion in wet, non-channel cells (requires f_suspend) |
| Dry-slope erosion | f_splash | Rain / subgrid-rill erosion in dry, non-channel cells; sediment leaves the system |
| Debris flow / landslide | f_debris / f_slide | Water-sediment mixture; selectable exchange and resistance laws, slope stability test |
| Moving bed layer | f_bedslide | Layer hb moves within the terrain and soil, displacing the water surface |
| Bedrock weathering / uplift | f_wthr / f_uplift | Weathering increases sd; uplift / subsidence shifts z |
| Bedrock incision by flowing water | f_rockinc | Plucking by the flow and abrasion by the transported gravel lower the bedrock surface z − sd. The plucked rock is added to the mobile layer sd (z unchanged) and the abraded fines leave the system. The mobile layer shields the bed (cover), and the outflow of bedload is multiplied by an availability factor (requires f_fluvial). In debris-flow runs (f_debris) it becomes rock erosion by debris flows (rock_kdb) |
| Limestone dissolution | f_dissol | Lowers z in proportion to the recharge (no sediment enters the flow; insoluble residue can stay in the soil sd); a sink-inflow term for dolines |
| Rockfall and talus | f_rockfall | Collapse of free faces (cliffs) that exceed a critical height, and the talus (thickness ht) of the fallen debris. The talus spreads at its repose angle and suppresses dry-slope erosion |

![Geomorphic processes, sediment pathways and state updates](../../figs/geomorph_processes_en.svg)

The figure places the processes on a conceptual hillslope-to-channel-to-water
cross-section: 1 dry-slope erosion, 2 wet-slope erosion, 3 creep, 4 bedload,
5 suspended sediment, 6 debris flow / slope failure, 7 moving bed layer,
8 weathering, and 9 uplift / subsidence. The numbers are not execution order.
Positions, shapes and thicknesses are illustrative, not computed results or an
all-process configuration. E denotes entrainment and D settling. The water body
represents ordinary cells with bathymetry and an initial water level, not the
sea mask. Bedload and suspended-sediment computation are not restricted to
channel cells.

| Quantity in the figure | Meaning |
|---|---|
| z | Computational elevation of the ground / bed |
| sd / z − sd | Erodible soil depth / elevation of the soil base (bedrock top) |
| h / dd | Water depth / threshold depth; h ≤ dd defines a dry cell |
| hs | Solid sediment volume expressed as a column depth. A dilute scalar in suspended-sediment mode; h + hs is the flow depth in debris-flow mode |
| hb | Bulk depth of the moving layer, pores included. Part of sd with its top at z, not extra thickness above z |

`f_wash` requires `f_suspend`. Both `f_slide = 1` (judge + mobilize) and
`f_slide = 2` (judge only), as well as the prescribed collapse-depth map
`fn_dbinit`, require `f_debris`. Judge-only mode does not automatically disable
other debris-flow processes. Debris flow and the moving bed layer require
`morfac = 1`. `sd = 0` limits soil erosion / mobilization; it does not freeze
`z` against the default creep or uplift (depth-dependent creep `creep_hstar > 0`
carries nothing out of cells with `sd = 0`), and weathering can continue to
produce soil.
Sea-mask cells (`sw > 0`) receive no landform updates ([representing the sea and where sediment
goes](#representing-the-sea-and-where-sediment-goes-common-to-all-processes)).

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just the outputs that concern it.

## Run control (common to all processes)

| Parameter | Default | Meaning |
|---|---|---|
| dt_geomorph | 0 | Requested landform-update interval (s). A positive value is rounded to `n = NINT(dt_geomorph / dt)` steps; the actual interval is `dtw = n × dt`. 0: every step (`n = 1`) |
| morfac | 1.0 | Positive morphological acceleration factor. Landform processes use the effective time step `dts = dtw × morfac`. Hydraulic and forcing clocks are unchanged. See below for process-specific use and coupling restrictions |

![Landform update timing, where acceleration applies, and elapsed-time conversion](../../figs/geomorph_morfac_en.svg)

Panel (a) illustrates a fresh run. With `dt = 10 s` and `dt_geomorph = 26 s`,
`n = NINT(2.6) = 3`, so landform updates occur every 30 seconds. `NINT` rounds
to the nearest integer, with positive half-ties rounded up. A rounded `n` of
zero or less is rejected. Updates occur at step numbers divisible by `n`;
there is no update at the initial state. Restarted runs retain this cadence
based on the saved step number.

With `morfac = 4`, panel (b) uses an effective time step `dts = 120 s` per
update. Bedload `f_fluvial`, creep `f_creep`, dry-slope erosion `f_splash`,
weathering `f_wthr` and uplift `f_uplift` evaluate their processes using `dts`.
Uniform uplift alone gives `Δz = U × dts`, where `U` is the uplift rate
converted to m/s. Weathering increases soil depth `sd` without changing
elevation `z`. Sediment supply, erosion limits and nonlinear updates mean
that this is not a universal multiplication of the final computed `Δz` by `morfac`.

Suspended sediment `f_suspend` and hillslope erosion `f_wash` also run at
these landform-update times, but evaluate exchange with water-column `hs`
using unscaled `dtw` and multiply the corresponding bed change by `morfac`.
The available-soil constraint also accounts for `morfac`. Advection of `hs`
advances on hydraulic time steps, so `morfac > 1` approximates water-column
and bed evolution on different time scales.

In panel (c), the hydraulic duration from `t0 = 3600 s` to `tt = 3720 s` is
120 seconds; four landform updates represent `4 × 120 = 480 s` (8 minutes).
`tt` is the end time, not the run duration. For `Nupdate` landform updates,
the accumulated landform time is `Nupdate × dts` seconds, or
`Nupdate × dts / (365.25 × 86400)` years. For a fresh run with complete update
intervals, `Nupdate × dts = (tt − t0) × morfac`. If a partial interval remains
at the end, count the actual updates instead of using this equality.

`morfac > 1` approximates long-term landform change using a shorter hydraulic
run. Rainfall and boundary-condition clocks are not rescaled, so their
history over the accelerated period is not reproduced. The update interval
and acceleration factor must also satisfy process stability limits.
For example, explicit creep on square cells requires `dts ≤ 0.3 dx²/creep_d` with the
default 9-point stencil (`creep_diagratio = 1/3`) and
`creep_d × dts × (1/dx² + 1/dy²) ≤ 0.5` (= `dts ≤ 0.25 dx²/creep_d`) with the 5-point stencil
(`creep_diagratio = 0`); a setting beyond the limit stops at start-up, and the limit is printed as
"creep stability dt limit".

**The landform also advances `morfac` times faster while the flow is still settling at the start of a run.** When the velocity
starts from 0, flows that are faster or shallower than the real ones move the bed while the flow accelerates, and the change may
stay to the end. In trial runs of a steep straight channel (slope 1/143, `morfac = 20`), the bed at the free-outflow edge fell by
1 mm (2 cm with `fluv_route = 0`) in about the first 5 minutes and stayed there after 20 hours of landform time. When the run
started from the settled flow, the bed did not move ([test/fluvroute](../../../test/fluvroute/en/README.md)). If this matters, let the
flow settle with the same settings and a tiny `morfac` (such as 1e-9), save the final state (`f_state_save = 1`), and start from it
with `f_state_restore = 2` ([interruption and restart](restart.md#using-as-an-initial-condition-f_state_restore--2)).

Event processes and coupled modules have the following restrictions.

- Debris flow `f_debris` and the moving bed layer `f_bedslide` require `morfac = 1`.
- Combining landform change with driftwood or building debris also requires `morfac = 1`.
- Lava flow rejects a landform `morfac > 1`.
- When glacier and landform modules are combined, glacier `gl_morfac` must equal landform `morfac`.

The figure values illustrate the update procedure; they are neither recommended
settings nor solver output.

**Policy on parameter defaults** - the material and calibration values of
every process have safe defaults that make it "just run". The minimal input is the process
switch (f_xxx = 1), the thickness of erodible soil (`sd0` or `fn_sd`; not needed for linear creep
and uplift alone) and a few calibration values that have no standard value in the literature and
therefore no default (marked "required" in the tables of each section). Values adopted
while unspecified are printed at startup with a **(default)** mark,
such as `geomorph: db_phi = 35.0000 deg (default)`, so they cannot go
unnoticed. Always review them against your case (guides by type of
phenomenon are in "[Recommended values by pattern](#recommended-values-by-pattern)"
at the end of this chapter). The rationale is in
[parameters and the basis of their defaults](sediment.md#8-parameters-and-the-basis-of-their-defaults) of the
explanation and in [the same section of the explanation of debris flows, landslides and the moving bed
layer](massflow.md#6-parameters-and-the-basis-of-their-defaults).

The evolving terrain can be output as `Z0001...` with `f_out_z = 1`
([the input/output chapter](io.md)). The probe CSV has columns for
suspended sediment hs and soil depth sd
([the measurement chapter](record.md)).

## Representing the sea and where sediment goes (common to all processes)

A sea or lake is represented either by ordinary cells given the sea-bottom or lake-bottom topography and an
initial water level (ordinary cells + an initial water level) or by sea-mask (`fn_sw`) cells. With ordinary
cells + an initial water level, every process also works in the submerged cells. Sea-mask cells receive no
landform updates and behave as the following boundary for sediment.

- **Suspended sediment** leaving into a sea cell is treated as lost from the system (a perfect sink; inflow from
  the sea to the land is always clear water).
- **Bedload** does not cross an edge bordering a sea cell (a wall; sand piles up artificially along the seaward
  front).
- The solid fraction hs and the water of **debris flows**, and driftwood and building debris, also disappear
  outside the system once they leave into a sea cell (the same scalar transport as suspended sediment). The
  bed-slope computation treats the seaward neighbourhood as slope 0, so a debris flow does not accelerate by
  plunging into the sea at the coast.
- **Rockfall** from a cliff facing sea cells falls into them, and the fallen volume leaves the system (the sea
  cell's z does not change; [rockfall and talus](#rockfall-and-talus-f_rockfall)).

![Representing the sea and where sediment goes: ordinary cells + initial level versus the sea mask](../../figs/geomorph_sea_en.svg)

Panel (a) represents the sea as ordinary cells with an initial water level, where every process also acts in submerged cells. Panel (b) summarizes, path by path, what happens to sediment on reaching sea-mask cells. The sections are illustrative.

To solve the plunge into the sea and the response of the water surface (tsunami), represent the sea as ordinary
cells + an initial water level and hand over to the moving bed layer in the standing water (bs_hplunge of the
[moving bed layer](#moving-bed-layer--landslide-tsunami-f_bedslide)). Wherever you want deposition on the sea
bottom or seaward landform change to be solved (formation of a river-mouth terrace,
[tsunami deposits](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone)),
also represent that area as ordinary cells + an initial water level, and if you use a sea mask, place it offshore
of the area of interest. How wave-driven longshore transport treats the sea mask is in
[that section](#wave-driven-longshore-transport-fn_wave).

## Hillslope creep (f_creep)

How it works: [primer](landscape.md#creep). Equations and basis of the defaults: [supplement](sediment.md#2-hillslope-creep-f_creep).

| Parameter | Default | Meaning |
|---|---|---|
| creep_d | 1.6e-10 (= 0.005 m²/yr) | Creep diffusion coefficient (m²/s). Literature range 0.001-0.05 m²/yr. A geomorphic-time quantity, so interpret it together with morfac |
| creep_hstar | 0 | Soil decay depth H_c of depth-dependent creep (m). 0 = linear diffusion of z. > 0 multiplies the flux by 1 − exp(−sd/H_c) of the supplying (higher) cell and moves only the soil layer (z and sd updated together) |
| creep_diagratio | 1/3 | Diagonal share d. The default 1/3 is the 8-neighbour 9-point stencil whose leading discretisation error is independent of the grid direction (isotropic). 0 = the 4-neighbour 5-point Laplacian. Diagonal shares blocked by walls (outside the domain, sea cells) are reassigned to the axis edges. §2 of the explanation and [test/stencil9](../../../test/stencil9/en/README.md) |

The minimal input to "just smooth the slopes" is `f_creep = 1` alone (no
soil depth needed; add morfac to see changes over years to millennia).

By default (`creep_hstar = 0`) the implementation updates only `z`, leaving
`sd` unchanged. Creep therefore acts even at `sd = 0` and shifts the soil base
`z − sd`. This is a terrain diffusion approximation, not transport of a finite
soil layer.

With `creep_hstar = H_c > 0` it becomes depth-dependent creep and only the soil
layer moves. The flux is q = −D (1 − e^{−H/H_c}) ∇z (H is the soil depth sd of
the supplying, i.e. higher, cell): the same linear diffusion as with `creep_hstar = 0` under a
thick soil (sd ≫ H_c), slower under a thin soil, and nothing is carried out of
bare rock (sd = 0). z and sd move by the same amount, so the bedrock surface
`z − sd` does not change. The same supply limiter as for bedload applies (a
cell never gives more than its soil depth in one update); the number of times
it fires is counted, together with that of bedload, in the warning "fluvial
supply limiter" at the end of the run. Soil depth (`sd0` or `fn_sd`) is
required; give bare rock as a zero soil-depth file. The stability condition is
the same as with `creep_hstar = 0` (the effective diffusion coefficient does not exceed
`creep_d`). Combined with soil production `f_wthr`, the soil made by weathering
is carried down the slopes into the valleys (hillslope supply to mountain
streams; docs/mountain_stream_plan.md §5, in Japanese). In the steady state
under uplift U, the soil depth is H_ss = sd* ln(W0/U) and the cross-slope
curvature of the hillslope is −U/D_eff (D_eff = D (1 − e^{−H_ss/H_c})); C2 of
[test/hillsoil](../../../test/hillsoil/en/README.md) checks this.

![Equations of hillslope creep and soil production: depth-dependent factor, steady soil depth, explicit stability](../../figs/geomorph_creep_en.svg)

Panel (a) is the factor of depth-dependent creep: with soil three times H_c deep it is almost the linear diffusion, thinner soil moves more slowly, and nothing moves from bare rock. Panel (b) balances soil production against uplift; the crossing is the steady soil depth H_ss = H* ln(W0/U) (no steady soil depth exists when the uplift is at least the bare-rock production W0). Panel (c) is the upper limit of dts from the explicit stability condition; halving the grid spacing gives a quarter of the limit. The curves are the equations for illustrative values, not computed results.

**Outputs for this section**: landform change in `Z0001...` (`f_out_z=1`). With depth-dependent creep (`creep_hstar > 0`) the soil depth `Sd0001...` changes too. The process is slow, so match the morphological acceleration morfac with `dt_file` ([Output and monitoring](#output-and-monitoring)).

## Bedload (f_fluvial)

How it works: [primer](river_sediment.md). Transport formulas, Exner equation and clamps: [supplement](sediment.md#3-bedload-f_fluvial).

Riverbed erosion and deposition by a bedload transport formula.

### Transport formula and bed update

| Parameter | Default | Meaning |
|---|---|---|
| f_qbform | 1 | Bedload formula. 1: Ashida-Michiue, 2: MPM |
| fluv_d50 | 0.01 | Representative grain size (m). The default is a middle value for sand-gravel beds (sand bed 0.0005 to mountain gravel bed 0.05) |
| fluv_tausc | 0.05 | Critical dimensionless shear stress tau*c |
| fluv_porosity | 0.4 | Riverbed porosity |
| fluv_sgrav | 1.65 | Submerged specific gravity of sediment grains |
| fluv_dzmax | 0.05 | Upper limit of bed change per edge and update (m) (stabilization; the change of a cell is the sum over several edges) |
| fluv_bcfeed | 0 | Sediment feed at open boundaries (inflow-segment faces included). 0: no feed at inflow, 1: capacity feed = the supply through the inflow face equals the net outflow of the inflow cell times fluv_bcfeed_fac (factor 1 fixes the bed of the inlet; outflow is always at transport capacity, except that nothing flows out through the faces of an inflow segment) |
| fluv_bcfeed_fac | 1.0 | Factor of the capacity feed. 0 = no feed, 1 = fixed inlet. Values between reduce the inlet degradation but not proportionally (give a partial supply with inflow_qb) |
| fluv_diagratio | 2/(2+sqrt(2)) | Diagonal share of the geometric pass widths (used with `fluv_route = 0` and for the direction corrections of 1; normally no need to change) |
| fluv_route | −1 (automatic) | Distribution of the bed load over the 8 directions. 1: along the water edge fluxes of the shallow-water solver. 0: geometric pass widths (fluv_diagratio). −1: automatic (1; 0 only with the wave-driven bed load f_wfsed = 1). Use 1 together with fluv_slope = 1 (see the text below) |
| fluv_stepcap | 0 | Cap of the shear on climbing steps. 1: on edges where the flow climbs a step higher than half the depth of the supplying cell, the edge shear is capped at the value from the supplying cell's own velocity and depth (the threshold 0.5 is ENCflow's own choice; see the text below) |

The minimal input to "just move the bed" is `f_fluvial = 1` plus the
thickness of the erodible soil `sd0` (&list_geoinfo). The grain size is
the default 1 cm (the adopted value is printed at run time; guides for
sand and gravel beds are in the recommendations at the end).

Combined with the subgrid channel width (fn_width), bedload
concentrates in the channel width and changes the riverbed there
([the channel chapter](channel.md)). Bed load is never carried onto a neighbouring cell whose
ground is above the water surface (a bank face), and a dry cell never supplies bed load (§84.2).

**Distribution of the bed load over the 8 directions (fluv_route).** There are two ways to distribute the bed load over
the edges in the 8 directions. The default (−1 = automatic) is 1, which follows the water discharge. The wave-driven bed load
(`f_wfsed = 1`) does not follow the water discharge, so 0 is used only in that case. The run prints which one it uses at the start.

- **1 (default)**: distributes the advective part along the water edge fluxes of the shallow-water solver (q_b/q_w × the edge
  discharge, q_w = the mean of the sizes of the discharge per unit width of the cells on the two sides), and only the
  bed-slope and secondary-flow direction terms on the geometric pass widths. It nearly keeps the shape of the cross-section of
  a straight river, and the checkerboard oscillation of steep rivers hardly grows away from the inlet and the outlet (both occur
  with 0, below; [test/fluvroute](../../../test/fluvroute/en/README.md)). Where the depth changes along the flow, it carries the
  same amount of sand as 0 (in a channel that has a step from a depth of 1.7 m to 5.7 m, the sand that reached the bed below the
  step differed by less than 1 %). It also keeps sand from reaching the shallow bank at the edge of a channel without the water
  and building the bank up to the surface ([cap on the edge depth](dry_head_cap.md#4-limits-of-3) §4, "Edges of a channel where
  sand is deposited").
  - **Use it together with the bed-slope term (`fluv_slope = 1`).** The default of this term is 0 (none). Without the term, a
    sand front that advances into deep water (such as the brink of a delta) advances unevenly from row to row. In the channel
    with the step (90 m wide, 5 m grid), the position of the front differed between the rows by 47 m without the term (4 m with
    0), and by 4 m or less for both with the term. A straight channel one cell wide, where no sand moves sideways, does not need it.
  - The bed near a free-outflow edge is scoured and falls in a gentle river, and rises where a steep river leaves obliquely.
    Keep the reach of interest away from the edge ([details §3](sediment.md#bed-update-exner-equation)).
  - In a river oblique to the grid, sand is redistributed sideways in the rows at the staircase banks. In a trial with the
    straight river below placed obliquely to the grid, the redistribution was 1–3 cm in 1 hour (50–60 % of that with 0).
  - When `fluv_route = 1` is written in a run with `f_wfsed = 1`, the run stops at the start.
- **0**: projects the direction of the cell velocity on each edge and multiplies by the geometric pass width
  (`fluv_diagratio`). It does not look at which edges the water actually passes.
  - **Where the depth varies across the flow, sand drifts toward the deep side.** This happens even where the flow does
    not bend, because the direction of the cell velocity is tilted toward the deep side of the direction of the discharge
    ([ENC grid §4](encgrid.md#4-reconstruction-of-the-cell-velocity)). In a trial with a straight river along the grid
    (60 m wide, a parabolic section 2 m deep in the middle, slope 0.002, 5 m grid), the bed, whose cross-section should
    keep its shape, fell by 5–10 cm in the 2 rows next to the bank and rose by 2–4 cm in the middle part in 1 hour
    (without the bed-slope term; with 1, every row fell by 1.5 cm or less). On a 2.5 m grid the change in the middle part falls
    to 2 cm or less, but the 2 rows next to the bank still fall by 6–9 cm. The bias makes it harder for sand to spread out of
    the channel. The pair `f_hcap_upwind = 3` and `f_dry_head_cap = 5` in &list_enc reduces it to 40 %.
  - **In steep rivers a checkerboard oscillation with a two-cell period can grow.** The 8-direction flow can gather water
    into a diagonal chain of deep cells (cells of the same parity); the bed load is then sent through the axis edges to
    the shallow cells beside the chain, where it deposits, and the deep chain gets deeper. At Froude numbers of 0.7–0.9,
    where the inflow or the valley floor is uneven across the section, it grows from the inlet or on the top of a delta
    (it does not occur with 4-direction flow, `p_diagratio = 0`; §152.3).

In a uniform flow (depth and velocity the same everywhere) the two distributions are the same (when `fluv_diagratio` and
`p_diagratio` have the same default value).

**Cap of the shear on climbing steps (fluv_stepcap).** With `fluv_stepcap = 1`, on edges where the flow climbs a step higher than half the depth of the
supplying cell (such as a deep pool in front of the crest of a dam or weir), the edge shear is
capped at the value from the supplying cell's own velocity and depth (§152.2). By default (0) the edge shear stays the two-cell
average, and gravel climbs the step face from a deep pool in front of a dam crest represented by the
terrain. The cap also acts on thin flows climbing onto the edge of a deposit (such as debris-flow
deposits on steep slopes), so it is not the default. It cannot be combined with the wave-driven bed load
(`f_wfsed = 1`); the run stops at start-up.

**Outputs for this section**: bed change in `Z0001...` (`f_out_z=1`; Z − Z0000 is the scour/deposition thickness). How often the cap fluv_dzmax acted (edges × updates) is in the end warning "fluvial dzmax clip fired", how often the soil-depth supply limiter acted (cells × updates) in "fluvial supply limiter", and the volume lost at the bedrock floor (normally zero) in "bedrock floor clip" ([Output and monitoring](#output-and-monitoring)).

### Effective shear and resistance partition

| Parameter | Default | Meaning |
|---|---|---|
| fluv_taufac | 1.0 | Effective shear-stress ratio f_τ (the τ* passed to the transport formula = f_τ × τ* of the total resistance; a simple separation of form drag by dunes or vegetation. 1 = no separation) |
| sed_rn | 0 | Grain roughness n_s (Manning's law, m^(−1/3) s). The τ* of the sediment transport is evaluated with min(n, n_s) instead of the flow roughness n. 0 = not used (see the text below) |
| fn_vegturb | none | Map of the coefficient c_t of the shear that the turbulence in the wakes of tree stems adds to the sand (dimensionless, ≥ 0). c_t U² is added to the square of the shear velocity of bed load and of the entrainment of suspended sediment (see the text below) |
| f_taupart | 0 | Choice of the resistance partition of bed load. 1: flow resistance partitioning on steep gravel beds, 2: effective shear stress of Ashida and Michiue (1972) (see the text below) |
| fluv_d84 | 0.0 | D84 of the partitioning (m). 0 = 2.2 × fluv_d50 (with mixed grain sizes, from the exchange-layer composition of each cell) |
| taupart_e | 1.5 | Exponent e of the partitioning. **Literature value** (1.5 of Nitsche et al. 2011; Rickenmann & Recking 2011 give 1.33–2) |

- `f_taupart = 1` (Rickenmann & Recking 2011, Nitsche et al. 2011): multiplies the τ* passed to the transport
  formula by the relative-depth factor φ(h) = {1 + 6.76 (h/D84)^(−5/3)}^(−e/2) (panels (b) and (c) of the figure in
  [cross-sectional bed shape in bends](#cross-sectional-bed-shape-in-bends) below). It applies everywhere the
  bed-load capacity is used (including the toe of bank erosion and the capacity used for the abrasion of bedrock
  incision), not to the plucking stress τ_b of bedrock incision. The equations and their range are in the
  [explanation](sediment.md#resistance-partition-on-steep-gravel-beds-f_taupart--1).
- `f_taupart = 2` (eq. (11) of Ashida and Michiue 1972): τ* is unchanged and the bed-load capacity (single size
  and mixed sizes) is multiplied by (u*e/u*)³ (U/u*e = 6.0 + 5.75 log10{h/(d(1 + 2τ*))}; the two threshold factors
  keep the total τ*; capped at u*e = u*; d_m as d for mixed sizes). It does not apply to the bank-retreat law or to
  suspended load. It requires `f_qbform = 1`. The equations are in the
  [explanation](sediment.md#effective-shear-stress-f_taupart--2).
- `sed_rn`: for runs whose roughness varies in space (seabed, beach, farmland, woodland), to keep the resistance of
  vegetation and land use out of the shear stress on the sand. It applies everywhere the bed-load capacity is used and
  to the entrainment of [suspended sediment](#suspended-sediment-f_suspend); the resistance of the flow keeps n.
  Estimate the value from the grain size (about 0.012 for 0.2 mm). With a uniform roughness it is the same as
  `fluv_taufac` = (n_s/n)². The equation, a guide to the value and the limits are in the
  [explanation](sediment.md#grain-roughness-sed_rn); it is verified by [test/suspbeta](../../../test/suspbeta/en/README.md).
- `fn_vegturb`: for a sand bed among trees ([drag of trees and forests](geoinfo.md#drag-of-trees-and-forests)), to include
  the sand motion by the vortices behind the stems. With the drag of the trees alone, only the slower flow that keeps the
  sand in place is included, and a forest floor of bare sand is protected too much. The value follows from the number of
  trees, the stem diameter and the drag coefficient (0.004 for a diameter of 20 cm and 0.1 trees/m²). It needs bed load or
  suspended sediment and cannot be combined with `f_taupart = 2` or `f_wfsed` (the run stops at start-up). The equation, a
  guide to the value and the limits are in the
  [explanation](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb); it is verified by
  [test/vegturb](../../../test/vegturb/en/README.md).
- `f_taupart = 1` and `2` and `sed_rn` can be used only with `fluv_taufac = 1`, and not with each other.
  `f_taupart = 2` cannot be combined with the wave-driven bed load
  `f_wfsed` or with bedrock incision `f_rockinc` either (the run stops at start-up in each case).

### Cross-sectional bed shape in bends

How it works: [primer](river_banks.md#bend).

| Parameter | Default | Meaning |
|---|---|---|
| fluv_slope | 0 | Bed-slope correction of the bed-load direction. 1: Hasegawa type (q⃗ = q_b(t̂ − γ∇z), γ = √(τ*c/(μs μk τ*))) |
| fluv_mus / fluv_muk | 1.0 / 0.45 | Static and kinetic friction coefficients μs, μk. **Literature values** (Asahi et al. 2013[^asahi13] eq. (22), after Hasegawa 1984; Hasegawa 1989[^hasegawa89] uses μk = 0.7 as an estimate; the bedrock–alluvial model of Inoue et al. 2016 uses μs = μk = 0.7, whose product 0.49 gives nearly the same γ as the defaults). See the note below |
| f_secflow | 0 | Secondary-flow correction of the bed-load direction. 1: equilibrium type (near-bed transverse velocity ratio r = N* h κ, κ = streamline curvature of the velocity field) |
| sec_nstar | 7.0 | N*. **Literature value** (Engelund 1974[^engelund74]; Asahi et al. 2013 eq. (18). The de Vriend coefficient 2/κ²(1 − √g/(κC))[^struiksma85] is about 10 for C = 50). See the note below |
| sec_rmax | 1.0 | Upper bound of the absolute value of the transverse velocity ratio r (cuts the h/R proportionality in sharp bends; 1 = 45°) |
| sec_vmin | 0.01 | Minimum velocity (m/s) for evaluating the curvature |
| sec_sat | 0 | Saturation correction of the secondary flow in sharp bends. 1: multiply r by f(β) (Blanckaert and de Vriend 2010[^bdv10]; acts on both f_secflow and susp_secflow; needs f_secflow or susp_secflow). See the note below |

By default the bed load follows the depth-averaged flow direction, so bends do not scour the outer bank and
deposit on the inner bank. With `fluv_slope = 1` (bed-slope term: transport down the transverse slope) and
`f_secflow = 1` (equilibrium secondary-flow term: the near-bed flow points to the inside of the bend) a cross
section with a deep outer side and a shallow inner side forms in bends (use the two together; one alone does
not reach an equilibrium transverse slope). The equations are in the
[explanation](sediment.md#direction-of-transport-bend-correction). The defaults and sources of the
coefficients are in the table above; the adopted values are printed at start-up
([test/bendsed](../../../test/bendsed/en/README.md) verifies with these defaults).

r = N* h κ is a relation for gently curved flows; in sharp bends and eddies, where the ratio h/R of the depth to the
radius of curvature is large, it overestimates the secondary flow (the real secondary flow does not grow in proportion
to h/R but levels off: saturation of the secondary flow). `sec_rmax` only clips r. `sec_sat = 1` multiplies r by a
function f(β) of the bend parameter β = C_f^−0.275 (h/R)^1/2 (α_U + 1)^1/4 (C_f is the friction coefficient, α_U the
relative outward gradient of the speed). f is 0.94 at β = 0.5, 0.52 at 1 and 0.15 at 2. f(β) is our own fit to points
read off a figure in the literature, and the lag at the entrance and exit of a bend is not included. The equations and
limits are in the [explanation](sediment.md#direction-of-transport-bend-correction); it is verified by the sat
configuration of [test/secsusp](../../../test/secsusp/en/README.md) (through the secondary-flow transport of suspended
sediment).

![Behaviour of the bedload equations: transverse slope in bends, resistance partition on steep gravel beds](../../figs/geomorph_fluvial_en.svg)

Panel (a) plots the transverse slope r/γ at which the cross-channel bedload of the direction correction above (direction t̂ + r n̂ − γ∇z) vanishes in a uniform bend, against the ratio of depth to radius of curvature: the higher the Shields number (the smaller γ), the steeper the balancing slope (default μs, μk and N*; capped by sec_rmax). Transverse slopes beyond the dashed repose angle collapse if f_repose is used. Panel (b) is the factor φ of f_taupart = 1 in [effective shear and resistance partition](#effective-shear-and-resistance-partition) and (c) the resulting bedload capacity ratio: in flows as shallow as the gravel the capacity drops strongly. The curves are the equations for illustrative values; the actual bed shape results from the interaction with the flow.

### Bank retreat and collapse

How it works: [primer](river_banks.md#banks).

| Parameter | Default | Meaning |
|---|---|---|
| f_berode | 0 | Bank erosion. 1: a neighbouring cell whose ground is above the water surface of a wet cell (a bank face) retreats under the shear stress of the toe cell, and the eroded volume is moved to the toe (requires f_fluvial = 1) |
| berode_kb | (required) | Bank erodibility K_b (m/s). E_b = K_b (τ*/τ*c,b − 1)^m. A calibration value without default |
| berode_tausc | 0.05 | Critical dimensionless shear stress of the bank τ*c,b |
| berode_m | 1.0 | Exponent m of the excess shear stress |
| berode_hcover | 0 (none) | Shielding by slump blocks (§84.17): the talus ht at the toe (bank mode of f_rockfall) that shields the bank face completely (m); the toe τ* is multiplied by (1 − ht/h_cover)⁺ (the K of the slump blocks in Asahi et al. 2013). Requires rf_bank = 1 |
| f_repose | 0 | Angle-of-repose avalanching. 1: the part of the slope between neighbouring cells above tanφ_r is moved from the higher to the lower cell (wet or dry; usable without bed load) |
| repose_phi | 30 | Angle of repose φ_r (deg) |
| repose_relax | 0.5 | Strength of the relaxation (0 < value ≤ 1). Each update shrinks the height difference across an edge by repose_relax/8 of the excess (no overshoot even when all 8 neighbours exceed at once) |

![Bank and bend mechanisms of bedload: cross-section, bank erosion, repose collapse, slump blocks](../../figs/geomorph_bank_en.svg)

Panel (a) shows a bend ([cross-sectional bed shape in bends](#cross-sectional-bed-shape-in-bends)) looking downstream: the near-bed secondary flow drags the sediment toward the inner bank while the bed-slope term moves it down the transverse slope, and their balance gives a deep outer side and a shallow inner side. Panels (b)–(d) draw grid cells as columns: (b) bank erosion lowers the bank cell and places the same volume on the toe cell, (c) repose collapse moves the part above the repose slope from the high to the low cell, and (d) slump blocks (the bank mode of rockfall and talus) turn the part of a bank above the critical height into talus at the toe that shields the bank face. Shapes and values are illustrative, not computed results.

A bank face
(a neighbouring cell above the water surface) retreats with
`f_berode = 1`: the ground of the bank cell is lowered at the rate
E_b = K_b (τ*/τ*c,b − 1)^m, proportional to the excess shear stress of the
toe cell, and the same volume is deposited on the toe cell (the bed load
carries it on; sediment is conserved). `berode_kb` is a calibration value
without default (the erodibility of a cohesive bank, i.e. the retreat
speed for a given flow at the toe). Banks do not erode at levee edges (walls given by `fn_bank` or
`bank0` on the channel-mask boundary, and seawalls), except where a breach has failed down to the ground, so revetted or embanked reaches are expressed by levees
(the channel mask `fn_rw` alone does not block). `f_repose = 1` is a conservative relaxation that
collapses slopes steeper than the angle of repose `repose_phi` (default
30°) from the higher to the lower cell; it handles the collapsed material
at the toe, excavation faces and the flanks of bars (local non-cohesive
collapse; it works on dry cells and without bed load). On non-cohesive
banks toe scour plus collapse already gives the retreat, so do not add the
same retreat again through `berode_kb`. Verification:
[test/berode](../../../test/berode/en/README.md), [test/repose](../../../test/repose/en/README.md).

**Self-protection of the bank by slump blocks.** The process in which a cohesive bank fails
in blocks that cover the toe and stop bank erosion until the flow carries them away (Asahi et
al. 2013; Parker et al. 2011[^parker11]) is represented by the **bank mode** `rf_bank = 1` of
[rockfall and talus](#rockfall-and-talus-f_rockfall) together with `berode_hcover` (panel (d) of
the figure above; guides for the critical height H_c and the block size h_cover, and the upper
limit of H_c when combined with avalanching, are under "slump blocks" in the
[supplement](sediment.md#3-bedload-f_fluvial); above that limit a warning is printed at startup). Verification: slump /
slump0 and rep35 / rep60 in [test/berode](../../../test/berode/en/README.md); example: param_cohesive_slump.txt in
[examples/meander](../../../examples/meander/en/README.md).

### Fixation of inner-bank bars

How it works: [primer](river_banks.md#meander).

| Parameter | Default | Meaning |
|---|---|---|
| f_fixation | 0 | Fixation. 1: a fixation degree a grows on dry cells and raises the critical shear stress of the bed load supplied by that cell and of the bank erosion of that cell to τ*c (1 + c_τ a) (requires f_fluvial = 1) |
| fix_tfix | (required) | Fixation time scale T_fix (h, morphological time including morfac). While dry, a → 1 − exp(−t/T_fix). No standard value in the literature; choose it relative to the return time of floods T_return (Asahi et al. 2013: meandering develops for T_Land/T_return = 0.025 to 0.5 and not for 1) |
| fix_ctau | (required) | Increase ratio c_τ of the critical shear stress at full fixation. No standard value in the literature (Asahi et al. 2013 remove accreted cells from the domain, i.e. c_τ → ∞; large values approach that) |
| fix_dzreset | 0.1 | Cumulative erosion below the fixation surface that resets a to 0 (m) |
| fix_cn | 0 | Roughness increase ratio c_n at full fixation: the Manning n of the flow friction becomes n (1 + c_n a) (the τ* of the sediment is unchanged). 0 = no roughness effect |
| fix_tdec | 0 | Decay time T_dec (h, morphological time) of the fixation while submerged: while h > dd, a <- a exp(-t/T_dec). 0 = no decay (an exposed bar loses its fixation only by erosion) |
| fix_ctau_bank | -1 | Fixation coefficient c_tau,b applied to the bank cell of bank erosion (f_berode). Negative = same as fix_ctau, 0 = banks unaffected |

![Fixation of inner-bank bars: evolution of the fixation degree a and where it acts](../../figs/geomorph_fixation_en.svg)

Panel (a) is an illustration for one bar cell drawn with the update rules: while dry, a approaches 1 with T_fix; while submerged it decays with fix_tdec; and it returns to 0 when the fixed surface is eroded by more than fix_dzreset (the water depth and bed history are prescribed). Panel (b) lists where a changes how hard the bed is to erode. Values are illustrative, not recommendations.

Bed load deposits only up to the water surface of the
supplying cell, so under a constant discharge the inner-bank bar stays submerged and the
channel only widens instead of migrating. `f_fixation = 1` represents the establishment of
vegetation and the like on cells exposed at low flow (h ≤ dd) by a fixation degree a ∈ [0, 1]
(output `Fx0001...`) and raises the critical shear stress of the bed load supplied by that cell
and of the bank erosion of that cell to τ*c (1 + c_τ a) (figure above; `fix_tfix` and `fix_ctau`
are required). The decay while submerged `fix_tdec`, the effect on banks `fix_ctau_bank`, the
roughness `fix_cn`, the combination with suspended sediment and the choice of values are under
the [supplement](sediment.md#fixation-f_fixation). Use
it with an inflow series that alternates floods and low flows
([examples/meander](../../../examples/meander/en/README.md), param_fix.txt; with suspended
sediment param_fixsusp.txt). Restart in `geomorph_fixation.dat`. Verification:
[test/fixation](../../../test/fixation/en/README.md).

### Mixed grain sizes (f_bedmix)

How it works: [primer](river_sediment.md#mixture). Equations, sources and limits: [supplement](sediment.md#mixed-grain-sizes-f_bedmix).

Splits the bed load into a few size classes and keeps the bed composition in one exchange layer and one
substrate (Hirano type). It is meant for situations where differences in grain size drive the result at
first order: armouring (fines leaving the surface so that it coarsens), sand moving over nearly immobile
gravel, cross-channel sorting in bends. Its scope is an exception to basic policy 6
([policy.md](../policy.md)); the design document is docs/mixed_sediment_plan.md.

| Parameter | Default | Meaning |
|---|---|---|
| f_bedmix | 0 | 1 enables it (requires f_fluvial = 1) |
| bmix_d | (required) | Grain size of each class (m), from fine to coarse, 2 to 8 classes (equal values are allowed) |
| bmix_frac0 / fn_bmix | (one of them required) | Initial fractions of the exchange layer: uniform values (one per class, summing to 1) or one distribution file per class (summing to 1 in each cell) |
| bmix_sub0 / fn_bmixsub | same as the exchange layer | Initial fractions of the substrate (uniform values or distribution files) |
| bmix_la | twice the D90 of the initial exchange-layer composition | Exchange-layer thickness L_a (m). The value in use is printed with "(default)". A note is printed if it is thinner than the coarsest class |
| bmix_hiding | 1 | Hiding function (1: modified Egiazaroff = Ashida and Michiue, 0: none) |

The minimal input to "just try mixed sizes" is `f_fluvial = 1`, `f_bedmix = 1`, `bmix_d`, `bmix_frac0`
and the thickness of the erodible soil layer (`sd0` or `fn_sd`). The grain sizes come from `bmix_d`;
`fluv_d50` is not used.

- **Sediment feed**: an in-reach bed-load feed needs the class composition. Either add a constant
  composition `inflow_qbfrac` to the total (`inflow_qb`, `fn_inflow_qb`) or give a series per class with
  `fn_inflow_qbmix` ([Boundary conditions](boundary.md)). Without it the run stops at initialization (the
  feed is given data, so there is no default). The capacity feed (`fluv_bcfeed = 1`) enters per class as
  the net outflow (of bed load, after the per-class supply limiter) of the inflow cell times the factor.
  Its composition is that of the bed load leaving the inflow cell, so with a factor of 1 the bed and the
  composition at the inlet stay fixed for bed load even when the limiter fires. The equilibrium-concentration feed of suspended
  sediment (`inflow_cs_eq`) is multiplied by the class-1 fraction of the exchange layer of the inflow cell
  (as the entrainment from the bed is, so the inflow is in balance with the bed of the inflow cell).
- **Combinations**: it works with bank erosion, repose collapse, depth-dependent creep and wave-driven
  longshore transport (all moved with the composition of the supplying cell's exchange layer), rockfall and
  talus (next items), fixation, channel width and the roughness partitions. For the steep-gravel partition
  (`f_taupart = 1`) the D84 comes from the exchange-layer composition of each cell unless `fluv_d84` is given,
  in which case that constant is used. Linear creep and uplift move only the ground elevation and do not
  touch the soil layer, so they can be used as they are. Suspended sediment is linked to class 1, and
  debris flow carries the solids of the flow as one column per class (below). With hillslope erosion, the
  fines ledger, the lateral spreading of the detachment depth (`wet_lw`), the moving bed layer, dry-slope
  erosion, weathering, dissolution, bedrock incision, the wave stirring (`f_wfsed`) and the swash
  (`f_wfswash`), glaciers and lava flows, and with the bank mode of rockfall (`rf_bank = 1`), the run stops
  at initialization (how to carry the class composition through them is not decided).
- **Rockfall and talus** (`f_rockfall`): what collapses is carried with the composition removed from the top
  of the supplying column, in the order exchange layer → substrate → bedrock, and the receiver deposits it
  with the incoming composition. A collapse does not select grain sizes, so unlike bed load and repose
  collapse it is not capped by the exchange-layer thickness, and the ground elevation, soil depth and talus
  thickness are the same as for a single grain size. Bedrock collapse (`rf_bedrock = 1`) requires the
  composition of the debris from bedrock, `rf_frac` (given data, like the feed composition).
- **Suspended sediment**: adding `f_suspend = 1` makes the finest class (class 1) the suspended load.
  Class 1 also moves as bed load, and it goes back and forth between the exchange layer and the flow through
  pickup and settling. The equilibrium concentration of pickup is multiplied by the class-1 fraction F_1 of
  the exchange layer (a bed with little class 1 releases correspondingly little), and one pickup takes at most
  the class-1 content of the exchange layer. What settles, and what is left on a cell that dries, goes into
  class 1 of the exchange layer. Leave `susp_d50` out or set it equal to the first `bmix_d` (if left out,
  d_1 is printed with "(default)"; a different value stops the run at initialization). The other parameters
  (equilibrium concentration, settling velocity and so on) are the same as for a single grain size.
- **Debris flow** (`f_debris = 1`): the solids of the flow are carried as one column per class. Erosion and
  fluidisation (`f_slide`, `fn_dbinit`) enter the flow with the composition removed from the top of the column,
  exchange layer first and then the substrate (not capped by the exchange-layer thickness, as for rockfall), and
  deposition goes onto the bed with the composition of the flow in that cell. The debris-flow formulas
  (equilibrium concentration, resistance, rates of erosion and deposition) stay single-size with the
  representative size `db_d50`, and a width of the grain-size distribution does not change how the debris flow
  itself moves. Only the erosion of the Takahashi–Nakagawa laws (`f_dbed = 3`) can be limited to the movable size
  classes (`f_dbsel` = 1, 2; the recommended form is 2). Sediment entering through a boundary (`inflow_cs`,
  `inflow_qs`) requires its class composition (a constant `inflow_csfrac` or a series `fn_inflow_csfrac`;
  [Boundary conditions](boundary.md)); without it the run stops at initialization. It cannot be combined with
  nesting or bedrock incision (`f_rockinc`); the run stops at initialization. Where the width of the distribution
  matters and where it does not (the breach peak of the example, the accumulation of boulders at the front that
  is not represented) is in the [supplement](massflow.md#coupling-with-mixed-grain-sizes-f_bedmix).
- **What it cannot do**: no vertical stratigraphy (the substrate is one uniform mixture), no suspension of
  classes 2 and above (only class 1 becomes suspended load), no fining by abrasion, no grain-size-dependent
  flow roughness. The toe shear stress of the bank-erosion law is evaluated with a representative size (the
  domain-mean d_m of the initial exchange layer). Sediment deposited thickly (a debris-flow deposit, for
  example) is mixed uniformly with the existing substrate, leaving the thickness of the exchange layer
  (what later erosion digs out is the mixed composition). On bedrock the deposit keeps its own composition.
  The limits of accuracy (sensitivity to the exchange-layer thickness, ill-posedness) are in the
  [supplement](sediment.md#mixed-grain-sizes-f_bedmix).

**Outputs for this section**: mean grain size of the exchange layer `Dm0001...` (always), the
exchange-layer fraction of each class `Fa1_0001...` (`f_out_bmix = 1`; [Input/output](io.md)) and the last
probe column Dm (mm) ([Flux Transects and Probes](record.md)). Restart in `geomorph_bedmix.dat`. At the end the
run prints the balance of each class (initial and final stock, in-reach feed, net outflow through open
boundaries, residual) and how often the exchange-layer supply limiter acted. With suspended sediment
linked, the class-1 balance includes what went to the suspended load (pickup − settling), and the balance
of the suspended load (initial and final stock, pickup − settling, inflow and outflow through open
boundaries, residual) is printed as well. With rockfall, the balance of each class includes what was added
from bedrock and what fell into sea cells. With debris flow, the balance of each class includes what went
to the debris flow (erosion and fluidisation − deposition), and the balance of each class of the solids of
the flow (initial and final stock, what came from the bed, inflow and outflow through open boundaries and
the like, residual) is printed as well. The restart file `geomorph_bedmix.dat` then also holds the column
of each class of the solids of the flow.
Verification: [test/bedmix](../../../test/bedmix/en/README.md); the coupling with debris flow is in
[test/dbmix](../../../test/dbmix/en/README.md). A comparison
with a published model experiment is the example [examples/joganji_flume](../../../examples/joganji_flume/en/README.md) (the NILIM 1/100
movable-bed model of the Joganji River; the magnitude of the change is close to the measurement, the locations of the
change and the pattern of the surface composition do not match).

## Suspended sediment (f_suspend)

How it works: [primer](river_sediment.md#float). Entrainment, settling, equilibrium formulas and Rubey's formula: [supplement](sediment.md#4-suspended-sediment-f_suspend).

Advects the concentration field (columnar equivalent hs) with the flow
and exchanges with the riverbed through entrainment (E) and settling
(D). The concentration is per volume of water (hs divided by the
rectangular-equivalent depth), and in cells that use the cross-section
shape σ of [channels](channel.md) the sediment is carried at the same
velocity as the water. In σ cells the exchange E, D is multiplied by the
wetted-width ratio σ(h), so in a narrow low-water channel at low flow the
exchange with the bed is reduced in proportion to the width.

| Parameter | Default | Meaning |
|---|---|---|
| f_esform | 1 | Formula of the equilibrium concentration (pickup). 1: linear excess shear (simple), 2: Itakura-Kishi, 3: van Rijn pickup function (fast flows), 4: river transport formula (rivers and levee breaches). See below for how to choose |
| susp_d50 | 0.0002 | Representative grain size (m). The default is fine sand (representative of suspended load). With mixed grain sizes, the size of class 1 (if left out, the first bmix_d; [Mixed grain sizes](#mixed-grain-sizes-f_bedmix)) |
| susp_wf | 0 | Settling velocity (m/s). If 0, derived from d50 by the Rubey formula |
| susp_tausc | 0.05 | Critical dimensionless shear stress for suspension (used by f_esform=1 and 3) |
| susp_beta | 1.0 | Near-bed concentration coefficient β for settling (a constant) |
| f_suspbeta | 0 | How β is set. 0: the constant `susp_beta`, 1: from the vertical concentration profile, larger the weaker the flow (see the note below) |
| susp_esa | 1e-4 (3.3e-4 for f_esform=3, 0.012 for 4) | Equilibrium concentration coefficient of f_esform=1 (a calibration parameter); coefficient α of the formulas of f_esform=3 and 4 (**literature value**). Not used by Itakura-Kishi |
| susp_secflow | 0 | Secondary-flow transport of suspended sediment. 1: equilibrium (in addition to the depth-mean velocity, carries it toward the inside of bends and eddies with the velocity ratio α_s r). See the note below |
| susp_ck | 0.2 | c_k of the vertical diffusivity k_z = c_k κ u* h (the vertical concentration profile that sets β of f_suspbeta and the coefficient α_s of susp_secflow). **Literature value** (Fujii et al. 2009[^fujii09], eq. (9)) |
| susp_disp_t | none | Strength of the mixing of suspended sediment across the flow (how many times the depth × the friction velocity). Typical values are 0.15 to 0.24 in a straight channel and 0.6 in a gently curving river ([explanation](sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t)) |
| susp_disp_l | none | The same for the dispersion along the flow (typical value 5.93). If omitted, the same as susp_disp_t |
| susp_cmax | none | Upper limit of the suspended volume fraction hs/(h + hs) (0 < c ≤ 1 − fluv_porosity). The excess is moved to the bed at each exchange with the bed. With none there is no limit. See the note below |

The minimal input to "just carry some turbidity" is `f_suspend = 1` and
`sd0` (grain size defaults to fine sand 0.2 mm; the settling velocity is
derived automatically by the Rubey formula).

Choose the pickup formula by the flow and by the material.

- **Sand in rivers and in the breaches of their levees**: the river transport formula (`f_esform = 4`), the simple formula of
  van Rijn[^vanrijnsimple], which gives the equilibrium concentration from the velocity, the depth and the grain size only. It
  needs neither a calibrated coefficient nor a roughness. Do not use 3 in deep rivers, where its concentration comes out about
  100 times the measured one ([explanation](sediment.md#river-transport-formula-f_esform--4)).
- **Sand in shallow, fast flows such as tsunamis**: compute with both 4 and the pickup function of van Rijn et al. (2019)
  (`f_esform = 3`)[^vanrijn19], made from experiments at 1.5 to 6 m/s, and read the range. Use 3 together with the grain
  roughness `sed_rn` and with `f_suspbeta = 1` below. In flume experiments of a tsunami both come close to the measured
  concentration and scour, but in six of the nine experiments they carry too much sand inland, 1.5 to 2.6 times (3) and 1.3 to
  2.3 times (4) the measurements
  ([applications §1](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone)).
- **Mud, and runs that fit the coefficient to measurements**: the simple formula (`f_esform = 1`).
- The Itakura-Kishi formula (`f_esform = 2`) is also for sand and needs no calibration. However, its pickup becomes zero below a
  certain velocity (about 1.6 m/s at a depth of 3 m, for sand of 0.25 mm and the roughness of the grains), and the result
  changes greatly with the choice of the grain size.

The equations and limits are in the [supplement](sediment.md#4-suspended-sediment-f_suspend), and they are verified by
[test/suspbeta](../../../test/suspbeta/en/README.md).

By default suspended sediment settles as if its concentration were uniform over the depth (β = 1). Real sand gathers near
the bed as the flow weakens, and settles faster at the same depth-mean concentration. `f_suspbeta = 1` evaluates the
settling coefficient β in every cell from the exponential vertical profile of the concentration (β = a/(1 − e^(−a)),
a = w_f/(c_k κ u*)). For fine sand of 0.2 mm, β = 3.3 at u* = 0.1 m/s and 10 at 0.03 m/s. Use it in runs in which the flow
weakens and sand is deposited, such as the far end of a tsunami run-up or a river mouth. The entrainment does not change,
so the equilibrium depth-mean concentration falls to 1/β (calibrate `susp_esa` again in runs that had it calibrated; with
`f_esform = 4` the equilibrium concentration does not change). The
equilibrium profile is assumed at once, so the settling is overestimated where the flow stops suddenly. It cannot be
combined with `susp_beta` ≠ 1 or `f_wfsed` (the run stops at the start). The equations and limits are in the
[supplement](sediment.md#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta), and it is verified by
[test/suspbeta](../../../test/suspbeta/en/README.md).

By default suspended sediment moves with the depth-mean velocity, and the secondary flow that gathers it toward the
centre of bends and eddies is not included. `susp_secflow = 1` adds the part carried by the inward flow near the bed
(equations in the [supplement](sediment.md#secondary-flow-transport-of-suspended-sediment-susp_secflow)). The near-bed
transverse velocity ratio r = N* h κ uses the same coefficients `sec_nstar`, `sec_rmax` and `sec_vmin` as the bed-load
`f_secflow` ([cross-sectional bed shape in bends](#cross-sectional-bed-shape-in-bends)), and works without `f_secflow`. The coefficient
α_s (0–1) is close to 1 when the suspended sediment gathers at the bed and close to 0 when the settling velocity is small
or the flow is fast (the concentration is nearly uniform in the vertical). It is an equilibrium model, and the straight
vertical profile of the secondary flow is our own simplification. Use it with the default MUSCL advection
(`f_scalar_scheme = 3`; with first-order upwind, numerical diffusion cancels this transport). It cannot be combined
with `f_bedmix`, `f_wfsed` or nesting (`fn_nest`) (the run stops at the start). In sharp bends and eddies the saturation
correction `sec_sat = 1` ([cross-sectional bed shape in bends](#cross-sectional-bed-shape-in-bends)) weakens r. It is
verified by [test/secsusp](../../../test/secsusp/en/README.md).

**If a computation needs the mixing of the suspended sediment across the flow, give it with `susp_disp_t`**
([explanation](sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t)). The default computation rearranges the discharge
that carries the sand into the links along the flow (`f_scalar_flux` in `&list_enc`;
[§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)) and contains almost no mixing across it. Where the mixing
by the turbulence of a river matters (rivers with cells of a few metres, the edges of sandbars and vegetation), the sand does not spread
sideways unless you give it. Without the rearrangement (`f_scalar_flux = 0`), an error of the grid mixes the sand with the neighbouring
rows: where the depth has a step across the flow, such as at the edge of a trench or a channel, strips one cell wide along the flow are
scoured deeper than they should be, and a finer grid does not remove them
([effect of the numerical diffusion](diagonal_diffusion.md#scalar-impact)).

The model assumes a dilute concentration of suspended sediment; the slower settling and the density effects of dense
suspensions are not included. If the volume fraction hs/(h + hs) before the exchange with the bed exceeds 0.1 in any cell
update, a warning at the end of the run reports the number of such updates with the maximum value and its time (0.1 is
our own guideline). With `susp_cmax`, the part above the limit is moved to the bed on the spot at each exchange (the same
treatment as cmax in XBeach[^xbeach]). The limit hides errors of the mechanism that raised the concentration, so when the
warning appears, first check its cause (the grid, the coefficients, the saturation correction). It cannot be used with
`f_bedmix` (the run stops at the start). The equations and limits are in the
[explanation](sediment.md#dense-suspended-sediment-susp_cmax).

![Behaviour of the suspended-sediment equations: settling velocity (Rubey) and equilibrium concentration (f_esform)](../../figs/geomorph_suspend_en.svg)

Panel (a) is the settling velocity of the Rubey formula, about 2.5 cm/s for the default fine sand of 0.2 mm. At clay sizes the Rubey value is one to two orders of magnitude below the effective settling of mud flocs (10⁻⁴–10⁻³ m/s), so give susp_wf directly for mud ("Mud (cohesive)" in [applications §1](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone)). Panel (b) compares the equilibrium concentrations of the three formulas that depend on the shear stress τ* (the river transport formula, f_esform = 4, depends on the velocity and the depth and is not shown). Itakura–Kishi (f_esform = 2) is 0 until the upward flux exceeds settling and rises at a larger τ* for coarser grains. The van Rijn pickup function (f_esform = 3) rises steeply from the critical value, and its growth weakens for τ* > 1. The curves are the formulas of the source code for illustrative values, not computed results.

Sediment inflow from the boundaries (time series of concentration and
bedload discharge) is given by the segment inflows (inflow_cs /
inflow_qs) of [Boundary conditions](boundary.md).
Suspended sediment also serves as the partner of the Kd two-phase
partitioning (wq_kd) in [water quality](wq.md) (the particulate
fraction of sorbing substances such as heavy metals is allocated
according to the sediment concentration).

**Tsunami deposits and river-mouth deltas** - setups that use suspended sediment (and bedload) for
tsunami and storm-surge deposits or river-mouth deltas are in [§1 tsunami deposits](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone) and
[§2 river-mouth deltas](geomorph_applications.md#2-river-mouth-deltas) of the [applications page](geomorph_applications.md).

**Outputs for this section**: sediment in transport in `Hs0001...` (`f_out_hs=1`), volume concentration Hs / (H + Hs), deposition in `Z0001...`. Point time series in the probe column `hs`; maximum flow depth and fluid force in `D9999` and `F9999` ([Output and monitoring](#output-and-monitoring)).

### Ledger of fines in the bed (f_bedfines)

By default the entrainment of suspended load treats the whole soil layer
sd as fines. When bed load (fluv_d50) and suspended load (susp_d50) are
combined, a coarse bed is then eroded at the rate of the fines. With
`f_bedfines = 1` the model keeps a ledger of "the thickness of the bed
that moves as suspended load", sf (output Sf, 0 <= sf <= sd).
Entrainment is limited to the stock sf (availability min(1, sf/min(L_a, sd))),
settling adds to sf, and soil moved by bed load, bank erosion or
avalanching carries its fines along with it (equal mobility; the
exchange with the suspended load is only through entrainment and
settling). The number of size classes is not increased and there is no
hiding/exposure function (a two-component ledger).

| Parameter | Default | Meaning |
|---|---|---|
| f_bedfines | 0 | 1 enables it (requires f_suspend = 1) |
| fines_la | (required) | Exchange layer thickness L_a (m). The mixing thickness that sets the availability min(1, sf/min(L_a, sd)); a few cm to 0.1 m |
| fines_frac0 | 0 | Initial fraction of fines (sf = fines_frac0 x sd). 0 = a purely coarse bed, 1 = the whole layer is fines (the same as without f_bedfines) |

- Hillslope erosion f_wash also draws on the stock sf (set fines_frac0 = 1 when the hillslope soil is fines that
  can be washed off; the availability is then 1 whatever the soil depth).
- The capacity feed at open boundaries (fluv_bcfeed = 1) enters with the composition of the inflow cell (both the
  bed level and the stock at the inlet stay fixed).
- Dry hillslope erosion, the moving bottom layer, weathering, the bed-load source inflow_qb and the debris moved by
  bedrock collapse (`rf_bedrock = 1`) are treated as coarse (in bedrock collapse the source's sf drops only by what
  exceeds the soil depth left after the collapse, and that part is carried as coarse too).
- The exchange layer is the top L_a of the soil; in cells whose soil is thinner than L_a (a thin soil over bedrock,
  for example) the whole soil is the exchange layer and the availability is the composition sf/sd (the
  non-erodible substrate below is not counted, as in the exchange layer of the mixed-size bed f_bedmix).
- Limit: there is no vertical stratigraphy and the fines are counted from the top of the exchange layer, so in a
  soil thicker than L_a the availability exceeds the composition sf/sd, and fines buried under a thick coarse
  deposit remain available.

Verification: [test/bedfines](../../../test/bedfines/en/README.md) (with 100 % fines, bit-identical to the run
without the ledger; conservation of solids and fines in a closed box; the stock of fed fines; in a channel that
includes thin soil, bed load carries fines in proportion to the composition).

## Hillslope erosion (f_wash)

How it works: [primer](landscape.md#rain). Erosion law: [supplement](sediment.md#5-hillslope-erosion-f_wash).

Detaches sediment from hillslopes by raindrop erosion and sheet
erosion and carries it as suspended sediment (**f_suspend is
required**). It acts in wet cells (`h > dd`) outside channels (`rw = 0`).
Detachment supplies `hs` and lowers `z` and `sd` by the same amount.

| Parameter | Default | Meaning |
|---|---|---|
| wash_kr | 0.01 | Raindrop erosion coefficient (dimensionless; E = kr x rainfall intensity). If neither kr nor kf is given, both take their defaults; if only one is given, the other stays 0 |
| wash_kf | 1e-5 | Sheet erosion coefficient (m/s) |
| wash_tausc | 0.05 | Critical dimensionless shear stress for sheet erosion |
| wet_lw | 0 | Correlation length ℓ_w (m) that spreads the detachment depth laterally (0 = off). Acts on both the detachment of f_wash and the entrainment of f_suspend (works with f_suspend alone too) |

kr and kf are empirical coefficients (calibration assumed). When both
are unspecified both get their defaults; when only one is given, the 0
of the other is read as "no such term".

Represent the protection by grass and fallen leaves with smaller values of kr, kf and the entrainment coefficient of
`f_suspend`, `susp_esa`. A larger roughness coefficient n is no substitute for grass: the water becomes deeper, the
shear stress on the bed grows, and the erosion increases (about 3 times in a trial calculation that raised n from 0.05
to 0.3; [primer](landscape.md#encflow)). `sed_rn` does not act on f_wash. Each coefficient has a single value for the
whole domain, so bare ground and grassland cannot be told apart in one computation.

The minimal input to "just erode the slopes" is `f_wash = 1` +
`f_suspend = 1` (the carrier of the detached sediment) + `sd0`, with water
sufficient to meet the wet-cell condition. The raindrop term needs rainfall
reaching the ground; the sheet-erosion term can act without rain if flow-induced
shear exceeds its threshold.

**Lateral spreading of the detachment, `wet_lw`.** The positive feedback in which flow gathered
into a one-cell-wide channel erodes only that cell has no length scale, so the width and spacing
of gullies are set by the grid spacing (a finer grid gives denser valleys; there is no
convergence). With `wet_lw = ℓ_w` the detachment depth (the detachment of f_wash and the
entrainment of f_suspend; settling is excluded) is distributed to the neighbouring cells with a
Gaussian kernel of standard deviation ℓ_w before it is subtracted from `z` and `sd` (the total
solid volume is conserved; the suspended sediment `hs` enters the source cell). Resolving the
kernel needs Δx ≤ ℓ_w/2. The grid dependence is only partly removed: in result 5 of
[examples/badland_storm](../../../examples/badland_storm/en/README.md) the concentration into
one-cell channels disappears, the dense gully network vanishes and the difference in mean lowering
between Δx = 1 m and 0.5 m falls from 31 % to 16 %, but the maximum incision still differs by 30 %. The
detachment depth is subtracted whatever the height of the receiving cell and even where water has
ponded, so on a fine grid low cells next to the sea can be cut below the sea level (Δx = 0.5 m in
the same example; equation in the [supplement](sediment.md#5-hillslope-erosion-f_wash),
developer.md §84.16). Where the receiving soil
is insufficient, the shortfall is discarded as bedrock exposure and reported at the end as
"wet_lw spreading: solid volume lost to bedrock floor" (0 means strict conservation).

![Hillslope erosion: where it acts, detachment rate, lateral spreading of the detachment depth](../../figs/geomorph_wash_en.svg)

Panel (a) shows how the work is divided: dry cells belong to dry-slope erosion (f_splash; the detached sediment
leaves the system), wet cells outside channels to f_wash (the detached sediment goes to hs), and channel cells to
bedload and suspended sediment. Panel (b) plots the detachment rate against the Shields number: below the threshold
only the rain term acts, and above it the sheet-erosion term soon exceeds it (default coefficients; calibration
assumed). Panel (c) is the Gaussian kernel of wet_lw: spreading the detachment gathered in one cell to its
neighbours keeps the total. The curves and bars evaluate the expressions for illustrative values; they are not
computed results.

**Outputs for this section**: detached sediment rides in the surface `Hs0001...`; the loss of soil appears in `Sd0001...` and `Z0001...` ([Output and monitoring](#output-and-monitoring)).

## Dry-slope erosion (f_splash)

How it works: [primer](landscape.md#valley). Erosion law and valley-spacing selection: [supplement](sediment.md#6-dry-slope-erosion-f_splash).

Erosion and valley formation on **slopes without overland flow**. On
highly permeable slopes where all rainfall infiltrates (badlands,
pyroclastic cliffs), the terrain is carved by raindrop impact and by
subgrid-scale rills and grain rolling that the grid cannot resolve.
The erosion efficiency increases in hollows (incipient valleys) — a
positive feedback that lets **valleys grow from cliff margins without
any surface runoff**.

The erosion rate is (P: rainfall intensity reaching the ground, S:
slope, kappa: curvature, positive in hollows):

E = P [ spl_kr (1 + spl_ca kappa) + spl_kt (1 + spl_cb kappa) S^spl_h ]

It acts on **dry, non-channel cells only** (h <= dd, rw = 0) and is complementary to f_wash
(wet cells); combining them does not double-count. Detached sediment
is not transported but **exported out of the system** (an
approximation of open systems where steep cliffs shed to the sea; the
total exported volume is reported at the end). Detachment lowers `z` and `sd`
by the same amount and stops at sd = 0 (bedrock exposure). Weathering (`f_wthr`)
can replenish soil, but sediment export still leaves the system.
Whether valleys form at all
depends on cliff cohesion (slopes that cannot stand steeper than the
angle of repose do not preserve hollows) — combine with f_slide to
represent this.

![Dry-slope erosion: where each term acts, valley feedback, valley-spacing length, strata](../../figs/geomorph_splash_en.svg)

Panel (a) shows where the two terms of the erosion rate act (only the splash term on a plateau, the rill term added on steep slopes, amplification in concavities) and the valley feedback. Panel (b) is the linear-stage growth rate: with spl_lc = 0 the shortest grid wavelength grows fastest, with spl_lc = ℓ a spacing of about 4.4ℓ is selected (the curves are the growth-rate expression of the [supplement](sediment.md#6-dry-slope-erosion-f_splash)). Panel (c) shows horizontal strata spl_strata, panel (d) the saturation spl_ksat, and panel (e) the erosion rate against slope for the default coefficients: the splash term dominates on slopes gentler than 0.01 and the rill term on steeper ones, and the concavity amplification multiplies the rill term by (1 + spl_cb κ). The sections are illustrative, not computed results.

| Parameter | Default | Meaning |
|---|---|---|
| spl_kr | 0.0005 | Rainsplash coefficient (dimensionless); additive term that acts even on flat plateaus (S = 0). When both kr and kt are unspecified both get defaults; when only one is given the other stays 0 |
| spl_ca | 0 | Hollow-amplification length of the splash term (m) |
| spl_kt | 0.05 | Subgrid-rill coefficient (dimensionless); multiplies S^h |
| spl_cb | 0 | Hollow-amplification length of the rill term (m); strength of the valley-deepening feedback |
| spl_h | 1.0 | Slope exponent h of the rill term |
| spl_dzmax | 0 | Erosion cap per cell per update (m) (0: off); safety valve against runaway feedback |
| spl_lc | 0 | Correlation length l (m) at which the curvature kappa is evaluated. 0: the Laplacian on the grid (9-point by default, chosen by `spl_diagratio`). If positive, z is smoothed with a Gaussian of standard deviation l before kappa is taken (the collection scale of the sub-grid rills; valley spacing in the text below) |
| spl_zbase | -9999 | Elevation of the erosion base level (m) (<= -9000: none). Give the sea level when the cliff foot is the sea (z never drops below it; independent of bedrock exposure through sd) |
| spl_sgrad | 1 | Evaluation of the slope S. 1: steepest descent (maximum downhill gradient to the 8 neighbours), 0: central difference. The central difference cancels at a ridge crest (S ~ 0), so one-cell-wide ridges are left uneroded; with steepest descent the crest cell erodes too and grid-scale checkerboards decay (developer.md sec. 48.4) |
| spl_diagratio | 1/3 | Diagonal share d of the Laplacian of the curvature kappa and of the smoothing kernel of `spl_lc`. The default 1/3 is the 9-point stencil whose leading discretisation error is isotropic. 0 = 5-point (the kappa of grid-scale valleys is biased by the grid orientation; [supplement](sediment.md#6-dry-slope-erosion-f_splash) and [test/stencil9](../../../test/stencil9/en/README.md)) |
| spl_ksat | 0 | Saturation curvature kappa_s (1/m) of the hollow amplification. 0 = no saturation. If positive, the kappa in the amplification 1 + c kappa is replaced by kappa~ = kappa/(1 + kappa/kappa_s), which caps the amplification at 1 + c kappa_s (text below) |
| spl_strata(1:2,k) | none | Table of horizontal strata (hard/soft contrast). Column k gives (bottom elevation z_k [m], erodibility factor f_k) in increasing elevation (up to 64 layers; text below) |

The minimal input to "just carve valleys into a cliff" is `f_splash = 1`
+ `sd0` + rainfall (fn_precip) (kr and kt at their defaults; if the
positive valley feedback is wanted, set spl_cb to a few to a few tens of
meters).

**Valley spacing (spl_lc).** To give the valley spacing a meaning, set `spl_lc` (the collection scale l of the rills).
The linear-stage spacing is selected at about 4.4 l (valleys merge later, coarsening it), and with l/dx >= 2 the
spacing converges under grid refinement. With spl_lc = 0 the spacing sticks to 2-3 grid cells and refining the grid
adds valleys. The growth rate once the valleys are deep still depends on the grid
([examples/badland](../../../examples/badland/en/README.md)). Creep or other diffusion terms are not needed to select
the spacing, but they can be added to round the ridges
([examples/badland_round](../../../examples/badland_round/en/README.md)). The growth-rate expression is in the
[supplement](sediment.md#6-dry-slope-erosion-f_splash).

**Saturation of the amplification and horizontal strata (spl_ksat, spl_strata).** `spl_ksat` bounds the amplification
at strong hollows such as the foot of a cliff (the top of a hard bed), where it otherwise exceeds 100 and erases
benches ([examples/mesa](../../../examples/mesa/en/README.md)). For kappa << kappa_s the amplification is nearly the
same as without saturation, so the spacing selection of the linear stage (small kappa) is unchanged. `spl_strata`
multiplies E by f_k in cells whose surface elevation z lies in the layer z_k <= z < z_{k+1} (0 = a layer that does
not erode = cap rock; below the lowest layer the factor is 1). The layers are horizontal; as erosion lowers z the
layer below is exposed. Not applied to creep. Example:
[examples/badland_round](../../../examples/badland_round/en/README.md) (banded alternation of hard and soft beds).

Working example: [examples/badland](../../../examples/badland/en/README.md)
(long-duration rain on a plateau-and-cliff terrain grows valleys from the
cliff margin with zero surface runoff: self-formation of valleys from
white noise, the valley-spacing selection rule, grid convergence, and the
long-term development of deep valleys and sharp ridges). The cohesion
contrast (whether valleys form at all) is in
[test/splashslide](../../../test/splashslide/en/README.md).

**Outputs for this section**: landform in `Z0001...` and `Sd0001...`; the volume exported from the domain is printed at the end as "splash exported sediment volume" ([Output and monitoring](#output-and-monitoring)).

## Debris flow / landslide (f_debris / fn_dbinit / f_slide)

How it works: [primer](debris_flow.md). Mixture equations, resistance laws, erosion/deposition laws, safety factor and basis of the defaults: [supplement](massflow.md).

Handles debris flows as a single-layer mixture of surface water and
sediment (flow depth = h + hs). The erosion-deposition (E-D) closure
and the resistance law are each selectable. **Mutually exclusive with
f_suspend** (to avoid double-counting the same concentration field),
and **morfac=1 is required** (event runs). For steep terrain we
recommend keeping `f_gravity_correction` of &list_enc above 0 (the default
is 2: the effective gravity acts, and the resistance laws of debris flows are
re-evaluated with the speed along the slope and the thickness normal to the
ground, so μ and ξ calibrated in RAMMS can be used as they are;
[supplement](massflow.md#2-resistance-laws-f_dbres), developer.md §93 and §101).

The minimal input to "just run a debris flow" is `f_debris = 1` + `sd0`
(the movable layer = erodible soil) + a source. The source is one of:
a collapse-depth distribution `fn_dbinit` (instantaneous mobilization),
a sediment-laden segment inflow at the upstream end
([Boundary conditions](boundary.md)), or the slope stability test
`f_slide = 1` (together with the groundwater computation; [how to trigger](#how-to-trigger)). The
resistance law and E-D closure run as the simple debris flow of the
defaults (f_dbed=1, f_dbres=1, phi=35 deg). When the type is known, go
to the recommendations at the end of the chapter.

**Volcanic flows, lahars, snow avalanches, sabo facilities and natural dams** - the equivalent-fluid setup (debris
avalanches, pyroclastic flows), lahars as a mixture whose concentration changes, the reinterpretation
for snow avalanches, the representation of sabo facilities and the setup for the formation and breach of natural dams are in [§3 volcanic flows](geomorph_applications.md#3-volcanic-flows-debris-avalanches-dense-pyroclastic-flows-lahars),
[§4 lahars](geomorph_applications.md#4-lahars-volcanic-mudflows), [§5 snow avalanches](geomorph_applications.md#5-snow-avalanches-dense-flow), [§6 sabo facilities](geomorph_applications.md#6-sabo-facilities-sediment-retarding-basins-check-dams) and [§7 natural dams](geomorph_applications.md#7-formation-and-breach-of-natural-dams) of the
[applications page](geomorph_applications.md) (rough values in [Recommended values by pattern](#recommended-values-by-pattern)).

![Behaviour of the debris-flow and slope-failure equations: Voellmy steady speed, infinite-slope safety factor](../../figs/geomorph_debris_en.svg)

Panel (a) draws the steady speed of the Voellmy law on a slope for the μ and ξ of the recommended values at the end of the chapter: μ sets the slope at which the flow stops (tan θ = μ) and ξ the speed on steep slopes (the speed grows with the square root of the flow depth). Panel (b) is the safety factor of the slope stability test f_slide: as the water table rises and the saturated thickness hw approaches the soil depth sd, the smallest failing slope for the default strength (c' = 0, φ = 30°) drops from 30° to 15°. The curves are the equations for illustrative values, not computed results.

### Resistance and erosion-deposition laws

| Parameter | Default | Meaning |
|---|---|---|
| f_dbed | 1 | E-D closure. 0: no exchange (equivalent fluid), 1: relaxation to the equilibrium concentration (simplified), 2: Egashira-Ashida 1992, 3: Takahashi-Nakagawa 1991 (grain size db_d50), 4: entrainment proportional to the speed (E = δe × speed; path entrainment for avalanches and debris avalanches), 5: Hungr's entrainment law (E = E_r × h_t × speed; db_er). 4 and 5 entrain only; deposition via f_dbstop. [Explanation](massflow.md#3-erosion-and-deposition-laws-f_dbed) |
| db_phi | 35 | Internal friction angle of the sediment (deg). Used by f_dbed=1-3 or f_dbres=1,2. The default is representative of gravelly debris (tan phi ≈ 0.7) |
| db_delte / db_deltd | 0.0007 / 0.05 | Rate coefficients for erosion / deposition (calibration parameters; δe is used by f_dbed=1,3,4 and δd by f_dbed=1,3) |
| db_er | 0 | Growth rate E_r of Hungr's entrainment law (1/m). Used by f_dbed=5 (must be > 0). The relative volume increase per metre travelled, estimated as ln(Vf/V0)/L from the volumes entering (V0) and leaving (Vf) the entrainment zone and its length L |
| db_hent | 0 | Minimum flow depth for entrainment (m). Used by f_dbed=4,5. Cells with h + hs below it do not entrain (0 = no minimum). Stops thin flow at the margins from spreading while taking up the entrainable layer (see section 3 of the [explanation](massflow.md)) |
| f_dbmom | 0 | Momentum of the mass added by erosion and entrainment. 0: it joins at the local flow velocity, 1: the part needed to accelerate it from rest is taken from the flow (u ← u·m/(m + Δm); f_dbed=1-5; see section 3 of the [explanation](massflow.md)) |
| f_dbres | 1 | Resistance law. 0: Manning only, 1: Coulomb + Manning combined, 2: Egashira constitutive law (db_d50, db_erest), 3: Takahashi-Nakagawa 1991 stony type (db_d50), 4: Voellmy (db_mu, db_xi), 5: constant retarding stress (db_tauy) |
| f_dbcurv | 0 | Curvature term. 1: adds the centrifugal acceleration from the terrain curvature to the normal stress (f_dbres=1-4; text below) |
| f_dbstop / db_vstop / db_wstop | 0 / 0.05 / 0.05 | Stopping condition by low-speed consolidation (stopped sediment is fixed to the bed elevation z; natural dam formation) |
| db_d50 | 0.05 | Representative grain size (m). Used by f_dbed=3 and f_dbres=2,3. The default is the stony-type d_L (a few cm to dm) |
| db_erest | 0.85 | Particle restitution coefficient e. Used by f_dbres=2. The customary Egashira value |
| db_cmin | 0.02 | Upper concentration of a dilute flow (0 < db_cmin < C*). Cells below it close the resistance laws f_dbres=2-5 with the Manning law, without the yield and granular terms. The entrainment of f_dbed=4,5, the rock erosion by debris flows and the cells that f_slide_noflow excludes from the test are also limited to cells at or above it ([explanation](massflow.md#2-resistance-laws-f_dbres)) |
| db_mu / db_xi | 0.2 / 1000 | Voellmy mu and xi (m/s²). Used by f_dbres=4. Within the usual RAMMS ranges for snow avalanches, the default mu is mid-range and the default xi is at the lower end. Debris avalanches are smaller, mu 0.1 and xi 200-500 (recommendations below) |
| db_tauy | 10000 | Constant retarding stress tau_y (Pa). Used by f_dbres=5. The lower side of the 5-50 kPa pyroclastic-flow applications |
| f_dbwet / db_satbed | 0 / 1.0 | Exchange of bed pore water with surface water on erosion and deposition (where erosion dominates, the flow bulks up). 1: exchange with a bed of saturation db_satbed (cannot be combined with the groundwater computation), 2: the form used with the groundwater computation, 3: 2 plus the exchange of the retained water λ − sy0 (when the specific yield sy0 is smaller than the porosity). [Explanation](massflow.md#stopping-f_dbstop-and-pore-water-f_dbwet) |
| f_dbunsat / db_kunsat | 0 / 0.01 | 1: the erosion of cells whose bed is unsaturated uses the unsaturated-bed erosion formula of Takahashi and Nakagawa (1991) (constant K = db_kunsat; f_dbed=3; how saturation is judged is in the [explanation](massflow.md#takahashinakagawa-f_dbed--3)) |
| f_dbimm / db_deltdi | 0 / 0.1 | Bedload-like collective flow on gentle slopes (used with f_dbed=3). With 1, the equilibrium concentration on gentle slopes (about 8° or less for φ = 35°) becomes 6.7 c∞², and the deposition of flows with concentrations of 0.4C* or less uses the formula of the bedload-like collective flow (coefficient δ'd = db_deltdi). The default 0 uses the stony-type formulas at all slopes and overestimates erosion on gentle slopes ([explanation](massflow.md#takahashinakagawa-f_dbed--3)) |
| db_immexp | 1 | Exponent of (d_L/h) in the resistance of the bedload-like collective flow (concentration 0.4C* or less) of f_dbres=3. 1: as printed in the equations of the original paper, 2: the form derived from the uniform-flow law of the same paper (smaller resistance for flows much deeper than the grain size; [explanation](massflow.md#2-resistance-laws-f_dbres)) |
| f_dbsel / db_seltan | 0 / 0.03 | Limits the erosion by the debris-flow law to the movable size classes (f_dbed=3 with the mixed-size bed f_bedmix=1). 0: no size selection, the bed erodes with its composition, 1: the form as printed in the equations of the original papers (the bulk erosion rate is multiplied by the square of K3, the sum of the fractions of the movable classes), 2: the form that matches the statement in the text of the same papers (multiplied by K3; recommended). db_seltan is the flow-surface slope that decides whether a class is judged movable by comparing it with the flow depth (cells steeper than it) or with the critical shear stress (cells at or below it). [Explanation](massflow.md#coupling-with-mixed-grain-sizes-f_bedmix) |

**Curvature term (f_dbcurv)** - `f_dbcurv = 1` adds the centrifugal acceleration from terrain curvature to the
normal stress and scales the yield friction by (1 + a_c/g_n) (deceleration in hollows, reduced friction on
convexities; zero friction where the flow would leave the ground; cannot be combined with f_dbres = 5; equation in the
[supplement](massflow.md#2-resistance-laws-f_dbres)). It is the same treatment as RAMMS: set it to 1 in comparisons
that use mu and xi calibrated with RAMMS, and match the grid resolution to the model you compare with, since curvature
picks up fine DEM roughness. There is no effect on straight slopes
([test/curvature](../../../test/curvature/en/README.md)).

### How to trigger

There are two ways to trigger a debris flow, and they can be combined (formulas and uses in the
[explanation](massflow.md#4-triggering)).

- **Instantaneous mobilization (fn_dbinit)** - give a distribution file of collapse depths; the soil layer is
  mobilized once at `db_reltime` (s).
- **Slope stability test (f_slide)** - evaluates the infinite-slope safety factor Fs at every update and mobilizes
  the soil layer of cells with Fs < 1. The pore water pressure is taken from the saturated thickness of the
  groundwater computation (0 without it), so rainfall -> groundwater rise -> slope failure -> debris flow are linked
  in a single time evolution. `f_slide = 2` is a **judge-only** diagnostic mode (no mobilization) for producing a
  hazard map without disturbance by collapse ([hazard outputs](#hazard-outputs)). Both modes require
  `f_debris = 1`; other enabled terrain processes can still change the state.

| Parameter | Default | Meaning |
|---|---|---|
| fn_dbinit | none | Distribution file of the collapse depth D (m). Giving it enables instantaneous mobilization (requires `f_debris = 1`) |
| db_reltime | 0 | Time of mobilization (s). At or before the start time, the soil is mobilized at the first landform update |
| db_relsat | 1.0 | Saturation of the collapsed mass (0-1). Without the groundwater computation, λ·db_relsat·D is added to the surface water as the pore water of the mobilized depth D (both instantaneous mobilization and the slope stability test; with the groundwater computation the subsurface storage supplies the water) |
| f_slide | 0 | Infinite-slope stability test. 1: judge and mobilize, 2: judge only (requires `f_debris = 1`) |
| slide_c | 0 | Effective cohesion c' (Pa). 0 is on the safe side |
| slide_phi | 30 | Shear resistance angle of the soil φs (deg). 0 gives the default |
| slide_gamma | 18000 | Saturated unit weight γt (N/m³). 0 gives the default |
| f_slide_seep | 0 | 1: takes the seepage force from the total-head gradient (does not underestimate the safety factor of slopes under a lake; requires the groundwater computation) |
| f_slide_wet | 0 | 1: cells with Fs < 1 even without pore pressure (steps and the like) are not mobilized and are left to the angle-of-repose avalanching `f_repose` |
| f_slide_noflow | 1 | 1: cells under a dense mixture are not judged unless the mixture is thin compared with the judged layer. 0: every cell is judged |
| slide_dmax | 0 | Upper limit of the judged and mobilized depth (m). 0 = the whole soil layer |

`f_slide_seep`, `f_slide_wet`, `f_slide_noflow` and `slide_dmax` can be given only with the slope stability test (enabling them with `f_slide = 0` stops the run at start-up). Formulas and uses are in the [options](massflow.md#options-of-the-slope-stability-test) and the [depth limit](massflow.md#upper-limit-of-the-judged-and-fluidised-depth-slide_dmax) of the explanation.

### Hazard outputs

Output switches in &list_sysparam provide statistical fields representing sediment-hazard intensity (see also the
table in [Input and output](io.md)).

- `f_out_fs`: safety factor Fs distribution and its period minimum Fs9999 (slope failure hazard map; requires
  f_slide = 1 or 2)
- `f_out_dmax`: maximum flow depth h+hs, D9999 (debris flow inundation depth)
- `f_out_fmax`: maximum fluid force (ρm/ρw)·(h+hs)·V², F9999 (a standard indicator for building damage; includes the
  mixture density, and for water-only runs it equals the conventional u²h)
- `f_out_hs`: sediment column frames

If the hazard map is all you need, the recommended pair is **f_slide = 2 (judge only) with f_out_fs = 1**. With
f_slide = 1 the failures alter the terrain and groundwater, so the subsequent Fs field reflects the disturbed state
(Fs9999 still keeps the pre-failure hazard). The saturation ratio - a precursor indicator for shallow slope failure -
can be derived in post-processing as hg/(sy0·sd) from the Hg (`f_out_hg`) and Sd outputs. The operational warning
indicator itself - the JMA Soil Water Index - can be computed in a dedicated run ([Soil Water Index](swi.md)).

**Outputs for this section**: the sediment of the mixture in `Hs0001...`, the run maximum of the flow depth h + hs in `D9999`, the fluid force in `F9999`, the safety factor in `Fs0001...` and its run minimum `Fs9999` (`f_out_fs=1`, f_slide=1 or 2). The post-failure landform in `Z0001...`, the run minimum safety factor in the end line "slide min Fs". Build hazard maps with f_slide=2 ([Output and monitoring](#output-and-monitoring)).

## Rockfall and talus (f_rockfall)

How it works: [primer](landscape.md#cliff).

The cliffs of cap-rock mesas and buttes retreat with a vertical free face
because the undercut cap collapses and the fallen debris forms a talus that
protects the weak layer at the foot. A raster (one z per cell) cannot hold an
overhang, so the following rules approximate the process (the rules in detail:
[supplement](sediment.md#rockfall-and-talus-f_rockfall); developer.md sec. 48.7):

1. **Collapse**: the part of the free-face height (the step between neighbouring
   cells, or with `rf_rc` > 0 the drop measured with a window of radius r_c) above the
   critical height `rf_hc` moves from the high to the low cell (conservative). Measured
   over the window, the critical height does not depend on dx. The free-face height is
   measured independently of the slope aspect (`rf_iso` = 2; the critical slope is
   H_c/r_c on slopes facing along the axes and the diagonals, and in between within 0.5 %
   of it for the window version and within 8 % for the neighbour version; the window version
   measures the drop within the disc of radius r_c and reads the drop on the circle by
   interpolation, so even on a convex shoulder that steepens outward it does not read a slope
   descending diagonally too high; `rf_iso` = 1 converts the drops to the window cells to the
   distance r_c, so on a convex shoulder it reads a slope descending diagonally too high; the
   legacy measure, `rf_iso` = 0, reads a slope descending diagonally √2 times higher, so a
   conical hill collapses into a square pyramid.
   [Explanation](sediment.md#rockfall-and-talus-f_rockfall); to compare with earlier
   versions, see [§10 of the explanation](sediment.md#10-changes-that-altered-results-for-comparing-with-earlier-versions)).
2. **Talus**: the moved volume becomes talus thickness `ht` (output `Ht0001...`);
   talus at least `rf_hmin` thick also moves beyond its repose angle `rf_phi`.
3. **Protection**: the dry-slope erosion `f_splash` of talus-covered cells is
   multiplied by `rf_ftalus` (> 0) and takes the talus first. The cliff retreat is
   limited by the talus removal rate when rule 5 is used; with rules 1-4 alone the
   retreat rate depends only weakly on the talus erodibility
   ([examples/mesa](../../../examples/mesa/en/README.md)).
4. **Supported-face mode** (`rf_fface` >= 0; requires `rf_rc` > 0): the dry erosion of
   faces whose foot is covered by talus is multiplied by `rf_fface`, and the collapse
   becomes a column collapse at the top of the face; a vertical face retreats one
   column at a time.
5. **Undercut collapse** (`rf_uc` > 0; requires the supported-face mode and
   `spl_strata`): the top column falls once the bedrock of a foot softer than the
   column has been cut back by u_c since its last burial (H_c need not be tuned to
   the face height).

![Rules of rockfall and talus: free-face height, collapse, talus, protection, supported faces, undercutting](../../figs/geomorph_rockfall_en.svg)

The figure draws the rules above with grid columns. Panel (a) shows how the free-face height is measured (the step between adjacent cells, or the drop measured with a window; in a section along an axis, the drop to the lowest point in the window), (b) rules 1–3, (c) the order in which a vertical face retreats one column at a time under rule 4 (supported faces), (d) rule 5 (undercutting) and (e) which parameter belongs to which rule. Heights and thicknesses are illustrative, not computed results.

| Parameter | Default | Meaning |
|---|---|---|
| rf_hc | none (required) | Critical free-face height H_c (m); a structural quantity (rock-mass strength) |
| rf_phi | 35 | Repose angle of the talus (deg) (rock-debris talus 30-40 deg) |
| rf_relax | 0.5 | Strength of the relaxation (0 < value ≤ 1). As for repose_relax, each update shrinks the height difference across an edge by rf_relax/8 of the excess |
| rf_ftalus | 0.3 | Dry-erosion factor of talus-covered cells (> 0; 0 gives the default 0.3 and a negative value stops the run. 0 cannot be used because a cell with a trace of talus would never erode again). Retreat limited by the talus comes with rule 5 |
| rf_hmin | 0.01 | Minimum talus thickness h_min (m) that spreads at the repose angle; thinner talus stays in place (prevents traces of talus from scattering over the slope) |
| rf_rc | 0 | Radius r_c (m) of the window over which the free-face height is measured. 0 = step between neighbouring cells (depends on dx). Positive: drop measured with the window (how: rf_iso; independent of dx; about half to one cliff height) |
| rf_iso | 2 | How the free-face height is measured. 2 = disc: the window version takes the largest drop to the cells inside the disc of radius r_c and to 8 max(4, n) points on the circle of radius r_c (n = ⌈r_c/Δx⌉; the height of a point is bilinearly interpolated from the 4 cells around it) (even a convex shoulder does not read the diagonal drop too high); the neighbour version makes the critical height proportional to the edge length (diagonal H_c√2). 1 = the window version takes the largest drop to a window cell converted to the distance r_c (the drop to a cell farther than r_c is multiplied by r_c/distance; a convex shoulder reads the diagonal drop too high; the collapse takes about 0.8 times as long to compute as with 2); the neighbour version is the same as 2. 0 = legacy measure: lowest point of a square window / step between neighbouring cells (a slope descending diagonally is read √2 times higher, so the critical slope on the diagonal is 1/√2 of that on the axis). To compare with earlier versions, see [§10 of the explanation](sediment.md#10-changes-that-altered-results-for-comparing-with-earlier-versions) |
| rf_fface | -1 (off) | Supported-face mode (rule 4). >= 0 enables it (requires rf_rc > 0): dry-erosion factor of a face whose foot is covered by talus (0 = no erosion). The collapse becomes a column collapse |
| rf_uc | 0 (off) | Critical undercut u_c (m) (rule 5; requires rf_fface >= 0 and spl_strata): a column at the top of the face falls once the bedrock of a weaker foot has been cut back by this depth since the last burial. The overhang width a cap can carry (tens of cm to a few m); keep it below dx |
| rf_bedrock | 0 | Bedrock collapse. 1: cells whose soil sd <= 0 (bedrock) can be sources too, moved without the cap by sd (limestone walls undercut by dissolution, for example; text below and examples/tower_karst) |
| rf_bank | 0 | Bank mode (slump blocks of meandering channels; §84.17). 1: submerged steps (pool walls) do not collapse, the talus ht is also reduced by the outflow of bed load, bank erosion and avalanching (removal of the blocks; inflow does not become talus), and fixation f_fixation, if used, raises the critical height. Shielding of the foot is berode_hcover ([bedload banks](#bank-retreat-and-collapse), [supplement](sediment.md#bank-retreat-and-collapse)) |
| rf_frac | none | Required with mixed grain sizes (f_bedmix) and bedrock collapse (rf_bedrock = 1): class fractions of the debris produced from bedrock (one per class, summing to 1). Given data, no default. Not used when only the soil layer collapses (rf_bedrock = 0) ([Mixed grain sizes](#mixed-grain-sizes-f_bedmix)) |

**Bedrock and soil convention.** By default (rf_bedrock = 0) a cell with sd <= 0 is
non-erodible bedrock, as for dry erosion, bed load and angle-of-repose avalanching,
and the rock that may fall is given as a column of soil sd (examples/mesa gives the
whole plateau sd = 100 m and sets the hardness with spl_strata). Where the bedrock
z - sd itself changes, as with limestone dissolution `f_dissol`, set `rf_bedrock = 1`
so that bedrock collapses too. The source loses z (soil and talus go first), and the fallen material raises the
receiver's z, sd and talus ht by the same amount and can then move by the talus repose angle, dry erosion or bed
load. With the ledger of fines (`f_bedfines = 1`), the debris moved by bedrock collapse is treated as coarse
([ledger of fines](#ledger-of-fines-in-the-bed-f_bedfines)). Verification: the bedrock configuration of test/rockfall (param_bed.txt: a
plateau without soil collapses to the same z as the plateau with sd = 20 m).

**Combined with avalanching.** Avalanching `f_repose` keeps the steps to neighbouring cells no larger than tan φ_r·d
on slopes with soil, so with a critical slope of rockfall (H_c/Δx for the adjacent version, H_c/r_c for the window
version) at or above tan φ_r, hardly any rockfall occurs there. The window version and the supported-face mode move only
edges steeper than the talus angle of repose `rf_phi`, so the same holds when `repose_phi` ≤ `rf_phi`. A warning is
printed at startup for such settings (the computation does not change; the conditions and exceptions are under
"Combined with avalanching" in the [supplement](sediment.md#rockfall-and-talus-f_rockfall)). Verification: rep35 and
rep60 in [test/berode](../../../test/berode/en/README.md).

The change per edge and update is capped by `fluv_dzmax` (default 0.05 m; used even
without f_fluvial; the cap is applied at the flux stage, so conservation holds). The talus thickness
is restored automatically from the private file `geomorph_rockfall.dat`.

**Cliffs facing sea cells.** A cliff
facing sea cells (`fn_sw`) collapses into them and the fallen volume leaves the
system (the sea cell's z does not change; the limit of a sea cliff whose talus is
removed by waves; see "rockfall exported to sea cells" at the end of the run). The
window includes the z of sea cells, but the z of a sea cell cannot be set by
the user (it is forced to 0 when read and, with `fn_tide`, reset every step to the tide
level minus `hsea0`; see [tide](tide.md)). Without `fn_tide`, put the elevation datum at
sea level = 0 if the free face should end at the water surface; with `fn_tide` the bottom
of the window lies `hsea0` (default 1 m) below the tide level.

Verification: [test/rockfall](../../../test/rockfall/en/README.md) (collapse of a vertical
plateau: conservation, final height differences <= H_c, talus budget; also the
windowed, supported-face and sea-cell variants). Example:
[examples/mesa](../../../examples/mesa/en/README.md) (retreat of cap-rock cliffs with talus;
a steep edge plus a widening step in the supported-face mode, talus-limited
retreat with the undercut collapse; the cliff does not become vertical in either).

**Outputs of this section**: talus thickness `Ht0001...`, terrain `Z0001...`; the
final "rockfall moved ..." line gives the moved volume and the number of active edges,
and "rockfall exported to sea cells ..." the volume that fell into the sea.

## Moving bed layer / landslide tsunami (f_bedslide)

How it works: [primer](debris_flow.md#kin).

Driving head, buoyancy, Voellmy speed and flux distribution: [supplement](massflow.md#5-moving-bed-layer-f_bedslide).

Represents the failed mass as "a bed layer hb that moves as part of the terrain z (and the soil sd)" and runs it as
an inertia-free, friction-dominated flow (Voellmy law) from land into water. The difference from the debris-flow model
above (a mixture bound to the water column) is that **it runs underwater even where the water surface is flat**
(driving head Phi = z + (rho_w/rho_s) h; buoyancy reduces driving and friction together). Use it for debris
avalanches and sector collapses plunging into lakes or the sea, and for prescribed submarine landslides.

When the layer is transported, `hb`, `z` and `sd` change by the same amount while water depth `h` is kept. The
displacement of the water surface `z + h` feeds into the hydraulic computation (the moving-seabed approach; design in
docs/landslide_tsunami_plan.md). Configure the water domain, boundaries and initial level for wave propagation and
run-up in the case being studied. Represent the water body as a "solved sea" (no sea mask: real bathymetry plus an
initial water level f_htype=2, long-wave radiation f_bc_*=2 on the edges).

![Moving bed layer: bookkeeping, driving head and speed, collapse-depth geometry, hand-over from the mixture](../../figs/geomorph_bedslide_en.svg)

Panel (a) shows two cells before and after moving Δ of the layer: h is kept, so the water surface also moves by Δ. Panel (b) gives the driving head Φ = z + r h (Φ = z on land; under a flat water surface its gradient is (1 − r) times that of z) and the speed, (c) the shape of the collapse depth fn_bsinit ("How to give the failure surface" below), (d) the hand-over from the mixture and (e) the speed against the ground slope on land and under a flat water surface: the layer starts to move at the same slope μ in both and moves √(1 − r) times as fast under water. The sections are illustrative, not computed results.

### Usage

| Parameter | Default | Meaning |
|---|---|---|
| f_bedslide | 0 | 1 enables it (morfac=1 required) |
| fn_bsinit | - | Collapse-depth distribution D (m). May be omitted when release is solely by handover with bs_hplunge > 0. Release sets hb = min(D, sd) without changing z, sd or h |
| bs_reltime | 0 | Release time (s) |
| bs_rho | 2000 | Bulk density of the mass (kg/m³, pores included; buoyancy ratio r = 1000/rho_s). The default is representative of saturated soil and rock debris (r = 0.5). 0 uses the default and init prints the adopted value with "(default)" |
| f_bsres | 1 | Resistance law. 1: Voellmy (inertia-free; V = sqrt(xi hb (S - mu b))). 2 (Bingham) is reserved |
| bs_mu / bs_xi | 0.15 / 500 | Voellmy mu and xi (m/s²). The defaults are the values of [examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) (not calibrated against experiments or real events; values for the formula written with the horizontal gradient and the vertical thickness). Named separately from the mixture's db_mu/db_xi (with and without inertia, and a different form of the formula) |
| bs_vstop | 0.05 | Velocity threshold for stopping (m/s; hb of cells below it is fixed to the terrain; irreversible) |
| bs_tstop | 0 | Duration of slow motion required before fixing (s). 0 = immediate. To avoid false fixing during the ten-odd seconds in which the shoreline zone dewaters and the layer stalls on plunging, 10-15 s (longer than the dewatering) is recommended for plunging cases |
| bs_eps_s | 0.02 | Linearization width near yield (dimensionless slope; smaller means more subcycles) |
| bs_diagratio | 0.5858 | Diagonal share of the 8-direction partitioning (0 for 4 neighbors; for analytic comparisons) |
| bs_cfl / bs_nsubmax | 0.4 / 10000 | Safety factor and cap of the subcycling |

The minimal input to "just give a collapse-depth map and run" is
`f_bedslide = 1` and `fn_bsinit` (material and calibration values at
the defaults above; the adopted values are printed at run time, so
always review them against your case. Make the soil depth sd0 at least
the collapse depth).

**How to give the failure surface**: give fn_bsinit as a "planar slip
surface that daylights at the slope foot" (depth going to 0 toward the
foot). A box of constant depth becomes a pit with a wall on the
downstream side and the mass cannot leave it (a surface-slope-driven
inertia-free flow cannot climb a step - the same holds for the
debris-flow model).

Release marks part of the existing soil as movable; it does not add a mass
above the terrain. When the stopping condition is met, `hb` is set to zero
while `z` and `sd` stay unchanged, so the stopped mass remains in the terrain.
Handover from the mixture (`bs_hplunge`; [below](#handover-from-the-debris-flow-model)) is a separate operation; the rule that
`h` is kept applies to layer transport.

**Run time**: the layer advances in small steps (subcycles) within the
water time step to satisfy its stability conditions (advection and a
diffusion-type condition near yield), so while the mass is moving the
**total run time is about 1.5-2.5 times** (in
[examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) the run that hands the debris flow over to
the layer takes 1.5-1.7 times as long as the mixture-only run). This is not an anomaly. At the end,
"bedslide subcycles total = ... over ... active updates (max ... per update; ...)" on the screen reports the count.
If the count is extreme or the run stops on exceeding bs_nsubmax, the
first remedy is a larger bs_eps_s (0.02 → 0.05) (mechanism and order of
remedies in developer.md §61.10).

Working example: [examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md)
(a debris avalanche, debris flow → handover, mixture only, and a
submarine landslide on the same terrain, with figures and the reasons
for the settings).

**Outputs for this section**: the layer thickness `Hb0001...` and speed `Vb0001...` are automatic. At the end the screen shows "bedslide released ... plunged ... stopped ... still moving" (volumes), "bedslide plunge speeds" (when material was handed over; mixture and layer speeds at hand-over) and "bedslide subcycles total". Restart in `geomorph_bedslide.dat` ([Output and monitoring](#output-and-monitoring)).

### Properties to be aware of (deliberate simplifications)

- Inertia-free: it moves at terminal velocity right from release (the 10-20 s acceleration phase is omitted).
  **The direction of the bias flips with the case**: for a submarine landslide released underwater the near-field
  wave is on the high side; for a fast plunge from land the layer drops at once to its underwater terminal velocity,
  so the near-field wave is on the low side (remedy in
  [handover from the debris-flow model](#handover-from-the-debris-flow-model) below). Stopping is immediate on
  yield (bs_tstop can require a duration).
- The surface of a layer that has not stopped spreads until its slope
  falls below mu (it also flows back into the scar under its own
  weight). A small mu spreads thin.
- No water drag or added mass (fold them into xi). No non-hydrostatic
  or dispersive effects (SWE).
- Along walls, the 8-direction partitioning produces a boundary layer of
  reduced throughput (closed within the row for grid-aligned walls,
  spreading inward for 45-degree walls). Harmless at the edges of real
  terrain, but mind the section location in narrow idealized flumes.

### Handover from the debris-flow model

Run the flow on land with the debris-flow model (mixture hs, with inertia) and, in cells with ponded depth
h >= `bs_hplunge`, convert hs to bulk volume hs/(1-lambda) and move it to the bed layer hb (on land = debris-flow
model, underwater = bed layer). The surface height conserves the solids; the pore fraction is buried from the water
column with f_dbwet=1, moves from the water column to subsurface storage with 2 (with 3 the retained water is also
taken from the water column), or raises the surface with 0. The mixture's momentum is lost (the layer has no
inertia).

| Parameter | Default | Meaning |
|---|---|---|
| bs_hplunge | 0 | Ponded-depth threshold (m) for the **handover** from the mixture (hs of the debris-flow model) to the bed layer. 0 = none. Needs f_debris=1. When given, fn_bsinit may be omitted (the trigger is the handover only) |
| f_bsvplunge | 0 | Velocity condition of the handover. 1 hands over only after the mixture has slowed to the terminal velocity of the bed layer after handover (the momentum of a fast plunge is passed to the water column while still a mixture; recommended for fast plunges from land) |
| f_bsplunge | 0 | Ponded depth used for the handover test. 0: the current depth h, 1: the still-water depth (initial surface minus the current bed z; only cells initially wet). Use 1 to hand over even when the shoreline zone dewaters temporarily on plunging |

- Right after plunging, the water of the shoreline zone is pushed offshore and dewaters temporarily, and the layer
  stalls. With `bs_tstop = 0` it is fixed there and a lobe is left on the shoreline, so combine with `bs_tstop`
  (10-15 s).
- The part of the mixture arriving during dewatering that is left behind because it is below `bs_hplunge` can be
  reduced with `f_bsplunge = 1` (test with the still-water depth).
- For a fast plunge from land, use `f_bsvplunge = 1` and check the size of the bias with "bedslide plunge speeds"
  (mixture and layer velocities at handover, printed on the screen at the end).
- A dry large-scale collapse is more naturally given as a bed layer from the start with fn_bsinit.

In [test/bedslide](../../../test/bedslide/en/README.md) configuration 4, without handover (mixture only) the
material piles up near the shoreline and never reaches the lake bottom, whereas with handover it runs to the flat
lake bottom and deposits there.

## Wave-driven longshore transport (fn_wave)

How it works: [primer](coastal_sediment.md#longshore).

A delta built by river sediment alone has either a shoreline made ragged by lobes and distributaries
(a single realisation) or the shape of a fan (the ensemble mean). Arcuate and cuspate deltas and the smoothing of
the shoreline come from the **longshore transport** that waves drive in the
surf zone (the shape is set by the ratio R = Q_r/Q_w of the river's sand supply to
the largest amount the waves can carry away on both sides of the mouth; design: [docs/wave_plan.md](../../wave_plan.md),
Japanese; decision: developer.md §84.15). This simple mode does not solve the
waves (solving the waves for process-based transport is `f_wfsed` in the next
section; how to choose between the two is tabulated in the
[coastal wave field chapter](wavefield.md#wave-field-or-wave-driven-longshore-transport-fn_wave)). Give the offshore wave (significant height H0, period T, direction of travel
phi0) in `fn_wave` (&list_wave) and every landform update does the following.

1. The breaking depth H_b/gamma (H_b = 0.39 g^{1/5} (T H0^2)^{2/5}, gamma = 0.78)
   defines the surf zone: wet cells with depth h <= H_b/gamma.
2. The shoreline orientation of each surf-zone cell is the gradient of the
   smoothed depth (radius `wave_smooth` cells); no shoreline vector is kept.
   Cells where the waves travel away from the shore, and flat cells with a bed
   slope below `wave_smin`, are excluded.
3. Exposure: the wet cells deeper than the surf zone are sources (exposure 1), and each
   cell takes the value of its neighbour on the side the waves come from (up-wave), so the
   exposure propagates one cell per update in the direction the waves travel (it stops at
   dry cells and at the sea mask; a cell whose up-wave neighbour is outside the domain is
   exposed), so
   no waves act in the lee of the delta, in bays or inside channels (no
   diffraction; after a change of direction the exposure takes about as many
   updates as the surf zone is wide in cells to reach the shore again; see
   "When the direction of the waves changes" below).
4. The deep-water CERC formula Q_s = K2 H0^{12/5} T^{1/5} cos^{6/5}(alpha)
   sin(alpha) (alpha = angle between the wave direction and the onshore normal;
   Ashton & Murray 2006[^am06], K2 = 0.34) is divided by the surf-zone width to give a
   shore-parallel flux, applied to the bed as fluxes on the grid-axis edges
   (the supply limiter and conservation are shared with bed load; the cap per edge and
   update `fluv_dzmax` is not applied). Nothing moves
   across an edge whose supplying cell is dry or whose receiver's ground is at or above
   the supplier's water surface (so nothing is carried onto a dry beach, and the retreat
   of a dry beach is the task of `f_repose`).

![Wave-driven longshore transport: the four steps of one landform update](../../figs/geomorph_wave_en.svg)

Panel (a) is an illustrative delta shoreline showing the surf zone, the angle α between the wave direction and the shoreward normal (opposite to the offshore normal n̂), the shadow behind dry land upwind (exposure 0), the river-mouth rule wave_vmax and the direction of the alongshore flux (shadow and flux evaluated for the drawn shoreline with the steps above). Panel (b) is the angle dependence of the deep-water CERC formula: waves at angles below that of the maximum flux (about 42°) smooth shoreline bumps, waves at higher angles make bumps grow. Panel (d) relates the breaking depth H_b/γ to the offshore wave height and period (place any sea mask well offshore of it) and (e) gives the flux factor behind a submerged bar.

| parameter | default | meaning |
|---|---|---|
| f_wave_longshore | 1 | longshore transport in the surf-zone band; 0 = inactive even with fn_wave |
| f_wave_shadow | 0 | partial shadowing by submerged bars: the exposure becomes a transmission factor and the flux in the lee of a bar is reduced by (h_crest/h_trough)^{5/2} (the lee rests, sand piles at its updrift edge, erosion downdrift). Identical to off on a monotonically shoaling beach |
| wave_h0, wave_t, wave_dir | none / none / 0 | offshore significant height (m), period (s), direction of travel (deg counter-clockwise from +x (east), north = 90). Height and period are required without the series `wave_val` (values ≤ 0 stop the run); a time series takes precedence |
| wave_val(1:4,k) | - | time series (time (min), H0, T, direction); linear interpolation, end values held; H0 = 0 means calm |
| wave_clock | 1 | clock of the series: 1 = morphological time (hydraulic time x morfac: a wave climate), 0 = hydraulic time (a storm whose duration is hydraulic and acts morfac times longer on the bed) |
| wave_k2 | 0.34 | coefficient K2 of the deep-water CERC formula (m^{3/5} s^{-6/5}); K = 0.39, gamma = 0.78 |
| wave_gamma | 0.78 | breaker index gamma |
| wave_smooth | 2 | smoothing radius of the depth for the shoreline orientation (cells, 1 or 2; when wave_lsm = 0) |
| wave_lsm | 0 (cell-radius kernel) | smoothing length σ (m) of the depth for the shoreline orientation; > 0 switches to a multi-pass kernel normalized over wet cells. 2Δx or more, up to about a quarter of the surf-zone width. **Recommended** |
| wave_bslp | 5 | with wave_lsm > 0: coefficient β of the local slope term (smooths irregularities shorter than σ; 0 removes the term) |
| wave_smin | 1e-3 | lower bound of the bed slope that defines a shoreline orientation |
| wave_vmax | −1 (off) | river-mouth rule: cells with \|V\| above this (m/s) are neither a wave source nor surf zone (shadow). Required at river mouths with a mobile bed |

**Usage**: bed load `f_fluvial = 1` is required (longshore transport rides the
bed-load path). It cannot be combined with the wave-driven flow (`wf_flow` ≥ 1) or the sediment
transport (`f_wfsed`) of the [coastal wave field](wavefield.md) (the run stops at the start: the CERC
transport already includes the transport by the wave-driven longshore current, so it would be
counted twice). Represent the sea as ordinary cells + an initial water level
([river-mouth deltas](geomorph_applications.md#2-river-mouth-deltas) on the applications page). Low-angle waves (|alpha| < about 42 deg) smooth the
shoreline (diffusion), high-angle waves grow the bulges (spits, asymmetric
cusps). For a delta the shape follows the ratio of the river supply Q_r to the largest amount Q_w
that the waves can carry away on both sides of the mouth (the sum of the maxima of Q_s to the left
and to the right; for a single wave direction, twice the Q_s at alpha of about 42 deg);
R = Q_r/Q_w < 1 tends to a cuspate delta (Nienhuis et al. 2015[^nienhuis15]). Q_r counts the
sediment that stays near the shore (mainly sand); counting the mud as well overestimates R. Storms go in
`wave_val`, a wave climate in the constants.

**Limits**: shadowing is the simple exposure field (no diffraction), and
cross-shore transport (beach face, barriers, dunes), wave set-up and rip
currents, the cross-shore distribution inside the surf zone and directional
spectra are not represented. Any water deeper than the surf zone is a wave
source (a lake gets waves too), so mask water bodies that are not meant to or
put them in the lee. All water shallower than the breaking depth is treated as surf
zone, including shoals away from the shore. The CERC formula gives the amount of sand
carried by the whole surf zone along a shore, so read ridges that line up on a shoal of
sediment deposited offshore as apparent (notes of the example
[delta](../../../examples/delta/en/README.md#notes)). The CERC formula is for sandy
beaches, but on a bed that contains mud (the fines ledger `f_bedfines`) the same amount
is moved with the composition of the bed. Mud deposited along the shore therefore moves
in the same way as sand: ridges of mud alone can form (in stage 4 of the example
[delta](../../../examples/delta/en/README.md) the outer part of the spit is mud alone), and where
the side of the domain is a wall the mud piles up in front of it. Waves
stirring the mud and keeping it from settling are represented by the wave-field
transport `f_wfsed`.

**Restart**: the exposure follows from its values at the previous update, so it is part of the
saved state (`geomorph_wave.dat`). A [restarted](restart.md#agreement-with-an-uninterrupted-run)
run agrees with an uninterrupted one. When a run starts from a saved state without this file
(saved by a run without the longshore transport, or by an earlier version), a message appears on
the screen and the exposure starts from 0, as in a new run. The transport is too small until the
exposure has spread to the shore.

**When the direction of the waves changes**: the exposure spreads by only one cell per update, so
after a change of direction the shadow of the former direction remains near the shore for about as
many updates as the surf zone is wide in cells. On a shore in the lee of islands, jetties or
submerged bars, frequent changes of direction leave this delay in the bed. In a trial with an
island in a surf zone about 17 cells wide, the bed was compared with that of a computation that
spreads the exposure all the way to the shore at every update. It differed by up to 1 cm (2 % of
the sum of the absolute bed changes; mainly from the start of the run, while the exposure spreads
from 0) when the direction did not change, by up to 11 cm (6 %) when it changed every 200 updates,
and by up to 22 cm (22 %) when it changed every 60 updates. The total transport differed by about
1 % in all of them. On such a shore, let each direction last at least 10 times the width of the
surf zone in cells × `dt_geomorph` (also × `morfac` with `wave_clock = 1`). The 200 updates of the
trial are about 12 times.

**Relation to the sea mask**: the cells of the sea mask (fn_sw) are neither a wave
source nor part of the surf zone (exposure 0), and no longshore transport enters
or leaves them. In the depth smoothing that takes the shoreline orientation, the
cell-radius kernel (wave_lsm = 0) counts them as land (depth 0), and the kernel of
wave_lsm > 0 leaves them out like dry cells. Place the edge of the sea mask well offshore
of the breaking depth H_b/γ (where a cell next to the edge is inside the surf zone, waves
coming from the side of the sea mask give it exposure 0, and with wave_lsm = 0 the edge
is read as a shoreline).

**Recommended settings**:

- Give the smoothing length `wave_lsm` (2Δx up to about a quarter of the surf-zone width). The
  default 0 is the kernel of cell radius `wave_smooth`, with which bars line up at the grid
  spacing under high-angle waves.
- `wave_vmax` is required at river mouths with a mobile bed (a value between the river's flow
  speed and the speed on the shoreline band). It keeps a channel deeper than the breaking depth
  from becoming a wave source and diverging.
- Use `f_wave_shadow = 1` to reduce the flux in the lee of submerged bars.
- The local slope term `wave_bslp` is ENCflow's own term for smoothing irregularities close to the grid spacing. Where the
  irregularities of the shoreline grow, as at a delta, compute with both the default 5 and 0 (no term) and look at the
  difference in shape: the area of the land and the shape of the front depend on this coefficient (notes of the example
  [delta](../../../examples/delta/en/README.md#notes)).

The reasons and verification are in the [supplement](sediment.md#wave-driven-longshore-transport-fn_wave).

**Output of this section**: landform change in `Z0001...` (`f_out_z=1`); the
final warning reports the solid volume carried through edges by longshore
transport and the number of surf-zone cell-updates. Verification:
[test/wave_shore](../../../test/wave_shore/en/README.md) (a shoreline perturbation decays under
low-angle waves at 1.03 times the rate of the linear theory of Ashton & Murray and grows under
high-angle waves (the growth rate is 0.80 times the theory); disabled, the run does not change;
a run saved and restarted on the way is byte-identical to the straight run).

## Stirring and transport by the coastal wave field (f_wfsed)

How it works: [primer](coastal_sediment.md#profile).

With the [coastal wave field](wavefield.md) (`fn_wavefield`) enabled, `f_wfsed = 1`
lets the wave field move bed load and suspended load. The orbital velocity of the
waves stirs the sand (the dimensionless shear stress becomes the maximum
wave–current shear stress of Soulsby 1997), and the sand is carried by the
Eulerian mean velocity of the wave-driven flow (longshore current, undertow) and
by the onshore velocity of wave skewness and asymmetry. Because the waves are
solved, the shoreline orientation, exposure and river-mouth rule (the
simplifications of fn_wave above) are not needed; refraction and breakwater shadows
come from the wave field (the blocking of waves by river-mouth flow needs
`f_wf_current = 1`, which lets the flow act on the waves). For the use, output and
verification see [action on sediment](wavefield.md#action-on-sediment-f_wfsed) in the
coastal wave field chapter; the formulas and the basis of the coefficients are in
[Coastal wave field explained](wavefield_models.md#8-action-on-sediment-f_wfsed).

| Parameter | Default | Meaning |
|---|---|---|
| f_wfsed | 0 | 1: stirring and transport by the wave field (requires `fn_wavefield`, and `f_fluvial` or `f_suspend`) |
| wfsed_facsk | 0.1 | Coefficient f_Sk of the onshore transport velocity of wave skewness (calibration; 0 removes the skewness term) |
| wfsed_facas | 0.1 | Coefficient f_As of asymmetry (calibration; 0 removes the asymmetry term) |
| f_wfsed_turb | 0 | 1: stirring by the turbulence of wave breaking (adds the near-bed turbulence k_b to the stirring orbital velocity as √(u_rms² + 1.45 k_b); the form of turb = wave_averaged of XBeach; requires `f_wfsed = 1`) |
| f_wfswash | 0 | 1: swash-zone transport (net cross-shore and longshore transport on the shoreline faces; Larson et al. 2004, Larson & Wamsley 2007, runup from Stockdon et al. 2006; requires `f_wfsed = 1` and `f_fluvial = 1`) |
| wfswash_tanbe | (required) | equilibrium foreshore slope tanβ_e (0 < tanβ_e < tan φ_m) |
| wfswash_kc | 1.6e-3 | cross-shore transport coefficient K_c (calibration; the representative value for fine sand of Larson et al. 2004) |
| wfswash_kl | = K_c | longshore transport coefficient K_l (calibration; 0 = no longshore transport) |
| wfswash_phim | 30 | friction angle of a moving grain φ_m (deg) |

It cannot be used together with the longshore transport of fn_wave
(`f_wave_longshore = 1`; the run stops at the start so that the same transport is
not counted twice), nor with debris flow (`f_debris`), bedrock incision (`f_rockinc`),
mixed grain sizes (`f_bedmix`), the resistance partition `f_taupart = 2`, the step cap
`fluv_stepcap = 1` or the 8-direction distribution of the bed load `fluv_route = 1` (the run stops at the start. For bedrock incision, whether the availability
of a thin alluvial layer applies to the wave-stirred bed load is not decided yet; mixed sizes
do not carry the wave stirring per class; f_taupart = 2 has no partition for the combined
wave-current shear; fluv_stepcap = 1 has no step-cap path for the wave-driven bed load, and
fluv_route = 1 has no path that distributes the wave-driven bed load along the water edge fluxes; when `fluv_route` is not
written, it becomes 0 automatically).

The phase-averaged wave field stops before the shoreline, so the swash-zone transport
that piles up the sand of the shallows above the shoreline (to the height the swash
reaches) is added with empirical formulas by `f_wfswash = 1` (it acts on the shoreline
faces only; it piles up if the foreshore is milder than the equilibrium slope and cuts
back if steeper). Its use is described in
[swash-zone transport](wavefield.md#swash-zone-transport-f_wfswash) of the coastal wave
field chapter, and the formulas, coefficients and the mapping to the grid in
[Coastal wave field explained](wavefield_models.md#9-swash-zone-transport-f_wfswash). It
cannot be combined with bedrock incision (`f_rockinc`).

## Long-term landform evolution (f_wthr / f_uplift)

How it works: [primer](landscape.md#balance) for uplift, [primer](landscape.md#soil) for weathering. Soil production
function and uplift: [supplement](sediment.md#7-bedrock-weathering-and-uplift-f_wthr--f_uplift).

Processes for millennial-scale landform evolution experiments (used in
combination with morfac and restart chains).

Weathering keeps `z` fixed and increases `sd`, lowering the soil base `z − sd`.
The production rate decays exponentially with soil depth; weathering is
not limited to bare rock. Uplift / subsidence shifts `z` while keeping `sd`,
so the soil base shifts by the same amount.

| Parameter | Default | Meaning |
|---|---|---|
| wthr_p0 | 50 | Soil production rate on bare bedrock (mm/kyr). The middle of the literature range 0.01-0.1 mm/yr |
| wthr_sdstar | 0.5 | Decay depth of production (m) (an exponential law: the thicker the soil, the slower the weathering) |
| fn_wthr | "" | Distribution of the multiplier of the soil production rate (production rate = wthr_p0 × multiplier, at least 0). It gives differences in lithology; cells with 0 do not weather (for example the bedrock of a mountain stream). Unset = 1 everywhere. Requires `f_wthr = 1` |
| uplift0 | 1.0 | Uplift rate (mm/yr). Negative for subsidence. The lower end of representative orogenic values |
| fn_uplift | "" | Distribution of the uplift multiplier (uplift rate = uplift0 × multiplier). 0 at the outlet cells fixes the base level, negative values lower it. Unset = 1 everywhere. Requires `f_uplift = 1` |

The minimal input to "just let the landscape evolve" is `f_wthr = 1`
(+ `sd0`) and `f_uplift = 1`, with `f_creep = 1` for the slopes,
`f_fluvial = 1` for the rivers, and `morfac` (acceleration of geomorphic
time). The defaults are quantities on year-to-millennium scales, so first
choose the landform duration to represent. For a fresh run with complete update
intervals, it is `(tt − t0) × morfac / (365.25 × 86400)` years. See
"[Run control](#run-control-common-to-all-processes)" for conversion using the actual update count.

**Outputs for this section**: soil depth `Sd0001...` (grows by weathering) and ground `Z0001...` (rises by uplift). Read them in morphological time: the hydraulic time t(s) of FILENUMBER.csv × morfac / (365.25 × 86400) is the elapsed years ([Output and monitoring](#output-and-monitoring)).

## Bedrock incision by flowing water (f_rockinc)

How it works: [primer](landscape.md#bedrock). Formulas and sources: [supplement](sediment.md#bedrock-incision-by-flowing-water-f_rockinc).
The master design record is docs/mountain_stream_plan.md (developer.md §89).

This is the process by which the flow cuts the bedrock beneath a thin
alluvial layer (the mobile layer `sd`), as in the bedrock channels of
mountain streams. The bedrock surface is represented by `z − sd`; no new
state variable is introduced.

- **Plucking**: when the bed shear stress τ_b exceeds the threshold τ_c,
  bare rock is eroded at the rate k_p (τ_b/τ_c − 1)^m. The plucked rock
  becomes a mobile layer of the same thickness (`sd` increases and `z` does
  not change; the same 1:1 conversion as weathering).
- **Abrasion** (tools effect): the transported gravel strikes and wears the
  bedrock. The abrasion rate of bare rock is β q_b (1 − exp(−sd/H*)) (q_b is the
  bedload capacity of the cell, and the bracket is the availability = the amount
  of gravel striking the bed). The worn material leaves the system as fines
  (`z` is lowered) and is not added to the cover.
- **Cover**: the thicker the mobile layer, the less the bedrock is eroded
  (both plucking and abrasion are multiplied by the exposure exp(−sd/H*), where
  H* is `rock_hstar`). In a steady state, the incision rate by abrasion is
  hump-shaped in the transport rate (largest at transport rate / capacity = 0.5,
  and 0 with full cover at 1 and above).
- **Thin-layer transport**: the outflow of bedload is multiplied by the
  availability 1 − exp(−sd/H*). A thin gravel layer is not carried at the
  full capacity, and in a steady state the cover fraction equals
  "transport rate / capacity"
  ([supplement](sediment.md#bedrock-incision-by-flowing-water-f_rockinc)).
  With `f_rockinc = 1` the bedload transport of a thin alluvial layer changes
  by this factor even in cells where the bedrock is not eroded
  (τ_b ≤ τ_c, or `fn_rock` is 0).

![Bedrock incision by flowing water: plucking, abrasion, cover, thin-layer transport, and rock erosion by debris flows](../../figs/geomorph_rockinc_en.svg)

Panel (a) shows the four actions in one channel cell, (b) the exposure and availability, (c) the steady abrasion rate forming a hump against supply / capacity (tools and cover), and (d) the equation of the rock erosion by debris flows in the subsection below and the conditions for the cells where it acts. The curves in (b) and (c) are the expressions of the text; the section is illustrative.

| Parameter | Default | Meaning |
|---|---|---|
| f_rockinc | 0 | 1 enables it (`f_fluvial = 1` is required, or `f_debris = 1` for the debris-flow term) |
| rock_kp | 0 (= no plucking) | Plucking rate coefficient (m/s): the incision rate of bare rock at τ_b = 2τ_c |
| rock_tauc | none (required when rock_kp > 0) | Plucking threshold τ_c (Pa) |
| rock_m | 1.0 | Plucking exponent m |
| rock_beta | 0 (= no abrasion) | Abrasion coefficient β (1/m). A guide is the match with the model of Sklar & Dietrich in §7 of the [supplement](sediment.md) (inversely proportional to the square of the rock tensile strength) |
| rock_hstar | none (required, > 0) | Cover length H* (m): a measure of the relief of the bedrock surface. Shared by the exposure and the availability |
| fn_rock | "" | Distribution of the erodibility multiplier of the bedrock (≥ 0; 0 = not eroded = fixed bed, structures). Unset = 1 everywhere |

At least one of `rock_kp` and `rock_beta` must be positive (the run stops if
both are 0). `rock_kp`, `rock_tauc` and `rock_beta` are calibration values
without a standard value in the literature, so they have no defaults. τ_b is obtained from the same
Manning closure as bedload (the depth and velocity of the cell).

To start from bare rock, give a soil-depth file of zeros
(`f_sdtype = 1`, `fn_sd`); a uniform value `sd0 = 0` cannot be used. A restart
from a save whose soil depth is zero everywhere stops in the other
landform-change configurations as a configuration mistake, but with
`f_rockinc = 1` it is accepted as a legitimate bare-rock state (an information
message only). An
incision experiment needs relative uplift, so combine uplift `f_uplift = 1`
with the distribution `fn_uplift` (0 at the outlet cells = fixed base level),
and set the outlet row to 0 (not eroded) with `fn_rock` (T8 of
[test/rockinc](../../../test/rockinc/en/README.md) checks the steady
longitudinal profile in which uplift and incision balance in this way, and T11
the steady slope with a supply at the head added: more supply steepens it
through the cover).

**Time step**: plucking integrates the exposure exactly, so it is stable
regardless of `dt_geomorph` and `morfac` (self-cover limits the thickness
added in one update). The outflow of bedload from a thin layer advances
explicitly, so if "max thin-layer drainage rate x dts" printed at the end
exceeds 0.5, lower `dt_geomorph` or `morfac` (a guideline for the cover
dynamics not to depend on the update interval).

**Combinations**: it cannot be combined with `f_bedslide`,
the subgrid channel width `fn_width`, nesting, wave-driven longshore transport
(`f_wave_longshore`), the stirring and transport by the coastal wave field (`f_wfsed`),
mixed grain sizes (`f_bedmix`) or the resistance partition `f_taupart = 2` (the run stops at the start). In `f_debris` runs only the debris-flow term below is used. When combined with `f_suspend`,
`f_bedfines = 1` is recommended (it prevents the plucked coarse material
from being entrained as suspended load). Small long-term increments are
involved, so a double-precision build is recommended.

**Caution on steep slopes**: with the default `f_opening_dynamic = 3`, τ_b agrees with the
uniform-flow balance within 0.01 % even on steep slopes (T9 of
[test/rockinc](../../../test/rockinc/en/README.md)). If you set `f_opening_dynamic = 2`
explicitly, τ_b comes out larger the larger the grid spacing × slope is relative to the depth
(28 % at slope 0.2), so calibrate `rock_kp` and `rock_tauc` including this bias (the bias for each
slope is in the [supplement](sediment.md#bedrock-incision-by-flowing-water-f_rockinc)).

**Outputs for this section**: cumulative incision `Ri0001...` (total plucked
and abraded thickness, m; uplift and weathering are not included). The bedrock
surface is Z − Sd. At the end, the volume of plucked bedrock (bulk) and the
volume of fines exported by abrasion "rock incision: plucked ... m3 ...,
abraded ... m3" are printed, together with the maximum increment per update /
H* and the maximum thin-layer drainage rate × dts. Restart uses
`geomorph_rockinc.dat` (cumulative incision)
([Output and monitoring](#output-and-monitoring)).

Examples: [examples/bedrock_cover](../../../examples/bedrock_cover/en/README.md)
(the amount and timing of supply, the initial cover and the retreat of a step,
compared in incised channels one cell wide placed side by side) and
[examples/mountain_valley](../../../examples/mountain_valley/en/README.md)
(weathering and creep on the hillslopes coupled with bedrock incision in the
stream of a rising V-shaped valley: the steady valley and the response to a
base-level fall; a model for converting time by giving the coefficients of the
continuous processes multiplied by the inverse of the intermittency factor; the
supplements cover the resistance partitioning on steep gravel beds and the
comparison of constant supply and pulses with the same mean).

### Rock erosion by debris flows (rock_kdb)

Equations and sources: [supplement](sediment.md#bedrock-incision-by-flowing-water-f_rockinc).
The design master is docs/mountain_stream_plan.md §12 (developer.md §89.18,
in Japanese).

In debris-flow event runs (`f_debris = 1`, `morfac = 1`), the flowing mixture
erodes the rock. With `f_debris = 1`, `f_rockinc = 1` uses this term only (the fluvial
`rock_kp` and `rock_beta` are 0), and `rock_kdb > 0` and `rock_taucdb > 0` are required
(`rock_kdb > 0` without `f_debris` stops the run).

- **Erosion law**: when the quasi-static driving stress τ_d = ρ(1 + sC) g_e h_t tanθ
  exceeds the threshold τ_cd, bare rock is eroded at k_d (τ_d/τ_cd − 1)^m_d.
  h_t = h + h_s is the mixture flow depth, θ the bed slope in the flow direction
  (downslope only) and g_e the effective gravity of the momentum equation. In
  steady uniform flow τ_d equals the basal shear of the resistance law, whichever
  resistance law (`f_dbres`) is chosen.
- **Cells that erode**: only wet cells with a dense mixture (C ≥ `db_cmin`) that
  is moving (|V| ≥ `db_vstop`). Dilute tails, clear water and stopped masses do
  not erode.
- **Product and cover**: the eroded rock becomes a mobile layer of the same
  thickness (`sd` increases, `z` unchanged); the erosion–deposition formula
  (`f_dbed`) decides whether the flow entrains it or it stays as cover. The cover
  uses the same exposure exp(−sd/H*) as flowing water and shares `rock_hstar` and
  `fn_rock`.
- **Not combined with the fluvial terms**: in debris-flow runs set `rock_kp` and
  `rock_beta` to 0 (the run stops otherwise). Incision by floods belongs to the
  flood runs, so that the calendar accounting is not mixed.

The equation and the conditions for the cells where it acts are sketched in panel (d) of [the figure above](#bedrock-incision-by-flowing-water-f_rockinc).

| Parameter | Default | Meaning |
|---|---|---|
| rock_kdb | none (required with f_debris = 1) | Rate coefficient k_d (m/s): the lowering rate of bare rock at τ_d = 2τ_cd. A positive value without `f_debris` stops the run |
| rock_taucdb | none (required with rock_kdb > 0) | Threshold τ_cd (Pa) |
| rock_mdb | 1.0 | Exponent m_d |

`rock_kdb` and `rock_taucdb` are calibrated values without standard values in the
literature. A bedrock lowering of mm to cm per debris flow has been reported
(references in the supplement; checked against the abstracts). The threshold
decides how strongly the erosion concentrates in steep reaches (in the comparison
of docs/mountain_stream_plan.md §12.4, 1 kPa nearly confined it to reaches steeper
than 0.2). Set `db_cmin` within (0, C*) (0 stops the run). The single-layer
mixture does not resolve the bouldery front, so the erosion concentrated at the
front in observations is calibrated into the coefficient of the whole event.

**Alternating with long-term flood runs**: connect debris-flow event runs and
flood runs (`morfac > 1` or the intermittency conversion) with
`f_state_restore = 2` (a new time axis; dt may change). With `f_rockinc = 1` in
both, the cumulative incision `Ri` continues. Disable uplift, weathering and creep
in the event runs (the calendar is counted by the time of the flood runs; this is
not enforced).
A worked example of the
alternating runs is the supplement (long-term chain) of
[examples/debris_bedrock](../../../examples/debris_bedrock/en/README.md) (`Run_chain.sh`
alternates floods and debris flows and writes values from the save after each stage;
the steady slope by debris-flow frequency).

**Restoring a save with h_s**: When a save with h_s > 0 is restored into a configuration without a
process that carries the solids of the flow h_s (`f_suspend`, `f_debris`), the
initialization deposits them on the bed in place (z and sd rise by h_s/(1 − λ),
h_s = 0; the solid ledger is unchanged; there are no fines, so they count as
coarse). The deposited solid volume is printed as "the restored flow carried solids
(hs) ... deposited ... m3 (solid)". In a mixed-size configuration (`f_bedmix`), a state
saved with the debris-flow coupling (it holds the column of each class of the solids of the
flow) has its columns deposited on the bed in place with their composition (with `f_suspend`
enabled, class 1 stays in the flow as suspended load and only classes 2 and above are
deposited). For a state without the per-class columns the composition of h_s cannot be
decided, so the run stops at initialization (with `f_suspend` enabled, h_s stays in the flow
as class 1).
In configurations without landform change (no `fn_geomorph`), h_s stays in the flow.

**Outputs for this section**: the debris-flow part is added to the cumulative
incision `Ri0001...`. At the end "rock erosion by debris flows: eroded ... m3
(bulk, into the mobile layer sd)" (the bulk volume of eroded rock) and the maximum
increment per update / H* are printed. Checked in
[test/dbrock](../../../test/dbrock/en/README.md) (analytical self-cover solution,
invariance to the update interval, the concentration and velocity gates,
conservation in a closed box, input errors). Example:
[examples/debris_bedrock](../../../examples/debris_bedrock/en/README.md) (the
erosion by one debris flow in a stream whose slope eases in steps; the effects of
the resistance law, the cover and the threshold, and a comparison with a
clear-water flood with the same discharge).

## Limestone dissolution (f_dissol)

How it works: [primer](landscape.md#cliff). Formula and typical rates: [supplement](sediment.md#limestone-dissolution-f_dissol).
The design record is docs/karst_plan.md (developer.md §86).

**Chemical denudation**: limestone dissolves in water and disappears. Unlike
the other geomorphic processes it puts no sediment into the flow: `z` is lowered
(with the default residue fraction 0, the dissolution of bedrock leaves `sd` unchanged; the
counterpart of weathering `f_wthr`). The dissolved
thickness is proportional to the amount of water entering the rock: per
metre of water the ground is lowered by `dissol_ceq / dissol_rho` (default
100 mg/L ÷ 2500 kg/m³ = 4×10⁻⁵ m). With a recharge of 1 m/yr this is
40 mm/kyr, inside the published range of karst denudation rates
(20 to 100 mm/kyr).

**Choosing the water amount.** The amount of water is one of five sources chosen with
`dissol_src` (table and panel (a) of the figure below). The default 1 (infiltration) needs the
groundwater module (`fn_gwflow`); use 2 (rainfall on the ground) to run without groundwater, 3
to include dissolution of bare rock faces, and 4 or 5 (recharge to the rock) in runs with the
conduit continuum layer (`f_gwconduit`). Infiltration (1 and 3) can produce bottomless pits
where the soil keeps thickening, for example with talus residue (behaviour of each source and
examples in the [supplement](sediment.md#limestone-dissolution-f_dissol)).

Dolines (sinkhole depressions) are represented with `dissol_sink = 1`: the
water that enters the inlets (sinks) of the
[conduit continuum layer](gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)
multiplied by `dissol_fsink` is added to the dissolution of that cell. As
the depression deepens, the ponding grows, the weir-type inflow grows and
dissolution accelerates: the positive feedback closes with the existing
exchange law alone. The sink density is given by `gwc_inlet` (uniform) or
`fn_gwc_inlet` (a distribution); a small uniform density over the whole limestone area means "a doline may
form anywhere".

![Limestone dissolution: amount of dissolving water, update of z and sd, lateral dissolution](../../figs/geomorph_dissol_en.svg)

Panel (a) shows the choice of dissolving water dissol_src and the sink term, (b) the dissolved thickness w and the update of z and sd (residue fraction; talus dissolves first), (c) the split of lateral dissolution dissol_lat explained after the table below, with the different hollows it produces, (d) the dissolution rate against the amount of water and the solubility (40 mm/kyr for the default 100 mg/L and 1 m/yr of recharge; literature range 20–100 mm/kyr), and (e) the share p to the walls with dissol_lat = −1. The sections are illustrative, not computed results.

| Parameter | Default | Meaning |
|---|---|---|
| dissol_ceq | 100 | Effective dissolution capacity (mg/L as CaCO3): the mass of rock (g) dissolved by 1 m³ of water. Decide it in preprocessing as the equilibrium solubility minus the concentration of the inflowing water |
| dissol_rho | 2500 | Rock density (kg/m³) |
| dissol_src | 1 | Water amount of the diffuse term (1: infiltration, 2: rainfall on the ground, 3: infiltration + runoff generated on bare rock × dissol_fsurf, 4: recharge to the rock = exchange from the soil or layer 2 into the conduit layer (zero where the conduit head is above the soil head), 5: 4 + runoff on bare rock) |
| dissol_fsurf | 0.3 | Surface source (dissol_src = 3, 5): share of the runoff's capacity spent on its own rock face. Ratio of the capacity of rain on bare rock (50 to 80 mg/L) to that of recharge under soil (100 to 300) |
| dissol_sdsurf | 0.1 | Soil depth (m) below which the surface source applies; cells thinner than this count as bare rock with the factor (1 − sd/limit) |
| dissol_sink | 0 | Sink-inflow term (1 = on; requires the inlets of f_gwconduit) |
| dissol_fsink | 1.0 | Ratio of the dissolution capacity of the sink inflow (calibration value; surface runoff that bypasses the soil is below 1) |
| dissol_fres | 0 | Volume fraction of insoluble residue, 0 to 1. When bedrock dissolves by a thickness w, z goes down by (1 − fraction) w and fraction × w is added to the soil sd (terra rossa). 0 leaves sd unchanged by the dissolution of bedrock (the dissolution of talus lowers sd) |
| dissol_lat | 0 | Lateral dissolution: the share (0 to 1) of a ponded cell's dissolution capacity given to the neighbouring cells whose floor is above its water surface (rock walls), in proportion to the contact width; the rest goes to the floor. 0 = floor only. **−1 = automatic per cell from the wetted-area ratio hΣL/(hΣL + Δx²) (recommended)**. A fixed value should follow the ratio of ponding depth to grid spacing (about 0.8 for h = 5 m, Δx = 10 m in a one-cell pit walled on all 8 sides) |
| fn_dissol | "" | Distribution of the soluble fraction (>= 0). 0 = insoluble (not limestone), 1 = reference, > 1 = multiplier where dissolution concentrates, such as joints and fracture zones (the seed of stone-forest pillars and clefts). Unspecified = 1 in every cell |
| dissol_dzmax | 0 | Cap on the dissolution per cell and update (m). 0 = off. The excess capacity is discarded (saturation). A safety valve against the runaway of the positive feedback at sinks within one storm, used to raise morfac (examples/karst). The number of clips is printed at the end |

**Lateral dissolution** (`dissol_lat` = p > 0, or −1 for automatic) spends
part of the ponded water's capacity on the rock walls of the neighbouring
cells that stand above its water surface. The automatic mode splits by the
wetted-area ratio (walls h·ΣL against the floor Δx²), so deeper ponding
gives the walls a larger share. Wall retreat is represented by lowering the wall
cell (the raster convention of bank erosion `f_berode`). Oblique walls retreat faster than walls along the grid axes
(by 5 to 16 % with the automatic mode and ponding up to the grid spacing;
[supplement](sediment.md#limestone-dissolution-f_dissol)). With p = 0 a cell
with a sink becomes a one-cell-wide deep hole (examples/karst). With p > 0 the
depressions become wider and shallower (the deepest doline 22.4 → 10.7 m, twice the
area lowered by more than 1 m), but the holes stay 1-2 cells wide, and funnel-shaped
dolines and merging depressions (cockpits) are not represented adequately (52 → 49
depressions; supplement of examples/karst). Towers facing a plain have their feet cut
and collapse (examples/tower_karst; in the 6000-year main case the walls do not retreat
yet). Rock-wall collapse (rock to debris) is added with rockfall and talus `f_rockfall`.

The chemistry (carbonate equilibrium, CO₂ partial pressure, temperature)
is not solved; its result is given as `dissol_ceq`. Saturation along the
flow path (strong at valley heads, weak downstream) is not represented
either. Collapse dolines and cave
geometry are out of scope. Morphological time is gained as in
[long-term landform evolution](#long-term-landform-evolution-f_wthr--f_uplift)
(morfac × restart chains); a doline 10 m deep needs morphological time of
the order of 100 kyr.

The minimal input is `f_dissol = 1` with `fn_gwflow` (infiltration; only the vertical
infiltration `f_gwvertical` = 1 or 2 records the infiltration), or `f_dissol = 1` with
`dissol_src = 2` (rainfall). The recharge to the rock (`dissol_src` = 4, 5) needs the conduit
continuum layer `f_gwconduit = 1` and the layer exchange `gwc_leak_layer > 0`, and the sink term
(`dissol_sink = 1`) needs the inlets of the conduit layer. A setting in which nothing writes the
water of any term (1 without vertical infiltration, or 4 without the layer exchange, with no sink
term either) stops at start-up. When only some terms have nothing to write them (the infiltration
of 3 without vertical infiltration, the sink term without inlets, and so on), the run warns at
start-up that those terms stay 0 and goes on (configuration B of
[test/dissol](../../../test/dissol/en/README.md) uses only the sink term in this way). The
hydrology of karst itself (dry valleys, internal drainage, springs) is available without
dissolution through the inlets and outfalls of the conduit continuum layer.

**Talus dissolves.** When rockfall and talus `f_rockfall` is used as well and a cell carries
talus ht (limestone debris), the dissolution of that cell first consumes the talus (ht decreases,
sd and z go down by the amount net of the residue fraction) and the remainder, once the talus is
exhausted, acts on the bedrock (residue as in dissol_fres of the table). Without talus only the
bedrock dissolves. This prevents the "conveyor" in which the debris of a tower that collapsed onto
its feet sinks undissolved while only the bedrock below keeps dissolving. Insoluble residue does
not dissolve and piles up, however, so with a residue fraction > 0 a conveyor in which the bedrock
keeps dissolving under the residue remains (quasi-steady run of examples/tower_karst; bedrock
surface −468 m). At the end "dissolution removed talus ... m3" reports the part dissolved as
talus.

**Outputs for this section**: ground `Z0001...` (lowered by dissolution; nothing appears in `Hs`) and soil depth `Sd0001...` (grows by the dissolution of bedrock with a residue fraction > 0, falls by the dissolution of talus). At the end the dissolved rock volume (m³) is printed as "dissolution removed ... m3 of rock". Restart in `geomorph_dissol.dat` (the water accumulated within an update interval) ([Output and monitoring](#output-and-monitoring)).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| Z0001... | f_out_z = 1 | evolving ground elevation (m); erosion/deposition thickness = Z − Z0000 (negative = erosion) |
| Sd0001... | automatic | soil depth (m); reduced by erosion, increased by weathering (f_wthr) |
| Hs0001... | f_out_hs = 1 | sediment column (m, pore-area basis): sediment in transport by suspension, washoff and debris flow |
| D9999 / Dt9999 | f_out_dmax / f_out_dmaxt | maximum flow depth h + hs and its time (the "inundation depth" of a debris flow) |
| F9999 | f_out_fmax | maximum fluid force (ρm/ρw)(h + hs)V² (building damage index) |
| Fs0001... / Fs9999 | f_out_fs = 1 (f_slide = 1 or 2) | slope safety factor and its run minimum (−1 = not evaluated) |
| Hb0001... / Vb0001... | automatic (f_bedslide) | thickness (m) and speed (m/s, diagnostic) of the moving bed layer |
| Fx0001... | automatic (f_fixation) | fixation degree a (0 to 1) |
| Ht0001... | automatic (f_rockfall) | talus thickness (m) |
| Sf0001... | automatic (f_bedfines) | thickness of the bed fines (m) |
| Dm0001... | automatic (f_bedmix) | mean grain size of the exchange layer (m) |
| Fa1_0001... (per class) | f_out_bmix = 1 (f_bedmix) | fraction of class k in the exchange layer (0 to 1) |
| Ri0001... | automatic (f_rockinc) | cumulative bedrock incision (m; total of plucking and abrasion by flowing water and erosion by debris flows). The bedrock surface is Z − Sd |

**Ledgers and log** (budget checks)

- The S column of Log.txt is water only; sediment columns are not included.
- Budget anomalies and diagnostics appear as warnings at the end (WARNING lines on standard
  error): "fluvial dzmax clip fired on ... edges" (edges × updates where the bed-change cap
  acted), "fluvial supply limiter (soil depth) fired in ... cell-updates" (cells × updates
  where the outflow was scaled to the soil depth; conservation holds), "bedrock floor clip
  caused a sediment budget imbalance of ..." (volume lost at the bedrock floor; the supply
  limiter leaves only round-off, and the line appears only above 1e-9 m³),
  "slide min Fs = ..." (run minimum safety factor; none if no cell was judged), "splash exported
  sediment volume = ..." (volume exported by dry erosion), "capacity feed (fluv_bcfeed) supplied ... m3
  (solid; net, ...)" (net volume supplied through the inflow faces by the capacity feed; it can be
  negative, because an update in which the inlet cell net-deposits carries sediment out through the
  inflow face), "bed-load feed (inflow_qb) added ..." (volume added to the inflow cells by
  inflow_qb). "bedslide plunge speeds ..." and
  "bedslide subcycles total ..." of the moving bed layer go to the screen (standard output).
- In MPI runs most of the end warnings are per-rank values, one line per rank ("WARNING (rank N):").
  The total is the sum of the lines (the minimum for the safety factor).
- The net solid volume of bed load through the open boundaries (out − in;
  the inflow of the capacity feed is subtracted) is printed at the end as the
  information "net bed load out through open boundaries (out - in) ..." (the
  total over all ranks; shown when the amount through the open edges is not
  0). In configurations where only bedload changes the bed, (1 − λ) Σ(z − z0)
  A = feed by inflow_qb − this value closes
  ([test/sedfeed](../../../test/sedfeed/en/README.md), check 7).
- There is no cumulative sediment CSV; derive the budget from the fields
  as below.

**Measurements** (probe and transect columns)

- The probe CSV has the ground elevation `z` (m), the sediment column `hs` (m) and the soil
  depth `sd` (m) (with mixed sizes, the mean grain size of the exchange layer `Dm` (mm) last). Transects carry no sediment discharge (water Q only).

**Restart**

- z, hs and sd are part of the core state save. The state of the processes is handled
  automatically by private files (the model must have been enabled at save time): moving bed
  layer `geomorph_bedslide.dat`, growth rate of the mass entrained by debris flows
  `geomorph_debris.dat` (with f_dbmom = 1), fixation degree `geomorph_fixation.dat`, talus
  `geomorph_rockfall.dat`, bed-fines inventory sf `geomorph_fines.dat`, mixed-size layers
  `geomorph_bedmix.dat`, accumulated water of dissolution `geomorph_dissol.dat`, cumulative
  bedrock incision Ri `geomorph_rockinc.dat`. The update cycle
  continues from the saved step number.

**How to read and check**

- Sediment budget: what stays on the bed and slopes is
  Σ(Z − Z0000) × f_w × A (bulk volume; f_w the channel area fraction: on
  channel-width cells the bed change is concentrated on the channel bed
  f_w × A; 1 without width), whose solid volume is (1 − λ) times that
  (λ = fluv_porosity); what is in transport is Σ(Hs × gv × f_w × A) (solid
  volume; gv × f_w is written as A0000, which is not written without building porosity or
  channel width: read it as 1). In a closed domain without export
  and with morfac = 1, (1 − λ) × Σ(Z − Z0000) × f_w × A + Σ(Hs × gv × f_w × A)
  is constant (export through open boundaries and capture by check dams are
  extra; with morfac > 1 and suspended sediment or wash, only the bed side
  of the exchange with the water column is multiplied by morfac, so it is
  not constant). Z and Sd on channel-width cells are channel-bed values.
- With accelerated morphological time (morfac), read `Z0001...` in
  morphological time (hydraulic time t(s) of FILENUMBER.csv × morfac).
- Saturation Hg / (sy0 × Sd) (post-processed from the groundwater Hg and
  Sd) is the failure precursor, Fs9999 the landslide hazard map, D9999 and
  F9999 the reach and damage indices of debris flows. With f_slide = 1 the
  Fs changes after failures, so build hazard maps with f_slide = 2
  (judgement only).

## Recommended values by pattern

The defaults are middle-of-the-road values that make the model "run".
When the type of phenomenon is known, start from the following
(calibration quantities; sources in developer.md §28 and §62).

| Type | Resistance / E-D | mu | xi (m/s²) | tau_y (kPa) | d50 (m) | phi (deg) | Notes |
|---|---|---|---|---|---|---|---|
| Dense-flow snow avalanche | f_dbed=4 + f_dbres=4 | 0.15-0.3 | 1000-3000 | - | - | - | Larger events: smaller mu, larger xi (Swiss guideline tables) |
| Debris avalanche (sector collapse) | f_dbed=0 or 4 + f_dbres=4 | 0.05-0.15 | 200-500 | - | - | - | The apparent friction H/L falls with volume → give it directly through mu |
| Dense pyroclastic flow | f_dbed=0 + f_dbres=5 | - | - | 5-50 | - | - | VolcFlow-type applications |
| Stony debris flow (Japanese type) | f_dbed=3 + f_dbres=3 | - | - | - | 0.05-0.3 | 35 | Takahashi-Nakagawa 1991. Grain size = representative boulders of the front |
| Debris flow (Voellmy type, with entrainment) | f_dbed=5 + f_dbres=4 (+ f_dbwet=1) | 0.11 | 450 | - | - | - | Back-analysis of one event (Cancia 2015, Qiao et al. 2023; [supplement §6](massflow.md#6-parameters-and-the-basis-of-their-defaults)). db_er ≈ 0.001 /m (same event). Pair with f_dbwet=1 to match the growth of volume. To approximate with f_dbed=4, delta_e ≈ E_r × a representative flow depth |
| Mudflow, fine sediment flow | f_dbed=2 + f_dbres=1 or 4 | - | - | - | - | 30-35 | Egashira-Ashida erosion-deposition law. Do not use the Egashira constitutive law (f_dbres=2): it loses its resistance and diverges for grains of mm or finer ([supplement](massflow.md#2-resistance-laws-f_dbres)). For mu and xi of 4, the lahar row is a guide |
| Lahar (volcanic mudflow) | f_dbed=1 or 2 + f_dbres=4 (fine) / 1; 3+3 when boulder-dominated | 0.05-0.1 | 500-1000 | - | 0.001-0.01 | 30-35 | Initiated by erosion of the ash layer (sd), a sediment-laden segment inflow or a breach chain. f_dbwet=1 (2 with infiltration). Set dd to about 0.2 mm when starting from sheet flow on slopes ([applications](geomorph_applications.md#4-lahars-volcanic-mudflows), [examples/ashfall_lahar](../../../examples/ashfall_lahar/en/README.md)) |
| Formation of a natural dam and its breach by overtopping | f_dbed=3 + f_dbres=3 (f_dbimm=1, db_immexp=2) + bed load f_fluvial | - | - | - | 0.01-0.1 | 35 | Trigger with f_slide (f_slide_seep=1 because of the ponded area) or fn_dbinit; water of the failed mass with f_dbwet=3. The speed of the breach is sensitive to the lake volume, the slope of the downstream face, the grain size and the transport law on gentle reaches (fluv_taufac 0.5-0.7 and others) ([applications](geomorph_applications.md#7-formation-and-breach-of-natural-dams), [examples/debris_dam](../../../examples/debris_dam/en/README.md)) |
| Simple debris flow (calibration-driven) | f_dbed=1 + f_dbres=1 | - | - | - | - | 30-35 | Calibrate the runout with delta_e and delta_d |
| Bed change of a sand-bed river | f_fluvial (+ f_suspend) | - | - | - | 0.0003-0.001 | - | Large contribution of suspended load |
| River-mouth delta | f_fluvial (capacity feed) + f_suspend (inflow concentration) + f_bedfines + fluv_slope + f_repose (+ f_fixation) | - | - | - | sand 0.0005; mud via susp_wf = 1e-3 m/s | 30 | Sea as ordinary cells + initial water level. A higher mud concentration makes the channels narrower and deeper (0.00015 and 0.001 compared). morfac 100-200. examples/delta |
| Bed change of a gravel-bed river | f_fluvial | - | - | - | 0.02-0.1 | - | Bedload dominates |
| Long-term landform evolution | f_creep + f_wthr + f_uplift | - | - | - | - | - | creep_d 3.2e-11-1.6e-9 m²/s (0.001-0.05 m²/yr), wthr_p0 10-100 mm/kyr, uplift0 0.1-5 mm/yr. Together with morfac |
| Bedrock incision in mountain streams | f_fluvial + f_rockinc (+ f_wthr + f_uplift + f_creep) | - | - | - | 0.01-0.1 | - | H* from the grain size to the bed relief (a few cm to tens of cm). Calibrate k_p and τ_c (on steep slopes τ_b matches the uniform-flow balance with the default f_opening_dynamic = 3). Bare rock via a zero soil-depth file. Soil supply from the slopes by creep with creep_hstar > 0 (calibrate H_c). docs/mountain_stream_plan.md |
| Rock erosion by debris flows | f_debris + f_rockinc (rock_kdb) | - | - | - | - | 30-35 | Calibrate k_d and τ_cd (a lowering of mm to cm per event is a guide; τ_cd of the order of kPa concentrates the erosion in steep reaches). H* a few cm (a deposit about 5 cm thick shields the bed in observations). Alternate with flood runs via f_state_restore = 2. docs/mountain_stream_plan.md §12 |
| Karst landforms (dissolution, dolines) | f_dissol (+ dissol_sink + the inlets of f_gwconduit, dissol_lat = −1, f_rockfall) | - | - | - | - | - | c_eq 50-300 mg/L (low for rain on bare rock, high under soil), rho_r 2500-2700. Limit to limestone with fn_dissol. To add rockfall and talus, rf_bedrock = 1, rf_hc 5-10 m in the examples, rf_phi 35°. Together with morfac |
| Landslide tsunami (bed layer) | f_bedslide | 0.1-0.2 | 300-1000 | - | - | - | mu and xi of the inertia-free bed layer (bs_mu/bs_xi). Calibrated separately from the mixture values |

## Tests and examples

The annotated list of all parameters is [examples/List_samples/list_geomorph.txt](../../../examples/List_samples/en/list_geomorph.txt).

**Verification cases**: the verification cases of each process, and what each compares with what, are tabulated
in the supplements ([sediment transport, hillslope and long-term processes §9](sediment.md#9-verification-cases) and
[debris flow, slope failure and moving bed layer §7](massflow.md#7-verification-cases)). The verification cases of
the stirring and transport by the coastal wave field are in the
[tests and examples of the coastal wave field chapter](wavefield.md#tests-and-examples).

**Examples**: the examples that use the processes of this chapter (all of them are in the
[list of examples](../../../examples/README.en.md)).

| Field | Example | Main processes | What to look at |
|---|---|---|---|
| Rivers | [meander](../../../examples/meander/en/README.md) | bedload (bend correction), suspended sediment, bank erosion, fixation, rockfall | deformation of a sinusoidal channel (outer-bank retreat, inner-bank bars) |
| Rivers | [meander_cutoff](../../../examples/meander_cutoff/en/README.md) | bedload (bend correction), suspended sediment, ledger of fines, rockfall | cutoff of meander loops and the old channel turning into still water |
| Rivers | [joganji_flume](../../../examples/joganji_flume/en/README.md) | bedload, mixed grain sizes | comparison with the measurements of the 1/100 movable-bed model of the Joganji River |
| Rivers | [reservoir_sediment](../../../examples/reservoir_sediment/en/README.md) | bedload, suspended sediment, ledger of fines | how 20 years of deposits build up in a reservoir, and flushing with the gate open |
| Rivers | [sediment_bypass](../../../examples/sediment_bypass/en/README.md) | bedload, suspended sediment, ledger of fines | reducing reservoir sedimentation with a sediment bypass tunnel |
| River mouths and coasts | [delta](../../../examples/delta/en/README.md) | bedload, suspended sediment, ledger of fines, fixation, longshore transport, wave field | the shape of a river-mouth delta, and how the sand/mud ratio, vegetation and waves change it |
| River mouths and coasts | [tsunami_harbor](../../../examples/tsunami_harbor/en/README.md) | bedload, suspended sediment | erosion and deposition around a harbor by a tsunami, compared with flume measurements |
| Mountain streams | [mountain_valley](../../../examples/mountain_valley/en/README.md) | weathering, uplift, creep, bedload, bedrock incision | the soil on the slopes of an uplifting V-shaped valley and the incision of its stream |
| Mountain streams | [bedrock_cover](../../../examples/bedrock_cover/en/README.md) | bedload, bedrock incision | incision set by the amount and timing of sediment supply (cover effect) |
| Mountain streams | [debris_bedrock](../../../examples/debris_bedrock/en/README.md) | debris flow, rock erosion by debris flows | erosion by one debris flow, and the steady slope by frequency |
| Dry slopes | [badland](../../../examples/badland/en/README.md) | dry-slope erosion | valleys carved into a cliff without overland flow, and their spacing |
| Dry slopes | [badland_round](../../../examples/badland_round/en/README.md) | dry-slope erosion, creep | the roundness of crests and the height of hills |
| Dry slopes | [badland_storm](../../../examples/badland_storm/en/README.md) | dry-slope erosion, hillslope erosion | a cliff where overland flow appears only during downpours |
| Dry slopes | [mesa](../../../examples/mesa/en/README.md) | dry-slope erosion, creep, rockfall and talus | parallel retreat of cliffs with a cap rock, and benches |
| Karst | [karst](../../../examples/karst/en/README.md) | dissolution, sinks | a field of dolines on a limestone plateau |
| Karst | [stone_forest](../../../examples/stone_forest/en/README.md) | dissolution, rockfall | pillars and clefts from dissolution concentrated along joints |
| Karst | [tower_karst](../../../examples/tower_karst/en/README.md) | dissolution, rockfall, uplift | bare-rock towers left on a plain |
| Debris flows | [debris_fan](../../../examples/debris_fan/en/README.md) | debris flow (instant fluidisation of a failed mass) | grid dependence of a debris flow that reaches a residential area on a fan |
| Debris flows | [debris_fan_flume](../../../examples/debris_fan_flume/en/README.md) | debris flow, mixed grain sizes, bedload | a fan built by a debris flow of mixed-size sediment (flume experiment) |
| Debris flows | [debris_dam](../../../examples/debris_dam/en/README.md) | slope stability test, debris flow, bedload | formation of a natural dam and its breach by overtopping |
| Debris flows | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) | debris flow | lahars caused by rain after an ashfall, and a check dam |
| Debris flows | [snow_avalanche](../../../examples/snow_avalanche/en/README.md) | debris flow (read as a snow avalanche) | entrainment of the track snow and a deflecting dam on the fan |
| Moving bed layer | [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) | moving bed layer, debris flow | landslides and debris flows plunging into water, and the tsunamis |
| Volcanoes | [stratovolcano](../../../examples/stratovolcano/en/README.md) | bedload (chained with lava-flow and ashfall stages) | a stratovolcano growing by repeated lava flows, ashfall and erosion |

## What it cannot do, and the limits of accuracy

The details of each process are in its section and in the explanation pages (for example, "What it cannot do" under
[Mixed grain sizes](#mixed-grain-sizes-f_bedmix), "Limits" under
[Wave-driven longshore transport](#wave-driven-longshore-transport-fn_wave), the bias of the shear stress on steep slopes
in [Bedrock incision](#bedrock-incision-by-flowing-water-f_rockinc), and the chemistry that
[Limestone dissolution](#limestone-dissolution-f_dissol) does not solve). The limits that concern the whole chapter are:

- **The transport and erosion laws are empirical, and their coefficients need calibration**: the Ashida–Michiue and MPM
  bedload formulas, the equilibrium concentration of suspended sediment, the coefficients of hillslope erosion, dry-slope
  erosion, bedrock incision and dissolution, and the erosion/deposition and resistance laws of debris flows are laws and
  values fitted to flume experiments and observations; no value holds everywhere. The defaults are middle values that get
  a run going, and the [recommended values by pattern](#recommended-values-by-pattern) are starting points as well. The
  dimensionless shear stress comes from the bed shear stress closed with Manning's law, and its critical value 0.05 is
  representative of coarse sand to gravel ([explanation §1](sediment.md#1-common-framework)). Bedload is taken to reach
  equilibrium within a cell (no adaptation length), and the default Ashida–Michiue formula overestimates the transport
  rate on beds with ripples and dunes ([explanation §3](sediment.md#bed-load-formula)).
- **It solves one depth-averaged layer**: suspended sediment is carried as a depth-averaged concentration (the
  secondary-flow transport of `susp_secflow = 1` is added from assumed vertical profiles of the concentration and the
  secondary flow; [suspended sediment](#suspended-sediment-f_suspend)), and
  the concentration does not act on the flow, so plunging turbid water (density currents) and stratification are not
  represented ([use cases](usecases.md#uc-density-current)). Mud is handled by giving an effective settling velocity and
  erosion coefficients; flocculation and consolidation are not solved
  ([applications §1](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone)).
  Debris flows are solved as a single-layer mixture whose solid and water move at the same velocity
  ([§1 of the debris-flow explanation](massflow.md#1-single-layer-mixture-model)), without the separation of solid and
  water or the vertical motion of particles in the flow (large boulders gathering at the front). Since they cannot be
  combined with suspended sediment, fines in suspension are not represented either
  ([examples/debris_fan_flume](../../../examples/debris_fan_flume/en/README.md)).
- **Slope failure is judged cell by cell**: `f_slide` is a shallow-failure approximation that computes the safety factor
  of an infinite slope for each cell (no lateral support), so the shape of a deep slip surface and the support from the
  neighbouring cells (three-dimensional failure) are not represented
  ([§4 of the debris-flow explanation](massflow.md#4-triggering)).
- **Each process uses one representative grain size**: by default, bedload is computed with one size `fluv_d50` and
  suspended sediment with one size `susp_d50` (for mud, the settling velocity `susp_wf`), so bed coarsening (armouring)
  and the selective removal of fines are not represented. The fines ledger `f_bedfines` separates only the thickness of
  the suspendable component. Mixed grain sizes `f_bedmix` split the bed into size classes, but the substrate is one
  uniform mixed layer with no vertical stratigraphy, only size class 1 goes into suspension, and the debris-flow laws keep
  one representative size ("What it cannot do" under [Mixed grain sizes](#mixed-grain-sizes-f_bedmix)).
- **The results depend on the size and orientation of the grid**: the terrain has one ground elevation per cell, so
  channels, cliff faces and bank shapes narrower than a cell are not resolved, and overhangs cannot be represented. The
  free-face height of rockfall (with the default `rf_rc = 0`, the step between neighbouring cells) and the curvature of
  dry-slope erosion (with the default `spl_lc = 0`, the grid Laplacian) change with the grid spacing; in
  [test/splashlc](../../../test/splashlc/en/README.md), with the grid curvature a perturbation of wavelength 4 m grows
  faster than one of 20 m. The difference with the orientation to the grid nearly vanishes for creep and curvature with
  the default 9-point stencils ([test/stencil9](../../../test/stencil9/en/README.md)), and the default `rf_iso = 2`
  measures the free-face height of rockfall independently of direction. On the other hand, in lateral dissolution by
  ponded water, diagonal walls retreat faster than walls along the axes
  ([Limestone dissolution](#limestone-dissolution-f_dissol)), and the uphill-step cap `fluv_stepcap` treats a diagonal
  edge as a step at 1/√2 of the slope of an axis edge ([explanation §3](sediment.md#bed-update-exner-equation)). For the
  runout and deposits of debris flows, with 8 neighbours the differences among grids of 10 to 2.5 m and three valley
  orientations stay within ±10 % of the reference, and with 4 neighbours the difference due to the valley orientation is
  more than twice that with 8 neighbours (22 % against 9 % on the 5 m grid;
  [examples/debris_fan](../../../examples/debris_fan/en/README.md)). Check how the results depend on the grid by
  comparing them with runs that change the grid spacing and orientation.
- **The distribution of the bed load over the 8 directions has a bias that comes from the grid**: even with the default,
  sand is redistributed sideways at the staircase banks of a river oblique to the grid. `fluv_route = 0` (chosen automatically
  for the wave-driven bed load `f_wfsed = 1`) drives sand toward the deep side where the depth varies across the flow (banks,
  edges of a channel); its bias is about 2 times that of the default in an oblique river and about 10 times in a river along
  the grid ([Bedload](#bedload-f_fluvial), "Distribution of the bed load over the 8 directions").
- **An underwater channel that gathers the flow is dug narrower and deeper than in reality**: a cell that has been dug deeper
  draws more flow and is dug faster. There are three reasons why the channel does not widen: two depend on the settings and one is a
  process that is not solved. The first is that the entrainment of the Itakura-Kishi formula (`f_esform = 2`) becomes zero below a
  certain velocity (about 1.6 m/s at a depth of 3 m and 2.1 m/s at 13 m, for sand of 0.25 mm and the roughness of the grains): once the
  flow gathers in the channel, the cells beside it are no longer eroded (removed by `f_esform = 4`). The second is that, in computations
  with `f_scalar_flux = 0`, an error that mixes the sand with the neighbouring rows digs the rows at the edge of the channel too deep
  (suppressed in the default computation; [effect of the numerical diffusion](diagonal_diffusion.md#scalar-impact)). The third is that
  the lateral erosion of underwater slopes is not solved, and there is no setting for it. The slope
  correction `fluv_slope` acts on bed load only and does not widen channels in flows with much suspended load
  ([explanation §3](sediment.md#direction-of-transport-bend-correction)). The slope collapse `f_repose` does nothing until the slope to
  the neighbouring cell exceeds the angle (30° is a step of 58 m between cells of 100 m). In
  [examples/breach_mississippi](../../../examples/breach_mississippi/en/README.md), which compares the scour at the levee breach of a
  large river with a survey, removing the first two by the settings widened the area scoured deeper than 1 m from 93 m (one cell) to
  310 m on average (430 m in the survey) and raised the scoured volume from 0.72 to 0.96 times the surveyed one. Even so, the part
  deeper than 5 m is only half as wide and two-thirds as long as surveyed. With the two settings, lowering the angle of repose
  `repose_phi` to 6° (a step of 10.5 m to the neighbouring cell collapses) widened the part deeper than 5 m from 140 to 150 m on average
  and made the deepest point 17 m instead of 25 m, but 6° is far gentler than the angle of repose of sand (about 30°) and has no
  physical basis. Without the two settings, an angle of 6° or a width `wet_lw` of 100–200 m for spreading the erosion widened the part
  deeper than 1 m from 100 m to 150–290 m on average, but shortened it from 4.2 km to 0.5–1.8 km and cut the scoured volume to between a
  third and a sixth.
- **The scoured volume can depend strongly on the grain size and on small differences of the ground at the start**: in runs of the same
  example without the two settings above, grain sizes of 0.3, 0.25 and 0.2 mm gave scoured volumes of 1.1, 4.9 and 11.5 million m³, and
  bumps with a standard deviation of 0.1 m added to the ground cut the volume by about 30%. With the two settings the same grain sizes
  gave 4.2, 4.5 and 5.0 million m³ and the bumps 4.6–4.7 million m³, a change of only about a tenth. Do not take the channel of a single run
  as the result; compare several runs with slightly different grain sizes and ground, and look at the spread.
- **Accelerating morphological time (`morfac`) is an approximation**: the clocks of the hydraulics, rainfall and
  boundary conditions are not accelerated; one hydraulic run is taken to give the landform change of the same event
  repeated `morfac` times. The history of the forcing over the accelerated period is not represented, and with
  `morfac` > 1 the total solids are not conserved, because the exchange of suspended sediment and hillslope erosion
  accelerates only the bed side. All processes share one `morfac`, and it must be 1 with debris flows and the moving bed
  layer and in combination with driftwood, building debris and lava flows
  ([Run control](#run-control-common-to-all-processes), [explanation §1](sediment.md#1-common-framework)).
- **The ground under houses moves at the same height as the rest of the cell**: in cells with a building porosity
  `fn_gv`, erosion and deposition are spread over the whole cell, including under the houses (a simplification of
  ENCflow). Houses being buried or undermined by sediment, and the resulting damage, are not represented. Creep, dry-slope
  erosion, bank erosion, rockfall, bedrock incision and weathering do not see houses
  ([explanation §1](sediment.md#1-common-framework)).
- **Verified range**: the tests compare with analytic solutions and theory (diffusion by creep, soil produced by
  weathering, self-cover in bedrock incision and in rock erosion by debris flows, dissolution, the shape of dry-slope
  erosion, equilibrium and adaptation of suspended sediment, uniform debris flows, the velocity of the moving bed layer,
  and the linear theory of longshore transport, where the growth of shoreline instability under high-angle waves is 0.5
  to 0.8 times the theory) and check that the total sediment is conserved ([Tests and examples](#tests-and-examples)
  above, and §9 of the [explanation](sediment.md#9-verification-cases) and
  [§7 of the debris-flow explanation](massflow.md#7-verification-cases)). Three examples compare with measurements from
  flume experiments. In [joganji_flume](../../../examples/joganji_flume/en/README.md) (the NILIM 1/100 movable-bed model
  of the Joganji River), with mixed grain sizes the area of bed change and the eroded volume are close to the
  measurements, while the correlation of where the bed changes is 0.1 to 0.2, and the flow does not gather into a
  thread and incise it. In [debris_fan_flume](../../../examples/debris_fan_flume/en/README.md) (Takahashi, Nakagawa and
  Yamashiki 1991), the length of the fan is within the experimental range, and its width and the thickness at the apex
  are too large. [breach_flume](../../../examples/breach_flume/en/README.md) (Rifai et al. 2019) compares the level of
  the bottom of the breach of a sand levee. Observations are compared only as ranges
  ([reservoir_sediment](../../../examples/reservoir_sediment/en/sedimentation.md) compares the shape of reservoir deposits, and
  its foreset slope is several times steeper than observed;
  [snow_avalanche](../../../examples/snow_avalanche/en/README.md) compares the entrainment rate of avalanches). One example
  compares with the surveyed landform change of a real river,
  [breach_mississippi](../../../examples/breach_mississippi/en/README.md), on the scour at the levee breach of a large
  river (see "An underwater channel" above); no test or example compares with that of a real slope.

## References

The sources of the formulas and default values are collected in the reference lists of the
explanation pages: bed load, suspended load, hillslope and long-term processes and bedrock
incision in [Sediment transport, hillslope and long-term processes](sediment.md#references);
debris flows, slope failure and moving bed layers (Takahashi and Nakagawa 1991, Egashira 1993
etc.) in [Debris flow, slope failure and moving bed layer](massflow.md#references); stirring
and transport by the coastal wave field (Soulsby 1997, Larson et al. 2004, Larson & Wamsley
2007, Stockdon et al. 2006) in [Coastal wave field explained](wavefield_models.md#references).
The Egashira–Ashida formula of `f_dbed = 2` is used through the Morpho2DH manual. Egashira and
Ashida (1992), named as its original, has not been checked, but the same form of the formula was
checked in Egashira, Ashida and Sasaki (1988) ([Debris flow, slope failure and moving bed
layer](massflow.md#references)). The works cited directly in the tables and the text of this
chapter are the following.

[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (Eq. (22) attributes the μs, μk of the transverse-slope correction to Hasegawa (1984), and the notation table states μs = 1.0, μk = 0.45; eq. (18) states N* = 7.0 [Engelund 1974]. Cells that become land are removed from the computation (§2.4, eq. (33)). Checked in developer.md §84.12)
[^hasegawa89]: Hasegawa, K. (1989): Universal bank erosion coefficient for meandering rivers. *J. Hydraul. Eng.*, 115(6), 744–765. (Eq. (6) has the same form as the transverse-slope correction; μs = 1.0, μk = 0.7 for the order-of-magnitude estimate. §84.12)
[^engelund74]: Engelund, F. (1974): Flow and bed topography in channel bends. *J. Hydraul. Div. ASCE*, 100(HY11), 1631–1648. (Cited by Asahi et al. (2013) as the source of the secondary-flow coefficient N* = 7.0; the paper itself not checked)
[^struiksma85]: Struiksma, N., Olesen, K. W., Flokstra, C. and de Vriend, H. J. (1985): Bed deformation in curved alluvial channels. *J. Hydraul. Res.*, 23(1), 57–79. doi:10.1080/00221688509499377 (the spiral-flow coefficient A = (2/κ²)(1 − √g/(κC)) of eq. (12). Checked in §84.12)
[^bdv10]: Blanckaert, K. and de Vriend, H. J. (2010): Meander dynamics: A nonlinear model without curvature restrictions for flow in open-channel bends. *J. Geophys. Res.*, 115, F04011. doi:10.1029/2009JF001301 (The bend parameter of eq. (16) and the nonlinear correction of Fig. 2b. The curve of the correction is read off the figure. developer.md §183)
[^xbeach]: XBeach documentation, Input parameters (https://xbeach.readthedocs.io/en/latest/input_parameters.html): cmax (upper limit on the sediment concentration; default 0.1)
[^fujii09]: Fujii, N., Ikeno, M., Sakakiyama, T., Matsuyama, M., Takao, M. and Mukohara, T. (2009): Hydraulic experiment on flow and topography change in harbor due to tsunami and its numerical simulation. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1), 291–295 (in Japanese). doi:10.2208/kaigan.65.291 (Eq. (9) gives the vertical diffusivity $`k_z = \kappa u_* (h + \eta) c_k`$ with $`c_k`$ = 0.2, following Fujii et al. 1998)
[^vanrijnsimple]: van Rijn, L. C.: Simple general formulae for sand transport in rivers, estuaries and coastal waters. <https://www.leovanrijn-sediment.com/papers/Formulaesandtransport.pdf> (critical velocity, eq. (3.5); suspended transport, eq. (6.3a))
[^vanrijn19]: van Rijn, L. C., Bisschop, R. and van Rhee, C. (2019): Modified sediment pick-up function. *J. Hydraul. Eng.*, 145(1), 06018017. doi:[10.1061/(ASCE)HY.1943-7900.0001549](https://doi.org/10.1061/%28ASCE%29HY.1943-7900.0001549) (Eq. (5); coefficient 0.00033, ±30 %)
[^parker11]: Parker, G., Shimizu, Y., Wilkerson, G. V., Eke, E. C., Abad, J. D., Lauer, J. W., Paola, C., Dietrich, W. E. and Voller, V. R. (2011): A new framework for modeling the migration of meandering rivers. *Earth Surf. Process. Landforms*, 36(1), 70–86. (A framework that treats the migration of the eroding bank and of the depositing bank with separate relations; checked against the abstract)
[^am06]: Ashton, A. D. and Murray, A. B. (2006): High-angle wave instability and emergent shoreline shapes: 1. Modeling of sand waves, flying spits, and capes. *J. Geophys. Res.*, 111, F04011. doi:10.1029/2005JF000422 (the CERC formula written with deep-water waves (eq. (2)) and the linear theory of perturbations of a straight shoreline. developer.md §84.15)
[^nienhuis15]: Nienhuis, J. H., Ashton, A. D. and Giosan, L. (2015): What makes a delta wave-dominated? *Geology*, 43(6), 511–514. doi:10.1130/G36518.1 (classification of wave-dominated deltas by the ratio R of the fluvial sediment supply to the capacity of the waves to carry it away)
