# Boundary conditions (&list_bound_edge / source / stage / inflow)

> English mirror of docs/users_guide/boundary.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Defines the exchange of water between the computational domain and the
outside world. This chapter describes boundary conditions on the ENC grid.
Combine the following **four groups** as needed in the file specified by
`fn_boundary`.

| Family | Group | Where it acts and what it prescribes |
|---|---|---|
| A Edge boundaries | &list_bound_edge | Base type for each outer grid edge (0 wall / 1 free outflow / 2 long-wave radiation / 3 lateral Neumann) |
| B Internal sources | &list_bound_source | Total Q(t) for a valid cell set; positive for injection, negative for extraction |
| C Prescribed water level | &list_bound_stage | Set depths in a valid cell set from the prescribed level η |
| D Segment inflow | &list_bound_inflow | Non-negative total Q(t) through the outer normal faces of edge cells |

Omitting source, stage or inflow adds no such condition. Omitting edge
settings **keeps the default walls**. Segment inflow overrides the
specified outer normal faces, so part of the west edge can admit flow even
with `f_bc_w = 0`. Internal works such as pumps and culverts belong to the
separate `fn_structure` file ([structures](structure.md)). The equations
of free outflow, long-wave radiation and the segment-inflow distribution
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

Cell indices `(i, j)` are **1-based**, with `i` increasing west→east and
`j` north→south (add +1 to 0-based GIS row/column indices;
[coordinates chapter](coordinates.md)).

![Four boundary families applied to outer faces and cell sets](../../figs/boundary_families_en.svg)

(a) Illustrative 16-column × 11-row layout. North and west default to walls;
south uses free outflow and east long-wave radiation. D overrides only the
west normal faces at `(1, 6)` through `(1, 8)`; no wall is drawn over them.
B is the source set `(5, 4), (5, 5)`; C is the prescribed-level set
`(12, 9), (13, 9), (13, 10)`. (b) The quantities and main conditions for each
group. Arrows show permitted directions, not discharge magnitudes, computed
results or the ENC flux stencil. These indices illustrate the drawing;
the input examples below are separate.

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
| Catchment rainfall runoff | 0 (default) | rainfall | stage_eta = -999 at the outlet cell (complete drain) | Edge boundaries do not act on catchment terrain surrounded by nodata |
| River flood inundation | 0 (the downstream edge may be 1) | segment inflow Q(t), inflow_dist=2 | prescribed level (time series) or free outflow at the downstream end | Specific discharge guide: annual maximum 1-5, design flood 5-20 m³/s/km² (catchments of 10-100 km²) |
| Tsunami | 2 (long-wave radiation) on the seaward edges | initial level e0 + prescribed level stage_val on the seaward edge (incident waveform) | 2 | Inland edges 0 or 1 |
| Storm surge | - | the sea is fn_tide ([tide](tide.md)) | same | Edge boundaries do not act on sea-mask cells (nothing happens even when a sea cell touches the grid frame; the sea level is forced by the tide) |
| Pluvial (urban) flooding | 0 | rainfall | drainage pumps ([structures](structure.md)); sewers via the [conduit layer](gwflow.md) | Omitting the outlet drains out of the domain |
| Dam break, bore | 0 | initial level (fn_hinit) | downstream edge 1 | Check the initial Cn_max |

## Edge boundaries (&list_bound_edge)

