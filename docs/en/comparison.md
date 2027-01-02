> English mirror of docs/comparison.md. The Japanese file is the master copy.

# Comparison with Other Simulation Software (comparison.md)

Survey as of 2026-08-10, with additions and updates since (sources and check dates in
Sec. 4). The ENCflow side reflects its current features (listed in the [README](../../README.md)
and the [user's guide](users_guide.md)).
Licenses and distribution forms can change, so re-check each official
site before citing.

**Contents**

1. [Comparison of distribution forms](#1-comparison-of-distribution-forms)
2. [Comparison of process coverage (against ENCflow's current state)](#2-comparison-of-process-coverage-against-encflows-current-state)
3. [Positioning observations](#3-positioning-observations)
4. [Sources and notes](#4-sources-and-notes)

## 1. Comparison of distribution forms

| Model | Developer | Cost | Code | Notes |
|---|---|---|---|---|
| **ENCflow** | (this project) | Free | Fully open (Apache-2.0) | Basic policy is policy.md. Ships agent-oriented groundwork (Sec. 3). Implements CSDMS BMI 2.0 |
| RRI | ICHARM/PWRI | Free | Open (own terms) | Copyright-notice obligation; commercial use by permission. iRIC-version solver also published |
| RSR (an option of RRI on iRIC) | ICHARM/PWRI | Free | Open (same own terms as RRI) | Basin sediment runoff model. Uses the RRI hydraulics to solve sediment and driftwood supply by landslides, debris flows and hillslope erosion, and its transport in channels |
| iRIC (Nays2DFlood, Nays2DH etc.) | iRIC organization | Free | Main solvers open | Platform of GUI + solver suite |
| Morpho2DH | Takebayashi (DPRI, Kyoto Univ.) / iRIC | Free | Closed (distributed via iRIC) | Morpho2D (2D bed deformation) + debris/mud flow. Considers structures such as sabo dams |
| HEC-RAS 2D | USACE (US Army) | Free | Closed | One of the de facto standards in practice. Catchment hydrology is delegated to HEC-HMS |
| LISFLOOD-FP 8 | University of Bristol | Free | Open (GPL) | Subgrid channels, GPU |
| CAESAR-Lisflood | UK universities | Free | Open (GPL) | LISFLOOD-FP hydraulics + landscape evolution (hours to millennia) |
| SFINCS | Deltares | Free | Open (GPLv3; Fortran) | Reduced-complexity shallow-water model for compound flooding (storm surge, waves, rainfall, rivers). Advection on by default (optional); subgrid topography, quadtree grid, GPU |
| TELEMAC-2D (+GAIA) | EDF-led | Free | Open (GPLv3) | Unstructured FE/FV. Sediment via GAIA. No catchment hydrology |
| Delft3D FM | Deltares | Kernel free | Kernel open (GPLv3) | GUI distributed free but under license management. Includes sediment (MOR) and water quality (WAQ) |
| Delft3D 4 (FLOW, WAVE etc.) | Deltares | Kernel free | Kernel open (since 2011; GPLv3) | The structured (curvilinear orthogonal) line, succeeded by Delft3D FM. The WAVE computation is SWAN. The GUI is obtained separately |
| MIKE 21 / MIKE SHE | DHI | Commercial | Closed | Integrated hydrology (SHE) is the most comprehensive, snow included. Water quality is ECO Lab |
| TUFLOW | BMT | Commercial | Closed | Free demo limited to 100,000 cells / 10 minutes |
| Iber | UPC/GEAMA et al. | Free | Closed (EULA, no redistribution) | Water quality, habitat, driftwood (IberWood), GPU version |
| BASEMENT | ETH Zurich | Free (commercial use allowed) | Closed (binary distribution) | Strong on riverbed evolution |
| GSSHA | USACE ERDC | Free | Open | Distributed hydrology + 2D overland flow + groundwater + snow |
| SHETRAN | Newcastle University | Free | Open (GitHub) | Physically based 3D groundwater + snow |
| ParFlow | CSM, LLNL, Univ. of Bonn et al. | Free | Open (LGPL) | Integrated hydrology: 3D variably saturated groundwater (Richards) + overland flow + land surface (CLM). MPI, GPU. Many dependencies |
| r.avaflow | Mergili & Pudasaini | Free | Open (GRASS GIS module) | Multi-phase mass flows (debris flows, avalanches, lahars, GLOFs). Supports chains of mass flows (v4, 2025) |
| OpenLISEM (Hazard edition) | Jetten, Bout et al. (ITC, Univ. of Twente) | Free | Open (GitHub) | Distributed rainfall runoff and soil erosion combined with two-phase debris flow, slope failure and entrainment. One of the few codes that run from rainfall to deposition |
| FLO-2D | FLO-2D Software | Commercial | Closed | The practical standard for rain-on-grid runoff + mudflow (O'Brien quadratic rheology). The mudflow concentration is an input; erosion does not raise it |
| LaharFlow | Woodhouse et al. (Univ. of Bristol) | Free (web) | Closed | Lahar-specific shallow-layer model solving bulking/dilution by erosion and deposition. Takes a source flux |
| Kanako-2D / Kanako-LS | Nakatani, Satofuka, Mizuyama (sabo) | Free | Closed | Takahashi-type debris flow with erosion and deposition (1D-2D). Sabo practice. Input is a debris-flow hydrograph at the upstream end |
| RAMMS (AVALANCHE / DEBRISFLOW) | WSL/SLF → RAMMS AG | Commercial | Closed | Voellmy equivalent fluid + curvature term + shear-stress entrainment. Industry standard for avalanches and debris flows. Initiated by block release or hydrograph |
| Titan2D | Univ. at Buffalo | Free | Open | Savage–Hutter granular flow (AMR) and Pitman–Le two-phase. Track record in uncertainty quantification. Initiated by a pile or a flux source |
| CSDMS (Landlab, pymt) | US NSF / Univ. of Colorado | Free | Open | Not a single model but a community platform: a repository of 200+ models and the BMI coupling framework (see Sec. 3) |
| ANUGA | ANU/GA | Free | Open | SWE in Python. Inundation and tsunami |
| GeoClaw | Clawpack team | Free | Open (BSD) | Tsunami generation to propagation to run-up (AMR). Time-dependent seafloor deformation (dtopo), Boussinesq variant |
| COMCOT | Cornell University (Liu) et al. | Free | Distributed by the developers | Tsunami generation to run-up (nested grids). Okada deformation, time-dependent deformation |
| JAGURS | JAMSTEC, Baba et al. | Free | Open (GitHub) | Tsunami (dispersion, elastic response of the Earth). Parallel. Time-dependent seafloor deformation |
| TUNAMI | Tohoku University | Free | Distributed by the developers | One of the standard tsunami propagation/run-up codes. Initial-surface approach |
| T-STOC (STOC-DM) | Port and Airport Research Institute, Japan | Free | Open (terms not confirmed) | Tsunami computation system. STOC-DM solves the equation of motion of drifting objects |
| OpenDrift | Norwegian Meteorological Institute et al. | Free | Open (GPLv2) | Python framework that tracks particles (drifting objects, oil) in the ocean or atmosphere. The flow is given from outside |
| MOST (ComMIT) | NOAA PMEL (NCTR) | Free | Distributed with conditions (via ComMIT; no redistribution without permission) | The operational tsunami forecast model of the US. Three nested grids A/B/C (one-way) |
| SWASH | TU Delft | Free | Open (GPL) | Multi-layer non-hydrostatic waves, tsunamis and coasts |
| FUNWAVE-TVD | University of Delaware | Free | Open (GitHub) | Boussinesq-type waves (soliton fission, breaking) |
| NHWAVE | University of Delaware | Free | Open (GitHub) | Sigma-coordinate 3-D non-hydrostatic. Track record in landslide tsunami generation |
| NEOWAVE | University of Hawaii | — | Closed | One-layer non-hydrostatic tsunami model (the same one-layer approximation as ENCflow) |
| XBeach | Deltares, IHE Delft, TU Delft et al. | Free | Open (LGPL according to the CSDMS entry) | Storm impacts on beaches, dunes and barrier islands. Three modes, stationary, surf beat and non-hydrostatic, solving waves, flow, sediment transport and morphology |
| SWAN | TU Delft | Free | Open (GPL) | Third-generation spectral wave model. The computation of Delft3D-WAVE, and tightly coupled with ADCIRC as well |
| HISWA | TU Delft | — | Not confirmed | Stationary shallow-water hindcast model of short-crested waves, including ambient currents. No current distribution could be confirmed |
| SnapWave | Roelvink et al. (IHE Delft, Deltares) | Free | Open (GitHub; license not confirmed) | Fast stationary implicit wave transformation (refraction, shoaling, breaking). Coupled with SFINCS, and also used as the stationary solver of XBeach |
| CMS (CMS-Flow, CMS-Wave) | USACE ERDC (CHL) | Free | Open (ERDC's own terms) | Coastal model for inlets and navigation projects: CMS-Flow (flow, sediment, morphology) and CMS-Wave (spectral wave transformation) |
| ADCIRC | UNC, University of Notre Dame et al. | Free | Open (LGPLv3; GitHub) | 2-D/3-D circulation model by finite elements on unstructured triangular meshes. Widely used for storm-surge assessment in the US and tightly coupled with SWAN |
| VolcFlow | Université Clermont Auvergne (Kelfoun) | Free | Distributed by the developers | Volcanic mass flows (debris avalanches, pyroclastic flows, lava). Two-layer version for landslide tsunamis |
| SOBEK | Deltares | Commercial | Closed | 1D-2D hydraulics with structures (being merged into the Delft3D FM Suite) |
| SWMM | US EPA | Free | Open (public domain) | Urban drainage pipe networks (1-D). Coupling with 2-D surface models is done by vendor products |
| InfoWorks ICM / xpswmm | Autodesk (formerly Innovyze) | Commercial | Closed | The practical standard for dual drainage (pipe network + 2-D surface) |
| MODFLOW (+SWI2 / SEAWAT) | USGS | Free | Open | The standard for 3-D groundwater. SWI2 for sharp interfaces, SEAWAT for variable density |
| SUTRA | USGS | Free | Open | Variable-density, variably saturated groundwater flow and transport |
| FEFLOW | DHI | Commercial | Closed | 3-D groundwater, heat and mass transport (variable density) |
| HYDRUS-1D | Šimůnek et al., PC-Progress | Free | Partly open (only the 2009 computational module) | 1-D vertical variably saturated water flow (Richards), solute and heat transport. Public-domain software. The 2-D/3-D version is commercial |
| SaltMod / SahysMod | ILRI (Oosterbaan et al.) | Free | Closed (freeware; distributed at waterlog.info) | Follow the water and salt balances of irrigated land season by season over decades (surface flow is not solved). SahysMod is the spatial version |
| MOLASSES / Q-LavHA | USF / VUB | Free | Open | Cellular-automaton and probabilistic lava-flow models |
| MAGFLOW / LavaSIM | INGV / Japan (Hidaka et al.) | — | Closed (to be confirmed) | Thermally coupled lava-flow models |
| LAHARZ | USGS | Free | Open | Empirical lahar inundation extent (GIS) |
| Badlands / FastScape | University of Sydney / GFZ | Free | Open | Process-law landscape evolution models (Landlab is in the CSDMS row) |
| DeltaRCM (pyDeltaRCM) | Liang et al. / Moodie et al. (Python version) | Free | Open (pyDeltaRCM under MIT) | Reduced-complexity river-delta model. Water and sediment parcels are routed by weighted random walks |
| CEM | Ashton (WHOI), Murray (Duke University) | Free | Open (CSDMS; MIT) | One-line shoreline model that solves shoreline instability under high-angle waves (spits, cusps, capes) |
| PISM / Elmer/Ice / OGGM | UAF and PIK / CSC / University of Innsbruck et al. | Free | Open | Dedicated ice-sheet and glacier dynamics models |
| ROMS (ROMS-AGRIF → CROCO) | Rutgers University, UCLA / IRD et al. (CROCO) | Free | Open (MIT/X-style; nesting routines under CeCILL-C) | 3-D terrain-following ocean circulation model. Two-way nesting by AGRIF, carried over into CROCO |
| WRF | NCAR, NOAA et al. | Free | Open (public domain; GitHub) | Mesoscale weather model for research and operational forecasting. One-way and two-way nesting |

The sources of the table with their check dates, key references and the notes taken out of the table are
collected in [Sec. 4 at the end](#4-sources-and-notes). Some distribution forms come from general knowledge
or secondary information, so confirm them on each official site before citing.

## 2. Comparison of process coverage (against ENCflow's current state)

| Process | ENCflow | Representatives with equal or better coverage | Notes |
|---|---|---|---|
| [2D shallow water (dynamic wave)](users_guide/swflow.md) | Yes: eight-neighbor connected collocated grid (ENC grid), adaptive RK, momentum-conservative advection | TELEMAC, Delft3D, HEC-RAS, TUFLOW, Iber, BASEMENT | The ENC grid is original (Tada, 2026, doi:10.3178/hrl.25-00052). The [design and verification](../advection_design.md) of the advection are unpublished (in Japanese) |
| [Storm surge / tsunami run-up (coastal inundation)](users_guide/tide.md) | Yes: sea cells (level prescribed) + tide/water-level time series + wetting-drying. The offshore side can be solved as the "solved sea" of f_htype=2 | TELEMAC, Delft3D, ANUGA, GeoClaw, SFINCS (specialised in compound flooding) | The generation of storm surge (pressure and wind) is not solved; it is received as water levels from outside (for tsunami generation, see the fault tsunami row). Compound storm surge, river and rainfall flooding in a single model |
| [Landslide tsunamis (subaerial collapse plunging into water, submarine slides)](users_guide/geomorph.md#moving-bed-layer--landslide-tsunami-f_bedslide) | Partial: moving bed layer (inertialess Voellmy, moving-bottom approach) | GeoClaw + landslide source, VolcFlow, NHWAVE, r.avaflow | Release, run-out, wave generation, propagation and run-up in a single time evolution with a one-equation bed layer. Inertia is out of scope (an estimate). Near-field dispersion via the non-hydrostatic correction |
| [Fault tsunami generation (time history of seabed displacement)](users_guide/bedmotion.md) | Yes: prescribed bed motion (displacement history applied incrementally to z; preprocessing utils/fault2disp) | GeoClaw, COMCOT, JAGURS, TUNAMI | Because the time-dependent deformation is applied incrementally, earthquake-triggered submarine slides can share the run. The Kajiura effect of short deformation via the non-hydrostatic correction |
| [Non-hydrostatic, dispersive waves (soliton fission, undular bores, solitary waves)](users_guide/nonhydrostatic.md) | Partial: one-layer non-hydrostatic correction (projection; active set, breaking switch) | SWASH, NEOWAVE, FUNWAVE, GeoClaw-Bouss | Does not compete with dedicated models on accuracy; corrects only the reaches where dispersion is essential (zero cost when disabled). Linear and solitary waves within 1% of one-layer theory |
| [Subgrid channels (sigma cross-section, width)](users_guide/channel.md) | Yes | LISFLOOD-FP, HEC-RAS (1D-2D), SFINCS (subgrid topography; not limited to channels) | One water level per cell + sigma(h) is a distinctive approach |
| [Structures (breach, pumps, culverts, sluice gates, diversions, dam operation)](users_guide/structure.md) | Yes | HEC-RAS, TUFLOW, MIKE, SOBEK (SFINCS goes as far as thin walls, weirs, pumps, culverts and gates) | An area where the free/open camp is thin |
| [Drag of trees and forests (flood-defence, riparian and coastal forests)](users_guide/geoinfo.md#drag-of-trees-and-forests) | Yes: C_D·a per layer (up to 3 layers); when submerged, the Baptist formula or the drag up to the vegetation top | Delft3D (trachytopes), Nays2DH (tree drag) | The same submerged formula as Delft3D, given as layers independent of building clusters, with a guide to derive the values from stand data. [Loss of trees](users_guide/vegloss.md) is estimated per cell |
| [Rainfall runoff](users_guide/runoff.md); [interception, evapotranspiration](users_guide/forcing.md) | Yes: canopy, Hamon/Thornthwaite, lapse rate | RRI, GSSHA, MIKE SHE, SHETRAN | The hydraulics-specialized camp does not have these (SFINCS goes as far as rain-on-grid + infiltration (constant, CN, Green-Ampt, Horton); no interception, evapotranspiration or groundwater) |
| [Groundwater](users_guide/gwflow.md) | Yes: two layers (soil + weathered bedrock) + well pumping + streambed exchange (a capped form and a leakance form) + thin cutoff walls | MIKE SHE, SHETRAN, GSSHA, ParFlow | Two layers in a plan-view 2-D model is a minority position. River-aquifer exchange is represented on the channel-mask cells themselves. Bank storage during floods is checked against the solutions of Cooper & Rorabaugh and Hall & Moench |
| [Vertical unsaturated flow (Richards)](users_guide/vz.md) | Partial: one-dimensional Richards (Kosugi model) solved on a few shared reference columns and read out at the soil depth of the zones (Tani 2023) | HYDRUS-1D (dedicated vertical 1-D), MIKE SHE, SHETRAN, ParFlow | A semi-distributed, physically based model (only the vertical is solved with a law). Drains directly to outlets without solving the lateral delay. Cannot be combined with the groundwater (two layers), snow, landform change and some others |
| [Lumped rainfall runoff (storage function method)](users_guide/sfm.md) | Partial: the runoff of one tank S = K·q^P per zone (basic form of Kimura 1961) is moved directly to outlets | runoff computations with the storage function method in practice (flood runoff in river planning), HEC-HMS (various lumped runoff models) | Two-valued storage functions are not implemented. K and P are calibrated for each catchment. Mountains as lumped tanks and the channels and floodplain by the 2D shallow water flow, in the same time evolution |
| [Seawater intrusion / fresh-salt two-layer](users_guide/salt.md) | Partial: sharp interface (SWI2-type) + surface salt layer + transfer of salt water by structures + a ledger of salt-water volume | MODFLOW+SWI2/SEAWAT, SUTRA, FEFLOW | Variable-density transport is a dedicated domain; only the volume of salt water is tracked. Follows a salt wedge entering the aquifer and the seawater left by a tsunami in the same run as the surface flow |
| [Urban drainage / conduit networks](users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) | Partial: conduit continuum layer (equivalent confined continuum, 8-direction conveyance, surcharge) | SWMM + 2-D couplings (TUFLOW, InfoWorks ICM, xpswmm) | The world standard couples a 2-D surface model with a 1-D pipe network. ENCflow homogenizes the network into a continuum; control structures and trunk-dominated systems are ceded to network models |
| [Inundation of underground spaces (underground malls, subway stations, parking garages)](users_guide/structure.md#joining-several-floors-underground-malls-and-parking-garages) | Partial: the floors placed side by side on one grid, with the entrances of stairs and ramps joined by weirs. A gate rule stops the inflow into a full floor | Research analyses (floors joined by the step-drop formula: Takahashi et al. 1990, Toda et al. 2004; the pond model of Inoue et al. 2002) | Solves the underground floors in the same run as the river, sewer and structure flooding, and writes the discharge of each stair to a ledger. The pressurized flow inside a full floor is not represented |
| [Sediment and landform change (bedload, suspension, collapse, debris flow)](users_guide/geomorph.md) | Yes, with MORFAC. Also cliff rockfall and talus (f_rockfall) | GAIA, Delft3D-MOR, BASEMENT, CAESAR-Lisflood, Morpho2DH, RSR | Differs in placing debris flows alongside catchment hydrology and floods (RSR also places them alongside catchment hydrology, but treats the channels as reach averages between confluences) |
| [Formation of a river-mouth delta (bifurcation at the mouth bar, channel switching)](users_guide/geomorph_applications.md#2-river-mouth-deltas) | Yes, by combining settings only (capacity feed + suspended mud + bed-fines ledger + slope correction + angle of repose + fixation) | DeltaRCM (reduced complexity), Delft3D (physics-based 2D/3D), CAESAR-Lisflood | More mud makes the channels narrower and deeper, but no bird-foot forms. Solves backwater and the jet, coupled on the same grid with tide, waves and catchment hydrology. Plume buoyancy is out of scope |
| [Development of meandering channels (bank erosion, vegetation fixation, neck cutoff)](users_guide/geomorph.md#bedload-f_fluvial) | Yes, as landform change on the raster (no bank line; equilibrium secondary flow) | Nays2DH, Delft3D-MOR, CAESAR-Lisflood, research models (Asahi et al. 2013) | Dedicated models track the bank line or solve in curvilinear coordinates. ENCflow treats the bank as the step between neighbouring cells, so cutoffs also emerge from landform change |
| [Mixed-size bed load (sorting, armouring)](users_guide/geomorph.md#mixed-grain-sizes-f_bedmix) | Partial: 2 to 8 size classes, one exchange layer of the Hirano type. Modified Egiazaroff hiding and the per-class Ashida–Michiue formula | Delft3D-MOR, GAIA, BASEMENT, Nays2DH, CAESAR-Lisflood | Most dedicated models keep a multi-layer stratigraphy. Against a model experiment (examples/joganji_flume) the magnitude of the change matches, while the locations and the surface composition do not |
| [Volcanic flows and snow avalanches (debris avalanches, pyroclastic flows, lahars)](users_guide/geomorph_applications.md#3-volcanic-flows-debris-avalanches-dense-pyroclastic-flows-lahars) | Yes: equivalent fluid (Voellmy, constant retarding stress, curvature term) and path entrainment (velocity-proportional or the Hungr law) | Titan2D, VolcFlow, RAMMS, r.avaflow, LAHARZ | Resistance laws at the level of dedicated models. Original in following eruption, run-out, deposition, natural damming, dam-break flood and secondary lahar as one chain in a single run. Dilute systems (surges, plumes) are out of scope |
| [Post-ashfall rain-triggered mudflows (erosion of the ash layer, mudflow, deposition)](users_guide/geomorph_applications.md#4-lahars-volcanic-mudflows) | Yes: give only the ash thickness (as soil depth), the infiltration capacity and the rain; no source is specified | OpenLISEM (Hazard edition). FLO-2D, Kanako-2D, LaharFlow and RAMMS cover part of the chain | Dedicated models do either the rainfall runoff or the mass-flow run-out, with the other as input. Sharing one grid and time loop lets the mudflow arise by itself. The counterpart for a comparison study is OpenLISEM |
| [Lava flows (effusion, stopping, solidification)](users_guide/lavaflow.md) | Yes: depth-averaged Bingham (isothermal, or with one temperature variable so that the flow stops as it cools) + solidification into topography | MOLASSES, Q-LavHA (CA, probabilistic), MAGFLOW, LavaSIM (thermally coupled), VolcFlow | The temperature mode is a simple form of the thermally coupled camp (no separate crust and interior). Original in that solidified lava becomes the bed and rainfall, floods and sediment then flow over the new topography in the same run |
| [Driftwood (generation, transport, deposition)](users_guide/driftwood.md) | Partial: raster-field estimate (Eulerian transport of timber volume) | iRIC driftwood modules, IberWood (individual rigid-body tracking), RSR (Eulerian, channel network) | The mainstream tracks individual logs down to the geometry of blockage. ENCflow assesses arrival and deposition potential as maps in a single time evolution with floods and debris flows |
| [Driftwood blockage (jamming and backwater at bridges, check dams and culverts)](users_guide/driftwood.md#capture-and-jamming-at-structures-fn_dwtrap) | Partial: a cell ledger with the capture ratio as a given and a porous-obstruction drag. Narrow openings as an inlet loss of the culvert | IberWood (individual rigid-body tracking) | Whether a log gets caught is not solved. The jam evolves coupled with the driftwood transport, and backwater and bypass flooding come out of the same run. Calibrated coefficients (guide values from flume tests; not compared at bridges) |
| [Building destruction and debris (wooden houses, debris transport and deposition)](users_guide/bldgdebris.md) | Partial: raster-field estimate (fragility-type destruction + Eulerian debris transport + void-ratio feedback) | Fragility-function post-processing, DEM and particle-method debris tracking | The practical standard is depth-based fragility post-processing. Original in handling the fate of debris and the added destructive force of driftwood and debris in the same time evolution |
| [Where drifting objects go, as probabilities (ships, cars, containers)](users_guide/drifters.md) | Partial: the expected number in each cell is carried by the flow, spread, and stopped in shallow water. Moves at the speed of the water | OpenDrift (particle tracking at sea), many runs of 2-D tsunami models with drifting objects | One run gives the probability map together with the flow. The spreading coefficient is a guide value from one model test, not confirmed at full scale |
| [Drifting objects (boxes, containers, ships, followed one by one)](users_guide/bldgdebris_models.md#63-how-to-use-it) | Partial: not in ENCflow itself. A Python sample solving motion, contact, reaction and mooring lines of boxes and ships, coupled through BMI | T-STOC (STOC-DM), 2-D tsunami models with drifting objects of several institutes | Dedicated models have reproduced ships carried by tsunamis and rated impact probabilities. The sample is compared with model tests of boxes, a moored ship and ships in a bay, not with ships adrift in the field; no flooding of vehicles |
| [Water quality (load runoff, decay, settling, Kd partitioning, in-groundwater transport)](users_guide/wq.md) | Yes, including buildup-washoff, completely mixed reservoirs and river dispersion aligned with the flow | MIKE ECO Lab, Delft3D-WAQ, Iber-WQ, GSSHA | Free and open codes rarely combine hydrology, water quality and hydraulics. Closes the mass budget across surface, subsurface and reservoirs in one code |
| [Evaporative concentration and salt accumulation (irrigated land, lakes without an outlet)](users_guide/wq.md#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis) | Partial: the salt is tracked as a water-quality substance, precipitated and dissolved by a solubility. Decades are computed by time compression | SaltMod / SahysMod, HYDRUS-1D, MODFLOW+SEAWAT, SUTRA, FEFLOW | One fully mixed soil layer, and the concentration does not act on the flow. A closed ledger follows where the salt goes. No root-zone structure or farmers' responses (Sec. 3) |
| [Snow accumulation and snowmelt](users_guide/forcing.md#snowpack-and-snowmelt-list_snow) | Yes: degree-day + frozen-ground infiltration suppression | MIKE SHE, GSSHA, SHETRAN | HEC-RAS leaves it to HMS |
| [Glaciers](users_guide/glacier.md) | Yes: degree-day mass balance + SIA flow + sliding + glacial erosion + avalanche redistribution | None among general flood models. Detailed ice dynamics: PISM, Elmer/Ice, OGGM | No other model runs glaciers side by side with flood hydraulics, catchment hydrology and landform change |
| [Coastal wave field (shoaling, refraction, breaking, breakwater shadows)](users_guide/wavefield.md) | Partial: a phase-averaged energy balance with one representative period and directional bins (unsteady or quasi-steady) | XBeach stationary mode, SnapWave (coupled with SFINCS), HISWA, SWAN, CMS-Wave | Does not compete with the specialised models in accuracy; it runs on the same grid and in the same time evolution as catchments, rivers, floods, tsunamis and sediment. No diffraction or wind growth |
| [Wave-driven flow (setup, longshore currents, undertow)](users_guide/wavefield.md#action-on-the-flow-wf_flow) | Partial: radiation stress (waves + roller), GLM Stokes drift, wave-current bed friction, mixing by wave breaking | XBeach, Delft3D-FLOW+WAVE, SFINCS+SnapWave, ADCIRC+SWAN | The same family of formulations as the XBeach stationary mode is added to the momentum equation of the shallow-water flow. Checked against Bowen's setup and the alongshore momentum balance (test/wfcurrent) |
| [Change of waves by currents (Doppler shift, refraction by currents, blocking)](users_guide/wavefield.md#change-of-waves-by-currents-f_wf_current) | Partial: the Doppler-shifted dispersion relation and the wave action balance per directional bin, and blocking (no reflection at the blocking point) | XBeach (wci), SWAN, HISWA, Delft3D-WAVE | Rivers, tidal currents, tsunamis and longshore currents act directly on the waves, coupled both ways. A river-mouth jet blocks the waves (test/wfdoppler) |
| [Wave-driven sediment transport (stirring, longshore transport, beach erosion and recovery)](users_guide/wavefield.md#action-on-sediment-f_wfsed) | Partial: stirring by the wave–current shear stress and transport by the mean flow and wave asymmetry. Swash-zone transport by empirical formulas (f_wfswash) | XBeach, Delft3D (FLOW+WAVE+MOR), MIKE 21 ST, CMS | Adds wave-driven longshore and cross-shore transport to the same run as the sediment supply from catchments and rivers. The longshore transport on a straight coast is of the same order as CERC (test/wfsed) |
| [Wave-driven longshore transport (shoreline smoothing, spits, arcuate deltas)](users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave) | Partial: no wave propagation, a CERC-type estimate in the shoreline band (fn_wave; offshore H0, T and direction as inputs) | Delft3D-MOR+WAVE (SWAN), XBeach, CEM (one-line shoreline model) | Running the CERC rule of one-line shoreline models on top of 2-D landform change is the distinctive point (the wave case of examples/delta). Wave propagation is handled by the coastal wave field in the rows above |
| [Long-term landform evolution](users_guide/geomorph.md#long-term-landform-evolution-f_wthr--f_uplift) | Yes: weathering, uplift, periodic forcing, limestone dissolution (chemical denudation plus a sink-inflow term for dolines) | CAESAR-Lisflood, Landlab, Badlands, FastScape | On a par with CAESAR-Lisflood among hydraulics-driven models; the others are process-law LEMs. Dissolution is a first-order estimate in the same run as karst hydrology; cave-network geometry is out of scope |
| [Bedrock incision in mountain streams and soil supply from the slopes](users_guide/geomorph.md#bedrock-incision-by-flowing-water-f_rockinc) | Yes: plucking (excess shear) and abrasion by gravel, cover by the mobile layer, depth-dependent creep, rock erosion by debris flows. The gravel has one size | Landlab (SPACE and others), research models (Sklar & Dietrich 2004 and others) | Most LEMs use stream power and do not solve the flow. Tools and cover are coupled through the bed shear stress and the bedload capacity. The flow tends to gather into a single cell in channels a few cells wide (an open issue) |
| [Nesting (multi-level grids)](users_guide/nest.md) | Yes: static nesting (any depth, any integer ratio). The non-hydrostatic φ and additional fields (suspended sediment, water quality, subsurface storage, etc.) are exchanged too | Most tsunami models (COMCOT, JAGURS, GeoClaw and others), MIKE 21 Classic, ROMS, WRF | The open flood codes refine with unstructured or quadtree grids and have no nesting. Dispersive waves are coupled across the interface only by JAGURS, NEOWAVE, GeoClaw-Bouss and FUNWAVE (Sec. 3) |
| [Parallelization](users_guide/parallel.md) | Yes: OpenMP + MPI. Bit-reproducible regardless of rank count | TELEMAC, Delft3D (MPI; bit reproducibility not guaranteed), SFINCS (OpenMP + GPU/OpenACC) | Deterministic reductions are the differentiator |
| [Restart exactness](users_guide/restart.md) | Yes: module-private save contract | Commercial codes generally support it | Few open codes enforce it thoroughly. The combinations that do not match, such as some non-hydrostatic histories, are listed in the chapter |

Each process name links to its chapter or section of the user's guide. The table gives only the key points; the
formulations, verification and implementation dates are in those chapters and in the corresponding sections of
developer.md, the notes on positioning are in Sec. 3, and the sources are in Sec. 4.

## 3. Positioning observations

This section places ENCflow in three steps: the overall position (3.1), contrasts with individual models (3.2), and
the form of provision and use (3.3). Each item opens with a bold heading and a one-sentence conclusion, followed by
the supporting points as bullets. The overview of each model is in the table of Sec. 1, the comparison by process in
the table of Sec. 2, and the references in Sec. 4.

### 3.1 Overall position

- **Between hydrology-leaning and hydraulics-leaning models (the middle band)**: ENCflow enters, free and open, the
  middle band of stacking all catchment processes at flood-hydraulics accuracy. This band has traditionally been
  occupied by the commercial MIKE and TUFLOW.
  - Open integrated hydrology models: in the free, open-code class, the only ones that carry 2D hydraulics, catchment
    hydrology, structures, sediment, water quality and multi-layer groundwater in a single code are effectively GSSHA
    and SHETRAN. Both, however, lean toward hydrology: their hydraulics are diffusive-wave with simplified channels.
  - Open hydraulic models: conversely, the open models strong in hydraulics (TELEMAC, Delft3D FM, LISFLOOD-FP) are
    thin on catchment hydrology. They are thin on structure operation too, except for Delft3D FM, which has a dedicated
    module (D-Real Time Control).
  - ENCflow: it stacks catchment hydrology, structures, sediment, water quality and groundwater on dynamic-wave 2D
    hydraulics, and adds driftwood and building destruction and debris (Sec. 2) in the same time evolution. No example
    of this combination is found, open or commercial. In damage assessment, post-processing from inundation depth to
    damage ratio is the practical standard.
  - Hydraulics compared with other models: the example
    [ea_2d_benchmark](../../examples/ea_2d_benchmark/en/README.md) runs the ten cases of the UK Environment Agency's benchmark
    of 2D flood models and compares them with the range of the results of the 6 to 13 models that took part. The levels of the
    floods on a flat floodplain and in a valley lie inside the range. The discharge through a narrow gate, in contrast, is 1.15
    times the measured one and lies above the range (with the non-default setting `f_opening_dynamic = 4`, it is 1.08 times and
    lies inside).
- **A gateway across disciplines (screening)**: ENCflow is a gateway to specialist models, not a replacement for them.
  This is a third axis, apart from "is it more precise than each field's specialist model?" and from the breadth of
  processes in the feature table (Sec. 2).
  - Barrier to trying: neighbouring-field processes can be added one at a time while keeping the same grid, the same
    input and the same way of running. The barrier to running a *first* computation outside one's own field is one
    step lower than with the conventional practice of learning and combining separate software systems. For example, a
    river researcher can try groundwater, a flood researcher sediment, snowmelt or water quality, and a tsunami
    researcher driftwood or building destruction and debris, starting from one added configuration file.
  - Use: estimate with a simple model whether a process matters, and move to a specialist model once you know it does
    (screening). In education, processes can be learned as accumulating on the same state. In AI-agent operation
    (3.3), the uniform structure lets a machine guide the entry into an unfamiliar process. The purpose is codified at
    the head of policy.md.
  - Limit: this does not mean "correct results without expertise". What is lowered is the barrier to trying, not the
    expertise barrier, and user-facing wording keeps to this line.
- **Other routes to integration (ParFlow, CSDMS)**: two other routes also handle many processes together,
  physics-first integrated hydrology and coupling frameworks that connect existing models. ENCflow coexists with both,
  and joins the coupling frameworks as a component.
  - Physics-first integrated hydrology (ParFlow): the representative open model that tightly couples 3D variably
    saturated Richards flow with land-surface processes (CLM). It is superior in physical fidelity, but it is premised
    on HPC and a dependency stack (Hypre, HDF5, ...), and has no sediment or volcanic processes. Its structures go as
    far as reservoirs with a prescribed release, and its water quality as far as the advection of substances (with
    adsorption and first-order decay, without diffusion). ENCflow takes the approximate route with an abstracted
    vertical (policy 5 in policy.md) and coexists through its laptop-first accessibility and its breadth of processes.
    The exception is Tani's VZ runoff model, which deals with the response of vertical unsaturated infiltration itself:
    it solves the Richards equation on a few shared reference columns, with no vertical grid per cell (developer.md
    Sec. 87).
  - Coupling frameworks (CSDMS: BMI, pymt, Landlab): the community route of connecting existing specialist models
    through a standard interface. Each field's specialist model can be used as-is, while aligning grids, time steps
    and I/O, and wiring the models together, remain the user's work. ENCflow integrates in a single code and a single
    time evolution, so processes can be added without coupling work, at the price of keeping each process at the
    screening level. The two routes are complementary.
  - Connection through BMI: ENCflow itself behaves as a BMI 2.0 component (it passes bmi-tester; see bmi/). The
    integrated process chain can be offered as a single component to CSDMS-side coupling (Landlab, pymt, GLOFRIM-style
    chains). The shared library for Python is serial only, though, and there is no example coupled with Landlab and no
    pymt component yet. In-house integration and coupling frameworks are not either-or: the former can serve as a
    building block of the latter (history and plans in docs/bmi_plan.md).

### 3.2 Contrasts with individual models

- **SFINCS (the open model closest in distribution form)**: SFINCS solves coastal lowlands widely and fast, ENCflow
  solves many processes from the mountains to the coast, and the two divide the ground accordingly.
  - In common: free, open code, Fortran, a raster grid and simple input and output make its distribution form the
    closest. Both also aim at "compound flooding", handling storm surge, waves, rainfall, rivers and structures in the
    same computation.
  - SFINCS: a reduced-complexity model that puts speed first. It computes coastal lowlands fast with subgrid
    topography, a quadtree grid and GPUs. It began with the local inertia equations without the advection term; since
    the 2024 release (v2.1.1) the advection term is on by default, and a setting switches it off. It is used for
    global-scale compound-flood assessment. Its catchment hydrology stops at rain-on-grid and infiltration, and it has
    no groundwater, sediment, water quality or volcanic processes.
  - ENCflow: it puts everything from catchment hydrology to sediment and landform change in the same computation, and
    reaches the steep channels of mountain catchments with the dynamic wave, advection term included. On steep real
    terrain, a computation without the advection term depends strongly on the channel roughness and on resolution, and
    with some roughness the flood wave turns into a bore (examples/chichibu_flood).
  - Not in ENCflow: the quadtree grid, subgrid topography and GPUs. Local refinement is done by static nesting
    (Sec. 2), keeping to the orthogonal raster grid of the policy (policy 2 in policy.md).
  - Primer: the basics of how the dynamic wave, local inertia, the diffusion wave and the kinematic wave differ are in
    [The shallow water equations and the dynamic, diffusion and kinematic waves](users_guide/shallow_water.md).
- **DeltaRCM (river-mouth deltas)**: the reduced-complexity DeltaRCM suits regime exploration and many-realisation
  statistics; ENCflow suits problems where the flow dynamics matter.
  - In common: both produce the regimes of river-mouth deltas (bifurcation at the mouth bar, channel switching,
    growth of lobes in different directions).
  - DeltaRCM: a reduced-complexity model that routes water by random walks and places sand and mud by rules. It suits
    the exploration of regimes and long-term statistics.
  - ENCflow: it produces the same regimes from the shallow-water equations and transport formulae
    (docs/delta_plan.md), with the symmetry breaking carried by the instability of the bifurcation instead of random
    numbers. Its content has three layers: the share of mechanistic content is clearly larger for the flow, the
    sediment uses empirical formulae at the same level as other physics-based 2D models (Delft3D, CAESAR-Lisflood),
    and the fixation is phenomenological. The advantage lies where the flow dynamics matter (backwater, jets, coupling
    with discharge variation and other processes) and where coefficients must be transferable.
  - Limit: the cost is orders of magnitude higher (grid spacing 5 m, 4000 h of morphological time: 1.5–3.5 hours
    on 4 threads; examples/delta). In DeltaRCM the shoreline becomes more ragged, and elongated
    channels extend, the more mud there is. In examples/delta adding mud makes the edge under water more ragged, but
    the rugosity of the land does not change and no elongated channels appear (nor in a reference run
    where hardened banks are hardly eroded, which becomes a fan cut by many narrow channels).
- **OpenLISEM and RSR (rainfall runoff and mass flows side by side)**: few models solve rainfall runoff and mass flows
  in one run; besides ENCflow, practically only OpenLISEM (Hazard edition) does.
  - ENCflow: in the post-ashfall rain-triggered mudflow (examples/ashfall_lahar), the runoff computation drives the
    erosion, and the erosion changes the nature of the flow (concentration, resistance). This chain only starts
    without a specified source when the runoff model and the mass-flow model share one grid and one time loop.
  - Other models: across open and commercial codes, the rest except OpenLISEM take one side as input (the post-ashfall
    rain-triggered mudflow row of Sec. 2).
  - RSR: at the basin scale, it handles everything from rainfall runoff through landslides and debris flows to the
    channel transport of sediment and driftwood in one computation, but it carries the sediment with the hydraulics
    computed by RRI.
- **SaltMod and SahysMod (salt accumulation)**: SaltMod suits long-term trends from little input; ENCflow suits the
  terrain, the layout of drains and the relation to floods and storm surges.
  - In common: both follow the water and salt balances of irrigated land for decades: irrigation water brings the
    salt, evapotranspiration removes water only, and drainage carries the salt out.
  - SaltMod: it follows the balances through the inflows and outflows of seasonal reservoirs (surface, root zone,
    transition zone, aquifer) and solves no flow equation (structure in Sec. 4). It limits the input to the terms of
    the balances and aims at long-term trends including drains, wells and the farmers' responses.
  - ENCflow: it computes the same balance for decades on a grid that solves the lateral groundwater flow and the
    surface flow, using time compression
    ([Time management](users_guide/time.md#time-compression-long-term-water-and-salt-balances);
    examples/irrigation_salt). It gives areal distributions, such as the soil salt against the distance from a drain.
    The shrinking of a lake without an outlet, the precipitation of its salt and its dissolution when the level
    recovers (examples/terminal_lake) are handled by the same mechanism.
  - Limit: the shallow root zone and the deep groundwater are not separated, so the gathering of salt near the surface
    cannot be represented, and there is no response of crops or farmers.
- **Nesting (multi-level grids)**: what is original in ENCflow is that it refines locally with static nesting while
  keeping raster purity, and exchanges not only the shallow-water h and u but also suspended sediment, water quality,
  driftwood, debris, salt water and subsurface storage through the same bands and replacement.
  - Tsunami models: nested grids are standard equipment (COMCOT, TUNAMI, MOST, JAGURS, NEOWAVE, the AMR of GeoClaw).
    Coupling dispersive waves (non-hydrostatic, Boussinesq) across the interface is limited to JAGURS, NEOWAVE,
    GeoClaw-Bouss and FUNWAVE-TVD (references and coupling methods in Sec. 4). ENCflow joins this minority by making
    the child's band known cells of the parent's φ (NEOWAVE type). A 1:1 self-nest reproduces the parent in the
    child's interior bit for bit when hydrostatic, and to within the order of 1e-13 m when non-hydrostatic
    (test/nest_identity).
  - Flood and river models: the open codes refine locally with unstructured, quadtree or non-uniform grids (TELEMAC,
    Delft3D FM, HEC-RAS, TUFLOW HPC Quadtree, LISFLOOD-FP 8.1) and therefore have no nesting. In the structured-grid
    generation, MIKE 21 Classic (Multiple Grids), TUFLOW Classic (M2D) and Delft3D 4 (domain decomposition) supported
    nested and multi-domain grids; all their successors moved to unstructured grids.
  - Ocean and atmospheric models: nesting is standard in ROMS-AGRIF/CROCO and WRF, and ENCflow's Flather radiation and
    reflux are of that lineage.
  - Catchment hydrology and groundwater: no example, open or commercial, nests these. The integrated hydrology models
    MIKE SHE, GSSHA and ParFlow are single-grid.

### 3.3 Form of provision and use

- **Reproducibility**: bit reproducibility for any rank count, restart exactness, and the discipline of verifying
  results at ULP=0 (bit-for-bit identity) are explicitly guaranteed by almost no product, commercial ones included.
  They make a strong research reproducibility claim (the parallelization and restart-exactness rows of Sec. 2).
  This means that the same result can be obtained again, not that it agrees with reality: how far the results agree
  with theory, experiments and field observations is listed in [Verification and validation](validation.md).
- **Portability (no external libraries)**: ENCflow uses no external libraries (only the standard MPI and OpenMP
  specifications), is written in Fortran only, and implements GeoTIFF and inflate (decompression) in-house; this
  portability has no parallel elsewhere.
  - Other models: TELEMAC needs METIS etc., Delft3D has many dependencies, and ANUGA presumes a Python stack.
  - ENCflow: a single source runs from educational use on a laptop to vector machines and supercomputers. This reach
    contrasts with TUFLOW's demo limits and the commercial GUI-first products.
- **Ease of adoption (self-teachability)**: user-facing groundwork is bundled, and in the comparison of adoption cost
  ENCflow ranks high among the open models.
  - Getting started: a Colab notebook lets you try ENCflow in the browser with no installation, and a guide for
    Windows users new to Unix covers WSL. Building needs only a Fortran compiler and make, and on a slow line you can
    fetch the program and the documents first (partial checkout with get.sh).
  - Documents: a user's guide that explains every feature chapter by chapter, a full parameter index, and annotated
    namelist samples for every feature (examples/List_samples).
  - Tutorials: hands-on tutorials are bundled. The minimal example wave teaches running and configuring; the
    real-terrain chichibu goes from preparing real data (depression filling and conditioning the bed elevation)
    through measurement, interception and infiltration, and the boundary condition at the catchment outlet, to 3D
    visualization with ParaView. The example examples/chichibu_flood continues on the same catchment and reads how
    the flood changes when the settings change. The bmi tutorial drives ENCflow from Python through BMI, for coupling
    with other programs.
  - Pre- and post-processing: utilities are bundled in utils/ (depression removal rmdepress_river, catchment
    delineation calc_catchmentarea, land use to mask lu2mask, VTK conversion out2vtk, and more).
  - Language: user-facing documentation has a full Japanese-English mirror (docs/en/, the en/ of tutorials, test and
    examples, and more). The only part not readable in English is the developer documentation (developer.md etc.); the
    basic policy, policy.md, has an English mirror.
- **AI-agent orientation**: ENCflow is set up so that AI agents can operate it and verify their own work.
  - Groundwork: the settings and the default input and output are text (GeoTIFF and bil can also be chosen), with no
    GUI dependency. A documentation system lets "phenomenon -> features -> parameters" be looked up mechanically
    (use-case gallery, full parameter index, annotated samples), and the repository bundles groundwork for agents (the
    CLAUDE.md conventions, the /make-case standard procedure, and the user-facing docs/ai_guide.md in Japanese and
    English). Bit reproducibility and the regression baselines are also the foundation that lets an agent verify its
    own work in a loop.
  - Demonstration: much of the development and verification of ENCflow itself is carried out in collaboration with AI
    agents.
  - Other models: GUI-first and closed-source products are structurally hard for agents to operate. Among the open
    models, no example of repository-level agent groundwork is found so far; the gap may narrow as other models catch
    up.

## 4. Sources and notes

The sources for Secs. 1–3 (with check dates), key references, and the notes taken out of the tables and Sec. 3.

Key references (for some of the models): SFINCS, Leijnse et al. (2021); Delft3D 4, Lesser et al. (2004);
OpenLISEM (Hazard edition), Bout et al. (2018); MOST, Titov & Synolakis (1998); XBeach, Roelvink et al.
(2009); SWAN, Booij et al. (1999); HISWA, Holthuijsen et al. (1989); SnapWave, Roelvink et al. (2025);
HYDRUS-1D, Šimůnek et al. (2013); DeltaRCM, Liang et al. (2015); CEM, Ashton et al. (2001) and Ashton &
Murray (2006); ROMS, Shchepetkin & McWilliams (2005).

Sources (confirmed 2026-08-10):
[RRI](https://www.pwri.go.jp/icharm/research/rri/index.html) /
[RRI terms of use](http://www.icharm.pwri.go.jp/research/rri/rri_contract_e.html) /
[BASEMENT](https://basement.ethz.ch/about.html)
([v3 paper](https://arxiv.org/pdf/2102.12862)) /
[Iber](https://iberaula.es/space/54/downloads) /
[GSSHA](https://en.wikipedia.org/wiki/GSSHA) /
[Delft3D FM](https://oss.deltares.nl/web/delft3dfm) /
[TUFLOW Licensing](https://wiki.tuflow.com/index.php?title=TUFLOW_Licensing) /
[CAESAR-Lisflood](https://sourceforge.net/projects/caesar-lisflood/) /
[Morpho2DH](https://i-ric.org/en/solvers/morpho2dh/) (checked
2026-08-16; no public source of the solver itself could be confirmed
= binary distribution via iRIC) /
[ParFlow](https://github.com/parflow/parflow) (checked 2026-08-26; reservoirs and the advection of substances checked
2027-01-02 in the manual, the [list of settings](https://parflow.readthedocs.io/en/latest/keys.html) and the
[equations](https://parflow.readthedocs.io/en/latest/models.html)) /
[r.avaflow v1 paper](https://gmd.copernicus.org/articles/10/553/2017/),
[v4 paper](https://gmd.copernicus.org/articles/18/9879/2025/)
(checked 2026-08-26) /
[CSDMS paper](https://gmd.copernicus.org/articles/15/1413/2022/)
(checked 2026-08-26).
The rows of the table in Sec. 1 after GeoClaw (COMCOT to PISM, except the 2026-10-29 additions
below) were added on 2026-10-06 so that every model named in Sec. 2
appears here; their distribution forms are from general knowledge and
should be confirmed on each official site before citing.

Nesting sources (confirmed 2026-10-10):
[Dispersive, nested and parallel JAGURS (PAGEOPH 2015)](https://link.springer.com/doi/10.1007/s00024-015-1049-2) /
[Non-hydrostatic nesting in NEOWAVE (Yamazaki et al., IJNMF 2011)](https://doi.org/10.1002/fld.2485) /
[Implicit AMR of GeoClaw-Bouss (Berger & LeVeque, SISC 2024)](https://faculty.washington.edu/rjl/pubs/mjb-rjl-implicit-2023/index.html) /
[Multi-grid nesting of FUNWAVE-TVD (GMD 2022)](https://gmd.copernicus.org/articles/15/5441/2022/) /
[Nested Boussinesq (Zhou et al., NHESS 2011)](https://nhess.copernicus.org/articles/11/2677/2011/) /
[TUFLOW Multiple 2D Domains (Classic M2D and HPC Quadtree)](https://docs.tuflow.com/classic-hpc/manual/2026.0/TwoD2DLinking-2.html) /
[HEC-RAS 2D (no nesting; refinement regions)](https://therassolution.kleinschmidtgroup.com/the-ras-solution-forum/topic/reduce-grid-size-at-area-of-interest) /
[Refinement by domain decomposition in Delft3D 4 (DDM29)](https://www.ddm.org/DD29/proceedings/ID104_pages.pdf) /
[Multiple Grids of MIKE 21 Classic](https://en.wikipedia.org/wiki/MIKE_21) /
[Two-way nesting of ROMS-AGRIF (Debreu et al., Ocean Modelling 2012)](https://memsic.ccsd.cnrs.fr/UNIV-GRENOBLE1/hal-00690731).
The coupling methods of COMCOT, TUNAMI-N2 and MOST are in docs/nesting_plan.md
§2.1 (in Japanese; COMCOT was checked against its source, and the details of the TUNAMI-N2 coupling are
unconfirmed).

The references and coupling methods of the four models that couple dispersive waves across the interface (nesting in
Sec. 3.2): JAGURS is Baba et al. (2015). NEOWAVE is Yamazaki et al. (2011), with a Dirichlet condition on the
non-hydrostatic pressure. GeoClaw-Bouss is Berger & LeVeque (2024), solving the SGN equations under AMR with the
elliptic equation solved implicitly level by level. FUNWAVE-TVD is Choi et al. (2022), coupled two-way.

SFINCS sources: [SFINCS documentation](https://sfincs.readthedocs.io/en/latest/) (the edition of v2.5.0; checked
2027-01-02). The default of the advection term and the infiltration methods are from the
[list of settings](https://sfincs.readthedocs.io/en/latest/parameters.html), the structures from the
[chapter on structures](https://sfincs.readthedocs.io/en/latest/input_structures.html), and the release numbers from the
[release notes](https://sfincs.readthedocs.io/en/latest/developments.html). The use in global-scale assessment is from
knowledge of Leijnse et al. 2021 (Coastal Engineering) and van Ormondt et al. 2025 (GMD); confirm before citing. The
source code is at [GitHub Deltares/SFINCS](https://github.com/Deltares/SFINCS) (the code itself was not checked).

Source for structure operation in Delft3D FM (checked 2027-01-02): the product page of
[D-Real Time Control](https://www.deltares.nl/en/software-and-data/products/delft3d-fm-suite/modules/d-real-time-control).
The hydrology module [D-Hydrology](https://www.deltares.nl/en/software-and-data/products/delft3d-fm-suite/modules/d-hydrology)
is not counted, because its product page says that it is not yet available.

Additions of 2026-10-29 (so that every model named in Sec. 2 appears here): the rows of
Delft3D 4, MOST, XBeach, SWAN, HISWA, SnapWave, CMS, ADCIRC, HYDRUS-1D, DeltaRCM, CEM,
ROMS and WRF, and Nays2DH in the iRIC row. The distribution forms come from web searches
on that day (the network policy of the working environment did not allow reading the
sites themselves, so they were checked against the summaries in the search results;
confirm before citing):
[SWAN license](https://swanmodel.sourceforge.io/support/license.htm) /
[XBeach (CSDMS)](https://csdms.colorado.edu/wiki/Model:XBeach) /
[HYDRUS (Wikipedia)](https://en.wikipedia.org/wiki/Hydrus_%28software%29),
[2009 source (HydroShare)](https://www.hydroshare.org/resource/d24921ba081d431e80685bf177a0840f/) /
[pyDeltaRCM (JOSS 2021)](https://doi.org/10.21105/joss.03398) /
[CEM (CSDMS)](https://csdms.colorado.edu/wiki/Model:CEM),
[conda-forge entry](https://github.com/conda-forge/cem-feedstock) /
[CMS terms](https://cirpwiki.info/wiki/CMS_License) /
[ADCIRC source](https://wiki.adcirc.org/Source_code) /
[SnapWave (GMD 2025)](https://gmd.copernicus.org/articles/18/9469/2025/) /
[ComMIT and MOST disclaimer and redistribution terms](https://nctr.pmel.noaa.gov/license-disclaimer.html) /
[ROMS license](https://www.myroms.org/projects/src/wiki/License_ROMS) /
[WRF (GitHub)](https://github.com/wrf-model/WRF).
Of the licenses, GPLv3 for Delft3D 4, LGPL for XBeach, MIT for CEM and pyDeltaRCM, public
domain for HYDRUS-1D and CeCILL-C for CROCO come from secondary information (an HPC
facility's guide, the CSDMS, conda and PyPI entries, Wikipedia, the headers of the
sources); the license of SnapWave and the current distribution of HISWA could not be
confirmed. Research models in Sec. 2 (methods presented in papers, such as Asahi et
al. 2013 and Sklar & Dietrich 2004) and generic methods (post-processing with damage
functions, DEM/particle tracking of debris) are not distributed software and are not
listed in the table of Sec. 1.

Source of the row on drifting objects (checked 2026-12-27): the introduction of the models and the literature review in
[Takabatake et al. (2021)](https://doi.org/10.20965/jdr.2021.p1030), which compared four computational models of tsunami debris. It states
that STOC-DM is available as a part of T-STOC (the terms of the distributor have not been confirmed). Of the four models compared, only one
was run with the force by which the objects push back on the flow.

Sources of the row on where drifting objects go (checked 2026-12-30): the contents, the developer and the license of OpenDrift are from
[Dagestad et al. (2018)](https://doi.org/10.5194/gmd-11-1405-2018). An example of obtaining probabilities by releasing ships many times on
a two-dimensional tsunami computation is
[Suga et al. (2012)](https://www.jstage.jst.go.jp/article/kaigan/68/2/68_I_251/_article/-char/ja/) (Kesennuma Bay, 6,776 runs).

Streambed exchange and thin cutoff walls in groundwater: the leakance form of the streambed exchange follows the RIV package of
MODFLOW, and the thin cutoff wall its HFB package (Hsieh & Freckleton 1993); both are given by a leakance (hydraulic conductivity ÷
thickness). HFB places walls layer by layer, so the height of a wall is represented by layers. The soil of ENCflow is a single
layer, so the height of a wall is given by the elevation of its crest.

RSR sources (checked 2026-11-21; "About RRI on iRIC" checked 2026-12-24):
["About RRI on iRIC" in the manual](https://v4-rri-doc.readthedocs.io/ja/en/01_introduction.html) /
[RSR chapter of the manual](https://v4-rri-doc.readthedocs.io/ja/en/02/06_rsr.html) /
[source and terms of use (GitHub iRICsolvers/v4_RRI)](https://github.com/iRICsolvers/v4_RRI).

How SaltMod and SahysMod are built: SaltMod follows the water and salt fluxes of four reservoirs at
one location (surface, root zone, transition zone, aquifer) season by season (one to four seasons a
year) over decades, and predicts the long-term trends of soil salinity, water-table depth and drain
discharge. SahysMod is the spatial version that couples it with a groundwater model on a network of
polygons (SGMP), solving the groundwater exchange between polygons. Both handle drains and wells and
the farmers' responses to waterlogging and salinity; neither solves surface flow.

SaltMod and SahysMod sources (checked 2026-11-28; the pages themselves could not be read from
the working environment, so this was checked from web-search result summaries; verify before
citing):
[SaltMod (waterlog.info)](https://www.waterlog.info/saltmod.htm) /
[SahysMod (waterlog.info)](https://www.waterlog.info/sahysmod.htm) /
[SaltMod (Wikipedia)](https://en.wikipedia.org/wiki/SaltMod),
[SahysMod (Wikipedia)](https://en.wikipedia.org/wiki/SahysMod) /
[SALTMOD (an ILRI document in the Wageningen University repository)](https://edepot.wur.nl/81683).
The free distribution is from the distributor's own description; the licence category (proprietary
freeware) and the four reservoirs are from Wikipedia. The program was first written in Fortran
(Oosterbaan and de Lima, ILRI, 1990) and later became a Windows program. No published source code
could be confirmed.
