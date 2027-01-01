# Applications of sediment and landform change (setups by phenomenon)

> English mirror of docs/users_guide/geomorph_applications.md. The Japanese file is the master copy.

[Back to the sediment chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | [Guide map (primer: from the phenomenon to the features)](geomorph_guide.md)

This page collects setups that combine the processes of the [sediment and landform change chapter](geomorph.md)
to compute particular phenomena. The meaning and default of each parameter are in the tables of the
chapter; the equations and the basis of the defaults are in
[Sediment transport, hillslope and long-term processes](sediment.md) and
[Debris flow, slope failure and moving bed layer](massflow.md). Rough values by type of phenomenon are in
[Recommended values by pattern](geomorph.md#recommended-values-by-pattern) at the end of the chapter,
and the list from phenomena to chapters is the [use-case index](usecases.md).

**Contents**

1. [Tsunami deposits (resuspension by tsunamis and storm surges and deposition in the run-up zone)](#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone)
2. [River-mouth deltas](#2-river-mouth-deltas)
3. [Volcanic flows (debris avalanches, dense pyroclastic flows, lahars)](#3-volcanic-flows-debris-avalanches-dense-pyroclastic-flows-lahars)
4. [Lahars (volcanic mudflows)](#4-lahars-volcanic-mudflows)
5. [Snow avalanches (dense flow)](#5-snow-avalanches-dense-flow)
6. [Sabo facilities (sediment-retarding basins, check dams)](#6-sabo-facilities-sediment-retarding-basins-check-dams)
7. [Formation and breach of natural dams](#7-formation-and-breach-of-natural-dams)

## 1. Tsunami deposits (resuspension by tsunamis and storm surges and deposition in the run-up zone)

Resuspension of bay-bottom mud or sand and its
deposition in the run-up zone can be represented with f_suspend. One
important condition: **sea-mask (fn_sw) cells do not solve the flow,
and none of the landform-change processes act on sea cells**. Represent
the water body to be resuspended not as a sea mask but as ordinary
cells with real bathymetry z plus an initial water level (f_htype=2 in
[Initial conditions](initial.md)), and let the tsunami enter through
the long-wave radiation edge boundary (type 2) or
water-level-prescribed cells ([Boundary conditions](boundary.md)).
Give the thickness and extent of the erodible layer as the soil depth
sd (sd=0 means non-erodible).
The two ways of representing the sea and where the sediment goes in each are shown in the figure of
[representing the sea and where sediment goes](geomorph.md#representing-the-sea-and-where-sediment-goes-common-to-all-processes) in the chapter.
When a section normal to the coast is computed on a grid one row wide, even a long-wave radiation edge reflects 40 % of
the wave height ([explanation](hydraulics.md#5-edge-boundaries) §5), so place the offshore end far enough away that the
computation ends before the reflected wave returns to the coast.

- **Sand**: the model's native regime. f_esform=2 to 4 with
  susp_wf=0 (Rubey-derived) works without calibration parameters.
  Where the bedload contribution matters (run-up front, shallow
  high-velocity return flow), superpose f_fluvial.
  With the defaults the sand can be carried too far inland, and the amount changes a great deal with the three settings
  below. Do not rely on one setting: report the range of the results over the settings.
  - **Shear stress on the sand**: Manning's n on land (about 0.03) includes the drag of the uneven ground and of grass,
    and used as it is it moves too much sand. With the grain roughness given as `sed_rn` (about 0.012 for 0.2 mm sand),
    only the shear stress on the sand is computed with that roughness
    ([explanation](sediment.md#grain-roughness-sed_rn)).
  - **Settling**: the default coefficient `susp_beta` = 1 assumes a sand concentration uniform over the depth and
    underestimates the settling where the flow weakens. `f_suspbeta = 1` obtains the coefficient from the strength of the
    flow ([explanation](sediment.md#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta)).
  - **Pickup formula**: in flows faster than 2 m/s the pickup of the Itakura-Kishi formula (`f_esform = 2`) can be too small.
    `f_esform = 3` is a formula made from experiments at 1.5 to 6 m/s; combine it with the two settings above. Its pickup is
    10 to 20 times larger and can also miss on the high side ([explanation](sediment.md#pickup-in-fast-flows-f_esform--3)).
    The river transport formula, `f_esform = 4`, is used here outside the range of its measurements (depths of 1 m and more),
    but in the flume experiment below it agrees with the measurements about as well as 3. Compute with both and look at the
    range ([explanation](sediment.md#river-transport-formula-f_esform--4)).
- **Mud (cohesive)**: give the effective settling velocity of the flocs directly (on the order of 1e-4 to 1e-3 m/s).
  Flocculation and consolidation are not represented explicitly. There are two ways to set it up.
  - **Mud alone**: reinterpret the suspended sediment as mud. Give the settling velocity as susp_wf (the Rubey derivation
    is unrealistic at clay grain sizes), regard the f_esform=1 law E = wf*esa*(tau*/tau*c - 1) as identical in form to the
    Partheniades law E = M(tau/tau_ce - 1), and calibrate susp_esa and susp_tausc to the mud's erosion rate constant and
    critical shear stress.
  - **Mud together with sand**: the suspended sediment is a single grain size, so represent the mud by one constituent of
    [water quality](wq.md). Give the initial amount on the bed as `fn_wq_bd0`, the settling velocity as `wq_vs` and the
    wash-off as `wq_wash_kf` and `wq_wash_tauc`. The wash-off rate is proportional to the amount on the bed, so while that
    amount is at its initial value, M = k_f x (amount on the bed). The ground elevation does not change, and the mud and
    the sand do not affect each other.

In the run-up zone settling dominates as the flow decelerates, and in
cells that dry out the entire suspended load is fixed to the bed. The
deposit thickness is obtained as the before/after difference of z
(f_out_z; the probe CSV also has hs and sd columns). The suspended
load being a single grain size (even with mixed grain sizes, f_bedmix,
only the finest class is suspended), the scope is deposit thickness and extent - the spatial
grain-size distribution (inland fining) is not represented. hs is a
passive scalar under the dilute assumption; high-concentration mud
flows (density currents) are out of scope.

There are four **examples**: two are compared with the measurements of flume experiments and two are idealized computations
at field scale.

[tsunami_dune](../../../examples/tsunami_dune/en/README.md) computes, without calibration, a large-flume experiment in
which a sandy seabed and a dune are eroded and the sand is deposited on land. With the default settling coefficient and the
Itakura-Kishi formula the total amount of sand carried inland is 0.6 to 1.1 times the measured one and the centroid of the
deposit lies 5.4 m too far inland on average. With `f_suspbeta = 1` the error of the centroid falls to 2.9 m and the amount
to 30 to 60 % of the measurement. With either setting the suspended concentration after the front has passed is at most
40 % of the measured one: the pickup in strong flow is too weak. With `f_esform = 3` in addition, the concentration becomes
0.9 to 1.0 times the measured one and the scour behind the dune 80 to 90 %, but the sand carried inland is 1.5 to 2.6 times
the measured one in six of the nine experiments: too much. In a trial that replaced only the pickup formula by the river
transport formula (`f_esform = 4`), the concentration was 0.63 to 0.91 times, the scour behind the dune 0.98 to 1.05 times and the
sand carried inland 1.3 to 2.3 times the measured one (developer.md §254).

[tsunami_deposit](../../../examples/tsunami_deposit/en/README.md) is an idealized section in which a tsunami about 7 m high
at the shoreline erodes the beach and the beach ridge and deposits sand and mud on the lowland, for the four combinations
with and without a coastal levee and a coastal forest. The sand on the lowland falls to about 20 % with the levee. With the
forest it falls to about half if undergrowth and roots protect the forest floor from erosion; on a floor of bare sand with the
[turbulence in the wakes of stems](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb) it is 75 to 110 %, hardly any
reduction. With other sand settings the ratio with the forest (floor not eroded) ranges from 40 to 60 % and the amount of sand
itself changes by a factor of more than three.

[tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md) computes in a small two-dimensional area how a tsunami
scours the floor of a coastal forest and how the trees whose roots have lost their support fall and are carried away
([Trees washed out and overturned](vegloss.md)). With the same wave, all the trees are lost within 15 minutes on a floor of
bare sand, and hardly any on a protected floor that is not scoured.

[tsunami_harbor](../../../examples/tsunami_harbor/en/README.md) computes a flume experiment of a tsunami
entering a harbor and compares the erosion and deposition around the harbor with the measurements. It gives the measured
offshore water level by prescribed water level cells and the soil depth only over the movable bed, and computes the pickup
in two ways: Itakura-Kishi (no calibration) and f_esform=1 with its coefficient fitted to the measured eroded volume. The
eroded volume comes close to the measurement, but the deposited volume is half the measured one and the sand deposited at
the centre of the eddy in the harbor is not represented. With `f_suspbeta = 1` and `f_esform = 3` together, without
calibration, the eroded volume is 1.1 times and the deposited volume 0.8 times the measured one, but the deposition at the
centre of the eddy stays thin. With the secondary-flow transport of suspended sediment
(susp_secflow), the sand gathers at the centre of the eddy, but too much; adding also the correction for the saturation
of the secondary flow in sharp bends (sec_sat) brings the deposition in the middle of the harbor close to the
measurement (with the coefficients at their defaults, checked with this experiment only; the sections "Sensitivity" and
"What this model cannot represent, and the limits of accuracy" of the example).

## 2. River-mouth deltas

The process in which a river entering still water
builds a mouth bar, bifurcates, grows lobes and switches channels can be
computed with settings alone, representing the sea as ordinary cells + an
initial water level as in [representing the sea and where sediment goes](geomorph.md#representing-the-sea-and-where-sediment-goes-common-to-all-processes) in the chapter and supplying both sand and mud (see the example
[examples/delta](../../../examples/delta/en/README.md), which also explains which mechanisms each
type of delta needs and gives the expected results). Minimal set-up: a flat
basin of ordinary cells 1.5-2 m deep
(f_htype=2, e0 = sea level), the far edge as a long-wave radiation boundary
(f_bc=2), a dug channel between dry non-erodible land (sd=0) with a section
inflow Q and a mud concentration inflow_cs (volume concentration
0.0002-0.001). Sand: f_fluvial + capacity feed fluv_bcfeed=1 (the upstream
reach delivers the equilibrium load); mud: f_suspend with an effective settling
velocity given directly (susp_wf about 1 mm/s, the cohesive-mud reading) +
f_bedfines=1 (only deposited mud is resuspended). fluv_slope=1 (spreads sand
over the bar flanks) and f_repose=1 are essential; f_secflow is not used. Keep the
default routing of the bed load, which follows the water flux (`fluv_route = 1`): with 0,
when the grid is coarse for the width of the channel (5 m for 30 m in the example), a
channel between banks one cell wide can run straight offshore, and neither a mouth bar nor a
bifurcation forms ("Edges of a channel where sand is deposited" in the
[limits of the edge-depth cap](dry_head_cap.md#4-limits-of-3)). With the transport of the wave
field (`f_wfsed = 1`) the routing becomes 0, so set `f_dry_head_cap = 2` there (stage 5 of the
example). morfac 100-200 for 1000-4000 h of morphological time (a 1000 m wide delta from
a 30 m wide channel needs about 4000 h and 1e6 m3 of supply; the domain should
extend 1500 m seaward and +-1300 m sideways). Expected behaviour: the more mud,
the narrower and deeper the distributaries; the less mud, the closer the delta is to a fan crossed by
wide, shallow channels that run through to the front. In the example (stage 2), the area of the land
and the rugosity of the shoreline were nearly the same with much and with little mud when the
deposits had reached the same volume. With much mud the delta goes on to grow large, and finger-like
protrusions line its edge under water. A bird-foot, with a few long distributaries reaching offshore,
does not appear just by adding mud. The shape
differs between realisations (the instability of the bifurcation amplifies round-off; among
the 6 realisations of the example the volume of the deposit hardly changes, but the land area
differs by 4 % and the maximum radius by 5 %), so argue with the statistics of several
realisations with a few cm of noise on the bed. To look at the effect of banks hardened by vegetation,
combine alternating floods and low flows with `f_fixation=1`, set `fix_tdec`
(decay while submerged) to about the duration of a flood and `fix_ctau_bank`
below the bed c_tau. In stage 3 of the example, the land between the two distributaries was
fixed and was hardly lowered, and the distributaries lengthened while staying narrower and deeper
than without fixation. The land between them was breached, and the flow moved to the east, about
1200 h later than without fixation (the volume of the deposit was nearly the same).
In a reference run with strong fixation and no decay, the fixed land was hardly eroded, and
the flow did not gather in one channel but branched into many narrow channels between the land,
which made a fan, not a bird-foot.
Resolve the distributaries with cells of 1/5 of their width or less.
To add a tide, place a strip of sea mask along the offshore side and give
the [tide level](tide.md) (fn_tide), and lower morfac so that the landform
change in one tidal cycle stays small (as a compromise with the computing
time, stages 6 and 7 of the example stop at 5 tidal cycles with morfac 24 and
240 and do not meet this condition; when the morfac of stage 7 was lowered to 120 and 60,
the volume of the deposit, the area of the land and the flats and the tidal exchange
agreed within 20 % (the flats are wider the lower morfac is), but the course of the
channels differed from run to run). Make the sides crossing the coast lateral Neumann
(f_bc = 3) and keep them well away from the mouth (600 m in the example; in trials with
the sides at 300 m, a low-tide channel reached a side and 2-38 % of the sand supply left).
In a small basin, update the
tide level every step (`dt_tiupdate` at or below the time step; the default update every minute can
excite a natural oscillation; "Water bodies with short natural periods" in
[tide level](tide.md#parameters-and-the-basis-of-their-defaults)).

![Setup pattern of a river-mouth delta: sea, boundaries, supply from the river, mechanisms to switch on](../../figs/geomorph_app_delta_en.svg)

Panels (a) and (b) are the plan and profile of the minimal configuration above: the sea is ordinary cells with
an initial level, the offshore edge radiates long waves, and the channel is cut between dry non-erodible land.
With tides, put a sea-mask band on the offshore edge and set the north and south edges to f_bc = 3. Panel (c)
lists the mechanisms and guide values, and (d) the shapes for high and low mud concentration. The sketch has
exaggerated scales and is not a computed result (computed results are in examples/delta).

## 3. Volcanic flows (debris avalanches, dense pyroclastic flows, lahars)

Density flows without bed erosion can be approximated with
the "equivalent fluid" setup `f_dbed = 0` (no exchange) plus
`f_dbres = 4` (Voellmy) or `5` (constant retarding stress) - the same
formulation level as dedicated volcanic-flow models. Initiate them with the
instantaneous mobilization (fn_dbinit; see the [ways to trigger](geomorph.md#debris-flow--landslide-f_debris--fn_dbinit--f_slide) in the chapter) or with a
sediment-laden inflow boundary (eruption supply rate), and fix stopped
material to the terrain with f_dbstop=1. Deposition, natural dam
formation, dam-break flooding, and rainfall-triggered secondary lahars
are all chained within a single run. If **entrainment of path
deposits** is needed (a debris avalanche growing by incorporating
colluvium or pyroclastic deposits along its path), use
`f_dbed = 4` (velocity-proportional entrainment E = δe·|V|) and give
the entrainable layer thickness as the soil depth sd (the mechanism
and setup are the same as in [§5 (snow avalanches)](#5-snow-avalanches-dense-flow) —
only the reinterpretation of the entrainable layer differs). Dilute
phenomena (pyroclastic surges, plumes, atmospheric ash transport) are
out of scope by design (see debris_plan.md §5). The equivalent fluid and the concentration-varying
mixture of §4 are compared in the figure at the end of §4.

## 4. Lahars (volcanic mudflows)

Lahars are generated by eruption-driven snow and
glacier melt or by the breach of a crater lake; they descend the valley
taking up deposits and water (bulking), then dilute downstream and
grade into a flood. They are treated not as an equivalent fluid but as a
**mixture whose concentration changes** (this is where using ENCflow
pays off).

- **Typical setup**: `f_debris = 1`; for the E-D use `f_dbed = 1`
  (Takahashi-type relaxation; delta_d sets how fast it deposits) or
  `f_dbed = 2` (Egashira-Ashida); for the resistance law use
  **`f_dbres = 4` (Voellmy, mu 0.05-0.1, xi 500) for fine ash slurries**
  or `f_dbres = 1` (Coulomb + Manning, phi 30-35 deg). The laminar
  resistance of the Egashira law (`f_dbres = 2`) scales with (h/d)^-2, so
  **with d50 of a millimetre or less the resistance vanishes and the
  velocity blows up** (it suits stony flows with d50 of centimetres or
  more). For boulder-dominated flows (sector-collapse origin, stony type
  descending a torrent) use `f_dbed = 3` + `f_dbres = 3`
  (Takahashi-Nakagawa). `f_dbwet = 1` (uptake of path pore water) is
  recommended as the first-order bulking effect. With infiltration
  (`fn_gwflow`) use `f_dbwet = 2` (the water that had soaked into the eroded
  layer returns to the surface, and the capacity added by deposition is filled
  from the local surface water). When the specific yield sy0 is given smaller
  than the porosity, use `f_dbwet = 3` (the retained water that moves with the
  soil is exchanged as well). Working
  example: [examples/ashfall_lahar](../../../examples/ashfall_lahar/en/README.md)
  (infiltration lowered by the ash → rainfall → mudflow → fan deposition, compared
  with before the eruption and with a check dam).
- **How to initiate**: an **erosion-triggered** start, in which the ash
  layer is given as an erodible soil layer sd and the rain runoff raises the
  concentration by erosion (no source needs to be specified; give the drop in
  infiltration caused by the ash directly as the infiltration capacity of
  [Groundwater](gwflow.md); examples/ashfall_lahar), a **sediment-laden segment inflow** at the
  upstream end (the supply hydrograph; inflow_cs of
  [Boundary conditions](boundary.md)), or a **chain** in which deposits
  from an earlier stage form a natural dam and breach (deposits fixed by
  f_dbstop=1 → overtopping breach → entrainment of downstream deposits).
  The collapse-depth distribution fn_dbinit is for sector-collapse
  origins. When an erosion-triggered start works on sheet flow on slopes
  (about 1 mm deep), make the threshold depth `dd`
  ([Shallow water flow computation](swflow.md)) well below the flow depth (about 0.2 mm).
  When it is comparable with the flow depth (the default 1 mm), cells switch
  between flowing and stopped, and grid-scale stripes of erosion and deposit
  grow.
- **Limits**: the thermal interaction of hot pyroclasts with snow and
  ice (the melt volume) is out of scope; give the meltwater as an inflow
  hydrograph. Dilute systems (pyroclastic surges) are out of scope
  (debris_plan.md §5).

![Setting up volcanic mass flows and lahars: equivalent fluid vs concentration-varying mixture, how to start](../../figs/geomorph_app_volcanic_en.svg)

Panel (a) is the equivalent fluid of §3: a flow that exchanges nothing with the bed (its concentration does not
change) stops and is fixed into the terrain. Panel (b) is a lahar: erosion and pore water along the path raise
the concentration (bulking), and downstream it deposits, dilutes and turns into a flood; the concentration line
sketches this sequence and is not a computed result. Panel (c) shows the four ways to start the flow.

## 5. Snow avalanches (dense flow)

The equivalent-fluid setup of [§3](#3-volcanic-flows-debris-avalanches-dense-pyroclastic-flows-lahars) is
also the standard formulation for dense-flow snow avalanches. The
Voellmy law (μ + gV²/ξ) was originally developed for avalanches, and
the workflow is the same as operational avalanche models: give the
release area and fracture depth, and compute runout and deposition.
Voellmy dynamics are density-independent (both driving and resistance
are in acceleration form, so density cancels), which is why snow being
much lighter than water does not affect the runout computation.
Avalanches **borrow** the sediment-flow model, reinterpreting its
reservoirs in snow terms (the parameter names keep their sediment
vocabulary):

| Model quantity (sediment name) | Reinterpretation for avalanches |
|---|---|
| sd (soil depth = movable layer) | entrainable snow depth along the path |
| hs (sediment column) | (net) volume of flowing snow |
| z (elevation) | snow-surface elevation (z − sd is the ground) |
| fluv_porosity λ | snow-porosity interpretation (keep it small so hs ≈ snow depth) |
| collapse depth D of fn_dbinit | fracture depth of the release area |
| bed fixing of f_dbstop | deposition of the stopped snow (debris) |

Through this reuse, the verified conservation machinery (solid budget
and the co-update identity) applies to snow as well. Dense-flow snow
avalanches and sediment density flows are the same "granular
shallow-water flow", so the reuse rests on an identity of
formulation, not on appearances.

![Reading a dense snow avalanche through the sediment model: sediment containers in the language of snow](../../figs/geomorph_app_avalanche_en.svg)

Panel (a) places the reinterpretation of the table above on a slope section: z is the elevation including the
snow surface, sd the entrainable snow on the path, z − sd the ground, and the fracture depth of the release zone
is the release depth D of fn_dbinit. The flowing snow hs grows by entraining the snow on the path, and stopped
snow is fixed into the terrain by f_dbstop. Panel (b) summarizes the setup below and (c) what cannot be done.

- **Typical setup**: `f_debris = 1`, `f_dbed = 4`
  (**velocity-proportional entrainment** of path snow, E = δe·|V|; use
  0 if entrainment is not needed), `f_dbres = 4`
  (μ = db_mu ≈ 0.15-0.3 and ξ = db_xi ≈ 1000-3000 m/s² are the
  customary avalanche ranges), `f_dbstop = 1` (fix stopped material to
  the terrain). Give the release area and fracture depth (snow
  thickness) with `fn_dbinit`, and the release time with
  `db_reltime`. The **entrainable snow depth along the path is given
  as the soil depth sd** (sd0 / fn_sd; z is the snow-surface
  elevation and z−sd the ground; the entrainment coefficient
  `db_delte` is a calibration parameter, typically 0.01-0.05).
  A small `fluv_porosity` (e.g., 0.1) makes hs read
  approximately as snow thickness. Keep `db_relsat` small (e.g.,
  0.1-0.15) - the mixture model carries a small amount of water as the
  carrier fluid, and that water remains and drains after the avalanche
  stops (a minor artifact if the amount is small). Steep terrain, so
  keeping `f_gravity_correction` above 0 is recommended (the default is 2).
- **Exchange the carrier together with the snow (long paths, or runs that grow a lot by entrainment)**: the
  setup above flows on the carrier water put in at release only, so the carrier thins as entrainment adds
  solids. A cell whose surface water h falls below the threshold depth `dd`
  ([shallow-water flow](swflow.md); default 1 mm) is treated as dry and the flowing snow in it is fixed to the
  terrain on the spot, so the thinner the carrier, the thicker the snow that gets fixed (with
  `fluv_porosity = 0.1` and `db_relsat = 0.15`, snow thinner than 6 cm at release and thinner than 26 cm once
  the avalanche has grown 4.4 times). Snow at the margins and the tail of the flow is left on the steep path
  and the deposit becomes rough from cell to cell. Combining `f_dbwet = 1` with `db_satbed = db_relsat` gives
  entrained snow the same share of carrier and lets stopped snow take its carrier with it, so the share is
  kept and no water is left after the avalanche stops (with `db_satbed = db_relsat = 1`, h + hs is the depth
  of flowing snow). Lower `dd` to about 0.1 mm as well (the threshold in terms of snow depth is
  dd/`fluv_porosity`; at 1 mm the inflow needed for the front to advance into a new cell changes with the time
  step, and the results depend on the time step). The numbers for each setting are in the worked example
  [examples/snow_avalanche](../../../examples/snow_avalanche/en/README.md).
- **Momentum of the entrained snow, and entrainment by thin flow**: by default the entrained snow joins the flow
  at the local flow velocity. With `f_dbmom = 1` the part needed to accelerate the resting snow to the flow
  velocity is taken from the flow (the treatment of SamosAT and AvaFrame; see section 3 of the
  [explanation](massflow.md)). Use 1 for avalanches that grow much by taking up the snow on their track (with
  0, an avalanche that takes up snow comes out so fast that it arrives several seconds earlier than one that
  takes up none). The entrainment law `f_dbed = 4` takes all snow the flow touches regardless of the flow depth,
  so in a computation that places the entrainable snow sd over a wide part of the slope, give the minimum flow
  depth for entrainment `db_hent` (0.3 to 0.4 m, the equivalent of a snow yield stress of 300 Pa, is a guide) or
  use Hungr's law `f_dbed = 5` (`db_er`), whose entrainment rate is also proportional to the flow depth. With
  neither and with snow placed everywhere, the thin snow at the margins of the flow spreads sideways while
  taking up snow, and the size of the avalanche ends up being set by the threshold depth `dd`. If the snow is
  placed over a chosen area, such as a band along the gully floor, the amount taken up is set by the amount
  placed even without the minimum.
- **Numerical setting for flows in a V-shaped gully resolved by the grid**: for avalanches (and likewise debris
  avalanches) in a V-shaped gully where the flow is 8 cells wide or more, specify `f_opening_dynamic = 0` of the
  shallow-water computation (no dynamic reassignment of blocked openings) when the dependence of the shape of
  the head of the flow on the direction of the gully is to be reduced. The default 3 is the closure of the
  passage widths for grid-wide channels and for rows touching valley walls whose diagonal neighbours are blocked
  by the ground; in a V-shaped valley resolved by the grid it widens only the passage of the bottom rows in which
  a thin flow advances, and the shape of the head of the flow depends on the direction of the valley
  ([passage-width adjustment](passage_width.md) §7). In the comparison with the exact solution of a uniform
  V-channel ([test/vchannel](../../../test/vchannel/en/README.md)), a computation with 0 gives a discharge 7 to
  11 % too small for a flow 8 cells wide, with a spread of 3 % over the flow directions (it approaches the exact
  solution as the grid is refined). In valleys with a flat floor and steep walls, and in valleys where the flow
  is a few cells wide or less, keep the default 3 (with 0 the passage width of the rows touching the valley walls
  is not handed back; in the debris-flow example debris_fan the sediment reaching the fan decreases by 8 to 11 %
  on the 5 m grid and by 30 % on the 20 m grid, where the floor is 1.5 cells wide, and on a grid coarser than the
  valley floor the flow cannot run down the valley).
- **What it cannot do (honest limits)**: (1) powder-snow
  avalanches are out of scope (an air suspension - outside the
  shallow-water approximation), (2) release is not predicted (the
  release area and fracture depth are inputs - the same as dedicated
  avalanche models, where release is given as a scenario), (3) impact
  pressures need conversion (F9999 is normalized by the freshwater
  density; use the flowing-snow density of 200-400 kg/m³ for avalanche
  impact pressures), (4) no automatic coupling with the snow (SWE)
  module (to chain from a winter snowpack run, convert SWE to sd in
  preprocessing), (5) the friction coefficients μ and ξ are one pair for the whole domain (the tables of
  operational models, which vary them with terrain class and altitude, cannot be used as they are), (6) the
  shape of the head of the flow in a gully (maximum flow depth, maximum speed, arrival time) changes with the
  orientation of the gully to the grid and with the grid spacing. The 8-neighbour grid estimates the flow in a
  gully a few cells wide somewhat too slow (the 7 to 11 % of the item above); where the gully runs along a grid
  axis the head comes out thick and slow, and where it runs diagonally, thin and fast. In the computations of
  the example, which specify `f_opening_dynamic = 0`, the arrival time at the gully mouth and the maximum speed
  in the gully change by about 10 % with the grid spacing (10 to 2.5 m), the maximum flow depth in the gully
  and the area and width of the deposit by about 10 % with the gully direction, and the thickness of the head
  of a flow that takes up no snow by about 20 % with the direction (a factor of 1.7 if the default 3 is kept).
  Under grid refinement the difference of the front position shrinks but that of the thickness of the head
  remains. The flow upstream of the head and the tip of the deposit hardly change (the tip of the deposit
  stays within 1 m for the direction and within −18 to +14 m for the grid spacing). The numbers for (5) and
  (6) are in the example
  [examples/snow_avalanche](../../../examples/snow_avalanche/en/README.md).
- A verified example is [test/avalanche](../../../test/avalanche/en/README.md)
  (release → entrained solids grow to 1.99 times the released solids → stopping on the flat;
  solid ledger at machine precision; for a sheet released at once on a uniform slope, the velocity and flow
  depth with the velocity-proportional law, Hungr's law, the minimum flow depth, and with and without the
  momentum switch are within 0.5 % of the solutions of the ordinary differential equations). The Voellmy steady uniform-flow
  analytic benchmark (agreement to a relative 3.7e-5) is continuously tested in
  [test/volcano](../../../test/volcano/en/README.md) configuration 1 (the same
  resistance law). A worked example is
  [examples/snow_avalanche](../../../examples/snow_avalanche/en/README.md) (an avalanche down a gully: how the
  amount of snow on the track changes its size and runout, a comparison of the runout with an empirical
  relation, a deflecting dam on the fan, and the dependence on the grid, the gully direction and the time
  step). Comparison with
  observed avalanche runouts has not
  been done. The "avalanche redistribution" in the glacier module is a
  slow slope redistribution of snow for accumulation - a different
  thing from the dynamic avalanche flow described here.

## 6. Sabo facilities (sediment-retarding basins, check dams)

The effect of a countermeasure facility is studied as a
two-case comparison (with / without). The difference is only in the
inputs (terrain and settings), and results are bit-reproducible
regardless of rank or thread count, so the difference between the two
cases is exactly the facility's effect, cleanly separated from
numerical noise.

![Representing sabo facilities: place them with terrain and soil depth, compare runs with and without](../../figs/geomorph_app_sabo_en.svg)

Panel (a) is a sediment-retarding basin (an excavation in the terrain), (b) an impermeable check dam (dam body
added to the terrain with sd = 0; filling → full → overtopping), and (c) the approximation of a permeable dam
(a culvert passes only water and all sediment is trapped = the upper bound of capture). The profiles are
sketches, not computed results.

- **Sediment-retarding basin (yusachi)**: just carve the excavation
  and widening into the terrain z in preprocessing. Deposition by
  slope reduction and deceleration (fixed to the terrain with
  f_dbstop=1) acts automatically, and the trap efficiency (deposit
  volume inside the facility / sediment inflow) and the sediment load
  passed downstream can be quantified from the time evolution of Hs
  and z and from D9999/F9999.
- **Closed-type check dam**: add the dam body to the terrain z and set
  the soil depth there to sd=0 (non-erodible). The time evolution of
  sedimentation -> filling -> crest overflow emerges automatically
  (the same framework as landslide-dam formation and overtopping). Example:
  [examples/ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) (a 5 m dam just
  upstream of the valley outlet; with terrain in which the slope water reaches the
  valley floor upstream of the dam, all the upstream flow passes the dam). To
  represent the body as a wall thinner than a cell, the channel levee
  (bank; [Channels](channel.md)) can be used - on overtopping the
  sediment (hs) crosses together with the water as a real flux.
- **Open-type (slit / grid) check dam**: being single grain size, the
  size selectivity ("trap coarse boulders and driftwood, pass fines
  and water") cannot be represented. Giving the dam body
  (non-erodible terrain) an outlet with a culvert
  ([Structures](structure.md); it transfers only the water and the
  dissolved water-quality substance and carries no sediment) yields the approximation "passes water, traps
  all sediment" = an **upper-bound estimate of trapping**. After
  filling, sediment passes downstream by crest overflow. The map-scale
  generation, transport and deposition of driftwood is handled by
  [Driftwood](driftwood.md) (culverts carry no wood either, so the
  trapping is likewise an upper-bound estimate; geometric size-selective
  trapping by member spacing vs. log length is out of scope of the
  driftwood module as well). Setting `culv_jam = 1` on the culvert of the
  outlet lets the wood piled up at the outlet reduce the conveyance and raise
  the water upstream of the dam (inlet loss;
  [capture and jamming at structures](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap)
  in the driftwood chapter). For a dam whose open part can be represented
  by cells (grid type and the like), making the cells of the open part capture
  cells for driftwood lets the jam of captured wood raise the water, slow the
  flow upstream and so retain sediment as well
  ([capture and jamming at structures](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap)
  in the driftwood chapter; the capture ratio is a given, and with a single grain
  size blockage by boulders cannot be represented).

## 7. Formation and breach of natural dams

The chain in which failed material or a debris flow blocks a river and forms a natural dam (landslide dam),
and the water ponded upstream overtops it and becomes an outburst flood, can be connected from the source to
the damage downstream inside one computation. Neither the shape of the dam nor the time of the breach is
prescribed: the deposit becomes terrain and the flow erodes it. A working example is
[examples/debris_dam](../../../examples/debris_dam/en/README.md) (first half: rain-triggered failure → debris
flow → natural dam → ponding; second half, continued from the save of the first half: overtopping → breach →
flood in a village and damage to houses, and a comparison of the conditions that make the breach rapid).

- **Configuration**:
  - Triggering: give the failure depth (`fn_dbinit`), or let the slope fail by itself from rain infiltration
    (`f_slide = 1` with [groundwater](gwflow.md); the initial saturation of the soil layer is `gw_sat0`).
    When the specific yield sy0 is smaller than the porosity, use `f_dbwet = 3` (the failed mass also carries
    its retained water). With `slide_phi` = `db_phi` and `slide_gamma` = ρw g (1 + sC*), a mass that fails
    when saturated flows out as it is ([explanation](massflow.md) §4).
  - Debris flow and deposition: `f_debris = 1`; `f_dbed = 3` and `f_dbres = 3` for the stony type. With
    `f_dbstop = 1` the sediment that has stopped becomes terrain (the dam).
  - Stability test in the ponded area: the slopes under the lake and the dam are also judged, so use
    `f_slide_seep = 1` (the default formula estimates the safety factor of a saturated slope under still
    water at about half its value). `slide_dmax` keeps a thick deposit from failing at once (keep it
    within about 0.3 times the grid spacing, since a larger value lets the fluidisation propagate to the
    neighbouring cells, but not shallower than the slip surface of the layer that is to fail; §4 of the
    [explanation](massflow.md)), `f_slide_wet = 1` stops the cascade at
    steps. `f_slide_noflow = 1`, which skips the bed under flowing sediment, is the default when the
    stability test is used (the layer under a thin film is still judged).
  - Erosion by the overflow: a dam deposited by a debris flow is saturated, so the saturated-bed erosion
    formula (coefficient `db_delte`) acts. Use `f_dbimm = 1` for the equilibrium concentration on gentle
    slopes and bed load, `f_fluvial = 1`, for the transport on gentle reaches (effective-shear ratio
    `fluv_taufac`; "Combination with bed load" in §3 of the [explanation](massflow.md)). `f_repose = 1`
    handles the walls of the breach. An unsaturated dam placed as terrain (an embankment, for example) uses
    the unsaturated-bed erosion formula with `f_dbunsat = 1`.
  - Damage downstream: maximum flow depth D9999 and maximum force F9999; houses swept away are handled by
    [house destruction and debris](bldgdebris.md).
  - Countermeasures: lowering the lake level by drainage uses a culvert or a pump of
    [structures](structure.md) (they carry water only).
- **What sets the speed of the breach**: the discharge in excess of the inflow is roughly "the rate at which
  the crest is lowered × the lake area" (the water balance of the lake). In the second half of the example
  (a 13 m high dam built by a debris flow, inflow 40 m³/s), lake volumes of 197,000, 490,000 and 848,000 m³
  give peak discharges of 307, 483 and 713 m³/s (8 to 18 times the inflow); coarsening the grains from 3 cm to
  10 cm gives 223 m³/s with the peak 16 instead of 8 minutes after the start of overtopping; and inflows of 20,
  40 and 80 m³/s give peaks of 438, 483 and 566 m³/s. A dam deposited by a debris flow that ran into the river
  has gentle faces (0.13 in the example); in computations with a dam placed at the start, steepening the
  downstream face from 0.12 to 0.25 raised the peak from 396 to 1,057 m³/s (2.7 times; developer.md §130.16,
  in Japanese). That the dam height and the stored volume matter, that coarse material makes the breach slow
  and that a larger inflow gives a larger peak agree with reports of cases, experiments and computations of
  natural dams (the sources are in [breach.md](../../../examples/debris_dam/en/breach.md) of the example).
- **Limits**:
  - The debris-flow laws use a single grain size. Combined with mixed grain sizes, `f_bedmix`, the range of
    grain sizes of bed load and armouring can be handled, but the debris-flow laws keep the representative
    size, and the grading affects the breach discharge only through bed load, so that the peak hardly changes
    (within 2 % of the single size with the same mean grain size in computations with a dam placed at the
    start; 1.03 times for the dam built by the debris flow in the example). The effect of coarse grains left
    behind stopping the erosion appears at the bed-load stage after the breach, when the coarsest class does not
    move ("A graded dam and the coarsening after the breach" in
    [breach.md](../../../examples/debris_dam/en/breach.md) of the example).
    While the debris-flow model is active, armour does not limit the erosion by default. With the selector
    `f_dbsel`, which limits the erosion to the movable size classes, the lowering of the breach channel after
    the breach almost stops. Whether the breach is delayed is decided by comparing the overflow depth with the
    coarsest class: for a dam with a flat crest and a thin overflow, the start of the breach varied from 35 to
    107 minutes and the peak from 197 to 259 m³/s with the form of the selector, so it cannot be used
    quantitatively (developer.md §144, in Japanese); for the dam of the example, whose overflow concentrates in
    a narrow notch, the delay is less than 3 minutes. Suspension of fines and hyperconcentration are not
    represented ([explanation](massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
  - The choice of the transport law on gentle reaches (with or without bed load, the effective-shear ratio,
    `f_dbimm`) changes the peak discharge by a factor of 1.5–2.5 (1.5 in the example, 2.5 in computations with a
    dam placed at the start; developer.md §130.16). The grain size is a calibration quantity too. For the dam of
    the example, an erosion coefficient `db_delte` seven times smaller changes the peak by less than a fifth (the
    breach is set mostly by the amount of sediment the flow can carry). Use the results together with empirical
    formulas and records.
  - Only erosion by overtopping is represented. Progressive failure by seepage inside the dam (piping) is
    not, and sliding failure is limited to the cell-wise infinite-slope test.
  - The breach cannot be narrower than the grid spacing. For a dam whose overflow concentrates in a narrow
    breach, sediment from the collapsed floor and walls of the breach can block it; the duration of the
    blockage changes with slight differences in the conditions, and the peak discharge scatters. In
    computations with a dam placed at the start, a dam whose crest was tilted with its lowest part a notch 10 m
    wide gave 312–325 m³/s in four runs on the 10 m grid (the inflow changed by −1 to +1 %), but on the 5 m grid
    the breach of the four runs was blocked for a total of 7–30 minutes and the peaks scattered over
    340–455 m³/s (1.1–1.4 times the 10 m grid; no convergence with respect to the grid spacing; developer.md
    §130.16). The dam built by the debris flow in the example (10 m grid) starts to be overtopped in the lowest
    cell of the crest, which becomes the breach, and the peaks of four runs with the inflow varied by ±1 % agree
    within 472–483 m³/s (a spread of 2 %), while the discharge after the peak parts by tens of per cent. Run
    several computations with slightly different conditions and grid spacings and check the spread of the
    results.
  - Excavating the dam as a countermeasure cannot be combined with erosion, because
    [prescribed bed motion](bedmotion.md) does not change the soil depth.
