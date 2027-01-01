# test/overfall — Flow over and down steps of the grid

> English mirror of test/overfall/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test compares the discharge of flows over and down large differences in the bed of neighbouring cells (crests of
resolved levees and weirs, edges of cliffs, drop works) with the critical-flow discharge set by the total head. It
judges `f_overfall = 1` (`&list_enc`; a floor under the driving force on the edge of a step, and a cap on the discharge
of edges that climb onto a one-cell crest; [overflow and free overfall notes](../../../docs/en/users_guide/overflow.md))
and shows the same quantities for the default 0 for reference. It also checks that the setting does nothing extra on
continuous steep slopes, in steep valleys, in still water and on a bumpy bed.

With `f_overfall = 1`, the discharge is 0.83 to 1.02 times critical flow for one-cell and three-cell crests alike,
over drops of 0.3 to 30 cell widths, walls in front of 0.5 to 30 cell widths and critical depths of 0.02 to 0.4 cell
widths (only one channel, whose drop is just 0.6 times the total head, gives 1.35). With the default 0, it is 0.11 to
8.55 times for one-cell crests and 0.10 to 1.00 times for three-cell crests, and gets smaller as the step gets taller.
The depths on uniform slopes of 0.3 to 3 and the flow in straight steep valleys are exactly the same as with 0. The depth
and velocity in the cell of a one-cell crest, and the instantaneous discharge beyond the edge, are not right with either
value.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: channels with one-cell and three-cell crests, an oblique levee, a uniform steep slope, a bumpy slope, a steep valley](figs/setup.svg)

**Figure 1** Setup. (a)(b) Profiles of free-overflow channels of steps (P = 0.5Δx, D = Δx, $`h_c`$ = 0.4Δx; one-cell
and three-cell crests). (c) Of the three domains of oblique, the one whose levee normal makes 26.6° with the grid axis.
(d) A uniform steep slope of steps (slope 1, depth 3 m). (e) Profile of one row of rough. (f) Cells around the floor of
the first valley of valley. The numbers are ground levels, and the arrows are the edges from a floor cell to the next floor
cell downstream and to the side-wall cells diagonally downstream.

The grid spacing is Δx = 10 m. The five geometries are run with `f_overfall` = 0 and 1 (fine only with 0).

| Geometry | Contents | Grid | Compared quantity |
|---|---|---|---|
| steps | 79 channels one cell wide, placed in every other column; the columns between them are outside the domain (walls). Each channel has its own conditions | 157 × 20 | upstream head for the discharge, depth on steep slopes, velocity in still water |
| oblique | Three domains (320 m square each) with a one-cell-thick levee at 0°, 26.6° and 45° to the grid axis | 98 × 32 | discharge per unit length of the levee |
| rough | A slope of 0.01, n = 0.03, with bumps of ±0.3 m in every cell | 30 × 12 | mean depth |
| fine | The same stepped terrain as rough, each cell split into 3 × 3 (to compare with) | 90 × 36 | same |
| valley | Four straight, steep V-shaped valleys with a floor one cell wide | 68 × 32 | depth, velocity and discharge with `f_overfall = 0` |

The channels of steps are of the following four kinds. They run north to south (the direction in which MPI splits the
domain into bands).

- **Free overflow (60 channels)**: a constant discharge per unit width $`q = \sqrt{g h_c^3}`$ enters at the upstream end
  and passes a pond of 8 cells → a level crest (1 or 3 cells) → a drop D → a channel with a slope of 0.1 → a cell that
  is always empty. The critical depth is $`h_c`$ = 0.2, 1, 4 m; for the height P of the wall in front and the drop D
  beyond, D/Δx = 0.3, 1, 3, 10, 30 with P = 0.5Δx, and P/Δx = 2, 4, 10, 30 with D = Δx (54 channels). The other 6 are
  channels with the direction reversed.
- **Submergence (10 channels)**: P = D = 0.5Δx and $`h_c`$ = 1 m, with the level of the downstream pond (above the
  crest) kept at 0.5, 0.8, 1, 1.2 and 1.6 times $`1.5 h_c`$.
- **Still water (3 channels)**: a crest under water, a crest 1 m above the water surface, and a crest above two
  different water levels on its two sides.
