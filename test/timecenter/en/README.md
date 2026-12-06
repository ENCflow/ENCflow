# test/timecenter — regression and checks of the time centering `f_time_center = 1` (dam break with wetting and drying, a small hump on a uniform current, the Courant number warning)

> English mirror of test/timecenter/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case is the regression test and the checks of computations with the time centering `f_time_center = 1`
(`&list_enc`; the advection term, and the edge depth of the continuity equation, are taken half a step ahead). Two
configurations are run. Configuration dam is a partial dam break in a closed basin (a two-dimensional computation with
places that get wet, places that dry, oblique flow and friction): `Log.txt` and the time series at six probes are
compared with the reference, and the conservation of the water volume and the agreement of a run saved and restarted
on the way are checked. Configuration wave is a one-dimensional computation in which a small hump on a frictionless
uniform current splits into a crest going downstream and one going upstream: the heights and positions of the two
crests are compared with the linear long-wave theory, and the case checks that the crest height with the time centering
does not depend on the time step, that the crest height of the default form changes with the time step as the linear
analysis says, and that a computation whose Courant number exceeds 0.5 prints the warning. The formulas and the usage
are in [ENC grid and time integration](../../../docs/en/users_guide/encgrid.md) §6 and §7.

In this run all criteria pass. In dam the change of the water volume is 0 and the restarted run is byte-identical to
the uninterrupted run. In wave the crest height with the time centering changes by only 0.2 % when the time step is
halved, and is 1.6–2.2 % lower than the linear theory a/2 (the part of the spatial discretization). With the default
form and the same time step the downstream crest is 12 % higher and the upstream crest 5 % lower, and short-wavelength
oscillations appear behind the crest. With the default edge depth (`f_hcap_upwind = 1`) the crests are 7–9 % lower
even with the time centering.

## Setup

![Setup: plan of configuration dam and section of configuration wave](figs/setup.png)

**Figure 1** Setup. (a) Plan of dam. The water of the reservoir in the west (blue) leaves through the breach of the dam
(dark grey) onto the dry floor, goes around the hill and climbs the slope in the east. A thin water film (blue circle)
lies on the hill at the start. Contours are the bed elevation, dotted lines the band boundaries of 4 MPI ranks, and
P1–P6 the probes. (b) Section of wave (the hump is drawn 20 times higher). The hump on the uniform current (solid line)
splits, after 8 s, into a crest going downstream and one going upstream (dashed; linear theory).

| Item | dam | wave |
|---|---|---|
| Domain | 300 m × 200 m (60 × 40 cells, Δx = 5 m) | 160 m × 2 m (640 × 8 cells, Δx = 0.25 m) |
| Grid | 8 neighbours (default) | 4 neighbours (`p_diagratio = 0`) |
| Bed | Reservoir and floor at 0 m. Dam (x = 90–100 m, crest 8 m) with a 40 m wide breach (y = 60–100 m). Conical hill (centre (150, 130) m, radius 30 m, height 6 m, side slope 0.2). A slope of 0.05 rising to the east for x > 200 m | Flat bed |
| Boundaries | Walls all around (closed basin) | The west and east end columns are prescribed-stage cells (level 1 m). Walls in the north and south |
| Initial state | Level 5 m in the reservoir (x < 90 m), a water film 0.05 m thick on the 112 cells of the hill, dry elsewhere. Velocity 0 | Depth H = 1 m with a Gaussian hump of height a = 0.01 m and width σ = 2 m (centre x = 80 m). Uniform velocity U₀ = 1.5 m/s (Froude number 0.48) |
| Friction | Manning 0.02 | None |
| Run | Δt = 0.15 s, 60 s (400 steps) | Δt = 1/64 s, half and twice of it, 8 s |
| Settings | Defaults except `f_time_center = 1` (`param.txt`) | 7 cases with different `f_time_center`, `f_hcap_upwind` and Δt. `f_check_cfl = 0` |
| Output | `Log.txt` and 6 probes (every 1.5 s), H, u and v every 15 s | H at the end (bil) |

