# test/dambreak — the bore of a wet-bed dam break compared with Stoker's analytical solution

> English mirror of test/dambreak/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In a flat, frictionless rectangular tank, a dam separating water 10 m deep from water 1 m deep is removed at t = 0,
and the depth and velocity along the middle row 30 s later are compared with Stoker's analytical solution
[^stoker57]. Whether the discretisation of the advection term conserves momentum shows directly in the speed of the
bore and in the depth behind it, so this is the reference case for judging the advection scheme
(`f_advection_scheme`). As a regression test, the screen output (`Log.txt`) is compared with the reference; the
comparison with the analytical solution is only displayed and is not part of the pass/fail decision.

With the default scheme 3, the bore is 3.6 m ahead of the analytical solution (+1.23 % of the distance travelled),
and the depth and velocity of the middle state are off by −1.45 % and +1.17 %. With the non-conservative scheme 1,
the bore lags by 15 % and a 3.2 m oscillation forms behind it. When the same problem is squeezed into a channel one
cell wide, even scheme 3 delays the bore by 36 % unless the blocked diagonal passage widths are reassigned; with the
reassignment it returns to +1.09 %.

The error of the bore changes with the time step (+3.4 to −0.3 % for Δt = 0.1 to 0.0125 s). The time centering
(`f_time_center = 1`) does not reduce it; the sign is reversed (−1.85 % at the time step of the regression; see
Results).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, long section along the middle row, channel cross-sections](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The four sides of the 1000 m × 400 m tank are impermeable walls; left of the dam at
x = 500 m the water is 10 m deep, right of it 1 m. The dotted lines mark the head of the rarefaction (203 m) and the
bore (794.4 m) of the analytical solution at t = 30 s; the dashed line is the middle row where Figure 2 takes its
section. (b) Long section along the middle row. Blue is the initial water surface, the black dashed line the
analytical solution at t = 30 s. (c) Cross-sections of the channels one and two cells wide made by
`Make_incised.py`. The figure shows the incised channel, whose land is dry cells above the water surface (z = 20 m;
the dashed line is the z = 12 m set); in the mask-wall set the land cells are inactive.

| Item | Value |
|---|---|
| Domain | 1000 m × 400 m (500 × 200 cells, Δx = Δy = 2 m) |
| Terrain and roughness | flat (z = 0), Manning roughness n = 0 (no friction) |
| Boundaries | default impermeable walls on all four sides (`&list_bound` is empty) |
| Initial state | depth 10 m for x < 500 m and 1 m for x ≥ 500 m, velocity 0 (`f_user_routine = "dambreak_step"`) |
| Time step | dt = 0.05 s (Cn_max between 0.25 and 0.40) |
| Duration | 30 s. Neither the bore nor the head of the rarefaction reaches a wall |
| Output | screen (`Log.txt`) every 1 s, depth H and velocity u every 10 s. S is printed with all digits and the Q_max column is shown |
| `&list_enc` | gravity correction 2, excess-outflow reduction 1, `f_hcap_upwind = 1`, fast friction 0, upwind index 0.5 (used by scheme 1 only), adaptive Runge–Kutta 1 (threshold 1.5) |

Every value written in `&list_enc` equals the current default. Items not written follow the defaults: the
advection scheme is 3, the dynamic reassignment of blocked openings (`f_opening_dynamic`) is 3, and the edge-depth
cap (`f_dry_head_cap`) is 4. The width of 400 m keeps the influence of the bore lagging along the side walls from
reaching the middle row within 30 s (as the results show, only rows within 70 rows of a wall differ from the middle
row by 1 cm or more).

| Configuration | Difference | How it is run |
|---|---|---|
| `param.txt` | baseline (default scheme 3) | `./Run.sh`; compared with the reference |
| `param_scheme1.txt` | `f_advection_scheme = 1` (non-conservative form from cell-centred gradients; results in `result_scheme1/`) | by hand |
| `param_scheme3.txt` | `f_advection_scheme = 3` written explicitly (`result_scheme3/`) | by hand |
| `param_dyn_s1.txt`, `param_dyn_s3.txt` | schemes 1 and 3 with `f_opening_dynamic = 2` (reassignment on all edges, with the blockage measured by the height of the neighbouring ground; `result_dyn_s1/`, `result_dyn_s3/`) | by hand |
| the 48 files made by `Make_incised.py` | channels one cell wide (row 3 of ny = 5) and two cells wide (rows 3 and 4 of ny = 6). The land is a mask wall, incised z = 20 m or incised z = 12 m, each with schemes 1 and 3 and reassignment 0 and 2; and the whole set again with `f_dry_head_cap = 1` (names ending in `_c1`) | by hand |

## Theory

**Equations solved.** The one-dimensional shallow water equations for a flat, frictionless channel, written in
conservation form ([primer on the shallow water equations](../../../docs/en/users_guide/shallow_water.md)).

```math
\frac{\partial h}{\partial t} + \frac{\partial (h u)}{\partial x} = 0,
\qquad
\frac{\partial (h u)}{\partial t} + \frac{\partial}{\partial x}\left(h u^2 + \frac{g h^2}{2}\right) = 0
```

**Stoker's solution.** A self-similar solution that depends only on $`\xi = (x - x_0)/t`$, the distance from the dam
position $`x_0`$ divided by time. From left to right it consists of four regions: the deep water at rest, a centred
rarefaction wave, a uniform middle state, and the shallow water at rest ahead of the bore [^stoker57].

```math
(h, u) =
\begin{cases}
(h_l,\ 0) & \xi < -c_l \\[4pt]
\left(\dfrac{(2 c_l - \xi)^2}{9 g},\ \dfrac{2}{3}(\xi + c_l)\right) & -c_l \le \xi < u_m - c_m \\[4pt]
(h_m,\ u_m) & u_m - c_m \le \xi < s \\[4pt]
(h_r,\ 0) & \xi \ge s
\end{cases}
\qquad
c_l = \sqrt{g h_l},\ \ c_m = \sqrt{g h_m}
```

**Middle state and bore speed.** The Riemann invariant $`u + 2c`$ is carried across the rarefaction, and the jump
conditions for mass and momentum (Rankine–Hugoniot) hold at the bore.

```math
u_m = 2\,(c_l - c_m),
\qquad
s = \frac{h_m u_m}{h_m - h_r} = \sqrt{\frac{g\,h_m (h_m + h_r)}{2\,h_r}}
```

`Check_stoker.py` solves by bisection for the $`h_m`$ that makes the two expressions on the right equal, and obtains
$`h_m`$ = 3.9617 m, $`u_m`$ = 7.3370 m/s and $`s`$ = 9.8143 m/s. At t = 30 s the bore is at
x = 500 + 30 $`s`$ = 794.43 m, the head of the rarefaction at x = 500 − 30 $`c_l`$ = 203.0 m, and its tail at
533.2 m.

**Advection schemes.** Scheme 1 builds $`(\mathbf{u}\cdot\nabla)\,\mathbf{u}`$ from velocity gradients evaluated at
cell centres. This non-conservative form loses momentum across a discontinuity, so it does not satisfy the jump
conditions of the bore. Schemes 2 and 3 are conservative: they count momentum fluxes over a control volume around
each edge, using the same mass fluxes as the continuity equation. They extend the staggered-grid scheme of Stelling
and Duinmeijer [^sd03] to the eight directions of the ENC grid [^tada26]. Scheme 3 reconstructs the face velocity by
MUSCL with the van Leer limiter [^vanleer79]. The equations and properties are in
[Advection schemes](../../../docs/en/users_guide/advection.md).

**Channels one cell wide and the reassignment.** On the ENC grid, each side of a cell is shared between the axial
edge ($`0.414\Delta`$) and the diagonal edges at its two ends. In a channel one cell wide, every diagonal neighbour is
bank, so the diagonal edges carry no flow; the same discharge passes through 0.414 times the side, and the edge
velocity becomes 2.4 times the cell velocity. Conservative advection carries momentum by differences of edge
velocities, so this excessive velocity strengthens acceleration and deceleration. The dynamic reassignment
(`f_opening_dynamic`) returns the blocked diagonal share to the open axial edge at every step, making the passage
width the whole side. This rule is ENCflow's own
([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §3–4).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`u`$ | depth and velocity in x | m, m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`h_l`$, $`h_r`$ | initial depths left and right of the dam (10, 1) | m |
| $`x_0`$ | dam position (500) | m |
| $`\xi`$ | self-similar variable $`(x - x_0)/t`$ | m/s |
| $`c_l`$, $`c_m`$ | long-wave speeds of the deep water and the middle state | m/s |
| $`h_m`$, $`u_m`$ | depth and velocity of the middle state | m, m/s |
| $`s`$ | bore speed | m/s |
| $`\Delta`$ | grid spacing (2) | m |

## Pass criteria

`./Run.sh` runs `./encflow param.txt` through the shared [Run_case.sh](../../Scripts/Run_case.sh) and compares
`result/Log.txt` with `reference/Log.txt` using [Compare_ref.sh](../../Scripts/Compare_ref.sh).

**1. Same configuration.** `param.txt` must match `reference/param.txt` apart from comments (from `!` to the end of
the line) and white space. Otherwise the comparison is skipped as not comparable (SKIP, exit code 2).

**2. Log.txt matches.** A byte-identical file passes (identical). Otherwise the number of lines and the number of
tokens on each line must agree, and every token must satisfy the following. For a numeric token (a trailing %
removed), the difference $`n_q`$, counted in units $`q`$ of one last printed digit (the finer of the two values),
must be 0 (`ULP=0`, `RTOL=0`: all printed digits agree). A text token (a time such as `0:00:01.00`) must be the same
string.

```math
n_q = \left\lfloor \frac{\lvert a - b \rvert}{q} + 0.5 \right\rfloor \le 0
```

$`a`$ and $`b`$ are the reference and the present values.

**MPI.** `./Run_MPI.sh N` runs on N ranks and compares with the same reference under the same rule.

**Comparison with the analytical solution (display only).** After the check, `Run.sh` runs `Check_stoker.py`, which
compares the middle row (row 101 from the north) at t = 30 s with the analytical solution and prints the result; it
is not part of the pass/fail decision. The bore position is where the numerical depth first crosses
$`(h_m + h_r)/2`$ coming from downstream, and its error is given as a fraction of the distance travelled $`s t`$.
$`h_m`$ and $`u_m`$ are averages over the central 50 % of the analytical uniform region; the overshoot is the largest
depth from the tail of the rarefaction + 5 cells up to the analytical bore, minus $`h_m`$; the L1 error is
$`\sum\lvert h - h_\mathrm{ana}\rvert / \sum h_\mathrm{ana}`$ over the whole row (likewise for the velocity). No
script judges the configurations other than `param.txt`.

## Results

![Results: depth and velocity along the middle row at t = 30 s](figs/profile.webp)

**Figure 2** (a) Depth along the middle row at t = 30 s. Black is Stoker's analytical solution. (b) Velocity.
(c) Close-up of the bore. The dashed lines (reassignment 2) coincide with the solid lines of the same scheme.
(d) The differences of check 2 (largest per column, Runge included). The grey band is the tolerance (no difference).

| Configuration | Bore position | $`h_m`$ | $`u_m`$ | Overshoot | L1(h) | L1(u) |
|---|---:|---:|---:|---:|---:|---:|
| scheme 3 (`param.txt`; `param_scheme3.txt` and `param_dyn_s3.txt` give the same result) | +1.23 % | −1.45 % | +1.17 % | 0.003 m | 0.0062 | 0.0209 |
| scheme 1 (`param_scheme1.txt`; `param_dyn_s1.txt` gives the same result) | −15.45 % | +13.77 % | −11.47 % | 3.207 m | 0.0499 | 0.1705 |

- Check: `result/Log.txt` is byte-identical to the reference (identical) and passes. The mean depth S is
  5.50000000000000 m on all 31 lines; the water volume of the closed tank does not change in the 15 printed digits.
  Cn_max goes from 0.2475 (t = 0) to 0.3982 (t = 30 s).
- Scheme 3 lies on the analytical solution in the rarefaction, the middle state and the bore. The bore is at
  798.06 m, 3.64 m (1.8 cells) ahead of the analytical one. L1(h) without the 20 cells on each side of the bore is
  0.0034.
- In the leading cell of the bore (x = 795 m) scheme 3 has a spike of depth 4.77 m and velocity 8.68 m/s, and the
  water behind it is flat. The spike is not included in the overshoot of `Check_stoker.py` (which stops short of the
  analytical bore). It is a property of the spatial discretisation, caused by using the mean of both sides as the
  edge depth of the continuity equation, and it disappears with `f_hcap_upwind = 2`, which takes the upwind depth
  itself as the edge depth (developer.md §68.6, §68.7). The viscosity that acts only at the front, `f_bore_visc = 1`,
  lowers it as well (see below).
- Scheme 1 delays the bore by 15.45 %, and its middle state is 14 % deeper and 11 % slower. A 2Δx oscillation forms
  behind the bore, and the depth reaches 7.17 m (x = 747 m). The non-conservative advection does not satisfy the jump
  conditions of the bore.
- The `f_opening_dynamic = 2` configurations are byte-identical to the default 3, down to the output files. In the
  wide tank only the rows next to the walls have blocked directions, and with this terrain 2 and 3 treat them the
  same way.
- Only rows within 70 rows (140 m) of a wall differ in depth from the middle row by 1 cm or more. In the rows next to
  the walls the bore lags the middle row by 1.5 m (0.7 cells), and the velocity peak just behind the bore is up to
  3.6 % lower. The y-uniformity of 1.924 m printed by `Check_stoker.py` (the largest difference over all rows) is this
  lag showing up in the bore cell. The solution is exactly mirror-symmetric north–south.

**Time step and the bore.** Differences from the analytical solution for the scheme 3 configuration (`param.txt`)
with other time steps, and with the time centering (`f_time_center = 1` added to `&list_enc`;
[The ENC grid](../../../docs/en/users_guide/encgrid.md) §6) (not judged). The three values are the differences of the
bore position / $`h_m`$ / $`u_m`$, and the "spike" is the largest depth near the bore (700 < x < 900 m) minus the
computed depth of the middle state. Cn_max is the value at t = 30 s of the runs without the time centering.

| Δt (s) | Cn_max | without the time centering (default) | spike | time-centered | spike |
|---:|---:|---|---:|---|---:|
| 0.1 | 0.80 | +3.41 % / −3.22 % / +2.70 % | 0.61 m | −2.78 % / +2.31 % / −2.02 % | 0.24 m |
| 0.05 (`param.txt`) | 0.40 | +1.23 % / −1.45 % / +1.17 % | 0.86 m | −1.85 % / +1.31 % / −1.18 % | 0.31 m |
| 0.025 | 0.19 | −0.10 % / −0.32 % / +0.21 % | 0.72 m | −1.55 % / +1.00 % / −0.91 % | 0.57 m |
| 0.0125 | 0.10 | −0.26 % / −0.16 % / +0.08 % | 0.65 m | −1.00 % / +0.50 % / −0.48 % | 0.53 m |

- Without the time centering, the error of the bore changes with the time step and settles at −0.1 to −0.3 % for
  time steps of Δt = 0.025 s and finer. The +1.23 % at the time step of the regression comes from the time integration.
- The time centering does not improve the bore position or the middle state. The sign of the error is reversed (the
  bore is slower and the middle state deeper), and the error decreases monotonically with the time step, but for
  Δt = 0.025 s and finer it stays larger than without the time centering (−1.55 % against −0.10 % at Δt = 0.025 s).
  The time centering removes the change of the amplitude of smooth waves that is proportional to the time step
  ([test/nhcurrent](../../nhcurrent/en/README.md)); the extrapolation from the values of the previous step is not
  second-order accurate at a discontinuity. The row of Δt = 0.1 s is beyond the Courant number recommended for the
  time centering (0.5 or less).
- The spike in the leading cell of the bore becomes lower with the time centering (from 0.86 m to 0.31 m at the time
  step of the regression). With finer time steps both come to 0.5–0.7 m.

**The four-stage recomputation and the viscosity that acts only at the front.** Differences from the analytical solution
at the time step of the regression, with the recomputation of the adaptive Runge-Kutta scheme switched off, and with the
viscosity that acts only at the front of the bore added to it (not judged; the values are those of the table above).

| Settings of `&list_enc` | Bore position / $`h_m`$ / $`u_m`$ | Spike |
|---|---|---:|
| `f_adaptive_runge = 1` (the regression setting) | +1.23 % / −1.45 % / +1.17 % | 0.86 m |
| `f_adaptive_runge = 0` | −0.34 % / −0.15 % / +0.06 % | 0.95 m |
| `f_adaptive_runge = 0` and `f_bore_visc = 1` | −0.07 % / −0.19 % / +0.09 % | 0.15 m |

- The +1.23 % by which the bore is too fast comes from the part of the time integration that recomputes only the edges
  whose discharge has changed abruptly. It disappears when that is switched off.
- The viscosity that acts only at the front brings the spike down to one sixth. The reasons and how to use it are in
  [The ENC grid](../../../docs/en/users_guide/encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) §6.5, and the test is [test/borefront](../../borefront/en/README.md).

![Results: the bore in channels one and two cells wide](figs/incised.webp)

**Figure 3** The bore at t = 30 s in channels one and two cells wide. (a) Error of the bore position. (b) Overshoot
behind the bore. The dashed and dotted lines are the values of scheme 3 and scheme 1 in the wide tank (Figure 2).

| Channel | Scheme 1 | Scheme 1 + reassignment 2 | Scheme 3 | Scheme 3 + reassignment 2 |
|---|---|---|---|---|
| one cell wide | −49.67 % / 4.123 m | −16.40 % / 3.164 m | −35.56 % / 0.810 m | +1.09 % / 0.048 m |
| two cells wide | −30.92 % / 3.737 m | −15.02 % / 3.147 m | −18.85 % / 0.895 m | −4.28 % / 1.040 m |

The values are the error of the bore position / the overshoot. The three kinds of land (mask wall, incised
z = 20 m, incised z = 12 m) give the same values to the digits of the table in every combination.

- Without the reassignment, the bore in the channel one cell wide lags by 50 % with scheme 1 and by 36 % with
  scheme 3. With the reassignment, scheme 3 gives +1.09 %, almost the +1.23 % of the wide tank, and scheme 1 gives
  −16.40 %, close to the −15.45 % of the wide tank.
- In the channel two cells wide, scheme 3 with the reassignment still delays the bore by 4.28 % and leaves an
  overshoot of 1.04 m. Both rows touch a wall on one side only; the cause has not been investigated.
- The dry incised land acts like the mask wall. The depth and velocity outputs equal those with the mask wall, except
  for a difference of 1 in the last digit (0.0001) with scheme 3 in the channel two cells wide. The 24 `_c1` runs
  (`f_dry_head_cap = 1`) are byte-identical to the corresponding runs with the default 4, down to the output files.

## Limitations

- This is one problem on a flat, frictionless wet bed. Fronts advancing over a dry bed and bores over terrain or
  with friction are not covered.
- The equations are hydrostatic, so the bore travels as a discontinuity. The splitting of real bores (undular bores)
  is not represented; the non-hydrostatic correction is checked in [test/nhbore](../../nhbore/en/README.md).
- The comparison with the analytical solution is only displayed; pass or fail is decided by agreement with the
  reference. If a change of scheme delays the bore, `Run.sh` reports it only as a mismatch with the reference. The
  reference is updated (`./Run.sh -u`) only after a person has checked Figure 2 and the printed values (the absolute
  rules of CLAUDE.md).
- The +1.23 % lead of the bore and the −1.45 % of $`h_m`$ with scheme 3 come from the time integration at this time
  step (Cn around 0.4), namely from the recomputation of the adaptive Runge-Kutta scheme, and disappear with
  `f_adaptive_runge = 0` ("The four-stage recomputation and the viscosity that acts only at the front" in Results). Halving Δx and dt together (the same Cn) does not shrink them; halving dt alone brings the
  bore error to −0.1 % (developer.md §68.43). The time centering (`f_time_center = 1`) does not reduce this error
  either; the sign is reversed ("Time step and the bore" in Results).
- No script judges the channels one and two cells wide or the scheme 1 and reassignment 2 configurations; they are
  run by hand and checked with Figure 3 and the printed values. The 4 % lag in the channel two cells wide is
  unresolved.

## How to run

Run everything directly in `test/dambreak`.

```
make
./Run.sh                  # serial; compares Log.txt with the reference, then prints Check_stoker.py (about 2 min)
./Run_MPI.sh 2            # MPI (N ranks, default 2); compares with the same reference

# schemes and reassignment (results in result_scheme1/ and so on; about 4 min for the four runs)
for p in param_scheme1 param_scheme3 param_dyn_s1 param_dyn_s3; do
  ./encflow $p.txt
  RESDIR=result_${p#param_} PARAM=$p.txt python3 Check_stoker.py
done

# channels one and two cells wide (just under 1 min for the 48 runs)
python3 Make_incised.py
for p in param_m[12]_s*.txt param_ch*_s*.txt; do
  r=${p%.txt}; ./encflow $p
  RESDIR=result_${r#param_} PARAM=$p python3 Check_stoker.py
done

# time steps and the time centering ("Time step and the bore" in Results): edit dt in param.txt, add
# f_time_center = 1 to &list_enc for the time centering, run, and read with Check_stoker.py given RESDIR and PARAM

python3 Fig.py            # draws Figures 1-3 into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

`Fig.py` draws Figure 2 when `result/` exists and Figure 3 when `result_m1_s1_d0/` and the like exist. Lines whose
configurations have no results are left out.

| File | Contents |
|---|---|
| `param.txt` | baseline configuration (has a reference) |
| `param_scheme1.txt`, `param_scheme3.txt`, `param_dyn_s1.txt`, `param_dyn_s3.txt` | configurations with other schemes and reassignment |
| `Make_incised.py` | makes the terrain `z_*.txt`, masks `mask_*.txt` and 48 parameter files of the channels one and two cells wide |
| `Check_stoker.py` | compares the middle row with the analytical solution, prints the result and writes `result/stoker.csv` (x, numerical and analytical h and u). `RESDIR` and `PARAM` select the results and the parameter file |
| `Run.sh`, `Run_MPI.sh` | run and comparison with the reference, followed by `Check_stoker.py` |
| `reference/` | the reference `Log.txt` and `param.txt` (`env/` records the environment that made them) |
| `Plot_dambreak.py`, `Plot_dambreak.plt` | quick plots of depth and velocity over the analytical solution from `stoker.csv` (matplotlib, gnuplot) |
| `Fig.py` | Figures 1–3 |
| `result/` | results (depth H and velocity u every 10 s, `Log.txt`, `stoker.csv`) |

## Related documents

- [Advection schemes](../../../docs/en/users_guide/advection.md) — equations, properties and use of schemes 1–3
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) — channels one cell wide, the dynamic
  reassignment, and the rows next to walls
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the items of `&list_enc` and their
  defaults
- [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6 — time integration and the time centering
  (`f_time_center`)
- developer.md §68.4 (design of this case), §68.6 (momentum-conservative advection and the spike at the bore front),
  §68.15 (channels one and two cells wide), §68.16 (`f_dry_head_cap`), §68.43 (lead of the bore from the time
  integration), §166.2 and §166.6 (the bore with the time centering)
- [test/wave](../../wave/en/README.md), [test/nhbore](../../nhbore/en/README.md),
  [test/uniflow](../../uniflow/en/README.md), [test/sublattice](../../sublattice/en/README.md)

## References

[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (analytical solution of the wet-bed dam break)
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (momentum-conservative advection)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and the limiter)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