- **Uniform steep slopes (6 channels)**: uniform flow on slopes of 0.3, 1 and 3 with vertical depths of 0.2 and 3 m
  (n = 0.05).

In valley, 600 to 1000 m³/s enter the floor cell at the upstream end and the run lasts 60 s (n = 0.1; the depth on the
floor is 4 to 6 m).

| Valley | Axis | Slope along the axis | Rise of the side walls per cell away from the axis |
|---|---|---:|---:|
| 1, 3 | grid axis (1 flows south, 3 flows north) | 0.5 | 7.5 m |
| 2 | grid axis (south) | 0.25 | 5 m |
| 4 | grid diagonal (south-east) | 0.35 | 5 m (per cell east–west or north–south) |

The roughness is n = 0.005 in the channels of steps other than the steep slopes and 0 in oblique. The crest is at 1000 m,
the time step is 0.05 s (0.15 s in oblique, 0.4 s in rough), and the other settings are the defaults. `make_overfall.py`
writes the input (`data_<geometry>/`).

## Theory

**Discharge of critical flow.** Let E be the total head of the flow over the crest, measured from the crest. The
discharge that a hydrostatic shallow flow can carry per unit width never exceeds the following value, whatever the
depth (the maximum is at the critical depth $`h_c = \tfrac{2}{3}E`$)[^chow59].

```math
q_c(E) = \sqrt{\tfrac{8}{27}}\,\sqrt{g}\,E^{3/2}
```

If the water falls freely beyond the crest, critical flow appears somewhere on the crest and the discharge takes this
value (apart from energy losses). We therefore define the discharge ratio C as follows. 1 is the theoretical value of a
broad crest without losses.

```math
C = \frac{q}{q_c(E)},
\qquad
E = h - P + \frac{V^2}{2g}
```

h and V are the depth and velocity of the pond cell three cells before the crest. With friction, the water surface
falls downstream along the crest, E becomes larger by that amount, and C becomes smaller than 1.

**Submergence.** When the downstream level t (above the crest) is high, the flow on the crest does not become critical.
If the depth on the crest equals t and the velocity head on the crest is lost entirely downstream, the discharge ratio
depends on t/E alone.

```math
S(r) =
\begin{cases}
1 & (r \le 2/3) \\[2pt]
r\sqrt{2(1 - r)}\,\Big/\,\sqrt{8/27} & (r > 2/3)
\end{cases}
\qquad
r = t/E
```

In reality part of the velocity head returns to the water level downstream, so the depth on the crest is smaller than t
and C is larger than S. S is a guide to the lower bound.

**Steep slopes.** The depth is compared with the uniform-flow depth of the Manning formula along the slope. In terms of
the vertical depth h and the discharge q per horizontal width, with $`c = 1/\sqrt{1 + S^2}`$ (S is the slope), it is
(the default `f_gravity_correction = 2`)

```math
q = \frac{1}{n}\,(h c)^{5/3}\,(S c)^{1/2}
```

**Steep valleys.** When the water on the valley floor is deep, water climbs obliquely from a floor cell to the side-wall
cells diagonally downstream. The side wall beyond is higher still, so it is not a crest. Seen from the side-wall cell,
however, the next side-wall cell downstream is lower by the slope of the valley × Δx (the cells of +2.5 m and −2.5 m in
Figure 1(f)). A rule that looks only at the drop beyond the receiving cell takes the side wall for a one-cell crest. The
floor cell and the next floor cell downstream have the same drop between them (5 m in the figure), so subtracting it gives
0. `f_overfall = 1` uses the value after this subtraction. In a straight valley neither the cap nor the force floor should
therefore act, and the result should be the same as with 0.

Oblique levees and bumpy slopes have no exact solution. The former is compared through C per unit length of the levee,
the latter with the mean depth on a grid that splits the same stepped terrain into 3 × 3.

## Pass criteria

`Check_overfall.py` judges the results of `f_overfall = 1` with the following items and shows the same quantities of
`= 0` for reference. E of steps is the mean of the outputs every 50 s from 300 to 600 s.

**1. Steadiness.** Variation of E from 300 to 600 s in the free-overflow and submergence channels.

```math
\frac{\max E - \min E}{\overline{E}} \le 0.06
```

**2. Free overflow.** C of the 54 channels. Only in channels with a one-cell crest whose drop D is smaller than E is the
upper limit multiplied by E/D (this follows from the very rule that relaxes the cap).