The water film on the hill of dam runs down the side and dries from the top. The water from the reservoir wets the foot
of the hill, so one computation contains both places where a dry floor gets wet and places where a wet floor dries. The
probes are P1 in the reservoir, P2 in the breach, P3 on the floor east of the breach, P4 on the east slope, P5 near the
top of the hill and P6 on the side of the hill.

The cases of wave are the following seven. The runs whose edge depth is the mean of the two cells
(`f_hcap_upwind = 0`) have little damping from the edge depth, so the difference due to the time step can be seen
separately. `f_hcap_upwind = 1` is the default (the mean capped by the upstream depth).

| Case | `f_time_center` | Δt | Courant number | `f_hcap_upwind` |
|---|---|---|---|---|
| `tc` | 1 | 1/64 s | 0.29 | 0 |
| `tc_dt` | 1 | 1/128 s | 0.15 | 0 |
| `df` | 0 (default form) | 1/64 s | 0.29 | 0 |
| `df_dt` | 0 (default form) | 1/128 s | 0.15 | 0 |
| `tc_up` | 1 | 1/64 s | 0.29 | 1 |
| `tc_up_dt` | 1 | 1/128 s | 0.15 | 1 |
| `tc_cn` | 1 | 1/32 s | 0.58 | 0 |

## Theory

**Time centering.** The default time integration of the ENC grid evaluates the advection term, and the edge depth that
makes the flux of the continuity equation, with the values at the start of the step. `f_time_center = 1` replaces these
two with values half a step ahead, extrapolated from the present and the previous step ($`A`$ is the advection term at
an edge, $`h`$ the depth of a cell). The formula of the advection term is the second-order Adams–Bashforth
method[^durran10]; the extrapolation of the depth, its lower bound and its use for the edge depth are our own
([ENC grid and time integration](../../../docs/en/users_guide/encgrid.md) §6).

```math
A^{n+1/2} = A^{n} + \tfrac{1}{2}\left(A^{n} - A^{n-1}\right),
\qquad
h^{n+1/2} = \max\!\left(h^{n} + \tfrac{1}{2}\left(h^{n} - h^{n-1}\right),\ \tfrac{1}{2}\,h^{n}\right)
```

The values of the previous step ($`A^{n-1}`$ and $`h^{n-1}`$) are saved in the restart file only when the option is
on, so a restarted run follows the same operations as the uninterrupted run (criterion (2)). A restart from a state
saved without the time centering has no values of the previous step, so only the first step is not extrapolated and a
message says so on the screen (criterion (3)). In a closed basin the continuity equation changes the depth only by
differences of fluxes, so the water volume does not change whatever the edge depth is (criterion (1)).

**A small hump on a uniform current (wave).** The frictionless shallow water equations linearized around a uniform
current of depth $`H`$ and velocity $`U_0`$ are

```math
\frac{\partial \eta}{\partial t} + U_0\frac{\partial \eta}{\partial x} + H\frac{\partial u}{\partial x} = 0,
\qquad
\frac{\partial u}{\partial t} + U_0\frac{\partial u}{\partial x} + g\frac{\partial \eta}{\partial x} = 0
```

and disturbances travel at the speeds $`U_0 \pm c`$ ($`c = \sqrt{gH}`$)[^stoker57]. A hump of the level
$`a\,f(x - X_0)`$ at rest relative to the current ($`u = 0`$; $`\eta`$ and $`u`$ are the differences from the uniform
current) splits into two crests of half the height. In subcritical flow ($`U_0 < c`$) one goes downstream and one
upstream.

```math
\eta(x, t) = \frac{a}{2}\Big[f\big(x - X_0 - (U_0 + c)\,t\big) + f\big(x - X_0 + (c - U_0)\,t\big)\Big],
\qquad
f(x) = e^{-x^2/(2\sigma^2)}
```

In this configuration ($`g`$ = 9.8 m/s², $`H`$ = 1 m, $`U_0`$ = 1.5 m/s) $`c`$ = 3.1305 m/s, and after $`T`$ = 8 s
the crests are at $`X_0 + (U_0 + c)\,T`$ = 117.04 m (downstream) and $`X_0 - (c - U_0)\,T`$ = 66.96 m (upstream), both
with the height $`a/2`$ = 5 mm. The top of a crest of height $`a/2`$ travels faster than the linear speed by the
finite-amplitude part $`\tfrac{3}{2}\,c\,(a/2)/H`$ = 0.023 m/s (expansion of the characteristic speed of a simple
wave[^stoker57]) and is 0.19 m further ahead after 8 s.

