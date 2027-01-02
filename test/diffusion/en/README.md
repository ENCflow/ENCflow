# test/diffusion — the diffusion term of the momentum equation compared with the analytical solution of a Gaussian jet

> English mirror of test/diffusion/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In a flat, frictionless, closed channel, a velocity distribution that is uniform in x and Gaussian in y (a jet) is
set up, and the velocity spreading only by a diffusion term with constant eddy viscosity ν (`f_diffusion_term = 1`) is
compared with the analytical solution of the diffusion equation. Pass or fail is decided by the size of the
difference from the analytical solution, not by comparison with a reference, so the test does not depend on the
computer or the compiler. A configuration with the grid halved is compared with the same analytical solution. That the
diffusion term does not pass the walls on cell boundaries (virtual walls: river levees, seawalls, paddy ridges) is
checked with the analytical solution reflected at a wall and with still water behind walls.

The largest errors are 0.14 % (Δx = 1 m) and 0.05 % (0.5 m) of U0 = 0.05 m/s, less than 1/7 of the tolerance
(1 % of U0). Most of the error does not come from the diffusion term but from the smoothing that occurs when cell
velocities are rebuilt from edge velocities; after subtracting its estimate, what remains is about one last printed
digit of the probes (1e-5 m/s). With one wall the largest error is 0.43 % of U0 (beside the wall, in about the first
second), and the still water on land behind the walls does not move at all.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, velocity along the middle column, weights of the diffusion term](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The four sides of the 200 m × 101 m channel are impermeable walls. The shade is the
initial velocity, flowing in x around y = 50.5 m. The dashed line is the middle column and the coloured dots are the
probes. The dotted lines are the distance a long wave born at a wall travels in 12.5 s (39 m from the wall).
(b) Velocity along the middle column. Blue is the initial Gaussian, the black dashed line the analytical solution at
t = 12.5 s. (c) The eight-direction weights of the diffusion term and the stability limit ν_max of the explicit
scheme.

| Item | Value |
|---|---|
| Domain | 200 m × 101 m (200 × 101 cells, Δx = Δy = 1 m) |
| Terrain and roughness | flat (z = 0), Manning roughness n = 0 (no friction) |
| Boundaries | default impermeable walls on all four sides |
| Initial state | still water h0 = 1 m with u(y) = U0 exp(−(y − yc)²/(2σ²)), v = 0 (`f_user_routine = "jet_gaussian"`). U0 = 0.05 m/s, σ = 10 m, yc = 50.5 m (centre of the channel) |
| Diffusion term | `f_diffusion_term = 1` (constant viscosity), `p_diffusion_nu = 4.0` (ν = 4 m²/s) |
| Time step | dt = 0.05 s (stability limit ν_max = 7.07 m²/s) |
| Duration | 12.5 s (the time at which σ² + 2νt doubles and the velocity at the centre falls to 1/√2) |
| Measurement | 4 probes (middle column ix = 100, x = 99.5 m; distances from the centre r = 0, 10, 20, 30 m) record u every 0.25 s. The distribution of u is written every 6.25 s |
| `&list_enc` | the two items of the diffusion term, and `f_adaptive_runge = 1` in `param.txt` only; the rest are defaults |

The flow is uniform in x, so on the middle column the pressure and advection terms of the momentum equation vanish
and only the diffusion term acts. At the walls at both ends in x the flow is blocked and the water level changes
slightly; the resulting wave travels inwards but does not reach the middle column within 12.5 s (see the results).
`param.txt` recomputes in four stages the edges whose discharge changes abruptly (`f_adaptive_runge = 1`), which also
checks the first step of a run that starts with a velocity: the decision to recompute reads the discharge of the
previous step, so it goes wrong in the first step unless the initialisation builds the edge discharges per unit width
together with the velocities (developer.md §7). U0, σ, ν and yc are kept in pairs in `param*.txt`, `jet_gaussian` in `src/user_initial.f90`, and
`Check_analytic.py`.

| Configuration | Difference | How it is run |
|---|---|---|
| `param.txt` | Δx = 1 m, dt = 0.05 s | `./Run.sh`; compared with the analytical solution |
| `param_fine.txt` | Δx = 0.5 m (400 × 202 cells), dt = 0.02 s (ν_max = 4.42 m²/s). The probes are at r = 0.25, 9.75, 19.75, 29.75 m on the middle column ix = 200. Results in `result_fine/` | run next by `./Run.sh` and compared with the same analytical solution |
| `param_wall.txt` | `param.txt` with one seawall added along the channel (between rows 41 and 42, y − yc = 9.5 m; its 2 m crest is above the water). The probes are on the middle column at y − yc = 0, 9, 10, 20 m (9 and 10 m are the cells on the two sides of the wall) | run next by `./Run.sh` and compared with the analytical solution reflected at the wall |
| `param_still.txt` | another, small domain (24 × 40 cells, Δx = 2 m, dt = 0.1 s, 12 s; Manning roughness 0.02, ν = 4 m²/s). From the north: river, land, one paddy plot, land and sea side, separated by a levee, ridges and a seawall (crests 2 m; Figure 3 (a)) | run next by `./Run.sh`; the still water on land must not move |

In `param_still.txt` the water level on land is 1.0 m everywhere; in the river, the paddy and the sea side it is 1.1 m in
the western half only. The step levels out and keeps the water of these three areas moving. The eastern and western edges
are of type 3 (lateral Neumann), and the levee and the seawall cross them. The maps of the two configurations (masks of
the sea side, the river and the plot, and the initial water level) are written by `make_walls.py` into `data_wall/` and
`data_still/`.

## Theory

**Equations solved.** The momentum equation with the diffusion term
([The diffusion term of the momentum equation](../../../docs/en/users_guide/diffusion.md) §1) becomes the
one-dimensional diffusion equation on the middle column when the bed is flat and frictionless, the flow uniform in x
and ν constant.

```math
\frac{\partial u}{\partial t} = \nabla\cdot(\nu\,\nabla u) = \nu\,\frac{\partial^2 u}{\partial y^2}
```

**Analytical solution.** A Gaussian initial distribution stays Gaussian while its variance grows by $`2\nu t`$
[^carslaw59].

```math
u(r, t) = U_0\,\frac{\sigma}{\sqrt{\sigma^2 + 2\nu t}}\,
\exp\left(-\frac{r^2}{2\,(\sigma^2 + 2\nu t)}\right),
\qquad
r = \lvert y - y_c \rvert
```

At t = 12.5 s, $`\sigma^2 + 2\nu t = 200`$ m² = $`2\sigma^2`$, and the velocity at the centre is $`U_0/\sqrt{2}`$ =
0.0354 m/s.

**Discretisation and stability limit.** The diffusion term is computed as the divergence, over the cell area, of the
diffusive fluxes through the edges to the eight neighbours (diffusion.md §3). In the weight $`l_k/(A\,r_k)`$,
$`l_k`$ is the passage width of the ENC grid [^tada26]: $`(1 - p_d)\Delta`$ for an axial edge and
$`(p_d/\sqrt{2})\Delta`$ for a diagonal one. This set of weights is a consistent nine-point Laplacian for any
$`p_d`$ (developer.md §20). The explicit scheme has an upper limit on the time step (diffusion.md §4).

```math
\nabla\cdot(\nu\nabla u)\Big|_0 \approx \frac{1}{A}\sum_{k=1}^{8} l_k\,\nu\,\frac{u_k - u_0}{r_k},
\qquad
\nu \le \nu_{\max} = \frac{\Delta x^2}{(4 - 2p_d)\,\Delta t}
```

With the default $`p_d`$ = 0.586, $`4 - 2p_d`$ = 2.83, so $`\nu_{\max}`$ = 7.07 m²/s (Δx = 1 m) and 4.42 m²/s
(0.5 m).

**Smoothing by rebuilding cell velocities.** The ENC grid solves for edge velocities, and the probes and the
distribution files contain cell velocities rebuilt from the edge velocities. For a flow varying only in y, this
rebuilding adds the following smoothing (developer.md §20).

```math
u_c \approx u + \frac{p_d}{4}\,\Delta^2\,\frac{\partial^2 u}{\partial y^2}
```

At the centre at the start, $`(p_d/4)\Delta^2 U_0/\sigma^2`$ = 7.32e-5 m/s (Δx = 1 m) and 1.83e-5 m/s (0.5 m). It is
not an error of the diffusion term but a property of the values written out.

**Analytical solution reflected at a wall.** The virtual walls of ENCflow have no thickness and stand on the boundary
between two cells. The edges crossed by a wall are left out of the diffusion sum in the same way as edges to dry
neighbours (diffusion.md §3). The diffusive flux through the wall is 0, and the velocities on the two sides of the wall
spread separately. With $`s = y - y_c`$ the distance from the centre and $`s = d`$ the position of the wall, the solution
on one side of the wall is the spreading of only the part of the initial distribution that lies on that side, plus its
mirror image (which makes the velocity gradient 0 at the wall; method of images [^carslaw59]).

```math
u_\mathrm{w}(s, t) = F(s) + F(2d - s),
\qquad
F(s) = u(\lvert s \rvert, t)\;\frac{1}{2}\left[1 \pm \mathrm{erf}\left(\frac{d - m}{\sqrt{2}\,\tau}\right)\right]
```

```math
m = \frac{\sigma^2}{\sigma^2 + 2\nu t}\,s,
\qquad
\tau^2 = \frac{2\nu t\,\sigma^2}{\sigma^2 + 2\nu t}
```

$`u(r, t)`$ is the solution of the jet without a wall. The sign is + if the point where the solution is wanted lies on
the side $`s < d`$ and − if it lies on the side $`s > d`$, and it is the same in the mirror-image term $`F(2d - s)`$. At
t = 12.5 s the velocities in the cells on the two sides of the wall (s = 9 and 10 m) are 0.0423 m/s and 0.0141 m/s;
without the wall they would be 0.0289 m/s and 0.0275 m/s.

| Symbol | Meaning | Unit |
|---|---|---|
| $`u`$ | velocity in x | m/s |
| $`\nu`$ | eddy viscosity (4) | m²/s |
| $`U_0`$, $`\sigma`$ | velocity at the centre (0.05) and width (10) of the initial jet | m/s, m |
| $`y_c`$ | centre of the jet (50.5) | m |
| $`r`$ | distance from the centre of the jet | m |
| $`\Delta`$, $`\Delta x`$ | grid spacing (1 or 0.5) | m |
| $`\Delta t`$ | time step (0.05 or 0.02) | s |
| $`p_d`$ | diagonal share `p_diagratio` (default 2/(2+√2)) | − |
| $`l_k`$, $`r_k`$, $`A`$ | passage width of edge $`k`$, distance between cell centres, cell area | m, m, m² |
| $`\nu_{\max}`$ | stability limit of the explicit scheme | m²/s |
| $`u_c`$ | cell velocity written out | m/s |
| $`u_\mathrm{w}`$, $`F`$ | analytical solution reflected at the wall, and the solution for the part on one side of the wall | m/s |
| $`s`$, $`d`$ | distance from the centre of the jet, measured northwards, and position of the wall (9.5) | m |
| $`m`$, $`\tau`$ | position and width in the solution for one side | m |

## Pass criteria

After checking the kind of build (`../Scripts/Check_mode.sh serial`), `./Run.sh` runs the four configurations in turn and
judges them with `Check_analytic.py`. There is no comparison with a reference. The test passes (PASS) when all of the
following are satisfied.

**Difference from the analytical solution** (`param.txt`, `param_fine.txt`). At each probe, the largest difference over
all recorded times must be smaller than the tolerance 5e-4 m/s (1 % of U0). The distance of a probe from the centre is
obtained from its row number iy (counted from the north) as $`r = \lvert (i_y - 0.5)\,\Delta y - y_c \rvert`$.

```math
\max_t\ \bigl\lvert u_\mathrm{num}(t) - u(r, t) \bigr\rvert < 5\times10^{-4}\ \mathrm{m/s}
```

**Difference from the solution reflected at the wall** (`param_wall.txt`). The same check at four probes, with
$`u_\mathrm{w}(s, t)`$ instead of $`u`$.

```math
\max_t\ \bigl\lvert u_\mathrm{num}(t) - u_\mathrm{w}(s, t) \bigr\rvert < 5\times10^{-4}\ \mathrm{m/s}
```

**Still water behind the walls** (`param_still.txt`). In the distributions at t = 6 s and 12 s, the velocity in the land
cells and the change of their depth from the initial value must both be exactly 0, and the largest velocity in the other
areas must exceed 0.1 m/s (which confirms that the water behind the walls moves).

```math
\max_\mathrm{land}\sqrt{u^2 + v^2} = 0,
\qquad
\max_\mathrm{land}\lvert h - 1\ \mathrm{m}\rvert = 0,
\qquad
\max_\mathrm{others}\sqrt{u^2 + v^2} > 0.1\ \mathrm{m/s}
```

At the end, `Run.sh` puts copies of `result/probes/` and `result_wall/probes/` in `result_serial/`, and a copy of the final
state of `param_still.txt` in `save_still_serial/`.

**MPI.** `./Run_MPI.sh N` runs `param.txt`, `param_wall.txt` and `param_still.txt` on N ranks and judges them by the same
rules. If the serial copies exist, the probe CSV files and the final state of `param_still.txt` must also be
byte-identical to them.

## Results

![Results: velocity at the probes, section along the middle column, errors](figs/profile.webp)

**Figure 2** (a) Velocity at the probes. The lines are the analytical solution, ○ is Δx = 1 m and × is Δx = 0.5 m.
(b) Section along the middle column (Δx = 1 m). (c) Error in time. Solid lines are Δx = 1 m, dashed lines 0.5 m,
dotted lines the smoothing estimate $`(p_d/4)\Delta^2\partial^2 u/\partial y^2`$. (d) Check. The largest error of
each probe, with the tolerance (dashed) and the size of the print rounding (dotted).

| Probe | Largest error (Δx = 1 m) | Remainder after the smoothing | Probe | Largest error (Δx = 0.5 m) | Remainder after the smoothing |
|---|---:|---:|---|---:|---:|
| r = 0 m | 6.94e-5 m/s | 1.27e-5 m/s | r = 0.25 m | 2.32e-5 m/s | 7.48e-6 m/s |
| r = 10 m | 1.58e-5 m/s | 6.65e-6 m/s | r = 9.75 m | 7.70e-6 m/s | 4.98e-6 m/s |
| r = 20 m | 3.18e-5 m/s | 1.10e-5 m/s | r = 19.75 m | 9.35e-6 m/s | 5.36e-6 m/s |
| r = 30 m | 1.58e-5 m/s | 6.12e-6 m/s | r = 29.75 m | 7.84e-6 m/s | 5.26e-6 m/s |

The "remainder after the smoothing" is the largest value, over the times t > 0, of the error minus the smoothing
estimate.

- Check: all four probes of both configurations pass. The largest error is 6.94e-5 m/s at the centre with
  Δx = 1 m (0.14 % of U0), 1/7 of the tolerance. With Δx = 0.5 m the largest is 2.32e-5 m/s (0.05 %).
- The velocities at all four probes lie on the analytical curves (Figure 2 (a)), and the sections at t = 6.25 and
  12.5 s coincide with the analytical solution too (Figure 2 (b)).
- The largest error appears at the centre at t = 0.5 s and decreases in time. The smoothing estimate at that time is
  6.90e-5 m/s, almost the same as the computed error (Figure 2 (c)). At r = 20 m the estimate is positive, and so is
  the error.
- The remainder after subtracting the smoothing (discretisation errors of the diffusion term and the time
  integration, and print rounding) is at most 1.3e-5 m/s with Δx = 1 m and 7.5e-6 m/s with 0.5 m, about one last
  printed digit of the probes (1e-5 m/s).
- Halving the grid reduces the largest error at the centre from 6.94e-5 to 2.32e-5 m/s (about 1/3). The errors of
  the other probes with Δx = 0.5 m (7.7e-6 to 9.3e-6 m/s) are of the size of the print resolution, so no grid
  dependence can be read from them.
- The water volume S is 1.0000 at all times (the diffusion term acts only in the momentum equation). Cn_max is 0.159
  (Δx = 1 m) and 0.127 (0.5 m).
- Near the walls at both ends in x the water level changes slightly (the h_max on the screen is 1.0146 m at
  t = 2.5 s), and by t = 12.5 s the region where the depth differs by more than 1e-4 m extends to about 55 m from the
  walls (small changes run ahead of the 39 m travelled at the long-wave speed). The depth on the middle column (99.5 m
  from the walls) stays at 1.0000 m, and the velocity varies only by one last printed digit (1e-4 m/s) between
  x = 60 and 140 m.
- Running `param.txt` with the default `f_adaptive_runge = 0` gives the same probe velocities in the printed digits.

**Configurations with virtual walls.**

![Results: plan, section and errors of the configurations with virtual walls](figs/walls.svg)

**Figure 3** (a) Plan of `param_still.txt` (48 m × 80 m). The numbers are the initial water levels, the arrows the
direction in which the water starts to move, and the thick lines the walls. (b) Section along the middle column of
`param_wall.txt`. (c) Error at the probes of `param_wall.txt`, with the tolerance.

| Probe (`param_wall.txt`) | Largest error | Largest for t > 3 s | Computed at t = 12.5 s | Solution reflected at the wall | Solution without the wall |
|---|---:|---:|---:|---:|---:|
| y − yc = 0 m (centre of the jet) | 6.94e-5 m/s | 1.7e-5 m/s | 0.03936 m/s | 0.03936 m/s | 0.03536 m/s |
| 9 m (beside the wall, on the side of the centre) | 2.07e-4 m/s | 1.4e-5 m/s | 0.04226 m/s | 0.04227 m/s | 0.02887 m/s |
| 10 m (on the other side of the wall) | 2.14e-4 m/s | 3.8e-5 m/s | 0.01413 m/s | 0.01414 m/s | 0.02753 m/s |
| 20 m | 3.18e-5 m/s | 1.7e-5 m/s | 0.00963 m/s | 0.00964 m/s | 0.01301 m/s |

- Check: all four probes pass. The largest error is 2.14e-4 m/s, in a cell beside the wall at t = 0.25 s (0.43 % of U0,
  about 40 % of the tolerance). The initial distribution has a gradient at the wall, and the analytical solution brings it
  to 0 within a layer of thickness √(2νt) beside the wall. The error is large only while this layer is about as thin as a
  cell is wide (1.4 m at t = 0.25 s, against 1 m). After 3 seconds it is below 4e-5 m/s.
- The wall makes a step in the velocity distribution (Figure 3 (b); 0.0423 m/s and 0.0141 m/s on its two sides at
  t = 12.5 s), and the computation coincides with the analytical solution over the whole section.
- `param_still.txt`: the velocity on land and the change of the depth from the initial value are exactly 0. The largest
  velocity in the other areas is 0.165 m/s.

## Limitations

- Only diffusion with a constant ν is checked. The zero-equation model (`f_diffusion_term = 2`), a ν varying in
  space, and the no-flux closure towards dry or inactive neighbours are not checked in this case.
- In the configurations with walls no water crosses a wall. The diffusion term does not pass a wall while water flows over
  it either (diffusion.md §6), but that computation, and an opened breach (which does not count as a wall), are not
  checked. There is no friction along the walls.
- Only a wall parallel to a grid axis is compared with the solution reflected at the wall. A wall oblique to the grid
  becomes a staircase.
- The flow is uniform in x, so the diffusion term combined with the advection and pressure terms, and diffusion in a
  direction oblique to the grid, are not checked.
- The probe CSV files write the velocity with 5 decimals, so errors smaller than 1e-5 m/s cannot be read. Grid
  convergence can be seen only at the centre probe.
- The cell velocities written out include the rebuilding smoothing $`(p_d/4)\Delta^2\partial^2 u/\partial y^2`$.
  Here σ/Δx = 10–20 and it stays below 0.15 % of U0, but it grows as the velocity distribution becomes sharper
  relative to the grid spacing.
- In the Δx = 0.5 m configuration, ν = 4 m²/s is 90 % of the stability limit 4.42 m²/s. Beyond the limit the
  constant-viscosity model warns at initialisation but does not stop (diffusion.md §4).
- The comparison runs only to 12.5 s, before the waves from the walls reach the middle column.

## How to run

Run everything directly in `test/diffusion`.

```
make
./Run.sh            # serial; runs the four configurations and judges them with Check_analytic.py (about 1 min with 4 threads, 2.5 min with 1)
./Run_MPI.sh 2      # MPI (N ranks, default 2); runs all but param_fine.txt, judges them and compares with the serial copies
python3 Fig.py      # draws Figures 1 to 3 into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

| File | Contents |
|---|---|
| `param.txt` | configuration with Δx = 1 m |
| `param_fine.txt` | configuration with Δx = 0.5 m (results in `result_fine/`) |
| `param_wall.txt` | `param.txt` with one virtual wall added (results in `result_wall/`) |
| `param_still.txt` | still water behind walls (results in `result_still/`, final state in `save_still/`) |
| `make_walls.py` | writes the maps of the two configurations with walls into `data_wall/` and `data_still/` (called by `Run.sh` and `Run_MPI.sh`) |
| `Check_analytic.py` | the checks: compares the probe CSV files with the analytical solution (arguments: probe directory and grid spacing; with `wall` first, the solution reflected at the wall), and with `still` examines the still water |
| `Run.sh`, `Run_MPI.sh` | run and check |
| `Fig.py` | Figures 1 to 3 |
| `result/`, `result_fine/`, `result_wall/`, `result_still/` | results (probe CSV files in `probes/`, distributions of depth H and velocity u, `Log.txt`) |
| `result_serial/`, `save_still_serial/` | copies of the serial probes and of the final state left by `Run.sh` (compared by `Run_MPI.sh`) |

## Related documents

- [The diffusion term of the momentum equation](../../../docs/en/users_guide/diffusion.md) — the equation, the
  eddy-viscosity models, the nine-point Laplacian, the stability limit, and the other verification cases
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the items of `&list_enc` and their
  defaults
- developer.md §20 (implementation and verification of the diffusion term, smoothing by rebuilding cell velocities),
  §224 (edges crossed by a virtual wall), §7 (edge discharges per unit width at initialisation)
- [test/wallflow](../../wallflow/en/README.md) — flow over virtual walls, and walls crossing edges of type 3
- [test/creep](../../creep/en/README.md) — the Gaussian hill of hillslope creep (an analytical solution of the same
  form)
- [test/wfcurrent](../../wfcurrent/en/README.md) — a longshore current on a beach with a constant viscosity added

## References

[^carslaw59]: Carslaw, H. S. and Jaeger, J. C. (1959): *Conduction of Heat in Solids*, 2nd ed. Oxford University Press. (the fundamental solution of the one-dimensional diffusion equation; a Gaussian initial distribution spreads as a Gaussian whose variance grows by 2νt; a half-infinite region with an insulated face is solved by superposing the mirror image)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
