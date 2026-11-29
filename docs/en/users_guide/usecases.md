# Use cases (lookup by phenomenon)

> English mirror of docs/users_guide/usecases.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

A lookup from "the phenomenon you want to compute" to the combination of chapters to use and the examples to start from.

- Find the phenomenon in the table of its field, and start reading from the "Chapters" and "Examples and tests" columns.
- Each phenomenon name links to a few lines of key points and caveats for that use. The detailed set-up is in each chapter,
  and the exact meaning of every parameter is in the [full parameter index](params_index.md).
- **Phenomena not yet supported (planned)** are listed at the end.

A short table of only the common combinations is in [Finding features by task](../users_guide.md#finding-features-by-task)
in Part I of the user's guide.

[Runoff and groundwater](#runoff-and-groundwater) · [Floods and inundation](#floods-and-inundation) · [Urban](#urban) ·
[Water quality](#water-quality) · [Salt water](#salt-water-fresh-and-salt-water-layers) ·
[Sediment and slopes](#sediment-and-slopes) · [Driftwood and debris](#driftwood-and-debris) ·
[Tsunamis, storm surges and waves](#tsunamis-storm-surges-and-waves) · [Landform change](#landform-change) ·
[Volcanoes](#volcanoes) · [Snow and ice](#snow-and-ice) · [Planned](#not-yet-supported-planned)

## Runoff and groundwater

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Rainfall-runoff (flood runoff analysis)](#uc-runoff) | [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | [chichibu_flood](../../../examples/chichibu_flood/en/README.md) |
| [Growth and shrinkage of runoff source areas (saturated valley floors)](#uc-source-area) | [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) + [Boundary conditions](boundary.md) | [source_area](../../../examples/source_area/en/README.md) |
| [Hillslope runoff (vertical unsaturated flow)](#uc-vz) | [Vertical unsaturated flow (VZ) runoff](vz.md) + [Rainfall and weather](forcing.md) | [source_area](../../../examples/source_area/en/README.md) |
| [Runoff of small catchments (storage function method)](#uc-sfm) | [Storage function runoff of zones](sfm.md) + [Rainfall and weather](forcing.md) | — |
| [Effect of paddy-field dams](#uc-paddy) | [Paddy-field dams](paddy.md) + [Rainfall and weather](forcing.md) (+ [Water quality](wq.md), [Sediment and landform change](geomorph.md)) | [paddy_dam](../../../examples/paddy_dam/en/README.md), [paddy_basin](../../../examples/paddy_basin/en/README.md) |
| [Baseflow and low-flow recession](#uc-baseflow) | [Groundwater](gwflow.md) + [Suspend and restart](restart.md) | — |
| [Catchment water balance and groundwater recharge](#uc-water-balance) | [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | — |
| [Subsurface drainage of farmland](#uc-tile-drain) | [Groundwater](gwflow.md) | — |
| [Well pumping and groundwater drawdown](#uc-well) | [Groundwater](gwflow.md) | [qanat](../../../examples/qanat/en/README.md) |

**Key points**

<a id="uc-runoff"></a>**Rainfall-runoff (flood runoff analysis)**
- Infiltration by Green-Ampt, lateral subsurface flow by f_gwlateral = 1.

<a id="uc-source-area"></a>**Growth and shrinkage of runoff source areas (saturated valley floors)**
- Green-Ampt and lateral flow (f_gwlateral = 1). The catchment outlet is a prescribed-level cell. Saturated areas are the
  cells whose subsurface storage Hg has reached the soil capacity sd × sy0 (written with f_out_hg = 1).
- The unsaturated zone is not solved (infiltrated water enters the saturated zone at once). The results depend strongly on
  the soil depth and the lateral hydraulic conductivity.

<a id="uc-vz"></a>**Hillslope runoff (vertical unsaturated flow)**
- The VZ model of Tani (2023). Give the zone-number raster, the soil depth, the Kosugi parameters of the shared reference
  columns and the outlets (fn_vz).
- Direct drainage without lateral delay. It cannot be combined with the groundwater model (fn_gwflow).

<a id="uc-sfm"></a>**Runoff of small catchments (storage function method)**
- A conceptual model that treats a catchment as one tank S = K·q^P. Give the zone-number raster, K (and P) for each zone
  and the outlets (fn_sfm). K, P and the lag time are calibrated against observations.
- Effective rainfall is separated by interception, and evapotranspiration is drawn from the tank by fn_evap. It cannot be
  combined with groundwater; it can be combined with VZ in separate zones.

<a id="uc-paddy"></a>**Effect of paddy-field dams**
- Choose the representation by the grid size. Representation A (20-200 m) makes the paddies in a cell a subgrid tank
  (fn_pd_frac, pd_adopt, pd_dev_type; f_pd_exchange = 1 to let inundation and drain water in as well). Representation B
  (5-10 m) resolves the plots (fn_pd_plot, fn_pd_outlet, fn_pd_class).
- Compare computations that change only the adoption rate and the devices. The outlet peak, inundation entering the
  paddies, and the fate of dissolved substances and sediment in the ponded water can also be followed.
- A does not represent the layout of plots or drains narrower than the grid, and the tank is fully mixed. B uses the same
  levee height for all plots and cannot be combined with evapotranspiration or groundwater. Levee failure and clogged
  boards are out of scope ("Limits of accuracy" in [Paddy-field dams](paddy.md)).

<a id="uc-baseflow"></a>**Baseflow and low-flow recession**
- Spin up the weathered-bedrock layer of groundwater (f_gwlayer2 = 1), then continue with a restart.
- In event computations the initial saturation gw2_sat0 is effectively the calibration knob.

<a id="uc-water-balance"></a>**Catchment water balance and groundwater recharge**
- In a long run with evapotranspiration, follow the S_surf, S_grnd and S_total columns. The S columns are the domain-mean
  storage depth (m), and their differences are the net balance.

<a id="uc-tile-drain"></a>**Subsurface drainage of farmland**
- The tile-drain preset of the conduit continuum layer (gwc_leak_layer = 1; water is exchanged with the soil layer).

<a id="uc-well"></a>**Well pumping and groundwater drawdown**
- The pumping sink f_gwpump = 1 with the well cells and rates (gwp_cell, gwp_q0, gwp_val).
- Abstraction is capped by the storage of the cell (check drying from the demand and actual abstraction summary shown at
  the end). The hydraulics of the borehole (well radius, skin) are not represented.

## Floods and inundation

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [River flood inundation (fluvial)](#uc-river-flood) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) (+ [Channels](channel.md), [Structures](structure.md)) | [chichibu_flood](../../../examples/chichibu_flood/en/README.md) |
| [Rain-on-grid inundation](#uc-rain-on-grid) | [Rainfall and weather](forcing.md) (+ [Groundwater](gwflow.md)) | — |
| [Tributary flooding by backwater at a confluence](#uc-confluence) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) (+ [Channels](channel.md), [Structures](structure.md)) | [confluence_backwater](../../../examples/confluence_backwater/en/README.md) |
| [Open levees, overflow levees, secondary levees and ring levees](#uc-levee-system) | [Channels](channel.md) | [levee_breach](../../../examples/levee_breach/en/README.md) |
| [Retention basins and detention ponds](#uc-retention) | [Geographic information](geoinfo.md) + [Channels](channel.md) + [Structures](structure.md) | — |
| [Flood control by dams, replay of past floods](#uc-dam-control) | [Structures](structure.md) | — |
| [Dam and pond break flooding](#uc-dam-break) | [Channels](channel.md) (+ [Initial conditions](initial.md)) | — |
| [Levee breach flooding](#uc-levee-breach) | [Channels](channel.md), or [Prescribed bed motion](bedmotion.md) | [levee_breach](../../../examples/levee_breach/en/README.md) |
| [Urban flooding by wave overtopping](#uc-overtopping) | [Boundary conditions](boundary.md) | — |
| [Pumped drainage of polders and lowlands](#uc-polder) | [Channels](channel.md) + [Structures](structure.md) + [Tide and sea surface](tide.md) | [test/coastal_drain](../../../test/coastal_drain/en/README.md) |
| [Compound flooding (storm surge × river flood × heavy rain)](#uc-compound) | [Tide and sea surface](tide.md) + [Boundary conditions](boundary.md) + [Rainfall and weather](forcing.md) | [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) |
| [Coastal pluvial flooding without overtopping](#uc-coastal-pluvial) | [Tide and sea surface](tide.md) + [Geographic information](geoinfo.md) + [Groundwater](gwflow.md) + [Structures](structure.md) | [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) |

**Key points**

<a id="uc-river-flood"></a>**River flood inundation (fluvial)**
- Give the terrain and the inflow time series at the upstream end (bc_qin, inflow).
- Remove depressions from real terrain in preprocessing (utils/rmdepress_river). For discharge oscillations in flat channel
  reaches, see the [chichibu tutorial](../../../tutorials/chichibu/en/README.md).

<a id="uc-rain-on-grid"></a>**Rain-on-grid inundation**
- Put fn_precip (uniform or distributed) directly on the terrain.
- The usual practice is to represent losses by infiltration (Green-Ampt in [Groundwater](gwflow.md)), not by a runoff
  coefficient.

<a id="uc-confluence"></a>**Tributary flooding by backwater at a confluence**
- Give the inflow time series of the main river and the tributary and the level at the downstream end of the main river.
  Tributary levees are terrain (resolved) or, on coarse grids, the subgrid channel fn_width with the virtual walls fn_bank.
  A gate at the confluence is a culvert with a flap gate (culv_flap), and a pumping station is a pump.
- The backwater profile agrees with the one-dimensional gradually varied flow equation. The junction loss comes out smaller
  than the one-dimensional momentum theory and depends on the grid.
- On coarse grids, the way the channel mask is made changes the confluence level and the overtopping volume a lot
  ([Channels](channel.md#making-the-channel-mask-and-width-coarse-grids)).

<a id="uc-levee-system"></a>**Open levees, overflow levees, secondary levees and ring levees**
- Virtual levee walls (fn_bank, bank0) and openings (f_bank_opening). Give the overflow width, crest height and opening
  positions from data.

<a id="uc-retention"></a>**Retention basins and detention ponds**
- The overflow levee is a levee (bank), and the inlet and outlet gates are culverts and gates.

<a id="uc-dam-control"></a>**Flood control by dams, replay of past floods**
- Choose the operation rule with f_dam_mode. 1: constant outflow (+ limit level dam_hlim); 2: constant rate and constant
  outflow up to the peak (+ dam_qon, dam_qmax, dam_hlim); 3: natural regulation. Records are replayed as time series of
  outflow (4) or of reservoir level (5).
- The reservoir is a bucket (the flow on the reservoir surface is not solved). Constant outflow after the peak, limits on
  increasing the outflow and pre-release are not represented. When replaying records, the mismatch between the inflow and the
  record shows up in the reservoir level with mode 4 and in the outflow with mode 5.

<a id="uc-dam-break"></a>**Dam and pond break flooding**
- Represent the reservoir by channel cells (rw) and the dam body by a levee (bank), and give the failure as the crest time
  series of a breach (&list_channel_breach).
- The growth of the breach is an input (widening by erosion is not predicted).

<a id="uc-levee-breach"></a>**Levee breach flooding**
- For a virtual-wall levee, the crest time series of &list_channel_breach. If the levee is in the DEM as elevation (resolved
  levee), lower the ground of the breach cells over time (make_breach.py writes the table and the windowed displacement file).
  Add building destruction (fn_bldgdebris) to wash houses away.
- The progression of the breach width and depth is an input. A resolved-levee breach is a prescribed change of shape and does
  not change the soil depth.

<a id="uc-overtopping"></a>**Urban flooding by wave overtopping**
- Put the overtopping discharge time series into the cells behind the seawall with &list_bound_source. Waves and the
  overtopping discharge themselves are not computed (external estimates).

<a id="uc-polder"></a>**Pumped drainage of polders and lowlands**
- Enclose the area with levees and pump the water out over them. Put the outlet in a channel cell; to discharge to the sea, use out-of-domain
  discharge without an outlet (structures cannot be placed in sea-mask cells).

<a id="uc-compound"></a>**Compound flooding (storm surge × river flood × heavy rain)**
- Simply enable all the features at once. The order and coupling between the processes are automatic (one time evolution).

<a id="uc-coastal-pluvial"></a>**Coastal pluvial flooding without overtopping**
- Seawalls by seawall0, storm-water trunk mains by the conduit continuum layer (sea outfalls). Put the outfall in a cell next
  to the sea (with a flap) and make it a chamber with a free surface (pump pit). The station discharges out of the domain with
  f_pump_src = 1. The groundwater level is set by the initial saturation gw_sat0.
- Backflow of sea water through the outfall, the rise of the groundwater level, and the history of station outages and
  recovery cannot be represented. For a trunk main laid as a one-cell-wide line, give the conveyance density as
  C ÷ (0.414 Δx) ([Groundwater models](gwflow_models.md) §6).

## Urban

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Urban flooding with resolved buildings](#uc-urban) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) | [toce_urban](../../../examples/toce_urban/en/README.md) |
| [Pluvial flooding with sewer drainage and surcharge](#uc-sewer) | [Groundwater](gwflow.md) | [sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) |
| [Storage of underground tanks and storm-water trunks](#uc-storage-tunnel) | [Groundwater](gwflow.md) | [sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) |
| [Storage and infiltration facilities, green infrastructure](#uc-green-infra) | [Structures](structure.md) + [Groundwater](gwflow.md) | — |
| [Sanitary risk of flood water from sewer surcharge](#uc-sewer-hygiene) | [Groundwater](gwflow.md) + [Water quality](wq.md) | — |

**Key points**

<a id="uc-urban"></a>**Urban flooding with resolved buildings**
- Put the building cells (cells whose centre is inside a building) outside the domain mask. Building walls become staircases
  of the grid. Three or more cells along each side of a building are a guide.
- The urban depths agree with hydraulic experiments to an RMSE of about 1 cm (20 % of the depth). Local depths at
  crossings and right beside buildings differ by 10-80 % (three-dimensional flow).
- On coarse grids that cannot resolve buildings, use the building porosity and size (fn_gv, fn_bb). With the default drag the
  urban depths come out 30-40 % low, so the drag coefficients need calibration.

<a id="uc-sewer"></a>**Pluvial flooding with sewer drainage and surcharge (dual drainage)**
- The conduit continuum layer f_gwconduit = 1 with capacity, conveyance and inlet density.
- It represents the areal drainage capacity and the distribution of surcharge (it does not identify which manhole surcharges).
  Networks governed by pump or CSO operation and systems governed by a single trunk main are out of scope.

<a id="uc-storage-tunnel"></a>**Storage of underground tanks and storm-water trunks**
- Give large capacity (cap) and conveyance to the row of cells concerned (a trunk main can be laid as a one-cell-wide line).
  Systems dominated by one pipe larger than the cell size are out of scope (the premise of the continuum approximation
  breaks down; "What it can and cannot do" in [Groundwater](gwflow.md)).

<a id="uc-green-infra"></a>**Storage and infiltration facilities, green infrastructure, permeable pavement**
- Storage by structures and ponds (rscap), infiltration by maps of the Green-Ampt parameters (fn_gw_ksv, fn_gw_psif). Give
  K_sv by land use, from 0 (fully paved = impermeable) to large values (infiltration facilities).
- The inner structure of facilities is not represented (infiltration capacity and storage per cell).

<a id="uc-sewer-hygiene"></a>**Sanitary risk of flood water from sewer surcharge (E. coli etc.)**
- The conduit continuum layer with water quality: wq_gwc_conc (fixed concentration of surcharge and outfall water) and
  first-order decay (T90 → wq_k20).
- The bacterial balance inside the pipes is not solved (fixed concentration on the supply side). Unit conversion,
  representative values and how to read the output are in "Sanitary risk of sewer surcharge" in the [Water quality](wq.md) chapter.

## Water quality

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Pollutant runoff, first flush](#uc-first-flush) | [Water quality](wq.md) | — |
| [Runoff of E. coli, nutrients, pesticides](#uc-decay) | [Water quality](wq.md) | — |
| [Catchment transport of heavy metals and sorbing substances](#uc-metals) | [Water quality](wq.md) + [Sediment and landform change](geomorph.md) | [catchment_metal](../../../examples/catchment_metal/en/README.md) |
| [River water quality in normal (baseflow) periods](#uc-baseflow-quality) | [Water quality](wq.md) + [Groundwater](gwflow.md) | — |
| [Loads passing through reservoirs and ponds](#uc-reservoir-quality) | [Water quality](wq.md) + [Structures](structure.md) | — |
| [Shrinking terminal lakes and rising salinity](#uc-terminal-lake) | [Water quality](wq.md) + [Rainfall and weather](forcing.md) | [terminal_lake](../../../examples/terminal_lake/en/README.md) |
| [Salinization of irrigated land and leaching](#uc-irrigation-salt) | [Water quality](wq.md) + [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | [irrigation_salt](../../../examples/irrigation_salt/en/README.md) |
| [Salt in land flooded by storm surges and tsunamis](#uc-flood-salinity) | [Water quality](wq.md) + [Tide and sea surface](tide.md) (+ [Groundwater](gwflow.md)) | — |

**Key points**

<a id="uc-first-flush"></a>**Pollutant runoff, first flush**
- Buildup-washoff and advection.

<a id="uc-decay"></a>**Runoff of E. coli, nutrients, pesticides (first-order approximation)**
- Match the decay coefficient and the settling velocity to the substance.
- Reactions are only first-order decay, settling and Kd equilibrium partitioning (ecosystems and reaction networks are out of
  scope). Concentrations are fully mixed (no vertical distribution).

<a id="uc-metals"></a>**Catchment transport of heavy metals and sorbing substances**
- wq_kd (equilibrium two-phase partitioning) with suspended sediment f_suspend and f_wq_settle = 1. Dissolved and particulate
  phases are partitioned continuously by Kd.
- Run each metal separately. Kd from the literature or from measured particulate-to-dissolved ratios.

<a id="uc-baseflow-quality"></a>**River water quality in normal (baseflow) periods**
- f_gwlateral = 1 and f_wq_infil = 1 (sorption delay by wq_rg). The mass path infiltration → groundwater flow → seepage is closed.

<a id="uc-reservoir-quality"></a>**Loads passing through reservoirs and ponds**
- Automatic when dams/lakes and ponds (rscap) are present (fully mixed, M/V). Attenuation and delay through the tank cascade.
- Settling within ponds is not implemented (released concentrations are on the safe side).

<a id="uc-terminal-lake"></a>**Shrinking terminal lakes, bays and ponds with rising salinity (Aral Sea type)**
- Give salt as a water-quality substance (initial concentration wq_c0, fn_wq_c0, inflow concentration). Mixing within the lake
  by wq_diff, precipitation by the solubility wq_csat, the slowness of redissolution by wq_kdis. Compute decades with
  [time compression](time.md#time-compression-long-term-water-and-salt-balances).
- Concentrations do not act on the flow (no density stratification, no reduced evaporation by salinity). One substance at a time
  (the order of precipitation is not represented). Wind-driven currents are replaced by the mixing coefficient. Salt dust is
  not represented.

<a id="uc-irrigation-salt"></a>**Salinization of irrigated soil, and the effect of drains and leaching**
- Give irrigation water as rain with a concentration (wq_rain_conc) and drains as prescribed-level cells. Evapotranspiration
  (evap_hglim) removes only water, and salt in the soil increases. Compute decades with time compression.
- The soil is one fully mixed layer (the gathering of salt near the surface is not represented). Reduced water uptake by
  crops is not represented. The differences from seasonal water-salt balance models (such as SaltMod) are in
  [Comparison with other models](../comparison.md).

<a id="uc-flood-salinity"></a>**Salt (concentration) in land flooded by storm surges and tsunamis, and salt entering the soil**
- Give a concentration to the water entering land from sea-mask sea (wq_sea_conc = 35000 mg/L). Infiltrated salt enters the
  subsurface mass pool, is diluted by rain and concentrated by evapotranspiration. To leave salt as precipitate where the land
  dries out, use wq_csat.
- Concentrations do not act on the flow. Sinking of sea water by density and salt-water wedges in aquifers belong to
  [Fresh and salt water layers](salt.md); the two can be combined but are not coupled. Groundwater does not exchange
  substances with sea cells.

## Salt water (fresh and salt water layers)

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Sea-water intrusion into aquifers and its retreat](#uc-intrusion) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) | — |
| [Pumping-induced intrusion, salinization of wells](#uc-upconing) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) | — |
| [Freshwater lenses (islands, barrier spits)](#uc-freshwater-lens) | [Fresh and salt water layers](salt.md) + [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | — |
| [Salt-water wedges in estuaries](#uc-salt-wedge) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) | — |
| [Estuary barrages and salinization of nearby ground](#uc-barrage) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) + [Tide and sea surface](tide.md) | [estuary_barrage](../../../examples/estuary_barrage/en/README.md) |
| [Tidal response of coastal aquifers](#uc-tidal-aquifer) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) | — |
| [Where inundating sea water goes](#uc-saltwater-fate) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) | — |
| [Draining flooded lowlands and aquifer recovery](#uc-salinity-recovery) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) + [Structures](structure.md) + [Tide and sea surface](tide.md) | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) |

**Key points**

<a id="uc-intrusion"></a>**Sea-water intrusion into aquifers and its retreat**
- fn_salt (f_salt_gw = 1) with f_gwlateral = 1 and the sea mask.
- Sharp-interface approximation: no brackish (mixed) water is formed. The equilibrium is Ghyben-Herzberg.

<a id="uc-upconing"></a>**Pumping-induced intrusion, salinization of wells**
- Add pumping f_gwpump = 1 (coastal wells) to the row above.
- Pumping takes fresh water first (shallow-screen approximation). What the fresh water cannot supply appears as salt-water
  admixture, and the drawing of the wedge and upconing are represented by lateral flow and the dynamics of the salt layer.

<a id="uc-freshwater-lens"></a>**Freshwater lenses (islands, barrier spits)**
- Recharge (rain and Green-Ampt) with the sea mask. The lens thickness is set by the ratio of recharge to K_sh (a spin-up is
  recommended).

<a id="uc-salt-wedge"></a>**Salt-water wedges in estuaries**
- f_salt_surf = 1 with river inflow (fresh water) and tide (salt water).
- The quasi-steady position and response of the wedge are the target (no inertia of internal waves). The advective share
  salt_alpha is effectively the calibration knob.

<a id="uc-barrage"></a>**Estuary barrages blocking the salt-water wedge, and salinization of nearby ground**
- f_salt_surf = 1 and f_salt_gw = 1. The barrage is a step in the terrain (crest above high tide = the normal state with the
  gates closed). The sea is computed sea with an offshore sea mask; the aquifer under the sea is all salt water by fn_salt_hgs0,
  and land aquifers are filled with fresh water by floods and rain in a preceding stage.
- Planar two-dimensional (vertical velocity profiles and mixing are not solved). Salinization just below the river bed uses
  instant replacement (the upper-bound side); f_salt_exch = 2 is the sensitivity case on the lower-bound side
  ([Fresh and salt water layers](salt.md)). Gate operation (opening during floods) is not supported.

<a id="uc-tidal-aquifer"></a>**Tidal response of coastal aquifers**
- The tide time series directly becomes the seaward boundary head of the subsurface. The sea and the subsurface are connected
  only through the fresh and salt water layers.

<a id="uc-saltwater-fate"></a>**Where sea water that floods inland goes (areal distribution of salt water)**
- Inundating sea water is tracked automatically as salt water (Hss output). With subsurface salt water (f_salt_gw = 1) also
  enabled, infiltrated sea water enters the aquifer (f_salt_exch). Follow where salt water came in and went out in the ledger
  salt.csv.
- The volume of salt water is tracked (no concentration), so concentration by evaporation and salt accumulation are not
  represented. For those use [salt in flooded land](#uc-flood-salinity) in water quality.

<a id="uc-salinity-recovery"></a>**Draining lowlands flooded by tsunamis or storm surges, and recovery of aquifers from infiltrated sea water**
- f_salt_struct = 1 so that pumping stations carry the surface salt-water layer. Chain three stages by restarts
  (f_state_restore = 2): spin-up of groundwater before the flood → flooding and drainage (real time) → the following years
  (time compression). Compare drained and infiltrated volumes and the aquifer's salt water in salt.csv.
- Without concentrations, the number of days until well water meets drinking standards is not given (compare recovery by the
  salt-water volume and the interface height). Wells take the fresh water at the top first.

## Sediment and slopes

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Rain-induced landslides → debris flows → inundation](#uc-landslide-debris) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | — |
| [Runout and deposition of debris flows (fans)](#uc-debris-fan) | [Sediment and landform change](geomorph.md) | [debris_fan](../../../examples/debris_fan/en/README.md), [debris_fan_flume](../../../examples/debris_fan_flume/en/README.md) |
| [Formation, overtopping and breach of landslide dams](#uc-landslide-dam) | [Sediment and landform change](geomorph_applications.md#7-formation-and-breach-of-natural-dams) | [debris_dam](../../../examples/debris_dam/en/README.md) |
| [Effect of sabo facilities (retarding basins, check dams)](#uc-sabo) | [Sediment and landform change](geomorph_applications.md#6-sabo-facilities-sediment-retarding-basins-check-dams) (+ [Structures](structure.md), [Channels](channel.md)) | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |
| [Reservoir sedimentation and flushing](#uc-reservoir-sediment) | [Sediment and landform change](geomorph.md) + [Structures](structure.md) | — |
| [Lahars, post-ashfall mudflows](#uc-lahar) | [Sediment and landform change](geomorph_applications.md#4-lahars-volcanic-mudflows) + [Rainfall and weather](forcing.md) | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |

**Key points**

<a id="uc-landslide-debris"></a>**Rain-induced landslides → debris flows → inundation**
- f_slide combined with infiltration (Green-Ampt) and lateral flow.
- The stability check follows the groundwater level (pore pressure). Only with infiltration enabled does it become "rain-induced".

<a id="uc-debris-fan"></a>**Runout and deposition of debris flows from slope failures down a valley (housing on a fan)**
- The failure-depth distribution fn_dbinit (water content of the mass by the initial depth in the failure area) with f_debris
  (stony type: Takahashi-Nakagawa, f_dbed = 3, f_dbres = 3) and f_dbstop = 1. Hazard from the maximum flow depth D9999 and
  maximum force F9999 (f_out_dmax, f_out_fmax).
- The position, volume and water content of the failure are given (use f_slide in the row above to predict failures). Read
  flow depths and forces on grids that resolve the valley floor with 3 or more cells. With 4 neighbours (p_diagratio = 0),
  flows cannot run down oblique valleys on coarse grids ([Eight and four neighbours](connectivity.md)).

<a id="uc-landslide-dam"></a>**Sector collapse or debris flow → river blockage (landslide dam) → overtopping → breach flood**
- f_release, f_slide with debris flow and deposition (entrainment along the path by f_dbed = 4). Erosion of the dam body by
  overtopping by Takahashi-Nakagawa (f_dbed = 3, f_dbimm = 1) and bedload f_fluvial. Because the impounded lake is included,
  the stability check uses f_slide_seep = 1.
- The deposited landform dams the flow automatically. The breach speed is sensitive to the impounded volume, the slope of the
  dam face and the sediment transport law in mild reaches.

<a id="uc-sabo"></a>**Effect of sabo facilities (sediment retarding basins, check dams)**
- Compare two cases with and without the facility. A retarding basin is an excavation of the terrain, an impermeable dam is
  non-erodible terrain (added to z with sd = 0), and a permeable dam is a dam body plus a culvert (passes only water = upper
  bound of trapping).
- Single grain size, so size-selective trapping cannot be represented (use [Driftwood](driftwood.md) for trapping of
  wood). Results are bitwise reproducible regardless of the number of ranks, so the difference between the two cases can be
  separated from numerical error as the effect of the facility.

<a id="uc-reservoir-sediment"></a>**Reservoir sedimentation and flushing**
- Suspended sediment (f_suspend) with dam operation. Flushing-gate operation is given as a time series.

<a id="uc-lahar"></a>**Lahars, post-ashfall rain-triggered mudflows, snowmelt lahars**
- A mixture of varying concentration (f_dbed = 1 or 2 with f_dbres = 4 or 1, f_dbwet = 1; f_dbwet = 2 to compute infiltration).
  Initiation by erosion of the ash layer (sd), sectional inflow with concentration, or cascading breaches. The reduced
  infiltration by ash is given directly through Green-Ampt, and meltwater as inflow.
- Dilute flows (pyroclastic surges, ash transport) and thermal interaction are out of scope.

## Driftwood and debris

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Floods and debris flows with driftwood](#uc-driftwood) | [Driftwood](driftwood.md) (+ [Sediment and landform change](geomorph.md)) | — |
| [Wood jams at bridges and dams, and bypass flooding](#uc-bridge-jam) | [Driftwood](driftwood.md) | [bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md) |
| [Clogging of slit dams and culvert inlets by wood](#uc-culvert-jam) | [Driftwood](driftwood.md) + [Structures](structure.md) | — |
| [Timber washed out of log ponds by storm surges](#uc-timberyard) | [Driftwood](driftwood.md) + [Tide and sea surface](tide.md) | [timberyard](../../../examples/timberyard/en/README.md) |
| [Destruction of houses and debris by tsunamis and storm surges](#uc-building-debris) | [Building destruction and debris](bldgdebris.md) (+ [Driftwood](driftwood.md), [Tide and sea surface](tide.md)) | [tsunami_town](../../../examples/tsunami_town/en/README.md) |

**Key points**

<a id="uc-driftwood"></a>**Floods and inundation with driftwood, mixed debris flows and driftwood**
- Standing stock (dw_stock0, fn_dwstock), recruitment (hydraulic uprooting dw_wrec, erosional entrainment dw_droot) and
  stopping (dw_wstop). Mixing with debris flows: simply enable f_debris at the same time.
- An estimate as a raster field of wood volume (Wd9999 = maximum arrival over the period is the driftwood hazard map). Tracking
  individual logs, geometric judgement of whether a log catches, and impact forces are out of scope.

<a id="uc-bridge-jam"></a>**Backwater and bypass flooding from driftwood jams at bridges and permeable dams**
- Trapping ratio fn_dwtrap (given) on the permeable cells of bridges and dams. Jam resistance f_dwjam = 1 (the coefficients
  dw_jamcd, dw_jamphi are calibration values). Compare three cases: no wood, f_dwjam = 0 and 1.
- Whether wood catches is not judged. The shape and collapse of jams and pressure flow under girders are out of scope. There
  is no comparison with measured backwater yet.

<a id="uc-culvert-jam"></a>**Reduced discharge when slit-dam openings or culvert inlets are clogged by wood**
- Represent the opening by a culvert with culv_jam = 1 (of the wood in the inlet cell, the share the culvert draws of the water
  accumulates, and a loss from its solid volume is added to the discharge law). Compare f_dwjam = 0 and 1.
- The loss is a function only of the jam's solid volume and the opening's cross-section (own formulation). Complete blockage
  does not occur. Wood is assumed to head to the inlet in the same share as the water.

<a id="uc-timberyard"></a>**Timber washed out of log ponds by storm surges (Isewan Typhoon type)**
- Log ponds and the town are ordinary cells with an initial level (sea mask only offshore). Give the timber stock to the log-pond
  cells and use hydraulic recruitment as "mooring failure by the surge" (dw_hrec above the normal depth).
- Up to the arrival and deposition map of timber (Wd9999). Impact forces of individual logs are out of scope (inputs to the
  guideline impact formula can be taken from the output).

<a id="uc-building-debris"></a>**Destruction of wooden houses by tsunamis and storm surges, and transport and deposition of debris**
- House stock fn_bdstock (including the wooden fraction) and the destructible fraction fn_bdfrac. Destruction is judged by
  inundation depth (damage functions) or by load (including wood and debris), and the feedback to porosity f_bdgv returns the
  destruction to the flow.
- Up to the destruction ratio (Bs), arrival and deposition of debris (Bd9999) and fluid force with loads (Fd9999). Individual
  houses and debris and impact forces are out of scope (impact loads in post-processing).

## Tsunamis, storm surges and waves

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Run-up of storm surges and tsunamis](#uc-surge-runup) | [Tide and sea surface](tide.md) | — |
| [Fault tsunamis and coastal uplift and subsidence](#uc-fault-tsunami) | [Prescribed bed motion](bedmotion.md) + [Boundary conditions](boundary.md) | [tsunami_fault](../../../examples/tsunami_fault/en/README.md), [tsunami_coast](../../../examples/tsunami_coast/en/README.md) |
| [River tsunamis (tsunamis running up rivers)](#uc-river-tsunami) | [Tide and sea surface](tide.md) + [Channels](channel.md) | [tsunami_meander](../../../examples/tsunami_meander/en/README.md) |
| [Dispersive tsunamis and waves (soliton fission etc.)](#uc-dispersive) | [Shallow water computation](swflow.md) | [tsunami_meander](../../../examples/tsunami_meander/en/README.md), [test/nhbore](../../../test/nhbore/en/README.md) |
| [Tsunamis from landslides and submarine slides](#uc-landslide-tsunami) | [Sediment and landform change](geomorph.md) + [Boundary conditions](boundary.md) | [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) |
| [Tsunami deposits (resuspension and deposition in the run-up zone)](#uc-tsunami-deposit) | [Sediment and landform change](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone) | — |
| [Coastal wave height and direction](#uc-waves) | [Coastal wave field](wavefield.md) | [test/wfshoal](../../../test/wfshoal/en/README.md), [test/wfshadow](../../../test/wfshadow/en/README.md) |
| [Wave setup and longshore currents](#uc-setup) | [Coastal wave field](wavefield.md#action-on-the-flow-wf_flow) + [Boundary conditions](boundary.md) | [test/wfcurrent](../../../test/wfcurrent/en/README.md) |
| [Waves on river mouths, tidal and rip currents](#uc-wave-current) | [Coastal wave field](wavefield.md#change-of-waves-by-currents-f_wf_current) | [test/wfdoppler](../../../test/wfdoppler/en/README.md) |
| [Longshore transport, beach erosion and recovery](#uc-coastal-sediment) | [Coastal wave field](wavefield.md#action-on-sediment-f_wfsed) + [Sediment and landform change](geomorph.md) | [test/wfsed](../../../test/wfsed/en/README.md), [test/wfswash](../../../test/wfswash/en/README.md) |
| [Arcuate deltas, shoreline smoothing, spits](#uc-arcuate-delta) | [Sediment and landform change](geomorph.md) | [delta](../../../examples/delta/en/README.md) |

**Key points**

<a id="uc-surge-runup"></a>**Run-up of storm surges and tsunamis**
- Sea mask with tide or water-level time series. Generation and propagation offshore are received from outside as water levels
  (to compute them from the source, see the next row).

<a id="uc-fault-tsunami"></a>**Generation, propagation and run-up of earthquake (fault) tsunamis, with coastal uplift and subsidence**
- Convert the fault parameters into a table of ground displacement with utils/fault2disp and give it to fn_bedmotion. The water
  body is "computed sea" with the initial level f_htype = 2 (no sea mask), with long-wave radiation at the edges. Geographic,
  projected and georeferenced grids all work.
- Land and sea move with the same displacement, so flooding of subsided lowlands, waves spreading from uplifted areas and their
  overlap in bays are in the same run. The long-wave approximation is enough when the source width ≫ the depth. For the near
  field of narrow displacements use the non-hydrostatic f_nh_bottom.

<a id="uc-river-tsunami"></a>**River tsunamis (tsunamis running up rivers)**
- Give the tsunami waveform to the sea cells at the river mouth.
- One water level per cell in the channel (no level differences within the cross-section). For soliton fission and undular bores
  during the run-up, see the next row.

<a id="uc-dispersive"></a>**Dispersive tsunamis and waves (soliton fission of river tsunamis, undular bores, solitary waves, near field of short sources and slides)**
- The non-hydrostatic correction f_nonhydrostatic (research option; hydrostatic by default), with the bed-slope term f_nh_slope,
  the moving-bed acceleration term f_nh_bottom and the breaking switch f_nh_breaking as needed. Grids of 1/4-1/8 of the depth
  and a Courant number ≲ 0.1 are a guide. f_nh_adaptive = 1 solves only where needed.
- The dispersion relation is that of one-layer theory (valid for kH ≲ 2). Breaking run-up comes out +8 % against the empirical
  law with the breaking switch, the eddy viscosity nh_break_visc and friction. The first wave of bores has limits
  ([tsunami_meander](../../../examples/tsunami_meander/en/README.md)). Computation takes 2-10 times the hydrostatic time.

<a id="uc-landslide-tsunami"></a>**Tsunamis from landslides and sector collapses (surges in reservoirs, landslide-dam lakes and bays), submarine-slide tsunamis**
- The moving bed layer f_bedslide. Give the slide mass (planar slip surface) with fn_bsinit; running on land and under water,
  wave generation, propagation and run-up are automatic. A water-rich debris flow runs down with fn_dbinit and is handed to the
  bed layer with bs_hplunge. The water body is computed sea with long-wave radiation at the edges.
- Without inertia (terminal velocity right after release), near-field waveforms and maximum heights are estimates (reservoirs,
  narrow bays and shallow coasts are the right places). Use the non-hydrostatic correction at scales needing dispersion (limits
  section of the example).

<a id="uc-tsunami-deposit"></a>**Resuspension of mud and sand in a bay by tsunamis and deposition in the run-up zone (tsunami deposits)**
- Suspended sediment f_suspend (bedload f_fluvial for sand as well). The bay is ordinary cells with the initial level
  f_htype = 2, not the sea mask, and the tsunami enters by long-wave radiation at the edge. The erodible layer is the soil depth sd.
- Landform change does not act on sea-mask cells, so how the water body is represented is the key. Sand needs no calibration
  with Itakura-Kishi (f_esform = 2); mud needs calibration of susp_wf, susp_esa, susp_tausc. Single grain size, so up to the
  thickness and extent of deposits (no landward fining).

<a id="uc-waves"></a>**Coastal wave height and direction (shoaling, refraction, breaking, shadows of breakwaters and islands)**
- The offshore is "computed sea" (ordinary cells with the initial level f_htype = 2). The offshore edge is incident
  (wf_bc_side = 1), the side edges crossing the coast are lateral Neumann (2). Offshore waves by wf_hm0, wf_trep, wf_dir
  (, wf_spread) or the time series wf_val.
- Phase-averaged, one representative period, directional bins (the same level as the stationary mode of XBeach and SnapWave).
  No diffraction, reflection or wind growth.

<a id="uc-setup"></a>**Wave setup, longshore currents and undertow**
- Add wf_flow = 2 to the set-up above (forcing, GLM Stokes transport, wave-current friction). The side edges are lateral Neumann
  for both waves and flow (f_bc_* = 3 for the flow). The output velocity is Lagrangian-mean (the near-bed flow is u − Wsx).
- No wave-induced horizontal mixing by default (wf_break_visc adds it). Waves with zero directional spreading give spurious
  forcing seaward of the surf zone (give directional spreading).

<a id="uc-wave-current"></a>**Waves on river mouths, tidal and rip currents (blocking, steepening, current refraction)**
- f_wf_current = 1 (with wf_flow = 2 as well for two-way coupling). The blocked wave action is "blocked" in the ledger
  wavefield.csv.
- With one representative period, blocking happens to all the energy at once, with no reflection at the blocking point. The wave
  field needs about 3.6 times the memory, and the quasi-steady iteration converges slowly near blocking (raise wf_itmax).

<a id="uc-coastal-sediment"></a>**Longshore transport, beach erosion and recovery (transport by the wave field)**
- To the wf_flow = 2 set-up add bedload, suspended sediment and f_wfsed = 1. Side edges are lateral Neumann (zero gradient for
  sediment too). The longshore transport is the cross-shore integral of Qby and Qsy (f_wf_outdiag = 1). Build-up above the
  shoreline by the swash transport f_wfswash = 1 (equilibrium slope wfswash_tanbe).
- Stirring is by orbital velocity only by default (breaking turbulence by f_wfsed_turb). The balance of erosion and recovery is
  sensitive to wfsed_facsk and wfsed_facas (calibration). Exclusive with the longshore transport of fn_wave.

<a id="uc-arcuate-delta"></a>**Arcuate and cuspate deltas, shoreline smoothing, spits (longshore transport without solving waves)**
- Give the significant height, period and direction of offshore waves (constant or time series) with fn_wave. Bedload
  f_fluvial = 1 is required. The sea is ordinary cells with an initial level.
- The CERC longshore transport of offshore waves is applied as bedload in the surf zone. No diffraction; cross-shore transport,
  setup and rip currents are out of scope. Any water deeper than the surf zone becomes a wave source, so make out-of-scope water
  sea mask or shade it by the wave direction.

## Landform change

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [River-bed change, flushing of river-mouth bars](#uc-river-bed) | [Sediment and landform change](geomorph.md) (+ [Tide and sea surface](tide.md)) | [joganji_flume](../../../examples/joganji_flume/en/README.md) |
| [Formation of river-mouth deltas](#uc-delta) | [Sediment and landform change](geomorph.md) + [Boundary conditions](boundary.md) | [delta](../../../examples/delta/en/README.md) |
| [Meander development and neck cutoffs](#uc-meander) | [Sediment and landform change](geomorph.md) | [meander](../../../examples/meander/en/README.md), [meander_cutoff](../../../examples/meander_cutoff/en/README.md) |
| [Valleys in badlands and pyroclastic cones](#uc-badland) | [Sediment and landform change](geomorph.md) | [badland](../../../examples/badland/en/README.md), [badland_round](../../../examples/badland_round/en/README.md), [badland_storm](../../../examples/badland_storm/en/README.md) |
| [Landform evolution and erosion rates (hydraulics-driven LEM)](#uc-lem) | [Sediment and landform change](geomorph.md) | [mountain_valley](../../../examples/mountain_valley/en/README.md), [bedrock_cover](../../../examples/bedrock_cover/en/README.md), [mesa](../../../examples/mesa/en/README.md) |
| [Karst (dolines, internal drainage)](#uc-karst) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | [karst](../../../examples/karst/en/README.md) |
| [Tower karst](#uc-tower-karst) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | [tower_karst](../../../examples/tower_karst/en/README.md), [stone_forest](../../../examples/stone_forest/en/README.md) |

**Key points**

<a id="uc-river-bed"></a>**River-bed change, flushing of river-mouth bars**
- Bedload (f_fluvial) and suspended sediment (f_suspend) with a flood hydrograph. Near the shoreline use ordinary cells with the
  initial level f_htype = 2, and give the bar volume by the soil depth sd
  ([sea mask and where sediment goes](geomorph.md#suspended-sediment-f_suspend)).
- The positive feedback overtopping → incision → flow concentration is automatic. With a uniform crest, give a low spot where the
  cut should start. Bank collapse by f_repose and f_berode. In rapid flushing, fluv_dzmax can limit the rate.

<a id="uc-delta"></a>**Formation of river-mouth deltas (mouth bar → bifurcation → lobe growth → channel switching)**
- The set-up and procedure are in [river-mouth deltas in the applications](geomorph_applications.md#2-river-mouth-deltas).
  The sea is ordinary cells with the initial level f_htype = 2, the far edge long-wave radiation. Sand by f_fluvial with capacity
  feed fluv_bcfeed = 1, mud by the inflow concentration of f_suspend with f_bedfines. fluv_slope = 1 and f_repose = 1 are
  required, morfac 100-200.
- Distributaries are stabilized by repeated floods and low flows with colonization f_fixation = 1. The form changes from
  realization to realization through the bifurcation instability, so discuss statistics of several realizations. Resolve
  distributaries with cells at most 1/5 of their width. Plume buoyancy and compaction are out of scope. How to add waves and tides
  and how to choose for each delta type are in the delta example.

<a id="uc-meander"></a>**Meander development (outer-bank retreat and inner bar growth, bar emergence, neck cutoffs, floodplain formation)**
- f_fluvial = 1, fluv_slope = 1, f_secflow = 1 (equilibrium secondary flow), f_repose = 1 (angle-of-repose collapse),
  f_berode = 1 (cohesive banks). Repeated floods and low flows with f_fixation = 1 let inner bars emerge, and fluv_bcfeed = 1
  removes bed lowering by the lack of supply.
- To raise bars to floodplain height, add suspended sediment f_suspend = 1 with equilibrium-concentration feed (inflow_cs_eq)
  and f_bedfines = 1.
- Banks are steps between neighbouring cells, not vector lines. The colonization time and c_τ have no standard literature values
  and must be given. In incised channels without a channel mask, the dynamic reassignment of blocked openings
  (f_opening_dynamic ≥ 2; default 3) carries the flow at the bank toe. Non-equilibrium secondary flow and channel avulsion are
  planned.

<a id="uc-badland"></a>**Valley formation in badlands and pyroclastic cones (high-permeability slopes without surface runoff)**
- f_splash (dry slope erosion) with infiltration (Green-Ampt). Choose the valley spacing with spl_lc. Add f_creep for rounded ridges.
- Valleys grow from the cliff edge even on slopes where all the rain infiltrates and no surface runoff occurs. Consolidation
  (with f_slide) decides whether valleys form. Rounded ridges appear on hills smaller than the length scale
  L = D/(P kt S^(h−1)).

<a id="uc-lem"></a>**Landform evolution and erosion rates (hydraulics-driven LEM)**
- Weathering and uplift, periodic forcing (rain) and acceleration by morfac.

<a id="uc-karst"></a>**Karst (dolines, internal drainage)**
- Dissolution f_dissol (proportional to infiltration) with the sinkhole inflow term dissol_sink and inlet density of the conduit
  continuum layer, periodic forcing and morfac. Adding lateral dissolution dissol_lat = −1 and rock fall f_rockfall makes the
  holes shallower and wider (Δx = 10 m does not reach funnel shapes).
- Cave geometry is out of scope. The upper limit of morfac is set by the positive feedback within storms (caution in the example).

<a id="uc-tower-karst"></a>**Tower karst (towers left on a plain)**
- Dissolution f_dissol (dissol_lat), rock fall f_rockfall and a map of infiltration capacity: bare-rock towers (low capacity)
  and a soil-covered plain (high). Without sinkholes the abstraction is capped by infiltration capacity, and morfac is 5e3
  (1e4 breaks the flow at the holes at the foot).
- The notch at the foot is by lateral dissolution, and wall collapse is set by the critical height rf_hc. Retreat of the walls
  takes tens of thousands of years of landform time.

## Volcanoes

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Runout of lava flows, lava fields](#uc-lava) | [Lava flows](lavaflow.md) | — |
| [Growth of shield volcanoes, lava domes](#uc-shield) | [Lava flows](lavaflow.md) | [shield_volcano](../../../examples/shield_volcano/en/README.md) |
| [Growth of stratovolcanoes](#uc-strato) | [Lava flows](lavaflow.md) + [Groundwater](gwflow.md) + [Sediment and landform change](geomorph.md) | [stratovolcano](../../../examples/stratovolcano/en/README.md) |

**Key points**

<a id="uc-lava"></a>**Runout of lava flows, formation of lava fields → rainfall-runoff on them afterwards**
- Vent cells, an eruption-rate time series, η and τ_y (solidification by lv_wsol, lv_vsol).
- Solidified lava becomes ground, and in the same run rain, floods and sediment flow over the new terrain. Isothermal (cooling
  and temperature-dependent viscosity are a future extension). Thermal interaction of lava and water is out of scope.

<a id="uc-shield"></a>**Growth of shield volcanoes, rest shapes of lava domes**
- Use the vents one at a time at staggered times (lv_cell, lv_val; up to 20 in one run, more by chaining restarts), with τ_y,
  η and solidification.
- The yield stress decides the shape; the viscosity only sets the time scale. Cooling is not computed, so to match real slopes
  calibrate τ_y as an effective value that includes stopping by cooling. Lava domes are estimates of the rest shape only.

<a id="uc-strato"></a>**Growth of stratovolcanoes (repeated lava flows, ashfall and erosion)**
- Run each stage as a separate computation and pass the ground elevation Z and soil depth Sd to the next (lava flow → ashfall →
  storm erosion). Ashfall is added to z and sd in preprocessing. Enable fn_gwflow in the lava stages too, to bury the ash under
  solidified lava (sd = 0). Erosion by infiltration and bedload accelerated with morfac.
- The concave profile comes mainly from the ash distribution. Mudflows f_debris require morfac = 1, so storms during quiet
  periods are replaced by bedload. Eruption columns, pyroclastic flows and sector collapse are out of scope.

## Snow and ice

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Snowmelt floods, snowmelt with rain](#uc-snowmelt) | [Rainfall and weather](forcing.md) | — |
| [Infiltration suppressed by frozen soil](#uc-frozen-soil) | [Groundwater](gwflow.md) + [Rainfall and weather](forcing.md) | — |
| [Glacial lake outburst floods (GLOF)](#uc-glof) | [Glaciers](glacier.md) + [Channels](channel.md) | — |
| [Glacier advance and retreat, valley erosion](#uc-glacier) | [Glaciers](glacier.md) | [glacier_valley](../../../examples/glacier_valley/en/README.md) |
| [Runout and deposition of (dense-flow) avalanches](#uc-avalanche) | [Sediment and landform change](geomorph_applications.md#5-snow-avalanches-dense-flow) | [snow_avalanche](../../../examples/snow_avalanche/en/README.md), [test/avalanche](../../../test/avalanche/en/README.md) |

**Key points**

<a id="uc-snowmelt"></a>**Snowmelt floods, snowmelt with rain**
- Snow cover and melt fn_snow with air temperature (lapse rate). Degree-day method (energy balance not implemented).

<a id="uc-frozen-soil"></a>**Infiltration suppressed by frozen soil (meltwater running over frozen ground)**
- f_gwfrost = 1 (fro_fifull defaults to 20 °C·day; fro_swe0 for insulation by snow, fro_fi0 to start frozen) with air temperature
  (and snow).
- The simplest model that lowers infiltration capacity by a degree-day freezing index (soil temperature and frost depth are not
  solved). fro_fifull is effectively the calibration knob.

<a id="uc-glof"></a>**Glacial lake outburst floods (GLOF)**
- Represent the glacial lake by impounding terrain and give the outburst as a breach time series. The trigger and growth are inputs.

<a id="uc-glacier"></a>**Glacier advance and retreat and valley erosion (early formation of cirques and troughs)**
- Lapse rate, precipitation, snow and glaciers (f_glflow, f_glslide, f_glero). Accelerate with gl_morfac so that one update is at
  most one year of landform time. Experiments longer than a thousand years with seasons chain representative-year repetition ×
  morfac × restarts.
- With the default erosion coefficient, 6000 years change the valley by tens of metres (closed hollows and hanging-valley steps
  need tens of thousands of years of erosion). U-shaped cross-sections (limit of SIA), moraines and retreat of cirque walls cannot
  be represented.

<a id="uc-avalanche"></a>**Runout and deposition of dense-flow avalanches (with entrainment of snow along the path)**
- Equivalent fluid. f_dbed = 4 (velocity-proportional entrainment), f_dbres = 4 (Voellmy), fn_dbinit (release area and fracture
  depth), sd (snow depth along the path), f_dbmom = 1 (momentum of entrained snow). To place snow widely, db_hent or f_dbed = 5
  (Hungr's law). For V-shaped gullies resolved with flows 8 or more cells wide, f_opening_dynamic = 0.
- Release is given as a scenario. Powder avalanches are out of scope. Set-up types and limits are in
  [snow avalanches (dense flow) in the applications](geomorph_applications.md#5-snow-avalanches-dense-flow).

## Not yet supported (planned)

Demand for these is recognized, and they are planned as extensions within the existing framework (order and timing undecided).

| Phenomenon | What can be done now | Plan |
|---|---|---|
| Wind-driven currents and wind setup | No wind-stress term | A wind-stress term in the momentum equation and wind input |
| Coupling the salt-water volume (fresh and salt water layers) with salt concentration (water quality) | Each separately ([where sea water goes](#uc-saltwater-fate), [salt in flooded land](#uc-flood-salinity)) | Consistency of exchange and pumping with concentrations (aquifers with brackish concentrations) |
| Powder avalanches, automatic coupling of snowpack computation to avalanches | Runout of dense flows and entrainment along the path ([avalanches](#uc-avalanche)) | Powder avalanches stay out of scope. Conversion from snowpack to entrainable layers is under study (preprocessing for now) |
