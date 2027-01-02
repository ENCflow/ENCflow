# Use cases (lookup by phenomenon)

> English mirror of docs/users_guide/usecases.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

A lookup from "the phenomenon you want to compute" to the combination of chapters to use and the examples to start from.

- Find the phenomenon in the table of its field, and start reading from the "Chapters" and "Examples and tests" columns.
- "Examples and tests" lists, one per line, every example that includes the phenomenon, including examples whose main
  subject is another phenomenon, followed by the verification cases (test/) that check it. Rows with "—" have neither yet.
- The fields are a rough guide, and the same phenomenon may appear in more than one section. Such rows link to the same
  key points.
- How far the computation of a phenomenon agrees with theory, experiments and field observations, and where it does not,
  is listed by field in [Verification and validation](../validation.md).
- Each phenomenon name links to a few lines of key points and caveats for that use. The detailed set-up is in each chapter,
  and the exact meaning of every parameter is in the [full parameter index](params_index.md).
- Sediment and landform change covers many kinds of phenomena, so there are pages that explain from the beginning how they work
  and how to choose the features ([the guide map](geomorph_guide.md) and five primers, one per family of phenomena). The "primer"
  links in the key points on sediment lead to these pages.
- Rows whose "Chapters" say "Not supported" are phenomena that ENCflow cannot compute yet (at the end of each table). Their
  key points give the closest approximation available now, and whether it is planned, not planned, or outside the policy
  (beyond the scope of the [basic policy](../policy.md)).

