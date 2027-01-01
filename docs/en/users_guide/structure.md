# Internal hydraulic structures (&list_struct_pump / culvert / diversion / dam)

> English mirror of docs/users_guide/structure.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Handles drainage pumps, culverts (sluice pipes and sluice gates),
diversions, and dams/lakes. Enabled via `fn_structure`, with one
namelist group per type (absence of a group = no structures of that
type). The discharge formulas and the basis of the coefficients are in
[the hydraulics of structures and boundaries](hydraulics.md).

When a weir or dam is built from the terrain instead of a structure (for example, in a computation that moves
sediment), make the crest of the spillway at least 2 cells long in the flow direction. A 1-cell crest passes
more water than the weir formula. If 2 cells are not possible, use `f_overfall = 1` in `&list_enc`
([Overflow and free overfall](overflow.md#41-choosing-how-to-represent-a-levee-or-weir) §4.1).

**Contents**

- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Drainage pumps (&list_struct_pump)](#drainage-pumps-list_struct_pump)
- [Culverts (&list_struct_culvert)](#culverts-list_struct_culvert)
- [Diversions (&list_struct_diversion)](#diversions-list_struct_diversion)
- [Dams and lakes (&list_struct_dam)](#dams-and-lakes-list_struct_dam)
- [Joining several floors (underground malls and parking garages)](#joining-several-floors-underground-malls-and-parking-garages)
- [Rivers crossing at different levels (inverted siphons, aqueducts)](#rivers-crossing-at-different-levels-inverted-siphons-aqueducts)
- [Output and monitoring](#output-and-monitoring)
- [Format samples](#format-samples)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

The four types share a common skeleton: **two cell sets (intake side ->
outlet side or out of the domain) + a hydraulic rule Q (a function of a
reference value) + mass-conservative transfer**. Every step the
transfer is limited to "the volume of water actually present on the
intake side", so water that is not there is never taken. Every cell set
can also be given as a file (`fn_*_cell`; each line "i j"), and
piecewise-linear rules are interpolated linearly with end values held
outside the range. Cell coordinates (i, j) are **1-based** (add +1 when
picking numbers from the 0-based numbering of GIS such as QGIS;
[coordinates chapter](coordinates.md)).
For all four types, none of the cell sets -- intake side or outlet side
(including delivery cells, release cells and lake-surface cells) -- **can be
placed on sea-mask (fn_sw) cells** (the run is stopped at initialisation
with an error). Water discharged to the sea is expressed as drainage
outside the system with the outlet omitted (removal from the system).

**What a transfer carries**: pumps, culverts and diversions carry the
same fraction of the [water-quality](wq.md) substance as of the water they
take, at the concentration of the intake cell (with Kd partitioning only the
dissolved part; the particulate part stays on the intake side with the
suspended sediment). The surface salt layer (bottom salt water) of the
[fresh and salt water layers](salt.md) is not carried by default and stays on the intake side,
but with `f_salt_struct = 1` (bottom layer first) or 2 (by mixing ratio) it is carried with the
water (runs that drain seawater through pumping stations or sluices; the amount that left the
system is `out_struct_m3` of the ledger `salt.csv`). Sediment such as suspended load, driftwood
and debris are not carried and stay on the intake
side (by default, driftwood piled up on the intake side does not obstruct the flow through a
culvert; only a culvert with `culv_jam = 1` puts the loss of the wood piled up at its inlet
into the discharge law -- see [Culverts](#culverts-list_struct_culvert) below; the effect on
the grid flow is the drag in the capture cells of [Driftwood](driftwood.md)). A pump drawing
from a pond carries the substance of the pond, and a
pump drawing from the conduit layer (`f_pump_src=1`) carries the fixed
concentration `wq_gwc_conc` of the conduit water. The substance taken out of
the system by pumps without an outlet and by out-of-domain diversions goes
into the `out_intake_g` column of the water-quality ledger `wq.csv` (moving
only the water would leave the substance on the intake side; differences from
earlier versions in §11 of the [water-quality supplement](wq_models.md)). Releases from dams and lakes carry the completely mixed
concentration of the lake pool (the dam section of [water quality](wq.md)).

![The four structure types (pump, culvert, diversion, dam/lake)](../../figs/structure_types_en.svg)

**Figure 1:** Schematic of the four types. (a) A drainage pump forces water from the intake cells to the outlet cells (or out of the domain) by its operation rule Q; (b) a culvert is a B x D box through an embankment, passing flow in either direction by the head difference; (c) a diversion withdraws one-way and passively from the intake cells to outside (or to receiving cells); (d) a dam/lake captures all water arriving at its lake cells, stores it as V(H), and releases to the outlet cells by the operation mode (the extra outlet dam_lake and the groundwater-head forcing dam_gw are also shown).

**Common format rules**: structures are identified by a number n per
type, and parameters are given as `name(n)` (one value per structure)
or `name(:,k,n)` (the k-th element of a cell set or polyline). Numbers
must be **consecutive from 1** per type (a gap stops with an error), up
to 50 structures per type, 999 cells per structure, and 999 polyline
points. The table at the end of each section lists all parameters --
"mandatory" items stop with an error when omitted; all others are
optional, with the behavior when omitted given in the "default" column.

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just the outputs that concern it.

## Just try it (minimal input)

The minimal input is one drainage pump (intake cell + constant rate;
omitting the outlet drains out of the domain):

```
&list_struct_pump
  pump_in_cell(:,1,1) = 120, 45  ! intake cell (i, j)
  pump_q0(1) = 5.0               ! pumping rate (m3/s)
/
```

**Guides by type** (dimensions are given data; as a starting point)

| Type | Structure type | Guide |
|---|---|---|
| Urban pumping station | pump (outlet omitted = out of the domain, or into a channel cell) | Specific pumping rate 1-3 m³/s/km² (10-20 % of a 50 mm/h storm; the rest is storage and sewers). Start level via pump_rule |
| Sluice gate / pipe (two-way with the river level) | culvert | Diameter 0.6-1.5 m; backflow prevention by the flap |
| Diversion channel, split | diversion | Split ratio or fixed discharge; rules are polylines |
| Dam, reservoir | dam (the pattern guide below) | HV curve and operation rule from the design documents |
| Pond | fn_rscap of [geographic information](geoinfo.md) | Critical storage height 1-3 m |

## Drainage pumps (&list_struct_pump)

Forced transfer (mechanical drainage) from an intake cell set to an
outlet cell set. Intake and outlet need not be adjacent and have no
distance limit; **omitting the outlet means drainage out of the
domain** (pumping into sewers, another catchment or the sea = removal
from the system). An outlet cannot be placed on a sea-mask cell (the run
is stopped at initialisation with an error), so omit the outlet when
discharging to the sea.

```
&list_struct_pump
  ! pump 1: interior water to the main river. Starts at a forebay depth of 0.5 m, rated at 1.0 m
  pump_in_cell(:,1,1)  = 120, 45
  pump_out_cell(:,1,1) = 95, 12
  f_pump_ref(1) = 1                 ! reference = depth h of the representative intake cell
  pump_rule(:,1,1) = 0.5, 0.0      ! (depth m, discharge m3/s)
  pump_rule(:,2,1) = 1.0, 5.0
  ! pump 2: constant 2 m3/s out of the domain at all times
  pump_in_cell(:,1,2) = 200, 80
  pump_q0(2) = 2.0
/
```

- Operation is either `pump_q0(n)` (constant at all times) or
  `pump_rule` (a piecewise-linear reference-discharge curve), one or
  the other. Threshold ON/OFF is expressed by a steep ramp between two
  close points, and multi-stage operation by a staircase-shaped
  polyline (being a function of the current value, there is no history
  = no effect on restart).
- The reference is `f_pump_ref(n)` = 0: water level eta of the
  representative intake cell (the first one), 1: depth h of the same
  cell.
- **With several intake cells**: the discharge is divided equally by the number of cells, and each cell gives only the water
  it holds. What a cell cannot give is not drawn from the others, so with a dry or shallow cell in the set the actual
  discharge is smaller than the rule gives (seen as the difference between `Q` and `Qtarget` in the
  [ledger](#output-and-monitoring)). Choose only cells that still hold water when the level has dropped.
- **Pond intake**: if the intake cell is a pond (rscap > 0 in geoinfo),
  water is drawn from the pond storage instead of the surface water
  (forebay drainage). In this case only the depth (= pond depth) can be
  used as the reference.
- **Conduit intake (pumping station)**: with `f_pump_src(n) = 1` the pump
  draws directly from the storage hgc of the conduit continuum layer
  (f_gwconduit of [groundwater](gwflow.md)) instead of the surface water
  (drainage pumping stations of sewers and trunk mains; requires
  f_gwconduit=1, and the intake cells must have conduits, cap > 0). The
  meaning of the reference changes: `f_pump_ref` = 0: the **conduit head**
  of the representative intake cell, 1: the **storage hgc** (m of water
  column). Discharge to outlet cells (return inside the domain) and
  drainage out of the domain work as usual. Drainage from a head below the
  tide level cannot be discharged by a gravity outfall (fn_gwc_outfall in
  gwflow.md), so combine it with this feature.

![How the rule polylines are read: the pump_rule example of a pump, threshold and two-stage operation, and the gate-opening rule culv_gate_rule of a culvert](../../figs/structure_rules_en.svg)

**Figure 2:** How the operating-rule polylines are read (schematic). (a) `pump_rule` of pump 1 in the example above.
Between the points the value is interpolated linearly, and below the first point and above the last point the end
values are kept. Unless the discharge of the first point is 0, the pump keeps pumping at low levels. (b) Threshold
and two-stage operation are written as steep ramps between two close points. (c) An example of `culv_gate_rule` for
the [sluice pipes and sluice gates](#culverts-list_struct_culvert) of the next section (the gate closes as the
river-side level rises). `div_rule` of diversions and `dam_hq_rule` of dams are read the same way, and the reference
values in the first column must increase (two points with the same value stop the run at initialisation with an
error). A rule depends only on the current reference value, so operation with separate start and stop levels
(hysteresis) cannot be represented.

| Parameter | Default | Meaning |
|---|---|---|
| pump_in_cell(:,k,n) | -- (mandatory) | Set of intake cells (i, j) (either this or fn_pump_in_cell) |
| pump_out_cell(:,k,n) | none | Set of outlet cells (i, j). Omitted = drainage out of the domain (removal from the system) |
| pump_q0(n) | -- | Constant discharge at all times (m3/s). Exactly one of this or pump_rule is mandatory |
| pump_rule(:,k,n) | -- | Operating-rule polyline (reference value m, discharge m3/s). Exactly one of this or pump_q0 is mandatory |
| f_pump_ref(n) | 0 | Reference of the operating rule. 0: water level eta of the representative (first) intake cell, 1: depth h of the same cell (only 1 is allowed for pond intake; for conduit intake 0: conduit head, 1: storage hgc) |
| f_pump_src(n) | 0 | Intake source. 0: surface water (pond cells automatically use the pond storage), 1: the conduit continuum layer hgc (pumping station; requires f_gwconduit=1) |
| fn_pump_in_cell(n) / fn_pump_out_cell(n) | "" | File specification of the cell sets (from dir_data; each line "i j") |

**Outputs for this section**: read the pumped discharge from the per-pump flow ledger `result/structures/pump000n.csv` (mean discharge Q since the previous line, cumulative volume V, target discharge, reference values). The transfer does not cross a transect. The effect also shows as the drop of `H0001...` upstream and, when draining out of the domain, as the decrease of S in the log ([Output and monitoring](#output-and-monitoring)).

## Culverts (&list_struct_culvert)

Three-regime discharge law and basis of the coefficients: [supplement](hydraulics.md#2-culverts-sluices).

A buried conduit of rectangular cross section B x D crossing an
embankment, road, or levee. It is **bidirectional**: flow goes from the
higher water level side to the lower, and reverses automatically if the
levels flip. Sluice pipes and sluice gates are expressed with the gate
extension.

```
&list_struct_culvert
  culv_in_cell(:,1,1)  = 150, 60    ! upstream-side cell
  culv_out_cell(:,1,1) = 152, 60    ! downstream-side cell
  culv_width(1)  = 2.0              ! section width B (m) (mandatory)
  culv_height(1) = 2.0              ! section height D (m) (mandatory)
  culv_zin(1)  = 12.50              ! upstream invert elevation (m) (mandatory)
  culv_zout(1) = 12.30              ! downstream invert elevation (m) (mandatory)
  culv_length(1) = 25.0             ! conduit length (m) (default 0 = no friction loss)
/
```

The discharge law switches continuously among three regimes depending
on the water levels: no flow -> free surface (Honma weir formula) ->
full conduit (orifice + conduit friction).
The weir coefficient can be changed with `culv_cw` (default Honma's 0.35; the
submerged-overflow coefficient changes in the same ratio). The difference from the
formulas for water flowing down stairs into underground spaces (the step-drop formula
and others) is in the [explanation](hydraulics.md#2-culverts-sluices).

Choose the entrance loss coefficient `culv_ce` for the shape of the inlet (0.7 for wingwalls parallel to the flow, for
example; the [explanation](hydraulics.md#2-culverts-sluices) has a table). For a short culvert with a headwater above 1.5
barrel heights, the discharge is too high and the headwater too low. The example
[culvert_flume](../../../examples/culvert_flume/en/README.md) shows the difference from flume experiments and how to adjust
the coefficients.

**Sluice pipes and sluice gates (gate extension)**

```
  culv_flap(2) = 1                  ! flap gate (unpowered backflow prevention valve)
  culv_gate_ref(2) = 1              ! reference of the opening rule (0: in side, 1: out side = river side)
  culv_gate_rule(:,1,2) = 8.0, 1.0  ! (reference water level m, opening 0-1)
  culv_gate_rule(:,2,2) = 8.5, 0.0  ! closes between river levels 8.0 and 8.5 m
/
```

**Driftwood jam at the inlet (culv_jam)**

```
  culv_jam(1) = 1                   ! put the loss of the wood jammed at the inlet into the discharge law
/
```

When used with the [Driftwood](driftwood.md) module, a culvert with `culv_jam(n) = 1` loses
discharge to the wood piled up at its inlet. A culvert passes no driftwood, so of the moving
driftwood in the cell group on the side it is drawing from (`culv_in_cell` in forward
flow, `culv_out_cell` in reverse flow), the same share as the water drawn by the culvert
becomes jammed wood `wj`. From the solid volume
$`V_j`$ (m³) of the jam in the cell group on the higher-water side, a loss coefficient
$`C_A = 2\kappa_0 V_j/(BD)`$ is formed; the free-surface (weir) discharge is multiplied by
$`(1 + C_A/3)^{-3/2}`$ and $`C_A`$ is added to the sum of losses of the full conduit
($`\kappa_0`$ is the drag coefficient of a driftwood jam, set by `dw_dlog`, `dw_jamcd` and
`dw_jamphi` of the driftwood module; the formula, orders of magnitude and what it cannot do are
in [the driftwood chapter](driftwood.md#capture-and-jamming-at-structures-fn_dwtrap), the
discharge law in [the supplement](hydraulics.md#2-culverts-sluices)).

- It cannot be used unless the driftwood module (`fn_driftwood`) is enabled (the run stops at
  initialisation with an error). With `f_dwjam = 0` of the driftwood module the jam is a ledger
  only and the discharge is not reduced.
- Without a jam (including `culv_jam = 0`), the discharge is bit-identical to the law without
  this option.
- What jams at the inlet is, of the wood in the intake cell group, the share of the water
  drawn by the culvert. Where all the water of the cells heads for the culvert (just upstream
  of the outlet of a slit dam, the mouth of a buried conduit), all the wood that arrives jams;
  where the culvert draws part of the main flow (a sluice pipe, an intake), only the share of
  the water drawn jams.

Constraints: cannot connect to pond cells. The downstream side cannot
be omitted (no out-of-domain drainage; use a pump for that). The
transfer carries no sediment (it passes only the water and the dissolved
water-quality substance) and does not register on flux transects (record)
(this "passes no sediment" property can be used to approximate the outlet
of an open-type check dam - see the sabo-facilities paragraph in
[Sediment and landform change](geomorph.md)). A cross section too large for the grid spacing
(conveyance on the order of cell area x depth) makes the receiving side
diverge -- use realistic dimensions.

There is also a limit for the time step. The volume moved in one step is at most half the volume that levels the water on
the two sides. With one cell of area A on each side, a discharge Q at a difference of level Δη needs a time step of
A Δη / (4Q) or less (0.83 s for 10 m cells, 0.5 m and 15 m³/s). With a larger time step the discharge drops without a
warning.

| Parameter | Default | Meaning |
|---|---|---|
| culv_in_cell(:,k,n) | -- (mandatory) | Set of upstream-side cells (i, j) (either this or fn_culv_in_cell) |
| culv_out_cell(:,k,n) | -- (mandatory) | Set of downstream-side cells (i, j). Cannot be omitted (no out-of-domain) |
| culv_width(n) | -- (mandatory) | Section width B (m) |
| culv_height(n) | -- (mandatory) | Section height D (m) |
| culv_zin(n) / culv_zout(n) | -- (mandatory) | Upstream and downstream invert elevations (m) |
| culv_length(n) | 0 | Conduit length L (m). 0 = no conduit friction loss |
| culv_manning(n) | 0.02 | In-conduit Manning roughness n |
| culv_ce(n) | 0.5 | Entrance loss coefficient. The [explanation](hydraulics.md#2-culverts-sluices) has the values for each shape of the inlet |
| culv_cw(n) | 0.35 (Honma) | Free-overflow weir coefficient C. The submerged-overflow coefficient is C × 0.91/0.35 (continuous at the switch). (0, 1] |
| culv_flap(n) | 0 | 1: flap gate (an unpowered check valve blocking reverse flow out -> in) |
| culv_gate_rule(:,k,n) | none | Gate opening polyline (reference water level eta m, opening 0-1). Omitted = always fully open. The opening is a linear multiplier on the discharge |
| culv_gate_ref(n) | 1 | Reference cell of the opening rule (0: in-side representative, 1: out-side representative = river side, 2: the cell given by `culv_gate_cell`) |
| culv_gate_cell(:,n) | — (required with ref = 2) | Reference cell (i, j) for `culv_gate_ref = 2`, inside the region mask. In MPI the value of the rank holding the cell is shared with all ranks |
| culv_jam(n) | 0 | 1: put the loss of the driftwood jammed at the inlet into the discharge law (needs the [Driftwood](driftwood.md) module) |
| fn_culv_in_cell(n) / fn_culv_out_cell(n) | "" | File specification of the cell sets (from dir_data; each line "i j") |

**Outputs for this section**: read the throughput from the per-culvert flow ledger `result/structures/culvert000n.csv` (signed; reverse flow is negative). Check the three regimes from the relation between that discharge and the levels of the representative cells on the two sides (`ref_in` and `ref_out` of the ledger). The transfer does not cross a transect ([Output and monitoring](#output-and-monitoring)). The jam at the inlet with `culv_jam = 1` is read from `Wj0001...` of the driftwood module (`f_out_wj = 1`) and from `trap_m3` and `vol_jam_m3` of `driftwood.csv`.

## Diversions (&list_struct_diversion)

A **one-way, passive** withdrawal from an intake cell set to out of the
domain (inter-catchment diversion = the main use) or to a delivery cell
set (intake weirs, diversion channels).

```
&list_struct_diversion
  div_in_cell(:,1,1) = 80, 30       ! intake cell (just upstream of the weir)
  div_rule(:,1,1) = 10.2, 0.0       ! rating of (water level eta m, discharge m3/s)
  div_rule(:,2,1) = 10.8, 20.0
/
```

- Operation is either `div_q0(n)` (constant) or `div_rule` (a rating on
  the water level eta of the representative intake cell), one or the
  other. The reference is the water level eta only.
- The difference from a pump is **passivity**: when a delivery target
  is specified, the diversion stops automatically if the delivery-side
  water level is at or above the intake side (gravity cannot climb). To
  force the transfer, use a pump.
- **A rating curve at the downstream end**: take the cells at the downstream end of a river as intake cells, omit the
  delivery cells and give the stage-discharge relation in `div_rule`: the water leaves by that curve (the
  [boundary conditions](boundary.md) have no rating-curve type). The discharge is divided equally among the intake cells
  and no cell gives more water than it holds, so choose low cells that stay under water when the stage falls ([Test 7](../../../examples/ea_2d_benchmark/test7/en/README.md)
  of the example ea_2d_benchmark).

| Parameter | Default | Meaning |
|---|---|---|
| div_in_cell(:,k,n) | -- (mandatory) | Set of intake cells (i, j) (either this or fn_div_in_cell) |
| div_out_cell(:,k,n) | none | Set of delivery cells (i, j). Omitted = diversion out of the domain. When given, the diversion stops automatically while the delivery-side level is at or above the intake side |
| div_q0(n) | -- | Constant discharge at all times (m3/s). Exactly one of this or div_rule is mandatory |
| div_rule(:,k,n) | -- | Intake rating polyline (water level eta of the representative intake cell m, discharge m3/s). Exactly one of this or div_q0 is mandatory |
| fn_div_in_cell(n) / fn_div_out_cell(n) | "" | File specification of the cell sets (from dir_data; each line "i j") |

**Outputs for this section**: read the diverted discharge from the per-diversion flow ledger `result/structures/diversion000n.csv`. The transfer does not cross a transect ([Output and monitoring](#output-and-monitoring)).

## Dams and lakes (&list_struct_dam)

Operation rules (constant, rate cut, rating, orifice, square-root law, emergency ramp, restricted level, regulation start flow, record time series): [supplement](hydraulics.md#4-operation-of-dams-and-lakes).

A bucket model in which the cells of the **water surface (capture
set)** absorb all arriving water every step into storage, and release
it to the outlet cells according to an operation rule (the flow and
backwater on the impounded surface are not solved). Not only dam
reservoirs but **general lakes** (natural lakes, lagoons, regulating
ponds, and lake groups sharing one water level) are handled by the
same mechanism. When [water quality](wq.md) is enabled, storage lakes
act as completely mixed reservoirs and the released water carries the
storage concentration M/V (see "Reservoirs and retention ponds" in the
wq chapter).

**The water surface is specified in one of three ways** (per number n):

- `dam_in_cell` (namelist) / `fn_dam_in_cell` (file) -- suited to the
  capture band of a dam (a line crossing just upstream of the dam
  body).
- **`fn_dam_map` (lake-number raster; one file shared by all lakes)**
  -- suited to lakes resolved by the raster. Values <= 0 = no lake
  (negative GIS nodata is ignored), value n = the surface of structure
  n. Painting the same number on detached water bodies makes a **lake
  group sharing one water level**.

**Note on diagonal leakage**: the ENC grid exchanges water through
diagonal links too, so wherever the capture set is connected only
diagonally (e.g. a one-cell-wide diagonal line), water can slip
through a diagonal link whose both ends are outside the set. Specify
capture lines **4-neighbor connected** (no diagonal-only corners); the
program does not check this -- it is the user's responsibility.

![Specifying the lake surface (capture set): a 4-connected capture line, a line connected only diagonally, and the lake-number raster fn_dam_map](../../figs/structure_capture_en.svg)

**Figure 3:** Specifying the lake surface (capture set) (schematic). (a) With a capture line forming a 4-connected
staircase, every diagonal link runs into a capture cell. (b) With a line connected only diagonally, water passes
uncaptured through the diagonal links that join the cells on the two sides of the line (the same as the
one-cell-thick diagonal wall in [Eight and four neighbours](connectivity.md#5-the-flip-side-of-the-8-neighbourhood-and-its-limits)).
(c) In `fn_dam_map`, the cells of value n are the surface of structure n; painting the same number on separate water
bodies makes a lake group that shares one level. Water arriving in a capture cell goes entirely into the lake storage
every step, and the flow on the lake surface is not solved.

```
&list_struct_dam
  fn_dam_map = "lake_map.txt"       ! lake-number raster (used by lake 2)
  ! dam 1: HV curve + constant-rate cut (capture line via the namelist)
  dam_in_cell(:,1,1) = 120, 44      ! capture band (a column crossing the river; allow margin beyond the wetted width)
  dam_in_cell(:,2,1) = 120, 45
  dam_in_cell(:,3,1) = 120, 46
  dam_out_cell(:,1,1) = 123, 45     ! outlet cell (the channel just downstream of the dam body)
  dam_hv(:,1,1) = 320.0, 0.0        ! HV curve: (water level m, storage volume m3)
  dam_hv(:,2,1) = 355.0, 1.5e7      !   at least 2 points: minimum level and surcharge
  f_dam_mode(1) = 2
  dam_rate(1) = 0.3                 ! constant-rate cut (release ratio 30%)
  dam_h_init(1) = 340.0             ! initial level (default = minimum level = empty)
  ! lake 2: raster surface + natural regulation (H-Q rating), auto linear HV
  dam_hmin(2) = 81.0                ! lower bound level (insensitive if below the normal level)
  f_dam_mode(2) = 3
  dam_hq_rule(:,1,2) = 84.0, 0.0    ! (level m, release m3/s); the level of Q=0
  dam_hq_rule(:,2,2) = 86.0, 400.0  !   = outlet river sill ~ the normal level
  dam_h_init(2) = 84.2              ! initial level = the normal level
  dam_out_cell(:,1,2) = 210, 95     ! the most upstream cell of the outlet river
/
```

**Operation modes (f_dam_mode)**

| Value | Operation | Parameters |
|---|---|---|
| 1 | constant release | dam_q0 (m3/s). With the restricted level dam_hlim it is the constant-release method (see [operating rules from practice](#operating-rules-from-practice-modes-1-and-2) below) |
| 2 | constant-rate release (inflow x r) | dam_rate (0-1). **r=1.0 is pass-through** (storage untouched, inflow = release; no HV needed). With the regulation start flow dam_qon, the release cap dam_qmax and the restricted level dam_hlim it takes the form of the constant-rate constant-release method up to the peak (same section) |
| 3 | natural regulation (level-release rating) | one of the following (in priority order): (a) polyline dam_hq_rule (b) orifice dimensions dam_ori_width/height/zbase (c) design maximum release dam_qmax (auto-built with the sqrt law; needs a surcharge level) |
| 4 | release time series (replaying records) | dam_qout_val(:,k,n) = time (min), release (m3/s), or the file fn_dam_qout_val(n) (see [replaying operation records](#replaying-operation-records-modes-4-and-5) below) |
| 5 | water-level time series (replaying records) | dam_h_val(:,k,n) = time (min), level (m), or the file fn_dam_h_val(n) (same section) |
| 6 | external operation (BMI) | the release is given from outside as the BMI target release. dam_q0 = the first target (0 when omitted) (see [external operation](#external-operation-mode-6) below) |
| none (and no release cells) | **level-held lake**: all inflow vanishes; the level stays at dam_h_init (not lowered even by evaporation). A "large water surface not solved" = the inland version of the sea mask | dam_h_init (mandatory) |

**How to give HV (level-storage)**

| Given | Behavior |
|---|---|
| dam_hv (polyline) | The HV curve from references is used as is (for dams). At least 2 points = minimum level and surcharge |
| dam_hmin (+ optional dam_hsur) | **A linear HV is built automatically**: V(H) = A x (H - dam_hmin), A = number of capture cells x cell area. For lakes painted on the raster (no bathymetry data needed). Omitting dam_hsur = no upper bound (no spill; mandatory for modes 1, 2 and the sqrt law) |
| neither | Accepted only for pass-through (f_dam_mode=2, dam_rate=1.0) and level-held lakes; anything else stops with an error |

All levels are **absolute elevations**. With the linear HV the level
dynamics depend only on the surface area A and H; dam_hmin is just a
constant shift that places "the floor below which release cannot draw"
-- so for a lake of unknown depth, **any value safely below the normal
level (e.g. normal level - 5 m) suffices** (the result is insensitive
to it as long as the floor is not hit).

![Level bands of a dam or lake (surcharge level, emergency-release start, restricted level, minimum level, dead storage) and the ramp of the emergency release](../../figs/structure_levels_en.svg)

**Figure 4:** Level bands and the emergency release. (a) Schematic long section of a lake. How the release is set
changes from band to band. The restricted level `dam_hlim` is the floor of the
[operating rules from practice](#operating-rules-from-practice-modes-1-and-2). (b) Release against storage for an
inflow of 1000 m³/s (formula values). In modes 1 and 2, the release approaches the inflow linearly from the rule value
while the storage goes from the emergency-release start to the surcharge level. It is proportional to the storage,
so with a curved HV relation it is not linear in the level. Modes 3 to 6 have no emergency release.

- **Emergency release** (modes 1, 2): when the storage level exceeds
  `dam_tadashigaki` (default = minimum + 0.9 x (surcharge - minimum)),
  the release ramps up toward the inflow over the interval up to the
  surcharge level. Any excess above the surcharge spills automatically.
- The initial level is `dam_h_init` (default = minimum level = empty;
  for multi-purpose dams specify the restricted level explicitly; in
  mode 5 the default is the value of the level series at the start
  time). Water below the minimum level is dead storage and cannot be
  drawn down. Mode 1, and mode 2 with `dam_qon`, keep releasing while
  the inflow is small and lower the reservoir to the floor. If the
  initial level is above the minimum level and `dam_hlim` (the
  restricted level) is not given, the reservoir is lowered to the
  minimum level before the flood (a `note:` is printed at start-up).
- At every recording time, (t, H, V, Qin, Qout, Qspill, Qgw) is
  written to `result/dams/dam0001.csv` (a level-held lake records Qin
  = the vanished volume; Qgw is the exchange of the groundwater-head
  forcing dam_gw, 0 when unused).
- **Evaporation**: with evapotranspiration ([fn_evap](forcing.md))
  active, the storage of the capture set evaporates cell by cell by
  the cell area, the same as ponds. Painting the surface on the raster
  makes the impounded area = number of cells x cell area, i.e. the
  real area (to evaluate open-water evaporation for a capture-line
  dam, also switch to painting the surface).
- Constraints: neither the surface nor the outlet cells can be
  combined with ponds or channel-width cells. A multi-cell release is
  divided equally by the number of cells (cells may be far apart).

### Operating rules from practice (modes 1 and 2)

Of the flood-control methods for Japanese dams (the MLIT technical
standards for river and sabo works, planning, technical materials; see the
references of the [supplement](hydraulics.md#4-operation-of-dams-and-lakes)),
the constant-release method and the constant-rate constant-release method
are represented in a form that keeps no past state (no history).

- `dam_hlim(n)` (restricted level, elevation m): rule releases never lower
  the reservoir below this level (the floor). It corresponds to the lower
  end of the flood-control capacity (the flood-storage preparation level).
  Default: the minimum level (as before, release down to the dead storage).
  It must be below the emergency-release start level.
- `dam_qon(n)` (regulation start flow Qon, m3/s, mode 2): while the inflow is
  at or below it, the target is Qon -- at the floor the inflow passes through
  and the level is held; above the floor the reservoir is brought back to the
  floor at Qon.
- `dam_qmax(n)` (in mode 2, the release cap Qmax, m3/s; needs a surcharge level).

| Setting | Release Q above the floor | Release at the floor |
|---|---|---|
| mode 1 + dam_hlim (constant-release method) | Q0 = dam_q0 | min(inflow, Q0). An inflow below Q0 passes through |
| mode 2 + dam_qon (+ dam_qmax) (constant-rate constant-release method up to the peak) | Qon if inflow <= Qon; min(Qon + r(inflow - Qon), Qmax) if inflow > Qon | min(inflow, the value on the left) |

```
  ! multi-purpose dam: hold the restricted level 345 m; once the inflow exceeds
  ! 300 m3/s, add 40% of the excess to the release (at most 600 m3/s)
  f_dam_mode(1) = 2
  dam_rate(1) = 0.4
  dam_qon(1) = 300.0
  dam_qmax(1) = 600.0
  dam_hlim(1) = 345.0
  dam_h_init(1) = 345.0
```

![Inflow against release for the constant-release method and the constant-rate constant-release method, and the release and storage when the formula is applied to a triangular inflow](../../figs/structure_release_en.svg)

**Figure 5:** Release under the operating rules from practice. (a)(b) Inflow against release (formula values; mode 2
uses the settings of the example above). The solid line is the release above the floor and the dashed line the
release on the floor. While the inflow exceeds the rule value, the difference is stored; when the inflow falls below
it, the release above the floor stays at that value and brings the reservoir back to the floor. (c) The formula of
(b) applied to a triangular inflow (peak 900 m³/s); this is not an ENCflow result. After the peak the release keeps
following the formula and decreases, so more water than under the real rule, which releases a constant after the
peak, is stored by the shaded amount (the first item of "What it cannot do" below).

**What it cannot do (limits)**

- The "constant release after the inflow reaches its peak" of the
  constant-rate constant-release method is not represented (detecting the
  peak needs history). After the peak the release keeps following the
  formula and decreases, so more water is stored than under the real rule
  (the reservoir level comes out higher).
- The release that brings the reservoir back to the restricted level after
  a flood is approximated by Qon (mode 2) or Q0 (mode 1). Limits on how fast
  the release may increase, gate-operation intervals and operations that
  watch the level at a downstream reference point are not represented.
- Switching between flood-season and non-flood-season restricted levels,
  preliminary or pre-flood release (release in advance based on a flood
  forecast) and the variable-rate method are not available.
- The emergency release (abnormal-flood operation) remains the linear
  ramp of storage approximation.
- The form of the formula (the rate applied to the excess over the start
  flow, continuous at the start flow), the simplification without the
  post-peak constant release, bringing the reservoir back at Qon after a
  flood, and the cap Qmax are choices of this project (original). The
  source defines the methods in words.

### Replaying operation records (modes 4 and 5)

To reproduce a past flood, give the recorded release or reservoir level as
it is. The time series uses the same format as the boundary conditions: a
polyline of (time (min), value) in the namelist, or a file (each line
"time(min) value", relative to dir_data; the file takes precedence). The
time is the model time t in minutes (convert calendar dates beforehand),
and the value at the end time of each step is taken by linear
interpolation (end values hold outside the range). Repeating a time point
makes the value change in a step at that time (step changes of gate
operations).

- **Mode 4** (`dam_qout_val` / `fn_dam_qout_val`): the release of each step =
  the release at that time. Downstream receives the recorded release. The
  reservoir level is a result of the computation, and its difference from
  the record shows the accumulated error of the model inflow (a check of the
  upstream side). Give the recorded value as the initial level `dam_h_init`
  (if omitted, the run starts empty and a `note:` is printed at start-up).
- **Mode 5** (`dam_h_val` / `fn_dam_h_val`): the release makes the storage at
  the end of each step equal to the storage of the target level (release =
  inflow - change of the target storage). The reservoir state matches the
  record, and the upstream error goes downstream through the release. When
  the inflow is not enough for a rising target, the release is 0 and the
  level falls below the target. If `dam_h_init` is omitted, the run starts
  from the value of the series at the start time. Give levels between the
  minimum level and the surcharge (out-of-range values stop with an error).

```
  ! dam 1: the recorded release (each line of the file: "min m3/s")
  f_dam_mode(1) = 4
  fn_dam_qout_val(1) = 'dam1_qout.txt'
  dam_h_init(1) = 352.4             ! recorded initial level
```

- Intervals where the recorded release could not be met (the dead storage
  was reached) show up as Qout in the CSV below the given value. Any excess
  above the surcharge becomes the forced spill (Qspill).
- The emergency-release ramp is not applied (it is contained in the record;
  writing `dam_tadashigaki` stops with an error).
- Mode 4 can also be used by additional release works of `dam_lake` (records
  of intake, for example). A lake in mode 5 cannot be referenced by additional
  release works (two operations would decide the same level; give the total
  recorded release to the lake itself).
- As long as the model inflow differs from the record, the reservoir level
  departs from the record in mode 4 and the release departs in mode 5. Choose
  which one to match to the record by what you want to reproduce (the flow
  downstream or the state of the reservoir).

### External operation (mode 6)

The release is given from outside instead of by an operating rule of the
model. A caller such as Python sets the BMI target release
([dams in BMI](../../../bmi/README.en.md#dam-reservoir-quantities-and-external-operation)).
Rules that the built-in operating rules cannot express — rules that remember
an earlier state (such as a limit on how fast the release may rise or fall),
pre-releases based on forecast rainfall, coupling with other models, trials
for optimizing the operation — are written in the caller's program.

- The target release (m3/s) lasts until the next set. Until the first set,
  the dam releases `dam_q0` (0 when omitted).
- The actual release is limited to the part of the storage of that step
  (inflow included) above the dead storage. What exceeds the surcharge
  becomes the forced spill (Qspill). Check with Qout in the CSV (or through
  BMI) whether the target was met.
- The emergency-release ramp is not applied (writing `dam_tadashigaki` stops
  with an error). Without `dam_h_init` the reservoir starts empty (a `note:`
  is printed at start-up).
- The target is not saved; saving it is the caller's responsibility. To
  operate across a restart, the caller saves the target and the state of its
  controller and sets the target again right after the restart (until it is
  set, the dam releases `dam_q0`). Run with `encflow` without BMI, the dam
  releases the constant `dam_q0` (a `note:` is printed at start-up).
- Mode 6 can also be used by additional release works of `dam_lake`. Only the
  dams of the root grid (the parent of a nest) can be operated from outside;
  the dams of child grids are not supported (they are not exposed through
  BMI).

```
  ! dam 1: operated from outside (BMI; 5 m3/s until the first target)
  f_dam_mode(1) = 6
  dam_q0(1) = 5.0
  dam_h_init(1) = 352.4
```

The sample controller [bmi/python/dam_control.py](../../../bmi/python/dam_control.py)
gives a release that brings the storage back to its initial value, with a
cap and a limit on the rate of change (it remembers the previous target). It
is a sample and does not represent the operating rules of an actual dam. How
the release given from outside was decided is not kept in the outputs of
ENCflow, so keep the program of the rule together with the results.

### Which pattern needs which parameters (pattern guide)

| Pattern | Surface | HV | Operation | Level |
|---|---|---|---|---|
| **Dam** (design data available) | capture line (dam_in_cell etc.) | dam_hv (the HV curve from references) | f_dam_mode = 1 / 2 / 3 (for multi-purpose dams in modes 1 and 2, add dam_hlim = the restricted level) | dam_h_init = initial level (restricted level for multi-purpose dams; omitted = empty) |
| **Reproducing a past flood** (operation records available) | capture line | dam_hv | f_dam_mode = 4 (recorded release) / 5 (recorded level) | mode 4: dam_h_init = the recorded initial level. Mode 5: may be omitted (the start value of the record) |
| **Operated by an outside rule** (a Python controller, coupling with another model) | capture line | dam_hv | f_dam_mode = 6 + the BMI target release | dam_h_init = initial level |
| **Storage lake** (unknown depth is fine) | paint the surface in fn_dam_map | dam_hmin = about normal level - 5 m | f_dam_mode = 3 + dam_hq_rule (level of Q=0 = outlet river sill) etc. | dam_h_init = normal level |
| **Pass-through lake** (small lake / connecting water surface with negligible retention) | either | not needed | f_dam_mode = 2, dam_rate = 1.0 | not needed (holds no level state) |
| **Level-held lake** (large surface not solved / terminal lake) | fn_dam_map | not needed | none (no release cells) | dam_h_init = the fixed level |
| **Lake group sharing one level** (lagoon group / linked ponds) | paint the same number on several surfaces | any of the above | any of the above | any of the above |
| **Multiple release works** (weir + canal + intakes) | one on the lake itself (main release) | one on the lake itself | additional ones via dam_lake(n)=lake number + each own mode | on the lake itself |

The normal level is not a constraint but **an initial value
(dam_h_init) plus a maintaining mechanism (the rating)**: place the
rating's Q=0 level near the normal level and the lake settles there in
low flow. The flood response of a storage lake is naturally expressed
as the storage attenuation A dH/dt = Qin - Q(H), so **using
pass-through (rate=1.0) for a large lake is inappropriate** (the flood
wave would be transmitted without attenuation).

### Multiple release works (dam_lake)

To give one lake several releases with different operations (e.g. Lake
Biwa's Seta weir + the Sosui canal + intakes), use a **referencing
structure** `dam_lake(n) = m`: structure n has no surface of its own
and draws from the storage of lake m with **its own operation mode and
release cells**.

```
  ! an additional release work of lake 2 (the example above): constant canal intake
  dam_lake(5) = 2                   ! draws from the storage of lake 2
  f_dam_mode(5) = 1
  dam_q0(5) = 15.0                  ! constant 15 m3/s
  dam_out_cell(:,1,5) = 150, 120    ! the inlet cell of the canal
/
```

- The referenced lake m must be a **lower-numbered lake with a main
  release** (its own mode and release cells); level-held lakes,
  pass-through lakes, and referencing structures cannot be referenced.
  Draws are applied sequentially in structure-number order (earlier
  structures draw first), and the surcharge spill goes out through the
  main release.
- The HV and levels are shared with lake m (dam_hv / dam_hmin /
  dam_h_init cannot be written on the referencing structure).
  `dam_tadashigaki(n)` can be given per release work (default = the
  lake's default).
- The CSV (`result/dams/dam0005.csv` etc.) records the referencing
  structure's own Qout and the lake's H and V after the draw (the Qin
  column is 0; the header carries the referenced lake number as
  `# lake =`).

### Forcing the groundwater head to the lake level (dam_gw)

Specifying `dam_gw(n) = 1` **fixes the groundwater head to the lake
level** on the surface cells of lake n (a Dirichlet boundary). Use it
to solve the exchange between the lake and the aquifer -- groundwater
levels in lakeside lowlands, seepage into reclaimed land, and so on.
The **lateral groundwater flow f_gwlateral = 1** of fn_gwflow is
mandatory.

- For a storage lake the exchanged volume is automatically traded with
  the lake storage V (leakage to the groundwater lowers V; a higher
  groundwater head raises it. When the lake runs dry the forcing backs
  off automatically). For a level-held lake the level stays fixed and
  only the exchange is recorded (the same semantics as the sea mask).
- The exchange appears in the `Qgw` column of the CSV (m3/s; positive
  = lake to groundwater). This column is always written for every
  dam/lake and stays 0 without dam_gw.
- The exchanged volume is the change of the groundwater amount of the
  lake cells (per cell area) times the cell area, not multiplied by the
  building porosity gv (differences from earlier versions are in
  [the table of the supplement](hydraulics.md#8-changes-that-altered-results-for-comparing-with-earlier-versions)).
- Approximation: the groundwater head saturates at the ground surface
  (the excess pressure of the lake depth is not represented). At the
  start of a run an initial filling saturates the soil of the surface
  cells with lake water (for a storage lake this is real water taken
  from V).
- Combined with evapotranspiration, groundwater evaporation at the
  surface cells is replenished from the lake at the next forcing, so
  the lake effectively supplies the evapotranspiration through the
  groundwater.

| Parameter | Default | Meaning |
|---|---|---|
| dam_in_cell(:,k,n) | -- | Cells (i, j) of the surface (capture set). Mandatory through one of the three ways (fn_dam_in_cell / fn_dam_map) |
| fn_dam_map | "" | Lake-number raster (one file shared by all lakes; from dir_data). <= 0 = none, value n = the surface of structure n |
| dam_out_cell(:,k,n) | none | Set of release cells (i, j). **Omitted = a level-held lake** (inflow vanishes, level fixed) |
| dam_hv(:,k,n) | -- | HV curve (water level m, storage m3). At least 2 points (minimum level and surcharge). Monotonically increasing in both level and storage. Exclusive with dam_hmin |
| dam_hmin(n) | -- | Lower-bound level of the auto linear HV (elevation m). The alternative to dam_hv. Surface area = number of capture cells x cell area |
| dam_hsur(n) | none | Surcharge level of the auto linear HV (elevation m). Omitted = no upper bound (no spill). Mandatory for modes 1, 2 (except pass-through) and the sqrt law |
| f_dam_mode(n) | -- | Operation mode. 1: constant release, 2: constant-rate cut, 3: natural regulation, 4: release time series, 5: water-level time series, 6: external operation (BMI). None + no release cells = a level-held lake |
| dam_lake(n) | 0 | >0: lake reference (structure n is an additional release work drawing from the storage of lake m=dam_lake(n) with its own rule and release cells). The referenced lake must be a lower-numbered lake with a main release. No surface / dam_hv / dam_hmin / dam_h_init on the referencing structure |
| dam_gw(n) | 0 | 1: fix the groundwater head to the lake level on the surface cells (see "Forcing the groundwater head" above). Requires f_gwlateral=1 of fn_gwflow. Not allowed on pass-through lakes and referencing structures |
| dam_q0(n) | -- | Constant release of mode 1 (m3/s). Mandatory in mode 1. In mode 6, the release until a target is given from outside (0 or more; 0 when omitted) |
| dam_rate(n) | -- | Release ratio r of mode 2 (0-1). Mandatory in mode 2. 1.0 = pass-through |
| dam_qon(n) | none | Regulation start flow of mode 2 (m3/s, 0 or more). At or below it the target is dam_qon (at the floor the inflow passes through); above it, dam_qon + r(inflow - dam_qon). Writing it for modes other than 2 stops with an error |
| dam_hlim(n) | minimum level | Restricted level (elevation m; modes 1, 2). Rule releases never lower the reservoir below it. At or above the minimum level and below the emergency-release start level. Writing it for modes other than 1, 2 stops with an error |
| dam_qout_val(:,k,n) | -- | Mode 4: release time series (time min, m3/s). 0 or more. Times must not decrease (repeating a time makes a step). Either this or fn_dam_qout_val is mandatory in mode 4 |
| fn_dam_qout_val(n) | "" | Mode 4: file of the release time series (relative to dir_data; each line "time(min) release(m3/s)"). Takes precedence over dam_qout_val |
| dam_h_val(:,k,n) | -- | Mode 5: water-level time series (time min, elevation m). Between the minimum level and the surcharge. Either this or fn_dam_h_val is mandatory in mode 5 |
| fn_dam_h_val(n) | "" | Mode 5: file of the water-level time series (relative to dir_data; each line "time(min) level(m)"). Takes precedence over dam_h_val |
| dam_hq_rule(:,k,n) | -- | Mode 3(a): level-release polyline (m, m3/s). Levels monotonically increasing |
| dam_ori_width(n) / dam_ori_height(n) / dam_ori_zbase(n) | -- | Mode 3(b): orifice width B (m), height D (m), and invert elevation (m). Specify the three together |
| dam_ori_ce(n) | 0.5 | Entrance loss coefficient of mode 3(b) |
| dam_qmax(n) | -- | Design maximum release (m3/s). Mode 3(c): the release at surcharge, auto-building the sqrt law Q(H)=Qmax*sqrt((H-invert)/(Hsur-invert)) (needs a surcharge level). Mode 2: the release cap (at least dam_qon; needs a surcharge level) |
| dam_zbase(n) | minimum level | Invert elevation of the mode 3(c) sqrt law (m). Below the surcharge level |
| dam_tadashigaki(n) | minimum + 0.9 x (surcharge - minimum) | Start level of the emergency release (m; modes 1, 2). Strictly between the minimum and surcharge levels. Writing it for modes 4, 5, 6 stops with an error |
| dam_h_init(n) | minimum level (empty). In mode 5 the value of the series at the start time | Initial water level (m). Between the minimum level and the surcharge. For a level-held lake, the fixed level (mandatory) |
| fn_dam_in_cell(n) / fn_dam_out_cell(n) | "" | File specification of the cell sets (from dir_data; each line "i j") |

`dam_area` (direct specification of the impounded area) is a retired name;
specifying it stops the run with a namelist read error (evaporation is
evaluated on the cell area; delete it).

**Outputs for this section**: the per-structure `result/dams/dam000n.csv` (H, V, Qin, Qout, Qspill, Qgw) and the capture-zone storage `Hrs0001...` (`f_out_hrs=1`). Check the budget as ΔV = (Qin − Qout − Qspill − Qgw) × Δt − evaporation ([Output and monitoring](#output-and-monitoring)).

## Joining several floors (underground malls and parking garages)

To compute the flood on the ground together with the flooding of the floors of underground
malls, subway stations and underground parking garages, **place each floor at a separate
place on one grid and join the entrances of stairs and ramps by structures**. Each floor
consists of ordinary shallow-water cells, and water moves between floors only through the
structures (side-by-side layout; developer record §156). The idea is the same as earlier
analyses that solve the ground and each underground floor in plane 2D and join them at the
stairs (Takahashi et al. 1990 and others; [explanation](hydraulics.md#2-culverts-sluices)).

![Floors placed side by side on one grid and the stair weirs](../../../test/floors/en/figs/floors.webp)

**Figure 6:** The figure is from the verification case [test/floors](../../../test/floors/en/README.md).
(a) is one grid holding the ground, the first basement and the second basement side by side;
water passes only through the stairs (arrows). (b) is the volume on each floor, (c) the ratio of
the discharge through the stairs to Honma's formula, and (d) the relative difference of the floor
volumes from the analytical solution and the ODE.

The example [underground_mall](../../../examples/underground_mall/en/README.md) computes in this way a
river flood spreading from the streets on the ground to an underground mall, a subway station
(three floors) and an underground parking garage (two levels), and compares the runs with and
without flood barriers and with other weir coefficients and grid spacings.

**Building the grid**

- Make each floor a plan (block) of the same size and place the blocks side by side in the
  grid. Put the cells between blocks outside the region mask (about 2 cells). If the position
  within each block is the plan position of that floor itself, the cells above and below a
  stair correspond simply, and plotting is easy.
- The computation runs, row by row, over the cells between the first and the last active cell
  of the row (including the cells outside the region mask between them). When much of a floor's
  plan is unused, cutting each floor to the part in use and packing the floors together makes the
  run faster (the example underground_mall places the six cut-out floors in three columns).
- Give the elevation z of each floor as it is (−6 m for a first basement, for example). Walls,
  pillars and partitions go outside the region mask.
- To keep rain off the underground floors, set the underground blocks to 0 in a rainfall
  distribution (`fn_prmap` with `prtype = 2`).
- The type of an edge boundary (free outflow or long-wave radiation of `f_bc_*`) applies to the
  whole edge, so do not put active cells of the underground blocks in the rows or columns of an
  open edge (where there is no active cell, the edge acts like a wall).

**Stairs and entrances**: one culvert each.

| Parameter | Value to give |
|---|---|
| `culv_in_cell` | the cells of the ground (upper floor) in front of the entrance. The first one is the representative cell, whose level sets the discharge |
| `culv_out_cell` | the cells of the lower floor at the foot of the stairs |
| `culv_width` | width B of the stairs |
| `culv_height` | height D of the entrance opening (2–3 m; when the water never reaches it, the flow is always a free-surface weir) |
| `culv_zin` | crest of the entrance = ground elevation + step (or the top of a flood barrier when one is set) |
| `culv_zout` | floor elevation of the lower floor |
| `culv_cw` | weir coefficient (omitted: Honma's 0.35; the difference from the stair formulas of the literature is in the table of §2 of the [explanation](hydraulics.md#2-culverts-sluices)) |

The overflow depth above the crest of the entrance sets the inflow (free overflow of the Honma
formula). When the level on the lower floor rises above the crest of the entrance (for stairs
down from the ground, after the lower floor has filled up), the flow becomes submerged or
reverses. Stairs inside the building (from the first to the second basement, for
example) work the same way, with `culv_zin` at the upper floor (the floor itself when there is
no step). The inflow appears in the [flow ledger](#output-and-monitoring) of the structures, so
the discharge of each stair and the discharge per metre of width Q/B can be read.

**Ramps (slopes of parking garages)**: a ramp with a gradient of about 1/6 can be solved by
shallow-water cells, so place the cells of the ramp in the block of the lower floor (its top at
the ground elevation and its bottom at the floor) and join it to the ground only by a culvert at
the hump of the entrance (crest = ground elevation + hump height). The cells resolve the flow on
the ramp (supercritical).

**Drainage pumps**: a pump from the cells of the sump of the lowest floor (outlet on ground
cells or out of the domain).

**Ceilings (full floors)**: the shallow-water equations know nothing of a ceiling, so left as they are, after a
lower floor has filled up to its ceiling, storage that does not exist in reality builds up above it, and the
flooding of the upper floors is underestimated. Give the stair culverts a gate rule that closes with the water
level of the lower floor (`culv_gate_rule` of [culverts](#culverts-list_struct_culvert)), so that no more water
enters a full floor.

```
  culv_gate_ref(1) = 1                 ! the opening follows the level of the lower floor (outlet's representative cell)
  culv_gate_rule(:,1,1) = -3.10, 1.0   ! fully open up to 0.1 m below the ceiling of the lower floor (-3.0 m)
  culv_gate_rule(:,2,1) = -3.00, 0.0   ! closed at the ceiling
```

No more water enters a full floor, and the water collects on the floor above (in the case with three times the
inflow of the example underground_mall, the platform stops at its ceiling and the rest collects on the
concourse). While the level stays below the point where the closing starts (−3.10 m above), the opening is 1 and
the results are bit-identical to those without the rule. The closing starts a little below the ceiling so that
the gate opens and closes smoothly without oscillating.

For ramps (and stairs represented by sloping cells), the representative cell of the outlet is at the top of the
slope, higher than the ceiling of the floor below, so the level at the outlet cannot close the gate (it would stay
closed from the start and pass no water). Use `culv_gate_ref = 2` and `culv_gate_cell` to refer to a cell on the
flat floor of the lower floor. Place the reference cell on the floor away from the foot of the ramp (where the water
drops), where the water surface becomes flat as the floor fills.

```
  culv_gate_ref(12) = 2                 ! the opening follows the level of the cell culv_gate_cell
  culv_gate_cell(:,12) = 220, 29        ! a cell on the flat floor of the lower floor (parking garage)
  culv_gate_rule(:,1,12) = -1.10, 1.0   ! fully open up to 0.1 m below the ceiling (-1.0 m)
  culv_gate_rule(:,2,12) = -1.00, 0.0   ! closed at the ceiling
```

**What cannot be done, and cautions**

- The gate rule that closes at the ceiling only stops the inflow into a full floor. The flow pushed through a full
  floor to another exit (pressurized flow) and the air trapped in the high parts under the ceiling are not
  represented. A floor whose ceiling height varies from place to place (tunnels, for example) is closed only at the
  ceiling above the reference cell.
- Water dropping to the foot of the stairs is added to the outlet cells without momentum (the
  flow jetting out at the foot of the stairs is not represented).
- The stair inflow formulas of the literature scatter by about −27 to +18 %
  ([explanation](hydraulics.md#2-culverts-sluices) §2). The depth at the representative cell is
  lowered a little by the flow towards the entrance, so the discharge also depends on the grid
  spacing.
- The timing of opening and closing doors, shutters and flood barriers, the compression of air,
  and the evacuation of people are not represented.
- The underground floors are not at their geographic positions, so their coordinates (the
  georeference of GeoTIFF, measurements specified by real coordinates) do not match the
  geography. Specify measurements on underground floors by cell indices.
- Up to 50 culverts per type, and up to 999 cells per culvert.

## Rivers crossing at different levels (inverted siphons, aqueducts)

Where two rivers cross one above the other without meeting (one river passes under the other through a bottom
culvert or inverted siphon, or over it on an aqueduct, as at the crossing of the Shinkawa and the Nishikawa in
Niigata City), represent the crossing by **letting one river "jump" through a single culvert**. A cell can hold only
one water surface, so the crossing cells are given to one river (the river on the grid), and the other river (the
river through the culvert) moves its water from the cell A just before the crossing to the cell B just after it,
without passing the cells in between (developer.md §161).

![Layouts of rivers crossing at different levels: the correct layout, a wrong layout with direct contact, and a wrong layout with corner contact](../../figs/structure_crossing_en.svg)

**Figure 7:** Layouts of rivers crossing at different levels (schematic). (a) Correct layout: A and B are placed at the
two ends of the gap in river Y, which passes under, and separator cells that are not channel cells lie between them
and river X, which holds the crossing. The culvert moves water from A to B without passing the cells in between.
(b) When A and B touch X directly, the two rivers are connected, because no wall stands on an edge between two
channel cells (the wrong layout touch of [test/crossing](../../../test/crossing/en/README.md)). (c) Where the rivers
cross obliquely, a separator of one cell per column still lets A and B touch X at a corner, and the diagonal links mix
the water. Layouts that touch only at corners are not covered by the test.

**Which river goes on the grid**: the crossing cells belong to the river whose flow you want the grid to solve
(usually the larger river, or the river whose flooding you want to see). The other river goes through the culvert.
The choice does not depend on which river is physically on top.

| Parameter | Value to give |
|---|---|
| `culv_in_cell` | The cell A before the crossing (upstream side of the river passing under). The first cell is the representative cell, whose level sets the discharge |
| `culv_out_cell` | The cell B after the crossing (downstream side). Split it into several cells when the discharge is large (see the cautions below) |
| `culv_width` / `culv_height` | The cross-section B×D of the bottom culvert. For an aqueduct, the width B and a large D that never fills |
| `culv_zin` / `culv_zout` | The invert elevations of the inlet and the outlet |
| `culv_length` | The length of the bottom culvert (used for the friction loss when flowing full) |
| `culv_flap` | 1 to stop backflow from the downstream side (by default the flow goes both ways, from the higher level to the lower) |

```
&list_struct_culvert
  culv_in_cell(:,1,1)  = 101, 54     ! A, before the crossing
  culv_out_cell(:,1,1) = 105, 54     ! B, after the crossing
  culv_out_cell(:,2,1) = 105, 55
  culv_width(1)  = 10.0              ! width B (m)
  culv_height(1) = 4.0               ! height D (m)
  culv_zin(1)  = -1.20               ! inlet invert (m)
  culv_zout(1) = -1.30               ! outlet invert (m)
  culv_length(1) = 60.0              ! length of the bottom culvert (m)
/
```

(The cell indices and dimensions only show the format; they are not the data of a real structure.)

**What happens in each step**: the discharge Q is set from the levels at the representative cells of A and B (the
three regimes of [Culverts](#culverts-list_struct_culvert)); Q·Δt is taken from the cells of A (no more than the water
in A) and the same volume is added to the cells of B. No water enters the cells in between, so the water of the two
rivers does not mix. The volume taken and the volume added are the same, so the total water is conserved exactly
(also with MPI when A and B are handled by different ranks). The volume moved in one step is limited to the volume
that fills half the level difference between A and B, which prevents back-and-forth oscillation.

**What must be set**

- **Keep the two rivers apart on the grid**: the virtual levee walls of [Channels](channel.md) stand only between
  channel cells and non-channel cells, never on the edges between two channel cells. Put at least one non-channel
  cell between A or B and the cells of the crossing river. The ENC grid exchanges water with diagonal neighbors too,
  so **they must not touch diagonally either** (Figure 7 (c)). Make the ground elevation or the levee height (`fn_bank`, `bank0`) of
  the cells in between well above the expected water levels. The same applies when the rivers are represented by the
  terrain (DEM) without the channel model: the ground elevation of the cells in between separates the two rivers.
- **Put A and B at the two ends of the gap in the river passing under**: A is the dead-end cell on the upstream side,
  B the first cell on the downstream side. The water of the river passing under collects in A and reaches B only
  through the culvert.
- **Give the outlet enough area**: putting a discharge of design-flood size into a single cell can make the point
  source on the receiving side too large and the run diverge. Make `culv_out_cell` several cells across the width of
  the river (for the same reason, do not put a large cross-section on a very fine grid).

**Delay and storage (no tank needed)**: no water is stored in the culvert, and the water reaches B from A in the same
step. For a crossing a few tens of meters long this omission does not matter. For example, a bottom culvert 10 m wide,
5 m high and 50 m long holds 2,500 m³ (25 seconds of a discharge of 100 m³/s), and water at 2 m/s passes it in about
25 seconds as well. This is small against the hours over which a flood hydrograph changes, and it is lost in the
storage of the channel before and after the crossing. For your structure, estimate the volume in the conduit B·D·L and
the passage time L/v in the same way. When the volume in the conduit is several minutes of the discharge or more, as
for diversion tunnels several kilometers long, underground rivers or underground retention reservoirs, the delay and
storage do matter, and that is outside the representation of this section (no feature has yet been checked for that
use).

**What cannot be done, and limits of accuracy**

- **No momentum is carried**: water enters B without momentum, as if welling up. The velocity distribution just
  downstream of the crossing (the jet from the outlet) is not represented. Transects do not measure the discharge, so
  read the discharge through the crossing from the [flow ledger](#output-and-monitoring)
  `result/structures/culvert000n.csv`.
- **The discharge is set by the level at one representative cell**: the level at A drops a little below the mean of
  the pool because of the flow toward the inlet, and the discharge also depends on the grid spacing (0.4 % from the
  analytical solution in the underground test [test/floors](../../../test/floors/en/README.md)).
- **The approximation of an aqueduct is rough**: while the water surface is free, the discharge is set by the weir
  formula at the inlet and the friction in the trough is ignored. For a long aqueduct the discharge tends to be
  overestimated. The discharge law for a bottom culvert (a conduit that may flow full) is as in the
  [explanation](hydraulics.md#2-culverts-sluices).
- **Sediment and driftwood are not carried**: the culvert carries the water and the same fraction of
  [water-quality](wq.md) substances. Suspended sediment and driftwood stay on the side of A ("What a transfer carries"
  at the top of this chapter).
- **Sluice gates and pumping stations at the crossing are added separately**: a sluice is a gated culvert
  (`culv_gate_rule`, `culv_flap`), a pumping station is a pump.
- The two rivers cannot be given two water surfaces, one above the other, in the same cell.
- The verification case [test/crossing](../../../test/crossing/en/README.md) checks, with two rivers of still water, that
  the depth of the river occupying the crossing does not change, that the discharge follows the discharge law, and that
  the volume is conserved. In the bad examples lacking the separation (the river passing under touches the river at the
  crossing directly, or the levee is removed), the water of the two rivers mixes. Rivers with flow and the full-pipe
  regime are not checked (the discharge law including the full pipe is checked by
  [test/culvert](../../../test/culvert/en/README.md)). There is no example of a real crossing yet.

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| Hrs0001... | f_out_hrs = 1 | storage depth of ponds and of the capture zones of dams/lakes (m): the storage distributed over the capture set, not the lake level H |
| H0001... / E0001... | f_out_h / f_out_e | the effect of structures (drainage, conveyance, diversion, release) appears in the surface depth and level |

Structures themselves are not written as fields.

**Ledgers and log** (budget checks)

- Each dam/lake writes `result/dams/dam0001.csv` etc. at every record time:
  `t(hour), t(min), H(m), V(m3), Qin(m3/s), Qout(m3/s), Qspill(m3/s),
  Qgw(m3/s)` (header with number, operation mode and Vmin/Vmax; a
  referencing structure has `# lake =` with the lake number; a fixed-level
  lake records Qin = the lost volume; Qgw is the dam_gw exchange, 0 when
  unused).
- Each pump, culvert and diversion writes a flow ledger
  `result/structures/pump0001.csv`, `culvert0001.csv` or `diversion0001.csv`
  (numbered by its number n within its type) at every record time
  (`dt_recrd`): `t(hour), t(min), Q(m3/s), V(m3), Qtarget(m3/s), ref_in(m),
  ref_out(m)`.
  - `Q` is the mean discharge since the previous line (the difference of the
    volume actually transferred ÷ the elapsed time). When the intake side
    lacks water, it falls below the target.
  - `V` is the cumulative volume since the start of this run.
  - `Qtarget` is the target discharge of the last step (after the hydraulic
    law, the gate opening, the flap and the balance cap).
  - `ref_in` and `ref_out` are the reference values of the representative
    cells (the first cell of each set) at the last step: the water level η
    for culverts and diversions, and for pumps the intake-side value set by
    `f_ref` and `f_pump_src`, with `ref_out` = 0.
  - `Q`, `V` and `Qtarget` are signed, positive from the intake side to the
    outlet side (reverse flow through a culvert is negative).
  - The first line (the start time) is 0. A restarted run writes the ledger
    again from the restart time (and `V` counts from the restart time).
- The `t(hour)` and `t(min)` of the dam CSV files and of the discharge ledgers are written wider with 4 decimals when a
  very long time does not fit the width of 13 ([Input and output formats](io.md#output-file-scheme); differences from
  earlier versions in [the table of the supplement](hydraulics.md#8-changes-that-altered-results-for-comparing-with-earlier-versions)).
- Pumps draining out of the domain and fixed-level lakes remove water from
  the system, so S in Log.txt decreases; transfers inside the domain leave S
  unchanged.
- With water quality enabled, the substance taken out by pumps without an
  outlet and by out-of-domain diversions (together with that of the sinks of
  internal sources and of well pumping) accumulates in the `out_intake_g`
  column of `wq.csv` (no breakdown by structure; the ledger in
  [water quality](wq.md)).

**Measurements** (probe and transect columns)

- **Structure transfers do not cross a transect** (culverts, diversions and
  pumps move water directly between cells, and the water-quality load they
  carry does not appear in the transect L either). Read the throughput from
  the flow ledger above (for dams, Qout in the CSV).

**Restart**

- The storage of ponds and capture zones (hrs) is part of the core state
  save. Operation rules are functions of the current state (and, in the
  time-series modes, of the time) without history, so restart is
  unaffected (the time series are read again at restart).
- The target release of the external operation (mode 6) is not saved. A
  restart begins again from `dam_q0`. Saving the target and setting it again
  after the restart are the caller's responsibility.

**How to read and check**

- Dam budget: ΔV = (Qin − Qout − Qspill − Qgw) × Δt − evaporation. `Qspill`
  is the forced spill above surcharge, `Qout` the rule-based release.
- Check a pump by the levels downstream (a decrease of S when draining out
  of the domain) and upstream; check the three culvert regimes (free,
  submerged, full) by the relation between Q of the flow ledger and
  `ref_in` and `ref_out` ([explanation](hydraulics.md) §2).
- In the flow ledger, the difference of `V` = `Q` × the record interval. The
  increase of `V` of a pump draining out of the domain equals the decrease of
  S in Log.txt × the total area of the active cells (when no other water
  leaves the system).

## Format samples

Annotated examples of all four types:
[examples/List_samples/list_structure.txt](../../../examples/List_samples/en/list_structure.txt).
For levee overtopping and breach and channel conveyance, see the
[channel chapter](channel.md).

## Tests and examples

- [test/coastal_drain](../../../test/coastal_drain/en/README.md): drainage with a pumping station drawing directly from the conduit layer (`f_pump_src=1`) and an outfall into sea cells.
- [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md): a coastal town whose outfall is closed by a storm surge, compared with and without a pumping station drawing from the conduits (`f_pump_src=1`, discharging out of the domain).
- [test/floors](../../../test/floors/en/README.md): ground and underground floors placed side by side on one grid and joined at the stairs by culverts; checks that the target discharge of the flow ledger agrees with the weir formula (default and `culv_cw`), conservation of volume, closure of the ledgers, and that the volume on each floor agrees with the analytic drainage over a weir and the ODE of two weirs.
- [examples/underground_mall](../../../examples/underground_mall/en/README.md): the order in which a river flood spreads from the streets down stairs and ramps to the floors of an underground mall, a subway station and an underground parking garage, the effect of flood barriers (at every entrance, or with one missing), and the differences with the weir coefficient and the grid spacing.
- [test/damwq](../../../test/damwq/en/README.md): dam capture, constant release and reservoir storage coupled with water quality, checked against mass balances and analytical complete-mixing values.
- [test/damops](../../../test/damops/en/README.md): verification of dam operation rules. The constant-release method, the constant-rate constant-release form (restricted level, regulation start flow, release cap), the release and water-level time series and the release of additional release works match the formulas and series at every recorded row; the volume of the closed system is conserved; a restart continuation matches the straight run; settings that do not fit the mode stop at start-up.
- [test/bmi_dam](../../../test/bmi_dam/en/README.md): verification of the external operation (mode 6). A dam given, through BMI, the same release as a time series matches the time-series dam (mode 4) on every row; the target, level and release of the dam operated by the sample controller; a set for dams not in external operation is ignored; the volume of the closed system is conserved.
- [test/lake](../../../test/lake/en/README.md): verification of the lake features. The lake-number raster (`fn_dam_map`) and lists of cells give the same results; every recorded row of level-held lakes and of lakes with the linear HV (`dam_hmin`); the steady seepage, lake level and groundwater head between lakes joined by `dam_gw` and the lateral groundwater flow match the Dupuit solution; the total water of a closed system is conserved and the levels gather at the common level; a save and restart matches the straight run.
- [test/driftwood](../../../test/driftwood/en/README.md) (configuration 6): checks that the discharge of a culvert with `culv_jam = 1` agrees with the discharge law including the loss of the wood jammed at the inlet (both the weir and the full-pipe regimes), that the share jamming at the inlet agrees with the share of the water drawn by the culvert, and that the flow with `culv_jam = 0` and with `f_dwjam = 0` is byte-identical to a run without driftwood.
- [examples/culvert_flume](../../../examples/culvert_flume/en/README.md): discharge and headwater of a box culvert compared with flume experiments on 1:6 models and with the discharge coefficients of the U.S. Geological Survey; differences with the inlet shape, the entrance loss coefficient, the grid and the time step, and how to choose the coefficients.
- [examples/retention_basin](../../../examples/retention_basin/en/README.md): the drain gate of a retention basin as two culverts with flaps; the water of the basin returns to the river after the river level has fallen.
- Tests [7](../../../examples/ea_2d_benchmark/test7/en/README.md) and [8B](../../../examples/ea_2d_benchmark/test8b/en/README.md) of [examples/ea_2d_benchmark](../../../examples/ea_2d_benchmark/en/README.md): an opening in an embankment and a culvert as `&list_struct_culvert`; the rating curve at the downstream end of a river and the discharge from a manhole into the pipe downstream with `div_rule` of a diversion.
- [examples/detention_infiltration](../../../examples/detention_infiltration/en/README.md): detention ponds of development sites and a regional pond at the outlet as dams and lakes in mode 3 with an orifice (capture rows and release beside the stream). The orifice and the area are set by a storage calculation from the pre-development peak and the post-development runoff.
- [test/wqstruct](../../../test/wqstruct/en/README.md): checks that pumps (in the domain, out of the domain, from a pond, from the conduit layer), culverts (forward and reverse flow), diversions (in and out of the domain), sinks of internal sources and well pumping carry the water-quality substance with the water (water at 1 mg/L stays at 1 wherever it moves, closure of the ledger, `out_intake_g` = volume of water leaving the system × concentration).

## What it cannot do, and the limits of accuracy

Details for each type are in "What it cannot do (limits)" of the
[operating rules from practice](#operating-rules-from-practice-modes-1-and-2) for dams and lakes, in the sections on
[joining several floors](#joining-several-floors-underground-malls-and-parking-garages) and
[rivers crossing at different levels](#rivers-crossing-at-different-levels-inverted-siphons-aqueducts), and for the jam of
driftwood at culverts in [the driftwood explanation](driftwood_models.md#6-capture-and-jamming-at-structures) §6. Those
that concern the whole chapter are the following.

- **A transfer moves a volume of water**: the water entering the outlet side has no momentum, and a jet from the outlet is
  not represented. There is no travel time or storage in the pipe either; the transfer is completed within the step.
- **The discharge is set by the water level of the reference cells**: the flow laws ([the hydraulics supplement](hydraulics.md)
  §1 to §3) are evaluated with the water level (depth) of the reference cells on the intake and outlet sides, so the
  discharge depends on the grid spacing as far as the level drops in the flow towards the inlet (0.4 % from the analytic
  solution in [test/floors](../../../test/floors/en/README.md)). With several source cells, the discharge is divided equally
  by the number of cells, and what a cell cannot give is not drawn from the others (pumps, culverts and diversions alike).
- **The discharge of a deeply submerged short culvert is too high**: there is no formula for the state in which the flow
  contracted at the inlet sets the discharge (inlet control). Compared with flume experiments, the discharge is 0 to 20 %
  too high (means for each inlet shape) at headwaters above 1.5 barrel heights, and flooding upstream is underestimated
  (example [culvert_flume](../../../examples/culvert_flume/en/README.md)).
- **Operating rules depend only on present values**: the operating rules of pumps, gates and dams are functions of the
  present reference value (and of time in the time-series modes) and have no history. Operation with separate start and
  stop levels (hysteresis), a rule that releases a constant discharge after the peak, and releases in advance based on a
  flood forecast are not represented (except through [external operation](#external-operation-mode-6), which gives the
  release from outside).
- **Sediment, driftwood and debris are not carried**: a transfer carries only water and the water-quality substances in the
  same proportion (and the salt-water layer if specified); suspended sediment, driftwood and debris stay on the intake
  side ("What a transfer carries" at the beginning of this chapter). For substances that are mostly particulate, the load
  downstream of a structure is underestimated.
- **The sea and stacked water surfaces**: structure cells cannot be placed in the sea mask, and water sent to the sea is
  represented by discharge out of the domain (removed from the system). Two rivers cannot be held in the same cell as two
  stacked water surfaces.
- **What has been verified**: the tests check the operating rules of dams (damops) and external operation (bmi_dam), lakes
  (lake), the culvert flow law (culvert; the pipe, submerged-inlet and weir regimes) and the loss from driftwood at the
  inlet (configurations 6 to 6h of driftwood), the discharge of stairs (floors), crossings (crossing; still rivers only),
  the transfer of substances (wqstruct, damwq) and pumping stations drawing from conduits (coastal_drain). Only the steady
  discharge of culverts has been compared with experiments (example culvert_flume, a flume at 1:6). The values of the other
  examples are model values, and no test or example compares with the operation records or measured discharges of real
  structures.

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Hydraulics of structures and boundaries](hydraulics.md#references).