**Time-step error of the default form.** Linearizing one step of the default form around the uniform current, the
amplitude of a wave of wavenumber $`k`$ and angular frequency $`\omega`$ (in the fixed frame) changes at the rate
$`r`$ to first order in the time step (our own linear analysis, with space treated as continuous; developer.md §165.5).

```math
r = \frac{\Delta t}{2}\,\omega\,U_0\,k
```

For long waves $`\omega = (U_0 \pm c)\,k`$, so $`r`$ is proportional to the square of the wavenumber and has the form
of a diffusion with the coefficient $`D_\pm`$ (upper sign: the crest going downstream; lower sign: the crest going
upstream).

```math
r_\pm = \pm\frac{\Delta t}{2}\,(c \pm U_0)\,U_0\,k^2 = -D_\pm\,k^2,
\qquad
D_\pm = \mp\frac{\Delta t}{2}\,(c \pm U_0)\,U_0
```

The crest going downstream becomes narrower and higher by a negative diffusion (anti-diffusion), and the crest going
upstream wider and lower by a positive diffusion. Diffusion changes the variance of a Gaussian hump from
$`\sigma^2`$ to $`\sigma^2 + 2 D_\pm T`$, so the factor of the height is

```math
R_\pm(\Delta t) = \frac{\sigma}{\sqrt{\sigma^2 + 2\,D_\pm\,T}}
```

(the correspondence with diffusion and this formula are our own). In this configuration $`R_+`$ = 1.1301 and
$`R_-`$ = 0.9638 for Δt = 1/64 s, and 1.0591 and 0.9814 for 1/128 s. With the time centering the parts of $`r`$ of
first and second order in $`\Delta t`$ vanish (our own linear analysis; developer.md §166.3), and the crest height no
longer depends on the time step. Because $`r`$ is proportional to the square of the wavenumber, waves going downstream
grow faster the shorter they are. This formula does not contain the damping by the spatial discretization of the
advection term.

**Courant number warning.** The Cn column on the screen is the maximum over the cells of the Courant number.

```math
C_n = \frac{\lvert\mathbf{V}\rvert + \sqrt{g h}}{\min(\Delta x, \Delta y)}\,\Delta t
```

In the linear analysis (one-dimensional, uniform current, no friction; our own) the largest Courant number at which the
time centering is stable is about 0.6 in subcritical flow and about 0.5 in supercritical flow of large Froude number
(ENC grid and time integration §6). A computation with `f_time_center = 1` writes `WARNING` lines to standard error
when the maximum of $`C_n`$ at the start of a step exceeds 0.5: once at the first step that exceeds it, and once at the
end of the run with the number of steps that exceeded it and the largest value (the run is not stopped). `tc_cn`
starts at $`C_n = (U_0 + \sqrt{g\,(H + a)})\,\Delta t/\Delta x`$ = 0.581 on the hump and exceeds 0.5 in every step.
The flow is subcritical, so this is within the limit 0.6 of the linear analysis.

| Symbol | Meaning | Unit |
|---|---|---|
| $`A`$, $`h`$ | Advection term at an edge, depth of a cell | m/s², m |
| $`\eta`$, $`u`$ | Level and velocity of wave, as differences from the uniform current | m, m/s |
| $`H`$, $`U_0`$, $`c`$ | Depth (1), velocity (1.5) and long-wave speed $`\sqrt{gH}`$ of wave | m, m/s, m/s |
| $`a`$, $`\sigma`$, $`X_0`$, $`T`$ | Height (0.01), width (2) and centre (80) of the initial hump, length of the run (8) | m, m, m, s |
| $`k`$, $`\omega`$, $`r`$ | Wavenumber, angular frequency, rate of change of the amplitude | 1/m, 1/s, 1/s |
| $`D_\pm`$, $`R_\pm`$ | Diffusion coefficient equivalent to the time-step error of the default form, and the factor of the crest height (+ for the crest going downstream, − for the one going upstream) | m²/s, — |
| $`A_\pm`$, $`x_\pm`$ | Height and position of the computed crests after 8 s (see Pass criteria) | m |
| $`C_n`$ | Courant number | — |
| $`S`$ | Column S of `Log.txt` (mean depth over the domain) | m |

