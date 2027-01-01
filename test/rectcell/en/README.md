# test/rectcell — the momentum advection on cells that are not square

> English mirror of test/rectcell/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test computes flows on grids whose cells have different east-west and north-south sizes (Δx ≠ Δy), and compares them
with solutions. There are five flows. In three of them the velocity varies from place to place: a plane dam break, a circular
dam break, and the uniform flow of a river whose bed slopes across the channel. In the other two the flow is not aligned with
the axes of the grid: a uniform flow oblique to the grid, and a channel one cell wide with bends.

**On elongated cells the errors stay about the same as on square cells.** In the plane dam break, the error of the distance
travelled by the bore is −1.0 to +1.1 % on cells with an aspect ratio of 4, against +1.0 % on square cells. In the circular
dam break it is, depending on the direction, −3.2 to +0.3 % on cells with an aspect ratio of 4, against −4.6 to +0.9 % on
square cells. The discharge of the river is 0.995 to 0.996 times the Manning formula at each of the aspect ratios 1, 4 and 8.
The oblique uniform flow keeps its depth and velocity on cells with aspect ratios of 2 and 4. The depth at the upstream end of
the channel with bends agrees within 2 % with a computation without bend losses.

Cells that are not square need care in two places ([Theory](#theory)). One is the links that the momentum advection of a diagonal
edge reads, and their weights: wrong ones give errors that grow with the aspect ratio in flows whose velocity varies. The
other is that the passage width of a link depends on its direction: comparing discharges or widths as they are adds a resistance
that does not exist to an oblique uniform flow. This test guards against both.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Setup

![Setup: side view of the plane dam break, plan of the circular dam break, cross-section of the river, plan of the oblique uniform flow, two plans of the channel with bends](figs/setup.svg)

**Figure 1** Setup. (a) Plane dam break: the initial water surface (blue) and the solution of Stoker after 20 s (black).
(b) Circular dam break: the initial circle (dark blue) and the bore after 8 s (black circle). The dashed lines are the
directions, every 15°, along which the results are read. (c) Cross-section of the river. The depth varies linearly from 1 m at
the north bank to 3 m at the south bank. (d) Oblique uniform flow (cells of 4 m × 2 m, at 50°). (e)(f) Channel one cell wide
with bends. The orange dot is the cell where the discharge is given.

| Item | Plane dam break (`bore`) | Circular dam break (`ring`) | River (`wedge`) |
|---|---|---|---|
| Domain | 600 m × 24 m | 280 m × 280 m | 768 m × 116 m (the water surface is 100 m wide) |
| Initial depth | 10 m in the western half, 1 m in the eastern half | 10 m inside a circle of radius 60 m, 1 m outside | the uniform-flow depth (1 to 3 m) |
| Bed and roughness | flat, no friction | flat, no friction | slope 0.0005, n = 0.030 |
| Simulated time | 20 s | 8 s | 900 s |
| Boundaries | lateral Neumann on the north and south sides (`f_bc_n`, `f_bc_s` = 3), walls on the east and west sides | walls (the bore does not reach them) | fixed water level in the columns at both ends, walls along the banks |
| Cells (east-west × north-south) | 2 m × 2 m, 4 m × 2 m, 4 m × 1 m, 2 m × 4 m, 1 m × 4 m | 2 m × 2 m, 4 m × 1 m, 1 m × 4 m | 4 m × 4 m, 16 m × 4 m, 32 m × 4 m |
| Time step | 0.025 (s) times the short side (m) | same | 0.075 (s) times the short side (m) |

| Item | Oblique uniform flow (`uni`) | Channel one cell wide with bends (`bend`) |
|---|---|---|
| Domain | 48 m × 48 m | 25 × 21 cells. The channel has 31 cells: it goes 4 cells east, 4 south, 4 southeast, 4 south, 4 southeast and 10 east |
| Initial state | depth 1 m, velocity 1 m/s; the direction is 50° on 4 m × 2 m, 10°, 30° and 50° on 4 m × 1 m, and 60° on 1 m × 4 m (measured from east towards south) | the uniform-flow depth (0.3 to 0.8 m) |
| Bed and roughness | flat, no friction | slope 0.002 along the channel, n = 0.030; land 30 m high outside the channel |
| Simulated time | 20 s | 400 s (the flow becomes steady) |
| Boundaries | lateral Neumann on all four sides | a discharge in the cell at the upstream end (1 m³/s per metre of the channel width where it runs east); free outflow on the east side |
| Cells (east-west × north-south) | 4 m × 2 m, 4 m × 1 m, 1 m × 4 m | 4 m × 2 m, 4 m × 1 m |
| Time step | 0.025 (s) times the short side (m) | 0.05 (s) times the short side (m) |

The momentum advection uses the default settings. Only the next four configurations change a setting. There are 21
configurations in all.

| Name of the configuration | Settings | What it checks |
|---|---|---|
| `bore_4x1_donor3` | `f_advection_donor = 3`, `f_advection_bend = 1`, `f_advection_lateral = 0` | the way the links parallel to the lateral face are read depends on the settings |
| `bore_4x1_donor0` | `f_advection_donor = 0`, `f_advection_bend = 0`, `f_advection_lateral = 0` | the same |
| `uni_4x1_30_diag` | `f_advection_diagonal = 1`; the flow is at 30° | a uniform flow also stays unchanged under the rules made for oblique bores |
| `bend_4x1_river` | a river width of 0.6 m (narrower than the cell) given with `fn_width` | the width of the links is the river width in every direction |

The river uses `f_hcap_upwind = 3` together with `f_dry_head_cap = 5`. In a river whose neighbouring columns have different bed
elevations, the default settings reduce the discharge for a reason other than the advection term
([test/rivsect](../../rivsect/en/README.md)).

## Theory

### The lateral faces of a diagonal edge

The advection term takes a control volume for each edge and counts the momentum that passes through its faces
([momentum advection](../../../docs/en/users_guide/advection.md)). For a diagonal edge, the discharge across the lateral faces
(the faces parallel to the edge) and the velocity of the water coming in are read from the surrounding links.

![Control volume of a diagonal edge and the links crossing its lateral face, on square cells and on cells elongated eastward](figs/faces.svg)

**Figure 2** Control volume of the diagonal edge c–n (yellow) and its lateral face (thick black). (a) On square cells the
diagonal link d′ (blue) crosses the lateral face at a right angle, and the midpoints of the two parallel links (green) are at the
same distance from the centre of the face. (b) On elongated cells d′ crosses the face obliquely, and the distances to the two
midpoints differ.

- **Discharge across the face**: the normal t of the face lies between the direction d′ of the diagonal link and the axis e along
  the short side (orange). With the short side a, the long side b and the diagonal $`L = \sqrt{\Delta x^2 + \Delta y^2}`$,
  $`t = \frac{a}{b}\, d' + \frac{b^2 - a^2}{L b}\, e`$. The discharge across the face is the sum of the discharges of the two links with
  the same coefficients.
- **Velocity of the water coming in**: the midpoints of the two links are away from the centre of the face, along the line and in
  opposite directions, by $`\Delta x^2/L`$ and $`\Delta y^2/L`$. The weights that give the value at the centre of the face are
  $`\Delta y^2/L^2`$ for the link shifted by one column and $`\Delta x^2/L^2`$ for the link shifted by one row.

On square cells the coefficients are 1 and 0, and the weights are 1/2 each. Both follow from geometry; there is nothing to tune.

### How the discharges and widths of links are compared

On cells that are not square, the passage width of a link in open water depends on its direction. On cells of 4 m × 2 m it is
0.83 m for the east-west links, 3.41 m for the north-south links and 0.66 m for the diagonal links. The discharge of a link is
proportional to its passage width, so even in a uniform flow it differs greatly from link to link.

Some rules of the advection term compare the discharges or the widths of links (how thin the flow into a face cell is, and the
speed of the water that arrives; [momentum advection](../../../docs/en/users_guide/advection.md) §4.4.2 to §4.4.4). Comparing them as
they are mistakes a link in a uniform flow for a thin flow, or for a flow that slows down as it enters a wider opening, and adds a
resistance that does not exist. They are therefore compared as follows (ENCflow's own rule).

- **Discharges** are converted according to their use.
  - How thin the flow into a face cell is: the ratio of the discharges of two neighbouring links is multiplied by a factor that
    makes the ratio in a uniform flow the same as on square cells (0.707). The factor follows from the passage widths of the two
    links and the angle between them.
  - Whether the cell the water comes from has flow in the same direction: discharges are compared after dividing them by the
    passage width of the open link.
  - The degree to which the velocity of a face is pulled towards the speed of the arriving water (the share of the edge in the
    flow out of the face cell): the discharges are first converted to those through the “width” of the next item.
- **Widths** of links in open water are given one value in every direction ($`0.586\,\Delta x \Delta y / L`$). In a channel one cell
  wide with land on both sides, the width of a link is the width of the channel itself ($`\Delta y`$ eastward, $`\Delta x`$ northward and
  $`\Delta x \Delta y / L`$ diagonally). For a link closed on one side only, the degree of closure gives a straight-line interpolation
  between the two.

The rule for widths removes the dependence on the direction in open water, and keeps the difference in velocity that comes from the
difference in width in a channel with bends. On square cells all the rules are the same as using the discharges and the passage
widths as they are.

### Solutions compared with

- **Plane dam break**: the exact solution without friction for a depth of 10 m upstream and 1 m downstream
  (Stoker 1957[^stoker]). The bore travels at 9.8 m/s, and behind it the depth is 3.96 m and the velocity is 7.34 m/s.
- **Circular dam break**: the shallow-water equations with radial symmetry,

  $`\displaystyle \frac{\partial h}{\partial t} + \frac{\partial (hu)}{\partial r} = -\frac{hu}{r}, \qquad \frac{\partial (hu)}{\partial t} + \frac{\partial}{\partial r}\left(hu^2 + \frac{g h^2}{2}\right) = -\frac{hu^2}{r}`$

  solved on a grid of 0.37 m (a second-order finite-volume method in `Check_rectcell.py`). With a grid ten times finer, the distance
  travelled by the bore differs by 0.4 %, and the depth and the velocity behind the bore by 0.2 % or less.
- **Uniform flow of the river**: if no force acts between the columns, the unit-width discharge of each column is given by the
  Manning formula, $`q = h^{5/3} S^{1/2} / n`$, from its depth $`h`$ and the slope $`S`$ of the water surface. In the computation, the
  diagonal links carry water into the neighbouring columns, so some momentum mixes between the columns. The strength of this mixing
  is proportional to the velocity × Δy²/Δx, and it is weaker on cells that are longer along the flow.
- **Oblique uniform flow**: on a flat bed without friction, the depth and the velocity stay at their initial values.
- **Channel with bends**: the depth of the steady gradually varied flow that loses no head at the bends. With the bed elevation $`z`$, the
  channel width $`b`$ and the distance between cells $`\ell`$,

  $`\displaystyle z_k + h_k + \frac{u_k^2}{2g} = z_{k+1} + h_{k+1} + \frac{u_{k+1}^2}{2g} + \ell\,\frac{S_k + S_{k+1}}{2}, \qquad u = \frac{Q}{b h}, \qquad S = \frac{n^2 u^2}{h^{4/3}}`$

  is solved upstream from the computed depth of the sixth cell from the downstream end. Only the depth of the cell next to the
  upstream end is compared, not the depths in between. On this grid the width of the channel changes with the direction of the flow,
  but the program does not take the difference in width of a channel one cell wide for a change of the river width, and does not count
  the acceleration and deceleration that would come from it ([momentum advection](../../../docs/en/users_guide/advection.md) §4.4.3).

## Pass criteria

`Check_rectcell.py` checks the following seven items, using the depth and the velocity at the end of the run.

1. Plane dam break: the distance travelled by the bore, the depth behind the bore and the velocity behind the bore each satisfy
   $`\lvert \text{computed}/\text{solution} - 1 \rvert \le 0.02`$. The bore is where the depth equals the mean of the depth behind it and
   1 m; the values behind it are averages over the central half of the stretch from the end of the rarefaction wave to the bore.
2. Plane dam break: the depth differs by 0.02 m or less between the rows in the middle.
3. Circular dam break: the same three quantities satisfy $`\lvert \text{computed}/\text{solution} - 1 \rvert \le 0.08`$ in seven directions,
   every 15°. The values behind the bore are averages from 6 to 20 m behind it.
4. Circular dam break: the depth on 4 m × 1 m cells and the depth on 1 m × 4 m cells with east-west and north-south swapped differ by
   $`10^{-4}`$ m or less in every cell.
5. River: the discharge satisfies $`\lvert \text{computed}/\text{formula} - 1 \rvert \le 0.01`$, and the unit-width discharge of every column
   satisfies $`\lvert \text{computed}/\text{formula} - 1 \rvert \le 0.05`$. They are averages over the stretch from 0.6 to 0.9 of the length,
   with the computed slope of the water surface in that stretch.
6. Oblique uniform flow: in every cell, the depth (m) and the two components of the velocity (m/s) differ from their initial values by
   $`10^{-5}`$ or less.
7. Channel with bends: the depth of the cell next to the upstream end satisfies $`\lvert \text{computed}/\text{solution} - 1 \rvert \le 0.04`$.

The tolerances of items 1 to 5 are the errors on square cells (1.4 % in the plane dam break, 4.6 % in the circular one, 0.5 % for the
discharge of the river and 4.6 % for its columns) plus a margin. Items 6 and 7 are set so that a run that compares the discharges and
widths of links in a wrong way fails. If the differences in passage width are not removed, the difference of item 6 becomes 0.005 to
0.06; if they are removed in a channel one cell wide just as in open water, the depth of item 7 becomes 16 to 19 % too large (both from
trial runs).

## Results

### Plane dam break

![Depth and velocity after 20 s on square cells and on two kinds of cells with an aspect ratio of 4, with the solution of Stoker](figs/result_bore.svg)

**Figure 3** Depth and velocity after 20 s (around the bore).

| Cells (east-west × north-south) | Distance travelled by the bore | Depth behind the bore | Velocity behind the bore |
|---|---:|---:|---:|
| 2 m × 2 m | +1.0 % | −1.4 % | +1.1 % |
| 4 m × 2 m | −0.8 % | −0.2 % | +0.1 % |
| 4 m × 1 m | −1.0 % | 0.0 % | −0.1 % |
| 2 m × 4 m | +0.9 % | −1.2 % | +1.0 % |
| 1 m × 4 m | +1.1 % | −1.2 % | +1.0 % |

The two configurations with other rules of the advection term give the same values as the default on 4 m × 1 m cells. At the head of
the bore, every kind of cell produces a peak that the solution does not have (0.6 to 0.7 m in depth), one to three cells wide. The
peak is there on square cells too and does not depend on the aspect ratio.

### Circular dam break

![Difference from the radial solution in each direction: distance travelled by the bore, depth and velocity behind the bore](figs/result_ring.svg)

**Figure 4** Difference from the radial solution in each direction.

| Cells (east-west × north-south) | Distance travelled by the bore | Depth behind the bore | Velocity behind the bore |
|---|---:|---:|---:|
| 2 m × 2 m | −4.6 to +0.9 % | +0.1 to +0.9 % | −0.9 to +1.9 % |
| 4 m × 1 m | −3.2 to +0.3 % | −1.1 to +3.1 % | −0.9 to +3.7 % |
| 1 m × 4 m | −3.2 to +0.3 % | −1.1 to +3.1 % | −0.9 to +3.7 % |

On square cells the bore is fast along the axes of the grid and lags by 4.6 % at 45°. On cells with an aspect ratio of 4 it lags by 3.2 %
in the direction of the long side, and stays within 0.3 % of the solution in the direction of the short side. The run with east-west and
north-south swapped gives the same value in every cell.

### River

![Discharge of each column over the Manning formula on square cells and on cells with aspect ratios of 4 and 8](figs/result_river.svg)

**Figure 5** Ratio of the unit-width discharge of each column to the Manning formula.

| Cells (along the flow × across) | Aspect ratio | Discharge ÷ formula | Ratio of each column |
|---|---:|---:|---:|
| 4 m × 4 m | 1 | 0.995 | 0.968 to 1.046 |
| 16 m × 4 m | 4 | 0.996 | 0.976 to 1.021 |
| 32 m × 4 m | 8 | 0.996 | 0.983 to 1.012 |

The shallow side carries more than the formula and the deep side less. This comes from the mixing between the columns, and it is
smaller on cells that are longer along the flow.

### Uniform flow oblique to the grid

The depth and the velocity stay at their initial values in every cell. The differences are the rounding of the single-precision output.

| Configuration | Direction of the flow (from east) | Largest difference in depth (m) and velocity (m/s) |
|---|---:|---:|
| 4 m × 2 m | 50° | 2.6e-8 |
| 4 m × 1 m | 10° | 2.3e-8 |
| 4 m × 1 m | 50° | 2.6e-8 |
| 1 m × 4 m | 60° | 1.6e-8 |
| 4 m × 1 m, `f_advection_diagonal = 1` | 30° | 1.6e-8 |

### Channel one cell wide with bends

![Depth along the channel with bends: computed, and the varied flow without bend losses](figs/result_bend.svg)

**Figure 6** Depth along the channel. (a) 4 m × 2 m, (b) 4 m × 1 m, (c) 4 m × 1 m with a river width of 0.6 m.

| Configuration | Depth of the cell next to the upstream end | Varied flow | Difference |
|---|---:|---:|---:|
| 4 m × 2 m | 0.747 m | 0.760 m | −1.8 % |
| 4 m × 1 m | 0.737 m | 0.743 m | −0.8 % |
| 4 m × 1 m, river width 0.6 m | 0.751 m | 0.762 m | −1.4 % |

In (a) and (b) the depth of the solution increases by almost 0.1 m where the water runs south (width 4 m), but the computed depth does
not, because the acceleration and deceleration that come from the difference in width are not counted ([Theory](#theory)). In (c), where the
river width is given, the width does not depend on the direction, and the depths in between agree as well.

## Limitations

- **The lag of the bore in oblique directions hardly shrinks on finer grids.** At 45° it is 5.5 %, 4.6 % and 4.1 % on square cells of
  4 m, 2 m and 1 m (the runs on 4 m and 1 m cells are not part of `Run.sh`; on cells with an aspect ratio of 4, refining to
  2 m × 0.5 m reduces the largest lag from 3.2 % to 1.9 %). The cause is that,
  where the bore crosses, the discharge counted on the lateral faces of the advection term of a diagonal edge does not agree with the
  water balance. The size of the lag for each strength of the bore is given in [the scheme of the advection term](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules) §4.4.5.
  With `f_advection_diagonal = 1` of the advection term (tested in [test/obliquebore](../../obliquebore/en/README.md)), the difference in
  the distance travelled by the circular bore becomes −1.4 to −0.9 % on square cells of 2 m and −3.3 to +0.2 % on 4 m × 1 m cells (the
  tables and figures of this page are for the default 0).
- **Aspect ratios are confirmed only up to 8** (up to 4 except for the river). Before using more elongated cells, compare with a run on
  square cells.
- **A river with oblique banks carries less water on more elongated cells.** For a straight channel 40 m wide and 2 m deep, turned by 30° and
  by 60° from the long side of the cells, trial runs that are not part of `Run.sh` gave 0.75 and 0.58 times the discharge of the Manning
  formula on cells of 8 m × 2 m, against 0.89 times on square cells of the same area (4 m). The staircase shape of the banks matters more
  on elongated cells (the contributions have not been separated). Lay the long side along the river, or use square cells.
- **Confluences and steps are not included.** This test does not confirm that the rules of the advection term that act there stay well
  behaved on elongated cells.
- **A dam break without friction does not include flow hitting walls or buildings, or flow spreading over a dry bed.**

## Running

```bash
cd test/rectcell
make
./Run.sh          # serial: 21 configurations and the checks (about a minute and a half with 1 thread)
./Run_MPI.sh 2    # MPI: the same checks, and byte comparison with the serial and the 1-rank results
python3 Fig.py    # figures (needs matplotlib and numpy); python3 Fig.py en for the English version
```

`make_rectcell.py` makes the input and the settings of each configuration (`data_*/`, `p_*.txt`) from the base settings of each flow
(five files, `param_bore.txt` and so on). The test has no reference.

## Related documents

- [Momentum advection schemes](../../../docs/en/users_guide/advection.md): control volumes and faces (§4.2), the rules that compare the
  discharges and widths of links (§4.4), limits (§4.4.5)
- [Terrain](../../../docs/en/users_guide/geoinfo.md): how to choose the grid spacings dx and dy
- [test/dambreak](../../dambreak/en/README.md): the plane dam break on square cells (comparison of the advection schemes)
- [test/rivsect](../../rivsect/en/README.md): the uniform flow of a river with sloping banks represented by a few cells
- [developer.md §246](../../../docs/developer/246.md): derivation of the formulas for diagonal edges and comparison with other options
- [developer.md §257](../../../docs/developer/257.md): how the discharges and widths of links are compared, and comparison with other options

[^stoker]: Stoker, J. J. (1957) *Water Waves: The Mathematical Theory with Applications*. Interscience Publishers, New York.
