# Glossary

> English mirror of docs/glossary.md. The Japanese file is the master copy.

[User's guide index](users_guide.md) | [Index of all parameters](users_guide/params_index.md) | [Verification and validation](validation.md)

This page lists the words used in the ENCflow documents, field by field, with a short explanation of each. The Japanese column gives the word
used in the Japanese documents, so the page also serves as a Japanese–English word list.

- The column **Meaning** gives a short paraphrase for first-time readers. The exact definition, the equations and the sources are behind the link
  in the column **Page**.
- In the column **Other names**, "also:" gives words for the same thing that you may meet in the literature or in other documents. "avoid:" gives
  words that the ENCflow documents do not use.
- Names of settings (`f_*`, `fn_*` and so on) are in the [index of all parameters](users_guide/params_index.md). Words about computers, such as
  terminal and directory, are in the [mini glossary of the guide for Windows](windows.md#appendix-mini-glossary).

The quickest way to find a word is the search of your browser or editor (Ctrl + F).

**Contents**

1. [The grid and how the computation proceeds](#1-the-grid-and-how-the-computation-proceeds)
2. [Flow in rivers and floods](#2-flow-in-rivers-and-floods)
3. [Rainfall-runoff and groundwater](#3-rainfall-runoff-and-groundwater)
4. [River form, levees, structures and urban areas](#4-river-form-levees-structures-and-urban-areas)
5. [Sediment and landform change](#5-sediment-and-landform-change)
6. [Coasts and waves](#6-coasts-and-waves)
7. [Water quality and salt water](#7-water-quality-and-salt-water)
8. [Snow and ice, volcanoes, vegetation and floating objects](#8-snow-and-ice-volcanoes-vegetation-and-floating-objects)
9. [Checking a model](#9-checking-a-model)
10. [Input, output and parallel computation](#10-input-output-and-parallel-computation)
11. [For writers of documents](#11-for-writers-of-documents)

<a id="grid"></a>

## 1. The grid and how the computation proceeds

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| cell | セル | One of the small pieces into which the land or the water surface is divided for the computation. Each cell holds one value of the depth, the ground elevation and so on | [Courant number](users_guide/courant.md#grid-and-time) | |
| grid | 格子 | All the cells together, laid out side by side in rows and columns | [Courant number](users_guide/courant.md#grid-and-time) | also: mesh |
| grid spacing | 格子幅 | The length of the side of a cell (m); `dx`, `dy`. A smaller value represents finer terrain and flow but takes more computing time | [Courant number](users_guide/courant.md#accuracy) | also: cell size, grid size, cell width |
| resolve | 解像する | To represent a shape or a flow with several cells. A "resolved levee" is a levee raised in the terrain over a width of several cells | [Bars, banks and levees](users_guide/river_banks.md#encflow) | |
| sub-grid | サブグリッド | Representing a shape finer than a cell by values held by the cell, such as a channel width or a coefficient of the cross-section | [Channels](users_guide/channel.md#subgrid-channel-width) | |
| edge | エッジ | The line that connects the centres of two neighbouring cells. Velocity and discharge are computed for every edge | [ENC grid](users_guide/encgrid.md#2-geometry-of-the-enc-grid) | also: link |
| passage width | 通過幅 | The width of the flow through one edge. On the ENC grid, three edges share one side of a cell | [Passage width](users_guide/passage_width.md#summary) | |
| 4-neighbourhood, 8-neighbourhood | 4 近傍、8 近傍 | Whether the neighbours of a cell are the 4 cells that share a side, or the 8 cells that include those touching at a corner | [Eight and four neighbours](users_guide/connectivity.md#terms) | |
| ENC grid | ENC 格子 | The grid scheme of ENCflow (our own; Eight-Neighbour Connected). It exchanges water also with the cells that touch at a corner | [Eight and four neighbours](users_guide/connectivity.md#enc) | |
| STG grid | STG 格子 | The widely used grid scheme that exchanges water only with the cells that share a side. Kept for comparison | [ENC grid](users_guide/encgrid.md#9-stg-grid-legacy) | also: staggered grid |
| spurious depression | 疑似窪地 | A hollow that does not exist in reality, which a 4-neighbour computation creates in an oblique valley | [Eight and four neighbours](users_guide/connectivity.md#pits) | |
| depression, depression filling | 窪地、窪地充填 | A place lower than its surroundings, from which water cannot flow out, and filling it with water at the start | [Initial conditions](users_guide/initial.md#depression-filling-and-initial-channel-depth) | |
| ground elevation | 地盤高 | The height of the ground or of the river bed (m); `z` | [Geographic information](users_guide/geoinfo.md#topography-ground-elevation) | also: bed elevation (in a river) |
| DEM | DEM | Digital elevation model: data that give the height of the ground as numbers on a grid | [Geographic information](users_guide/geoinfo.md#topography-ground-elevation) | also: elevation data |
| mask | マスク | A map of 0 and 1 for every cell that marks the computed area, the sea, the river and so on | [Geographic information](users_guide/geoinfo.md#domain-mask-restricting-the-computed-area) | |
| channel mask, sea mask | 河道マスク、海域マスク | The masks that mark which cells are river and which are sea | [Geographic information](users_guide/geoinfo.md#sea-mask-and-channel-mask) | |
| initial condition | 初期条件 | The values of the depth, the water level, the wetness of the soil and so on at the start of the computation | [Initial conditions](users_guide/initial.md#how-depth--water-level-is-given-f_htype) | |
| boundary condition | 境界条件 | A rule that gives the inflow, the outflow or the water level at the edge of the computed area or at chosen places inside it | [Boundary conditions](users_guide/boundary.md#differences-among-the-three-cell-conditions) | |
| free outflow | 自由流出 | The boundary condition that lets water simply leave through the edge of the computed area | [Boundary conditions](users_guide/boundary.md#edge-boundaries-list_bound_edge) | |
| radiation boundary | 放射境界 | The boundary condition that lets waves pass out without being reflected | [Boundary conditions](users_guide/boundary.md#edge-boundaries-list_bound_edge) | |
| periodic boundary | 周期境界 | The boundary condition that joins two opposite edges, so that what leaves through one comes in through the other | [Boundary conditions](users_guide/boundary.md#periodic-boundary-f_bc_n--f_bc_s--4) | |
| out of the system | 系外 | Outside what is computed. Water that has left the system does not come back | [Boundary conditions](users_guide/boundary.md#output-and-monitoring) | |
| forcing | 外力 | What is given to the computation from outside: rain, air temperature, tide level and so on | [Rainfall and meteorology](users_guide/forcing.md#what-it-can-and-cannot-do) | also: external force |
| time step | 時間刻み | The amount of time by which the computation advances in one step (s); `dt` | [Courant number](users_guide/courant.md#grid-and-time) | |
| Courant number | クーラン数 | The number of cells that the flow or a wave crosses in one time step | [Courant number](users_guide/courant.md#courant-number) | also: CFL number |
| explicit method, implicit method | 陽解法、陰解法 | A method that finds the values of the next time from the present values alone, and one that solves simultaneous equations for the values of the next time | [Courant number](users_guide/courant.md#explicit-implicit) | |
| iterative method | 反復法 | A method that solves simultaneous equations by improving a trial answer little by little, and stops when the mismatch (the residual) is smaller than a chosen size | [Non-hydrostatic correction](users_guide/nonhydrostatic.md#solver-and-iteration-counts) | |
| conjugate gradient method, BiCGStab method | 共役勾配法、BiCGStab 法 | Iterative methods widely used for large systems of equations: the conjugate gradient method when the matrix is symmetric, BiCGStab when it is not | [Non-hydrostatic correction](users_guide/nonhydrostatic.md#solver-and-iteration-counts) | also: CG (conjugate gradient method) |
| condition number | 条件数 | A number that tells how hard a system of equations is to solve. For a symmetric matrix it is the ratio of the largest to the smallest eigenvalue; the larger it is, the more iterations are needed | [Non-hydrostatic correction](users_guide/nonhydrostatic.md#solver-and-iteration-counts) | |
| diagonal preconditioning | 対角の前処理 | Dividing each row of the equations by its diagonal coefficient, so that the iteration ends sooner | [Non-hydrostatic correction](users_guide/nonhydrostatic.md#solver-and-iteration-counts) | also: Jacobi preconditioning |
| sub-cycling | サブサイクル | Advancing only the processes that need a finer time step in several smaller steps inside one time step | [Courant number](users_guide/courant.md#other-limits) | |
| adaptive Runge-Kutta | 適応的ルンゲクッタ | A method that recomputes in several stages, within the same time step, only where the discharge has changed abruptly. Not used by default | [ENC grid](users_guide/encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme) | |
| process | 過程 | Each of the parts that make up a phenomenon, such as rain, groundwater and surface flow. In ENCflow you choose only the processes you need | [Overview](users_guide/overview.md#coupling) | |
| compound phenomenon | 複合現象 | What happens when several processes influence each other: for example, heavy rain brings down a slope, the soil blocks a river, and the blockage later fails and causes a flood | [Overview](users_guide/overview.md#coupling) | |
| state | 状態 | The set of quantities that change as the computation proceeds: water depth, velocity, ground elevation, water in the ground and so on | [Overview](users_guide/overview.md#encflow) | |
| coupling | 結合 | Linking the computations of processes so that they use each other's results | [Overview](users_guide/overview.md#coupling) | |
| operator splitting | 演算子分割 | A method that computes processes that occur at the same time one by one, in a fixed order, within one time step | [Overview](users_guide/overview.md#step) | |
| splitting error | 分割誤差 | The error that comes from computing in turn what happens at the same time. It becomes smaller with a shorter time step | [Overview](users_guide/overview.md#coupling) | |
| threshold depth | 移動限界水深 | The depth below which water is taken not to move; `dd`, 1 mm by default | [ENC grid](users_guide/encgrid.md#53-flux-and-wetdry-rules) | avoid: threshold depth of movement, movement threshold depth, moving-front depth limit |
| wetting and drying | 乾湿 | The change of a cell between having water and having none | [ENC grid](users_guide/encgrid.md#53-flux-and-wetdry-rules) | |
| upwind | 風上 | The side from which the flow comes. A scheme that takes the carried quantity from the cell on that side is called an upwind scheme | [Advection schemes](users_guide/advection.md#43-face-velocities-first-order-upwind-scheme-2-and-muscl-scheme-3) | also: upstream side |
| first-order upwind, limiter | 1 次風上、限定器 | The simplest upwind scheme, which uses the value of the cell as it is, and the device that keeps more accurate schemes from producing false ripples | [Advection and dispersion](users_guide/advection_dispersion.md#numerics) | |
| numerical diffusion | 数値拡散 | The smearing of peaks of concentration or velocity, faster than in reality, caused by the error of the numerical method | [Advection and dispersion](users_guide/advection_dispersion.md#numerics) | |
| numerical viscosity, artificial viscosity | 数値粘性、人工粘性 | The error of the numerical method evening out the momentum of the flow like a viscosity, and a viscosity put into the computation on purpose to hold down the ripples at the front of a bore or a shock wave | [ENC grid](users_guide/encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) | also: pseudo-viscosity (artificial viscosity) |
| water balance | 水収支 | The balance of the water that came in, went out and stayed. It is also used to check that the computation neither creates nor loses water | [Measurement](users_guide/record.md#summary-output) | |
| nesting | ネスティング | Placing a fine grid (child grid) inside a coarse grid (parent grid) and solving both at the same time | [Nesting](users_guide/nest.md#how-to-use) | |
| warm-up | ウォームアップ | A computation before the real one that lets the flow and the wetness of the soil settle | [Initial conditions](users_guide/initial.md#using-a-warmed-up-field-as-the-initial-condition) | also: spin-up |

<a id="flow"></a>

## 2. Flow in rivers and floods

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| shallow water flow | 浅水流 | Flow whose depth is small compared with its extent: rivers, floods, tsunamis, tides and so on | [Shallow water equations](users_guide/shallow_water.md#shallow) | |
| shallow water equations | 浅水方程式 | The pair of equations, averaged over the depth, for the amount of water and for its motion | [Shallow water equations](users_guide/shallow_water.md#equations) | also: Saint-Venant equations (one-dimensional form for rivers) |
| water depth, water level | 水深、水位 | The depth is measured from the ground to the water surface, the level from the datum of elevation (level = ground elevation + depth) | [Shallow water equations](users_guide/shallow_water.md#equations) | |
| inundation depth | 浸水深 | The height from the ground to the water surface where the land is flooded | [Waves and currents on the coast](users_guide/coastal_waves.md#a3-what-the-water-level-is-made-of) | also: flood depth |
| flooding, ponding | 氾濫、湛水 | Water spilling from a river or the sea and spreading over the land, and water standing on the ground | [Waves and currents on the coast](users_guide/coastal_waves.md#interaction) | |
| flood | 出水 | The rise of a river caused by rain and the like; also one such event | [Rainfall-runoff primer](users_guide/runoff_guide.md#reading-how-a-river-rises) | |
| discharge, discharge per unit width | 流量、単位幅流量 | The volume of water that flows per second (m³/s), and the same per metre of the width of the flow (m²/s) | [Shallow water equations](users_guide/shallow_water.md#equations) | |
| continuity equation | 連続式 | The equation stating that the change of the amount of water equals the inflow minus the outflow | [Shallow water equations](users_guide/shallow_water.md#equations) | |
| local term | 局所項 | The term for the change of the velocity at a place with time | [Shallow water equations](users_guide/shallow_water.md#terms) | |
| advection term | 移流項 | The term for the flow carrying its own momentum downstream | [Shallow water equations](users_guide/shallow_water.md#terms) | |
| pressure term, gravity term | 圧力項、重力項 | The term for the push caused by differences of the depth, and the term for the pull of gravity along the slope of the bed | [Shallow water equations](users_guide/shallow_water.md#terms) | |
| friction term | 摩擦項 | The term for the force by which the roughness of the bed slows the flow | [Shallow water equations](users_guide/shallow_water.md#terms) | |
| diffusion term, eddy viscosity | 拡散項、渦粘性 | The term for eddies evening out the momentum between fast and slow places, and the coefficient of its strength (m²/s) | [Diffusion term](users_guide/diffusion.md#1-equations-and-the-role-of-the-diffusion-term) | |
| dynamic wave, diffusion wave, kinematic wave | 力学波、拡散波、運動波 | The shallow water equations with all terms, without the acceleration terms, and with only gravity and friction in balance | [Shallow water equations](users_guide/shallow_water.md#wave-models) | also: diffusive wave |
| local inertia | 局所慣性 | The shallow water equations without the advection term only | [Shallow water equations](users_guide/shallow_water.md#wave-models) | also: local inertial equation |
| Froude number | フルード数 | The velocity divided by the speed of waves in shallow water (wave speed) | [Shallow water equations](users_guide/shallow_water.md#froude) | |
| subcritical flow, supercritical flow | 常流、射流 | Flow with a Froude number below 1, against which waves can travel upstream, and flow with one above 1, against which they cannot | [Shallow water equations](users_guide/shallow_water.md#froude) | |
| critical flow, critical depth | 限界流、限界水深 | Flow with a Froude number of 1, and its depth. They set the discharge over the top of a weir or a drop | [Overflow and free overfall](users_guide/overflow.md#11-critical-flow-sets-the-discharge) | |
| wave speed | 波速 | The speed at which a change of the water surface travels; $`\sqrt{gh}`$ in shallow water ($`h`$ is the depth) | [Courant number](users_guide/courant.md#wave-speed) | also: celerity |
| uniform flow, gradually varied flow, unsteady flow | 等流、不等流、不定流 | Flow that changes neither with time nor with place, flow that changes only with place, and flow that changes with time | [Shallow water equations](users_guide/shallow_water.md#a2-uniform-non-uniform-and-unsteady-flow) | |
| roughness coefficient | 粗度係数 | A coefficient for the roughness of the ground or the river bed; here, $`n`$ of the Manning formula. The larger it is, the slower the flow | [Geographic information](users_guide/geoinfo.md#roughness-manning-coefficient) | also: Manning coefficient |
| equivalent roughness | 等価粗度 | The roughness coefficient of a slope chosen so that the discharge agrees. It lumps together flow in small rills and the drag of grass | [Rainfall-runoff primer](users_guide/runoff_guide.md#physical) | |
| hydraulic radius | 径深 | The area of the cross-section of the flow divided by the length over which water touches the bed and the banks. In a wide river it is nearly the depth | [Shallow water equations](users_guide/shallow_water.md#a1-the-saint-venant-equations) | |
| backwater | 背水 | The rise of the upstream water level caused by a high level downstream | [Shallow water equations](users_guide/shallow_water.md#phenomena) | |
| bore | 段波 | An advancing front where the water level rises abruptly like a step | [Waves and currents on the coast](users_guide/coastal_waves.md#a4-bores-and-trains-of-waves) | |
| spike at the front of a bore | 段波の先頭の尖り | The depth of the first one to three cells of a bore being higher than the depth behind because of the error of the numerical method. It is not a real wave | [ENC grid](users_guide/encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) | also: overshoot |
| dam-break flow | ダム破壊の流れ | The flow when dammed water is suddenly released. It is often used to check computations | [Shallow water equations](users_guide/shallow_water.md#which-terms) | |
| hydraulic jump | 跳水 | The sudden rise of the surface, with strong turbulence, where supercritical flow turns into subcritical flow | [Shallow water equations](users_guide/shallow_water.md#froude) | |
| overflow, submerged overflow | 越流、潜り越流 | Flow over the top of a levee or a weir, and the case in which a high level downstream holds the overflow back | [Overflow and free overfall](users_guide/overflow.md#13-submerged-overflow) | |
| hydrostatic approximation | 静水圧近似 | Taking the pressure of the water to be set only by the weight of the water above | [Shallow water equations](users_guide/shallow_water.md#hydrostatic) | |
| non-hydrostatic correction | 非静水圧補正 | A computation that adds the deviation of the pressure caused by vertical motion, so that shorter waves can be handled | [Non-hydrostatic correction](users_guide/nonhydrostatic.md#1-why-non-hydrostatic-frequency-dispersion) | |
| margin (of a forced boundary) | 縁(強制境界の縁) | The strip along a boundary with a prescribed level or discharge, or along an open edge, that is computed hydrostatically, without the non-hydrostatic correction | [Non-hydrostatic correction](users_guide/nonhydrostatic.md#choosing-the-size-of-the-water-body) | |
| wave dispersion | 波の分散 | Waves of different lengths travelling at different speeds, so that the shape of the wave breaks up. Not the dispersion of a substance | [Shallow water equations](users_guide/shallow_water.md#hydrostatic) | also: frequency dispersion |
| hydrograph | ハイドログラフ | The curve of the discharge or the water level against time | [Rainfall-runoff primer](users_guide/runoff_guide.md#reading-how-a-river-rises) | |
| flood front | 浸水の前縁 | The leading edge of water spreading over dry ground | [Lag of a flood front](users_guide/front_lag.md#1-the-front-of-flow-spreading-over-a-dry-bed----theory) | |
| secondary flow | 二次流 | The circulating flow in a river bend: outward at the surface and inward at the bed | [Bars, banks and levees](users_guide/river_banks.md#bend) | |

<a id="runoff"></a>

## 3. Rainfall-runoff and groundwater

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| rainfall-runoff | 降雨流出 | The processes by which rain that has fallen reaches the river, over the ground and through the soil | [Rainfall-runoff primer](users_guide/runoff_guide.md#fate) | |
| catchment | 流域 | The area from which rain gathers at a given point | [Rainfall-runoff primer](users_guide/runoff_guide.md#models) | also: basin |
| upslope area | 集水面積 | The area from which water gathers from above at a given point | [Landforms over long times](users_guide/landscape.md#digging-and-filling) | |
| interception | 降雨遮断 | Rain being held on leaves and branches and evaporating before it reaches the ground | [Rainfall and meteorology models](users_guide/forcing_models.md#1-rainfall-interception) | |
| evapotranspiration | 蒸発散 | The sum of evaporation from the ground and water surfaces and of what plants take from the soil and give off through their leaves | [Rainfall and meteorology models](users_guide/forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) | |
| potential evapotranspiration | 可能蒸発散 | The amount of evapotranspiration when there is enough water. The actual amount is often smaller | [Rainfall and meteorology models](users_guide/forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) | |
| infiltration capacity | 浸透能 | The upper limit of the rate at which water can soak in through the ground surface (mm/h) | [Rainfall-runoff primer](users_guide/runoff_guide.md#a2-properties-of-the-soil-and-movements-of-water) | |
| overland flow | 地表流 | Water flowing thinly over the ground before it enters a river | [Rainfall-runoff primer](users_guide/runoff_guide.md#paths) | also: surface runoff |
| saturation overland flow | 飽和地表流 | Overland flow that arises where the soil is full of water and rain can no longer soak in | [Rainfall-runoff primer](users_guide/runoff_guide.md#paths) | also: saturation-excess overland flow |
| lateral flow | 側方流 | The movement of water in the soil or the bedrock down along the slope | [Groundwater models](users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) | also: lateral groundwater flow |
| vertical infiltration | 鉛直浸透 | The movement of infiltrated water straight down through the soil | [Rainfall-runoff primer](users_guide/runoff_guide.md#twoviews) | |
| vertical unsaturated flow (VZ) | 鉛直不飽和浸透(VZ) | Water soaking straight down through soil whose pores still hold air; also the name of the function that derives the delay of the runoff from this movement | [VZ runoff](users_guide/vz.md#how-it-works) | |
| return flow | 復帰流 | Water that has come down through the soil and emerges at the surface where the ground is saturated | [Rainfall-runoff primer](users_guide/runoff_guide.md#paths) | |
| preferential pathway | 水みち | Root holes, cracks in the bedrock and other ways through which water passes first and fast. On a fan or a river bed the Japanese word can also mean a channel cut by the flow | [Rainfall-runoff primer](users_guide/runoff_guide.md#twoviews) | also: preferential flow path |
| baseflow | 基底流 | The water that the river carries also on days without rain | [Rainfall-runoff primer](users_guide/runoff_guide.md#reading-how-a-river-rises) | |
| direct runoff | 直接流出 | The part of the flow that the rain has added. It includes water that has passed through the soil | [Rainfall-runoff primer](users_guide/runoff_guide.md#a1-names-of-runoff) | also: storm runoff |
| interflow | 中間流 | Water that reaches the river through the shallow part of the soil | [Rainfall-runoff primer](users_guide/runoff_guide.md#a1-names-of-runoff) | |
| lag time | 遅れ時間 | The time from the centre or the start of the rain to the peak of the discharge or a similar point | [Rainfall-runoff primer](users_guide/runoff_guide.md#a3-names-of-times) | |
| time of concentration | 洪水到達時間 | The time for rain at the farthest part of the catchment to reach the discharge at the outlet | [Rainfall-runoff primer](users_guide/runoff_guide.md#the-time-of-concentration-also-differs-by-a-factor-of-two-between-formulas) | |
| residence time | 滞留時間 | The time between water entering a catchment or a lake and leaving it | [Rainfall-runoff primer](users_guide/runoff_guide.md#oldwater) | |
| recession | 逓減 | The gradual fall of the discharge, for example after the rain has stopped | [Rainfall-runoff primer](users_guide/runoff_guide.md#reading-how-a-river-rises) | |
| runoff ratio | 流出率 | The amount of water that left ÷ the amount of rain. The setting `runoff_rate` is a factor applied to the rain from the start | [Rainfall-runoff primer](users_guide/runoff_guide.md#a4-runoff-ratio-and-runoff-coefficient) | |
| runoff coefficient | 流出係数 | The coefficient of the rational formula: the peak discharge ÷ (the mean rain intensity over the time of concentration × the area) | [Rainfall-runoff primer](users_guide/runoff_guide.md#a4-runoff-ratio-and-runoff-coefficient) | |
| rational formula | 合理式 | The formula that gives the peak discharge as rain intensity × area × runoff coefficient | [Rainfall-runoff primer](users_guide/runoff_guide.md#byhand) | |
| lumped, semi-distributed, distributed | 集中型、半分布型、分布型 | Models that treat the catchment as one unit, models that divide it into groups of similar parts or tributaries, and models that divide it into cells | [Rainfall-runoff primer](users_guide/runoff_guide.md#dividing-the-catchment) | |
| response model, conceptual model, physically based model | 応答モデル、概念モデル、物理モデル | A model built on the relations found in records, one that likens the catchment to tanks and the like, and one that solves the laws of flow. "Physical" refers to the form of the equations and does not mean that they are true to reality | [Rainfall-runoff primer](users_guide/runoff_guide.md#choosing-the-equations) | also: empirical model, statistical model (response model) |
| storage function method | 貯留関数法 | A method that finds the runoff from one formula relating the amount of stored water to the outflow | [Storage function](users_guide/sfm.md#how-it-works) | |
| tank model | タンクモデル | A model that regards the catchment as tanks with holes in the side and the bottom | [Rainfall-runoff primer](users_guide/runoff_guide.md#choosing-the-equations) | |
| soil water index | 土壌雨量指数 | An index that expresses, with three tanks, the amount of rain held in the soil. It is used for warnings of sediment disasters | [Soil water index](users_guide/swi.md#discharge-equations-and-units) | |
| soil depth | 土層厚 | The thickness of the soil from the ground surface to the rock below it (bedrock) (m); `sd` | [Geographic information](users_guide/geoinfo.md#soil-layer) | also: soil thickness, movable-layer thickness (landform change) |
| bedrock, weathered bedrock layer | 基岩、風化基岩層 | The rock below the soil, and its upper part, weathered and full of cracks | [Groundwater models](users_guide/gwflow_models.md#5-weathered-bedrock-layer-f_gwlayer2--1) | |
| soil column | 土壌柱 | The soil cut out as one column from the top to the bottom | [VZ runoff](users_guide/vz.md#how-it-works) | |
| saturated, unsaturated | 飽和、不飽和 | The state in which all pores of the soil are full of water, and the state in which air remains too | [Rainfall-runoff primer](users_guide/runoff_guide.md#a2-properties-of-the-soil-and-movements-of-water) | |
| water table, aquifer | 地下水位、帯水層 | The height of the top of the saturated part, and a layer that holds and passes much water | [Groundwater models](users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) | also: groundwater level |
| seepage | 湧出 | Groundwater coming out at the surface | [Groundwater models](users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) | also: exfiltration |
| porosity | 間隙率 | The share of the volume of the soil taken up by pores; also used for deposits of sediment | [Rainfall-runoff primer](users_guide/runoff_guide.md#a2-properties-of-the-soil-and-movements-of-water) | |
| effective porosity | 有効間隙率 | The share of the volume of the soil from which water drains by gravity; `sy0` | [Groundwater models](users_guide/gwflow_models.md#1-common-framework) | also: specific yield |
| initial saturation | 初期飽和度 | The share of the drainable pores that is filled with water at the start of the computation | [Rainfall-runoff](users_guide/runoff.md#giving-the-rain-and-the-initial-wetness) | |
| hydraulic conductivity | 透水係数 | How easily water passes through soil or rock (mm/h). It is not the speed at which the water advances | [Rainfall-runoff primer](users_guide/runoff_guide.md#a2-properties-of-the-soil-and-movements-of-water) | |
| water retention and conductivity | 保水・透水特性 | How much water the soil holds, and how much it lets through, depending on its wetness | [Rainfall-runoff primer](users_guide/runoff_guide.md#a2-properties-of-the-soil-and-movements-of-water) | also: soil hydraulic properties |
| hydraulic head | 水頭 | The elevation and the pressure of water expressed as the height of a water surface. Groundwater flows from high head to low head | [Groundwater models](users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) | |
| Darcy's law | ダルシーの法則 | The law that the flow through soil is proportional to the gradient of the hydraulic head and to the hydraulic conductivity | [Groundwater models](users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) | |
| conduit continuum layer | 管路連続体層 | Sewers or caves treated not pipe by pipe but as one layer averaged over each cell | [Groundwater models](users_guide/gwflow_models.md#6-conduit-continuum-layer-f_gwconduit--1) | also: conduit layer |
| channel cell | 河道セル | A cell treated as river. The channel mask marks where they are | [Geographic information](users_guide/geoinfo.md#sea-mask-and-channel-mask) | avoid: river cell |

<a id="river"></a>

## 4. River form, levees, structures and urban areas

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| channel width | 河道幅 | The width over which the river usually flows. A cell can also hold the width of a river narrower than the grid spacing | [Channels](users_guide/channel.md#subgrid-channel-width) | |
| river bed, bank | 河床、河岸 | The bottom and the sides of a river | [Sediment in rivers](users_guide/river_sediment.md#bed) | |
| floodplain | 氾濫原 | The low, flat land around a river over which floods spread | [Channels](users_guide/channel.md#when-the-floodplain-area-should-be-kept) | |
| fixed bed, movable bed | 固定床、移動床 | A bed that does not move, and one whose height changes by erosion and deposition | [Sediment in rivers](users_guide/river_sediment.md#bed) | |
| levee | 堤防 | A bank of earth or other material raised to hold back the water of a river or the sea | [Channels](users_guide/channel.md#levees-virtual-walls) | also: dike |
| virtual-wall levee | 仮想壁面の堤防 | A levee represented without raising the terrain, by walls along the edges of channel cells that have only a height | [Channels](users_guide/channel.md#levees-virtual-walls) | |
| resolved levee | 解像堤防 | A levee represented by raising the terrain over several cells | [Channels](users_guide/channel.md#breach-of-a-resolved-levee) | |
| crest | 天端 | The flat top of a levee | [Channels](users_guide/channel.md#giving-the-crest) | |
| front slope, back slope, toe | 表法、裏法、法尻 | The slope of a levee on the river side, the slope on the protected side, and the foot of the slope | [Bars, banks and levees](users_guide/river_banks.md#a2-words-for-banks-and-levees) | |
| land side, river side | 堤内地、堤外地 | The side protected by the levee, and the side of the river | [Bars, banks and levees](users_guide/river_banks.md#a2-words-for-banks-and-levees) | also: landside |
| overtopping | 越水 | Water passing over the crest of a levee | [Channels](users_guide/channel.md#overflow-coefficient-bank_cw) | |
| levee breach, breach | 破堤、破堤口 | The failure of a levee, and the gap it leaves | [Channels](users_guide/channel.md#breach-list_channel_breach) | |
| scour hole | 落堀 | The deep hole dug just inside the place where a levee has breached | [Bars, banks and levees](users_guide/river_banks.md#a2-words-for-banks-and-levees) | |
| open levee | 霞堤 | A levee with gaps left on purpose, so that flood water is stored for a while and returns to the river | [Use cases](users_guide/usecases.md#floods-and-inundation) | also: discontinuous levee |
| weir | 堰 | A low structure across a river that raises the water level. Water flows over the top of it | [Hydraulics of structures](users_guide/hydraulics.md#1-weir-formula-honma) | |
| culvert | カルバート | A pipe or box channel passing under a road or a levee | [Hydraulics of structures](users_guide/hydraulics.md#2-culverts-sluices) | |
| diversion | 分水 | Leading part of the water of a river to another river or channel | [Hydraulic structures](users_guide/structure.md#diversions-list_struct_diversion) | |
| backwater rise | 堰上げ | The rise of the water level upstream of an obstacle such as a bridge or driftwood | [Driftwood](users_guide/driftwood.md#worked-example-backwater-and-bypass-flooding-from-driftwood-jammed-at-a-bridge) | also: afflux |
| pluvial flooding | 内水氾濫 | Flooding by rain that fell on the spot and cannot drain away, not by water from the river | [Use cases](users_guide/usecases.md#urban) | also: inland flooding |
| paddy-field dam | 田んぼダム | The practice of narrowing the outlets of paddy fields to store rain water for a while | [Paddy-field storage](users_guide/paddy.md#device-laws-of-the-outlets) | |
| building porosity | 家屋の空隙率 | The share of the area of a cell that is not covered by buildings; `gv` | [Geographic information](users_guide/geoinfo.md#drag-of-building-clusters-urban-inundation) | |
| prescribed water level cell | 水位規定セル | A cell whose water level is kept at a given value | [Boundary conditions](users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage) | also: stage cell |

<a id="sediment"></a>

## 5. Sediment and landform change

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| bed load | 掃流砂 | Sediment that rolls, slides and now and then hops close to the bed | [Sediment in rivers](users_guide/river_sediment.md#modes) | also: bedload |
| suspended load | 浮遊砂 | Sediment carried in the water, held up by its eddies | [Sediment in rivers](users_guide/river_sediment.md#float) | also: suspended sediment |
| wash load | ウォッシュロード | Sediment finer than the grains of the bed, which passes through with almost no exchange with the bed | [Sediment in rivers](users_guide/river_sediment.md#modes) | |
| bed shear stress | 掃流力 | The force with which the flow drags on 1 m² of the bed (N/m²) | [Sediment in rivers](users_guide/river_sediment.md#threshold) | also: tractive force |
| Shields number | 無次元掃流力 | The bed shear stress divided by the weight of the grains. It tells how easily the grains move | [Sediment in rivers](users_guide/river_sediment.md#threshold) | also: dimensionless shear stress |
| critical shear stress | 限界掃流力 | The bed shear stress at which the grains start to move | [Sediment in rivers](users_guide/river_sediment.md#threshold) | |
| effective shear stress | 有効掃流力 | The part of the bed shear stress that acts on the surface of the grains, without the drag of sand waves and plants | [Sediment in rivers](users_guide/river_sediment.md#a2-words-for-the-bed-shear-stress) | |
| friction velocity | 摩擦速度 | The bed shear stress expressed in the form of a velocity (m/s) | [Sediment in rivers](users_guide/river_sediment.md#a2-words-for-the-bed-shear-stress) | also: shear velocity |
| transport formula | 流砂量式 | A formula that gives the amount of sediment carried from the strength of the flow and the size of the grains | [Sediment transport](users_guide/sediment.md#bed-load-formula) | also: bed-load formula |
| transport rate | 流砂量 | The amount of sediment carried per second, usually per metre of the width of the flow (m²/s) | [Sediment in rivers](users_guide/river_sediment.md#how-amounts-are-expressed) | also: sediment discharge |
| settling velocity | 沈降速度 | The speed at which a grain sinks in still water (m/s) | [Sediment in rivers](users_guide/river_sediment.md#float) | |
| grain size, median grain size | 粒径、中央粒径 | The size of the grains, and the size than which half of the grains, by weight, are finer; $`d_{50}`$ | [Sediment in rivers](users_guide/river_sediment.md#a3-words-for-the-grain-size) | |
| mixed grain sizes | 混合粒径 | Grains of different sizes mixed together | [Sediment in rivers](users_guide/river_sediment.md#mixture) | |
| armouring | アーマー化 | Fine grains being washed away first, leaving coarse grains on the surface of the bed | [Sediment in rivers](users_guide/river_sediment.md#mixture) | |
| exchange layer | 交換層 | The thin layer at the surface of the bed that exchanges grains with the flow, in computations with mixed grain sizes | [Sediment transport](users_guide/sediment.md#mixed-grain-sizes-f_bedmix) | also: active layer |
| equilibrium concentration | 平衡濃度 | The concentration of sediment at which the flow neither erodes nor deposits | [Sediment in rivers](users_guide/river_sediment.md#amount) | |
| bed change | 河床変動 | The change of the height of the river bed as sediment comes and goes | [Sediment in rivers](users_guide/river_sediment.md#bed) | also: bed-level change, bed evolution |
| Exner equation | Exner 式 | The equation that gives the change of the height of the bed from the difference between the sediment coming in and going out | [Sediment in rivers](users_guide/river_sediment.md#bed) | |
| scour | 洗掘 | The flow digging out the ground around a bridge pier, a levee breach and so on | [Use cases](users_guide/usecases.md#sediment-and-slopes) | |
| porosity (of deposits) | 空隙率(堆積物) | The share of the volume of deposited sediment taken up by pores; the same idea as the porosity of soil | [Sediment transport](users_guide/sediment.md#1-common-framework) | |
| morphological acceleration factor | 地形加速係数 | The factor by which only the change of the landform is sped up; `morfac` | [Sediment and landform change](users_guide/geomorph.md#run-control-common-to-all-processes) | |
| bar | 砂州 | A large rise of sand or gravel formed in a river or on a coast | [Bars, banks and levees](users_guide/river_banks.md#bars) | |
| meandering, braided | 蛇行、網状 | A river winding, and a river splitting into many channels that join again | [Bars, banks and levees](users_guide/river_banks.md#meander) | |
| bank erosion | 側岸侵食 | The banks being eroded, collapsing and retreating | [Bars, banks and levees](users_guide/river_banks.md#banks) | |
| angle of repose | 安息角 | The steepest angle at which piled grains stay without sliding | [Guide map to landform change](users_guide/geomorph_guide.md#scales) | |
| shallow slope failure | 表層崩壊 | The sudden failure of the thin layer of soil on a slope | [Slope failures and debris flows](users_guide/debris_flow.md#fail) | also: shallow landslide, surface failure |
| landslide (slow) | 地すべり | A wide area moving slowly along a slip surface | [Slope failures and debris flows](users_guide/debris_flow.md#a1-words-for-failures) | |
| safety factor | 安全率 | The force holding the soil of a slope divided by the force making it slide. Below 1 it fails | [Slope failures and debris flows](users_guide/debris_flow.md#fail) | also: factor of safety |
| pore pressure | 間隙水圧 | The pressure of the water in the pores of the soil. When it rises, the friction between the grains falls and a slope fails more easily | [Slope failures and debris flows](users_guide/debris_flow.md#fail) | also: pore water pressure |
| friction angle, cohesion | 内部摩擦角、粘着力 | Two values that express the strength of soil: the part from friction between the grains and the part from the grains sticking together | [Slope failures and debris flows](users_guide/debris_flow.md#fail) | |
| debris flow | 土石流 | A dense flow of soil and water together, running down a valley | [Slope failures and debris flows](users_guide/debris_flow.md#flow) | |
| volume concentration | 体積濃度 | The volume of the grains ÷ the volume of grains and water together. It expresses how dense a debris flow is | [Slope failures and debris flows](users_guide/debris_flow.md#a3-ways-of-expressing-the-concentration) | also: volumetric concentration |
| yield stress | 降伏応力 | The limit of force below which mud or lava does not start to flow (N/m²) | [Lava flows](users_guide/lavaflow.md#what-is-computed) | |
| entrainment | 連行 | The flow taking in sediment from the valley floor and growing | [Slope failures and debris flows](users_guide/debris_flow.md#it-grows-on-the-way) | |
| fluidisation | 流動化 | Failed soil turning into a flow | [Slope failures and debris flows](users_guide/debris_flow.md#mobilise) | also: mobilization |
| landslide dam | 天然ダム | A river blocked by soil and rock that has slid into it | [Applications of landform change](users_guide/geomorph_applications.md#7-formation-and-breach-of-natural-dams) | also: natural dam |
| dam breach | 決壊 | The failure of a dam or a landslide dam, which lets the stored water rush out. For a levee it is called a levee breach | [Applications of landform change](users_guide/geomorph_applications.md#7-formation-and-breach-of-natural-dams) | |
| hillslope creep | 斜面クリープ | The soil of a slope moving slowly downhill without any flowing water | [Landforms over long times](users_guide/landscape.md#creep) | also: creep, soil creep |
| hillslope erosion | 斜面浸食 | Raindrops and water flowing over the ground eroding the soil of a slope | [Landforms over long times](users_guide/landscape.md#rain) | |
| rill, gully | リル、ガリー | Channels dug by flowing water: those that ploughing removes, and those that it does not | [Landforms over long times](users_guide/landscape.md#a2-names-for-the-erosion-by-rain) | |
| weathering | 風化 | Rock breaking down in place and becoming soil | [Landforms over long times](users_guide/landscape.md#soil) | |
| incision | 下刻 | A river cutting down its bed | [Landforms over long times](users_guide/landscape.md#bedrock) | |
| uplift | 隆起 | Rock being raised | [Landforms over long times](users_guide/landscape.md#balance) | |
| dissolution | 溶食 | Rock dissolving in water and disappearing | [Landforms over long times](users_guide/landscape.md#limestone-dissolves-in-proportion-to-the-water-that-soaks-in) | |
| talus | 崖錐 | The slope of fallen rock piled up at the foot of a cliff | [Landforms over long times](users_guide/landscape.md#cliff) | |
| bedrock surface | 岩盤面 | The bottom of the soil layer: the top of the rock below the soil | [Landforms over long times](users_guide/landscape.md#encflow) | also: rock surface |

<a id="coast"></a>

## 6. Coasts and waves

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| significant wave height | 有義波高 | The mean height of the highest third of the waves | [Waves and currents on the coast](users_guide/coastal_waves.md#words-that-describe-a-wave) | |
| wind waves, swell | 風波、うねり | Waves raised by the wind on the spot, and waves raised by wind far away that have travelled here | [Waves and currents on the coast](users_guide/coastal_waves.md#scales) | |
| peak period | ピーク周期 | The period in which the strength of the waves is most concentrated | [Sediment on coasts](users_guide/coastal_sediment.md#a1-values-that-represent-the-height-and-the-period-of-waves) | |
| wave direction | 波向 | The direction of the waves: where they come from in observations and forecasts, where they go in the settings of ENCflow | [Sediment on coasts](users_guide/coastal_sediment.md#a2-the-direction-of-waves) | |
| deep-water wave, intermediate wave | 深海波、浅海波 | A wave where the water is deeper than half the wavelength, and one where the depth is 1/2 to 1/20 of the wavelength | [Waves and currents on the coast](users_guide/coastal_waves.md#deep-shallow) | |
| long wave | 長波 | A wave where the depth is less than 1/20 of the wavelength: tsunamis, storm surges, tides, flood waves and so on | [Waves and currents on the coast](users_guide/coastal_waves.md#deep-shallow) | also: shallow-water wave |
| group velocity | 群速度 | The speed at which the strength (energy) of the waves travels; in deep water, half the speed of the crests | [Waves and currents on the coast](users_guide/coastal_waves.md#longer-waves-are-faster-swell-arrives-before-the-storm) | |
| shoaling | 浅水変形 | The change of the height and the length of waves as the depth changes | [Waves and currents on the coast](users_guide/coastal_waves.md#nearshore) | |
| refraction, diffraction, reflection | 屈折、回折、反射 | Waves turning toward the shallow side, bending into the shadow of an object, and being thrown back | [Waves and currents on the coast](users_guide/coastal_waves.md#nearshore) | |
| wave breaking | 砕波 | Waves growing too high and breaking | [Waves and currents on the coast](users_guide/coastal_waves.md#nearshore) | |
| surf zone | 砕波帯 | The range from where waves start to break to the edge of the water | [Sediment on coasts](users_guide/coastal_sediment.md#a6-names-of-the-parts-of-a-beach) | |
| swash zone | 遡上域 | The range over which waves run up and down the beach | [Sediment on coasts](users_guide/coastal_sediment.md#a6-names-of-the-parts-of-a-beach) | |
| radiation stress | 放射応力 | The momentum carried by waves; where it differs from place to place, it pushes the water | [Waves and currents on the coast](users_guide/coastal_waves.md#surf) | |
| wave setup | セットアップ | The rise of the mean water level near the shore caused by breaking waves | [Waves and currents on the coast](users_guide/coastal_waves.md#the-mean-water-level-rises-setup) | |
| longshore current | 沿岸流 | The current along the shore made by waves that arrive at an angle | [Sediment on coasts](users_guide/coastal_sediment.md#a3-four-currents-near-the-shore) | |
| undertow | 戻り流れ | The flow near the bottom by which water pushed ashore by the waves returns seaward | [Sediment on coasts](users_guide/coastal_sediment.md#a3-four-currents-near-the-shore) | also: return flow (on coasts) |
| rip current | 離岸流 | A narrow, fast current heading offshore | [Sediment on coasts](users_guide/coastal_sediment.md#a3-four-currents-near-the-shore) | |
| run-up, run-up height | 遡上、遡上高 | A tsunami or a wave running up the land, and the height of the highest place it reached | [Waves and currents on the coast](users_guide/coastal_waves.md#a3-what-the-water-level-is-made-of) | |
| astronomical tide, surge residual | 天文潮位、潮位偏差 | The tide level computed from the pull of the moon and the sun, and the observed level minus that | [Waves and currents on the coast](users_guide/coastal_waves.md#a3-what-the-water-level-is-made-of) | |
| storm surge | 高潮 | The rise of the sea surface caused by low pressure and strong wind | [Waves and currents on the coast](users_guide/coastal_waves.md#storm-surges) | |
| tsunami | 津波 | A wave in which the whole depth of the sea moves, set off by a shift of the sea floor or by a landslide | [Waves and currents on the coast](users_guide/coastal_waves.md#tsunamis) | |
| secondary undulation | 副振動 | The swinging of the water of a bay or a harbour with a period of minutes to tens of minutes | [Waves and currents on the coast](users_guide/coastal_waves.md#oscillations-of-bays-and-harbours-secondary-undulations) | also: seiche |
| tidal reach | 感潮域 | The part of a river that the tide reaches | [Waves and currents on the coast](users_guide/coastal_waves.md#tides-travel-up-a-river) | |
| shoreline | 汀線 | The line between the land and the sea | [Sediment on coasts](users_guide/coastal_sediment.md#shoreline) | |
| longshore transport, cross-shore transport | 沿岸漂砂、岸沖漂砂 | Sand moving along the shore, and sand moving between the shore and the sea | [Sediment on coasts](users_guide/coastal_sediment.md#a4-longshore-drift-and-cross-shore-transport) | also: longshore sediment transport |
| closure depth | 地形変化の限界水深 | The greatest depth at which the height of the sea floor changes visibly. Neither the critical depth (Froude number 1) nor the threshold depth of the computation | [Sediment on coasts](users_guide/coastal_sediment.md#profile) | |
| river-mouth bar | 河口砂州 | The rise of sand deposited in front of a river mouth | [Sediment on coasts](users_guide/coastal_sediment.md#delta) | |
| delta | デルタ | Land built out into the sea or a lake by the sand that a river leaves in front of its mouth | [Sediment on coasts](users_guide/coastal_sediment.md#delta) | |
| groyne, detached breakwater | 突堤、離岸堤 | A structure that sticks out from the shore, and one placed away from the shore and parallel to it. They change the movement of the sand and the waves | [Sediment on coasts](users_guide/coastal_sediment.md#shoreline) | also: groin |
| phase-averaged | 位相平均 | Solving for the mean strength of the waves without following their crests and troughs | [Waves and currents on the coast](users_guide/coastal_waves.md#methods) | |

<a id="quality"></a>

## 7. Water quality and salt water

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| concentration, load | 濃度、負荷 | The amount of a substance in 1 m³ of water, and the amount carried per second or per day | [Advection and dispersion](users_guide/advection_dispersion.md#concentration-amount-and-load) | |
| advection | 移流 | The flow carrying a substance, heat and so on | [Advection and dispersion](users_guide/advection_dispersion.md#concept) | |
| diffusion | 拡散 | Random motion evening out places of high concentration | [Advection and dispersion](users_guide/advection_dispersion.md#diffusion) | |
| dispersion | 分散 | Differences of velocity from place to place, together with mixing, stretching out a substance | [Advection and dispersion](users_guide/advection_dispersion.md#dispersion) | |
| Péclet number | ペクレ数 | The strength with which the flow carries divided by the strength with which it spreads | [Advection and dispersion](users_guide/advection_dispersion.md#the-ratio-of-carrying-to-spreading----the-péclet-number) | |
| first-order decay | 一次減衰 | Decrease in proportion to the amount that remains | [Water-quality models](users_guide/wq_models.md#2-first-order-decay) | |
| partition coefficient | 分配係数 | The coefficient that sets how a substance is shared between the soil grains and the water; $`K_d`$ | [Water-quality models](users_guide/wq_models.md#32-kd-two-phase-partitioning-wq_kd) | |
| washoff | 洗い出し | Runoff carrying off a substance that has built up on the ground | [Water-quality models](users_guide/wq_models.md#5-surface-buildup-and-washoff) | |
| point source, area source | 点源、面源 | Load from one place such as a treatment plant, and load from a wide area such as farmland or a town | [Water quality](users_guide/wq.md#point-and-area-sources) | |
| salt wedge | 塩水くさび | Heavy sea water pushing in under the water of a river in the shape of a wedge | [Waves and currents on the coast](users_guide/coastal_waves.md#heavy-sea-water-slides-under-the-river-water-salt-wedge) | also: saltwater wedge |
| sharp interface | 鋭利界面 | Taking fresh water and salt water not to mix but to be divided by a single surface | [Fresh and salt water models](users_guide/salt_models.md#1-basic-equations-the-sharp-interface-and-the-ghybenherzberg-relation) | |
| freshwater lens | 淡水レンズ | Fresh water lying on salt water under an island and the like, in the shape of a lens | [Fresh and salt water models](users_guide/salt_models.md#1-basic-equations-the-sharp-interface-and-the-ghybenherzberg-relation) | |
| salinization | 塩水化 | Sea water entering groundwater or the water of a river | [Use cases](users_guide/usecases.md#salt-water-fresh-and-salt-water-layers) | also: seawater intrusion |

<a id="others"></a>

## 8. Snow and ice, volcanoes, vegetation and floating objects

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| degree-day method | 度日法 | A method that takes snow and ice to melt in proportion to how far the air temperature is above a base value | [Rainfall and meteorology models](users_guide/forcing_models.md#4-degree-day-snowpack-and-snowmelt) | |
| snow water equivalent | 積雪水量 | The depth of water if all the snow on the ground were melted | [Rainfall and meteorology](users_guide/forcing.md#snowpack-and-snowmelt-list_snow) | also: SWE |
| accumulation, ablation (glaciers) | 涵養、消耗(氷河) | Snow being added to a glacier, and ice being lost by melting and so on. Recharge of groundwater is another word in English | [Glaciers](users_guide/glacier.md#mass-balance-accumulation-and-ablation) | |
| basal sliding | 底面滑動 | A glacier sliding over its bed | [Glaciers](users_guide/glacier.md#basal-sliding-and-glacial-erosion-f_glslide--f_glero) | |
| shallow-ice approximation | 浅氷近似 | A method that treats the ice as much thinner than it is wide, and finds its flow only from the thickness and the surface slope at each place | [Glaciers](users_guide/glacier.md#ice-flow-f_glflow) | also: SIA |
| snow avalanche | 雪崩 | The snow of a slope suddenly giving way and running down | [Applications of landform change](users_guide/geomorph_applications.md#5-snow-avalanches-dense-flow) | also: avalanche |
| lava flow | 溶岩流 | Molten rock that flows down, cools and stops | [Lava flows](users_guide/lavaflow.md#what-is-computed) | |
| lahar | ラハール | Volcanic ash and other material mixed with water, flowing down a valley | [Applications of landform change](users_guide/geomorph_applications.md#4-lahars-volcanic-mudflows) | |
| pyroclastic flow | 火砕流 | Hot ash, rock and gas from a volcano running down together | [Applications of landform change](users_guide/geomorph_applications.md#3-volcanic-flows-debris-avalanches-dense-pyroclastic-flows-lahars) | |
| drag | 抗力 | The force with which trunks, buildings and other objects in the flow push back against it | [Drag of trees](users_guide/vegetation.md#2-making-c_da-from-stand-data) | |
| driftwood | 流木 | Wood carried by the flow | [Driftwood models](users_guide/driftwood_models.md#1-ledgers-and-transfer-rules) | |
| debris | 瓦礫 | What comes from destroyed houses and is carried by the flow. Not the debris of a debris flow | [Building debris models](users_guide/bldgdebris_models.md#3-area-bases-and-volume-budget) | |
| drifting object | 漂流物 | Ships, containers and other things that float and move with the flow and the wind | [Drifting objects](users_guide/drifters.md#what-is-computed) | |
| draft | 喫水 | The depth of a floating object below the water surface | [Drifting objects](users_guide/drifters.md#draft) | |

<a id="check"></a>

## 9. Checking a model

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| verification | ベリフィケーション | Checking, against theoretical answers, that the computation solves the equations correctly | [Rainfall-runoff primer](users_guide/runoff_guide.md#a5-words-of-models-and-computation) | |
| validation | 検証、バリデーション | Comparing the result of a computation with records of experiments or the field; after calibration, with records that were not used for it | [Rainfall-runoff primer](users_guide/runoff_guide.md#a5-words-of-models-and-computation) | |
| calibration | 校正 | Choosing values so that the computation agrees with the records | [Rainfall-runoff primer](users_guide/runoff_guide.md#a5-words-of-models-and-computation) | |
| analytical solution | 解析解 | An answer to the equations that can be written as a formula | [Validation](validation.md) | also: exact solution |
| NSE | NSE | A value for how well computed and observed discharge agree (Nash–Sutcliffe efficiency). 1 is perfect agreement; 0 is no better than using the mean of the observations throughout | [Rainfall-runoff](users_guide/runoff.md#checking-the-result) | |
| RMSE | RMSE | The square root of the mean of the squared differences between computed and observed values (root mean square error) | [Validation](validation.md) | |
| equifinality | 等結果性 | Different values, or different formulas, agreeing about equally well | [Rainfall-runoff primer](users_guide/runoff_guide.md#a5-words-of-models-and-computation) | |
| sensitivity | 感度 | How much the result changes when an input or a setting is changed | [Rainfall-runoff](users_guide/runoff.md#order-of-fitting-to-observations) | |
| example, verification case | 例題、検証ケース | The cases in `examples/`, which show a phenomenon being computed, and those in `test/`, which check the computation against theory and the like | [Validation](validation.md) | |

<a id="data"></a>

## 10. Input, output and parallel computation

| Term | Japanese | Meaning | Page | Other names |
|---|---|---|---|---|
| raster | ラスタ | Data that hold values in the order of the grid | [Input and output formats](users_guide/io.md#common-raster-conventions) | |
| namelist | namelist | The Fortran format for writing settings. It starts with `&name` and ends with `/` | [Tutorial](tutorial.md) | |
| distribution output | 分布出力 | The values of all cells written out at set intervals | [Input and output formats](users_guide/io.md#how-state-variables-are-written) | |
| probe | プローブ | A point at which values are recorded over time | [Measurement](users_guide/record.md#probes-point-time-series) | |
| transect | 測線 | A line across which the discharge is recorded over time | [Measurement](users_guide/record.md#flux-transects-time-series-of-crossing-discharge) | also: flux transect |
| ledger | 台帳 | A record over time of the amounts of water, sediment and so on that came in, went out and stayed | [Input and output formats](users_guide/io.md#output-file-scheme) | |
| restart | 再開 | Continuing a computation from a saved state | [Suspend and restart](users_guide/restart.md#restarting-f_state_restore--1) | |
| projected coordinate system | 投影座標系 | Coordinates that map the round surface of the earth onto a plane and give positions in metres | [Coordinate systems](users_guide/coordinates.md#the-big-picture) | |
| thread, rank | スレッド、ランク | The unit that shares the work inside one machine (OpenMP), and the unit that takes charge of a part of the grid (MPI) | [Ranks and threads](users_guide/parallel_run.md#1-ranks-threads-and-cores) | |
| parallelization | 並列化 | Sharing a computation among several cores or computers so that the parts proceed at the same time | [Parallel execution](users_guide/parallel.md) | |
| band, halo | 帯、ハロ | A slice of the grid cut along the rows, which one rank takes charge of, and the copy of the neighbouring band's values kept just outside the band | [Parallel execution](users_guide/parallel.md#mpi-multiple-nodes-large-scale-computation) | |
| bit-identical | ビット一致 | The results of two computations being the same to the last digit | [Parallel execution](users_guide/parallel.md#reproducibility-and-build-conditions) | |
| double precision, single precision | 倍精度、単精度 | Computation that holds numbers to about 16 digits, and to about 7 digits | [Parallel execution](users_guide/parallel.md#real-number-precision) | |
| reference | reference | The results of a verification case that have been confirmed as correct. They are recomputed and compared after every change | [List of test cases](../../test/README.en.md) | |
| procedure | 手続き | A computation that is given a name and called from other places. In Fortran, a subroutine or a function | [Program structure](users_guide/program_structure.md#problems) | |
| module, submodule | モジュール、サブモジュール | The unit of Fortran that puts procedures, types and variables together, and the unit that holds part of the contents of a module in another file | [Program structure](users_guide/program_structure.md#problems) | |
| derived type | 派生型 | A Fortran type, with a name of its own, that puts several values and arrays together | [Program structure](users_guide/program_structure.md#state) | also: struct (in C) |
| procedure pointer | 手続きポインタ | A variable that holds which procedure to call. It is used to switch the solution method by a setting | [Program structure](users_guide/program_structure.md#choice) | |
| BMI | BMI | A common set of calls by which an outside program advances a model and reads and writes its values (Basic Model Interface) | [Coupling with other programs](../../bmi/README.en.md) | |

<a id="writers"></a>

## 11. For writers of documents

- Documents, examples, the text in figures, and the comments of the sample settings and of the Fortran source use the words of these tables.
- A primer explains a word briefly, in bold, where it first appears, and uses only the word of these tables afterwards.
- When you start to use a new word, add one row to both the Japanese and the English version in the same piece of work. The rows are in the same
  order in the two versions.
- Names of settings are not added here (they are in the index of all parameters).
- The check `glossary` of `tools/consistency/check.py` compares the rows of the two versions and looks for words listed under "avoid:" that remain
  in the documents and in the source. A word written right next to the word of these tables, as a paraphrase, is not counted.