## Pass criteria

`Run.sh` passes when all of the following hold (it stops at the first failure).

**Regression (agreement with the reference).** `../Scripts/Run_case.sh` and `Compare_ref.sh` compare the numbers in
`Log.txt` and `probes/probe0001.csv`–`probe0006.csv` of `result/` of dam with the numbers at the same positions in
`reference/`. Column 4 (Runge in `Log.txt`, the depth h at the probes) is not compared (`SKIPCOLS=4`; at the probes the
velocities u and v, and the discharge per unit width q that contains the depth, are compared). $`a`$ is the computed
value, $`b`$ the reference value and $`q`$ the last printed digit of that number. The case passes when every number
satisfies the following (`ULP=1`) and the non-numeric items and the numbers of rows and columns agree. If `param.txt`
differs from `reference/param.txt`, the comparison stops as not comparable.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) \le 1
```

**(1) Conservation and wetting and drying in dam** (`Check_timecenter.py dam`; independent of the reference). In every
row of `Log.txt` the maximum Courant number is below 0.5 and S does not change from the value $`S_0`$ of the first
row. The numbers of cells that got wet ($`h^0 < d_d`$ and $`h^{\mathrm{end}} \ge d_d`$), cells that dried
($`h^{\max} \ge d_d`$ and $`h^{\mathrm{end}} < d_d`$) and cells never wetted ($`h^{\max} \le 0`$), counted from the
depths at the start and the end $`h^0`$ and $`h^{\mathrm{end}}`$ and the maximum depth during the run $`h^{\max}`$
(the bil files H0000, H9998 and H9999), are large enough ($`d_d`$ = 1 mm is the threshold depth; this confirms that
the configuration goes through both wetting and drying).

```math
\max C_n < 0.5,
\qquad
\frac{\max\,\lvert S - S_0\rvert}{S_0} \le 10^{-12},
\qquad
N_{\mathrm{wet}} \ge 1000,
\quad
N_{\mathrm{dry}} \ge 20,
\quad
N_{\mathrm{never}} \ge 100
```

**(2) Restart** (`Check_timecenter.py restart`). Between the run that saves the state at 30 s and restarts, and the
uninterrupted run, the bil files of H, u and v at the end, the rows of `Log.txt` after 30 s and the rows of the six
probes after the restart are byte-identical (the maximum columns of `Log.txt` are maxima over the interval since the
previous row, so the first row of the restarted run is not compared).

**(3) Restart from a state saved without the time centering** (`Check_timecenter.py nohist`). The run restarted with
`f_time_center = 1` from a state computed to 30 s and saved with `f_time_center = 0` prints
`f_time_center = 1 starts without the values of the previous step` on the screen, reaches a last row of `Log.txt` at
57 s or later, and satisfies the same two inequalities as (1) (maximum Courant number, change of S).

**(4) Height and position of the crests of wave** (`Check_timecenter.py wave`). From the middle row of H at the end
(bil, float32), the height $`A_\pm`$ (rise above the depth $`H`$) and the position $`x_\pm`$ of each crest are
obtained from the maximum within $`3\sigma`$ of the theoretical position and the parabola through it and its two
neighbours (+ for the crest going downstream, − for the one going upstream).

(a) The crest height with the time centering does not depend on the time step (`tc` and `tc_dt`, `tc_up` and
`tc_up_dt`; each of the two crests).

```math
\frac{\lvert A_\pm(\Delta t) - A_\pm(\Delta t/2)\rvert}{a/2} \le 0.005
```

(b) The crests with the time centering (`tc`, `tc_dt`) agree with the height and position of the linear theory.

```math
\left|\frac{A_\pm}{a/2} - 1\right| \le 0.03,
\qquad
\big\lvert x_\pm - \big(X_0 \pm (c \pm U_0)\,T\big)\big\rvert \le 0.75\ \mathrm{m}
```

(c) The ratio of the crest height of the default form to that of the time centering with the same time step agrees
with the factor of the linear analysis (`df` and `tc`, `df_dt` and `tc_dt`).

```math
\left|\frac{A_\pm^{\mathrm{df}}(\Delta t)}{A_\pm^{\mathrm{tc}}(\Delta t)} - R_\pm(\Delta t)\right| \le 0.02
```

(d) The crest height with the time centering and the default edge depth (`tc_up`, `tc_up_dt`) is within 12 % of the
linear theory.

```math
\left|\frac{A_\pm}{a/2} - 1\right| \le 0.12
```

(e) In all seven cases the field is uniform across the flow (difference of the depth between each row and the
northernmost row) and undisturbed within 20 m of both ends.

```math
\max\,\lvert h_{i,j} - h_{i,1}\rvert \le 2\times10^{-7}\ \mathrm{m},
\qquad
\max_{x < 20\ \mathrm{m},\ x > 140\ \mathrm{m}}\,\lvert h - H\rvert \le 10^{-6}\ \mathrm{m}
```

**(5) Courant number warning** (`Check_timecenter.py wave`). The screen output of `tc_cn` (`Screen_tc_cn.log`) has
exactly two `WARNING` lines of the time centering, the line of the first exceedance and the summary line at the end.
The threshold in both lines is 0.5, and the Courant number $`C_1`$ and the time $`t_1`$ of the first line and the
number of steps $`N`$ and the largest value $`C_{\max}`$ of the summary line satisfy the following. The other six cases
(Courant number 0.29 or less) have no such line. The crest heights of `tc_cn` are within 3 % of `tc`.

```math
0.5 < C_1 \le C_{\max} < 0.6,
\qquad
N = T/\Delta t = 256,
\qquad
\lvert t_1 - \Delta t\rvert < 10^{-3}\ \mathrm{s},
\qquad
\frac{\lvert A_\pm^{\mathrm{tc\_cn}} - A_\pm^{\mathrm{tc}}\rvert}{a/2} \le 0.03
```

**Stop on invalid settings.** The runs with one of `f_advection_scheme = 1`, `f_govequation = 1` and
`f_time_center = 2` added to the settings of `tc` stop at start-up with their respective messages.

`Run_MPI.sh N` runs dam on N ranks (default 2), compares it with the same serial reference under the same condition,
and checks (1)–(5) on N ranks (the stop on invalid settings is checked only serially). In addition it checks that
`Log.txt` (without the Runge column), the bil files of H, u, v and the maximum depth at the end, and probes 3 and 5 of
dam, and H at the end of `tc` of wave, are byte-identical between N ranks and 1 rank of the same executable.

## Results

![Results: depth of dam at 15 s and 60 s, level of wave after 8 s, crest height against the time step](figs/result.png)

**Figure 2** (a)(b) Depth of dam (at 15 s and 60 s). The ground colour marks depths below 1 mm, and the orange marks
in (b) are cells that were wetted and then dried below 1 mm. (c) Rise of the level of wave after 8 s divided by
$`a/2`$ (the four cases with `f_hcap_upwind = 0`). The black dashed line is the height of the linear theory, and the
open marks are the crest heights of the time centering multiplied by the factor $`R_\pm`$ of the linear analysis.
(d) Crest height divided by $`a/2`$ against the time step. Circles are the crest going downstream and triangles the
one going upstream; the black solid lines are the linear analysis, the height of the time centering (Δt = 1/128 s)
multiplied by $`R_\pm(\Delta t)`$. The grey band is the tolerance of criterion (b), and the dotted line the time step
at which the Courant number is 0.5.

**Regression and criteria (1)–(3) (dam)**

| Criterion | Value | Tolerance |
|---|---|---|
| Regression | `Log.txt` and the 6 probe files agree in all digits | 1 unit of the last printed digit (`ULP=1`) |
| (1) Maximum Courant number | 0.3760 (at 1.5 s) | below 0.5 |
| (1) Conservation of the volume | $`\max\lvert S - S_0\rvert`$ = 0 in 41 rows ($`S_0`$ = 1.50233333333333 m) | $`10^{-12}`$ relative |
| (1) Cells wetted, dried and never wetted | 1196, 42 and 353 (of 2400 cells) | at least 1000, 20 and 100 |
| (2) Restart | The bil files of H, u and v, 20 rows of `Log.txt` and 126 rows of the probes are byte-identical | byte-identical |
| (3) Restart from a state saved without the time centering | Reaches 60 s, change of S 0, maximum Courant number 0.3304 | as (1) |

The wet cells (depth of 1 mm or more) number 832, 1302, 1766, 1965 and 1986 at 0, 15, 30, 45 and 60 s. The largest
velocity is 8.28 m/s at 7.5 s, and at 60 s the east slope is wet up to x = 277.5 m (bed elevation 3.9 m). The 42 cells
that dried are all on the hill (of its 112 cells); the depth falls below 1 mm at 19.5 s at P5 and at 37.5 s at P6.

**Criterion (4) (wave)** Crest heights after 8 s divided by $`a/2`$ = 5 mm, with the crest positions in parentheses
(the theory is height 1 and positions 117.04 m downstream and 66.96 m upstream).

| Case | Crest going downstream | Crest going upstream |
|---|---|---|
| `tc` (time-centered, Δt = 1/64 s) | 0.9821 (117.26 m) | 0.9788 (66.49 m) |
| `tc_dt` (time-centered, 1/128 s) | 0.9840 (117.23 m) | 0.9784 (66.49 m) |
| `df` (default form, 1/64 s) | 1.1223 (117.40 m) | 0.9488 (66.67 m) |
| `df_dt` (default form, 1/128 s) | 1.0418 (117.31 m) | 0.9646 (66.50 m) |
| `tc_up` (time-centered, `f_hcap_upwind = 1`, 1/64 s) | 0.9270 (117.63 m) | 0.9107 (67.23 m) |
| `tc_up_dt` (time-centered, `f_hcap_upwind = 1`, 1/128 s) | 0.9293 (117.59 m) | 0.9108 (67.24 m) |
| `tc_cn` (time-centered, 1/32 s) | 0.9690 (117.12 m) | 0.9780 (66.60 m) |

| Criterion | Crest going downstream | Crest going upstream | Tolerance |
|---|---|---|---|
| (a) Height difference of `tc` and `tc_dt` | 0.0019 | 0.0004 | 0.005 |
| (a) Height difference of `tc_up` and `tc_up_dt` | 0.0024 | 0.0001 | 0.005 |
| (b) Height and position difference of `tc` | 0.0179, 0.21 m | 0.0212, 0.47 m | 0.03, 0.75 m |
| (b) Height and position difference of `tc_dt` | 0.0160, 0.19 m | 0.0216, 0.47 m | 0.03, 0.75 m |
| (c) `df` ÷ `tc` (linear analysis) | 1.1427 (1.1301; difference 0.0126) | 0.9694 (0.9638; difference 0.0055) | 0.02 |
| (c) `df_dt` ÷ `tc_dt` (linear analysis) | 1.0587 (1.0591; difference 0.0005) | 0.9859 (0.9814; difference 0.0044) | 0.02 |
| (d) Height difference of `tc_up` | 0.0730 | 0.0893 | 0.12 |
| (d) Height difference of `tc_up_dt` | 0.0707 | 0.0892 | 0.12 |
| (5) Height difference of `tc_cn` and `tc` | 0.0131 | 0.0008 | 0.03 |

The two quantities of (e) are 0 in all seven cases (no difference appears in the float32 output).

**Criterion (5) (Courant number warning)** The two lines in the screen output of `tc_cn`. The number of steps counted
equals all steps (256), and the other six cases have no `WARNING` line.

```
WARNING: swflow_enc: f_time_center = 1: Courant number 0.581 exceeds 0.500 at t = 0.031 s; the time centering is unstable above about 0.5 (reduce dt)
WARNING: swflow_enc: f_time_center = 1: Courant number exceeded 0.500 in 256 steps (max 0.582); the time centering is unstable above about 0.5 (reduce dt)
```

All criteria also pass with 2 and 4 MPI ranks. `Log.txt` and the probes agree with the serial reference in all digits,
and the byte comparisons between N ranks and 1 rank agree (with MPI the lines start with `WARNING (rank 0):`).

What this run shows:

- **The crest height with the time centering does not depend on the time step.** Halving the time step changes it by
  0.2 % of a/2 or less (with the default form the downstream crest changes by 8.1 % and the upstream crest by 1.6 %).
- **The crest height of the default form changes with the time step as the linear analysis says.** With Δt = 1/64 s
  (Courant number 0.29) the crest going downstream is 14.3 % higher and the crest going upstream 3.1 % lower than with
  the time centering, within 1.3 % of the linear analysis (+13.0 % and −3.6 %). Halving the time step about halves the
  differences (+5.9 % and −1.4 %).
- **With the default form and Δt = 1/64 s, short-wavelength oscillations appear behind the crest going downstream.**
  At x = 107–114 m in Figure 2(c) the level falls to −2.0 % of a/2 (it does not become negative with the time centering
  or with the default form at 1/128 s). In the linear analysis, waves going downstream grow faster the shorter they
  are.
- **Even with the time centering the crests are 1.6–2.2 % lower than the linear theory.** This is the part of the
  spatial discretization, which remains when the time step is changed. It falls to 0.7 % and 0.9 % when the grid width
  and the time step are halved, and to 0.05 % in a run without the current ($`U_0`$ = 0). It stays the same within
  0.2 % when the initial hump is 1/10 as high, so it is not a finite-amplitude effect (additional runs not included in
  the checks; developer.md §166.8).
- **With the default edge depth (`f_hcap_upwind = 1`) the crests are 7–9 % lower even with the time centering.** This
  is the damping by the cap with the upstream depth and does not depend on the time step (the differences of criterion
  (a) are 0.24 % or less). The time centering removes only the error proportional to the time step.
- **The tops of the crests are 0.19–0.47 m (0.7–1.9 cells) further ahead than the linear theory.** This is the
  finite-amplitude part (0.19 m by the estimate in Theory) together with the distortion of the shape of the crests. In
  a run with the initial hump 1/10 as high, the differences of the top positions fall to 0.05 m and 0.16 m, and the
  centres of the water volume of the crests agree with the theory within 0.03 m (additional runs not included in the
  checks; developer.md §166.8).
- **The run with a Courant number of 0.58 (`tc_cn`) is not disturbed.** The crest heights differ from `tc` by 1.3 % and
  0.1 %. In subcritical flow the limit of the linear analysis is about 0.6, so the warning at 0.5 is on the safe side.
- **The water volume of dam is conserved, and the restarted run agrees with the uninterrupted run.** In a computation
  with places that get wet, places that dry and band boundaries (MPI), this shows that nothing is missing in saving and
  passing on the values of the previous step.

## Limitations

- dam is not compared with an analytical solution. What is checked is the agreement with the reference, the
  conservation of the water volume, and the agreement of the restarted and the parallel runs. That the time centering
  does not improve bores (the difference from the Stoker solution remains about as large with the opposite sign) is
  described in ENC grid and time integration §6 and in [test/dambreak](../../dambreak/en/README.md).
- The only places that dry in dam are where the thin water film on the hill runs off. The basin is closed, so there is
  no place where the water from the reservoir recedes and dries.
- The reference holds the values of a build that uses fused multiply-add (FMA) instructions. Builds with
  `-march=native` are bit-identical on CPUs with FMA (checked for x86-64-v3, znver3 and the CPU on which this reference
  was made). In builds without FMA (`-march=x86-64`, and `-Og -fcheck=all` of the nightly check), `Log.txt` (without
  the Runge column) and probes 1–4 agree in all digits, but 9 values of probes 5 and 6 on the hill differ by 2–21 units
  of the last printed digit (up to 1.8 × 10⁻⁴ relative) and the regression does not match. The flow of a thin film
  whose depth is near the threshold depth lets rounding differences grow (the nightly `-fcheck=all` check regenerates
  the values to compare with from the serial run of that build and compares the MPI run with them, so this difference
  does not affect it).
- The depth at the probes (column 4) is not compared with the reference (`SKIPCOLS=4` removes the column with the same
  number as the Runge column of `Log.txt`). The change of the depth at the probes is covered by the comparison of the
  velocities and the discharge per unit width, and by the byte comparison of criterion (2).
- wave covers only one-dimensional, frictionless, subcritical flow (Froude number 0.48) with waves of small amplitude.
  The stability limit in supercritical flow (Courant number 0.5) and the divergence of runs beyond the limit are not
  checked here (ENC grid and time integration §6, developer.md §166.6). Waves of large amplitude and non-hydrostatic
  waves are covered by [test/nhsolitary](../../nhsolitary/en/README.md), [test/nhbore](../../nhbore/en/README.md) and
  [test/nhcurrent](../../nhcurrent/en/README.md).
- The linear analysis of criterion (c) is a formula for long waves, to first order in the time step. The size of the
  short-wavelength oscillations behind the crest of the default form cannot be estimated from it.
- The position tolerance of criterion (b), 0.75 m (3 cells), includes the finite-amplitude part and the distortion of
  the shape of the crests; it does not check the error of the wave speed at the level of 0.1 m.
- `f_hcap_upwind = 2`, which takes the upstream depth itself as the edge depth, is not run.
- The Courant number warning looks at the value at the start of the step (the same quantity as the Cn column on the
  screen). With `f_check_cfl = 2` the Cn column is the advective Courant number without the wave speed, so the limit
  can be exceeded without a warning (a message says so at start-up). In nested computations it is counted and printed
  for each grid.
- wave has a grid of 8 rows, so `Run_MPI.sh` runs with up to 4 ranks.

## How to run

```
make
./Run.sh            # serial: regression + (1)-(5) + stop on invalid settings (about 30 s on 1 thread)
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1-2 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