```math
0.80 \le C \le 1.12
```

**3. Direction.** C of the 6 reversed channels agrees with C of the channels with the same conditions.

```math
\left\lvert C_{\mathrm{rev}}/C - 1 \right\rvert \le 10^{-4}
```

**4. Submergence.** C is in the following range, and C ≤ 0.6 in the channel with the largest t/E.

```math
0.80\,S(t/E) \le C \le 1.12
```

**5. Still water.** The velocities in the 3 channels are exactly 0.

**6. Uniform steep slopes.** The depths are exactly the same as with `f_overfall = 0` (the same float32) and agree with
the uniform-flow depth $`h_n`$.

```math
\left\lvert h/h_n - 1 \right\rvert \le 0.01
```

**7. Oblique levees.** C per unit length of the levee, from the rise of the volume stored in the basin from 80 to 120 s.

```math
0.90 \le C \le 1.15
```

**8. Bumpy slope.** Difference of the mean depth $`\bar h`$ from `f_overfall = 0` (subscript 0) and from fine
(subscript f).

```math
\left\lvert \bar h/\bar h_0 - 1 \right\rvert \le 0.05,
\qquad
\left\lvert \bar h/\bar h_f - 1 \right\rvert \le 0.10
```

**9. Steep valleys.** The depths, velocities and discharges of the 4 valleys are exactly the same as with `f_overfall = 0`
(the same float32) in the outputs at 20, 40 and 60 s. The comparison means nothing unless water climbs the side walls, so
the item also requires that at least 20 % of the water is in side-wall cells in every valley (over the middle half of its
length).

**10. Record of the default 0.** To confirm that the test can tell the difference, with `= 0` there is a channel with a
one-cell crest and C ≥ 2, and a channel with a three-cell crest and C ≤ 0.5.

The exit code is 0 = all pass, 1 = something fails, 2 = the results to judge cannot be read.

## Results

![Results: discharge ratio of one-cell and three-cell crests, submergence, oblique levees](figs/result.svg)

**Figure 2** Discharge ratio C (1 is critical flow; (a) to (d) have logarithmic axes, and the grey band is the range of
item 2). (a)(b) one-cell crest, (c)(d) three-cell crest. The left panels vary the drop D beyond, the right panels the
height P of the wall in front. (e) Submergence. (f) Oblique levees (the grey band is the range of item 7).

C of free overflow over one-cell crests (in each cell, $`h_c/\Delta x`$ = 0.02, 0.1, 0.4):

| P/Δx | D/Δx | `f_overfall = 1` | `f_overfall = 0` (reference) |
|---:|---:|---|---|
| 0.5 | 0.3 | 1.00, 1.00, 1.35 | 6.36, 1.98, 1.25 |
| 0.5 | 1 | 1.00, 1.00, 1.00 | 8.55, 2.24, 1.38 |
| 0.5 | 3 | 1.00, 1.00, 1.00 | 7.15, 2.01, 1.22 |
| 0.5 | 10 | 1.00, 1.00, 1.00 | 3.96, 1.38, 0.67 |
| 0.5 | 30 | 1.00, 1.00, 1.00 | 1.69, 0.54, 0.19 |
| 2 | 1 | 1.00, 1.00, 1.00 | 8.35, 1.86, 0.85 |
| 4 | 1 | 1.00, 1.00, 1.00 | 5.61, 1.21, 0.52 |
| 10 | 1 | 1.00, 1.00, 1.00 | 1.44, 0.62, 0.25 |
| 30 | 1 | 1.00, 1.00, 1.00 | 0.18, 0.23, 0.11 |

C of free overflow over three-cell crests:

| P/Δx | D/Δx | `f_overfall = 1` | `f_overfall = 0` (reference) |
|---:|---:|---|---|
| 0.5 | 0.3 | 0.86, 0.92, 0.95 | 0.85, 0.90, 0.92 |
| 0.5 | 1 | 0.83, 0.88, 0.93 | 0.82, 0.86, 0.90 |
| 0.5 | 3 | 0.85, 0.91, 0.95 | 0.84, 0.89, 0.92 |
| 0.5 | 10 | 0.93, 0.98, 0.95 | 0.92, 0.96, 0.95 |
| 0.5 | 30 | 1.02, 1.00, 0.95 | 1.00, 0.86, 0.22 |
| 2 | 1 | 0.83, 0.92, 0.95 | 0.81, 0.80, 0.67 |
| 4 | 1 | 0.84, 0.93, 0.97 | 0.79, 0.69, 0.44 |
| 10 | 1 | 0.84, 0.93, 1.00 | 0.76, 0.46, 0.23 |
| 30 | 1 | 0.84, 0.94, 1.01 | 0.15, 0.20, 0.10 |

