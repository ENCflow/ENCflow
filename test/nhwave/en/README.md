# test/nhwave — standing wave in a closed square tank (numerical dispersion of the hydrostatic ENC)

> English mirror of test/nhwave/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A standing wave of an eigenmode along x is placed in a square tank closed by walls, run for 40 s with the hydrostatic
ENC, and `Log.txt` is compared with the reference: a regression test. The period of the oscillation is also compared
with the period of the continuous shallow water equations and with the period derived from the discretization on the
ENC grid, to confirm that the numerical dispersion of the grid is much smaller than the dispersion of surface waves
that the non-hydrostatic correction is meant to represent. The same tank with the non-hydrostatic correction is
[test/nhwave_nh](../../nhwave_nh/en/README.md), and the background on dispersion is in
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §1.

The serial run matches the reference in all 41 rows and all columns, to every digit. The period at P1, the
north-west corner cell, is 5.6533 s: 0.05 % longer than the theory of the ENC discretization (5.6506 s), 0.11 % longer
than the continuous theory (5.6469 s), and 12.7 % shorter than the period of the exact dispersion relation of surface
waves (6.4784 s).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: initial water level in plan, diagonal mode, edges of a cell next to the wall, longitudinal section](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The initial water level $`\eta/a`$ is the cosine of mode (4, 0) along x and uniform in
y. Dashed lines are nodes; P1 and P2 are probes. (b) The diagonal mode (4, 4), used only by the `Dispersion.py` scan.
(c) Longitudinal section. A water-surface undulation of amplitude 8 mm is placed on a depth of 8 m (drawn 100 times
enlarged) and released from rest. (d) The 8 edges of a cell next to the north wall. The 3 edges toward the far side of
the wall carry no flow, and the blocked diagonal share is reassigned to the E and W axial edges (see Theory).

| Item | Value |
|---|---|
| Domain | 100 m × 100 m (100 × 100 cells, Δx = Δy = 1 m). Walls on all 4 sides (`&list_bound` is empty) |
| Topography, roughness | flat bed z = 0, frictionless (n = 0) |
| Initial state | mode (4, 0) along x on a depth H = 8 m: $`h = H\,(1 + 10^{-3}\cos(4\pi x/L))`$ (`f_user_routine = "wave_standing_x"`). Velocity 0 |
| Computation | hydrostatic dynamic wave, Δt = 0.02 s, 40 s (about 7 periods). Adaptive Runge–Kutta, no upwinding in the continuity equation (`f_hcap_upwind = 0`), no gravity correction or outflow limiting. Otherwise defaults (`f_opening_dynamic = 3` and so on) |
| Output | `Log.txt` every 1 s (S with all significant digits, and the Q_max column). Depth at 2 probes every 0.02 s. Depth distribution at 0 s and 40 s |
| Probes | P1 = cell (1, 1) (north-west corner; x = 0.5 m, y = 99.5 m), P2 = cell (50, 50) (centre; x = 49.5 m, y = 50.5 m). Both are antinodes of mode (4, 0); the initial η there is 0.998 times a |

`Run.sh` runs only the one configuration of `param.txt`. `Dispersion.py` runs the following 23 runs in the same tank
and measures their periods (no pass/fail judgement).

| Varied | Values |
|---|---|
| Depth h0 (kH) | 1, 2, 4, 8, 16 m (kH = 0.13–2.0 in the x mode, 0.18–2.8 in the diagonal mode) |
| Mode | x (4, 0), diagonal (4, 4) (`wave_standing_xy`) |
| Adaptive Runge–Kutta | on, off |
| Others (x mode, h0 = 8 m) | Δt = 0.005 and 0.05 s, `f_hcap_upwind = 1` |

## Theory

**Standing wave.** In the linear shallow water equations with a flat bed and small amplitude, the eigenmodes of a tank
closed by walls are $`\eta = a\cos(kx)\cos(\omega t)`$, and the wavenumbers for which the velocity vanishes at the
walls are $`k = m\pi/L`$. For mode 4, $`k = 0.12566`$ /m, the wavelength $`2\pi/k = 50`$ m and $`kH = 1.005`$. In the
continuous hydrostatic shallow water equations the wave speed is $`\sqrt{gH}`$ whatever the wavelength.

```math
\omega^2 = gH\,k^2,
\qquad
T_{\mathrm{cont}} = \frac{2\pi}{\sqrt{gH}\,k} = 5.6469\ \mathrm{s}
```

**Discretization on the ENC grid.** The ENC grid connects each cell to its 8 neighbours by edges, and gives the
middle $`1-p_d`$ of each side to the axial edge and $`p_d/2`$ at each end to the diagonal edges[^tada26]. When the
pressure gradient and the continuity equation are differenced on these edges, the Laplacian of the wave equation is
replaced by a discrete operator, and its eigenvalue $`\Lambda`$ for a plane wave $`e^{i(k_x x + k_y y)}`$ takes the
place of $`k^2`$ ($`l_p = 1-p_d`$, $`l_d = p_d/2`$).

```math
\Lambda(k_x, k_y) = \frac{2}{\Delta x^2}\Bigl[
l_p\bigl(1-\cos k_x\Delta x\bigr) + l_p\bigl(1-\cos k_y\Delta x\bigr)
+ l_d\bigl(1-\cos (k_x+k_y)\Delta x\bigr) + l_d\bigl(1-\cos (k_x-k_y)\Delta x\bigr)\Bigr],
\qquad
\omega^2 = gH\,\Lambda
```

For a mode along x ($`k_y = 0`$), $`l_p + 2l_d = 1`$, so the form is the same as the one-dimensional 3-point difference.

```math
\Lambda = \frac{2}{\Delta x^2}\bigl(1-\cos k\Delta x\bigr)
\approx k^2\Bigl[1 - \frac{(k\Delta x)^2}{12}\Bigr],
\qquad
T_{\mathrm{ENC}} = \frac{2\pi}{\sqrt{gH\Lambda}} = 5.6506\ \mathrm{s}
```

With 50 cells per wavelength ($`k\Delta x = 0.126`$), $`\Lambda/k^2 = 0.99869`$ and the period is 0.066 % longer than
the continuous value (0.18 % in the diagonal mode). This is the numerical dispersion of the grid. The contribution of
the time discretization is 0.002 %, by the correction $`\omega_{\mathrm{FB}} = (2/\Delta t)\arcsin(\omega\Delta t/2)`$
that `Dispersion.py` estimates by treating the scheme as forward–backward Euler.

**Walls and reassignment.** A cell next to a wall loses its diagonal edges toward the far side of the wall
(Figure 1 (d)). The default dynamic reassignment (`f_opening_dynamic = 3`) counts the outside of the computational
domain as a blocked opening and returns the blocked diagonal share $`p_d/2`$ to the axial edge of the same side
([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §4; this rule is specific to ENCflow). In an
x mode uniform in y, a diagonal edge carries the same water-level difference as the axial edge, so the operator of the
wall row with reassignment is the same as that of the inner rows, and the plane $`\Lambda`$ above applies unchanged.
Without reassignment the operator of the wall row is weaker. `T_ENC` of `Dispersion.py` estimates $`\Lambda`$ by the
Rayleigh quotient of the initial mode on this walled grid without reassignment.

```math
\Lambda_{\mathrm{wall}} = \frac{v^{\mathsf T}(-\mathsf{DG})\,v}{v^{\mathsf T}v},
\qquad
T_{\mathrm{wall}} = \frac{2\pi}{\sqrt{gH\Lambda_{\mathrm{wall}}}} = 5.6673\ \mathrm{s}
```

$`\Lambda_{\mathrm{wall}}/\Lambda`$ is 0.9941 in the x mode and 0.9883 in the diagonal mode.

**Comparison with the dispersion of surface waves.** Real surface waves are slower the shorter they are, and the exact
dispersion relation is the equation below[^dd91]. The dispersion relation of the non-hydrostatic correction, which
represents the vertical acceleration with one layer, is shown alongside[^sz03].

```math
\omega^2 = g\,k\tanh(kH)\quad(T_{\mathrm{exact}} = 6.4784\ \mathrm{s}),
\qquad
\omega^2 = \frac{gH\,\Lambda}{1 + (H^2/4)\,\Lambda}\quad(T_{\mathrm{NH}} = 6.3235\ \mathrm{s})
```

Compared in the long-wave expansion, the numerical dispersion of the grid, $`(k\Delta x)^2/12 = 0.0013`$, is about
1/190 of the one-layer non-hydrostatic dispersion $`(kH)^2/4 = 0.25`$. In this tank the presence or absence of the
non-hydrostatic correction (a 12 % difference in period) can be told apart without being hidden by numerical
dispersion.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$, $`a`$ | water-level deviation and its initial amplitude (8 mm = 10⁻³H) | m |
| $`H`$ | water depth (8) | m |
| $`L`$ | side of the tank (100) | m |
| $`m`$ | mode number (4) | — |
| $`k`$, $`k_x`$, $`k_y`$ | wavenumber ($`k = m\pi/L`$) | 1/m |
| $`\omega`$, $`T`$ | angular frequency and period ($`T = 2\pi/\omega`$) | 1/s, s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`\Delta x`$, $`\Delta t`$ | grid spacing (1) and time step (0.02) | m, s |
| $`p_d`$ | share of a side given to the diagonal edges (default $`2/(2+\sqrt2)`$) | — |
| $`\Lambda`$ | eigenvalue of the ENC discrete Laplacian (infinite grid) | 1/m² |
| $`\Lambda_{\mathrm{wall}}`$ | Rayleigh quotient on the walled grid without reassignment | 1/m² |
| $`v`$, $`\mathsf{DG}`$ | vector of the initial mode, and the matrix of the ENC discrete Laplacian | —, 1/m² |

## Pass criteria

`Run.sh` compares the numbers in `result/Log.txt` with the numbers at the same positions in `reference/Log.txt`.
$`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number ($`10^{-14}`$ m for S,
$`10^{-4}`$ m for h_max, and so on). The test passes when every compared number satisfies the condition below, and the
non-numeric items such as the times and the numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

The numbers must agree in every printed digit (`ULP = 0`), and all columns are compared, including column 4, Runge
(the share of edges recomputed by the adaptive Runge–Kutta). If `param.txt` differs from
`reference/param.txt` (apart from comments and blanks), the comparison stops as not comparable. `Run_MPI.sh N` compares
a run with N ranks (default 2) with the same serial reference under the same conditions. The comparison of the
period and amplitude with the theory, and the `Dispersion.py` scan, are not part of the judgement.

## Results

![Results: water level at P1, periods and theory, difference from the reference](figs/standing_wave.webp)

**Figure 2** (a) Water level at P1 divided by the initial amplitude. Orange is this run; blue is the same tank with
the non-hydrostatic correction (the result of [test/nhwave_nh](../../nhwave_nh/en/README.md)). (b) Periods and
theory (dashed). The theoretical periods are computed with the ENC $`\Lambda`$. (c) Close-up of the hydrostatic
periods. Diamonds are theory, circles this run. (d) The judged values: the largest difference from the reference in
each column of `Log.txt`, Runge included (in last printed digits). The grey band is the tolerance (a difference of 0
only).

| Quantity | This run | Compared with | Difference |
|---|---:|---:|---:|
| Difference of `Log.txt` from the reference | 0 digits (41 rows, all columns) | tolerance 0 digits | pass (`PASS: result/Log.txt (identical)`) |
| Period at P1 | 5.6533 s | ENC theory 5.6506 s | +0.05 % |
| (same) | | continuous theory 5.6469 s | +0.11 % |
| (same) | | walled grid without reassignment 5.6673 s | −0.25 % |
| (same) | | exact dispersion relation 6.4784 s | −12.7 % |
| Amplitude (last period ÷ first period) | 0.9988 | 1 | −0.1 % |
| Domain-mean depth S | 8.00000000000000 m in 39 rows, 7.99999999999999 m at 34 s, 8.00000000000001 m at 36 s | initial value 8.00000000000000 m | within 1 unit of the last printed digit ($`10^{-14}`$ m) |

- The period matches the theory of the ENC discretization within 0.05 %. The 0.11 % difference from the continuous
  theory is the sum of the numerical dispersion of this grid (50 cells per wavelength) and the difference due to the
  time integration. It is two orders of magnitude smaller than the 12.7 % difference from the exact dispersion
  relation: the hydrostatic computation has almost no dispersion.
- It is 0.25 % away from the estimate for the walled grid without reassignment (`T_ENC` of `Dispersion.py`). With
  reassignment the wall row oscillates like the inner rows, and the water levels at P1 (wall row) and P2 (middle row)
  agree at all times within the printed digit ($`10^{-5}`$ m). In the depth distribution at 40 s, too, all 100 rows have the
  same values in every column.
- The amplitude decreases by only 0.1 % over 7 periods, and the volume of the closed tank (S) is conserved within
  1 unit of the last printed digit ($`10^{-14}`$ m; 39 of the 41 rows equal the initial value in every digit).
- With the non-hydrostatic correction the period lengthens to 6.330 s (+12.0 %;
  [test/nhwave_nh](../../nhwave_nh/en/README.md)).

**The Dispersion.py scan (not judged).** The phase-speed ratio $`c/\sqrt{gH} = T_{\mathrm{cont}}/T`$ is drawn from the
periods measured while varying the depth and the mode. The table is in `Dispersion_result.md`.

![Results: dispersion relation (phase-speed ratio versus kH)](figs/dispersion.webp)

**Figure 3** Phase-speed ratio versus kH. Orange is the hydrostatic ENC (P1 of the `Dispersion.py` scan), blue the
runs with the non-hydrostatic correction (the centre cell P2; see How to run), the grey solid line the exact dispersion
relation, the black dashed line the one-layer non-hydrostatic theory, and the black dotted line the hydrostatic theory
(no dispersion). Circles are the x mode, squares the diagonal mode.

The table below compares the periods of the 20 runs with the default Δt = 0.02 s with the period from the plane ENC
$`\Lambda`$ (infinite grid; the equation in Theory). The periods and the exact values are those of
`Dispersion_result.md`; the plane theory and the differences are derived from them.

| Mode, depth | kH | adaptive RK on | adaptive RK off | plane ENC theory | difference (on) | difference (off) | exact | difference (on) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| x, 1 m | 0.13 | 15.9839 s | 15.9841 s | 15.9824 s | +0.01 % | +0.01 % | 16.0139 s | −0.2 % |
| x, 2 m | 0.25 | 11.3023 s | 11.3011 s | 11.3013 s | +0.01 % | 0.00 % | 11.4116 s | −1.0 % |
| x, 4 m | 0.50 | 7.9926 s | 7.9914 s | 7.9912 s | +0.02 % | 0.00 % | 8.3101 s | −3.8 % |
| x, 8 m | 1.01 | 5.6535 s | 5.6508 s | 5.6506 s | +0.05 % | 0.00 % | 6.4784 s | −12.7 % |
| x, 16 m | 2.01 | 4.0006 s | 3.9954 s | 3.9956 s | +0.13 % | −0.01 % | 5.7643 s | −30.6 % |
| diagonal, 1 m | 0.18 | 11.3150 s | 11.3147 s | 11.3144 s | +0.01 % | 0.00 % | 11.3530 s | −0.3 % |
| diagonal, 2 m | 0.36 | 8.0004 s | 7.9998 s | 8.0005 s | 0.00 % | −0.01 % | 8.1510 s | −1.8 % |
| diagonal, 4 m | 0.71 | 5.6585 s | 5.6574 s | 5.6572 s | +0.02 % | 0.00 % | 6.0899 s | −7.1 % |
| diagonal, 8 m | 1.42 | 4.0031 s | 4.0006 s | 4.0002 s | +0.07 % | +0.01 % | 5.0468 s | −20.7 % |
| diagonal, 16 m | 2.84 | 2.8327 s | 2.8295 s | 2.8286 s | +0.15 % | +0.03 % | 4.7772 s | −40.7 % |

- With the adaptive Runge–Kutta off, the period differs from the plane ENC theory by less than 0.04 % at every depth
  and in both modes. The deviation of the hydrostatic period is almost fully explained by the numerical dispersion of
  the grid (the equation for $`\Lambda`$).
- With the adaptive Runge–Kutta on (the default, as in `param.txt`), the period gets longer as the depth increases:
  +0.13 % (x) and +0.15 % (diagonal) at h0 = 16 m. It disappears when the adaptive Runge–Kutta is turned off, so it
  comes from the time integration, but the mechanism has not been examined.
- Varying Δt in the x mode at h0 = 8 m, the difference from the plane theory is +0.03 % at Δt = 0.005 s and +0.61 % at
  0.05 s. With `f_hcap_upwind = 1` the period is 5.6536 s, almost the same as the default (5.6535 s).
- The difference from the exact dispersion relation grows from −0.2 % at kH = 0.13 to −30.6 % at kH = 2.0 (−40.7 % at
  the diagonal kH = 2.8). This is because the hydrostatic computation has no dispersion; the orange points in Figure 3
  lie on 1 whatever kH is.
- The non-hydrostatic points match the discretized one-layer theory within 0.12 % (the table of
  [test/nhwave_nh](../../nhwave_nh/en/README.md)). The dashed line in Figure 3 is the one-layer theory of the
  continuous equations.
- The amplitude (last period ÷ first period) is 0.990–1.004 in all 23 runs.

## Limitations

- Only linear waves of small amplitude (a/H = 10⁻³) on a flat, frictionless bed are tested. The propagation of waves
  of finite amplitude is tested in [test/nhsolitary](../../nhsolitary/en/README.md), and waves on a current in
  [test/nhcurrent](../../nhcurrent/en/README.md).
- The configuration of `Run.sh` is one x mode with 50 cells per wavelength. The numerical dispersion grows in
  proportion to $`(k\Delta x)^2`$; with 10 cells per wavelength the period would be about 1.7 % longer than the
  continuous value (estimated from the equation for $`\Lambda`$ above). The diagonal mode and the shallow and deep
  depths are only in the scan and are not judged.
- The judgement uses only the domain values in `Log.txt` every second (volume, and the maxima of depth and velocity);
  the period itself is not judged.
- The wall row is the same as the interior only for an x mode uniform in y combined with the default reassignment.
  The error where an obliquely travelling wave meets a wall is not tested here.

## How to run

```
make
./Run.sh            # serial (CPU about 35 s with 1 thread); compares Log.txt with the reference (ULP = 0, all columns)
./Run_MPI.sh 2      # MPI (2 ranks)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
./Dispersion.py     # dispersion scan (23 runs, CPU about 20 min with 1 thread; writes scan/ and Dispersion_result.md; not judged)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md).
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.
`Fig.py` overlays the non-hydrostatic water level on Figure 2 when `../nhwave_nh/result` exists, and redraws Figure 3
when `scan/` exists (otherwise it keeps the existing Figure 3). The non-hydrostatic points of Figure 3 are drawn from
the period at the centre cell P2 (`probe0002.csv`) of runs placed in `scan/nh_<mode>_h<depth>_s2/result/`, which are the
`param.txt` of [test/nhwave_nh](../../nhwave_nh/en/README.md) with the depth `h0`, `f_user_routine`, `tt` and
`dir_result` changed (no script runs these computations).

| File | Contents |
|---|---|
| `param.txt` | the regression configuration (x mode, h0 = 8 m, 40 s) |
| `Run.sh`, `Run_MPI.sh` | run and compare with the reference |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Dispersion.py` | the dispersion scan, the way the period is measured (regression of the zero-crossing times), and the theoretical formulas |
| `Dispersion_result.md` | the scan table (written by `Dispersion.py`) |
| `Fig.py` | Figures 1–3 |
| `result/` | results (`Log.txt`, probes `probes/probe000{1,2}.csv`, depth distributions `H*.txt`) |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §1 (numerical and physical dispersion), §2 (the one-layer dispersion relation)
- [Introduction to the shallow water equations](../../../docs/en/users_guide/shallow_water.md) (limits of the hydrostatic approximation; shows Figure 3)
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §3.2 and §4 (rows next to walls and reassignment)
- developer.md §69.1 (this test and the record of non-hydrostatic Phases 1–4), §68.14 and §68.41 (reassignment and the default setting 3)
- [test/nhwave_nh](../../nhwave_nh/en/README.md) (the same tank, non-hydrostatic), [test/nhsolitary](../../nhsolitary/en/README.md), [test/nhcurrent](../../nhcurrent/en/README.md)

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the split of passage widths)
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (the dispersion relation of surface waves, and the shallow- and deep-water classification)
[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
