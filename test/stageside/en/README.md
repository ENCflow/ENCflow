# test/stageside — water leaving a column of cells given as a boundary, and lateral Neumann sides

> English mirror of test/stageside/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A test of a channel in which a column of stage-prescribed cells (cells forced to a prescribed water level;
`&list_bound_stage`) or a column of cells where the discharge is given as a source (`&list_bound_source`) touches
lateral Neumann sides. It checks that the water flowing from the column into a channel of still water is computed to
the end and becomes steady, is uniform along the banks, and gives the same result with the two combinations of the
advection rules (the old values 3, 1, 1, 3 and the four values 4, 2, 2, 4)
([Boundary conditions](../../../docs/en/users_guide/boundary.md),
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4).

All four configurations are steady (difference in velocity between 40 and 60 minutes at most 8.3 × 10⁻⁷ m/s), the
differences between rows are at most 2.4 × 10⁻⁷, and the differences between the two combinations are also at most
2.4 × 10⁻⁷ (all at the digits of the single-precision output). The energy head of the water that has flowed out of the
column of stage-prescribed cells is 0.0207 m higher than the prescribed level (velocity head 0.0210 m). For water flowing out
of a still pond the difference would be almost 0; this is the limit of using stage-prescribed cells in place of a pond.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, longitudinal profile and close-up of the northeast corner](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The single column at the east end (yellow) is stage-prescribed cells (s3, s4) or a
source (q3, q4). The east side is a wall, the west side a long-wave radiation boundary, and the north and south sides
lateral Neumann: outside a side, the cells are treated as having the same topography and the same flow as the cells
moved into the frame along the normal of the side (mirror cells). (b) Longitudinal profile. The bed rises uniformly from
west to east, and the run starts from still water (level 0). (c) Close-up of the northeast corner. The boundary faces
of the lateral Neumann sides are computed with the same equations as the interior faces, and positions outside the side
read the mirror cells. The mark that the east column consists of "cells given as a boundary" is also read from the
mirror.

| Item | Value |
|---|---|
| Domain | 600 m long, 40 m wide (120 × 8 cells, Δx = Δy = 5 m) |
| Bed | rises uniformly from −3 m at the west end to −1.5 m at the east end ($`z_b = -3 + 1.5\,x/600`$ at the cell centres; the same channel as [test/wfdoppler](../../wfdoppler/en/README.md)). Uniform from north to south |
| Roughness | n = 0.02 |
| East column (column 120) | stage-prescribed cells (prescribed level +0.2 m), or a source of 48 m³/s (split equally among the 8 cells; 1.2 m²/s per unit width; raised from 0 over 10 minutes, then constant) |
| Sides | east: wall. West: long-wave radiation (reference level 0). North and south: lateral Neumann |
| Initial state | still water (level 0) |
| Time step, duration | Δt = 0.5 s, 60 minutes |
| Output | depth H and velocities u, v every 20 minutes (text and single-precision binary). The checks read the binary output at 60 minutes (9998) and 40 minutes (0002) |

There are four configurations. Each states the four switches of `&list_enc` (none depends on the defaults).

| Configuration | East column | `f_advection_donor`, `f_advection_bend`, `f_advection_lateral`, `f_dry_head_cap` | Checks |
|---|---|---|---|
| `s3` | stage-prescribed cells | 3, 1, 1, 3 (combination of the old values) | 1, 2, 3, and 4 (with `s4`) |
| `s4` | stage-prescribed cells | 4, 2, 2, 4 (combination of the four values) | 1, 2, 3, and 4 (with `s3`) |
| `q3` | source | 3, 1, 1, 3 | 1, 2, 3, and 4 (with `q4`) |
| `q4` | source | 4, 2, 2, 4 | 1, 2, 3, and 4 (with `q3`) |

## Theory

**A solution uniform along the banks.** When the topography, the initial state and the boundary conditions are all
independent of the north–south direction and the north and south sides are lateral Neumann (mirror cells outside the
side), the exact solution is also independent of it ($`v = 0`$, $`\partial/\partial y = 0`$). The steady flow follows the
one-dimensional continuity equation and the energy-head equation (in the two-dimensional shallow water equations,
friction acts only at the bed[^chow59]).

```math
\frac{d}{dx}\left(h\,u\right) = 0,
\qquad
\frac{d}{dx}\left(z_b + h + \frac{u^2}{2g}\right) = -\,\frac{n^2\,u\,\lvert u\rvert}{h^{4/3}}
```

The flow is westward ($`u < 0`$), so the energy head is higher toward the east. In the source configurations the
unit-width discharge is fixed at $`h\,u = -Q/B = -1.2`$ m²/s. Every row follows the same equations, so differences
between rows arise only from inconsistencies of the discretization. The boundary faces of the lateral Neumann sides are
solved with the same equations as the interior faces, with the positions outside the side taken as mirror cells
([Boundary conditions](../../../docs/en/users_guide/boundary.md); developer.md §90.19). If a rule were treated
differently at boundary faces and interior faces, an alongshore flow would form in the corner rows.

**Water leaving cells given as a boundary.** `f_advection_bend = 2` of the combination of the four values charges water
leaving a cell without inflow with the acceleration from rest, in a form that conserves the energy head. It does not
charge water leaving stage-prescribed cells or source cells, because the water entering from these cells is treated as
water that has flowed in from outside the domain (the same as sea cells and the faces of an inflow section).
`f_advection_lateral = 2` likewise does not reduce the velocity of a parallel link by the similarity of discharge when
the inflow comes through a link from one of these cells. This mark of "cells given as a boundary" is also read at
positions outside a lateral Neumann side (from the mirror cells). If it were not, the faces inside the frame and the
boundary faces would be treated differently at the corner where the column of given cells touches the lateral Neumann
side, and `s4` would diverge at 13 minutes (developer.md §113.9 (7)). The other two values (`f_advection_donor = 4`,
`f_dry_head_cap = 4`) act only at faces whose donor on the upstream side of the line is thin or slow and at edges
climbing to higher ground, which this channel (no bend, no dry cells, gradually varied subcritical flow) does not have.
The configurations with the four values should therefore give the same values as those with the old values to within
rounding. These treatments are rules of ENCflow's own ([Advection schemes](../../../docs/en/users_guide/advection.md)
§4.4; developer.md §113.9).