| Item | `f_overfall = 1` | `f_overfall = 0` (reference) |
|---|---|---|
| 1. Variation of the head | at most 0.052 (pass) | at most 0.63 |
| 2. C of free overflow | 0.83 to 1.02; 1.35 in the one channel whose drop is 0.61 times the head (pass) | 0.10 to 8.55 |
| 3. Direction | difference 0 (pass) | — |
| 4. Submergence (one cell), t/E : C | 0.50 : 1.00, 0.80 : 1.00, 0.96 : 0.94, 0.98 : 0.73, 0.99 : 0.48 (pass) | 0.72 : 1.74, 0.90 : 1.19, 0.94 : 0.91, 0.96 : 0.72, 0.98 : 0.48 |
| 4. Submergence (three cells), t/E : C | 0.49 : 0.96, 0.81 : 1.01, 0.91 : 0.87, 0.95 : 0.71, 0.98 : 0.48 (pass) | 0.48 : 0.95, 0.80 : 0.99, 0.90 : 0.86, 0.94 : 0.70, 0.98 : 0.48 |
| 5. Velocity in still water | 0 (pass) | 0 |
| 6. Depth on steep slopes ÷ uniform-flow depth | 0.9986 to 1.0000, exactly the same as with 0 (pass) | 0.9986 to 1.0000 |
| 7. C of oblique levees (0°, 26.6°, 45°) | 1.00, 1.09, 1.00 (pass) | 2.40, 2.42, 2.52 |
| 8. Mean depth on the bumpy slope | 1.061 m; +0.6 % from 0, −7.8 % from fine (pass) | 1.054 m; −8.4 % from fine |
| 9. Depth on the floor of the steep valleys | 5.38, 4.43, 5.38, 5.62 m, exactly the same as with 0; 36, 34, 36, 58 % of the water is in side-wall cells (pass) | 5.38, 4.43, 5.38, 5.62 m |

- **For a one-cell crest, the discharge with the default 0 cannot be corrected with a single coefficient.** It is 1.2 to
  8.6 times critical flow when the drop and the wall are low, and 0.1 to 0.5 times when they are high. On the large side,
  the water in the crest cell is sucked out toward the drop beyond and becomes thin, and the slope of the water surface
  on the edge that climbs to the crest is set by the difference between the level before the crest and that thin
  surface. On the small side, the gravity correction (`f_gravity_correction = 2`) multiplies the water-surface-slope
  term on the edge of the step by $`1/(1 + (\Delta z/\Delta x)^2)`$.
- **With a three-cell crest, the discharge over low steps is right even with 0** (0.82 to 1.00 times). For walls higher
  than twice the grid spacing, or drops for which $`h_c D/\Delta x^2`$ exceeds 1 to 3, it becomes small for the same reason
  as above, down to 0.10 to 0.20 times for a wall of 30Δx.
- One-cell crests with `f_overfall = 1` give C = 1.00 because the cap is active. For steps whose drop is smaller than the
  head, C exceeds 1 because of the rule that relaxes the cap (1.35 at D/E = 0.61).
- Under submergence, C of the one-cell crest is somewhat larger than that of the three-cell crest at the same t/E even
  with `f_overfall = 1` (0.94 at t/E = 0.96; three cells give 0.71 at 0.95). When the downstream level is higher than the
  crest, the drop beyond the crest is buried under water, but a one-cell crest has no place to represent the fall of the
  water surface over the crest.
- On the bumpy slope, both 0 and 1 give a mean depth about 8 % smaller than the split grid. `f_overfall = 1` does not
  widen this difference.
- The steep-valley item is sensitive to mistaking side walls for crests. A rule that takes a cell for a crest from the drop
  beyond it alone, without subtracting the slope of the valley, gives a depth on the floor 3 to 5 % larger and a volume in
  the valley 3 to 4 % smaller, and fails item 9 (a computation not included in this test).