A short table of only the common combinations is in [Finding features by task](../users_guide.md#finding-features-by-task)
in Part I of the user's guide.

**Contents**

- [Runoff and groundwater](#runoff-and-groundwater)
- [Floods and inundation](#floods-and-inundation)
- [Urban](#urban)
- [Water quality](#water-quality)
- [Salt water (fresh and salt water layers)](#salt-water-fresh-and-salt-water-layers)
- [Sediment and slopes](#sediment-and-slopes)
- [Driftwood and debris](#driftwood-and-debris)
- [Tsunamis, storm surges and waves](#tsunamis-storm-surges-and-waves)
- [Landform change](#landform-change)
- [Volcanoes](#volcanoes)
- [Snow and ice](#snow-and-ice)

## Runoff and groundwater

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Rainfall-runoff (flood runoff analysis)](#uc-runoff) | [Rainfall-runoff](runoff.md) + [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | [chichibu_flood](../../../examples/chichibu_flood/en/README.md)<br>[benchmark](../../../examples/benchmark/en/README.md)<br>[source_area](../../../examples/source_area/en/README.md)<br>[runoff_contrast](../../../examples/runoff_contrast/en/README.md)<br>[vz_tani2023](../../../examples/vz_tani2023/en/README.md)<br>[paddy_basin](../../../examples/paddy_basin/en/README.md)<br>[catchment_metal](../../../examples/catchment_metal/en/README.md)<br>[detention_infiltration](../../../examples/detention_infiltration/en/README.md)<br>[test/vshaped](../../../test/vshaped/en/README.md)<br>[test/hillslope](../../../test/hillslope/en/README.md)<br>[test/fricstep](../../../test/fricstep/en/README.md) |
| [Growth and shrinkage of runoff source areas (saturated valley floors)](#uc-source-area) | [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) + [Boundary conditions](boundary.md) | [source_area](../../../examples/source_area/en/README.md)<br>[test/gwtani](../../../test/gwtani/en/README.md)<br>[test/gwlateral](../../../test/gwlateral/en/README.md) |
| [Hillslope runoff (vertical unsaturated flow)](#uc-vz) | [Vertical unsaturated flow (VZ) runoff](vz.md) + [Rainfall and weather](forcing.md) | [source_area](../../../examples/source_area/en/README.md)<br>[vz_tani2023](../../../examples/vz_tani2023/en/README.md)<br>[test/vzcol](../../../test/vzcol/en/README.md)<br>[test/vzzone](../../../test/vzzone/en/README.md) |
| [Runoff of small catchments (storage function method)](#uc-sfm) | [Storage function runoff of zones](sfm.md) + [Rainfall and weather](forcing.md) | [source_area](../../../examples/source_area/en/README.md)<br>[test/sfzone](../../../test/sfzone/en/README.md) |
| [Effect of paddy-field dams](#uc-paddy) | [Paddy-field storage](paddy.md) + [Rainfall and weather](forcing.md) (+ [Water quality](wq.md), [Sediment and landform change](geomorph.md)) | [paddy_dam](../../../examples/paddy_dam/en/README.md)<br>[paddy_basin](../../../examples/paddy_basin/en/README.md)<br>[test/paddy](../../../test/paddy/en/README.md) |
| [Baseflow and low-flow recession](#uc-baseflow) | [Groundwater](gwflow.md) + [Suspend and restart](restart.md) | [source_area](../../../examples/source_area/en/README.md)<br>[runoff_contrast](../../../examples/runoff_contrast/en/README.md)<br>[catchment_metal](../../../examples/catchment_metal/en/README.md) |
| [River-aquifer exchange and bank storage during floods](#uc-bank-storage) | [Groundwater](gwflow.md) + [Boundary conditions](boundary.md) (+ [Water quality](wq.md)) | [river_bank_storage](../../../examples/river_bank_storage/en/README.md)<br>[estuary_barrage](../../../examples/estuary_barrage/en/README.md)<br>[test/gwbank](../../../test/gwbank/en/README.md)<br>[test/gwbed](../../../test/gwbed/en/README.md) |
| [Lake-aquifer exchange and groundwater levels around lakes](#uc-lake-aquifer) | [Structures](structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw) + [Groundwater](gwflow.md) | [test/lake](../../../test/lake/en/README.md) |
| [Catchment water balance and groundwater recharge](#uc-water-balance) | [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | [source_area](../../../examples/source_area/en/README.md)<br>[catchment_metal](../../../examples/catchment_metal/en/README.md)<br>[qanat](../../../examples/qanat/en/README.md)<br>[test/evapdry](../../../test/evapdry/en/README.md)<br>[test/meteo](../../../test/meteo/en/README.md)<br>[test/petmelt](../../../test/petmelt/en/README.md) |
| [Subsurface drainage of farmland](#uc-tile-drain) | [Groundwater](gwflow.md) | — |
| [Well pumping and groundwater drawdown](#uc-well) | [Groundwater](gwflow.md) | [pumping_test](../../../examples/pumping_test/en/README.md)<br>[river_bank_storage](../../../examples/river_bank_storage/en/README.md)<br>[qanat](../../../examples/qanat/en/README.md)<br>[coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)<br>[test/pump](../../../test/pump/en/README.md) |
| [Collection and outflow of qanats (horizontal wells)](#uc-qanat) | [Groundwater](gwflow.md) | [qanat](../../../examples/qanat/en/README.md) |
| [Land subsidence by pumping](#uc-subsidence) | Not supported | — |

**Key points**

<a id="uc-runoff"></a>**Rainfall-runoff (flood runoff analysis)**
- Choose which of these represents the runoff in the table of the [Rainfall-runoff chapter](runoff.md#choosing-a-combination):
  the surface only, subtracting infiltration, lateral flow (f_gwlateral = 1), a weathered bedrock layer (f_gwlayer2 = 1),
  VZ (fn_vz) or the storage function method (fn_sfm). How runoff works is in the [primer](runoff_guide.md).
- A matching discharge does not settle which combination is right. When you go on to sediment or water quality, check the
  paths of the water as well ([section 7 of the primer](runoff_guide.md#physical)).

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
- Choose the representation by the grid spacing. Representation A (20-200 m) makes the paddies in a cell a subgrid tank
  (fn_pd_frac, pd_adopt, pd_dev_type; f_pd_exchange = 1 to let inundation and drain water in as well). Representation B
  (5-10 m) resolves the plots (fn_pd_plot, fn_pd_outlet, fn_pd_class).
- Compare computations that change only the adoption rate and the devices. The outlet peak, inundation entering the
  paddies, and the fate of dissolved substances and sediment in the ponded water can also be followed.
- A does not represent the layout of plots or drains narrower than the grid, and the tank is fully mixed. B uses the same
  levee height for all plots and cannot be combined with evapotranspiration or groundwater. Levee failure and clogged
  boards are out of scope ("Limits of accuracy" in [Paddy-field storage](paddy.md)).

<a id="uc-baseflow"></a>**Baseflow and low-flow recession**
- Spin up the weathered-bedrock layer of groundwater (f_gwlayer2 = 1), then continue with a restart.
- In event computations the initial saturation gw2_sat0 is effectively the calibration knob.

<a id="uc-bank-storage"></a>**River-aquifer exchange and bank storage during floods**
- Overlay the streambed exchange (leakance form f_gwbed = 2) on the channel mask, and give the river stage by a section inflow or
  prescribed-stage cells. With the limit form (1), the volume entering the banks on the losing side depends on the grid, and entering
  and returning are asymmetric ([Groundwater](gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed)).
- The river is a vertical wall penetrating the aquifer; bank slope, the unsaturated zone and partial penetration are not represented.
  Measure distances of the water table from the centre of the channel cell ([test/gwbank](../../../test/gwbank/en/README.md)). With a
  clogged bed, starting from gw_sat0 lets bank water drain until the subsurface of the channel cell has filled, so save an equilibrium
  state and use it as the initial state (f_state_restore = 2 of [Suspend and restart](restart.md)).
- Where the river water itself goes can be traced with a water-quality substance (layer 1 only). A change of the water table travels
  far, but river water enters only near the bank. How far river water reaches and the composition of the returning water depend on
  the grid ([river_bank_storage](../../../examples/river_bank_storage/en/README.md)).

<a id="uc-lake-aquifer"></a>**Lake-aquifer exchange and groundwater levels around lakes**
- Give dam_gw = 1 to a lake whose surface is painted with fn_dam_map, and join it to the lateral groundwater flow
  (f_gwlateral = 1). The groundwater head of the surface cells is set to the lake level, and the exchange appears in the Qgw
  column of the lake record. A storage lake gives and takes that water from its storage; a level-held lake only records it.
- The groundwater head is capped at the ground surface, and the pressure of the lake depth is not represented (beneath a lake
  bed below the water surface the head is the bed elevation). There is no flow within a lake, and each lake has one level. At
  the start of a run, the water that sets the head beneath a lake to the lake level moves at once
  ([test/lake](../../../test/lake/en/README.md)).

<a id="uc-water-balance"></a>**Catchment water balance and groundwater recharge**
- In a long run with evapotranspiration, follow the S_surf, S_grnd and S_total columns. The S columns are the domain-mean
  storage depth (m), and their differences are the net balance.

<a id="uc-tile-drain"></a>**Subsurface drainage of farmland**
- The tile-drain preset of the conduit continuum layer (gwc_leak_layer = 1; water is exchanged with the soil layer).

<a id="uc-well"></a>**Well pumping and groundwater drawdown**
- The pumping sink f_gwpump = 1 with the well cells and rates (gwp_cell, gwp_q0, gwp_val).
- Abstraction is capped by the storage of the cell (check drying from the demand and actual abstraction summary shown at
  the end). The hydraulics of the borehole (well radius, skin) are not represented. The water level of the well cell comes out
  higher than in the real well, so check whether the rate can be pumped with the corrected level
  ([explanation](gwflow_models.md#7-well-pumping-f_gwpump--1)).
- Give the conductivity, the specific yield and the soil depth the values of the aquifer (the defaults are meant for the soil on
  hillslopes). For the first one to several days of pumping, the drawdown comes out too small
  ([pumping_test](../../../examples/pumping_test/en/README.md)).

<a id="uc-qanat"></a>**Groundwater collection and outflow of qanats (horizontal wells), and their drying up by pumping**
- Represent the tunnel as a row of cells of the conduit continuum layer (f_gwconduit = 1; cross-section fn_gwc_cap, floor
  elevation fn_gwc_bot, conveyance fn_gwc_cnd). Exchange with the aquifer by gwc_leak_layer = 2 and the exchange-capacity map
  fn_gwc_leak (0 on the conveying reach); the exit is an open outfall fn_gwc_outfall; the aquifer is layer 2 (f_gwlayer2).
- Collection and leakage use a constant exchange capacity regardless of the head difference, so the outflow is set mainly by the
  length of the collecting reach. The steep drawdown around the tunnel, the depth of wells, and collapse or silting of the
  tunnel are not represented.

<a id="uc-subsidence"></a>**Land subsidence by groundwater pumping**
- Not planned. Consolidation of aquifers (drop of pore pressure in clay layers and settlement) is not solved.
- What can be done now: if the subsidence history is known, give it to the ground elevation by
  [prescribed bed motion](bedmotion.md) and see its effect on flooding (slow displacements are fine with the hydrostatic model).

## Floods and inundation

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [River flood inundation (fluvial)](#uc-river-flood) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) (+ [Channels](channel.md), [Structures](structure.md)) | [chichibu_flood](../../../examples/chichibu_flood/en/README.md)<br>[coarse_channel](../../../examples/coarse_channel/en/README.md)<br>[confluence_backwater](../../../examples/confluence_backwater/en/README.md)<br>[levee_breach](../../../examples/levee_breach/en/README.md)<br>[bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md)<br>[retention_basin](../../../examples/retention_basin/en/README.md)<br>[teton_dam](../../../examples/teton_dam/en/README.md)<br>[ea_2d_benchmark/test7](../../../examples/ea_2d_benchmark/test7/en/README.md)<br>[test/inflowdist](../../../test/inflowdist/en/README.md) |
| [Rain-on-grid inundation](#uc-rain-on-grid) | [Rainfall and weather](forcing.md) (+ [Groundwater](gwflow.md)) | [chichibu_flood](../../../examples/chichibu_flood/en/README.md)<br>[paddy_dam](../../../examples/paddy_dam/en/README.md)<br>[sewer_hybrid](../../../examples/sewer_hybrid/en/README.md)<br>[coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)<br>[street_washoff](../../../examples/street_washoff/en/README.md)<br>[first_flush](../../../examples/first_flush/en/README.md)<br>[ea_2d_benchmark/test8a](../../../examples/ea_2d_benchmark/test8a/en/README.md) |
| [Tributary flooding by backwater at a confluence](#uc-confluence) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) (+ [Channels](channel.md), [Structures](structure.md)) | [confluence_backwater](../../../examples/confluence_backwater/en/README.md)<br>[test/tjunction](../../../test/tjunction/en/README.md) |
| [Rivers crossing at different levels (inverted siphons, aqueducts)](#uc-river-crossing) | [Channels](channel.md) + [Structures](structure.md#rivers-crossing-at-different-levels-inverted-siphons-aqueducts) | [test/crossing](../../../test/crossing/en/README.md) |
| [Backwater of road embankments and culverts](#uc-culvert) | [Structures](structure.md#culverts-list_struct_culvert) + [Geographic information](geoinfo.md) | [culvert_flume](../../../examples/culvert_flume/en/README.md)<br>[embankment_flume](../../../examples/embankment_flume/en/README.md)<br>[ea_2d_benchmark/test7](../../../examples/ea_2d_benchmark/test7/en/README.md)<br>[test/culvert](../../../test/culvert/en/README.md) |
| [Open levees, overflow levees, secondary levees and ring levees](#uc-levee-system) | [Channels](channel.md) | [levee_breach](../../../examples/levee_breach/en/README.md)<br>[retention_basin](../../../examples/retention_basin/en/README.md)<br>[embankment_flume](../../../examples/embankment_flume/en/README.md)<br>[test/overfall](../../../test/overfall/en/README.md)<br>[test/wallflow](../../../test/wallflow/en/README.md) |
| [Resistance of flood-defence forests and riparian forests in channels](#uc-vegetation) | [Geographic information](geoinfo.md#drag-of-trees-and-forests) | [floodplain_forest](../../../examples/floodplain_forest/en/README.md)<br>[breach_forest](../../../examples/breach_forest/en/README.md)<br>[test/vegdrag](../../../test/vegdrag/en/README.md) |
| [Retention basins and detention ponds](#uc-retention) | [Geographic information](geoinfo.md) + [Channels](channel.md) + [Structures](structure.md) | [retention_basin](../../../examples/retention_basin/en/README.md)<br>[detention_infiltration](../../../examples/detention_infiltration/en/README.md) |
| [Flood control by dams, replay of past floods](#uc-dam-control) | [Structures](structure.md) | [test/damops](../../../test/damops/en/README.md) |
| [Dam and pond break flooding](#uc-dam-break) | [Channels](channel.md) (+ [Initial conditions](initial.md), [Boundary conditions](boundary.md)) | [teton_dam](../../../examples/teton_dam/en/README.md)<br>[debris_dam](../../../examples/debris_dam/en/README.md)<br>[breach_forest](../../../examples/breach_forest/en/README.md)<br>[dambreak_bend](../../../examples/dambreak_bend/en/README.md)<br>[ea_2d_benchmark/test5](../../../examples/ea_2d_benchmark/test5/en/README.md)<br>[ea_2d_benchmark/test6](../../../examples/ea_2d_benchmark/test6/en/README.md)<br>[test/dambreak](../../../test/dambreak/en/README.md)<br>[test/obliquebore](../../../test/obliquebore/en/README.md)<br>[test/dryfront](../../../test/dryfront/en/README.md) |
| [Outburst floods from landslide dams](#uc-landslide-dam) | [Sediment and landform change](geomorph_applications.md#7-formation-and-breach-of-natural-dams) | [debris_dam](../../../examples/debris_dam/en/README.md) |
| [Levee breach flooding](#uc-levee-breach) | [Channels](channel.md), or [Prescribed bed motion](bedmotion.md) | [levee_breach](../../../examples/levee_breach/en/README.md)<br>[breach_flume](../../../examples/breach_flume/en/README.md)<br>[breach_mississippi](../../../examples/breach_mississippi/en/README.md)<br>[breach_forest](../../../examples/breach_forest/en/README.md)<br>[ea_2d_benchmark/test4](../../../examples/ea_2d_benchmark/test4/en/README.md)<br>[test/breachflow](../../../test/breachflow/en/README.md)<br>[test/overfall](../../../test/overfall/en/README.md)<br>[test/wallflow](../../../test/wallflow/en/README.md)<br>[test/gateflow](../../../test/gateflow/en/README.md) |
| [Inundation reaching a town](#uc-urban) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) | [toce_urban](../../../examples/toce_urban/en/README.md)<br>[levee_breach](../../../examples/levee_breach/en/README.md)<br>[underground_mall](../../../examples/underground_mall/en/README.md)<br>[breach_forest](../../../examples/breach_forest/en/README.md)<br>[ea_2d_benchmark/test8b](../../../examples/ea_2d_benchmark/test8b/en/README.md) |
| [Houses washed away by floods and debris flows](#uc-building-debris) | [Building destruction and debris](bldgdebris.md) | [levee_breach](../../../examples/levee_breach/en/README.md)<br>[debris_dam](../../../examples/debris_dam/en/README.md)<br>[test/bldgdebris](../../../test/bldgdebris/en/README.md) |
| [Floods carrying driftwood](#uc-driftwood) | [Driftwood](driftwood.md) | [bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md)<br>[test/driftwood](../../../test/driftwood/en/README.md) |
| [Urban flooding by wave overtopping](#uc-overtopping) | [Boundary conditions](boundary.md) | — |
| [Pumped drainage of polders and lowlands](#uc-polder) | [Channels](channel.md) + [Structures](structure.md) + [Tide and sea surface](tide.md) | [paddy_dam](../../../examples/paddy_dam/en/README.md)<br>[confluence_backwater](../../../examples/confluence_backwater/en/README.md)<br>[coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)<br>[coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[test/coastal_drain](../../../test/coastal_drain/en/README.md) |
| [Compound flooding (storm surge × river flood × heavy rain)](#uc-compound) | [Tide and sea surface](tide.md) + [Boundary conditions](boundary.md) + [Rainfall and weather](forcing.md) | [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)<br>[estuary_compound](../../../examples/estuary_compound/en/README.md) |
| [River mouths where a flood, a storm surge and high waves overlap](#uc-estuary-compound) | [Boundary conditions](boundary.md) + [Coastal wave field](wavefield.md) | [estuary_compound](../../../examples/estuary_compound/en/README.md) |
| [Coastal pluvial flooding without overtopping](#uc-coastal-pluvial) | [Tide and sea surface](tide.md) + [Geographic information](geoinfo.md) + [Groundwater](gwflow.md) + [Structures](structure.md) | [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)<br>[test/coastal_drain](../../../test/coastal_drain/en/README.md) |
| [Local scour around bridge piers and structures](#uc-local-scour) | Not supported | — |
| [Levee failure by seepage (piping, sliding)](#uc-piping) | Not supported | — |
| [Backwater from river ice and ice jams](#uc-ice-jam) | Not supported | — |

**Key points**

<a id="uc-river-flood"></a>**River flood inundation (fluvial)**
- Give the terrain and the inflow time series at the upstream end (bc_qin, inflow).
- Remove depressions from real terrain in preprocessing (utils/rmdepress_river). The flat channel reaches left where
  depressions were filled delay the flood wave and put unnatural wiggles in the discharge, so condition the bed
  elevation (how, and its effect, in the
  [chichibu tutorial](../../../tutorials/chichibu/en/README.md#conditioning-the-bed-elevation)).
- A river with sloping banks represented by a few cells across has too high a stage. The settings that make this smaller are
  in [Channels](channel.md#limits-on-coarse-grids).

<a id="uc-rain-on-grid"></a>**Rain-on-grid inundation**
- Put fn_precip (uniform or distributed) directly on the terrain.
- The usual practice is to represent losses by infiltration (Green-Ampt in [Groundwater](gwflow.md)), not by a runoff
  coefficient.
- To compute the thin flow on a road surface as well (about 1 mm deep), lower the threshold depth dd to 1e-4 m. In a
  full-scale street experiment, the discharge into the gully pots agrees without fitting the roughness (the street_washoff
  example).

<a id="uc-confluence"></a>**Tributary flooding by backwater at a confluence**
- Give the inflow time series of the main river and the tributary and the level at the downstream end of the main river.
  Tributary levees are terrain (resolved) or, on coarse grids, the subgrid channel fn_width with the virtual walls fn_bank.
  A gate at the confluence is a culvert with a flap gate (culv_flap), and a pumping station is a pump.
- The backwater profile agrees with the one-dimensional gradually varied flow equation. The junction loss comes out small with
  the default and depends on the grid. If the rise of the level at a junction close to a right angle is what you want, add
  f_opening_dynamic = 4 ([Passage width](passage_width.md#corner-rule) §5.4).
- On coarse grids, the way the channel mask is made changes the confluence level and the overtopping volume a lot
  ([Channels](channel.md#making-the-channel-mask-and-width-coarse-grids)).

<a id="uc-river-crossing"></a>**Rivers crossing at different levels (inverted siphons, aqueducts)**
- Give the crossing cells to one river, and join the cells just before and just after the crossing of the other river by a
  single culvert (the water moves without passing the cells in between). Put non-channel cells between the two rivers so that
  they do not touch even diagonally, and separate them by levees or ground elevation.
- The delay and storage in the conduit and the momentum at the outlet are not represented (they do not matter for a crossing of
  a few tens of meters; long tunnels and underground rivers are out of scope). An aqueduct is approximated by the weir formula,
  without the friction in the trough.

<a id="uc-culvert"></a>**Backwater of road embankments and culverts**
- Raise the cells of the embankment in the terrain and join the cells on its two sides by a culvert. For flow over an
  embankment with a crest one cell wide, set f_overfall = 1
  ([Overflow and free overfall](overflow.md#4-how-to-use-it)). When the tailwater is high, too much water passes over it
  ([comparison with an experiment](overflow.md#54-comparison-with-an-experiment-a-road-embankment)). For wood that clogs the
  inlet, see [clogging of culvert inlets by wood](#uc-culvert-jam). Sediment does not pass through.
- The discharge is somewhat low while the inlet is not submerged and too high for a short, deeply submerged culvert (−14 to
  +20 % in flume experiments). Choose the entrance loss coefficient for the shape of the inlet
  ([explanation](hydraulics.md#2-culverts-sluices)).
- With a large time step the discharge drops without a warning. The [chapter on structures](structure.md#culverts-list_struct_culvert)
  gives a rule for the time step.

<a id="uc-levee-system"></a>**Open levees, overflow levees, secondary levees and ring levees**
- Virtual levee walls (fn_bank, bank0) and openings (f_bank_opening). Give the overflow width, crest height and opening
  positions from data. The gap of an open (kasumi) levee is a stretch with no wall (−999 in fn_bank), and an overflow
  levee is a stretch with a lower crest.
- The overflow is the Honma formula for frontal overflow; side overflow and the crest shape can only be changed
  uniformly with the coefficient bank_cw. For how the stored water works, see
  [Retention basins and detention ponds](#uc-retention).
- The virtual walls of channels can be placed only along the river, so represent secondary levees and road embankments away from the river
  with terrain cells. With a one-cell crest, set f_overfall = 1
  ([Overflow and free overfall](overflow.md#4-how-to-use-it)).

<a id="uc-vegetation"></a>**Resistance of flood-defence forests, riparian forests in channels and coastal forests (attenuation of floods and tsunamis by forests)**
- Give the tree groups as the drag density of each layer in the geographic information (fn_vegdrag1–3,
  fn_vegtop1–3), and set the roughness of those cells to the value of the forest floor (how to set the values from
  stand data is in [Choosing the drag of trees and forests](vegetation.md)). For a flood-defence forest combined
  with an open levee, give both the levee openings ([open and overflow levees](#uc-levee-system)) and the forest
  drag.
- Combine with [Tide and sea surface](tide.md) for tsunamis and storm surges. For strong flows put a run in which the drag
  stays next to one in which trees are lost ([Trees washed out and overturned](vegloss.md), fn_vegloss). Where the sand of
  the forest floor moves, give the [turbulence of the stem wakes](sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb),
  fn_vegturb, together with the drag (the drag alone protects the sand too much). The capture of driftwood by a forest is
  fn_dwtrap of [Driftwood](driftwood.md).
- The mixing in the shear layer at the forest margin is weak with the diffusion term; the tendency is to
  overestimate the velocity in the main channel and underestimate that in the forest. The sideways spreading of the
  flow caused by a forest in front of a breach does not appear either
  ([limitations](vegetation.md#11-limitations-and-accuracy)).

<a id="uc-retention"></a>**Retention basins and detention ponds**
- The overflow levee is a stretch of a levee (bank) with a lower crest, the drain gate is a culvert with a flap
  (culv_flap), and an inlet gate is the opening rule of a culvert (culv_gate_rule; a polyline of the water level at a
  reference cell). Small ponds such as detention ponds of development sites can be represented by the bucket of dams
  and lakes (mode 3 with an orifice) instead of the terrain ([storage and infiltration facilities](#uc-green-infra)).
- Resolving the storage area by the terrain includes the drawdown of the river level by the overflow and the spreading
  of water in the area, so the overflow can differ much from a simple storage calculation that uses the water level of
  a run without the basin. Which crest height works best changes with the shape of the flood (a crest that works for
  the design flood fills up before the peak of a larger one), so check with several floods
  ([retention_basin](../../../examples/retention_basin/en/README.md)).
- Gate operation based on forecasts, damage to farmland in the storage area and sediment deposition are not
  represented.

<a id="uc-dam-control"></a>**Flood control by dams, replay of past floods**
- Choose the operation rule with f_dam_mode. 1: constant outflow (+ limit level dam_hlim); 2: constant rate and constant
  outflow up to the peak (+ dam_qon, dam_qmax, dam_hlim); 3: natural regulation. Records are replayed as time series of
  outflow (4) or of reservoir level (5).
- The reservoir is a bucket (the flow on the reservoir surface is not solved). Constant outflow after the peak, limits on
  increasing the outflow and pre-release are not represented. When replaying records, the mismatch between the inflow and the
  record shows up in the reservoir level with mode 4 and in the outflow with mode 5.

<a id="uc-dam-break"></a>**Dam and pond break flooding**
- Represent the reservoir by channel cells (rw) and the dam body by a levee (bank), and give the failure as the crest time
  series of a breach (&list_channel_breach). The growth of the breach is an input as well (widening by erosion is not
  predicted). The time series of the outflow from the dam can also be given as an internal source (&list_bound_source),
  without solving the reservoir.
- When the reservoir is solved as terrain cells and the water leaves it up over a step higher than the grid spacing, use
  f_overfall = 1 of `&list_enc`. With the default the outflow is much too small (15 % of the critical flow in the flume
  example dambreak_bend, whose reservoir bed is lower than the channel bed;
  [Overflow and drops](overflow.md#53-comparison-with-an-experiment-a-step-up-from-a-reservoir-to-a-channel)).
- When a flood crosses a wide plain, the discharge downstream tends to be too large and too early, because the grid cannot
  represent the water that stays behind small dikes on farmland and the like (in the example teton_dam the peak is 2.0 times
  the record, and 1.2 times if 0.3 m of water is assumed to stay on the land). For the lag of a tip spreading over dry land
  see [levee breach flooding](#uc-levee-breach); for the depth at the front of a bore on a river,
  [river tsunamis](#uc-river-tsunami).

<a id="uc-levee-breach"></a>**Levee breach flooding**
- For a virtual-wall levee, the crest time series of &list_channel_breach. If the levee is in the DEM as elevation (resolved
  levee), lower the ground of the breach cells over time (make_breach.py writes the table and the windowed displacement file).
  Add building destruction (fn_bldgdebris) to wash houses away.
  The scour and the sand deposits around the opening are computed by adding f_fluvial and f_suspend (how it works: [primer](river_banks.md#breach)).
- The progression of the breach width and depth is an input. Scour of the breach floor affects the discharge and can double it
  where the river bed is lower than the land ([limits of breaches](channel.md#limits-of-breaches)). The overtopping
  discharge of a resolved levee nearly matches critical flow if the crest is two cells or more in the flow direction; with one
  cell, set f_overfall = 1 ([Overflow and free overfall](overflow.md#42-when-a-levee-made-of-terrain-is-overtopped)). A breach
  a few cells wide passes too much water (f_opening_dynamic = 4 reduces it; [Passage width](passage_width.md#corner-rule) §5.4).
- At laboratory scale, the tip of a flood spreading over the dry protected land comes out late and the spread narrow (in the
  flume experiment of the breach_forest example, the tip at 1.25 s is 0.7 m behind the measurement, and 0.4 m with
  f_front_velocity = 1 in &list_enc). In field-scale levee-breach flooding, the lag of the tip hardly shows in the results
  ([Front lag](front_lag.md#5-using-encflow) §5).

<a id="uc-overtopping"></a>**Urban flooding by wave overtopping**
- Put the overtopping discharge time series into the cells behind the seawall with &list_bound_source. Waves and the
  overtopping discharge themselves are not computed (external estimates).

<a id="uc-polder"></a>**Pumped drainage of polders and lowlands**
- Enclose the area with levees and pump the water out over them. Put the outlet in a channel cell; to discharge to the sea, use out-of-domain
  discharge without an outlet (structures cannot be placed in sea-mask cells).

<a id="uc-compound"></a>**Compound flooding (storm surge × river flood × heavy rain)**
- Simply enable all the features at once. The order and coupling between the processes are automatic (one time evolution).

<a id="uc-estuary-compound"></a>**River mouths where a flood, a storm surge and high waves overlap**
- Make the sea ordinary cells (a computed sea), and give the surge as prescribed-stage cells along the offshore edge, the flood
  as inflow at the upstream end, and the high waves with fn_wavefield. For two-way coupling of waves and flow, shorten dt_wave to
  about 60 s and add a small background viscosity
  ([update interval](wavefield.md#interval-at-which-the-waves-are-solved-again-and-numerical-swaying-with-wf_flow)).
- The rise of the river level is smaller than the sum of the rises due to each driver. Read it next to runs with one driver removed
  at a time ([primer](coastal_waves.md#mouth)).
- Run-up and overtopping by single waves are not produced. The combination has not been compared with field records.

<a id="uc-coastal-pluvial"></a>**Coastal pluvial flooding without overtopping**
- Seawalls by seawall0, storm-water trunk mains by the conduit continuum layer (sea outfalls). Put the outfall in a cell next
  to the sea (with a flap) and make it a chamber with a free surface (pump pit). The station discharges out of the domain with
  f_pump_src = 1. The groundwater level is set by the initial saturation gw_sat0.
- Backflow of sea water through the outfall, the rise of the groundwater level, and the history of station outages and
  recovery cannot be represented. For a trunk main laid as a one-cell-wide line, give the conveyance density as
  C ÷ (0.414 Δx) ([Groundwater models](gwflow_models.md) §6).

<a id="uc-local-scour"></a>**Local scour around bridge piers and structures**
- Outside the policy (planar 2-D): the downflow and horseshoe vortex in front of a pier are three-dimensional and cannot be
  represented by depth-averaged equations ([basic policy](../policy.md)).
- What can be done now: scour and deposition in plan by bedload and suspended sediment. Estimate the local scour depth by other
  means (empirical formulas, for example).

<a id="uc-piping"></a>**Levee failure by seepage (piping, sliding)**
- Not planned. Seepage inside the levee body (the phreatic line) and the piping or sliding it causes are not solved (groundwater
  is planar 2-D and does not represent the cross-section of a levee).
- What can be done now: give the time and shape of the breach, and the flooding after it is computed ([levee breach
  flooding](#uc-levee-breach)).

<a id="uc-ice-jam"></a>**Backwater and flooding from river ice and ice jams**
- Not planned. Freezing of rivers and backwater from accumulated ice floes are not represented.

## Urban

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Urban flooding with resolved buildings](#uc-urban) | [Geographic information](geoinfo.md) + [Boundary conditions](boundary.md) | [toce_urban](../../../examples/toce_urban/en/README.md)<br>[underground_mall](../../../examples/underground_mall/en/README.md)<br>[tsunami_mangrove](../../../examples/tsunami_mangrove/en/README.md)<br>[breach_forest](../../../examples/breach_forest/en/README.md)<br>[ea_2d_benchmark/test8b](../../../examples/ea_2d_benchmark/test8b/en/README.md)<br>[test/gateflow](../../../test/gateflow/en/README.md) |
| [Town flooding on coarse grids that do not resolve buildings](#uc-urban-porosity) | [Geographic information](geoinfo.md#drag-of-building-clusters-urban-inundation) | [levee_breach](../../../examples/levee_breach/en/README.md)<br>[paddy_dam](../../../examples/paddy_dam/en/README.md)<br>[tsunami_town](../../../examples/tsunami_town/en/README.md)<br>[timberyard](../../../examples/timberyard/en/README.md)<br>[breach_forest](../../../examples/breach_forest/en/README.md)<br>[test/bldgdrag](../../../test/bldgdrag/en/README.md) |
| [Pluvial flooding with sewer drainage and surcharge](#uc-sewer) | [Groundwater](gwflow.md) | [sewer_hybrid](../../../examples/sewer_hybrid/en/README.md)<br>[coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)<br>[ea_2d_benchmark/test8b](../../../examples/ea_2d_benchmark/test8b/en/README.md)<br>[test/conduit](../../../test/conduit/en/README.md) |
| [Pluvial flooding of a coastal town when the surge closes the outfalls](#uc-coastal-pluvial) | [Tide and sea surface](tide.md) + [Groundwater](gwflow.md) + [Structures](structure.md) | [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md)<br>[test/coastal_drain](../../../test/coastal_drain/en/README.md) |
| [Storage of underground tanks and storm-water trunks](#uc-storage-tunnel) | [Groundwater](gwflow.md) | [sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) |
| [Storage and infiltration facilities, green infrastructure](#uc-green-infra) | [Structures](structure.md) + [Groundwater](gwflow.md) | [detention_infiltration](../../../examples/detention_infiltration/en/README.md)<br>[first_flush](../../../examples/first_flush/en/README.md)<br>[test/gwmound](../../../test/gwmound/en/README.md) |
| [Sanitary risk of flood water from sewer surcharge](#uc-sewer-hygiene) | [Groundwater](gwflow.md) + [Water quality](wq.md) | [test/sewer_wq](../../../test/sewer_wq/en/README.md) |
| [Destruction of houses in a town and debris](#uc-building-debris) | [Building destruction and debris](bldgdebris.md) | [levee_breach](../../../examples/levee_breach/en/README.md)<br>[tsunami_town](../../../examples/tsunami_town/en/README.md)<br>[tsunami_debris](../../../examples/tsunami_debris/en/README.md)<br>[test/bldgdebris](../../../test/bldgdebris/en/README.md) |
| [Inundation of underground malls, subway stations and parking garages](#uc-underground) | [Structures](structure.md#joining-several-floors-underground-malls-and-parking-garages) | [underground_mall](../../../examples/underground_mall/en/README.md)<br>[test/floors](../../../test/floors/en/README.md) |
| [Hydraulics of individual pipes and manholes (1-D pipe networks)](#uc-pipe-network) | Not supported | — |

**Key points**

<a id="uc-urban"></a>**Urban flooding with resolved buildings**
- Put the building cells (cells whose centre is inside a building) outside the domain mask. Building walls become staircases of
  the grid. Three or more cells along each side of a building are a guide. Through gaps only a few cells wide, too much water
  passes (f_opening_dynamic = 4 reduces it; [Passage-width adjustment](passage_width.md#limits) §7).
- The urban depths agree with hydraulic experiments to an RMSE of about 1 cm (20 % of the depth). Local depths at crossings and
  right beside buildings differ by 10-80 % (three-dimensional flow). Where a supercritical flow strikes a row of buildings
  head-on, the jet up their fronts is not represented, and the depth and force in front of them come out too large (more than
  twice the measured depth without trees in the example tsunami_mangrove).
- On coarse grids that cannot resolve buildings, represent them by the porosity and drag of building clusters ([town flooding on
  coarse grids that do not resolve buildings](#uc-urban-porosity)).

<a id="uc-urban-porosity"></a>**Town flooding on coarse grids that do not resolve buildings (porosity and drag of building clusters)**
- Represent buildings as resistance finer than the grid by maps of the building porosity and mean size (fn_gv, fn_bb). With
  building destruction fn_bldgdebris, the destroyed part returns to the porosity (f_bdgv).
- In the hydraulic experiment (the toce_urban example), the default drag coefficients give maximum depths in the town 16 to 30 %
  too low, and four times the default drag matches about as well as resolving the buildings. The jump in front of the first
  buildings and the difference between aligned and staggered layouts are not represented.
- In the hydraulic experiment combined with forest drag (fn_vegdrag1; the 10 and 25 cm grids of the breach_forest example),
  the delay of the flood front and the reduction of the velocity downstream of the forest appear, and the default drag
  coefficients give depths downstream of the group of houses 5 to 9 mm (about 20 % of the depth) too low. Twice the drag
  roughly halves this.

<a id="uc-sewer"></a>**Pluvial flooding with sewer drainage and surcharge (dual drainage)**
- The conduit continuum layer f_gwconduit = 1 with capacity, conveyance and inlet density.
- It represents the areal drainage capacity and the distribution of surcharge (it does not identify which manhole surcharges).
  Networks governed by pump or CSO operation and systems governed by a single trunk main are out of scope.

<a id="uc-storage-tunnel"></a>**Storage of underground tanks and storm-water trunks**
- Give large capacity (cap) and conveyance to the row of cells concerned (a trunk main can be laid as a one-cell-wide line).
  Systems dominated by one pipe larger than the grid spacing are out of scope (the premise of the continuum approximation
  breaks down; "What it can and cannot do" in [Groundwater](gwflow.md)).

<a id="uc-green-infra"></a>**Storage and infiltration facilities, green infrastructure, permeable pavement**
- Storage by structures (detention ponds as dams and lakes in mode 3 with an orifice) and ponds (rscap), infiltration by
  maps of the Green-Ampt parameters (fn_gw_ksv, fn_gw_psif). Give K_sv by land use, from 0 (fully paved = impermeable)
  to large values (infiltration facilities). The release cells and capture rows of detention ponds cannot be cells with
  a channel width.
- The inner structure of facilities is not represented (infiltration capacity and storage per cell). Ponds (rscap) do
  not infiltrate, so the storage in the voids of facilities that store water and let it infiltrate is not represented.
- Detention ponds do not reduce the runoff volume but prolong the release, so the releases can overlap at the
  catchment outlet even when each site meets its criterion. Ponds sized with one storm do not throttle a small storm
  and fill up in a large one, so check them with several storms. Infiltration reduces the volume, but with a shallow
  water table the soil layer fills up, and a later burst is not reduced (lateral flow f_gwlateral; the groundwater
  mound is verified by
  [test/gwmound](../../../test/gwmound/en/README.md)).

<a id="uc-sewer-hygiene"></a>**Sanitary risk of flood water from sewer surcharge (E. coli etc.)**
- The conduit continuum layer with water quality: wq_gwc_conc (fixed concentration of surcharge and outfall water) and
  first-order decay (T90 → wq_k20).
- The bacterial balance inside the pipes is not solved (fixed concentration on the supply side). Unit conversion,
  representative values and how to read the output are in "Sanitary risk of sewer surcharge" in the [Water quality](wq.md) chapter.

<a id="uc-underground"></a>**Inundation of underground malls, subway stations and parking garages**
- Place the ground level and each underground floor at separate places on one grid (with cells outside the region mask
  between them), and join the stairs and entrances by culverts (crest of the entrance = ground + step or flood barrier,
  downstream side = floor of the lower floor). Ramps of parking garages are solved by cells and joined only at the hump of
  the entrance. Read the inflow at each entrance from the flow ledger of the structures.
- Ceilings are represented by a gate rule that closes a stair or ramp culvert at the ceiling of the floor below (it only stops
  the inflow into a full floor; the pressurized flow inside a full floor is not represented). The flow on
  and below the stairs (momentum), doors, shutters, air and the evacuation of people are not represented. The stair inflow formulas of the literature scatter
  by −27 to +18 % (check with the weir coefficient culv_cw).

<a id="uc-pipe-network"></a>**Hydraulics of individual pipes and manholes (1-D pipe networks)**
- Outside the policy (raster): the sewer is an areal continuum layer and individual pipes are not followed. Online coupling with
  external pipe-network models was also dropped from the plans.
- What can be done now: the areal drainage capacity and the distribution of surcharge ([pluvial flooding with sewer drainage and
  surcharge](#uc-sewer)).
- The overflow from one manhole of a single trunk pipe can be estimated: the manhole becomes a pit of one cell, and the discharge
  into the pipe downstream is taken out by a rating curve (example
  [ea_2d_benchmark/test8b](../../../examples/ea_2d_benchmark/test8b/en/README.md); the storage and the waves in the pipe are missing).

## Water quality

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Pollutant runoff, first flush](#uc-first-flush) | [Water quality](wq.md) | [street_washoff](../../../examples/street_washoff/en/README.md)<br>[first_flush](../../../examples/first_flush/en/README.md)<br>[paddy_dam](../../../examples/paddy_dam/en/README.md)<br>[test/wqwash](../../../test/wqwash/en/README.md) |
| [Arrival time and concentration of a substance spilled into a river](#uc-spill) | [Water quality](wq.md) + [Boundary conditions](boundary.md) | [canal_tracer](../../../examples/canal_tracer/en/README.md)<br>[missouri_dye](../../../examples/missouri_dye/en/README.md)<br>[spill_intake](../../../examples/spill_intake/en/README.md)<br>[test/wqdisp](../../../test/wqdisp/en/README.md)<br>[test/tracer](../../../test/tracer/en/README.md) |
| [Substances running off paddy fields](#uc-paddy) | [Paddy-field storage](paddy.md) + [Water quality](wq.md) | [paddy_dam](../../../examples/paddy_dam/en/README.md) |
| [Runoff of E. coli, nutrients, pesticides](#uc-decay) | [Water quality](wq.md) | [test/sewer_wq](../../../test/sewer_wq/en/README.md) |
| [Catchment transport of heavy metals and sorbing substances](#uc-metals) | [Water quality](wq.md) + [Sediment and landform change](geomorph.md) | [catchment_metal](../../../examples/catchment_metal/en/README.md)<br>[test/kdpart](../../../test/kdpart/en/README.md) |
| [River water quality in normal (baseflow) periods](#uc-baseflow-quality) | [Water quality](wq.md) + [Groundwater](gwflow.md) | [catchment_metal](../../../examples/catchment_metal/en/README.md)<br>[test/gwseep](../../../test/gwseep/en/README.md) |
| [Loads passing through reservoirs and ponds](#uc-reservoir-quality) | [Water quality](wq.md) + [Structures](structure.md) | [catchment_metal](../../../examples/catchment_metal/en/README.md)<br>[test/damwq](../../../test/damwq/en/README.md) |
| [Shrinking terminal lakes and rising salinity](#uc-terminal-lake) | [Water quality](wq.md) + [Rainfall and weather](forcing.md) | [terminal_lake](../../../examples/terminal_lake/en/README.md)<br>[test/wqsalt](../../../test/wqsalt/en/README.md) |
| [Salinization of irrigated land and leaching](#uc-irrigation-salt) | [Water quality](wq.md) + [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | [irrigation_salt](../../../examples/irrigation_salt/en/README.md)<br>[test/wqsalt](../../../test/wqsalt/en/README.md) |
| [Salt in land flooded by storm surges and tsunamis](#uc-flood-salinity) | [Water quality](wq.md) + [Tide and sea surface](tide.md) (+ [Groundwater](gwflow.md)) | [test/wqsalt](../../../test/wqsalt/en/README.md) |
| [Water temperature and heat transport](#uc-water-temp) | Not supported | — |
| [Eutrophication and algal growth (ecosystems)](#uc-eutrophication) | Not supported | — |
| [Density currents and stratification by turbidity and temperature](#uc-density-current) | Not supported | — |

**Key points**

<a id="uc-first-flush"></a>**Pollutant runoff, first flush**
- Buildup-washoff and advection. The washoff coefficient changes by more than 3 times with the grain size of the road
  sediment. To reproduce the high concentration at the start as well, split the load with `wq_pool_frac` into a component
  washed off quickly and one washed off slowly (the street_washoff example).
- Represent a storage tank for the first flush by a pond (fn_rscap) in a channel cell. For the same volume, the share of the
  load caught changes by a factor of two with the place of the dirty blocks and the place of the tank (the first_flush
  example).
- The washoff formulas cannot represent that fine sand hardly moves in weak rain, nor the sudden drop of the turbidity after
  the rain stops. The conduit layer does not carry matter, so open channels take the place of the sewers.

<a id="uc-spill"></a>**Arrival time and concentration of a substance spilled into a river (effect on an intake)**
- Give the amount and the duration with the point-source time series wq_pt_series and read the probe at the intake. The
  arrival time is the volume of water divided by the discharge, so first fit the roughness n to the discharge and the depth.
  The substance stays on the side where it entered. Give the mixing across the river with wq_disp_t and keep the cells within
  100 n times the depth (the spill_intake example). Straightening a gently curving river saves cells (the missouri_dye
  example).
- The concentration is proportional to the amount released. While the amount is unknown, compute 1 kg and multiply later
  (except in runs with the solubility wq_csat). As long as the flow does not change, the results of a release of 1 hour,
  shifted by 1 hour each and added up, give the concentration of a long one.
- For the peak and the passage time of a substance that entered in a short time, turn on the
  [river dispersion](wq.md#river-dispersion-wq_disp_l-wq_disp_t) (wq_disp_l, wq_disp_t). Without it, the peak is too high
  and the passage too short (the canal_tracer example). In catchment runs that represent the river with one cell across,
  give the values of natural rivers (40–800). The arrival time, the mixing distance and the fall of the peak can also be
  estimated by hand ([primer on advection and dispersion](advection_dispersion.md#peak), section 7).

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

<a id="uc-water-temp"></a>**Water temperature and heat transport**
- Not planned. The heat budget of water (solar radiation, exchange with the air) and transport of water temperature are not
  solved.
- What can be done now: give decay rates that depend on water temperature as constant coefficients (the decay coefficient in
  [Water quality](wq.md)).

<a id="uc-eutrophication"></a>**Eutrophication and algal growth (ecosystems)**
- Not planned. Water-quality reactions are first-order decay, settling and Kd equilibrium partitioning only; reaction networks
  of nutrients and algae (ecosystems) are out of scope.
- What can be done now: runoff and transport of nutrient loads (first-order approximation;
  [runoff of E. coli, nutrients, pesticides](#uc-decay)).

<a id="uc-density-current"></a>**Density currents and stratification by turbidity and water temperature (such as plunging turbid water in reservoirs)**
- Not planned. Concentrations do not act on the flow (one depth-averaged layer), so density currents and stratification by
  turbidity or water temperature are not represented.
- What can be done now: two layers of salt and fresh water are represented by [Fresh and salt water layers](salt.md)
  (sharp-interface approximation). Turbid-water concentrations are carried depth-averaged (suspended sediment, water quality).

## Salt water (fresh and salt water layers)

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Sea-water intrusion into aquifers and its retreat](#uc-intrusion) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) | [estuary_barrage](../../../examples/estuary_barrage/en/README.md)<br>[coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[freshlens_island](../../../examples/freshlens_island/en/README.md)<br>[tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)<br>[test/freshlens](../../../test/freshlens/en/README.md) |
| [Pumping-induced intrusion, salinization of wells](#uc-upconing) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[test/saltledger](../../../test/saltledger/en/README.md) |
| [Freshwater lenses (islands, barrier spits)](#uc-freshwater-lens) | [Fresh and salt water layers](salt.md) + [Rainfall and weather](forcing.md) + [Groundwater](gwflow.md) | [freshlens_island](../../../examples/freshlens_island/en/README.md)<br>[freshlens_lab](../../../examples/freshlens_lab/en/README.md)<br>[test/freshlens](../../../test/freshlens/en/README.md) |
| [Changes of freshwater lenses and coastal aquifers with sea-level rise](#uc-sea-level-rise) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) + [Groundwater](gwflow.md) + [Suspend and restart](restart.md) | [freshlens_island](../../../examples/freshlens_island/en/README.md) |
| [Salt-water wedges in estuaries](#uc-salt-wedge) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) | [estuary_barrage](../../../examples/estuary_barrage/en/README.md)<br>[test/saltwedge](../../../test/saltwedge/en/README.md)<br>[test/salt](../../../test/salt/en/README.md) |
| [Estuary barrages and salinization of nearby ground](#uc-barrage) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) + [Tide and sea surface](tide.md) | [estuary_barrage](../../../examples/estuary_barrage/en/README.md) |
| [Blocking sea-water intrusion and storing groundwater with a subsurface dam (cutoff wall)](#uc-subsurface-dam) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) + [Geographic information](geoinfo.md) | [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)<br>[subsurface_dam](../../../examples/subsurface_dam/en/README.md)<br>[test/gwsill](../../../test/gwsill/en/README.md)<br>[test/gwtide](../../../test/gwtide/en/README.md)<br>[test/gwwall](../../../test/gwwall/en/README.md) |
| [Tidal response of coastal aquifers](#uc-tidal-aquifer) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) + [Groundwater](gwflow.md) | [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)<br>[subsurface_dam](../../../examples/subsurface_dam/en/README.md)<br>[test/gwtide](../../../test/gwtide/en/README.md)<br>[test/gwwall](../../../test/gwwall/en/README.md) |
| [Where inundating sea water goes](#uc-saltwater-fate) | [Fresh and salt water layers](salt.md) + [Tide and sea surface](tide.md) | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[test/saltledger](../../../test/saltledger/en/README.md) |
| [Draining flooded lowlands and aquifer recovery](#uc-salinity-recovery) | [Fresh and salt water layers](salt.md) + [Groundwater](gwflow.md) + [Structures](structure.md) + [Tide and sea surface](tide.md) | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[test/saltledger](../../../test/saltledger/en/README.md) |
| [Salinity distribution in brackish waters](#uc-brackish) | Not supported | — |

**Key points**

<a id="uc-intrusion"></a>**Sea-water intrusion into aquifers and its retreat**
- fn_salt (f_salt_gw = 1) with f_gwlateral = 1 and the sea mask.
- Sharp-interface approximation: no brackish (mixed) water is formed. The equilibrium is Ghyben-Herzberg.

<a id="uc-upconing"></a>**Pumping-induced intrusion, salinization of wells**
- Add pumping f_gwpump = 1 (coastal wells) to the set-up of [sea-water intrusion](#uc-intrusion).
- Pumping takes fresh water first (shallow-screen approximation). What the fresh water cannot supply appears as salt-water
  admixture. Lateral flow and the dynamics of the salt layer represent the drawing of the wedge and the rise of the interface
  around the well, but not the shape of the salt cone that rises beneath the well (upconing) or the time at which salt water
  starts to enter the well ([notes on the fresh/salt layers](salt.md#biases-in-the-results-and-calibration)).

<a id="uc-freshwater-lens"></a>**Freshwater lenses (islands, barrier spits)**
- Give the recharge as rain (into the ground through Green-Ampt with a large infiltration capacity), with f_salt_gw = 1,
  f_gwlateral = 1, the sea mask and the tide. Start from salt water throughout up to sea level (fn_salt_hgs0) and run to the
  steady state (about 10 times effective porosity × lens thickness / recharge).
- With island width / Δx of about 20 the lens thickness has an error of a few percent (first-order accuracy;
  [test/freshlens](../../../test/freshlens/en/README.md)). The interface is sharp (it corresponds to an isochlor of about 50 %
  seawater) and the mixed transition zone is not represented. The vertical flow in a tank whose width and depth are of similar
  size cannot be represented ([freshlens_lab](../../../examples/freshlens_lab/en/README.md)).

<a id="uc-sea-level-rise"></a>**Changes of freshwater lenses and coastal aquifers with sea-level rise**
- Restart from the saved state of a steady lens with a higher tide level (f_state_restore = 2). When the coastline moves,
  build the sea mask for each sea level and run from salt water throughout (if the sea mask is changed when restarting from a
  saved state, the cells that newly become sea do not get the water column of the sea; handoff 00au).
- The lifting of the lens (its volume hardly changes if the coastline does not move), a slight increase over a shallow base and
  its shrinking by the retreat of the coastline can be represented. The spreading of the transition zone, wave overwash and
  changes of evapotranspiration are not handled.
- Seepage where the water table reaches the ground at the coast flows to the sea as shallow-water flow (choose the time step by
  the shallow-water Courant number). On an island with a low coast the water table is capped by the topography, and the lens
  shrinks more than the retreat of the coastline alone would make it ([freshlens_island](../../../examples/freshlens_island/en/README.md)).

<a id="uc-salt-wedge"></a>**Salt-water wedges in estuaries**
- f_salt_surf = 1 with river inflow (fresh water) and tide (salt water).
- The thickness of the fresh water left at the mouth follows from the river discharge. The length of the wedge changes with
  the roughness of the interface, salt_ni, so calibrate it on the observed position of the tip.
- Not applicable to estuaries where a strong tide mixes the layers (partially or well mixed).

<a id="uc-barrage"></a>**Estuary barrages blocking the salt-water wedge, and salinization of nearby ground**
- f_salt_surf = 1 and f_salt_gw = 1. The barrage is a step in the terrain (crest above high tide = the normal state with the
  gates closed). The sea is computed sea with an offshore sea mask; the aquifer under the sea is all salt water by fn_salt_hgs0,
  and land aquifers are filled with fresh water by floods and rain in a preceding stage.
- Planar two-dimensional (vertical velocity profiles and mixing are not solved). Salinization just below the river bed uses
  instant replacement (the upper-bound side); f_salt_exch = 2 is the sensitivity case on the lower-bound side
  ([Fresh and salt water layers](salt.md)). Gate operation (opening during floods) is not supported.

<a id="uc-tidal-aquifer"></a>**Tidal response of coastal aquifers**
- The tide time series directly becomes the seaward boundary head of the subsurface. The sea and the subsurface are connected
  only through the fresh and salt water layers (f_salt_gw = 1 and f_gwlateral = 1). The amplitude decay and phase lag
  agree with the solution of Jacob and Ferris, and the effective coast lies at the centre of the sea cell.
- Groundwater is a single unconfined layer, so the far-reaching response through the elastic storage of confined aquifers
  and the rise of the mean water table due to a sloping beach are not represented.
- If salt water is not separated, the sea level, or the groundwater level observed in a well, can be given to stage cells instead
  (the fresh and salt water layers are not needed; example subsurface_dam). In a thick aquifer the lag can come out too long.

<a id="uc-subsurface-dam"></a>**Blocking sea-water intrusion and storing groundwater with a subsurface dam (cutoff wall)**
- A wall that lets no water through can be represented by setting the soil depth fn_sd of the wall column to "ground − crest".
  With f_salt_sill = 1, salt water below the crest does not pass the wall. The wall is as thick as a cell, and it cannot be
  built in the middle of a run.
- A wall that leaks, or that is much thinner than a cell, is placed on the faces between cells with the thin cutoff wall
  (f_gwwall = 1). A run can be restarted with the wall from the saved state of a run without it. The tidal response across the
  wall is looked at with the setup of [Tidal response of coastal aquifers](#uc-tidal-aquifer).
- With both, the remaining salt water is not diluted by mixing, and the resistance of the flow over the crest depends on the
  grid spacing.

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

<a id="uc-brackish"></a>**Salinity distribution in brackish waters (coupling the salt-water volume with concentration)**
- Planned: consistency of the exchange and pumping of the fresh and salt water layers with water-quality concentrations
  (aquifers with brackish concentrations). The fresh and salt water layers are a sharp-interface approximation and form no
  brackish (mixed) water.
- What can be done now: each separately: the salt-water volume in [where inundating sea water goes](#uc-saltwater-fate), the
  concentration in [salt in flooded land](#uc-flood-salinity).

## Sediment and slopes

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Rain-induced landslides → debris flows → inundation](#uc-landslide-debris) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | [debris_dam](../../../examples/debris_dam/en/README.md)<br>[test/slide](../../../test/slide/en/README.md)<br>[test/debris](../../../test/debris/en/README.md) |
| [Runout and deposition of debris flows (fans)](#uc-debris-fan) | [Sediment and landform change](geomorph.md) | [debris_fan](../../../examples/debris_fan/en/README.md)<br>[debris_fan_flume](../../../examples/debris_fan_flume/en/README.md)<br>[ashfall_lahar](../../../examples/ashfall_lahar/en/README.md)<br>[debris_dam](../../../examples/debris_dam/en/README.md)<br>[test/debris](../../../test/debris/en/README.md) |
| [Formation, overtopping and breach of landslide dams](#uc-landslide-dam) | [Sediment and landform change](geomorph_applications.md#7-formation-and-breach-of-natural-dams) | [debris_dam](../../../examples/debris_dam/en/README.md) |
| [Effect of sabo facilities (retarding basins, check dams)](#uc-sabo) | [Sediment and landform change](geomorph_applications.md#6-sabo-facilities-sediment-retarding-basins-check-dams) (+ [Structures](structure.md), [Channels](channel.md)) | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |
| [Reservoir sedimentation and flushing](#uc-reservoir-sediment) | [Sediment and landform change](geomorph.md) + [Prescribed bed motion](bedmotion.md) | [reservoir_sediment](../../../examples/reservoir_sediment/en/README.md)<br>[test/suspend](../../../test/suspend/en/README.md)<br>[test/fluvroute](../../../test/fluvroute/en/README.md) |
| [Reducing sedimentation with a sediment bypass tunnel](#uc-sediment-bypass) | [Sediment and landform change](geomorph.md) | [sediment_bypass](../../../examples/sediment_bypass/en/README.md) |
| [Lahars, post-ashfall mudflows](#uc-lahar) | [Sediment and landform change](geomorph_applications.md#4-lahars-volcanic-mudflows) + [Rainfall and weather](forcing.md) | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |
| [Bedrock erosion by debris flows](#uc-bedrock) | [Sediment and landform change](geomorph.md) | [debris_bedrock](../../../examples/debris_bedrock/en/README.md)<br>[test/dbrock](../../../test/dbrock/en/README.md) |
| [Plunging and lingering turbid water in reservoirs](#uc-density-current) | Not supported | — |
| [Rockfall trajectories and reach (individual stones)](#uc-rockfall-trajectory) | Not supported | — |

**Key points**

<a id="uc-landslide-debris"></a>**Rain-induced landslides → debris flows → inundation**
- f_slide combined with infiltration (Green-Ampt) and lateral flow. How it works: [primer](debris_flow.md).
- The stability check follows the groundwater level (pore pressure). Only with infiltration enabled does it become "rain-induced".

<a id="uc-debris-fan"></a>**Runout and deposition of debris flows from slope failures down a valley (housing on a fan)**
- The failure-depth distribution fn_dbinit (water content of the mass by the initial depth in the failure area) with f_debris
  (stony type: Takahashi-Nakagawa, f_dbed = 3, f_dbres = 3) and f_dbstop = 1. Hazard from the maximum flow depth D9999 and
  maximum force F9999 (f_out_dmax, f_out_fmax). How it works: [primer](debris_flow.md).
- The position, volume and water content of the failure are given (to predict failures, use f_slide of
  [rain-induced landslides](#uc-landslide-debris)). Read flow depths and forces on grids that resolve the valley floor with 3 or
  more cells. With 4 neighbours (p_diagratio = 0), flows cannot run down oblique valleys on coarse grids ([Eight and four
  neighbours](connectivity.md)).

<a id="uc-landslide-dam"></a>**Sector collapse or debris flow → river blockage (landslide dam) → overtopping → breach flood**
- f_release, f_slide with debris flow and deposition (entrainment along the path by f_dbed = 4). Erosion of the dam body by
  overtopping by Takahashi-Nakagawa (f_dbed = 3, f_dbimm = 1) and bedload f_fluvial. Because the impounded lake is included,
  the stability check uses f_slide_seep = 1. How it works: [primer](debris_flow.md#kin).
- The deposited landform dams the flow automatically. The breach speed is sensitive to the impounded volume, the slope of the
  dam face and the sediment transport law in mild reaches.

<a id="uc-sabo"></a>**Effect of sabo facilities (sediment retarding basins, check dams)**
- Compare two cases with and without the facility. A retarding basin is an excavation of the terrain, an impermeable dam is
  non-erodible terrain (added to z with sd = 0), and a permeable dam is a dam body plus a culvert (passes only water = upper
  bound of trapping). How it works: [primer](debris_flow.md#stop).
- Single grain size, so size-selective trapping cannot be represented (use [Driftwood](driftwood.md) for trapping of
  wood). Results are bitwise reproducible regardless of the number of ranks, so the difference between the two cases can be
  separated from numerical error as the effect of the facility.

<a id="uc-reservoir-sediment"></a>**Reservoir sedimentation and flushing**
- Represent the dam and the flushing gate by the terrain (structures do not carry sediment). Open the gate by lowering
  the ground of its cells with prescribed bed motion (fn_bedmotion), continuing from the saved sedimentation state with
  f_state_restore = 2. Make the spillway crest two cells or more (with one cell the overflow is too large; if two cells are
  not possible, f_overfall = 1; [Overflow and free overfall](overflow.md#41-choosing-how-to-represent-a-levee-or-weir)). How it works: [primer](river_sediment.md).
- Gravel as bed load f_fluvial (fluv_slope = 1, fluv_stepcap = 1), silt as suspended load f_suspend with f_bedfines,
  decades with morfac.
- The delta front is set by the angle of repose and is steeper than observed. Plunging turbid water (density currents)
  and stratification are not represented ([plunging turbid water in reservoirs](#uc-density-current)). Sorting by grain
  size needs mixed sizes f_bedmix.

<a id="uc-sediment-bypass"></a>**Reducing reservoir sedimentation with a sediment bypass tunnel**
- Represent the diversion weir and the dam by the terrain and the tunnel by a one-cell-wide trench cut outside the valley
  (floor with soil depth 0), so that water and sediment flow by the same equations. Culverts carry only water. Sediment
  gathers in the one-cell-wide intake, so check that the fluv_dzmax cap does not fill the intake.
- Without a roof, flow filling the tunnel (pressurized flow), wall friction and abrasion of the tunnel floor are not
  represented. The effect changes greatly with the distribution of flood sizes, so compare including floods beyond the
  tunnel capacity. For how the deposits themselves build up, see [reservoir sedimentation and flushing](#uc-reservoir-sediment).

<a id="uc-lahar"></a>**Lahars, post-ashfall rain-triggered mudflows, snowmelt lahars**
- A mixture of varying concentration (f_dbed = 1 or 2 with f_dbres = 4 or 1, f_dbwet = 1; f_dbwet = 2 to compute infiltration).
  Initiation by erosion of the ash layer (sd), sectional inflow with concentration, or cascading breaches. The reduced
  infiltration by ash is given directly through Green-Ampt, and meltwater as inflow. How it works: [primer](debris_flow.md#kin).
- Dilute flows (pyroclastic surges, ash transport) and thermal interaction are out of scope.

<a id="uc-rockfall-trajectory"></a>**Rockfall trajectories and reach (individual stones)**
- Outside the policy (raster): the motion of individual stones (bouncing, rolling) is not followed.
- What can be done now: collapse and talus (f_rockfall) move the collapsed volume to the foot of the cliff ([cliff
  retreat](#uc-mesa)).

## Driftwood and debris

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Floods and debris flows with driftwood](#uc-driftwood) | [Driftwood](driftwood.md) (+ [Sediment and landform change](geomorph.md)) | [bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md)<br>[timberyard](../../../examples/timberyard/en/README.md)<br>[tsunami_town](../../../examples/tsunami_town/en/README.md)<br>[test/driftwood](../../../test/driftwood/en/README.md) |
| [Wood jams at bridges and dams, and bypass flooding](#uc-bridge-jam) | [Driftwood](driftwood.md) | [bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md)<br>[woodjam_flume](../../../examples/woodjam_flume/en/README.md) |
| [Clogging of slit dams and culvert inlets by wood](#uc-culvert-jam) | [Driftwood](driftwood.md) + [Structures](structure.md) | [test/driftwood](../../../test/driftwood/en/README.md) |
| [Trees of coastal and riparian forests washed away](#uc-tree-loss) | [Trees washed out and overturned](vegloss.md) + [Sediment and landform change](geomorph.md) (+ [Driftwood](driftwood.md)) | [tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md)<br>[test/vegloss](../../../test/vegloss/en/README.md) |
| [Timber washed out of log ponds by storm surges](#uc-timberyard) | [Driftwood](driftwood.md) + [Tide and sea surface](tide.md) | [timberyard](../../../examples/timberyard/en/README.md) |
| [Destruction of houses and debris by tsunamis, storm surges and floods](#uc-building-debris) | [Building destruction and debris](bldgdebris.md) (+ [Driftwood](driftwood.md), [Tide and sea surface](tide.md)) | [tsunami_town](../../../examples/tsunami_town/en/README.md)<br>[tsunami_debris](../../../examples/tsunami_debris/en/README.md)<br>[drifting_ships](../../../examples/drifting_ships/en/README.md)<br>[levee_breach](../../../examples/levee_breach/en/README.md)<br>[debris_dam](../../../examples/debris_dam/en/README.md)<br>[test/bldgdebris](../../../test/bldgdebris/en/README.md) |
| [Where ships, cars and containers go, as probabilities (tsunamis, storm surges, floods)](#uc-drift-map) | [Where drifting objects go](drifters.md) (+ [Tide and sea surface](tide.md)) | [drifting_ships](../../../examples/drifting_ships/en/README.md)<br>[test/drifters](../../../test/drifters/en/README.md) |
| [Drift of boxes, containers etc. (one by one)](#uc-drifting-boxes) | [Interoperability (BMI)](../../../bmi/README.en.md#sample-for-drifting-bodies) | [tsunami_debris](../../../examples/tsunami_debris/en/README.md)<br>[test/bmi_drift](../../../test/bmi_drift/en/README.md) |
| [Drifting and moored ships (one by one)](#uc-ships) | [Interoperability (BMI)](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships) | [moored_ship](../../../examples/moored_ship/en/README.md)<br>[drifting_ships](../../../examples/drifting_ships/en/README.md)<br>[test/bmi_drift](../../../test/bmi_drift/en/README.md) |
| [Drift of vehicles (one by one), and impact forces of drifting objects](#uc-floating-objects) | Not supported | — |

**Key points**

<a id="uc-driftwood"></a>**Floods and inundation with driftwood, mixed debris flows and driftwood**
- Standing stock (dw_stock0, fn_dwstock), recruitment (hydraulic uprooting dw_wrec, erosional entrainment dw_droot) and
  stopping (dw_wstop). Mixing with debris flows: simply enable f_debris at the same time. The transport of wood generated by
  a debris flow is not verified (in configuration 1 of test/driftwood the flow is shallower than the draft, and the wood stops
  nearby).
- An estimate as a raster field of wood volume (Wd9999 = maximum arrival over the period is the driftwood hazard map). Tracking
  individual logs, geometric judgement of whether a log catches, and impact forces are out of scope.

<a id="uc-bridge-jam"></a>**Backwater and bypass flooding from driftwood jams at bridges and permeable dams**
- Trapping ratio fn_dwtrap (given) on the permeable cells of bridges and dams. Jam resistance f_dwjam = 1. Compare three
  cases: no wood, f_dwjam = 0 and 1.
- The coefficients of the resistance, dw_jamcd and dw_jamphi, are calibration values. The defaults fit flume experiments with
  jams formed by wood arriving together with branches and leaves. For the largest case, a jam packed as a box without gaps, use
  larger values ([choosing the coefficients](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap)).
- Whether wood catches is not judged. The shape and collapse of jams and pressure flow under girders are out of scope. The
  backwater at bridges has not been compared with measurements.

<a id="uc-culvert-jam"></a>**Reduced discharge when slit-dam openings or culvert inlets are clogged by wood**
- Represent the opening by a culvert with culv_jam = 1 (of the wood in the inlet cell, the share the culvert draws of the water
  accumulates, and a loss from its solid volume is added to the discharge law). Compare f_dwjam = 0 and 1.
- The loss is a function only of the jam's solid volume and the opening's cross-section (own formulation). Complete blockage
  does not occur. Wood is assumed to head to the inlet in the same share as the water.

<a id="uc-tree-loss"></a>**Trees of coastal and riparian forests washed away (scour of the forest floor and overturning)**
- Combine the drag of the trees fn_vegdrag1 with their root strength and depth fn_vegloss, the stem-wake turbulence fn_vegturb and
  a computation of the sand. The floor is scoured, the roots lose support, the flow overturns the trees, and the flow gathers
  where the drag is gone. With a standing stock fn_dwstock, the lost trees become driftwood.
- The step between a forest that stays and one that is lost completely is sharp, so read a range over the height and duration of
  the wave, the root strength, and whether the floor can be eroded. Where trees stay cannot be predicted
  ([tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md)).
- Differences between single trees, the impact of debris or of the wave front, and buoyancy are not included
  ([limits](vegloss.md#what-it-cannot-do-and-the-limits-of-accuracy)).

<a id="uc-timberyard"></a>**Timber washed out of log ponds by storm surges (Isewan Typhoon type)**
- Log ponds and the town are ordinary cells with an initial level (sea mask only offshore). Give the timber stock to the log-pond
  cells and use hydraulic recruitment as "mooring failure by the surge" (dw_hrec above the normal depth).
- Up to the arrival and deposition map of timber (Wd9999). Impact forces of individual logs are out of scope (inputs to the
  guideline impact formula can be taken from the output).

<a id="uc-building-debris"></a>**Destruction of wooden houses by tsunamis, storm surges and floods, and transport and deposition of debris**
- House stock fn_bdstock (including the wooden fraction) and the destructible fraction fn_bdfrac. Destruction is judged by
  inundation depth (damage functions) or by load (including wood and debris), and the feedback to porosity f_bdgv returns the
  destruction to the flow.
- Up to the destruction ratio (Bs), arrival and deposition of debris (Bd9999) and fluid force with loads (Fd9999). Individual
  houses and debris and impact forces are out of scope (impact loads in post-processing).
- Debris moves at the speed of the water, so during the run-up its arrival time is an early estimate and its reach a far estimate
  (example tsunami_debris; for how much real debris lags, see
  [the debris models explained](bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water) §6).

<a id="uc-drift-map"></a>**Where ships, cars and containers go, as probabilities (tsunamis, storm surges, floods)**
- Even for one ship or one car, the destination comes out as a probability map. A circle for the starting place and the draft are enough to
  begin, and the probability of reaching a quay, a bridge or an evacuation road is given too. Little evidence supports the spreading
  coefficient, so run three values side by side and look at the range ([choosing the settings](drifters.md#choosing-the-settings)).
- What changes with the source of the wave, the tide or whether buildings stand is not in a single map. Compute the flows separately and
  set the maps side by side. Where the computed flow is wrong, a place that many ships reach can show 0
  ([example](../../../examples/drifting_ships/en/README.md)).
- For cars this is a rough estimate, with the depth at which the car starts to float given as the draft. Sinking as the cabin fills with
  water is not included. If the heading, mooring lines or contact matter, follow the ships one by one
  ([drifting and moored ships](#uc-ships)).

<a id="uc-drifting-boxes"></a>**Drift of boxes, containers and similar objects (one by one)**
- ENCflow itself does not follow individual objects (raster policy). A Python sample, `drift_bodies.py`, moves rectangular bodies
  one by one and is coupled with the flow through BMI. The bodies, and the walls and buildings that stop them, are given in CSV files.
- It solves drag, added mass, bed friction and the contact between bodies. The force by which the bodies push back on the flow is added
  with `--reaction` (it matters for the sideways spreading). Impact forces are not output. The default coefficients are literature values
  for tsunami debris.
- Compared with a wave-basin experiment of boxes, the motion towards the shore agrees; the return with the backwash and the width of the
  sideways spreading do not ([example](../../../examples/tsunami_debris/en/README.md#moving-the-boxes-one-by-one-bmi)).

<a id="uc-ships"></a>**Drifting and moored ships (one by one)**
- `drift_ships.py`, which extends the sample for boxes to ships, is coupled with the flow through BMI. It solves the drag and added mass,
  which depend on the heading and the depth, the tension and parting of mooring lines, the force of the wind, and grounding. Capsizing
  and flooding, and the reaction of fenders are not included. If a map of the destination is all you need, the
  [probability maps](#uc-drift-map), which need no Python, are enough.
- Compute a moored ship without `--reaction` (with it, part of the force is counted twice). The tensions of the lines are not a
  conservative estimate (0.5 to 0.9 times the measured ones in a model test;
  [example](../../../examples/moored_ship/en/README.md#why-the-tensions-are-too-small)).
- The destination of a drifting ship changes with small differences in its initial position and heading. Compute many trials with
  different starting points and coefficients (`--trials`; for guide values see
  [where drifting objects go](drift_prediction.md#6-how-to-use-it)), and map the shares in which a ship passes or runs aground (`--map`).
  On a coarse grid, the eddies and the flow along the shore come out too weak, and ships go astray (water levels do not reveal this).
  Confirm that halving the grid does not change where they go
  ([example](../../../examples/drifting_ships/en/README.md#why-too-few-ships-go-out-to-sea-in-case-1)).

<a id="uc-floating-objects"></a>**Drift of vehicles (one by one), and impact forces of drifting objects**
- Planned (through BMI): for vehicles, the onset of floating and the buoyancy until the water enters the cabin have to be added to the
  sample for rectangular bodies ([boxes and containers](#uc-drifting-boxes)).
- What can be done now: probability maps of where cars go ([where ships, cars and containers go](#uc-drift-map)), and arrival and
  deposition maps and fluid forces of driftwood and debris ([floods and debris flows with driftwood](#uc-driftwood),
  [destruction of houses and debris](#uc-building-debris)). Impact forces in post-processing.

## Tsunamis, storm surges and waves

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Run-up of storm surges and tsunamis](#uc-surge-runup) | [Tide and sea surface](tide.md) | [estuary_compound](../../../examples/estuary_compound/en/README.md)<br>[tsunami_town](../../../examples/tsunami_town/en/README.md)<br>[monai_valley](../../../examples/monai_valley/en/README.md)<br>[okushiri_tsunami](../../../examples/okushiri_tsunami/en/README.md)<br>[tsunami_mangrove](../../../examples/tsunami_mangrove/en/README.md)<br>[tsunami_debris](../../../examples/tsunami_debris/en/README.md)<br>[tsunami_dune](../../../examples/tsunami_dune/en/README.md)<br>[tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)<br>[tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md)<br>[timberyard](../../../examples/timberyard/en/README.md)<br>[coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md)<br>[test/tide](../../../test/tide/en/README.md) |
| [Destruction of houses and debris by tsunamis](#uc-building-debris) | [Building destruction and debris](bldgdebris.md) + [Tide and sea surface](tide.md) | [tsunami_town](../../../examples/tsunami_town/en/README.md)<br>[tsunami_debris](../../../examples/tsunami_debris/en/README.md)<br>[drifting_ships](../../../examples/drifting_ships/en/README.md) |
| [Where ships, cars and containers carried by a tsunami go, as probabilities](#uc-drift-map) | [Where drifting objects go](drifters.md) + [Tide and sea surface](tide.md) | [drifting_ships](../../../examples/drifting_ships/en/README.md)<br>[test/drifters](../../../test/drifters/en/README.md) |
| [Boxes and containers carried by a tsunami (one by one)](#uc-drifting-boxes) | [Interoperability (BMI)](../../../bmi/README.en.md#sample-for-drifting-bodies) | [tsunami_debris](../../../examples/tsunami_debris/en/README.md)<br>[test/bmi_drift](../../../test/bmi_drift/en/README.md) |
| [Ships moved by a tsunami and the tension of their mooring lines (one by one)](#uc-ships) | [Interoperability (BMI)](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships) | [moored_ship](../../../examples/moored_ship/en/README.md)<br>[drifting_ships](../../../examples/drifting_ships/en/README.md)<br>[test/bmi_drift](../../../test/bmi_drift/en/README.md) |
| [Attenuation of tsunamis by coastal forests](#uc-vegetation) | [Geographic information](geoinfo.md#drag-of-trees-and-forests) + [Tide and sea surface](tide.md) | [tsunami_mangrove](../../../examples/tsunami_mangrove/en/README.md)<br>[tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)<br>[tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md)<br>[test/vegdrag](../../../test/vegdrag/en/README.md) |
| [Coastal-forest trees washed away by tsunamis](#uc-tree-loss) | [Trees washed out and overturned](vegloss.md) + [Sediment and landform change](geomorph.md) + [Boundary conditions](boundary.md) | [tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md) |
| [Timber washed out of log ponds by storm surges](#uc-timberyard) | [Driftwood](driftwood.md) + [Tide and sea surface](tide.md) | [timberyard](../../../examples/timberyard/en/README.md) |
| [Coastal flooding when storm surge and heavy rain coincide](#uc-compound) | [Tide and sea surface](tide.md) + [Boundary conditions](boundary.md) + [Rainfall and weather](forcing.md) | [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) |
| [River mouths where a flood, a storm surge and high waves overlap](#uc-estuary-compound) | [Boundary conditions](boundary.md) + [Coastal wave field](wavefield.md) | [estuary_compound](../../../examples/estuary_compound/en/README.md) |
| [Draining lowlands flooded by tsunamis or surges, and the salt water left](#uc-salinity-recovery) | [Fresh and salt water layers](salt.md) + [Structures](structure.md) + [Tide and sea surface](tide.md) | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) |
| [Fault tsunamis and coastal uplift and subsidence](#uc-fault-tsunami) | [Prescribed bed motion](bedmotion.md) + [Boundary conditions](boundary.md) | [tsunami_fault](../../../examples/tsunami_fault/en/README.md)<br>[tsunami_coast](../../../examples/tsunami_coast/en/README.md)<br>[okushiri_tsunami](../../../examples/okushiri_tsunami/en/README.md)<br>[test/nhbottom](../../../test/nhbottom/en/README.md) |
| [River tsunamis (tsunamis running up rivers)](#uc-river-tsunami) | [Tide and sea surface](tide.md) + [Channels](channel.md) | [tsunami_meander](../../../examples/tsunami_meander/en/README.md)<br>[estuary_compound](../../../examples/estuary_compound/en/README.md)<br>[test/borefront](../../../test/borefront/en/README.md) |
| [Tides travelling up a river (amplification, lag, shorter-period parts)](#uc-tidal-river) | [Tide and sea surface](tide.md) + [Boundary conditions](boundary.md) | [delaware_tide](../../../examples/delaware_tide/en/README.md) |
| [Dispersive tsunamis and waves (soliton fission etc.)](#uc-dispersive) | [Shallow water computation](swflow.md) | [tsunami_meander](../../../examples/tsunami_meander/en/README.md)<br>[monai_valley](../../../examples/monai_valley/en/README.md)<br>[landslide_tsunami](../../../examples/landslide_tsunami/en/README.md)<br>[tsunami_fault](../../../examples/tsunami_fault/en/README.md)<br>[test/nhbore](../../../test/nhbore/en/README.md)<br>[test/nhsolitary](../../../test/nhsolitary/en/README.md)<br>[test/nhshelf](../../../test/nhshelf/en/README.md)<br>[test/nhbreak](../../../test/nhbreak/en/README.md) |
| [Tsunamis from landslides and submarine slides](#uc-landslide-tsunami) | [Sediment and landform change](geomorph.md) + [Boundary conditions](boundary.md) | [landslide_tsunami](../../../examples/landslide_tsunami/en/README.md)<br>[test/bedslide](../../../test/bedslide/en/README.md) |
| [Tsunami deposits (resuspension and deposition in the run-up zone)](#uc-tsunami-deposit) | [Sediment and landform change](geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone) (+ [Water quality](wq.md)) | [tsunami_dune](../../../examples/tsunami_dune/en/README.md)<br>[tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)<br>[tsunami_harbor](../../../examples/tsunami_harbor/en/README.md)<br>[test/suspbeta](../../../test/suspbeta/en/README.md) |
| [Coastal wave height and direction](#uc-waves) | [Coastal wave field](wavefield.md) | [test/wfshoal](../../../test/wfshoal/en/README.md)<br>[test/wfshadow](../../../test/wfshadow/en/README.md)<br>[test/wfreflect](../../../test/wfreflect/en/README.md)<br>[rip_current](../../../examples/rip_current/en/README.md)<br>[rip_current_lab](../../../examples/rip_current_lab/en/README.md)<br>[longshore_lab](../../../examples/longshore_lab/en/README.md)<br>[estuary_compound](../../../examples/estuary_compound/en/README.md) |
| [Wave setup and longshore currents](#uc-setup) | [Coastal wave field](wavefield.md#action-on-the-flow-wf_flow) + [Boundary conditions](boundary.md) | [test/wfcurrent](../../../test/wfcurrent/en/README.md)<br>[test/periodic](../../../test/periodic/en/README.md)<br>[rip_current](../../../examples/rip_current/en/README.md)<br>[rip_current_lab](../../../examples/rip_current_lab/en/README.md)<br>[longshore_lab](../../../examples/longshore_lab/en/README.md)<br>[estuary_compound](../../../examples/estuary_compound/en/README.md) |
| [Waves on river mouths, tidal and rip currents](#uc-wave-current) | [Coastal wave field](wavefield.md#change-of-waves-by-currents-f_wf_current) | [test/wfdoppler](../../../test/wfdoppler/en/README.md)<br>[estuary_compound](../../../examples/estuary_compound/en/README.md)<br>[rip_current](../../../examples/rip_current/en/README.md)<br>[rip_current_lab](../../../examples/rip_current_lab/en/README.md) |
| [Rip currents (channels in a bar, wavy shorelines)](#uc-rip) | [Coastal wave field](wavefield.md#action-on-the-flow-wf_flow) + [Diffusion term](diffusion.md) | [rip_current](../../../examples/rip_current/en/README.md)<br>[rip_current_lab](../../../examples/rip_current_lab/en/README.md) |
| [Longshore transport, beach erosion and recovery](#uc-coastal-sediment) | [Coastal wave field](wavefield.md#action-on-sediment-f_wfsed) + [Sediment and landform change](geomorph.md) | [delta](../../../examples/delta/en/README.md)<br>[test/wfsed](../../../test/wfsed/en/README.md)<br>[test/wfswash](../../../test/wfswash/en/README.md) |
| [Arcuate deltas, shoreline smoothing, spits](#uc-arcuate-delta) | [Sediment and landform change](geomorph.md) | [delta](../../../examples/delta/en/README.md)<br>[test/wave_shore](../../../test/wave_shore/en/README.md) |
| [Generation of storm surges by typhoons (pressure drop and wind)](#uc-typhoon-surge) | Not supported | — |
| [Wind-driven currents and wind setup](#uc-wind-setup) | Not supported | — |
| [Computing wave overtopping (wave run-up on structures)](#uc-overtopping-calc) | Not supported | — |
| [Diffraction and reflection of waves in harbours](#uc-diffraction) | Not supported | — |
| [Growth of waves by wind (wind waves)](#uc-wind-waves) | Not supported | — |

**Key points**

<a id="uc-surge-runup"></a>**Run-up of storm surges and tsunamis**
- Sea mask with tide or water-level time series. Generation and propagation offshore are received from outside as water levels
  (to compute them from the source, see [fault tsunamis](#uc-fault-tsunami)).
- The run-up at the end of a narrow valley comes out too low where the valley is only one or two cells wide. Refine the area
  around the valley with [nesting](nest.md) and check the dependence on the grid
  ([monai_valley](../../../examples/monai_valley/en/README.md)).

<a id="uc-fault-tsunami"></a>**Generation, propagation and run-up of earthquake (fault) tsunamis, with coastal uplift and subsidence**
- Convert the fault parameters into a table of ground displacement with utils/fault2disp and give it to fn_bedmotion. The water
  body is "computed sea" with the initial level f_htype = 2 (no sea mask), with long-wave radiation at the edges. Geographic,
  projected and georeferenced grids all work.
- Land and sea move with the same displacement, so flooding of subsided lowlands, waves spreading from uplifted areas and their
  overlap in bays are in the same run. The long-wave approximation is enough when the source width ≫ the depth. For the near
  field of narrow displacements use the non-hydrostatic f_nh_bottom.
- When the duration of the ground motion does not matter, start from the terrain after the displacement and an initial level
  of the same shape as the displacement (f_htype = 3). Even when the average run-up over an island agrees with the
  measurements, some coasts are off by 10 to 20 % ([okushiri_tsunami](../../../examples/okushiri_tsunami/en/README.md)).

<a id="uc-river-tsunami"></a>**River tsunamis (tsunamis running up rivers)**
- Give the tsunami waveform to the sea cells at the river mouth.
  The front of a tsunami running up a river turns into a bore, and with the defaults a numerical spike of about 40 % of the jump
  stands in its first one to three cells. When the maximum depth or level or the arrival is read, use f_bore_visc = 1 of
  `&list_enc` ([ENC grid](encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) §6.5).
- The deeper the river (flood, high tide), the less a tsunami weakens and the farther it runs up. Compare runs with different river
  discharges and sea levels ([estuary_compound](../../../examples/estuary_compound/en/README.md)).
- One water level per cell in the channel (no level differences within the cross-section). For soliton fission and undular bores
  during the run-up, see [dispersive tsunamis and waves](#uc-dispersive).

<a id="uc-tidal-river"></a>**Tides travelling up a river (amplification, lag, shorter-period parts)**
- Give the tide of a station to the sea cells at the downstream end (make_init.py of the example adds up the tidal
  constituents). Feed the river flow in as internal sources, and include the flats and marshes up to the head of tide
  (check the low land behind dikes on maps of the wetlands and levees, and leave it out).
- In a river with sloping banks the default settings add extra resistance, and the tide comes out too small upstream.
  `f_hcap_upwind = 3` with `f_dry_head_cap = 5` reduces it.
- The parts with periods of 6 and 4 hours that grow in shallow water depend strongly on the area of the marshes and flats
  and on the roughness. The 4-hour part tends to come out too large (probably because of the depth-averaged
  friction). The Earth's rotation, wind, air pressure and the weight of salt water are not included.

<a id="uc-dispersive"></a>**Dispersive tsunamis and waves (soliton fission of river tsunamis, undular bores, solitary waves, near field of short sources and slides)**
- The non-hydrostatic correction f_nonhydrostatic (research option; hydrostatic by default), with the bed-slope term f_nh_slope,
  the moving-bed acceleration term f_nh_bottom, the advective terms of the vertical acceleration f_nh_advection and the
  breaking switch f_nh_breaking as needed. Grids of 1/4-1/8 of the depth
  and a Courant number ≲ 0.1 are a guide. f_nh_adaptive = 1 solves only where needed.
- The dispersion relation is that of one-layer theory (valid for kH ≲ 2). Breaking run-up comes out +8 % against the empirical
  law with the breaking switch, the eddy viscosity nh_break_visc and friction. The first wave of bores has limits
  ([tsunami_meander](../../../examples/tsunami_meander/en/README.md)). Computation takes 1.1 to 2.5 times the hydrostatic time.
- For the edge depth, use the two-sided mean f_hcap_upwind = 0 for waves without breaking or bores (the default 1 and 2 trim
  narrow waves by numerical diffusion, and the leading wave of soliton fission does not grow;
  [test/nhshelf](../../../test/nhshelf/en/README.md)), and 2 with breaking or bores.

<a id="uc-landslide-tsunami"></a>**Tsunamis from landslides and sector collapses (surges in reservoirs, landslide-dam lakes and bays), submarine-slide tsunamis**
- The moving bed layer f_bedslide. Give the slide mass (planar slip surface) with fn_bsinit; running on land and under water,
  wave generation, propagation and run-up are automatic. A water-rich debris flow runs down with fn_dbinit and is handed to the
  bed layer with bs_hplunge. The water body is computed sea with long-wave radiation at the edges.
- Without inertia (terminal velocity right after release), near-field waveforms and maximum heights are estimates (reservoirs,
  narrow bays and shallow coasts are the right places). Use the non-hydrostatic correction at scales needing dispersion (limits
  section of the example). The strip next to an open edge stays hydrostatic, so make the water body large enough
  ([Choosing the size of the water body](nonhydrostatic.md#choosing-the-size-of-the-water-body)).

<a id="uc-tsunami-deposit"></a>**Resuspension of seabed mud and sand by tsunamis and deposition in the run-up zone (tsunami deposits)**
- Suspended sediment f_suspend and bedload f_fluvial. The sea is ordinary cells with the initial level f_htype, not the
  sea mask (landform change does not act there). The tsunami enters by prescribed water level cells or as a mound of water
  placed offshore, and the offshore edge is long-wave radiation (in a section one row wide it reflects 40 % of the wave).
  The erodible layer is the soil depth sd. How it works: [primer](coastal_sediment.md#tsunami).
- The pickup formulas of sand need no calibration with f_esform = 2 to 4. The deposited amount changes several-fold with the
  formula, the grain roughness sed_rn and the settling coefficient f_suspbeta, so read the
  range over the settings (examples tsunami_dune and tsunami_deposit). Single grain size, so up to thickness and extent
  (no landward fining). Mud is the suspended sediment reinterpreted or, together with sand, one water quality constituent.
- Compared with flume experiments, the pickup in strong flow is too weak with Itakura-Kishi, while f_esform = 3 gives the
  right concentration and scour but carries too much sand inland (tsunami_dune). The deposition in the harbor is about
  60 % of the measured one (about equal with f_esform = 3 and f_suspbeta = 1), without the sand at the centre of the eddy
  by default (tsunami_harbor; the secondary-flow settings bring it close, checked with one experiment).

<a id="uc-waves"></a>**Coastal wave height and direction (shoaling, refraction, breaking, shadows of breakwaters and islands)**
- The offshore is "computed sea" (ordinary cells with the initial level f_htype = 2). The offshore edge is incident
  (wf_bc_side = 1), the side edges crossing the coast are lateral Neumann (2), or periodic (4) for a north-south pair. Offshore waves by wf_hm0, wf_trep, wf_dir
  (, wf_spread) or the time series wf_val.
- Phase-averaged, one representative period, directional bins (the same level as the stationary mode of XBeach and SnapWave).
  No diffraction or wind growth; reflection is limited to full reflection at the outer sides (wf_bc_side = 3; side walls of a
  basin, lines of symmetry).

<a id="uc-setup"></a>**Wave setup, longshore currents and undertow**
- Add wf_flow = 2 to the set-up of [coastal wave height and direction](#uc-waves) (forcing, GLM Stokes transport, wave-current
  friction). The side edges are lateral Neumann for both waves and flow (f_bc_* = 3 for the flow), or periodic in the north and south (4 for both). The output velocity is
  Lagrangian-mean (the near-bed flow is u − Wsx).
- No wave-induced horizontal mixing by default (wf_break_visc adds it). Waves with zero directional spreading give spurious
  forcing seaward of the surf zone (give directional spreading, or more bins wf_ntheta to compare with a basin experiment with
  unidirectional waves).
- In a depth of 1–4 m a longshore current takes minutes to 20 minutes, and hundreds of metres to 1 km, to balance the wave force
  ([explanation](wavefield_models.md#67-time-and-distance-for-a-longshore-current-to-balance-the-wave-force)). On a short beach
  between walls, or near a groyne or an inflow end, the velocity is set by the conditions at the end.

<a id="uc-wave-current"></a>**Waves on river mouths, tidal and rip currents (blocking, steepening, current refraction)**
- f_wf_current = 1 (with wf_flow = 2 as well for two-way coupling, and dt_wave shortened to about 60 s). The blocked wave action is "blocked" in the ledger
  wavefield.csv.
- With one representative period, blocking happens to all the energy at once, with no reflection at the blocking point. The wave
  field needs about 3.6 times the memory, and the quasi-steady iteration converges slowly near blocking (raise wf_itmax).

<a id="uc-rip"></a>**Rip currents (channels cut through a longshore bar, embayments of a wavy shoreline)**
- Give the set-up of [wave setup and longshore currents](#uc-setup) a bar cut by channels or a wavy shoreline. Making the alongshore edges walls for the flow and reflecting sides of the wave field (wf_bc_side = 3) turns them into the lines of symmetry between neighbouring rips. Two-way coupling, where the current changes the waves, needs f_wf_current = 1 and a background viscosity that stops the offshore stripes (f_diffusion_term = 2, p_diffusion_nu).
- The coupling changes the rip velocity (in the field-scale example one-way coupling is nearly twice as fast as two-way; in the basin experiment two-way is 6–19 % faster). Against the basin experiment, the rip velocity is 60–90 % of the measurement with two-way coupling and 60–80 % with one-way. Saturation breaking of regular waves overestimates the wave height in the trough and the channel. Pulsation by wave groups is not produced.
- A wall of the flow is not a mirror line ([test/wfreflect](../../../test/wfreflect/en/README.md)). Check a half domain cut at a line of symmetry against a wider domain before using it (in the examples with one-way coupling the velocities differ by about 1 % rms). On a coast with evenly spaced channels, a length of a whole number of spacings can also be cut out and computed with [periodic edges](boundary.md#periodic-boundary-f_bc_n--f_bc_s--4) in the north and south.

<a id="uc-coastal-sediment"></a>**Longshore transport, beach erosion and recovery (transport by the wave field)**
- To the wf_flow = 2 set-up add bedload, suspended sediment and f_wfsed = 1. Side edges are lateral Neumann (zero gradient for
  sediment too), or periodic in the north and south. The longshore transport is the cross-shore integral of Qby and Qsy (f_wf_outdiag = 1). Build-up above the
  shoreline by the swash transport f_wfswash = 1 (equilibrium slope wfswash_tanbe). How it works: [primer](coastal_sediment.md).
- For a cross-shore profile alone, use a strip one cell wide. When the strip has a width, make the north and south
  edges periodic for both the flow and the waves. Walls remove too much sand in a strong storm, and with lateral Neumann edges water
  can keep entering once differences along the shore grow ([periodic lateral sides](wavefield.md#making-the-lateral-sides-periodic-f_bc--4)).
- Stirring is by orbital velocity only by default (breaking turbulence by f_wfsed_turb). The balance of erosion and recovery is
  sensitive to wfsed_facsk and wfsed_facas (calibration). Exclusive with the longshore transport of fn_wave.

<a id="uc-arcuate-delta"></a>**Arcuate and cuspate deltas, shoreline smoothing, spits (longshore transport without solving waves)**
- Give the significant height, period and direction of offshore waves (constant or time series) with fn_wave. Bedload
  f_fluvial = 1 is required. The sea is ordinary cells with an initial level. How it works: [primer](coastal_sediment.md#longshore).
- The CERC longshore transport of offshore waves is applied as bedload in the surf zone. No diffraction; cross-shore transport,
  setup and rip currents are out of scope. Any water deeper than the surf zone becomes a wave source, so make out-of-scope water
  sea mask or shade it by the wave direction.

<a id="uc-typhoon-surge"></a>**Generation of storm surges by typhoons (pressure drop and wind)**
- Not planned (the pressure term). The wind-stress term is planned ([wind-driven currents and wind setup](#uc-wind-setup)).
- What can be done now: give the water levels of an external storm-surge model as a tide time series and compute run-up and
  inundation ([run-up of storm surges and tsunamis](#uc-surge-runup)).

<a id="uc-wind-setup"></a>**Wind-driven currents and wind setup**
- Planned: a wind-stress term in the momentum equation and wind input. There is no wind-stress term now.

<a id="uc-overtopping-calc"></a>**Computing wave overtopping (wave run-up on structures)**
- Not planned. The coastal wave field is phase-averaged and does not resolve the run-up and overtopping of individual waves.
- What can be done now: put externally estimated overtopping discharge into the cells behind the seawall ([urban flooding by
  wave overtopping](#uc-overtopping)).

<a id="uc-diffraction"></a>**Diffraction and reflection of waves in harbours (harbour tranquillity)**
- Not planned. The coastal wave field has no diffraction and no reflection at structures or quay walls (the shadow of a
  breakwater is sharp; reflection is limited to full reflection at the outer sides).
- What can be done now: shoaling, refraction, breaking, and wave heights in the shadows of breakwaters and islands ([coastal
  wave height and direction](#uc-waves)).

<a id="uc-wind-waves"></a>**Growth of waves by wind (wind waves)**
- Not planned. The coastal wave field takes offshore waves as given, with no growth by wind.

## Landform change

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [River-bed change, flushing of river-mouth bars](#uc-river-bed) | [Sediment and landform change](geomorph.md) (+ [Tide and sea surface](tide.md)) | [joganji_flume](../../../examples/joganji_flume/en/README.md)<br>[breach_flume](../../../examples/breach_flume/en/README.md)<br>[breach_mississippi](../../../examples/breach_mississippi/en/README.md)<br>[meander](../../../examples/meander/en/README.md)<br>[meander_cutoff](../../../examples/meander_cutoff/en/README.md)<br>[reservoir_sediment](../../../examples/reservoir_sediment/en/README.md)<br>[test/fluvial](../../../test/fluvial/en/README.md)<br>[test/suspend](../../../test/suspend/en/README.md) |
| [Bed change with mixed grain sizes, armouring of the surface](#uc-bedmix) | [Sediment and landform change](geomorph.md) + [Boundary conditions](boundary.md) | [joganji_flume](../../../examples/joganji_flume/en/README.md)<br>[debris_fan_flume](../../../examples/debris_fan_flume/en/README.md)<br>[debris_dam](../../../examples/debris_dam/en/README.md)<br>[test/bedmix](../../../test/bedmix/en/README.md)<br>[test/dbmix](../../../test/dbmix/en/README.md) |
| [Formation of river-mouth deltas](#uc-delta) | [Sediment and landform change](geomorph.md) + [Boundary conditions](boundary.md) | [delta](../../../examples/delta/en/README.md) |
| [Meander development and neck cutoffs](#uc-meander) | [Sediment and landform change](geomorph.md) | [meander](../../../examples/meander/en/README.md)<br>[meander_cutoff](../../../examples/meander_cutoff/en/README.md)<br>[test/bendsed](../../../test/bendsed/en/README.md)<br>[test/secsusp](../../../test/secsusp/en/README.md)<br>[test/berode](../../../test/berode/en/README.md)<br>[test/fixation](../../../test/fixation/en/README.md) |
| [Valleys in badlands and pyroclastic cones](#uc-badland) | [Sediment and landform change](geomorph.md) | [badland](../../../examples/badland/en/README.md)<br>[badland_round](../../../examples/badland_round/en/README.md)<br>[badland_storm](../../../examples/badland_storm/en/README.md)<br>[test/splash](../../../test/splash/en/README.md)<br>[test/splashlc](../../../test/splashlc/en/README.md) |
| [Cliff retreat (mesas and buttes)](#uc-mesa) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | [mesa](../../../examples/mesa/en/README.md)<br>[test/splashstrata](../../../test/splashstrata/en/README.md)<br>[test/rockfall](../../../test/rockfall/en/README.md) |
| [Landform evolution and erosion rates (hydraulics-driven LEM)](#uc-lem) | [Sediment and landform change](geomorph.md) | [mountain_valley](../../../examples/mountain_valley/en/README.md)<br>[bedrock_cover](../../../examples/bedrock_cover/en/README.md)<br>[debris_bedrock](../../../examples/debris_bedrock/en/README.md)<br>[badland](../../../examples/badland/en/README.md)<br>[badland_round](../../../examples/badland_round/en/README.md)<br>[badland_storm](../../../examples/badland_storm/en/README.md)<br>[mesa](../../../examples/mesa/en/README.md)<br>[karst](../../../examples/karst/en/README.md)<br>[tower_karst](../../../examples/tower_karst/en/README.md)<br>[stone_forest](../../../examples/stone_forest/en/README.md)<br>[stratovolcano](../../../examples/stratovolcano/en/README.md)<br>[test/hillsoil](../../../test/hillsoil/en/README.md) |
| [Incision of bedrock channels (tools and cover)](#uc-bedrock) | [Sediment and landform change](geomorph.md) | [bedrock_cover](../../../examples/bedrock_cover/en/README.md)<br>[mountain_valley](../../../examples/mountain_valley/en/README.md)<br>[debris_bedrock](../../../examples/debris_bedrock/en/README.md)<br>[test/rockinc](../../../test/rockinc/en/README.md)<br>[test/dbrock](../../../test/dbrock/en/README.md) |
| [Karst (dolines, internal drainage)](#uc-karst) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | [karst](../../../examples/karst/en/README.md)<br>[test/dissol](../../../test/dissol/en/README.md) |
| [Tower karst](#uc-tower-karst) | [Sediment and landform change](geomorph.md) + [Groundwater](gwflow.md) | [tower_karst](../../../examples/tower_karst/en/README.md)<br>[stone_forest](../../../examples/stone_forest/en/README.md) |
| [Landforms made by wind (dunes, blown sand, wind erosion)](#uc-aeolian) | Not supported | — |
| [Retreat of sea cliffs by waves, marine terraces](#uc-sea-cliff) | Not supported | — |
| [Periglacial landforms (freeze-thaw, solifluction)](#uc-periglacial) | Not supported | — |

**Key points**

<a id="uc-river-bed"></a>**River-bed change, flushing of river-mouth bars**
- Bedload (f_fluvial) and suspended sediment (f_suspend) with a flood hydrograph. Near the shoreline use ordinary cells with the
  initial level f_htype = 2, and give the bar volume by the soil depth sd
  ([representing the sea and where sediment goes](geomorph.md#representing-the-sea-and-where-sediment-goes-common-to-all-processes)). How it works: [primer](river_sediment.md).
- The positive feedback overtopping → incision → flow concentration is automatic. With a uniform crest, give a low spot where the
  cut should start. Bank collapse by f_repose and f_berode. In rapid flushing, fluv_dzmax can limit the rate.

<a id="uc-bedmix"></a>**Bed change with mixed grain sizes (armouring of the surface, sand-gravel beds, sorting)**
- Bedload f_fluvial with mixed grain sizes f_bedmix = 1 (size classes bmix_d, initial fractions of the active layer bmix_frac0
  or fn_bmix). Sediment fed through reach inflows needs the composition by size class (inflow_qbfrac or fn_inflow_qbmix). With
  debris flows, limit erosion to the movable size classes with f_dbsel = 2. How it works: [primer](river_sediment.md#mixture).
- The bed has an active layer and one substrate layer (no vertical stratigraphy). Only size class 1 goes into suspension, and
  fining by abrasion is not represented. Debris flows move according to the representative size db_d50.
- In the Joganji River model (the joganji_flume example), the size of the changes is close to the measurements, but their
  locations and the surface grain-size distribution do not match.

<a id="uc-delta"></a>**Formation of river-mouth deltas (mouth bar → bifurcation → lobe growth → channel switching)**
- The set-up and procedure are in [river-mouth deltas in the applications](geomorph_applications.md#2-river-mouth-deltas).
  The sea is ordinary cells with the initial level f_htype = 2, the far edge long-wave radiation. Sand by f_fluvial with capacity
  feed fluv_bcfeed = 1, mud by the inflow concentration of f_suspend with f_bedfines. fluv_slope = 1 and f_repose = 1 are
  required, morfac 100-200. How it works: [primer](coastal_sediment.md#delta).
- To see the effect of banks hardened by vegetation, repeat floods and low flows with colonization f_fixation = 1 (in the
  example, the channels become narrower and deeper and the flow switches later). The form differs between realizations
  (unstable bifurcation), so discuss statistics of several. Resolve distributaries with cells at most 1/5 of their width.
  Plume buoyancy and compaction are out of scope. The delta example shows how to add waves and tides and how to choose for
  each delta type.

<a id="uc-meander"></a>**Meander development (outer-bank retreat and inner bar growth, bar emergence, neck cutoffs, floodplain formation)**
- f_fluvial = 1, fluv_slope = 1, f_secflow = 1 (equilibrium secondary flow; in sharp bends, sec_sat = 1 corrects for its
  saturation), f_repose = 1 (angle-of-repose collapse), f_berode = 1 (cohesive banks). Repeated floods and low flows with
  f_fixation = 1 let inner bars emerge, and fluv_bcfeed = 1 removes bed lowering by the lack of supply.
  How it works: [primer](river_banks.md#meander).
- Adding capacity feed to fixation raises bars above floodplain height, and floods spill onto the floodplain. Suspended sediment
  f_suspend = 1 with equilibrium-concentration feed (inflow_cs_eq; amount: inflow_cs_fac) and f_bedfines = 1 fill the channel
  further (susp_secflow = 1 moves suspended sediment towards the inner bank as well). Adding only suspended sediment, without
  bed-load feed, deposits fines along the banks and narrows the channel (sensitive to computational details).
- Banks are steps between neighbouring cells, not vector lines. The colonization time and c_τ have no standard literature values
  and must be given. In incised channels without a channel mask, the dynamic reassignment of blocked openings
  (f_opening_dynamic ≥ 2; default 3) carries the flow at the bank toe. Non-equilibrium secondary flow and channel avulsion are
  planned.

<a id="uc-badland"></a>**Valley formation in badlands and pyroclastic cones (high-permeability slopes without surface runoff)**
- f_splash (dry slope erosion) with infiltration (Green-Ampt). Choose the valley spacing with spl_lc. Add f_creep for rounded ridges.
  How it works: [primer](landscape.md#valley).
- Valleys grow from the cliff edge even on slopes where all the rain infiltrates and no surface runoff occurs. Consolidation
  (with f_slide) decides whether valleys form. Rounded ridges appear on hills smaller than the length scale
  L = D/(P kt S^(h−1)).

<a id="uc-mesa"></a>**Parallel retreat of cliffs under a hard caprock (mesa → butte → pinnacle)**
- Dry slope erosion f_splash with the erodibility factors of horizontal strata spl_strata (small for the caprock), weak creep
  f_creep and full infiltration (Green-Ampt). Collapse and talus by f_rockfall (critical height rf_hc, window rf_rc, talus
  protection rf_ftalus, supported-face mode rf_fface, overhang rf_uc). How it works: [primer](landscape.md#cliff).
- A raster cannot hold overhangs, so cliff retreat is erosion of the edge cells on a steep gradient, and collapse is
  approximated by rules on column heights (no rule gives both a vertical cliff and talus-limited retreat). Strata are horizontal
  only. The coefficients are not calibrated; use the times for relative comparison.

<a id="uc-lem"></a>**Landform evolution and erosion rates (hydraulics-driven LEM)**
- Weathering and uplift, periodic forcing (rain) and acceleration by morfac. How it works: [primer](landscape.md).

<a id="uc-bedrock"></a>**Incision of bedrock channels in mountain streams (tools and cover, erosion by debris flows)**
- Bedrock incision by flowing water f_rockinc = 1 with bedload f_fluvial (plucking rock_kp, rock_tauc; abrasion rock_beta; cover
  length rock_hstar; the bedrock surface is z − sd). Incision experiments combine uplift f_uplift with fn_rock that makes the
  outlet non-erodible. Erosion by debris flows is rock_kdb in the f_debris set-up. How it works: [primer](landscape.md#bedrock).
- The plucking and abrasion coefficients are calibration values without standard values in the literature. With cover (a thick
  mobile layer protects the rock) and tools (transported gravel erodes it), the incision rate is humped against the sediment
  supply. It cannot be combined with subgrid channel width, mixed grain sizes or nesting.

<a id="uc-karst"></a>**Karst (dolines, internal drainage)**
- Dissolution f_dissol (proportional to infiltration) with the sinkhole inflow term dissol_sink and inlet density of the conduit
  continuum layer, periodic forcing and morfac. Adding lateral dissolution dissol_lat = −1 and rock fall f_rockfall makes the
  holes shallower and wider (Δx = 10 m does not reach funnel shapes). How it works: [primer](landscape.md#cliff).
- Cave geometry is out of scope. The upper limit of morfac is set by the positive feedback within storms (caution in the example).

<a id="uc-tower-karst"></a>**Tower karst (towers left on a plain)**
- Dissolution f_dissol (dissol_lat), rock fall f_rockfall and a map of infiltration capacity: bare-rock towers (low capacity)
  and a soil-covered plain (high). Without sinkholes the abstraction is capped by infiltration capacity, and morfac is 5e3
  (1e4 breaks the flow at the holes at the foot). How it works: [primer](landscape.md#cliff).
- The notch at the foot is by lateral dissolution, and wall collapse is set by the critical height rf_hc. Retreat of the walls
  takes tens of thousands of years of landform time.

<a id="uc-aeolian"></a>**Landforms made by wind (dunes, blown sand, wind erosion)**
- Not planned. There is no transport of sand or soil by wind.
- What can be done now: collapse of dune slopes (angle-of-repose collapse f_repose) and erosion and recovery of beaches by waves
  ([longshore transport, beach erosion and recovery](#uc-coastal-sediment)).

<a id="uc-sea-cliff"></a>**Retreat of sea cliffs by waves, marine terraces**
- Not planned. Waves do not erode rock.
- What can be done now: cliff collapse (f_rockfall) removes debris that falls into sea cells from the system (the action of
  waves cutting the foot is not represented).

<a id="uc-periglacial"></a>**Periglacial landforms (soil movement by freezing and thawing, solifluction)**
- Not planned. Soil movement by freezing and thawing is not represented (slope transport is creep f_creep, collapse and
  angle-of-repose collapse only).

## Volcanoes

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Runout of lava flows, lava fields](#uc-lava) | [Lava flows](lavaflow.md) | [shield_volcano](../../../examples/shield_volcano/en/README.md)<br>[stratovolcano](../../../examples/stratovolcano/en/README.md)<br>[lava_lab](../../../examples/lava_lab/en/README.md)<br>[test/lava](../../../test/lava/en/README.md) |
| [Growth of shield volcanoes, lava domes](#uc-shield) | [Lava flows](lavaflow.md) | [shield_volcano](../../../examples/shield_volcano/en/README.md) |
| [Growth of stratovolcanoes](#uc-strato) | [Lava flows](lavaflow.md) + [Groundwater](gwflow.md) + [Sediment and landform change](geomorph.md) | [stratovolcano](../../../examples/stratovolcano/en/README.md) |
| [Runout of debris avalanches and pyroclastic flows](#uc-volcanic-flow) | [Sediment and landform change](geomorph_applications.md#3-volcanic-flows-debris-avalanches-dense-pyroclastic-flows-lahars) | [test/volcano](../../../test/volcano/en/README.md) |
| [Lahars, mudflows after ashfall](#uc-lahar) | [Sediment and landform change](geomorph_applications.md#4-lahars-volcanic-mudflows) + [Rainfall and weather](forcing.md) | [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |
| [Eruption columns and ash dispersal](#uc-tephra) | Not supported | — |
| [Pyroclastic surges (dilute flows)](#uc-pyroclastic-surge) | Not supported | — |
| [Interaction of lava and water (such as phreatic explosions)](#uc-lava-water) | Not supported | — |
| [Formation of new islands by submarine volcanoes and their loss to waves](#uc-volcanic-island) | Not supported | — |

**Key points**

<a id="uc-lava"></a>**Runout of lava flows, formation of lava fields → rainfall-runoff on them afterwards**
- Vent cells, an eruption-rate time series, η and τ_y (solidification by lv_wsol, lv_vsol). Isothermal by default; the
  temperature mode f_lvtemp = 1 computes the depth-averaged temperature, and the lava cools, its viscosity and yield stress rise
  until it stops, and it solidifies at the solidification temperature.
- Solidified lava becomes ground, and in the same run rain, floods and sediment flow over the new terrain. Thermal interaction
  of lava and water is out of scope.
- Upslope of a barrier or wall the flow comes out too thin, and the front arrives too late (in the laboratory experiments of the
  example lava_lab, −22 % in thickness upslope of a wall across the flow and −9 to −16 % in the speed of the front). Add a margin to the
  height of a barrier against a lava flow, and allow for an arrival earlier than computed.

<a id="uc-shield"></a>**Growth of shield volcanoes, rest shapes of lava domes**
- Use the vents one at a time at staggered times (lv_cell, lv_val; up to 20 in one run, more by chaining restarts), with τ_y, η
  and solidification.
- The yield stress decides the shape; the viscosity only sets the time scale. The isothermal model (the default) has no stopping
  by cooling, so to match real slopes calibrate τ_y as an effective value that includes it (the temperature mode f_lvtemp = 1
  computes cooling). Lava domes are estimates of the rest shape only.

<a id="uc-strato"></a>**Growth of stratovolcanoes (repeated lava flows, ashfall and erosion)**
- Run each stage as a separate computation and pass the ground elevation Z and soil depth Sd to the next (lava flow → ashfall →
  storm erosion). Ashfall is added to z and sd in preprocessing. Enable fn_gwflow in the lava stages too, to bury the ash under
  solidified lava (sd = 0). Erosion by infiltration and bedload accelerated with morfac.
- The concave profile comes mainly from the ash distribution. Mudflows f_debris require morfac = 1, so storms during quiet
  periods are replaced by bedload. This example does not compute eruption columns, pyroclastic flows or sector collapse (for the
  runout of pyroclastic flows see [debris avalanches and pyroclastic flows](#uc-volcanic-flow)).

<a id="uc-volcanic-flow"></a>**Runout and deposition of debris avalanches and pyroclastic flows (the dense part)**
- Equivalent fluid: f_dbed = 0 (no exchange with the bed) with f_dbres = 4 (Voellmy) or 5 (constant retarding stress). Release
  by instantaneous mobilization fn_dbinit or by a reach inflow with concentration (eruption supply rate); stopped material
  becomes terrain with f_dbstop = 1. To entrain deposits along the path, f_dbed = 4 with the soil depth sd.
  How it works: [primer](debris_flow.md#kin).
- Deposition → natural dam → breach flood → secondary rain-triggered mudflows connect in one run. Dilute flows (pyroclastic
  surges, plumes, atmospheric transport of ash) are out of scope, and temperature is not handled.

<a id="uc-tephra"></a>**Eruption columns and dispersal of ash**
- Outside the policy (transport in the atmosphere is not computed).
- What can be done now: add the ash thickness to the ground elevation and soil depth in preprocessing, then compute the rain and
  mudflows that follow ([growth of stratovolcanoes](#uc-strato), [lahars](#uc-lahar)).

<a id="uc-pyroclastic-surge"></a>**Pyroclastic surges (dilute flows)**
- Outside the policy: dilute turbulent gravity currents are beyond the depth-averaged equivalent fluid (design document
  debris_plan.md §5).
- What can be done now: the runout of the dense part ([debris avalanches and pyroclastic flows](#uc-volcanic-flow)).

<a id="uc-lava-water"></a>**Interaction of lava and water (such as phreatic explosions)**
- Not planned. Heat exchange between lava and water is not solved.
- What can be done now: rain and floods over solidified lava in the same run ([lava flows](#uc-lava)).

<a id="uc-volcanic-island"></a>**Formation of new islands by submarine volcanoes and their loss to waves (islands of pumice and other clastics)**
- Not planned. There is no supply that deposits clastics from an eruption (submarine eruptions, fallout, pyroclastic flows
  entering the sea), and waves do not erode steep slopes or cliffs (prescribed bed motion moves z but does not change the
  erodible soil depth sd).
- What can be done now: add the island deposits to z and sd in preprocessing (uplift by prescribed bed motion), and estimate
  how the island is eroded as a beach with wave-driven sediment transport f_wfsed, swash-zone transport f_wfswash, cliff
  collapse f_rockfall and angle-of-repose collapse f_repose ([longshore transport, beach erosion and recovery](#uc-coastal-sediment)).
- Limits: the formulas for transport by waves are based on observations of sandy beaches gentler than a slope of 1/30, and the
  steep slopes of a volcanic island are outside them. Only one representative grain size works with waves, and the fining of
  pumice by abrasion, floating pumice (pumice rafts) and the consolidation of deposits are not represented.

## Snow and ice

| Phenomenon | Chapters | Examples and tests |
|---|---|---|
| [Snowmelt floods, snowmelt with rain](#uc-snowmelt) | [Rainfall and weather](forcing.md) | [snowmelt_frost](../../../examples/snowmelt_frost/en/README.md)<br>[snowpack_snotel](../../../examples/snowpack_snotel/en/README.md)<br>[test/meteo](../../../test/meteo/en/README.md)<br>[test/petmelt](../../../test/petmelt/en/README.md) |
| [Infiltration suppressed by frozen soil](#uc-frozen-soil) | [Groundwater](gwflow.md) + [Rainfall and weather](forcing.md) | [snowmelt_frost](../../../examples/snowmelt_frost/en/README.md)<br>[test/frost](../../../test/frost/en/README.md) |
| [Glacial lake outburst floods (GLOF)](#uc-glof) | [Glaciers](glacier.md) + [Channels](channel.md) | — |
| [Glacier advance and retreat, valley erosion](#uc-glacier) | [Glaciers](glacier.md) | [glacier_valley](../../../examples/glacier_valley/en/README.md)<br>[test/glacier](../../../test/glacier/en/README.md) |
| [Runout and deposition of (dense-flow) avalanches](#uc-avalanche) | [Sediment and landform change](geomorph_applications.md#5-snow-avalanches-dense-flow) | [snow_avalanche](../../../examples/snow_avalanche/en/README.md)<br>[test/avalanche](../../../test/avalanche/en/README.md) |
| [Powder avalanches, automatic coupling with snowpack computation](#uc-powder) | Not supported | — |
| [Blowing and drifting snow](#uc-blowing-snow) | Not supported | — |
| [Thawing of permafrost (thermokarst)](#uc-permafrost) | Not supported | — |

**Key points**

<a id="uc-snowmelt"></a>**Snowmelt floods, snowmelt with rain**
- Snow cover and melt fn_snow with air temperature (lapse rate). Degree-day method (energy balance not implemented).
- Meltwater is added to the surface water and, through infiltration and frozen ground ([Groundwater](gwflow.md)), splits into a
  part that leaves at once and a part delayed through the soil. Retention and refreezing in the snowpack and melt by the heat of
  rain are not treated ([snowmelt_frost](../../../examples/snowmelt_frost/en/README.md)).
- With the default coefficients too much snow can melt in winter, and the snowpack is then too small and gone too early. Check the
  degree-day factor snow_ddf, the melt threshold snow_t_melt and the thresholds that separate rain from snow with snow
  observations nearby ([snowpack_snotel](../../../examples/snowpack_snotel/en/README.md)).

<a id="uc-frozen-soil"></a>**Infiltration suppressed by frozen soil (meltwater running over frozen ground)**
- f_gwfrost = 1 (fro_fifull defaults to 20 °C·day; fro_swe0 for insulation by snow, fro_fi0 to start frozen) with air temperature
  (and snow).
- The simplest model that lowers infiltration capacity by a degree-day freezing index (soil temperature and frost depth are not
  solved). fro_fifull is effectively the calibration knob.
- Snow insulation fro_swe0 slows both freezing and thawing: ground frozen before the snow stays frozen until spring, and ground
  under snow that came before the cold hardly freezes. Results depend strongly on fro_swe0 and fro_fmin, and the effect of soil
  moisture before freezing is not computed ([snowmelt_frost](../../../examples/snowmelt_frost/en/README.md)).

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
  How it works: [primer](debris_flow.md#kin).
- Release is given as a scenario. Powder avalanches are out of scope. Set-up types and limits are in
  [snow avalanches (dense flow) in the applications](geomorph_applications.md#5-snow-avalanches-dense-flow).

<a id="uc-powder"></a>**Powder avalanches, automatic coupling of snowpack computation to avalanches**
- Outside the policy for powder avalanches (dilute flows). Conversion from the snowpack to an entrainable layer is under study
  (given in preprocessing for now).
- What can be done now: runout of dense flows and entrainment along the path ([snow avalanches (dense flow)](#uc-avalanche)).

<a id="uc-blowing-snow"></a>**Blowing and drifting snow**
- Not planned. There is no transport of snow by wind.

<a id="uc-permafrost"></a>**Thawing of permafrost (thermokarst)**
- Not planned. Frozen ground is only a model that lowers infiltration capacity; ground temperature, frost depth and settlement
  by thawing are not solved.
- What can be done now: infiltration suppressed by seasonal frozen ground ([infiltration suppressed by frozen
  soil](#uc-frozen-soil)).