**The difference from outflow from a still pond.** If the east column were a still pond (level $`\eta_s`$), the energy
head of the water flowing out of the pond would equal the pond level, and the level of the column just inside would
drop by the velocity head. ENCflow's stage-prescribed cells do not charge the outflowing water with the acceleration
from rest, so the level of the column just inside stays almost at the prescribed level and the energy head becomes
higher by the velocity head. This difference $`\Delta H`$ is recorded (not judged). For a still pond,
$`\Delta H \approx 0`$.

```math
\Delta H = z_{b,119} + h_{119} + \frac{u_{119}^2}{2g} - \eta_s
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`u`$, $`v`$ | depth, and eastward and southward velocities | m, m/s |
| $`z_b`$ | bed elevation | m |
| $`n`$ | Manning roughness coefficient (0.02) | s/m^(1/3) |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`Q`$, $`B`$ | source discharge (48 m³/s) and channel width (40 m) | m³/s, m |
| $`\eta_s`$ | prescribed level (+0.2 m) | m |
| $`\Delta H`$ | energy head of the column just inside the east end (column 119) minus the prescribed level | m |
| $`i`$, $`j`$ | column (1–120 from the west) and row (1–8 from the north) | — |

## Pass criteria

`Check_stageside.py` reads the single-precision binary output (60 minutes = 9998, 40 minutes = 0002) and judges each item
with the following inequalities. The thresholds are regression bounds set with a margin over the present values, not
values derived from theory. There is no comparison with a reference.

**1. Computed to the end** (4 configurations). The output of H, u and v at 60 minutes and of u at 40 minutes is written
with the full size (the run does not stop by diverging).

**2. Steady** (4 configurations). Difference in velocity between 40 and 60 minutes over all cells:

```math
\max_{i,j} \left|u_{i,j}^{(60)} - u_{i,j}^{(40)}\right| < 10^{-5}\ \mathrm{m/s}
```

**3. Uniform along the banks** (4 configurations). Over columns 6–120, the differences between rows (maximum − minimum
in each column) and the magnitude of the north–south velocity. The columns just inside the west side (columns 1–5) are
excluded, because the corner between the long-wave radiation side and the lateral Neumann sides causes an alongshore
velocity of about 10⁻⁵ m/s there.

```math
\max_{6 \le i \le 120}\left(\max_j u_{i,j} - \min_j u_{i,j}\right),\quad
\max_{6 \le i \le 120}\left(\max_j h_{i,j} - \min_j h_{i,j}\right),\quad
\max_{6 \le i \le 120,\ j}\left|v_{i,j}\right|
\ < 10^{-6}
```

(The units are m/s, m and m/s in that order.)

**4. The configurations with the four values agree with those with the old values** (`s4` with `s3`, `q4` with `q3`).

```math
\max_{i,j}\left|h_{i,j}^{\mathrm{s4}} - h_{i,j}^{\mathrm{s3}}\right| < 10^{-5}\ \mathrm{m},
\qquad
\max_{i,j}\left|u_{i,j}^{\mathrm{s4}} - u_{i,j}^{\mathrm{s3}}\right| < 10^{-5}\ \mathrm{m/s}
```

(The same for `q4` and `q3`.)

Recorded values (not judged): for `s3` and `s4`, $`\Delta H`$ of the theory (the values of row 4); for `q3` and `q4`,
the difference in level between the source column (column 120) and the neighbouring column (column 119).

## Results

![Results: profiles of the water level and energy head, and the judged values](figs/result.webp)

**Figure 2** Results at 60 minutes. (a) Profile of the water level (row 4). The configurations with the four values
(dashed) lie on those with the old values (thick). (b) Water level (solid) and energy head (dashed with dots; `s3` and
`q3`) near the east end. The energy head of column 119 of `s3` is higher than the prescribed level by $`\Delta H`$.
(c)–(e) The quantities of items 2–4 for each column (logarithmic; the grey band is the tolerance, and zeros are drawn
at the bottom). The yellow columns 1–5 in (d) are outside the checks.

| Configuration | Item 2: largest velocity change 40 → 60 min (m/s) | Item 3: row spread u (m/s), h (m), largest v (m/s) | Item 4: difference from the old-value configuration h (m), u (m/s) | Velocity (m/s; columns 1, 60, 119, 120) | Records |
|---|---|---|---|---|---|
| `s3` | 8.3 × 10⁻⁷ | 1.2 × 10⁻⁷, 0, 6.1 × 10⁻⁸ | — | −0.345, −0.449, −0.642, −0.322 | energy head of column 119 0.2207 m ($`\Delta H`$ = +0.0207 m) |
| `s4` | 8.3 × 10⁻⁷ | 1.2 × 10⁻⁷, 0, 6.1 × 10⁻⁸ | 0, 6.0 × 10⁻⁸ | −0.345, −0.449, −0.642, −0.322 | same |
| `q3` | 6.0 × 10⁻⁸ | 1.2 × 10⁻⁷, 2.4 × 10⁻⁷, 7.0 × 10⁻⁸ | — | −0.375, −0.487, −0.694, −0.348 | level of column 120 +0.2179 m, column 119 +0.2176 m |
| `q4` | 1.2 × 10⁻⁷ | 1.2 × 10⁻⁷, 2.4 × 10⁻⁷, 6.8 × 10⁻⁸ | 2.4 × 10⁻⁷, 6.0 × 10⁻⁸ | −0.375, −0.487, −0.694, −0.348 | same |

The judged values are at least an order of magnitude below the tolerance for items 2 and 4 (10⁻⁵) and at most a quarter
of it for item 3 (10⁻⁶), and are at the digits of the single-precision output (about 10⁻⁷ m for a depth of 2–3 m).

- **All four configurations are computed to the end, become steady and are uniform along the banks** (items 1–3). The
  velocity at 20 minutes is also within 6.5 × 10⁻⁶ m/s of that at 60 minutes, so the flow is steady by 20 minutes.
  Columns 1–5 are outside the checks and have row spreads of about 10⁻⁵ (Figure 2 (d)).
- **The configurations with the four values agree with those with the old values to the digits of the single-precision
  output** (item 4). The differences are 0 (`s4`) and 2.4 × 10⁻⁷ m (`q4`) in depth and at most 6.0 × 10⁻⁸ m/s in
  velocity.
- In the stage-prescribed configurations, the energy head of column 119 is 0.0207 m higher than the prescribed level
  (velocity head 0.0210 m). For water flowing out of a still pond, the level of the column just inside should drop by the
  velocity head, but in this computation the level of column 119 (+0.1997 m) stays within 0.0003 m of the prescribed
  level.
- In the source configurations, the level of the source column (column 120) is +0.2179 m, only 0.0004 m higher than the
  neighbouring column (the velocity head of column 119 is 0.025 m). If the source cells were charged with the
  acceleration from rest, this column would be deeper by the velocity head of the outflow (0.015 m; developer.md §113.9
  (9)).
- The velocity of column 120 is about half that of column 119 (table). Its east face is a wall (velocity 0), so the mean
  velocity of the cell is about half the velocity of its west face.

## Limitations

- At the boundary faces of lateral Neumann sides, `f_advection_donor = 4` and `f_advection_lateral = 2` do not act (both
  are treated as 0). In this channel they do not act at the interior faces either, so no difference appears, but
  where the flow changes abruptly (a shoreline and the like) next to a lateral Neumann side, a very small alongshore
  difference spreads from the side ([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4;
  [test/wfswash](../../wfswash/en/README.md)).
- When stage-prescribed cells or a source are used in place of a still pond (a spring, an outlet), the acceleration from
  rest of the outflowing water is not counted (the same with the combination of the old values). To count the
  acceleration of water leaving a pond, include the pond in the domain as computed water.
- The channel of the checks has only gradually varied subcritical flow (Froude number at most 0.17). The rules for bends,
  wetting and drying, supercritical flow and edges climbing to higher ground are not exercised by this test.
- The effect of the corner between the long-wave radiation side and the lateral Neumann sides just inside the west side
  (columns 1–5) is outside the checks.
- The thresholds (10⁻⁵, 10⁻⁶) are regression bounds; the output is single precision, so smaller differences cannot be
  read.

## How to run

```
make
./Run.sh            # serial (about 1 minute for the 4 configurations)
./Run_MPI.sh 2      # MPI (with np = 2, the north side (row 1) and the south side (row 8) belong to different ranks)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_stageside.py` judges pass or fail (the exit code of `Run.sh`). Even if a
run stops (diverges), `Run.sh` goes on to the checks and shows which item failed.

| File | Contents |
|---|---|
| `make_stageside.py` | writes the topography `ss_z.txt` |
| `param_s3.txt`, `param_s4.txt`, `param_q3.txt`, `param_q4.txt` | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | topography generation, runs of the 4 configurations, checks |
| `Check_stageside.py` | judged items (1–4) and records |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | results. The checks read H, u and v of the binary output (`.bil`) |

## Related documents

- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — lateral Neumann sides (mirror), stage-prescribed cells, sources
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the rules of the four values, and the treatment and limits of cells given as a boundary
- developer.md §113.9 (the treatment of cells given as a boundary, and reading the mark of boundary faces from the mirror cells) and §90.19 (the advection term of the boundary faces of lateral Neumann sides from a mirrored control volume)
- [test/wfdoppler](../../wfdoppler/en/README.md) (waves on an opposing current in the same channel), [test/nhcurrent](../../nhcurrent/en/README.md) (waves on a uniform current held by stage-prescribed cells at both ends), [test/inflowadv](../../inflowadv/en/README.md) (the rule for edges touching the outer cells of an inflow section)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (the energy equation of gradually varied flow and the Manning formula)
