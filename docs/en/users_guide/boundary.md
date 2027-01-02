# Boundary conditions (&list_bound_edge / source / stage / inflow)

> English mirror of docs/users_guide/boundary.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Defines the exchange of water between the computational domain and the
outside world. This chapter describes boundary conditions on the ENC grid.
Combine the following **four groups** as needed in the file specified by
`fn_boundary`.

| Family | Group | Where it acts and what it prescribes |
|---|---|---|
| A Edge boundaries | &list_bound_edge | Type of each outer grid edge (0 wall / 1 free outflow / 2 long-wave radiation / 3 lateral Neumann / 4 periodic) |
| B Internal sources | &list_bound_source | Total Q(t) for a valid cell set; positive for injection, negative for extraction |
| C Prescribed water level | &list_bound_stage | Set depths in a valid cell set from the prescribed level η |
| D Segment inflow | &list_bound_inflow | Non-negative total Q(t) through the outer normal faces of edge cells |

**Contents**

- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Edge boundaries (&list_bound_edge)](#edge-boundaries-list_bound_edge)
- [Periodic boundary (f_bc_n = f_bc_s = 4)](#periodic-boundary-f_bc_n--f_bc_s--4)
- [Differences among the three cell conditions](#differences-among-the-three-cell-conditions)
- [Internal sources (&list_bound_source)](#internal-sources-list_bound_source)
- [Prescribed water level cells (&list_bound_stage)](#prescribed-water-level-cells-list_bound_stage)
- [Segment inflow (&list_bound_inflow)](#segment-inflow-list_bound_inflow)
- [Output and monitoring](#output-and-monitoring)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

Omitting source, stage or inflow adds no such condition. Omitting edge
settings **keeps the default walls**. Segment inflow overrides the
specified outer normal faces, so part of the west edge can admit flow even
with `f_bc_w = 0`. Internal works such as pumps and culverts belong to the
separate `fn_structure` file ([structures](structure.md)). The equations
of free outflow, long-wave radiation, lateral Neumann, the periodic boundary and the segment-inflow distribution
are in [Hydraulics of structures and boundaries](hydraulics.md) §5.

Cell sets and time series for B, C and D can be written directly in the
namelist or supplied via `fn_*` files (paths relative to `dir_data`).
Files take precedence over the corresponding inline values. A cell list
(`fn_src_cell`, `fn_stage_cell`, `fn_inflow_cell`) holds one cell per line
as "i j"; a series (`fn_src_val`, `fn_stage_val`, `fn_inflow_val`,
`fn_inflow_cs`, `fn_inflow_qs`, `fn_inflow_qb`) holds one point per line as
"time value"; each is one file per group (third subscript). Input times
are in minutes, discharge in m³/s, and water levels in m with the same
elevation datum as `z`. Series are linearly interpolated, holding the end
values outside their range. Family A uses `f_bc_*` and, if needed, `bc_eta_*`.

Group numbers run consecutively from 1 in each of B, C and D, up to 50 groups each. Cell lists and series written
directly in the namelist hold up to 999 entries per group; give more through files (a file has no limit on the number
of lines).

Cell indices `(i, j)` are **1-based**, with `i` increasing west→east and
`j` north→south (add +1 to 0-based GIS row/column indices;
[coordinates chapter](coordinates.md)).

![Types of the four outer edges and an example layout of the three cell conditions](../../figs/boundary_families_en.svg)

**Figure 1:** Example layout (schematic; 16 columns × 11 rows). The north edge is type 3, the east edge type 2, the south
edge type 1 and the west edge type 0; D (segment inflow) overrides only the outer faces of three cells on the west edge.
B is an internal source and C a prescribed-level cell set. Arrows show permitted directions of flow, not discharges or
computed results. The indices illustrate the drawing; the input examples below are separate.

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just the outputs that concern it.

## Just try it (minimal input)

Rainfall runoff of a closed catchment **needs no fn_boundary** (all four
edges default to walls). The minimal input for outflow is one group (type 1 does not admit inflow):

```
&list_bound_edge
  f_bc_w = 1, f_bc_e = 1, f_bc_n = 1, f_bc_s = 1   ! free outflow on all four edges
/
```

**Configuration by pattern** (discharges and levels are given data; guides
are added)

| Type | Edges | Inflow | Outflow | Guides / notes |
|---|---|---|---|---|
| Catchment rainfall runoff | 0 (default) | rainfall | stage_eta = -999 at the outlet cell (complete drain) | Edge boundaries do not act on catchment terrain surrounded by nodata (Figure 2) |
| River flood inundation | 0 (the downstream edge may be 1) | segment inflow Q(t), inflow_dist=2 | prescribed level (time series) or free outflow at the downstream end; for a rating curve, `div_rule` of a [diversion](structure.md#diversions-list_struct_diversion) | Specific discharge guide: annual maximum 1-5, design flood 5-20 m³/s/km² (catchments of 10-100 km²) |
| Tsunami | 2 (long-wave radiation) on the seaward edges | a hump of water placed offshore (initial level, fn_hinit), or a long wave of constant height made by a raised reference level `bc_eta_w` ([edge boundaries](#edge-boundaries-list_bound_edge)) | 2 | Inland edges 0 or 1. If prescribed water level cells give the waveform, they also reflect the wave that returns from the coast ([limits](#what-it-cannot-do-and-the-limits-of-accuracy)) |
| Part of a coast that continues for a long way | 4 (periodic) in the north and south, 2 offshore, 0 on land | the waves are in the [coastal wave field](wavefield.md) | the offshore edge | The grid data need copies of the opposite rows at both ends ([periodic boundary](#periodic-boundary-f_bc_n--f_bc_s--4)) |
| Storm surge | - | the sea is fn_tide ([tide](tide.md)) | same | Edge boundaries do not act on sea-mask cells (nothing happens even when a sea cell touches the grid frame; the sea level is forced by the tide) |
| Pluvial (urban) flooding | 0 | rainfall | drainage pumps ([structures](structure.md)); sewers via the [conduit layer](gwflow.md) | Omitting the outlet drains out of the domain |
| Dam break, bore | 0 | initial level (fn_hinit) | downstream edge 1 | Check the initial Cn_max |

## Edge boundaries (&list_bound_edge)

Free outflow (critical-depth drop), long-wave radiation (Sommerfeld, Flather), lateral Neumann (mirror cells) and periodic edges: [supplement](hydraulics.md#5-edge-boundaries).

Assigns a boundary condition type to each of the four outer edges
(west = i=1, east = i=nx, north = j=1, south = j=ny; row order is north
to south).

```
&list_bound_edge
  f_bc_w = 2                ! west edge
  f_bc_e = 2                ! east edge
  f_bc_n = 2                ! north edge
  f_bc_s = 2                ! south edge
/
```

The type of an edge acts only on the outer faces of valid, non-sea cells that touch the grid frame (Figure 2). It does
not act on catchment terrain surrounded by nodata (outside the mask), so open the outlet of such a catchment with a
prescribed water level cell (η = −999). It does not act on the sea cells of the sea mask either; the [tide](tide.md)
gives the sea level.

![Where edge boundaries act: valid cells touching the frame, a catchment surrounded by nodata, and a sea mask touching the frame](../../figs/boundary_where_en.svg)

**Figure 2:** Where edge boundaries act (schematic). (a) On an edge where valid cells touch the frame, the type of the
edge acts on the outer faces of those cells. (b) In a catchment surrounded by nodata, only nodata touches the frame, so
the type does not act; the faces between valid cells and nodata are walls. (c) The type does not act on the sea cells of
the sea mask, whose level the tide gives; it acts on an edge where land cells touch the frame.

| Type | Behavior | Suited for |
|---|---|---|
| 0 (default) | passes no water (wall) | tanks, closed catchments |
| 1 free outflow | outflow only. Advancing flow leaves at its own speed, and standing water drains over a drop | outflow of flood flows advancing over dry ground |
| 2 long-wave radiation | flows in or out in proportion to the deviation from the reference level. Still water gives zero flux; a drawdown flows in | propagation of tsunamis, storm surges and waves |
| 3 lateral Neumann | treats the same topography and flow as continuing beyond the frame; both inflow and outflow are allowed | the left and right sides that cross a coast (longshore currents pass through; [coastal wave field](wavefield.md#lateral-boundaries-f_bc--3)) |
| 4 periodic | whatever leaves through the south edge enters through the north edge, and the other way round. Only for the pair of the north and south edges | part of a coast, or of a long channel or slope, that continues for a long way ([periodic boundary](#periodic-boundary-f_bc_n--f_bc_s--4)) |

![Behavior of types 0 to 3: still water, flow or waves heading out, and flow from outside the frame](../../figs/boundary_types_en.svg)

**Figure 3:** Behavior of each type (schematic longitudinal sections). Rows are the types and columns the situations
(still water, flow or waves heading out, flow from outside the frame into the domain). Type 1 drains even still water over
a drop, type 2 responds only to the deviation from the reference level $`\eta_{ref}`$, and type 3 takes the outside of
the frame as a mirror. The shapes of the water surface and the lengths of the arrows are illustrative. Type 4 (periodic)
is in Figure 4.

- The reference water level of type 2 is determined in the following
  order of precedence. (1) An explicit `bc_eta_w/e/n/s` (uniform value;
  same elevation datum as z). (2) If the initial condition is a fixed
  water level (f_htype=2), the uniform e0 (dry boundary cells also drain
  relative to this level). (3) Otherwise the initial water level of each
  boundary cell (even with a non-uniform initial level, the radiation
  flux at t=0 is exactly zero in every boundary cell).
- Types 1 and 2 give zero flux while the boundary cell is dry (`h < dd`); the boundary does not wet a dry cell. Type 3
  closes only when both its own cell and the mirror are dry.
- Type 2 also passes a current only in proportion to the deviation from the reference level. On an edge where a current
  keeps leaving, as the discharge of a river does, the level at the edge rises above the reference by q/√(gh) (q is the
  unit discharge; about 0.21 m in the setup of [test/wfdoppler](../../../test/wfdoppler/en/README.md)). For the outlet
  of a current, use type 1 or prescribed water level cells.
- A reference level of type 2 set above the still water makes a long wave of constant height enter from outside without end.
  The height of the incoming wave is half the difference between the reference level and the still water, because the level
  doubled by reflection at a wall balances the reference level. The waves reflected by the coast leave through the same edge.
  In a trial with a channel 10 m deep and 40 cells wide, a difference of 0.2 m let in a wave 0.099 m high and a difference of
  4 m a wave 1.94 m high, and the levels at the wall became 0.199 m and 4.1 m. Where the wave is higher than the water is deep,
  half is only a guide: in the example [tsunami_treeloss](../../../examples/tsunami_treeloss/en/README.md), with 10.5 m at an
  offshore end 3 m deep, the wave grows from 4.5 to 6.2 m within about 2 minutes. The reference level is a constant; it cannot
  vary in time.
- For a nested child with `nest_bc = 3`, type 2 uses the parent level
  and outward normal velocity in a Flather condition:
  `u_n = u_n,e + sqrt(g/h) (η − η_e)`. Configure this in the child's
  `&list_nest` ([nesting](nest.md)).
- Type 2 is the type that lets waves heading for an edge (tsunamis, storm surges and so on) leave. Type 3 is meant for
  passing a flow that is uniform alongshore; how much of a wave it transmits or reflects is not verified.
- Type 3 treats the same topography and flow as continuing beyond the edge, so put it on edges of reaches where the
  topography, the flow and the waves are uniform alongshore, and keep the area of interest away from the edge. Boundary
  faces use the same rules as interior faces (the wet/dry test, the advection term, the diffusion term and others;
  [supplement](hydraulics.md#5-edge-boundaries); differences from earlier versions in §8 of the same page). Of the
  advection rules, `f_advection_donor = 4` and `f_advection_lateral = 2` do not act on boundary faces
  ([advection scheme](advection.md) §4.4).
- A levee or seawall that reaches a type 3 edge is taken to continue straight on outside, normal to the edge. While the water
  level is below its crest, it passes no water at the edge either ([supplement](hydraulics.md#5-edge-boundaries)). A fully
  breached opening that reaches the edge is taken to continue outside as well, so water and sediment also pass at the edge.
- Type 3 cannot be used with bed load (`f_fluvial = 1`) on a grid that has only one cell in the direction normal to the
  edge (the run stops at start-up). The bed load of a type-3 edge is copied from the face one cell inward, so that face
  has to exist. For a channel or a cross-shore section one cell wide, use walls (type 0) on the sides
  ([limits](#what-it-cannot-do-and-the-limits-of-accuracy)).
- Water entering through an open edge is clean water for transported quantities (water quality, suspended sediment and
  so on). Through a type-3 edge it enters at the concentration of the mirror cell (zero gradient; bed load also has zero
  gradient).
- For a working example see
  [tutorial Step 3](../../../tutorials/wave/en/README.md#step-3-setting-boundary-conditions) (walls compared with long-wave radiation).

**Outputs for this section**: no outflow ledger; read it as the decrease of S in the log and the Q of a transect along the edge. Check reflection at a radiation boundary with a probe level ([Output and monitoring](#output-and-monitoring)).

## Periodic boundary (f_bc_n = f_bc_s = 4)

With the periodic boundary, the water, sediment and waves that leave through the south edge enter through the north edge, and
what leaves through the north edge enters through the south edge (Figure 4). Use it to compute a part of a coast, or of a long
channel or slope, that continues for a long way, without the influence of side edges. It is available only for the pair of the
north and south edges, so place the grid with the shore or the flow running north-south.

```
&list_bound_edge
  f_bc_w = 2                ! west (offshore): long-wave radiation
  f_bc_e = 0                ! east (land): wall
  f_bc_n = 4                ! north and south form a pair and become periodic
  f_bc_s = 4
/
```

With the [coastal wave field](wavefield.md), set the north and south types of the wave edges `wf_bc_side` to 4 as well. If only
one of them is 4, the run stops at start-up.

![Periodic boundary: copied rows at both ends of the grid, flow that leaves in the south and enters in the north, a coast that repeats the same terrain](../../figs/boundary_periodic_en.svg)

**Figure 4:** Periodic boundary (schematic). (a) Grid rows. Copies of the 3 opposite rows are added at both ends of the rows to
be computed. (b) A flow that crosses the south edge continues from the north edge. (c) What the run represents. The same terrain
continues along the shore without end. Terrain with one groyne becomes a row of groynes at equal spacing.

**Preparing the grid data.** Give the grid with copies of the 3 opposite rows at its north end and at its south end. If N rows
are to be computed, `ny = N + 6`. Add the copies in the same way to all the grid data: terrain, domain mask, initial depth,
roughness and so on. With numpy this can be written as follows.

```python
import numpy as np
a = np.fromfile('z0.bil', dtype='<f4').reshape(-1, nx)     # the N rows to compute (row 1 is the north end)
np.vstack([a[-3:], a, a[:3]]).tofile('z.bil')              # 3 southern rows + N rows + 3 northern rows
```

- Rows 4 to `ny` − 3 are computed. The program prints the ranges of the copied rows and of the computed rows at start-up.
- If a copied row differs from the opposite row, the program names the file and the place and stops. Only for rain maps are the
  values of the copied rows not used; a difference there does not stop the run.
- The north end and the south end of the computed rows are neighbours. Make the terrain so that no step or kink appears there.
- At least 3 computed rows are needed (`ny` of 9 or more).
- Place the cells of the boundary cell lists, the probes and the ends of the transects in the computed rows. In a copied row they
  stop the run at start-up. A segment inflow or a prescribed water level that spans the north-end row and the south-end row is
  treated as a set of neighbouring cells.
- Real coordinates (probes and transects given in real coordinates, and georeferencing) refer to the grid that includes the copied
  rows. The origin of the local coordinates is the outer corner of the copied rows at the south end. When you use a georeferenced
  `.hdr`, set the number of rows to `ny` and move the coordinate of the north end 3 rows to the north.
- The output fields include the copied rows (the same values as the opposite rows). Leave the copied rows out when you compute
  a total or a mean yourself. S in the log and the ledgers are values of the computed rows only.

**Choosing the type of the side edges.** Where a flow along the shore crosses an edge, as on the side edges that cross a coast,
lateral Neumann (type 3) and walls (type 0) are candidates besides the periodic boundary (type 4).

| Type | Suited for | Points to note |
|---|---|---|
| 4 periodic | Part of a coast that continues for a long way. Runs in which differences along the shore grow on the way, such as bars, rip currents and collapsing cliffs | The run represents the same terrain repeated without end. Check that the result does not change with the length of the strip |
| 3 lateral Neumann | Runs that stay uniform along the shore near the edges. Coasts with a single groyne or river mouth | When differences along the shore grow near an edge, water may keep entering ([limits](#what-it-cannot-do-and-the-limits-of-accuracy)) |
| 0 wall | Cross-shore sections one cell wide. Places without a flow along the shore | No longshore current flows. In a strong storm a flow toward the sea develops along the walls |

**What can be used together.** Shallow-water and non-hydrostatic flow on the ENC grid, what the terrain file gives (levees,
seawalls, buildings, trees, domain mask, sea mask), rainfall, tide, the boundary cells of this page, measurements, sediment and
landform change (`fn_geomorph`) and the coastal wave field (`fn_wavefield`).

**What cannot be used together.** Any of the following stops the run at start-up with the reason.

- Functions: `fn_structure`, `fn_channel`, `fn_gwflow`, `fn_intercept`, `fn_evap`, `fn_meteo`, `fn_snow`, `fn_glacier`, `fn_wq`,
  `fn_salt`, `fn_swi`, `fn_paddy`, `fn_wave`, `fn_vegloss`, `fn_driftwood`, `fn_drifters`, `fn_bldgdebris`, `fn_vz`, `fn_sfm`,
  `fn_bedmotion`, `fn_lavaflow`
- Settings: the STG grid (`f_gridsystem = 1`), [nesting](nest.md), the filling of depressions (`f_fill_depres`), user-written
  routines (`f_user_routine`)

**Outputs for this section**: check the range of the computed rows in the start-up message
`boundary: periodic in the north-south direction: …` ([Output and monitoring](#output-and-monitoring)).

## Differences among the three cell conditions

Internal sources (B), prescribed water levels (C) and segment inflows (D) are all conditions given to a set of cells, but
they put water in differently (Figure 5). Use an internal source to add or remove water without a direction, a prescribed
water level to fix the level and leave the exchange to the level difference with the surroundings, and a segment inflow
to bring in a directed flow from outside the frame. All of them are placed on valid cells (x > 0) and cannot be placed on
the sea cells of the sea mask (the run stops at start-up).

![Three conditions given to cells: internal source, prescribed water level and segment inflow](../../figs/boundary_cells_en.svg)

**Figure 5:** Three conditions given to cells (schematic). (a) An internal source divides the total discharge equally
among its cells and adds it without a direction (momentum). (b) A prescribed water level sets the depth to
$`\max(\eta - z, 0)`$ every step, and the exchange with the surroundings is computed from the level difference; a cell
with η = −999 is an always-empty drain. (c) A segment inflow brings in a directed flow through the outer faces of frame
cells; `inflow_dist` selects the distribution.

- When internal-source or prescribed-level cells stand in for a still pool (a spring, a release outlet), the acceleration
  from rest of the water flowing out of them is not counted. Just inside a prescribed-level cell the energy head is higher
  than the prescribed level by the velocity head (0.021 m in [test/stageside](../../../test/stageside/en/README.md)). To
  count the acceleration of the outflow from a pool, include the pool in the domain as computed water
  ([advection scheme](advection.md) §4.4.5).

## Internal sources (&list_bound_source)

Injection (Q > 0) or extraction (Q < 0) at an arbitrary cell set. The
third subscript is the source number (consecutive from 1).

```
&list_bound_source
  src_cell(:,1,1) = 10, 10       ! cell (i, j) of source 1
  src_cell(:,2,1) = 10, 11
  src_val(:,1,1) =   0,   0.0    ! (time (min), discharge (m3/s))
  src_val(:,2,1) =  60, 100.0
/
```

- The discharge is the **total over the whole cell set**, distributed
  equally among the cells.
- Extraction stops at zero depth in each cell. Shortfalls are not
  redistributed to other cells, so the actual total may be below the request.
- The injection carries no directionality (momentum). For river inflow,
  use the segment inflow.
- With [water quality](wq.md) enabled, a sink takes the same fraction of the
  substance as of the water out of the system, at the concentration of the
  intake cell (ledger column `out_intake_g` of `wq.csv`; differences from earlier versions in
  §11 of the [water-quality supplement](wq_models.md)).
  A positive source is clean water (give loads with the water-quality point
  sources `wq_pt_*`).

**Outputs for this section**: check the input as the increase of S in the log (Σ q × Δt / domain area) and the routing with a downstream transect Q ([Output and monitoring](#output-and-monitoring)).

## Prescribed water level cells (&list_bound_stage)

Forces the water level of a cell set to a fixed value `stage_eta(n)` or
a time series `stage_val`. Precedence is time-series file, inline time
series, then fixed value. The depth is set to h = max(eta - z, 0)
every step, and the exchange with the surroundings is computed by the
momentum equation from the gradient created by the prescribed level (so
it also appears in velocity/discharge output and transect measurement).
For a subgrid cross section, the prescribed depth is converted to the
internal rectangular-equivalent depth. The level clamp follows rainfall, sources and
structure transfers, overwriting their depth at overlapping cells.
**Do not apply segment inflow and prescribed level to the same cell.**
The level clamp adds or removes water independently, so the prescribed
inflow volume is not preserved in that cell's budget.

```
&list_bound_stage
  stage_cell(:,1,1) = 100, 200
  stage_eta(1) = -999.0          ! water level below the bed -> perfect drain
/
```

- For the **outlet of a catchment-clipped computation** (drainage out
  of the catchment), set eta below the bed -- the cells become
  permanently empty perfect drains.
- If an always-empty drain is placed on **ground lower than its surroundings**, the flux dropping into the empty
  cells is throttled to about 40 % of the critical flow and water collects in front of them (the edge depth is the
  average of the depths of the two cells, so at an edge to an empty cell it is half the upwind depth;
  [ENC grid](encgrid.md#53-flux-and-wetdry-rules) §5.3). Put the outlet cells on the same ground as their
  surroundings. Where water leaves over a drop, such as the edge of a platform, a terrace or an excavation, make the
  cells below the drop ordinary low cells and let the water out of them through the free outflow of an
  [edge boundary](#edge-boundaries-list_bound_edge). Once water collects in the cells below the drop, the flux over
  the drop returns to the critical flow (the example [breach_forest](../../../examples/breach_forest/en/README.md)).
- An always-empty cell can also be used where all the arriving water is removed, such as a **gully pot** (a street inlet;
  the example [street_washoff](../../../examples/street_washoff/en/README.md)). A limit by the capacity of the pipe is not
  represented.
- For **tidal reaches and backwater**, use a water level time series
  `stage_val(:,k,n) = t, eta`.
- On a **restart** (`f_state_restore = 1`), a stage time series continues
  from its value at the saved time, and the restarted run agrees with the
  straight run (for the difference from earlier versions see the
  [supplement](hydraulics.md) §8).
- **Bed load does not leave through stage cells.** It deposits on the bed of the stage cells, which become shallower
  and collect still more (1.3 m per hour in a trial calculation of the outlet of a river). At a downstream end through
  which sand should leave, use the long-wave radiation of an [edge boundary](#edge-boundaries-list_bound_edge)
  (`f_bc_* = 2`, with the outside water level in `bc_eta_*`; [primer](river_sediment.md#encflow)).
- To give the **sea level at the offshore end** (a storm surge, a high tide or a tsunami), make the end column of a solved
  sea the stage cells. When to use this and when the sea mask is described in the
  [primer on waves and currents on the coast](coastal_waves.md#encflow), and settings that overlap a flood, a storm surge,
  high waves and a tsunami at a river mouth are in the example
  [estuary_compound](../../../examples/estuary_compound/en/README.md). A column of stage cells reflects the long waves that
  travel out to sea.
- **Stage cells cannot be placed on sea-mask (fn_sw) cells** (the same
  holds for internal sources and inflow segments; the run is stopped at
  initialisation with an error). The level of a sea cell is forced by the
  tide ([tide](tide.md)), so place stage cells on the "solved" cells on
  the land side.
- **In runs with a moving bed (`f_fluvial = 1`), do not place the stage cells next to a free-outflow
  [edge boundary](#edge-boundaries-list_bound_edge).** The water added to keep the level leaves across the edge all the time and takes
  sediment with it, so the bed of the stage cells is scoured deeply, and the water level upstream can fall as well (the breach along a
  river in the test case [breachflow](../../../test/breachflow/en/README.md#limits)). Keep the stage cells away from the edge, or
  set the thickness of their mobile layer (`sd0`, `fn_sd`) to 0.
- A large level difference between prescribed cells and their
  surroundings produces a local dam-break flow. If the initial Cn_max
  is large, review dt.
- **For transported quantities (water quality, suspended sediment
  including the solid phase of debris flows, the saltwater layer, driftwood
  and building debris), prescribed cells are outside water** (the same as the sea cells of the sea mask). A quantity
  that flows into a prescribed cell leaves the system, and water entering
  from a prescribed cell carries the boundary concentration. The boundary
  concentration is clean water (0) by default; only water quality can give
  it per group with `wq_stage_conc` / `wq_stage_series` ([water
  quality](wq.md); the exchange is recorded in the `out_stage_g` and
  `in_stage_g` columns of `wq.csv`). This is done by resetting the column
  quantity of each prescribed cell to the boundary concentration times the
  water depth every step (without the reset, a quantity that flows into a
  prescribed cell keeps accumulating there and comes back into the domain
  when the flow reverses; differences from earlier versions in §8 of the
  [supplement](hydraulics.md)). To bring saltwater in from the sea,
  use the sea mask and the [tide](tide.md) instead of prescribed cells.

**Outputs for this section**: a probe on a prescribed cell shows `h` and `z + h` equal to the given level; the water leaving the cells spreads in the surrounding `H0001...` ([Output and monitoring](#output-and-monitoring)).

## Segment inflow (&list_bound_inflow)

Distribution weights and the Froude blending: [supplement](hydraulics.md#5-edge-boundaries).

A boundary through which a river or similar enters across the outer
edge of the domain. Prescribes the **total discharge** Q(t) of the
segment on the outward normal faces of a segment of cells touching the grid frame (i is 1 or nx, or j is 1 or ny).
Unlike an injection, it is a directional inflow carrying
momentum. A cell that does not touch the frame stops the run at start-up.

```
&list_bound_inflow
  inflow_cell(:,1,1) = 1, 100    ! segment j=100..102 on the west edge
  inflow_cell(:,2,1) = 1, 101
  inflow_cell(:,3,1) = 1, 102
  inflow_val(:,1,1) =   0,   0.0 ! (time (min), total discharge (m3/s))
  inflow_val(:,2,1) =  60, 500.0
  inflow_dist(1) = 2             ! distribution mode within the segment
/
```

**Distribution modes (inflow_dist)** — normalize the assigned discharges
over open inflow faces to the total Q(t).

| Value | Distribution | Characteristics |
|---|---|---|
| 0 (default) | equal (proportional to opening width) | unit-width discharge is uniform over the segment |
| 1 | proportional to depth | depth-weighted component has unit-width discharge proportional to the depth; zero weight where `h < dd` |
| 2 | proportional to conveyance (5/3 power of the depth) | same as a uniform-slope Manning cross section. Distribution resembling a river cross section; zero weight where `h < dd` |

Modes 1 and 2 blend the weighted distribution with the uniform-width
distribution, according to the Froude number of the flow that the weighted
distribution puts into the deepest cell. The blending starts when the Froude
number exceeds 0.5, and at 1 or more (supercritical flow) the distribution is
uniform ([supplement](hydraulics.md#5-edge-boundaries) §5).
A cell with `h < dd` has zero weighted contribution but can still receive
the uniform contribution. These modes therefore do not always exclude the
dry floodplain. Dry or shallow sections move toward uniform distribution
to reduce concentration of discharge into thin water layers.

- A corner cell touching two edges receives inflow through the outer faces of both edges.
- Where a cell at the end of the segment touches a wall corner or nodata and lacks the interior face that passes water on
  in the inflow direction, its inflow face closes and the total inflow is distributed over the remaining cells. Forcing
  the same unit-width discharge into a corner cell as into the straight part cannot be passed on, and a store-and-release
  oscillation grows (developer.md §69.9, in Japanese). If every cell of the segment is in the same condition, nothing is
  closed.
- Modes 1 and 2 measure the depth from the mean water level of the segment down to the ground of each cell (up to 1.5 times
  the depth of the cell). A tilt of the water surface across the river does not change the distribution, so the inflow does
  not feed a swing of the surface from bank to bank ([supplement](hydraulics.md#5-edge-boundaries) §5,
  [test/inflowdist](../../../test/inflowdist/en/README.md)).
- Lay the segment of modes 1 and 2 along a line of equal water level (usually a section across the flow). Put two rivers
  with different water levels in separate segments; in one segment, too much water enters the river with the lower level.
- Discharges are non-negative only (for outflow use prescribed water
  level or extraction).
- Results near the inlet depend on the treatment of the advection term on the edges touching the segment-inflow cells
  (`f_inflow_edge`; [shallow-water computation](swflow.md)). Place the reach you study away from the inflow segment
  ([advection scheme](advection.md) §8.1).
- The water-quality concentration of the inflowing water is given per segment with `wq_in_conc(n)` and `wq_in_series`
  ([water quality](wq.md)).

**Inflowing sediment** ([sediment and geomorphic change chapter](geomorph.md)) is given by the following combinations.
If nothing is specified, the inflow is clear water.

| What to give | Parameters | Effect and conditions |
|---|---|---|
| Concentration of suspended sediment | `inflow_cs` (series of volume concentration) | concentration of the inflowing water |
| Discharge of suspended sediment | `inflow_qs` (series in m³/s solid volume) | exclusive with `inflow_cs` |
| Equilibrium concentration of suspended sediment | `inflow_cs_eq(n) = 1`, factor `inflow_cs_fac(n)` (default 1) | equilibrium concentration from the shear stress of the inflow cells times the factor (it follows `sed_rn` and `f_suspbeta = 1` of the geomorph side). Exclusive with `inflow_cs` and `inflow_qs`; needs `f_suspend = 1` |
| Bed-load feed | `inflow_qb(:,k,n) = t, Qb` or `fn_inflow_qb(n)` (m³/s solid volume) | added to the bed of the inflow cells, divided equally among them |
| Capacity feed of bed load | `fluv_bcfeed = 1` on the geomorph side, factor `fluv_bcfeed_fac` | supply through the inflow face = net outflow of the inflow cell times the factor |
| Grain-size composition of the feed | `inflow_qbfrac(:,n)` or `fn_inflow_qbmix(n)` | needed for a feed with mixed grain sizes (`f_bedmix = 1`) |
| Grain-size composition of the inflowing sediment | `inflow_csfrac(:,n)` or `fn_inflow_csfrac(n)` | needed for inflowing sediment when mixed grain sizes and debris flow are combined (`f_bedmix = 1`, `f_debris = 1`) |

- The feed at the equilibrium concentration (`inflow_cs_eq = 1`) brings in too much sand when the flow in the inflow
  cells is faster than farther downstream. The surplus deposits just beyond the inlet, so keep the reach of interest away
  from it. In a trial calculation of a straight channel, it took about 1 km for the concentration to approach the value
  halfway along ([primer](river_sediment.md#encflow)).
- With mixed grain sizes (`f_bedmix = 1` on the geomorph side), the equilibrium concentration is also multiplied by the
  class-1 fraction of the exchange layer of the inflow cell (as the entrainment from the bed is;
  [mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix)).
- The bed-load feed is a source to the bed of the inflow cells (z and soil depth rise), and the bed load of the
  inflow cells carries it into the domain (nothing flows out through the faces of the segment; it piles up when above
  capacity, like sediment replenishment). Use it when the upstream supply is given. With factor 1 the capacity feed fixes
  the bed of the inlet, and it also acts on the inflow-segment faces.
- Give the composition of the feed either as a constant composition attached to the total series, `inflow_qbfrac(:,n)`
  (one fraction per class, summing to 1), or as a per-class series `fn_inflow_qbmix(n)` (each line holds the time (min)
  and the feed of each class in m3/s solid volume; exclusive with `inflow_qb`, `fn_inflow_qb` and `inflow_qbfrac`). A
  feed without a composition stops the run at initialization.
- Give the composition of the inflowing sediment (`inflow_cs`, `inflow_qs`) either as a constant `inflow_csfrac(:,n)`
  (one fraction per class, summing to 1) or as a composition series `fn_inflow_csfrac(n)` (each line holds the time (min)
  and one fraction per class, summing to 1 on each line; linear interpolation between lines; exclusive with
  `inflow_csfrac`). Inflowing sediment without a composition stops the run at initialization, and so does a composition
  given to a run without the combination.
- The feed and the inflowing sediment use the same number of classes in all segments
  ([mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix)).

**Outputs for this section**: the transect Q just downstream equals the given discharge (a check of the distribution); the inflow peak is in Qmax of `summary.csv` ([Output and monitoring](#output-and-monitoring)).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| H0001... / E0001... / Q0001... | f_out_h / f_out_e / f_out_qq | inflow and outflow at boundaries appear in the surface depth, level and discharge; boundary conditions themselves are not written |

**Ledgers and log** (budget checks)

- The S column of Log.txt (domain-mean storage depth) decreases with
  outflow through edge boundaries and increases with internal sources and
  segment inflow. With closed walls only (default), S changes only by
  precipitation and evaporation.
- The `ex_flux` column counts detections and suppressions of excessive
  outflow fluxes; it is not the boundary outflow.

**Measurements** (probe and transect columns)

- A [transect](record.md) just downstream of a segment inflow or an
  internal source returns the given discharge as Q (a check of the
  distribution). Outflow through an edge is measured by a transect placed
  along the edge. What passes through a periodic boundary can be measured by a transect
  along the northernmost computed row (row 4).
- On prescribed-level cells the probe `h` and `z + h` equal the given
  level.

**Restart**

- Boundary time series are re-read from the restart time; there is no
  saved state.
- When the reference level of type 2 is not given by `bc_eta_*` but taken from the initial level (f_htype 0, 1 or 3),
  the restart takes it again from the restored state (the boundary-cell levels at the saved time). If a wave is passing
  the boundary at the saved time, the reference shifts and the run does not match an uninterrupted run. To make them
  match, give `bc_eta_*` or use f_htype = 2 (e0 is the reference) ([restart](restart.md)).

**How to read and check**

- Inflow check: compare the total segment inflow Σ(q × Δt) with the
  integral of the downstream transect Q (the aggregates in `summary.csv`
  help).
- Check reflection at a radiation boundary (type 2) with a probe near the
  edge (no returning level). When ponded water does not leave through a
  free-outflow edge (type 1), check the ground slope towards the edge and
  dd.

## Tests and examples

- [test/inflowdist](../../../test/inflowdist/en/README.md): check that the shares of a segment inflow (`inflow_dist` = 1, 2)
  match the formula and that the inflow does not feed a swing of the water surface at the inlet. The modes are compared in a
  slow and a fast river with floodplains.
- [test/inflowadv](../../../test/inflowadv/en/README.md): check that, with the rule for the edges touching segment-inflow
  cells (`f_inflow_edge`), the oscillation of the inflow row, the energy gain at the ends of the segment and just
  downstream, and the throttling of a supercritical inflow stay within the tolerances.
- [test/uniflow](../../../test/uniflow/en/README.md): check that the uniform flow of a straight channel between a segment
  inflow at the west end and free outflow on the east edge matches Manning (including a supercritical segment inflow).
- [test/sedinflow](../../../test/sedinflow/en/README.md): sediment concentration/flux specifications for segment inflow, with a ledger check against the injected total.
- [test/sedfeed](../../../test/sedfeed/en/README.md): check that, for a feed at a segment inflow, the capacity feed fixes
  the bed of the inlet and the feed ledger closes to machine precision.
- [test/stageside](../../../test/stageside/en/README.md): check that water flowing out of a column of prescribed-level
  cells, sources or sea cells next to lateral Neumann edges, and water flowing into sea cells, becomes steady and uniform
  alongshore (also records the velocity-head limit of prescribed-level cells), that the result of a collapsing mound of
  water does not depend on the direction of the lateral Neumann edges, that a uniform flow that crosses the edges obliquely
  decays by bed friction alone, and that the flow and the concentration on a beach with a rising and falling sea level are
  uniform alongshore.
- [test/wfcurrent](../../../test/wfcurrent/en/README.md): check that a wave-driven longshore current passes through
  lateral Neumann edges and that the results do not change with the orientation of the boundaries and the grid or with the way
  the shore is represented.
- [test/periodic](../../../test/periodic/en/README.md): check of the periodic boundary. It compares a flow slowed by friction and
  a standing wave with theory, and checks that rotating the grid rows does not change the results in any bit, that the water
  and sediment volumes are kept, and that a uniform coast agrees with the run with lateral Neumann edges.
- [test/wqbound](../../../test/wqbound/en/README.md): check that a water-level cell acts as outside water for water-quality substances (it passes on the substance that flows in without storing it, and backflow brings in water at the boundary concentration).
- [test/nest_identity](../../../test/nest_identity/en/README.md): the `flather` configuration compares a nested boundary driven by a still-water parent with a stand-alone radiation boundary.
- [test/nhcurrent](../../../test/nhcurrent/en/README.md): prescribed-stage settings that maintain a uniform current and generate a sinusoidal wave.
- [examples/longshore_lab](../../../examples/longshore_lab/en/README.md): an example that gives the recirculation of the 20 pumps of a basin as pairs of a segment inflow and a negative internal source (extraction of the same discharge).
- [examples/canal_tracer](../../../examples/canal_tracer/en/README.md): an example with prescribed water level cells at both ends of a canal reach, set to the measured level. The discharge is fitted with the roughness, and the water surface and velocity are compared with measurements.
- [examples/monai_valley](../../../examples/monai_valley/en/README.md): a tsunami example that gives the offshore level of a scale-model experiment with prescribed water level cells. A run with a longer offshore part estimates the effect of the waves that return from the shore and are reflected at this boundary.
- [examples/missouri_dye](../../../examples/missouri_dye/en/README.md): an example that splits the discharge of a river into one section inflow per row of the upstream end, in the shape of the measured depth and velocity.
- [examples/spill_intake](../../../examples/spill_intake/en/README.md): an example that gives the discharge of a river and a dam release as a time series of the section inflow, and the water level held by a weir with prescribed water level cells.
- [examples/teton_dam](../../../examples/teton_dam/en/README.md): an example that gives the outflow from a dam and the discharge of the rivers upstream as time series of internal sources, with free outflow on the downstream edge, and compares the flood from a dam failure with field records.
- Annotated example of all parameters: [examples/List_samples/list_boundary.txt](../../../examples/List_samples/en/list_boundary.txt)
- Edge boundaries (walls compared with long-wave radiation): [tutorials/wave](../../../tutorials/wave/en/README.md) Step 3
- Structures such as drainage pumps and sluice gates are on the fn_structure side ([structures chapter](structure.md)).

## What it cannot do, and the limits of accuracy

- **Free outflow (type 1) does not represent the downstream water level**: in a subcritical river the edge acts as a
  critical-depth drop and lowers the water surface upstream, over a distance of the order of the depth divided by the bed
  slope (the subcritical configuration of [test/uniflow](../../../test/uniflow/en/README.md)). For a river whose
  downstream level is set by the sea, a confluence or a weir, give that level as a time series of prescribed water level
  cells, or keep the reach of interest away from the edge.
- **Free outflow (type 1) passes a narrower width at a corner cell next to a wall edge**: the diagonal face that leaves
  through the corner is closed, so at the end of a channel between two walls the width that passes water is 0.29 of a cell
  narrower for each corner. In a wide channel this hardly shows, but a channel one cell wide passes only 41 % of the cell
  width, and the depth at the end rose by a factor of 1.8 (1.26 m in a trial with a unit discharge of 1 m²/s; 0.70 m if
  the full width passed the flow). For a channel or a section one to a few cells wide, make the last column prescribed-level
  cells that are always empty (η = −999) and the edge a wall (the depth at the end of the same trial is 0.59 m, without
  backwater).
- **Lateral Neumann (type 3) is not a substitute for the sides of a one-dimensional channel or section**: a type-3 edge
  passes a flow across it both ways, so water leaves as soon as the flow turns slightly towards the edge. In a trial of a
  uniform channel three cells wide with a segment inflow over the full width, more than 90 % of the inflow left through the
  sides near the inflow end. In a trial of a section (three cells wide) where the front of a tsunami ran up along the edges,
  the water volume grew by 0.7 %. When you compute a laterally uniform flow on one to a few cells, use walls (type 0) on the
  sides (wall friction is not counted).
- **A lateral Neumann (type 3) edge does not push back an inflow that has started**: the same water level is taken to continue
  outside, so there is no surface slope across the edge, and a flow that has started to enter keeps entering and weakens only
  slowly. In a trial on a calm, flat sea (4 m deep) with type 3 on one side, a wall on the opposite side 20 m away
  and an initial inflow of 0.1 m/s, water was still entering after 30 minutes and the level stayed 0.5–0.7 m high (with
  long-wave radiation in place of type 3, the flow stops within a minute). On a coast whose bed is moved by waves, the inflow
  can grow when both lateral edges are type 3. In trials with storm waves, on a strip of beach 4 cells wide (with bumps of ±5 cm
  on the initial bed) and at a collapsing bluff 8 cells wide, the level rose by 18–20 m in some of the runs, which stopped with
  a Courant number above 1. Keep the reach where the bed changes much away from the edge. Compute a cross-shore profile one cell
  wide; when a strip has to be wider, make the north and south edges [periodic](#periodic-boundary-f_bc_n--f_bc_s--4) (type 4).
  With periodic edges, the same storm strips and bluffs all run to the end, and the level moves by no more than 0.3 m
  ([coastal wave field chapter](wavefield.md#lateral-boundaries-f_bc--3)). Also check that the
  water level (E) and S(m) on the screen (the domain-mean storage depth) do not grow with water that the input does not supply.
- **Where a levee or seawall meets a lateral Neumann (type 3) edge obliquely, the overflow in the row at the edge differs from
  that further inside**: outside the edge the wall is taken to continue normal to the edge. In a trial with a levee at 45°, the
  overflow in the rows at the two opposite edges was 1.21 and 0.50 times that of the inner rows (while the level is below the
  crest, an oblique wall passes no water either; [test/wallflow](../../../test/wallflow/en/README.md)). Keep the reach whose
  overflow you want to examine away from the edge.
- **In the rows at a lateral Neumann (type 3) edge, small differences from the rows further inside can remain even in a flow
  that is uniform alongshore**: two of the default rules of the advection term, `f_advection_donor = 4` and
  `f_advection_lateral = 2`, do not act at the faces of the edge ([advection schemes](advection.md) §4.4). The difference
  appears where the flow changes abruptly next to the edge, as at the shoreline. In a run on a beach whose sea level rises and
  falls by 0.6 m within 12 minutes, it was at most 0.3 mm in depth and 4 mm/s in velocity (w4 of
  [test/stageside](../../../test/stageside/en/README.md)). With both set to 0 there is no difference (w0 of the same case).
  The treatment of step edges (`f_overfall = 1`; [overflow and drops](overflow.md)) does not act at the faces of the edge
  either. Keep the reach in which you look at differences of this size away from the edge. The old advection scheme
  (`f_advection_scheme = 1`) takes the advection term as 0 in the cells at the edge, and the difference is far larger (1 m/s
  in velocity in a trial on a similar beach).
- **The periodic boundary (type 4) is only for the pair of the north and south edges**: the west and east edges cannot be periodic.
  The north end and the south end of the computed rows join as they are, so terrain with a mean slope in the north-south direction
  (a channel that keeps falling downstream, for example) would have a step between the two ends and cannot be represented.
- **With the periodic boundary (type 4), the length of the strip can affect the result**: patterns along the shore can appear only
  with spacings of the strip length divided by a whole number. The spacing and strength of patterns that grow by themselves, such as
  bars, rip currents and eddies, may change with the length of the strip[^allen96]. Compare with a run twice as long, and use a
  length at which the values you want do not change. Turbid water that leaves in the south comes back from the north, so the
  boundary does not suit runs that follow how something moves away from its source either.
- **Long-wave radiation (type 2) passes without reflection only small-amplitude long waves that reach the edge at normal
  incidence**: a wave arriving obliquely is partly reflected (for a plane linear long wave, 7 % of the amplitude at 30°
  from the normal, 17 % at 45° and 33 % at 60°; the formula is in §5 of the [explanation](hydraulics.md#5-edge-boundaries)).
  A wave whose amplitude is not small compared with the depth and a short dispersive wave (nonhydrostatic) are partly
  reflected too. No test or example measures the size of the reflection of obliquely incident waves in a computation. A
  single grid has no absorbing layer (sponge), so keep the edge away from the area of interest and end the computation
  before reflected waves return, or place the edge where waves reach it as nearly normally as possible. At an edge through
  which a flow keeps leaving, the water level rises ([edge boundaries](#edge-boundaries-list_bound_edge)).
- **Long-wave radiation (type 2) also reflects waves in a narrow channel**: in a corner cell next to a wall edge the
  diagonal face that leaves through the corner is closed, so the width open to the wave is narrower. In a channel between
  two walls, 41 % of the height of a wave at normal incidence is reflected at a width of one cell, 11 % at three cells and
  3 % at ten (formula and trial runs in §5 of the [explanation](hydraulics.md#5-edge-boundaries)). When you compute a
  tsunami or the like on a section one row wide, place the offshore end far enough away for the computation to end before
  the reflected wave returns to the shore (example
  [tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)).
- **Prescribed water level cells reflect waves that reach them from inside**: they hold the water level at the given
  value, so a wave that arrives is reflected there ([test/nhcurrent](../../../test/nhcurrent/en/README.md) ends its
  analysis before the waves reflected by the prescribed-level cells at the far end return). When an incident wave is given
  with prescribed water level cells, the waves reflected by the coast are reflected again by the same cells (in the
  example [monai_valley](../../../examples/monai_valley/en/README.md), moving the offshore boundary farther away changes the
  highest run-up by 7 %). The Flather condition, which gives an external level and velocity while letting returning waves
  pass, exists only for the child grid of a nest (`nest_bc = 3`; [nesting](nest.md)).
- **In runs with `f_adaptive_runge = 1`, the velocity along the column next to prescribed-level cells can become uneven from row
  to row**: this is the same defect as for sea cells ([tide chapter](tide.md#constraints-and-notes)). In a trial where the level
  of the last column of a small basin moved up and down by 1 m, the velocity was biased by up to 0.10 m/s (0.001 m/s with the
  default 0).
- **Internal sources and segment inflow distribute the given discharge by rules**: an internal source has no direction
  (momentum), and a sink takes less than specified once its cells are empty. The distribution of a segment inflow across
  the section follows the rule of `inflow_dist` and is not the distribution of a computed upstream flow. In modes 1 and
  2, which weight the discharge by the depth, the uniform distribution starts to blend in at a Froude number of 0.5, and
  in a section with floodplains that share sends too much water to the floodplains (the fast river of
  [test/inflowdist](../../../test/inflowdist/en/README.md)). In supercritical rivers the distribution is uniform. To fit the
  section there, put each inflow cell in a group of its own and divide the discharge among them (see the item on a
  channel whose banks are walls below).
  Results near the inlet depend on that rule and on `f_inflow_edge`, so keep the reach of interest away from the inflow
  segment
  ([segment inflow](#segment-inflow-list_bound_inflow)).
- **A strong internal source in a single cell sends jets along the grid axes**: the water does not spread in a circle but
  gathers in the four axis directions. In a trial on a flat bed with a depth of 2 m and n = 0.03, with 50 m³/s put into one
  cell of 10 m for 10 minutes, the velocity ten cells away from the source was 0.23 m/s along the axes and 0.03 m/s or less
  in the other directions (0.04 m/s if the water spread in a circle). With the source spread over 3 × 3 cells it was
  0.03 m/s in every direction. Even with a single cell, the water spread almost in a circle when the discharge was 5 m³/s or
  the roughness was n = 0.1. Spread a strong source over 3 × 3 cells or more.
- **In a channel whose banks are walls, the velocity downstream of a segment inflow is uneven across the channel**: the
  inflow faces of the cells at the wall corners close and their share of the water goes to the inner cells. Friction evens
  it out over 1 to 2 times the length $`h^{4/3}/(2 g n^2)`$ ($`h`$ is the depth and $`n`$ Manning's roughness). In a trial
  with a flat channel 12 m wide and 1.55 m deep with n = 0.020 on 2 m cells, this length was 230 m and the velocity was
  0.86-1.13 times the mean of the section at 100 m and 0.96-1.04 times at 400 m. When the velocity distribution across the
  channel matters, use prescribed water level cells at the upstream end too and fit the discharge with the roughness
  (example [canal_tracer](../../../examples/canal_tracer/en/README.md)). To keep the given discharge as it is, put each
  inflow cell in a group of its own and divide the discharge of the section among them, in proportion to the 5/3 power of
  the depth or following a measured distribution (up to 50 groups; example
  [missouri_dye](../../../examples/missouri_dye/en/README.md)).
- **On cells that are long along the flow, the water surface just downstream of a segment inflow can be greatly disturbed**:
  in a trial with a canal 24 m wide and about 1.6 m deep (both banks are walls at the edge of the domain) on cells of 4 m
  along the flow × 2 m across, run for 15 minutes with the inflow distributed by conveyance (`inflow_dist = 2`), the depth
  within 20 m of the inflow departed from uniform flow by −1.4 to +2.8 m, and the largest velocity reached 5.0 m/s (the mean
  of the section is 0.7 m/s). With the inflow distributed evenly (0) the departure was −0.3 to +0.3 m, but the largest
  velocity was 4.6 m/s. On square cells of 2 m it was −0.4 to +0.4 m and 2.2 m/s with 2. With the inflow divided among the
  cells as in the item above, the departure on the long cells was 0.02 m once the starting wave had left.
- **Substances in water entering through open edges**: water that enters through a type 2 edge is clean for transported
  substances, and through a type 3 edge it enters with the concentration of the mirror cell. No setting gives a
  concentration to an edge (bring in water carrying substances with a segment inflow; prescribed water level cells take a
  boundary concentration for water quality only).
- **What has been verified**: the tests in [tests and examples](#tests-and-examples) check the distribution, sediment and
  feed of segment inflow (inflowdist, inflowadv, uniflow, sedinflow, sedfeed), that free outflow passes a uniform flow (uniflow), that
  an alongshore flow passes lateral Neumann edges (stageside, wfcurrent), that the seam of the periodic boundary is treated
  like any other row (periodic), the exchange of substances at prescribed water level cells (wqbound) and the agreement of a nested boundary with long-wave radiation when the parent is still
  (nest_identity). No test measures how much waves are reflected at long-wave radiation or lateral Neumann edges.

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Hydraulics of structures and boundaries](hydraulics.md#references).

[^allen96]: Allen, J. S., Newberger, P. A. and Holman, R. A. (1996): Nonlinear shear instabilities of alongshore currents on plane beaches. *Journal of Fluid Mechanics*, 310, 181–213. doi:10.1017/S0022112096001772 (in shallow-water computations that are periodic along the shore, the disturbances of the longshore current behave differently when the length of the domain equals the wavelength of the fastest-growing wave and when it is much longer; checked in the abstract, main text not checked)
