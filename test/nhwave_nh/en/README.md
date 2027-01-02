# test/nhwave_nh — standing wave in a closed square tank (dispersion of the one-layer non-hydrostatic correction)

> English mirror of test/nhwave_nh/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The standing wave in the same closed square tank as [test/nhwave](../../nhwave/en/README.md) is run for 40 s with the
one-layer non-hydrostatic correction (`f_nonhydrostatic = 1`, CG), and `Log.txt` is compared with the reference: a
regression test. The period of the oscillation is also compared with the period of the one-layer model's dispersion
relation discretized on the ENC grid. The model equations and the algorithm are in
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 and §3.

The serial run matches the reference in all 41 rows and all columns, to every digit.
The period at probe P2 in the middle row is 6.3227 s: −0.01 % from the discretized one-layer theory (6.3235 s), 11.8 %
longer than the hydrostatic 5.6533 s, and 2.4 % shorter than the period of the exact dispersion relation of surface
waves (6.4784 s). P1 in the row next to the wall has 6.3304 s (+0.11 %); its amplitude drops to 0.91 times by 40 s,
and its water level departs from the middle row by up to 14 % (in the hydrostatic run all rows agree).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: initial water level in plan, vertical structure of the one-layer model, edges of a cell next to the wall, longitudinal section](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The initial water level $`\eta/a`$ is the cosine of mode (4, 0) along x and uniform in
y. P1 (the north-west corner cell) and P2 (the centre cell) are probes. (b) Vertical structure of the one-layer model.
The deviation $`q`$ from hydrostatic pressure is assumed linear, 0 at the surface and $`q_b`$ at the bed, and the
vertical velocity is represented by the mean of the surface value $`w_s`$ and the bed value $`w_b`$.
(c) Longitudinal section. The tank and the initial water level are those of [test/nhwave](../../nhwave/en/README.md).
(d), (e) The 8 edges of a cell next to the north wall. The hydrostatic predictor reassigns the blocked diagonal share
to the E and W axial edges (thick lines), while the non-hydrostatic projection uses the static passage widths without
reassignment (see Theory).

| Item | Value |
|---|---|
| Domain, topography, initial state, output | same as [test/nhwave](../../nhwave/en/README.md): 100 m × 100 m (Δx = 1 m), walls on all 4 sides, flat frictionless bed, mode (4, 0) of amplitude a = 8 mm on a depth H = 8 m, released from rest. P1 = cell (1, 1), P2 = cell (50, 50). `Log.txt` every 1 s |
| Computation | Δt = 0.02 s, 40 s (about 6 periods). Adaptive Runge–Kutta, `f_hcap_upwind = 0` |
| Non-hydrostatic correction | one layer (`f_nonhydrostatic = 1`, $`\beta = h^2/4`$), CG (`nh_solver = 2`), convergence criterion `nh_tol = 1e-6`, iteration limit 500 (default), minimum depth solved non-hydrostatically 0.1 m (default). No active set; all cells are solved |

`param.txt` differs from the `param.txt` of [test/nhwave](../../nhwave/en/README.md) only in 3 lines of `&list_enc`
(`f_nonhydrostatic`, `nh_solver`, `nh_tol`) and in the comments.

## Theory

**One-layer non-hydrostatic correction.** If the deviation from hydrostatic pressure is assumed linear in the vertical
(a Keller-box type one-layer approximation[^sz03]), the potential $`\phi = -q_b/2`$ made from the non-hydrostatic
bed pressure $`q_b`$ satisfies, on a flat bed, the elliptic equation below. $`\mathbf{a}^{*}`$ is the acceleration of
the velocity computed hydrostatically and $`\mathbf{a}`$ the corrected acceleration.

```math
\bigl(1 - \beta\nabla^2\bigr)\,\phi = \beta\,\nabla\cdot\mathbf{a}^{*},
\qquad
\mathbf{a} = \mathbf{a}^{*} + \nabla\phi,
\qquad
\beta = \frac{h^2}{4}
```

At the end of each step ENCflow applies this correction to the edge velocities produced by the hydrostatic predictor
(a projection; [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §3; the models consulted
and what is specific to ENCflow are in §10). The discrete equation for each cell $`i`$ is as follows, where $`l_k`$ is
the passage width of edge $`k`$, $`L_k`$ the distance between cell centres and $`A = \Delta x\Delta y`$. Multiplied by
$`A/\beta_i`$ it becomes symmetric positive definite, so it is solved by the conjugate gradient method (CG).

```math
\phi_i - \beta_i \sum_{k} w_k\,(\phi_{n_k} - \phi_i) = \beta_i\,(D\,a^{*})_i,
\qquad
w_k = \frac{l_k}{A\,L_k}
```

**Dispersion relation.** In the linear equations with a flat bed and small amplitude, the correction applies a filter
$`1/(1 + \beta k^2)`$ to the acceleration, so the dispersion relation is the left equation below[^sz03]. In the discrete
operator, $`k^2`$ is replaced by the eigenvalue $`\Lambda`$ of the ENC discrete Laplacian (the Theory section of
[test/nhwave](../../nhwave/en/README.md)), and the semi-discrete dispersion relation becomes the right equation.

```math
\omega^2 = \frac{gHk^2}{1 + (kH)^2/4},
\qquad
\omega^2 = \frac{gH\,\Lambda}{1 + \beta\Lambda}
```

For this tank (kH = 1.005, $`\Lambda/k^2 = 0.99869`$) the period is 6.3202 s with the continuous equations and 6.3235 s
with the ENC $`\Lambda`$. The period of the exact dispersion relation of surface waves, $`\omega^2 = gk\tanh kH`$[^dd91],
is 6.4784 s; at kH = 1 the phase speed of the one-layer model is 2.5 % faster than the exact value
([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2).

**Condition number of the solver.** Because of the identity term, the condition number of the matrix is
$`\kappa \approx 1 + \varepsilon`$ ($`\varepsilon = \beta\Lambda_{\max}`$; for the eight-direction differences on square
cells $`\Lambda_{\max} = 4/\Delta x^2`$, so $`\varepsilon = 4\beta/\Delta x^2 = (H/\Delta x)^2`$), independent of the number
of cells. In this tank $`\beta = 16`$ m² and $`\varepsilon = 64`$.

**The row next to the wall.** The hydrostatic predictor reassigns the passage width of diagonal edges toward the far
side of a wall to the axial edges, so in an x mode uniform in y the wall row oscillates like the inner rows
([test/nhwave](../../nhwave/en/README.md)). The operator of the non-hydrostatic projection ($`D`$ and $`w_k`$ above)
uses the static passage widths without reassignment and only drops the edges toward the far side of the wall
(Figure 1 (e); `nh_init` in `src/m_swflow_enc_nh.f90`). The projection coefficients of the wall row therefore differ
from those of the inner rows, and a mode uniform in y is not an eigenvector of the projection operator. The Rayleigh
quotient of the initial mode on the walled grid without reassignment is $`\Lambda_{\mathrm{wall}}/\Lambda = 0.9941`$,
and the period with it is 6.3384 s.

| Symbol | Meaning | Unit |
|---|---|---|
| $`q`$, $`q_b`$ | deviation from hydrostatic pressure, and its value at the bed | m²/s² |
| $`w_s`$, $`w_b`$ | vertical velocity at the surface and at the bed | m/s |
| $`\phi`$ | non-hydrostatic potential ($`-q_b/2`$) | m²/s² |
| $`\mathbf{a}^{*}`$, $`\mathbf{a}`$ | hydrostatic acceleration, and the corrected acceleration | m/s² |
| $`\beta`$ | $`h^2/4`$ | m² |
| $`D`$ | divergence from edges to the cell (same weights as the continuity equation) | 1/m |
| $`l_k`$, $`L_k`$, $`w_k`$ | passage width of the edge, distance between cell centres, projection weight | m, m, 1/m² |
| $`\Lambda`$, $`\Lambda_{\mathrm{wall}}`$ | eigenvalue of the ENC discrete Laplacian, and the Rayleigh quotient on the walled grid without reassignment | 1/m² |
| $`k`$, $`\omega`$, $`H`$, $`g`$ | wavenumber, angular frequency, depth (8), gravitational acceleration (9.8) | 1/m, 1/s, m, m/s² |
| $`\kappa`$, $`\varepsilon`$ | condition number of the matrix, and the quantity that estimates it | — |

## Pass criteria

`Run.sh` compares the numbers in `result/Log.txt` with the numbers at the same positions in `reference/Log.txt`.
$`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number. The test passes
when every compared number satisfies the condition below, and the non-numeric items such as the times and the
numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

The numbers must agree in every printed digit (`ULP = 0`), and all columns are compared, including column 4, Runge.
If `param.txt` differs from `reference/param.txt` (apart from comments and blanks), the comparison stops
as not comparable. `Run_MPI.sh N` compares a run with N ranks (default 2) with the same serial reference under the same
conditions. The CG inner products are summed in a fixed order, so with the same executable the result does not depend
on the number of threads or ranks ([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §3).
The comparison of the period and amplitude with the theory is not part of the judgement.

## Results

![Results: probe water levels, final y profile, difference between the wall row and the middle row, periods, difference from the reference](figs/result.webp)

**Figure 2** (a) Probe water levels divided by the initial amplitude. Blue is P2 (middle row), green P1 (wall row),
and orange P1 of the same tank run hydrostatically ([test/nhwave](../../nhwave/en/README.md)).
(b) The y profile of the water level at 40 s (antinode column x = 0.5 m) divided by the value in the middle row. Grey
marks the wall rows. (c) Difference between the water levels at P1 and P2. (d) Periods and the one-layer theory
(diamonds). (e) The judged values: the largest difference from the reference in each column of `Log.txt`, Runge
included (in last printed digits). The grey band is the tolerance (a difference of 0 only).

| Quantity | This run | Compared with | Difference |
|---|---:|---:|---:|
| Difference of `Log.txt` from the reference | 0 digits (41 rows, all columns) | tolerance 0 digits | pass (`PASS: result/Log.txt (identical)`) |
| Period at P2 (middle row) | 6.3227 s | one layer, ENC $`\Lambda`$ 6.3235 s | −0.01 % |
| Period at P1 (wall row) | 6.3304 s | (same) | +0.11 % |
| Period at P1 | 6.3304 s | one layer, walled 6.3384 s | −0.13 % |
| Period at P2 | 6.3227 s | exact dispersion relation 6.4784 s | −2.4 % |
| Period at P1 | 6.3304 s | hydrostatic (P1 of test/nhwave) 5.6533 s | +12.0 % |
| Amplitude of the last period ÷ a | P1 0.91, P2 1.03 | 1 | −9 % and +3 % |
| Largest difference between the water levels at P1 and P2 ÷ a | 0.14 | hydrostatic 0.001 | |
| CG iterations | mean 48, max 51 per step | limit 500 | 0 steps not converged |

- The period in the middle row matches the discretized one-layer theory within 0.01 % (the measurement of the period
  is precise to about 0.03 %; see the scan below). The semi-discrete dispersion relation
  $`\omega^2 = gH\Lambda/(1+\beta\Lambda)`$ holds even with the time integration included.
- The period is 12 % longer than the hydrostatic one and 2.4 % shorter than that of the exact dispersion relation.
  Most of this difference is the error of the one-layer model itself (6.3202 s with the continuous equations); the
  grid makes it only 0.05 % longer.
- The row next to the wall oscillates differently from the middle row. The difference between the water levels at P1
  and P2 grows while oscillating and reaches 14 % of the amplitude at 40 s (Figure 2 (c)). In the profile at 40 s the
  wall row's water level is 0.85 times that of the middle row, and 0.92–0.97 times in a band about 30 m from the wall
  (Figure 2 (b)). In the hydrostatic run of the same tank all 100 rows have the same values in every column, so this
  departure appears to come from the projection coefficients of the wall row differing from those of the interior
  (see Theory; this has not been confirmed by changing the code). The property that non-hydrostatic waves are lower in
  the rows along a wall is being investigated in [open item 00af](../../../docs/handoff/00af.md).
- The amplitude at P1 drops to 0.91 times by 40 s, and that at P2 rises to 1.03 times. Neither is a growing
  oscillation; energy moves back and forth between modes (the volume S is 8.00000000000000 m in 39 of the 41 rows; the
  2 rows at 11 s and 22 s differ by 1 unit of the last printed digit, $`10^{-14}`$ m).
- The CPU time is 51 s, 1.2 times that of the same hydrostatic run (test/nhwave, 44 s).

**Periods for other depths and modes (not judged).** These are the periods of runs with the depth `h0`, the mode of the
initial water level (`wave_standing_x` and `wave_standing_xy` of `f_user_routine`) and the run time `tt` (8 one-layer
periods, rounded up to whole seconds) of `param.txt` changed, measured with `measure_period` of `Dispersion.py` in
[test/nhwave](../../nhwave/en/README.md) (no script for these runs is kept; calling `run_case` of `Dispersion.py` in a
directory holding this `param.txt` gives the same computations). Every theoretical value is the period of the
one-layer model discretized with the ENC $`\Lambda`$.

| Mode, depth | kH | P2 (middle row) | P1 (wall row) | one layer, ENC $`\Lambda`$ | difference P2 | difference P1 | exact | hydrostatic theory | CG iterations (mean) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| x, H = 2 m | 0.25 | 11.3915 s | 11.3922 s | 11.3900 s | +0.01 % | +0.02 % | 11.4116 s | 11.3013 s | 13 |
| x, H = 8 m | 1.01 | 6.3210 s | 6.3296 s | 6.3235 s | −0.04 % | +0.10 % | 6.4784 s | 5.6506 s | 48 |
| x, H = 16 m | 2.01 | 5.6680 s | 5.6776 s | 5.6638 s | +0.07 % | +0.24 % | 5.7643 s | 3.9956 s | 72 |
| diagonal, H = 8 m | 1.42 | 4.8989 s | 4.9039 s | 4.9050 s | −0.12 % | −0.02 % | 5.0468 s | 4.0002 s | 47 |

- The period in the middle row matches the discretized one-layer theory within 0.12 % for kH = 0.25–2.0. It differs
  from the exact dispersion relation by −0.2 to −2.9 % and from the hydrostatic theory by +0.8 to +42 %.
- The measurement of the period is precise to about 0.03 %. For the same x mode and H = 8 m, P2 is 6.3227 s in
  `Run.sh` with a 40 s record and 6.3210 s with a 51 s record. Replacing the time column of the probes (in hours with
  5 digits, a resolution of 0.036 s) by the minutes column moves the periods by up to 0.025 %.
- P1 in the wall row departs more as the depth increases (+0.24 % at H = 16 m). This appears to be because the
  difference of the projection coefficients in the wall row matters more as $`\beta = h^2/4`$ grows.
- The CG iterations increase with $`\varepsilon = (H/\Delta x)^2`$ (4, 64, 256).

**Runs with another solver and with the active set (not judged).** Lines of `param.txt` were added or rewritten, and
the same quantities of `result/Log.txt` were compared with the reference.

| Configuration | Line changed | Difference of `Log.txt` from the reference | Periods at P2 and P1 | Iterations (mean, max) | CPU |
|---|---|---|---|---|---|
| `param.txt` as it is (`Run.sh`; CG) | — | 0 digits (all columns) | 6.3227 s, 6.3304 s | 48, 51 | 51 s |
| default solver (CG with preconditioning) | `nh_solver = 3` | S (2 lines) differs by 1 digit; Runge in 9 lines | the same | 52, 54 | 52 s |
| active set | `f_nh_adaptive = 1` | 0 digits (all columns) | the same | 48, 51 | 52 s |
| Jacobi | `nh_solver = 1` | S (3 lines), V_max and Q_max (1 line each) differ by 1 digit; Runge in 16 lines | the same | 416, 500 (9 steps reach the limit) | about 2 min |
| bed-slope terms | `f_nh_slope = 1` | S (2 lines) differs by 1 digit; Runge in 12 lines | the same | 60, 66 | 56 s |
| default solver + bed-slope terms (BiCGStab) | `nh_solver = 3`, `f_nh_slope = 1` | S (3 lines) differs by 1 digit; Runge in 9 lines | the same | 38, 48 | 54 s |
| Jacobi + bed-slope terms | `nh_solver = 1`, `f_nh_slope = 1` | S (3 lines), V_max and Q_max (1 line each) differ by 1 digit; Runge in 9 lines | the same | 416, 500 (9 steps reach the limit) | about 11 min |

- In this tank of uniform depth the default solver (`nh_solver = 3`;
  [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §3) needs almost the same iterations and
  CPU time as CG. The probe water levels differ by no more than 1 unit of the last printed digit ($`10^{-5}`$ m), also
  between the two runs with the bed-slope terms. BiCGStab computes the matrix twice per iteration.
- With the active set, the wave fills the whole tank, so all cells (10000) are active and the computation is the same
  as that with `param.txt` as it is. The effect of the margin width cannot be checked in this tank.
- Jacobi converges slowly for this matrix with ε = 64, and 9 of the 2000 steps stop at the iteration limit. Even so,
  the probe water levels agree with CG within 1 unit of the last printed digit ($`10^{-5}`$ m).
- With the bed-slope terms (`f_nh_slope = 1`), the part of the pressure term due to the surface slope remains even on a
  flat bed (the Results section of [test/nhsolitary](../../nhsolitary/en/README.md)), but it is small for this wave with
  an amplitude of $`10^{-3}`$ of the depth: `Log.txt` differs by 1 unit of the last printed digit, and the periods are
  the same. CG moves the slope terms to the right-hand side by Picard iteration, so the iterations increase 1.25 times.
  Combined with Jacobi, the number of sweeps and the steps reaching the limit are the same as in the run with Jacobi
  alone, and the probe water levels agree with the CG run with the slope terms within 1 unit of the last printed digit
  ($`10^{-5}`$ m). Jacobi recomputes the coefficients of the slope terms at every sweep, so the CPU time is about 5 times
  that of the run with Jacobi alone.
  An optimized build that traps the division-by-zero exception (`-Ofast` with `-ffpe-trap`), built for an AVX2 CPU,
  stops at the first step with Jacobi (the Results section of [test/nhsolitary](../../nhsolitary/en/README.md);
  docs/developer.md §69.12).

## Limitations

- Only linear waves of small amplitude (a/H = 10⁻³) on a flat, frictionless bed are tested. Waves of finite amplitude
  are tested in [test/nhsolitary](../../nhsolitary/en/README.md), waves on a current in
  [test/nhcurrent](../../nhcurrent/en/README.md), and waves over a shelf or slope in
  [test/nhshelf](../../nhshelf/en/README.md) and [test/nhbreak](../../nhbreak/en/README.md).
- The dispersion of the one-layer model departs from the exact dispersion relation already in the continuous
  equations (phase speed +2.5 % at kH = 1, +1.8 % at kH = 2, −3.7 % at kH = 3;
  [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2). What this test confirms is that the
  discretization follows the equations of the one-layer model, not agreement with real surface waves.
- The departure of the row next to the wall (see Results) occurs in any tank or channel with walls. In a narrow
  channel, where the wall rows are a large share, it also affects the wave speed (the Limitations section of
  [test/nhsolitary](../../nhsolitary/en/README.md)).
- The judgement uses only the domain values in `Log.txt` every second (volume, and the maxima of depth and velocity);
  the period itself is not judged.
- Even with the active set (`f_nh_adaptive = 1`), all cells are active in this tank, so differences due to the margin
  width cannot be checked (see Results; the verification of the margin treatment is recorded in developer.md §69.2).

## How to run

```
make
./Run.sh            # serial (CPU about 50 s with 1 thread); compares Log.txt with the reference (ULP = 0, all columns)
./Run_MPI.sh 2      # MPI (2 ranks)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md).
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.
`Fig.py` uses functions of `Fig.py` and `Dispersion.py` in [test/nhwave](../../nhwave/en/README.md), and overlays the
hydrostatic water level and profile on Figure 2 when `../nhwave/result` exists.

| File | Contents |
|---|---|
| `param.txt` | the regression configuration (x mode, h0 = 8 m, 40 s, non-hydrostatic correction) |
| `Run.sh`, `Run_MPI.sh` | run and compare with the reference |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result/` | results (`Log.txt`, probes `probes/probe000{1,2}.csv`, depth distributions `H*.txt`); the number of CG iterations is at the end of `Screen.log` |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 (equations and dispersion relation of the one-layer model), §3 (projection, solvers, deterministic sums), §5 (active set)
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) (table of the non-hydrostatic parameters)
- developer.md §69.1 (this test and the record of Phases 1–4), §69.2 (the active set and its verification)
- [test/nhwave](../../nhwave/en/README.md) (the same tank, hydrostatic, and the dispersion scan), [test/nhsolitary](../../nhsolitary/en/README.md),
  [test/nhcurrent](../../nhcurrent/en/README.md)

## References

[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (the dispersion relation of surface waves, and the shallow- and deep-water classification)