Free outflow (critical-depth drop) and long-wave radiation (Sommerfeld, Flather): [supplement](hydraulics.md#5-edge-boundaries).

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

| Type | Meaning | Suited for |
|---|---|---|
| 0 (default) | impermeable (wall) | tanks, closed catchments |
| 1 | free outflow. Advancing flow passes through as is, and standing water drains by free overfall along the flow direction (outward normal for still water), with total flux based on the natural width. At a subgrid channel outlet, upstream channel velocity and channel direction set the exit flux. No inflow | outflow of flood flows advancing over dry ground |
| 2 | long-wave radiation, projected along the outward normal with a natural-width total. No outflow at the reference still-water level; only the water level deviation of waves reaching the boundary is transmitted (inflow of receding waves is also allowed) | propagation of tsunamis, storm surges, and waves |
| 3 | lateral Neumann. The same topography and flow are treated as continuing beyond the boundary (zero normal gradient). The momentum equation of a boundary face is solved with the same formula as an interior face, taking the partner outside as the cell moved into the grid along the normal of the edge (a mirror). Both inflow and outflow are allowed. Scalars such as suspended load and water quality flow in with the concentration of the mirror, and bed load takes the flux of the face one cell inward along the normal of the edge (all zero gradient) | the left and right sides that cross a coast (wave-driven longshore currents pass through; [coastal wave field](wavefield.md)) |

- The reference water level of type 2 is determined in the following
  order of precedence. (1) An explicit `bc_eta_w/e/n/s` (uniform value;
  same elevation datum as z). (2) If the initial condition is a fixed
  water level (f_htype=2), the uniform e0 (dry boundary cells also drain
  relative to this level). (3) Otherwise the initial water level of each
  boundary cell (even with a non-uniform initial level, the radiation
  flux at t=0 is exactly zero in every boundary cell).
- Ordinary type 2 sets zero flux where `h < dd`; radiation alone does
  not rewet a dry boundary cell.
- For a nested child with `nest_bc = 3`, type 2 uses the parent level
  and outward normal velocity in a Flather condition:
  `u_n = u_n,e + sqrt(g/h) (η − η_e)`. Configure this in the child's
  `&list_nest` ([nesting](nest.md)).
- So that the boundary rows have the same solution as the interior rows on a coast
  that is uniform alongshore, type 3 matches the interior faces in the wet/dry rule,
  the adaptive Runge–Kutta, the suppression of excessive outflow, the reassignment of
  blocked openings, the advection term (the control volume of the boundary face is also
  computed with the same formula as an interior face, reading the mirror at positions outside
  the grid) and the
  diffusion term (the diffusion of the side cells is also computed with the mirror outside
  the grid and is added to the boundary faces too) (developer.md §90). If the topography
  changes alongshore near a side, the outside is
  treated as continuing that topography, so keep the area of interest away from the
  side. Because the advection term of the boundary face is computed with zero gradient
  outside the grid, advection does not accelerate the flow entering through a side even when
  the flow near a side where the flow enters is non-uniform along the side (near a river
  mouth, a delta or a structure, with the change of waves by currents, or with bed changes).
  Copying the value of the face one cell inward could make the inflow keep strengthening and
  diverge (developer.md §90.16 and §90.19; differences from earlier versions in §8 of the
  [supplement](hydraulics.md)).
- Edge boundaries take effect only on **edges where valid non-sea cells touch
  the grid frame**. They have no effect on catchment terrain surrounded
  by a rim of nodata (outside the mask) -- use prescribed water level
  cells for drainage in that case.
- For a working example see
  [tutorial Step 3](../../../tutorials/wave/en/README.md#step-3-setting-boundary-conditions).

**Outputs for this section**: no outflow ledger; read it as the decrease of S in the log and the Q of a transect along the edge. Check reflection at a radiation boundary with a probe level ([Output and monitoring](#output-and-monitoring)).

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
internal rectangular-equivalent depth. The level clamp follows sources and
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
- For **tidal reaches and backwater**, use a water level time series
  `stage_val(:,k,n) = t, eta`.
- **Stage cells cannot be placed on sea-mask (fn_sw) cells** (the same
  holds for internal sources and inflow segments; the run is stopped at
  initialisation with an error). The level of a sea cell is forced by the
  tide ([tide](tide.md)), so place stage cells on the "solved" cells on
  the land side.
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
segment on the outward normal face of a cell segment touching the outer
edge. Unlike an injection, it is a directional inflow carrying
momentum.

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
| 1 | proportional to depth | depth-weighted component has unit-width discharge proportional to h; zero weight where h < dd |
| 2 | proportional to conveyance (h^(5/3)) | same as a uniform-slope Manning cross section. Distribution resembling a river cross section |

Modes 1 and 2 blend the weighted distribution with the uniform-width
distribution, according to the estimated Froude number at the deepest cell.
A cell with `h < dd` has zero weighted contribution but can still receive
the uniform contribution. These modes therefore do not always exclude the
dry floodplain. Dry or shallow sections move toward uniform distribution
to reduce concentration of discharge into thin water layers.

- Where a cell at the end of the segment touches a wall corner or nodata
  and lacks the interior edge that would pass water on in the inflow
  direction, its inflow face is closed automatically and the total inflow
  is distributed over the remaining cells (the interior of a straight
  segment behaves as before). Forcing the same unit-width discharge into a
  corner cell as into the straight part cannot be passed on, and a
  store-and-release oscillation grows (developer.md §69.9, in Japanese).
  If every cell of the segment is in the same condition, nothing is closed.
- Discharges are non-negative only (for outflow use prescribed water
  level or extraction).
- When combined with sediment computation (suspended sediment), the
  incoming sediment can be given as a concentration time series
  `inflow_cs` or a sediment discharge time series `inflow_qs`
  (mutually exclusive) ([sediment and geomorphic change
  chapter](geomorph.md)). If unspecified, the inflow is clear water.
  With `inflow_cs_eq(n) = 1` the inflow concentration is instead the
  equilibrium concentration evaluated from the shear stress of the inflow
  cells times `inflow_cs_fac(n)` (default 1; equilibrium feed, exclusive
  with cs / qs, requires f_suspend = 1). With mixed grain sizes
  (`f_bedmix = 1` on the geomorph side) it is also multiplied by the
  class-1 fraction of the exchange layer of the inflow cell (as the
  entrainment from the bed is; [mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix)).
- Bed load can be fed in two ways. `inflow_qb(:,k,n) = t, Qb` (or
  `fn_inflow_qb(n)`; time (min), m3/s solid volume) adds Qb(t), divided
  equally among the inflow cells, as a source to their bed (z and soil
  thickness rise) and the bed load of the inflow cells carries it into the
  domain (nothing flows out through the faces of the segment; it piles up
  when above capacity, like sediment replenishment; use it when the
  upstream supply is given). The capacity feed is `fluv_bcfeed = 1` on
  the geomorph side (the supply through the inflow face equals the net
  outflow of the inflow cell times `fluv_bcfeed_fac`; with factor 1 the bed
  of the inlet is fixed) and also acts on inflow-segment faces.
- With mixed grain sizes (`f_bedmix = 1` on the geomorph side) the feed needs
  the class composition. Give either a constant composition attached to the
  total series, `inflow_qbfrac(:,n)` (one fraction per class, summing to 1),
  or a per-class series `fn_inflow_qbmix(n)` (each line holds the time (min)
  and the feed of each class in m3/s solid volume; exclusive with
  `inflow_qb`, `fn_inflow_qb` and `inflow_qbfrac`). All segments use the same
  number of classes. A feed without a composition stops the run at
  initialization ([Mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix)).
- When mixed grain sizes and debris flow are combined (`f_bedmix = 1` and
  `f_debris = 1` on the geomorph side), the inflowing sediment (`inflow_cs`,
  `inflow_qs`) needs its class composition. Give either a constant composition
  `inflow_csfrac(:,n)` (one fraction per class, summing to 1) or a composition
  series `fn_inflow_csfrac(n)` (each line holds the time (min) and one fraction
  per class, summing to 1 on each line; linear interpolation between lines;
  exclusive with `inflow_csfrac`). All segments use the same number of classes.
  Inflowing sediment without a composition stops the run at initialization, and
  so does a composition given to a run without the combination
  ([Mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix)).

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
  along the edge.
- On prescribed-level cells the probe `h` and `z + h` equal the given
  level.

**Restart**

- Boundary time series are re-read from the restart time; there is no
  saved state. The reference level of the radiation boundary (when
  `bc_eta_*` is not given) is derived again from the restored state (the
  boundary-cell levels at the saved time; see [restart](restart.md)).

**How to read and check**

- Inflow check: compare the total segment inflow Σ(q × Δt) with the
  integral of the downstream transect Q (the aggregates in `summary.csv`
  help).
- Check reflection at a radiation boundary (type 2) with a probe near the
  edge (no returning level). When ponded water does not leave through a
  free-outflow edge (type 1), check the ground slope towards the edge and
  dd.

## Tests and examples

- [test/sedinflow](../../../test/sedinflow/en/README.md): sediment concentration/flux specifications for segment inflow, with a ledger check against the injected total.
- [test/nhcurrent](../../../test/nhcurrent/en/README.md): prescribed-stage settings that maintain a uniform current and generate a sinusoidal wave.
- [test/wqbound](../../../test/wqbound/en/README.md): check that a water-level cell acts as outside water for water-quality substances (it passes on the substance that flows in without storing it, and backflow brings in water at the boundary concentration).
- [test/nest_identity](../../../test/nest_identity/en/README.md): the `flather` configuration compares a nested boundary driven by a still-water parent with a stand-alone radiation boundary.
- Annotated example of all parameters: [examples/List_samples/list_boundary.txt](../../../examples/List_samples/en/list_boundary.txt)
- Edge boundary (radiation): [tutorials/wave](../../../tutorials/wave/en/README.md) Step 3
- Structures such as drainage pumps and sluice gates are on the fn_structure side ([structures chapter](structure.md)).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Hydraulics of structures and boundaries](hydraulics.md#references).