The reference is regenerated with `./Run.sh -u` only after a human has checked the results (absolute rule 1 of
CLAUDE.md). On the same machine `ULP=0 ./Run.sh` gives a bit comparison. The per-push CI runs `./Run.sh` and
`./Run_MPI.sh 2`, and the nightly CI runs it serially, with MPI (np = 1, 2, 4) and with a `-fcheck=all` build. The
screen output is kept in `Screen.log` (dam) and `Screen_<case>.log`.

| File | Contents |
|---|---|
| `param.txt` | Settings of configuration dam (with a reference) |
| `make_init.py` | Writes the bed elevation and initial depth of dam (`d_dam/`), the initial depth of wave (`d_wave/`) and the settings `p_<case>.txt` of the 7 cases (the argument `list` prints the case names). Shares its constants with `Check_timecenter.py` and `Fig.py` |
| `Check_timecenter.py` | Criteria (1)–(5) (arguments `dam`, `restart`, `nohist`, `wave`; `wave table` also prints the table of values) |
| `Run.sh`, `Run_MPI.sh` | Generation of the input, runs, comparison with the reference, criteria and the stop on invalid settings |
| `reference/` | `Log.txt`, the 6 probe files and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–2 (the setup from the constants and functions of `make_init.py`, the results from `result*/`) |
| `result/`, `result_rst/`, `result_<case>/` | Results of the uninterrupted and the restarted run of dam, and of the 7 cases of wave |

## Related documents

- [ENC grid and time integration](../../../docs/en/users_guide/encgrid.md) §6 (time integration and time centering; notes on its use) and §7 (Courant number and time step, the warning)
- [Suspend and Restart](../../../docs/en/users_guide/restart.md) — restart files and the values of the previous step of the time centering
- developer.md §166 (design and verification of the time centering; §166.3 the linear analysis, §166.8 this case and the
  Courant number warning) and §165.5 (time-step error of the default form)
- [test/nhcurrent](../../nhcurrent/en/README.md) — linear waves on a uniform current (non-hydrostatic; the change of amplitude proportional to the time step, and the time centering)
- [test/dambreak](../../dambreak/en/README.md) — the Stoker bore solution (regression without the time centering)
- [test/steepwave](../../steepwave/en/README.md) — a hump on a layer on a slope (supercritical; dependence of the crest height on the time step and the grid)

## References

[^durran10]: Durran, D. R. (2010): *Numerical Methods for Fluid Dynamics: With Applications to Geophysics*, 2nd ed. Springer, New York. (the second-order Adams–Bashforth method)
[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (characteristics and simple waves of long waves in shallow water)
