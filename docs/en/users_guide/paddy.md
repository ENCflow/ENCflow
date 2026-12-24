# Paddy-field storage and paddy-field dams (storage of rice paddies and restriction of their outlets; fn_paddy)

> English mirror of docs/users_guide/paddy.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

This feature computes **paddy-field storage** (rice paddies holding rainwater for a while inside their levees
and releasing it slowly through their outlets) on the grid. It puts the storage of paddy fields and the
discharge laws of their outlets on the grid, so that you can estimate how the runoff and the inundation change
with the adoption ratio, the type of device and the ponding before the rain.

**Contents**

- [Enabling and settings](#enabling-and-settings)
- [Getting started (minimal input)](#getting-started-minimal-input)
- [How it works](#how-it-works)
- [Output and checks](#output-and-checks)
- [Scope and restrictions](#scope-and-restrictions)
- [Parameters and the basis of their defaults](#parameters-and-the-basis-of-their-defaults)
- [Verification and examples](#verification-and-examples)

A **paddy-field dam** (*tambo dam*) is a measure that strengthens this storage: a plate that restricts the
outflow (a hole or a notch) is fitted to the outlet (drainage box) of a rice paddy, so that the water of a heavy
rain is stored for a while inside the levees and the peaks of the drains and rivers downstream are lowered. It
is not a facility like a dam or a retention basin[^maff2026]; the plate only restricts the flow, and no release
is operated as at a dam.

Terms used in this chapter:

- **Levee**: the earth bank around a paddy field. Water above the levee height overflows.
- **Outlet**: the opening that releases the water of a paddy field to a drain. The height of the plates in the
  drainage box and the size of their holes decide its discharge (the device law).
- **Class**: paddy fields with normal outlets are class 1, and paddy-field dams are class 2; the two are treated
  separately.
- **Adoption ratio**: the share of paddy fields made into paddy-field dams. With 0, only the storage that paddy fields
  have anyway is represented.
- **Ponding depth and decrease in depth**: the ponding depth is the water depth above the field surface; the decrease in
  depth (percolation) is the depth by which the water of a paddy field falls in a day through infiltration and the like.

There are two representations of the paddy fields, matched to the grid size and chosen by the input (Figure 1).

- **A: subgrid tanks** (give the paddy area fraction `fn_pd_frac` or `pd_frac`): the paddy fields in a cell are lumped
  into one tank per class (see [How it works](#how-it-works) below). The same formulas can be used from basin models of
  100–200 m to drainage districts of 20–50 m. The exchange with the surface water can be chosen from two modes. The
  default **one-way** mode puts only the rain on the paddy fields into the tanks; the **two-way** mode
  (`f_pd_exchange = 1`) also lets river and inland flood water enter the paddy fields through the outlets and over the
  levees (see [Relation to the surface water](#relation-to-the-surface-water-one-way-and-two-way) below).
- **B: resolved plots** (give the map of plot numbers `fn_pd_plot`): on a grid of 5–10 m each plot is solved as a group
  of cells, with the levees as virtual walls and the outlets as notches in them (see
  [Resolved plots (B)](#resolved-plots-b) below). The ponding of the plots, the overflow of the levees, the backflow from
  the drains and the inflow of flood water are represented by the shallow water computation itself.

![The two representations of paddy fields: A lumps the paddy fields of a coarse cell into one tank per class, and B resolves the plots on a fine grid with the levees as walls](../../figs/paddy_repr_en.svg)

**Figure 1:** The two representations of paddy fields (schematic). (a) A: the paddy fields of one cell of a coarse grid
are lumped into one tank per class, which releases water through the outlets and by overflow to the surface water of the
cell. (b) B: a fine grid resolves the plots; levee walls stand on the edges where the plot number changes, and only the
outlet edges flow by the device law.

A and B cannot be mixed in one run. The explanations of A below (paddy tanks, relation to the surface water) do not
apply to B. The history and the decisions of the design are in developer.md §127, and the study and the list of
references are in docs/paddy_plan.md.

## Enabling and settings

Give `fn_paddy` in `&list_sysparam` (`"-"` for the same parameter file). The settings are one group.

```
&list_paddy
  fn_pd_frac = 'paddy_frac.txt'   ! map of the paddy area fraction (share of the cell area, 0-1)
  pd_adopt = 0.5                  ! adoption ratio (share of the paddy area made into paddy-field dams; default 0)
  !pd_aplot = 3000.0              ! representative plot area (m2; default 3000)
  !pd_hlev = 0.30                 ! levee height (m; default 0.30)
  !pd_dev_type(2) = 1             ! device type of the paddy-field dams (default 1 = separated type)
  !pd_open_d(2) = 0.05            ! diameter of the hole of the outflow control plate (m; default 0.05)
  !f_pd_exchange = 1              ! two-way: flood water also enters the paddy fields (default 0 = one-way, rain only)
  !fn_pd_catch = 'paddy_catch.txt' ! map of the catchment fraction (share of the area whose rain flows into the paddy fields; default 0)
/
```

`f_paddy = 0` disables it temporarily while keeping the settings. Give the area fraction either as a map
`fn_pd_frac` or as a uniform value `pd_frac`, and the adoption ratio either as a map `fn_pd_adopt` or as a
uniform value `pd_adopt`.

For the resolved plots of B, give the plot numbers instead of the area fraction (combining them with the inputs of A
only, `fn_pd_frac`, `pd_frac`, `fn_pd_adopt`, `pd_adopt`, `pd_aplot` and `f_pd_exchange`, stops the run).

```
&list_paddy
  fn_pd_plot = 'plot.txt'         ! map of plot numbers (0 = not a paddy field; integers)
  fn_pd_outlet = 'outlet.txt'     ! direction of the outlets (1-8 on the outlet cells, 0 elsewhere)
  fn_pd_class = 'class.txt'       ! class of the outlets (on the plot cells 1 = normal, 2 = paddy-field dam; default all 1)
  !pd_hlev = 0.30                 ! levee height (m; default 0.30; the same for all plots)
  !pd_dev_type(2) = 1             ! device type of the paddy-field dams (same as A)
/
```

## Getting started (minimal input)

Only the **paddy area fraction** (`fn_pd_frac` or `pd_frac`) is required. Make the share of the area of each
grid cell from land-use data (for example the "paddy field" class of the National Land Numerical Information
land-use subdivision mesh) in preprocessing (the model does not read land use; this is the same idea as the preprocessing that makes masks from
land use, see the sea mask and channel mask section of [Geographic information](geoinfo.md) and developer.md §40). If the rest is omitted, a plot of 30 a, levees of 0.30 m, a decrease
in depth of 5 mm/d and no adoption (all normal outlets = a water-level board of 0.03 m × 0.30 m wide) are used,
and the adopted values are shown on the screen with `(default)`. Compare the effect of paddy-field dams by
giving `pd_adopt`.

**Typical setups**

| Setup | Configuration | What to look at |
|---|---|---|
| River peaks of a basin (100–200 m) | map of the paddy area fraction + compare runs with adoption ratio 0 and 1 (and in between) | peak and timing of the discharge on the flux lines of the channels, storage and full share in `paddy.csv` |
| Water level of the main drain of a district (20–50 m) | main drain as a channel mask with a subgrid width, paddy fields by the area fraction | discharge on the flux lines and water level at the probes of the main drain, ponding depth `Hpd` |
| Comparing devices | change `pd_dev_type(2)` and the size of the hole | rate of the outflow (outlet flow and overflow) `qsurf` and storage in `paddy.csv` |
| Comparing the state before the rain | `pd_h0` (0 = empty for mid-season drainage, 0.03 = normal ponding, 0.30 = full from an earlier rain) | same as above |
| River and inland flooding (coarse grids) | `f_pd_exchange = 1`; overtopping or breaching of rivers and backwater of drains given through channels and boundaries | inundation depth `H`, the inflows inflow and levee_in in `paddy.csv`, `Hpn` and `Hpd` |
| Ponding, overflow and backwater of plots (B on 5–10 m) | `fn_pd_plot`, `fn_pd_outlet`, `fn_pd_class`; farm roads, drains and settlements in the terrain, pumping stations and sluices as boundaries and structures | water depth `H` (including the ponding of the plots), flux lines and probes of the drains, outlet and levee flows in `paddy.csv` |

Make the inputs of B in preprocessing from field polygons (polygons of the farmland plots) or the like. The plot numbers
are the plot polygons burned into the grid, the outlets are an outlet cell and a direction (towards the drain) chosen for
each plot, and the class has 2 in the adopted plots. At least 3 cells are needed across a plot, so for a standard plot of
30 a (30 m × 100 m) the grid should be 10 m or finer. Make the field surface of each plot flat (with a 5 m DEM as it is,
an error of ±14–15 % in the storage of a plot has been reported[^tebakari2023]).

## How it works

### Paddy tanks

In A, the paddy area fraction a of cell (i, j) is split into two classes by the adoption ratio r (Figure 1(a)).

```math
a_1 = a\,(1 - r)\ (\text{normal outlets}),\qquad a_2 = a\,r\ (\text{paddy-field dam outlets})
```

The paddy fields of class c have one ponding depth $`H_c`$ (water depth above the field surface) in the cell,
and there is one outlet for each representative plot area $`A_{\mathrm{plot}}`$. The number of outlets in the
cell is $`N_c = a_c\,\Delta x\,\Delta y/A_{\mathrm{plot}}`$, the outflow of the cell is $`N_c\,Q_c`$, and the outflow
rate per unit paddy area is

```math
q_c = \frac{Q_c(H_c, h_D)}{A_{\mathrm{plot}}}
```

Because $`q_c`$ does not depend on the grid size, the same paddy fields respond in the same way on a grid of
100 m and on a grid of 20 m (the same form as an earlier study that represented paddy fields in a coarse
distributed runoff model as tanks on the area fraction of each cell[^nihei2024]). Every step (right after the
shallow water flow) the tanks advance in this order.

1. **Rain**: the rain $`a\,R\,\Delta t`$ that fell on the paddy fields is taken from the surface water and
   $`R\,\Delta t`$ is added to each tank (R is the rain at the ground, after
   [rainfall interception](forcing.md) when it is used). With a catchment fraction c, the rain taken is
   $`(a + c)\,R\,\Delta t`$, and the rain of the catchment is shared among the paddy fields of the surrounding 3 × 3 cells
   ([Catchment fraction](#catchment-fraction-fn_pd_catch) below).
2. **Outlet flow**: $`\Delta H = q_c\,\Delta t`$ is moved to the surface. $`h_D`$ is the surface water depth of the
   cell (the water level downstream of the outlet measured from the field surface).
3. **Overflow**: the part of $`H_c`$ above the levee height is moved to the surface at once (the same treatment
   as the simple paddy runoff calculation program of MAFF[^maff2026]).
4. **Decrease in depth**: water leaves the system at the rate `pd_perc_mmd` (it does not enter the groundwater).

The water moved to the surface flows as surface water of the cell with the shallow water flow and gathers in
the channels and drains.

#### Catchment fraction (fn_pd_catch)

Part of the rain on levees, farm roads and upland higher than the plots flows over the levees into the neighbouring paddy
fields. In A on a coarse grid these are the non-paddy part of a cell, so without further input their rain becomes surface
water and heads for the drains (overestimating the water sent to the drains and underestimating the effect of paddy-field
dams). Giving the catchment fraction c (`fn_pd_catch`; the share of the cell area whose rain flows into the paddy fields)
puts that rain into the tanks as well.

**Mechanism**

- The rain taken from the surface is $`(a + c)\,R\,\Delta t`$ of the cell where the rain falls. The rain of the catchment
  $`c\,R\,\Delta t`$ is shared among the paddy fields of the 3 × 3 cells centred on that cell (cells outside the domain
  excluded) in proportion to their area (regardless of class; an original simplification).
- Every receiving tank gets the same depth $`w = c\,R\,\Delta t/A`$ ($`A`$ = the sum of the paddy area fractions of those
  3 × 3 cells). The rain of the tanks of a paddy cell is the rain of that cell $`R\,\Delta t`$ plus the sum of $`w`$
  received from the surrounding cells where rain falls. The water shared out equals the rain of the catchment, and it
  enters the tanks within the step in which it falls (no travel time).
- The rain is shared with the surrounding cells because a plot that straddles the boundary of coarse cells leaves cells
  containing only part of the plot and farm roads or upland. Putting the rain of the catchment only into the tanks of the
  same cell gathers it there, and those tanks overflow easily (in D of the example
  [paddy_dam](../../../examples/paddy_dam/en/README.md) this was the largest factor in the difference from the computation
  that resolves the plots; developer.md §127.14). Sharing with the surrounding cells approximates the spreading of water
  within a plot.
- The tank area, the number of outlets, the levees, the decrease in depth and the cross-section of the two-way mode (the
  non-paddy share 1 − a/gv) stay those of a. Unlike adding the catchment to the area fraction, the ponding depth and the
  number of outlets do not change.
- With water quality, the substance of the rain on the catchment also goes where the water goes (the pools of the
  receiving tanks).

**Making c**

- c is counted in the cell where the rain falls (the model does not trace the terrain). From high-resolution terrain and a
  plot map, trace the rain of cells that are neither plots nor drains by dividing it equally among the lower neighbouring
  cells, and aggregate the share that reaches a plot over the coarse cell where the rain falls (`catchment()` in
  `make_district.py` of the example [paddy_dam](../../../examples/paddy_dam/en/README.md)).
- The rain is divided equally because the flow falling from farm roads and upland higher than the plots and drains does
  not depend on how deep the receiving side is (following the single steepest descent or dividing in proportion to the
  slope sends most of the rain on a farm road between paddy fields and a drain to the drain).
- When the area fraction a is given as the field surfaces (without the levees), include the area of the levees (also the
  part cut from the area fraction by a cap) in c.
- The rain sent into the paddy fields does not infiltrate or evaporate on the way, so for a catchment that infiltrates
  (fields, upland), give its area multiplied by a runoff coefficient as c.
- 0 ≤ c, a + c ≤ the void ratio gv, and c > 0 only on cells with paddy fields (a > 0) (otherwise the run stops at
  start-up).

The limits of accuracy are under "Coarse grids (A)" in [Limits of accuracy](#limits-of-accuracy), and the features it
cannot be combined with are in [Combinations that cannot be used](#combinations-that-cannot-be-used).

### Device laws of the outlets

The discharge Q (m³/s) of one outlet is obtained from the ponding depth H and the water depth downstream
$`h_D`$ (same datum). There are three elements.

**Weir (crest of the water-level board or of the outflow control plate; crest height z, width B,
coefficient C)**. $`h_1 = H - z`$ and $`h_2 = \max(h_D - z, 0)`$.

```math
Q = \frac{2}{3}C\sqrt{2g}\,B\,h_1^{3/2}\quad(h_2/h_1 < 2/3),
\qquad
Q = \sqrt{3}\,C\,B\,h_2\sqrt{2g\,(h_1 - h_2)}\quad(h_2/h_1 \ge 2/3)
```

The two are continuous at the switching point. With C = 0.525 they agree with the Honma formula (0.35 and
0.91; [Explanation of hydraulic laws](hydraulics.md) §1) used for levee overflow in ENCflow. Generalising the
form of the Honma formula with the discharge coefficient C is our own construction.

**Triangular notch (V-notch; vertex height z, angle θ)**: $`Q = \tfrac{8}{15}C\tan(\theta/2)\sqrt{2g}\,h_1^{5/2}`$[^maff2026].
For submergence the ratio of the submerged to the free weir flow
$`S(\rho) = \tfrac{3\sqrt{3}}{2}\rho\sqrt{1 - \rho}`$ ($`\rho = h_2/h_1 \ge 2/3`$) is applied (our own analogy).

**Hole (circle of diameter d, or rectangle of width b and height e; bottom height $`z_o`$)**. The free outflow is
the integral over the chord width of the hole.

```math
Q_f = C\int_{z_o}^{\min(H,\ z_o + \text{height})} b(y)\sqrt{2g\,(H - y)}\,dy
```

This form also holds at low heads where only part of the hole is under water[^yoshikawa2010][^miyazu2012]; when H
is well above the height of the hole it approaches $`C\,a\sqrt{2g\,(H - \text{centre of the hole})}`$[^maff2026].
When the water depth downstream is above the bottom of the hole, the smaller of $`Q_f`$ and the submerged formula
$`Q_s = C\,A_w\sqrt{2g\,(H - h_D)}`$ ($`A_w`$ is the area of the hole below H)[^miyazu2012] is taken (the
same idea as joining the three flows of a culvert by the smaller one; [Explanation of hydraulic
laws](hydraulics.md) §2; our own construction).

The device type `pd_dev_type` assembles the elements[^maff2026].

| Type | Device | Discharge |
|---|---|---|
| 0 | water-level board only (normal outlet; a removed board is crest 0) | weir (crest `pd_board_h`, width `pd_board_w` of the water-level board) |
| 1 | separated type (an outflow control plate with a hole inside the drainage box, apart from the water-level board) | min(weir of the water-level board, hole + overflow of the crest `pd_plate_h` of the outflow control plate) |
| 2 | integrated type (a hole or notch in the lower part of the water-level board) | hole + overflow of the crest of the water-level board |

- With type 1, the weir of the water-level board decides the discharge while the rain is small (no restriction), and the
  hole restricts it once the discharge exceeds what the hole can pass.
- With type 2 the hole restricts from the start of the rain. Give the crest of the water-level board `pd_board_h` above
  the hole (the height up to which water is stored). With the default 0.03 m, water flows both through the hole and over
  the crest, and the outlet passes more than a normal outlet (type 0).
- Integrated types with a triangular notch (V-notch weir) or a rectangular notch (gate-shaped weir) are given by the hole
  shapes `pd_open_type` = 3 and 2 of type 2.

![Long sections of the drainage box of device types 0, 1 and 2, and the curves of the outflow rate of types 0 and 1 for the default dimensions](../../figs/paddy_device_en.svg)

**Figure 2:** Device laws of the outlets. (a) Long sections of the drainage box for device types 0, 1 and 2 (schematic;
dimensions exaggerated). (b) Outflow rate per unit paddy area for the default dimensions (free outflow with a downstream
depth of 0; values computed from the formulas of the device laws, not model results). At a ponding depth of 0.30 m,
type 0 gives 89 mm/h and type 1 3.3 mm/h; rain stronger than this is stored in the paddy fields of that class. Above a
ponding depth of about 0.041 m, the hole decides the discharge of type 1.

### Relation to the surface water (one way and two way)

The exchange between the tanks of A and the surface water of the cell is chosen from two modes with `f_pd_exchange`
(Figure 3).

**One-way (default; `f_pd_exchange = 0`)**

- The water depth downstream of the outlet $`h_D`$ is the surface water depth of the cell. When the surface water rises,
  the outlet becomes submerged and the outflow decreases; when the surface water level reaches the ponding depth, the
  outflow stops.
- Flow in the opposite direction (inundation entering the paddy fields through the outlets or over the levees) is not
  represented. The surface water is spread over the whole cell, so making the exchange two-way in this form would count
  the storage twice when the two levels become equal. Use the two-way mode for targets where inundation enters the paddy
  fields (for the error when reading inundation in the one-way mode, see [Limits of accuracy](#limits-of-accuracy)).

**Two-way (`f_pd_exchange = 1`)**: the surface water of a paddy cell is treated as a **step-shaped cross-section** with
the same mechanism as the channel cross-section shape σ (developer.md §127.6; design in docs/paddy_plan.md §13).

- Below the levee crest: only the non-paddy area (roads, drains, levees; the share 1 − a/gv of the open area of the
  cell) stores and conveys the water.
- Above the levee crest: the whole cell stores and conveys the water.
- The water of the paddy fields below the levee crest is held by the tanks. When the paddy fields are full and the
  level is above the levees, the water of the cell equals "open area × depth", without counting it twice.

![Cross-sections of one cell showing how the surface water and the paddy tanks relate in the one-way and two-way modes](../../figs/paddy_exchange_en.svg)

**Figure 3:** Relation between the surface water and the paddy tanks (schematic cross-section of one cell). (a) One-way:
the surface water spreads over the whole cell, and the tanks are held separately; inundation does not enter the tanks.
(b) Two-way with the surface water level below the levee crest: only the non-paddy part stores and conveys the water,
and the outlets flow both ways. (c) Two-way with the surface water level above the levee crest: the water over the
levees fills the paddy fields at once, and the whole cell stores and conveys the water.

Exchange between the surface and the tanks in the two-way mode (one step):

1. **Rain**: as in the one-way mode, the rain on the paddy fields goes into the tanks.
2. **Outlets (both directions)**: the device law is applied with the higher side as upstream. When the level of the
   drains (surface) is above the ponding, water flows back from the drains into the paddy fields through the outlets
   (using the same law regardless of the direction of the device is an original simplification). While the surface
   water level is at or above the levee crest, the outlets exchange nothing (the paddy fields fill in step 3).
3. **Levees**: ponding above the levee height overflows to the surface. When the surface water level rises above the
   levees, the surface water above the crest fills the paddy fields that are not full at once (shared in proportion to
   the free storage if it is not enough).
4. **Decrease in depth**: as in the one-way mode.

Resulting behaviour of the two-way mode:

- Incoming flood water first fills the roads and drains (surface), and the paddy fields fill when the level rises above
  the levees (detention). After all paddy fields are full, the flood spreads as inundation over the whole cell.
- When the level falls below the levees, the paddy fields keep water up to the levee height and drain slowly through the
  outlets (restricted by the hole for paddy-field dams).
- Results also differ from the one-way mode under rain alone, because the surface water gathers on the non-paddy area,
  becomes deeper and submerges the outlets more easily.

### Resolved plots (B)

With `fn_pd_plot`, the ponding of a plot is the water depth h of the shallow water flow itself, and the levees and the
outlets override the edges (the flows between cells) of the shallow water flow (Figure 4; developer.md §127.8; design in
docs/paddy_plan.md §14).

- **Levees (virtual walls)**: a wall stands on every edge (including the diagonals) between two cells with different plot
  numbers. Below the crest no water passes; above it the levee overflows in both directions by the Honma formula
  ([hydraulic laws](hydraulics.md) §1; the same formula as the virtual walls of river banks, multiplied likewise by the
  [length of the wall](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges) carried by the edge).
- **Crest height**: the larger of "field surface + levee height (plot cells) or ground (cells that are not plots)" of the
  two cells of the edge. Between terraced plots it is the higher field surface + levee height. Edges whose crest is not
  above both grounds (such as the edge of a road higher than the levee) are not walls (the water flows over the step of
  the ground).
- **Checkerboard corners**: a diagonal edge that crosses the pinch of another plot (a 2 × 2 checkerboard corner) is also a
  wall. Even a diagonal edge within one plot is a wall when the two cells beside it belong to the same other plot, and its
  crest is the largest of the four cells.
- **Outlets (notches in the walls)**: only on the edge between the outlet cell and the cell in its direction, the water
  flows by the [device law](#device-laws-of-the-outlets) instead of the wall. The side with the higher water level is
  upstream, and the ponding depth H and the downstream depth $`h_D`$ are both measured from the field surface of the
  outlet cell. When the level of the drain is higher than the ponding, the water flows back into the plot through the
  outlet (using the same law regardless of the direction of the device is an original simplification). When the level is
  above the crest, the levee overflow is added on this edge too. The cell an outlet points to may belong to another plot
  (drainage from plot to plot).
- **Outlet directions**: give the outlet cell a direction number from 1 to 8 counted in the order of the raster (the first
  line of the file is the top; Figure 4(b)). The cell in that direction must be inside the domain, must not belong to the
  same plot, and its ground must be below the crest. Two outlets facing each other on the same edge and an outlet pointing
  along a diagonal edge of zero width (`p_diagratio = 0`) are not allowed either (all of these stop at start-up).
- **Ponding before the rain**: when a run starts anew, the plot cells are filled to `pd_h0` (default: the level at which the
  outlet of the class starts to drain). Cells given deeper water by the initial conditions keep it.
- **Decrease in depth**: in every step, water leaves the plot cells at the rate `pd_perc_mmd`.

![Walls and outlets on the edges of plot borders, the numbers of the outlet directions, a checkerboard corner, and a long section of how the crest is set](../../figs/paddy_plots_en.svg)

**Figure 4:** Levees and outlets of the resolved plots (B) (schematic). (a) Walls stand on the edges where the plot number
changes (including the diagonals), and only the outlet edges flow by the device law. (b) Numbers of the outlet directions
(raster order). (c) Checkerboard corner: even a diagonal edge within one plot is a wall when the two cells beside it
belong to the same other plot. (d) Long section of how the crest is set: the crest is the larger of "field surface +
levee height (plot cells) or ground (cells that are not plots)" of the two cells, and the edge is not a wall when the
crest is not above both grounds.

Outside the plots (farm roads, drains, settlements) it is the usual shallow water flow. A drain narrower than a cell can
be given its actual width with a channel mask (`fn_rw`) and a subgrid width (`fn_width`), and an outlet can point to such
a cell (a channel cell without a river bank; a channel cell with a river bank cannot be used, because the outlet would
coincide with the wall of the bank).

### Combination with water quality (fn_wq)

When [water quality](wq.md) (`fn_wq`) is enabled, the water of the paddy fields also carries the substance (developer.md
§127.10; design in docs/paddy_plan.md §16.1). The substance is the single substance of the water quality chapter, and its
decay and settling coefficients are used as they are. There is no substance model specific to paddy fields (fertilizer,
turbid water from puddling, leaching of pesticides, etc.); it is a generic form that does not fix the kind of substance.

- **Tanks of A**: each class of tank has a pool of the substance, and the tank is fully mixed (concentration = mass of
  the pool / volume of the tank water). The substance moves in the same proportion as the water (the same treatment as
  intakes and pumps).
  - The substance of the rain on the paddy fields (concentration in the rain `wq_rain_conc`) goes into the pools of the
    tanks, and only the substance of the rain on the non-paddy part goes to the surface.
  - Outlet flow and levee overflow go to the surface at the tank concentration, and the decrease in depth leaves the
    system at the tank concentration.
  - In the two-way mode, water flowing back through the outlets and water filling the paddy fields over the levees enter
    the tanks at the surface concentration.
  - First-order decay (`wq_thalf`, `wq_k20`) also acts on the pools, and single-phase settling (`wq_vs`) is applied
    divided by the ponding depth of the tank.
  - When the two-way mode is combined with suspended sediment (`f_suspend`) and two-phase partitioning (`wq_kd`), the
    particulate part of the substance of the water entering the tanks, which is attached to the suspended sediment, is
    dropped on the field surface at once together with the sediment (it stays in the soil of the field surface and is
    counted in `settle_g` of `wq.csv`). Only the dissolved part enters the pools (developer.md §127.19). The particulate
    fraction is the same equilibrium partitioning as the two-phase partitioning of the water quality chapter.
- **Plots of B**: the plot water is surface water, so rain, advection, decay and settling are as in the water quality
  chapter. Only the decrease in depth takes the substance out of the system together with the water of the plot cells,
  at the surface concentration. With two-phase partitioning (`wq_kd`), it takes out only the dissolved part, like the
  infiltration of the water quality chapter, and the particulate part attached to the suspended sediment stays in the plot
  water (developer.md §127.20).
- **Concentration of the ponding before the rain**: `pd_wq_c0` (mg/L; default 0). In A it is the concentration of the
  initial water of the tanks, in B the concentration of the water added to the plot cells (filled up to `pd_h0`). The
  concentration of the initial surface water is `wq_c0` of water quality.

### Combination with landform change (fn_geomorph)

When combined with [landform change](geomorph.md) (`fn_geomorph`), the paddy fields affect the sediment as follows.

- **Raindrop erosion**: the rain on paddy fields falls into the tanks (the ponded water on the fields), so erosion by
  raindrops (the raindrop term of `f_wash`, `f_splash`) is computed without the paddy part (the erosion rate is multiplied
  by "1 − area fraction"; ponded water nearly stops erosion by raindrop splash[^bako2016]). The paddy part is excluded even
  when a tank is empty (ponding depth 0) (an original simplification).
- **Suspended sediment in the two-way mode**: when the two-way mode is combined with suspended sediment (`f_suspend`), the
  suspended sediment of the water entering the paddy tanks from the surface (backflow through the outlets, filling over
  the levees) is deposited on the field surface (the bed) of the cell (with the same conversion as the settling of
  suspended sediment; an original simplification). The deposited amount is the sed column of `paddy.csv`. Flood sediment
  remaining in paddy fields has been reported in the field[^manh2014]. With two-phase partitioning of water quality
  (`wq_kd`) as well, the particulate substance attached to that sediment is dropped on the field surface together with it
  (see [Combination with water quality](#combination-with-water-quality-fn_wq) above).
- **Bed load in B**: when combined with resolved plots (B), bed load does not cross the edges of the levees and outlets
  (the same treatment as the virtual walls of river banks; the flow over the levees carries suspended sediment).

### Time step

The tanks are explicit and use the same step $`\Delta t`$ as the shallow water flow. The outlet discharge changes
over the time it takes the ponding depth to change by a few cm (minutes to hours), which is much longer than the
step of the shallow water flow (seconds), so it does not limit the step. The water moved in one step is capped
by the storage above the level at which the outlet starts to drain and by the amount that fills half the
difference of the levels to the downstream (to prevent overshoot of the explicit scheme). In the two-way mode too,
storage and conveyance change in the same proportion, so the speed of gravity waves does not change and the time step
is not limited further. B uses the step of the shallow water flow itself; on a 5 m grid with gravity waves at depths of
0.3–1 m, about 0.5–1 s is a guide. Like the overflow of river banks, the levee overflow and the outlet discharge are
capped at the amount that just removes the difference of the levels of the two sides in one step (to prevent overshoot).
The amount passing over submerged levees is set by this cap and depends on the time step
([Channels explained](channel_models.md) §1).

## Output and checks

| Output | Contents |
|---|---|
| `Hpn0001…`, `Hpd0001…` | ponding depth (m, above the field surface) of the paddy fields with normal outlets and of the paddy-field dams. Written automatically in A, only in runs that have paddy fields of that class (not written in B). 0 in cells without paddy fields |
| `paddy.csv` (every `dt_record`) | time series of the water balance, storage and ponding depth of the paddy fields; the columns are in the table below |
| `H` | surface water depth. In A, on paddy cells of the two-way mode it is measured from the field surface: the depth on the non-paddy area while the level is below the levee crest, and the inundation depth over the whole cell above it. In B it is the ponding depth of the plots itself |
| S (S_surf) in the Log | in A, the surface water plus the storage of the paddy tanks (domain mean, m); in B, the surface water with no tanks added |
| mass_paddy_g and out_paddy_perc_g in `wq.csv` | current mass of the pools of the tanks of A (g; 0 for B, whose plot water is counted in the surface `mass_surface_g`), accumulated substance that left the system with the decrease in depth (g). Only in runs with fn_paddy, 2 columns added after the basic columns (in runs that specify the solubility `wq_csat` or the concentration of water entering from the sea `wq_sea_conc`, those columns follow them) |

**Columns of paddy.csv** (accumulated values start at the beginning of the run, or at the restart when restarted)

| Column | Meaning in A | Meaning in B | When it appears |
|---|---|---|---|
| time(s) | time | same as A | always |
| area1, area2 (m²) | paddy area of each class | plot area of each class | always |
| rain (m³) | accumulated rain on the paddy fields | accumulated rain on the plot cells | always |
| outflow (m³) | accumulated outlet flow | accumulated outflow through the outlets | always |
| spill (m³) | accumulated levee overflow | accumulated outflow over the levees | always |
| perc (m³) | accumulated decrease in depth | same as A | always |
| store1, store2 (m³) | storage of the tanks of each class | water of the plots of each class | always |
| residual (m³) | residual of the water balance: change of storage − (rain + inflow + levee_in + catch − outflow − spill − perc) | same as A (no catch) | always |
| qsurf (m³/s) | net rate moved to the surface in the last step (can be negative in the two-way mode) | net outflow rate in the last step | always |
| h1, h2 (mm) | mean ponding depth of each class | mean water depth of each class | always |
| full1, full2 (-) | share of the paddy area filled to the levee height | share of the area of the cells whose depth is at or above the levee height | always |
| inflow (m³) | accumulated inflow into the paddy fields through the outlets | accumulated inflow through the outlets | always (0 in the one-way mode of A) |
| levee_in (m³) | accumulated inflow over the levees | same as A | always (0 in the one-way mode of A) |
| c1, c2 (mg/L) | mean concentration of the paddy water of each class (total mass / total water; the tank water) | same as A (the water of the plot cells) | with water quality (`fn_wq`) |
| sed (m³) | accumulated deposit on the field surface of the suspended sediment of the water that entered the tanks from the surface (volume of solids) | — | two-way mode of A with suspended sediment (`f_suspend`) |
| catch (m³) | accumulated rain of the catchment that entered the tanks (rain is the rain on the paddy fields) | — | when the catchment fraction (`fn_pd_catch`) is given |
| cdep (g) | accumulated particulate part of the substance of the water entering the tanks that was dropped on the field surface: the particulate amount caught by the paddy fields | — | two-way mode of A with suspended sediment and two-phase partitioning of water quality (`wq_kd`) |

The conditional columns are added after the basic columns in the order of the table (c1 and c2, sed, catch, cdep). In B,
flows through outlets and over levees between plots (drainage from plot to plot) are counted both as the outflow of the
plot they leave and as the inflow of the plot they enter.

The ponding depths of the paddy tanks are saved with the state (`f_state_save`) in the private file `paddy.dat` and
carried over on restart ([interruption and restart](restart.md)). With water quality, the pools of the tanks are saved
as well. The `paddy.dat` of B holds only a header (the mark of the representation). Restarts that cannot be made are listed
in [Combinations that cannot be used](#combinations-that-cannot-be-used).

**Reading the water quality balance**: add `mass_paddy_g` to the mass of the whole system in `wq.csv` and
`out_paddy_perc_g` to the removals out of the system, and the balance of "Tips for reading and checking" in the
[water quality](wq.md) chapter closes. The decay in the pools of the tanks is in `decay_g`, and the settling in
`settle_g`. The particulate part dropped on the field surface by two-phase partitioning (cdep in `paddy.csv`) is also in
`settle_g`. Transfers between the surface and the tanks are internal and have no columns.

**Reading the effect of paddy-field dams**: compare two runs that differ only in the adoption ratio, by the peaks
and timing of the discharge on the flux lines of the channels and drains and by the depth and extent of the
inundation. Periods with `full2` (share of the paddy-field dams that are full) close to 1 are periods in which
the storage of the paddy-field dams is used up and their effect is gone. The difference between `h2` and the
levee height is the remaining free storage.

## Scope and restrictions

### What cannot be represented

These are out of scope by design.

- Breaching, leakage or collapse of levees, and clogging or removal of the control plates (given only as scenarios
  by changing the device type and the adoption ratio).
- Growth of the rice and judgement of submergence damage (up to giving the ponding depth and its duration),
  irrigation intake and distribution, and changes of water management in time such as mid-season drainage (the
  devices do not change during a run).
- Variation between plots (A): all paddy fields of the same class in the same cell have the same ponding depth.
  Variation of field surface or levee heights is not represented.
- Evapotranspiration from the tanks (even with `fn_evap`, nothing is taken from the paddy tanks; the amount is small
  over the time of a flood).
- The water of the decrease in depth leaves the system and does not enter the groundwater (`fn_gwflow`).

### Limits of accuracy

Points to keep in mind when reading the results.

- **Size of the effect in a basin**:
  - The reduction of river peaks in a basin becomes smaller in proportion to the paddy area fraction and the adoption
    ratio. Little effect has been reported for large rivers with a paddy area fraction below 20 %[^saha2023].
  - When the paddy-field dams become full in a long rain the effect disappears; tests of commercial devices reported
    almost no effect for rain above 450 mm in 3 days[^minakawa2022]. In a basin, the effect has been reported to be
    largest for a rain of 268 mm/d (about once in 120 years) and to become smaller for stronger rain as more paddy fields
    overflow their levees[^miyazu2020].
- **Relation to the estimation formula of the guide**: the guide estimates the peak cut of a basin as "paddy area
  fraction × peak cut of a plot × 0.6"[^maff2026]. Solving a synthetic sloping basin where backwater hardly occurs
  (100 km²; no infiltration on the hillslopes) with representation A in the one-way mode gave the following (example
  [paddy_basin](../../../examples/paddy_basin/en/README.md)).
  - This product form was close to the model for paddy area fractions of 20 % or less (within 2.3 points) and came out
    small for 40 % or more. For basins with more paddies, the original ratio form, which keeps the
    denominator[^yoshikawa2022], comes closer (within 3 points for 40–60 %).
  - The coefficient 0.6 is a value at the basin peak that a calculation for a single plot does not determine; it was
    0.37–0.60 in this basin.
  - Estimating the peak cut of a plot from the ratio of the plot peaks underestimates the effect in large rain when the
    plots with paddy-field dams fill up after the peak at the point of evaluation.
- **Reading inundation and backwater in the one-way mode**:
  - In cells where river or inland flood water (overtopping or breaching of rivers, overflow of drains) reaches the paddy
    fields, the surface water does not enter the tanks and the tank water does not merge with the flood. In cells flooded
    above the levee crest, the flood level is underestimated by up to "area fraction × ponding depth of the tank" (for an
    area fraction of 0.8, 0.16 m with a ponding depth of 0.2 m, and 0.24 m when the fields are full to a levee height of
    0.3 m). `Hpn` and `Hpd` keep the ponding depth stored from rain alone (smaller than the actual ponding of the flooded
    fields).
  - Below the levee crest, the surface water spreads over the whole cell, so the inundation depth comes out smaller than
    the actual depth outside the paddy fields (roads, drains, settlements) (the same limit as a coarse-grid run without
    paddy fields).
  - Field studies reported that the main cause of overflow is backflow and poor drainage due to the rising water level
    of the drains. In a computation of Kameda-gō, Niigata (41 % paddy), over 90 % of the overflowing paddy fields were
    caused by high water levels in the drains, and at 200 mm/d of rain 89 % of the overflow was backflow from the
    drains[^sato2021]. The one-way mode restricts the outflow by the downstream water level but does not represent
    backflow, so it underestimates overflow in low-lying land with strong backwater.
  - Use the two-way mode (`f_pd_exchange = 1`) to assess floods that reach the paddy fields and for low-lying land with
    strong backwater. The two-way mode represents backflow through the outlets and inflow over the levees.
- **Two-way mode**:
  - Inflow over the levees is treated as instantaneous, without an overflow length. A rough estimate gives 4–12 minutes to
    fill a 100 m cell (80 % paddy) with an overflow depth of 5–10 cm, shorter than the time scale of a flood, but for
    shallow overflow lasting long the paddy fields fill too early.
  - Below the levee crest, water flows only on the non-paddy area (the layout of drains and roads between the plots is
    not represented).
  - Suspended sediment and substances carried into the paddy fields by the flood are handled when combined with landform
    change and water quality ([Combination with landform change](#combination-with-landform-change-fn_geomorph),
    [Combination with water quality](#combination-with-water-quality-fn_wq)).
- **Coarse grids (A)**:
  - The water from an outlet comes out on the surface of its own cell and flows with the shallow water flow. Coarse grids
    do not resolve the drains, so the time from the paddy fields to the channels depends on the surface roughness. With
    the large roughness meant for hillslopes, the outflow from the paddy fields is delayed too much.
  - Without the catchment fraction `fn_pd_catch`, a tank receives only the rain on the paddy part of the cell. Rain that
    falls on farm roads and upland higher than the plots and flows into the paddy fields over the levees becomes surface
    water, and in districts with much of such rain the water sent to the drains is overestimated and the effect of
    paddy-field dams underestimated (result 2 of the example [paddy_dam](../../../examples/paddy_dam/en/README.md)).
  - The value of the catchment fraction depends on how it is traced in preprocessing (the example uses a simple equal
    division among the lower neighbours and does not solve shallow water flow). The rain of the catchment enters the
    paddy fields of the surrounding 3 × 3 cells in proportion to their area without travel time (the shape of the plots is
    not represented).
  - The receiving paddy fields are taken to be "within one cell", so on grids much coarser than the plots the rain is
    shared with paddy fields farther away than in reality, and on grids finer than the plots only with part of a plot (the
    total water entering the paddy fields does not change either way).
  - A catchment on cells without paddy fields cannot be represented, even when it drains into the paddy fields of the
    surrounding cells (c > 0 only on cells with a > 0).
  - Where a decision is near a threshold, such as whether a settlement floods, a difference of a few percent in the area
    fraction or the catchment fraction changes the result.
- **Discharge coefficients of devices**: they vary from 0.40 to 0.88 with the product and the
  installation[^yoshikawa2009][^minakawa2022]. The default 0.6 is the value of the calculation program of the guide and
  is a starting point for calibration.

### Limits of resolved plots (B)

- The crest of a levee is "field surface + levee height", and the levee height is the same for all plots (`pd_hlev`). The
  crests are set from the initial terrain and do not change during the run. The actual variation of the levee heights
  and overflow from low points depend on the accuracy of the terrain, like the field surface.
- An outlet is one edge of the outlet cell and passes only the discharge of the device law (the width of the edge has
  nothing to do with the width of the device). The levee overflow occurs over the whole length of the levee. Where levees do
  not run along the grid axes, the length of the overflow is up to 8 % longer than it really is
  ([Channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges)).
- In the cells next to a levee, inside and outside the plots alike, the flow along the levee comes out slower. In a trial of
  uniform flow 1 m deep, the discharge was 0.72 to 0.75 times the uniform value in the rows next to the levees and 0.80 to 0.91
  times in the rows after them ([passage-width adjustment](passage_width.md#7-limits-and-known-biases-of-the-adjustment) §7).
  Where water only collects in the plots and drains away, the velocities are small and so is the effect; it matters where flood
  water flows through the plots or between the levees of the plots and a river levee.
- The drains and roads outside the plots are solved at the width of the grid. A small drain narrower than a cell, drawn on
  the grid as it is, flows as a channel as wide as the grid, and its storage and conveyance come out too large.
  - In the example [paddy_dam](../../../examples/paddy_dam/en/README.md), solving small drains 1–2 m wide as cells 10 m
    wide gave a smaller maximum inundation depth of the settlement with normal outlets (0.51 m against 0.57 m with the
    actual width of 1.5 m) and an inundation starting about 40 minutes later (supplement to result 1).
  - Small drains can be given their actual width as channel cells with a subgrid width (without a river bank). A channel
    cell then has no land surface for the rest of the cell (the strip of levees and farm roads disappears, and rain
    falling on it goes straight into the drain; [Channels](channel.md#subgrid-channel-width)), and its friction follows
    the wide-channel approximation set by the depth (a drain 1.5 m wide with a depth of 0.5 m conveys about 40 % more
    than with the hydraulic radius).
- The evapotranspiration of the plot water is treated as part of the decrease in depth and is not computed separately (B
  cannot be combined with evapotranspiration or groundwater; see
  [Combinations that cannot be used](#combinations-that-cannot-be-used) below).

### Limits of the combination with water quality

These limits come from the treatment in [Combination with water quality](#combination-with-water-quality-fn_wq) above.

- The tanks of A are fully mixed, and the exchange of the substance with the soil of the field surface and the rice
  plants (adsorption, release, resuspension) is not represented. High concentrations after puddling or fertilizing are
  given only as the concentration of the ponding before the rain, `pd_wq_c0`.
- Being fully mixed, A does not represent the concentrated water that leaves a plot first or the flushing by water passing
  through the plots. In result 3 of the example [paddy_dam](../../../examples/paddy_dam/en/README.md), compared with the
  computation resolving the plots, it pumped out less substance (11–17 points less by 48 h) and gave a lower (40–60 %)
  and later concentration peak. When concentrations or loads are evaluated, solve a representative part with
  representation B and compare.
- The substance that settles in the tanks of A (`wq_vs`) and the particulate part dropped on the field surface in the
  two-way mode (`wq_kd`) stay in the soil of the field surface: they are removed from the pools and do not go into the
  surface accumulation pool (`f_wq_settle = 1`); washing them off the field surface again by later floods is not
  represented.
- The particulate part of two-phase partitioning (`wq_kd`) is dropped at once together with the suspended sediment when it
  enters a tank (no time for settling). The tanks hold only the dissolved part, and the tanks of the one-way mode receive
  only the substance of the rain (dissolved). The plot water of B is surface water, so the particulate part settles with
  the suspended sediment as in the water quality chapter, and the decrease in depth takes out only the dissolved part.
- Thin water of depth `dd` or less holds no suspended sediment (landform change deposits it on the bed), so the substance
  of the thin water when a plot starts to get wet is treated as dissolved and moves as dissolved with the decrease in
  depth and the inflow into the tanks (the same treatment as the infiltration of the water quality chapter).
- In the one-way mode of A, floods do not enter the paddy fields, so the substance of the flood does not enter the tanks
  either (use the two-way mode).
- The substance of the rain on the paddy fields enters the tanks after the water of the step has been moved. The
  concentration of the outlet flow of that step comes out lower by the share of the rain water (an error of the time
  splitting of one step).
- When an initial water depth and the initial concentration of water quality `wq_c0` are given to paddy cells of the
  two-way mode, the initial mass of water quality is set as `wq_c0` × depth (a rectangular conversion). Below the levee
  crest the water is only on the non-paddy area, so the initial surface concentration becomes `wq_c0` divided by
  1 − a/gv (a known simplification of the initial concentration of water quality).
- No evapotranspiration is taken from the tanks (see [What cannot be represented](#what-cannot-be-represented) above), so
  concentration by evaporation is not represented.
- Maps of the tank concentrations are not written (only the class means c1 and c2 in `paddy.csv`; the concentration map
  `C` is of the surface water).

### Limits of the combination with landform change

These limits come from the treatment in [Combination with landform change](#combination-with-landform-change-fn_geomorph)
above.

- The tanks carry no sediment and the water from the outlets is clear (turbid water such as the drainage after puddling
  is not represented).
- All suspended sediment entering a tank settles at once (no time for settling), and the bed of the whole cell rises (the
  paddy part and the rest are not distinguished).
- Erosion by flow (the sheet erosion term of `f_wash`, entrainment of suspended sediment, bed load) is computed over the
  whole cell, so the soil of the paddy part is also eroded by the surface flow.
- In B too, hillslope creep, avalanching at the angle of repose and slope failure do not see the levees (soil moves across
  the plot boundaries).
- The rain amount for dissolution (`f_dissol`) is not changed (the settings driven by the rain amount count the rain on
  the paddy part, and the settings driven by the infiltration do not count the percolation of paddy fields).

### Combinations that cannot be used

All of these stop the run at start-up.

- **Overall**: only the ENC grid system (`f_gridsystem = 0`). It cannot be combined with nesting (multiple grids) or the
  two-layer fresh and salt water (`fn_salt`).
- **Where paddy cells can be**: paddy cells (in A, area fraction > 0; in B, plot cells) cannot be on sea, channel
  (`fn_rw`), water level boundary, inflow boundary, source or structure cells, nor on zone cells of [VZ](vz.md) or of the
  [storage function method](sfm.md). The area fraction of A cannot exceed the void ratio of buildings `fn_gv` (paddy
  fields and buildings are different parts of the same cell).
- **Two-way mode of A**: it cannot be combined with the feedback of building destruction on the void ratio
  (`fn_bldgdebris`), debris flows (`f_debris`) or the non-hydrostatic correction (`f_nonhydrostatic = 1`). Paddy cells
  cannot be pond cells (`fn_rscap`), and the non-paddy share 1 − a/gv must be at least 0.01 (a place for the water from
  the outlets). A run that uses suspended sediment (`f_suspend`) cannot be combined with mixed grain sizes (`f_bedmix`)
  (the grain-size composition of the deposit on the field surface is not handled).
- **Catchment fraction (`fn_pd_catch`)**: it cannot be combined with resolved plots (B) or with the raindrop erosion of
  landform change (the rain term of `f_wash`, `f_splash`) (for raindrop erosion, this avoids detached soil staying on the
  surface while the water that carries it goes into the tanks).
- **B**: it cannot be combined with evapotranspiration (`fn_evap`) or groundwater (`fn_gwflow`) (the decrease in depth is
  an amount that includes infiltration and evapotranspiration, so the same water would be taken twice). It cannot be
  combined with the non-hydrostatic correction (`f_nonhydrostatic = 1`) or debris flows (`f_debris` of `fn_geomorph`)
  either. Plot cells cannot be on the outermost rows and columns of the grid, next to sea cells or seaside cells
  (`fn_seaside`), nor on pond cells (`fn_rscap`). Plot numbers are integers from 0 to 16 777 215.
- **Restart**: a restart whose grid, presence of each class of paddy fields, representation (A or B), `f_pd_exchange`,
  use of water quality or use of suspended sediment in the two-way mode differs from the saved state cannot be made, nor
  a restart that disables B.

## Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

**&list_paddy** (the index of the device arrays is the class: 1 = normal outlets, 2 = paddy-field dams)

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| f_paddy | 1 | 0 disables it temporarily | **Option** |
| fn_pd_frac | — | map of the paddy area fraction (share of the cell area, 0–1) | **Given** one of this and `pd_frac` is required |
| pd_frac | — | uniform value of the paddy area fraction | **Given** |
| fn_pd_adopt | — | map of the adoption ratio (share of the paddy area made into paddy-field dams, 0–1) | **Given** |
| pd_adopt | 0 | uniform value of the adoption ratio | **Given** 0 = no adoption |
| fn_pd_catch | — | map of the catchment fraction (share of the cell area whose rain flows into the paddy fields; the rain is shared among the paddy fields of the surrounding 3 × 3 cells; A only) | **Given** default 0 (traced from the terrain in preprocessing; [Catchment fraction](#catchment-fraction-fn_pd_catch) above) |
| pd_aplot | 3000 m² | representative plot area (paddy area per outlet; A only) | **Literature** standard plot of 30 a[^maff2026][^maffplan] |
| pd_hlev | 0.30 m | levee height (above the field surface) | **Literature** levees of about 30 cm in the guide[^maff2026][^maffplan] |
| pd_h0 | level at which the outlet starts to drain | ponding depth before the run (above the field surface; same value for both classes; in B the plot cells are filled to this depth) | **Given** the default is normal ponding (height of the water-level board) |
| pd_perc_mmd | 5 mm/d | decrease in depth (leaves the system) | **Literature** default of the calculation program of the guide[^maff2026] |
| pd_wq_c0 | 0 mg/L | concentration of the substance in the ponding before the rain (only with water quality `fn_wq`; A: initial water of the tanks, B: water added to the plot cells) | **Given** |
| f_pd_exchange | 0 | exchange of water between the surface and the paddy fields (0: one-way = rain only, 1: two-way = flood water also enters the paddy fields through the outlets and over the levees; A only) | **Method** the two-way mode is an original construction (docs/paddy_plan.md §13, developer.md §127.6) |
| fn_pd_plot | — | map of plot numbers (representation B; 0 = not a paddy field, integers 1–16 777 215) | **Given** giving it selects B (exclusive with the area fraction) |
| fn_pd_outlet | — | map of the directions of the outlets (B; 1–8 on the outlet cells, 0 elsewhere) | **Given** default: no outlets |
| fn_pd_class | all 1 | map of the classes of the outlets (B; on the plot cells 1 = normal, 2 = paddy-field dam; the same within a plot) | **Given** |
| pd_dev_type(c) | 0 / 1 | device type (0: water-level board only, 1: separated type, 2: integrated type) | **Option** class 1 = normal outlet, 2 = separated type[^maff2026] |
| pd_board_h(c) | 0.03 m | crest height of the water-level board (above the field surface) | **Literature** default of the calculation program[^maff2026][^minakawa2022] |
| pd_board_w(c) | 0.30 m | width of the water-level board (weir width) | **Literature** example of the guide[^maff2026] |
| pd_open_type(c) | 1 | shape of the hole (1: circle, 2: rectangle, 3: triangle) | **Option** |
| pd_open_d(c) | 0.05 m | diameter of a circular hole | **Literature** example of the guide and φ50 in Niigata[^maff2026][^yoshikawa2009] |
| pd_open_b(c), pd_open_e(c) | — | width and height of a rectangular hole | **Given** required for a rectangular hole (`pd_open_type` = 2) |
| pd_open_ang(c) | 60° | angle of a triangular notch | **Literature** example of the integrated type in the guide[^maff2026] |
| pd_open_z(c) | 0 m | height of the bottom of the hole (vertex for a triangle) above the field surface | **Given** |
| pd_plate_h(c) | none | crest height of the outflow control plate (overflow of type 1; none = no overflow) | **Given** |
| pd_plate_w(c) | width of the water-level board | width of the overflow of the outflow control plate | **Given** |
| pd_cw(c) | 0.6 | discharge coefficient C of weirs | **Literature** default of the calculation program[^maff2026] |
| pd_co(c) | 0.6 | discharge coefficient C of holes | **Literature** default of the calculation program[^maff2026]; 0.62–0.88 in experiments and fields[^yoshikawa2009][^yoshikawa2010][^miyazu2012] |

**Hints for revising the defaults**

- **Devices**: give the type and dimensions of the devices used in the district. The guide gives the separated type with
  φ50 and the integrated type with a 60° notch as examples, and lists examples from other districts such as holes of φ30–60 mm
  (matched to the plot area) and a gate-shaped notch of 12 cm × 5 cm[^maff2026].
- **Plot area**: in districts with large plots (such as 1 ha), increase `pd_aplot`. With the same hole, a larger plot
  gives a smaller outflow rate per unit paddy area.
- **Ponding before the rain**: the results change much with the water management at the time of the flood (empty for
  mid-season drainage, normal ponding, full from an earlier rain). It is safer to run several states and show the range.

## Verification and examples

| Case | Contents | Key points |
|---|---|---|
| [test/paddy](../../../test/paddy/en/README.md) | drainage, equilibrium, overflow, maps, save → restore of a plot, two-way mode, resolved plots (B), combination with water quality and sediment, catchment fraction | compares the device laws with exact solutions (weir, triangular notch) and independently solved reference solutions (holes, separated type), and checks that water is conserved in the one-way and two-way modes of A and in B. Also checks the balances of the combinations with water quality, sediment and the catchment fraction, and bit-identical results for np = 1, 2, 4 (numbers in the README) |
| [examples/paddy_dam](../../../examples/paddy_dam/en/README.md) | heavy rain on a lowland drainage district that can drain only through a pumping station (inland flooding) | solves the same district with representation A (Δx = 30 m; one-way, two-way, catchment fraction) and representation B (Δx = 10 m), and compares the inundation of a settlement with normal outlets and with paddy-field dams (all, the upstream half, the downstream half). Also compares where the substance dissolved in the ponding before the rain goes in the two representations |
| [examples/paddy_basin](../../../examples/paddy_basin/en/README.md) | heavy rain on a sloping basin where backwater hardly occurs (100 km²) | with representation A in the one-way mode (Δx = 200 m), compares the peak cut at the outlet for paddy area fractions of 10–60 % and total rain of 150–350 mm with the estimation formula of the guide (product form) and the original ratio form (Yoshikawa 2022). Also checks that an adoption ratio of 50 % gives almost half |

## References

[^maff2026]: Ministry of Agriculture, Forestry and Fisheries (MAFF), Rural Development Bureau (2026): Guide to "paddy-field dams" (revised edition) and its reference material (description of the simple paddy runoff calculation program). https://www.maff.go.jp/j/nousin/mizu/kurasi_agwater/attach/pdf/ryuuiki_tisui-207.pdf (first edition April 2022). In Japanese.
[^maffplan]: MAFF: Planning and design standards for land improvement projects, Planning "farmland consolidation (paddy fields)". In Japanese.
[^yoshikawa2009]: Yoshikawa, Nagao and Misawa (2009): Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering, 77(3), 263–271. doi:10.11408/jsidre.77.263 (in Japanese)
[^yoshikawa2010]: Yoshikawa, Koide and Misawa (2010): same journal, 78(4), 273–279. doi:10.11408/jsidre.78.273 (in Japanese)
[^yoshikawa2022]: Yoshikawa (2022): Kankyo Gijutsu, 51(4), 195–199. doi:10.5956/jriet.51.4_195 (in Japanese; a simple method for the peak cut of a basin by paddy-field dams)
[^miyazu2012]: Miyazu et al. (2012): same journal, 80(6), 479–488. doi:10.11408/jsidre.80.479 (in Japanese)
[^miyazu2020]: Miyazu et al. (2020): Journal of JSCE, Ser. B1 (Hydraulic Engineering), 76(2), I_805–I_810. doi:10.2208/jscejhe.76.2_I_805 (in Japanese; conditions under which the effect of paddy-field dams becomes smaller, in a basin in Tochigi)
[^sato2021]: Sato et al. (2021): Journal of JSCE, Ser. B1 (Hydraulic Engineering), 77(2), I_439–I_444. doi:10.2208/jscejhe.77.2_I_439 (in Japanese; causes of the overflow of paddy fields in Kameda-gō)
[^minakawa2022]: Minakawa and Miyazu (2022): Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering, 90(1), I_157–I_165. doi:10.11408/jsidre.90.I_157 (in Japanese)
[^nihei2024]: Nihei et al. (2024): *Water*, 16(2), 255. doi:10.3390/w16020255
[^saha2023]: Saha et al. (2023): *Sustainability*, 15(8), 6604. doi:10.3390/su15086604
[^bako2016]: Nouhou Bako et al. (2016): *Earth Surface Processes and Landforms*, 41, 1199–1210. doi:10.1002/esp.3894 (water depth and the transport of soil by raindrop splash)
[^tebakari2023]: Tebakari et al. (2023): Proceedings of the Annual Conference of the Japan Society of Hydrology and Water Resources, 36, 170. doi:10.11520/jshwr.36.0_170 (in Japanese; resolution of DEMs and the error of the storage of paddy plots)
[^manh2014]: Manh et al. (2014): *Hydrology and Earth System Sciences*, 18, 3033–3053. doi:10.5194/hess-18-3033-2014 (deposition of flood sediment in diked paddy compartments)
