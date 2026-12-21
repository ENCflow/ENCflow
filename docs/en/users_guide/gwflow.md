# Groundwater (&list_gwflow and model-specific settings)

> English mirror of docs/users_guide/gwflow.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Handles infiltration, storage, lateral flow, and exfiltration by
shallow groundwater. Enable it with `fn_gwflow`, choose the models in
the common settings `&list_gwflow`, and write the chosen models'
specific setting groups in the same file (groups for unused models may
remain in the file and are ignored - A/B comparisons only require
switching the selectors).
The equations, the basis of the defaults and the references of every model
are in [Groundwater models](gwflow_models.md).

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
| dt_gwflow | 0 | Update interval of the groundwater computation (s). 0: every step. If specified, must be at least dt (consistency is maintained through the effective time step) |
| gw_sat0 | 0 | Initial saturation of the soil layer (layer 1), in [0,1]. Sets the initial subsurface storage to gw_sat0 × sy0 × soil depth (the water-filled fraction of the drainable pore space; 0 = empty). Available with Green-Ampt or the lateral model (not with the bucket). Not used when the run starts from a saved state ([Suspend and restart](restart.md)) |

**Soil depth sd and specific yield sy0 belong to the geographic
information side** (f_sdtype/sd0/fn_sd, sy0 in &list_geoinfo; see
[the geographic information chapter](geoinfo.md)). They are read only
when a model that needs soil depth (Green-Ampt or lateral) is selected.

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
earlier versions in §12 of the [supplement](gwflow_models.md)).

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

## Just try it (minimal input)

