# Groundwater (&list_gwflow and model-specific settings)

> English mirror of docs/users_guide/gwflow.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md) | [Rainfall-runoff chapter (choosing how to combine)](runoff.md)

Handles infiltration, storage, lateral flow, and exfiltration by
shallow groundwater. Enable it with `fn_gwflow`, choose the models in
the common settings `&list_gwflow`, and write the chosen models'
specific setting groups in the same file (groups for unused models may
remain in the file and are ignored - A/B comparisons only require
switching the selectors).
The equations, the basis of the defaults and the references of every model
are in [Groundwater models](gwflow_models.md). Which models to combine in a
rainfall-runoff computation is chosen in the
[Rainfall-runoff chapter](runoff.md).

**Contents**

- [Overall configuration (&list_gwflow)](#overall-configuration-list_gwflow)
- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Bucket model (f_gwvertical=1, &list_gwflow_bucket)](#bucket-model-f_gwvertical1-list_gwflow_bucket)
- [Green-Ampt (f_gwvertical=2, &list_gwflow_greenampt)](#green-ampt-f_gwvertical2-list_gwflow_greenampt)
- [Lateral flow (f_gwlateral=1, &list_gwflow_lateral)](#lateral-flow-f_gwlateral1-list_gwflow_lateral)
- [Weathered bedrock layer (f_gwlayer2=1, &list_gwflow_layer2)](#weathered-bedrock-layer-f_gwlayer21-list_gwflow_layer2)
- [Conduit continuum layer (f_gwconduit=1, &list_gwflow_conduit)](#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)
- [Well pumping / groundwater abstraction (f_gwpump=1, &list_gwflow_pump)](#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump)
- [Infiltration suppression by frozen ground (f_gwfrost=1, &list_gwflow_frost)](#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost)
- [Streambed exchange (f_gwbed=1, 2, &list_gwflow_bed)](#streambed-exchange-f_gwbed1-2-list_gwflow_bed)
- [Thin cutoff wall (f_gwwall=1, &list_gwflow_wall)](#thin-cutoff-wall-f_gwwall1-list_gwflow_wall)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Output and monitoring](#output-and-monitoring)
- [Worked examples of the format](#worked-examples-of-the-format)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

Groundwater in ENCflow is a **shallow-groundwater model** for runoff
analysis, with a soil layer and an optional weathered bedrock layer
(layer 2; natural confined aquifers and borehole-scale hydraulics are out of
scope). On top of these you can stack a **conduit continuum layer** (f_gwconduit) that
represents subgrid conduit networks - sewer networks, fractured
bedrock, and the like - as an equivalent continuum, and **well pumping
/ groundwater abstraction sinks** (f_gwpump).

![Groundwater storage and exchanges: shallow section and conduit continuum](../../figs/gwflow_layers_en.svg)

**Figure 1:** Groundwater storage and exchanges.

**(a) Example shallow-groundwater section.** This configuration combines
Green-Ampt infiltration, lateral flow and the optional weathered bedrock layer.
The arrows show infiltration into soil, head-driven lateral flow in each layer,
infiltration from layer 1 to layer 2, and capacity overflow returning to layer 1
or exfiltrating to the surface. Pumping is illustrated for the soil layer;
each well selects either soil or layer 2. Frozen ground reduces vertical
infiltration capacity; the thickness of a frozen layer is not resolved.

**(b) Exchanges of the optional conduit continuum.** The connection diagram
links storage hgc to surface water, one selected groundwater layer, neighbouring
cells and an outfall. Box positions and sizes do not represent burial depth or
pipe diameter. Surface exchange requires positive inlet density, and surcharge
requires both hgc > cap and conduit head above surface head. Outfalls discharge
only when conduit head exceeds receiving head: to the sea (outside the system)
if a sea neighbour exists, or otherwise to the conduit cell's own surface water.

The storage variables hg, hg2 and hgc represent **water volume divided by
cell area** (equivalent water depth). The blue groundwater bands depict **saturated
thickness**, hg / sy0 in soil and hg2 / gw2_sy in layer 2, rather than storage
depth itself. The respective capacities are sd × sy0 and gw2_depth × gw2_sy.
Figure 2(a) draws the relation for one cell column.
The bucket model is a separate configuration, incompatible with the lateral
flow and second layer shown in Figure 1(a).

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just the outputs that concern it.

## Overall configuration (&list_gwflow)

Choose the vertical part (surface <-> subsurface exchange) and the
lateral part (horizontal subsurface movement) independently, and stack
a second layer, a conduit continuum layer, and pumping sinks if needed.

| Parameter | Default | Meaning |
|---|---|---|
| f_gwvertical | 0 | Vertical model. 0: none (temporarily disabled), 1: bucket, 2: Green-Ampt |
| f_gwlateral | 0 | Lateral model. 0: none, 1: nonlinear Boussinesq |
| f_gwlayer2 | 0 | 1: enable the weathered bedrock layer (second layer) |
| f_gwconduit | 0 | 1: enable the conduit continuum layer (sewer networks, fractured bedrock, etc.) |
| f_gwpump | 0 | 1: enable well pumping / groundwater abstraction (sink) |
| f_gwfrost | 0 | 1: enable infiltration suppression by frozen ground (requires air temperature, fn_meteo) |
| f_gwbed | 0 | Streambed exchange (throttles the exchange between channel cells and groundwater). 1: limit form, 2: leakance form (requires the channel mask fn_rw) |
| f_gwwall | 0 | 1: enable the thin cutoff wall (a wall on the faces between cells; requires the lateral flow) |
| dt_gwflow | 0 | Update interval of the groundwater computation (s). 0 or less: every step. A positive value is rounded to every NINT(dt_gwflow/dt) steps (less than dt/2 stops), and each model advances with that interval dts as its time step (rates stay consistent with the thinning). The stability conditions of the lateral flow and the conduit layer depend on dts, so a coarser interval exceeds the limits more easily |
| gw_sat0 | 0 | Initial saturation of the soil layer (layer 1), in [0,1]. Sets the initial subsurface storage to gw_sat0 × sy0 × soil depth (the water-filled fraction of the drainable pore space; 0 = empty). Available in configurations with a model that uses the soil depth (Green-Ampt, lateral flow, layer 2; the bucket stops). Not used when the run starts from a saved state ([Suspend and restart](restart.md)) |

**Soil depth sd and specific yield sy0 belong to the geographic
information side** (f_sdtype/sd0/fn_sd, sy0 in &list_geoinfo; see
[the geographic information chapter](geoinfo.md)). They are read only
when a model that needs soil depth (Green-Ampt, lateral flow, layer 2) is selected, and a uniform sd0 left
unspecified (0) becomes 1 m (configurations in which only landform change uses the soil depth have no such
default).

**Combination with a building porosity (fn_gv)** -- The subsurface storage is a depth per unit cell area
(volume = hg × cell area): the soil layer under the buildings also holds groundwater, which flows laterally
(the same cell mean as the ground of the landform model; [sediment](sediment.md) §1). The surface depth is a
column in the voids between the buildings (volume = h × gv × cell area), so the exchange with the surface is
converted to match the volumes. Infiltration (bucket, Green-Ampt) divides the volume removed from the surface
by the cell area and adds it to the subsurface (the remaining capacity of the soil layer in the infiltration bound is
also converted to a surface depth before the comparison, so the subsurface storage fills exactly to its capacity);
exfiltration, the hand-over of the excess over the capacity, the
water released from the soil layer by the landform model and the spouting of the conduit layer become a surface
depth 1/gv times the subsurface depth (1/(gv × wfrac) on channel-width cells). The groundwater stage of
evapotranspiration evaporates from the ground between the buildings: the demand per unit void area is
multiplied by gv and drawn from the subsurface storage. The total of surface and subsurface water, Σ h × gv +
Σ hg, is conserved apart from rain, evapotranspiration and the exchange through the boundaries (gw and dbgw of
[test/gvsed](../../../test/gvsed/en/README.md)). Without the porosity in the conversion of the exchange, the total
water is not conserved when groundwater flows laterally through house cells (developer.md §148.7; differences from
earlier versions in §13 of the [supplement](gwflow_models.md)).

**Initial wetness of the soil layer (gw_sat0)** -- By default the soil layer starts empty (dry). To
start from a slope wetted by antecedent rain, or from streambed deposits filled with water, give a
uniform initial saturation with `gw_sat0` (one value for the whole domain; for a spatial distribution
or a water table in balance with the flow, use the saved state of a spin-up run as the initial
condition). Because the Green-Ampt infiltration capacity depends on the current storage, a wet soil
layer starts with a lower infiltration capacity. In the slope stability check (f_slide;
[Sediment and landform change](geomorph.md)), the initial saturated thickness acts directly as pore
water pressure.

**Typical configurations**

| Purpose | Configuration |
|---|---|
| Infiltration losses in an event flood | f_gwvertical=2 (Green-Ampt) only |
| Catchment hydrology (up to interflow) | f_gwvertical=2 + f_gwlateral=1 |
| Down to baseflow / low-flow recession | The above + f_gwlayer2=1 |
| Urban pluvial flooding (sewer drainage and surcharge) | f_gwconduit=1 (alone where imperviousness dominates; add f_gwvertical=2 to include infiltration) |
| Simplest loss model | f_gwvertical=1 (bucket) |
| River-aquifer exchange (return of floodplain ponding to the channel, lined channels) | Any of the above + f_gwbed=1 (fn_rw) |
| Bank storage during floods (water entering and leaving the bank aquifer as the river stage rises and falls) | f_gwvertical=2 + f_gwlateral=1 + f_gwbed=2 (fn_rw) |
| Subsurface dam or sheet-pile cutoff (leakage of the wall and flow over its crest) | f_gwlateral=1 + f_gwwall=1 (+ f_gwvertical=2 for recharge, + [fresh/salt two-layer](salt.md) at the coast) |

**Features of other chapters that act on groundwater**

| Feature (chapter) | Action on groundwater |
|---|---|
| Evapotranspiration fn_evap ([rainfall and meteorology](forcing.md#evapotranspiration-list_evap)) | Draws from the soil-layer storage hg in the stage after the canopy, surface water and storages (evap_hglim limits it by how dry the soil is). Does not touch layer 2 or the conduit layer |
| Water-level cells ([boundary conditions](boundary.md)) | The surface level is held, so water exchanged with the subsurface by infiltration and seepage enters or leaves the system (a saturated cell acts as a fixed head and takes in or gives out groundwater to its neighbours) |
| Forcing the groundwater head to the lake level, dam_gw ([structures](structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw)) | Sets the soil-layer storage of the lake cells to the value given by the lake level and exchanges the difference with the reservoir volume (with a lake at a fixed level, with the outside of the system) |
| Sea-side boundary of the fresh/salt two layers, f_salt_gw = 1 ([fresh/salt two layers](salt.md)) | In the cells next to the sea, exchanges groundwater by the head difference between the aquifer and the sea (lateral flow alone does not exchange with the sea) |
| Conduit intake of structure pumps, f_pump_src = 1 ([structures](structure.md)) | Draws from the conduit-layer storage before the groundwater computation (the destination of the discharge is in the structures chapter) |
| Landform change fn_geomorph ([sediment and landform change](geomorph.md)) | Erosion and deposition change the ground level and the soil depth; when the soil gets thinner, groundwater above the capacity comes out to the surface. The slope stability check (f_slide) uses the saturated thickness hg / sy0 as pore water pressure |
| Pore water of debris flows, f_dbwet = 2, 3 ([debris-flow supplement](massflow.md#stopping-f_dbstop-and-pore-water-f_dbwet)) | Exchanges the water in the pores of the bed with the soil-layer storage hg as the bed erodes and deposits |

## Just try it (minimal input)

The material and calibration values have defaults (the "Default"
column of the tables; the rationale is in developer.md §64). When a
value is unspecified, the default is adopted and the adopted value is
printed on screen with "(default)". The minimal input is **just the
model selectors of &list_gwflow and the specific groups of the chosen models in fn_gwflow** (the
model-specific groups may be empty, but the run stops when one is missing; the soil depth sd0 defaults to
1 m when unspecified):

```
&list_gwflow
  f_gwvertical = 2          ! Green-Ampt
  f_gwlateral = 1           ! lateral flow (to include interflow)
/
&list_gwflow_greenampt
/
&list_gwflow_lateral
/
```

The defaults are middle-of-the-road values that make the model "run"
(infiltration capacity of a sandy loam, soil depth of a forested
hillslope). When the type of problem is known, start from
[Recommended values by pattern](#recommended-values-by-pattern) and
calibrate against observations. Values for which 0 has a meaning
(gw_psif=0 constant infiltration capacity, gw2_ksh_mmh=0 no lateral
flow, gwc_inlet=0 no surface exchange, and so on) have no default.
Conversely, for the values that have a default (gw_ksv_mmh, gw_infil_mmh, gw_capacity, gw_ksh_mmh, gw2_depth,
gw2_sy, gw2_infil_mmh, fro_fifull, the capacity, invert and storage coefficient of the conduit layer, and sd0 of
the geographic information), a uniform value of 0 is taken as "unspecified" and the default is used (writing
gw_ksv_mmh = 0 does not make the ground impervious). To make the whole domain impervious, give a K_sv map
(fn_gw_ksv) of 0 or set f_gwvertical = 0. The conduit continuum layer also runs with the selector alone, but
without the inlet density gwc_inlet (or fn_gwc_inlet) it does not exchange with the surface, and without the
conductance gwc_cnd_m2s (or fn_gwc_cnd) it does not flow laterally.

**Combinations that stop at start-up** (also given in each section): the bucket with lateral flow or layer 2;
frozen ground without a vertical model; streambed exchange without a vertical or lateral model or without the
channel mask; exchange between the conduit layer and the soil layer (gwc_leak_layer = 1) without a soil-layer
model; exchange with layer 2 (= 2) or pumping from layer 2 without layer 2; a chosen model without its specific
group. Groundwater cannot be combined (the run stops) with [vertical unsaturated flow (VZ) runoff](vz.md) (fn_vz; it
has the same soil layer), [storage function runoff of zones](sfm.md) (fn_sfm; it puts the rain of the
same cells underground) or the plots of [paddy-field storage](paddy.md) (fn_pd_plot; infiltration and the
percolation loss would draw twice).

## Bucket model (f_gwvertical=1, &list_gwflow_bucket)

Equations and basis of the defaults: [supplement](gwflow_models.md#2-bucket-model-f_gwvertical--1).

The simplest model: moves surface water into per-cell subsurface
storage at a constant infiltration capacity.

| Parameter | Default | Meaning |
|---|---|---|
| gw_infil_mmh | 10 | Infiltration capacity (mm/h). Representative saturated conductivity of a sandy loam |
| gw_capacity | 0.2 | Subsurface storage capacity (columnar water depth, m). Equivalent to 1 m of soil x specific yield 0.2 |

The infiltration in each step is the minimum of "infiltration capacity
x time", the surface water depth, and the remaining capacity.
**Cannot be combined with the lateral model** (it stops because the
capacity would be doubly defined; if you need a constant infiltration
capacity with soil depth as the capacity, use Green-Ampt with
gw_psif=0).

**Outputs for this section**: storage in `Hg0001...` (`f_out_hg=1`; read it as the capacity ratio Hg / gw_capacity), the domain mean in the `S_grnd` column of the log, point time series in the probe column `hg` ([Output and monitoring](#output-and-monitoring)).

## Green-Ampt (f_gwvertical=2, &list_gwflow_greenampt)

Infiltration formula, regularisation and basis of the defaults: [supplement](gwflow_models.md#3-green-ampt-f_gwvertical--2).

Moves surface water into the soil layer at the infiltration capacity
of the Green-Ampt formula (piston approximation)
f_v = K_sv (1 + psi_f n_e / F). The storage capacity is soil depth x
specific yield. Saturated cells stop infiltrating, and the excess is
handled by the shallow-water side as surface water. The ponded depth is
not included in the infiltration capacity (deep ponding does not make
infiltration faster; for deep ponding on dry soil, infiltration is
underestimated).

| Parameter | Default | Meaning |
|---|---|---|
| gw_ksv_mmh | 10 | Vertical saturated hydraulic conductivity K_sv (mm/h). Representative of a sandy loam (values by soil texture in the recommendation table below) |
| gw_psif | 0 | Capillary pressure head at the wetting front psi_f (m). 0 degenerates to a constant infiltration capacity K_sv (the default = degenerate) |
| fn_gw_ksv | "" | Distribution map of K_sv (mm/h; if omitted, the uniform value gw_ksv_mmh is used) |
| fn_gw_psif | "" | Distribution map of psi_f (m; if omitted, the uniform value gw_psif is used) |

K_sv and psi_f can be given as areal distributions by maps, following
the land use (permeable pavement, infiltration facilities,
bare/paved-surface distinctions, and so on). The map K_sv may be 0;
cells with 0 are impervious (fully paved). A uniform value (gw_ksv_mmh)
of 0 is taken as unspecified and the default 10 mm/h is used; a negative
value stops the run. The soil depth sd0 (&list_geoinfo) defaults to 1 m when
unspecified.
With suction (psi_f > 0), a dry soil layer takes in up to psi_f × sy0 of water in one update on top of
K_sv × dts (the result of the regularization F_eff = max(F, K_sv × dts) that keeps the cumulative infiltration
F → 0 from diverging; 22 mm for a sandy loam with psi_f = 0.11 m and sy0 = 0.2;
[supplement](gwflow_models.md#3-green-ampt-f_gwvertical--2)).

**Outputs for this section**: storage in `Hg0001...` (saturated thickness = Hg / sy0); the total infiltration is the increase of `S_grnd`. The infiltration capacity itself is not written, so compare how `S_surf` and `S_grnd` grow under the same rainfall ([Output and monitoring](#output-and-monitoring)).

## Lateral flow (f_gwlateral=1, &list_gwflow_lateral)

Total head, Darcy flux and stability condition: [supplement](gwflow_models.md#4-lateral-flow-f_gwlateral--1).

Lateral Darcy flow in the saturated zone (2D, 8-neighbor; the same
diagonal partitioning as the ENC core). Groundwater moves in response to
head differences computed from the soil-base elevation and saturated
thickness (surface-water depth adds to the head when soil is saturated).
Storage above saturation capacity exfiltrates to the surface
(return flow = generation of saturation-excess overland flow). When a full
cell under ponded water loses water to the lateral flow, runs combined with
Green-Ampt refill it from the ponded water in the same step and keep it full
(the refill counts as infiltration; the cells that are not refilled are in
[supplement](gwflow_models.md#4-lateral-flow-f_gwlateral--1) §4).

![Head of the lateral flow and how to read Hg](../../figs/gwflow_lateral_en.svg)

**Figure 2:** Head of the lateral flow and how to read Hg (schematic; sizes and values are examples). (a) For one cell column, the relation between the output Hg (the column-equivalent depth $`h_g`$) and the saturated thickness $`h_g/s_y`$, the water table $`z - s_d + h_g/s_y`$ and the capacity $`s_d s_y`$ (example with $`s_d`$ = 1 m and $`s_y`$ = sy0 = 0.2: a saturated thickness of 0.5 m is Hg = 0.1 m). (b) A long section of a slope. Water flows down the difference in the cell head $`H = (z - s_d) + h_g/s_y`$ (▽), $`q = K_{sh} h_e (H_c - H_n) L/\Delta s`$ on each edge in eight directions. $`H`$ includes the elevation of the soil bottom, so on a slope water flows downhill even where Hg is the same. The interface thickness $`h_e`$ is the mean saturated thickness of the two cells, capped by the upstream one. A saturated cell adds its surface water depth $`h`$ to the head ($`H = z + h`$), and water above the capacity exfiltrates to the surface.

| Parameter | Default | Meaning |
|---|---|---|
| gw_ksh_mmh | 360 | Lateral saturated hydraulic conductivity (mm/h). 1e-4 m/s, about 30 times the K_s of a sandy-loam matrix (10.9 mm/h): an effective value for a hillslope including macropore and pipe flow ([basis](gwflow_models.md#4-lateral-flow-f_gwlateral--1)) |
| gw_eps | 1e-3 | Regularization thickness for the dry test and suppression of excessive outflow (m) |
| gw_diagratio | 1/3 | Diagonal partitioning (the default 1/3 makes the leading error term isotropic; 0 is equivalent to 4 neighbors; [Choosing the diagonal ratio d](diagratio.md)). The lateral flow in layer 2 and the saltwater zone of the two-layer fresh/salt model use the same passage widths. Differences from versions with another default: [supplement](gwflow_models.md#13-changes-that-altered-results-for-comparing-with-earlier-versions) §13 |
| f_gw_opening | 1 | Transfer of blocked diagonal shares (1: the passage width of diagonals blocked by outside or sea cells goes to the axis edges, so the conductance along walls equals the interior value; 0: none; [supplement](gwflow_models.md#4-lateral-flow-f_gwlateral--1); differences from versions with another default in §13) |

**Stability conditions** -- The scheme is explicit, so two conditions are checked at initialization and the
limit of each (dt limit) is printed (formulas in the [supplement](gwflow_models.md#4-lateral-flow-f_gwlateral--1)).
Both are checked once, on the initial topography, and not again when landform change makes a slope steeper.
When a limit is exceeded, lower dt or dt_gwflow, or K_sh.

- Diffusion condition (how fast head differences are smoothed; evaluated with the thickest soil cell
  saturated): the run stops when the groundwater update interval dts exceeds the limit
  (`dts exceeds the explicit stability limit (reduce dt/dt_gwflow or K_sh)`).
- Slope condition (on a steep slope, how fast the slope of the soil bottom carries the saturated water
  downstream; `slope dt limit`): exceeding it only gives a warning and the run continues. The outflow is only
  capped edge by edge at the upstream storage, so in cells of steep slopes beyond the condition the flow is
  held back, and a cell that drains through several edges can get a negative Hg. A negative Hg is not counted
  in `S_grnd`, so `S_total` appears to increase by that amount (developer.md §192.5, in Japanese).

**Boundaries** -- There is no flow to the outside of the domain (outside the mask) or to sea cells (fn_sw)
(no flux). Exchange between the aquifer and the sea is done by f_salt_gw = 1 of the
[fresh/salt two layers](salt.md). Water-level cells ([boundary conditions](boundary.md)) hold the surface level,
so while saturated they act as a boundary with a fixed head z + h (groundwater they receive seeps out and leaves
the system, and what they give to their neighbours is made up by vertical infiltration, up to the infiltration
capacity).

gw_eps, gw_diagratio and f_gw_opening are the geometry items of lateral flow,
and the lateral flow in layer 2 (next section) uses the same values. When
layer-2 lateral flow is used without lateral flow in the soil layer
(f_gwlateral = 0), the three geometry items are still read from this group if
it exists (gw_ksh_mmh is not used), and the defaults apply otherwise (the
transfer is on by default). The fluxes of the saltwater zone of the two-layer
fresh/salt model ([fresh/salt two layers](salt.md)) use the same passage widths,
so give `salt_diagratio` the same value as `gw_diagratio` (a different value
stops the run; developer.md §98, in Japanese). The conduit layer (`gwc_diagratio`) has its own
passage widths and is independent. For how to choose the diagonal share (1/3 is
isotropic for the lateral flow, 0.586 suits the conduit layer), see
[choosing the diagonal share d](diagratio.md).

When [water quality](wq.md) (fn_wq; f_wq_infil=1 is the default) is
enabled, dissolved substances in the groundwater move with the lateral
flow and return to the surface water where seepage occurs, at the
effective concentration set by wq_rg (at the groundwater concentration
when R=1; the retardation factor R of sorption is given on the
water-quality side). Only the lateral flow and the saturation-excess
seepage of layer 1 and well pumping from layer 1 (which takes it out of the system) carry
mass; water that leaves layer 1 by the other pathways (percolation into
layer 2, infiltration water into the conduits) carries no mass (see the
sections below and [Paths that carry matter and paths that do not](wq.md#paths-that-carry-matter-and-paths-that-do-not)
in Water quality).

**Outputs for this section**: the water table from `Hg0001...` as ground − soil thickness + Hg / sy0 (the gradient of Hg alone does not show the shape of the water table; Figure 2); seepage (return flow) from wet cells of `H0001...` during rainless periods. There is no seepage column; read it as the decrease of `S_grnd` matched by the increase of `S_surf` ([Output and monitoring](#output-and-monitoring)).

## Weathered bedrock layer (f_gwlayer2=1, &list_gwflow_layer2)

Equations and basis of the defaults: [supplement](gwflow_models.md#5-weathered-bedrock-layer-f_gwlayer2--1).

Inserts a second layer directly below the soil layer to hold a
slow-recession component (baseflow) with a long residence time. Water
percolates down from layer 1, moves laterally within layer 2, the
saturation excess returns to layer 1, and the excess of layer 1
exfiltrates to the surface.

| Parameter | Default | Meaning |
|---|---|---|
| gw2_depth | 3 | Layer thickness (m). Representative weathered zone of a granitic headwater |
| gw2_sy | 0.05 | Specific yield (effective porosity). A few percent in weathered rock |
| gw2_infil_mmh | 1 | Infiltration capacity from layer 1 to layer 2 (mm/h). Upper side of the saturated conductivity of weathered rock |
| gw2_ksh_mmh | 0 | Lateral saturated hydraulic conductivity of layer 2 (mm/h). 0 disables lateral flow (a capacity buffer). The eight-direction partitioning and the transfer of blocked diagonal shares follow the geometry items of &list_gwflow_lateral (previous section) |
| gw2_sat0 | 0 | Initial saturation [0,1]. In event runs, a calibration parameter that sets the baseflow discharge |

- **Cannot be combined with the bucket vertical model.** The bottom of layer 2 at z − sd − d2 uses the soil
  depth sd, so a soil depth is needed (overall configuration section). All values are uniform; there are no maps.
- By default (gw2_ksh_mmh = 0), layer 2 only receives water from layer 1. Water leaves layer 2 only by pumping
  from layer 2 (`gwp_layer = 2`) and by exchange with the conduit layer (`gwc_leak_layer = 2`). With lateral flow
  (gw2_ksh_mmh > 0), water flows inside layer 2 and the excess above its capacity returns to layer 1. Layer 2 does
  not exchange with sea cells or the outside of the domain (no flux, as for the lateral flow of layer 1).
- With lateral flow, the same two stability conditions as for layer 1 are checked with the coefficients of layer 2
  (gw2_ksh_mmh, gw2_sy, and the layer thickness gw2_depth as the thickness; the diffusion condition stops, the
  slope condition warns; the slope is that of the soil bottom, as for layer 1).
- For long runs, instead of specifying the initial saturation, we
  recommend **spin-up -> save -> reuse as the initial condition**
  (f_state_restore=2 in [Suspend and restart](restart.md)). Starting from a saved state does not use gw2_sat0,
  and a restart with a gw2_depth or gw2_sy different from the saved run is not checked (the saved storage is used
  as it is).
- Evapotranspiration does not touch layer 2.
- Substances of [water quality](wq.md) do not move into layer 2. Only water moves in the percolation from layer 1
  to 2 and in the lateral flow inside layer 2, and the water that returns from layer 2 to layer 1 is clean. The
  layer-1 concentration Cg/Hg appears higher with percolation into layer 2 and lower with water returning from
  layer 2 ([Paths that carry matter and paths that do not](wq.md#paths-that-carry-matter-and-paths-that-do-not)
  in Water quality).

**Outputs for this section**: the layer-2 storage in `Hg2` (rides on `f_out_hg`), restart in `gwflow_layer2.dat`. `S_grnd` is the sum of layers 1 and 2 ([Output and monitoring](#output-and-monitoring)).

## Conduit continuum layer (f_gwconduit=1, &list_gwflow_conduit)

Piecewise head, flux law, surface exchange, stability and conversion from pipe data: [supplement](gwflow_models.md#6-conduit-continuum-layer-f_gwconduit--1).

Represents **subgrid conduit networks** - sewer networks, fractured
bedrock, karst, farmland tile drains - as an "artificial confined
aquifer" with a per-cell storage capacity and 8-direction conveyances
(equivalent continuum approximation). When a cell exceeds its capacity
(pipe-full), it switches to a pressurized state in which the head rises
steeply (a pseudo slot), representing pressurized flow (surcharge).
Applications are expressed by parameter combinations:

| Application | Typical settings |
|---|---|
| Urban sewer network | Inlet density given (fn_gwc_inlet); no interlayer exchange (use gwc_leak_layer=1 for infiltration/inflow) |
| Bedrock / karst | No inlet density (specify it for sinkholes); gwc_leak_layer=2 (exchange with the weathered bedrock layer) |

| Parameter | Default | Meaning |
|---|---|---|
| f_gwc_fluxlaw | 2 | Lateral flux law. 1: linear, 2: sqrt (turbulent conduit flow, q proportional to the square root of the gradient) |
| gwc_cnd_m2s / fn_gwc_cnd | 0 / - | Conveyance density (m2/s; pipe-full discharge per unit width at unit hydraulic gradient). Uniform value or a map. 0 disables lateral flow |
| gwc_cap / fn_gwc_cap | 0.01 / - | Storage capacity (columnar m; total pipe volume / cell area). Cells with 0 have no conduits. The default is about an urban branch-sewer network |
| gwc_depth / fn_gwc_bot | 3 / - | Head datum (invert) elevation. Uniform burial depth (z - gwc_depth) or an elevation map (negative values allowed = invert below sea level) |
| gwc_sy | 0.05 | Storage coefficient while unconfined (in-pipe filling; (0,1]). cap / pipe height |
| gwc_slot_sy | gwc_sy/50 | Pseudo-slot storage coefficient while confined (<= gwc_sy; smaller = stiffer pressure response). Also 1/50 per cell for a mapped sy |
| fn_gwc_sy / fn_gwc_slot_sy | "" | Maps of the storage coefficients (take precedence over the scalars). Give them per cell when trunk and branch pipes of different section height coexist (sy = cap / pipe height) |
| gwc_sat0 | 0 | Initial filling ratio [0,1] |
| gwc_inlet / fn_gwc_inlet | 0 / - | Density of stormwater inlets / manholes / sinkholes (1/m2). Specifying it enables surface exchange |
| gwc_cw | 2.66 | Weir coefficient for inflow (m^1.5/s; per inlet, q = cw h^1.5 m3/s). The default is the weir coefficient (2/3)·0.6·sqrt(2g) ≈ 1.77 m^0.5/s × an inlet perimeter of 1.5 m |
| gwc_co | 0.15 | Orifice coefficient Cd A (m2). Used for pipe-full inflow and pressurized eruption |
| gwc_leak_layer | 0 | Interlayer exchange partner. 0: none, 1: soil layer, 2: weathered bedrock layer |
| gwc_leak_mmh | 10 | Interlayer exchange capacity (mm/h). From the higher head to the lower. Read only when gwc_leak_layer > 0 |
| fn_gwc_leak | "" | Map of the interlayer exchange capacity (mm/h). Takes precedence over the scalar. Cells with 0 do not exchange (lined reaches, sound pipes) |
| fn_gwc_outfall | "" | Map of the orifice coefficient Cd A (m2) of outfalls. Cells with a value are outfalls, placed on land cells with conduits (a sea cell or a cell without conduits stops the run). Discharges to the sea when adjacent to a sea cell, otherwise onto the surface of the cell itself (only while the conduit head exceeds the receiving head) |
| gwc_nsubmax | 100 | Cap on the number of lateral-conveyance subcycles (runaway guard of the automatic subdivision) |
| gwc_eps | 1e-3 | Regularization amount for the dry test (m, column equivalent). A cell storing this much or less does not flow laterally and does not discharge from an outfall (it stays as dead water) |
| gwc_eps_h | 1e-2 | Linearization width of the sqrt law (head difference, m) |
| gwc_diagratio | 2/(2+sqrt(2)) | Diagonal partitioning of the conduit layer itself (normally no need to change). Independent of `gw_diagratio` of the soil lateral flow. The default is the value that makes the eight passage widths equal, so a conduit one cell wide has the same conveyance (flow for the same gradient) along an axis and along a diagonal (developer.md §98, in Japanese; differences from earlier versions in §13 of the [supplement](gwflow_models.md)) |

![Surface exchange and outfalls of the conduit continuum layer](../../figs/gwflow_conduit_en.svg)

**Figure 3:** Surface exchange and outfalls of the conduit continuum layer (schematic; the capacity of the conduit storage is drawn as a pipe section). (a) Exchange in cells with a positive density $`N`$ of inlets, manholes and sinkholes. ① Inflow while not pipe-full uses the weir formula $`q = N c_w h^{3/2}`$, and ② inflow when pipe-full uses the orifice formula. ③ Water erupts when the conduit is pressurized ($`h_{gc} > c`$) and the conduit head $`H_c`$ exceeds the surface level $`H_s = z + h`$. Both inflow and eruption stop once the heads are equal. (b) An outfall is an orifice with a flap (no backflow) and discharges only while the conduit head $`H_c`$ exceeds the receiving head (the conduit need not be full). ① Next to the sea, the receiving head is the lowest level (tide) of the adjacent sea cells, and the discharge leaves the domain. ② On land, the receiving head is the surface water level $`z + h`$ of the cell itself, and the discharge becomes surface flow. The figure shows the invert of the outfall cell set at the ground (fn_gwc_bot), where water flows out before the conduit is full. A conduit below the ground (default invert $`z - 3`$ m) opens only once it is pressurized and $`H_c`$ exceeds $`z + h`$.

- Surface exchange switches automatically with the head difference: if
  the surface water level is higher, water flows in (weir type while
  unconfined, orifice type when pipe-full); if the conduit head exceeds
  the surface level while pressurized, water **erupts** (manhole
  surcharge to the surface).
- The stability condition of the explicit scheme is checked at
  initialization; when the groundwater update interval dts (that interval if dt_gwflow is given) exceeds the
  limit, the lateral conveyance is **automatically subcycled** (N = ceiling(dts/limit);
  "subcycles = N" is printed at initialization; a setting that exceeds
  the cap gwc_nsubmax stops the run). The stability limit is governed by
  the pseudo slot gwc_slot_sy, so when N is too large and the run is
  slow, relax slot_sy / gwc_eps_h or revisit the conveyance (paying the
  N-fold cost lets you keep a small slot_sy as it is). Only the lateral conveyance is subcycled; the exchange
  with the surface, the interlayer exchange and the outfalls run once per dts.
- gwc_leak_layer=1 requires the soil-layer system (Green-Ampt or
  lateral) to be enabled; =2 requires f_gwlayer2=1.
- **Outfalls** (fn_gwc_outfall): orifice-type open pipe ends. They have a
  built-in backflow flap (discharge only while conduit head > receiving
  head) and work whether unconfined or pressurized. The receiving side is
  decided by the cell's neighbourhood:
  - **Adjacent to a sea cell**: receiving head = the lowest water level
    (tide) of the adjacent sea cells. The discharged water is removed from
    the system (the sea is a fixed-level receiver) and S_total decreases
    by the discharged amount (the cumulative volume discharged to the sea is printed
    at the end; a restart from a saved state counts again from 0). Water whose head is below the tide level
    cannot drain by gravity, so draining a system below sea level is combined with the
    conduit intake of a drainage pump (f_pump_src=1 in
    [Structures](structure.md); the pumping station draws from the conduit layer before the groundwater
    computation). The invert may be at a negative elevation; the combination of a negative invert, sea outfalls
    and a pumping station is checked by [test/coastal_drain](../../../test/coastal_drain/en/README.md).
  - **No sea neighbour (land-side open outfall)**: receiving head = the surface water level z + h of the cell
    itself, and the discharged water is treated as surface flow (inside the domain = mass conserving). The outfall
    flows only while the conduit head exceeds the receiving head, so an outfall that opens to the surface, like an
    adit or culvert outlet, has the invert of its cell set at the ground elevation (fn_gwc_bot); it then flows out
    without waiting for pipe-full. With the conduit left below the ground (invert z − 3 m with the default gwc_depth), it
    flows only once the conduit is pressurized and its head exceeds z + h (eruption through inlets and manholes
    occurs only while pressurized, whatever the invert). Use it for qanat outlets and tile-drain outfalls
    ([examples/qanat](../../../examples/qanat/en/README.md) sets the floor of the tunnel at the ground at the exit).
  - **An outfall that gathers a large discharge in one cell**: the outfall
    discharges once per groundwater update interval dts, after the flow in the pipes (the
    subcycled lateral flow). What leaves at one time is at most the amount that lowers the conduit head to the
    receiving head. When the receiving head is above the pipe crown (the head of a full pipe), that is only the
    pseudo-slot water (gwc_slot_sy × head difference × cell area), so the discharge is capped at
    "that water ÷ dts" (smaller for a stiffer pseudo-slot, a larger dts and a smaller cell). When the receiving
    head is below the crown, the water of the part below the crown that is not pipe-full can leave too, and the
    cap is much looser. To discharge the
    flow of a whole catchment through one cell, make the outfall cell a
    chamber with a free surface (a pump well or outfall chamber: with
    fn_gwc_sy, storage coefficient = water surface area ÷ cell area and
    capacity = storage coefficient × chamber depth). Example:
    [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md).
- See [test/conduit](../../../test/conduit/en/README.md) for schematic experiments (with an analytic
  equilibrium check).

**Converting pipe data to parameters (preprocessing).** cap, cnd and sy
are converted in preprocessing from the specifications of the pipe
network (diameter, roughness, layout density). The conversion formulas
and the caveats when trunk and branch pipes coexist and for pipes laid as lines one cell wide are in the
[supplement](gwflow_models.md#6-conduit-continuum-layer-f_gwconduit--1) sec. 6. For a pipe laid as a line one
cell wide, give the conveyance density as its full-pipe conveyance C divided by the axis passage width (1−d)Δ
(C ÷ (0.414 Δ) with the default gwc_diagratio; with C ÷ Δ the line carries 0.41 times its capacity). A worked
script is [examples/coastal_compound_flood/gen_data.py](../../../examples/coastal_compound_flood/gen_data.py)
(an areal branch network and a trunk main one cell wide).
[examples/sewer_hybrid/gen_data.py](../../../examples/sewer_hybrid/gen_data.py) converts the branch network
with the same formula but gives the trunk main as C ÷ Δ, so the trunk main in the model carries 0.41 times its
nominal capacity.

**What it can and cannot do (range of the continuum approximation)**

- Can do: the **areal drainage capacity** of dense street-level
  networks, pressure propagation after pipe-full and the **spatial
  pattern of surcharge**, and the **two-way exchange** between the
  sewer system and surface inundation (dual drainage) - on the same
  grid and in the same time evolution as the surface water.
- Cannot do (limits in principle; see gwconduit_plan.md sec. 2):
  - **Tracking individual pipes and manholes.** It shows roughly where
    surcharge occurs, but cannot identify *which* manhole erupts.
  - **Control structures inside the network driven by operating rules** (relay pumps, weirs, gates, CSO
    overflow weirs). They sit outside conservation laws plus
    gradient-driven flow, so a continuum cannot represent them
    (the exit of the conduits can be represented by outfalls fn_gwc_outfall, and a pumping station drawing from
    the conduits by f_pump_src=1 in [structures](structure.md); standalone structures on the surface are covered by
    [internal hydraulic structures](structure.md); networks dominated
    by them belong to dedicated 1-D pipe-network models).
  - **Systems dominated by a single trunk main** (catchments where one
    pipe larger than the cell size controls the behavior). The
    homogenization premise breaks down.
- Other constraints:
  - **Multiple conduit layers cannot be combined in one run** (e.g.
    sewers plus bedrock; single instance).
  - The invert elevation is fixed at the start of the run and does not
    follow terrain evolution (fn_geomorph). Evapotranspiration does not
    touch the conduit layer. There is no exchange with sea cells except
    discharge through outfalls (fn_gwc_outfall).
  - [Water quality](wq.md) (wq_gwc_conc) can be coupled in the form of
    "a fixed concentration carried by the surcharge water and the water of
    land-side outfalls" (sanitary-risk assessment of sewer surcharge; a
    supply-side fixed-concentration approximation that does not solve the
    mass budget or advection inside the pipes; sea-side outfalls are
    removal to outside the system and are not covered). When wq_gwc_conc is given, inlet capture also
    removes the load of the flood water to the conduit side at the same
    rate with f_wq_gwc_in=1 (the default; `to_gwc_g` in wq.csv; 0 leaves
    it on the surface; without wq_gwc_conc the load of inlet capture stays on the surface). Infiltration water (gwc_leak_layer=1) moves only
    the water of layer 1 into the conduits; the subsurface mass of water
    quality is not carried with it.

**Outputs for this section**: the conduit storage in `Hgc` (rides on `f_out_hg`) and the total discharge from sea outfalls printed at the end ("outfall discharge total"). Surcharge appears in the surface `H0001...`, discharge from sea outfalls as a decrease of `S_total`. Restart in `gwflow_conduit.dat` ([Output and monitoring](#output-and-monitoring)).

## Well pumping / groundwater abstraction (f_gwpump=1, &list_gwflow_pump)

Equation: [supplement](gwflow_models.md#7-well-pumping-f_gwpump--1).

A sink that withdraws the specified pumping rate from subsurface
storage at a set of cells and removes it from the system (the
subsurface counterpart of the internal source &list_bound_source; for
water-supply / agricultural abstraction, pumping-induced drawdown, and
pumping-induced seawater intrusion). Up to 50 wells, numbered
consecutively from 1. Inline input holds up to 99 cells and 999 time-series points per well (give more in
files). A well cell outside the domain, on an inactive cell or on a sea cell stops the run.

| Parameter | Default | Meaning |
|---|---|---|
| gwp_cell(1:2,k,n) | - | Abstraction cells (i, j) of well n (multiple cells = well field / gallery) |
| fn_gwp_cell(n) | - | Cell list file (each line "i j"; takes precedence over inline) |
| gwp_q0(n) | - | Constant pumping rate (m3/s; positive = abstraction) |
| gwp_val(1:2,k,n) | - | Pumping rate time series (min, m3/s) (takes precedence over gwp_q0). Linear interpolation between points; before the first time and after the last the end values are held |
| fn_gwp_val(n) | - | Time series file (each line "min m3/s"; highest precedence) |
| gwp_layer(n) | 1 | Abstraction layer. 1: soil layer, 2: weathered bedrock layer (requires f_gwlayer2=1) |

- The demand is **divided equally** over the cell set, and the
  withdrawal at each cell is capped by that cell's storage (a dry well
  = supply-limited; no redistribution to other cells). A per-well
  summary of demand vs. actual withdrawal is printed at the end of the
  run so you can check for dry wells.
- Combined with the [fresh and salt water layers](salt.md)
  (f_salt_gw=1), pumping takes **fresh water first** (shallow well
  screen approximation). Whatever the fresh thickness cannot supply is
  taken from the salt layer (= salt contamination of the well). The
  surrounding salt water moves by lateral flow toward the head lowered by
  pumping, and the interface rises in the well cell and around it.
  Because the model is a single vertically integrated layer, however, the
  shape of the salt cone that rises beneath the well (upconing) and the
  time at which salt water starts to enter the well, which depends on the
  screen depth, are not represented
  ([notes on the fresh/salt layers](salt.md#biases-in-the-results-and-calibration)).
- Injection (negative rates) is not supported (a negative value stops the run; return flow /
  irrigation to the surface is given with &list_bound_source in
  [Boundary conditions](boundary.md)).
- A well is a cell-scale sink (borehole-scale hydraulics - well
  radius, skin, partial penetration - are not represented). The water level of the well cell comes out higher than in the real
  well (for square cells it corresponds to the level in a well of radius 0.163 Δx). Find the level in the real well with the
  [formula in the supplement](gwflow_models.md#7-well-pumping-f_gwpump--1), and check with that level whether the planned
  amount can be pumped.
- For pumping from an aquifer, give the lateral conductivity `gw_ksh_mmh`, the specific yield `sy0` and the soil depth `sd0`
  the values of the aquifer (the defaults are meant for the soil on hillslopes; see the table "Configuration and values by
  target" in [Recommended values](#recommended-values-by-pattern)). For the first one to several days of pumping, the
  drawdown comes out too small (because all the water given by the specific yield is assumed to drain at once). The example
  [examples/pumping_test](../../../examples/pumping_test/en/README.md) compares the model with three pumping tests.
- With [water quality](wq.md) enabled, the same fraction of the subsurface
  mass as of the water pumped from layer 1 is taken out of the system at the
  concentration of the well cell (with the retardation factor wq_rg only the
  mobile dissolved part 1/R, as for seepage; ledger column `out_intake_g` of
  `wq.csv`; pumping only the water would leave the mass in layer 1 and push
  Cg/Hg apparently higher; with a solubility wq_csat, the concentration pumped out is also capped at the
  solubility; differences from earlier versions in §11 of the
  [water-quality supplement](wq_models.md)). Layer 2 (the
  weathered bedrock layer) holds no mass, so pumping from layer 2 moves
  water only.
- The pumping rate is not written as a time series. The per-well totals (demand and actual abstraction) are only
  printed at the end, and a restart from a saved state counts them again from 0.

**Outputs for this section**: the drawdown of `Hg0001...` around the well cells (cone of influence) and, at the end, the per-well "demand / pumped / %" line for the achieved abstraction ([Output and monitoring](#output-and-monitoring)).

## Infiltration suppression by frozen ground (f_gwfrost=1, &list_gwflow_frost)

Freezing index, reduction factor and basis of the defaults: [supplement](gwflow_models.md#8-infiltration-suppression-by-frozen-ground-f_gwfrost--1).

To represent meltwater and rain running over frozen ground (snowmelt
floods, enhanced early-spring runoff), a **freezing index** FI
(degC.day) is accumulated per cell from the air temperature (fn_meteo
in [Rainfall and meteorology](forcing.md); lapse rate included), and a
reduction factor is applied to the vertical infiltration capacity
(Green-Ampt and bucket).

- Freezing index: freezing degree-days accumulate while the air
  temperature is below the threshold fro_tf, and thawing degree-days
  (times fro_ct) reduce it above the threshold (FI >= 0).
- Reduction factor (linear): fac = max(fro_fmin, 1 - FI/fro_fifull).
  The factor reaches its lower bound fro_fmin at FI = fro_fifull × (1 − fro_fmin) (with fro_fmin = 0,
  impervious at FI = fro_fifull).
- Snow insulation (optional): with fro_swe0 > 0, both freezing
  and thawing are attenuated by exp(-swe/fro_swe0) (under snow the
  ground cools - and thaws - more slowly). Snow (fn_snow in [Rainfall and meteorology](forcing.md)) is
  required (the run stops without it).
- A vertical model (f_gwvertical = 1, 2) and air temperature (fn_meteo) are required (the run stops without
  them).

![Freezing index and reduction factor](../../figs/gwflow_frost_en.svg)

**Figure 4:** Freezing index and reduction factor, accumulated day by day with the frozen-ground equations from a daily mean air temperature synthesized for illustration (neither observed nor computed). (a) Air temperature, (b) freezing index FI and (c) reduction factor fac (output Ff0001), compared without a cap (default) and with fro_fimax = 40 (twice fro_fifull). Without a cap, the FI built up in a long winter needs many warm spring days to melt; in this example infiltration comes back about a month later. (d) Snow insulation factor $`e^{-w/w_0}`$ ($`w`$: snow water equivalent, $`w_0`$ = fro_swe0).

| Parameter | Default | Meaning |
|---|---|---|
| fro_fifull | 20 | Freezing index at which the straight line of the reduction factor reaches 0 (degC.day). The practical calibration point. The default corresponds to freezing of the top 20-30 cm |
| fro_fmin | 0 | Lower bound of the reduction factor [0,1). 0 = fully frozen ground is impervious |
| fro_tf | 0 | Freeze/thaw threshold air temperature (degC) |
| fro_ct | 1 | Thawing efficiency (multiplier on thawing degree-days). Smaller values delay the spring thaw |
| fro_swe0 | 0 | e-folding snow water equivalent of the snow insulation (m). 0 = no insulation |
| fro_fimax | 0 | Cap on the freezing index (degC.day). 0 = no cap. A positive value must be at least fro_fifull (smaller stops the run). To keep the thaw from being unrealistically delayed after a long severe winter, about 1-2 x fro_fifull is recommended |
| fro_fi0 | 0 | Initial freezing index (degC.day). Set it to start an event run of the melt season "already frozen" |

- This is the simplest degree-day model (same philosophy as the
  degree-day snow model); soil temperature, frost depth, and unfrozen
  water are not solved. Fitting fro_fifull to observed runoff is the
  practical approach.
- The distribution of the reduction factor is output as `Ff0001`
  (1 = unfrozen, fro_fmin = fully frozen).
- The freezing index is a persistent state; across
  [Suspend and restart](restart.md) it is carried automatically by the
  private file gwflow_frost.dat (f_gwfrost must have been enabled at
  save time). The reduction factor at the restart time is also computed from the carried-over freezing index.

**Outputs for this section**: the freezing index is not written as a raster (its state is saved in `gwflow_frost.dat`). Check the effect as `Hg0001...` ceasing to grow and `H0001...` responding more strongly to the same rain or snowmelt ([Output and monitoring](#output-and-monitoring)).

## Streambed exchange (f_gwbed=1, 2, &list_gwflow_bed)

Equations, correspondence to MODFLOW RIV and to the solution of Hall & Moench, and typical values: [supplement](gwflow_models.md#9-streambed-exchange-f_gwbed--1-2).

On the cells of the channel mask (`fn_rw`; [Geographic information](geoinfo.md))
the exchange between surface water and soil-layer groundwater through the
bed and banks is throttled. In reality
the exchange between a river and its aquifer is often governed by a
clogged streambed layer (colmation) or by a lining, whose permeability
differs from that of the surrounding soil. Without it (f_gwbed=0) channel
cells connect to groundwater with the same infiltration capacity and
lateral conductivity as every other cell.

Two forms are available.

| f_gwbed | Form | Exchanged volume | Suited for |
|---|---|---|---|
| 1 | limit form | capped at a limit per unit area k_bed (independent of the head difference once the cap is reached; with a Green-Ampt vertical part the suction adds to it) | throttling the water entering the ground through the whole bed of a wide channel (three cells wide or more; example [estuary_barrage](../../../examples/estuary_barrage/en/README.md)), lined channels, return of floodplain ponding to the channel, throttling the seepage of a gaining river |
| 2 | leakance form | passes through the bed and bank layer as a Darcy resistance in series (proportional to the head difference) | narrow channels (one or two cells wide), bank storage during floods, comparisons that vary the river stage or the degree of clogging |

**Choosing by the width of the channel**: the leakance form applies the resistance only to the edges at the boundary
between channel and bank. In a channel three cells wide or more, the bed resistance does not act below the inner cells
(cells not touching a bank). The limit form throttles the vertical infiltration of every channel cell by k_bed, so it
can throttle the water entering the ground through the whole bed. Its losing side, however, depends on the grid and is
asymmetric between entering and returning (see "Entering and returning on the losing side" below). Neither form has a
resistance that acts in both directions over the whole bed of a wide channel.

![The two forms of streambed exchange](../../figs/gwflow_bed_en.svg)

**Figure 5:** The two forms of streambed exchange (cross-section of a channel three cells wide; schematic). (a) Limit form: in every channel cell the $`K`$ of the vertical infiltration capacity is replaced by $`k_{bed}`$ (one way; Green-Ampt keeps its suction term), and the discharge of the edges between channel and bank is capped at $`\lvert q \rvert \le k_{bed} L h_e`$ in both directions. (b) Leakance form with a connected river (water table within $`M = K_b/\lambda`$ of the bed): the vertical is not limited and surface water fills the column, and the bank edges carry the series resistance of the aquifer and the bank layer $`1/\lambda`$. The inner cell has no bank edge, so no bed resistance acts below it. (c) Leakance form with a disconnected river (water table deeper than $`M`$): the vertical infiltrates at $`K_b + \lambda h`$. Edges between two channel cells are not limited in any form.

**The limit form (f_gwbed = 1)** acts in two places.

- **Vertical (losing side)**: the vertical infiltration capacity of channel
  cells (gw_infil_mmh of the bucket, K_sv of Green-Ampt) is replaced by
  k_bed. This is one-way infiltration until the groundwater head reaches
  the capacity, i.e. a river perched above the aquifer. k_bed = 0 makes the
  bed impervious (concrete channel). The frozen-ground factor multiplies
  the replaced value. With Green-Ampt the suction term remains, and the infiltration capacity is
  k_bed × (1 + psi_f Δθ / F_eff) (on a dry bed about psi_f × sy0 extra enters in the first update; Green-Ampt
  section). To cap the vertical strictly at k_bed, give a map (fn_gw_psif) with psi_f = 0 on the channel
  cells.
- **Lateral (gaining and losing sides)**: in the lateral flow model
  (f_gwlateral=1) the edge discharge between a channel cell and a
  non-channel cell is capped at |q| <= k_bed x passage width x interface
  saturated thickness. The cap is the same in both directions, so a
  gaining river, where surrounding groundwater enters the channel and
  exfiltrates, is also throttled by k_bed. Edges between two channel cells
  are treated as aquifer continuity and are not capped; layer 2 and the
  conduit layer are not affected. The salt-zone flux of the
  [fresh and salt water layers](salt.md) is capped in the same form
  (capacity x passage width x saturated salt thickness).

**The leakance form (f_gwbed = 2)** takes the hydraulic conductivity of the bed layer K_b (gwbed_k_mmh) and the
leakance λ = K_b/M (gwbed_leak_1d; M is the thickness of the bed layer).

- **Lateral (gaining and losing sides)**: the Darcy discharge of the edges between a channel cell and a non-channel
  cell is multiplied by the factor λd⊥/(λd⊥ + K_sh) of the bed and bank resistance 1/λ in series with the aquifer
  (d⊥: the grid spacing normal to the interface). On a square grid, the conductance between the centre of the channel
  cell and the centre of the first bank cell becomes K_sh·b/(Δ + a), a = K_sh/λ. a is the resistance of the bank
  expressed as a length of aquifer, the streambank leakance of the solution of Hall & Moench (1972). The salt-zone
  flux of the [fresh and salt water layers](salt.md) is multiplied by the same factor.
- **Vertical**: if the water table of a channel cell is within M = K_b/λ below the bed, the river and the groundwater
  are taken as connected, and the cell is filled from the surface water without being limited by the infiltration
  capacity (the lateral factor carries the resistance of the exchange). If it is deeper, the river is disconnected and
  infiltrates at K_b + λh (h: water depth of the channel), the same as MODFLOW RIV. Channel cells do not use the
  Green-Ampt infiltration capacity (K_sv, suction). The frozen-ground factor multiplies the infiltration rate (a
  connected river stops only when the factor is 0).

**Entering and returning on the losing side**: in the limit form, water flowing from a channel cell into the banks is
taken from the groundwater of the channel cell, and the refill from the surface water at the next step's vertical
infiltration is capped at the infiltration capacity (k_bed; with Green-Ampt, plus the suction part) x the plan area
of the cell. It acts in series with the lateral cap through the face of
the bank, so the volume entering the banks depends on the grid and is asymmetric between entering and returning (the
thicker the aquifer and the smaller the cell, the earlier the refill cap acts; for a one-cell-wide channel, an aquifer
10 m thick and Δx = 5 m, it is about 1/5 of the lateral cap). The leakance form does not limit the refill of a
connected river, so the same resistance applies to entering and returning. Even with f_gwbed = 0 the refill of a channel
cell is capped at K_sv x the plan area of the cell, so for bank storage make K_sv of the channel cells large enough
([test/gwbank](../../../test/gwbank/en/README.md)).

| Parameter | Default | Meaning |
|---|---|---|
| gwbed_k_mmh | - | Uniform exchange capacity of the channel cells (mm/h): the exchange limit in the limit form, the hydraulic conductivity of the bed layer K_b in the leakance form. 0 is allowed (= impervious). Required unless fn_gwbed_k is given |
| fn_gwbed_k | "" | Map of the exchange capacity (mm/h). Takes precedence over the uniform value. Only the values on channel cells are used; cells with 0 do not exchange (lined reaches) |
| gwbed_leak_1d | - | Uniform leakance λ = K_b/M of the channel cells in the leakance form (1/day). 0 is allowed (= impervious). Required with f_gwbed = 2 unless fn_gwbed_leak is given. Stops when given with f_gwbed = 1 |
| fn_gwbed_leak | "" | Map of the leakance (1/day). Takes precedence over the uniform value. Only the values on channel cells are used |

- Either the vertical or the lateral model must be enabled, and the channel
  mask fn_rw must exist (otherwise initialization stops). The vertical part of the leakance form works only with
  Green-Ampt (f_gwvertical = 2) and cannot be combined with the bucket (f_gwvertical = 1). In the leakance form,
  initialization stops if a cell has only one of K_b and λ equal to 0 (K_b = 0 implies λ = 0).
- It only reduces fluxes, so the stability condition of the lateral flow is
  unchanged.
- Guide: measured riverbed permeabilities scatter over 1e-7 to 1e-3 m/s
  (0.36 to 3600 mm/h) and are often one to three orders of magnitude below
  the surrounding soil because of fine-sediment clogging. Gravel beds of
  alluvial-fan rivers exceed the soil; concrete channels are 0 (table of
  recommended values below). The leakance λ is K_b divided by the thickness M of the bed layer; with M of 0.1 to 1 m
  (our own guide), it scatters over about 0.01 to 900 1/day for the K_b range above. Back-calculating it from observed
  head differences and exchange between river and groundwater is the reliable way.
- Discrete accuracy of the leakance form: the channel cell and the first bank cell are connected by a single series
  resistance, so the error grows as the grid Δ becomes coarse compared with the resistance length of the bank
  a = K_sh/λ (in the leakance-form configuration of the verification of bank storage during a flood,
  [test/gwbank](../../../test/gwbank/en/README.md), the largest error of the storage is 0.6 % at Δ = a/4 and 1.2 % at
  Δ = a/2; a/2 is a trial run not included in the verification).
- Limits of the leakance form: in a wide channel (several cells wide) the resistance applies only to the edges at the
  margin of the channel, and the exchange through the whole bed inside the channel is not represented (edges between
  channel cells are not throttled). For rectangular cells (Δx ≠ Δy), d⊥ of the diagonal links is approximated as the
  distance between centres/√2. The unsaturated zone, partial penetration and bank slope are not represented. The
  connection criterion (water table within M of the bed) and not limiting the refill of a connected river are our own
  simplifications ([supplement](gwflow_models.md#9-streambed-exchange-f_gwbed--1-2)).
- There is no coupling with bed evolution (no variable k_bed or λ driven by the
  fines fraction).

**Outputs for this section**: no raster output. Check the effect on `Hg0001...` of the channel cells (it stays 0 when k_bed = 0) and on the rise of the channel `H0001...` without rain (gaining river). Read bank storage as the increase of `Hg0001...` of the bank cells from the start (x the cell area) ([Output and monitoring](#output-and-monitoring)).

## Thin cutoff wall (f_gwwall=1, &list_gwflow_wall)

Formulas and theory: [supplement](gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1).

A wall much thinner than a cell, such as the body of a subsurface dam, a row of sheet piles or a diaphragm wall, is put on the faces
between cells. The wall throttles the lateral flow of the groundwater below its crest with a leakance (hydraulic conductivity of the
wall ÷ its thickness). Groundwater above the crest flows as if there were no wall.

![How to place a thin cutoff wall, and the flow above and below its crest](../../figs/gwflow_wall_en.svg)

**Figure 6:** Thin cutoff wall (schematic). (a) The number map and the faces where the wall stands (plan). A wall stands on the faces between cells with different numbers, and the values of the cell with the larger number are used. (b) Flow above and below the crest (section).

**Placing the wall**

1. **Position**: make the number map fn_gwwall_zone. A wall stands on every face between cells with different numbers, so for a subsurface
   dam give 1 to the reservoir area and 0 to the seaward side. Every computed cell (sea cells too) needs a number. No wall stands between
   two sea cells.
2. **Leakance**: give λ = K_w ÷ t_w (hydraulic conductivity of the wall ÷ its thickness) in 1/day. If K_w is in m/s, multiply by 86400. For
   K_w = 1e-8 m/s and t_w = 0.55 m it is 1.6e-3 1/day. With 0 the wall lets no water through.
3. **Crest**: with the elevation of the crest gwwall_crest, groundwater above it passes over the wall. Without it, groundwater never passes over
   the wall.
4. **Differences from place to place**: the leakance and the crest can also be given as maps. Of the two cells beside the wall, the values of the
   cell with the larger number are used. Faces of cells whose crest is lower than the base of the aquifer (ground elevation − soil depth) have no
   wall (gaps and ends of the wall).

```
&list_gwflow
  f_gwvertical = 2                   ! Green-Ampt
  f_gwlateral = 1                    ! lateral flow (required)
  f_gwwall = 1                       ! thin cutoff wall
/
&list_gwflow_wall
  fn_gwwall_zone = 'wall_zone.txt'   ! number map (1 in the reservoir area, 0 on the seaward side)
  gwwall_leak_1d = 1.6e-3            ! leakance (1/day)
  gwwall_crest = 4.0                 ! elevation of the crest (m)
/
```

| Parameter | Default | Meaning |
|---|---|---|
| fn_gwwall_zone | "" | Number map (integers of 0 or more). Required. A wall stands on the faces between cells with different numbers |
| gwwall_leak_1d | - | Leakance of the wall λ (1/day). 0 is allowed (= impervious). Required unless fn_gwwall_leak is given |
| fn_gwwall_leak | "" | Map of the leakance (1/day). Takes precedence over the uniform value. Only the values of the cells beside the wall with the larger number are used |
| gwwall_crest | 9999 | Elevation of the crest of the wall (m). The default is a large value that means groundwater never passes over the wall |
| fn_gwwall_crest | "" | Map of the crest elevation (m). Takes precedence over the uniform value. The cells used are the same as for the leakance |

- The lateral flow (f_gwlateral=1) is required. Initialization stops when the number map or the leakance is missing, when a cell has a number that is
  not an integer or has no number, and when the number is the same everywhere, so that there is no boundary.
- At start-up the number of faces of the wall and their length, the ranges of the leakance and of the crest, and the resistance of the wall as a length
  of aquifer are printed. Check here that the maps are as intended.
- The wall acts only on the lateral flow of the soil layer. With the weathered bedrock layer or the conduit continuum layer, the flow in those layers
  passes through the wall (this is printed).
- In the [fresh/salt two-layer model](salt.md) the flow of the salt water is throttled in the same way. A wall on the boundary with sea cells acts on
  the fresh and salt water that enters and leaves through the sea-side boundary (f_salt_gw = 1).
- The wall is not in the save files, so a run can be restarted with a wall from the saved state of a run without one (for example to compare the times
  before and after a subsurface dam is built).
- It only reduces the flow, so the stability condition of the lateral flow does not change.

**Which method to use**: a wall that lets no water through can also be represented by making the soil depth of the cells along the wall smaller, which
raises the base of the aquifer to the crest ([fresh/salt two-layer](salt.md#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill)). Use the thin
cutoff wall to look at leakage, and when the cells are much wider than the wall is thick.

**Accuracy**: a wall oblique to the grid axes leaks more because it becomes a staircase of faces (up to 1.2 times). To match the leakage, divide the
leakance by that factor. The resistance of the flow over the crest depends on the cell size. The formulas and figures of both are in the
[supplement](gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1).

**Outputs for this section**: no raster output. Check the effect of the wall by the difference of `Hg0001...` between the cells on its two sides. The
amount of water that passes through the wall is not written out ([Output and monitoring](#output-and-monitoring)).

## Recommended values by pattern

The defaults are middle-of-the-road values that make the model run.
When the target is known, start from the following (these are
calibration quantities; sources in developer.md §64).

**Green-Ampt parameters by soil texture** (Rawls, Brakensiek & Miller
1983; guides for gw_ksv_mmh, gw_psif and sy0. Tillage, compaction and
vegetation shift them by an order of magnitude)

| Texture | K_s (mm/h) | psi_f (m) | Effective porosity |
|---|---|---|---|
| Sand | 118 | 0.05 | 0.42 |
| Loamy sand | 30 | 0.06 | 0.40 |
| Sandy loam (K_s close to the default K_sv) | 11 | 0.11 | 0.41 |
| Loam | 3.4 | 0.09 | 0.43 |
| Silt loam | 6.5 | 0.17 | 0.49 |
| Clay loam | 1.0 | 0.21 | 0.31 |
| Clay | 0.3 | 0.32 | 0.39 |

(sy0 corresponds to the moisture deficit at the wetting front =
effective porosity minus the initial water content, so in a moist soil
it is smaller than the table, about 0.1-0.2. Of the defaults, only K_sv = 10 mm/h is the sandy-loam value;
psi_f is 0 (a constant infiltration capacity) and sy0 is 0.2)

**Configuration and values by target**

| Type | Configuration | sd0 (m) | K_sv (mm/h) | K_sh (mm/h) | Layer 2 | Notes |
|---|---|---|---|---|---|---|
| Event flood in a forested catchment | Green-Ampt + lateral | 0.5-1.5 | 50-300 | 1000-10000 | - | Forest soils infiltrate strongly; runoff is mainly lateral (interflow). K_sh is 1-2 orders above the matrix because of pipe flow. Matching the speed of storm runoff can require still larger values (see below the table) |
| Forested catchment down to low flow / baseflow | The above + layer 2 | as above | as above | as above | thickness 2-10 m, sy 0.02-0.1, infiltration 0.1-1 mm/h, lateral 10-100 mm/h | Lateral flow of layer 2 defaults to 0 (capacity only). For baseflow set gw2_ksh_mmh > 0 and gw2_sat0 (or spin up) |
| Infiltration loss on farmland / grassland | Green-Ampt only | 0.5-1 | texture table | - | - | psi_f also from the texture table. Compacted fields: 1/3-1/10 |
| Urban pluvial flooding (sewers) | Conduit layer (+ Green-Ampt) | 0.5-1 | 10 on green space only (0 on pavement via fn_gw_ksv) | - | - | gwc_inlet 0.005-0.02 /m2 (our own guide); cnd and cap converted from pipe data in preprocessing (see "Converting pipe data to parameters" above) |
| Sewer infiltration / inflow | Conduit layer + Green-Ampt + gwc_leak_layer=1 | as above | as above | - | - | leak 1-10 mm/h (larger for aged pipes; our own guide) |
| Bedrock / karst | Conduit layer + layer 2 + gwc_leak_layer=2 | 0.5-1 | 10-50 | - | thickness 10-50 m, sy 0.01-0.05 | gwc_inlet only at sinkholes; cnd is the conveyance of the fracture network (the ranges are our own guide) |
| Snowmelt runoff over frozen ground | Green-Ampt + frost + fn_snow | 0.5-1 | 10-50 | - | - | fifull 10-40 degC.day (smaller for moist soils), fro_swe0 0.05-0.2 m |
| River-aquifer exchange (return of floodplain ponding, losing reaches, lined channels) | lateral + streambed exchange limit (+ Green-Ampt) | 1-5 | 10-50 | 360-36000 | - | k_bed: clogged sand bed 1-100 mm/h, gravel bed 100-3600 mm/h, concrete channel 0. No default (required) |
| Bank storage during floods | Green-Ampt + lateral + leakance form of the streambed exchange (f_gwbed = 2) | aquifer thickness | soil value (not used on channel cells) | 360-36000 | - | K_b: same guide as k_bed above; λ = K_b/M (M 0.1-1 m). Make the resistance length of the bank a = K_sh/λ at least four times the grid. Verification [test/gwbank](../../../test/gwbank/en/README.md) |
| Pumping from an aquifer of sand and gravel | Lateral + [well pumping](#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump) | down to the bottom of the aquifer | - | 1700-9800 (the value of a pumping test if there is one) | - | sy0 0.2-0.3 (smaller to look at the first hours to days of pumping), gw_sat0 = initial thickness of the saturated zone ÷ sd0. Example [pumping_test](../../../examples/pumping_test/en/README.md) |
| Coastal aquifer saltwater wedge | Lateral + [fresh/salt two-layer](salt.md) | 5-20 | - | 3600-36000 | - | Sandy aquifer K 1e-3-1e-2 m/s, sy0 0.2-0.3 |
| Tidal response of a coastal aquifer, cutoff wall of a subsurface dam | Lateral + [fresh/salt two-layer](salt.md) (+ tide) | aquifer thickness | - | 3600-36000 | - | The tide reaches groundwater through the sea boundary of the fresh/salt two-layer model (f_salt_gw = 1). A leaking wall: [thin cutoff wall](#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) (λ is about 1.6e-3 1/day for a design value). A wall that lets no water through can also be represented by setting the soil depth of the wall column to "ground - crest" (f_salt_sill of the [fresh/salt two-layer](salt.md)). Examples [subsurface_dam](../../../examples/subsurface_dam/en/README.md) and [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) |
| Simplest loss (calibration-driven) | Bucket | - | 5-50 (infil) | - | - | capacity 0.05-0.3 m. The SCS S (0.06-0.17 m for CN 60-80) is a guide |

**Lateral conductivity and the speed of storm runoff**: the K_sh values in the table are a guide
to the effective value of hillslope soil; matching the speed of catchment storm runoff (the
flood concentration time, or the equivalent roughness of the kinematic wave method used in
practice) can require larger values.
In [examples/source_area](../../../examples/source_area/en/README.md) (35 km² cut out of the
50 m grid of Chichibu; soil 0.5 m, sy0 = 0.2), the runoff is close to an empirical formula for
the flood concentration time when K_sh = 36000-100000 mm/h, and the roughness that represents
the same runoff with surface flow alone is 2-1 (the equivalent roughness used for mountains in
practice, 0.4-0.8, is matched by 100000 mm/h). With 3600 mm/h the lag before slope water
reaches the channels is 8.7 hours (3.3 hours with 36000 mm/h), and this roughness is 5-10, an
order of magnitude above the values used in practice. The speed
at which the response travels down a slope is proportional to K_sh / sy0, and the most water
the soil can carry to K_sh × soil depth, so a layer with a small specific yield (layer 2 with
a small gw2_sy and a gw2_infil_mmh larger than the rain) gives a fast response even with a
small K_sh. A K_sh of this size is not a value of the soil matrix: it is an effective value
that lumps fast paths such as pipes together with the fast response that travels through
layers of small specific yield.

**K_sh of a single layer is an equivalent value of the model**: fitting the storm response
determines K_sh / sy0 and K_sh × soil depth, and K_sh has a value only once the soil depth and
sy0 are fixed (in the example above, a single layer with one tenth the K_sh and sy0 and ten
times the soil depth gives almost the same storm runoff). Just as the equivalent roughness of
the kinematic wave method is not a measurement of the roughness of the ground surface, it is
not a quantity to compare with measurements on samples or with field permeameter tests. If the
soil depth or sy0 is changed, K_sh has to be determined again. Other distributed models also
treat the lateral conductivity as a value to be calibrated. The discussion of what to call it
and of how other models treat it is in
[Supplement 2](../../../examples/source_area/en/README.md#supplement-2-what-the-lateral-saturated-conductivity-of-a-single-layer-is-equivalent-to)
of the example. This applies to the soil on hillslopes; for aquifers of sand and gravel, give the
conductivity measured by a pumping test as it is (example
[pumping_test](../../../examples/pumping_test/en/README.md)).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| Hg0001... | f_out_hg = 1 | subsurface storage depth of the soil layer (m; water volume divided by cell area) |
| Hg2 | rides on f_out_hg (f_gwlayer2=1) | storage depth of the weathered bedrock layer (m) |
| Hgc | rides on f_out_hg (f_gwconduit=1) | storage of the conduit continuum layer (m per cell area) |
| Hgs / Cg | rides on f_out_hg | subsurface salt storage of [Fresh and salt water](salt.md) / subsurface mass pool of [Water quality](wq.md) |
| Sd0001... | automatic (when a model uses the soil thickness) | soil thickness (m) |
| Ff0001... | automatic (f_gwfrost=1) | reduction factor of frozen ground (1 = unfrozen, fro_fmin = fully frozen) |

**Ledgers and log** (budget checks)

- With groundwater enabled the S column of the screen and Log.txt splits
  into **S_surf / S_grnd / S_total** (domain-mean storage depth in m;
  S_total also includes the water equivalent of snow and ice). S_grnd is the domain mean of the storage of the
  soil layer, layer 2 and the conduit layer (hg + hg2 + hgc), counting only positive values cell by cell. Read
  its change through the following paths.
  - Paths that increase it: infiltration (surface → soil layer), inflow through inlets and manholes (surface →
    conduit layer).
  - Paths that decrease it: seepage (the excess above the soil-layer capacity → surface), surcharge (a pressurized
    conduit → surface), outfalls (on land to the surface, at the sea out of the system), evapotranspiration from
    the subsurface, pumping (wells, and what pumping stations with f_pump_src = 1 in [structures](structure.md)
    draw from the conduit layer).
  - Moves within S_grnd (the total does not change): percolation from layer 1 to layer 2, leakage between the
    soil layer or layer 2 and the conduit layer.
  - Paths of other chapters: forcing the groundwater head to the lake level dam_gw, the sea-side boundary of the
    fresh/salt two layers (f_salt_gw = 1), the pore water of landform change and debris flows (the table in
    [Overall configuration](#overall-configuration-list_gwflow)).
  - Cells where Hg became negative on a steep slope beyond the slope condition
    ([Lateral flow](#lateral-flow-f_gwlateral1-list_gwflow_lateral)) are not counted, so S_grnd and S_total
    appear to increase by that amount.
- The conduit layer prints the total discharge from sea outfalls at the end,
  "gwflow_conduit: outfall discharge total = ... m3" (discharge to the sea
  leaves the system = S_total decreases; the discharge of land outfalls is not counted).
- Well pumping prints per well at the end "demand ... m3, pumped ... m3
  (... %)" (requested, actually pumped, achievement).
- The outfall and well totals cover only the current run (a restart from a saved state counts them again
  from 0).
- With evapotranspiration ([Rainfall and meteorology](forcing.md)) the column
  `ev_gw_m3` of `evap.csv` is the cumulative evaporation from the subsurface.

**Measurements** (probe and transect columns)

- The probe CSV has the subsurface storage depth `hg` (m) and the soil
  thickness `sd` (m) (always present; without groundwater `hg` is 0, and `sd` is the value when another feature
  such as landform change uses the soil thickness, 0 otherwise). Subsurface
  flow does not cross a transect.

**Restart**

- The soil-layer hg is part of the core state save. The bedrock layer,
  the conduit layer and frozen ground use the private files
  `gwflow_layer2.dat`, `gwflow_conduit.dat` and `gwflow_frost.dat`
  automatically. A model enabled at restart must also have been enabled at
  save, and disabling at restart a model that was enabled at save (its private
  file is in dir_save) also stops at initialisation so that its storage is not
  dropped silently (remove the file or use another dir_save if the drop is
  intended). A restart without fn_gwflow also stops if there are private files. The soil-layer hg is part of
  the core state and is read, but a restart that does not compute groundwater (no fn_gwflow, or all models set
  to 0) does not update it, does not draw evapotranspiration from it and does not count it in S_grnd (a warning
  is printed when hg is positive).
- Starting from a saved state does not use the initial wetness (gw_sat0, gw2_sat0, gwc_sat0) or the initial
  freezing index fro_fi0.

**How to read and check**

- Hg is a column-equivalent depth, not a water table (Figure 2(a)). Saturated thickness
  = Hg / sy0; water table ≈ ground − soil thickness + Hg / sy0 (lateral
  flow and Green-Ampt configurations; read the bucket model as the
  capacity ratio Hg / gw_capacity). The saturation Hg / (sy0 × Sd) is a
  precursor of slope failure ([Sediment and landform change](geomorph.md)).
- Seepage (return flow) appears as an increase of the surface depth H.
  Cells with H > 0 along valley floors of high Hg during rainless periods
  are seepage.
- In a closed domain without boundary outflow, S_total changes only by
  precipitation − evapotranspiration. When S_total does not match the
  precipitation (sum of Pr × dt), look for routes out of the system: edge
  boundaries, sea cells, outfalls and pumping, and also water-level cells, internal sources and structures, the
  percolation loss of paddy fields (which does not enter the groundwater), lakes at a fixed level with dam_gw,
  and the sea-side boundary of the fresh/salt two layers. A negative Hg (the S_grnd item above) also gives an
  apparent increase.

## Worked examples of the format

Annotated examples of all groups:
[examples/List_samples/list_gwflow.txt](../../../examples/List_samples/en/list_gwflow.txt).
For the overall picture of runoff computations combined with rainfall,
see [the rainfall and meteorology chapter](forcing.md).

## Tests and examples

The judgement formulas and the results are in the README of each case.

**Verification cases** (by model)

- Defaults and minimal input: [test/gwdefault](../../../test/gwdefault/en/README.md) — in four configurations
  (bucket; Green-Ampt, lateral flow and layer 2; Green-Ampt and frozen ground; Green-Ampt and the conduit layer
  with leakage to the soil layer), the results of the minimal input and of the input with the defaults written
  out are byte-identical, and the defaults printed are the expected ones.
- Vertical: [test/frost](../../../test/frost/en/README.md) (the subsurface storage when the freezing index lowers
  the infiltration capacity, compared with the analytical solution),
  [test/evapdry](../../../test/evapdry/en/README.md) (how the bucket storage decreases when evapotranspiration is
  limited by how dry the soil is, compared with the analytical solution).
- Lateral flow and layer 2:
  - [test/gwlateral](../../../test/gwlateral/en/README.md): lateral flow compared with the solutions of the
    linearised Boussinesq equation (spreading of a Gaussian mound at 4D, decay rate of a strip-shaped relief).
    Confirms that with the transfer of blocked diagonal shares (the default) the decay rates of strips three and
    one columns wide return to the interior theory (without the transfer only the three-column strip is computed,
    and it matches the prediction including the loss along the wall; 1 − d/2 = 0.833 times in a wall column and
    1 − d = 0.667 times in a one-column strip are predicted values; d = gw_diagratio = 1/3). Configuration 5 is a
    slope and checks the limits of the two stability conditions printed at start-up and the slope warning (it
    also shows cells where Hg becomes negative after the warning).
  - [test/gwmound](../../../test/gwmound/en/README.md): growth and decay of the groundwater mound beneath a
    rectangular recharge area (water infiltrated by Green-Ampt and spread by the lateral flow) compared with the
    solution of Hantush (1967).
  - [test/gwtani](../../../test/gwtani/en/README.md): constant rain on a steep slope with a thin soil layer; the
    time of saturation is set by the vertical arrival time (vertical infiltration dominates) and the steady
    saturated extent by the contributing recharge and the lateral transmissivity (lateral flow dominates),
    compared with kinematic predictions. A configuration with lateral flow in layer 2 only and a restart round
    trip with lateral flow enabled are also checked.
  - [test/gwtide](../../../test/gwtide/en/README.md): compares the tidal response (amplitude decay and phase lag)
    produced by the lateral flow and the sea boundary of the fresh/salt two-layer model with the solution of Jacob
    and Ferris, with the solutions including the reflection at an inland end and at a cutoff wall, and with
    Philip's solution for the rise of the mean water table.
  - [test/lake](../../../test/lake/en/README.md): the steady seepage, lake level and groundwater head between level-held and storage lakes joined to the lateral flow by forcing the groundwater head to the lake level (`dam_gw`), compared with the Dupuit solution. In a closed system it also checks the conservation of the total water of the lakes and the ground and the common level, and a save and restart round trip.
- Conduit continuum layer:
  - [test/conduit](../../../test/conduit/en/README.md): three schematic experiments confirm that a uniform field
    matches the analytical equilibrium in all printed digits and that the distribution of a local inflow is
    symmetric.
  - [test/coastal_drain](../../../test/coastal_drain/en/README.md): a regression test of a polder below the tide
    level that uses a negative invert, sea outfalls and a pumping station drawing from the conduits together (the
    equilibrium storage of the conduits matches the analytical value in the four printed digits).
  - [test/sewer_wq](../../../test/sewer_wq/en/README.md): a regression test that follows the E. coli of sewage
    overflowing from the sewers in heavy rain with the coupling of water quality and the conduit layer.
  - [test/dissol](../../../test/dissol/en/README.md): uses the water entering the sinks of the conduit layer as
    the source of limestone dissolution (a verification of the landform chapter).
- Pumping: [test/pump](../../../test/pump/en/README.md) (demand and actual abstraction agree, and the subsurface
  storage decreases linearly as predicted), [test/wqstruct](../../../test/wqstruct/en/README.md) (the ledger of
  water-quality substances carried out by well pumping), [test/saltledger](../../../test/saltledger/en/README.md)
  (the salt-water ledger of the fresh/salt two layers, including well pumping).
- Streambed exchange: [test/gwbed](../../../test/gwbed/en/README.md) (throttled gaining flow, the k_bed = 0 cut-off
  and the replacement of the vertical infiltration capacity in the limit form, and the lateral series resistance
  and the vertical infiltration and connection of the leakance form, compared with analytical values),
  [test/gwbank](../../../test/gwbank/en/README.md) (bank storage during a flood compared with the analytical
  solutions with no bed resistance (Cooper & Rorabaugh) and with a semipervious bank (Hall & Moench; leakance
  form)).
- Thin cutoff wall: [test/gwwall](../../../test/gwwall/en/README.md) (the tidal response across a semipervious and an
  impervious wall, steady flow through the wall, leakage of a wall at 45°, storage and overflow, and the blocking of a
  salt wedge, compared with theoretical values).
- Hand-over with other features (conservation of volume): [test/gwseep](../../../test/gwseep/en/README.md)
  (infiltration, lateral subsurface transport and return by seepage of water-quality substances),
  [test/gvsed](../../../test/gvsed/en/README.md) (infiltration, seepage, lateral flow and evapotranspiration, and
  the pore-water exchange of debris flows, in cells with a building porosity),
  [test/gwsect](../../../test/gwsect/en/README.md) (cells with a cross-section shape σ),
  [test/gwwidth](../../../test/gwwidth/en/README.md) (cells with a subgrid channel width).

**Examples**

- Runoff and infiltration:
  - [examples/source_area](../../../examples/source_area/en/README.md): an example on a real headwater catchment
    (35 km² cut out of the 50 m grid of Chichibu) that shows the growth and shrinkage of the saturated (runoff
    source) area and the outlet hydrograph with Green-Ampt and lateral flow, and compares them with runs without
    infiltration and with vertical infiltration only. It also shows how the surface-flow roughness that represents
    the same runoff (the equivalent roughness) changes with the lateral conductivity and the rain intensity, and
    that a layer 2 with a small specific yield gives equally fast runoff.
  - [examples/detention_infiltration](../../../examples/detention_infiltration/en/README.md): infiltration
    facilities of development sites given by the infiltration-capacity map (fn_gw_ksv), and how they work in
    ground with a deep and a shallow water table under a long storm.
  - [examples/snowmelt_frost](../../../examples/snowmelt_frost/en/README.md): with frozen ground and snow
    insulation, compares how the spring runoff and the water soaking into the ground change with the way the ground
    freezes and the timing of snowfall, for the same amount of snow.
- Urban drainage and the conduit layer:
  - [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md): example settings and input generation
    that represent a trunk and a branch network in the same conduit layer (the conveyance density of the trunk is
    C ÷ Δ, so the trunk in the model carries 0.41 times its nominal capacity;
    [conduit layer section](#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)).
  - [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md): an example that
    combines the conduit layer (branch network, trunk, pump well), a sea outfall and Green-Ampt with the tide, a
    seawall and a pumping station drawing from the conduits, and compares the flooding of a coastal town when heavy
    rain, a storm surge and a high water table coincide.
  - [examples/qanat](../../../examples/qanat/en/README.md): an example combining the conduit layer with layer 2 to
    represent the collection, conveyance and outlet flow of a qanat (tunnel) that collects the groundwater of a
    fan, and to compare how a nearby pumping well reduces and dries up the flow.
- Rivers and groundwater:
  - [examples/river_bank_storage](../../../examples/river_bank_storage/en/README.md): with the leakance form of
    the streambed exchange, compares the water stored in the banks during a flood and how slowly it returns, by
    flood duration, ground, clogging and valley width.
  - [examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md): with the limit form of the
    streambed exchange and the fresh/salt two layers, looks at how an estuary barrage affects the salt wedge of a
    tidal river and the salt water entering the aquifer from the bed.
- Well pumping:
  - [examples/pumping_test](../../../examples/pumping_test/en/README.md): compares the drawdown around the well, and the
    recovery after the pump is stopped, with the measurements of three pumping tests in unconfined aquifers of sand and
    gravel. It also shows how to choose the conductivity and the specific yield, and how to read the water level of the
    well cell.
- Coastal aquifers:
  - [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md): an example looking at the tidal
    response of a coastal aquifer and the tidal method, the tidal response across the cutoff wall of a subsurface
    dam, and the salt water left on the inland side of the wall.
  - [examples/subsurface_dam](../../../examples/subsurface_dam/en/README.md): follows the tide from the sea to the landward
    side of the cutoff wall of a subsurface dam in Okinawa, and compares it with observations at the ordinary wall and
    where a perforated pipe passes through the wall. It also shows how to read the hydraulic conductivity of a wall from
    the tides, and the limits of doing so.
  - [examples/coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md): with lateral
    flow, well pumping and the fresh/salt two layers, shows that sea water that soaked into the aquifer of a
    lowland flooded by a tsunami remains for years.
- Limestone dissolution (infiltration and the conduit layer as receivers of the water):
  - [examples/karst](../../../examples/karst/en/README.md): water gathering in depressions and disappearing
    underground through sinks (inlets of the conduit layer) deepens those places selectively and forms a group of
    dolines.
  - [examples/tower_karst](../../../examples/tower_karst/en/README.md): a Green-Ampt infiltration-capacity map
    separates the plain where rain soaks in from the bare rock where it runs off, and only the plain and the foot
    dissolve, so the relief of the towers grows (the soil-layer water drains to the conduit layer).
  - [examples/stone_forest](../../../examples/stone_forest/en/README.md): a limestone plateau dissolved along its
    joints splits into pillars and grooves, forming a stone forest (all rain soaks in by Green-Ampt and the
    soil-layer water drains to the conduit layer).

## What it cannot do, and the limits of accuracy

Details for each function are in "what it can and cannot do" of the
[conduit continuum layer](#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) and in the sections on well pumping,
frozen ground and streambed exchange. Those that concern the whole chapter are the following.

- **Only shallow groundwater is handled**: the soil layer and, if needed, the weathered bedrock layer; natural confined
  aquifers and deep groundwater are out of scope.
- **Lateral flow uses the Dupuit approximation**: the horizontal flow of the saturated zone is solved from differences of
  the total head (the Boussinesq equation), without the vertical component of the flow or horizontal flow in the
  unsaturated zone. Ponded water is added to the head of lateral flow only in saturated cells
  ([explanation](gwflow_models.md#4-lateral-flow-f_gwlateral--1) §4). In a thick aquifer the lag of the tide can be
  overestimated ([fresh/salt two-layer models](salt_models.md#2-tidal-response-of-coastal-aquifers) §2). The scheme is
  explicit, so the update interval has two stability conditions. Exceeding the diffusion condition stops the run at
  initialization; exceeding the slope condition only gives a warning, and Hg can become negative in cells of steep slopes
  ("Stability conditions" in [Lateral flow](#lateral-flow-f_gwlateral1-list_gwflow_lateral)).
- **Refill of the full soil layer under ponded water**: when a full cell under ponded water loses water to the lateral flow,
  it is refilled from the ponded water in the same step (the refill counts as infiltration). This is our own treatment,
  which regards the ponded water above a full soil layer as connected to the groundwater and does not limit the inflow to the
  full soil layer by the infiltration capacity. River cells with streambed exchange, frozen cells, cells with
  $`K_{sv}`$ = 0 and river cells with a σ cross section are not refilled, so where a full cell and a slightly short cell sit
  side by side under ponded water there, neighbouring cells can still become full in turn every step in a numerical
  oscillation. Where it oscillates, the same water goes back and forth between the ponded water and the soil layer, and the
  cumulative infiltration and seepage (for water quality, the amount of mass passing through the ground) come out large. A
  cell that is not refilled but is surrounded by refilled cells (such as a paved strip under ponded water) goes back and
  forth especially strongly. The total water and mass are conserved
  ([explanation](gwflow_models.md#4-lateral-flow-f_gwlateral--1) §4).
- **Vertical infiltration uses simple models**: the bucket has a constant infiltration capacity, and Green-Ampt is a piston
  flow in a variant that takes the cumulative infiltration as equal to the current storage (a design choice;
  [explanation](gwflow_models.md#3-green-ampt-f_gwvertical--2) §3). The distribution of moisture in the unsaturated zone
  (the Richards equation) is not solved. Frozen ground only lowers the infiltration capacity; the depth of freezing is not
  solved.
- **Groundwater exchange with the sea**: lateral flow alone does not discharge groundwater to the sea. Exchange with the
  sea is handled by `f_salt_gw = 1` of the [fresh and salt water layers](salt.md).
- **Wells and conduits work per cell**: a well is a sink per cell, without well radius, partial penetration and so on. The
  water level of the well cell comes out higher than in the real well
  ([well pumping](#well-pumping--groundwater-abstraction-f_gwpump1-list_gwflow_pump)). The
  conduit continuum layer represents a pipe network as an equivalent continuum, without individual pipes or manholes and
  without control structures operated by rules.
- **Water drains at the moment the water table goes down**: the specific yield is constant in time and the same for a falling
  and a rising water table. Real sand loses its water late, so for the first one to several days of pumping the drawdown
  comes out too small ([examples/pumping_test](../../../examples/pumping_test/en/README.md)).
- **Streambed exchange**: the leakance form puts the resistance only on the edges at the rim of the channel and does not
  represent exchange through the whole bed of a wide channel
  ([streambed exchange](#streambed-exchange-f_gwbed1-2-list_gwflow_bed)).
- **A cutoff wall acts only on the soil layer**: the thin cutoff wall does not stop the flow of the weathered bedrock
  layer or the conduit continuum layer. Water stored in the wall is not represented, and the amount of water that passes
  through the wall is not written out. The resistance of the flow over the crest depends on the cell size
  ([thin cutoff wall](#thin-cutoff-wall-f_gwwall1-list_gwflow_wall)).
- **What has been verified**: the tests check analytic solutions (the Gaussian spreading of the linearized Boussinesq
  equation, the steady Dupuit solution, the Hantush mound, bank storage after Cooper & Rorabaugh and Hall & Moench, and
  the tidal response after Jacob and Ferris), analytic values for pumping and frozen ground, the equivalence of defaults
  and the conservation of totals. The only numerical comparisons with measured groundwater levels are those with three pumping
  tests, in which one well was pumped for 2 to 18 days in an unconfined aquifer of sand and gravel
  ([examples/pumping_test](../../../examples/pumping_test/en/README.md)), and with the tidal response at a subsurface dam in
  Okinawa ([examples/subsurface_dam](../../../examples/subsurface_dam/en/README.md); the lag from the sea to the cutoff wall
  does not agree). Groundwater in the soil on hillslopes, and changes of the groundwater level over seasons or years, are not
  compared with measurements (examples/source_area does not compare with observations either).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Groundwater models](gwflow_models.md#references).