## Limitations

- **The depth and velocity in the cell of a one-cell crest are not right.** Only the discharge is. Even with
  `f_overfall = 1`, the depth in the crest cell is 0.19 to 0.98 times the critical depth, and the thinner it is, the
  larger the velocity. To look at the erosion of the crest, the velocity of the overflow or the depth on the crest, make
  the crest two cells or more.
- **The instantaneous discharge beyond the edge oscillates.** Even when a constant discharge is given, some channels
  differ at output times from the given value by up to 28 % (the submergence channel with the largest t/E; up to 35 % with
  `f_overfall = 0`). The judgement uses the mean of the upstream head.
- The discharge is compared with the upper bound of hydrostatic shallow flow (critical flow). The coefficient of a real
  weir differs from 1 with the shape of the crest, separation and the pressure drop on the crest, and exceeds 1 for sharp
  and rounded crests. This test does not check differences in the coefficient.
- The impact of the falling water, the water cushion, the entraining vortices and the trajectory of the nappe do not
  appear in this computation.
- The steep valleys are only straight ones whose slope and cross-section do not change. In a winding valley the cap still
  acts on some edges that climb the side walls, and the result of `f_overfall = 1` differs slightly from that of 0. In
  trial computations of valleys with slopes of 0.25 and 0.5 that wind with an amplitude of 60 m and a wavelength of 400 m,
  the mean depth on the floor differed by 0.1 % and the depth in a single cell by up to 0.10 m (depths of 4 to 6 m; a
  computation not included in this test).
- Combinations with movable beds, debris flows and waves are not checked. A right discharge over a one-cell crest does
  not mean that the rate of erosion of the crest is right.
- For oblique levees, only lines whose crest cells are joined by sides are checked. In a one-cell line joined only at
  corners, water leaks through the diagonal connection
  ([Eight and four neighbours](../../../docs/en/users_guide/connectivity.md)).
- `f_overfall = 1` works only with the dynamic wave (`f_govequation = 0`). With other settings the run stops at startup.

## How to run

```
make
./Run.sh              # serial (9 configurations; about 1 minute on 1 thread)
./Run_MPI.sh 2        # MPI (N ranks; default 2). Judged by the same Check_overfall.py; state.dat is compared byte for byte with the serial result
python3 Fig.py en     # draw Figures 1 and 2 in en/figs/ (the Japanese version, python3 Fig.py, goes to figs/)
```

There is no comparison with a reference. `Check_overfall.py` decides pass or fail from the theory above and the results
of f_overfall = 0 and fine. If `Run.sh` has been run in the same place first, `Run_MPI.sh` compares
`save_<configuration>/state.dat` of the 9 configurations byte for byte with the serial results
(`save_<configuration>_serial/`).

| File | Contents |
|---|---|
| `make_overfall.py` | Generation of the input, and the constants of the geometries and conditions (`CHANNELS` and others). Shared with `Check_overfall.py` and `Fig.py` |
| `param_<geometry>_ov<value>.txt`, `param_fine.txt` | Parameters of each configuration (`f_overfall` = 0, 1) |
| `Run.sh`, `Run_MPI.sh` | Input generation, the 9 runs, judgement |
| `Check_overfall.py` | Judgement (items 1 to 10) |
| `Fig.py` | Figures 1 and 2 |

## Related documents

- [Overflow and free overfall](../../../docs/en/users_guide/overflow.md) — where formulas are used and where the shallow water equations are solved, the equations of `f_overfall` and how to use it
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md#tuning-the-enc-computation-list_enc) — the settings of `&list_enc`
- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) — the equations of `f_gravity_correction` and where they apply
- [Example embankment_flume](../../../examples/embankment_flume/en/README.md) — flow over a road embankment compared with flume experiments (including an embankment one cell wide with `f_overfall`)
- developer.md §201 (design of `f_overfall` and of this test)
- [test/brink](../../brink/en/README.md) (free overfall at the outlet of a pond), [test/cascade](../../cascade/en/README.md) (steep stepped channel), [test/dryfront](../../dryfront/en/README.md) (front advancing onto a dry bed)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Specific energy and critical flow, broad-crested weirs)