The material and calibration values have defaults (the "Default"
column of the tables; the rationale is in developer.md §64). When a
value is unspecified, the default is adopted and the adopted value is
printed on screen with "(default)". The minimal input is **just the
model selectors of &list_gwflow in fn_gwflow** (the model-specific
groups may be empty; the soil depth sd0 defaults to 1 m when
unspecified):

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
Only the conduit continuum layer needs the inlet density gwc_inlet
(or fn_gwc_inlet).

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
cells with 0 are impervious (fully paved). The uniform specification
(gw_ksv_mmh) requires a positive value (default 10 mm/h when
unspecified). The soil depth sd0 (&list_geoinfo) defaults to 1 m when
unspecified.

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
| gw_ksh_mmh | 360 | Lateral saturated hydraulic conductivity (mm/h). 1e-4 m/s = 10 x the matrix value (effective value with macropore / pipe flow) |
| gw_eps | 1e-3 | Regularization thickness for the dry test and suppression of excessive outflow (m) |
| gw_diagratio | 1/3 | Diagonal partitioning (the default 1/3 makes the leading error term isotropic; the earlier default was 2/(2+sqrt(2)); 0 is equivalent to 4 neighbors; [Choosing the diagonal ratio d](diagratio.md)). The lateral flow in layer 2 and the saltwater zone of the two-layer fresh/salt model use the same passage widths |
| f_gw_opening | 1 | Transfer of blocked diagonal shares (1: the passage width of diagonals blocked by outside or sea cells goes to the axis edges, so the conductance along walls equals the interior value; 0: none = the earlier default; [supplement](gwflow_models.md#4-lateral-flow-f_gwlateral--1)) |

The stability condition of the explicit scheme is checked at
initialization; if dt exceeds the limit, the limit value is printed
and the run stops (lower dt or thin the updates with dt_gwflow).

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
seepage of layer 1 and well pumping (which takes it out of the system) carry
mass; water that leaves layer 1 by the other pathways (percolation into
layer 2, infiltration water into the conduits) carries no mass (see the
sections below and "Transport through groundwater" in
[Water quality](wq.md)).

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
| gw2_ksh_mmh | - | Lateral saturated hydraulic conductivity of layer 2 (mm/h). 0 disables lateral flow (a capacity buffer). The eight-direction partitioning and the transfer of blocked diagonal shares follow the geometry items of &list_gwflow_lateral (previous section) |
| gw2_sat0 | 0 | Initial saturation [0,1]. In event runs, a calibration parameter that sets the baseflow discharge |

- **Cannot be combined with the bucket vertical model.**
- For long runs, instead of specifying the initial saturation, we
  recommend **spin-up -> save -> reuse as the initial condition**
  (f_state_restore=2 in [Suspend and restart](restart.md)).
- Evapotranspiration does not touch layer 2.
- The subsurface mass of [water quality](wq.md) stays in layer 1. It is
  not carried by the percolation from layer 1 to 2 or by the lateral flow
  inside layer 2, and the water that returns from layer 2 to layer 1 is
  clean water (the layer-1 concentration Cg/Hg is pushed apparently
  higher).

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
| gwc_cw | 2.66 | Weir coefficient for inflow (per inlet, q = cw h^1.5 m3/s) |
| gwc_co | 0.15 | Orifice coefficient Cd A (m2). Used for pipe-full inflow and pressurized eruption |
| gwc_leak_layer | 0 | Interlayer exchange partner. 0: none, 1: soil layer, 2: weathered bedrock layer |
| gwc_leak_mmh | 10 | Interlayer exchange capacity (mm/h). From the higher head to the lower. Read only when gwc_leak_layer > 0 |
| fn_gwc_leak | "" | Map of the interlayer exchange capacity (mm/h). Takes precedence over the scalar. Cells with 0 do not exchange (lined reaches, sound pipes) |
| fn_gwc_outfall | "" | Map of the orifice coefficient Cd A (m2) of outfalls. Cells with a value are outfalls (conduits required). Discharges to the sea when adjacent to a sea cell, otherwise free outflow onto the surface of the cell itself |
| gwc_nsubmax | 100 | Cap on the number of lateral-conveyance subcycles (runaway guard of the automatic subdivision) |
| gwc_eps | 1e-3 | Regularization amount for the dry test (m) |
| gwc_eps_h | 1e-2 | Linearization width of the sqrt law (head difference, m) |
| gwc_diagratio | 2/(2+sqrt(2)) | Diagonal partitioning of the conduit layer itself (normally no need to change). Independent of `gw_diagratio` of the soil lateral flow. The default is the value that makes the eight passage widths equal, so a conduit one cell wide has the same conveyance (flow for the same gradient) along an axis and along a diagonal (developer.md §98, in Japanese; differences from earlier versions in §12 of the [supplement](gwflow_models.md)) |

![Surface exchange and outfalls of the conduit continuum layer](../../figs/gwflow_conduit_en.svg)

**Figure 3:** Surface exchange and outfalls of the conduit continuum layer (schematic; the capacity of the conduit storage is drawn as a pipe section). (a) Exchange in cells with a positive density $`N`$ of inlets, manholes and sinkholes. ① Inflow while not pipe-full uses the weir formula $`q = N c_w h^{3/2}`$, and ② inflow when pipe-full uses the orifice formula. ③ Water erupts when the conduit is pressurized ($`h_{gc} > c`$) and the conduit head $`H_c`$ exceeds the surface level $`H_s = z + h`$. Both inflow and eruption stop once the heads are equal. (b) An outfall is an orifice with a flap (no backflow) and discharges whether the conduit is full or not. ① Next to the sea, the receiving head is the lowest level (tide) of the adjacent sea cells, and the discharge leaves the domain. ② On land, the receiving head is the surface water level of the cell itself, and the discharge becomes surface flow.

- Surface exchange switches automatically with the head difference: if
  the surface water level is higher, water flows in (weir type while
  unconfined, orifice type when pipe-full); if the conduit head exceeds
  the surface level while pressurized, water **erupts** (manhole
  surcharge to the surface).
- The stability condition of the explicit scheme is checked at
  initialization; when dt (dt_gwflow) exceeds the limit, the lateral
  conveyance is **automatically subcycled** (N = ceiling(dt/limit);
  "subcycles = N" is printed at initialization; a setting that exceeds
  the cap gwc_nsubmax stops the run). The stability limit is governed by
  the pseudo slot gwc_slot_sy, so when N is too large and the run is
  slow, relax slot_sy / gwc_eps_h or revisit the conveyance (paying the
  N-fold cost lets you keep a small slot_sy as it is).
- gwc_leak_layer=1 requires the soil-layer system (Green-Ampt or
  lateral) to be enabled; =2 requires f_gwlayer2=1.
- **Outfalls** (fn_gwc_outfall): orifice-type open pipe ends. They have a
  built-in backflow flap (discharge only while conduit head > receiving
  head) and work whether unconfined or pressurized. The receiving side is
  decided by the cell's neighbourhood:
  - **Adjacent to a sea cell**: receiving head = the lowest water level
    (tide) of the adjacent sea cells. The discharged water is removed from
    the system (the sea is a fixed-level receiver) and S_total decreases
    by the discharged amount (the cumulative discharged volume is printed
    at the end). Water whose head is below the tide level cannot drain by
    gravity, so draining a system below sea level is combined with the
    conduit intake of a drainage pump (f_pump_src=1 in
    [Structures](structure.md)).
  - **No sea neighbour (land-side open outfall)**: receiving head = the
    surface water level of the cell itself. This is the daylight of an
    adit or culvert outlet: it discharges freely without waiting for
    pipe-full, and the discharged water is treated as surface flow
    (inside the domain = mass conserving). Use it for qanat outlets and
    tile-drain outfalls (note the difference from surcharge through the
    inlet density, which occurs only while pressurized).
  - **An outfall that gathers a large discharge in one cell**: the outfall
    discharges once per time step, after the flow in the pipes (the
    subcycled lateral flow). When the outfall cell is a full pipe, what
    leaves at one time is at most the pseudo-slot water that lowers the
    head to the receiving head (gwc_slot_sy × head difference × cell
    area), so the discharge is capped at "that water ÷ dt" (smaller for a
    stiffer pseudo-slot, a larger dt and a smaller cell). To discharge the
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
and the caveats when trunk and branch pipes coexist are in the
[supplement](gwflow_models.md) sec. 6; a worked script is
[examples/sewer_hybrid/gen_data.py](../../../examples/sewer_hybrid/gen_data.py).

**What it can and cannot do (range of the continuum approximation)**

- Can do: the **areal drainage capacity** of dense street-level
  networks, pressure propagation after pipe-full and the **spatial
  pattern of surcharge**, and the **two-way exchange** between the
  sewer system and surface inundation (dual drainage) - on the same
  grid and in the same time evolution as the surface water.
- Cannot do (limits in principle; see gwconduit_plan.md sec. 2):
  - **Tracking individual pipes and manholes.** It shows roughly where
    surcharge occurs, but cannot identify *which* manhole erupts.
  - **Control structures driven by operating rules** (pumps, weirs,
    outfalls, CSOs). They sit outside conservation laws plus
    gradient-driven flow, so a continuum cannot represent them
    (standalone structures are covered by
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
    removal to outside the system and are not covered). Inlet capture
    removes the load of the flood water to the conduit side at the same
    rate with f_wq_gwc_in=1 (the default; `to_gwc_g` in wq.csv; 0 leaves
    it on the surface). Infiltration water (gwc_leak_layer=1) moves only
    the water of layer 1 into the conduits; the subsurface mass of water
    quality is not carried with it.

**Outputs for this section**: the conduit storage in `Hgc` (rides on `f_out_hg`) and the total outfall discharge printed at the end ("outfall discharge total"). Surcharge appears in the surface `H0001...`, discharge from sea outfalls as a decrease of `S_total`. Restart in `gwflow_conduit.dat` ([Output and monitoring](#output-and-monitoring)).

## Well pumping / groundwater abstraction (f_gwpump=1, &list_gwflow_pump)

Equation: [supplement](gwflow_models.md#7-well-pumping-f_gwpump--1).

A sink that withdraws the specified pumping rate from subsurface
storage at a set of cells and removes it from the system (the
subsurface counterpart of the internal source &list_bound_source; for
water-supply / agricultural abstraction, pumping-induced drawdown, and
pumping-induced seawater intrusion). Up to 50 wells, numbered
consecutively from 1.

| Parameter | Default | Meaning |
|---|---|---|
| gwp_cell(1:2,k,n) | - | Abstraction cells (i, j) of well n (multiple cells = well field / gallery) |
| fn_gwp_cell(n) | - | Cell list file (each line "i j"; takes precedence over inline) |
| gwp_q0(n) | - | Constant pumping rate (m3/s; positive = abstraction) |
| gwp_val(1:2,k,n) | - | Pumping rate time series (min, m3/s) (takes precedence over gwp_q0) |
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
  taken from the salt layer (= salt contamination of the well);
  pumping-induced seawater intrusion and upconing emerge automatically
  from the lateral flow and the salt-layer dynamics.
- Injection (negative rates) is not supported (return flow /
  irrigation to the surface is given with &list_bound_source in
  [Boundary conditions](boundary.md)).
- A well is a cell-scale sink (borehole-scale hydraulics - well
  radius, skin, partial penetration - are not represented).
- With [water quality](wq.md) enabled, the same fraction of the subsurface
  mass as of the water pumped from layer 1 is taken out of the system at the
  concentration of the well cell (with the retardation factor wq_rg only the
  mobile dissolved part 1/R, as for seepage; ledger column `out_intake_g` of
  `wq.csv`; pumping only the water would leave the mass in layer 1 and push
  Cg/Hg apparently higher; differences from earlier versions in §11 of the
  [water-quality supplement](wq_models.md)). Layer 2 (the
  weathered bedrock layer) holds no mass, so pumping from layer 2 moves
  water only.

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
  The factor reaches its minimum (impervious if fro_fmin=0) at
  FI = fro_fifull.
- Snow insulation (optional): with fro_swe0 > 0 and snow enabled
  (fn_snow in [Rainfall and meteorology](forcing.md)), both freezing
  and thawing are attenuated by exp(-swe/fro_swe0) (under snow the
  ground cools - and thaws - more slowly).

![Freezing index and reduction factor](../../figs/gwflow_frost_en.svg)

**Figure 4:** Freezing index and reduction factor, accumulated day by day with the frozen-ground equations from a daily mean air temperature synthesized for illustration (neither observed nor computed). (a) Air temperature, (b) freezing index FI and (c) reduction factor fac (output Ff0001), compared without a cap (default) and with fro_fimax = 40 (twice fro_fifull). Without a cap, the FI built up in a long winter needs many warm spring days to melt; in this example infiltration comes back about a month later. (d) Snow insulation factor $`e^{-w/w_0}`$ ($`w`$: snow water equivalent, $`w_0`$ = fro_swe0).

| Parameter | Default | Meaning |
|---|---|---|
| fro_fifull | 20 | Freezing index at which the reduction factor reaches its minimum (degC.day). The practical calibration point. The default corresponds to freezing of the top 20-30 cm |
| fro_fmin | 0 | Lower bound of the reduction factor [0,1). 0 = fully frozen ground is impervious |
| fro_tf | 0 | Freeze/thaw threshold air temperature (degC) |
| fro_ct | 1 | Thawing efficiency (multiplier on thawing degree-days). Smaller values delay the spring thaw |
| fro_swe0 | 0 | e-folding snow water equivalent of the snow insulation (m). 0 = no insulation |
| fro_fimax | 0 | Cap on the freezing index (degC.day). 0 = no cap. To keep the thaw from being unrealistically delayed after a long severe winter, about 1-2 x fro_fifull is recommended |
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
  save time).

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
| 1 | limit form | capped at a limit per unit area k_bed (independent of the head difference once the cap is reached) | throttling the water entering the ground through the whole bed of a wide channel (three cells wide or more; example [estuary_barrage](../../../examples/estuary_barrage/en/README.md)), lined channels, return of floodplain ponding to the channel, throttling the seepage of a gaining river |
| 2 | leakance form | passes through the bed and bank layer as a Darcy resistance in series (proportional to the head difference) | narrow channels (one or two cells wide), bank storage during floods, comparisons that vary the river stage or the degree of clogging |

**Choosing by the width of the channel**: the leakance form applies the resistance only to the edges at the boundary
between channel and bank. In a channel three cells wide or more, the bed resistance does not act below the inner cells
(cells not touching a bank). The limit form throttles the vertical infiltration of every channel cell by k_bed, so it
can throttle the water entering the ground through the whole bed. Its losing side, however, depends on the grid and is
asymmetric between entering and returning (see "Entering and returning on the losing side" below). Neither form has a
resistance that acts in both directions over the whole bed of a wide channel.

![The two forms of streambed exchange](../../figs/gwflow_bed_en.svg)

**Figure 5:** The two forms of streambed exchange (cross-section of a channel three cells wide; schematic). (a) Limit form: in every channel cell the vertical infiltration capacity is replaced by $`k_{bed}`$ (one way), and the discharge of the edges between channel and bank is capped at $`\lvert q \rvert \le k_{bed} L h_e`$ in both directions. (b) Leakance form with a connected river (water table within $`M = K_b/\lambda`$ of the bed): the vertical is not limited and surface water fills the column, and the bank edges carry the series resistance of the aquifer and the bank layer $`1/\lambda`$. The inner cell has no bank edge, so no bed resistance acts below it. (c) Leakance form with a disconnected river (water table deeper than $`M`$): the vertical infiltrates at $`K_b + \lambda h`$. Edges between two channel cells are not limited in any form.

**The limit form (f_gwbed = 1)** acts in two places.

- **Vertical (losing side)**: the vertical infiltration capacity of channel
  cells (gw_infil_mmh of the bucket, K_sv of Green-Ampt) is replaced by
  k_bed. This is one-way infiltration until the groundwater head reaches
  the capacity, i.e. a river perched above the aquifer. k_bed = 0 makes the
  bed impervious (concrete channel). The frozen-ground factor multiplies
  the replaced value.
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
infiltration is capped at k_bed x the plan area of the cell. It acts in series with the lateral cap through the face of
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
| Sandy loam (default) | 11 | 0.11 | 0.41 |
| Loam | 3.4 | 0.09 | 0.43 |
| Silt loam | 6.5 | 0.17 | 0.49 |
| Clay loam | 1.0 | 0.21 | 0.31 |
| Clay | 0.3 | 0.32 | 0.39 |

(sy0 corresponds to the moisture deficit at the wetting front =
effective porosity minus the initial water content, so in a moist soil
it is smaller than the table, about 0.1-0.2)

**Configuration and values by target**

| Type | Configuration | sd0 (m) | K_sv (mm/h) | K_sh (mm/h) | Layer 2 | Notes |
|---|---|---|---|---|---|---|
| Event flood in a forested catchment | Green-Ampt + lateral | 0.5-1.5 | 50-300 | 1000-10000 | - | Forest soils infiltrate strongly; runoff is mainly lateral (interflow). K_sh is 1-2 orders above the matrix because of pipe flow. Matching the speed of storm runoff can require still larger values (see below the table) |
| Forested catchment down to low flow / baseflow | The above + layer 2 | as above | as above | as above | thickness 2-10 m, sy 0.02-0.1, infiltration 0.1-1 mm/h, lateral 10-100 mm/h | Lateral flow of layer 2 defaults to 0 (capacity only). For baseflow set gw2_ksh_mmh > 0 and gw2_sat0 (or spin up) |
| Infiltration loss on farmland / grassland | Green-Ampt only | 0.5-1 | texture table | - | - | psi_f also from the texture table. Compacted fields: 1/3-1/10 |
| Urban pluvial flooding (sewers) | Conduit layer (+ Green-Ampt) | 0.5-1 | 10 on green space only (0 on pavement via fn_gw_ksv) | - | - | gwc_inlet 0.005-0.02 /m2; cnd and cap converted from pipe data in preprocessing (see "Converting pipe data to parameters" above) |
| Sewer infiltration / inflow | Conduit layer + Green-Ampt + gwc_leak_layer=1 | as above | as above | - | - | leak 1-10 mm/h (larger for aged pipes) |
| Bedrock / karst | Conduit layer + layer 2 + gwc_leak_layer=2 | 0.5-1 | 10-50 | - | thickness 10-50 m, sy 0.01-0.05 | gwc_inlet only at sinkholes; cnd is the conveyance of the fracture network |
| Snowmelt runoff over frozen ground | Green-Ampt + frost + fn_snow | 0.5-1 | 10-50 | - | - | fifull 10-40 degC.day (smaller for moist soils), fro_swe0 0.05-0.2 m |
| River-aquifer exchange (return of floodplain ponding, losing reaches, lined channels) | lateral + streambed exchange limit (+ Green-Ampt) | 1-5 | 10-50 | 360-36000 | - | k_bed: clogged sand bed 1-100 mm/h, gravel bed 100-3600 mm/h, concrete channel 0. No default (required) |
| Bank storage during floods | Green-Ampt + lateral + leakance form of the streambed exchange (f_gwbed = 2) | aquifer thickness | soil value (not used on channel cells) | 360-36000 | - | K_b: same guide as k_bed above; λ = K_b/M (M 0.1-1 m). Make the resistance length of the bank a = K_sh/λ at least four times the grid. Verification [test/gwbank](../../../test/gwbank/en/README.md) |
| Coastal aquifer saltwater wedge | Lateral + [fresh/salt two-layer](salt.md) | 5-20 | - | 3600-36000 | - | Sandy aquifer K 1e-3-1e-2 m/s, sy0 0.2-0.3 |
| Tidal response of a coastal aquifer, cutoff wall of a subsurface dam | Lateral + [fresh/salt two-layer](salt.md) (+ tide) | aquifer thickness | - | 3600-36000 | - | The tide reaches groundwater through the sea boundary of the fresh/salt two-layer model (f_salt_gw = 1). A cutoff wall: set the soil depth of the wall column to "ground - crest" (no water passes below the crest; f_salt_sill of the [fresh/salt two-layer](salt.md)). Example [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) |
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
of the example.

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

**Ledgers and log** (budget checks)

- With groundwater enabled the S column of the screen and Log.txt splits
  into **S_surf / S_grnd / S_total** (domain-mean storage depth in m;
  S_total also includes the water equivalent of snow and ice). Read the
  change of S_grnd as infiltration − seepage − evaporation from the
  subsurface − pumping − leakage to conduits.
- The conduit layer prints the total outfall discharge at the end,
  "gwflow_conduit: outfall discharge total = ... m3" (discharge to the sea
  leaves the system = S_total decreases).
- Well pumping prints per well at the end "demand ... m3, pumped ... m3
  (... %)" (requested, actually pumped, achievement).
- With evapotranspiration ([Rainfall and meteorology](forcing.md)) the column
  `ev_gw_m3` of `evap.csv` is the cumulative evaporation from the subsurface.

**Measurements** (probe and transect columns)

- The probe CSV has the subsurface storage depth `hg` (m) and the soil
  thickness `sd` (m) (always present; 0 without groundwater). Subsurface
  flow does not cross a transect.

**Restart**

- The soil-layer hg is part of the core state save. The bedrock layer,
  the conduit layer and frozen ground use the private files
  `gwflow_layer2.dat`, `gwflow_conduit.dat` and `gwflow_frost.dat`
  automatically. A model enabled at restart must also have been enabled at
  save, and disabling at restart a model that was enabled at save (its private
  file is in dir_save) also stops at initialisation so that its storage is not
  dropped silently (remove the file or use another dir_save if the drop is
  intended).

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
  boundaries, sea cells, outfalls, pumping.

## Worked examples of the format

Annotated examples of all groups:
[examples/List_samples/list_gwflow.txt](../../../examples/List_samples/en/list_gwflow.txt).
For the overall picture of runoff computations combined with rainfall,
see [the rainfall and meteorology chapter](forcing.md).

## Tests and examples

- [test/gwdefault](../../../test/gwdefault/en/README.md): equivalence of minimal and explicit-default inputs for the bucket, Green-Ampt/layer 2, frost and conduit configurations.
- [test/pump](../../../test/pump/en/README.md) and [test/frost](../../../test/frost/en/README.md): analytical checks of storage loss by well pumping and infiltration suppression by the freezing index.
- [test/gwseep](../../../test/gwseep/en/README.md): infiltration, lateral groundwater transport and exfiltration, checked together with water-quality mass balances.
- [test/gwbed](../../../test/gwbed/en/README.md): throttled gaining flow, the k_bed = 0 cut-off and the replacement of the vertical infiltration capacity by the streambed exchange limit, and the lateral series resistance and the vertical infiltration and connection of the leakance form, compared with analytical values.
- [test/gwbank](../../../test/gwbank/en/README.md): bank storage during a flood compared with the analytical solutions with no bed resistance (Cooper & Rorabaugh) and with a semipervious bank (Hall & Moench; leakance form).
- [test/gwmound](../../../test/gwmound/en/README.md): growth and decay of the groundwater mound beneath a rectangular recharge area (water infiltrated by Green-Ampt and spread by the lateral flow) compared with the solution of Hantush (1967).
- [examples/detention_infiltration](../../../examples/detention_infiltration/en/README.md): infiltration facilities of development sites given by the infiltration-capacity map (fn_gw_ksv), and how they work in ground with a deep and a shallow water table under a long storm.
- [test/gwlateral](../../../test/gwlateral/en/README.md): lateral flow compared with the linearised Boussinesq equation (spreading of a Gaussian mound at 4D), confirming that the transfer of blocked diagonal shares (the default) makes the conductance along walls equal to the interior value (without the transfer, 1 − d/2 = 0.833 times in a wall column and 1 − d = 0.667 times in a one-column strip; d = gw_diagratio = 1/3).
- [test/gvsed](../../../test/gvsed/en/README.md): in cells with a building porosity (fn_gv), infiltration, exfiltration, lateral flow and evapotranspiration (configuration gw) and the pore-water exchange of debris flow (configuration dbgw) conserve the total of surface and subsurface water.
- [test/gwtani](../../../test/gwtani/en/README.md): constant rain on a steep slope with a thin soil layer; the time of saturation is set by the vertical arrival time (vertical infiltration dominates) and the steady saturated extent by the contributing recharge and the lateral transmissivity (lateral flow dominates), compared with kinematic predictions. A restart round trip with lateral flow enabled is also checked.
- [test/lake](../../../test/lake/en/README.md): the steady seepage, lake level and groundwater head between level-held and storage lakes joined to the lateral flow by forcing the groundwater head to the lake level (`dam_gw`), compared with the Dupuit solution. In a closed system it also checks the conservation of the total water of the lakes and the ground and the common level, and a save and restart round trip.
- [examples/source_area](../../../examples/source_area/en/README.md): an example on a real headwater catchment (35 km² cut out of the 50 m grid of Chichibu) that shows the growth and shrinkage of the saturated (runoff source) area and the outlet hydrograph with Green-Ampt and lateral flow, and compares them with runs without infiltration and with vertical infiltration only. It also shows how the surface-flow roughness that represents the same runoff (the equivalent roughness) changes with the lateral conductivity and the rain intensity, and that a layer 2 with a small specific yield gives equally fast runoff.
- [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md): example settings and input generation that represent a trunk and a branch network in the same conduit layer.
- [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md): an example that combines the conduit layer (branch network, trunk, pump well), a sea outfall and Green-Ampt with the tide, a seawall and a pumping station drawing from the conduits, and compares the flooding of a coastal town when heavy rain, a storm surge and a high water table coincide.
- [examples/qanat](../../../examples/qanat/en/README.md): an example combining the conduit layer with layer 2 to represent the collection, conveyance and outlet flow of a qanat (tunnel) that collects the groundwater of a fan, and to compare how a nearby pumping well reduces and dries up the flow.
- [test/gwtide](../../../test/gwtide/en/README.md): compares the tidal response (amplitude decay and phase lag) produced by the lateral flow and the sea boundary of the fresh/salt two-layer model with the solution of Jacob and Ferris, with the solutions including the reflection at an inland end and at a cutoff wall, and with Philip's solution for the rise of the mean water table.
- [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md): an example looking at the tidal response of a coastal aquifer and the tidal method, the tidal response across the cutoff wall of a subsurface dam, and the salt water left on the inland side of the wall.

## What it cannot do, and the limits of accuracy

Details for each function are in "what it can and cannot do" of the
[conduit continuum layer](#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) and in the sections on well pumping,
frozen ground and streambed exchange. Those that concern the whole chapter are the following.

- **Only shallow groundwater is handled**: the soil layer and, if needed, the weathered bedrock layer; natural confined
  aquifers and deep groundwater are out of scope.
- **Lateral flow uses the Dupuit approximation**: the horizontal flow of the saturated zone is solved from differences of
  the total head (the Boussinesq equation), without the vertical component of the flow or horizontal flow in the
  unsaturated zone. Ponded water is added to the head of lateral flow only in saturated cells
  ([explanation](gwflow_models.md#4-lateral-flow-f_gwlateral--1) §4). The scheme is explicit, so an update interval beyond
  the stability condition stops the run at initialization.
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
  conduit continuum layer represents a pipe network as an equivalent continuum, without individual pipes or manholes and
  without control structures operated by rules.
- **Streambed exchange**: the leakance form puts the resistance only on the edges at the rim of the channel and does not
  represent exchange through the whole bed of a wide channel
  ([streambed exchange](#streambed-exchange-f_gwbed1-2-list_gwflow_bed)).
- **What has been verified**: the tests check analytic solutions (the Gaussian spreading of the linearized Boussinesq
  equation, the steady Dupuit solution, the Hantush mound, bank storage after Cooper & Rorabaugh and Hall & Moench, and
  the tidal response after Jacob and Ferris), analytic values for pumping and frozen ground, the equivalence of defaults
  and the conservation of totals. No test or example compares numerically with measured groundwater levels or discharges
  (examples/source_area does not compare with observations either).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Groundwater models](gwflow_models.md#references).
