# test/dryfront — Dam break on a dry flat bed (speed and direction of the front)

> English mirror of test/dryfront/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A dam break spreading over a dry flat bed (no friction) is compared with the Ritter solution[^ritter1892] in a
channel along the grid axis (axis) and in a channel at 45° to the grid (diag), and a computation in which a cylinder
of water spreads (circle) checks that the front advances in the same way in every direction. The test judges
`f_front_velocity = 1` (`&list_enc`; [ENC grid notes §5.3](../../../docs/en/users_guide/encgrid.md#53-flux-and-wetdry-rules)),
which starts the velocity of the edges of a front advancing onto a dry bed from the velocity of the wet cell, and
shows the same quantities for the default 0 for reference.

With `f_front_velocity = 1`, the centroid of the water beyond the dam agrees with the Ritter solution within 1.7 %, the
difference of the depth distribution (L1) is 1.3 to 2.0 %, the fronts of axis and diag differ by 6.7 % of
$`2c_0 t`$ or less, and the spread of the front radius of circle is 4.5 % of the distance travelled. Even so, the
front (the farthest cell with depth `dd` = 1 mm or more) lags the theory after 1 s by 18 % (axis) and 12 % (diag) of
$`2c_0 t`$. This lag shrinks as the time step is reduced, and does not shrink when the grid is refined at the same
Courant number. With the default 0, the front lags by 30 % (axis) and 16 % (diag), the difference between directions
is large (19.9 % in circle), and five of the six pass criteria are not met.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: channel along the grid axis, channel at 45° to the grid, cylinder of water, Ritter solution](figs/setup.svg)

**Figure 1** Setup. (a) axis: a channel 6 m long and 0.2 m wide (600 × 20 cells; drawn 5 times wider). The side walls
are the domain edges (the default impermeable walls). (b) diag: in a domain 4.4 m square (440 × 440 cells), only a
band at 45° to the grid (29 diagonal lines; 0.205 m between the walls) is kept by the domain mask, and the outside is
wall. The length along the channel is 6 m, as in axis. (c) circle: a cylinder of water of radius 0.5 m in the middle
of a domain 4.2 m square (420 × 420 cells; no walls). The dashed line is the radius the tip would reach travelling at
speed $`2c_0`$ (for reference), and the thin lines are the 16 directions in which the front radius is measured.
(d) Depth of the Ritter solution (log scale). The dots mark where the depth is `dd`.

- In all three geometries, still water of depth $`h_0`$ = 0.2 m is released at t = 0 ($`c_0 = \sqrt{g h_0}`$ =
  1.40 m/s). The ground is flat (z = 0), there is no friction (n = 0), the grid is Δx = 1 cm and the time step is
  Δt = 0.002 s (the maximum Courant number is about 0.5). The threshold depth `dd` and the other settings are the
  defaults (advection scheme 3).
- Each geometry is run with `f_front_velocity` = 0 and 1 (the six configurations `param_<geometry>_fv<value>.txt`).
  The fields are written every 0.25 s; axis and diag are compared at t = 0.5 and 1 s, and circle at t = 0.5 s (before
  the front reaches the domain edges).
- `make_init.py` writes the input (the initial depth in `data_<geometry>/` and the domain mask of diag). The dam is at
  a boundary between columns in axis and between diagonal lines in diag (coordinate along the channel s = 0). In diag,
  s is the position of the cell centre projected onto the channel axis.

| Geometry | Grid | Times compared | What is compared |
|---|---|---|---|
| axis | 600 × 20 | 0.5 and 1 s | Longitudinal depth profile averaged over the 20 rows, and the front of each row |
| diag | 440 × 440 (29 diagonal lines in the band) | 0.5 and 1 s | Profile averaged over the 5 central diagonal lines (12 or more lines away from the walls), and the front of each line |
| circle | 420 × 420 | 0.5 s | Front radius in 16 directions |

## Theory

The solution of a dam break on a dry flat bed without friction is the Ritter solution[^ritter1892][^stoker57]. With s
the distance from the dam,

```math
h(s, t) = \frac{(2c_0 - s/t)^2}{9g},
\qquad
u(s, t) = \frac{2}{3}\left(\frac{s}{t} + c_0\right)
\qquad
(-c_0 t \le s \le 2c_0 t)
```

with still water ($`h = h_0`$, $`u = 0`$) for $`s < -c_0 t`$ and a dry bed for $`s > 2c_0 t`$. Towards the tip
($`s = 2c_0 t`$) the depth goes to 0 and the velocity approaches $`2c_0`$. The position where the depth is $`h_q`$,
and the volume and centroid of the water beyond the dam, are

```math
s_q = \left(2c_0 - 3\sqrt{g h_q}\right) t,
\qquad
\int_0^{2c_0 t} h\,ds = \frac{8}{27} h_0 c_0 t,
\qquad
\bar s = \frac{\int_0^{2c_0 t} s\,h\,ds}{\int_0^{2c_0 t} h\,ds} = \frac{c_0 t}{2}
```

The position of depth `dd` = 1 mm at t = 1 s is $`s_q`$ = 2.503 m, short of the tip $`2c_0 t`$ = 2.80 m by 0.106 times
that distance.
The computed front is the tip of the cells with depth `dd` or more, so it is compared with this position.

circle has no exact solution. In a computation that does not depend on the grid direction, the front radius does not
depend on the direction, so the spread of the radius over 16 directions is compared.

**How the front lags.** In the 8-neighbour ENC, the axis edges and the diagonal edges each carry their own velocity,
and in smooth flow the momentum-conservative advection term keeps the two in step. At a front, part of what a
diagonal edge receives through advection (the share from the lateral faces of its control volume) is sampled on the
dry side, so a diagonal edge accelerates only about half as much as an axis edge, and the shortfall is carried to the
front and accumulates (developer.md §191.5 and §192.1). Among the edges with a dry cell on one side only (the front
edges), `f_front_velocity = 1` takes those where the water of the wet cell is heading to the dry side, and starts
them from the velocity of the wet cell projected onto the edge direction, instead of the edge velocity of the previous
step and the advection term, and updates it with the pressure, friction and other terms. This is a simplification
that takes the velocity of the wet cell as the speed of the water arriving at the front (ENCflow's own). The water is
taken to be heading to the dry side when (1) the projection points to the dry side, (2) it is faster towards the dry
side than the edge velocity of the previous step, and (3) the neighbour that the velocity of the wet cell points to
(of the 8 directions, the one with the largest inner product with the velocity) is dry. Because of (3), edges where
the water of the cell is not heading to a dry place, such as the edges to a dry bank beside a flow along a channel,
are determined by the momentum equation of the edge itself, as with `= 0`. Without (3), the projection of the speed of
the flow along the channel enters the edges to the bank, and water climbs onto the bank while the water level is
still below the ground of the bank (developer.md §192.8).

## Pass criteria

`Check_dryfront.py` judges the results of `f_front_velocity = 1` (`result_<geometry>_fv1/`) by the following six
items, and shows the same quantities for `= 0` (`result_<geometry>_fv0/`) for reference (not judged). The front
$`s_f`$ is the centre of the cell with the largest coordinate s along the channel among the cells with depth `dd` or
more. The longitudinal profile $`\bar h(s)`$ of axis and diag is the mean of the cells with the same s over the 20 rows
in axis, and over the 5 central diagonal lines ($`\lvert i - j\rvert \le 2`$) in diag. $`h_R`$ is the Ritter solution at
the cell centre.

**1. Conservation of water.** Change from the initial volume $`V(0)`$ (all three geometries, at each time compared).

```math
\frac{\lvert V(t) - V(0)\rvert}{V(0)} \le 10^{-6}
```

**2. Uniform across the channel.** Spread of the fronts of the rows (axis) or diagonal lines (diag; 29 lines).

```math
\max_r s_{f,r} - \min_r s_{f,r} \le 2\Delta x
```

**3. Depth distribution.** Difference of the profile over the cells with $`-c_0 t \le s \le 2c_0 t`$.

```math
L_1 = \frac{\sum \lvert \bar h - h_R\rvert}{\sum h_R} \le 0.03
```

**4. Spreading of the water.** The centroid $`\bar s = \sum s\,\bar h / \sum \bar h`$ of the water beyond the dam
($`s > 0`$) agrees with the theoretical value $`c_0 t/2`$.

```math
\left\lvert\frac{\bar s}{c_0 t/2} - 1\right\rvert \le 0.03
```

**5. Direction (one-dimensional).** The front of the profile $`\bar h`$ (the farthest cell with depth `dd` or more) is
at the same place in axis and diag at the same time.

```math
\left\lvert s_f^{\mathrm{diag}} - s_f^{\mathrm{axis}}\right\rvert \le 0.10 \times 2c_0 t
```

**6. Isotropy (circle).** In circle, the front radius $`r_f`$ is the largest radius of the centres of the cells with
depth `dd` or more within ±1.5° sectors in 16 directions (0°, 22.5°, …), and its spread is compared with the mean
distance travelled.

```math
\frac{\max r_f - \min r_f}{\overline{r_f} - R_0} \le 0.10
```

The front $`s_f`$ of the profile and the position of the 1 cm depth line are only shown as limitations, as their
differences from the Ritter solution (as fractions of $`2c_0 t`$), and are not judged. The exit code is 0 = all
passed, 1 = something failed, 2 = the results to judge cannot be read.

## Results

![Results: depth profiles of axis and diag, near the front, velocity, front position, front radius of circle](figs/result.svg)

**Figure 2** (a) Depth profile of axis (t = 1 s; mean of the 20 rows). (b) The same profile of diag (the 5 central
diagonal lines). (c) Depth near the front (log scale; solid axis, dotted diag). (d) Velocity of axis (cells with depth
`dd` or more). (e) Front position over time, with the position of depth `dd` of the Ritter solution and the tip
$`2c_0 t`$. (f) Front radius of circle by direction (t = 0.5 s).

![Depth field of circle: f_front_velocity = 0 and 1](figs/circle.webp)

**Figure 3** Depth of circle (t = 0.5 s). The black line is the depth `dd` line, and the dashed line is the radius the
tip would reach travelling at $`2c_0`$ (for reference). With `f_front_velocity = 0` the front lags in the directions
of the grid axes and becomes square, and bores remain along the axes.

| Geometry and time | Volume change | Spread of the front (m) | $`L_1`$ | Centroid $`\bar s/(c_0 t/2) - 1`$ | Front $`s_f`$ (m) | 1 cm depth line (m) | Result |
|---|---:|---:|---:|---:|---|---|---|
| axis 0.5 s | 6.9e-9 | 0.010 | 0.0200 | −1.68 % | 0.995 (theory 1.252, −18.3 %) | 0.975 (theory 0.930, +3.2 %) | pass |
| axis 1 s | 1.3e-8 | 0.010 | 0.0175 | −1.24 % | 1.995 (theory 2.503, −18.1 %) | 1.975 (theory 1.861, +4.1 %) | pass |
| diag 0.5 s | 6.4e-9 | 0.007 | 0.0158 | −0.95 % | 1.078 (−12.4 %) | 1.057 (+9.0 %) | pass |
| diag 1 s | 1.2e-8 | 0.007 | 0.0130 | −0.06 % | 2.181 (−11.5 %) | 2.160 (+10.7 %) | pass |

| Item | `f_front_velocity = 1` | `f_front_velocity = 0` (reference) |
|---|---|---|
| 5. Difference between the fronts of axis and diag (0.5 and 1 s) | 6.0 % and 6.7 % (pass) | 13.8 % and 14.3 % |
| 6. Front radius of circle (16 directions) | 1.409 to 1.450 m, spread 4.5 % (pass) | 1.245 to 1.407 m, spread 19.9 % |
| 1. Volume change of circle | 1.5e-8 (pass) | 1.5e-8 |

Results of axis and diag with `f_front_velocity = 0` (reference):

| Geometry and time | Spread of the front (m) | $`L_1`$ | Centroid | Front $`s_f`$ (m) | 1 cm depth line (m) |
|---|---:|---:|---:|---|---|
| axis 0.5 s | 0.060 | 0.0485 | −6.27 % | 0.835 (−29.8 %) | 0.815 (−8.2 %) |
| axis 1 s | 0.030 | 0.0493 | −7.32 % | 1.655 (−30.3 %) | 1.635 (−8.1 %) |
| diag 0.5 s | 0.021 | 0.0185 | −1.62 % | 1.029 (−15.9 %) | 1.008 (+5.5 %) |
| diag 1 s | 0.071 | 0.0183 | −0.03 % | 2.054 (−16.0 %) | 2.040 (+6.4 %) |

- `f_front_velocity = 1` passes all six items. Apart from the conservation of water (item 1), `= 0` does not meet
  items 2, 3 and 4 in axis, item 2 in diag, and items 5 and 6.
- With `= 0`, axis keeps a bore 4.8 cm thick (theory 2.4 to 3.4 cm) moving at 1.43 m/s (theory 1.65 to 1.84 m/s)
  0.3 to 0.6 m behind the front (s = 1.07 to 1.36 m) (Figure 2 (a)(d)). The front lags the theory, and the centroid is
  7 % short. The centroid of diag agrees with the theory, but the fronts of the lines along the walls lag those of the
  central lines by 7 cm (item 2).
- Even with `= 1`, at Δt = 0.002 s the front lags the theory by 18 % in axis and 12 % in diag. The velocity follows the
  theory up to s = 1.65 m, but beyond that it levels off at about 2.0 m/s (2.8 m/s at the theoretical tip), and water
  1.5 to 1.8 cm deep (theory 0.8 to 1.2 cm) piles up behind the front (Figure 2 (c)(d)). The 1 cm depth line is
  therefore 3 to 11 % ahead of the theory.
- Because the depth behind the front is flat between 1 and 2 cm, the position of the 1 cm depth line moves a lot with
  small differences of depth. Use the front at depth `dd` and the centroid as the measures of how far the front lags
  or leads.
- With `= 0`, the front of circle is at 1.407 m in the 45° directions and 1.245 m in the axis directions, so the
  directions of the grid axes lag (Figure 3). With `= 1` it is at 1.409 to 1.450 m: farthest in the 45° directions
  (1.450 m), 1.415 m in the axis directions (0°, 90°, …) and 1.409 m in the directions between them.

**Time step and grid (trial runs that Run.sh does not run; developer.md §192.3 and §192.10).** Difference of the front of axis at
t = 1 s from the theory (the position of depth `dd`), as a fraction of $`2c_0 t`$. The upper four rows change Δx and
Δt in the same ratio to keep the maximum Courant number; the lower two rows keep Δx = 1 cm and reduce only Δt.

| Δx | Δt (s) | Front with `= 0` | Front with `= 1` | $`L_1`$ with `= 1` |
|---|---:|---:|---:|---:|
| 2 cm | 0.004 | −29.8 % | −18.3 % | 0.020 |
| 1 cm | 0.002 | −30.3 % | −18.1 % | 0.017 |
| 0.5 cm | 0.001 | −30.2 % | −18.1 % | 0.016 |
| 0.25 cm | 0.0005 | −30.0 % | −18.0 % | 0.016 |
| 1 cm | 0.001 | −31.0 % | −9.6 % | 0.0074 |
| 1 cm | 0.0005 | −30.6 % | −2.8 % | 0.0040 |

- The lag of `= 0` is 30 % regardless of the grid and the time step (a structural lag from the drift between the edge
  families on the diagonal edges).
- The lag of `= 1` is 18 % regardless of the grid at the same Courant number, and shrinks when only the time step is
  reduced. When the velocity of a newly wetted cell is built from its edges, the edges whose other side is still dry
  are not counted, so the velocity of the cell is about half that of the edges flowing in, and the next front edge
  starts from that value. The more steps it takes to cross a cell (the smaller the Courant number), the more it
  recovers before the next step (developer.md §192.3).

## Limitations

- The lag of the front does not disappear. Even with `f_front_velocity = 1`, at a time step with a maximum Courant
  number of about 0.5, the front at depth `dd` lags by 12 to 18 % of $`2c_0 t`$. The lag shrinks in proportion to the
  time step (table above).
- In the theory, the tip thins to zero depth while advancing at $`2c_0`$, but the computed front advances as a step
  1 to 2 cm thick, and the velocity at the tip levels off at about 2 m/s. The depth behind the front comes out thicker
  than the theory.
- A form that removes the lag by making up for how the velocity of a newly wetted cell is built was also tried, but
  because the water-surface slope over the one cell at the tip is much steeper than the theory, the front velocity
  exceeded the theoretical upper bound $`2c_0`$ by 25 to 67 %, and one run in the channel at 45° to the grid diverged, so
  it was not adopted (developer.md §192.4).
- A bed with friction is not judged (there is no exact solution). In axis with Manning's n = 0.01 and 0.03
  (Δt = 0.002 s), the front after 1 s is at 1.555 and 1.325 m with `= 0` and at 1.815 and 1.395 m with `= 1`; the
  stronger the friction, the smaller the difference. The lower bound of the friction velocity `vv` does not change the
  front position between 0.01 and 1e-6 m/s (developer.md §192.5 and §192.10).
- The velocity of the wet cell is used only when the neighbour its flow points to is dry. A front that spreads
  sideways to the flow (such as water spreading from a flow along a channel onto the dry land beside it) advances by
  the same equation as with `= 0`, so the lag in that direction remains as large as with `= 0`. In the three geometries
  of this case the flow heads to the front, so this situation is not checked.
- Only a flat bed is checked. Fronts on slopes, over steps and around obstacles, and the velocity distribution (Figure 2
  (d) only draws it), are not judged.
- `f_front_velocity = 1` can be used with advection schemes 2 and 3 (`f_advection_scheme`) and the dynamic wave
  (`f_govequation = 0`). With other settings the run stops at start-up. It cannot be used with the cap of the edge
  depth `f_dry_head_cap = 2`, kept to reproduce earlier versions, either; the run stops at start-up (in configuration
  c2 of the steep-channel test test/cascade, which uses cap 2, the discharge downstream pulsed between 0.4 and 2.2
  times the given discharge while it was held constant; it does not pulse with `= 0`; developer.md §192.9).

## How to run

```
make
./Run.sh            # serial (6 configurations; about 30 s with 4 threads)
./Run_MPI.sh 2      # MPI (N ranks; default 2). Judged by the same Check_dryfront.py, and state.dat compared byte for byte with the serial run
python3 Fig.py      # draws Figures 1 to 3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no comparison with a reference. `Check_dryfront.py` judges pass or fail against the Ritter solution. If
`Run.sh` has been run in the same place first, `Run_MPI.sh` compares `save_<geometry>_fv<value>/state.dat` of the six
configurations byte for byte with the serial results (`save_<geometry>_fv<value>_serial/`).

| File | Contents |
|---|---|
| `make_init.py` | Generation of the input (initial depth and the domain mask of diag), the constants of the geometries and the Ritter solution (`ritter`, `ritter_front`). Shared with `Check_dryfront.py` and `Fig.py` |
| `param_<geometry>_fv<value>.txt` | Parameters of each configuration (axis, diag, circle × `f_front_velocity` = 0, 1) |
| `Run.sh`, `Run_MPI.sh` | Input generation, the six runs, judgement |
| `Check_dryfront.py` | Judgement (items 1 to 6) |
| `Fig.py` | Figures 1 to 3 |
| `result_<geometry>_fv<value>/` | Results. `H0002` and `H0004` (t = 0.5 and 1 s) are judged for axis and diag, and `H0002` (t = 0.5 s) for circle |

## Related documents

- [ENC grid and time integration notes §5.3](../../../docs/en/users_guide/encgrid.md#53-flux-and-wetdry-rules) — the lag of fronts advancing onto a dry bed, and `f_front_velocity`
- [The lag of a flood front advancing over dry ground](../../../docs/en/users_guide/front_lag.md) — the flows in which the front lag shows in the results and those in which it does not, and a comparison with a general finite-volume method
- [Shallow-water flow](../../../docs/en/users_guide/swflow.md#tuning-the-enc-computation-list_enc) — the settings of `&list_enc`
- developer.md §191.5 (how the front lag was found, and trial runs) and §192 (design of `f_front_velocity` and of this test)
- [test/dambreak](../../dambreak/en/README.md) (dam break on a wet bed; Stoker solution)
- [examples/breach_forest](../../../examples/breach_forest/en/README.md) (example of an inundation spreading onto dry land)

## References

[^ritter1892]: Ritter, A. (1892): Die Fortpflanzung der Wasserwellen. *Zeitschrift des Vereines Deutscher Ingenieure*, 36(33), 947–954. (Theoretical solution of a dam break on a dry bed. Not read in full; the formula was checked in the form given by the textbook below.)
[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (Analytical solutions of the dam break)
