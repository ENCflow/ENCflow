# Choosing the diagonal share d -- criteria for distributing the eight-direction passage widths, and the choice for each process (supplement)

> English mirror of docs/users_guide/diagratio.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md) | [ENC grid and time integration](encgrid.md) | [Passage-width adjustment](passage_width.md) | [Numerical diffusion by diagonal-edge fluxes](diagonal_diffusion.md)

ENCflow exchanges water, sediment, groundwater and other quantities between a cell
and its eight neighbours. The share $`d`$ by which the middle $`(1 - d)`$ of each cell
face goes to the axis edge and the two ends of $`d/2`$ each are lent to the diagonal
edges that turn the corner appears not only as `p_diagratio` of the shallow water flow
but also as separate parameters of several processes. This page summarises what $`d`$
changes, which $`d`$ is best for each criterion, and which value each process uses
(and the recommended values).

**Contents**

1. [Summary](#1-summary)
2. [What d changes -- the best value for each criterion](#2-what-d-changes----the-best-value-for-each-criterion)
3. [d for each process](#3-d-for-each-process)
4. [How to use](#4-how-to-use)
5. [What it cannot do, and the limits of accuracy](#5-what-it-cannot-do-and-the-limits-of-accuracy)
6. [Verification and where the records are](#6-verification-and-where-the-records-are)

![The diagonal share d and the virtual octagon](../../figs/diagratio_octagon_en.svg)

*The diagonal share d and the virtual octagon. The ENC grid regards the cell (dashed square) as a virtual octagon with its corners cut off and takes the lengths of its sides as the passage widths[^tada26]. An axis side (blue) is the middle $`(1 - d)\Delta`$ of a cell side; a diagonal side (orange) is a cut corner of length $`(d/2)\sqrt2\,\Delta`$, whose projections on the x and y axes are the end parts $`(d/2)\Delta`$ of the cell sides. The larger d is, the deeper the corners are cut: from the square of $`d = 0`$ (four-neighbour grid), through the regular octagon of $`d = 2/(2+\sqrt2)`$ (eight equal sides), to the square turned by 45° of $`d = 1`$ (diagonals only). The octagon is a virtual shape that sets the passage widths; the area of the cell (the storage) does not depend on d. The criteria for which each value is best are in the table of §1, and the value of each process in §3.*

$`d`$ is the basic split, the same in every cell. In the processes with reassignment
(the shallow water flow, the groundwater lateral flow and others), where some directions
are blocked, the part given to the blocked directions is handed back to the open
directions to correct the passage widths (for the shallow water flow,
[Passage-width adjustment](passage_width.md); for how $`d`$ and the reassignment relate,
[ENC grid and time integration](encgrid.md) §2).

<a id="summary"></a>

## 1. Summary

- $`d`$ changes only the behaviour at the scale of the grid. For wavelengths well above
  the grid spacing every $`d`$ solves the same equation (the coefficient of the Laplacian
  is exactly 1).
- What changes is (1) the direction bias of the conveyance of one-cell-wide channels
  and conduits, (2) the direction bias of the discretisation error of diffusion and
  waves (isotropy), (3) the time-step limit of explicit schemes, and (4) the direction
  dependence of the crosswind numerical diffusion of first-order upwind. The best $`d`$
  differs between the criteria, and no value satisfies them all (§2).

  | Criterion | Best d |
  |---|---|
  | Without reassignment, a one-cell-wide line feature (a conduit, or a channel whose physical width does not depend on direction) has the same conveyance along an axis and a diagonal | $`2/(2+\sqrt2) \approx 0.586`$ (the eight passage widths are equal) |
  | The conveyance without reassignment is proportional to the natural width (axis Δ, diagonal 0.707Δ) | 0.5 |
  | The leading term of the discretisation error of diffusion and waves is isotropic | 1/3 |
  | The time-step limit of explicit gravity waves is largest | 0.5 or more |
  | The crosswind numerical diffusion of first-order upwind is the most uniform over directions | $`\sqrt2 - 1 \approx 0.414`$ |

- Values by process (§3): the shallow water flow keeps 0.586 (it is in the range of the
  largest time step, and the reassignment rules and the verification use this value).
  The value was studied in detail only after many features had been built on it, and a
  comparison with 0.5 found that the benefits of changing the default do not justify the
  cost (§3.1).
  For processes that are pure diffusion (hillslope creep, the curvature of dry hillslope
  erosion, groundwater lateral flow) 1/3 is isotropic and recommended. The conduit layer,
  whose conduits follow the raster one cell wide, uses 0.586.
- The defaults rarely cause trouble. Change them when the direction bias of shapes close
  to the grid spacing (hills of a few cells, the drawdown cone of a well) matters (§4).

<a id="criteria"></a>

## 2. What d changes -- the best value for each criterion

![The diagonal share d and four properties](../../figs/diagratio_tradeoff_en.svg)

*The diagonal share d and four properties (computed from closed forms). The dotted lines are 1/3 (isotropic), 0.414 (uniform crosswind numerical diffusion), 0.5 (proportional to the natural widths) and 0.586 (equal sides; the default of the shallow water flow). (a) The ratio of the decay rates at 45° and 0° for the same wavenumber, minus 1 (diffusion; for gravity waves the ratio of the squared phase speeds), (b) the time-step limit of explicit schemes (four-neighbour grid = 1), (c) the conveyance of a one-cell-wide line feature without reassignment, diagonal over axis (solid: the flow for the same gradient, dashed: the ratio to the natural widths), (d) the largest and smallest crosswind numerical diffusion coefficient of first-order upwind over the flow directions.*

<a id="partition"></a>

### 2.1 Distribution of the passage widths

On square cells (grid spacing Δ) the passage width of an axis edge is $`(1 - d)\Delta`$ and that
of a diagonal edge is $`(d/2)\sqrt2\,\Delta`$, the side lengths of the octagon in the figure at the top
([ENC grid](encgrid.md) §2, [passage-width adjustment](passage_width.md) §2). The weights of a diffusive flux
(passage width / distance between centres) are $`(1 - d)`$ on the axes and $`d/2`$ on the
diagonals. For any $`d`$ the sum of the weights gives the coefficient 1 of the Laplacian,
so the behaviour at wavelengths well above the grid spacing does not depend on $`d`$.
$`d = 0`$ is the four-neighbour grid (the diagonal edges are not used).

<a id="conveyance"></a>

### 2.2 Conveyance of one-cell-wide line features

In a channel or a conduit one cell wide with both sides blocked, only the axis edges
carry the flow when it runs along an axis, and only the diagonal edges when it runs
diagonally (a row of cells joined at their corners). Without reassignment the ratio of
the flows for the same gradient, diagonal over axis, is $`(d/\sqrt2)/(1 - d)`$, which is 1
at $`d = 2/(2+\sqrt2)`$ (the solid line in panel (c)). This is the value at which all eight
passage widths are equal (the virtual octagon is regular), and the default of the shallow
water flow is this value, for which the original paper of ENC[^tada26] took equal sides
of the octagon. For line features whose physical width or capacity does not depend on
their direction (conduits, channels narrower than the cell), this criterion -- the raw
conveyance does not depend on direction -- applies.

The natural conveyance of a channel that fills its cells is instead proportional to the
width of the passage (the natural width: Δ on the axes, 0.707Δ on the diagonals). The
value that makes the conveyance proportional to it is $`d = 0.5`$ (the dashed line in
panel (c)). At 0.586 the diagonal is favoured by a factor of 1.41, and at 1/3 the axis by
a factor of 2.

The shallow water flow and groundwater lateral flow, however, **reassign** the blocked
diagonal shares to the open directions (`f_opening_dynamic` of the shallow water flow,
`f_gw_opening` of groundwater, the reassignment next to walls of hillslope creep), and a
one-cell-wide channel blocked on both sides returns to its natural width for any $`d`$
([passage-width adjustment](passage_width.md) §4). This criterion matters for processes
without reassignment (the conduit layer) and at places that are only partly blocked.

<a id="isotropy"></a>

### 2.3 Direction bias of the error (isotropy)

Both the diffusion term and the propagation of gravity waves are discretised by the
9-point Laplacian with these weights. The next term of the modified equation is
$`(\Delta^2/12)(f_{xxxx} + 6d\,f_{xxyy} + f_{yyyy})`$, which is proportional to
$`\nabla^4 f`$ and independent of direction when $`d = 1/3`$ (a stencil whose lowest-order
discretisation error is isotropic[^patra06]; that the partition rule of ENC gives
$`d = 1/3`$ is this guide's own derivation, developer.md §96, in Japanese). The ratio of the
decay rates at 45° and 0° for the same wavenumber (diffusion) is as follows; the direction
difference of the phase speed of gravity waves is about half of it.

| d | wavelength 16Δ | 8Δ | 4Δ |
|---|---:|---:|---:|
| 0 (four-neighbour 5-point) | +0.65 % | +2.62 % | +11.2 % |
| 1/3 | +0.00 % | +0.05 % | +0.89 % |
| 0.5 | −0.32 % | −1.23 % | −4.26 % |
| 0.586 | −0.48 % | −1.89 % | −6.91 % |

The bias with the grid direction has also been measured. On a hill with σ = 2Δ, the
difference between the cells towards an axis and towards a diagonal at the same distance
from the centre (r² = 50) is −1.92 % for the 5-point stencil and −0.03 % for 1/3 with hillslope
creep ([test/stencil9](../../../test/stencil9/en/README.md)), and +1.46 % for 0.586 (the same hill run
with d = 0.586; this run is not part of test/stencil9), −1.77 %,
+0.01 % and +1.42 % for a groundwater mound, and −1.1 to −0.6 %, 0.02 % or less, and +0.8 to
+0.5 % for the drawdown cone of a well (developer.md §98, in Japanese). 0.586 leaves 70–80 %
of the bias of the 5-point stencil, in the opposite direction.

The error of the phase speed of gravity waves itself (−2.6 % for a wavelength of 8Δ along a
grid axis, independent of $`d`$) is larger than the direction difference, so for waves
refining the grid helps more than changing $`d`$.

<a id="timestep"></a>

### 2.4 Time step of explicit schemes

The time-step limit that keeps an explicit diffusion scheme positive is
$`\Delta^2/(D(4 - 2d))`$, which is 1.2 times (1/3) or 1.41 times (0.586) that of the
four-neighbour grid (0.25 Δ²/D). The limit for gravity waves is largest for $`d \ge 0.5`$
(1.41 times the four-neighbour grid) and 0.87 times that at 1/3 (panel (b)). Eight
neighbours double the number of edges per update, so the cost of diffusion relative to
the four-neighbour grid is 1.67 times at 1/3 and 1.41 times at 0.586.

<a id="crosswind"></a>

### 2.5 Crosswind numerical diffusion of first-order upwind

Transport by first-order upwind causes numerical diffusion across the flow
([numerical diffusion by diagonal-edge fluxes](diagonal_diffusion.md) §2.3). Weighting the
contributions of the family of axis edges and the family of diagonal edges by their
shares gives
$`D_\perp = [(1 - d)F(\varphi) + d\sqrt2\,F(\varphi - 45°)]\,u\Delta`$
($`F`$ is the coefficient of four-neighbour first-order upwind and $`\varphi`$ the flow
direction), which reproduces the table measured at $`d = 0.586`$. The largest and smallest
values over the flow directions are 0.146–0.312 (a factor of 2.1) at 0.586, 0.167–0.269
(1.6) at 1/3 and 0.207–0.271 (1.3) at 0.414 (panel (d)). All of them hold when the quantity is
carried by the discharges of the water as they are. With the default for surface scalars, the
link-wise MUSCL removes this leading term and the rearranged carrying discharge
([the same page, §3.5](diagonal_diffusion.md#scalar-flux)) reduces the part across the flow
further, so the effect on the results of the shallow water flow is small.

<a id="processes"></a>

## 3. d for each process

| Process | Parameter | Default | Recommended | Reason |
|---|---|---|---|---|
| Shallow water flow | `p_diagratio` | 0.586 | 0.586 (no need to change) | In the range of the largest gravity-wave time step. The reassignment rules and the verification of all tests and examples use this value. The advantage of 1/3 (isotropy of short waves) is smaller than the phase error itself. For the comparison with 0.5, see §3.1 |
| Distribution of bedload | `fluv_diagratio` | 0.586 | same as `p_diagratio` | Used for the distribution with `fluv_route = 0` and for the direction corrections of the default 1. It uses the reassignment table of the water as it is, so a value different from `p_diagratio` makes the splits disagree (with `fluv_route = 0`, the value 0 gives 2.41 times the bedload capacity in a one-cell-wide channel; [passage-width adjustment](passage_width.md) §7) |
| Bed sliding | `bs_diagratio` | 0.5858 | same as `p_diagratio` | The same "projected velocity × passage width" distribution as the ENC core. 0 is for comparison with analytical solutions |
| Hillslope creep | `creep_diagratio` | 1/3 | 1/3 | A pure diffusion process, so isotropy is the criterion. With reassignment next to walls. The earlier default is 0 (four-neighbour 5-point) |
| Curvature of dry hillslope erosion | `spl_diagratio` | 1/3 | 1/3 | The curvature is the local value of a Laplacian, so isotropy is the criterion. The earlier default is 0 (5-point) |
| Groundwater lateral flow (soil layer, layer 2) | `gw_diagratio` | 1/3 | 1/3 | A pure diffusion process (the measurements of §2.3). In exchange the time-step limit of the explicit scheme drops by 15 %, and the cap of the river-bed exchange (`f_gwbed`) drops by 8 % for a one-cell-wide channel. The earlier default is 0.586 |
| Saltwater zone of the two-layer fresh/salt model | `salt_diagratio` | 1/3 | same as `gw_diagratio` | It shares the passage widths with the soil lateral flow (a different value stops the run) |
| Conduit layer | `gwc_diagratio` | 0.586 | 0.586 | The capacity of a conduit following the raster one cell wide does not depend on its direction (§2.2). The conduit layer has no reassignment. Independent of the d of the lateral flow |
| Flow of glaciers and lava | `gl_diagratio`, `lv_diagratio` | 1/3 | 1/3 | Processes flowing in valleys, where both the conveyance and the isotropy matter. The blocked diagonal shares are reassigned according to the thickness of the flow, so d can be chosen for isotropy while the conveyance of valleys along a grid axis is kept (with 1/3 a diagonal valley one cell wide has the same conveyance too; [Lava flows](lavaflow.md), developer.md §99, in Japanese). The earlier default is 0 (four neighbours) |

<a id="default"></a>

### 3.1 Why the shallow water flow keeps the default 0.586 -- the history and a comparison with 0.5

**History.** The shallow-water default 0.586 is the value that makes the sides of the virtual
octagon equal in the original ENC paper[^tada26]. ENCflow implemented and tuned many features
on this value before it studied in detail the comparison by criterion in §2 (which $`d`$ is
best for which property). The reassignment rules for blocked openings
([passage-width adjustment](passage_width.md)), the bed-load and bed-slide distributions that
must use the same value (`fluv_diagratio`, `bs_diagratio`), the diagonal weight of the lateral
transfer in dissolution (fixed at 0.586 in the code), the weighting coefficient of the
advection term, the criteria and references of all tests, and the results of the examples were
all built and checked with 0.586.

If the value were chosen again by the criteria of §2 alone, 0.5 would have advantages too. Its
gravity-wave time-step limit is the same as that of 0.586, its direction bias for short waves
is about two thirds (the table in §2.3), the spread over directions of the crosswind numerical
diffusion of first-order upwind shrinks from 2.1 to 1.6 times (§2.5), and the conveyance
without reassignment is proportional to the natural width (§2.2). It loses the
direction-independent conveyance of one-cell-wide line features without reassignment, and part
of the diffusion time-step limit (from 1.41 to 1.33 times that of the four-neighbour grid).

**Comparison runs with 0.5.** The configurations of nine verification cases (a little over 100)
and a spreading water hump that shows the direction bias directly (the layout of
[test/wave](../../../test/wave/en/README.md) with the default settings) were run with the
default 0.586 and with 0.5. The 0.5 runs also set the paired `fluv_diagratio` and
`bs_diagratio` to 0.5; the other coefficients were left unchanged.

| What was checked | Quantity | 0.586 | 0.5 |
|---|---|---|---|
| Spreading water hump | Largest difference of the water level between 0° and 45° (after 8 s) | 4.5 cm | 3.9 cm |
| Same | RMS difference from a finely resolved axisymmetric solution (0°, 45°) | 0.70, 0.87 cm | 0.71, 0.87 cm |
| Water in a V-shaped channel ([test/vchannel](../../../test/vchannel/en/README.md)) | Spread over directions of discharge / exact solution | 0.020 | 0.014 |
| Mass flow in the V-shaped channel (Voellmy law) | Same | 0.077 | 0.080 |
| Same, without reassignment | Same (tolerance of the check 0.05) | 0.035 | 0.064 (fails) |
| One-cell-wide channel between dry banks, without reassignment ([test/uniflow](../../../test/uniflow/en/README.md)) | Depth / Manning normal depth | 1.30 | 1.23 |
| Same, with reassignment | Deviation from Manning normal flow | 0.0001 | 0.0001 |
| Diagonal sub-lattice mode ([test/sublattice](../../../test/sublattice/en/README.md)) | Decay time constant | 1116 s | 953 s |
| Longshore current of the wave field ([test/wfcurrent](../../../test/wfcurrent/en/README.md)) | Alongshore momentum balance (tolerance ±2 %) | 1.0020 | 1.0056 |
| [V-shaped catchment](../../../test/vshaped/en/README.md), [thin sheet flow on steep slopes](../../../test/slopefric/en/README.md), [dam break](../../../test/dambreak/en/README.md), [90° bends](../../../test/bendloss/en/README.md), [bedrock incision](../../../test/rockinc/en/README.md) | Quantities of each check | Pass | Pass, with small differences |

- With the default configuration (with reassignment), most quantities differ by less than
  1 %, and some improve while others get worse.
- The advantage of 0.5 appeared, but small, in the measures of direction bias. For the water
  hump the difference between 0° and 45° shrank, but the difference from the correct solution
  did not change (with the own settings of test/wave, the largest difference is 2.7 cm for
  both).
- The advantage of 0.586 (all eight passage widths equal) appeared in the runs without
  reassignment. With 0.5 the axis passage width is wider than the diagonal one, so the
  conveyance shortfall of a channel along a grid axis shrinks, but the spread over directions
  nearly doubles.
- At the same time step, $`d = 0`$ (four neighbours) became unstable (the difference of the
  time-step limits in §2.4).

**Decision.** Changing the default to 0.5 would mean rebuilding what has been built and checked
with 0.586: updating most of the test references (which a person checks by looking at the
results), checking again the tolerances of the self-checks and the coefficients, the numbers
of the examples and tutorials, the paired defaults and the value fixed in the code, the
numbers in this guide, and the reproducibility of users' existing runs. The advantages found
in the comparison are not large enough to justify this cost, and runs without reassignment get
worse. The shallow-water default therefore stays at 0.586. Had the detailed study come first,
0.5 might have been chosen; for ENCflow as it is now, the cost of changing the default
outweighs its benefits. The limits of the comparison are in §5, and the numbers for all cases
are in developer.md §98.1 (in Japanese).

<a id="usage"></a>

## 4. How to use

- Normally keep the defaults. The references of the tests, the results of the examples
  and existing calibrations depend on the default values.
- For hillslope creep and the curvature of dry hillslope erosion, the defaults
  `creep_diagratio` and `spl_diagratio` = 1/3 nearly remove the bias with the grid direction
  ([sediment transport and landform change](sediment.md) §2 and §6). To reproduce the
  5-point results of the earlier default, set them to 0.
- For the groundwater lateral flow, the default `gw_diagratio` = 1/3 makes shapes at the scale
  of the grid such as the drawdown cone of a well or a recharge mound isotropic too. To
  reproduce results with the earlier default 2/(2+√2), set 0.5857864, and in
  runs that use `salt_diagratio` give it the same value. The time-step limit of the explicit
  scheme is 15 % below that of 2/(2+√2) (the line `gwflow_lateral: dt limit` printed at
  initialisation).
- For glaciers and lava, the defaults `gl_diagratio` and `lv_diagratio` = 1/3 make flows
  down narrow valleys oblique to the grid independent of the valley orientation (with 0 on
  four neighbours, a diagonal valley one cell wide does not flow, and a band of three
  diagonal lines has 2/3 of the conveyance; the computation takes a little over 10 % longer
  than on four neighbours). To reproduce the four-neighbour results of the earlier default,
  set them to 0.
- Some values go in pairs: `fluv_diagratio` and `bs_diagratio` take the same value as
  `p_diagratio`, and `salt_diagratio` the same value as `gw_diagratio`. `gwc_diagratio` of
  the conduit layer is independent.
- About the only reason to change `p_diagratio` of the shallow water flow is a comparison
  with the four-neighbour grid (0) ([passage-width adjustment](passage_width.md) §8.1).

<a id="limits"></a>

## 5. What it cannot do, and the limits of accuracy

- What becomes isotropic at 1/3 is the leading error term of a linear diffusion operator
  with constant coefficients. Whether the same holds for nonlinear flows such as the flow
  law of glaciers or the yield stress of lava, and at fronts where the thickness goes to 0,
  has been checked only as far as the shape at rest of a dome and the sectors of the Halfar
  dome go (about the same as on four neighbours or slightly better; developer.md §99).
- The reassignment for glaciers and lava flows gives slightly too much conveyance at the
  edges of a band oblique to the grid (+6.5 % for a band of three lines, +4.0 % for five;
  from the same rule as the dynamic reassignment of surface water).
- What becomes isotropic is the direction of the error, not its size. On a well-resolved
  hill the 9-point stencil can give a larger error at the centre
  ([test/stencil9](../../../test/stencil9/en/README.md)).
- The crosswind numerical diffusion of §2.5 for values other than 0.586 is computed from the
  formula that reproduces the table measured at 0.586. The only measurement at another value
  is the first-order upwind lava temperature at $`d = 1/3`$ (0.167 at 0° and 0.238 at 45°,
  against 0.167 and 0.236 from the formula; [test/lava](../../../test/lava/en/README.md)
  configuration 10d); it has not been measured for surface scalars.
- Reassignment returns the conveyance to the natural width where both sides are blocked,
  but the conveyance at partly blocked places depends on $`d`$ and on how the blockage is
  measured ([passage-width adjustment](passage_width.md) §5).
- The comparison with 0.5 in §3.1 covers idealized verification cases and the water hump only;
  floods on real terrain were not compared. It changes only $`d`$ and keeps the coefficients
  checked with 0.586 (such as the weighting of the advection term), so it cannot tell the
  difference after retuning them for 0.5. The reference for the water hump is a finely
  resolved axisymmetric solution computed for this comparison.

<a id="records"></a>

## 6. Verification and where the records are

| Case or record | Content |
|---|---|
| [test/stencil9](../../../test/stencil9/en/README.md) | Isotropy of 9-point hillslope creep and curvature, reassignment next to walls (d = 0 and 1/3) |
| [test/conduit](../../../test/conduit/en/README.md) schematic experiment C | Changing the d of the soil lateral flow does not change the passage widths of the conduit layer |
| [test/salt](../../../test/salt/en/README.md) `Run_sea.sh` | A mismatch between `salt_diagratio` and `gw_diagratio` stops the run (run by hand, outside `Run.sh` and CI) |
| developer.md §96 (in Japanese) | Analysis of the isotropy of the 5-point and 9-point stencils (the derivation of d = 1/3), the implementation for hillslope creep and curvature |
| developer.md §98 (in Japanese) | Measurement of the isotropy of groundwater lateral flow, the passage widths shared by layers, why the conduit layer uses 0.586, the effect of d = 1/3 |
| developer.md §98.1 (in Japanese) | The comparison runs with a shallow-water default of 0.5 (the numbers for all cases, and how the reference for the water hump was computed), and the decision to keep 0.586 |
| [Numerical diffusion by diagonal-edge fluxes](diagonal_diffusion.md) | Direction dependence of the crosswind numerical diffusion (measured at d = 0.586) |
| [Passage-width adjustment](passage_width.md) | The reassignment rules and how the default of `f_opening_dynamic` came to be 3 |

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (The original paper of the ENC grid: eight-neighbourhood connected collocated grid and the split of passage widths.)
[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129 (stencils whose lowest-order discretisation error is isotropic; checked against the bibliographic record and abstract)
